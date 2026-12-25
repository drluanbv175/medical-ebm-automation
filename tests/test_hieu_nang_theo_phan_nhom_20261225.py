# -*- coding: utf-8 -*-
"""25/12/2026 — mô hình dự báo: hiệu năng của CÙNG một mô hình ở từng phân nhóm định trước (TRIPOD+AI 2024 mục 14,
23a, 25). SAP mẫu hứa «hiệu năng ở nam và ở nữ», G6 lại lọc rồi khớp lại mô hình trong từng giới, bản thảo gọi
C-statistic của hai mô hình khớp lại là hiệu năng của mô hình đề xuất, và Bàn luận không có câu nào về tính công bằng;
không cổng nào hỏi.
Dữ liệu mô phỏng, hạt giống cố định; không PII, không mạng."""
from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
np = pytest.importorskip("numpy")
pytest.importorskip("statsmodels")

import cau_noi_r as CR  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import dinh_nghia_thay_the as DNTT  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KC  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402

CHIEU = ["x0", "x1"]


def _hang(n=900, seed=5) -> list:
    """Kết cục logistic theo x0, x1; ở nhóm `gioi` = 0 tác động của x1 đảo chiều ⇒ mô hình chung phân biệt kém hơn ở đó,
    còn mô hình khớp lại riêng trong nhóm này thì không."""
    rng = np.random.default_rng(seed)
    g, x0, x1 = rng.binomial(1, 0.6, n), rng.normal(0, 1, n), rng.normal(0, 1, n)
    y = rng.binomial(1, 1 / (1 + np.exp(-(-1 + 0.5 * x0 + np.where(g == 1, 0.9, -0.6) * x1 + 0.4 * g))))
    return [{"y": int(a), "x0": float(b), "x1": float(c), "gioi": float(d), "tinh": "ABC"[i % 3]}
            for i, (a, b, c, d) in enumerate(zip(y, x0, x1, g))]


def _nguy_co(hang, kq):
    b = {h["ten"] if "ten" in h else h.get("bien"): h["beta"] for h in kq["he_so"]}
    b0 = kq["he_so"][0]["beta"]
    return np.array([1 / (1 + math.exp(-(b0 + b["x0"] * h["x0"] + b["x1"] * h["x1"]))) for h in hang])


def _auc(y, s):
    duong, am = s[y == 1], s[y == 0]
    return float(np.mean([(a > am).mean() + 0.5 * (a == am).mean() for a in duong]))


# ── bộ máy ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_so_do_la_cua_mo_hinh_chung_khong_phai_mo_hinh_khop_lai():
    hang = _hang()
    kq = P.du_bao(hang, "y", CHIEU, theo_nhom=["gioi"])
    p, y = _nguy_co(hang, kq), np.array([h["y"] for h in hang])
    g = np.array([h["gioi"] for h in hang])
    [t] = kq["hieu_nang_theo_nhom"]
    assert [m["muc"] for m in t["nhom"]] == ["0", "1"] and t["trong_mo_hinh"] is False and t["n_thieu"] == 0
    for m in t["nhom"]:
        i = g == float(m["muc"])
        assert (m["n"], m["n_bien_co"]) == (int(i.sum()), int(y[i].sum()))
        assert m["c_statistic"]["auc"] == pytest.approx(_auc(y[i], p[i]), abs=1e-9)
        assert m["ty_so_o_e"] == pytest.approx(y[i].sum() / p[i].sum(), abs=1e-6)
        assert m["brier"] == pytest.approx(float(((y[i] - p[i]) ** 2).mean()), abs=1e-6)
        se = math.sqrt((1 - y[i].mean()) / y[i].sum())
        assert m["ci_95_o_e"][1] == pytest.approx(m["ty_so_o_e"] * math.exp(1.959964 * se), rel=1e-5)
    # khớp lại riêng ở nhóm 0 cho số KHÁC HẲN — chính số này từng được gọi là hiệu năng của mô hình ở nhóm 0
    lai = P.du_bao([h for h in hang if h["gioi"] == 0], "y", CHIEU)["c_statistic"]["auc"]
    assert lai - t["nhom"][0]["c_statistic"]["auc"] > 0.1
    assert t["nhom"][0]["do_doc"]["uoc_luong"] < 0.6 < 1 < t["nhom"][1]["do_doc"]["uoc_luong"]


