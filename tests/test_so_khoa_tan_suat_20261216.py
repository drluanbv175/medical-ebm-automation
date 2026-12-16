"""Phép đo TẦN SUẤT & NGUYÊN NHÂN GỐC mở khoá (`so_khoa.py tan-suat`, 16/12/2026).

Vấn đề bác sĩ giao: «khoá cổng bị khoá rồi mở lại liên tục». Phép đo lặp lại được, chỉ đọc vết QMS: mỗi lần mở có nhóm
nguyên nhân gốc (chuan_doi · loi_noi_dung · sua_sau_khoa · khac) theo thứ tự ưu tiên khai lúc mở → hồi cứu có căn cứ
NGUYÊN VĂN trong CAPA → cơ chế hỏng LH → chưa phân loại (⚪); kèm khoảng cách khoá→mở. Test khoá thứ tự ưu tiên, luật
«căn cứ phải có nguyên văn», luật «chưa đo được không bao giờ là đo đủ» và cách gom đợt/CAPA liên đề tài.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import so_khoa as K  # noqa: E402

SO = {"schema": K.SCHEMA_NHOM_MO, "nhom": {"chuan_doi": "a", "loi_noi_dung": "b", "sua_sau_khoa": "c", "khac": "d"},
      "theo_ma_loi": {"LH-01": "loi_noi_dung", "LH-02": "sua_sau_khoa"},
      "hoi_cuu": [{"study": "st", "capa": "CAPA-1", "nhom": "chuan_doi", "truong": "nguyen_nhan_goc",
                   "can_cu": "chuẩn G0-2026.2 thêm tiêu chí"}]}


def _lan(**kw):
    base = {"stt": 3, "luc": "2026-12-10T10:00:00Z", "gate": "G0", "capa": "CAPA-9",
            "nguyen_nhan": {"loai": "loi_he_thong", "ma_loi": "LH-01"}, "gan_co_che": None}
    base.update(kw)
    return base


def _capa(van):
    return lambda ma: {"nguyen_nhan_goc": {"mo_ta": van}}


def test_so_phan_nhom_that_hop_le():
    so = K.doc_nhom_mo()
    assert set(so["nhom"]) == {"chuan_doi", "loi_noi_dung", "sua_sau_khoa", "khac"}
    assert so["theo_ma_loi"]["LH-01"] == "loi_noi_dung" and so["theo_ma_loi"]["LH-05"] == "loi_noi_dung"


@pytest.mark.parametrize("hong", [
    {"schema": "khac/v1"},
    {"theo_ma_loi": {"LH-01": "nhom_la"}},
    {"theo_ma_loi": {"LH-99": "khac"}},
    {"hoi_cuu": [{"study": "st", "capa": "CAPA-1", "nhom": "khac", "truong": "van_de"}]},  # thiếu căn cứ
])
def test_so_phan_nhom_sai_bi_tu_choi(tmp_path, hong):
    p = tmp_path / "so.json"
    p.write_text(json.dumps({**SO, **hong}), encoding="utf-8", newline="\n")
    with pytest.raises(ValueError):
        K.doc_nhom_mo(p)


def test_uu_tien_nhom_khai_luc_mo():
    pn = K.phan_nhom(_lan(nhom_mo="khac", capa="CAPA-1"), "st", SO, _capa("chuẩn G0-2026.2 thêm tiêu chí"))
    assert pn == {"nhom": "khac", "nguon": "khai_luc_mo", "ghi_chu": ""}


def test_hoi_cuu_can_can_cu_nguyen_van():
    pn = K.phan_nhom(_lan(capa="CAPA-1"), "st", SO, _capa("Vì chuẩn G0-2026.2 thêm tiêu chí  mới"))
    assert pn["nhom"] == "chuan_doi" and pn["nguon"] == "hoi_cuu"
    pn = K.phan_nhom(_lan(capa="CAPA-1"), "st", SO, _capa("lý do khác hẳn"))
    assert pn["nhom"] == K.CHUA_PHAN_LOAI and pn["nguon"] == "hoi_cuu_lech_can_cu"


def test_hoi_cuu_khong_doc_duoc_capa_la_chua_phan_loai():
    def hong(ma):
        raise ValueError("CAPA hỏng")

    pn = K.phan_nhom(_lan(capa="CAPA-1"), "st", SO, hong)
    assert pn["nhom"] == K.CHUA_PHAN_LOAI and pn["nguon"] == "hoi_cuu_khong_doc_duoc"


def test_hoi_cuu_chi_ap_dung_dung_de_tai():
    pn = K.phan_nhom(_lan(capa="CAPA-1"), "de-tai-khac", SO, _capa("chuẩn G0-2026.2 thêm tiêu chí"))
    assert pn["nguon"] == "ma_loi:LH-01" and pn["nhom"] == "loi_noi_dung"


def test_khong_ma_khong_khai_la_chua_phan_loai():
    pn = K.phan_nhom(_lan(nguyen_nhan={"loai": "quyet_dinh_bac_si"}), "st", SO, _capa(""))
    assert pn["nhom"] == K.CHUA_PHAN_LOAI and pn["nguon"] is None


def test_gio_va_trung_vi():
    assert K._gio_giua("2026-12-14T10:00:00Z", "2026-12-15T12:30:00Z") == 26.5
    assert K._gio_giua("hỏng", "2026-12-15T12:30:00Z") is None
    assert K._trung_vi([3.0, 1.0, 2.0]) == 2.0 and K._trung_vi([1.0, 2.0]) == 1.5 and K._trung_vi([]) is None


def _x(st, capa, gate, nhom, gio, stt=1):
    return {"study": st, "stt": stt, "luc": "2026-12-14T10:00:00Z", "gate": gate, "capa": capa, "ai_quyet": None,
            "ma_loi": None, "nhom": nhom, "nguon": "x", "ghi_chu": "", "khoa_truoc_luc": "2026-12-13T10:00:00Z",
            "gio_khoa_den_mo": gio, "khoa_lai_luc": None, "gio_sua": None}


def _tan_suat(monkeypatch, tmp_path, lan_theo_de_tai):
    p = tmp_path / "so.json"
    p.write_text(json.dumps(SO), encoding="utf-8", newline="\n")
    monkeypatch.setattr(K, "_de_tai_that", lambda e: sorted(lan_theo_de_tai))
    monkeypatch.setattr(K, "tan_suat_de_tai", lambda q, st, so: lan_theo_de_tai[st])
    return K.tan_suat(tmp_path, tep_nhom=p)


def test_tong_hop_theo_nhom_dot_va_mo_lap(monkeypatch, tmp_path):
    kq = _tan_suat(monkeypatch, tmp_path, {
        "a": [_x("a", "CAPA-1", "G0", "loi_noi_dung", 24.0), _x("a", "CAPA-1", "G1", "loi_noi_dung", 30.0, 2),
              _x("a", "CAPA-2", "G0", "chuan_doi", 200.0, 3)],
        "b": [_x("b", "CAPA-1", "G0", "loi_noi_dung", 10.0), _x("b", "CAPA-2", "G0", "khac", 5.0, 2)]})
    assert kq["ket"] == "DO_DU" and K.MA_THOAT_TAN_SUAT[kq["ket"]] == 0
    assert kq["tong_lan_mo"] == 5 and kq["so_dot_mo"] == 4
    ln = kq["theo_nhom"]["loi_noi_dung"]
    assert ln["so_lan"] == 3 and ln["ty_le"] == 60.0 and ln["so_capa"] == 2
    assert ln["gio_khoa_den_mo"]["trung_vi"] == 24.0
    assert kq["theo_cong"]["G0"] == {"loi_noi_dung": 2, "chuan_doi": 1, "khac": 1}
    assert len(kq["mo_lap"]) == 4  # 200 giờ > cửa sổ 168 giờ
    # Cùng mã CAPA ở hai đề tài chỉ gom khi CÙNG nhóm: CAPA-1 (cùng loi_noi_dung) gom, CAPA-2 (chuan_doi ≠ khac) không.
    assert kq["capa_lien_de_tai"] == {"CAPA-1 · loi_noi_dung": ["a", "b"]}


def test_chua_phan_loai_hoac_thieu_lan_khoa_truoc_la_thieu(monkeypatch, tmp_path):
    kq = _tan_suat(monkeypatch, tmp_path, {"a": [_x("a", "CAPA-1", "G0", K.CHUA_PHAN_LOAI, 3.0)]})
    assert kq["ket"] == "THIEU" and K.MA_THOAT_TAN_SUAT[kq["ket"]] == 2 and kq["thieu"]
    kq = _tan_suat(monkeypatch, tmp_path, {"a": [_x("a", "CAPA-1", "G0", "khac", None)]})
    assert kq["ket"] == "THIEU" and "không tìm được lần KHOA trước" in kq["thieu"][0]


def test_so_phan_nhom_hong_la_thieu_khong_do_bua(tmp_path):
    p = tmp_path / "hong.json"
    p.write_text("{", encoding="utf-8", newline="\n")
    kq = K.tan_suat(tmp_path, tep_nhom=p)
    assert kq["ket"] == "THIEU" and kq["lan"] == [] and "sổ phân nhóm" in kq["loi"][0]


def test_de_tai_yeu_cau_khong_co_vet_la_thieu(monkeypatch, tmp_path):
    kq = _tan_suat(monkeypatch, tmp_path, {"a": []})
    assert kq["ket"] == "DO_DU"
    p = tmp_path / "so.json"
    kq = K.tan_suat(tmp_path, study="khong-co", tep_nhom=p)
    assert kq["ket"] == "THIEU" and "không có vết kiểm toán" in kq["loi"][0]
