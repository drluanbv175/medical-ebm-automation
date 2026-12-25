"""Số in trên hình là số của bảng và của bài (25/12/2026).

So 789 bộ «ước lượng (khoảng tin cậy)» trên hình của 59 bài giả lập với chữ của chính bài ấy: 14 bài có bộ số khác
nhau. Hình rừng in cứng hai chữ số lẻ và làm tròn trên trị nhị phân (cận 1,095 thành «1,09», cận 1,003 thành «1,00»);
hình ROC và hình hiệu chuẩn tự tính khoảng tin cậy DeLong trong khi bảng in khoảng Hanley–McNeil. Lúc sửa còn thấy
hai người cùng giá trị ở mọi yếu tố ra nguy cơ khác nhau ở bit cuối, mất hạng trùng, nên thống kê C lệch ở chữ số lẻ thứ
tư, có khi thứ ba.
"""
from __future__ import annotations

import json
import re
import sys
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("matplotlib")
import matplotlib  # noqa: E402

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]

import ban_nop_g7 as BN  # noqa: E402
import bieu_do_ban_do as BBD  # noqa: E402
import bieu_do_bao_cao as BB  # noqa: E402
import bieu_do_chan_doan as CD  # noqa: E402
import bieu_do_chung as BC  # noqa: E402
import bieu_do_do_luong as DL  # noqa: E402
import bieu_do_gop as GP  # noqa: E402
import bieu_do_hoi_quy as HQ  # noqa: E402
import bieu_do_mo_ta as MT  # noqa: E402
import bieu_do_song_con as SC  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import phan_tich_thiet_ke_dac_thu as PT  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
from quet_dien_sai_kieu import viet_so  # noqa: E402

DE_TAI = "ZZSOTRENHINH"


@pytest.fixture
def hinh(monkeypatch):
    """{tên tệp: hình đã dựng} — giữ hình ở đúng bước cửa lưu chung gọi, không ghi ảnh."""
    import matplotlib.pyplot as p

    ra: dict = {}

    def _luu(fig, dich, *_a, **_k):
        fig.draw_without_rendering()
        ra[Path(dich).name] = fig
        return []

    monkeypatch.setattr(BC, "luu", _luu)
    monkeypatch.setattr(p, "close", lambda *_a: None)
    yield ra
    monkeypatch.undo()
    p.close("all")


def _moi_chu(fig) -> str:
    """Mọi chữ của hình (kể cả chú giải), mỗi khối một dòng."""
    chu = [t.get_text() for ax in fig.axes for t in ax.texts]
    chu += [t.get_text() for ax in fig.axes if ax.get_legend() for t in ax.get_legend().get_texts()]
    return "\n".join(re.sub(r"\s+", " ", c).strip() for c in chu)


# ══════════════════════════════ 1. Một luật làm tròn cho hình và cho bài ══════════════════════════════
def _trong_bai(monkeypatch, bo, ty_le: bool) -> tuple:
    """Ba số như bản nộp in: bản .md viết số bằng `viet_so`, cửa ra của bản nộp làm tròn cả câu."""
    monkeypatch.setattr(BN, "_SO_GOC", sorted(abs(x) for x in bo))
    u, lo, hi = map(viet_so, bo)
    cau = BN._tron_cau(f"{'Hiệu số nguy cơ' if ty_le else 'Ước lượng'} = {u} (KTC 95% {lo} đến {hi}).")
    return re.search(r"= (\S+) \(KTC 95% (\S+) đến (\S+)\)", cau).groups()


def _so(chu: str) -> Decimal:
    return Decimal(chu.replace(".", "").replace(",", ".").replace(BC.TRU, "-"))


@pytest.mark.parametrize("kieu", ["ty_so", "hieu_ty_le", "hieu_trung_binh", "so_lon"])
def test_bo_ba_tren_hinh_giong_het_bo_ba_trong_bai(monkeypatch, kieu):
    rng = np.random.default_rng(20261225)
    for _ in range(600):
        rong = float(rng.choice([0.004, 0.03, 0.2, 0.7]))
        if kieu == "ty_so":
            bo = np.exp(rng.normal(0, 0.8) + np.array([0, -1, 1]) * rong)
        else:
            tam, thang = {"hieu_ty_le": (0.1, 0.4), "hieu_trung_binh": (6, 9), "so_lon": (90000, 9000)}[kieu]
            bo = rng.normal(0, tam) + np.array([0, -1, 1]) * rong * thang
        bo = tuple(float(v) for v in np.round(bo, int(rng.integers(3, 8))))
        hinh, bai = BC.bo_ba(*bo, ty_le=kieu == "hieu_ty_le"), _trong_bai(monkeypatch, bo, kieu == "hieu_ty_le")
        if max(BN._so_le(viet_so(v)) for v in bo) >= 3:
            assert [h.replace(BC.TRU, "-") for h in hinh] == [b.replace(BC.TRU, "-") for b in bai], bo
        else:  # cả ba số vốn ngắn: bài giữ nguyên, hình thêm số 0 cho thẳng cột
            assert [_so(h) for h in hinh] == [_so(b) for b in bai], bo


