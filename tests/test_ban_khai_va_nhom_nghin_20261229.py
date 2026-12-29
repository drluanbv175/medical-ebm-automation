"""29/12/2026 — đối chiếu đề cương với bộ nộp Hội đồng, rồi xem từng trang in, thấy bộ sinh làm sai hoặc bỏ sót.

1. Đề cương hứa nộp bản khai quan hệ của từng thành viên, bộ nộp không có tờ nào.
2. Bản Word in «200 đến 5,000 mg/g» trong khi nguồn viết «5.000»: nhóm nghìn bị đọc thành số thập phân.
3. Thuyết minh ghi tên đơn vị công tác theo lý lịch cá nhân, khác tên đã ghim mà đề cương và hai đơn đang dùng.
4. Mẫu 4 đến Mẫu 7 và đơn miễn đồng thuận ra khổ Letter; bìa hồ sơ đăng ký tràn sang trang hai.
5. Phiếu thu thập ở Quyển 2 chia đều các cột: cột số câu rộng bằng cột nội dung, khác bản trong đề cương.
6. Lý lịch khoa học có hai ô vuông nổi đè lên chữ; đơn đăng ký có dòng bị kéo giãn; phiếu đề xuất dư một trang.
7. Mục 8 của phiếu quy trình đầy đủ khai «không có lợi ích tài chính» thay chủ nhiệm và cả người chưa phân công."""
from __future__ import annotations

import json
import re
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


# --- 7. Phiếu thu thập in riêng ở Quyển 2 -------------------------------------------------------------------------

