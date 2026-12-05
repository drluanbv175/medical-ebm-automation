"""G6-AUTO-13 (SAP chạy TRỌN) + G6-AUTO-14 (nguồn gốc dữ liệu khoá) — phương án (b) của gói quyết định cổng G6.

Bác sĩ duyệt nguyên văn 05/12/2026: «Nâng cấp hệ thống với các đè xuất và thực hiện phướng án được khuyến nghị (vì
phương án đó được đưa ra dựa trên tất cả nguyên tắc hệ thống xây dựng và được cho là tốt nhất)» — gồm ánh xạ
G6-AUTO-13/14 vào NTC-G6-1 «Chạy đúng SAP đã khoá trên dữ liệu đã khoá».

Khoảng hở được vá (đo 05/12/2026, audit/DANH-GIA-CONG-G6-PHAN-TICH-THONG-KE_20261205.md):
- G6 không đọc chỉ mục `G6_SAP_ket_qua.json` ⇒ phân tích phụ/nhóm con/độ nhạy LỖI hay chưa chạy mà cổng vẫn PASS;
- cổng chỉ đọc mốc locked_at của manifest, không đối chiếu sha256 ⇒ kết quả sinh từ dữ liệu khác bản khoá vẫn PASS.
Dữ liệu giả, không PII; cổng G2/G4/G5 giả lập như test chay_sap_g6 sẵn có.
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
pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import kiem_khoa_phan_tich as KK  # noqa: E402

from tests.test_chay_sap_g6_20261114 import _dac_ta, _de_tai, _vao_tien_trinh  # noqa: E402

READY = "READY_FOR_STATISTICIAN_REVIEW"


def _thu(fn, *a, **k) -> tuple[list[dict], object]:
    """Gọi một hàm chấm con với bộ thu `add` — trả (các mục đã thêm, giá trị trả về)."""
    ket: list[dict] = []

    def add(ma, dat, chi_tiet, chan=False):
        ket.append({"id": ma, "pass": dat, "detail": chi_tiet, "blocking": chan})

    return ket, fn(*a, add, **k)


def _chay(tmp_path, monkeypatch, *, bo_lam_tay: bool = True, chi: str | None = None) -> Path:
    """Đề tài thử đã khoá dữ liệu + đặc tả đã duyệt, chạy SAP bằng ĐÚNG chay_sap_g6 (run_stats trong tiến trình)."""
    d = _de_tai(tmp_path)
    dt = _dac_ta(d)
    if bo_lam_tay:  # bỏ mục chờ làm tay ⇒ đặc tả máy chạy được trọn
        _dac_ta(d, phan_tich=[pt for pt in dt["phan_tich"] if not pt.get("chua_tu_dong")])
    _vao_tien_trinh(monkeypatch, tmp_path, d)
    with contextlib.redirect_stdout(io.StringIO()):
        CS.main(["chay", "--study", "SAP", "--khong-ve", *(["--chi", chi] if chi else [])])
    return d


def _13(d: Path, co_ket_qua: bool = True) -> tuple[dict, str]:
    ket, tt = _thu(lambda add: G6Q._cham_chay_tron_sap(d, add, READY, co_ket_qua=co_ket_qua))
    (m,) = [k for k in ket if k["id"] == "G6-AUTO-13"]
    return m, tt


def _14(d: Path, tra_trang_thai: bool = False):
    ket, tt = _thu(lambda add: G6Q._cham_nguon_goc_du_lieu(d, add, READY))
    (m,) = [k for k in ket if k["id"] == "G6-AUTO-14"]
    return (m, tt) if tra_trang_thai else m


def _sua_json(p: Path, fn) -> None:
    j = json.loads(p.read_text(encoding="utf-8"))
    fn(j)
    p.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8", newline="\n")


# ───────────────────────── G6-AUTO-13: SAP chạy TRỌN ─────────────────────────


def test_13_chay_tron_dac_ta_da_duyet_thi_dat(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    m, tt = _13(d)
    assert m["pass"] is True and tt == READY, m
    assert "3 phân tích" in m["detail"] and "do_nhay 1" in m["detail"]


def test_13_con_phan_tich_cho_lam_tay_thi_chua_dat_ban_nhap(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch, bo_lam_tay=False)
    m, tt = _13(d)
    assert m["pass"] is False and not m["blocking"] and tt == G6Q._DRAFT, m
    assert "chờ thống kê viên làm tay" in m["detail"] and "spline" in m["detail"]


def test_13_luot_chi_mot_phan_tich_thi_cac_muc_khac_chua_chay(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch, chi="chinh")
    m, tt = _13(d)
    assert m["pass"] is False and tt == G6Q._DRAFT and "chưa có trong lượt chạy" in m["detail"], m
    assert "dn_tu" in m["detail"] and "ty_le" in m["detail"]


def test_13_phan_tich_loi_thi_chua_dat_khong_chan(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    _sua_json(d / CS.TEP_KQ_JSON, lambda j: j["phan_tich"][1].update(trang_thai="LOI", ly_do="hỏng"))
    m, tt = _13(d)
    assert m["pass"] is False and not m["blocking"] and tt == G6Q._DRAFT and "chạy LỖI" in m["detail"], m


def test_13_dac_ta_doi_sau_khi_chay_thi_phai_chay_lai(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    dt = json.loads((d / CS.TEP_DAC_TA).read_text(encoding="utf-8"))
    _dac_ta(d, phan_tich=dt["phan_tich"][:2])  # đặc tả mới, duyệt lại — lượt cũ không còn là lượt của đặc tả này
    m, tt = _13(d)
    assert m["pass"] is False and tt == G6Q._DRAFT and "dấu" in m["detail"] and "chạy lại" in m["detail"], m


def test_13_dac_ta_het_hieu_luc_thi_chua_dat(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    _sua_json(d / CS.TEP_DAC_TA, lambda j: j["phan_tich"][0].update(mo_ta="sửa sau duyệt"))
    m, tt = _13(d)
    assert m["pass"] is False and tt == G6Q._DRAFT and "HET_HIEU_LUC" in m["detail"], m


def test_13_luot_dung_dac_ta_chua_duyet_thi_chua_dat(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    _sua_json(d / CS.TEP_KQ_JSON, lambda j: j["dac_ta"].update(duyet="CHUA_DUYET"))
    m, tt = _13(d)
    assert m["pass"] is False and tt == G6Q._DRAFT and "chưa duyệt lúc chạy" in m["detail"], m


def test_13_sap_doi_thi_loi_dac_ta_chua_dat(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    (d / "G4_A5_SAP_FINAL_SAP.md").write_text("# SAP sửa đổi\n§4\n", encoding="utf-8", newline="\n")
    m, tt = _13(d)
    assert m["pass"] is False and tt == G6Q._DRAFT and "SAP đã ĐỔI" in m["detail"], m


@pytest.mark.parametrize("co_ket_qua, mau", [(False, "chưa có chỉ mục"), (True, "có tệp kết quả phân tích nhưng")])
def test_13_chua_co_chi_muc_thi_chua_do_duoc_va_ban_nhap(tmp_path, co_ket_qua, mau):
    d = _de_tai(tmp_path)
    m, tt = _13(d, co_ket_qua=co_ket_qua)
    assert m["pass"] is None and tt == G6Q._DRAFT and mau in m["detail"], m


def test_13_chi_muc_hong_thi_chua_do_duoc(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    (d / CS.TEP_KQ_JSON).write_text("{hỏng", encoding="utf-8", newline="\n")
    m, tt = _13(d)
    assert m["pass"] is None and tt == G6Q._DRAFT, m
    m14, tt14 = _14(d, tra_trang_thai=True)  # chỉ mục hỏng: nguồn gốc của nó chưa đo được — không đỏ giả
    assert m14["pass"] is None and not m14["blocking"] and tt14 == G6Q._DRAFT and CS.TEP_KQ_JSON in m14["detail"], m14


def test_13_muc_dac_ta_cho_lam_tay_khong_bao_gio_tinh_la_xong(tmp_path, monkeypatch):
    """Chỉ mục bị sửa tay thành DA_CHAY cho mục đặc tả khai `chua_tu_dong` ⇒ vẫn chưa xong (đặc tả là nguồn)."""
    d = _chay(tmp_path, monkeypatch, bo_lam_tay=False)
    _sua_json(d / CS.TEP_KQ_JSON, lambda j: [x.update(trang_thai="DA_CHAY") for x in j["phan_tich"]])
    m, tt = _13(d)
    assert m["pass"] is False and tt == G6Q._DRAFT and "chờ thống kê viên làm tay" in m["detail"], m


# ───────────────────────── G6-AUTO-14: nguồn gốc dữ liệu khoá ─────────────────────────


def test_14_bo_may_ghi_sha256_do_luc_chay_va_cong_dat(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    sha = hashlib.sha256((d / "05_clean_locked" / "k.csv").read_bytes()).hexdigest()
    for p in d.glob("G6*_analysis_summary.json"):
        assert json.loads(p.read_text(encoding="utf-8"))["data_lock"]["sha256_do_luc_chay"] == sha, p.name
    m, tt = _14(d, tra_trang_thai=True)
    assert m["pass"] is True and "3 tệp tóm tắt + chỉ mục" in m["detail"] and sha[:12] in m["detail"], m
    assert tt == READY


def test_14_tom_tat_hong_thi_chua_do_duoc_ban_nhap_khong_chan(tmp_path, monkeypatch):
    """Tệp tóm tắt ghi dở/hỏng: không đọc được ≠ vi phạm (CLAUDE.md §0.2) ⇒ ◌ + bản nháp, không chặn."""
    d = _chay(tmp_path, monkeypatch)
    (d / "G6_ty_le_analysis_summary.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    m, tt = _14(d, tra_trang_thai=True)
    assert m["pass"] is None and not m["blocking"] and tt == G6Q._DRAFT and "G6_ty_le" in m["detail"], m


def test_14_tom_tat_hong_kem_tep_lech_thi_van_chan(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    (d / "G6_ty_le_analysis_summary.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    _sua_json(d / "G6_analysis_summary.json", lambda j: j["data_lock"].update(sha256_do_luc_chay="a" * 64))
    m = _14(d)
    assert m["pass"] is False and m["blocking"] and "LỆCH" in m["detail"] and "không đọc được" in m["detail"], m


def test_14_tep_khoa_doi_sau_khi_khoa_thi_chan(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    with open(d / "05_clean_locked" / "k.csv", "a", encoding="utf-8") as f:
        f.write("1,1,1,1,1\n")
    m = _14(d)
    assert m["pass"] is False and m["blocking"] and "đã đổi sau khi khoá" in m["detail"], m


def test_14_tom_tat_thieu_sha256_do_luc_chay_thi_chan(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    _sua_json(d / "G6_dn_tu_analysis_summary.json", lambda j: j["data_lock"].pop("sha256_do_luc_chay"))
    m = _14(d)
    assert m["pass"] is False and m["blocking"] and "THIẾU" in m["detail"] and "G6_dn_tu" in m["detail"], m


def test_14_tom_tat_do_tren_du_lieu_khac_thi_chan(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    _sua_json(d / "G6_analysis_summary.json", lambda j: j["data_lock"].update(sha256_do_luc_chay="a" * 64))
    m = _14(d)
    assert m["pass"] is False and m["blocking"] and "LỆCH" in m["detail"] and "G6_analysis_summary" in m["detail"], m


def test_14_manifest_luc_chay_khac_manifest_hien_hanh_thi_chan(tmp_path, monkeypatch):
    """Khoá lại dữ liệu sau khi chạy: sha256 đo lúc chạy vẫn trùng tệp, nhưng kết quả thuộc lần khoá cũ."""
    d = _chay(tmp_path, monkeypatch)
    _sua_json(d / "G6_ty_le_analysis_summary.json", lambda j: j["data_lock"].update(sha256="b" * 64))
    m = _14(d)
    assert m["pass"] is False and m["blocking"] and "G6_ty_le" in m["detail"], m


def test_14_chi_muc_ghi_du_lieu_khac_thi_chan(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    _sua_json(d / CS.TEP_KQ_JSON, lambda j: j["du_lieu_khoa"].update(sha256="c" * 64))
    m = _14(d)
    assert m["pass"] is False and m["blocking"] and CS.TEP_KQ_JSON in m["detail"], m


def test_14_manifest_khong_khoa_thi_chan(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    _sua_json(d / "DATA_LOCK_manifest.json", lambda j: j.update(status="DRAFT"))
    m = _14(d)
    assert m["pass"] is False and m["blocking"] and "LOCKED_FOR_ANALYSIS" in m["detail"], m


def test_14_manifest_ghim_duong_khac_trong_study_meta_duoc_ton_trong(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    (d / "khoa").mkdir()
    (d / "DATA_LOCK_manifest.json").rename(d / "khoa" / "manifest.json")
    m_vang = _14(d)
    assert m_vang["pass"] is False and m_vang["blocking"], m_vang
    (d / "study_meta.json").write_text(json.dumps({"real_data_lock": {"manifest": "khoa/manifest.json"}}),
                                       encoding="utf-8", newline="\n")
    assert _14(d)["pass"] is True


def test_14_tom_tat_duong_r_dung_sha256_tu_chot_khoa(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    sha = hashlib.sha256((d / "05_clean_locked" / "k.csv").read_bytes()).hexdigest()
    p = d / G6Q.TOM_TAT_R
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"study": "SAP", "n_total": 292, "locked_data_sha256": sha}), encoding="utf-8",
                 newline="\n")
    assert _14(d)["pass"] is True
    p.write_text(json.dumps({"study": "SAP", "n_total": 292, "locked_data_sha256": "d" * 64}), encoding="utf-8",
                 newline="\n")
    m = _14(d)
    assert m["pass"] is False and m["blocking"] and "06_phan_tich_R" in m["detail"], m


def test_14_chua_co_ket_qua_thi_chua_do_duoc(tmp_path):
    m = _14(_de_tai(tmp_path))
    assert m["pass"] is None and not m["blocking"], m


def test_chot_khoa_duong_r_in_sha256_do_lai_khong_chep_manifest(tmp_path, monkeypatch):
    """«SHA256=» của kiem_khoa_phan_tich.py (đường R ghi vào locked_data_sha256) phải là sha256 ĐO trên tệp khoá."""
    d = tmp_path / "exports" / "R1"
    (d / "05_clean_locked").mkdir(parents=True)
    tep = d / "05_clean_locked" / "k.csv"
    tep.write_text("a,b\n1,2\n", encoding="utf-8", newline="\n")
    man = {"locked_dataset_path": "05_clean_locked/k.csv", "sha256": "e" * 64, "status": "LOCKED_FOR_ANALYSIS"}
    monkeypatch.setattr(KK.GC, "ledger_approved", lambda *a, **k: True)
    monkeypatch.setattr(KK.GC, "g2_quality_contract_satisfied", lambda *a, **k: True)
    monkeypatch.setattr(KK.GC, "g4_quality_contract_satisfied", lambda *a, **k: True)
    monkeypatch.setattr(KK.GC, "g5_quality_contract_satisfied", lambda *a, **k: True)
    monkeypatch.setattr(KK.GC, "locked_analysis_dataset_blockers", lambda *a, **k: ([], dict(man)))
    ly_do, p, sha = KK.kiem("R1", None, tmp_path)
    assert ly_do == [] and p == tep.resolve()
    assert sha == hashlib.sha256(tep.read_bytes()).hexdigest() != man["sha256"]


def test_khoi_data_lock_bo_may_r_do_lai_tren_tep_khoa_khong_chep_manifest(tmp_path):
    """Khối data_lock dùng chung của bộ máy R (nhân tố · PLS-SEM): sha256 đo lúc chạy = sha ĐO trên tệp khoá; tệp không
    còn ⇒ None (cổng coi là THIẾU ⇒ chặn), không bao giờ chép sha manifest."""
    import cau_noi_spss as S  # noqa: PLC0415

    tep = tmp_path / "k.csv"
    tep.write_text("a,b\n1,2\n", encoding="utf-8", newline="\n")
    man = {"locked_dataset_path": "05_clean_locked/k.csv", "sha256": "e" * 64, "lock_date": "2026-12-05",
           "approved_by": "DATA_MANAGER", "sap_version": "v1", "status": "LOCKED_FOR_ANALYSIS"}
    dl = S.khoi_data_lock(man, tep)
    assert dl["sha256_do_luc_chay"] == hashlib.sha256(tep.read_bytes()).hexdigest() != man["sha256"]
    assert {k: dl[k] for k in ("locked_dataset_path", "sha256", "lock_date", "approved_by", "sap_version")} == {
        k: man[k] for k in ("locked_dataset_path", "sha256", "lock_date", "approved_by", "sap_version")}
    assert S.khoi_data_lock(man, tmp_path / "khong_co.csv")["sha256_do_luc_chay"] is None
    assert S.khoi_data_lock(None, tep)["sha256"] is None


@pytest.mark.parametrize("tep", ["phan_tich_nhan_to_r.py", "pls_sem.py"])
def test_bo_may_r_ghi_data_lock_qua_ham_chung_o_dong_thi_hanh(tep):
    """Hai bộ máy R chưa có test chạy bản không-nháp trên máy không có R ⇒ chốt bằng cây cú pháp (DÒNG THI HÀNH, không
    khớp chuỗi cả tệp): đúng một phép gán `tom["data_lock"] = S.khoi_data_lock(...)`."""
    import ast  # noqa: PLC0415

    cay = ast.parse((TOOLS / tep).read_text(encoding="utf-8"))
    gan = [n for n in ast.walk(cay) if isinstance(n, ast.Assign) and len(n.targets) == 1
           and isinstance(n.targets[0], ast.Subscript) and isinstance(n.targets[0].value, ast.Name)
           and n.targets[0].value.id == "tom" and isinstance(n.targets[0].slice, ast.Constant)
           and n.targets[0].slice.value == "data_lock"]
    assert len(gan) == 1, f"{tep}: phải có đúng một phép gán tom['data_lock'] (đang {len(gan)})"
    v = gan[0].value
    assert isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr == "khoi_data_lock" \
        and isinstance(v.func.value, ast.Name) and v.func.value.id == "S", \
        f"{tep}: data_lock phải dựng bằng S.khoi_data_lock"


# ───────────────────────── nối dây vào evaluate_study ─────────────────────────


def test_hai_tieu_chi_co_trong_bao_cao_cong_va_chua_chay_sap_thi_khong_pass(tmp_path, monkeypatch):
    from tests.test_g6_hoan_thien_20261004 import _R_DUOC, _de_tai_tay

    monkeypatch.setattr(G6Q, "_g4_da_khoa", lambda *a, **k: (True, "giả lập: sổ cái + G4 PASS_G4_SAP_LOCKED"))
    d = _de_tai_tay(tmp_path, {"03_analysis.R": _R_DUOC})
    g6 = {"scripts_match_sap_confirmed": True, "reviewed_by_role": "STATISTICIAN", "reviewed_at": "2026-12-05",
          "dau_van_tay_chot": G6Q.dau_van_tay_script(d, "TAY")}
    (d / "study_meta.json").write_text(json.dumps({"gate_params": {"G6": g6}}), encoding="utf-8", newline="\n")
    bao = G6Q.evaluate_study("TAY", d, write=False)
    ma = {k["id"]: k for k in bao["checks"]}
    assert ma["G6-AUTO-13"]["pass"] is None and ma["G6-AUTO-14"]["pass"] is None
    # xác nhận người hợp lệ nhưng SAP chưa chạy ⇒ KHÔNG được PASS (trước 05/12/2026 cổng PASS ở đây)
    assert ma["G6-HUMAN-01"]["pass"] is True and bao["status"] == G6Q._DRAFT, bao["status"]