@pytest.mark.parametrize("bo,ty_le,ra", [
    ((1.21, 1.095, 1.34), False, ("1,21", "1,10", "1,34")),  # từng in «1,09»: 1,095 lưu thành 1,09499…
    ((1.12, 1.003, 1.25), False, ("1,120", "1,003", "1,250")),  # từng in «1,00»: chứa 1 hay không?
    ((0.91, 0.83, 0.997), False, ("0,910", "0,830", "0,997")),
    ((0.025, 0.004, 0.046), False, ("0,025", "0,004", "0,046")),  # hiệu số nguy cơ từng in «0,03»
    ((0.125, 0.015, 0.235), True, ("0,125", "0,015", "0,235")),
    ((0.125, 0.015, 0.235), False, ("0,13", "0,02", "0,24")),  # hiệu số trung bình rộng chừng ấy thì hai chữ số là đủ
    ((-0.0004, -0.21, 0.2092), False, ("0,00", f"{BC.TRU}0,21", "0,21")),  # không có «âm không»
    ((12345.678, 11000.4, 13691.2), False, ("12.345,7", "11.000,4", "13.691,2")),
])
def test_bo_ba_cac_truong_hop_tung_in_sai(bo, ty_le, ra):
    assert BC.bo_ba(*bo, ty_le=ty_le) == ra
    assert BC.bo_ba(*bo, ngon_ngu="en", ty_le=ty_le) == tuple(
        c.replace(".", "·").replace(",", ".").replace("·", ",") for c in ra)


def test_bo_ba_co_can_khong_xac_dinh_khong_no():
    assert BC.bo_ba(1.5, 0.2, float("inf"))[:2] == ("1,50", "0,20") and BC.bo_ba(float("nan"), 1, 2)[1] == "1,00"


def test_gia_tri_p_tren_hinh_lam_tron_nhu_cot_p_cua_bai(monkeypatch):
    for p, ra in ((0.0496, "p = 0,0496"), (0.05, "p = 0,050"), (0.0125, "p = 0,013"), (0.0004, "p < 0,001"),
                  (0.0504, "p = 0,0504"), (0.04996, "p = 0,050"), (0.73, "p = 0,730")):
        assert BC.p_chu(p) == ra
    assert BC.p_chu(0.0496, "en") == "p = 0.0496" and BC.p_chu(float("nan")) == "p = —"
    for p in np.random.default_rng(7).uniform(0.001, 1, 2000):
        p = float(np.round(p * (0.06 if p < 0.5 else 1), 7))
        if p >= 0.001:
            monkeypatch.setattr(BN, "_SO_GOC", [p])
            assert BC.p_chu(p) == "p = " + BN._p_ba_so(viet_so(p)), p


# ══════════════════════════════ 2. Từng hình dùng đúng luật đó ══════════════════════════════
def test_hinh_rung_uoc_luong_khong_lam_mat_can_sat_mot(hinh, tmp_path):
    dong = [{"bien": b, "muc": "", "mo_hinh": "Thô", "uoc_luong": u, "duoi": lo, "tren": hi, "p": p}
            for b, u, lo, hi, p in (("Tuổi", "1.21", "1.095", "1.34", "0.0496"),
                                    ("Hút thuốc", "1.12", "1.003", "1.25", "0.02"))]
    HQ.ve_forest_uoc_luong(dong, "OR", tmp_path / "f")
    chu = _moi_chu(hinh["f"])
    assert "1,21 [1,10; 1,34]; p = 0,0496" in chu and "1,120 [1,003; 1,250]; p = 0,020" in chu
    HQ.ve_forest_uoc_luong([{**dong[0], "uoc_luong": "0.125", "duoi": "0.015", "tren": "0.235"}], "RD", tmp_path / "d")
    assert "0,125 [0,015; 0,235]" in _moi_chu(hinh["d"])


def _hai_nhanh(k=6):
    """k thử nghiệm hai nhánh, hiệu số nguy cơ khoảng 0,02 tới 0,09."""
    rng = np.random.default_rng(3)
    ra = []
    for i in range(k):
        n = int(rng.integers(180, 420))
        a, c = int(rng.binomial(n, 0.21)), int(rng.binomial(n, 0.16))
        ra.append({"nghien_cuu": f"Thử nghiệm {i + 1}", "nam": str(2010 + i), "su_kien_1": a, "tong_1": n,
                   "su_kien_2": c, "tong_2": n, "nhom": "Nội trú" if i % 2 else "Ngoại trú"})
    return ra


