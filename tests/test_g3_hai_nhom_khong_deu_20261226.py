"""26/12/2026 — Cỡ mẫu tính theo ĐÚNG tỷ lệ hai nhóm mà đề cương đã chọn.

Đọc bài bệnh–chứng thử như phản biện: đề cương chọn 2 chứng cho mỗi ca mà N = 578 tính như hai nhóm bằng nhau. Với 193
ca và 385 chứng thì lực chỉ 78,6%, thấp hơn mức 80% bài khai; đúng phải là 201 ca và 402 chứng. Thuần tập 35% phơi
nhiễm và thử nghiệm phân bổ 2:1 cũng vậy, vì công thức chung không có chỗ nhận tỷ lệ nhóm. Tỷ lệ nay đọc từ lời khai ở
G3, vắng thì từ lời đề cương G1; thuần tập chưa khai thì cổng báo thiếu chứ không ngầm lấy một nửa.

Số chuẩn: R 4.5 (Hmisc::bsamsize, epiR::epi.sscc), chạy ngày 26/12/2026."""
import contextlib
import io
import json
import math
import re
import sys
from pathlib import Path
from statistics import NormalDist
from types import SimpleNamespace

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
sys.path.insert(0, str(GOC / "tests"))

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BTTK  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import cong_song as CS  # noqa: E402
import cua_vao_cong as CV  # noqa: E402
import g3_quality_gate as GQ3  # noqa: E402
import khung_de_tai as KDT  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_pipeline as RP  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
from _chuoi_da_chot import dung_g0_g1_da_chot  # noqa: E402

#: nguồn giả: ký hiệu «x» đứng một mình là ô trống theo hợp đồng chung, từ 29/12/2026 G3 chấm đúng như vậy
NGUON = "PMID 12345678 (thử)"
DEU = {"kieu": "deu", "so_nhom": 2}
CA_2 = {"kieu": "ca_chung", "so_chung": 2}
CA_3 = {"kieu": "ca_chung", "so_chung": 3}
L35 = {"kieu": "lech", "ty_le": 0.35}
PB21 = {"kieu": "lech", "ty_le": 2 / 3, "phan_bo": [2, 1]}
GHEP_2_1 = "Chứng ghép theo tần suất giới–nhóm tuổi, tỷ lệ 2 chứng : 1 ca"
Z = (NormalDist().inv_cdf(0.975) + NormalDist().inv_cdf(0.8)) ** 2


# ─────────────────────────────────────────────────────────────── công thức
def _odds(p0, tyso):
    return tyso * p0 / (1 - p0 + tyso * p0)


@pytest.mark.parametrize("p1,p0,ty_le,ca,chung", [
    (_odds(0.15, 1.84), 0.15, 1 / 2, 273.8882, 273.8882), (_odds(0.15, 1.84), 0.15, 1 / 3, 200.0801, 400.1601),
    (_odds(0.15, 1.84), 0.15, 1 / 4, 175.2108, 525.6324), (0.08 * 1.33, 0.08, 0.35, 1440.440, 2675.103),
])
def test_hai_ty_le_khop_hmisc(p1, p0, ty_le, ca, chung):
    """Trước hiệu chỉnh liên tục, hai nhóm lệch nhau trùng Hmisc::bsamsize."""
    n = CMB.n_rct_iptw("nhi_phan", {"p0": p0, "p1": p1}, ty_le, 0.05, 0.8)
    assert (n * ty_le, n * (1 - ty_le)) == pytest.approx((ca, chung), abs=2e-3)


@pytest.mark.parametrize("p1,p0", [(0.70, 0.48), (0.1064, 0.08), (0.5, 0.3), (0.95, 0.85)])
def test_ty_le_mot_nua_ra_dung_cong_thuc_hai_nhom_bang_nhau(p1, p0):
    n, hc = G3.n_hai_ty_le_lech(p1, p0, 0.5)
    deu, hc_deu = G3.n_two_proportion_auto(p1, p0)
    assert hc is hc_deu and math.ceil(n / 2 - 1e-9) == deu


def test_hieu_chinh_lien_tuc_theo_nhom_nho_hon():
    """Nhóm nhỏ dưới 100 người thì hiệu chỉnh, dù cả mẫu lớn hơn 200."""
    p1, p0 = _odds(0.15, 1.84), 0.15
    assert G3.n_hai_ty_le_lech(p1, p0, 1 / 3)[1] is False  # 200 ca, 400 chứng
    n, hc = G3.n_hai_ty_le_lech(p1, p0, 0.1)  # 119 ca và 1.075 chứng
    assert hc is False and n * 0.1 > 100
    n, hc = G3.n_hai_ty_le_lech(p1, p0, 0.08)
    tho = CMB.n_rct_iptw("nhi_phan", {"p0": p0, "p1": p1}, 0.08, 0.05, 0.8)
    assert (hc, n) == (False, pytest.approx(tho)) and tho * 0.08 > 100
    n, hc = G3.n_hai_ty_le_lech(0.5, 0.3, 1 / 3)  # 69 người và 138 người: cả mẫu 207 người nhưng nhóm nhỏ dưới 100
    assert (hc, n) == (True, pytest.approx(228.1723, abs=1e-3))
    with pytest.raises(G3.InvalidEffectSizeError):
        G3.n_hai_ty_le_lech(0.3, 0.3, 0.35)


def _luc_dung(p1, p0, n1, n0):
    """Lực ĐÚNG của kiểm định khi bình phương có hiệu chỉnh Yates: cộng xác suất nhị thức của mọi bảng 2×2 bị bác bỏ."""
    nguong, n = NormalDist().inv_cdf(0.975) ** 2, n1 + n0
    b1 = [math.comb(n1, a) * p1 ** a * (1 - p1) ** (n1 - a) for a in range(n1 + 1)]
    b0 = [math.comb(n0, c) * p0 ** c * (1 - p0) ** (n0 - c) for c in range(n0 + 1)]
    luc = 0.0
    for a, xs1 in enumerate(b1):
        for c, xs0 in enumerate(b0):
            bien = n1 * n0 * (a + c) * (n - a - c)
            if bien and n * max(0, abs(a * (n0 - c) - (n1 - a) * c) - n / 2) ** 2 / bien > nguong:
                luc += xs1 * xs0
    return luc


