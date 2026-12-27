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
import bieu_do_gop as GOP  # noqa: E402
import chuan_trinh_bay as CTB  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import pls_sem as PLS  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import the_le_tap_chi as TL  # noqa: E402
import thu_gui_tap_chi as TGTC  # noqa: E402
import tieu_chi_ban_thao as TCB  # noqa: E402
import tieu_chi_chuan_de_cuong as TCDC  # noqa: E402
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


def test_cau_phan_mem_may_tu_viet_khong_bi_doi_giai_nghia(tmp_path):
    """Máy có SPSS thì câu phần mềm có «IBM SPSS Statistics». Chạy thử 27/12/2026: cổng G7 của bài cắt ngang dừng vì chữ
    «IBM» do chính hệ viết ra; máy GitHub không có SPSS nên không thấy."""
    for ten, d in ((G7.TEP_SAP_KET_QUA_G6, {"phan_mem": {"python": "3.12.1", "goi": {"statsmodels": "0.14.6"}}}),
                   ("G6_kiem_cheo.json", {"phan_mem": {"r": {"trang_thai": "KHOP"}, "spss": {"trang_thai": "KHOP"}}}),
                   ("G6_r_ket_qua.json", {"r_phien_ban": "R version 4.6.2 (2026-10-29)"}),
                   ("G6_spss_ket_qua.json", {"spss_phien_ban": "31.0"})):
        (tmp_path / ten).write_text(json.dumps(d), encoding="utf-8", newline="\n")
    cau = G7.phan_mem_da_chay_g7(tmp_path)
    assert "bằng R 4.6.2 và IBM SPSS Statistics 31.0 và cho kết quả khớp" in cau
    assert VT.chua_giai_nghia(f"Phần mềm: {cau}.", TD) == []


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
    ("Tuyệt đối là hiệu nguy cơ, tương đối là tỷ số nguy cơ có trọng số; tỷ số nguy cơ tức thời (HR).",
     "Tuyệt đối là hiệu số nguy cơ, tương đối là nguy cơ tương đối có trọng số; tỷ số nguy cơ tức thời (HR)."),
    ("| Tỷ số nguy cơ | Hiệu nguy cơ | Dấu hiệu nguy cơ | Tỷ số nguy cơ tức thời |",
     "| Nguy cơ tương đối | Hiệu số nguy cơ | Dấu hiệu nguy cơ | Tỷ số nguy cơ tức thời |"),
    ("Người mất theo dõi (mất dấu); mất dấu sau tuần 4. Mất dấu hai người; bản in mất dấu cách.",
     "Người mất theo dõi; mất theo dõi sau tuần 4. Mất theo dõi hai người; bản in mất dấu cách."),
])
def test_hai_cach_viet_ve_mot_cach(vao, ra):
    assert BN._mot_kieu_viet(vao) == ra


def test_ten_thuoc_do_tren_hinh_dung_ten_o_loi_van():
    """Trục và chú thích hình gọi thước đo đúng tên mà bài giải nghĩa; SHR từng là «nguy cơ dưới phân bố» ở hình."""
    for ma, ten in HG.TEN_THUOC_DO.items():
        if ma in VT.NGHIA:
            assert ten.lower() == f"{VT.NGHIA[ma]} ({ma})".lower(), ma
    for ma, ten in GOP.TEN_DO.items():
        if ma in VT.NGHIA:
            assert ten["vi"].lower().startswith(VT.NGHIA[ma]), ma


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


# ───────────────────────────── 10. Ký hiệu của hồ sơ viết bằng chữ ─────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ("φ=0,30 ⇒ 283 người bệnh (849 cửa sổ thời gian)", "φ = 0,30, cần 283 người bệnh (849 cửa sổ thời gian)"),
    ("(cặp lệch p10/p01)=1,84 ⇒ 1.248 bộ ghép", "(cặp lệch p10/p01) = 1,84, cần 1.248 bộ ghép"),
    ("không quá ±10,00% chấp nhận ⇒ KTC kỳ vọng 40,0% đến 60,0%.",
     "không quá ±10,00% chấp nhận, suy ra KTC kỳ vọng 40,0% đến 60,0%."),
    ("3 vòng ⇒ còn 64,8% số mời", "3 vòng, suy ra còn 64,8% số mời"),
    ("Người kiểm soát kém dễ bỏ tái khám hơn ⇒ hiệu cao hơn thực tế.",
     "Người kiểm soát kém dễ bỏ tái khám hơn nên hiệu cao hơn thực tế."),
    ("Còn lệch sau trọng số ⇒ báo cáo là vi phạm giả định.", "Còn lệch sau trọng số thì báo cáo là vi phạm giả định."),
])
def test_ky_hieu_suy_ra_viet_bang_chu(vao, ra):
    assert BN._mot_kieu_viet(vao) == ra


def test_ky_hieu_suy_ra_con_sot_thi_bao():
    assert BN.chu_cua_he_con_lai("Huyết áp ≥ 180 mmHg ⇒ ngừng thuốc.") and not BN.chu_cua_he_con_lai("Thì ngừng thuốc.")


