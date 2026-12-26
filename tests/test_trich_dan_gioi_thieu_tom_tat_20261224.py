"""24/12/2026 — đọc bài thử nghiệm giả lập như phản biện: câu đếm số nguồn dẫn sai loại bài, Tóm tắt có số trích dẫn,
một hiệu số hai cách làm tròn, lời khai mã R trong bài phân tích bằng Python. Dữ liệu giả, không PII."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import gia_lap_chan_thuc as CT  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import run_g7_auto as G7  # noqa: E402

from tests.test_g7_hoan_thien_20261004 import _sinh  # noqa: E402

#: sáu tài liệu theo thứ tự ưu tiên của bản thảo: khảo sát, thử nghiệm, tổng quan, tổng quan, hướng dẫn, khảo sát
PMIDS = ["11", "22", "33", "44", "55", "66"]
NHOM = {"11": {"observational"}, "22": {"rct"}, "33": {"sr_ma"}, "44": {"sr_ma", "rct"}, "55": {"guideline"}}


def test_nhom_bai_lay_ba_nhom_cau_dem_va_quan_sat():
    """25/12/2026: thêm nhóm quan sát cho câu «bằng chứng trên thế giới» của đề tài quan sát; bài chỉ mô tả thiết kế hay
    đề cương chưa có kết quả nên không là bằng chứng của nhóm nào."""
    raw = {"sr_ma": [{"pmid": "33"}, {"pmid": 44}, {"title": "không có mã"}],
           "rct": [{"pmid": "44"}, {"pmid": "22"}, {"pmid": "77", "title": "Study design of the X trial"},
                   {"pmid": "88", "title": "Drug X in heart failure: protocol for a randomised trial"}],
           "guideline": [{"pmid": "55"}], "observational": [{"pmid": "11"}], "recent": [{"pmid": "33"}],
           "true_counts": {"sr_ma": 2}}
    assert G7.nhom_bai_g0(raw) == NHOM
    assert G7.nhom_bai_g0({}) == {}


def test_bai_tu_khai_quan_sat_khong_duoc_dan_lam_thu_nghiem():
    """25/12/2026 (đọc bài cắt ngang như phản biện): PubMed gắn «Randomized Controlled Trial» cho phân tích thứ cấp của
    thử nghiệm, câu «ghi nhận 19 thử nghiệm ngẫu nhiên» từng dẫn một bài tên tự ghi «a cross-sectional study»."""
    ten = {"1": "Factors associated with blood pressure control: a cross-sectional study",
           "2": "Drug X and fractures in elderly women: a prospective cohort study",
           "3": "Barriers to adherence: A Cross-sectional Analysis from the Y Trial",
           "4": "Drug X versus placebo: a target trial emulation",
           "5": "Effect of a smartphone application on hypertension control",
           "6": "Drug X in heart failure: a secondary analysis of the Y randomized trial"}
    raw = {"rct": [{"pmid": k, "title": v} for k, v in ten.items()],
           "sr_ma": [{"pmid": "7", "title": "Drug X and fractures: a cohort study and meta-analysis"}]}
    nhom = G7.nhom_bai_g0(raw)
    assert {k for k, v in nhom.items() if v == {"rct"}} == {"5", "6"}
    assert {k for k, v in nhom.items() if v == {"observational"}} == {"1", "2", "3", "4"} and nhom["7"] == {"sr_ma"}
    dem = {"sr_ma": 0, "rct": 19, "guideline": 0}
    # câu đếm thử nghiệm dẫn [5][6]; đề tài quan sát dẫn bài quan sát cho câu «trên thế giới»
    assert G7.trich_dan_gioi_thieu_g7(sorted(ten), nhom, dem, quan_sat=True) == ("[5][6]", "[1][2]")


@pytest.mark.parametrize("dem, dem_nguon, the_gioi, quan_sat", [
    ({"sr_ma": 27, "rct": 70, "guideline": 0}, "[2][3][4]", "[2][3]", "[1]"),
    ({"sr_ma": 1, "rct": 1, "guideline": 2}, "[2][3][5]", "[4]", "[4][1]"),   # đủ ba nhóm thì mỗi nhóm một bài
    ({"sr_ma": 27, "rct": 0, "guideline": 0}, "[3][4]", "[3][4]", "[1]"),
    ({"sr_ma": 0, "rct": 0, "guideline": 1}, "[5]", "[5]", "[1]"),
    ({"sr_ma": 0, "rct": 0, "guideline": 0}, "", " [CẦN PMID]", "[1]")])     # «chưa ghi nhận …» thì không dẫn bài nào
def test_cau_dem_chi_dan_bai_dung_nhom(dem, dem_nguon, the_gioi, quan_sat):
    """25/12/2026: câu «trên thế giới» nói có bằng chứng nên cũng chỉ dẫn bằng chứng (khảo sát [6] không bao giờ được
    dẫn); hết bài đúng nhóm thì dẫn lại bài của câu đếm, đề tài quan sát thì lấy thêm nghiên cứu quan sát."""
    assert G7.trich_dan_gioi_thieu_g7(PMIDS, NHOM, dem) == (dem_nguon, the_gioi)
    assert G7.trich_dan_gioi_thieu_g7(PMIDS, NHOM, dem, quan_sat=True) == (dem_nguon, quan_sat)


@pytest.mark.parametrize("so_nguon, dau", [
    (97, "Mặc dù có bằng chứng đáng kể trên thế giới[2][3], chưa có"),
    (9, "Mặc dù đã có nghiên cứu trên thế giới[2][3], chưa có"),
    (0, "Chưa có số liệu trong nước")])
def test_cau_khoang_trong_noi_dung_luong_bang_chung_dem_duoc(so_nguon, dau):
    """25/12/2026: câu «bằng chứng đáng kể trên thế giới» từng viết sẵn cả ở đề tài chỉ tìm được một tổng quan."""
    assert G7.cau_khoang_trong_g7("Chưa có số liệu trong nước", so_nguon, "[2][3]").startswith(dau)


def test_het_bai_thi_dan_lai_khong_co_bai_thi_o_cho_khong_biet_nhom_thi_nhu_cu():
    dem = {"sr_ma": 2, "rct": 1, "guideline": 0}
    assert G7.trich_dan_gioi_thieu_g7(["33", "44"], NHOM, dem) == ("[1][2]", "[1][2]")
    assert G7.trich_dan_gioi_thieu_g7([], NHOM, dem) == ("", " [CẦN PMID]")
    assert G7.trich_dan_gioi_thieu_g7(PMIDS, {}, dem) == ("[1][2][3]", "[4][5]")


def _phan(van: str, dau: str) -> str:
    return van[van.index(dau):].split("\n## ", 1)[0]


def test_ban_thao_dan_dung_loai_o_gioi_thieu_va_khong_dan_o_tom_tat():
    van = _sinh(pmids=PMIDS, nhom_bai=NHOM, n_sr=27, n_rct=70, n_guideline=0, topic="nhắn tin nhắc thuốc")
    tom, gioi = _phan(van, "## TÓM TẮT"), _phan(van, "## I. GIỚI THIỆU")
    assert "27 tổng quan hệ thống" in tom and not re.search(r"\[\d+\]", tom)
    assert re.search(r"70 thử nghiệm ngẫu nhiên[^\n]*\[2\]\[3\]\[4\]\.", gioi)
    assert "trên thế giới[1]," in gioi  # đề tài thuần tập: thêm được nghiên cứu quan sát
    thu = _phan(_sinh(pmids=PMIDS, nhom_bai=NHOM, n_sr=27, n_rct=70, n_guideline=0, topic="nhắn tin nhắc thuốc",
                      design_code="rct"), "## I. GIỚI THIỆU")
    assert "trên thế giới[2][3]," in thu


def test_main_dua_nhom_bai_cua_luot_tim_g0_vao_ban_thao(tmp_path, monkeypatch):
    """Chuỗi thật tới G6 rồi chạy `main` của G7; bộ sinh nhận nhóm bài đọc từ tệp G0 của đề tài."""
    from tests.test_g6_hoan_thien_20261004 import _de_tai_g6_that  # noqa: PLC0415
    from tests.test_g7_hoan_thien_20261004 import _chay_g7, _xac_nhan_g6  # noqa: PLC0415

    study, out, goc = _de_tai_g6_that(tmp_path, monkeypatch, "cohort")
    _xac_nhan_g6(out, study)
    (out / "G0_pubmed_raw.json").write_text(json.dumps({"sr_ma": [{"pmid": "33"}], "rct": [{"pmid": "22"}],
                                                        "observational": [{"pmid": "11"}]}), encoding="utf-8",
                                            newline="\n")
    nhan: dict = {}

    def _bat(**kw):
        nhan.update(kw)
        raise SystemExit(0)

    monkeypatch.setattr(G7, "generate_manuscript", _bat)
    _chay_g7(goc, study, monkeypatch)
    assert nhan["nhom_bai"] == {"33": {"sr_ma"}, "22": {"rct"}, "11": {"observational"}}
    # 26/12/2026: câu cỡ mẫu nêu kết cục làm căn cứ (G3 `powered_for_outcome`) và số người từng nhóm của N kế hoạch
    assert nhan["ket_cuc_co_mau"] == " cho kết cục chính (thay đổi điểm số Y)"
    assert (nhan["n_adjusted"], nhan["nhom_co_mau"]) == (816, "408 người mỗi nhóm")
    assert nhan["co_so_co_mau"] == " Tỷ lệ kết cục ở nhóm không phơi nhiễm lấy theo PMID: 30560792."


@pytest.mark.parametrize("vao, ra", [
    ("Đã có 27 tổng quan [1–3]. Tuy nhiên, còn thiếu.", "Đã có 27 tổng quan. Tuy nhiên, còn thiếu."),
    ("Đã có 27 tổng quan[1][2], còn thiếu.", "Đã có 27 tổng quan, còn thiếu."),
    ("Bệnh thường gặp (PMID 11111111; 22222222).", "Bệnh thường gặp."),
    ("Bệnh thường gặp, PMID 11111111.", "Bệnh thường gặp."),
    ("Thời gian theo dõi trung vị 5 [3–9] tháng.", "Thời gian theo dõi trung vị 5 [3–9] tháng."),
    ("Hiệu số 1,20 [1,05–1,35].", "Hiệu số 1,20 [1,05–1,35].")])
def test_tom_tat_ban_nop_bo_trich_dan_giu_khoang_so(vao, ra):
    assert BN._bo_trich_dan_tom_tat([vao]) == [ra]


@pytest.mark.parametrize("so, le, chu", [(0.0115, 3, "0,012"), (0.54348, 3, "0,543"), (-0.0205, 3, "−0,021"),
                                         (19.5, 0, "20"), (2, 1, "2,0"), (0.885, 2, "0,89")])
def test_bo_gia_lap_lam_tron_nhu_ban_nop(so, le, chu):
    """`f"{0.0115:.3f}"` ra 0,011 trong khi bản nộp in 0,012: cùng một hiệu số mà bảng và câu Kết quả lệch nhau."""
    assert GL.TronVong._so_vn(so, le) == chu.replace("−", "-")
    assert str(BN._lam_tron(repr(float(so)).replace(".", ","), le)).replace(".", ",") == chu.replace("−", "-")


def test_kich_ban_khong_khai_ma_r_khi_phan_mem_la_python():
    """Phần mềm phân tích in ở Phương pháp lấy từ tóm tắt G6 (Python); lời khai chia sẻ dữ liệu nói «mã phân tích»."""
    sai = {}
    ho_so = {**GL.GL.KICH_BAN, **GL._kich_ban_kho(), **CT.kich_ban_chan_thuc()}
    assert len(ho_so) >= 60
    for ma, kb in ho_so.items():
        khai = json.dumps((kb.get("ho_so_tron_vong") or {}).get("tac_gia_G7") or {}, ensure_ascii=False)
        m = re.search(r"(?:kịch bản|mã)(?: phân tích)? R\b", khai)
        if m:
            sai[ma] = m[0]
    assert sai == {}
