# -*- coding: utf-8 -*-
"""Khoá HỆ THỐNG — điều kiện (9) kiểm cuối NĂM TRỤC (`tools/khoa_he_thong.py`, 10–11/12/2026).

Bác sĩ 10/12/2026 (nguyên văn): «Một cổng ,một hệ thống nghiên cứu y khoa và một nghiên cứu y khoa được khoá sau khi
vượt qua kiểm tra cuối cùng về tính khoa học, đạo đức, chất lượng, truy vết và khả năng tái lập.» Đo trước khi vá: khoá
hệ thống có tám điều kiện nhưng KHÔNG có kiểm năm trục. Test khoá:
  • mỗi trục cần ≥ 1 phép đo RIÊNG của hệ — thiếu ⇒ ⚪ (không khoá được), không bao giờ xanh;
  • phép đo riêng 🔴 ⇒ trục 🔴; điều kiện (1)–(8) chỉ PHẢN CHIẾU vào trục cùng nghĩa (nêu tên, không lặp lý do);
  • từng phép đo riêng thật (khung 11 cổng, Q1–Q8, ed1, hiến chương, vết kiểm toán, lock, khối agent, bản kê) đỏ đúng
    lúc và hỏng ⇒ ⚪ riêng phép đó.
Nguồn đo TIÊM hoặc repo giả trong tmp_path — ngoại tuyến, không gọi GitHub, không đọc khoá ký. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chuan_khoa as CK  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
import khoa_he_thong as KH  # noqa: E402
import lop_quy_chuan as LQ  # noqa: E402
import nguyen_tac_cong as NTC  # noqa: E402
import sinh_tai_lieu_trach_nhiem as S  # noqa: E402
import test_khoa_he_thong_20261210 as T8  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

TRUC = [t for t, _ in KH.NAM_TRUC_HE]


@pytest.fixture()
def goc(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "config").mkdir()
    return tmp_path


def _chay(goc, gia):
    return KH.danh_gia(goc, nguon=gia.nguon())


# ═════════════════════════════════ điều kiện (9) ═══════════════════════════════════════════════
def test_bang_dieu_kien_co_nam_truc_va_truc_khop_khoa_cong():
    assert ("nam_truc" in dict(KH.DIEU_KIEN)) and len(KH.DIEU_KIEN) == 9
    assert TRUC == [t for t, _ in CK.NAM_TRUC]
    assert set(KH.PHAN_CHIEU_TRUC) == set(TRUC)
    assert {k for v in KH.PHAN_CHIEU_TRUC.values() for k in v} <= set(dict(KH.DIEU_KIEN))


def test_moi_truc_co_phep_do_rieng_dat_thi_dat(goc):
    kq = _chay(goc, T8.Gia())
    x = kq["dieu_kien"]["nam_truc"]
    assert kq["ket"] == KH.DAT and x["tt"] == KH.XANH
    assert all(v["ket"] == KH.XANH for v in x["nam"].values())


def test_truc_khong_co_phep_do_rieng_la_chua_do(goc):
    g = T8.Gia()
    g.nt5["tai_lap"] = []
    kq = _chay(goc, g)
    x = kq["dieu_kien"]["nam_truc"]
    assert kq["ket"] == KH.CHUA_DO and x["nam"]["tai_lap"]["ket"] == KH.CHUA_DO_TT
    assert any("tái lập: trục không có phép đo riêng" in c for c in x["chi_tiet"])


def test_phan_chieu_khong_lap_phep_do_rieng(goc):
    """Phản chiếu XANH không lấp chỗ trống: trục chất lượng có (4)(5)(8) 🟢 nhưng không phép đo riêng ⇒ ⚪."""
    g = T8.Gia()
    g.nt5["chat_luong"] = []
    x = _chay(goc, g)["dieu_kien"]["nam_truc"]
    assert x["nam"]["chat_luong"]["ket"] == KH.CHUA_DO_TT
    assert x["nam"]["chat_luong"]["phan_chieu"] == {"capa_he": KH.XANH, "dot_bien": KH.XANH, "ci": KH.XANH}


def test_phep_do_rieng_do_la_do_va_neu_ten(goc):
    g = T8.Gia()
    g.nt5["dao_duc"] = [{"nguon": "YC-22 ed1", "tt": KH.DO, "chi_tiet": ["luật đang TẮT"]}]
    kq = _chay(goc, g)
    x = kq["dieu_kien"]["nam_truc"]
    assert kq["ket"] == KH.CHUA_DAT and x["tt"] == KH.DO and x["nam"]["dao_duc"]["ket"] == KH.DO
    assert any(c.startswith("🔴 đạo đức — YC-22 ed1: luật đang TẮT") for c in x["chi_tiet"])


def test_dieu_kien_khac_do_phan_chieu_vao_truc_chi_neu_ten(goc):
    g = T8.Gia()
    g.capa = ([{"ma": "CAPA-9", "trang_thai": "MO"}], {"do": [], "vang": [], "dem": {}, "tong": 1})
    x = _chay(goc, g)["dieu_kien"]["nam_truc"]
    assert x["nam"]["chat_luong"]["ket"] == KH.DO
    assert any("chất lượng — phản chiếu điều kiện capa_he" in c for c in x["chi_tiet"])
    assert not any("CAPA-9" in c for c in x["chi_tiet"])  # lý do nằm ở điều kiện (4), không lặp
    assert x["nam"]["khoa_hoc"]["ket"] == KH.XANH


def test_trang_thai_la_cua_phep_do_la_chua_do(goc):
    g = T8.Gia()
    g.nt5["truy_vet"] = [{"nguon": "lạ", "tt": "dat", "chi_tiet": []}]
    x = _chay(goc, g)["dieu_kien"]["nam_truc"]
    assert x["nam"]["truy_vet"]["ket"] == KH.CHUA_DO_TT


@pytest.mark.parametrize("hong", ["vang", "nem", "khong_dict"])
def test_nguon_nam_truc_hong_la_chua_do(goc, hong):
    g = T8.Gia()
    nguon = g.nguon()
    if hong == "vang":
        del nguon["nam_truc"]
    elif hong == "nem":
        g.loi["nam_truc"] = RuntimeError("hỏng")
        nguon = g.nguon()
    else:
        nguon["nam_truc"] = lambda *_a: ["không phải dict"]
    kq = KH.danh_gia(goc, nguon=nguon)
    assert kq["dieu_kien"]["nam_truc"]["tt"] == KH.CHUA_DO_TT and kq["ket"] == KH.CHUA_DO


def test_bao_cao_in_dieu_kien_chin(goc):
    assert "(9) Kiểm cuối năm trục" in KH.in_bao_cao(_chay(goc, T8.Gia()))


# ═════════════════════════════════ phép đo riêng thật ══════════════════════════════════════════
def _goc_cau_hinh(tmp_path: Path) -> Path:
    (tmp_path / "config").mkdir(exist_ok=True)
    for t in ("nguyen_tac_cong.json", "nam_truc_khoa.json"):
        shutil.copy(ROOT / "config" / t, tmp_path / "config" / t)
    return tmp_path


def test_khung_nam_truc_that_du_11_cong():
    phu = KH._do_phu_cong(ROOT)
    assert all(phu[t]["tt"] == KH.XANH for t in TRUC)


def test_khung_thieu_tieu_chi_bo_sung_la_do(tmp_path):
    g = _goc_cau_hinh(tmp_path)
    p = g / "config" / "nam_truc_khoa.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    del d["bo_sung"]["G9"]["tai_lap"]
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")
    phu = KH._do_phu_cong(g)
    assert phu["tai_lap"]["tt"] == KH.DO and "G9" in phu["tai_lap"]["chi_tiet"][0]
    assert phu["khoa_hoc"]["tt"] == KH.XANH


def test_phu_nam_truc_khop_tinh_doc_lap():
    ntc, ch = NTC.doc(), CK.doc_nam_truc()
    phu = CK.phu_nam_truc(ntc, ch)
    for g in CK.Q.CONG:
        for t in TRUC:
            nt = [n for n in (ntc["cong"].get(g) or []) + list(ntc.get("nguyen_tac_xuyen_cong") or [])
                  if t in {CK.truc_cua_nhan(x) for x in n.get("chung") or []}]
            bs = ((ch["bo_sung"].get(g) or {}).get(t)) or []
            assert len(phu[g][t]) == len(nt) + len(bs), (g, t)


@pytest.mark.parametrize("tt,ky_vong", [(LQ.LOI, KH.DO), (LQ.VIEC, KH.DO), (LQ.KHONG_DO, KH.CHUA_DO_TT)])
def test_quy_chuan_chua_dat(monkeypatch, tt, ky_vong):
    monkeypatch.setattr(LQ, "kiem", lambda repo: {"phep_do": [
        {"ma": "Q1", "trang_thai": LQ.DAT, "chi_tiet": []}, {"ma": "Q8", "trang_thai": tt, "chi_tiet": ["mất chốt"]}],
        "so_chuan": 1})
    x = KH._do_quy_chuan(ROOT)
    assert x["tt"] == ky_vong and x["chi_tiet"][0].startswith("Q8")


def test_quy_chuan_dat(monkeypatch):
    monkeypatch.setattr(LQ, "kiem", lambda repo: {"phep_do": [{"ma": "Q1", "trang_thai": LQ.DAT}], "so_chuan": 9})
    assert KH._do_quy_chuan(ROOT)["tt"] == KH.XANH


def test_ed1_tat_la_do(monkeypatch):
    monkeypatch.setenv("EBM_ED1_BAT_BUOC", "0")
    assert KH._do_ed1()["tt"] == KH.DO
    monkeypatch.delenv("EBM_ED1_BAT_BUOC")
    assert KH._do_ed1()["tt"] == KH.XANH


@pytest.mark.parametrize("loi,chua,ky_vong", [(["R-26: thiếu phép đo"], [], KH.DO), ([], ["vắng gốc"], KH.CHUA_DO_TT),
                                              ([], [], KH.XANH)])
def test_hien_chuong(monkeypatch, loi, chua, ky_vong):
    monkeypatch.setattr(G, "kiem_hien_chuong_tep", lambda repo, goc: {"loi": loi, "chua_do": chua, "dem": {}})
    assert KH._do_hien_chuong(ROOT)["tt"] == ky_vong


def test_vet_kiem_toan_bi_sua_la_do(tmp_path):
    qd = tmp_path / "qms"
    V.ghi_su_kien(qd, "THAY_DOI_HE_THONG", "x", {"vai": "he_thong", "ma": "t"}, "lý do")
    assert KH._do_vet(tmp_path)["tt"] == KH.XANH
    p = V.tep_so(qd)
    p.write_text(p.read_text(encoding="utf-8").replace("lý do", "lý do đã sửa"), encoding="utf-8", newline="\n")
    assert KH._do_vet(tmp_path)["tt"] == KH.DO


@pytest.mark.parametrize("noi_dung,ky_vong", [("a==1.0\nb==2 # ghi chú\n", KH.XANH), ("a==1.0\nb>=2\n", KH.DO),
                                              ("# chỉ chú thích\n", KH.DO), (None, KH.DO)])
def test_lock_ghim_phien_ban(tmp_path, noi_dung, ky_vong):
    if noi_dung is not None:
        (tmp_path / KH.TEP_LOCK).write_text(noi_dung, encoding="utf-8", newline="\n")
    assert KH._do_lock(tmp_path)["tt"] == ky_vong


def test_lock_that_ghim_het():
    assert KH._do_lock(ROOT)["tt"] == KH.XANH


def test_khoi_agent_lech_bo_sinh_la_do(monkeypatch, tmp_path):
    monkeypatch.setattr(S, "ke_hoach", lambda d: [(tmp_path / "a.md", "cũ", "mới"), (tmp_path / "b.md", "x", "x")])
    x = KH._do_khoi_agent(tmp_path)
    assert x["tt"] == KH.DO and x["chi_tiet"] == ["lệch bản sinh: a.md"]
    monkeypatch.setattr(S, "ke_hoach", lambda d: [(tmp_path / "b.md", "x", "x")])
    assert KH._do_khoi_agent(tmp_path)["tt"] == KH.XANH


@pytest.mark.parametrize("ma,ky_vong", [(0, KH.XANH), (1, KH.DO)])
def test_ban_ke_agent_check(tmp_path, ma, ky_vong):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "regenerate_agent_manifest.py").write_text(
        f"import sys\nprint('CHECK FAIL' if {ma} else 'CHECK PASS')\nsys.exit({ma})\n", encoding="utf-8", newline="\n")
    assert KH._do_ban_ke_agent(tmp_path)["tt"] == ky_vong


def test_mot_phep_do_hong_chi_phep_do_do_la_chua_do(monkeypatch):
    for ten in ("_do_quy_chuan", "_do_hien_chuong", "_do_vet", "_do_lock", "_do_khoi_agent", "_do_ban_ke_agent",
                "_do_co_rui_ro",
                "_do_luot_dot_bien"):
        monkeypatch.setattr(KH, ten, lambda *_a, _t=ten: KH._phep(_t, KH.XANH, ["đạt"]))

    def hong():
        raise RuntimeError("gate_contract hỏng")
    monkeypatch.setattr(KH, "_do_ed1", hong)
    ra = KH.do_nam_truc_rieng(KH.BASE)
    assert [x["tt"] for x in ra["dao_duc"]] == [KH.XANH, KH.CHUA_DO_TT, KH.XANH]
    assert all(x["tt"] == KH.XANH for t in TRUC if t != "dao_duc" for x in ra[t])
    assert {t: len(v) for t, v in ra.items()} == {"khoa_hoc": 2, "dao_duc": 3, "chat_luong": 2, "truy_vet": 3,
                                                  "tai_lap": 4}


def test_khung_hong_la_chua_do_moi_truc(monkeypatch):
    for ten in ("_do_quy_chuan", "_do_hien_chuong", "_do_vet", "_do_lock", "_do_khoi_agent", "_do_ban_ke_agent",
                "_do_co_rui_ro",
                "_do_luot_dot_bien"):  # 11/12/2026: phép đo lượt đột biến gọi GitHub — giả lập, test ngoại tuyến
        monkeypatch.setattr(KH, ten, lambda *_a, _t=ten: KH._phep(_t, KH.XANH, ["đạt"]))
    monkeypatch.setattr(KH, "_do_ed1", lambda: KH._phep("ed1", KH.XANH, ["đạt"]))

    def hong(_goc):
        raise ValueError("nam_truc_khoa.json hỏng")
    monkeypatch.setattr(KH, "_do_phu_cong", hong)
    ra = KH.do_nam_truc_rieng(KH.BASE)
    assert all(ra[t][0]["tt"] == KH.CHUA_DO_TT for t in TRUC)


def test_goc_khac_doc_qua_cong_cu_cua_repo_do(monkeypatch, tmp_path):
    monkeypatch.setattr(KH, "json_tu_repo", lambda goc, lenh, chay=None: {"goc": str(goc), "lenh": lenh})
    assert KH.do_nam_truc_rieng(tmp_path) == {"goc": str(tmp_path),
                                              "lenh": ["tools/khoa_he_thong.py", "nam-truc-rieng", "--json"]}


def test_cli_nam_truc_rieng_in_json(monkeypatch, capsys):
    monkeypatch.setattr(KH, "do_nam_truc_rieng", lambda goc: {"khoa_hoc": []})
    assert KH.main(["nam-truc-rieng"]) == 0
    assert json.loads(capsys.readouterr().out) == {"khoa_hoc": []}


def test_nguon_that_noi_day_nam_truc():
    assert KH.nguon_that()["nam_truc"] is KH.do_nam_truc_rieng


def test_nguyen_tac_goc_khong_lam_lech_sys_path(monkeypatch, tmp_path):
    """Đo thật 11/12/2026: mô-đun repo gốc chèn cây chính lên đầu sys.path ⇒ các điều kiện sau nạp NHẦM mã cây chính.
    `_nguyen_tac_that` phải trả sys.path và bỏ mô-đun vừa nạp từ repo gốc."""
    goc = tmp_path / "goc"
    (goc / "tools" / "mo_dun").mkdir(parents=True)
    (goc / "tools" / "mo_dun" / "mo_dun_gia_nt5.py").write_text("X = 1\n", encoding="utf-8", newline="\n")
    (goc / "tools" / "khoa_nguyen_tac.py").write_text(
        "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).parent / 'mo_dun'))\n"
        "import mo_dun_gia_nt5  # noqa\nKHOA, KDD = 'KHOA', 'KHONG_DO_DUOC'\n"
        "def nap():\n    return {}\n"
        "def danh_gia(d, g):\n"
        "    return {'bo': [{'ma': 'KNT-01', 'trang_thai': 'KHOA'}], 'loi_so': [], 'co_do': False}\n",
        encoding="utf-8", newline="\n")
    monkeypatch.setenv("EBM_WORKSPACE_ROOT", str(goc))
    truoc = list(sys.path)
    kq = KH._nguyen_tac_that(KH.BASE)
    assert kq["kq"]["bo"][0]["trang_thai"] == "KHOA"
    assert sys.path == truoc and "mo_dun_gia_nt5" not in sys.modules


# ── 11/12/2026: trục đạo đức đo cờ rủi ro cao V7 (tắt mặc định, chỉ True mới bật) ──
_CO_MAU = '''
from typing import Dict
DEFAULT_FEATURE_FLAGS = {k: False for k in (
    "v7_clinical_release", "v7_production_pathway", "v7_auto_apply_recommendations", "v7_patient_education_export",
    "v7_emr_write", "v7_chatgpt_project_export", "v7_research_official_analysis")}
HIGH_RISK_FEATURE_FLAGS = tuple(DEFAULT_FEATURE_FLAGS)
def merge_feature_flags(o=None):
    m = dict(DEFAULT_FEATURE_FLAGS)
    m.update({k: (v is True) for k, v in (o or {}).items()})
    return m
'''


def _co(tmp_path, thay=None):
    d = tmp_path / "app" / "core"
    d.mkdir(parents=True)
    src = _CO_MAU
    for cu, moi in (thay or {}).items():
        assert src.count(cu) == 1
        src = src.replace(cu, moi)
    (d / "feature_flags.py").write_text(src, encoding="utf-8", newline="\n")
    return tmp_path


def test_co_rui_ro_repo_that_xanh():
    assert KH._do_co_rui_ro(KH.BASE)["tt"] == KH.XANH


def test_co_rui_ro_mau_dung_xanh(tmp_path):
    assert KH._do_co_rui_ro(_co(tmp_path))["tt"] == KH.XANH


@pytest.mark.parametrize("cu,moi", [
    ('m.update({k: (v is True)', 'm.update({k: bool(v)'),  # ép kiểu lỏng: "false" bật cờ
    ('{k: False for k in (', '{k: (k == "v7_emr_write") for k in ('),  # một cờ mặc định BẬT
    ('    "v7_emr_write", ', '    '),  # cờ biến khỏi bộ mặc định
])
def test_co_rui_ro_hong_la_do(tmp_path, cu, moi):
    assert KH._do_co_rui_ro(_co(tmp_path, {cu: moi}))["tt"] == KH.DO


def test_co_rui_ro_mat_tep_la_do(tmp_path):
    assert KH._do_co_rui_ro(tmp_path)["tt"] == KH.DO


def test_vung_khoa_phu_lop_v7():
    assert "app/core" in KH.VUNG_KHOA
