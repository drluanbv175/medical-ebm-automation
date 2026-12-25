"""Khoá hệ G5 (08/12/2026) — mỗi DÒNG QUYẾT ĐỊNH của bộ chấm G5 có một test bắt (sổ đột biến G5M-*).

Đo đột biến 08/12/2026: 52 dòng quyết định của `g5_quality_gate.py` / `run_g5_auto.py` sống sót qua TRỌN 31 tệp test G5
(đổi PASS/BLOCK, bỏ một vế điều kiện, nới tập miễn trừ… mà không test nào đỏ). Tệp này nhắm đúng từng dòng:
- nhóm A: đọc từ điển REDCap (cột lõi, tên trùng, miễn quét tên định danh chỉ cho trường phân loại có mã);
- nhóm B: chấm trên bộ công cụ G5 chưa có dữ liệu (AUTO-01/02/03/04/05/05b/07b/11/12/13, HUMAN-01, mã thoát);
- nhóm C: chấm trên đề tài tổng hợp ĐÃ KHOÁ (dựng một lần, chép sang thư mục từng test) — làm hỏng ĐÚNG một vế của
  AUTO-06/07/08/09 thì tiêu chí đó phải BLOCK;
- nhóm D: guardrail R1–R7 của run_g5_auto và chuỗi trạng thái ghi vào checkpoint.
Dữ liệu tổng hợp, không PII thật, không gọi mạng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cong_song as CS  # noqa: E402
import g5_quality_gate as G5Q  # noqa: E402
import gate_contract as GC  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import run_g5_auto as G5A  # noqa: E402

from tests.g5_test_helpers import prepare_locked_g5_study, write_g5_toolkit  # noqa: E402

DAU_TU_DIEN = ('Variable / Field Name,Form Name,Section Header,Field Type,Field Label,"Choices, Calculations, OR '
               'Slider Labels",Field Note,Text Validation Type OR Show Slider Number,Text Validation Min,'
               'Text Validation Max,'
               'Identifier?,Branching Logic (Show field only if...),Required Field?,Custom Alignment,Question Number '
               '(surveys only),Matrix Group Name,Matrix Ranking?,Field Annotation')
BAM_SAI = "0" * 64


def _dong(ten: str, loai: str = "text", nhan: str = "") -> str:
    return f"{ten},research,,{loai},{nhan or ten},,,,,,,,y,,,,,"


def _cham(out: Path, root: Path) -> dict:
    CS.xoa_dem()
    return G5Q.evaluate_study(out.name, out, repo_root=root, write=False)


def _tc(report: dict, ma: str) -> dict:
    return next(c for c in report["automatic_criteria"] if c["id"] == ma)


def _mo_ghi(path: Path) -> None:
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def _sua_json(path: Path, sua) -> None:
    _mo_ghi(path)
    d = json.loads(path.read_text(encoding="utf-8"))
    sua(d)
    path.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def _ghi_json(path: Path, d: dict) -> None:
    path.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


# ── nhóm A — đọc từ điển REDCap ─────────────────────────────────────────────────────────────────────────────────────

def _tu_dien(tmp_path: Path, dau: str, *dong: str) -> dict:
    p = tmp_path / "tu_dien.csv"
    p.write_text("\n".join((dau, *dong)) + "\n", encoding="utf-8", newline="\n")
    return G5Q._read_redcap_dictionary(p)


def test_a_tu_dien_thieu_cot_loi_la_loi(tmp_path):
    dau = DAU_TU_DIEN.replace("Form Name,", "")
    kq = _tu_dien(tmp_path, dau, "record_id,,text,record_id,,,,,,,,y,,,,,")
    assert any(x.startswith("missing_core_headers:") and "form_name" in x for x in kq["issues"]), kq["issues"]


def test_a_tu_dien_ten_bien_trung_la_loi(tmp_path):
    kq = _tu_dien(tmp_path, DAU_TU_DIEN, _dong("record_id"), _dong("age"), _dong("age"))
    assert any(x.startswith("duplicate_variable_names:") and "age" in x for x in kq["issues"]), kq["issues"]


def test_a_tu_dien_chi_truong_phan_loai_duoc_mien_quet_ten_dinh_danh(tmp_path):
    assert G5Q._la_ten_bien_dinh_danh("ho_ten"), "tiền đề: «ho_ten» là tên biến định danh"
    phan_loai = _tu_dien(tmp_path, DAU_TU_DIEN, _dong("record_id"), _dong("ho_ten", "radio"))
    assert not any(x.startswith("direct_identifier_fields") for x in phan_loai["issues"]), phan_loai["issues"]
    van_ban = _tu_dien(tmp_path, DAU_TU_DIEN, _dong("record_id"), _dong("ho_ten", "text"))
    assert any(x.startswith("direct_identifier_fields") and "ho_ten" in x for x in van_ban["issues"]), van_ban


# ── nhóm B — bộ công cụ G5, chưa có dữ liệu thật ────────────────────────────────────────────────────────────────────

@pytest.fixture()
def bo_cong_cu(tmp_path):
    out = tmp_path / "exports" / "S-TK"
    write_g5_toolkit("S-TK", out)
    return out


def _co_du_lieu(out: Path) -> None:
    _ghi_json(out / "DATA_CLEANING_report.json", {"status": "GIA_LAP_CO_DU_LIEU"})


def test_b_auto01_thieu_mot_script_la_block(bo_cong_cu, tmp_path):
    (bo_cong_cu / "scripts" / "data_quality_report.py").unlink()
    r = _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-01")
    assert r["status"] == "BLOCK" and "quality_script=False" in r["evidence"], r


def test_b_auto02_loi_cau_truc_la_block_ca_khi_chua_co_du_lieu(bo_cong_cu, tmp_path):
    p = bo_cong_cu / "G5_REDCap_dictionary_S-TK.csv"
    dong = p.read_text(encoding="utf-8").splitlines()
    p.write_text("\n".join(dong + [dong[1]]) + "\n", encoding="utf-8", newline="\n")
    r = _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-02")
    assert r["status"] == "BLOCK" and "duplicate_variable_names" in r["evidence"], r


def test_b_auto02_o_trong_tu_dien_review_khi_chua_co_block_khi_da_co_du_lieu(bo_cong_cu, tmp_path):
    p = bo_cong_cu / "G5_REDCap_dictionary_S-TK.csv"
    dong = p.read_text(encoding="utf-8").splitlines()
    dong[1] = dong[1].replace("record_id,research,,text,Mã bản ghi,", "record_id,research,,text,[CẦN NHÃN],", 1)
    p.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-02")["status"] == "REVIEW"
    _co_du_lieu(bo_cong_cu)
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-02")["status"] == "BLOCK"


def test_b_auto03_thieu_nhan_bao_dung_la_thieu_nhan(bo_cong_cu, tmp_path):
    p = bo_cong_cu / "G5_A6_DATA_MGMT_S-TK.md"
    giu = [ln for ln in p.read_text(encoding="utf-8").splitlines() if "phân quyền" not in ln.casefold()]
    p.write_text("\n".join(giu) + "\n", encoding="utf-8", newline="\n")
    r = _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-03")
    assert r["status"] == "BLOCK" and r["evidence"].startswith("thiếu nhãn:") and "PHÂN QUYỀN" in r["evidence"], r


def test_b_auto03_than_muc_rong_la_block(bo_cong_cu, tmp_path):
    p = bo_cong_cu / "G5_A6_DATA_MGMT_S-TK.md"
    dong = p.read_text(encoding="utf-8").splitlines()
    i = next(k for k, ln in enumerate(dong) if ln.startswith("## AUDIT TRAIL"))
    j = next(k for k in range(i + 1, len(dong)) if dong[k].startswith("## "))
    p.write_text("\n".join(dong[: i + 1] + dong[j:]) + "\n", encoding="utf-8", newline="\n")
    r = _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-03")
    assert r["status"] == "BLOCK" and "AUDIT TRAIL" in r["evidence"], r


def test_b_auto03_dmp_cu_hon_tu_dien_la_review(bo_cong_cu, tmp_path):
    p = bo_cong_cu / "G5_A6_DATA_MGMT_S-TK.md"
    goc = p.read_text(encoding="utf-8")
    assert "DMP cũ hơn từ điển" not in _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-03")["evidence"]
    dau = "## LUẬT KIỂM TRA DỮ LIỆU\n"
    assert goc.count(dau) == 1
    p.write_text(goc.replace(dau, dau + "\n| `bien_da_bo` | text | — | Nhãn | — |\n"), encoding="utf-8", newline="\n")
    r = _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-03")
    assert r["status"] == "REVIEW" and r["evidence"].startswith("DMP cũ hơn từ điển:") and "bien_da_bo" in r["evidence"]


def test_b_auto04_ho_so_van_hanh_hong_review_khi_chua_co_block_khi_da_co_du_lieu(bo_cong_cu, tmp_path):
    _sua_json(bo_cong_cu / G5Q.OPERATIONAL_READINESS_JSON, lambda d: d.update(status="DRAFT"))
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-04")["status"] == "REVIEW"
    _co_du_lieu(bo_cong_cu)
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-04")["status"] == "BLOCK"


@pytest.fixture()
def khau_truoc(monkeypatch):
    """G2/G4 coi như đạt trừ vế test chỉ định — để mỗi test làm hỏng ĐÚNG một vế của G5-AUTO-05."""
    hong: set = set()
    goc = GC.ledger_approved
    monkeypatch.setattr(G5Q, "_status_is_locked", lambda *_a, **_k: True)
    monkeypatch.setattr(GC, "ledger_approved",
                        lambda gate, *a, **k: False if f"so_cai_{gate}" in hong else (True if gate == "G2" else
                                                                                        goc(gate, *a, **k)))
    monkeypatch.setattr(GC, "g2_quality_contract_satisfied", lambda *_a, **_k: "hop_dong_G2" not in hong)
    monkeypatch.setattr(GC, "g4_quality_contract_satisfied", lambda *_a, **_k: "hop_dong_G4" not in hong)
    return hong


def test_b_auto05_tien_de_dat_thi_pass(bo_cong_cu, tmp_path, khau_truoc):
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-05")["status"] == "PASS"


@pytest.mark.parametrize("ve", ["so_cai_G2", "hop_dong_G2", "hop_dong_G4"])
def test_b_auto05_moi_ve_g2_g4_deu_bat_buoc(bo_cong_cu, tmp_path, khau_truoc, ve):
    khau_truoc.add(ve)
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-05")["status"] == "REVIEW"
    _co_du_lieu(bo_cong_cu)
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-05")["status"] == "BLOCK"


def test_b_auto05b_khong_doc_duoc_moc_nap_la_review(bo_cong_cu, tmp_path):
    _ghi_json(bo_cong_cu / "DATA_INTAKE_manifest.json", {"status": "x", "imported_at": "khong-phai-ngay"})
    r = _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-05b")
    assert r["status"] == "REVIEW" and "mốc nạp" in r["evidence"], r


def test_b_auto07b_co_du_lieu_ma_khong_doc_duoc_header_khong_bao_gio_pass(bo_cong_cu, tmp_path):
    _ghi_json(bo_cong_cu / "DATA_INTAKE_manifest.json", {"status": "x"})
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-07b")["status"] == "REVIEW"
    _co_du_lieu(bo_cong_cu)
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-07b")["status"] == "BLOCK"


def _truc(ma: str, muc: str) -> dict:
    return {"ma": ma, "ten": ma, "muc": muc, "ghi_chu": "giả lập"}


@pytest.mark.parametrize(("bien", "cong_cu", "ky_vong"), [
    (NQ.MUC_KHOP, NQ.MUC_KHOP, "PASS"),
    (NQ.MUC_KHOP, NQ.MUC_LECH_CUNG, "BLOCK"),
    (NQ.MUC_LECH_CUNG, NQ.MUC_LECH_MEM, "BLOCK"),
    (NQ.MUC_KHOP, "chua_du_de_so", "REVIEW"),
    (NQ.MUC_LECH_MEM, NQ.MUC_KHOP, "PASS"),   # lệch mềm trục biến (biến phái sinh) không làm sai mẫu nhập
    (NQ.MUC_KHOP, NQ.MUC_LECH_MEM, "REVIEW"),  # lệch mềm trục CÔNG CỤ thì không được bỏ qua
])
def test_b_auto11_ba_muc_theo_hai_truc(bo_cong_cu, tmp_path, monkeypatch, bien, cong_cu, ky_vong):
    monkeypatch.setattr(NQ, "_tu_dien", lambda *_a, **_k: {})
    monkeypatch.setattr(NQ, "_truc_bien_de_cuong", lambda *_a, **_k: _truc("bien_de_cuong", bien))
    monkeypatch.setattr(NQ, "_truc_cong_cu", lambda *_a, **_k: _truc("cong_cu", cong_cu))
    assert _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-11")["status"] == ky_vong


def test_b_auto11_khong_do_duoc_khong_phai_dat(bo_cong_cu, tmp_path, monkeypatch):
    def _hong(*_a, **_k):
        raise RuntimeError("giả lập hỏng")
    monkeypatch.setattr(NQ, "_tu_dien", _hong)
    r = _tc(_cham(bo_cong_cu, tmp_path), "G5-AUTO-11")
    assert r["status"] == "REVIEW" and "không đo được" in r["evidence"], r


def _ma_tran_dat(*_a, **_k) -> dict:
    return {"trang_thai": MT.TRANG_THAI_DAT, "loi": [], "tom_tat": {"so_dong": 3, "so_muc_tieu": 1}}


def test_b_auto12_tu_dien_tu_bo_mau_chung_la_review(bo_cong_cu, monkeypatch):
    monkeypatch.setattr(MT, "kiem", _ma_tran_dat)
    tu_dien = bo_cong_cu / "G5_REDCap_dictionary_S-TK.csv"
    dat = G5Q._tieu_chi_tu_dien_ma_tran("S-TK", bo_cong_cu, {"specialty": "bo_bien_rieng"}, tu_dien, {})
    assert dat["status"] == "PASS", dat
    r = G5Q._tieu_chi_tu_dien_ma_tran("S-TK", bo_cong_cu, {"specialty": "noi_tiet"}, tu_dien, {})
    assert r["status"] == "REVIEW" and "BỘ MẪU CHUNG" in r["evidence"], r


def test_b_auto12_ma_tran_chua_dat_la_review(bo_cong_cu, monkeypatch):
    monkeypatch.setattr(MT, "kiem", lambda *_a, **_k: {"trang_thai": "CHUA_DAT", "loi": [{"noi_dung": "thiếu biến X"}],
                                                        "tom_tat": {"so_dong": 0, "so_muc_tieu": 0}})
    r = G5Q._tieu_chi_tu_dien_ma_tran("S-TK", bo_cong_cu, {"specialty": "bo_bien_rieng"},
                                      bo_cong_cu / "G5_REDCap_dictionary_S-TK.csv", {})
    assert r["status"] == "REVIEW" and "thiếu biến X" in r["evidence"], r


def test_b_auto13_phieu_lech_ho_so_hoi_dong_la_review(bo_cong_cu, monkeypatch):
    monkeypatch.setattr(MT, "kiem_phieu_hoi_dong",
                        lambda *_a, **_k: {"trang_thai": "LECH", "loi": ["mã Q9 không có trong phiếu đã nộp"]})
    r = G5Q._tieu_chi_phieu_hoi_dong("S-TK", bo_cong_cu, {})
    assert r["status"] == "REVIEW" and "Q9" in r["evidence"], r


def test_b_human01_chua_ky_so_cai_la_review(bo_cong_cu, tmp_path):
    r = _tc(_cham(bo_cong_cu, tmp_path), "G5-HUMAN-01")
    assert r["status"] == "REVIEW" and "approval_ledger_G5=False" in r["evidence"], r


@pytest.mark.parametrize(("trang_thai", "ma"), [(G5Q.STATUS_BLOCKED, GC.EXIT_GUARDRAIL_FAIL), (G5Q.STATUS_READY, 0)])
def test_b_main_bi_chan_tra_ma_thoat_loi(monkeypatch, capsys, trang_thai, ma):
    monkeypatch.setattr(G5Q, "evaluate_study", lambda *_a, **_k: {"status": trang_thai})
    monkeypatch.setattr(sys, "argv", ["g5_quality_gate.py", "--study", "S-MAIN", "--no-write"])
    assert G5Q.main() == ma
    assert trang_thai in capsys.readouterr().out


# ── nhóm C — đề tài tổng hợp ĐÃ KHOÁ (chưa ký G5) ───────────────────────────────────────────────────────────────────

NEN = "PYTEST-G5-DONG-QD"


@pytest.fixture(scope="module")
def nen_da_khoa(tmp_path_factory):
    """Dựng MỘT lần: G0→G4 đã ký + nạp + làm sạch + khoá, chưa ký G5 (READY). Khoá ký giả cố định cho cả mô-đun."""
    goc = tmp_path_factory.mktemp("nen_g5_dong_qd")
    khoa = goc / "khoa_ky" / "gate_approval_key"
    khoa.parent.mkdir()
    khoa.write_text("pytest-g5-dong-quyet-dinh", encoding="utf-8", newline="\n")
    nguon = goc / "nguon.csv"
    nguon.write_text("record_id,age,sex,exposure_var,primary_outcome\nS001,45,F,0,0\nS002,52,M,1,1\n",
                     encoding="utf-8", newline="\n")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("EBM_GATE_KEY_PATH", str(khoa))
        prepare_locked_g5_study(NEN, nguon, exports_root=goc / "exports", repo_root=goc, approve_g5=False)
    return goc, khoa


@pytest.fixture()
def da_khoa(nen_da_khoa, tmp_path, monkeypatch):
    goc, khoa = nen_da_khoa
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(khoa))
    out = tmp_path / "exports" / NEN
    shutil.copytree(goc / "exports" / NEN, out, symlinks=True)
    return out


def _json(out: Path, ten: str) -> dict:
    return json.loads((out / ten).read_text(encoding="utf-8"))


def test_c_nen_da_khoa_dat_moi_tieu_chi_may(da_khoa, tmp_path):
    r = _cham(da_khoa, tmp_path)
    assert r["status"] == G5Q.STATUS_READY, [(c["id"], c["status"]) for c in r["automatic_criteria"]
                                              if c["status"] != "PASS"]


@pytest.mark.parametrize(("tep", "sua", "tieu_chi"), [
    ("DATA_INTAKE_manifest.json", lambda d: d.update(status="KHONG_SAN_SANG"), "G5-AUTO-06"),
    ("DATA_INTAKE_manifest.json", lambda d: d["pii_scan"].update(passed=False), "G5-AUTO-06"),
    ("DATA_INTAKE_manifest.json", lambda d: d.update(sha256=BAM_SAI), "G5-AUTO-06"),
    ("DATA_CLEANING_report.json", lambda d: d.update(ready_for_lock=False), "G5-AUTO-07"),
    ("DATA_CLEANING_report.json", lambda d: d.update(output_sha256=BAM_SAI), "G5-AUTO-07"),
    ("DATA_CLEANING_report.json", lambda d: d.update(source_sha256=BAM_SAI), "G5-AUTO-07"),
    ("DATA_CLEANING_report.json", lambda d: d.update(dictionary_sha256=BAM_SAI), "G5-AUTO-07"),
    ("DATA_CLEANING_report.json", lambda d: d.update(query_log_sha256=BAM_SAI), "G5-AUTO-08"),
    ("DATA_LOCK_manifest.json", lambda d: d.update(reviewer_role="METHODS_STATISTICS_REVIEWER"), "G5-AUTO-09"),
    ("DATA_LOCK_manifest.json", lambda d: d.update(quality_contract_version="G5-2025.0"), "G5-AUTO-09"),
    ("DATA_LOCK_manifest.json", lambda d: d.update(row_count=0), "G5-AUTO-09"),
    ("DATA_LOCK_manifest.json", lambda d: d["upstream_approvals"].update(G4=False), "G5-AUTO-09"),
    ("DATA_LOCK_manifest.json", lambda d: d.update(dmp_sha256=BAM_SAI), "G5-AUTO-09"),
    ("DATA_LOCK_manifest.json", lambda d: d.update(analysis_allowed=False), "G5-AUTO-09"),
    ("DATA_LOCK_manifest.json", lambda d: d.update(reviewer_ref="  "), "G5-AUTO-09"),
    ("G5_checkpoint.json", lambda d: d.update(dmp_sha256=BAM_SAI), "G5-AUTO-09"),
    ("G5_checkpoint.json", lambda d: d.update(locked_dataset_sha256=BAM_SAI), "G5-AUTO-09"),
], ids=["intake-status", "intake-pii", "intake-bam", "clean-ready", "clean-output", "clean-nguon", "clean-tu-dien",
        "query-bam", "lock-vai", "lock-phien-ban", "lock-so-dong", "lock-g4", "lock-dmp", "lock-phan-tich",
        "lock-revref", "cp-dmp", "cp-khoa"])
def test_c_hong_dung_mot_ve_thi_tieu_chi_do_block(da_khoa, tmp_path, tep, sua, tieu_chi):
    _sua_json(da_khoa / tep, sua)
    r = _tc(_cham(da_khoa, tmp_path), tieu_chi)
    assert r["status"] == "BLOCK", r


def test_c_ban_tho_mat_chi_doc_la_block(da_khoa, tmp_path):
    _mo_ghi(da_khoa / _json(da_khoa, "DATA_INTAKE_manifest.json")["raw_readonly_path"])
    r = _tc(_cham(da_khoa, tmp_path), "G5-AUTO-06")
    assert r["status"] == "BLOCK" and "readonly=False" in r["evidence"], r


def test_c_ban_khoa_mat_chi_doc_la_block(da_khoa, tmp_path):
    _mo_ghi(da_khoa / _json(da_khoa, "DATA_LOCK_manifest.json")["locked_dataset_path"])
    r = _tc(_cham(da_khoa, tmp_path), "G5-AUTO-09")
    assert r["status"] == "BLOCK" and "readonly=False" in r["evidence"], r


def test_c_ban_sach_khac_ban_khoa_la_block(da_khoa, tmp_path):
    p = da_khoa / _json(da_khoa, "DATA_CLEANING_report.json")["clean_dataset_path"]
    _mo_ghi(p)
    p.write_text(p.read_text(encoding="utf-8") + "S003,60,F,0,1\n", encoding="utf-8", newline="\n")
    assert _tc(_cham(da_khoa, tmp_path), "G5-AUTO-09")["status"] == "BLOCK"


@pytest.mark.parametrize("bao_cao", [{"rows": 3, "open": 1, "issues": []},
                                     {"rows": 3, "open": 0, "issues": ["thiếu cột người đóng"]}],
                         ids=["con-query-mo", "nhat-ky-loi"])
def test_c_nhat_ky_query_con_mo_hoac_loi_la_block(da_khoa, tmp_path, monkeypatch, bao_cao):
    monkeypatch.setattr(G5Q, "_query_log_report", lambda *_a, **_k: dict(bao_cao))
    assert _tc(_cham(da_khoa, tmp_path), "G5-AUTO-08")["status"] == "BLOCK"


# ── nhóm D — guardrail R1–R7 của run_g5_auto ────────────────────────────────────────────────────────────────────────

SACH = "DRAFT — PMID 12345678 [CẦN 1] [CẦN 2] [CẦN 3] [CẦN 4] [CẦN 5] — Cần bác sĩ kiểm chứng."


def _loi(artifact: str) -> list:
    return G5A.guardrail(artifact)[0]


def test_d_ban_sach_qua_ca_bay_luat():
    assert _loi(SACH) == []


@pytest.mark.parametrize(("sua", "luat"), [
    (lambda s: s.replace("PMID 12345678", "nguồn"), "R1"),
    (lambda s: s + " 0312345678", "R2"),
    (lambda s: s + " 0512345678", "R2"),
    (lambda s: s + " 0712345678", "R2"),
    (lambda s: s.replace("DRAFT", "BẢN"), "R4"),
    (lambda s: s.replace(" [CẦN 5]", ""), "R5"),
    (lambda s: s.replace("Cần bác sĩ kiểm chứng", "hết"), "R7"),
], ids=["R1-nguon", "R2-03", "R2-05", "R2-07", "R4-draft", "R5-bon-o", "R7-disclaimer"])
def test_d_moi_luat_bat_loi_cua_no(sua, luat):
    assert any(e.startswith(luat) for e in _loi(sua(SACH))), _loi(sua(SACH))


def test_d_trang_thai_guardrail_co_loi_khong_bao_gio_la_pass():
    assert G5A.trang_thai_guardrail([]) == "✅ PASS"
    co_loi = G5A.trang_thai_guardrail(["R1 🔴 Thiếu tham chiếu nguồn"])
    assert co_loi != "✅ PASS" and "1 LỖI" in co_loi
    assert G5Q._guardrail_ok({"guardrail": G5A.trang_thai_guardrail([])}) is True
    assert G5Q._guardrail_ok({"guardrail": co_loi}) is False
