# -*- coding: utf-8 -*-
"""Kiểm bộ sinh tất định G3_BO_BIEN_SO_<mã>.xlsx (tools/sinh_bo_bien_xlsx.py, 02/12/2026).

Đồ gá là dữ liệu TỔNG HỢP (không bệnh nhân, không PII): một bộ biến 3 trường ở hai biểu mẫu, 2 biến phái sinh, 2 mã
thiếu, bảng danh mục mã và bảng ánh xạ xét nghiệm. Nhóm kiểm:
  (a) sinh đúng nguồn: thứ tự sheet, tiêu đề, thứ tự dòng, ô rỗng ⇒ None, định dạng, ngày tạo cố định;
  (b) `kiem` bắt được lệch MỘT ô (sheet có khoá lẫn sheet theo vị trí), dòng thiếu/thừa, thứ tự dòng, thứ tự sheet;
  (c) nguồn tự mâu thuẫn hoặc đổi khuôn ⇒ dừng, không ghi tệp;
  (d) bảng .md chưa là nguồn người duyệt ⇒ từ chối;
  (e) không có xlsx ⇒ không áp dụng (không xanh giả cũng không đỏ giả);
  (f) dữ liệu thật: mọi xlsx bộ biến đang có trong exports/ phải khớp nguồn từng ô (chốt CI).
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import sinh_bo_bien_xlsx as S  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

openpyxl = pytest.importorskip("openpyxl")

MA = "zz-xlsx-tong-hop"

MD = """# Bộ biến số đề tài tổng hợp

## 1. Cách dùng
Đồ gá kiểm thử, không phải đề tài thật.

## 3. Bảng bộ biến (3 trường)

**Biểu mẫu `sang_loc`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Nhóm | Vai trò | Mã chuẩn | Bắt buộc | Hiện khi | Lý do |
|---|---|---|---|---|---|---|---|---|---|
| `record_id` | Mã nghiên cứu | chữ |  | Sàng lọc | Nhận dạng bản ghi | — | có | — | Khoá bản ghi |
| `tuoi` | Tuổi | số nguyên | 18 – 110 | Nhân khẩu | Biến nhiễu | — | có | — | Điều chỉnh \\| mô tả |

**Biểu mẫu `xet_nghiem`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Nhóm | Vai trò | Mã chuẩn | Bắt buộc | Hiện khi | Lý do |
|---|---|---|---|---|---|---|---|---|---|
| `hba1c` | HbA1c | số thập phân | 3 – 20 | Xét nghiệm | Kết cục phụ | LOINC 4548-4 | không | — |  |

### 3.1 Ghi chú con (vẫn trong mục 3)
Không có bảng.

## 4. Biến phái sinh
| Tên | Nhãn |
|---|---|
| `bmi` | BMI |

## 7. Bảng ánh xạ tên xét nghiệm trên eHospital (chủ nhiệm điền)

| Xét nghiệm của đề tài | Tính là | KHÔNG tính là | Tên xét nghiệm trên eHospital | Đơn vị trên eHospital |
|---|---|---|---|---|
| HbA1c | HbA1c (%) | Glucose máu | [CẦN CHỦ NHIỆM ĐIỀN] | % |

## 8. Danh mục mã dùng để trích (Phụ lục E của đề cương)

| Dùng cho | Nội dung | Mã | Hệ mã |
|---|---|---|---|
| Chọn vào | ĐTĐ típ 2 | E11 (mọi mã con) | ICD-10 (WHO) |
| Thuốc | ACEi đơn chất / phối hợp | C09A / C09B | ATC (WHO) |

