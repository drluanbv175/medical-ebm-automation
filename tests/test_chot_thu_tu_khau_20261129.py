# -*- coding: utf-8 -*-
"""CHỐT THỨ TỰ KHÂU (29/11/2026) — chỉ khoá một cổng khi MỌI khâu trước nó đã khoá.

Lời bác sĩ (22/11 + 29/11/2026): «khi một cổng chưa hoàn thiện thì hệ thống phải quay lại bước đó để sửa, kiểm tra
lại, sau khi đạt chuẩn thì "khóa" bước đó và mới cho phép chuyển sang bước tiếp theo.»

Trước bản vá: thứ tự chỉ là KHUYẾN NGHỊ (buoc_dang_mo in ra) cộng vài phép kiểm cổng liền trước — `approve_gate` ký
được G4 khi G2 chưa ký hay G0 đã trôi về DRAFT. Nay:
  • `buoc_dang_mo.khau_truoc_chua_khoa(study, gate, out_dir)` trả các cổng ĐỨNG TRƯỚC chưa khoá (không đo được = chưa
    khoá; READY = chưa khoá; chưa có tài liệu = chưa khoá);
  • `approve_gate._ky` TỪ CHỐI (mã 1, không ghi ledger, không ghi artifact) khi danh sách đó khác rỗng; REJECTED và
    GATE_A/GATE_B không bị chặn.
Bộ đo được TIÊM (cham/khoa_g2) nên các ca dưới không phụ thuộc đề tài thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import approve_gate as AG  # noqa: E402
import buoc_dang_mo as BDM  # noqa: E402
import cong_song as CS  # noqa: E402


def _thu_muc(tmp_path: Path, cong=BDM.CONG) -> Path:
    """Thư mục đề tài có tài liệu cho các cổng `cong` (một tệp <GN>_x.md mỗi cổng)."""
    d = tmp_path / "exports" / "DT"
    d.mkdir(parents=True)
    for g in cong:
        (d / f"{g}_x.md").write_text("x", encoding="utf-8", newline="\n")
    return d


def _cham(muc_theo_cong):
    """Bộ chấm giả: trả mức cho từng cổng; cổng vắng ⇒ PASS."""
    def cham(gate, study, out_dir):
        m = muc_theo_cong.get(gate, "PASS")
        if isinstance(m, Exception):
            raise m
        return {"muc": m, "status": m, "nguon": "song", "ly_do": "giả"}
    return cham


def _g2(ok=True):
    return lambda study, out_dir: (ok, "giả")


def _cac_cong(ds):
    return [x["gate"] for x in ds]


# ───────────────────────────────────────────────────────────────────────────── khau_truoc_chua_khoa
def test_g0_khong_co_khau_truoc(tmp_path):
    d = _thu_muc(tmp_path)
    assert BDM.khau_truoc_chua_khoa("DT", "G0", d, cham=_cham({"G0": "BLOCKED"}), khoa_g2=_g2(False)) == []


def test_moi_khau_truoc_da_khoa_thi_rong(tmp_path):
    d = _thu_muc(tmp_path)
    assert BDM.khau_truoc_chua_khoa("DT", "G4", d, cham=_cham({}), khoa_g2=_g2(True)) == []


def test_g2_chua_ky_chan_g4(tmp_path):
    d = _thu_muc(tmp_path)
    ds = BDM.khau_truoc_chua_khoa("DT", "G4", d, cham=_cham({"G2": "READY"}), khoa_g2=_g2(False))
    assert _cac_cong(ds) == ["G2"]
    assert ds[0]["da_khoa"] is False


def test_g2_chi_can_g0_g1(tmp_path):
    """Ký G2 không đòi G3 (G3 chấm SAU G2) — chỉ đòi G0, G1."""
    d = _thu_muc(tmp_path)
    cham = _cham({"G3": "BLOCKED", "G4": "DRAFT", "G2": "READY"})
    assert BDM.khau_truoc_chua_khoa("DT", "G2", d, cham=cham, khoa_g2=_g2(False)) == []


def test_ready_khong_phai_khoa(tmp_path):
    d = _thu_muc(tmp_path)
    ds = BDM.khau_truoc_chua_khoa("DT", "G5", d, cham=_cham({"G4": "READY"}), khoa_g2=_g2(True))
    assert _cac_cong(ds) == ["G4"]


def test_cong_mem_draft_chan_cong_sau(tmp_path):
    """G0 trôi về DRAFT (sửa study_meta sau khi chốt) ⇒ mọi cổng sau bị chặn tới khi G0 khoá lại."""
    d = _thu_muc(tmp_path)
    ds = BDM.khau_truoc_chua_khoa("DT", "G10", d, cham=_cham({"G0": "DRAFT"}), khoa_g2=_g2(True))
    assert _cac_cong(ds) == ["G0"]


def test_khong_do_duoc_la_chua_khoa(tmp_path):
    d = _thu_muc(tmp_path)
    ds = BDM.khau_truoc_chua_khoa("DT", "G4", d, cham=_cham({"G1": CS.KHONG_DO_DUOC}), khoa_g2=_g2(True))
    assert _cac_cong(ds) == ["G1"]
    assert ds[0]["da_khoa"] is None


def test_bo_cham_hong_la_chua_khoa(tmp_path):
    d = _thu_muc(tmp_path)
    ds = BDM.khau_truoc_chua_khoa("DT", "G4", d, cham=_cham({"G3": RuntimeError("hỏng")}), khoa_g2=_g2(True))
    assert _cac_cong(ds) == ["G3"]
    assert ds[0]["muc"] == CS.KHONG_DO_DUOC


def test_kiem_g2_hong_la_chua_khoa(tmp_path):
    d = _thu_muc(tmp_path)

    def g2_hong(study, out_dir):
        raise OSError("sổ cái không đọc được")

    ds = BDM.khau_truoc_chua_khoa("DT", "G4", d, cham=_cham({}), khoa_g2=g2_hong)
    assert _cac_cong(ds) == ["G2"]
    assert ds[0]["da_khoa"] is None


def test_khau_truoc_chua_co_tai_lieu_la_chua_khoa(tmp_path):
    d = _thu_muc(tmp_path, cong=("G0", "G1", "G2", "G4"))  # thiếu G3
    ds = BDM.khau_truoc_chua_khoa("DT", "G4", d, cham=_cham({}), khoa_g2=_g2(True))
    assert _cac_cong(ds) == ["G3"]
    assert ds[0]["muc"] == BDM.CHUA_CHAY


def test_liet_ke_moi_khau_chua_khoa_dung_thu_tu(tmp_path):
    d = _thu_muc(tmp_path)
    ds = BDM.khau_truoc_chua_khoa("DT", "G8", d, cham=_cham({"G1": "DRAFT", "G6": "BLOCKED", "G7": "READY"}),
                                  khoa_g2=_g2(False))
    assert _cac_cong(ds) == ["G1", "G2", "G6", "G7"]


def test_khoa_ngoai_thu_tu_van_tinh_la_khoa(tmp_path):
    """Một cổng sau khoá trước (KHOA_NGOAI_THU_TU) không làm hỏng phép đo cổng trước — chỉ đếm cổng ĐỨNG TRƯỚC."""
    d = _thu_muc(tmp_path)
    ds = BDM.khau_truoc_chua_khoa("DT", "G3", d, cham=_cham({"G3": "BLOCKED"}), khoa_g2=_g2(True))
    assert ds == []


def test_cong_khong_hop_le(tmp_path):
    d = _thu_muc(tmp_path)
    with pytest.raises(ValueError, match="cổng không hợp lệ"):  # thông điệp rõ, không phải lỗi tuple.index
        BDM.khau_truoc_chua_khoa("DT", "GATE_A", d, cham=_cham({}), khoa_g2=_g2(True))


@pytest.mark.parametrize("muc_g", [
    {},
    {"G2": "READY"},
    {"G0": "DRAFT", "G5": "BLOCKED"},
    {"G1": CS.KHONG_DO_DUOC, "G4": "READY", "G9": "DRAFT"},
])
@pytest.mark.parametrize("ok_g2", [True, False])
def test_khop_voi_phan_tich(tmp_path, muc_g, ok_g2):
    """Cùng bộ đo ⇒ chốt ký và báo cáo buoc_dang_mo kết luận GIỐNG NHAU về cổng nào đã khoá (một nguồn sự thật)."""
    d = _thu_muc(tmp_path)
    cham, g2 = _cham(muc_g), _g2(ok_g2)
    kq = BDM.phan_tich("DT", d, cham=cham, khoa_g2=g2,
                       trach_nhiem=lambda s, g, o: {"ket_luan": CS.KHONG_DO_DUOC})
    for i, gate in enumerate(BDM.CONG):
        mong = [r["gate"] for r in kq["cong"][:i] if r["da_khoa"] is not True]
        assert _cac_cong(BDM.khau_truoc_chua_khoa("DT", gate, d, cham=cham, khoa_g2=g2)) == mong


# ───────────────────────────────────────────────────────────────────────────── approve_gate
def _args(gate="G4", decision="APPROVED"):
    return argparse.Namespace(gate=gate, decision=decision, study="DT")


def test_approve_gate_tu_choi_khi_khau_truoc_mo(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(AG.BDM, "khau_truoc_chua_khoa", lambda s, g, o: [
        {"gate": "G2", "muc": "READY", "da_khoa": False, "ly_do": "g2_da_duyet: chưa ký"}])
    assert AG._chot_thu_tu_khau(_args(), tmp_path) == 1
    out = capsys.readouterr().out
    assert "TỪ CHỐI ký G4" in out and "G2" in out and "Không ghi ledger" in out


def test_approve_gate_cho_ky_khi_khau_truoc_da_khoa(tmp_path, monkeypatch):
    monkeypatch.setattr(AG.BDM, "khau_truoc_chua_khoa", lambda s, g, o: [])
    assert AG._chot_thu_tu_khau(_args(), tmp_path) == 0


def test_approve_gate_khong_do_duoc_thi_tu_choi(tmp_path, monkeypatch, capsys):
    def hong(s, g, o):
        raise RuntimeError("không đọc được")

    monkeypatch.setattr(AG.BDM, "khau_truoc_chua_khoa", hong)
    assert AG._chot_thu_tu_khau(_args(), tmp_path) == 1
    assert "không đo được các khâu trước" in capsys.readouterr().out


@pytest.mark.parametrize("gate,decision", [("G4", "REJECTED"), ("GATE_A", "APPROVED"), ("GATE_B", "APPROVED")])
def test_approve_gate_khong_chan_rejected_va_cong_lam_sang(tmp_path, monkeypatch, gate, decision):
    def khong_duoc_goi(*a, **k):
        raise AssertionError("không được đo khâu trước cho REJECTED/GATE_A/GATE_B")

    monkeypatch.setattr(AG.BDM, "khau_truoc_chua_khoa", khong_duoc_goi)
    assert AG._chot_thu_tu_khau(_args(gate, decision), tmp_path) == 0


def test_approve_gate_conditional_van_bi_chan(tmp_path, monkeypatch):
    """CONDITIONAL vẫn là một quyết định mở cổng có điều kiện ⇒ chịu chốt thứ tự như APPROVED."""
    monkeypatch.setattr(AG.BDM, "khau_truoc_chua_khoa", lambda s, g, o: [
        {"gate": "G3", "muc": "DRAFT", "da_khoa": False, "ly_do": "chấm sống DRAFT"}])
    assert AG._chot_thu_tu_khau(_args("G4", "CONDITIONAL"), tmp_path) == 1


def test_ky_goi_chot_truoc_khi_ghi_artifact_va_so_cai(tmp_path, monkeypatch):
    """_ky phải gọi chốt thứ tự TRƯỚC mọi bước ghi (attestation G2, sổ cái): bị chặn ⇒ artifact giữ nguyên byte và
    không có sổ cái. Gốc repo của approve_gate được trỏ sang thư mục tạm (đổi `__file__` của mô-đun) để không chạm
    `exports/` thật."""
    study = "DT"
    monkeypatch.setattr(AG, "__file__", str(tmp_path / "tools" / "approve_gate.py"))
    d = tmp_path / "exports" / study
    d.mkdir(parents=True)
    art = d / "G2_ethics_package.md"
    art.write_bytes(b"# G2\n")
    goi = []

    def chan(s, g, o):
        goi.append((s, g, Path(o)))
        return [{"gate": "G1", "muc": "DRAFT", "da_khoa": False, "ly_do": "chấm sống DRAFT"}]

    monkeypatch.setattr(AG.BDM, "khau_truoc_chua_khoa", chan)
    monkeypatch.setattr(AG.GC, "reviewer_role_satisfies_gate", lambda gate, role: True)
    args = argparse.Namespace(gate="G2", decision="APPROVED", study=study, artifact=str(art), reviewer_role="IRB")
    assert AG._ky_co_hoan_nguyen(args) == 1
    assert goi == [(study, "G2", d)]
    assert art.read_bytes() == b"# G2\n"
    assert not (d / "approval_ledger.json").exists()


# ───────────────────────────────────────────────────────────────────────────── wiring canary
def test_wiring_canary_bat_duoc_chot_thu_tu_va_bat_day_dut(monkeypatch, capsys):
    """Canary dây nối (tools/thu_dau_cuoi_cong_nghien_cuu.py) kiểm CHÍNH chốt thứ tự: còn nguyên ⇒ bắt được và hàm đo
    THẬT SỰ được gọi; cắt dây (approve_gate không gọi chốt) ⇒ canary phải báo ĐỨT, không được «bắt được» vì lý do
    khác."""
    import thu_dau_cuoi_cong_nghien_cuu as CANARY  # noqa: PLC0415

    def muc_thu_tu(kq):
        return next(r for r in kq["wiring_results"] if r["code"] == "WIRING-ORDER-LOCK-NOT-ENFORCED")

    con = muc_thu_tu(CANARY.run_wiring_canary())
    assert con["caught"] is True and con["patch_called"] is True and con["ledger_has_record"] is False
    monkeypatch.setattr(AG, "_chot_thu_tu_khau", lambda args, study_dir: 0)
    dut = muc_thu_tu(CANARY.run_wiring_canary())
    capsys.readouterr()
    assert dut["patch_called"] is False and dut["caught"] is False
