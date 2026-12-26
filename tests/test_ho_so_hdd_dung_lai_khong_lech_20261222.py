"""22/12/2026 — dựng lại hồ sơ Hội đồng Đạo đức không được làm mất các chỗ đã đúng trong gói nộp.

So gói nộp 22/12 (chỉnh tay ngoài công cụ) với bản công cụ dựng từ CÙNG nguồn thấy năm chỗ công cụ làm lệch: bìa in
«C1A» thay «C1a»; Phụ lục 11 mục 6(f) còn «[CẦN BỔ SUNG] năm» dù đề cương ghi rõ «không ấn định số năm»; bìa hồ sơ không
theo quy trình nộp; mục «người hướng dẫn» để trống dù không phải đề tài học viên; chữ «PAGE 1» của mẫu in giữa trang."""
from __future__ import annotations

import sys
from pathlib import Path

import docx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_ho_so_nguon_chung_20261122 as TNC  # noqa: E402

HDD, HSC, STUDY = TNC.HDD, TNC.HSC, TNC.STUDY
de_tai = TNC.de_tai  # dùng lại đề tài giả đủ nguồn

HAN_LUU_CU = "tệp số liệu được lưu 2 năm kể từ ngày nghiệm thu, quá hạn thì hủy có biên bản."
HAN_LUU_MOI = "không ấn định số năm; số liệu chỉ được lưu trong thời gian cần cho mục đích nghiên cứu."
G2_CU, G2_MOI = "lưu 2 năm sau kết thúc nghiên cứu.", "không ấn định số năm, rà soát mỗi năm một lần."


def _doi(goc: Path, ten: str, cu: str, moi: str) -> None:
    p = goc / STUDY / f"{ten}_{STUDY}.md"
    van = p.read_text(encoding="utf-8")
    assert van.count(cu) == 1
    p.write_text(van.replace(cu, moi), encoding="utf-8", newline="\n")


@pytest.mark.parametrize("ten, mong", [
    ("Khoa Khám bệnh C1a, Trung tâm C1, Bệnh viện 175", "KHOA KHÁM BỆNH C1a, TRUNG TÂM C1, BỆNH VIỆN 175"),
    ("Tỷ lệ HbA1c tại C1a", "TỶ LỆ HBA1C TẠI C1a"),
    ("đái tháo đường típ 2", "ĐÁI THÁO ĐƯỜNG TÍP 2"),
])
def test_ten_de_tai_in_hoa_giu_ky_hieu_don_vi(ten: str, mong: str) -> None:
    assert HDD.in_hoa_ten_de_tai(ten) == mong


def test_khong_an_dinh_so_nam_vao_bieu_mau_va_khop_doi_chieu(de_tai, capsys) -> None:
    goc = de_tai()
    _doi(goc, "DE_CUONG_NOP_HOI_DONG", HAN_LUU_CU, HAN_LUU_MOI)
    _doi(goc, "G2_A3_ETHICS_PACKAGE", G2_CU, G2_MOI)
    assert TNC._chay_hdd(goc, "trich", "--ghi", "--ghi-de") == 0
    assert TNC._chay_hdd(goc, "dung", "--quy-trinh", "day_du", "--ghi") == 0
    ra = goc / STUDY / "ho_so_hdd" / f"MAU7_PHU_LUC_11_PHIEU_QUY_TRINH_DAY_DU_{STUDY}.docx"
    van = "\n".join(HDD._van_ban_docx(ra))
    assert "lưu trữ trong thời gian cần cho mục đích nghiên cứu, không ấn định số năm" in van
    assert "CẦN BỔ SUNG" not in van and "____ năm" not in van
    capsys.readouterr()
    TNC._chay_hdd(goc, "kiem")
    out = capsys.readouterr().out
    assert "lệch 0" in out and "] quản trị dữ liệu" not in out, "ba tài liệu phải khớp, không phải «không đo được»"