def test_hieu_c_la_muc_sau_tru_muc_truoc_kem_khoang_hai_mau_doc_lap():
    [t] = P.du_bao(_hang(), "y", CHIEU, theo_nhom=["gioi"])["hieu_nang_theo_nhom"]
    a, b = (m["c_statistic"] for m in t["nhom"])
    h = t["hieu_c"]
    assert h["muc"] == ["1", "0"] and h["uoc_luong"] == pytest.approx(b["auc"] - a["auc"], abs=1e-12)
    rong = 1.959964 * math.hypot(a["se_hanley_mcneil"], b["se_hanley_mcneil"])
    assert h["ci_95"] == pytest.approx([h["uoc_luong"] - rong, h["uoc_luong"] + rong], abs=1e-6)
    [ba_muc] = P.du_bao(_hang(), "y", CHIEU, theo_nhom=["tinh"])["hieu_nang_theo_nhom"]
    assert len(ba_muc["nhom"]) == 3 and "hieu_c" not in ba_muc


def test_nguoi_thieu_phan_nhom_van_o_trong_mo_hinh():
    hang = _hang()
    du = P.du_bao(hang, "y", CHIEU, theo_nhom=["gioi"])
    khuyet = [{**h, "gioi": None if i % 10 == 0 else h["gioi"]} for i, h in enumerate(hang)]
    thieu = P.du_bao(khuyet, "y", CHIEU, theo_nhom=["gioi"])
    assert thieu["he_so"] == du["he_so"] and thieu["c_statistic"] == du["c_statistic"]
    [t] = thieu["hieu_nang_theo_nhom"]
    assert t["n_thieu"] == 90 and sum(m["n"] for m in t["nhom"]) == 810


def test_muc_khong_ai_co_ket_cuc_ghi_ly_do_khong_lam_hong_ca_bang():
    hang = _hang()
    dem = 0
    for h in hang:
        if h["y"] == 0 and dem < 6:
            h["tinh"], dem = "D", dem + 1
    [t] = P.du_bao(hang, "y", CHIEU, theo_nhom=["tinh"])["hieu_nang_theo_nhom"]
    cuoi = t["nhom"][-1]
    assert cuoi == {"muc": "D", "n": 6, "n_bien_co": 0, "ly_do": "không ai có kết cục"}
    assert all("c_statistic" in m for m in t["nhom"][:-1])


def test_bien_mot_muc_hoac_qua_nhieu_muc_bi_tu_choi():
    hang = [{**h, "mot": 1, "nhieu": i % 11} for i, h in enumerate(_hang())]
    for cot in ("mot", "nhieu"):
        with pytest.raises(P.TuChoi, match=f"hieu_nang_theo «{cot}»"):
            P.du_bao(hang, "y", CHIEU, theo_nhom=[cot])


def test_danh_dau_phan_nhom_la_yeu_to_du_bao_ke_ca_qua_bien_gia():
    """Biến phân nhóm nằm trong mô hình ⇒ tổng quan sát bằng tổng kỳ vọng ở mọi mức do cách ước lượng: phải nói rõ."""
    hang = [{**h, "tinh_B": int(h["tinh"] == "B"), "tinh_C": int(h["tinh"] == "C")} for h in _hang()]
    [t] = P.du_bao(hang, "y", [*CHIEU, "tinh_B", "tinh_C"], theo_nhom=["tinh"])["hieu_nang_theo_nhom"]
    assert t["trong_mo_hinh"] is True and all(m["ty_so_o_e"] == pytest.approx(1, abs=1e-6) for m in t["nhom"])
    assert P.du_bao(hang, "y", CHIEU, theo_nhom=["tinh"])["hieu_nang_theo_nhom"][0]["trong_mo_hinh"] is False


