"""Hạt giống của từng phân tích G6 phải là hạt giống SAP §10 (30/11/2026).

Lỗi gốc: SAP §10 chốt MỘT hạt giống «dùng chung cho MICE/bootstrap/chia đôi mẫu», nhưng đặc tả G6 không khai
`hat_giong` thì mỗi công cụ dùng hạt giống mặc định của riêng nó (engine HAT_GIONG_MI = 20261124, phân tích bổ sung
= 1) và không chốt nào đối chiếu hạt giống khai trong đặc tả với SAP. Đề tài C1a (SAP §10: set.seed(20260830)) có mục
`P1_quy_tac_firth` chưa khai hạt giống — KTC bootstrap theo cụm sẽ chạy với hạt giống 1.

Vá: `kiem` báo LỖI khi hạt giống khai trong đặc tả khác SAP; `chay` điền hạt giống SAP cho phân tích không khai.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
import chay_sap_g6 as CS  # noqa: E402

from tests.test_chay_sap_g6_20261114 import _dac_ta, _de_tai, _vao_tien_trinh, so_cai_g4  # noqa: E402

SAP_SEED = "# SAP\n§4\n\n### §10 Phần mềm và tái lập\n- R ≥ 4.3; `set.seed(20260830)` dùng chung cho MICE/bootstrap.\n"
SAP_KHONG_SEED = "# SAP\n§4\n\n### §10 Phần mềm và tái lập\n- R ≥ 4.3.\n"


def _engine(pid: str, **them) -> dict:
    return {"id": pid, "vai": "phu", "sap_muc": "§5", "mo_ta": "x",
            "tham_so": {"outcome": "g1", "group": "cho", "don_vi_phoi_nhiem": 1, **them}}


def _bo_sung(pid: str, loai: str, **cau_hinh) -> dict:
    return {"id": pid, "vai": "phu", "sap_muc": "§5", "mo_ta": "x",
            "tham_so": {"loai_bo_sung": loai, "cau_hinh": {"outcome": "y", "x": "x", "covariates": [], "cum": "c",
                                                           "muc_bien_co_epv": 0, **cau_hinh}}}


def test_doc_hat_giong_sap_tu_hop_dong():
    assert CS.seed_sap_so(SAP_SEED) == 20260830
    assert CS.seed_sap_so(SAP_KHONG_SEED) is None
    assert CS.seed_sap_so({"noi_dung": {"seed_sap": {"gia_tri": "777"}}}) == 777


def test_kiem_hat_giong_khac_sap_la_loi():
    ds = [_engine("a", hat_giong=123), _bo_sung("b", "firth", hat_giong=7), _engine("c", hat_giong=20260830),
          _bo_sung("d", "ppo", hat_giong=20260830), _engine("e")]
    loi = CS.kiem_hat_giong_sap(ds, SAP_SEED)
    assert len(loi) == 2
    assert loi[0].startswith("a: hat_giong = 123") and "20260830" in loi[0]
    assert loi[1].startswith("b: cau_hinh.hat_giong = 7")
    assert CS.kiem_hat_giong_sap(ds, SAP_KHONG_SEED) == []  # SAP chưa chốt ⇒ không đòi


def test_ap_hat_giong_sap_dien_dung_cho():
    pt, hg = CS.ap_hat_giong_sap(_engine("a"), 20260830)
    assert pt["tham_so"]["hat_giong"] == 20260830 and hg == {"gia_tri": 20260830, "nguon": "SAP §10"}
    ds = CS.doi_so_run_stats(pt)
    assert ds[ds.index("--hat-giong") + 1] == "20260830"
    goc = _bo_sung("b", "firth")
    pt, hg = CS.ap_hat_giong_sap(goc, 20260830)
    assert pt["tham_so"]["cau_hinh"]["hat_giong"] == 20260830 and hg["nguon"] == "SAP §10"
    assert "hat_giong" not in goc["tham_so"]["cau_hinh"]  # không sửa đặc tả gốc (dấu duyệt giữ nguyên)
    # loại bổ sung KHÔNG nhận hạt giống ⇒ không điền (cấu hình lạ sẽ bị kiem_cau_hinh từ chối)
    hh = _bo_sung("h", "hon_hop")
    assert CS.ap_hat_giong_sap(hh, 20260830) == (hh, None)
    # công cụ tự đọc hạt giống SAP / không nhận tham số này
    for ts in ({"pls_sem": True, "bootstrap_pls": 5000}, {"phan_tich_nhan_to": True, "tang": "t"},
               {"loai_dac_thu": "gop"}, {"bang_chung": "x"}):
        p = {"id": "z", "tham_so": ts}
        assert CS.ap_hat_giong_sap(p, 20260830) == (p, None)
    # đã khai ⇒ giữ nguyên, ghi nguồn đặc tả; SAP chưa chốt ⇒ không điền
    p = _engine("k", hat_giong=20260830)
    assert CS.ap_hat_giong_sap(p, 20260830) == (p, {"gia_tri": 20260830, "nguon": "đặc tả"})
    p = _engine("m")
    assert CS.ap_hat_giong_sap(p, None) == (p, None)


def _sap(d: Path, noi_dung: str) -> None:
    (d / "G4_A5_SAP_FINAL_SAP.md").write_text(noi_dung, encoding="utf-8", newline="\n")
    so_cai_g4(d)  # SAP thay ⇒ dấu vết ký G4 theo bản mới (hợp đồng SAP suy tại chỗ cần sổ cái, 02/12/2026)


def test_kiem_dac_ta_bat_hat_giong_lech_sap(tmp_path):
    d = _de_tai(tmp_path)
    _sap(d, SAP_SEED)
    dt = _dac_ta(d)
    k = CS.kiem_dac_ta(d, dt)
    assert k["seed_sap"] == 20260830
    assert not [x for x in k["loi"] if "hạt giống" in x]
    dt["phan_tich"][0]["tham_so"]["hat_giong"] = 5
    k = CS.kiem_dac_ta(d, dt)
    assert any(x.startswith("chinh: hat_giong = 5 nhưng SAP §10 chốt hạt giống 20260830") for x in k["loi"])


def test_chay_dung_hat_giong_sap_khi_dac_ta_khong_khai(tmp_path, monkeypatch):
    d = _de_tai(tmp_path)
    _sap(d, SAP_SEED)
    _dac_ta(d)
    goi = _vao_tien_trinh(monkeypatch, tmp_path, d)
    import hinh_g6 as HG6

    ve: list = []

    def _gian_diep(study, thu_muc, ds, *a, **k):  # hình G6 vẽ lại thủ tục ngẫu nhiên ⇒ phải nhận CÙNG hạt giống
        ve.extend(ds)
        raise RuntimeError("gián điệp hình")

    monkeypatch.setattr(HG6, "sinh", _gian_diep)
    with contextlib.redirect_stdout(io.StringIO()):
        assert CS.main(["chay", "--study", "SAP", "--chi", "chinh"]) == 0
    lenh = next(x for x in goi if "--gate" in x and x[x.index("--gate") + 1] == "G6")
    assert lenh[lenh.index("--hat-giong") + 1] == "20260830"
    assert [p["tham_so"].get("hat_giong") for p in ve] == [20260830]
    cm = json.loads((d / CS.TEP_KQ_JSON).read_text(encoding="utf-8"))
    chinh = next(x for x in cm["phan_tich"] if x["id"] == "chinh")
    assert chinh["trang_thai"] == "DA_CHAY"
    assert chinh["hat_giong"] == {"gia_tri": 20260830, "nguon": "SAP §10"}
    # đặc tả trên đĩa không đổi (dấu duyệt của thống kê viên còn nguyên)
    dt = json.loads((d / CS.TEP_DAC_TA).read_text(encoding="utf-8"))
    assert "hat_giong" not in dt["phan_tich"][0]["tham_so"]
    assert hashlib.sha256((d / "G4_A5_SAP_FINAL_SAP.md").read_bytes()).hexdigest() == dt["sha256_sap"]


# ───────────── phân tích đặc thù (dự báo: bootstrap lạc quan · kinh tế: bootstrap chi phí–hiệu quả) ─────────────
import phan_tich_thiet_ke_dac_thu as PTD  # noqa: E402


def _hang_kinh_te(n: int = 40) -> list[dict]:
    return [{"g": i % 2, "c": 100 + 37 * (i % 7) + 20 * (i % 2), "e": 0.5 + 0.03 * (i % 5) + 0.05 * (i % 2)}
            for i in range(n)]


def _hang_du_bao(n: int = 120) -> list[dict]:
    return [{"y": int((i * 7) % 10 < 3 + (i % 3)), "x": (i * 13) % 17 / 4} for i in range(n)]


def test_hat_giong_cua_dac_ta_va_mac_dinh():
    assert PTD.hat_giong_cua({}, 5) == 5
    assert PTD.hat_giong_cua({"hat_giong": 0}, 5) == 0  # 0 là hạt giống hợp lệ
    assert PTD.hat_giong_cua({"hat_giong": 20260830}, 5) == 20260830


def test_kinh_te_va_du_bao_rut_theo_hat_giong_dac_ta():
    ts = {"nhom": "g", "chi_phi": "c", "hieu_qua": "e", "nguong_wtp": 1000.0}
    a = PTD.tinh("kinh_te", _hang_kinh_te(), {**ts, "hat_giong": 20260830})
    b = PTD.tinh("kinh_te", _hang_kinh_te(), {**ts, "hat_giong": 20260830})
    c = PTD.tinh("kinh_te", _hang_kinh_te(), {**ts, "hat_giong": 7})
    assert a["bootstrap"]["hat_giong"] == 20260830 and c["bootstrap"]["hat_giong"] == 7
    assert a["ci_95_delta_c"] == b["ci_95_delta_c"] and a["ci_95_delta_c"] != c["ci_95_delta_c"]
    assert PTD.tinh("kinh_te", _hang_kinh_te(), ts)["bootstrap"]["hat_giong"] == PTD.HAT_GIONG_KT
    td = {"outcome": "y", "covariates": ["x"], "bootstrap": 30}
    d1 = PTD.tinh("du_bao", _hang_du_bao(), {**td, "hat_giong": 20260830})
    d2 = PTD.tinh("du_bao", _hang_du_bao(), {**td, "hat_giong": 7})
    assert d1["bootstrap"]["hat_giong"] == 20260830 and d2["bootstrap"]["hat_giong"] == 7
    assert d1["bootstrap"]["c_hieu_chinh"] != d2["bootstrap"]["c_hieu_chinh"]


def test_kich_ban_r_dac_thu_dung_hat_giong_dac_ta(tmp_path):
    kt = PTD.kich_ban_r("kinh_te", {"nhom": "g", "chi_phi": "c", "hieu_qua": "e", "nguong_wtp": 1000.0,
                                    "hat_giong": 20260830}, tmp_path / "a.csv", tmp_path / "b.txt")
    assert "set.seed(20260830)" in kt and f"set.seed({PTD.HAT_GIONG_KT})" not in kt
    db = PTD.kich_ban_r("du_bao", {"outcome": "y", "covariates": ["x"], "bootstrap": 50, "hat_giong": 20260830},
                        tmp_path / "a.csv", tmp_path / "b.txt")
    assert db.count("set.seed(20260830)") == 2 and f"set.seed({PTD.HAT_GIONG_BOOT})" not in db  # vòng tay + rms
    db0 = PTD.kich_ban_r("du_bao", {"outcome": "y", "covariates": ["x"], "hat_giong": 20260830},
                         tmp_path / "a.csv", tmp_path / "b.txt")
    assert db0.count("set.seed(20260830)") == 1 and "set.seed(20261115)" not in db0


def test_dong_lenh_dac_thu_nhan_hat_giong(monkeypatch):
    bat: dict = {}
    monkeypatch.setattr(PTD, "chay", lambda study, gate, loai, ts, kc: bat.update({loai: ts}) or 0)
    co_so = ["--study", "X", "--nhom", "g", "--chi-phi", "c", "--hieu-qua", "e", "--nguong-wtp", "1000"]
    assert PTD.main([*co_so, "--loai", "kinh_te", "--hat-giong", "0"]) == 0
    assert bat["kinh_te"]["hat_giong"] == 0
    assert PTD.main(["--study", "X", "--loai", "gop", "--nhan-nghien-cuu", "a", "--su-kien-can-thiep", "b",
                     "--n-can-thiep", "c", "--su-kien-chung", "d", "--n-chung", "e", "--hat-giong", "3"]) == 0
    assert "hat_giong" not in bat["gop"]  # gộp không có thủ tục ngẫu nhiên


def test_hat_giong_khong_bi_doc_nhu_cot_du_lieu(monkeypatch):
    """hat_giong là tham số, không phải tên cột — lọt vào danh sách cột thì đọc dữ liệu khoá sẽ hỏng."""
    can: dict = {}

    def _doc(study, cot, loc, cot_kem=()):
        can["cot"] = list(cot)
        raise RuntimeError("dừng sau khi bắt danh sách cột")

    monkeypatch.setattr(PTD, "_g4_da_khoa", lambda study: None)
    # 07/12/2026 (STROBE 14b, trọn vòng M5): `chay` đọc dữ liệu khoá qua `doc_du_lieu_dem_thieu` (thêm số ca thiếu
    # theo từng cột) — chặn đúng hàm `chay` gọi để bắt danh sách cột
    monkeypatch.setattr(PTD, "doc_du_lieu_dem_thieu", _doc)
    ts = {"nhom": "g", "chi_phi": "c", "hieu_qua": "e", "nguong_wtp": 1000, "hat_giong": 20260830}
    with pytest.raises(RuntimeError, match="danh sách cột"):
        PTD.chay("X", "G6", "kinh_te", ts, False)
    assert can["cot"] == ["g", "c", "e"]
    with pytest.raises(RuntimeError, match="danh sách cột"):
        PTD.chay("X", "G6", "du_bao", {"outcome": "y", "covariates": ["x"], "bootstrap": 50, "hat_giong": 7}, False)
    assert can["cot"] == ["y", "x"]


def test_chay_sap_g6_dien_hat_giong_cho_dac_thu():
    for loai in ("du_bao", "kinh_te"):
        p = {"id": loai, "tham_so": {"loai_dac_thu": loai}}
        pt, hg = CS.ap_hat_giong_sap(p, 20260830)
        assert pt["tham_so"]["hat_giong"] == 20260830 and hg == {"gia_tri": 20260830, "nguon": "SAP §10"}
        ds = CS.doi_so_run_stats(pt)
        assert ds[ds.index("--hat-giong") + 1] == "20260830"
    lech = [{"id": "kt", "tham_so": {"loai_dac_thu": "kinh_te", "hat_giong": 20261115}}]
    assert CS.kiem_hat_giong_sap(lech, SAP_SEED)[0].startswith("kt: hat_giong = 20261115")


def test_hinh_ce_dung_cung_hat_giong(tmp_path, monkeypatch):
    import bieu_do_bao_cao as BB
    import hinh_g6 as HG6

    bat: list = []
    goc = PTD.kinh_te

    def gian_diep(*a, **k):
        bat.append(k.get("hat_giong"))
        return goc(*a, **k)

    monkeypatch.setattr(PTD, "kinh_te", gian_diep)
    monkeypatch.setattr(BB, "ve_ce_plane", lambda *a, **k: {})
    monkeypatch.setattr(BB, "ve_ceac", lambda *a, **k: {})
    df = pd.DataFrame(_hang_kinh_te())
    pt = {"id": "kt", "vai": "chinh", "tham_so": {"loai_dac_thu": "kinh_te", "nhom": "g", "chi_phi": "c",
                                                  "hieu_qua": "e", "nguong_wtp": 1000.0, "hat_giong": 20260830}}
    HG6.hinh_cua_phan_tich("X", pt, tmp_path, lambda study, can, loc: df)
    assert bat == [20260830]
