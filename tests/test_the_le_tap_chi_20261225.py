# -*- coding: utf-8 -*-
"""Bản gửi đi của bài viết theo thể lệ tạp chí đích (25/12/2026).

Đo 59 bài giả lập trước khi sửa: tóm tắt 267–804 từ khi thể lệ cho 250, chín đến mười sáu nhãn thay cho bốn phần, trích
dẫn gộp «[2–4]» ở mọi bài, không bài nào có tên bài và tóm tắt tiếng Anh; bộ đo thể lệ có từ 19/11/2026 mà không khâu
nào gọi. Tạp chí nhận bài tiếng Anh thì cả dây chuyền vẫn đưa bản tiếng Việt vào gói nộp.

Dữ liệu tổng hợp, không có thông tin người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import docx
import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import chay_xuyen_suot as CXS  # noqa: E402
import chuan_trinh_bay as CTB  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import g9_quality_gate as G9Q  # noqa: E402
import kiem_ban_thao_tap_chi as KB  # noqa: E402
import md2docx_vn as M2D  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_g9_auto as G9A  # noqa: E402
import the_le_tap_chi as TL  # noqa: E402
import thu_gui_tap_chi as TGTC  # noqa: E402

from tests import test_chay_xuyen_suot_20261222 as TX  # noqa: E402

MA = "ZZ-THE-LE"
TC_175, TC_CHUA_DOC, TC_ANH = "Tạp chí Y Dược Thực hành 175", "Tạp chí thử nghiệm Việt Nam", "Journal of Test Medicine"
TEN = "Nhắc uống thuốc và kiểm soát huyết áp ở người tăng huyết áp: thử nghiệm ngẫu nhiên có đối chứng"
TOM_TAT = """**Đặt vấn đề:** Lượt tìm tài liệu của nghiên cứu này ghi nhận 12 bài. Tuy nhiên, chưa có thử nghiệm nào ở \
phòng khám tuyến tỉnh. Phần lớn người bệnh chưa đạt đích.

**Mục tiêu:** So sánh tỷ lệ đạt huyết áp đích sau 12 tuần giữa hai nhóm.

**Thiết kế:** Thử nghiệm ngẫu nhiên có đối chứng, hai nhóm song song (parallel group). Báo cáo theo chuẩn CONSORT.

**Địa điểm và thời gian:** Phòng khám ngoại trú của một bệnh viện tỉnh; thu thập số liệu từ ngày 01/02/2026 đến ngày \
30/06/2026, tuyển người tham gia đến ngày 31/03/2026.

**Đối tượng:** 220 người được phân bổ ngẫu nhiên, 208 người được phân tích; tiêu chí nhận: Từ 18 tuổi trở lên; Tăng \
huyết áp đang điều trị; Có điện thoại nhận được tin nhắn; tiêu chí loại: Có thai; Suy thận giai đoạn cuối.

**Can thiệp:** Tin nhắn nhắc uống thuốc mỗi ngày so với chăm sóc thường quy.

**Phân bổ và làm mù:** Phân bổ theo khối, giấu bằng phong bì; người đánh giá kết cục không biết nhóm.

**Kết cục:** Kết cục chính: Tỷ lệ đạt huyết áp đích; đo bằng Máy đo điện tử đã hiệu chuẩn; thời điểm: Tuần 12.

Kết cục phụ: Tuân thủ điều trị; Biến cố bất lợi.

**Kết quả:** Trong 220 người được phân bổ ngẫu nhiên, 208 người được phân tích; tỷ lệ đạt đích là 61,5% ở nhóm can \
thiệp và 47,1% ở nhóm chứng, tỷ số nguy cơ 1,31 (KTC 95% 1,02 đến 1,67). Kết quả giữ nguyên khi phân tích ca đầy đủ.

**Tác hại:** Hai người (1,9%) ở nhóm can thiệp chóng mặt; không có biến cố nghiêm trọng.

**Kết luận:** Tin nhắn nhắc uống thuốc làm tăng tỷ lệ đạt huyết áp đích. Cần nghiên cứu theo dõi dài hơn.

**Đăng ký:** ClinicalTrials.gov NCT01234567, https://clinicaltrials.gov/study/NCT01234567 (đăng ký ngày 15/01/2026)
"""


def _bang(so: int, ten: str) -> str:
    return f"*{ten}*\n\n| Đặc điểm | Giá trị |\n|---|---|\n| Hàng {so} | {so},5 |\n"


BAI = f"""# Khung bản thảo

## TIÊU ĐỀ

{TEN}

## TÁC GIẢ

PGS.TS. Người Viết A¹ (chủ nhiệm) · ThS.BS. Người Viết B² · Người Viết C²

¹ Khoa Khám bệnh, bệnh viện chủ trì

² Bộ môn Nội, trường đại học phối hợp

**Tác giả liên lạc:** Người Viết A — liên hệ qua đơn vị chủ trì

## TÓM TẮT

{TOM_TAT}
**Từ khoá:** Hypertension; Medication Adherence; Diabetes Mellitus, Type 2

---

## I. GIỚI THIỆU

Tuân thủ điều trị thấp ở người tăng huyết áp [1–3]. Phần lớn người bệnh chưa đạt đích [4, 5].

## II. PHƯƠNG PHÁP

**Thiết kế nghiên cứu:** Thử nghiệm ngẫu nhiên có đối chứng, theo dõi 12 tuần, ở người từ 18 tuổi trở lên.

**Thời gian:** Từ ngày 01/02/2026 đến ngày 30/06/2026, tuyển người tham gia đến ngày 31/03/2026.

**Kiểm soát sai lệch:** Người đánh giá không biết nhóm được phân. Máy đo được hiệu chuẩn mỗi tháng.

**Đạo đức:** Nghiên cứu được Hội đồng Đạo đức phê duyệt (số: HD-01). Người tham gia ký đồng thuận.

## III. KẾT QUẢ

**Người tham gia:** Phân bổ ngẫu nhiên 220 người, phân tích 208 người.

{_bang(1, "Đặc điểm nền của 208 người")}
Tỷ lệ đạt đích là 61,5% và 47,1%, tỷ số nguy cơ 1,31 (KTC 95% 1,02 đến 1,67). Hai người (1,9%) chóng mặt.

## IV. BÀN LUẬN

**Hạn chế:** Một phòng khám, nên khả năng suy rộng hạn chế.

## V. KẾT LUẬN

Tin nhắn nhắc uống thuốc làm tăng tỷ lệ đạt huyết áp đích.

## KHAI BÁO

**Tài trợ:** Không có tài trợ bên ngoài.

## TÀI LIỆU THAM KHẢO