@pytest.mark.skipif(not CR.ung_vien_rscript(), reason="máy không có Rscript")
def test_doi_chieu_voi_r_that(tmp_path):
    """Mọi số của bảng (C, O/E, Brier, độ dốc ở từng mức, kể cả người thiếu phân nhóm) phải khớp pROC và glm của R."""
    hang = [{**h, "gioi": None if i % 50 == 0 else h["gioi"]} for i, h in enumerate(_hang())]
    ts = {"loai_dac_thu": "du_bao", "outcome": "y", "covariates": CHIEU, "hieu_nang_theo": ["gioi", "tinh"]}
    py = P.cac_so_doi_chieu("du_bao", P.tinh("du_bao", hang, ts))
    assert sum(k.startswith("hn_") for k in py) == 4 * 5
    can = [b for b, _dang in P._gia_tri_spss("du_bao", ts)]
    assert {"gioi", "tinh"} <= set(can)
    with (tmp_path / "d.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(can)
        w.writerows([["" if r.get(c) is None else r.get(c) for c in can] for r in hang])
    (tmp_path / "k.R").write_text(P.kich_ban_r("du_bao", ts, tmp_path / "d.csv", tmp_path / "kq.txt"),
                                  encoding="utf-8", newline="\n")
    r = subprocess.run([str(CR.tim_r()), str(tmp_path / "k.R")], capture_output=True, text=True, cwd=tmp_path,
                       check=False)
    if "there is no package called" in r.stderr:
        pytest.skip("R thiếu gói pROC/rms")
    assert r.returncode == 0, r.stderr[-400:]
    kq = P.so_khop(py, P._doc_kq_r(tmp_path / "kq.txt"))
    assert kq["trang_thai"] == "KHOP" and kq["so_dai_luong"] == len(py), kq


def test_doc_du_lieu_giu_nguoi_thieu_cot_kem(monkeypatch, tmp_path):
    import pandas as pd  # noqa: PLC0415

    bang = pd.DataFrame({"y": [1, 0, 1, None], "x0": [1.0, 2.0, 3.0, 4.0], "gioi": [1, None, 0, 1]})
    monkeypatch.setattr(P, "_doc_df_khoa", lambda _s, can, _l: (bang[list(can)].copy(), tmp_path / "x.csv", {}))
    hang, _csv, bo, thieu = P.doc_du_lieu_dem_thieu("S", ["y", "x0"], None, ["gioi"])
    assert bo == 1 and thieu == {"y": 1, "x0": 0} and [h["gioi"] for h in hang] == [1, None, 0]


# ── SAP ↔ đặc tả ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _hd(muc7: str) -> dict:
    """Hợp đồng SAP đọc từ chữ thật (không dựng tay cấu trúc bên trong)."""
    dong = "\n".join(muc7.split("|"))
    return {"noi_dung": HD.rut_noi_dung("### §4 PHÂN TÍCH CHÍNH\n\n- **Phương pháp:** Hồi quy logistic\n\n"
                                        f"### §7 PHÂN TÍCH NHÓM NHỎ (Subgroup Analysis)\n\n{dong}\n")}


NHOM_NHO = "- **Nhóm nhỏ tiền định:** Nam; nữ"
SAP = _hd(f"{NHOM_NHO}|{G4.DONG_HIEU_NANG_PHAN_NHOM}")


def _pt(vai="chinh", pid="MT1", **ts) -> dict:
    return {"id": pid, "vai": vai, "tham_so": {"loai_dac_thu": "du_bao", "outcome": "y", "covariates": CHIEU, **ts}}


@pytest.mark.parametrize("muc7, mong", [
    (f"{NHOM_NHO}|{G4.DONG_HIEU_NANG_PHAN_NHOM}", True),
    (f"{NHOM_NHO}|- **Kiểm định tương tác:** p < 0,10", False),
    (f"- **Nhóm nhỏ tiền định:** Không|{G4.DONG_HIEU_NANG_PHAN_NHOM}", False),
    (f"- **Nhóm nhỏ tiền định:** [CẦN — nêu nhóm]|{G4.DONG_HIEU_NANG_PHAN_NHOM}", False)])
def test_doc_loi_hua_hieu_nang_theo_phan_nhom(muc7, mong):
    assert HD.hua_du_bao(_hd(muc7))["phan_nhom"] is mong


def test_sap_hua_thi_dac_ta_phai_do_tren_cung_mo_hinh():
    assert CS6.kiem_du_bao_sap([_pt(), _pt("nhom_con", "NC", hieu_nang_theo=["gioi"])], SAP) == []
    thieu = CS6.kiem_du_bao_sap([_pt()], SAP)
    assert len(thieu) == 1 and "không phân tích dự báo nào khai hieu_nang_theo" in thieu[0]
    khop_lai = CS6.kiem_du_bao_sap([_pt(), _pt("nhom_con", "NC_nam", loc="gioi == 1"),
                                    _pt("nhom_con", "NC", hieu_nang_theo=["gioi"])], SAP)
    assert len(khop_lai) == 1 and khop_lai[0].startswith("NC_nam:") and "khớp lại mô hình" in khop_lai[0]


def test_khai_ma_sap_khong_dinh_truoc_thi_loi():
    loi = CS6.kiem_du_bao_sap([_pt(), _pt("nhom_con", "NC", hieu_nang_theo=["gioi"])], _hd("- **Nhóm nhỏ:** Không"))
    assert len(loi) == 1 and "SAP §7 không định trước" in loi[0]


def test_tham_so_di_cung():
    assert any("chỉ dùng với loai_dac_thu du_bao" in x for x in CS6._kiem_tham_so_di_cung(
        {"outcome": "y", "group": "g", "hieu_nang_theo": ["gioi"]}))
    assert any("chính kết cục «y»" in x for x in CS6._kiem_tham_so_di_cung(
        _pt(hieu_nang_theo=["y"])["tham_so"]))
    assert not any("hieu_nang_theo" in x for x in CS6._kiem_tham_so_di_cung(_pt(hieu_nang_theo=["gioi"])["tham_so"]))


def test_dinh_nghia_thay_the_khong_mang_theo_phan_nhom_cua_mo_hinh_chinh():
    d = {"bien": "x0_can2", "thay": "x0", "kieu": sorted(DNTT.LIEN_TUC)[0], "vai_thay": "hiep_bien",
         "dinh_nghia": "căn bậc hai của x0", "khai_niem": "x0"}
    [moi] = DNTT.phan_tich_g6([d], _pt(hieu_nang_theo=["gioi"])["tham_so"])
    assert moi["tham_so"]["covariates"] == ["x0_can2", "x1"] and "hieu_nang_theo" not in moi["tham_so"]


# ── bản thảo ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _hieu_nang(trong=False, thieu=0, oe=((0.9, [0.8, 1.02]), (1.1, [0.95, 1.27])), hieu=(-0.04, [-0.1, 0.02])) -> dict:
    nhom = [{"muc": m, "n": n, "n_bien_co": o, "c_statistic": {"auc": c, "ci_95": ci}, "brier": 0.15,
             "do_doc": {"uoc_luong": 1.05, "ci_95": [0.8, 1.3]}, "ty_so_o_e": v, "ci_95_o_e": k}
            for (m, n, o, c, ci), (v, k) in zip((("0", 650, 123, 0.72, [0.67, 0.77]),
                                                 ("1", 250, 59, 0.68, [0.6, 0.76])), oe)]
    return {"hieu_nang_theo_nhom": [{"bien": "gioi", "trong_mo_hinh": trong, "n_thieu": thieu, "nhom": nhom,
                                     "hieu_c": {"muc": ["1", "0"], "uoc_luong": hieu[0], "ci_95": hieu[1]}}]}


def _in(kq) -> str:
    return "\n".join(G7.hien_so_g6(G7._khoi_du_bao_them_g6(kq)))


def test_ban_thao_in_cau_va_bang_hieu_nang_cua_cung_mo_hinh():
    van = _in(_hieu_nang())
    assert ("giữ nguyên hệ số, không khớp lại: C-statistic 0,720 (`gioi=0`; 95% CI 0,670–0,770) và 0,680 (`gioi=1`"
            in van)
    assert "chênh lệch (`gioi=1` trừ `gioi=0`) -0,040 (95% CI -0,100 đến 0,020)" in van.replace("−", "-")
    assert "| `gioi=0` | 650 | 123 | 0,720 (0,670–0,770) | 1,05 (0,80–1,30) | 0,90 (0,80–1,02) | 0,150 |" in van
    assert "chưa hiệu chỉnh lạc quan" in van and "yếu tố dự báo của mô hình" not in van and "người thiếu" not in van
    khac = _in(_hieu_nang(trong=True, thieu=8))
    assert "không phải bằng chứng hiệu chuẩn tốt" in khac and "8 người thiếu `gioi`" in khac


def test_ban_thao_muc_khong_do_duoc_noi_ly_do():
    kq = _hieu_nang()
    kq["hieu_nang_theo_nhom"][0]["nhom"][1] = {"muc": "1", "n": 4, "n_bien_co": 0, "ly_do": "không ai có kết cục"}
    kq["hieu_nang_theo_nhom"][0].pop("hieu_c")
    van = _in(kq)
    assert "| `gioi=1` | 4 | 0 | Không ước lượng được: không ai có kết cục |" in van and "chênh lệch" not in van


@pytest.mark.parametrize("kq, co, khong", [
    (_hieu_nang(), ["chứa 0 nên chưa thấy khả năng phân biệt khác nhau", "khoảng tin cậy của mọi nhóm đều chứa 1"],
     ["kém hơn"]),
    (_hieu_nang(hieu=(-0.12, [-0.2, -0.04])), ["không chứa 0: mô hình phân biệt kém hơn ở một nhóm"], ["chưa thấy"]),
    (_hieu_nang(oe=((0.7, [0.6, 0.82]), (1.4, [1.2, 1.6]))),
     ["nguy cơ cao hơn thực tế ở `gioi=0`", "nguy cơ thấp hơn thực tế ở `gioi=1`"], ["mọi nhóm đều chứa 1"]),
    (_hieu_nang(trong=True), ["Cùng một mô hình có C-statistic"], ["Tỷ số quan sát trên kỳ vọng"])])
def test_cau_cong_bang_noi_dung_chieu_cua_so(kq, co, khong):
    cau = G7.hien_so_g6([G7._cau_cong_bang_g6({"dac_thu": kq})])[0]
    assert all(x in cau for x in co) and not any(x in cau for x in khong), cau


def test_cau_cong_bang_can_hai_nhom_do_duoc():
    kq = _hieu_nang()
    kq["hieu_nang_theo_nhom"][0]["nhom"].pop()
    assert G7._cau_cong_bang_g6({"dac_thu": kq}) == "" and G7._cau_cong_bang_g6({}) == ""


@pytest.mark.parametrize("phan_tich, dau", [
    ([{"id": "MT1", "vai": "chinh", "tham_so": {"loai_dac_thu": "du_bao"}}], "chưa đánh giá hiệu năng của mô hình này"),
    (None, "[CẦN KẾT QUẢ THẬT"),
    ([{"id": "NC", "vai": "nhom_con", "tham_so": {"loai_dac_thu": "du_bao", "hieu_nang_theo": ["gioi"]}}],
     "[CẦN KẾT QUẢ THẬT")])  # đã khai mà chưa có số qua kiểm ⇒ ô chờ, không nói «chưa đánh giá»
def test_doan_cong_bang_khi_chua_co_so(tmp_path, phan_tich, dau):
    if phan_tich is not None:
        (tmp_path / "G6_DAC_TA_SAP.json").write_text(json.dumps({"phan_tich": phan_tich}), encoding="utf-8",
                                                     newline="\n")
    van = "\n".join(G7.cong_bang_du_bao_g7(tmp_path))
    assert van.startswith("*Tính công bằng:* ") and dau in van


def test_k18_nhan_cau_moi_va_khong_nhan_cau_cu():
    """TRIPOD+AI 23a đòi số ở từng phân nhóm; 25 (Bàn luận) đòi bàn tính công bằng — câu cũ «chỉ diễn giải thăm dò»
    từng đủ để đạt."""
    def dat(muc, i, cau):
        yt = TB._GHI_DE[("TRIPOD+AI 2024", muc)]["yeu_to"][i]
        return bool(KC._tim(yt.mau, [(1, cau)], yt.nhan))

    so = [y.ten for y in TB._GHI_DE[("TRIPOD+AI 2024", "23a")]["yeu_to"]]
    nhom = next(i for i, x in enumerate(so) if "nhóm" in x)
    [cau] = [d for d in _in(_hieu_nang()).splitlines() if d.startswith("Hiệu năng của cùng")]
    assert dat("23a", nhom, cau)
    assert not dat("23a", nhom, "Phân nhóm tiền định theo giới chỉ diễn giải thăm dò.")
    ban = [y.ten for y in TB._GHI_DE[("TRIPOD+AI 2024", "25")]["yeu_to"]]
    cb = next(i for i, x in enumerate(ban) if "công bằng" in x)
    assert dat("25", cb, "*Tính công bằng:* " + G7._cau_cong_bang_g6({"dac_thu": _hieu_nang()}))
    assert not dat("25", cb, "Kết quả phân nhóm chỉ diễn giải thăm dò.")


# ── đề cương và hình ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_khung_bang_de_cuong_moi_muc_cua_phan_nhom_mot_dong():
    """Chương dự kiến kết quả phải có đúng bảng mà G6 và bản thảo in, thay hai dòng «nam», «nữ» ở bảng độ nhạy."""
    bien = {"gioi": KBB.Bien("gioi", "Giới", "nhi_phan", [("0", "Nữ"), ("1", "Nam")]),
            "tinh": KBB.Bien("tinh", "Nơi ở", "danh_dinh")}
    nc = KBB.NguCanh("prediction", ["Dự báo nhập viện"], bien, [], [])
    [gioi, tinh] = KBB._khung_hieu_nang_theo(nc, [_pt("nhom_con", "NC", hieu_nang_theo=["gioi", "tinh"]),
                                                  _pt("nhom_con", "NC2", hieu_nang_theo=["gioi"])])
    assert gioi.ten == "Hiệu năng của mô hình dự báo theo giới" and [d[0] for d in gioi.dong] == ["Nữ", "Nam"]
    assert gioi.cot[1:] == ["Số người", "Số biến cố", "Thống kê C (KTC 95%)", "Độ dốc hiệu chuẩn (KTC 95%)",
                            "Quan sát/kỳ vọng (KTC 95%)", "Điểm Brier"]
    assert all(len(d) == len(gioi.cot) for d in gioi.dong) and "không khớp lại" in " ".join(gioi.ghi_chu)
    assert len(tinh.dong) == 1  # bộ biến số chưa khai mức ⇒ một dòng trống, không bịa tên mức


def test_hinh_hieu_chuan_theo_nhom_ve_du_hai_duong(tmp_path):
    pytest.importorskip("matplotlib")
    import bieu_do_chan_doan as CD  # noqa: PLC0415

    hang = _hang()
    p, y = _nguy_co(hang, P.du_bao(hang, "y", CHIEU)), np.array([h["y"] for h in hang])
    nhom = [str(int(h["gioi"])) for h in hang]
    d = CD.ve_hieu_chuan_theo_nhom(y, p, nhom, tmp_path / "h", {"0": "Nữ", "1": "Nam"})
    assert list(d["phan_nhom"]) == ["Nữ", "Nam"] and d["khong_ve"] == {} and (tmp_path / "h.png").is_file()
    assert d["phan_nhom"]["Nữ"]["n"] == nhom.count("0")
    it = [m if i > 20 else "2" for i, m in enumerate(nhom)]
    d = CD.ve_hieu_chuan_theo_nhom(y, p, it, tmp_path / "k", {"0": "Nữ", "1": "Nam", "2": "Khác"})
    assert list(d["khong_ve"]) == ["Khác"] and "Khác" not in d["phan_nhom"]
    with pytest.raises(CD.LoiBieuDo, match="phân nhóm"):
        CD.ve_hieu_chuan_theo_nhom(y[:12], p[:12], nhom[:12], tmp_path / "x")


def _ve(tmp_path, hang, vai="nhom_con", **ts):
    import hinh_g6 as HG  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    df = pd.DataFrame(hang)
    thu_muc = tmp_path / HG.THU_MUC
    thu_muc.mkdir(exist_ok=True)
    pt = {"id": "NC", "vai": vai, "tham_so": _pt(hieu_nang_theo=["gioi"], **ts)["tham_so"]}
    return HG.hinh_cua_phan_tich("S", pt, thu_muc, lambda _s, _c, _l: df.copy())


def test_bo_hinh_g6_chi_ve_hinh_moi_o_phan_tich_phan_nhom(tmp_path):
    pytest.importorskip("matplotlib")
    [h] = _ve(tmp_path, _hang())
    assert h["loai"] == "hieu-chuan-theo-nhom" and "trang_thai" not in h and (tmp_path / h["tep"]).is_file()
    chinh = {x["loai"] for x in _ve(tmp_path, _hang(), vai="chinh")}
    assert {"hieu-chuan-theo-nhom", "hieu-chuan", "roc"} <= chinh


def test_phan_nhom_qua_it_bien_co_thi_bo_hinh_co_ly_do(tmp_path):
    """Bảng số vẫn có; hình không vẽ được vì ít biến cố là đặc điểm của dữ liệu, không phải lỗi chặn cổng."""
    pytest.importorskip("matplotlib")
    dem, hang = 0, []
    for h in _hang(n=400):
        dem += h["y"]
        hang.append({**h, "y": h["y"] if dem <= 15 else 0})
    [h] = _ve(tmp_path, hang)
    assert h["trang_thai"] == "KHONG_CAN" and "phân nhóm" in h["ly_do"] and "tep" not in h