@pytest.mark.parametrize("p1,p0,so_chung,nhom,luc", [(0.5, 0.3, 2, (77, 154), 0.8052), (0.5, 0.3, 3, (67, 201), 0.8001),
                                                    (0.6, 0.4, 2, (80, 160), 0.8121)])
def test_n_co_hieu_chinh_dat_dung_luc_da_dat(p1, p0, so_chung, nhom, luc):
    """Đối chiếu không qua công thức: liệt kê mọi bảng 2×2 thì N này đạt đúng mức 80% (cùng số với R 26/12/2026)."""
    ty_so_chenh = p1 / (1 - p1) / (p0 / (1 - p0))
    kq = G3.tinh_n_loi("case_control", "OR", ty_so_chenh, 0.05, 0.8, p0=p0,
                       chia={"kieu": "ca_chung", "so_chung": so_chung})
    assert kq["n_total"] == sum(nhom) and "hiệu chỉnh liên tục Fleiss" in kq["formula"]
    assert _luc_dung(p1, p0, *nhom) == pytest.approx(luc, abs=5e-4)


@pytest.mark.parametrize("ma,loai,hq,tham_so,chia,n,nhom", [
    ("case_control", "OR", 1.84, {"p0": 0.15}, CA_2, 603, [201, 402]),
    ("case_control", "OR", 1.84, {"p0": 0.15}, CA_3, 704, [176, 528]),
    ("cohort", "RR", 1.33, {"p0": 0.08}, L35, 4281, [1498, 2783]),
    ("cohort", "HR", 1.33, {"p_event": 0.10}, L35, 4250, [1488, 2762]),
    ("rct", "RR", 1.4583, {"p0": 0.48}, PB21, 192, [128, 64]),
    ("rct", "HR", 0.7, {"p_event": 0.3}, PB21, 927, [618, 309]),
    ("rct", "MD", 5, {"sd": 22}, PB21, 684, [456, 228]),
    ("rct", "ARR%", 20, {"p0": 0.6}, PB21, 240, [160, 80]),
])
def test_n_theo_dung_ty_le_hai_nhom(ma, loai, hq, tham_so, chia, n, nhom):
    kq = G3.tinh_n_loi(ma, loai, hq, 0.05, 0.8, chia=chia, **tham_so)
    assert kq["n_total"] == n and kq["n_per_group"] is None and CMB.so_tung_nhom(chia, n) == nhom
    deu = G3.tinh_n_loi(ma, loai, hq, 0.05, 0.8, **tham_so)
    assert deu["n_total"] < n and deu["n_per_group"] * 2 == deu["n_total"]
    assert CMB.ve_nhom_lech(chia, ma) in kq["formula"] and CMB.ve_nhom_lech(chia, ma) not in deu["formula"]


def test_arr_dat_nhom_can_thiep_dung_cho():
    """p1 của ARR% là tỷ lệ ở nhóm chứng: 2:1 cho nhóm can thiệp thì nhóm chứng chỉ chiếm một phần ba."""
    kq = G3.tinh_n_loi("rct", "ARR%", 10, 0.05, 0.8, p0=0.2, chia=PB21)
    n, _ = G3.n_hai_ty_le_lech(0.1, 0.2, 2 / 3)  # nhóm can thiệp 10%, chứng 20%
    assert kq["n_total"] == 3 * math.ceil(n / 3 - 1e-9)
    assert kq["n_total"] != 3 * math.ceil(G3.n_hai_ty_le_lech(0.2, 0.1, 2 / 3)[0] / 3 - 1e-9)


def test_cau_hieu_nguy_co_giu_ve_ty_le_hai_nhom():
    """Bản nộp viết lại câu công thức của bộ tính: vế nói phân bổ 2:1 không được rơi mất."""
    lech = CMB.cong_thuc_viet(G3.tinh_n_loi("rct", "ARR%", 20, 0.05, 0.8, p0=0.6, chia=PB21)["formula"])
    assert lech.startswith("công thức so sánh hai tỷ lệ (kiểm định z), tỷ lệ kỳ vọng 0,60 và 0,40; "
                           "phân bổ can thiệp:chứng là 2:1.")
    deu = CMB.cong_thuc_viet(G3.tinh_n_loi("rct", "ARR%", 20, 0.05, 0.8, p0=0.6)["formula"])
    assert deu.startswith("công thức so sánh hai tỷ lệ (kiểm định z), tỷ lệ kỳ vọng 0,60 và 0,40.") and "2:1" not in deu


def test_khong_kem_hon_va_hai_trung_binh_tinh_lai_bang_tay():
    ty = 2 / 3
    ni = G3.tinh_n_loi("rct", "NI_PROPORTION", 0.6, 0.025, 0.8, p0=0.6, margin=0.1, hypothesis_type="non_inferiority",
                       outcome_direction="higher_better", chia=PB21)
    tay = Z * (0.24 / ty + 0.24 / (1 - ty)) / 0.1 ** 2
    assert ni["n_total"] == 3 * math.ceil(tay / 3) == 849
    assert "phân bổ can thiệp:chứng là 2:1" in CMB.cong_thuc_viet(ni["formula"]).split("[CẦN")[0]
    khac = G3.tinh_n_loi("rct", "NI_PROPORTION", 0.9, 0.025, 0.8, p0=0.85, margin=0.05, chia=PB21,
                         hypothesis_type="non_inferiority", outcome_direction="higher_better")
    assert khac["n_total"] == 3 * math.ceil(Z * (0.09 / ty + 0.1275 / (1 - ty)) / 0.1 ** 2 / 3) == 408
    assert Z * 22 ** 2 * (1 / ty + 1 / (1 - ty)) / 25 == pytest.approx(683.7944, abs=1e-3)


def test_so_bien_co_cua_log_rank_theo_ty_le_nhom():
    """Schoenfeld: d = (zα/2+zβ)²/[p(1−p)·ln(HR)²]; hai nhóm bằng nhau là 4(…)²/ln(HR)²."""
    for w in (0.5, 0.35, 0.2):
        assert G3.n_log_rank(1 / 1.33, 0.05, 0.8, 0.1, w)[1] == math.ceil(Z / (w * (1 - w) * math.log(1.33) ** 2))


