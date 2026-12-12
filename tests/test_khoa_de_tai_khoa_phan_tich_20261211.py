"""Khoá đề tài — điều kiện (e) khoá phân tích đo SỐNG (11/12/2026).

Lỗ hổng đã bịt: nội dung khoá cổng chỉ gồm tệp `GN_*` + gate_params, nên `DATA_LOCK_manifest.json` và bộ dữ liệu
`05_clean_locked/…` nằm ngoài mọi dấu khoá cổng. Trước bản này, đổi bộ dữ liệu khoá sau khi G5/G6 đã khoá vẫn để khoá đề
tài DAT. Nay `khoa_de_tai` gọi lại chốt dùng chung `gate_contract.locked_analysis_dataset_blockers` và G6-AUTO-14.
Mọi thứ chạy trong tmp_path — không chạm exports/ thật, không đọc khoá ký.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import khoa_de_tai as KD  # noqa: E402
import qms_chung as Q  # noqa: E402
import test_khoa_de_tai_20261210 as TKD  # noqa: E402

XANH_G6 = [{"ma": "G6-AUTO-14", "dat": True, "chi_tiet": "khớp"}]


# ───────────────────────────── hàm thuần dieu_kien_phan_tich ─────────────────────────────
def test_dat_khi_khong_chan_va_g6_khop():
    d = KD.dieu_kien_phan_tich({"chan": [], "sha256": "b" * 64, "tep_khoa": "05_clean_locked/x.csv", "g6": XANH_G6})
    assert d["tt"] == KD.XANH and d["sha256"] == "b" * 64


@pytest.mark.parametrize("ma", ["missing_DATA_LOCK_manifest", "locked_dataset_checksum_mismatch",
                                "analysis_allowed_false", "manifest_status_not_locked:DRAFT", "ma_la_moi"])
def test_moi_ly_do_chan_la_do(ma):
    d = KD.dieu_kien_phan_tich({"chan": [ma], "sha256": "b" * 64, "g6": XANH_G6})
    assert d["tt"] == KD.DO and d["sha256"] is None
    assert any("chốt khoá dữ liệu" in c for c in d["chi_tiet"])


def test_g6_lech_la_do_du_chot_khong_chan():
    d = KD.dieu_kien_phan_tich({"chan": [], "sha256": "b" * 64,
                                "g6": [{"ma": "G6-AUTO-14", "dat": False, "chi_tiet": "LỆCH ở G6A"}]})
    assert d["tt"] == KD.DO


@pytest.mark.parametrize("g6", [[], [{"ma": "G6-AUTO-14", "dat": None, "chi_tiet": "chưa có kết quả"}],
                                [{"ma": "G6-AUTO-14", "dat": "true", "chi_tiet": "chuỗi không phải True"}]])
def test_g6_chua_do_hoac_mo_ho_khong_bao_gio_xanh(g6):
    d = KD.dieu_kien_phan_tich({"chan": [], "sha256": "b" * 64, "g6": g6})
    assert d["tt"] == KD.CHUA_DO_TT


# ───────────────────────────── nối vào danh_gia ─────────────────────────────
def test_khoa_phan_tich_do_chan_khoa_de_tai(tmp_path):
    (tmp_path / "exports" / TKD.STUDY).mkdir(parents=True)
    g = TKD.Gia()
    g.kp = {"chan": ["locked_dataset_checksum_mismatch"], "sha256": "a" * 64, "g6": XANH_G6}
    kq = KD.danh_gia(TKD.STUDY, tmp_path, nguon=g.nguon())
    assert kq["ket"] == KD.CHUA_DAT and kq["dieu_kien"]["phan_tich"]["tt"] == KD.DO
    with pytest.raises(ValueError):
        KD.ghi_bien_ban(kq, tmp_path, {"vai": "he_thong", "ma": "khoa_de_tai"})


def test_phep_do_khoa_phan_tich_hong_la_chua_do(tmp_path):
    (tmp_path / "exports" / TKD.STUDY).mkdir(parents=True)
    g = TKD.Gia()
    n = g.nguon()
    n["khoa_phan_tich"] = lambda s, goc: 1 / 0
    kq = KD.danh_gia(TKD.STUDY, tmp_path, nguon=n)
    assert kq["ket"] == KD.CHUA_DO and kq["dieu_kien"]["phan_tich"]["tt"] == KD.CHUA_DO_TT


def test_bien_ban_ghi_sha_va_loi_thoi_khi_du_lieu_khoa_doi(tmp_path):
    (tmp_path / "exports" / TKD.STUDY).mkdir(parents=True)
    g = TKD.Gia()
    tn = {"vai": "he_thong", "ma": "khoa_de_tai"}
    kq = KD.danh_gia(TKD.STUDY, tmp_path, nguon=g.nguon())
    assert KD.ghi_bien_ban(kq, tmp_path, tn)["phien_ban"] == 1
    bb = Q.doc_json(KD.tep_bien_ban(Q.thu_muc_qms(TKD.STUDY, tmp_path)))
    assert bb["phien_ban"][0]["du_lieu_khoa"]["sha256"] == "a" * 64
    g.kp = {**g.kp, "sha256": "c" * 64}  # khoá lại dữ liệu có kiểm soát ⇒ bản khoá khác bản đã ghi
    kq2 = KD.danh_gia(TKD.STUDY, tmp_path, nguon=g.nguon())
    assert kq2["bien_ban"]["trang_thai"] == "LOI_THOI" and kq2["bien_ban"]["doi"] == ["DU_LIEU_KHOA"]
    assert KD.ghi_bien_ban(kq2, tmp_path, tn)["phien_ban"] == 2


# ───────────────────────────── nguồn THẬT trên thư mục tạm ─────────────────────────────
def _dung_de_tai(goc: Path, noi_dung: bytes = b"id,y\n1,0\n2,1\n") -> Path:
    od = goc / "exports" / TKD.STUDY
    (od / "05_clean_locked").mkdir(parents=True)
    (od / "study_meta.json").write_text("{}", encoding="utf-8", newline="\n")
    tep = od / "05_clean_locked" / "du_lieu.csv"
    tep.write_bytes(noi_dung)
    sha = hashlib.sha256(noi_dung).hexdigest()
    (od / "DATA_LOCK_manifest.json").write_text(json.dumps({
        "status": "LOCKED_FOR_ANALYSIS", "analysis_allowed": True,
        "locked_dataset_path": "05_clean_locked/du_lieu.csv", "sha256": sha}), encoding="utf-8", newline="\n")
    (od / "G6A_analysis_summary.json").write_text(json.dumps(
        {"data_lock": {"sha256": sha, "sha256_do_luc_chay": sha}}), encoding="utf-8", newline="\n")
    return tep


def test_nguon_that_xanh_khi_du_lieu_dung_ban_khoa(tmp_path):
    _dung_de_tai(tmp_path)
    kp = KD._khoa_phan_tich_that(TKD.STUDY, tmp_path)
    d = KD.dieu_kien_phan_tich(kp)
    assert kp["chan"] == [] and d["tt"] == KD.XANH, d


def test_nguon_that_do_khi_doi_du_lieu_sau_khoa(tmp_path):
    tep = _dung_de_tai(tmp_path)
    tep.write_bytes(b"id,y\n1,1\n2,1\n")  # «sửa» dữ liệu sau khi khoá
    kp = KD._khoa_phan_tich_that(TKD.STUDY, tmp_path)
    assert "locked_dataset_checksum_mismatch" in kp["chan"]
    assert KD.dieu_kien_phan_tich(kp)["tt"] == KD.DO


def test_nguon_that_do_khi_doi_ca_du_lieu_lan_manifest_ma_ket_qua_cu(tmp_path):
    tep = _dung_de_tai(tmp_path)
    moi = b"id,y\n1,1\n2,1\n"
    tep.write_bytes(moi)
    man = tmp_path / "exports" / TKD.STUDY / "DATA_LOCK_manifest.json"
    m = json.loads(man.read_text(encoding="utf-8"))
    m["sha256"] = hashlib.sha256(moi).hexdigest()  # sửa cả manifest cho khớp — kết quả G6 vẫn từ bản cũ
    man.write_text(json.dumps(m), encoding="utf-8", newline="\n")
    kp = KD._khoa_phan_tich_that(TKD.STUDY, tmp_path)
    assert kp["chan"] == []
    assert KD.dieu_kien_phan_tich(kp)["tt"] == KD.DO  # G6-AUTO-14 bắt: tóm tắt ghi sha bản cũ


def test_nguon_that_do_khi_mat_manifest(tmp_path):
    _dung_de_tai(tmp_path)
    (tmp_path / "exports" / TKD.STUDY / "DATA_LOCK_manifest.json").unlink()
    kp = KD._khoa_phan_tich_that(TKD.STUDY, tmp_path)
    assert "missing_DATA_LOCK_manifest" in kp["chan"]
    assert KD.dieu_kien_phan_tich(kp)["tt"] == KD.DO


def test_nguon_that_chua_co_ket_qua_g6_la_chua_do(tmp_path):
    _dung_de_tai(tmp_path)
    (tmp_path / "exports" / TKD.STUDY / "G6A_analysis_summary.json").unlink()
    assert KD.dieu_kien_phan_tich(KD._khoa_phan_tich_that(TKD.STUDY, tmp_path))["tt"] == KD.CHUA_DO_TT


def test_khoa_phan_tich_co_trong_nguon_that():
    assert "khoa_phan_tich" in KD.nguon_that()