# ───────────────────────────── 11. Nguồn chỉ có DOI cũng vào danh mục ─────────────────────────────
HAIR = ("Hair JF, Risher JJ, Sarstedt M, Ringle CM. When to use and how to report the results of PLS-SEM. Eur Bus Rev. "
        "2019;31(1):2-24")


def test_nguon_chi_co_doi_vao_danh_muc():
    """Bài PLS-SEM dẫn bốn nguồn phương pháp không có PMID; danh mục chỉ dựng từ PMID nên bốn nguồn ấy ở ngoài."""
    van = (f"## II. PHƯƠNG PHÁP\n\nNgưỡng theo Hair ({HAIR}. doi:10.1108/EBR-11-2018-0203); cỡ mẫu (Kock & Hadaya "
           "2018, doi:10.1111/isj.12131) và (Nguyen 2020, doi:10.9999/la.1). Theo [1].\n\n## III. KẾT QUẢ\n\n"
           "Le (doi:10.1000/abc) và Hair lần nữa (doi:10.1108/EBR-11-2018-0203).\n\n"
           f"{BN.TIEU_DE_TLTK}\n\n[1] Le A. Bài một. 2020. PMID 11111111. doi:10.1000/abc.\n")
    than, muc = BN._danh_so_lai(van)[0].split(BN.TIEU_DE_TLTK)
    assert "Ngưỡng theo Hair [1]; cỡ mẫu (Kock & Hadaya 2018 [2])" in than
    assert "(Nguyen 2020, doi:10.9999/la.1)" in than, "nguồn không có ở danh mục lẫn sổ nguồn thì giữ chữ, không đoán"
    assert "Theo [3]." in than and "Le [3] và Hair lần nữa [1]." in than, "DOI đã có trong danh mục dùng số của nó"
    assert f"[1] {HAIR}. doi:10.1108/EBR-11-2018-0203." in muc and "[2] Kock N, Hadaya P." in muc
    assert muc.count("\n[") == 3


# ───────────────────────────── 12. Một con số, một cách in ─────────────────────────────
def test_cot_he_so_chuan_hoa_cung_so_chu_so_le():
    """Cột «Tải» từng in 0,80 ở hàng này và 0,905 ở hàng kia; cột OR thì mỗi hàng theo độ rộng khoảng của mình."""
    ra = BN._tron_bang(["| Chỉ báo | Tải (KTC 95%) | OR (KTC 95%) |", "|---|---|---|",
                        "| GT1 | 0,8012 (0,7234–0,8591) | 2,1034 (1,2034–3,6712) |",
                        "| GT2 | 0,9047 (0,8921–0,9166) | 1,0312 (1,0101–1,0527) |"])
    assert ra[2] == "| GT1 | 0,801 (0,723–0,859) | 2,10 (1,20–3,67) |"
    assert ra[3] == "| GT2 | 0,905 (0,892–0,917) | 1,031 (1,010–1,053) |"


def test_cot_hieu_chuan_hoa_cung_ba_chu_so_le():
    ra = BN._tron_bang(["| Biến | Hiệu chuẩn hoá sau trọng số | Ước lượng |", "|---|---|---|",
                        "| Tuổi | −0,0171 | −0,0171 |", "| Corticoid | −0,0075 | −0,0075 |",
                        "| Giới | −0,0004 | 0,1 |"])
    assert [d.split("|")[2].strip() for d in ra[2:]] == ["−0,017", "−0,008", "0,000"]
    assert [d.split("|")[3].strip() for d in ra[2:]] == ["−0,017", "−0,0075", "0,1"], "cột khác giữ luật chung"


def test_nhan_ngan_truoc_khoang_tin_cay_van_la_mot_bo_ba():
    assert BN._tron_cau("C-statistic 0,7143 (giới: Nữ; KTC 95% 0,6601–0,7694).") == \
        "C-statistic 0,71 (giới: Nữ; KTC 95% 0,66–0,77)."


KET_QUA_DAI = ["## III. KẾT QUẢ", "",
               "Hệ số β = 0,3221 (KTC 95% 0,2508–0,3911); hiệu −0,024 (KTC 95% −0,123 đến 0,074); tỷ lệ 0,4567; "
               "p = 0,032.", "", "## IV. BÀN LUẬN", "",
               "Hệ số β = 0,322 và hiệu −0,024 (KTC 95% −0,123 đến 0,074), p = 0,032. Nguyen và cộng sự báo "
               "β = 0,322. Tỷ lệ 0,457 cao."]


def test_ban_luan_lay_dung_so_da_in_o_ket_qua():
    ra = BN._cung_so_le_voi_ket_qua(KET_QUA_DAI, BN._tron_so(KET_QUA_DAI))
    assert ra[2] == ("Hệ số β = 0,32 (KTC 95% 0,25–0,39); hiệu −0,02 (KTC 95% −0,12 đến 0,07); tỷ lệ 0,457; p = 0,032.")
    assert ra[-1].startswith("Hệ số β = 0,32 và hiệu −0,02 (KTC 95% −0,12 đến 0,07), p = 0,032."), ra[-1]
    assert "Nguyen và cộng sự báo β = 0,322." in ra[-1], "số của bài khác giữ nguyên"
    assert "Tỷ lệ 0,457 cao." in ra[-1], "Kết quả in ba chữ số lẻ thì Bàn luận cũng ba"