def test_cau_song_con_neu_n_mot_lan_bang_chu():
    """«= 425 biến cố → N=4250, N = 4723 người tham gia»: N hai lần, lần đầu là ký hiệu ghi chép."""
    ct = CMB.cong_thuc_viet(G3.tinh_n_loi("cohort", "HR", 1.33, 0.05, 0.8, p_event=0.1, chia=L35)["formula"])
    assert ct == ("phương pháp Schoenfeld cho kiểm định log-rank (35% người thuộc nhóm phơi nhiễm): cần d = "
                  "(zα/2+zβ)²/[0,35 × 0,65 × ln(HR)²] = 425 biến cố, tương ứng 4250 người")
    cau = G7.cau_co_mau_g7(ct, "N = 4723 người tham gia", "với HR = 1,33")
    assert "tương ứng 4250 người. Cỡ mẫu chốt: N = 4723 người tham gia" in cau
    ha = CMB.cong_thuc_viet(G3.tinh_n_loi("rct", "HR", 0.7, 0.05, 0.8, p_event=0.3, chia=PB21)["formula"])
    assert "(phân bổ can thiệp:chứng là 2:1): cần d = " in ha and "→" not in ha
    assert "387 biến cố, tương ứng 3870 người" in CMB.cong_thuc_viet(
        "Schoenfeld log-rank, hai nhóm bằng nhau: d = 4(zα/2+zβ)²/ln(HR)² = 387 biến cố → N=3870")


def test_nhom_chung_cua_thu_nghiem_goi_mot_ten():
    ct = CMB.cong_thuc_viet(G3.tinh_n_loi("rct", "RR", 1.4583, 0.05, 0.8, p0=0.48)["formula"])
    assert "0,48 ở nhóm chứng)" in ct and "/" not in ct.split("Đã áp")[0]


@pytest.mark.parametrize("chia,ve", [(DEU, "chia đều 2 nhóm"), ({"kieu": "deu", "so_nhom": 4}, "chia đều 4 nhóm"),
                                     (PB21, "chia đúng tỷ lệ phân bổ 2:1"), (CA_2, "đủ 2 chứng cho mỗi ca"),
                                     ({"kieu": "bo_ghep", "so_chung": 5}, "đủ 5 chứng cho mỗi ca")])
def test_ly_do_lam_tron_n(chia, ve):
    assert CMB.ve_lam_tron(chia) == ve


# ─────────────────────────────────────────────────────────────── đọc tỷ lệ từ lời khai và từ đề cương
@pytest.mark.parametrize("tho,w", [("0,35", 0.35), (0.35, 0.35), ("0.35", 0.35), ("2:1", 2 / 3), (" 1 : 2 ", 1 / 3),
                                   ("[CẦN tỷ lệ phơi nhiễm]", None), (None, None)])
def test_doc_ty_le_nhom(tho, w):
    assert G3.doc_ty_le_nhom(tho) == (None if w is None else pytest.approx(w))


@pytest.mark.parametrize("tho", [0, 1, "1,2", "0:1", -0.3])
def test_ty_le_nhom_ngoai_mien_thi_bao_loi(tho):
    with pytest.raises(G3.InvalidEffectSizeError):
        G3.doc_ty_le_nhom(tho)


@pytest.mark.parametrize("chu,m", [
    ("tỷ lệ 2 chứng : 1 ca", 2), ("2 chứng cho mỗi ca", 2), ("3 chứng/ca", 3), ("mỗi ca chọn 4 chứng", 4),
    ("1 ca : 2 chứng", 2), ("mỗi ca ghép với 2 chứng", 2), ("Chọn 2 chứng trên một ca", 2),
    ("2 chứng cho mỗi ca; nơi khác ghi 3 chứng cho mỗi ca", None), ("chứng khám cùng tuần với ca", None), ("", None),
])
def test_so_chung_moi_ca_doc_tu_loi_g1(chu, m):
    assert KDT.so_chung_moi_ca_g1({"control_source": chu}) == m


@pytest.mark.parametrize("chu,pb", [
    ("Ngẫu nhiên phân tầng, tỷ lệ 2:1, khối 6", (2, 1)), ("tỷ lệ 1:1", (1, 1)), ("tỷ lệ 1:1:1 cho ba nhóm", None),
    ("2:1 ở giai đoạn một, 1:1 ở giai đoạn hai", None), ("bốc thăm phong bì kín", None),
    ("mở phong bì lúc 08:30", None),
])
def test_ty_le_phan_bo_doc_tu_loi_g1(chu, pb):
    assert KDT.ty_le_phan_bo_g1({"randomisation": chu}) == pb


def test_loi_khai_o_g3_thang_loi_g1():
    g1 = {"control_source": GHEP_2_1}
    assert G3.chia_hai_nhom_khai("case_control", {}, g1) == CA_2
    assert G3.chia_hai_nhom_khai("case_control", {"so_chung_moi_ca": 3}, g1) == CA_3
    assert G3.chia_hai_nhom_khai("case_control", {"so_chung_moi_ca": 1}, g1) is None
    assert G3.chia_hai_nhom_khai("case_control", {}, {}) is None
    rct = {"randomisation": "tỷ lệ 2:1"}
    assert G3.chia_hai_nhom_khai("rct", {}, rct) == PB21 and G3.chia_hai_nhom_khai("rct", {}, {}) is None
    assert G3.chia_hai_nhom_khai("rct", {"ty_le_nhom": "1:1"}, rct) is None
    # thuần tập: tỷ lệ phơi nhiễm không phải tỷ lệ phân bổ, không đọc từ `randomisation`
    assert G3.chia_hai_nhom_khai("cohort", {}, rct) is None
    assert G3.chia_hai_nhom_khai("cohort", {"ty_le_nhom": "0,35"}, {}) == L35
    assert G3.chia_hai_nhom_khai("cohort", {"ty_le_nhom": 0.5}, {}) is None
    assert G3.chia_hai_nhom_khai("cross_sectional", {"ty_le_nhom": 0.35}, {}) is None
    with pytest.raises(G3.InvalidEffectSizeError):
        G3.chia_hai_nhom_khai("case_control", {"so_chung_moi_ca": 1.5}, {})


