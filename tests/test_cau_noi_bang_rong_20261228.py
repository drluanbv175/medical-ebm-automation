"""Cầu nối R và SPSS hiểu bảng rộng của đề tài có biểu mẫu lặp (28/12/2026).

Diễn tập trọn kế hoạch phân tích trên phiếu giả: bộ dữ liệu khoá là bảng rộng sau xoay (`hba_1_gt`, `hba_2_gt`…) còn
từ điển khai trường dạng dài (`hba_gt`). Bộ làm sạch, bộ khoá và cổng G5 hiểu quan hệ này từ 22/12/2026; cầu nối R từ
chối cả bộ dữ liệu, cầu nối SPSS lấy tên cột làm nhãn, và khối tính lại biến phái sinh từ chối mọi biến đọc cả nhóm
lặp. Số liệu ở đây dựng riêng cho kiểm thử."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import bien_phai_sinh as BPS  # noqa: E402
import cau_noi_r as R  # noqa: E402
import cau_noi_spss as S  # noqa: E402

MA = "ZZLAP"
COT = ["Variable / Field Name", "Form Name", "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
       "Text Validation Type OR Show Slider Number", "Text Validation Min", "Text Validation Max", "Identifier?",
       "Branching Logic (Show field only if...)", "Field Annotation"]
SO_O = 3


def _ghi(p: Path, dong: list) -> None:
    with p.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(dong)


@pytest.fixture()
def de_tai(tmp_path, monkeypatch):
    """Đề tài có một biểu mẫu lặp ba ô, bộ dữ liệu là bảng rộng, biến phái sinh đọc cả nhóm."""
    d = tmp_path / MA
    d.mkdir()
    monkeypatch.setattr(S, "EXPORTS", tmp_path)

    def tu_dien(dinh_danh: str = "") -> Path:
        p = d / f"G5_REDCap_dictionary_{MA}.csv"
        _ghi(p, [COT, ["record_id", "goc", "text", "Mã hồ sơ", "", "", "", "", "", "", ""],
                 ["so_lan_hba", "goc", "text", "Số lần làm HbA1c", "", "integer", "0", "", "", "", ""],
                 ["hba_ngay", "ket_qua_hba", "text", "HbA1c: ngày", "", "date_dmy", "", "", dinh_danh, "", ""],
                 ["hba_gt", "ket_qua_hba", "text", "HbA1c: giá trị", "", "number", "3", "20", "", "",
                  "Tên SPSS: hba_goc"],
                 ["hba_may", "ket_qua_hba", "radio", "Máy xét nghiệm", "1, Máy A | 2, Máy B", "", "", "", "", "", ""]])
        return p

    _ghi(d / "_nhom-lap.csv", [["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"],
                               ["hba", "ket_qua_hba", "hba_ngay", str(SO_O), "so_lan_hba", ""]])
    cot = ["record_id", "so_lan_hba"] + [f"hba_{k}_{t}" for k in range(1, SO_O + 1) for t in ("ngay", "gt", "may")]
    _ghi(d / "khoa.csv", [cot, ["1", "2", "2026-01-05", "7.5", "1", "2026-06-05", "8.1", "2", "", "", ""],
                          ["2", "1", "2026-02-01", "6.2", "1", "", "", "", "", "", ""],
                          ["3", "0"] + [""] * 9])
    return d, tu_dien


def test_tu_dien_kem_cot_rong_mang_thuoc_tinh_cua_truong_goc(de_tai):
    d, tu_dien = de_tai
    p = tu_dien()
    td = S.them_cot_rong(S.doc_tu_dien(p), p)
    assert td["hba_2_gt"]["nhan"] == "HbA1c: giá trị (lần 2)"
    assert (td["hba_2_gt"]["min"], td["hba_2_gt"]["max"]) == ("3", "20")
    assert S.lua_chon(td["hba_3_may"]) == {"1": "Máy A", "2": "Máy B"}
    assert "hba_4_gt" not in td                                 # số ô theo khai báo, không đoán thêm
    assert S.ten_spss_tu_chu_thich(td["hba_1_gt"]) is None      # ba ô không được mang cùng một tên SPSS
    assert S.ten_spss_tu_chu_thich(td["hba_gt"]) == "hba_goc"   # trường gốc giữ nguyên


def test_khong_khai_nhom_lap_thi_tu_dien_giu_nguyen(de_tai):
    d, tu_dien = de_tai
    p = tu_dien()
    (d / "_nhom-lap.csv").unlink()
    goc = S.doc_tu_dien(p)
    assert S.them_cot_rong(goc, p) is goc


def test_khai_nhom_lap_sai_thi_tu_choi(de_tai):
    d, tu_dien = de_tai
    p = tu_dien()
    _ghi(d / "_nhom-lap.csv", [["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"],
                               ["hba", "form_khong_co", "hba_ngay", "3", "", ""]])
    with pytest.raises(S.TuChoi, match="_nhom-lap.csv"):
        S.them_cot_rong(S.doc_tu_dien(p), p)


def test_cau_noi_r_nhan_bang_rong_va_van_chan_cot_la(de_tai):
    """Cột rộng của nhóm lặp là «có khai»; cột lạ vẫn bị từ chối; trường gốc định danh thì cột rộng cũng định danh."""
    d, tu_dien = de_tai
    p = tu_dien()
    assert R.kiem_pii(MA, d / "khoa.csv") == p
    van = (d / "khoa.csv").read_text(encoding="utf-8").splitlines()
    (d / "la.csv").write_text("\n".join([van[0] + ",hba_4_gt", *(x + "," for x in van[1:])]) + "\n",
                              encoding="utf-8", newline="\n")
    with pytest.raises(R.TuChoi, match="1 cột KHÔNG có trong từ điển"):
        R.kiem_pii(MA, d / "la.csv")
    tu_dien("y")
    with pytest.raises(R.TuChoi, match="ĐỊNH DANH.*hba_1_ngay"):
        R.kiem_pii(MA, d / "khoa.csv")


def _dac_ta(d: Path) -> None:
    _ghi(d / BPS.TEP_DAC_TA, [
        ["ten_bien", "cong_thuc", "kieu", "nhan", "nhan_gia_tri", "dinh_nghia", "quy_tac_ma_thieu"],
        ["hba_cao", 'co_it_nhat(ho("hba_{k}_gt", 1, "hba"), ">", 7) == 1', "nhi_phan", "Có HbA1c trên 7%", "", "", ""]])


def test_khoi_tinh_lai_cho_cau_noi_biet_nhom_lap(de_tai):
    """Biến đọc cả nhóm lặp: lượt Python tính được thì khối R, SPSS cũng phải sinh được."""
    d, tu_dien = de_tai
    tu_dien()
    _dac_ta(d)
    bien = {b.ten: b for b in BPS.doc_dac_ta(d)}
    tom = {"bien_phai_sinh": {"bien": {"hba_cao": {"dau": bien["hba_cao"].dau}}, "cot_ngay": []}}
    ma, ds, muc = BPS.khoi_cho_cau_noi(d, tom, "r", d / "khoa.csv")
    assert ds == ["hba_cao"] and muc["hba_cao"] == ["0", "1"] and "hba_3_gt" in ma
    assert "hba_3_gt" in BPS.ma_r_tinh_lai(d, d / "khoa.csv", ["hba_cao"])
    (d / "_nhom-lap.csv").unlink()                              # không khai nhóm: luật «mất kết quả» vẫn chặn
    with pytest.raises((BPS.TuChoi, BPS.LoiCongThuc)):
        BPS.khoi_cho_cau_noi(d, tom, "r", d / "khoa.csv")


@pytest.mark.parametrize("bo, cau, khong_co", [
    (["--khong-spss"], "✓ Python = R từng ô; SPSS không chạy", "= SPSS"),
    (["--khong-r", "--khong-spss"], "⚪ Chưa đối chiếu với phần mềm nào", "✓")])
def test_cau_ket_luan_doi_chieu_chi_ke_phan_mem_da_chay(de_tai, monkeypatch, capsys, bo, cau, khong_co):
    d, tu_dien = de_tai
    tu_dien()
    _dac_ta(d)
    monkeypatch.setattr(BPS, "_study_dir", lambda _ma: d)
    monkeypatch.setattr(BPS, "chay_r", lambda kq, ds, data, dm, _t: BPS.tinh_df(BPS._doc_csv_chu(data), kq, dm, ds))
    assert BPS.main(["doi-chieu", "--study", MA, "--data", str(d / "khoa.csv"), "--chi", "hba_cao", *bo]) == 0
    dong = capsys.readouterr().out.strip().splitlines()
    assert cau in dong[-1] and khong_co not in dong[-1], json.dumps(dong[-3:], ensure_ascii=False)
