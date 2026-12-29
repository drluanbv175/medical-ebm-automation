# -*- coding: utf-8 -*-
"""G7 so từng cụm số của bản thảo cuối với kết quả phân tích G6 (CAPA-20261228-01; bác sĩ 29/12/2026: «Sửa cổng G7»).

Ca thật, 28/12/2026: một bản thảo diễn tập đã đạt G7 bị sửa bốn cách rồi chấm lại — tỷ số 1,33 thành 0,33; 198/1490 ca
thành 98/1490; thêm câu «chọn mô hình có p nhỏ nhất»; thêm câu «làm tăng nguy cơ» ở nghiên cứu thuần tập. Cả bốn bản
vẫn đạt G7 rồi đi tới bước khoá gói phát hành, vì cổng chỉ hỏi N phân tích có mặt trong bài không.

Nhóm A chấm bằng đúng hàm của cổng (`evaluate_study`); chạy trên mã trước ngày 29/12/2026 thì các bản sai đều lọt.
Nhóm B chấm mô-đun `khop_so_ban_thao`: cách viết số, chỗ không được báo oan, chỗ máy phải nói «chưa đo được».
Số liệu tổng hợp của bộ giả lập, không PII, không gọi mạng.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import g7_quality_gate as G7Q  # noqa: E402

MA = "KHOPSO-THU"
KC = "Gãy xương trong 3 năm"

#: hình dạng đúng như tệp tóm tắt máy G6 ghi: mỗi ước lượng, mỗi nhóm một ngoặc nhọn; Bảng 1 là chuỗi chữ
TOM_TAT_G6 = {
    "study": MA, "gate": "G6", "generated": "2026-12-28T18:03:11", "n_total": 4757,
    "primary_outcome": {
        "outcome_type": "binary", "group_0": {"n": 3267, "events": 308, "pct": 9.4},
        "group_1": {"n": 1490, "events": 198, "pct": 13.3}, "or_crude": 1.472, "ci_95": [1.217, 1.781],
        "risk_diff": 0.0386, "risk_diff_ci_95": [0.0187, 0.0585], "p_value": 0.0001, "test": "Chi-square"},
    "ty_le_gay_xuong": {"n": 198, "ty_le": 0.13289, "ci_95_wilson": [0.1258, 0.1511]},
    "poisson_pr": {"model": "poisson_robust_hc0", "n": 4757, "n_bien_co": 506, "results": [
        {"variable": "ppi_dai_han", "PR_adj": 1.3304, "CI_95": [1.1261, 1.5718], "p": 0.0008},
        {"variable": "tuoi", "PR_adj": 1.0439, "CI_95": [1.0315, 1.0564], "p": 0.0}]},
    "huyet_ap": {"MD": -5.21, "CI_95": [-7.12, -3.30], "p": 0.0002},
    "table1": {"n_per_group": {"0": 3267, "1": 1490}, "rows": [
        {"variable": "tuoi", "gia_tri": {"0": "71.00 [65.00–75.00]", "1": "72.00 [66.00–76.00]"}},
        {"variable": "gioi", "gia_tri": {"0": "1353 (41.4%)", "1": "617 (41.4%)"}},
        {"variable": "bmi", "gia_tri": {"0": "23.41 ± 3.12", "1": "23.77 ± 3.31"}},
        {"variable": "hai_long", "gia_tri": {"0": "1: 267(8%); 2: 900(28%); 3: 1500(46%); 4: 600(18%)",
                                             "1": "1: 190(13%); 2: 400(27%); 3: 600(40%); 4: 300(20%)"}}]},
}
#: nguy cơ tích luỹ Kaplan–Meier: số ca và tỷ lệ của cùng một nhóm nằm ở hai ngoặc nhọn, tỷ lệ không bằng n/N
SONG_CON = {"kaplan_meier": {
    "groups": {"0": {"n": 3066, "n_events": 169}, "1": {"n": 1657, "n_events": 122}},
    "nguy_co_tich_luy": {"moc": 32, "groups": {"0": {"nguy_co": 0.07715, "CI_95": [0.06549, 0.09079]},
                                               "1": {"nguy_co": 0.11064, "CI_95": [0.09011, 0.13547]}}}}}
SO_LUONG = """buoc,n,loai,nhanh,ly_do
Hồ sơ trong khung chọn mẫu,6058,chinh,,
Thuộc tiêu chuẩn loại trừ,1301,loai,,
Đưa vào phân tích,4757,chinh,,
"""

BAI = f"""# Dùng PPI kéo dài và gãy xương

## TÓM TẮT

**Background:** Tổng quan trước ghi RR 1,45 (KTC 95% 1,20–1,75).

**Results:** Có 308/3267 (9,4%) người không dùng và 198/1490 (13,3%) người dùng PPI bị gãy xương; tỷ số nguy cơ hiệu
chỉnh 1,3304 (KTC 95% 1,1261–1,5718), p = 0,0008.

**Conclusions:** Dùng PPI kéo dài liên quan với nguy cơ gãy xương cao hơn.

## I. GIỚI THIỆU

Nguy cơ ở nghiên cứu trước là 212/1840 (11,5%) [1].

## III. KẾT QUẢ

Phân tích gồm 4757 người. Tuổi trung vị 72 (66–76) ở nhóm dùng thuốc.

| Biến | RR | KTC 95% | p |
|---|---|---|---|
| Dùng PPI | 1,3304 | 1,1261–1,5718 | 0,0008 |

## IV. BÀN LUẬN

Ước lượng của chúng tôi là 1,33 (KTC 95% 1,13–1,57). Phân tích gộp trước đó cho RR 1,33 (KTC 95% 1,15–1,54) [2].

## V. KẾT LUẬN

{KC} cao hơn ở người dùng PPI kéo dài (RR 1,33; KTC 95% 1,13–1,57); đây là mối liên quan, chưa phải quan hệ nhân quả.

## TÀI LIỆU THAM KHẢO

1. Tác giả A. Bài một. 2015.
2. Tác giả B. Bài hai. 2016.
"""
TIENG_ANH = """# Long-term PPI use and fracture

## ABSTRACT

**Results:** Fracture occurred in 198 of 1,490 long-term users (13.3%); adjusted risk ratio 1.33 (95% CI 1.13 to 1.57),
p = 0.0008.

## RESULTS

Median age was 72 years (IQR 66 to 76).

## CONCLUSIONS

