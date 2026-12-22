# -*- coding: utf-8 -*-
"""Báo cáo chất lượng ĐÃ LƯU phải nói cùng một điều với lượt chấm sống (kiểm toàn diện 23/12/2026).

Ca thật: chủ nhiệm khoá lại G1 của BTM, G2 chấm sống «sẵn sàng nộp» mà G2_QUALITY_REPORT vẫn ghi «còn chờ người điền»;
G3 của C1a cũng lệch như vậy. Mọi quyết định của hệ đọc lượt chấm sống, nhưng người mở tệp thì đọc bản lưu.
Ngoại tuyến, bộ chấm giả cắm vào sys.modules. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import re
import sys
import types
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import chay_xuyen_suot as CXS  # noqa: E402
import cong_song as CS  # noqa: E402
import kiem_chi_tiet_he_nghien_cuu as KC  # noqa: E402
import xac_nhan_lai_cong as XNL  # noqa: E402

DE_TAI = "PYTEST-bao-cao-luu"


def _ghi(p: Path, v) -> None:
    p.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8", newline="\n")


def _doc(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def _xoa_dem():
    CS.xoa_dem()
    yield
    CS.xoa_dem()


@pytest.fixture
def kho(tmp_path, monkeypatch):
    """Đề tài giả: `dat(cổng, sống, báo_cáo_lưu, checkpoint_lưu)` cắm bộ chấm giả và ghi tệp lưu."""
    out = tmp_path / "exports" / DE_TAI
    out.mkdir(parents=True)
    _ghi(out / "study_meta.json", {"title": "giả"})
    goi: list[tuple[str, bool]] = []

    def dat(gate: str, song: str, bao_cao: str | None, cp: str | None, *, chan: bool = False, hong: bool = False,
            ghi_duoc: bool = True) -> None:
        def evaluate_study(study, out_dir, *, write=True, repo_root=None):
            goi.append((gate, write))
            if write and hong:
                raise OSError("đĩa đầy")
            if write and ghi_duoc:
                _ghi(Path(out_dir) / f"{gate}_QUALITY_REPORT.json", {"status": song})
                _ghi(Path(out_dir) / f"{gate}_checkpoint.json", {"gate": gate, "quality_gate": {"status": song}})
            return {"status": song, "automatic_criteria": [], "human_criteria": []}
        mod = types.ModuleType(f"{gate.lower()}_quality_gate")
        mod.evaluate_study = evaluate_study
        monkeypatch.setitem(sys.modules, mod.__name__, mod)
        if bao_cao:
            _ghi(out / f"{gate}_QUALITY_REPORT.json", {"status": bao_cao})
        c = {"gate": gate}
        if cp:
            c["quality_gate"] = {"status": cp}
        if chan:
            c["needs_input"] = {"blocked": True}
        _ghi(out / f"{gate}_checkpoint.json", c)
    return types.SimpleNamespace(out=out, goc=tmp_path, dat=dat, goi=goi)


# ─────────────────────────────────────────────────────────────── phát hiện
@pytest.mark.parametrize("bao_cao,cp,so", [
    ("READY", "READY", 0), ("DRAFT", "READY", 1), ("READY", "DRAFT", 1), ("DRAFT", "DRAFT", 2), (None, "DRAFT", 1),
    ("DRAFT", None, 1), (None, None, 0)])
def test_dem_dung_tep_dang_noi_khac(kho, bao_cao, cp, so):
    kho.dat("G2", "READY", bao_cao, cp)
    lech = CS.bao_cao_luu_lech("G2", DE_TAI, kho.out)
    assert len(lech) == so, lech
    assert all("ghi DRAFT, chấm sống READY" in x for x in lech)
    assert all(not ghi for _, ghi in kho.goi), "phát hiện là phép đo chỉ đọc"


def test_cong_dang_bi_chan_hoac_chua_chay_khong_goi_la_lech(kho):
    kho.dat("G6", "PASS", "BLOCKED", "BLOCKED", chan=True)
    assert CS.bao_cao_luu_lech("G6", DE_TAI, kho.out) == []
    assert CS.bao_cao_luu_lech("G7", DE_TAI, kho.out) == []


def test_khong_cham_song_duoc_thi_khong_noi_la_lech(kho, monkeypatch):
    kho.dat("G2", "READY", "DRAFT", "DRAFT")

    def hong(*a, **k):
        raise RuntimeError("thiếu thư viện")
    monkeypatch.setattr(sys.modules["g2_quality_gate"], "evaluate_study", hong)
    assert CS.bao_cao_luu_lech("G2", DE_TAI, kho.out) == []


@pytest.mark.parametrize("gate", CS.CONG_KY_TREN_CHECKPOINT)
def test_checkpoint_da_ky_dung_yen_khong_bi_goi_la_lech(kho, gate):
    kho.dat(gate, "PASS_LOCKED", "PASS_LOCKED", "READY_FOR_SIGNATURE")
    assert CS.bao_cao_luu_lech(gate, DE_TAI, kho.out) == []


def test_cong_ky_tren_checkpoint_khop_voi_approve_gate():
    """Thêm cổng mà approve_gate đòi ký trên checkpoint thì danh sách này phải theo."""
    ma = (TOOLS / "approve_gate.py").read_text(encoding="utf-8")
    ky = {f"G{a or b}" for a, b in re.findall(
        r'expected_artifact = study_dir / (?:"G(\d+)_checkpoint\.json"|G(\d+)Q\.CHECKPOINT_JSON)', ma)}
    assert ky == set(CS.CONG_KY_TREN_CHECKPOINT)


# ─────────────────────────────────────────────────────────────── làm tươi
def test_lam_tuoi_chi_ghi_cong_lech_va_chi_cong_phia_sau(kho):
    kho.dat("G1", "PASS", "DRAFT", "DRAFT")
    kho.dat("G2", "READY", "DRAFT", "DRAFT")
    kho.dat("G3", "PASS", "PASS", "PASS")
    ket = CS.lam_tuoi_bao_cao(DE_TAI, kho.out, kho.goc, sau_cong="G1")
    assert [(x["gate"], x["ket"]) for x in ket] == [("G2", "đã làm tươi")]
    assert [g for g, ghi in kho.goi if ghi] == ["G2"]
    assert _doc(kho.out / "G2_QUALITY_REPORT.json")["status"] == "READY"
    assert _doc(kho.out / "G1_QUALITY_REPORT.json")["status"] == "DRAFT", "cổng gốc không thuộc phần «phía sau»"


@pytest.mark.parametrize("gate", CS.CONG_KY_TREN_CHECKPOINT)
def test_khong_bao_gio_tu_ghi_lai_cong_ky_tren_checkpoint(kho, gate):
    kho.dat(gate, "READY", "DRAFT", "DRAFT")
    truoc = {p.name: p.read_bytes() for p in kho.out.iterdir()}
    assert CS.lam_tuoi_bao_cao(DE_TAI, kho.out, kho.goc) == []
    assert {p.name: p.read_bytes() for p in kho.out.iterdir()} == truoc


@pytest.mark.parametrize("them,chu", [({"hong": True}, "chưa làm được: OSError"), ({"ghi_duoc": False}, "vẫn lệch")])
def test_ghi_khong_duoc_thi_noi_ra(kho, them, chu):
    kho.dat("G2", "READY", "DRAFT", None, **them)
    ket = CS.lam_tuoi_bao_cao(DE_TAI, kho.out, kho.goc)
    assert len(ket) == 1 and ket[0]["ket"].startswith(chu), ket


# ─────────────────────────────────────────────────────────────── ba nơi dùng
def test_kiem_chi_tiet_to_do_va_chi_dung_lenh(kho):
    kho.dat("G2", "READY_FOR_IRB_SUBMISSION", "DRAFT_NEEDS_HUMAN_COMPLETION", "READY_FOR_IRB_SUBMISSION")
    cps = {"G2": _doc(kho.out / "G2_checkpoint.json")}
    muc = [m for m in KC.kiem_cong("G2", DE_TAI, kho.out, cps, {}, {}, {}) if "Báo cáo đã lưu" in m.nhan]
    assert len(muc) == 1 and muc[0].muc == KC.DO and muc[0].may_sua
    assert "g2_quality_gate.py --study" in muc[0].hanh_dong
    _ghi(kho.out / "G2_QUALITY_REPORT.json", {"status": "READY_FOR_IRB_SUBMISSION"})
    CS.xoa_dem()
    assert not [m for m in KC.kiem_cong("G2", DE_TAI, kho.out, cps, {}, {}, {}) if "Báo cáo đã lưu" in m.nhan]


def test_xac_nhan_lai_cong_lam_tuoi_cong_sau(kho, capsys):
    kho.dat("G2", "READY", "DRAFT", "DRAFT")
    _ghi(kho.out / "study_meta.json", {"gate_params": {"G1": {"reviewed_by_role": "PI", "dau_van_tay_chot": "cu"}}})

    def evaluate_study(study, out_dir, *, write=True, repo_root=None):
        ok = _doc(Path(out_dir) / "study_meta.json")["gate_params"]["G1"]["dau_van_tay_chot"] == "a" * 16
        return {"status": "PASS" if ok else "DRAFT", "dau_van_tay_hien_tai": "a" * 16, "human_criteria": [
            {"id": "G1-HUMAN-08", "status": "PASS" if ok else "REVIEW", "evidence": "",
             "action": f'dau_van_tay_chot="{"a" * 16}"'}]}
    rc = XNL.xac_nhan(DE_TAI, "G1", kho.goc, nhap=lambda _: XNL.CAU_DONG_Y,
                      nap=lambda _: types.SimpleNamespace(evaluate_study=evaluate_study))
    assert rc == 0
    assert _doc(kho.out / "G2_QUALITY_REPORT.json")["status"] == "READY"
    assert "báo cáo G2:" in capsys.readouterr().out


def test_chay_xuyen_suot_lam_tuoi_truoc_khi_chon_buoc_ke(kho, monkeypatch):
    kho.dat("G2", "READY", "DRAFT", "DRAFT")
    thay: list[str] = []

    class Ctx(CXS.NguCanh):
        def chuoi(self):
            return {"cong": []}
    monkeypatch.setattr(CXS, "ke_tiep", lambda ctx, chuoi: (
        thay.append(_doc(ctx.out / "G2_QUALITY_REPORT.json")["status"]) or CXS.Buoc("X", "G2", CXS.NGUOI, "chờ ký")))
    dong: list[str] = []
    b, da_lam = CXS.chay_chuoi(Ctx(DE_TAI, exports=kho.goc / "exports", so=types.SimpleNamespace()), dong.append)
    assert b.loai == CXS.NGUOI and da_lam == []
    assert thay == ["READY"], "báo cáo phải tươi TRƯỚC khi chọn bước kế và dựng gói ký"
    assert any("G2" in x and "đã làm tươi" in x for x in dong)


@pytest.mark.parametrize("muc_dich,chu", [
    ("ETHICS_SUBMISSION", "gói nộp Hội đồng Đạo đức — chưa phải gói phát hành kết quả"),
    ("REGISTRY_UPDATE", "gói cập nhật đăng ký — chưa phải gói phát hành kết quả"),
    ("JOURNAL_SUBMISSION", None), (None, None)])
def test_g10_cua_goi_truoc_du_lieu_noi_ro_khong_phai_goi_phat_hanh(kho, capsys, muc_dich, chu):
    """C1a 23/12: «G10 READY» đứng cạnh «G5 DRAFT · G6 BLOCKED» đọc như đề tài đã xong."""
    if muc_dich:
        _ghi(kho.out / "G10_RELEASE_READINESS.json", {"release": {"purpose": muc_dich}})
    ctx = CXS.NguCanh(DE_TAI, exports=kho.goc / "exports", so=types.SimpleNamespace())
    CXS.in_chuoi({"cong": [{"gate": "G5", "da_khoa": False, "muc": "DRAFT"},
                           {"gate": "G10", "da_khoa": False, "muc": "READY"}]}, ctx)
    dong = capsys.readouterr().out.strip()
    assert dong == "·G5 DRAFT  ·G10 READY" + (f" ({chu})" if chu else "")
