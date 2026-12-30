#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""chay_sap_g6.py — CHẠY TRỌN SAP bằng MỘT lệnh: mọi phân tích SAP đã khoá (chính · phụ · nhóm con · độ nhạy) theo
một ĐẶC TẢ MÁY ĐỌC, mỗi phân tích qua đúng run_stats_analysis.py (+ kiểm chéo SPSS/R tuỳ chọn), rồi một CHỈ MỤC kết quả.

Vì sao có tệp này (14/11/2026, soát chuỗi SPSS/R theo yêu cầu bác sĩ — «F3 Chạy trọn SAP một lệnh»): SAP thật cam kết
nhiều phân tích (C1a: tỷ lệ mục tiêu 1, mô hình thứ tự chính, logistic nhị phân, loại phiếu có hỗ trợ ghi…; BTM: tỷ lệ
kết cục chính, 3 kết cục phụ, nhóm con, Poisson PR, 9 độ nhạy) nhưng run_stats_analysis chạy MỘT đặc tả mỗi lần, gõ tay
từng bộ tham số — dễ sót, dễ lệch SAP, không có chỗ nào cho biết đã chạy hết chưa.

Đặc tả: `exports/<mã>/G6_DAC_TA_SAP.json`
  {
    "nguon_sap": "G4_A5_SAP_FINAL_<mã>.md",
    "sha256_sap": "<SHA-256 của SAP lúc soạn đặc tả>",
    "phan_tich": [
      {"id": "MT2_chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "…",
       "tham_so": {"outcome": "g1", "group": "thoigian_cho", "covariates": ["tuoi", "khunggio_kham"],
                   "hiep_bien_phan_loai": ["khunggio_kham"], "outcome_type": "ordinal", "don_vi_phoi_nhiem": 15,
                   "cot_cum": "ma_ban_kham", "loc": "PhieuHopLe == 1"}},
      {"id": "DN_spline", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "…", "chua_tu_dong": "lý do"}
    ],
    "nguoi_duyet": "<VAI>:<tham chiếu>:<YYYY-MM-DD>:<dấu đặc tả 12 hex>"
  }
  • vai ∈ chinh (đúng MỘT, chạy với gate G6 — tệp G6_analysis_summary.json chính thức) · phu · nhom_con · do_nhay ·
    mo_ta; phân tích khác chạy với gate G6_<id> (tệp riêng, không ghi đè nhau).
  • `chua_tu_dong` = phân tích SAP cam kết mà hệ CHƯA có công cụ — liệt kê rõ trong chỉ mục, không bỏ im. Từ 22/11/2026
    mọi loại từng ghi «chờ làm tay» (spline RCS, partial PO, Firth, hệ số chặn ngẫu nhiên, trọng số hậu phân tầng,
    gộp mức, điểm ảnh hưởng, trung gian, bảng chéo, chuỗi khâu, đáp ứng, đặc tính đo lường…) đã có đường máy:
    `tham_so.loai_bo_sung` + `tham_so.cau_hinh` ⇒ phan_tich_sap_bo_sung.py (cấu hình kiểm bằng chính mô-đun đó).
  • `tham_so.bien_thua` = {bien, toi_thieu}: quy tắc bỏ biến thưa định trước của SAP — đếm trên quần thể phân tích
    trước khi gọi run_stats_analysis, biến có một nhóm dưới ngưỡng bị bỏ khỏi covariates; quyết định ghi vào chỉ mục.
  • `sha256_sap` khác SAP hiện tại ⇒ đặc tả CŨ (SAP đã sửa đổi) — từ chối chạy.
  • nguoi_duyet do THỐNG KÊ VIÊN/PI ghi kèm dấu đặc tả (lệnh `kiem` in ra) — agent soạn đặc tả, KHÔNG ghi cột duyệt;
    sửa đặc tả sau khi duyệt ⇒ hết hiệu lực. Chưa duyệt ⇒ từ chối chạy (đề tài synthetic_test: cảnh báo).

Lệnh
  kiem    --study <mã> [--json]                         đặc tả hợp lệ? dấu, trạng thái duyệt, SAP còn khớp?
  chay    --study <mã> [--chi id1,id2] [--kiem-cheo] [--khong-ve]
                                                        chạy lần lượt (dữ liệu ĐÃ KHOÁ G5 — kiểm bằng hàm của cổng);
                                                        cuối lượt tự sinh biểu đồ (hinh_g6.py) trừ khi --khong-ve
  ket-qua --study <mã> [--json]                         chỉ mục G6_SAP_ket_qua.json
  duyet   --study <mã> --vai PI|THONG_KE_VIEN --tham-chieu <mã> [--ap-dung]
                                                        THỐNG KÊ VIÊN/PI tự ghi duyệt (chạy khô mặc định)
Không bao giờ truyền cờ ghi đè cổng (--i-confirm-*). Mã thoát: 0 đạt · 1 có phân tích lỗi/lệch · 2 không đo được ·
3 từ chối (đặc tả sai/cũ/chưa duyệt, dữ liệu chưa khoá). Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import bien_phai_sinh as BPS  # noqa: E402
import gan_theo_loai_bien as GTL  # noqa: E402 — gán dữ liệu thiếu theo loại biến
import gia_dinh_mo_hinh as GD  # noqa: E402 — G6-AUTO-15: chẩn đoán giả định mô hình chính theo SAP §5
import hop_dong_sap as HD  # noqa: E402 — hợp đồng SAP máy đọc: `kiem` đọc HỢP ĐỒNG, không dò chữ SAP
import nhom_nhieu_muc as NM  # noqa: E402 — biến mã số nhiều mức phải khai là phân loại hay là số
import so_sanh_phan_nhom as SPN  # noqa: E402 — so sánh ước lượng giữa các phân nhóm theo SAP §7
from dien_giai_ket_qua import ten_ty_so  # noqa: E402 — tỷ số của Poisson vững tên RR hay PR do bộ máy ghi

TEP_DAC_TA = "G6_DAC_TA_SAP.json"
TEP_KQ_JSON, TEP_KQ_MD = "G6_SAP_ket_qua.json", "G6_SAP_ket_qua.md"
THU_MUC_NHAT_KY = "G6_SAP_nhat_ky"
VAI = ("chinh", "phu", "nhom_con", "do_nhay", "mo_ta")
CAN_KIEM = "Cần bác sĩ kiểm chứng."
THOI_HAN = 7200
# tham số đặc tả ⇒ cờ run_stats_analysis.py (kiểu: s = tên/chuỗi, ds = danh sách tên, so = số, nguyen = số nguyên,
# ds_so = danh sách số dương)
THAM_SO = {
    "outcome": ("--outcome", "s"),
    "group": ("--group", "s"),
    "covariates": ("--covariates", "ds"),
    # 10/12/2026 (YC-06, tổng quan ô): cột 0/1 thành viên của từng tổng quan ⇒ ma trận trích dẫn + CCA (gộp)
    "cot_tong_quan": ("--cot-tong-quan", "ds"),
    "hiep_bien_phan_loai": ("--hiep-bien-phan-loai", "ds"),
    "outcome_type": ("--outcome-type", "s"),
    # 23/12/2026: biến nhóm từ ba mức phải khai phan_loai (biến giả, từng cặp + kiểm định chung) | xu_huong (một hệ số
    # theo mã, SAP phải viết xu hướng tuyến tính) | đơn vị phơi nhiễm; hiệp biến mã số giữ dạng số khai ở hiep_bien_so
    # (`chay` tự thêm biến từ điển hoặc SAP nói là số). Không khai ⇒ `kiem` LỖI (nhom_nhieu_muc.kiem_dac_ta).
    "kieu_nhom": ("--kieu-nhom", "kieu_nhom"),
    "hiep_bien_so": ("--hiep-bien-so", "ds"),
    "don_vi_phoi_nhiem": ("--don-vi-phoi-nhiem", "so"),
    "cot_cum": ("--cot-cum", "s"),
    "ty_le": ("--ty-le", "ds_rieng"),
    "nguong_ty_le": ("--nguong-ty-le", "so"),
    "vars": ("--vars", "ds"),
    "time": ("--time", "s"),
    "event": ("--event", "s"),
    "n_imputations": ("--n-imputations", "nguyen"),
    # 24/11/2026: hạt giống của bộ gán đa trị (BoGanPMM) — SAP khai «Random seed» thì đặc tả ghi đúng số đó để chạy lại
    # cho cùng kết quả trên mọi máy. 30/11/2026: vắng ⇒ `chay` điền hạt giống SAP §10 (ap_hat_giong_sap); khai khác
    # SAP ⇒ `kiem` LỖI; SAP chưa chốt hạt giống ⇒ HAT_GIONG_MI của engine (ghi trong đầu ra).
    "hat_giong": ("--hat-giong", "nguyen"),
    "loc": ("--loc", "bt"),
    # 23/11/2026 (G7 phát hiện G6 lệch SAP — thử nghiệm không kém hơn): phương pháp KTC hiệu số nguy cơ ĐÚNG như SAP §4
    # khai (newcombe | wald). `kiem` từ chối đặc tả lệch SAP và SAP khai phương pháp G6 chưa tính (không tự lùi Wald).
    "kc_hieu_so": ("--kc-hieu-so", "kc_hieu_so"),
    # 23/11/2026 (G7 phát hiện ở rct_cum — tổn hại 2 biến cố, rào EPV chặn logistic, bảng bản thảo trống): phương pháp
    # biến cố hiếm SAP §5 khai; engine chạy nó khi rào EPV chặn. `kiem` đòi mọi phân tích có kết cục khai đúng phương
    # pháp SAP (mo_ta_chinh_xac | firth — engine tự chạy cả hai từ 23/11/2026; Firth không kết hợp được cột cụm).
    "bien_co_hiem": ("--bien-co-hiem", "bien_co_hiem"),
    # 07/12/2026: cách xử lý vi phạm giả định SAP §5 «Giả định» ĐỊNH TRƯỚC mà bộ máy chạy qua cờ (danh sách mã thuộc
    # gia_dinh_mo_hinh.XU_LY_QUA_CO — partial_po, cox_thoi_gian). `kiem` đối chiếu hai chiều với hợp đồng SAP
    # (kiem_xu_ly_gia_dinh_sap).
    "xu_ly_gia_dinh": ("--xu-ly-gia-dinh", "xu_ly_gd"),
    # 26/12/2026: số lần lặp bootstrap cho KTC của tỷ số chênh theo từng ngưỡng (chỉ đi cùng mã or_tung_nguong)
    "so_lap_nguong": ("--so-lap-nguong", "nguyen"),
    # 07/12/2026: τ của RMST khi SAP định trước (đơn vị của cột thời gian); vắng ⇒ quy tắc mặc định survRM2, ghi nguồn τ
    "rmst_tau": ("--rmst-tau", "so"),
    # 23/12/2026 (đối chứng dữ liệu công khai: bài PROSPECT, bài polyphenol): cách tính SAP §4 ĐỊNH TRƯỚC — trùng thời
    # điểm của Cox (efron mặc định | breslow), mô hình Cox chung cho biến nhóm từ ba mức (chung), trọng số phân tích gộp
    # (nghich_dao mặc định | mantel_haenszel kiểu RevMan; 24/12/2026: reml | reml_hk | dl_hk — τ² REML, KTC
    # Hartung–Knapp). Danh mục ở hop_dong_sap.CACH_TINH; `kiem` đối chiếu HAI CHIỀU với hợp đồng SAP
    # (kiem_cach_tinh_sap) nên không đổi được sau khi thấy kết quả.
    "trung_thoi_diem": ("--trung-thoi-diem", "cach_tinh"),
    "cox_nhieu_nhanh": ("--cox-nhieu-nhanh", "cach_tinh"),
    "cach_gop": ("--cach-gop", "cach_tinh"),
    # 23/11/2026 (bệnh–chứng ghép cặp CÁ THỂ): cột MÃ BỘ GHÉP ⇒ engine chạy hồi quy logistic có điều kiện theo bộ ghép.
    # `kiem`: SAP §4 họ «logistic có điều kiện» ⇒ phân tích cùng kết cục chính phải khai; SAP không khai họ đó mà đặc
    # tả khai ⇒ LỖI (lượt chạy sẽ lệch họ SAP).
    "bo_ghep": ("--bo-ghep", "s"),
    # 23/11/2026: biến DÙNG ĐỂ GHÉP (vai trò bien_ghep của ma trận G3) — vào mô hình gán đa trị cùng ca/chứng (Seaman &
    # Keogh 2015); `kiem` đòi khi phân tích khai bo_ghep
    "bien_ghep": ("--bien-ghep", "ds"),
    # 22/12/2026 (đối chiếu từng phân tích BTM với SAP): biến SAP §6 đưa vào mô hình GÁN đa trị ngoài biến của mô hình
    # phân tích, và quy tắc cụm định trước của SAP §5 (ít cụm ⇒ sai số cấp người bệnh; người thiếu mã là một cụm
    # riêng). Trước đó cả hai chỉ nằm trong lời mô tả, không công cụ nào thực hiện. `kiem` đối chiếu hai chiều với SAP
    # (kiem_bien_gan_sap, kiem_cum_sap).
    "bien_phu_tro_gan": ("--bien-phu-tro-gan", "ds"),
    # 23/12/2026 (đọc sản phẩm thử nghiệm giả lập): biến «đã tới lần đo» — cột nguồn có nhánh theo biến này là THIẾU do
    # mất theo dõi, phải gán. `kiem` đòi khai khi kết cục chính (được gán) mang cùng nhánh (can_mat_theo_doi)
    "mat_theo_doi": ("--mat-theo-doi", "ds"),
    "quy_tac_cum": ("--quy-tac-cum", "quy_tac_cum"),
    # 23/12/2026 (BTM — bác sĩ duyệt sáu điểm của lượt rà thống kê): biến phụ trợ của mô hình gán là biến PHÂN LOẠI;
    # số bộ gán m tăng theo tỷ lệ người thiếu; dịch giá trị gán (độ nhạy MNAR); mẫu số nhỏ chỉ báo n/N hoặc chỉ diễn
    # giải mô tả. `kiem` đối chiếu từng quy tắc với câu chữ SAP.
    "bien_phu_tro_phan_loai": ("--bien-phu-tro-phan-loai", "ds"),
    "n_imputations_theo_thieu": ("--n-imputations-theo-thieu", "bat_tat"),
    "dich_mnar": ("--dich-mnar", "dich_mnar"),
    # 29/12/2026: cách gán SAP §6 định trước — theo_loai_bien (hai mức ⇒ logistic, định danh từ ba mức ⇒ đa danh, còn
    # lại ⇒ so khớp trung bình dự đoán; lượt chính bằng mice của R, Python gán lại để so) | pmm (mọi biến so khớp, như
    # khi không khai). `kiem` đối chiếu hai chiều với câu của SAP (kiem_cach_gan_sap)
    "cach_gan": ("--cach-gan", "cach_gan"),
    "mau_so_toi_thieu": ("--mau-so-toi-thieu", "nguyen"),
    "mau_so_mo_ta": ("--mau-so-mo-ta", "nguyen"),
    # Bảng 1 chọn trung bình ± SD hay trung vị theo ĐỘ LỆCH khi SAP định vậy (mặc định của engine là kiểm định chuẩn)
    "nguong_do_lech": ("--nguong-do-lech", "so"),
    # 16/11/2026 (giả lập 8 thiết kế): phân tích ĐẶC THÙ — chẩn đoán · dự báo · tổng quan–gộp · định tính — chạy bằng
    # phan_tich_thiet_ke_dac_thu.py (run_stats_analysis chưa có đường); cùng nhật ký/tóm tắt/kiểm chéo SPSS–R.
    "loai_dac_thu": ("--loai", "loai"),
    "tham_chieu": ("--tham-chieu", "s"),
    "chi_so": ("--chi-so", "s"),
    "nguong": ("--nguong", "so"),
    "nhan_nghien_cuu": ("--nhan-nghien-cuu", "s"),
    "su_kien_can_thiep": ("--su-kien-can-thiep", "s"),
    "n_can_thiep": ("--n-can-thiep", "s"),
    "su_kien_chung": ("--su-kien-chung", "s"),
    "n_chung": ("--n-chung", "s"),
    # 22/11/2026 (PRISMA 2020 mục 20c): phân nhóm tiền định của SAP §7 — gộp riêng từng nhóm + Q giữa nhóm
    "phan_nhom": ("--phan-nhom", "s"),
    "mo_hinh": ("--mo-hinh", "s"),  # gộp: ngau_nhien | co_dinh (độ nhạy hiệu ứng cố định)
    # 22/11/2026 (việc B): dự báo — số lần bootstrap hiệu chỉnh lạc quan của SAP §9
    "bootstrap": ("--bootstrap", "nguyen"),
    # 24/12/2026: dự báo — dải ngưỡng xác suất của đường cong quyết định (SAP §4) và yếu tố liên tục kiểm quan hệ tuyến
    # tính với logit bằng spline bốn nút (SAP §5)
    "nguong_quyet_dinh": ("--nguong-quyet-dinh", "ds_nguong"),
    "kiem_phi_tuyen": ("--kiem-phi-tuyen", "ds"),
    # 25/12/2026: dự báo — phân nhóm định trước (SAP §7) để báo hiệu năng của CÙNG mô hình ở từng mức, không khớp lại
    "hieu_nang_theo": ("--hieu-nang-theo", "ds"),
    "chu_de": ("--chu-de", "s"),
    "chu_de_nguoi_2": ("--chu-de-nguoi-2", "s"),  # định tính: người mã hoá thứ hai ⇒ kappa Cohen
    # 22/11/2026: định tính — kiểm BẰNG CHỨNG THỦ TỤC của tiêu chí độ tin cậy (credibility · dependability ·
    # transferability) theo khuôn tools/bang_chung_dinh_tinh.py; kết quả DA_KIEM hoặc THIEU_BANG_CHUNG
    "bang_chung": (None, "bang_chung"),
    # 16/11/2026 (biến thể khó): đánh giá chi phí–hiệu quả đi kèm thử nghiệm — CHEERS 2022
    "nhom": ("--nhom", "s"),
    "chi_phi": ("--chi-phi", "s"),
    "hieu_qua": ("--hieu-qua", "s"),
    "nguong_wtp": ("--nguong-wtp", "so"),
    # 04/12/2026: chuỗi thời gian ngắt quãng — cột thời điểm (số, cách đều) + cột 0/1 giai đoạn sau can thiệp; kết cục
    # là `outcome` (giá trị tổng hợp mỗi thời điểm). Hồi quy phân đoạn REML-AR(1)-Satterthwaite (Turner 2021).
    "thoi_diem": ("--thoi-diem", "s"),
    "sau_can_thiep": ("--sau-can-thiep", "s"),
    # 05/12/2026 (M7): trước–sau GHÉP CẶP không nhóm chứng — cột đo lần trước + cột đo lần sau của CÙNG người (một dòng
    # mỗi người); kieu_ket_cuc lien_tuc (t ghép cặp, mặc định) | nhi_phan 0/1 (McNemar + KTC Newcombe).
    "truoc": ("--truoc", "s"),
    "sau": ("--sau", "s"),
    "kieu_ket_cuc": ("--kieu-ket-cuc", "s"),
    # 06/12/2026 (M1): ĐO LẶP dạng dài — cột mã người (+ `outcome`, `thoi_diem`, tuỳ chọn `nhom` 0/1 hằng theo người);
    # mo_hinh_do_lap lmm (mô hình hỗn hợp hệ số chặn ngẫu nhiên, mặc định) | gee (trao đổi được, sai số chuẩn vững).
    "ma_nguoi": ("--ma-nguoi", "s"),
    "mo_hinh_do_lap": ("--mo-hinh-do-lap", "s"),
    # 06/12/2026 (trọn vòng rct_do_lap): đo lặp dạng RỘNG — cột từng lần đo theo lịch + thời điểm của từng cột (≥ 0,
    # tăng ngặt); `outcome`/`thoi_diem` khi đó là TÊN cột của bảng dài bộ máy dựng ra (không có trong dữ liệu khoá).
    "cot_lan_do": ("--cot-lan-do", "ds"),
    "moc_lan_do": ("--moc-lan-do", "ds_moc"),
    # 06/12/2026 (M2): NGUY CƠ CẠNH TRANH — cột thời gian theo dõi (> 0) + cột mã sự kiện 0 kiểm duyệt · 1 biến cố quan
    # tâm · 2 biến cố cạnh tranh (+ `nhom` 0/1, tuỳ chọn `covariates`); moc_cif = các mốc thời gian SAP định trước cho
    # tỷ lệ mắc tích luỹ. Fine–Gray + Cox theo nguyên nhân + Aalen–Johansen (`mo_hinh_canh_tranh.py`).
    "thoi_gian": ("--thoi-gian", "s"),
    "su_kien": ("--su-kien", "s"),
    "moc_cif": ("--moc-cif", "ds_so"),
    # 17/12/2026 (loại 8/23 — biến thể case_cohort): CA–THUẦN TẬP — một dòng mỗi người của mẫu ca–thuần tập: `thoi_gian`
    # (> 0) + cột biến cố 0/1 + cột cờ tiểu thuần tập 0/1 + `nhom` 0/1 (+ tuỳ chọn `covariates`), số người của thuần tập
    # nguồn (mẫu số tỷ lệ chọn) và cách đặt trọng số của phân tích chính prentice | barlow (SAP §4) — Cox có trọng số,
    # sai số chuẩn vững theo người (`mo_hinh_ca_thuan_tap.py`).
    "bien_co": ("--bien-co", "s"),
    "tieu_thuan_tap": ("--tieu-thuan-tap", "s"),
    "n_thuan_tap": ("--n-thuan-tap", "nguyen"),
    "phuong_phap_chinh": ("--phuong-phap-chinh", "s"),
    # 17/12/2026 (loại 10/23 — biến thể self_controlled_case_series): CHUỖI CA TỰ ĐỐI CHỨNG — một dòng mỗi ca: cột độ
    # dài giai đoạn quan sát (ngày) + cột ngày biến cố (`bien_co`) + cột ngày bắt đầu phơi nhiễm; cửa sổ nguy cơ ngày
    # cua_so_dau…cua_so_cuoi sau phơi nhiễm (0 = ngày bắt đầu), tuỳ chọn cửa sổ trước phơi nhiễm — Poisson có điều kiện
    # theo người (`mo_hinh_sccs.py`).
    "quan_sat": ("--quan-sat", "s"),
    "phoi_nhiem": ("--phoi-nhiem", "s"),
    "cua_so_dau": ("--cua-so-dau", "nguyen"),
    "cua_so_cuoi": ("--cua-so-cuoi", "nguyen"),
    "cua_so_truoc": ("--cua-so-truoc", "nguyen"),
    # 17/12/2026 (loại 11/23 — biến thể ecological): NGHIÊN CỨU SINH THÁI — một dòng mỗi khu vực: `outcome` (số ca quan
    # sát) + cột số ca KỲ VỌNG (chuẩn hoá gián tiếp, offset log) + `phoi_nhiem` (mức phơi nhiễm của khu vực) + Δ (đơn vị
    # chênh phơi nhiễm của tỷ số tỷ suất, SAP §4/G1), tuỳ chọn `covariates` cấp khu vực — nhị thức âm theo khu vực
    # (`mo_hinh_sinh_thai.py`).
    "ky_vong": ("--ky-vong", "s"),
    "delta": ("--delta", "so"),
    # 17/12/2026 (loại 12/23 — biến thể genetic_association): LIÊN QUAN DI TRUYỀN — một dòng mỗi người:
    # `nhom` (0 chứng / 1 ca) + cột KIỂU GEN (số bản sao alen thứ yếu 0/1/2), tuỳ chọn `covariates` (tuổi,
    # giới, thành phần chính của phân tầng quần thể) — logistic cộng tính
    # (`mo_hinh_lien_quan_di_truyen.py`).
    "kieu_gen": ("--kieu-gen", "s"),
    # 17/12/2026 (loại 13/23 — biến thể factorial_rct): THỬ NGHIỆM GIAI THỪA 2 × 2 — một dòng mỗi người: `outcome`
    # (kết cục liên tục) + hai cột YẾU TỐ 0/1, tuỳ chọn `covariates` (giá trị nền — ANCOVA) — hồi quy tuyến tính theo
    # hai yếu tố (`mo_hinh_giai_thua.py`).
    "yeu_to_a": ("--yeu-to-a", "s"),
    "yeu_to_b": ("--yeu-to-b", "s"),
    # 06/12/2026 (M3): ĐIỂM XU HƯỚNG (IPTW) — `outcome` + `nhom` 0/1 + `covariates` (bắt buộc, mô hình điểm xu hướng);
    # uoc_luong ATE (mặc định) | ATT; kieu_ket_cuc lien_tuc | nhi_phan (`mo_hinh_diem_xu_huong.py`).
    "uoc_luong": ("--uoc-luong", "s"),
    # 06/12/2026 (M4): NHỊ THỨC ÂM cho kết cục ĐẾM — `outcome` (số biến cố nguyên ≥ 0) + `nhom` 0/1, tuỳ chọn
    # `covariates` và cột thời gian phơi nhiễm/theo dõi (> 0, vào mô hình qua offset log) — `mo_hinh_nhi_thuc_am.py`.
    "thoi_gian_phoi_nhiem": ("--thoi-gian-phoi-nhiem", "s"),
    # 06/12/2026 (M5): ĐỒNG THUẬN hai phương pháp đo — cột phương pháp A + cột phương pháp B (hiệu = A − B), tuỳ chọn
    # ngưỡng chấp nhận lâm sàng Δ (SAP định trước) — Bland–Altman + ICC(A,1) (`mo_hinh_dong_thuan.py`).
    "phuong_phap_a": ("--phuong-phap-a", "s"),
    "phuong_phap_b": ("--phuong-phap-b", "s"),
    "nguong_lam_sang": ("--nguong-lam-sang", "so"),
    # 08/12/2026 (việc 3 — biến thể single_arm): THỬ NGHIỆM MỘT NHÁNH — `outcome` đáp ứng 0/1 + p0 (tỷ lệ không chấp
    # nhận, SAP định trước); thiết kế hai giai đoạn Simon khai đủ n1/r1/n_ke_hoach/r + cột giai đoạn 1/2. Một giai
    # đoạn: nhị thức chính xác + Clopper–Pearson; hai giai đoạn: suy luận theo thứ tự giai đoạn (Koyama & Chen 2008,
    # PMID 17960777) — `mo_hinh_mot_nhanh.py`.
    "p0": ("--p0", "ty_le_mo"),
    "giai_doan": ("--giai-doan", "s"),
    "n1": ("--n1", "nguyen"),
    "r1": ("--r1", "nguyen"),
    "n_ke_hoach": ("--n-ke-hoach", "nguyen"),
    "r": ("--r-tong", "nguyen"),
    # 10/12/2026 (YC-06 — biến thể mendelian_randomization): NGẪU NHIÊN MENDEL HAI MẪU — mỗi dòng một SNP: mã SNP, β/SE
    # SNP–phơi nhiễm, β/SE SNP–kết cục (alen đã hài hoà), tuỳ chọn tần số alen hiệu ứng và số lần bootstrap trung vị có
    # trọng số (hạt giống = SAP §10) — `mo_hinh_mr.py`.
    "snp": ("--snp", "s"),
    "beta_x": ("--beta-x", "s"),
    "se_x": ("--se-x", "s"),
    "beta_y": ("--beta-y", "s"),
    "se_y": ("--se-y", "s"),
    "eaf": ("--eaf", "s"),
    "so_lan_bootstrap": ("--so-lan-bootstrap", "nguyen"),
    # 11/12/2026 (YC-06 — biến thể scoping_review): BẢN ĐỒ CHỨNG CỨ — mỗi dòng một NGUỒN: cột mã nhóm biểu đồ hoá
    # (đếm + tỷ lệ + KTC Wilson), tuỳ chọn cột chéo (bảng chéo + ô trống = khoảng trống chứng cứ) và cột nhãn nguồn
    # (bảng đặc điểm từng nguồn) — `mo_hinh_ban_do.py`; KHÔNG gộp hiệu ứng, KHÔNG kiểm định.
    "cot": ("--cot", "s"),
    "cot_cheo": ("--cot-cheo", "s"),
    "nhan_nguon": ("--nhan-nguon", "s"),
    # 11/12/2026 (YC-06 — biến thể n_of_1): LOẠT THỬ NGHIỆM N-of-1 — mỗi dòng một NGƯỜI: các cột hiệu B − A theo thứ tự
    # chu kỳ (trường calc) + tuỳ chọn cột mã người; ước lượng từng người (CENT 17a) và gộp (t một mẫu trên trung bình
    # từng người — Jiang 2025) — `mo_hinh_n_cua_1.py`.
    "cot_chu_ky": ("--cot-chu-ky", "ds"),
    "nhan_nguoi": ("--nhan-nguoi", "s"),
    # 16/12/2026 (loại 3/23 — biến thể case_report): BÁO CÁO CA — MỘT dòng: cột chỉ số chính theo thứ tự mốc của dòng
    # thời gian + ngày của từng mốc (số ngày từ lần khám đầu, tăng ngặt — khai ở G1) + tuỳ chọn cột chỉ số phụ (danh
    # sách phẳng, mỗi chỉ số đủ một cột mỗi mốc); mô tả diễn tiến, không KTC/kiểm định — `mo_hinh_mo_ta_ca.py`.
    "cot_moc": ("--cot-moc", "ds"),
    "ngay_moc": ("--ngay-moc", "ds_moc"),
    "cot_phu": ("--cot-phu", "ds"),
    # 16/12/2026 (loại 4/23 — biến thể consensus_delphi): ĐỒNG THUẬN DELPHI — mỗi dòng một thành viên hội đồng: cột
    # điểm 1–9 của từng mục ở từng vòng (danh sách phẳng theo mục rồi vòng: m1_v1, m1_v2, …, m2_v1, …; ô trống = không
    # phản hồi vòng đó), số vòng, ngưỡng đồng thuận định trước (tỷ lệ trong (0,5; 1]) và số chuyên gia được mời (mẫu số
    # phần trăm phản hồi — ACCORD mục R3) — `mo_hinh_delphi.py`.
    "cot_muc": ("--cot-muc", "ds"),
    "so_vong": ("--so-vong", "nguyen"),
    "nguong_dong_thuan": ("--nguong-dong-thuan", "so"),
    "n_moi": ("--n-moi", "nguyen"),
    # 11/12/2026 (YC-06 — biến thể network_meta_analysis): GỘP MẠNG LƯỚI — mỗi dòng một nghiên cứu hai nhánh: hai cột
    # tên can thiệp, cột hiệu ứng (thang cộng được) và sai số chuẩn; tên can thiệp tham chiếu + hướng tốt là GIÁ TRỊ
    # (SAP khai) — `mo_hinh_gop_mang_luoi.py`.
    "can_thiep_1": ("--can-thiep-1", "s"),
    "can_thiep_2": ("--can-thiep-2", "s"),
    "hieu_ung": ("--hieu-ung", "s"),
    "sai_so": ("--sai-so", "s"),
    # 11/12/2026: bốn cột số người/số biến cố từng nhánh (khai đủ bốn hoặc không cột nào) — chỉ để trình bày bảng từng
    # nghiên cứu (PRISMA 2020 mục 19a) và số người theo so sánh (PRISMA-NMA S4), không vào mô hình
    "so_nguoi_1": ("--so-nguoi-1", "s"),
    "so_nguoi_2": ("--so-nguoi-2", "s"),
    "bien_co_1": ("--bien-co-1", "s"),
    "bien_co_2": ("--bien-co-2", "s"),
    # tên can thiệp tham chiếu là GIÁ TRỊ trong dữ liệu («Giả dược», «GLP-1 RA» — có dấu, khoảng trắng, gạch nối) ⇒ kiểu
    # «gia_tri», không phải tên cột; hướng tốt và thang hiệu ứng là liệt kê của bộ máy (HUONG, THANG)
    "can_thiep_tham_chieu": ("--can-thiep-tham-chieu", "gia_tri"),
    "huong_tot": ("--huong-tot", "liet_ke_nma"),
    "thang_hieu_ung": ("--thang-hieu-ung", "liet_ke_nma"),
    # tên thước đo (HR/OR/RR trên thang log, MD/SMD/RD trên thang cộng) — chỉ trình bày; bộ máy kiểm khớp thang
    "ten_hieu_ung": ("--ten-hieu-ung", "liet_ke_nma"),
    # 21/11/2026 (khoảng trống hệ nghiên cứu — C1a đề cương 4.5.3): giá trị cấu trúc bộ câu hỏi, EFA nửa 1 + CFA nửa
    # 2, chạy bằng phan_tich_nhan_to_r.py (R psych/lavaan; phương pháp đọc từ SAP đã khoá).
    "phan_tich_nhan_to": ("--phan-tich-nhan-to", "nhan_to"),
    "tang": ("--tang", "ds"),
    "thieu": ("--thieu", "thieu"),
    # 22/11/2026 (bác sĩ: «việc máy làm được thì làm trọn»): phân tích SAP trước đây «chờ làm tay» — bảng chéo, chuỗi
    # khâu, KTC hiệu chỉnh quần thể hữu hạn, đáp ứng, đặc tính đo lường, biến thể mô hình thứ tự (spline, phân vị,
    # tương tác, gộp mức, điểm ảnh hưởng, yếu tố riêng), tỷ số chênh tương xứng một phần, hệ số chặn ngẫu nhiên, Firth,
    # trọng số hậu phân tầng, trung gian — chạy bằng phan_tich_sap_bo_sung.py (cấu hình JSON kiểm bằng chính mô-đun đó).
    "loai_bo_sung": ("--loai", "bo_sung"),
    "cau_hinh": ("--cau-hinh", "cau_hinh"),
    # Quy tắc BỎ BIẾN THƯA định trước của SAP (vd C1a §5: `co_hen_gio`, `uu_tien_kham` bỏ khỏi mô hình nếu một nhóm
    # dưới 20 phiếu hợp lệ) — áp TRƯỚC khi gọi run_stats_analysis, chỉ dựa trên phân bố của chính biến; không thành cờ.
    "bien_thua": (None, "bien_thua"),
    # 23/11/2026 (bác sĩ: «PLS-SEM tốt nhất, tương tự SPSS/R»): PLS-SEM chạy bằng pls_sem.py (R seminr chính + cSEM kiểm
    # chéo); MÔ HÌNH (cấu trúc, chỉ báo, đường dẫn, PLSpredict) đọc từ SAP §4 — đặc tả chỉ khai loại + số mẫu bootstrap
    # để `kiem` đối chiếu SAP (lệch ⇒ LỖI).
    "pls_sem": ("--pls-sem", "pls_sem"),
    "bootstrap_pls": ("--bootstrap", "nguyen_pls"),
    # độ nhạy theo cách xử lý ô thiếu (SAP §9) — phân tích chính luôn theo dòng «Dữ liệu thiếu (PLS-SEM)» của SAP §4
    "du_lieu_thieu": ("--du-lieu-thieu", "thieu_pls"),
    # Quy tắc GIẢM THAM SỐ khi EPV dưới ngưỡng, theo thứ tự định trước (vd BTM §5: gộp nhóm đối tượng → gộp phòng khám →
    # bỏ số nhóm thuốc, dừng ngay khi EPV ≥ 10) — áp trước khi gọi run_stats_analysis, chỉ đếm kết cục và số tham số.
    "quy_tac_epv": (None, "quy_tac_epv"),
}
DON_VI_1SD = "1SD"  # đơn vị phơi nhiễm = 1 độ lệch chuẩn trên quần thể phân tích (tính lúc chạy)
MO_HINH_GOP = ("ngau_nhien", "co_dinh")  # gộp: ước lượng báo làm kết quả (độ nhạy SAP §9 hiệu ứng cố định)
DAC_THU = ("chan_doan", "du_bao", "gop", "dinh_tinh", "kinh_te", "chuoi_thoi_gian",
           "truoc_sau", "do_lap", "canh_tranh", "diem_xu_huong",
           "nhi_thuc_am", "dong_thuan", "mot_nhanh", "mr", "ban_do",
           "n_cua_1", "gop_mang_luoi", "mo_ta_ca", "delphi", "ca_thuan_tap",
           "sccs", "sinh_thai", "di_truyen", "giai_thua")  # = phan_tich_thiet_ke_dac_thu.LOAI
NHAN_TO = ("efa_cfa",)
KHOA_NHAN_TO = ("phan_tich_nhan_to", "tang", "thieu", "loc")
KHOA_PLS = ("pls_sem", "bootstrap_pls", "du_lieu_thieu", "loc")
#: tham số đánh dấu phân tích KHÔNG đi qua run_stats_analysis (không áp luật kết cục/KTC hiệu số/biến cố hiếm/bộ ghép)
KHOA_DAC_BIET = ("loai_dac_thu", "loai_bo_sung", "phan_tich_nhan_to", "bang_chung", "pls_sem")
LOAI_KC = ("auto", "binary", "continuous", "ordinal", "poisson_pr")
TEN_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


class TuChoi(RuntimeError):
    pass


class KhongDoDuoc(RuntimeError):
    pass


def thu_muc(study: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", study or ""):
        raise TuChoi(f"mã đề tài không hợp lệ: {study!r}")
    d = BASE / "exports" / study
    if not d.is_dir():
        raise TuChoi(f"không có thư mục đề tài exports/{study}")
    return d


def sha256_tep(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


#: phần mở rộng tệp mã của bộ máy phân tích tính vào dấu mã nguồn (G6-AUTO-17)
DUOI_MA_NGUON = (".py", ".r")


def phan_mem_da_dung() -> dict:
    """Phiên bản Python và các gói thống kê của lượt chạy này (24/12/2026): bản thảo phải nêu phần mềm và phiên bản THỰC
    chạy; trước đây chỉ mục không ghi nên bản thảo in câu «phiên bản thực chạy ghi trong nhật ký phân tích»."""
    import platform  # noqa: PLC0415
    from importlib import metadata  # noqa: PLC0415

    goi = {}
    for ten in ("statsmodels", "lifelines", "scipy", "pandas", "numpy"):
        try:
            goi[ten] = metadata.version(ten)
        except metadata.PackageNotFoundError:
            continue
    return {"python": platform.python_version(), "goi": goi}


def dau_ma_nguon(goc: Path | None = None) -> str:
    """Dấu SHA-256 của mã nguồn bộ máy phân tích (mọi tệp .py/.R dưới tools/, theo đường dẫn tương đối + nội dung) lúc
    chạy — 05/12/2026 (G6-AUTO-17, NTC-G6-4): chỉ mục ghi dấu này để lượt TÁI CHẠY (tai_chay_g6) phân biệt «mã nguồn đã
    đổi sau lượt chạy» (chạy lại SAP) với «cùng mã + cùng dữ liệu khoá mà ra số khác» (không tái lập được — chặn)."""
    goc = Path(goc or TOOLS)
    h = hashlib.sha256()
    for p in sorted(goc.rglob("*")):
        if p.is_file() and p.suffix.lower() in DUOI_MA_NGUON and "__pycache__" not in p.parts:
            h.update(p.relative_to(goc).as_posix().encode("utf-8") + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def dau_dac_ta(dt: dict) -> str:
    """Dấu 12 hex của (SAP gốc, danh sách phân tích) — cột nguoi_duyet phải mang đúng dấu này."""
    goi = json.dumps([dt.get("sha256_sap"), dt.get("phan_tich")], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(goi.encode("utf-8")).hexdigest()[:12]


def doc_dac_ta(d: Path) -> dict:
    p = d / TEP_DAC_TA
    if not p.exists():
        raise KhongDoDuoc(f"đề tài chưa có {TEP_DAC_TA}")
    try:
        dt = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise TuChoi(f"{TEP_DAC_TA} không phải JSON hợp lệ: {e}") from e
    if not isinstance(dt, dict):
        raise TuChoi(f"{TEP_DAC_TA} phải là một đối tượng JSON")
    return dt


#: Khoảng hợp lệ của tham số số nguyên (mặc định 0–200: số bộ gán đa trị). Bootstrap hiệu chỉnh lạc quan (22/11/2026):
#: SAP thường khai 200–2.000 lần; trần 5.000 giữ thời gian chạy hữu hạn (mỗi lần khớp lại mô hình ở Python và R).
KHOANG_NGUYEN = {"bootstrap": (0, 5000), "hat_giong": (0, 2**31 - 1),
                 # 08/12/2026 (một nhánh): cỡ mẫu/ngưỡng Simon — thiết kế pha II thực tế dưới 1000 người
                 "n1": (1, 1000), "r1": (0, 1000), "n_ke_hoach": (2, 1000), "r": (0, 1000),
                 # 10/12/2026 (ngẫu nhiên Mendel): bootstrap tham số trung vị có trọng số — dưới 100 lần sai số Monte
                 # Carlo quá lớn (bộ máy từ chối), trên 10.000 lần không thêm độ chính xác có ý nghĩa
                 "so_lan_bootstrap": (100, 10000),
                 "so_lap_nguong": (200, 10000),  # dưới 200 lần lặp thì hai bách phân vị 2,5% và 97,5% không ổn định
                 # 16/12/2026 (loại 4/23 — Delphi): 2–10 vòng (một vòng không có phản hồi nhóm — không phải Delphi);
                 # số được mời trần 5000 = trần của bộ tính G3 (`co_mau_bien_the.DELPHI_MOI_TOI_DA`)
                 "so_vong": (2, 10), "n_moi": (1, 5000),
                 # 17/12/2026 (loại 8/23 — ca–thuần tập): cỡ thuần tập nguồn — trần = trần bộ tính G3
                 # (`co_mau_bien_the.N_CA_THUAN_TAP_TOI_DA`)
                 "n_thuan_tap": (2, 100_000_000),
                 # 17/12/2026 (loại 10/23 — chuỗi ca tự đối chứng): ngày của cửa sổ tính từ ngày bắt đầu phơi nhiễm —
                 # 0 là ngày đó (hợp lệ); trần 10 năm
                 "cua_so_dau": (0, 3650), "cua_so_cuoi": (0, 3650), "cua_so_truoc": (0, 3650),
                 "mau_so_toi_thieu": (1, 1000), "mau_so_mo_ta": (1, 1000)}


def _hiep_bien_rong_hop_le(ten: str, v, ts: dict) -> bool:
    """06/12/2026 (trọn vòng thuan_tap_canh_tranh): `covariates: []` ở phân tích ĐẶC THÙ có hiệp biến TUỲ CHỌN (nguy
    cơ cạnh tranh, nhị thức âm — `LOAI_TUY_CHON` có «covariates») nghĩa là KHÔNG HIỆU CHỈNH: mục độ nhạy «SHR thô» kế
    thừa phân tích chính rồi bỏ hiệp biến. Bộ máy nhận danh sách rỗng (`list(ts.get("covariates") or [])`), kịch bản
    kiểm chéo R/SPSS chỉ còn biến nhóm. Trước bản vá luật «danh sách không rỗng» của cờ dòng lệnh run_stats_analysis
    áp cả cho loại đặc thù ⇒ `kiem` từ chối cả đặc tả, G6 không chạy. Loại có hiệp biến BẮT BUỘC (điểm xu hướng) và
    phân tích chuẩn (cờ `--covariates` của run_stats_analysis) vẫn đòi danh sách không rỗng."""
    if ten != "covariates" or v != [] or not ts.get("loai_dac_thu"):
        return False
    import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

    loai = ts["loai_dac_thu"]
    return "covariates" in PTD.LOAI_TUY_CHON.get(loai, ()) and "covariates" not in PTD.LOAI.get(loai, ())


def _kiem_gia_tri(ten: str, kieu: str, v) -> list[str]:
    def chuoi_an_toan(x) -> bool:
        return isinstance(x, str) and x.strip() != "" and not x.strip().startswith("-") and "\n" not in x

    if kieu == "s":
        if not chuoi_an_toan(v) or (ten != "outcome_type" and not TEN_RE.match(v)):
            return [f"{ten}: cần tên cột hợp lệ"]
        if ten == "outcome_type" and v not in LOAI_KC:
            return [f"outcome_type phải thuộc {LOAI_KC}"]
        if ten == "mo_hinh" and v not in MO_HINH_GOP:
            return [f"mo_hinh phải thuộc {MO_HINH_GOP}"]
        if ten == "kieu_ket_cuc":
            import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

            if v not in PTD.KIEU_KET_CUC_TS:
                return [f"kieu_ket_cuc phải thuộc {PTD.KIEU_KET_CUC_TS}"]
        if ten == "mo_hinh_do_lap":
            import mo_hinh_do_lap as MDL  # noqa: PLC0415

            if v not in MDL.MO_HINH:
                return [f"mo_hinh_do_lap phải thuộc {MDL.MO_HINH}"]
        if ten == "uoc_luong":
            import mo_hinh_diem_xu_huong as MDX  # noqa: PLC0415

            if v not in MDX.UOC_LUONG:
                return [f"uoc_luong phải thuộc {MDX.UOC_LUONG}"]
    elif kieu in ("ds", "ds_rieng"):
        if not isinstance(v, list) or not v or not all(chuoi_an_toan(x) and TEN_RE.match(x) for x in v):
            return [f"{ten}: cần danh sách tên cột hợp lệ (không rỗng)"]
    elif kieu == "ds_moc":  # 06/12/2026: thời điểm đo lặp — số hữu hạn ≥ 0 (lần đo nền ở thời điểm 0), tăng ngặt
        if not isinstance(v, list) or len(v) < 2 or not all(
                not isinstance(x, bool) and isinstance(x, (int, float)) and math.isfinite(x) and x >= 0 for x in v) \
                or any(b <= a for a, b in zip(v, v[1:])):
            return [f"{ten}: cần danh sách ≥ 2 thời điểm (số ≥ 0, tăng ngặt)"]
    elif kieu == "ds_nguong":  # 24/12/2026: ngưỡng xác suất của đường cong quyết định
        if not isinstance(v, list) or not 2 <= len(v) <= 60 or not all(
                not isinstance(x, bool) and isinstance(x, (int, float)) and 0 < x < 1 for x in v) \
                or any(b <= a for a, b in zip(v, v[1:])):
            return [f"{ten}: cần danh sách 2–60 xác suất trong (0; 1), tăng ngặt"]
    elif kieu == "ds_so":  # 06/12/2026 (M2): mốc CIF — danh sách số hữu hạn > 0 (bool không phải số)
        if not isinstance(v, list) or not v or not all(
                not isinstance(x, bool) and isinstance(x, (int, float)) and math.isfinite(x) and x > 0 for x in v):
            return [f"{ten}: cần danh sách số dương (không rỗng)"]
    elif kieu == "so":
        # 22/11/2026: don_vi_phoi_nhiem «1SD» = hiệu ứng trên mỗi 1 độ lệch chuẩn của phơi nhiễm liên tục (định nghĩa
        # thay thế SAP §9) — SD tính trên quần thể phân tích lúc chạy, ghi vào kết quả
        if ten == "don_vi_phoi_nhiem" and v == DON_VI_1SD:
            return []
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return [f"{ten}: cần một số"]
        # 06/12/2026 (M5): ngưỡng chấp nhận lâm sàng Δ là nửa độ rộng ±Δ — chặn ngay ở đặc tả, không đợi lúc chạy
        if ten == "nguong_lam_sang" and not (math.isfinite(v) and v > 0):
            return [f"{ten}: cần một số > 0 (cùng đơn vị đo)"]
        if ten == "rmst_tau" and not (math.isfinite(v) and v > 0):
            return [f"{ten}: cần một số > 0 (đơn vị của cột thời gian)"]
        # 16/12/2026 (loại 4/23): ngưỡng đồng thuận Delphi là tỷ lệ > 0,5 (dưới nửa hội đồng không phải đồng thuận)
        if ten == "nguong_dong_thuan" and not (math.isfinite(v) and 0.5 < v <= 1):
            return [f"{ten}: cần một tỷ lệ trong (0,5; 1] — vd 0.75 = 75% hội đồng"]
    elif kieu == "ty_le_mo":  # 08/12/2026 (một nhánh): p0 là tỷ lệ trong khoảng MỞ (0; 1) — 0 hay 1 vô nghĩa
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not (math.isfinite(v) and 0 < v < 1):
            return [f"{ten}: cần một tỷ lệ trong khoảng (0; 1)"]
    elif kieu == "nguyen":
        lo, hi = KHOANG_NGUYEN.get(ten, (0, 200))
        if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
            return [f"{ten}: cần số nguyên {lo}–{hi}"]
    elif kieu == "kc_hieu_so":
        import g6_quality_gate as G6Q  # noqa: PLC0415

        ho_tro = [ma for ma, _ in G6Q.KC_HIEU_SO_HO_TRO]
        if v not in ho_tro:
            return [f"{ten}: phải thuộc {ho_tro} (phương pháp khác G6 chưa tính — không tự lùi về Wald)"]
    elif kieu == "bien_co_hiem":
        import g4_quality_gate as G4Q  # noqa: PLC0415

        tu_chay = [ma for ma, (_ten, co) in G4Q.BIEN_CO_HIEM.items() if co]
        if v not in tu_chay:
            return [f"{ten}: phải thuộc {tu_chay} (phương pháp engine tự chạy khi rào EPV chặn)"]
    elif kieu == "xu_ly_gd":
        if (not isinstance(v, list) or not v or len(set(v)) != len(v)
                or any(not isinstance(x, str) or x not in GD.XU_LY_QUA_CO for x in v)):
            return [f"{ten}: cần danh sách mã không trùng thuộc {list(GD.XU_LY_QUA_CO)} (cách xử lý bộ máy chạy được)"]
    elif kieu == "cach_gan":
        if v not in GTL.CACH_GAN:
            return [f"{ten}: phải thuộc {list(GTL.CACH_GAN)}"]
    elif kieu == "kieu_nhom":
        if v not in NM.KIEU_NHOM:
            return [f"{ten}: phải thuộc {list(NM.KIEU_NHOM)}"]
    elif kieu == "cach_tinh":
        if not isinstance(v, str) or v not in HD.CACH_TINH[ten]:
            return [f"{ten}: phải thuộc {list(HD.CACH_TINH[ten])} (cách tính bộ máy chạy được)"]
    elif kieu == "bang_chung":
        import bang_chung_dinh_tinh as BCD  # noqa: PLC0415

        if v not in BCD.KHUON:
            return [f"{ten}: phải thuộc {sorted(BCD.KHUON)}"]
    elif kieu == "loai":
        if v not in DAC_THU:
            return [f"{ten}: phải thuộc {DAC_THU}"]
    elif kieu == "gia_tri":
        # 11/12/2026 (YC-06 gộp mạng lưới): GIÁ TRỊ của một cột (tên can thiệp tham chiếu) — chuỗi an toàn một dòng,
        # không bắt đầu bằng «-» (không lẫn thành cờ dòng lệnh), không nháy/gạch ngược (giá trị được chép vào kịch bản
        # kiểm chéo R/SPSS dạng chuỗi trích dẫn), tối đa 80 ký tự
        if not chuoi_an_toan(v) or len(v) > 80 or any(c in v for c in "\"'`\\"):
            return [f"{ten}: cần một giá trị chuỗi một dòng ≤ 80 ký tự, không nháy hay gạch ngược"]
    elif kieu == "liet_ke_nma":
        import mo_hinh_gop_mang_luoi as MNM  # noqa: PLC0415

        hop_le = (MNM.HUONG if ten == "huong_tot" else
                  tuple(x for ds in MNM.TEN_HIEU_UNG.values() for x in ds) if ten == "ten_hieu_ung" else MNM.THANG)
        if v not in hop_le:
            return [f"{ten}: phải thuộc {hop_le}"]
    elif kieu == "nhan_to":
        if v not in NHAN_TO:
            return [f"{ten}: phải thuộc {NHAN_TO}"]
    elif kieu == "pls_sem":
        import pls_sem as PLS  # noqa: PLC0415

        if v != PLS.MA_DAC_TA:
            return [f"{ten}: phải là «{PLS.MA_DAC_TA}» (PLS path modeling — mô hình đọc từ SAP §4)"]
    elif kieu == "thieu_pls":
        if v not in ("listwise", "trung_binh"):
            return [f"{ten}: phải là listwise hoặc trung_binh"]
    elif kieu == "nguyen_pls":
        if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 100000:
            return [f"{ten}: cần số nguyên 1–100.000 (đúng số mẫu bootstrap SAP §4 khai)"]
    elif kieu == "thieu":
        if v not in ("listwise", "pairwise"):
            return [f"{ten}: phải là listwise hoặc pairwise"]
    elif kieu == "bo_sung":
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        if v not in PSB.LOAI:
            return [f"{ten}: phải thuộc {sorted(PSB.LOAI)}"]
    elif kieu == "cau_hinh":
        if not isinstance(v, dict) or not v:
            return [f"{ten}: cần đối tượng JSON không rỗng"]
    elif kieu == "bien_thua":
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        return PSB.kiem_bien_thua(v, ten)
    elif kieu == "quy_tac_epv":
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        return PSB.kiem_quy_tac_epv(v, ten)
    elif kieu == "quy_tac_cum":
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        return PSB.kiem_quy_tac_cum(v, ten)
    elif kieu == "dich_mnar":
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        return PSB.kiem_dich_mnar(v, ten)
    elif kieu == "bat_tat":
        if not isinstance(v, bool):
            return [f"{ten}: cần true hoặc false"]
    elif kieu == "bt":
        if not chuoi_an_toan(v):
            return [f"{ten}: cần biểu thức (không bắt đầu bằng «-»)"]
        try:
            BPS.phan_tich(v)
        except BPS.LoiCongThuc as e:
            return [f"{ten}: {e}"]
    return []


def sap_khop_bam(sap: Path, bam: str) -> bool:
    """SAP có đúng là văn bản lúc soạn đặc tả không — bỏ qua ĐÚNG dòng băm hợp đồng SAP do máy chèn ở chứng chỉ khoá.

    22/12/2026 (diễn tập G6 đúng bộ biến BTM): khoá G4 chèn dòng «→ Hợp đồng SAP máy đọc: … sha256 …» vào SAP ⇒ đặc tả
    soạn trước lúc khoá bị coi là «SAP đã ĐỔI» dù không chữ nào của kế hoạch đổi. Nội dung hợp đồng vẫn được
    `hop_dong_sap.doc` đối chiếu riêng; mọi thay đổi khác của SAP vẫn làm băm lệch."""
    return bam in (sha256_tep(sap), HD.bam_sap(sap.read_bytes().decode("utf-8")))


LOI_SAP_DA_DOI = "SAP đã ĐỔI sau khi soạn đặc tả"


def _chuoi_co_ho(x) -> list[str]:
    """Mọi chuỗi có lời gọi ho(...) trong một giá trị tham số (lồng nhau)."""
    if isinstance(x, str):
        return [x] if re.search(r"\bho\(", x) else []
    if isinstance(x, dict):
        return [s for v in x.values() for s in _chuoi_co_ho(v)]
    return [s for v in x for s in _chuoi_co_ho(v)] if isinstance(x, (list, tuple)) else []


def kiem_o_form_lap(d: Path, ds: list) -> list[str]:
    """Biểu thức đặc tả đọc họ ô ít hơn số ô của form lặp ⇒ LỖI (22/12/2026, BTM MO_kdd: bộ biến lên 100 ô creatinin,
    60 ô UACR ngày 13/12 mà đặc tả còn đọc 6 và 4 ô ⇒ báo thiếu số người có kết quả không dùng được). Cùng một luật với
    biến phái sinh (`BPS.mat_ket_qua_cua_cay`). Không đọc được từ điển ⇒ LỖI «không đo được», không im lặng."""
    can = [(pt.get("id"), s) for pt in ds if isinstance(pt, dict) for s in _chuoi_co_ho(pt.get("tham_so") or {})]
    if not can:
        return []
    try:
        dm = BPS.doc_danh_muc_tu_dien(d, d.name)
    except (BPS.KhongDoDuoc, BPS.LoiCongThuc) as e:
        return [f"{pid}: không đo được số ô form lặp của «{s[:80]}» ({e})" for pid, s in can]
    loi = []
    for pid, s in can:
        try:
            cay = BPS.phan_tich(s)
        except BPS.LoiCongThuc:
            continue  # biểu thức sai cú pháp đã có lỗi riêng ở phép kiểm tham số
        so_o = " · ".join(f"{n}: {nl.so_o} ô" for n, nl in dm.nhom_lap.items())
        x = BPS.mat_ket_qua_cua_cay(cay, dm, f"viết đủ số ô của nhóm lặp ({so_o})")
        if x:
            loi.append(f"{pid}: {x}")
    return loi


def _kiem_tham_so_di_cung(ts: dict) -> list[str]:
    """Lỗi giữa các tham số chỉ có nghĩa khi đi cùng nhau (23/12/2026)."""
    loi = []
    ngoai = [b for b in ts.get("bien_phu_tro_phan_loai") or [] if b not in (ts.get("bien_phu_tro_gan") or [])]
    if ngoai:
        loi.append(f"bien_phu_tro_phan_loai nêu biến không có trong bien_phu_tro_gan: {', '.join(map(str, ngoai))}")
    if ts.get("mat_theo_doi") and not ts.get("n_imputations"):
        loi.append("mat_theo_doi chỉ dùng kèm n_imputations > 0 (nói người mất theo dõi được GÁN)")
    if ts.get("cach_gan") and not ts.get("n_imputations"):
        loi.append("cach_gan chỉ dùng kèm n_imputations > 0 (cách gán của phép gán đa trị)")
    if ts.get("n_imputations_theo_thieu") and not ts.get("n_imputations"):
        loi.append("n_imputations_theo_thieu chỉ dùng kèm n_imputations > 0 (số bộ gán tối thiểu)")
    if isinstance(ts.get("dich_mnar"), dict):
        if not ts.get("n_imputations"):
            loi.append("dich_mnar chỉ dùng kèm n_imputations > 0 (dịch giá trị ĐÃ GÁN)")
        if ts["dich_mnar"].get("cot") not in [ts.get("group"), *(ts.get("covariates") or [])]:
            loi.append(f"dich_mnar.cot «{ts['dich_mnar'].get('cot')}» không phải biến của mô hình")
    if (ts.get("mau_so_toi_thieu") or ts.get("mau_so_mo_ta")) and not ts.get("ty_le"):
        loi.append("mau_so_toi_thieu/mau_so_mo_ta chỉ dùng kèm ty_le")
    ngoai = [b for b in ts.get("kiem_phi_tuyen") or [] if b not in (ts.get("covariates") or [])
             or b in (ts.get("hiep_bien_phan_loai") or [])]
    if ngoai:
        loi.append("kiem_phi_tuyen chỉ nêu yếu tố LIÊN TỤC có trong covariates (biến phân loại không có gì để uốn): "
                   f"{', '.join(map(str, ngoai))}")
    if ts.get("hieu_nang_theo") and ts.get("loai_dac_thu") != "du_bao":
        loi.append("hieu_nang_theo chỉ dùng với loai_dac_thu du_bao (hiệu năng của cùng mô hình ở từng phân nhóm)")
    if ts.get("outcome") and ts.get("outcome") in (ts.get("hieu_nang_theo") or []):
        loi.append(f"hieu_nang_theo nêu chính kết cục «{ts['outcome']}» — phân nhóm phải là đặc điểm người tham gia")
    if ts.get("nguong_do_lech") is not None and not ts.get("vars"):
        loi.append("nguong_do_lech chỉ dùng kèm vars (Bảng 1)")
    q = ts.get("quy_tac_cum")
    if isinstance(q, dict) and q.get("kieu") == "luon_theo_cum" and (
            ts.get("outcome_type") != "poisson_pr" or ts.get("ty_le")):
        loi.append("quy_tac_cum «luon_theo_cum» chỉ áp cho outcome_type poisson_pr, không kèm ty_le")
    if isinstance(q, dict) and isinstance(q.get("bien_gan_cum"), list):
        co = {*(ts.get("covariates") or []), ts.get("group"),
              *(moi for bu in (ts.get("quy_tac_epv") or {}).get("buoc") or [] if isinstance(bu, dict)
                for moi in (bu.get("thay") or {}).values())}
        la = [b for b in q["bien_gan_cum"] if b not in co]
        if la:
            loi.append(f"quy_tac_cum.bien_gan_cum nêu biến không có trong mô hình: {', '.join(map(str, la))}")
    return loi


#: Trạng thái một phân tích mà SAP ĐỊNH TRƯỚC là không chạy khi dữ liệu rơi vào điều kiện đã nêu (23/12/2026 — BTM §5
#: (a): nhóm kết cục ít người hơn dưới 60 ⇒ chỉ báo số và tỷ lệ theo mức; §4: đã lấy hết khung ⇒ không hiệu chỉnh hữu
#: hạn; §9 ĐN13b: không biến nào thiếu trên 50% ⇒ «không áp dụng»). Đã xong theo SAP — khác LOI và CHUA_TU_DONG.
KHONG_CHAY_THEO_SAP = "KHONG_CHAY_THEO_SAP"
MA_KHONG_CHAY = ("khong_du_nguoi", "khong_ap_dung")
_KHOA_KHONG_CHAY_EPV = ("san_it_hon", "them_lai_bien_thieu", "bo_sau_chon")


def nguon_khong_chay(pt: dict) -> str:
    """Quy tắc trong ĐẶC TẢ cho phép phân tích này kết thúc bằng «không chạy theo SAP» («» = không có). Cổng G6 chỉ nhận
    trạng thái đó khi đặc tả đã duyệt có quy tắc — bộ máy không tự miễn cho mình một phân tích."""
    ts = pt.get("tham_so") if isinstance(pt.get("tham_so"), dict) else {}
    ch = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}
    ra = [f"quy_tac_epv.{k}" for q in (ts.get("quy_tac_epv"), ch.get("quy_tac_epv")) if isinstance(q, dict)
          for k in _KHOA_KHONG_CHAY_EPV if q.get(k)]
    if ts.get("dich_mnar"):
        ra.append("dich_mnar")
    if ts.get("loai_bo_sung") == "ty_le_huu_han" and ch.get("mo_duoc"):
        ra.append("ty_le_huu_han.mo_duoc")
    if ts.get("loai_bo_sung") == "poisson_chia_nhom" and isinstance(ch.get("quy_tac_epv"), dict):
        ra.append("poisson_chia_nhom")
    if ts.get("loai_bo_sung") == "chan_doan_logistic" and ch.get("nguong_epv"):
        ra.append("chan_doan_logistic.nguong_epv")
    return ", ".join(dict.fromkeys(ra))


def khong_chay_co_can_cu(d: Path, pt: dict, muc: dict) -> str | None:
    """Vì sao một phân tích KHÔNG được coi là xong bằng trạng thái «không chạy theo SAP» (None = đủ căn cứ): đặc tả phải
    có quy tắc cho phép, phân tích không phải vai chính, và tóm tắt của lượt phải ghi cùng mã và lý do với chỉ mục."""
    if pt.get("vai") == "chinh":
        return "phân tích chính"
    if not nguon_khong_chay(pt):
        return "đặc tả không có quy tắc nào cho phép không chạy"
    if muc.get("ma_khong_chay") not in MA_KHONG_CHAY or not str(muc.get("ly_do") or "").strip():
        return "chỉ mục thiếu mã hoặc lý do"
    ghi = _khong_chay_trong_tom_tat(_doc_json(d / f"{muc.get('gate')}_analysis_summary.json"))
    if ghi is None or (ghi.get("ma"), ghi.get("ly_do")) != (muc.get("ma_khong_chay"), muc.get("ly_do")):
        return "tóm tắt của lượt không ghi cùng lý do"
    return None


def kiem_so_voi(ds: list) -> list[str]:
    """Lỗi khai `so_voi` (id phân tích mà một độ nhạy được so với)."""
    theo_id = {pt.get("id"): pt for pt in ds if isinstance(pt, dict)}
    loi = []
    for pt in ds:
        if not isinstance(pt, dict) or pt.get("so_voi") is None:
            continue
        goc = theo_id.get(pt["so_voi"])
        if pt.get("vai") != "do_nhay":
            loi.append(f"{pt.get('id')}: so_voi chỉ dùng cho phân tích vai «do_nhay»")
        elif goc is None or goc is pt or not goc.get("tham_so"):
            loi.append(f"{pt.get('id')}: so_voi «{pt['so_voi']}» không trỏ tới phân tích khác có tham_so")
        elif goc.get("vai") == "do_nhay":
            loi.append(f"{pt.get('id')}: so_voi «{pt['so_voi']}» cũng là độ nhạy — phải so với phân tích gốc")
    return loi


def kiem_dac_ta(d: Path, dt: dict, goc_so_cai: Path | None = None, xet_neo: bool = True) -> dict:
    """Kiểm cấu trúc + SAP còn khớp + trạng thái duyệt. Trả {loi[], canh_bao[], dau, duyet, sap_khop, phan_tich[]}.

    `goc_so_cai`: gốc repo cây chính khi kiểm ở worktree — hợp đồng SAP «suy từ bản ký» cần sổ cái chứng minh SAP đã
    ký G4, sổ cái chỉ có ở cây chính (CHỈ ĐỌC; 02/12/2026). `xet_neo=False`: chỉ `neo_xuyen_cong.ghi` dùng, để đo các
    lỗi KHÁC trước khi đóng dấu neo."""
    loi: list[str] = []
    canh_bao: list[str] = []
    sap = d / str(dt.get("nguon_sap") or "")
    sap_khop: bool | None = None
    if not dt.get("nguon_sap") or not sap.is_file():
        loi.append(f"nguon_sap không trỏ tới tệp SAP có thật trong thư mục đề tài ({dt.get('nguon_sap')!r})")
    elif not re.fullmatch(r"[0-9a-f]{64}", str(dt.get("sha256_sap") or "")):
        loi.append("sha256_sap thiếu hoặc sai dạng (64 hex)")
    else:
        sap_khop = sap_khop_bam(sap, dt["sha256_sap"])
        if not sap_khop:
            loi.append(f"{LOI_SAP_DA_DOI} (SHA-256 khác) — soát từng phân tích lệch bằng `neo_xuyen_cong.py kiem`, "
                       "đóng dấu bằng `ghi --da-soat` (mã băm chỉ công cụ đó cập nhật) rồi duyệt lại")
    ds = dt.get("phan_tich")
    if not isinstance(ds, list) or not ds:
        loi.append("phan_tich phải là danh sách không rỗng")
        ds = []
    ids: set[str] = set()
    so_chinh = 0
    for i, pt in enumerate(ds):
        nhan = f"phan_tich[{i}]"
        if not isinstance(pt, dict):
            loi.append(f"{nhan}: phải là đối tượng")
            continue
        pid = pt.get("id")
        if not isinstance(pid, str) or not re.fullmatch(r"[A-Za-z0-9_]{1,40}", pid):
            loi.append(f"{nhan}: id phải gồm chữ/số/_ (1–40 ký tự)")
            continue
        if pid in ids:
            loi.append(f"id trùng: {pid}")
        ids.add(pid)
        if pt.get("vai") not in VAI:
            loi.append(f"{pid}: vai phải thuộc {VAI}")
        if not pt.get("sap_muc") or not pt.get("mo_ta"):
            loi.append(f"{pid}: thiếu sap_muc hoặc mo_ta (truy nguyên về SAP)")
        if pt.get("chua_tu_dong"):
            if pt.get("tham_so"):
                loi.append(f"{pid}: đã khai chua_tu_dong thì không khai tham_so")
            if pt.get("vai") == "chinh":
                loi.append(f"{pid}: phân tích CHÍNH không được để «chưa tự động»")
            continue
        ts = pt.get("tham_so")
        if not isinstance(ts, dict) or not ts:
            loi.append(f"{pid}: thiếu tham_so (hoặc khai chua_tu_dong kèm lý do)")
            continue
        la = [k for k in ts if k not in THAM_SO]
        if la:
            loi.append(f"{pid}: tham số không hỗ trợ: {', '.join(la)}")
        for k, v in ts.items():
            if k in THAM_SO and not _hiep_bien_rong_hop_le(k, v, ts):
                loi += [f"{pid}: {x}" for x in _kiem_gia_tri(k, THAM_SO[k][1], v)]
        if ts.get("bang_chung") and len(ts) > 1:
            loi.append(f"{pid}: mục kiểm bằng chứng chỉ khai tham số bang_chung")
        if ts.get("loai_bo_sung") or ts.get("cau_hinh"):
            import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

            if not ts.get("loai_bo_sung") or not isinstance(ts.get("cau_hinh"), dict):
                loi.append(f"{pid}: loai_bo_sung và cau_hinh phải đi cùng nhau")
            else:
                loi += [f"{pid}: {x}" for x in PSB.kiem_cau_hinh(ts["loai_bo_sung"], ts["cau_hinh"])]
            thua = [x for x in ts if x not in ("loai_bo_sung", "cau_hinh", "loc")]
            if thua:
                loi.append(f"{pid}: tham số không áp dụng cho phân tích bổ sung: {', '.join(thua)}")
        elif ts.get("pls_sem") or ts.get("bootstrap_pls"):
            if not ts.get("pls_sem") or not ts.get("bootstrap_pls"):
                loi.append(f"{pid}: PLS-SEM cần khai cả pls_sem lẫn bootstrap_pls (đúng số mẫu SAP §4)")
            thua = [x for x in ts if x not in KHOA_PLS]
            if thua:
                loi.append(f"{pid}: tham số không áp dụng cho PLS-SEM (mô hình đọc từ SAP §4): {', '.join(thua)}")
        elif ts.get("phan_tich_nhan_to") or ts.get("tang") or ts.get("thieu"):
            # giá trị cấu trúc (EFA/CFA): tham số khác không có nghĩa với phan_tich_nhan_to_r.py — báo ngay khi kiểm
            if not ts.get("phan_tich_nhan_to"):
                loi.append(f"{pid}: tang/thieu chỉ dùng kèm phan_tich_nhan_to")
            elif not ts.get("tang"):
                loi.append(f"{pid}: phân tích nhân tố thiếu tang (cột phân tầng khi chia nửa)")
            thua = [x for x in ts if x not in KHOA_NHAN_TO]
            if thua:
                loi.append(f"{pid}: tham số không áp dụng cho phân tích nhân tố: {', '.join(thua)}")
        elif ts.get("loai_dac_thu"):
            import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

            if ts["loai_dac_thu"] == "kinh_te" and PTD.sap_bia_thuan(d, d.name, goc_so_cai):
                loi.append(f"{pid}: {PTD.BIA_TU_CHOI}")  # 08/12/2026: BIA thuần ⇒ G6 CEA không áp (fail-closed)
            thieu = [x for x in PTD.LOAI.get(ts["loai_dac_thu"], ()) if ts.get(x) in (None, "", [])]
            if thieu:
                loi.append(f"{pid}: phân tích {ts['loai_dac_thu']} thiếu tham số: {', '.join(thieu)}")
            thua = [x for x in ts if x not in (*PTD.LOAI.get(ts["loai_dac_thu"], ()),
                                               *PTD.LOAI_TUY_CHON.get(ts["loai_dac_thu"], ()), "loai_dac_thu", "loc")]
            if thua:  # tham số của run_stats_analysis không có nghĩa với phân tích đặc thù — báo ngay khi kiểm
                loi.append(f"{pid}: tham số không áp dụng cho phân tích {ts['loai_dac_thu']}: {', '.join(thua)}")
            if ts["loai_dac_thu"] == "do_lap":  # dạng rộng: cot_lan_do và moc_lan_do đi cùng nhau, cùng độ dài
                loi += [f"{pid}: {x}" for x in PTD.kiem_dang_rong_do_lap(ts)]
                if bool(ts.get("cot_lan_do")) != bool(ts.get("moc_lan_do")):
                    loi.append(f"{pid}: đo lặp dạng rộng cần khai CẢ cot_lan_do lẫn moc_lan_do")
                else:
                    loi += [f"{pid}: {x}" for x in kiem_do_lap_thuong_nguon(d, ts)]
        elif ts.get("bang_chung"):  # kiểm bằng chứng thủ tục định tính — không phải mô hình (kiểm ở trên)
            pass
        elif not ts.get("outcome") and not ts.get("time") and not ts.get("ty_le"):
            loi.append(f"{pid}: cần outcome, hoặc time+event, hoặc ty_le")
        if ts.get("bien_thua") and isinstance(ts["bien_thua"], dict):
            ngoai = [b for b in ts["bien_thua"].get("bien") or [] if b not in (ts.get("covariates") or [])]
            if ngoai:
                loi.append(f"{pid}: bien_thua chỉ áp cho hiệp biến của mô hình — không có trong covariates: "
                           f"{', '.join(ngoai)}")
        if ts.get("quy_tac_epv") and isinstance(ts["quy_tac_epv"], dict):
            cov = set(ts.get("covariates") or [])
            ngoai = [b for bu in ts["quy_tac_epv"].get("buoc") or [] if isinstance(bu, dict)
                     for b in [*(bu.get("thay") or {}), *(bu.get("bo") or [])] if b not in cov]
            if ngoai:
                loi.append(f"{pid}: quy_tac_epv thay/bỏ biến không có trong covariates: {', '.join(ngoai)}")
            import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

            loi += [f"{pid}: {x}" for x in PSB.kiem_quy_tac_epv_theo_mo_hinh(
                ts["quy_tac_epv"], ts.get("covariates") or [], ts.get("hiep_bien_phan_loai") or [])]
        if ts.get("quy_tac_cum") and not ts.get("cot_cum"):
            loi.append(f"{pid}: quy_tac_cum chỉ dùng kèm cot_cum")
        if ts.get("bien_phu_tro_gan") and ts.get("n_imputations") == 0:
            loi.append(f"{pid}: bien_phu_tro_gan không có nghĩa khi n_imputations = 0 (không gán đa trị)")
        loi += [f"{pid}: {x}" for x in _kiem_tham_so_di_cung(ts)]
        if ts.get("time") and ts.get("event") and not any(ts.get(k) for k in KHOA_DAC_BIET):
            if (ts.get("quy_tac_cum") or {}).get("kieu") == "luon_theo_cum":
                loi.append(f"{pid}: {COX_LUON_THEO_CUM}")
            if ts.get("outcome") and _la_so_duong(ts.get("n_imputations")):
                loi.append(f"{pid}: một lượt gán đa trị cho MỘT mô hình — tách kết cục `{ts['outcome']}` và phân tích "
                           "sống còn thành hai phân tích")
        if pt.get("vai") == "chinh" and nguon_khong_chay(pt):
            loi.append(f"{pid}: phân tích CHÍNH không được mang điều kiện «không chạy» ({nguon_khong_chay(pt)}) — kết "
                       "cục chính phải luôn có kết quả")
        if bool(ts.get("time")) != bool(ts.get("event")):
            loi.append(f"{pid}: time và event phải đi cùng nhau")
        elif ts.get("time") and str(ts["time"]).strip().lower() == str(ts["event"]).strip().lower():
            # 06/12/2026 (sửa Cox lấy nhầm biến thời gian làm biến cố): event là CHỈ BÁO biến cố (1/0), không phải biến
            # thời gian — ma trận khai kết cục chính kiểu thoi_gian_den_su_kien thì event = biến vai «su_kien»
            loi.append(f"{pid}: event `{ts['event']}` trùng biến thời gian — event phải là chỉ báo biến cố "
                       "(1 = biến cố, 0 = kiểm duyệt; ma trận mục tiêu–biến, vai «su_kien»)")
        if pt.get("vai") == "chinh":
            so_chinh += 1
    if so_chinh != 1:
        loi.append(f"cần ĐÚNG một phân tích vai «chinh» có tham_so (đang có {so_chinh})")
    loi += kiem_o_form_lap(d, ds)
    import phan_tich_sap_bo_sung as PSB_TC  # noqa: PLC0415

    loi += PSB_TC.kiem_tham_chieu_co_khong(d, d.name, ds)  # biến 1 = Có, 2 = Không phải khai nhóm tham chiếu
    loi += kiem_so_voi(ds)
    loi += kiem_mo_hinh_chan_doan(ds)
    phu: dict = {}
    hd = None  # hợp đồng HỢP LỆ — nguồn tham số khi chạy (hạt giống, α, giả định…)
    hd_so = None  # hợp đồng để SO: bản hợp lệ, hoặc bản tạm lập từ SAP hiện tại khi hợp đồng thiếu/cũ/lệch
    if sap.is_file() and dt.get("nguon_sap"):
        # 23/11/2026 (hợp đồng SAP máy đọc, bác sĩ duyệt): đọc HỢP ĐỒNG G4_SAP_CONTRACT_<mã>.json — không tự dò chữ SAP.
        # Hợp đồng thiếu/cũ/lệch văn bản SAP ⇒ LỖI (chặn chạy). 22/12/2026: lỗi đó KHÔNG còn che các phép đối chiếu dưới
        # — chúng chạy trên hợp đồng tạm lập từ SAP hiện tại (`HD.doc_de_so`).
        m_ten = re.fullmatch(r"G4_A5_SAP_FINAL_(.+)\.md", str(dt.get("nguon_sap")))
        if not m_ten:
            loi.append(f"nguon_sap {dt.get('nguon_sap')!r} không theo tên SAP chuẩn G4_A5_SAP_FINAL_<mã>.md — "
                       "không đối chiếu được hợp đồng SAP")
        else:
            hd_so, loi_hd = HD.doc_de_so(d, m_ten.group(1), goc_so_cai)
            loi += [f"hợp đồng SAP: {x}" for x in loi_hd]
            hd = None if loi_hd else hd_so
    if hd_so is not None:
        phu = kiem_phu_sap(dt, hd_so)
        loi += [f"{pid}: SAP hiện tại không có cụm neo «{neo}» (sap_neo trỏ phân tích SAP không còn)"
                for pid, neo in phu["neo_thieu"]]
        loi += [f"SAP {muc} có phân tích chưa vào đặc tả: «{dong[:100]}»" for muc, dong in phu["muc_chua_phu"]]
        loi += [f"SAP {muc} có phân tích PHỤ viết trong câu chưa vào đặc tả: «{md[:140]}» — thêm mục (làm tay thì khai "
                "chua_tu_dong) có sap_neo nằm TRONG đúng mệnh đề này" for muc, md in phu["phu_chua_phu"]]
        canh_bao += [f"{pid}: chưa khai sap_neo (cụm chữ nguyên văn trong SAP) — không truy nguyên được"
                     for pid in phu["chua_neo"]]
        canh_bao += [f"{pid}: cụm neo «{neo}» chỉ nằm trong câu PHỦ ĐỊNH của SAP («{cau}») — SAP có thể đã LOẠI phân "
                     "tích này; thống kê viên xem lại: bỏ mục khỏi đặc tả, hoặc neo vào câu khẳng định"
                     for pid, neo, cau in phu["neo_phu_dinh"]]
        loi += kiem_ngoai_pham_vi_sap(hd_so)
        loi_kc, canh_kc = kiem_kc_hieu_so_sap(ds, hd_so)
        loi += loi_kc
        canh_bao += canh_kc
        loi += kiem_bien_co_hiem_sap(ds, hd_so)
        loi += kiem_du_bao_sap(ds, hd_so)
        loi += kiem_xu_ly_gia_dinh_sap(ds, hd_so)
        loi += kiem_cach_tinh_sap(ds, hd_so)
        loi += kiem_bo_ghep_sap(ds, hd_so)
        loi += kiem_du_lieu_thieu_sap(ds, hd_so)
        loi += kiem_cach_gan_sap(ds, hd_so)
        loi += kiem_nguong_sap(ds, hd_so)
        loi += kiem_cum_sap(ds, hd_so)
        loi += kiem_box_tidwell_sap(ds, hd_so)
        loi += kiem_gop_muc_don_bien_sap(ds, hd_so)
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        bien_dt = _bien_da_khai(d)
        loi += HD.kiem_ket_cuc_phu_sap(ds, hd_so, bien_dt, MT.bien_ngoai_bang1(d, bien_dt))
        loi += HD.kiem_thuoc_do_phu_sap(ds, hd_so, bien_dt)
        loi += HD.kiem_ton_hai_sap(ds, hd_so, bien_dt)
        loi_hb, canh_hb = HD.kiem_hiep_bien_sap(ds, hd_so)
        loi += loi_hb
        canh_bao += canh_hb
        loi += HD.kiem_yeu_to_du_bao(hd_so, _doc_json(d / "study_meta.json"))
        loi += kiem_bien_gan_sap(ds, hd_so, _bien_da_khai(d), _nguon_gan_thu_dong(d, ds, hd_so))
        loi += [f"{pid}: kết cục chính được gán cho cả người mất theo dõi, còn kết cục này coi họ là «không áp dụng» — "
                f"khai mat_theo_doi = [{', '.join(cot)}]" for pid, cot in can_mat_theo_doi(d, ds).items()]
        loi_dn, canh_dn = kiem_moc_do_nhay_sap(ds, hd_so)
        loi += loi_dn
        canh_bao += canh_dn
        loi += kiem_hat_giong_sap(ds, hd_so)
        loi += kiem_pls_sap(ds, hd_so)
        loi_dss, canh_dss = kiem_da_so_sanh_sap(ds, hd_so)
        loi += loi_dss
        canh_bao += canh_dss
        loi_pn, canh_pn = SPN.kiem_dac_ta(ds, hd_so)  # 23/12/2026: SAP §7 hứa so sánh giữa các phân nhóm
        loi += loi_pn
        canh_bao += canh_pn
        qt = quan_the_chinh_sap(hd_so)
        for pt in ds:
            if not qt or not isinstance(pt, dict) or not isinstance(pt.get("tham_so"), dict):
                continue
            if pt["tham_so"].get("loai_bo_sung") in _quan_the_rieng():
                continue  # loại tự khai hai quần thể trong cấu hình (vd so sánh người bị loại với mẫu)
            bien, gia = qt
            if re.search(rf"\b{re.escape(bien)}\b", str(pt["tham_so"].get("loc") or "")):
                continue
            (loi if pt.get("vai") == "chinh" else canh_bao).append(
                f"{pt.get('id')}: SAP §1 khoanh quần thể chính «`{bien}` = {gia}» nhưng tham_so.loc không lọc theo "
                f"`{bien}` — kết quả (kể cả Bảng 1) sẽ tính cả bản ghi ngoài quần thể")
    # 23/12/2026: nhóm mã 0/1/2 không khai từng vào mô hình như một con số ⇒ một tỷ số ≈ 1 dù một nhóm khác hẳn
    ma_bien = NM.ma_cua_bien(d, d.name)
    loi_ma, hb_so = NM.kiem_dac_ta(ds, NM.loai_bien_tu_dien(d, d.name),
                                   _dong_sap(hd_so, tuple("23456789")) if hd_so is not None else [], ma_bien)
    loi += loi_ma + NM.loi_nguong_phai_sinh(d, ma_bien)
    # 23/12/2026: hiệp biến gõ sai tên từng lọt tới bộ máy rồi bị bỏ khỏi mô hình ⇒ bảng «hiệu chỉnh» thiếu biến của SAP
    import dau_vao_mo_hinh as DV  # noqa: PLC0415

    loi += DV.kiem_dac_ta(ds, _ten_bien_du_lieu(d))
    if xet_neo:
        import neo_xuyen_cong as NXC  # noqa: PLC0415 — module đó nhập lại chay_sap_g6 lúc chạy

        loi += [f"dấu neo xuyên cổng: {x}" for x in NXC.kiem(d, d.name, dt, hd_so)["loi"]]
    dau = dau_dac_ta(dt)
    duyet = BPS.trang_thai_duyet(str(dt.get("nguoi_duyet") or ""), dau)
    if duyet != "DA_DUYET":
        # 18/11/2026: trỏ lệnh duyệt (người duyệt tự chạy) thay vì bảo sửa tay JSON.
        canh_bao.append(f"đặc tả {duyet} — thống kê viên/PI tự chạy `chay_sap_g6.py duyet --study {d.name} "
                        "--vai PI|THONG_KE_VIEN --tham-chieu <mã người duyệt> --ap-dung` "
                        f"(ghi nguoi_duyet «<VAI>:<tham chiếu>:<YYYY-MM-DD>:{dau}»)")
    return {"loi": loi, "canh_bao": canh_bao, "dau": dau, "duyet": duyet, "sap_khop": sap_khop, "phan_tich": ds,
            "hiep_bien_so": hb_so,
            "phu_sap": phu, "hop_dong_sap": (hd or {}).get("sha256_hop_dong"),
            "seed_sap": seed_sap_so(hd) if hd is not None else None,
            "moc_do_nhay_sap": moc_do_nhay_sap(hd) if hd is not None else None,
            "da_so_sanh_sap": dss_hop_dong(hd) if hd is not None else None,
            "cach_phan_nhom_sap": SPN.cach_sap7(hd) if hd is not None else None,
            # 05/12/2026 (G6-AUTO-15): ô «Giả định» §5 + phương pháp biến cố hiếm §5 của hợp đồng — cách xử lý
            # SAP định trước khi giả định bị vi phạm
            "ket_cuc_phu_sap": [{"noi_dung": re.sub(r"[*`]", "", d).lstrip("- ").strip(), "bien": b}
                                for d in HD.dong_ket_cuc_phu(hd) if (b := HD.ket_cuc_phu_bien(d))]
            if hd is not None else [],
            "gia_dinh_sap": GD.sap_tu_hop_dong(hd) if hd is not None else None,
            "alpha_sap": (((hd or {}).get("noi_dung") or {}).get("gia_thuyet") or {}).get("alpha")
            if hd is not None else None}


def _noi_dung(sap) -> dict:
    """Nội dung hợp đồng SAP: nhận hợp đồng (dict, đường chạy thật) hoặc văn bản SAP (kiểm đơn vị — suy qua bộ đọc SAP
    DUY NHẤT hop_dong_sap, không dò chữ riêng ở đây)."""
    if isinstance(sap, dict):
        nd = sap.get("noi_dung") if "noi_dung" in sap else sap
        return nd if isinstance(nd, dict) else {}
    return HD.rut_noi_dung(str(sap or ""))


def kiem_ngoai_pham_vi_sap(sap) -> list[str]:
    """LỖI cho mỗi phương pháp SAP §4 khai mà bộ máy G6 CHƯA chạy (06/12/2026 — trường hợp đồng `ngoai_pham_vi`, danh
    sách máy đọc `hop_dong_sap.NGOAI_PHAM_VI`): bộ máy KHÔNG tự chạy phương pháp gần nhất thay phương pháp SAP đã khoá
    (vd «zero-inflated nhị thức âm» ⇒ nhị thức âm thường; «IPTW rồi Cox có trọng số» ⇒ Cox không trọng số)."""
    loi = []
    for x in _noi_dung(sap).get("ngoai_pham_vi") or []:
        if not isinstance(x, dict):
            continue
        goi_y = HD.GOI_Y_NGOAI_PHAM_VI.get(x.get("ma"), "thống kê viên viết script riêng")
        loi.append(f"SAP §4 khai «{x.get('ten')}» — NGOÀI PHẠM VI bộ máy G6, không tự chạy phương pháp gần nhất thay "
                   f"phương pháp SAP đã khoá; thống kê viên chạy bằng script riêng ({goi_y}) + kiểm chéo độc lập trên "
                   "phần mềm thứ hai, G6-AUTO-09 đối chiếu script")
    return loi


def kiem_kc_hieu_so_sap(ds: list, sap_text: str) -> tuple[list[str], list[str]]:
    """(lỗi, cảnh báo) — phương pháp KTC hiệu số nguy cơ của đặc tả ↔ SAP §4 (23/11/2026).

    SAP §4 khai phương pháp G6 chưa tính ⇒ LỖI (chốt đỏ, không tự lùi về Wald). SAP khai Newcombe/Wald ⇒ phân tích
    CHÍNH và mọi phân tích run_stats_analysis CÙNG kết cục chính phải khai `kc_hieu_so` đúng phương pháp đó — thiếu
    hoặc khác ⇒ LỖI. SAP không khai mà đặc tả tự chọn ⇒ cảnh báo (lựa chọn của thống kê viên, ghi trong tóm tắt)."""
    ktc = _noi_dung(sap_text).get("khoang_tin_cay") or {}
    kc = {"phuong_phap": ktc.get("hieu_so_nguy_co"), "chua_ho_tro": ktc.get("hieu_so_chua_ho_tro") or []}
    loi: list[str] = []
    canh: list[str] = []
    if kc["chua_ho_tro"]:
        loi.append(f"SAP §4 khai KTC hiệu số nguy cơ theo {', '.join(kc['chua_ho_tro'])} — G6 chưa tính được phương "
                   "pháp này (hỗ trợ: newcombe, wald); không tự lùi về Wald")
    ts_chinh = next((pt.get("tham_so") for pt in ds if isinstance(pt, dict) and pt.get("vai") == "chinh"
                     and isinstance(pt.get("tham_so"), dict)), None) or {}
    kc_chinh = ts_chinh.get("outcome")
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict) or any(ts.get(k) for k in KHOA_DAC_BIET):
            continue
        cung_kc = pt.get("vai") == "chinh" or (kc_chinh and ts.get("outcome") == kc_chinh)
        if kc["phuong_phap"] and cung_kc and ts.get("kc_hieu_so") != kc["phuong_phap"]:
            khai = (f"khai «{ts['kc_hieu_so']}»" if ts.get("kc_hieu_so")
                    else "không khai kc_hieu_so (engine sẽ tính Wald)")
            loi.append(f"{pt.get('id')}: SAP §4 khai KTC hiệu số nguy cơ theo «{kc['phuong_phap']}» nhưng đặc tả "
                       f"{khai} — sửa đặc tả theo SAP")
        elif not kc["phuong_phap"] and ts.get("kc_hieu_so"):
            canh.append(f"{pt.get('id')}: SAP §4 không khai phương pháp KTC hiệu số nguy cơ — đặc tả chọn "
                        f"«{ts['kc_hieu_so']}» (ghi trong tóm tắt; thống kê viên xác nhận lựa chọn)")
    return loi, canh


def kiem_xu_ly_gia_dinh_sap(ds: list, sap) -> list[str]:
    """Lỗi đặc tả ↔ ô «Giả định» SAP §5 (07/12/2026, G6-AUTO-15): (1) đặc tả khai `xu_ly_gia_dinh` mà SAP KHÔNG định
    trước ⇒ LỖI (xử lý ngoài SAP không được tự chọn); (2) SAP định trước tỷ lệ odds từng phần ⇒ MỌI hồi quy thứ tự có
    kết cục phải khai «partial_po» — thiếu thì Brant bác bỏ sẽ bị chặn mà bộ máy không chạy cách xử lý đã định; (3) SAP
    định trước cách xử lý vi phạm nguy cơ tỷ lệ ⇒ MỌI phân tích sống còn (time + event) phải khai «cox_thoi_gian»;
    `rmst_tau` chỉ hợp lệ khi đã khai «cox_thoi_gian»; (4) 26/12/2026: SAP đòi LUÔN trình bày tỷ số chênh theo từng
    ngưỡng ⇒ phân tích CHÍNH thứ tự phải khai «or_tung_nguong», số lần lặp bootstrap đúng SAP; SAP có cả luật này lẫn
    «Brant bác bỏ thì đổi mô hình» ⇒ LỖI: không luật nào quyết định kết luận, phải chọn sau khi thấy số."""
    gd_sap = _noi_dung(sap).get("gia_dinh") or {}
    sap_xl = set(gd_sap.get("xu_ly") or [])
    lap_sap = so_lap_bootstrap_sap(gd_sap.get("nguyen_van"))
    loi = []
    if {"or_tung_nguong", "partial_po"} <= sap_xl:
        loi.append("SAP §5 «Giả định» có HAI luật cho tỷ lệ odds: đổi mô hình khi Brant bác bỏ, và giữ mô hình chính "
                   "kèm tỷ số chênh theo từng ngưỡng bất kể Brant — sửa SAP còn một luật trước khi chạy")
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        khai = set(ts.get("xu_ly_gia_dinh") or []) if isinstance(ts.get("xu_ly_gia_dinh"), list) else set()
        loi += [f"{pt.get('id')}: đặc tả khai xu_ly_gia_dinh «{m}» nhưng SAP §5 «Giả định» không định trước — xử lý "
                "ngoài SAP không được tự chọn" for m in sorted(khai - sap_xl)]
        if ("partial_po" in sap_xl and ts.get("outcome_type") == "ordinal" and ts.get("outcome")
                and "partial_po" not in khai):
            loi.append(f"{pt.get('id')}: SAP §5 định trước tỷ lệ odds từng phần khi Brant bác bỏ nhưng hồi quy thứ tự "
                       "không khai xu_ly_gia_dinh [\"partial_po\"] — vi phạm sẽ bị chặn mà bộ máy không chạy cách "
                       "xử lý")
        if ("or_tung_nguong" in sap_xl and pt.get("vai") == "chinh" and ts.get("outcome_type") == "ordinal"
                and ts.get("outcome") and "or_tung_nguong" not in khai):
            loi.append(f"{pt.get('id')}: SAP §5 đòi LUÔN trình bày tỷ số chênh theo từng ngưỡng nhưng phân tích chính "
                       "không khai xu_ly_gia_dinh [\"or_tung_nguong\"]")
        lap = ts.get("so_lap_nguong")
        if lap is not None and "or_tung_nguong" not in khai:
            loi.append(f"{pt.get('id')}: so_lap_nguong chỉ có nghĩa khi khai xu_ly_gia_dinh [\"or_tung_nguong\"]")
        elif "or_tung_nguong" in khai and lap_sap is not None and lap != (lap_sap or lap or 0):
            loi.append(f"{pt.get('id')}: SAP §5 định trước khoảng tin cậy bootstrap"
                       + (f" {lap_sap} lần" if lap_sap else "") + " cho tỷ số chênh theo từng ngưỡng — đặc tả khai "
                       f"so_lap_nguong = {lap}")
        if "cox_thoi_gian" in sap_xl and ts.get("time") and ts.get("event") and "cox_thoi_gian" not in khai:
            loi.append(f"{pt.get('id')}: SAP §5 định trước cách xử lý vi phạm nguy cơ tỷ lệ nhưng phân tích sống còn "
                       "không khai xu_ly_gia_dinh [\"cox_thoi_gian\"] — Schoenfeld bác bỏ sẽ bị chặn mà bộ máy không "
                       "chạy cách xử lý")
        if ts.get("rmst_tau") is not None and "cox_thoi_gian" not in khai:
            loi.append(f"{pt.get('id')}: rmst_tau chỉ có nghĩa khi khai xu_ly_gia_dinh [\"cox_thoi_gian\"]")
    return loi


_SO_LAP_RE = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+)\s*(?:lần|mẫu|lượt)")


def so_lap_bootstrap_sap(nguyen_van: str | None) -> int | None:
    """Số lần lặp bootstrap ở ô «Giả định» của SAP: số khai trong cùng mệnh đề với «bootstrap»; 0 = có nói bootstrap mà
    không khai số; None = không nói tới."""
    md = next((x for x in re.split(r"[;\n]|\.(?=\s|$)", str(nguyen_van or "")) if "bootstrap" in x.casefold()), None)
    if md is None:
        return None
    m = _SO_LAP_RE.search(md)
    return int(m.group(1).replace(".", "")) if m else 0


def ap_dung_cach_tinh(ts: dict) -> tuple[str, ...]:
    """Các khoá `HD.CACH_TINH` có nghĩa với một phân tích: Cox của run_stats_analysis (time + event, không loại đặc thù)
    ⇒ trùng thời điểm + Cox chung; phân tích gộp ⇒ trọng số gộp; phân tích khác ⇒ không khoá nào."""
    if ts.get("loai_dac_thu") == "gop":
        return ("cach_gop",)
    if ts.get("time") and ts.get("event") and not any(ts.get(k) for k in KHOA_DAC_BIET):
        return ("trung_thoi_diem", "cox_nhieu_nhanh")
    return ()


def cach_tinh_hieu_luc(khoa: str, gia_tri) -> str:
    """Giá trị THẬT SỰ chạy: không khai ⇒ mặc định của bộ máy («» cho khoá không có mặc định)."""
    return str(gia_tri or ("" if khoa == "cox_nhieu_nhanh" else HD.CACH_TINH[khoa][0]))


def ten_cach_tinh(khoa: str, gia: str) -> str:
    return f"{khoa} = {gia} ({HD.TEN_CACH_TINH[khoa][gia]})" if gia else f"{khoa} không khai"


def _gop_ngoai_bo_may(nd: dict) -> list[str]:
    """SAP định trước một cách ước lượng phương sai giữa các nghiên cứu mà bộ máy KHÔNG chạy. Xét §4 «Phương pháp» và §5
    «Mô hình gộp». 24/12/2026 (sáng): chốt sinh ra vì SAP hứa REML và Hartung–Knapp mà máy chạy DerSimonian–Laird, không
    chốt nào nói; cùng ngày bộ máy có REML và Hartung–Knapp nên hai cách đó do `HD.cach_tinh_sap` đối chiếu."""
    hd = {"noi_dung": nd}
    chu = f"{HD.nhan_tho(hd, 4, 'Phương pháp')} {HD.nhan_tho(hd, 5, 'Mô hình gộp')}"
    ten = [t for t, mau in (("Paule–Mandel", r"Paule\W{0,3}Mandel"),
                            ("Sidik–Jonkman", r"(?<!Knapp)(?<!Knapp.)(?<!Knapp..)Sidik\W{0,3}Jonkman"))
           if re.search(mau, chu, re.IGNORECASE)]
    return [f"SAP định trước {' và '.join(ten)} nhưng bộ máy gộp của G6 chỉ ước lượng phương sai giữa các nghiên cứu "
            "theo DerSimonian–Laird hoặc REML — sửa SAP trước khi khoá, hoặc khai phân tích bổ sung thống kê viên chạy "
            "bằng phần mềm có cách tính đó"] if ten else []


def _chu_mo_ho(khoa: str) -> str:
    """Câu báo SAP khai hai cách không đi cùng nhau. `cach_gop` có năm giá trị ghép từ hai thành phần nên nêu thẳng
    những cặp trái nhau, không liệt kê cả năm."""
    if khoa == "cach_gop":
        return ("SAP §4/§5 nêu các cách gộp không đi cùng nhau được cho phân tích chính (REML cạnh DerSimonian–Laird, "
                "hoặc Mantel–Haenszel kiểu RevMan cạnh REML hay Hartung–Knapp)")
    return f"SAP §4/§5 khai hai cách trái nhau cho «{khoa}» ({' và '.join(HD.TEN_CACH_TINH[khoa].values())})"


def kiem_cach_tinh_sap(ds: list, sap) -> list[str]:
    """Lỗi đặc tả ↔ cách tính SAP ĐỊNH TRƯỚC (23/12/2026 — trường hợp đồng `cach_tinh`), đối chiếu HAI CHIỀU nên không
    ai đổi được cách tính sau khi thấy kết quả:

      1. SAP §4/§5 khai hai cách trái nhau cho phân tích chính ⇒ LỖI (không tự chọn bên nào);
      2. mọi phân tích KHÔNG phải độ nhạy phải chạy ĐÚNG cách tính của SAP (SAP không khai ⇒ mặc định của bộ máy);
      3. phân tích độ nhạy chỉ được chạy cách của phân tích chính hoặc cách SAP khai cho độ nhạy;
      4. cách tính SAP §9 khai cho độ nhạy mà không phân tích độ nhạy nào mang ⇒ LỖI;
      5. khoá khai cho phân tích không dùng tới nó ⇒ LỖI (bộ máy sẽ bỏ qua — người đọc tưởng đã áp)."""
    ct = _noi_dung(sap).get("cach_tinh") or {}
    chinh_sap, dn_sap = ct.get("chinh") or {}, ct.get("do_nhay") or {}
    co_gop = any(isinstance(pt, dict) and (pt.get("tham_so") or {}).get("loai_dac_thu") == "gop" for pt in ds)
    loi = [f"{_chu_mo_ho(k)} — sửa SAP cho rõ cách nào là của phân tích chính (cách còn lại ghi là độ nhạy, §9); hệ "
           "không tự chọn" for k in ct.get("mo_ho") or [] if co_gop or k != "cach_gop"]
    if co_gop:
        loi += _gop_ngoai_bo_may(_noi_dung(sap))
    da_mang: dict[str, set] = {k: set() for k in HD.CACH_TINH}
    co_phan_tich: dict[str, int] = {k: 0 for k in HD.CACH_TINH}
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        ap = ap_dung_cach_tinh(ts)
        loi += [f"{pt.get('id')}: khai {k} nhưng phân tích này không dùng tới (trung_thoi_diem, cox_nhieu_nhanh: Cox "
                "có time và event; cach_gop: loai_dac_thu «gop»)" for k in HD.CACH_TINH if ts.get(k) and k not in ap]
        if ts.get("cox_nhieu_nhanh") and ts.get("don_vi_phoi_nhiem") is not None:
            loi.append(f"{pt.get('id')}: cox_nhieu_nhanh coi biến nhóm là các mức riêng — không đi cùng "
                       "don_vi_phoi_nhiem")
        for k in ap:
            co_phan_tich[k] += 1
            chay = cach_tinh_hieu_luc(k, ts.get(k))
            can = cach_tinh_hieu_luc(k, chinh_sap.get(k))
            dn = pt.get("vai") == "do_nhay"
            if dn:
                da_mang[k].add(chay)
            if k in (ct.get("mo_ho") or []) or chay == can or (dn and chay in (dn_sap.get(k) or [])):
                continue
            if chinh_sap.get(k):
                loi.append(f"{pt.get('id')}: SAP §4 định trước {ten_cach_tinh(k, can)} nhưng đặc tả chạy "
                           f"{ten_cach_tinh(k, chay)} — sửa đặc tả theo SAP")
            else:
                loi.append(f"{pt.get('id')}: đặc tả khai {ten_cach_tinh(k, chay)} nhưng SAP không định trước — cách "
                           "tính phải do SAP khai trước khi thấy kết quả, không được tự chọn")
    for k, ds_gia in dn_sap.items():
        thieu = [g for g in ds_gia if g != cach_tinh_hieu_luc(k, chinh_sap.get(k)) and g not in da_mang.get(k, set())]
        if co_phan_tich.get(k):
            loi += [f"SAP khai độ nhạy với {ten_cach_tinh(k, g)} nhưng không phân tích độ nhạy nào trong đặc tả chạy "
                    "cách đó" for g in thieu]
    return loi


def kiem_du_bao_sap(ds: list, sap) -> list[str]:
    """Lỗi đặc tả ↔ lời SAP hứa về mô hình dự báo, HAI CHIỀU (24/12/2026). SAP mẫu hứa «lợi ích ròng bằng đường cong
    quyết định» và «dạng tuyến tính kiểm bằng spline»; G6 chỉ vẽ hình lợi ích ròng biểu kiến trên dải ngưỡng máy tự chọn
    sau khi có dữ liệu, không kiểm spline, và không cổng nào hỏi.

      1. SAP hứa đường cong quyết định ⇒ phân tích dự báo CHÍNH khai `nguong_quyet_dinh`, đúng dải SAP viết; SAP không
         nêu dải ⇒ LỖI (dải ngưỡng là lựa chọn lâm sàng, phải chốt trước dữ liệu);
      2. phân tích có bootstrap hiệu chỉnh lạc quan ⇒ mang cả dải ngưỡng, để lợi ích ròng cũng được hiệu chỉnh;
      3. SAP hứa kiểm bằng spline ⇒ phân tích dự báo CHÍNH khai `kiem_phi_tuyen`;
      4. đặc tả khai một trong hai mà SAP không hứa ⇒ LỖI (không thêm phân tích sau khi thấy dữ liệu);
      5. (25/12/2026) SAP §7 hứa hiệu năng của CÙNG mô hình ở từng phân nhóm ⇒ một phân tích dự báo khai
         `hieu_nang_theo`, và phân nhóm nào chỉ lọc rồi khớp lại mô hình ⇒ LỖI (C-statistic là của mô hình khác)."""
    db = [(pt, pt["tham_so"]) for pt in ds if isinstance(pt, dict) and isinstance(pt.get("tham_so"), dict)
          and pt["tham_so"].get("loai_dac_thu") == "du_bao"]
    if not db:
        return []
    hua, loi = HD.hua_du_bao(sap if isinstance(sap, dict) else {"noi_dung": _noi_dung(sap)}), []
    chinh = [(pt, ts) for pt, ts in db if pt.get("vai") == "chinh"]
    if hua["dca"] and hua["nguong"] is None:
        loi.append("SAP hứa đường cong quyết định nhưng không nêu dải ngưỡng — SAP §4 cần câu «Dải ngưỡng quyết định: "
                   "5–40%, bước 5%» (khoảng xác suất mà người bệnh và bác sĩ còn cân nhắc can thiệp), chốt trước khi "
                   "xem dữ liệu")
    for pt, ts in db:
        co, pid = ts.get("nguong_quyet_dinh"), pt.get("id")
        if co and not hua["dca"]:
            loi.append(f"{pid}: khai nguong_quyet_dinh nhưng SAP không định trước đường cong quyết định")
        elif co and hua["nguong"] and [round(float(x), 6) for x in co] != hua["nguong"]:
            loi.append(f"{pid}: nguong_quyet_dinh khác dải SAP viết ({', '.join(f'{x:g}' for x in hua['nguong'])})")
        elif not co and hua["dca"] and ((pt, ts) in chinh or ts.get("bootstrap")):
            loi.append(f"{pid}: SAP hứa đường cong quyết định nhưng phân tích không khai nguong_quyet_dinh"
                       + (" (phân tích có bootstrap phải hiệu chỉnh cả lợi ích ròng)" if ts.get("bootstrap") else ""))
        if ts.get("kiem_phi_tuyen") and not hua["spline"]:
            loi.append(f"{pid}: khai kiem_phi_tuyen nhưng SAP không định trước phép kiểm bằng spline")
        if ts.get("hieu_nang_theo") and not hua["phan_nhom"]:
            loi.append(f"{pid}: khai hieu_nang_theo nhưng SAP §7 không định trước hiệu năng của cùng mô hình theo phân "
                       "nhóm (dòng «Hiệu năng theo phân nhóm» và «Nhóm nhỏ tiền định»)")
        if hua["phan_nhom"] and pt.get("vai") == "nhom_con" and not ts.get("hieu_nang_theo"):
            loi.append(f"{pid}: SAP §7 hứa hiệu năng của cùng mô hình theo phân nhóm, không khớp lại; phân tích này "
                       "lọc rồi khớp lại mô hình trong phân nhóm — thay bằng một phân tích kế thừa phân tích chính, "
                       "khai hieu_nang_theo")
    if hua["spline"] and chinh and not any(ts.get("kiem_phi_tuyen") for _, ts in chinh):
        loi.append("SAP hứa kiểm quan hệ tuyến tính bằng spline nhưng phân tích dự báo chính không khai kiem_phi_tuyen "
                   "(danh sách yếu tố liên tục)")
    if hua["phan_nhom"] and not any(ts.get("hieu_nang_theo") for _, ts in db):
        loi.append("SAP §7 hứa hiệu năng của cùng mô hình theo phân nhóm định trước nhưng không phân tích dự báo nào "
                   "khai hieu_nang_theo (tên biến phân nhóm)")
    return loi


def kiem_bien_co_hiem_sap(ds: list, sap_text: str) -> list[str]:
    """Lỗi đặc tả ↔ phương pháp biến cố hiếm SAP §5 (23/11/2026). SAP khai phương pháp engine tự chạy (mo_ta_chinh_xac,
    firth, firth_bootstrap_cum) ⇒ MỌI phân tích run_stats_analysis có kết cục (`outcome`) phải khai `bien_co_hiem` đúng
    mã đó (rào EPV có thể chặn bất kỳ phân tích nhị phân nào — nhóm con, tổn hại); Firth kèm `cot_cum` ⇒ LỖI (KTC hợp
    lý phạt bỏ qua cụm); firth_bootstrap_cum thiếu `cot_cum` ⇒ LỖI (30/11/2026). Phương pháp engine chưa tự chạy (cờ
    False trong G4Q.BIEN_CO_HIEM) ⇒ phải có phân tích loai_bo_sung cùng mã. SAP không có dòng biến cố hiếm (SAP cũ) ⇒
    không đòi (chốt G4-AUTO-04 lo phần khai)."""
    import g4_quality_gate as G4Q  # noqa: PLC0415 — danh mục phương pháp (tên, engine tự chạy?)

    bch = _noi_dung(sap_text).get("bien_co_hiem") or {}
    pp = bch.get("phuong_phap")
    if not pp:
        dong_bch = (bch.get("dong") or "")[:120]
        return [f"SAP §5 có dòng biến cố hiếm nhưng chưa nêu phương pháp nhận ra được: «{dong_bch}»"
                ] if bch.get("co_dong") else []
    if not G4Q.BIEN_CO_HIEM[pp][1]:
        co_bo_sung = any(isinstance(pt, dict) and (pt.get("tham_so") or {}).get("loai_bo_sung") == pp for pt in ds)
        return [] if co_bo_sung else [
            f"SAP §5 khai biến cố hiếm theo «{G4Q.BIEN_CO_HIEM[pp][0]}» — engine chưa tự chạy phương pháp này khi rào "
            f"EPV chặn: khai phân tích loai_bo_sung «{pp}» (phan_tich_sap_bo_sung) cho kết cục có biến cố hiếm"]
    loi = []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict) or not ts.get("outcome") or any(ts.get(k) for k in KHOA_DAC_BIET):
            continue
        if ts.get("bien_co_hiem") != pp:
            loi.append(f"{pt.get('id')}: SAP §5 khai biến cố hiếm «{pp}» nhưng đặc tả "
                       f"{'khai «' + str(ts['bien_co_hiem']) + '»' if ts.get('bien_co_hiem') else 'không khai'}"
                       " bien_co_hiem — rào EPV chặn thì bảng sẽ trống")
        elif (pp == "firth_dk") != bool(ts.get("bo_ghep")):
            # 23/11/2026: phương pháp biến cố hiếm phải cùng kiểu với thiết kế — có điều kiện ⇔ có bộ ghép
            ly = ("không khai bo_ghep — firth_dk cần mã bộ ghép" if pp == "firth_dk" else
                  "có bo_ghep (ghép cặp cá thể) — phương pháp KHÔNG điều kiện bỏ qua bộ ghép; SAP thiết kế ghép phải "
                  "khai firth_dk")
            loi.append(f"{pt.get('id')}: SAP §5 khai biến cố hiếm «{pp}» nhưng phân tích {ly}")
        elif pp == "firth" and ts.get("cot_cum"):
            loi.append(f"{pt.get('id')}: SAP §5 khai Firth cho biến cố hiếm nhưng phân tích có cột cụm "
                       f"«{ts['cot_cum']}» — KTC hợp lý phạt của Firth coi quan sát độc lập (bỏ qua cụm); SAP thiết "
                       "kế cụm khai «firth_bootstrap_cum» (Firth + KTC bootstrap theo cụm)")
        elif pp == "firth_bootstrap_cum" and not ts.get("cot_cum"):
            # 30/11/2026: bootstrap theo cụm lấy mẫu lại CẢ cụm — thiếu cột cụm thì không có đơn vị lấy mẫu lại
            loi.append(f"{pt.get('id')}: SAP §5 khai Firth + KTC bootstrap theo cụm nhưng phân tích không khai "
                       "cot_cum — khai cột cụm của SAP §4")
    return loi


def kiem_bo_ghep_sap(ds: list, sap_text: str) -> list[str]:
    """Lỗi đặc tả ↔ họ «logistic có điều kiện» của SAP §4 (23/11/2026 — bệnh–chứng ghép cặp cá thể).

    SAP §4 khoá họ `logistic_dk` ⇒ phân tích CHÍNH và mọi phân tích run_stats_analysis CÙNG kết cục chính phải khai
    `bo_ghep` (cột mã bộ ghép) — thiếu thì engine chạy logistic KHÔNG điều kiện, lệch SAP. Đặc tả khai `bo_ghep` mà SAP
    §4 không khoá họ đó ⇒ LỖI (lượt chạy sẽ ra họ khác SAP)."""
    co_dk = "logistic_dk" in ((_noi_dung(sap_text).get("phan_tich_chinh") or {}).get("ho_mo_hinh") or [])
    ts_chinh = next((pt.get("tham_so") for pt in ds if isinstance(pt, dict) and pt.get("vai") == "chinh"
                     and isinstance(pt.get("tham_so"), dict)), None) or {}
    loi = []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict) or any(ts.get(k) for k in KHOA_DAC_BIET):
            continue
        cung_kc = pt.get("vai") == "chinh" or (ts_chinh.get("outcome") and ts.get("outcome") == ts_chinh["outcome"])
        if ts.get("bo_ghep") and not ts.get("bien_ghep"):
            loi.append(f"{pt.get('id')}: khai bo_ghep nhưng thiếu bien_ghep (biến dùng để ghép) — gán đa trị cho dữ "
                       "liệu ghép cặp phải đưa tình trạng ca/chứng và các biến ghép vào mô hình gán (Seaman & Keogh "
                       "2015, PMID 26237003)")
        if co_dk and cung_kc and not ts.get("bo_ghep"):
            loi.append(f"{pt.get('id')}: SAP §4 khoá hồi quy logistic CÓ ĐIỀU KIỆN theo bộ ghép nhưng đặc tả không "
                       "khai bo_ghep (cột mã bộ ghép) — engine sẽ chạy logistic không điều kiện, lệch SAP")
        elif ts.get("bo_ghep") and not co_dk:
            loi.append(f"{pt.get('id')}: đặc tả khai bo_ghep «{ts['bo_ghep']}» nhưng SAP §4 không khoá hồi quy "
                       "logistic có điều kiện — lượt chạy sẽ ra họ mô hình khác SAP")
    return loi


# ─────────── Giai đoạn 7 «Phân tích số liệu» (15/11/2026): đặc tả ↔ SAP HAI CHIỀU ───────────
# Kiểm tay: SAP C1a 1.5 thêm báo cáo đáp ứng/người từ chối, đặc tính đo lường (§3), thăm dò kỳ vọng (§5); SAP BTM thêm
# so sánh nhóm 1 lượt khám — đặc tả G6 soạn trước đó KHÔNG có, và không gì báo (chỉ có SHA lệch ⇒ «đặc tả cũ», không nói
# thiếu phân tích nào). Nay: mỗi mục đặc tả neo vào SAP bằng `sap_neo` (cụm chữ nguyên văn, nhiều cụm cách « | » hoặc
# danh sách); mọi gạch đầu dòng cấp 1 của §9 và mọi mục nhãn đậm là phân tích ở §1/§3/§5/§7 phải có ít nhất một neo.
# 23/11/2026 (hợp đồng SAP máy đọc): các bộ dò chữ SAP (mục bắt buộc, quần thể chính, mệnh đề phân tích phụ, phủ
# định) nay ở bộ đọc SAP DUY NHẤT tools/hop_dong_sap.py — tên dưới đây là bí danh; `kiem` đọc kết quả của chúng qua
# hợp đồng G4_SAP_CONTRACT_<mã>.json.
muc_sap_bat_buoc = HD.muc_sap_bat_buoc
menh_de_phan_tich_phu = HD.menh_de_phan_tich_phu
_bi_phu_dinh = HD.bi_phu_dinh
CUA_SO_PHU_DINH = HD.CUA_SO_PHU_DINH


def kiem_pls_sap(ds: list, hd: dict | None) -> list[str]:
    """Lỗi đặc tả ↔ PLS-SEM của SAP §4 (23/11/2026). SAP §4 khai PLS-SEM ⇒ phân tích CHÍNH phải là PLS-SEM, khối mô
    hình của SAP phải đọc được, và mọi phân tích PLS-SEM khai đúng số mẫu bootstrap SAP; đặc tả khai PLS-SEM mà SAP
    không khai ⇒ LỖI (lượt chạy sẽ ra phương pháp không có trong SAP). 24/11/2026: đọc trường `pls_sem` của HỢP ĐỒNG
    SAP (hop_dong_sap) — không dò chữ SAP."""
    import pls_sem as PLS  # noqa: PLC0415

    khoi = HD.truong(hd, "pls_sem")
    co_pls = khoi is not None
    loi: list[str] = []
    mh = None
    if co_pls:
        try:
            mh = PLS.mo_hinh_hop_dong(hd)
        except PLS.TuChoi as e:
            loi.append(str(e))
    chinh = next((pt for pt in ds if isinstance(pt, dict) and pt.get("vai") == "chinh"
                  and isinstance(pt.get("tham_so"), dict)), None)
    if co_pls and chinh is not None and not (chinh.get("tham_so") or {}).get("pls_sem"):
        loi.append(f"{chinh.get('id')}: SAP §4 khoá PLS-SEM làm phân tích chính nhưng phân tích vai «chinh» của đặc tả "
                   "không phải PLS-SEM (khai tham_so.pls_sem + bootstrap_pls) — lượt chạy sẽ ra họ khác SAP")
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict) or not ts.get("pls_sem"):
            continue
        if not co_pls:
            loi.append(f"{pt.get('id')}: đặc tả khai PLS-SEM nhưng SAP §4 không có khối «Mô hình đo lường (PLS-SEM)» — "
                       "không chạy phương pháp SAP không khai")
        elif pt.get("vai") == "chinh" and ts.get("du_lieu_thieu") not in (None, mh and mh["du_lieu_thieu"]):
            loi.append(f"{pt.get('id')}: phân tích CHÍNH phải xử lý ô thiếu đúng SAP §4 (không khai du_lieu_thieu khác "
                       "SAP) — cách xử lý khác chỉ dành cho độ nhạy SAP §9")
        elif mh is not None and ts.get("bootstrap_pls") != mh["bootstrap"]:
            loi.append(f"{pt.get('id')}: bootstrap_pls {ts.get('bootstrap_pls')} lệch SAP §4 ({mh['bootstrap']} mẫu "
                       "lặp) — sửa đặc tả theo SAP")
    return loi


# ─────────── ĐA SO SÁNH SAP §8 (05/12/2026 — khối 2 cổng G6: M6 + G6-AUTO-16 · NTC-G6-3) ───────────
# SAP §8 cam kết hiệu chỉnh (Bonferroni/Holm/FDR) nhưng bộ máy chưa từng tính p hiệu chỉnh, và cổng không đối chiếu.
# Nay: phương pháp đọc từ HỢP ĐỒNG SAP (`da_so_sanh` — hop_dong_sap.da_so_sanh_sap); thống kê viên đánh dấu họ hiệu
# chỉnh trong đặc tả bằng `ho_hieu_chinh: true` trên từng phân tích (nằm trong `phan_tich` ⇒ thuộc dấu duyệt đặc tả);
# lượt chạy ghi khối `da_so_sanh` vào chỉ mục (p thô · p hiệu chỉnh · nhãn THĂM DÒ cho phân tích phụ/nhóm nhỏ có p mà
# không được hiệu chỉnh); cổng G6-AUTO-16 TÍNH LẠI bằng cùng các hàm dưới đây và so với chỉ mục.
#: vai của phân tích có p mà KHÔNG nằm trong họ hiệu chỉnh ⇒ phải dán nhãn THĂM DÒ (kết cục phụ, nhóm nhỏ)
VAI_THAM_DO = ("phu", "nhom_con")
#: sai số cho phép khi so p trong chỉ mục với p tính lại (cùng phép tính số thực — không phải dung sai làm tròn)
SAI_SO_P = 1e-9


def _la_p(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and 0.0 <= float(x) <= 1.0


def p_chinh(u: dict) -> float | None:
    """p của ước lượng chính MỘT lượt trong chỉ mục — cùng thước đo `ty_so_g6` chọn để in, rồi hiệu số trung bình, rồi
    thay đổi mức của chuỗi thời gian ngắt quãng. Thước đo được chọn mà không có p số hợp lệ (0–1) ⇒ None: lượt mô tả,
    AUC, tỷ lệ không có kiểm định giả thuyết. Biến nhóm phân loại và mô hình Cox chung nhiều nhóm (23/12/2026): p của
    kiểm định chung «mọi nhóm như nhau» — một p cho cả phân tích; p từng cặp nhóm chỉ báo cáo."""
    u = u or {}
    if isinstance(u.get("nhom_cap"), dict):
        return float(u["nhom_cap"]["p_chung"]) if _la_p(u["nhom_cap"].get("p_chung")) else None
    for khoa, _nhan, k_ul, _k_ci in _THUOC_DO_G6:
        x = u.get(khoa)
        if isinstance(x, dict) and (x.get(k_ul) is not None or (khoa == "da_bien" and x.get("beta") is not None)):
            return float(x["p"]) if _la_p(x.get("p")) else None
    if isinstance(u.get("hr_cap"), dict):
        return float(u["hr_cap"]["p_chung"]) if _la_p(u["hr_cap"].get("p_chung")) else None
    ctg = u.get("chuoi_thoi_gian") if isinstance(u.get("chuoi_thoi_gian"), dict) else {}
    for x in (u.get("md_tho"), ctg.get("muc")):
        if isinstance(x, dict) and x.get("uoc_luong") is not None:
            return float(x["p"]) if _la_p(x.get("p")) else None
    # phân tích bổ sung: đúng một ước lượng chính có p; yếu tố nhiều mức báo nhiều p thì không p nào đại diện
    p = [x["p"] for x in _bo_sung(u).get("dong") or [] if not x.get("phu") and _la_p(x.get("p"))]
    return float(p[0]) if len(p) == 1 else None


def _bo_sung(u: dict) -> dict:
    return u["bo_sung"] if isinstance((u or {}).get("bo_sung"), dict) else {}


def co_p_so_sanh(u: dict) -> bool:
    """Lượt có báo p của một phép so sánh không — kể cả khi có nhiều p mà không p nào đại diện (yếu tố nhiều mức).
    26/12/2026: phân tích bổ sung có p từng lọt khỏi nhãn thăm dò của SAP §8 vì chỉ mục không mang p của nó."""
    return p_chinh(u) is not None or bool(_bo_sung(u).get("co_p"))


def hieu_chinh_p(phuong_phap: str, ps: list[float]) -> list[float]:
    """p hiệu chỉnh, giữ thứ tự đầu vào. Bonferroni: min(1, m·p). Holm (giảm dần từng bước): p₍ᵢ₎·(m−i+1), giữ đơn
    điệu không giảm. Benjamini–Hochberg (FDR, tăng dần từng bước): p₍ᵢ₎·m/i, giữ đơn điệu từ trên xuống; trần 1.
    Trùng `statsmodels.stats.multitest.multipletests` (bonferroni · holm · fdr_bh) — test đối chiếu."""
    if phuong_phap not in HD.PP_DA_SO_SANH:
        raise ValueError(f"phương pháp đa so sánh không hỗ trợ: {phuong_phap!r} (chỉ {HD.PP_DA_SO_SANH})")
    m = len(ps)
    if phuong_phap == "bonferroni":
        return [min(1.0, p * m) for p in ps]
    thu_tu = sorted(range(m), key=lambda i: ps[i])
    ra = [0.0] * m
    if phuong_phap == "holm":
        cao = 0.0
        for r, i in enumerate(thu_tu):
            cao = max(cao, min(1.0, (m - r) * ps[i]))
            ra[i] = cao
    else:
        thap = 1.0
        for r in range(m - 1, -1, -1):
            i = thu_tu[r]
            thap = min(thap, ps[i] * m / (r + 1))
            ra[i] = thap
    return ra


def dss_hop_dong(hd: dict | None) -> dict:
    """Trường `da_so_sanh` của hợp đồng SAP ({} khi hợp đồng vắng/cũ chưa có trường)."""
    v = ((hd or {}).get("noi_dung") or {}).get("da_so_sanh")
    return v if isinstance(v, dict) else {}


def ho_hieu_chinh(ds: list) -> list[str]:
    """id các phân tích thống kê viên đánh dấu vào họ hiệu chỉnh đa so sánh (theo thứ tự đặc tả)."""
    return [pt["id"] for pt in ds if isinstance(pt, dict) and pt.get("ho_hieu_chinh") is True and pt.get("id")]


def kiem_da_so_sanh_sap(ds: list, hd: dict | None) -> tuple[list[str], list[str]]:
    """(lỗi, cảnh báo) của họ hiệu chỉnh trong đặc tả so với SAP §8 (hợp đồng).

    SAP khai Bonferroni/Holm/FDR ⇒ họ phải có phân tích chính và ≥ 2 phân tích (đúng số so sánh SAP khai nếu có);
    SAP khai không hiệu chỉnh hoặc §8 chưa đọc được ⇒ đặc tả KHÔNG được đánh dấu họ (hiệu chỉnh ngoài SAP)."""
    dss = dss_hop_dong(hd)
    pp = dss.get("phuong_phap")
    loi: list[str] = []
    canh_bao: list[str] = []
    ho: list[dict] = []
    for pt in ds:
        if not isinstance(pt, dict) or "ho_hieu_chinh" not in pt:
            continue
        if pt["ho_hieu_chinh"] is not True:
            loi.append(f"{pt.get('id')}: ho_hieu_chinh chỉ nhận true (không thuộc họ thì bỏ khoá)")
        elif pt.get("chua_tu_dong"):
            loi.append(f"{pt.get('id')}: phân tích «chưa tự động» không vào họ hiệu chỉnh được (máy không có p)")
        else:
            ho.append(pt)
    ten = {"bonferroni": "Bonferroni", "holm": "Holm", "bh": "FDR Benjamini–Hochberg"}
    if pp in HD.PP_DA_SO_SANH:
        if not any(pt.get("vai") == "chinh" for pt in ho):
            loi.append(f"SAP §8 khai hiệu chỉnh {ten[pp]} — phân tích chính phải nằm trong họ (ho_hieu_chinh: true)")
        if len(ho) < 2:
            loi.append(f"SAP §8 khai hiệu chỉnh {ten[pp]} — họ cần ≥ 2 phân tích đánh dấu ho_hieu_chinh: true "
                       f"(đang có {len(ho)})")
        n = dss.get("so_so_sanh")
        if isinstance(n, int) and ho and len(ho) != n:
            loi.append(f"SAP §8 khai {n} so sánh cho {ten[pp]} nhưng đặc tả có {len(ho)} phân tích trong họ")
    elif ho:
        ly = "khai KHÔNG hiệu chỉnh" if pp == "khong" else "chưa đọc được phương pháp hiệu chỉnh"
        loi.append(f"đặc tả đánh dấu họ hiệu chỉnh ({', '.join(str(pt.get('id')) for pt in ho)}) nhưng SAP §8 {ly} — "
                   "hiệu chỉnh ngoài SAP")
    if hd is not None and pp is None:
        canh_bao.append("SAP §8 chưa đọc được phương pháp đa so sánh ("
                        + "; ".join(dss.get("mo_ho") or ["hợp đồng chưa có trường da_so_sanh"])
                        + ") — G6-AUTO-16 sẽ «chưa đo được» khi có phân tích kiểm định")
    return loi, canh_bao


def khoi_da_so_sanh(dss: dict | None, ds: list, ket: list, alpha=None) -> dict:
    """Khối `da_so_sanh` của chỉ mục từ kết quả lượt chạy `ket` — hàm DUY NHẤT; cổng G6-AUTO-16 gọi lại để tính lại."""
    dss = dss or {}
    pp = dss.get("phuong_phap")
    p = {x["id"]: p_chinh(x.get("uoc_luong") or {}) for x in ket
         if isinstance(x, dict) and x.get("trang_thai") == "DA_CHAY" and x.get("id")}
    ra: dict = {"nguon": "SAP §8 — hợp đồng SAP (da_so_sanh)", "phuong_phap_sap": pp,
                "so_ket_cuc_chinh": dss.get("so_ket_cuc_chinh")}
    trong_ho: set[str] = set()
    if pp in HD.PP_DA_SO_SANH:
        ho = ho_hieu_chinh(ds)
        trong_ho = set(ho)
        ps = [p.get(i) for i in ho]
        if not ho or any(v is None for v in ps):
            thieu = [i for i in ho if p.get(i) is None]
            ra |= {"trang_thai": "KHONG_TINH_DUOC", "ho": [{"id": i, "p_tho": p.get(i)} for i in ho],
                   "ly_do": ("họ hiệu chỉnh trống" if not ho else
                             "phân tích trong họ chưa chạy xong hoặc không có p số: " + ", ".join(thieu))}
        else:
            hc = hieu_chinh_p(pp, ps)
            ra |= {"trang_thai": "DA_HIEU_CHINH", "alpha": alpha if _la_p(alpha) else None,
                   "ho": [{"id": i, "p_tho": v, "p_hieu_chinh": a,
                           **({"dat_alpha": a < float(alpha)} if _la_p(alpha) else {})}
                          for i, v, a in zip(ho, ps, hc)]}
    else:
        ra["trang_thai"] = "KHONG_HIEU_CHINH" if pp == "khong" else "CHUA_DOC_DUOC_SAP"
    vai = {x.get("id"): x.get("vai") for x in ket if isinstance(x, dict)}
    co = {x["id"] for x in ket if isinstance(x, dict) and x.get("trang_thai") == "DA_CHAY" and x.get("id")
          and co_p_so_sanh(x.get("uoc_luong") or {})}
    ra["tham_do"] = sorted(i for i in co if vai.get(i) in VAI_THAM_DO and i not in trong_ho)
    return ra


def cham_da_so_sanh(dss: dict | None, ds: list, chi_muc: dict, alpha=None) -> tuple[bool | None, str]:
    """G6-AUTO-16: (đạt | None = chưa đo được, chi tiết). Tính lại khối đa so sánh từ chính các ước lượng trong chỉ mục
    và đặc tả hiện hành rồi so với khối đã ghi — sai/thiếu ⇒ không đạt; SAP §8 chưa đọc được mà có kiểm định ⇒ None."""
    dss = dss or {}
    ket = [x for x in (chi_muc or {}).get("phan_tich") or [] if isinstance(x, dict)]
    co_p = [x.get("id") for x in ket
            if x.get("trang_thai") == "DA_CHAY" and co_p_so_sanh(x.get("uoc_luong") or {})]
    pp = dss.get("phuong_phap")
    if not co_p and not ho_hieu_chinh(ds):
        return True, "không có phân tích kiểm định giả thuyết (không có p) — đa so sánh không áp dụng"
    if pp is None:
        return None, ("SAP §8 chưa đọc được phương pháp đa so sánh ("
                      + "; ".join(dss.get("mo_ho") or ["hợp đồng chưa có trường da_so_sanh"])
                      + f") trong khi {len(co_p)} phân tích có p — chưa đo được")
    cm = (chi_muc or {}).get("da_so_sanh")
    if not isinstance(cm, dict):
        return False, ("chỉ mục chưa có khối đa so sánh (lượt chạy trước khi có G6-AUTO-16) — chạy lại "
                       "`python3 tools/chay_sap_g6.py chay --study <mã>`")
    can = khoi_da_so_sanh(dss, ds, ket, alpha)
    loi: list[str] = []
    for k in ("phuong_phap_sap", "trang_thai", "tham_do"):
        if cm.get(k) != can.get(k):
            loi.append(f"{k}: chỉ mục ghi {cm.get(k)!r}, tính lại ra {can.get(k)!r}")
    if pp in HD.PP_DA_SO_SANH:
        if can["trang_thai"] != "DA_HIEU_CHINH":
            loi.append(f"không tính được p hiệu chỉnh — {can.get('ly_do')}")
        ghi = {x.get("id"): x for x in cm.get("ho") or [] if isinstance(x, dict)}
        tinh = {x["id"]: x for x in can.get("ho") or []}
        if set(ghi) != set(tinh):
            loi.append(f"họ hiệu chỉnh trong chỉ mục ({', '.join(map(str, ghi))}) khác đặc tả hiện hành "
                       f"({', '.join(tinh)})")
        for i, x in tinh.items():
            g = ghi.get(i) or {}
            for kp in ("p_tho", "p_hieu_chinh"):
                if x.get(kp) is None:
                    continue
                if not _la_p(g.get(kp)) or abs(float(g[kp]) - x[kp]) > SAI_SO_P:
                    loi.append(f"{i}: {kp} trong chỉ mục {g.get(kp)!r} ≠ tính lại {x[kp]:.6g}")
    if loi:
        return False, "đa so sánh SAP §8 không khớp: " + "; ".join(loi[:4])
    if pp in HD.PP_DA_SO_SANH:
        ten = {"bonferroni": "Bonferroni", "holm": "Holm", "bh": "FDR Benjamini–Hochberg"}[pp]
        return True, (f"SAP §8 {ten}: {len(can['ho'])} p hiệu chỉnh khớp tính lại; {len(can['tham_do'])} phân tích "
                      "phụ/nhóm nhỏ ngoài họ dán nhãn thăm dò")
    return True, (f"SAP §8 không hiệu chỉnh: {len(can['tham_do'])} phân tích phụ/nhóm nhỏ có p dán nhãn thăm dò "
                  "(không hiệu chỉnh đa so sánh)")


def neo_cua(pt: dict) -> list[str]:
    v = pt.get("sap_neo")
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip() for x in str(v or "").split("|") if x.strip()]


def quan_the_chinh_sap(sap) -> tuple[str, str] | None:
    """(biến, giá trị) SAP §1 dùng khoanh «Quần thể chính» (vd «mọi hồ sơ có `du_tieu_chuan` = 1») — từ hợp đồng SAP
    (`phan_tich_chinh.quan_the.loc`); không có ⇒ None.

    17/11/2026 (giả lập dữ liệu trên khung BTM): bộ dữ liệu BTM ghi CẢ hồ sơ bị loại ở bước sàng lọc; thống kê viên mô
    phỏng quên `loc` ⇒ Bảng 1 tính trên 458 hồ sơ đã mở thay vì 385 người của quần thể phân tích."""
    loc = ((_noi_dung(sap).get("phan_tich_chinh") or {}).get("quan_the") or {}).get("loc")
    return (str(loc["bien"]), str(loc["gia_tri"])) if isinstance(loc, dict) and loc.get("bien") else None


def _cau_quanh(sap: str, vi_tri: int, do_dai: int) -> str:
    """Câu (giữa hai dấu chấm/xuống dòng) chứa vị trí — để in kèm cảnh báo."""
    dau = max(sap.rfind(".", 0, vi_tri), sap.rfind("\n", 0, vi_tri)) + 1
    cuoi = [i for i in (sap.find(".", vi_tri + do_dai), sap.find("\n", vi_tri + do_dai)) if i != -1]
    return sap[dau:(min(cuoi) if cuoi else len(sap))].strip()[:160]


def neo_chi_trong_cau_phu_dinh(sap_text: str, neo: str) -> str | None:
    """Câu phủ định đầu tiên nếu MỌI lần cụm `neo` xuất hiện trong văn bản đều bị phủ định (18/11/2026 — đặc tả BTM giữ
    `MT1_fpc` neo «quần thể hữu hạn» trong khi SAP §4 ghi «Không áp hiệu chỉnh quần thể hữu hạn»).

    None nếu có ít nhất một lần khẳng định (hoặc cụm không có — việc đó do `neo_thieu` báo)."""
    import unicodedata  # noqa: PLC0415

    sap = unicodedata.normalize("NFC", sap_text)
    sap_cf, neo_cf = sap.casefold(), unicodedata.normalize("NFC", neo).casefold()
    if not neo_cf or len(sap_cf) != len(sap):  # casefold đổi độ dài (hiếm với tiếng Việt) ⇒ không định vị được, bỏ qua
        return None
    vi_tri = [m.start() for m in re.finditer(re.escape(neo_cf), sap_cf)]
    if not vi_tri or not all(_bi_phu_dinh(sap_cf, i) for i in vi_tri):
        return None
    return _cau_quanh(sap, vi_tri[0], len(neo_cf))


def _van_ban_truy_nguyen(sap) -> str:
    """Văn bản dùng TRUY NGUYÊN cụm neo: tiêu đề + mọi dòng của mọi § trong hợp đồng SAP (hoặc văn bản thô khi kiểm
    đơn vị truyền chữ SAP)."""
    if isinstance(sap, dict):
        hd = sap if "noi_dung" in sap else {"noi_dung": sap}
        nd = hd.get("noi_dung") or {}
        muc = nd.get("muc") or {}
        return "\n".join(f"### §{so} {muc[so].get('tieu_de') or ''}\n" + "\n".join(muc[so].get("dong") or [])
                         for so in sorted(muc, key=lambda s: int(s) if str(s).isdigit() else 99))
    return str(sap or "")


def kiem_phu_sap(dt: dict, sap) -> dict:
    """{neo_thieu: [(id, neo)], chua_neo: [id], muc_chua_phu: [(§k, dòng)], phu_chua_phu: [(§k, mệnh đề)],
    neo_phu_dinh: [(id, neo, câu)]} — đặc tả ↔ SAP hai chiều; danh sách phân tích SAP bắt buộc và mệnh đề phân tích phụ
    lấy từ HỢP ĐỒNG SAP (`phan_tich_bat_buoc`, `phan_tich_phu_trong_cau`), cụm neo truy nguyên trên văn bản các § của
    hợp đồng."""
    import unicodedata  # noqa: PLC0415

    nd = _noi_dung(sap)
    van_ban = _van_ban_truy_nguyen(sap)
    vb_cf = unicodedata.normalize("NFC", van_ban).casefold()
    ds = [pt for pt in dt.get("phan_tich") or [] if isinstance(pt, dict)]
    neo = [(str(pt.get("id")), unicodedata.normalize("NFC", n)) for pt in ds for n in neo_cua(pt)]
    phu_dinh = []
    for pt in ds:  # mục có ít nhất một neo khẳng định thì không cảnh báo (neo phụ có thể nằm trong câu loại trừ)
        cac_neo = neo_cua(pt)
        cau = [neo_chi_trong_cau_phu_dinh(van_ban, n) for n in cac_neo if n.casefold() in vb_cf]
        if cau and all(cau):
            phu_dinh.append((str(pt.get("id")), cac_neo[0], cau[0]))
    bat_buoc = [(str(x.get("muc")), str(x.get("dong"))) for x in nd.get("phan_tich_bat_buoc") or []
                if isinstance(x, dict)]
    phu_cau = [(str(x.get("muc")), str(x.get("menh_de"))) for x in nd.get("phan_tich_phu_trong_cau") or []
               if isinstance(x, dict)]
    return {"neo_thieu": [(pid, n) for pid, n in neo if n.casefold() not in vb_cf],
            "chua_neo": [str(pt.get("id")) for pt in ds if not neo_cua(pt)],
            "muc_chua_phu": [(muc, dong) for muc, dong in bat_buoc
                             if not any(n.casefold() in dong.casefold() for _, n in neo)],
            "phu_chua_phu": [(muc, md) for muc, md in phu_cau
                             if not any(n.casefold() in md.casefold() for _, n in neo)],
            "neo_phu_dinh": phu_dinh}


def kiem_do_lap_thuong_nguon(d: Path, ts: dict) -> list[str]:
    """Đo lặp dạng RỘNG (06/12/2026, G6 phương án b — trọn vòng rct_do_lap): cột và thời điểm của đặc tả phải
    TRÙNG quyết định đã khoá ở khâu trước. Cột theo ma trận mục tiêu–biến: vai «lan_do» rồi kết cục là lần đo cuối,
    đúng thứ tự (MT-14, `ma_tran_muc_tieu_bien.cot_do_lap`). Thời điểm theo lịch G1 (`bien_the_thiet_ke.lich_do_lap`,
    cùng tham số bộ tính cỡ mẫu G3). Lệch ⇒ G6 phân tích một bộ lần đo khác bộ đã thiết kế và tính cỡ mẫu. Ma trận
    vắng (đề tài cũ chưa có ma trận) thì không đối chiếu được cột — ghi lỗi, không đoán."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    cot, moc = ts.get("cot_lan_do"), ts.get("moc_lan_do")
    if not cot or not isinstance(cot, list) or not isinstance(moc, list):
        return []
    loi: list[str] = []
    dong, loi_doc = MT.doc_ma_tran(d)
    if dong is None or loi_doc:
        loi.append("đo lặp dạng rộng — không đọc được ma trận mục tiêu–biến để đối chiếu cot_lan_do "
                   f"({'; '.join(loi_doc) or 'tệp vắng'})")
    else:
        mong = MT.cot_do_lap(dong, str(cot[-1]))
        if mong != list(cot):
            loi.append(f"cot_lan_do {cot} lệch ma trận mục tiêu–biến: kết cục «{cot[-1]}» có các lần đo "
                       f"{mong or '(không có dòng vai_tro=lan_do)'} — cột và thứ tự theo ma trận (MT-14), lần cuối là "
                       "kết cục")
    lich = BT.lich_do_lap(MT.doc_meta(d))
    try:
        moc_so = [float(x) for x in moc]
    except (TypeError, ValueError):
        return loi  # dạng sai đã báo ở kiem_dang_rong_do_lap
    if lich and moc_so != lich:
        loi.append(f"moc_lan_do {moc} lệch lịch đo G1 ({', '.join(f'{x:g}' for x in lich)} — "
                   "gate_params.G1.bien_the_thiet_ke.co_mau.tham_so.thoi_diem, cùng tham số bộ tính cỡ mẫu G3)")
    return loi


#: phân tích bổ sung là MÔ HÌNH hồi quy có sai số chuẩn (khoá cột cụm nằm ở cau_hinh.cum)
MO_HINH_BO_SUNG = ("thu_tu", "ppo", "hon_hop", "firth", "trong_so", "trung_gian", "poisson_chia_nhom",
                   "chan_doan_logistic")
_CUM_SAP_RE = re.compile(r"sai số chuẩn[^.;`]{0,90}?theo (?:cụm|chùm)[^.;`]{0,60}`([^\W\d]\w*)`")
_IT_CUM_RE = re.compile(r"dưới\s+(\d+)\s+(?:cụm|chùm)")
_CUM_LON_RE = re.compile(r"một (?:cụm|chùm) chiếm (?:hơn|trên|quá) (?:một nửa|50\s*%)")
_THIEU_MA_CUM_RE = re.compile(r"thiếu mã[^.;]{0,60}(?:cụm|chùm) riêng")
_KHONG_CUM_RE = re.compile(r"(?:không|bỏ)\s+(?:hiệu chỉnh|tính|xét)[^.;]{0,40}(?:cụm|chùm)")
#: câu SAP của một phép tương quan đòi khoảng tin cậy theo cụm («khoảng tin cậy bootstrap theo cụm…»)
_KTC_THEO_CUM_RE = re.compile(r"theo\s+(?:cụm|chùm)")
# 23/12/2026 — kiểu «sai số theo cụm ở mọi số cụm» (PSB.LUON_THEO_CUM)
_MOI_SO_CUM_RE = re.compile(r"(?:được dùng|áp dụng|dùng) ở mọi số (?:cụm|chùm)")
_G_DUOI_RE = re.compile(r"\bkhi g dưới\s+(\d+)\s+hoặc")
_MOT_CUM_LON_RE = re.compile(r"hoặc một [^.;,]{2,30} chiếm (?:hơn|trên|quá) (?:một nửa|50\s*%)")
_MOT_NGUOI_RE = re.compile(r"thiếu mã[^.;]{0,60}là một (?:cụm|chùm) gồm một người")


def _dong_sap(sap, muc: tuple) -> list[str]:
    """Các dòng của những § nêu trong hợp đồng SAP, chuẩn hoá NFC + chữ thường."""
    import unicodedata  # noqa: PLC0415

    ds = _noi_dung(sap).get("muc") or {}
    return [unicodedata.normalize("NFC", str(x)).casefold() for so in muc for x in (ds.get(so) or {}).get("dong") or []]


def cum_sap(sap) -> dict:
    """{cot, quy_tac} của cụm mà SAP §4–§5 khai cho MÔ HÌNH: cột cụm của sai số chuẩn vững và quy tắc định trước khi có
    ít cụm/cụm áp đảo/người thiếu mã cụm. {} khi SAP không khai sai số chuẩn theo cụm kèm tên cột."""
    dong = _dong_sap(sap, ("4", "5"))
    cot = next((m.group(1) for x in dong for m in _CUM_SAP_RE.finditer(x) if not HD.bi_phu_dinh(x, m.start())), None)
    if not cot:
        return {}
    qt: dict = {}
    if any(_MOI_SO_CUM_RE.search(x) for x in dong):
        qt["kieu"] = "luon_theo_cum"
        for x in dong:
            if m := _G_DUOI_RE.search(x):
                qt.setdefault("g_toi_thieu_dien_giai", int(m.group(1)))
            if _MOT_CUM_LON_RE.search(x):
                qt["ty_le_lon_nhat"] = 0.5
            if _MOT_NGUOI_RE.search(x):
                qt["thieu_ma"] = "cum_mot_nguoi"
        return {"cot": cot, "quy_tac": qt}
    for x in dong:
        if m := _IT_CUM_RE.search(x):
            qt.setdefault("toi_thieu", int(m.group(1)))
        if _CUM_LON_RE.search(x):
            qt["ty_le_lon_nhat"] = 0.5
        if _THIEU_MA_CUM_RE.search(x):
            qt["thieu_ma"] = "cum_rieng"
    return {"cot": cot, "quy_tac": qt}


#: 24/12/2026: Cox theo cụm tính được (sandwich Lin–Wei); riêng quy tắc «luôn theo cụm» đổi hệ số chỉnh và phân phối t
#: theo số cụm có mã, phần đó chưa có cách tính cho Cox
COX_LUON_THEO_CUM = ("quy tắc cụm «luôn theo cụm» (hệ số chỉnh và phân phối t đếm theo số cụm có mã) chưa có cách tính "
                     "cho mô hình Cox — khai `chua_tu_dong`, hoặc sửa SAP trước khi khoá")


def _cum_phan_tich_chinh(ds: list) -> str:
    """Tên cột cụm mà phân tích chính của đặc tả đang dùng; "" khi phân tích chính không theo cụm."""
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) and pt.get("vai") == "chinh" else None
        if isinstance(ts, dict):
            ch = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}
            if cot := ts.get("cot_cum") or ch.get("cum"):
                return str(cot)
    return ""


def kiem_cum_sap(ds: list, sap) -> list[str]:
    """Lỗi đặc tả ↔ cụm của SAP §4–§5 (22/12/2026 — BTM: SAP khai cụm `ma_bs_chinh` cho MT3, ĐN8, ĐN9, ĐN11 nhưng ĐN9
    chạy sai số không cụm, và quy tắc ít cụm chỉ nằm trong lời mô tả). MỌI phân tích là mô hình hồi quy phải khai đúng
    cột cụm SAP nêu; SAP định quy tắc ít cụm/người thiếu mã ⇒ phải khai `quy_tac_cum` đúng số; khai quy tắc SAP không
    nêu cũng là lệch. Phân tích neo vào câu SAP nói rõ «không hiệu chỉnh cụm» được miễn cột cụm.

    23/12/2026 (đọc bản thảo thử nghiệm cụm): SAP chỉ nói «sai số chuẩn theo cụm» mà không ghi tên cột thì cột cụm lấy
    theo phân tích chính — trước đây luật im lặng và so sánh tác hại giữa hai nhóm chạy như quan sát độc lập."""
    khai = khai_sap = cum_sap(sap)
    cum_chinh = "" if khai else _cum_phan_tich_chinh(ds)
    loi: list[str] = []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        ch = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}
        bo_sung = ts.get("loai_bo_sung")
        if bo_sung in MO_HINH_BO_SUNG:
            noi, cot, qt = "cau_hinh.cum", ch.get("cum"), ch.get("quy_tac_cum")
        elif bo_sung == "tuong_quan" and (ch.get("cum") or any(
                _KTC_THEO_CUM_RE.search(n.casefold()) for n in neo_cua(pt))):
            # 26/12/2026: tương quan không phải mô hình nên chỉ xét khi chữ SAP hoặc đặc tả nói «theo cụm»
            noi, cot, qt = "cau_hinh.cum", ch.get("cum"), ch.get("quy_tac_cum")
        elif ts.get("outcome") and ts.get("group") and not any(
                ts.get(k) for k in ("loai_bo_sung", "loai_dac_thu", "pls_sem", "phan_tich_nhan_to", "bang_chung")):
            noi, cot, qt = "cot_cum", ts.get("cot_cum"), ts.get("quy_tac_cum")
        elif ts.get("time") and ts.get("event") and not any(ts.get(k) for k in KHOA_DAC_BIET):
            noi, cot, qt = "cot_cum", ts.get("cot_cum"), ts.get("quy_tac_cum")
        else:
            continue
        pid = pt.get("id")
        if not khai:
            if cum_chinh and not cot and not any(_KHONG_CUM_RE.search(n.casefold()) for n in neo_cua(pt)):
                loi.append(f"{pid}: phân tích chính tính cụm `{cum_chinh}` nhưng {noi} trống — so sánh này đang coi "
                           "các quan sát là độc lập; khai cùng cột cụm, hoặc neo vào câu SAP nói rõ không hiệu chỉnh "
                           "cụm")
            if qt:
                loi.append(f"{pid}: khai quy_tac_cum nhưng SAP §4–§5 không nêu cụm của sai số chuẩn — lệch SAP")
            continue
        if not cot and any(_KHONG_CUM_RE.search(n.casefold()) for n in neo_cua(pt)):
            continue
        khai = khai_sap
        if bo_sung and ch.get("bien_the") == "trong_cum":
            # 26/12/2026: phép tách trong cụm chỉ gồm người có mã cụm ⇒ vế «thiếu mã là cụm riêng» không có ai để áp;
            # trước đây chốt này đòi khai còn chốt đặc tả từ chối, SAP có cả hai thì không đặc tả nào qua được
            khai = dict(khai, quy_tac={k: v for k, v in khai["quy_tac"].items() if k != "thieu_ma"})
        if str(cot or "").casefold() != khai["cot"]:
            loi.append(f"{pid}: SAP khai sai số chuẩn theo cụm `{khai['cot']}` cho mô hình nhưng {noi} = "
                       f"{cot or 'trống'} — lệch SAP")
            continue
        # tên biến gắn với cụm không suy được từ chữ SAP («biến phòng khám») ⇒ so các khoá còn lại, đòi khai không rỗng
        so = {k: v for k, v in (qt or {}).items() if k != "bien_gan_cum"}
        if khai["quy_tac"].get("kieu") and so == khai["quy_tac"] and not (qt or {}).get("bien_gan_cum"):
            loi.append(f"{pid}: SAP định ước lượng của biến gắn với cụm chỉ được mô tả khi ít cụm — khai tên các biến "
                       "đó ở quy_tac_cum.bien_gan_cum")
        if so != khai["quy_tac"]:
            if khai["quy_tac"] and bo_sung and not _lam_duoc_quy_tac_cum(bo_sung, khai["quy_tac"]):
                loi.append(f"{pid}: SAP định quy tắc cụm {_viet_quy_tac(khai['quy_tac'])} nhưng phân tích «{bo_sung}» "
                           "chưa thực hiện được quy tắc này — không chạy với cách khác SAP")
            else:
                loi.append(f"{pid}: quy tắc cụm của SAP là {_viet_quy_tac(khai['quy_tac'])} nhưng đặc tả khai "
                           f"{_viet_quy_tac(qt)} — khai quy_tac_cum đúng SAP")
    return loi


def kiem_mo_hinh_chan_doan(ds: list) -> list[str]:
    """VIF và chẩn đoán logistic phải mang cùng quy tắc thu gọn (EPV, biến thưa) với mô hình mà chúng chẩn đoán: phân
    tích cùng bộ biến khai và cùng kết cục (khi phép chẩn đoán nêu kết cục), ưu tiên phân tích chính. 27/12/2026: thiếu
    quy tắc thì phép chẩn đoán chạy trên bộ biến đầy đủ trong khi mô hình đã bỏ biến."""
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    mo_hinh, chan_doan, loi = [], [], []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) and isinstance(pt.get("tham_so"), dict) else {}
        loai = ts.get("loai_bo_sung")
        m = ts.get("cau_hinh") if loai else ts
        if not isinstance(m, dict):
            continue
        if loai in PSB.LOAI_CHAN_DOAN:
            chan_doan.append((pt.get("id"), m, frozenset(m.get("bien") or [])))
        elif pn := m.get("group") or m.get("x"):
            mo_hinh.append((pt, m, frozenset([pn, *(m.get("covariates") or [])])))
    for pid, m, bo in chan_doan:
        goc = [(pt, q) for pt, q, b in mo_hinh if b == bo and m.get("outcome") in (None, q.get("outcome"))]
        goc = [x for x in goc if x[0].get("vai") == "chinh"] or goc
        for khoa, ten in (("bien_thua", "bỏ biến thưa"), ("quy_tac_epv", "chọn mô hình theo EPV")):
            co = [q.get(khoa) for _pt, q in goc]
            if not co or not all(co):
                continue
            khai = m.get(khoa)
            khop = bool(khai) and (khoa != "bien_thua" or not isinstance(khai, dict) or any(
                set(khai.get("bien") or []) == set(q.get("bien") or []) and khai.get("toi_thieu") == q.get("toi_thieu")
                for q in co if isinstance(q, dict)))
            if not khop:
                loi.append(f"{pid}: mô hình được chẩn đoán ({goc[0][0].get('id')}) có quy tắc {ten} mà phép chẩn đoán "
                           f"{'khai khác' if khai else 'không khai'}, nên sẽ chạy trên một bộ biến khác với mô hình — "
                           f"khai cau_hinh.{khoa} giống mô hình đó")
    return loi


_KHONG_TIDWELL_RE = re.compile(r"không\s+(?:dùng|làm|chạy|áp dụng|kiểm)[^.;]{0,40}tidwell")


def kiem_box_tidwell_sap(ds: list, sap) -> list[str]:
    """SAP nêu Box–Tidwell mà không phân tích nào của đặc tả làm phép đó ⇒ LỖI (26/12/2026). Lời hứa này nằm trong ô giả
    định, không có gạch đầu dòng riêng, nên phép đối chiếu phủ từng mục không thấy."""
    if not any("tidwell" in x and not _KHONG_TIDWELL_RE.search(x) for x in _dong_sap(sap, tuple("23456789"))):
        return []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) and isinstance(pt.get("tham_so"), dict) else {}
        if ts.get("loai_bo_sung") == "chan_doan_logistic" or (
                isinstance(pt, dict) and any("tidwell" in n.casefold() for n in neo_cua(pt))):
            return []
    return ["SAP nêu phép Box–Tidwell nhưng không phân tích nào của đặc tả làm phép đó — thêm phân tích loai_bo_sung "
            "«chan_doan_logistic» cho mô hình logistic hai mức"]


#: «… phân tích đơn biến (Bảng 3.5), mức có dưới 60 phiếu được gộp …» — dấu chấm nằm giữa hai chữ số không cắt câu
_GOP_DON_BIEN_RE = re.compile(r"đơn biến(?:[^.;]|(?<=\d)\.(?=\d)){0,160}?(?:dưới|ít hơn)\s+(\d+)\s+"
                              r"(?:phiếu|người|quan sát|hồ sơ|ca)(?:[^.;]|(?<=\d)\.(?=\d)){0,60}?gộp")


def kiem_gop_muc_don_bien_sap(ds: list, sap) -> list[str]:
    """SAP §3 định ngưỡng gộp mức thưa cho bảng đơn biến thì MỌI bảng đơn biến có yếu tố phân loại phải khai
    `gop_muc_thua` đúng ngưỡng (26/12/2026). Quy tắc này từng chỉ là lời hứa: bảng đơn biến không nhận khoá nào để gộp,
    và không chốt nào báo."""
    nguong = next((int(m.group(1)) for x in _dong_sap(sap, ("3",)) if (m := _GOP_DON_BIEN_RE.search(x))), None)
    loi: list[str] = []
    for pt in ds if nguong else []:
        ts = pt.get("tham_so") if isinstance(pt, dict) and isinstance(pt.get("tham_so"), dict) else {}
        ch = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}
        if ts.get("loai_bo_sung") != "don_bien" or not ch.get("yeu_to_phan_loai"):
            continue
        gop = ch.get("gop_muc_thua") if isinstance(ch.get("gop_muc_thua"), dict) else {}
        khai = sorted({q.get("toi_thieu") for q in gop.values() if isinstance(q, dict)}, key=str)
        if khai != [nguong]:
            loi.append(f"{pt.get('id')}: SAP §3 gộp mức dưới {nguong} ở bảng đơn biến nhưng đặc tả khai "
                       f"{'ngưỡng ' + ', '.join(map(str, khai)) if khai else 'không có gop_muc_thua'}")
    return loi


def _viet_quy_tac(q) -> str:
    return json.dumps(q, ensure_ascii=False, sort_keys=True) if q else "(không có)"


def _lam_duoc_quy_tac_cum(loai: str, quy_tac: dict) -> bool:
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    return PSB.lam_duoc_quy_tac_cum(loai, quy_tac)


def _bien_da_khai(d: Path) -> set[str]:
    """Tên thường của mọi biến nhập và biến phái sinh đề tài đã khai (từ điển + công thức phái sinh)."""
    import neo_xuyen_cong as NXC  # noqa: PLC0415

    return set(NXC.dinh_nghia_bien(d, d.name))


def _ten_bien_du_lieu(d: Path) -> set[str]:
    """Tên thường của mọi cột mà bộ dữ liệu phân tích có thể có: biến đã khai và cột ô chọn `ten___mã` của từ điển. Chưa
    có từ điển lẫn bộ biến riêng ⇒ rỗng (chưa đủ căn cứ để nói một tên là sai)."""
    if not any((d / t).is_file() for t in (f"G5_REDCap_dictionary_{d.name}.csv", "_bo-bien-rieng.csv")):
        return set()
    return _bien_da_khai(d) | set(NM.loai_bien_tu_dien(d, d.name))


def bien_gan_sap(sap, bien_da_khai: set[str]) -> list[str] | None:
    """Biến SAP §6 nêu ở dòng «Biến đưa vào mô hình imputation/gán» mà đề tài có khai; None khi SAP không có dòng đó.
    """
    dong = [x for x in _dong_sap(sap, ("6",)) if re.search(r"biến đưa vào mô hình (?:imputation|gán)", x)]
    if not dong:
        return None
    return list(dict.fromkeys(t for x in dong for t in re.findall(r"`([^\W\d]\w*)`", x) if t in bien_da_khai))


_LOC_BANG = re.compile(r"(?<![\w.])([A-Za-z_]\w*)\s*==\s*"
                       r"(?:-?\d+(?:\.\d+)?\b(?!\s*[-+*/%])|'[^']*'|\"[^\"]*\")")


def _bien_hang_theo_loc(loc) -> set[str]:
    """Biến bị điều kiện lọc giữ ở đúng một giá trị (`bien == so` hoặc `bien == 'chữ'`, nối bằng `and`/`&`). Có `or`,
    `|`, `not`, `~` ⇒ không suy ra gì: rỗng."""
    v = str(loc or "")
    if re.search(r"\bor\b|\||\bnot\b|~", v):
        return set()
    return {m.casefold() for m in _LOC_BANG.findall(v)}


def _nguon_gan_thu_dong(d: Path, ds: list, sap) -> dict[str, set[str]]:
    """{biến phái sinh (tên thường): cột nguồn có nhánh} của mọi biến mô hình, CHỈ khi SAP §6 nói rõ «gán thụ động».

    23/12/2026: SAP nêu cột nguồn (`hba1c_gt`) của biến phái sinh đang ở trong mô hình (`hba1c_3muc`). Bộ máy gán đúng
    cột nguồn đó rồi tính lại biến phái sinh ở mỗi vòng, nên không khai nó thành biến phụ trợ. Không đọc được từ điển ⇒
    rỗng: phép đối chiếu vẫn đòi khai."""
    if not any("gán thụ động" in x for x in _dong_sap(sap, ("6",))):
        return {}
    ten = [x for pt in ds if isinstance(pt, dict) and isinstance(pt.get("tham_so"), dict)
           for x in [pt["tham_so"].get("group"), *(pt["tham_so"].get("covariates") or [])] if isinstance(x, str)]
    try:
        kh = BPS.ke_hoach_gan_thu_dong(d, d.name, ten, set())
    except (BPS.TuChoi, BPS.KhongDoDuoc, BPS.LoiCongThuc):
        return {}
    return {t.casefold(): {c.casefold() for c in ng if c in kh.nhanh} for t, ng in kh.nguon_cua.items()} if kh else {}


def can_mat_theo_doi(d: Path, ds: list) -> dict[str, list[str]]:
    """{mã phân tích: biến «đã tới lần đo» phải khai ở `mat_theo_doi`} (23/12/2026).

    Kết cục chính nhập trực tiếp mang nhánh «[theo_doi_t6] = '1'» và SAP gán đa trị ⇒ người ngoài nhánh là THIẾU. Một
    kết cục khác tính từ cột nguồn mang ĐÚNG nhánh đó (định nghĩa thay thế, kết cục phụ) phải xử lý họ cùng cách; không
    khai thì bộ gán coi là «không áp dụng» và chỉ ra ước lượng ca đầy đủ. Biến đã bị `loc` cố định không cần khai."""
    gan = [pt for pt in ds if isinstance(pt, dict) and isinstance(pt.get("tham_so"), dict)
           and _la_so_duong(pt["tham_so"].get("n_imputations")) and pt["tham_so"].get("outcome")]
    chinh = [pt["tham_so"]["outcome"] for pt in gan if pt.get("vai") == "chinh"]
    try:
        nhanh = BPS.doc_danh_muc_tu_dien(d, d.name).nhanh if chinh else {}
        goc = {" ".join(nhanh[y].split()): BPS.cot_cua_nhanh(nhanh[y]) for y in chinh if nhanh.get(y)}
        kh = BPS.ke_hoach_gan_thu_dong(d, d.name, [pt["tham_so"]["outcome"] for pt in gan], set()) if goc else None
    except (BPS.TuChoi, BPS.KhongDoDuoc, BPS.LoiCongThuc, OSError):
        return {}  # không đọc được từ điển: các phép kiểm khác báo; G6-AUTO-13 vẫn bắt lượt gán hỏng
    ra: dict[str, list[str]] = {}
    for pt in gan if kh else []:
        ts = pt["tham_so"]
        ds_nhanh = [" ".join(kh.nhanh.get(ng, "").split()) for ng in kh.nguon_cua.get(ts["outcome"], [])]
        cot = [c for bt in ds_nhanh for c in goc.get(bt, [])
               if not re.search(rf"\b{re.escape(c)}\b", str(ts.get("loc") or ""))]
        if thieu := [c for c in dict.fromkeys(cot) if c not in (ts.get("mat_theo_doi") or [])]:
            ra[str(pt.get("id"))] = thieu
    return ra


def _la_so_duong(m) -> bool:
    return isinstance(m, int) and not isinstance(m, bool) and m > 0


def dien_mat_theo_doi(d: Path, ds: list) -> list[str]:
    """Điền `mat_theo_doi` khi soạn đặc tả (`can_mat_theo_doi`); trả mã phân tích đã điền."""
    can = can_mat_theo_doi(d, ds)
    for pt in ds:
        if isinstance(pt, dict) and str(pt.get("id")) in can:
            ts = pt["tham_so"]
            ts["mat_theo_doi"] = [*(ts.get("mat_theo_doi") or []), *can[str(pt["id"])]]
    return list(can)


def _goc_ket_cuc_phoi_nhiem(ds: list) -> dict[str, set[str]]:
    """{outcome, event, time, group: tên biến (thường) của các phân tích chính}."""
    return {k: {str(pt["tham_so"].get(k)).casefold() for pt in ds if isinstance(pt, dict) and pt.get("vai") == "chinh"
                and isinstance(pt.get("tham_so"), dict) and pt["tham_so"].get(k)}
            for k in ("outcome", "event", "time", "group")}


def _bien_gan_con_thieu(pt: dict, goc: dict[str, set[str]], neu: list[str] | None,
                        thu_dong: dict[str, set[str]] | None = None) -> tuple[list[str], list[str]]:
    """(biến SAP §6 nêu mà mô hình phân tích của `pt` chưa có, phần trong đó phải khai ở `bien_phu_tro_gan`)."""
    ts = pt["tham_so"]
    n = (ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}) if ts.get("loai_bo_sung") else ts
    co = {str(x).casefold() for x in [n.get("outcome"), n.get("event"), n.get("time"), n.get("group"), n.get("x"),
                                      n.get("z"), *(n.get("covariates") or [])] if x}
    co |= {c for b in list(co) for c in (thu_dong or {}).get(b, ())}
    can = [x for x in neu or [] if x not in co]
    thay = {x for k, cu in goc.items() if n.get(k) and str(n[k]).casefold() not in cu for x in cu} if pt.get(
        "vai") == "do_nhay" else set()
    hang = _bien_hang_theo_loc(ts.get("loc"))
    return can, [x for x in can if x not in thay and x not in hang]


def dien_bien_phu_tro_gan(ds: list, sap, bien_da_khai: set[str],
                          thu_dong: dict[str, set[str]] | None = None) -> list[str]:
    """Điền `bien_phu_tro_gan` cho mỗi phân tích so sánh có gán đa trị mà còn để trống: đúng các biến SAP §6 nêu mà mô
    hình phân tích chưa có (23/12/2026 — kết cục phụ và phân tích thô vẫn gán bằng mô hình SAP đã khoá). Trả mã phân
    tích đã điền. Dùng khi soạn đặc tả; `kiem_bien_gan_sap` vẫn kiểm lại."""
    neu, goc, ra = bien_gan_sap(sap, bien_da_khai), _goc_ket_cuc_phoi_nhiem(ds), []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict) or ts.get("loai_bo_sung") or ts.get("loai_dac_thu") or not (
                ts.get("outcome") or ts.get("event")):
            continue
        m = ts.get("n_imputations")
        if isinstance(m, bool) or not isinstance(m, int) or m <= 0 or ts.get("bien_phu_tro_gan"):
            continue
        if phai_khai := _bien_gan_con_thieu(pt, goc, neu, thu_dong)[1]:
            ts["bien_phu_tro_gan"] = phai_khai
            ra.append(str(pt.get("id")))
    return ra


def kiem_bien_gan_sap(ds: list, sap, bien_da_khai: set[str], thu_dong: dict[str, set[str]] | None = None) -> list[str]:
    """Lỗi đặc tả ↔ biến của mô hình GÁN đa trị SAP §6 (22/12/2026 — BTM: SAP đưa `vao_truoc_0107` vào mô hình gán nhưng
    bộ máy chỉ gán bằng biến của mô hình phân tích). Phân tích khai gán đa trị phải khai `bien_phu_tro_gan` = đúng các
    biến SAP nêu mà mô hình phân tích chưa có; khai biến SAP không nêu cũng là lệch.
    Độ nhạy ĐỔI ĐỊNH NGHĨA kết cục/phơi nhiễm: biến cũ của phân tích chính đã được định nghĩa mới THAY, nên không đòi
    khai nó làm biến phụ trợ (chỉ vai `do_nhay`; kết cục phụ vẫn phải khai đủ biến SAP nêu).
    Biến mà `loc` giữ ở MỘT giá trị (vd «chỉ người không dùng chống đông») là hằng trong mẫu phân tích, không mang thông
    tin cho mô hình gán ⇒ cũng không đòi khai. `thu_dong` (`_nguon_gan_thu_dong`): cột nguồn mà bộ máy đã gán khi biến
    phái sinh của nó ở trong mô hình."""
    neu = bien_gan_sap(sap, bien_da_khai)
    goc = _goc_ket_cuc_phoi_nhiem(ds)
    loi: list[str] = []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        ch = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}
        khai = [str(x).casefold() for x in ts.get("bien_phu_tro_gan") or []]
        m = ch.get("mi") if ts.get("loai_bo_sung") else ts.get("n_imputations")
        if isinstance(m, bool) or not isinstance(m, int) or m <= 0:
            if khai:
                loi.append(f"{pt.get('id')}: khai bien_phu_tro_gan nhưng không khai số bộ gán đa trị")
            continue
        can, phai_khai = _bien_gan_con_thieu(pt, goc, neu, thu_dong)
        if thieu := [x for x in phai_khai if x not in khai]:
            loi.append(f"{pt.get('id')}: SAP §6 đưa {', '.join(f'`{x}`' for x in thieu)} vào mô hình gán đa trị nhưng "
                       + ("phân tích này chưa nhận biến phụ trợ — không chạy với mô hình gán khác SAP"
                          if ts.get("loai_bo_sung") else "đặc tả chưa khai ở bien_phu_tro_gan — lệch SAP"))
        if thua := [x for x in khai if x not in can]:
            loi.append(f"{pt.get('id')}: bien_phu_tro_gan khai {', '.join(thua)} mà SAP §6 không nêu cho mô hình gán — "
                       "lệch SAP")
    return loi


#: «nếu tỷ lệ người thiếu … vượt 20% thì m bằng tỷ lệ này làm tròn lên»
_M_THEO_THIEU_RE = re.compile(r"tỷ lệ[^.;]{0,60}thiếu[^.;]{0,80}thì m bằng tỷ lệ")

#: Hai mốc độ nhạy của SAP §9: số điểm phần trăm mà tỷ lệ chênh, và số % mà tỷ số đổi (cùng câu với «đổi chiều»)
_MOC_TY_LE_RE = re.compile(r"tỷ lệ chênh từ\s+(\d+(?:[.,]\d+)?)\s*điểm phần trăm")
_MOC_TY_SO_RE = re.compile(r"đổi chiều[^.;]{0,30}hoặc đổi từ\s+(\d+(?:[.,]\d+)?)\s*%")


def moc_do_nhay_sap(sap) -> dict | None:
    """Mốc SAP §9 định trước để nói một kết quả «nhạy với giả định»: {ty_le: điểm phần trăm, ty_so: %}. None khi SAP
    không nêu — bộ máy không tự đặt mốc."""
    dong = _dong_sap(sap, ("9",))
    ra = {}
    for khoa, mau in (("ty_le", _MOC_TY_LE_RE), ("ty_so", _MOC_TY_SO_RE)):
        if m := next((m for x in dong if (m := mau.search(x))), None):
            ra[khoa] = float(m.group(1).replace(",", "."))
    return ra or None


def kiem_moc_do_nhay_sap(ds: list, sap) -> tuple[list[str], list[str]]:
    """(lỗi, cảnh báo) đặc tả ↔ mốc độ nhạy của SAP §9: khai `so_voi` mà SAP không nêu mốc ⇒ lỗi; SAP nêu mốc mà một độ
    nhạy có ước lượng so được lại không khai so với phân tích nào ⇒ cảnh báo (vd chỉ báo số người)."""
    moc = moc_do_nhay_sap(sap)
    co = [pt for pt in ds if isinstance(pt, dict) and pt.get("vai") == "do_nhay"
          and isinstance(pt.get("tham_so"), dict)]
    if moc is None:
        return [f"{pt.get('id')}: khai so_voi nhưng SAP §9 không nêu mốc «nhạy với giả định»" for pt in co
                if pt.get("so_voi")], []
    thieu = [str(pt.get("id")) for pt in co if not pt.get("so_voi")
             and pt["tham_so"].get("loai_bo_sung") != "poisson_chia_nhom"]  # loại này tự so với mô hình tuyến tính
    return [], ([f"SAP §9 nêu mốc «nhạy với giả định» nhưng {len(thieu)} phân tích độ nhạy chưa khai so_voi: "
                 f"{', '.join(thieu)} — chỉ hợp lý khi phân tích đó không có ước lượng để so"] if thieu else [])


def kiem_du_lieu_thieu_sap(ds: list, sap) -> list[str]:
    """Lỗi đặc tả ↔ chiến lược dữ liệu thiếu của hợp đồng SAP §6 (23/11/2026 — một trong các lệch G6↔G7: «phân tích
    chính khi gán đa trị»). Chỉ bắt mâu thuẫn RÕ: SAP chốt phân tích chính là ca đầy đủ mà phân tích CHÍNH khai
    `n_imputations` > 0; SAP chốt gán đa trị là phân tích chính mà phân tích CHÍNH khai `n_imputations` = 0; SAP khai số
    bộ gán m (hoặc m tối thiểu) mà một phân tích khai số bộ khác. 23/12/2026: SAP chốt gán đa trị mà phân tích CHÍNH (so
    sánh nhóm trên một kết cục; 24/12/2026: cả mô hình Cox) để trống `n_imputations` ⇒ lỗi — bản thảo trình ca đầy đủ
    làm kết quả chính. Các trường hợp khác để trống ⇒ engine mặc định, không phải mâu thuẫn."""
    dlt = _noi_dung(sap).get("du_lieu_thieu") or {}
    theo_thieu = bool(_M_THEO_THIEU_RE.search(str(dlt.get("chien_luoc") or "").casefold()))
    loi: list[str] = []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        if ts.get("n_imputations") is None:
            if (pt.get("vai") == "chinh" and dlt.get("phan_tich_chinh") == "mi"
                    and (ts.get("outcome") or ts.get("time"))
                    and not any(ts.get(k) for k in ("loai_dac_thu", "loai_bo_sung"))):
                loi.append(f"{pt.get('id')}: SAP §6 chốt gán đa trị (MI) cho phân tích chính nhưng đặc tả không khai "
                           f"n_imputations — khai {dlt.get('m') or 'số bộ gán của SAP'}; để trống thì bản thảo trình "
                           "ca đầy đủ làm kết quả chính")
            continue
        n = ts.get("n_imputations")
        if not isinstance(n, int) or isinstance(n, bool):
            continue
        if pt.get("vai") == "chinh" and dlt.get("phan_tich_chinh") == "complete_case" and n > 0:
            loi.append(f"{pt.get('id')}: SAP §6 chốt phân tích CHÍNH là ca đầy đủ (complete case) nhưng đặc tả khai "
                       f"n_imputations = {n} — phân tích chính sẽ là gán đa trị, lệch SAP")
        elif pt.get("vai") == "chinh" and dlt.get("phan_tich_chinh") == "mi" and n == 0:
            loi.append(f"{pt.get('id')}: SAP §6 chốt gán đa trị (MI) cho phân tích chính nhưng đặc tả khai "
                       "n_imputations = 0 (ca đầy đủ) — lệch SAP; ca đầy đủ là phân tích độ nhạy")
        m = dlt.get("m")
        if n > 0 and isinstance(m, int) and dlt.get("phuong_phap") in ("mi", "complete_case") and (
                n < m if dlt.get("m_toi_thieu") else n != m):
            loi.append(f"{pt.get('id')}: SAP §6 khai m {'≥' if dlt.get('m_toi_thieu') else '='} {m} bộ gán đa trị "
                       f"nhưng đặc tả khai n_imputations = {n}")
        if n > 0 and theo_thieu != bool(ts.get("n_imputations_theo_thieu")):
            loi.append(f"{pt.get('id')}: " + (
                "SAP §6 định m tăng theo tỷ lệ người thiếu dữ liệu nhưng đặc tả chưa khai n_imputations_theo_thieu"
                if theo_thieu else "đặc tả khai n_imputations_theo_thieu mà SAP §6 không định m theo tỷ lệ thiếu")
                + " — lệch SAP")
    return loi


#: SAP §6 định cách gán theo loại biến: hồi quy logistic cho biến hai mức (đủ để phân biệt với so khớp ở mọi biến)
_GAN_THEO_LOAI_RE = re.compile(
    r"(?:hai mức|nhị phân|hai giá trị)[^.;]{0,60}\b(?:gán|bằng|dùng)\b[^.;]{0,40}\b(?:logistic|logreg)"
    r"|\b(?:logistic|logreg)\b[^.;]{0,30}\bcho\b[^.;]{0,30}(?:hai mức|nhị phân|hai giá trị)")


def gan_theo_loai_sap(sap) -> bool:
    """Câu chiến lược dữ liệu thiếu của SAP §6 có định gán theo loại biến không."""
    import unicodedata  # noqa: PLC0415

    cl = str((_noi_dung(sap).get("du_lieu_thieu") or {}).get("chien_luoc") or "")
    cl = unicodedata.normalize("NFC", cl).casefold()
    return any(not HD.bi_phu_dinh(cl, m.start()) for m in _GAN_THEO_LOAI_RE.finditer(cl))


def kiem_cach_gan_sap(ds: list, sap) -> list[str]:
    """Lỗi đặc tả ↔ cách gán dữ liệu thiếu của SAP §6 (29/12/2026), hai chiều, ở MỌI phân tích có gán đa trị: SAP định
    gán theo loại biến mà đặc tả không khai thì bộ máy gán mọi biến bằng so khớp trung bình dự đoán, khác kế hoạch đã
    khoá mà không dấu hiệu nào trên bảng; đặc tả khai mà SAP không định là tự chọn cách gán ngoài kế hoạch."""
    can, loi = gan_theo_loai_sap(sap), []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        noi, khoa_m = ((ts.get("cau_hinh") or {}, "mi") if ts.get("loai_bo_sung") else (ts, "n_imputations"))
        if not isinstance(noi, dict) or not _la_so_duong(noi.get(khoa_m)):
            continue
        khai = noi.get("cach_gan") == GTL.THEO_LOAI_BIEN
        if can and not khai:
            loi.append(f"{pt.get('id')}: SAP §6 định gán dữ liệu thiếu theo loại biến (logistic cho biến hai mức) "
                       f"nhưng đặc tả chưa khai cach_gan = {GTL.THEO_LOAI_BIEN} — lượt chạy sẽ gán mọi biến bằng so "
                       "khớp trung bình dự đoán, lệch SAP")
        elif khai and not can:
            loi.append(f"{pt.get('id')}: đặc tả khai cach_gan = {GTL.THEO_LOAI_BIEN} mà SAP §6 không định gán theo "
                       "loại biến — lệch SAP")
    return loi


#: khoá ngưỡng của đặc tả → (câu SAP định ngưỡng, SAP có câu thì phải có phân tích mang khoá) — văn bản đã casefold.
#: Ngưỡng EPV chỉ xét một chiều: nhiều SAP nêu EPV làm mức tham khảo mà không định thứ tự giảm tham số.
_NGUONG_SAP = {
    "quy_tac_epv.nguong": (re.compile(r"\bepv\s*(?:≥|<|dưới)\s*(\d+)"), False),
    "quy_tac_epv.san_it_hon": (
        re.compile(r"ít người hơn\s+(?:có\s+)?(?:từ|dưới|ít nhất|tối thiểu)\s+(\d+)\s+người"), True),
    "quy_tac_epv.thieu_toi_da": (re.compile(r"\bthiếu\s+(?:trên|quá|hơn)\s+(\d+(?:,\d+)?)\s*%"), True),
    "quy_tac_epv.muc_it_nguoi": (re.compile(r"\bmức\s+(?:có\s+)?dưới\s+(\d+)\s+người"), True),
    "mau_so_toi_thieu": (re.compile(r"\b(?:mẫu số|nhóm)[^.;]{0,15}\b(?:dưới|ít hơn)\s+(\d+)\s+người[^.;]{0,30}"
                                    r"(?:báo số|n/n)"), True),
    "mau_so_mo_ta": (re.compile(r"\btừ\s+\d+\s+đến dưới\s+(\d+)\s+người[^.;]{0,60}mô tả"), True),
    "nguong_do_lech": (re.compile(r"trị tuyệt đối của độ lệch[^.;]{0,20}\bdưới\s+(\d+(?:,\d+)?)"), True),
}


def nguong_sap(sap) -> dict[str, set[float]]:
    """{khoá đặc tả: các con số SAP định cho khoá đó}, đọc ở mọi § của hợp đồng SAP (tỷ lệ % đổi về 0–1)."""
    vb = "\n".join(_dong_sap(sap, tuple(_noi_dung(sap).get("muc") or {})))
    vb = _GOP_DON_BIEN_RE.sub(" ", vb)  # ngưỡng gộp của bảng đơn biến có chốt riêng, không phải ngưỡng chọn mô hình
    return {k: {float(m.replace(",", ".")) / (100 if k.endswith("thieu_toi_da") else 1) for m in mau.findall(vb)}
            for k, (mau, _) in _NGUONG_SAP.items()}


def kiem_nguong_sap(ds: list, sap) -> list[str]:
    """Lỗi khi con số ngưỡng của đặc tả không phải con số SAP viết (23/12/2026).

    Vì sao: cụm neo chỉ báo SAP ĐỔI câu, không báo đặc tả khai một con số khác câu đó ngay từ đầu — loại lệch G4↔G6 mà
    chủ nhiệm nhắc nhiều lần. Hai chiều: đặc tả khai ngưỡng SAP không viết ⇒ lỗi; SAP viết ngưỡng mà không phân tích nào
    mang ⇒ lỗi (kể cả khi hai § của SAP nêu hai con số khác nhau)."""
    co_sap = nguong_sap(sap)
    dung: dict[str, dict[float, list[str]]] = {k: {} for k in _NGUONG_SAP}
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        ch = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}
        for khoa in _NGUONG_SAP:
            goc, _, con = khoa.partition(".")
            for nguon in (ts, ch):
                v = nguon.get(goc)
                v = v.get(con) if con and isinstance(v, dict) else None if con else v
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    dung[khoa].setdefault(float(v), []).append(str(pt.get("id")))
    loi = []
    for khoa, (_, hai_chieu) in _NGUONG_SAP.items():
        viet = ", ".join(f"{x:g}" for x in sorted(co_sap[khoa])) or "không có câu nào"
        loi += [f"{khoa} = {v:g} ({', '.join(ids[:4])}{'…' if len(ids) > 4 else ''}) không phải ngưỡng SAP viết "
                f"(SAP: {viet})" for v, ids in sorted(dung[khoa].items()) if v not in co_sap[khoa]]
        if hai_chieu:
            loi += [f"SAP định ngưỡng {v:g} cho {khoa} nhưng không phân tích nào của đặc tả mang con số đó"
                    for v in sorted(co_sap[khoa] - set(dung[khoa]))]
    return loi


def seed_sap_so(sap) -> int | None:
    """Hạt giống SAP §10 ĐÃ CHỐT (số nguyên) đọc từ hợp đồng SAP — None khi SAP chưa chốt hoặc không đọc được."""
    v = (_noi_dung(sap).get("seed_sap") or {}).get("gia_tri")
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _hat_giong_khai(ts: dict) -> list[tuple[str, object]]:
    """Các chỗ đặc tả khai hạt giống: tham_so.hat_giong (engine) và tham_so.cau_hinh.hat_giong (phân tích bổ sung)."""
    ra: list[tuple[str, object]] = []
    if "hat_giong" in ts:
        ra.append(("hat_giong", ts["hat_giong"]))
    ch = ts.get("cau_hinh")
    if isinstance(ch, dict) and "hat_giong" in ch:
        ra.append(("cau_hinh.hat_giong", ch["hat_giong"]))
    return ra


def kiem_hat_giong_sap(ds: list, sap) -> list[str]:
    """Lỗi đặc tả ↔ hạt giống SAP §10 (30/11/2026). SAP §10 chốt MỘT hạt giống dùng chung cho mọi thủ tục ngẫu nhiên
    (gán đa trị, bootstrap, mô phỏng) ⇒ phân tích khai `hat_giong` (ở tham_so hoặc cau_hinh) KHÁC hạt giống đó ⇒ LỖI:
    kết quả sẽ không tái lập được theo SAP. Phân tích không khai thì `chay` tự dùng hạt giống SAP (ap_hat_giong_sap).
    SAP chưa chốt hạt giống ⇒ không đòi (G4 và G6-AUTO-02 lo phần khai)."""
    seed = seed_sap_so(sap)
    if seed is None:
        return []
    loi: list[str] = []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        for noi, v in _hat_giong_khai(ts):
            if isinstance(v, int) and not isinstance(v, bool) and v != seed:
                loi.append(f"{pt.get('id')}: {noi} = {v} nhưng SAP §10 chốt hạt giống {seed} dùng chung cho mọi thủ "
                           f"tục ngẫu nhiên — khai đúng {seed}, hoặc bỏ trống để `chay` tự dùng hạt giống SAP")
    return loi


def ap_hat_giong_sap(pt: dict, seed: int | None) -> tuple[dict, dict | None]:
    """Điền hạt giống SAP §10 cho phân tích KHÔNG khai hạt giống, trước khi chạy (30/11/2026). Trước đây vắng hạt giống
    thì mỗi công cụ dùng hạt giống mặc định của riêng nó (engine HAT_GIONG_MI, phân tích bổ sung 1) — khác SAP.
    Áp cho run_stats_analysis (`--hat-giong`: gán đa trị, KTC bootstrap theo cụm), phân tích bổ sung có tuỳ chọn
    hat_giong và phân tích đặc thù có tuỳ chọn hat_giong (dự báo: bootstrap lạc quan; kinh tế: bootstrap chi phí–hiệu
    quả). PLS-SEM và phân tích nhân tố tự đọc hạt giống SAP; định tính không có thủ tục ngẫu nhiên.
    Trả (phân tích để chạy, ghi nhận {gia_tri, nguon}) — ghi nhận None khi không có hạt giống nào được dùng."""
    ts = pt.get("tham_so") or {}
    if any(ts.get(k) for k in ("pls_sem", "phan_tich_nhan_to", "bang_chung")):
        return pt, None
    khai = _hat_giong_khai(ts)
    if khai:
        return pt, {"gia_tri": khai[0][1], "nguon": "đặc tả"}
    if seed is None:
        return pt, None
    if ts.get("loai_bo_sung"):
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        tuy_chon = PSB.LOAI.get(ts["loai_bo_sung"], ((), ()))[1]
        if "hat_giong" not in tuy_chon or not isinstance(ts.get("cau_hinh"), dict):
            return pt, None
        ts_moi = {**ts, "cau_hinh": {**ts["cau_hinh"], "hat_giong": seed}}
    elif ts.get("loai_dac_thu"):
        import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

        if "hat_giong" not in PTD.LOAI_TUY_CHON.get(ts["loai_dac_thu"], ()):
            return pt, None
        ts_moi = {**ts, "hat_giong": seed}
    else:
        ts_moi = {**ts, "hat_giong": seed}
    return {**pt, "tham_so": ts_moi}, {"gia_tri": seed, "nguon": "SAP §10"}


def _quan_the_rieng() -> tuple:
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    return PSB.QUAN_THE_RIENG


def gate_cua(pt: dict) -> str:
    return "G6" if pt.get("vai") == "chinh" else f"G6_{pt['id']}"


def voi_hiep_bien_so(pt: dict, nhan: dict) -> dict:
    """Thêm vào phân tích `run_stats_analysis` các hiệp biến mà `kiem` đã nhận là SỐ (từ điển nói số/đếm, hoặc SAP giữ
    dạng số) — bộ máy đòi khai mọi hiệp biến mã số 3–10 mức. Chỉ biến còn trong mô hình; đặc tả không bị sửa."""
    ts = pt.get("tham_so") or {}
    if any(ts.get(k) for k in KHOA_DAC_BIET):
        return pt
    so = [c for c in dict.fromkeys([*(ts.get("hiep_bien_so") or []), *(nhan.get(str(pt.get("id"))) or [])])
          if c in (ts.get("covariates") or []) and c not in (ts.get("hiep_bien_phan_loai") or [])]
    return dict(pt, tham_so={**{k: v for k, v in ts.items() if k != "hiep_bien_so"},
                             **({"hiep_bien_so": so} if so else {})})


def doi_so_run_stats(pt: dict) -> list[str]:
    ds: list[str] = []
    for k, v in (pt.get("tham_so") or {}).items():
        co, kieu = THAM_SO[k]
        if co is None:  # xử lý trước khi chạy (bien_thua) — không thành cờ
            continue
        if kieu in ("cau_hinh", "quy_tac_cum", "dich_mnar"):
            ds += [co, json.dumps(v, ensure_ascii=False, sort_keys=True)]
            continue
        if kieu == "bat_tat":
            ds += [co] if v else []
            continue
        if kieu in ("ds", "xu_ly_gd"):
            ds += [co, ",".join(v)]
        elif kieu in ("ds_so", "ds_moc", "ds_nguong"):  # repr giữ đủ chữ số — mốc không bị làm tròn khi qua dòng lệnh
            ds += [co, ",".join(repr(float(x)) for x in v)]
        elif kieu == "ds_rieng":
            ds += [co, *v]
        elif kieu in ("so", "nguyen"):
            ds += [co, format(v, "g") if isinstance(v, float) else str(v)]
        elif kieu == "ty_le_mo":  # repr giữ đủ chữ số của p0
            ds += [co, repr(float(v))]
        else:
            ds += [co, str(v)]
    if any(x.startswith("--i-confirm") for x in ds):  # rào cứng: không bao giờ ghi đè cổng
        raise TuChoi("cờ ghi đè cổng bị cấm")
    return ds


def _uu_tien_gan_da_tri(ra: dict, tom: dict, ts: dict | None, nhom: str | None) -> None:
    """Đặc tả khai `n_imputations` > 0 ⇒ ước lượng của lượt là số GỘP RUBIN; số ca đầy đủ giữ ở `ca_day_du`.

    22/12/2026 (diễn tập BTM): chỉ mục, forest và p đưa vào hiệu chỉnh đa so sánh lấy số ca đầy đủ, còn bản thảo G7 lấy
    số gán đa trị theo SAP ⇒ hai nơi nói hai số cho cùng một phân tích. MI lỗi ⇒ giữ ca đầy đủ và ghi `mi_khong_chay`;
    MI bỏ qua vì không có ô thiếu ⇒ giữ nguyên (ca đầy đủ chính là toàn bộ)."""
    m = (ts or {}).get("n_imputations")
    mi = tom.get("multiple_imputation")
    if isinstance(m, bool) or not isinstance(m, int) or m <= 0 or not isinstance(mi, dict) or mi.get("skipped"):
        return
    if mi.get("error"):
        ra["mi_khong_chay"] = str(mi["error"])[:200]
        return
    if mi.get("khong_hoi_tu"):  # 24/12/2026: số gộp không dùng được mà lượt in ca đầy đủ thì phải nói ra
        ra["mi_khong_chay"] = "mô hình trên các bộ gán không hội tụ"
        return
    for khoa, do in (("poisson_pr", ("PR_adj",)), ("thu_tu", ("OR_adj",)), ("da_bien", ("OR_adj", "beta"))):
        cu = ra.get(khoa)
        if not isinstance(cu, dict):
            continue
        cung_do = [x for x in mi.get("results") or [] if any(x.get(k) is not None for k in do)]
        moi = next((x for x in cung_do if x.get("variable") == cu.get("variable")), None) or \
            (next((x for x in cung_do if nhom and str(x.get("variable", "")).startswith(str(nhom))), None)
             if cu.get("loi") else None)
        if moi is None:
            continue
        ra[khoa] = {**{k: moi[k] for k in ("variable", "OR_adj", "beta", "PR_adj", "CI_95", "p", "khong_ktc",
                                           "chi_mo_ta") if k in moi},
                    **({"ten_ty_so": ten_ty_so(mi)} if mi.get("ten_ty_so") else {}),
                    **({"chi_bien_nhom": True} if cu.get("chi_bien_nhom") else {}),
                    "gan_da_tri": int(mi.get("n_imputations") or m),
                    "ca_day_du": {k: v for k, v in cu.items() if k != "variable"}}


def _ty_so_tho(tom: dict, ra: dict) -> dict | None:
    """30/12/2026 — RR hoặc PR THÔ của biến nhóm (Poisson vững một biến, khối `poisson_pr.tho`) để hình rừng và bảng đặt
    cạnh số hiệu chỉnh cùng thước đo; trước đó chỉ mục chỉ có OR thô. Mô hình chính vốn chỉ có biến nhóm ⇒ None. Tóm tắt
    của lượt chạy cũ (chưa có `day_du`) ⇒ None: chỉ mục cũ tính lại vẫn ra đúng khối đã ghi."""
    hc = ra.get("poisson_pr")
    if not isinstance(hc, dict) or hc.get("loi") or hc.get("chi_bien_nhom"):
        return None
    r = next((x for x in (tom.get("poisson_pr") or {}).get("tho") or [] if x.get("variable") == hc.get("variable")), {})
    if r.get("PR") is None or not r.get("CI_95") or "day_du" not in r:
        return None
    return {"ten": ten_ty_so(tom["poisson_pr"]), "uoc_luong": r["PR"], "CI_95": r["CI_95"], "p": r.get("p"),
            "nguon": "Poisson sai số vững, chỉ biến nhóm"}


def _chi_co_bien_nhom(tom: dict, mh: dict, nhom: str | None) -> bool:
    """Mô hình của lượt chỉ có biến nhóm ⇒ ước lượng CHƯA hiệu chỉnh. Mô hình Poisson ghi danh sách biến; mô hình khác
    đọc danh sách hiệp biến của lượt chạy (đã trừ hiệp biến hằng sau lọc). Tóm tắt không khai danh sách ⇒ False.

    24/12/2026: luật cũ chỉ biết mô hình Poisson, nên so sánh tác hại của mười một thử nghiệm và mười hai phân tích
    đơn biến (hồi quy logistic, tuyến tính không hiệp biến) vào chỉ mục và hình tổng hợp dưới nhãn «hiệu chỉnh»."""
    if mh.get("nhom_bien"):
        return set(mh["nhom_bien"]) == {nhom}
    return (tom.get("dac_ta_phan_tich") or {}).get("covariates") == []


#: cách tính của mô hình biến cố hiếm, in cạnh ước lượng
_CHU_BIEN_CO_HIEM = {"firth": "hồi quy logistic phạt Firth", "firth_dk": "hồi quy có điều kiện phạt Firth",
                     "firth_bootstrap_cum": "hồi quy logistic phạt Firth, KTC bootstrap theo cụm"}


def _uoc_luong_bien_co_hiem(ra: dict, tom: dict, nhom: str | None) -> None:
    """Rào EPV chặn hồi quy thường ⇒ ước lượng của lượt là mô hình biến cố hiếm SAP §5 định trước (họ Firth).

    24/12/2026: chỉ mục không đọc khối này nên hình rừng, phép so phân nhóm, câu đối chiếu độ nhạy và p đưa vào hiệu
    chỉnh đa so sánh đều lùi về số thô (bài ghép cặp hiếm: 3,45 thay cho 3,22 đã hiệu chỉnh). Gọi SAU
    `_uu_tien_gan_da_tri`: số gộp của hồi quy thường không thay phương pháp SAP đã chọn cho biến cố hiếm."""
    mh = tom.get("bien_co_hiem") or {}
    if "da_bien" in ra or mh.get("phuong_phap") not in _CHU_BIEN_CO_HIEM or mh.get(NM.KHOA):
        return
    if mh.get("error"):
        ra["da_bien"] = {"loi": mh["error"]}
        return
    kq, hb = mh.get("results") or [], (tom.get("dac_ta_phan_tich") or {}).get("covariates") or []
    # nhóm chữ mang tên «<cột>_<mức>»; hiệp biến «nhom_tuoi» cũng bắt đầu như vậy ⇒ chỉ dò tiền tố khi không có tên đúng
    r = next((x for x in kq if x.get("variable") == nhom), None) or next(
        (x for x in kq if str(x.get("variable", "")).startswith(f"{nhom}_") and x["variable"] not in hb), None)
    if r:
        ra["da_bien"] = {**{k: r.get(k) for k in ("variable", "OR_adj", "CI_95", "p")},
                         "bien_co_hiem": mh["phuong_phap"],
                         **({"chi_bien_nhom": True} if _chi_co_bien_nhom(tom, mh, nhom) else {})}


def _uu_tien_gan_da_tri_cox(ra: dict, tom: dict, ts: dict | None, nhom: str | None) -> None:
    """Cùng luật `_uu_tien_gan_da_tri` cho mô hình Cox (24/12/2026): HR gộp Rubin là số của lượt, HR ca đầy đủ giữ ở
    `ca_day_du`. MI lỗi hoặc không hội tụ thì `_uu_tien_gan_da_tri` đã ghi `mi_khong_chay`."""
    m, mi = (ts or {}).get("n_imputations"), tom.get("multiple_imputation")
    if not _la_so_duong(m) or not isinstance(mi, dict) or mi.get("model") != "cox_mi" or mi.get("khong_hoi_tu"):
        return
    m, co_hb = int(mi.get("n_imputations") or m), (tom.get("dac_ta_phan_tich") or {}).get("covariates")
    if mi.get("cap"):
        ra["hr_cap"] = {"mo_hinh": "hiệu chỉnh" if co_hb else "thô", "cap": mi["cap"],
                        "p_chung": ((mi.get(NM.KHOA) or {}).get("kiem_dinh_chung") or {}).get("p"), "gan_da_tri": m,
                        "ca_day_du": {k: v for k, v in (ra.get("hr_cap") or {}).items() if k in ("cap", "p_chung")}}
    elif co_hb and (r := next((x for x in mi.get("results") or [] if x.get("variable") == nhom), None)):
        ra["hr_hieu_chinh"] = {**{k: r[k] for k in ("HR", "CI_95", "p") if k in r}, "gan_da_tri": m,
                               "ca_day_du": ra.get("hr_hieu_chinh") or {}}


_THUOC_DO_NHOM_CAP = {"OR_adj": "OR hiệu chỉnh", "PR_adj": "PR hiệu chỉnh", "beta": "β hiệu chỉnh"}


def _nhom_cap(tom: dict, ts: dict | None) -> dict | None:
    """Ước lượng của lượt có biến NHÓM PHÂN LOẠI (23/12/2026): mọi nhóm so với nhóm tham chiếu + kiểm định chung, từ
    khối `nhom_phan_loai` của mô hình; đặc tả khai gán đa trị ⇒ lấy khối gộp Rubin, ca đầy đủ giữ ở `ca_day_du` (cùng
    luật `_uu_tien_gan_da_tri`). None ⇒ nhóm không phải phân loại, đọc một hệ số như trước."""
    def rut(khoi: dict) -> dict:
        do = next((k for k in _THUOC_DO_NHOM_CAP if any(c.get(k) is not None for c in khoi["cap"])), None)
        kd = khoi.get("kiem_dinh_chung") or {}
        return {"thuoc_do": _THUOC_DO_NHOM_CAP.get(do), "tham_chieu": khoi["tham_chieu"],
                "cap": [{"nhom": c["nhom"], "chuan": c["chuan"], "uoc_luong": c.get(do) if do else None,
                         **{k: c[k] for k in ("CI_95", "p", "khong_ktc", "chi_mo_ta") if k in c}}
                        for c in khoi["cap"]], "kiem_dinh_chung": kd, "p_chung": kd.get("p")}

    for khoa in ("poisson_pr", "ordinal", "multivariate", "bien_co_hiem"):
        khoi = (tom.get(khoa) or {}).get(NM.KHOA)
        if not khoi:
            continue
        ra = {"mo_hinh": khoa} | rut(khoi)
        m, mi = (ts or {}).get("n_imputations"), tom.get("multiple_imputation") or {}
        if khoa == "bien_co_hiem":  # phương pháp SAP chọn cho biến cố hiếm; số gộp của hồi quy thường không thay nó
            ra["bien_co_hiem"] = tom[khoa].get("phuong_phap")
        elif isinstance(m, int) and not isinstance(m, bool) and m > 0 and mi.get(NM.KHOA) and not mi.get("error"):
            ra |= rut(mi[NM.KHOA]) | {"gan_da_tri": int(mi.get("n_imputations") or m),
                                      "ca_day_du": {k: ra[k] for k in ("cap", "p_chung")}}
        if khoa == "ordinal" and ra["thuoc_do"]:
            ra["thuoc_do"] = "OR chung hiệu chỉnh"
        if khoa == "poisson_pr" and ra["thuoc_do"]:
            ra["thuoc_do"] = f"{ten_ty_so(tom[khoa])} hiệu chỉnh"
        if ra["thuoc_do"] and _chi_co_bien_nhom(tom, tom[khoa], (tom.get("dac_ta_phan_tich") or {}).get("group")):
            ra |= {"chi_bien_nhom": True, "thuoc_do": ra["thuoc_do"].replace(" hiệu chỉnh", " thô")}
        return ra
    return None


def _tom_tat_uoc_luong(tom: dict, ts: dict | None = None) -> dict:
    """Vài ước lượng chính của MỘT lượt (để chỉ mục đọc nhanh) — không thay bảng đầy đủ. `ts` = tham số của đặc tả:
    khai gán đa trị thì ước lượng là số gộp Rubin (`_uu_tien_gan_da_tri`)."""
    ra: dict = {"n_total": tom.get("n_total")}
    if tom.get("loc"):
        ra["loc"] = tom["loc"]
    qc = tom.get("quy_tac_cum") or (tom.get("bo_sung") or {}).get("quy_tac_cum")
    if qc:  # 22/12/2026: SAP đòi báo số cụm, cỡ cụm lớn nhất và hạn chế khi quy tắc ít cụm kích hoạt
        ra["quy_tac_cum"] = {k: qc.get(k) for k in ("cot", "so_cum", "co_cum_lon_nhat", "n", "so_thieu_ma",
                                                     "kich_hoat", "ly_do", "sai_so_chuan", "quy_tac")}
        if qc.get("so_cum_phuong_sai") is not None:  # 23/12/2026 — kiểu «ở mọi số cụm»
            ra["quy_tac_cum"] |= {k: qc.get(k) for k in ("so_cum_phuong_sai", "bien_chi_mo_ta", "ly_do_chi_mo_ta",
                                                          "khong_ktc")}
    if (tom.get("tu_doi_chung") or {}).get("n_nguoi"):  # 24/12/2026: mỗi người nhiều dòng — cỡ mẫu là số NGƯỜI
        ra["n_nguoi"] = tom["tu_doi_chung"]["n_nguoi"]
    pc, dt = tom.get("primary_outcome") or {}, tom.get("dac_ta_phan_tich") or {}
    nhom = dt.get("group")
    dv = (tom.get("don_vi_phoi_nhiem_ap") or (tom.get("ordinal") or {}).get("don_vi_phoi_nhiem") or {}).get("don_vi")
    if isinstance(dv, (int, float)):  # 25/12/2026: ước lượng «cho mỗi k đơn vị» — hình phải nói k
        ra["don_vi_phoi_nhiem"] = dv
    # phơi nhiễm liên tục thì `primary_outcome` bị bỏ qua (không có hai nhóm) ⇒ nhận bài ghép cặp qua mã bộ ghép
    if pc.get("ghep_ca_the") or dt.get("bo_ghep"):
        # 24/12/2026: OR của bảng 2 × 2 gộp coi ca và chứng ghép cặp (hay các cửa sổ của cùng một người) là người độc
        # lập, mà hình rừng vẽ nó cạnh OR có điều kiện dưới nhãn «Thô» ⇒ ước lượng thô là mô hình CÓ ĐIỀU KIỆN chỉ gồm
        # phơi nhiễm; mô hình vốn chỉ có phơi nhiễm thì số của mô hình đã là số thô (`chi_bien_nhom`)
        tho = next((r for mh in ("multivariate", "bien_co_hiem") for r in (tom.get(mh) or {}).get("crude") or []
                    if r.get("variable") == nhom and r.get("OR_adj") is not None), None)
        if tho:
            ra["or_tho"] = {"uoc_luong": tho["OR_adj"], "ci_95": tho.get("CI_95"), "p": tho.get("p"),
                            "co_dieu_kien": True}
    elif isinstance(pc.get("cum"), dict) and pc.get("or_crude") is not None:
        # 25/12/2026: SAP phân tích theo cụm mà chỉ mục chép OR thô của bảng 2 × 2 kèm khoảng tin cậy coi người bệnh là
        # độc lập (hẹp giả), trong khi bài in OR thô theo cụm. Không ước lượng được theo cụm ⇒ không có OR thô
        cu = pc["cum"]
        if cu.get("or_cum") is not None:
            ra["or_tho"] = {"uoc_luong": cu["or_cum"], "ci_95": cu.get("ci_95_cum"), "p": cu.get("p_cum"),
                            "theo_cum": True}
    elif pc.get("or_crude") is not None:
        ra["or_tho"] = {"uoc_luong": pc["or_crude"], "ci_95": pc.get("ci_95"), "p": pc.get("p_value")}
    elif pc.get("md_crude") is not None:
        ra["md_tho"] = {"uoc_luong": pc["md_crude"], "p": pc.get("p_value")}
    for khoa, nhan in (("multivariate", "da_bien"), ("ordinal", "thu_tu"), ("poisson_pr", "poisson_pr")):
        mv = tom.get(khoa) or {}
        if mv.get("error"):
            ra[nhan] = {"loi": mv["error"]}
            continue
        if mv.get(NM.KHOA):  # nhóm phân loại: một hệ số không đại diện cho cả biến — đọc `nhom_cap`
            continue
        for r in mv.get("results") or []:
            if r.get("variable") in (nhom, f"{nhom}_dv") or str(r.get("variable", "")).startswith(f"{nhom}"):
                ra[nhan] = {k: r.get(k) for k in ("variable", "OR_adj", "beta", "PR_adj", "OR", "CI_95", "p",
                                                  "khong_ktc", "chi_mo_ta") if k in r}
                if mv.get("ten_ty_so"):
                    ra[nhan]["ten_ty_so"] = ten_ty_so(mv)
                if _chi_co_bien_nhom(tom, mv, nhom):
                    ra[nhan]["chi_bien_nhom"] = True
                break
    tho = _ty_so_tho(tom, ra)
    _uu_tien_gan_da_tri(ra, tom, ts, nhom)
    if tho:
        if ra["poisson_pr"].get("gan_da_tri"):  # số chính gộp từ các bộ gán ⇒ số thô cũng trên các bộ gán, nếu có
            r = next((x for x in (tom.get("multiple_imputation") or {}).get("tho") or []
                      if x.get("variable") == ra["poisson_pr"].get("variable") and x.get("PR") is not None), None)
            if r and r.get("CI_95"):
                tho |= {"uoc_luong": r["PR"], "CI_95": r["CI_95"], "p": r.get("p"),
                        "nguon": tho["nguon"] + ", gộp trên các bộ gán"}
        ra["ty_so_tho"] = tho
    _uoc_luong_bien_co_hiem(ra, tom, nhom)
    if nc := _nhom_cap(tom, ts):
        ra["nhom_cap"] = nc
    if tom.get("ty_le"):
        # 22/11/2026: tóm tắt ghi tỷ lệ 0–1 + «CI_95» (cụm) / «CI_95_wilson_doc_lap»; chỉ mục (và
        # dinh_dang_uoc_luong) dùng PHẦN TRĂM + «ci_95». Bản cũ chép thẳng ⇒ «Tỷ lệ 0,4%» và mất KTC.
        # 28/12/2026: giữ bốn chữ số lẻ — làm tròn hai chữ số rồi trang lại làm tròn một chữ số in 49,2538 thành «49,2»,
        # trong khi biểu đồ và bài in «49,3»
        ds_tl = []
        for x in tom["ty_le"]:
            ci = x.get("CI_95") or x.get("CI_95_wilson_doc_lap")
            mot = {"cot": x.get("cot"), "n": x.get("n")}
            if x.get("ty_le") is not None:
                mot["ty_le"] = round(100 * float(x["ty_le"]), 4)
            if isinstance(ci, (list, tuple)) and len(ci) == 2 and None not in ci:
                mot["ci_95"] = [round(100 * float(v), 4) for v in ci]
            if x.get("error"):
                mot["loi"] = x["error"]
            if x.get("chi_dem") or x.get("chi_mo_ta"):  # 23/12/2026: mẫu số dưới mức SAP định trước
                mot |= {k: x[k] for k in ("chi_dem", "chi_mo_ta", "ly_do_nguong") if k in x}
                mot["so_su_kien"] = x.get("so_su_kien")
            ds_tl.append(mot)
        ra["ty_le"] = ds_tl
    if tom.get("dac_thu"):  # 16/11/2026: phân tích đặc thù — vài ước lượng chính theo loại
        dt_, loai = tom["dac_thu"], tom.get("loai_dac_thu")
        if loai == "chan_doan":
            ra["chan_doan"] = {"auc": dt_["auc"]["auc"], "ci_95": dt_["auc"]["ci_95"],
                               "do_nhay": dt_["do_nhay"]["uoc_luong"], "do_dac_hieu": dt_["do_dac_hieu"]["uoc_luong"]}
        elif loai == "du_bao":
            ra["du_bao"] = {"c_statistic": dt_["c_statistic"]["auc"], "brier": dt_["brier"]}
            bt = dt_.get("bootstrap") or {}
            if bt:  # 22/11/2026 (việc B): chỉ số hiệu chỉnh lạc quan (Python) + bản R chạy thật
                ra["du_bao"]["bootstrap"] = {k: bt.get(k) for k in ("B_hop_le", "c_hieu_chinh", "do_doc_hieu_chinh",
                                                                    "citl_hieu_chinh", "r", "kiem_cheo_r")}
                if bt.get("loi_ich_rong_hieu_chinh"):
                    ra["du_bao"]["bootstrap"]["loi_ich_rong_hieu_chinh"] = bt["loi_ich_rong_hieu_chinh"]
            for k in ("duong_cong_quyet_dinh", "phi_tuyen", "hieu_nang_theo_nhom"):  # 24/12/2026, 25/12/2026
                if dt_.get(k):
                    ra["du_bao"][k] = dt_[k]
        elif loai == "gop":
            # 22/11/2026: mục đặc tả mo_hinh «co_dinh» báo ước lượng nghịch đảo phương sai (độ nhạy SAP §9)
            co_dinh = (tom.get("dac_ta_phan_tich") or {}).get("mo_hinh") == "co_dinh"
            ra["gop"] = {"rr": dt_["rr_gop_co_dinh" if co_dinh else "rr_gop_ngau_nhien"],
                         "ci_95": dt_["ci_95_co_dinh" if co_dinh else "ci_95"], "i2": dt_["i2_pct"], "k": dt_["k"],
                         "mo_hinh": "co_dinh" if co_dinh else "ngau_nhien",
                         **({"cach_gop": dt_["cach_gop"]} if dt_.get("cach_gop") else {})}
            eg, pn = dt_.get("egger") or {}, dt_.get("phan_nhom") or {}
            if eg.get("da_chay"):
                ra["gop"]["egger_p"] = eg["p"]
            if pn.get("q_giua_nhom") is not None:
                ra["gop"] |= {"phan_nhom": pn["bien"], "q_giua_nhom": pn["q_giua_nhom"],
                              "p_giua_nhom": pn["p_giua_nhom"]}
        elif loai == "kinh_te":
            ra["kinh_te"] = {"icer": dt_["icer"], "delta_c": dt_["delta_c"], "delta_e": dt_["delta_e"],
                             "goc_phan_tu": dt_["goc_phan_tu"], "nmb_tai_wtp": dt_["nmb_tai_wtp"]}
        elif loai == "chuoi_thoi_gian":  # 04/12/2026: thay đổi mức + độ dốc (REML-AR(1), Satterthwaite sàn 2)
            ra["chuoi_thoi_gian"] = {"n_truoc": dt_["n_truoc"], "n_sau": dt_["n_sau"], "rho": dt_["rho"],
                                     **{k: {"uoc_luong": dt_[k]["uoc"], "ci_95": dt_[k]["CI_95"], "p": dt_[k]["p"],
                                            "df": dt_[k]["df"]} for k in ("muc", "doc")}}
        elif loai == "truoc_sau":  # 05/12/2026 (M7): hiệu sau − trước ghép cặp
            if dt_["kieu_ket_cuc"] == "nhi_phan":
                ra["truoc_sau"] = {"kieu_ket_cuc": "nhi_phan", "n": dt_["n"], "ty_le_truoc": dt_["ty_le_truoc"],
                                   "ty_le_sau": dt_["ty_le_sau"], "hieu_ty_le": dt_["hieu_ty_le"],
                                   "ci_95": dt_["ci_95"], "p": dt_["p"], "p_mid": dt_["p_mid"]}
            else:
                ra["truoc_sau"] = {"kieu_ket_cuc": "lien_tuc", "n": dt_["n"], "tb_truoc": dt_["tb_truoc"],
                                   "tb_sau": dt_["tb_sau"], "hieu_tb": dt_["hieu_tb"], "ci_95": dt_["ci_95"],
                                   "p": dt_["p"], "d_z": dt_["d_z"]}
        elif loai == "do_lap":  # 06/12/2026 (M1): hệ số chính (hiệu độ dốc nhóm × thời điểm, hoặc độ dốc)
            h = dt_["he_so"][dt_["uoc_luong_chinh"]]
            ra["do_lap"] = {"mo_hinh": dt_["mo_hinh"], "kieu_ket_cuc": dt_["kieu_ket_cuc"],
                            "uoc_luong_chinh": dt_["uoc_luong_chinh"], "uoc_luong": h["uoc"], "ci_95": h["ci_95"],
                            "p": h["p"], "df": h.get("df"), "n_nguoi": dt_["n_nguoi"], "n_quan_sat": dt_["n_quan_sat"]}
            if h.get("or") is not None:
                ra["do_lap"] |= {"or": h["or"], "or_ci_95": h["or_ci_95"]}
            ra["do_lap"] |= ({"icc": dt_.get("icc")} if dt_["mo_hinh"] == "lmm" else {"alpha": dt_.get("alpha")})
        elif loai == "canh_tranh":  # 06/12/2026 (M2): sHR Fine–Gray của nhóm (chính) + HR theo nguyên nhân + CIF
            fg, nn = dt_["fine_gray"]["nhom"], dt_["nguyen_nhan"]
            cs2 = (nn.get("canh_tranh") or {}).get("nhom")
            ra["canh_tranh"] = {
                "uoc_luong_chinh": dt_["uoc_luong_chinh"], "shr": fg["hr"], "shr_ci_95": fg["hr_ci_95"], "p": fg["p"],
                "hr_quan_tam": nn["quan_tam"]["nhom"]["hr"], "hr_quan_tam_ci_95": nn["quan_tam"]["nhom"]["hr_ci_95"],
                "hr_canh_tranh": None if cs2 is None else cs2["hr"],
                "hr_canh_tranh_ci_95": None if cs2 is None else cs2["hr_ci_95"],
                "n": dt_["n"], "bien_co": dt_["dem"]["tong"], "epv": dt_["epv"],
                # hiệp biến của lượt — để hình forest tách SHR thô (không hiệp biến) với SHR hiệu chỉnh (hinh_g6)
                "hiep_bien": list((dt_.get("cot") or {}).get("hiep_bien") or []),
                "p_ti_le": (dt_.get("ti_le") or {}).get("p"),
                "cif": {gg: [{"moc": m["moc"], "quan_tam": m["quan_tam"]["uoc"],
                              "quan_tam_ci_95": m["quan_tam"]["ci_95"]} for m in dt_["cif"]["nhom"][gg]]
                        for gg in ("0", "1")}}
        elif loai == "ca_thuan_tap":  # 17/12/2026 (loại 8/23): HR Cox có trọng số — chính + cách còn lại (độ nhạy)
            chinh = dt_["phuong_phap_chinh"]
            phu = "barlow" if chinh == "prentice" else "prentice"
            h, h2 = dt_[chinh]["nhom"], dt_[phu]["nhom"]
            ra["ca_thuan_tap"] = {
                "uoc_luong_chinh": dt_["uoc_luong_chinh"], "phuong_phap_chinh": chinh, "hr": h["hr"],
                "hr_ci_95": h["hr_ci_95"], "p": h["p"], "phuong_phap_phu": phu, "hr_phu": h2["hr"],
                "hr_phu_ci_95": h2["hr_ci_95"], "n": dt_["n"], "n_thuan_tap": dt_["n_thuan_tap"],
                "n_tieu_thuan_tap": dt_["n_tieu_thuan_tap"], "ty_le_chon": dt_["ty_le_chon"], "n_ca": dt_["n_ca"],
                "n_ca_trong": dt_["n_ca_trong"], "n_ca_ngoai": dt_["n_ca_ngoai"], "epv": dt_["epv"],
                "ty_suat": {gg: dt_["ty_suat"][gg]["ty_suat"] for gg in ("0", "1")},
                "he_so_ty_suat": dt_["he_so_ty_suat"],
                # hiệp biến của lượt — để hình forest tách HR thô (không hiệp biến) với HR hiệu chỉnh (hinh_g6)
                "hiep_bien": list((dt_.get("cot") or {}).get("hiep_bien") or []),
                "p_ti_le": (dt_.get("ti_le") or {}).get("p")}
        elif loai == "sinh_thai":  # 17/12/2026 (loại 11/23): tỷ số tỷ suất mỗi Δ + quasi-Poisson + quá phân tán
            rr, qp, qpt = dt_["rr"], dt_["quasi_poisson"]["rr"], dt_["qua_phan_tan"]
            ra["sinh_thai"] = {
                "uoc_luong_chinh": dt_["uoc_luong_chinh"], "delta": dt_["delta"], "rr": rr["uoc"],
                "rr_ci_95": rr["ci_95"], "p": rr["p"], "rr_qp": qp["uoc"], "rr_qp_ci_95": qp["ci_95"],
                "theta": dt_["theta"]["uoc"], "lr": qpt["lr"], "p_lr": qpt["p"], "n": dt_["n"],
                "smr_tong": dt_["tong"]["smr"], "vif": dict(dt_["vif"]),
                "smr_tam_phan_vi": {g: t["smr"] for g, t in dt_["tam_phan_vi"].items()}}
        elif loai == "giai_thua":  # 17/12/2026 (loại 13/23): hiệu số trung bình từng yếu tố + tương tác + nhóm
            a_, b_, t_ = dt_["hieu_ung_a"], dt_["hieu_ung_b"], dt_["tuong_tac"]["uoc"]
            th_ = (dt_.get("tho") or {}).get("he_so") or {}
            ra["giai_thua"] = {
                "hieu_a": a_["uoc"], "ci_a": a_["ci_95"], "p_a": a_["p"],
                "hieu_b": b_["uoc"], "ci_b": b_["ci_95"], "p_b": b_["p"],
                "tuong_tac": t_["uoc"], "ci_tuong_tac": t_["ci_95"], "p_tuong_tac": t_["p"],
                "tho_a": (th_.get("yeu_to_a") or {}).get("uoc"), "tho_b": (th_.get("yeu_to_b") or {}).get("uoc"),
                "nhieu_nhanh": {k: v["uoc"] for k, v in (dt_.get("nhieu_nhanh") or {}).items()
                                if k in ("chi_a", "chi_b", "ca_hai")},
                "nhom": {m: {"n": g["n"], "trung_binh": g["trung_binh"]} for m, g in (dt_.get("nhom") or {}).items()},
                "n": dt_["n"], "hiep_bien": list((dt_.get("cot") or {}).get("hiep_bien") or [])}
        elif loai == "di_truyen":  # 17/12/2026 (loại 12/23): OR mỗi bản sao alen thứ yếu + Hardy–Weinberg +
            # xu hướng + mô hình di truyền khác
            o_ = dt_["or_moi_alen"]
            mh_ = dt_.get("mo_hinh_khac") or {}
            g2_ = mh_.get("kieu_gen_2df") or {}
            ra["di_truyen"] = {
                "or_moi_alen": o_["uoc"], "or_ci_95": o_["ci_95"], "p": o_["p"],
                "or_tho": ((dt_.get("tho") or {}).get("or") or {}).get("uoc"),
                "maf_ca": dt_["maf"]["ca"]["maf"], "maf_chung": dt_["maf"]["chung"]["maf"],
                "hwe_p": dt_["hwe_chung"]["p_chinh_xac"],
                "xh_chi": dt_["xu_huong"].get("chi_binh_phuong"), "xh_p": dt_["xu_huong"].get("p"),
                "or_troi": ((mh_.get("troi") or {}).get("or") or {}).get("uoc"),
                "or_lan": ((mh_.get("lan") or {}).get("or") or {}).get("uoc"),
                "g2_lr": g2_.get("lr"), "g2_p": g2_.get("p"),
                "n": dt_["n"], "n_ca": dt_["n_ca"], "n_chung": dt_["n_chung"],
                "hiep_bien": list((dt_.get("cot") or {}).get("hiep_bien") or [])}
        elif loai == "sccs":  # 17/12/2026 (loại 10/23): IRR của cửa sổ nguy cơ + cửa sổ trước / kiểm phụ
            h = dt_["bang"][dt_["uoc_luong_chinh"]]
            tr = dt_["bang"].get("truoc") or {}
            kt = dt_.get("kiem_truoc") or {}
            ra["sccs"] = {
                "uoc_luong_chinh": dt_["uoc_luong_chinh"], "irr": h["irr"], "irr_ci_95": h["irr_ci_95"], "p": h["p"],
                "irr_truoc": tr.get("irr"), "irr_truoc_ci_95": tr.get("irr_ci_95"),
                "kiem_truoc": {k: kt.get(k) for k in ("do_dai", "mo_hinh", "irr", "irr_ci_95", "p")},
                "n": dt_["n"], "n_thong_tin": dt_["n_thong_tin"], "cua_so": dt_["cua_so"],
                "bien_co": {k: v["bien_co"] for k, v in dt_["dem"].items()},
                "nguoi_ngay": {k: v["nguoi_ngay"] for k, v in dt_["dem"].items()}}
        elif loai == "diem_xu_huong":  # 06/12/2026 (M3): hiệu ứng chính IPTW (md | rd) + tỷ số + cân bằng
            k = dt_["uoc_luong_chinh"]
            h, rr, or_ = (dt_["hieu_qua"].get(x) or {} for x in (k, "rr", "or"))
            ra["diem_xu_huong"] = {
                "uoc_luong": dt_["uoc_luong"], "kieu_ket_cuc": dt_["kieu_ket_cuc"], "uoc_luong_chinh": k,
                "hieu": h.get("uoc"), "ci_95": h.get("ci_95"), "p": h.get("p"),
                "rr": rr.get("ty_so"), "rr_ci_95": rr.get("ty_so_ci_95"),
                "or": or_.get("ty_so"), "or_ci_95": or_.get("ty_so_ci_95"),
                "smd_max_sau": dt_["smd_max_sau"], "smd_nguong": dt_["smd_nguong"], "ess": dt_["trong_so"]["ess"],
                "ngoai_khoang": dt_["diem_xu_huong"]["ngoai_khoang"], "n": dt_["n"], "n_nhom": dt_["n_nhom"]}
        elif loai == "nhi_thuc_am":  # 06/12/2026 (M4): tỷ số tỷ suất nhóm + θ/α + LR so với Poisson + tỷ suất thô
            ra["nhi_thuc_am"] = {
                "uoc_luong_chinh": "irr", "irr": dt_["irr"]["uoc"], "ci_95": dt_["irr"]["ci_95"], "p": dt_["irr"]["p"],
                "theta": dt_["theta"]["uoc"], "alpha": dt_["alpha"], "lr_p": dt_["qua_phan_tan"]["p"],
                "co_offset": dt_["co_offset"], "n": dt_["n"], "n_nhom": dt_["n_nhom"], "epv": dt_["epv"],
                # tập hiệp biến của lượt — forest IRR (`hinh_g6._bang_tho_hieu_chinh`) tách «thô» khỏi «hiệu chỉnh»
                "hiep_bien": list((dt_.get("cot") or {}).get("covariates") or []),
                "ty_suat_tho": {g: v["ty_suat"] for g, v in dt_["ty_suat_tho"].items()}}
        elif loai == "dong_thuan":  # 06/12/2026 (M5): độ chệch + giới hạn đồng thuận (chính) + ICC(A,1) + chệch tỷ lệ
            gd, gt, ic = dt_["gioi_han_dong_thuan"]["duoi"], dt_["gioi_han_dong_thuan"]["tren"], dt_["icc"]
            ra["dong_thuan"] = {
                "uoc_luong_chinh": "gioi_han_dong_thuan", "chieu_hieu": dt_["chieu_hieu"],
                "do_chech": dt_["do_chech"]["uoc"], "ci_95": dt_["do_chech"]["ci_95"],
                "gioi_han_duoi": gd["uoc"], "gioi_han_duoi_ci_95": gd["ci_95"],
                "gioi_han_tren": gt["uoc"], "gioi_han_tren_ci_95": gt["ci_95"],
                "icc": ic["uoc"], "icc_ci_95": ic["ci_95"], "chech_ty_le_p": dt_["chech_ty_le"]["p"],
                "ngoai_gioi_han": dt_["ngoai_gioi_han"]["so"], "n": dt_["n"],
                "nguong_lam_sang": dt_.get("nguong_lam_sang")}
        elif loai == "mot_nhanh":  # 08/12/2026 (việc 3): tỷ lệ đáp ứng + KTC chính + p theo đúng thiết kế
            hai = dt_["thiet_ke"] == "hai_giai_doan_simon"
            ra["mot_nhanh"] = {
                "thiet_ke": dt_["thiet_ke"], "uoc_luong_chinh": "ty_le_dap_ung", "n": dt_["n"], "x": dt_["x"],
                "ty_le": dt_["ty_le"], "p0": dt_["p0"], "ci_chinh": dt_["ci_chinh"],
                "muc_ktc_chinh": dt_["muc_ktc_chinh"], "ci_95_cp": dt_["ci_95_clopper_pearson"],
                "p": dt_["p_thu_tu_giai_doan"] if hai else dt_["p_mot_phia"], "bac_bo_h0": dt_["bac_bo_h0"]}
            if hai:
                ra["mot_nhanh"] |= {"x1": dt_["x1"], "dung_giai_doan_1": dt_["dung_giai_doan_1"],
                                    "uoc_luong_trung_vi": dt_["uoc_luong_trung_vi"], "p_quy_uoc": dt_["p_quy_uoc"],
                                    "tham_so_thiet_ke": dt_["tham_so_thiet_ke"]}
        elif loai == "mr":  # 10/12/2026 (YC-06): IVW (chính) + MR-Egger + trung vị có trọng số + giả định
            i_, e_, w_ = dt_["ivw"], dt_["egger"], dt_["trung_vi"]
            ra["mr"] = {
                "uoc_luong_chinh": "ivw", "n_snp": dt_["n_snp"],
                "ivw": {"beta": i_["beta"], "ci_95": i_["ci_95"], "p": i_["p"], "q": i_["q"], "p_q": i_["p_q"],
                        "i2_pct": i_["i2_pct"]},
                "egger": {"beta": e_["beta"], "ci_95": e_["ci_95"], "p": e_["p"], "chan": e_["chan"],
                          "ci_95_chan": e_["ci_95_chan"], "p_chan": e_["p_chan"], "i2_gx": e_["i2_gx"]},
                "trung_vi": {"beta": w_["beta"], "ci_95": w_["ci_95"], "p": w_["p"]},
                "f_tb": dt_["f"]["tb"], "f_min": dt_["f"]["min"], "so_f_duoi_10": dt_["f"]["so_duoi_10"],
                **({"r2_cong_cu": dt_["r2_cong_cu"]} if "r2_cong_cu" in dt_ else {})}
        elif loai == "ban_do":  # 11/12/2026 (YC-06): đếm nguồn theo nhóm + KTC Wilson (+ bảng chéo, ô trống)
            ch = dt_.get("bang_cheo") or {}
            ra["ban_do"] = {
                "uoc_luong_chinh": "so_nguon_theo_nhom", "bien": dt_["bien"], "n_nguon": dt_["n_nguon"],
                "n_thieu": dt_["n_thieu"], "so_nhom": dt_["so_nhom"],
                "nhom": [{"ma": g["ma"], "nhan": g["nhan"], "n": g["n"], "ty_le": g["ty_le"],
                          "ci_95": g["ci_95_wilson"]} for g in dt_["nhom"]],
                "nhom_nhieu_nhat": dt_["nhom_nhieu_nhat"],
                **({"bien_cheo": ch.get("bien_cheo"), "n_cheo": ch.get("n"), "so_o": ch.get("so_o"),
                    "so_o_trong": ch.get("so_o_trong")} if ch else {})}
        elif loai == "gop_mang_luoi":  # 11/12/2026 (YC-06): so với tham chiếu (ngẫu nhiên) + τ² + không nhất quán
            kd_, kn_ = dt_["khong_dong_nhat"], dt_["khong_nhat_quan"]
            ref_ = dt_["tham_chieu"]
            ra["gop_mang_luoi"] = {
                "uoc_luong_chinh": "hieu_ung_so_voi_tham_chieu_ngau_nhien", "k": dt_["n_nghien_cuu"],
                "n_can_thiep": dt_["n_can_thiep"], "n_thiet_ke": dt_["n_thiet_ke"], "tham_chieu": ref_,
                "thang": dt_.get("thang", "cong"),
                "so_voi_tham_chieu": [{"can_thiep": r["can_thiep"], "te": r["te"], "ci_95": r["ci_95"], "p": r["p"],
                                       **({"exp": r["exp"]} if r.get("exp") else {})}
                                      for r in dt_["ngau_nhien"] if r["doi_chung"] == ref_],
                "tau2": kd_["tau2"], "I2": kd_["I2"], "q": kd_["Q"], "p_q": kd_["p"],
                "q_giua": kn_["Q_giua"], "df_giua": kn_["df_giua"], "p_giua": kn_["p_giua"],
                "so_tach_nut": len(kn_["tach_nut"]),
                "p_tach_nut_min": min((t["p"] for t in kn_["tach_nut"]), default=None),
                "xep_hang": dt_["xep_hang"], "p_score": dt_["p_score"]}
        elif loai == "n_cua_1":  # 11/12/2026 (YC-06): gộp t một mẫu + từng người theo KTC + thành phần phương sai
            g_, ps_ = dt_["gop"], dt_["phuong_sai"]
            ra["n_cua_1"] = {
                "uoc_luong_chinh": "hieu_B_tru_A_gop", "n": dt_["n_nguoi"], "so_chu_ky": dt_["so_chu_ky_khai"],
                "phan_bo_so_chu_ky": dt_["phan_bo_so_chu_ky"], "tb": g_["tb"], "ci_95": g_["ci_95"], "p": g_["p"],
                "df": g_["df"], "sd_giua": g_["sd_giua"], "sigma": ps_["sigma"], "psi": ps_["psi"],
                "phan_loai": dt_["phan_loai"],
                "tung_nguoi": [{"nguoi": x["nguoi"], "k": x["k"], "tb": x["tb"], "ci_95": x["ci_95"]}
                               for x in dt_["tung_nguoi"]]}
        elif loai == "mo_ta_ca":  # 16/12/2026 (loại 3/23): báo cáo ca — diễn tiến từng chỉ số theo dòng thời gian
            ra["mo_ta_ca"] = {
                "uoc_luong_chinh": "dien_tien_chi_so_chinh", "n": 1, "so_moc": dt_["so_moc"],
                "thoi_gian_theo_doi": dt_["thoi_gian_theo_doi"],
                "chi_so": [{"ten": c["ten"], "dau": c["dau"], "cuoi": c["cuoi"], "thay_doi": c["thay_doi"],
                            "thay_doi_pt": c["thay_doi_pt"], "nho_nhat": c["nho_nhat"], "lon_nhat": c["lon_nhat"]}
                           for c in dt_["chi_so"]]}
        elif loai == "delphi":  # 16/12/2026 (loại 4/23): đồng thuận Delphi — phân loại từng mục ở vòng cuối
            ra["delphi"] = {
                "uoc_luong_chinh": "phan_loai_dong_thuan", "n": dt_["n_thanh_vien"], "n_moi": dt_["n_moi"],
                "so_vong": dt_["so_vong"], "so_muc": dt_["so_muc"], "nguong": dt_["nguong"],
                "phan_hoi": [{"vong": v["vong"], "n": v["n_phan_hoi"], "ty_le": v["ty_le_phan_hoi"]}
                             for v in dt_["vong"]],
                "so_dua_vao": dt_["so_dua_vao"], "so_loai": dt_["so_loai"],
                "so_chua_dong_thuan": dt_["so_chua_dong_thuan"],
                "muc": [{"muc": m["muc"], "ten": m["ten"], "trang_thai": m["trang_thai_cuoi"],
                         "trung_vi": m["vong"][-1]["trung_vi"], "p_dong_y": m["vong"][-1]["p_dong_y"],
                         "p_loai": m["vong"][-1]["p_loai"]} for m in dt_["muc"]]}
        elif loai == "dinh_tinh":
            ra["dinh_tinh"] = {"so_chu_de": dt_["so_chu_de"], "n": dt_["n_ban_go_bang"]}
            if dt_.get("dong_thuan_hai_nguoi"):  # 22/11/2026: kappa hai người mã hoá (SAP §9 confirmability)
                dth = dt_["dong_thuan_hai_nguoi"]
                ra["dinh_tinh"] |= {"kappa": dth["kappa"], "n_cap": dth["n_cap"], "ty_le_trung": dth["ty_le_trung"]}
    if tom.get("nhan_to"):  # 21/11/2026: giá trị cấu trúc — số nhân tố gợi ý (nửa 1) + chỉ số phù hợp scaled (nửa 2)
        nt = tom["nhan_to"]
        efa, cfa = nt.get("efa") or {}, nt.get("cfa") or {}
        cs = cfa.get("chi_so") or {}
        ra["nhan_to"] = {"so_nhan_to_song_song": (efa.get("song_song") or {}).get("so_nhan_to"),
                         "cfa_hoi_tu": cfa.get("hoi_tu"),
                         **{k.replace(".", "_"): cs.get(k) for k in ("cfi.scaled", "tli.scaled", "rmsea.scaled",
                                                                     "srmr")},
                         "phan_loai": nt.get("phan_loai_theo_nguong_dinh_truoc"),
                         **({"cfa_nghiem_khong_hop_le": True} if cfa.get("nghiem_hop_le") is False else {})}
    if isinstance(tom.get("pls_sem"), dict):  # 23/11/2026: PLS-SEM — hệ số đường dẫn + KTC, R², kiểm chéo cSEM
        dg = tom["pls_sem"].get("danh_gia") or {}
        ra["pls_sem"] = {"duong_dan": [{k: x.get(k) for k in ("duong_dan", "he_so", "ktc", "y_nghia")}
                                       for x in dg.get("cau_truc") or []],
                         "r2": {x["noi_sinh"]: x.get("r2") for x in dg.get("cau_truc") or []},
                         "kiem_cheo_csem": (tom.get("kiem_cheo") or {}).get("trang_thai")}
    if tom.get("bo_sung") is not None:  # 22/11/2026: phân tích bổ sung; 26/12/2026: kèm ước lượng, không chỉ tên khoá
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        bs = tom["bo_sung"]
        ch = (tom.get("dac_ta_phan_tich") or {}).get("cau_hinh") or (ts or {}).get("cau_hinh")
        ra["bo_sung"] = {"loai": tom.get("loai_bo_sung"),
                         "khoa": sorted(k for k in bs if k not in ("canh_bao", "phien_ban_goi", "phien_ban_r"))[:12],
                         **PSB.tom_chi_muc(tom.get("loai_bo_sung"), bs, ch)}
    sv = tom.get("survival") or {}
    if (sv.get("adjusted") or {}).get("HR") is not None:
        ra["hr_hieu_chinh"] = {k: sv["adjusted"].get(k) for k in ("HR", "CI_95", "p")}
    # 23/12/2026: mô hình Cox chung nhiều nhóm (SAP định trước) — HR từng cặp thay cho một HR; lượt không hiệp biến thì
    # lấy mô hình thô. `cach_tinh` chỉ có khi cách tính khác mặc định ⇒ chỉ mục nói rõ con số ra từ cách nào.
    for khoa, mh in (("adjusted", "hiệu chỉnh"), ("crude", "thô")):
        if (sv.get(khoa) or {}).get("cap"):
            ra["hr_cap"] = {"mo_hinh": mh, "cap": sv[khoa]["cap"],
                            "p_chung": (sv[khoa].get("wald_chung") or {}).get("p")}
            break
    _uu_tien_gan_da_tri_cox(ra, tom, ts, nhom)
    if sv.get("cach_tinh"):
        ra["cach_tinh"] = sv["cach_tinh"]
    return ra


#: tóm tắt của lượt phân tích CHÍNH (gate «G6» — `gate_cua`) — nguồn chẩn đoán giả định của G6-AUTO-15
TEP_TOM_TAT_CHINH = "G6_analysis_summary.json"


def _doc_json(p: Path) -> dict:
    try:
        x = json.loads(p.read_text(encoding="utf-8"))
        return x if isinstance(x, dict) else {}
    except (OSError, ValueError):
        return {}


#: Dòng đầu ra mang NGUYÊN NHÂN (công cụ con in 🔴/⚪/✗, dòng kiểm chéo, lỗi Python/R) — ưu tiên hơn ba dòng cuối.
_DONG_NGUYEN_NHAN = re.compile(r"🔴|⚪|✗|⛔|Kiểm chéo|kiểm chéo|lệch|LECH|Traceback|Error|Lỗi|lỗi|Execution halted",
                               re.UNICODE)


def ly_do_loi(out: str, err: str, so_dong: int = 3) -> str:
    """Lý do một phân tích LỖI — dòng mang nguyên nhân trước, rồi các dòng cuối.

    01/12/2026 (CI giả lập PLS-SEM đỏ hai lần, nhóm nữ `NC_nu`): `pls_sem.py` ghi đủ tệp rồi trả mã ≠ 0 vì kiểm chéo
    seminr ↔ cSEM; ba dòng cuối chỉ là «✓ …summary.json | ✓ …kiem_cheo.json | Cần bác sĩ kiểm chứng.» ⇒ báo cáo giả lập
    không cho biết đại lượng nào lệch, không truy được nguyên nhân gốc."""
    dong = [x.strip() for x in (out + "\n" + err).splitlines() if x.strip()]
    nguyen_nhan = [x for x in dong if _DONG_NGUYEN_NHAN.search(x)][-so_dong:]
    cuoi = [x for x in dong[-so_dong:] if x not in nguyen_nhan]
    return " | ".join(nguyen_nhan + cuoi)[:500]


#: Đồng hồ tệp thô (NTFS/Windows, OneDrive) — tệp ghi ngay sau lúc bắt đầu có thể mang mtime sớm hơn chút ít.
DUNG_SAI_DONG_HO_GIAY = 2.0


def doc_kiem_cheo_trong_luot(p: Path, bat_dau: float) -> dict:
    """Tệp kiểm chéo nếu được ghi TRONG lượt chạy bắt đầu lúc `bat_dau` (epoch giây); tệp cũ hơn ⇒ {} — không quy kết
    quả kiểm chéo của lượt trước cho phân tích vừa lỗi."""
    try:
        if p.stat().st_mtime < bat_dau - DUNG_SAI_DONG_HO_GIAY:
            return {}
    except OSError:
        return {}
    return _doc_json(p)


def ket_cuc_phu_o_bang1(hua: list, phan_tich: list, bang1: object) -> list:
    """30/12/2026 — kết cục phụ SAP §2 chỉ được MÔ TẢ (không phân tích nào lấy nó làm kết cục hay tỷ lệ) nằm lẫn trong
    Bảng 1, người đọc chỉ mục không thấy lời hứa đã được thực hiện ở đâu. Trả các dòng Bảng 1 của những biến đó."""
    da = {str(v) for p in phan_tich for k, x in (p.get("tham_so") or {}).items() if k in ("outcome", "event", "ty_le")
          for v in (x if isinstance(x, list) else [x])}
    hang = {r.get("variable"): r for r in (bang1.get("rows") if isinstance(bang1, dict) else None) or []}
    return [{"bien": b, "sap": h["noi_dung"][:300], "gia_tri": hang[b].get("gia_tri") or {},
             **({"trung_vi": hang[b]["trung_vi"]} if hang[b].get("trung_vi") else {})}
            for h in hua for b in h["bien"] if b not in da and b in hang]


def tom_kiem_cheo(yeu_cau: bool, ket: list) -> dict:
    """30/12/2026 — kiểm chéo SPSS/R có ĐO ĐƯỢC không, để đầu trang và bản thảo không nói «có» khi mọi dòng đều
    KHONG_DO_DUOC (máy thiếu R hoặc SPSS). Chỉ KHOP và LECH là đã đo."""
    dong = [x for x in ket if x.get("trang_thai") == "DA_CHAY" or x.get("kiem_cheo")] if yeu_cau else []
    da = sum(1 for x in dong if x.get("kiem_cheo") in ("KHOP", "LECH"))
    return {"yeu_cau": bool(yeu_cau), "so_dong": len(dong), "da_do": da, "chua_do": len(dong) - da,
            "trang_thai": "khong_yeu_cau" if not yeu_cau else "chua_do_duoc" if not da
            else "da_do" if da == len(dong) else "mot_phan"}


def _chu_kiem_cheo(cm: dict) -> str:
    t = tom_kiem_cheo(bool(cm.get("kiem_cheo")), cm.get("phan_tich") or [])
    return {"khong_yeu_cau": "không", "da_do": f"có, đo được cả {t['so_dong']} phân tích",
            "mot_phan": f"đo được {t['da_do']}/{t['so_dong']} phân tích, còn lại CHƯA ĐO ĐƯỢC",
            "chua_do_duoc": f"đã yêu cầu nhưng CHƯA ĐO ĐƯỢC phân tích nào ({t['so_dong']} phân tích)"}[t["trang_thai"]]


def lech_kiem_cheo(kc: dict, toi_da: int = 5) -> list:
    """Các dòng LECH của tệp `<gate>_kiem_cheo.json` (đại lượng · chênh · dung sai), xếp theo mức vượt dung sai."""
    ra = []
    for x in kc.get("dong") or []:
        if not isinstance(x, dict) or x.get("ket") != "LECH":
            continue
        ch, ds = x.get("chenh"), x.get("dung_sai")
        vuot = ch / ds if isinstance(ch, (int, float)) and isinstance(ds, (int, float)) and ds > 0 else float("inf")
        so = f" chênh {ch:.4g} > dung sai {ds:.4g}" if vuot != float("inf") else ""
        ra.append((vuot, f"{x.get('nhom', '')} | {x.get('ten', '')}{so}"))
    return [t for _v, t in sorted(ra, key=lambda p: -p[0])[:toi_da]]


def lenh_kiem(args) -> int:
    d = thu_muc(args.study)
    dt = doc_dac_ta(d)
    k = kiem_dac_ta(d, dt, getattr(args, "goc_so_cai", None))
    if args.json:
        print(json.dumps({x: k[x] for x in ("loi", "canh_bao", "dau", "duyet", "sap_khop")} | {
            "phan_tich": [{"id": p.get("id"), "vai": p.get("vai"), "sap_muc": p.get("sap_muc"),
                           "chua_tu_dong": p.get("chua_tu_dong")} for p in k["phan_tich"] if isinstance(p, dict)]},
            ensure_ascii=False, indent=1))  # fmt: skip
    else:
        print(f"Đặc tả SAP G6 — {args.study}: {len(k['phan_tich'])} phân tích · dấu {k['dau']} · {k['duyet']}"
              f" · SAP {'khớp' if k['sap_khop'] else 'KHÔNG khớp/không đo được'}")  # fmt: skip
        for p in k["phan_tich"]:
            if isinstance(p, dict):
                tt = f"CHỜ LÀM TAY: {p['chua_tu_dong']}" if p.get("chua_tu_dong") else f"gate {gate_cua(p)}"
                print(f"  {p.get('id', '?'):24} {p.get('vai', '?'):9} {p.get('sap_muc', ''):6} {tt}")
        for x in k["loi"]:
            print(f"  ✗ {x}")
        for x in k["canh_bao"]:
            print(f"  ⚠ {x}")
        print(CAN_KIEM)
    return 1 if k["loi"] else 0


def lenh_duyet(args) -> int:
    """GHI DUYỆT đặc tả — lệnh của THỐNG KÊ VIÊN/PI tự chạy (18/11/2026).

    Bác sĩ: «Giải quyết đặc tả G6 giúp tôi». Hợp đồng giữ nguyên «agent soạn đặc tả, KHÔNG ghi nguoi_duyet»; trước đây
    người duyệt phải sửa tay JSON và chép đúng dấu 12 hex — dễ sai dạng (SAI_DANG). Lệnh này ghi
    «<VAI>:<tham chiếu>:<hôm nay>:<dấu đặc tả hiện tại>», cùng khuôn `bien_phai_sinh.py duyet`. Chạy khô mặc định —
    `--ap-dung` mới ghi; đặc tả còn lỗi hoặc SAP đã đổi so với đặc tả ⇒ từ chối (không duyệt đặc tả chưa đúng); sao lưu
    tệp trước khi ghi. Sửa đặc tả sau đó ⇒ dấu đổi ⇒ HET_HIEU_LUC (`kiem`)."""
    from datetime import date as _date  # noqa: PLC0415

    vai = (args.vai or "").strip().upper()
    ref = (args.tham_chieu or "").strip()
    if vai not in BPS.VAI_DUYET:
        raise TuChoi(f"--vai phải là một trong {', '.join(BPS.VAI_DUYET)}")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{1,40}", ref):
        raise TuChoi("--tham-chieu là mã người duyệt (chữ, số, «.», «_», «-»; không dấu «:») — vd TKV-BTM-01, "
                     "PI-BTM-01")
    d = thu_muc(args.study)
    dt = doc_dac_ta(d)
    k = kiem_dac_ta(d, dt)
    if k["loi"]:
        print("✗ Đặc tả còn lỗi — không duyệt (sửa đặc tả rồi chạy lại):")
        for x in k["loi"][:10]:
            print(f"    {x}")
        return 1
    if not k["sap_khop"]:
        raise TuChoi("SAP đã đổi so với lúc soạn đặc tả (sha256_sap lệch) — soạn lại đặc tả theo SAP hiện tại trước")
    cu = str(dt.get("nguoi_duyet") or "").strip()
    moi = f"{vai}:{ref}:{_date.today().isoformat()}:{k['dau']}"
    if BPS.trang_thai_duyet(cu, k["dau"]) == "DA_DUYET" and [x.strip() for x in cu.split(":")][:2] == [vai, ref]:
        print(f"Đặc tả SAP G6 — {args.study}: đã duyệt, còn hiệu lực ({cu}) — giữ nguyên. {CAN_KIEM}")
        return 0
    print(f"{'GHI' if args.ap_dung else 'SẼ GHI'} DUYỆT đặc tả SAP G6 — {args.study}: {len(k['phan_tich'])} phân tích")
    print(f"  nguoi_duyet: {moi}" + (f"  (thay «{cu}»)" if cu else ""))
    if not args.ap_dung:
        print("Thêm --ap-dung để ghi. Lệnh dành cho THỐNG KÊ VIÊN/PI tự chạy — agent không chạy. " + CAN_KIEM)
        return 0
    p = d / TEP_DAC_TA
    tho = p.read_text(encoding="utf-8")
    sao_luu = p.with_name(f"{p.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    sao_luu.write_text(tho, encoding="utf-8", newline="\n")
    dt["nguoi_duyet"] = moi
    # Giữ định dạng tệp (đặc tả thật thụt lề 1; tệp một dòng thì ghi một dòng) — diff chỉ đúng dòng nguoi_duyet.
    dong = tho.splitlines()
    thut = (len(dong[1]) - len(dong[1].lstrip(" ")) or 2) if len(dong) > 1 else None
    p.write_text(json.dumps(dt, ensure_ascii=False, indent=thut) + "\n", encoding="utf-8", newline="\n")
    dt_sau = doc_dac_ta(d)
    sau = BPS.trang_thai_duyet(str(dt_sau.get("nguoi_duyet") or ""), dau_dac_ta(dt_sau))
    print(f"✓ Đã ghi; sao lưu {sao_luu.name}. Đo lại: đặc tả {sau}. {CAN_KIEM}")
    return 0 if sau == "DA_DUYET" else 1


def ap_bien_thua_dac_ta(study: str, pt: dict) -> tuple[dict, dict]:
    """Áp quy tắc bỏ biến thưa (tham_so.bien_thua) lên MỘT mục đặc tả: đếm phân bố của từng biến trên ĐÚNG quần thể
    phân tích (dữ liệu khoá + biến phái sinh + `loc`), biến có một nhóm dưới ngưỡng bị bỏ khỏi covariates và
    hiep_bien_phan_loai. Trả (mục đã sửa — bản sao, không đụng đặc tả trên đĩa; bảng quyết định)."""
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    ts = dict(pt["tham_so"])
    bt = ts.pop("bien_thua")
    df, _csv, _man = PSB.doc_df(study, list(bt["bien"]), ts.get("loc"))
    kq = PSB.quy_tac_bien_thua(df, bt["bien"], int(bt["toi_thieu"]))
    ts = PSB.ap_bien_thua(ts, kq, "covariates", "hiep_bien_phan_loai")
    if not ts.get("hiep_bien_phan_loai"):
        ts.pop("hiep_bien_phan_loai", None)
    return dict(pt, tham_so=ts), kq


def ap_quy_tac_epv_dac_ta(study: str, pt: dict) -> tuple[dict, dict]:
    """Áp quy tắc chọn mô hình (tham_so.quy_tac_epv) lên MỘT mục: đếm trên ĐÚNG quần thể phân tích, hoặc trên quần thể
    `chon_tren` khi SAP định chọn mô hình một lần cho mọi tập người (điều kiện (a) «đủ người» vẫn xét trên quần thể của
    chính phân tích; không gán đa trị thì đó là ca đủ dữ liệu). Trả (mục đã sửa — bản sao; nhật ký từng bước)."""
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    ts = dict(pt["tham_so"])
    q = ts.pop("quy_tac_epv")
    moi = [m for b in q["buoc"] for m in (b.get("thay") or {}).values()]
    can = [ts["outcome"], ts["group"], *(ts.get("covariates") or []), *moi]
    df, _csv, _man = PSB.doc_df(study, can, ts.get("loc"))
    chon = str(q.get("chon_tren") or "").strip()
    nen = df if chon in ("", str(ts.get("loc") or "").strip()) else PSB.doc_df(study, can, chon)[0]
    ts, nk = PSB.quy_tac_epv(nen, ts, q, df, ca_du=not ts.get("n_imputations"))
    return dict(pt, tham_so=ts), nk


def _khong_chay_trong_tom_tat(tom: dict) -> dict | None:
    """{ma, ly_do} khi lượt kết thúc đúng cách bằng «không chạy theo SAP»; None ⇒ có kết quả."""
    if isinstance(tom.get("khong_chay"), dict):
        return tom["khong_chay"]
    bs = tom.get("bo_sung")
    if isinstance(bs, dict) and isinstance(bs.get("khong_chay"), dict):
        return bs["khong_chay"]
    mi = tom.get("multiple_imputation")
    if isinstance(mi, dict) and mi.get("khong_ap_dung"):
        return {"ma": "khong_ap_dung", "ly_do": str(mi.get("reason") or "không áp dụng")}
    return None


def _ghi_tom_tat_khong_chay(d: Path, study: str, gate: str, ts: dict, qe: dict, csv_khoa: Path, man: dict) -> None:
    """Ghi ĐÈ tóm tắt của lượt cũ bằng bản nói rõ «không chạy theo SAP» — tóm tắt cũ nằm lại sẽ bị đọc như kết quả của
    lượt này."""
    luc = datetime.now().isoformat(timespec="seconds")
    tom = {"gate": gate, "study": study, "khong_chay": qe["khong_chay"], "n_total": None, "quy_tac_epv": qe,
           "dac_ta_phan_tich": ts, "generated": luc, "chay_luc": luc,
           "data_lock": {k: (man or {}).get(k) for k in ("locked_dataset_path", "sha256", "lock_date", "approved_by",
                                                         "sap_version")} | {"sha256_do_luc_chay": sha256_tep(csv_khoa)},
           "disclaimer": CAN_KIEM}
    (d / f"{gate}_analysis_summary.json").write_text(json.dumps(tom, ensure_ascii=False, indent=1), encoding="utf-8",
                                                     newline="\n")


# ───────────────────────────── độ nhạy so với phân tích gốc (SAP §9) — 23/12/2026 ─────────────────────────────
def _bang_so_sanh(tom: dict, ts: dict | None) -> dict[str, dict[str, float]]:
    """{"ty_so": {biến: PR/OR/HR hiệu chỉnh}, "ty_le": {nhãn: %}} của một tóm tắt — đúng ước lượng mà lượt đó báo (gán
    đa trị khi đặc tả khai). HR của Cox (24/12/2026) mang tên biến nhóm; mô hình chung nhiều nhóm: từng cặp nhóm."""
    m, mi = (ts or {}).get("n_imputations"), tom.get("multiple_imputation")
    ra: dict = {"ty_so": {}, "ty_le": {}}
    nguon = []
    if isinstance(m, int) and m > 0 and isinstance(mi, dict) and not mi.get("skipped") and not mi.get("error"):
        nguon.append(mi)
    nguon += [tom.get(k) for k in ("poisson_pr", "ordinal", "multivariate")]
    for b in nguon:
        for r in (b or {}).get("results") or [] if isinstance(b, dict) else []:
            v = next((r[k] for k in ("PR_adj", "OR_adj") if isinstance(r.get(k), (int, float))), None)
            if v is not None and r.get("variable") is not None:
                ra["ty_so"].setdefault(str(r["variable"]), float(v))
        if ra["ty_so"]:
            break
    if not ra["ty_so"] and isinstance(tom.get("survival"), dict):
        u, nhom = _tom_tat_uoc_luong(tom, ts), str(tom["survival"].get("group_col"))
        if isinstance((u.get("hr_hieu_chinh") or {}).get("HR"), (int, float)):
            ra["ty_so"][nhom] = float(u["hr_hieu_chinh"]["HR"])
        for c in (u.get("hr_cap") or {}).get("cap") or []:
            if isinstance(c.get("HR"), (int, float)):
                ra["ty_so"][f"{nhom}: {c['nhom']} so với {c['chuan']}"] = float(c["HR"])
    for x in tom.get("ty_le") or []:
        if isinstance(x, dict) and isinstance(x.get("ty_le"), (int, float)):
            ra["ty_le"][str(x.get("cot"))] = 100 * float(x["ty_le"])
    bs = tom.get("bo_sung") if isinstance(tom.get("bo_sung"), dict) else {}
    for x in bs.get("khau") or []:
        if isinstance(x.get("ty_le"), (int, float)):
            ra["ty_le"][str(x.get("nhan"))] = 100 * float(x["ty_le"])
    return ra


def _mot_hang_so_sanh(ten: str, loai: str, goc: float, moi: float, moc: dict) -> dict:
    if loai == "ty_le":
        chenh = moi - goc
        return {"ten": ten, "loai": loai, "goc": round(goc, 4), "do_nhay": round(moi, 4), "chenh": round(chenh, 4),
                "nhay": "ty_le" in moc and round(abs(chenh), 6) >= moc["ty_le"]}
    chenh = 100 * (moi / goc - 1) if goc else None
    doi = (goc - 1) * (moi - 1) < 0
    return {"ten": ten, "loai": loai, "goc": round(goc, 4), "do_nhay": round(moi, 4),
            "chenh": None if chenh is None else round(chenh, 4), "doi_chieu": doi,
            "nhay": "ty_so" in moc and (doi or (chenh is not None and round(abs(chenh), 6) >= moc["ty_so"]))}


def _chi_dem_theo_sap(tom: dict) -> str:
    """Lý do phân tích chỉ báo số người vì mẫu số dưới mức SAP định trước (`nguong_mau_so`); "" khi không phải."""
    bs = tom.get("bo_sung") if isinstance(tom.get("bo_sung"), dict) else {}
    return next((str(x.get("ly_do_nguong") or "") for x in [*(tom.get("ty_le") or []), *(bs.get("khau") or [])]
                 if isinstance(x, dict) and x.get("chi_dem")), "")


def so_voi_goc(tom: dict, ts: dict, tom_goc: dict, ts_goc: dict, id_goc: str, moc: dict) -> dict:
    """Một độ nhạy so với phân tích gốc theo mốc SAP §9: từng ước lượng chênh bao nhiêu, có đổi chiều không, có qua mốc
    không. Biến chỉ có ở một bên (mô hình bỏ/thêm biến, biến chia nhóm) được liệt kê, không coi là «không nhạy».

    `theo_sap` (27/12/2026): không so được vì chính SAP định chỉ báo số người khi mẫu số nhỏ — kết quả đã đủ, không còn
    việc nào cho thống kê viên."""
    a, b = _bang_so_sanh(tom_goc, ts_goc), _bang_so_sanh(tom, ts)
    hang, le = [], []
    if len(a["ty_le"]) == len(b["ty_le"]) == 1:  # định nghĩa thay thế đổi tên cột: một tỷ lệ so với một tỷ lệ
        (ten, moi), goc = next(iter(b["ty_le"].items())), next(iter(a["ty_le"].values()))
        hang.append(_mot_hang_so_sanh(ten, "ty_le", goc, moi, moc))
    else:
        hang += [_mot_hang_so_sanh(t, "ty_le", a["ty_le"][t], v, moc) for t, v in b["ty_le"].items() if t in a["ty_le"]]
        le += sorted(set(a["ty_le"]) ^ set(b["ty_le"]))
    hang += [_mot_hang_so_sanh(t, "ty_so", a["ty_so"][t], v, moc) for t, v in b["ty_so"].items() if t in a["ty_so"]]
    le += sorted(set(a["ty_so"]) ^ set(b["ty_so"]))
    ra = {"id": id_goc, "moc": moc, "hang": hang, "nhay": [h["ten"] for h in hang if h["nhay"]], "chi_mot_ben": le}
    if not hang:
        ra["khong_so_duoc"] = "không có ước lượng nào ở cả hai phân tích (chỉ báo số người, hoặc không cùng thước đo)"
        ly_do = [f"{ben} có {x}" for ben, x in (("phân tích gốc", _chi_dem_theo_sap(tom_goc)),
                                               ("độ nhạy này", _chi_dem_theo_sap(tom))) if x]
        if ly_do:
            ra |= {"khong_so_duoc": "; ".join(ly_do), "theo_sap": True}
    return ra


def them_so_voi_goc(d: Path, ket: list, phan_tich: list, moc: dict | None) -> None:
    """Ghi `so_voi_goc` vào từng độ nhạy ĐÃ CHẠY của chỉ mục. Phân tích gốc chưa chạy trong lượt này ⇒ nói rõ không so
    được, không lấy số của lượt trước."""
    theo_id = {x["id"]: x for x in ket}
    dac_ta = {pt["id"]: pt for pt in phan_tich if isinstance(pt, dict) and pt.get("id")}
    for x in ket:
        pt = dac_ta.get(x["id"]) or {}
        ts = pt.get("tham_so") or {}
        if x.get("trang_thai") != "DA_CHAY" or not moc or pt.get("vai") != "do_nhay":
            continue
        tom = _doc_json(d / f"{x['gate']}_analysis_summary.json")
        if ts.get("loai_bo_sung") == "poisson_chia_nhom":
            bs = tom.get("bo_sung") or {}
            x["so_voi_goc"] = so_voi_goc({"poisson_pr": bs.get("chia_nhom")}, {}, {"poisson_pr": bs.get("tuyen_tinh")},
                                         {}, "mô hình tuyến tính trên cùng tập ca đầy đủ", moc)
        elif pt.get("so_voi"):
            goc = theo_id.get(pt["so_voi"]) or {}
            if goc.get("trang_thai") != "DA_CHAY":
                x["so_voi_goc"] = {"id": pt["so_voi"], "moc": moc, "hang": [], "nhay": [], "chi_mot_ben": [],
                                   "khong_so_duoc": f"{pt['so_voi']}: "
                                                    f"{goc.get('trang_thai') or 'chưa chạy trong lượt này'}"}
            else:
                x["so_voi_goc"] = so_voi_goc(tom, ts, _doc_json(d / f"{goc['gate']}_analysis_summary.json"),
                                             dac_ta[pt["so_voi"]].get("tham_so") or {}, pt["so_voi"], moc)


def so_le_doi_chieu(h: dict) -> int:
    """Số chữ số lẻ khi in hai tỷ số cạnh nhau: tỷ số đổi chiều mà làm tròn hai chữ số thành đúng 1,00 thì in ba
    («1,02 → 0,998, đổi chiều»; 27/12/2026 từng in «1,02 → 1,00 … đổi chiều», đọc không thấy đổi chiều ở đâu)."""
    return 3 if h.get("doi_chieu") and "1.00" in (f"{h['goc']:.2f}", f"{h['do_nhay']:.2f}") else 2


def bien_chi_mot_ben(sv: dict) -> list[str]:
    """Biến chỉ có ở một trong hai mô hình; biến bị chia theo phân vị kể một lần, không kể từng nhóm phân vị."""
    return list(dict.fromkeys(re.sub(r"_q_\d+$", "", str(t)) for t in sv.get("chi_mot_ben") or []))


def dong_so_voi_goc(sv: dict) -> str:
    """Một câu: độ nhạy có làm kết quả đổi quá mốc SAP §9 không."""
    if sv.get("khong_so_duoc"):
        return (f"so với {sv['id']}: {'không so theo SAP' if sv.get('theo_sap') else 'chưa so được'} — "
                f"{sv['khong_so_duoc']}")

    def mot(h: dict) -> str:
        if h["loai"] == "ty_le":
            return (f"`{h['ten']}`: {_so(h['goc'], 1)}% → {_so(h['do_nhay'], 1)}% "
                    f"(chênh {_so(h['chenh'], 1)} điểm phần trăm)")
        cs = so_le_doi_chieu(h)
        return (f"`{h['ten']}`: {_so(h['goc'], cs)} → {_so(h['do_nhay'], cs)} (đổi {_so(h['chenh'], 1)}%"
                + (", đổi chiều" if h.get("doi_chieu") else "") + ")")

    nhay = [h for h in sv["hang"] if h["nhay"]]
    if nhay:
        return f"so với {sv['id']}: NHẠY với giả định ở {len(nhay)}/{len(sv['hang'])} ước lượng — " \
               + "; ".join(map(mot, nhay))
    if len(sv["hang"]) == 1:
        return f"so với {sv['id']}: không qua mốc — {mot(sv['hang'][0])}"
    return f"so với {sv['id']}: không ước lượng nào trong {len(sv['hang'])} ước lượng so được qua mốc"


def ap_don_vi_1sd(study: str, pt: dict) -> tuple[dict, dict]:
    """don_vi_phoi_nhiem «1SD» ⇒ số: độ lệch chuẩn (ddof = 1) của phơi nhiễm trên ĐÚNG tập ca của mô hình (quần thể
    phân tích sau lọc, đủ kết cục · phơi nhiễm · hiệp biến) — cùng tập ca run_stats_analysis dùng. Trả (mục đã sửa —
    bản sao; nhật ký)."""
    import pandas as pd  # noqa: PLC0415
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    ts = dict(pt["tham_so"])
    can = [c for c in (ts.get("outcome"), ts.get("group"), ts.get("time"), ts.get("event"),
                       *(ts.get("covariates") or [])) if c]
    df, _csv, _man = PSB.doc_df(study, can, ts.get("loc"))
    x = pd.to_numeric(df[ts["group"]], errors="coerce")
    o = df[can].notna().all(axis=1) & x.notna()
    sd = float(x[o].std(ddof=1)) if int(o.sum()) > 1 else float("nan")
    if not sd > 0:
        raise TuChoi(f"không tính được độ lệch chuẩn của {ts['group']} (n = {int(o.sum())})")
    nk = {"bien": ts["group"], "sd": sd, "n": int(o.sum()),
          "cach_tinh": "độ lệch chuẩn mẫu (ddof = 1) trên tập ca đủ biến của mô hình"}
    ts["don_vi_phoi_nhiem"] = sd  # run_stats_analysis + cầu nối R/SPSS chia phơi nhiễm cho 1 SD ở mọi họ mô hình
    return dict(pt, tham_so=ts), nk


def lenh_chay(args) -> int:
    d = thu_muc(args.study)
    dt = doc_dac_ta(d)
    k = kiem_dac_ta(d, dt)
    if k["loi"]:
        raise TuChoi("đặc tả không hợp lệ: " + "; ".join(k["loi"][:5]))
    gia_lap = BPS.la_de_tai_gia_lap(d)
    if k["duyet"] != "DA_DUYET" and not gia_lap:
        raise TuChoi(f"đặc tả {k['duyet']} — chỉ chạy khi thống kê viên/PI đã duyệt (dấu {k['dau']})")
    import cau_noi_spss as S  # noqa: PLC0415 — kiểm khoá G5 bằng ĐÚNG hàm của cổng

    try:
        csv_khoa, man_khoa = S.tim_du_lieu_khoa(args.study)
    except Exception as e:  # noqa: BLE001
        raise TuChoi(f"chưa có dữ liệu ĐÃ KHOÁ (G5) dùng được: {e}") from e
    chi = {x.strip() for x in (args.chi or "").split(",") if x.strip()}
    nk = d / THU_MUC_NHAT_KY
    nk.mkdir(exist_ok=True)
    ket: list[dict] = []
    ma = 0
    for pt in k["phan_tich"]:
        if chi and pt["id"] not in chi:
            continue
        muc = {"id": pt["id"], "vai": pt["vai"], "sap_muc": pt.get("sap_muc"), "mo_ta": pt.get("mo_ta")}
        if pt.get("chua_tu_dong"):
            ket.append(muc | {"trang_thai": "CHUA_TU_DONG", "ly_do": pt["chua_tu_dong"]})
            print(f"⏸  {pt['id']}: CHỜ thống kê viên làm tay — {pt['chua_tu_dong']}")
            continue
        gate = gate_cua(pt)
        ts_pt = pt.get("tham_so") or {}
        if ts_pt.get("bang_chung"):  # định tính: kiểm bằng chứng thủ tục — không phải phép tính, không kiểm chéo
            import bang_chung_dinh_tinh as BCD  # noqa: PLC0415

            bc = BCD.kiem(d, args.study, ts_pt["bang_chung"])
            tt = "DA_KIEM" if bc["trang_thai"] == BCD.DA_KIEM else "THIEU_BANG_CHUNG"
            ket.append(muc | {"gate": gate, "trang_thai": tt, "uoc_luong": bc,
                              "ly_do": "; ".join(bc["thieu"]) or None})
            print(f"{'✓' if tt == 'DA_KIEM' else '✗'} {pt['id']}: {bc['nhan']} — {'; '.join(bc['thieu']) or 'đủ'}")
            continue
        if ts_pt.get("quy_tac_epv"):  # giảm tham số theo thứ tự định trước — chỉ đếm kết cục và cấu trúc biến
            try:
                pt, qe = ap_quy_tac_epv_dac_ta(args.study, pt)
            except Exception as e:  # noqa: BLE001
                muc |= {"gate": gate, "trang_thai": "LOI", "ly_do": f"quy tắc EPV: {e}"[:500]}
                ket.append(muc)
                ma = 1
                print(f"   ✗ lỗi quy tắc EPV — {e}")
                continue
            muc["quy_tac_epv"] = qe
            ts_pt = pt.get("tham_so") or {}
            if qe.get("khong_chay"):
                _ghi_tom_tat_khong_chay(d, args.study, gate, ts_pt, qe, csv_khoa, man_khoa)
                ket.append(muc | {"gate": gate, "trang_thai": KHONG_CHAY_THEO_SAP,
                                  "ma_khong_chay": qe["khong_chay"]["ma"], "ly_do": qe["khong_chay"]["ly_do"]})
                print(f"⏹  {pt['id']}: không chạy theo SAP — {qe['khong_chay']['ly_do']}")
                continue
            print(f"   quy tắc EPV: áp tới bước {qe['buoc_ap']} · EPV cuối {qe['epv_cuoi']:.2f}")
        if ts_pt.get("don_vi_phoi_nhiem") == DON_VI_1SD:  # định nghĩa thay thế: phơi nhiễm liên tục, mỗi 1 SD
            try:
                pt, sd1 = ap_don_vi_1sd(args.study, pt)
            except Exception as e:  # noqa: BLE001
                muc |= {"gate": gate, "trang_thai": "LOI", "ly_do": f"đơn vị 1 SD: {e}"[:500]}
                ket.append(muc)
                ma = 1
                print(f"   ✗ lỗi đơn vị 1 SD — {e}")
                continue
            muc["don_vi_1sd"] = sd1
            ts_pt = pt.get("tham_so") or {}
            print(f"   đơn vị phơi nhiễm: 1 SD của {sd1['bien']} = {sd1['sd']:.4g} (n = {sd1['n']})")
        if ts_pt.get("bien_thua"):  # quy tắc bỏ biến thưa định trước — phân bố của chính biến, trước khi xem kết cục
            try:
                pt, bt = ap_bien_thua_dac_ta(args.study, pt)
            except Exception as e:  # noqa: BLE001
                muc |= {"gate": gate, "trang_thai": "LOI", "ly_do": f"quy tắc biến thưa: {e}"[:500]}
                ket.append(muc)
                ma = 1
                print(f"   ✗ lỗi quy tắc biến thưa — {e}")
                continue
            muc["bien_thua"] = bt
            print(f"   quy tắc biến thưa: bỏ {bt['bo'] or 'không biến nào'} (ngưỡng {bt['toi_thieu']})")
        pt, hg = ap_hat_giong_sap(pt, k.get("seed_sap"))  # 30/11/2026: thủ tục ngẫu nhiên theo hạt giống SAP §10
        if hg:
            muc["hat_giong"] = hg
        if ts_pt.get("pls_sem"):  # R seminr + cSEM (kiểm chéo nằm trong lượt) — tự đọc bộ khoá bằng cùng hàm của cổng
            lenh = [sys.executable, str(TOOLS / "pls_sem.py"), "chay", "--study", args.study, "--gate", gate,
                    *doi_so_run_stats(pt)]  # fmt: skip
        elif ts_pt.get("phan_tich_nhan_to"):  # R psych/lavaan — tự đọc bộ khoá bằng cùng hàm của cổng; không kiểm chéo
            lenh = [sys.executable, str(TOOLS / "phan_tich_nhan_to_r.py"), "chay", "--study", args.study,
                    "--gate", gate, *doi_so_run_stats(pt)]  # fmt: skip
        elif ts_pt.get("loai_bo_sung"):  # phân tích SAP bổ sung — tự đọc bộ khoá bằng cùng hàm của cổng
            lenh = [sys.executable, str(TOOLS / "phan_tich_sap_bo_sung.py"), "--study", args.study, "--gate", gate,
                    *doi_so_run_stats(pt)]  # fmt: skip
        else:
            cong_cu = "phan_tich_thiet_ke_dac_thu.py" if (pt.get("tham_so") or {}).get("loai_dac_thu") else \
                "run_stats_analysis.py"
            lenh = [sys.executable, str(TOOLS / cong_cu), "--data", str(csv_khoa), "--study", args.study,
                    "--gate", gate, *doi_so_run_stats(voi_hiep_bien_so(pt, k["hiep_bien_so"])),
                    *(["--kiem-cheo"] if args.kiem_cheo else [])]  # fmt: skip
        print(f"▶  {pt['id']} ({pt['vai']}, {pt.get('sap_muc')}) — gate {gate}", flush=True)
        bat_dau_pt = time.time()
        try:
            r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=THOI_HAN, stdin=subprocess.DEVNULL, cwd=BASE, check=False)  # fmt: skip
            ma_pt, out, err = r.returncode, r.stdout, r.stderr
        except subprocess.TimeoutExpired:
            ma_pt, out, err = None, "", f"quá thời hạn {THOI_HAN} giây"
        (nk / f"{pt['id']}.log").write_text(out + ("\n--- stderr ---\n" + err if err else ""), encoding="utf-8",
                                            newline="\n")  # fmt: skip
        tom = _doc_json(d / f"{gate}_analysis_summary.json")
        muc |= {"gate": gate, "ma_thoat": ma_pt, "nhat_ky": f"{THU_MUC_NHAT_KY}/{pt['id']}.log"}
        if ma_pt != 0 or not tom:
            muc |= {"trang_thai": "LOI", "ly_do": ly_do_loi(out, err)}
            # 01/12/2026: công cụ con đã ghi tệp kiểm chéo TRONG LƯỢT NÀY (mtime ≥ lúc bắt đầu — tệp cũ của lượt trước
            # không được quy cho lượt này) ⇒ ghi trạng thái + đại lượng lệch để báo cáo tự nói nguyên nhân.
            if kc := doc_kiem_cheo_trong_luot(d / f"{gate}_kiem_cheo.json", bat_dau_pt):
                muc["kiem_cheo"] = kc.get("trang_thai") or "KHONG_DO_DUOC"
                if lech := lech_kiem_cheo(kc):
                    muc["kiem_cheo_lech"] = lech
            ma = 1
            print(f"   ✗ lỗi (mã {ma_pt}) — {muc['ly_do'][:200]}")
        elif kch := _khong_chay_trong_tom_tat(tom):
            muc |= {"trang_thai": KHONG_CHAY_THEO_SAP, "ma_khong_chay": kch.get("ma"), "ly_do": kch.get("ly_do")}
            print(f"   ⏹ không chạy theo SAP — {kch.get('ly_do')}")
        else:
            muc |= {"trang_thai": "DA_CHAY", "uoc_luong": _tom_tat_uoc_luong(tom, pt.get("tham_so"))}
            if b := bien_cua_uoc_luong(pt.get("tham_so"), muc["uoc_luong"]):
                muc["bien"] = b
            if args.kiem_cheo:
                kc = _doc_json(d / f"{gate}_kiem_cheo.json")
                muc["kiem_cheo"] = kc.get("trang_thai") or "KHONG_DO_DUOC"
                if muc["kiem_cheo"] in ("LECH", "LOI", "TU_CHOI"):
                    ma = max(ma, 1)
            print("   ✓ xong" + (f" · kiểm chéo {muc.get('kiem_cheo')}" if args.kiem_cheo else ""))
        ket.append(muc)
    them_so_voi_goc(d, ket, k["phan_tich"], k.get("moc_do_nhay_sap"))
    chi_muc = {
        "study": args.study,
        "luc": datetime.now().astimezone().isoformat(timespec="seconds"),
        "dac_ta": {"tep": TEP_DAC_TA, "dau": k["dau"], "duyet": k["duyet"], "sha256_sap": dt.get("sha256_sap")},
        "du_lieu_khoa": {"tep": str(csv_khoa.relative_to(d)) if csv_khoa.is_relative_to(d) else csv_khoa.name,
                         "sha256": sha256_tep(csv_khoa)},  # fmt: skip
        "kiem_cheo": bool(args.kiem_cheo),
        "kiem_cheo_tom": tom_kiem_cheo(bool(args.kiem_cheo), ket),
        # 05/12/2026 (G6-AUTO-17): dấu mã nguồn bộ máy lúc chạy — tái chạy so dấu này để phán lệch do mã đổi hay không
        "dau_ma_nguon": dau_ma_nguon(),
        "phan_mem": phan_mem_da_dung(),
        "phan_tich": ket,
        "nhan_bien": nhan_bien_chi_muc(d, args.study, ket),
        # trạng thái kiểm bằng chứng định tính (DA_KIEM · THIEU_BANG_CHUNG) chỉ ghi khi có — giữ khuôn đếm cũ
        "dem": {t: n for t in ("DA_CHAY", "LOI", "CHUA_TU_DONG", "DA_KIEM", "THIEU_BANG_CHUNG", KHONG_CHAY_THEO_SAP)
                if (n := sum(1 for x in ket if x["trang_thai"] == t)) or t in ("DA_CHAY", "LOI", "CHUA_TU_DONG")},
        "canh_bao": (["ĐỀ TÀI GIẢ LẬP — đặc tả chưa duyệt"] if k["duyet"] != "DA_DUYET" else []),
        "disclaimer": CAN_KIEM,
    }
    # 05/12/2026 (G6-AUTO-16): p hiệu chỉnh theo SAP §8 + nhãn thăm dò — cổng tính lại bằng ĐÚNG khoi_da_so_sanh
    chi_muc["da_so_sanh"] = khoi_da_so_sanh(k.get("da_so_sanh_sap"), k["phan_tich"], ket, k.get("alpha_sap"))
    # 23/12/2026 (G6-AUTO-05): so sánh ước lượng giữa các phân nhóm theo SAP §7 — cổng tính lại bằng ĐÚNG SPN.khoi
    chi_muc["phan_nhom"] = SPN.khoi(k.get("cach_phan_nhom_sap"), k["phan_tich"], ket)
    # 05/12/2026 (G6-AUTO-15): giả định của MÔ HÌNH CHÍNH (chẩn đoán THẬT trong tóm tắt của lượt chính) phán theo cách
    # xử lý SAP §5 định trước — cổng tính lại bằng ĐÚNG GD.khoi_tu_sap từ cùng tệp tóm tắt + hợp đồng rồi so
    chi_muc["gia_dinh"] = GD.khoi_tu_sap(_doc_json(d / TEP_TOM_TAT_CHINH) or None, k.get("gia_dinh_sap"),
                                         dinh_tinh=GD.chinh_dinh_tinh(ket))
    if kcp := ket_cuc_phu_o_bang1(k.get("ket_cuc_phu_sap") or [], k["phan_tich"],
                                  _doc_json(d / TEP_TOM_TAT_CHINH).get("table1")):
        chi_muc["ket_cuc_phu_bang1"] = kcp
    if tdm := _doc_json(d / TEP_TOM_TAT_CHINH).get("theo_doi_toi_moc"):  # 30/12/2026: theo dõi chưa tới mốc kết cục
        chi_muc["theo_doi_toi_moc"] = tdm
    md_hinh = ""
    if not getattr(args, "khong_ve", False):  # 21/11/2026: tự sinh biểu đồ kết quả theo thiết kế (hinh_g6)
        try:
            import hinh_g6 as HG6  # noqa: PLC0415

            meta = _doc_json(d / "study_meta.json")
            g1 = (meta.get("gate_params") or {}).get("G1") or {}
            # 30/11/2026: hình vẽ lại thủ tục ngẫu nhiên (mặt phẳng CE) ⇒ cùng hạt giống SAP đã dùng khi chạy
            hg = HG6.sinh(args.study, d, [ap_hat_giong_sap(p, k.get("seed_sap"))[0] for p in k["phan_tich"]
                                          if not chi or p["id"] in chi], chi_muc,
                          str(g1.get("design") or meta.get("design_code") or ""))
            chi_muc["bieu_do"] = {"tep": HG6.TEP_KQ, "dem": hg["dem"],
                                  "thieu_bat_buoc": (hg.get("kiem_danh_muc") or {}).get("thieu_bat_buoc", [])}
            md_hinh = HG6.md_bieu_do(hg)
            print(f"   biểu đồ: {hg['dem']['DA_VE']} hình · {hg['dem']['LOI']} lỗi → {HG6.THU_MUC}/")
        except Exception as e:  # noqa: BLE001 — biểu đồ lỗi không đổi kết quả thống kê
            chi_muc["bieu_do"] = {"loi": f"{type(e).__name__}: {str(e)[:300]}"}
            print(f"   ⚠ biểu đồ không sinh được: {chi_muc['bieu_do']['loi']}")
    (d / TEP_KQ_JSON).write_text(json.dumps(chi_muc, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    trang = md_chi_muc(chi_muc, ve_forest_g6(chi_muc, d), nhan_de_tai(d, args.study))
    (d / TEP_KQ_MD).write_text(trang + md_hinh, encoding="utf-8", newline="\n")
    dm = chi_muc["dem"]
    print(f"\n══ SAP G6 — {args.study}: {dm['DA_CHAY']} đã chạy · {dm['LOI']} lỗi · "
          f"{dm['CHUA_TU_DONG']} chờ làm tay"
          + (f" · {dm[KHONG_CHAY_THEO_SAP]} không chạy theo SAP" if dm.get(KHONG_CHAY_THEO_SAP) else "")
          + (f" · bằng chứng thủ tục: {dm.get('DA_KIEM', 0)} đủ, {dm.get('THIEU_BANG_CHUNG', 0)} thiếu"
             if dm.get("DA_KIEM") or dm.get("THIEU_BANG_CHUNG") else "") + " ══")
    print(f"✓ {d / TEP_KQ_MD}\n{CAN_KIEM}")
    return ma


def _so(x, chu_so: int = 2) -> str:
    """Số theo quy ước văn bản tiếng Việt: dấu phẩy thập phân."""
    try:
        return f"{float(x):.{chu_so}f}".replace(".", ",")
    except (TypeError, ValueError):
        return "—"


def _pt(x) -> str:
    """Tỷ lệ 0–1 in phần trăm một chữ số lẻ, không kèm dấu %; khác không mà làm tròn thành 0,0 ⇒ «< 0,1», cùng quy ước
    với bảng của từng phân tích (27/12/2026: chỉ mục in «0,0–1,2», bảng in «< 0,1–1,2%» cho cùng một khoảng)."""
    return "< 0,1" if x and not round(100 * x, 1) else _so(100 * x, 1)


def _p(x) -> str:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return ""
    return "p < 0,001" if v < 0.001 else f"p = {_so(v, 3)}"


def _ktc(ci) -> str:
    if not (isinstance(ci, (list, tuple)) and len(ci) == 2) or ci[0] is None or ci[1] is None:
        return ""  # 23/12/2026: dưới 2 cụm có mã ⇒ không có KTC — không in «(KTC 95% ———)»
    # 26/12/2026: cận 0,997 in hai chữ số thành «1,00» dù p < 0,05 ⇒ cận làm tròn thành 0 hoặc 1 thì in ba chữ số
    cs = 3 if any(_so(x) in ("0,00", "-0,00", "1,00") and x not in (0, 1) for x in ci) else 2
    return f" (KTC 95% {_so(ci[0], cs)}–{_so(ci[1], cs)})"


def _ktc_pct(ci) -> str:
    """KTC 95% của một TỶ LỆ (0–1) in theo phần trăm một chữ số thập phân — bản đồ chứng cứ (Wilson)."""
    if not (isinstance(ci, (list, tuple)) and len(ci) == 2):
        return ""
    return f", KTC 95% {_so(100 * ci[0], 1)}–{_so(100 * ci[1], 1)}%"


#: (khoá trong uoc_luong, nhãn thước đo, khoá ước lượng, khoá KTC) — thứ tự ưu tiên khi một lượt có nhiều mô hình
_THUOC_DO_G6 = (("poisson_pr", "PR hiệu chỉnh", "PR_adj", "CI_95"),
                ("thu_tu", "OR chung hiệu chỉnh", "OR_adj", "CI_95"),
                ("da_bien", "OR hiệu chỉnh", "OR_adj", "CI_95"), ("hr_hieu_chinh", "HR hiệu chỉnh", "HR", "CI_95"),
                ("or_tho", "OR thô", "uoc_luong", "ci_95"))


def ty_so_g6(u: dict):
    """(nhãn, ước lượng, KTC) của tỷ số chính một lượt G6 — None khi lượt không có tỷ số (tỷ lệ, AUC…) hoặc có nhiều
    cặp nhóm (`nhom_cap`: không một con số nào đại diện cho cả biến)."""
    if u.get("nhom_cap"):
        nc = u["nhom_cap"]
        c = nc["cap"][0]
        return (nc["thuoc_do"], c.get("uoc_luong"), c.get("CI_95")) if len(nc["cap"]) == 1 else None
    for khoa, nhan, k_ul, k_ci in _THUOC_DO_G6:
        x = u.get(khoa) or {}
        # 24/12/2026: «So sánh thô hai nhóm» (mô hình chỉ có biến nhóm) từng in «PR hiệu chỉnh»
        muc = " thô" if x.get("chi_bien_nhom") else " hiệu chỉnh"
        if x.get(k_ul) is not None:
            nhan = f"{ten_ty_so(x)} hiệu chỉnh" if khoa == "poisson_pr" else nhan
            return nhan.replace(" hiệu chỉnh", muc), x.get(k_ul), x.get(k_ci)
        if khoa == "da_bien" and x.get("beta") is not None:
            return f"β{muc}", x.get("beta"), x.get("CI_95")
    return None


def _moi_don_vi_g6(u: dict) -> str:
    """« (mỗi k đơn vị)» sau tên thước đo: chỉ mục từng in tỷ số cho mỗi k đơn vị mà không nói k (26/12/2026)."""
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    return PSB.moi_don_vi(u.get("don_vi_phoi_nhiem"))


#: khoá của `uoc_luong` mà ước lượng chính là hiệu ứng của biến nhóm, ngoài các tỷ số của `ty_so_g6`
_HIEU_UNG_CUA_NHOM = ("nhom_cap", "hr_cap", "md_tho", "do_lap", "canh_tranh", "ca_thuan_tap", "diem_xu_huong",
                      "nhi_thuc_am")


def bien_cua_uoc_luong(ts: dict | None, u: dict | None) -> str | None:
    """Biến mà ước lượng mở đầu ô nói tới. 26/12/2026: đề tài khảo sát nhiều yếu tố lấy yếu tố đầu làm `group`, nên
    nhiều dòng của chỉ mục cùng in «PR hiệu chỉnh» mà không nói là của yếu tố nào. Ô mở đầu bằng một tỷ lệ, một chỉ số
    đo lường hay câu tóm thì không phải hiệu ứng của biến nào ⇒ None."""
    ts, u = ts or {}, u or {}
    dau = next(iter(_bo_sung(u).get("dong") or []), {})
    if not (ty_so_g6(u) or any(u.get(k) for k in _HIEU_UNG_CUA_NHOM) or dau.get("kieu") in (
            "ty_so", "chenh", "he_so")):
        return None
    ch = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}
    b = ts.get("group") or ch.get("group") or ch.get("x")
    return str(b) if b else None


def nhan_bien_chi_muc(d: Path, study: str, ket: list) -> dict[str, str]:
    """{tên cột: nhãn từ điển} của các biến mà cột ước lượng nhắc tới; không có từ điển ⇒ {} (trang giữ tên cột)."""
    ten = list(dict.fromkeys(x["bien"] for x in ket if x.get("bien")))
    try:
        import hinh_g6 as HG6  # noqa: PLC0415

        td = HG6._nhan_de_tai(Path(d), study) if ten else {}
    except Exception:  # noqa: BLE001
        return {}
    nhan = {t: re.sub(r"\s+", " ", str((td.get(t) or {}).get("nhan") or "")).strip() for t in ten}
    return {t: v for t, v in nhan.items() if v and v != t}


def _cua_bien_tren_hinh(cm: dict, x: dict) -> str:
    """« của <nhãn>» sau thước đo trên hình: nhãn từ điển, bỏ phần giải thích khi nhãn dài."""
    import bieu_do_chung as BC  # noqa: PLC0415

    if not (b := x.get("bien")):
        return ""
    nhan = (cm.get("nhan_bien") or {}).get(b, b)
    if len(nhan) > 40:
        nhan = re.split(r"\s*(?:[(;:]| — )", nhan, maxsplit=1)[0]
    return f" của {BC.nhan_giua_cau(nhan)}"


def _chu_gan_da_tri(u: dict, x: dict) -> str:
    """«; gán đa trị m = 20 — ca đầy đủ 1,10 (…)» cho lượt lấy số gộp Rubin; MI lỗi thì nói rõ đang là ca đầy đủ."""
    if x.get("gan_da_tri"):
        c = x.get("ca_day_du") or {}
        ul = next((c[k] for k in ("PR_adj", "OR_adj", "HR", "beta") if c.get(k) is not None), None)
        return f"; gán đa trị m = {x['gan_da_tri']}" + (f" — ca đầy đủ {_so(ul)}{_ktc(c.get('CI_95'))}"
                                                       if ul is not None else "")
    return "; ca đầy đủ — gán đa trị không chạy được" if u.get("mi_khong_chay") else ""


def _dong_nhom_cap(u: dict) -> str:
    """«OR hiệu chỉnh: nhóm 1 so với 0 3,14 (KTC 95% …); …; kiểm định chung p < 0,001» cho biến nhóm phân loại."""
    x = u["nhom_cap"]
    kd = x.get("kiem_dinh_chung") or {}
    chung = _p(x.get("p_chung")) or f"không báo ({kd.get('loi') or kd.get('khong_ktc') or 'không tính được'})"
    ly = next((c.get(k) for k in ("khong_ktc", "chi_mo_ta") for c in x["cap"] if c.get(k)), None)
    return (f"{x.get('thuoc_do') or 'Ước lượng'}: " + "; ".join(
        f"nhóm {c['nhom']} so với {c['chuan']} {_so(c.get('uoc_luong'))}{_ktc(c.get('CI_95'))}" for c in x["cap"])
        + f"; kiểm định chung {chung}"
        + (f"; {_CHU_BIEN_CO_HIEM.get(x['bien_co_hiem'], x['bien_co_hiem'])}" if x.get("bien_co_hiem") else "")
        + (f"; gán đa trị m = {x['gan_da_tri']}" if x.get("gan_da_tri") else
           "; ca đầy đủ — gán đa trị không chạy được" if u.get("mi_khong_chay") else "")
        + (f"; {ly}" if ly else ""))


def _dong_bo_sung(x: dict) -> str:
    """Ước lượng của một phân tích bổ sung (26/12/2026): từng dòng «nhãn, số (KTC 95%), p» rồi câu tóm."""
    import chuan_trinh_bay as CTB  # noqa: PLC0415

    def mot(h: dict) -> str:
        ghi = f"; {h['ghi']}" if h.get("ghi") else ""
        nhan = f"{h['nhan']}:" if re.search(r"\d$", h["nhan"]) else h["nhan"]  # «mức 1 1,00» đọc thành một số
        if h["kieu"] == "p":
            return f"{nhan} {_p(h['p'])}"
        if h["kieu"] == "dem":
            return f"{nhan} {h['tu']}/{h['mau']} người{ghi}"
        if h["kieu"] in ("phan_tram", "chenh"):
            in_so, don_vi = (_pt, "%") if h["kieu"] == "phan_tram" else (lambda v: _so(v, 3), "")
            ci = h.get("ci_95")
            co = isinstance(ci, (list, tuple)) and len(ci) == 2 and None not in ci
            noi = " đến " if co and min(ci) < 0 else "–"
            ktc = f" (KTC 95% {in_so(ci[0])}{noi}{in_so(ci[1])})" if co else ""
            return (f"{nhan} {in_so(h['uoc_luong'])}{don_vi}{ktc}"
                    + (f", {h['tu']}/{h['mau']} người" if h.get("mau") is not None else "") + ghi)
        return f"{nhan} {_so(h['uoc_luong'])}{_ktc(h.get('ci_95'))}" + (f"; {_p(h['p'])}" if _la_p(h.get("p")) else "")

    chu = "; ".join([*map(mot, x.get("dong") or []), *([x["chu"]] if x.get("chu") else [])])
    return chu if chu.startswith("n = ") else CTB.hoa_dau(chu)


def _dong_nhan_to(x: dict) -> str:
    """Số nhân tố gợi ý và chỉ số phù hợp của mô hình khẳng định (21/11/2026; vào chỉ mục Markdown 26/12/2026)."""
    ra = [f"{x['so_nhan_to_song_song']} nhân tố theo phân tích song song"] \
        if x.get("so_nhan_to_song_song") is not None else []
    if x.get("cfa_hoi_tu") is False:
        return "; ".join([*ra, "mô hình khẳng định không hội tụ"])
    if x.get("cfa_nghiem_khong_hop_le"):  # 27/12/2026: trang từng in «CFI 0,99» của một nghiệm có phương sai âm
        return "; ".join([*ra, "mô hình khẳng định có nghiệm không hợp lệ, không dùng các chỉ số phù hợp"])
    cs = [f"{ten} {_so(x[k])}" for k, ten in (("cfi_scaled", "CFI"), ("tli_scaled", "TLI"), ("rmsea_scaled", "RMSEA"),
                                              ("srmr", "SRMR")) if x.get(k) is not None]
    return "; ".join([*ra, *(["mô hình khẳng định: " + ", ".join(cs)] if cs else [])])


def _cat_gon(chu: str, dai: int = 160) -> str:
    """Ô của bảng chỉ mục: quá dài thì cắt ở ranh giới một ý và nói rõ còn nữa — cắt giữa một con số làm đọc sai số."""
    if len(chu) <= dai:
        return chu
    dau = chu[:dai + 1]
    cat = max(dau.rfind("; "), dau.rfind(" · "))
    return (dau[:cat] if cat > 0 else dau[:dau.rfind(" ")]) + "; … (đủ ở tệp của phân tích)"


def _dong_ty_le(ds: list) -> str:
    """Tỷ lệ của một lượt. Nhiều cột ⇒ từng cột kèm tên: chỉ cột đầu từng được in, không nêu tên, nên phân tích hai câu
    hỏi đọc ra như chỉ có một con số (26/12/2026)."""
    def mot(x: dict, dau: str) -> str:
        ci = x.get("ci_95")
        if x.get("chi_dem"):
            return f"{dau}{x.get('so_su_kien')}/{x.get('n')} người; {x.get('ly_do_nguong')}"
        co = isinstance(ci, (list, tuple)) and len(ci) == 2
        return (f"{dau or 'Tỷ lệ '}{_so(x.get('ty_le'), 1)}%"
                + (f" (KTC 95% {_pt(ci[0] / 100)}–{_pt(ci[1] / 100)})" if co else "")
                + (f"; n = {x.get('n')}" if x.get("n") is not None else "")
                + (f"; {x['ly_do_nguong']}" if x.get("chi_mo_ta") else ""))

    return mot(ds[0], "") if len(ds) == 1 else "Tỷ lệ " + "; ".join(mot(x, f"`{x.get('cot')}`: ") for x in ds)


def dinh_dang_uoc_luong(u: dict) -> str:
    """Ước lượng chính của MỘT lượt viết theo chuẩn trình bày: thước đo, ước lượng (KTC 95%), p — thay chuỗi JSON thô
    (19/11/2026, bác sĩ: «tất cả vấn đề liên quan số liệu phân tích, kết quả phân tích» phải đúng chuẩn)."""
    if not u:
        return ""
    if u.get("nhom_cap"):
        return _dong_nhom_cap(u)
    ts = ty_so_g6(u)
    if ts:
        nhan, ul, ci = ts
        x = next((u[k] for k, _n, k_ul, _c in _THUOC_DO_G6
                  if isinstance(u.get(k), dict) and (u[k].get(k_ul) is not None or u[k].get("beta") is not None)), {})
        thieu_can = isinstance(ci, (list, tuple)) and None in ci and not x.get("khong_ktc")
        return (f"{nhan}{_moi_don_vi_g6(u)} {_so(ul)}{_ktc(ci)}"
                + ("; không tìm được đủ hai cận KTC" if thieu_can else "")
                + (f"; {_p(x.get('p'))}" if _p(x.get("p")) else "")
                + (f"; {_CHU_BIEN_CO_HIEM[x['bien_co_hiem']]}" if x.get("bien_co_hiem") else "")
                + _chu_gan_da_tri(u, x) + (f"; {u['cach_tinh']}" if u.get("cach_tinh") else "")
                + (f"; không báo KTC: {x['khong_ktc']}" if x.get("khong_ktc") else "")
                + (f"; chỉ mô tả: {x['chi_mo_ta']}" if x.get("chi_mo_ta") else ""))
    if u.get("hr_cap"):
        x = u["hr_cap"]
        return (f"HR {x['mo_hinh']}: " + "; ".join(
            f"nhóm {c['nhom']} so với {c['chuan']} {_so(c.get('HR'))}{_ktc(c.get('CI_95'))}" for c in x["cap"])
            + (f"; kiểm định chung {_p(x['p_chung'])}" if _p(x.get("p_chung")) else "") + _chu_gan_da_tri(u, x)
            + (f"; {u['cach_tinh']}" if u.get("cach_tinh") else ""))
    if u.get("md_tho"):
        x = u["md_tho"]
        return f"Hiệu số trung bình {_so(x.get('uoc_luong'))}" + (f"; {_p(x.get('p'))}" if _p(x.get("p")) else "")
    if u.get("ty_le"):
        return _dong_ty_le(u["ty_le"])
    if u.get("chan_doan"):
        x = u["chan_doan"]
        return (f"AUC {_so(x.get('auc'))}{_ktc(x.get('ci_95'))}; độ nhạy {_so(x.get('do_nhay'))}; "
                f"độ đặc hiệu {_so(x.get('do_dac_hieu'))}")
    if u.get("du_bao"):
        x = u["du_bao"]
        if x.get("hieu_nang_theo_nhom"):
            return "Thống kê C của cùng mô hình — " + "; ".join(
                f"{t['bien']} = {m['muc']}: " + (f"{_so(m['c_statistic']['auc'])}{_ktc(m['c_statistic']['ci_95'])}"
                                                 if m.get("c_statistic") else str(m.get("ly_do")))
                for t in x["hieu_nang_theo_nhom"] for m in t["nhom"])
        return f"Thống kê C {_so(x.get('c_statistic'))}; điểm Brier {_so(x.get('brier'), 3)}"
    if u.get("gop"):
        x = u["gop"]
        return (f"RR gộp {_so(x.get('rr'))}{_ktc(x.get('ci_95'))}; I² {_so(x.get('i2'), 1)}%; "
                f"số nghiên cứu {x.get('k')}"
                + (f"; {HD.TEN_CACH_TINH['cach_gop'][x['cach_gop']]}" if x.get("cach_gop") else ""))
    if u.get("kinh_te"):
        x = u["kinh_te"]
        return f"ICER {_so(x.get('icer'), 0)}; chênh chi phí {_so(x.get('delta_c'), 0)}; chênh hiệu quả " \
               f"{_so(x.get('delta_e'), 3)}"
    if u.get("dinh_tinh"):
        x = u["dinh_tinh"]
        return f"{x.get('so_chu_de')} chủ đề từ {x.get('n')} bản ghi"
    if u.get("chuoi_thoi_gian"):
        x = u["chuoi_thoi_gian"]
        m, d = x.get("muc") or {}, x.get("doc") or {}
        return (f"Thay đổi mức {_so(m.get('uoc_luong'))}{_ktc(m.get('ci_95'))}; {_p(m.get('p'))} · thay đổi độ dốc "
                f"{_so(d.get('uoc_luong'))}{_ktc(d.get('ci_95'))}; {_p(d.get('p'))} · {x.get('n_truoc')} + "
                f"{x.get('n_sau')} điểm, ρ {_so(x.get('rho'))}")
    if u.get("truoc_sau"):
        x = u["truoc_sau"]
        if x.get("kieu_ket_cuc") == "nhi_phan":
            ci = x.get("ci_95")
            ktc = (f" (KTC 95% Newcombe {_so(100 * ci[0], 1)}–{_so(100 * ci[1], 1)})"
                   if isinstance(ci, (list, tuple)) and len(ci) == 2 and None not in ci else "")
            hieu = x.get("hieu_ty_le")
            return (f"Hiệu tỷ lệ sau − trước {_so(None if hieu is None else 100 * hieu, 1)} điểm %{ktc}; "
                    f"McNemar {_p(x.get('p')) or 'không tính (0 cặp bất tương hợp)'} "
                    f"(mid-p {_so(x.get('p_mid'), 3)}); n = {x.get('n')} cặp")
        return (f"Hiệu trung bình sau − trước {_so(x.get('hieu_tb'))}{_ktc(x.get('ci_95'))}; {_p(x.get('p'))}; "
                f"d_z {_so(x.get('d_z'))}; n = {x.get('n')} cặp")
    if u.get("do_lap"):
        x = u["do_lap"]
        nhan = ("Hiệu độ dốc nhóm × thời điểm" if x.get("uoc_luong_chinh") == "nhom_thoi_diem"
                else "Độ dốc theo thời điểm")
        mh = "mô hình hỗn hợp" if x.get("mo_hinh") == "lmm" else "GEE"
        if x.get("or") is not None:
            chinh = f"{nhan} OR {_so(x.get('or'))}{_ktc(x.get('or_ci_95'))}"
        else:
            chinh = f"{nhan} {_so(x.get('uoc_luong'))}{_ktc(x.get('ci_95'))}"
        return (f"{chinh}; {_p(x.get('p'))} · {mh}, {x.get('n_nguoi')} người, {x.get('n_quan_sat')} lần đo"
                + (f", ICC {_so(x.get('icc'))}" if x.get("icc") is not None else "")
                + (f", α {_so(x.get('alpha'))}" if x.get("alpha") is not None else ""))
    if u.get("canh_tranh"):  # 06/12/2026 (M2)
        x = u["canh_tranh"]
        bc = x.get("bien_co") or {}
        cif = x.get("cif") or {}
        moc = ""
        if cif.get("0") and cif.get("1"):
            m0, m1 = cif["0"][-1], cif["1"][-1]
            moc = (f"; CIF tại {_so(m0.get('moc'))}: nhóm 0 {_so(100 * m0['quan_tam'], 1)}% · nhóm 1 "
                   f"{_so(100 * m1['quan_tam'], 1)}%") if None not in (m0.get("quan_tam"), m1.get("quan_tam")) else ""
        cs2 = (f", biến cố cạnh tranh {_so(x.get('hr_canh_tranh'))}{_ktc(x.get('hr_canh_tranh_ci_95'))}"
               if x.get("hr_canh_tranh") is not None else "")
        return (f"sHR Fine–Gray nhóm {_so(x.get('shr'))}{_ktc(x.get('shr_ci_95'))}; {_p(x.get('p'))} · HR theo "
                f"nguyên nhân: biến cố quan tâm {_so(x.get('hr_quan_tam'))}{_ktc(x.get('hr_quan_tam_ci_95'))}{cs2}"
                f"{moc} · n = {x.get('n')}, {bc.get('quan_tam')} biến cố quan tâm, {bc.get('canh_tranh')} cạnh tranh")
    if u.get("ca_thuan_tap"):  # 17/12/2026 (loại 8/23)
        x = u["ca_thuan_tap"]
        ten = {"prentice": "Prentice", "barlow": "Barlow"}
        ts_ = x.get("ty_suat") or {}
        ty = (f"; tỷ suất /{_so(x.get('he_so_ty_suat'), 0)} người–thời gian: nhóm 0 {_so(ts_.get('0'))} · nhóm 1 "
              f"{_so(ts_.get('1'))}") if ts_ else ""
        return (f"HR Cox có trọng số {ten.get(x.get('phuong_phap_chinh'), x.get('phuong_phap_chinh'))} nhóm "
                f"{_so(x.get('hr'))}{_ktc(x.get('hr_ci_95'))}; {_p(x.get('p'))} · độ nhạy "
                f"{ten.get(x.get('phuong_phap_phu'), x.get('phuong_phap_phu'))} {_so(x.get('hr_phu'))}"
                f"{_ktc(x.get('hr_phu_ci_95'))}{ty} · tiểu thuần tập {x.get('n_tieu_thuan_tap')}/"
                f"{x.get('n_thuan_tap')} ({_so(None if x.get('ty_le_chon') is None else 100 * x['ty_le_chon'], 1)}%), "
                f"{x.get('n_ca')} ca ({x.get('n_ca_ngoai')} ngoài tiểu thuần tập), n = {x.get('n')}")
    if u.get("sinh_thai"):  # 17/12/2026 (loại 11/23) — không viết «α» (G7-AUTO-06 đối chiếu «α = số» với SAP §12)
        x = u["sinh_thai"]
        return (f"Tỷ số tỷ suất mỗi {_so(x.get('delta'), 0)} đơn vị phơi nhiễm {_so(x.get('rr'), 3)}"
                f"{_ktc(x.get('rr_ci_95'))}; {_p(x.get('p'))} · quasi-Poisson {_so(x.get('rr_qp'), 3)}"
                f"{_ktc(x.get('rr_qp_ci_95'))} · θ {_so(x.get('theta'))}, tỷ số hợp lý so với Poisson "
                f"{_so(x.get('lr'))} ({_p(x.get('p_lr'))}) · SMR toàn bộ {_so(x.get('smr_tong'), 3)} · n = "
                f"{x.get('n')} khu vực")
    if u.get("giai_thua"):  # 17/12/2026 (loại 13/23)
        x = u["giai_thua"]
        return (f"Yếu tố A: hiệu số trung bình {_so(x.get('hieu_a'))}{_ktc(x.get('ci_a'))}; {_p(x.get('p_a'))} · "
                f"yếu tố B: {_so(x.get('hieu_b'))}{_ktc(x.get('ci_b'))}; {_p(x.get('p_b'))} · tương tác A × B "
                f"{_so(x.get('tuong_tac'))}{_ktc(x.get('ci_tuong_tac'))}; {_p(x.get('p_tuong_tac'))} · thô A "
                f"{_so(x.get('tho_a'))}, B {_so(x.get('tho_b'))} · n = {x.get('n')}")
    if u.get("di_truyen"):  # 17/12/2026 (loại 12/23)
        x = u["di_truyen"]
        return (f"Tỷ số chênh mỗi bản sao alen thứ yếu {_so(x.get('or_moi_alen'), 3)}"
                f"{_ktc(x.get('or_ci_95'))}; {_p(x.get('p'))} · tần số alen thứ yếu ở chứng "
                f"{_so(x.get('maf_chung'), 4)} (ca {_so(x.get('maf_ca'), 4)}), Hardy–Weinberg ở chứng "
                f"{_p(x.get('hwe_p'))} · xu hướng Cochran–Armitage {_so(x.get('xh_chi'))} "
                f"({_p(x.get('xh_p'))}) · trội {_so(x.get('or_troi'), 3)}, lặn "
                f"{_so(x.get('or_lan'), 3)}, kiểu gen 2 bậc tự do {_so(x.get('g2_lr'))} "
                f"({_p(x.get('g2_p'))}) · n = {x.get('n')} ({x.get('n_ca')} ca, "
                f"{x.get('n_chung')} chứng)")
    if u.get("sccs"):  # 17/12/2026 (loại 10/23)
        x = u["sccs"]
        cs, bc, kt = x.get("cua_so") or {}, x.get("bien_co") or {}, x.get("kiem_truoc") or {}
        tr = (f" · cửa sổ trước phơi nhiễm IRR {_so(x.get('irr_truoc'))}{_ktc(x.get('irr_truoc_ci_95'))}"
              if x.get("irr_truoc") is not None else
              f" · kiểm phụ cửa sổ trước {kt.get('do_dai')} ngày IRR {_so(kt.get('irr'))}{_ktc(kt.get('irr_ci_95'))}"
              if kt.get("irr") is not None else "")
        return (f"IRR cửa sổ nguy cơ (ngày {cs.get('dau')}–{cs.get('cuoi')}) {_so(x.get('irr'))}"
                f"{_ktc(x.get('irr_ci_95'))}; {_p(x.get('p'))}{tr} · {bc.get('nguy_co')} biến cố trong cửa sổ nguy "
                f"cơ, {bc.get('doi_chung')} trong thời gian đối chứng · n = {x.get('n')} ca")
    if u.get("diem_xu_huong"):  # 06/12/2026 (M3)
        x = u["diem_xu_huong"]
        nn, ess = x.get("n_nhom") or {}, x.get("ess") or {}
        if x.get("uoc_luong_chinh") == "rd":
            ci, hieu = x.get("ci_95"), x.get("hieu")
            ktc = (f" (KTC 95% {_so(100 * ci[0], 1)}–{_so(100 * ci[1], 1)})"
                   if isinstance(ci, (list, tuple)) and len(ci) == 2 and None not in ci else "")
            chinh = (f"Hiệu nguy cơ IPTW ({x.get('uoc_luong')}) {_so(None if hieu is None else 100 * hieu, 1)} "
                     f"điểm %{ktc}")
        else:
            chinh = f"Hiệu trung bình IPTW ({x.get('uoc_luong')}) {_so(x.get('hieu'))}{_ktc(x.get('ci_95'))}"
        ty = "".join(f" · {nhan} {_so(x.get(k))}{_ktc(x.get(k + '_ci_95'))}" for k, nhan in (("rr", "RR"), ("or", "OR"))
                     if x.get(k) is not None)
        return (f"{chinh}; {_p(x.get('p'))}{ty} · cân bằng: |SMD| lớn nhất sau trọng số {_so(x.get('smd_max_sau'), 3)} "
                f"(ngưỡng {_so(x.get('smd_nguong'), 1)}) · n = {x.get('n')} (nhóm 1: {nn.get('1')}, nhóm 0: "
                f"{nn.get('0')}), cỡ mẫu hiệu dụng {_so(ess.get('1'), 1)}/{_so(ess.get('0'), 1)}"
                + (f", {x.get('ngoai_khoang')} người ngoài vùng chồng lấn" if x.get("ngoai_khoang") else ""))
    if u.get("nhi_thuc_am"):  # 06/12/2026 (M4)
        x = u["nhi_thuc_am"]
        nn, tho = x.get("n_nhom") or {}, x.get("ty_suat_tho") or {}
        don_vi = " trên một đơn vị thời gian" if x.get("co_offset") else " (số biến cố trung bình mỗi người)"
        return (f"Tỷ số tỷ suất (IRR, nhị thức âm) nhóm {_so(x.get('irr'))}{_ktc(x.get('ci_95'))}; {_p(x.get('p'))} · "
                f"tỷ suất thô{don_vi}: nhóm 1 {_so(tho.get('1'), 3)} · nhóm 0 {_so(tho.get('0'), 3)} · θ "
                f"{_so(x.get('theta'), 3)} (α {_so(x.get('alpha'), 3)}); quá phân tán so với Poisson "
                f"{_p(x.get('lr_p'))} · n = {x.get('n')} (nhóm 1: {nn.get('1')}, nhóm 0: {nn.get('0')})")
    if u.get("dong_thuan"):  # 06/12/2026 (M5)
        x = u["dong_thuan"]
        ng = x.get("nguong_lam_sang") or {}
        so_ng = (f" · ngưỡng lâm sàng ±{_so(ng.get('delta'))}: giới hạn "
                 f"{'trong' if ng.get('gioi_han_trong_nguong') else 'vượt'} ngưỡng" if ng else "")
        ci_icc = x.get("icc_ci_95")  # ICC báo 3 chữ số ⇒ KTC cũng 3 chữ số (0,93–0,98 che mất cận dưới 0,932)
        so_icc = (f" (KTC 95% {_so(ci_icc[0], 3)}–{_so(ci_icc[1], 3)})"
                  if isinstance(ci_icc, (list, tuple)) and len(ci_icc) == 2 else " (KTC không xác định)")
        return (f"Độ chệch ({x.get('chieu_hieu')}) {_so(x.get('do_chech'))}{_ktc(x.get('ci_95'))}; giới hạn đồng "
                f"thuận 95% {_so(x.get('gioi_han_duoi'))} đến {_so(x.get('gioi_han_tren'))} · ICC(A,1) "
                f"{_so(x.get('icc'), 3)}{so_icc} · chệch tỷ lệ {_p(x.get('chech_ty_le_p'))}"
                f"{so_ng} · n = {x.get('n')}, {x.get('ngoai_gioi_han')} hiệu ngoài giới hạn")
    if u.get("mot_nhanh"):  # 08/12/2026 (việc 3)
        x = u["mot_nhanh"]
        ci, muc = x.get("ci_chinh"), round(100 * (x.get("muc_ktc_chinh") or 0.9))
        so_ci = (f" (KTC {muc}% {_so(100 * ci[0], 1)}–{_so(100 * ci[1], 1)}%)"
                 if isinstance(ci, (list, tuple)) and len(ci) == 2 else "")
        ket = "bác bỏ H0" if x.get("bac_bo_h0") else "không bác bỏ H0"
        if x.get("thiet_ke") == "hai_giai_doan_simon":
            tk = x.get("tham_so_thiet_ke") or {}
            return (f"Tỷ lệ đáp ứng {x.get('x')}/{x.get('n')} = {_so(100 * x.get('ty_le', 0), 1)}%{so_ci} so với p0 "
                    f"{_so(100 * x.get('p0', 0), 1)}% · Simon (n1 {tk.get('n1')}, r1 {tk.get('r1')}, n "
                    f"{tk.get('n_ke_hoach')}, r {tk.get('r')}): x1 = {x.get('x1')}"
                    f"{' — dừng sau giai đoạn 1' if x.get('dung_giai_doan_1') else ''} · p theo thứ tự giai đoạn "
                    f"{_p(x.get('p'))}, ước lượng không chệch trung vị {_so(100 * x.get('uoc_luong_trung_vi', 0), 1)}%"
                    f" ⇒ {ket}")
        return (f"Tỷ lệ đáp ứng {x.get('x')}/{x.get('n')} = {_so(100 * x.get('ty_le', 0), 1)}%{so_ci} so với p0 "
                f"{_so(100 * x.get('p0', 0), 1)}% · nhị thức chính xác một phía {_p(x.get('p'))} ⇒ {ket}")
    if u.get("mr"):  # 10/12/2026 (YC-06)
        x = u["mr"]
        i_, e_, w_ = x.get("ivw") or {}, x.get("egger") or {}, x.get("trung_vi") or {}
        return (f"Ngẫu nhiên Mendel {x.get('n_snp')} SNP · IVW {_so(i_.get('beta'))}{_ktc(i_.get('ci_95'))}, "
                f"{_p(i_.get('p'))} · MR-Egger {_so(e_.get('beta'))}{_ktc(e_.get('ci_95'))}, hệ số chặn "
                f"{_so(e_.get('chan'), 4)} ({_p(e_.get('p_chan'))}) · trung vị có trọng số "
                f"{_so(w_.get('beta'))}{_ktc(w_.get('ci_95'))} · F trung bình {_so(x.get('f_tb'), 1)} · Q "
                f"{_so(i_.get('q'), 1)} ({_p(i_.get('p_q'))})")
    if u.get("ban_do"):  # 11/12/2026 (YC-06)
        x = u["ban_do"]
        nhom = "; ".join(f"{g.get('nhan')} {g.get('n')}/{x.get('n_nguon')} ({_so(100 * (g.get('ty_le') or 0), 1)}%"
                         f"{_ktc_pct(g.get('ci_95'))})"
                         for g in x.get("nhom") or [])
        cheo = (f" · bảng chéo với «{x.get('bien_cheo')}»: {x.get('so_o_trong')}/{x.get('so_o')} ô trống "
                f"(khoảng trống chứng cứ), n = {x.get('n_cheo')}" if x.get("bien_cheo") else "")
        return (f"Bản đồ chứng cứ {x.get('n_nguon')} nguồn theo «{x.get('bien')}» ({x.get('so_nhom')} nhóm; "
                f"{x.get('n_thieu')} nguồn thiếu mã): {nhom}{cheo} — mô tả, không gộp hiệu ứng")
    if u.get("gop_mang_luoi"):  # 11/12/2026 (YC-06)
        x = u["gop_mang_luoi"]
        # thang log (log HR/OR/RR): trình bày exp(hiệu ứng) và exp(KTC) — tỷ số, không phải log tỷ số
        cap = "; ".join(f"{r.get('can_thiep')} {_so(r['exp'][0])}{_ktc(r['exp'][1:])} (tỷ số)" if r.get("exp") else
                        f"{r.get('can_thiep')} {_so(r.get('te'))}{_ktc(r.get('ci_95'))}"
                        for r in x.get("so_voi_tham_chieu") or [])
        return (f"Gộp mạng lưới {x.get('k')} nghiên cứu, {x.get('n_can_thiep')} can thiệp — so với "
                f"{x.get('tham_chieu')} (ngẫu nhiên): {cap}; τ² {_so(x.get('tau2'), 4)}, I² "
                f"{_so(100 * (x.get('I2') or 0), 1)}%; Q giữa thiết kế {_so(x.get('q_giua'), 2)} "
                f"({_p(x.get('p_giua'))}); "
                f"P-score: {' > '.join(x.get('xep_hang') or [])}")
    if u.get("n_cua_1"):  # 11/12/2026 (YC-06)
        x = u["n_cua_1"]
        pl = x.get("phan_loai") or {}
        return (f"Loạt N-of-1 — {x.get('n')} người, {x.get('so_chu_ky')} chu kỳ: hiệu B − A gộp {_so(x.get('tb'))}"
                f"{_ktc(x.get('ci_95'))}, {_p(x.get('p'))}; ψ {_so(x.get('psi'))}, σ trong người {_so(x.get('sigma'))}"
                f"; từng người theo KTC 95%: dưới 0 — {pl.get('duoi_0')}, trên 0 — {pl.get('tren_0')}, chứa 0 — "
                f"{pl.get('chua_0')}")
    if u.get("mo_ta_ca"):  # 16/12/2026 (loại 3/23)
        x = u["mo_ta_ca"]
        return (f"Báo cáo ca — {x.get('so_moc')} mốc, theo dõi {_so(x.get('thoi_gian_theo_doi'), 0)} ngày: "
                + "; ".join(f"{c.get('ten')} {_so(c.get('dau'))} → {_so(c.get('cuoi'))} (thay đổi "
                            f"{_so(c.get('thay_doi'))})" for c in x.get("chi_so") or [])
                + " — mô tả, không kiểm định")
    if u.get("delphi"):  # 16/12/2026 (loại 4/23)
        x = u["delphi"]
        moi = f"/{x['n_moi']}" if x.get("n_moi") else ""
        return (f"Đồng thuận Delphi — {x.get('so_vong')} vòng, {x.get('so_muc')} mục, ngưỡng "
                f"{_so((x.get('nguong') or 0) * 100, 0)}%: đưa vào {x.get('so_dua_vao')}, loại {x.get('so_loai')}, "
                f"chưa đồng thuận {x.get('so_chua_dong_thuan')}; phản hồi "
                + ", ".join(f"vòng {p.get('vong')} {p.get('n')}{moi}" for p in x.get("phan_hoi") or [])
                + " — tổng hợp mô tả, không kiểm định")
    if u.get("pls_sem"):
        x = u["pls_sem"]
        return "PLS-SEM: " + "; ".join(f"{str(d.get('duong_dan')).replace(' -> ', ' → ')} β {_so(d.get('he_so'))}"
                                       f"{_ktc(d.get('ktc'))}" for d in x.get("duong_dan") or [])[:300] + \
            f" · kiểm chéo cSEM {x.get('kiem_cheo_csem')}"
    if u.get("nhan_to"):
        return _dong_nhan_to(u["nhan_to"])
    if _bo_sung(u).get("dong") or _bo_sung(u).get("chu"):
        return _dong_bo_sung(u["bo_sung"])
    loi = next((v.get("loi") for v in u.values() if isinstance(v, dict) and v.get("loi")), None)
    return f"lỗi mô hình: {loi}" if loi else ""


def _ty_so_bo_sung(u: dict, vai: str | None) -> tuple | None:
    """(thước đo, tỷ số, KTC) của phân tích bổ sung có đúng một tỷ số cho phơi nhiễm chính. Độ nhạy gán đa trị lấy số
    gộp: ca đủ dữ liệu của lượt đó chỉ là mô hình chính lặp lại. Cách ước lượng đã nằm ở tên phân tích trên hình."""
    dong = [h for h in _bo_sung(u).get("dong") or [] if h.get("kieu") == "ty_so" and h.get("ve", True)]
    chinh = [h for h in dong if not h.get("phu")]
    if len(chinh) != 1:
        return None
    h = next((h for h in dong if h.get("gan_da_tri")), chinh[0]) if vai == "do_nhay" else chinh[0]
    return chinh[0].get("thuoc_do") or chinh[0]["nhan"], h["uoc_luong"], h.get("ci_95")


def _ten_tren_hinh(mo_ta: str, ma: str, dai: int = 90) -> str:
    """Tên phân tích trên biểu đồ: mô tả dài của SAP rút về ý đầu và kèm mã để tra ở bảng (26/12/2026: nhãn chép nguyên
    câu mô tả, sáu tới mười dòng một điểm). Không cắt trong ngoặc; mô tả ngắn giữ trọn."""
    return mo_ta if len(mo_ta) <= dai else f"{_y_dau(mo_ta, dai)} ({ma})"


def _y_dau(mo_ta: str, dai: int) -> str:
    """Phần đầu của một mô tả dài, cắt ở ranh giới một ý và không cắt trong ngoặc; mô tả ngắn giữ trọn."""
    if len(mo_ta) <= dai:
        return mo_ta
    dau = mo_ta[:dai + 1]
    moc = [m.start() for m in re.finditer(r"; |: |, | \(", dau)
           if dau[:m.start()].count("(") == dau[:m.start()].count(")")]
    return dau[:moc[-1]] if moc else dau[:dau.rfind(" ")] + " …"


def _thuoc_do_chung(hang: list) -> str | None:
    """Thước đo của ít nhất hai phần ba số dòng ở hình có từ năm dòng: đưa lên tên trục, chỉ dòng khác mới ghi riêng."""
    ds = [h[4] for h in hang]
    pho = max(sorted(set(ds)), key=ds.count)
    return pho if len(ds) >= 5 and 3 * ds.count(pho) >= 2 * len(ds) else None


def ve_forest_g6(cm: dict, d: Path) -> str | None:
    """Forest plot các tỷ số (phân tích chính, nhóm nhỏ, độ nhạy) có KTC 95% — từ SỐ LIỆU THẬT của lượt chạy. Dưới 2
    tỷ số hoặc thiếu matplotlib ⇒ None (chỉ mục vẫn có bảng)."""
    hang = []
    for x in cm.get("phan_tich") or []:
        u = x.get("uoc_luong") or {}
        ts = ty_so_g6(u) or _ty_so_bo_sung(u, x.get("vai"))
        nc = u.get("nhom_cap") or {}
        cap = [(nc.get("thuoc_do"), c, c.get("uoc_luong")) for c in nc.get("cap") or []] or \
            [(f"HR {u['hr_cap']['mo_hinh']}", c, c.get("HR")) for c in (u.get("hr_cap") or {}).get("cap") or []]
        if ts is None and not str(nc.get("thuoc_do") or "").startswith("β"):  # nhiều cặp nhóm: mỗi cặp một dòng
            ten = re.sub(r"\s+", " ", str(x.get("mo_ta") or x["id"])).split(" — ")[-1].strip()
            hang += [(f"{ten}: nhóm {c['nhom']} so với {c['chuan']}", float(ul), float(c["CI_95"][0]),
                      float(c["CI_95"][1]), nhan) for nhan, c, ul in cap
                     if ul is not None and isinstance(c.get("CI_95"), (list, tuple)) and None not in c["CI_95"]]
        if ts and isinstance(ts[2], (list, tuple)) and len(ts[2]) == 2 and ts[1] is not None:
            vai = {"chinh": "Phân tích chính", "phu": "Phân tích phụ", "nhom_con": "Nhóm nhỏ",
                   "do_nhay": "Độ nhạy"}.get(x.get("vai"), x.get("vai") or "")
            mo_ta = re.sub(r"\s+", " ", str(x.get("mo_ta") or "")).split(" — ")[-1].strip()
            mo_ta = re.sub(r": chỉ người có [a-z][a-z0-9_]* = \d+$", "", mo_ta)  # điều kiện lọc của máy, đã nêu ở SAP
            mo_ta = _ten_tren_hinh(mo_ta, x["id"])
            lap = vai and mo_ta.lower().startswith(vai.lower())  # «Nhóm nhỏ: Nhóm nhỏ tiền định: nam»
            ten = vai or x["id"] if x.get("vai") == "chinh" or not mo_ta else mo_ta if lap else f"{vai}: {mo_ta}"
            hang.append((ten, float(ts[1]),  # khung vẽ tự ngắt dòng; phân tích bổ sung đã mang đơn vị trong nhãn
                         float(ts[2][0]), float(ts[2][1]), ts[0] + _moi_don_vi_g6(u) + _cua_bien_tren_hinh(cm, x)))
    # 24/12/2026: hệ số β và khoảng chạm 0 không nằm được trên thang log quanh 1 (trước đó thành một dòng trống); các tỷ
    # số khác loại (OR của tác hại cạnh PR của kết cục chính) thì mỗi dòng nêu thước đo, trục không mang tên một loại
    hang = [h for h in hang if not str(h[4]).startswith("β") and min(h[1:4]) > 0]
    if len(hang) < 2:
        return None
    if len({h[4] for h in hang}) > 1:
        chung = _thuoc_do_chung(hang)
        hang = [h if h[4] == chung else (h[0] if h[4] in h[0] else f"{h[0]} [{h[4]}]", *h[1:]) for h in hang]
        truc = f"{chung}; dòng khác thước đo ghi trong ngoặc vuông\n" if chung else "Tỷ số"
    else:
        truc = hang[0][4]
    try:
        import khung_bieu_bang as KBB  # noqa: PLC0415

        kh = KBB.Khung("bieu_do", "", dac_ta={"kieu": "forest", "nhan": [h[0] for h in hang], "ref": 1.0,
                                              "truc_x": f"{truc} (KTC 95%)", "log": True})
        rel = f"{KBB.THU_MUC_HINH}/g6-uoc-luong.png"
        KBB.ve_hinh(kh, d / rel, du_lieu={"uoc_luong": [h[1] for h in hang], "duoi": [h[2] for h in hang],
                                          "tren": [h[3] for h in hang]})
        return rel
    except Exception:  # noqa: BLE001 — thiếu matplotlib: chỉ mục vẫn đầy đủ dạng bảng
        return None


#: 26/12/2026: chỉ mục là trang cho người đọc — vai và trạng thái viết thành chữ, mã máy chỉ còn ở tệp JSON
_CHU_VAI = {"chinh": "chính", "phu": "phụ", "mo_ta": "mô tả", "do_nhay": "độ nhạy", "nhom_con": "nhóm nhỏ"}
_CHU_TRANG_THAI = {"DA_CHAY": "đã chạy", "LOI": "lỗi", "CHUA_TU_DONG": "chờ làm tay", "DA_KIEM": "đủ bằng chứng",
                   "THIEU_BANG_CHUNG": "thiếu bằng chứng", KHONG_CHAY_THEO_SAP: "không chạy theo SAP"}


def nhan_de_tai(d: Path, study: str) -> dict:
    """{biến: {"nhan", "ma"}} của đề tài, cùng nguồn với hình và bản thảo; không có từ điển ⇒ {} (trang giữ tên máy)."""
    try:
        import hinh_g6 as HG6  # noqa: PLC0415

        return HG6._nhan_de_tai(Path(d), study)
    except Exception:  # noqa: BLE001
        return {}


def _o_doc_duoc(o: str, bien: str | None, nhan: dict) -> str:
    """Ô ước lượng dùng đơn vị thật của phơi nhiễm và nhãn của biến còn đứng trần (27/12/2026: «mỗi 10 đơn vị của tap»,
    «Spearman ρ với g1»). Tên không có trong từ điển giữ nguyên."""
    import run_g7_auto as G7  # noqa: PLC0415

    o = re.sub(r"\bmỗi (\d[\d.,]*) đơn vị của (\w+)",
               lambda m: f"mỗi {m[1]} đơn vị `{m[2]}`" if m[2] in nhan else m[0], o)
    if bien in nhan:
        o = re.sub(r"\((mỗi \d[\d.,]*) đơn vị\)", lambda m: f"({m[1]} {G7._don_vi_cua_bien_g7(bien, nhan)})", o)
    return re.sub(r"(?<= ρ với )(\w+)", lambda m: f"`{m[1]}`" if m[1] in nhan else m[1], o)


def md_chi_muc(cm: dict, hinh: str | None = None, nhan: dict | None = None) -> str:
    """Trang chỉ mục kết quả. `nhan` (`nhan_de_tai`) có thì mọi tên biến và mã mức trong trang đổi sang nhãn bằng đúng
    hàm của bản thảo; vắng thì giữ tên máy và thêm dòng giải thích tên."""
    import ban_nop_g7 as BN  # noqa: PLC0415
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415 — mô-đun lớn, chỉ nạp khi ghi trang

    dong = [f"# Chỉ mục kết quả SAP G6 — {cm['study']}", "",
            f"Lúc {cm['luc']} · đặc tả `{cm['dac_ta']['tep']}` dấu `{cm['dac_ta']['dau']}` ({cm['dac_ta']['duyet']}) · "
            f"dữ liệu khoá SHA-256 `{cm['du_lieu_khoa']['sha256'][:16]}…` · kiểm chéo SPSS/R: "
            f"{_chu_kiem_cheo(cm)}", "",
            *([f"⚠ **Theo dõi chưa tới mốc của kết cục.** {cm['theo_doi_toi_moc']['canh_bao']}.", ""]
              if isinstance(cm.get("theo_doi_toi_moc"), dict) and cm["theo_doi_toi_moc"].get("canh_bao") else []),
            "| id | vai | SAP | trạng thái | nội dung | ước lượng chính | kiểm chéo |",
            "|---|---|---|---|---|---|---|"]  # fmt: skip
    dss = cm.get("da_so_sanh") if isinstance(cm.get("da_so_sanh"), dict) else {}
    tham_do, bien = set(dss.get("tham_do") or []), {}
    for x in cm["phan_tich"]:
        u = x.get("uoc_luong") or {}
        chinh = dinh_dang_uoc_luong(u) or x.get("ly_do") or ""
        if x["trang_thai"] == KHONG_CHAY_THEO_SAP:
            chinh = "xem mục «Không chạy theo SAP»"
        ma = ((nhan or {}).get(_bo_sung(u).get("bien_muc")) or {}).get("ma") or {}
        if ma:
            chinh = re.sub(r"\bmức (\w+):", lambda m, ma=ma: f"{ma[m[1]]}:" if m[1] in ma else m[0], chinh)
        # nhãn thăm dò gắn SAU khi cắt gọn: gắn trước thì đúng ô dài nhất (yếu tố nhiều mức) mất nhãn
        o = _cat_gon(str(chinh)).replace("|", "/") + (" — *thăm dò*" if x["id"] in tham_do else "")
        o = _o_doc_duoc(o, x.get("bien"), nhan or {})
        if x.get("bien") and chinh:
            o, bien[x["bien"]] = f"`{x['bien']}`: {o}", (cm.get("nhan_bien") or {}).get(x["bien"], "")
        # 27/12/2026: cột này từng in tên tệp (lặp lại mã), nên «NC_dt3 … Tỷ lệ 61,7%» không nói tỷ lệ của ai
        nd = _y_dau(G7.gon_ten_may_g7(re.sub(r"\s+", " ", str(x.get("mo_ta") or "—")).strip(), nhan or {}), 130)
        dong.append(f"| {x['id']} | {_CHU_VAI.get(x['vai'], x['vai'])} | {x.get('sap_muc') or ''} | "
                    f"{_CHU_TRANG_THAI.get(x['trang_thai'], x['trang_thai'])} | {nd.replace('|', '/')} | {o} | "
                    f"{x.get('kiem_cheo', '—')} |")
    ty_so = [f"{k}: {v}" for k, v in (("PR", "tỷ số tỷ lệ hiện mắc"), ("RR", "nguy cơ tương đối"))
             if re.search(rf"\b{k}\b", "\n".join(dong))] or ["PR: tỷ số tỷ lệ hiện mắc"]
    dong += ["", f"*Ghi chú:* {'; '.join(ty_so)}; OR: tỷ số chênh; HR: tỷ số nguy cơ tức thời; AUC: diện tích "
             "dưới đường cong ROC; KTC: khoảng tin cậy. p ghi ba chữ số thập phân, «p < 0,001» khi nhỏ hơn."]
    if bien and not nhan:
        dong += ["", "*Biến:* tên đứng đầu ô là biến mà ước lượng nói tới; các biến khác của cùng mô hình nằm ở bảng "
                     "đầy đủ. " + "; ".join(f"`{t}`" + (f": {n.replace('|', '/').rstrip(' .')}" if n else "")
                                           for t, n in bien.items()) + "."]
    if hinh:
        dong += ["", f"![Biểu đồ ước lượng]({hinh})", "",
                 "**Biểu đồ. Ước lượng của phân tích chính, phân tích nhóm nhỏ và phân tích độ nhạy kèm KTC 95%**", "",
                 "*Ghi chú:* Điểm là ước lượng, đoạn ngang là KTC 95%; đường dọc tại 1 là không có liên quan; trục "
                 "hoành theo thang log."]
    kc = [x for x in cm["phan_tich"] if x["trang_thai"] == KHONG_CHAY_THEO_SAP]
    if kc:
        dong += ["", "## Không chạy theo SAP (điều kiện định trước)", "",
                 *(f"- **{x['id']}** ({x.get('sap_muc')}): {x.get('ly_do')}." for x in kc)]
    dong += md_quy_tac_cum(cm["phan_tich"])
    dong += md_so_voi_goc(cm["phan_tich"])
    dong += SPN.md_khoi(cm.get("phan_nhom"), _so, _ktc, _p)
    if cm.get("ket_cuc_phu_bang1"):
        dong += ["", "## Kết cục phụ mô tả ở Bảng 1 (SAP §2)", "", "| Biến | Nhóm | Phân bố | Trung vị [tứ phân vị] |",
                 "|---|---|---|---|"]
        dong += [f"| {x['bien']} | {g} | {v} | {str((x.get('trung_vi') or {}).get(g, '—')).replace('.', ',')} |"
                 for x in cm["ket_cuc_phu_bang1"] for g, v in x["gia_tri"].items()]
    dong += md_da_so_sanh(dss)
    dong += GD.md_gia_dinh(cm.get("gia_dinh"))
    cho = [x for x in cm["phan_tich"] if x["trang_thai"] == "CHUA_TU_DONG"]
    if cho:
        dong += ["", "## Chờ thống kê viên làm tay (hệ chưa có công cụ)", ""]
        dong += [f"- **{x['id']}** ({x.get('sap_muc')}): {x.get('mo_ta')} — {x.get('ly_do')}" for x in cho]
    dong += ["", "Tệp của một phân tích mang tên `G6_<id>` (phân tích chính: `G6`): bảng đầy đủ ở `…_ket_qua.md` hoặc "
             "các tệp `…_*.txt`, số nguyên văn ở `…_analysis_summary.json`.", "",
             PSB.NOI_BO, "",
             CAN_KIEM]  # fmt: skip
    return BN._dau_tru("\n".join(G7.gan_ten_bien(dong, nhan or {}))) + "\n"


def md_quy_tac_cum(phan_tich: list) -> list[str]:
    """Mục «Cụm của sai số chuẩn (SAP §5)»: số cụm, cỡ cụm lớn nhất, sai số chuẩn đã dùng và hạn chế khi quy tắc ít cụm
    kích hoạt — trống khi không phân tích nào khai quy tắc."""
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    gom: dict[str, list[str]] = {}  # 26/12/2026: phân tích cùng một câu nằm chung một dòng (từng có 36 dòng y nhau)
    for x in phan_tich:
        if nk := (x.get("uoc_luong") or {}).get("quy_tac_cum"):
            gom.setdefault(PSB.dong_quy_tac_cum(nk), []).append(str(x["id"]))
    return (["", "## Cụm của sai số chuẩn (SAP §5)", "", *(f"- **{', '.join(ds)}**: {cau}" for cau, ds in gom.items())]
            if gom else [])


def md_so_voi_goc(phan_tich: list) -> list[str]:
    """Mục «Độ nhạy so với phân tích gốc (SAP §9)» — trống khi SAP không nêu mốc hoặc không độ nhạy nào khai so sánh."""
    co = [x for x in phan_tich if x.get("so_voi_goc")]
    if not co:
        return []
    moc = co[0]["so_voi_goc"].get("moc") or {}
    cau = [f"tỷ lệ chênh từ {_so(moc['ty_le'], 0)} điểm phần trăm" if "ty_le" in moc else "",
           f"tỷ số đổi chiều (qua 1) hoặc đổi từ {_so(moc['ty_so'], 0)}%" if "ty_so" in moc else ""]
    return ["", "## Độ nhạy so với phân tích gốc (SAP §9)", "",
            "Mốc «nhạy với giả định» do SAP định trước, là mốc trình bày, không phải kiểm định: "
            + "; ".join(x for x in cau if x) + ".", "",
            *(f"- **{x['id']}**: {dong_so_voi_goc(x['so_voi_goc'])}"
              + (" (không so: " + "; ".join(f"`{t}`" for t in bien_chi_mot_ben(x["so_voi_goc"])) + ")"
                 if x["so_voi_goc"]["chi_mot_ben"] else "")
              + "." for x in co)]


def md_da_so_sanh(dss: dict) -> list[str]:
    """Mục «Đa so sánh (SAP §8)» của chỉ mục Markdown — trống khi chỉ mục chưa có khối (lượt chạy cũ)."""
    if not dss:
        return []
    ten = {"bonferroni": "Bonferroni", "holm": "Holm", "bh": "FDR Benjamini–Hochberg"}
    tt = dss.get("trang_thai")
    dong = ["", "## Đa so sánh (SAP §8)", ""]
    if tt == "DA_HIEU_CHINH":
        a = dss.get("alpha")
        dong += [f"Hiệu chỉnh theo SAP §8: **{ten.get(dss.get('phuong_phap_sap'), dss.get('phuong_phap_sap'))}**"
                 + (f" — so với α = {_so(a, 3)}" if a is not None else "") + ".", "",
                 "| id | p thô | p hiệu chỉnh |", "|---|---|---|"]
        dong += [f"| {x.get('id')} | {_p(x.get('p_tho'))} | {_p(x.get('p_hieu_chinh'))} |" for x in dss.get("ho") or []]
    elif tt == "KHONG_HIEU_CHINH":
        n = dss.get("so_ket_cuc_chinh")
        dong.append("SAP §8 khai KHÔNG hiệu chỉnh đa so sánh" + (f" ({n} kết cục chính)" if n else "") + ".")
    elif tt == "KHONG_TINH_DUOC":
        dong.append(f"⚠ Không tính được p hiệu chỉnh theo SAP §8: {dss.get('ly_do')}.")
    else:
        dong.append("⚪ SAP §8 chưa đọc được phương pháp đa so sánh — chưa đo được "
                    "(không phải «không cần hiệu chỉnh»).")
    if dss.get("tham_do"):
        dong += ["", "Phân tích **thăm dò** (có p nhưng không hiệu chỉnh đa so sánh — chỉ diễn giải như tạo giả "
                     "thuyết, "
                 "không dùng để xác nhận): " + ", ".join(f"`{i}`" for i in dss["tham_do"]) + "."]
    return dong


def lenh_ket_qua(args) -> int:
    d = thu_muc(args.study)
    cm = _doc_json(d / TEP_KQ_JSON)
    if not cm:
        raise KhongDoDuoc(f"chưa có {TEP_KQ_JSON} — chạy `chay_sap_g6.py chay --study {args.study}`")
    if args.json:
        print(json.dumps(cm, ensure_ascii=False, indent=1))
    else:
        print(md_chi_muc(cm, nhan=nhan_de_tai(d, args.study)))
    return 1 if cm.get("dem", {}).get("LOI") else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Chạy trọn SAP G6 theo đặc tả máy đọc. " + CAN_KIEM)
    sp = ap.add_subparsers(dest="lenh", required=True)
    k = sp.add_parser("kiem")
    k.add_argument("--study", required=True)
    k.add_argument("--json", action="store_true")
    k.add_argument("--goc-so-cai", type=Path, default=None,
                   help="gốc repo cây chính khi kiểm ở worktree — CHỈ ĐỌC sổ cái (chứng minh hợp đồng «suy từ bản ký»)")
    c = sp.add_parser("chay")
    c.add_argument("--study", required=True)
    c.add_argument("--chi", default="")
    c.add_argument("--kiem-cheo", action="store_true")
    c.add_argument("--khong-ve", action="store_true", help="không tự sinh biểu đồ kết quả (hinh_g6)")
    q = sp.add_parser("ket-qua")
    q.add_argument("--study", required=True)
    q.add_argument("--json", action="store_true")
    dy = sp.add_parser("duyet", help="THỐNG KÊ VIÊN/PI ghi duyệt đặc tả (chạy khô mặc định)")
    dy.add_argument("--study", required=True)
    dy.add_argument("--vai", required=True, help="PI hoặc THONG_KE_VIEN")
    dy.add_argument("--tham-chieu", required=True, help="mã người duyệt, vd PI-BTM-01")
    dy.add_argument("--ap-dung", action="store_true")
    args = ap.parse_args(argv)
    try:
        return {"kiem": lenh_kiem, "chay": lenh_chay, "ket-qua": lenh_ket_qua, "duyet": lenh_duyet}[args.lenh](args)
    except KhongDoDuoc as e:
        print(f"⚪ Không đo được: {e}", file=sys.stderr)
        return 2
    except (TuChoi, BPS.TuChoi) as e:
        print(f"✗ Từ chối: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