## 9. Mã thiếu
Xem CSV.
"""

BO_BIEN = [
    ["record_id", "sang_loc", "A. Sàng lọc", "text", "Mã nghiên cứu", "", "", "", "", "", "", "", "y", "", "", "", "",
     ""],
    ["tuoi", "sang_loc", "", "text", "Tuổi", "", "Năm tròn", "integer", "18", "110", "", "", "y", "", "", "", "", ""],
    ["hba1c", "xet_nghiem", "B. Xét nghiệm", "text", "HbA1c", "", "", "number", "3", "20", "", "", "", "", "", "",
     "", ""],
]
PHAI_SINH_TD = list(S.COT_PHAI_SINH) + ["cong_thuc", "lap_k", "nhan_gia_tri", "nguoi_duyet"]
PHAI_SINH = [
    ["bmi", "BMI", "Định lượng", "cân nặng / chiều cao²", "can_nang chieu_cao", "Thiếu ⇒ thiếu", "Bảng 1", "WHO",
     "can_nang / (chieu_cao/100)**2", "", "", "PI:X:2026-11-15:abc"],
    ["tuoi_nhom", "Nhóm tuổi", "Định danh", "<65 / ≥65", "tuoi", "", "Bảng 1", "", "neu(tuoi >= 65, 2, 1)", "", "",
     ""],
]
MA_THIEU = [
    ["*", "KGHS", "Hồ sơ không ghi", "Mọi trường có thể vắng", "Chủ nhiệm duyệt"],
    ["*", "KDD", "Không đọc được", "Mọi trường nhập tay", "Chủ nhiệm duyệt"],
]


def _ghi_csv(p: Path, tieu_de, dong) -> None:
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(tieu_de)
        w.writerows(dong)


def _do_ga(goc: Path, *, md: str = MD, bo_bien=None, bom: bool = False) -> Path:
    out = goc / "exports" / MA
    out.mkdir(parents=True)
    with (out / S.ten_tep_md(MA)).open("w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    _ghi_csv(out / S.TEP_BO_BIEN, S.COT_REDCAP, BO_BIEN if bo_bien is None else bo_bien)
    _ghi_csv(out / S.TEP_PHAI_SINH, PHAI_SINH_TD, PHAI_SINH)
    _ghi_csv(out / S.TEP_MA_THIEU, S.COT_MA_THIEU, MA_THIEU)
    if bom:
        p = out / S.TEP_BO_BIEN
        p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes())
    return out


def _sua_o(p: Path, sheet: str, o: str, gia_tri) -> None:
    wb = openpyxl.load_workbook(p)
    wb[sheet][o] = gia_tri
    wb.save(p)


# ───────────────────────── (a) sinh đúng nguồn ─────────────────────────
def test_sinh_dung_thu_tu_tieu_de_dong_va_o_rong(tmp_path):
    out = _do_ga(tmp_path)
    kq = S.ghi(out, MA)
    assert kq["da_ghi"] and not kq["loi"], kq
    wb = openpyxl.load_workbook(out / S.ten_tep(MA))
    assert wb.sheetnames == list(S.THU_TU_SHEET)
    bb = wb[S.SHEET_BO_BIEN]
    assert [c.value for c in bb[1]] == list(S.COT_REDCAP) + list(S.COT_THEM_BO_BIEN)
    assert [bb.cell(r, 1).value for r in range(2, 5)] == ["record_id", "tuoi", "hba1c"]  # thứ tự dòng của CSV
    assert [c.value for c in bb[3]][18:] == ["Nhân khẩu", "Biến nhiễu", "—", "Điều chỉnh | mô tả"]  # «\|» ⇒ «|»
    assert bb.cell(4, 22).value is None  # «Lý do» rỗng ⇒ None, không phải chuỗi rỗng
    assert bb.cell(2, 6).value is None and bb.cell(3, 9).value == "18"  # giữ chuỗi như nguồn
    ps = wb[S.SHEET_PHAI_SINH]
    assert [c.value for c in ps[1]] == list(S.COT_PHAI_SINH)  # không chép cột công thức / dấu duyệt
    assert ps.max_column == len(S.COT_PHAI_SINH) and ps.cell(3, 1).value == "tuoi_nhom"
    assert [c.value for c in wb[S.SHEET_MA_THIEU][3]] == MA_THIEU[1]
    assert [c.value for c in wb[S.SHEET_DANH_MUC][1]] == list(S.COT_DANH_MUC)
    assert wb[S.SHEET_DANH_MUC].cell(3, 3).value == "C09A / C09B"
    ax = wb[S.SHEET_ANH_XA]
    assert [c.value for c in ax[1]] == list(S.COT_ANH_XA)  # tiêu đề rút gọn đã phát là hợp đồng
    assert [c.value for c in ax[2]] == ["HbA1c", "HbA1c (%)", "Glucose máu", "[CẦN CHỦ NHIỆM ĐIỀN]", "%"]
    assert S.kiem(out, MA)["trang_thai"] == S.KHOP
    # Hợp đồng dữ liệu của du_lieu(): ô rỗng là None (openpyxl không ghi chuỗi rỗng, nên chỉ đo được ở tầng này).
    bang, loi = S.du_lieu(out, MA)
    assert not loi and bang[S.SHEET_BO_BIEN][1][2][21] is None and bang[S.SHEET_BO_BIEN][1][0][5] is None


def test_dinh_dang_va_thuoc_tinh_tep_co_dinh(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    wb = openpyxl.load_workbook(out / S.ten_tep(MA))
    assert wb.properties.created == S.NGAY_TAO and wb.properties.creator == "openpyxl"
    for ws in wb.worksheets:
        assert ws.freeze_panes == "B2"
        td = ws.cell(1, 1)
        assert td.font.b and td.fill.fill_type == "solid" and td.fill.fgColor.rgb.endswith("DDEBF7")
        assert td.alignment.wrap_text and td.alignment.vertical == "top"
        if ws.max_row > 1:
            o = ws.cell(2, 1)
            assert not o.font.b and o.alignment.wrap_text and o.alignment.vertical == "top"
        assert all(ws.column_dimensions[S._so_cot_chu(i)].width == 28 for i in range(1, ws.max_column + 1))


def test_ghi_lan_hai_khong_ghi_lai_khi_da_khop(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    p = out / S.ten_tep(MA)
    truoc = p.read_bytes()
    kq = S.ghi(out, MA)
    assert not kq["da_ghi"] and "đã khớp" in kq["ly_do"]
    assert p.read_bytes() == truoc


def test_tat_dinh_hai_lan_sinh_cung_gia_tri(tmp_path):
    a = _do_ga(tmp_path / "a")
    b = _do_ga(tmp_path / "b")
    S.ghi(a, MA)
    S.ghi(b, MA)
    da, ta, _ = S._doc_xlsx(a / S.ten_tep(MA))
    db, tb, _ = S._doc_xlsx(b / S.ten_tep(MA))
    assert da == db and ta == tb


def test_csv_co_bom_cua_excel_windows_van_doc_dung(tmp_path):
    out = _do_ga(tmp_path, bom=True)
    assert S.ghi(out, MA)["da_ghi"]
    assert S.kiem(out, MA)["trang_thai"] == S.KHOP


# ───────────────────────── (b) kiem bắt lệch ─────────────────────────
def test_kiem_bat_lech_mot_o_sheet_co_khoa(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    _sua_o(out / S.ten_tep(MA), S.SHEET_BO_BIEN, "E3", "Tuổi (năm)")
    kq = S.kiem(out, MA)
    assert kq["trang_thai"] == S.LECH
    assert kq["lech"] == ["Bo_bien_REDCap!E3 [tuoi · Field Label]: tệp «Tuổi (năm)» ≠ nguồn «Tuổi»"]


def test_kiem_bat_lech_mot_o_sheet_theo_vi_tri(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    _sua_o(out / S.ten_tep(MA), S.SHEET_DANH_MUC, "C2", "E11")
    kq = S.kiem(out, MA)
    assert kq["trang_thai"] == S.LECH and kq["lech"] == ["Danh_muc_ma!C2: tệp «E11» ≠ nguồn «E11 (mọi mã con)»"]


def test_kiem_bat_o_bi_xoa_thanh_rong(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    _sua_o(out / S.ten_tep(MA), S.SHEET_PHAI_SINH, "H2", None)
    assert S.kiem(out, MA)["lech"] == ["Bien_phai_sinh!H2 [bmi · nguon]: tệp «» ≠ nguồn «WHO»"]


def test_kiem_bat_nguon_doi_mot_o_trong_md(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    p = out / S.ten_tep_md(MA)
    with p.open("w", encoding="utf-8", newline="\n") as f:
        f.write(MD.replace("| Kết cục phụ |", "| Kết cục chính |"))
    kq = S.kiem(out, MA)
    assert kq["trang_thai"] == S.LECH
    assert kq["lech"] == ["Bo_bien_REDCap!T4 [hba1c · Vai trò]: tệp «Kết cục phụ» ≠ nguồn «Kết cục chính»"]


def test_kiem_bao_dong_thieu_theo_khoa_khong_don_lech(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    wb = openpyxl.load_workbook(out / S.ten_tep(MA))
    wb[S.SHEET_BO_BIEN].delete_rows(3)
    wb.save(out / S.ten_tep(MA))
    lech = S.kiem(out, MA)["lech"]
    assert lech == ["Bo_bien_REDCap: thiếu 1 dòng so với nguồn: ['tuoi']"]


def test_kiem_bao_dong_thua_va_thu_tu_dong(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    p = out / S.ten_tep(MA)
    wb = openpyxl.load_workbook(p)
    ws = wb[S.SHEET_BO_BIEN]
    hang2 = [c.value for c in ws[2]]
    hang3 = [c.value for c in ws[3]]
    for j, v in enumerate(hang3, 1):
        ws.cell(2, j).value = v
    for j, v in enumerate(hang2, 1):
        ws.cell(3, j).value = v
    ws.append(["bien_la"] + [None] * 21)
    wb.save(p)
    lech = S.kiem(out, MA)["lech"]
    assert "Bo_bien_REDCap: thừa 1 dòng không có ở nguồn: ['bien_la']" in lech
    assert "Bo_bien_REDCap: thứ tự dòng khác nguồn" in lech


def test_kiem_bao_thu_tu_sheet_va_tieu_de(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    p = out / S.ten_tep(MA)
    wb = openpyxl.load_workbook(p)
    wb.move_sheet(S.SHEET_ANH_XA, offset=-4)
    wb[S.SHEET_MA_THIEU]["C1"] = "nghia"
    wb.save(p)
    lech = S.kiem(out, MA)["lech"]
    assert lech[0].startswith("thứ tự/tên sheet ")
    assert any(x.startswith("Ma_thieu: tiêu đề cột ") for x in lech)


def test_kiem_tep_hong_la_lech_khong_phai_khop(tmp_path):
    out = _do_ga(tmp_path)
    (out / S.ten_tep(MA)).write_bytes(b"khong phai zip")
    kq = S.kiem(out, MA)
    assert kq["trang_thai"] == S.LECH and "không mở được" in kq["lech"][0]


def test_ghi_sua_lai_tep_lech_ve_khop(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    _sua_o(out / S.ten_tep(MA), S.SHEET_BO_BIEN, "E3", "sai")
    assert S.ghi(out, MA)["da_ghi"]
    assert S.kiem(out, MA)["trang_thai"] == S.KHOP


# ───────────────────────── (c) nguồn mâu thuẫn / đổi khuôn ⇒ dừng ─────────────────────────
@pytest.mark.parametrize("sua, mau_loi", [
    (lambda md: md.replace("| `hba1c` |", "| `hba1c_khac` |"), "nguồn tự mâu thuẫn"),
    (lambda md: md.replace("| Mã chuẩn |", "| Mã |"), "thiếu cột ['Mã chuẩn']"),
    (lambda md: md.replace("| `tuoi` |", "| `record_id` |"), "xuất hiện hơn một lần"),
    (lambda md: md.replace("| KHÔNG tính là |", "| Không tính |"), "khác khuôn"),
    (lambda md: md.replace("| ATC (WHO) |", "| ATC (WHO) | thừa |"), "có 5 ô, tiêu đề có 4"),
    (lambda md: md.replace("## 8. Danh mục mã", "## 8. Bảng mã"), "không có mục «Danh mục mã»"),
])
def test_nguon_md_mau_thuan_dung_khong_ghi(tmp_path, sua, mau_loi):
    out = _do_ga(tmp_path, md=sua(MD))
    kq = S.ghi(out, MA)
    assert not kq["da_ghi"] and any(mau_loi in x for x in kq["loi"]), kq["loi"]
    assert not (out / S.ten_tep(MA)).exists()  # không ghi tệp dở


def test_csv_thua_bien_khong_co_o_md_dung(tmp_path):
    out = _do_ga(tmp_path, bo_bien=BO_BIEN + [["bmi_tay"] + [""] * 17])
    kq = S.ghi(out, MA)
    assert any("có ở _bo-bien-rieng.csv mà không có ở bảng bộ biến" in x and "bmi_tay" in x for x in kq["loi"])
    assert not (out / S.ten_tep(MA)).exists()


def test_csv_doi_khuon_hoac_thieu_dung(tmp_path):
    out = _do_ga(tmp_path)
    _ghi_csv(out / S.TEP_MA_THIEU, ["bien", "ma", "nhan"], [["*", "KGHS", "x"]])
    (out / S.TEP_PHAI_SINH).unlink()
    kq = S.ghi(out, MA)
    assert any("_ma-thieu-theo-bien.csv: tiêu đề khác khuôn" in x for x in kq["loi"])
    assert any("thiếu _bien-phai-sinh.csv" in x for x in kq["loi"])


def test_kiem_nguon_loi_la_chua_do_duoc_khong_xanh(tmp_path):
    out = _do_ga(tmp_path)
    S.ghi(out, MA)
    (out / S.TEP_MA_THIEU).unlink()
    kq = S.kiem(out, MA)
    assert kq["trang_thai"] == S.NGUON_LOI and "chưa đo được" in kq["ly_do"]


# ───────────────────────── (d) bảng .md chưa duyệt ⇒ từ chối ─────────────────────────
def test_bang_may_soan_chua_duyet_bi_tu_choi(tmp_path):
    md_may = MD.replace("# Bộ biến số đề tài tổng hợp\n",
                        "# Bộ biến số đề tài tổng hợp\n\n<!-- TRANG-THAI:BAT-DAU -->\n> **[CẦN PI DUYỆT]**\n"
                        "<!-- TRANG-THAI:KET-THUC -->\n\n<!-- BANG-BIEN-G3: may-soan ngay=2026-12-02 "
                        "dau_nguon=0123456789abcdef dau_soan=0000000000000000 dau_khung=0000000000000000 -->\n")
    out = _do_ga(tmp_path, md=md_may)
    kq = S.ghi(out, MA)
    assert not kq["da_ghi"] and any("chưa là nguồn người duyệt" in x for x in kq["loi"]), kq
    assert not (out / S.ten_tep(MA)).exists()


def test_bang_nguoi_soan_la_nguon_duyet_duong_that(tmp_path):
    out = _do_ga(tmp_path)  # bảng không có dấu máy soạn = người soạn (NGUOI_SOAN)
    assert S.ghi(out, MA, kiem_duyet=True)["da_ghi"]


def test_thieu_md_dung(tmp_path):
    out = _do_ga(tmp_path)
    (out / S.ten_tep_md(MA)).unlink()
    kq = S.ghi(out, MA)
    assert not kq["da_ghi"] and "thiếu G3_BO_BIEN_SO_" in kq["loi"][0]


# ───────────────────────── (e) không có xlsx ⇒ không áp dụng; mã thoát CLI ─────────────────────────
def test_khong_co_xlsx_la_khong_ap_dung(tmp_path):
    out = _do_ga(tmp_path)
    kq = S.kiem(out, MA)
    assert kq["trang_thai"] == S.KHONG_AP_DUNG and not kq["lech"]


def test_ma_thoat_cli(tmp_path, monkeypatch, capsys):
    out = _do_ga(tmp_path)
    monkeypatch.setattr(S, "BASE", tmp_path)
    assert S.main(["kiem", "--study", MA]) == 0  # chưa có xlsx: không áp dụng
    assert "⚪ KHONG_AP_DUNG" in capsys.readouterr().out
    assert S.main(["ghi", "--study", MA]) == 0
    assert S.main(["kiem", "--study", MA, "--json"]) == 0
    _sua_o(out / S.ten_tep(MA), S.SHEET_BO_BIEN, "A2", "rec")
    assert S.main(["kiem", "--study", MA]) == 1
    (out / S.TEP_MA_THIEU).unlink()
    assert S.main(["kiem", "--study", MA]) == 2
    assert S.main(["ghi", "--study", MA]) == 2


# ───────────────────────── (f) dữ liệu thật ─────────────────────────
def test_xlsx_bo_bien_that_khop_nguon_tung_o():
    """Mọi xlsx bộ biến của hai đề tài thật phải khớp nguồn đã duyệt. Đỏ ⇒ chạy
    `python3 tools/sinh_bo_bien_xlsx.py ghi --study <mã>`; nguồn lỗi ⇒ sửa nguồn, không nới chốt."""
    co = {ma: [p.name for p in DTM.ho_so_that(ma).glob("G3_BO_BIEN_SO_*.xlsx")] for ma in (DTM.BTM, DTM.C1A)}
    assert co[DTM.BTM], "BTM đã xuất bản xlsx (02/12/2026) — mất tệp là đổi hồ sơ"
    for ma, ten in co.items():
        assert ten in ([], [S.ten_tep(ma)])
        if ten:
            kq = S.kiem(DTM.ho_so_that(ma), ma)
            assert kq["trang_thai"] == S.KHOP, kq["loi"] + kq["lech"]
