# -*- coding: utf-8 -*-
"""Tệp nộp kèm bài: bảng kiểm chuẩn báo cáo và thư gửi tạp chí, dựng từ chính bản gửi đi (25/12/2026).

Đo 59 bài giả lập trước khi sửa: bảng kiểm chấm trên bản làm việc nên chín mục rơi khi dọn bài mà không ai thấy; 37 lượt
chuẩn áp thêm (CONSORT cho cụm, COREQ, STREGA…) không có bảng kiểm; mọi dòng ghi «đạt trên bản thảo này» thay cho nơi
báo cáo; không khâu nào dựng tệp bảng kiểm mà cổng G9 đòi; thư là khuôn tiếng Anh trộn chữ tiếng Việt và tên cổng.

Dữ liệu tổng hợp, không có thông tin người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BT  # noqa: E402
import chuan_trinh_bay as CTB  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import g9_quality_gate as G9Q  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_g8_auto as G8A  # noqa: E402
import run_g9_auto as G9A  # noqa: E402
import thu_gui_tap_chi as TGTC  # noqa: E402
import tieu_chi_ban_thao as TCB  # noqa: E402

from tests.test_g9_quality_gate import _patch_upstream, _prepare_study  # noqa: E402

MA = "ZZ-NOP-KEM"
BAI = """# Khung bản thảo

## TIÊU ĐỀ

Tỷ lệ kiểm soát huyết áp ở người bệnh ngoại trú: nghiên cứu cắt ngang

## TÁC GIẢ

Người Viết A¹ · Người Viết B¹

¹ Khoa Khám bệnh, bệnh viện chủ trì

**Tác giả liên lạc:** Người Viết A — liên hệ qua đơn vị chủ trì

## TÓM TẮT

**Mục tiêu:** Xác định tỷ lệ kiểm soát huyết áp ở người bệnh ngoại trú.

**Thiết kế:** Nghiên cứu cắt ngang. Báo cáo theo chuẩn STROBE.

**Kết quả:** Trong 200 người, tỷ lệ kiểm soát huyết áp là 48,5% (KTC 95% 41,4–55,6%).

**Kết luận:** Khoảng một nửa số người bệnh chưa kiểm soát được huyết áp. Tỷ lệ là 48,5%.

**Đăng ký:** Không đăng ký, không bắt buộc với nghiên cứu này

## I. GIỚI THIỆU

**Khoảng trống nghiên cứu:** Chưa có số liệu tại phòng khám ngoại trú tuyến tỉnh [1].

## II. PHƯƠNG PHÁP

**Loại nghiên cứu:** Đây là nghiên cứu cắt ngang, báo cáo theo chuẩn STROBE.

**Cỡ mẫu:** Cỡ mẫu tối thiểu 196 người, tính theo công thức ước lượng một tỷ lệ với p = 0,5 theo một
nghiên cứu trước [1], độ chính xác 7% và α = 0,05.

**Đạo đức:** Nghiên cứu được Hội đồng Đạo đức phê duyệt (số: HD-01). Người tham gia ký đồng thuận.

## III. KẾT QUẢ

**Người tham gia:** Đủ tiêu chuẩn 210 người; đưa vào phân tích: 200 người.

*Đặc điểm nền của 200 người*

| Đặc điểm | n = 200 |
|---|---|
| Nam | 98 (49,0%) |

![Hình 1. Phân bố huyết áp](hinh/a.png)

## IV. BÀN LUẬN

**Hạn chế:** Một phòng khám, nên khả năng suy rộng hạn chế; sai lệch chọn có thể có.

## KHAI BÁO

**Tài trợ:** Không có tài trợ bên ngoài.

**Xung đột lợi ích:** Các tác giả không có xung đột lợi ích.

**Công cụ AI:** Dùng Công cụ X phiên bản 1 để soạn nháp; tác giả đã đọc lại.

## TÀI LIỆU THAM KHẢO

[1] Nguyen A. Bài một. PMID 11111111.

## PHỤ LỤC — CHECKLIST STROBE (34 mục tổng | trạng thái do K18 chấm trên bản thảo)

