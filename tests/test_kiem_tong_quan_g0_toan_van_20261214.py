"""CAPA-20261214-01 — kiểm máy tổng quan G0 đọc thêm ĐOẠN PHƯƠNG PHÁP từ toàn văn trong kho của đề tài.

Sự cố thật: tóm tắt tài liệu [7] của C1a viết «đo thời gian chờ khám», toàn văn mục 2.5 ghi thời gian chờ «được trích
xuất trên hệ thống bệnh án điện tử». `kiem_tong_quan_g0_api.py` chỉ nạp tiêu đề + abstract nên phán ô bảng sàng lọc
«trung_thuc»; lỗi lan xuống G1 và đề cương nộp. Test dưới đây khoá hành vi mới: bài có tệp toàn văn hợp lệ thì cả ba
phần gửi kèm đoạn phương pháp và máy kiểm nguyên văn trên đoạn đó; tệp nghi gắn nhầm bài thì không dùng và ghi lý do.
Không gọi API/NCBI thật — khách giả và hàm lấy abstract tiêm vào.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO, REPO / "tools", REPO / "tests"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import kiem_tong_quan_g0_api as K  # noqa: E402
from test_kiem_tong_quan_g0_api_20261118 import (  # noqa: E402
    ABS,
    ABS_DOI,
    C_RONG,
    Khach,
    S,
    _a_dat,
    _b_dat,
    _goc,
    _he_thong,
)

CAU_PP = "Waiting time was extracted from the electronic medical record system for each visit."
DEM = " ".join(["The outpatient department served adult patients in a tertiary military hospital setting."] * 40)


def _xml(tieu_de: str, them_pp: str = CAU_PP) -> str:
    return (
        '<?xml version="1.0"?><article><front><article-meta><title-group><article-title>'
        f"{tieu_de}</article-title></title-group><abstract><p>Methods: we interviewed patients.</p></abstract>"
        "</article-meta></front><body>"
        f"<sec><title>Introduction</title><p>{DEM}</p></sec>"
        f"<sec><title>Methods</title><p>We enrolled 300 adults. {them_pp}</p></sec>"
        "<sec><title>Results</title><p>Overall satisfaction was 72.5% in the results section only.</p></sec>"
        "</body></article>")


def _dat_xml(goc: Path, pmid: str = "11111111", tieu_de: str = ABS["11111111"]["title"]) -> Path:
    d = goc / "exports" / S / "toan_van_oa"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"PMID-{pmid}_PMC0000001.xml"
    p.write_text(_xml(tieu_de), encoding="utf-8", newline="\n")
    return p


def _chay(goc: Path, kh: Khach) -> tuple:
    ma = K.main(["--study", S, "--goi-api"], client=kh, goc=goc, lay=lambda p: ABS, lay_doi=lambda d: ABS_DOI)
    js = json.loads((goc / "exports" / S / "kiem_may_api" / f"G0_KIEM_TONG_QUAN_{S}.json").read_text(encoding="utf-8"))
    md = (goc / "exports" / S / "kiem_may_api" / f"G0_KIEM_TONG_QUAN_{S}.md").read_text(encoding="utf-8")
    return ma, js, md


# ── chọn đoạn phương pháp ─────────────────────────────────────────────────────────────────────────────────────────────
def test_doan_phuong_phap_bai_tieng_viet_bo_nhan_abstract_dung_truoc_ket_qua():
    van = ("Tóm tắt\nĐối tượng và phương pháp: Nghiên cứu mô tả cắt ngang trên 350 người bệnh.\n"
           "1. ĐẶT VẤN ĐỀ\nNội dung đặt vấn đề.\n2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU\n2.5. Biến số\n"
           "Thời gian chờ được trích xuất trên hệ thống bệnh án điện tử.\n3. KẾT QUẢ NGHIÊN CỨU\nTỷ lệ 34,4%.")
    doan = K.doan_phuong_phap(van)
    assert doan.startswith("2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU")
    assert "bệnh án điện tử" in doan and "34,4%" not in doan and "350 người bệnh" not in doan


def test_doan_phuong_phap_tieng_anh_va_khong_co_de_muc():
    van = "Title\nBackground\nText.\nMethods\nWe extracted waiting time from records.\nResults\nRate 12.5%."
    assert K.doan_phuong_phap(van) == "Methods\nWe extracted waiting time from records."
    assert K.doan_phuong_phap("Methods: label of a structured abstract only.\nResults: none.") == ""


def test_doan_phuong_phap_tieu_de_tay_ban_nha_va_research_design():
    """Đo 14/12 trên kho BTM: PMID 41494416 (Aten Primaria) dùng «Material y métodos»/«Resultados»; Diabetes Care
    dùng «Research Design and Methods»."""
    es = "Diseño\nEstudio transversal.\nIntroducción\nTexto.\nMaterial y métodos\nDatos de SIDIAP.\nResultados\nN"
    assert K.doan_phuong_phap(es) == "Material y métodos\nDatos de SIDIAP."
    en = "Abstract\nRESEARCH DESIGN AND METHODS\nWe used claims data.\nRESULTS\nHR 0.82."
    assert K.doan_phuong_phap(en) == "RESEARCH DESIGN AND METHODS\nWe used claims data."


def test_tep_toan_van_theo_pmid_va_doi(tmp_path):
    out = tmp_path / "exports" / S
    (out / "toan_van_oa").mkdir(parents=True)
    (out / "toan_van_tltk").mkdir()
    x = out / "toan_van_oa" / "PMID-123_PMC9.xml"
    pdf_doi = out / "toan_van_tltk" / "DOI-10.1000_vn1.pdf"
    for p in (x, pdf_doi):
        p.write_bytes(b"x")
    assert K.tep_toan_van(out, "123", None) == [x]
    assert K.tep_toan_van(out, None, "10.1000/VN1") == [pdf_doi]
    assert K.tep_toan_van(out, "999", None) == []


# ── tích hợp ba phần ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_phan_a_gui_doan_toan_van_va_nhan_trich_tu_toan_van(tmp_path):
    goc = _goc(tmp_path)
    _dat_xml(goc)

    def a(kw):
        d = json.loads(_a_dat(kw))
        for m in d["ket_qua"]:
            if m["id"] == "B001":
                m["tom_tat"] = {"muc": "sai_lech", "trich": "Waiting time was extracted from the electronic medical "
                                "record system", "ly_do": "không đo trực tiếp"}
        return json.dumps(d)

    kh = Khach(a, _b_dat, C_RONG)
    ma, js, md = _chay(goc, kh)
    nd = next(g for g in kh.goi if "nhiệm vụ G0-T3" in _he_thong(g))["messages"][0]["content"]
    assert "Đoạn PHƯƠNG PHÁP từ TOÀN VĂN (PMID-11111111_PMC0000001.xml)" in nd and CAU_PP in nd
    assert "Overall satisfaction was 72.5% in the results section only" not in nd
    tt = next(k for k in js["a"] if k["id"] == "B001" and k["truong"] == "tom_tat")
    assert tt["muc"] == "sai_lech" and tt["co"] == [] and tt["doi_chieu"] == "toan_van"
    assert {k["doi_chieu"] for k in js["a"] if k["id"] != "B001"} == {"abstract"}
    assert js["toan_van"] == {"PMID 11111111": "PMID-11111111_PMC0000001.xml"} and js["toan_van_khong_dung"] == {}
    assert "## Đối chiếu toàn văn" in md and "đoạn phương pháp từ PMID-11111111_PMC0000001.xml" in md
    assert ma == 1


def test_khong_co_toan_van_thi_trich_ngoai_abstract_van_bi_co(tmp_path):
    """Đối chứng: cùng câu trích nhưng không có tệp toàn văn ⇒ máy không xác minh được căn cứ (giữ hành vi cũ)."""
    goc = _goc(tmp_path)

    def a(kw):
        d = json.loads(_a_dat(kw))
        for m in d["ket_qua"]:
            if m["id"] == "B001":
                m["tom_tat"] = {"muc": "sai_lech", "trich": "extracted from the electronic medical record system",
                                "ly_do": "x"}
        return json.dumps(d)

    _ma, js, md = _chay(goc, Khach(a, _b_dat, C_RONG))
    tt = next(k for k in js["a"] if k["id"] == "B001" and k["truong"] == "tom_tat")
    assert tt["muc"] == "can_xem" and "can_cu_khong_khop" in tt["co"] and tt["doi_chieu"] == "abstract"
    assert js["toan_van"] == {} and "KHÔNG bài nào có đoạn toàn văn dùng được" in md


def test_phan_b_va_c_cung_nhan_doan_toan_van(tmp_path):
    goc = _goc(tmp_path)
    _dat_xml(goc)
    c = json.dumps({"van_de": [{"loai": "da_tra_loi", "dinh_danh": "PMID 11111111",
                                "trich": "Waiting time was extracted from the electronic medical record",
                                "ly_do": "đã đo từ bệnh án"}]})
    kh = Khach(_a_dat, _b_dat, c)
    _ma, js, _md = _chay(goc, kh)
    nd_b = [g["messages"][0]["content"] for g in kh.goi if "nhiệm vụ G0-T" not in _he_thong(g)]
    assert nd_b and any(CAU_PP in x for x in nd_b)
    nd_c = next(g for g in kh.goi if "nhiệm vụ G0-T4" in _he_thong(g))["messages"][0]["content"]
    assert CAU_PP in nd_c
    k = js["c"][0]
    assert k["muc"] == "van_de" and k["co"] == []


def test_nap_toan_van_khong_sua_ban_ghi_cua_ben_goi(tmp_path):
    goc = _goc(tmp_path)
    _dat_xml(goc)
    goc_ab = {"title": ABS["11111111"]["title"], "abstract": "x"}
    tl = {"PMID 11111111": goc_ab}
    assert K.nap_toan_van(goc / "exports" / S, [{"pmid": "11111111"}], tl) == {}
    assert "toan_van_doan" not in goc_ab and CAU_PP in tl["PMID 11111111"]["toan_van_doan"]


def test_tep_nghi_gan_nham_bai_khong_dung_va_ghi_ly_do(tmp_path):
    goc = _goc(tmp_path)
    _dat_xml(goc, tieu_de="Knee arthroplasty rehabilitation outcomes among athletes")
    kh = Khach(_a_dat, _b_dat, C_RONG)
    _ma, js, md = _chay(goc, kh)
    nd = next(g for g in kh.goi if "nhiệm vụ G0-T3" in _he_thong(g))["messages"][0]["content"]
    assert CAU_PP not in nd and js["toan_van"] == {}
    assert "nghi gắn nhầm bài" in js["toan_van_khong_dung"]["PMID 11111111"]
    assert "CÓ tệp nhưng không dùng" in md


def test_chay_kho_dem_bai_co_tep_toan_van(tmp_path, capsys):
    goc = _goc(tmp_path)
    _dat_xml(goc)
    assert K.main(["--study", S], client=Khach(), goc=goc) == 0
    assert "1/3 bài có tệp toàn văn trong kho đề tài" in capsys.readouterr().out
    assert K.main(["--study", S, "--json"], client=Khach(), goc=goc) == 0
    assert json.loads(capsys.readouterr().out)["so_bai_co_tep_toan_van"] == 1
