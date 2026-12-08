# -*- coding: utf-8 -*-
"""Khoá hệ cổng G6 — mỗi DÒNG QUYẾT ĐỊNH của `tools/g6_quality_gate.py` có một phép thử nhắm đúng nó (08/12/2026).

Vì sao có: bác sĩ giao nguyên văn 08/12/2026 «Hãy hoàn thiện cổng G6 sau đó khóa lại cho tôi … dựa trên cơ sở cổng G6 đã
được xây dựng nhưng chưa thể khoá được và đã hoàn thiện rất nhiều vòng» — cùng khuôn «khoá hệ G0» (M1, PR #560): trước
khi khoá, sổ đột biến định kỳ (`config/dot_bien_dinh_ky.json`) phải phủ mọi dòng quyết định của bộ chấm, để mọi sửa đổi
về sau đều bị đo. Đo 08/12: sổ chỉ có 27 mục cho `g6_quality_gate.py` (≈ 120 dòng quyết định), phần lớn là bảng họ mô
hình; bộ test G6 hiện có dựng đề tài bằng chuỗi THẬT G0→G5 nên chạy > 10 phút — không dùng được làm test của đột biến.

Cách làm: dựng một đề tài G6 TỐI GIẢN trong `tmp_path` (bìa A7, SAP, checkpoint, hai script R, xác nhận thống kê viên
gắn dấu vân tay thật), thay bộ đọc hợp đồng SAP (`hop_dong_sap.doc`) và hai phép tra sổ cái (`_g4_da_khoa`,
`_g5_da_khoa`) bằng bản giả có kiểm soát, thay các bộ chấm con AUTO-12…17 bằng bản «đạt» khi test không nhắm chúng.
Nền: mọi tiêu chí ĐẠT ⇒ `PASS_G6_SCRIPTS_CONFIRMED`. Mỗi test đổi ĐÚNG một điều và đòi đúng (mã, pass, blocking) +
trạng thái cổng. Các bộ chấm con được thử riêng với phụ thuộc giả (chay_sap_g6, tai_chay_g6, gia_dinh_mo_hinh,
dien_giai_ket_qua) — logic bên trong các mô-đun đó có test và đột biến riêng.

Ngoại tuyến, không gọi mạng, không ghi `exports/` thật, dữ liệu giả, không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import g6_quality_gate as G6Q  # noqa: E402

STUDY = "G6KH-rct"
PASS = "PASS_G6_SCRIPTS_CONFIRMED"
READY = "READY_FOR_STATISTICIAN_REVIEW"
DRAFT = "DRAFT_NEEDS_HUMAN_PARAMETERS"
BLOCKED = "BLOCKED"

SETUP_R = (
    "SEED <- 2026\n"
    "set.seed(2026)\n"
    "alpha <- 0.05\n"
    "kq <- system2('python3', c('tools/kiem_khoa_phan_tich.py'))\n"
    "if (kq != 0) stop('du lieu chua khoa')\n"
    "sessionInfo()\n"
)
PHAN_TICH_R = (
    "source('00_setup.R')\n"
    "du_lieu <- readRDS(LOCKED_DATA)\n"
    "mo_hinh <- glm(ket_cuc ~ nhom, family = binomial, data = du_lieu)\n"
    "sessionInfo()\n"
)


def _noi_dung() -> dict:
    """Nội dung hợp đồng SAP máy đọc của đề tài nền (logistic, seed 2026, α 0,05, kết cục `ket_cuc`)."""
    return {
        "seed_sap": {"gia_tri": "2026"},
        "alpha_sap": {"chu_so": "05"},
        "ket_cuc_sap": {"ten_trong_muc_2": ["ket_cuc"], "bien_chinh": "ket_cuc"},
        "phan_tich_chinh": {"ho_mo_hinh": ["logistic"]},
        "muc": {"7": {"tieu_de": "Phân tích nhóm con", "dong": ["- tuoi (>= 65 so với < 65)"]}},
        "khai_bao": {},
        "ngoai_pham_vi": [],
        "khoang_tin_cay": {},
        "bien_co_hiem": {},
    }


class DeTai:
    """Đề tài G6 tối giản + các núm chỉnh cho từng phép thử."""

    def __init__(self, tmp_path: Path, monkeypatch):
        self.goc = tmp_path / "goc"
        self.out = self.goc / "exports" / STUDY
        (self.out / "scripts").mkdir(parents=True)
        self.mp = monkeypatch
        self.nd = _noi_dung()
        self.loi_hd: list[str] = []
        self.g4 = (True, "giả — đã khoá")
        self.g5 = (True, {"status": "LOCKED_FOR_ANALYSIS", "locked_at": "2026-01-01T00:00:00"})
        self.ghi("G6_A7_ANALYSIS_SCRIPTS_" + STUDY + ".md", "# A7\n\n**Phân tích chính:** hồi quy logistic\n")
        self.ghi("G4_A5_SAP_FINAL_" + STUDY + ".md", "# SAP giả (hợp đồng máy đọc được thay trong test)\n")
        self.ghi("G6_checkpoint.json", json.dumps({"run_date": "2026-12-01",
                                                    "variables_detected": {"outcome": "ket_cuc"}}))
        self.ghi("G1_checkpoint.json", json.dumps({"design_code": "rct"}))
        self.ghi("scripts/00_setup.R", SETUP_R)
        self.ghi("scripts/03_analysis.R", PHAN_TICH_R)
        self.xac_nhan: dict | None = {}  # {} = tự dựng xác nhận hợp lệ; None = không có study_meta; dict = ghi đè
        monkeypatch.setattr(G6Q.HD, "doc", lambda *_a, **_k: (None if self.loi_hd else {"noi_dung": self.nd},
                                                               list(self.loi_hd)))
        monkeypatch.setattr(G6Q, "_g4_da_khoa", lambda *_a, **_k: self.g4)
        monkeypatch.setattr(G6Q, "_g5_da_khoa", lambda *_a, **_k: self.g5)
        monkeypatch.setattr(G6Q, "_cham_dien_giai", self._con("G6-AUTO-12", 2, 3))
        monkeypatch.setattr(G6Q, "_cham_chay_tron_sap", self._con("G6-AUTO-13", 1, 2))
        monkeypatch.setattr(G6Q, "_cham_nguon_goc_du_lieu", self._con("G6-AUTO-14", 1, 2))
        monkeypatch.setattr(G6Q, "_cham_da_so_sanh", self._con("G6-AUTO-16", 1, 2))
        monkeypatch.setattr(G6Q, "_cham_gia_dinh", self._con("G6-AUTO-15", 1, 2))
        monkeypatch.setattr(G6Q, "_cham_tai_chay", self._con("G6-AUTO-17", 1, 2))

    @staticmethod
    def _con(ma: str, i_add: int, i_tt: int):
        """Bộ chấm con giả: ghi ĐẠT và giữ nguyên trạng thái cổng (test cấp evaluate_study không nhắm nó)."""
        def f(*a, **_k):
            a[i_add](ma, True, "giả — đạt")
            return a[i_tt]
        return f

    def ghi(self, rel: str, noi_dung: str) -> Path:
        p = self.out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(noi_dung, encoding="utf-8", newline="\n")
        return p

    def cham(self, write: bool = False) -> dict:
        meta = self.out / "study_meta.json"
        if self.xac_nhan is None:
            if meta.exists():
                meta.unlink()
        else:
            g6 = {"scripts_match_sap_confirmed": True, "reviewed_by_role": "STATISTICIAN",
                  "reviewed_at": "2026-12-02T10:00:00", "dau_van_tay_chot": G6Q.dau_van_tay_script(self.out, STUDY)}
            g6.update(self.xac_nhan)
            meta.write_text(json.dumps({"gate_params": {"G6": g6}}), encoding="utf-8", newline="\n")
        return G6Q.evaluate_study(STUDY, out_dir=self.out, write=write, repo_root=self.goc)


def ck(bao: dict, ma: str) -> dict:
    return next(k for k in reversed(bao["checks"]) if k["id"] == ma)


def dung(bao: dict, ma: str, dat, chan: bool | None = None) -> dict:
    k = ck(bao, ma)
    assert k["pass"] is dat, (ma, k)
    if chan is not None:
        assert k["blocking"] is chan, (ma, k)
    return k


@pytest.fixture()
def dt(tmp_path, monkeypatch):
    return DeTai(tmp_path, monkeypatch)


# ───────────────────────────── nền ─────────────────────────────
def test_nen_moi_tieu_chi_dat_thi_pass(dt):
    bao = dt.cham()
    assert bao["status"] == PASS
    assert all(k["pass"] is True for k in bao["checks"]), [k for k in bao["checks"] if k["pass"] is not True]
    ids = {k["id"] for k in bao["checks"]}
    assert {f"G6-AUTO-{i:02d}" for i in range(0, 18)} - {"G6-AUTO-12"} <= ids | {"G6-AUTO-12"}
    assert "G6-HUMAN-01" in ids


# ───────────────────────────── G6-AUTO-00 ─────────────────────────────
def test_auto00_thieu_sap_chan(dt):
    (dt.out / f"G4_A5_SAP_FINAL_{STUDY}.md").unlink()
    bao = dt.cham()
    assert bao["status"] == BLOCKED
    k = dung(bao, "G6-AUTO-00", False, True)
    assert "G4_A5_SAP_FINAL" in k["detail"]


def test_auto00_checkpoint_hong_chan(dt):
    dt.ghi("G6_checkpoint.json", "{hỏng")
    bao = dt.cham()
    assert bao["status"] == BLOCKED
    assert "G6_checkpoint hỏng" in dung(bao, "G6-AUTO-00", False, True)["detail"]


def test_auto00_checkpoint_khong_phai_doi_tuong_chan(dt):
    dt.ghi("G6_checkpoint.json", "[1, 2]")
    bao = dt.cham()
    assert bao["status"] == BLOCKED
    assert "không phải đối tượng JSON" in dung(bao, "G6-AUTO-00", False, True)["detail"]


# ───────────────────────────── G6-AUTO-01 ─────────────────────────────
def test_auto01_tu_khai_khoa_g4_chi_la_ban_nhap(dt):
    dt.g4 = (False, "sổ cái không có chữ ký G4")
    dt.ghi("G6_checkpoint.json", json.dumps({"run_date": "2026-12-01", "g4_was_locked": True,
                                              "variables_detected": {"outcome": "ket_cuc"}}))
    bao = dt.cham()
    dung(bao, "G6-AUTO-01", None, False)
    assert bao["status"] == DRAFT


def test_auto01_khong_bang_chung_khoa_g4_chan(dt):
    dt.g4 = (False, "sổ cái không có chữ ký G4")
    bao = dt.cham()
    dung(bao, "G6-AUTO-01", False, True)
    assert bao["status"] == BLOCKED


def test_g4_da_khoa_doc_so_cai_va_g4_cham_truc_tiep(tmp_path, monkeypatch):
    import gate_contract as gc

    monkeypatch.setattr(gc, "ledger_approved", lambda *a, **k: False)
    monkeypatch.setattr(gc, "g4_quality_contract_satisfied", lambda *a, **k: True)
    ok, nguon = G6Q._g4_da_khoa(STUDY, tmp_path / "s.md", tmp_path)
    assert ok is False and "không có chữ ký G4" in nguon
    monkeypatch.setattr(gc, "ledger_approved", lambda *a, **k: True)
    monkeypatch.setattr(gc, "g4_quality_contract_satisfied", lambda *a, **k: False)
    ok, nguon = G6Q._g4_da_khoa(STUDY, tmp_path / "s.md", tmp_path)
    assert ok is False and "KHÔNG phải PASS_G4_SAP_LOCKED" in nguon
    monkeypatch.setattr(gc, "g4_quality_contract_satisfied", lambda *a, **k: True)
    assert G6Q._g4_da_khoa(STUDY, tmp_path / "s.md", tmp_path)[0] is True

    def no(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(gc, "ledger_approved", no)
    ok, nguon = G6Q._g4_da_khoa(STUDY, tmp_path / "s.md", tmp_path)
    assert ok is False and "không đo được" in nguon


def test_g5_da_khoa_doi_manifest_khoa_va_chu_ky(tmp_path, monkeypatch):
    import gate_contract as gc

    monkeypatch.setattr(gc, "ledger_approved", lambda *a, **k: True)
    assert G6Q._g5_da_khoa(STUDY, tmp_path, tmp_path) == (False, {})  # không có manifest
    (tmp_path / "DATA_LOCK_manifest.json").write_text(json.dumps({"status": "DRAFT"}), encoding="utf-8", newline="\n")
    assert G6Q._g5_da_khoa(STUDY, tmp_path, tmp_path)[0] is False
    (tmp_path / "DATA_LOCK_manifest.json").write_text(json.dumps({"status": "LOCKED_FOR_ANALYSIS"}),
                                                      encoding="utf-8", newline="\n")
    assert G6Q._g5_da_khoa(STUDY, tmp_path, tmp_path)[0] is True
    monkeypatch.setattr(gc, "ledger_approved", lambda *a, **k: False)
    assert G6Q._g5_da_khoa(STUDY, tmp_path, tmp_path)[0] is False

    def no(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(gc, "ledger_approved", no)
    assert G6Q._g5_da_khoa(STUDY, tmp_path, tmp_path)[0] is False


# ───────────────────────────── G6-AUTO-02 (seed) ─────────────────────────────
def test_auto02_seed_sap_con_o_trong(dt):
    dt.nd["seed_sap"] = {"dong_con_trong": ["Seed: [CẦN BÁC SĨ ẤN ĐỊNH]"]}
    bao = dt.cham()
    dung(bao, "G6-AUTO-02", None)
    assert bao["status"] == DRAFT


def test_auto02_seed_sap_muc_con_can(dt):
    dt.nd["seed_sap"] = {"muc_con_can": True}
    bao = dt.cham()
    dung(bao, "G6-AUTO-02", None)
    assert bao["status"] == DRAFT


def _dinh_tinh(dt: DeTai, seed: bool = False) -> None:
    """Chuyển đề tài nền thành định tính: hợp đồng họ «qualitative», script mã hoá chủ đề, không kiểm định."""
    dt.nd["phan_tich_chinh"] = {"ho_mo_hinh": ["qualitative"]}
    dt.nd["ket_cuc_sap"] = {}
    setup = SETUP_R.replace("alpha <- 0.05\n", "")
    if not seed:
        setup = setup.replace("SEED <- 2026\n", "").replace("set.seed(2026)\n", "")
    dt.ghi("scripts/00_setup.R", setup)
    dt.ghi("scripts/03_analysis.R", "source('00_setup.R')\ndu_lieu <- readRDS(LOCKED_DATA)\n"
                                    "chu_de <- thematic(du_lieu)\nsessionInfo()\n")


def test_auto02_khong_ap_dung_dinh_tinh_khong_ngau_nhien_dat(dt):
    dt.nd["seed_sap"] = {"khong_ap_dung": True}
    _dinh_tinh(dt)
    bao = dt.cham()
    assert "KHÔNG ÁP DỤNG" in dung(bao, "G6-AUTO-02", True)["detail"]
    assert bao["status"] == PASS


def test_auto02_khong_ap_dung_dinh_tinh_co_ngau_nhien_cho_nguoi(dt):
    dt.nd["seed_sap"] = {"khong_ap_dung": True}
    _dinh_tinh(dt, seed=True)
    dung(dt.cham(), "G6-AUTO-02", None)  # còn set.seed ⇒ không tự công nhận


def test_auto02_khong_ap_dung_dinh_luong_cho_thong_ke_vien(dt):
    dt.nd["seed_sap"] = {"khong_ap_dung": True}
    bao = dt.cham()
    assert "thống kê viên xác nhận" in dung(bao, "G6-AUTO-02", None)["detail"]


def test_auto02_khong_doc_duoc_seed_ban_nhap(dt):
    dt.nd["seed_sap"] = {}
    bao = dt.cham()
    assert "máy-đọc-được" in dung(bao, "G6-AUTO-02", None)["detail"]
    assert bao["status"] == DRAFT


def test_auto02_seed_khop_nhung_sap_con_o_trong(dt):
    dt.nd["seed_sap"] = {"gia_tri": "2026", "dong_con_trong": ["Seed 2026 [CẦN XÁC NHẬN]"]}
    bao = dt.cham()
    dung(bao, "G6-AUTO-02", None)
    assert bao["status"] == DRAFT


def test_auto02_seed_khop_nhung_luoi_cu_con_can(dt):
    dt.nd["seed_sap"] = {"gia_tri": "2026", "muc_con_can": True}
    bao = dt.cham()
    dung(bao, "G6-AUTO-02", None)
    assert bao["status"] == DRAFT


def test_auto02_seed_khop_co_ban_tho_khong_ha(dt):
    dt.nd["seed_sap"] = {"gia_tri": "2026", "muc_con_can": True, "tho": "2026"}
    bao = dt.cham()
    dung(bao, "G6-AUTO-02", True)
    assert bao["status"] == PASS


def test_auto02_script_khong_set_seed_chan(dt):
    dt.ghi("scripts/00_setup.R", SETUP_R.replace("SEED <- 2026\n", "").replace("set.seed(2026)\n", ""))
    bao = dt.cham()
    dung(bao, "G6-AUTO-02", False, True)
    assert bao["status"] == BLOCKED


def test_auto02_seed_lech_chan(dt):
    dt.ghi("scripts/00_setup.R", SETUP_R.replace("set.seed(2026)", "set.seed(7)"))
    bao = dt.cham()
    assert "seed LỆCH" in dung(bao, "G6-AUTO-02", False, True)["detail"]
    assert bao["status"] == BLOCKED


# ───────────────────────────── G6-AUTO-03 (alpha) ─────────────────────────────
def test_auto03_alpha_lech_chan(dt):
    dt.ghi("scripts/00_setup.R", SETUP_R.replace("alpha <- 0.05", "alpha <- 0.10"))
    bao = dt.cham()
    dung(bao, "G6-AUTO-03", False, True)
    assert bao["status"] == BLOCKED


def test_auto03_alpha_lech_theo_luoi_rong(dt):
    dt.nd["alpha_sap"] = {"chu_so_rong": "01", "dong_con_trong": ["α: [CẦN]"]}
    bao = dt.cham()
    assert "đọc ngoài dòng alpha" in dung(bao, "G6-AUTO-03", False, True)["detail"]


def test_auto03_luoi_rong_khop_khong_chan(dt):
    dt.nd["alpha_sap"] = {"chu_so_rong": "05", "dong_con_trong": ["α: [CẦN]"]}
    bao = dt.cham()
    dung(bao, "G6-AUTO-03", None)
    assert bao["status"] == DRAFT


def test_auto03_khong_ap_dung_dinh_tinh_dat(dt):
    dt.nd["alpha_sap"] = {"khong_ap_dung": True}
    _dinh_tinh(dt, seed=True)
    bao = dt.cham()
    assert "định tính" in dung(bao, "G6-AUTO-03", True)["detail"]
    assert "định tính" in dung(bao, "G6-AUTO-04", True)["detail"]


def test_auto03_khong_ap_dung_dinh_tinh_co_kiem_dinh_cho_nguoi(dt):
    dt.nd["alpha_sap"] = {"khong_ap_dung": True}
    _dinh_tinh(dt, seed=True)
    dt.ghi("scripts/03_analysis.R",
           "source('00_setup.R')\ndu_lieu <- readRDS(LOCKED_DATA)\n"
           "chu_de <- thematic(du_lieu)\nk <- chisq.test(du_lieu$a, du_lieu$b)\nsessionInfo()\n")
    assert "thống kê viên" in dung(dt.cham(), "G6-AUTO-03", None)["detail"]


def test_auto03_khong_ap_dung_dinh_luong_cho_thong_ke_vien(dt):
    dt.nd["alpha_sap"] = {"khong_ap_dung": True}
    assert "thống kê viên" in dung(dt.cham(), "G6-AUTO-03", None)["detail"]


def test_auto03_alpha_con_o_trong(dt):
    dt.nd["alpha_sap"] = {"dong_con_trong": ["Alpha: [CẦN]"]}
    bao = dt.cham()
    assert "placeholder" in dung(bao, "G6-AUTO-03", None)["detail"]
    assert bao["status"] == DRAFT


def test_auto03_luoi_cu_can_rong(dt):
    dt.nd["alpha_sap"] = {"chu_so": "05", "can_rong": True}
    bao = dt.cham()
    dung(bao, "G6-AUTO-03", None)
    assert bao["status"] == DRAFT


def test_auto03_can_hep(dt):
    dt.nd["alpha_sap"] = {"can_hep": True}
    bao = dt.cham()
    assert "placeholder" in dung(bao, "G6-AUTO-03", None)["detail"]
    assert bao["status"] == DRAFT


@pytest.mark.parametrize("co_can", [{"can_rong": True}, {"can_hep": True}])
def test_auto03_khong_ap_dung_dut_khoat_thang_o_can_ngoai_dong_alpha(dt, co_can):
    """VÁ 04/10/2026: §12 KHAI RÕ alpha không áp dụng là câu trả lời dứt khoát — ô [CẦN] hợp lệ ngoài dòng alpha
    (nhật ký sửa đổi SAP, lưới phạm vi cũ) không được kéo cổng về bản nháp."""
    dt.nd["alpha_sap"] = {"khong_ap_dung": True, **co_can}
    _dinh_tinh(dt, seed=True)
    assert "định tính" in dung(dt.cham(), "G6-AUTO-03", True)["detail"]


def test_auto03_khong_doc_duoc_alpha(dt):
    dt.nd["alpha_sap"] = {}
    bao = dt.cham()
    assert "không đọc được alpha" in dung(bao, "G6-AUTO-03", None)["detail"]
    assert bao["status"] == DRAFT


def test_auto03_alpha_doc_duoc_nhung_dong_con_trong(dt):
    dt.nd["alpha_sap"] = {"chu_so": "05", "dong_con_trong": ["α 0.05 [CẦN XÁC NHẬN]"]}
    bao = dt.cham()
    dung(bao, "G6-AUTO-03", None)
    assert bao["status"] == DRAFT


def test_auto03_script_khong_hardcode_alpha_van_dat(dt):
    dt.ghi("scripts/00_setup.R", SETUP_R.replace("alpha <- 0.05\n", ""))
    assert "không hardcode" in dung(dt.cham(), "G6-AUTO-03", True)["detail"]


# ───────────────────────────── G6-AUTO-04 (kết cục) ─────────────────────────────
def test_auto04_ket_cuc_sap_vang_trong_script_chan(dt):
    dt.nd["ket_cuc_sap"] = {"ten_trong_muc_2": ["ket_cuc", "tu_vong_30_ngay"], "bien_chinh": "ket_cuc"}
    bao = dt.cham()
    assert "tu_vong_30_ngay" in dung(bao, "G6-AUTO-04", False, True)["detail"]


def test_auto04_ket_cuc_chinh_lech_bien_script_chan(dt):
    dt.ghi("G6_checkpoint.json", json.dumps({"run_date": "2026-12-01", "variables_detected": {"outcome": "nhom"}}))
    bao = dt.cham()
    assert "lệch kết cục chính" in dung(bao, "G6-AUTO-04", False, True)["detail"]


def test_auto04_khong_rut_duoc_ket_cuc_chinh(dt):
    dt.nd["ket_cuc_sap"] = {"ten_trong_muc_2": ["ket_cuc"]}
    bao = dt.cham()
    dung(bao, "G6-AUTO-04", None)
    assert bao["status"] == DRAFT


# ───────────────────────────── G6-AUTO-05 (nhóm con) ─────────────────────────────
def test_auto05_nhom_con_ngoai_sap_khong_nhan_chan(dt):
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R + "subgroup_var <- 'gioi'\n")
    bao = dt.cham()
    assert "gioi" in dung(bao, "G6-AUTO-05", False, True)["detail"]


def test_auto05_nhom_con_ngoai_sap_co_nhan_tham_do(dt):
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R + "# phân tích thăm dò (exploratory)\nsubgroup_var <- 'gioi'\n")
    assert "dán nhãn post-hoc" in dung(dt.cham(), "G6-AUTO-05", True)["detail"]


def test_auto05_nhom_con_tuoi_thuoc_sap(dt):
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R + "AGE_CUT = 65\n")
    assert "đều thuộc SAP §7" in dung(dt.cham(), "G6-AUTO-05", True)["detail"]


def test_auto05_nhan_o_tep_khac_khong_mien(dt):
    dt.ghi("scripts/03_analysis.R", "# exploratory\n\n\n" + PHAN_TICH_R + "for sg in ['gioi']\n")
    dung(dt.cham(), "G6-AUTO-05", False, True)


def test_nhom_con_doi_so_tu_khoa_khong_phai_loi_khai():
    assert G6Q._nhom_con_trong_script("rows.append(dict(Subgroup='gioi'))") == []
    assert G6Q._nhom_con_trong_script("x = f(subgroup='gioi')") == []
    assert G6Q._nhom_con_trong_script("subgroup_var = 'gioi'") == [("gioi", False)]
    assert G6Q._nhom_con_trong_script("for sg in ['a', 'b']:") == [("a", False), ("b", False)]
    assert G6Q._nhom_con_trong_script("d[d['age>=70']]") == [("age", False)]
    assert G6Q._nhom_con_trong_script("# post-hoc\nsubgroup_var = 'gioi'") == [("gioi", True)]


# ───────────────────────────── G6-AUTO-06 (thứ tự khoá) ─────────────────────────────
def _kq_json(dt: DeTai, moc: str, mtime: float | None = None) -> Path:
    p = dt.ghi("G6_analysis_summary.json", json.dumps({"generated": moc}))
    if mtime is not None:
        os.utime(p, (mtime, mtime))
    return p


def test_auto06_co_ket_qua_ma_chua_khoa_g5_chan(dt):
    dt.g5 = (False, {})
    _kq_json(dt, "2026-02-01T00:00:00")
    bao = dt.cham()
    dung(bao, "G6-AUTO-06", False, True)
    assert bao["status"] == BLOCKED


def test_auto06_manifest_khong_co_locked_at(dt):
    dt.g5 = (True, {"status": "LOCKED_FOR_ANALYSIS"})
    _kq_json(dt, "2026-02-01T00:00:00")
    bao = dt.cham()
    dung(bao, "G6-AUTO-06", None)
    assert bao["status"] == DRAFT


def test_auto06_moc_sinh_noi_tai_truoc_khoa_chan(dt):
    _kq_json(dt, "2025-12-01T00:00:00", mtime=time.time())
    bao = dt.cham()
    assert "TRƯỚC thời điểm khoá" in dung(bao, "G6-AUTO-06", False, True)["detail"]


def test_auto06_moc_sinh_noi_tai_thang_mtime_cu(dt):
    cu = datetime.fromisoformat("2025-06-01T00:00:00").timestamp()
    _kq_json(dt, "2026-02-01T00:00:00", mtime=cu)
    bao = dt.cham()
    assert "1 theo mốc sinh ghi trong tệp" in dung(bao, "G6-AUTO-06", True)["detail"]


def test_auto06_tep_khong_co_moc_noi_tai_dung_mtime(dt):
    p = dt.ghi("G6_table1_descriptive.txt", "bảng 1")
    cu = datetime.fromisoformat("2025-06-01T00:00:00").timestamp()
    os.utime(p, (cu, cu))
    dung(dt.cham(), "G6-AUTO-06", False, True)


def test_auto06_mtime_khong_tin_duoc(dt, monkeypatch):
    import pipeline_freshness as PF

    monkeypatch.setattr(PF, "mtime_khong_tin_duoc", lambda *_a: "bản clone cùng mtime")
    dt.ghi("G6_table1_descriptive.txt", "bảng 1")
    bao = dt.cham()
    assert "mtime không tin được" in dung(bao, "G6-AUTO-06", None)["detail"]
    assert bao["status"] == DRAFT


def test_auto06_mtime_khong_tin_nhung_moi_tep_co_moc_noi_tai(dt, monkeypatch):
    import pipeline_freshness as PF

    monkeypatch.setattr(PF, "mtime_khong_tin_duoc", lambda *_a: "bản clone cùng mtime")
    _kq_json(dt, "2026-02-01T00:00:00")
    dung(dt.cham(), "G6-AUTO-06", True)


def test_moc_sinh_trong_tep(tmp_path):
    p = tmp_path / "a.json"
    p.write_text(json.dumps({"generated_at": "2026-02-01T00:00:00"}), encoding="utf-8", newline="\n")
    assert G6Q._moc_sinh_trong_tep(p) == datetime.fromisoformat("2026-02-01T00:00:00").timestamp()
    p.write_text(json.dumps({"generated": "không phải ngày"}), encoding="utf-8", newline="\n")
    assert G6Q._moc_sinh_trong_tep(p) is None
    p.write_text("[1]", encoding="utf-8", newline="\n")
    assert G6Q._moc_sinh_trong_tep(p) is None
    p.write_text("{hỏng", encoding="utf-8", newline="\n")
    assert G6Q._moc_sinh_trong_tep(p) is None
    q = tmp_path / "a.txt"
    q.write_text(json.dumps({"generated": "2026-02-01T00:00:00"}), encoding="utf-8", newline="\n")
    assert G6Q._moc_sinh_trong_tep(q) is None


# ───────────────────────────── G6-AUTO-07 (tham số khuôn) ─────────────────────────────
def test_auto07_tham_so_khuon_chua_dien(dt):
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R + "cum <- '[CẦN TÊN BIẾN CỤM]'\n")
    bao = dt.cham()
    dung(bao, "G6-AUTO-07", None)
    assert bao["status"] == DRAFT


def test_auto07_bien_thoi_gian_du_phong_chi_tinh_khi_cox(dt):
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R + "# Không tự phát hiện time — dùng follow_time\n")
    dung(dt.cham(), "G6-AUTO-07", True)
    dt.ghi(f"G6_A7_ANALYSIS_SCRIPTS_{STUDY}.md", "# A7\n\n**Phân tích chính:** Cox proportional hazards\n")
    dung(dt.cham(), "G6-AUTO-07", None)


# ───────────────────────────── G6-AUTO-08 (chốt khoá dữ liệu) ─────────────────────────────
def test_auto08_script_r_khong_nap_setup_chan(dt):
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R.replace("source('00_setup.R')\n", ""))
    assert "không nạp 00_setup.R" in dung(dt.cham(), "G6-AUTO-08", False, True)["detail"]


def test_auto08_setup_khong_stop_chan(dt):
    dt.ghi("scripts/00_setup.R", SETUP_R.replace("if (kq != 0) stop('du lieu chua khoa')\n", ""))
    assert "00_setup.R không gọi" in dung(dt.cham(), "G6-AUTO-08", False, True)["detail"]


def test_auto08_setup_goi_chot_chi_trong_chu_thich_chan(dt):
    dt.ghi("scripts/00_setup.R", SETUP_R.replace("kq <- system2", "# kq <- system2"))
    dung(dt.cham(), "G6-AUTO-08", False, True)


def test_auto08_script_python_doc_du_lieu_phai_qua_hai_chot(dt):
    dt.ghi("scripts/phu.py", "import sys\nprint(sys.version)\nimport pandas as pd\nd = pd.read_csv('x.csv')\n"
                             "_check_sap_db_locked()\n")
    assert "phu.py không gọi" in dung(dt.cham(), "G6-AUTO-08", False, True)["detail"]
    dt.ghi("scripts/phu.py", "import sys\nprint(sys.version)\nimport pandas as pd\nd = pd.read_csv('x.csv')\n"
                             "_check_sap_db_locked()\n_require_locked_dataset()\n")
    assert "2 script đọc dữ liệu" in dung(dt.cham(), "G6-AUTO-08", True)["detail"]


def test_auto08_script_lam_sach_g5_duoc_mien(dt):
    dt.ghi("scripts/data_cleaning.py", '"""\ndata_cleaning.py — Lam sach du lieu REDCap cho de tai: X\n"""\n'
                                       "import pandas as pd\nd = pd.read_csv('raw.csv')\n")
    bao = dt.cham()
    dung(bao, "G6-AUTO-08", True)
    dung(bao, "G6-AUTO-10", True)  # script làm sạch G5 không sinh kết quả phân tích để tái lập
    dt.ghi("scripts/data_cleaning.py", "import pandas as pd\nd = pd.read_csv('raw.csv')\n")
    dung(dt.cham(), "G6-AUTO-08", False, True)


def test_auto08_khong_script_doc_du_lieu(dt):
    dt.ghi("scripts/03_analysis.R", "source('00_setup.R')\nmo_hinh <- glm(ket_cuc ~ nhom, family = binomial)\n"
                                    "sessionInfo()\n")
    assert "không script nào đọc dữ liệu" in dung(dt.cham(), "G6-AUTO-08", True)["detail"]


# ───────────────────────────── G6-AUTO-09 (phương pháp) ─────────────────────────────
def test_auto09_hop_dong_khong_dung_duoc_chan_va_cac_tieu_chi_sap_chua_do(dt):
    """Canh BẤT BIẾN làm bốn dòng `trang_thai = _DRAFT` ở nhánh hợp đồng hỏng của AUTO-02/03/04/05 thành đột biến
    TƯƠNG ĐƯƠNG (không quan sát được): hợp đồng hỏng ⇒ AUTO-09 chặn vô điều kiện, không có `return` nào chen giữa ⇒
    BLOCKED dù các dòng đó có hạ bản nháp hay không. Bất biến này gãy (AUTO-09 thôi chặn) thì test đỏ — lúc đó bốn
    dòng kia thành quan sát được và phải có đột biến riêng trong sổ."""
    dt.loi_hd = ["thiếu tệp hợp đồng"]
    bao = dt.cham()
    assert bao["status"] == BLOCKED
    dung(bao, "G6-AUTO-09", False, True)
    for ma in ("G6-AUTO-02", "G6-AUTO-03", "G6-AUTO-04", "G6-AUTO-05", "G6-AUTO-11"):
        dung(bao, ma, None)


def test_auto09_ngoai_pham_vi_khong_co_loi_goi_chan(dt):
    dt.nd["ngoai_pham_vi"] = [{"ma": "zero_inflated", "ten": "zero-inflated"}]
    assert "NGOÀI PHẠM VI" in dung(dt.cham(), "G6-AUTO-09", False, True)["detail"]


def test_auto09_ngoai_pham_vi_co_loi_goi_chua_do(dt):
    dt.nd["ngoai_pham_vi"] = [{"ma": "zero_inflated", "ten": "zero-inflated"}]
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R + "m2 <- zeroinfl(dem ~ nhom, data = du_lieu)\n")
    bao = dt.cham()
    dung(bao, "G6-AUTO-09", None)
    assert bao["status"] == DRAFT


def test_auto09_sap_khong_rut_duoc_ho(dt):
    dt.nd["phan_tich_chinh"] = {"ho_mo_hinh": []}
    bao = dt.cham()
    dung(bao, "G6-AUTO-09", None)
    assert bao["status"] == DRAFT


def test_auto09_mo_hinh_chi_trong_chu_thich(dt):
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R.replace("mo_hinh <- glm", "# mo_hinh <- glm"))
    bao = dt.cham()
    assert "CHỈ có trong dòng chú thích" in dung(bao, "G6-AUTO-09", None)["detail"]
    assert bao["status"] == DRAFT


def test_auto09_khong_nhan_ra_mo_hinh(dt):
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R.replace("mo_hinh <- glm(ket_cuc ~ nhom, family = binomial, "
                                                        "data = du_lieu)\n", "x <- du_lieu$ket_cuc\n"))
    bao = dt.cham()
    assert "không nhận ra mô hình" in dung(bao, "G6-AUTO-09", None)["detail"]
    assert bao["status"] == DRAFT


def test_auto09_sai_ho_mo_hinh_chan(dt):
    dt.nd["phan_tich_chinh"] = {"ho_mo_hinh": ["cox"]}
    assert "sai phương pháp" in dung(dt.cham(), "G6-AUTO-09", False, True)["detail"]


def test_auto09_luot_chay_tom_tat_hong(dt):
    dt.ghi("G6_analysis_summary.json", "{hỏng")
    bao = dt.cham()
    assert "hỏng" in dung(bao, "G6-AUTO-09", None)["detail"]
    assert bao["status"] == DRAFT


def test_auto09_luot_chay_tom_tat_hong_khi_da_chan_giu_chan(dt):
    dt.ghi("G6_analysis_summary.json", "{hỏng")
    dt.nd["phan_tich_chinh"] = {"ho_mo_hinh": ["cox"]}
    bao = dt.cham()
    dung(bao, "G6-AUTO-09", False, True)
    assert bao["status"] == BLOCKED


def test_auto09_luot_chay_lech_ho_chan(dt):
    dt.ghi("G6_analysis_summary.json", json.dumps({"multivariate": {"model": "linear"}}))
    bao = dt.cham()
    assert "ĐÃ CHẠY họ" in dung(bao, "G6-AUTO-09", False, True)["detail"]
    assert bao["status"] == BLOCKED


def test_auto09_luot_chay_co_khoi_khong_nhan_ra_ho(dt):
    dt.ghi("G6_analysis_summary.json", json.dumps({"multivariate": {"model": "logistic", "error": "không hội tụ"}}))
    bao = dt.cham()
    dung(bao, "G6-AUTO-09", None)
    assert bao["status"] == DRAFT


def test_auto09_luot_chay_khop(dt):
    dt.ghi("G6_analysis_summary.json", json.dumps({"multivariate": {"model": "logistic"}}))
    assert "LƯỢT CHẠY: phân tích chính đã chạy họ" in dung(dt.cham(), "G6-AUTO-09", True)["detail"]


def test_npv_thieu_trong_script():
    npv = [{"ma": "chon_poisson_nb", "ten": "chọn Poisson/NB"}]
    assert G6Q.phuong_phap_npv_thieu_trong_script(npv, "glm(y ~ x, family = poisson)") == ["chọn Poisson/NB"]
    assert G6Q.phuong_phap_npv_thieu_trong_script(npv, "glm(y ~ x, family = poisson)\nglm.nb(y ~ x)") == []
    assert G6Q.phuong_phap_npv_thieu_trong_script([{"ma": "khong_co", "ten": "lạ"}], "bất kỳ") == ["lạ"]
    assert G6Q.phuong_phap_npv_thieu_trong_script(["chuoi"], "x") == ["chuoi"]


def test_ho_mo_hinh_tom_tat_moi_khoi():
    f = G6Q.ho_mo_hinh_tom_tat
    assert f([]) == set()
    assert f({"multivariate": {"model": "logistic_dk"}}) == {"logistic_dk"}
    assert f({"multivariate": {"model": "Conditional logistic"}}) == {"logistic_dk"}
    assert f({"multivariate": {"model": "clogit"}}) == {"logistic_dk"}
    assert f({"multivariate": {"model": "logistic"}}) == {"logistic"}
    assert f({"multivariate": {"model": "linear"}}) == {"linear"}
    assert f({"multivariate": {"model": "logistic", "error": "x"}}) == set()
    assert f({"poisson_pr": {"model": "p"}, "ordinal": {"model": "o"}}) == {"poisson", "ordinal"}
    assert f({"poisson_pr": {"model": "p", "error": "x"}}) == set()
    assert f({"survival": {"hr": 1}}) == {"cox"}
    assert f({"survival": {"error": "x"}}) == set()
    assert f({"ty_le": [{"p": 0.1}]}) == {"proportion"}
    assert f({"ty_le": []}) == set()
    assert f({"primary_outcome": {"risk_diff": 0.1}}) == {"risk_diff"}
    assert f({"primary_outcome": {"outcome_type": "continuous", "md_crude": 1.0}}) == {"linear"}
    assert f({"primary_outcome": {"outcome_type": "continuous", "md_crude": 1.0, "error": "x"}}) == set()
    assert f({"primary_outcome": {"outcome_type": "binary", "md_crude": 1.0}}) == set()
    assert G6Q.co_khoi_phan_tich({"multivariate": {}, "ty_le": []}) is False
    assert G6Q.co_khoi_phan_tich({"loai_dac_thu": "gop"}) is True
    assert f({"loai_dac_thu": "chan_doan"}) == {"roc"}
    assert f({"pls_sem": {"danh_gia": {"a": 1}}}) == {"pls_sem"}
    assert f({"pls_sem": {"danh_gia": {"a": 1}, "loi": {"seminr": "x"}}}) == set()


def test_luot_chay_tom_tat_hong_ha_ban_nhap_nhung_khong_go_trang_thai_chan(tmp_path):
    """Hợp đồng của `_doi_chieu_luot_chay_vao_auto09`: tóm tắt hỏng ⇒ AUTO-09 đang ✅ về ◌ + bản nháp; nhưng trạng
    thái đã CHẶN thì giữ nguyên (không bao giờ «gỡ» chặn thành bản nháp). Lời gọi duy nhất hiện nay (evaluate_study)
    chưa truyền BLOCKED — test gọi thẳng hàm để ghim hợp đồng cho mọi lời gọi về sau."""
    (tmp_path / "G6_analysis_summary.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    ket = [{"id": "G6-AUTO-09", "pass": True, "detail": "script đúng họ SAP", "blocking": False}]
    assert G6Q._doi_chieu_luot_chay_vao_auto09(ket, tmp_path, {}, READY) == DRAFT
    assert ket[0]["pass"] is None and "hỏng" in ket[0]["detail"]
    ket = [{"id": "G6-AUTO-09", "pass": False, "detail": "lệch", "blocking": True}]
    assert G6Q._doi_chieu_luot_chay_vao_auto09(ket, tmp_path, {}, BLOCKED) == BLOCKED
    assert (ket[0]["pass"], ket[0]["blocking"]) == (False, True)


def test_doi_chieu_hop_dong_da_chay_cac_nhanh():
    f = G6Q.doi_chieu_hop_dong_da_chay
    nd = {"phan_tich_chinh": {"ho_mo_hinh": ["logistic"]}}
    assert f(nd, None)[0] is None
    dat, ct = f(nd, {"N": 10})
    assert dat is None and "chỉ siêu dữ liệu" in ct
    assert f({**nd, "ngoai_pham_vi": [{"ma": "bayes", "ten": "Bayes"}]},
             {"multivariate": {"model": "logistic"}})[0] is False
    dat, ct = f({**nd, "khoang_tin_cay": {"hieu_so_chua_ho_tro": ["Miettinen–Nurminen"]}},
                {"multivariate": {"model": "logistic"}})
    assert dat is False and "Miettinen" in ct
    dat, ct = f({"phan_tich_chinh": {"ho_mo_hinh": []}, "khoang_tin_cay": {"hieu_so_chua_ho_tro": ["MN"]}},
                {"multivariate": {"model": "logistic"}})
    assert dat is False
    assert f({"phan_tich_chinh": {"ho_mo_hinh": []}}, {"multivariate": {"model": "logistic"}})[0] is None
    assert f(nd, {"loai_dac_thu": "khac", "dac_thu": {"x": 1}})[0] is None
    dat, ct = f({"phan_tich_chinh": {"ho_mo_hinh": ["logistic_dk"]}}, {"multivariate": {"model": "logistic"}})
    assert dat is False and "CÓ ĐIỀU KIỆN" in ct
    dat, ct = f({"phan_tich_chinh": {"ho_mo_hinh": ["pls_sem"]}}, {"multivariate": {"model": "logistic"}})
    assert dat is False and "điểm tổng" in ct
    dat, ct = f(nd, {"pls_sem": {"danh_gia": {"a": 1}}})
    assert dat is False and "ngoài SAP" in ct
    rd = {"phan_tich_chinh": {"ho_mo_hinh": ["risk_diff"]}, "khoang_tin_cay": {"hieu_so_nguy_co": "newcombe"}}
    dat, ct = f(rd, {"primary_outcome": {"risk_diff": 0.1, "risk_diff_ci_method": "wald"}})
    assert dat is False and "newcombe" in ct
    dat, ct = f(rd, {"primary_outcome": {"risk_diff": 0.1, "risk_diff_ci_method": "newcombe"}})
    assert dat is True and "đúng SAP" in ct
    dat, ct = f(rd, {"primary_outcome": {"md_crude": 1.0, "outcome_type": "continuous"},
                     "multivariate": {"model": "logistic"}})
    assert dat is False and "không có hiệu số nguy cơ" in ct
    dat, ct = f({"phan_tich_chinh": {"ho_mo_hinh": ["risk_diff"]}},
                {"primary_outcome": {"risk_diff": 0.1, "risk_diff_ci_method": "wald"}})
    assert dat is True and "SAP không khai phương pháp KTC" in ct


def test_doi_chieu_bien_co_hiem_khi_rao_epv():
    f = G6Q.doi_chieu_hop_dong_da_chay
    nd = {"phan_tich_chinh": {"ho_mo_hinh": ["logistic"]}, "bien_co_hiem": {"phuong_phap": "firth"}}
    tom_sai = {"multivariate": {"model": "logistic", "error": "rào EPV", "rao_epv": True}}
    dat, ct = f(nd, tom_sai)
    assert dat is False and "biến cố hiếm" in ct
    tom_dung = {**tom_sai, "bien_co_hiem": {"phuong_phap": "firth"}}
    assert f(nd, tom_dung)[0] is True
    tom_canh_bao = {"multivariate": {"model": "logistic", "error": "x", "warning": "EPV thấp"},
                    "bien_co_hiem": {"phuong_phap": "firth", "error": "không hội tụ"}}
    assert f(nd, tom_canh_bao)[0] is False


# ───────────────────────────── G6-AUTO-10 (môi trường) ─────────────────────────────
def test_auto10_r_khong_ghi_sessioninfo(dt):
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R.replace("sessionInfo()\n", ""))
    dt.ghi("scripts/00_setup.R", SETUP_R.replace("sessionInfo()\n", ""))
    bao = dt.cham()
    dung(bao, "G6-AUTO-10", None)
    assert bao["status"] == DRAFT


def test_auto10_python_khong_ghi_phien_ban(dt):
    dt.ghi("scripts/phu.py", "x = 1\n")
    bao = dt.cham()
    dung(bao, "G6-AUTO-10", None)
    assert bao["status"] == DRAFT
    dt.ghi("scripts/phu.py", "import sys\nprint(sys.version)\n")
    dung(dt.cham(), "G6-AUTO-10", True)


def test_auto10_khong_co_script(dt):
    (dt.out / "scripts" / "00_setup.R").unlink()
    (dt.out / "scripts" / "03_analysis.R").unlink()
    assert dung(dt.cham(), "G6-AUTO-10", True)["detail"] == "không có script"


def test_tep_dan_duong_khong_phai_script_phan_tich():
    nd = "# — DẪN ĐƯỜNG (đề tài X): chạy lệnh dưới\nprint('python3 tools/chay_sap_g6.py')\n"
    assert G6Q._la_tep_dan_duong("run_analysis_cli.py", nd) is True
    assert G6Q._la_tep_dan_duong("khac.py", nd) is False
    assert G6Q._la_tep_dan_duong("run_analysis_cli.py", nd + "import pandas\n") is False
    assert G6Q._la_tep_dan_duong("run_analysis_cli.py", "print(1)\n") is False


def test_tep_dan_duong_khong_vao_danh_sach_script_khi_cham(dt):
    """F14: tệp dẫn đường (chỉ in lệnh, không đọc dữ liệu) KHÔNG vào danh sách script phân tích của bộ chấm — nếu vào,
    G6-AUTO-10 đòi nó ghi phiên bản môi trường Python và kéo một đề tài đạt về bản nháp."""
    dt.ghi("scripts/run_analysis_cli.py", "# — DẪN ĐƯỜNG (đề tài X): chạy lệnh dưới\n"
                                          "print('python3 tools/chay_sap_g6.py chay --study X')\n")
    bao = dt.cham()
    dung(bao, "G6-AUTO-10", True)
    assert bao["status"] == PASS


# ───────────────────────────── G6-AUTO-11 (trọng số hậu phân tầng) ─────────────────────────────
def test_auto11_sap_goi_poststratify_ma_script_khong_chay_chan(dt):
    dt.nd["khai_bao"] = {"post_stratify": True}
    assert "postStratify" in dung(dt.cham(), "G6-AUTO-11", False, True)["detail"]


def test_auto11_dong_chi_o_ham_khong_ai_goi_chan(dt):
    dt.nd["khai_bao"] = {"post_stratify": True}
    dt.ghi("scripts/04_trong_so.R", "source('00_setup.R')\ntrong_so <- function() {\n  tk <- svydesign(ids = ~1)\n"
                                    "  tk2 <- postStratify(tk)\n}\n")
    assert "không script R nào nạp 00_setup.R vừa nạp" in dung(dt.cham(), "G6-AUTO-11", False, True)["detail"]


def test_auto11_ham_duoc_goi_qua_tep_nap_dat(dt):
    dt.nd["khai_bao"] = {"post_stratify": True}
    dt.ghi("scripts/04a_ham.R", "trong_so <- function() {\n  tk <- svydesign(ids = ~1)\n  tk2 <- postStratify(tk)\n}\n")
    dt.ghi("scripts/04_trong_so.R", "source('00_setup.R')\nsource('04a_ham.R')\nkq <- trong_so()\n")
    assert "qua 04_trong_so.R → 00_setup.R → 04a_ham.R" in dung(dt.cham(), "G6-AUTO-11", True)["detail"]


def test_auto11_script_khong_nap_setup_khong_tinh(dt):
    dt.nd["khai_bao"] = {"post_stratify": True}
    dt.ghi("scripts/04_trong_so.R", "tk <- svydesign(ids = ~1)\ntk2 <- postStratify(tk)\n")
    assert "không script R nào nạp 00_setup.R" in dung(dt.cham(), "G6-AUTO-11", False, True)["detail"]


def test_auto11_khong_dong_nao_thi_hanh(dt):
    dt.nd["khai_bao"] = {"post_stratify": True}
    dt.ghi("scripts/04_trong_so.R", "source('00_setup.R')\n# tk <- svydesign(ids = ~1)\n")
    assert "không script R nào có dòng THI HÀNH" in dung(dt.cham(), "G6-AUTO-11", False, True)["detail"]


def test_auto11_chu_thich_cuoi_dong_khong_tinh(dt):
    dt.nd["khai_bao"] = {"post_stratify": True}
    dt.ghi("scripts/04_trong_so.R", "source('00_setup.R')\ntk <- svydesign(ids = ~1)\ntk2 <- tk  # postStratify(\n")
    dung(dt.cham(), "G6-AUTO-11", False, True)


def test_bo_chu_thich_r_ton_trong_chuoi():
    assert G6Q._bo_chu_thich_r("x <- '#khong' # chu thich") == "x <- '#khong'"
    assert G6Q._bo_chu_thich_r('x <- "a\\"#b" # c') == 'x <- "a\\"#b"'
    assert G6Q._bo_chu_thich_r("y <- 1") == "y <- 1"


def test_tach_ham_r_va_chuoi_nap():
    cc, ham = G6Q._tach_ham_r("a <- 1\nf <- function(x) {\n  b <- 2\n}\ng <- function(x) x + 1\n")
    assert cc == ["a <- 1"] and ham == {"f": ["  b <- 2"], "g": ["x) x + 1"]}
    cc, ham = G6Q._tach_ham_r("h <- function() {\n  c <- 3\n")
    assert "h <- function() {" in cc and "  c <- 3" in cc and ham == {}
    sc = {"a.R": "source('b.R')\n", "b.R": "source('c.R')  # source('d.R')\n", "c.R": "", "d.R": ""}
    assert G6Q._chuoi_nap_r("a.R", sc) == ["a.R", "b.R", "c.R"]
    chay = G6Q._dong_chay_that_r(["a.R"], {"a.R": "f <- function() {\n  z <- 1\n}\ng <- function() {\n  w <- 2\n}\n"
                                                  "f()\n"})
    assert "z <- 1" in chay and "w <- 2" not in chay


# ───────────────────────────── G6-HUMAN-01 + kết luận ─────────────────────────────
def test_human01_chua_xac_nhan_cho_nguoi(dt):
    dt.xac_nhan = None
    bao = dt.cham()
    assert "chờ xác nhận người" in dung(bao, "G6-HUMAN-01", None)["detail"]
    assert bao["status"] == READY


@pytest.mark.parametrize("sua,cum", [
    ({"scripts_match_sap_confirmed": False}, "scripts_match_sap_confirmed chưa bật"),
    ({"reviewed_by_role": "CRC"}, "reviewed_by_role phải là"),
    ({"reviewed_at": "2999-01-01T00:00:00"}, "ở tương lai"),
    ({"reviewed_at": "không phải ngày"}, "không phải ISO-8601"),
    ({"reviewed_at": "2026-11-30T10:00:00"}, "sớm hơn ngày sinh script"),
    ({"dau_van_tay_chot": "dau-cu"}, "dau_van_tay_chot không khớp"),
])
def test_human01_xac_nhan_khong_hop_le(dt, sua, cum):
    dt.xac_nhan = sua
    bao = dt.cham()
    assert cum in dung(bao, "G6-HUMAN-01", False)["detail"]
    assert bao["status"] == READY


def test_human01_vai_pi_hop_le(dt):
    dt.xac_nhan = {"reviewed_by_role": "PI"}
    assert dt.cham()["status"] == PASS


def test_human01_meta_hong_coi_nhu_chua_xac_nhan(dt):
    (dt.out / "study_meta.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    bao = G6Q.evaluate_study(STUDY, out_dir=dt.out, write=False, repo_root=dt.goc)
    dung(bao, "G6-HUMAN-01", None)
    assert bao["status"] == READY


def test_ban_nhap_khong_len_pass_du_nguoi_xac_nhan(dt):
    dt.nd["seed_sap"] = {}
    assert dt.cham()["status"] == DRAFT


def test_chan_thang_ban_nhap(dt):
    dt.nd["seed_sap"] = {}
    dt.nd["phan_tich_chinh"] = {"ho_mo_hinh": ["cox"]}
    assert dt.cham()["status"] == BLOCKED


def test_tieu_chi_none_khong_chan(dt):
    dt.nd["seed_sap"] = {"khong_ap_dung": True}
    bao = dt.cham()
    assert ck(bao, "G6-AUTO-02")["blocking"] is False and bao["status"] == PASS


# ───────────────────────────── _finish / main ─────────────────────────────
def test_finish_ghi_bao_cao_va_checkpoint(dt):
    bao = dt.cham(write=True)
    rp = json.loads((dt.out / "G6_QUALITY_REPORT.json").read_text(encoding="utf-8"))
    assert rp["status"] == bao["status"] == PASS and rp["version"] == G6Q.VERSION
    md = (dt.out / "G6_QUALITY_REPORT.md").read_text(encoding="utf-8")
    assert f"**{PASS}**" in md and "✅ `G6-AUTO-00`" in md
    cp = json.loads((dt.out / "G6_checkpoint.json").read_text(encoding="utf-8"))
    assert cp["quality_gate"]["status"] == PASS


def test_phien_ban_hop_dong_g6_ghi_vao_bao_cao_va_checkpoint(dt):
    """Khoá hệ G6: phiên bản HỢP ĐỒNG chất lượng có mặt (khuôn chung G0–G10) và đi theo báo cáo + checkpoint.

    Ghi trong khối ``quality_gate`` (không thêm ``quality_contract_version`` cấp cao) — giữ nguyên nhánh đọc
    G6 của ``audit_research_gates`` (vòng 32) vốn khoá theo sự có mặt của khối ``quality_gate``."""
    assert G6Q.QUALITY_CONTRACT_VERSION == "G6-2026.1"
    dt.cham(write=True)
    rp = json.loads((dt.out / "G6_QUALITY_REPORT.json").read_text(encoding="utf-8"))
    assert rp["contract_version"] == G6Q.QUALITY_CONTRACT_VERSION
    cp = json.loads((dt.out / "G6_checkpoint.json").read_text(encoding="utf-8"))
    assert cp["quality_gate"]["contract_version"] == G6Q.QUALITY_CONTRACT_VERSION
    assert "quality_contract_version" not in cp


def test_finish_danh_dau_chan_trong_md(dt):
    dt.g4 = (False, "không có")
    dt.cham(write=True)
    md = (dt.out / "G6_QUALITY_REPORT.md").read_text(encoding="utf-8")
    assert "❌ `G6-AUTO-01` 🔴" in md


def test_finish_write_false_khong_ghi(dt):
    dt.cham(write=False)
    assert not (dt.out / "G6_QUALITY_REPORT.json").exists()


@pytest.mark.parametrize("tt,ma", [(BLOCKED, 3), (DRAFT, 2), (READY, 2), (PASS, 0)])
def test_main_ma_thoat(monkeypatch, capsys, tt, ma):
    monkeypatch.setattr(G6Q, "evaluate_study", lambda *_a, **_k: {"status": tt, "checks": [
        {"id": "G6-AUTO-00", "pass": True, "detail": "x", "blocking": False}]})
    monkeypatch.setattr(sys, "argv", ["g6_quality_gate.py", "--study", STUDY])
    assert G6Q.main() == ma
    assert tt in capsys.readouterr().out


# ───────────────────────────── bộ chấm con G6-AUTO-13 ─────────────────────────────
class _Ghi:
    def __init__(self):
        self.ket: list[dict] = []

    def __call__(self, ma, dat, ct, chan=False):
        self.ket.append({"id": ma, "pass": dat, "detail": ct, "blocking": chan})


def _dt13(monkeypatch, k: dict | None = None, loi: Exception | None = None):
    import chay_sap_g6 as CS6

    def doc(_d):
        if loi:
            raise loi
        return {}
    monkeypatch.setattr(CS6, "doc_dac_ta", doc)
    monkeypatch.setattr(CS6, "kiem_dac_ta", lambda *_a, **_k: k or {
        "loi": [], "duyet": "DA_DUYET", "dau": "abc", "phan_tich": [{"id": "chinh", "vai": "chinh"},
                                                                      {"id": "nhay", "vai": "do_nhay"}]})


def _cm(tmp_path: Path, cm) -> None:
    (tmp_path / "G6_SAP_ket_qua.json").write_text(cm if isinstance(cm, str) else json.dumps(cm),
                                                  encoding="utf-8", newline="\n")


CM_DU = {"dac_ta": {"dau": "abc", "duyet": "DA_DUYET"},
         "phan_tich": [{"id": "chinh", "trang_thai": "DA_CHAY"}, {"id": "nhay", "trang_thai": "DA_KIEM"}]}


def test_auto13_chua_co_chi_muc(tmp_path, monkeypatch):
    _dt13(monkeypatch)
    g = _Ghi()
    assert G6Q._cham_chay_tron_sap(tmp_path, g, READY, co_ket_qua=True) == DRAFT
    assert g.ket[0]["pass"] is None and g.ket[0]["detail"].startswith("có tệp kết quả phân tích nhưng")
    g = _Ghi()
    assert G6Q._cham_chay_tron_sap(tmp_path, g, READY, co_ket_qua=False) == DRAFT
    assert g.ket[0]["pass"] is None and g.ket[0]["detail"].startswith("chưa có chỉ mục")


def test_auto13_chi_muc_hong_hoac_khong_phai_doi_tuong(tmp_path, monkeypatch):
    _dt13(monkeypatch)
    _cm(tmp_path, "{hỏng")
    g = _Ghi()
    assert G6Q._cham_chay_tron_sap(tmp_path, g, READY, co_ket_qua=True) == DRAFT and g.ket[0]["pass"] is None
    _cm(tmp_path, "[1]")
    g = _Ghi()
    assert G6Q._cham_chay_tron_sap(tmp_path, g, READY, co_ket_qua=True) == DRAFT
    assert g.ket[0]["pass"] is None and "không phải đối tượng" in g.ket[0]["detail"]


def test_auto13_khong_kiem_duoc_dac_ta(tmp_path, monkeypatch):
    _dt13(monkeypatch, loi=ValueError("đặc tả hỏng"))
    _cm(tmp_path, CM_DU)
    g = _Ghi()
    assert G6Q._cham_chay_tron_sap(tmp_path, g, READY, co_ket_qua=True) == DRAFT
    assert g.ket[0]["pass"] is None and "không kiểm được đặc tả" in g.ket[0]["detail"]


def test_auto13_chay_tron_dat_giu_trang_thai(tmp_path, monkeypatch):
    _dt13(monkeypatch)
    _cm(tmp_path, CM_DU)
    g = _Ghi()
    assert G6Q._cham_chay_tron_sap(tmp_path, g, READY, co_ket_qua=True) == READY
    assert g.ket[0]["pass"] is True and "chinh 1, do_nhay 1" in g.ket[0]["detail"]


@pytest.mark.parametrize("k,cm,cum", [
    ({"loi": ["SAP đổi"], "duyet": "DA_DUYET", "dau": "abc", "phan_tich": []}, CM_DU, "còn 1 lỗi"),
    ({"loi": [], "duyet": "CHUA_DUYET", "dau": "abc", "phan_tich": []}, CM_DU, "đặc tả CHUA_DUYET"),
    (None, {**CM_DU, "dac_ta": {"dau": "xyz", "duyet": "DA_DUYET"}}, "dấu xyz"),
    (None, {**CM_DU, "dac_ta": {"dau": "abc", "duyet": "CHUA_DUYET"}}, "chưa duyệt lúc chạy"),
    (None, {**CM_DU, "phan_tich": [{"id": "chinh", "trang_thai": "DA_CHAY"}]}, "chưa có trong lượt chạy"),
    (None, {**CM_DU, "phan_tich": [{"id": "chinh", "trang_thai": "DA_CHAY"}, {"id": "nhay", "trang_thai": "LOI"}]},
     "chạy LỖI"),
])
def test_auto13_chua_chay_tron(tmp_path, monkeypatch, k, cm, cum):
    _dt13(monkeypatch, k=k)
    _cm(tmp_path, cm)
    g = _Ghi()
    assert G6Q._cham_chay_tron_sap(tmp_path, g, READY, co_ket_qua=True) == DRAFT
    assert g.ket[0]["pass"] is False and g.ket[0]["blocking"] is False and cum in g.ket[0]["detail"]


def test_auto13_chua_tu_dong_khong_bao_gio_xong(tmp_path, monkeypatch):
    _dt13(monkeypatch, k={"loi": [], "duyet": "DA_DUYET", "dau": "abc",
                          "phan_tich": [{"id": "chinh", "vai": "chinh", "chua_tu_dong": True}]})
    _cm(tmp_path, {**CM_DU, "phan_tich": [{"id": "chinh", "trang_thai": "DA_CHAY"}]})
    g = _Ghi()
    assert G6Q._cham_chay_tron_sap(tmp_path, g, READY, co_ket_qua=True) == DRAFT
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, False)
    assert "chờ thống kê viên làm tay" in g.ket[0]["detail"]


# ───────────────────────────── bộ chấm con G6-AUTO-17 ─────────────────────────────
@pytest.mark.parametrize("bn,tt_ra", [((True, False, "khớp"), READY), ((None, False, "chưa có biên nhận"), DRAFT),
                                       ((False, True, "lệch cùng mã"), DRAFT)])
def test_auto17_phan_theo_bien_nhan(tmp_path, monkeypatch, bn, tt_ra):
    import tai_chay_g6 as TC

    monkeypatch.setattr(TC, "cham_bien_nhan", lambda _t: bn)
    g = _Ghi()
    assert G6Q._cham_tai_chay(tmp_path, g, READY) == tt_ra
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (bn[0], bn[1])


# ───────────────────────────── bộ chấm con G6-AUTO-16 ─────────────────────────────
def test_auto16_cac_nhanh(tmp_path, monkeypatch):
    import chay_sap_g6 as CS6

    g = _Ghi()
    assert G6Q._cham_da_so_sanh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is None and "chưa có chỉ mục" in g.ket[-1]["detail"]
    _cm(tmp_path, CM_DU)
    assert G6Q._cham_da_so_sanh(tmp_path, g, READY, None) == DRAFT
    assert g.ket[-1]["pass"] is None and "hợp đồng SAP" in g.ket[-1]["detail"]

    def no(_d):
        raise ValueError("x")
    monkeypatch.setattr(CS6, "doc_dac_ta", no)
    assert G6Q._cham_da_so_sanh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is None and "không đọc được" in g.ket[-1]["detail"]
    monkeypatch.setattr(CS6, "doc_dac_ta", lambda _d: {"phan_tich": [{"id": "a"}, "rác"]})
    _cm(tmp_path, "[1]")
    assert G6Q._cham_da_so_sanh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is None and "không phải đối tượng" in g.ket[-1]["detail"]
    _cm(tmp_path, CM_DU)
    nhan = {}

    def cham(dss, ds, cm, alpha):
        nhan.update(ds=ds, alpha=alpha)
        return nhan.get("ra", (True, "khớp"))
    monkeypatch.setattr(CS6, "cham_da_so_sanh", cham)
    monkeypatch.setattr(CS6, "dss_hop_dong", lambda _hd: {})
    hd = {"noi_dung": {"gia_thuyet": {"alpha": 0.05}}}
    assert G6Q._cham_da_so_sanh(tmp_path, g, READY, hd) == READY
    assert g.ket[-1]["pass"] is True and nhan["alpha"] == 0.05 and nhan["ds"] == [{"id": "a"}]
    nhan["ra"] = (False, "p thô")
    assert G6Q._cham_da_so_sanh(tmp_path, g, READY, hd) == DRAFT
    assert g.ket[-1]["pass"] is False and g.ket[-1]["blocking"] is True
    nhan["ra"] = (None, "§8 chưa đọc được")
    assert G6Q._cham_da_so_sanh(tmp_path, g, READY, hd) == DRAFT
    assert g.ket[-1]["blocking"] is False


# ───────────────────────────── bộ chấm con G6-AUTO-15 ─────────────────────────────
def test_auto15_cac_nhanh(tmp_path, monkeypatch):
    import gia_dinh_mo_hinh as GD

    g = _Ghi()
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is None and "chưa có chỉ mục" in g.ket[-1]["detail"]
    _cm(tmp_path, {"phan_tich": [], "gia_dinh": {"x": 1}})
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, None) == DRAFT
    assert g.ket[-1]["pass"] is None and "hợp đồng SAP" in g.ket[-1]["detail"]
    _cm(tmp_path, "{hỏng")
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is None and "không đọc được chỉ mục" in g.ket[-1]["detail"]
    _cm(tmp_path, "[1]")
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is None and "chỉ mục không phải đối tượng" in g.ket[-1]["detail"]
    _cm(tmp_path, {"phan_tich": [], "gia_dinh": {"x": 1}})
    monkeypatch.setattr(GD, "chinh_dinh_tinh", lambda _pt: False)
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is None and "phân tích chính chưa chạy" in g.ket[-1]["detail"]
    tom = tmp_path / "G6_analysis_summary.json"
    tom.write_text("{hỏng", encoding="utf-8", newline="\n")
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is None and "không đọc được G6_analysis_summary" in g.ket[-1]["detail"]
    tom.write_text("[1]", encoding="utf-8", newline="\n")
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is None and "không phải đối tượng JSON — chưa đo được giả định" in g.ket[-1]["detail"]
    tom.write_text(json.dumps({"multivariate": {"model": "logistic"}}), encoding="utf-8", newline="\n")
    nhan = {}

    def cham(ghi, t, hd, dinh_tinh=False):
        nhan.update(ghi=ghi, tom=t, dinh_tinh=dinh_tinh)
        return nhan.get("ra", (True, "giả định đạt"))
    monkeypatch.setattr(GD, "cham", cham)
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, {"noi_dung": {}}) == READY
    assert g.ket[-1]["pass"] is True and nhan["ghi"] == {"x": 1} and nhan["tom"] == {"multivariate":
                                                                                       {"model": "logistic"}}
    nhan["ra"] = (False, "vi phạm")
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, {"noi_dung": {}}) == DRAFT
    assert g.ket[-1]["pass"] is False and g.ket[-1]["blocking"] is True
    tom.unlink()
    monkeypatch.setattr(GD, "chinh_dinh_tinh", lambda _pt: True)
    nhan["ra"] = (True, "định tính")
    assert G6Q._cham_gia_dinh(tmp_path, g, READY, {"noi_dung": {}}) == READY
    assert nhan["tom"] is None and nhan["dinh_tinh"] is True


# ───────────────────────────── bộ chấm con G6-AUTO-14 ─────────────────────────────
def _nguon_goc(tmp_path: Path, sha_tom: str | None = "dung", sha_man_luc_chay: str | None = None) -> str:
    import hashlib

    du_lieu = tmp_path / "du_lieu_khoa.csv"
    du_lieu.write_text("a,b\n1,2\n", encoding="utf-8", newline="\n")
    sha = hashlib.sha256(du_lieu.read_bytes()).hexdigest()
    (tmp_path / "DATA_LOCK_manifest.json").write_text(json.dumps({
        "status": "LOCKED_FOR_ANALYSIS", "sha256": sha, "locked_dataset_path": "du_lieu_khoa.csv"}),
        encoding="utf-8", newline="\n")
    if sha_tom is not None:
        dl = {"sha256_do_luc_chay": sha if sha_tom == "dung" else sha_tom}
        if sha_man_luc_chay:
            dl["sha256"] = sha_man_luc_chay
        (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({"data_lock": dl}),
                                                           encoding="utf-8", newline="\n")
    return sha


def test_auto14_chua_co_ket_qua(tmp_path):
    g = _Ghi()
    assert G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY) == READY and g.ket[0]["pass"] is None


def test_auto14_khop_ba_ben(tmp_path):
    sha = _nguon_goc(tmp_path)
    _cm(tmp_path, {"du_lieu_khoa": {"sha256": sha}})
    g = _Ghi()
    assert G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY) == READY
    assert g.ket[0]["pass"] is True and "+ chỉ mục chạy SAP" in g.ket[0]["detail"]


def test_auto14_manifest_chua_khoa_chan(tmp_path):
    _nguon_goc(tmp_path)
    (tmp_path / "DATA_LOCK_manifest.json").write_text(json.dumps({"status": "DRAFT", "sha256": "0" * 64}),
                                                      encoding="utf-8", newline="\n")
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, True)
    (tmp_path / "DATA_LOCK_manifest.json").write_text(json.dumps({"status": "LOCKED_FOR_ANALYSIS", "sha256": "abc"}),
                                                      encoding="utf-8", newline="\n")
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert g.ket[0]["pass"] is False and "LOCKED_FOR_ANALYSIS" in g.ket[0]["detail"]


def test_auto14_manifest_ghim_duong_khac_trong_study_meta(tmp_path):
    sha = _nguon_goc(tmp_path)
    (tmp_path / "khoa").mkdir()
    (tmp_path / "DATA_LOCK_manifest.json").rename(tmp_path / "khoa" / "m.json")
    (tmp_path / "study_meta.json").write_text(json.dumps({"real_data_lock": {"manifest": "khoa/m.json"}}),
                                              encoding="utf-8", newline="\n")
    p, man = G6Q._manifest_khoa(tmp_path)
    assert p == tmp_path / "khoa" / "m.json" and man["sha256"] == sha


def test_auto14_tep_khoa_mat_hoac_doi_chan(tmp_path):
    _nguon_goc(tmp_path)
    (tmp_path / "du_lieu_khoa.csv").write_text("a,b\n9,9\n", encoding="utf-8", newline="\n")
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, True) and "KHÁC manifest" in g.ket[0]["detail"]
    (tmp_path / "du_lieu_khoa.csv").unlink()
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, True) and "tệp không còn" in g.ket[0]["detail"]


def test_auto14_lech_thieu_hong(tmp_path):
    _nguon_goc(tmp_path, sha_tom="f" * 64)
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert g.ket[0]["pass"] is False and g.ket[0]["blocking"] is True and "LỆCH" in g.ket[0]["detail"]
    _nguon_goc(tmp_path, sha_tom="")
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, True) and "THIẾU sha256" in g.ket[0]["detail"]
    sha = _nguon_goc(tmp_path, sha_man_luc_chay="e" * 64)
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, True) and "LỆCH" in g.ket[0]["detail"]
    _nguon_goc(tmp_path)
    _cm(tmp_path, {"du_lieu_khoa": {"sha256": "d" * 64}})
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert "G6_SAP_ket_qua.json" in g.ket[0]["detail"] and (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, True)
    _cm(tmp_path, {"du_lieu_khoa": {}})
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, True) and "THIẾU" in g.ket[0]["detail"]
    _cm(tmp_path, {"du_lieu_khoa": {"sha256": sha}})
    (tmp_path / "G6_analysis_summary.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    g = _Ghi()
    assert G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY) == DRAFT
    assert g.ket[0]["pass"] is None and "không đọc được" in g.ket[0]["detail"]
    _cm(tmp_path, "{hỏng")
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({"data_lock": {"sha256_do_luc_chay": sha}}),
                                                       encoding="utf-8", newline="\n")
    g = _Ghi()
    assert G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY) == DRAFT


def test_auto14_chi_co_chi_muc_van_doi_chieu(tmp_path):
    _nguon_goc(tmp_path, sha_tom=None)
    _cm(tmp_path, {"du_lieu_khoa": {"sha256": "d" * 64}})
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, True)
    assert "LỆCH ở G6_SAP_ket_qua.json" in g.ket[0]["detail"]


def test_auto14_duong_dan_tuyet_doi_cua_tep_khoa(tmp_path):
    sha = _nguon_goc(tmp_path)
    khac = tmp_path / "noi_khac"
    khac.mkdir()
    (tmp_path / "du_lieu_khoa.csv").rename(khac / "khoa.csv")
    (tmp_path / "DATA_LOCK_manifest.json").write_text(json.dumps({
        "status": "LOCKED_FOR_ANALYSIS", "sha256": sha, "locked_dataset_path": str(khac / "khoa.csv")}),
        encoding="utf-8", newline="\n")
    g = _Ghi()
    assert G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY) == READY and g.ket[0]["pass"] is True


def test_auto14_tom_tat_duong_r_dung_khoa_rieng(tmp_path):
    sha = _nguon_goc(tmp_path, sha_tom=None)
    p = tmp_path / "06_phan_tich_R" / "output"
    p.mkdir(parents=True)
    (p / "G6_analysis_summary.json").write_text(json.dumps({"locked_data_sha256": sha}), encoding="utf-8", newline="\n")
    g = _Ghi()
    assert G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY) == READY and g.ket[0]["pass"] is True
    (p / "G6_analysis_summary.json").write_text(json.dumps({"data_lock": {"sha256_do_luc_chay": sha}}),
                                                encoding="utf-8", newline="\n")
    g = _Ghi()
    G6Q._cham_nguon_goc_du_lieu(tmp_path, g, READY)
    assert (g.ket[0]["pass"], g.ket[0]["blocking"]) == (False, True)


# ───────────────────────────── bộ chấm con G6-AUTO-12 ─────────────────────────────
def test_auto12_cac_nhanh(tmp_path, monkeypatch):
    import dien_giai_ket_qua as DG
    import skill_standards as SK

    g = _Ghi()
    assert G6Q._cham_dien_giai(STUDY, tmp_path, g, READY) == READY
    assert g.ket[-1]["pass"] is None and "chưa có" in g.ket[-1]["detail"]
    DG.duong_dan(STUDY, tmp_path).write_text("# diễn giải", encoding="utf-8", newline="\n")

    def no(_t):
        raise RuntimeError("x")
    monkeypatch.setattr(SK, "dac_ta_thiet_ke", no)
    assert G6Q._cham_dien_giai(STUDY, tmp_path, g, READY) == READY
    assert g.ket[-1]["pass"] is None and "không suy được thiết kế" in g.ket[-1]["detail"]
    tk = {"design_code": None}
    monkeypatch.setattr(SK, "dac_ta_thiet_ke", lambda _t: tk)
    loi = ["không xác định được thiết kế đã chốt"]
    monkeypatch.setattr(DG, "kiem", lambda *_a: list(loi))
    assert G6Q._cham_dien_giai(STUDY, tmp_path, g, READY) == READY
    assert g.ket[-1]["pass"] is None and "chưa đo được trọn" in g.ket[-1]["detail"]
    tk["design_code"] = "rct"
    loi[:] = []
    assert G6Q._cham_dien_giai(STUDY, tmp_path, g, READY) == READY
    assert g.ket[-1]["pass"] is True and "thiết kế rct" in g.ket[-1]["detail"]
    loi[:] = ["số liệu: KTC lệch tệp"]
    assert G6Q._cham_dien_giai(STUDY, tmp_path, g, READY) == DRAFT
    assert (g.ket[-1]["pass"], g.ket[-1]["blocking"]) == (False, False)
    loi[:] = ["văn phong: «chứng minh»"]
    assert G6Q._cham_dien_giai(STUDY, tmp_path, g, READY) == DRAFT
    assert (g.ket[-1]["pass"], g.ket[-1]["blocking"]) == (False, True)
    tk["design_code"] = None
    loi[:] = ["không xác định được thiết kế đã chốt", "số liệu: x"]
    assert G6Q._cham_dien_giai(STUDY, tmp_path, g, READY) == DRAFT
    assert "không xác định" not in g.ket[-1]["detail"]


# ───────────────────────────── bảng họ mô hình của script ─────────────────────────────
@pytest.mark.parametrize("dong,ho", [
    ("fit <- coxph(Surv(t, e) ~ x)", "cox"), ("polr(y ~ x)", "ordinal"), ("glm(y ~ x, family = poisson)", "poisson"),
    ("clogit(y ~ x + strata(bo))", "logistic_dk"), ("glm(y ~ x, family = binomial)", "logistic"),
    ("prop.test(c(1, 2), c(10, 10))", "risk_diff"), ("lm(y ~ x)", "linear"), ("metagen(TE, seTE)", "meta"),
    ("roc(y, p)", "roc"), ("BinomCI(5, 10)", "proportion"), ("t.test(a, b, paired = TRUE)", "paired"),
    ("glm.nb(y ~ x)", "nhi_thuc_am"), ("lmer(y ~ x + (1 | id))", "do_lap"), ("finegray(Surv(t, e) ~ .)", "canh_tranh"),
    ("weightit(t ~ x)", "diem_xu_huong"), ("bland.altman.plot(a, b)", "dong_thuan"), ("mot_nhanh(x)", "mot_nhanh"),
    ("estimate_pls(d)", "pls_sem"), ("gls(y ~ t, correlation = corAR1())", "its"),
])
def test_ho_mo_hinh_script(dong, ho):
    assert G6Q._ho_mo_hinh_script(dong)[0] == ho


def test_ho_mo_hinh_script_vi_tri_som_nhat_thang():
    assert G6Q._ho_mo_hinh_script("lm(y ~ x)\nglm(y ~ x, family = binomial)") == ["linear", "logistic"]
    assert G6Q._ho_mo_hinh_script("x <- 1") == []


def test_dau_van_tay_doi_khi_script_doi(dt):
    d1 = G6Q.dau_van_tay_script(dt.out, STUDY)
    dt.ghi("scripts/03_analysis.R", PHAN_TICH_R + "# sửa\n")
    assert G6Q.dau_van_tay_script(dt.out, STUDY) != d1
    dt.ghi("scripts/ghi_chu.txt", "không phải script")
    d2 = G6Q.dau_van_tay_script(dt.out, STUDY)
    dt.ghi("scripts/ghi_chu.txt", "đổi")
    assert G6Q.dau_van_tay_script(dt.out, STUDY) == d2


def test_tom_tat_moc_noi_tai_lech_khong_muon_moc_tep_khac(dt):
    """Không suy mốc của tệp không có mốc nội tại từ tóm tắt cùng tiền tố (AUTO-06 v2)."""
    _kq_json(dt, "2026-02-01T00:00:00")
    p = dt.ghi("G6_table2_main_outcome.txt", "bảng 2")
    cu = (datetime.fromisoformat("2026-01-01T00:00:00") - timedelta(days=30)).timestamp()
    os.utime(p, (cu, cu))
    assert "G6_table2_main_outcome.txt" in dung(dt.cham(), "G6-AUTO-06", False, True)["detail"]


# ───────────────────────────── ◌ G6-AUTO-12 không bao giờ thành «đạt» ở tầng khoá ─────────────────────────────
def test_dien_giai_chua_do_duoc_la_viec_agent_con_no_o_tang_trach_nhiem(dt, monkeypatch):
    """Khoá hệ G6 — rủi ro (a) đã đo: bộ chấm cho PASS_G6_SCRIPTS_CONFIRMED khi G6-AUTO-12 ◌ (chưa có bản diễn
    giải G6.5) — có chủ ý, vì script/kết quả là khâu đã xong. Nhưng KHOÁ đề tài (so_khoa chup → chuan_khoa → trục
    ba_truc → nguyen_tac_cong.trinh_ky) đọc tiêu chí qua hoi_dong_cong: ◌ ⇒ REVIEW ⇒ nhiệm vụ G6-T3 của agent
    dien-giai-ket-qua ⇒ AGENT_CON_VIEC ⇒ không trình, không khoá. Test ghim chuỗi đó để một lần sửa bảng phân công
    hay bộ đọc tiêu chí không âm thầm cho G6 khoá thiếu diễn giải (tệp G6_DIEN_GIAI_* thuộc nội dung khoá G6)."""
    import hoi_dong_cong as HD  # noqa: PLC0415

    def _chua_co_dien_giai(_study, _thu_muc, add, trang_thai):
        add("G6-AUTO-12", None, "chưa có G6_DIEN_GIAI — diễn giải chưa đo được")
        return trang_thai

    monkeypatch.setattr(G6Q, "_cham_dien_giai", _chua_co_dien_giai)
    bao = dt.cham()
    assert bao["status"] == PASS and ck(bao, "G6-AUTO-12")["pass"] is None
    hang = {r["id"]: r for r in HD.hang_tieu_chi(bao)}
    assert hang["G6-AUTO-12"]["status"] == "REVIEW"
    pc = HD.phan_cong("G6", "G6-AUTO-12", "rct")
    assert pc == {"loai": "agent", "nhiem_vu": "G6-T3", "agent": "dien-giai-ket-qua"}
