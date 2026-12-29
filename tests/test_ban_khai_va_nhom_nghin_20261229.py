"""29/12/2026 — đối chiếu đề cương với bộ nộp Hội đồng thấy bốn chỗ bộ sinh làm sai hoặc bỏ sót.

1. Đề cương hứa nộp bản khai quan hệ của từng thành viên, bộ nộp không có tờ nào.
2. Bản Word in «200 đến 5,000 mg/g» trong khi nguồn viết «5.000»: nhóm nghìn bị đọc thành số thập phân.
3. Thuyết minh ghi tên đơn vị công tác theo lý lịch cá nhân, khác tên đã ghim mà đề cương và hai đơn đang dùng.
4. Mẫu 4 đến Mẫu 7 và đơn miễn đồng thuận ra khổ Letter; bìa hồ sơ đăng ký tràn sang trang hai."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import docx
import pytest
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import chuan_trinh_bay as CTB  # noqa: E402
import ho_so_dtcs_bvqy175 as DTCS  # noqa: E402
import test_ho_so_hdd_bvqy175_20261119 as T19  # noqa: E402
import test_ho_so_nguon_chung_20261122 as TNC  # noqa: E402

hs = T19.hs
thu_muc_mau_gia = T19.thu_muc_mau_gia
de_tai_du_nguon = TNC.de_tai
STUDY = "de-tai-gia-ban-khai"
HUA = ("\n\n## 2.7. Đạo đức\n\n- Ai làm đề tài này cũng có bản khai quan hệ tài chính và phi tài chính, nộp kèm hồ sơ;"
       " tờ khai hỏi thêm quan hệ công tác của từng người với chủ nhiệm.\n"
       "- Phần mềm hỗ trợ: công cụ được dùng ở các khâu soạn bản nháp và soát lỗi chính tả. Tên công cụ, mục đích sử"
       " dụng: xem bản khai của chủ nhiệm.\n")
CAN_BO = """

# DANH SÁCH CÁC CÁN BỘ THAM GIA THỰC HIỆN ĐỀ TÀI