@pytest.mark.parametrize("do", ["RD", "RR"])
def test_hinh_gop_in_moi_bo_ba_nhu_ban_nop(hinh, tmp_path, do):
    """Dòng từng nghiên cứu, phân nhóm, ước lượng gộp, khoảng dự báo và hình bỏ từng nghiên cứu."""
    ds = GP.chuan_bi_gop(_hai_nhanh(), do)[0]
    sl = GP.ve_forest(ds, do, tmp_path / "rung")
    bo = GP.ve_bo_tung_nc(ds, do, tmp_path / "bo")

    def _dong(u, ktc):
        a, b, c = BC.bo_ba(u, *ktc, ty_le=do == "RD")
        return f"{a} [{b}; {c}]"

    chu = _moi_chu(hinh["rung"]).split("\n")
    can = [_dong(e["uoc_luong"], e["ktc"]) for e in sl["nghien_cuu"]]
    can += [_dong(g["uoc_luong"], g["ktc"]) for g in (sl["gop"], *sl["phan_nhom"].values())]
    can.append(_dong(sl["gop"]["uoc_luong"], sl["gop"]["khoang_du_bao"]).partition(" ")[2])
    assert len(sl["phan_nhom"]) == 2 and len(can) == 6 + 3 + 1 and not [c for c in can if c not in chu]
    if do == "RD":
        assert all(re.search(r"\d,\d{3}\b", c) for c in can)
    chu = _moi_chu(hinh["bo"]).split("\n")
    can = [_dong(r["uoc_luong"], r["ktc"]) for r in (*bo["ket_qua"], bo["gop_du"])]
    assert len(can) == 7 and not [c for c in can if c not in chu]


def test_hr_tren_hinh_kaplan_meier_nhu_ban_nop(hinh, monkeypatch, tmp_path):
    rng = np.random.default_rng(1)
    g = np.repeat(["Chứng", "Can thiệp"], 60)
    goc = SC.cox_nhom

    def _cox(*a, **k):
        kq = goc(*a, **k)
        next(iter(kq["hr"].values())).update({"hr": 1.12, "ktc": (1.003, 1.25), "p": 0.0496})
        return kq

    monkeypatch.setattr(SC, "cox_nhom", _cox)
    SC.ve_km(np.ceil(rng.exponential(20, 120)), (rng.random(120) < 0.8).astype(int), g, tmp_path / "km")
    assert "1,120 (1,003–1,250), p = 0,0496" in _moi_chu(hinh["km"])


# ══════════════════════════════ 3. AUC và thống kê C lấy của bảng kết quả ══════════════════════════════
def _ghi_g6(d: Path, gate: str, khoa: str, so: dict) -> None:
    (d / f"{gate}_analysis_summary.json").write_text(json.dumps({"dac_thu": {khoa: so}}), encoding="utf-8",
                                                     newline="\n")


def _ve(monkeypatch, d: Path, ts: dict, df, vai="chinh") -> list:
    monkeypatch.setattr(HG, "_nhan_tu_dien", lambda *_a: {})
    return HG.hinh_cua_phan_tich(DE_TAI, {"id": "MT1", "vai": vai, "tham_so": ts}, d / "bieu-bang",
                                 lambda _s, cot, _l: df[cot].copy())


def _du_lieu(n=180, nhieu=0.0):
    """Bốn yếu tố có/không và một xét nghiệm số. `nhieu` > 0: cùng một giá trị nhưng khác nhau ở chữ số lẻ thứ 14."""
    import pandas as pd

    rng = np.random.default_rng(12)
    b = rng.integers(0, 2, (n, 4)).astype(float)
    y = (rng.random(n) < 1 / (1 + np.exp(1 - b @ [0.9, 0.7, -0.6, 0.4]))).astype(int)
    b += np.random.default_rng(1).uniform(0, nhieu, b.shape)
    df = pd.DataFrame(b, columns=["yt1", "yt2", "yt3", "yt4"])
    return df.assign(bc=y, xn=np.round(rng.normal(y * 0.7, 1), 2))


CHAN_DOAN = {"loai_dac_thu": "chan_doan", "tham_chieu": "bc", "chi_so": "xn", "nguong": 0.5}
DU_BAO = {"loai_dac_thu": "du_bao", "outcome": "bc", "covariates": ["yt1", "yt2", "yt3", "yt4"]}


@pytest.mark.parametrize("vai,gate", [("chinh", "G6"), ("phu", "G6_MT1")])
def test_roc_chan_doan_in_khoang_tin_cay_cua_bang(hinh, monkeypatch, tmp_path, vai, gate):
    df = _du_lieu()
    auc = PT.auc_mann_whitney(df["bc"].tolist(), df["xn"].tolist())
    _ghi_g6(tmp_path, gate, "auc", {**auc, "ci_95": [0.5555, 0.8888]})
    _ve(monkeypatch, tmp_path, CHAN_DOAN, df, vai)
    u = BC.bo_ba(auc["auc"], 0.5555, 0.8888)
    assert f"AUC = {u[0]} (KTC 95% {u[1]}–{u[2]})" in _moi_chu(hinh[HG._ten_tep("MT1", "roc")])