def test_ban_gui_di_ap_so_cua_ket_qua_vao_ban_luan(out):
    van = TT.BAI.replace("## IV. BÀN LUẬN\n\n", "## IV. BÀN LUẬN\n\nHệ số 0,322 (KTC 95% 0,251–0,391) là vừa. ", 1)
    van = van.replace("## III. KẾT QUẢ\n\n", "## III. KẾT QUẢ\n\nHệ số 0,3221 (KTC 95% 0,2508–0,3911).\n\n", 1)
    assert van.count("0,322") == 2, "phép thử phải chèn được cả hai câu"
    sach = BN.ban_sach(van, out, TT.MA)[0]
    assert "0,322" not in sach and sach.count("0,32 (") == 2, sach


# ───────────────────────────── 13. Chữ của bài PLS-SEM ─────────────────────────────
def test_chu_giai_he_so_chi_gom_he_so_co_trong_bang():
    dg = {"do_luong_ket_qua": [], "cau_truc": [], "htmt": [], "do_luong_cau_tao": []}
    ra = PLS.trinh_bay_ket_qua(dg, None, {}, [{"ma": "GT", "ten": "Giao tiếp"}])
    assert "Chữ viết tắt trong các bảng: GT: Giao tiếp; f²: cỡ ảnh hưởng của cấu trúc tiền tố." in ra
    dg["do_luong_ket_qua"] = [{"cau_truc": "GT", "chi_bao": "GT1", "tai": 0.8, "ktc": [0.7, 0.9]}]
    dg["plspredict"] = {"k": 10, "lap": 10, "chi_bao": [{"chi_bao": "GT1", "rmse_pls": 0.8, "rmse_lm": 0.9,
                                                          "mae_pls": 0.6, "mae_lm": 0.7}]}
    ra = PLS.trinh_bay_ket_qua(dg, {"GT1": 0.2}, {}, [])
    chu = next(x for x in ra if x.startswith("Chữ viết tắt trong các bảng: "))
    assert [x.split(":")[0] for x in chu.split(": ", 1)[1].split("; ")] == ["ρA", "ρC", "f²", "Q²predict"]
    assert any("Shmueli và cộng sự 2019, doi:10.1108/EJM-02-2019-0189" in x for x in ra)


def test_chu_viet_tat_cua_pls_sem_co_nghia():
    assert VT.giai_nghia("Phân tích PLS-SEM; RMSE và MAE thấp.", TD) == (
        "Phân tích phương trình cấu trúc bình phương tối thiểu từng phần (PLS-SEM); căn bậc hai sai số bình phương "
        "trung bình (RMSE) và sai số tuyệt đối trung bình (MAE) thấp.")


# ───────────────────────────── 14. Tiêu chí chuẩn báo cáo nhận tên thống nhất ─────────────────────────────
@pytest.mark.parametrize("muc, van", [
    ("6f", "Ước lượng theo ý định điều trị: tuyệt đối là hiệu số nguy cơ, tương đối là nguy cơ tương đối có trọng số."),
    ("6f", "Ước lượng theo ý định điều trị: tuyệt đối là hiệu nguy cơ, tương đối là tỷ số nguy cơ có trọng số."),
    ("7d", "Mốc 0 trùng ngày đủ tiêu chuẩn và ngày phân nhóm; tử vong và mất theo dõi lấy từ hồ sơ."),
    ("7d", "Mốc 0 trùng ngày đủ tiêu chuẩn và ngày phân nhóm; hồ sơ cho biết người mất theo dõi."),
])
def test_target_nhan_ten_thuoc_do_va_cach_goi_moi(muc, van):
    for yeu_to in TCDC._TARGET[muc][3]:
        assert re.search(yeu_to.mau, van, re.I), (muc, yeu_to.ten)


def test_target_6f_van_doi_ca_hai_thuoc_do():
    mau = TCDC._TARGET["6f"][3][1].mau
    assert not re.search(mau, "Thước đo là hiệu số nguy cơ.", re.I)
    assert not re.search(mau, "Thước đo là nguy cơ tương đối.", re.I)


def test_so_nguoi_het_theo_doi_nhan_mat_theo_doi():
    assert re.search(TCB._SO_THEO_LY_DO, "Khởi trị: tử vong 12 người, mất theo dõi 30 người")
    assert re.search(TCB._SO_THEO_LY_DO, "30 người mất theo dõi")


def test_tu_khai_cua_phan_cong_cong_cu_tro_dung_tep_nay():
    pc = json.loads((REPO / "config" / "phan_cong_cong_cu.json").read_text(encoding="utf-8"))
    muc = json.dumps(pc, ensure_ascii=False)
    assert re.search(r'"viet_tat_ban_nop\.py": \{[^{}]*"tests/test_viet_tat_ban_nop_20261226\.py"', muc)