| STT | Chức danh, họ và tên | Đơn vị công tác | Nhiệm vụ trong đề tài |
|---|---|---|---|
| 1 | BS. Người Giả | Khoa Giả, Bệnh viện Giả | Chủ nhiệm đề tài |
| 2 | ……… | ……… | Quản lý dữ liệu |
| 3 | ……… | ……… | Thành viên hội đồng chuyên gia (5 người) |
"""


@pytest.fixture(autouse=True)
def _khong_doc_so_that(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EBM_HO_SO_CA_NHAN_BVQY175", str(tmp_path / "khong_co_so_ly_lich"))


def _de_tai(tmp_path: Path, them: str) -> Path:
    goc = T19._tao_de_tai_hoi_cuu(tmp_path, STUDY)
    dc = goc / STUDY / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md"
    dc.write_text(dc.read_text(encoding="utf-8") + them, encoding="utf-8", newline="\n")
    meta = goc / STUDY / "study_meta.json"
    d = json.loads(meta.read_text(encoding="utf-8"))
    d["gate_params"]["G2"]["coi"] = {"structural": "Chủ nhiệm là bác sĩ của khoa được đánh giá."}
    meta.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")
    return goc


# --- 1. Bản khai của từng thành viên -------------------------------------------------------------------------------

def test_de_cuong_hua_ban_khai_thi_ho_so_co_du_to_va_ke_ten(tmp_path: Path, thu_muc_mau_gia: Path) -> None:
    goc = _de_tai(tmp_path, CAN_BO + HUA)
    T19._trich(goc, STUDY)
    T19._dung(goc, STUDY)
    ra = goc / STUDY / "ho_so_hdd"
    to = sorted(ra.glob("BAN_KHAI_QUAN_HE_*.docx"))
    assert [p.name[-7:] for p in to] == ["_01.docx"[-7:], "_02.docx"[-7:]], "hội đồng chuyên gia không có tờ khai"
    chu_nhiem, quan_ly = T19._chu(to[0]), T19._chu(to[1])
    assert "Vai trò trong đề tài: Chủ nhiệm đề tài" in chu_nhiem and "Vai trò trong đề tài: Quản lý dữ liệu" in quan_ly
    assert "Chủ nhiệm là bác sĩ của khoa được đánh giá." in chu_nhiem
    assert "Mục đích sử dụng: soạn bản nháp và soát lỗi chính tả." in chu_nhiem and "Tên công cụ" not in quan_ly
    assert "Là cấp dưới của chủ nhiệm đề tài" in quan_ly and "Là cấp dưới của chủ nhiệm đề tài" not in chu_nhiem
    for muc in hs.MUC_BAN_KHAI:
        assert muc in chu_nhiem and muc in quan_ly
    assert "☒" not in chu_nhiem + quan_ly, "ô đánh dấu là cam kết của người khai, máy không đánh thay"
    assert "[" not in chu_nhiem + quan_ly, "không còn dấu nội bộ"
    assert hs.NHAN_BAN_KHAI in T19._chu(next(ra.glob("MAU4_*.docx")))
    assert f"9. {hs.NHAN_BAN_KHAI}." in T19._chu(next(ra.glob("MAU3_*.docx")))
    assert hs.NHAN_BAN_KHAI not in T19._chu(next(ra.glob("MAU2_*.docx")))
    danh_muc = next(ra.glob("DANH_MUC_*.md")).read_text(encoding="utf-8")
    assert f"9. {hs.NHAN_BAN_KHAI} — đã soạn" in danh_muc and "tự đánh dấu 13 mục, ký và ghi ngày" in danh_muc


@pytest.mark.parametrize("them,co", [
    ("", False),
    ("- Người soạn cam kết không đưa dữ liệu người bệnh lên phần mềm hỗ trợ.\n",
     True)])
def test_cam_ket_khong_dua_du_lieu_chi_in_khi_de_cuong_co_cau_do(tmp_path: Path, thu_muc_mau_gia: Path, them: str,
                                                                 co: bool) -> None:
    goc = _de_tai(tmp_path, CAN_BO + HUA + them)
    T19._trich(goc, STUDY)
    T19._dung(goc, STUDY)
    chu_nhiem = T19._chu(sorted((goc / STUDY / "ho_so_hdd").glob("BAN_KHAI_QUAN_HE_*.docx"))[0])
    assert ("Không đưa dữ liệu người bệnh vào công cụ." in chu_nhiem) is co


def test_de_cuong_khong_hua_thi_khong_sinh_to_khai(tmp_path: Path, thu_muc_mau_gia: Path) -> None:
    goc = _de_tai(tmp_path, CAN_BO)
    T19._trich(goc, STUDY)
    T19._dung(goc, STUDY)
    ra = goc / STUDY / "ho_so_hdd"
    assert not list(ra.glob("BAN_KHAI_*"))
    assert hs.NHAN_BAN_KHAI not in T19._chu(next(ra.glob("MAU3_*.docx"))) + T19._chu(next(ra.glob("MAU4_*.docx")))


def test_de_cuong_het_hua_thi_to_cu_duoc_doi_vao_sao_luu(tmp_path: Path, thu_muc_mau_gia: Path) -> None:
    goc = _de_tai(tmp_path, CAN_BO + HUA)
    tep = T19._trich(goc, STUDY)
    T19._dung(goc, STUDY)
    dc = goc / STUDY / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md"
    dc.write_text(dc.read_text(encoding="utf-8").replace(HUA, ""), encoding="utf-8", newline="\n")
    T19._sua_json(tep, lambda d: d.pop("ban_khai_quan_he"))
    T19._dung(goc, STUDY)
    ra = goc / STUDY / "ho_so_hdd"
    assert not list(ra.glob("BAN_KHAI_*")) and len(list((ra / "_sao_luu").glob("BAN_KHAI_*"))) == 2


def test_kiem_bao_khi_hua_ma_ho_so_thieu(tmp_path: Path, thu_muc_mau_gia: Path, capsys) -> None:
    goc = _de_tai(tmp_path, CAN_BO + HUA)
    tep = T19._trich(goc, STUDY)
    T19._dung(goc, STUDY)
    capsys.readouterr()
    T19._kiem(goc, STUDY)
    assert "Bản khai quan hệ" not in capsys.readouterr().out
    next((goc / STUDY / "ho_so_hdd").glob("BAN_KHAI_*_02.docx")).unlink()
    T19._kiem(goc, STUDY)
    assert "Bản khai quan hệ — quản lý dữ liệu" in capsys.readouterr().out, "mất một tờ phải báo đúng tên vai"
    T19._sua_json(tep, lambda d: d.pop("ban_khai_quan_he"))  # tệp dữ liệu lập trước khi có luật này
    T19._kiem(goc, STUDY)
    assert "Bản khai quan hệ — quản lý dữ liệu" in capsys.readouterr().out, "tệp dữ liệu cũ vẫn phải bị đòi đủ tờ"


# --- 2. Nhóm nghìn trước đơn vị ------------------------------------------------------------------------------------

@pytest.mark.parametrize("vao, ra", [
    ("người có tỷ số từ 200 đến 5.000 mg/g", "người có tỷ số từ 200 đến 5.000 mg/g"),
    ("uống metformin 1.000 mg mỗi ngày", "uống metformin 1.000 mg mỗi ngày"),
    ("truyền 1.500 mL trong hai giờ", "truyền 1.500 mL trong hai giờ"),
    ("vitamin D 50.000 IU mỗi tuần", "vitamin D 50.000 IU mỗi tuần"),
    ("digoxin 0.125 mg mỗi ngày", "digoxin 0,125 mg mỗi ngày"),
    ("tỷ lệ là 12.5% ở nhóm một", "tỷ lệ là 12,5% ở nhóm một"),
    ("liều đầu là 2.25 mg mỗi ngày", "liều đầu là 2,25 mg mỗi ngày"),
    ("nồng độ đo được 1.2345 mmol/L", "nồng độ đo được 1,2345 mmol/L"),
])
def test_nhom_nghin_truoc_don_vi_giu_nguyen(vao: str, ra: str) -> None:
    dau, cuoi = "Theo hồ sơ bệnh án của người bệnh, ", ", được bác sĩ điều trị ghi lại đầy đủ."
    assert CTB.chuan_hoa_chu_vn(dau + vao + cuoi) == dau + ra + cuoi


# --- 3. Tên đơn vị công tác ----------------------------------------------------------------------------------------

def test_don_vi_da_ghim_thang_ly_lich_ca_nhan() -> None:
    ly_lich = {"cong_tac": [{"thoi_gian": "2020 đến nay", "vi_tri": "Bác sĩ", "to_chuc": "Khoa Cũ"}],
               "noi_lam_viec": {"ten_to_chuc": "Trung tâm Cũ"}}
    ghim = {"ho_ten": "Người Giả", "to_chuc": "Khoa Mới C1a, Trung tâm Mới", "to_chuc_da_ghim": True}
    assert DTCS.hien_thi_ca_nhan(ly_lich, ghim)["don_vi"] == "Khoa Mới C1a, Trung tâm Mới"
    chua_ghim = {"ho_ten": "Người Giả", "to_chuc": "Khoa chủ trì"}
    assert DTCS.hien_thi_ca_nhan(ly_lich, chua_ghim)["don_vi"] == "Khoa Cũ, Trung tâm Cũ"
    assert DTCS.hien_thi_ca_nhan({}, chua_ghim)["don_vi"] == "Khoa chủ trì"


def test_luot_trich_ghim_ten_don_vi_cua_de_tai(de_tai_du_nguon) -> None:
    """Đi trọn lượt trích: tên ở hồ sơ đề tài phải thắng lý lịch, không chỉ khi người gọi tự đặt cờ."""
    goc = de_tai_du_nguon()
    assert TNC._chay_dtcs(goc, "trich", "--ghi") == 0
    chu_nhiem = TNC._json_dtcs(goc)["nhan_su"][0]
    ly_lich = TNC.SO["nguoi"]["tran-thi-gia"]
    da_ghim = DTCS.don_vi_ngan(TNC.DV_CONG_TAC)
    theo_ly_lich = DTCS.hien_thi_ca_nhan(ly_lich, {"ho_ten": chu_nhiem["ho_ten"]})["don_vi"]
    assert da_ghim != theo_ly_lich, "hai nguồn trùng tên thì phép thử không phân biệt được"
    assert DTCS.hien_thi_ca_nhan(ly_lich, chu_nhiem)["don_vi"] == da_ghim


# --- 4. Khổ giấy và bìa --------------------------------------------------------------------------------------------

def test_kho_letter_thanh_a4_giu_be_ngang_vung_chu() -> None:
    d = docx.Document()
    s = d.sections[0]
    truoc = s.page_width - s.left_margin - s.right_margin
    assert abs(s.page_width - Cm(21.59)) < Cm(0.05), "mẫu trắng của thư viện là khổ Letter"
    assert hs.dat_kho_a4(d) == 1
    assert abs(s.page_width - Cm(21.0)) < Cm(0.01) and abs(s.page_height - Cm(29.7)) < Cm(0.01)
    assert abs((s.page_width - s.left_margin - s.right_margin) - truoc) < Cm(0.01)
    assert hs.dat_kho_a4(d) == 0, "trang đã A4 thì để nguyên"


def test_moi_to_nop_deu_kho_a4(tmp_path: Path, thu_muc_mau_gia: Path) -> None:
    goc = _de_tai(tmp_path, CAN_BO + HUA)
    T19._trich(goc, STUDY)
    T19._dung(goc, STUDY, "ca_hai")
    sai = [p.name for p in (goc / STUDY / "ho_so_hdd").glob("*.docx") for s in docx.Document(str(p)).sections
           if abs(s.page_width - Cm(21.0)) > Cm(0.1) or abs(s.page_height - Cm(29.7)) > Cm(0.1)]
    assert sai == []


def _bia(trong_giua: int, trong_cuoi: int, cach: int) -> docx.document.Document:
    d = docx.Document()
    d.add_paragraph("BỆNH VIỆN GIẢ")
    d.add_paragraph("HỒ SƠ ĐĂNG KÝ").paragraph_format.space_before = Pt(cach)
    for _ in range(trong_giua):
        d.add_paragraph("")
    d.add_paragraph("Hồ sơ gồm:")
    for _ in range(trong_cuoi):
        d.add_paragraph("")
    d.add_paragraph("TP. HỒ CHÍ MINH, 2026")
    return d


def test_bia_bot_dong_trong_o_giua_khi_cuoi_bia_da_het() -> None:
    d = _bia(trong_giua=6, trong_cuoi=2, cach=108)
    assert hs.giu_bia_mot_trang(d, hs._tong_so_dong(d) - 3) == 3
    van = [p.text for p in d.paragraphs]
    assert van.count("") == 5 and van[-2] == "", "còn ít nhất một dòng trống trên dòng cuối"
    assert d.paragraphs[1].paragraph_format.space_before == Pt(108), "còn dòng trống để bớt thì không thu khoảng cách"


def test_bia_het_dong_trong_thi_thu_khoang_trang_truoc_tieu_de() -> None:
    d = _bia(trong_giua=2, trong_cuoi=1, cach=108)
    assert hs.giu_bia_mot_trang(d, hs._tong_so_dong(d) - 2) == 0
    assert d.paragraphs[1].paragraph_format.space_before == Pt(48)
    d = _bia(trong_giua=2, trong_cuoi=1, cach=108)
    hs.giu_bia_mot_trang(d, hs._tong_so_dong(d) - 9)
    assert d.paragraphs[1].paragraph_format.space_before == Pt(24), "không thu quá mức tối thiểu"


# --- 5. Dòng trống mẫu chừa để viết tay ----------------------------------------------------------------------------

def _khoi(d) -> list[str]:
    return [c.text if hasattr(c, "text") else "<bảng>" for c in d.iter_inner_content()]


def test_dong_trong_cuoi_tep_khong_de_ra_trang_trang() -> None:
    d = docx.Document()
    d.add_paragraph("Nội dung")
    d.add_table(rows=1, cols=1).cell(0, 0).text = "Chữ ký"
    for _ in range(9):
        d.add_paragraph("")
    assert hs.thu_dong_trong(d) == 8
    assert _khoi(d) == ["Nội dung", "<bảng>", ""], "Word cần một đoạn sau bảng cuối tệp"
    assert d.paragraphs[-1].paragraph_format.line_spacing == Pt(1), "đoạn cuối không được cao thêm một dòng"
    d.add_paragraph("Câu cuối")
    d.add_paragraph("")
    assert hs.thu_dong_trong(d) == 1 and _khoi(d)[-1] == "Câu cuối"


def test_bieu_mau_bot_dong_trong_phan_khai_nhung_giu_cho_ky() -> None:
    d = docx.Document()

    def them(chu: str, trong: int) -> None:
        d.add_paragraph(chu)
        for _ in range(trong):
            d.add_paragraph("")
    them("PHẦN HAI", 11)
    them("Họ tên và thông tin về các nghiên cứu viên khác", 0)
    them("Ghi khi có phân công", 19)
    them("PHẦN BA", 1)
    them("Ý KIẾN CỦA CHỦ TỊCH HỘI ĐỒNG", 0)
    them("Ý kiến nhận xét", 20)
    them("(Ký và ghi rõ họ tên)", 19)
    d.add_paragraph("Lưu ý: câu cuối của mẫu")
    ngat = d.paragraphs[3]
    ngat.paragraph_format.page_break_before = True
    hs.thu_dong_trong(d, bieu_mau=True)
    chu = _khoi(d)
    khoang = {c: next((i for i, x in enumerate(chu[chu.index(c) + 1:]) if x), 0) for c in chu if c}
    assert khoang["PHẦN HAI"] <= 5, "hai dòng ở mỗi bên của đoạn ngắt trang"
    assert khoang["Ghi khi có phân công"] == 6, "còn chỗ viết tên người được phân công"
    assert khoang["Ý kiến nhận xét"] == 16, "Hội đồng vẫn đủ chỗ viết tay"
    assert khoang["(Ký và ghi rõ họ tên)"] == 5
    assert any(p.paragraph_format.page_break_before for p in d.paragraphs), "đoạn ngắt trang không bị bỏ"


# --- 6. Ngắt dòng tay trong đoạn căn đều ---------------------------------------------------------------------------

def test_dong_ngat_tay_khong_bi_keo_gian() -> None:
    """Mọi tệp Word qua cửa ra chung mang cờ «không giãn dòng kết thúc bằng ngắt dòng tay», đúng thứ tự OOXML."""
    d = docx.Document()
    CTB.lam_sach_tai_lieu(d)
    ten = [e.tag.rpartition("}")[2] for e in d.settings.element]
    compat = d.settings.element.find(qn("w:compat"))
    co = [e.tag.rpartition("}")[2] for e in compat]
    assert co.count("doNotExpandShiftReturn") == 1
    sau = [i for i, c in enumerate(co) if c in ("useFELayout", "compatSetting")]
    assert co.index("doNotExpandShiftReturn") < min(sau or [len(co)])
    assert ten.index("compat") < min(i for i, c in enumerate(ten) if c in ("rsids", "mathPr", "themeFontLang"))
    assert CTB.khong_gian_dong_ngat_tay(d) is False, "chạy lại không ghi thêm cờ"
    d.settings.element.remove(compat)
    assert CTB.khong_gian_dong_ngat_tay(d) is True
    ten = [e.tag.rpartition("}")[2] for e in d.settings.element]
    assert ten.index("compat") < min(i for i, c in enumerate(ten) if c in ("rsids", "mathPr", "themeFontLang"))