def test_roc_chan_doan_chua_co_tep_g6_thi_tinh_nhu_g6(hinh, monkeypatch, tmp_path):
    df = _du_lieu(50)
    auc = PT.auc_mann_whitney(df["bc"].tolist(), df["xn"].tolist())
    _ve(monkeypatch, tmp_path, CHAN_DOAN, df)
    u = BC.bo_ba(auc["auc"], *auc["ci_95"])
    delong = CD.phan_tich_roc(df["bc"].to_numpy(), {"x": df["xn"].to_numpy()})["xet_nghiem"]["x"]["ktc"]
    assert BC.bo_ba(auc["auc"], *delong) != u  # hai cách tính cho hai khoảng khác nhau ở số in ra
    assert f"(KTC 95% {u[1]}–{u[2]})" in _moi_chu(hinh[HG._ten_tep("MT1", "roc")])


def test_roc_va_hieu_chuan_cua_mo_hinh_in_thong_ke_c_cua_bang(hinh, monkeypatch, tmp_path):
    df = _du_lieu()
    c = PT.du_bao(df.to_dict("records"), "bc", DU_BAO["covariates"])["c_statistic"]
    _ghi_g6(tmp_path, "G6", "c_statistic", {**c, "ci_95": [0.5555, 0.8888]})
    _ve(monkeypatch, tmp_path, DU_BAO, df)
    u = BC.bo_ba(c["auc"], 0.5555, 0.8888)
    assert f"AUC = {u[0]} (KTC 95% {u[1]}–{u[2]})" in _moi_chu(hinh[HG._ten_tep("MT1", "roc")])
    assert f"C = {u[0]} ({u[1]}–{u[2]})" in _moi_chu(hinh[HG._ten_tep("MT1", "hieu-chuan")])


def test_hinh_va_bang_khac_du_lieu_thi_dung_khong_ve(hinh, monkeypatch, tmp_path):
    df = _du_lieu()
    auc = PT.auc_mann_whitney(df["bc"].tolist(), df["xn"].tolist())
    _ghi_g6(tmp_path, "G6", "auc", {**auc, "auc": auc["auc"] + 0.0004})
    with pytest.raises(CD.LoiBieuDo, match="không cùng dữ liệu"):
        _ve(monkeypatch, tmp_path, CHAN_DOAN, df)


def test_so_lieu_kem_hinh_giu_ca_khoang_delong_va_noi_ro_nguon(hinh, tmp_path):
    df = _du_lieu()
    y, x = df["bc"].to_numpy(), df["xn"].to_numpy()
    rieng = CD.ve_roc(y, {"XN": x}, tmp_path / "a")
    bang = {"auc": rieng["xet_nghiem"]["XN"]["auc"], "ci_95": [0.5555, 0.8888]}
    theo = CD.ve_roc(y, {"XN": x}, tmp_path / "b", cua_bang={"XN": bang})
    assert "DeLong" in rieng["ghi_chu"] and "DeLong" not in theo["ghi_chu"] and "G6" in theo["ghi_chu"]
    r = theo["xet_nghiem"]["XN"]
    assert r["ktc"] == (0.5555, 0.8888) and r["ktc_delong"] == rieng["xet_nghiem"]["XN"]["ktc"]


# ══════════════════════════════ 4. Cùng giá trị ở mọi yếu tố thì cùng hạng ══════════════════════════════
def _c_theo_to_hop(df, cot, y, diem) -> float:
    """AUC khi mỗi tổ hợp giá trị (đã bỏ nhiễu) chỉ có đúng một điểm: người đầu tiên của tổ hợp."""
    khoa = [tuple(r) for r in np.round(df[cot].to_numpy(float), 6)]
    mot = dict(zip(khoa[::-1], np.asarray(diem)[::-1]))
    return PT.auc_mann_whitney([int(v) for v in y], [float(mot[k]) for k in khoa])["auc"]


def test_thong_ke_c_khong_doi_khi_du_lieu_chi_khac_o_chu_so_thu_14():
    sach, nhieu = _du_lieu(), _du_lieu(nhieu=1e-14)
    cot = DU_BAO["covariates"]
    assert nhieu["yt1"].nunique() > 20 and np.allclose(nhieu[cot], sach[cot], atol=1e-13)
    a, b = (PT.du_bao(d.to_dict("records"), "bc", cot, B=6, theo_nhom=["nhom"]) for d in (
        x.assign(nhom=(x["xn"] > 0).astype(int)) for x in (sach, nhieu)))
    assert a["c_statistic"]["auc"] == b["c_statistic"]["auc"] == pytest.approx(
        _c_theo_to_hop(sach, cot, sach["bc"], sach[cot] @ [h["beta"] for h in a["he_so"][1:]]), abs=1e-12)
    assert b["bootstrap"]["bieu_kien"]["c"] == pytest.approx(b["c_statistic"]["auc"], abs=1e-12)
    assert b["bootstrap"]["c_hieu_chinh"] == pytest.approx(a["bootstrap"]["c_hieu_chinh"], abs=1e-9)
    for x, z in zip(a["hieu_nang_theo_nhom"][0]["nhom"], b["hieu_nang_theo_nhom"][0]["nhom"], strict=True):
        assert x["c_statistic"]["auc"] == z["c_statistic"]["auc"]


