"""Kịch bản CHUỖI THỜI GIAN NGẮT QUÃNG: nhóm phép thử gọi bộ tính cỡ mẫu G3 (tách từ test_its_gia_lap_20261204.py).

Bộ tính G3 của chuỗi thời gian mô phỏng lực (`hoi_quy_phan_doan.luc_mo_phong`), một lượt mất vài giây. Để chung một tệp
thì 78 đột biến của kịch bản đều trả giá đó, dù chỉ vài đột biến chạm vùng này, và mảnh đột biến nặng nhất của CI vượt
trần thời gian. Nội dung phép thử giữ nguyên từng chữ; chỉ đổi chỗ ở.
"""

from __future__ import annotations

import inspect
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import g3_quality_gate as G3Q  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402

KB = BTK.kich_ban_kho()["thuan_tap_its"]
CT = KB["bien_the"]["chuoi_thoi_gian"]
N = 2 * CT["so_diem_truoc"]


def _meta_its() -> dict:
    return {"gate_params": {"G1": {BTTK.KHOA_G1: KB["pi"]["G1"]["bien_the_thiet_ke"]}}}


# ── độ khớp của kịch bản
def test_kich_ban_khop_giua_g1_g3_va_bo_sinh():
    g1 = KB["pi"]["G1"]["bien_the_thiet_ke"]
    g3 = KB["pi"]["G3"]
    ts = g1["co_mau"]["tham_so"]
    assert g1["ma"] == "interrupted_time_series" and KB["thiet_ke"] == "cohort"
    assert g1["so_diem_truoc"] == g1["so_diem_sau"] == CT["so_diem_truoc"] == BTK.CHUOI_THOI_GIAN["so_diem_truoc"]
    assert ts["sd"] == g3["sd"] == CT["sd"] and ts["rho"] == CT["rho"]
    assert ts["hieu_ung"] == g3["effect_size"] == CT["muc"]
    assert g3["confirmed_n"] == N  # điểm thời gian, không bù bỏ cuộc
    assert "48 điểm thời gian" in g1["co_mau"]["ket_qua"]
    # bộ tính G3 trả số điểm TỐI THIỂU đạt lực 80% (24 trước giữ nguyên, số điểm sau nhỏ nhất); kịch bản khai 24 + 24
    kq = G3.ap_co_mau_bien_the(_meta_its(), "cohort", g3["alpha"], g3["power"], 0.0, 100)["ket_qua"]
    assert kq["don_vi"] == "diem_thoi_gian" and kq["n_truoc"] == CT["so_diem_truoc"]
    assert kq["n"] <= g3["confirmed_n"]


# ── G3: đơn vị của N là ĐIỂM THỜI GIAN — không bù bỏ cuộc, không «người», một chuỗi
# Lượt dựng nền trực tuyến 04/12/2026 lộ ra: A4 in «Tỷ lệ bỏ cuộc dự kiến | 20% | [CẦN BÁC SĨ XÁC NHẬN]», «cỡ mẫu cuối =
# 40 người», đòi «Bác sĩ xác nhận tỷ lệ dropout»; cổng REVIEW G3-AUTO-08 «thiếu nguồn: tỷ lệ bỏ cuộc dự kiến» và
# G3-AUTO-09 «n_per_group×2=80 ≠ n_total=40»; đề cương nộp hội đồng ghi «Số người phân tích được … 40 người».
@pytest.fixture(scope="module")
def bt_its() -> dict:
    g3 = KB["pi"]["G3"]
    return G3.ap_co_mau_bien_the(_meta_its(), "cohort", g3["alpha"], g3["power"], 0.2, 100)


def _a4(bt_its: dict, bien_the) -> str:
    return G3.generate_artifact(
        "ZZCANARY-ITS-KIEM", "chuỗi thời gian", "cohort", "Thuần tập — chuỗi thời gian ngắt quãng", 0.05, 0.8, 10.0,
        "MD", bt_its["n_per_group"], bt_its["n_total"], bt_its["n_adjusted"], 0.2, bt_its["formula"],
        [(0.8, [60, 40, 30])], [0.8, 1.0, 1.2], 0.3, "2026-12-04", 4.0, confirmed_n=N, bien_the=bien_the)