def test_ghep_cap_ca_the_cung_doc_so_chung_tu_g1():
    meta = {"gate_params": {"G1": {"matching_type": "individual", "control_source": "2 chứng cho mỗi ca"}}}
    assert G3.tham_so_ghep_ca_the("case_control", meta, {"phi": 0.2}) == {"so_chung": 2, "phi": 0.2}
    assert G3.tham_so_ghep_ca_the("case_control", meta, {"so_chung_moi_ca": 3, "phi": 0.2})["so_chung"] == 3


# ─────────────────────────────────────────────────────────────── chạy G3 thật
def _chay(tmp_path, monkeypatch, ma, g3, *them, g1=None):
    st = f"THU-LECH-{ma}"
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
    return (d, (d / f"G3_A4_SAMPLE_SIZE_{st}.md").read_text(encoding="utf-8"),
            json.loads((d / "G3_checkpoint.json").read_text(encoding="utf-8")))


LENH_OR = ("--effect-size", "1.84", "--effect-type", "OR", "--p0", "0.15", "--dropout", "0.05")
LENH_RR = ("--effect-size", "1.33", "--effect-type", "RR", "--p0", "0.08", "--dropout", "0.1")


def test_benh_chung_doc_2_chung_moi_ca_tu_de_cuong(tmp_path, monkeypatch):
    _, van, cp = _chay(tmp_path, monkeypatch, "case_control", {}, *LENH_OR, g1={"control_source": GHEP_2_1})
    assert (cp["n_total"], cp["n_adjusted"], cp["n_per_group"], cp["chia_nhom"]) == (603, 636, None, CA_2)
    assert f"| Số chứng cho mỗi ca | 2 | {G3.NGUON_LOI_G1}" in van
    assert "**636 người tham gia** (212 ca và 424 chứng" in van and "mỗi nhóm" not in van.split("## PHẦN 3")[0]
    assert cp["nguon_tham_so"]["so_chung_moi_ca"] == G3.NGUON_LOI_G1
    nhay = van.split("## PHẦN 3")[1].split("## PHẦN 4")[0]  # ô cơ sở của bảng độ nhạy là đúng N này
    assert re.search(r"^\|[^|\n]*80[^|\n]*\|[^|\n]*\|[^|\n]*603[^|\n]*\|", nhay, re.M), nhay


def test_thuan_tap_khai_35_phan_tram_phoi_nhiem(tmp_path, monkeypatch):
    g3 = {"ty_le_nhom": 0.35, "ty_le_nhom_source": "Sổ khám 2025 (thử)"}
    _, van, cp = _chay(tmp_path, monkeypatch, "cohort", g3, *LENH_RR)
    assert (cp["n_total"], cp["n_adjusted"], cp["chia_nhom"]) == (4281, 4757, L35)
    assert "| Tỷ lệ người thuộc nhóm phơi nhiễm | 35% | Sổ khám 2025 (thử) |" in van
    assert "35% người thuộc nhóm phơi nhiễm" in cp["formula_used"] and "Khi hai nhóm không bằng nhau" not in van


def test_thuan_tap_chua_khai_thi_in_bang_n_theo_ty_le_va_moi_dong_dung_bang_n_khi_khai(tmp_path, monkeypatch):
    _, van, cp = _chay(tmp_path / "a", monkeypatch, "cohort", {}, *LENH_RR)
    assert cp["chia_nhom"] == DEU and "gate_params.G3.ty_le_nhom" in van
    bang = {int(m[1]): int(m[2]) for m in re.finditer(r"^\| (\d+)% \| \d+ \| (\d+) \| ×", van, re.M)}
    assert bang == {50: cp["n_total"], 40: 4079, 30: 4613, 20: bang[20], 10: 10524}
    _, _, khai = _chay(tmp_path / "b", monkeypatch, "cohort", {"ty_le_nhom": 0.3}, *LENH_RR)
    assert khai["n_total"] == bang[30]


def test_thu_nghiem_2_1_lam_tron_theo_vong_phan_bo(tmp_path, monkeypatch):
    lenh = ("--effect-size", "1.4583", "--effect-type", "RR", "--p0", "0.48", "--dropout", "0.1")
    _, van, cp = _chay(tmp_path, monkeypatch, "rct", {}, *lenh, g1={"randomisation": "Ngẫu nhiên tỷ lệ 2:1, khối 6"})
    assert cp["chia_nhom"] == {"kieu": "lech", "ty_le": pytest.approx(2 / 3), "phan_bo": [2, 1]}
    assert (cp["n_total"], cp["n_adjusted"]) == (192, 216)  # 192 ÷ 0,9 = 213,3 ⇒ 214, lên 216 cho tròn vòng 3 người
    assert "| Tỷ lệ phân bổ can thiệp:chứng | 2:1 | [CẦN" in van
    assert "phân bổ can thiệp:chứng là 2:1, 144 người ở nhóm can thiệp và 72 người ở nhóm chứng" in van


def test_theo_cum_va_phan_bo_2_1_thi_bang_do_nhay_van_neo_dung_n(tmp_path, monkeypatch):
    """Có hệ số cụm thì N làm tròn theo vòng phân bổ 3 người; bảng độ nhạy từng làm tròn theo hai nhóm bằng nhau nên ô
    cơ sở lệch N, và câu ghi «cho chia đều 3 nhóm»."""
    lenh = ("--effect-size", "0.7", "--effect-type", "HR", "--p-event", "0.3", "--dropout", "0", "--icc", "0.02",
            "--cluster-size", "20")
    _, van, cp = _chay(tmp_path, monkeypatch, "rct", {}, *lenh, g1={"randomisation": "tỷ lệ 2:1"})
    assert cp["n_total"] == 1281 and "Làm tròn 1280 lên 1281 cho chia đúng tỷ lệ phân bổ 2:1." in cp["formula_used"]
    assert "N=927. Đã áp design effect cụm" in cp["formula_used"]
    nhay = van.split("## PHẦN 3")[1].split("## PHẦN 4")[0]
    assert re.search(r"^\| 80%[^|\n]*\|[^|\n]*\| 1281 \|", nhay, re.M), nhay