[1] Smith J, Brown A, Lee K, Park S. Text messages and adherence. Lancet. 2021 Mar 4;397(10278):784-92. doi: 10.1/a1.
[2] Tran B, Le C. Adherence in clinics. BMJ. 2020;369:m1. PMID: 22222222.
[3] Ngo D, et al. Tuân thủ điều trị ở phòng khám. Tạp chí thử. 2019;12(3):45-50.
[4] Bộ Y tế. Quyết định số 01/QĐ-BYT về quản lý tăng huyết áp.
[5] Hoang E. Blood pressure targets. JAMA. 2018;320(1):1-9. doi: 10.1/a5.
"""
BAN_NOP = {
    "tu_khoa": ["tăng huyết áp", "tuân thủ điều trị", "tin nhắn"],
    "ten_bai_en": "Text message reminders and blood pressure control: a randomised trial",
    "tom_tat_en": {
        "dat_van_de": "Adherence is low. Objective: to compare blood pressure control at 12 weeks between two groups.",
        "phuong_phap": "Randomised parallel-group trial at one provincial clinic in adults aged 18 years or older with "
                       "treated hypertension. Daily text message reminders were compared with usual care.",
        "ket_qua": "Of 220 people randomised, 208 were analysed; control was 61.5% versus 47.1%, risk ratio 1.31 (95% "
                   "CI 1.02 to 1.67). Two people (1.9%) had dizziness; no serious events occurred.",
        "ket_luan": "Reminders increased blood pressure control. Registration: ClinicalTrials.gov NCT01234567."}}


@pytest.fixture()
def out(tmp_path, monkeypatch):
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda *_a: {})
    monkeypatch.setattr(BN, "_nhom_cua", lambda *_a: {})
    monkeypatch.setattr(BN, "BASE", tmp_path)
    monkeypatch.setattr(TL, "BASE", tmp_path)
    d = tmp_path / "exports" / MA
    d.mkdir(parents=True)
    (d / f"G7_A8_MANUSCRIPT_{MA}.md").write_text(BAI, encoding="utf-8", newline="\n")
    (d / "G1_checkpoint.json").write_text(json.dumps({"design": {"internal_code": "rct"}}), encoding="utf-8",
                                          newline="\n")
    _khai(d, G7={"target_journal": TC_175, "ban_nop": BAN_NOP})
    return d


def _khai(d: Path, **cong) -> None:
    (d / "study_meta.json").write_text(json.dumps(
        {"title": TEN, "administrative": {"irb_name": "Hội đồng Đạo đức bệnh viện chủ trì"},
         "gate_params": {"G1": {"design": "rct"}, **cong}}, ensure_ascii=False), encoding="utf-8", newline="\n")


def _sua_bai(d: Path, *cap) -> str:
    p = d / f"G7_A8_MANUSCRIPT_{MA}.md"
    van = p.read_text(encoding="utf-8")
    for cu, moi in cap:
        assert van.count(cu) == 1, cu
        van = van.replace(cu, moi)
    p.write_text(van, encoding="utf-8", newline="\n")
    return van


def _rut(tran: int, kieu: str = "bon_phan", thieu=lambda _t: frozenset(), loai: str = "", tt: str = TOM_TAT):
    return TL.rut_gon(tt, tran, kieu, thieu, TEN, loai)


# ═════════════════════════════════ 1. Rút gọn Tóm tắt: chỉ bỏ mảnh, không viết lại ═════════════════════════════════
def test_du_cho_thi_khong_bo_manh_nao():
    tt, bo = _rut(1000)
    assert bo == [] and re.findall(r"(?m)^\*\*([^*]+):\*\*", tt) == ["Đặt vấn đề", "Phương pháp", "Kết quả", "Kết luận"]
    assert "https://clinicaltrials.gov/study/NCT01234567 (đăng ký ngày 15/01/2026)." in tt
    assert "Đặt vấn đề:** Chưa có thử nghiệm nào ở phòng khám tuyến tỉnh." in tt, "bỏ câu đếm lượt tìm của hệ"
    assert "từ 01/02/2026 đến 30/06/2026" in tt
    for chu in ("Lượt tìm tài liệu", "CONSORT", "parallel"):
        assert chu not in tt, f"đã có ở thân bài hoặc ở phần Phương pháp: {chu}"


def test_bo_theo_thu_tu_va_dung_lai_ngay_khi_du():
    tt, bo = _rut(243)
    assert 230 < TL._dem_chat(tt) <= 243
    assert bo[0] == "Kết cục phụ: tuân thủ điều trị; biến cố bất lợi"
    assert "tuyển người tham gia đến ngày 31/03/2026" in bo and "tiêu chí loại: có thai; suy thận giai đoạn cuối" in tt
    assert "208 người được phân tích" in bo and tt.count("208 người được phân tích") == 1, "Kết quả đã nêu lại số này"
    assert tt.endswith("Đăng ký: ClinicalTrials.gov NCT01234567."), "đường dẫn và ngày đăng ký đã đủ ở thân bài"


def test_khong_them_chu_so_nao_ngoai_ban_goc():
    so = lambda chu: set(re.findall(r"\d+(?:[.,/]\d+)*%?", chu))  # noqa: E731
    for tran in (250, 180, 120):
        tt = _rut(tran)[0]
        assert so(tt) <= so(TOM_TAT)
        goc = " ".join(TOM_TAT.replace("ngày ", "").split()).casefold()
        for cau in re.split(r"\*\*[^*]+\*\*|[.;]\s+|[.;]$", tt.replace("ngày ", "")):
            cau = re.sub(r"^\s*(?:Mục tiêu|Thiết kế|Đối tượng|Can thiệp|Đăng ký): ", "", cau).strip().casefold()
            assert cau in goc, cau


def test_ket_qua_chinh_muc_tieu_va_tac_hai_khong_bao_gio_bo():
    tt, _bo = _rut(10)
    assert TL._dem_chat(tt) > 10, "còn dài thì để dài cho người viết sửa, không bỏ kết quả"
    for chu in ("tỷ số nguy cơ 1,31 (KTC 95% 1,02 đến 1,67)", "Hai người (1,9%)", "không có biến cố nghiêm trọng",
                "so sánh tỷ lệ đạt huyết áp đích", "Can thiệp: tin nhắn nhắc uống thuốc", "NCT01234567",
                "Tin nhắn nhắc uống thuốc làm tăng tỷ lệ đạt huyết áp đích."):
        assert chu in tt, chu
    assert "Kết quả giữ nguyên khi phân tích ca đầy đủ" not in tt


def test_bo_manh_lam_mat_muc_chuan_bao_cao_thi_tra_lai():
    can = lambda chu: lambda t: frozenset() if chu in t.casefold() else frozenset({chu})  # noqa: E731
    for chu in ("giấu bằng phong bì", "tuần 12", "từ 18 tuổi trở lên"):
        tt, bo = _rut(100, thieu=can(chu))
        assert chu in tt and chu not in " ".join(bo), chu
        assert chu not in _rut(100)[0], "không có chuẩn nào đòi thì mảnh này đã bị bỏ"


def test_ghep_lai_da_mat_mot_muc_thi_van_rut_duoc_phan_con_lai():
    """Câu nêu chuẩn báo cáo bỏ lúc ghép; mục ấy (nếu có) do cổng G7 báo, không được làm bước rút gọn đứng im."""
    tt, bo = _rut(250, thieu=lambda t: frozenset() if "CONSORT" in t else frozenset({"chuan"}))
    assert bo and TL._dem_chat(tt) <= 250


def test_tieu_chi_nhan_giu_lai_la_benh_cua_quan_the_nghien_cuu():
    tt, bo = _rut(150)
    assert "Đối tượng: tăng huyết áp đang điều trị." in tt and "có điện thoại nhận được tin nhắn" in bo
    assert "Đối tượng: từ 18 tuổi trở lên; tăng huyết áp đang điều trị" in _rut(250)[0], "không lặp chữ dẫn sau nhãn"
    hai = ["Tăng huyết áp đang điều trị", "Có điện thoại nhận được tin nhắn"]
    nguoc = TOM_TAT.replace("; ".join(hai), "; ".join(hai[::-1]))
    assert nguoc != TOM_TAT and "Đối tượng: tăng huyết áp đang điều trị." in _rut(150, tt=nguoc)[0], "không theo thứ tự"


def test_so_nguoi_chi_bo_khi_ket_qua_neu_lai():
    tt, bo = _rut(150, tt=TOM_TAT.replace("Trong 220 người được phân bổ ngẫu nhiên, 208 người được phân tích; tỷ lệ",
                                          "Tỷ lệ"))
    assert "Đối tượng: 220 người được phân bổ ngẫu nhiên, 208 người được phân tích; tăng huyết áp" in tt, tt
    assert not [x for x in bo if x.startswith(("220", "208"))]


def test_kieu_trinh_bay_theo_loai_bai_va_tap_chi_chua_doc():
    mot_doan = _rut(250, "mot_doan", loai="tong_quan")[0]
    assert "\n" not in mot_doan and "**" not in mot_doan and "Phương pháp: " in mot_doan and "Kết luận: " in mot_doan
    nhan_cu = _rut(1000, "nhan_cu")[0]
    assert "**Can thiệp:** Tin nhắn nhắc uống thuốc" in nhan_cu and "**Phương pháp:**" not in nhan_cu
    ca = _rut(120, loai="ca_lam_sang")[1]
    assert any(x.startswith("thử nghiệm ngẫu nhiên có đối chứng") for x in ca), "bài một ca: phần phương pháp bỏ trước"


def test_nghien_cuu_giai_thua_neu_du_cac_yeu_to():
    tt = _rut(20, tt=TOM_TAT.replace("Tin nhắn nhắc uống thuốc mỗi ngày so với chăm sóc thường quy",
                                     "Yếu tố A: tin nhắn hằng ngày; yếu tố B: gọi điện hằng tuần"))[0]
    assert "yếu tố A: tin nhắn hằng ngày; yếu tố B: gọi điện hằng tuần" in tt


# ═════════════════════════════════ 2. Cách trình bày của tạp chí ═════════════════════════════════
@pytest.mark.parametrize("vao, ra", [
    ("thấp [2–4] và [7, 9].", "thấp [2],[3],[4] và [7],[9]."), ("một bài [5].", "một bài [5]."),
    ("eGFR 6,90 [6,50–7,10]", "eGFR 6,90 [6,50–7,10]"), ("[12] Smith J. Dose [2–4] study.", "[12] Smith J. Dose [2–4] "
                                                                                              "study.")])
def test_moi_trich_dan_mot_ngoac(vao, ra):
    assert TL.tach_trich_dan(vao) == ra


@pytest.mark.parametrize("vao, ra", [
    ("[1] Smith J, Brown A, Lee K, Park S. Text messages. Lancet. 2021 Mar 4;397(10278):784-92. doi: 10.1/a1.",
     "[1] Smith J, Brown A, Lee K et al. (2021). Text messages. *Lancet*, 397(10278), 784–92. doi:10.1/a1."),
    ("[2] Tran B, Le C. Adherence. BMJ. 2020;369:m1. PMID: 22222222.",
     "[2] Tran B, Le C (2020). Adherence. *BMJ*, 369, m1. PMID: 22222222."),
    ("[3] Ngo D, et al. Tuân thủ điều trị. Tạp chí thử. 2019;12(3):45-50.",
     "[3] Ngo D và cộng sự (2019). Tuân thủ điều trị. *Tạp chí thử*, 12(3), 45–50."),
    ("[4] Bộ Y tế. Quyết định số 01/QĐ-BYT về quản lý tăng huyết áp.",
     "[4] Bộ Y tế. Quyết định số 01/QĐ-BYT về quản lý tăng huyết áp.")])
def test_danh_muc_nam_dung_sau_tac_gia(vao, ra):
    assert TL.tai_lieu_nam_truoc(vao) == ra


def test_khoi_tac_gia_khong_hoc_vi_va_danh_dau_tac_gia_lien_he():
    khoi = TL.bo_hoc_vi("PGS.TS. Người Viết A¹ (chủ nhiệm) · ThS.BS. Người Viết B² · BSCKII. Người Viết C²\n\n"
                        "¹ Khoa Khám bệnh\n\n**Tác giả liên lạc:** TS. Người Viết A — liên hệ qua đơn vị chủ trì")
    assert khoi.startswith("Người Viết A¹(*), Người Viết B², Người Viết C²  \n"), khoi
    assert "**Tác giả liên lạc:** Người Viết A — liên hệ qua" in khoi and "¹ Khoa Khám bệnh" in khoi


def test_mot_cach_goi_tac_gia_lien_he_va_dong_dong_gop_khong_hoc_vi():
    ra = TL.tac_gia_lien_he(
        "**Tác giả liên lạc:** Người Viết A\n\nMất liên lạc 12 người.\n\nTác giả liên lạc giữ số liệu.\n\n"
        "**Đóng góp tác giả (CRediT):**  \nBS. Người Viết A: Khái niệm; ThS. Người Viết B: Phân tích; đọc và duyệt bản "
        "cuối")
    assert "**Tác giả liên hệ:** Người Viết A" in ra and "\nTác giả liên hệ giữ số liệu." in ra
    assert "Mất liên lạc 12 người." in ra, "chỉ đổi tên vai tác giả, không đổi «mất liên lạc»"
    assert "Người Viết A: Khái niệm; Người Viết B: Phân tích; đọc và duyệt bản cuối" in ra


@pytest.mark.parametrize("ten, loi", [
    ("Người Viết A¹ · Người Viết B²", []),
    ("Người Viết A¹,²(*), Người Viết B²", []),
    ("Người Viết A¹ · Người Viết B", ["tác giả chưa mang số của đơn vị công tác: Người Viết B"]),
    ("Người Viết A¹ · Người Viết B³", ["số ³ ở tên tác giả không có dòng đơn vị"]),
])
def test_tu_hai_don_vi_thi_ten_nao_cung_mang_so(ten, loi):
    khoi = f"## TÁC GIẢ\n\n{ten}\n¹Khoa Khám bệnh\n²Bộ môn Nội\n\n---\n"
    assert TL.loi_don_vi_tac_gia(khoi) == loi
    assert TL.loi_don_vi_tac_gia(khoi.replace("²Bộ môn Nội\n", "")) == [], "một đơn vị thì không cần số"


@pytest.mark.parametrize("vao, ra", [
    ("Kiểm soát HbA1c và eGFR", "KIỂM SOÁT HbA1c VÀ eGFR"), ("NT-proBNP ở người suy tim", "NT-proBNP Ở NGƯỜI SUY TIM")])
def test_ten_bai_in_hoa_giu_ky_hieu(vao, ra):
    assert TL.chu_hoa(vao) == ra


def test_tu_khoa_dao_viet_xuoi_vi_ngan_bang_dau_phay():
    assert TL.tu_khoa_xuoi("Diabetes Mellitus, Type 2") == "Type 2 Diabetes Mellitus"
    assert TL._ds_tu_khoa("Hypertension; Diabetes Mellitus, Type 2.") == ["Hypertension", "Diabetes Mellitus, Type 2"]


@pytest.mark.parametrize("thiet_ke, bien_the, loai, so_tu, tom_tat_mot_doan", [
    ("rct", "", "nghien_cuu_goc", 5000, None), ("cross_sectional", "case_report", "ca_lam_sang", 3000, None),
    ("sr_ma", "", "tong_quan", 7500, True)])
def test_gioi_han_theo_loai_bai(thiet_ke, bien_the, loai, so_tu, tom_tat_mot_doan):
    gh = TL.gioi_han(TC_175, TL.loai_bai(thiet_ke, bien_the))
    assert (gh["loai"], gh["so_tu"], gh.get("mot_doan")) == (loai, so_tu, tom_tat_mot_doan)
    assert TL.gioi_han(TC_CHUA_DOC) is None, "tạp chí chưa đọc thể lệ thì không có giới hạn nào để áp"


# ═════════════════════════════════ 3. Bản gửi đi của đề tài ═════════════════════════════════
def test_ban_gui_di_dung_the_le_va_khong_con_loi(out):
    sach = BN.ban_gui_di(out, MA)
    assert sach.startswith(f"# {TEN.upper()}\n\n**{BAN_NOP['ten_bai_en'].upper()}**\n")
    assert re.findall(r"(?m)^## (.+)$", sach)[:7] == [
        "TÁC GIẢ", "TÓM TẮT", "ABSTRACT", "1. ĐẶT VẤN ĐỀ", "2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU", "3. KẾT QUẢ",
        "4. BÀN LUẬN"]
    assert "**Từ khoá:** tăng huyết áp, tuân thủ điều trị, tin nhắn.\n" in sach
    assert "**Keywords:** Hypertension, Medication Adherence, Type 2 Diabetes Mellitus.\n" in sach
    assert "[1],[2],[3]" in sach and "[4],[5]" in sach and "PGS" not in sach and "BS." not in sach
    assert "Lee K et al. (2021). Text messages and adherence. *Lancet*, 397(10278), 784–92." in sach
    assert TL.loi_ban_gui(out, MA) == []
    assert TL.main(["--study", MA]) == 0


def test_phan_nguoi_viet_chua_dien_thi_la_o_cho_neu_dung_khoa(out, capsys):
    _khai(out, G7={"target_journal": TC_175})
    sach = BN.ban_gui_di(out, MA)
    for khoa in ("ten_bai_en", "tu_khoa", "tom_tat_en"):
        assert re.search(rf"\[CẦN — [^\]\n]+gate_params\.G7\.ban_nop\.{khoa}\]", sach), khoa
    assert "tu_khoa_en]" not in sach, "từ khoá tiếng Anh lấy từ thuật ngữ MeSH của bài"
    loi = TL.loi_ban_gui(out, MA)
    assert loi[0] == "chưa điền gate_params.G7.ban_nop: ten_bai_en, tu_khoa, tom_tat_en"
    assert TL.main(["--study", MA]) == 1 and "--mau" in capsys.readouterr().out
    assert TL.main(["--study", MA, "--mau"]) == 0
    mau = json.loads(capsys.readouterr().out)
    assert set(mau) == {"ten_bai", "tom_tat", "tu_khoa", "ten_bai_en", "tom_tat_en", "tu_khoa_en", "viet_tat"}
    assert mau["tom_tat"]["ket_qua"].startswith("Trong 220 người") and mau["tom_tat_en"]["ket_qua"] == ""


def test_tom_tat_nguoi_viet_khai_thi_dung_nguyen_van(out):
    rieng = {"dat_van_de": "Câu riêng của người viết.", "phuong_phap": "Cách làm.", "ket_qua": "Tỷ lệ 61,5%.",
             "ket_luan": "Có lợi."}
    _khai(out, G7={"target_journal": TC_175, "ban_nop": {**BAN_NOP, "tom_tat": rieng, "ten_bai": "Tên bài gọn"}})
    sach = BN.ban_gui_di(out, MA)
    assert sach.startswith("# TÊN BÀI GỌN\n") and "**Đặt vấn đề:** Câu riêng của người viết.\n" in sach
    assert "so sánh tỷ lệ" not in sach.split("## ABSTRACT")[0]


@pytest.mark.parametrize("cu, moi, loi", [
    ("risk ratio 1.31", "risk ratio 1.41", "Số chỉ có ở tóm tắt tiếng Anh: 1.41"),
    ("Of 220 people randomised, 208", "Of 220 people, 208 người", "ABSTRACT còn chữ tiếng Việt")])
def test_hai_ban_tom_tat_phai_cung_so_lieu(out, cu, moi, loi):
    en = {**BAN_NOP["tom_tat_en"], "ket_qua": BAN_NOP["tom_tat_en"]["ket_qua"].replace(cu, moi)}
    _khai(out, G7={"target_journal": TC_175, "ban_nop": {**BAN_NOP, "tom_tat_en": en}})
    assert loi in TL.loi_ban_gui(out, MA)


@pytest.mark.parametrize("tap_chi", ["", TC_CHUA_DOC])
def test_tap_chi_chua_doc_the_le_chi_gon_tom_tat_va_so_so_lieu(out, tap_chi):
    _khai(out, G7={"target_journal": tap_chi})
    sach = BN.ban_gui_di(out, MA)
    assert sach.startswith(f"# {TEN}\n") and "## I. GIỚI THIỆU" in sach and "[1–3]" in sach and "[CẦN" not in sach
    assert "**Can thiệp:** Tin nhắn nhắc uống thuốc" in sach and "PGS.TS." in sach
    assert TL.loi_ban_gui(out, MA) == []
    _sua_bai(out, ("tỷ lệ đạt đích là 61,5% ở nhóm can", "tỷ lệ đạt đích là 71,5% ở nhóm can"))
    assert TL.loi_ban_gui(out, MA) == ["Số ở tóm tắt mà thân bài không có: 71.5"], "số lệch thì tạp chí nào cũng báo"


def test_tom_tat_dai_voi_tap_chi_chua_doc_the_le_rut_ve_muc_chung(out):
    _khai(out)
    dem = lambda: TL._dem_chat(re.search(r"## TÓM TẮT\n(.+?)\*\*Từ khoá", BN.ban_gui_di(out, MA), re.S)[1])  # noqa: E731
    truoc = dem()
    _sua_bai(out, ("Kết cục phụ: Tuân thủ điều trị; Biến cố bất lợi.",
                   "Kết cục phụ: Tuân thủ điều trị; " + "biến cố bất lợi khác " * 30 + "."))
    assert dem() <= TL.TOM_TAT_CHUNG and truoc <= TL.TOM_TAT_CHUNG


def test_ban_thao_con_o_cho_thi_chua_co_ban_gui_de_do(out):
    _sua_bai(out, ("Một phòng khám, nên", "[CẦN — hạn chế] Một phòng khám, nên"))
    _khai(out, G7={"target_journal": TC_175})
    assert TL.loi_ban_gui(out, MA) == [] and TL.main(["--study", MA]) == 2
    assert TL.main(["--study", "KHONG-CO"]) == 2


def test_bai_tu_khai_chua_doc_toan_van_va_bang_khong_ten_thi_bao(out):
    _sua_bai(out, ("**Hạn chế:** Một phòng khám", "**So sánh:** Kết quả tương tự một thử nghiệm trước; nghiên cứu này "
                   "mới đọc tóm tắt, chưa đọc toàn văn của thử nghiệm đó.\n\n**Hạn chế:** Một phòng khám"))
    loi = TL.loi_ban_gui(out, MA)
    assert any(x.startswith("bài tự khai chưa đọc toàn văn nguồn đem đối chiếu (1 chỗ)") for x in loi), loi


def test_tap_chi_khai_khac_nhau_giua_cac_cong(out):
    _khai(out, G7={"target_journal": TC_175, "ban_nop": BAN_NOP}, G8={"target_journal": "y dược  thực hành 175"})
    assert TL.loi_ban_gui(out, MA) == [], "khác chữ hoa, khoảng trắng vẫn là một tạp chí"
    _khai(out, G7={"target_journal": TC_175, "ban_nop": BAN_NOP}, G9={"target_journal": TC_CHUA_DOC})
    loi = TL.loi_ban_gui(out, MA)
    assert len(loi) == 1 and loi[0].startswith("tạp chí đích khai khác nhau (G9 «") and f"«{TC_CHUA_DOC}»:" in loi[0]
    assert TL.tap_chi_dich(out) == TC_CHUA_DOC, "khâu sau đứng trước"


# ═════════════════════════════════ 4. Phần bổ sung ở tệp riêng ═════════════════════════════════
def _them_bang(d: Path) -> None:
    """Thêm sáu bảng, trong đó ba bảng phụ (thô, ca đầy đủ, nguyên nhân)."""
    ten = ["Kết cục chính", "Kết cục chính, số thô", "Kết cục phụ", "Kết cục chính (phân tích độ nhạy)", "Tuân thủ",
           "Biến cố bất lợi"]
    _sua_bai(d, ("Tỷ lệ đạt đích là 61,5% và 47,1%", "\n".join(_bang(i, x) for i, x in enumerate(ten, 2))
                 + "\nTỷ lệ đạt đích là 61,5% và 47,1%"))


def test_bang_phu_qua_gioi_han_sang_tep_bo_sung(out):
    _them_bang(out)
    truoc = BN.ban_sach((out / f"G7_A8_MANUSCRIPT_{MA}.md").read_text(encoding="utf-8"), out, MA, the_le=False)[0]
    assert len(re.findall(r"(?m)^\*Bảng \d+\.", truoc)) == 7
    sach = BN.ban_gui_di(out, MA)
    chinh, phu = TL.tach_tep(sach, out)
    assert re.findall(r"(?m)^\*Bảng (\S+)\. ", chinh) == ["1", "2", "3", "4", "5"]
    assert re.findall(r"(?m)^\*Bảng (\S+)\. (.+)\*", phu) == [
        ("S1", "Kết cục chính, số thô"), ("S2", "Kết cục chính (phân tích độ nhạy)")]
    # câu dẫn ở lại, đúng chỗ bảng vừa rời đi, và chỉ tới số mới
    vi = [chinh.index(x) for x in ("| Hàng 2 |", "Kết cục chính, số thô trình bày ở phần Kết quả bổ sung (Bảng S1).",
                                   "Kết cục phụ trình bày ở Bảng 3.")]
    assert vi == sorted(vi)
    assert "Kết quả phân tích độ nhạy trình bày ở phần Kết quả bổ sung (Bảng S2)." in chinh
    assert phu.startswith("# PHẦN BỔ SUNG\n\n**Bài:** ") and "## KẾT QUẢ BỔ SUNG" in phu
    assert {i for i in range(1, 8) if f"| Hàng {i} |" in chinh} == {1, 2, 4, 6, 7}
    assert {i for i in range(1, 8) if f"| Hàng {i} |" in phu} == {3, 5}, "bảng chuyển đi nguyên vẹn, không mất bảng nào"
    assert TL.loi_ban_gui(out, MA) == []


def _bang_nho(so, ten, hang):
    return f"*Bảng {so}. {ten}*\n\n| Biến | OR |\n|---|---|\n| {hang} | 1,5 |\n"


def test_bang_dan_sau_cau_dan_ca_day_thi_dung_cuoi_phan_bo_sung_kem_nhan_khoi():
    sach = "\n".join([
        "## III. KẾT QUẢ", "", "**Kết cục chính:**  ", "", _bang_nho(1, "Gãy xương: hồi quy Cox đa biến", "h1"),
        "**Phân tích độ nhạy định trước:**  ", "",
        "Kết quả chi tiết của từng phân tích trình bày ở phần Kết quả bổ sung (Bảng S1).", "",
        "**Phân tích theo nguyên nhân:**  ", "", "Nguyên nhân trình bày ở Bảng 2.  ", "",
        _bang_nho(2, "Gãy xương hông theo nguyên nhân: hồi quy Cox", "h2"),
        "## KẾT QUẢ BỔ SUNG", "", _bang_nho("S1", "Loại người bỏ thuốc", "s1"), "---", "", "## PHỤ LỤC — X", ""])
    ra = TL._chuyen_bang(sach, 1)
    chinh, phu = ra.split("## KẾT QUẢ BỔ SUNG")
    assert "| h1 |" in chinh and "| h2 |" not in chinh
    assert "Nguyên nhân trình bày ở phần Kết quả bổ sung (Bảng S2)." in chinh
    vi = [phu.index(x) for x in ("*Bảng S1. Loại người bỏ thuốc*", "**Phân tích theo nguyên nhân:**",
                                 "*Bảng S2. Gãy xương hông theo nguyên nhân: hồi quy Cox*", "| h2 |", "## PHỤ LỤC — X")]
    assert vi == sorted(vi), "bảng dời đứng sau bảng bổ sung đã có, để số bảng theo thứ tự người đọc gặp"
    assert TL._chuyen_bang(sach, 2) == sach


def test_dong_chu_duoi_bang_di_cung_bang():
    chu = ("*Số ở mỗi hàng: số người (phần trăm).*  \n*Giá trị p: biến phân loại dùng kiểm định χ²; không hiệu chỉnh "
           "cho nhiều phép so sánh.*  \n")
    sach = ("## III. KẾT QUẢ\n\n" + _bang_nho(1, "Chính", "h1") + "\n" + _bang_nho(2, "Kết cục chính, số thô", "h2")
            + "\n" + chu + "\nĐoạn sau.\n\n## PHỤ LỤC — X\n")
    chinh, phu = TL._chuyen_bang(sach, 1).split("## KẾT QUẢ BỔ SUNG")
    assert "Giá trị p" not in chinh and "Số ở mỗi hàng" not in chinh and "Đoạn sau." in chinh
    assert phu.index("| h2 |") < phu.index("*Số ở mỗi hàng") < phu.index("*Giá trị p")


def test_tom_tat_giu_nhan_cu_thi_moi_nhan_mot_doan():
    manh = TL.tach_manh(TOM_TAT)
    ra = TL.ghep(manh, "nhan_cu")
    assert "\n\n**Mục tiêu:** " in ra and not re.search(r"[^\n]\n\*\*", ra), "xuống dòng mềm là cùng một đoạn văn"


def test_doan_nhac_toi_bang_hinh_khong_doi_sang_phan_bo_sung():
    """Dời riêng dòng tên bảng hay câu dẫn hình thì bảng, hình còn lại trong bài mất tên (đọc bài bậc thang)."""
    sach = ("## II. PHƯƠNG PHÁP\n\n**Thiết kế thử nghiệm, can thiệp:**  \n*Lịch đánh giá:* theo Bảng 1.\n"
            "*Giấu phân bổ:* phong bì kín.\n*Cách làm mù và độ tương tự:* người đánh giá không biết nhóm.\n\n"
            "*Bảng 1. Lịch đánh giá*  \n\n| Tháng | Đo |\n|---|---|\n| 1 | Có |\n\n## III. KẾT QUẢ\n\nKết quả.\n")
    ra = TL._chuyen_doan(sach, 5)
    chinh = TL.phan_chinh(ra)
    assert "*Giấu phân bổ:* phong bì kín." in chinh, "cách giấu phân bổ luôn ở bài chính"
    assert "người đánh giá không biết nhóm" not in chinh
    assert "*Lịch đánh giá:* theo Bảng 1." in chinh and "*Bảng 1. Lịch đánh giá*" in chinh and "| 1 | Có |" in chinh
    assert "người đánh giá không biết nhóm" in ra


def test_doan_chi_tiet_sang_phan_bo_sung_khi_bai_qua_so_tu(out):
    sach = BN.ban_gui_di(out, MA)
    gh = TL.gioi_han(TC_175)
    dai = TL.dem_tu(TL.phan_chinh(sach))
    ngan = TL.chuyen_bo_sung(sach, {**gh, "so_tu": dai - 5})
    chinh = TL.phan_chinh(ngan)
    assert "Kiểm soát sai lệch:** Trình bày ở phần Phương pháp bổ sung." in chinh
    assert "Máy đo được hiệu chuẩn mỗi tháng" not in chinh and "Máy đo được hiệu chuẩn mỗi tháng" in ngan
    assert TL.chuyen_bo_sung(sach, {**gh, "so_tu": dai}) == sach, "trong giới hạn thì không chuyển"
    assert TL.chuyen_bo_sung(sach, {**gh, "so_tu": dai - 5, "bo_sung_rieng": False}) == sach


def test_chuyen_lam_mat_muc_chuan_bao_cao_thi_giu_nguyen_bai(out, monkeypatch):
    sach, gh = BN.ban_gui_di(out, MA), TL.gioi_han(TC_175)
    it = {**gh, "so_tu": 50}
    assert TL.chuyen_bo_sung(sach, it) != sach
    monkeypatch.setattr(TL, "_thieu_ca_bai", lambda s, *_a: frozenset({"x"} if "bổ sung" in s else ()))
    assert TL.chuyen_bo_sung(sach, it) == sach


# ═════════════════════════════════ 5. Tệp Word ═════════════════════════════════
def _chu(p: Path) -> str:
    return "\n".join(x.text for x in docx.Document(str(p)).paragraphs)


def test_word_hai_tep_va_biet_khi_nguon_doi(out):
    _them_bang(out)
    kq = BN.ghi_word(out, MA, TC_175)
    assert kq["tep_bo_sung"] == BN.tep_word_bo_sung(out, MA) and BN.word_khop(out, MA) is True
    assert "KẾT QUẢ BỔ SUNG" in _chu(kq["tep_bo_sung"]) and "KẾT QUẢ BỔ SUNG" not in _chu(kq["tep"])
    _khai(out, G7={"target_journal": TC_175, "ban_nop": {**BAN_NOP, "ten_bai_en": "Another English title"}})
    assert BN.word_khop(out, MA) is False, "đổi tên bài tiếng Anh ở study_meta thì Word cũ không còn đúng"
    _khai(out, G7={"target_journal": TC_CHUA_DOC})
    kq = BN.ghi_word(out, MA, TC_CHUA_DOC)
    assert kq["tep_bo_sung"] is None and not BN.tep_word_bo_sung(out, MA).exists() and BN.word_khop(out, MA) is True


def test_word_dung_truoc_khi_co_the_le_van_khop(out):
    """Đề tài chưa khai tạp chí, chưa điền phần riêng: dấu của tệp Word như trước, không bắt dựng lại hàng loạt."""
    _khai(out)
    van = (out / f"G7_A8_MANUSCRIPT_{MA}.md").read_text(encoding="utf-8")
    assert TL.nguon_ngoai_ban_thao(out) == "" and BN._dau_nguon(out, van) == BN.dau_ban_md(van)
    _khai(out, G7={"target_journal": TC_175})
    assert BN._dau_nguon(out, van) != BN.dau_ban_md(van)


BAN_ANH = ("# Text message reminders and blood pressure control\n\n## ABSTRACT\n\n**Results:** Control was 61.5% "
           "versus 47.1%, risk ratio 1.31 (95% CI 1.02 to 1.67).\n\n## RESULTS\n\nMean dose 0.85 mg; 1,200 people.\n")


def test_word_tieng_anh_giu_dau_cham_thap_phan(out):
    _khai(out, G7={"target_journal": TC_ANH})
    BN.tep_ban_tieng_anh(out, MA).write_text(BAN_ANH, encoding="utf-8", newline="\n")
    kq = BN.ghi_word(out, MA, TC_ANH)
    chu = _chu(kq["tep_tieng_anh"])
    assert "61.5% versus 47.1%" in chu and "0.85 mg; 1,200 people" in chu and BN.word_khop(out, MA) is True
    BN.tep_ban_tieng_anh(out, MA).write_text(BAN_ANH + "\nAdded.\n", encoding="utf-8", newline="\n")
    assert BN.word_khop(out, MA) is False, "bản tiếng Anh sửa mà Word của nó chưa dựng lại"


def test_o_nhac_tieng_viet_khong_doi_dau_so_cua_bai_tieng_anh(tmp_path):
    p = tmp_path / "en.docx"
    M2D.markdown_to_docx("[CẦN — tên bài tiếng Anh, tối đa 30 từ: người viết điền ở phiếu của đề tài]\n\n" + BAN_ANH, p)
    # số ngoài mục ABSTRACT: mục đó đã có luật giữ nguyên riêng nên không thử được luật này
    assert "61.5% versus 47.1%" in _chu(p) and "0.85 mg; 1,200 people" in _chu(p)


def test_abstract_trong_bai_tieng_viet_giu_dau_cham_phan_con_lai_dau_phay(out, tmp_path):
    p = tmp_path / "thu.docx"
    M2D.markdown_to_docx("# BÀI THỬ TIẾNG VIỆT\n\n## TÓM TẮT\n\nTỷ lệ là 48,6% ở người bệnh ngoại trú.\n\n"
                         "## ABSTRACT\n\n**Results:** The rate was 48.6%.\n\n"
                         "## 1. ĐẶT VẤN ĐỀ\n\nTỷ lệ này là 48,6% ở người bệnh.\n", p)
    chu = _chu(p)
    assert "The rate was 48.6%." in chu and chu.count("48,6%") == 2
    # cùng luật ở đường chữ thuần (Markdown, đề cương, thư)
    md = CTB.chuan_hoa_chu_vn("# BÀI THỬ TIẾNG VIỆT\n\n## TÓM TẮT\n\nTỷ lệ là 48.6% ở người bệnh ngoại trú.\n\n"
                              "## ABSTRACT\n\n**Results:** The rate was 48.6%.\n\n## 1. ĐẶT VẤN ĐỀ\n\nTỷ lệ 48.6%.\n")
    assert "The rate was 48.6%." in md and md.count("48,6%") == 2


# ═════════════════════════════════ 6. Tạp chí nhận bài tiếng Anh ═════════════════════════════════
def test_tap_chi_tieng_anh_doi_ban_tieng_anh_dung_so(out):
    _khai(out, G7={"target_journal": TC_ANH})
    loi = TL.loi_ban_gui(out, MA)
    assert len(loi) == 1 and f"chưa có G7_A8_MANUSCRIPT_EN_{MA}.md" in loi[0] and f"--study {MA} --md" in loi[0]
    BN.tep_ban_tieng_anh(out, MA).write_text(BAN_ANH, encoding="utf-8", newline="\n")
    assert any("con số của bản gốc" in x for x in TL.loi_ban_gui(out, MA)), "bản dịch thiếu số thì vẫn báo"
    anh = unicodedata.normalize("NFD", re.sub(r"(\d),(\d)", r"\1.\2", BN.ban_gui_di(out, MA)))
    anh = re.sub(r"[\u0300-\u036f]", "", anh).replace("đ", "d").replace("Đ", "D")
    BN.tep_ban_tieng_anh(out, MA).write_text(anh, encoding="utf-8", newline="\n")
    assert TL.loi_ban_gui(out, MA) == []


def test_lenh_in_chu_ban_gui_di_de_dich(out, capsys):
    assert BN.main(["--study", MA, "--md"]) == 0
    chu = capsys.readouterr().out
    assert chu.startswith(f"# {TEN.upper()}") and "BẢNG KIỂM" not in chu


# ═════════════════════════════════ 7. Nối vào cổng, dây chuyền, thư ═════════════════════════════════
def test_cong_g7_bao_khi_ban_gui_chua_dung_the_le(out, monkeypatch):
    monkeypatch.setattr(BN, "chu_cua_he_ban_nop", lambda *_a: [])
    van = (out / f"G7_A8_MANUSCRIPT_{MA}.md").read_text(encoding="utf-8")
    BN.ghi_word(out, MA, TC_175)
    assert G7Q._word_lac_hau(out, MA, van) == ""
    _khai(out, G7={"target_journal": TC_175})
    BN.ghi_word(out, MA, TC_175)
    loi = G7Q._word_lac_hau(out, MA, van)
    assert loi.startswith("bản gửi đi chưa đúng yêu cầu của tạp chí đích") and "ten_bai_en" in loi
    assert f"the_le_tap_chi.py --study {MA}" in loi


def test_cong_g9_bao_bai_gui_va_goi_thieu_tep(out):
    _them_bang(out)
    BN.ghi_word(out, MA, TC_175)
    phu = BN.tep_word_bo_sung(out, MA).name
    assert G9Q.ban_gui_chua_dung(MA, out, {}) == [f"final_package.supplements_paths thiếu {phu}"]
    assert G9Q.ban_gui_chua_dung(MA, out, {"supplements_paths": [phu]}) == []
    _sua_bai(out, ("Một phòng khám, nên", "Chỉ một phòng khám, nên"))
    loi = G9Q.ban_gui_chua_dung(MA, out, {"supplements_paths": [phu]})
    assert len(loi) == 1 and loi[0].startswith("tệp Word của bài cũ hơn")


def test_tham_dinh_tap_chi_khac_noi_gui_thi_chua_dat():
    ho_so = {"venue_due_diligence": {
        "target_journal": TC_175, "official_journal_url": "https://vi-du.vn", "scope_fit_confirmed": True,
        "peer_review_process_checked": True, "fees_checked": True, "archiving_checked": True,
        "correction_retraction_policy_checked": True, "indexing_verified_from_primary_source": True,
        "checked_at": "2026-12-20"}}
    assert G9Q._venue_ok(ho_so, "Y Dược thực hành 175")[0] is True and G9Q._venue_ok(ho_so)[0] is True
    dat, ly_do = G9Q._venue_ok(ho_so, TC_ANH)
    assert dat is False and f"bài gửi tới «{TC_ANH}»" in ly_do


def test_cong_g9_khong_do_duoc_thi_khong_phai_dat(out, monkeypatch):
    monkeypatch.setattr(TL, "loi_ban_gui", lambda *_a: (_ for _ in ()).throw(ValueError("hỏng")))
    assert G9Q.ban_gui_chua_dung(MA, out, {}) == ["không đo được bản gửi đi (ValueError)"]


def test_goi_nop_ke_va_go_tep_bo_sung(out):
    p = out / G9Q.READINESS_JSON
    p.write_text(json.dumps({"final_package": {"supplements_paths": ["hinh_goc.zip"]}}), encoding="utf-8", newline="\n")
    _them_bang(out)
    BN.ghi_word(out, MA, TC_175)
    phu = BN.tep_word_bo_sung(out, MA)
    doc = lambda: json.loads(p.read_text(encoding="utf-8"))["final_package"]["supplements_paths"]  # noqa: E731
    G9A.dung_tep_nop_kem(out, MA, TC_175, p)
    assert doc() == ["hinh_goc.zip", phu.name]
    G9A.dung_tep_nop_kem(out, MA, TC_175, p)
    assert doc() == ["hinh_goc.zip", phu.name], "chạy lại không thêm lần hai"
    phu.unlink()
    G9A.dung_tep_nop_kem(out, MA, TC_175, p)
    assert doc() == ["hinh_goc.zip"]


def test_day_chuyen_giao_viec_viet_phan_rieng_cua_ban_gui(tmp_path, monkeypatch, out):
    """Word đã dựng mà bản gửi đi chưa đúng thể lệ: việc kế tiếp là người viết làm phần còn thiếu, chưa sang G8."""
    ctx = TX.Ctx(tmp_path / "day_chuyen")
    ctx.bang = TX._chuoi("G6")
    ctx.ghi(f"G7_A8_MANUSCRIPT_{TX.MA}.md", BAI)
    ctx.ghi(f"G6_DIEN_GIAI_{TX.MA}.md")
    ctx.ghi("G6_SAP_ket_qua.json", {})
    ctx.ghi("G1_checkpoint.json", {"design": {"internal_code": "rct"}})
    monkeypatch.setattr(ctx, "chay", lambda _l: (0, ""), raising=False)
    monkeypatch.setattr(ctx, "sinh_truoc_khoa", lambda _g: False, raising=False)
    for ten in ("cu", "dau_ra_nguyen"):
        monkeypatch.setattr(ctx.so, ten, lambda *_a: False)

    def buoc(ban_nop: dict) -> CXS.Buoc | None:
        ctx.ghi("study_meta.json", {"gate_params": {"G1": {"design": "rct"}, "G7": {
            "target_journal": TC_175, "ban_nop": ban_nop}}})
        BN.ghi_word(ctx.out, TX.MA, TC_175)
        return CXS.buoc_g7(ctx, ctx.bang)

    b = buoc({})
    assert (b.ma, b.loai) == ("G7.the_le", CXS.AGENT) and "ten_bai_en, tu_khoa, tom_tat_en" in b.chi_tiet[0]
    assert "--mau" in b.chi_tiet[-1] and TL.KHOA_BAN_NOP in b.viec
    b = buoc(BAN_NOP)
    assert b is None or b.ma != "G7.the_le"


def test_so_phe_duyet_kem_ngay_va_ten_hoi_dong(out):
    assert QD.phe_duyet_kem(out) == "; Hội đồng Đạo đức bệnh viện chủ trì"
    (out / "G2_checkpoint.json").write_text(json.dumps({"g2_approval_date": "2026-01-10", "g2_irb_number": "HD-01"}),
                                            encoding="utf-8", newline="\n")
    assert QD.phe_duyet_kem(out) == ", ngày 10/01/2026; Hội đồng Đạo đức bệnh viện chủ trì"
    (out / "study_meta.json").write_text(json.dumps({"administrative": {"irb_name": "[CẦN — tên hội đồng]"}}),
                                         encoding="utf-8", newline="\n")
    assert QD.phe_duyet_kem(out) == ", ngày 10/01/2026"
    assert QD.phe_duyet_kem(out / "khong-co") == ""


def test_thu_lay_tom_tat_day_du_va_khong_neu_phien_ban_phieu(out):
    _sua_bai(out, ("phê duyệt (số: HD-01)", "phê duyệt (số: HD-01, ngày 10/01/2026; Hội đồng Đạo đức bệnh viện chủ "
                                            "trì; ICF phiên bản: 2.0)"))
    thu = TGTC.dung_thu(out, MA, TC_175)
    assert "phê duyệt (số: HD-01, ngày 10/01/2026; Hội đồng Đạo đức bệnh viện chủ trì)" in thu and "2.0" not in thu
    for chu in ("1,31 (KTC 95% 1,02", "Mục tiêu của bài là so sánh tỷ lệ đạt huyết áp đích", "theo chuẩn CONSORT;"):
        assert chu in thu, "thư đọc nhãn của Tóm tắt chưa rút gọn"


def test_thu_dem_tren_bai_se_gui_va_khoi_ky_dung_don_vi(out):
    """Bảng đã chuyển sang tệp bổ sung thì thư không tính vào bài; khối ký chỉ nêu đơn vị của tác giả liên lạc."""
    _them_bang(out)
    thu = TGTC.dung_thu(out, MA, TC_175)
    assert "bài có 5 bảng, 0 hình và 5 tài liệu tham khảo; phần bổ sung có 2 bảng." in thu, thu
    than = re.split(r"(?m)^## ", TL.tach_tep(BN.ban_gui_di(out, MA), out)[0])
    so_tu = sum(len(re.findall(r"\S*\w\S*", d)) for x in than if re.match(r"\d\. ", x) for d in x.split("\n")[1:]
                if d.strip() and not re.match(r"\||!\[|---|\*Bảng ", d))
    assert f"Thân bài khoảng {so_tu} từ" in thu, so_tu
    ky = thu.split("Trân trọng,")[1]
    assert "Khoa Khám bệnh, bệnh viện chủ trì" in ky and "Bộ môn Nội" not in ky, "đơn vị của tác giả khác"
    assert "Người Viết A (chủ nhiệm), ThS.BS. Người Viết B, Người Viết C\n" in ky, "khối ký không đánh số đơn vị"


def test_cong_g9_khong_dat_khi_bai_gui_con_cho_phai_sua(tmp_path, monkeypatch):
    from tests.test_g9_quality_gate import _patch_upstream, _prepare_study

    goi = tmp_path / "exports" / "ZZ-GUI"
    _prepare_study(goi, "ZZ-GUI")
    _patch_upstream(monkeypatch)
    monkeypatch.setattr(G9Q, "tep_nop_kem_lech", lambda *_a: [])
    for loi, dat in (([], True), (["Tóm tắt 420 từ, tạp chí nhận tối đa 250 từ"], False)):
        monkeypatch.setattr(G9Q, "ban_gui_chua_dung", lambda *_a, _x=tuple(loi): list(_x))
        bao = G9Q.evaluate_study("ZZ-GUI", goi, repo_root=tmp_path, write=False)
        c = next(r for r in bao["automatic_criteria"] if r["id"] == "G9-AUTO-05")
        assert (c["status"] == "PASS") is dat, c
    assert "bài gửi đi còn 1 chỗ phải sửa: Tóm tắt 420 từ" in c["evidence"] and "the_le_tap_chi.py" in c["evidence"]


def test_bo_sinh_g7_ghim_tap_chi_va_chay_lai_dung_tap_chi_da_ghim(out, monkeypatch, capsys):
    """Tạp chí khai ở dòng lệnh phải nằm ở study_meta: bản gửi đi đọc ở đó. Dừng ngay sau bước ghim."""
    _khai(out)
    monkeypatch.setattr(G7, "BASE", out.parent.parent)

    class Dung(Exception):
        pass

    def chay(*them: str) -> str:
        monkeypatch.setattr(sys, "argv", ["run_g7_auto.py", "--study", MA, *them])
        goc = print

        def in_ra(*a, **k):
            goc(*a, **k)
            if a and "G7 AUTO" in str(a[0]):
                raise Dung

        monkeypatch.setattr(G7, "print", in_ra, raising=False)
        with pytest.raises(Dung):
            G7.main()
        return capsys.readouterr().out

    chay("--target-journal", TC_175)
    assert TL.tap_chi_dich(out) == TC_175
    assert f"Tạp chí đích đã khai ở study_meta.json: {TC_175}" in chay()
    chu = chay("--target-journal", TC_CHUA_DOC)
    assert TL.tap_chi_dich(out) == TC_CHUA_DOC and f"(thay «{TC_175}»)" in chu, "đổi tạp chí phải tới được bản gửi đi"


def test_bo_do_the_le_thay_dung_cho_sai():
    """Bộ đo có thật bắt lỗi: mỗi chỗ sai thể lệ một câu, bài đúng không câu nào."""
    gh = TL.gioi_han(TC_175)
    dung = """# TÊN BÀI