def test_hinh_xep_hang_nguy_co_nhu_g6_khi_mo_hinh_toan_bien_phan_loai(hinh, monkeypatch, tmp_path):
    """Không bỏ nhiễu thì AUC trên hình lệch bảng ở chữ số lẻ thứ tư, và hình dừng vì tưởng khác dữ liệu."""
    df = _du_lieu(nhieu=1e-14)
    c = PT.du_bao(df.to_dict("records"), "bc", DU_BAO["covariates"])["c_statistic"]
    _ghi_g6(tmp_path, "G6", "c_statistic", c)
    _ve(monkeypatch, tmp_path, DU_BAO, df)
    assert f"AUC = {BC.bo_ba(c['auc'], *c['ci_95'])[0]} " in _moi_chu(hinh[HG._ten_tep("MT1", "roc")])


@pytest.mark.parametrize("cach", ["efron", "breslow"])
def test_chi_so_c_cua_cox_giu_hang_trung(cach):
    """Hai đường tính Cox: `lifelines` (Efron) và bộ tính theo cách SAP định trước (Breslow)."""
    pytest.importorskip("lifelines")
    from lifelines.utils import concordance_index

    rng = np.random.default_rng(2)
    df = _du_lieu(260, nhieu=1e-14)
    cot = ["yt1", "yt2", "yt3", "yt4"]
    diem = np.round(df[cot].to_numpy(), 6) @ [0.8, 0.5, -0.6, 0.3]
    df["nhom"] = rng.integers(0, 2, len(df))
    t = rng.exponential(20 * np.exp(-diem))
    df["tg"], df["bcx"] = np.ceil(np.minimum(t, 40) * 10) / 10 + 0.1, (t <= 40).astype(int)
    kq = RSA.survival_model(df, "tg", "bcx", "nhom", cot, trung_thoi_diem=cach)["adjusted"]
    import cox_cach_tinh as CT

    b = CT.khop(df["tg"].to_numpy(), df["bcx"].to_numpy(float), df[["nhom", *cot]].to_numpy(float), cach)["beta"]
    khoa = [tuple(r) for r in np.round(df[["nhom", *cot]].to_numpy(float), 6)]
    mot = {k: float(np.dot(k, b)) for k in khoa}
    dung = concordance_index(df["tg"], [-mot[k] for k in khoa], df["bcx"])
    khong_bo = concordance_index(df["tg"], -(df[["nhom", *cot]].to_numpy(float) @ b), df["bcx"])
    assert round(dung, 4) != round(khong_bo, 4)  # mẫu thử chạm đúng chỗ sai
    assert kq["concordance"] == round(dung, 4)


# ══════════════════════════ 5. Số đứng một mình: ICER, phần trăm, HR thô, số đếm, tác hại ══════════════════════════
def _het_chu(fig) -> str:
    """Mọi chữ hiện trên hình, kể cả tên trục và nhãn vạch, mỗi khối một dòng."""
    from matplotlib.text import Text

    return "\n".join(re.sub(r"\s+", " ", t.get_text()).strip() for t in fig.findobj(Text) if t.get_visible())


@pytest.mark.parametrize("ngon_ngu,diem,tb", [("vi", "Ước lượng điểm", "Trung bình"), ("en", "Point estimate", "Mean")])
def test_mat_phang_chi_phi_in_uoc_luong_diem_cua_bang(hinh, tmp_path, ngon_ngu, diem, tb):
    """Trung bình 2.000 lần lặp cho ICER 3.247.421, bài in 3.249.763 của ước lượng điểm: hai số cho một đại lượng."""
    rng = np.random.default_rng(4)
    dc, de = (2e6 + 1e6 * rng.normal(size=400)).tolist(), (0.6 + 0.2 * rng.normal(size=400)).tolist()
    ve = {k: BB.ve_ce_plane(dc, de, tmp_path / k, 5e6, "đồng", ngon_ngu=ngon_ngu, diem=d) for k, d in (
        ("bang", (2_005_103.6, 0.617, 3_249_763.2)), ("nhap", None), ("khong", (2_005_103.6, 0.0, None)))}
    chu = {k: _moi_chu(hinh[k]).split("\n") for k in ve}
    assert f"{diem}: ICER = {BC.so_nghin(3_249_763.2, ngon_ngu)} đồng" in chu["bang"]
    assert ve["bang"]["icer"] == 3_249_763.2
    assert f"{tb}: ICER = {BC.so_nghin(sum(dc) / sum(de), ngon_ngu)} đồng" in chu["nhap"]
    assert f"{diem}: ICER = —" in chu["khong"]  # ΔE = 0: không có tỷ số, không kèm đơn vị tiền
    cham = {k: hinh[k].axes[0].collections[1].get_offsets()[0].tolist() for k in ve}
    assert cham["bang"] == [0.617, 2_005_103.6] and cham["nhap"] == pytest.approx([sum(de) / 400, sum(dc) / 400])
    assert "G6" in ve["bang"]["ghi_chu"] and "G6" not in ve["nhap"]["ghi_chu"]


