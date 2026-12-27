#!/usr/bin/env python3
"""BIẾN THỂ THIẾT KẾ ngoài 8 mã chuỗi G0–G10 (01/12/2026).

Vì sao có: chuỗi cổng chỉ nhận 8 mã thiết kế (`skill_standards.MA_THIET_KE_CHUOI`); bác sĩ ghim thiết kế khác
(stepped-wedge, chuỗi thời gian ngắt quãng, tổng quan phạm vi, phân tích gộp mạng lưới, ngẫu nhiên Mendel…) ⇒
G1-AUTO-02c CHẶN và hệ không có đường nào chạy tiếp. Kiến trúc chọn theo đúng tiền lệ thiết kế hỗn hợp
(`tools/hon_hop.py`, giữ nguyên hợp đồng 8 mã của gate_contract): đề tài mang MÃ CHUỖI gần nhất về phương pháp
(stepped-wedge → rct, tổng quan phạm vi → sr_ma, chuỗi thời gian ngắt quãng → cohort…) để G2–G10 chạy như mọi đề tài;
những gì RIÊNG của biến thể — chuẩn báo cáo, công cụ đánh giá sai lệch, các yếu tố thiết kế bắt buộc khai, phương pháp
cỡ mẫu — khai ở `gate_params.G1.bien_the_thiet_ke` và được KHOÁ vào SAP §18.

Khối `gate_params.G1.bien_the_thiet_ke`:
  ma        một khoá của `BIEN_THE` (vd "stepped_wedge")
  ly_do     vì sao biến thể này hợp câu hỏi đã chốt ở G0
  <mục>     mọi khoá trong `BIEN_THE[ma]["muc"]` (chuỗi có nội dung thật, không «[CẦN …]»)
  co_mau    {phuong_phap, nguon, ket_qua} — BẮT BUỘC khi biến thể có cỡ mẫu riêng (`co_mau == "rieng"`): công thức
            của mã chuỗi ở G3 KHÔNG đại diện cho thiết kế này. Biến thể CÓ bộ tính của hệ (stepped_wedge, single_arm,
            mendelian_randomization, crossover, interrupted_time_series, before_after, case_series —
            `tools/co_mau_bien_the.py`)
            phải khai thêm `tham_so` để máy tính lại: ket_qua phải chứa đúng số bộ tính ra (số cụm; r1/n1 và r/n của
            Simon; «N người» của MR, bắt chéo và trước–sau; «K điểm sau can thiệp» của ITS), lực không đạt ⇒ chặn;
            trước–sau KHÔNG ghép cặp (`tham_so.ghep_cap = false`) ⇒ ⚪; MR kết cục nhị phân khai
            `tham_so.ket_cuc = "nhi_phan"` ⇒ ⚪ (ngoài phạm vi Brion 2013). ITS: n_truoc/n_sau của bộ tính LẤY TỪ
            `so_diem_truoc`/`so_diem_sau` của khối (tham_so khai số khác ⇒ lỗi)

Tiêu chí cổng: G1-AUTO-02f (khối đủ + mã chuỗi khớp) · G4-AUTO-16 (SAP §18 có đủ yếu tố, không còn ô trống). Cả hai CHỈ
PHÁT khi đề tài khai khối (`nguyen_tac_cong.TIEU_CHI_CO_DIEU_KIEN`).

Chưa đo được (⚪ — việc hệ phải xây tiếp, KHÔNG xanh): trước–sau không ghép cặp và MR kết cục nhị phân (N-of-1 có bộ
tính từ 11/12/2026 — Jiang 2025 + Senn 2019; chuỗi ca có bộ tính độ chính xác từ 08/12/2026) — con số ở khối
`co_mau` do thống kê viên tính và khai nguồn; `kiem_chuan_de_cuong_theo_muc` chưa có tiêu chí từng mục cho các chuẩn
báo cáo riêng của biến thể.

PMID của mọi nguồn dưới đây đã tra PubMed 01/12/2026 (tiêu đề khớp); bản thảo G7 dẫn kèm PMID ⇒ A12 kiểm rút bài.

Lệnh:  python3 tools/bien_the_thiet_ke.py --danh-sach        (in sổ biến thể)
       python3 tools/bien_the_thiet_ke.py --study <mã>      (kiểm khối; mã 0 đạt · 1 thiếu/sai · 2 không khai biến thể)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
KHOA_G1 = "bien_the_thiet_ke"
SO_MUC_SAP = "§18"
#: Cochrane EPOC: chuỗi thời gian ngắt quãng cần ít nhất 3 điểm dữ liệu trước và 3 điểm sau can thiệp (tài liệu tổ
#: chức «What study designs can be considered for inclusion in an EPOC review», 2017 — không có PMID).
SO_DIEM_TOI_THIEU_ITS = 3

# (tên chuẩn, trích dẫn ngắn, PMID)
_CONSORT_SW = ("CONSORT-SW 2018", "Hemming K và cs. BMJ 2018;363:k1614", "30413417")
_CENT = ("CENT 2015", "Vohra S và cs. BMJ 2015;350:h1738", "25976398")
_SPENT = ("SPENT 2019", "Porcino AJ và cs. BMJ 2020;368:m122", "32107202")
# 11/12/2026 (YC-06): nguồn bộ tính cỡ mẫu loạt N-of-1 (co_mau_bien_the._tinh_n_cua_1) — SPENT là chuẩn báo cáo,
# không phải phương pháp tính cỡ mẫu
_JIANG_2025 = ("Jiang 2025 (mô hình hiệu trong chu kỳ của thử nghiệm N-of-1)",
               "Jiang S, Arnold SE, Betensky RA. Stat Med 2025;44(15-17):e70177", "40690192")
_SENN_2019 = ("Senn 2019 (cỡ mẫu thử nghiệm N-of-1)", "Senn S. Stat Methods Med Res 2019;28(2):372-83", "28882093")
_PRISMA_SCR = ("PRISMA-ScR 2018", "Tricco AC và cs. Ann Intern Med 2018;169(7):467-73", "30178033")
_JBI_SCOPING = ("JBI 2020 (phương pháp tổng quan phạm vi)", "Peters MDJ và cs. JBI Evid Synth 2020;18(10):2119-26",
                "33038124")
_PRIOR = ("PRIOR 2022", "Gates M và cs. BMJ 2022;378:e070849", "35944924")
_UMBRELLA = ("JBI 2015 (phương pháp tổng quan ô)", "Aromataris E và cs. Int J Evid Based Healthc 2015;13(3):132-40",
             "26360830")
_AMSTAR2 = ("AMSTAR 2", "Shea BJ và cs. BMJ 2017;358:j4008", "28935701")
_PRISMA_NMA = ("PRISMA-NMA 2015", "Hutton B và cs. Ann Intern Med 2015;162(11):777-84", "26030634")
_CINEMA = ("CINeMA", "Nikolakopoulou A và cs. PLoS Med 2020;17(4):e1003082", "32243458")
_TREND = ("TREND 2004", "Des Jarlais DC và cs. Am J Public Health 2004;94(3):361-6", "14998794")
_ROBINS_I = ("ROBINS-I", "Sterne JA và cs. BMJ 2016;355:i4919", "27733354")
_ITS = ("Hồi quy chuỗi thời gian ngắt quãng (hướng dẫn)", "Bernal JL và cs. Int J Epidemiol 2017;46(1):348-55",
        "27283160")
#: 04/12/2026: so sánh mô phỏng các phương pháp phân tích ITS — REML + Satterthwaite là phương pháp duy nhất giữ độ phủ
#: KTC ≥ danh nghĩa (đọc toàn văn PMC8403376); bộ tính cỡ mẫu ITS của hệ mô phỏng đúng phương pháp này.
_TURNER_ITS = ("Phương pháp phân tích chuỗi thời gian ngắt quãng (so sánh mô phỏng)",
               "Turner SL và cs. BMC Med Res Methodol 2021;21(1):181", "34454418")
#: 16/12/2026 (phạm vi mọi loại nghiên cứu — cải tiến chất lượng): SQUIRE 2.0, tra PubMed 16/12/2026 (PMID 26369893 ·
#: DOI 10.1136/bmjqs-2015-004411 · PMC5256233; tiêu đề, tác giả, tập/số/trang khớp); 40 mục nguyên văn đã có ở
#: `chuan_bao_cao_items.SQUIRE_2_0_ITEMS` (Europe PMC fullTextXML, CC BY-NC — dùng phi thương mại).
_SQUIRE = ("SQUIRE 2.0", "Ogrinc G và cs. BMJ Qual Saf 2016;25(12):986-92", "26369893")
#: 16/12/2026 (phạm vi mọi loại nghiên cứu — nghiên cứu triển khai): StaRI 2017, đọc toàn văn qua PubMed Central
#: 16/12/2026 (PMID 28264797 · PMC5421438 · DOI 10.1136/bmj.i6795; 27 mục, hai cột chiến lược triển khai | can thiệp)
_STARI = ("StaRI 2017", "Pinnock H và cs. BMJ 2017;356:i6795", "28264797")
#: 16/12/2026 (phạm vi mọi loại nghiên cứu — mô phỏng thử nghiệm đích): TARGET 2025 đăng đồng thời ở BMJ (PMID
#: 40903028 · DOI 10.1136/bmj-2025-087179) và JAMA (PMID 40899949 · PMC13084563 · DOI 10.1001/jama.2025.13350) —
#: bản JAMA đọc toàn văn qua PubMed Central 16/12/2026 (Bảng 2: 21 mục, mục 6a–h đặc tả thử nghiệm đích đặt cạnh mục
#: 7a–h mô phỏng bằng dữ liệu quan sát); siêu dữ liệu hai bản tra PubMed cùng ngày. Khung phương pháp: Hernán & Robins
#: 2016 (PMID 26994063 · DOI 10.1093/aje/kwv254).
_TARGET = ("TARGET 2025", "Cashin AG và cs. BMJ 2025;390:e087179 (đăng đồng thời JAMA 2025;334(12):1084-93, PMID "
                          "40899949)", "40903028")
_HERNAN_ROBINS_2016 = ("Hernán & Robins 2016 (khung mô phỏng thử nghiệm đích bằng dữ liệu lớn)",
                       "Hernán MA, Robins JM. Am J Epidemiol 2016;183(8):758-64", "26994063")
#: 17/12/2026 (phạm vi mọi loại nghiên cứu — dược dịch tễ học trên dữ liệu thường quy): RECORD-PE 2018 (Langan 2018,
#: PMID 30429167 · DOI 10.1136/bmj.k3532 · toàn văn PMC6234471 đọc 17/12/2026 — Bảng 1: 15 mục BỔ SUNG cho RECORD 2015,
#: 13 mục ở Phương pháp + 19.1.a, 20.a) là phần MỞ RỘNG của RECORD (Benchimol 2015, PMID 26440803), vốn mở rộng STROBE
#: ⇒ CỘNG chuẩn, không thay. Thiết kế người dùng mới (Ray 2003, PMID 14585769) với nhóm so sánh hoạt chất (Lund 2015,
#: PMID 26954351) — siêu dữ liệu ba bài tra PubMed cùng ngày.
_RECORD_PE = ("RECORD-PE 2018", "Langan SM và cs. BMJ 2018;363:k3532", "30429167")
_RAY_2003 = ("Ray 2003 (thiết kế người dùng mới)", "Ray WA. Am J Epidemiol 2003;158(9):915-20", "14585769")
_LUND_2015 = ("Lund 2015 (thiết kế người dùng mới – so sánh hoạt chất)",
              "Lund JL, Richardson DB, Stürmer T. Curr Epidemiol Rep 2015;2(4):221-8", "26954351")
#: 17/12/2026 (phạm vi mọi loại nghiên cứu — bệnh–chứng lồng trong thuần tập): tài liệu phương pháp tra PubMed
#: 17/12/2026 (PMID 7845919 · DOI 10.1006/pmed.1994.1093 — Ernster: chứng chọn trong số người của thuần tập chưa mắc
#: bệnh tại thời điểm ca xảy ra; PMID 6375751 — Lubin & Gail: so mỗi ca với mẫu ngẫu nhiên người còn nguy cơ tại thời
#: điểm ca mắc cho ước lượng không lệch nguy cơ tương đối, loại ca tương lai khỏi chứng gây lệch; PMID 14564310 · DOI
#: 10.1016/S0002-8703(03)00512-X — Essebag: thiết kế lồng trong thuần tập tiến cứu, thử nghiệm, cơ sở dữ liệu).
_ERNSTER_1994 = ("Ernster 1994 (bệnh–chứng lồng trong thuần tập)", "Ernster VL. Prev Med 1994;23(5):587-90",
                 "7845919")
_LUBIN_GAIL_1984 = ("Lubin & Gail 1984 (lấy mẫu chứng theo tập nguy cơ)",
                    "Lubin JH, Gail MH. Biometrics 1984;40(1):63-75", "6375751")
_ESSEBAG_2003 = ("Essebag 2003 (bệnh–chứng lồng trong thuần tập)",
                 "Essebag V, Genest J, Suissa S, Pilote L. Am Heart J 2003;146(4):581-90", "14564310")
#: 17/12/2026 (phạm vi mọi loại nghiên cứu — ca–thuần tập, loại 8/23): tài liệu tra PubMed và ĐÃ ĐỌC toàn văn Sharp
#: 2014 (PMC4074158 — Bảng 3: năm khuyến nghị báo cáo dùng cùng STROBE) và Hu 2014 (PMC4159408 — công thức (4), (6) với
#: L = 1, Bảng 1); Barlow 1994/1999, Therneau & Li 1999, Cai & Zeng 2004 tra PubMed (tiêu đề, tạp chí, năm khớp).
_SHARP_2014 = ("Sharp 2014 (khuyến nghị báo cáo nghiên cứu ca–thuần tập, dùng cùng STROBE)",
               "Sharp SJ, Poulaliou M, Thompson SG, White IR, Wood AM. PLoS One 2014;9(6):e101176", "24972092")
_BARLOW_1994 = ("Barlow 1994 (trọng số và sai số chuẩn vững của Cox cho ca–thuần tập)",
                "Barlow WE. Biometrics 1994;50(4):1064-72", "7786988")
_BARLOW_1999 = ("Barlow 1999 (phân tích nghiên cứu ca–thuần tập)",
                "Barlow WE, Ichikawa L, Rosner D, Izumi S. J Clin Epidemiol 1999;52(12):1165-72", "10580779")
_THERNEAU_LI_1999 = ("Therneau & Li 1999 (tính toán Cox cho ca–thuần tập bằng phần mềm thông dụng)",
                     "Therneau TM, Li H. Lifetime Data Anal 1999;5(2):99-112", "10408179")
_CAI_ZENG_2004 = ("Cai & Zeng 2004 (cỡ mẫu và lực của thiết kế ca–thuần tập)",
                  "Cai J, Zeng D. Biometrics 2004;60(4):1015-24", "15606422")
_HU_2014 = ("Hu 2014 (công thức cỡ tiểu thuần tập và lực, ca–thuần tập phân tầng — L = 1 là ca–thuần tập thường)",
            "Hu W, Cai J, Zeng D. Stat Med 2014;33(23):3973-85", "24889145")
#: 17/12/2026 (phạm vi mọi loại nghiên cứu — ca bắt chéo, loại 9/23): tra PubMed 17/12/2026 (tiêu đề, tác giả, tạp
#: chí, tập/trang khớp). PMID 1985444 · DOI 10.1093/oxfordjournals.aje.a115853 — Maclure 1991: thiết kế chỉ gồm ca cho
#: phơi nhiễm ngắn làm đổi nguy cơ thoáng qua của biến cố cấp hiếm, ca tự ghép với chính mình nên không có sai lệch chọn
#: chứng; PMID 10884952 · DOI 10.1146/annurev.publhealth.21.1.193 — Maclure & Mittleman 2000: hợp nhất khi phơi nhiễm
#: gián đoạn, hiệu ứng tức thời và thoáng qua, biến cố khởi phát đột ngột; so tần suất phơi nhiễm trong cửa sổ ngay
#: trước biến cố với thời gian đối chứng của chính ca, kiểm soát nhiễu do đặc điểm không đổi; PMID 7785679 · DOI
#: 10.1093/oxfordjournals.aje.a117550 — Mittleman 1995: chiến lược lấy mẫu thời gian đối chứng, hiệu quả tăng theo số
#: cửa sổ đối chứng; PMID 16222160 · DOI 10.1097/01.ede.0000181315.18836.9d — Janes 2005: thiết kế giả định không có xu
#: hướng phơi nhiễm qua các thời gian đối chứng; logistic có điều kiện chỉ không lệch với một số chiến lược chọn.
_MACLURE_1991 = ("Maclure 1991 (thiết kế ca bắt chéo)", "Maclure M. Am J Epidemiol 1991;133(2):144-53", "1985444")
_MACLURE_MITTLEMAN_2000 = ("Maclure & Mittleman 2000 (khi nào dùng thiết kế ca bắt chéo)",
                           "Maclure M, Mittleman MA. Annu Rev Public Health 2000;21:193-221", "10884952")
_MITTLEMAN_1995 = ("Mittleman 1995 (chiến lược lấy mẫu thời gian đối chứng của ca bắt chéo)",
                   "Mittleman MA, Maclure M, Robins JM. Am J Epidemiol 1995;142(1):91-8", "7785679")
_JANES_2005 = ("Janes 2005 (chọn thời gian đối chứng và sai lệch của ca bắt chéo)",
               "Janes H, Sheppard L, Lumley T. Epidemiology 2005;16(6):717-26", "16222160")
#: 17/12/2026 (phạm vi mọi loại nghiên cứu — chuỗi ca tự đối chứng, loại 10/23): tra PubMed 17/12/2026 (tiêu đề, tác
#: giả, tạp chí, tập/trang khớp). PMID 7766778 (PubMed không ghi DOI) — Farrington 1995: ước lượng tỷ suất tương đối
#: trong các khoảng sau phơi nhiễm so với thời gian đối chứng CHỈ từ dữ liệu ca, dẫn từ mô hình thuần tập Poisson bằng
#: cách lấy điều kiện theo việc biến cố xảy ra và lịch sử phơi nhiễm; có bàn lịch sử phơi nhiễm phụ thuộc biến cố;
#: PMID 16220518 · DOI 10.1002/sim.2302 — Whitaker 2006: kết cục cấp, phơi nhiễm thoáng qua, suy luận trong cá thể nên
#: hiệu ứng hiệp biến cố định tự kiểm soát trong khung tỷ suất tỷ lệ; nguồn gốc, giả định, giới hạn, dẫn hợp lý;
#: PMID 27618829 · DOI 10.1136/bmj.i4515 — Petersen 2016: tổng quan phương pháp (PubMed không có tóm tắt — chỉ trích ở
#: mức tổng quan, không gán khẳng định cụ thể).
_FARRINGTON_1995 = ("Farrington 1995 (ước lượng tỷ suất tương đối từ chuỗi ca — nền của chuỗi ca tự đối chứng)",
                    "Farrington CP. Biometrics 1995;51(1):228-35", "7766778")
_WHITAKER_2006 = ("Whitaker 2006 (hướng dẫn phương pháp chuỗi ca tự đối chứng)",
                  "Whitaker HJ, Farrington CP, Spiessens B, Musonda P. Stat Med 2006;25(10):1768-97", "16220518")
_PETERSEN_2016 = ("Petersen 2016 (tổng quan phương pháp chuỗi ca tự đối chứng)",
                  "Petersen I, Douglas I, Whitaker H. BMJ 2016;354:i4515", "27618829")
#: 17/12/2026 (phạm vi mọi loại nghiên cứu — nghiên cứu sinh thái, loại 11/23): tra PubMed 17/12/2026 (tiêu đề, tác
#: giả, tạp chí, tập/trang khớp). PMID 7639884 · DOI 10.1146/annurev.pu.16.050195.000425 — Morgenstern 1995: so sánh
#: NHÓM thay vì cá thể; thiết kế nhiều nhóm/xu hướng thời gian/hỗn hợp; sai lệch sinh thái và giữa các cấp, kiểm soát
#: nhiễu, phân loại sai trong nhóm, đa cộng tuyến, di cư; PMID 8178788 · DOI 10.1093/oxfordjournals.aje.a117069 —
#: Greenland & Robins 1994: ước lượng nguy cơ tương đối từ dữ liệu sinh thái chịu sai lệch không có ở dữ liệu cá thể,
#: nhất là kiểm soát nhiễu khi nguy cơ cá thể phi tuyến; PMID 21940800 · DOI 10.1093/aje/kwr241 — Dufault & Klar 2011:
#: 125 nghiên cứu sinh thái cắt ngang — chuẩn hoá tuổi/giới sai (64%), bỏ bàn ngụy biện sinh thái (49%), kêu gọi hướng
#: dẫn báo cáo riêng (CHƯA có chuẩn báo cáo EQUATOR riêng ⇒ STROBE 2007 của mã chuỗi); PMID 16817148 · DOI
#: 10.1002/sim.2617 — Lyles 2007: lực Wald cho GLM số đếm có hiệp biến liên tục (bộ tính cỡ mẫu); PMID 9699234 —
#: Hsieh 1998: hiệu chỉnh cỡ mẫu theo hệ số phóng đại phương sai khi có hiệp biến.
_MORGENSTERN_1995 = ("Morgenstern 1995 (nghiên cứu sinh thái: khái niệm, nguyên lý, phương pháp)",
                     "Morgenstern H. Annu Rev Public Health 1995;16:61-81", "7639884")
_GREENLAND_ROBINS_1994 = ("Greenland & Robins 1994 (sai lệch và ngộ nhận của nghiên cứu sinh thái)",
                          "Greenland S, Robins J. Am J Epidemiol 1994;139(8):747-60", "8178788")
_DUFAULT_KLAR_2011 = ("Dufault & Klar 2011 (chất lượng báo cáo nghiên cứu sinh thái cắt ngang)",
                      "Dufault B, Klar N. Am J Epidemiol 2011;174(10):1101-7", "21940800")
_LYLES_2007 = ("Lyles 2007 (lực mẫu cho mô hình tuyến tính tổng quát với kết cục đếm)",
               "Lyles RH, Lin HM, Williamson JM. Stat Med 2007;26(7):1632-48", "16817148")
_HSIEH_1998 = ("Hsieh 1998 (hiệu chỉnh cỡ mẫu theo hệ số phóng đại phương sai)",
               "Hsieh FY, Bloch DA, Larsen MD. Stat Med 1998;17(14):1623-34", "9699234")
#: 17/12/2026 (phạm vi mọi loại nghiên cứu — liên quan di truyền, loại 12/23): tra PubMed 17/12/2026 (tiêu đề, tác giả,
#: tạp chí, tập/số/trang khớp). PMID 19189221 · DOI 10.1007/s10654-008-9302-y — Little 2009 (STREGA): phần bổ sung của
#: STROBE cho nghiên cứu liên quan di truyền, thêm dữ kiện ở 12/22 mục STROBE (phân tầng quần thể, lỗi định kiểu gen,
#: mô hình di truyền, Hardy–Weinberg, haplotype, nhân rộng); PMID 15789306 · DOI 10.1086/429864 — Wigginton 2005: kiểm
#: định CHÍNH XÁC Hardy–Weinberg, χ² làm phồng sai lầm loại I khi alen thứ yếu hiếm; PMID 9423247 — Sasieni 1997: phân
#: tích theo KIỂU GEN, không theo alen (kiểm định theo alen chỉ hợp lệ khi có Hardy–Weinberg); PMID 11588398 · DOI
#: 10.1159/000053370 — Slager & Schaid 2001: lực và cỡ mẫu cho kiểm định xu hướng Armitage, KHÔNG giả định
#: Hardy–Weinberg (bộ tính cỡ mẫu); PMID 16862161 · DOI 10.1038/ng1847 — Price 2006: hiệu chỉnh phân tầng quần thể bằng
#: thành phần chính (hệ KHÔNG tự tính thành phần chính — chỉ nhận cột đã có).
#: tên «STREGA 2009» là KHOÁ chuẩn báo cáo (khớp `config/lop_quy_chuan.json` mã STREGA-2009 và bảng tiêu chí
#: `tieu_chi_chuan_de_cuong.BANG`) — đổi chữ ở đây là gãy cả hai nơi
_STREGA = ("STREGA 2009", "Little J và cs. Eur J Epidemiol 2009;24(1):37-55", "19189221")
_WIGGINTON_2005 = ("Wigginton 2005 (kiểm định chính xác cân bằng Hardy–Weinberg)",
                   "Wigginton JE, Cutler DJ, Abecasis GR. Am J Hum Genet 2005;76(5):887-93", "15789306")
_SASIENI_1997 = ("Sasieni 1997 (phân tích theo kiểu gen, không theo alen)",
                 "Sasieni PD. Biometrics 1997;53(4):1253-61", "9423247")
_SLAGER_SCHAID_2001 = ("Slager & Schaid 2001 (lực và cỡ mẫu cho kiểm định xu hướng Armitage)",
                       "Slager SL, Schaid DJ. Hum Hered 2001;52(3):149-53", "11588398")
_PRICE_2006 = ("Price 2006 (hiệu chỉnh phân tầng quần thể bằng thành phần chính)",
               "Price AL và cs. Nat Genet 2006;38(8):904-9", "16862161")
#: 17/12/2026 (phạm vi mọi loại nghiên cứu — thử nghiệm ngẫu nhiên giai thừa, loại 13/23): tra PubMed 17/12/2026 (tiêu
#: đề, tác giả, tạp chí, tập/số/trang khớp). PMID 38051324 · DOI 10.1001/jama.2023.19793 — Kahan 2023 (CONSORT mở rộng
#: cho thử nghiệm ngẫu nhiên giai thừa): sửa 16 mục và thêm mục 18b của CONSORT 2010 (đọc toàn văn PMC7617336, Bảng 2;
#: bảng kiểm mang giấy phép CC BY-NC-ND 4.0 ⇒ hệ chỉ lưu mã mục + chủ đề, tiêu chí do hệ viết). PMID 14633287 · DOI
#: 10.1186/1471-2288-3-26 — Montgomery 2003: thiết kế, phân tích và trình bày thử nghiệm giai thừa (phân tích giai
#: thừa «ở biên» khi giả định không tương tác; phát hiện tương tác cùng độ lớn cần cỡ mẫu khoảng gấp bốn).
#: tên «CONSORT factorial 2023» là KHOÁ chuẩn báo cáo (khớp `config/lop_quy_chuan.json` mã CONSORT-FACTORIAL-2023 và
#: bảng tiêu chí `tieu_chi_chuan_de_cuong.BANG`) — đổi chữ ở đây là gãy cả hai nơi
_CONSORT_GIAI_THUA = ("CONSORT factorial 2023", "Kahan BC và cs. JAMA 2023;330(21):2106-14", "38051324")
_MONTGOMERY_2003 = ("Montgomery 2003 (thiết kế, phân tích và trình bày thử nghiệm ngẫu nhiên giai thừa)",
                    "Montgomery AA, Peters TJ, Little P. BMC Med Res Methodol 2003;3:26", "14633287")
#: 16/12/2026 (phạm vi mọi loại nghiên cứu — báo cáo ca): CARE 2013 (13 nhóm, 23 mục nguyên văn ở
#: `chuan_bao_cao_items.CARE_2013_ITEMS`), bản giải thích CARE 2017 và công cụ chất lượng phương pháp của
#: Murad 2018 — tra PubMed 16/12/2026 (PMID 24228906 · DOI 10.1186/1752-1947-7-223; PMID 28529185 · DOI
#: 10.1016/j.jclinepi.2017.04.026; PMID 29420178 · DOI 10.1136/bmjebm-2017-110853 — tiêu đề, tác giả,
#: tập/số/trang khớp).
_CARE = ("CARE 2013", "Gagnier JJ và cs. J Med Case Rep 2013;7:223", "24228906")
_RILEY_2017 = ("Riley 2017 (giải thích và minh hoạ CARE)", "Riley DS và cs. J Clin Epidemiol 2017;89:218-35",
               "28529185")
_MURAD_2018 = ("Murad 2018 (chất lượng phương pháp của báo cáo ca và chuỗi ca)",
               "Murad MH và cs. BMJ Evid Based Med 2018;23(2):60-3", "29420178")
#: 16/12/2026 (phạm vi mọi loại nghiên cứu — đồng thuận chuyên gia Delphi): ACCORD 2024 đọc toàn văn qua PubMed Central
#: (PMID 38261576 · PMC10805282 · DOI 10.1371/journal.pmed.1004326; Bảng 4: 35 mục T1, I1–I3, M1–M21, R1–R5, D1–D2,
#: O1–O3); định nghĩa đồng thuận bằng phần trăm đồng ý, ngưỡng trung vị 75% (Diamond 2014, PMID 24581294 · DOI
#: 10.1016/j.jclinepi.2013.12.002); hội đồng 23 chuyên gia cùng lĩnh vực cho đặc điểm phản hồi ổn định (Akins 2005, PMID
#: 16321161 · DOI 10.1186/1471-2288-5-37) — tra PubMed 16/12/2026 (tiêu đề, tác giả, tập/số/trang khớp).
_ACCORD = ("ACCORD 2024", "Gattrell WT và cs. PLoS Med 2024;21(1):e1004326", "38261576")
_DIAMOND_2014 = ("Diamond 2014 (định nghĩa đồng thuận trong nghiên cứu Delphi)",
                 "Diamond IR và cs. J Clin Epidemiol 2014;67(4):401-9", "24581294")
_AKINS_2005 = ("Akins 2005 (độ ổn định của hội đồng Delphi)", "Akins RB và cs. BMC Med Res Methodol 2005;5:37",
               "16321161")
_JBI_CASE_SERIES = ("JBI — chuỗi ca", "Munn Z và cs. JBI Evid Synth 2020;18(10):2127-33", "33038125")
#: 08/12/2026 (việc 3 — case_series trọn vòng): cỡ mẫu chuỗi ca theo ĐỘ CHÍNH XÁC (độ rộng KTC) thay cho lực; KTC score
#: Wilson cho một tỷ lệ — bộ tính G3 `co_mau_bien_the.co_mau_chuoi_ca`. Tra PubMed 08/12/2026 (tiêu đề khớp).
_ROTHMAN_2018 = ("Rothman & Greenland 2018 (cỡ mẫu theo độ chính xác)",
                 "Rothman KJ, Greenland S. Epidemiology 2018;29(5):599-603", "29912015")
_NEWCOMBE_1998 = ("Newcombe 1998 (KTC hai phía cho một tỷ lệ — score Wilson)",
                  "Newcombe RG. Stat Med 1998;17(8):857-72", "9595616")
_STROBE_MR = ("STROBE-MR 2021", "Skrivankova VW và cs. JAMA 2021;326(16):1614-21", "34698778")
_HUSSEY = ("Hussey & Hughes 2007", "Hussey MA, Hughes JP. Contemp Clin Trials 2007;28(2):182-91", "16829207")
_SIMON = ("Simon 1989 (thiết kế hai giai đoạn)", "Simon R. Control Clin Trials 1989;10(1):1-10", "2702835")
#: 08/12/2026 (việc 3 — single_arm trọn vòng): suy luận ĐÚNG sau thiết kế hai giai đoạn (p theo thứ tự giai đoạn, KTC,
#: ước lượng không chệch trung vị) — bộ máy G6 `mo_hinh_mot_nhanh.py`; xác minh PubMed 08/12/2026 (DOI 10.1002/sim.3123)
_KOYAMA = ("Koyama & Chen 2008 (suy luận sau thiết kế Simon)", "Koyama T, Chen H. Stat Med 2008;27(16):3145-54",
           "17960777")
#: phân tích thử nghiệm bắt chéo 2 × 2 (đối chiếu PubMed 24/12/2026)
_HILLS_ARMITAGE = ("Hills–Armitage 1979", "Hills M, Armitage P. Br J Clin Pharmacol 1979;8(1):7-20", "552299")
_CONSORT_BAT_CHEO = ("CONSORT crossover 2019", "Dwan K và cs. BMJ 2019;366:l4378", "31366597")
_JULIOUS = ("Julious 2004 (cỡ mẫu song song và bắt chéo, dữ liệu chuẩn)", "Julious SA. Stat Med 2004;23(12):1921-86",
            "15195324")
_BRION = ("Brion 2013", "Brion MJ và cs. Int J Epidemiol 2013;42(5):1497-501", "24159078")
#: 10/12/2026 (YC-06 — trọn vòng ngẫu nhiên Mendel hai mẫu): phương pháp của bộ máy G6 `mo_hinh_mr.py` — tra PubMed
#: 10/12/2026, tiêu đề/tạp chí/tập–trang khớp.
_BURGESS_2013 = ("Burgess 2013 (IVW trên thống kê tóm tắt)",
                 "Burgess S, Butterworth A, Thompson SG. Genet Epidemiol 2013;37(7):658-65", "24114802")
_BOWDEN_2015 = ("Bowden 2015 (MR-Egger)", "Bowden J, Davey Smith G, Burgess S. Int J Epidemiol 2015;44(2):512-25",
                "26050253")
_BOWDEN_2016_TV = ("Bowden 2016 (trung vị có trọng số)",
                   "Bowden J, Davey Smith G, Haycock PC, Burgess S. Genet Epidemiol 2016;40(4):304-14", "27061298")
_BOWDEN_2016_I2 = ("Bowden 2016 (I²GX — giả định NOME của MR-Egger)",
                   "Bowden J và cs. Int J Epidemiol 2016;45(6):1961-74", "27616674")
_BURGESS_THOMPSON_2011 = ("Burgess & Thompson 2011 (chệch công cụ yếu)",
                          "Burgess S, Thompson SG. Int J Epidemiol 2011;40(3):755-64", "21414999")
_HEMANI_2018 = ("Hemani 2018 (MR-Base, ngẫu nhiên Mendel hai mẫu)", "Hemani G và cs. eLife 2018;7:e34408", "29846171")
#: 05/12/2026 — bộ tính trước–sau ghép cặp (tra PubMed 05/12/2026, tiêu đề khớp): Dupont & Plummer 1990 tổng quan công
#: thức cỡ mẫu gồm thiết kế GHÉP CẶP kết cục liên tục; Connor 1987 công thức McNemar cho cặp (phương trình 3).
_DUPONT = ("Dupont & Plummer 1990 (cỡ mẫu thiết kế ghép cặp, kết cục liên tục)",
           "Dupont WD, Plummer WD. Control Clin Trials 1990;11(2):116-28", "2161310")
_CONNOR = ("Connor 1987 (cỡ mẫu McNemar, thiết kế ghép cặp)", "Connor RJ. Biometrics 1987;43(1):207-11", "3567305")
#: 06/12/2026 (phần B M1 đánh giá cổng G6 — kịch bản trọn vòng rct_do_lap): bộ tính đo lặp hai nhóm, hiệu độ dốc nhóm ×
#: thời gian (tra PubMed 06/12/2026, tiêu đề khớp; tầng PubMed kiểm rút bài «ok», nền Retraction Watch không có
#: bản ghi).
_HEO_LEON_2010 = ("Heo & Leon 2010 (cỡ mẫu tương tác hai chiều liên quan hiệu độ dốc, mô hình hỗn hợp tuyến tính)",
                  "Heo M, Leon AC. J Biopharm Stat 2010;20(4):787-802", "20496206")
_HEO_LEON_2009 = ("Heo & Leon 2009 (cỡ mẫu tương tác can thiệp × thời gian, thử nghiệm dọc ba tầng)",
                  "Heo M, Leon AC. Stat Med 2009;28(6):1017-27", "19153969")
#: 06/12/2026 (phần B M2 đánh giá cổng G6 — kịch bản trọn vòng thuan_tap_canh_tranh): bộ tính nguy cơ cạnh tranh, SHR
#: Fine–Gray (tra PubMed 06/12/2026, tiêu đề khớp). Latouche 2004 đóng (Wiley) — công thức đọc NGUYÊN DẠNG ở toàn văn
#: Tanaka 2024 (PMC11564069), bài này trích Latouche cho cỡ mẫu kiểu Schoenfeld của hazard dưới phân phối.
_LATOUCHE_2004 = ("Latouche 2004 (cỡ mẫu mô hình hazard dưới phân phối của nguy cơ cạnh tranh)",
                  "Latouche A, Porcher R, Chevret S. Stat Med 2004;23(21):3263-74", "15490425")
_TANAKA_2024 = ("Tanaka 2024 (công thức cỡ mẫu kiểu Schoenfeld cho hazard dưới phân phối, viết lại nguyên dạng)",
                "Tanaka S. J Epidemiol 2024;34(12):595-9", "38910129")
_AUSTIN_2016 = ("Austin 2016 (phân tích sống còn khi có nguy cơ cạnh tranh)",
                "Austin PC, Lee DS, Fine JP. Circulation 2016;133(6):601-9", "26858290")

#: 06/12/2026 (phần B M3 đánh giá cổng G6 — kịch bản trọn vòng thuan_tap_diem_xu_huong): cỡ mẫu khi phân tích bằng trọng
#: số nghịch đảo xác suất điều trị theo điểm xu hướng (tra PubMed 06/12/2026, tiêu đề khớp; Austin 2021 ĐÃ ĐỌC toàn văn
#: PMC9293235; Fleiss 1980 chỉ đọc tóm tắt — toàn văn đóng). Nguồn phương pháp trùng bộ máy G6 `mo_hinh_diem_xu_huong`.
_AUSTIN_2021 = ("Austin 2021 (cỡ mẫu và lực khi dùng trọng số điểm xu hướng IPTW — hệ số phóng đại phương sai)",
                "Austin PC. Stat Med 2021;40(27):6150-63", "34510501")
_FLEISS_1980 = ("Fleiss, Tytun & Ury 1980 (xấp xỉ cỡ mẫu so sánh hai tỷ lệ độc lập, cỡ mẫu không bằng nhau)",
                "Fleiss JL, Tytun A, Ury HK. Biometrics 1980;36(2):343-6", "26625475")
_AUSTIN_STUART_2015 = ("Austin & Stuart 2015 (thực hành tốt khi dùng IPTW — chẩn đoán cân bằng có trọng số)",
                       "Austin PC, Stuart EA. Stat Med 2015;34(28):3661-79", "26238958")
_AUSTIN_2009 = ("Austin 2009 (chẩn đoán cân bằng — hiệu số chuẩn hoá)", "Austin PC. Stat Med 2009;28(25):3083-107",
                "19757444")
_LUNCEFORD_2004 = ("Lunceford & Davidian 2004 (phân tầng và trọng số theo điểm xu hướng — sai số chuẩn)",
                   "Lunceford JK, Davidian M. Stat Med 2004;23(19):2937-60", "15351954")
#: 06/12/2026 (phần B M4 đánh giá cổng G6 — kịch bản trọn vòng rct_nhi_thuc_am): cỡ mẫu so sánh hai tỷ suất nhị thức
#: âm (tra PubMed 06/12/2026, tiêu đề khớp; công thức tái dựng khớp Bảng 1 của bài). Nguồn phương pháp trùng bộ máy G6
#: `mo_hinh_nhi_thuc_am`.
_ZHU_LAKKIS_2014 = ("Zhu & Lakkis 2014 (cỡ mẫu so sánh hai tỷ suất nhị thức âm)",
                    "Zhu H, Lakkis H. Stat Med 2014;33(3):376-87", "24038204")
_KEENE_2007 = ("Keene 2007 (nhị thức âm cho tỷ suất đợt cấp, offset thời gian theo dõi)",
               "Keene ON và cs. Pharm Stat 2007;6(2):89-97", "17230434")
_KEENE_2008 = ("Keene 2008 (phân tích thống kê tỷ suất đợt cấp COPD — nhị thức âm)",
               "Keene ON và cs. Eur Respir J 2008;32(1):17-24", "18591336")
_GARDNER_1995 = ("Gardner 1995 (hồi quy số đếm và tỷ suất: Poisson, Poisson quá phân tán, nhị thức âm)",
                 "Gardner W, Mulvey EP, Shaw EC. Psychol Bull 1995;118(3):392-404", "7501743")
# 06/12/2026 (phần B M5 đánh giá cổng G6 — kịch bản trọn vòng cat_ngang_dong_thuan): đồng thuận hai phương pháp đo
_GRRAS = ("GRRAS 2011", "Kottner J và cs. J Clin Epidemiol 2011;64(1):96-106", "21130355")
_COSMIN_ROB_DO = ("COSMIN Risk of Bias — độ tin cậy và sai số đo",
                  "Mokkink LB và cs. BMC Med Res Methodol 2020;20(1):293", "33267819")
_LU_2016 = ("Lu 2016 (cỡ mẫu đánh giá đồng thuận hai phương pháp đo bằng Bland–Altman)",
            "Lu MJ và cs. Int J Biostat 2016;12(2)", "27838682")
_BLAND_ALTMAN_1986 = ("Bland & Altman 1986 (đánh giá đồng thuận hai phương pháp đo lâm sàng)",
                      "Bland JM, Altman DG. Lancet 1986;1(8476):307-10", "2868172")
_BLAND_ALTMAN_1999 = ("Bland & Altman 1999 (đo đồng thuận trong nghiên cứu so sánh phương pháp — KTC của giới hạn)",
                      "Bland JM, Altman DG. Stat Methods Med Res 1999;8(2):135-60", "10501650")
_KOO_LI_2016 = ("Koo & Li 2016 (chọn và báo cáo hệ số tương quan nội lớp)",
                "Koo TK, Li MY. J Chiropr Med 2016;15(2):155-63", "27330520")
# 15/12/2026 (bác sĩ: «Hãy hoàn chỉnh mọi vấn đề của mọi loại nghiên cứu y khoa») — thử nghiệm ngẫu nhiên thí điểm/khả
# thi. PMID tra PubMed 15/12/2026, tiêu đề khớp; bảng mục CONSORT Pilot đọc toàn văn PMC5076380 (Bảng 2).
_CONSORT_PILOT = ("CONSORT Pilot 2016", "Eldridge SM và cs. BMJ 2016;355:i5239", "27777223")
_THABANE_2010 = ("Thabane 2010 (hướng dẫn nghiên cứu thí điểm)", "Thabane L và cs. BMC Med Res Methodol 2010;10:1",
                 "20053272")
_AVERY_2017 = ("Avery 2017 (tiêu chí chuyển tiếp từ thí điểm sang thử nghiệm chính)",
               "Avery KN và cs. BMJ Open 2017;7(2):e013537", "28213598")
_COCKS_2013 = ("Cocks & Torgerson 2013 (cỡ mẫu thử nghiệm thí điểm theo khoảng tin cậy)",
               "Cocks K, Torgerson DJ. J Clin Epidemiol 2013;66(2):197-201", "23195919")
_TEARE_2014 = ("Teare 2014 (cỡ mẫu thí điểm để ước lượng tham số thiết kế)",
               "Teare MD và cs. Trials 2014;15:264", "24993581")
_LY_DO = ("ly_do", "Vì sao biến thể này hợp câu hỏi đã chốt")

#: Sổ biến thể. `ma_chuoi`: mã chuỗi được phép (mã đầu là mã gợi ý). `muc`: (khoá, nhãn) bắt buộc khai — in nguyên vào
#: SAP §18. `co_mau`: "rieng" (khối phải khai co_mau) · "chuoi" (công thức của mã chuỗi ở G3 áp dụng được) ·
#: "khong_ap_dung" (tổng quan: số nghiên cứu do tìm kiếm quyết định).
BIEN_THE: Dict[str, Dict[str, Any]] = {
    "stepped_wedge": {
        "ten": "thử nghiệm ngẫu nhiên theo cụm bậc thang (stepped-wedge)",
        "ma_chuoi": ("rct",),
        "chuan_bao_cao": (_CONSORT_SW,),
        "danh_gia_sai_lech": ("RoB 2 — biến thể cho thử nghiệm ngẫu nhiên theo cụm",),
        "muc": (("so_cum", "Số cụm và cách chọn cụm"),
                ("lich_chuyen", "Số bước, độ dài mỗi giai đoạn và số cụm chuyển sang can thiệp ở mỗi bước"),
                ("ngau_nhien_thu_tu", "Cách ngẫu nhiên hoá thứ tự chuyển của các cụm"),
                ("kieu_lay_mau", "Cắt ngang lặp lại hay đoàn hệ trong cụm; số người mỗi cụm mỗi giai đoạn"),
                ("tuong_quan", "Hệ số tương quan nội cụm (ICC) và tự tương quan cụm theo thời gian dùng khi tính cỡ "
                               "mẫu, kèm nguồn"),
                ("mo_hinh", "Mô hình phân tích: hiệu ứng thời gian cố định, hiệu ứng ngẫu nhiên của cụm (và cụm × giai "
                            "đoạn nếu có)")),
        "co_mau": "rieng", "nguon_co_mau": (_HUSSEY,),
        # 05/12/2026 (chip «K18 bản thảo áp chuẩn của biến thể», kịch bản rct_buoc_thang): G1 chép nhãn RCT của mã
        # chuỗi ⇒ tóm tắt và §1 bản thảo không nêu thiết kế bậc thang (CONSORT-SW 2018 mục 1b); sổ sàng lọc theo khuôn
        # RCT song song ghi «phân bổ ngẫu nhiên» từng người vào nhóm — sai bản chất bậc thang (ngẫu nhiên hoá thứ tự
        # chuyển của CỤM) và không báo được số người theo điều kiện (mục 13a) — mẫu riêng ở
        # `ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE`.
        "nhan_thiet_ke": "Thử nghiệm ngẫu nhiên theo cụm bậc thang (Stepped-wedge cluster randomised trial)",
        "cau_itt": ("mọi cụm được ngẫu nhiên hoá thứ tự chuyển và mọi người đã tuyển ở các cụm đó, phân tích theo điều "
                    "kiện mà lịch phân bổ ấn định cho cụm ở giai đoạn người đó vào nghiên cứu"),
        "mau_so_do_luong": "stepped_wedge",
        "ban_thao_g7": {"nhan_nhanh_luong": "điều kiện",
                        "cau_phan_bo_luong": "được tuyển theo lịch chuyển đã phân bổ ngẫu nhiên của cụm"},
    },
    # 04/12/2026 — việc (b) của đề xuất nâng cấp: RCT bắt chéo 2×2 có chuẩn báo cáo riêng (CONSORT crossover 2019)
    # và bộ tính (so sánh TRONG người — Julious 2004); khác N-of-1 (nhiều chu kỳ trên MỘT người, suy luận cho từng
    # người).
    "crossover": {
        "ten": "thử nghiệm ngẫu nhiên bắt chéo (crossover)",
        "ma_chuoi": ("rct",),
        "chuan_bao_cao": (_CONSORT_BAT_CHEO,),
        "danh_gia_sai_lech": ("RoB 2 — biến thể cho thử nghiệm bắt chéo",),
        "muc": (("trinh_tu", "Các trình tự can thiệp (vd AB/BA) và tỷ lệ phân bổ người tham gia vào trình tự"),
                ("giai_doan", "Số giai đoạn và độ dài mỗi giai đoạn (gồm thời gian dẫn nhập nếu có)"),
                ("rua_thai", "Thời gian rửa thải giữa hai giai đoạn và căn cứ (thời gian bán thải, thời gian hết "
                             "tác dụng)"),
                ("mang_sang", "Cách xem xét hiệu ứng mang sang (rửa thải đủ dài, không kiểm định mang sang làm "
                              "bước chọn mô hình)"),
                ("mo_hinh", "Mô hình phân tích dựa trên so sánh trong người: hiệu can thiệp, hiệu chỉnh giai đoạn")),
        "co_mau": "rieng", "nguon_co_mau": (_JULIOUS,),
        # 05/12/2026 (chip «K18 bản thảo áp chuẩn của biến thể», kịch bản rct_bat_cheo): G1 chép nhãn của mã chuỗi
        # («Thử nghiệm Ngẫu nhiên Đối chứng (RCT)») ⇒ tóm tắt và §1 bản thảo không nêu thiết kế bắt chéo (CONSORT
        # crossover 2019 mục 1b). Sơ đồ luồng chung của RCT chỉ có hộp theo NHÓM ⇒ chương Kết quả không báo được số
        # người theo từng trình tự và từng giai đoạn (mục 13a, 13b) — mẫu riêng ở `ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE`.
        "nhan_thiet_ke": "Thử nghiệm ngẫu nhiên bắt chéo (Randomised crossover trial)",
        "cau_itt": "mọi người được ngẫu nhiên hoá, phân tích theo trình tự được phân bổ",
        "mau_so_do_luong": "crossover",
        # 24/12/2026 (đọc bản sạch rct_bat_cheo như phản biện): §4 theo effect_type in «t-test hoặc Mann-Whitney;
        # ANCOVA… hiệu chỉnh giá trị nền» — phép so sánh HAI NHÓM ĐỘC LẬP của RCT song song, trong khi G6 chạy so
        # sánh trong người (Hills–Armitage). Kết cục không liên tục: bộ máy chưa có mô hình ⇒ ô chờ thống kê viên,
        # không in phương pháp của hai nhóm độc lập.
        "nguon_phuong_phap": (_HILLS_ARMITAGE,),
        "phuong_phap_sap4": {
            "MD": ("Hồi quy tuyến tính của nửa hiệu số giữa hai giai đoạn (giai đoạn 1 − giai đoạn 2) theo trình tự "
                   "được phân bổ (Hills 1979, PMID 552299): so sánh trong người, hệ số của trình tự là hiệu can thiệp "
                   "đã loại hiệu ứng giai đoạn, kèm KTC 95%; nửa hiệu số chỉ tính được ở người có kết cục của cả hai "
                   "giai đoạn; không dùng kiểm định hiệu ứng mang sang để chọn mô hình"),
            "khac": ("[CẦN THỐNG KÊ VIÊN CHỐT mô hình so sánh TRONG người cho kết cục không liên tục của thử nghiệm "
                     "bắt chéo — không dùng phép so sánh hai nhóm độc lập]"),
        },
        "sap_g4": {  # 25/12/2026: đặc điểm nền chia theo TRÌNH TỰ được phân bổ, kết cục so trong cùng người
            "bang_gia": (
                "**Bảng 1 — Đặc điểm nền theo trình tự được phân bổ:**",
                "| Biến | Trình tự 1 | Trình tự 2 |", "|---|---|---|",
                "| Tuổi (năm) | ___ ± ___ | ___ ± ___ |", "| Giới nữ, n (%) | ___ (_) | ___ (_) |",
                "| [CẦN thêm biến] | | |", "",
                "> Không có cột p: trình tự được phân bổ ngẫu nhiên nên mọi khác biệt ban đầu đều do may rủi.", "",
                "**Bảng 2 — Kết cục chính, so trong cùng người:**",
                "| Kết cục | Điều kiện A | Điều kiện B | Hiệu trong người (95%CI) | p |", "|---|---|---|---|---|",
                "| [CẦN KẾT QUẢ THẬT] | | | | |"),
        },
        "ban_thao_g7": {"nhan_nhanh_luong": "trình tự"},
    },
    "n_of_1": {
        "ten": "thử nghiệm N-of-1 (ngẫu nhiên bắt chéo trên từng người)",
        "ma_chuoi": ("rct",),
        "chuan_bao_cao": (_CENT, _SPENT),
        "danh_gia_sai_lech": ("RoB 2 — biến thể cho thiết kế bắt chéo",),
        "muc": (("so_chu_ky", "Số chu kỳ (cặp giai đoạn) và độ dài mỗi giai đoạn"),
                ("thu_tu_ngau_nhien", "Cách ngẫu nhiên hoá thứ tự can thiệp trong mỗi chu kỳ"),
                ("rua_thai", "Thời gian rửa thải hoặc cách xử lý hiệu ứng mang sang"),
                ("lam_mu", "Làm mù người bệnh và người đánh giá"),
                ("ket_cuc_lap", "Kết cục đo lặp lại: công cụ và tần suất đo"),
                ("mo_hinh", "Phân tích từng người và/hoặc gộp nhiều thử nghiệm N-of-1 (mô hình hỗn hợp hoặc Bayes)")),
        "co_mau": "rieng", "nguon_co_mau": (_JIANG_2025, _SENN_2019),
        # 11/12/2026 (YC-06 — trọn vòng loạt N-of-1): thiếu nhãn ⇒ G1 chép nhãn mã chuỗi «Thử nghiệm Ngẫu nhiên
        # Đối chứng (RCT)» và G2–G10 khai một loạt N-of-1 là RCT song song hai nhóm — CENT 2015 mục 1a đòi tiêu đề
        # nêu «N-of-1». Mọi người nhận CẢ HAI điều trị ⇒ sơ đồ luồng MỘT trục theo chu kỳ
        # (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE`) và hình chính là rừng hiệu B − A TỪNG người + gộp
        # (`ve_bieu_do.DANH_MUC["n_cua_1"]`, CENT mục 17a).
        "nhan_thiet_ke": "Loạt thử nghiệm N-of-1 (Series of N-of-1 trials)",
        "thiet_ke_hinh": "n_cua_1",
        "mau_so_do_luong": "n_of_1",
        # 11/12/2026 (YC-06): Bảng 1 của loạt là đặc điểm nền của MỌI người tham gia (không có nhóm — CONSORT 2025
        # mục 25 với CENT 2015 giữ nguyên mục 15; `tieu_chi_ban_thao._CONSORT_BIEN_THE["n_of_1"]`)
        "ban_thao_g7": {"tieu_de_bang1": "Đặc điểm nền của người tham gia loạt thử nghiệm N-of-1"},
        # Bộ máy G6 `mo_hinh_n_cua_1.py`, họ «n_cua_1» (độc quyền) của hop_dong_sap. Mã chuỗi RCT in §4 theo
        # effect_type (so sánh hai nhóm song song) — không có nhánh cho so sánh trong người qua nhiều chu kỳ ⇒ khai §4
        # riêng. KHÔNG viết «độ nhạy», «Cox», «hazard», «logistic», «hỗn hợp», «ghép cặp» ở §4 (khoá của họ khác).
        "nguon_phuong_phap": (_JIANG_2025, _SENN_2019),
        "phuong_phap_sap4": ("Loạt thử nghiệm N-of-1 (CENT 2015, Vohra 2015, PMID 25976398): mỗi người tham gia nhận "
                             "cả hai điều trị A và B qua k chu kỳ, thứ tự A/B ngẫu nhiên trong từng chu kỳ; kết cục "
                             "của mỗi chu kỳ là hiệu B − A đo cuối hai giai đoạn của chu kỳ đó. Mô hình hai tầng của "
                             "hiệu trong chu kỳ theo Jiang 2025 (PMID 40690192): hiệu ở chu kỳ j của người i bằng hiệu "
                             "riêng τ_i của người đó cộng sai số trong chu kỳ ε_ij, với Var(ε_ij) = 2σ² và τ_i ~ N(T, "
                             "ψ²). Từng người: hiệu trung bình qua các chu kỳ kèm KTC 95% theo t với k − "
                             "1 bậc tự do, phân loại theo vị trí KTC so với 0. Gộp: hiệu trung bình quần thể T ước "
                             "lượng bằng kiểm định t một mẫu trên trung bình từng người (bậc tự do m − 1), KTC 95% "
                             "theo t — ước lượng chính, đúng mô hình đã dùng để tính cỡ mẫu (Senn 2019, PMID "
                             "28882093). "
                             "Thành phần phương sai: σ² từ phương sai trong người gộp, ψ² từ phương sai giữa trung "
                             "bình từng người trừ phần do sai số trong người (cắt ở 0). Mỗi người là đối chứng của "
                             "chính mình — không so sánh giữa các nhóm người"),
        "sap_g4": {
            # §4 «Quần thể»: mã chuỗi RCT in «ITT theo nhóm phân bổ» — loạt N-of-1 không có nhóm; quần thể là người
            # đủ hiệu B − A ở mọi chu kỳ (cùng quy ước của bộ máy và bộ tính G3: mỗi người k chu kỳ)
            "quan_the": ("Mọi người đã bắt đầu chu kỳ đầu tiên và có hiệu B − A ở mọi chu kỳ đã định; người ngừng sớm "
                         "hoặc thiếu lần đo kết cục ở một chu kỳ được báo cáo ở sơ đồ luồng kèm lý do, không điền "
                         "khuyết"),
            # «phân tích chính là complete case» — hop_dong_sap._du_lieu_thieu đọc câu này
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — chỉ người có hiệu B − A ở mọi chu "
                 "kỳ vào ước lượng từng người và ước lượng gộp; người thiếu chu kỳ được báo cáo số lượng và lý do ở sơ "
                 "đồ luồng, không điền khuyết"),
                ("MCAR — thiếu lần đo do lỡ hẹn khám hoặc lỗi đo, không phụ thuộc đáp ứng của người đó với điều trị; "
                 "bàn ở phần hạn chế"),
            ),
            # dòng «Quần thể phân tích CHÍNH» (§4): khuôn RCT suy «ITT — phân tích theo nhóm được phân bổ» từ estimand
            # treatment-policy; loạt N-of-1 không có nhóm (SPENT 2019 mục 20c — quần thể phân tích theo thứ tự đã phân
            # bổ khi không tuân thủ)
            "quan_the_phan_tich": ("Người có hiệu B − A ở mọi chu kỳ đã định, phân tích theo thứ tự đã được phân bổ "
                                   "ngẫu nhiên trong từng chu kỳ bất kể tuân thủ (chiến lược theo chính sách điều trị "
                                   "cho đổi liều hoặc đổi thuốc); phân tích theo đề cương và chỉ hai chu kỳ đầu là "
                                   "phân tích độ nhạy ở §9"),
            "quan_the_chinh": ("Mọi người đủ tiêu chuẩn đã tuyển vào loạt thử nghiệm N-of-1 (mỗi người nhận cả hai "
                               "điều trị, không có nhóm so sánh); đơn vị phân tích là từng người — hiệu B − A của các "
                               "chu kỳ"),
            "trinh_bay": ("hiệu B − A trung bình của từng người kèm KTC 95% theo t (biểu đồ rừng) và hiệu gộp quần thể "
                          "kèm KTC 95% theo t; độ lệch chuẩn tương tác điều trị × người ψ và độ lệch chuẩn trong người "
                          "σ đặt cạnh; không báo p-value đơn độc"),
            # §3: không có nhóm — mô tả toàn mẫu + số chu kỳ hoàn thành (CENT mục 15)
            "mo_ta": ("Mô tả toàn mẫu đặc điểm lúc vào (trung bình ± SD hoặc trung vị [IQR]; tần số và tỷ lệ); số chu "
                      "kỳ hoàn thành của từng người; không có nhóm so sánh — mỗi người nhận cả hai điều trị nên không "
                      "đánh giá tương đồng ban đầu giữa các nhóm"),
            # §5: câu KHÔNG chứa EPV/VIF/EPP — G4-AUTO-04 miễn bằng nhánh đọc đúng câu này
            "da_bien": ("không có mô hình đa biến — loạt N-of-1 so sánh hai điều trị trong cùng người qua các chu kỳ "
                        "(SAP §4), yếu tố không đổi theo thời gian của người đó tự triệt tiêu trong hiệu B − A; không "
                        "hiệu chỉnh hiệp biến, không chọn biến"),
            "bang_gia": (  # 25/12/2026: không có hai nhóm «Can thiệp», «Chứng» để chia cột
                "**Bảng 1 — Đặc điểm người tham gia (mô tả):**",
                "| Biến | Toàn bộ người tham gia |", "|---|---|", "| Tuổi (năm) | ___ ± ___ |",
                "| Giới nữ, n (%) | ___ (_) |", "| [CẦN thêm biến] | |", "",
                "> Không có cột p: mỗi người nhận cả hai điều trị, không có nhóm so sánh. Số người thiếu từng biến "
                "ghi ở chú thích bảng.", "",
                "**Bảng 2 — Hiệu trong người giữa hai điều trị (B − A):**",
                "| Người tham gia | Số chu kỳ hoàn thành | Hiệu B − A (95%CI) |", "|---|---|---|",
                "| [mỗi người một dòng] | [CẦN KẾT QUẢ THẬT] | |", "| Ước lượng chung | [CẦN KẾT QUẢ THẬT] | |",
                "| Độ lệch chuẩn của đáp ứng giữa người (ψ) và sai số trong người (σ) | [CẦN KẾT QUẢ THẬT] | |"),
        },
        "tuong_tac_sap7": ("Không áp dụng — loạt N-of-1 không có mô hình đa biến nên không có số hạng tương tác; khác "
                           "biệt đáp ứng giữa người được mô tả bằng hiệu từng người và độ lệch chuẩn tương tác ψ, "
                           "không có nhóm nhỏ tiền định"),
        "nhieu_g10": ("Không áp dụng theo nghĩa hiệu chỉnh — mỗi người là đối chứng của chính mình và thứ tự A/B ngẫu "
                      "nhiên trong từng chu kỳ nên yếu tố không đổi theo thời gian của người đó không gây nhiễu hiệu B "
                      "− A; xu hướng theo thời gian cân bằng nhờ thứ tự ngẫu nhiên lặp lại qua các chu kỳ; hiệu ứng "
                      "mang sang hạn chế bằng đo cuối giai đoạn, bàn ở phần hạn chế"),
        "de_cuong": {
            "phan_bo": ("thứ tự A/B ngẫu nhiên trong TỪNG chu kỳ của từng người (khối 2: AB hoặc BA), danh sách sinh "
                        "trước bằng phần mềm; mọi người nhận cả hai điều trị"),
            "do_luong": ("kết cục của cả hai điều trị đo bằng cùng một quy trình (Phụ lục C), cùng định nghĩa biến "
                         "(Phụ lục D), ở cuối mỗi giai đoạn của mọi chu kỳ"),
        },
    },
    "scoping_review": {
        "ten": "tổng quan phạm vi (scoping review)",
        "ma_chuoi": ("sr_ma",),
        # 11/12/2026 (YC-06): G1 từng chép nhãn mã chuỗi «Tổng quan Hệ thống / Phân tích gộp» ⇒ gói G2, đề cương thống
        # nhất G10, bản thảo khai sai thiết kế (PRISMA-ScR mục 1 — nhận diện là tổng quan phạm vi)
        "nhan_thiet_ke": "Tổng quan phạm vi (Scoping review)",
        # 11/12/2026 (TQ-10 «A»): JBI 2020 là tài liệu PHƯƠNG PHÁP (cách tiến hành tổng quan phạm vi), không phải bảng
        # mục báo cáo ⇒ «nguon_phuong_phap» như JBI 2015 của tổng quan ô; để ở «chuan_bao_cao» thì K17/K18 coi là
        # chuẩn cơ sở «chưa đo được» mãi mãi. Chuẩn báo cáo là PRISMA-ScR 2018 (đã có tiêu chí theo mục).
        "chuan_bao_cao": (_PRISMA_SCR,),
        "nguon_phuong_phap": (_JBI_SCOPING,),
        "danh_gia_sai_lech": ("Không bắt buộc — PRISMA-ScR để đánh giá phê bình từng nguồn là tuỳ chọn",),
        "muc": (("khung_pcc", "Khung câu hỏi Population–Concept–Context (PCC)"),
                ("dang_ky_de_cuong", "Nơi đăng ký hoặc công bố đề cương (vd Open Science Framework)"),
                ("bieu_mau_trich", "Biểu mẫu lập bản đồ dữ liệu (data charting) và cách thử trước"),
                ("danh_gia_chat_luong", "Có hay không đánh giá chất lượng nguồn, và lý do"),
                ("tong_hop", "Cách tổng hợp và trình bày (bản đồ chứng cứ, bảng, mô tả) — không gộp hiệu ứng")),
        # 11/12/2026 (YC-06, đề cương nộp lượt trọn vòng 4): khung PCC là CÂU HỎI của tổng quan (PRISMA-ScR mục 4 —
        # mục tiêu/câu hỏi nêu dân số, khái niệm, bối cảnh) ⇒ in ở 2.2 «Câu hỏi nghiên cứu»; biểu mẫu lập bản đồ là CÔNG
        # CỤ thu thập (PRISMA-ScR mục 10, PRISMA-P mục 12 — biến cần trích xuất) ⇒ in ở mục «Công cụ và kỹ thuật thu
        # thập số liệu». Khối 4.1 của biến thể bỏ hai mục này để không chép hai lần.
        "muc_tai_cau_hoi": ("khung_pcc",),
        "muc_tai_cong_cu": ("bieu_mau_trich",),
        # danh mục hình G6 riêng (`ve_bieu_do.DANH_MUC["ban_do"]`): sơ đồ luồng + bản đồ chứng cứ, không forest/rob
        "thiet_ke_hinh": "ban_do",
        "co_mau": "khong_ap_dung", "nguon_co_mau": (),
        # 11/12/2026 (YC-06, trọn vòng `sr_ma_tong_quan_pham_vi`): tổng quan phạm vi KHÔNG gộp hiệu ứng ⇒ không có ước
        # lượng nào cần lực thống kê; RIS/TSA (cỡ mẫu của phân tích gộp ở G3 mã chuỗi sr_ma) sai mục đích. G3 nhận lý do
        # này thay cho N (bien_the_thiet_ke.ly_do_khong_co_mau); SAP §4 in phương pháp lập bản đồ (họ «ban_do» của hợp
        # đồng SAP ⇒ G6 chạy `mo_hinh_ban_do`, không chạy metabin).
        # nhiệm vụ hội đồng «tổng quan hệ thống có gộp định lượng» (G5-T2 bảng trích xuất cho phân tích gộp, G6-T2 phân
        # tích gộp) KHÔNG áp dụng — bảng lập bản đồ chính là bộ dữ liệu G5 đã khoá (`khong_gop_dinh_luong`)
        "gop_dinh_luong": False,
        "ly_do_khong_co_mau": ("Không tính cỡ mẫu — tổng quan phạm vi lập bản đồ mọi nguồn đạt tiêu chí và không "
                               "gộp hiệu ứng, nên không có ước lượng nào cần lực thống kê; số nguồn do tìm kiếm có hệ "
                               "thống quyết định (JBI 2020 — Peters 2020, PMID 33038124)"),
        "phuong_phap_sap4": ("Lập bản đồ chứng cứ (evidence mapping) của tổng quan phạm vi theo JBI 2020 (Peters 2020, "
                             "PMID 33038124) và PRISMA-ScR (Tricco 2018, PMID 30178033): mỗi nguồn đạt tiêu chí là một "
                             "đơn vị; đếm số nguồn theo từng nhóm của biến lập bản đồ định trước ở biểu mẫu trích dữ "
                             "liệu, tỷ lệ trên số nguồn có giá trị kèm KTC 95% điểm số Wilson; bảng chéo hai chiều, ô "
                             "không có nguồn là khoảng trống chứng cứ. Không gộp hiệu ứng, không kiểm định giả thuyết"),
        "sap_g4": {
            # §4 «Quần thể»: đơn vị phân tích là NGUỒN; mã chuỗi sr_ma in quần thể theo thử nghiệm của phân tích gộp
            "quan_the": ("Mọi nguồn bằng chứng đạt tiêu chí chọn theo khung PCC (thử nghiệm, nghiên cứu quan sát, tổng "
                         "quan, hướng dẫn thực hành); mỗi nguồn là một đơn vị lập bản đồ"),
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) theo từng biến lập bản đồ — nguồn không báo một mục "
                 "được ghi «không báo cáo» và loại khỏi mẫu số của riêng mục đó, số nguồn thiếu báo kèm bảng; không "
                 "điền khuyết"),
                ("MCAR không giả định — thiếu thông tin phản ánh cách báo cáo của nguồn, được mô tả như một phát "
                 "hiện của tổng quan phạm vi"),
            ),
            "quan_the_chinh": ("Mọi nguồn đạt tiêu chí sau sàng lọc toàn văn; đơn vị phân tích là từng nguồn bằng "
                               "chứng đã lập bản đồ — không có dữ liệu người tham gia"),
            "trinh_bay": ("số nguồn và tỷ lệ theo nhóm kèm KTC 95% Wilson; bản đồ chứng cứ hai chiều có đánh dấu ô "
                          "trống; không báo p-value, không gộp hiệu ứng"),
            "mo_ta": ("Mô tả đặc điểm các nguồn (loại nguồn, năm công bố, khu vực, tài liệu xám) bằng số và tỷ lệ; "
                      "không có người tham gia nên không có bảng đặc điểm người tham gia"),
            "da_bien": ("không có mô hình đa biến — tổng quan phạm vi lập bản đồ mô tả, không ước lượng hiệu ứng (SAP "
                        "§4); không hiệu chỉnh, không chọn biến"),
            "bang_gia": (
                "**Bảng 1 — Đặc điểm các nguồn đưa vào:**",
                "| Đặc điểm | Số nguồn | % |", "|---|---|---|",
                "| Loại nguồn · năm công bố · khu vực · tài liệu xám | [CẦN KẾT QUẢ THẬT] | |", "",
                "**Bảng 2 — Phân bố nguồn theo biến lập bản đồ chính:**",
                "| Nhóm | Số nguồn | % (KTC 95% Wilson) |", "|---|---|---|",
                "| [mỗi nhóm] | [CẦN KẾT QUẢ THẬT] | |", "",
                "**Bảng 3 — Bản đồ chứng cứ hai chiều (ô trống = khoảng trống chứng cứ):**",
                "| | [mỗi nhóm của chiều thứ hai] |", "|---|---|",
                "| [mỗi nhóm của biến chính] | [CẦN KẾT QUẢ THẬT] |"),
            # 11/12/2026 (YC-06, trọn vòng lượt 4): khối §5–§10 khuôn của mã chuỗi sr_ma là khối PHÂN TÍCH GỘP (REML,
            # I²/τ², Egger, GRADE, Q giữa phân nhóm, cố định vs ngẫu nhiên, metafor) — SAP tổng quan phạm vi in nguyên
            # khối đó là khoá một kế hoạch không ai chạy, và G6 phải «chờ làm tay» hai mục §7/§9 không ánh xạ được.
            "tieu_de_5_sr": "### §5 TỔNG HỢP (lập bản đồ chứng cứ — không gộp hiệu ứng)",
            "tong_hop_sr": (
                "- **Thước đo:** số nguồn và tỷ lệ (%) theo nhóm của biến lập bản đồ kèm KTC 95% điểm số Wilson; không "
                "ước lượng hiệu ứng  ",
                "- **Tổng hợp:** bản đồ chứng cứ — bảng tần suất, bảng chéo hai chiều (ô không có nguồn là khoảng "
                "trống chứng cứ) và mô tả tường thuật theo khái niệm của khung PCC (JBI 2020; PRISMA-ScR mục 21)  ",
                "- **Không áp dụng:** gộp hiệu ứng, không đồng nhất (I², τ²), sai lệch công bố và chấm mức chắc chắn "
                "GRADE — tổng quan phạm vi không đánh giá hiệu quả nên không có ước lượng để gộp hay chấm  "),
            "tieu_de_6_sr": "### §6 DỮ LIỆU THIẾU CẤP NGUỒN (không điền khuyết)",
            "do_nhay_sr": (),
            "phan_mem": ("Python 3 qua công cụ phân tích của hệ thống (`tools/phan_tich_thiet_ke_dac_thu.py`, bộ máy "
                         "`mo_hinh_ban_do`) cho đếm nguồn theo nhóm, KTC Wilson và bảng chéo; R ≥ 4.3 (base R, "
                         "`table()`) đếm lại độc lập để kiểm tra chéo; phiên bản thực chạy ghi trong nhật ký phân "
                         "tích"),
        },
        "tuong_tac_sap7": ("Không áp dụng — không kiểm định giả thuyết; phân bố nguồn theo chiều thứ hai được mô tả "
                           "bằng bảng chéo của SAP §4"),
    },
    "umbrella_review": {
        "ten": "tổng quan ô (tổng quan của các tổng quan hệ thống)",
        "ma_chuoi": ("sr_ma",),
        # 10/12/2026 (YC-06, trọn vòng `sr_ma_tong_quan_o`): JBI 2015 là tài liệu PHƯƠNG PHÁP (cách tiến hành tổng
        # quan ô), không phải bảng mục báo cáo ⇒ «nguon_phuong_phap» như JBI của chuỗi ca; để ở «chuan_bao_cao» thì
        # K17/K18 coi là chuẩn cơ sở «chưa đo được» mãi mãi và không tổng quan ô nào qua được. Chuẩn báo cáo là PRIOR
        "chuan_bao_cao": (_PRIOR,),
        "nguon_phuong_phap": (_UMBRELLA,),
        # Mục in ĐÚNG PHẦN đề cương mà PRIOR 2022 chấm (thay vì gom ở 4.1): tiêu chí chọn tổng quan ⇒ 4.3 (mục 5a, 5b,
        # 8b); chồng lấn và đánh giá chất lượng ⇒ phần phân tích qua §18 SAP (mục 9b, 11b, 13, 18b)
        "muc_tieu_chuan_chon": ("tieu_chi_tong_quan",),
        "muc_phan_tich": ("chong_lan", "danh_gia_chat_luong"),
        "danh_gia_sai_lech": ("AMSTAR 2 (PMID 28935701) hoặc ROBIS cho từng tổng quan",),
        "muc": (("tieu_chi_tong_quan", "Tiêu chí chọn tổng quan hệ thống/phân tích gộp đưa vào"),
                ("chong_lan", "Cách xử lý chồng lấn nghiên cứu gốc giữa các tổng quan (vd ma trận trích dẫn, tỷ lệ phủ "
                              "đã hiệu chỉnh)"),
                ("danh_gia_chat_luong", "Công cụ đánh giá chất lượng tổng quan và người đánh giá"),
                ("mau_thuan", "Cách xử lý kết quả mâu thuẫn giữa các tổng quan"),
                ("do_chac_chan", "Cách đánh giá độ chắc chắn chứng cứ (vd GRADE)")),
        "co_mau": "khong_ap_dung", "nguon_co_mau": (),
    },
    "network_meta_analysis": {
        "ten": "phân tích gộp mạng lưới (network meta-analysis)",
        "ma_chuoi": ("sr_ma",),
        # 11/12/2026 (YC-06, trọn vòng `sr_ma_gop_mang_luoi`): PRISMA-NMA mục 1 — nhận diện là tổng quan hệ thống có
        # phân tích gộp mạng lưới; nhãn mã chuỗi «Tổng quan Hệ thống / Phân tích gộp» không nói đó là mạng lưới
        "nhan_thiet_ke": "Tổng quan hệ thống và phân tích gộp mạng lưới (Systematic review with network meta-analysis)",
        # 11/12/2026 (lượt trọn vòng 5, PRISMA-NMA mục 3): bản thảo nêu VÌ SAO cần gộp mạng lưới ở Giới thiệu — G7 chép
        # nguyên `G1.design_rationale` (`run_g7_auto._khoi_tong_quan_bien_the_g7`)
        "ly_do_thiet_ke_tai_gioi_thieu": True,
        "chuan_bao_cao": (_PRISMA_NMA,),
        "danh_gia_sai_lech": ("RoB 2 cho từng thử nghiệm; CINeMA (PMID 32243458) cho độ tin cậy kết quả mạng lưới",),
        "muc": (("mang_luoi", "Các can thiệp (nút), cách gộp nút và sơ đồ mạng lưới dự kiến"),
                ("bac_cau", "Đánh giá giả định bắc cầu (transitivity): các biến điều chỉnh hiệu ứng được so sánh"),
                ("khong_nhat_quan", "Kiểm tra không nhất quán (vd tách nút, mô hình thiết kế × điều trị)"),
                # 11/12/2026: nhãn không nêu «Bayes» như một lựa chọn — K17 PRISMA-NMA 14/16 xét điều kiện «Bayes» trên
                # cả văn bản đề cương, nhãn câu hỏi in kèm lời khai làm đề cương tần suất bị đòi phân phối tiên nghiệm
                ("mo_hinh", "Khung suy luận thống kê của mô hình, hiệu ứng ngẫu nhiên, giả định về không đồng nhất"),
                ("xep_hang", "Xếp hạng can thiệp (P-score — tương đương tần suất của SUCRA) và cách diễn giải thận "
                             "trọng"),
                ("do_chac_chan", "Đánh giá độ tin cậy kết quả bằng CINeMA")),
        # 11/12/2026 (YC-06, đề cương nộp lượt trọn vòng 3): các nút và cách gộp nút là TIÊU CHÍ CHỌN (PRISMA-NMA mục 6
        # — điều trị đủ điều kiện trong mạng lưới, gộp điều trị vào một nút kèm lý do) ⇒ in ở 4.3, không ở 4.1
        "muc_tieu_chuan_chon": ("mang_luoi",),
        "co_mau": "khong_ap_dung", "nguon_co_mau": (),
        "nguon_phuong_phap": (_CINEMA,),
        # danh mục hình G6 riêng (`ve_bieu_do.DANH_MUC["gop_mang_luoi"]`): sơ đồ luồng + hình học mạng lưới + so với
        # tham chiếu + nguy cơ sai lệch; không forest gộp cặp đôi
        "thiet_ke_hinh": "gop_mang_luoi",
        # SAP §4 in phương pháp gộp mạng lưới (họ «gop_mang_luoi» của hợp đồng SAP ⇒ G6 chạy `mo_hinh_gop_mang_luoi`,
        # không chạy metabin cặp đôi). Câu không nêu thử nghiệm nhiều nhánh: bộ máy giả định mỗi nghiên cứu MỘT so sánh
        # độc lập — thử nghiệm nhiều nhánh là mục ngoài phạm vi riêng (`hop_dong_sap.NGOAI_PHAM_VI`).
        "phuong_phap_sap4": ("Phân tích gộp mạng lưới tần suất (network meta-analysis) theo lý thuyết đồ thị — tương "
                             "đương bình phương tối thiểu có trọng số trên các so sánh (Rücker 2012, PMID 26053424): "
                             "mỗi thử nghiệm hai nhánh đóng góp một so sánh (log HR và sai số chuẩn của kết cục "
                             "chính); hiệu ứng ngẫu nhiên với τ² mô men chung cho mạng lưới, ước lượng mọi cặp can "
                             "thiệp từ chứng cứ trực tiếp và gián tiếp, trình bày HR so với can thiệp tham chiếu kèm "
                             "KTC 95%; không nhất quán bằng tách Q theo thiết kế × điều trị (Higgins 2012, PMID "
                             "26062084) và tách nút (Dias 2010, PMID 20213715); xếp hạng bằng P-score (Rücker & "
                             "Schwarzer 2015, PMID 26227148); độ tin cậy từng kết quả theo CINeMA (PMID 32243458)"),

        "sap_g4": {
            "quan_the": ("Mọi thử nghiệm ngẫu nhiên có đối chứng hai nhánh đạt tiêu chí PICO, so sánh hai trong các "
                         "can thiệp của mạng lưới; mỗi thử nghiệm đóng góp một so sánh trực tiếp"),
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) cấp nghiên cứu — thử nghiệm không báo được ước lượng "
                 "hiệu ứng và sai số chuẩn của kết cục chính (kể cả sau khi tính từ KTC hoặc liên hệ tác giả) được ghi "
                 "lại kèm lý do và không đưa vào mạng lưới; không gán đa trị"),
                ("dữ liệu thiếu cấp nghiên cứu được giả định không liên quan kết quả — kiểm bằng phân tích độ nhạy và "
                 "miền sai lệch báo cáo của CINeMA"),
            ),
            "quan_the_chinh": ("Mọi thử nghiệm hai nhánh có log HR và sai số chuẩn của kết cục chính sau sàng lọc toàn "
                               "văn; đơn vị phân tích là so sánh của từng thử nghiệm — không có dữ liệu người tham "
                               "gia"),
            "trinh_bay": ("HR so với can thiệp tham chiếu (hiệu ứng ngẫu nhiên và cố định) kèm KTC 95%, vẽ ở biểu đồ "
                          "rừng; hình học mạng lưới ở sơ đồ mạng; τ², I², Q giữa và trong thiết kế, tách nút kèm p; "
                          "P-score kèm cảnh báo chỉ mang tính mô tả"),
            "mo_ta": ("Mô tả đặc điểm các thử nghiệm đưa vào ở bảng, mỗi thử nghiệm một dòng (cặp can thiệp so sánh, "
                      "cỡ mẫu, thời gian theo dõi, nguy cơ sai lệch RoB 2), và phân bố các biến điều chỉnh hiệu ứng "
                      "theo từng so sánh trực tiếp để đánh giá bắc cầu; không có bảng đặc điểm người tham gia"),
            "da_bien": ("không có mô hình đa biến — mô hình mạng lưới ước lượng hiệu ứng tương đối mọi cặp can thiệp "
                        "từ các so sánh trực tiếp (SAP §4); không hiệu chỉnh hiệp biến, hồi quy gộp mạng lưới không "
                        "định trước"),
            "bang_gia": (
                "**Bảng 1 — Đặc điểm các thử nghiệm đưa vào:**",
                "| Thử nghiệm | Can thiệp 1 | Can thiệp 2 | Cỡ mẫu | Theo dõi | RoB 2 |", "|---|---|---|---|---|---|",
                "| [mỗi thử nghiệm] | [CẦN KẾT QUẢ THẬT] | | | | |", "",
                "**Bảng 2 — So với can thiệp tham chiếu (hiệu ứng ngẫu nhiên):**",
                "| Can thiệp | HR (KTC 95%) | P-score |", "|---|---|---|",
                "| [mỗi can thiệp] | [CẦN KẾT QUẢ THẬT] | |", "",
                "**Bảng 3 — Không đồng nhất và không nhất quán:**",
                "| Đại lượng | Giá trị | p |", "|---|---|---|",
                "| τ², I², Q giữa thiết kế, tách nút | [CẦN KẾT QUẢ THẬT] | |"),
            "tieu_de_5_sr": "### §5 TỔNG HỢP ĐỊNH LƯỢNG — GỘP MẠNG LƯỚI (chứng cứ trực tiếp và gián tiếp)",
            "tong_hop_sr": (
                "- **Thước đo hiệu ứng:** HR của kết cục chính, phân tích trên thang log (log HR và sai số chuẩn của "
                "từng thử nghiệm); trình bày HR và KTC 95%  ",
                "- **Mô hình:** gộp mạng lưới tần suất theo lý thuyết đồ thị (Rücker 2012) — hiệu ứng ngẫu nhiên là "
                "chính, giả định phương sai giữa nghiên cứu như nhau cho mọi so sánh (τ² chung cho mạng lưới, "
                "ước lượng theo mô men); hiệu ứng cố định trình bày song song  ",
                "- **Điều kiện gộp định lượng:** mạng lưới liên thông, có ít nhất ba can thiệp, mọi thử nghiệm báo "
                "được log HR và sai số chuẩn của cùng kết cục, và giả định bắc cầu được chấp nhận; không đạt thì gộp "
                "từng cặp và tổng hợp mô tả theo SWiM  ",
                "- **Bắc cầu (transitivity):** so sánh phân bố các biến điều chỉnh hiệu ứng (tuổi, eGFR, bệnh tim mạch "
                "do xơ vữa nền, thời gian theo dõi) giữa các so sánh trực tiếp trước khi gộp  ",
                # 11/12/2026 (lượt trọn vòng 3 — PRISMA-NMA 14, S1, S2, 16): thử nghiệm nhiều nhánh, độ phù hợp mô
                # hình, hình học mạng lưới và cách xử lý khi có không nhất quán phải là câu của SAP, không chỉ ngầm
                # trong tiêu chí loại
                "- **Thử nghiệm nhiều nhánh:** loại ở tiêu chuẩn chọn — mô hình giả định mỗi thử nghiệm đóng góp một "
                "so sánh độc lập; thử nghiệm ba nhánh trở lên cần mô hình tương quan giữa các so sánh của cùng thử "
                "nghiệm, chưa định trước ở kế hoạch này  ",
                "- **Độ phù hợp mô hình:** Q tổng của mạng lưới (tổng bình phương phần dư có trọng số của mô hình nhất "
                "quán) so với bậc tự do; Q lớn hơn nhiều so với bậc tự do cho thấy mô hình hiệu ứng cố định không phù "
                "hợp và hiệu ứng ngẫu nhiên là phân tích chính  ",
                "- **Hình học mạng lưới:** mô tả hình học mạng lưới bằng đồ thị mạng lưới và bảng số thử nghiệm, số "
                "người theo từng so sánh trực tiếp; xem xét sai lệch liên quan cấu trúc mạng lưới (so sánh chỉ có một "
                "thử nghiệm, can thiệp chỉ nối với mạng lưới qua giả dược)  ",
                "- **Không đồng nhất:** Q trong thiết kế, τ² và I²  ",
                "- **Không nhất quán:** tách Q thành trong thiết kế và giữa thiết kế (Higgins 2012) và tách nút trực "
                "tiếp so với gián tiếp (Dias 2010); nếu phát hiện không nhất quán (p < 0,05) thì kiểm tra lại dữ liệu "
                "trích xuất của các thử nghiệm thuộc so sánh đó, xem xét phân bố biến điều chỉnh hiệu ứng và báo cáo "
                "riêng chứng cứ trực tiếp và gián tiếp, không diễn giải ước lượng mạng lưới của cặp đó như chứng cứ "
                "thống nhất  ",
                "- **Mạng lưới thay thế:** các mạng lưới gồm thử nghiệm còn lại sau mỗi lần loại ở phân tích độ nhạy "
                "(§9); không định trước cấu hình nút thay thế (tách nút theo từng thuốc) vì bảng trích xuất ghi can "
                "thiệp ở mức nhóm thuốc  ",
                "- **Xếp hạng:** P-score (Rücker & Schwarzer 2015) — chỉ mô tả, luôn đọc cùng HR và KTC 95%  ",
                "- **Sai lệch công bố:** biểu đồ phễu và kiểm định Egger cho so sánh có ít nhất 10 thử nghiệm; ít "
                "hơn ⇒ đánh giá trong miền sai lệch báo cáo của CINeMA  ",
                "- **Độ tin cậy của chứng cứ:** CINeMA (Nikolakopoulou 2020) sáu miền cho từng so sánh — sai lệch "
                "trong nghiên cứu, sai lệch báo cáo, tính gián tiếp, độ không chính xác, không đồng nhất, không nhất "
                "quán  "),
            "tieu_de_6_sr": "### §6 DỮ LIỆU THIẾU CẤP NGHIÊN CỨU (không gán đa trị)",
            "do_nhay_sr": ("Loại thử nghiệm nguy cơ sai lệch cao (RoB 2) rồi chạy lại mạng lưới",),
            "phan_mem": ("Python 3 qua công cụ phân tích của hệ thống (`tools/phan_tich_thiet_ke_dac_thu.py`, bộ máy "
                         "`mo_hinh_gop_mang_luoi`) cho gộp mạng lưới, không nhất quán và P-score; R ≥ 4.3 (base R, đại "
                         "số ma trận `solve()`) và SPSS MATRIX tính lại độc lập để kiểm tra chéo; phiên bản thực chạy "
                         "ghi trong nhật ký phân tích"),
        },
        "tuong_tac_sap7": ("Không áp dụng kiểm định tương tác phân nhóm trong mạng lưới — các biến điều chỉnh hiệu ứng "
                           "được xem xét qua đánh giá bắc cầu (SAP §5); hồi quy gộp mạng lưới không định trước"),
    },
    "interrupted_time_series": {
        "ten": "chuỗi thời gian ngắt quãng (interrupted time series)",
        "ma_chuoi": ("cohort", "cross_sectional"),
        "chuan_bao_cao": (),
        "ghi_chu_chuan": "báo cáo theo chuẩn của mã chuỗi (STROBE; RECORD khi dùng dữ liệu thu thập thường quy)",
        "danh_gia_sai_lech": ("ROBINS-I (PMID 27733354) và tiêu chí chuỗi thời gian ngắt quãng của Cochrane EPOC",),
        "muc": (("chuoi_du_lieu", "Nguồn dữ liệu và đơn vị thời gian của chuỗi"),
                ("thoi_diem_can_thiep", "Thời điểm bắt đầu can thiệp và giai đoạn chuyển tiếp (nếu có)"),
                ("mo_hinh", "Hồi quy phân đoạn: thay đổi mức và thay đổi độ dốc sau can thiệp"),
                ("tu_tuong_quan", "Xử lý tự tương quan và tính mùa vụ (vd REML + bậc tự do Satterthwaite — "
                                  "Turner 2021; ARIMA)"),
                ("su_kien_dong_thoi", "Can thiệp hoặc sự kiện đồng thời có thể gây nhiễu và cách xử lý (vd chuỗi đối "
                                      "chứng)")),
        "so_diem": True,
        "co_mau": "rieng", "nguon_co_mau": (_TURNER_ITS, _ITS),
        "nguon_phuong_phap": (_ITS, _TURNER_ITS),
        # 04/12/2026 (kịch bản trọn vòng cohort_its): mã chuỗi cohort in §4 theo effect_type («t-test hoặc
        # Mann-Whitney; ANCOVA…» cho MD) ⇒ họ mô hình của SAP là tuyến tính trong khi G6 chạy hồi quy phân đoạn (họ
        # «its» độc quyền) ⇒ G6-AUTO-09 báo lệch họ. Phân tích chính của ITS không phụ thuộc thước đo hiệu ứng của mã
        # chuỗi ⇒ §4 in dòng này (phuong_phap_sap4).
        "phuong_phap_sap4": ("Hồi quy phân đoạn (segmented regression) của chuỗi thời gian ngắt quãng: thay đổi mức "
                             "(β2) và thay đổi độ dốc (β3) sau can thiệp so với xu hướng trước; sai số tự tương quan "
                             "bậc 1, ước lượng REML, bậc tự do Satterthwaite sàn 2 (Bernal 2017, PMID 27283160; "
                             "Turner 2021, PMID 34454418)"),
        # 04/12/2026 (lượt trọn vòng 3): khuôn §7 luôn in «Kiểm định tương tác: Mô hình với interaction term» — với một
        # chuỗi tổng hợp không có số hạng tương tác nào để kiểm (bộ máy G6 `chuoi_thoi_gian` khớp đúng một chuỗi) ⇒
        # đề cương nộp mang cam kết không thực hiện được và K17 STROBE 7 đòi «biến điều chỉnh tác động».
        "tuong_tac_sap7": ("Không áp dụng — hồi quy phân đoạn trên một chuỗi tổng hợp, mô hình không có số hạng tương "
                           "tác; nhóm nhỏ (nếu có) phân tích bằng chuỗi riêng của từng nhóm, chỉ diễn giải thăm dò"),
        # 05/12/2026 (lượt trọn vòng 4): mã chuỗi «cohort» không có hiệp biến ở ma trận G3 ⇒ đề cương thống nhất G10
        # in «Yếu tố nhiễu: [CẦN BỔ SUNG]» ⇒ G10-AUTO-09 (placeholder) + AUTO-06 REVIEW. Với ITS, nhiễu được kiểm soát
        # bằng THIẾT KẾ — sự thật cấu trúc, như KHONG_NHIEU của chẩn đoán/dự báo trong quyet_dinh_da_chot.
        "nhieu_g10": ("Không hiệu chỉnh hiệp biến cá thể — đơn vị phân tích là điểm thời gian của chuỗi tổng hợp; "
                      "yếu tố thay đổi chậm theo thời gian được kiểm soát bằng xu hướng nền trước can thiệp, sự kiện "
                      "đồng thời và thay đổi cách đo trình bày ở mục sai lệch"),
        # 05/12/2026 (lượt trọn vòng 4): G6 kiểm hình theo danh mục của mã chuỗi cohort ⇒ luôn «thiếu bắt buộc:
        # forest_uoc_luong» (ITS không có ước lượng thô/hiệu chỉnh) và không nhận hình chuỗi thời gian đã vẽ; đề cương
        # thống nhất G10 ghi Hình 2 «Kaplan-Meier/forest plot HR». Bernal 2017 (PMID 27283160): luôn vẽ chuỗi quan sát
        # cùng đường hồi quy phân đoạn và phản thực.
        "sap_g4": {  # 25/12/2026: khuôn thuần tập in hàng «Tuổi», «Giới nữ» trong khi đơn vị là điểm thời gian
            "bang_gia": (
                "**Bảng 1 — Đặc điểm của chuỗi (đơn vị là điểm thời gian):**",
                "| Biến | Trước can thiệp | Sau can thiệp |", "|---|---|---|", "| Số điểm thời gian | ___ | ___ |",
                "| [CẦN thêm biến] | | |", "",
                "> Không có cột p: hai cột là hai giai đoạn của cùng một chuỗi, phép so sánh nằm ở mô hình hồi quy "
                "phân đoạn.", "",
                "**Bảng 2 — Hồi quy phân đoạn:**", "| Tham số | Ước lượng | 95%CI | p |", "|---|---|---|---|",
                "| Xu hướng trước can thiệp (β1) | [CẦN KẾT QUẢ THẬT] | | |",
                "| Thay đổi mức (β2) | [CẦN KẾT QUẢ THẬT] | | |",
                "| Thay đổi độ dốc (β3) | [CẦN KẾT QUẢ THẬT] | | |"),
        },
        "thiet_ke_hinh": "its",
        "hinh_2_g10": ("Biểu đồ chuỗi thời gian ngắt quãng: điểm quan sát, đường hồi quy phân đoạn và đường phản thực",
                       "Trục thời gian theo đơn vị của chuỗi, vạch mốc can thiệp, thay đổi mức và thay đổi độ dốc kèm "
                       "KTC 95% theo SAP."),
        # 05/12/2026 (lượt trọn vòng 5): G1 chép nhãn của MÃ CHUỖI («Nghiên cứu Đoàn hệ (Cohort)») ⇒ bản thảo G7, báo
        # cáo phản biện G8, gói G9/G10 khai sai thiết kế (STROBE 4). Nhãn riêng của biến thể thay nhãn mã chuỗi ở G1.
        "nhan_thiet_ke": "Nghiên cứu chuỗi thời gian ngắt quãng (Interrupted time series)",
        # 05/12/2026 (lượt trọn vòng 5): K18 STROBE 6a «cách theo dõi», 12d «xử lý mất theo dõi» — bản thảo G7 không có
        # câu nào vì khuôn thuần tập nói về theo dõi TỪNG NGƯỜI. Với chuỗi tổng hợp, câu trả lời là sự thật cấu trúc của
        # thiết kế (Bernal 2017, PMID 27283160): theo dõi chuỗi qua từng khoảng đo, không có cá thể để mất theo dõi.
        "ban_thao_g7": {
            "theo_doi": ("chuỗi tổng hợp được theo dõi liên tục theo từng khoảng đo, trước và sau mốc can thiệp, "
                         "từ cùng nguồn dữ liệu với cùng định nghĩa kết cục; không theo dõi từng người tham gia"),
            "mat_theo_doi": ("không áp dụng ở mức cá thể — đơn vị phân tích là điểm thời gian của chuỗi tổng hợp; "
                             "người bệnh ra vào cơ sở chỉ làm đổi mẫu số của từng khoảng đo (trình bày ở mục kiểm "
                             "soát sai lệch), khoảng đo thiếu xử lý theo kế hoạch dữ liệu thiếu của SAP và không bị "
                             "bỏ khỏi chuỗi"),
        },
    },
    "before_after": {
        "ten": "nghiên cứu trước–sau không nhóm chứng (uncontrolled before–after)",
        "ma_chuoi": ("cohort",),
        "chuan_bao_cao": (_TREND,),
        "danh_gia_sai_lech": ("ROBINS-I (PMID 27733354)",),
        "muc": (("ly_do_khong_nhom_chung", "Vì sao không có nhóm chứng đồng thời"),
                ("do_luong", "Kết cục đo trước và sau: cùng công cụ, cùng cách đo, khoảng cách giữa hai lần đo"),
                ("ghep_cap", "Cùng người được đo hai lần (ghép cặp) hay hai mẫu khác nhau"),
                ("xu_huong_nen", "Cách nhận diện xu hướng nền và sự kiện đồng thời"),
                ("hoi_quy_trung_binh", "Cách hạn chế hồi quy về trung bình (vd không chọn người vì giá trị cực đoan, "
                                       "đo nền nhiều lần)")),
        "co_mau": "rieng", "nguon_co_mau": (_DUPONT, _CONNOR),
        # 05/12/2026 (M7 bước 2): mã chuỗi cohort in §4 theo effect_type («t-test hoặc Mann-Whitney…» cho MD, RR cho
        # nhị phân) — phép so sánh HAI NHÓM ĐỘC LẬP, trong khi trước–sau ghép cặp so sánh TRONG người. §4 in phương pháp
        # ghép cặp theo `co_mau.tham_so.ket_cuc` (cùng khoá bộ tính G3 đọc) ⇒ họ «paired» độc quyền của hop_dong_sap;
        # không ghép cặp ⇒ giữ dòng của mã chuỗi.
        "phuong_phap_sap4": {
            "lien_tuc": ("Phép thử t ghép cặp (paired t-test) trên hiệu sau − trước của cùng người: hiệu trung bình, "
                         "KTC 95% theo phân phối t với bậc tự do n − 1, kèm tương quan trước–sau và hiệu số "
                         "chuẩn hoá d_z; kết cục giữ dạng liên tục, không phân nhóm; người thiếu một trong hai lần đo "
                         "không vào phân tích chính"),
            "nhi_phan": ("Hiệu hai tỷ lệ ghép cặp (sau − trước) với KTC 95% Newcombe phương pháp 10 (PMID 9839354); "
                         "kiểm định McNemar tiệm cận không hiệu chỉnh liên tục, McNemar mid-p là phân tích độ nhạy "
                         "(Fagerland 2013, PMID 23848987); người thiếu một trong hai lần đo không vào phân tích "
                         "chính"),
        },
        # 05/12/2026 (M7 bước 3, lượt trọn vòng ts2): các khoá dưới đây có cùng lý do như ITS — mã chuỗi cohort sinh câu
        # của thuần tập HAI NHÓM. Giá trị dạng {"ghep_cap": …, "khong_ghep_cap": …} chọn theo `truoc_sau_ghep_cap`;
        # khoá chỉ có "ghep_cap" ⇒ thiết kế hai mẫu độc lập giữ câu của mã chuỗi (so sánh hai nhóm là đúng với nó).
        # SAP §7 khuôn in «Mô hình với interaction term» — phân tích chính so sánh TRONG người, không có số hạng nào.
        "tuong_tac_sap7": {"ghep_cap": (
            "Không áp dụng — phân tích chính so sánh trong người (trước–sau ghép cặp), mô hình không có số hạng tương "
            "tác; nhóm nhỏ (nếu có) mô tả hiệu sau − trước riêng từng nhóm, chỉ diễn giải thăm dò")},
        # Đề cương thống nhất G10 in «Yếu tố nhiễu: [CẦN BỔ SUNG]» (ma trận G3 không có hiệp biến) ⇒ G10-AUTO-09/06.
        # Ghép cặp: mỗi người là đối chứng của chính mình — sự thật cấu trúc như KHONG_NHIEU của chẩn đoán/dự báo.
        "nhieu_g10": {"ghep_cap": (
            "Không hiệu chỉnh hiệp biến — mỗi người là đối chứng của chính mình nên đặc điểm không đổi theo thời gian "
            "tự triệt tiêu trong hiệu sau − trước; yếu tố thay đổi theo thời gian (xu hướng nền, sự kiện đồng thời, "
            "hồi quy về trung bình) trình bày ở mục kiểm soát sai lệch")},
        # G6 kiểm hình theo danh mục cohort ⇒ luôn «thiếu bắt buộc: forest_uoc_luong» (không có ước lượng thô/hiệu
        # chỉnh) và không vẽ hình nào cho kết cục chính; đề cương G10 ghi Hình 2 «Kaplan-Meier/forest plot HR».
        "thiet_ke_hinh": "truoc_sau",
        "hinh_2_g10": ("Biểu đồ kết cục chính ở lần đo lúc vào và lần đo sau, kèm KTC 95% của từng lần đo",
                       "Cùng quần thể phân tích chính (người đủ hai lần đo); hiệu sau − trước và KTC 95% của nó trình "
                       "bày ở bảng kết quả theo SAP."),
        # G1 chép nhãn của mã chuỗi («Nghiên cứu Đoàn hệ (Cohort)») ⇒ G7–G10 khai sai thiết kế (STROBE 4).
        "nhan_thiet_ke": "Nghiên cứu trước–sau không nhóm chứng (Uncontrolled before–after)",
        # K18 STROBE 6a «cách theo dõi», 12d «xử lý mất theo dõi» — khuôn thuần tập không sinh câu nào cho hai lần đo.
        "ban_thao_g7": {
            "theo_doi": {
                "ghep_cap": ("mỗi người được đo hai lần — lúc vào chương trình và ở mốc theo dõi của đề cương — bằng "
                             "cùng công cụ và cùng quy trình đo"),
                "khong_ghep_cap": ("hai mẫu khác nhau được đo ở hai thời kỳ trước và sau bằng cùng công cụ và cùng quy "
                                   "trình đo; không theo dõi từng người qua hai thời kỳ"),
            },
            "mat_theo_doi": {
                "ghep_cap": ("người thiếu lần đo sau không vào phân tích chính (ca đủ hai lần đo theo SAP); số người "
                             "mất dấu và đặc điểm lúc vào của họ được mô tả, so với người đủ hai lần đo"),
                "khong_ghep_cap": ("không áp dụng — mỗi người chỉ được đo một lần trong một thời kỳ; người thiếu kết "
                                   "cục xử lý theo kế hoạch dữ liệu thiếu của SAP"),
            },
            # 25/12/2026 (STROBE 14c): bài chỉ nói «hai lần đo», không nói cách nhau bao lâu; độ dài chép từ lịch G1
            "thoi_gian_theo_doi": {
                "ghep_cap": ("cố định theo đề cương — mỗi người được đo lúc vào chương trình và ở mốc đánh giá kết "
                             "cục"),
                "khong_ghep_cap": ("không theo dõi từng người — mỗi người chỉ được đo một lần, ở thời kỳ trước hoặc "
                                   "thời kỳ sau"),
            },
        },
        # SAP (lượt trọn vòng ts2): mã chuỗi cohort in §4 «Quần thể: complete case + MI» và §6 «Chiến lược: Multiple
        # Imputation» — trái chính dòng §4 của biến thể («người thiếu một trong hai lần đo không vào phân tích chính»)
        # và trái G6: phân tích đặc thù trước–sau không gán đa trị nên đặc tả độ nhạy «Complete case vs MI» chỉ chạy lại
        # đúng phân tích chính. Ghép cặp: phép so sánh trong người cần CẢ HAI lần đo ⇒ ca đủ là phân tích chính, mất dấu
        # mô tả và bàn như nguồn sai lệch; không hứa gán đa trị. Hai mẫu độc lập ⇒ giữ khuôn của mã chuỗi.
        "sap_g4": {
            # 08/12/2026 (đọc tay đề cương nộp lượt trọn vòng một nhánh — cùng khuôn): §1 in «Nhóm phơi nhiễm vs không
            # phơi nhiễm» của mã chuỗi — thiết kế một nhóm không có nhóm nào; nêu đúng đơn vị phân tích (TREND 10)
            "quan_the_chinh": {
                "ghep_cap": ("Mọi người đủ tiêu chuẩn vào chương trình — một nhóm tự đối chứng, so sánh lần đo sau với "
                             "lần đo lúc vào trên cùng người; đơn vị phân tích là từng người tham gia"),
                "khong_ghep_cap": ("Hai mẫu độc lập: người đủ tiêu chuẩn của thời kỳ trước và của thời kỳ sau khi "
                                   "triển khai can thiệp; đơn vị phân tích là từng người của mỗi mẫu"),
            },
            "quan_the": {"ghep_cap": "Người đủ hai lần đo (ca đủ — phân tích ghép cặp); người thiếu lần đo sau mô tả "
                                     "riêng theo SAP §6"},
            "du_lieu_thieu": {"ghep_cap": (
                # «phân tích chính là complete case» — đúng khuôn bộ đọc hợp đồng SAP (hop_dong_sap._du_lieu_thieu
                # ⇒ complete_case); bản đầu viết «ca đủ … không gán đa trị» bị đọc thành MI (chữ «gán đa trị» trong
                # câu phủ định) và K17 (STROBE 12c, TREND 11) không thấy «dữ liệu thiếu»
                ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — người thiếu một trong hai lần đo "
                 "không vào phân tích ghép cặp, không điền khuyết lần đo thiếu vì phép so sánh trong người cần cả hai "
                 "lần đo thật; báo cáo số người thiếu từng lần đo và so đặc điểm lúc vào của người thiếu lần đo sau "
                 "với người đủ hai lần đo"),
                # phép so ghép cặp ca đủ KHÔNG hiệu chỉnh ⇒ chỉ không lệch khi thiếu hoàn toàn ngẫu nhiên, hoặc ít nhất
                # thiếu không liên quan mức thay đổi; MAR theo đặc điểm lúc vào đã đủ làm lệch (không có hiệp biến để
                # điều kiện hoá) — gọi đúng tên cơ chế (G4-AUTO-05 đòi tên cơ chế, không nhận nhãn khuôn)
                ("MCAR — thiếu lần đo sau không liên quan đến mức thay đổi sau − trước; so đặc điểm lúc vào của người "
                 "thiếu với người đủ hai lần đo để soi vi phạm; thiếu phụ thuộc đặc điểm lúc vào (MAR) hoặc trị số lần "
                 "đo sau (MNAR) làm ước lượng ca đủ có thể lệch — nguồn sai lệch do mất dấu, bàn ở phần hạn chế"))},
            # §3: một nhóm tự đối chứng — không có «nhóm» để so đặc điểm nền; phép so có nghĩa là người thiếu lần đo
            # sau với người đủ hai lần đo (cùng lời hứa của «du_lieu_thieu»)
            # 08/12/2026: nói rõ vì sao không đánh giá tương đồng ban đầu giữa các nhóm (TREND 2004 mục 15) — trước đó
            # K17 chỉ «đạt» nhờ chữ «hiệu chỉnh» trong «không hiệu chỉnh hiệp biến» ở §5 (xanh giả, đã siết tiêu chí)
            "mo_ta": {"ghep_cap": "So sánh đặc điểm lúc vào của người thiếu lần đo sau với người đủ hai lần đo (mô tả "
                                  "nguy cơ sai lệch do mất dấu, không kiểm định ý nghĩa) — một nhóm tự đối chứng nên "
                                  "không có nhóm để đánh giá tương đồng ban đầu giữa các nhóm"},
            # §5: phân tích chính là McNemar / t ghép cặp, không có mô hình hồi quy. Câu KHÔNG chứa chữ EPV/VIF/EPP —
            # G4-AUTO-04 miễn bằng nhánh riêng đọc ĐÚNG câu này ở §5, không bằng việc khớp từ khoá
            "da_bien": {"ghep_cap": "không có mô hình đa biến — phân tích chính so sánh trong người, mỗi người là đối "
                                    "chứng của chính mình nên đặc điểm không đổi theo thời gian đã được loại; không "
                                    "hiệu chỉnh hiệp biến, không chọn biến; nhiễu thay đổi theo thời gian (sự kiện "
                                    "đồng thời) không kiểm soát được, bàn ở phần hạn chế"},
            # 25/12/2026: khuôn thuần tập in «Phơi nhiễm | Không phơi nhiễm | p» cho thiết kế một nhóm, trái với chính
            # §3 và §6 của kế hoạch này (đặt người thiếu lần đo sau cạnh người đủ hai lần đo)
            "bang_gia": {
                "ghep_cap": (
                    "**Bảng 1 — Đặc điểm lúc vào của người tham gia:**",
                    "| Biến | Toàn bộ người tham gia | Đủ hai lần đo | Thiếu lần đo sau |", "|---|---|---|---|",
                    "| Tuổi (năm) | ___ ± ___ | ___ ± ___ | ___ ± ___ |",
                    "| Giới nữ, n (%) | ___ (_) | ___ (_) | ___ (_) |", "| [CẦN thêm biến] | | | |", "",
                    "> Không có cột p: bảng mô tả nguy cơ sai lệch do mất dấu, không kiểm định ý nghĩa. Số người thiếu "
                    "từng biến ghi ở chú thích bảng.", "",
                    "**Bảng 2 — Kết cục chính, so trong cùng người:**",
                    "| Kết cục | Lần đo trước | Lần đo sau | Thay đổi (95%CI) | p |", "|---|---|---|---|---|",
                    "| [CẦN KẾT QUẢ THẬT] | | | | |"),
                "khong_ghep_cap": (
                    "**Bảng 1 — Đặc điểm người tham gia của hai thời kỳ:**",
                    "| Biến | Thời kỳ trước | Thời kỳ sau |", "|---|---|---|",
                    "| Tuổi (năm) | ___ ± ___ | ___ ± ___ |", "| Giới nữ, n (%) | ___ (_) | ___ (_) |",
                    "| [CẦN thêm biến] | | |", "",
                    "> Không có cột p: bảng mô tả người tham gia của hai thời kỳ, không kiểm định ý nghĩa.", "",
                    "**Bảng 2 — Kết cục chính:**",
                    "| Kết cục | Thời kỳ trước | Thời kỳ sau | Hiệu ứng (95%CI) | p |", "|---|---|---|---|---|",
                    "| [CẦN KẾT QUẢ THẬT] | | | | |"),
            },
        },
        # Đề cương nộp (TREND 2004 mục 8 «đơn vị và cách phân bổ»; STROBE 8 «đo lường như nhau»): khuôn thuần tập in
        # «Nhóm phơi nhiễm / Nhóm không phơi nhiễm» — thiết kế một nhóm không có nhóm nào để phân bổ hay so cách đo;
        # điều kiện so sánh là LẦN ĐO (ghép cặp) hoặc THỜI KỲ (hai mẫu). Câu là sự thật cấu trúc của thiết kế.
        "de_cuong": {
            "phan_bo": {
                "ghep_cap": ("không phân bổ — mọi người đủ tiêu chuẩn vào chương trình đều nhận can thiệp; so sánh "
                             "trong người, mỗi người là đối chứng của chính mình (trước–sau ghép cặp)"),
                "khong_ghep_cap": ("không phân bổ — mẫu trước và mẫu sau là hai mẫu khác nhau lấy ở thời kỳ trước và "
                                   "thời kỳ sau khi triển khai can thiệp"),
            },
            "do_luong": {
                "ghep_cap": ("lần đo lúc vào và lần đo sau dùng cùng một phiếu (Phụ lục C), cùng định nghĩa biến "
                             "(Phụ lục D) và cùng quy trình đo"),
                "khong_ghep_cap": ("mẫu trước và mẫu sau được thu thập bằng cùng một phiếu (Phụ lục C), cùng định "
                                   "nghĩa biến (Phụ lục D) và cùng quy trình đo"),
            },
        },
    },
    # 06/12/2026 (phần B M1 đánh giá cổng G6, bác sĩ duyệt phương án (b) 05/12/2026): kết cục ĐO LẶP LẠI ở cùng lịch
    # thời điểm — thiết kế của mã chuỗi giữ nguyên (RCT song song; thuần tập), phân tích chính là mô hình hỗn hợp tuyến
    # tính hệ số chặn ngẫu nhiên trên mọi lần đo (bộ máy G6 `mo_hinh_do_lap.py`, họ «do_lap» của hợp đồng SAP). Khai
    # thành biến thể vì cỡ mẫu (hiệu độ dốc — Heo & Leon 2010) và §4 của SAP không suy được từ thước đo hiệu ứng của mã
    # chuỗi (MD hai mẫu ở một thời điểm bỏ phí các lần đo lặp và tương quan trong người).
    "repeated_measures": {
        "ten": "nghiên cứu có kết cục đo lặp lại (repeated measures — mô hình hỗn hợp)",
        # 25/12/2026: đây là tên phép phân tích, chưa phải tên thiết kế. Bản thảo ghép cụm này sau tên thiết kế của
        # mã chuỗi (`run_g7_auto.ten_thiet_ke_g7`): CONSORT 1a và STROBE 4 đòi nêu đúng tên thiết kế
        "ten_ghep": "kết cục đo lặp lại (mô hình hỗn hợp)",
        "ma_chuoi": ("rct", "cohort"),
        "chuan_bao_cao": (),
        "ghi_chu_chuan": ("báo cáo theo chuẩn của mã chuỗi (CONSORT 2025 cho thử nghiệm ngẫu nhiên; STROBE cho "
                          "thuần tập)"),
        "danh_gia_sai_lech": ({"theo_ma_chuoi": {"rct": "RoB 2 (PMID 31462531)",
                                                 "cohort": "ROBINS-I (PMID 27733354)"}},),
        "muc": (("lich_do", "Số lần đo, thời điểm của từng lần đo và cửa sổ cho phép quanh mỗi thời điểm"),
                ("mo_hinh", "Mô hình đo lặp: hiệu ứng ngẫu nhiên hoặc cấu trúc tương quan, hệ số chính (vd tương tác "
                            "nhóm × thời gian — hiệu độ dốc) và thang thời gian"),
                ("tuong_quan", "Tương quan trong người giữa các lần đo giả định ở cỡ mẫu và nguồn của nó"),
                ("du_lieu_thieu", "Giả định về lần đo thiếu (vd MAR) và cách mô hình dùng mọi lần đo sẵn có")),
        "co_mau": "rieng", "nguon_co_mau": (_HEO_LEON_2010, _HEO_LEON_2009),
        # Mã chuỗi rct/cohort in §4 theo effect_type («t-test hoặc Mann-Whitney; ANCOVA…» cho MD ở một thời điểm) ⇒ họ
        # mô hình của SAP là tuyến tính trong khi G6 chạy mô hình hỗn hợp trên mọi lần đo ⇒ G6-AUTO-09 báo lệch họ.
        # Chữ «mô hình hỗn hợp» là khoá nhận diện họ «do_lap» của hop_dong_sap (HO_SAP).
        "phuong_phap_sap4": ("Mô hình hỗn hợp tuyến tính (linear mixed model) hệ số chặn ngẫu nhiên theo người trên "
                             "MỌI lần đo sẵn có: kết cục ~ nhóm + thời gian + nhóm × thời gian; ước lượng chính là hệ "
                             "số tương tác nhóm × thời gian (hiệu độ dốc giữa hai nhóm, đơn vị kết cục mỗi đơn vị thời "
                             "gian) kèm KTC 95%; REML, bậc tự do Satterthwaite; hợp lệ khi lần đo thiếu là MAR, không "
                             "điền khuyết. Độ nhạy: GEE tương quan trao đổi được, sai số chuẩn vững (Zeger & Liang "
                             "1986, PMID 3719049)"),
        # §7 khuôn in «Kiểm định tương tác: Mô hình với interaction term» — với đo lặp, số hạng nhóm × thời gian LÀ ước
        # lượng chính (§4), không phải phép kiểm điều chỉnh tác động; nhóm nhỏ thêm tương tác ba chiều chỉ thăm dò.
        "tuong_tac_sap7": ("Số hạng nhóm × thời gian là ước lượng CHÍNH (§4), không phải phép kiểm điều chỉnh tác "
                           "động; nhóm nhỏ tiền định (nếu có) đánh giá bằng so sánh ước lượng nhóm × thời gian giữa "
                           "các phân nhóm (tương tác ba chiều nhóm × thời gian × đặc điểm; kiểm định z cho hiệu của "
                           "hai ước lượng độc lập, từ ba phân nhóm dùng Cochran Q), chỉ diễn giải thăm dò (cỡ mẫu cho "
                           "tương tác ba chiều gấp bốn lần — Heo & Leon 2010)"),
        # danh mục hình (ve_bieu_do.DANH_MUC) theo mã chuỗi: luồng CONSORT theo nhóm (rct) / STROBE (thuần tập)
        "thiet_ke_hinh": {"theo_ma_chuoi": {"rct": "do_lap", "cohort": "do_lap_thuan_tap"}},
        "hinh_2_g10": ("Biểu đồ trung bình kết cục theo từng thời điểm đo ở mỗi nhóm, kèm KTC 95%",
                       "Trục hoành là thời điểm đo theo lịch của đề cương; mỗi nhóm một đường; hiệu độ dốc nhóm × thời "
                       "gian và KTC 95% của mô hình hỗn hợp trình bày ở bảng kết quả theo SAP."),
        # K18 CONSORT 6a/STROBE 6a «cách theo dõi», 12d «mất theo dõi»: khuôn của mã chuỗi nói về MỘT lần đo kết cục.
        "ban_thao_g7": {
            "theo_doi": ("mỗi người được đo kết cục lặp lại ở mọi thời điểm theo lịch của đề cương, bằng cùng công "
                         "cụ và cùng quy trình đo, ở cả hai nhóm"),
            "mat_theo_doi": ("người thiếu một hay nhiều lần đo vẫn vào phân tích chính với mọi lần đo sẵn có (mô hình "
                             "hỗn hợp hợp lệ khi lần đo thiếu là MAR), không điền khuyết; số lần đo có được ở từng "
                             "thời điểm và từng nhóm được báo cáo"),
        },
        "sap_g4": {
            # «phân tích chính là … mọi lần đo sẵn có» — hop_dong_sap._du_lieu_thieu đọc câu này; tên cơ chế MAR cho
            # G4-AUTO-05. Câu chiến lược phải tự nêu «dữ liệu thiếu» (SPIRIT 2025 27c chấm CÙNG ĐOẠN với cách xử lý —
            # tiêu đề «Dữ liệu thiếu.» là đoạn riêng; 06/12/2026 trọn vòng rct_do_lap)
            "du_lieu_thieu": (
                ("phân tích chính dùng mọi lần đo sẵn có trong mô hình hỗn hợp (likelihood đầy đủ, không điền "
                 "khuyết) — người có dữ liệu thiếu ở một hay nhiều lần đo vẫn đóng góp các lần đo đã có; báo cáo số "
                 "lần đo có được ở từng thời điểm và từng nhóm"),
                ("MAR — lần đo thiếu chỉ phụ thuộc dữ liệu đã quan sát (các lần đo trước, nhóm); thiếu phụ thuộc chính "
                 "trị số chưa đo (MNAR) làm ước lượng có thể lệch — bàn ở phần hạn chế"),
            ),
            # §5 (06/12/2026, trọn vòng rct_do_lap): mã chuỗi RCT — mô hình hỗn hợp §4 chỉ có nhóm, thời gian, nhóm ×
            # thời gian; ngẫu nhiên hoá cân bằng hiệp biến ⇒ không hiệu chỉnh, không chọn biến (khuôn cũ in «EPV ≈ …
            # / 3 tham số» và «Biến độc lập: nhom, tuoi, gioi» — trái §4). Mã chuỗi thuần tập CẦN hiệu chỉnh nhiễu ⇒
            # không có câu ⇒ giữ khuôn liệt kê biến + EPV/VIF. Câu KHÔNG chứa EPV/VIF/EPP (G4-AUTO-04 đọc trọn câu).
            "da_bien": {"theo_ma_chuoi": {"rct": (
                "không có mô hình đa biến hiệu chỉnh hiệp biến — mô hình hỗn hợp của phân tích chính chỉ gồm nhóm, "
                "thời gian và tương tác nhóm × thời gian (ba hệ số cố định định trước ở §4) cùng hệ số chặn ngẫu nhiên "
                "theo người; phân bổ ngẫu nhiên cân bằng đặc điểm nền nên không hiệu chỉnh hiệp biến, không chọn biến "
                "theo dữ liệu")}},
        },
    },
    "quasi_experimental": {
        "ten": "nghiên cứu can thiệp có nhóm chứng không ngẫu nhiên (quasi-experimental)",
        "ma_chuoi": ("cohort",),
        # 08/12/2026: thiếu nhãn ⇒ G1 chép nhãn mã chuỗi «Nghiên cứu Đoàn hệ (Cohort)» và G3–G10 khai một nghiên cứu
        # CAN THIỆP là thuần tập quan sát (TREND 1 «cách phân bổ can thiệp»; cùng lẽ trước–sau/ITS đã có nhãn)
        "nhan_thiet_ke": "Nghiên cứu can thiệp có nhóm chứng không ngẫu nhiên (Non-randomised controlled study)",
        "chuan_bao_cao": (_TREND,),
        "danh_gia_sai_lech": ("ROBINS-I (PMID 27733354)",),
        "muc": (("phan_nhom", "Cơ chế phân nhóm can thiệp/chứng (không ngẫu nhiên) và đơn vị phân nhóm"),
                ("nhom_chung", "Nhóm chứng: chọn thế nào, đồng thời hay lịch sử"),
                ("nhieu", "Biến nhiễu được đo và căn cứ chọn (vd sơ đồ DAG)"),
                ("hieu_chinh", "Phương pháp hiệu chỉnh (vd điểm xu hướng, khác biệt trong khác biệt) và giả định")),
        "co_mau": "chuoi", "nguon_co_mau": (),
        # 27/12/2026: sơ đồ luồng theo TỪNG nhóm (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE`, TREND 2004 mục 13)
        "mau_so_do_luong": "khong_ngau_nhien",
        # 06/12/2026 (M7, trọn vòng `cohort_quasi`, K18 STROBE 12d/14c): khuôn thuần tập của G7 chỉ nói mất theo dõi và
        # thời gian theo dõi khi phân tích sống còn (kiểm duyệt, người-năm); can thiệp có nhóm chứng đo kết cục ở MỘT
        # mốc cố định ⇒ câu của biến thể. Không có số: số người đo được ở mốc nằm ở sơ đồ luồng, mốc ở lịch đánh giá G1.
        # 08/12/2026 (việc 3, K18 TREND 10 trên bản thảo lượt trọn vòng qs3): SAP §1 khuôn thuần tập in «Nhóm phơi
        # nhiễm vs không phơi nhiễm» — can thiệp có nhóm chứng không ngẫu nhiên có hai nhóm can thiệp/chứng, đơn vị phân
        # tích là từng người (PI khai ở mục «phan_nhom», SAP §18)
        "sap_g4": {
            "quan_the_chinh": ("Người đủ tiêu chuẩn của hai nhóm đồng thời (nhóm nhận can thiệp và nhóm chứng), phân "
                               "nhóm không ngẫu nhiên theo cơ chế khai ở SAP §18; đơn vị phân tích là từng người tham "
                               "gia"),
        },
        "ban_thao_g7": {
            "mat_theo_doi": ("người không đo được kết cục ở mốc đánh giá được xử lý như dữ liệu thiếu theo kế hoạch "
                             "của SAP; tỷ lệ mất dấu và đặc điểm lúc vào của người mất dấu được so giữa nhóm can thiệp "
                             "và nhóm chứng"),
            "thoi_gian_theo_doi": ("cố định theo đề cương và như nhau ở nhóm can thiệp và nhóm chứng — mỗi người được "
                                   "theo dõi từ lúc vào nghiên cứu tới mốc đánh giá kết cục"),
        },
    },
    "single_arm": {
        "ten": "thử nghiệm can thiệp một nhánh (single-arm)",
        "ma_chuoi": ("cohort",),
        # 08/12/2026 (đề cương G10 lượt mn10 ghi «Nghiên cứu Đoàn hệ (Cohort)» ở 5 chỗ): thử nghiệm can thiệp một nhánh
        # không phải thuần tập quan sát — nhãn riêng để G1 → G3–G10 khai đúng thiết kế
        "nhan_thiet_ke": "Thử nghiệm can thiệp một nhánh (Single-arm trial)",
        "chuan_bao_cao": (_TREND,),
        "danh_gia_sai_lech": ("Khi so với nhóm chứng ngoài/lịch sử: ROBINS-I (PMID 27733354)",),
        "muc": (("ly_do_mot_nhanh", "Vì sao thử nghiệm một nhánh, không có nhóm chứng"),
                ("nguong_dap_ung", "Tỷ lệ đáp ứng không chấp nhận (p0) và mong muốn (p1), kèm nguồn"),
                ("so_sanh_ngoai", "Đối chiếu với nhóm chứng ngoài/lịch sử (nếu có) và nguồn"),
                # 08/12/2026 (lượt trọn vòng single_arm, TREND 2004 mục 8 «biện pháp giảm sai lệch do không ngẫu nhiên
                # hoá»): sổ thiếu mục này nên đề cương một nhánh không bao giờ nói được cách hạn chế chọn người và so
                # sánh với ngưỡng ngoài — biến thể có nhóm chứng (quasi) đã có «hieu_chinh»
                ("giam_sai_lech", "Biện pháp giảm sai lệch do không phân bổ ngẫu nhiên và không có nhóm chứng"),
                ("quy_tac_dung", "Quy tắc dừng sớm (vd dừng vì vô ích sau giai đoạn 1)"),
                ("an_toan", "Theo dõi và báo cáo biến cố bất lợi (AE/SAE)")),
        "co_mau": "rieng", "nguon_co_mau": (_SIMON,),
        # 08/12/2026: hình và sơ đồ luồng riêng (`ve_bieu_do.DANH_MUC["mot_nhanh"]`, `MAU_SO_DO_LUONG_BIEN_THE`) —
        # mất dấu tính là không đáp ứng và vẫn phân tích (ITT), không có forest thô/hiệu chỉnh của thuần tập
        "thiet_ke_hinh": "mot_nhanh",
        "mau_so_do_luong": "mot_nhanh",
        # 08/12/2026 (việc 3, K18 STROBE 12d trên bản thảo lượt trọn vòng): khuôn thuần tập của G7 chỉ nói mất theo dõi
        # khi phân tích sống còn; một nhánh tính người mất dấu là không đáp ứng (quy ước ITT của thiết kế Simon — cùng
        # câu SAP §4 «Quần thể» và §6 của biến thể). Không có số: số người mất dấu nằm ở sơ đồ luồng.
        "ban_thao_g7": {
            # Mệnh đề ĐẦU tự nêu cách xử lý mất theo dõi (lượt mn8: câu cũ viết «người mất dấu hoặc không đánh giá được
            # kết cục…» — chữ «mất theo dõi» chỉ ở nhãn, và «không đánh giá» sát lần khớp làm luật dùng chung
            # `khong_cung_cap_thong_tin` bỏ cả mệnh đề ⇒ 12d thiếu). Nghĩa giữ nguyên SAP §4/§6 của biến thể.
            "mat_theo_doi": ("người mất theo dõi (mất dấu) được tính là không đáp ứng theo định nghĩa kết cục và vẫn ở "
                             "trong mẫu số (theo ý định điều trị), cũng như người có kết cục không xác định được ở mốc "
                             "đánh giá; không điền khuyết; số người mất theo dõi và lý do được báo cáo ở sơ đồ luồng; "
                             "phân tích độ nhạy chỉ trên người có kết cục xác định được ở mốc đánh giá"),
            "thoi_gian_theo_doi": ("cố định theo đề cương — mỗi người được theo dõi từ lúc vào chương trình tới mốc "
                                   "đánh giá kết cục"),
        },
        # 08/12/2026 (việc 3 — kịch bản trọn vòng single_arm): phân tích chính là tỷ lệ đáp ứng so với ngưỡng p0 theo
        # thiết kế Simon — bộ máy G6 `mo_hinh_mot_nhanh.py`, họ «mot_nhanh» (độc quyền) của hop_dong_sap. Mã chuỗi thuần
        # tập in §4 theo effect_type (RR/OR hai nhóm) — không có nhánh cho một nhánh ⇒ khai §4 riêng. KHÔNG viết «độ
        # nhạy», «Cox», «logistic», «hỗn hợp», «ba giai đoạn», «Wilson» ở §4 (khoá của họ khác/ngoài phạm vi).
        "nguon_phuong_phap": (_SIMON, _KOYAMA),
        "phuong_phap_sap4": ("Thử nghiệm một nhánh theo thiết kế hai giai đoạn tối ưu Simon (Simon 1989, PMID "
                             "2702835): kết cục chính là tỷ lệ đáp ứng; giai đoạn 1 tuyển n1 người và dừng vì không "
                             "hiệu quả khi số đáp ứng ≤ r1; qua giai đoạn 1 thì tuyển đủ n người và bác bỏ H0: π ≤ p0 "
                             "khi tổng số đáp ứng > r (n1, r1, n, r và p0 khai ở SAP §18 và đề cương). Suy luận sau "
                             "thiết kế theo Koyama & Chen 2008 (PMID 17960777): giá trị p một phía theo thứ tự giai "
                             "đoạn, KTC 90% hai phía (nhất quán với kiểm định một phía α = 0,05) và ước lượng không "
                             "chệch trung vị của tỷ lệ đáp ứng, tính trên cỡ mẫu thực tế; báo kèm tỷ lệ thô với KTC "
                             "95% chính xác Clopper–Pearson. Không có nhóm chứng đồng thời — không so sánh giữa các "
                             "nhóm"),
        "sap_g4": {
            # §4 «Quần thể»: mã chuỗi cohort in «complete case + MI» — trái §6 của biến thể (không điền khuyết) ⇒ khai
            # quần thể theo quy ước ITT của thiết kế Simon
            "quan_the": ("Mọi người đã tuyển (theo ý định điều trị) — người mất dấu hoặc không đánh giá được kết cục "
                         "tính là không đáp ứng theo định nghĩa kết cục; không điền khuyết; độ nhạy chỉ trên người "
                         "đánh giá được kết cục theo SAP §9"),
            # «phân tích chính là complete case» — hop_dong_sap._du_lieu_thieu đọc câu này; bộ máy chạy trên người có
            # giá trị kết cục (mất dấu đã mã «không đáp ứng» theo định nghĩa kết cục — quy ước ITT của thiết kế Simon)
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — người mất dấu hoặc không đánh giá "
                 "được kết cục đã được mã là không đáp ứng theo định nghĩa kết cục (Phụ lục D), nên thiếu chỉ còn do "
                 "lỗi nhập liệu; báo cáo số người thiếu và lý do, không điền khuyết"),
                ("MCAR cho phần thiếu do lỗi nhập liệu; người mất dấu được tính là không đáp ứng — quy ước thận trọng "
                 "có thể đánh giá thấp tỷ lệ đáp ứng thật khi người mất dấu có đáp ứng, bàn ở phần hạn chế"),
            ),
            # 08/12/2026 (lượt trọn vòng 4, đọc tay): §1 khuôn thuần tập in «Nhóm phơi nhiễm vs không phơi nhiễm» —
            # thử nghiệm một nhánh không có nhóm nào; nêu đúng đơn vị phân tích (TREND 2004 mục 10)
            "quan_the_chinh": ("Mọi người đủ tiêu chuẩn đã tuyển vào thử nghiệm (một nhánh, không có nhóm so sánh); "
                               "đơn vị phân tích là từng người tham gia"),
            # 08/12/2026 (việc 3, đọc bản thảo lượt trọn vòng mn7): SAP §12 khuôn in «Alpha (two-sided)» theo
            # hypothesis_type (chỉ non_inferiority là một phía) trong khi thiết kế Simon kiểm định MỘT phía H0: π ≤ p0
            # với α một phía (Simon 1989; bộ tính G3 `co_mau_bien_the.simon_hai_giai_doan`; §4/§18 cùng SAP) ⇒ bản thảo
            # G7 in «α = 0,05 (hai phía)» trái thiết kế. Khai số phía của chính thiết kế.
            "alpha_phia": "one-sided",
            # §4 «Trình bày»: khuôn in «ước lượng + 95%CI» — suy luận chính theo thiết kế dùng KTC 90% hai phía
            "trinh_bay": ("ước lượng không chệch trung vị kèm KTC 90% hai phía và giá trị p một phía theo thứ tự giai "
                          "đoạn (theo thiết kế); tỷ lệ thô kèm KTC 95% Clopper–Pearson để so với y văn; không báo "
                          "p-value đơn độc"),
            # §3: một nhánh — không có nhóm để so đặc điểm nền (TREND 2004 mục 15 nêu lý do, không «đạt» suông)
            "mo_ta": ("Mô tả toàn mẫu đặc điểm lúc vào (trung bình ± SD hoặc trung vị [IQR]; tần số và tỷ lệ); số "
                      "người tuyển và số đáp ứng theo từng giai đoạn; không có nhóm so sánh — kết cục chính so với "
                      "ngưỡng p0 định trước ở SAP §4; không có nhóm đồng thời nên không đánh giá tương đồng ban đầu "
                      "giữa các nhóm — đặc điểm lúc vào của toàn mẫu được đặt cạnh quần thể làm căn cứ ngưỡng p0 để "
                      "xét khả năng khái quát"),
            # §5: câu KHÔNG chứa EPV/VIF/EPP — G4-AUTO-04 miễn bằng nhánh đọc đúng câu này
            "da_bien": ("không có mô hình đa biến — thử nghiệm một nhánh ước lượng tỷ lệ đáp ứng so với ngưỡng p0 định "
                        "trước (SAP §4), không có nhóm so sánh nên không ước lượng hiệu ứng cần hiệu chỉnh; không hiệu "
                        "chỉnh hiệp biến, không chọn biến"),
            # 25/12/2026: khuôn thuần tập in cột «Phơi nhiễm», «Không phơi nhiễm» — thử nghiệm một nhánh không có
            "bang_gia": (
                "**Bảng 1 — Đặc điểm người tham gia lúc vào, theo giai đoạn tuyển:**",
                "| Biến | Giai đoạn 1 | Giai đoạn 2 | Toàn bộ người tham gia |", "|---|---|---|---|",
                "| Tuổi (năm) | ___ ± ___ | ___ ± ___ | ___ ± ___ |",
                "| Giới nữ, n (%) | ___ (_) | ___ (_) | ___ (_) |", "| [CẦN thêm biến] | | | |", "",
                "> Không có cột p: không có nhóm so sánh. Dừng sau giai đoạn 1 thì bảng chỉ còn một cột. Số người "
                "thiếu từng biến ghi ở chú thích bảng.", "",
                "**Bảng 2 — Kết cục chính (tỷ lệ đáp ứng so với ngưỡng định trước):**",
                "| Số người phân tích | Số người đáp ứng | Tỷ lệ thô (95%CI) | Ước lượng không chệch trung vị (90%CI) "
                "| p một phía |", "|---|---|---|---|---|", "| [CẦN KẾT QUẢ THẬT] | | | | |"),
        },
        # SAP §7 khuôn in «Kiểm định tương tác: Mô hình với interaction term» — một nhánh không có mô hình, không có
        # nhóm nhỏ tiền định (08/12/2026, lượt trọn vòng 4 đọc tay)
        "tuong_tac_sap7": ("Không áp dụng — thử nghiệm một nhánh không có nhóm so sánh và không có mô hình đa biến nên "
                           "không có số hạng tương tác; không có nhóm nhỏ tiền định"),
        # G10 «Yếu tố nhiễu»: một nhánh không có nhóm so sánh nên không có ước lượng tác động để hiệu chỉnh — sự thật
        # cấu trúc (lượt mn5 đọc tay: bỏ khái niệm «phơi nhiễm» của mã chuỗi thuần tập)
        "nhieu_g10": ("Không áp dụng — thử nghiệm một nhánh không có nhóm so sánh nên không ước lượng tác động của can "
                      "thiệp so với nhóm khác và không có biến nhiễu để đưa vào mô hình; tỷ lệ đáp ứng được so với "
                      "ngưỡng p0 định trước. Chọn người và xu hướng chung theo thời gian không kiểm soát được bằng "
                      "thiết kế, bàn ở phần hạn chế"),
        # Đề cương nộp (TREND 8; STROBE 8): một nhánh không phân bổ, không có nhóm để so cách đo
        "de_cuong": {
            "phan_bo": ("không phân bổ — mọi người đủ tiêu chuẩn được tuyển liên tiếp đều nhận can thiệp (thử nghiệm "
                        "một nhánh); giai đoạn 1 và giai đoạn 2 tuyển nối tiếp theo thiết kế hai giai đoạn"),
            "do_luong": ("kết cục đáp ứng của mọi người đo bằng cùng một phiếu (Phụ lục C), cùng định nghĩa biến (Phụ "
                         "lục D) và cùng quy trình đo ở hai giai đoạn"),
        },
    },
    # 15/12/2026 — thử nghiệm ngẫu nhiên THÍ ĐIỂM/KHẢ THI trước một thử nghiệm xác định tương lai (CONSORT Pilot 2016):
    # mục tiêu là các chỉ số khả thi, KHÔNG kiểm định giả thuyết hiệu quả ⇒ cỡ mẫu theo độ chính xác (KTC Wilson) chứ
    # không theo lực; tiêu chí chuyển tiếp ba mức ấn định trước (Avery 2017).
    "pilot_feasibility": {
        "ten": "thử nghiệm ngẫu nhiên thí điểm/khả thi (pilot/feasibility RCT)",
        "ma_chuoi": ("rct",),
        "nhan_thiet_ke": "Thử nghiệm ngẫu nhiên thí điểm/khả thi (Randomised pilot and feasibility trial)",
        "chuan_bao_cao": (_CONSORT_PILOT,),
        "danh_gia_sai_lech": ("RoB 2 cho phần so sánh mô tả giữa nhóm (Sterne 2019, PMID 31462531) — mục tiêu chính "
                              "là khả thi, không suy luận hiệu quả",),
        "muc": (("ly_do_thi_diem", "Vì sao cần thí điểm trước thử nghiệm xác định — những bất định về khả thi cần trả "
                                   "lời"),
                ("muc_tieu_kha_thi", "Các mục tiêu khả thi và chỉ số đo từng mục tiêu (tuyển, giữ chân, tuân thủ, đầy "
                                     "đủ dữ liệu, chấp nhận)"),
                ("tieu_chi_chuyen_tiep", "Tiêu chí chuyển tiếp ấn định trước: ngưỡng tiến hành · tiến hành có sửa "
                                         "đổi · không tiến hành thử nghiệm xác định"),
                ("khong_kiem_dinh_hieu_qua", "Cam kết không kiểm định giả thuyết hiệu quả; kết cục lâm sàng chỉ mô tả "
                                            "kèm KTC để ước lượng tham số cho thử nghiệm xác định"),
                ("thu_nghiem_xac_dinh", "Thử nghiệm xác định dự kiến: câu hỏi, kết cục chính và tham số cỡ mẫu cần "
                                        "ước lượng từ thí điểm")),
        "co_mau": "rieng", "nguon_co_mau": (_COCKS_2013, _TEARE_2014, _NEWCOMBE_1998),
        "nguon_phuong_phap": (_THABANE_2010, _AVERY_2017),
        # 15/12/2026: sơ đồ luồng riêng (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["thi_diem"]`) — người không nhận can thiệp
        # hay mất theo dõi vẫn ở mẫu số chỉ số khả thi (hộp «ghi_nhan»), không trừ khỏi luồng như khuôn RCT chung
        "mau_so_do_luong": "thi_diem",
        # SAP §4 riêng: mã chuỗi RCT in §4 theo effect_type (hiệu nguy cơ/RR hai nhóm, kiểm định giả thuyết) — trái mục
        # tiêu thí điểm (CONSORT Pilot 2016 mục 12a: phương pháp cho mục tiêu khả thi; Thabane 2010: không kiểm định
        # hiệu quả). Họ «proportion» của hop_dong_sap — bộ máy G6 tham số `ty_le` (KTC score Wilson). KHÔNG viết
        # «Newcombe», «hiệu nguy cơ», «độ nhạy», «logistic», «binomial», «t-test» ở §4 (khoá của họ khác).
        "phuong_phap_sap4": ("Thử nghiệm ngẫu nhiên thí điểm/khả thi (CONSORT Pilot 2016, PMID 27777223): phân tích "
                             "chính là ước lượng tỷ lệ của từng chỉ số khả thi (giữ chân, tuân thủ can thiệp, đủ dữ "
                             "liệu kết cục) kèm KTC 95% score Wilson, mẫu số khai riêng cho từng chỉ số; mỗi ước "
                             "lượng được đặt cạnh tiêu chí chuyển tiếp ba mức ấn định trước (tiến hành · tiến hành có"
                             " sửa đổi · không tiến hành; Avery 2017, PMID 28213598). Kết cục lâm sàng chỉ được mô tả"
                             " theo từng nhóm phân bổ bằng tỷ lệ kèm KTC 95% Wilson để ước lượng tham số cho thử "
                             "nghiệm xác định; không kiểm định giả thuyết hiệu quả và không báo giá trị p so sánh "
                             "giữa nhóm (Thabane 2010, PMID 20053272)"),
        "sap_g4": {
            # §4 «Quần thể»: mỗi chỉ số khả thi có mẫu số riêng (CONSORT Pilot mục 16 — số người trong mẫu số của
            # từng phân tích theo mục tiêu)
            "quan_the": ("Mẫu số theo từng chỉ số khả thi: giữ chân tính trên mọi người được ngẫu nhiên hoá (theo nhóm "
                         "phân bổ); tuân thủ can thiệp tính trên người nhóm can thiệp còn ở lại; đủ dữ liệu kết cục "
                         "tính trên người còn ở lại; kết cục lâm sàng mô tả trên người đủ dữ liệu, theo nhóm phân bổ"),
            # «phân tích chính là complete case» — hop_dong_sap._du_lieu_thieu đọc câu này
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — người rút khỏi nghiên cứu hoặc mất "
                 "liên lạc là dữ liệu của chính chỉ số giữ chân (mẫu số là mọi người được ngẫu nhiên hoá), thiếu kết "
                 "cục là dữ liệu của chỉ số đủ dữ liệu; không điền khuyết vì mức thiếu là điều thí điểm cần ước lượng"),
                ("chỉ số khả thi không cần giả định cơ chế thiếu — mức thiếu và lý do thiếu chính là kết quả được "
                 "báo cáo; kết cục lâm sàng mô tả trên người đủ dữ liệu giả định MCAR (ca đầy đủ chỉ không lệch khi "
                 "thiếu hoàn toàn ngẫu nhiên); nếu thiếu phụ thuộc nhóm hay giá trị đo (MAR/MNAR) thì ước lượng có "
                 "thể lệch — bàn ở phần hạn chế"),
            ),
            # dòng «Quần thể phân tích CHÍNH» (§4) — 15/12/2026 (giả lập rct_thi_diem: ô [CẦN] hỏi lại estimand
            # G1 đã chốt): khuôn RCT chỉ suy «ITT» từ chiến lược treatment-policy; thí điểm coi rút lui/mất liên lạc
            # là sự kiện của chính chỉ số giữ chân ⇒ quần thể theo TỪNG chỉ số khả thi (CONSORT Pilot 2016 mục 12a, 16)
            # 26/12/2026 (đọc bài giả lập): câu cũ lấy mọi người được ngẫu nhiên hoá làm mẫu số chung, trái với
            # «quan_the» ngay trên (tuân thủ, đủ dữ liệu tính trên người còn ở lại) ⇒ SAP nói một mẫu số, bảng kết quả
            # dùng mẫu số khác
            "quan_the_phan_tich": ("Mọi người được ngẫu nhiên hoá, theo nhóm được phân bổ, là mẫu số của tỷ lệ giữ "
                                   "chân; tuân thủ can thiệp tính trên người nhóm can thiệp còn ở lại, đủ dữ liệu kết "
                                   "cục tính trên người còn ở lại; rút khỏi nghiên cứu hoặc mất "
                                   "liên lạc trước mốc cuối là sự kiện của chính chỉ số giữ chân, không điền khuyết; "
                                   "không có phân tích theo đề cương vì thí điểm không ước lượng hiệu quả"),
            "quan_the_chinh": ("Người được ngẫu nhiên hoá 1:1 vào nhóm can thiệp hoặc nhóm chứng; đơn vị phân tích là"
                               " từng người tham gia; chỉ số khả thi ước lượng trên toàn mẫu và theo nhóm khi phù hợp"),
            "trinh_bay": ("tỷ lệ của từng chỉ số khả thi kèm KTC 95% score Wilson và mẫu số, đặt cạnh ngưỡng tiêu chí"
                          " chuyển tiếp; kết cục lâm sàng: tỷ lệ theo từng nhóm kèm KTC 95% Wilson; không báo p-value"),
            # §5: câu KHÔNG chứa EPV/VIF/EPP — G4-AUTO-04 miễn bằng nhánh đọc đúng câu này
            "da_bien": ("không có mô hình đa biến — thí điểm ước lượng chỉ số khả thi và mô tả kết cục theo nhóm, "
                        "không ước lượng hiệu ứng can thiệp cần hiệu chỉnh; không hiệu chỉnh hiệp biến, không chọn "
                        "biến"),
        },
        # 15/12/2026 (giả lập rct_thi_diem): thí điểm nêu MỤC TIÊU/câu hỏi khả thi thay giả thuyết (CONSORT Pilot 2016
        # mục 2b) — đề cương nộp Hội đồng từng gọi thử nghiệm ngẫu nhiên là «nghiên cứu mô tả», đề cương thống nhất G10
        # để ô [CẦN] «Giả thuyết» (G10-AUTO-09 chặn gói)
        "cau_gia_thuyet": ("thử nghiệm ngẫu nhiên thí điểm/khả thi, không kiểm định giả thuyết hiệu quả — mục tiêu và "
                           "câu hỏi khả thi thay cho giả thuyết (CONSORT Pilot 2016 mục 2b); mục tiêu là ước lượng các "
                           "chỉ số khả thi với độ chính xác định trước để quyết định có tiến hành thử nghiệm xác định "
                           "theo tiêu chí chuyển tiếp ấn định trước"),
        "tuong_tac_sap7": ("Không áp dụng — thí điểm không có mô hình đa biến nên không có số hạng tương tác; không "
                           "có nhóm nhỏ tiền định (CONSORT Pilot 2016 mục 12b không áp dụng)"),
        "nhieu_g10": ("Không áp dụng theo nghĩa hiệu chỉnh — phân bổ ngẫu nhiên cân bằng yếu tố nhiễu giữa hai nhóm "
                      "và thí điểm không ước lượng hiệu quả can thiệp; chỉ số khả thi là tỷ lệ mô tả nên không có "
                      "biến nhiễu để đưa vào mô hình; mất cân bằng ngẫu nhiên do cỡ mẫu nhỏ bàn ở phần hạn chế"),
    },
    "case_series": {
        "ten": "chuỗi ca (case series)",
        "ma_chuoi": ("cross_sectional",),
        # 08/12/2026 (trọn vòng `cross_sectional_chuoi_ca`): thiếu nhãn ⇒ G1 chép nhãn mã chuỗi «Nghiên cứu Cắt ngang Mô
        # tả (Cross-sectional / Prevalence)» và G2 (hồ sơ đạo đức, bản đăng ký), G3, G4, G8, G9 khai một chuỗi ca theo
        # dõi tới tuần 12 là khảo sát tỷ lệ hiện mắc tại một thời điểm — cùng lẽ trước–sau/ITS/một nhánh
        "nhan_thiet_ke": "Nghiên cứu chuỗi ca (Case series)",
        "chuan_bao_cao": (),
        "ghi_chu_chuan": "báo cáo theo phần áp dụng của chuẩn mã chuỗi (STROBE); đánh giá phương pháp theo JBI",
        "danh_gia_sai_lech": ("Bảng kiểm JBI cho chuỗi ca (PMID 33038125)",),
        "muc": (("dinh_nghia_ca", "Định nghĩa ca và tiêu chí chẩn đoán"),
                ("tuyen_lien_tiep", "Tuyển ca liên tiếp và đầy đủ hay chọn lọc; giai đoạn tuyển"),
                ("thong_tin_ca", "Thông tin nhân khẩu học và lâm sàng ghi cho mỗi ca"),
                ("theo_doi", "Kết cục, thời gian theo dõi và cách xác định")),
        "co_mau": "rieng", "nguon_co_mau": (_ROTHMAN_2018, _NEWCOMBE_1998),
        "nguon_phuong_phap": (_JBI_CASE_SERIES,),
        "ban_thao_g7": {"don_vi_co_mau": "ca bệnh", "dong_tu_co_mau": "dữ liệu của"},
        # 24/12/2026 (SL-10): khuôn chung in «Multiple Imputation (MI, m=20)» cho một tỷ lệ đơn mà G6 tính trên ca có
        # kết cục; bài báo viết «gán đa trị» trong khi không lượt nào gán. Câu chiến lược giữ «phân tích chính là
        # complete case» (`hop_dong_sap._du_lieu_thieu` đọc câu này)
        "sap_g4": {"du_lieu_thieu": (
            ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu. Mỗi tỷ lệ tính trên ca có kết cục, không "
             "điền khuyết; báo cáo số ca thiếu kết cục, lý do và so đặc điểm lúc vào chuỗi của họ với ca còn lại"),
            ("MCAR — thiếu hoàn toàn ngẫu nhiên, không liên quan kết cục. Giả định này không kiểm chứng được từ dữ "
             "liệu; ca bỏ tái khám khác ca còn lại thì tỷ lệ có sai lệch, bàn ở phần hạn chế"))},
    },
    "mendelian_randomization": {
        "ten": "ngẫu nhiên Mendel (Mendelian randomization)",
        "ma_chuoi": ("cohort", "case_control", "cross_sectional"),
        "chuan_bao_cao": (_STROBE_MR,),
        "danh_gia_sai_lech": ("Đánh giá ba giả định biến công cụ theo STROBE-MR",),
        "muc": (("cong_cu_di_truyen", "Biến thể di truyền làm biến công cụ: nguồn GWAS, ngưỡng p, loại mất cân bằng "
                                      "liên kết"),
                ("nguon_du_lieu", "Dữ liệu cá thể hay thống kê tóm tắt GWAS; quần thể, tổ tiên, chồng lấn mẫu"),
                ("gia_dinh_iv", "Kiểm tra ba giả định biến công cụ (liên quan — thống kê F; độc lập; loại trừ — đa "
                                "hiệu)"),
                ("phuong_phap_chinh", "Phương pháp chính (vd IVW) và phân tích nhạy (MR-Egger, trung vị có trọng "
                                      "số…)")),
        "co_mau": "rieng", "nguon_co_mau": (_BRION,),
        # 10/12/2026 (YC-06 — trọn vòng ngẫu nhiên Mendel hai mẫu): thiếu nhãn ⇒ G1 chép nhãn mã chuỗi («Nghiên cứu cắt
        # ngang…») và G2–G10 khai một phân tích trên thống kê tóm tắt GWAS là khảo sát tỷ lệ hiện mắc — cùng lẽ các
        # biến thể khác. Đơn vị phân tích là BIẾN THỂ DI TRUYỀN (mỗi dòng dữ liệu một SNP), không có người tham gia.
        "nhan_thiet_ke": "Nghiên cứu ngẫu nhiên Mendel hai mẫu (Two-sample Mendelian randomization)",
        # hình G6 riêng (`ve_bieu_do.DANH_MUC["mr"]`: phân tán ba đường ước lượng, forest tỷ số Wald, phễu, bỏ từng SNP)
        # và sơ đồ luồng CHỌN SNP (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["mr"]`, STROBE-MR mục 4c)
        "thiet_ke_hinh": "mr",
        "mau_so_do_luong": "mr",
        "hinh_2_g10": ("Đồ thị phân tán: liên quan SNP–kết cục theo liên quan SNP–phơi nhiễm",
                       "Mỗi điểm một SNP (alen tăng phơi nhiễm làm gốc) kèm KTC 95% hai chiều; đường IVW và trung vị "
                       "có trọng số qua gốc toạ độ, đường MR-Egger có hệ số chặn (Hemani 2018, PMID 29846171)."),
        # Bộ máy G6 `mo_hinh_mr.py`, họ «mr» (độc quyền) của hop_dong_sap. Mã chuỗi in §4 theo effect_type (tỷ lệ +
        # KTC của cắt ngang, RR/HR của thuần tập) — không có nhánh cho dữ liệu tóm tắt ⇒ khai §4 riêng. KHÔNG viết «độ
        # nhạy», «Cox», «hazard», «logistic», «Poisson», «nguy cơ tương đối» ở §4 (khoá của họ khác — hop_dong_sap).
        "nguon_phuong_phap": (_BURGESS_2013, _BOWDEN_2015, _BOWDEN_2016_TV, _BOWDEN_2016_I2, _BURGESS_THOMPSON_2011,
                              _HEMANI_2018),
        # đơn miễn đồng thuận (TT43/2024 Điều 7 khoản 1 điểm b) — không có dữ liệu cá thể, không liên hệ ai
        "ly_do_mien_dong_thuan": ("Đề tài chỉ dùng thống kê tóm tắt GWAS đã công bố công khai — không có dữ liệu cá "
                                  "thể, không liên hệ và không can thiệp trên người nào; người tham gia đã đồng ý và "
                                  "hội đồng đạo đức đã phê duyệt ở các nghiên cứu gốc. Lấy đồng thuận mới là không "
                                  "khả thi và nguy cơ là tối thiểu."),
        "phuong_phap_sap4": ("Ngẫu nhiên Mendel hai mẫu trên thống kê tóm tắt GWAS (Hemani 2018, PMID 29846171): mỗi "
                             "biến thể di truyền (SNP) độc lập đạt ngưỡng toàn hệ gen là một biến công cụ, alen hài "
                             "hoà giữa hai GWAS; tỷ số Wald của từng SNP là β SNP–kết cục chia β SNP–phơi nhiễm. Phân "
                             "tích chính là ước lượng nghịch đảo phương sai (IVW) với sai số chuẩn tác động ngẫu nhiên "
                             "nhân tính (Burgess 2013, PMID 24114802). Phân tích bổ sung dưới giả định khác về đa hiệu "
                             "là hồi quy MR-Egger và ước lượng trung vị có trọng số, chạy cùng phần mềm với phân "
                             "tích chính: MR-Egger (Bowden 2015, PMID 26050253) lấy hệ số chặn đánh giá đa hiệu có "
                             "hướng, KTC theo t với J − 2 bậc tự do; trung vị có trọng số (Bowden 2016, PMID 27061298) "
                             "có sai số chuẩn bootstrap tham số; giả định NOME của MR-Egger đánh giá bằng I²GX "
                             "(Bowden 2016, PMID 27616674). Độ mạnh biến công cụ đánh giá bằng thống kê F từng SNP "
                             "(Burgess & Thompson 2011, PMID 21414999); không đồng nhất giữa các tỷ số Wald bằng Q "
                             "Cochran. Hai GWAS có thể khác bộ đồng biến hiệu chỉnh giữa hai mẫu: bộ đồng biến của mẫu "
                             "phơi nhiễm và của mẫu kết cục ghi theo bài gốc, đặt cạnh nhau ở bảng mô tả hai GWAS. "
                             "Thiết lập phần mềm: bootstrap tham số với số lần lặp và hạt giống khai ở đặc tả phân "
                             "tích, alen hiệu ứng là alen tăng phơi nhiễm; tham số khác theo mặc định đã khoá cùng mã "
                             "phân tích. Ước lượng nhân quả trình bày trên mỗi độ lệch chuẩn phơi nhiễm, kèm KTC 95%"),
        "sap_g4": {
            # §4 «Quần thể»: đơn vị phân tích là SNP; mã chuỗi in «complete case + MI» theo người
            "quan_the": ("Mọi SNP độc lập đạt ngưỡng toàn hệ gen ở GWAS phơi nhiễm, có mặt và hài hoà được alen ở GWAS "
                         "kết cục (luồng chọn SNP theo STROBE-MR mục 4c); không điền khuyết thống kê tóm tắt"),
            # «phân tích chính là complete case» — hop_dong_sap._du_lieu_thieu đọc câu này; bộ máy chạy trên SNP có đủ
            # năm cột
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — chỉ SNP có đủ β và sai số chuẩn ở "
                 "cả hai GWAS vào phân tích; SNP không có trong GWAS kết cục hoặc không hài hoà được alen được báo cáo "
                 "ở luồng chọn SNP kèm lý do, không thay bằng SNP đại diện, không điền khuyết"),
                ("MCAR — SNP vắng ở GWAS kết cục do khác bảng chip/kiểm soát chất lượng, không phụ thuộc liên quan "
                 "thật với kết cục; bàn ở phần hạn chế"),
            ),
            "quan_the_chinh": ("Mọi biến thể di truyền (SNP) được chọn làm biến công cụ theo luồng chọn SNP; đơn vị "
                               "phân tích là từng SNP — thống kê tóm tắt của hai GWAS, không có dữ liệu cá thể"),
            "trinh_bay": ("ước lượng nhân quả IVW kèm KTC 95% trên mỗi độ lệch chuẩn phơi nhiễm; MR-Egger và trung vị "
                          "có trọng số đặt cạnh; không báo p-value đơn độc"),
            # §3: không có người — mô tả hai GWAS và bộ SNP
            "mo_ta": ("Mô tả hai GWAS nguồn (quần thể, tổ tiên, cỡ mẫu, hiệp biến đã hiệu chỉnh, chồng lấn mẫu) và bộ "
                      "SNP (số SNP, tần số alen, β và sai số chuẩn với phơi nhiễm và kết cục, thống kê F từng SNP); "
                      "không có dữ liệu cá thể nên không có bảng đặc điểm người tham gia"),
            # §5: câu KHÔNG chứa EPV/VIF/EPP — G4-AUTO-04 miễn bằng nhánh đọc đúng câu này
            "da_bien": ("không có mô hình đa biến — ngẫu nhiên Mendel ước lượng hiệu ứng nhân quả từ biến công cụ di "
                        "truyền trên thống kê tóm tắt (SAP §4); hiệu chỉnh hiệp biến đã nằm trong từng GWAS gốc; không "
                        "hiệu chỉnh thêm, không chọn biến"),
            # §11 (10/12/2026): khung của mã chuỗi cắt ngang là «Tỷ lệ (%)» hoặc «Nhóm 1 | Nhóm 2 | p» theo NGƯỜI —
            # ngẫu nhiên Mendel không có người tham gia: bảng theo STROBE-MR (GWAS nguồn, bộ SNP, ba ước lượng, đánh
            # giá giả định). Ô kết quả là [CẦN KẾT QUẢ THẬT] — không bịa số.
            "bang_gia": (
                "**Bảng 1 — Hai GWAS nguồn (quần thể, tổ tiên, cỡ mẫu):**",
                "| GWAS | Quần thể, tổ tiên | Cỡ mẫu | Hiệp biến đã hiệu chỉnh |", "|---|---|---|---|",
                "| Phơi nhiễm | [CẦN KẾT QUẢ THẬT] | | |", "| Kết cục | [CẦN KẾT QUẢ THẬT] | | |", "",
                "**Bảng 2 — Bộ biến thể di truyền (SNP) làm công cụ:**",
                "| Chỉ số | Giá trị |", "|---|---|",
                "| Số SNP · thống kê F từng SNP (trung bình, thấp nhất) · R² công cụ | [CẦN KẾT QUẢ THẬT] |", "",
                "**Bảng 3 — Ước lượng nhân quả trên mỗi đơn vị phơi nhiễm:**",
                "| Phương pháp | Ước lượng | 95%CI | p |", "|---|---|---|---|",
                "| IVW (tác động ngẫu nhiên nhân tính) — chính | [CẦN KẾT QUẢ THẬT] | | |",
                "| MR-Egger (độ dốc) | [CẦN KẾT QUẢ THẬT] | | |",
                "| Trung vị có trọng số | [CẦN KẾT QUẢ THẬT] | | |", "",
                "**Bảng 4 — Đánh giá giả định biến công cụ:**",
                "| Chỉ số | Giá trị | p |", "|---|---|---|",
                "| Q Cochran (không đồng nhất) · hệ số chặn MR-Egger (đa hiệu có hướng) · I²GX "
                "| [CẦN KẾT QUẢ THẬT] | |"),
        },
        "tuong_tac_sap7": ("Không áp dụng — ngẫu nhiên Mendel hai mẫu trên thống kê tóm tắt không có mô hình đa biến "
                           "cấp cá thể nên không có số hạng tương tác; không có nhóm nhỏ tiền định"),
        # G10 «Yếu tố nhiễu»: nhiễu của liên quan quan sát được khắc phục bằng biến công cụ — điều kiện là ba giả định
        "nhieu_g10": ("Không áp dụng theo nghĩa hiệu chỉnh — ngẫu nhiên Mendel dùng biến thể di truyền làm biến công "
                      "cụ nên không hiệu chỉnh nhiễu bằng mô hình; điều kiện là ba giả định biến công cụ (liên quan, "
                      "độc lập với nhiễu, loại trừ), đánh giá gián tiếp bằng thống kê F, hệ số chặn MR-Egger và Q "
                      "Cochran; nhiễu do phân tầng quần thể hạn chế bằng GWAS cùng tổ tiên đã hiệu chỉnh thành phần "
                      "chính"),
        "de_cuong": {
            "phan_bo": ("không phân bổ — biến thể di truyền được phân bố ngẫu nhiên khi thụ thai (nguyên lý của ngẫu "
                        "nhiên Mendel); nghiên cứu chỉ chọn SNP theo luồng định trước"),
            "do_luong": ("β và sai số chuẩn của mỗi SNP lấy từ thống kê tóm tắt công bố của hai GWAS, alen hài hoà "
                         "theo cùng mạch và cùng alen hiệu ứng (Phụ lục D)"),
        },
        "ban_thao_g7": {
            # §1 Tuyển chọn của bản thảo G7 đếm SNP (hộp sơ đồ luồng chọn SNP), không đếm người (lượt 7)
            "don_vi_luong": "SNP",
            # N của G3 (Brion 2013) là cỡ mẫu của GWAS kết cục, không phải số người nghiên cứu này tuyển
            "don_vi_co_mau": "người trong GWAS kết cục", "dong_tu_co_mau": "dữ liệu của",
            "thay_bang1": ("Đơn vị phân tích là SNP nên không có bảng đặc điểm người tham gia; quần thể, tổ tiên và cỡ "
                           "mẫu của hai GWAS nêu ở phần Hai mẫu GWAS, liên quan của từng SNP với phơi nhiễm và kết cục "
                           "trình bày cùng kết cục chính"),
            "mat_theo_doi": ("không áp dụng — dữ liệu là thống kê tóm tắt GWAS, không theo dõi người; SNP không có "
                             "trong GWAS kết cục hoặc không hài hoà được alen được báo cáo ở luồng chọn SNP kèm lý do"),
            "thoi_gian_theo_doi": "không áp dụng — thống kê tóm tắt GWAS, không có thời gian theo dõi người tham gia",
        },
    },
    # 06/12/2026 (phần B M2 đánh giá cổng G6, bác sĩ duyệt phương án (b) 05/12/2026): thời gian đến biến cố QUAN TÂM khi
    # có biến cố CẠNH TRANH (vd tử vong trước gãy xương) — thiết kế của mã chuỗi giữ nguyên (thuần tập; RCT song song),
    # phân tích chính là mô hình hazard dưới phân phối Fine–Gray (bộ máy G6 `mo_hinh_canh_tranh.py`, họ «canh_tranh» của
    # hợp đồng SAP). Khai thành biến thể vì cỡ mẫu (Latouche 2004 — số biến cố quan tâm QUAN SÁT ĐƯỢC sau khi biến cố
    # cạnh tranh lấy bớt người) và §4 của SAP không suy được từ HR/Cox của mã chuỗi (Cox coi biến cố cạnh tranh là kiểm
    # duyệt; 1 − Kaplan–Meier ước lượng QUÁ tỷ lệ mắc tích luỹ — Austin 2016, PMID 26858290).
    "competing_risks": {
        "ten": "nghiên cứu thời gian đến biến cố có nguy cơ cạnh tranh (competing risks — mô hình Fine–Gray)",
        "ten_ghep": "phân tích thời gian đến biến cố có nguy cơ cạnh tranh (mô hình Fine–Gray)",
        "ma_chuoi": ("cohort", "rct"),
        "chuan_bao_cao": (),
        "ghi_chu_chuan": ("báo cáo theo chuẩn của mã chuỗi (STROBE cho thuần tập; CONSORT 2025 cho thử nghiệm ngẫu "
                          "nhiên)"),
        "danh_gia_sai_lech": ({"theo_ma_chuoi": {"cohort": "ROBINS-I (PMID 27733354)",
                                                 "rct": "RoB 2 (PMID 31462531)"}},),
        "muc": (("bien_co_quan_tam", "Định nghĩa biến cố quan tâm, cách xác định và mã trong biến sự kiện"),
                ("bien_co_canh_tranh", "Biến cố cạnh tranh (xảy ra thì biến cố quan tâm không còn xảy ra được): định "
                                       "nghĩa, nguồn xác định, gộp hay tách khi có nhiều loại"),
                ("uoc_luong", "Ước lượng chính theo loại câu hỏi (tiên lượng/nguy cơ tuyệt đối ⇒ SHR Fine–Gray; "
                              "nguyên nhân ⇒ HR theo nguyên nhân) và ước lượng báo kèm"),
                ("moc_cif", "Mốc thời gian báo tỷ lệ mắc tích luỹ (Aalen–Johansen) theo nhóm")),
        "co_mau": "rieng", "nguon_co_mau": (_LATOUCHE_2004, _TANAKA_2024),
        "nguon_phuong_phap": (_AUSTIN_2016,),
        # Mã chuỗi thuần tập in §4 theo effect_type HR («Kaplan–Meier + Cox») ⇒ họ cox, trong khi G6 chạy Fine–Gray ⇒
        # G6-AUTO-09 báo lệch họ. Chữ «Fine–Gray»/«nguy cơ cạnh tranh» là khoá nhận diện họ «canh_tranh» (HO_SAP).
        "phuong_phap_sap4": ("Phân tích nguy cơ cạnh tranh: mô hình hazard dưới phân phối Fine–Gray (Fine & Gray "
                             "1999) cho biến cố quan tâm, biến cố cạnh tranh giữ người trong tập nguy cơ với trọng "
                             "số nghịch đảo xác suất kiểm duyệt; ước lượng chính là tỷ số hazard dưới phân phối "
                             "(SHR) của nhóm kèm KTC 95% (sai số chuẩn vững theo người), hiệu chỉnh các biến nhiễu "
                             "định trước; báo kèm HR theo nguyên nhân (Cox, loại biến cố kia coi là kiểm duyệt) cho "
                             "CẢ HAI loại biến cố và tỷ lệ mắc tích luỹ Aalen–Johansen theo nhóm ở mốc định trước "
                             "(Latouche 2013, PMID 23415868; Austin 2016, PMID 26858290); trùng thời điểm theo "
                             "Breslow. Kiểm hazard dưới phân phối tỷ lệ bằng tương tác nhóm × log thời gian (Wald "
                             "vững)"),

        # danh mục hình (ve_bieu_do.DANH_MUC): CIF Aalen–Johansen thay Kaplan–Meier; thuần tập đòi forest SHR thô/hiệu
        # chỉnh (STROBE 16a), RCT chỉ khuyến nghị
        "thiet_ke_hinh": {"theo_ma_chuoi": {"cohort": "canh_tranh_thuan_tap", "rct": "canh_tranh"}},
        "hinh_2_g10": ("Đường tỷ lệ mắc tích luỹ (Aalen–Johansen) của biến cố quan tâm theo nhóm",
                       "Trục hoành là thời gian theo dõi; mỗi nhóm một đường bậc thang; tử vong (biến cố cạnh tranh) "
                       "không bị coi là kiểm duyệt nên đường không vượt nguy cơ thật như 1 − Kaplan–Meier; SHR và KTC "
                       "95% của mô hình Fine–Gray trình bày ở bảng kết quả theo SAP."),
        # 06/12/2026 (trọn vòng thuan_tap_canh_tranh, lượt 2): mã chuỗi thuần tập in §4 «Phân tích đầy đủ (complete
        # case + MI)» và §6 «Multiple Imputation (MI, m=20)» — trái bộ máy G6 (`mo_hinh_canh_tranh.py` chạy Fine–Gray
        # trên người đủ thời gian, mã sự kiện, nhóm và hiệp biến; không gán đa trị) ⇒ §9 «Complete case vs MI» chỉ chạy
        # lại đúng phân tích chính (CHO_LAM_TAY). Mô hình hồi quy ca đủ có hiệu chỉnh không lệch khi thiếu chỉ phụ thuộc
        # hiệp biến trong mô hình (không phụ thuộc kết cục) — gọi đúng tên giả định (G4-AUTO-05 đòi tên cơ chế).
        "sap_g4": {
            "quan_the": {"theo_ma_chuoi": {"cohort": (
                "Người đủ thời gian theo dõi, mã sự kiện (0 kiểm duyệt · 1 biến cố quan tâm · 2 biến cố cạnh tranh), "
                "nhóm phơi nhiễm và các hiệp biến định trước (ca đầy đủ — mô hình Fine–Gray); người thiếu mô tả riêng "
                "theo SAP §6")}},
            # «phân tích chính là complete case» — đúng khuôn hop_dong_sap._du_lieu_thieu ⇒ complete_case; câu chiến
            # lược tự nêu «dữ liệu thiếu» (SPIRIT 2025 27c / STROBE 12c chấm cùng đoạn với cách xử lý)
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — mô hình Fine–Gray và Cox theo "
                 "nguyên nhân chạy trên người đủ thời gian, mã sự kiện, nhóm và hiệp biến, không điền khuyết; báo cáo "
                 "số người thiếu từng biến và so đặc điểm lúc vào của người thiếu với người đủ dữ liệu"),
                ("MAR theo hiệp biến — thiếu chỉ phụ thuộc nhóm và các hiệp biến có trong mô hình, không phụ thuộc "
                 "thời gian đến biến cố hay loại biến cố; khi đó ước lượng hồi quy ca đủ không lệch. Thiếu phụ thuộc "
                 "kết cục (MNAR) làm SHR có thể lệch — bàn ở phần hạn chế"),
            ),
        },
        # K18 STROBE 6a «cách theo dõi», 12d «mất theo dõi»: khuôn của mã chuỗi coi mất theo dõi là thiếu kết cục;
        # với nguy cơ cạnh tranh người mất theo dõi là KIỂM DUYỆT (mã 0) — vẫn đóng góp thời gian tới lần liên lạc cuối.
        "ban_thao_g7": {
            "theo_doi": ("mỗi người được theo dõi từ lúc vào nghiên cứu tới khi xảy ra biến cố quan tâm, biến cố "
                         "cạnh tranh hoặc lần liên lạc cuối/kết thúc theo dõi, bằng cùng quy trình xác định biến cố ở "
                         "cả hai nhóm"),
            "mat_theo_doi": ("người mất theo dõi trước khi có biến cố được kiểm duyệt (mã 0) ở lần liên lạc cuối và "
                             "vẫn đóng góp thời gian quan sát tới lúc đó; biến cố cạnh tranh KHÔNG bị coi là kiểm "
                             "duyệt; số người kiểm duyệt, có biến cố quan tâm và có biến cố cạnh tranh được báo cáo "
                             "theo nhóm"),
        },
    },
    # 06/12/2026 (phần B M3 đánh giá cổng G6, bác sĩ duyệt phương án (b) 05/12/2026): thuần tập so sánh hai nhóm điều
    # trị/phơi nhiễm có NHIỄU DO CHỈ ĐỊNH, phân tích chính bằng trọng số nghịch đảo xác suất điều trị theo điểm xu hướng
    # (bộ máy G6 `mo_hinh_diem_xu_huong.py`, họ «diem_xu_huong» của hợp đồng SAP). Khai thành biến thể vì cỡ mẫu không
    # suy được từ công thức hai tỷ lệ của mã chuỗi: trọng số làm cỡ mẫu hiệu dụng nhỏ đi một hệ số VIF phụ thuộc tỷ lệ
    # điều trị và c-statistic của mô hình điểm xu hướng (Austin 2021, PMID 34510501), và §4 của SAP phải khai ước lượng
    # đích (ATE/ATT), mô hình điểm xu hướng, tiêu chí cân bằng định trước.
    "propensity_weighting": {
        "ten": "thuần tập phân tích bằng trọng số nghịch đảo xác suất điều trị theo điểm xu hướng (IPTW)",
        "ma_chuoi": ("cohort",),
        "chuan_bao_cao": (),
        "ghi_chu_chuan": "báo cáo theo STROBE (thuần tập) của mã chuỗi",
        "danh_gia_sai_lech": ("ROBINS-I (PMID 27733354)",),
        "muc": (("uoc_luong", "Ước lượng đích: ATE (cả quần thể nghiên cứu) hay ATT (người được điều trị) và lý do "
                              "theo câu hỏi"),
                ("mo_hinh_diem_xu_huong", "Biến đưa vào mô hình điểm xu hướng (biến gây nhiễu định trước theo DAG — "
                                          "không đưa biến trung gian hay biến chỉ liên quan điều trị) và dạng mô hình"),
                ("can_bang", "Tiêu chí cân bằng định trước sau trọng số (hiệu số trung bình chuẩn hoá tuyệt đối < 0,1) "
                             "và cách xử lý khi còn lệch"),
                ("chong_lan", "Kiểm tính dương/chồng lấn của điểm xu hướng, cỡ mẫu hiệu dụng và cách xử lý trọng số "
                              "cực đoan (định trước)")),
        "co_mau": "rieng", "nguon_co_mau": (_AUSTIN_2021, _FLEISS_1980),
        # hình G6: chẩn đoán trọng số (cân bằng + chồng lấn) cùng forest RD/RR — `ve_bieu_do.DANH_MUC["diem_xu_huong"]`
        "thiet_ke_hinh": "diem_xu_huong",
        "hinh_2_g10": ("Biểu đồ cân bằng hiệp biến: hiệu số trung bình chuẩn hoá tuyệt đối của từng biến trong mô hình "
                       "điểm xu hướng trước và sau trọng số",
                       "Mỗi hiệp biến một dòng, vòng rỗng là trước trọng số, chấm đặc là sau trọng số, đường dọc ở "
                       "ngưỡng định trước 0,1; kèm phân bố điểm xu hướng theo nhóm để kiểm chồng lấn; hiệu nguy cơ "
                       "(hoặc hiệu trung bình) có trọng số và KTC 95% trình bày ở bảng kết quả và forest theo SAP."),
        "nguon_phuong_phap": (_AUSTIN_STUART_2015, _AUSTIN_2009, _LUNCEFORD_2004),
        # Mã chuỗi thuần tập nhị phân in §4 «Poisson vững/log-binomial (RR hiệu chỉnh)» ⇒ họ hồi quy, trong khi G6 chạy
        # IPTW ⇒ G6-AUTO-09 báo lệch họ. «IPTW»/«trọng số nghịch đảo xác suất điều trị» là khoá nhận diện họ
        # «diem_xu_huong» (HO_SAP); câu KHÔNG chứa từ khoá sống còn/Cox (IPTW cho sống còn ngoài phạm vi bộ máy).
        "phuong_phap_sap4": ("Trọng số nghịch đảo xác suất điều trị (IPTW) theo điểm xu hướng: điểm xu hướng ước lượng "
                             "bằng hồi quy logistic của nhóm điều trị theo các biến gây nhiễu định trước trên DAG; ước "
                             "lượng đích khai ở thiết kế (ATE: trọng số 1/e cho người điều trị và 1/(1 − e) cho người "
                             "không điều trị; ATT: 1 và e/(1 − e)); cân bằng kiểm bằng hiệu số trung bình chuẩn "
                             "hoá tuyệt đối trước và sau trọng số, ngưỡng 0,1 (Austin 2009, PMID 19757444; Austin & "
                             "Stuart 2015, PMID 26238958), báo kèm chồng lấn điểm xu hướng và cỡ mẫu hiệu dụng Kish. "
                             "Ước lượng chính là "
                             "hiệu nguy cơ có trọng số (kết cục nhị phân) hoặc hiệu trung bình có trọng số (kết cục "
                             "liên tục) kèm KTC 95% với sai số chuẩn sandwich (Lunceford & Davidian 2004, PMID "
                             "15351954); kết cục nhị phân báo kèm tỷ số nguy cơ và tỷ số chênh có trọng số. Còn lệch "
                             "sau trọng số ⇒ báo cáo là vi phạm giả định, không tự đổi mô hình sau khi xem kết quả"),
        # quần thể phân tích của bộ máy: người đủ kết cục, nhóm và mọi biến của mô hình điểm xu hướng (ca đầy đủ)
        "sap_g4": {
            "quan_the": {"theo_ma_chuoi": {"cohort": (
                "Người đủ kết cục, nhóm phơi nhiễm và mọi biến của mô hình điểm xu hướng (ca đầy đủ — trọng số chỉ "
                "tính được khi đủ biến gây nhiễu); người thiếu mô tả riêng theo SAP §6")}},
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — mô hình điểm xu hướng và mô hình "
                 "kết cục có trọng số chạy trên người đủ kết cục, nhóm và các biến gây nhiễu, không điền khuyết; người "
                 "mất theo dõi trước khi xác định được kết cục tính là thiếu kết cục và báo số người theo nhóm; báo "
                 "cáo số người thiếu từng biến và so đặc điểm lúc vào của người thiếu với người đủ dữ liệu"),
                ("MAR theo hiệp biến — thiếu chỉ phụ thuộc nhóm và các biến của mô hình điểm xu hướng, không phụ thuộc "
                 "kết cục; khi đó ước lượng ca đầy đủ không lệch nếu hiệu ứng không đổi theo các biến đó, ngược lại "
                 "ước lượng thuộc quần thể ca đầy đủ. Thiếu phụ thuộc kết cục (MNAR) làm ước lượng có thể lệch — bàn ở "
                 "phần hạn chế"),
            ),
        },
    },
    "count_outcome": {
        "ten": "thử nghiệm ngẫu nhiên kết cục đếm (số biến cố mỗi người) phân tích bằng hồi quy nhị thức âm",
        "ma_chuoi": ("rct",),
        "chuan_bao_cao": (),
        "ghi_chu_chuan": "báo cáo theo CONSORT 2025 của mã chuỗi",
        "danh_gia_sai_lech": ("RoB 2 (PMID 31462531)",),
        "muc": (("ket_cuc_dem", "Biến cố được đếm: định nghĩa, cách ghi nhận (công cụ, người ghi) và quy tắc khi nào "
                                "hai biến cố gần nhau tính là hai lần"),
                ("thoi_gian_theo_doi", "Thời gian theo dõi của từng người (mốc bắt đầu, mốc kết thúc, đơn vị) dùng làm "
                                       "offset log trong mô hình; cách tính cho người bỏ cuộc giữa chừng"),
                ("phan_tan", "Tham số phân tán dự kiến (phương sai = μ + k·μ²) dùng khi tính cỡ mẫu và nguồn của nó; "
                             "cách báo tham số phân tán sau phân tích"),
                ("so_khong", "Cách đánh giá số người không có biến cố nào (quan sát so với kỳ vọng theo mô hình) và "
                             "cách xử lý khi dư số 0 — định trước, không đổi mô hình sau khi xem kết quả")),
        "co_mau": "rieng", "nguon_co_mau": (_ZHU_LAKKIS_2014,),
        # hình G6: forest IRR thô/hiệu chỉnh + phân bố số biến cố theo nhóm — `ve_bieu_do.DANH_MUC["nhi_thuc_am"]`
        "thiet_ke_hinh": "nhi_thuc_am",
        "hinh_2_g10": ("Phân bố số biến cố mỗi người theo nhóm và tỷ số tỷ suất (IRR) thô và hiệu chỉnh kèm KTC 95%",
                       "Biểu đồ cột tần suất số biến cố mỗi người ở hai nhóm (thấy được số người không có biến cố và "
                       "đuôi phải của dữ liệu quá phân tán); forest IRR nhóm can thiệp so với nhóm chứng trên trục "
                       "log, thô và hiệu chỉnh theo SAP, đường dọc ở 1."),
        "nguon_phuong_phap": (_KEENE_2007, _KEENE_2008, _GARDNER_1995),
        # Mã chuỗi RCT in §4 theo effect_type của G3 — không có nhánh cho kết cục đếm ⇒ họ của SAP lệch bộ
        # máy G6.
        # «nhị thức âm» là khoá nhận diện họ «nhi_thuc_am» (HO_SAP, độc quyền); câu nhắc Poisson ở MỆNH ĐỀ RIÊNG (kiểm
        # định quá phân tán là phép kiểm giả định, không phải quy tắc chọn mô hình — `_NPV_CHON_THEO_PHAN_TAN`).
        "phuong_phap_sap4": ("Hồi quy nhị thức âm (NB2, liên kết log) của số biến cố mỗi người theo nhóm phân bổ, hiệu "
                             "chỉnh các hiệp biến định trước ở §5, offset log thời gian theo dõi thực của từng người "
                             "(người bỏ cuộc giữa chừng đóng góp phần thời gian đã theo dõi); tham số phân tán ước "
                             "lượng bằng hợp lý cực đại (R MASS::glm.nb). Ước lượng chính là tỷ số tỷ suất (IRR) can "
                             "thiệp so với chứng kèm KTC 95% Wald (Keene 2007, PMID 17230434; Keene 2008, PMID "
                             "18591336); báo kèm tỷ suất thô từng nhóm (tổng biến cố chia tổng thời gian theo dõi), "
                             "tham số phân tán và kiểm định tỷ số hợp lý so với mô hình Poisson (Gardner 1995, PMID "
                             "7501743). Số người không có biến cố được so giữa quan sát và kỳ vọng theo mô hình; dư số "
                             "0 đáng kể được báo cáo là vi phạm giả định, không đổi mô hình sau khi xem kết quả"),
        "sap_g4": {
            # «phân tích chính là complete case» — hop_dong_sap._du_lieu_thieu đọc câu này (bộ máy nhị thức âm chạy
            # trên người đủ số biến cố, thời gian theo dõi > 0 và hiệp biến); người bỏ cuộc KHÔNG bị loại — họ vào mô
            # hình với thời gian theo dõi thực (offset), nên «ca đầy đủ» ở đây không bỏ phần theo dõi đã có
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — mọi người có số biến cố, thời gian "
                 "theo dõi thực > 0 và hiệp biến vào mô hình với offset log thời gian theo dõi; người bỏ cuộc giữa "
                 "chừng đóng góp phần thời gian đã theo dõi, không điền khuyết; báo cáo số người và tổng thời gian "
                 "theo dõi theo nhóm"),
                ("MAR — tỷ suất biến cố của người bỏ cuộc sau khi rời nghiên cứu giống người còn theo dõi cùng nhóm và "
                 "cùng hiệp biến; bỏ cuộc liên quan tỷ suất biến cố (MNAR, vd người hay quên thuốc bỏ cuộc sớm) làm "
                 "ước lượng có thể lệch — bàn ở phần hạn chế"),
            ),
        },
    },
    "method_agreement": {
        "ten": "nghiên cứu cắt ngang đồng thuận hai phương pháp đo (Bland–Altman, ngưỡng chấp nhận định trước)",
        "ma_chuoi": ("cross_sectional",),
        "chuan_bao_cao": (_GRRAS,),
        "ghi_chu_chuan": "báo cáo theo GRRAS 2011 kèm phần áp dụng của STROBE (cắt ngang) của mã chuỗi",
        "danh_gia_sai_lech": ("COSMIN Risk of Bias cho nghiên cứu độ tin cậy và sai số đo (PMID 33267819)",),
        "muc": (("phuong_phap_thu", "Phương pháp đo cần đánh giá: thiết bị/kỹ thuật, người đo, quy trình và mẫu bệnh "
                                    "phẩm"),
                ("phuong_phap_so_sanh", "Phương pháp so sánh (tham chiếu đang dùng): thiết bị, chuẩn hoá/hiệu chuẩn và "
                                        "người đo"),
                ("nguong_chap_nhan", "Ngưỡng chấp nhận lâm sàng Δ cho hiệu hai phép đo, định trước kèm căn cứ (không "
                                     "đặt sau khi xem kết quả)"),
                ("dong_thoi_mu", "Thời điểm và thứ tự hai phép đo trên cùng người (cùng mẫu hoặc cách nhau bao lâu); "
                                 "người đọc mỗi phương pháp không biết kết quả phương pháp kia"),
                ("pham_vi_gia_tri", "Phạm vi giá trị đo cần phủ và cách chọn đối tượng để phủ phạm vi đó (liên tiếp, "
                                    "không chọn theo kết quả)"),
                # GRRAS 2011 mục 4 (quần thể người đánh giá) và mục 6 (số người đánh giá, số đối tượng, số lần đo lặp đã
                # định) — K17 đo hai mục này ở đề cương nộp; PI khai, máy không tự điền số người đo
                ("nguoi_do_lap_lai", "Người đo/đọc của mỗi phương pháp: số người, đặc điểm (tập huấn, kinh nghiệm) và "
                                     "số lần đo lặp lại trên mỗi người")),
        "co_mau": "rieng", "nguon_co_mau": (_LU_2016,),
        # 07/12/2026 (lượt trọn vòng l5): mã chuỗi cắt ngang không có hiệp biến ở ma trận G3 ⇒ đề cương thống nhất G10
        # in «Yếu tố nhiễu: [CẦN BỔ SUNG]» ⇒ G10-AUTO-09 + AUTO-06 REVIEW. Hai phép đo trên CÙNG người không có liên
        # quan phơi nhiễm–kết cục để hiệu chỉnh — sự thật cấu trúc, như nhieu_g10 của ITS.
        "nhieu_g10": ("Không áp dụng — hai phương pháp đo trên cùng người (mỗi người là đối chứng của chính mình), "
                      "không ước lượng liên quan phơi nhiễm–kết cục nên không có yếu tố nhiễu cần hiệu chỉnh; sai lệch "
                      "đo lường (thứ tự đo, người đo biết kết quả phương pháp kia) kiểm soát bằng quy trình đo trình "
                      "bày ở mục sai lệch"),
        # hình G6: biểu đồ Bland–Altman (hiệu theo trung bình, độ chệch, giới hạn đồng thuận + KTC, ±Δ) —
        # `ve_bieu_do.DANH_MUC["dong_thuan"]`
        "thiet_ke_hinh": "dong_thuan",
        "hinh_2_g10": ("Biểu đồ Bland–Altman: hiệu hai phép đo theo trung bình hai phép đo",
                       "Mỗi điểm một người; đường ngang ở độ chệch và hai giới hạn đồng thuận 95% kèm KTC 95%, đường "
                       "nét đứt ở ±Δ định trước — đồng thuận khi cả hai cận ngoài KTC nằm trong ±Δ."),
        "nguon_phuong_phap": (_BLAND_ALTMAN_1986, _BLAND_ALTMAN_1999, _KOO_LI_2016),
        # Mã chuỗi cắt ngang in §4 theo effect_type của G3 (tỷ lệ + KTC) — không có nhánh cho đồng thuận ⇒ họ của SAP
        # lệch bộ máy G6. «Bland–Altman», «giới hạn đồng thuận» là khoá nhận diện họ «dong_thuan» (HO_SAP, độc
        # quyền); KHÔNG viết «độ nhạy», «Cox», «đo lặp» ở §4 (khoá của họ khác/ngoài phạm vi — hop_dong_sap).
        "phuong_phap_sap4": ("Phân tích Bland–Altman của hiệu hai phép đo trên cùng người (phương pháp cần đánh giá "
                             "trừ phương pháp so sánh): độ chệch là trung bình hiệu kèm KTC 95% theo t, giới hạn đồng "
                             "thuận 95% là độ chệch ± 1,96 độ lệch chuẩn của hiệu kèm KTC 95% (Bland & Altman 1986, "
                             "PMID 2868172; Bland & Altman 1999, PMID 10501650); chệch tỷ lệ kiểm bằng hồi quy tuyến "
                             "tính của hiệu theo trung bình hai phép đo. Kết luận đồng thuận khi cả hai cận ngoài KTC "
                             "95% của giới hạn đồng thuận nằm trong ±Δ định trước. Báo kèm hệ số tương quan nội lớp "
                             "ICC(A,1) đồng thuận tuyệt đối, mô hình hai chiều ngẫu nhiên, kèm KTC 95% (Koo & Li 2016, "
                             "PMID 27330520); không dùng hệ số tương quan Pearson để kết luận đồng thuận"),
        "sap_g4": {
            # «phân tích chính là complete case» — hop_dong_sap._du_lieu_thieu đọc câu này (bộ máy đồng thuận chạy trên
            # người đủ CẢ HAI phép đo)
            "du_lieu_thieu": (
                ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — chỉ người có đủ cả hai phép đo vào "
                 "phân tích Bland–Altman và ICC, không điền khuyết phép đo; báo cáo số người thiếu từng phép đo và lý "
                 "do (mẫu hỏng, máy lỗi)"),
                ("MCAR — thiếu phép đo do sự cố kỹ thuật (mẫu đông, máy báo lỗi) không phụ thuộc giá trị thật; thiếu "
                 "nhiều ở vùng giá trị cao/thấp (MNAR) làm giới hạn đồng thuận chỉ đúng cho phạm vi còn lại — bàn ở "
                 "phần hạn chế"),
            ),
            # §3 (lượt trọn vòng 3, 06/12/2026): khuôn cắt ngang mô tả in «kết cục chính trình bày tỷ lệ kèm KTC 95%» —
            # kết cục ở đây là hiệu liên tục của hai phép đo trên cùng người, không có tỷ lệ, không có hai nhóm người
            "mo_ta": ("Mô tả toàn mẫu; giá trị đo bằng từng phương pháp và hiệu hai phép đo trình bày trung bình ± "
                      "SD (trung vị [IQR] khi lệch); không so sánh hai nhóm người — kết cục chính là các chỉ số đồng "
                      "thuận của SAP §4"),
            # §5: không có mô hình hồi quy của kết cục theo hiệp biến (lượt 3: thống kê viên chèn «EPV ≈ 74 biến cố /
            # 1 tham số», khuôn biến cố hiếm Clopper–Pearson/Fisher cho một kết cục liên tục). Câu KHÔNG chứa chữ
            # EPV/VIF/EPP — G4-AUTO-04 miễn bằng nhánh đọc đúng câu này
            "da_bien": ("không có mô hình đa biến — phân tích chính ước lượng đồng thuận của hai phép đo trên cùng "
                        "người (SAP §4), không ước lượng hiệu ứng nhân quả; không hiệu chỉnh hiệp biến, không chọn "
                        "biến"),
        },
    },
}


# ─────────────── Biến thể KẾ THỪA bộ máy của biến thể gốc (16/12/2026 — phạm vi mọi loại nghiên cứu) ───────────────
# VÌ SAO: nhiều loại nghiên cứu khác biến thể đã có ở CHUẨN BÁO CÁO và các yếu tố phải khai, nhưng phần phân tích là
# của một bộ máy đã trọn vòng — cải tiến chất lượng (SQUIRE 2.0) đánh giá bằng chuỗi thời gian ngắt quãng dùng đúng hồi
# quy phân đoạn, bộ tính số điểm thời gian, khuôn SAP §4/§7, sơ đồ luồng điểm thời gian của ITS. Chép tay một bản thứ
# hai của mục ITS sẽ lệch dần khi bộ máy được sửa ⇒ mục của biến thể kế thừa = mọi khoá của gốc + phần riêng, và mọi
# nơi rẽ nhánh theo BỘ MÁY (bộ tính G3, tham số từ khối, khung sơ đồ luồng) đọc `bo_may(ma)` thay cho mã khai.
def _ke_thua(goc: str, rieng: Mapping[str, Any]) -> Dict[str, Any]:
    """Mục sổ của biến thể kế thừa bộ máy biến thể ``goc``: mọi khoá của gốc, ghi đè bằng ``rieng``, thêm khoá
    ``bo_may``; ``muc`` = mục riêng TRƯỚC mục của gốc (biến thể vẫn phải khai đủ yếu tố thiết kế của bộ máy nó chạy)."""
    ra = {**BIEN_THE[goc], **rieng, "bo_may": goc}
    ra["muc"] = tuple(rieng.get("muc") or ()) + tuple(BIEN_THE[goc]["muc"])
    return ra


BIEN_THE["quality_improvement"] = _ke_thua("interrupted_time_series", {
    "ten": "cải tiến chất lượng (quality improvement) đánh giá bằng chuỗi thời gian ngắt quãng",
    "nhan_thiet_ke": ("Nghiên cứu cải tiến chất lượng đánh giá bằng chuỗi thời gian ngắt quãng (Quality improvement "
                      "study with interrupted time series evaluation)"),
    # SQUIRE 2.0 là chuẩn của BÁO CÁO sáng kiến cải tiến; phần đánh giá vẫn theo chuẩn mã chuỗi (Ogrinc 2016: SQUIRE
    # dùng kèm hướng dẫn của thiết kế nghiên cứu) ⇒ K17/K18 chấm cả SQUIRE 2.0 lẫn STROBE
    "chuan_bao_cao": (_SQUIRE,),
    "ghi_chu_chuan": ("SQUIRE 2.0 cho báo cáo sáng kiến cải tiến; thiết kế đánh giá báo cáo theo chuẩn của mã chuỗi "
                      "(STROBE; RECORD khi dùng dữ liệu thu thập thường quy)"),
    "muc": (("van_de_tai_cho", "Vấn đề chất lượng tại chỗ: bản chất, mức độ hiện tại và tầm quan trọng (SQUIRE 2.0 mục "
                               "3)"),
            ("khung_ly_thuyet", "Khung lý thuyết hoặc mô hình cải tiến và lý do kỳ vọng can thiệp có hiệu quả (vd Mô "
                                "hình cải tiến với chu trình PDSA; SQUIRE 2.0 mục 5)"),
            ("boi_canh", "Yếu tố bối cảnh quan trọng lúc bắt đầu và cách đánh giá bối cảnh liên tục trong suốt dự án "
                         "(SQUIRE 2.0 mục 7, 10b)"),
            ("can_thiep_cai_tien", "Can thiệp cải tiến mô tả đủ chi tiết để nơi khác lặp lại, kèm thành phần đội cải "
                                   "tiến (SQUIRE 2.0 mục 8a, 8b)"),
            ("chu_trinh_cai_tien", "Các bước triển khai và diễn tiến can thiệp theo thời gian, kể cả điều chỉnh qua "
                                   "từng chu trình (SQUIRE 2.0 mục 13a)"),
            ("thuoc_do", "Thước đo quá trình, thước đo kết cục và thước đo cân bằng: định nghĩa vận hành, lý do chọn, "
                         "độ tin cậy (SQUIRE 2.0 mục 10a)"),
            ("he_qua_ngoai_y_muon", "Cách ghi nhận hệ quả ngoài ý muốn và chi phí của can thiệp (SQUIRE 2.0 mục 13e, "
                                    "15e)"),
            ("ben_vung", "Kế hoạch duy trì cải tiến sau dự án và cách bàn tính bền vững (SQUIRE 2.0 mục 17b)")),
    # 16/12/2026 (lượt trọn vòng `cohort_cai_tien_chat_luong` 1 — K17 báo SQUIRE 5, 8a, 10a, 10b, 13e, 15e, 17b thiếu dù
    # PI đã khai đủ): SQUIRE chấm mỗi mục ở ĐÚNG phần của đề cương (khung lý thuyết ở Tổng quan, can thiệp ở mục can
    # thiệp, thước đo và đánh giá bối cảnh ở Biến số, hệ quả ngoài ý muốn – chi phí – bền vững ở Dự kiến bàn luận); in
    # dồn ở 4.1 «Thiết kế» thì không phần nào nhận ⇒ mỗi mục khai nơi in (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`)
    "muc_tai_tong_quan": ("khung_ly_thuyet",),
    "muc_tai_phoi_nhiem": ("can_thiep_cai_tien",),
    "muc_tai_bien_so": ("thuoc_do", "boi_canh"),
    "muc_tai_ban_luan": ("he_qua_ngoai_y_muon", "ben_vung"),
    # mục SQUIRE chỉ có ở BÀI BÁO (kết quả, bàn luận) — điều nhóm thực hiện quan sát được sau triển khai, máy không viết
    # thay: lời khai tác giả `gate_params.G7.bien_the_bao_cao[khoá]` (run_g7_auto `_khoi_bien_the_ke_thua_g7`); vắng ⇒ ô
    # [CẦN] cùng dòng nhãn (K18 vẫn báo thiếu). (khoá, nhãn, chương của bản thảo)
    "bao_cao_tac_gia": (
        ("boi_canh_tuong_tac", "Yếu tố bối cảnh tương tác với can thiệp và liên quan quan sát được giữa kết cục, can "
                               "thiệp và bối cảnh (SQUIRE 2.0 mục 13c, 13d)", "ket_qua"),
        ("he_qua_ngoai_y_muon_thuc_te", "Hệ quả ngoài ý muốn đã ghi nhận: lợi ích, vấn đề, thất bại hoặc chi phí không "
                                        "lường trước (SQUIRE 2.0 mục 13e)", "ket_qua"),
        ("lien_he_muc_tieu", "Liên hệ phát hiện chính với lý do thực hiện và mục tiêu cụ thể của sáng kiến (SQUIRE "
                             "2.0 mục 14a)", "ban_luan_ap_dung")),
    "nguon_phuong_phap": (_SQUIRE, _ITS, _TURNER_ITS),
})


#: 16/12/2026 — NGHIÊN CỨU TRIỂN KHAI (implementation study) đánh giá bằng chuỗi thời gian ngắt quãng. StaRI 2017 áp cho
#: mọi thiết kế của khoa học triển khai và dẫn người viết sang chuẩn của thiết kế đánh giá (mục 6) ⇒ kế thừa bộ máy ITS
#: (thiết kế đánh giá phổ biến của chiến lược triển khai ở cấp cơ sở); trọng tâm là HAI CỘT — chiến lược triển khai
#: (cách đưa can thiệp có bằng chứng vào thực hành) và chính can thiệp được triển khai.
BIEN_THE["implementation"] = _ke_thua("interrupted_time_series", {
    "ten": "nghiên cứu triển khai (implementation study) đánh giá bằng chuỗi thời gian ngắt quãng",
    "nhan_thiet_ke": ("Nghiên cứu triển khai đánh giá chiến lược triển khai bằng chuỗi thời gian ngắt quãng "
                      "(Implementation study with interrupted time series evaluation)"),
    "chuan_bao_cao": (_STARI,),
    "ghi_chu_chuan": ("StaRI 2017 cho phần đặc thù triển khai (hai cột chiến lược | can thiệp); thiết kế đánh giá báo "
                      "cáo theo chuẩn của mã chuỗi (STROBE; RECORD khi dùng dữ liệu thu thập thường quy)"),
    "muc": (("khung_trien_khai", "Khung/lý thuyết khoa học triển khai (CFIR, RE-AIM…) và cơ chế mà chiến lược được "
                                 "kỳ vọng tác động (StaRI 2017 mục 4)"),
            ("muc_tieu_trien_khai", "Mục tiêu triển khai định trước, tách khỏi mục tiêu về can thiệp (StaRI 2017 mục "
                                    "5)"),
            ("chien_luoc_trien_khai", "Chiến lược triển khai (đào tạo, nhắc việc, kiểm toán–phản hồi, hỗ trợ…) đưa "
                                      "can thiệp vào thực hành (StaRI 2017 mục 9)"),
            ("can_thiep_bang_chung", "Can thiệp có bằng chứng được triển khai và bằng chứng hiệu quả của nó (StaRI "
                                     "2017 mục 4, 9)"),
            ("boi_canh_trien_khai", "Bối cảnh triển khai: rào cản và thuận lợi về chính sách, tổ chức, nhân lực "
                                    "(StaRI 2017 mục 7)"),
            ("diem_trien_khai", "Đặc điểm điểm triển khai (nơi, nhân sự, nguồn lực) và quần thể đích của can thiệp "
                                "(StaRI 2017 mục 8)"),
            ("nghien_cuu_long", "Nhóm được tuyển cho nhiệm vụ nghiên cứu bổ sung/nghiên cứu lồng (phỏng vấn, khảo "
                                "sát), hoặc nêu không có (StaRI 2017 mục 10)"),
            ("ket_cuc_trien_khai", "Kết cục triển khai định trước (tiếp nhận, bao phủ, trung thành, chấp nhận…) tách "
                                   "khỏi kết cục sức khoẻ của can thiệp, kèm mục tiêu định trước và cách đo (StaRI "
                                   "2017 mục 11)"),
            ("danh_gia_qua_trinh", "Mục tiêu và thước đo đánh giá quá trình gắn với cơ chế mà chiến lược được kỳ vọng "
                                   "tác động (StaRI 2017 mục 12)"),
            ("trung_thanh_thich_ung", "Kế hoạch báo cáo dữ liệu quá trình, trung thành với chiến lược/can thiệp và "
                                      "thích ứng theo bối cảnh (StaRI 2017 mục 19, 22)"),
            ("tac_hai_ngoai_y_muon", "Kế hoạch ghi nhận tác hại và hệ quả ngoài ý muốn của chiến lược và can thiệp "
                                     "(StaRI 2017 mục 24)"),
            ("mo_rong_ben_vung", "Kế hoạch bàn khả năng mở rộng quy mô của chiến lược, tính bền vững của can thiệp "
                                 "và nguồn lực/chi phí cần để duy trì (StaRI 2017 mục 20, 26)")),
    # 16/12/2026 — mục in ĐÚNG phần mà StaRI chấm (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`), không dồn ở 4.1:
    # khung ở Tổng quan (mục 4), mục tiêu triển khai cạnh câu hỏi nghiên cứu (5), điểm triển khai ở tiêu chuẩn chọn
    # (8), chiến lược + can thiệp ở 4.5 (9), kết cục triển khai + đánh giá quá trình ở Biến số (11, 12), dữ liệu quá
    # trình/trung thành/tác hại/mở rộng–bền vững ở Dự kiến bàn luận (19, 20, 22, 24, 26); bối cảnh (7) và nghiên cứu
    # lồng (10) giữ ở 4.1 Thiết kế
    "muc_tai_tong_quan": ("khung_trien_khai",),
    "muc_tai_cau_hoi": ("muc_tieu_trien_khai",),
    "muc_tieu_chuan_chon": ("diem_trien_khai",),
    "muc_tai_phoi_nhiem": ("chien_luoc_trien_khai", "can_thiep_bang_chung"),
    "muc_tai_bien_so": ("ket_cuc_trien_khai", "danh_gia_qua_trinh"),
    "muc_tai_ban_luan": ("trung_thanh_thich_ung", "tac_hai_ngoai_y_muon", "mo_rong_ben_vung"),
    # StaRI 2017 mục 2 (tóm tắt nêu chiến lược triển khai cạnh can thiệp) — chỉ bản thảo G7 (`run_g7_auto`): mục vẫn in
    # ở 4.5 đề cương, thêm một dòng ở tóm tắt bài báo. Lượt trọn vòng `cohort_trien_khai` 1: G10 BLOCKED vì tóm tắt bản
    # thảo và báo cáo tổng hợp (chép tóm tắt bản thảo) thiếu StaRI 2
    "muc_tai_tom_tat": ("chien_luoc_trien_khai",),
    # StaRI 2017 mục 18–24: điều chỉ nhóm thực hiện biết SAU triển khai — lời khai tác giả G7
    # (`gate_params.G7.bien_the_bao_cao`), in ở Kết quả bản thảo; vắng ⇒ ô [CẦN], K18 báo thiếu
    # 24/12/2026: `bao_cao_can_so` là mục mà chuẩn đòi số lượng; lời khai không kèm số ⇒ bản thảo thêm ô [CẦN]
    "bao_cao_can_so": ("ket_qua_trien_khai",),
    "bao_cao_tac_gia": (("ket_qua_trien_khai", "Kết cục triển khai quan sát được (tiếp nhận, bao phủ) so với mục tiêu "
                                               "định trước (StaRI 2017 mục 18)", "ket_qua"),
                        ("qua_trinh_trung_thanh", "Dữ liệu quá trình theo cơ chế kỳ vọng, trung thành và thích ứng "
                                                  "đã thực hiện (StaRI 2017 mục 19, 22)", "ket_qua"),
                        ("boi_canh_tac_hai", "Thay đổi bối cảnh, tác hại và hệ quả ngoài ý muốn ghi nhận được (StaRI "
                                             "2017 mục 23, 24)", "ket_qua"),
                        ("nguon_luc_nhom_nho", "Nguồn lực/chi phí thực tế của chiến lược và can thiệp; tính đại diện "
                                               "và kết cục của nhóm nhỏ, kể cả nhóm nghiên cứu lồng (StaRI 2017 mục "
                                               "20, 21)", "ket_qua")),
    "nguon_phuong_phap": (_STARI, _ITS, _TURNER_ITS),
})

#: 16/12/2026 — MÔ PHỎNG THỬ NGHIỆM ĐÍCH (target trial emulation) bằng dữ liệu quan sát. Khung hai bước (Hernán & Robins
#: 2016): (1) đặc tả đề cương của thử nghiệm ngẫu nhiên thực dụng giả định trả lời câu hỏi nhân quả, (2) ánh xạ từng
#: thành phần sang dữ liệu quan sát. TARGET 2025 phạm vi «parallel group, individually randomized target trial, with
#: adjustment for baseline confounders» ⇒ kế thừa bộ máy IPTW (`propensity_weighting`: điểm xu hướng, cân bằng, hiệu
#: nguy cơ biên kèm tỷ số nguy cơ — đủ thước đo tuyệt đối và tương đối của TARGET 6f/13). TARGET tự nhận là hướng dẫn
#: ĐỘC LẬP («intended as a standalone reporting guideline») ⇒ K17/K18 chấm TARGET THAY STROBE/RECORD của mã chuỗi
#: (`kiem_chuan_de_cuong_theo_muc._THAY_BOI_BIEN_THE`), như CARE/ACCORD. Mỗi cặp «đặc tả | mô phỏng» là MỘT mục sổ —
#: hai cột của TARGET mục 6–7 phải đứng cạnh nhau mới thấy chỗ ánh xạ chưa khớp.
BIEN_THE["target_trial_emulation"] = _ke_thua("propensity_weighting", {
    "ten": "mô phỏng thử nghiệm đích bằng dữ liệu quan sát (target trial emulation), phân tích bằng IPTW",
    "nhan_thiet_ke": ("Nghiên cứu quan sát mô phỏng thử nghiệm đích, hiệu chỉnh nhiễu nền bằng trọng số nghịch đảo xác "
                      "suất điều trị (Observational study emulating a target trial with inverse probability of "
                      "treatment weighting)"),
    "chuan_bao_cao": (_TARGET,),
    "ghi_chu_chuan": ("TARGET 2025 cho toàn bộ báo cáo — hướng dẫn độc lập, thay STROBE/RECORD của mã chuỗi; đặc tả "
                      "thử nghiệm đích (mục 6a–h) đặt cạnh mô phỏng bằng dữ liệu quan sát (mục 7a–h)"),
    "muc": (("ly_do_mo_phong", "Lý do mô phỏng thử nghiệm đích bằng dữ liệu sẵn có và thử nghiệm ngẫu nhiên đã định "
                               "hướng thiết kế thử nghiệm đích, nếu có (TARGET 2025 mục 4)"),
            ("cau_hoi_nhan_qua", "Câu hỏi nhân quả theo đề cương thử nghiệm đích: quần thể đích, các chiến lược điều "
                                 "trị so sánh, mốc kết thúc theo dõi, kết cục (TARGET 2025 mục 3)"),
            ("nguon_du_lieu", "Nguồn dữ liệu: mục đích thu thập ban đầu, loại dữ liệu, địa bàn, bối cảnh, giai đoạn; "
                              "cách liên kết hoặc gộp nguồn nếu có (TARGET 2025 mục 5)"),
            ("tieu_chuan_thu_nghiem_dich", "Tiêu chuẩn chọn của thử nghiệm đích và cách vận hành bằng dữ liệu (mã chẩn "
                                           "đoán, khoảng rửa thuốc), kể cả chỗ ánh xạ chưa khớp (TARGET 2025 mục 6a, "
                                           "7a)"),
            ("chien_luoc_dieu_tri", "Các chiến lược điều trị so sánh (thuốc, liều, thời gian, quy tắc khởi trị và "
                                    "ngừng, khoảng ân hạn) và cách xác định từ dữ liệu (mã thuốc, đơn cấp) (TARGET "
                                    "2025 mục 6b, 7b)"),
            ("phan_nhom_moc_khoi_dau", "Phân nhóm và mốc khởi đầu theo dõi: thử nghiệm đích phân bổ ngẫu nhiên, người "
                                       "tham gia biết chiến lược mình nhận; bản mô phỏng xếp mỗi người vào một chiến "
                                       "lược tại mốc 0 trùng lúc đủ tiêu chuẩn; mốc và lý do kết thúc theo dõi "
                                       "(TARGET 2025 mục 6c–6d, 7c–7d)"),
            ("ket_cuc_thu_nghiem_dich", "Kết cục của thử nghiệm đích, thời điểm đo và cách xác định từ dữ liệu (mã, "
                                        "thuật toán, kiểm định độ chính xác) (TARGET 2025 mục 6e, 7e)"),
            ("tuong_phan_nhan_qua", "Tương phản nhân quả quan tâm (hiệu ứng theo ý định điều trị và/hoặc theo đề "
                                    "cương) và cách vận hành, kèm thước đo hiệu ứng tuyệt đối và tương đối; cách xử lý "
                                    "biến cố cạnh tranh (TARGET 2025 mục 6f, 7f)"),
            ("gia_dinh_dinh_danh", "Giả định định danh từng ước lượng đích (hoán đổi có điều kiện theo biến nền — "
                                   "không nhiễu không đo được, tính dương, chiến lược đủ rõ) và cách vận hành các biến "
                                   "liên quan (TARGET 2025 mục 6g, 7g)"),
            ("phan_tich_bo_sung_mo_phong", "Phân tích bổ sung đánh giá độ vững của kết quả trước cách vận hành, giả "
                                           "định và phân tích (kết cục chứng âm, phân tích sai lệch định lượng) "
                                           "(TARGET 2025 mục 7h)")),
    # mục in ĐÚNG phần mà TARGET chấm (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`): lý do mô phỏng ở Tổng quan (mục 4),
    # câu hỏi nhân quả cạnh câu hỏi nghiên cứu (3), tiêu chuẩn chọn ở 4.x.1 (6a/7a), chiến lược điều trị ở mục phơi
    # nhiễm (6b/7b), kết cục và giả định định danh ở Biến số (6e/7e, 6g/7g); nguồn dữ liệu, phân nhóm–mốc 0, tương phản
    # nhân quả, phân tích bổ sung giữ ở 4.1 Thiết kế
    "muc_tai_tong_quan": ("ly_do_mo_phong",),
    "muc_tai_cau_hoi": ("cau_hoi_nhan_qua",),
    "muc_tieu_chuan_chon": ("tieu_chuan_thu_nghiem_dich",),
    "muc_tai_phoi_nhiem": ("chien_luoc_dieu_tri",),
    "muc_tai_bien_so": ("ket_cuc_thu_nghiem_dich", "gia_dinh_dinh_danh"),
    # TARGET 2025 mục 1b (tóm tắt nêu nguồn dữ liệu dùng để mô phỏng) — dòng nhãn đậm ở tóm tắt bản thảo G7
    "muc_tai_tom_tat": ("nguon_du_lieu",),
    # TARGET 10, 11, 16: điều chỉ biết SAU khi chạy trên dữ liệu — lời khai tác giả G7
    # (`gate_params.G7.bien_the_bao_cao`)
    "bao_cao_can_so": ("theo_doi_thuc_te", "du_lieu_thieu_thuc_te"),
    "bao_cao_tac_gia": (("theo_doi_thuc_te", "Thời gian theo dõi và số người kết thúc theo dõi theo từng lý do (mất "
                                             "dấu, tử vong, hết hạn) ở mỗi chiến lược (TARGET 2025 mục 10)", "ket_qua"),
                        ("du_lieu_thieu_thuc_te", "Tần suất dữ liệu thiếu ở mọi biến vận hành đề cương thử nghiệm "
                                                  "đích, theo từng chiến lược (TARGET 2025 mục 11)", "ket_qua"),
                        ("khac_biet_dich_mo_phong", "Khác biệt giữa thử nghiệm đích và bản mô phỏng, thành phần ánh xạ "
                                                    "chưa trọn và mức hợp lý của giả định không nhiễu không đo được "
                                                    "(TARGET 2025 mục 16)", "ban_luan_ap_dung")),
    "nguon_phuong_phap": (_TARGET, _HERNAN_ROBINS_2016, _AUSTIN_STUART_2015, _AUSTIN_2009, _LUNCEFORD_2004),
})

#: 17/12/2026 — DƯỢC DỊCH TỄ HỌC TRÊN DỮ LIỆU THU THẬP THƯỜNG QUY (pharmacoepidemiology, RECORD-PE 2018). Câu hỏi hiệu
#: quả/an toàn của thuốc trong thực hành, trả lời bằng hồ sơ điện tử và đơn cấp phát. Thiết kế chuẩn của ngành là người
#: dùng MỚI so với người dùng mới một thuốc SO SÁNH HOẠT CHẤT cùng chỉ định (Ray 2003; Lund 2015) — giảm nhiễu do chỉ
#: định và sai lệch người đang dùng — hiệu chỉnh nhiễu còn lại bằng điểm xu hướng ⇒ kế thừa bộ máy IPTW
#: (`propensity_weighting`). RECORD-PE là phần mở rộng của RECORD/STROBE ⇒ K17/K18 CỘNG 15 mục RECORD-PE, giữ STROBE
#: 2007 và RECORD 2015 (RECORD bật theo điều kiện dữ liệu thường quy — mục sổ của biến thể luôn nêu nguồn đơn thuốc).
#: Mỗi nhóm mục RECORD-PE in ĐÚNG phần mà K17 chấm (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`).
BIEN_THE["pharmacoepi_rwd"] = _ke_thua("propensity_weighting", {
    "ten": ("dược dịch tễ học trên dữ liệu thu thập thường quy — người dùng mới, so sánh hoạt chất (active comparator, "
            "new user), phân tích bằng IPTW"),
    "nhan_thiet_ke": ("Nghiên cứu thuần tập hồi cứu dược dịch tễ học trên dữ liệu thu thập thường quy, thiết kế người "
                      "dùng mới – so sánh hoạt chất, hiệu chỉnh nhiễu bằng trọng số nghịch đảo xác suất điều trị "
                      "(Pharmacoepidemiological active-comparator new-user cohort study using routinely collected "
                      "health data)"),
    "chuan_bao_cao": (_RECORD_PE,),
    "ghi_chu_chuan": ("RECORD-PE 2018 CỘNG vào STROBE 2007 + RECORD 2015 (phần mở rộng, không thay): định nghĩa phơi "
                      "nhiễm thuốc, cửa sổ phơi nhiễm, nhóm so sánh, hệ thống y tế sinh ra hồ sơ thuốc, kiểm giả định, "
                      "nhiều thiết kế/cách phân tích, mức ghi nhận thuốc của cơ sở dữ liệu, nhiễu do chỉ định"),
    "muc": (("thiet_ke_duoc_dich_te", "Thiết kế cụ thể và các đặc điểm thiết kế (người dùng mới, so sánh hoạt chất, "
                                      "khoảng rửa thuốc), nêu rõ nếu dùng nhiều thiết kế (RECORD-PE 4.a)"),
            ("so_do_thiet_ke", "Sơ đồ thiết kế minh hoạ khoảng rửa thuốc, mốc khởi đầu, cửa sổ đo hiệp biến, cửa sổ "
                               "phơi nhiễm, độ trễ và giai đoạn theo dõi (RECORD-PE 4.b)"),
            ("tieu_chuan_vao_nghien_cuu", "Tiêu chuẩn vào nghiên cứu theo thứ tự áp dụng để xác định quần thể; giới "
                                          "hạn theo chỉ định; mỗi người vào một lần hay nhiều lần (RECORD-PE 6.1.a)"),
            ("dinh_nghia_phoi_nhiem_thuoc", "Cách xây dựng định nghĩa phơi nhiễm thuốc và nguồn dữ liệu cung cấp thông "
                                            "tin dùng thuốc của từng người (RECORD-PE 7.1.a, 7.1.b)"),
            ("cua_so_phoi_nhiem", "Cửa sổ thời gian một người được coi là phơi nhiễm và lý do chọn; mức cắt trái hoặc "
                                  "kiểm duyệt trái; cách quy biến cố cho phơi nhiễm hiện tại, trước đây, từng dùng "
                                  "hay tích luỹ (RECORD-PE 7.1.c, 7.1.d, 7.1.e)"),
            ("nhom_so_sanh_hoat_chat", "Nhóm so sánh và lý do chọn; cách xử lý người có hơn một phơi nhiễm thuốc liên "
                                       "quan trong giai đoạn nghiên cứu (RECORD-PE 7.1.f, 7.1.g)"),
            ("he_thong_y_te_nguon_don", "Hệ thống y tế và cơ chế sinh ra hồ sơ phơi nhiễm thuốc; nơi kê đơn thuốc "
                                        "quan tâm (RECORD-PE 8.a)"),
            ("kiem_gia_dinh_phan_tich", "Phương pháp kiểm các giả định của phân tích đã được thoả (RECORD-PE "
                                        "12.1.a)"),
            ("nhieu_cach_phan_tich", "Mô tả và biện minh việc dùng nhiều thiết kế, đặc điểm thiết kế hoặc cách phân "
                                     "tích (RECORD-PE 12.1.b)")),
    # mục in ĐÚNG phần mà RECORD-PE chấm (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`): tiêu chuẩn vào ở 4.x.1 (6.1.a),
    # định nghĩa phơi nhiễm, cửa sổ và nhóm so sánh ở mục phơi nhiễm (7.1.a–g); thiết kế, sơ đồ, hệ thống y tế, kiểm giả
    # định và nhiều cách phân tích giữ ở 4.1 Thiết kế
    "muc_tieu_chuan_chon": ("tieu_chuan_vao_nghien_cuu",),
    "muc_tai_phoi_nhiem": ("dinh_nghia_phoi_nhiem_thuoc", "cua_so_phoi_nhiem", "nhom_so_sanh_hoat_chat"),
    # RECORD 1.1 (tóm tắt nêu loại dữ liệu và tên cơ sở dữ liệu) — dòng nhãn đậm ở tóm tắt bản thảo G7
    "muc_tai_tom_tat": ("he_thong_y_te_nguon_don",),
    # RECORD-PE 19.1.a, 20.a: bàn luận chỉ viết được SAU khi chạy dữ liệu — lời khai tác giả G7
    # (`gate_params.G7.bien_the_bao_cao`)
    "bao_cao_tac_gia": (("muc_ghi_nhan_thuoc", "Mức cơ sở dữ liệu ghi nhận đầy đủ phơi nhiễm thuốc quan tâm (thuốc "
                                               "mua ngoài, cấp phát ngoài hệ thống) (RECORD-PE 19.1.a)",
                         "ban_luan_ap_dung"),
                        ("nhieu_do_chi_dinh", "Khả năng nhiễu do chỉ định, chống chỉ định, mức nặng của bệnh hoặc sai "
                                              "lệch chọn (người tuân thủ khoẻ mạnh, người bệnh ngừng thuốc) là giải "
                                              "thích thay thế cho kết quả (RECORD-PE 20.a)", "ban_luan_ap_dung")),
    "nguon_phuong_phap": (_RECORD_PE, _RAY_2003, _LUND_2015, _AUSTIN_STUART_2015, _AUSTIN_2009, _LUNCEFORD_2004),
    # SAP §6 của bộ máy IPTW + cách xử lý người MẤT DẤU (STROBE 12d; RECORD-PE 7.1.c kiểm duyệt): dữ liệu thường quy
    # kết thúc theo dõi khi người bệnh không còn đến khám — kết cục ở mốc đánh giá không xác định được, bộ máy chạy ca
    # đầy đủ ⇒ khai thẳng, báo số người mất dấu từng nhóm. Câu chiến lược giữ «phân tích chính là complete case»
    # (`hop_dong_sap._du_lieu_thieu` đọc câu này)
    "sap_g4": {**BIEN_THE["propensity_weighting"]["sap_g4"], "du_lieu_thieu": (
        ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — mô hình điểm xu hướng và mô hình kết cục "
         "có trọng số chạy trên người đủ kết cục, nhóm và các biến gây nhiễu, không điền khuyết; người mất dấu (không "
         "còn lần khám nào trong 12 tháng) trước mốc đánh giá kết cục mà chưa có biến cố thì thiếu kết cục nên không "
         "vào phân tích chính; báo cáo số người thiếu từng biến, số người mất dấu từng nhóm và so đặc điểm lúc vào "
         "của người thiếu với người đủ dữ liệu"),
        BIEN_THE["propensity_weighting"]["sap_g4"]["du_lieu_thieu"][1])},
})

#: 17/12/2026 — BỆNH–CHỨNG LỒNG TRONG THUẦN TẬP (nested case–control). Ca là mọi biến cố mới phát sinh trong một
#: thuần tập nguồn đã xác định; với mỗi ca, chứng được chọn ngẫu nhiên trong số người của thuần tập CÒN NGUY CƠ tại ngày
#: biến cố của ca (lấy mẫu tập nguy cơ — incidence density sampling), kể cả người về sau thành ca (Ernster 1994; Lubin &
#: Gail 1984). Mỗi ca cùng các chứng của nó là một bộ ghép ⇒ chạy NGUYÊN bộ máy bệnh–chứng ghép cặp cá thể của mã chuỗi
#: (cỡ mẫu Dupont 1988, hồi quy logistic có điều kiện theo `ma_bo_ghep`) — không bộ tính, không SAP §4 riêng. Báo cáo
#: theo STROBE 2007 của mã chuỗi (mục 6a nguồn ca và cách chọn chứng, 6b tiêu chí ghép và số chứng mỗi ca, 12d cách xử
#: lý ghép); mỗi mục in ĐÚNG phần K17 chấm (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`).
BIEN_THE["nested_case_control"] = {
    "ten": "bệnh–chứng lồng trong thuần tập (nested case–control), chứng lấy theo tập nguy cơ",
    "ma_chuoi": ("case_control",),
    "nhan_thiet_ke": "Nghiên cứu bệnh–chứng lồng trong thuần tập (Nested case–control study)",
    "chuan_bao_cao": (),
    "ghi_chu_chuan": ("STROBE 2007 của mã chuỗi bệnh–chứng (mục 6a nguồn ca và cách chọn chứng trong thuần tập nguồn, "
                      "6b tiêu chí ghép và số chứng mỗi ca, 12d cách xử lý ghép trong phân tích)"),
    # ROBINS-E viết cho thuần tập; bản riêng cho bệnh–chứng chưa phát hành (tóm tắt Higgins 2024) ⇒ nói rõ phạm vi
    "danh_gia_sai_lech": ("ROBINS-E (PMID 38555664) cho ước lượng của thuần tập nguồn — công cụ viết cho thuần tập, "
                          "bản riêng cho bệnh–chứng chưa phát hành",),
    "muc": (("thuan_tap_nguon", "Thuần tập nguồn sinh ra ca và chứng — quần thể, cách vào thuần tập, giai đoạn và cách "
                                "theo dõi; dữ liệu phơi nhiễm được ghi trong thuần tập (STROBE 2007 mục 5, 6a)"),
            ("dinh_nghia_ca_ngay_chi_diem", "Xác định ca trong thuần tập — mọi biến cố mới trong giai đoạn theo dõi, "
                                            "tiêu chí chẩn đoán và ngày chỉ điểm của mỗi ca (STROBE 2007 mục 6a)"),
            ("lay_mau_tap_nguy_co", "Chọn chứng theo tập nguy cơ — người của thuần tập chưa có biến cố tại ngày chỉ "
                                    "điểm của ca, kể cả người về sau thành ca; một người có thể làm chứng cho hơn một "
                                    "ca (STROBE 2007 mục 6a)"),
            ("tieu_chi_ghep_so_chung", "Tiêu chí ghép và số chứng cho mỗi ca — thời gian theo dõi hoặc thời điểm lịch "
                                       "cùng các biến ghép khác (STROBE 2007 mục 6b)"),
            ("phoi_nhiem_truoc_ngay_chi_diem", "Đo phơi nhiễm trước ngày chỉ điểm — từ dữ liệu thuần tập ghi trước "
                                               "biến cố, cùng cửa sổ và cùng cách đo cho ca và các chứng của ca "
                                               "(STROBE 2007 mục 7, 8)"),
            ("phan_tich_tap_nguy_co", "Phân tích theo tập nguy cơ — phân tích có điều kiện theo bộ ghép và ý nghĩa "
                                      "của tỷ số chênh với thuần tập nguồn (STROBE 2007 mục 12d)")),
    # mục in ĐÚNG phần mà STROBE chấm: xác định ca, chọn chứng theo tập nguy cơ và tiêu chí ghép ở 4.x.1 «Tiêu chuẩn
    # lựa chọn» (6a/6b); đo phơi nhiễm ở mục phơi nhiễm (7, 8); thuần tập nguồn và phân tích theo tập nguy cơ ở 4.1
    "muc_tieu_chuan_chon": ("dinh_nghia_ca_ngay_chi_diem", "lay_mau_tap_nguy_co", "tieu_chi_ghep_so_chung"),
    "muc_tai_phoi_nhiem": ("phoi_nhiem_truoc_ngay_chi_diem",),
    "co_mau": "chuoi", "nguon_co_mau": (),
    "nguon_phuong_phap": (_ERNSTER_1994, _LUBIN_GAIL_1984, _ESSEBAG_2003),
    # 25/12/2026 (đọc bài giả lập như phản biện): bài ghi «786 người được đưa vào phân tích» trong khi chính cách lấy
    # mẫu cho một người vào nhiều bộ ghép ⇒ nói rõ số đếm theo lượt chọn
    "ban_thao_g7": {"cau_cuoi_luong": (
        "Chứng được chọn theo tập nguy cơ nên một người có thể vào hơn một bộ ghép (làm chứng cho nhiều ca, hoặc làm "
        "chứng rồi về sau thành ca); các con số ở đoạn này đếm theo lượt chọn vào bộ ghép.")},
}

#: 17/12/2026 — CA BẮT CHÉO (case-crossover, loại 9/23). Chỉ gồm CA: phơi nhiễm trong cửa sổ nguy cơ ngay trước biến
#: cố của mỗi ca được so với phơi nhiễm của CHÍNH người đó ở các cửa sổ đối chứng cùng độ dài trước đó (Maclure 1991).
#: Hợp khi phơi nhiễm gián đoạn, hiệu ứng tức thời và thoáng qua, biến cố khởi phát đột ngột (Maclure & Mittleman
#: 2000). Mỗi người là một bộ ghép (một cửa sổ nguy cơ + M cửa sổ đối chứng) ⇒ chạy NGUYÊN bộ máy bệnh–chứng ghép cặp cá
#: thể của mã chuỗi (cỡ mẫu Dupont 1988 với M cửa sổ đối chứng mỗi ca, hồi quy logistic có điều kiện theo `ma_bo_ghep`
#: = mã người) — không bộ tính, không SAP §4 riêng. Đặc điểm không đổi theo thời gian của người bệnh tự triệt tiêu; hiệp
#: biến trong mô hình chỉ là đặc điểm ĐỔI theo cửa sổ. Báo cáo theo STROBE 2007 của mã chuỗi (6a nguồn ca và cách chọn
#: thời gian đối chứng, 6b tiêu chí ghép và số cửa sổ đối chứng mỗi ca, 12d cách xử lý ghép); mỗi mục in ĐÚNG phần K17
#: chấm (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`).
BIEN_THE["case_crossover"] = {
    "ten": "ca bắt chéo (case-crossover), mỗi ca tự đối chứng qua các cửa sổ thời gian",
    "ma_chuoi": ("case_control",),
    "nhan_thiet_ke": "Nghiên cứu ca bắt chéo (Case-crossover study)",
    "chuan_bao_cao": (),
    "ghi_chu_chuan": ("STROBE 2007 của mã chuỗi bệnh–chứng (mục 6a nguồn ca và cách chọn thời gian đối chứng, 6b tiêu "
                      "chí ghép và số cửa sổ đối chứng mỗi ca, 12d cách xử lý ghép trong phân tích)"),
    # ROBINS-E viết cho thuần tập; chưa có bản cho thiết kế chỉ gồm ca ⇒ nói rõ phạm vi, nêu hai sai lệch riêng
    "danh_gia_sai_lech": ("ROBINS-E (PMID 38555664) — công cụ viết cho thuần tập, chưa có bản riêng cho thiết kế chỉ "
                          "gồm ca; đánh giá thêm sai lệch do xu hướng phơi nhiễm theo thời gian và do chọn thời gian "
                          "đối chứng (Janes 2005)",),
    "muc": (("nguon_ca_ngay_chi_diem", "Nguồn ca và ngày chỉ điểm — biến cố khởi phát đột ngột, tiêu chí chẩn đoán và "
                                       "ngày khởi phát của mỗi ca; nghiên cứu chỉ gồm ca, không chọn người chứng "
                                       "(STROBE 2007 mục 5, 6a)"),
            ("cua_so_nguy_co", "Cửa sổ nguy cơ — độ dài và vị trí ngay trước ngày chỉ điểm, căn cứ thời gian cảm ứng "
                               "và thời gian tác dụng của phơi nhiễm (STROBE 2007 mục 7)"),
            ("cua_so_doi_chung", "Thời gian đối chứng — số cửa sổ đối chứng mỗi ca, cùng độ dài với cửa sổ nguy cơ, vị "
                                 "trí và khoảng rửa trôi, chiến lược chọn một chiều hay phân tầng thời gian (STROBE "
                                 "2007 mục 6a, 6b)"),
            ("phoi_nhiem_cung_cach", "Đo phơi nhiễm cùng nguồn, cùng định nghĩa cho cửa sổ nguy cơ và mọi cửa sổ đối "
                                     "chứng của cùng người (STROBE 2007 mục 7, 8)"),
            ("gia_dinh_thiet_ke", "Giả định của thiết kế — phơi nhiễm gián đoạn, hiệu ứng thoáng qua, biến cố khởi "
                                  "phát đột ngột, không có xu hướng phơi nhiễm qua các cửa sổ; cách kiểm và phân tích "
                                  "độ nhạy"),
            ("phan_tich_tu_doi_chung", "Phân tích tự đối chứng — logistic có điều kiện theo người (bộ ghép), chỉ "
                                       "hiệu chỉnh đặc điểm đổi theo cửa sổ; đặc điểm không đổi của người bệnh tự "
                                       "triệt tiêu (STROBE 2007 mục 12d)")),
    # mục in ĐÚNG phần mà STROBE chấm: nguồn ca và thời gian đối chứng ở 4.x.1 «Tiêu chuẩn lựa chọn» (6a/6b); cửa sổ
    # nguy cơ và cách đo phơi nhiễm ở mục phơi nhiễm (7, 8); giả định và phân tích tự đối chứng ở 4.1
    "muc_tieu_chuan_chon": ("nguon_ca_ngay_chi_diem", "cua_so_doi_chung"),
    "muc_tai_phoi_nhiem": ("cua_so_nguy_co", "phoi_nhiem_cung_cach"),
    "co_mau": "chuoi", "nguon_co_mau": (),
    "nguon_phuong_phap": (_MACLURE_1991, _MACLURE_MITTLEMAN_2000, _MITTLEMAN_1995, _JANES_2005),
    # 24/12/2026 (đọc trọn bài ca bắt chéo): mỗi NGƯỜI là một bộ ghép, các dòng đối chứng là cửa sổ thời gian của chính
    # người đó. Bộ máy bệnh–chứng đếm dòng thành người nên hồ sơ đạo đức, bản đăng ký, đề cương, SAP và bài báo của một
    # nghiên cứu tuyển 298 người đều ghi 894 người, kèm 596 «người chứng» không tồn tại. Khoá này bật cách đếm theo
    # người ở G3 (`run_g3_auto.tham_so_ghep_ca_the`) và cho mọi nơi in tên gọi của dòng dữ liệu
    "tu_doi_chung": {"nguoi": "người bệnh", "dong": "cửa sổ thời gian", "ca": "cửa sổ nguy cơ",
                     "chung": "cửa sổ đối chứng"},
    "mau_so_do_luong": "ca_bat_cheo",
    # 24/12/2026: SAP §1 in «Ca bệnh vs chứng, ghép cặp cá thể» và §3 hứa «so sánh đặc điểm nền giữa các nhóm» của
    # bệnh–chứng cho thiết kế không có người chứng; G6 không làm phép so sánh ấy
    "sap_g4": {
        "quan_the_chinh": ("Người bệnh có biến cố, mỗi người tự đối chứng: cửa sổ nguy cơ so với các cửa sổ đối chứng "
                           "của chính người đó; không có nhóm người chứng"),
        "mo_ta": ("Đặc điểm của người bệnh trình bày chung theo người, vì mỗi người tự đối chứng nên không có nhóm để "
                  "so sánh; phơi nhiễm và các đặc điểm đổi theo thời gian trình bày theo cửa sổ nguy cơ và cửa sổ đối "
                  "chứng; KHÔNG kiểm định ý nghĩa trong bảng mô tả"),
    },
    "ban_thao_g7": {"don_vi_co_mau": "người bệnh", "don_vi_luong": "người bệnh",
                    "tieu_de_bang1": "Đặc điểm của người bệnh"},
}

#: 17/12/2026 — CHUỖI CA TỰ ĐỐI CHỨNG (self-controlled case series, loại 10/23). Chỉ gồm CA — người có biến cố trong
#: giai đoạn quan sát định trước; tỷ suất biến cố trong CỬA SỔ NGUY CƠ sau ngày bắt đầu phơi nhiễm được so với tỷ suất ở
#: mọi thời gian còn lại của CHÍNH người đó (Farrington 1995; Whitaker 2006). Khác ca bắt chéo (so PHƠI NHIỄM giữa các
#: cửa sổ trước biến cố, logistic có điều kiện): ở đây so BIẾN CỐ giữa các khoảng thời gian đã biết phơi nhiễm ⇒ bộ máy
#: RIÊNG (`mo_hinh_sccs.py`, họ «sccs» độc quyền của hop_dong_sap): Poisson có điều kiện theo người, offset log độ dài
#: khoảng; cửa sổ trước phơi nhiễm để kiểm phơi nhiễm phụ thuộc biến cố. Mã chuỗi «cohort» (dẫn từ mô hình thuần tập
#: Poisson — Farrington 1995) — báo cáo theo STROBE 2007 của mã chuỗi; mỗi mục in ĐÚNG phần K17 chấm
#: (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`).
BIEN_THE["self_controlled_case_series"] = {
    "ten": "chuỗi ca tự đối chứng (self-controlled case series), một đợt phơi nhiễm mỗi ca",
    "ma_chuoi": ("cohort",),
    "nhan_thiet_ke": "Nghiên cứu chuỗi ca tự đối chứng (Self-controlled case series)",
    "chuan_bao_cao": (),
    "ghi_chu_chuan": ("STROBE 2007 của mã chuỗi thuần tập (mục 6a nguồn ca và giai đoạn quan sát, 7 cửa sổ nguy cơ, "
                      "12a/12d phân tích có điều kiện theo người, 13a số ca) cùng hướng dẫn phương pháp của Whitaker "
                      "2006 (PMID 16220518)"),
    # ROBINS-E viết cho thuần tập; chưa có bản cho thiết kế chỉ gồm ca ⇒ nói rõ phạm vi, nêu các giả định riêng
    "danh_gia_sai_lech": ("ROBINS-E (PMID 38555664) — công cụ viết cho thuần tập, chưa có bản riêng cho thiết kế chỉ "
                          "gồm ca; đánh giá thêm sai lệch do vi phạm giả định riêng của chuỗi ca tự đối chứng — phơi "
                          "nhiễm phụ thuộc biến cố, giai đoạn quan sát bị biến cố cắt ngắn (Whitaker 2006)",),
    "muc": (("nguon_ca_giai_doan_quan_sat", "Nguồn ca và giai đoạn quan sát — biến cố cấp, tiêu chí chẩn đoán và ngày "
                                            "biến cố của mỗi ca; giai đoạn quan sát định trước theo lịch, không phụ "
                                            "thuộc biến cố; chỉ gồm ca có biến cố trong giai đoạn quan sát (Whitaker "
                                            "2006; STROBE 2007 mục 5, 6a)"),
            ("cua_so_nguy_co", "Phơi nhiễm và cửa sổ nguy cơ — ngày bắt đầu phơi nhiễm, độ dài và vị trí cửa sổ nguy "
                               "cơ sau phơi nhiễm, căn cứ cơ chế và thời gian tác dụng (Whitaker 2006; STROBE 2007 "
                               "mục 7)"),
            ("thoi_gian_doi_chung", "Thời gian đối chứng — mọi ngày quan sát ngoài cửa sổ nguy cơ của chính ca, cả "
                                    "trước và sau phơi nhiễm; cửa sổ ngay trước phơi nhiễm tách riêng khi phơi nhiễm "
                                    "có thể bị hoãn hay bị thúc đẩy vì biến cố (Farrington 1995; STROBE 2007 mục 6a)"),
            ("do_cung_cach", "Xác định phơi nhiễm và biến cố từ cùng nguồn dữ liệu, cùng định nghĩa cho mọi khoảng "
                             "thời gian của cùng ca (STROBE 2007 mục 7, 8)"),
            ("gia_dinh_thiet_ke", "Giả định của thiết kế — biến cố không làm đổi phơi nhiễm về sau, biến cố không rút "
                                  "ngắn giai đoạn quan sát, chỉ lấy biến cố đầu tiên; tỷ suất nền coi như không đổi "
                                  "trong giai đoạn quan sát ngắn; cách kiểm và phân tích độ nhạy (Whitaker 2006)"),
            ("phan_tich_tu_doi_chung", "Phân tích tự đối chứng — Poisson có điều kiện theo người, offset log độ dài "
                                       "khoảng, tỷ số tỷ suất (IRR) của cửa sổ nguy cơ so với thời gian đối chứng; "
                                       "đặc điểm không đổi của người bệnh tự triệt tiêu (Farrington 1995; STROBE "
                                       "2007 mục 12a, 12d)"),
            ("mo_ta_chuoi_ca", "Báo cáo số ca trước và sau tiêu chí loại, số ca có phơi nhiễm trong giai đoạn quan "
                               "sát, số biến cố và người–ngày theo từng khoảng (STROBE 2007 mục 13a, 14a)")),
    # mục in ĐÚNG phần STROBE chấm: nguồn ca, giai đoạn quan sát và thời gian đối chứng ở 4.x.1 «Tiêu chuẩn lựa chọn»
    # (6a); cửa sổ nguy cơ và cách đo ở mục phơi nhiễm (7, 8); giả định, phân tích và mô tả chuỗi ca ở 4.1
    "muc_tieu_chuan_chon": ("nguon_ca_giai_doan_quan_sat", "thoi_gian_doi_chung"),
    "muc_tai_phoi_nhiem": ("cua_so_nguy_co", "do_cung_cach"),
    # cỡ mẫu: số ca theo lực của kiểm định Wald trên log IRR, số biến cố trong cửa sổ nguy cơ ~ nhị thức (Whitaker 2006;
    # Farrington 1995) — bộ tính `co_mau_bien_the._tinh_sccs`
    "co_mau": "rieng", "nguon_co_mau": (_WHITAKER_2006, _FARRINGTON_1995),
    "nguon_phuong_phap": (_FARRINGTON_1995, _WHITAKER_2006, _PETERSEN_2016),
    # §4: KHÔNG viết «logistic có điều kiện» (họ logistic_dk — ca bắt chéo), «Cox»/«hazard», «nhị thức âm», «hỗn hợp»,
    # «ngẫu nhiên theo người», «độ nhạy», «tuổi»/«mùa» (ngoài phạm vi), «phân tích gộp». Chữ «chuỗi ca tự đối chứng» là
    # khoá nhận diện họ «sccs» (HO_SAP); «Poisson» trong khối là thành phần của cùng bộ máy.
    "phuong_phap_sap4": ("Phân tích chuỗi ca tự đối chứng (Farrington 1995, PMID 7766778; Whitaker 2006, PMID "
                         "16220518): chỉ dùng dữ liệu ca; hồi quy Poisson có điều kiện theo người với offset log số "
                         "ngày của từng khoảng — cửa sổ nguy cơ sau ngày bắt đầu phơi nhiễm so với thời gian đối chứng "
                         "của chính ca (mọi ngày quan sát còn lại); ước lượng chính là tỷ số tỷ suất (IRR) của cửa sổ "
                         "nguy cơ kèm KTC 95% Wald; đặc điểm không đổi theo thời gian của người bệnh tự triệt tiêu nên "
                         "không đưa vào mô hình. Kiểm phơi nhiễm phụ thuộc biến cố bằng cửa sổ ngay trước phơi nhiễm "
                         "ước lượng thành tham số riêng (Farrington 1995)"),
    "thiet_ke_hinh": "sccs",
    "mau_so_do_luong": "sccs",
    # 17/12/2026 (lượt trọn vòng 3): mã chuỗi «cohort» không có hiệp biến ở ma trận G3 ⇒ đề cương thống nhất G10 in
    # «Yếu tố nhiễu: [CẦN BỔ SUNG]» ⇒ G10-AUTO-09 + AUTO-06 REVIEW. Mỗi ca là đối chứng của chính mình — đặc điểm không
    # đổi tự triệt tiêu trong Poisson có điều kiện theo người (Whitaker 2006) — sự thật cấu trúc, như nhieu_g10 của ITS.
    "nhieu_g10": ("Không hiệu chỉnh hiệp biến giữa người — mỗi ca là đối chứng của chính mình nên mọi đặc điểm không "
                  "đổi trong giai đoạn quan sát tự triệt tiêu trong Poisson có điều kiện theo người; yếu tố thay đổi "
                  "theo thời gian (tuổi, mùa, phơi nhiễm phụ thuộc biến cố) kiểm soát bằng giai đoạn quan sát ngắn và "
                  "cửa sổ trước phơi nhiễm, trình bày ở mục sai lệch"),
    "hinh_2_g10": ("Phân bố ngày biến cố quanh ngày bắt đầu phơi nhiễm và biểu đồ rừng tỷ số tỷ suất (IRR)",
                   "Cột số biến cố theo khoảng 15 ngày tính từ ngày bắt đầu phơi nhiễm (cửa sổ nguy cơ tô đậm); biểu "
                   "đồ rừng IRR của cửa sổ nguy cơ (và cửa sổ trước phơi nhiễm khi có) kèm KTC 95%, trục log; số ca, "
                   "biến cố và người–ngày theo khoảng ghi ở chú thích theo SAP."),
    "sap_g4": {
        # ca không phơi nhiễm trong giai đoạn quan sát chỉ có thời gian đối chứng ⇒ số hạng hợp lý của ca đó bằng 1
        # (không mang thông tin về IRR khi không hiệu chỉnh tuổi) ⇒ mẫu là ca CÓ phơi nhiễm; ô ngày phơi nhiễm trống
        # là dữ liệu thiếu (loại listwise ở G6), không phải «không phơi nhiễm»
        "quan_the": ("Mọi ca có biến cố và có ngày bắt đầu phơi nhiễm trong giai đoạn quan sát định trước, có đủ ngày "
                     "biến cố và độ dài giai đoạn quan sát (ca không phơi nhiễm chỉ có thời gian đối chứng nên không "
                     "mang thông tin về IRR và không thuộc mẫu); ca thiếu mô tả riêng theo SAP §6"),
        "du_lieu_thieu": (
            ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — Poisson có điều kiện chạy trên ca có "
             "đủ ngày biến cố, độ dài giai đoạn quan sát và ngày bắt đầu phơi nhiễm, không điền khuyết; báo cáo số "
             "ca thiếu từng biến; giai đoạn quan sát định trước nên không có mất theo dõi theo nghĩa thuần tập — ca "
             "có giai đoạn quan sát ngắn hơn chỉ đóng góp số ngày đã quan sát"),
            ("MAR theo đặc điểm của ca — thiếu không phụ thuộc thời điểm biến cố so với ngày phơi nhiễm; thiếu ngày "
             "phơi nhiễm phụ thuộc biến cố (MNAR) làm IRR có thể lệch — bàn ở phần hạn chế"),
        ),
        "mo_ta": ("Đặc điểm của chuỗi ca trình bày chung — mỗi ca tự đối chứng nên không có nhóm so sánh — kèm số biến "
                  "cố và người–ngày theo khoảng; KHÔNG kiểm định ý nghĩa trong bảng mô tả"),
        "bang_gia": (  # 25/12/2026: mỗi ca tự đối chứng, không có cột «Phơi nhiễm», «Không phơi nhiễm»
            "**Bảng 1 — Đặc điểm của chuỗi ca (mô tả):**",
            "| Biến | Toàn bộ ca |", "|---|---|", "| Tuổi (năm) | ___ ± ___ |", "| Giới nữ, n (%) | ___ (_) |",
            "| [CẦN thêm biến] | |", "",
            "> Không có cột p: mỗi ca tự đối chứng. Số ca thiếu từng biến ghi ở chú thích bảng.", "",
            "**Bảng 2 — Biến cố và người–ngày theo khoảng thời gian:**",
            "| Khoảng thời gian | Số biến cố | Người–ngày | IRR (95%CI) |", "|---|---|---|---|",
            "| [CẦN KẾT QUẢ THẬT — khoảng nguy cơ và khoảng đối chứng] | | | |"),
    },
    # K18 STROBE 6a «cách theo dõi», 12d «mất theo dõi»; sơ đồ luồng một trục (không nhánh)
    "ban_thao_g7": {
        "don_vi_co_mau": "ca có biến cố", "dong_tu_co_mau": "dữ liệu của",
        "nhan_nhanh_luong": "chuỗi ca",
        "theo_doi": ("mỗi ca được quan sát trong giai đoạn quan sát định trước theo lịch, không phụ thuộc biến cố; "
                     "ngày biến cố và ngày bắt đầu phơi nhiễm trích từ cùng nguồn dữ liệu"),
        "mat_theo_doi": ("giai đoạn quan sát định trước nên không có mất theo dõi theo nghĩa thuần tập; ca có giai "
                         "đoạn quan sát ngắn hơn chỉ đóng góp số ngày đã quan sát, và giả định kết thúc quan sát "
                         "không phụ thuộc biến cố được bàn ở phần hạn chế; số ca trước và sau tiêu chí loại báo cáo ở "
                         "sơ đồ luồng"),
    },
}

#: 17/12/2026 — NGHIÊN CỨU SINH THÁI (ecological study, loại 11/23). Đơn vị phân tích là KHU VỰC (xã/phường, quận,
#: tỉnh) — dữ liệu gộp theo quần thể, không có dữ liệu cá thể: số ca quan sát của khu vực so với số ca KỲ VỌNG chuẩn hoá
#: gián tiếp theo tuổi–giới, theo MỨC phơi nhiễm của khu vực (Morgenstern 1995). Mã chuỗi cắt ngang phân tích theo NGƯỜI
#: (tỷ lệ, hồi quy trên từng người) ⇒ bộ máy RIÊNG (`mo_hinh_sinh_thai.py`, họ «sinh_thai» độc quyền của hop_dong_sap):
#: nhị thức âm với offset log số ca kỳ vọng, tỷ số tỷ suất mỗi Δ đơn vị phơi nhiễm, quasi-Poisson bổ sung, VIF, SMR theo
#: tam phân vị. Chưa có chuẩn báo cáo riêng cho nghiên cứu sinh thái (Dufault & Klar 2011 kêu gọi xây dựng) ⇒ báo cáo
#: theo STROBE 2007 của mã chuỗi cắt ngang; suy luận dừng ở mức khu vực (ngụy biện sinh thái — Greenland & Robins 1994).
BIEN_THE["ecological"] = {
    "ten": "nghiên cứu sinh thái (ecological study), nhiều khu vực, một giai đoạn",
    "ma_chuoi": ("cross_sectional",),
    "nhan_thiet_ke": "Nghiên cứu sinh thái (Ecological study)",
    "chuan_bao_cao": (),
    "ghi_chu_chuan": ("STROBE 2007 của mã chuỗi cắt ngang (mục 5 bối cảnh, 6a khung khu vực, 7–8 phơi nhiễm, kết cục "
                      "và số ca kỳ vọng, 12a mô hình, 13a số khu vực) — chưa có chuẩn báo cáo riêng cho nghiên cứu "
                      "sinh thái (Dufault & Klar 2011, PMID 21940800); khái niệm và phương pháp theo Morgenstern "
                      "1995 (PMID 7639884)"),
    # ROBINS-E viết cho nghiên cứu có dữ liệu cá thể ⇒ nói rõ phạm vi, nêu sai lệch riêng của dữ liệu gộp
    "danh_gia_sai_lech": ("ROBINS-E (PMID 38555664) — công cụ viết cho nghiên cứu quan sát có dữ liệu cá thể, chưa có "
                          "bản riêng cho dữ liệu gộp; đánh giá thêm sai lệch sinh thái và giữa các cấp, nhiễu cấp khu "
                          "vực, phân loại sai phơi nhiễm trong khu vực, đa cộng tuyến (Morgenstern 1995; Greenland & "
                          "Robins 1994)",),
    "muc": (("don_vi_khu_vuc", "Đơn vị khu vực và khung mẫu — cấp hành chính, số khu vực của địa bàn, tiêu chí đưa "
                               "vào và loại khu vực (thiếu dân số hay số liệu phơi nhiễm); đơn vị phân tích là khu "
                               "vực, không phải người (Morgenstern 1995; STROBE 2007 mục 5, 6a)"),
            ("phoi_nhiem_khu_vuc", "Phơi nhiễm khu vực — định nghĩa, nguồn dữ liệu gộp, giai đoạn đo so với giai đoạn "
                                   "kết cục (độ trễ), đơn vị Δ dùng để trình bày tỷ số tỷ suất (STROBE 2007 mục 7, 8)"),
            ("ket_cuc_ky_vong", "Kết cục và số ca kỳ vọng — định nghĩa ca và nguồn đếm; số ca kỳ vọng chuẩn hoá gián "
                                "tiếp theo tuổi–giới (dân số khu vực theo nhóm tuổi–giới × tỷ suất chuẩn), nêu rõ dân "
                                "số chuẩn và nguồn tỷ suất chuẩn (Dufault & Klar 2011; STROBE 2007 mục 7, 8)"),
            ("hiep_bien_khu_vuc", "Hiệp biến cấp khu vực — chọn theo sơ đồ nhân quả cấp khu vực, nguồn số liệu, đánh "
                                  "giá đa cộng tuyến bằng hệ số phóng đại phương sai (Morgenstern 1995; STROBE "
                                  "2007 mục 7, 12a)"),
            ("nguy_bien_sinh_thai", "Ngụy biện sinh thái và sai lệch giữa các cấp — kết luận dừng ở mức khu vực; liên "
                                    "quan khu vực không suy ra nguy cơ của từng người; nêu ở phần hạn chế (Greenland & "
                                    "Robins 1994; Dufault & Klar 2011)"),
            ("phan_tich_sinh_thai", "Phân tích — hồi quy nhị thức âm theo khu vực với offset log số ca kỳ vọng, tỷ số "
                                    "tỷ suất mỗi Δ đơn vị phơi nhiễm, kiểm quá phân tán so với Poisson, quasi-Poisson "
                                    "bổ sung; SMR theo tam phân vị phơi nhiễm (Gardner 1995; STROBE 2007 mục 12a)")),
    # mục in ĐÚNG phần STROBE chấm: khung khu vực ở 4.x.1 «Tiêu chuẩn lựa chọn» (6a)
    "muc_tieu_chuan_chon": ("don_vi_khu_vuc",),
    # cỡ mẫu: số khu vực theo lực Wald của nhị thức âm (Lyles 2007), hiệu chỉnh hiệp biến 1/(1 − R²) (Hsieh 1998) — bộ
    # tính `co_mau_bien_the._tinh_sinh_thai`
    "co_mau": "rieng", "nguon_co_mau": (_LYLES_2007, _HSIEH_1998),
    "nguon_phuong_phap": (_MORGENSTERN_1995, _GREENLAND_ROBINS_1994, _DUFAULT_KLAR_2011, _GARDNER_1995),
    # đơn miễn đồng thuận (TT43/2024 Điều 7 khoản 1 điểm b) — số liệu gộp theo khu vực, không có dữ liệu cá thể
    "ly_do_mien_dong_thuan": ("Đề tài chỉ dùng số liệu gộp theo khu vực (số ca, dân số theo tuổi–giới, tỷ lệ phơi "
                              "nhiễm của khu vực) từ thống kê thường quy — không có dữ liệu cá thể, không liên hệ và "
                              "không can thiệp trên người nào. Lấy đồng thuận là không khả thi và nguy cơ là tối "
                              "thiểu."),
    # §4: KHÔNG viết «độ nhạy», «nếu/khi … quá phân tán» trong câu có Poisson + nhị thức âm (mẫu chọn mô hình theo quá
    # phân tán — NGOÀI phạm vi), «Cox», «logistic», «đa mức», «không gian», «chuỗi thời gian», «phân tích gộp», «đo lặp»
    # (khoá họ khác/ngoài phạm vi — hop_dong_sap). Cụm «nghiên cứu sinh thái» là khoá nhận diện họ «sinh_thai» (HO_SAP).
    "phuong_phap_sap4": ("Phân tích nghiên cứu sinh thái (Morgenstern 1995, PMID 7639884): đơn vị phân tích là khu "
                         "vực, mỗi khu vực một dòng dữ liệu gộp. Hồi quy nhị thức âm NB2 liên kết log trên số ca quan "
                         "sát của khu vực với offset log số ca kỳ vọng chuẩn hoá gián tiếp theo tuổi–giới; ước lượng "
                         "chính là tỷ số tỷ suất cho mỗi Δ đơn vị phơi nhiễm khu vực (Δ định trước), kèm KTC 95% Wald "
                         "trên thang log, hiệu chỉnh hiệp biến cấp khu vực định trước; θ ước lượng hợp lý cực đại. Báo "
                         "kèm kiểm định tỷ số hợp lý nhị thức âm so với Poisson, phân tích bổ sung quasi-Poisson (sai "
                         "số chuẩn nhân căn φ Pearson — Gardner 1995, PMID 7501743), hệ số phóng đại phương sai của "
                         "phơi nhiễm và hiệp biến, và SMR (số ca quan sát chia số ca kỳ vọng) theo tam phân vị phơi "
                         "nhiễm kèm KTC 95% chính xác. Kết luận dừng ở mức khu vực — không suy ra nguy cơ cá thể "
                         "(Greenland & Robins 1994, PMID 8178788)"),
    "thiet_ke_hinh": "sinh_thai",
    "mau_so_do_luong": "sinh_thai",
    "nhieu_g10": ("Hiệp biến cấp khu vực định trước đưa vào mô hình nhị thức âm, kiểm đa cộng tuyến bằng hệ số phóng "
                  "đại phương sai; tuổi và giới kiểm soát qua số ca kỳ vọng chuẩn hoá gián tiếp; nhiễu cấp cá thể và "
                  "sai lệch sinh thái không kiểm soát được bằng dữ liệu gộp — trình bày ở mục sai lệch và hạn chế"),
    "hinh_2_g10": ("Phân bố SMR khu vực và biểu đồ rừng tỷ số tỷ suất",
                   "Biểu đồ cột phân bố SMR (số ca quan sát chia số ca kỳ vọng) của từng khu vực; biểu đồ rừng tỷ số "
                   "tỷ suất mỗi Δ đơn vị phơi nhiễm (nhị thức âm và quasi-Poisson) kèm KTC 95%, trục log; SMR theo tam "
                   "phân vị phơi nhiễm ghi ở bảng theo SAP."),
    # «Không áp dụng — …» mở đầu: bộ kiểm K17 đọc là phủ định (STROBE 7 không đòi biến điều chỉnh tác động)
    "tuong_tac_sap7": ("Không áp dụng — mô hình chính không có số hạng tương tác và không phân tích nhóm nhỏ cấp cá "
                       "thể vì dữ liệu gộp theo khu vực không có đặc điểm từng người"),
    "sap_g4": {
        "quan_the": ("Mọi khu vực trong khung mẫu của địa bàn nghiên cứu có đủ số ca quan sát, số ca kỳ vọng, mức phơi "
                     "nhiễm và hiệp biến khu vực; khu vực thiếu số liệu báo ở sơ đồ luồng kèm lý do"),
        "du_lieu_thieu": (
            ("phân tích chính là complete case (khu vực đầy đủ) cho dữ liệu thiếu — mô hình chạy trên khu vực có đủ số "
             "ca, số ca kỳ vọng, phơi nhiễm và hiệp biến, không điền khuyết; báo cáo số khu vực thiếu từng biến"),
            ("MCAR — khu vực thiếu số liệu do lịch báo cáo thống kê, không phụ thuộc mức bệnh của khu vực; bàn ở phần "
             "hạn chế"),
        ),
        "quan_the_chinh": ("Mọi khu vực đủ số liệu trong khung mẫu; đơn vị phân tích là từng khu vực — dữ liệu gộp, "
                           "không có dữ liệu cá thể"),
        "trinh_bay": ("tỷ số tỷ suất mỗi Δ đơn vị phơi nhiễm kèm KTC 95% (nhị thức âm, quasi-Poisson đặt cạnh); SMR "
                      "theo tam phân vị phơi nhiễm kèm KTC 95%; không báo p-value đơn độc"),
        "mo_ta": ("Mô tả các khu vực (dân số, số ca quan sát, số ca kỳ vọng, SMR, phơi nhiễm và hiệp biến khu vực: "
                  "trung vị, khoảng tứ phân vị, giá trị nhỏ nhất và lớn nhất); không có bảng đặc điểm người tham gia"),
        # §11: khung của mã chuỗi cắt ngang là «Tỷ lệ (%)» theo NGƯỜI — dữ liệu khu vực cần bảng riêng. Ô kết quả là
        # [CẦN KẾT QUẢ THẬT] — không bịa số.
        "bang_gia": (
            "**Bảng 1 — Đặc điểm các khu vực (đơn vị phân tích là khu vực):**",
            "| Biến khu vực | Trung vị (khoảng tứ phân vị) | Nhỏ nhất – lớn nhất |", "|---|---|---|",
            "| [mỗi biến khu vực một dòng] | [CẦN KẾT QUẢ THẬT] | |", "",
            "**Bảng 2 — Số ca quan sát, số ca kỳ vọng và SMR theo tam phân vị phơi nhiễm:**",
            "| Tam phân vị | Số khu vực | Số ca quan sát | Số ca kỳ vọng | SMR (KTC 95%) |", "|---|---|---|---|---|",
            "| [mỗi tam phân vị một dòng] | [CẦN KẾT QUẢ THẬT] | | | |", "",
            "**Bảng 3 — Tỷ số tỷ suất mỗi Δ đơn vị phơi nhiễm khu vực:**",
            "| Mô hình | Tỷ số tỷ suất | 95%CI | p |", "|---|---|---|---|",
            "| Nhị thức âm, hiệu chỉnh hiệp biến khu vực — chính | [CẦN KẾT QUẢ THẬT] | | |",
            "| Quasi-Poisson (phân tích bổ sung) | [CẦN KẾT QUẢ THẬT] | | |"),
    },
    "de_cuong": {
        "phan_bo": ("không phân bổ — mức phơi nhiễm là đặc điểm sẵn có của từng khu vực; nghiên cứu lấy mọi khu vực "
                    "trong khung mẫu"),
        "do_luong": ("số ca, dân số theo nhóm tuổi–giới và mức phơi nhiễm của khu vực lấy từ thống kê thường quy cùng "
                     "giai đoạn; số ca kỳ vọng tính bằng chuẩn hoá gián tiếp với tỷ suất chuẩn khai trước"),
    },
    "ban_thao_g7": {
        # §1 Tuyển chọn của bản thảo G7 đếm KHU VỰC (hộp sơ đồ luồng khu vực), không đếm người
        "don_vi_luong": "khu vực", "don_vi_co_mau": "khu vực", "dong_tu_co_mau": "dữ liệu của",
        "mat_theo_doi": ("không áp dụng — dữ liệu gộp theo khu vực, không theo dõi người; khu vực thiếu số liệu được "
                         "báo cáo ở sơ đồ luồng kèm lý do"),
        "thoi_gian_theo_doi": ("không áp dụng — số ca đếm trong một giai đoạn định trước của mỗi khu vực, không có "
                               "thời gian theo dõi người tham gia"),
    },
}

#: 17/12/2026 — LIÊN QUAN DI TRUYỀN (genetic association, loại 12/23). Phơi nhiễm là KIỂU GEN của một biến thể định
#: trước, đo bằng xét nghiệm trên mẫu sinh học: mã chuỗi bệnh–chứng phân tích phơi nhiễm nhị phân hoặc liên tục nên
#: không có đường cho bảng kiểu gen 2 × 3, cân bằng Hardy–Weinberg, mô hình di truyền và kiểm định xu hướng ⇒ bộ máy
#: RIÊNG (`mo_hinh_lien_quan_di_truyen.py`, họ «di_truyen» độc quyền của hop_dong_sap): logistic cộng tính theo số bản
#: sao alen thứ yếu, tần số kiểu gen và alen hai nhóm, kiểm định CHÍNH XÁC Hardy–Weinberg ở nhóm chứng (Wigginton 2005),
#: xu hướng Cochran–Armitage (Sasieni 1997), mô hình trội/lặn/2 bậc tự do. Báo cáo theo STROBE 2007 của mã chuỗi
#: bệnh–chứng CỘNG phần bổ sung STREGA 2009 (Little 2009) — STREGA thêm dữ kiện vào 12/22 mục, không thay chuẩn.
BIEN_THE["genetic_association"] = {
    "ten": "nghiên cứu liên quan di truyền (genetic association), bệnh–chứng, một biến thể định trước",
    "ma_chuoi": ("case_control",),
    "nhan_thiet_ke": "Nghiên cứu liên quan di truyền bệnh–chứng (Genetic association case–control study)",
    "chuan_bao_cao": (_STREGA,),
    "ghi_chu_chuan": ("STROBE 2007 của mã chuỗi bệnh–chứng CỘNG phần bổ sung STREGA 2009 (Little 2009, PMID 19189221): "
                      "mục 3 nêu nghiên cứu là báo cáo đầu tiên hay nhân rộng, 8b phương pháp và chất lượng định kiểu "
                      "gen, 12f cân bằng Hardy–Weinberg, 12g suy luận kiểu gen/đơn bội, 12h phân tầng quần thể, 13a số "
                      "người định kiểu gen thành công, 7b danh pháp biến thể, 12a phần mềm, 12i/16d nhiều so sánh, 12j "
                      "quan hệ họ hàng, 14a/15 số theo kiểu gen (6a, 9b, 11, 17b, 17c khi áp dụng)"),
    "danh_gia_sai_lech": ("ROBINS-E (PMID 38555664) cho ước lượng của quần thể nguồn — công cụ viết cho thuần tập, bản "
                          "riêng cho bệnh–chứng chưa phát hành; đánh giá thêm phân loại sai do lỗi định kiểu gen và "
                          "nhiễu do phân tầng quần thể (STREGA 2009; Wigginton 2005; Price 2006 — nguồn ở mục phương "
                          "pháp)",),
    "muc": (("chon_gen_bien_the", "Lý do chọn gen và biến thể — cơ sở sinh học hoặc bằng chứng liên quan trước đó cho "
                                  "biến thể được khảo sát, tên biến thể theo danh pháp chuẩn (rs… hoặc tên alen) và "
                                  "tần số alen thứ yếu dự kiến ở quần thể nghiên cứu (STREGA 2009; STROBE 2007 mục 7)"),
            ("dinh_kieu_gen", "Định kiểu gen — nguồn và cách bảo quản mẫu, phương pháp và nền tảng định kiểu gen kèm "
                              "thuật toán gọi alen và phiên bản, nơi làm xét nghiệm, tỷ lệ gọi được và tỷ lệ lỗi đo "
                              "bằng mẫu lặp mù, gán kiểu gen đồng thời cho cả hai nhóm hay theo lô, người đọc kết quả "
                              "không biết tình trạng ca–chứng (STREGA 2009 mục 8b; STROBE 2007 mục 8, 9)"),
            ("hardy_weinberg", "Cân bằng Hardy–Weinberg — xét ở nhóm CHỨNG bằng kiểm định chính xác (Wigginton 2005, "
                               "PMID 15789306; χ² làm phồng sai lầm loại I khi alen thứ yếu hiếm), ngưỡng p và cách xử "
                               "lý khi lệch: kiểm lại chất lượng định kiểu gen và phân tầng quần thể trước khi diễn "
                               "giải liên quan (STREGA 2009 mục 12f)"),
            ("mo_hinh_di_truyen", "Mô hình di truyền định trước — cộng tính theo số bản sao alen thứ yếu là mô hình "
                                  "chính; trội, lặn và kiểu gen 2 bậc tự do là phân tích bổ sung, nêu rõ trước khi xem "
                                  "dữ liệu; phân tích theo KIỂU GEN, không theo alen (Sasieni 1997, PMID 9423247; "
                                  "STREGA 2009 mục 12a)"),
            ("phan_tang_quan_the", "Phân tầng quần thể — cách đánh giá hoặc xử lý (chọn ca và chứng cùng quần thể, "
                                   "ghép theo dân tộc, hoặc hiệu chỉnh bằng thành phần chính), hoặc nêu rõ là không "
                                   "dùng phương pháp nào (STREGA 2009 mục 12h; Price 2006, PMID 16862161)"),
            ("suy_luan_kieu_gen", "Suy luận kiểu gen hoặc đơn bội — nêu phương pháp nếu có dùng, hoặc nêu rõ là chỉ "
                                  "dùng kiểu gen đo trực tiếp của một biến thể, không suy luận và không điền khuyết "
                                  "(STREGA 2009 mục 12g)"),
            # 17/12/2026 — ba mục của Bảng 1 STREGA đối chiếu ở bản Eur J Epidemiol (PMC2764094): mục 3, 12i/16d/17b,
            # 12j (STREGA rời mức «chỉ cảnh báo», K17 chặn)
            ("bao_cao_dau_hay_nhan_rong", "Báo cáo đầu tiên hay nhân rộng — nêu rõ nghiên cứu là báo cáo đầu tiên về "
                                          "liên quan di truyền này, một nỗ lực nhân rộng liên quan đã công bố, hay cả "
                                          "hai; nhân rộng thì nêu tiêu chí coi là nhân rộng thành công (STREGA 2009 "
                                          "mục 3)"),
            ("nhieu_so_sanh", "Nhiều so sánh và dương tính giả — cách kiểm soát nguy cơ dương tính giả khi có nhiều "
                              "kiểm định (từ nhiều mô hình di truyền, hoặc từ việc khảo sát hơn một biến thể), "
                              "hoặc nêu rõ không hiệu chỉnh và lý do; kế hoạch báo cáo kết quả của mọi mô hình đã chạy "
                              "(STREGA 2009 mục 12i, 16d, 17b)"),
            ("quan_he_ho_hang", "Quan hệ họ hàng giữa các đối tượng — cách đánh giá, hiệu chỉnh hoặc loại trừ người "
                                "có quan hệ huyết thống với nhau, kèm lý do (STREGA 2009 mục 12j)")),
    # mục in ĐÚNG phần STROBE chấm: định kiểu gen và lý do chọn biến thể ở mục phơi nhiễm (7, 8)
    "muc_tai_phoi_nhiem": ("chon_gen_bien_the", "dinh_kieu_gen"),
    # cỡ mẫu: số ca và số chứng theo lực của kiểm định xu hướng Armitage (Slager & Schaid 2001), phân tích theo kiểu gen
    # (Sasieni 1997) — bộ tính `co_mau_bien_the._tinh_di_truyen`
    "co_mau": "rieng", "nguon_co_mau": (_SLAGER_SCHAID_2001, _SASIENI_1997),
    "nguon_phuong_phap": (_STREGA, _WIGGINTON_2005, _SASIENI_1997, _PRICE_2006),
    # §4: KHÔNG viết «Cox», «đa mức», «không gian», «chuỗi thời gian», «phân tích gộp», «đo lặp», «điểm xu hướng»
    # (khoá họ khác/ngoài phạm vi — hop_dong_sap). Cụm «liên quan di truyền» là khoá nhận diện họ «di_truyen» (HO_SAP).
    "phuong_phap_sap4": ("Phân tích nghiên cứu liên quan di truyền (STREGA 2009, PMID 19189221): đơn vị phân tích là "
                         "từng người, phơi nhiễm là số bản sao alen thứ yếu của biến thể định trước (0, 1, 2). Mô hình "
                         "di truyền định trước là CỘNG TÍNH trên thang log-odds: hồi quy logistic không điều kiện với "
                         "số bản sao alen thứ yếu là biến số, hiệu chỉnh hiệp biến định trước; ước lượng chính là tỷ "
                         "số chênh cho mỗi bản sao alen thứ yếu kèm KTC 95% Wald trên thang log. Báo kèm tần số kiểu "
                         "gen và tần số alen của nhóm bệnh và nhóm chứng, cân bằng Hardy–Weinberg ở nhóm chứng bằng "
                         "kiểm định chính xác (Wigginton 2005, PMID 15789306), kiểm định xu hướng Cochran–Armitage "
                         "trên bảng kiểu gen với điểm 0, 1, 2 — phân tích theo kiểu gen, không theo alen (Sasieni "
                         "1997, PMID 9423247), và các mô hình bổ sung trội, lặn, kiểu gen 2 bậc tự do kèm kiểm định tỷ "
                         "số hợp lý. Khi có hiệp biến, báo thêm ước lượng thô của cùng mô hình cộng tính. Phân tầng "
                         "quần thể xử lý theo mục phương pháp; liên quan tìm được không suy ra cơ chế nhân quả ở mức "
                         "phân tử (Price 2006, PMID 16862161)"),
    "thiet_ke_hinh": "di_truyen",
    "mau_so_do_luong": "di_truyen",
    "nhieu_g10": ("Hiệp biến định trước (tuổi, giới và yếu tố nguy cơ của bệnh) đưa vào mô hình logistic cộng tính; "
                  "phân tầng quần thể kiểm soát bằng chọn ca và chứng cùng quần thể nguồn và ghép theo dân tộc, hoặc "
                  "hiệu chỉnh bằng thành phần chính khi có; lỗi định kiểu gen kiểm bằng mẫu lặp mù và cân bằng "
                  "Hardy–Weinberg ở nhóm chứng"),
    "hinh_2_g10": ("Tần số kiểu gen theo nhóm và biểu đồ rừng tỷ số chênh",
                   "Biểu đồ cột tần số kiểu gen (0, 1, 2 bản sao alen thứ yếu) của nhóm bệnh và nhóm chứng; biểu đồ "
                   "rừng tỷ số chênh mỗi bản sao alen (mô hình cộng tính chính, thô và hiệu chỉnh) cùng mô hình trội, "
                   "lặn và kiểu gen 2 bậc tự do kèm KTC 95%, trục log."),
    "tuong_tac_sap7": ("Không áp dụng — mô hình chính không có số hạng tương tác; tương tác gen–môi trường và gen–gen "
                       "nằm ngoài phạm vi đề tài vì cỡ mẫu được tính cho hiệu ứng chính của một biến thể"),
    "sap_g4": {
        "quan_the": ("Mọi người của nhóm bệnh và nhóm chứng có kiểu gen của biến thể định trước đọc được và đủ hiệp "
                     "biến định trước; người không định được kiểu gen báo ở sơ đồ luồng kèm lý do"),
        "du_lieu_thieu": (
            ("phân tích chính là complete case (người có kiểu gen đọc được) cho dữ liệu thiếu — không suy luận và "
             "không điền khuyết kiểu gen; báo cáo số người được thử định kiểu gen và số người định kiểu gen thành "
             "công ở từng nhóm (STREGA 2009 mục 13a)"),
            ("MCAR — mẫu không định được kiểu gen do chất lượng DNA của từng mẫu, không phụ thuộc tình trạng bệnh hay "
             "kiểu gen; kiểm bằng cách so tỷ lệ gọi được giữa hai nhóm và bàn ở phần hạn chế"),
        ),
        "quan_the_chinh": ("Mọi người có kiểu gen đọc được của cả hai nhóm; đơn vị phân tích là từng người, phơi nhiễm "
                           "là số bản sao alen thứ yếu"),
        "trinh_bay": ("tần số kiểu gen và tần số alen theo nhóm; tỷ số chênh mỗi bản sao alen thứ yếu kèm KTC 95% (thô "
                      "và hiệu chỉnh đặt cạnh); p của kiểm định xu hướng Cochran–Armitage và p của kiểm định chính xác "
                      "Hardy–Weinberg ở nhóm chứng; không báo p-value đơn độc"),
        "mo_ta": ("Mô tả đặc điểm người tham gia theo nhóm bệnh và nhóm chứng (tuổi, giới, dân tộc, yếu tố nguy cơ "
                  "định trước) cùng tỷ lệ định kiểu gen thành công của từng nhóm"),
        "bang_gia": (
            "**Bảng 2 — Tần số kiểu gen và tần số alen theo nhóm:**",
            "| Kiểu gen / alen | Nhóm bệnh n (%) | Nhóm chứng n (%) |", "|---|---|---|",
            "| [mỗi kiểu gen và alen một dòng] | [CẦN KẾT QUẢ THẬT] | |", "",
            "**Bảng 3 — Tỷ số chênh theo mô hình di truyền:**",
            "| Mô hình | Tỷ số chênh | 95%CI | p |", "|---|---|---|---|",
            "| Cộng tính mỗi bản sao alen thứ yếu, hiệu chỉnh — chính | [CẦN KẾT QUẢ THẬT] | | |",
            "| Cộng tính mỗi bản sao alen thứ yếu, thô | [CẦN KẾT QUẢ THẬT] | | |",
            "| Trội (mang ít nhất một alen thứ yếu) — bổ sung | [CẦN KẾT QUẢ THẬT] | | |",
            "| Lặn (đồng hợp alen thứ yếu) — bổ sung | [CẦN KẾT QUẢ THẬT] | | |",
            "| Kiểu gen 2 bậc tự do — bổ sung | [CẦN KẾT QUẢ THẬT] | | |"),
    },
    "de_cuong": {
        "phan_bo": ("không phân bổ — kiểu gen là đặc điểm sẵn có của từng người; nghiên cứu chọn ca và chứng rồi định "
                    "kiểu gen cho cả hai nhóm bằng cùng một quy trình"),
        "do_luong": ("kiểu gen của biến thể định trước đo bằng xét nghiệm trên mẫu sinh học, cùng phương pháp và cùng "
                     "nơi làm cho ca và chứng, người đọc kết quả không biết tình trạng bệnh; tỷ lệ lỗi đo bằng mẫu "
                     "lặp mù"),
    },
}

#: 17/12/2026 — THỬ NGHIỆM NGẪU NHIÊN GIAI THỪA 2 × 2 (factorial RCT, loại 13/23). Hai can thiệp A và B được đánh giá
#: trong CÙNG một thử nghiệm: mỗi người được phân ngẫu nhiên vào một trong bốn nhóm điều trị (chứng kép · chỉ A · chỉ B
#: · A + B). Mã chuỗi RCT so sánh HAI nhóm song song theo một biến nhóm nên không có đường cho hai so sánh chính trên
#: cùng người tham gia, ước lượng tương tác và báo cáo theo bốn nhóm điều trị ⇒ bộ máy RIÊNG (`mo_hinh_giai_thua.py`,
#: họ «giai_thua» độc quyền của hop_dong_sap): hồi quy tuyến tính theo A + B (phân tích giai thừa, hiệu chỉnh yếu tố
#: kia), mô hình có số hạng tương tác, phân tích nhiều nhánh so với chứng kép. Báo cáo theo CONSORT mở rộng cho thử
#: nghiệm giai thừa 2023 (Kahan 2023) — sửa 16 mục và thêm mục 18b (dữ liệu theo nhóm điều trị).
BIEN_THE["factorial_rct"] = {
    "ten": "thử nghiệm ngẫu nhiên giai thừa 2 × 2 (factorial), hai can thiệp, kết cục liên tục",
    "ma_chuoi": ("rct",),
    "nhan_thiet_ke": "Thử nghiệm ngẫu nhiên giai thừa 2 × 2 (2 × 2 factorial randomised trial)",
    "chuan_bao_cao": (_CONSORT_GIAI_THUA,),
    "ghi_chu_chuan": ("CONSORT mở rộng cho thử nghiệm ngẫu nhiên giai thừa 2023 (Kahan 2023, PMID 38051324): tiêu đề "
                      "nêu thiết kế giai thừa (1a), lý do dùng thiết kế và có nhằm đánh giá tương tác hay không (2a), "
                      "các so sánh chính (2b), loại giai thừa, số yếu tố và mức (3a), cỡ mẫu cho từng so sánh chính "
                      "(7a), ngẫu nhiên hoá (8b), đích ước lượng và cách đánh giá tương tác (12a), báo cáo theo từng "
                      "so sánh chính (13a, 15, 16, 17a, 19) và theo từng nhóm điều trị (18b mới)"),
    "danh_gia_sai_lech": ("RoB 2 (Sterne 2019, PMID 31462531) cho TỪNG so sánh chính — mỗi yếu tố là một so sánh ngẫu "
                          "nhiên riêng; đánh giá thêm sai lệch do tương tác giữa hai can thiệp và do nhóm A + B nhận "
                          "nhiều tiếp xúc hơn (Kahan 2023, PMID 38051324)",),
    "muc": (("ly_do_giai_thua", "Lý do dùng thiết kế giai thừa — vì sao đánh giá hai can thiệp trong cùng thử nghiệm, "
                                "và thử nghiệm có nhằm đánh giá tương tác giữa hai can thiệp hay không (CONSORT giai "
                                "thừa 2023 mục 2a)"),
            ("yeu_to_muc", "Loại thiết kế giai thừa (đầy đủ hay bộ phận), số yếu tố, các mức của từng yếu tố, các nhóm "
                           "điều trị tạo thành và tỷ lệ phân bổ (CONSORT giai thừa 2023 mục 3a)"),
            ("so_sanh_chinh", "Các so sánh chính — với mỗi yếu tố, những nhóm điều trị nào tạo thành so sánh và mục "
                              "tiêu cụ thể của từng so sánh (CONSORT giai thừa 2023 mục 2b)"),
            ("gia_dinh_tuong_tac", "Giả định về tương tác giữa hai yếu tố khi tính cỡ mẫu — có giả định không tương "
                                   "tác hay không, căn cứ, và lực phát hiện tương tác của cỡ mẫu đã chọn (CONSORT giai "
                                   "thừa 2023 mục 7a; Montgomery 2003, PMID 14633287)"),
            ("dich_uoc_luong", "Đích ước lượng và cách ước lượng của từng so sánh chính — phân tích giai thừa (mọi "
                               "người được phân yếu tố so với mọi người không được phân, hiệu chỉnh yếu tố kia) hay "
                               "phân tích nhiều nhánh, chọn định trước hay theo kiểm định tương tác, cách đánh giá và "
                               "báo cáo tương tác (CONSORT giai thừa 2023 mục 12a)"),
            ("ngau_nhien_giai_thua", "Ngẫu nhiên hoá — một lần vào bốn nhóm điều trị hay theo từng yếu tố, cùng thời "
                                     "điểm hay khác thời điểm, loại ngẫu nhiên hoá và các hạn chế như khối, phân tầng "
                                     "(CONSORT giai thừa 2023 mục 8b)")),
    # cỡ mẫu: hiệu số trung bình của từng yếu tố trong phân tích giai thừa (giả định KHÔNG tương tác), phương sai
    # 4σ²(1 − ρ²)/N; lực phát hiện tương tác cùng độ lớn kèm theo (hệ số 16) — bộ tính `co_mau_bien_the._tinh_giai_thua`
    "co_mau": "rieng", "nguon_co_mau": (_MONTGOMERY_2003,),
    "nguon_phuong_phap": (_CONSORT_GIAI_THUA, _MONTGOMERY_2003),
    # §4: KHÔNG viết «độ nhạy» (họ roc), «logistic»/«tỷ số chênh», «Cox»/«hazard», «hỗn hợp»/«đo lặp», «phân tích gộp»,
    # «Poisson», «một nhánh», «chủ đề» (khoá họ khác — hop_dong_sap). Cụm «thử nghiệm ngẫu nhiên giai thừa»/«phân tích
    # giai thừa» là khoá nhận diện họ «giai_thua» (HO_SAP).
    "phuong_phap_sap4": ("Phân tích thử nghiệm ngẫu nhiên giai thừa 2 × 2 (CONSORT giai thừa 2023, PMID 38051324): đơn "
                         "vị phân tích là từng người, theo nhóm được phân bổ. Phân tích chính là phân tích GIAI THỪA "
                         "định trước — hồi quy tuyến tính của kết cục chính theo hai biến chỉ báo yếu tố A và yếu tố B "
                         "(mã 0/1), hiệu chỉnh giá trị nền của kết cục (ANCOVA) và các hiệp biến định trước; mỗi so "
                         "sánh chính là mọi người được phân yếu tố đó so với mọi người không được phân, lấy trung bình "
                         "trên hai mức của yếu tố kia; ước lượng chính là hiệu số trung bình của từng yếu tố kèm KTC "
                         "95% theo t. Báo kèm ước lượng tương tác A × B trên thang cộng (mô hình có thêm số hạng tích) "
                         "và KTC 95%, hiệu ứng của mỗi yếu tố khi không có và khi có yếu tố kia, phân tích nhiều nhánh "
                         "so sánh từng nhóm điều trị với nhóm chứng kép, và ước lượng thô của cùng mô hình chỉ gồm hai "
                         "yếu tố. Không chọn cách phân tích theo kết quả kiểm định tương tác; thử nghiệm không đủ lực "
                         "để phát hiện tương tác cùng độ lớn (Montgomery 2003, PMID 14633287)"),
    "thiet_ke_hinh": "giai_thua",
    "mau_so_do_luong": "giai_thua",
    "nhieu_g10": ("Không áp dụng theo nghĩa hiệu chỉnh — phân bổ ngẫu nhiên cả hai yếu tố cân bằng yếu tố nhiễu giữa "
                  "các nhóm điều trị; giá trị nền của kết cục và hiệp biến định trước đưa vào mô hình để tăng độ chính "
                  "xác; tương tác giữa hai can thiệp là nguồn sai lệch riêng của thiết kế — báo ước lượng tương tác "
                  "kèm KTC 95% và hiệu ứng mỗi yếu tố theo mức của yếu tố kia"),
    "hinh_2_g10": ("Biểu đồ rừng hiệu số trung bình của hai yếu tố, tương tác và từng nhóm điều trị so với chứng kép",
                   "Mỗi dòng một ước lượng hiệu số trung bình kèm KTC 95%: yếu tố A và yếu tố B của phân tích giai "
                   "thừa (ước lượng chính, thô và hiệu chỉnh), tương tác A × B, hiệu ứng mỗi yếu tố khi không có và "
                   "khi có yếu tố kia, ba nhóm điều trị so với chứng kép."),
    "tuong_tac_sap7": ("Tương tác A × B định trước giữa hai can thiệp: ước lượng trên thang cộng (hiệu số trung bình) "
                       "kèm KTC 95% cho kết cục chính dù không có ý nghĩa thống kê (CONSORT giai thừa 2023 mục 17a); "
                       "cỡ mẫu không đủ lực phát hiện tương tác nên kết quả tương tác chỉ mang tính thăm dò và không "
                       "dùng để chọn cách phân tích. Nhóm nhỏ tiền định (nếu có): so sánh ước lượng của từng "
                       "yếu tố giữa các phân nhóm (kiểm định z cho hiệu của hai ước lượng độc lập, từ ba phân nhóm "
                       "dùng Cochran Q), chỉ diễn giải thăm dò"),
    "sap_g4": {
        "quan_the": ("Mọi người được ngẫu nhiên hoá vào một trong bốn nhóm điều trị, phân tích theo nhóm được phân bổ "
                     "(ITT) với kết cục chính, giá trị nền và hiệp biến định trước đo được; người thiếu kết cục báo ở "
                     "sơ đồ luồng theo từng nhóm điều trị"),
        "du_lieu_thieu": (
            ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — người có kết cục chính, giá trị nền và "
             "hiệp biến định trước; số người thiếu kết cục báo theo từng nhóm điều trị và từng so sánh chính (CONSORT "
             "giai thừa 2023 mục 13b, 16)"),
            ("MCAR — thiếu kết cục do chuyển nơi ở hoặc lỡ hẹn khám, không phụ thuộc nhóm điều trị hay giá trị huyết "
             "áp; so tỷ lệ thiếu giữa bốn nhóm điều trị và bàn ở phần hạn chế"),
        ),
        "quan_the_phan_tich": ("Mọi người được ngẫu nhiên hoá, phân tích theo nhóm điều trị được phân bổ (ITT) bất kể "
                               "tuân thủ; mỗi so sánh chính gồm toàn bộ người tham gia — nhóm có yếu tố so với nhóm "
                               "không có yếu tố, trên hai mức của yếu tố kia"),
        "quan_the_chinh": ("Người được ngẫu nhiên hoá vào bốn nhóm điều trị theo tỷ lệ 1:1:1:1; đơn vị phân tích là "
                           "từng người tham gia; hai so sánh chính dùng chung toàn bộ mẫu"),
        "trinh_bay": ("hiệu số trung bình của yếu tố A và yếu tố B (phân tích giai thừa, hiệu chỉnh) kèm KTC 95% theo "
                      "t và ước lượng thô đặt cạnh; ước lượng tương tác A × B kèm KTC 95%; trung bình kết cục theo "
                      "từng nhóm điều trị và theo từng so sánh chính; không báo p-value đơn độc"),
        "mo_ta": ("Mô tả đặc điểm nền theo BỐN nhóm điều trị (chứng kép, chỉ A, chỉ B, A + B — CONSORT giai thừa 2023 "
                  "mục 18b); không kiểm định đặc điểm nền giữa các nhóm đã ngẫu nhiên hoá"),
        "bang_gia": (
            "**Bảng 2 — Kết cục chính theo nhóm điều trị và theo so sánh chính:**",
            "| Nhóm | n | Trung bình | Độ lệch chuẩn |", "|---|---|---|---|",
            "| [bốn nhóm điều trị và hai so sánh chính, mỗi nhóm một dòng] | [CẦN KẾT QUẢ THẬT] | | |", "",
            "**Bảng 3 — Phân tích giai thừa và tương tác:**",
            "| Đại lượng | Hiệu số trung bình | 95%CI | p |", "|---|---|---|---|",
            "| Yếu tố A, hiệu chỉnh — ước lượng chính | [CẦN KẾT QUẢ THẬT] | | |",
            "| Yếu tố B, hiệu chỉnh — ước lượng chính | [CẦN KẾT QUẢ THẬT] | | |",
            "| Tương tác A × B | [CẦN KẾT QUẢ THẬT] | | |",
            "| Từng nhóm điều trị so với chứng kép — bổ sung | [CẦN KẾT QUẢ THẬT] | | |"),
    },
    "de_cuong": {
        "phan_bo": ("ngẫu nhiên MỘT lần vào bốn nhóm điều trị (chứng kép, chỉ A, chỉ B, A + B) theo tỷ lệ 1:1:1:1, "
                    "khối hoán vị, danh sách sinh trước bằng phần mềm"),
        "do_luong": ("kết cục đo bằng cùng một quy trình ở cả bốn nhóm điều trị, người đo không biết nhóm điều trị"),
    },
    "ban_thao_g7": {"nhan_nhanh_luong": "nhóm điều trị"},
}

#: 17/12/2026 — CA–THUẦN TẬP (case–cohort, loại 8/23). Tiểu thuần tập chọn ngẫu nhiên từ toàn thuần tập nguồn lúc vào —
#: KHÔNG phụ thuộc tình trạng bệnh — cùng MỌI ca phát sinh trong thuần tập; phơi nhiễm chỉ đo trên mẫu đó (Sharp 2014).
#: Ca bị chọn thừa nên Cox thường cho HR lệch và sai số chuẩn sai ⇒ bộ máy RIÊNG (`mo_hinh_ca_thuan_tap.py`, họ
#: «ca_thuan_tap» độc quyền của hop_dong_sap): Cox có trọng số Prentice (chính) và Barlow (độ nhạy), sai số chuẩn vững
#: theo người (Barlow 1994; Therneau & Li 1999), kiểm hazard tỷ lệ bằng tương tác nhóm × log thời gian. Mã chuỗi
#: «cohort» — báo cáo theo STROBE 2007 cùng năm khuyến nghị của Sharp 2014; mỗi mục in ĐÚNG phần K17 chấm
#: (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`).
BIEN_THE["case_cohort"] = {
    "ten": "ca–thuần tập (case–cohort), tiểu thuần tập chọn ngẫu nhiên đơn",
    "ma_chuoi": ("cohort",),
    "nhan_thiet_ke": "Nghiên cứu ca–thuần tập (Case–cohort study)",
    "chuan_bao_cao": (),
    "ghi_chu_chuan": ("STROBE 2007 của mã chuỗi thuần tập (mục 6a nguồn ca và cách chọn tiểu thuần tập, 12a/12d phân "
                      "tích có trọng số, 13a số người từng phần mẫu) cùng năm khuyến nghị báo cáo ca–thuần tập của "
                      "Sharp 2014 (PMID 24972092)"),
    "danh_gia_sai_lech": ("ROBINS-E (PMID 38555664) — thiết kế lấy mẫu trong một thuần tập nguồn",),
    "muc": (("thuan_tap_nguon", "Thuần tập nguồn sinh ra tiểu thuần tập và ca — quần thể, cách vào thuần tập, ngày "
                                "bắt đầu và kết thúc theo dõi, số người trước và sau tiêu chí loại (Sharp 2014; STROBE "
                                "2007 mục 5, 6a)"),
            ("dinh_nghia_ca", "Định nghĩa ca và cách xác định MỌI ca phát sinh trong toàn thuần tập nguồn suốt thời "
                              "gian theo dõi, cả trong lẫn ngoài tiểu thuần tập (Sharp 2014; STROBE 2007 mục 6a)"),
            ("chon_tieu_thuan_tap", "Chọn tiểu thuần tập — mẫu ngẫu nhiên đơn từ toàn thuần tập nguồn lúc vào, "
                                    "không phụ thuộc tình trạng bệnh, nên gồm cả người về sau thành ca; cỡ và tỷ lệ "
                                    "chọn định trước kèm lý do chọn tỷ lệ đó (Sharp 2014; STROBE 2007 mục 6a)"),
            ("phoi_nhiem_cung_cach_do", "Đo phơi nhiễm và hiệp biến lúc vào cho tiểu thuần tập và các ca bằng cùng "
                                        "nguồn dữ liệu, cùng quy trình, người trích không biết tình trạng ca (STROBE "
                                        "2007 mục 7, 8)"),
            ("trong_so_sai_so_vung", "Phân tích có tính tới việc chọn thừa ca — Cox có trọng số Prentice (chính) và "
                                     "Barlow với tỷ lệ chọn tiểu thuần tập nêu rõ (độ nhạy), sai số chuẩn vững theo "
                                     "người (Sharp 2014; STROBE 2007 mục 12a)"),
            ("kiem_hazard_ti_le", "Kiểm giả định hazard tỷ lệ của mô hình Cox có trọng số bằng tương tác phơi nhiễm × "
                                  "log thời gian (Sharp 2014; STROBE 2007 mục 12a)"),
            ("mo_ta_phan_mau", "Báo cáo số người của thuần tập nguồn, tiểu thuần tập, ca trong và ngoài tiểu thuần "
                               "tập trước và sau tiêu chí loại, tỷ lệ chọn; đặc điểm nền theo nhóm phơi nhiễm trong "
                               "tiểu thuần tập (Sharp 2014; STROBE 2007 mục 13a, 14a)")),
    # mục in ĐÚNG phần STROBE chấm: xác định ca và chọn tiểu thuần tập ở 4.x.1 «Tiêu chuẩn lựa chọn» (6a); đo phơi nhiễm
    # ở mục phơi nhiễm (7, 8); thuần tập nguồn, phân tích có trọng số và báo cáo số người ở 4.1
    "muc_tieu_chuan_chon": ("dinh_nghia_ca", "chon_tieu_thuan_tap"),
    "muc_tai_phoi_nhiem": ("phoi_nhiem_cung_cach_do",),
    # cỡ mẫu: cỡ tiểu thuần tập theo lực của Cox có trọng số (Hu 2014, L = 1) — bộ tính
    # `co_mau_bien_the._tinh_ca_thuan_tap`
    "co_mau": "rieng", "nguon_co_mau": (_HU_2014, _CAI_ZENG_2004),
    "nguon_phuong_phap": (_SHARP_2014, _BARLOW_1999, _BARLOW_1994, _THERNEAU_LI_1999),
    # §4: KHÔNG viết «Fine–Gray»/«biến cố cạnh tranh» (họ canh_tranh — ca–thuần tập có nguy cơ cạnh tranh ngoài phạm
    # vi), «nghịch đảo xác suất» (họ IPTW), «phân tầng» cạnh «tiểu thuần tập» (chọn phân tầng ngoài phạm vi), «logistic
    # có điều kiện», «ROC». Chữ «ca–thuần tập»/«tiểu thuần tập» là khoá nhận diện họ «ca_thuan_tap» (HO_SAP).
    "phuong_phap_sap4": ("Phân tích ca–thuần tập (Barlow 1999, PMID 10580779; Sharp 2014, PMID 24972092): mô hình Cox "
                         "có trọng số trên tiểu thuần tập ngẫu nhiên cùng mọi ca — ca nằm ngoài tiểu thuần tập chỉ vào "
                         "tập nguy cơ tại đúng thời điểm biến cố của mình; ước lượng chính là tỷ số hazard (HR) của "
                         "phơi nhiễm kèm KTC 95% từ sai số chuẩn vững theo người (Therneau & Li 1999, PMID 10408179), "
                         "hiệu chỉnh các biến nhiễu định trước, trọng số Prentice cho phân tích chính và trọng số "
                         "Barlow (nghịch đảo tỷ lệ chọn tiểu thuần tập) cho phân tích độ nhạy; trùng thời điểm theo "
                         "Breslow. Tỷ suất biến cố theo nhóm = số ca chia người–thời gian của tiểu thuần tập nhân "
                         "nghịch đảo tỷ lệ chọn. Kiểm hazard tỷ lệ bằng tương tác phơi nhiễm × log thời gian (Wald "
                         "vững)"),
    "thiet_ke_hinh": "ca_thuan_tap",
    "mau_so_do_luong": "ca_thuan_tap",
    "hinh_2_g10": ("Biểu đồ rừng tỷ số hazard của phơi nhiễm từ Cox có trọng số (Prentice, Barlow; thô và hiệu chỉnh)",
                   "Mỗi dòng một ước lượng HR kèm KTC 95% từ sai số chuẩn vững theo người, trục log; ước lượng chính "
                   "(Prentice, hiệu chỉnh) đứng đầu; số ca và tỷ lệ chọn tiểu thuần tập ghi ở chú thích theo SAP."),
    "sap_g4": {
        "quan_the": ("Tiểu thuần tập ngẫu nhiên cùng mọi ca của thuần tập nguồn có đủ thời gian theo dõi, tình trạng "
                     "biến cố, phơi nhiễm và các hiệp biến định trước (ca đầy đủ — Cox có trọng số); số người của "
                     "thuần tập nguồn cho tỷ lệ chọn; người thiếu mô tả riêng theo SAP §6"),
        "du_lieu_thieu": (
            ("phân tích chính là complete case (ca đầy đủ) cho dữ liệu thiếu — Cox có trọng số chạy trên người của "
             "tiểu thuần tập và ca có đủ thời gian, biến cố, phơi nhiễm và hiệp biến, không điền khuyết; tỷ lệ chọn "
             "tính trên tiểu thuần tập phân tích được; báo cáo số người thiếu ở tiểu thuần tập và ở ca"),
            ("MAR theo hiệp biến — thiếu chỉ phụ thuộc phơi nhiễm và các hiệp biến có trong mô hình, không phụ thuộc "
             "tình trạng ca (Sharp 2014); khi đó ước lượng ca đủ không lệch. Thiếu phụ thuộc kết cục (MNAR) làm HR có "
             "thể lệch — bàn ở phần hạn chế"),
        ),
        # Sharp 2014: mục tiêu là liên quan phơi nhiễm–kết cục ⇒ đặc điểm nền trình bày trong tiểu thuần tập theo nhóm
        # phơi nhiễm, không kiểm định ý nghĩa trong bảng mô tả (STROBE)
        "mo_ta": ("Đặc điểm nền trình bày trong tiểu thuần tập theo nhóm phơi nhiễm (Sharp 2014), kèm số ca trong và "
                  "ngoài tiểu thuần tập theo nhóm; KHÔNG kiểm định ý nghĩa khác biệt trong bảng mô tả"),
    },
    # K18 STROBE 6a «cách theo dõi», 12d «mất theo dõi»; nhánh của sổ sàng lọc là PHẦN MẪU (tiểu thuần tập / ca ngoài
    # tiểu thuần tập), không phải nhóm phơi nhiễm
    "ban_thao_g7": {
        "nhan_nhanh_luong": "phần mẫu",
        "theo_doi": ("mỗi người của thuần tập nguồn được theo dõi từ lúc vào tới khi có biến cố hoặc kết thúc theo dõi "
                     "bằng cùng quy trình xác định ca; phơi nhiễm và hiệp biến chỉ trích cho tiểu thuần tập và các ca "
                     "bằng cùng nguồn dữ liệu"),
        "mat_theo_doi": ("người của tiểu thuần tập mất theo dõi trước khi có biến cố được kiểm duyệt ở lần liên lạc "
                         "cuối và vẫn đóng góp thời gian quan sát tới lúc đó; số người của thuần tập nguồn, tiểu thuần "
                         "tập, ca trong và ngoài tiểu thuần tập được báo cáo trước và sau tiêu chí loại"),
    },
}

#: 16/12/2026 — BÁO CÁO CA LÂM SÀNG (case report, CARE 2013). Một người bệnh, không nhóm so sánh, không kiểm định ⇒ bộ
#: máy RIÊNG (`mo_hinh_mo_ta_ca.py`, họ «mo_ta_ca» độc quyền của hop_dong_sap): dòng thời gian của chỉ số lâm sàng qua
#: các mốc định trước. Mã chuỗi «cross_sectional» (thiết kế mô tả gần nhất của chuỗi 8 mã); K17/K18 chấm theo CARE 2013
#: THAY STROBE 2007 (`kiem_chuan_de_cuong_theo_muc._THAY_BOI_BIEN_THE`) — STROBE dành cho nghiên cứu quan sát dịch tễ,
#: không cho một ca. Mỗi nhóm mục CARE in ĐÚNG phần mà K17 chấm (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`).
BIEN_THE["case_report"] = {
    "ten": "báo cáo ca lâm sàng (case report)",
    "ma_chuoi": ("cross_sectional",),
    "nhan_thiet_ke": "Báo cáo ca lâm sàng (Case report)",
    "chuan_bao_cao": (_CARE,),
    "ghi_chu_chuan": ("CARE 2013 cho toàn bộ báo cáo (thay STROBE — chuẩn của nghiên cứu quan sát dịch tễ, không áp "
                      "cho một ca); bản giải thích Riley 2017"),
    "danh_gia_sai_lech": ("Công cụ chất lượng phương pháp của báo cáo ca và chuỗi ca — Murad 2018 (PMID 29420178): "
                          "chọn ca, xác định phơi nhiễm/kết cục, nhân quả, báo cáo",),
    "muc": (("ly_do_bao_cao", "Lý do báo cáo ca: điều ca này bổ sung cho y văn (hiếm gặp, biểu hiện không điển hình, "
                              "đáp ứng bất thường…), tóm tắt bối cảnh kèm y văn liên quan (CARE 2013 mục 4)"),
            ("thong_tin_nguoi_benh", "Thông tin người bệnh đã khử định danh: tuổi, giới, nghề nghiệp; triệu chứng "
                                     "chính hoặc lý do khám (CARE 2013 mục 5a, 5b)"),
            ("tien_su_benh_kem", "Tiền sử bệnh, gia đình, tâm lý–xã hội và lối sống; bệnh kèm và điều trị trước "
                                 "kèm kết quả (CARE 2013 mục 5c)"),
            ("kham_lam_sang", "Phát hiện khám lâm sàng quan trọng (CARE 2013 mục 6)"),
            ("dong_thoi_gian", "Dòng thời gian: các mốc quan trọng của bệnh sử, chẩn đoán, can thiệp và theo dõi, "
                               "trình bày bằng bảng và hình (CARE 2013 mục 7)"),
            ("danh_gia_chan_doan", "Đánh giá chẩn đoán: xét nghiệm và chẩn đoán hình ảnh đã dùng, khó khăn chẩn "
                                   "đoán, lập luận và chẩn đoán phân biệt, đặc điểm tiên lượng (CARE 2013 mục 8a–8d)"),
            ("can_thiep_dieu_tri", "Can thiệp điều trị: loại can thiệp, liều và cách dùng, thời gian, các thay đổi "
                                   "hoặc điều chỉnh kèm lý do (CARE 2013 mục 9a)"),
            ("theo_doi_ket_cuc", "Theo dõi và kết cục: diễn tiến qua các lần tái khám, kết cục do bác sĩ và người "
                                 "bệnh đánh giá, xét nghiệm theo dõi, tuân thủ và dung nạp, biến cố bất lợi hoặc "
                                 "ngoài dự kiến (CARE 2013 mục 10a)"),
            ("quan_diem_nguoi_benh", "Cách thu nhận quan điểm và trải nghiệm của người bệnh (CARE 2013 mục 12)"),
            ("ke_hoach_ban_luan", "Kế hoạch bàn luận: điểm mạnh và hạn chế trong xử trí ca, đối chiếu y văn, lập luận "
                                  "nhân quả, bài học chính (CARE 2013 mục 11a–11d)"),
            ("dong_y_cong_bo", "Đồng ý cho công bố: người bệnh (hoặc người đại diện hợp pháp) đồng ý bằng văn bản cho "
                               "công bố ca và hình ảnh; cách khử định danh (CARE 2013 mục 13)")),
    "muc_tai_tong_quan": ("ly_do_bao_cao",),
    "muc_tai_trinh_bay_ca": ("thong_tin_nguoi_benh", "tien_su_benh_kem", "kham_lam_sang", "dong_thoi_gian",
                             "danh_gia_chan_doan", "can_thiep_dieu_tri", "theo_doi_ket_cuc", "quan_diem_nguoi_benh"),
    "muc_tai_ban_luan": ("ke_hoach_ban_luan",),
    "muc_tai_dao_duc": ("dong_y_cong_bo",),
    # mục CARE chỉ có ở BÀI BÁO — điều chỉ biết sau khi theo dõi xong; lời khai tác giả G7
    # `gate_params.G7.bien_the_bao_cao[khoá]`, vắng ⇒ ô [CẦN] (K18 báo thiếu)
    "bao_cao_tac_gia": (
        ("quan_diem_thuc_te", "Quan điểm và trải nghiệm người bệnh đã chia sẻ (CARE 2013 mục 12)", "ket_qua"),
        ("bai_hoc_chinh", "Bài học chính rút ra từ ca (CARE 2013 mục 11d, 3c)", "ban_luan_ap_dung")),
    # cỡ mẫu: n = 1 theo định nghĩa — bộ tính `co_mau_bien_the._tinh_bao_cao_ca` kiểm n và lịch mốc theo dõi
    "co_mau": "rieng", "nguon_co_mau": (_CARE,),
    # 24/12/2026 (đọc báo cáo ca như phản biện): bài in «Cần 1 người tham gia … lực mẫu 80%», «α = 0,05 … kèm KTC 95%»,
    # Bảng 1 so hai nhóm để trống và khối RECORD, trong khi thiết kế là một người bệnh, không kiểm định
    "khong_chuan_du_lieu_thuong_quy": True,
    "ban_thao_g7": {
        "don_vi_co_mau": "người bệnh", "dong_tu_co_mau": "mô tả",
        "ly_do_khong_co_mau": ("báo cáo ca — báo cáo một người bệnh theo định nghĩa của thiết kế (CARE 2013), không "
                               "kiểm định giả thuyết và không ước lượng cho quần thể"),
        "cau_gia_thuyet": "Báo cáo mô tả một người bệnh, không đặt giả thuyết thống kê.",
        "khong_kiem_dinh": "Không kiểm định giả thuyết, không tính khoảng tin cậy vì số liệu chỉ mô tả một người bệnh",
        "thay_bang1": ("Đặc điểm của người bệnh (tuổi, giới, bệnh sử, bệnh kèm, điều trị trước) trình bày bằng lời ở "
                       "phần Trình bày ca"),
    },
    "thiet_ke_hinh": "mo_ta_ca",
    "nguon_phuong_phap": (_CARE, _RILEY_2017, _MURAD_2018),
    # §4: KHÔNG viết «độ nhạy», «Cox», «hazard», «logistic có điều kiện» (khoá họ khác phá nhánh độc quyền), không
    # «tỷ lệ hiện mắc»/«Wilson» (họ ước lượng tỷ lệ của mã chuỗi cắt ngang)
    "phuong_phap_sap4": ("Báo cáo ca lâm sàng (CARE 2013, Gagnier 2013, PMID 24228906): một người bệnh, không có "
                         "nhóm so sánh, không kiểm định giả thuyết và không ước lượng cho quần thể. Phân tích chính "
                         "là trình bày diễn tiến của chỉ số lâm sàng chính qua các mốc theo dõi định trước trên dòng "
                         "thời gian (CARE mục 7, 10a): giá trị ở từng mốc kèm số ngày tính từ mốc 0, giá trị đầu và "
                         "cuối, thay đổi tuyệt đối và tương đối so với mốc 0, giá trị nhỏ nhất và lớn nhất kèm ngày "
                         "đạt; chỉ số phụ trình bày cùng cách. Số liệu chỉ mô tả ca này, không suy rộng (Riley 2017, "
                         "PMID 28529185); chất lượng phương pháp đánh giá theo Murad 2018 (PMID 29420178)"),
    "sap_g4": {
        "quan_the": ("Một người bệnh là đối tượng của báo cáo ca; mọi lần đo chỉ số lâm sàng của người bệnh ở các mốc "
                     "theo dõi định trước"),
        "du_lieu_thieu": (
            ("phân tích chính là complete case (ca đầy đủ): chỉ số chính phải có số đo ở mọi mốc định trước, "
             "không nhận ô trống; lần đo lệch lịch ghi đúng ngày thật trên dòng thời gian, không điền khuyết"),
            ("MCAR — mốc lỡ hẹn vì lý do không liên quan diễn tiến bệnh; bàn ở phần hạn chế"),
        ),
        "quan_the_phan_tich": "Người bệnh của báo cáo ca (n = 1); không có quần thể phân tích theo nhóm",
        "quan_the_chinh": ("Một người bệnh được trình bày trong báo cáo ca; đơn vị phân tích là các mốc theo dõi của "
                           "người bệnh đó"),
        "trinh_bay": ("bảng dòng thời gian các mốc (ngày tính từ mốc 0, giá trị chỉ số chính và chỉ số phụ) và hình "
                      "diễn tiến chỉ số chính theo ngày; giá trị đầu, cuối, thay đổi tuyệt đối và tương đối; không báo "
                      "khoảng tin cậy hay p-value"),
        "mo_ta": ("Mô tả đặc điểm người bệnh (tuổi, giới, nghề nghiệp đã khử định danh; bệnh kèm; điều trị trước) bằng "
                  "lời trong phần trình bày ca; không có nhóm so sánh nên không có bảng so sánh đặc điểm ban đầu"),
        "da_bien": ("không có mô hình đa biến — báo cáo ca một người bệnh không hiệu chỉnh hiệp biến, không chọn "
                    "biến"),
    },
    "tuong_tac_sap7": ("Không áp dụng — báo cáo ca một người bệnh không có mô hình đa biến nên không có số hạng tương "
                       "tác và không có nhóm nhỏ"),
    "nhieu_g10": ("Không áp dụng theo nghĩa hiệu chỉnh — báo cáo ca một người bệnh không so sánh nhóm; lập luận nhân "
                  "quả giữa can thiệp và diễn tiến (trình tự thời gian, đáp ứng khi điều chỉnh liều, loại trừ nguyên "
                  "nhân khác) bàn ở phần hạn chế theo Murad 2018"),
}


#: 16/12/2026 — ĐỒNG THUẬN CHUYÊN GIA THEO KỸ THUẬT DELPHI (consensus study, ACCORD 2024). Đơn vị phân tích là MỤC được
#: hội đồng chọn có chủ đích chấm qua nhiều vòng ⇒ bộ máy RIÊNG (`mo_hinh_delphi.py`, họ «delphi» độc quyền của
#: hop_dong_sap): trung vị, tứ phân vị, phần trăm chấm 7–9 / 1–3 từng mục từng vòng và phân loại theo định nghĩa đồng
#: thuận định trước. Mã chuỗi «cross_sectional» (thiết kế khảo sát gần nhất của chuỗi 8 mã); K17/K18 chấm theo ACCORD
#: 2024 THAY STROBE 2007 (`kiem_chuan_de_cuong_theo_muc._THAY_BOI_BIEN_THE`) — STROBE dành cho nghiên cứu quan sát dịch
#: tễ trên một mẫu, không cho hội đồng chuyên gia. Mỗi nhóm mục ACCORD in ĐÚNG phần mà K17 chấm
#: (`sinh_de_cuong_nop_hoi_dong.NHOM_NGOAI_4_1`).
BIEN_THE["consensus_delphi"] = {
    "ten": "đồng thuận chuyên gia theo kỹ thuật Delphi",
    "ma_chuoi": ("cross_sectional",),
    "nhan_thiet_ke": "Nghiên cứu đồng thuận chuyên gia — kỹ thuật Delphi (Consensus study — Delphi technique)",
    "chuan_bao_cao": (_ACCORD,),
    "ghi_chu_chuan": ("ACCORD 2024 cho toàn bộ báo cáo (thay STROBE — chuẩn của nghiên cứu quan sát dịch tễ trên một "
                      "mẫu, không áp cho hội đồng chuyên gia chọn có chủ đích)"),
    "danh_gia_sai_lech": ("Không có công cụ nguy cơ sai lệch chuẩn cho nghiên cứu đồng thuận — chất lượng đánh giá qua "
                          "độ đầy đủ báo cáo theo ACCORD 2024 (định nghĩa đồng thuận định trước, tỷ lệ phản hồi từng "
                          "vòng, ẩn danh, phản hồi nhóm)",),
    "muc": (("ly_do_dong_thuan", "Lý do chọn phương pháp đồng thuận thay cho cách tiếp cận khác (ACCORD 2024 mục I1)"),
            ("muc_dich_pham_vi", "Mục đích, đối tượng sử dụng và phạm vi địa lý của kết quả đồng thuận (ACCORD 2024 "
                                 "mục I2)"),
            ("dang_ky", "Đăng ký đề cương trước (nền tảng, đường dẫn, ngày) hoặc nêu không đăng ký (ACCORD 2024 mục "
                        "M1)"),
            ("ban_dieu_hanh", "Ban điều hành: vai trò, chuyên môn, và ban điều hành có chấm điểm cùng hội đồng hay "
                              "không (ACCORD 2024 mục M2, M19)"),
            ("tieu_chi_thanh_vien", "Tiêu chuẩn chọn thành viên hội đồng, lý do số thành viên và người chịu trách "
                                    "nhiệm chọn (ACCORD 2024 mục M3)"),
            ("tuyen_thanh_vien", "Quy trình mời và tuyển thành viên: kênh mời, số thư mời (ACCORD 2024 mục M4)"),
            ("vai_tro_nguoi_benh", "Vai trò của người bệnh, người chăm sóc hoặc công chúng ở từng bước (ACCORD 2024 "
                                   "mục M5)"),
            ("xay_dung_muc", "Nghiên cứu chuẩn bị: cách xây dựng danh sách mục ban đầu, kể cả tìm y văn có hệ thống "
                             "(ACCORD 2024 mục M6, M7)"),
            ("tom_tat_bang_chung", "Cách tóm tắt bằng chứng hiện có và có gửi cho thành viên hay không (ACCORD 2024 "
                                   "mục M8)"),
            ("phuong_phap_dong_thuan", "Phương pháp đồng thuận, mục tiêu của từng vòng và điều chỉnh so với phương "
                                       "pháp gốc (ACCORD 2024 mục M9, M11)"),
            ("cach_trinh_bay_muc", "Cách trình bày từng mục, phương án trả lời, được giải thích hay đề xuất mục mới "
                                   "không (ACCORD 2024 mục M10)"),
            ("dinh_nghia_dong_thuan", "Định nghĩa đồng thuận định trước và lý do chọn định nghĩa đó (ACCORD 2024 mục "
                                      "M12)"),
            ("cham_lai_muc", "Mục đã đạt đồng thuận có được chấm lại ở vòng sau hay không (ACCORD 2024 mục M13)"),
            ("thu_phan_hoi", "Cách thu phản hồi ở từng vòng: hình thức, cá nhân hay theo nhóm (ACCORD 2024 mục M14)"),
            ("tong_hop_phan_hoi", "Cách xử lý và tổng hợp phản hồi, kể cả bình luận tự do (ACCORD 2024 mục M15)"),
            ("thu_phieu", "Thử trước phiếu và tài liệu: số người thử, lý do chọn, thay đổi sau thử (ACCORD 2024 mục "
                          "M16)"),
            ("phan_hoi_giua_vong", "Phản hồi cho thành viên sau mỗi vòng, định lượng và định tính (ACCORD 2024 mục "
                                   "M17)"),
            ("an_danh", "Ẩn danh: áp dụng ở đâu, với ai và cách bảo đảm (ACCORD 2024 mục M18)"),
            ("tham_gia", "Khuyến khích tham gia và điều chỉnh để dễ tiếp cận: nhắc, thù lao, ngôn ngữ (ACCORD 2024 mục "
                         "M20, M21)"),
            ("to_chuc_bao_tro", "Tổ chức bảo trợ hoặc tán thành và vai trò của họ, hoặc nêu không có (ACCORD 2024 mục "
                                "O1)")),
    "muc_tai_tong_quan": ("ly_do_dong_thuan",),
    "muc_tai_cau_hoi": ("muc_dich_pham_vi",),
    "muc_tieu_chuan_chon": ("tieu_chi_thanh_vien",),
    "muc_tai_cong_cu": ("cach_trinh_bay_muc", "thu_phieu"),
    "muc_tai_dao_duc": ("to_chuc_bao_tro",),
    # mục ACCORD chỉ có ở BÀI BÁO — điều chỉ biết sau khi các vòng kết thúc; lời khai tác giả G7
    # `gate_params.G7.bien_the_bao_cao[khoá]`, vắng ⇒ ô [CẦN] (K18 báo thiếu)
    "bao_cao_tac_gia": (
        ("thoi_gian_thuc_hien", "Thời gian thực hiện: ngày bắt đầu và thời gian của từng vòng, phân tích và mọi gia "
                                "hạn (ACCORD 2024 mục R1)", "ket_qua"),
        ("sai_lech_de_cuong", "Thay đổi so với đề cương và lý do (ACCORD 2024 mục R2)", "ket_qua"),
        ("muc_sua_bo", "Mục được sửa, gộp hoặc bỏ trong quá trình đồng thuận, lý do và vòng xảy ra (ACCORD 2024 mục "
                       "R5)", "ket_qua"),
        ("doi_chieu_y_van", "Đối chiếu kết quả đồng thuận với y văn sẵn có và lý do nếu khác (ACCORD 2024 mục D2)",
         "ban_luan_ap_dung")),
    # cỡ mẫu: số người MỜI để vòng cuối còn ≥ n_toi_thieu thành viên (Akins 2005) — bộ tính
    # `co_mau_bien_the._tinh_delphi`
    "co_mau": "rieng", "nguon_co_mau": (_AKINS_2005, _ACCORD),
    "thiet_ke_hinh": "delphi",
    "nguon_phuong_phap": (_ACCORD, _DIAMOND_2014, _AKINS_2005),
    # §4: KHÔNG viết «độ nhạy», «Cox», «hazard», «logistic có điều kiện», «ROC» (khoá họ khác phá nhánh độc quyền),
    # không «giới hạn đồng thuận» (họ Bland–Altman của biến thể method_agreement)
    "phuong_phap_sap4": ("Nghiên cứu đồng thuận chuyên gia theo kỹ thuật Delphi cải biên (ACCORD 2024, Gattrell 2024, "
                         "PMID 38261576): hội đồng chuyên gia chấm từng mục trên thang 1–9 qua các vòng định trước, có "
                         "phản hồi nhóm giữa các vòng; đơn vị phân tích là mục. Phân tích chính: với từng mục ở từng "
                         "vòng, tính số điểm, trung vị, tứ phân vị 1 và 3, phần trăm chấm 7–9 và 1–3; phân loại "
                         "theo định nghĩa đồng thuận định trước: phần trăm chấm 7–9 đạt ngưỡng thì đưa vào, phần "
                         "trăm chấm 1–3 đạt ngưỡng thì loại, còn lại chưa đồng thuận (Diamond 2014, PMID 24581294); "
                         "phân loại cuối theo vòng cuối. Số thành viên phản hồi và phần trăm phản hồi từng vòng so với "
                         "số được mời (ACCORD mục R3). Bình luận tự do của thành viên được hai người phân tích nội "
                         "dung độc lập rồi thống nhất, tóm tắt vào phản hồi nhóm (ACCORD mục M15). Hội đồng chọn có "
                         "chủ đích nên không báo khoảng tin cậy hay p-value và không suy rộng"),
    "sap_g4": {
        "quan_the": ("Mọi thành viên hội đồng chuyên gia đã phản hồi ít nhất một vòng; đơn vị phân tích là từng mục ở "
                     "từng vòng"),
        "du_lieu_thieu": (
            ("không điền khuyết: thành viên không phản hồi một vòng bị bỏ khỏi mẫu số của các mục ở vòng đó; phần trăm "
             "phản hồi từng vòng báo so với số được mời; mục không có điểm nào ở một vòng thì không phân tích"),
            ("giả định MAR theo vòng — bỏ cuộc giữa các vòng có thể liên quan ý kiến (thành viên bất đồng rời hội "
             "đồng); bàn ở phần hạn chế và báo đặc điểm người phản hồi từng vòng"),
        ),
        "quan_the_phan_tich": "Thành viên hội đồng phản hồi ở từng vòng; mẫu số của mỗi mục là số điểm của vòng đó",
        "quan_the_chinh": ("Các mục được chấm ở vòng cuối; mỗi mục phân loại theo định nghĩa đồng thuận định trước"),
        "trinh_bay": ("bảng số thành viên và phần trăm phản hồi từng vòng; bảng từng mục ở vòng cuối (trung vị, tứ "
                      "phân vị 1–3, phần trăm chấm 7–9 và 1–3, phân loại, vòng bắt đầu ổn định); hình phần trăm chấm "
                      "7–9 từng mục qua các vòng kèm đường ngưỡng; không báo khoảng tin cậy hay p-value"),
        "mo_ta": ("Mô tả đặc điểm thành viên hội đồng (chuyên ngành, số năm kinh nghiệm, nơi công tác) theo từng vòng "
                  "bằng số lượng và phần trăm; không có nhóm so sánh"),
        "da_bien": "không có mô hình đa biến — tổng hợp mô tả điểm chấm theo mục, không hiệu chỉnh, không chọn biến",
    },
    # 24/12/2026 (đọc trọn bài Delphi): bài in «Cần 36 người tham gia», «ước lượng các chỉ số theo độ chính xác định
    # trước» và ngưỡng α kèm KTC 95% cho một hội đồng chọn có chủ đích
    "ban_thao_g7": {
        "don_vi_luong": "chuyên gia", "don_vi_co_mau": "chuyên gia", "dong_tu_co_mau": "mời",
        "ten_mat_co_mau": "không phản hồi vòng cuối",
        "cau_gia_thuyet": ("Nghiên cứu mô tả ý kiến của một hội đồng chuyên gia theo định nghĩa đồng thuận định trước, "
                           "không đặt giả thuyết thống kê."),
        "khong_kiem_dinh": ("Không kiểm định giả thuyết, không tính khoảng tin cậy vì hội đồng chuyên gia được chọn có "
                            "chủ đích"),
    },
    "tuong_tac_sap7": ("Không áp dụng — nghiên cứu đồng thuận tổng hợp mô tả điểm chấm từng mục, không có mô hình đa "
                       "biến nên không có số hạng tương tác; đặc điểm thành viên chỉ mô tả theo vòng"),
    "nhieu_g10": ("Không áp dụng theo nghĩa hiệu chỉnh — nghiên cứu đồng thuận không ước lượng tác động; nguồn sai "
                  "lệch là thành phần hội đồng (tính đại diện), bỏ cuộc giữa các vòng và ảnh hưởng của phản hồi nhóm — "
                  "bàn ở phần hạn chế (ACCORD 2024 mục D1)"),
}


def bo_may(ma: Any) -> str:
    """Mã biến thể mà BỘ MÁY phân tích hiểu: biến thể kế thừa ⇒ mã gốc; còn lại (kể cả "" và mã lạ) ⇒ chính nó."""
    m = str(ma or "")
    return str(BIEN_THE.get(m, {}).get("bo_may") or m)


def muc_rieng(ma: Any) -> Tuple[Tuple[str, str], ...]:
    """Mục RIÊNG của biến thể kế thừa (không thuộc mục của bộ máy gốc) — phần bản thảo G7 phải chép thêm vì khuôn bài
    báo của bộ máy gốc đã có phần của gốc. Biến thể không kế thừa (hoặc mã lạ) ⇒ ()."""
    bt = BIEN_THE.get(str(ma or ""), {})
    goc = bt.get("bo_may")
    if not goc:
        return ()
    cua_goc = {k for k, _ in BIEN_THE[goc].get("muc", ())}
    return tuple((k, n) for k, n in bt.get("muc", ()) if k not in cua_goc)

#: Tên bác sĩ hay ghim (đã chuẩn hoá thường + gạch dưới) → khoá biến thể — để G1-AUTO-02c chỉ đúng đường.
BI_DANH: Dict[str, str] = {
    "stepped_wedge": "stepped_wedge", "steppedwedge": "stepped_wedge", "sw_crt": "stepped_wedge",
    "n_of_1": "n_of_1", "nof1": "n_of_1", "n_of_one": "n_of_1",
    "crossover": "crossover", "cross_over": "crossover", "bat_cheo": "crossover", "rct_bat_cheo": "crossover",
    "scoping": "scoping_review", "scoping_review": "scoping_review", "tong_quan_pham_vi": "scoping_review",
    "umbrella": "umbrella_review", "umbrella_review": "umbrella_review", "overview_of_reviews": "umbrella_review",
    "tong_quan_o": "umbrella_review",
    "nma": "network_meta_analysis", "network_meta_analysis": "network_meta_analysis",
    "its": "interrupted_time_series", "interrupted_time_series": "interrupted_time_series",
    "chuoi_thoi_gian_ngat_quang": "interrupted_time_series",
    "before_after": "before_after", "pre_post": "before_after", "truoc_sau": "before_after",
    "quasi": "quasi_experimental", "quasi_experimental": "quasi_experimental", "non_randomized": "quasi_experimental",
    "nonrandomized": "quasi_experimental", "gia_thuc_nghiem": "quasi_experimental",
    "single_arm": "single_arm", "mot_nhanh": "single_arm",
    "case_series": "case_series", "chuoi_ca": "case_series",
    "mendelian_randomization": "mendelian_randomization", "mendelian_randomisation": "mendelian_randomization",
    "mr": "mendelian_randomization", "ngau_nhien_mendel": "mendelian_randomization",
    "repeated_measures": "repeated_measures", "do_lap": "repeated_measures", "longitudinal": "repeated_measures",
    "do_lap_lai": "repeated_measures",
    "competing_risks": "competing_risks", "canh_tranh": "competing_risks", "nguy_co_canh_tranh": "competing_risks",
    "fine_gray": "competing_risks",
    "propensity_weighting": "propensity_weighting", "iptw": "propensity_weighting",
    "propensity_score_weighting": "propensity_weighting", "trong_so_diem_xu_huong": "propensity_weighting",
    "diem_xu_huong": "propensity_weighting",
    "count_outcome": "count_outcome", "negative_binomial": "count_outcome", "nhi_thuc_am": "count_outcome",
    "ket_cuc_dem": "count_outcome", "dem_bien_co": "count_outcome", "count_data": "count_outcome",
    "method_agreement": "method_agreement", "dong_thuan": "method_agreement", "bland_altman": "method_agreement",
    "method_comparison": "method_agreement", "so_sanh_phuong_phap": "method_agreement",
    "dong_thuan_phuong_phap_do": "method_agreement", "agreement": "method_agreement",
}

#: 16/12/2026 — cải tiến chất lượng (SQUIRE 2.0)
BI_DANH.update({"quality_improvement": "quality_improvement", "qi": "quality_improvement",
                "cai_tien_chat_luong": "quality_improvement", "squire": "quality_improvement"})
BI_DANH.update({"case_report": "case_report", "bao_cao_ca": "case_report", "bao_cao_ca_lam_sang": "case_report",
                "care": "case_report"})
BI_DANH.update({"consensus_delphi": "consensus_delphi", "delphi": "consensus_delphi", "dong_thuan_delphi":
                "consensus_delphi", "accord": "consensus_delphi"})
BI_DANH.update({"implementation": "implementation", "trien_khai": "implementation",
                "nghien_cuu_trien_khai": "implementation", "stari": "implementation"})
BI_DANH.update({"target_trial_emulation": "target_trial_emulation", "target_trial": "target_trial_emulation",
                "tte": "target_trial_emulation", "mo_phong_thu_nghiem_dich": "target_trial_emulation",
                "thu_nghiem_dich": "target_trial_emulation"})
BI_DANH.update({"pharmacoepi_rwd": "pharmacoepi_rwd", "pharmacoepidemiology": "pharmacoepi_rwd",
                "duoc_dich_te": "pharmacoepi_rwd", "duoc_dich_te_hoc": "pharmacoepi_rwd",
                "active_comparator_new_user": "pharmacoepi_rwd", "acnu": "pharmacoepi_rwd"})
BI_DANH.update({"case_cohort": "case_cohort", "case_cohort_study": "case_cohort", "ca_thuan_tap": "case_cohort",
                "nghien_cuu_ca_thuan_tap": "case_cohort", "thuan_tap_ca_thuan_tap": "case_cohort"})
BI_DANH.update({"nested_case_control": "nested_case_control", "nested_case_control_study": "nested_case_control",
                "benh_chung_long": "nested_case_control", "benh_chung_long_thuan_tap": "nested_case_control",
                "ncc": "nested_case_control"})
BI_DANH.update({"case_crossover": "case_crossover", "case_crossover_study": "case_crossover",
                "ca_bat_cheo": "case_crossover", "nghien_cuu_ca_bat_cheo": "case_crossover",
                "benh_chung_ca_bat_cheo": "case_crossover"})
BI_DANH.update({"self_controlled_case_series": "self_controlled_case_series", "sccs": "self_controlled_case_series",
                "chuoi_ca_tu_doi_chung": "self_controlled_case_series",
                "nghien_cuu_chuoi_ca_tu_doi_chung": "self_controlled_case_series",
                "self_controlled_case_series_study": "self_controlled_case_series",
                "benh_chung_sccs": "self_controlled_case_series"})
BI_DANH.update({"ecological": "ecological", "sinh_thai": "ecological", "nghien_cuu_sinh_thai": "ecological",
                "ecologic": "ecological", "ecological_study": "ecological", "ecologic_study": "ecological",
                "cat_ngang_sinh_thai": "ecological"})
#: 17/12/2026 (loại 12/23) — liên quan di truyền: bí danh theo tên tiếng Việt, tên chuẩn STREGA và tên kịch bản
BI_DANH.update({"genetic_association": "genetic_association", "di_truyen": "genetic_association",
                "lien_quan_di_truyen": "genetic_association", "nghien_cuu_lien_quan_di_truyen": "genetic_association",
                "genetic_association_study": "genetic_association", "gene_disease_association": "genetic_association",
                "case_control_di_truyen": "genetic_association",
                "benh_chung_di_truyen": "genetic_association"})
#: 17/12/2026 (loại 13/23) — thử nghiệm ngẫu nhiên giai thừa: bí danh theo tên tiếng Việt, tên CONSORT và tên kịch bản
BI_DANH.update({"factorial_rct": "factorial_rct", "factorial": "factorial_rct", "factorial_trial": "factorial_rct",
                "giai_thua": "factorial_rct", "thu_nghiem_giai_thua": "factorial_rct",
                "thu_nghiem_ngau_nhien_giai_thua": "factorial_rct", "rct_giai_thua": "factorial_rct"})

_KHUON_O_TRONG = re.compile(r"\[\s*C[ẦA]N|\[TBD\]|<\s*C[ẦA]N", re.IGNORECASE)


#: 24/12/2026: RECORD-PE 2018 mục 4.b đòi HÌNH minh hoạ thiết kế (khoảng rửa thuốc, mốc 0, cửa sổ đo hiệp biến, cửa sổ
#: phơi nhiễm, theo dõi). Trước đó bản thảo chỉ có câu «hình 2 là sơ đồ thiết kế» mà Hình 2 là sơ đồ luồng. Các mốc khai
#: ở khoá này của khối biến thể: {"don_vi": "tháng", "moc_0": "ngày cấp thuốc đầu tiên",
#: "cua_so": [{"nhan": "Khoảng rửa thuốc", "tu": -12, "den": 0}, …]}; G6 vẽ hình, G7 nhúng và ghi đúng số hình.
KHOA_MOC_SO_DO = "moc_so_do_thiet_ke"


def _la_so(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def loi_moc_so_do(meta: Optional[Mapping[str, Any]]) -> List[str]:
    """Lỗi của các mốc vẽ sơ đồ thiết kế (rỗng = vẽ được, hoặc biến thể không đòi và đề tài không khai)."""
    moc = khoi(meta).get(KHOA_MOC_SO_DO)
    if not moc:
        can = "so_do_thiet_ke" in dict(tra(meta).get("muc", ()))
        return [f"thiếu «{KHOA_MOC_SO_DO}» — các mốc thời gian để vẽ sơ đồ thiết kế (RECORD-PE 4.b)"] if can else []
    if not isinstance(moc, Mapping):
        return [f"«{KHOA_MOC_SO_DO}» phải là khối gồm don_vi, moc_0 và cua_so"]
    loi = [f"«{KHOA_MOC_SO_DO}» thiếu «{x}»" for x in ("don_vi", "moc_0") if not _co(moc.get(x))]
    cua = moc.get("cua_so")
    if not isinstance(cua, list) or len(cua) < 2:
        return [*loi, f"«{KHOA_MOC_SO_DO}.cua_so» cần ít nhất hai cửa sổ thời gian"]
    for i, c in enumerate(cua, 1):
        c = c if isinstance(c, Mapping) else {}
        if not (_co(c.get("nhan")) and _la_so(c.get("tu")) and _la_so(c.get("den")) and c["tu"] < c["den"]):
            loi.append(f"«{KHOA_MOC_SO_DO}.cua_so» dòng {i} cần nhan, tu, den là số và tu nhỏ hơn den")
    if not loi and not min(c["tu"] for c in cua) <= 0 <= max(c["den"] for c in cua):
        loi.append(f"«{KHOA_MOC_SO_DO}.cua_so»: mốc 0 nằm ngoài mọi cửa sổ")
    return loi


def moc_so_do(meta: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Các mốc vẽ sơ đồ thiết kế đã qua kiểm; {} khi đề tài không khai hoặc khai lỗi."""
    moc = khoi(meta).get(KHOA_MOC_SO_DO)
    return dict(moc) if moc and not loi_moc_so_do(meta) else {}


def _co(v: Any) -> bool:
    s = str(v or "").strip()
    return bool(s) and not _KHUON_O_TRONG.search(s)


def chuan_hoa_ma(x: Any) -> str:
    """Thường hoá, bỏ dấu tiếng Việt, mọi ký tự khác chữ/số ⇒ gạch dưới («Chuỗi ca» ≡ «chuoi_ca»)."""
    s = "".join(c for c in unicodedata.normalize("NFD", str(x or "")) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", s.replace("đ", "d").replace("Đ", "D").strip().lower()).strip("_")


def goi_y_tu_pin(pin: Any) -> Optional[Tuple[str, str]]:
    """Pin ngoài 8 mã mà là một biến thể đã biết ⇒ (khoá biến thể, mã chuỗi gợi ý); không thì None."""
    ma = BI_DANH.get(chuan_hoa_ma(pin))
    return (ma, BIEN_THE[ma]["ma_chuoi"][0]) if ma else None


def khoi(meta: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    g1 = (((meta or {}).get("gate_params") or {}).get("G1") or {}) if isinstance(meta, Mapping) else {}
    k = g1.get(KHOA_G1) if isinstance(g1, Mapping) else None
    return k if isinstance(k, dict) else {}


def tra(meta: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Mục sổ của biến thể đề tài khai ({} khi không khai hoặc mã lạ)."""
    return BIEN_THE.get(str(khoi(meta).get("ma") or ""), {})


# ─────────────── Đề tài có phải THỬ NGHIỆM LÂM SÀNG theo ICMJE không (08/12/2026, khoá hệ G8) ───────────────
# VÌ SAO Ở ĐÂY: biến thể chạy trên mã chuỗi gần nhất, nên mã chuỗi KHÔNG đủ để biết đề tài có phải thử nghiệm. Khoá hệ
# G8 lộ lỗi thật: G8-AUTO-07 (đăng ký) và G8-AUTO-08 (tuyên bố chia sẻ dữ liệu) chỉ coi mã «rct» là thử nghiệm ⇒ thử
# nghiệm một nhánh (single_arm) và can thiệp có nhóm chứng không ngẫu nhiên (quasi_experimental) — cả hai chạy trên mã
# «cohort» — được in «thiết kế quan sát — ICMJE KHUYẾN KHÍCH đăng ký» và PASS khi CHƯA ĐĂNG KÝ. Sổ biến thể là nơi duy
# nhất biết bản chất từng biến thể ⇒ phân loại đặt cạnh sổ, mọi cổng cần biết đọc chung một hàm.
# CĂN CỨ (đọc nguyên văn trang chính thức 08/12/2026, ICMJE_NGUON_DINH_NGHIA): «The ICMJE defines a clinical trial as
# any research project that prospectively assigns people» … «with or without concurrent comparison or control groups»
# … «to study the relationship between a health-related intervention and a health outcome»; can thiệp gồm cả
# «educational programs», «quality improvement interventions», «process-of-care changes». Nghiên cứu không phải thử
# nghiệm: ICMJE «encourages registration» nhưng «does not require it» (phơi nhiễm «is not dictated by the
# researchers»).
ICMJE_NGUON_DINH_NGHIA = (
    "ICMJE Recommendations (Updated January 2026) — Clinical Trial Registration: "
    "https://www.icmje.org/recommendations/browse/publishing-and-editorial-issues/clinical-trial-registration.html"
)
#: Mã thiết kế là thử nghiệm. «non_randomized» (TREND 2004 — thử nghiệm không ngẫu nhiên) có từ trước ở
#: nhat_quan_xuyen_cong.THIET_KE_CAN_THIEP và g1_quality_gate; 08/12/2026 gom về MỘT nguồn này.
MA_CHUOI_THU_NGHIEM_ICMJE = frozenset({"rct", "non_randomized"})
#: Biến thể mà bản chất là PHÂN BỔ TIẾN CỨU vào can thiệp dù chạy trên mã chuỗi quan sát — «with or without concurrent
#: comparison or control groups»; phân bổ không ngẫu nhiên vẫn là phân bổ.
BIEN_THE_THU_NGHIEM_ICMJE = frozenset({"single_arm", "quasi_experimental"})
#: Biến thể tuỳ việc nhóm nghiên cứu CÓ phân bổ can thiệp hay không (cải tiến chất lượng/giáo dục tiến cứu = thử nghiệm;
#: đánh giá hồi cứu một can thiệp không do nhóm phân bổ = không) ⇒ máy KHÔNG đoán, PI khai
#: gate_params.G1.interventional (đọc qua ``khai_can_thiep``).
BIEN_THE_CAN_KHAI_ICMJE = frozenset({"before_after", "interrupted_time_series"})
#: 16/12/2026: cải tiến chất lượng — ICMJE kể «quality improvement interventions» là can thiệp, nhưng chỉ khi nhóm
#: nghiên
#: cứu PHÂN BỔ TIẾN CỨU; đánh giá hồi cứu một sáng kiến do đơn vị triển khai thì không ⇒ PI khai, như ITS
BIEN_THE_CAN_KHAI_ICMJE = BIEN_THE_CAN_KHAI_ICMJE | {"quality_improvement"}
#: 16/12/2026: nghiên cứu triển khai — cùng lý do với ITS/cải tiến chất lượng: chiến lược phân bổ cho CƠ SỞ theo thời
#: gian; thử nghiệm hay không theo ICMJE là lời khai của PI (phân bổ tiến cứu người tham gia)
BIEN_THE_CAN_KHAI_ICMJE = BIEN_THE_CAN_KHAI_ICMJE | {"implementation"}
#: Lời khai «nhóm nghiên cứu có PHÂN BỔ TIẾN CỨU người tham gia vào can thiệp không» là QUYẾT ĐỊNH THIẾT KẾ ⇒ khoá
#: chuẩn ở G1 (có trước khi lập hồ sơ đăng ký G2). ``gate_params.G8.interventional`` là khoá CŨ (trước 08/12/2026
#: chỉ G8 đọc) — vẫn đọc làm nguồn lùi để đề tài đã khai ở G8 không phải khai lại.
KHOA_KHAI_CAN_THIEP = "gate_params.G1.interventional"
NOI_KHAI_CAN_THIEP = ("G1", "G8")


def ma_bien_the(meta: Optional[Mapping[str, Any]]) -> str:
    """Mã biến thể đề tài khai ở ``gate_params.G1.bien_the_thiet_ke.ma`` ("" khi không khai)."""
    return str(khoi(meta).get("ma") or "").strip()


def la_thu_nghiem_icmje(design_code: Any, khai_interventional: Any = None,
                        bien_the: Any = "") -> Tuple[Optional[bool], str]:
    """(True = thử nghiệm · False = không · None = PI phải khai, lý do một câu).

    Mã chuỗi «rct» ⇒ thử nghiệm. Biến thể thuộc ``BIEN_THE_THU_NGHIEM_ICMJE`` ⇒ thử nghiệm bất kể mã chuỗi (lời khai
    ``interventional=false`` MÂU THUẪN định nghĩa, không miễn được). PI khai ``interventional=true`` ⇒ thử nghiệm. Biến
    thể thuộc ``BIEN_THE_CAN_KHAI_ICMJE`` chưa khai ⇒ None (cổng gọi phải ra REVIEW, không im lặng coi là quan sát). Còn
    lại ⇒ không. ``khai_interventional``: lời khai của PI (``khai_can_thiep``) — chỉ bool mới tính là lời khai."""
    ma = str(design_code or "").strip().lower()
    bt = str(bien_the or "").strip()
    khai = khai_interventional if isinstance(khai_interventional, bool) else None
    if ma in MA_CHUOI_THU_NGHIEM_ICMJE:
        return True, f"mã thiết kế «{ma}» là thử nghiệm lâm sàng"
    if bt in BIEN_THE_THU_NGHIEM_ICMJE:
        ly_do = (f"biến thể «{bt}» phân bổ TIẾN CỨU người tham gia vào can thiệp — là thử nghiệm lâm sàng theo định "
                 "nghĩa ICMJE («with or without concurrent comparison or control groups») dù chạy trên mã chuỗi "
                 f"«{ma or '?'}»")
        if khai is False:
            ly_do += (f"; lời khai {KHOA_KHAI_CAN_THIEP}=false MÂU THUẪN định nghĩa này — không dùng được để "
                      "miễn đăng ký")
        return True, ly_do
    if khai is True:
        return True, f"PI khai {KHOA_KHAI_CAN_THIEP}=true (phân bổ tiến cứu vào can thiệp)"
    if bt in BIEN_THE_CAN_KHAI_ICMJE and khai is None:
        return None, (f"biến thể «{bt}» có thể là can thiệp do nhóm nghiên cứu phân bổ tiến cứu (cải tiến chất lượng, "
                      "giáo dục — ICMJE coi là thử nghiệm) hoặc đánh giá một can thiệp không do nhóm phân bổ "
                      f"(không bắt buộc đăng ký) — PI khai {KHOA_KHAI_CAN_THIEP}=true/false")
    return False, "không phải thử nghiệm lâm sàng theo định nghĩa ICMJE"


def khai_can_thiep(meta: Optional[Mapping[str, Any]]) -> Tuple[Optional[bool], bool]:
    """(lời khai «có phân bổ tiến cứu vào can thiệp», hai nơi khai NGƯỢC nhau?) — đọc ``NOI_KHAI_CAN_THIEP``.

    Chỉ bool mới là lời khai (chuỗi «true» không tính). G1 và G8 cùng khai mà ngược nhau ⇒ (True, True): theo CHIỀU AN
    TOÀN coi là thử nghiệm (đòi đăng ký tiến cứu, kế hoạch an toàn, đủ yếu tố đồng thuận) cho tới khi PI sửa cho thống
    nhất — cổng gọi phải báo REVIEW khi cờ thứ hai bật, không im lặng chọn một bên."""
    gp = (meta or {}).get("gate_params") if isinstance(meta, Mapping) else None
    gp = gp if isinstance(gp, Mapping) else {}
    vals = []
    for cong in NOI_KHAI_CAN_THIEP:
        k = gp.get(cong)
        v = k.get("interventional") if isinstance(k, Mapping) else None
        if isinstance(v, bool):
            vals.append(v)
    if not vals:
        return None, False
    if len(set(vals)) > 1:
        return True, True
    return vals[0], False


def phan_loai_de_tai(meta: Optional[Mapping[str, Any]], design_code: Any = None) -> Tuple[Optional[bool], str]:
    """``la_thu_nghiem_icmje`` trên CHÍNH đề tài: mã chuỗi (``design_code`` vắng ⇒ G1), biến thể G1, lời khai PI.

    MỘT cửa cho mọi cổng cần biết đề tài có phải thử nghiệm (G2 đăng ký/ICF/an toàn, kiểm nhất quán xuyên cổng, G8)."""
    ma = design_code if design_code else _ma_chuoi_de_tai(meta)
    khai, nguoc = khai_can_thiep(meta)
    kq, ly_do = la_thu_nghiem_icmje(ma, khai, ma_bien_the(meta))
    if nguoc:
        ly_do += ("; gate_params.G1.interventional và gate_params.G8.interventional khai NGƯỢC nhau — tạm coi là thử "
                  "nghiệm (chiều an toàn), PI sửa cho thống nhất")
    return kq, ly_do


def _ma_chuoi_de_tai(meta: Optional[Mapping[str, Any]]) -> str:
    g1 = (((meta or {}).get("gate_params") or {}).get("G1") or {}) if isinstance(meta, Mapping) else {}
    d = g1.get("design") if isinstance(g1, Mapping) else None
    if not d and isinstance(meta, Mapping):
        d = meta.get("design_code")
    return str(d or "").strip()


#: Biến thể chạy trên mã chuỗi KHÁC «rct» nhưng là THỬ NGHIỆM LÂM SÀNG theo định nghĩa ICMJE (Recommendations §III.L.1,
#: trang «Clinical Trial Registration» đọc lại ngày 08/12/2026: «any research project that prospectively assigns people
#: or a group of people to an intervention, with or without concurrent comparison or control groups»). Hai biến thể dưới
#: đây phân bổ TIẾN CỨU người tham gia vào can thiệp — một nhánh không nhóm chứng, hoặc có nhóm chứng không ngẫu nhiên.
#: Biến thể chạy trên «rct» (bậc thang, bắt chéo, N-of-1, kết cục đếm) đã là thử nghiệm nhờ mã chuỗi.
#: CỐ Ý KHÔNG gồm trước–sau và chuỗi thời gian ngắt quãng: hai thiết kế này thường đánh giá một thay đổi thực hành hay
#: chính sách đã xảy ra, không do nhóm nghiên cứu phân bổ — có phân bổ tiến cứu thì PI khai tường minh
#: `gate_params.G8.interventional = true` (các cổng đọc lời khai đó). Ép cả hai thành thử nghiệm sẽ đòi số đăng ký
#: không tồn tại cho nghiên cứu hồi cứu — báo đỏ giả.
BIEN_THE_THU_NGHIEM_LAM_SANG = frozenset({"single_arm", "quasi_experimental"})


def la_thu_nghiem_lam_sang(meta: Optional[Mapping[str, Any]],
                           ma_chuoi: Optional[str] = None) -> Tuple[bool, str]:
    """(đề tài có phải thử nghiệm lâm sàng theo ICMJE không, lý do) — MỘT nguồn cho mọi cổng đòi yêu cầu riêng của thử
    nghiệm (tuyên bố chia sẻ dữ liệu, đăng ký).

    08/12/2026 (khoá hệ G9): G9-HUMAN-05 chỉ ép `data_availability.clinical_trial = true` khi mã chuỗi là «rct» — thử
    nghiệm một nhánh và can thiệp có nhóm chứng không ngẫu nhiên (mã chuỗi «cohort») tự khai «không phải thử nghiệm»
    vẫn READY, bỏ qua yêu cầu tuyên bố chia sẻ dữ liệu ICMJE §III.L.3 dành cho báo cáo kết quả thử nghiệm.
    `ma_chuoi` vắng ⇒ đọc `gate_params.G1.design`/`design_code`."""
    mc = str(ma_chuoi or _ma_chuoi_de_tai(meta)).strip()
    if mc == "rct":
        return True, "mã thiết kế rct"
    ma = str(khoi(meta).get("ma") or "")
    if ma in BIEN_THE_THU_NGHIEM_LAM_SANG:
        return True, f"biến thể «{ma}» ({BIEN_THE[ma]['ten']}) phân bổ tiến cứu vào can thiệp"
    return False, ""


def la_can_thiep(meta: Optional[Mapping[str, Any]], ma_chuoi: Optional[str] = None) -> Tuple[bool, str]:
    """(đề tài có can thiệp do nghiên cứu phân bổ không, lý do) — nguồn cho G9-HUMAN-05, tám nguyên tắc đề cương và hồ
    sơ sau chấp thuận. G8-AUTO-07/08 đọc `la_thu_nghiem_icmje` (khoá hệ G8) — cùng định nghĩa ICMJE, thêm giá trị «PI
    phải khai» cho trước–sau/ITS; hợp nhất hai hàm thuộc PR G2 phân loại thử nghiệm.

    08/12/2026 (khoá hệ G9, nối tiếp): năm nơi đó so cứng mã «rct» (hoặc {rct, non_randomized}) ⇒ thử nghiệm một nhánh
    và can thiệp có nhóm chứng không ngẫu nhiên (mã chuỗi «cohort») bị coi là quan sát: G8 không đòi đăng ký, đối chiếu
    xuyên cổng báo LỆCH CỨNG GIẢ khi bản đăng ký khai đúng «Interventional». Gồm: `la_thu_nghiem_lam_sang` (định nghĩa
    ICMJE) ∪ mã chuẩn hoá «non_randomized» ∪ lời khai tường minh của PI `gate_params.G8.interventional = true` (đường
    cho trước–sau/ITS có phân bổ tiến cứu)."""
    co, ly = la_thu_nghiem_lam_sang(meta, ma_chuoi)
    if co:
        return True, ly
    if str(ma_chuoi or _ma_chuoi_de_tai(meta)).strip() == "non_randomized":
        return True, "mã thiết kế non_randomized"
    g8 = (((meta or {}).get("gate_params") or {}).get("G8") or {}) if isinstance(meta, Mapping) else {}
    if isinstance(g8, Mapping) and g8.get("interventional") is True:
        return True, "PI khai gate_params.G8.interventional = true"
    return False, ""


def kiem(meta: Optional[Mapping[str, Any]], ma_chuoi: Optional[str] = None) -> List[str]:
    """Lỗi của khối biến thể (rỗng = đạt; đề tài không khai ⇒ rỗng). `ma_chuoi`: mã thiết kế G1 đang dùng (vắng ⇒
    đọc gate_params.G1.design / design_code)."""
    k = khoi(meta)
    if not k:
        return []
    ma = str(k.get("ma") or "")
    if ma not in BIEN_THE:
        return [f"ma «{ma}» không thuộc sổ biến thể {sorted(BIEN_THE)}"]
    bt = BIEN_THE[ma]
    loi: List[str] = []
    mc = str(ma_chuoi or _ma_chuoi_de_tai(meta))
    if mc not in bt["ma_chuoi"]:
        loi.append(f"biến thể «{ma}» chạy trên mã chuỗi {list(bt['ma_chuoi'])}; đề tài đang «{mc or 'chưa có'}» — PI "
                   f"ghim gate_params.G1.design = «{bt['ma_chuoi'][0]}»")
    for khoa, nhan in (_LY_DO,) + tuple(bt["muc"]):
        if not _co(k.get(khoa)):
            loi.append(f"thiếu «{khoa}» — {nhan}")
    loi += loi_moc_so_do(meta)
    if bt.get("so_diem"):
        for khoa in ("so_diem_truoc", "so_diem_sau"):
            v = k.get(khoa)
            if not isinstance(v, int) or v < SO_DIEM_TOI_THIEU_ITS:  # True/False là int 1/0 < 3 ⇒ cũng bị chặn
                loi.append(f"«{khoa}» phải là số nguyên ≥ {SO_DIEM_TOI_THIEU_ITS} (Cochrane EPOC: ≥ 3 điểm dữ liệu "
                           "trước và sau can thiệp)")
    if bt["co_mau"] == "rieng":
        cm = k.get("co_mau") if isinstance(k.get("co_mau"), dict) else {}
        for khoa, nhan in (("phuong_phap", "phương pháp tính cỡ mẫu/lực mẫu riêng của thiết kế"),
                           ("nguon", "nguồn phương pháp (PMID/DOI) và nguồn tham số"),
                           ("ket_qua", "cỡ mẫu hoặc lực mẫu thu được")):
            if not _co(cm.get(khoa)):
                loi.append(f"co_mau thiếu «{khoa}» — {nhan} (công thức của mã chuỗi ở G3 không đại diện cho "
                           "thiết kế này)")
        loi += _kiem_bo_tinh(ma, cm, k)
    return loi


#: Khối biến thể → tham số bộ tính mà G1 đã khai ở chỗ khác: ITS — số điểm trước/sau là MỘT chuỗi (04/12/2026).
_THAM_SO_TU_KHOI = {"interrupted_time_series": (("so_diem_truoc", "n_truoc"), ("so_diem_sau", "n_sau"))}


def _tham_so_bo_tinh(ma: str, k: Optional[Mapping[str, Any]],
                     ts: Mapping[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """(tham số đem vào bộ tính, lỗi lệch). ITS: `so_diem_truoc`/`so_diem_sau` của khối là nguồn DUY NHẤT của
    n_truoc/n_sau — tham_so khai số khác ⇒ lỗi (không để bộ tính chứng lực cho một chuỗi khác chuỗi đề tài khai). Số
    điểm không hợp lệ đã bị `kiem` báo ⇒ không tiêm."""
    ra, loi = dict(ts), []
    for khoa_khoi, khoa_ts in _THAM_SO_TU_KHOI.get(bo_may(ma), ()):
        v = (k or {}).get(khoa_khoi)
        if isinstance(v, bool) or not isinstance(v, int) or v < SO_DIEM_TOI_THIEU_ITS:
            continue
        if khoa_ts in ts and ts[khoa_ts] != v:
            loi.append(f"co_mau.tham_so.{khoa_ts} = {ts[khoa_ts]} lệch «{khoa_khoi}» = {v} của khối biến thể — một "
                       "chuỗi chỉ có một số điểm; sửa cho khớp")
        ra[khoa_ts] = v
    return ra, loi


def _kiem_bo_tinh(ma: str, cm: Mapping[str, Any], k: Optional[Mapping[str, Any]] = None) -> List[str]:
    """01/12/2026: biến thể có bộ tính của hệ ⇒ máy TÍNH LẠI từ `co_mau.tham_so`; kết quả khai phải chứa đúng số bộ tính
    ra. Biến thể chưa có bộ tính ⇒ [] (⚪, vẫn dựa vào khai báo có nguồn). `k`: khối biến thể (ITS lấy số điểm từ
    đó)."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    if ma not in CMB.BIEN_THE_CO_BO_TINH:
        return []
    ts = cm.get("tham_so")
    if not isinstance(ts, Mapping):
        return [f"co_mau thiếu «tham_so» — biến thể «{ma}» có bộ tính của hệ (tools/co_mau_bien_the.py): khai tham số "
                "để máy tính lại cỡ mẫu"]
    ts, loi_lech = _tham_so_bo_tinh(ma, k, ts)
    kq = CMB.tinh(ma, ts)
    loi = loi_lech + list(kq["loi"])
    # 04/12/2026: «38.852 người» (nhóm nghìn K11) khớp bộ tính ra 38852 — bỏ dấu chấm nhóm nghìn trước khi so
    ket_qua = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", re.sub(r"\s+", " ", str(cm.get("ket_qua") or "")))
    thieu = [x for x in kq["can_co"] if x not in ket_qua]
    if thieu:
        loi.append(f"co_mau.ket_qua không khớp bộ tính — thiếu {thieu}; bộ tính ra: {kq['mo_ta']}")
    return loi


def mo_ta_bo_tinh(meta: Optional[Mapping[str, Any]]) -> str:
    """Kết quả bộ tính của hệ cho khối đang khai ('' khi biến thể chưa có bộ tính hoặc tham số chưa đủ)."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    k = khoi(meta)
    cm = k.get("co_mau") if isinstance(k.get("co_mau"), dict) else {}
    if k.get("ma") not in CMB.BIEN_THE_CO_BO_TINH or not isinstance(cm.get("tham_so"), Mapping):
        return ""
    kq = CMB.tinh(str(k["ma"]), _tham_so_bo_tinh(str(k["ma"]), k, cm["tham_so"])[0])
    return CMB.them_don_vi(kq["mo_ta"], _ket_cuc_chinh(meta)) if kq["ket_qua"] is not None or kq.get("chua_do") else ""


def _ket_cuc_chinh(meta: Optional[Mapping[str, Any]]) -> Any:
    """Kết cục chính khai ở G1 (`gate_params.G1.primary_outcome`); chưa khai thì None."""
    g1 = ((meta or {}).get("gate_params") or {}).get("G1")
    return g1.get("primary_outcome") if isinstance(g1, Mapping) else None



def ly_do_khong_co_mau(meta: Optional[Mapping[str, Any]]) -> Optional[str]:
    """Lý do biến thể KHÔNG có cỡ mẫu (11/12/2026 — tổng quan phạm vi: không gộp hiệu ứng ⇒ không có ước lượng cần lực)
    — MỘT nguồn cho bộ sinh `run_g3_auto.py` và cổng `g3_quality_gate.py`. None ⇒ không áp (không khai biến thể, hoặc
    biến thể vẫn cần RIS/công thức như tổng quan ô, gộp mạng lưới)."""
    v = tra(meta).get("ly_do_khong_co_mau")
    return str(v) if v else None


def khong_gop_dinh_luong(meta: Optional[Mapping[str, Any]]) -> bool:
    """Biến thể KHÔNG gộp định lượng (11/12/2026 — tổng quan phạm vi lập bản đồ, PRISMA-ScR) ⇒ nhiệm vụ hội đồng có điều
    kiện «tổng quan hệ thống có gộp định lượng» (G5-T2, G6-T2) không áp dụng dù mã chuỗi là sr_ma. False khi không khai
    biến thể hoặc biến thể có gộp (tổng quan ô, gộp mạng lưới)."""
    return tra(meta).get("gop_dinh_luong") is False


def co_mau_cho_g3(meta: Optional[Mapping[str, Any]], he_so: float = 1.0, luc: Optional[float] = None,
                  alpha: Optional[float] = None) -> Optional[Dict[str, Any]]:
    """Cỡ mẫu của BIẾN THỂ cho G3 (04/12/2026) — MỘT nguồn cho bộ sinh `run_g3_auto.py` và cổng `g3_quality_gate.py`.

    Đề tài khai biến thể có bộ tính của hệ VÀ có `co_mau.tham_so` ⇒ `co_mau_bien_the.n_toi_thieu` (N tối thiểu phân tích
    được, số nhóm, số cụm, mô tả, nguồn, lỗi). None ⇒ không áp (không khai biến thể · biến thể chưa có bộ tính · thiếu
    tham_so — trường hợp cuối G1-AUTO-02f đã chặn). Vì sao: kịch bản trọn vòng bậc thang (24 phòng khám, 4 bước) cho
    thấy G3 tính stepped-wedge như RCT cụm song song (DE 3,45 ⇒ N tối thiểu 1.484) trong khi Hussey & Hughes 2007 cho
    960 người phân tích được đủ lực 82,5 % — G3-AUTO-13 báo «thiếu lực» sai."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    k = khoi(meta)
    ma = str(k.get("ma") or "")
    cm = k.get("co_mau") if isinstance(k.get("co_mau"), Mapping) else {}
    if ma not in CMB.BIEN_THE_CO_BO_TINH or not isinstance(cm.get("tham_so"), Mapping):
        return None
    kq = CMB.n_toi_thieu(ma, _tham_so_bo_tinh(ma, k, cm["tham_so"])[0], he_so=he_so, luc=luc, alpha=alpha)
    if isinstance(kq, dict) and kq.get("mo_ta"):  # đề cương, SAP và bài báo cùng chép câu này: kèm đơn vị từ đây
        kq["mo_ta"] = CMB.them_don_vi(kq["mo_ta"], _ket_cuc_chinh(meta))
    return kq


def phuong_phap_sap4(meta: Optional[Mapping[str, Any]]) -> Optional[str]:
    """Phương pháp CHÍNH mà SAP §4 phải in khi biến thể có phân tích riêng không suy được từ thước đo hiệu ứng của mã
    chuỗi (04/12/2026 — ITS: hồi quy phân đoạn); None khi không khai biến thể hoặc biến thể dùng phương pháp của mã
    chuỗi. `run_g4_auto` dùng dòng này thay dòng theo effect_type, nên họ mô hình SAP (hop_dong_sap.ho_mo_hinh) khớp
    phân tích G6 thật. Mục sổ là dict (05/12/2026 — trước–sau) ⇒ chọn theo `co_mau.tham_so.ket_cuc` (vắng ⇒
    «lien_tuc», như bộ tính G3); khối khai KHÔNG ghép cặp ⇒ None (hai mẫu độc lập — dòng của mã chuỗi đúng). Dict có
    khoá «khac» (24/12/2026 — bắt chéo) ⇒ chọn theo thước đo hiệu ứng ở G3 (vắng ⇒ MD, kết cục liên tục của bộ tính
    Julious)."""
    v = tra(meta).get("phuong_phap_sap4")
    if isinstance(v, Mapping) and "khac" in v:
        g3 = ((meta or {}).get("gate_params") or {}).get("G3") or {}
        return str(v.get(str(g3.get("effect_type") or "MD").strip().upper()) or v["khac"])
    if isinstance(v, Mapping):
        if not truoc_sau_ghep_cap(meta):
            return None
        v = v.get(str(_tham_so_khoi(meta).get("ket_cuc") or "lien_tuc"))
    return str(v) if v else None


def _tham_so_khoi(meta: Optional[Mapping[str, Any]]) -> Mapping[str, Any]:
    cm = khoi(meta).get("co_mau")
    return cm["tham_so"] if isinstance(cm, Mapping) and isinstance(cm.get("tham_so"), Mapping) else {}


def truoc_sau_ghep_cap(meta: Optional[Mapping[str, Any]]) -> bool:
    """Đề tài khai biến thể trước–sau GHÉP CẶP (cùng người đo hai lần) — MỘT chỗ quyết định cho SAP §4, ma trận MT-13
    và G6. `co_mau.tham_so.ghep_cap` vắng ⇒ ghép cặp (mặc định của bộ tính G3); khai không ghép cặp ⇒ False."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    return str(khoi(meta).get("ma") or "") == "before_after" and \
        not CMB._khong_ghep_cap(_tham_so_khoi(meta).get("ghep_cap", True))


def lich_do_lap(meta: Optional[Mapping[str, Any]]) -> Optional[List[float]]:
    """06/12/2026 (G6 phương án b, M1 trọn vòng): lịch đo của biến thể ĐO LẶP (repeated_measures) — thời điểm đo khai ở
    `co_mau.tham_so.thoi_diem` (CÙNG tham số bộ tính G3 Heo & Leon dùng). MỘT chỗ cho ma trận MT-14 (số cột đo lặp) và
    G6 (dạng rộng → dài). Không khai biến thể đo lặp hoặc lịch không hợp lệ ⇒ None."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    if str(khoi(meta).get("ma") or "") != "repeated_measures":
        return None
    try:
        return [float(x) for x in CMB._thoi_diem_do_lap(_tham_so_khoi(meta).get("thoi_diem"))]
    except (TypeError, ValueError):
        return None


def moc_thoi_gian_ca(meta: Optional[Mapping[str, Any]]) -> Optional[List[float]]:
    """16/12/2026 (báo cáo ca): ngày các mốc theo dõi định trước — `co_mau.tham_so.thoi_diem` (CÙNG tham số bộ tính G3
    `co_mau_bien_the._tinh_bao_cao_ca` kiểm). MỘT chỗ cho G6 (cột chỉ số ↔ ngày của dòng thời gian). Không khai biến thể
    báo cáo ca hoặc lịch không hợp lệ (< 2 mốc, âm, không tăng ngặt) ⇒ None."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    if str(khoi(meta).get("ma") or "") != "case_report":
        return None
    try:
        return [float(x) for x in CMB.moc_bao_cao_ca(_tham_so_khoi(meta).get("thoi_diem"))]
    except (TypeError, ValueError):
        return None


def quy_tac_delphi(meta: Optional[Mapping[str, Any]]) -> Optional[Dict[str, Any]]:
    """16/12/2026 (đồng thuận Delphi): số vòng, ngưỡng đồng thuận và số người mời — `co_mau.tham_so` (CÙNG tham số bộ
    tính G3 `co_mau_bien_the._tinh_delphi` kiểm; số người mời = N bộ tính ra). MỘT chỗ cho G6 (cột mục ↔ vòng, mẫu số
    phần trăm phản hồi). Không khai biến thể Delphi hoặc tham số không hợp lệ ⇒ None."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    if str(khoi(meta).get("ma") or "") != "consensus_delphi":
        return None
    kq = CMB.tinh("consensus_delphi", dict(_tham_so_khoi(meta)))
    if kq["loi"] or not kq["ket_qua"]:
        return None
    r = kq["ket_qua"]
    return {"so_vong": int(r["so_vong"]), "nguong": float(r["nguong_dong_thuan"]), "n_moi": int(r["n_moi"])}


def _theo_ghep(meta: Optional[Mapping[str, Any]], v: Any) -> Any:
    """Giá trị sổ dạng {"ghep_cap": …, "khong_ghep_cap": …} (05/12/2026 — trước–sau) ⇒ chọn theo `truoc_sau_ghep_cap`;
    dạng {"theo_ma_chuoi": {"rct": …}} (06/12/2026 — đo lặp) ⇒ chọn theo mã chuỗi G1; vắng nhánh ⇒ None (giữ câu của mã
    chuỗi). Giá trị thường trả nguyên."""
    if isinstance(v, Mapping) and v and set(v) <= {"ghep_cap", "khong_ghep_cap"}:
        return v.get("ghep_cap" if truoc_sau_ghep_cap(meta) else "khong_ghep_cap")
    if isinstance(v, Mapping) and set(v) == {"theo_ma_chuoi"}:
        # 06/12/2026 (đo lặp): giá trị theo MÃ CHUỖI của đề tài (rct/cohort); vắng nhánh ⇒ None (khuôn mã chuỗi)
        return (v["theo_ma_chuoi"] or {}).get(_ma_chuoi_de_tai(meta))
    return v


def danh_gia_sai_lech(meta: Optional[Mapping[str, Any]]) -> List[str]:
    """Công cụ đánh giá nguy cơ sai lệch của biến thể, đúng theo mã chuỗi của đề tài.

    24/12/2026: đo lặp và nguy cơ cạnh tranh nhận cả thử nghiệm lẫn thuần tập; SAP và đề cương nộp in cả hai công cụ
    kèm chữ «khi mã chuỗi là …» dù đề tài đã biết mình thuộc loại nào. Chưa rõ mã chuỗi ⇒ nêu đủ các công cụ."""
    ra: List[str] = []
    for x in tra(meta).get("danh_gia_sai_lech", ()):
        v = _theo_ghep(meta, x)
        ra.append(str(v) if v else " hoặc ".join(str(y) for y in x["theo_ma_chuoi"].values()))
    return ra


def tuong_tac_sap7(meta: Optional[Mapping[str, Any]]) -> Optional[str]:
    """Dòng «Kiểm định tương tác» của SAP §7 khi biến thể không có số hạng tương tác (04/12/2026 — ITS một chuỗi tổng
    hợp); None ⇒ giữ dòng khuôn của mã chuỗi."""
    v = _theo_ghep(meta, tra(meta).get("tuong_tac_sap7"))
    return str(v) if v else None


def nhieu_g10(meta: Optional[Mapping[str, Any]]) -> Optional[str]:
    """Dòng «Yếu tố nhiễu» của đề cương thống nhất G10 khi biến thể kiểm soát nhiễu bằng thiết kế (05/12/2026 — ITS);
    None ⇒ quyet_dinh_da_chot rút từ mã chuỗi/ma trận G3 như cũ."""
    v = _theo_ghep(meta, tra(meta).get("nhieu_g10"))
    return str(v) if v else None


def thiet_ke_hinh(meta: Optional[Mapping[str, Any]]) -> Optional[str]:
    """Khoá danh mục hình riêng của biến thể ở `ve_bieu_do.DANH_MUC` (05/12/2026 — ITS: hình chuỗi thời gian thay forest
    ước lượng hiệu chỉnh của thuần tập); None ⇒ G6 kiểm hình theo mã chuỗi như cũ."""
    v = _theo_ghep(meta, tra(meta).get("thiet_ke_hinh"))
    return str(v) if v else None


def hinh_2_g10(meta: Optional[Mapping[str, Any]]) -> Optional[Tuple[str, str]]:
    """(tên, yêu cầu) Hình 2 của danh mục bảng/hình đề cương thống nhất G10 khi biến thể có hình chính riêng (05/12/2026
    — ITS); None ⇒ `skill_standards.hinh_theo_thiet_ke` theo mã chuỗi."""
    v = _theo_ghep(meta, tra(meta).get("hinh_2_g10"))
    return (str(v[0]), str(v[1])) if v else None


def nhan_thiet_ke(meta: Optional[Mapping[str, Any]]) -> Optional[str]:
    """Nhãn thiết kế G1 (`design.primary`) của biến thể có nhãn riêng (05/12/2026 — ITS); None ⇒ nhãn của mã chuỗi."""
    v = _theo_ghep(meta, tra(meta).get("nhan_thiet_ke"))
    return str(v) if v else None


#: 23/12/2026 (đọc bản thảo giả lập như phản biện): thử nghiệm ngẫu nhiên THEO CỤM song song chạy trên mã «rct» và không
#: khai biến thể nào, nên bản thảo, sơ đồ luồng và Tóm tắt gọi người bệnh là «được phân bổ ngẫu nhiên» trong khi đơn vị
#: được phân bổ là cụm (CONSORT mở rộng cho thử nghiệm cụm, PMID 22951546, mục 1b, 3a, 13a).
RCT_THEO_CUM = {
    "ten": "Thử nghiệm ngẫu nhiên có đối chứng theo cụm (cluster RCT)",
    "mau_so_do_luong": "rct_cum",
    "cau_phan_bo_luong": "được tuyển ở các cụm đã phân bổ ngẫu nhiên",
    "chuan_kem": "phần mở rộng CONSORT 2010 cho thử nghiệm theo cụm",
    "cau_itt": ("mọi cụm được ngẫu nhiên hoá và mọi người đã tuyển ở các cụm đó, phân tích theo nhóm mà cụm được "
                "phân bổ"),
}
#: quần thể ý định điều trị khi đơn vị được ngẫu nhiên hoá là từng người vào một trong các nhóm
CAU_ITT = "mọi người được ngẫu nhiên hoá, phân tích theo nhóm được phân bổ"


def ngau_nhien_theo_cum(meta: Optional[Mapping[str, Any]]) -> bool:
    """Thử nghiệm ngẫu nhiên theo cụm song song: mã chuỗi «rct», không khai biến thể, G3 tính cỡ mẫu bằng ICC và cỡ cụm.
    Biến thể có khuôn riêng (bậc thang…) giữ khuôn đó."""
    g3 = (((meta or {}).get("gate_params") or {}).get("G3") or {}) if isinstance(meta, Mapping) else {}

    def _so(x: Any) -> bool:
        return isinstance(x, (int, float)) and not isinstance(x, bool)

    return (isinstance(g3, Mapping) and _ma_chuoi_de_tai(meta) == "rct" and not khoi(meta).get("ma")
            and _so(g3.get("icc")) and _so(g3.get("cluster_size")))


def cau_itt(meta: Optional[Mapping[str, Any]]) -> str:
    """Quần thể ý định điều trị nói theo ĐƠN VỊ được ngẫu nhiên hoá (CONSORT cho thử nghiệm cụm mục 16, bậc thang 2018,
    bắt chéo 2019). 25/12/2026: SAP của thử nghiệm cụm và bậc thang viết «mọi người được ngẫu nhiên hoá» trong khi đơn
    vị được ngẫu nhiên hoá là phòng khám; thử nghiệm bắt chéo viết «theo nhóm» trong khi người được phân bổ vào trình
    tự."""
    if ngau_nhien_theo_cum(meta):
        return str(RCT_THEO_CUM["cau_itt"])
    return str(tra(meta).get("cau_itt") or CAU_ITT)


def mau_so_do_luong(meta: Optional[Mapping[str, Any]]) -> Optional[str]:
    """Khoá mẫu sơ đồ luồng riêng của biến thể ở `ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE` (05/12/2026 — bắt chéo: hộp
    theo từng trình tự và từng giai đoạn; 23/12/2026 — ngẫu nhiên theo cụm); None ⇒ mẫu của mã chuỗi."""
    v = tra(meta).get("mau_so_do_luong") or (RCT_THEO_CUM["mau_so_do_luong"] if ngau_nhien_theo_cum(meta) else None)
    return str(v) if v else None


def ban_thao_g7(meta: Optional[Mapping[str, Any]], khoa: str) -> Optional[str]:
    """Câu bản thảo G7 của biến thể theo khoá («theo_doi» — STROBE 6a, «mat_theo_doi» — STROBE 12d; 05/12/2026 — ITS;
    «thoi_gian_theo_doi» — STROBE 14c, 06/12/2026 — can thiệp có nhóm chứng không ngẫu nhiên); None ⇒ G7 giữ khuôn của
    mã chuỗi."""
    v = tra(meta).get("ban_thao_g7")
    v = _theo_ghep(meta, v.get(khoa)) if isinstance(v, dict) else None
    return str(v) if v else None


def tu_doi_chung(meta: Optional[Mapping[str, Any]]) -> Optional[Dict[str, str]]:
    """Tên gọi của người, dòng dữ liệu, dòng ca và dòng đối chứng khi mỗi người là đối chứng của CHÍNH mình trong bộ máy
    bệnh–chứng ghép cặp (24/12/2026 — ca bắt chéo); None ⇒ đối chứng là người khác, mỗi dòng một người."""
    v = tra(meta).get("tu_doi_chung")
    return dict(v) if isinstance(v, Mapping) and v else None


def cau_co_mau(meta: Optional[Mapping[str, Any]]) -> Tuple[str, str, Optional[str]]:
    """(động từ, đơn vị, tên phần mất) của câu «Nghiên cứu cần … N …» (24/12/2026): ngẫu nhiên Mendel dùng dữ liệu GWAS
    đã công bố mà G3 ghi «cần tuyển 42420 người tham gia», báo cáo ca ghi «cần tuyển 1 người tham gia». Tên phần mất
    (Delphi: «không phản hồi vòng cuối») vắng ⇒ None, G3 gọi theo mã thiết kế."""
    return (ban_thao_g7(meta, "dong_tu_co_mau") or "tuyển", ban_thao_g7(meta, "don_vi_co_mau") or "người tham gia",
            ban_thao_g7(meta, "ten_mat_co_mau"))


def sap_g4(meta: Optional[Mapping[str, Any]], khoa: str) -> Any:
    """Dòng SAP G4 của biến thể theo khoá («quan_the» — §4, «du_lieu_thieu» — §6 dạng (chiến lược, giả định);
    05/12/2026 — trước–sau ghép cặp); None ⇒ G4 giữ khuôn của mã chuỗi."""
    v = tra(meta).get("sap_g4")
    return _theo_ghep(meta, v.get(khoa)) if isinstance(v, dict) else None


def de_cuong_nop(meta: Optional[Mapping[str, Any]], khoa: str) -> Optional[str]:
    """Câu đề cương nộp của biến thể theo khoá («phan_bo» — TREND 8, «do_luong» — STROBE 8; 05/12/2026 — trước–sau);
    None ⇒ bộ sinh đề cương giữ khuôn của mã chuỗi."""
    v = tra(meta).get("de_cuong")
    v = _theo_ghep(meta, v.get(khoa)) if isinstance(v, dict) else None
    return str(v) if v else None


def chuan_bao_cao(meta: Optional[Mapping[str, Any]]) -> List[str]:
    """Tên chuẩn báo cáo riêng của biến thể (rỗng khi không khai hoặc biến thể dùng chuẩn của mã chuỗi)."""
    return [c[0] for c in tra(meta).get("chuan_bao_cao", ())]


def pmid_nguon(meta: Optional[Mapping[str, Any]]) -> List[str]:
    """Mọi PMID nguồn của biến thể (chuẩn báo cáo, phương pháp, cỡ mẫu) — để A12 kiểm rút bài khi bản thảo dẫn."""
    bt = tra(meta)
    ds: List[str] = []
    for nhom in ("chuan_bao_cao", "nguon_phuong_phap", "nguon_co_mau"):
        for c in bt.get(nhom, ()):
            if c[2] not in ds:
                ds.append(c[2])
    return ds


def _dan(c: Tuple[str, str, str]) -> str:
    return f"{c[0]} — {c[1]}, PMID {c[2]}"


def muc_sap(meta: Optional[Mapping[str, Any]]) -> List[str]:
    """SAP §18 YẾU TỐ RIÊNG CỦA BIẾN THỂ THIẾT KẾ — [] khi không khai. Ô vắng ⇒ «[CẦN BÁC SĨ — …]» (G4-AUTO-16
    chặn ký)."""
    k, bt = khoi(meta), tra(meta)
    if not k:
        return []
    if not bt:
        return ["", f"### {SO_MUC_SAP} YẾU TỐ RIÊNG CỦA BIẾN THỂ THIẾT KẾ", "",
                f"- **Biến thể:** [CẦN BÁC SĨ — mã «{k.get('ma')}» không thuộc sổ; chọn một khoá của "
                "tools/bien_the_thiet_ke.py BIEN_THE]  ", ""]

    def _o(khoa: str, nhan: str) -> str:
        v = k.get(khoa)
        return str(v).strip() if _co(v) else f"[CẦN BÁC SĨ — {nhan}; khai ở gate_params.G1.{KHOA_G1}.{khoa}]"

    chuan = "; ".join(_dan(c) for c in bt["chuan_bao_cao"]) or bt.get("ghi_chu_chuan", "")
    dong = ["", f"### {SO_MUC_SAP} YẾU TỐ RIÊNG CỦA BIẾN THỂ THIẾT KẾ — {bt['ten'].upper()}", "",
            f"- **Biến thể:** {bt['ten']} — chạy trên mã chuỗi «{_ma_chuoi_de_tai(meta)}»  ",
            f"- **{_LY_DO[1]}:** {_o(*_LY_DO)}  "]
    dong += [f"- **{nhan}:** {_o(khoa, nhan)}  " for khoa, nhan in bt["muc"]]
    if bt.get("so_diem"):
        for khoa, nhan in (("so_diem_truoc", "Số điểm dữ liệu trước can thiệp"),
                           ("so_diem_sau", "Số điểm dữ liệu sau can thiệp")):
            v = k.get(khoa)
            dong.append(f"- **{nhan}:** " + (str(v) if isinstance(v, int) and not isinstance(v, bool) else
                                               f"[CẦN BÁC SĨ — {nhan.lower()}; khai ở gate_params.G1.{KHOA_G1}."
                                               f"{khoa}]") + "  ")
    if bt["co_mau"] == "rieng":
        cm = k.get("co_mau") if isinstance(k.get("co_mau"), dict) else {}

        def _c(khoa: str, nhan: str) -> str:
            v = cm.get(khoa)
            return str(v).strip() if _co(v) else f"[CẦN THỐNG KÊ VIÊN — {nhan}; khai ở gate_params.G1.{KHOA_G1}." \
                                                 f"co_mau.{khoa}]"
        goi_y = "; ".join(_dan(c) for c in bt["nguon_co_mau"])
        dong.append(f"- **Cỡ mẫu theo thiết kế biến thể:** {_c('phuong_phap', 'phương pháp')}; "
                    f"{_c('ket_qua', 'kết quả')} (nguồn: {_c('nguon', 'nguồn')})"
                    + (f" — phương pháp tham chiếu: {goi_y}" if goi_y else "") + "  ")
        bo_tinh = mo_ta_bo_tinh(meta)
        if bo_tinh:
            dong.append(f"- **Bộ tính của hệ tính lại (tools/co_mau_bien_the.py):** {bo_tinh}  ")
    elif bt["co_mau"] == "khong_ap_dung":
        dong.append("- **Cỡ mẫu:** không áp dụng — số nguồn đưa vào do chiến lược tìm kiếm và tiêu chí chọn quyết "
                    "định  ")
    else:
        dong.append("- **Cỡ mẫu:** theo công thức của mã chuỗi ở G3 (§12)  ")
    dong.append(f"- **Chuẩn báo cáo của biến thể:** {chuan}  ")
    if bt.get("nguon_phuong_phap"):
        dong.append("- **Nguồn phương pháp:** " + "; ".join(_dan(c) for c in bt["nguon_phuong_phap"]) + "  ")
    dong.append("- **Đánh giá nguy cơ sai lệch:** " + "; ".join(danh_gia_sai_lech(meta)) + "  ")
    dong.append("")
    return dong


def than_muc_sap(sap_text: str) -> Optional[str]:
    """Thân SAP §18 (kể dòng tiêu đề) — None khi vắng. Ranh giới: tiêu đề §-kế-tiếp hoặc «## PHẦN»."""
    dong = (sap_text or "").splitlines()
    bat_dau = next((i for i, d in enumerate(dong) if re.match(rf"^#{{2,3}}\s+{re.escape(SO_MUC_SAP)}\b", d)), None)
    if bat_dau is None:
        return None
    ket = len(dong)
    for j in range(bat_dau + 1, len(dong)):
        if re.match(r"^#{2,3}\s+§\d", dong[j]) or re.match(r"^##\s+PHẦN", dong[j]):
            ket = j
            break
    return "\n".join(dong[bat_dau:ket])


def _dang_nhan_sap(nhan: str) -> Tuple[str, ...]:
    """Dạng dòng nhãn có thể gặp trong SAP: nguyên văn sổ VÀ sau chuẩn hoá văn phong run_g4_auto áp khi ghi SAP.

    04/12/2026 (kịch bản trọn vòng ITS): run_g4_auto cho SAP qua `vn_prose_style.clean_generated_prose` — dấu «—» ngắt
    câu thành «,» — nên nhãn có «—» («… Satterthwaite — Turner 2021 …») không bao giờ khớp nguyên văn ⇒ G4-AUTO-16
    REVIEW vĩnh viễn cho ITS, MR và scoping review. Giữ dạng nguyên văn cho SAP biên tập tay/sinh trước chuẩn hoá."""
    import vn_prose_style as _VPS  # noqa: PLC0415

    goc = f"**{nhan}:**"
    return tuple(dict.fromkeys((goc, _VPS.clean_generated_prose(goc, keep_box=True))))


def kiem_sap(meta: Optional[Mapping[str, Any]], sap_text: str) -> List[str]:
    """Lỗi của SAP §18 so với khối biến thể (rỗng = đạt; đề tài không khai ⇒ rỗng)."""
    k, bt = khoi(meta), tra(meta)
    if not k:
        return []
    than = than_muc_sap(sap_text)
    if than is None:
        return [f"SAP không có {SO_MUC_SAP} cho biến thể «{k.get('ma')}» — sinh lại SAP bằng run_g4_auto.py"]
    if not bt:
        return [f"mã biến thể «{k.get('ma')}» không thuộc sổ"]
    loi = [f"{SO_MUC_SAP} thiếu dòng «{nhan}»" for _, nhan in (_LY_DO,) + tuple(bt["muc"])
           if not any(d in than for d in _dang_nhan_sap(nhan))]
    if bt["co_mau"] == "rieng" and "**Cỡ mẫu theo thiết kế biến thể:**" not in than:
        loi.append(f"{SO_MUC_SAP} thiếu dòng cỡ mẫu theo thiết kế biến thể")
    if _KHUON_O_TRONG.search(than):
        loi.append(f"{SO_MUC_SAP} còn ô trống «[CẦN …]»")
    return loi


def main(argv: Optional[List[str]] = None) -> int:
    from co_mau_bien_the import BIEN_THE_CO_BO_TINH as _CO_BO_TINH  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="Sổ và kiểm khối biến thể thiết kế ngoài 8 mã chuỗi.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--study")
    g.add_argument("--danh-sach", action="store_true")
    a = ap.parse_args(argv)
    if a.danh_sach:
        for ma, bt in BIEN_THE.items():
            chuan = ", ".join(c[0] for c in bt["chuan_bao_cao"]) or bt.get("ghi_chu_chuan", "")
            co_mau = {"rieng": "⚪ chưa có bộ tính riêng — khai co_mau", "chuoi": "theo mã chuỗi",
                      "khong_ap_dung": "không áp dụng"}[bt["co_mau"]]
            if ma in _CO_BO_TINH:
                co_mau = "bộ tính của hệ (tools/co_mau_bien_the.py) — khai co_mau + tham_so"
            print(f"{ma:<26} → {'/'.join(bt['ma_chuoi']):<34} {bt['ten']}\n{'':29}chuẩn: {chuan}\n{'':29}cỡ mẫu: "
                  f"{co_mau}")
        return 0
    try:
        meta = json.loads((BASE / "exports" / a.study / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print("Không đọc được study_meta.json")
        return 2
    if not khoi(meta):
        print(f"Đề tài không khai biến thể thiết kế (gate_params.G1.{KHOA_G1}).")
        return 2
    loi = kiem(meta)
    for x in loi:
        print(f"  ✗ {x}")
    print(f"✓ Khối biến thể «{khoi(meta).get('ma')}» đủ mục" if not loi else f"{len(loi)} mục cần bổ sung")
    if not loi and tra(meta).get("co_mau") == "rieng":
        bo_tinh = mo_ta_bo_tinh(meta)
        print(f"  Bộ tính của hệ: {bo_tinh}" if bo_tinh else
              "  ⚪ chưa có bộ tính riêng cho biến thể này — cỡ mẫu ở co_mau do thống kê viên tính, khai nguồn")
    return 0 if not loi else 1


if __name__ == "__main__":
    raise SystemExit(main())