## TÓM TẮT

**Đặt vấn đề:** A.

**Phương pháp:** B.

**Kết quả:** C.

**Kết luận:** D.

**Từ khoá:** a, b.

## ABSTRACT

**Background:** A.

**Methods:** B.

**Results:** C.

**Conclusions:** D.

**Keywords:** a, b.

## 1. ĐẶT VẤN ĐỀ

Chữ [1],[2].

## 3. KẾT QUẢ

Chữ.

## TÀI LIỆU THAM KHẢO

[1] A.
[2] B.
"""
    assert KB.do_the_le(dung, gh)["vi_pham"] == []
    for cu, moi, loi in (("# TÊN BÀI", "# Tên bài", "chưa in hoa"), ("[1],[2]", "[1–2]", "Trích dẫn gộp"),
                         ("a, b.\n\n## ABSTRACT", "a; b.\n\n## ABSTRACT", "dấu chấm phẩy"),
                         ("KẾT QUẢ\n\nChữ.", "KẾT QUẢ\n\nChữ [1].", "Có trích dẫn ở mục KẾT QUẢ"),
                         ("**Phương pháp:** B.\n\n", "", "TÓM TẮT có 3 phần"),
                         ("**Methods:** B.\n\n", "", "ABSTRACT có 3 phần")):
        vp = KB.do_the_le(dung.replace(cu, moi, 1), gh)["vi_pham"]
        assert len(vp) == 1 and loi in vp[0], (loi, vp)


def test_kich_ban_gia_lap_khong_thua_huong_ten_va_tom_tat_tieng_anh_cua_bai_khac():
    """26/12/2026: bảy kịch bản cắt ngang chép nguyên tên bài, tóm tắt tiếng Anh, tạp chí đích của bài tăng huyết áp.
    Chỉ bản chân thực của chính bài ấy được giữ, vì cùng câu hỏi và cùng kết cục."""
    import gia_lap_dinh_ky as GDK  # noqa: PLC0415
    import gia_lap_tron_vong as GLTV  # noqa: PLC0415

    moi = {**GDK.KICH_BAN, **GLTV._kich_ban_kho()}
    for khoa in ("ban_nop", "target_journal"):
        co = {ma for ma, b in moi.items()
              if ((b.get("ho_so_tron_vong") or {}).get("tac_gia_G7") or {}).get(khoa)}
        assert co == {"cat_ngang_mo_ta", "cross_sectional_chan_thuc"}, (khoa, co)
    # phần còn lại của tác giả vẫn thừa hưởng
    assert moi["cat_ngang_pls_sem"]["ho_so_tron_vong"]["tac_gia_G7"]["data_sharing_statement"]
