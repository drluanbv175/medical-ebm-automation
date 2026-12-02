# -*- coding: utf-8 -*-
"""CHỐT BA TRỤC trước khi khoá bước hiện tại (01/12/2026).

Lời bác sĩ (01/12/2026, nguyên văn): «Không cho phép bất kỳ nghiên cứu nào chuyển sang bước tiếp theo cho đến khi bước
hiện tại đáp ứng đầy đủ các tiêu chuẩn khoa học, đạo đức và chất lượng đã được định nghĩa trước, đồng thời mọi quyết
định phải có khả năng giải thích và truy vết.»

Trước bản vá, đường ký (`approve_gate._ky`) chỉ kiểm thứ tự khâu + bộ chấm của chính cổng; nguyên tắc riêng của cổng,
sổ khoá, CAPA mở, vết kiểm toán hỏng chỉ được `trinh-ky` BÁO — người ký vẫn ký được. Nay:
  • `nguyen_tac_cong.truc_cua_ly_do` xếp MỖI lý do chặn vào ĐÚNG MỘT trục (khoa học · đạo đức & nguyên tắc · chất
    lượng); lý do lạ rơi về khoa học, không bao giờ bị bỏ rơi;
  • `nguyen_tac_cong.kiem_ba_truc(..., ghi_vet=True)` ghi MỘT sự kiện GHI_CHU vào vết kiểm toán băm chuỗi cho mỗi lần
    kiểm (cho ký hay từ chối, kèm lý do theo trục);
  • `approve_gate._chot_ba_truc` từ chối ký khi chưa đủ ba trục, khi không đo được hoặc không ghi được vết
    (fail-closed); REJECTED và GATE_A/GATE_B không qua chốt; bác sĩ cho qua đúng bộ lý do ⇒ ký được, in rõ.
Bộ đo được TIÊM (`tk=`) hoặc thay trong mô-đun — không chạm đề tài thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import approve_gate as AG  # noqa: E402
import nguyen_tac_cong as NTC  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

ST = "de-tai-thu-ba-truc"


def _tk(trang_thai, ly_do=(), qd=None, trung_thuc=()):
    return {"trang_thai": trang_thai, "ly_do_chan": list(ly_do), "trung_thuc": list(trung_thuc),
            "quyet_dinh_bac_si": qd}


def _thu_muc(tmp_path: Path) -> Path:
    d = tmp_path / "exports" / ST
    d.mkdir(parents=True)
    return d


# ───────────────────────────────────────────────────────────────────────────── phân trục lý do
@pytest.mark.parametrize("ly_do,truc", [
    ("nguyên tắc NTC-G4-2 «Khoá SAP trước dữ liệu» đang đỏ", "nguyen_tac"),
    ("Nguyên tắc NTC-G2-1 chưa đo được", "nguyen_tac"),
    ("sổ khoá: G3 đổi nội dung ngoài CAPA", "chat_luong"),
    ("CAPA CAPA-0003 đang mở phạm vi G4", "chat_luong"),
    ("vết kiểm toán hỏng: mắt xích gãy", "chat_luong"),
    ("hội đồng cổng còn việc treo (HỎNG)", "chat_luong"),
    ("hệ còn việc: G4-AUTO-13 hợp đồng SAP lệch", "khoa_hoc"),
    ("cổng tiền đề chưa đạt: G2", "khoa_hoc"),
    ("một lý do lạ chưa từng gặp", "khoa_hoc"),
    ("", "khoa_hoc"),
])
def test_truc_cua_ly_do(ly_do, truc):
    assert NTC.truc_cua_ly_do(ly_do) == truc


def test_moi_ly_do_vao_dung_mot_truc_khong_mat_ly_do():
    ly = ["nguyên tắc NTC-G4-1 đỏ", "sổ khoá: lệch", "hệ còn việc: x", "CAPA CAPA-1 mở", "lạ"]
    kq = NTC.kiem_ba_truc(ST, "G4", Path("."), tk=_tk("CHUA_DAT", ly))
    gom = [x for t in NTC.TRUC for x in kq["theo_truc"][t]]
    assert sorted(gom) == sorted(ly)
    assert kq["theo_truc"]["nguyen_tac"] == ["nguyên tắc NTC-G4-1 đỏ"]
    assert sorted(kq["theo_truc"]["chat_luong"]) == ["CAPA CAPA-1 mở", "sổ khoá: lệch"]
    assert kq["cho_ky"] is False


# ───────────────────────────────────────────────────────────────────────────── trạng thái cho ký
@pytest.mark.parametrize("tt,cho", [("DUOC_TRINH", True), ("DA_XAC_NHAN", True), ("BAC_SI_CHO_QUA", True),
                                    ("CHUA_DAT", False), ("KHONG_DO_DUOC", False), ("HE_CON_VIEC", False),
                                    (None, False)])
def test_trang_thai_cho_ky(tt, cho):
    assert NTC.kiem_ba_truc(ST, "G4", Path("."), tk=_tk(tt))["cho_ky"] is cho


def test_bam_ly_do_khong_phu_thuoc_thu_tu_va_doi_khi_ly_do_doi():
    a = NTC.kiem_ba_truc(ST, "G4", Path("."), tk=_tk("CHUA_DAT", ["x", "y"]))["bam_ly_do"]
    b = NTC.kiem_ba_truc(ST, "G4", Path("."), tk=_tk("CHUA_DAT", ["y", "x"]))["bam_ly_do"]
    c = NTC.kiem_ba_truc(ST, "G4", Path("."), tk=_tk("CHUA_DAT", ["x", "z"]))["bam_ly_do"]
    assert a == b != c


def test_khong_ghi_vet_khi_khong_yeu_cau(tmp_path):
    d = _thu_muc(tmp_path)
    kq = NTC.kiem_ba_truc(ST, "G4", d, tk=_tk("DUOC_TRINH"))
    assert kq["vet"] is None
    assert not (d / "qms").exists()


# ───────────────────────────────────────────────────────────────────────────── truy vết
def test_ghi_vet_tu_choi_tao_mot_su_kien_hop_le(tmp_path):
    d = _thu_muc(tmp_path)
    kq = NTC.kiem_ba_truc(ST, "G4", d, ghi_vet=True,
                          tk=_tk("CHUA_DAT", ["nguyên tắc NTC-G4-1 đỏ", "sổ khoá: lệch", "hệ còn việc: x"]))
    qd = d / "qms"
    ok, loi, n = V.kiem_chuoi(qd)
    assert ok and not loi and n == 1
    sk = V.doc(qd)[0]
    assert sk["loai"] == "GHI_CHU" and sk["doi_tuong"] == "G4" and sk["tac_nhan"] == NTC.TAC_NHAN_CHOT
    assert "TỪ CHỐI" in sk["ly_do"]
    ct = sk["chi_tiet"]
    assert ct["kiem"] == "ba_truc" and ct["quyet_dinh"] == "tu_choi" and ct["bam_ly_do"] == kq["bam_ly_do"]
    assert ct["theo_truc"]["nguyen_tac"] == ["nguyên tắc NTC-G4-1 đỏ"]
    assert ct["theo_truc"]["chat_luong"] == ["sổ khoá: lệch"] and ct["theo_truc"]["khoa_hoc"] == ["hệ còn việc: x"]
    assert kq["vet"]["stt"] == 1 and kq["vet"]["bam"] == sk["bam"]


def test_ghi_vet_cho_ky_noi_tiep_chuoi(tmp_path):
    d = _thu_muc(tmp_path)
    NTC.kiem_ba_truc(ST, "G4", d, ghi_vet=True, tk=_tk("CHUA_DAT", ["hệ còn việc: x"]))
    kq = NTC.kiem_ba_truc(ST, "G4", d, ghi_vet=True, tk=_tk("DUOC_TRINH"))
    ok, _loi, n = V.kiem_chuoi(d / "qms")
    assert ok and n == 2 and kq["vet"]["stt"] == 2
    sk = V.doc(d / "qms")[1]
    assert sk["chi_tiet"]["quyet_dinh"] == "cho_ky" and "CHO KÝ" in sk["ly_do"]


def test_ghi_vet_tren_so_hong_thi_nem_loi(tmp_path):
    d = _thu_muc(tmp_path)
    NTC.kiem_ba_truc(ST, "G4", d, ghi_vet=True, tk=_tk("DUOC_TRINH"))
    p = V.tep_so(d / "qms")
    p.write_text(p.read_text(encoding="utf-8").replace("CHO KÝ", "CHO KY"), encoding="utf-8", newline="\n")
    with pytest.raises(ValueError):
        NTC.kiem_ba_truc(ST, "G4", d, ghi_vet=True, tk=_tk("DUOC_TRINH"))


# ───────────────────────────────────────────────────────────────────────────── approve_gate._chot_ba_truc
def _args(gate="G4", decision="APPROVED"):
    return argparse.Namespace(gate=gate, decision=decision, study=ST)


def _gia(kq, goi=None):
    def ham(study, gate, out_dir, **k):
        if goi is not None:
            goi.append((study, gate, Path(out_dir), k))
        if isinstance(kq, Exception):
            raise kq
        return kq
    return ham


def _kq(tt, theo=None, qd=None):
    theo = theo or {}
    return {"gate": "G4", "trang_thai": tt, "cho_ky": tt in NTC.TRANG_THAI_CHO_KY,
            "theo_truc": {t: list(theo.get(t, [])) for t in NTC.TRUC}, "bam_ly_do": "b" * 64,
            "trung_thuc": ["ⓘ trung thực"], "quyet_dinh_bac_si": qd, "vet": {"stt": 7, "bam": "c" * 64}}


def test_approve_gate_tu_choi_khi_chua_du_ba_truc(tmp_path, monkeypatch, capsys):
    goi = []
    monkeypatch.setattr(NTC, "kiem_ba_truc", _gia(_kq("CHUA_DAT", {"nguyen_tac": ["nguyên tắc NTC-G4-1 đỏ"],
                                                                     "chat_luong": ["sổ khoá: lệch"]}), goi))
    assert AG._chot_ba_truc(_args(), tmp_path) == 1
    out = capsys.readouterr().out
    assert "TỪ CHỐI ký G4" in out and "NTC-G4-1" in out and "sổ khoá: lệch" in out and "Không ghi ledger" in out
    assert "#7" in out
    assert goi == [(ST, "G4", tmp_path, {"ghi_vet": True})]


def test_approve_gate_cho_ky_khi_du_ba_truc(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(NTC, "kiem_ba_truc", _gia(_kq("DUOC_TRINH")))
    assert AG._chot_ba_truc(_args(), tmp_path) == 0
    out = capsys.readouterr().out
    assert "Ba trục G4 đạt" in out and "trung thực" in out


def test_approve_gate_bac_si_cho_qua_in_ro(tmp_path, monkeypatch, capsys):
    qd = {"luc": "2026-12-01T09:00:00+07:00", "loi_bac_si": "cho qua G4"}
    monkeypatch.setattr(NTC, "kiem_ba_truc", _gia(_kq("BAC_SI_CHO_QUA", {"khoa_hoc": ["x"]}, qd)))
    assert AG._chot_ba_truc(_args(), tmp_path) == 0
    out = capsys.readouterr().out
    assert "bác sĩ đã cho qua" in out and "cho qua G4" in out


def test_approve_gate_khong_do_duoc_thi_tu_choi(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(NTC, "kiem_ba_truc", _gia(ValueError("sổ vết kiểm toán đang HỎNG")))
    assert AG._chot_ba_truc(_args(), tmp_path) == 1
    assert "không ghi được vết kiểm toán" in capsys.readouterr().out


@pytest.mark.parametrize("gate,decision", [("G4", "REJECTED"), ("GATE_A", "APPROVED"), ("GATE_B", "APPROVED")])
def test_approve_gate_khong_qua_chot_voi_rejected_va_cong_lam_sang(tmp_path, monkeypatch, gate, decision):
    monkeypatch.setattr(NTC, "kiem_ba_truc", _gia(AssertionError("không được kiểm ba trục")))
    assert AG._chot_ba_truc(_args(gate, decision), tmp_path) == 0


def test_approve_gate_conditional_van_qua_chot(tmp_path, monkeypatch):
    monkeypatch.setattr(NTC, "kiem_ba_truc", _gia(_kq("CHUA_DAT", {"khoa_hoc": ["hệ còn việc: x"]})))
    assert AG._chot_ba_truc(_args("G4", "CONDITIONAL"), tmp_path) == 1


def test_ky_bi_chot_ba_truc_chan_thi_khong_ghi_so_cai(tmp_path, monkeypatch, capsys):
    """Đầu-cuối: khâu trước đã khoá (tiền đề) nhưng bước hiện tại chưa đủ ba trục ⇒ _ky DỪNG NGAY ở chốt (mã 1, không
    bước nào sau chốt chạy), artifact giữ nguyên byte, KHÔNG có sổ cái. Gốc repo của approve_gate trỏ sang thư mục
    tạm."""
    monkeypatch.setattr(AG, "__file__", str(tmp_path / "tools" / "approve_gate.py"))
    d = _thu_muc(tmp_path)
    art = d / "G4_SAP.md"
    art.write_bytes(b"# SAP\n")
    goi = []
    monkeypatch.setattr(AG.BDM, "khau_truoc_chua_khoa", lambda s, g, o: [])
    monkeypatch.setattr(AG.GC, "reviewer_role_satisfies_gate", lambda gate, role: True)
    monkeypatch.setattr(NTC, "kiem_ba_truc", _gia(_kq("CHUA_DAT", {"nguyen_tac": ["nguyên tắc NTC-G4-1 đỏ"]}), goi))
    args = argparse.Namespace(gate="G4", decision="APPROVED", study=ST, artifact=str(art),
                              reviewer_role="STATISTICIAN")
    assert AG._ky_co_hoan_nguyen(args) == 1
    loi = [x for x in capsys.readouterr().out.splitlines() if x.startswith("✗")]
    assert len(loi) == 1 and loi[0].startswith("✗ TỪ CHỐI ký G4 — bước hiện tại CHƯA đủ ba trục"), loi
    assert [g[:2] for g in goi] == [(ST, "G4")]
    assert art.read_bytes() == b"# SAP\n"
    assert not (d / "approval_ledger.json").exists()


def test_ky_goi_chot_ba_truc_sau_chot_thu_tu():
    """Thứ tự trong _ky: thứ tự khâu → ba trục → mới tới các bước ghi (đọc mã nguồn — chốt dây nối)."""
    import inspect  # noqa: PLC0415

    nguon = inspect.getsource(AG._ky)
    i_thu_tu, i_ba_truc = nguon.index("_chot_thu_tu_khau(args"), nguon.index("_chot_ba_truc(args")
    assert i_thu_tu < i_ba_truc
    for ghi in ("append_approval", "write_text(", "_ghi_"):
        if ghi in nguon:
            assert nguon.index(ghi) > i_ba_truc, ghi