# ─────────────────────────────────────────────────────────────── cổng G3
def _cham(cp, g3, g1=None):
    ra = GQ3.evaluate_g3_quality(study="S", checkpoint=cp, artifact_path=Path("/khong/co"), g0_checkpoint={},
                                 g1_checkpoint={}, meta={"gate_params": {"G1": g1 or {}, "G3": g3}})
    return {c["id"]: c for c in ra["automatic_criteria"]}


def _cp(ma, chia, **k):
    return {"design_code": ma, "effect_type": "RR", "effect_val": 1.33, "alpha": 0.05, "power": 0.8, "p0": 0.08,
            "n_total": 600, "n_adjusted": 600, "dropout": 0.0, "chia_nhom": chia,
            "n_per_group": CMB.n_moi_nhom(chia, 600), **k}


@pytest.mark.parametrize("ma,chia,g3,co", [
    ("cohort", DEU, {}, "chưa khai nên N lấy một nửa"), ("cohort", L35, {}, "tỷ lệ người thuộc nhóm phơi nhiễm"),
    ("rct", PB21, {}, "lý do phân bổ hai nhóm không bằng nhau"),
    ("cohort", DEU, {"ty_le_nhom_source": NGUON}, None), ("cohort", L35, {"ty_le_nhom_source": NGUON}, None),
    ("rct", PB21, {"ty_le_nhom_source": NGUON}, None), ("rct", DEU, {}, None), ("case_control", CA_2, {}, None),
])
def test_cong_doi_nguon_cua_ty_le_hai_nhom(ma, chia, g3, co):
    tc = _cham(_cp(ma, chia), {"p0_source": NGUON, **g3})["G3-AUTO-08"]
    if co:
        assert tc["status"] == "REVIEW" and co in tc["evidence"]
    else:
        assert "nhóm phơi nhiễm" not in tc["evidence"] and "không bằng nhau" not in tc["evidence"]


def test_bo_tinh_bien_the_khai_ty_le_rieng_thi_cong_khong_hoi_lai():
    g1 = {"bien_the_thiet_ke": {"ma": "competing_risks", "co_mau": {"tham_so": {
        "shr": 1.33, "psi": 0.085, "ty_le_nhom": 0.3, "alpha": 0.05, "luc": 0.8}}}}
    bt = BTTK.co_mau_cho_g3({"gate_params": {"G1": g1}}, luc=0.8, alpha=0.05)
    n = bt["n"]
    cp = _cp("cohort", bt["phan_bo"], bien_the_co_mau=bt, n_total=n, n_adjusted=n, n_per_group=None, effect_type="HR",
             p_event=0.085)
    assert bt["phan_bo"] == {"kieu": "lech", "ty_le": 0.3}
    ra = _cham(cp, {}, g1)["G3-AUTO-08"]["evidence"]
    assert "ty_le_nhom" not in ra, ra
    khong_bien_the = {k: v for k, v in cp.items() if k != "bien_the_co_mau"}
    assert "ty_le_nhom" in _cham(khong_bien_the, {})["G3-AUTO-08"]["evidence"]


def test_ca_thuan_tap_khong_chia_nhom_thi_cong_khong_nhan_doi():
    """N của ca–thuần tập là tiểu thuần tập cộng mọi ca ở ngoài: `n_per_group` bằng N, cổng từng đòi N gấp đôi."""
    g1 = {"bien_the_thiet_ke": {"ma": "case_cohort", "co_mau": {"tham_so": {
        "hr": 1.33, "ty_le_nhom": 0.35, "ty_le_bien_co": 0.08, "ty_le_lay_mau": 0.1, "alpha": 0.05, "luc": 0.8}}}}
    bt = BTTK.co_mau_cho_g3({"gate_params": {"G1": g1}}, luc=0.8, alpha=0.05)
    n = bt["n"]
    cp = _cp("cohort", bt["phan_bo"], bien_the_co_mau=bt, n_total=n, n_adjusted=n, effect_type="HR", p_event=0.08,
             n_per_group=CMB.n_moi_nhom(bt["phan_bo"], n))
    assert bt["phan_bo"] == {"kieu": "khong_chia"} and cp["n_per_group"] == n
    assert "n_per_group" not in _cham(cp, {}, g1)["G3-AUTO-09"]["evidence"]


@pytest.mark.parametrize("ma,chia,g1,co", [
    ("case_control", DEU, {"control_source": GHEP_2_1}, "G1 chọn 2 chứng cho mỗi ca nhưng N tính theo 1 chứng mỗi ca"),
    ("case_control", CA_3, {"control_source": GHEP_2_1}, "N tính theo 3 chứng mỗi ca"),
    ("case_control", CA_2, {"control_source": GHEP_2_1}, None), ("case_control", CA_2, {}, None),
    ("rct", DEU, {"randomisation": "tỷ lệ 2:1"}, "phân bổ can thiệp:chứng là 2:1 nhưng N tính với 50%"),
    ("rct", PB21, {"randomisation": "tỷ lệ 1:1"}, "phân bổ can thiệp:chứng là 1:1 nhưng N tính với 66,7%"),
    ("rct", PB21, {"randomisation": "tỷ lệ 2:1"}, None),
    ("rct", {"kieu": "deu", "so_nhom": 4}, {"randomisation": "tỷ lệ 2:1"}, None),
])
def test_cong_bat_ty_le_khac_loi_de_cuong(ma, chia, g1, co):
    tc = _cham(_cp(ma, chia), {"p0_source": NGUON, "ty_le_nhom_source": NGUON}, g1)["G3-AUTO-09"]
    assert (co in tc["evidence"] and tc["status"] == "REVIEW") if co else "nhưng N tính" not in tc["evidence"]
    assert "\n" not in tc["action"]


@pytest.mark.parametrize("v,de_nghi", [("0,35", "0.35"), ("35%", "0.35"), (35, "0.35"), ("1:0", "tỷ lệ phân bổ (2:1)"),
                                       (0, ""), (1, ""), (True, ""), ("nhiều", "")])
def test_cua_vao_chan_ty_le_nhom_ghi_sai(v, de_nghi):
    loi = [x for x in CV.kiem_khoi("G3", {"ty_le_nhom": v}) if x.muc == CV.LOI]
    assert len(loi) == 1 and de_nghi in loi[0].de_nghi


