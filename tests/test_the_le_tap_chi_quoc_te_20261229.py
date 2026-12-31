"""Thể lệ tạp chí quốc tế và phép đo bản thảo tiếng Anh (29/12/2026). Bài ở đây là bài giả, không có số liệu thật."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import lo_trinh_cong_bo as Q  # noqa: E402
import the_le_tap_chi_quoc_te as T  # noqa: E402

NAY = dt.date(2027, 1, 15)
HO_SO = {"ten": "Tạp chí thử", "trang_thai": "DA_DOC", "ngay_doc": "2026-12-29", "nguon": "https://example.org",
         "nghien_cuu_goc": {"so_tu": 100, "tom_tat": 20, "tu_khoa": 3, "tu_khoa_min": 2, "tieu_de_tu": 8, "bang": 1,
                            "hinh": 1, "bang_hinh": 2, "tltk": 2, "tom_tat_phan": ["Background", "Methods"],
                            "de_muc": ["Introduction", "Methods", "Results", "Discussion"]},
         "tong_quan": {"so_tu": 200}, "tuyen_bo": ["Funding"], "nguoi_kiem": ["Nộp bảng kiểm."], "trich": {}}
BAI = """# A short title of the study

## Abstract

**Background:** one two three.

**Methods:** four five six.

Keywords: hypertension; outpatient; cohort

## 1. Introduction

{than}

## Patients and methods

Text here.

### Setting

Clinic text.

## Results

Table 1 shows the baseline.

**Table 1. Baseline characteristics of patients**

| a | b |
|---|---|
| one | two |

![Figure 1. Flow](a.png)

## Discussion

Text here.

## Funding

None at all, many words that are not part of the body text.

## References

