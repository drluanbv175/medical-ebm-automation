# -*- coding: utf-8 -*-
"""Lời văn của bản gửi tạp chí: chữ viết tắt có nghĩa, một khái niệm một cách viết, mỗi ý nói một lần (26/12/2026).

Đo 59 bài giả lập trước khi sửa: «KTC» không được giải nghĩa ở thân bài của 56 bài; 28 bài chép nguyên trích dẫn (tên
tạp chí, tập, trang) vào giữa câu; 59 bài lẫn «khoá» với «khóa», 47 bài lẫn «nhóm nhỏ» với «phân nhóm»; 37 bài chép lại
cả danh sách nguồn sai lệch ở Điểm mạnh; 18 bài có bảng hiện ra trước khi được nhắc tới.

Dữ liệu tổng hợp, không có thông tin người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import bang_hinh_ban_nop as BH  # noqa: E402
import bieu_do_bao_cao as BB  # noqa: E402
import chuan_trinh_bay as CTB  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import the_le_tap_chi as TL  # noqa: E402
import thu_gui_tap_chi as TGTC  # noqa: E402
import tieu_chi_ban_thao as TCB  # noqa: E402
import ve_bieu_do as VB  # noqa: E402
import viet_tat_ban_nop as VT  # noqa: E402

from tests import test_the_le_tap_chi_20261225 as TT  # noqa: E402

out = TT.out  # đề tài giả của phép thử thể lệ tạp chí
TD = VT.tu_dien("tăng huyết áp")


# ───────────────────────────── 1. Giải nghĩa ở lần nhắc đầu ─────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ("Tỷ lệ 48,6% (KTC 95% 43,9–53,3%).", "Tỷ lệ 48,6% (khoảng tin cậy [KTC] 95% 43,9–53,3%)."),
    ("Ước lượng là OR (tính bằng hồi quy logistic).", "Ước lượng là tỷ số chênh (OR; tính bằng hồi quy logistic)."),
    ("RR tăng. Đo lại RR.\n\nĐoạn sau nêu RR.", "Nguy cơ tương đối (RR) tăng. Đo lại RR.\n\nĐoạn sau nêu RR."),
    ("**Kết cục:** RD là 2%.", "**Kết cục:** Hiệu số nguy cơ (RD) là 2%."),
    ("Suy tim phân độ NYHA II.", "Suy tim phân độ chức năng của Hội Tim New York (NYHA) II."),
    ("Kế hoạch phân tích thống kê (SAP) đã khoá; SAP nêu.", "Kế hoạch phân tích thống kê (SAP) đã khoá; SAP nêu."),
    ("Hiệu số trung bình thô: MD = 2,1.", "Hiệu số trung bình thô: MD = 2,1."),
    ("Dùng OR (tỷ số chênh) cho mọi mô hình.", "Dùng OR (tỷ số chênh) cho mọi mô hình."),
    ("Đây là pilot/feasibility RCT; một RCT đủ lực sẽ theo sau.",
     "Đây là pilot/feasibility RCT; một thử nghiệm ngẫu nhiên có đối chứng (RCT) đủ lực sẽ theo sau."),
    ("Phiếu ghi «tính OR thô» rồi để trống.", "Phiếu ghi «tính OR thô» rồi để trống."),
])
def test_nghia_vao_lan_nhac_dau_dung_ngu_canh(vao, ra):
    assert VT.giai_nghia(vao, TD) == ra


def test_bang_hinh_de_muc_va_cau_tim_khong_bi_chen_nghia():
    giu = ("## KTC\n| OR | KTC 95% |\n*Bảng 1. OR hiệu chỉnh*  \n**Hình 1. OR theo nhóm**\n![Hình 1. OR](a.png)\n"
           "(\"hypertension\"[tiab] OR \"blood pressure\"[mesh])")
    assert VT.giai_nghia(giu, TD) == giu
    ra = VT.giai_nghia(giu + "\nOR là 1,7.", TD)
    assert ra == giu + "\nTỷ số chênh (OR) là 1,7.", "chỗ bị bỏ qua không được tính là lần nhắc đầu"


def test_doc_nguoc_ra_dung_cau_cua_bo_sinh():
    """Phép chấm chuẩn báo cáo đọc câu gốc: «khoảng tin cậy (KTC) 95% 1,08» mà đọc thẳng thì «95%» thành số kết quả."""
    goc = "KTC 95% 1,08–2,55.\nTỷ lệ 48,6% (KTC 95% 43,9–53,3%).\nƯớc lượng là OR (KTC 95%) và RD."
    moi = VT.giai_nghia(goc, TD)
    assert moi != goc and VT.thu_lai(moi) == goc
    bai = "## III. KẾT QUẢ\n\n**Kết cục chính:** OR = 1,66 (khoảng tin cậy [KTC] 95% 1,08–2,55).\n\n" \
          "*Chữ viết tắt: KTC: khoảng tin cậy.*  \n"
    doc = "\n".join(p.van for p in TCB.tach_ban_thao(bai).chuong["ket_qua"])
    assert "(KTC 95% 1,08–2,55)" in doc and "Chữ viết tắt" not in doc


def test_chu_nhieu_nghia_chi_giai_khi_bai_co_san_cum_do():
    """PPI còn là sự tham gia của người bệnh và công chúng; MI còn là nhồi máu cơ tim."""
    assert "PPI" not in VT.tu_dien("Người bệnh cùng thiết kế (PPI).") and "MI" not in VT.tu_dien("Tiền sử MI.")
    assert VT.tu_dien("thuốc ức chế bơm proton")["PPI"] == "thuốc ức chế bơm proton"
    assert VT.tu_dien("Hệ số tương quan nội cụm (ICC).")["ICC"] == "hệ số tương quan nội cụm"
    assert VT.tu_dien("Độ tin cậy")["ICC"] == "hệ số tương quan nội lớp"
    khai = VT.tu_dien("", {" TKMP ": "tràn khí  màng phổi", "OR": "phòng mổ", "": "bỏ"})
    assert (khai["TKMP"], khai["OR"], "" in khai) == ("tràn khí màng phổi", "phòng mổ", False)


# ───────────────────────────── 2. Chú giải dưới bảng, dưới hình ─────────────────────────────
def test_moi_bang_hinh_cua_phan_chinh_mot_dong_chu_giai():
    chinh = ("*Bảng 1. A*  \n\n| Biến | OR |\n|---|---|\n| Tuổi | 1,2 |\n\n*Số ở mỗi hàng: trung bình.*  \n\n"
             "*Bảng 2. B*  \n\n| Tỷ số chênh (OR) | Tuổi |\n|---|---|\n| 1 | 2 |\n\n**Kết cục phụ:**\n\n"
             "**Hình 1. RR theo nhóm**\n\nĐoạn sau.")
    ra, phu = VT.chu_giai_bang(chinh, "", TD)
    assert "| Tuổi | 1,2 |\n\n*Chữ viết tắt: OR: tỷ số chênh.*  \n*Số ở mỗi hàng" in ra, "chú thích có sẵn đứng liền"
    assert ra.count("Chữ viết tắt") == 2, "bảng 2 đã tự nêu nghĩa của OR"
    assert "**Hình 1. RR theo nhóm**\n\n*Chữ viết tắt: RR: nguy cơ tương đối.*  \n\nĐoạn sau." in ra and phu == ""


def test_phan_bo_sung_chu_giai_chung_mot_dong():
    bs = "## KẾT QUẢ BỔ SUNG\n\n*Bảng S1. A*  \n\n| OR |\n|---|\n| 1 |\n\n**Hình S1. RR**\n\n## PHỤ LỤC\n\n| HR |\n"
    ra = VT.chu_giai_bang("", bs, TD)[1]
    assert ra.startswith("## KẾT QUẢ BỔ SUNG\n\nChữ viết tắt trong các bảng và hình của phần này: OR: tỷ số chênh; "
                         "RR: nguy cơ tương đối.  \n")
    assert ra.count("Chữ viết tắt") == 1 and "tức thời" not in ra, "phụ lục bảng kiểm không tính"


def test_dong_chu_giai_khong_tinh_vao_so_tu():
    bai = "## I. GIỚI THIỆU\n\nBa từ thôi.\n\n*Chữ viết tắt: OR: tỷ số chênh.*  \n*Số ở mỗi hàng: trung bình.*  \n"
    assert TGTC.dem(bai)["tu"] == 3


# ───────────────────────────── 3. Chữ lạ thì người viết khai ─────────────────────────────
def test_liet_ke_chu_chua_ai_giai_nghia():
    van = ("Dùng TKMP và ABPM (đo huyết áp lưu động), theo CONSORT, mã I10, thuốc C09AA, giai đoạn III; KTC 95%.\n"
           "[1] Ngo D. TNF blockade.\n\"x\"[tiab] AND QRS")
    assert VT.chua_giai_nghia(van, TD) == ["TKMP"]
    assert VT.chua_giai_nghia("Tràn khí màng phổi (TKMP) gặp ở 3 người.", TD) == []


def test_tap_chi_doi_giai_nghia_thi_chan_noi_khac_chi_bao(out, capsys):
    TT._sua_bai(out, ("**Hạn chế:** Một phòng khám", "**Hạn chế:** Chưa đo ABPM. Một phòng khám"))
    loi = TL.loi_ban_gui(out, TT.MA)
    assert loi == ['chữ viết tắt chưa giải nghĩa: ABPM — điền gate_params.G7.ban_nop.viet_tat ({"ABC": "nghĩa"}; tên '
                   'riêng không cần giải nghĩa thì ghi "-")']
    assert TL.main(["--study", TT.MA]) == 1 and "--mau" in capsys.readouterr().out
    assert TL.mau_ban_nop(out, TT.MA)["viet_tat"] == {"ABPM": ""}
    for nghia, chu in (("đo huyết áp lưu động", "Chưa đo huyết áp lưu động (ABPM)."), ("-", "Chưa đo ABPM.")):
        TT._khai(out, G7={"target_journal": TT.TC_175, "ban_nop": {**TT.BAN_NOP, "viet_tat": {"ABPM": nghia}}})
        assert TL.loi_ban_gui(out, TT.MA) == [] and chu in BN.ban_gui_di(out, TT.MA)
    TT._khai(out, G7={"target_journal": TT.TC_CHUA_DOC})
    assert TL.loi_ban_gui(out, TT.MA) == [] and TL.main(["--study", TT.MA]) == 0
    assert "⚪ Chữ viết tắt chưa thấy giải nghĩa: ABPM" in capsys.readouterr().out


def test_tom_tat_va_than_bai_giai_nghia_rieng_va_tinh_vao_so_tu(out):
    """Người đọc có thể chỉ đọc Tóm tắt; phần nghĩa thêm vào vẫn phải nằm trong giới hạn số từ."""
    sach = BN.ban_gui_di(out, TT.MA)
    tom_tat, than = sach.split("## 1. ĐẶT VẤN ĐỀ")
    assert tom_tat.count("(khoảng tin cậy [KTC] 95%") == 1 and than.count("(khoảng tin cậy [KTC] 95%") == 1
    assert "95% confidence interval [CI]" in tom_tat or "(95% confidence interval [CI]" in tom_tat
    dai = TL.rut_gon(TT.TOM_TAT, 250, "bon_phan", lambda _t: frozenset(), TT.TEN, "", lambda c: c + " thêm" * 40)[0]
    assert TL._dem_chat(dai) <= 250


# ───────────────────────────── 4. Trích dẫn trong câu chỉ còn số ─────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ("theo hướng dẫn (Langan SM et al. BMJ 2018;363:k3532 [7]).", "theo hướng dẫn [7]."),
    ("công thức cho cặp ghép — Dupont WD. Power calculations for matched studies. Biometrics 1988;44:1157–68 [7].",
     "công thức cho cặp ghép của Dupont [7]."),
    ("cỡ mẫu tối thiểu của mô hình — Riley RD et al. Calculating the sample size. BMJ 2020;368:m441 [3] [4].",
     "cỡ mẫu tối thiểu của mô hình theo Riley và cộng sự [3] [4]."),
    ("chưa có số (Langan SM et al. BMJ 2018;363:k3532).", "chưa có số (Langan SM et al. BMJ 2018;363:k3532)."),
    ("[7] Langan SM et al. (Nguồn SM et al. BMJ 2018 [7])", "[7] Langan SM et al. (Nguồn SM et al. BMJ 2018 [7])"),
])
def test_trich_dan_day_du_giua_cau_con_so_tham_khao(vao, ra):
    assert BN._dan_gon(vao) == ra


# ───────────────────────────── 5. Một khái niệm, một cách viết ─────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ("Nhóm nhỏ tiền định: Giới — Nam", "Phân nhóm Giới: nam"),
    ("Phân tích nhóm nhỏ tiền định trong SAP đã khóa.", "Phân tích phân nhóm định trước trong SAP đã khoá."),
    ("nhóm nhỏ hơn 30 người; thảo luận nhóm nhỏ", "nhóm nhỏ hơn 30 người; thảo luận nhóm nhỏ"),
    ("Hạn chế của đề tài; chủ nhiệm đề tài; đề tài cấp cơ sở.",
     "Hạn chế của nghiên cứu; chủ nhiệm đề tài; đề tài cấp cơ sở."),
    ("odds thấp hơn; log-odds; odds ratio; AUROC 0,81", "số chênh thấp hơn; logarit số chênh; odds ratio; AUC 0,81"),
    ("giả định hazard tỷ lệ; hazard ở năm đầu", "giả định nguy cơ tỷ lệ; nguy cơ tức thời ở năm đầu"),
    ("N=262 và n = 30, AIN=5", "N = 262 và n = 30, AIN=5"),
    ("nghiên cứu bệnh-chứng", "nghiên cứu bệnh–chứng"),
    ("*Kết cục (Độ đàn hồi gan (kPa)):* đo một lần", "*Kết cục (Độ đàn hồi gan, kPa):* đo một lần"),
    ("Đơn vị phơi nhiễm: hiệu ứng cho mỗi 21,7 đơn vị «Số tháng dùng thuốc».",
     "Ước lượng tính cho mỗi 21,7 tháng tăng thêm của «Số tháng dùng thuốc»."),
    ("Đơn vị phơi nhiễm: hiệu ứng cho mỗi 1 đơn vị «Chỉ số khối cơ thể (kg/m²)».",
     "Ước lượng tính cho mỗi 1 kg/m² tăng thêm của «Chỉ số khối cơ thể»."),
    ("So sánh thô hai nhóm không áp dụng: biến nhóm «Số tháng» có 73 mức — không so sánh thô hai nhóm (phơi nhiễm liên "
     "tục/nhiều mức); xem mô hình đa biến.",
     "Không so sánh thô hai nhóm vì «Số tháng» có 73 mức; xem mô hình đa biến."),
    ("Đã áp design effect cụm (DE=1+(20-1)×0,05=1,95, m=20, ICC=0,05): n 200→390 (~20 cụm)",
     "Hiệu chỉnh theo cụm với hệ số thiết kế (DE) bằng 1 + (20 − 1) × 0,05 = 1,95, trong đó m = 20 người mỗi cụm và "
     "ICC = 0,05: số người tăng từ 200 lên 390, khoảng 20 cụm"),
])
def test_hai_cach_viet_ve_mot_cach(vao, ra):
    assert BN._mot_kieu_viet(vao) == ra


def test_danh_muc_tai_lieu_giu_chu_cua_nguon():
    van = (f"Dữ liệu đã khóa.\n\n{BN.TIEU_DE_TLTK}\n\n[1] Le A. Khóa luận về odds. 2020.\n\n"
           "## KẾT QUẢ BỔ SUNG\n\nđã khóa.")
    ra = BN._mot_kieu_viet(van)
    assert "Dữ liệu đã khoá." in ra and "Khóa luận về odds" in ra and ra.endswith("đã khoá.")


def test_loi_dan_tham_do_noi_mot_lan():
    nhan = "_Phân tích thăm dò: giá trị p chưa hiệu chỉnh cho nhiều so sánh_"
    van = (f"**Phân nhóm định trước:**\n\n**Nhóm nhỏ tiền định: nam — {nhan}** (n = 10)\n\n"
           f"**Nhóm nhỏ tiền định: nữ — {nhan}** (n = 12)\n")
    ra = BN._mot_kieu_viet(van)
    assert ra.count("Phân tích thăm dò:") == 1 and ra.index("thăm dò") < ra.index("**Phân nhóm nam** (n = 10)")
    assert "**Phân nhóm nữ** (n = 12)" in ra
    khac = f"**Tuân thủ (tuần 12) — {nhan}**\n\nA.\n\n**Biến cố — {nhan}**\n\nB."
    ra = BN._mot_kieu_viet(khac)
    assert ra.startswith("Phân tích ghi «thăm dò»:") and ra.count("giá trị p chưa hiệu chỉnh") == 1
    assert "**Tuân thủ (tuần 12; thăm dò)**" in ra and "**Biến cố (thăm dò)**" in ra


def test_loi_khai_ngan_co_dau_cham_dong_khac_thi_khong():
    van = ("## KHAI BÁO\n\n**Tài trợ:**\nKhông có tài trợ bên ngoài  \n- gạch đầu dòng ngắn\n\n"
           "## V. KẾT LUẬN\n\nNhãn ngắn")
    ra = BN._cham_cuoi_doan(van)
    assert "Không có tài trợ bên ngoài.  \n- gạch đầu dòng ngắn\n" in ra and ra.endswith("Nhãn ngắn")


# ───────────────────────────── 6. Mỗi ý nói một lần ─────────────────────────────
BANG_SL = ("**Kiểm soát sai lệch:**  \nCác nguồn sai lệch tiềm ẩn nhóm nghiên cứu đã xác định ở thiết kế, biện pháp "
           "kiểm soát từng nguồn và chiều tác động có thể có lên ước lượng:  \n\n"
           "| Nguồn sai lệch | Biện pháp kiểm soát | Chiều tác động có thể có |\n|---|---|---|\n"
           "| Nhớ lại | hỏi 30 ngày gần nhất | ước lượng thấp hơn thực tế |\n\n")
MANH = "*(3)* Mỗi nguồn sai lệch tiềm ẩn xác định ở thiết kế có biện pháp kiểm soát định trước — nhớ lại: hỏi gần.  "
CHIEU = "*Sai lệch tiềm ẩn đã xác định ở thiết kế và chiều tác động có thể có:* Nhớ lại — ước lượng thấp hơn thực tế.  "


def test_nguon_sai_lech_ke_mot_lan():
    ra = BN._van_xuoi_phuong_phap(f"{BANG_SL}{MANH}\n")
    assert "*Nhớ lại:* Hỏi 30 ngày gần nhất. Ước lượng thấp hơn thực tế.  " in ra, "Bàn luận chưa nêu chiều thì giữ"
    assert ra.endswith("có biện pháp kiểm soát định trước (mục Kiểm soát sai lệch).  \n")
    ra = BN._van_xuoi_phuong_phap(f"{BANG_SL}{MANH}\n{CHIEU}\n")
    assert "*Nhớ lại:* Hỏi 30 ngày gần nhất.  \n" in ra and ra.count("thấp hơn thực tế") == 1
    assert "biện pháp kiểm soát từng nguồn (chiều tác động nêu ở phần Bàn luận):" in ra
    assert BN._van_xuoi_phuong_phap(MANH) == MANH, "Phương pháp không có danh sách thì Điểm mạnh vẫn phải kể"


def test_khoi_xet_nghiem_chi_co_ten_bien_nhuong_khoi_day_du():
    van = ("**Xét nghiệm đánh giá:**\n*Mô tả xét nghiệm:*\n- Độ đàn hồi gan\n\n"
           "**Xét nghiệm đánh giá và chuẩn tham chiếu:**\nĐo bằng máy đã hiệu chuẩn.")
    assert BN._van_xuoi_phuong_phap(van) == ("**Xét nghiệm đánh giá và chuẩn tham chiếu:**\nĐo bằng máy đã hiệu chuẩn.")
    mot = van.split("\n\n")[0] + "\n\n**Cỡ mẫu:** 200."
    assert BN._van_xuoi_phuong_phap(mot) == mot, "không có khối đầy đủ thì giữ khối tên biến"


# ───────────────────────────── 7. Nhắc bảng, hình trước khi nó hiện ra ─────────────────────────────
def test_bang_chi_duoc_nhac_o_sau_thi_co_cau_dan_o_truoc():
    bang = "*Bảng 1. Đặc điểm nền người tham gia*  \n\n| A | B |\n|---|---|\n| 1 | 2 |\n"
    sau = BH.cau_dan(f"## 3. KẾT QUẢ\n\n{bang}\nSố thuốc đang dùng ở Bảng 1.\n")
    assert sau.index("Đặc điểm nền người tham gia trình bày ở Bảng 1.") < sau.index("*Bảng 1.")
    truoc = f"## 3. KẾT QUẢ\n\nĐặc điểm nền ở Bảng 1.\n\n{bang}"
    assert BH.cau_dan(truoc) == truoc, "đã nhắc trước thì không thêm câu"


# ───────────────────────────── 8. Bài chẩn đoán: một tên ở lời văn và ở hình ─────────────────────────────
def test_ten_chan_doan_thong_nhat():
    assert CTB.ten_chan_doan("Xét nghiệm chỉ điểm; tiêu chuẩn tham chiếu / kết quả không xác định; giá trị tiên đoán "
                             "dương") == ("Xét nghiệm đánh giá; chuẩn tham chiếu hoặc kết quả không xác định; giá trị "
                                          "dự báo dương")
    assert BN._mot_kieu_viet("Tiêu chuẩn tham chiếu là sinh thiết.") == "Chuẩn tham chiếu là sinh thiết."


@pytest.mark.parametrize("tk, ngon_ngu, chu", [("diagnostic", "vi", "đánh giá"), ("diagnostic", "en", "chỉ điểm"),
                                               ("cohort", "vi", "chỉ điểm")])
def test_so_do_stard_cung_ten_voi_loi_van(tmp_path, monkeypatch, tk, ngon_ngu, chu):
    """Tệp số liệu giữ nhãn cũ (nhãn là khoá ghép số); chỉ chữ trên hình của bài chẩn đoán tiếng Việt đổi."""
    ve = []
    monkeypatch.setattr(BB, "ve_so_do_luong", lambda dong, *_a, **_k: ve.append(dong))
    monkeypatch.setattr(BB, "kiem_so_hoc_luong", lambda _d: {"loi": [], "nhanh": []})
    monkeypatch.setattr(HG, "_n_cuoi_luong", lambda _n: 5)
    monkeypatch.setattr(HG, "_n_phan_tich_chinh", lambda _c: None)
    p = tmp_path / HG.TEP_LUONG.format(study="ZZ")
    p.write_text("buoc,nhan,n\na,Đã làm xét nghiệm chỉ điểm,5\n", encoding="utf-8", newline="\n")
    ket: list = []
    HG._so_do_luong("ZZ", tmp_path, tmp_path, None, tk, ket, ngon_ngu)
    assert ket[-1]["trang_thai"] == "DA_VE", ket
    assert ve[0][0]["nhan"] == f"Đã làm xét nghiệm {chu}" and "chỉ điểm" in p.read_text(encoding="utf-8")
    assert VB.DANH_MUC


# ───────────────────────────── 9. Chữ hoa nhấn mạnh trong đoạn vừa thành văn xuôi ─────────────────────────────
def test_chu_hoa_nhan_manh_trong_doan_sai_lech_duoc_ha():
    assert G7.ha_chu_nhan_manh_g7("Người tái khám THEO lịch, đo SAI giờ, không SAP") == \
        "Người tái khám theo lịch, đo sai giờ, không SAP"


def test_tu_khai_cua_phan_cong_cong_cu_tro_dung_tep_nay():
    pc = json.loads((REPO / "config" / "phan_cong_cong_cu.json").read_text(encoding="utf-8"))
    muc = json.dumps(pc, ensure_ascii=False)
    assert re.search(r'"viet_tat_ban_nop\.py": \{[^{}]*"tests/test_viet_tat_ban_nop_20261226\.py"', muc)