@pytest.mark.parametrize("v", [0.35, "0.35", "2:1", "1:2", "[CẦN tỷ lệ phơi nhiễm]", None])
def test_cua_vao_nhan_ty_le_nhom_dang_so_va_dang_2_1(v):
    """Ô này nhận cả số lẫn «2:1»; bản nháp khai kiểu chuỗi nên chặn mọi đề tài ghi số 0.35."""
    assert not [x for x in CV.kiem_khoi("G3", {"ty_le_nhom": v}) if x.muc == CV.LOI]


# ─────────────────────────────────────────────────────────────── đổi tỷ lệ thì G3 tính lại
@pytest.mark.parametrize("cp,g3,doi", [
    (_cp("cohort", DEU), {"ty_le_nhom": 0.35}, True), (_cp("cohort", L35), {"ty_le_nhom": 0.35}, False),
    (_cp("cohort", L35), {"ty_le_nhom": 0.5}, True), (_cp("cohort", DEU), {"ty_le_nhom": 0.5}, False),
    (_cp("cohort", L35), {}, False), (_cp("cohort", L35), {"ty_le_nhom": 7}, False),
    (_cp("rct", PB21), {"ty_le_nhom": "2:1"}, False), (_cp("rct", DEU), {"ty_le_nhom": "2:1"}, True),
    (_cp("case_control", DEU), {"so_chung_moi_ca": 2}, True),
    (_cp("case_control", CA_2), {"so_chung_moi_ca": 2}, False),
    (_cp("case_control", {"kieu": "bo_ghep", "so_chung": 2}, ghep_ca_the={"so_chung_moi_ca": 2, "phi": 0.2}),
     {"so_chung_moi_ca": 3}, True),
    (_cp("case_control", {"kieu": "bo_ghep", "so_chung": 2}, ghep_ca_the={"so_chung_moi_ca": 2, "phi": 0.2}),
     {"so_chung_moi_ca": 2}, False),
    # bộ tính của biến thể tự khai tỷ lệ; thiết kế một nhóm không đọc hai khoá này
    (_cp("cohort", {"kieu": "lech", "ty_le": 0.3}, bien_the_co_mau={"ma": "competing_risks"}), {"ty_le_nhom": 0.4},
     False),
    (_cp("cross_sectional", {"kieu": "khong_chia"}), {"ty_le_nhom": 0.35, "so_chung_moi_ca": 2}, False),
])
def test_doi_ty_le_hai_nhom_thi_g3_phai_chay_lai(tmp_path, cp, g3, doi):
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps(cp, ensure_ascii=False), encoding="utf-8", newline="\n")
    lech = [d["khoa"] for d in RP._g3_lech_dau_vao_chi_tiet(tmp_path, {"gate_params": {"G3": g3}})]
    co = [k for k in lech if k.rsplit(".", 1)[-1] in ("ty_le_nhom", "so_chung_moi_ca")]
    assert bool(co) is doi, lech


@pytest.mark.parametrize("khoa", ["ty_le_nhom", "so_chung_moi_ca"])
def test_doi_ty_le_hai_nhom_thi_ban_ghi_khong_ap_duoc_het_hieu_luc(tmp_path, khoa):
    """Bản ghi «G3 đã chạy lại mà không áp được» gắn với đúng bộ đầu vào: đổi tỷ lệ hai nhóm thì phải thử lại."""
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps(_cp("cohort", DEU)), encoding="utf-8", newline="\n")
    dau = [RP._g3_dau_van_tay_ghim(tmp_path, {"gate_params": {"G3": {"p0": 0.08, khoa: v}}}) for v in (2, 3)]
    assert dau[0] != dau[1]


def test_chu_ky_luot_tinh_g3_gom_cach_chia_hai_nhom(tmp_path):
    chu_ky = set()
    for chia in (DEU, L35):
        (tmp_path / "G3_checkpoint.json").write_text(json.dumps({**_cp("cohort", DEU), "chia_nhom": chia}),
                                                     encoding="utf-8", newline="\n")
        chu_ky.add(RP._g3_chu_ky_checkpoint(tmp_path))
    assert len(chu_ky) == 2


# ─────────────────────────────────────────────────────────────── đề cương nộp hội đồng
class _TrichDan:
    def nguon(self, s):
        m = re.match(r"PMID:?\s*\d+\s*\(([^)]*)\)", str(s or ""))
        return (f"{m[1]} [2]", "") if m else ("", str(s or ""))


def _dc(ma, g3):
    return SimpleNamespace(thiet_ke=ma, g3=g3, td=_TrichDan())


@pytest.mark.parametrize("ma,chia,g3,cau", [
    ("case_control", CA_2, {}, ["Phép tính dùng 2 chứng cho mỗi ca."]),
    ("cohort", L35, {"ty_le_nhom_source": "Giả định 35% — chưa có số liệu tại cơ sở"},
     ["Tỷ lệ người thuộc nhóm phơi nhiễm dự kiến là 35%, căn cứ: giả định 35% — chưa có số liệu tại cơ sở."]),
    ("cohort", L35, {"ty_le_nhom_source": "PMID: 12345678 (Trần 2020)"},
     ["Tỷ lệ người thuộc nhóm phơi nhiễm dự kiến là 35%, căn cứ: Trần 2020 [2]."]),
    ("rct", PB21, {"ty_le_nhom_source": "Cần thêm số liệu an toàn của thuốc mới"},
     ["Lý do phân bổ can thiệp:chứng theo tỷ lệ 2:1: cần thêm số liệu an toàn của thuốc mới."]),
    ("rct", PB21, {}, [f"Lý do phân bổ can thiệp:chứng theo tỷ lệ 2:1: {SDC.CHAM}."]),
    ("rct", DEU, {}, []), ("cohort", DEU, {"ty_le_nhom_source": NGUON}, []),
])
def test_de_cuong_noi_ty_le_hai_nhom_va_ly_do(ma, chia, g3, cau):
    assert SDC._cau_ty_le_nhom(_dc(ma, g3), {"chia_nhom": chia, "n_total": 600}) == cau


