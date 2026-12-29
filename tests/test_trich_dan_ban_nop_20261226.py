# -*- coding: utf-8 -*-
"""Trích dẫn của bản gửi tạp chí: nêu nguồn nào thì có số của nguồn đó, mỗi nguồn một dòng (26/12/2026).

Đo 59 bài giả lập trước khi sửa: 50 bài ghi «báo cáo theo chuẩn STROBE 2007» không kèm số; 12 bài nêu tác giả kèm năm mà
thiếu số hoặc nêu nguồn không có trong danh mục; 39 bài viết lại tên tác giả bên cạnh số «(Altman & Royston 2006 [7])»;
12 bài nêu lại chuẩn báo cáo ở mục riêng của thiết kế, trong đó bài mô phỏng thử nghiệm đích liệt kê TARGET hai lần vì
tuyên bố này đăng cùng lúc ở hai tạp chí. Bài liên quan di truyền in sẵn «5% số mẫu chạy lặp mù» cho mọi đề tài.

Dữ liệu tổng hợp, không có thông tin người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import cap_trich_dan as CTD  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import the_le_tap_chi as TL  # noqa: E402
import tieu_chi_ban_thao as TCB  # noqa: E402
import tieu_chi_chuan_de_cuong as TCDC  # noqa: E402

from tests import test_the_le_tap_chi_20261225 as TT  # noqa: E402

out = TT.out  # đề tài giả của phép thử thể lệ tạp chí

LU = ("Lu MJ, Zhong WH, Liu YX, Miao HZ, Li YC, Ji MH. Sample Size for Assessing Agreement between Two Methods of "
      "Measurement by Bland-Altman Method. Int J Biostat. 2016;12(2). doi:10.1515/ijb-2015-0039. PMID: 27838682.")
BLAND = ("Bland JM, Altman DG. Measuring agreement in method comparison studies. Stat Methods Med Res. "
         "1999;8(2):135-60. doi:10.1177/096228029900800204. PMID: 10501650.")
TARGET_BMJ = CTD.CHUAN_BAO_CAO["TARGET 2025"]
TARGET_JAMA = ("Cashin AG, Hansford HJ, Hernán MA, Swanson SA, Lee H, Jones MD, et al. Transparent Reporting of "
               "Observational Studies Emulating a Target Trial-The TARGET Statement. JAMA. 2025;334(12):1084-1093. "
               "doi:10.1001/jama.2025.13350. PMID: 40899949.")


def _bai(than: str, *tltk: str) -> str:
    ds = "\n".join(f"[{i}] {d}" for i, d in enumerate(tltk, 1))
    return f"{than}\n\n{BN.TIEU_DE_TLTK}\n\n{ds}\n"


def _tach(van: str) -> tuple:
    than, muc = van.split(BN.TIEU_DE_TLTK)
    return than, re.findall(r"^\[(\d+)\] ([^\s,.]+)", muc, re.M)


# ───────────────────────────── 1. Sổ nguồn của chuẩn báo cáo ─────────────────────────────
#: chuẩn của đề cương, không phải của bài báo
CHI_DE_CUONG = {"PRISMA-P 2015", "SPIRIT 2025", "SPIRIT-AI 2020", "SPIRIT-PRO 2018"}


def test_moi_chuan_cua_bai_bao_co_dong_tai_lieu_dung_pmid():
    """Thêm một chuẩn vào sổ tiêu chí thì phải thêm dòng tài liệu; PMID là PMID đầu của sổ nguồn chuẩn."""
    ten = (set(KCM.NGUON_CHUAN) | set(TCDC.NGUON_CHUAN_THEM) | set(TCB.NGUON_CHUAN_BAN_THAO)) - CHI_DE_CUONG
    assert ten == set(CTD.CHUAN_BAO_CAO), ten ^ set(CTD.CHUAN_BAO_CAO)
    for c, d in CTD.CHUAN_BAO_CAO.items():
        pmid = re.findall(r"PMID:? ?(\d+)", G7.nguon_chuan_g7(c))[0]
        assert re.search(rf"\bPMID: {pmid}\b", d), (c, pmid, d)


@pytest.mark.parametrize("dong", [*CTD.CHUAN_BAO_CAO.values(), *CTD.CONG_CU_DANH_GIA.values()])
def test_dong_tai_lieu_cua_so_du_phan(dong):
    assert re.search(r"^\S.+\. .+\. (?:19|20)\d\d;.+ doi:10\.\S+\. PMID: \d{7,8}\.(?: PMCID: PMC\d+\.)?$", dong), dong
    assert CTD.khoa_ten_bai(dong)


def test_ten_tieng_viet_cua_chuan_tro_dung_dong():
    assert CTD.NGUON_THEO_TEN["CONSORT giai thừa 2023"] == CTD.CHUAN_BAO_CAO["CONSORT factorial 2023"]
    assert set(CTD.CHUAN_BAO_CAO) < set(CTD.NGUON_THEO_TEN)


# ───────────────────────────── 2. Đọc họ và năm của một dòng tài liệu ─────────────────────────────
@pytest.mark.parametrize("dong, ho, nam", [
    (BLAND, ("Bland", "Altman"), "1999"),
    (LU, ("Lu", "Zhong", "Liu", "Miao", "Li", "Ji"), "2016"),
    ("von Elm E, Altman DG, et al; STROBE Initiative. The STROBE statement. PLoS Med. 2007;4(10):e296.",
     ("von Elm", "Altman"), "2007"),
    ("O'Brien BC, Harris IB. Standards for reporting. Acad Med. 2014;89(9):1245-51.", ("O'Brien", "Harris"), "2014"),
    ("Jöreskog KG, Sörbom D 3rd. Bài gì đó. Tạp chí. 1996;1:1-2.", ("Jöreskog", "Sörbom"), "1996"),
    ("Akoglu H (2018). User's guide to correlation coefficients. Turk J Emerg Med, 18(3), 91–93.", ("Akoglu",),
     "2018"),
    ("World Health Organization. Guideline 2020. Geneva; 2020.", (), ""),
    ("Bộ Y tế. Thông tư 43/2024/TT-BYT.", (), ""),
])
def test_ho_va_nam(dong, ho, nam):
    assert CTD.ho_va_nam(dong) == (ho, nam)


def test_tim_ten_nam_khong_doan():
    tim = CTD.bo_tim_ten_nam({1: LU, 2: BLAND}, {3: "Lu MJ. Bài khác. J. 2016;1:1."})

    def ket(van):
        return [(m[0], k) for m, k in tim(van)]

    assert ket("theo Lu 2016 và Bland & Altman 1999.") == [("Lu 2016", 1), ("Bland & Altman 1999", 2)], "tầng đầu thắng"
    assert ket("Lu và cộng sự (2016) báo") == [("Lu và cộng sự (2016)", 1)]
    assert ket("Lu et al. 2016 báo") == [("Lu et al. 2016", 1)]
    assert ket("Zhong & Lu 2016; Lu 2017; Lu & Nguyen 2016; Haslu 2016") == []
    hai = CTD.bo_tim_ten_nam({1: LU, 2: "Lu XY. Bài thứ hai. J. 2016;2:2."})
    assert hai("Lu 2016") == [], "hai nguồn cùng họ, cùng năm thì bỏ qua"


# ───────────────────────────── 3. Đánh số ─────────────────────────────
def test_ten_nam_trong_cau_co_so_tham_khao():
    than, muc = _tach(BN._danh_so_lai(_bai("## II. PHƯƠNG PHÁP\n\nCỡ mẫu theo Lu 2016 cho giới hạn đồng thuận.\n\n"
                                           "Phân tích theo Bland & Altman 1999 [2].", LU, BLAND))[0])
    assert "theo Lu 2016 [1] cho" in than and "Bland & Altman 1999 [2]." in than, "câu đã có số thì không thêm"
    assert muc == [("1", "Lu"), ("2", "Bland")]


def test_ngoac_gom_nhieu_nguon_thi_nguon_nao_cung_co_so():
    van = "## II. PHƯƠNG PHÁP\n\nGiới hạn đồng thuận (Bland & Altman 1999 [2]; Lu 2016; STREGA 2009)."
    than, muc = _tach(BN._danh_so_lai(_bai(van, LU, BLAND))[0])
    assert "(Bland & Altman 1999 [1]; Lu 2016 [2]; STREGA 2009 [3])" in than
    assert [x[1] for x in muc] == ["Bland", "Lu", "Little"], "chuẩn báo cáo lấy dòng ở sổ chuẩn"


def test_nguon_da_xac_minh_cua_de_tai_vao_danh_muc():
    """Nguồn chưa có trong danh mục của bài nhưng đề tài đã xác minh thì thêm; nguồn lạ thì giữ chữ, không đoán."""
    van = "## II. PHƯƠNG PHÁP\n\nTheo [1], cỡ mẫu dùng Lu 2016 và Nguyen 2020."
    than, muc = _tach(BN._danh_so_lai(_bai(van, BLAND), [LU])[0])
    assert "Lu 2016 [2] và Nguyen 2020." in than and [x[1] for x in muc] == ["Bland", "Lu"]


def test_pmid_thu_hai_trong_ngoac_cung_vao_danh_muc():
    van = "## I. ĐẶT VẤN ĐỀ\n\nCác tổng quan hiện có (PMID 10501650, 27838682) báo khác nhau."
    than, muc = _tach(BN._danh_so_lai(_bai(van, BLAND), [LU])[0])
    assert "hiện có [1][2] báo" in than and "PMID" not in than and len(muc) == 2


def test_tuyen_bo_dang_o_hai_tap_chi_ghi_mot_dong():
    assert CTD.khoa_ten_bai(TARGET_BMJ) == CTD.khoa_ten_bai(TARGET_JAMA) != ""
    assert CTD.khoa_ten_bai(LU) != CTD.khoa_ten_bai(BLAND)
    van = "## II. PHƯƠNG PHÁP\n\nTheo [1]. Bảng kiểm [2, 3]. Đo theo [4] và [3]."
    than, muc = _tach(BN._danh_so_lai(_bai(van, LU, TARGET_JAMA, TARGET_BMJ, BLAND))[0])
    assert "Theo [1]. Bảng kiểm [2]. Đo theo [3] và [2]." in than, than
    assert [x[1] for x in muc] == ["Lu", "Cashin", "Bland"]


def test_tom_tat_khong_giu_ten_nam_trong_ngoac():
    van = ("## TÓM TẮT\n\nGiới hạn đồng thuận (Bland & Altman 1999). Theo chuẩn (Nguyen 2020).\n\n"
           "## II. PHƯƠNG PHÁP\n\nTheo [1].")
    than = _tach(BN._danh_so_lai(_bai(van, BLAND))[0])[0]
    assert "Giới hạn đồng thuận. Theo chuẩn (Nguyen 2020)." in than, "nguồn lạ thì giữ chữ cho người viết thấy"


@pytest.mark.parametrize("vao, ra", [
    ("Ngưỡng định trước (Altman & Royston 2006 [7]).", "Ngưỡng định trước [7]."),
    ("Trọng số (Barlow 1994 [4]; Therneau & Li 1999 [5]).", "Trọng số [4][5]."),
    ("Phân tích (STREGA 2009 [8]): đơn vị là người.", "Phân tích [8]: đơn vị là người."),
    ("Phân tích theo đề cương (CONSORT mở rộng không kém hơn, Piaggio 2012 [8]); cùng mô hình.",
     "Phân tích theo đề cương [8]; cùng mô hình."),
    ("Không tính cỡ mẫu (JBI 2020 — Peters 2020 [9]).", "Không tính cỡ mẫu [9]."),
    ("Ngưỡng (Altman & Royston 2006).", "Ngưỡng (Altman & Royston 2006)."),
    ("Tuổi (trung vị 60, năm 2006 [7]).", "Tuổi (trung vị 60, năm 2006 [7])."),
])
def test_ngoac_chi_nhac_lai_ten_nguon_con_so(vao, ra):
    assert BN._dan_gon(vao) == ra


# ───────────────────────────── 4. Số mục của bảng kiểm ─────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ("*Lý do chọn thiết kế giai thừa (CONSORT giai thừa 2023 mục 2a):* Hai thuốc.",
     "*Lý do chọn thiết kế giai thừa:* Hai thuốc."),
    ("*Ngẫu nhiên hoá vào bốn nhóm (mục 8–10):* Một lần.", "*Ngẫu nhiên hoá vào bốn nhóm:* Một lần."),
    ("**Dữ liệu thường quy (RECORD 2015):**", "**Dữ liệu thường quy:**"),
    ("**Trình bày ca (CARE 2013 mục 5–10):**", "**Trình bày ca:**"),
    ("Số người (CONSORT giai thừa 2023 mục 13a, 16; cộng hai nhóm của sổ): 10.",
     "Số người (cộng hai nhóm của sổ): 10."),
    ("Báo theo từng so sánh (CONSORT giai thừa 2023 mục 13b, 16).", "Báo theo từng so sánh."),
    ("Đọc kèm hiệu ứng khi có B (CONSORT giai thừa 2023, hộp 2); lực thấp.",
     "Đọc kèm hiệu ứng khi có B (CONSORT giai thừa 2023); lực thấp."),
    ("Sai lệch xét ở mức tổng quan (AMSTAR 2 mục 15).", "Sai lệch xét ở mức tổng quan (AMSTAR 2 mục 15)."),
])
def test_so_muc_cua_bang_kiem_khong_in_trong_bai(vao, ra):
    assert BN._lam_sach_dong(vao, {}, {}) == ra


def test_ten_chuan_viet_bang_tieng_viet_co_so():
    than = _tach(BN._danh_so_lai(_bai("## II. PHƯƠNG PHÁP\n\nĐọc kèm (CONSORT giai thừa 2023); theo [1].", LU))[0])[0]
    assert "(CONSORT giai thừa 2023 [1]); theo [2]." in than and BN._dan_gon(than).count("Đọc kèm [1]") == 1


# ───────────────────────────── 5. Câu nêu chuẩn báo cáo và công cụ ─────────────────────────────
PP = ("## II. PHƯƠNG PHÁP\n\nĐây là mô phỏng thử nghiệm đích, báo cáo theo chuẩn TARGET 2025.  \n\n"
      "*Biến trích xuất từ mỗi nghiên cứu (từ điển dữ liệu):* Nguy cơ sai lệch RoB 2; cỡ mẫu.  \n\n"
      "Bài cũng theo TARGET 2025, chuẩn báo cáo riêng của thiết kế [2, 3] — bảng kiểm ở Phụ lục.  \n\n"
      "*Nguồn dữ liệu:* hồ sơ bệnh án. Đánh giá bằng RoB 2 cho từng thử nghiệm, rồi RoB 2 lần nữa [1].\n\n"
      "## III. KẾT QUẢ\n\nKhông.")


def _chuan(monkeypatch, *ten):
    monkeypatch.setattr(BN, "_chuan_cua_bai", lambda _s, _o: (list(ten), "cohort", "", {}))


def test_cau_neu_chuan_va_cong_cu_co_so(monkeypatch, tmp_path):
    _chuan(monkeypatch, "TARGET 2025")
    than, muc = _tach(BN._dan_nguon_chuan(_bai(PP, LU, TARGET_BMJ, TARGET_JAMA), tmp_path))
    assert "báo cáo theo chuẩn TARGET 2025 [1].  " in than
    assert "(từ điển dữ liệu):* Nguy cơ sai lệch RoB 2; cỡ mẫu" in than, "tên biến trích xuất không phải chỗ dẫn nguồn"
    assert "bằng RoB 2 [2] cho từng thử nghiệm, rồi RoB 2 lần nữa [3]." in than, than
    assert [x[1] for x in muc] == ["Cashin", "Sterne", "Lu"]


def test_cau_neu_lai_chuan_da_neu_thi_bo(monkeypatch, tmp_path):
    _chuan(monkeypatch, "TARGET 2025")
    than = _tach(BN._dan_nguon_chuan(_bai(PP, LU, TARGET_BMJ, TARGET_JAMA), tmp_path))[0]
    assert "Bài cũng theo" not in than and "cỡ mẫu.  \n\n*Nguồn dữ liệu:*" in than
    _chuan(monkeypatch, "STROBE 2007")
    than = _tach(BN._dan_nguon_chuan(_bai(PP, LU, TARGET_BMJ, TARGET_JAMA), tmp_path))[0]
    assert "theo chuẩn STROBE 2007 [1]." in than and "Bài cũng theo TARGET 2025" in than, "chuẩn khác thì giữ câu"


def test_dong_bo_ten_chuan_giu_so(monkeypatch, tmp_path):
    monkeypatch.setattr(BN, "_chuan_cua_bai", lambda _s, _o: (["STROBE 2007", "RECORD 2015"], "cohort", "", {"a": {}}))
    monkeypatch.setattr(G7, "bang_kiem_ban_gui_g7", lambda *_a: "| Mục |")
    van = ("## TÓM TẮT\n\nBáo cáo theo chuẩn STROBE.\n\n## II. PHƯƠNG PHÁP\n\nBáo cáo theo chuẩn STROBE 2007 [3].\n\n"
           "## PHỤ LỤC — BẢNG KIỂM CHUẨN BÁO CÁO\n\ncũ\n")
    ra = BN._dong_bo_chuan_bao_cao(van, tmp_path)
    assert "Báo cáo theo chuẩn STROBE 2007 và RECORD 2015.\n" in ra
    assert "Báo cáo theo chuẩn STROBE 2007 [3] và RECORD 2015.\n" in ra


# ───────────────────────────── 6. Thể lệ tạp chí ─────────────────────────────
def test_phan_khong_duoc_trich_dan_bo_so_da_co_o_phan_khac():
    van = _bai("## 1. ĐẶT VẤN ĐỀ\n\nNguồn [1].\n\n## 3. KẾT QUẢ\n\nKết quả một [1]. Kết quả hai [1, 2].\n\n"
               "## 5. KẾT LUẬN\n\nKhép lại [1].", LU, BLAND)
    ra = TL.bo_trich_dan_cam(van, ("KẾT QUẢ", "KẾT LUẬN"))
    assert "Nguồn [1]." in ra and "Kết quả một. Kết quả hai [2]." in ra and "Khép lại." in ra
    assert TL.bo_trich_dan_cam(van, ()) == van


def test_nguon_khong_co_trong_danh_muc_la_loi():
    assert CTD.ten_nam_thieu_nguon("Mô hình (Barlow 1994; Lu 2016 [2]) và (PRISMA 2020), (Helsinki 2024).") == \
        ["Barlow 1994"]
    assert CTD.ten_nam_thieu_nguon("Tuyến (Hà Nội 2024) và (tuổi 60, năm 2020).") == []


def test_ban_gui_di_bao_nguon_ngoai_danh_muc(out, monkeypatch):
    goc = BN.ban_gui_di
    monkeypatch.setattr(BN, "ban_gui_di", lambda *a, **k: goc(*a, **k).replace(
        "## TÀI LIỆU THAM KHẢO", "Theo mô hình khác (Barlow 1994).\n\n## TÀI LIỆU THAM KHẢO", 1))
    loi = [x for x in TL.loi_ban_gui(out, TT.MA) if "danh mục tài liệu tham khảo không có" in x]
    assert loi and "Barlow 1994" in loi[0]


@pytest.mark.parametrize("tom_tat, cau", [
    ("**Phơi nhiễm:** Phơi nhiễm: chỉ số khối cơ thể.", ("Phơi nhiễm", "chỉ số khối cơ thể.")),
    ("**Kết cục:** Kết cục chính: tử vong.", ("Kết cục", "Kết cục chính: tử vong.")),
])
def test_nhan_tom_tat_khong_lap_chu_dan(tom_tat, cau):
    assert TL._doan_nhan(tom_tat)[0] == cau


# ───────────────────────────── 7. Phương pháp chỉ kể việc đề tài đã khai ─────────────────────────────
def _meta(ma: str, **muc) -> dict:
    return {"gate_params": {"G1": {"design": "case_control", "bien_the_thiet_ke": {"ma": ma, **muc}}}}


def _chu(ra: dict) -> str:
    return "\n".join(x for v in ra.values() for x in v)


def test_lien_quan_di_truyen_khong_in_san_viec_da_lam(tmp_path):
    """Đề tài chỉ khai cách đọc kiểu gen: bản cũ vẫn in «5% số mẫu chạy lặp mù», «đã ghép theo dân tộc»."""
    ra = _chu(G7._khoi_di_truyen_g7(_meta("genetic_association", dinh_kieu_gen="Giải trình tự Sanger một lượt"),
                                    tmp_path))
    assert "*Phương pháp định kiểu gen (STREGA 2009 mục 8b):* Giải trình tự Sanger một lượt" in ra
    for chu in ("5%", "lặp mù", "cùng lô", "không trả kết quả", "không giải trình tự", "ghép theo dân tộc",
                "chủ nhiệm giữ", "Không suy luận"):
        assert chu not in ra, chu
    assert re.search(r"Bảo vệ dữ liệu di truyền[^\n]*\[CẦN", ra), "chưa có quy trình dữ liệu thì để ô chờ"


def test_lien_quan_di_truyen_chep_loi_khai_va_quy_trinh_du_lieu(tmp_path):
    with (tmp_path / "_quy-trinh-du-lieu.csv").open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([["muc", "gia_tri"], ["an_danh", "Phiếu chỉ mang mã nghiên cứu"],
                                 ["huy_bang_noi", "Bảng nối mã do chủ nhiệm giữ, huỷ sau khi khoá dữ liệu"]])
    ra = _chu(G7._khoi_di_truyen_g7(_meta("genetic_association", hardy_weinberg="Kiểm định chính xác ở nhóm chứng",
                                          suy_luan_kieu_gen="Chỉ dùng kiểu gen đo trực tiếp"), tmp_path))
    assert "*Cân bằng Hardy–Weinberg (STREGA 2009 mục 12f):* Kiểm định chính xác ở nhóm chứng" in ra
    assert "*Suy luận kiểu gen và đơn bội (STREGA 2009 mục 12g):* Chỉ dùng kiểu gen đo trực tiếp" in ra
    assert "phiếu chỉ mang mã nghiên cứu. Bảng nối mã do chủ nhiệm giữ, huỷ sau khi khoá dữ liệu." in ra
    assert "[CẦN" not in ra


def test_sinh_thai_chi_noi_dieu_bo_du_lieu_cho_biet():
    ra = _chu(G7._khoi_sinh_thai_g7(_meta("ecological")))
    assert "bộ dữ liệu phân tích chỉ gồm số liệu gộp theo khu vực" in ra and "không truy cập" not in ra
    assert "nếu có, chỉ đúng ở mức khu vực" in ra


@pytest.mark.parametrize("nguon, muc_dich", [
    ("trích hồ sơ bệnh án điện tử", "vốn được ghi nhận cho mục đích chăm sóc người bệnh, "),
    ("dữ liệu bảo hiểm y tế toàn tỉnh", "vốn được ghi nhận cho mục đích thanh toán chi phí khám chữa bệnh, "),
    ("bệnh án điện tử ghép với BHYT", "vốn được ghi nhận cho mục đích chăm sóc người bệnh và thanh toán chi phí khám "
                                       "chữa bệnh, "),
    ("bộ số liệu của điều tra dân số", ""),
])
def test_muc_dich_cua_nguon_co_san_doc_tu_loi_khai(tmp_path, nguon, muc_dich):
    ra = G7._khoi_record_g7(tmp_path, {}, {"data_collection_method": nguon},
                            {"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA"})
    bl = "\n".join(x for v in ra.values() for x in v)
    assert f"có sẵn ({nguon}), {muc_dich}không thu thập cho câu hỏi nghiên cứu này." in bl, bl


# ───────────────────────────── 8. Mỗi ý một lần, chỉ dẫn đúng chỗ ─────────────────────────────
def test_luu_y_chung_khong_lap_o_ket_qua_khi_ban_luan_da_co():
    chung = "Lưu ý: liên quan của một biến thể không đồng nghĩa với nhân quả ở mức phân tử [8, 12].  "
    co_so = "Lưu ý: KTC 95% của tương tác (0,975 đến 23,5) không chứa 0.  "
    ban_luan = "Diễn giải thận trọng: liên quan của một biến thể không nói về cơ chế nhân quả.  "
    assert BN._bo_luu_y_lap([chung, co_so, ban_luan]) == [co_so, ban_luan], "lưu ý mang số của bài thì giữ"
    assert BN._bo_luu_y_lap([chung, co_so]) == [chung, co_so], "Bàn luận chưa có thì giữ ở Kết quả"


def test_tac_gia_da_ban_chieu_cua_loi_dinh_kieu_gen_thi_may_khong_them(tmp_path):
    meta = _meta("genetic_association", nhieu_so_sanh="Một biến thể định trước")
    ra = _chu(G7._khoi_di_truyen_g7(meta, tmp_path, "lỗi định kiểu gen không phụ thuộc nhóm nên kéo về phía không"))
    assert "Chiều của sai lệch" not in ra and "Diễn giải thận trọng" in ra
    ra = _chu(G7._khoi_di_truyen_g7(meta, tmp_path, "chỉ định kiểu gen một biến thể; một cơ sở"))
    assert "Chiều của sai lệch" in ra
    assert "được báo cáo ở phần Kết cục chính" in ra and "ở trên" not in ra, "câu này đứng trước kết quả"


@pytest.mark.parametrize("vao, ra", [
    ("| Odds phơi nhiễm ở nhóm bệnh cao hơn |", "| Số chênh phơi nhiễm ở nhóm bệnh cao hơn |"),
    ("Odds ratio (OR)", "Odds ratio (OR)"),
])
def test_odds_viet_hoa_cung_thanh_so_chenh(vao, ra):
    assert BN._mot_kieu_viet(vao) == ra


@pytest.mark.parametrize("pham_vi", ["phân tích", "của phân tích chính"])  # câu của bản nháp cũ và câu từ 27/12/2026
def test_so_nguoi_duoc_phan_tich_noi_mot_lan(pham_vi):
    du = f"Đủ dữ liệu mọi biến {pham_vi} (complete case): "
    dau = "786 người được đưa vào phân tích (262 người ở nhóm ca bệnh, 524 người ở nhóm chứng).  "
    giua = "Chứng được chọn theo tập nguy cơ nên một người có thể vào hơn một bộ ghép.  "
    khong_thieu = "Không người nào thiếu dữ liệu trong số 786 người được phân tích.  "
    vao = [dau, giua, "Số người được phân tích: 786   ",
           f"{du}786/786 (100,0%)   ", khong_thieu]
    assert BN._gon_so_nguoi_phan_tich(vao) == [dau, giua, khong_thieu]
    khac = [dau, "Số người được phân tích: 780   ", f"{du}780/786 (99,2%)   ", khong_thieu]
    ra = BN._gon_so_nguoi_phan_tich(khac)
    assert "Số người được phân tích: 780   " in ra and any("780/786" in d for d in ra), "số khác nhau thì giữ cả hai"
    con_thieu = [f"{du}780/786 (99,2%)   ",
                 "Không người nào thiếu dữ liệu ở các biến của mô hình trong số 780 người được phân tích.  "]
    assert any("780/786" in d for d in BN._gon_so_nguoi_phan_tich(con_thieu)), "sáu người thiếu thì phải còn nói"


@pytest.mark.parametrize("bo_ba, k", [
    (("−2,435", "−5,873", "1,003"), 2), (("1,535", "0,999", "2,357"), 3), (("−0,512", "−1,204", "0,003"), 3)])
def test_moc_khong_khac_biet_cua_hieu_so_la_0(bo_ba, k):
    assert BN._chu_so_bo_ba(*bo_ba) == k


@pytest.mark.parametrize("vao, ra", [
    ("Theo dõi 6 tháng. Hai trục được báo tách riêng: ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng.",
     "Theo dõi 6 tháng. Ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng."),
    ("Theo dõi 6 tháng. Hai trục được báo tách riêng.", "Theo dõi 6 tháng."),
    ("676 người, yếu tố A = «Yếu tố A — tin nhắn nhắc uống thuốc», yếu tố B = Yếu tố B — tự đo huyết áp, 6 tham số",
     "676 người, yếu tố A là tin nhắn nhắc uống thuốc, yếu tố B là tự đo huyết áp, 6 tham số"),
])
def test_chu_cua_quy_trinh_khong_vao_bai(vao, ra):
    assert BN._mot_kieu_viet(vao) == ra