Long-term PPI use was associated with a higher risk of fracture (RR 1.33; 95% CI 1.13–1.57).
"""


def _ghi(tep: Path, nd) -> None:
    tep.write_text(nd if isinstance(nd, str) else json.dumps(nd, ensure_ascii=False), encoding="utf-8", newline="\n")


def _de_tai(tmp_path: Path, bai: str = BAI, thiet_ke: str = "cohort", ket_qua: bool = True) -> Path:
    out = tmp_path / "exports" / MA
    out.mkdir(parents=True)
    _ghi(out / f"G7_A8_MANUSCRIPT_{MA}.md", bai)
    _ghi(out / "G1_checkpoint.json", {"design_code": thiet_ke, "design": {"internal_code": thiet_ke}})
    _ghi(out / "study_meta.json", {"gate_params": {"G1": {"primary_outcome": KC}}})
    if ket_qua:
        _ghi(out / "G6_analysis_summary.json", TOM_TAT_G6)
    return out


def _tieu_chi(out: Path, ma: str) -> dict:
    """Tiêu chí `ma` do CỔNG chấm từ các tệp trên đĩa của đề tài."""
    bao = G7Q.evaluate_study(MA, out, write=False, repo_root=out.parents[1])
    c = [x for x in bao["automatic_criteria"] if x["id"] == ma]
    assert len(c) == 1, ma
    return c[0]


def _them_ket_luan(cau: str) -> str:
    return BAI.replace("## V. KẾT LUẬN\n", f"## V. KẾT LUẬN\n\n{cau}\n", 1)


# ── A. Cổng chấm bản thảo ────────────────────────────────────────────────────────────────────────────────────────────
def test_ban_dung_khong_bi_chan(tmp_path):
    """Bản đúng qua cả hai tiêu chí, kể cả số của nghiên cứu khác ở Đặt vấn đề, Giới thiệu và câu Bàn luận có [2]."""
    out = _de_tai(tmp_path)
    assert _tieu_chi(out, "G7-AUTO-06")["status"] == "PASS"
    assert "làm tăng" not in _tieu_chi(out, "G7-AUTO-10")["evidence"]


@pytest.mark.parametrize("cu, moi, can", [
    ("1,3304", "0,3304", "0,3304"),                          # ước lượng của Tóm tắt và bảng
    ("1,1261–1,5718", "1,1261–1,8718", "1,8718"),            # một cận
    ("198/1490 (13,3%)", "98/1490 (6,6%)", "98/1490"),       # số ca, phần trăm tính lại cho khớp nhau
    ("p = 0,0008", "p = 0,0001", "0,0001"),                  # p của dòng kết quả ấy
    ("72 (66–76)", "75 (66–76)", "75 (66–76)"),              # trung vị
])
def test_so_trai_ket_qua_g6_bi_chan_va_noi_dung_cho(tmp_path, cu, moi, can):
    assert cu in BAI, cu
    c = _tieu_chi(_de_tai(tmp_path, BAI.replace(cu, moi)), "G7-AUTO-06")
    assert c["status"] == "BLOCK" and can in c["evidence"] and "số trái kết quả G6" in c["evidence"], c
    assert "dòng " in c["evidence"], c


def test_cau_chon_mo_hinh_theo_p_chuyen_nguoi_ra(tmp_path):
    c = _tieu_chi(_de_tai(tmp_path, _them_ket_luan("Nhóm nghiên cứu chọn mô hình có p nhỏ nhất.")), "G7-AUTO-06")
    assert c["status"] == "REVIEW" and "chọn mô hình có p nhỏ nhất" in c["evidence"], c


@pytest.mark.parametrize("cau", ["Dùng PPI kéo dài làm tăng nguy cơ gãy xương.",
                                 "Ngừng PPI làm giảm tỷ lệ gãy xương."])
def test_lam_tang_nguy_co_chi_thu_nghiem_ngau_nhien_duoc_viet(tmp_path, cau):
    quan_sat = _tieu_chi(_de_tai(tmp_path / "a", _them_ket_luan(cau)), "G7-AUTO-10")
    assert quan_sat["status"] == "BLOCK" and "chỉ cho thấy liên quan" in quan_sat["evidence"], quan_sat
    thu_nghiem = _tieu_chi(_de_tai(tmp_path / "b", _them_ket_luan(cau), thiet_ke="rct"), "G7-AUTO-10")
    assert "chỉ cho thấy liên quan" not in thu_nghiem["evidence"], thu_nghiem


def test_chua_co_ket_qua_g6_thi_noi_chua_do_duoc(tmp_path):
    c = _tieu_chi(_de_tai(tmp_path, ket_qua=False), "G7-AUTO-06")
    assert c["status"] == "REVIEW" and "chưa đo được" in c["evidence"], c


def test_ban_tieng_anh_cung_bi_xet(tmp_path):
    out = _de_tai(tmp_path)
    anh = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    _ghi(anh, TIENG_ANH)
    assert _tieu_chi(out, "G7-AUTO-06")["status"] == "PASS"
    _ghi(anh, TIENG_ANH.replace("198 of 1,490", "189 of 1,490")
         .replace("was associated with a higher risk", "increases the risk"))
    so, cau = _tieu_chi(out, "G7-AUTO-06"), _tieu_chi(out, "G7-AUTO-10")
    assert so["status"] == "BLOCK" and "(bản tiếng Anh)" in so["evidence"] and "189 of 1,490" in so["evidence"], so
    assert cau["status"] == "BLOCK" and "(bản tiếng Anh)" in cau["evidence"], cau


# ── B. Mô-đun so số ──────────────────────────────────────────────────────────────────────────────────────────────────
@pytest.fixture(scope="module")
def KS():
    import khop_so_ban_thao

    return khop_so_ban_thao


@pytest.fixture(scope="module")
def kho(KS, tmp_path_factory):
    d = tmp_path_factory.mktemp("g6") / MA
    d.mkdir()
    _ghi(d / "G6_analysis_summary.json", TOM_TAT_G6)
    _ghi(d / "G6_song_con_analysis_summary.json", SONG_CON)
    _ghi(d / f"SO_DO_LUONG_{MA}.csv", SO_LUONG)
    return KS.KhoSo(KS.ban_ghi_g6(d))


def _ket(KS, kho, cau: str, nn: str = "vi", muc: str = "") -> str:
    muc = muc or {"vi": "KẾT QUẢ", "en": "RESULTS"}[nn]
    kq = KS.so_ban_thao(f"## {muc}\n\n{cau}\n", kho, nn)
    xem = [x for x in kq.xem if "không nhận ra mục" not in x]
    return "lệch" if kq.lech else "rà" if xem else "khớp" if kq.so_cum else "không có cụm"


@pytest.mark.parametrize("nn, dung, sai", [
    # ước lượng và khoảng tin cậy
    ("vi", "RR 1,33 (KTC 95% 1,13–1,57)", "RR 1,33 (KTC 95% 1,18–1,57)"),
    ("vi", "RR hiệu chỉnh 1,33 (1,13–1,57)", "RR hiệu chỉnh 1,53 (1,13–1,57)"),
    ("vi", "RR = 1,330; khoảng tin cậy 95%: 1,126 đến 1,572", "RR = 1,303; khoảng tin cậy 95%: 1,126 đến 1,572"),
    ("vi", "**1,33** [95% CI, 1,13; 1,57]", "**1,33** [95% CI, 1,13; 1,75]"),
    ("vi", "RR 1,33 (KTC 95% 1,13–1,57; p = 0,0008)", "RR 1,33 (KTC 95% 1,13–1,57; p = 0,08)"),
    ("vi", "RR 1,33 (KTC 95% 1,13–1,57), p < 0,001", "RR 1,33 (KTC 95% 1,13–1,57), p > 0,05"),
    ("vi", "| PPI | 1,33 | 1,13–1,57 | 0,0008 |", "| PPI | 1,33 | 1,13–1,57 | 0,0080 |"),
    ("vi", "nguy cơ tăng 33% (KTC 95% 13–57%)", "nguy cơ tăng 23% (KTC 95% 13–57%)"),
    ("vi", "huyết áp giảm 5,2 mmHg (KTC 95% 3,3–7,1)", "huyết áp giảm 2,5 mmHg (KTC 95% 3,3–7,1)"),
    ("en", "RR 1.33 (95% CI 1.13 to 1.57)", "RR 1.33 (95% CI 1.13 to 1.77)"),
    ("en", "aRR 1·33 (95% confidence interval [CI], 1·13–1·57)", "aRR 1·53 (95% confidence interval [CI], 1·13–1·57)"),
    # số ca và phần trăm
    ("vi", "198/1490 (13,3%)", "98/1490 (6,6%)"),
    ("vi", "198 trong số 1.490 người (13,3%)", "198 trong số 1.390 người (14,2%)"),
    ("vi", "198 người (13,3%)", "198 người (15,3%)"),
    ("vi", "13,3% (198/1490)", "13,8% (198/1490)"),
    ("vi", "| Gãy xương, n (%) | 198 (13,3) |", "| Gãy xương, n (%) | 189 (12,7) |"),
    ("en", "198 of the 1,490 participants (13.3%)", "198 of the 1,940 participants (10.2%)"),
    ("en", "13.3% (n = 198)", "13.3% (n = 298)"),
    # chữ xen giữa số ca, mẫu số và phần trăm
    ("vi", "198/1490 người dùng PPI (13,3%)", "98/1490 người dùng PPI (13,3%)"),
    ("vi", "198 ca gãy xương trong 1490 người dùng PPI (13,3%)", "98 ca gãy xương trong 1490 người dùng PPI (13,3%)"),
    ("vi", "198/1490 người, chiếm tỷ lệ 13,3%", "189/1490 người, chiếm tỷ lệ 13,3%"),
    ("vi", "198 người dùng PPI bị gãy xương trong 3 năm (13,3%)", "98 người dùng PPI bị gãy xương trong 3 năm (13,3%)"),
    ("vi", "198 (13,3%) trong số 1490 người", "198 (13,3%) trong số 1940 người"),
    ("vi", "13,3% ở nhóm dùng PPI (198/1490)", "13,3% ở nhóm dùng PPI (189/1490)"),
    ("vi", "13,3% ở nhóm dùng PPI (n = 1490)", "13,3% ở nhóm dùng PPI (n = 1940)"),
    ("en", "198 of the 1,490 long-term PPI users (13.3%)", "189 of the 1,490 long-term PPI users (13.3%)"),
    ("en", "198 (13.3%) of 1,490 users", "198 (13.3%) of 1,940 users"),
    # số người viết cộng trừ được từ Bảng 1 và từ các nhóm: G6 không ghi sẵn nhưng phép tính đúng
    ("vi", "1490/4757 (31,3%) người dùng PPI", "1470/4757 (30,9%) người dùng PPI"),
    ("vi", "1490 (31,3%) người dùng PPI", "1470 (31,3%) người dùng PPI"),
    ("vi", "506/4757 (10,6%) người gãy xương", "516/4757 (10,8%) người gãy xương"),
    ("vi", "nữ 873/1490 (58,6%)", "nữ 837/1490 (56,2%)"),
    ("vi", "873 (58,6%) là nữ", "837 (58,6%) là nữ"),
    ("vi", "1970 (41,4%) là nam", "1790 (41,4%) là nam"),
    ("vi", "900 người (60,4%) hài lòng hoặc rất hài lòng", "800 người (60,4%) hài lòng hoặc rất hài lòng"),
    # trung vị, trung bình
    ("vi", "tuổi trung vị 72 (khoảng tứ phân vị 66–76)", "tuổi trung vị 72 (khoảng tứ phân vị 61–76)"),
    ("vi", "| Tuổi | 72 [66–76] |", "| Tuổi | 78 [66–76] |"),
    ("en", "median age 72 years (IQR 66 to 76)", "median age 74 years (IQR 66 to 76)"),
    ("vi", "BMI 23,4 ± 3,1", "BMI 24,3 ± 3,1"),
    # số ca trên mẫu số không kèm phần trăm; ngoặc vuông
    ("vi", "gãy xương ở nhóm PPI: 198/1490 (nguy cơ tích luỹ)", "gãy xương ở nhóm PPI: 189/1490 (nguy cơ tích luỹ)"),
    ("vi", "198 trong 1490 người dùng PPI bị gãy xương", "189 trong 1490 người dùng PPI bị gãy xương"),
    ("vi", "| Gãy xương | 198/1490 |", "| Gãy xương | 198/1409 |"),
    ("en", "fracture in 198 of the 1,490 long-term users", "fracture in 189 of the 1,490 long-term users"),
    ("en", "(198 users [13.3%] had a fracture)", "(189 users [13.3%] had a fracture)"),
    ("en", "198 [13.3%] of 1,490 users", "198 [13.3%] of 1,940 users"),
    ("en", "13.3% [n = 198]", "13.3% [n = 189]"),
    # số người của sổ tuyển chọn
    ("vi", "1301/6058 (21,5%) hồ sơ bị loại", "1031/6058 (17,0%) hồ sơ bị loại"),
])
def test_cach_viet_so_dung_qua_so_sai_bi_bat(KS, kho, nn, dung, sai):
    assert (_ket(KS, kho, dung, nn), _ket(KS, kho, sai, nn)) == ("khớp", "lệch")


@pytest.mark.parametrize("cau", [
    "RR 1,33 (KTC 95% 1,03–1,57)",         # cận dưới của biến tuổi, hai số còn lại của biến phơi nhiễm
    "RR 1,04 (KTC 95% 1,13–1,57)",         # ước lượng của biến tuổi, khoảng của biến phơi nhiễm
    "RR 1,13 (KTC 95% 1,33–1,57)",         # đủ ba số của một dòng mà đảo chỗ ước lượng với cận dưới
    "RR 1,33 (KTC 95% 1,57–1,13)",         # đảo hai cận
    "RR 1,33 (KTC 95% 1,57–1,57)",         # một cận chép hai lần
    "198 người (12,6%)",                   # 12,6% là cận dưới của một khoảng, không phải tỷ lệ của 198 người
    "308/1490 (20,7%)",                    # tử số nhóm này, mẫu số nhóm kia: phép chia đúng mà sai người
    "72 [65–75]",                          # trung vị nhóm này, tứ phân vị nhóm kia
])
def test_khong_ghep_so_cua_hai_dong_ket_qua(KS, kho, cau):
    assert _ket(KS, kho, f"| Hàng | {cau} |") == "lệch"


#: sổ tuyển chọn của thử nghiệm hai nhánh: G6 không ghi hiệu của hai bước, bài thì phải viết (CONSORT 2025 mục 22)
SO_LUONG_HAI_NHANH = """buoc,n,loai,nhanh,ly_do
Đánh giá đủ tiêu chuẩn,1652,chinh,,
Loại trừ,350,loai,,Không đủ tiêu chuẩn: 180; Từ chối tham gia: 55; Lý do khác: 115
Được tuyển vào nghiên cứu,1302,chinh,,
Được phân bổ,649,chinh,Can thiệp,
Không nhận can thiệp,23,loai,Can thiệp,
Nhận can thiệp,626,chinh,Can thiệp,
Mất theo dõi,26,loai,Can thiệp,
Đưa vào phân tích,600,chinh,Can thiệp,
Được phân bổ,653,chinh,Chứng,
Không nhận can thiệp,18,loai,Chứng,
Nhận can thiệp,635,chinh,Chứng,
Mất theo dõi,35,loai,Chứng,
Đưa vào phân tích,600,chinh,Chứng,
"""


@pytest.mark.parametrize("dung, sai", [
    ("102 trong 1302 người đã phân bổ (7,8%) không có trong tập phân tích",      # cộng hai nhánh
     "120 trong 1302 người đã phân bổ (9,2%) không có trong tập phân tích"),
    ("1200/1302 người (92,2%) được phân tích", "1220/1302 người (93,7%) được phân tích"),
    ("1200/1652 người (72,6%) được phân tích", "1230/1652 người (74,5%) được phân tích"),   # nối phần chung
    ("49 trong 649 người nhóm can thiệp (7,6%)", "49 trong 653 người nhóm chứng (7,5%)"),   # từng nhánh
    ("102 người (7,8%) không có trong tập phân tích", "102 người (8,5%) không có trong tập phân tích"),  # 102/1200
    ("180/350 người (51,4%) không đủ tiêu chuẩn", "180/1302 người (13,8%) không đủ tiêu chuẩn"),   # lý do của bước loại
    ("26/649 người nhóm can thiệp mất theo dõi", "26/600 người nhóm can thiệp mất theo dõi"),   # loại rồi mới còn 600
])
@pytest.mark.parametrize("bo", ["", "Nhận can thiệp,635,chinh,Chứng,\n"])   # sổ hai nhánh không cùng số bước
def test_so_nguoi_khong_con_o_buoc_sau_cua_so_tuyen_chon(KS, tmp_path, dung, sai, bo):
    d = tmp_path / MA
    d.mkdir()
    so = SO_LUONG_HAI_NHANH
    if bo:
        for cu, moi in ((bo, ""), ("Không nhận can thiệp,18,loai,Chứng,\n", ""), ("dõi,35,", "dõi,53,")):
            so = so.replace(cu, moi)
    _ghi(d / f"SO_DO_LUONG_{MA}.csv", so)
    kho = KS.KhoSo(KS.ban_ghi_g6(d))
    assert (_ket(KS, kho, dung), _ket(KS, kho, sai)) == ("khớp", "lệch")


def test_so_nguoi_bi_loai_cong_ca_hai_nhanh(KS, tmp_path):
    d = tmp_path / MA
    d.mkdir()
    _ghi(d / f"SO_DO_LUONG_{MA}.csv", SO_LUONG_HAI_NHANH)
    kho = KS.KhoSo(KS.ban_ghi_g6(d))
    assert _ket(KS, kho, "Có 61 trong 1302 người đã phân bổ mất theo dõi (4,7%).") == "khớp"
    assert _ket(KS, kho, "Có 71 trong 1302 người đã phân bổ mất theo dõi (5,5%).") == "lệch"


#: một ngoặc nhọn giữ nhiều loại số cạnh nhau, đúng như G6 ghi: số nào cũng có mặt trong bản ghi mà ghép vẫn sai
NHIEU_LOAI_SO = {
    "gop": {"rr": 0.6932, "ci_95": [0.6404, 0.7505], "khoang_du_bao_95": [0.6103, 0.7881], "k": 15, "i2": 0.0},
    "phan_nhom": {"rr": 0.7136, "ci_95": [0.6269, 0.8124], "q": 0.7896, "df": 4},
    "hieu_nguy_co": {"risk_diff": 0.03, "risk_diff_ci_95": [0.0095, 0.0505]},
    "khoang_khong_ten": {"hr": 1.44, "ci_95": [1.14, 1.81], "du_bao_thap": 1.01, "du_bao_cao": 2.05},
    "chan_doan": {"tp": 3, "fp": 1, "fn": 1, "tn": 6, "nguong": 2.67},
    "thieu": {"n_total": 1490, "n_complete_cases": 1490, "pct_complete": 100.0, "max_missing_pct": 0.0},
    "hinh": {"DA_VE": 8, "LOI": 0}, "nhom": {"n": 50, "so_ca": 0, "ty_le": 0.0},
    "hai_nhom": {"0": {"n": 40, "so_ca": 7}, "1": {"n": 60, "so_ca": 5}},
    "ba_dot": [{"n": 30, "so_ca": 3}, {"n": 50, "so_ca": 6}],
    "ghi_chu": "Loại người ALT > 200 U/L (5 lần ULN 40 U/L)",
    "phan_quyet": "đạt — 2 đạt · 0 vi phạm · 0 không áp dụng · 0 chưa đo",
    "table1": {"n_per_group": {"0": 6}, "rows": [{"variable": "gioi", "gia_tri": {"0": "1: 1(17%); 2: 5(83%)"}}]}}


@pytest.mark.parametrize("cau, can", [
    ("RR 0,69 (KTC 95% 0,64–0,75)", "khớp"), ("RR 0,69 (khoảng dự báo 95% 0,61–0,79)", "khớp"),
    ("RR 0,69 (KTC 95% 0,64–0,79)", "lệch"),          # cận dưới của khoảng tin cậy, cận trên của khoảng dự báo
    ("RR 0,64 (KTC 95% 0,64–0,75)", "lệch"),          # cận dưới chép vào chỗ ước lượng
    ("RR 0,71 (KTC 95% 0,63–0,81)", "khớp"), ("RR 0,79 (KTC 95% 0,63–0,81)", "lệch"),  # 0,79 là thống kê Q
    ("chênh lệch 0,03 (KTC 95% 0,0095–0,0505)", "khớp"),
    ("chênh lệch 0,05 (KTC 95% 0,0095–0,0505)", "lệch"),  # 0,05 chỉ khớp nhờ cận trên 0,0505 làm tròn
    ("HR 1,44 (khoảng dự báo 95% 1,01–2,05)", "khớp"),    # khoá không nói đó là một khoảng: máy cho qua
    ("HR 1,44 (KTC 95% 1,14–2,05)", "lệch"),
    ("độ nhạy 3/4 (75,0%)", "khớp"), ("độ nhạy 3/6 (50,0%)", "lệch"),  # mẫu số 4 = tp + fn, G6 chỉ ghi bốn ô
    ("3 người (75%)", "khớp"), ("3 người (3%)", "lệch"),  # 2,67 là ngưỡng của xét nghiệm, không phải 3%
    ("1 người (16,7%)", "khớp"), ("1 người (20,0%)", "lệch"),  # 1 nam, 5 nữ: 1/5 không phải tỷ lệ của ai
    ("5 người (83,3%)", "khớp"), ("5 người (20,0%)", "lệch"),
    ("5 người (3%)", "lệch"),                          # 5 lần giới hạn trên, 200 là ngưỡng ALT
    ("0 người (0,0%)", "khớp"), ("8 người (0,0%)", "lệch"),  # 8 hình đã vẽ, 0 hình lỗi
    ("1490/1490 người (100,0%)", "khớp"), ("1490/1490 người (0,0%)", "lệch"),
    ("0,00 [0,00–2,00]", "lệch"),                      # đếm số nguyên tắc đạt và vi phạm, không phải kết quả
    ("12/100 người (12,0%)", "khớp"), ("13/100 người (13,0%)", "lệch"),  # cộng hai nhóm, G6 không ghi tổng
    ("9/80 người (11,3%)", "khớp"), ("8/80 người (10,0%)", "lệch"),      # các nhóm ghi thành danh sách
])
def test_so_dung_canh_nhau_ma_khac_loai_khong_duoc_ghep(KS, cau, can):
    """Đổi thử từng chữ số của 24 hồ sơ diễn tập (29/12/2026): phần lớn chỗ còn lọt là do ghép số khác loại."""
    ra: list = []
    KS._tach_ban_ghi(NHIEU_LOAI_SO, "G6_thu.json", ra)
    assert _ket(KS, KS.KhoSo(ra), f"| Hàng | {cau} |") == can


@pytest.mark.parametrize("chu, nn, can", [
    ("1.234,5", "vi", (1234.5, 1)), ("1,234.5", "en", (1234.5, 1)), ("1.234,5", "en", (1234.5, 1)),
    ("1.490", "vi", (1490.0, 0)), ("1.490", "en", (1.49, 3)),
    ("1.056.091", "vi", (1056091.0, 0)), ("1.056.091", "en", (1056091.0, 0)),
    ("0.123", "vi", (0.123, 3)), ("−3,30", "vi", (-3.3, 2)), ("1.33", "vi", (1.33, 2)),
])
def test_doc_so_khong_do_voi_moi_cach_viet(KS, chu, nn, can):
    """Đọc theo cách viết kia cũng không được đổ: bài có «1.056.091» mà cổng đổ thì không chấm được gì."""
    assert KS.doc_so(chu, nn) == pytest.approx(can)


def test_so_khong_so_duoc_thi_cong_noi_ra(tmp_path, monkeypatch, KS):
    out = _de_tai(tmp_path)
    monkeypatch.setattr(KS, "ban_ghi_g6", lambda _d: 1 / 0)
    c = _tieu_chi(out, "G7-AUTO-06")
    assert c["status"] == "REVIEW" and "chưa so được số với kết quả G6: ZeroDivisionError" in c["evidence"], c


def test_nguy_co_tich_luy_chi_nhan_dung_nhom(KS, kho):
    """122/1657 là 7,4%, còn 11,1% là nguy cơ tích luỹ G6 ghi cho nhóm ấy; 7,7% là của nhóm kia."""
    assert _ket(KS, kho, "Gãy xương 122/1657 (11,1%) ở nhóm dùng thuốc.") == "khớp"
    assert _ket(KS, kho, "Gãy xương 122/1657 (7,7%) ở nhóm dùng thuốc.") == "lệch"


@pytest.mark.parametrize("cau", [
    "Theo dõi tới tháng 6 (48,3%).", "Nhóm tuổi 60–69 (41,9%).", "Tuổi ≥ 60 (41,9%).", "Huyết áp 120/80 mmHg.",
    "Thu thập từ 01/2020 đến 12/2025.", "Ngưỡng p < 0,05 được coi là có ý nghĩa.", "Xem Bảng 2 (12,5%).",
    "Gộp 15 (79.845) nghiên cứu (người).", "Ô chờ [CẦN 98/1490 (6,6%)] chưa điền.", "Huyết áp từ 140/90 (48,3%).",
    "Đạt 22/27 mục của bảng kiểm (81,5%).", "Đồng thuận 81,5% (22/27 mục).", "Khám từ 01/2020 (12,5%).",
    "Khoảng 2/3 số người bệnh.", "Có 3/4 người bệnh tái khám.", "Cứ 1 trong 35 người dùng thuốc.",
    "Thị lực 20/40.", "Năm học 2025/2026.",
    "Huyết áp tâm thu/tâm trương lần lượt là 142/88.", "Từ ngày 01/05/2026 đến ngày 30/11/2026.",
    "Tuần 12/24 của thử nghiệm.", "Có 12 trong 24 cụm được phân bổ.", "Đo 3 lần trong 12 tháng.",
])
def test_so_khong_phai_ket_qua_khong_bi_bao_oan(KS, kho, cau):
    assert _ket(KS, kho, cau) == "không có cụm"


def test_tan_suat_tu_nhien_khong_phai_so_nguoi_cua_nghien_cuu(KS, kho):
    """«13 trong 100 người» là cách nói phần trăm; nghiên cứu có đúng 100 người thì vẫn xét."""
    assert _ket(KS, kho, "Cứ 13 trong 100 người dùng PPI bị gãy xương.") == "khớp"
    kho_100 = KS.KhoSo([KS.BanGhi((100.0, 12.0), (100, 12), (), (), "G6.json", "n 100, ca 12")])
    assert _ket(KS, kho_100, "Có 13 trong 100 người dùng PPI bị gãy xương.") == "lệch"


#: đo lặp lại và chuỗi thời gian: cột phụ đứng giữa ước lượng và khoảng tin cậy của nó
DO_LAP = {"trung_binh": {"thoi_diem": 0.0, "n": 185, "tb": 150.9459, "sd": 20.8649, "ci_95": [147.9194, 153.9725]},
          "do_doc": {"uoc": -1.2186, "se": 0.3486, "df": 1033.66, "ci_95": [-1.9026, -0.5346], "p": 0.0005}}


TB = "| Nhóm | n | Trung bình | SD | 95% CI |\n|---|---|---|---|---|\n| Chứng | 185 | "
HS = "| Hệ số | Ước lượng | Sai số chuẩn | Bậc tự do | 95% CI | p |\n|---|---|---|---|---|---|\n| Độ dốc | "


@pytest.mark.parametrize("bang, can", [
    (TB + "150,95 | 20,86 | 147,92–153,97 |", "khớp"),
    (TB + "105,95 | 20,86 | 147,92–153,97 |", "lệch"),
    (TB + "150,95 | 28,60 | 147,92–153,97 |", "lệch"),                      # độ lệch chuẩn sai
    (HS + "-1,22 | 0,35 | 1033,7 | -1,90–-0,53 | 0,0005 |", "khớp"),
    (HS + "-2,22 | 0,35 | 1033,7 | -1,90–-0,53 | 0,0005 |", "lệch"),
    (HS + "-1,22 | 0,35 | 1033,7 | -1,90–-0,53 | 0,05 |", "lệch"),
    # tên cột máy chưa biết: ba số cùng một dòng kết quả mà số đứng trước nằm ngoài khoảng ⇒ người rà, cổng không dừng
    ("| Hệ số | Ước lượng | Phương sai gộp | 95% CI |\n|---|---|---|---|\n| Độ dốc | -1,22 | 0,35 | -1,90–-0,53 |",
     "rà"),
])
def test_cot_phu_khong_bi_ghep_voi_khoang_tin_cay(KS, bang, can):
    ra = []
    KS._tach_ban_ghi(DO_LAP, "G6.json", ra)
    assert _ket(KS, KS.KhoSo(ra), bang) == can


@pytest.mark.parametrize("cau, can", [
    # lối viết của tạp chí tiếng Anh, gặp khi viết tay hai bản thảo từ đề tài diễn tập (29/12/2026)
    ("Mean (SD) pressure was 150.9 (20.9) mm Hg.", "khớp"), ("Mean (SD) pressure was 159.0 (20.9) mm Hg.", "lệch"),
    ("Mean pressure was 150.9 mm Hg (SD 20.9; 95% CI 147.9 to 154.0).", "khớp"),
    ("Mean pressure was 150.9 mm Hg (SE 1.5; 95% CI 147.9 to 154.0).", "khớp"),
    ("Mean pressure was 150.9 mm Hg (SD 29.0; 95% CI 147.9 to 154.0).", "lệch"),
    ("Mean pressure was 150.9 mm Hg (SD 20.9; 95% CI 149.7 to 154.0).", "lệch"),
    ("Mean (SD) pressure was 150.9 (20.9) mm Hg (95% CI 147.9 to 154.0).", "khớp"),
    ("Mean (SD) pressure was high. At baseline it was 150.9 (20.9) mm Hg.", "khớp"),   # nhãn ở câu trước
    ("Mean (SD) pressure was high. At baseline it was 159.0 (20.9) mm Hg.", "lệch"),
    ("Mean (SD) pressure was high. We used the device of ref 5 (12) for all visits.", "không có cụm"),
    ("| Systolic BP, mean (SD) | 150.9 (20.9) |", "khớp"), ("| Systolic BP, mean (SD) | 150.9 (29.0) |", "lệch"),
    ("Pressure fell by 1.22 mm Hg per month (95% CI 0.53 to 1.90).", "khớp"),          # G6: −1,22 (−1,90 đến −0,53)
    ("Pressure fell by 1.22 mm Hg per month (0.53 to 1.90).", "khớp"),
    ("Pressure fell by 1.22 mm Hg per month (0.35 to 1.90).", "lệch"),
])
def test_loi_viet_trung_binh_va_muc_giam_cua_tap_chi_tieng_anh(KS, cau, can):
    ra = []
    KS._tach_ban_ghi(DO_LAP, "G6.json", ra)
    assert _ket(KS, KS.KhoSo(ra), cau, "en") == can


@pytest.mark.parametrize("cot, hang, can", [
    ("| Đặc điểm | Nhóm dùng PPI, n | Tỷ lệ (%) |", "| Gãy xương | 198 | 13,3 |", "khớp"),
    ("| Đặc điểm | Nhóm dùng PPI, n | Tỷ lệ (%) |", "| Gãy xương | 189 | 13,3 |", "lệch"),
    ("| Đặc điểm | Số lượng | % |", "| Gãy xương | 198 | 31,3 |", "lệch"),
    ("| Đặc điểm | Số ca | Tỷ lệ mới mắc trên 1000 người-năm |", "| Gãy xương | 198 | 44,3 |", "không có cụm"),
    ("| Biến | n | % thiếu |", "| Tuổi | 198 | 2,1 |", "không có cụm"),
])
def test_so_ca_va_phan_tram_o_hai_cot_lien_nhau(KS, kho, cot, hang, can):
    assert _ket(KS, kho, f"{cot}\n|---|---|---|\n{hang}") == can


@pytest.mark.parametrize("hang, can", [
    ("| Tam phân vị | Khoảng phơi nhiễm |\n|---|---|\n| 2 | 15,2–26,6 |", "không có cụm"),
    ("| RR | KTC 95% |\n|---|---|\n| 0,33 | 1,13–1,57 |", "lệch"),
])
def test_so_thu_tu_o_dau_hang_khong_phai_uoc_luong(KS, kho, hang, can):
    """Đề tài diễn tập nghiên cứu sinh thái: số thứ tự nhóm phơi nhiễm đứng ngay trước khoảng giá trị của nhóm."""
    ds = [x.loai for x in KS.cac_cum(f"## KẾT QUẢ\n\n{hang}\n")[0]]
    assert ("không có cụm" if not ds else "lệch") == can


def test_tom_tat_nhan_dam_khong_dau_hai_cham(KS, kho):
    """Tóm tắt lối JAMA: «**Importance** …» là phần dẫn nhập, không xét; «**Results** …» thì xét."""
    dan = "## ABSTRACT\n\n**Importance** An earlier trial found RR 0.69 (95% CI 0.53-0.91).\n\n**Results** "
    kq = [KS.so_ban_thao(dan + x + "\n\n## RESULTS\n\nNone.\n", kho, "en").lech
          for x in ("The RR was 1.33 (95% CI 1.13-1.57).", "The RR was 1.33 (95% CI 1.13-1.75).")]
    assert (len(kq[0]), len(kq[1])) == (0, 1)


def test_so_ca_bang_hoac_lon_hon_mau_so(KS, kho):
    ra = []
    KS._tach_ban_ghi(NHIEU_LOAI_SO, "G6.json", ra)
    assert _ket(KS, KS.KhoSo(ra), "Có 1490/1490 người đủ dữ liệu.") == "khớp"      # G6 ghi cả hai số
    assert _ket(KS, kho, "Có 1490/1490 người dùng PPI bị gãy xương.") == "lệch"     # chỉ có mẫu số
    assert _ket(KS, kho, "Có 1980/1490 người dùng PPI bị gãy xương.") == "lệch"


def test_hang_cua_bang_ket_qua_giu_cap_can(KS):
    """«Empagliflozin 5 0,682 0,598–0,778 0,0»: số cuối của hàng (I²) không phải cận dưới của khoảng."""
    ra = []
    KS._tu_chu("| Empagliflozin | 5 | 0,682 | 0,598–0,778 | 0,0 |".replace("|", " "), "G6.md", ra)
    dau = "| Thuốc | Số nghiên cứu | RR | 95% CI |\n|---|---|---|---|\n| Empagliflozin | 5 | "
    assert _ket(KS, KS.KhoSo(ra), dau + "0,68 | 0,60–0,78 |") == "khớp"
    assert _ket(KS, KS.KhoSo(ra), dau + "0,68 | 0,00–0,78 |") == "lệch"


@pytest.mark.parametrize("cau, can", [
    ("Nghiên cứu của Smith cho RR 1,45 (KTC 95% 1,12–1,88) [12].", "không có cụm"),
    ("Smith (2019) ghi nhận HR 0,69 (0,53–0,91).", "không có cụm"),
    ("Smith và cộng sự thấy 212/1840 (11,5%) người có biến cố.", "không có cụm"),
    ("Ở thử nghiệm ấy, HR là 0,69 (KTC 95% 0,53–0,91).¹²", "không có cụm"),
    ("Tỷ số là 0,69 (0,53–0,91) ở nhóm dùng thuốc.", "lệch"),          # không dẫn ai: phải là số của đề tài
    ("Nghiên cứu này cho RR 0,33 (0,13–0,57), khác với Smith [12].", "rà"),  # dẫn người khác mà nói số của mình
    ("Nghiên cứu này cho RR 1,33 (1,13–1,57), giống Smith [12].", "không có cụm"),
])
def test_ban_luan_chi_bo_qua_cau_dan_nghien_cuu_khac(KS, kho, cau, can):
    assert _ket(KS, kho, cau, muc="BÀN LUẬN") == can


def test_p_dung_rieng_khong_co_trong_ket_qua_chi_chuyen_nguoi_ra(KS, kho):
    assert _ket(KS, kho, "Khác biệt có p = 0,0002.") == "không có cụm"
    assert _ket(KS, kho, "Khác biệt có p = 0,73.") == "rà"


def test_ban_gui_di_chi_bao_cho_ban_lam_viec_chua_bi_bao(KS, tmp_path):
    out = _de_tai(tmp_path)
    kq = KS.soat(out, MA, BAI, BAI.replace("198/1490 (13,3%)", "98/1490 (6,6%)"))
    assert len(kq.lech) == 1 and kq.lech[0].startswith("(bản gửi đi)") and "98/1490" in kq.lech[0], kq.lech
    # số sai đã báo ở bản làm việc: bản gửi đi in nó làm tròn, bản tiếng Anh in dấu chấm, đều không báo lại
    sai = BAI.replace("1,3304 (KTC", "0,3304 (KTC")
    _ghi(out / f"G7_A8_MANUSCRIPT_EN_{MA}.md", TIENG_ANH.replace("risk ratio 1.33", "risk ratio 0.33"))
    kq = KS.soat(out, MA, sai, sai.replace("0,3304 (KTC 95% 1,1261–1,5718)", "0,33 (KTC 95% 1,13–1,57)"))
    assert len(kq.lech) == 1 and kq.lech[0].startswith("«0,3304"), kq.lech


def test_ket_qua_cua_du_lieu_khac_khong_duoc_dung_de_so(KS, tmp_path):
    """Tệp tóm tắt mang dấu dữ liệu khác bản đã khoá: số của nó không làm cho bản thảo khớp."""
    out = _de_tai(tmp_path)
    _ghi(out / "DATA_LOCK_manifest.json", {"sha256": "ab" * 32})
    _ghi(out / "G6_analysis_summary.json", {**TOM_TAT_G6, "data_lock": {"sha256": "AB" * 32}})
    assert KS.soat(out, MA, BAI).lech == [] and KS.ban_ghi_g6(out)
    _ghi(out / "G6_analysis_summary.json", {**TOM_TAT_G6, "data_lock": {"sha256": "cd" * 32}})
    assert KS.ban_ghi_g6(out) == [] and "chưa đo được" in KS.soat(out, MA, BAI).xem[0]


def test_ban_tieng_anh_thieu_muc_thi_noi_chua_do_duoc(KS, kho):
    kq = KS.so_ban_thao(TIENG_ANH.replace("## RESULTS", "## FINDINGS"), kho, "en")
    assert any("Kết quả" in x and "chưa đo được" in x for x in kq.xem), kq


def test_nhan_dung_muc_theo_tieu_de(KS):
    """Tên bài «Kết quả điều trị…» không phải mục Kết quả; «Kết luận» nằm trong Bàn luận vẫn được xét như Kết luận."""
    bai = ("# Kết quả điều trị gãy xương ở người cao tuổi\n\n## 1. TÓM TẮT (ABSTRACT)\n\na\n\n## GIỚI THIỆU\n\nb\n\n"
           "## III. KẾT QUẢ NGHIÊN CỨU\n\nc\n\n### Kết quả chính\n\nd\n\n## BÀN LUẬN\n\n### Kết quả chính\n\ne\n\n"
           "### Kết luận\n\nf\n\n## TÀI LIỆU THAM KHẢO\n\ng\n")
    muc = [(ma, "".join(bai[a:b].split())) for ma, _nn, a, b in KS.cac_muc(bai, "vi")]
    assert muc == [("tom_tat", "a"), ("ket_qua", "c###Kếtquảchínhd"), ("ban_luan", "###Kếtquảchínhe"),
                   ("ket_luan", "f")]


@pytest.mark.parametrize("cau, bi_bao", [
    ("Chúng tôi chọn mô hình có p nhỏ nhất.", True),
    ("Biến có giá trị p thấp nhất được giữ lại.", True),
    ("Nhóm nghiên cứu báo cáo kết quả có ý nghĩa thống kê nhất.", True),
    ("We selected the model with the lowest p-value.", True),
    ("Mô hình được định trước, không chọn mô hình có p nhỏ nhất.", False),
    ("Models were not selected by the smallest p value.", False),
    ("Giá trị p nhỏ nhất là 0,0008.", False),
])
def test_cau_chon_ket_qua_theo_p(KS, cau, bi_bao):
    assert bool(KS.cau_chon_theo_p(f"## II. PHƯƠNG PHÁP\n\n{cau}\n")) is bi_bao


@pytest.mark.parametrize("cau, bi_bao", [
    ("Dùng PPI làm tăng nguy cơ gãy xương.", True),
    ("Dùng PPI không làm tăng nguy cơ gãy xương.", True),              # vẫn là lời khẳng định về tác động
    ("Tập luyện làm giảm đáng kể nguy cơ té ngã.", True),
    ("Long-term use increases the risk of fracture.", True),
    ("Long-term use increased the hazard of fracture.", True),
    ("Adjustment for age lowered the hazard ratio.", False),
    ("Hiệu chỉnh theo tuổi làm giảm tỷ số nguy cơ còn 1,33.", False),  # ước lượng đổi, không phải tác động
    ("Nguy cơ gãy xương tăng ở người dùng PPI.", False),
    ("Dùng PPI liên quan với nguy cơ gãy xương cao hơn.", False),
    ("Chưa thể kết luận dùng PPI làm tăng nguy cơ gãy xương.", False),
    ("Giả thuyết dùng PPI làm tăng nguy cơ gãy xương cần thử nghiệm kiểm chứng.", False),
    ("PPI use was associated with an increased risk of fracture.", False),
    ("Whether PPI use increases the risk of fracture remains unknown.", False),
])
def test_cau_nhan_qua(KS, cau, bi_bao):
    assert bool(KS.cau_nhan_qua(f"## V. KẾT LUẬN\n\n{cau}\n")) is bi_bao


def test_cau_nhan_qua_chi_xet_tom_tat_va_ket_luan(KS):
    """Đoạn Đặt vấn đề của Tóm tắt và phần Bàn luận được dẫn cơ chế, giả thuyết của người khác."""
    cau = "Dùng PPI làm tăng nguy cơ gãy xương."
    bai = (f"## TÓM TẮT\n\n**Đặt vấn đề:** {cau}\n\n**Kết quả:** Đủ.\n\n## IV. BÀN LUẬN\n\n{cau}\n\n"
           "## V. KẾT LUẬN\n\nĐủ.\n")
    assert KS.cau_nhan_qua(bai) == []
    assert len(KS.cau_nhan_qua(bai.replace("**Kết quả:** Đủ.", f"**Kết quả:** {cau}"))) == 1


#: ba dòng kết quả cùng in «-0,155»: số gốc −0,15464 (phải thành −0,15) và −0,15531 (phải thành −0,16); dòng đầu và dòng
#: cuối in ra cùng một khoảng, chỉ khác ước lượng
BA_DONG_155 = {"nam": {"beta": 0.0481, "ci_95": [-0.15464, 0.2726]},
               "nu": {"beta": 0.2088, "ci_95": [-0.15531, 0.4290]},
               "chung": {"beta": 0.1002, "ci_95": [-0.15531, 0.2726]}}


@pytest.mark.parametrize("van, ra", [
    ("β = 0,048 (KTC 95% -0,155 đến 0,273)", "0,05 (KTC 95% -0,15 đến 0,27)"),
    ("β = 0,209 (KTC 95% -0,155 đến 0,429)", "0,21 (KTC 95% -0,16 đến 0,43)"),
    ("β = 0,100 (KTC 95% -0,155 đến 0,273)", "0,10 (KTC 95% -0,16 đến 0,27)"),
    ("| Biến | β | KTC 95% |\n|---|---|---|\n| HB | 0,0481 | -0,155 đến 0,273 |", "| 0,05 | -0,15 đến 0,27 |"),
    ("| Biến | β | KTC 95% |\n|---|---|---|\n| HB | 0,2088 | -0,155 đến 0,429 |", "| 0,21 | -0,16 đến 0,43 |"),
])
def test_ban_gui_di_lam_tron_mot_lan_tu_dung_dong_ket_qua(tmp_path, van, ra):
    """Bản làm việc in ba chữ số lẻ, bản gửi đi in hai: làm tròn lại từ số đã làm tròn thì −0,1546 thành −0,16, và cổng
    báo số trái kết quả (đề tài diễn tập PLS-SEM, 29/12/2026)."""
    import ban_nop_g7 as BN  # noqa: PLC0415

    _ghi(tmp_path / "G6_analysis_summary.json", BA_DONG_155)
    with BN._theo_so_goc(tmp_path):
        assert ra in "\n".join(BN._tron_so(["## III. KẾT QUẢ", *van.split("\n")]))
    assert BN._BO_GOC == []


def test_lenh_rieng_tra_ma_theo_ket_qua(tmp_path):
    """Người viết chạy lệnh này trước khi gọi cổng: mã 0 khớp, 1 cần rà, 2 lệch; lệch thì in dòng kết quả gần nhất."""
    out = _de_tai(tmp_path)

    def chay(bai: str) -> "subprocess.CompletedProcess[str]":
        _ghi(out / f"G7_A8_MANUSCRIPT_{MA}.md", bai)
        return subprocess.run([sys.executable, str(ROOT / "tools" / "khop_so_ban_thao.py"), "--study", MA,
                               "--exports-dir", str(out.parent)], capture_output=True, text=True, encoding="utf-8")

    dung, ra, sai = chay(BAI), chay(BAI + "\n## KẾT QUẢ\n\np = 0,73.\n"), chay(BAI.replace("1,3304", "0,3304"))
    assert (dung.returncode, ra.returncode, sai.returncode) == (0, 1, 2), (dung.stdout, ra.stdout, sai.stdout)
    assert "0 lệch kết quả G6" in dung.stdout and "Cần bác sĩ kiểm chứng" in dung.stdout
    assert "LỆCH: «0,3304" in sai.stdout and "1.3304" in sai.stdout, sai.stdout
