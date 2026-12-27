#!/usr/bin/env python3
"""Cổng CI của giả lập trọn vòng 16 kịch bản: mỗi kịch bản phải khoá được gói G10, 0 ô lỗi máy, đề cương nộp đạt.

VÌ SAO (17/11/2026, bác sĩ: «đưa 16 kịch bản vào CI»): bài kiểm `test_gia_lap_tron_vong*` là bài MÔ TẢ — nó «passed» cả
khi G10 bị chặn (nó ghi báo cáo cho người đọc, không phán). Trước đây «16/16 khoá gói G10» chỉ là con số đọc tay sau mỗi
lượt chạy; một thay đổi mã làm vỡ một kịch bản vẫn qua CI xanh. Công cụ này đọc báo cáo
`state/gia-lap-tron-vong/<kịch bản>.json` và trả mã khác 0 khi bất kỳ kịch bản nào trượt — để CI đỏ đúng chỗ.

Mã thoát: 0 mọi kịch bản đạt · 1 có kịch bản trượt/thiếu báo cáo · 3 tham số sai.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

REPO = Path(__file__).resolve().parents[1]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# tên nút kiểm thử (đối số của chay_8_thiet_ke) → tên tệp báo cáo
KICH_BAN = {
    "rct": "rct_nhi_phan", "cross_sectional": "cat_ngang_mo_ta", "cohort": "thuan_tap_phoi_nhiem",
    "case_control": "benh_chung", "diagnostic": "chan_doan", "prediction": "mo_hinh_du_bao", "sr_ma": "tong_quan_gop",
    "qualitative": "dinh_tinh", "rct_ni": "rct_khong_kem", "rct_cum": "rct_cum", "cohort_cox": "thuan_tap_song_con",
    "cohort_mi": "thuan_tap_mi", "rct_rut_bai": "rct_rut_bai", "cohort_vong_sua": "thuan_tap_vong_sua",
    "rct_kinh_te": "rct_kinh_te", "rct_hon_hop": "rct_hon_hop", "case_control_ghep_cap": "benh_chung_ghep_cap",
    "case_control_ghep_cap_thieu": "benh_chung_ghep_cap_thieu",
    "case_control_ghep_cap_hiem": "benh_chung_ghep_cap_hiem",
    # 23/11/2026 — PLS-SEM: khảo sát cắt ngang có cấu trúc tiềm ẩn (seminr chính + cSEM kiểm chéo; job CI cài R)
    "cross_sectional_pls_sem": "cat_ngang_pls_sem",
    "cross_sectional_doi_chung": "cat_ngang_doi_chung_qft",
    # 04/12/2026 — RCT cụm bậc thang (stepped-wedge): N theo bộ tính Hussey & Hughes, CONSORT-SW, hiệu ứng giai đoạn
    "rct_buoc_thang": "rct_buoc_thang",
    # 04/12/2026 — RCT bắt chéo 2 × 2: N theo bộ tính Julious 2004, CONSORT bắt chéo 2019, so sánh trong người
    "rct_bat_cheo": "rct_bat_cheo",
    # 04/12/2026 — chuỗi thời gian ngắt quãng: G3 theo bộ tính Turner 2021, hồi quy phân đoạn REML-AR(1), STROBE
    "cohort_its": "thuan_tap_its",
    # 05/12/2026 — trước–sau ghép cặp không nhóm chứng: G3 theo bộ tính McNemar (Connor 1987), TREND, MT-13
    "cohort_truoc_sau": "thuan_tap_truoc_sau",
    # 06/12/2026 — RCT đo lặp (mô hình hỗn hợp nhóm × thời gian): G3 theo bộ tính Heo & Leon 2010, MT-14, CONSORT 22b
    "rct_do_lap": "rct_do_lap",
    # 06/12/2026 — thuần tập có tử vong cạnh tranh (Fine–Gray): G3 theo bộ tính Latouche 2004, SHR + HR theo nguyên nhân
    # + tỷ lệ mắc tích luỹ Aalen–Johansen
    "cohort_canh_tranh": "thuan_tap_canh_tranh",
    # 06/12/2026 — thuần tập có nhiễu do chỉ định, trọng số nghịch đảo xác suất điều trị theo điểm xu hướng (IPTW, ATE):
    # G3 theo bộ tính Austin 2021 (N thử nghiệm × VIF), cân bằng |SMD| + chồng lấn + hiệu nguy cơ có trọng số
    "cohort_iptw": "thuan_tap_diem_xu_huong",
    # 06/12/2026 — RCT kết cục ĐẾM (số liều thuốc bỏ lỡ, quá phân tán, thời gian theo dõi khác nhau): hồi quy nhị thức
    # âm NB2 offset log thời gian; G3 theo bộ tính Zhu & Lakkis 2014, tỷ số tỷ suất + θ + kiểm định so với Poisson
    "rct_nhi_thuc_am": "rct_nhi_thuc_am",
    # 06/12/2026 — cắt ngang ĐỒNG THUẬN hai phương pháp đo (huyết áp tâm thu máy cổ tay so với máy bắp tay):
    # Bland–Altman đối chiếu ngưỡng ±Δ định trước + ICC(A,1); G3 theo bộ tính Lu 2016 (lực chính xác), K17 GRRAS 2011
    "cross_sectional_dong_thuan": "cat_ngang_dong_thuan",
    # 06/12/2026 — can thiệp có nhóm chứng không ngẫu nhiên (phân nhóm theo tuần): RR hiệu chỉnh nhiễu, TREND có nhóm
    "cohort_quasi": "thuan_tap_ban_thuc_nghiem",
    # 08/12/2026 — thử nghiệm can thiệp một nhánh hai giai đoạn Simon: G3 theo bộ tính Simon 1989 tối ưu, suy luận theo
    # thứ tự giai đoạn (Koyama & Chen 2008), TREND
    "cohort_mot_nhanh": "thuan_tap_mot_nhanh",
    # 08/12/2026 — chuỗi ca tuyển liên tiếp (người mới khởi trị, tỷ lệ kiểm soát tuần 12): G3 theo bộ tính độ chính xác
    # (Rothman & Greenland 2018, KTC Wilson), STROBE phần áp dụng + JBI chuỗi ca
    "cross_sectional_chuoi_ca": "cat_ngang_chuoi_ca",
    # 10/12/2026 (YC-06) — tổng quan ô: tái phân tích các thử nghiệm gốc duy nhất, ma trận trích dẫn + CCA
    # (Pieper 2014), AMSTAR 2, tái phân tích riêng từng tổng quan; chuẩn báo cáo PRIOR 2022
    "sr_ma_tong_quan_o": "tong_quan_o",
    # 10/12/2026 (YC-06) — ngẫu nhiên Mendel hai mẫu (BMI → huyết áp tâm thu) trên thống kê tóm tắt GWAS: IVW tác động
    # ngẫu nhiên nhân tính + MR-Egger + trung vị có trọng số (F, Q, I²GX); G3 theo Brion 2013; STROBE-MR 2021
    "cross_sectional_mr": "cat_ngang_mr",
    # 16/12/2026 (loại 3/23) — báo cáo ca lâm sàng (tăng huyết áp kháng trị do cường aldosteron nguyên phát): một
    # người bệnh, 4 mốc theo dõi, diễn tiến huyết áp tâm thu + kali máu (mô tả, không KTC); CARE 2013
    "cross_sectional_bao_cao_ca": "cat_ngang_bao_cao_ca",
    # 16/12/2026 (loại 4/23) — đồng thuận chuyên gia Delphi (tiêu chí chuyển khám tim mạch cho người tăng huyết áp
    # ngoại trú): 36 mời, 3 vòng, 12 mục thang 1–9, phân loại theo ngưỡng 75% (mô tả, không KTC); ACCORD 2024
    "cross_sectional_dong_thuan_delphi": "cat_ngang_delphi",
    # 11/12/2026 (YC-06) — tổng quan phạm vi: bản đồ chứng cứ (số nguồn theo loại nguồn, KTC Wilson, bảng chéo loại
    # nguồn × cách định nghĩa, ô trống = khoảng trống chứng cứ); không cỡ mẫu (JBI 2020); PRISMA-ScR 2018
    "sr_ma_tong_quan_pham_vi": "tong_quan_pham_vi",
    # 11/12/2026 (YC-06) — loạt thử nghiệm N-of-1 (giờ uống thuốc hạ áp từng người, 3 chu kỳ): hiệu từng người (KTC t) +
    # gộp t một mẫu trên trung bình từng người + thành phần phương sai (Jiang 2025); G3 theo Jiang 2025/Senn 2019; CENT
    "rct_n_cua_1": "rct_n_cua_1",
    # 11/12/2026 (YC-06) — gộp mạng lưới (SGLT2i, GLP-1 RA, DPP-4i với giả dược, nhập viện vì suy tim): gộp tần suất
    # theo đồ thị (Rücker 2012), không nhất quán thiết kế × điều trị + tách nút, P-score; PRISMA-NMA 2015, CINeMA
    "sr_ma_gop_mang_luoi": "tong_quan_gop_mang_luoi",
    # 15/12/2026 — thử nghiệm ngẫu nhiên thí điểm/khả thi (tin nhắn nhắc uống thuốc, 60 người 1:1): chỉ số giữ chân,
    # tuân thủ, đủ dữ liệu kèm KTC Wilson so tiêu chí chuyển tiếp ba mức (Avery 2017); G3 theo Cocks & Torgerson 2013;
    # không kiểm định hiệu quả (Thabane 2010); CONSORT Pilot 2016
    "rct_thi_diem": "rct_thi_diem",
    # 16/12/2026 — cải tiến chất lượng đánh giá bằng chuỗi thời gian ngắt quãng (sáng kiến kiểm soát tăng huyết áp, Mô
    # hình cải tiến/PDSA): biến thể kế thừa bộ máy ITS (bộ tính Turner 2021, hồi quy phân đoạn); SQUIRE 2.0 + STROBE
    "cohort_cai_tien_chat_luong": "thuan_tap_cai_tien_cl",
    # 16/12/2026: nghiên cứu triển khai (StaRI 2017) — biến thể implementation kế thừa bộ máy ITS
    "cohort_trien_khai": "thuan_tap_trien_khai",
    # 16/12/2026: mô phỏng thử nghiệm đích (TARGET 2025) — biến thể target_trial_emulation kế thừa bộ máy IPTW
    "cohort_mo_phong_thu_nghiem_dich": "thuan_tap_mo_phong_tn_dich",
    # 17/12/2026: dược dịch tễ học (RECORD-PE 2018) — biến thể pharmacoepi_rwd kế thừa bộ máy IPTW
    "cohort_duoc_dich_te_rwd": "thuan_tap_duoc_dich_te_rwd",
    # 17/12/2026: bệnh–chứng lồng trong thuần tập (chứng theo tập nguy cơ) — biến thể nested_case_control
    "case_control_long_thuan_tap": "benh_chung_long_thuan_tap",
    # 17/12/2026: ca–thuần tập (tiểu thuần tập ngẫu nhiên + mọi ca, Cox có trọng số) — biến thể case_cohort
    "cohort_ca_thuan_tap": "thuan_tap_ca_thuan_tap",
    # 17/12/2026: ca bắt chéo (chỉ gồm ca, mỗi người tự đối chứng qua cửa sổ thời gian) — biến thể case_crossover
    "case_control_ca_bat_cheo": "benh_chung_ca_bat_cheo",
    # 17/12/2026: chuỗi ca tự đối chứng (chỉ gồm ca, Poisson có điều kiện theo người) — biến thể
    # self_controlled_case_series
    "cohort_sccs": "benh_chung_sccs",
    # 17/12/2026: nghiên cứu sinh thái (đơn vị là xã/phường, nhị thức âm offset log số ca kỳ vọng) — biến thể
    # ecological
    "cross_sectional_sinh_thai": "cat_ngang_sinh_thai",
    "case_control_di_truyen": "benh_chung_di_truyen",
    # 17/12/2026: thử nghiệm giai thừa 2 × 2 (bốn nhóm điều trị, phân tích giai thừa + tương tác) — biến thể
    # factorial_rct
    "rct_giai_thua": "rct_giai_thua",
}
# 17/11/2026 — kịch bản CHÂN THỰC (gia_lap_chan_thuc): cùng cổng phán + ước lượng chính phải tìm lại tham số thật.
CHAN_THUC = {f"{t}_chan_thuc": f"{t}_chan_thuc" for t in ("rct", "cross_sectional", "cohort", "case_control",
                                                          "diagnostic", "prediction", "sr_ma", "qualitative")}


# 27/12/2026 — kết cục chính là SỐ ĐO có giá trị nền: thử nghiệm song song (huyết áp tâm thu, có người mất dấu nên gán
# đa trị) và thuần tập (T-score hai lần đo, chưa thấy khác biệt); thử nghiệm song song có kết cục chính là THỜI GIAN ĐẾN
# BIẾN CỐ (ngừng thuốc hạ áp, Cox). Chưa có trong ma trận của workflow gia-lap-16 vì đổi workflow là việc của bác sĩ;
# phán được tại máy bằng `--kich-ban`. Vào ma trận thì chuyển sang KICH_BAN.
NGOAI_MA_TRAN = {"rct_so_do": "rct_so_do", "cohort_so_do": "thuan_tap_so_do", "rct_song_con": "rct_song_con"}


def kiem_chuan_bao_cao(j: Dict[str, Any]) -> List[str]:
    """Lý do trượt về chuẩn báo cáo theo mục (K18) của bản thảo G7 và báo cáo tổng hợp nghiệm thu.

    22/11/2026 (bác sĩ: «ghi nhỏ sổ nợ sẽ không ghi sổ nợ nữa, giải quyết theo nguyên tắc»): KHÔNG có sổ nợ, miễn trừ
    hay bánh cóc. Mọi kịch bản có giả lập tới G7 phải đạt ĐỦ mục chuẩn áp dụng; thiếu bất kỳ mục nào ⇒ trượt; chưa đo
    được ⇒ trượt (không bao giờ coi «không đo được» là đạt). Mục không áp dụng cho thiết kế do điều kiện của chính
    tiêu chí K18 quyết, không do danh sách tay."""
    cb = j.get("chuan_bao_cao")
    if not isinstance(cb, dict) or cb.get("loi") or "bao_cao_thieu" not in cb or "ban_thao_thieu" not in cb:
        return [f"chuẩn báo cáo theo mục CHƯA ĐO: {(cb or {}).get('loi') if isinstance(cb, dict) else 'thiếu khoá'}"]
    loi = []
    # 05/12/2026: chuẩn CƠ SỞ của thiết kế/biến thể mà K18 không có tiêu chí (vd chuẩn riêng của biến thể chưa có bảng
    # mục gốc) — «chưa đo được» là trượt, không im lặng như đạt. Chuẩn CÓ ĐIỀU KIỆN chưa đo nằm ở `chua_do_dieu_kien`
    # (`canh_bao_chuan_bao_cao` in ⚪). Báo cáo cũ không có khoá này ⇒ không suy diễn.
    chua_do = cb.get("chua_do_chuan") or {}
    # 06/12/2026: mục «chưa đo» CẤP TỪNG MỤC của chuẩn áp dụng (mục chưa có tiêu chí bài báo, hoặc phần kết quả còn ô
    # [CẦN…]) cũng là trượt — trước ngày này chỉ mục «thiếu» làm trượt, nên mục chưa đo được lọt CI như đạt.
    chua_do_muc = cb.get("chua_do_muc") or {}
    for loai, ten in (("ban_thao", "bản thảo"), ("bao_cao", "báo cáo tổng hợp")):
        thieu = sorted(set(cb.get(f"{loai}_thieu") or []))
        if thieu:
            loi.append(f"{ten} thiếu mục chuẩn báo cáo: {', '.join(thieu)}")
        if isinstance(chua_do, dict) and chua_do.get(loai):
            loi.append(f"{ten}: chuẩn báo cáo CHƯA ĐO ĐƯỢC (không có tiêu chí K18): {', '.join(chua_do[loai])}")
        if isinstance(chua_do_muc, dict) and chua_do_muc.get(loai):
            loi.append(f"{ten}: mục chuẩn báo cáo CHƯA ĐO ĐƯỢC (không tính là đạt): "
                       f"{', '.join(sorted(set(chua_do_muc[loai])))}")
    if cb.get("bao_cao_cau_truc"):
        loi.append(f"cấu trúc báo cáo tổng hợp: {'; '.join(map(str, cb['bao_cao_cau_truc']))[:200]}")
    return loi


def canh_bao_chuan_bao_cao(j: Dict[str, Any]) -> List[str]:
    """Dòng ⚪ (không chặn, KHÔNG tính là đạt): chuẩn báo cáo CÓ ĐIỀU KIỆN mà K18 chưa có tiêu chí — cùng luật với K17
    (`kiem_chuan_de_cuong_theo_muc.canh_bao_k17`: chuẩn có điều kiện chưa đo là cảnh báo, chuẩn cơ sở chưa đo là lỗi).
    Ví dụ: CONSORT-ROUTINE 2021 thay RECORD cho thử nghiệm dùng dữ liệu thu thập thường quy."""
    cb = j.get("chuan_bao_cao")
    dk = cb.get("chua_do_dieu_kien") if isinstance(cb, dict) else None
    if not isinstance(dk, dict):
        return []
    return [f"⚪ {ten}: chuẩn có điều kiện CHƯA ĐO ĐƯỢC (không có tiêu chí K18, không tính là đạt): "
            f"{', '.join(dk[loai])}" for loai, ten in (("ban_thao", "bản thảo"), ("bao_cao", "báo cáo tổng hợp"))
            if dk.get(loai)]


def kiem_mot(p: Path) -> List[str]:
    """Lý do trượt của MỘT báo cáo (rỗng = đạt)."""
    if not p.is_file():
        return ["thiếu báo cáo (kịch bản không chạy tới cuối)"]
    try:
        j: Dict[str, Any] = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"báo cáo hỏng: {exc}"]
    loi = []
    g10 = ((j.get("cong") or {}).get("G10") or {})
    if not str(g10.get("trang_thai") or "").startswith("PASS_G10"):
        loi.append(f"G10 = {g10.get('trang_thai')} {g10.get('chua_dat') or ''}".strip())
    if j.get("so_o_loi_may") not in (0, None) or j.get("so_o_loi_may") is None:
        # 23/11/2026: ô lỗi máy gồm cả lỗi KIỂU của văn bản đầu ra (chốt chung quet_dien_sai_kieu) — in vài chỗ đầu
        dsk = j.get("dien_sai_kieu") or []
        loi.append(f"ô lỗi máy = {j.get('so_o_loi_may')}"
                   + (f" (điền sai kiểu {len(dsk)}: {' | '.join(map(str, dsk[:3]))[:300]})" if dsk else ""))
    dc = ((j.get("du_lieu") or {}).get("de_cuong_nop") or {})
    if dc.get("ma") != 0:
        loi.append(f"đề cương nộp mã {dc.get('ma')}: {'; '.join(map(str, dc.get('loi') or []))[:200]}")
    if dc.get("thieu_theo_dot"):
        # 26/12/2026: chuẩn ở đợt dự thảo chỉ cảnh báo ở đề tài thật, nên đề cương mẫu thiếu mười mục SAGER vẫn xanh
        loi.append(f"đề cương nộp còn thiếu mục của chuẩn đang ở đợt dự thảo: {', '.join(dc['thieu_theo_dot'])[:300]}")
    cx = j.get("chinh_xac") or {}
    if cx.get("ket") in ("SAI", "CHUA_DO"):  # CHUA_DO chỉ xảy ra khi kịch bản có khai phép kiểm mà không đo được
        loi.append(f"độ chính xác {cx.get('ket')}: {cx.get('lay')} thật {cx.get('that')} · ước lượng {cx.get('uoc')} "
                   f"KTC {cx.get('ci_95')} {cx.get('loi') or ''}".strip())
    # 24/11/2026 (đề tài đối chứng công khai): số G6 trên dữ liệu THẬT phải tìm lại ước lượng đã công bố — mọi lệch
    # phải nằm đúng ô đã chứng minh nguyên nhân (doi_chung_cong_khai.NGUYEN_NHAN)
    dch = j.get("doi_chung") or {}
    if dch.get("ket") in ("KHONG_DAT", "CHUA_DO"):
        sai = [f"{x.get('loai')}:{x.get('bien')} {x.get('trang_thai')}" for x in dch.get("dong") or []
               if x.get("trang_thai") in ("LECH", "KHONG_CO_SO", "NGUYEN_NHAN_CU")]
        ly = "; ".join(sai)[:300] or dch.get("loi") or dch.get("ly_do")
        loi.append(f"đối chứng công khai {dch.get('ket')}: {ly}")
    # 22/11/2026 (kiểm toàn hệ 11 khâu): khâu 9–10 trước đây không có ở cổng phán — 22/24 kịch bản thiếu hình bắt buộc
    # của chuẩn báo cáo (sơ đồ luồng) và bản diễn giải không bàn hạn chế/khái quát theo chuẩn mà CI vẫn xanh.
    g6 = ((j.get("du_lieu") or {}).get("g6") or {})
    # 23/11/2026: phân tích SAP mà G6 chạy LỖI ⇒ G7 chỉ có ô chờ cho kết quả đó. Trước đây không chốt nào đọc trạng
    # thái từng phân tích: trên CI (không R/SPSS) mọi phân tích thiết kế đặc thù bị xếp LỖI mà kịch bản chẩn
    # đoán/dự báo/gộp vẫn xanh. Chỉ rct_kinh_te đỏ (gián tiếp, qua CHEERS 22).
    pt_loi = [x for x in g6.get("phan_tich") or [] if isinstance(x, dict) and x.get("trang_thai") == "LOI"]
    if pt_loi:
        loi.append(f"G6 chạy LỖI {len(pt_loi)} phân tích SAP: {', '.join(str(x.get('id')) for x in pt_loi)[:200]}")
        # 01/12/2026: in kèm NGUYÊN NHÂN từng phân tích (kiểm chéo + đại lượng lệch, hoặc dòng lỗi) — trước đây log
        # CI chỉ có mã phân tích, không truy được vì sao (CI giả lập PLS-SEM nhóm nữ đỏ hai lần không rõ lý do).
        for x in pt_loi:
            chi_tiet = "; ".join(x.get("kiem_cheo_lech") or []) or str(x.get("ly_do") or "")
            kc = f"kiểm chéo {x['kiem_cheo']}: " if x.get("kiem_cheo") else ""
            ma = f" (mã {x['ma_thoat']})" if x.get("ma_thoat") is not None else ""
            loi.append(f"↳ {x.get('id')}{ma}: {kc}{chi_tiet}"[:400])
    # 23/11/2026: kiểm chéo SPSS/R ra LỆCH/LỖI/TỪ CHỐI mà kịch bản vẫn xanh — giả lập trên máy có R/SPSS từng lọt hai
    # LỆCH (z = 1,96 làm tròn ở Python rồi ở script R). Máy không có R/SPSS (CI) ra KHONG_DO_DUOC — không đỏ.
    kc_hong = [f"{x.get('id')}={x.get('kiem_cheo')}" for x in g6.get("phan_tich") or [] if isinstance(x, dict)
               and x.get("kiem_cheo") in ("LECH", "LOI", "TU_CHOI")]
    if kc_hong:
        loi.append(f"kiểm chéo SPSS/R không khớp ở {len(kc_hong)} phân tích: {', '.join(kc_hong)[:200]}")
    # 05/12/2026 (G6-AUTO-17, NTC-G6-4 — Đ5a): tái chạy tất định trên bản sao tạm phải KHỚP — in thẳng phân tích và
    # đường dẫn số lệch để log CI tự nói nguyên nhân (nhánh không tất định là lỗi bộ máy, sửa tại nguồn).
    tc = g6.get("tai_chay")
    if "khong_tu_dong" not in g6 and isinstance(tc, dict) and tc.get("ket") != "KHOP":
        loi.append(f"tái chạy tất định = {tc.get('ket') or 'không có biên nhận'}")
        for x in tc.get("khong_khop") or []:
            dau = "; ".join(f"{z.get('duong_dan')}: {z.get('goc')} → {z.get('tai_chay')}"
                            for z in (x.get("lech") or [])[:3] if isinstance(z, dict))
            loi.append(f"↳ {x.get('id')}: {x.get('trang_thai')} {dau or x.get('ly_do') or ''}"[:400])
        if tc.get("khoi_lech"):
            loi.append(f"↳ khối chỉ mục lệch: {', '.join(map(str, tc['khoi_lech']))}")
    bd = g6.get("bieu_do")
    if "khong_tu_dong" not in g6:
        if not isinstance(bd, dict) or not bd.get("co_tep"):
            loi.append("G6 không có G6_bieu_do.json — biểu đồ kết quả chưa sinh")
        else:
            if bd.get("loi"):
                loi.append(f"biểu đồ LỖI: {str(bd.get('loi'))[:200]}")
            if bd.get("thieu_bat_buoc"):
                loi.append(f"thiếu hình bắt buộc theo chuẩn báo cáo: {', '.join(map(str, bd['thieu_bat_buoc']))}")
    # 25/12/2026 (nhìn từng hình): chữ đè nhau hoặc đè lên dữ liệu không làm hình «LỖI» nên trước đây không ai đỏ
    de = sorted(set((j.get("du_lieu") or {}).get("chu_de_tren_hinh") or []))
    if de:
        loi.append(f"{len(de)} hình còn chữ đè nhau hoặc đè lên dữ liệu: {' | '.join(de[:4])[:500]}")
    # 22/11/2026 (bác sĩ: «tất cả phải đúng chuẩn»): mọi văn bản đề tài đạt luật trình bày số đo K11
    sd = j.get("so_do_sai") or []
    if sd:
        loi.append(f"trình bày số đo sai chuẩn ở {len(sd)} chỗ: {' | '.join(map(str, sd[:4]))[:400]}")
    # 24/12/2026: hồ sơ gọi sai mã phân tích thì dòng của bảng diễn giải bị bỏ âm thầm (bài chuỗi thời gian mất hẳn
    # định nghĩa thay thế ở phần chính mà kịch bản vẫn xanh)
    thieu = (j.get("du_lieu") or {}).get("g6_5_thieu") or []
    if thieu:
        loi.append(f"bảng diễn giải mất {len(thieu)} dòng vì không có ước lượng: "
                   f"{', '.join(map(str, thieu[:5]))[:200]}")
    # 24/12/2026 (đọc bản nộp như phản biện): «(như G6)», «Ghi chú K18» còn trong bản gửi tạp chí ở 28 kịch bản xanh
    cnb = j.get("chu_noi_bo") or []
    if cnb:
        loi.append(f"bản nộp còn chữ nội bộ của hệ ở {len(cnb)} dòng: {' | '.join(map(str, cnb[:3]))[:400]}")
    g65 = ((j.get("cong") or {}).get("G6_5") or {})
    if g65 and g65.get("trang_thai") != "DAT":
        loi.append(f"bản diễn giải G6.5 = {g65.get('trang_thai')}: {'; '.join(map(str, g65.get('loi') or []))[:200]}")
    loi += kiem_chuan_bao_cao(j)
    return loi


def _cx(p: Path) -> str:
    try:
        cx = json.loads(p.read_text(encoding="utf-8")).get("chinh_xac") or {}
    except (OSError, ValueError):
        return ""
    if cx.get("ket") in (None, "KHONG_AP_DUNG"):
        return ""
    return (f" · chính xác {cx['ket']} ({cx.get('lay')}: thật {cx.get('that')}, ước lượng {cx.get('uoc')} "
            f"{cx.get('ci_95')})")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--thu-muc", default=str(REPO / "state" / "gia-lap-tron-vong"))
    ap.add_argument("--kich-ban", nargs="*", help="tên nút (vd rct cohort); mặc định cả 16")
    ap.add_argument("--chan-thuc", action="store_true", help="phán 8 kịch bản chân thực thay cho 16 kịch bản")
    a = ap.parse_args(argv)
    bang = CHAN_THUC if a.chan_thuc else {**KICH_BAN, **CHAN_THUC, **NGOAI_MA_TRAN}
    ten = a.kich_ban or list(CHAN_THUC if a.chan_thuc else KICH_BAN)
    la = [t for t in ten if t not in bang]
    if la:
        print(f"❌ kịch bản lạ: {la}")
        return 3
    truot = 0
    for t in ten:
        loi = kiem_mot(Path(a.thu_muc) / f"{bang[t]}.json")
        truot += bool(loi)
        tep = Path(a.thu_muc) / f"{bang[t]}.json"
        ket = "; ".join(loi) if loi else "khoá gói G10 · 0 ô lỗi máy · đề cương nộp đạt" + _cx(tep)
        print(f"{'✅' if not loi else '⛔'} {t:16} {ket}")
        try:
            cb_j = json.loads(tep.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cb_j = {}
        for dong in canh_bao_chuan_bao_cao(cb_j if isinstance(cb_j, dict) else {}):
            print(f"   {dong}")
    print(f"KẾT: {len(ten) - truot}/{len(ten)} kịch bản đạt.")
    return 1 if truot else 0


if __name__ == "__main__":
    sys.exit(main())