1. First reference in the list.
2. Second reference in the list.
"""


def _do(bai: str = BAI, ho_so: dict = HO_SO, than: str = "Some text.", loai: str = "nghien_cuu_goc", **sua) -> dict:
    return T.do_theo({**ho_so, **sua}, bai.replace("{than}", than), loai, NAY)


def test_bai_dung_the_le(tmp_path):
    kq = _do()
    assert kq["ket_luan"] == T.DAT_PHAN_DO and kq["loi"] == [] and kq["nhac"] == []
    so = kq["so_do"]
    assert (so["tieu_de_tu"], so["tom_tat"], so["tu_khoa"], so["bang"], so["hinh"], so["tltk"]) == (6, 8, 3, 1, 1, 2)
    # thân bài: không tính tóm tắt, bảng, chú thích, tài trợ, tài liệu; câu bắt đầu bằng «Table 1 shows» vẫn tính
    assert so["so_tu"] == 2 + 2 + 1 + 2 + 5 + 2
    chu = T.in_ket_qua(kq)
    assert "1 việc người kiểm" in chu and "Cần bác sĩ kiểm chứng" in chu


@pytest.mark.parametrize("khoa, tran, chu", [("so_tu", 13, "Thân bài"), ("tom_tat", 7, "Tóm tắt (từ)"),
                                             ("tu_khoa", 2, "Từ khoá"), ("tu_khoa_min", 4, "Từ khoá tối thiểu"),
                                             ("tieu_de_tu", 5, "Tên bài (từ)"), ("tieu_de_ky_tu", 10, "ký tự"),
                                             ("bang_hinh", 1, "Bảng và hình"), ("tltk", 1, "Tài liệu")])
def test_vuot_gioi_han_nao_bao_gioi_han_do(khoa, tran, chu):
    kq = _do(nghien_cuu_goc={**HO_SO["nghien_cuu_goc"], khoa: tran})
    assert kq["ket_luan"] == T.CO_LOI and len(kq["loi"]) == 1 and chu in kq["loi"][0]
    mem = _do(nghien_cuu_goc={**HO_SO["nghien_cuu_goc"], khoa: tran}, khuyen_nghi=[khoa])
    assert khoa == "tu_khoa_min" or (mem["ket_luan"] == T.DAT_PHAN_DO and "khuyến nghị" in mem["nhac"][0])


@pytest.mark.parametrize("bai, chu", [(BAI.replace("## Abstract", "## Highlights"), "Tóm tắt (từ): không tìm thấy"),
                                      (BAI.replace("## Discussion", "## Comment"), "Thiếu đề mục: Discussion"),
                                      (BAI.replace("**Methods:** four", "four"), "Tóm tắt thiếu phần: Methods"),
                                      (BAI.replace("## References", "## Sources"), "Tài liệu tham khảo: không tìm"),
                                      (BAI.replace("Clinic text.", "[CẦN số liệu]"), "ô chờ điền")])
def test_thieu_phan_nao_bao_phan_do(bai, chu):
    kq = _do(bai)
    assert kq["ket_luan"] == T.CO_LOI and any(chu in x for x in kq["loi"])


def test_de_muc_la_trong_than_bai_van_tinh_tu():
    them = BAI.replace("## Discussion", "## Strengths and limitations\n\n" + "word " * 90 + "\n\n## Discussion")
    assert any("Thân bài" in x for x in _do(them)["loi"])


def test_bang_hinh_khong_chu_thich_danh_so_van_dem():
    them = BAI.replace("## Discussion", "| c | d |\n|---|---|\n| 1 | 2 |\n\n![no caption](b.png)\n\n## Discussion")
    kq = _do(them)
    assert kq["so_do"]["cao"]["bang"] == 2 and kq["so_do"]["cao"]["hinh"] == 2 and kq["ket_luan"] == T.CHUA_DO


SAU_BANG = ["<table><tr><td>a b c</td></tr></table>", "+---+---+\n| a | b |\n+===+===+\n| 1 | 2 |\n+---+---+",
            "a    b\n---  ---\n1    2", "*Table 7. Another*", "Table IV. Another"]


@pytest.mark.parametrize("bang", SAU_BANG)
def test_kieu_bang_nao_cung_khong_lam_bai_qua_troi(bang):
    kq = _do(BAI.replace("## Discussion", bang + "\n\n## Discussion"))
    assert kq["ket_luan"] in (T.CO_LOI, T.CHUA_DO) and any("Bảng" in x for x in kq["loi"] + kq["nhac"])


def test_bang_bo_sung_va_hinh_nhieu_o_khong_bi_tinh_la_vuot():
    phu = BAI + "\n## Supplementary material\n\n**Table 9. Extra**\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"
    assert _do(phu)["ket_luan"] == T.DAT_PHAN_DO
    nhieu_o = _do(BAI.replace("![Figure 1. Flow](a.png)", "![Figure 1. Flow](a.png)\n![](b.png)\n<img src='c.png'>"))
    assert nhieu_o["loi"] == [] and nhieu_o["ket_luan"] == T.CHUA_DO


@pytest.mark.parametrize("dang", ["- Smith A. Title {i}.", "Smith A. Title {i}.\n", "[^{i}]: Smith A.", "{i} Smith A.",
                                  "**{i}.** Smith A.", "\\[{i}\\] Smith A.", "| Smith A | {i} |"])
def test_tai_lieu_viet_kieu_nao_cung_khong_lam_bai_qua_troi(dang):
    ds = "\n".join(dang.replace("{i}", str(i)) for i in range(1, 61))
    kq = _do(BAI.split("1. First")[0] + ds + "\n")
    assert kq["ket_luan"] in (T.CO_LOI, T.CHUA_DO) and any("Tài liệu" in x for x in kq["loi"] + kq["nhac"])


def test_tai_lieu_duoi_de_muc_con_van_dem():
    kq = _do(BAI + "\n### More\n\n3. Third reference.\n4. Fourth reference.\n")
    assert kq["so_do"]["tltk"] == 4 and kq["ket_luan"] == T.CO_LOI


def test_tom_tat_co_de_muc_cung_cap_thi_khong_bao_gio_dat():
    bai = BAI.replace("**Background:** one", "## Background\n\n" + "word " * 200 + "\n\n## Methods\n\none")
    assert _do(bai, nghien_cuu_goc={"tom_tat": 20})["ket_luan"] == T.CHUA_DO


@pytest.mark.parametrize("so", ["I. |II. |III. |IV. ", "A. |B. |C. |D. ", "1 |2 |3 |4 ", "1.1 |2.1 |3.1 |4.1 "])
def test_danh_so_de_muc_kieu_nao_cung_dem_duoc_than_bai(so):
    a, b, c, e = so.split("|")
    bai = BAI.replace("## 1. Intro", f"## {a}Intro").replace("## Patients", f"## {b}Patients")
    bai = bai.replace("## Results", f"## {c}Results").replace("## Discussion", f"## {e}Discussion")
    assert _do(bai)["so_do"]["so_tu"] == 14


def test_khong_nhan_ra_cac_chuong_thi_than_bai_khong_do_chac():
    bai = BAI.replace("## 1. Introduction", "## Opening").replace("## Patients and methods", "## What we did")
    bai = bai.replace("## Results", "## Findings").replace("## Discussion", "## Comment").replace("Text", "word " * 200)
    kq = _do(bai.replace("## Funding", "## Conclusion\n\nShort end.\n\n## Funding"), nghien_cuu_goc={"so_tu": 150})
    assert kq["ket_luan"] == T.CHUA_DO and "không đo chắc" in kq["nhac"][0]


@pytest.mark.parametrize("doi", [lambda x: "\ufeff" + x, lambda x: x.replace("\n", "\r\n"),
                                 lambda x: x.replace("# A short title of the study", "---\ntitle: A short title of the "
                                                     "study\n---", 1),
                                 lambda x: x.replace("## Results", "## Results {#res}"),
                                 lambda x: x.replace("## Results", "**Results**"),
                                 lambda x: x.replace("## Results", "Results\n-------")])
def test_cach_viet_de_muc_khac_van_do_dung(doi):
    kq = _do(doi(BAI))
    assert kq["ket_luan"] == T.DAT_PHAN_DO and kq["so_do"]["so_tu"] == 14 and kq["so_do"]["tieu_de_tu"] == 6


@pytest.mark.parametrize("kw", ["a; b; c; d", "a · b · c · d", "\n\n- a\n- b\n- c\n- d\n"])
def test_tu_khoa_kieu_nao_cung_dem(kw):
    kq = _do(BAI.replace(" hypertension; outpatient; cohort", kw))
    assert kq["so_do"]["tu_khoa"] == 4 and kq["ket_luan"] == T.CO_LOI


def test_tom_tat_ngan_hon_muc_toi_thieu_thi_bao():
    kq = _do(nghien_cuu_goc={**HO_SO["nghien_cuu_goc"], "tom_tat_min": 15})
    assert kq["ket_luan"] == T.CO_LOI and "ít nhất 15" in kq["loi"][0]


def test_gop_ket_qua_va_ban_luan_va_phan_tuy_chon():
    gop = BAI.replace("## Results", "## Results and discussion").replace("## Discussion\n\nText here.\n", "")
    assert _do(gop)["ket_luan"] == T.DAT_PHAN_DO
    thieu = BAI.replace("**Methods:** four", "four")
    assert _do(thieu, tuy_chon=["Methods"])["ket_luan"] == T.DAT_PHAN_DO


def test_so_tu_tinh_ca_tai_lieu_tham_khao_khi_the_le_noi_vay():
    gh = {**HO_SO["nghien_cuu_goc"], "so_tu": 20}
    assert _do(nghien_cuu_goc=gh)["ket_luan"] == T.DAT_PHAN_DO
    assert _do(nghien_cuu_goc=gh, so_tu_ca_tltk=True)["ket_luan"] == T.CO_LOI


@pytest.mark.parametrize("sua", [{"trang_thai": "CHUA_DOC_DUOC"}, {"trang_thai": "DOC_MOT_PHAN"}, {"trang_thai": ""},
                                 {"ngay_doc": "2026-10-16"}, {"ngay_doc": ""}, {"ngay_doc": "2027-02-01"},
                                 {"nghien_cuu_goc": {}}])
def test_the_le_chua_doc_doc_do_hoac_qua_han_thi_khong_bao_gio_dat(sua):
    assert _do(**sua)["ket_luan"] == T.CHUA_DO
    assert T.do_theo(None, BAI, hom_nay=NAY)["ket_luan"] == T.CHUA_DO


def test_tong_quan_khong_muon_so_cua_bai_goc_khi_trang_khong_noi():
    assert T.gioi_han(HO_SO, "tong_quan") == {"so_tu": 200}
    ca = {**HO_SO, "tong_quan_theo_goc": True, "khong_gioi_han": ["tong_quan.tltk"]}
    gh = T.gioi_han(ca, "tong_quan")
    assert gh["so_tu"] == 200 and gh["tom_tat"] == 20 and "tltk" not in gh


def test_bai_rong_hay_bai_tieng_viet_khong_dat():
    for bai in ("", "chỉ có chữ", "# Tên bài\n\n## TÓM TẮT\n\nNội dung\n\n## ĐẶT VẤN ĐỀ\n\nNội dung\n"):
        assert _do(bai)["ket_luan"] == T.CO_LOI


def test_ho_so_that_du_can_cu():
    ds = json.loads(Q.THE_LE.read_text(encoding="utf-8"))["tap_chi"]
    dm = json.loads(Q.DANH_MUC.read_text(encoding="utf-8"))["tap_chi"]
    assert {x["ten"] for x in ds} == {x["ten"] for x in dm} and len(ds) == len(dm)
    for x in ds:
        assert x["nguon"].startswith("https://") and Q.ngay(x["ngay_doc"])
        if x["trang_thai"] == "CHUA_DOC_DUOC":
            assert x["ly_do"] and "nghien_cuu_goc" not in x and "trich" not in x
            continue
        for loai, dau in (("nghien_cuu_goc", ""), ("tong_quan", "tong_quan.")):
            for k in T.NHAN:
                if k in x[loai]:
                    assert isinstance(x[loai][k], int) and x["trich"].get(dau + k), (x["ten"], dau + k)


def test_ma_thoat(tmp_path, capsys):
    bai = tmp_path / "bai.md"
    bai.write_text(BAI, encoding="utf-8", newline="\n")
    assert T.main(["--danh-sach"]) == 0 and "CHUA_DOC_DUOC" in capsys.readouterr().out
    assert T.main(["--tap-chi", "PLOS ONE"]) == 0 and "Not exceed 300 words" in capsys.readouterr().out
    assert T.main(["--tap-chi", "không có tạp chí này"]) == 2
    assert T.main(["--tap-chi", "không có tạp chí này", "--ban-thao", str(bai)]) == 2
    assert T.main(["--tap-chi", "JAC-AMR", "--ban-thao", str(bai), "--json"]) in (1, 2)
    assert T.main(["--tap-chi", "PLOS ONE", "--ban-thao", str(tmp_path / "x.md")]) == 3
    assert T.main([]) == 3 and T.main(["--loai", "x"]) == 3


def test_bai_nhieu_dong_trong_khong_lam_treo_phep_do():
    """Phản biện 30/12/2026: 2.000 dòng trống liền nhau từng làm phép đo chạy hàng phút, mà nay nó nằm trong chuỗi."""
    import time

    t = time.monotonic()
    T.do_bai("# T\n\n## Abstract\n\nx" + "\n" * 1500 + "## Introduction\n\ny")
    assert time.monotonic() - t < 5


@pytest.mark.parametrize("dau", ["", "  ", "\t", "\u00a0", "\u2003", "\u3000"])
@pytest.mark.parametrize("xd", ["\n", "\r\n"])
@pytest.mark.parametrize("chu_thich,ke", [(True, True), (True, False), (False, True)])
def test_bang_dau_dong_co_khoang_trang_cung_van_dem(dau, xd, chu_thich, ke):
    """Bài chép từ Word hay có khoảng trắng cứng ở đầu dòng: không đếm được bảng là báo đạt giả."""
    dong = [f"{dau}Table {{}}. Name", ""] * chu_thich + [f"{dau}| a | b |", f"{dau}|---|---|", f"{dau}| 1 | 2 |"] * ke
    bang = xd.join([*dong, "", ""])
    bai = xd.join(["# T", "", "## Results", "", ""]) + "".join(bang.format(i) for i in (1, 2, 3))
    assert T.do_bai(bai)["bang"] == 3
