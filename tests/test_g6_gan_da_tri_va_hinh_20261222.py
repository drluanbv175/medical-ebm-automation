"""Chỉ mục và hình G6 (22/12/2026, diễn tập BTM): số gán đa trị làm chính khi SAP chốt, forest không mất dòng, hình in
nhãn biến thay tên máy.

Ba lỗi thật: (L15) chỉ mục, forest và p đa so sánh lấy số ca đầy đủ trong khi bản thảo lấy số gộp Rubin; (L14) tên phân
tích cắt 48 ký tự làm hai phân tích trùng tên và dòng sau đè mất dòng trước; (L16) hình in `vao_truoc_0107` và cả danh
sách hiệp biến dài lấn vùng vẽ."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("matplotlib")
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tests"))
import bieu_do_hoi_quy as HQ  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import hinh_g6 as H  # noqa: E402

TS = {"n_imputations": 20}


def _tom(**mi) -> dict:
    d = {"n_total": 385, "dac_ta_phan_tich": {"group": "tuoi_10"},
            "poisson_pr": {"results": [{"variable": "tuoi_10", "PR_adj": 1.10, "CI_95": [1.03, 1.19], "p": 0.008}]},
            "multiple_imputation": {"n_imputations": 20, "results": [
                {"variable": "gioi_2", "PR_adj": 1.01, "CI_95": [0.9, 1.1], "p": 0.7},
                {"variable": "tuoi_10", "PR_adj": 1.13, "CI_95": [1.07, 1.20], "p": 0.0002, "b": 0.12, "se": 0.03}]}}
    return d | mi


# ─────────────────────────── L15: số gán đa trị ───────────────────────────
def test_sap_chot_gan_da_tri_thi_chi_muc_lay_so_gop_rubin():
    u = CS6._tom_tat_uoc_luong(_tom(), TS)
    assert (u["poisson_pr"]["PR_adj"], u["poisson_pr"]["CI_95"], u["poisson_pr"]["p"]) == (1.13, [1.07, 1.20], 0.0002)
    assert u["poisson_pr"]["gan_da_tri"] == 20
    assert u["poisson_pr"]["ca_day_du"] == {"PR_adj": 1.10, "CI_95": [1.03, 1.19], "p": 0.008}
    chu = CS6.dinh_dang_uoc_luong(u)
    assert chu.startswith("PR hiệu chỉnh 1,13 (KTC 95% 1,07–1,20)")
    assert "gán đa trị m = 20 — ca đầy đủ 1,10 (KTC 95% 1,03–1,19)" in chu


@pytest.mark.parametrize("ts", [None, {}, {"n_imputations": 0}, {"n_imputations": True}, {"n_imputations": "20"}])
def test_dac_ta_khong_chot_gan_da_tri_thi_giu_ca_day_du(ts):
    u = CS6._tom_tat_uoc_luong(_tom(), ts)
    assert u["poisson_pr"]["PR_adj"] == 1.10 and "gan_da_tri" not in u["poisson_pr"]
    assert "gán đa trị" not in CS6.dinh_dang_uoc_luong(u)


def test_mi_loi_thi_noi_ro_dang_la_ca_day_du():
    u = CS6._tom_tat_uoc_luong(_tom(multiple_imputation={"error": "không hội tụ"}), TS)
    assert u["poisson_pr"]["PR_adj"] == 1.10 and u["mi_khong_chay"] == "không hội tụ"
    assert "ca đầy đủ — gán đa trị không chạy được" in CS6.dinh_dang_uoc_luong(u)


def test_mi_bo_qua_vi_khong_thieu_thi_giu_nguyen():
    u = CS6._tom_tat_uoc_luong(_tom(multiple_imputation={"skipped": True, "reason": "không có ô thiếu"}), TS)
    assert u["poisson_pr"]["PR_adj"] == 1.10 and "mi_khong_chay" not in u


def test_khong_lay_so_cua_bien_khac_hay_thuoc_do_khac():
    khac = {"n_imputations": 20, "results": [{"variable": "gioi_2", "PR_adj": 1.01, "CI_95": [0.9, 1.1], "p": 0.7},
                                             {"variable": "tuoi_10", "OR_adj": 1.9, "CI_95": [1.1, 3.0], "p": 0.01}]}
    assert CS6._tom_tat_uoc_luong(_tom(multiple_imputation=khac), TS)["poisson_pr"]["PR_adj"] == 1.10


def test_ca_day_du_loi_ma_gan_da_tri_co_so_thi_van_co_uoc_luong():
    u = CS6._tom_tat_uoc_luong(_tom(poisson_pr={"error": "suy biến"}), TS)
    assert u["poisson_pr"]["PR_adj"] == 1.13 and u["poisson_pr"]["ca_day_du"] == {"loi": "suy biến"}
    assert CS6.dinh_dang_uoc_luong(u).endswith("gán đa trị m = 20")


def test_p_dua_vao_hieu_chinh_da_so_sanh_la_p_cua_phan_tich_chinh():
    u = CS6._tom_tat_uoc_luong(_tom(), TS)
    assert CS6.p_chinh(u) == 0.0002


# ─────────────────────────── L14: forest ───────────────────────────
def _muc(ma: str, mo_ta: str, vai: str = "phu", **pr) -> dict:
    return {"id": ma, "mo_ta": mo_ta, "vai": vai,
            "uoc_luong": {"poisson_pr": {"PR_adj": 1.2, "CI_95": [1.0, 1.4], "p": 0.04} | pr}}


def test_ten_dai_khong_bi_cat_va_trung_ten_khong_de_mat_dong():
    chung = "Mục tiêu 3 — yếu tố liên quan tới bệnh thận mạn, mô hình Poisson hiệu chỉnh, "
    cm = {"phan_tich": [_muc("A", chung + "tuổi"), _muc("B", chung + "giới"), _muc("C", "Trùng"), _muc("D", "Trùng")]}
    ten = [r["bien"] for r in H._bang_tho_hieu_chinh(cm)["PR"]]
    assert ten == [chung + "tuổi", chung + "giới", "Trùng [C]", "Trùng [D]"]
    assert {r["muc"] for r in H._bang_tho_hieu_chinh(cm)["PR"]} == {"Phân tích phụ"}


def test_gan_da_tri_va_ca_day_du_la_hai_cot():
    cm = {"phan_tich": [_muc("A", "Chính", "chinh", gan_da_tri=20,
                             ca_day_du={"PR_adj": 1.1, "CI_95": [0.9, 1.3], "p": 0.3})]}
    d = H._bang_tho_hieu_chinh(cm)["PR"]
    assert [(r["mo_hinh"], r["uoc_luong"]) for r in d] == [("Hiệu chỉnh (gán đa trị)", "1.2"),
                                                          ("Hiệu chỉnh (ca đầy đủ)", "1.1")]


def test_forest_ve_du_dong_va_giu_tron_ten(tmp_path, monkeypatch):
    cm = {"phan_tich": [_muc(f"P{i}", f"Phân tích số {i} " + "có tên rất dài để buộc phải xuống dòng nhiều lần " * 2)
                        for i in range(5)]}
    chu: list[str] = []
    luu = HQ.BC.luu
    monkeypatch.setattr(HQ.BC, "luu", lambda fig, *a, **k: (chu.extend(t.get_text() for ax in fig.axes
                                                                         for t in ax.texts), luu(fig, *a, **k))[1])
    kq = HQ.ve_forest_uoc_luong(H._bang_tho_hieu_chinh(cm)["PR"], "PR", tmp_path / "f")
    assert len(kq["dong"]) == 5
    gop = [" ".join(c.split()) for c in chu]
    for i in range(5):
        assert " ".join(cm["phan_tich"][i]["mo_ta"].split()) in gop


def test_forest_chi_muc_khong_cat_ten(tmp_path, monkeypatch):
    import khung_bieu_bang as KBB

    ten = "Độ nhạy bỏ người có mã bác sĩ trống và giữ đúng các mức của biến kết cục"
    bat: dict = {}
    monkeypatch.setattr(KBB, "ve_hinh", lambda kh, dich, du_lieu=None: bat.update(nhan=kh.dac_ta["nhan"]))
    assert CS6.ve_forest_g6({"phan_tich": [_muc("A", "x", "chinh"), _muc("B", ten, "do_nhay")]}, tmp_path)
    assert bat["nhan"][1] == ten  # 24/12/2026: tên đã mở đầu bằng «Độ nhạy» thì không ghép thêm «Độ nhạy: »


# ─────────────────────────── L16: nhãn trong hình ───────────────────────────
def _de_tai(tmp_path: Path) -> Path:
    with (tmp_path / "_bien-phai-sinh.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["ten_bien", "nhan", "kieu", "dinh_nghia", "bien_nguon", "quy_tac_ma_thieu", "dung_o",
                               "nguon", "cong_thuc", "lap_k", "nhan_gia_tri", "nguoi_duyet"], lineterminator="\n",
                           restval="")
        w.writeheader()
        w.writerow({"ten_bien": "gio_cho", "nhan": "Thời gian chờ khám", "cong_thuc": "a + 1"})
        w.writerow({"ten_bien": "muc_hl", "nhan": "Mức hài lòng", "cong_thuc": "b",
                    "nhan_gia_tri": "1, Thấp | 2, Vừa | 3, Cao"})
        for i in range(5):
            w.writerow({"ten_bien": f"hb{i}", "nhan": f"Hiệp biến số {i}", "cong_thuc": f"c{i}"})
    return tmp_path


def _bat_chu(monkeypatch) -> list[str]:
    chu: list[str] = []

    def luu(fig, dich, so_lieu=None, **_k):
        for ax in fig.axes:
            leg = ax.get_legend()
            chu.extend([ax.get_xlabel(), ax.get_ylabel(), ax.get_title(), *(t.get_text() for t in ax.texts),
                        *(t.get_text() for t in ax.get_xticklabels()),
                        *([t.get_text() for t in leg.get_texts()] if leg else [])])
    monkeypatch.setattr(HQ.BC, "luu", luu)
    return chu


def _khung_du_lieu(n: int = 240):
    import numpy as np

    r = np.random.default_rng(7)
    d = {f"hb{i}": r.normal(size=n) for i in range(5)} | {"gio_cho": r.uniform(5, 90, n)}
    d["muc_hl"] = np.clip(np.round(2 - 0.01 * (d["gio_cho"] - 45) + r.normal(0, 0.8, n)), 1, 3)  # số thực «1.0»
    d["dat"] = (r.uniform(size=n) < 0.4).astype(float)
    return pd.DataFrame(d)


@pytest.mark.parametrize("kc, kieu, loai", [("muc_hl", "ordinal", "xac-suat-thu-tu"), ("dat", "binary", "spline")])
def test_hinh_va_chu_thich_dung_nhan_bien(tmp_path, monkeypatch, kc, kieu, loai):
    d, chu, df = _de_tai(tmp_path), _bat_chu(monkeypatch), _khung_du_lieu()
    pt = {"id": "P", "vai": "chinh", "tham_so": {"outcome": kc, "group": "gio_cho", "outcome_type": kieu,
                                                   "covariates": [f"hb{i}" for i in range(5)]}}
    ra = H.hinh_cua_phan_tich("X", pt, d / "hinh", lambda _s, cot, _l: df)
    assert [h["loai"] for h in ra] == [loai]
    tat = " ".join(" ".join(chu).split())
    assert "Thời gian chờ khám" in tat and "5 hiệp biến (tên ở chú thích)" in tat
    for may in ("gio_cho", "hb0", "Hiệp biến số 0"):
        assert may not in tat, may
    mo_ta = ra[0]["mo_ta"]
    # 25/12/2026: nhãn đứng giữa chú thích thì hạ chữ đầu
    assert "thời gian chờ khám" in mo_ta and all(f"hiệp biến số {i}" in mo_ta for i in range(5)) and "hb0" not in mo_ta
    if kc == "muc_hl":
        assert "Thấp" in tat and "Cao" in tat and "1.0" not in tat


def test_it_hiep_bien_thi_liet_ke_ngay_trong_hinh(tmp_path, monkeypatch):
    d, chu, df = _de_tai(tmp_path), _bat_chu(monkeypatch), _khung_du_lieu()
    pt = {"id": "P", "vai": "chinh", "tham_so": {"outcome": "dat", "group": "gio_cho", "outcome_type": "binary",
                                                   "covariates": ["hb0", "hb1"]}}
    H.hinh_cua_phan_tich("X", pt, d / "hinh", lambda _s, cot, _l: df)
    assert "hiệu chỉnh: hiệp biến số 0, hiệp biến số 1" in "\n".join(chu)


def test_nhan_bien_phai_sinh_thang_ten_may_va_dac_ta_hong_khong_lam_mat_hinh(tmp_path):
    d = _de_tai(tmp_path)
    assert H._nhan_de_tai(d, "X")["muc_hl"] == {"nhan": "Mức hài lòng", "ma": {"1": "Thấp", "2": "Vừa", "3": "Cao"}}
    (d / "_bien-phai-sinh.csv").write_text("hỏng\n", encoding="utf-8", newline="\n")
    assert H._nhan_de_tai(d, "X") == {}


def test_xuong_dong_khong_cat_chu():
    chu = "một hai ba bốn năm sáu bảy tám"
    ra = HQ.BC.xuong_dong(chu, 10)
    assert ra.replace("\n", " ") == chu and max(map(len, ra.split("\n"))) <= 10


# ─────────────────────────── L15: G7 so chỉ mục với tóm tắt theo đúng tham số đặc tả ───────────────────────────
def test_g7_khong_bao_da_doi_gia_khi_chi_muc_lay_so_gan_da_tri(tmp_path):
    import hashlib
    import json

    import run_g7_auto as G7
    from test_g7_tu_dien_ket_qua_g6_20261115 import SHA, _manifest

    out = tmp_path / "exports" / "THU"
    _manifest(out)
    sap = out / "G4_A5_SAP_FINAL_THU.md"
    sap.write_text("# SAP\n### §5 PHÂN TÍCH PHỤ\n", encoding="utf-8", newline="\n")
    pt = {"id": "PHU1", "vai": "phu", "sap_muc": "§5", "mo_ta": "Tuổi", "tham_so": {
        "outcome": "btm", "group": "tuoi_10", "model": "poisson", **TS}}
    dt = {"nguon_sap": sap.name, "sha256_sap": hashlib.sha256(sap.read_bytes()).hexdigest(), "phan_tich": [pt]}
    (out / "G6_DAC_TA_SAP.json").write_text(json.dumps(dt, ensure_ascii=False), encoding="utf-8", newline="\n")
    tt = _tom() | {"study": "THU", "data_lock": {"status": "LOCKED_FOR_ANALYSIS", "sha256": SHA},
                   "dac_ta_phan_tich": {"outcome": "btm", "group": "tuoi_10"}}

    def chay(uoc_luong) -> str:
        (out / "G6_PHU1_analysis_summary.json").write_text(json.dumps(tt, ensure_ascii=False), encoding="utf-8",
                                                           newline="\n")
        (out / G7.TEP_SAP_KET_QUA_G6).write_text(json.dumps(
            {"study": "THU", "dac_ta": {"dau": CS6.kiem_dac_ta(out, dt)["dau"]},
             "du_lieu_khoa": {"tep": "x.csv", "sha256": SHA},
             "phan_tich": [{k: v for k, v in pt.items() if k != "tham_so"}
                           | {"trang_thai": "DA_CHAY", "gate": "G6_PHU1", "uoc_luong": uoc_luong}]},
            ensure_ascii=False), encoding="utf-8", newline="\n")
        return "\n".join(G7.dung_ket_cuc_phu_g6(out))

    assert "đã đổi sau khi lập chỉ mục" not in chay(CS6._tom_tat_uoc_luong(tt, TS))
    assert "đã đổi sau khi lập chỉ mục" in chay(CS6._tom_tat_uoc_luong(tt))


# ── cú pháp SPSS xem trước khi từ điển có trường NGÀY (22/12/2026) ───────────────────────────────────────────────────
def test_sps_xem_truoc_sinh_duoc_khi_tu_dien_co_truong_ngay(tmp_path):
    """Diễn tập BTM: từ điển có trường ngày ⇒ `KeyError: 'co_so'`, bản xem trước SPSS mất âm thầm."""
    import cau_noi_spss as CNS

    td = {
        "ngay_kham": {"loai": "text", "nhan": "Ngày khám", "kiem_tra": "date_ymd"},
        "tuoi": {"loai": "text", "nhan": "Tuổi", "kiem_tra": "integer"},
        "gioi": {"loai": "radio", "nhan": "Giới", "lua_chon": "1, Nam | 2, Nữ"},
        "khac": {"loai": "text", "nhan": "Khác, ghi rõ"},
    }
    man, canh_bao = CNS.man_tu_tu_dien(td, [], tmp_path / "x.sav")
    b = {x["cot"]: x for x in man["bien"]}
    assert set(b) == set(td)
    assert b["ngay_kham"]["so"] is True and not b["khac"]["so"]  # ngày lưu kiểu ngày (số), văn bản tự do là chuỗi
    assert not [c for c in canh_bao if "NGÀY" in c]  # chưa có dữ liệu ⇒ không báo lệch định nghĩa giả


def test_khuon_thong_ke_cot_mot_nguon():
    """Hai đường dựng thống kê cột dùng CHUNG khuôn: khoá lạ bị từ chối, bộ sưu tập không dùng chung tham chiếu."""
    import cau_noi_spss as CNS

    a, b = CNS.thong_ke_cot(), CNS.thong_ke_cot(rong=9)
    a["gia_tri"].add("1")
    assert b["gia_tri"] == set() and b["rong"] == 9 and set(a) == set(b)
    with pytest.raises(KeyError):
        CNS.thong_ke_cot(khoa_la=1)


# ── lời báo sau khi ghi sổ cái nói ĐÚNG quyết định (22/12/2026, chạy thử QĐ-1) ────────────────────────────────────────
def test_loi_bao_ghi_so_cai_dung_quyet_dinh():
    import approve_gate as AG

    duyet, tu_choi, dk = (AG.loi_bao_da_ghi(d, "G4") for d in ("APPROVED", "REJECTED", "CONDITIONAL"))
    assert "phê duyệt THẬT cho G4" in duyet[0] and "KHÔNG còn khớp hash" in duyet[1]
    for t in (tu_choi, dk):
        assert "THẬT" not in t[0] and "✅" not in t[0] and "phê duyệt" in t[0] and "G4" in t[0]
    assert "không còn hiệu lực" in tu_choi[1] and "APPROVED" in dk[1]