def test_khau_g6_dua_uoc_luong_diem_vao_mat_phang_chi_phi(hinh, monkeypatch, tmp_path):
    import pandas as pd

    rng = np.random.default_rng(8)
    df = pd.DataFrame({"nhom": np.arange(120) % 2, "chi_phi": rng.lognormal(15, 0.5, 120).round()})
    df["qaly"] = (0.55 + 0.09 * df["nhom"] + 0.1 * rng.normal(size=120)).round(3)
    ts = {"loai_dac_thu": "kinh_te", "nhom": "nhom", "chi_phi": "chi_phi", "hieu_qua": "qaly", "nguong_wtp": 2e7}
    kt = PT.kinh_te(df.to_dict("records"), "nhom", "chi_phi", "qaly", 2e7, tra_lap=True,
                    hat_giong=PT.hat_giong_cua(ts, PT.HAT_GIONG_KT))
    _ve(monkeypatch, tmp_path, ts, df)
    icer = BC.so_nghin(kt["icer"])
    assert icer != BC.so_nghin(sum(x[0] for x in kt["lap"]) / sum(x[1] for x in kt["lap"]))
    assert f"Ước lượng điểm: ICER = {icer}" in _moi_chu(hinh[HG._ten_tep("MT1", "ce-plane")]).split("\n")


def test_phan_tram_tren_mat_phang_chi_phi_lam_tron_nua_len_nhu_bai(hinh, tmp_path):
    """0,8525 là 85,3% ở đường cong chấp nhận của bài; làm tròn trên trị nhị phân ra 85,2%."""
    dat = 1705  # trong 2.000 lần lặp: rẻ hơn và hiệu quả hơn
    BB.ve_ce_plane([-1.0] * dat + [9.0] * (2000 - dat), [0.1] * 2000, tmp_path / "c", 50.0)
    ax = hinh["c"].axes[0]
    assert ax.get_title() == "Có hiệu quả chi phí tại λ: 85,3% lần lặp"
    assert sorted(t.get_text() for t in ax.texts) == ["0,0%", "0,0%", "14,8%", "85,3%"]


@pytest.mark.parametrize("ngon_ngu,ten", [("vi", "HR thô (Can thiệp so với Chứng): "),
                                          ("en", "Crude HR (Can thiệp vs Chứng): ")])
def test_hr_tren_hinh_kaplan_meier_noi_ro_la_hr_tho(hinh, tmp_path, ngon_ngu, ten):
    """Mô hình của hình chỉ có biến nhóm, bài in HR đã hiệu chỉnh: hai số khác nhau dưới cùng một chữ «HR»."""
    rng = np.random.default_rng(1)
    g = np.repeat(["Chứng", "Can thiệp"], 60)
    kq = SC.ve_km(np.ceil(rng.exponential(20, 120)), (rng.random(120) < 0.8).astype(int), g, tmp_path / "km",
                  ngon_ngu=ngon_ngu, tham_chieu="Chứng")
    h = kq["cox"]["hr"]["Can thiệp"]
    u, lo, hi = BC.bo_ba(h["hr"], *h["ktc"], ngon_ngu)
    assert f"{ten}{u} ({lo}–{hi})" in _moi_chu(hinh["km"])


def test_so_dem_viet_nhu_bai():
    for n in (0, 7, 9_999, 10_000, 42_420, 1_234_567):
        assert BC.so_dem(n) == G7._n_nghin(n)
    assert BC.so_dem(9_999, "en") == "9999" and BC.so_dem(42_420, "en") == "42,420"


def _lon():
    """24.000 người, hai nhóm bằng nhau: cỡ mẫu của một nghiên cứu dùng dữ liệu bệnh án điện tử."""
    n = 24_000
    i = np.arange(n)
    nhom, y = i % 2, (i % 10 < 5).astype(int)
    p = 0.4 + 0.2 * y + 0.35 * np.sin(i)
    return {"n": n, "nhom": nhom, "y": y, "p": p, "ten": np.where(nhom == 1, "Can thiệp", "Chứng"),
            "dong": [{"nhom": ("Chứng", "Can thiệp")[a], "dat": str(b), "ha": f"{120 + 30 * c:.1f}",
                      "q": str(1 + k % 5)}
                     for a, b, c, k in zip(nhom.tolist(), y.tolist(), p.tolist(), range(n), strict=True)]}


HOP_LUONG = [{"buoc": "Được sàng lọc", "n": "48210", "loai": "chinh"},
             {"buoc": "Loại trừ", "n": "24210", "loai": "loai", "ly_do": "Không đủ tiêu chuẩn: 14205; Từ chối: 10005"},
             {"buoc": "Phân bổ ngẫu nhiên", "n": "24000", "loai": "chinh"},
             {"buoc": "Được phân tích", "n": "12000", "loai": "chinh", "nhanh": "Can thiệp"},
             {"buoc": "Được phân tích", "n": "12000", "loai": "chinh", "nhanh": "Chứng"}]