def _doan_dc(ma, chia, **cp):
    """Trọn đoạn cỡ mẫu của đề cương nộp."""
    n = SimpleNamespace(thiet_ke=ma, g1={}, td=SDC.TrichDan({}, []), s=lambda *a: "", meta={},
                        g3={"ty_le_nhom_source": "Sổ khám 2025 (thử)"},
                        g3cp={**_cp(ma, chia), "confirmed_n": 666, "n_adjusted": 666, "dropout": 0.1, **cp})
    return " ".join(SDC.doan_co_mau(n))


def test_doan_co_mau_cua_de_cuong_noi_dung_ty_le_hai_nhom():
    rr = _doan_dc("cohort", L35)
    assert "Cỡ mẫu tính được là 600 người" in rr and "mỗi nhóm" not in rr
    assert rr.count("Tỷ lệ người thuộc nhóm phơi nhiễm dự kiến là 35%, căn cứ: sổ khám 2025 (thử).") == 1
    lon = _doan_dc("cohort", L35, n_total=4281, n_adjusted=4757, confirmed_n=4757)  # một câu, một cách viết số nghìn
    assert "4.281 người (tính với 35% thuộc nhóm phơi nhiễm, khoảng 1.498 người)" in lon
    hr = _doan_dc("cohort", L35, effect_type="HR", p_event=0.1)
    assert "Schoenfeld" in hr and "hai nhóm bằng nhau" not in hr and "Cỡ mẫu tính được là 600 người" in hr
    deu = _doan_dc("cohort", DEU, effect_type="HR", p_event=0.1)
    assert "tính theo hai nhóm bằng nhau. Cỡ mẫu tính được là 600 người." in deu and "căn cứ" not in deu
    assert "Phép tính dùng 2 chứng cho mỗi ca." in _doan_dc("case_control", CA_2, effect_type="OR", p0=0.15)


def test_de_cuong_khong_nhac_ty_le_khi_bo_tinh_hay_ghep_cap_da_noi():
    for them in ({"bien_the_co_mau": {"n": 600}}, {"ghep_ca_the": {"so_chung_moi_ca": 2}}):
        assert SDC._cau_ty_le_nhom(_dc("cohort", {}), {"chia_nhom": L35, "n_total": 600, **them}) == []


# ─────────────────────────────────────────────────────────────── bản thảo G7
@pytest.mark.parametrize("ma,chia,n,chu", [
    ("rct", DEU, 218, "109 người mỗi nhóm"),
    ("rct", {"kieu": "deu", "so_nhom": 4}, 676, "169 người mỗi nhóm, bốn nhóm"),
    ("rct", {"kieu": "trinh_tu", "so_nhom": 2}, 74, "37 người mỗi trình tự"),
    ("rct", PB21, 240, "160 người ở nhóm can thiệp và 80 người ở nhóm chứng"),
    ("cohort", L35, 4757, "khoảng 1665 người thuộc nhóm phơi nhiễm"),
    ("case_control", CA_2, 636, "212 ca và 424 chứng"),
    ("case_control", {"kieu": "bo_ghep", "so_chung": 2}, 786, "262 ca và 524 chứng"),
    ("rct", DEU, 219, "khoảng 110 người mỗi nhóm"), ("cohort", {"kieu": "khong_chia"}, 188, ""),
    ("rct", {"kieu": "buoc_thang"}, 1200, ""),
])
def test_so_nguoi_tung_nhom_cua_ban_thao(ma, chia, n, chu):
    assert CMB.cau_tung_nhom(chia, n, ma) == chu
    assert G7.nhom_co_mau_g7({"chia_nhom": chia}, n, ma) == chu


def test_doan_co_mau_neu_so_nguoi_tung_nhom_mot_lan():
    ct = "công thức so sánh hai tỷ lệ (OR = 1,84; 2 chứng cho mỗi ca)"
    ra = G7.chi_tiet_co_mau_g7(636, "5%", "α = 0,05 (hai phía)", 0.8, cong_thuc=ct, don_vi="người tham gia",
                               nhom="212 ca và 424 chứng")
    assert ra.startswith("N = 636 người tham gia (212 ca và 424 chứng; bao gồm bù thất lạc 5%), α = 0,05")
    # không bù mất theo dõi: N trùng N của bộ tính, lời bộ tính đã kể hai nhóm
    da = G7.chi_tiet_co_mau_g7(60, G7.KHONG_BU_THAT_LAC, "α = 0,05", 0.8, cong_thuc="60 người (30 mỗi nhóm)",
                               don_vi="người tham gia", nhom="30 người mỗi nhóm")
    assert "(không bù thất lạc)" in da and "30 người mỗi nhóm" not in da
    chua = G7.chi_tiet_co_mau_g7(60, G7.KHONG_BU_THAT_LAC, "α = 0,05", 0.8, cong_thuc="khoảng 30 cụm",
                                 don_vi="người tham gia", nhom="30 người mỗi nhóm")
    assert "(30 người mỗi nhóm; không bù thất lạc)" in chua


