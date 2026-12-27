#!/usr/bin/env python3
"""CỬA VÀO DUY NHẤT cho biểu đồ kết quả nghiên cứu — danh mục hình theo thiết kế + kiểm thư mục hình của đề tài
(chặng 6 chương trình biểu đồ, bác sĩ 21/11/2026: «tất cả vấn đề trong hệ thống nghiên cứu y khoa phải đạt sự toàn
diện, tự động tốt nhất»).

Bảy họ công cụ (mỗi lệnh ghi PNG 300 dpi + PDF vector + JSON số liệu; `--kiem-cheo-r` đối chiếu R khi có):
  bieu_do_gop.py        forest · pheu · bo-tung-nc · dta-forest · sroc · deeks
  bieu_do_chan_doan.py  roc · pr · hieu-chuan · dca · fagan · phan-bo
  bieu_do_song_con.py   km · loglog · cif
  bieu_do_mo_ta.py      cot-ktc · likert · phan-bo · qq · tuong-quan · thieu · theo-thoi-gian
  bieu_do_hoi_quy.py    forest-uoc-luong · nhom-nho · spline · xac-suat-thu-tu · chan-doan-lm
  bieu_do_do_luong.py   scree · he-so-tai · so-do-cfa · bland-altman
  bieu_do_bao_cao.py    so-do-luong · rob · ce-plane · ceac · tornado
  (khung hình RỖNG cho chương «Dự kiến kết quả» của đề cương vẫn do khung_bieu_bang.py dựng.)

Lệnh:
  python3 tools/ve_bieu_do.py danh-muc [--thiet-ke rct] [--json]
      bảng hình BẮT BUỘC / KHUYẾN NGHỊ / KHI PHÙ HỢP cho thiết kế, chuẩn báo cáo và lệnh chạy đúng.
  python3 tools/ve_bieu_do.py mau-so-do-luong --thiet-ke <tk> --ra exports/<mã>/SO_DO_LUONG_<mã>.csv [--hoi-cuu]
                              [--hai-mau]
      mẫu sơ đồ luồng (cột n trống); --hoi-cuu: hồ sơ có sẵn, không có bước mời/từ chối (G6 tự chọn theo study_meta);
      --hai-mau: trước–sau hai mẫu độc lập, mỗi thời kỳ một nhánh (G6 tự chọn theo co_mau.tham_so.ghep_cap).
  python3 tools/ve_bieu_do.py kiem --thu-muc exports/<mã>/bieu-bang --thiet-ke cross_sectional [--json]
      đọc JSON số liệu cạnh từng hình: hình bắt buộc nào còn thiếu, PNG có đủ 300 dpi, có PDF vector, có đúng
      ngôn ngữ tài liệu. Mã 0 = đủ hình bắt buộc và đạt chuẩn tệp · 1 = thiếu/không đạt · 3 = tham số sai.

Danh mục là quy ước TRÌNH BÀY dựa trên chuẩn báo cáo; chọn hình cuối cùng là việc của nhóm nghiên cứu. Cần bác sĩ kiểm
chứng.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# (loại trong JSON, công cụ, lệnh con, mô tả ngắn)
HINH: Dict[str, tuple] = {
    "so_do_luong": ("bieu_do_bao_cao.py", "so-do-luong", "sơ đồ chọn đối tượng có số (tự kiểm số học)"),
    "so_do_thiet_ke": ("bieu_do_bao_cao.py", "so-do-thiet-ke", "sơ đồ thiết kế theo trục thời gian (RECORD-PE 4.b)"),
    "forest": ("bieu_do_gop.py", "forest", "forest plot gộp (khoảng dự báo, I²)"),
    "pheu": ("bieu_do_gop.py", "pheu", "funnel + Egger + trim-and-fill"),
    "bo_tung_nc": ("bieu_do_gop.py", "bo-tung-nc", "phân tích bỏ từng nghiên cứu"),
    "dta_forest": ("bieu_do_gop.py", "dta-forest", "forest cặp độ nhạy/độ đặc hiệu"),
    "sroc": ("bieu_do_gop.py", "sroc", "SROC mô hình hai biến"),
    "deeks": ("bieu_do_gop.py", "deeks", "funnel Deeks (sai lệch công bố DTA)"),
    "rob": ("bieu_do_bao_cao.py", "rob", "nguy cơ sai lệch đèn giao thông + tóm tắt"),
    "roc": ("bieu_do_chan_doan.py", "roc", "ROC + AUC (DeLong) + Youden"),
    "pr": ("bieu_do_chan_doan.py", "pr", "precision–recall"),
    "hieu_chuan": ("bieu_do_chan_doan.py", "hieu-chuan", "đường hiệu chuẩn + C, Brier, CITL, độ dốc"),
    "dca": ("bieu_do_chan_doan.py", "dca", "phân tích đường cong quyết định"),
    "fagan": ("bieu_do_chan_doan.py", "fagan", "toán đồ Fagan"),
    "phan_bo": ("bieu_do_mo_ta.py", "phan-bo", "phân bố (histogram/hộp/violin) — hoặc theo tình trạng bệnh"),
    "km": ("bieu_do_song_con.py", "km", "Kaplan–Meier + bảng số nguy cơ + log-rank + HR"),
    "loglog": ("bieu_do_song_con.py", "loglog", "log(−log S) kiểm nguy cơ tỷ lệ"),
    "cif": ("bieu_do_song_con.py", "cif", "tần suất tích luỹ có biến cố cạnh tranh"),
    "cot_ktc": ("bieu_do_mo_ta.py", "cot-ktc", "cột tỷ lệ/trung bình + KTC 95%"),
    "likert": ("bieu_do_mo_ta.py", "likert", "Likert phân kỳ"),
    "qq": ("bieu_do_mo_ta.py", "qq", "Q-Q chuẩn"),
    "tuong_quan": ("bieu_do_mo_ta.py", "tuong-quan", "ma trận tương quan"),
    "thieu": ("bieu_do_mo_ta.py", "thieu", "kiểu dữ liệu thiếu"),
    "theo_thoi_gian": ("bieu_do_mo_ta.py", "theo-thoi-gian", "trung bình theo thời điểm"),
    "forest_uoc_luong": ("bieu_do_hoi_quy.py", "forest-uoc-luong", "forest ước lượng thô/hiệu chỉnh"),
    "nhom_nho": ("bieu_do_hoi_quy.py", "nhom-nho", "forest phân nhóm + p tương tác"),
    "can_bang": ("bieu_do_hoi_quy.py", "can-bang", "cân bằng hiệp biến |SMD| trước/sau trọng số (love plot)"),
    "spline": ("bieu_do_hoi_quy.py", "spline", "đáp ứng liều spline bậc ba giới hạn"),
    "xac_suat_thu_tu": ("bieu_do_hoi_quy.py", "xac-suat-thu-tu", "xác suất dự báo logistic thứ tự"),
    "chan_doan_lm": ("bieu_do_hoi_quy.py", "chan-doan-lm", "chẩn đoán hồi quy tuyến tính"),
    "scree": ("bieu_do_do_luong.py", "scree", "scree + phân tích song song"),
    "he_so_tai": ("bieu_do_do_luong.py", "he-so-tai", "bản đồ hệ số tải"),
    "so_do_cfa": ("bieu_do_do_luong.py", "so-do-cfa", "sơ đồ đường dẫn CFA"),
    "bland_altman": ("bieu_do_do_luong.py", "bland-altman", "Bland–Altman"),
    "ce_plane": ("bieu_do_bao_cao.py", "ce-plane", "mặt phẳng chi phí – hiệu quả"),
    "ceac": ("bieu_do_bao_cao.py", "ceac", "đường cong chấp nhận hiệu quả chi phí"),
    "tornado": ("bieu_do_bao_cao.py", "tornado", "lốc xoáy phân tích độ nhạy một chiều"),
    "chu_de": ("bieu_do_bao_cao.py", "chu-de", "số bản gỡ băng mang từng chủ đề (mô tả, định tính)"),
    # 05/12/2026: hình G6 của chuỗi thời gian ngắt quãng (hinh_g6 đã vẽ từ 04/12 nhưng danh mục không biết loại này ⇒
    # kiem_thu_muc bỏ qua nó)
    "chuoi_thoi_gian": ("bieu_do_bao_cao.py", "chuoi-thoi-gian", "chuỗi thời gian ngắt quãng: quan sát + hồi quy phân "
                        "đoạn + đường phản thực"),
    # 10/12/2026 (YC-06 — ngẫu nhiên Mendel hai mẫu): bộ hình mặc định của MR-Base (Hemani 2018, PMID 29846171)
    "mr_phan_tan": ("bieu_do_mr.py", "mr-phan-tan", "MR: β SNP–kết cục theo β SNP–phơi nhiễm + đường IVW/MR-Egger/"
                    "trung vị có trọng số"),
    "mr_forest": ("bieu_do_mr.py", "mr-forest", "MR: tỷ số Wald từng SNP + ba ước lượng gộp"),
    "mr_pheu": ("bieu_do_mr.py", "mr-pheu", "MR: phễu tỷ số Wald theo độ chính xác"),
    "mr_bo_tung": ("bieu_do_mr.py", "mr-bo-tung", "MR: IVW bỏ từng SNP"),
    # 11/12/2026 (YC-06 — tổng quan phạm vi): bản đồ chứng cứ mô tả (PRISMA-ScR mục 21; JBI 2020)
    "ban_do_nhom": ("bieu_do_ban_do.py", "ban-do-nhom", "bản đồ chứng cứ: tỷ lệ nguồn theo nhóm + KTC 95% Wilson"),
    "ban_do_cheo": ("bieu_do_ban_do.py", "ban-do-cheo", "bản đồ chứng cứ: bảng chéo hai chiều, ô trống = khoảng trống"),
    # 11/12/2026 (YC-06 — loạt N-of-1): kết quả TỪNG người + gộp (CENT 2015 mục 17a; Vohra 2015, PMID 25976398)
    "n_cua_1_forest": ("bieu_do_n_cua_1.py", "n-cua-1-forest", "loạt N-of-1: hiệu B − A từng người + gộp (KTC 95%)"),
    # 16/12/2026 (báo cáo ca): dòng thời gian của chỉ số lâm sàng (CARE 2013 mục 7, 10a; Gagnier 2013, PMID 24228906)
    "dong_thoi_gian_ca": ("bieu_do_mo_ta_ca.py", "dong-thoi-gian-ca", "báo cáo ca: diễn tiến chỉ số lâm sàng theo các "
                          "mốc của dòng thời gian (mô tả, không KTC)"),
    # 16/12/2026 (đồng thuận Delphi): % chấm 7–9 từng mục qua các vòng + ngưỡng (ACCORD 2024 mục R4; Gattrell 2024,
    # PMID 38261576)
    "delphi_phan_tram": ("bieu_do_delphi.py", "delphi-phan-tram", "đồng thuận Delphi: phần trăm chấm 7–9 từng mục qua "
                         "các vòng, đường ngưỡng đồng thuận (mô tả, không KTC)"),
    # 11/12/2026 (YC-06 — gộp mạng lưới): hình học mạng lưới (PRISMA-NMA S3) + so với tham chiếu (PRISMA-NMA mục 21)
    "nma_mang_luoi": ("bieu_do_gop_mang_luoi.py", "nma-mang-luoi", "gộp mạng lưới: nút = can thiệp, cạnh = so sánh "
                      "trực tiếp (độ dày theo số nghiên cứu)"),
    "nma_forest": ("bieu_do_gop_mang_luoi.py", "nma-forest", "gộp mạng lưới: hiệu ứng ngẫu nhiên so với tham chiếu "
                   "(KTC 95%), sắp theo P-score"),
}

# 22/11/2026 (kiểm toàn hệ 11 khâu): nhãn RCT trước ghi «CONSORT 2010 (mục 13)» — chuẩn hiện hành là CONSORT 2025
# (danh mục đã đối chiếu ở run_g7_auto.CHECKLIST_ITEMS: mục 22a–b). STROBE chỉ «cân nhắc» sơ đồ (13c) nhưng BẮT BUỘC số
# người từng giai đoạn và lý do loại (13a–b) — chính là số của sơ đồ; hệ đặt sơ đồ bắt buộc và ghi rõ điều đó.
_STROBE_LUONG = ("STROBE (mục 13a–b bắt buộc số người từng giai đoạn và lý do loại; 13c chỉ «cân nhắc» sơ đồ — hệ đặt "
                 "sơ đồ bắt buộc vì nó trình bày đúng số của 13a–b)")
# thiết kế → (chuẩn báo cáo, bắt buộc, khuyến nghị, khi phù hợp)
DANH_MUC: Dict[str, Dict[str, Any]] = {
    "rct": {"chuan": "CONSORT 2025 (mục 22a–b: số người qua từng giai đoạn theo nhóm, trình bày bằng sơ đồ luồng "
                    "CONSORT)",
            "bat_buoc": ["so_do_luong"], "khuyen_nghi": ["cot_ktc", "nhom_nho", "forest_uoc_luong"],
            "khi_phu_hop": {"km": "kết cục thời gian đến biến cố", "cif": "có biến cố cạnh tranh",
                            "theo_thoi_gian": "đo lặp nhiều thời điểm", "loglog": "dùng mô hình Cox"}},
    "cohort": {"chuan": _STROBE_LUONG,
               "bat_buoc": ["so_do_luong", "forest_uoc_luong"], "khuyen_nghi": ["thieu", "phan_bo"],
               "khi_phu_hop": {"km": "kết cục thời gian đến biến cố", "loglog": "dùng mô hình Cox",
                               "cif": "có biến cố cạnh tranh", "spline": "phơi nhiễm liên tục",
                               "nhom_nho": "có phân tích nhóm nhỏ định trước"}},
    "case_control": {"chuan": _STROBE_LUONG,
                     "bat_buoc": ["so_do_luong", "forest_uoc_luong"], "khuyen_nghi": ["thieu", "phan_bo"],
                     "khi_phu_hop": {"spline": "phơi nhiễm liên tục", "nhom_nho": "có phân tích nhóm nhỏ định trước"}},
    "cross_sectional": {"chuan": _STROBE_LUONG,
                        "bat_buoc": ["so_do_luong", "cot_ktc"], "khuyen_nghi": ["thieu", "phan_bo"],
                        "khi_phu_hop": {"forest_uoc_luong": "có phân tích liên quan/hồi quy (không cần cho đề tài chỉ "
                                                            "mô tả tỷ lệ)",
                                        "likert": "bảng hỏi thang Likert (khảo sát hài lòng, chất lượng sống)",
                                        "xac_suat_thu_tu": "kết cục thứ tự (logistic tỷ lệ chênh)",
                                        "spline": "phơi nhiễm liên tục (vd thời gian chờ)",
                                        "chan_doan_lm": "kết cục liên tục, hồi quy tuyến tính"}},
    "diagnostic": {"chuan": "STARD 2015 (mục 19: sơ đồ luồng)",
                   "bat_buoc": ["so_do_luong", "roc"], "khuyen_nghi": ["phan_bo", "fagan"],
                   "khi_phu_hop": {"pr": "tỷ lệ hiện mắc thấp", "dca": "đánh giá lợi ích lâm sàng của xét nghiệm"}},
    "prediction": {"chuan": "TRIPOD+AI (hiệu chuẩn và phân biệt phải báo cáo)",
                   "bat_buoc": ["so_do_luong", "hieu_chuan", "roc"], "khuyen_nghi": ["dca"],
                   "khi_phu_hop": {"spline": "biến dự báo liên tục có quan hệ phi tuyến", "thieu": "có dữ liệu thiếu"}},
    "sr_ma": {"chuan": "PRISMA 2020 (mục 16a: sơ đồ luồng)",
              "bat_buoc": ["so_do_luong", "forest", "rob"], "khuyen_nghi": ["bo_tung_nc"],
              "khi_phu_hop": {"pheu": "≥ 10 nghiên cứu (kiểm sai lệch công bố)"}},
    "dta_ma": {"chuan": "PRISMA-DTA + Cochrane DTA Handbook",
               "bat_buoc": ["so_do_luong", "dta_forest", "sroc", "rob"], "khuyen_nghi": [],
               "khi_phu_hop": {"deeks": "≥ 10 nghiên cứu (sai lệch công bố)"}},
    "survival": {"chuan": "STROBE/CONSORT với kết cục thời gian đến biến cố",
                 "bat_buoc": ["so_do_luong", "km"], "khuyen_nghi": ["loglog"],
                 "khi_phu_hop": {"cif": "có biến cố cạnh tranh", "forest_uoc_luong": "mô hình Cox đa biến"}},
    # 11/12/2026 (YC-06): tổng quan phạm vi không gộp hiệu ứng, không bắt buộc đánh giá phê bình ⇒ không đòi forest/rob
    # của mã chuỗi sr_ma; hình chính là bản đồ chứng cứ (tỷ lệ nguồn theo nhóm + KTC Wilson; bảng chéo khi có chiều 2)
    "ban_do": {"chuan": "PRISMA-ScR 2018 (mục 17: sơ đồ luồng; Tricco 2018, PMID 30178033) · JBI 2020 (bản đồ chứng cứ "
                        "— Peters 2020, PMID 33038124)",
               "bat_buoc": ["so_do_luong", "ban_do_nhom"], "khuyen_nghi": [],
               "khi_phu_hop": {"ban_do_cheo": "có chiều lập bản đồ thứ hai (bảng chéo, ô trống là khoảng trống)"}},
    # 05/12/2026 (lượt trọn vòng ITS 4): biến thể chuỗi thời gian ngắt quãng (`bien_the_thiet_ke.thiet_ke_hinh`) —
    # không có ước lượng thô/hiệu chỉnh nên không đòi forest_uoc_luong của thuần tập; hình chính là chuỗi thời gian.
    "its": {"chuan": "STROBE/RECORD (13a–b: luồng hồ sơ) · Bernal 2017, PMID 27283160 (luôn vẽ chuỗi quan sát, đường "
                     "hồi quy phân đoạn và phản thực)",
            "bat_buoc": ["so_do_luong", "chuoi_thoi_gian"], "khuyen_nghi": ["thieu"], "khi_phu_hop": {}},
    # 05/12/2026 (M7 bước 3, lượt trọn vòng ts2): biến thể trước–sau không nhóm chứng — không có ước lượng thô/hiệu
    # chỉnh nên không đòi forest_uoc_luong; hình chính là kết cục ở hai lần đo kèm KTC 95% của TỪNG lần đo (hiệu ghép
    # cặp và KTC của nó ở bảng — KTC từng lần đo không cho biết độ chính xác của hiệu trong người).
    "truoc_sau": {"chuan": "TREND 2004 (mục 13: luồng người tham gia; mục 17: kết quả từng lần đo kèm độ chính xác)",
                  "bat_buoc": ["so_do_luong", "cot_ktc"], "khuyen_nghi": ["thieu"], "khi_phu_hop": {}},
    # 06/12/2026 (G6 phương án b — M1 đo lặp, biến thể repeated_measures của `bien_the_thiet_ke`): hình chính là trung
    # bình kết cục theo TỪNG thời điểm đo ở mỗi nhóm kèm KTC 95% (mô tả quỹ đạo — `bieu_do_mo_ta.ve_theo_thoi_gian`);
    # hiệu độ dốc nhóm × thời gian và KTC của nó ở bảng G6 (mô hình hỗn hợp), không đọc từ các thanh. Mã chuỗi RCT ⇒
    # luồng CONSORT theo nhóm; mã chuỗi thuần tập ⇒ luồng STROBE. Không đòi forest_uoc_luong: ước lượng chính là MỘT hệ
    # số tương tác, không có cặp thô/hiệu chỉnh.
    "do_lap": {"chuan": "CONSORT 2025 (mục 22a–b: luồng theo nhóm) · kết cục đo lặp: trung bình từng thời điểm theo "
                        "nhóm kèm KTC 95%",
               "bat_buoc": ["so_do_luong", "theo_thoi_gian"], "khuyen_nghi": ["thieu"], "khi_phu_hop": {}},
    "do_lap_thuan_tap": {"chuan": _STROBE_LUONG + " · kết cục đo lặp: trung bình từng thời điểm theo nhóm kèm KTC 95%",
                         "bat_buoc": ["so_do_luong", "theo_thoi_gian"], "khuyen_nghi": ["thieu"], "khi_phu_hop": {}},
    # 06/12/2026 (G6 phương án b — M2 nguy cơ cạnh tranh, biến thể competing_risks của `bien_the_thiet_ke`): hình chính
    # là đường tỷ lệ mắc tích luỹ Aalen–Johansen theo nhóm (1 − Kaplan–Meier ước lượng QUÁ khi có biến cố cạnh tranh —
    # Austin 2016, PMID 26858290) thay Kaplan–Meier; mã chuỗi thuần tập vẫn đòi forest SHR thô/hiệu chỉnh (STROBE 16a),
    # mã chuỗi RCT chỉ khuyến nghị (ngẫu nhiên hoá — không hiệu chỉnh nhiễu).
    "canh_tranh_thuan_tap": {"chuan": _STROBE_LUONG + " · nguy cơ cạnh tranh: tỷ lệ mắc tích luỹ Aalen–Johansen theo "
                                                     "nhóm (Austin 2016, PMID 26858290)",
                             "bat_buoc": ["so_do_luong", "cif", "forest_uoc_luong"], "khuyen_nghi": ["thieu"],
                             "khi_phu_hop": {"nhom_nho": "có phân tích nhóm nhỏ định trước"}},
    "canh_tranh": {"chuan": "CONSORT 2025 (mục 22a–b: luồng theo nhóm) · nguy cơ cạnh tranh: tỷ lệ mắc tích luỹ "
                            "Aalen–Johansen theo nhóm (Austin 2016, PMID 26858290)",
                   "bat_buoc": ["so_do_luong", "cif"], "khuyen_nghi": ["thieu", "forest_uoc_luong"],
                   "khi_phu_hop": {"nhom_nho": "có phân tích nhóm nhỏ định trước"}},
    # 17/12/2026 (loại 8/23 — ca–thuần tập, biến thể case_cohort của `bien_the_thiet_ke`): STROBE 13a + Sharp 2014
    # (PMID 24972092, Bảng 3) đòi số người của thuần tập nguồn, tiểu thuần tập, ca trong và ngoài tiểu thuần tập ⇒ sơ đồ
    # luồng hai phần mẫu; ước lượng HR từ Cox có trọng số (Prentice chính, Barlow độ nhạy; thô và hiệu chỉnh) là forest
    # bắt buộc của thuần tập (STROBE 16a). Không đòi Kaplan–Meier: KM thường trên mẫu ca–thuần tập lệch vì ca bị chọn
    # thừa (Sharp 2014: KM phải tính tới việc chọn thừa ca — bộ máy chưa có).
    # 17/12/2026 (loại 10/23 — chuỗi ca tự đối chứng, biến thể self_controlled_case_series của `bien_the_thiet_ke`):
    # STROBE 13a + Petersen 2016 (PMID 27618829) đòi số ca xác định, số ca có phơi nhiễm trong giai đoạn quan sát (mẫu)
    # và số ca phân tích ⇒ sơ đồ luồng một trục; IRR cửa sổ nguy cơ (chính · nhóm nhỏ · độ nhạy) là forest bắt buộc
    # (STROBE 16a); phân bố ngày biến cố quanh ngày phơi nhiễm là hình kiểm cửa sổ và phơi nhiễm phụ thuộc biến cố.
    # 17/12/2026 (loại 11/23 — nghiên cứu sinh thái, biến thể ecological của `bien_the_thiet_ke`): STROBE 13a ở mức
    # KHU VỰC — số khu vực của khung mẫu, số bị loại (thiếu số ca kỳ vọng/phơi nhiễm) và số phân tích ⇒ sơ đồ luồng một
    # trục; tỷ số tỷ suất mỗi Δ đơn vị phơi nhiễm (nhị thức âm chính · quasi-Poisson) là forest bắt buộc (STROBE 16a);
    # phân bố SMR khu vực cho thấy biến thiên giữa khu vực mà mô hình phải giải thích (Morgenstern 1995, PMID 7639884).
    "sinh_thai": {"chuan": _STROBE_LUONG + " · nghiên cứu sinh thái: số khu vực của khung mẫu, số khu vực bị loại và "
                                           "số khu vực phân tích (đơn vị là khu vực — Morgenstern 1995, PMID 7639884)",
                  "bat_buoc": ["so_do_luong", "forest_uoc_luong"], "khuyen_nghi": ["thieu", "phan_bo"],
                  "khi_phu_hop": {}},
    # 17/12/2026 (loại 12/23 — liên quan di truyền, biến thể genetic_association): STROBE 13a + STREGA 2009
    # mục 13a đòi thêm số người ĐỊNH KIỂU GEN ĐƯỢC ở từng nhóm ⇒ sơ đồ luồng hai trục có bước định kiểu gen;
    # tỷ số chênh mỗi bản sao alen thứ yếu (cộng tính chính · trội · lặn) là forest bắt buộc (STROBE 16a);
    # phân bố kiểu gen theo nhóm cho thấy bảng tần số mà STREGA đòi.
    "di_truyen": {"chuan": _STROBE_LUONG + " · liên quan di truyền: thêm số người định kiểu gen được và số "
                                           "người không có kết quả kiểu gen ở từng nhóm (STREGA 2009, PMID "
                                           "19189221)",
                  "bat_buoc": ["so_do_luong", "forest_uoc_luong"], "khuyen_nghi": ["thieu", "phan_bo"],
                  "khi_phu_hop": {}},
    # 17/12/2026 (loại 13/23 — thử nghiệm ngẫu nhiên giai thừa, biến thể factorial_rct): CONSORT giai thừa 2023 mục
    # 13a đòi số người theo TỪNG so sánh chính và mục mới 18b theo TỪNG NHÓM ĐIỀU TRỊ ⇒ sơ đồ luồng bốn nhánh (chứng
    # kép · chỉ A · chỉ B · A + B); hiệu số trung bình của hai yếu tố, tương tác và từng nhóm so với chứng kép là forest
    # bắt buộc (mục 17a); phân bố kết cục theo nhóm điều trị khuyến nghị.
    "giai_thua": {"chuan": "CONSORT giai thừa 2023 (Kahan 2023, PMID 38051324): luồng người tham gia theo từng nhóm "
                           "điều trị — số được phân bổ, nhận can thiệp dự định, mất theo dõi và được phân tích (mục "
                           "13a, 18b)",
                  "bat_buoc": ["so_do_luong", "forest_uoc_luong"], "khuyen_nghi": ["thieu", "phan_bo"],
                  "khi_phu_hop": {}},
    "sccs": {"chuan": _STROBE_LUONG + " · chuỗi ca tự đối chứng: số ca xác định, số ca có phơi nhiễm trong giai đoạn "
                                      "quan sát và số ca phân tích (Petersen 2016, PMID 27618829)",
             "bat_buoc": ["so_do_luong", "forest_uoc_luong"], "khuyen_nghi": ["thieu"],
             "khi_phu_hop": {"nhom_nho": "có phân tích nhóm nhỏ định trước"}},
    "ca_thuan_tap": {"chuan": _STROBE_LUONG + " · ca–thuần tập: số người thuần tập nguồn, tiểu thuần tập, ca trong và "
                                             "ngoài tiểu thuần tập (Sharp 2014, PMID 24972092)",
                     "bat_buoc": ["so_do_luong", "forest_uoc_luong"], "khuyen_nghi": ["thieu"],
                     "khi_phu_hop": {"nhom_nho": "có phân tích nhóm nhỏ định trước"}},
    # 06/12/2026 (G6 phương án b — M3 điểm xu hướng, biến thể propensity_weighting của `bien_the_thiet_ke`): phân tích
    # IPTW phải trình bày chẩn đoán trọng số — cân bằng hiệp biến trước/sau trọng số so ngưỡng định trước (love plot) và
    # phân bố điểm xu hướng theo nhóm (chồng lấn/tính dương) — Austin & Stuart 2015, PMID 26238958; hiệu ứng có trọng
    # số (RD/RR hoặc MD) của các lượt SAP vẫn là forest bắt buộc của thuần tập (STROBE 16a).
    "diem_xu_huong": {"chuan": _STROBE_LUONG + " · IPTW: cân bằng hiệp biến trước/sau trọng số và phân bố điểm xu "
                                              "hướng theo nhóm (Austin & Stuart 2015, PMID 26238958)",
                      "bat_buoc": ["so_do_luong", "can_bang", "forest_uoc_luong"], "khuyen_nghi": ["phan_bo", "thieu"],
                      "khi_phu_hop": {"nhom_nho": "có phân tích nhóm nhỏ định trước",
                                      "so_do_thiet_ke": "dược dịch tễ học trên dữ liệu thường quy (RECORD-PE 4.b)"}},
    # 06/12/2026 (G6 phương án b — M4 nhị thức âm, biến thể count_outcome của `bien_the_thiet_ke`): kết cục đếm phải
    # cho thấy PHÂN BỐ số biến cố mỗi người theo nhóm — số người không có biến cố và đuôi phải quá phân tán là căn cứ
    # chọn nhị thức âm thay Poisson (Gardner 1995, PMID 7501743); forest IRR thô/hiệu chỉnh chỉ khuyến nghị như mã chuỗi
    # RCT (ngẫu nhiên hoá — hiệu chỉnh là để tăng độ chính xác, không phải khử nhiễu).
    "nhi_thuc_am": {"chuan": "CONSORT 2025 (mục 22a–b: luồng theo nhóm) · kết cục đếm: phân bố số biến cố mỗi người "
                             "theo nhóm (Gardner 1995, PMID 7501743)",
                    "bat_buoc": ["so_do_luong", "phan_bo"], "khuyen_nghi": ["forest_uoc_luong", "thieu"],
                    "khi_phu_hop": {"nhom_nho": "có phân tích nhóm nhỏ định trước"}},
    # 06/12/2026 (G6 phương án b — M5 đồng thuận, biến thể method_agreement của `bien_the_thiet_ke`): hình chính là đồ
    # thị Bland–Altman (hiệu theo trung bình, độ chệch và giới hạn đồng thuận 95% kèm KTC, đường ±Δ định trước) — Bland
    # & Altman 1999, PMID 10501650; GRRAS 2011 (PMID 21130355) mục 13 đòi trình bày đồng thuận kèm độ bất định. Không
    # có ước lượng thô/hiệu chỉnh ⇒ không đòi forest; luồng STROBE của mã chuỗi cắt ngang.
    "dong_thuan": {"chuan": _STROBE_LUONG + " · đồng thuận hai phương pháp đo: đồ thị Bland–Altman kèm KTC 95% của độ "
                                           "chệch và giới hạn đồng thuận (Bland & Altman 1999, PMID 10501650)",
                   "bat_buoc": ["so_do_luong", "bland_altman"], "khuyen_nghi": ["thieu"], "khi_phu_hop": {}},
    # 08/12/2026 (việc 3 — trọn vòng single_arm, biến thể single_arm của `bien_the_thiet_ke`): thử nghiệm một nhánh
    # không có ước lượng thô/hiệu chỉnh ⇒ không đòi forest của thuần tập. TREND 2004 mục 13 (luồng người tham gia qua
    # từng giai đoạn, kể cả theo dõi) ⇒ sơ đồ luồng; mục 17 (kết quả kèm độ chính xác) ⇒ cột tỷ lệ đáp ứng theo giai
    # đoạn tuyển kèm KTC chính xác Clopper–Pearson (mô tả). Ước lượng chính theo thiết kế (Koyama & Chen 2008, PMID
    # 17960777 — ước lượng không chệch trung vị, KTC 90% theo thứ tự giai đoạn) ở bảng G6, không đọc từ các cột.
    "mot_nhanh": {"chuan": "TREND 2004 (mục 13: luồng người tham gia qua từng giai đoạn; mục 17: kết quả kèm độ chính "
                           "xác) · thử nghiệm một nhánh hai giai đoạn Simon: ước lượng theo thiết kế ở bảng G6 (Koyama "
                           "& Chen 2008, PMID 17960777)",
                  "bat_buoc": ["so_do_luong", "cot_ktc"], "khuyen_nghi": ["thieu"], "khi_phu_hop": {}},
    # 10/12/2026 (YC-06 — trọn vòng mendelian_randomization, biến thể mendelian_randomization của
    # `bien_the_thiet_ke`): đơn vị phân tích là SNP (thống kê tóm tắt hai GWAS), không có người tham gia ⇒ sơ đồ luồng
    # là luồng CHỌN BIẾN THỂ DI TRUYỀN (STROBE-MR mục 4c: cách chọn biến thể di truyền). Hình chính: phân tán ba đường
    # ước lượng + forest tỷ số Wald (Hemani 2018, PMID 29846171); phễu (Bowden 2015, PMID 26050253) và bỏ từng SNP là
    # độ nhạy khuyến nghị.
    "mr": {"chuan": "STROBE-MR 2021 (mục 4c: chọn biến thể di truyền; 11a–b: liên quan biến thể–phơi nhiễm/kết cục và "
                    "ước lượng MR) · bộ hình MR-Base (Hemani 2018, PMID 29846171)",
           "bat_buoc": ["so_do_luong", "mr_phan_tan", "mr_forest"], "khuyen_nghi": ["mr_pheu", "mr_bo_tung"],
           "khi_phu_hop": {}},
    # 11/12/2026 (YC-06 — loạt thử nghiệm N-of-1, biến thể n_of_1 của `bien_the_thiet_ke`): CENT 2015 mục 13 (luồng
    # người tham gia qua TỪNG CHU KỲ — số bắt đầu, ngừng kèm lý do, hoàn thành) ⇒ sơ đồ luồng; mục 17a (kết quả TỪNG
    # người kèm độ chính xác, và của nhóm khi gộp) ⇒ biểu đồ rừng hiệu B − A từng người + hiệu gộp (Vohra 2015, PMID
    # 25976398; mô hình hai tầng Jiang 2025, PMID 40690192). Một trục: mọi người nhận CẢ HAI điều trị.
    "n_cua_1": {"chuan": "CENT 2015 (mục 13: luồng người tham gia qua từng chu kỳ; mục 17a: kết quả từng người và gộp "
                         "kèm độ chính xác — Vohra 2015, PMID 25976398)",
                "bat_buoc": ["so_do_luong", "n_cua_1_forest"], "khuyen_nghi": [], "khi_phu_hop": {}},
    # 16/12/2026 (báo cáo ca, biến thể case_report của `bien_the_thiet_ke`): CARE 2013 mục 7 đòi dòng thời gian bằng
    # bảng hoặc hình; mục 10a đòi diễn tiến qua các lần theo dõi. MỘT người bệnh ⇒ KHÔNG có sơ đồ luồng (không tuyển,
    # không loại trừ, không mất theo dõi của một mẫu — STROBE mục 13 không áp), không có dữ liệu thiếu để vẽ kiểu thiếu.
    "mo_ta_ca": {"chuan": "CARE 2013 (mục 7: dòng thời gian bằng bảng/hình; mục 10a: diễn tiến qua các lần theo dõi — "
                          "Gagnier 2013, PMID 24228906)",
                 "bat_buoc": ["dong_thoi_gian_ca"], "khuyen_nghi": [], "khi_phu_hop": {}},
    # 16/12/2026 (đồng thuận chuyên gia Delphi, biến thể consensus_delphi của `bien_the_thiet_ke`): ACCORD 2024 mục R3
    # đòi số người tham gia TỪNG vòng (sơ đồ luồng hội đồng: mời → phản hồi vòng 1 → không phản hồi các vòng sau) và
    # mục R4 kết quả định lượng cuối từng mục (hình phần trăm chấm 7–9 qua các vòng kèm ngưỡng).
    "delphi": {"chuan": "ACCORD 2024 (mục R3: người tham gia từng vòng; mục R4: kết quả định lượng từng mục — "
                        "Gattrell 2024, PMID 38261576)",
               "bat_buoc": ["so_do_luong", "delphi_phan_tram"], "khuyen_nghi": [], "khi_phu_hop": {}},
    # 11/12/2026 (YC-06 — gộp mạng lưới, biến thể network_meta_analysis của `bien_the_thiet_ke`): PRISMA-NMA 2015
    # (Hutton 2015, PMID 26030634) mục 17 (sơ đồ luồng chọn nghiên cứu — cùng các hộp PRISMA), S3 (trình bày hình học
    # mạng lưới) và 21 (kết quả tổng hợp kèm độ tin cậy). Nguy cơ sai lệch từng nghiên cứu (mục 19) là hình bắt buộc như
    # tổng quan gộp cặp đôi khi bộ trích xuất có cột RoB.
    "gop_mang_luoi": {"chuan": "PRISMA-NMA 2015 (mục 17: sơ đồ luồng; S3: hình học mạng lưới; 21: kết quả so với tham "
                               "chiếu kèm KTC — Hutton 2015, PMID 26030634)",
                      "bat_buoc": ["so_do_luong", "nma_mang_luoi", "nma_forest", "rob"], "khuyen_nghi": [],
                      "khi_phu_hop": {}},
    "instrument": {"chuan": "COSMIN (kiểm định công cụ đo lường)",
                   "bat_buoc": ["scree", "he_so_tai"], "khuyen_nghi": ["likert", "tuong_quan"],
                   "khi_phu_hop": {"so_do_cfa": "có phân tích nhân tố khẳng định (CFA)",
                                   "bland_altman": "đánh giá đồng thuận / đo lặp (test–retest)"}},
    # 21/11/2026: COREQ (phỏng vấn/nhóm tiêu điểm) và SRQR KHÔNG bắt buộc hình — không đặt hình bắt buộc giả;
    # khuyến nghị sơ đồ tuyển người tham gia + tần suất chủ đề (mô tả, không thay phân tích chủ đề).
    "qualitative": {"chuan": "COREQ 2007 · SRQR 2014 (không bắt buộc hình)",
                    "bat_buoc": [], "khuyen_nghi": ["so_do_luong", "chu_de"],
                    "khi_phu_hop": {"theo_thoi_gian": "nghiên cứu định tính theo dõi dọc (nhiều đợt phỏng vấn)"}},
    "economic": {"chuan": "CHEERS 2022 (trình bày bất định)",
                 "bat_buoc": ["ce_plane", "ceac"], "khuyen_nghi": ["tornado"], "khi_phu_hop": {}},
}
BI_DANH = {"rct_cluster": "rct", "ma": "sr_ma", "sr": "sr_ma", "meta": "sr_ma", "chan_doan": "diagnostic",
           "tien_luong": "prediction", "cat_ngang": "cross_sectional", "thuan_tap": "cohort",
           "benh_chung": "case_control",
           "song_con": "survival", "do_luong": "instrument", "kinh_te": "economic", "dinh_tinh": "qualitative",
           "interrupted_time_series": "its", "chuoi_thoi_gian": "its", "before_after": "truoc_sau"}


def _thiet_ke(tk: str) -> str:
    tk = BI_DANH.get(tk, tk)
    if tk not in DANH_MUC:
        raise SystemExit(f"❌ thiết kế lạ «{tk}» — chọn: {', '.join(DANH_MUC)}")
    return tk


# ── Mẫu sơ đồ luồng theo chuẩn báo cáo (21/11/2026) ───────────────────────────────────────────────────────────────
# Số sàng lọc/loại trừ/mất theo dõi là số THẬT từ sổ sàng lọc — máy KHÔNG BAO GIỜ tự điền. Mẫu chỉ dựng đúng các hộp
# chuẩn yêu cầu (cột n để trống); nghiên cứu viên điền rồi G6 (`hinh_g6`) tự vẽ, tự kiểm số học, đối chiếu n phân tích.
# Khuôn cột = `bieu_do_bao_cao.ve_so_do_luong`: buoc, n, loai (chinh | loai | ghi_nhan — 06/12/2026: hộp có số và lý
# do nhưng KHÔNG trừ vào luồng, vd bỏ cuộc giữa chừng vẫn được phân tích), nhanh, ly_do («Lý do: n; …»).
_TRUC_QS = [("Đối tượng tiềm năng được tiếp cận", "chinh", "", ""),
            ("Không tham gia", "loai", "", "Không đủ tiêu chuẩn: ; Từ chối tham gia: ; Lý do khác: "),
            ("Tham gia nghiên cứu", "chinh", "", ""),
            ("Loại khỏi phân tích", "loai", "", "Thiếu dữ liệu kết cục chính: ; Lý do khác: "),
            ("Đưa vào phân tích", "chinh", "", "")]
#: hai hộp của khuôn thử nghiệm ngẫu nhiên mà người mất theo dõi và người bị loại khỏi phân tích KHÔNG còn là một
MAT_THEO_DOI_RCT = "Mất theo dõi / ngừng can thiệp"
LOAI_PHAN_TICH_RCT = "Loại khỏi phân tích"
MAU_SO_DO_LUONG: Dict[str, List[Tuple[str, str, str, str]]] = {
    "rct": [("Đánh giá đủ tiêu chuẩn", "chinh", "", ""),
            ("Loại trừ", "loai", "", "Không đủ tiêu chuẩn: ; Từ chối tham gia: ; Lý do khác: "),
            ("Phân bổ ngẫu nhiên", "chinh", "", "")]
    # 22/11/2026: CONSORT 2025 mục 22a đòi theo từng nhóm số được phân bổ, số NHẬN can thiệp dự định và số được phân
    # tích — hộp «Nhận can thiệp theo phân bổ» (CONSORT: «Received allocated intervention») là số duy nhất máy không
    # suy ra được từ các hộp khác, nên phải có ô để nghiên cứu viên điền.
    # 23/12/2026 (đọc bản thảo giả lập như phản biện): khuôn cũ TRỪ người không nhận can thiệp và người mất theo dõi
    # khỏi số phân tích, nên thử nghiệm phân tích theo ý định điều trị (gán đa trị cho người thiếu kết cục) không khai
    # đúng được — 234 người phân bổ, 218 người phân tích, SAP vẫn ghi «mọi người được ngẫu nhiên hoá». Sơ đồ CONSORT
    # tách ba việc: nhận can thiệp, mất theo dõi (đều chỉ GHI NHẬN) và «loại khỏi phân tích, kèm lý do» — chỉ việc thứ
    # ba mới trừ.
    + [x for nh in ("Can thiệp", "Chứng") for x in (
        (f"Được phân bổ nhóm {nh.lower()}", "chinh", nh, ""),
        ("Không nhận can thiệp theo phân bổ", "ghi_nhan", nh, "Từ chối can thiệp: ; Lý do khác: "),
        ("Nhận can thiệp theo phân bổ", "ghi_nhan", nh, ""),
        (MAT_THEO_DOI_RCT, "ghi_nhan", nh, "Mất liên lạc: ; Rút đồng ý: ; Lý do khác: "),
        (LOAI_PHAN_TICH_RCT, "loai", nh, "Thiếu kết cục chính: ; Lý do khác: "),
        ("Đưa vào phân tích", "chinh", nh, ""))],
    "cross_sectional": _TRUC_QS, "cohort": _TRUC_QS, "survival": _TRUC_QS,
    "case_control": [x for nh in ("Ca bệnh", "Chứng") for x in (
        (f"{nh} tiềm năng", "chinh", nh, ""),
        ("Không tham gia", "loai", nh, "Không đủ tiêu chuẩn: ; Từ chối: ; Lý do khác: "),
        ("Đưa vào phân tích", "chinh", nh, ""))],
    "diagnostic": [("Người bệnh đủ điều kiện", "chinh", "", ""),
                   ("Loại trừ", "loai", "", "Không đủ tiêu chuẩn: ; Từ chối: "),
                   ("Làm xét nghiệm chỉ điểm", "chinh", "", ""),
                   ("Không có tiêu chuẩn tham chiếu / kết quả không xác định", "loai", "", "Không làm tiêu chuẩn "
                    "tham chiếu: ; Kết quả không xác định: "),
                   ("Đưa vào phân tích", "chinh", "", "")],
    "prediction": [("Người tham gia trong nguồn dữ liệu", "chinh", "", ""),
                   ("Loại trừ", "loai", "", "Không đủ tiêu chuẩn: ; Thiếu kết cục: "),
                   ("Đưa vào phát triển / kiểm định mô hình", "chinh", "", "")],
    "sr_ma": [("Bản ghi xác định qua cơ sở dữ liệu và nguồn khác", "chinh", "", ""),
              ("Loại trước sàng lọc", "loai", "", "Bản ghi trùng: ; Lý do khác: "),
              ("Bản ghi được sàng lọc", "chinh", "", ""),
              ("Loại khi sàng lọc tiêu đề/tóm tắt", "loai", "", ""),
              ("Báo cáo tìm toàn văn", "chinh", "", ""),
              ("Không tìm được toàn văn", "loai", "", ""),
              ("Báo cáo đánh giá đủ tiêu chuẩn", "chinh", "", ""),
              ("Báo cáo bị loại", "loai", "", "Sai quần thể: ; Sai can thiệp: ; Sai kết cục: ; Sai thiết kế: "),
              ("Nghiên cứu đưa vào tổng quan", "chinh", "", "")],
    "qualitative": [("Người được mời tham gia", "chinh", "", ""),
                    ("Không tham gia", "loai", "", "Từ chối: ; Không liên lạc được: "),
                    ("Được phỏng vấn / tham gia thảo luận nhóm", "chinh", "", "")],
}

MAU_SO_DO_LUONG["dta_ma"] = MAU_SO_DO_LUONG["sr_ma"]   # PRISMA-DTA dùng cùng các hộp PRISMA 2020
# 11/12/2026 (YC-06, trọn vòng tổng quan phạm vi): PRISMA-ScR 2018 mục 17 (Tricco 2018, PMID 30178033) — cùng các bước
# tìm → sàng lọc → đánh giá đủ tiêu chuẩn → đưa vào như PRISMA, nhưng đơn vị là NGUỒN BẰNG CHỨNG (thử nghiệm, nghiên cứu
# quan sát, tổng quan, hướng dẫn, tài liệu xám), lý do loại theo khung PCC. Trước đây danh mục `ban_do` không có mẫu
# ⇒ G6 không dựng sổ sàng lọc, «thiếu bắt buộc: so_do_luong» mãi mãi.
MAU_SO_DO_LUONG["ban_do"] = [
    ("Bản ghi xác định qua cơ sở dữ liệu và nguồn khác (gồm tài liệu xám)", "chinh", "", ""),
    ("Loại trước sàng lọc", "loai", "", "Bản ghi trùng: ; Lý do khác: "),
    ("Bản ghi được sàng lọc", "chinh", "", ""),
    ("Loại khi sàng lọc tiêu đề/tóm tắt", "loai", "", ""),
    ("Nguồn tìm toàn văn", "chinh", "", ""),
    ("Không tìm được toàn văn", "loai", "", ""),
    ("Nguồn đánh giá đủ tiêu chuẩn", "chinh", "", ""),
    ("Nguồn bị loại", "loai", "", "Sai quần thể: ; Sai khái niệm: ; Sai bối cảnh: ; Không có dữ liệu cần lập bản đồ: "),
    ("Nguồn bằng chứng đưa vào tổng quan", "chinh", "", "")]
# 05/12/2026 (chip «Sửa nhãn sơ đồ luồng của biến thể ITS»): chuỗi thời gian ngắt quãng có khuôn RIÊNG — đơn vị của
# chuỗi là ĐIỂM THỜI GIAN (tháng/tuần của chuỗi tổng hợp), không phải người hay hồ sơ. Trước đó ITS mượn khuôn thuần
# tập nên sổ, hình G6 và bản thảo G7 §1 ghi «Hồ sơ trong khung chọn mẫu…» cho 48 tháng của chuỗi. Khuôn: các điểm thời
# gian trong khung của chuỗi → tách theo mốc can thiệp (Bernal 2017, PMID 27283160: chuỗi trước và sau can thiệp là hai
# đoạn của mô hình hồi quy phân đoạn) → điểm bị loại kèm lý do (RECORD 2015 mục 13.1: lọc theo chất lượng và độ sẵn có
# của dữ liệu thường quy) → điểm đưa vào phân tích. Thứ tự nhánh = mã giai đoạn 0 (trước), 1 (sau) của biến
# `sau_can_thiep` — bộ giả lập đọc đúng thứ tự này. Hộp đầu mỗi nhánh tự nêu giai đoạn («Điểm thời gian trước can
# thiệp») vì khung đề cương in các nhánh thành cột KHÔNG có tên nhánh (`khung_bieu_bang._buoc_tu_luong`).
NHANH_ITS = ("Trước can thiệp", "Sau can thiệp")
LY_DO_LOAI_ITS = ("Thiếu dữ liệu nguồn: ; Đổi định nghĩa đo lường: ; Sự kiện đồng thời ảnh hưởng chuỗi: ; "
                  "Lý do khác: ")
_TRUC_ITS = [("Điểm thời gian trong khung thời gian của chuỗi", "chinh", "", "")] + [
    x for nh in NHANH_ITS for x in (
        (f"Điểm thời gian {nh.lower()}", "chinh", nh, ""),
        ("Điểm thời gian bị loại", "loai", nh, LY_DO_LOAI_ITS),
        ("Điểm thời gian đưa vào phân tích", "chinh", nh, ""))]
MAU_SO_DO_LUONG["its"] = _TRUC_ITS
# 05/12/2026 (M7 bước 3, lượt trọn vòng ts3): trước–sau GHÉP CẶP có hộp riêng — khuôn thuần tập ghi «Loại khỏi phân
# tích: thiếu dữ liệu kết cục chính», trong khi người ra khỏi phân tích ghép cặp là người KHÔNG CÓ LẦN ĐO SAU (TREND
# 2004 mục 13: luồng qua từng giai đoạn, kể cả theo dõi). Hai mẫu khác nhau ở hai thời kỳ (không ghép cặp) không theo
# dõi ai qua hai lần đo ⇒ mỗi thời kỳ một nhánh tuyển chọn riêng.
_TRUC_TS = [("Đối tượng tiềm năng được tiếp cận", "chinh", "", ""),
            ("Không tham gia", "loai", "", "Không đủ tiêu chuẩn: ; Từ chối tham gia: ; Lý do khác: "),
            ("Tham gia nghiên cứu, có lần đo trước", "chinh", "", ""),
            ("Không có lần đo sau", "loai", "", "Mất liên lạc: ; Rút khỏi nghiên cứu: ; Lý do khác: "),
            ("Đủ hai lần đo, đưa vào phân tích ghép cặp", "chinh", "", "")]
MAU_SO_DO_LUONG["truoc_sau"] = _TRUC_TS
# 06/12/2026 (G6 phương án b — M1 đo lặp): người thiếu MỘT VÀI lần đo vẫn vào phân tích chính (mô hình hỗn hợp trên mọi
# lần đo sẵn có) ⇒ hộp loại ngay trước «Đưa vào phân tích» chỉ là người KHÔNG CÓ lần đo kết cục nào (CONSORT 2025: «loại
# khỏi phân tích»); khuôn «Mất theo dõi»/«Thiếu dữ liệu kết cục chính» trừ nhầm người bỏ cuộc giữa chừng mà vẫn được
# phân tích. Người bỏ cuộc trước lần đo cuối vẫn phải báo THEO NHÓM KÈM LÝ DO (CONSORT 2025 mục 22b, ô «Lost to
# follow-up (give reasons)» của sơ đồ) ⇒ hộp loại «ghi_nhan»: có số và lý do, KHÔNG trừ vào luồng (`bieu_do_bao_cao.
# kiem_so_hoc_luong` bỏ qua khi trừ, chỉ đòi n ≤ hộp chính đứng trước).
_KHONG_LAN_DO = "Không có lần đo kết cục nào"
_DUA_VAO_DO_LAP = "Đưa vào phân tích (≥ 1 lần đo)"
_BO_CUOC_DO_LAP = "Bỏ cuộc trước lần đo cuối (vẫn phân tích với các lần đo đã có)"
MAU_SO_DO_LUONG["do_lap"] = MAU_SO_DO_LUONG["rct"][:3] + [x for nh in ("Can thiệp", "Chứng") for x in (
    (f"Được phân bổ nhóm {nh.lower()}", "chinh", nh, ""),
    ("Không nhận can thiệp theo phân bổ", "loai", nh, "Từ chối can thiệp: ; Lý do khác: "),
    ("Nhận can thiệp theo phân bổ", "chinh", nh, ""),
    (_BO_CUOC_DO_LAP, "ghi_nhan", nh, "Mất liên lạc: ; Rút đồng ý: ; Lý do khác: "),
    (_KHONG_LAN_DO, "loai", nh, "Mất liên lạc: ; Rút đồng ý: ; Lý do khác: "),
    (_DUA_VAO_DO_LAP, "chinh", nh, ""))]
MAU_SO_DO_LUONG["do_lap_thuan_tap"] = _TRUC_QS[:3] + [
    (_BO_CUOC_DO_LAP, "ghi_nhan", "", "Mất liên lạc: ; Rút khỏi nghiên cứu: ; Lý do khác: "),
    (_KHONG_LAN_DO, "loai", "", "Mất liên lạc: ; Rút khỏi nghiên cứu: ; Lý do khác: "),
    (_DUA_VAO_DO_LAP, "chinh", "", "")]
# 06/12/2026 (G6 phương án b — M2 nguy cơ cạnh tranh): người mất theo dõi là KIỂM DUYỆT (mã 0) và vẫn được phân tích ⇒
# luồng giữ đúng hộp của mã chuỗi (thuần tập: chỉ người thiếu thời gian/mã sự kiện/hiệp biến ra khỏi phân tích ca đầy
# đủ — hộp «Loại khỏi phân tích»; RCT: khuôn CONSORT theo nhóm)
MAU_SO_DO_LUONG["canh_tranh_thuan_tap"] = MAU_SO_DO_LUONG["cohort"]
MAU_SO_DO_LUONG["canh_tranh"] = MAU_SO_DO_LUONG["rct"]
# 06/12/2026 (M3 điểm xu hướng): IPTW chạy trên người đủ kết cục, nhóm và mọi biến của mô hình điểm xu hướng ⇒ luồng
# giữ đúng hộp thuần tập (người thiếu ra khỏi phân tích ca đầy đủ ở hộp «Loại khỏi phân tích»)
MAU_SO_DO_LUONG["diem_xu_huong"] = MAU_SO_DO_LUONG["cohort"]
# 06/12/2026 (M4 nhị thức âm): người ngừng theo dõi sớm vẫn được phân tích với số ngày đã theo dõi (offset log) ⇒ khuôn
# CONSORT theo nhóm của mã chuỗi RCT
MAU_SO_DO_LUONG["nhi_thuc_am"] = MAU_SO_DO_LUONG["rct"]
# 06/12/2026 (M5 đồng thuận): phân tích trên người đủ cả hai phép đo ⇒ khuôn luồng cắt ngang của mã chuỗi (người thiếu
# một phép đo ra khỏi phân tích ca đầy đủ)
MAU_SO_DO_LUONG["dong_thuan"] = MAU_SO_DO_LUONG["cross_sectional"]
# 08/12/2026 (việc 3 — trọn vòng single_arm): thiết kế Simon phân tích theo ý định điều trị — người mất dấu hoặc không
# đánh giá được kết cục TÍNH LÀ KHÔNG ĐÁP ỨNG và VẪN vào phân tích chính ⇒ hộp «ghi_nhan» (có số và lý do, không trừ
# khỏi luồng — TREND 2004 mục 13b: mất theo dõi kèm lý do); khuôn thuần tập «Loại khỏi phân tích: thiếu kết cục» sẽ
# trừ nhầm họ. Số người từng giai đoạn tuyển (n1, tổng n) báo ở bảng/văn bản kết quả.
_TRUC_MN = [("Đối tượng tiềm năng được tiếp cận", "chinh", "", ""),
            ("Không tham gia", "loai", "", "Không đủ tiêu chuẩn: ; Từ chối tham gia: ; Lý do khác: "),
            ("Tuyển vào thử nghiệm (giai đoạn 1 và giai đoạn 2 khi được tiếp tục)", "chinh", "", ""),
            ("Mất dấu hoặc không đánh giá được kết cục — tính là không đáp ứng, vẫn phân tích", "ghi_nhan", "",
             "Mất liên lạc: ; Rút khỏi nghiên cứu: ; Lý do khác: "),
            ("Đưa vào phân tích chính (theo ý định điều trị)", "chinh", "", "")]
MAU_SO_DO_LUONG["mot_nhanh"] = _TRUC_MN
# 10/12/2026 (YC-06 — ngẫu nhiên Mendel hai mẫu): luồng CHỌN SNP (STROBE-MR 4c) — đạt ngưỡng toàn hệ gen ở GWAS phơi
# nhiễm → loại mất cân bằng liên kết → loại SNP không có/không hài hoà được ở GWAS kết cục → đưa vào phân tích. Hộp cuối
# = số SNP phân tích chính của G6 (`n_total` của lượt mr).
_TRUC_MR = [("Biến thể đạt ngưỡng toàn hệ gen (p < 5 × 10⁻⁸) ở GWAS phơi nhiễm", "chinh", "", ""),
            # «Bị loại …» (không «Loại …»): câu §1 Tuyển chọn của G7 phải nêu lý do bị loại (K18 STROBE 2007 mục 13b)
            ("Bị loại do mất cân bằng liên kết (gom cụm)", "loai", "", "r² ≥ 0,001 với SNP mạnh hơn: "),
            ("SNP độc lập dùng làm biến công cụ", "chinh", "", ""),
            ("Bị loại khi hài hoà với GWAS kết cục", "loai", "",
             "Không có trong GWAS kết cục: ; Palindrome không xác định được mạch: "),
            ("SNP đưa vào phân tích chính", "chinh", "", "")]
MAU_SO_DO_LUONG["mr"] = _TRUC_MR
# 11/12/2026 (YC-06 — loạt thử nghiệm N-of-1): CENT 2015 mục 13 — MỘT trục (mọi người nhận cả A lẫn B theo thứ tự
# ngẫu nhiên trong từng cặp chu kỳ). Người ngừng trước khi hoàn thành mọi chu kỳ không có đủ hiệu của các chu kỳ ⇒ hộp
# «Loại khỏi phân tích» (phân tích chính là complete case trên mọi chu kỳ — `mo_hinh_n_cua_1`); hộp cuối = số người
# phân tích của G6 (`n_total` của lượt n_cua_1).
_LY_DO_NGUNG_N1 = "Mất liên lạc: ; Rút đồng ý: ; Biến cố bất lợi: ; Lý do khác: "
_TRUC_N1 = MAU_SO_DO_LUONG["rct"][:2] + [
    ("Tuyển vào loạt thử nghiệm N-of-1 (thứ tự A/B ngẫu nhiên trong từng chu kỳ)", "chinh", "", ""),
    ("Không bắt đầu chu kỳ đầu tiên", "loai", "", "Từ chối can thiệp: ; Lý do khác: "),
    ("Bắt đầu chu kỳ đầu tiên", "chinh", "", ""),
    # 11/12/2026 (YC-06, CENT 2015 mục 13c «… with reasons, and period in which this occurred»): hộp ngừng tách theo
    # chu kỳ xảy ra — chu kỳ đầu tiên / các chu kỳ sau (số chu kỳ khác nhau giữa đề tài ⇒ hai mốc chung cho mọi k ≥ 2)
    ("Ngừng trong chu kỳ đầu tiên (mất theo dõi hoặc rút)", "loai", "", _LY_DO_NGUNG_N1),
    ("Hoàn thành chu kỳ đầu tiên", "chinh", "", ""),
    ("Ngừng ở các chu kỳ sau, trước khi hoàn thành mọi chu kỳ đã định", "loai", "", _LY_DO_NGUNG_N1),
    ("Hoàn thành mọi chu kỳ đã định", "chinh", "", ""),
    ("Loại khỏi phân tích (thiếu kết cục ở ≥ 1 chu kỳ)", "loai", "", "Thiếu lần đo kết cục: "),
    ("Đưa vào phân tích (từng người và gộp)", "chinh", "", "")]
MAU_SO_DO_LUONG["n_cua_1"] = _TRUC_N1
MAU_SO_DO_LUONG["gop_mang_luoi"] = MAU_SO_DO_LUONG["sr_ma"]   # PRISMA-NMA mục 17 dùng cùng các hộp PRISMA
# 16/12/2026 (loại 3/23 — báo cáo ca): MỘT người bệnh chọn theo lý do báo cáo — không có khung mẫu, không ai bị loại;
# luồng chỉ ghi người bệnh được xét và việc ký đồng ý cho công bố (CARE 2013 mục 13) trước khi trích hồ sơ. Hộp cuối =
# 1 người phân tích của G6 (`n_total` của lượt mo_ta_ca).
MAU_SO_DO_LUONG["mo_ta_ca"] = [("Người bệnh được xét báo cáo vì lý do báo cáo", "chinh", "", ""),
                               ("Người bệnh ký đồng ý cho công bố — đưa vào báo cáo ca", "chinh", "", "")]

# 16/12/2026 (loại 4/23 — đồng thuận chuyên gia Delphi): ACCORD 2024 mục R3 — số chuyên gia được mời, số phản hồi
# vòng 1 và số không phản hồi các vòng sau. Người đã chấm ≥ 1 vòng VẪN ở phân tích của các vòng đã chấm (mẫu số mỗi
# vòng là số phản hồi vòng đó — `mo_hinh_delphi`) ⇒ hộp bỏ cuộc giữa vòng là «ghi_nhan» (có số, không ra khỏi luồng);
# hộp cuối = số thành viên phân tích của G6 (`n_total` của lượt delphi).
_TRUC_DP = [("Chuyên gia được mời tham gia hội đồng", "chinh", "", ""),
            ("Không phản hồi vòng 1", "loai", "", "Không trả lời thư mời: ; Từ chối tham gia: ; Lý do khác: "),
            ("Phản hồi vòng 1", "chinh", "", ""),
            ("Không phản hồi vòng cuối (vẫn trong phân tích các vòng đã chấm)", "ghi_nhan", "",
             "Không trả lời vòng sau: ; Rút khỏi hội đồng: ; Lý do khác: "),
            ("Đưa vào phân tích (mẫu số mỗi vòng là số phản hồi vòng đó)", "chinh", "", "")]
MAU_SO_DO_LUONG["delphi"] = _TRUC_DP
MAU_SO_DO_LUONG_HAI_MAU: Dict[str, List[Tuple[str, str, str, str]]] = {"truoc_sau": [
    x for nh in ("Thời kỳ trước", "Thời kỳ sau") for x in (
        ("Đối tượng tiềm năng được tiếp cận", "chinh", nh, ""),
        ("Không tham gia", "loai", nh, "Không đủ tiêu chuẩn: ; Từ chối tham gia: ; Lý do khác: "),
        ("Đưa vào phân tích", "chinh", nh, ""))]}

# 22/11/2026 — đề tài HỒI CỨU trên hồ sơ có sẵn (miễn đồng thuận, không mời ai): khung mẫu → sàng lọc theo tiêu chuẩn
# lựa chọn → loại theo tiêu chuẩn loại trừ → mẫu phân tích (STROBE 13a–b, RECORD 13.1). Trước đó G6 tự tạo mẫu tiến cứu
# có ô «Từ chối tham gia» cho cả đề tài hồi cứu (BTM) — ô không bao giờ có số thật. Thiết kế không thể hồi cứu (RCT,
# tổng quan, định tính) giữ mẫu chung.
# Ô loại có sẵn chỗ ghi lý do: STROBE 13b đòi lý do ở từng giai đoạn; RECORD 13.1 đòi nêu việc lọc theo chất lượng và
# độ sẵn có của dữ liệu (hồ sơ thiếu dữ liệu, trùng lặp) — đề tài có tiêu chuẩn cụ thể thì dựng sổ riêng.
_LY_DO_LUA_CHON = "Không đạt tiêu chuẩn lựa chọn: ; Hồ sơ thiếu dữ liệu để xét tiêu chuẩn: "
_LY_DO_LOAI_TRU = "Có tiêu chí loại trừ của đề tài: ; Hồ sơ trùng lặp: "
_TRUC_HC = [("Hồ sơ trong khung chọn mẫu", "chinh", "", ""),
            ("Không đủ tiêu chuẩn lựa chọn", "loai", "", _LY_DO_LUA_CHON),
            ("Hồ sơ đủ tiêu chuẩn lựa chọn", "chinh", "", ""),
            ("Thuộc tiêu chuẩn loại trừ", "loai", "", _LY_DO_LOAI_TRU),
            ("Đưa vào phân tích", "chinh", "", "")]
MAU_SO_DO_LUONG_HOI_CUU: Dict[str, List[Tuple[str, str, str, str]]] = {
    "cross_sectional": _TRUC_HC, "cohort": _TRUC_HC, "survival": _TRUC_HC,
    "case_control": [x for nh in ("Ca bệnh", "Chứng") for x in (
        (f"Hồ sơ {nh.lower()} trong khung chọn mẫu", "chinh", nh, ""),
        ("Không đủ tiêu chuẩn lựa chọn", "loai", nh, _LY_DO_LUA_CHON),
        ("Hồ sơ đủ tiêu chuẩn lựa chọn", "chinh", nh, ""),
        ("Thuộc tiêu chuẩn loại trừ", "loai", nh, _LY_DO_LOAI_TRU),
        ("Đưa vào phân tích", "chinh", nh, ""))],
    "diagnostic": _TRUC_HC[:4] + [
        ("Hồ sơ có kết quả xét nghiệm chỉ điểm", "chinh", "", ""),
        ("Không có tiêu chuẩn tham chiếu / kết quả không xác định", "loai", "", "Không làm tiêu chuẩn tham chiếu: ; "
         "Kết quả không xác định: "),
        ("Đưa vào phân tích", "chinh", "", "")],
    "prediction": MAU_SO_DO_LUONG["prediction"],
}
# ITS gần như luôn dựng từ dữ liệu thường quy có sẵn — hồi cứu hay tiến cứu, đơn vị vẫn là điểm thời gian (cùng khuôn)
MAU_SO_DO_LUONG_HOI_CUU["its"] = _TRUC_ITS
MAU_SO_DO_LUONG_HOI_CUU["truoc_sau"] = _TRUC_HC[:3] + [
    ("Thuộc tiêu chuẩn loại trừ", "loai", "", _LY_DO_LOAI_TRU),
    ("Hồ sơ có lần đo trước", "chinh", "", ""),
    ("Không có lần đo sau", "loai", "", "Không có lần đo trong cửa sổ theo dõi đã định: ; Lý do khác: "),
    ("Đủ hai lần đo, đưa vào phân tích ghép cặp", "chinh", "", "")]
MAU_SO_DO_LUONG_HOI_CUU["do_lap_thuan_tap"] = _TRUC_HC[:3] + [
    ("Thuộc tiêu chuẩn loại trừ", "loai", "", _LY_DO_LOAI_TRU),
    ("Hồ sơ đủ điều kiện nghiên cứu", "chinh", "", ""),
    ("Hồ sơ thiếu lần đo cuối (vẫn phân tích với các lần đo đã có)", "ghi_nhan", "",
     "Không có lần đo trong cửa sổ theo dõi đã định: ; Lý do khác: "),
    (_KHONG_LAN_DO, "loai", "", "Không có lần đo trong cửa sổ theo dõi đã định: ; Lý do khác: "),
    (_DUA_VAO_DO_LAP, "chinh", "", "")]
MAU_SO_DO_LUONG_HOI_CUU["canh_tranh_thuan_tap"] = MAU_SO_DO_LUONG_HOI_CUU["cohort"]
MAU_SO_DO_LUONG_HOI_CUU["diem_xu_huong"] = MAU_SO_DO_LUONG_HOI_CUU["cohort"]
MAU_SO_DO_LUONG_HAI_MAU_HOI_CUU: Dict[str, List[Tuple[str, str, str, str]]] = {"truoc_sau": [
    x for nh in ("Thời kỳ trước", "Thời kỳ sau") for x in (
        ("Hồ sơ trong khung chọn mẫu", "chinh", nh, ""),
        ("Không đủ tiêu chuẩn lựa chọn", "loai", nh, _LY_DO_LUA_CHON),
        ("Hồ sơ đủ tiêu chuẩn lựa chọn", "chinh", nh, ""),
        ("Thuộc tiêu chuẩn loại trừ", "loai", nh, _LY_DO_LOAI_TRU),
        ("Đưa vào phân tích", "chinh", nh, ""))]}

# 05/12/2026 — mẫu của BIẾN THỂ thiết kế (khoá = `bien_the_thiet_ke.mau_so_do_luong`), thắng mẫu của mã chuỗi.
# Thử nghiệm bắt chéo — CONSORT crossover 2019 mục 13a, 13b (Dwan 2019, PMID 31366597): số được phân bổ, nhận can
# thiệp dự định, mất/ngừng kèm lý do và được phân tích RIÊNG cho từng trình tự và từng giai đoạn. Mất trong thời gian
# rửa thải tính vào hộp của giai đoạn 1 (người đó không vào giai đoạn 2). Nhánh đầu = giá trị 1 của biến trình tự
# (nhận can thiệp trước).
_LY_DO_MAT_GD = "Mất liên lạc: ; Rút đồng ý: ; Biến cố bất lợi: ; Lý do khác: "
MAU_SO_DO_LUONG_BIEN_THE: Dict[str, List[Tuple[str, str, str, str]]] = {
    "crossover": MAU_SO_DO_LUONG["rct"][:3] + [x for nh in ("Can thiệp trước", "Chứng trước") for x in (
        (f"Được phân bổ trình tự {nh.lower()}", "chinh", nh, ""),
        ("Không nhận can thiệp theo phân bổ ở giai đoạn 1", "loai", nh, "Từ chối can thiệp: ; Lý do khác: "),
        ("Nhận can thiệp theo phân bổ ở giai đoạn 1", "chinh", nh, ""),
        ("Mất theo dõi / ngừng trong giai đoạn 1 hoặc thời gian rửa thải", "loai", nh, _LY_DO_MAT_GD),
        ("Nhận can thiệp theo phân bổ ở giai đoạn 2", "chinh", nh, ""),
        ("Mất theo dõi / ngừng trong giai đoạn 2", "loai", nh, _LY_DO_MAT_GD),
        ("Đưa vào phân tích", "chinh", nh, ""))],
    # Thử nghiệm ngẫu nhiên theo cụm BẬC THANG — CONSORT-SW 2018 mục 13a, 13b (Hemming 2018, PMID 30413417): theo từng
    # ĐIỀU KIỆN, số người được đánh giá, tuyển, nhận điều kiện dự định và được phân tích. Đơn vị ngẫu nhiên hoá là CỤM
    # (thứ tự chuyển), người tham gia không được phân bổ ngẫu nhiên — điều kiện của mỗi người là điều kiện của cụm ở
    # giai đoạn người đó vào nghiên cứu theo lịch đã phân bổ. Nhánh đầu = giá trị 1 của biến điều kiện (can thiệp).
    "stepped_wedge": [("Đánh giá đủ tiêu chuẩn", "chinh", "", ""),
                      ("Loại trừ", "loai", "", "Không đủ tiêu chuẩn: ; Từ chối tham gia: ; Lý do khác: "),
                      ("Được tuyển vào nghiên cứu", "chinh", "", "")] + [
        x for nh in ("Can thiệp", "Chứng") for x in (
            (f"Được tuyển khi cụm ở điều kiện {nh.lower()} theo lịch đã phân bổ", "chinh", nh, ""),
            ("Không nhận điều kiện theo lịch đã phân bổ", "loai", nh,
             "Cụm chuyển lệch lịch: ; Từ chối điều kiện được giao: ; Lý do khác: "),
            ("Nhận điều kiện theo lịch đã phân bổ", "chinh", nh, ""),
            ("Mất theo dõi / ngừng", "loai", nh, "Mất liên lạc: ; Rút đồng ý: ; Lý do khác: "),
            ("Đưa vào phân tích", "chinh", nh, ""))],
}
# 23/12/2026: thử nghiệm ngẫu nhiên THEO CỤM song song — CONSORT mở rộng cho cụm 2012 mục 13a (Campbell 2012, PMID
# 22951546): đơn vị được phân bổ là cụm, người tham gia được TUYỂN ở cụm. Số cụm mỗi nhóm in ở khối «Cụm và người tham
# gia» của bản thảo (đếm trên dữ liệu đã khoá). Các hộp sau phân bổ giữ khuôn ý định điều trị của mã «rct».
MAU_SO_DO_LUONG_BIEN_THE["rct_cum"] = [
    ("Đánh giá đủ tiêu chuẩn", "chinh", "", ""),
    ("Loại trừ", "loai", "", "Không đủ tiêu chuẩn: ; Từ chối tham gia: ; Lý do khác: "),
    ("Được tuyển vào nghiên cứu", "chinh", "", "")] + [
    (f"Được tuyển ở các cụm thuộc nhóm {nh.lower()}", lo, nh, ly) if i % 6 == 0 else (b, lo, nh, ly)
    for i, (b, lo, nh, ly) in enumerate(MAU_SO_DO_LUONG["rct"][3:])]
# 27/12/2026: can thiệp có nhóm chứng KHÔNG ngẫu nhiên — TREND 2004 mục 13 (Des Jarlais 2004, PMID 14998794): số người
# thuộc từng nhóm, nhận can thiệp, theo dõi và phân tích. Khuôn thuần tập một trục cộng hai nhóm làm một nên bài không
# nói được mỗi nhóm mất bao nhiêu người (lượt giả lập ghi 600 người phân tích, giấu 60 người mất dấu).
MAU_SO_DO_LUONG_BIEN_THE["khong_ngau_nhien"] = _TRUC_QS[:3] + [
    (f"Người tham gia thuộc nhóm {nh.lower()}" if i % 6 == 0 else b.replace("theo phân bổ", "theo phân nhóm"), lo, nh,
     ly) for i, (b, lo, nh, ly) in enumerate(MAU_SO_DO_LUONG["rct"][3:])]
# 15/12/2026: thử nghiệm ngẫu nhiên THÍ ĐIỂM/KHẢ THI — CONSORT Pilot 2016 mục 13a (Eldridge 2016, PMID 27777223): theo
# từng nhóm, số được phân bổ, số nhận can thiệp dự định và số được đánh giá cho TỪNG mục tiêu khả thi. Các chỉ số khả
# thi (giữ chân, tuân thủ, đủ dữ liệu) tính trên MỌI người được phân bổ — người không nhận can thiệp hay mất theo dõi
# vẫn ở mẫu số (mất theo dõi chính là dữ kiện của chỉ số giữ chân) ⇒ các hộp đó là «ghi_nhan» (có số, không ra khỏi
# luồng). Trước ngày này thí điểm dùng khuôn RCT chung (hộp «loai» trừ khỏi luồng) ⇒ đo trên lượt giả lập rct_thi_diem:
# sơ đồ ghi «Phân bổ ngẫu nhiên: 65 người» trong khi dữ liệu khoá có 60 người được ngẫu nhiên hoá.
_LY_DO_MAT_TD = "Mất liên lạc: ; Rút đồng ý: ; Lý do khác: "
MAU_SO_DO_LUONG_BIEN_THE["thi_diem"] = MAU_SO_DO_LUONG["rct"][:3] + [
    x for nh in ("Can thiệp", "Chứng") for x in (
        (f"Được phân bổ nhóm {nh.lower()}", "chinh", nh, ""),
        ("Không nhận can thiệp theo phân bổ (vẫn trong mẫu số các chỉ số khả thi)", "ghi_nhan", nh,
         "Từ chối can thiệp: ; Lý do khác: "),
        ("Nhận can thiệp theo phân bổ", "ghi_nhan", nh, ""),
        ("Mất theo dõi trước mốc cuối (dữ kiện của chỉ số giữ chân, vẫn trong mẫu số)", "ghi_nhan", nh, _LY_DO_MAT_TD),
        ("Đưa vào phân tích chỉ số khả thi (mọi người được phân bổ)", "chinh", nh, ""))]
# 17/12/2026 (loại 8/23 — ca–thuần tập): STROBE 13a + Sharp 2014 (PMID 24972092): số người của thuần tập nguồn, mẫu
# ca–thuần tập và TỪNG phần mẫu — tiểu thuần tập chọn ngẫu nhiên lúc vào (kể cả người về sau thành ca) và ca phát sinh
# ngoài tiểu thuần tập — trước và sau tiêu chí loại. Tổng hai phần mẫu = mẫu ca–thuần tập (`kiem_so_hoc_luong`: tổng
# đầu các nhánh = hộp chính cuối của trục chung); hộp cuối mỗi nhánh cộng lại = n của lượt G6 (`n_total`). Cùng khuôn
# cho hồ sơ có sẵn và tiến cứu (thuần tập nguồn đã có, phơi nhiễm trích từ nguồn lưu trữ).
_TRUC_CT = [("Người của thuần tập nguồn trong khung thời gian theo dõi", "chinh", "", ""),
            # STROBE 2007 13b: câu §1 Tuyển chọn của G7 nêu LÝ DO người của thuần tập nguồn không vào mẫu
            ("Không tham gia mẫu ca–thuần tập do không được chọn vào tiểu thuần tập và không có biến cố", "loai", "",
             ""),
            ("Mẫu ca–thuần tập: tiểu thuần tập ngẫu nhiên cùng mọi ca", "chinh", "", "")] + [
    x for nh, dau in (("Tiểu thuần tập", "Chọn ngẫu nhiên vào tiểu thuần tập lúc vào (kể cả người về sau thành ca)"),
                      ("Ca ngoài tiểu thuần tập", "Ca có biến cố phát sinh ngoài tiểu thuần tập"))
    for x in ((dau, "chinh", nh, ""),
              ("Bị loại khỏi phân tích", "loai", nh, "Không trích được phơi nhiễm: ; Thiếu hiệp biến: "),
              ("Đưa vào phân tích", "chinh", nh, ""))]
MAU_SO_DO_LUONG["ca_thuan_tap"] = _TRUC_CT
# 17/12/2026 (loại 10/23 — chuỗi ca tự đối chứng): STROBE 13a + Petersen 2016 (PMID 27618829): số ca có biến cố được
# xác định trong khung thời gian, số ca KHÔNG có phơi nhiễm bắt đầu trong giai đoạn quan sát (không thuộc mẫu — không
# mang thông tin về IRR), số ca thuộc mẫu, số ca bị loại khỏi phân tích (thiếu ngày) và số ca phân tích. Một trục — mỗi
# người là đối chứng của chính mình, không có nhóm so sánh. Cùng khuôn cho hồ sơ có sẵn và tiến cứu.
_TRUC_SCCS = [("Ca có biến cố được xác định trong khung thời gian nghiên cứu", "chinh", "", ""),
              # STROBE 2007 13b: câu §1 Tuyển chọn của G7 nêu LÝ DO ca không vào mẫu
              ("Không tham gia mẫu chuỗi ca tự đối chứng do không có phơi nhiễm bắt đầu trong giai đoạn quan sát",
               "loai", "", ""),
              ("Mẫu chuỗi ca tự đối chứng: ca có phơi nhiễm bắt đầu trong giai đoạn quan sát", "chinh", "", ""),
              ("Bị loại khỏi phân tích", "loai", "", "Thiếu ngày biến cố hoặc ngày phơi nhiễm: "),
              ("Đưa vào phân tích", "chinh", "", "")]
MAU_SO_DO_LUONG["sccs"] = _TRUC_SCCS
# 17/12/2026 (loại 11/23 — nghiên cứu sinh thái): STROBE 13a ở mức khu vực — khu vực của khung mẫu (đơn vị hành chính
# trong địa bàn), khu vực bị loại (không có số ca kỳ vọng hoặc mức phơi nhiễm), khu vực phân tích. Một trục — không
# nhóm so sánh; không có người tham gia. Cùng khuôn cho hồ sơ có sẵn và tiến cứu.
_TRUC_SINH_THAI = [("Khu vực trong khung mẫu (đơn vị hành chính của địa bàn nghiên cứu)", "chinh", "", ""),
                   # STROBE 2007 13b: câu §1 Tuyển chọn của G7 nêu LÝ DO khu vực bị loại
                   ("Bị loại khỏi phân tích", "loai", "",
                    "Thiếu số ca kỳ vọng (dân số theo tuổi–giới): ; Thiếu mức phơi nhiễm: "),
                   ("Khu vực đưa vào phân tích", "chinh", "", "")]
MAU_SO_DO_LUONG["sinh_thai"] = _TRUC_SINH_THAI
# 17/12/2026 (loại 12/23 — liên quan di truyền): khuôn bệnh–chứng (hai trục) THÊM bước lấy mẫu sinh học và
# định kiểu gen — STREGA 2009 mục 13a đòi số người định kiểu gen được ở từng nhóm; người không có kết quả
# kiểu gen bị loại khỏi phân tích. Cùng khuôn cho hồ sơ có sẵn (mẫu sinh học lưu trữ) và tiến cứu.
_TRUC_DI_TRUYEN = [x for nh in ("Ca bệnh", "Chứng") for x in (
    (f"{nh} tiềm năng", "chinh", nh, ""),
    ("Không tham gia", "loai", nh, "Không đủ tiêu chuẩn: ; Từ chối: ; Lý do khác: "),
    ("Lấy mẫu sinh học và định kiểu gen", "chinh", nh, ""),
    ("Không có kết quả kiểu gen", "loai", nh, "Định kiểu gen thất bại: ; Không đủ mẫu ADN: "),
    ("Đưa vào phân tích", "chinh", nh, ""))]
MAU_SO_DO_LUONG["di_truyen"] = _TRUC_DI_TRUYEN
MAU_SO_DO_LUONG_HOI_CUU["di_truyen"] = _TRUC_DI_TRUYEN
MAU_SO_DO_LUONG_BIEN_THE["di_truyen"] = _TRUC_DI_TRUYEN
# 17/12/2026 (loại 13/23 — thử nghiệm giai thừa 2 × 2): khuôn RCT với BỐN nhánh — một nhánh cho mỗi nhóm điều trị
# (CONSORT giai thừa 2023 mục 18b mới; mục 13a theo từng so sánh chính đọc được bằng cộng hai cặp nhánh). Thứ tự nhánh
# là HỢP ĐỒNG với `gia_lap_tron_vong._chia_nhanh_luong`: «A + B» (A = 1, B = 1) · «Chỉ A» · «Chỉ B» · «Chứng kép».
NHANH_GIAI_THUA = (("A + B", "11"), ("Chỉ A", "10"), ("Chỉ B", "01"), ("Chứng kép", "00"))
MAU_SO_DO_LUONG_BIEN_THE["giai_thua"] = MAU_SO_DO_LUONG["rct"][:3] + [
    x for nh, _ma in NHANH_GIAI_THUA for x in (
        (f"Được phân bổ nhóm {nh}", "chinh", nh, ""),
        ("Không nhận can thiệp theo phân bổ", "loai", nh, "Từ chối can thiệp: ; Lý do khác: "),
        ("Nhận can thiệp theo phân bổ", "chinh", nh, ""),
        ("Mất theo dõi / ngừng can thiệp", "loai", nh, "Mất liên lạc: ; Rút đồng ý: ; Lý do khác: "),
        ("Đưa vào phân tích", "chinh", nh, ""))]
# hình G6 (`hinh_g6._so_do_luong`) dò thiết kế hình «giai_thua» trong MAU_SO_DO_LUONG — vắng ⇒ không tạo mẫu, thiếu
# hình bắt buộc «so_do_luong» (giả lập trọn vòng rct_giai_thua 17/12/2026)
MAU_SO_DO_LUONG["giai_thua"] = MAU_SO_DO_LUONG_BIEN_THE["giai_thua"]
MAU_SO_DO_LUONG_HOI_CUU["sinh_thai"] = _TRUC_SINH_THAI
MAU_SO_DO_LUONG_BIEN_THE["sinh_thai"] = _TRUC_SINH_THAI
MAU_SO_DO_LUONG_HOI_CUU["sccs"] = _TRUC_SCCS
MAU_SO_DO_LUONG_BIEN_THE["sccs"] = _TRUC_SCCS
MAU_SO_DO_LUONG_HOI_CUU["ca_thuan_tap"] = _TRUC_CT
MAU_SO_DO_LUONG_BIEN_THE["ca_thuan_tap"] = _TRUC_CT
# 08/12/2026: thử nghiệm một nhánh — cùng khuôn với danh mục hình «mot_nhanh» (G6, khung đề cương và đề cương nộp đọc
# chung một mẫu)
MAU_SO_DO_LUONG_BIEN_THE["mot_nhanh"] = _TRUC_MN
MAU_SO_DO_LUONG_BIEN_THE["mr"] = _TRUC_MR
# 24/12/2026 (đọc trọn bài ca bắt chéo): nghiên cứu CHỈ gồm ca, mỗi ca là đối chứng của chính mình ⇒ một trục. Khuôn
# bệnh–chứng hai nhánh từng kể «Chứng tiềm năng: 736 người… 596 người» không có thật (STROBE 2007 mục 13a).
MAU_SO_DO_LUONG_BIEN_THE["ca_bat_cheo"] = [
    ("Ca bệnh tiềm năng", "chinh", "", ""),
    ("Không tham gia", "loai", "", "Không đủ tiêu chuẩn: ; Từ chối: ; Lý do khác: "),
    ("Đưa vào phân tích", "chinh", "", "")]
#: khuôn của biến thể khi chỉ dùng hồ sơ có sẵn (không có bước mời, từ chối); vắng ⇒ khuôn biến thể ở trên
MAU_SO_DO_LUONG_BIEN_THE_HOI_CUU: Dict[str, List[Tuple[str, str, str, str]]] = {
    "ca_bat_cheo": _TRUC_HC,
    # can thiệp có nhóm chứng, lấy số liệu từ hồ sơ có sẵn: không có bước mời, từ chối hay nhận can thiệp theo phân nhóm
    "khong_ngau_nhien": _TRUC_HC[:4] + [("Hồ sơ đủ điều kiện nghiên cứu", "chinh", "", "")] + [
        x for nh in ("Can thiệp", "Chứng") for x in (
            (f"Hồ sơ thuộc nhóm {nh.lower()}", "chinh", nh, ""),
            ("Không có kết cục ở mốc đánh giá", "loai", nh,
             "Không có lần đo trong cửa sổ theo dõi đã định: ; Lý do khác: "),
            ("Đưa vào phân tích", "chinh", nh, ""))]}
MAU_SO_DO_LUONG_BIEN_THE["n_of_1"] = _TRUC_N1
_HOI_CUU_RE = re.compile(r"có sẵn|hồi cứu", re.I)


def la_hoi_cuu(meta: Dict[str, Any]) -> bool:
    """Đề tài khai thác hồ sơ CÓ SẴN, không mời người tham gia — MỘT quy tắc cho cả khung đề cương lẫn mẫu sơ đồ G6.
    G2 khai miễn đồng thuận (`icf_waiver_requested` true) ⇒ hồi cứu; khai false (có lấy đồng ý ⇒ có mời) ⇒ không, dù
    có khai thác thêm nguồn có sẵn (C1a: phiếu tự điền + mốc thời gian chờ trên HIS); chưa khai ⇒ theo cách thu thập G1
    («có sẵn», «hồi cứu»)."""
    gp = (meta or {}).get("gate_params") or {}
    mien = (gp.get("G2") or {}).get("icf_waiver_requested")
    if mien is True or mien is False:
        return mien
    cach = str((gp.get("G1") or {}).get("data_collection_method") or (meta or {}).get("data_collection_method") or "")
    return bool(_HOI_CUU_RE.search(cach))


def ghep_cap_luong(tk: str, meta: Optional[Dict[str, Any]]) -> bool:
    """Khuôn sơ đồ luồng ghép cặp (mặc định) hay hai mẫu — MỘT quy tắc cho G6, khung đề cương và đề cương nộp
    (05/12/2026): chỉ trước–sau khai KHÔNG ghép cặp (`bien_the_thiet_ke.truoc_sau_ghep_cap`) mới là hai mẫu."""
    if BI_DANH.get(tk, tk) != "truoc_sau":
        return True
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    return BT.truoc_sau_ghep_cap(meta or {})


def mau_so_do_luong(tk: str, hoi_cuu: bool = False, ghep_cap: bool = True,
                    bien_the: Optional[str] = None) -> List[Dict[str, str]]:
    """Các hộp sơ đồ luồng chuẩn của thiết kế, cột n TRỐNG (điền số thật từ sổ sàng lọc). `hoi_cuu` ⇒ khuôn hồ sơ có
    sẵn (không mời, không từ chối) khi thiết kế có khuôn đó. `ghep_cap=False` (trước–sau hai mẫu độc lập,
    `bien_the_thiet_ke.truoc_sau_ghep_cap`) ⇒ khuôn mỗi thời kỳ một nhánh khi thiết kế có khuôn đó. `bien_the`: khoá
    mẫu riêng của biến thể thiết kế (`bien_the_thiet_ke.mau_so_do_luong`) — có trong `MAU_SO_DO_LUONG_BIEN_THE` thì
    thắng mẫu của mã chuỗi."""
    t = _thiet_ke(tk)
    if t not in MAU_SO_DO_LUONG:
        raise SystemExit(f"thiết kế «{tk}» chưa có mẫu sơ đồ luồng")
    if not ghep_cap and t in MAU_SO_DO_LUONG_HAI_MAU:
        hop = (MAU_SO_DO_LUONG_HAI_MAU_HOI_CUU if hoi_cuu else MAU_SO_DO_LUONG_HAI_MAU)[t]
    else:
        hop = MAU_SO_DO_LUONG_HOI_CUU[t] if hoi_cuu and t in MAU_SO_DO_LUONG_HOI_CUU else MAU_SO_DO_LUONG[t]
    hop = MAU_SO_DO_LUONG_BIEN_THE.get(str(bien_the or ""), hop)
    if hoi_cuu:
        hop = MAU_SO_DO_LUONG_BIEN_THE_HOI_CUU.get(str(bien_the or ""), hop)
    return [{"buoc": b, "n": "", "loai": lo, "nhanh": nh, "ly_do": ly} for b, lo, nh, ly in hop]


def ghi_mau_so_do_luong(tk: str, dich: Path, hoi_cuu: bool = False, ghep_cap: bool = True,
                        bien_the: Optional[str] = None) -> Path:
    """Ghi mẫu CSV — KHÔNG ghi đè tệp đã có (có thể đang chứa số thật)."""
    if Path(dich).exists():
        raise SystemExit(f"{dich} đã có — không ghi đè (có thể đang chứa số thật)")
    import csv  # noqa: PLC0415
    import io  # noqa: PLC0415

    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=["buoc", "n", "loai", "nhanh", "ly_do"], lineterminator="\n")
    w.writeheader()
    w.writerows(mau_so_do_luong(tk, hoi_cuu, ghep_cap, bien_the))
    Path(dich).parent.mkdir(parents=True, exist_ok=True)
    tam = Path(str(dich) + ".tam")
    tam.write_text(b.getvalue(), encoding="utf-8", newline="\n")
    tam.replace(dich)
    return Path(dich)


def danh_muc(tk: str) -> Dict[str, Any]:
    d = DANH_MUC[_thiet_ke(tk)]

    def _dong(loai: str, ly_do: str = "") -> Dict[str, str]:
        cc, lenh, mo_ta = HINH[loai]
        return {"loai": loai, "mo_ta": mo_ta, "lenh": f"python3 tools/{cc} {lenh} --du-lieu … --ra …", "khi": ly_do}

    return {"thiet_ke": _thiet_ke(tk), "chuan": d["chuan"], "bat_buoc": [_dong(x) for x in d["bat_buoc"]],
            "khuyen_nghi": [_dong(x) for x in d["khuyen_nghi"]],
            "khi_phu_hop": [_dong(x, ly) for x, ly in d["khi_phu_hop"].items()]}


def kiem_thu_muc(thu_muc: Path, tk: str, ngon_ngu: Optional[str] = "vi") -> Dict[str, Any]:
    """Đọc mọi JSON số liệu trong thư mục: loại hình đã có, tệp PNG/PDF đi kèm, dpi, ngôn ngữ."""
    from PIL import Image  # noqa: PLC0415

    co: Dict[str, List[str]] = {}
    loi: List[str] = []
    for js in sorted(Path(thu_muc).glob("*.json")):
        try:
            d = json.loads(js.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        loai = d.get("loai") if isinstance(d, dict) else None
        if loai not in HINH:
            continue
        co.setdefault(loai, []).append(js.stem)
        png, pdf = js.with_suffix(".png"), js.with_suffix(".pdf")
        if not png.exists():
            loi.append(f"{js.stem}: thiếu PNG")
        else:
            with Image.open(png) as im:
                dpi = im.info.get("dpi")
            if not dpi or round(dpi[0]) < 300:
                loi.append(f"{js.stem}: PNG {round(dpi[0]) if dpi else '?'} dpi (< 300)")
        if not pdf.exists():
            loi.append(f"{js.stem}: thiếu PDF vector")
        nn = d.get("ngon_ngu")
        if ngon_ngu and nn and nn != ngon_ngu:
            loi.append(f"{js.stem}: ngôn ngữ hình «{nn}» khác tài liệu «{ngon_ngu}»")
    dm = DANH_MUC[_thiet_ke(tk)]
    thieu = [x for x in dm["bat_buoc"] if x not in co]
    return {"thiet_ke": _thiet_ke(tk), "da_co": co, "thieu_bat_buoc": thieu,
            "chua_co_khuyen_nghi": [x for x in dm["khuyen_nghi"] if x not in co], "loi_tep": loi,
            "dat": not thieu and not loi}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lenh", choices=("danh-muc", "kiem", "mau-so-do-luong"))
    ap.add_argument("--thiet-ke")
    ap.add_argument("--thu-muc", type=Path)
    ap.add_argument("--ra", type=Path,
                    help="mau-so-do-luong: tệp CSV ghi mẫu (thường exports/<mã>/SO_DO_LUONG_<mã>.csv)")
    ap.add_argument("--hoi-cuu", action="store_true",
                    help="mau-so-do-luong: khuôn hồ sơ có sẵn — khung mẫu → tiêu chuẩn lựa chọn → loại trừ → phân tích")
    ap.add_argument("--bien-the", default="",
                    help="mau-so-do-luong: mã biến thể có mẫu riêng (crossover — hộp theo trình tự và giai đoạn)")
    ap.add_argument("--hai-mau", action="store_true",
                    help="mau-so-do-luong (truoc_sau): hai mẫu độc lập ở hai thời kỳ — mỗi thời kỳ một nhánh")
    ap.add_argument("--ngon-ngu", default="vi")
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 3 if exc.code else 0
    try:
        if a.lenh == "danh-muc":
            ds = [a.thiet_ke] if a.thiet_ke else list(DANH_MUC)
            kq = [danh_muc(t) for t in ds]
            if a.json:
                print(json.dumps(kq, ensure_ascii=False, indent=1))
                return 0
            for d in kq:
                print(f"\n■ {d['thiet_ke']} — {d['chuan']}")
                for nhom, ten in (("bat_buoc", "BẮT BUỘC"), ("khuyen_nghi", "KHUYẾN NGHỊ"),
                                  ("khi_phu_hop", "KHI PHÙ HỢP")):
                    for x in d[nhom]:
                        print(f"  [{ten}] {x['mo_ta']}{(' — khi ' + x['khi']) if x['khi'] else ''}\n      {x['lenh']}")
            print("\nCần bác sĩ kiểm chứng.")
            return 0
        if a.lenh == "mau-so-do-luong":
            if not (a.thiet_ke and a.ra):
                print("❌ mau-so-do-luong cần --thiet-ke và --ra")
                return 3
            p = ghi_mau_so_do_luong(a.thiet_ke, a.ra, a.hoi_cuu, ghep_cap=not a.hai_mau, bien_the=a.bien_the or None)
            print(f"✅ mẫu sơ đồ luồng {_thiet_ke(a.thiet_ke)} → {p}\n   Điền cột n bằng số THẬT từ sổ sàng lọc; G6 "
                  "tự vẽ, tự kiểm số học và đối chiếu n phân tích. Cần bác sĩ kiểm chứng.")
            return 0
        if not (a.thu_muc and a.thiet_ke):
            print("❌ kiem cần --thu-muc và --thiet-ke")
            return 3
        if not a.thu_muc.is_dir():
            print(f"❌ không có thư mục {a.thu_muc}")
            return 3
        kq = kiem_thu_muc(a.thu_muc, a.thiet_ke, a.ngon_ngu)
    except SystemExit as exc:
        print(exc)
        return 3
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        print(f"{'✅' if kq['dat'] else '❌'} {kq['thiet_ke']}: có {len(kq['da_co'])} loại hình")
        for x in kq["thieu_bat_buoc"]:
            cc, lenh, mo_ta = HINH[x]
            print(f"   thiếu BẮT BUỘC: {mo_ta} → python3 tools/{cc} {lenh} …")
        for x in kq["chua_co_khuyen_nghi"]:
            print(f"   chưa có (khuyến nghị): {HINH[x][2]}")
        for x in kq["loi_tep"]:
            print(f"   tệp: {x}")
    return 0 if kq["dat"] else 1


if __name__ == "__main__":
    sys.exit(main())