BAN_DO_LON = {"n_nguon": 15_000, "nhom": [{"ma": "1", "nhan": "RCT", "n": 12_500, "ty_le": 12.5 / 15,
                                           "ci_95_wilson": [0.827, 0.839]}]}
#: {hình: (vẽ, chữ phải có)}
HINH_N_LON = {
    "luong": (lambda x, d, nn: BB.ve_so_do_luong(HOP_LUONG, d, ngon_ngu=nn),
              ["Được sàng lọc (n = 48.210)", "Loại trừ (n = 24.210)", "Không đủ tiêu chuẩn (n = 14.205)",
               "Được phân tích (n = 12.000)"]),
    "km": (lambda x, d, nn: SC.ve_km(1.0 + np.arange(x["n"]) % 40, x["y"], x["ten"], d, moc=[0, 20, 40], ngon_ngu=nn),
           ["Can thiệp (n = 12.000; ", "Chứng (n = 12.000; ", "\n12.000\n"]),
    "km_mot_nhom": (lambda x, d, nn: SC.ve_km(1.0 + np.arange(x["n"]) % 40, x["y"], np.full(x["n"], ""), d, moc=[0, 40],
                                              ngon_ngu=nn), ["\nn = 24.000; 12.000 "]),
    "cot": (lambda x, d, nn: MT.ve_cot_ktc(x["dong"], "dat", d, muc="1", ngon_ngu=nn), ["(12.000/24.000)"]),
    "cot_trung_binh": (lambda x, d, nn: MT.ve_cot_ktc(x["dong"], "ha", d, cot_nhom="nhom", trung_binh=True,
                                                      ngon_ngu=nn), ["(n = 12.000)"]),
    "likert": (lambda x, d, nn: MT.ve_likert(x["dong"], ["q"], [(str(k), f"Mức {k}") for k in range(1, 6)], d,
                                             ngon_ngu=nn), ["q (n = 24.000)"]),
    "phan_bo": (lambda x, d, nn: MT.ve_phan_bo(x["dong"], "ha", d, "nhom", ngon_ngu=nn), ["Can thiệp (n = 12.000)"]),
    "phan_bo_hop": (lambda x, d, nn: MT.ve_phan_bo(x["dong"], "ha", d, "nhom", kieu="hop", ngon_ngu=nn),
                    ["Can thiệp (n = 12.000)"]),
    "hieu_chuan": (lambda x, d, nn: CD.ve_hieu_chuan(x["y"], x["p"], d, ngon_ngu=nn),
                   ["\ncó kết cục (n = 12.000)", "không có kết cục (n = 12.000)"]),
    "hieu_chuan_nhom": (lambda x, d, nn: CD.ve_hieu_chuan_theo_nhom(x["y"], x["p"], x["ten"], d, ngon_ngu=nn),
                        ["Can thiệp (n = 12.000): C = "]),
    "phan_bo_chan_doan": (lambda x, d, nn: CD.ve_phan_bo(x["y"], x["p"], "Xét nghiệm", d, ngon_ngu=nn),
                          ["Không bệnh (n = 12.000)", "\nBệnh (n = 12.000)"]),
    "bland_altman": (lambda x, d, nn: DL.ve_bland_altman(
        x["p"].tolist(), (x["p"] + 0.1 * np.sin(3.0 * np.arange(x["n"]))).tolist(), d, ngon_ngu=nn), ["/24.000"]),
    "rung": (lambda x, d, nn: GP.ve_forest(GP.chuan_bi_gop([
        {"nghien_cuu": f"Thử nghiệm {k}", "nam": "2020", "su_kien_1": 10_250 + k, "tong_1": 20_500, "su_kien_2": 11_000,
         "tong_2": 21_000} for k in (1, 2, 3)], "RR")[0], "RR", d, ngon_ngu=nn), ["10.251/20.500", "11.000/21.000"]),
    "rung_chan_doan": (lambda x, d, nn: GP.ve_dta_forest(GP.chuan_bi_dta([
        {"nghien_cuu": f"NC {k}", "nam": "2020", "tp": 12_340 + k, "fp": 300, "fn": 200, "tn": 45_600}
        for k in (1, 2, 3)]), d, ngon_ngu=nn), ["\n12.341\n", "\n45.600\n"]),
    "ban_do": (lambda x, d, nn: BBD.ve_nhom(BAN_DO_LON, d, nn), ["12.500/15.000"]),
    "chu_de": (lambda x, d, nn: BB.ve_chu_de(x["dong"], "nhom", d, nn), ["12.000/24.000", "24.000 bản)"]),
}


@pytest.fixture(scope="module")
def lon():
    return _lon()