@pytest.mark.parametrize("g3,g1,ve", [
    ("Tỷ lệ kiểm soát huyết áp", {"name": "tỷ lệ kiểm soát huyết áp"}, " cho kết cục chính (tỷ lệ kiểm soát huyết áp)"),
    ("Số liều bỏ lỡ (chỉ số tuân thủ)", {"name": "Số liều bỏ lỡ (chỉ số tuân thủ)"},
     " cho kết cục chính (số liều bỏ lỡ)"),
    ("Gãy cổ xương đùi", {"name": "Gãy xương mọi vị trí"}, " cho kết cục (gãy cổ xương đùi)"),
    ("Gãy xương", "Gãy xương", " cho kết cục chính (gãy xương)"),
    ("[CẦN kết cục]", {"name": "Gãy xương"}, ""), (None, {"name": "Gãy xương"}, ""), ({"ten": "x"}, {}, ""),
])
def test_ket_cuc_lam_can_cu_tinh_co_mau(tmp_path, g3, g1, ve):
    meta = {"gate_params": {"G1": {"primary_outcome": g1}, "G3": {"powered_for_outcome": g3}}}
    (tmp_path / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    CS.xoa_dem()
    assert G7.ket_cuc_co_mau_g7(tmp_path) == ve
    cau = G7.cau_co_mau_g7("công thức so sánh hai tỷ lệ", "N = 218", "với RR = 1,46", ve)
    assert cau.startswith(f"Cỡ mẫu được tính{ve} theo công thức so sánh hai tỷ lệ, N = 218")


def test_ban_nop_van_bo_ten_bo_tinh_khi_co_ket_cuc():
    for dau in ("Cỡ mẫu được tính ", "Cỡ mẫu được tính cho kết cục chính (huyết áp tâm trương) "):
        cu = f"{dau}theo bộ tính của biến thể thử nghiệm bắt chéo (AB/BA) — Julious 2004: 66 người"
        assert BN._CO_MAU_BIEN_THE.sub(r"\1theo ", cu) == f"{dau}theo Julious 2004: 66 người"


def test_ban_thao_in_ket_cuc_va_so_nguoi_tung_nhom():
    from tests.test_g7_hoan_thien_20261004 import _sinh  # noqa: PLC0415

    van = _sinh(formula_used="công thức so sánh hai tỷ lệ (RR = 0,80)", ty_le_bu=0.0909,
                ket_cuc_co_mau=" cho kết cục chính (gãy xương)", nhom_co_mau="khoảng 39 người thuộc nhóm phơi nhiễm",
                co_so_co_mau=" Tỷ lệ nền là giả định: 8%.")
    assert "Cỡ mẫu được tính cho kết cục chính (gãy xương) theo công thức so sánh hai tỷ lệ" in van
    assert ". Tỷ lệ nền là giả định: 8%.  \n" in van
    assert re.search(r"N = 110 [^(\n]*\(khoảng 39 người thuộc nhóm phơi nhiễm; bao gồm bù thất lạc [^)]*\)", van)
    tran = _sinh(formula_used="công thức so sánh hai tỷ lệ (RR = 0,80)", ty_le_bu=0.0909)
    assert "Cỡ mẫu được tính theo công thức so sánh hai tỷ lệ" in tran and "thuộc nhóm phơi nhiễm; bao" not in tran


@pytest.mark.parametrize("nguon,cau", [
    ("Giả định 8% gãy xương ở người không dùng thuốc — chưa có số liệu tại cơ sở",
     " Tỷ lệ X là giả định: 8% gãy xương ở người không dùng thuốc (chưa có số liệu tại cơ sở)."),
    ("Giả định: độ lệch chuẩn 20 mmHg — chưa có nguồn y văn; dùng cho bộ tính đo lặp",
     " Tỷ lệ X là giả định: độ lệch chuẩn 20 mmHg (chưa có nguồn y văn)."),
    ("Giả định ψ = 8,5% (mất dấu 10%) — chưa có số liệu",
     " Tỷ lệ X là giả định: ψ = 8,5% (mất dấu 10%); chưa có số liệu."),
    ("PMID: 35342691 (Bhandari 2022, TEXT4BP) — tỷ lệ ở nhóm chứng 48%", " Tỷ lệ X lấy theo PMID: 35342691."),
    ("Sổ khám 2025 của phòng khám", " Tỷ lệ X: sổ khám 2025 của phòng khám."),
    ("Không phải tỷ lệ ước lượng — theo thiết kế", ""), ("[CẦN nguồn]", ""), (None, ""), ("Không áp dụng", ""),
])
def test_cau_noi_co_so_cua_mot_gia_dinh(nguon, cau):
    assert G7._cau_co_so_gia_dinh("Tỷ lệ X", nguon) == cau


TU_CHUNG = {"so_chung_moi_ca": 2, "tu_doi_chung": {"chung": "cửa sổ đối chứng"}}


@pytest.mark.parametrize("ma,cp,co,khong", [
    ("cohort", {"effect_type": "RR", "chia_nhom": L35},
     ["Tỷ lệ kết cục ở nhóm không phơi nhiễm là giả định: p0", "người thuộc nhóm phơi nhiễm là giả định: pn"],
     ["sd", "pe"]),
    ("cohort", {"effect_type": "RR", "chia_nhom": DEU}, ["p0"], ["pn"]),
    ("cohort", {"effect_type": "HR", "chia_nhom": L35},
     ["Tỷ lệ biến cố trong thời gian theo dõi là giả định: pe", "pn"], ["p0"]),
    ("rct", {"effect_type": "MD", "chia_nhom": PB21},
     ["Độ lệch chuẩn dùng trong phép tính là giả định: sd", "Lý do phân bổ hai nhóm không bằng nhau là giả định: pn"],
     ["p0"]),
    ("case_control", {"effect_type": "OR", "chia_nhom": CA_2},
     ["Tỷ lệ phơi nhiễm ở nhóm chứng là giả định: p0"], ["pn"]),
    ("case_control", {"effect_type": "OR", "chia_nhom": {"kieu": "tu_doi_chung"}, "ghep_ca_the": TU_CHUNG},
     ["Tỷ lệ phơi nhiễm ở các cửa sổ đối chứng"], ["nhóm chứng"]),
    # p0 của bộ tính mang nghĩa riêng (tỷ lệ người mang alen, tỷ suất nền, giai đoạn trước) thì không gọi là nhóm chứng
    ("cohort", {"effect_type": "RR", "chia_nhom": DEU, "bien_the_co_mau": {"ma": "before_after"}}, [], ["p0", "pn"]),
    ("cohort", {"effect_type": "RR", "chia_nhom": L35, "bien_the_co_mau": {"ma": "propensity_weighting"}},
     ["p0"], ["pn"]),
])
def test_ban_thao_neu_co_so_cua_gia_dinh_dung_cong_thuc(tmp_path, ma, cp, co, khong):
    nguon = {"p0": "p0", "p_event": "pe", "sd": "sd", "ty_le_nhom": "pn"}
    g3 = {f"{k}_source": f"Giả định {v}" for k, v in nguon.items()}
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G3": g3}}), encoding="utf-8", newline="\n")
    CS.xoa_dem()
    van = G7.co_so_gia_dinh_co_mau_g7(tmp_path, cp, ma)
    assert all(x in van for x in co) and not any(re.search(rf"\b{x}\b", van) for x in khong), van
    assert van in G7.cau_co_mau_g7("công thức x", "N = 100", "với RR = 2", co_so=van)