def test_phieu_thu_thap_chia_cot_nhu_de_cuong(tmp_path: Path, thu_muc_mau_gia: Path) -> None:
    """Cùng một bảng thì hai quyển chia cột như nhau; phiếu không mang lời cảnh báo dành cho hồ sơ tạp chí."""
    import md2docx_vn as MD  # noqa: PLC0415

    goc = _de_tai(tmp_path, "")
    d = {"meta": {"study": STUDY, "title": "Đề tài giả"}, "phieu_thu_thap": {}}
    phieu, thieu = hs.dung_phieu_thu_thap(goc, tmp_path / "phieu.docx", d)
    assert phieu is not None and not thieu
    dc = MD.markdown_to_docx((goc / STUDY / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md").read_text(encoding="utf-8"),
                             tmp_path / "de_cuong.docx", khuon_bvqy175=True)

    def cot(p: Path) -> list[int]:
        bang = next(t for t in docx.Document(str(p)).tables if t.cell(0, 0).text.strip() == "STT")
        return [int(c.width) for c in bang.rows[0].cells]

    assert cot(phieu) == cot(dc)
    assert cot(phieu)[0] < cot(phieu)[1], "cột số thứ tự chỉ rộng vừa chữ"
    assert "CẦN XÁC MINH" not in "\n".join(p.text for p in docx.Document(str(phieu)).paragraphs)


def test_hang_tieu_de_bang_di_cung_hang_du_lieu_dau(tmp_path: Path) -> None:
    """Bảng dài trong đề cương: hàng tiêu đề không đứng một mình ở cuối trang, các hàng sau vẫn ngắt trang tự do."""
    import md2docx_vn as MD  # noqa: PLC0415

    md = "| Mã | Nội dung |\n|---|---|\n" + "".join(f"| b{i} | Dòng thứ {i} |\n" for i in range(9))
    ra = MD.markdown_to_docx(md, tmp_path / "bang.docx", khuon_bvqy175=True)
    bang = docx.Document(str(ra)).tables[0]
    giu = [[o.paragraphs[0].paragraph_format.keep_with_next for o in h.cells] for h in bang.rows]
    assert giu[0] == [True, True]
    assert not any(x for hang in giu[1:] for x in hang)


def test_de_muc_khong_nam_le_cuoi_trang(tmp_path: Path) -> None:
    """Đề mục mọi cấp đi cùng nội dung ngay sau nó; đoạn văn thường thì không bị ràng buộc."""
    import md2docx_vn as MD  # noqa: PLC0415

    md = "# Chương giả\n\nCâu mở.\n\n## 3.1. Mục giả\n\nCâu giữa.\n\n### 3.1.1. Mục con\n\nCâu cuối.\n"
    ra = MD.markdown_to_docx(md, tmp_path / "muc.docx", khuon_bvqy175=True)
    giu = {p.text: bool(p.paragraph_format.keep_with_next) for p in docx.Document(str(ra)).paragraphs if p.text}
    de_muc = {k for k in giu if k.casefold() == "chương giả" or k.startswith("3.1.")}
    assert len(de_muc) == 3 and all(giu[k] for k in de_muc)
    assert not any(giu[k] for k in ("Câu mở.", "Câu giữa.", "Câu cuối."))


def test_de_muc_cua_bieu_mau_di_cung_noi_dung() -> None:
    """Đề mục in đậm giữ liền tới nội dung, qua câu chỉ dẫn trong ngoặc và hai dòng trống; chỗ viết tay không bị nối."""
    d = docx.Document()

    def them(chu: str, dam: bool = False) -> None:
        d.add_paragraph("").add_run(chu).bold = dam
    for chu, dam in (("1. MÔ TẢ", True), ("(Bằng lời dễ hiểu)", False), ("", False), ("1a. Dự án", True),
                     ("Câu tả.", False), ("(Câu trong ngoặc đứng riêng)", False), ("Bộ môn ____ Ngày ___", True),
                     ("NHẬN XÉT", True), ("", False), ("", False), ("", False), ("Dòng ký", False)):
        them(chu, dam)
    d.add_table(rows=1, cols=1)
    assert hs.giu_de_muc(d) == 7
    giu = [bool(p.paragraph_format.keep_with_next) for p in d.paragraphs]
    assert giu == [True, True, True, True, False, False, False, True, True, True, False, False]
    e = docx.Document()
    e.add_paragraph("").add_run("ĐỀ MỤC").bold = True
    e.add_paragraph("Nội dung")
    hs.thu_dong_trong(e, bieu_mau=True)
    assert e.paragraphs[0].paragraph_format.keep_with_next, "bước thu dòng trống của biểu mẫu gọi luôn bước giữ đề mục"


# --- 8. Mẫu của Đề tài cơ sở: ô đánh dấu, dòng có chỗ chấm --------------------------------------------------------

def test_o_dang_ky_bo_hinh_noi_va_dung_ngay_sau_chu() -> None:
    """Mẫu lý lịch vẽ hai ô vuông nổi: điền chữ xong ô đè lên chữ. Bộ sinh bỏ hình, mỗi lựa chọn một dòng riêng."""
    for la_cn, dau in ((True, ("☒", "☐")), (False, ("☐", "☒"))):
        d = docx.Document()
        p = d.add_paragraph("")
        for chu in ("     ĐĂNG KÝ ", "CHỦ NHIỆM NHIỆM VỤ:", "\t", "ĐĂNG KÝ ", "THAM GIA THỰC HIỆN ", "NHIỆM VỤ", ":"):
            p.add_run(chu)
        p.runs[1].bold = True  # chữ của mẫu in đậm, đoạn cách đầu dòng thì không
        hinh = p.runs[2]._r
        hinh.append(hinh.makeelement(qn("w:pict"), {}))
        DTCS._ghi_o_dang_ky(p, la_cn)
        assert p.text == (f"ĐĂNG KÝ CHỦ NHIỆM NHIỆM VỤ: {dau[0]}\nĐĂNG KÝ THAM GIA THỰC HIỆN NHIỆM VỤ: {dau[1]}")
        assert p._p.find(".//" + qn("w:pict")) is None, "không còn hình nổi đè lên chữ"
        assert p.runs[0].bold, "giữ định dạng của chữ trong mẫu"
        assert p.alignment == 2 and p.paragraph_format.first_line_indent == 0


def test_don_dang_ky_dong_co_cho_cham_can_trai(tmp_path: Path) -> None:
    """Dòng «họ tên, học vị, cấp bậc ……» căn trái: căn đều thì Word kéo giãn cả dòng vì chuỗi chấm không ngắt được."""
    import test_ho_so_dtcs_bvqy175_20261121 as T21  # noqa: PLC0415

    mau = tmp_path / "mau.docx"
    T21._mau_dang_ky(mau)
    goc = docx.Document(str(mau))
    for p in goc.paragraphs:
        p.alignment = 3
    goc.save(str(mau))
    hien = {"ho_ten": "Người Giả", "hoc_ham_hoc_vi": "Bác sĩ", "cap_bac": "……", "chuc_vu": "……"}
    d = {"dang_ky": {"don_vi_chu_tri": "Khoa Giả, Bệnh viện Giả", "ten_de_tai": "Đề tài giả"}}
    ra = DTCS.dung_dang_ky(mau, tmp_path / "don.docx", d, hien, [])
    ps = docx.Document(str(ra)).paragraphs
    can = {p.text: p.alignment for p in ps}
    assert can["Người Giả, Bác sĩ, cấp bậc ……, chức vụ ……"] == 0 and can["Khoa Giả, Bệnh viện Giả"] == 0
    assert can["a) Đơn vị đăng ký chủ trì thực hiện nhiệm vụ"] == 3, "dòng khác của mẫu giữ nguyên"


def test_phieu_de_xuat_ghi_chu_khong_roi_sang_trang_moi(tmp_path: Path) -> None:
    """Mẫu phiếu đề xuất chừa mười hai dòng trống trước câu «Ghi chú»; điền xong còn năm dòng, đủ chỗ ký."""
    import test_ho_so_dtcs_bvqy175_20261121 as T21  # noqa: PLC0415

    mau = tmp_path / "mau.docx"
    T21._mau_pdx(mau)
    goc = docx.Document(str(mau))
    for _ in range(12):
        goc.add_paragraph("")
    goc.add_paragraph("Ghi chú: phiếu dài không quá 4 trang.")
    goc.save(str(mau))
    ra = DTCS.dung_de_xuat(mau, tmp_path / "phieu.docx", {"phieu_de_xuat": {"don_vi": "Khoa Giả"}}, [])
    chu = [p.text for p in docx.Document(str(ra)).paragraphs]
    i = next(k for k, c in enumerate(chu) if c.startswith("Ghi chú"))
    assert chu[i - 5:i] == [""] * 5 and chu[i - 6], "đúng năm dòng trống ngay trước câu ghi chú"


# --- 9. Câu do bộ sinh viết ----------------------------------------------------------------------------------------

def _phieu_11(goc: Path) -> dict:
    d, _ = hs.trich_du_kien(goc, STUDY)
    return d["phu_luc_11"]["muc"]


@pytest.mark.parametrize("coi", [{"structural": "Chủ nhiệm là bác sĩ của khoa được đánh giá."}, {"financial": "Không"}])
def test_phieu_khong_khai_loi_ich_thay_ai(tmp_path: Path, coi: dict) -> None:
    """Đề cương hứa mỗi người một tờ khai thì mục 8 nêu dữ kiện về đề tài rồi chỉ sang tờ khai, không khai thay chủ
    nhiệm: «tự túc kinh phí» không nói được chủ nhiệm có quan hệ tài chính với hãng thuốc hay không."""
    goc = _de_tai(tmp_path, CAN_BO + HUA)
    meta = goc / STUDY / "study_meta.json"
    d = json.loads(meta.read_text(encoding="utf-8"))
    d["gate_params"]["G2"].update({"coi": coi, "external_funding": False})
    meta.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")
    muc = _phieu_11(goc)
    sang = ("Quan hệ tài chính của chủ nhiệm và từng thành viên khai ở bản khai quan hệ tài chính và phi tài chính kèm"
            " hồ sơ.")
    for k in ("8b", "8c"):
        truoc = muc[k].removesuffix(sang)
        assert truoc != muc[k], f"mục {k} phải chỉ sang tờ khai: {muc[k]}"
        assert not re.search(r"không có (?:quan hệ|lợi ích) tài chính", truoc, re.I), f"mục {k} khai thay: {truoc}"
        assert re.search(r"không (?:có nhà|nhận) tài trợ", truoc), f"mục {k} mất dữ kiện về kinh phí: {truoc}"
    dc = goc / STUDY / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md"
    dc.write_text(dc.read_text(encoding="utf-8").replace("bản khai quan hệ", "giấy tờ"), encoding="utf-8", newline="\n")
    muc = _phieu_11(goc)
    con_tro = [k for k in ("8b", "8c") if "bản khai" in muc[k]]
    assert not con_tro, "đề cương không hứa tờ khai thì phiếu không trỏ sang"


def test_don_mien_dong_thuan_co_cach_xu_ly_su_co(de_tai_du_nguon) -> None:
    """Ô «Kế hoạch huỷ và xử lý sự cố» trả lời cả hai vế khi đề cương có cách xử lý sự cố."""
    goc = de_tai_du_nguon(icf_waiver=True)
    khong = hs.trich_du_kien(goc, TNC.STUDY)[0]["mien_icf"]["dam_bao_bao_mat"]["ke_hoach_huy"]
    assert "sự cố" not in khong
    dc = goc / TNC.STUDY / f"DE_CUONG_NOP_HOI_DONG_{TNC.STUDY}.md"
    nhan = "- **Thời hạn lưu trữ và hủy:**"
    s = dc.read_text(encoding="utf-8")
    assert s.count(nhan) == 1
    dc.write_text(s.replace(nhan, "- **Xử lý sự cố dữ liệu:** người phát hiện báo ngay chủ nhiệm.\n" + nhan),
                  encoding="utf-8", newline="\n")
    co = hs.trich_du_kien(goc, TNC.STUDY)[0]["mien_icf"]["dam_bao_bao_mat"]["ke_hoach_huy"]
    assert co == khong + " Xử lý sự cố: người phát hiện báo ngay chủ nhiệm."


def test_ly_lich_va_phieu_de_xuat_khong_mang_chu_cua_may(de_tai_du_nguon) -> None:
    """Mẫu 5 không kèm lời giải thích nguồn; phiếu đề xuất nói rõ «mục 21» là mục của thuyết minh."""
    goc = de_tai_du_nguon()
    kn = hs.trich_du_kien(goc, TNC.STUDY)[0]["ly_lich_khoa_hoc"][0]["kinh_nghiem_nghien_cuu"]
    assert kn == ["Chưa có đề tài, dự án trong 5 năm gần đây"]
    d, _ = DTCS.trich_du_kien(goc, TNC.STUDY, so_ca_nhan=Path(DTCS.tim_so_ca_nhan()))
    assert "theo tiến độ ở mục 21:" in d["thuyet_minh"]["m17_cong_viec"]
    assert "theo tiến độ ở mục 21 của thuyết minh:" in d["phieu_de_xuat"]["noi_dung"][-1]