@pytest.mark.parametrize("ngon_ngu", ["vi", "en"])
@pytest.mark.parametrize("ten", HINH_N_LON)
def test_so_dem_tu_muoi_nghin_tach_hang_nghin_tren_moi_hinh(hinh, tmp_path, lon, ten, ngon_ngu):
    """Hình từng ghi «n = 42420» cạnh bài ghi «42.420»."""
    ve, can = HINH_N_LON[ten]
    ve(lon, tmp_path / ten, ngon_ngu)
    chu = "\n" + _het_chu(hinh[ten]) + "\n"
    if ngon_ngu == "en":  # chữ đổi theo ngôn ngữ nên chỉ so các con số: cùng số, dấu phẩy
        can = [so.replace(".", ",") for c in can for so in re.findall(r"(?:n = |/|\n|\b)\d+\.\d{3}", c)]
    assert can and [c for c in can if c not in chu] == []
    assert re.findall(r"(?<![\d.,])\d{5,}", chu) == []


# ── tác hại: hiệu số nguy cơ như bài
def _g6_tac_hai(d: Path, gate: str, cum=None) -> None:
    pc = {"risk_diff": 0.0312, "risk_diff_ci_95": [0.0101, 0.0523], "or_crude": 2.325, "ci_95": [1.417, 3.815],
          "p_value": 0.001, **({} if cum is None else {"cum": cum})}
    (d / f"{gate}_analysis_summary.json").write_text(json.dumps({"primary_outcome": pc}), encoding="utf-8",
                                                     newline="\n")


def _tac_hai(muc=G7.SAP_MUC_TON_HAI, **mo_hinh) -> dict:
    return {"id": "TH", "gate": "G6_TH", "sap_muc": muc, "vai": "phu", "mo_ta": "Biến cố bất lợi", "uoc_luong": {
        "or_tho": {"uoc_luong": 2.325, "ci_95": [1.417, 3.815], "p": 0.001},
        "da_bien": {"variable": "nhom", "OR_adj": 2.325, "CI_95": [1.417, 3.815], "p": 0.0008, "chi_bien_nhom": True,
                    **mo_hinh}}}


CUM = {"risk_diff_cum": 0.0312, "risk_diff_ci_95_cum": [-0.0044, 0.0668], "or_cum": 2.325, "ci_95_cum": [0.9, 6.0]}


def test_hinh_rung_tac_hai_la_hieu_so_nguy_co_cua_bang(monkeypatch, tmp_path):
    """SAP: tác hại báo bằng hiệu số nguy cơ, không kiểm định. Hình từng vẽ OR thô kèm p mà bài không có."""
    monkeypatch.setattr(HG, "_nhan_tu_dien", lambda *_a: {})
    ve: dict = {}
    monkeypatch.setattr(HQ, "ve_forest_uoc_luong", lambda bang, do, *_a, **_k: ve.__setitem__(do, bang))
    for cum, ci in ((None, ("0.0101", "0.0523")), (CUM, ("-0.0044", "0.0668"))):
        ve.clear()
        _g6_tac_hai(tmp_path, "G6_TH", cum)
        HG.sinh(DE_TAI, tmp_path, [], {"phan_tich": [_tac_hai()]}, "rct")
        assert set(ve) == {"RD"}
        (d,) = ve["RD"]
        assert (d["uoc_luong"], d["duoi"], d["tren"], d["p"], d["mo_hinh"]) == ("0.0312", *ci, "", "Thô")


@pytest.mark.parametrize("ca", ["khong_phai_tac_hai", "co_hiep_bien", "chua_co_tep", "cum_khong_uoc_luong_duoc"])
def test_phan_tich_khac_giu_thuoc_do_cua_mo_hinh(tmp_path, ca):
    x = _tac_hai(muc="§6") if ca == "khong_phai_tac_hai" else _tac_hai(chi_bien_nhom=False) if ca == "co_hiep_bien" \
        else _tac_hai()
    if ca != "chua_co_tep":
        _g6_tac_hai(tmp_path, "G6_TH", {"error": "chỉ có 1 cụm"} if ca == "cum_khong_uoc_luong_duoc" else None)
    assert HG._hieu_so_tac_hai(tmp_path, x) is None
    bang = HG._bang_tho_hieu_chinh({"phan_tich": [{**x, "hieu_so_tac_hai": None}]})
    assert bang["OR"] and not bang["RD"]


def test_or_tho_trong_chi_muc_la_so_theo_cum_khi_sap_phan_tich_theo_cum():
    """Chỉ mục từng chép khoảng tin cậy coi người cùng phòng khám là độc lập, hẹp hơn khoảng trong bài."""
    pc = {"or_crude": 2.1, "ci_95": [1.4, 3.1], "p_value": 0.001}
    cum = {"or_cum": 2.1, "ci_95_cum": [0.95, 4.6], "p_cum": 0.066}
    assert CS._tom_tat_uoc_luong({"primary_outcome": {**pc, "cum": cum}})["or_tho"] == {
        "uoc_luong": 2.1, "ci_95": [0.95, 4.6], "p": 0.066, "theo_cum": True}
    assert "or_tho" not in CS._tom_tat_uoc_luong({"primary_outcome": {**pc, "cum": {"ghi_chu": "một nhóm có 0%"}}})
    assert CS._tom_tat_uoc_luong({"primary_outcome": pc})["or_tho"] == {
        "uoc_luong": 2.1, "ci_95": [1.4, 3.1], "p": 0.001}