@pytest.mark.parametrize("ten, cu, moi", [("G2_A3_ETHICS_PACKAGE", G2_CU, G2_CU)])
def test_mot_tai_lieu_con_ghi_so_nam_la_lech(de_tai, capsys, ten, cu, moi) -> None:
    """Đề cương không ấn định số năm mà gói G2 vẫn ghi «lưu 2 năm» ⇒ LỆCH, không phải «không đo được»."""
    goc = de_tai()
    _doi(goc, "DE_CUONG_NOP_HOI_DONG", HAN_LUU_CU, HAN_LUU_MOI)
    assert TNC._chay_hdd(goc, "trich", "--ghi", "--ghi-de") == 0
    capsys.readouterr()
    assert TNC._chay_hdd(goc, "kiem") == 1
    out = capsys.readouterr().out
    assert "đề cương không ấn định số năm lưu, tài liệu này ghi: [2]" in out


def _bia(tmp_path: Path, quy_trinh: str, hoc_vien: bool | None) -> list[str]:
    mau = tmp_path / "bia.docx"
    d = docx.Document()
    for t in ("TÊN ĐỀ TÀI", "Hồ sơ đăng ký gồm:", "4. Bản sao Quyết định phân công người hướng dẫn đề tài.",
              "5. Phiếu thông tin xem xét đạo đức theo qui trình rút gọn (đầy đủ).", " PAGE 1",
              "TP. HỒ CHÍ MINH, 20…"):
        d.add_paragraph(t)
    d.save(str(mau))
    ra = tmp_path / "ra.docx"
    tinh_chat = {"hoc_vien_sau_dai_hoc": hoc_vien, "sinh_vien_dai_hoc": hoc_vien}
    HDD.dung_bia(mau, ra, {"bia": {"ten_de_tai": "Khảo sát tại C1a", "nam_nop": "2026"},
                           "phu_luc_11": {"tinh_chat": tinh_chat}}, HDD._NhatKyMau("bia"), quy_trinh)
    return [p.text for p in docx.Document(str(ra)).paragraphs]


def test_bia_theo_quy_trinh_va_tinh_chat_de_tai(tmp_path: Path) -> None:
    van = _bia(tmp_path, "rut_gon", False)
    assert "KHẢO SÁT TẠI C1a" in van
    assert not [t for t in van if "PAGE" in t], "chữ «PAGE 1» của mẫu không được in ra ở bìa"
    dong_4 = next(t for t in van if t.startswith("4. Bản sao Quyết định phân công người hướng dẫn đề tài"))
    assert dong_4.endswith("(không áp dụng, không phải đề tài của học viên).")
    assert "5. Bảng kiểm lựa chọn qui trình xem xét đạo đức (qui trình rút gọn)." in van
    assert "5. Phiếu thông tin xem xét đạo đức theo qui trình đầy đủ." in _bia(tmp_path, "day_du", False)


@pytest.mark.parametrize("hoc_vien", [True, None])
def test_bia_giu_dong_nguoi_huong_dan_khi_la_hoc_vien_hoac_chua_ro(tmp_path: Path, hoc_vien) -> None:
    van = _bia(tmp_path, "ca_hai", hoc_vien)
    assert "4. Bản sao Quyết định phân công người hướng dẫn đề tài." in van
    assert "5. Phiếu thông tin xem xét đạo đức theo qui trình rút gọn (đầy đủ)." in van  # chưa chọn quy trình


def test_bo_chu_page_cua_mau_nhung_khong_dung_doan_khac(tmp_path: Path) -> None:
    d = docx.Document()
    for t in (" PAGE 1", "PAGE  12", "Trang PAGE 1 của phiếu", "Nội dung"):
        d.add_paragraph(t)
    o = d.add_table(rows=1, cols=1).cell(0, 0)
    o.paragraphs[0].text = " PAGE 8"
    assert HDD.bo_vet_so_trang(d) == 3
    assert [p.text for p in d.paragraphs] == ["Trang PAGE 1 của phiếu", "Nội dung"]
    assert len(o.paragraphs) == 1 and o.paragraphs[0].text == "", "ô bảng phải còn ít nhất một đoạn"