| Mục | Nội dung yêu cầu | Trạng thái (K18) | Nơi báo cáo, ghi chú |
|-----|------------------|:------------:|--------|
| 10 | Cỡ mẫu | ☐ | K18 thiếu: cỡ mẫu |
"""


@pytest.fixture()
def out(tmp_path, monkeypatch):
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda *_a: {})
    monkeypatch.setattr(BN, "_nhom_cua", lambda *_a: {})
    d = tmp_path / "exports" / MA
    d.mkdir(parents=True)
    _ghi_json(d / "study_meta.json", {
        "title": "Tỷ lệ kiểm soát huyết áp", "gate_params": {
            "G1": {"design": "cross_sectional"},
            "G8": {"cover_letter_no_duplicate_submission": True, "cover_letter_all_authors_approved": True,
                   "preprint_statement": "Bài chưa đăng ở kho bản thảo trước công bố"}}})
    _khai_g1(d)
    (d / f"G7_A8_MANUSCRIPT_{MA}.md").write_text(BAI, encoding="utf-8", newline="\n")
    return d


def _khai_g1(d: Path, **them) -> None:
    _ghi_json(d / "G1_checkpoint.json", {"design": {"primary": "Nghiên cứu cắt ngang",
                                                    "internal_code": "cross_sectional", **them}})


def _ghi_json(p: Path, x) -> None:
    p.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8", newline="\n")


def _muc(chuan: str, ma: str, md: str, thiet_ke: str, bien_the: str | None = None):
    """Trạng thái một mục chuẩn báo cáo của bài."""
    kq = TCB.doi_chieu_ban_thao(md, thiet_ke, co_so_lieu=True, bien_the=bien_the)
    return next(r for r in kq["ket_qua"] if (r.chuan, r.ma) == (chuan, ma))


# ═════════════════════════════════════ 1. Bảng kiểm lấy từ bản gửi đi ═════════════════════════════════════
def test_bang_kiem_ban_gui_mot_bang_moi_chuan_co_noi_bao_cao(out):
    sach = BN.ban_sach(BAI, out, MA)[0]
    phu = sach.split("## PHỤ LỤC — BẢNG KIỂM CHUẨN BÁO CÁO", 1)[1]
    assert re.findall(r"(?m)^### (.+)$", phu) == ["STROBE 2007"], "mỗi chuẩn đúng một bảng, không có nhóm «Việt Nam»"
    assert "báo cáo theo chuẩn STROBE 2007 [2]." in sach and "theo chuẩn STROBE" not in sach.split("## I. ")[0], \
        "chuẩn báo cáo nêu ở Phương pháp, không chiếm chỗ của Tóm tắt"
    hang = {d.split("|")[1].strip(): d.split("|")[3].strip() for d in phu.split("\n") if d.startswith("| ")}
    assert hang["10"] == "Phương pháp (Cỡ mẫu)", "dấu «còn thiếu» của bản làm việc không được chép sang"
    assert hang["22"] == "Khai báo (Tài trợ)"
    assert hang["12c"].startswith("CHƯA BÁO CÁO: ")
    for chu in ("K18", "☑", "☐", "đạt trên bản thảo", "PMID", "E&E", "Lên kế hoạch"):
        assert chu not in phu, chu
    assert "Nguồn: von Elm E et al. PLoS Med 2007;4(10):e296.\n" in phu
    assert re.search(r"Đã báo cáo \d+/\d+ mục áp dụng", phu)


def test_khong_ro_thiet_ke_thi_giu_nguyen_phu_luc(out):
    (out / "G1_checkpoint.json").unlink()
    sach = BN.ban_sach(BAI, out, MA)[0]
    assert "BẢNG KIỂM CHUẨN BÁO CÁO" not in sach and "| 10 | Cỡ mẫu |" in sach
    assert "von Elm" not in sach.split("## TÀI LIỆU THAM KHẢO")[1].split("\n## ")[0], "chưa rõ thì không dẫn"


@pytest.mark.parametrize("chuan, cho", [
    ("CONSORT Cluster 2012", "phần mở rộng CONSORT 2010 cho thử nghiệm theo cụm"), ("STROBE 2007", "STROBE 2007")])
def test_ten_chuan_viet_trong_bai(chuan, cho):
    assert G7.ten_doc_chuan_g7(chuan) == cho


def test_cau_chuan_chi_thay_ten_chuan_khong_nuot_chu_tac_gia():
    thay = lambda d: BN._CAU_CHUAN.sub("X", d)  # noqa: E731
    assert thay("Báo cáo theo chuẩn STROBE + RECORD.") == "Báo cáo theo chuẩn X."
    assert thay("Báo cáo theo chuẩn CONSORT 2025, CONSORT NI 2012 và CHEERS 2022.") == "Báo cáo theo chuẩn X."
    assert thay("Báo cáo theo chuẩn STROBE của nhóm tôi.") == "Báo cáo theo chuẩn STROBE của nhóm tôi."


def test_tep_bang_kiem_nop_kem(out):
    tep = BN.bang_kiem_nop_kem(BAI, out, MA)
    assert tep.startswith("# BẢNG KIỂM CHUẨN BÁO CÁO\n\n**Bài:** Tỷ lệ kiểm soát huyết áp ở người bệnh ngoại trú")
    assert "\n## STROBE 2007\n" in tep and "| 10 | " in tep
    assert BN.bang_kiem_nop_kem(BAI.replace("Người Viết A¹", "[CẦN — tác giả]"), out, MA) == "", "bài còn ô chờ"


def test_chuan_khai_ma_may_chua_cham_thi_thanh_o_cho(out):
    _khai_g1(out, reporting_extensions=["GRIPP2 2017"])
    tep = BN.bang_kiem_nop_kem(BAI, out, MA)
    assert "## GRIPP2 2017" in tep and "[CẦN — điền bảng kiểm gốc của GRIPP2 2017" in tep


def test_muc_roi_khi_don_bai_thi_cong_g7_bao(out, monkeypatch):
    """Bản làm việc đủ mục, bản gửi đi mất một mục ⇒ cổng phải thấy; không dựng được bản gửi đi ⇒ «chưa đo được»."""
    goc = {"vi_pham": ["STROBE 2007 mục 5 thiếu: nơi thực hiện"]}
    monkeypatch.setattr(G7Q, "cham_k18_nop", lambda *_a: {
        "vi_pham": ["STROBE 2007 mục 5 thiếu: nơi thực hiện", "STROBE 2007 mục 13a thiếu: số người"]})
    kq = G7Q.them_k18_ban_gui(dict(goc), out, MA, BAI, "cross_sectional")
    assert kq["vi_pham"][1:] == ["(bản gửi đi) STROBE 2007 mục 13a thiếu: số người"]
    assert G7Q.them_k18_ban_gui(dict(goc), out, MA, BAI + "[CẦN — x]", "cross_sectional") == goc
    monkeypatch.setattr(BN, "ban_sach", lambda *_a: (_ for _ in ()).throw(ValueError("hỏng")))
    assert "không dựng được bản gửi đi" in G7Q.them_k18_ban_gui(dict(goc), out, MA, BAI, "cross_sectional")["loi"]


# ═════════════════════════════════════ 2. Đủ bảng kiểm cho mọi chuẩn đã chấm ═════════════════════════════════════
def _kq(chuan: str, ma: str) -> KCM.KetQua:
    return KCM.KetQua(chuan=chuan, ma=ma, chu_de="Chủ đề", tieu_chi="Nêu nội dung.", muc_do="bat_buoc",
                      trang_thai="dat")


def test_phu_luc_them_dung_chuan_con_thieu():
    r = _kq("COREQ", "1")
    k18 = {"SRQR 2014": {"S1": r}, "COREQ": {"1": r}, "Việt Nam": {"1": r}}
    phu = "\n## PHỤ LỤC — CHECKLIST SRQR (21 mục tổng)\n"
    them = G7.khoi_bang_kiem_con_thieu(k18, phu, "SRQR 2014")
    assert re.findall(r"bắt buộc: (.+)", them) == ["COREQ"], "không in lại chuẩn đã có, không in nhóm «Việt Nam»"
    assert G7.khoi_bang_kiem_con_thieu(k18, phu + them, "SRQR 2014") == "", "chạy lại không in hai lần"


def test_khoi_khong_kem_hon_noi_voi_tieu_chi_cua_no():
    td = "## PHỤ LỤC — CHECKLIST CONSORT Non-inferiority/Equivalence Extension (Piaggio 2012)"
    assert G7.chuan_cua_khoi_g7(td, ["CONSORT 2025", "CONSORT NI 2012"]) == "CONSORT NI 2012"
    r = _kq("CONSORT NI 2012", "7b")
    assert G7._k18_cua_muc({"7b": r}, "7b-NI") == [r]
    assert [m for m, _t, _d in G7.CONSORT_NI_EXTENSION_ITEMS] == [f"{m}-NI" for m in (
        "1a", "1b", "2a", "2b", "4a", "5", "6a", "7a", "7b", "12a", "17a", "22")]


def test_a9_lay_dau_tu_ban_gui_di(out):
    """Bản cũ đánh ☑ mọi mục phương pháp khi phần Phương pháp đã soạn; nay mục thiếu thì ☐ kèm yếu tố thiếu."""
    k18, bien_the = G8A.k18_cho_a9(out, MA, "cross_sectional", BAI)
    rc = G8A.build_reporting_checklist("cross_sectional", {}, manuscript_text=BAI, k18=k18, bien_the=bien_the)
    hang = {x["num"]: x for x in rc["items"]}
    assert rc["tu_k18"] and hang["10"]["mark"] == "☑" and hang["10"]["note"] == "Phương pháp (Cỡ mẫu)"
    assert hang["12c"]["mark"] == "☐" and "thiếu" in hang["12c"]["note"]
    khong_ap_dung = sum(x["mark"] == "—" for x in rc["items"])
    assert 0 < khong_ap_dung == rc["not_applicable"] and rc["total"] == len(rc["items"]) - khong_ap_dung
    assert G8A.k18_cho_a9(out, MA, "cross_sectional", "") == ({}, "")


# ═════════════════════════════════════ 3. Lời của bảng kiểm và nơi báo cáo ═════════════════════════════════════
@pytest.mark.parametrize("vao, ra", [
    ("Lên kế hoạch báo cáo số người.", "Báo cáo số người."),
    ("Lên kế hoạch sơ đồ luồng.", "Có sơ đồ luồng."),
    ("Khi khảo sát nhiều biến thể: lên kế hoạch tóm tắt mọi phân tích.",
     "Khi khảo sát nhiều biến thể: tóm tắt mọi phân tích."),
    ("Nêu cỡ mẫu.", "Nêu cỡ mẫu.")])
def test_loi_cua_bai_da_co_ket_qua(vao, ra):
    assert TCB.loi_bai_bao(vao) == ra


def test_khong_muc_nao_noi_giong_de_cuong_hay_nhan_manh_bang_chu_hoa():
    """Chữ của mọi mục đi thẳng vào bảng kiểm gửi tạp chí."""
    loi = set()
    for tk in ("rct", "cohort", "case_control", "cross_sectional", "diagnostic", "prediction", "sr_ma", "qualitative"):
        for bt in [None] + [k for k, v in BT.BIEN_THE.items() if tk in v["ma_chuoi"]]:
            for r in TCB.doi_chieu_ban_thao(BAI, tk, bien_the=bt)["ket_qua"]:
                hoa = any(x.isupper() and re.search(r"[Đ\u00c0-\u1ef9]", x)
                          for x in re.findall(r"[^\W\d_]{2,}", r.tieu_chi))
                if "ên kế hoạch" in r.tieu_chi or hoa:
                    loi.add((r.chuan, r.ma, r.tieu_chi[:80]))
    assert not loi


def test_noi_bao_cao_chi_doan_co_nhieu_yeu_to_nhat():
    """Bằng chứng của bộ chấm là câu khớp đầu tiên; bảng kiểm phải chỉ đoạn thật sự báo cáo mục đó."""
    bai = BAI.replace("**Cỡ mẫu:**", "**Địa điểm:** Phòng khám có đủ 196 người.\n\n**Cỡ mẫu:**", 1)
    for x in (BAI, bai):
        r = _muc("STROBE 2007", "10", x, "cross_sectional")
        assert (r.trang_thai, r.noi_bao_cao) == ("dat", "Phương pháp (Cỡ mẫu)")
    # tên đoạn không nói gì về mục thì số yếu tố quyết định (27/12/2026: tên đoạn được xét trước số yếu tố)
    r = _muc("STROBE 2007", "10", bai.replace("**Cỡ mẫu:**", "**Số người cần tuyển:**"), "cross_sectional")
    assert (r.trang_thai, r.noi_bao_cao) == ("dat", "Phương pháp (Số người cần tuyển)")
    bang = BAI.replace("*Đặc điểm nền của 200 người*", "*Bảng 1. Đặc điểm nền của 200 người*")
    assert _muc("STROBE 2007", "14a", bang, "cross_sectional").noi_bao_cao == "Kết quả (Bảng 1)"


def test_than_bai_dung_truoc_moi_kieu_phu_luc_bang_kiem():
    for ten in ("CHECKLIST STROBE", "BẢNG KIỂM CHUẨN BÁO CÁO"):
        assert TCB.than_bai(f"# A\n\nthân\n\n## PHỤ LỤC — {ten}\n\n| 1 |") == "# A\n\nthân\n"


# ═════════════════════════════════════ 4. Tiêu chí từng đọc sai ═════════════════════════════════════
def _bai_kq(dong: str) -> str:
    return BAI.replace("**Người tham gia:** Đủ tiêu chuẩn 210 người; đưa vào phân tích: 200 người.", dong)


@pytest.mark.parametrize("dong, dat", [
    ("Đưa vào phân tích: 202 người.", True), ("Đưa vào phân tích: 24 điểm thời gian.", True),
    ("Đưa vào phân tích: 290 khu vực.", True), ("Đưa vào phân tích: theo kế hoạch.", False)])
def test_strobe_13a_dem_don_vi_khong_phai_nguoi(dong, dat):
    assert (_muc("STROBE 2007", "13a", _bai_kq(dong), "cross_sectional").trang_thai == "dat") is dat


@pytest.mark.parametrize("hang, dat", [
    ("| Dùng thuốc | 47 (24,4%) | 62 (16,1%) |", True), ("| Kiểu gen AA | 63 | 83 |", True),
    ("| Tuổi | 72,0 [66,0–79,0] | 72,5 [67,0–79,0] |", True), ("| Dùng thuốc | có | không |", False),
    ("| Dùng thuốc | 47 (24,4%) | — |", False)])
def test_strobe_15_benh_chung_doi_so_o_ca_hai_nhom(hang, dat):
    bai = _bai_kq(f"Phơi nhiễm theo nhóm.\n\n| Phơi nhiễm | Ca | Chứng |\n|---|---|---|\n{hang}")
    assert (_muc("STROBE 2007", "15", bai, "case_control").trang_thai == "dat") is dat


@pytest.mark.parametrize("cau, dat", [
    ("Phơi nhiễm gặp ở 47/193 ca (24,4%) và 62/385 chứng (16,1%).", True),
    ("Tỷ lệ phơi nhiễm là 24,4% ở nhóm ca và 16,1% ở nhóm chứng.", True),
    ("Phơi nhiễm được hỏi ở 193 ca và 385 chứng.", False),
    ("Số ca và số chứng theo từng mức phơi nhiễm trình bày ở Bảng 2.", False)])
def test_strobe_15_benh_chung_nhan_so_viet_thanh_cau(cau, dat):
    assert (_muc("STROBE 2007", "15", _bai_kq(cau), "case_control").trang_thai == "dat") is dat


@pytest.mark.parametrize("dong, dat", [
    ("Tỷ lệ kiểm soát huyết áp là 48,5%.", True), ("Số người đạt đích: 97 (48,5%).", True),
    ("Liên quan SNP–kết cục: 97 SNP.", True), ("| Điểm tuân thủ trung bình 3 câu (1–5) | 3,04 ± 0,79 |", True),
    ("Tổng điểm hài lòng là 78,2 (KTC 95% 76,9–79,5).", True), ("| Điểm trung bình | 3 [2–4] |", True),
    ("Số người theo nhóm: 203.", False), ("Số người thiếu dữ liệu theo từng chỉ báo: 8.", False),
    ("Điểm tuân thủ trung bình trình bày ở Hình 1.", False), ("Thời điểm đo trung bình 12 ± 3 tháng.", False),
    ("| Đặc điểm | Trung bình 62 ± 10 |", False)])
def test_strobe_15_cat_ngang_doi_so_cua_ket_cuc(dong, dat):
    """STROBE 15: số biến cố hoặc số đo tóm tắt CỦA KẾT CỤC; cỡ của nhóm, số người thiếu dữ liệu thì không phải."""
    assert (_muc("STROBE 2007", "15", _bai_kq(dong), "cross_sectional").trang_thai == "dat") is dat


@pytest.mark.parametrize("cau, dat", [
    ("theo nhóm giới, chỉ số C là 0,77 ở nữ và 0,79 ở nam.", True),
    ("hiệu năng ở từng phân nhóm trình bày ở Bảng 3 (SAP §7.2).", False)])
def test_tripod_23a_doi_so_cua_tung_nhom(cau, dat):
    bai = _bai_kq(f"Chỉ số C 0,78 (KTC 95% 0,70–0,86); {cau}")
    assert (_muc("TRIPOD+AI 2024", "23a", bai, "prediction").trang_thai == "dat") is dat


def test_strobe_16c_chi_xet_so_do_tuong_doi_cua_ket_qua():
    co_mau = BAI.replace("α = 0,05.", "α = 0,05; đủ để phát hiện RR = 1,667.")
    assert "RR = 1,667" in co_mau
    assert _muc("STROBE 2007", "16c", co_mau, "cross_sectional").trang_thai == "khong_ap_dung"
    assert _muc("STROBE 2007", "16c", _bai_kq("Tỷ số tỷ lệ hiện mắc PR = 1,42 (KTC 95% 1,13–1,78)."),
                "cross_sectional").trang_thai == "canh_bao"


def test_prisma_20c_nhan_cau_noi_ro_khong_phan_tich():
    pp = BAI.replace("**Đạo đức:**", "**Không đồng nhất:** Phân tích phân nhóm theo vùng nếu đủ bài.\n\n**Đạo đức:**")
    for cau, dat in (("Bài không phân tích phân nhóm vì chỉ có ba bài.", True), ("Đã gộp ba nghiên cứu.", False)):
        x = pp.replace("**Người tham gia:** Đủ tiêu chuẩn 210 người; đưa vào phân tích: 200 người.", cau)
        assert (_muc("PRISMA 2020", "20c", x, "sr_ma").trang_thai == "dat") is dat


def test_do_tiep_sau_nhan_trong():
    """Lần khớp mở ở một nhãn trống không được nuốt lần khớp thật nằm ngay sau nó."""
    van = "**Kết cục nghiên cứu:**  \n*Kết cục chính:* huyết áp tháng 6, định nghĩa: dưới 140/90 mmHg"
    mau = r"kết cục[\s\S]{0,60}định nghĩa: \S+"
    assert "Kết cục chính" in KCM._tim(mau, [(1, van)])
    assert not KCM._tim(r"kết cục nghiên cứu", [(1, van)]), "bản thân nhãn trống vẫn không phải bằng chứng"


# ═════════════════════════════════════ 5. Chữ và số của bản gửi đi ═════════════════════════════════════
@pytest.mark.parametrize("ma, ten, cho", [
    ("competing_risks", "Nghiên cứu Đoàn hệ (Cohort)",
     "Nghiên cứu Đoàn hệ (Cohort), phân tích thời gian đến biến cố có nguy cơ cạnh tranh (mô hình Fine–Gray)"),
    ("", "Nghiên cứu Đoàn hệ (Cohort)", "Nghiên cứu Đoàn hệ (Cohort)")])
def test_ten_thiet_ke_giu_thiet_ke_goc(ma, ten, cho):
    assert G7.ten_thiet_ke_g7(ten, ma) == cho


@pytest.mark.parametrize("ten, cho", [
    ("thử nghiệm ngẫu nhiên đối chứng (RCT)", "thử nghiệm ngẫu nhiên đối chứng (RCT)"),
    ("tổng quan phạm vi", "tổng quan phạm vi"), ("báo cáo ca lâm sàng", "báo cáo ca lâm sàng"),
    ("đoàn hệ (Cohort)", "nghiên cứu đoàn hệ (Cohort)"), ("chuỗi ca", "nghiên cứu chuỗi ca")])
def test_cau_loai_nghien_cuu_khong_thua_chu(ten, cho):
    assert G7.loai_nghien_cuu_g7(ten) == cho


def test_ten_tong_quan_gop_khong_con_gach_cheo():
    assert BN._chuan_thuat_ngu("Đây là tổng quan hệ thống / phân tích gộp.", "") == \
        "Đây là tổng quan hệ thống và phân tích gộp."


def test_so_nghin_trong_bang_ket_qua():
    bang = ["| Khoản | Trung bình | PMID | Hạt giống |", "|---|---|---|---|",
            "| Chi phí | 649953 | 35014147 | hạt giống 20261115 |", "| Khác | 9999 | 35014148 | seed 20261115 |"]
    ra = BN._tron_bang(bang)
    assert "649.953" in ra[2] and "9999" in ra[3]
    assert all(x in "\n".join(ra) for x in ("35014147", "35014148", "hạt giống 20261115", "seed 20261115"))
    assert BN._in_so("649953,4", 0) == "649.953" and BN._in_so("9999,4", 0) == "9999"


def test_pmid_ngoai_danh_muc_van_con_chu_pmid():
    van = "Theo các bài (PMID 11111111, 35014147).\n\n" + BN.TIEU_DE_TLTK + "\n\n[1] Nguyen A. PMID 11111111.\n"
    assert "Theo các bài [1] (PMID 35014147)." in BN._danh_so_lai(van)[0]


@pytest.mark.parametrize("vao, ra", [("LIÊN QUAN", "liên quan"), ("DUY NHẤT", "duy nhất"), ("liên QUAN", "liên quan"),
                                     ("CON SỐ", "CON SỐ"), ("LIÊN BANG", "LIÊN BANG"), ("THỨ NHẤT", "THỨ NHẤT")])
def test_ve_khong_dau_cua_loi_nhan_manh(vao, ra):
    assert CTB.ha_ve_khong_dau(vao) == ra


# ═════════════════════════════════════ 6. Thư gửi tạp chí ═════════════════════════════════════
def test_thu_tieng_viet_noi_dung_mot_dieu_voi_bai(out):
    thu = TGTC.dung_thu(out, MA, "Tạp chí Y học Việt Nam", date(2026, 12, 25))
    dong = thu.split("\n")
    assert dong[0] == "Ngày 25 tháng 12 năm 2026" and "[CẦN" not in thu, thu
    for chu in ("48,5% (KTC 95% 41,4–55,6%)", "theo chuẩn STROBE 2007; bảng kiểm từng mục gửi kèm",
                "phê duyệt (số: HD-01)", "không đăng ký, không bắt buộc với nghiên cứu này",
                "Dùng Công cụ X phiên bản 1 để soạn nháp"[1:], "1 bảng, 1 hình và 2 tài liệu tham khảo",
                "Thay mặt các tác giả: Người Viết A, Người Viết B"):
        assert chu in thu, chu
    assert thu.count("48,5%") == 1, "câu kết luận chỉ lặp lại số đã nêu thì bỏ"
    assert not re.search(r"\bG\d|PMID|\[1\]|SAP|cohort|Editor", thu), "không có chữ nội bộ, không trộn tiếng Anh"


def test_thu_chua_co_du_kien_thi_la_o_cho_khong_khang_dinh_thay(out):
    _ghi_json(out / "study_meta.json", {"gate_params": {"G1": {"design": "cross_sectional"}}})
    thu = TGTC.dung_thu(out, MA, "")
    assert "- [CẦN — tác giả xác nhận bài chưa đăng và không gửi đồng thời cho tạp chí khác]" in thu
    assert "- [CẦN — từng tác giả xác nhận đã đọc và đồng ý bản gửi đi]" in thu
    assert "Bài chưa đăng ở nơi khác" not in thu and "[CẦN — tên tạp chí]" in thu
    trong = TGTC.dung_thu(out.parent, "KHONG-CO", "Tạp chí thử")
    assert "khoảng 0 từ" not in trong and "[CẦN — số từ, số bảng" in trong


def test_thu_tieng_anh_chi_lay_tu_ban_tieng_anh(out):
    thu = TGTC.dung_thu(out, MA, "The Lancet", date(2026, 12, 25))
    assert thu.startswith("25 December 2026") and "[CẦN — tiếng Anh: tên bài]" in thu
    assert "48,5%" not in thu, "không chép chữ tiếng Việt vào thư tiếng Anh"
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(
        "# Blood pressure control in outpatients: a cross-sectional study\n\n## AUTHORS\n\nAuthor A\n\n"
        "**Corresponding author:** Author A — via the host institution\n\n## ABSTRACT\n\n"
        "**Objective:** To estimate the control rate.\n\n**Design:** Cross-sectional study. Reported according to "
        "STROBE.\n\n**Results:** Of 200 people, 48.5% (95% CI 41.4 to 55.6) had control.\n\n**Conclusion:** About half "
        "had no control.\n\n## INTRODUCTION\n\n**Research gap:** No local data [1].\n\n## REFERENCES\n\n"
        "[1] Nguyen A.\n",
        encoding="utf-8", newline="\n")
    thu = TGTC.dung_thu(out, MA, "The Lancet", date(2026, 12, 25))
    assert "“Blood pressure control in outpatients: a cross-sectional study”" in thu
    assert "48.5% (95% CI 41.4 to 55.6)" in thu and "1 reference" in thu and "references" not in thu


@pytest.mark.parametrize("ten, nn", [("Tạp chí Y học Việt Nam", "vi"), ("Tap chi Y Duoc", "vi"), ("", "vi"),
                                     ("BMJ Open", "en"), ("The Lancet", "en")])
def test_ngon_ngu_theo_tap_chi(ten, nn):
    assert TGTC.ngon_ngu(ten) == nn


# ═════════════════════════════════════ 7. Dựng, giữ bản người sửa, và chặn bản cũ ═════════════════════════════════════
def _tep(out: Path) -> dict:
    return {"manuscript": out / f"G7_A8_MANUSCRIPT_{MA}.md",
            "reporting_checklist": out / f"REPORTING_CHECKLIST_{MA}.md",
            "cover_letter": out / f"G9_COVER_LETTER_{MA}.md"}


def _dung(out: Path) -> dict:
    bam = G9A.dung_tep_nop_kem(out, MA, "Tạp chí Y học Việt Nam", out / G9Q.READINESS_JSON)
    cp = {G9Q.KHOA_BAM_NOP_KEM: bam, "target_journal": "Tạp chí Y học Việt Nam"}
    _ghi_json(out / G9Q.CHECKPOINT_JSON, cp)
    return cp


def test_dung_hai_tep_kem_ban_word_va_tro_ho_so(out):
    _ghi_json(out / G9Q.READINESS_JSON, {"final_package": {"reporting_checklist_path": ""}})
    cp = _dung(out)
    for t in ("reporting_checklist", "cover_letter"):
        assert _tep(out)[t].is_file() and _tep(out)[t].with_suffix(".docx").is_file()
    hs = json.loads((out / G9Q.READINESS_JSON).read_text(encoding="utf-8"))
    assert hs["final_package"]["reporting_checklist_path"] == f"REPORTING_CHECKLIST_{MA}.md"
    assert G9Q.tep_nop_kem_lech(MA, out, _tep(out), cp) == []


def test_bai_doi_sau_khi_dung_thi_cong_g9_bao_tep_cu(out):
    cp = _dung(out)
    bai = out / f"G7_A8_MANUSCRIPT_{MA}.md"
    bai.write_text(BAI.replace("48,5% (KTC 95% 41,4–55,6%)", "47,0% (KTC 95% 39,9–54,2%)"), encoding="utf-8",
                   newline="\n")
    assert G9Q.tep_nop_kem_lech(MA, out, _tep(out), cp) == ["thư gửi tạp chí dựng từ bản thảo cũ hơn bản đang có"]
    assert G9A.dung_lai_tep_nop_kem(out, MA, "") == 0
    moi = json.loads((out / G9Q.CHECKPOINT_JSON).read_text(encoding="utf-8"))
    assert moi["target_journal"] == "Tạp chí Y học Việt Nam" and "47,0%" in _tep(out)["cover_letter"].read_text("utf-8")
    assert G9Q.tep_nop_kem_lech(MA, out, _tep(out), moi) == []


def test_thu_nguoi_da_sua_thi_giu_va_chi_doi_ban_word(out):
    cp = _dung(out)
    thu = _tep(out)["cover_letter"]
    thu.write_text(thu.read_text(encoding="utf-8").replace("Trân trọng,", "Kính thư,"), encoding="utf-8", newline="\n")
    assert G9Q.tep_nop_kem_lech(MA, out, _tep(out), cp) == ["bản Word của thư gửi tạp chí cũ hơn bản .md"]
    G9A.dung_lai_tep_nop_kem(out, MA, "")
    assert "Kính thư," in thu.read_text(encoding="utf-8")
    assert BN.dau_trong_word(thu.with_suffix(".docx")) == BN.dau_ban_md(thu.read_text(encoding="utf-8"))
    assert G9Q.tep_nop_kem_lech(MA, out, _tep(out), json.loads(
        (out / G9Q.CHECKPOINT_JSON).read_text(encoding="utf-8"))) == []


def test_lenh_hep_khong_dung_toi_goi_liem_chinh(out, monkeypatch):
    """Chạy trọn G9 sinh lại gói A10 từ khuôn; lệnh hẹp chỉ dựng hai tệp nộp kèm."""
    _dung(out)
    a10 = out / f"G9_A10_AUTHOR_INTEGRITY_{MA}.md"
    a10.write_text("tác giả đã khai", encoding="utf-8", newline="\n")
    monkeypatch.setattr(G9A, "_REPO_ROOT", out.parents[1])
    monkeypatch.setattr(sys, "argv", ["run_g9_auto.py", "--study", MA, "--chi-tep-nop-kem"])
    assert G9A.main() == 0
    assert a10.read_text(encoding="utf-8") == "tác giả đã khai" and not list(out.glob("*.bak*"))


def test_ngay_viet_thu_khac_khong_lam_thu_thanh_cu(out, monkeypatch):
    cp = _dung(out)
    monkeypatch.setattr(TGTC, "date", type("Mai", (), {"today": staticmethod(lambda: date(2027, 1, 15))}))
    assert G9Q.tep_nop_kem_lech(MA, out, _tep(out), cp) == []


def test_cong_g9_khong_dat_khi_tep_nop_kem_cu(tmp_path, monkeypatch):
    out = tmp_path / "exports" / "ZZ-CU"
    _prepare_study(out, "ZZ-CU")
    _patch_upstream(monkeypatch)
    for lech, dat in (([], True), (["bảng kiểm dựng từ bản thảo cũ hơn bản đang có"], False)):
        monkeypatch.setattr(G9Q, "tep_nop_kem_lech", lambda *_a, _x=tuple(lech): list(_x))
        bao = G9Q.evaluate_study("ZZ-CU", out, repo_root=tmp_path, write=False)
        c = next(r for r in bao["automatic_criteria"] if r["id"] == "G9-AUTO-05")
        assert (c["status"] == "PASS") is dat, c
    assert "--chi-tep-nop-kem" in c["evidence"]


def test_dung_lai_khi_chua_chay_g9_thi_noi_ro(out, capsys):
    assert G9A.dung_lai_tep_nop_kem(out, MA, "") == 2
    assert "chưa có G9_checkpoint.json" in capsys.readouterr().out


def test_dong_dinh_nghia_bien_co_khong_chep_lai_ket_cuc_chinh(tmp_path, monkeypatch):
    """Dòng kết cục chính đã ghi định nghĩa thì dòng «Định nghĩa biến cố» chỉ lặp lại (55 trên 59 bài giả lập); bài
    không có dòng kết cục từ ma trận biến thì giữ dòng định nghĩa."""
    import quyet_dinh_da_chot as QD

    _ghi_json(tmp_path / "study_meta.json", {"gate_params": {"G1": {"primary_outcome": {
        "name": "Kiểm soát huyết áp", "measure": "huyết áp dưới 140/90 mmHg", "timepoint": "tháng 6"}}}})
    van = ("[CẦN — từ SAP §2: tên biến, cách đo, đơn vị, thời điểm đo (REDCap dictionary G5 chưa gắn Section Header "
           "'Kết cục chính' cho biến nào)]\n*Định nghĩa biến cố:* [CẦN — ICD-10 hoặc tiêu chí lâm sàng cụ thể cho từng "
           "biến cố trên]  \n*Kết cục phụ:* không\n")
    monkeypatch.setattr(QD, "ma_tran", lambda *_a: [{"vai_tro": "ket_cuc_chinh", "bien": "kc"}])
    ra = G7.lap_o_da_chot_g7(van, tmp_path, MA)[0]
    assert ra.count("dưới 140/90 mmHg") == 1 and "Định nghĩa biến cố" not in ra and "*Kết cục phụ:* không" in ra
    monkeypatch.setattr(QD, "ma_tran", lambda *_a: [])
    assert "*Định nghĩa biến cố:* huyết áp dưới 140/90 mmHg" in G7.lap_o_da_chot_g7(van, tmp_path, MA)[0]


@pytest.mark.parametrize("cau, doi", [
    ("Kết cục phụ không được phân tích: Tỷ lệ người không bỏ liều nào trong thời gian theo dõi.", False),
    ("Không phân tích 1 kết cục phụ đã nêu trong đề cương (Tỷ lệ người không bỏ liều nào).", False),
    ("Kết cục phụ: Tỷ lệ người không bỏ liều nào trong thời gian theo dõi.", True),
    ("Kết cục chính là biến nhị phân.", True),
])
def test_muc_26_chi_doi_hieu_ung_tuong_doi_cua_ket_cuc_duoc_phan_tich(cau, doi):
    """25/12/2026, giả lập thử nghiệm phân tích theo hai giới: bài nói rõ một kết cục phụ dạng tỷ lệ không được
    phân tích mà bộ chấm vẫn đòi hiệu ứng tương đối của chính kết cục đó, nên cổng G7 chặn một bài đúng."""
    bai = ("# Thử nghiệm ngẫu nhiên\n\n## PHƯƠNG PHÁP\n\nThử nghiệm ngẫu nhiên có đối chứng.\n\n## KẾT QUẢ\n\n"
           "Phân tích 708 người, n = 354 mỗi nhóm; tỷ số tỷ suất 0,85 (KTC 95% 0,73–0,99).\n\n" + cau + "\n")
    muc = [r for r in KCM.doi_chieu(bai, "rct", che_do="ban_thao", co_so_lieu=True)["ket_qua"]
           if r.chuan == "CONSORT 2025" and r.ma == "26"][0]
    assert ("hiệu ứng tương đối (kết cục nhị phân)" in " ".join(muc.thieu)) is doi