def test_a4_its_dem_diem_thoi_gian_khong_bu_bo_cuoc(bt_its):
    n = bt_its["n_total"]
    assert bt_its["n_adjusted"] == n and bt_its["ket_qua"]["don_vi"] == "diem_thoi_gian"
    a = _a4(bt_its, bt_its["ket_qua"])
    assert "| Tỷ lệ bỏ cuộc dự kiến | không áp dụng |" in a and "bỏ cuộc dự kiến | 20%" not in a
    assert f"**{n} điểm thời gian**" in a and f"**{N}** điểm thời gian" in a
    assert f"cần tối thiểu {n} điểm thời gian" in a and f"chốt = {N} điểm thời gian" in a
    assert "người mỗi nhóm" not in a and "cỡ mẫu cuối" not in a and "người tham gia" not in a
    assert "TRƯỚC khi bù 20% dropout" not in a and "tổng số điểm thời gian (không bù bỏ cuộc" in a
    assert "Bác sĩ xác nhận tỷ lệ dropout" not in a and "tự tương quan ρ" in a
    assert "Độ lệch chuẩn sai số đổi mới của chuỗi (σ)" in a
    # phần kết quả là bảng RIÊNG của chuỗi thời gian (điểm trước, điểm sau), không phải bảng chia nhóm dùng chung
    kq = bt_its["ket_qua"]
    assert f"| Số điểm trước can thiệp | **{kq['n_truoc']}** |" in a
    assert f"| Số điểm sau can thiệp | **{kq['n_sau']}** |" in a
    assert "đơn vị là điểm của chuỗi tổng hợp, không phải người" in a and "chưa cộng dự phòng" not in a
    # đối chứng: thiết kế không có biến thể điểm thời gian vẫn in bỏ cuộc như cũ
    # (hai nhóm thật: bản cũ đưa vào «mỗi nhóm 40, tổng 40», hai con số tự mâu thuẫn)
    b = _a4({**bt_its, "n_per_group": n // 2}, None)
    assert "bỏ cuộc dự kiến | 20%" in b and "Bác sĩ xác nhận tỷ lệ dropout" in b and "người mỗi nhóm" in b


def test_checkpoint_g3_its_khong_mang_ty_le_bo_cuoc():
    """Checkpoint là nguồn G4 §12 và đề cương đọc «dự trù x% mất theo dõi» — khớp DÒNG THI HÀNH của main."""
    dong = [d.strip() for d in inspect.getsource(G3.main).splitlines()]
    assert '"dropout": None if diem_tg else dropout, "formula_used": formula_used, "p_event": p_event,' in dong
    assert 'and bien_the_g3["ket_qua"].get("don_vi") == "diem_thoi_gian")' in dong


def _cp_its(bt_its: dict, **them) -> dict:
    cp = {"design_code": "cohort", "effect_val": 10.0, "effect_type": "MD", "sd": 4.0, "alpha": 0.05, "power": 0.8,
          "dropout": 0.2, "n_total": bt_its["n_total"], "n_per_group": bt_its["n_per_group"],
          "n_adjusted": bt_its["n_adjusted"], "bien_the_co_mau": bt_its["ket_qua"]}
    cp.update(them)
    return cp


def _cham_g3(tmp_path: Path, cp: dict, meta: dict) -> dict:
    kq = G3Q.evaluate_g3_quality(study="ZZCANARY-ITS-KIEM", checkpoint=cp, artifact_path=tmp_path / "A4.md",
                                 g0_checkpoint={}, g1_checkpoint={}, meta=meta)
    return {c["id"]: c for c in kq["automatic_criteria"]}


def test_cong_g3_its_khong_doi_nguon_bo_cuoc_va_dung_so_nhom_bo_tinh(tmp_path, bt_its):
    meta = _meta_its()
    meta["gate_params"]["G3"] = {"alpha": 0.05, "power": 0.8}
    # dropout số (PI ghim / checkpoint cũ) — cổng vẫn không đòi nguồn vì N là điểm thời gian, không bù bỏ cuộc
    tc = _cham_g3(tmp_path, _cp_its(bt_its), meta)
    assert "khớp tính lại sống" in tc["G3-AUTO-04"]["evidence"]
    assert "bỏ cuộc" not in tc["G3-AUTO-08"]["evidence"]
    assert "n_per_group×" not in tc["G3-AUTO-09"]["evidence"]
    # đối chứng: cùng số nhưng không có biến thể ⇒ cổng vẫn đòi nguồn bỏ cuộc và bắt N mỗi nhóm × 2 ≠ N tổng
    cp0 = {k: v for k, v in _cp_its(bt_its).items() if k != "bien_the_co_mau"}
    tc0 = _cham_g3(tmp_path, cp0, {"gate_params": {"G3": {"alpha": 0.05, "power": 0.8}}})
    assert "tỷ lệ bỏ cuộc dự kiến" in tc0["G3-AUTO-08"]["evidence"]
    assert f"n_per_group×2={2 * bt_its['n_per_group']}" in tc0["G3-AUTO-09"]["evidence"]


def test_doan_co_mau_de_cuong_its_dem_diem_thoi_gian(bt_its):
    n = bt_its["n_total"]
    cp = {"effect_type": "MD", "n_adjusted": n, "dropout": 0.2, "confirmed_n": N, "bien_the_co_mau": bt_its["ket_qua"]}
    ns = SimpleNamespace(meta=_meta_its(), thiet_ke="cohort", g1={}, g3={}, g3cp=cp, td=SDC.TrichDan({}, []),
                         s=lambda *a: "")
    van = " ".join(SDC.doan_co_mau(ns))
    assert f"Chuỗi cần tối thiểu {n} điểm thời gian" in van and "không bù mất theo dõi" in van
    assert f"chốt chuỗi {N} điểm thời gian" in van
    assert "Số người phân tích được" not in van and "mất theo dõi hoặc phiếu" not in van
    assert f"chốt cỡ mẫu {N} người" not in van


def test_khai_du_nguon_chua_xac_nhan_khong_bi_guardrail_chan(tmp_path, monkeypatch, bt_its):
    """24/12/2026: chuỗi thời gian không có tỷ lệ bỏ cuộc để xin ⇒ A4 đã khai đủ nguồn chỉ còn hai ô người chốt.
    Guardrail đòi ba ô nên đề tài khai đủ lại bị dừng ở G3 (mã 3), còn đề tài khai thiếu thì qua."""
    from tests.test_chia_nhom_co_mau_20261224 import _chay_g3

    # mô phỏng lực đã chạy ở đồ gá; bảng độ nhạy mô phỏng thêm cả lưới (hai phút) mà phép thử này không kiểm
    monkeypatch.setattr(G3, "ap_co_mau_bien_the", lambda *a, **k: bt_its)
    monkeypatch.setattr(G3, "bang_do_nhay_bien_the", lambda *a, **k: ([(0.8, [60, 40, 30])], [0.8, 1.0, 1.2]))
    g3 = {k: v for k, v in KB["pi"]["G3"].items() if not k.endswith("_confirmed") and k != "reviewed_at"}
    van, cp = _chay_g3(tmp_path, monkeypatch, "cohort", g3, "--effect-size", str(g3["effect_size"]), "--effect-type",
                       "MD", "--sd", str(g3["sd"]), g1={BTTK.KHOA_G1: KB["pi"]["G1"]["bien_the_thiet_ke"]})
    assert van.count("[CẦN") == 2 and cp["dropout"] is None
    assert "PASS" in cp["guardrail"] and "FAIL" not in cp["guardrail"]  # đúng chỗ từng chặn oan
