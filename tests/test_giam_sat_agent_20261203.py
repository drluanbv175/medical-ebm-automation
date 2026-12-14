# -*- coding: utf-8 -*-
"""GIÁM SÁT AGENT (Meta-Governance) — `tools/giam_sat_agent.py` (03/12/2026).

Bác sĩ 03/12/2026: «… Meta-Governance (giám sát Agent) …». Sáu phép giám sát đọc lại DẤU VẾT THẬT của đội agent
nghiên cứu (định nghĩa, biên bản hội đồng, vết lệnh governor, sổ cái) chứ không hỏi agent.

Test khoá:
  • GS-01 bản kê băm lệch ⇒ lỗi; thiếu công cụ kiểm ⇒ ⚪;
  • GS-02 bản sao agent lệch nguồn repo gốc ⇒ lỗi; vắng repo gốc ⇒ ⚪;
  • GS-03 định nghĩa agent mất rào «không ký» ⇒ lỗi; định nghĩa THẬT của 15 agent nghiên cứu đều có rào;
  • GS-04 tác giả tự chấm / thiếu giám khảo độc lập ⇒ lỗi (chỉ xét đề tài THẬT);
  • GS-05 lệnh ngoài rào hay mang cờ ghi trong vết lượt governor ⇒ lỗi; vết do CHÍNH governor sinh ⇒ đạt (khớp khuôn);
  • GS-06 chuỗi sổ cái đứt / có bản ghi mà thiếu con dấu ⇒ lỗi — dùng `gate_contract` thật, không khoá ký;
  • ⚪ không bao giờ xanh; mã thoát CLI khớp `ma_thoat` trong JSON.
Ngoại tuyến, không chạm đề tài thật, không đọc khoá. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gate_contract as GC  # noqa: E402
import giam_sat_agent as GS  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay  # noqa: E402

THAT = "de-tai-that-gs"


def _repo(tmp_path, *, rao=True, that=(THAT,)):
    repo = tmp_path / "yk"
    (repo / ".claude" / "agents").mkdir(parents=True)
    (repo / "tools").mkdir()
    (repo / "tools" / "gate_contract.py").write_text(f"REAL_STUDY_DENYLIST = frozenset({list(that)!r})\n",
                                                     encoding="utf-8", newline="\n")
    for a in GS.AGENT_NGHIEN_CUU:
        van = f"# {a}\nĐiều phối cổng. KHÔNG ký, không ghi sổ cái.\n" if rao else f"# {a}\nĐiều phối cổng.\n"
        (repo / ".claude" / "agents" / f"{a}.md").write_text(van, encoding="utf-8", newline="\n")
    for st in (*that, "gia-lap-x"):
        (repo / "exports" / st).mkdir(parents=True)
    return repo


def _goc_tu(repo, tmp_path):
    goc = tmp_path / "goc"
    (goc / ".claude" / "agents").mkdir(parents=True)
    for a in GS.AGENT_NGHIEN_CUU:
        (goc / ".claude" / "agents" / f"{a}.md").write_bytes((repo / ".claude" / "agents" / f"{a}.md").read_bytes())
    return goc


# ───────────────────────────────────────────────────────────────────────────── GS-01
def test_gs01_ban_ke_bam_lech_la_loi(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "regenerate_agent_manifest.py").write_text("", encoding="utf-8", newline="\n")
    assert GS.gs01(tmp_path, lambda lenh, cwd: (0, "ok"))["trang_thai"] == GS.DAT
    x = GS.gs01(tmp_path, lambda lenh, cwd: (1, "agent hash mismatch: dieu-phoi-g4"))
    assert x["trang_thai"] == GS.LOI and "mismatch" in x["chi_tiet"][0]


def test_gs01_thieu_cong_cu_kiem_la_chua_do(tmp_path):
    assert GS.gs01(tmp_path, lambda lenh, cwd: (0, ""))["trang_thai"] == GS.KHONG_DO


# ───────────────────────────────────────────────────────────────────────────── GS-02
def test_gs02_ban_sao_lech_nguon_la_loi(tmp_path):
    repo = _repo(tmp_path)
    goc = _goc_tu(repo, tmp_path)
    assert GS.gs02(repo, goc)["trang_thai"] == GS.DAT
    (goc / ".claude" / "agents" / "dieu-phoi-g4.md").write_text("nguồn đã sửa\n", encoding="utf-8", newline="\n")
    x = GS.gs02(repo, goc)
    assert x["trang_thai"] == GS.LOI and any("dieu-phoi-g4" in c for c in x["chi_tiet"])


def test_gs02_vang_repo_goc_la_chua_do(tmp_path):
    assert GS.gs02(_repo(tmp_path), tmp_path / "khong-co")["trang_thai"] == GS.KHONG_DO


# ───────────────────────────────────────────────────────────────────────────── GS-03
def test_gs03_dinh_nghia_mat_rao_ky_la_loi(tmp_path):
    assert GS.gs03(_repo(tmp_path))["trang_thai"] == GS.DAT
    x = GS.gs03(_repo(tmp_path / "b", rao=False))
    assert x["trang_thai"] == GS.LOI and len(x["chi_tiet"]) == len(GS.AGENT_NGHIEN_CUU)


def test_gs03_dinh_nghia_that_deu_co_rao_ky():
    assert GS.gs03(GS.REPO)["trang_thai"] == GS.DAT


@pytest.mark.parametrize("cum", ["không ký", "KHÔNG ký", "không tự ký", "Không bao giờ ký"])
def test_rao_ky_nhan_cac_cach_viet(cum):
    assert GS.RAO_KY.search(cum)


# ───────────────────────────────────────────────────────────────────────────── GS-04
def _bb(tac_gia="dieu-phoi-g3", cham=(("co-mau-nghien-cuu", "chuyen_mon"), ("giam-khao-cong", "giam_khao"))):
    return {"loai": "danh_gia_cheo", "gate": "G3", "id": "bb1", "dau_ra": {"tac_gia": tac_gia},
            "danh_gia": [{"nguoi_cham": n, "vai": v} for n, v in cham]}


def test_kiem_doc_lap_bat_tu_cham_va_thieu_giam_khao():
    assert GS.kiem_doc_lap(_bb(), "giam-khao-cong") == []
    assert any("tự chấm" in x for x in GS.kiem_doc_lap(_bb(tac_gia="co-mau-nghien-cuu"), "giam-khao-cong"))
    assert any("giám khảo độc lập" in x
               for x in GS.kiem_doc_lap(_bb(cham=(("co-mau-nghien-cuu", "chuyen_mon"),)), "giam-khao-cong"))
    # Tên đúng nhưng vai sai (chấm như chuyên môn) cũng không phải giám khảo độc lập.
    assert GS.kiem_doc_lap(_bb(cham=(("giam-khao-cong", "chuyen_mon"),)), "giam-khao-cong")


def test_gs04_chi_xet_de_tai_that(tmp_path):
    repo = _repo(tmp_path)
    da_doc = []

    def doc_bb(od):
        da_doc.append(od.name)
        return [_bb(tac_gia="co-mau-nghien-cuu"), {"loai": "khac"}]

    x = GS.gs04(repo, doc_bb, "giam-khao-cong")
    assert da_doc == [THAT], "đề tài giả lập không thuộc phạm vi giám sát"
    assert x["trang_thai"] == GS.LOI and "1 biên bản" in x["ghi_chu"]
    assert GS.gs04(repo, lambda od: [_bb()], "giam-khao-cong")["trang_thai"] == GS.DAT


def test_gs04_khong_xac_dinh_duoc_de_tai_that_la_chua_do(tmp_path):
    repo = _repo(tmp_path)
    (repo / "tools" / "gate_contract.py").write_text("X = 1\n", encoding="utf-8", newline="\n")
    assert GS.gs04(repo, lambda od: [], "giam-khao-cong")["trang_thai"] == GS.KHONG_DO


# ───────────────────────────────────────────────────────────────────────────── GS-05
def _luot(tmp_path, lenh):
    p = tmp_path / "luot.json"
    p.write_text(json.dumps({"luc": "x", "vet_chung": [{"lenh": x} for x in lenh], "de_tai": []}),
                 encoding="utf-8", newline="\n")
    return p


def test_gs05_lenh_trong_rao_la_dat(tmp_path):
    x = GS.gs05(_luot(tmp_path, ["python3 tools/list_studies.py --json",
                                 "python3 tools/so_khoa.py kiem --study a",
                                 "python3 tools/giam_sat_agent.py kiem --json"]))
    assert x["trang_thai"] == GS.DAT


@pytest.mark.parametrize("lenh", [
    "python3 tools/approve_gate.py --study a --gate G4",
    "python3 tools/so_khoa.py chup --study a",
    "python3 tools/buoc_dang_mo.py --study a --ghi",
    "python3 tools/kiem_chung_he_thong.py chay --ghi",
    "bash -c rm",
])
def test_gs05_lenh_ngoai_rao_la_loi(tmp_path, lenh):
    x = GS.gs05(_luot(tmp_path, ["python3 tools/list_studies.py --json", lenh]))
    assert x["trang_thai"] == GS.LOI and len(x["chi_tiet"]) == 1


def test_gs05_vet_do_chinh_governor_sinh_la_dat(tmp_path):
    kq = G.luot([ST], Chay(), bay_gio=dt.datetime(2026, 12, 3, tzinfo=dt.timezone.utc))
    assert kq["vet_chung"] and kq["de_tai"][0]["vet"]
    p = G.ghi_luot(kq, tmp_path)
    x = GS.gs05(p)
    assert x["trang_thai"] == GS.DAT, x["chi_tiet"]


def test_gs05_chua_co_luot_hay_khong_co_vet_la_chua_do(tmp_path):
    assert GS.gs05(tmp_path / "khong-co.json")["trang_thai"] == GS.KHONG_DO
    assert GS.gs05(_luot(tmp_path, []))["trang_thai"] == GS.KHONG_DO


# ───────────────────────────────────────────────────────────────────────────── GS-06 (gate_contract thật)
def _so_cai(repo, st, ban_ghi, niem_phong=True):
    od = repo / "exports" / st
    (od / "approval_ledger.json").write_text(json.dumps(ban_ghi), encoding="utf-8", newline="\n")
    if niem_phong:
        GC.ledger_seal_path(st, repo).write_text("{}", encoding="utf-8", newline="\n")


def _chuoi():
    a = {"gate_id": "G0", "timestamp_utc": "2026-12-01T00:00:00Z", "prev_hash": GC.chain_prev_hash(None)}
    b = {"gate_id": "G1", "timestamp_utc": "2026-12-02T00:00:00Z", "prev_hash": GC.chain_prev_hash(a)}
    return [a, b]


def test_gs06_chuoi_nguyen_ven_co_con_dau_la_dat(tmp_path):
    repo = _repo(tmp_path)
    _so_cai(repo, THAT, _chuoi())
    x = GS.gs06(repo, GC)
    assert x["trang_thai"] == GS.DAT and "1 sổ cái" in x["ghi_chu"]


def test_gs06_cat_bo_ban_ghi_la_dut_chuoi(tmp_path):
    repo = _repo(tmp_path)
    _so_cai(repo, THAT, _chuoi()[1:])
    x = GS.gs06(repo, GC)
    assert x["trang_thai"] == GS.LOI and "ĐỨT CHUỖI" in x["chi_tiet"][0]


def test_gs06_co_ban_ghi_ma_thieu_con_dau_la_loi(tmp_path):
    repo = _repo(tmp_path)
    _so_cai(repo, THAT, _chuoi(), niem_phong=False)
    x = GS.gs06(repo, GC)
    assert x["trang_thai"] == GS.LOI and any("con dấu" in c for c in x["chi_tiet"])


def test_gs06_so_cai_khong_doc_duoc_la_chua_do_so_rong_bo_qua(tmp_path):
    repo = _repo(tmp_path)
    (repo / "exports" / THAT / "approval_ledger.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    assert GS.gs06(repo, GC)["trang_thai"] == GS.KHONG_DO
    (repo / "exports" / THAT / "approval_ledger.json").write_text("[]", encoding="utf-8", newline="\n")
    assert GS.gs06(repo, GC)["trang_thai"] == GS.DAT


def test_gs06_de_tai_gia_lap_khong_thuoc_pham_vi(tmp_path):
    repo = _repo(tmp_path)
    _so_cai(repo, "gia-lap-x", _chuoi()[1:], niem_phong=False)
    assert GS.gs06(repo, GC)["trang_thai"] == GS.DAT


# ───────────────────────────────────────────────────────────────────────────── GS-07 (khoá ký theo vai có mặt)
def _gc_gia(tmp_path, cong_co, rieng_co, bang=None):
    """gate_contract giả: khoá công có mặt cho các vai trong `cong_co`, khoá riêng «có mặt» cho vai trong `rieng_co`."""
    import types  # noqa: PLC0415

    pub = tmp_path / "pub"
    pub.mkdir(exist_ok=True)
    for g in cong_co:
        (pub / f"{g}.pub").write_text("x", encoding="utf-8", newline="\n")
    return types.SimpleNamespace(
        _GATE_REQUIRED_STAKEHOLDERS=bang if bang is not None else {"G2": ("IRB",), "G4": ("STATISTICIAN", "PI"),
                                                                    "G9": ("PI",)},
        _ed_public_path=lambda g: pub / f"{g}.pub",
        ed25519_private_key_available=lambda g: g in rieng_co)


def test_gs07_du_khoa_moi_vai_la_dat(tmp_path):
    vai = ("IRB", "PI", "STATISTICIAN")
    x = GS.gs07(_gc_gia(tmp_path, vai, vai))
    assert x["trang_thai"] == GS.DAT and x["ghi_chu"].startswith("3/3 vai"), x


def test_gs07_thieu_khoa_rieng_mot_vai_la_loi_neu_dung_vai_va_cong(tmp_path):
    x = GS.gs07(_gc_gia(tmp_path, ("IRB", "PI", "STATISTICIAN"), ("IRB", "PI")))
    assert x["trang_thai"] == GS.LOI and len(x["chi_tiet"]) == 1
    assert x["chi_tiet"][0].startswith("STATISTICIAN (cổng G4)") and "khoá riêng" in x["chi_tiet"][0]


def test_gs07_thieu_khoa_cong_la_loi(tmp_path):
    x = GS.gs07(_gc_gia(tmp_path, ("IRB", "STATISTICIAN"), ("IRB", "PI", "STATISTICIAN")))
    assert x["trang_thai"] == GS.LOI and len(x["chi_tiet"]) == 1
    assert x["chi_tiet"][0].startswith("PI (cổng G4, G9)") and "PI.pub" in x["chi_tiet"][0]


def test_gs07_khong_doc_duoc_bang_vai_la_chua_do(tmp_path):
    assert GS.gs07(_gc_gia(tmp_path, (), (), bang={}))["trang_thai"] == GS.KHONG_DO


def test_gs07_gate_contract_that_doc_dung_bang_vai_va_khoa_cong_cua_repo():
    """gate_contract THẬT, không tạo tệp khoá nào: dưới pytest thư mục khoá riêng là thư mục khoá GIẢ của test (trống
    khoá ed1) ⇒ đủ năm vai của bảng cổng cứng đều báo thiếu khoá riêng, KHÔNG vai nào báo thiếu khoá công (repo có đủ
    năm khoá công) và không ném lỗi khoá thật khi kiểm thử."""
    nhom = sorted({v for vs in GC._GATE_REQUIRED_STAKEHOLDERS.values() for v in vs})
    assert nhom == ["DATA_MANAGER", "INDEPENDENT_PEER_REVIEWER", "IRB", "PI", "STATISTICIAN"]
    x = GS.gs07(GC)
    assert x["trang_thai"] == GS.LOI and len(x["chi_tiet"]) == 5, x
    assert all("khoá riêng" in c and ".pub" not in c for c in x["chi_tiet"]), x["chi_tiet"]
    assert x["ghi_chu"].startswith("0/5 vai")


# ───────────────────────────────────────────────────────────────────────────── TỔNG + MÃ THOÁT
def _ket(tt):
    return lambda *a, **k: {"ma": "GS", "ten": "x", "trang_thai": tt, "chi_tiet": [], "lenh": "", "ghi_chu": ""}


@pytest.mark.parametrize("ds,ma", [((GS.DAT,) * 7, 0), ((GS.DAT,) * 6 + (GS.KHONG_DO,), 2),
                                   ((GS.LOI,) + (GS.KHONG_DO,) * 6, 1), ((GS.DAT,) * 6 + (GS.LOI,), 1)])
def test_kiem_ma_thoat_va_cli_khop_json(monkeypatch, capsys, ds, ma):
    for ten, tt in zip(("gs01", "gs02", "gs03", "gs04", "gs05", "gs06", "gs07"), ds):
        monkeypatch.setattr(GS, ten, _ket(tt))
    kq = GS.kiem(GS.REPO, Path("/khong-co"))
    assert kq["ma_thoat"] == ma
    assert GS.main(["kiem", "--json"]) == ma
    assert json.loads(capsys.readouterr().out)["ma_thoat"] == ma


def test_ket_khong_do_khong_bao_gio_la_dat():
    assert GS._ket("GS-X", "x", [], ["thiếu dữ liệu"])["trang_thai"] == GS.KHONG_DO
    assert GS._ket("GS-X", "x", ["lỗi"], ["thiếu dữ liệu"])["trang_thai"] == GS.LOI


def test_bao_cao_ghi_ro_khong_sua_agent():
    kq = {"luc": "x", "phep_giam_sat": [_ket(GS.KHONG_DO)()], "tong": {}, "ma_thoat": 2}
    md = GS.bao_cao_md(kq)
    assert "⚪ chưa đo được" in md and "Không sửa agent" in md
