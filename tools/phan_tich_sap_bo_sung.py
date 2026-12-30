#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""phan_tich_sap_bo_sung.py — các phân tích SAP mà G6 trước đây ghi «chờ làm tay»: chạy bằng MÁY trên dữ liệu ĐÃ KHOÁ.

Vì sao (22/11/2026 — bác sĩ: «việc máy làm được thì làm trọn, không để lại danh sách việc treo»): đặc tả G6 của hai đề
tài thật còn 17 mục `chua_tu_dong` (bảng chéo G × A, thuốc ngoài đơn, biến liên tục chia nhóm, so sánh người bị loại,
tương quan hội tụ, tỷ số chênh tương xứng một phần, spline, Firth, điểm ảnh hưởng, hệ số chặn ngẫu nhiên, trọng số hậu
phân tầng, gộp mức kết cục, giới hạn người bỏ về, đáp ứng, đặc tính đo lường, trung gian). Mô-đun này làm từng phân tích
đó theo ĐÚNG chữ của SAP; `chay_sap_g6.py` gọi nó khi mục đặc tả khai `tham_so.loai_bo_sung` + `tham_so.cau_hinh`.

Loại (cấu hình bắt buộc / tuỳ chọn — `LOAI`):
  Python
    bang_cheo          phân bố một chiều (mỗi mức n/N + KTC 95% Wilson) hoặc bảng chéo hai chiều (ô thiếu thành dòng/cột
                       có nhãn riêng — không người nào có dữ liệu bị bỏ khỏi bảng).
    ty_le_khau         chuỗi khâu: mỗi khâu một biểu thức sự kiện trên một biểu thức mẫu số (ngôn ngữ công thức của
                       biến phái sinh) ⇒ n, N, tỷ lệ, KTC 95% Wilson.
    ty_le_huu_han      tỷ lệ kèm KTC Wilson có hiệu chỉnh quần thể hữu hạn (cỡ mẫu hiệu dụng n·(N−1)/(N−n)); N khung mẫu
                       đọc từ tệp số tổng hợp của đề tài (không mã người bệnh).
    so_sanh_hai_nhom   hai nhóm cùng nằm trong dữ liệu khoá (vd người bị loại vì chỉ có 1 lượt khám ↔ mẫu nghiên cứu),
                       mỗi nhóm có tên biến riêng; n (%) / trung vị [khoảng tứ phân vị] cạnh nhau, chỉ mô tả.
    dap_ung            sổ theo dõi chọn mẫu và từ chối (tổng hợp theo ngày × khung giờ + dòng từng người từ chối) ⇒ số
                       theo mã kết quả; tỷ lệ của từng khâu tiếp cận (gặp, nhận lời, làm xong, phiếu dùng được) và tỷ lệ
                       gộp các khâu; bảng đặt người từ chối cạnh người tham gia (tuổi, giới, khung giờ).
    phan_bo_diem       phân bố điểm: TB ± ĐLC, trung vị [KTPV], độ lệch, độ nhọn, % điểm sàn, % điểm trần (> 15 % ⇒ ghi
                       hạn chế đo lường theo SAP).
    tin_cay            Cronbach α + KTC Feldt từng thang; Spearman cho thang hai câu; omega (mô hình một nhân tố ba câu,
                       nghiệm đóng) + KTC bootstrap.
    tuong_quan         Spearman (KTC Fisher z, sai số Bonett–Wright) và Pearson (KTC Fisher z). Khai `cum` (26/12/2026)
                       ⇒ KTC bootstrap bách phân vị lấy lại cả cụm, không báo p (p coi các cặp là độc lập).
    chan_doan_logistic chẩn đoán một mô hình logistic hai mức đã định trước (26/12/2026): Box–Tidwell từng biến liên tục
                       và hiệu chuẩn trên chính mẫu phân tích — chỉ báo cáo, không đổi mô hình.
    poisson_chia_nhom  Poisson log + sai số vững: cắt biến liên tục ở các tứ phân vị của mẫu (hai điểm cắt bằng nhau thì
                       nhập một; tham chiếu là nhóm thấp nhất), đặt cạnh mô hình giữ nguyên thang — CÙNG tập ca đầy đủ.
  R (kịch bản `kich_ban_bo_sung` của cầu nối R `cau_noi_r.py` — một cầu nối R cho mọi đường G6)
    thu_tu             biến thể mô hình thứ tự chính: rcs · phan_vi · tuong_tac · gop_muc · anh_huong · yeu_to · thuong
                       (dữ liệu biến đổi ở Python — gộp mức kết cục theo quy tắc SAP, điểm ảnh hưởng Cook > 4/n, nhóm tứ
                       phân vị, gộp mức thưa của yếu tố; R chỉ khớp mô hình).
    ppo                kiểm định Brant ⇒ biến vi phạm (p < α) có hệ số riêng từng ngưỡng; KTC bootstrap theo cụm.
    hon_hop            hệ số chặn ngẫu nhiên theo cụm (ordinal::clmm); số cụm dưới ngưỡng SAP ⇒ ghi là phân tích chính.
    firth              quy tắc EPV/tách biệt: hợp lý cực đại (sandwich theo cụm) hoặc Firth (logistf, KTC bootstrap
                       theo cụm; KTC hợp lý có phạt hồ sơ chỉ để tham chiếu — 30/11/2026).
    trong_so           che_do kich_hoat · thiet_ke · gioi_han_bo_ve — dùng nguyên hàm của g6_trong_so_survey.
    trung_gian         KTC tác động trung gian: `phuong_phap` "quasi_bayes" (mặc định — mô phỏng Imai 2010, không
                       tính cụm) hoặc "bootstrap_cum" (16/12/2026 — bootstrap phi tham số lấy mẫu lại theo `cum`,
                       khớp lại hai mô hình mỗi lần lặp, `so_lap` ≥ 200; Tingley 2014 Bảng 1) + độ nhạy hệ số M → Y.

Quy tắc chung: `bien_thua` (cấu hình) = quy tắc bỏ biến thưa định trước của SAP — biến nhị phân có một nhóm dưới
`toi_thieu` quan sát (đếm trên quần thể phân tích, TRƯỚC khi xem kết cục) bị bỏ khỏi bộ hiệu chỉnh; quyết định ghi vào
tóm tắt. Mọi lượt đọc dữ liệu qua ĐÚNG hàm kiểm khoá của cổng (G4 khoá sống, G5 khoá), không bao giờ ghi đè cổng.

Dùng (thường qua chay_sap_g6):
  python3 tools/phan_tich_sap_bo_sung.py --study <mã> --gate G6_<id> --loai <loại> --cau-hinh '<json>' [--loc '<bt>']
Mã thoát: 0 xong · 1 lỗi tính · 2 không đo được (thiếu R/gói/tệp đầu vào) · 3 từ chối (tham số sai, chưa khoá).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import gan_theo_loai_bien as GTL  # noqa: E402 — cách gán dữ liệu thiếu theo loại biến
import so_lieu_kem as SLK  # noqa: E402 — tệp số liệu đi kèm: một nơi khai khoá tệp, một luật «đúng bản đã khoá»

KHOA_TEP = SLK.KHOA_TEP
CAN_KIEM = "Cần bác sĩ kiểm chứng."
#: 26/12/2026: trang kết quả in cả ô rất ít người; ai chép thẳng từ đây ra báo cáo thì quy tắc che ô nhỏ không được áp
NOI_BO = ("Bản làm việc nội bộ: số đếm nhỏ ở đây chưa được che. Số gửi ra ngoài lấy từ bản thảo G7, nơi quy tắc công "
          "bố của SAP được áp.")
Z = 1.959963984540054
TEN_RE = re.compile(r"^[A-Za-z.][A-Za-z0-9_]*$")
#: mã gán cho người thiếu mã cụm — run_stats_analysis và cầu nối SPSS/R nhận ra người thiếu mã bằng tiền tố này
TIEN_TO_THIEU_MA = "thieu_ma_"
THOI_HAN_R = 3600

#: 23/12/2026 — quy tắc định trước dùng chung cho mô hình bổ sung có biến phân loại và cụm: `tham_chieu` = {tên biến
#: phân loại: mã làm nhóm tham chiếu} (vắng ⇒ mã nhỏ nhất); `quy_tac_cum` = {"thieu_ma": "cum_rieng"}
_CHUNG_MO_HINH = ("tham_chieu", "quy_tac_cum")
#: loại làm được TRỌN quy tắc cụm (ngưỡng ít cụm, cụm chiếm đa số…); loại khác chỉ xếp người thiếu mã thành cụm riêng
LOAI_DU_QUY_TAC_CUM = ("poisson_chia_nhom", "tuong_quan", "chan_doan_logistic")

#: loại → (khoá cấu hình bắt buộc, khoá tuỳ chọn)
LOAI: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "bang_cheo": (("hang",), ("cot", "nhan_thieu_hang", "nhan_thieu_cot")),
    # 23/12/2026: mau_so_toi_thieu ⇒ mẫu số nhỏ hơn chỉ báo n/N; mau_so_mo_ta ⇒ mẫu số nhỏ hơn chỉ diễn giải mô tả
    "ty_le_khau": (("khau",), ("mau_so_toi_thieu", "mau_so_mo_ta")),
    # 23/12/2026: mo_duoc · du_tieu_chuan (biểu thức) ⇒ N = số người đủ tiêu chuẩn ƯỚC TÍNH, không phải cả khung mẫu
    "ty_le_huu_han": (("bien", "tep_khung", "khoa_khung"), ("mo_duoc", "du_tieu_chuan")),
    # 23/12/2026: so sánh chỉ gồm biến liên tục (hoặc chỉ biến phân loại) là hợp lệ; phải có ít nhất một biến
    "so_sanh_hai_nhom": (("nhom_a", "nhom_b"), ("bien_phan_loai", "bien_lien_tuc")),
    "dap_ung": (("tep_so", "dieu_kien_hop_le", "so_sanh"), ("tep_rut", "khoa_rut")),
    "phan_bo_diem": (("bien", "san", "tran"), ("nguong_san_tran",)),
    "tin_cay": (("thang",), ("cap_spearman", "omega", "ma_thieu", "so_lap", "hat_giong")),
    "tuong_quan": (("x", "y"), ("cum", "so_lap", "hat_giong", "quy_tac_cum")),
    "poisson_chia_nhom": (("outcome", "group", "covariates", "chia_nhom"),
                          ("hiep_bien_phan_loai", "don_vi_phoi_nhiem", "so_nhom", "quy_tac_epv", "cum",
                           "quy_tac_cum")),
    "vif": (("bien",), ("phan_loai", "outcome", "quy_tac_epv", "bien_thua")),
    "chan_doan_logistic": (("outcome", "bien"), ("phan_loai", "lien_tuc", "cum", "quy_tac_cum", "so_nhom",
                                                "nguong_epv", "quy_tac_epv", "bien_thua")),
    "ty_le_theo_muc": (("bien", "ket_cuc"), ()),
    "dong_thuan": (("tep_a", "tep_b", "khoa", "bien_phan_loai", "bien_dem"),
                   ("nhom_phu", "bo_cot", "so_lap", "hat_giong", "dieu_kien_a")),
    "don_bien": (("ket_cuc", "kieu_ket_cuc"), ("yeu_to_phan_loai", "yeu_to_lien_tuc", "so_lap", "hat_giong", "cum",
                                               "don_vi", "nguong_hai_long", "gop_muc_thua", *_CHUNG_MO_HINH)),
    "thu_tu": (("outcome", "x", "covariates", "cum", "bien_the"),
               ("x_don_vi", "phan_loai", "x_phan_loai", "z", "z_don_vi", "ma_loai_z", "nguong_gop", "gop_muc_thua",
                "bien_thua", "mi", "cach_gan", "kiem_po", "hat_giong", *_CHUNG_MO_HINH)),
    "ppo": (("outcome", "x", "covariates", "cum"), ("x_don_vi", "phan_loai", "nguong_brant", "so_lap", "hat_giong",
                                                   "bien_thua", *_CHUNG_MO_HINH)),
    "hon_hop": (("outcome", "x", "covariates", "cum"), ("x_don_vi", "phan_loai", "nguong_cum", "bien_thua",
                                                       *_CHUNG_MO_HINH)),
    "firth": (("outcome", "x", "covariates", "cum", "muc_bien_co_epv"),
              ("x_don_vi", "phan_loai", "nguong_epv", "bien_thua", "so_lap", "hat_giong", "nguong_cum",
               *_CHUNG_MO_HINH)),
    "trong_so": (("che_do", "outcome", "nguong_hai_long", "nguong_lech", "n_toi_thieu", "bien_ngay", "bien_khung",
                  "cum", "tep_n_tang"),
                 ("x", "x_don_vi", "covariates", "phan_loai", "tep_bo_ve", "alpha", "bien_thua", *_CHUNG_MO_HINH)),
    "trung_gian": (("outcome", "m", "x", "covariates", "nguong_hai_long"),
                   ("x_don_vi", "phan_loai", "so_mo_phong", "hat_giong", "bien_thua", "phuong_phap", "cum",
                    "so_lap", *_CHUNG_MO_HINH)),
}
LOAI_R = ("thu_tu", "ppo", "hon_hop", "firth", "trong_so", "trung_gian")
#: phép chẩn đoán một mô hình khác của đặc tả: `bien` là bộ biến KHAI của mô hình đó, thu gọn theo cùng quy tắc
LOAI_CHAN_DOAN = ("vif", "chan_doan_logistic")
PHUONG_PHAP_TRUNG_GIAN = ("quasi_bayes", "bootstrap_cum")
BIEN_THE = ("thuong", "rcs", "phan_vi", "tuong_tac", "gop_muc", "anh_huong", "yeu_to", "trong_cum")
CHE_DO_TRONG_SO = ("kich_hoat", "thiet_ke", "gioi_han_bo_ve")
#: loại tự định nghĩa quần thể trong cấu hình (không lọc theo quần thể chính SAP §1)
QUAN_THE_RIENG = ("dap_ung", "so_sanh_hai_nhom", "dong_thuan")
#: khoá cấu hình là TÊN CỘT (một tên) / DANH SÁCH TÊN CỘT
KHOA_TEN = ("hang", "cot", "bien", "x", "y", "outcome", "group", "cum", "z", "m", "bien_ngay", "bien_khung",
            "khoa_khung", "khoa_rut", "ket_cuc", "khoa")
KHOA_DS_TEN = ("covariates", "phan_loai", "hiep_bien_phan_loai", "chia_nhom", "bien_phan_loai", "bien_lien_tuc",
               "bien_dem", "yeu_to_phan_loai", "yeu_to_lien_tuc", "bo_cot", "lien_tuc")
KIEU_KET_CUC = ("thu_tu", "lien_tuc", "nhi_phan")
#: tệp đầu vào của đề tài được phép đọc (đường dẫn tương đối, trong thư mục đề tài)
TEP_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*\.(csv|json)$")


class TuChoi(RuntimeError):
    pass


class KhongDoDuoc(RuntimeError):
    pass


# ─────────────────────────────── kiểm cấu hình (dùng chung với chay_sap_g6 kiem) ───────────────────────────────
def _la_ten(x: Any) -> bool:
    return isinstance(x, str) and bool(TEN_RE.match(x)) and not x.startswith("-")


def _kiem_bt(bt: Any, nhan: str) -> List[str]:
    import bien_phai_sinh as BPS  # noqa: PLC0415

    if not isinstance(bt, str) or not bt.strip() or bt.strip().startswith("-"):
        return [f"{nhan}: cần biểu thức"]
    try:
        BPS.phan_tich(bt)
    except BPS.LoiCongThuc as e:
        return [f"{nhan}: {e}"]
    return []


def _kiem_tep(p: Any, nhan: str) -> List[str]:
    if not isinstance(p, str) or not TEP_RE.match(p) or ".." in p.split("/"):
        return [f"{nhan}: cần đường dẫn TƯƠNG ĐỐI trong thư mục đề tài, đuôi .csv/.json"]
    return []


def kiem_cau_hinh(loai: Any, ch: Any) -> List[str]:
    """Lỗi cấu hình (rỗng = hợp lệ). Không đọc dữ liệu — `chay_sap_g6.py kiem` gọi trước khi người duyệt ký."""
    if loai not in LOAI:
        return [f"loai_bo_sung phải thuộc {sorted(LOAI)}"]
    if not isinstance(ch, dict):
        return ["cau_hinh phải là đối tượng JSON"]
    bat, tuy = LOAI[loai]
    loi = [f"cau_hinh thiếu «{k}»" for k in bat if ch.get(k) in (None, "", [], {})]
    loi += [f"cau_hinh có khoá không áp dụng cho {loai}: {k}" for k in ch if k not in (*bat, *tuy)]
    for k in KHOA_TEN:
        if k in ch and k not in ("bien",) and not _la_ten(ch[k]):
            loi.append(f"cau_hinh.{k}: cần một tên cột hợp lệ")
    if loai in ("vif", "ty_le_theo_muc", "chan_doan_logistic") and not (
            isinstance(ch.get("bien"), list) and ch["bien"] and all(map(_la_ten, ch["bien"]))):
        loi.append("cau_hinh.bien: cần danh sách tên cột")
    elif loai == "chan_doan_logistic":
        for k in ("phan_loai", "lien_tuc"):
            la = [b for b in ch.get(k) or [] if b not in ch["bien"]] if isinstance(ch.get(k) or [], list) else []
            if la:
                loi.append(f"cau_hinh.{k} nêu biến không có trong mô hình: {', '.join(map(str, la))}")
        if hai := [b for b in ch.get("lien_tuc") or [] if b in (ch.get("phan_loai") or [])]:
            loi.append(f"cau_hinh: {', '.join(map(str, hai))} vừa khai phân loại vừa khai liên tục")
    if loai == "don_bien" and ch.get("kieu_ket_cuc") not in KIEU_KET_CUC:
        loi.append(f"cau_hinh.kieu_ket_cuc phải thuộc {KIEU_KET_CUC}")
    if loai == "don_bien" and not (ch.get("yeu_to_phan_loai") or ch.get("yeu_to_lien_tuc")):
        loi.append("don_bien cần ít nhất một yếu tố (yeu_to_phan_loai hoặc yeu_to_lien_tuc)")
    if "don_vi" in ch and not (isinstance(ch["don_vi"], dict) and all(
            _la_ten(k) and isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0
            for k, v in ch["don_vi"].items())):
        loi.append("cau_hinh.don_vi: cần {tên cột: số dương}")
    if "quy_tac_epv" in ch:
        loi += kiem_quy_tac_epv(ch["quy_tac_epv"], "cau_hinh.quy_tac_epv")
        k_bien, k_pl = ("bien", "phan_loai") if loai in LOAI_CHAN_DOAN else ("covariates", "hiep_bien_phan_loai")
        loi += kiem_quy_tac_epv_theo_mo_hinh(ch["quy_tac_epv"], ch.get(k_bien) or [], ch.get(k_pl) or [],
                                             "cau_hinh.quy_tac_epv")
    if loai == "vif" and ("quy_tac_epv" in ch) != ("outcome" in ch):
        loi.append("cau_hinh: vif của mô hình được chọn cần CẢ outcome lẫn quy_tac_epv")
    for k in ("mau_so_toi_thieu", "mau_so_mo_ta"):
        if k in ch and (isinstance(ch[k], bool) or not isinstance(ch[k], int) or not 1 <= ch[k] <= 1000):
            loi.append(f"cau_hinh.{k}: cần số nguyên 1–1000")
    if loai == "ty_le_huu_han":
        if ("mo_duoc" in ch) != ("du_tieu_chuan" in ch):
            loi.append("cau_hinh.mo_duoc và du_tieu_chuan (ước tính số người đủ tiêu chuẩn) phải khai cùng nhau")
        for k in ("mo_duoc", "du_tieu_chuan"):
            if k in ch:
                loi += _kiem_bt(ch[k], f"cau_hinh.{k}")
    if "tham_chieu" in ch:
        loi += kiem_tham_chieu(loai, ch)
    if ch.get("gop_muc_thua") is not None and "gop_muc_thua" in tuy:
        loi += kiem_gop_muc_thua(ch["gop_muc_thua"])
        if loai == "don_bien" and isinstance(ch["gop_muc_thua"], dict):
            loi += [f"gop_muc_thua.{b}: không phải yếu tố phân loại của bảng đơn biến này"
                    for b in ch["gop_muc_thua"] if b not in (ch.get("yeu_to_phan_loai") or [])]
    if "quy_tac_cum" in ch:
        if loai in LOAI_DU_QUY_TAC_CUM:
            loi += kiem_quy_tac_cum(ch["quy_tac_cum"], "cau_hinh.quy_tac_cum")
        elif not lam_duoc_quy_tac_cum(loai, ch["quy_tac_cum"]):
            loi.append(f'cau_hinh.quy_tac_cum: loại «{loai}» chỉ thực hiện được {{"thieu_ma": "{CUM_RIENG}"}} '
                       "(mỗi người thiếu mã cụm là một cụm riêng) — quy tắc cụm khác không chạy ở loại này")
        if not ch.get("cum"):
            loi.append("cau_hinh.quy_tac_cum chỉ dùng kèm cum (cột cụm)")
    if "dieu_kien_a" in ch:
        loi += _kiem_bt(ch["dieu_kien_a"], "cau_hinh.dieu_kien_a")
    if "kiem_po" in ch and not isinstance(ch["kiem_po"], bool):
        loi.append("cau_hinh.kiem_po: cần true/false")
    if "mi" in ch and (isinstance(ch["mi"], bool) or not isinstance(ch["mi"], int) or not 2 <= ch["mi"] <= 200):
        loi.append("cau_hinh.mi: cần số lần gán 2–200")
    if "cach_gan" in ch and ch["cach_gan"] not in GTL.CACH_GAN:
        loi.append(f"cau_hinh.cach_gan: phải thuộc {list(GTL.CACH_GAN)}")
    if ch.get("cach_gan") and not ch.get("mi"):
        loi.append("cau_hinh.cach_gan chỉ dùng kèm mi (cách gán của phép gán đa trị)")
    if loai == "dong_thuan" and ch.get("nhom_phu") is not None:
        g = ch["nhom_phu"]
        if not isinstance(g, dict) or set(g) != {"nhan", "dieu_kien_a", "bien"} or not (
                isinstance(g.get("bien"), list) and all(map(_la_ten, g["bien"]))):
            loi.append("cau_hinh.nhom_phu: cần {nhan, dieu_kien_a, bien: [cột]}")
        else:
            loi += _kiem_bt(g.get("dieu_kien_a"), "cau_hinh.nhom_phu.dieu_kien_a")
    if loai in ("ty_le_huu_han",) and "bien" in ch and not _la_ten(ch["bien"]):
        loi.append("cau_hinh.bien: cần một tên cột hợp lệ")
    ds_bien = ch.get("bien")
    if loai == "phan_bo_diem" and not (isinstance(ds_bien, list) and ds_bien and all(map(_la_ten, ds_bien))):
        loi.append("cau_hinh.bien: cần danh sách tên cột")
    for k in KHOA_DS_TEN:
        if k in ch and not (isinstance(ch[k], list) and all(_la_ten(x) for x in ch[k])):
            loi.append(f"cau_hinh.{k}: cần danh sách tên cột hợp lệ")
    for k in ("x_don_vi", "z_don_vi", "don_vi_phoi_nhiem", "san", "tran", "nguong_hai_long", "nguong_lech",
              "nguong_brant", "nguong_epv", "alpha", "nguong_san_tran", "muc_bien_co_epv"):
        if k in ch and (isinstance(ch[k], bool) or not isinstance(ch[k], (int, float))):
            loi.append(f"cau_hinh.{k}: cần một số")
    for k in ("n_toi_thieu", "nguong_cum", "so_lap", "hat_giong", "so_mo_phong", "so_nhom", "nguong_gop"):
        if k in ch and (isinstance(ch[k], bool) or not isinstance(ch[k], int) or ch[k] < 1):
            loi.append(f"cau_hinh.{k}: cần số nguyên dương")
    sl = ch.get("so_lap")
    if loai == "trung_gian" and "phuong_phap" in ch:
        # 16/12/2026: hai cách lấy KTC trung gian; bootstrap theo cụm cần cột cụm và đủ lần lặp cho bách phân vị
        if ch["phuong_phap"] not in PHUONG_PHAP_TRUNG_GIAN:
            loi.append(f"cau_hinh.phuong_phap: {ch['phuong_phap']!r} — chỉ nhận {', '.join(PHUONG_PHAP_TRUNG_GIAN)}")
        elif ch["phuong_phap"] == "bootstrap_cum":
            if not ch.get("cum"):
                loi.append("cau_hinh.cum: phuong_phap «bootstrap_cum» cần cột cụm (vd ma_ban_kham)")
            if sl is not None and (not isinstance(sl, int) or isinstance(sl, bool) or sl < 200):  # vắng ⇒ 1000
                loi.append(f"cau_hinh.so_lap: {sl} — bootstrap theo cụm cần ít nhất 200 lần lặp (KTC bách phân vị)")
    if loai == "tuong_quan" and not ch.get("cum") and {"so_lap", "hat_giong"} & set(ch):
        loi.append("cau_hinh.so_lap, hat_giong: chỉ dùng kèm cum — tương quan không khai cụm lấy khoảng tin cậy Fisher "
                   "z, không lấy lại mẫu")
    if loai in ("firth", "tuong_quan") and isinstance(sl, int) and not isinstance(sl, bool) and 1 <= sl < 200:
        # cùng sàn với firth_bootstrap_cum của engine: KTC bách phân vị 2,5 %/97,5 % cần đủ lần lặp ở hai đuôi
        loi.append(f"cau_hinh.so_lap: {sl} — KTC bootstrap bách phân vị 95 % cần ít nhất 200 lần lặp")
    for k in KHOA_TEP:
        if k in ch:
            loi += _kiem_tep(ch[k], f"cau_hinh.{k}")
    if "x_phan_loai" in ch and not isinstance(ch["x_phan_loai"], bool):
        loi.append("cau_hinh.x_phan_loai: cần true/false")
    if "bien_thua" in ch:
        loi += kiem_bien_thua(ch["bien_thua"], "cau_hinh.bien_thua")
        if loai in LOAI_CHAN_DOAN and not loi:
            if la := [b for b in ch["bien_thua"]["bien"] if b not in ch["bien"]]:
                loi.append(f"cau_hinh.bien_thua nêu biến không có trong mô hình: {', '.join(la)}")
    if loai == "ty_le_khau":
        khau = ch.get("khau")
        if not isinstance(khau, list) or not khau:
            loi.append("cau_hinh.khau: cần danh sách khâu")
        else:
            for i, kh in enumerate(khau):
                if not isinstance(kh, dict) or not kh.get("nhan") or set(kh) - {"nhan", "su_kien", "mau_so",
                                                                                 "ap_nguong"}:
                    loi.append(f"cau_hinh.khau[{i}]: cần {{nhan, su_kien, mau_so[, ap_nguong]}}")
                    continue
                if "ap_nguong" in kh and (not isinstance(kh["ap_nguong"], bool) or not (
                        ch.get("mau_so_toi_thieu") or ch.get("mau_so_mo_ta"))):
                    loi.append(f"cau_hinh.khau[{i}].ap_nguong: cần true/false, chỉ kèm mau_so_toi_thieu/mau_so_mo_ta")
                loi += _kiem_bt(kh.get("su_kien"), f"cau_hinh.khau[{i}].su_kien")
                loi += _kiem_bt(kh.get("mau_so"), f"cau_hinh.khau[{i}].mau_so")
    if loai == "so_sanh_hai_nhom":
        bien = set(ch.get("bien_phan_loai") or []) | set(ch.get("bien_lien_tuc") or [])
        if not bien:
            loi.append("cau_hinh: cần ít nhất một biến ở bien_phan_loai hoặc bien_lien_tuc")
        for k in ("nhom_a", "nhom_b"):
            g = ch.get(k)
            if not isinstance(g, dict) or not g.get("nhan") or set(g) - {"nhan", "dieu_kien", "bien"}:
                loi.append(f"cau_hinh.{k}: cần {{nhan, dieu_kien, bien}}")
                continue
            loi += _kiem_bt(g.get("dieu_kien"), f"cau_hinh.{k}.dieu_kien")
            anh = g.get("bien")
            if not isinstance(anh, dict) or set(anh) != bien or not all(_la_ten(v) for v in anh.values()):
                loi.append(f"cau_hinh.{k}.bien: cần ánh xạ đủ mọi biến so sánh → tên cột của nhóm")
    if loai == "dap_ung":
        loi += _kiem_bt(ch.get("dieu_kien_hop_le"), "cau_hinh.dieu_kien_hop_le")
        ss = ch.get("so_sanh")
        if not isinstance(ss, dict) or not ss or not all(
                isinstance(v, dict) and set(v) == {"mau", "so"} and _la_ten(v["mau"]) and _la_ten(v["so"])
                for v in ss.values()):
            loi.append("cau_hinh.so_sanh: cần {nhãn: {mau: <cột dữ liệu khoá>, so: <cột sổ người từ chối>}}")
        if ("tep_rut" in ch) != ("khoa_rut" in ch):
            loi.append("cau_hinh.tep_rut và khoa_rut (số phiếu rút theo yêu cầu) phải khai cùng nhau")
    if loai == "tin_cay":
        th = ch.get("thang")
        if not isinstance(th, dict) or not th or not all(
                isinstance(v, list) and len(v) >= 2 and all(_la_ten(x) for x in v) for v in th.values()):
            loi.append("cau_hinh.thang: cần {tên thang: [≥ 2 cột]}")
        else:
            for k in ch.get("omega") or []:
                if k not in th or len(th[k]) != 3:
                    loi.append(f"cau_hinh.omega: thang «{k}» phải có đúng 3 câu (nghiệm đóng một nhân tố)")
            for k, v in (ch.get("cap_spearman") or {}).items():
                if not (isinstance(v, list) and len(v) == 2 and all(_la_ten(x) for x in v)):
                    loi.append(f"cau_hinh.cap_spearman.{k}: cần đúng 2 cột")
    if loai == "thu_tu":
        bt = ch.get("bien_the")
        if bt not in BIEN_THE:
            loi.append(f"cau_hinh.bien_the phải thuộc {BIEN_THE}")
        if bt == "tuong_tac" and not (ch.get("z") and ch.get("z_don_vi")):
            loi.append("bien_the tuong_tac cần z và z_don_vi")
        if bt == "gop_muc" and not ch.get("nguong_gop"):
            loi.append("bien_the gop_muc cần nguong_gop (quy tắc gộp mức của SAP)")
        if ch.get("mi") and bt not in ("thuong", "yeu_to"):
            loi.append("mi (gán đa trị) chỉ áp cho bien_the thuong/yeu_to")
        if bt == "trong_cum" and ch.get("x_phan_loai"):
            loi.append("bien_the trong_cum cần x là số đo (trung bình của mã phân loại không có nghĩa)")
        if bt == "trong_cum" and ch.get("quy_tac_cum"):
            loi.append("bien_the trong_cum chỉ dùng người có mã cụm: người thiếu mã không có ai cùng cụm để so")
    if loai == "trong_so" and ch.get("che_do") not in CHE_DO_TRONG_SO:
        loi.append(f"cau_hinh.che_do phải thuộc {CHE_DO_TRONG_SO}")
    if loai == "trong_so" and ch.get("che_do") in ("kich_hoat", "thiet_ke") and not ch.get("x"):
        loi.append("trong_so kich_hoat/thiet_ke cần x (phơi nhiễm của mô hình có trọng số)")
    if loai == "trong_so" and ch.get("che_do") == "gioi_han_bo_ve" and not ch.get("tep_bo_ve"):
        loi.append("trong_so gioi_han_bo_ve cần tep_bo_ve (số tổng hợp HIS của người bỏ về)")
    return loi


def kiem_bien_thua(bt: Any, nhan: str = "bien_thua") -> List[str]:
    if not isinstance(bt, dict) or set(bt) != {"bien", "toi_thieu"}:
        return [f"{nhan}: cần {{bien: [tên cột], toi_thieu: số nguyên}}"]
    if not (isinstance(bt["bien"], list) and bt["bien"] and all(_la_ten(x) for x in bt["bien"])):
        return [f"{nhan}.bien: cần danh sách tên cột"]
    if isinstance(bt["toi_thieu"], bool) or not isinstance(bt["toi_thieu"], int) or bt["toi_thieu"] < 1:
        return [f"{nhan}.toi_thieu: cần số nguyên dương"]
    return []


def _nhan_muc_tu_dien(d: Path, study: str) -> Dict[str, Dict[str, str]]:
    """{biến: {mã: nhãn}} từ từ điển G5 (chưa có ⇒ bộ biến riêng) và biến phái sinh."""
    import bien_phai_sinh as BPS  # noqa: PLC0415
    import cau_noi_spss as CN  # noqa: PLC0415

    p = Path(d) / f"G5_REDCap_dictionary_{study}.csv"
    if not p.is_file():
        p = Path(d) / BPS.TEP_BO_BIEN
    ra = {ten: CN.lua_chon(td) for ten, td in CN.doc_tu_dien(p).items()} if p.is_file() else {}
    return ra | {b.ten: dict(b.nhan_gia_tri) for b in BPS.doc_dac_ta(Path(d)) if b.nhan_gia_tri}


def _co_la_ma_nho_nhat(ma: Dict[str, str]) -> Optional[Tuple[str, str]]:
    """(mã «Có», mã «Không») khi biến có/không được mã hoá với «Có» là mã nhỏ nhất; không phải ⇒ None."""
    so = {int(k): str(v).strip().casefold() for k, v in ma.items() if str(k).strip().isdigit()}
    khong = [k for k, v in so.items() if v == "không" or re.match(r"không[ ,;:(]", v)
             and not re.match(r"không (?:biết|nhớ|rõ|trả lời|xác định|áp dụng)", v)]
    if len(so) < 2 or not khong:
        return None
    dau = min(so)
    return (str(dau), str(khong[0])) if re.match(r"có\b", so[dau]) else None


def kiem_tham_chieu_co_khong(d: Path, study: str, ds: Sequence[Any]) -> List[str]:
    """Biến có/không mã 1 = «Có», 2 = «Không» mà đặc tả không khai nhóm tham chiếu ⇒ LỖI (23/12/2026). Bộ máy lấy mã
    nhỏ nhất làm tham chiếu nên tỷ số báo ra là «Không» so với «Có» — ngược chiều người đọc chờ đợi, không dấu hiệu nào
    trên bảng. Muốn giữ «Có» làm tham chiếu thì khai đúng như vậy."""
    can: List[Tuple[str, str, str]] = []
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        ts = ts if isinstance(ts, dict) else {}
        ch, loai = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}, ts.get("loai_bo_sung")
        bien = (list(ch.get("yeu_to_phan_loai") or []) if loai == "don_bien"
                else [ch.get("x")] if loai in LOAI_R and ch.get("x_phan_loai") else [])
        da = ch.get("tham_chieu") if isinstance(ch.get("tham_chieu"), dict) else {}
        can += [(str(pt.get("id")), b, "tham_chieu") for b in bien if isinstance(b, str) and b not in da]
        if not loai and isinstance(ts.get("group"), str):
            can.append((str(pt.get("id")), ts["group"], ""))
    if not can:
        return []
    try:
        nhan = _nhan_muc_tu_dien(d, study)
    except Exception as e:  # noqa: BLE001 — từ điển hỏng: nói «chưa đo được», không im lặng
        return [f"không đọc được từ điển để kiểm nhóm tham chiếu của biến có/không ({type(e).__name__}: {e})"]
    loi = []
    for pid, b, cach in can:
        cap = _co_la_ma_nho_nhat(nhan.get(b) or {})
        if cap:
            co, khong = cap
            loi.append(f"{pid}: «{b}» có mã {co} = Có, {khong} = Không nên tỷ số báo ra là «Không» so với «Có» — " + (
                f"khai cau_hinh.tham_chieu {{\"{b}\": {khong}}} (hoặc {co} nếu SAP chọn «Có» làm tham chiếu)"
                if cach else "dùng biến phái sinh 0 = Không, 1 = Có làm nhóm so sánh"))
    return loi


def bien_phan_loai_cua(loai: str, ch: Dict[str, Any]) -> List[str]:
    """Biến vào mô hình (hoặc bảng đơn biến) dưới dạng từng mức so với nhóm tham chiếu."""
    if loai == "don_bien":
        return list(ch.get("yeu_to_phan_loai") or [])
    return list(ch.get("phan_loai") or []) + ([ch["x"]] if ch.get("x_phan_loai") and ch.get("x") else [])


def kiem_tham_chieu(loai: str, ch: Dict[str, Any]) -> List[str]:
    """{tên biến phân loại: mã nguyên ≥ 0} — nhóm tham chiếu mà SAP/đề cương nêu tên khi khác mã nhỏ nhất."""
    q = ch["tham_chieu"]
    if not isinstance(q, dict) or not q:
        return ["cau_hinh.tham_chieu: cần {tên biến phân loại: mã của nhóm tham chiếu}"]
    pl = [b for b in bien_phan_loai_cua(loai, ch) if isinstance(b, str)]
    loi = []
    for b, m in q.items():
        if b not in pl:
            loi.append(f"cau_hinh.tham_chieu.{b}: không phải biến phân loại của phân tích này")
        elif isinstance(m, bool) or not isinstance(m, int) or m < 0:
            loi.append(f"cau_hinh.tham_chieu.{b}: cần mã nguyên không âm")
    return loi


def ma_tham_chieu(s: Any, ma: Optional[int] = None, ten: str = "") -> Optional[int]:
    """Mã của nhóm tham chiếu: mã đã khai (phải có người mang mã đó), không khai ⇒ mã nhỏ nhất; cột không có mã số nào
    ⇒ None."""
    import pandas as pd  # noqa: PLC0415

    muc = sorted(pd.to_numeric(s, errors="coerce").dropna().unique())
    if ma is None:
        return int(muc[0]) if muc else None
    if ma not in muc:
        raise TuChoi(f"tham_chieu: «{ten}» không có người nào mang mã {ma} (các mã có mặt: "
                     f"{', '.join(_ma(m) for m in muc)}) — không tự đổi nhóm tham chiếu")
    return ma


def ap_tham_chieu(df: Any, tham_chieu: Dict[str, int]) -> Any:
    """Đưa nhóm tham chiếu đã khai về mã NHỎ NHẤT để R (tham chiếu = mã nhỏ nhất) dựng đúng biến giả. Nhóm tham chiếu
    không có biến giả nên tên biến giả của các mức còn lại giữ nguyên mã gốc: không phải đổi nhãn kết quả."""
    import pandas as pd  # noqa: PLC0415

    df = df.copy()
    for b, m in tham_chieu.items():
        s = pd.to_numeric(df[b], errors="coerce")
        ma_tham_chieu(s, m, b)
        thap = s.min()
        if m != thap:
            # mã 0 đứng trước mọi mã dương ở cả thứ tự số lẫn thứ tự chữ; mã nhỏ nhất đã là 0 ⇒ dùng −1
            df[b] = s.where(s != m, 0 if thap > 0 else thap - 1)
    return df


def kiem_gop_muc_thua(g: Any) -> List[str]:
    """{tên cột: {toi_thieu, dich: {mã: mã đích | "*": mã đích}}} — quy tắc gộp mức thưa định trước của SAP."""
    if not isinstance(g, dict) or not g:
        return ["gop_muc_thua: cần {tên cột: {toi_thieu, dich}}"]
    loi = []
    for b, q in g.items():
        if not _la_ten(b) or not isinstance(q, dict) or set(q) != {"toi_thieu", "dich"} or not isinstance(
                q.get("dich"), dict):
            loi.append(f"gop_muc_thua.{b}: cần {{toi_thieu: số nguyên, dich: {{mã: mã đích | \"*\": mã đích}}}}")
        elif isinstance(q["toi_thieu"], bool) or not isinstance(q["toi_thieu"], int):
            loi.append(f"gop_muc_thua.{b}.toi_thieu: cần số nguyên")
        elif any(_khoa_sap(_ma(m))[0] for m in q["dich"].values()):
            loi.append(f"gop_muc_thua.{b}.dich: mã đích phải là số")
        elif vong := next((c for m in q["dich"] if m != "*" and (c := _chuoi_gop(q["dich"], m))[-1] in c[:-1]), None):
            loi.append(f"gop_muc_thua.{b}: chuỗi gộp quay vòng ({' → '.join(vong)}) — không có mức nhận cuối")
    return loi


def cot_can(loai: str, ch: Dict[str, Any]) -> List[str]:
    """Cột dữ liệu (kể cả biến phái sinh) mà phân tích cần — để tính biến phái sinh đúng công thức đã duyệt."""
    import bien_phai_sinh as BPS  # noqa: PLC0415

    ra: List[str] = []
    for k in KHOA_TEN:
        if isinstance(ch.get(k), str) and k not in ("khoa_khung", "khoa_rut"):
            ra.append(ch[k])
    for k in KHOA_DS_TEN:
        ra += list(ch.get(k) or [])
    if isinstance(ch.get("bien"), list):  # phan_bo_diem · vif · ty_le_theo_muc: danh sách cột
        ra += list(ch["bien"])
    for b in (ch.get("quy_tac_epv") or {}).get("buoc") or []:  # biến thay thế của quy tắc EPV (vd bản gộp mức)
        ra += list((b.get("thay") or {}).values())
    for k in ("mo_duoc", "du_tieu_chuan"):
        if ch.get(k):
            ra += BPS.cot_cua_cay(BPS.phan_tich(ch[k]))
    for kh in ch.get("khau") or []:
        for k in ("su_kien", "mau_so"):
            ra += BPS.cot_cua_cay(BPS.phan_tich(kh[k]))
    for k in ("nhom_a", "nhom_b"):
        g = ch.get(k) or {}
        if g.get("dieu_kien"):
            ra += BPS.cot_cua_cay(BPS.phan_tich(g["dieu_kien"]))
        ra += list((g.get("bien") or {}).values())
    if ch.get("dieu_kien_hop_le"):
        ra += BPS.cot_cua_cay(BPS.phan_tich(ch["dieu_kien_hop_le"]))
    ra += [v["mau"] for v in (ch.get("so_sanh") or {}).values()]
    for v in (ch.get("thang") or {}).values():
        ra += list(v)
    ra += list((ch.get("bien_thua") or {}).get("bien") or [])
    if loai == "poisson_chia_nhom":
        ra += list(ch.get("covariates") or [])
    return [c for c in dict.fromkeys(ra) if c and not c.startswith(".")]


# ─────────────────────────────── tính toán thuần (không đọc tệp — test trực tiếp) ───────────────────────────────
def wilson(k: float, n: float, z: float = Z) -> List[Optional[float]]:
    """KTC Wilson của k/n — tính bằng `run_stats_analysis._wilson` (một công thức cho mọi đường G6); n = 0 ⇒ None."""
    import run_stats_analysis as RSA  # noqa: PLC0415

    if not n:
        return [None, None]
    return [float(x) for x in RSA._wilson(k / n, n, z)]


def _ma(v: Any) -> str:
    """Mã hiển thị của một giá trị: 2.0 ⇒ «2», chuỗi giữ nguyên."""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _khoa_sap(m: str) -> tuple:
    try:
        return (0, float(m), "")
    except ValueError:
        return (1, 0.0, m)


def danh_gia(df: Any, bt: str, ngay: Optional[set] = None) -> Any:
    """Biểu thức ngôn ngữ công thức ⇒ mặt nạ (giá trị = 1; thiếu ⇒ False) — cùng bộ máy `BPS.loc_python`."""
    import bien_phai_sinh as BPS  # noqa: PLC0415

    cay = BPS.phan_tich(bt)
    cot = BPS.cot_cua_cay(cay)
    vang = [c for c in cot if c not in df.columns]
    if vang:
        raise TuChoi(f"biểu thức «{bt}» dùng cột không có trong dữ liệu: {', '.join(vang)}")
    ngay = ngay or set()
    v = BPS.tinh_cay(cay, {c: BPS.cot_so(df, c, c in ngay) for c in cot}, df.index)
    return (v == 1).to_numpy()


def bang_cheo(df: Any, hang: str, cot: Optional[str] = None, nhan_thieu_hang: Optional[str] = None,
              nhan_thieu_cot: Optional[str] = None) -> Dict[str, Any]:
    """Một chiều: mỗi mức n/N (N = số có giá trị, cộng dòng thiếu nếu khai nhãn) + KTC Wilson. Hai chiều: ô n, % trên
    tổng bảng (KTC Wilson), % theo dòng; giá trị thiếu ⇒ dòng/cột có nhãn khai báo, không khai thì bỏ và đếm."""
    def nhan_cua(s: Any, nhan_thieu: Optional[str]) -> List[Optional[str]]:
        return [nhan_thieu if (v is None or v != v) else _ma(v) for v in s.tolist()]

    h = nhan_cua(df[hang], nhan_thieu_hang)
    if cot is None:
        giu = [x for x in h if x is not None]
        N = len(giu)
        muc = sorted({x for x in giu if x != nhan_thieu_hang}, key=_khoa_sap) + \
            ([nhan_thieu_hang] if nhan_thieu_hang in giu else [])
        return {"loai": "mot_chieu", "bien": hang, "N": N, "bo_vi_thieu": len(h) - N,
                "muc": [{"muc": m, "n": giu.count(m), "ty_le": giu.count(m) / N if N else None,
                         "ci_95": wilson(giu.count(m), N)} for m in muc]}
    c = nhan_cua(df[cot], nhan_thieu_cot)
    cap = [(a, b) for a, b in zip(h, c) if a is not None and b is not None]
    N = len(cap)
    mh = sorted({a for a, _ in cap if a != nhan_thieu_hang}, key=_khoa_sap) + \
        ([nhan_thieu_hang] if any(a == nhan_thieu_hang for a, _ in cap) else [])
    mc = sorted({b for _, b in cap if b != nhan_thieu_cot}, key=_khoa_sap) + \
        ([nhan_thieu_cot] if any(b == nhan_thieu_cot for _, b in cap) else [])
    o = []
    for a in mh:
        tong_h = sum(1 for x, _ in cap if x == a)
        for b in mc:
            n = sum(1 for x, y in cap if x == a and y == b)
            o.append({"hang": a, "cot": b, "n": n, "ty_le_tong": n / N if N else None, "ci_95_tong": wilson(n, N),
                      "ty_le_dong": n / tong_h if tong_h else None})
    return {"loai": "hai_chieu", "hang": hang, "cot": cot, "N": N, "bo_vi_thieu": len(h) - N, "muc_hang": mh,
            "muc_cot": mc, "o": o,
            "tong_hang": {a: sum(1 for x, _ in cap if x == a) for a in mh},
            "tong_cot": {b: sum(1 for _, y in cap if y == b) for b in mc}}


def nguong_mau_so(N: int, toi_thieu: Optional[int], mo_ta: Optional[int]) -> Dict[str, Any]:
    """Cờ báo cáo theo cỡ MẪU SỐ mà SAP định trước (23/12/2026): dưới `toi_thieu` thì chỉ đếm, không ra tỷ lệ; từ đó
    tới dưới `mo_ta` vẫn có tỷ lệ và KTC nhưng không kết luận. {} khi mẫu số đủ lớn hoặc SAP không định."""
    if toi_thieu and N < toi_thieu:
        return {"chi_dem": True, "ly_do_nguong": f"mẫu số {N} người, dưới {toi_thieu} — chỉ báo n/N"}
    if mo_ta and N < mo_ta:
        return {"chi_mo_ta": True, "ly_do_nguong": f"mẫu số {N} người, dưới {mo_ta} — chỉ diễn giải mô tả"}
    return {}


def ty_le_khau(df: Any, khau: Sequence[Dict[str, str]], mat_na: Callable[[str], Any],
               toi_thieu: Optional[int] = None, mo_ta: Optional[int] = None) -> List[Dict[str, Any]]:
    """n/N, tỷ lệ và KTC Wilson của từng khâu. `toi_thieu`/`mo_ta` (SAP) áp cho mọi khâu, trừ khâu khai
    `ap_nguong: false` (khâu mà SAP không đặt trong phạm vi ngưỡng)."""
    ra = []
    for kh in khau:
        ms = mat_na(kh["mau_so"])
        sk = mat_na(kh["su_kien"])
        N = int(ms.sum())
        n = int((ms & sk).sum())
        co = nguong_mau_so(N, toi_thieu, mo_ta) if kh.get("ap_nguong", True) else {}
        dem = bool(co.get("chi_dem"))
        ra.append({"nhan": kh["nhan"], "su_kien": kh["su_kien"], "mau_so": kh["mau_so"], "n": n, "N": N,
                   "ty_le": n / N if N and not dem else None, "ci_95": [None, None] if dem else wilson(n, N), **co})
    return ra


def n_du_tieu_chuan_uoc_tinh(N_khung: float, so_mo_duoc: int, so_du_tieu_chuan: int) -> int:
    """Số người ĐỦ TIÊU CHUẨN ước tính của khung mẫu = N khung × đủ tiêu chuẩn / mở được, làm tròn xuống (23/12/2026 —
    BTM §4: khung mẫu gồm cả người không đủ tiêu chuẩn nên không dùng thẳng N khung trong hiệu chỉnh hữu hạn)."""
    if so_mo_duoc <= 0:
        raise TuChoi("không có hồ sơ nào mở được — không ước tính được số người đủ tiêu chuẩn của khung mẫu")
    return int(N_khung) * int(so_du_tieu_chuan) // int(so_mo_duoc)


def ty_le_huu_han(k: int, n: int, N_khung: float) -> Dict[str, Any]:
    """KTC Wilson trên cỡ mẫu hiệu dụng có hiệu chỉnh quần thể hữu hạn: phương sai × (N − n)/(N − 1) ⇔ n_hd =
    n·(N − 1)/(N − n). Không áp ở phân tích chính (SAP §4) — đây là thông tin phụ."""
    if not N_khung or N_khung <= n:
        raise TuChoi(f"N khung mẫu ({N_khung}) phải lớn hơn cỡ mẫu ({n})")
    n_hd = n * (N_khung - 1) / (N_khung - n)
    p = k / n if n else None
    ci = wilson(p * n_hd, n_hd) if p is not None else [None, None]
    return {"n": n, "k": k, "ty_le": p, "N_khung": N_khung, "he_so_fpc": (N_khung - n) / (N_khung - 1),
            "n_hieu_dung": n_hd, "ci_95_fpc": ci, "ci_95_khong_fpc": wilson(k, n)}


def _mo_ta_lien_tuc(s: Any) -> Dict[str, Any]:
    import pandas as pd  # noqa: PLC0415

    v = pd.to_numeric(s, errors="coerce").dropna()
    if not len(v):
        return {"n": 0, "thieu": int(len(s))}
    return {"n": int(len(v)), "thieu": int(len(s) - len(v)), "trung_vi": float(v.median()),
            "p25": float(v.quantile(0.25)), "p75": float(v.quantile(0.75)), "tb": float(v.mean()),
            "dlc": float(v.std(ddof=1)) if len(v) > 1 else None, "do_lech": do_lech(v)}


def do_lech(v: Any) -> Optional[float]:
    """Độ lệch (skewness, hiệu chỉnh cỡ mẫu) của một biến — SAP dùng nó, không dùng kiểm định chuẩn, để chọn trình bày
    trung bình ± SD hay trung vị [khoảng tứ phân vị]. Dưới 3 giá trị hoặc mọi giá trị bằng nhau ⇒ None."""
    from scipy import stats  # noqa: PLC0415

    if len(v) < 3 or float(v.max()) == float(v.min()):
        return None
    return float(stats.skew(v, bias=False))


def _mo_ta_phan_loai(s: Any) -> Dict[str, Any]:
    gt = [_ma(v) for v in s.tolist() if not (v is None or v != v)]
    muc = sorted(set(gt), key=_khoa_sap)
    return {"n": len(gt), "thieu": int(len(s) - len(gt)),
            "muc": {m: {"n": gt.count(m), "ty_le": gt.count(m) / len(gt) if gt else None} for m in muc}}


def so_sanh_hai_nhom(df: Any, ch: Dict[str, Any], mat_na: Callable[[str], Any]) -> Dict[str, Any]:
    ra: Dict[str, Any] = {"nhom": {}}
    for k in ("nhom_a", "nhom_b"):
        g = ch[k]
        sub = df[mat_na(g["dieu_kien"])]
        bien: Dict[str, Any] = {}
        for b in ch.get("bien_phan_loai") or []:
            bien[b] = {"cot": g["bien"][b], **_mo_ta_phan_loai(sub[g["bien"][b]])}
        for b in ch.get("bien_lien_tuc") or []:
            bien[b] = {"cot": g["bien"][b], **_mo_ta_lien_tuc(sub[g["bien"][b]])}
        ra["nhom"][k] = {"nhan": g["nhan"], "dieu_kien": g["dieu_kien"], "n": int(len(sub)), "bien": bien}
    for b in ch.get("bien_phan_loai") or []:  # mức chỉ nhóm kia có: nhóm này ghi 0 người, không để trống
        hai = [ra["nhom"][k]["bien"][b] for k in ("nhom_a", "nhom_b")]
        for x in hai:
            x["muc"] = {m: x["muc"].get(m) or {"n": 0, "ty_le": 0.0 if x["n"] else None}
                        for m in sorted({*hai[0]["muc"], *hai[1]["muc"]}, key=_khoa_sap)}
    ra["ghi_chu"] = "Chỉ mô tả, không kiểm định (SAP)."
    return ra


def _so(v: Any) -> float:
    try:
        x = float(str(v).strip().replace(",", "."))
    except ValueError:
        return 0.0
    return x if x == x else 0.0


def dap_ung(so: List[Dict[str, str]], df: Any, ch: Dict[str, Any], mat_na: Callable[[str], Any],
            so_rut: Optional[int] = None) -> Dict[str, Any]:
    """Sổ theo dõi chọn mẫu và từ chối ⇒ bảng đáp ứng (SAP §3). Dòng `tong_hop` (ngày × khung giờ) mang số đếm; dòng
    `tu_choi` mỗi người từ chối mang nhóm tuổi ước lượng, giới, khung giờ.

    `so_rut` (22/12/2026): phiếu đã nộp rồi được rút theo yêu cầu không còn trong dữ liệu khoá; cộng lại để số phiếu
    nộp, tỷ lệ hoàn thành phiếu và tỷ lệ phiếu hợp lệ đúng định nghĩa của đề cương. None = đề tài không có quyền rút sau
    khi nộp."""
    th = [r for r in so if (r.get("loai_dong") or "").strip() == "tong_hop"]
    tc = [r for r in so if (r.get("loai_dong") or "").strip() == "tu_choi"]
    if not th:
        raise KhongDoDuoc("sổ chọn mẫu chưa có dòng tong_hop nào — chưa có số liệu thực địa")
    cot = ("so_duoc_chon", "so_khong_vao_kham", "so_khong_du_tieu_chuan", "so_khong_gap", "so_moi", "so_dong_y",
           "so_tu_choi")
    thieu = [c for c in cot if c not in th[0]]
    if thieu:
        raise TuChoi(f"sổ chọn mẫu thiếu cột: {', '.join(thieu)} (khuôn sổ theo đề cương mục 2.5.2)")
    # số người là số nguyên: sổ CSV đọc ra số thực, giữ «1379.0» thì bản thảo in «1379,0 người» (22/12/2026)
    t = {c: int(x) if float(x).is_integer() else x for c, x in ((c, sum(_so(r[c]) for r in th)) for c in cot)}
    n_phieu = int(len(df)) + (so_rut or 0)
    n_hop_le = int(mat_na(ch["dieu_kien_hop_le"]).sum())
    hoan_thanh = t["so_duoc_chon"] - t["so_khong_vao_kham"]

    def tl(k: float, n: float) -> Dict[str, Any]:
        return {"tu": k, "mau": n, "ty_le": k / n if n else None, "ci_95": wilson(k, n)}

    ra: Dict[str, Any] = {
        "so_theo_ma_ket_qua": {"duoc_chon": t["so_duoc_chon"], "khong_vao_buong_kham": t["so_khong_vao_kham"],
                               "khong_du_tieu_chuan": t["so_khong_du_tieu_chuan"], "khong_gap_duoc": t["so_khong_gap"],
                               "duoc_moi": t["so_moi"], "dong_y": t["so_dong_y"], "tu_choi": t["so_tu_choi"],
                               "phieu_nhan_lai": n_phieu, "phieu_hop_le": n_hop_le},
        "ty_le": {"khong_gap_duoc": tl(t["so_khong_gap"], hoan_thanh), "dong_y": tl(t["so_dong_y"], t["so_moi"]),
                  "hoan_thanh_phieu": tl(n_phieu, t["so_dong_y"]), "phieu_hop_le": tl(n_hop_le, n_phieu),
                  "dap_ung_chung": tl(n_hop_le, t["so_moi"] + t["so_khong_gap"])},
        "cong_thuc": {"khong_gap_duoc": "không gặp được ÷ (được chọn − không vào buồng khám)",
                      "dong_y": "đồng ý ÷ được mời", "hoan_thanh_phieu": "phiếu nhận lại ÷ đồng ý",
                      "phieu_hop_le": "phiếu hợp lệ ÷ phiếu nhận lại",
                      "dap_ung_chung": "phiếu hợp lệ ÷ (được mời + không gặp được)"},
    }
    if so_rut is not None:
        ra["so_theo_ma_ket_qua"]["phieu_rut"] = so_rut
        ra["cong_thuc"]["hoan_thanh_phieu"] = "phiếu nhận lại (kể cả phiếu rút sau khi nộp) ÷ đồng ý"
    if t["so_tu_choi"] != len(tc):
        ra["canh_bao"] = [f"tổng so_tu_choi ({t['so_tu_choi']:g}) khác số dòng tu_choi ({len(tc)})"]
    hop_le = df[mat_na(ch["dieu_kien_hop_le"])]
    ra["so_sanh_tu_choi_tham_gia"] = {
        nhan: {"tham_gia": _mo_ta_phan_loai(hop_le[v["mau"]]),
               "tu_choi": _mo_ta_phan_loai(__import__("pandas").Series([r.get(v["so"]) or None for r in tc],
                                                                       dtype=object))}
        for nhan, v in ch["so_sanh"].items()}
    ra["ghi_chu"] = "Chỉ mô tả, không kiểm định (SAP §3)."
    return ra


def phan_bo_diem(df: Any, bien: Sequence[str], san: float, tran: float, nguong: float = 15.0) -> Dict[str, Any]:
    import pandas as pd  # noqa: PLC0415
    from scipy import stats  # noqa: PLC0415

    ra = {}
    for b in bien:
        v = pd.to_numeric(df[b], errors="coerce").dropna()
        n = int(len(v))
        if not n:
            ra[b] = {"n": 0, "thieu": int(len(df))}
            continue
        p_san = float((v == san).mean() * 100)
        p_tran = float((v == tran).mean() * 100)
        ra[b] = {"n": n, "thieu": int(len(df) - n), "tb": float(v.mean()),
                 "dlc": float(v.std(ddof=1)) if n > 1 else None,
                 "trung_vi": float(v.median()), "p25": float(v.quantile(0.25)), "p75": float(v.quantile(0.75)),
                 "do_lech": float(stats.skew(v, bias=False)) if n > 2 else None,
                 "do_nhon_thua": float(stats.kurtosis(v, bias=False)) if n > 3 else None,
                 "pct_san": p_san, "pct_tran": p_tran,
                 "han_che_do_luong": bool(p_san > nguong or p_tran > nguong)}
    return {"san": san, "tran": tran, "nguong_san_tran_pct": nguong, "bien": ra}


def _fisher_ci(r: float, n: int, se: float) -> List[Optional[float]]:
    if n <= 3 or abs(r) >= 1:
        return [None, None]
    z = math.atanh(r)
    return [math.tanh(z - Z * se), math.tanh(z + Z * se)]


#: tỷ lệ lần lặp hỏng tối đa của bootstrap tương quan (mẫu lặp có một biến hằng); vượt ⇒ không báo khoảng tin cậy
TRAN_LAP_HONG = 0.05
KHONG_P_THEO_CUM = ("không báo p: kiểm định tương quan bằng 0 coi các cặp là độc lập, không đúng khi người cùng cụm "
                    "giống nhau")


def _tuong_quan_theo_cum(df: Any, x: str, y: str, cum: str, so_lap: Optional[int], hat_giong: Optional[int],
                         quy_tac_cum: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Tương quan khi các cặp cùng cụm giống nhau: ước lượng như thường, KTC 95% bootstrap bách phân vị lấy lại CẢ cụm
    (Field & Welsh 2007, DOI 10.1111/j.1467-9868.2007.00593.x). Quy tắc ít cụm của SAP chuyển về cấp người bệnh ⇒ lấy
    lại từng người. Dưới 2 cụm hoặc quá 5% lần lặp hỏng ⇒ chỉ báo ước lượng, nói rõ lý do."""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    from scipy import stats  # noqa: PLC0415

    df, cum_dung, nk = ap_quy_tac_cum(df, cum, quy_tac_cum)
    d = df[[x, y]].apply(pd.to_numeric, errors="coerce").dropna()
    if cum_dung:  # người thiếu mã cụm (khi SAP không cho cụm riêng) bị loại, như các mô hình có cụm
        d = d.assign(_cum=df.loc[d.index, cum_dung]).dropna(subset=["_cum"])
    n = int(len(d))
    if n < 4:
        raise TuChoi(f"tương quan cần ≥ 4 cặp đủ dữ liệu (đang có {n})")
    X = d[[x, y]].to_numpy(dtype=float)

    def _hai_he_so(Z: Any) -> Tuple[float, float]:
        with np.errstate(invalid="ignore", divide="ignore"):
            hang = np.column_stack([stats.rankdata(Z[:, 0]), stats.rankdata(Z[:, 1])])
            return float(np.corrcoef(hang.T)[0, 1]), float(np.corrcoef(Z.T)[0, 1])

    rs, rp = _hai_he_so(X)
    lap, hat = int(so_lap or 1000), int(hat_giong or 1)
    ma = pd.factorize(d["_cum"].astype(str))[0] if cum_dung else np.arange(n)
    vi_tri = [np.flatnonzero(ma == g) for g in range(int(ma.max()) + 1)]
    bs: Dict[str, Any] = {"cum": cum_dung, "so_cum": len(vi_tri) if cum_dung else None, "so_lap": lap, "hat_giong": hat}
    can = None
    if cum_dung and (len(vi_tri) < 2 or nk.get("khong_ktc")):
        bs["ly_do_khong_ktc"] = f"dưới 2 cụm có mã ở cột «{cum_dung}» — không ước lượng được độ dao động giữa các cụm"
    else:
        rng = np.random.default_rng(hat)
        mau = np.array([_hai_he_so(X[np.concatenate([vi_tri[g] for g in rng.integers(0, len(vi_tri), len(vi_tri))])])
                        for _ in range(lap)])
        dung = mau[np.isfinite(mau).all(axis=1)]
        bs |= {"dung": int(len(dung)), "hong": int(lap - len(dung))}
        if bs["hong"] > TRAN_LAP_HONG * lap:
            bs["ly_do_khong_ktc"] = (f"{bs['hong']}/{lap} lần lặp không tính được hệ số (một biến gần như hằng) — "
                                     "khoảng tin cậy trên các lần còn lại bị chọn lọc")
        else:
            can = np.percentile(dung, [2.5, 97.5], axis=0)
    cach = "bootstrap bách phân vị, mỗi lần lấy lại " + (f"cả cụm «{cum_dung}»" if cum_dung else "từng người")
    nk["cach_ktc"] = f"khoảng tin cậy {cach}"

    def _dong(khoa: str, he_so: float, i: int) -> Dict[str, Any]:
        return {khoa: he_so, "p": None, "ci_95": None if can is None else [float(can[0, i]), float(can[1, i])],
                "cach_ktc": cach}

    return {"n": n, "spearman": _dong("rho", rs, 0), "pearson": _dong("r", rp, 1), "bootstrap": bs,
            "quy_tac_cum": nk, "khong_p": KHONG_P_THEO_CUM}


def tuong_quan(df: Any, x: str, y: str, cum: Optional[str] = None, so_lap: Optional[int] = None,
               hat_giong: Optional[int] = None, quy_tac_cum: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Spearman và Pearson kèm KTC 95%. Không khai `cum` ⇒ Fisher z và p (các cặp độc lập); khai ⇒ theo cụm."""
    import pandas as pd  # noqa: PLC0415
    from scipy import stats  # noqa: PLC0415

    if cum:
        return _tuong_quan_theo_cum(df, x, y, cum, so_lap, hat_giong, quy_tac_cum)
    d = df[[x, y]].apply(pd.to_numeric, errors="coerce").dropna()
    n = int(len(d))
    if n < 4:
        raise TuChoi(f"tương quan cần ≥ 4 cặp đủ dữ liệu (đang có {n})")
    rs, ps = stats.spearmanr(d[x], d[y])
    rp, pp = stats.pearsonr(d[x], d[y])
    rs, rp = float(rs), float(rp)
    return {"n": n,
            "spearman": {"rho": rs, "p": float(ps), "ci_95": _fisher_ci(rs, n, math.sqrt((1 + rs * rs / 2) / (n - 3))),
                         "cach_ktc": "Fisher z, sai số Bonett–Wright √((1 + ρ²/2)/(n − 3))"},
            "pearson": {"r": rp, "p": float(pp), "ci_95": _fisher_ci(rp, n, 1 / math.sqrt(n - 3)),
                        "cach_ktc": "Fisher z, sai số 1/√(n − 3)"}}


def omega_ba_cau(x: Any) -> Optional[float]:
    """Omega toàn phần của mô hình MỘT nhân tố với ĐÚNG ba câu — mô hình vừa đủ định danh nên có nghiệm đóng trên ma
    trận hiệp phương sai: λ₁² = s₁₂·s₁₃/s₂₃ (hoán vị tương tự), θᵢ = sᵢᵢ − λᵢ²; ω = (Σλ)² / ((Σλ)² + Σθ).
    Hiệp phương sai âm/không hoặc θ âm (trường hợp Heywood) ⇒ None (không bịa số)."""
    import numpy as np  # noqa: PLC0415

    s = np.cov(np.asarray(x, dtype=float), rowvar=False)
    s12, s13, s23 = s[0, 1], s[0, 2], s[1, 2]
    if min(s12, s13, s23) <= 0:
        return None
    lam = np.sqrt([s12 * s13 / s23, s12 * s23 / s13, s13 * s23 / s12])
    theta = np.diag(s) - lam ** 2
    if (theta < 0).any():
        return None
    return float(lam.sum() ** 2 / (lam.sum() ** 2 + theta.sum()))


def tin_cay(df: Any, ch: Dict[str, Any]) -> Dict[str, Any]:
    import kiem_tin_cay_thang_do as KTC  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    from scipy import stats  # noqa: PLC0415

    ma_thieu = [float(m) for m in ch.get("ma_thieu") or []]
    ra: Dict[str, Any] = {"thang": {}, "ma_thieu_coi_la_thieu": ma_thieu}
    for ten, cot in ch["thang"].items():
        sub = df[list(cot)].apply(pd.to_numeric, errors="coerce")
        if ma_thieu:
            sub = sub.mask(sub.isin(ma_thieu))
        kq = KTC.phan_tich_thang(ten, sub, None, None)
        muc = {"n_dung": kq["n_dung"], "n_loai_vi_thieu": kq["n_loai_vi_thieu"], "so_muc": kq["so_muc"],
               "alpha": kq.get("alpha"), "ci_95_feldt": kq.get("alpha_ktc95"),
               "canh_bao": list(kq.get("canh_bao") or [])}
        if len(cot) == 2:
            muc["canh_bao"].append("thang hai câu — α kém ổn định, đọc kèm hệ số Spearman")
        ra["thang"][ten] = muc
    for ten, (a, b) in (ch.get("cap_spearman") or {}).items():
        d = df[[a, b]].apply(pd.to_numeric, errors="coerce")
        if ma_thieu:
            d = d.mask(d.isin(ma_thieu))
        d = d.dropna()
        rho, p = stats.spearmanr(d[a], d[b])
        n = int(len(d))
        ra["thang"].setdefault(ten, {})["spearman"] = {
            "rho": float(rho), "p": float(p), "n": n,
            "ci_95": _fisher_ci(float(rho), n, math.sqrt((1 + float(rho) ** 2 / 2) / (n - 3))) if n > 3 else None}
    so_lap, hat = int(ch.get("so_lap") or 1000), int(ch.get("hat_giong") or 1)
    for ten in ch.get("omega") or []:
        d = df[list(ch["thang"][ten])].apply(pd.to_numeric, errors="coerce")
        if ma_thieu:
            d = d.mask(d.isin(ma_thieu))
        x = d.dropna().to_numpy(dtype=float)
        om = omega_ba_cau(x)
        rng = np.random.default_rng(hat)
        mau = [omega_ba_cau(x[rng.integers(0, len(x), len(x))]) for _ in range(so_lap)]
        mau = [m for m in mau if m is not None]
        ra["thang"].setdefault(ten, {})["omega"] = {
            "omega": om, "n": int(len(x)),
            "ci_95_bootstrap": [float(np.percentile(mau, 2.5)), float(np.percentile(mau, 97.5))] if mau else None,
            "so_lap": so_lap, "so_lap_dung": len(mau), "hat_giong": hat,
            "cach": "mô hình một nhân tố ba câu (nghiệm đóng), KTC bootstrap bách phân vị"}
    return ra


def quy_tac_bien_thua(df: Any, bien: Sequence[str], toi_thieu: int) -> Dict[str, Any]:
    """Quy tắc bỏ biến thưa định trước (SAP C1a §5): biến có một nhóm (mức) dưới `toi_thieu` quan sát trên quần thể
    phân tích bị bỏ khỏi bộ hiệu chỉnh — chỉ dựa trên phân bố của chính biến, không nhìn kết cục."""
    bang, bo = {}, []
    for b in bien:
        gt = [_ma(v) for v in df[b].tolist() if not (v is None or v != v)]
        dem = {m: gt.count(m) for m in sorted(set(gt), key=_khoa_sap)}
        bang[b] = dem
        if len(dem) < 2 or min(dem.values()) < toi_thieu:
            bo.append(b)
    return {"toi_thieu": toi_thieu, "phan_bo": bang, "bo": bo, "giu": [b for b in bien if b not in bo]}


def ap_bien_thua(ch: Dict[str, Any], kq: Dict[str, Any], khoa_cov: str = "covariates",
                 khoa_pl: str = "phan_loai") -> Dict[str, Any]:
    """Bỏ biến thưa khỏi danh sách hiệp biến (và danh sách biến phân loại) của cấu hình/tham số."""
    moi = dict(ch)
    moi[khoa_cov] = [c for c in ch.get(khoa_cov) or [] if c not in kq["bo"]]
    if khoa_pl in ch:
        moi[khoa_pl] = [c for c in ch.get(khoa_pl) or [] if c not in kq["bo"]]
    return moi


def gop_muc_ket_cuc(y: Sequence[Any], nguong: int, giua: Optional[float] = None) -> Dict[str, Any]:
    """Quy tắc gộp mức kết cục thứ tự của SAP C1a §9: mức có < `nguong` quan sát gộp với mức liền kề về phía GIỮA thang
    (mức 1 → 2 → 3); không gộp mức cao nhất; không gộp xuống dưới 3 mức. Xét mức xa giữa nhất trước. Trả ánh xạ."""
    gt = [float(v) for v in y if not (v is None or v != v)]
    muc = sorted(set(gt))
    giua = float(giua) if giua is not None else (muc[0] + muc[-1]) / 2
    nhom = {m: [m] for m in muc}  # đại diện → các mức gốc
    dem = {m: gt.count(m) for m in muc}
    cao_nhat = muc[-1]
    nhat_ky = []
    while len(nhom) > 3:
        ung = [m for m in nhom if m != cao_nhat and dem[m] < nguong and m != giua]
        if not ung:
            break
        m = max(ung, key=lambda u: (abs(u - giua), -u))
        ds = sorted(nhom)
        i = ds.index(m)
        dich = ds[i + 1] if m < giua else ds[i - 1]
        nhom[dich] = sorted(nhom[dich] + nhom.pop(m))
        dem[dich] += dem.pop(m)
        nhat_ky.append(f"gộp mức {_ma(m)} (n < {nguong}) vào {_ma(dich)}")
    anh_xa = {_ma(goc): _ma(dd) for dd, ds in nhom.items() for goc in ds}
    return {"anh_xa": anh_xa, "nhat_ky": nhat_ky, "so_muc_sau": len(nhom),
            "dem_truoc": {_ma(m): gt.count(m) for m in muc}, "dem_sau": {_ma(m): dem[m] for m in sorted(nhom)}}


def nhom_tu_phan_vi(s: Any, so_nhom: int = 4) -> Tuple[Any, List[float]]:
    """Nhóm theo phân vị của giá trị QUAN SÁT (điểm cắt trùng thì gộp); trả (mã 1..k, điểm cắt)."""
    import pandas as pd  # noqa: PLC0415

    v = pd.to_numeric(s, errors="coerce")
    q = sorted(set(float(x) for x in v.quantile([i / so_nhom for i in range(so_nhom + 1)]).tolist()))
    if len(q) < 3:
        raise TuChoi(f"biến «{s.name}» có quá ít giá trị khác nhau để chia nhóm")
    ma = pd.cut(v, bins=q, labels=False, include_lowest=True, duplicates="drop") + 1
    return ma, q


def danh_dau_anh_huong(df: Any, y: str, bien: Sequence[str], phan_loai: Sequence[str]) -> Tuple[Any, float]:
    """Điểm ảnh hưởng theo khoảng cách Cook, ngưỡng 4/n: khớp OLS với đúng bộ biến của mô hình chính, coi kết cục thứ
    bậc là số (độ nhạy ở SAP §5). Trả (cột 0/1 «giữ», ngưỡng)."""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    import run_stats_analysis as RSA  # noqa: PLC0415
    import statsmodels.api as sm  # noqa: PLC0415

    d, bg = RSA.mo_rong_bien_gia(df, [c for c in phan_loai if c in bien])
    cot = RSA.mo_rong_hiep_bien(list(bien), bg)
    X = sm.add_constant(d[cot].astype(float), has_constant="add")
    fit = sm.OLS(pd.to_numeric(d[y], errors="coerce").astype(float), X).fit()
    cook = fit.get_influence().cooks_distance[0]
    nguong = 4 / len(d)
    return pd.Series(np.where(cook > nguong, 0, 1), index=df.index), nguong


def _chuoi_gop(dich: Dict[str, Any], m: str) -> List[str]:
    """Mức `m` rồi các mức nhận kế tiếp theo quy tắc `dich`; quay vòng ⇒ mã cuối trùng một mã đứng trước."""
    chuoi = [m]
    while (d := dich.get(chuoi[-1], dich.get("*"))) is not None and _ma(d) != chuoi[-1]:
        chuoi.append(_ma(d))
        if chuoi[-1] in chuoi[:-1]:
            break
    return chuoi


def anh_xa_gop_muc(s: Any, toi_thieu: int, dich: Dict[str, Any]) -> Tuple[Dict[str, str], List[str]]:
    """({mã gốc: mã sau gộp}, nhật ký) của quy tắc gộp mức thưa (< toi_thieu quan sát) định trước trong SAP (vd học vấn
    1 → 2, 7 → 6; nghề nghiệp «*» → 9). Chỉ đếm phân bố của chính yếu tố, không nhìn kết cục; chỉ gộp mức thực sự thưa.

    26/12/2026 — gộp theo CHUỖI, từ mức ngoài cùng: quy tắc 1 → 2 → 3 thì mức 1 vào 2, mức 2 vẫn thưa thì cả hai vào 3.
    Trước đây hai bước chạy cùng lúc nên người mức 1 nằm lại ở mã 2, một mức vẫn thưa mang nhãn của mức khác. Mức còn
    thưa mà quy tắc không nêu mức nhận thì ghi rõ vào nhật ký."""
    gt = [_ma(v) for v in s.tolist() if not (v is None or v != v)]
    dem = {m: gt.count(m) for m in set(gt)}
    chuoi = {m: _chuoi_gop(dich, m) for m in dem}
    chuoi |= {m: _chuoi_gop(dich, m) for c in list(chuoi.values()) for m in c}
    con: Dict[str, List[str]] = {}
    nhat_ky, thua = [], []
    for m in sorted(chuoi, key=lambda m: (-len(chuoi[m]), _khoa_sap(m))):
        n = dem.get(m, 0)
        if not 0 < n < toi_thieu:
            continue
        if len(chuoi[m]) < 2:
            thua.append(f"mức {m} còn n = {n} < {toi_thieu}, quy tắc không nêu mức nhận")
            continue
        d, gom = chuoi[m][1], con.pop(m, [])
        dem[d], dem[m] = dem.get(d, 0) + n, 0
        con.setdefault(d, []).extend([*gom, m])
        nhat_ky.append(f"gộp mức {m} (n = {n} < {toi_thieu}"
                       + (f", đã gồm mức {', '.join(gom)}" if gom else "") + f") vào {d}")
    return {g: d for d, ds in con.items() for g in ds}, nhat_ky + thua


def gop_muc_thua_yeu_to(s: Any, toi_thieu: int, dich: Dict[str, Any]) -> Tuple[Any, List[str]]:
    """Một yếu tố sau khi gộp mức thưa theo `anh_xa_gop_muc`, kèm nhật ký."""
    anh, nhat_ky = anh_xa_gop_muc(s, toi_thieu, dich)
    return _doi_ma(s, anh), nhat_ky


def _doi_ma(s: Any, anh: Dict[str, str]) -> Any:
    return s.map(lambda v: v if (v is None or v != v) else float(anh.get(_ma(v), _ma(v))))


def ap_gop_muc_thua(df: Any, ch: Dict[str, Any]) -> Tuple[Any, Dict[str, Any], Dict[str, List[str]]]:
    """Áp `gop_muc_thua` cho mọi yếu tố khai trong cấu hình: (df, cấu hình, nhật ký). Nhóm tham chiếu đã khai mà bị gộp
    thì mức nhận nó làm tham chiếu, ghi vào nhật ký — người của nhóm tham chiếu vẫn nằm trọn trong nhóm đó."""
    nk: Dict[str, List[str]] = {}
    tc = dict(ch.get("tham_chieu") or {})
    for b, q in (ch.get("gop_muc_thua") or {}).items():
        if b not in df.columns:
            continue
        anh, nk[b] = anh_xa_gop_muc(df[b], q["toi_thieu"], q["dich"])
        df = df.assign(**{b: _doi_ma(df[b], anh)})
        if b in tc and _ma(tc[b]) in anh:
            nk[b].append(f"nhóm tham chiếu là mức {anh[_ma(tc[b])]} (đã nhận mức {_ma(tc[b])})")
            tc[b] = int(float(anh[_ma(tc[b])]))
    return df, (dict(ch, tham_chieu=tc) if tc else ch), nk


def poisson_chia_nhom(df: Any, ch: Dict[str, Any], df_chon: Any = None) -> Dict[str, Any]:
    """Poisson log + sai số vững (run_stats_analysis.poisson_pr_model — theo cụm khi khai `cum`, không thì HC0): mô hình
    tuyến tính và mô hình biến liên tục chia theo tứ phân vị, trên CÙNG tập ca đầy đủ. `df_chon`: quần thể dùng để CHỌN
    mô hình khi quy tắc khai `chon_tren` (vắng ⇒ chính `df`)."""
    import pandas as pd  # noqa: PLC0415
    import run_stats_analysis as RSA  # noqa: PLC0415

    g, cov = ch["group"], list(ch["covariates"])
    pl = list(ch.get("hiep_bien_phan_loai") or [])
    cum, nk_cum = None, None
    if ch.get("cum"):  # 22/12/2026: cùng cụm và cùng quy tắc ít cụm với mô hình chính (SAP BTM §5 «Áp như nhau»)
        df, cum, nk_cum = ap_quy_tac_cum(df, ch["cum"], ch.get("quy_tac_cum"))
    nk_epv = None
    if ch.get("quy_tac_epv"):  # cùng bộ biến mô hình MT3 đã chọn theo quy tắc EPV (đếm trên mô hình tuyến tính)
        ts, nk_epv = quy_tac_epv(df if df_chon is None else df_chon, {
            "outcome": ch["outcome"], "group": g, "covariates": cov, "hiep_bien_phan_loai": pl}, ch["quy_tac_epv"], df,
            ca_du=True)
        if nk_epv.get("khong_chay"):
            return {"khong_chay": nk_epv["khong_chay"], "quy_tac_epv": nk_epv, "quy_tac_cum": nk_cum}
        cov, pl = list(ts["covariates"]), list(ts.get("hiep_bien_phan_loai") or [])
    chia_nhom = [b for b in ch["chia_nhom"] if b in (g, *cov)]
    if not chia_nhom:
        return {"khong_chay": {"ma": "khong_ap_dung", "ly_do": "mô hình được chọn không còn biến liên tục nào để chia "
                               "nhóm: " + ", ".join(ch["chia_nhom"])}, "quy_tac_epv": nk_epv, "quy_tac_cum": nk_cum}
    dem_co_ma = la_quy_tac_moi_so_cum(ch.get("quy_tac_cum"))
    cot = [ch["outcome"], g, *cov]
    d = df[cot].apply(pd.to_numeric, errors="coerce").dropna().copy()
    if cum:  # mã cụm là chữ (vd BS-01) — không ép số; người thiếu mã (khi SAP không cho cụm riêng) bị loại
        d = d.assign(**{cum: df.loc[d.index, cum]}).dropna(subset=[cum])
    if ch.get("don_vi_phoi_nhiem"):
        d = RSA.ap_don_vi_phoi_nhiem(d, g, ch["don_vi_phoi_nhiem"])
    d_tt, bg = RSA.mo_rong_bien_gia(d, pl)
    tuyen_tinh = RSA.poisson_pr_model(d_tt, ch["outcome"], g, cov, bg, cum, dem_cum_co_ma=dem_co_ma)
    so_nhom = int(ch.get("so_nhom") or 4)
    diem_cat, thay = {}, {}
    d2 = d.copy()
    for b in chia_nhom:
        goc = df.loc[d.index, b]
        ma, q = nhom_tu_phan_vi(pd.to_numeric(goc, errors="coerce").rename(b), so_nhom)
        ten = f"{b}_q"
        d2[ten] = ma.astype(float)
        diem_cat[b] = q
        thay[b] = ten
    g2 = thay.get(g, g)
    cov2 = [thay.get(c, c) for c in cov]
    pl2 = list(dict.fromkeys(pl + list(thay.values())))
    d2, bg2 = RSA.mo_rong_bien_gia(d2, pl2)
    chia = RSA.poisson_pr_model(d2, ch["outcome"], g2, cov2, bg2, cum, dem_cum_co_ma=dem_co_ma)
    danh_dau_chi_mo_ta(nk_cum, tuyen_tinh, chia)
    return {"n_ca_du": int(len(d)), "so_nhom": so_nhom, "diem_cat": diem_cat, "tuyen_tinh": tuyen_tinh,
            "chia_nhom": chia, "quy_tac_epv": nk_epv, "quy_tac_cum": nk_cum,
            "ghi_chu": "Hai mô hình trên CÙNG tập ca đầy đủ (complete case, như ĐN8); nhóm thấp nhất là tham chiếu."}


def he_so_phong_dai_phuong_sai(df: Any, bien: Sequence[str], phan_loai: Sequence[str]) -> Dict[str, Any]:
    """VIF từng cột của ma trận dự báo (biến phân loại ⇒ biến giả, như mô hình), trên tập ca đầy đủ; VIF > 5 gắn cờ
    (ngưỡng báo cáo của SAP BTM §5). Biến phân loại báo thêm GVIF^(1/(2·bậc tự do)) — Fox & Monette 1992."""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    import run_stats_analysis as RSA  # noqa: PLC0415
    from statsmodels.stats.outliers_influence import variance_inflation_factor  # noqa: PLC0415

    d = df[list(bien)].apply(pd.to_numeric, errors="coerce").dropna()
    d, bg = RSA.mo_rong_bien_gia(d, [c for c in phan_loai if c in bien])
    cot = RSA.mo_rong_hiep_bien(list(bien), bg)
    X = np.column_stack([np.ones(len(d)), d[cot].astype(float).to_numpy()])
    vif = {c: float(variance_inflation_factor(X, i + 1)) for i, c in enumerate(cot)}
    R = np.corrcoef(d[cot].astype(float).to_numpy(), rowvar=False)
    gvif = {}
    for b, info in bg.items():
        i = [cot.index(t) for t in info["ten"]]
        j = [k for k in range(len(cot)) if k not in i]
        g = np.linalg.det(R[np.ix_(i, i)]) * np.linalg.det(R[np.ix_(j, j)]) / np.linalg.det(R)
        gvif[b] = {"gvif": float(g), "gvif_chuan_hoa": float(g ** (1 / (2 * len(i))))}
    return {"n": int(len(d)), "vif": vif, "vif_tren_5": sorted(c for c, v in vif.items() if v > 5), "gvif": gvif}


def mo_hinh_duoc_chan_doan(df: Any, ch: Dict[str, Any], nen: Any = None) -> Tuple[
        Dict[str, Any], Dict[str, Any], Optional[Dict[str, str]]]:
    """Bộ biến của mô hình ĐÃ CHẠY mà phép chẩn đoán nói tới: áp quy tắc EPV rồi quy tắc bỏ biến thưa, cùng thứ tự với
    `chay_sap_g6`. `nen`: quần thể chọn mô hình khi quy tắc EPV khai `chon_tren`. Trả (cấu hình đã thu gọn, nhật ký ghi
    vào kết quả, lý do không chạy hoặc None).

    27/12/2026 (chạy thử trọn khâu phân tích): mô hình chính bỏ một biến quá thưa mà VIF và Box–Tidwell vẫn tính trên bộ
    biến khai ban đầu, tức là chẩn đoán một mô hình không ai trình bày."""
    ch, nk = dict(ch), {}
    epv, thua = ch.pop("quy_tac_epv", None), ch.pop("bien_thua", None)
    if epv:
        bien = list(ch["bien"])
        ts, nk["quy_tac_epv"] = quy_tac_epv(df if nen is None else nen, {
            "outcome": ch["outcome"], "group": bien[0], "covariates": bien[1:],
            "hiep_bien_phan_loai": list(ch.get("phan_loai") or [])}, epv, df)
        if dung := nk["quy_tac_epv"].get("khong_chay"):
            return ch, nk, dung
        ch |= {"bien": [ts["group"], *ts["covariates"]], "phan_loai": list(ts.get("hiep_bien_phan_loai") or [])}
    if thua:
        bt = quy_tac_bien_thua(df, thua["bien"], thua["toi_thieu"])
        nk["tien_xu_ly"] = {"bien_thua": bt}
        ch = ap_bien_thua(ch, bt, khoa_cov="bien")
    if ch.get("lien_tuc"):
        ch["lien_tuc"] = [b for b in ch["lien_tuc"] if b in ch["bien"]]
    return ch, nk, None


def chan_doan_mo_hinh(df: Any, loai: str, ch: Dict[str, Any], nen: Any = None) -> Dict[str, Any]:
    """VIF hoặc chẩn đoán logistic trên đúng bộ biến của mô hình đã chạy, kèm nhật ký các quy tắc đã áp."""
    gon, nk, dung = mo_hinh_duoc_chan_doan(df, ch, nen)
    kq = ({"khong_chay": dung} if dung else he_so_phong_dai_phuong_sai(df, gon["bien"], gon.get("phan_loai") or [])
          if loai == "vif" else chan_doan_logistic(df, gon))
    return {**kq, **nk}


def khop_logistic_chan_doan(df: Any, ch: Dict[str, Any]) -> Dict[str, Any]:
    """Mô hình logistic của phép chẩn đoán, trên tập ca đầy đủ: kết cục, ma trận, xác suất dự báo và hàm khớp lại khi
    thêm cột. Hình hiệu chuẩn (`hinh_g6`) gọi lại hàm này nên vẽ đúng các xác suất đã chấm ở bảng."""
    import dau_vao_mo_hinh as DV  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    import run_stats_analysis as RSA  # noqa: PLC0415
    import statsmodels.api as sm  # noqa: PLC0415

    yk, bien, q = ch["outcome"], list(ch["bien"]), ch.get("quy_tac_cum")
    cum, nk, ma = None, None, None
    if ch.get("cum"):
        df, cum, nk = ap_quy_tac_cum(df, ch["cum"], q)
    DV.kiem_01(df[yk], yk, "chẩn đoán mô hình logistic — kết cục")
    d = df[[yk, *bien]].apply(pd.to_numeric, errors="coerce").dropna()
    if cum:  # người thiếu mã cụm (khi SAP không cho cụm riêng) bị loại, như chính mô hình logistic
        ma = df.loc[d.index, cum].dropna().astype(str)
        d = d.loc[ma.index]
    d2, bg = RSA.mo_rong_bien_gia(d, [b for b in ch.get("phan_loai") or [] if b in bien])
    X, y = d2[RSA.mo_rong_hiep_bien(bien, bg)].astype(float), d2[yk].astype(float)
    if y.nunique() < 2:
        raise RuntimeError(f"kết cục «{yk}» chỉ có một giá trị trên {len(y)} người đủ dữ liệu")
    if loi := DV.loi_thieu_hang(X):
        raise RuntimeError(loi)
    g = g_ps = None
    if cum:
        g = g_ps = int(ma.nunique())
        if la_quy_tac_moi_so_cum(q):
            g, g_ps = RSA.so_cum_co_ma(ma)
    kieu = ({"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(ma)[0]}} if cum and g_ps >= 2 else
            {"cov_type": "HC0"} if nk else {})  # quy tắc ít cụm chuyển về cấp người bệnh ⇒ sai số vững

    def khop(Xm: Any) -> Tuple[Any, List[str]]:
        m, canh = RSA._chay_fit_bat_canh_bao(
            lambda: sm.Logit(y, sm.add_constant(Xm, has_constant="add")).fit(disp=False, maxiter=200, **kieu))
        ly_do = RSA._ly_do_tu_canh_bao(canh)
        if not m.mle_retvals.get("converged", True):
            ly_do.append("không hội tụ")
        ktc = m.conf_int()
        for v in m.params.index:
            ly_do += RSA._ly_do_tu_uoc_luong(str(v), m.params[v], m.bse[v], ktc.loc[v, 0], ktc.loc[v, 1],
                                             kiem_do_lon=(v != "const"))
        return m, ly_do

    def p_wald(m: Any, ten: str) -> Optional[float]:
        """p hai phía của một hệ số: t(G − 1) khi sai số theo cụm (cùng quy ước mô hình chính), chuẩn khi không."""
        from scipy import stats  # noqa: PLC0415

        if cum and g < 2:
            return None
        se = float(m.bse[ten])
        if cum:
            se *= math.sqrt(RSA.he_so_phuong_sai_cum(g, g_ps))
            return float(2 * stats.t.sf(abs(float(m.params[ten]) / se), g - 1))
        return float(2 * stats.norm.sf(abs(float(m.params[ten]) / se)))

    return {"d": d, "X": X, "y": y, "khop": khop, "p_wald": p_wald, "so_cum": g, "quy_tac_cum": nk}


def chan_doan_logistic(df: Any, ch: Dict[str, Any]) -> Dict[str, Any]:
    """Chẩn đoán một mô hình logistic hai mức ĐÃ ĐỊNH TRƯỚC (26/12/2026: SAP hứa Box–Tidwell và hiệu chuẩn mà không loại
    phân tích nào của G6 chạy được):
      • quan hệ tuyến tính với logit — Box & Tidwell 1962 (DOI 10.1080/00401706.1962.10490038): lần lượt từng biến liên
        tục, thêm X·ln X vào mô hình rồi kiểm hệ số ấy bằng 0; biến có trị 0 thì cộng 1 trước khi lấy logarit;
      • hiệu chuẩn trên CHÍNH mẫu phân tích — các nhóm theo xác suất dự báo và độ lệch so với đường lowess. Độ dốc và
        chệch hiệu chuẩn không báo: trên mẫu dựng mô hình hai số đó luôn là 1 và 0.
    Chỉ để BÁO CÁO: không bỏ biến, không đổi dạng biến, không chọn mô hình theo kết quả. `nguong_epv` (tuỳ chọn): dưới
    ngưỡng thì mô hình logistic thường không được dùng nên không có mô hình để chẩn đoán."""
    import bieu_do_chan_doan as CD  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415

    mh = khop_logistic_chan_doan(df, ch)
    d, X, y = mh["d"], mh["X"], mh["y"]
    it, k = int(min(y.sum(), len(y) - y.sum())), X.shape[1]
    ra: Dict[str, Any] = {"n": int(len(y)), "so_bien_co": int(y.sum()), "so_it_hon": it, "so_tham_so": k,
                          "so_cum": mh["so_cum"], "quy_tac_cum": mh["quy_tac_cum"], "canh_bao": []}
    if ch.get("nguong_epv") and it < float(ch["nguong_epv"]) * k:
        return {"khong_chay": {"ma": "khong_ap_dung", "ly_do": (
            f"nhóm kết cục ít người hơn có {it} người cho {k} tham số, dưới {float(ch['nguong_epv']):g} người mỗi tham "
            "số — hồi quy logistic thường không được dùng, nên không có mô hình để chẩn đoán")}, **ra}
    goc, ly_do = mh["khop"](X)
    if ly_do:
        raise RuntimeError("mô hình logistic không ước lượng được: " + "; ".join(dict.fromkeys(ly_do)))
    if it < 10 * k:
        ra["canh_bao"].append(f"nhóm kết cục ít người hơn có {it} người cho {k} tham số (dưới 10 người mỗi tham số) — "
                              "các phép chẩn đoán kém tin cậy")
    pl = ch.get("phan_loai") or []
    dong = []
    for b in ch["lien_tuc"] if ch.get("lien_tuc") is not None else [
            b for b in ch["bien"] if b not in pl and d[b].nunique() > 2]:
        x = d[b].astype(float)
        if x.min() < 0 or x.nunique() < 3:
            dong.append({"bien": b, "khong_tinh": "có trị âm" if x.min() < 0 else "dưới ba trị khác nhau"})
            continue
        cong = 1 if x.min() == 0 else 0
        u = (x + cong) / float((x + cong).mean())  # chia cho trung bình: p không đổi, ma trận bớt cộng tuyến
        m, ly_do = mh["khop"](X.assign(_x_ln_x=u * np.log(u)))
        dong.append({"bien": b, "cong_them": cong} | (
            {"khong_tinh": "mô hình thêm thành phần X·ln X không ước lượng được"} if ly_do else
            {"p": mh["p_wald"](m, "_x_ln_x")}))
    if not dong:
        ra["canh_bao"].append("mô hình không có biến liên tục nào để kiểm quan hệ tuyến tính với logit")
    h = CD.hieu_chuan(y.to_numpy(), goc.predict().astype(float), int(ch.get("so_nhom") or 10))
    ra["tuyen_tinh"] = dong
    ra["hieu_chuan"] = {"so_nhom": len(h["nhom"]), "lech_trung_binh": h["eavg"], "lech_p90": h["e90"],
                        "lech_lon_nhat": h["emax"],
                        "nhom": [{"n": x["n"], "du_bao": x["du_bao_tb"], "quan_sat": x["quan_sat"]} for x in h["nhom"]]}
    ra["chi_bao_cao"] = "chỉ báo cáo: không bỏ biến, không đổi dạng biến, không chọn mô hình theo kết quả này"
    return ra


def ty_le_theo_muc(df: Any, bien: Sequence[str], ket_cuc: str) -> Dict[str, Any]:
    """Số và tỷ lệ kết cục (0/1) theo TỪNG mức của mỗi biến (STROBE 16c — mức tuyệt đối đi kèm PR)."""
    import pandas as pd  # noqa: PLC0415

    y = pd.to_numeric(df[ket_cuc], errors="coerce")
    ra = {}
    for b in bien:
        muc = []
        gt = df[b]
        for m in sorted({_ma(v) for v in gt.tolist() if not (v is None or v != v)}, key=_khoa_sap):
            o = gt.map(lambda v, _m=m: not (v is None or v != v) and _ma(v) == _m) & y.notna()
            N, n = int(o.sum()), int((y[o] == 1).sum())
            muc.append({"muc": m, "n": n, "N": N, "ty_le": n / N if N else None, "ci_95": wilson(n, N)})
        ra[b] = muc
    return {"ket_cuc": ket_cuc, "bien": ra}


def _kappa(a: Sequence[Any], b: Sequence[Any]) -> Optional[float]:
    n = len(a)
    if not n:
        return None
    muc = sorted(set(a) | set(b), key=lambda v: _khoa_sap(_ma(v)))
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pe = sum((list(a).count(m) / n) * (list(b).count(m) / n) for m in muc)
    return None if pe >= 1 else (po - pe) / (1 - pe)


def truong_nhap_tay(d: Path, study: str, cot: Sequence[str]) -> Tuple[List[str], Dict[str, Dict[str, Any]]]:
    """(trường nhập tay một lần, trường nhập tay của form lặp {tên: {"ngay": [cột ngày từng ô], "o": [cột từng ô]}})
    trong các cột chung của hai bản trích. SAP báo đồng thuận «mọi trường nhập tay»: cột máy tính (calc, biến phái sinh)
    chỉ lặp lại chỗ lệch của trường gốc nên không vào bảng. Không đọc được từ điển ⇒ giữ mọi cột."""
    import bien_phai_sinh as BPS  # noqa: PLC0415

    try:
        dm = BPS.doc_danh_muc_tu_dien(d, study)
        may = set(dm.calc) | {b.ten for b in BPS.doc_dac_ta(d)}
    except (BPS.KhongDoDuoc, BPS.LoiCongThuc, OSError):
        return list(cot), {}
    co, lap, cua_lap = set(cot), {}, set()
    for nhom, x in dm.nhom_lap.items():
        o = {t: [BPS.ten_rong(nhom, k, t) for k in range(1, x.so_o + 1)] for t in dm.cot_dai.get(nhom, [])}
        cua_lap |= {c for ds in o.values() for c in ds}
        ngay = o.get(x.truong_ngay) or []
        for t, ds in o.items():
            giu = [(n, c) for n, c in zip(ngay, ds) if n in co and c in co]
            if giu:
                lap[t] = {"ngay": [n for n, _ in giu], "o": [c for _, c in giu]}
    return [c for c in cot if c not in may and c not in cua_lap], lap


def dong_thuan(da: Any, db: Any, ch: Dict[str, Any], mat_na_a: Optional[Callable[[str], Any]] = None,
               nhap: Optional[Tuple[List[str], Dict[str, Dict[str, Any]]]] = None) -> Dict[str, Any]:
    """Độ tin cậy giữa hai người trích (SAP BTM §3, Bảng S1) trên hai bản dữ liệu ghép theo khoá: (i) đồng thuận
    tuyệt đối từng trường nhập tay + KTC Wilson (ô trống cả hai = đồng thuận, số hồ sơ cùng trống báo kèm); trường
    của form lặp: hồ sơ khớp khi hai bản có cùng các ngày và cùng giá trị ở mọi lần; (ii) biến phân loại chính: kappa
    Cohen + KTC bootstrap bách phân vị, đồng thuận dương/âm, chỉ số tỷ lệ hiện mắc/chỉ số lệch (biến 0/1); (iii) biến
    đếm: ICC(2,1) + KTC, chênh trung bình và giới hạn đồng thuận 95 %. Không kiểm định giả thuyết. `nhap` = kết quả
    của `truong_nhap_tay`; vắng ⇒ mọi cột chung là trường nhập tay một lần."""
    import kiem_tin_cay_thang_do as KTC  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    k = ch["khoa"]
    ghep_tat_ca = da.merge(db, on=k, suffixes=("__a", "__b"))
    ghep = ghep_tat_ca
    if ch.get("dieu_kien_a") and mat_na_a is not None:  # phân tích chính chỉ trên hồ sơ đủ tiêu chuẩn (theo bản A)
        ghep = ghep_tat_ca[ghep_tat_ca[k].isin(set(da.loc[mat_na_a(ch["dieu_kien_a"]), k].tolist()))]
    if not len(ghep):
        raise KhongDoDuoc("hai bản không có bản ghi chung theo khoá")
    bo = set(ch.get("bo_cot") or []) | {k}
    mot_lan, form_lap = nhap if nhap is not None else ([c for c in da.columns if c in db.columns], {})
    chung = [c for c in mot_lan if c not in bo]

    def chuan(v: Any) -> Any:
        if v is None or (isinstance(v, float) and v != v) or (isinstance(v, str) and not v.strip()):
            return None
        try:
            return round(float(str(v).replace(",", ".")), 9)
        except ValueError:
            return str(v).strip()

    def dem_khop(bang: Any, c: str) -> Dict[str, int]:
        """Số hồ sơ hai bản khớp nhau ở một trường và số hồ sơ cả hai cùng để trống. Chuẩn hoá từng ô bằng vòng lặp,
        KHÔNG qua `Series.map`: pandas đổi None trong cột số thành NaN, NaN khác chính nó, nên hai ô cùng trống từng bị
        đếm là lệch (27/12/2026: trường hầu như không hồ sơ nào có số liệu ra «khớp 1/39, 2,6%»)."""
        return _dem([(chuan(x), chuan(y)) for x, y in zip(bang[f"{c}__a"], bang[f"{c}__b"])])

    def _dem(cap: List[tuple]) -> Dict[str, int]:
        return {"dong_thuan": sum(x == y for x, y in cap), "n": len(cap),
                "cung_trong": sum(x is None and y is None for x, y in cap)}

    def cac_lan(dong: Any, m: Dict[str, Any], ban: str) -> Any:
        """Mọi lần đo của một hồ sơ ở một bản: danh sách (ngày, giá trị) xếp theo ngày; không lần nào ⇒ None. So theo
        ngày, không theo thứ tự ô: thiếu một lần ở giữa làm mọi ô sau lệch chỗ."""
        ds = [(chuan(dong[f"{n}__{ban}"]), chuan(dong[f"{o}__{ban}"])) for n, o in zip(m["ngay"], m["o"])]
        return sorted((x for x in ds if x != (None, None)), key=lambda x: (str(x[0]), str(x[1]))) or None

    dem_truong = {c: dem_khop(ghep, c) for c in chung}
    hang = ghep.to_dict("records") if form_lap else []
    for c, m in form_lap.items():
        if c not in bo:
            dem_truong[c] = {**_dem([(cac_lan(h, m, "a"), cac_lan(h, m, "b")) for h in hang]), "form_lap": True}
    truong = {c: {**x, "ty_le": x["dong_thuan"] / x["n"], "ci_95": wilson(x["dong_thuan"], x["n"])}
              for c, x in dem_truong.items()}
    khop_het = [c for c, x in truong.items() if x["dong_thuan"] == x["n"] > x["cung_trong"]]
    khac_don_vi = {c: x["n"] - x["dong_thuan"] for c, x in truong.items() if c.endswith("_don_vi") and x["ty_le"] < 1}
    rng = np.random.default_rng(int(ch.get("hat_giong") or 1))
    so_lap = int(ch.get("so_lap") or 2000)
    pl = {}
    for c in ch["bien_phan_loai"]:
        if f"{c}__a" not in ghep:
            pl[c] = {"loi": "không có ở cả hai bản"}
            continue
        cap = [(chuan(x), chuan(y)) for x, y in zip(ghep[f"{c}__a"], ghep[f"{c}__b"])]
        cap = [(x, y) for x, y in cap if x is not None and y is not None]
        a, b = [x for x, _ in cap], [y for _, y in cap]
        n = len(cap)
        po = sum(1 for x, y in cap if x == y) / n if n else None
        kq: Dict[str, Any] = {"n": n, "dong_thuan": po, "ci_95_dong_thuan": wilson(po * n, n) if n else None}
        kap = _kappa(a, b)
        kq["kappa"] = kap
        if kap is None:
            kq["ghi_chu"] = "kappa không xác định (cả hai người cùng một giá trị ở mọi hồ sơ) — chỉ báo đồng thuận"
        else:
            mau = []
            for _ in range(so_lap):
                idx = rng.integers(0, n, n)
                v = _kappa([a[i] for i in idx], [b[i] for i in idx])
                if v is not None:
                    mau.append(v)
            kq["ci_95_kappa_bootstrap"] = [float(np.percentile(mau, 2.5)), float(np.percentile(mau, 97.5))] \
                if mau else None
        if set(a) | set(b) <= {0.0, 1.0}:
            a11 = sum(1 for x, y in cap if x == 1 and y == 1)
            a00 = sum(1 for x, y in cap if x == 0 and y == 0)
            b10 = sum(1 for x, y in cap if x == 1 and y == 0)
            c01 = sum(1 for x, y in cap if x == 0 and y == 1)
            kq |= {"dong_thuan_duong": 2 * a11 / (2 * a11 + b10 + c01) if (2 * a11 + b10 + c01) else None,
                   "dong_thuan_am": 2 * a00 / (2 * a00 + b10 + c01) if (2 * a00 + b10 + c01) else None,
                   "chi_so_ty_le_hien_mac": abs(a11 - a00) / n if n else None,
                   "chi_so_lech": abs(b10 - c01) / n if n else None}
        pl[c] = kq
    dem = {}
    for c in ch["bien_dem"]:
        if f"{c}__a" not in ghep:
            dem[c] = {"loi": "không có ở cả hai bản"}
            continue
        y = ghep[[f"{c}__a", f"{c}__b"]].apply(pd.to_numeric, errors="coerce").dropna().to_numpy(dtype=float)
        if len(y) < 2:
            dem[c] = {"n": int(len(y)), "loi": "dưới 2 cặp"}
            continue
        icc = KTC.icc_2_1(y)
        hieu = y[:, 1] - y[:, 0]
        tb, dlc = float(hieu.mean()), float(hieu.std(ddof=1))
        # hai lần trích trùng nhau hoàn toàn ⇒ KTC của ICC không xác định (NaN) — ghi null, NaN không phải JSON chuẩn
        ktc = [float(x) if x is not None and math.isfinite(x) else None for x in icc["ktc95"]]
        dem[c] = {"n": int(len(y)), "icc_2_1": icc["icc"], "ci_95_icc": ktc, "chenh_trung_binh": tb,
                  "gioi_han_dong_thuan_95": [tb - Z * dlc, tb + Z * dlc]}
    ra = {"n_cap": int(len(ghep)), "truong": truong, "bien_phan_loai": pl, "bien_dem": dem,
          "tom_truong": {"so_truong": len(truong), "co_lech": sum(x["ty_le"] < 1 for x in truong.values()),
                         "khop_het": len(khop_het), "ty_le_khop_het": 1.0,
                         "ci_95_khop_het": wilson(len(ghep), len(ghep)),
                         "trong_het": sum(x["cung_trong"] == x["n"] for x in truong.values()),
                         "khac_don_vi": khac_don_vi},
          "kappa_bootstrap": {"so_lap": so_lap, "hat_giong": int(ch.get("hat_giong") or 1)},
          "ghi_chu": "Chỉ số chất lượng dữ liệu, không kiểm định giả thuyết (GRRAS)."}
    if ch.get("nhom_phu") and mat_na_a is not None:
        g = ch["nhom_phu"]
        chon = set(da.loc[mat_na_a(g["dieu_kien_a"]), k].tolist())
        sub = ghep_tat_ca[ghep_tat_ca[k].isin(chon)]
        ra["nhom_phu"] = {"nhan": g["nhan"], "n": int(len(sub)), "bien": {
            c: {t: v for t, v in dem_khop(sub, c).items() if t != "cung_trong"}
            for c in g["bien"] if f"{c}__a" in sub}}
    return ra


def _hieu_ung_bootstrap(fn: Callable[[Any], float], d: Any, so_lap: int, hat: int) -> Optional[List[float]]:
    import numpy as np  # noqa: PLC0415

    rng = np.random.default_rng(hat)
    mau = []
    for _ in range(so_lap):
        try:
            v = fn(d.iloc[rng.integers(0, len(d), len(d))])
        except (ValueError, ZeroDivisionError):
            continue
        if v == v:
            mau.append(v)
    return [float(np.percentile(mau, 2.5)), float(np.percentile(mau, 97.5))] if mau else None


def muc_xep(s: Any, tham_chieu: Optional[int] = None, ten: str = "") -> List[Any]:
    """Các mức có mặt theo mã tăng dần, nhóm tham chiếu đã khai đứng đầu."""
    muc = sorted(s.unique())
    if tham_chieu is None or len(muc) < 2:
        return muc
    ma_tham_chieu(s, tham_chieu, ten)
    return sorted(muc, key=lambda m: (m != tham_chieu, m))


def _cor_tho(df: Any, yk: str, f: str, phan_loai: bool, ch: Dict[str, Any]) -> Dict[str, Any]:
    """Mối liên quan THÔ của một yếu tố với kết cục thứ tự (khung Bảng 3.3): tỷ số chênh chung của hồi quy logistic thứ
    tự một yếu tố (run_stats_analysis.ordinal_model; biến phân loại ⇒ từng mức so với nhóm tham chiếu; liên tục ⇒ mỗi
    `don_vi`), sai số chuẩn theo cụm nếu khai `cum`; kèm số và tỷ lệ hài lòng (kết cục ≥ ngưỡng) theo từng mức."""
    import pandas as pd  # noqa: PLC0415
    import run_stats_analysis as RSA  # noqa: PLC0415

    cum = ch.get("cum")
    cot = [yk, f] + ([cum] if cum else [])
    d = df[cot].copy()
    d[[yk, f]] = d[[yk, f]].apply(pd.to_numeric, errors="coerce")
    # 23/12/2026: số và tỷ lệ mô tả đếm trên MỌI người có kết cục và yếu tố (cùng n với bảng theo mức); chỉ mô hình cần
    # mã cụm — trước đây phiếu thiếu mã cụm rơi khỏi cả tỷ lệ mô tả, hai cột cạnh nhau lệch mẫu số
    d = d.dropna(subset=[yk, f])
    ra: Dict[str, Any] = {}
    if ch.get("nguong_hai_long") is not None and phan_loai:
        ra["hai_long_theo_muc"] = {}
        for m in muc_xep(d[f], (ch.get("tham_chieu") or {}).get(f)):
            g = d.loc[d[f] == m, yk]
            k = int((g >= ch["nguong_hai_long"]).sum())
            ra["hai_long_theo_muc"][_ma(m)] = {"n": k, "N": int(len(g)), "ty_le": k / len(g) if len(g) else None}
    n_day = len(d)
    d = d.dropna()
    if len(d) < n_day:
        ra["cor_tho_loai_thieu_ma_cum"] = n_day - len(d)
    dv = float((ch.get("don_vi") or {}).get(f, 1))
    ten_goc: Dict[str, str] = {}
    if phan_loai:
        tc = (ch.get("tham_chieu") or {}).get(f)
        if tc is not None and ma_tham_chieu(d[f], tc, f) != d[f].min():
            # biến giả của Python lấy mã nhỏ nhất làm tham chiếu và chỉ nhận mã ≥ 0: nhóm tham chiếu ⇒ 0, mã khác ⇒ +1
            ten_goc = {f"{f}_{int(m) + 1}": f"{f}_{int(m)}" for m in d[f].unique() if m != tc}
            d = d.assign(**{f: (d[f] + 1).where(d[f] != tc, 0)})
        d2, bg = RSA.mo_rong_bien_gia(d, [f])
        ten = bg[f]["ten"]
        kq = RSA.ordinal_model(d2, yk, ten[0], ten[1:], cluster_col=cum)
    else:
        d2 = d.assign(**{f: d[f] / dv})
        ten = [f]
        kq = RSA.ordinal_model(d2, yk, f, [], cluster_col=cum)
    if kq.get("error"):
        return ra | {"cor_tho": {"loi": kq["error"]}}
    ra["cor_tho"] = {ten_goc.get(v, v): {"uoc_luong": r["OR_adj"], "ci_95": r["CI_95"], "p": r["p"]}
                     for r in kq["results"] if (v := r["variable"]) in ten}
    ra["cor_tho_don_vi"] = dv if not phan_loai else None
    return ra


def don_bien(df: Any, ch: Dict[str, Any]) -> Dict[str, Any]:
    """Bảng đơn biến MÔ TẢ (SAP C1a §3, Bảng 5.3; không phải bước lọc biến) — mỗi yếu tố một dòng, luôn kèm hiệu ứng +
    KTC 95 %:
      thu_tu  · nhị phân: Mann–Whitney + xác suất trội (AUC, KTC Hanley–McNeil); · nhiều mức: Kruskal–Wallis + ε²
              (KTC bootstrap); · liên tục: Spearman (KTC Fisher z, sai số Bonett–Wright).
      lien_tuc · nhị phân: Welch t + chênh trung bình (KTC); · nhiều mức: ANOVA + η² (KTC bootstrap); · liên tục:
              Pearson + Spearman (KTC Fisher z).
      nhi_phan · nhị phân: χ² (Fisher khi tần số kỳ vọng < 5) + OR (KTC Woolf; ô 0 ⇒ +0,5); · nhiều mức: χ²/Fisher-
              Freeman-Halton không có ⇒ χ² + V Cramér (KTC bootstrap); · liên tục: Mann–Whitney + AUC.
    """
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415
    from scipy import stats  # noqa: PLC0415

    yk, kieu = ch["ket_cuc"], ch["kieu_ket_cuc"]
    so_lap, hat = int(ch.get("so_lap") or 1000), int(ch.get("hat_giong") or 1)
    ra: Dict[str, Any] = {"ket_cuc": yk, "kieu_ket_cuc": kieu, "yeu_to": {}}
    if ch.get("quy_tac_cum"):
        df, _cum, ra["quy_tac_cum"] = ap_quy_tac_cum(df, ch["cum"], ch["quy_tac_cum"])
    if ch.get("gop_muc_thua"):
        df, ch, ra["gop_muc_thua"] = ap_gop_muc_thua(df, ch)
    for f in list(ch.get("yeu_to_phan_loai") or []):
        d = df[[yk, f]].apply(pd.to_numeric, errors="coerce").dropna()
        muc = muc_xep(d[f], (ch.get("tham_chieu") or {}).get(f), f)  # nhóm tham chiếu đứng đầu
        dong: Dict[str, Any] = {"n": int(len(d)), "so_muc": len(muc)}
        if len(muc) < 2:
            ra["yeu_to"][f] = dong | {"loi": "dưới 2 mức"}
            continue
        nhom = [d.loc[d[f] == m, yk].to_numpy(dtype=float) for m in muc]
        if kieu == "nhi_phan":
            bang = pd.crosstab(d[f], d[yk]).loc[muc]
            if bang.shape == (2, 2):
                o = bang.to_numpy(dtype=float)
                ky_vong = stats.contingency.expected_freq(o)
                if (ky_vong < 5).any():
                    dong["kiem_dinh"] = {"ten": "Fisher", "p": float(stats.fisher_exact(o)[1])}
                else:
                    dong["kiem_dinh"] = {"ten": "χ²", "p": float(stats.chi2_contingency(o, correction=False)[1])}
                oo = o + 0.5 if (o == 0).any() else o
                lor = math.log(oo[1, 1] * oo[0, 0] / (oo[1, 0] * oo[0, 1]))
                se = math.sqrt((1 / oo).sum())
                dong["hieu_ung"] = {"ten": f"OR (mức {_ma(muc[1])} so với {_ma(muc[0])})", "uoc_luong": math.exp(lor),
                                    "ci_95": [math.exp(lor - Z * se), math.exp(lor + Z * se)]}
            else:
                o = bang.to_numpy(dtype=float)
                dong["kiem_dinh"] = {"ten": "χ²", "p": float(stats.chi2_contingency(o, correction=False)[1])}

                def cramer(dd: Any) -> float:
                    oo = pd.crosstab(dd[f], dd[yk]).to_numpy(dtype=float)
                    chi = stats.chi2_contingency(oo, correction=False)[0]
                    return math.sqrt(chi / (oo.sum() * (min(oo.shape) - 1)))
                dong["hieu_ung"] = {"ten": "V Cramér", "uoc_luong": cramer(d),
                                    "ci_95_bootstrap": _hieu_ung_bootstrap(cramer, d, so_lap, hat)}
            dong["ty_le_theo_muc"] = {_ma(m): {"n": int(g.sum()), "N": int(len(g)),
                                               "ty_le": float(g.sum() / len(g)) if len(g) else None,
                                               "ci_95": wilson(g.sum(), len(g))}
                                      for m, g in zip(muc, nhom)}
        elif len(muc) == 2:
            if kieu == "thu_tu":
                y01 = (d[f] == muc[1]).astype(int).tolist()
                au = PTD.auc_mann_whitney(y01, d[yk].tolist())
                dong["kiem_dinh"] = {"ten": "Mann–Whitney", "p": float(stats.mannwhitneyu(nhom[1], nhom[0])[1])}
                dong["hieu_ung"] = {"ten": f"xác suất trội của mức {_ma(muc[1])} (AUC)", "uoc_luong": au["auc"],
                                    "ci_95": au["ci_95"]}
            else:
                t = stats.ttest_ind(nhom[1], nhom[0], equal_var=False)
                ci = t.confidence_interval()
                dong["kiem_dinh"] = {"ten": "Welch t", "p": float(t.pvalue)}
                dong["hieu_ung"] = {"ten": f"chênh trung bình (mức {_ma(muc[1])} − {_ma(muc[0])})",
                                    "uoc_luong": float(nhom[1].mean() - nhom[0].mean()),
                                    "ci_95": [float(ci.low), float(ci.high)]}
        else:
            if kieu == "thu_tu":
                h = stats.kruskal(*nhom)

                def eps2(dd: Any) -> float:
                    gg = [dd.loc[dd[f] == m, yk] for m in muc if (dd[f] == m).any()]
                    return stats.kruskal(*gg)[0] / (len(dd) - 1)
                dong["kiem_dinh"] = {"ten": "Kruskal–Wallis", "p": float(h.pvalue)}
                dong["hieu_ung"] = {"ten": "ε²", "uoc_luong": float(h.statistic / (len(d) - 1)),
                                    "ci_95_bootstrap": _hieu_ung_bootstrap(eps2, d, so_lap, hat)}
            else:
                fa = stats.f_oneway(*nhom)

                def eta2(dd: Any) -> float:
                    tb = dd[yk].mean()
                    ss_g = sum(len(g) * (g.mean() - tb) ** 2 for _, g in dd.groupby(f)[yk])
                    return ss_g / ((dd[yk] - tb) ** 2).sum()
                dong["kiem_dinh"] = {"ten": "ANOVA", "p": float(fa.pvalue)}
                dong["hieu_ung"] = {"ten": "η²", "uoc_luong": eta2(d),
                                    "ci_95_bootstrap": _hieu_ung_bootstrap(eta2, d, so_lap, hat)}
        if kieu != "nhi_phan":
            dong["theo_muc"] = {_ma(m): {"n": int(len(g)), "trung_vi": float(np.median(g)), "tb": float(g.mean())}
                                for m, g in zip(muc, nhom)}
        if kieu == "thu_tu":
            dong |= _cor_tho(df, yk, f, True, ch)
        ra["yeu_to"][f] = dong
    for f in list(ch.get("yeu_to_lien_tuc") or []):
        d = df[[yk, f]].apply(pd.to_numeric, errors="coerce").dropna()
        dong = {"n": int(len(d))}
        if kieu == "nhi_phan":
            au = PTD.auc_mann_whitney(d[yk].astype(int).tolist(), d[f].tolist())
            dong["kiem_dinh"] = {"ten": "Mann–Whitney", "p": float(stats.mannwhitneyu(
                d.loc[d[yk] == 1, f], d.loc[d[yk] == 0, f])[1])}
            dong["hieu_ung"] = {"ten": "AUC (xác suất yếu tố cao hơn ở nhóm có kết cục)", "uoc_luong": au["auc"],
                                "ci_95": au["ci_95"]}
        else:
            tq = tuong_quan(d, f, yk)
            dong["kiem_dinh"] = {"ten": "Spearman", "p": tq["spearman"]["p"]}
            dong["hieu_ung"] = {"ten": "ρ Spearman", "uoc_luong": tq["spearman"]["rho"],
                                "ci_95": tq["spearman"]["ci_95"]}
            if kieu == "lien_tuc":
                dong["pearson"] = tq["pearson"]
            if kieu == "thu_tu":
                dong |= _cor_tho(df, yk, f, False, ch)
        ra["yeu_to"][f] = dong
    ra["ghi_chu"] = "Chỉ vai trò mô tả, không phải bước lọc biến (SAP §3); không hiệu chỉnh đa so sánh (§8)."
    return ra


def so_tham_so(df: Any, group: str, covariates: Sequence[str], phan_loai: Sequence[str]) -> int:
    """Số tham số của mô hình (không tính hệ số chặn): biến phân loại k mức có quan sát ⇒ k − 1."""
    n = 0
    for b in [group, *covariates]:
        if b in phan_loai:
            n += max(len({_ma(v) for v in df[b].tolist() if not (v is None or v != v)}) - 1, 0)
        else:
            n += 1
    return n


#: khoá mở rộng của `quy_tac_epv` (23/12/2026) — các điều kiện chọn mô hình định trước, áp trước bước EPV
KHOA_CHON_MO_HINH = ("san_it_hon", "thieu_toi_da", "muc_it_nguoi", "xet_muc", "chon_tren", "giu_trong_mo_hinh_gan",
                     "them_lai_bien_thieu", "bo_sau_chon")


def _nhom_it_hon(y: Any) -> int:
    return int(min((y == 1).sum(), (y == 0).sum()))


def _vuong_muc(x: Any, y: Any, toi_thieu: int) -> List[str]:
    """Vì sao một biến phân loại không dùng được ở dạng hiện tại (rỗng = dùng được): mức dưới `toi_thieu` người, mức
    không có người nào ở một nhóm kết cục, hoặc chỉ còn một mức có người. Mức không ai mang thì không tạo tham số ⇒
    coi như không có mức đó."""
    co = x.notna() & y.notna()
    muc = sorted(set(x[co].tolist()))
    if len(muc) < 2:
        return ["chỉ còn một mức có người"]
    ra = []
    for m in muc:
        o = co & (x == m)
        n, n1 = int(o.sum()), int((y[o] == 1).sum())
        if n < toi_thieu:
            ra.append(f"mức {_ma(m)} có {n} người, dưới {toi_thieu}")
        elif n1 in (0, n):
            ra.append(f"mức {_ma(m)} không có người nào ở một nhóm kết cục")
    return ra


def quy_tac_epv(df: Any, ts: Dict[str, Any], quy_tac: Dict[str, Any],
                df_xet: Any = None, ca_du: bool = False) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Chọn mô hình theo THỨ TỰ ĐỊNH TRƯỚC của SAP (BTM §5) — chỉ đếm người và ô thiếu, không xem mối liên quan.

    Quy tắc EPV (22/12/2026): EPV = số người ở nhóm kết cục ít hơn ÷ số tham số; mỗi bước thay biến bằng bản gộp mức
    (`thay`) hoặc bỏ biến (`bo`), dừng NGAY khi EPV ≥ ngưỡng; hết bước mà vẫn dưới ngưỡng thì giữ mô hình sau bước cuối.

    23/12/2026 — ba điều kiện đứng trước, chỉ áp khi quy tắc khai khoá tương ứng:
    (a) `san_it_hon`: nhóm kết cục ít người hơn dưới sàn ⇒ `khong_chay` (không khớp mô hình nào, kể cả ước lượng thô).
        Xét trên `df_xet` (tập người của chính phân tích); (b)–(d) xét trên `df` (quần thể chọn mô hình, `chon_tren`).
    (b) `thieu_toi_da`: biến thiếu quá tỷ lệ này không vào mô hình chính; `them_lai_bien_thieu` (phân tích độ nhạy)
        đưa đúng các biến đó trở lại mô hình đã chọn — không có biến nào ⇒ `khong_chay` (không áp dụng).
    (c) `muc_it_nguoi` trên các biến ở `xet_muc`: mức quá ít người hoặc ô bằng 0 ⇒ dùng dạng gộp mức khai ở `thay`;
        dạng gộp vẫn vướng, hoặc không có dạng gộp ⇒ bỏ biến khỏi mô hình (báo riêng n, %).
    (d) các bước EPV; bước mà (c) đã áp thì không áp lại.
    `bo_sau_chon`: biến bỏ khỏi mô hình SAU khi chọn (độ nhạy «bỏ biến»). `giu_trong_mo_hinh_gan`: biến bị bỏ ở bước EPV
    hoặc ở `bo_sau_chon` ở lại mô hình GÁN đa trị (thành biến phụ trợ); biến bị bỏ ở (b), (c) thì không.
    `ca_du`: phân tích chạy trên ca đủ dữ liệu ⇒ tập người của nó là người đủ mọi biến của mô hình đã chọn; (a) xét lại
    trên tập đó. Ở tập người hẹp hơn quần thể chọn mô hình, biến có mức không ai ở một nhóm kết cục (ô bằng 0) được xử
    lý như (c) CHỈ trong phân tích đó (`tap_hep`): tỷ số của mức ấy không ước lượng được, để lại là in một con số giả.
    Trả (tham số mô hình đã chọn, nhật ký)."""
    import pandas as pd  # noqa: PLC0415

    y_day = pd.to_numeric(df[ts["outcome"]], errors="coerce")
    it = _nhom_it_hon(y_day.dropna())
    cur = dict(ts)
    cur["covariates"] = list(ts.get("covariates") or [])
    cur["hiep_bien_phan_loai"] = list(ts.get("hiep_bien_phan_loai") or [])
    mo_rong = any(k in quy_tac for k in KHOA_CHON_MO_HINH)
    dieu_kien: Dict[str, Any] = {}
    khong_chay: Optional[Dict[str, str]] = None
    bo_giu_lai: List[str] = []  # biến rời mô hình phân tích nhưng ở lại mô hình gán

    def doi(cu: str, moi: Optional[str]) -> None:
        for k in ("covariates", "hiep_bien_phan_loai"):
            cur[k] = [moi if c == cu else c for c in cur[k] if not (c == cu and moi is None)]

    if "san_it_hon" in quy_tac:
        n_xet = it if df_xet is None else _nhom_it_hon(pd.to_numeric(df_xet[ts["outcome"]], errors="coerce").dropna())
        dieu_kien["a"] = {"so_nguoi_nhom_it_hon": n_xet, "san": quy_tac["san_it_hon"],
                          "dat": n_xet >= quy_tac["san_it_hon"]}
        if not dieu_kien["a"]["dat"]:
            khong_chay = {"ma": "khong_du_nguoi",
                          "ly_do": f"nhóm kết cục ít người hơn có {n_xet} người, dưới mức {quy_tac['san_it_hon']} "
                                   "người mà SAP định trước — không chạy mô hình, chỉ báo số và tỷ lệ theo từng mức "
                                   "của biến"}

    bo_vi_thieu: List[str] = []
    if "thieu_toi_da" in quy_tac:
        n_thieu = {b: int(pd.to_numeric(df[b], errors="coerce").isna().sum())
                   for b in [ts["group"], *cur["covariates"]]}
        bo_vi_thieu = [b for b, n in n_thieu.items() if n > quy_tac["thieu_toi_da"] * len(df)]
        if ts["group"] in bo_vi_thieu and khong_chay is None:
            raise TuChoi(f"biến phơi nhiễm «{ts['group']}» thiếu {n_thieu[ts['group']]}/{len(df)} người, quá "
                         f"{100 * quy_tac['thieu_toi_da']:g}% — SAP không định cách thay; thống kê viên quyết định")
        for b in bo_vi_thieu:
            doi(b, None)
        dieu_kien["b"] = {"thieu_toi_da": quy_tac["thieu_toi_da"], "n": int(len(df)),
                          "bo": {b: n_thieu[b] for b in bo_vi_thieu}}

    hai_muc = {cu: moi for bu in quy_tac["buoc"] for cu, moi in (bu.get("thay") or {}).items()}
    nk_muc: Dict[str, Any] = {}

    def dang_dung_duoc(b: str) -> Optional[str]:
        """Tên dạng dùng được của biến phân loại `b` theo điều kiện (c); None ⇒ phải bỏ."""
        vuong = _vuong_muc(pd.to_numeric(df[b], errors="coerce"), y_day, quy_tac["muc_it_nguoi"])
        if not vuong:
            return b
        nk_muc[b] = {"vuong": vuong, "thanh": None}
        moi = hai_muc.get(b)
        if moi is None:
            return None
        vuong_2 = _vuong_muc(pd.to_numeric(df[moi], errors="coerce"), y_day, quy_tac["muc_it_nguoi"])
        nk_muc[b] |= {"dang_gop": moi, **({"vuong_dang_gop": vuong_2} if vuong_2 else {"thanh": moi})}
        return None if vuong_2 else moi

    if "muc_it_nguoi" in quy_tac:
        for b in [c for c in quy_tac["xet_muc"] if c in cur["covariates"]]:
            doi(b, dang_dung_duoc(b))
        dieu_kien["c"] = {"muc_it_nguoi": quy_tac["muc_it_nguoi"], "bien": nk_muc,
                          "bo": [b for b, x in nk_muc.items() if x["thanh"] is None]}

    def epv_cua(t: Dict[str, Any]) -> Tuple[float, int]:
        k = so_tham_so(df, t["group"], t["covariates"], t["hiep_bien_phan_loai"])
        return (it / k if k else float("inf")), k

    epv, k = epv_cua(cur)
    nk = [{"buoc": 0, "so_tham_so": k, "epv": epv}]
    for i, buoc in enumerate(quy_tac["buoc"], 1):
        if epv >= quy_tac["nguong"]:
            break
        thay = {cu: moi for cu, moi in (buoc.get("thay") or {}).items() if cu in cur["covariates"]}
        bo = [b for b in buoc.get("bo") or [] if b in cur["covariates"]]
        if not thay and not bo:  # (c) hoặc (b) đã xử lý biến của bước này
            nk.append({"buoc": i, "so_tham_so": k, "epv": epv, "thay": {}, "bo": [], "da_ap_truoc": True})
            continue
        for cu, moi in thay.items():
            doi(cu, moi)
        for b in bo:
            doi(b, None)
        bo_giu_lai += bo
        epv, k = epv_cua(cur)
        nk.append({"buoc": i, "so_tham_so": k, "epv": epv, "thay": thay, "bo": bo})

    if quy_tac.get("them_lai_bien_thieu"):
        them = []
        for b in bo_vi_thieu:
            ten = dang_dung_duoc(b) if b in (quy_tac.get("xet_muc") or []) else b
            if ten:
                them.append(ten)
                cur["covariates"].append(ten)
                if b in (ts.get("hiep_bien_phan_loai") or []):
                    cur["hiep_bien_phan_loai"].append(ten)
        dieu_kien["them_lai"] = them
        if not them and khong_chay is None:
            khong_chay = {"ma": "khong_ap_dung", "ly_do": f"không biến giải thích nào thiếu trên "
                          f"{100 * quy_tac['thieu_toi_da']:g}% nên không có biến để thêm lại vào mô hình"}
    if quy_tac.get("bo_sau_chon"):
        co = [b for b in quy_tac["bo_sau_chon"] if b in cur["covariates"]]
        for b in co:
            doi(b, None)
        bo_giu_lai += co
        dieu_kien["bo_sau_chon"] = co
        if not co and khong_chay is None:
            khong_chay = {"ma": "khong_ap_dung", "ly_do": "mô hình được chọn không còn biến nào trong số cần bỏ: "
                          + ", ".join(quy_tac["bo_sau_chon"])}
    if quy_tac.get("giu_trong_mo_hinh_gan") and bo_giu_lai and cur.get("n_imputations"):
        cur["bien_phu_tro_gan"] = list(dict.fromkeys([*(cur.get("bien_phu_tro_gan") or []), *bo_giu_lai]))
        pl_giu = [b for b in bo_giu_lai if b in (ts.get("hiep_bien_phan_loai") or [])]
        if pl_giu:
            cur["bien_phu_tro_phan_loai"] = list(dict.fromkeys([*(cur.get("bien_phu_tro_phan_loai") or []), *pl_giu]))
        dieu_kien["giu_trong_mo_hinh_gan"] = list(dict.fromkeys(bo_giu_lai))
    if mo_rong and khong_chay is None and (df_xet is not None or ca_du):
        nen = df if df_xet is None else df_xet

        def tap_nguoi() -> Any:
            cot = [ts["outcome"], *([ts["group"], *cur["covariates"]] if ca_du else [])]
            return nen.loc[nen[cot].apply(pd.to_numeric, errors="coerce").notna().all(axis=1)]

        hep: Dict[str, Any] = {}
        xet = {*(quy_tac.get("xet_muc") or []), *hai_muc.values()}
        for b in [c for c in cur["covariates"] if c in xet]:
            t = tap_nguoi()
            y_hep = pd.to_numeric(t[ts["outcome"]], errors="coerce")
            vuong = _vuong_muc(pd.to_numeric(t[b], errors="coerce"), y_hep, 0)
            if not vuong:
                continue
            moi = hai_muc.get(b)
            if moi and _vuong_muc(pd.to_numeric(t[moi], errors="coerce"), y_hep, 0):
                moi = None
            hep[b] = {"vuong": vuong, "thanh": moi}
            doi(b, moi)
        if hep:
            dieu_kien["tap_hep"] = {"bien": hep, "bo": [b for b, x in hep.items() if x["thanh"] is None]}
        if ca_du and "san_it_hon" in quy_tac:
            n_du = _nhom_it_hon(pd.to_numeric(tap_nguoi()[ts["outcome"]], errors="coerce"))
            dieu_kien["a"] |= {"so_nguoi_nhom_it_hon": n_du, "dat": n_du >= quy_tac["san_it_hon"], "tren_ca_du": True}
            if not dieu_kien["a"]["dat"]:
                khong_chay = {"ma": "khong_du_nguoi",
                              "ly_do": f"trên ca đủ dữ liệu, nhóm kết cục ít người hơn có {n_du} người, dưới mức "
                                       f"{quy_tac['san_it_hon']} người mà SAP định trước — không chạy mô hình"}
    tap_nay: Dict[str, Any] = {}
    if mo_rong and khong_chay is None and (df_xet is not None or ca_du):
        # 27/12/2026 (diễn tập): độ nhạy trên ca đủ dữ liệu in tỷ số của TOÀN MẪU trong khi tập của nó chỉ còn chừng một
        # nửa số người ở nhóm ít hơn ⇒ đếm lại trên đúng tập đó; mô hình đã chọn giữ nguyên
        k_dung = so_tham_so(df, ts["group"], cur["covariates"], cur["hiep_bien_phan_loai"])
        n_tap = _nhom_it_hon(pd.to_numeric(tap_nguoi()[ts["outcome"]], errors="coerce"))
        if k_dung and (n_tap, k_dung) != (it, nk[-1]["so_tham_so"]):
            tap_nay = {"so_nguoi_nhom_it_hon": n_tap, "so_tham_so": k_dung, "epv": n_tap / k_dung}
    if not cur["hiep_bien_phan_loai"]:
        cur.pop("hiep_bien_phan_loai")
    ra = {"so_bien_co_nhom_it_hon": it, "nguong": quy_tac["nguong"], "cac_buoc": nk, "buoc_ap": nk[-1]["buoc"],
          "epv_cuoi": epv, "dat_nguong": epv >= quy_tac["nguong"], **({"tap_nay": tap_nay} if tap_nay else {})}
    if mo_rong:
        ra |= {"dieu_kien": dieu_kien, "mo_hinh": [ts["group"], *cur["covariates"]]}
    if khong_chay:
        ra["khong_chay"] = khong_chay
    return cur, ra


def kiem_quy_tac_epv(q: Any, nhan: str = "quy_tac_epv") -> List[str]:
    """Lỗi khai quy tắc chọn mô hình: {nguong, buoc} bắt buộc, khoá mở rộng `KHOA_CHON_MO_HINH` tuỳ SAP."""
    if (not isinstance(q, dict) or not {"nguong", "buoc"} <= set(q) or set(q) - {"nguong", "buoc", *KHOA_CHON_MO_HINH}
            or not isinstance(q.get("buoc"), list) or not q["buoc"]):
        return [f"{nhan}: cần {{nguong, buoc: [{{thay: {{cũ: mới}}}} | {{bo: [cột]}}]}}, thêm được "
                f"{', '.join(KHOA_CHON_MO_HINH)}"]
    if isinstance(q["nguong"], bool) or not isinstance(q["nguong"], (int, float)):
        return [f"{nhan}.nguong: cần một số"]
    loi = []
    for i, b in enumerate(q["buoc"]):
        if not isinstance(b, dict) or not b or set(b) - {"thay", "bo"}:
            loi.append(f"{nhan}.buoc[{i}]: cần thay và/hoặc bo")
            continue
        if not all(_la_ten(x) and _la_ten(y) for x, y in (b.get("thay") or {}).items()):
            loi.append(f"{nhan}.buoc[{i}].thay: cần {{tên cũ: tên mới}}")
        if not all(_la_ten(x) for x in b.get("bo") or []):
            loi.append(f"{nhan}.buoc[{i}].bo: cần danh sách tên cột")
    for k in ("san_it_hon", "muc_it_nguoi"):
        if k in q and (isinstance(q[k], bool) or not isinstance(q[k], int) or not 1 <= q[k] <= 100000):
            loi.append(f"{nhan}.{k}: cần số người (số nguyên dương)")
    if "thieu_toi_da" in q and (isinstance(q["thieu_toi_da"], bool) or not isinstance(q["thieu_toi_da"], (int, float))
                                or not 0 < q["thieu_toi_da"] < 1):
        loi.append(f"{nhan}.thieu_toi_da: cần tỷ lệ trong khoảng 0–1")
    for k in ("xet_muc", "bo_sau_chon"):
        if k in q and not (isinstance(q[k], list) and q[k] and all(map(_la_ten, q[k]))):
            loi.append(f"{nhan}.{k}: cần danh sách tên cột không rỗng")
    for k in ("giu_trong_mo_hinh_gan", "them_lai_bien_thieu"):
        if k in q and not isinstance(q[k], bool):
            loi.append(f"{nhan}.{k}: cần true/false")
    if ("muc_it_nguoi" in q) != ("xet_muc" in q):
        loi.append(f"{nhan}: muc_it_nguoi và xet_muc (biến phân loại phải xét, kể cả nhị phân) phải khai cùng nhau")
    if q.get("them_lai_bien_thieu") and "thieu_toi_da" not in q:
        loi.append(f"{nhan}.them_lai_bien_thieu chỉ dùng kèm thieu_toi_da")
    if "chon_tren" in q:
        loi += _kiem_bt(q["chon_tren"], f"{nhan}.chon_tren")
    return loi


def kiem_quy_tac_epv_theo_mo_hinh(q: Any, covariates: Sequence[str], phan_loai: Sequence[str],
                                  nhan: str = "quy_tac_epv") -> List[str]:
    """Lỗi giữa quy tắc và mô hình: biến nêu trong quy tắc phải có trong mô hình; `xet_muc` phải gồm MỌI biến phân loại
    của mô hình (bỏ sót một biến là một mức quá ít người lọt vào mô hình mà không ai xét)."""
    if not isinstance(q, dict):
        return []
    loi = []
    for k in ("xet_muc", "bo_sau_chon"):
        ngoai = [b for b in q.get(k) or [] if b not in covariates]
        if ngoai:
            loi.append(f"{nhan}.{k} nêu biến không có trong mô hình: {', '.join(map(str, ngoai))}")
    if "xet_muc" in q:
        sot = [b for b in phan_loai if b in covariates and b not in (q.get("xet_muc") or [])]
        if sot:
            loi.append(f"{nhan}.xet_muc bỏ sót biến phân loại của mô hình: {', '.join(sot)}")
    return loi


#: cách xử lý người thiếu mã cụm mà quy tắc nhận: mỗi người thiếu mã là một cụm riêng
CUM_RIENG = "cum_rieng"
#: 23/12/2026 — như trên khi tính phương sai, nhưng KHÔNG đếm vào số cụm G (bậc tự do, hiệu chỉnh mẫu nhỏ)
CUM_MOT_NGUOI = "cum_mot_nguoi"
#: 23/12/2026 — quy tắc «sai số theo cụm ở mọi số cụm» (không chuyển về sai số cấp người bệnh)
LUON_THEO_CUM = "luon_theo_cum"
KHOA_LUON_THEO_CUM = {"kieu", "thieu_ma", "g_toi_thieu_dien_giai", "ty_le_lon_nhat", "bien_gan_cum"}


def la_quy_tac_moi_so_cum(q: Any) -> bool:
    return isinstance(q, dict) and q.get("kieu") == LUON_THEO_CUM


def lam_duoc_quy_tac_cum(loai: str, q: Any) -> bool:
    """Loại phân tích bổ sung có chạy được đúng quy tắc cụm này không. Một nguồn cho cả chốt đặc tả (`kiem_cau_hinh`)
    lẫn chốt đối chiếu SAP (`chay_sap_g6.kiem_cum_sap`): hai chốt trả lời khác nhau thì người viết đặc tả bị khuyên khai
    một quy tắc mà chính bộ máy từ chối."""
    if "quy_tac_cum" not in LOAI.get(loai, ((), ()))[1]:
        return False
    return loai in LOAI_DU_QUY_TAC_CUM or q == {"thieu_ma": CUM_RIENG}


def kiem_quy_tac_cum(q: Any, nhan: str = "quy_tac_cum") -> List[str]:
    """Lỗi khai quy tắc cụm (rỗng = hợp lệ): {toi_thieu, ty_le_lon_nhat, thieu_ma} — ít nhất một khoá; hoặc kiểu
    `luon_theo_cum` với đủ năm khoá `KHOA_LUON_THEO_CUM`."""
    moi = isinstance(q, dict) and "kieu" in q
    if moi:
        if q["kieu"] != LUON_THEO_CUM or set(q) != KHOA_LUON_THEO_CUM:
            return [f"{nhan}: kiểu «{LUON_THEO_CUM}» cần đúng các khoá {sorted(KHOA_LUON_THEO_CUM)}"]
    elif not isinstance(q, dict) or not q or set(q) - {"toi_thieu", "ty_le_lon_nhat", "thieu_ma"}:
        return [f"{nhan}: cần {{toi_thieu, ty_le_lon_nhat, thieu_ma}} (ít nhất một khoá, không khoá khác)"]
    loi = []
    for k in ("toi_thieu", "g_toi_thieu_dien_giai"):
        if k in q and (isinstance(q[k], bool) or not isinstance(q[k], int) or not 2 <= q[k] <= 1000):
            loi.append(f"{nhan}.{k}: cần số cụm nguyên 2–1000")
    if "ty_le_lon_nhat" in q and (isinstance(q["ty_le_lon_nhat"], bool)
                                  or not isinstance(q["ty_le_lon_nhat"], (int, float))
                                  or not 0 < q["ty_le_lon_nhat"] < 1):
        loi.append(f"{nhan}.ty_le_lon_nhat: cần tỷ lệ trong khoảng 0–1")
    dich = CUM_MOT_NGUOI if moi else CUM_RIENG
    if "thieu_ma" in q and q["thieu_ma"] != dich:
        loi.append(f"{nhan}.thieu_ma: phải là «{dich}» "
                   + ("(mỗi người thiếu mã là một cụm gồm một người, không đếm vào số cụm)" if moi
                      else "(mỗi người thiếu mã là một cụm riêng)"))
    if moi and not (isinstance(q["bien_gan_cum"], list) and all(map(_la_ten, q["bien_gan_cum"]))):
        loi.append(f"{nhan}.bien_gan_cum: cần danh sách tên biến gắn với cụm (vd biến phòng khám)")
    return loi


def ap_quy_tac_cum(df: Any, cum: str, q: Optional[Dict[str, Any]]) -> Tuple[Any, Optional[str], Dict[str, Any]]:
    """Quy tắc cụm ĐỊNH TRƯỚC của SAP (22/12/2026, BTM §5): người thiếu mã cụm xếp vào đâu; quá ít cụm hoặc một cụm quá
    lớn thì thôi tính sai số theo cụm, chuyển sang sai số vững từng người và báo lại hai con số đó. Trước đây
    quy tắc chỉ nằm trong lời mô tả của đặc tả: không công cụ nào thực hiện, người thiếu mã bị loại khỏi mô hình.

    Quyết định MỘT lần trên quần thể phân tích (sau lọc, trước khi bỏ ca thiếu dữ liệu) nên gán đa trị, ca đủ dữ liệu
    và các mô hình cùng quần thể nhận cùng một quyết định; chỉ đếm cụm, không nhìn kết cục. `thieu_ma` = cum_rieng ⇒
    mỗi người thiếu mã nhận một mã riêng (tính vào số cụm, đếm riêng để báo cáo).

    Kiểu `luon_theo_cum` (23/12/2026 — BTM §5 bản sửa; bỏ hiệu chỉnh cụm khi ít bác sĩ làm khoảng tin cậy hẹp giả): sai
    số theo cụm được giữ ở MỌI số cụm; người thiếu mã là một cụm gồm một người khi tính phương sai nhưng không đếm vào
    số cụm G — G quyết định hiệu chỉnh mẫu nhỏ và bậc tự do của phân phối t (`run_stats_analysis`, `dem_cum_co_ma`). G
    dưới `g_toi_thieu_dien_giai` hoặc một cụm quá `ty_le_lon_nhat` mẫu ⇒ ước lượng của `bien_gan_cum` chỉ mô tả.
    Trả (df, cột cụm hiệu lực — None khi quy tắc chuyển sang sai số vững cấp người bệnh —, nhật ký)."""
    q = q or {}
    ma = df[cum]
    thieu = ma.isna().to_numpy()
    moi_so_cum = la_quy_tac_moi_so_cum(q)
    if moi_so_cum and ma[~thieu].astype(str).str.startswith(TIEN_TO_THIEU_MA).any():
        raise TuChoi(f"cột cụm «{cum}» có mã thật bắt đầu bằng «{TIEN_TO_THIEU_MA}» — trùng mã dành cho người thiếu mã")
    dem_ma = ma[~thieu].astype(str).value_counts()
    if q.get("thieu_ma") in (CUM_RIENG, CUM_MOT_NGUOI) and thieu.any():
        moi = ma.astype(object).where(~thieu, None).map(lambda x: None if x is None else str(x)).to_numpy(
            dtype=object, copy=True)  # pandas 3 trả mảng chỉ đọc
        moi[thieu] = [f"{TIEN_TO_THIEU_MA}{i + 1}" for i in range(int(thieu.sum()))]
        df = df.copy()
        df[cum] = moi
    if moi_so_cum:
        n, g = int(len(df)), int(len(dem_ma))
        lon = int(dem_ma.iloc[0]) if g else 0
        ly_do = []
        if g < q["g_toi_thieu_dien_giai"]:
            ly_do.append(f"{g} cụm có mã, dưới {q['g_toi_thieu_dien_giai']} cụm")
        if n and lon > q["ty_le_lon_nhat"] * n:
            ly_do.append(f"cụm lớn nhất {lon}/{n} người, hơn {100 * q['ty_le_lon_nhat']:g}% mẫu")
        return df, cum, {
            "cot": cum, "quy_tac": dict(q), "n": n, "so_cum": g, "so_cum_phuong_sai": g + int(thieu.sum()),
            "co_cum_lon_nhat": lon, "so_thieu_ma": int(thieu.sum()), "kich_hoat": False, "ly_do": [],
            "bien_chi_mo_ta": list(q["bien_gan_cum"]) if ly_do else [], "ly_do_chi_mo_ta": ly_do,
            "khong_ktc": g < 2,
            "sai_so_chuan": (f"vững theo cụm «{cum}», hiệu chỉnh mẫu nhỏ CR1 và phân phối t với {g - 1} bậc tự do"
                             if g >= 2 else f"không tính được theo cụm «{cum}» (dưới 2 cụm có mã)")}
    dem = df[cum].value_counts()
    n, so_cum = int(len(df)), int(len(dem))
    lon = int(dem.iloc[0]) if so_cum else 0
    ly_do = []
    if "toi_thieu" in q and so_cum < q["toi_thieu"]:
        ly_do.append(f"{so_cum} cụm, dưới {q['toi_thieu']} cụm")
    if "ty_le_lon_nhat" in q and n and lon > q["ty_le_lon_nhat"] * n:
        ly_do.append(f"cụm lớn nhất {lon}/{n} người, hơn {100 * q['ty_le_lon_nhat']:g}% mẫu")
    nk = {"cot": cum, "quy_tac": dict(q), "n": n, "so_cum": so_cum, "co_cum_lon_nhat": lon,
          "so_thieu_ma": int(thieu.sum()), "kich_hoat": bool(ly_do), "ly_do": ly_do,
          "sai_so_chuan": "vững HC0 ở cấp người bệnh" if ly_do else f"vững theo cụm «{cum}»"}
    return df, (None if ly_do else cum), nk


def kiem_dich_mnar(q: Any, nhan: str = "dich_mnar") -> List[str]:
    """Lỗi khai độ nhạy dịch giá trị gán {cot, luong, toi_thieu} (toi_thieu tuỳ chọn)."""
    if not isinstance(q, dict) or not {"cot", "luong"} <= set(q) <= {"cot", "luong", "toi_thieu"}:
        return [f"{nhan}: cần {{cot, luong}} và tuỳ chọn toi_thieu"]
    loi = [] if _la_ten(q["cot"]) else [f"{nhan}.cot: cần tên cột"]
    for k in ("luong", "toi_thieu"):
        if k in q and (isinstance(q[k], bool) or not isinstance(q[k], (int, float))):
            loi.append(f"{nhan}.{k}: cần một số")
    if q.get("luong") == 0:
        loi.append(f"{nhan}.luong: phải khác 0")
    return loi


def danh_dau_chi_mo_ta(nk: Optional[Dict[str, Any]], *bang: Any) -> None:
    """Gắn `chi_mo_ta` (lý do) vào từng ước lượng của biến gắn với cụm khi quy tắc cụm định chỉ được mô tả — để bảng,
    chỉ mục và bản thảo không đọc khoảng tin cậy của biến đó như một kết luận."""
    ten = (nk or {}).get("bien_chi_mo_ta") or []
    if not ten:
        return
    ly_do = "; ".join(nk["ly_do_chi_mo_ta"])
    for b in bang:
        for r in [*((b or {}).get("tho") or []), *((b or {}).get("results") or [])]:
            v = str(r.get("variable") or "")
            if any(v == t or v.startswith(f"{t}_") for t in ten):
                r["chi_mo_ta"] = ly_do


def dong_quy_tac_cum(nk: Dict[str, Any]) -> str:
    """Một câu báo cáo quy tắc cụm: số cụm, cỡ cụm lớn nhất, người thiếu mã, sai số chuẩn đã dùng và hạn chế."""
    qt = nk.get("quy_tac") or {}
    if la_quy_tac_moi_so_cum(qt):
        cau = (f"Cụm «{nk['cot']}»: {nk['so_cum']} cụm có mã, cụm lớn nhất {nk['co_cum_lon_nhat']}/{nk['n']} người, "
               f"{nk['so_thieu_ma']} người thiếu mã cụm"
               + (" (mỗi người là một cụm gồm một người khi tính phương sai, không đếm vào số cụm)"
                  if nk["so_thieu_ma"] else "") + f"; {nk.get('cach_ktc') or 'sai số chuẩn ' + nk['sai_so_chuan']}")
        if nk.get("khong_ktc"):
            cau += " — chỉ báo ước lượng, không báo khoảng tin cậy"
        elif nk.get("bien_chi_mo_ta"):
            cau += (f" — ước lượng của biến gắn với cụm ({', '.join(nk['bien_chi_mo_ta'])}) chỉ mô tả, không diễn giải "
                    f"khoảng tin cậy ({'; '.join(nk['ly_do_chi_mo_ta'])})")
        return cau + "."
    cau = (f"Cụm «{nk['cot']}»: {nk['so_cum']} cụm, cụm lớn nhất {nk['co_cum_lon_nhat']}/{nk['n']} người"
           + (f", {nk['so_thieu_ma']} người thiếu mã cụm"
              + (" (mỗi người một cụm riêng)" if qt.get("thieu_ma") == CUM_RIENG else "")
              if nk.get("so_thieu_ma") else "")
           + f"; {nk.get('cach_ktc') or 'sai số chuẩn ' + nk['sai_so_chuan']}")
    if nk.get("kich_hoat"):
        cau += (f" theo quy tắc ít cụm của SAP ({'; '.join(nk['ly_do'])}) — hạn chế: tương quan giữa người bệnh cùng "
                "cụm không được hiệu chỉnh, khoảng tin cậy có thể hẹp hơn thực tế")
    return cau + "."


# ─────────────────────────────── dữ liệu khoá + đầu vào của đề tài ───────────────────────────────
def thu_muc_de_tai(study: str) -> Path:
    import run_stats_analysis as RSA  # noqa: PLC0415

    return Path(RSA._thu_muc_de_tai(study))


def _g4_da_khoa(study: str) -> None:
    import run_stats_analysis as RSA  # noqa: PLC0415

    ok, ly_do = RSA._g4_khoa_song(study)
    if not ok:
        raise TuChoi(f"SAP (G4) chưa khoá — không chạy phân tích: {ly_do}")


def doc_df(study: str, can: Sequence[str], loc: Optional[str]) -> Tuple[Any, Path, Dict[str, Any]]:
    """Dữ liệu ĐÃ KHOÁ sau phái sinh + lọc quần thể — đúng hàm của phân tích đặc thù (cùng hàm kiểm khoá cổng)."""
    import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

    try:
        return PTD._doc_df_khoa(study, list(can), loc)
    except PTD.TuChoi as e:
        raise TuChoi(str(e)) from e


def tep_de_tai(d: Path, rel: str) -> Path:
    if _kiem_tep(rel, "tệp"):
        raise TuChoi(f"đường dẫn tệp đầu vào không hợp lệ: {rel!r}")
    p = (d / rel).resolve()
    if not p.is_relative_to(d.resolve()):
        raise TuChoi(f"tệp đầu vào phải nằm trong thư mục đề tài: {rel}")
    if not p.is_file():
        raise KhongDoDuoc(f"chưa có tệp đầu vào {rel} (số liệu thực địa sau chấp thuận đạo đức)")
    lech = SLK.lech_ban_khoa(d, rel)
    if lech:
        raise TuChoi(lech)
    return p


def doc_csv(p: Path) -> List[Dict[str, str]]:
    with p.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def doc_n_khung(p: Path, khoa: str) -> float:
    """Số N khung mẫu từ tệp số tổng hợp (.json {khoa: số} hoặc .csv hai cột chi_so,gia_tri)."""
    if p.suffix == ".json":
        v = json.loads(p.read_text(encoding="utf-8")).get(khoa)
    else:
        v = next((r.get("gia_tri") for r in doc_csv(p) if (r.get("chi_so") or "").strip() == khoa), None)
    if v in (None, ""):
        raise KhongDoDuoc(f"tệp {p.name} chưa ghi «{khoa}»")
    return float(str(v).replace(",", "."))


def doc_so_rut(p: Path, khoa: str) -> int:
    """Số phiếu rút theo yêu cầu (số đếm, 0 là số thật). Ô trống hoặc không phải số đếm ⇒ không đo được."""
    v = doc_n_khung(p, khoa)
    if v < 0 or v != int(v):
        raise KhongDoDuoc(f"tệp {p.name}: «{khoa}» phải là số đếm (0 nếu không ai rút)")
    return int(v)


def _cot_duoc_phep(d: Path, study: str) -> Tuple[set, set]:
    """(cột khai trong từ điển G5/bộ biến KHÔNG đánh dấu định danh, tên biến phái sinh) — chỉ các cột này ra R."""
    tu, dinh_danh = set(), set()
    p = next((x for x in (d / f"G5_REDCap_dictionary_{study}.csv", d / "_bo-bien-rieng.csv") if x.is_file()), None)
    if p is not None:
        for r in doc_csv(p):
            ten = (r.get("Variable / Field Name") or "").strip()
            if not ten:
                continue
            (dinh_danh if (r.get("Identifier?") or "").strip().lower() in ("y", "yes", "1") else tu).add(ten)
    ps = set()
    if (d / "_bien-phai-sinh.csv").is_file():
        ps = {(r.get("ten_bien") or "").strip() for r in doc_csv(d / "_bien-phai-sinh.csv")}
    return tu - dinh_danh, ps


def kiem_cot_pii(d: Path, study: str, cot: Sequence[str]) -> None:
    tu, ps = _cot_duoc_phep(d, study)
    xau = [c for c in cot if not c.startswith(".") and re.sub(r"___[^_].*$", "", c) not in tu and c not in ps
           and re.sub(r"_(k|\d+)$", "", c) + "_k" not in ps]
    if xau:
        raise TuChoi(f"cột đưa ra R không có trong từ điển/biến phái sinh (không xác định được có phải định danh): "
                     f"{', '.join(xau)}")


# ─────────────────────────────── chạy R ───────────────────────────────
def chay_r(loai: str, ch: Dict[str, Any], df: Any, cot: Sequence[str], d: Path, gate: str,
           study: str) -> Dict[str, Any]:
    import cau_noi_r as R  # noqa: PLC0415

    try:
        rscript = R.tim_r()
    except Exception as e:  # noqa: BLE001
        raise KhongDoDuoc(f"không có R: {e}") from e
    kiem_cot_pii(d, study, cot)
    thu = d / "r"
    thu.mkdir(exist_ok=True)
    script = thu / f"{gate}_bo_sung.R"
    _ghi(script, R.kich_ban_bo_sung(loai))
    with tempfile.TemporaryDirectory(prefix="psb_") as tmp:
        tep_dl, tep_kq, tep_ch = Path(tmp) / "du_lieu.csv", Path(tmp) / "ket_qua.json", Path(tmp) / "cau_hinh.json"
        df[list(cot)].to_csv(tep_dl, index=False, encoding="utf-8")
        ch_r = dict(ch, goi_can=list(R.GOI_CAN_BO_SUNG[loai]))
        _ghi(tep_ch, json.dumps(ch_r, ensure_ascii=False))
        ma, out, err = R.chay_r(rscript, [str(script), str(tep_dl), str(tep_kq), str(tep_ch)], thu_muc=Path(tmp),
                                thoi_han=THOI_HAN_R)
        if ma != 0 or not tep_kq.is_file():
            thieu_goi = goi_r_thieu(err or "")
            if thieu_goi:
                raise KhongDoDuoc(f"R thiếu gói «{thieu_goi}» — cài bằng `python3 tools/cau_noi_r.py cai-goi`")
            raise RuntimeError("R lỗi (mã %s): %s" % (ma, ((err or out or "").strip()[-600:])))
        kq = json.loads(tep_kq.read_text(encoding="utf-8"))
    kq["script_r"] = str(script.relative_to(d))
    kq["chay_bang"] = f"Rscript --vanilla ({rscript})"
    return kq


_MAU_THIEU_GOI_R = re.compile(r"there is no package called [‘'\"“]([^’'\"”]+)[’'\"”]")


def goi_r_thieu(err: str) -> Optional[str]:
    """Tên gói R mà thông báo lỗi của R nói là chưa cài; None nếu không phải lỗi thiếu gói.

    23/11/2026: R in dấu nháy CONG ‘gói’ ở locale UTF-8 (Mac) nhưng nháy THẲNG 'gói' trên Windows/locale khác —
    mẫu cũ chỉ nhận nháy cong ⇒ trên Windows thiếu gói bị báo «R lỗi» thay vì «không đo được — cài gói»."""
    m = _MAU_THIEU_GOI_R.search(err or "")
    return m.group(1) if m else None


def _ghi(p: Path, noi_dung: str) -> None:
    tam = p.with_name(f".{p.name}.tam")
    with tam.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(noi_dung)
    os.replace(tam, p)


# ─────────────────────────────── điều phối một lượt ───────────────────────────────
def kiem_tach_trong_cum(df: Any, ch: Dict[str, Any]) -> Tuple[Any, Dict[str, Any]]:
    """Điều kiện để tách phơi nhiễm thành phần trong cụm và phần giữa các cụm (Begg và Parides 2003, PMID 12898546).

    Giữ ca đủ dữ liệu, vì trung bình của cụm phải tính trên đúng những người vào mô hình. Phơi nhiễm không thay đổi bên
    trong cụm nào ⇒ `TuChoi`: khi đó phơi nhiễm là đặc điểm của cụm, không có phép so trong cụm."""
    x, cum = ch["x"], ch["cum"]
    du = df.dropna(subset=list(dict.fromkeys([ch["outcome"], x, *ch["covariates"], cum]))).copy()
    if du.empty:
        raise TuChoi("trong_cum: không còn người nào đủ dữ liệu")
    thieu_ma = int(df.dropna(subset=list(dict.fromkeys([ch["outcome"], x, *ch["covariates"]])))[cum].isna().sum())
    nhom = du.groupby(cum)[x]
    so_doi = int((nhom.nunique() > 1).sum())
    if not so_doi:
        raise TuChoi(f"trong_cum: `{x}` không thay đổi bên trong bất kỳ cụm `{cum}` nào — phơi nhiễm là đặc điểm của "
                     "cụm, không tách được phần trong cụm")
    return du, {"so_cum": int(nhom.ngroups), "so_cum_co_thay_doi": so_doi,
                "so_nguoi_cum_khong_thay_doi": int((nhom.transform("nunique") <= 1).sum()), "so_thieu_ma_cum": thieu_ma}


def chuan_bi_r(loai: str, ch: Dict[str, Any], df: Any) -> Tuple[Dict[str, Any], Any, List[str], Dict[str, Any]]:
    """Biến đổi dữ liệu ở Python (quy tắc định trước, có test) rồi trả (cấu hình cho R, df, cột đưa ra R, nhật ký)."""
    nk: Dict[str, Any] = {}
    ch = dict(ch)
    df = df.copy()
    if ch.get("bien_thua"):
        bt = quy_tac_bien_thua(df, ch["bien_thua"]["bien"], ch["bien_thua"]["toi_thieu"])
        nk["bien_thua"] = bt
        ch = ap_bien_thua(ch, bt)
        ch.pop("bien_thua")
    ch.setdefault("phan_loai", [])
    ch.setdefault("covariates", [])
    if ch.get("quy_tac_cum"):
        df, _cum, nk["quy_tac_cum"] = ap_quy_tac_cum(df, ch["cum"], ch.pop("quy_tac_cum"))
    if loai == "thu_tu":
        bt = ch["bien_the"]
        if bt == "gop_muc":
            g = gop_muc_ket_cuc(df[ch["outcome"]].tolist(), int(ch["nguong_gop"]))
            nk["gop_muc"] = g
            df[ch["outcome"]] = df[ch["outcome"]].map(
                lambda v: v if (v is None or v != v) else float(g["anh_xa"][_ma(float(v))]))
        df, ch, gop = ap_gop_muc_thua(df, ch)
        if gop:
            nk["gop_muc_thua"] = gop
        if bt == "tuong_tac" and ch.get("ma_loai_z"):
            z = df[ch["z"]]
            loai_z = z.isin([float(m) for m in ch["ma_loai_z"]])
            nk["loai_vi_ma_z"] = int(loai_z.sum())
            df.loc[loai_z, ch["z"]] = None
        if bt == "phan_vi":
            ma, q = nhom_tu_phan_vi(df[ch["x"]].rename(ch["x"]), 4)
            df[".q"] = ma
            nk["diem_cat_phan_vi"] = q
        if bt == "anh_huong":
            can = [ch["outcome"], ch["x"], *ch["covariates"], ch["cum"]]
            du = df.dropna(subset=can).copy()
            giu, ng = danh_dau_anh_huong(du, ch["outcome"], [ch["x"], *ch["covariates"]], ch["phan_loai"])
            df = du.assign(**{".giu": giu})
            nk["anh_huong"] = {"quy_tac": "khoảng cách Cook > 4/n trong mô hình tuyến tính tương ứng", "nguong": ng,
                               "so_bo": int((giu == 0).sum())}
        if bt == "trong_cum":
            df, nk["trong_cum"] = kiem_tach_trong_cum(df, ch)
        ch.pop("gop_muc_thua", None)
        ch.pop("ma_loai_z", None)
        ch.pop("nguong_gop", None)
        ch.setdefault("x_phan_loai", False)
        ch.setdefault("kiem_po", False)
        ch.setdefault("hat_giong", 1)
    if loai == "ppo":
        ch.setdefault("nguong_brant", 0.05)
        ch.setdefault("so_lap", 1000)
        ch.setdefault("hat_giong", 1)
    if loai == "hon_hop":
        ch.setdefault("nguong_cum", 15)
    if loai == "firth":
        ch.setdefault("nguong_epv", 10)
        # 30/11/2026: nhánh Firth báo KTC bootstrap theo cụm (KTC hồ sơ bỏ qua cụm) — mặc định như ppo
        ch.setdefault("so_lap", 1000)
        ch.setdefault("hat_giong", 1)
        # 30/11/2026: số cụm dưới ngưỡng ⇒ kết quả Firth chỉ là THĂM DÒ (cùng ngưỡng mặc định với hon_hop, SAP §4)
        ch.setdefault("nguong_cum", 15)
    if loai == "trung_gian":
        ch.setdefault("phuong_phap", "quasi_bayes")
        ch.setdefault("so_mo_phong", 1000)
        ch.setdefault("hat_giong", 1)
        ch.setdefault("x_don_vi", 1)
        if ch["phuong_phap"] == "bootstrap_cum":
            ch.setdefault("so_lap", 1000)
    if loai == "trong_so":
        ch.setdefault("alpha", 0.05)
        ch.setdefault("x_don_vi", 1)
    # nhóm tham chiếu: SAU mọi phép gộp mức/bỏ biến (các phép đó dùng mã gốc), TRƯỚC khi giao cho R
    con = {b for b in bien_phan_loai_cua(loai, ch) if b in df.columns and (
        b == ch.get("x") or b in ch["covariates"])}
    tc = {b: m for b, m in (ch.pop("tham_chieu", None) or {}).items() if b in con}
    df = ap_tham_chieu(df, tc)
    if tc:
        nk["tham_chieu"] = tc
    if ch.get("x_phan_loai") and ch["x"] not in tc:  # nhóm so sánh luôn được ghi rõ, kể cả khi theo mặc định
        nk["tham_chieu"] = {ch["x"]: ma_tham_chieu(df[ch["x"]]), **tc}
    cot = [c for c in dict.fromkeys(
        [ch.get(k) for k in ("outcome", "x", "cum", "z", "m", "bien_ngay", "bien_khung") if ch.get(k)]
        + list(ch.get("covariates") or []) + [c for c in (".q", ".giu") if c in df.columns]) if c]
    return ch, df, cot, nk


def _df_chon_mo_hinh(study: str, loai: str, ch: Dict[str, Any], loc: Optional[str]) -> Any:
    """Quần thể dùng để CHỌN mô hình khi quy tắc khai `chon_tren` khác điều kiện lọc của chính phân tích (SAP BTM §5:
    chọn một lần trên toàn bộ N, dùng nguyên cho phân tích hẹp hơn); None ⇒ chọn trên chính quần thể phân tích."""
    chon = (ch.get("quy_tac_epv") or {}).get("chon_tren")
    if not chon or str(chon).strip() == str(loc or "").strip():
        return None
    return doc_df(study, cot_can(loai, ch), chon)[0]


def tinh(study: str, loai: str, ch: Dict[str, Any], loc: Optional[str], gate: str) -> Tuple[Dict[str, Any], int, Any]:
    """(kết quả, n dòng sau lọc, manifest khoá)."""
    d = thu_muc_de_tai(study)
    df, _csv, man = doc_df(study, cot_can(loai, ch), loc if loai not in QUAN_THE_RIENG else loc)
    # 05/12/2026 (G6-AUTO-14): sha256 ĐO LẠI trên chính tệp khoá vừa đọc — chép vào BẢN SAO manifest để `chay` ghi
    # tóm tắt
    man = {**(man or {}), "sha256_do_luc_chay": hashlib.sha256(Path(_csv).read_bytes()).hexdigest()}
    try:
        import bien_phai_sinh as BPS  # noqa: PLC0415

        ngay = BPS.doc_danh_muc_tu_dien(d, study).ngay
    except Exception:  # noqa: BLE001
        ngay = set()

    def mat_na(bt: str) -> Any:
        return danh_gia(df, bt, ngay)

    if loai == "bang_cheo":
        kq = bang_cheo(df, ch["hang"], ch.get("cot"), ch.get("nhan_thieu_hang"), ch.get("nhan_thieu_cot"))
    elif loai == "ty_le_khau":
        kq = {"khau": ty_le_khau(df, ch["khau"], mat_na, ch.get("mau_so_toi_thieu"), ch.get("mau_so_mo_ta"))}
    elif loai == "ty_le_huu_han":
        import pandas as pd  # noqa: PLC0415

        s = pd.to_numeric(df[ch["bien"]], errors="coerce").dropna()
        N = doc_n_khung(tep_de_tai(d, ch["tep_khung"]), ch["khoa_khung"])
        if ch.get("mo_duoc"):  # đếm trên MỌI hồ sơ đã chọn (không lọc quần thể) — cả hồ sơ bị loại
            day, _c, _m = doc_df(study, cot_can(loai, ch), None)
            so_mo, so_du = (int(danh_gia(day, ch[k], ngay).sum()) for k in ("mo_duoc", "du_tieu_chuan"))
            uoc = {"N_khung_mau": N, "so_ho_so_da_chon": int(len(day)), "so_mo_duoc": so_mo, "so_du_tieu_chuan": so_du}
            if len(day) >= N:
                kq = {"khong_chay": {"ma": "khong_ap_dung", "ly_do": f"đã chọn hết khung mẫu ({len(day)}/{N:g} hồ sơ) "
                                     "— n là toàn bộ người đủ tiêu chuẩn, không hiệu chỉnh quần thể hữu hạn"},
                      "uoc_tinh_N": uoc}
            else:
                n_uoc = n_du_tieu_chuan_uoc_tinh(N, so_mo, so_du)
                kq = {**ty_le_huu_han(int((s == 1).sum()), int(len(s)), n_uoc), "uoc_tinh_N": uoc}
        else:
            kq = ty_le_huu_han(int((s == 1).sum()), int(len(s)), N)
    elif loai == "so_sanh_hai_nhom":
        kq = so_sanh_hai_nhom(df, ch, mat_na)
    elif loai == "dap_ung":
        kq = dap_ung(doc_csv(tep_de_tai(d, ch["tep_so"])), df, ch, mat_na,
                     doc_so_rut(tep_de_tai(d, ch["tep_rut"]), ch["khoa_rut"]) if ch.get("tep_rut") else None)
    elif loai == "phan_bo_diem":
        kq = phan_bo_diem(df, ch["bien"], ch["san"], ch["tran"], float(ch.get("nguong_san_tran") or 15))
    elif loai == "tin_cay":
        kq = tin_cay(df, ch)
    elif loai == "tuong_quan":
        kq = tuong_quan(df, ch["x"], ch["y"], ch.get("cum"), ch.get("so_lap"), ch.get("hat_giong"),
                        ch.get("quy_tac_cum"))
    elif loai == "poisson_chia_nhom":
        import gate_contract as GC  # noqa: PLC0415
        import run_stats_analysis as RSA  # noqa: PLC0415

        kq = poisson_chia_nhom(df, ch, _df_chon_mo_hinh(study, loai, ch, loc))
        for mh in (kq.get("tuyen_tinh"), kq.get("chia_nhom")):
            if isinstance(mh, dict):
                mh["ten_ty_so"] = RSA.ten_ty_so_poisson(GC.resolve_design_code(d, default="")[0])
    elif loai in LOAI_CHAN_DOAN:
        kq = chan_doan_mo_hinh(df, loai, ch, _df_chon_mo_hinh(study, loai, ch, loc))
    elif loai == "ty_le_theo_muc":
        kq = ty_le_theo_muc(df, ch["bien"], ch["ket_cuc"])
    elif loai == "don_bien":
        kq = don_bien(df, ch)
    elif loai == "dong_thuan":
        import pandas as pd  # noqa: PLC0415

        da = pd.read_csv(tep_de_tai(d, ch["tep_a"]), encoding="utf-8-sig")
        db = pd.read_csv(tep_de_tai(d, ch["tep_b"]), encoding="utf-8-sig")
        import bien_phai_sinh as BPS  # noqa: PLC0415

        np_ = ch.get("nhom_phu") or {}
        cot_bt = [c for bt in (ch.get("dieu_kien_a"), np_.get("dieu_kien_a")) if bt
                  for c in BPS.cot_cua_cay(BPS.phan_tich(bt))]
        can = [c for c in [*ch["bien_phan_loai"], *ch["bien_dem"], *(np_.get("bien") or []), *cot_bt]
               if c not in da.columns or c not in db.columns]

        nhap = truong_nhap_tay(d, study, [c for c in da.columns if c in db.columns])  # trước khi thêm biến phái sinh
        try:  # biến phái sinh tính trên MỖI bản bằng cùng công thức đã duyệt
            da, _ = BPS.ap_dung_cho_phan_tich(da, d, study, can)
            db, _ = BPS.ap_dung_cho_phan_tich(db, d, study, can)
        except (BPS.TuChoi, BPS.LoiCongThuc) as e:
            raise TuChoi(f"biến phái sinh trên bản trích — {e}") from e
        kq = dong_thuan(da, db, ch, lambda bt: danh_gia(da, bt, ngay), nhap)
    elif loai in LOAI_R:
        ch_r, df_r, cot, nk = chuan_bi_r(loai, ch, df)
        for k in ("tep_n_tang", "tep_bo_ve"):
            if ch_r.get(k):
                try:
                    ch_r[k] = str(tep_de_tai(d, ch_r[k]))
                except KhongDoDuoc:
                    if k == "tep_n_tang":
                        raise
                    ch_r[k] = ""
        kq = chay_r(loai, ch_r, df_r, cot, d, gate, study)
        for k in ("quy_tac_cum", "tham_chieu"):  # cùng chỗ với poisson_chia_nhom: G7 và mục lục kết quả đọc ở đây
            if k in nk:
                kq[k] = nk.pop(k)
        if nk:
            kq["tien_xu_ly"] = nk
    else:
        raise TuChoi(f"loại không hỗ trợ: {loai}")
    return kq, int(len(df)), man


# ─────────────────── ước lượng của phân tích bổ sung trong chỉ mục SAP (26/12/2026) ───────────────────
# Chỉ mục là trang người nghiên cứu mở đầu tiên. Phân tích bổ sung từng chỉ để lại TÊN các khoá ở đó: cột ước lượng
# trống, biểu đồ thiếu dòng, và phân tích phụ có p không được dán nhãn thăm dò (nhãn tính từ p của chỉ mục). Mỗi loại
# dưới đây lấy đúng ước lượng mà bản thảo (`run_g7_auto.KHOI_BO_SUNG_G7`) trình bày.
def _vi(x: Any, cs: int = 2) -> str:
    return f"{float(x):.{cs}f}".replace(".", ",") if isinstance(x, (int, float)) and math.isfinite(x) else "—"


def _dong_cm(nhan: str, x: Any, kieu: str = "ty_so", **them: Any) -> List[Dict[str, Any]]:
    """Một dòng ước lượng; [] khi không có số. `kieu`: ty_so · phan_tram (0–1) · chenh · he_so. `phu`: dòng đi kèm,
    không phải ước lượng chính. `ve: False`: tỷ số của một phép so khác, không đứng chung biểu đồ với phơi nhiễm.
    `thuoc_do`: tên thước đo trên biểu đồ khi nhãn còn kèm cách ước lượng."""
    if not isinstance(x, dict) or x.get("uoc_luong") is None:
        return []
    return [{"nhan": nhan, "kieu": kieu, "uoc_luong": x["uoc_luong"], "ci_95": x.get("ci_95"), "p": x.get("p"), **them}]


def moi_don_vi(k: Any) -> str:
    """« (mỗi k đơn vị)» — ước lượng của phơi nhiễm đo bằng số không đọc được khi thiếu k."""
    if isinstance(k, bool) or not isinstance(k, (int, float)) or k == 1:
        return ""
    return f" (mỗi {_vi(k, 0 if float(k).is_integer() else 2)} đơn vị)"


def _nhan_or(ch: Dict[str, Any], ten: str = "OR chung", dv: bool = True) -> str:
    return f"{ten} {'hiệu chỉnh' if ch.get('covariates') else 'thô'}{moi_don_vi(ch.get('x_don_vi')) if dv else ''}"


def _cm_thu_tu(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    bt = b.get("bien_the")
    nhan = _nhan_or(ch, dv=bt not in ("rcs", "phan_vi"))  # so hai phân vị hoặc hai nhóm: không theo đơn vị
    if bt == "rcs":
        ra = _dong_cm(f"{nhan}, phân vị 75 so với phân vị 25", b.get("or_p75_so_p25"), ve=False)
        return ra + ([{"nhan": "phi tuyến", "kieu": "p", "p": b["p_phi_tuyen"], "phu": True}]
                     if b.get("p_phi_tuyen") is not None else []), None
    if bt == "phan_vi":
        return [h for i, (k, x) in enumerate((b.get("nhom_phan_vi") or {}).items())
                for h in _dong_cm(f"{nhan}, {k}" if not i else k, x, ve=False)], None
    if bt == "trong_cum":
        return _dong_cm(f"{nhan} trong cùng cụm", b.get("x_trong_cum"), thuoc_do=nhan) + _dong_cm(
            "giữa các cụm", b.get("x_giua_cum"), phu=True), None
    if bt == "tuong_tac":
        hai = [moi_don_vi(ch.get(k)).strip(" ()") for k in ("x_don_vi", "z_don_vi")]
        return _dong_cm("tương tác, tỷ số của hai OR" + (f" ({hai[0]} của {ch.get('x')}, {hai[1]} của {ch.get('z')})"
                                                         if all(hai) else ""), b.get("tuong_tac"), ve=False), None
    if bt == "anh_huong":
        return [h for x in (b.get("x_bo_anh_huong") or {}).values()
                for h in _dong_cm(f"{nhan}, bỏ {b.get('so_bo')} quan sát ảnh hưởng", x, thuoc_do=nhan)], None
    x, bien, ra = b.get("x") or {}, str(ch.get("x")), []
    tc = (b.get("tham_chieu") or {}).get(bien)
    for i, (k, v) in enumerate(x.items()):
        muc = k[len(bien) + 1:] if ch.get("x_phan_loai") and k.startswith(f"{bien}_") else ""
        ten = nhan if not muc else (f"{nhan}, " if not i else "") + f"mức {muc}" + (
            f" so với mức {tc}" if tc is not None and not i else "")
        ra += _dong_cm(ten, v, **({"ve": False} if bt == "yeu_to" else {}))
    mi = b.get("mi")
    if isinstance(mi, dict) and len(mi.get("x") or {}) == 1 and mi.get("so_dong_co_thieu") != 0:
        ra += _dong_cm(f"gán đa trị m = {mi.get('so_lan_gan')}", next(iter(mi["x"].values())), phu=True,
                       gan_da_tri=mi.get("so_lan_gan"))
    return ra, None


def _cm_ppo(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    ra = []
    for k, x in (b.get("theo_nguong") or {}).items():
        ten, _, ng = str(k).partition("@")
        if ten == str(ch.get("x")) or ten.startswith(f"{ch.get('x')}_"):
            nhan = "mọi ngưỡng" if ng == "chung" else ng.replace(">", " > ")
            ra += _dong_cm((f"{_nhan_or(ch, 'OR')}, " if not ra else "") + nhan,
                           {"uoc_luong": x.get("or"), "ci_95": x.get("ci_95")}, ve=False)
    return ra, None


def _cm_firth(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    firth = b.get("quy_tac") == "firth"
    x = b.get("firth" if firth else "hop_ly_cuc_dai") or {}
    ten = "phạt Firth" if firth else "hợp lý cực đại"
    ra = _dong_cm(f"{_nhan_or(ch, 'OR', dv=False)}, {ten}{moi_don_vi(ch.get('x_don_vi'))}", x,
                  thuoc_do=_nhan_or(ch, "OR"))
    return ra, None if ra else f"{ten}: {x.get('loi') or 'không có ước lượng'}"


def _cm_trong_so(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    """Tỷ lệ nằm ở khoá `p` của nguồn (tỷ lệ có trọng số, không phải giá trị p) — chép sang `uoc_luong`."""
    t, g, q = b.get("ty_le_chinh") or {}, b.get("gioi_han_bo_ve") or {}, b.get("quy_tac") or {}
    ra = _dong_cm(f"{_nhan_or(ch, dv=False)} có trọng số khảo sát{moi_don_vi(ch.get('x_don_vi'))}", b.get("svyolr"),
                  thuoc_do=_nhan_or(ch))
    ra += _dong_cm(f"tỷ lệ {'có' if b.get('phan_tich_chinh_muc_tieu_1') == 'co_trong_so' else 'không'} trọng số",
                   {"uoc_luong": t.get("p"), "ci_95": [t.get("thap"), t.get("cao")]}, "phan_tram")
    if b.get("che_do") == "gioi_han_bo_ve":
        return ra, (f"tính cả người bỏ về: từ {_vi(100 * g['thap'], 1)}% tới {_vi(100 * g['cao'], 1)}%"
                    if g.get("trang_thai") == "da_tinh" else "chưa tính được giới hạn người bỏ về")
    return ra, None if q.get("kich_hoat") else "quy tắc trọng số không kích hoạt"


def _cm_trung_gian(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    u = b.get("uoc_luong") or {}
    dau = f"tác động gián tiếp{moi_don_vi(ch.get('x_don_vi'))}"
    return [h for i, (k, ten) in enumerate((("acme", dau), ("ade", "trực tiếp"), ("tong", "chung")))
            for h in _dong_cm(ten, u.get(k), "chenh", **({"phu": True} if i else {}))], None


def _cm_ty_le(nhan: str, x: Dict[str, Any], tu: str, mau: str, ci: str = "ci_95") -> List[Dict[str, Any]]:
    if x.get(mau) is None:
        return []
    ghi = {"ghi": x["ly_do_nguong"]} if x.get("ly_do_nguong") else {}
    if x.get("chi_dem") or x.get("ty_le") is None:
        return [{"nhan": nhan, "kieu": "dem", "tu": x.get(tu), "mau": x[mau], **ghi}]
    return _dong_cm(nhan, {"uoc_luong": x["ty_le"], "ci_95": x.get(ci)}, "phan_tram", tu=x.get(tu), mau=x[mau], **ghi)


def _cm_bang_cheo(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    if b.get("loai") != "mot_chieu":
        return [], f"bảng {len(b.get('muc_hang') or [])} × {len(b.get('muc_cot') or [])}, n = {b.get('N')}"
    return [], "; ".join([f"n = {b.get('N')}", *(  # mức đã là chữ («Chưa có creatinin dùng được») thì không thêm «mức»
        f"{'' if ' ' in str(x.get('muc')) else 'mức '}{x.get('muc')}: {_vi(100 * x['ty_le'], 1)}%"
        for x in b.get("muc") or [] if x.get("ty_le") is not None)])


def _cm_phan_bo(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    ds = b.get("bien") or {}
    cham = [f"`{k}`" for k, x in ds.items() if x.get("han_che_do_luong")]
    dau = "; ".join(f"`{k}` trung bình {_vi(x.get('tb'))} (độ lệch chuẩn {_vi(x.get('dlc'))})" for k, x in ds.items()) \
        if len(ds) <= 2 else f"{len(ds)} biến"
    nguong = f"{_vi(b.get('nguong_san_tran_pct'), 0)}%"
    return [], dau + (f"; chạm sàn hoặc trần trên {nguong}: {', '.join(cham)}" if cham else
                      f"; không biến nào chạm sàn hoặc trần trên {nguong}")


def _cm_tin_cay(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    a = {k: x["alpha"] for k, x in (b.get("thang") or {}).items() if x.get("alpha") is not None}
    return [], "Cronbach α: " + "; ".join(f"{k} {_vi(v)}" for k, v in a.items()) if a else "không thang nào tính được α"


def _cm_vif(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    g, v = b.get("gvif") or {}, b.get("vif") or {}
    # biến phân loại đã có GVIF thì không lấy VIF của từng biến giả (phụ thuộc nhóm tham chiếu)
    so = {k: x for k, x in v.items() if not any(k == f or k.startswith(f"{f}_") for f in g)}
    phan = []
    for ten, ds in (("GVIF lớn nhất", {k: x["gvif"] for k, x in g.items()}),
                    (f"VIF lớn nhất{' của biến còn lại' if g else ''}", so)):
        if ds:
            m = max(ds, key=ds.__getitem__)
            phan.append(f"{ten} {_vi(ds[m])} (`{m}`)")
    return [], "; ".join(phan) or "không tính được"


def _cm_chan_doan(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    h = b.get("hieu_chuan") or {}
    return [{"nhan": f"Box–Tidwell {x.get('bien')}", "kieu": "p", "p": x.get("p"), "phu": True, "chan_doan": True}
            for x in b.get("tuyen_tinh") or [] if x.get("p") is not None], (
        f"hiệu chuẩn lệch trung bình {_vi(100 * h['lech_trung_binh'], 1)} điểm phần trăm"
        if h.get("lech_trung_binh") is not None else None)


def _cm_dong_thuan(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    tl = [x["ty_le"] for x in (b.get("truong") or {}).values() if x.get("ty_le") is not None]
    if not tl:
        return [], "không trường nào tính được"
    lech = sum(x < 1 for x in tl)
    return [], (f"{lech}/{len(tl)} trường nhập tay có hồ sơ lệch, đồng thuận thấp nhất {_vi(100 * min(tl), 1)}%; "
                if lech else f"cả {len(tl)} trường nhập tay khớp ở mọi hồ sơ; "
                ) + f"{b.get('n_cap')} hồ sơ trích hai lần"


def _cm_poisson(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    """PR (RR) của phơi nhiễm trong mô hình đã chia nhóm; phơi nhiễm bị chia thì mỗi nhóm một dòng, so với nhóm
    thấp nhất."""
    from dien_giai_ket_qua import ten_ty_so  # noqa: PLC0415

    m, g = b.get("chia_nhom") or {}, str(ch.get("group"))
    ten = (m.get("nhom_bien") or {}).get(f"{g}_q")
    nhan, ra = _nhan_or(ch, ten_ty_so(m)), []
    for x in m.get("results") or []:
        v = str(x.get("variable"))
        if v in (ten or [g]):
            muc = f"nhóm {v[len(g) + 3:]}" + ("" if ra else " so với nhóm 1") if ten else ""
            ra += _dong_cm(muc if ra else nhan + (f", {muc}" if muc else ""),
                           {"uoc_luong": x.get("PR_adj"), "ci_95": x.get("CI_95"), "p": x.get("p")},
                           **({"ve": False} if ten else {}))
    return ra, f"{b.get('so_nhom')} nhóm thay cho đường thẳng, n = {b.get('n_ca_du')}"


def _cm_don_bien(b: Dict[str, Any], ch: Dict[str, Any]) -> tuple:
    yt = b.get("yeu_to") or {}
    hong = [k for k, x in yt.items() if x.get("loi")]
    return [], f"{len(yt)} yếu tố, mỗi yếu tố một phép so riêng" + (
        f"; không tính được: {', '.join(hong)}" if hong else "")


#: loại phân tích bổ sung → (các dòng ước lượng, câu tóm khi không có một con số đại diện). Phủ đủ `LOAI` (test khoá).
TOM_CHI_MUC: Dict[str, Callable[[Dict[str, Any], Dict[str, Any]], tuple]] = {
    "thu_tu": _cm_thu_tu, "ppo": _cm_ppo, "firth": _cm_firth, "trong_so": _cm_trong_so, "trung_gian": _cm_trung_gian,
    "hon_hop": lambda b, ch: (_dong_cm(f"{_nhan_or(ch)}, hệ số chặn ngẫu nhiên theo cụm", b.get("x"),
                                       thuoc_do=_nhan_or(ch)), None),
    "tuong_quan": lambda b, ch: (_dong_cm("Spearman ρ" + (f" với {ch.get('y')}" if ch.get("y") else ""), {
        **(b.get("spearman") or {}), "uoc_luong": (b.get("spearman") or {}).get("rho")}, "he_so"), None),
    "dap_ung": lambda b, ch: (_cm_ty_le("đáp ứng chung", (b.get("ty_le") or {}).get("dap_ung_chung") or {},
                                        "tu", "mau"), None),
    "ty_le_khau": lambda b, ch: ([h for x in b.get("khau") or []
                                  for h in _cm_ty_le(str(x.get("nhan")), x, "n", "N")], None),
    "ty_le_huu_han": lambda b, ch: (_cm_ty_le("tỷ lệ, hiệu chỉnh quần thể hữu hạn", b, "k", "n", "ci_95_fpc"), None),
    "ty_le_theo_muc": lambda b, ch: ([], f"tỷ lệ theo từng mức của {len(b.get('bien') or {})} biến"),
    "so_sanh_hai_nhom": lambda b, ch: ([], "; ".join(
        f"{x.get('nhan')} n = {x.get('n')}" for x in (b.get("nhom") or {}).values()) + " (mô tả)"),
    "poisson_chia_nhom": _cm_poisson, "bang_cheo": _cm_bang_cheo, "phan_bo_diem": _cm_phan_bo, "tin_cay": _cm_tin_cay,
    "vif": _cm_vif, "chan_doan_logistic": _cm_chan_doan, "dong_thuan": _cm_dong_thuan, "don_bien": _cm_don_bien,
}


def tom_chi_muc(loai: Any, b: Any, ch: Any = None) -> Dict[str, Any]:
    """{"dong", "chu", "co_p"} của một phân tích bổ sung cho chỉ mục SAP. `co_p`: phân tích báo p của một phép so (p của
    chẩn đoán mô hình không tính) ⇒ phân tích phụ, nhóm nhỏ như vậy phải mang nhãn thăm dò khi SAP không hiệu chỉnh."""
    if loai not in TOM_CHI_MUC or not isinstance(b, dict) or b.get("khong_chay"):
        return {"dong": [], "chu": None, "co_p": False}
    dong, chu = TOM_CHI_MUC[loai](b, ch if isinstance(ch, dict) else {})
    p = [x.get("p") for x in dong if not x.get("chan_doan")]
    if loai == "don_bien":
        p += [(x.get("kiem_dinh") or {}).get("p") for x in (b.get("yeu_to") or {}).values()]
    ra = {"dong": dong, "chu": chu, "co_p": any(isinstance(v, (int, float)) for v in p)}
    if loai == "bang_cheo" and b.get("loai") == "mot_chieu" and b.get("bien"):
        ra["bien_muc"] = str(b["bien"])  # biến có các mức vừa liệt kê, để trang chỉ mục in nhãn của mức
    return ra


def _bang_doc_duoc(gate: str, loai: str, kq: Dict[str, Any], dac_ta: Optional[Dict[str, Any]],
                   nhan: Optional[Dict[str, Any]] = None) -> List[str]:
    """Bảng kết quả cho người đọc, dựng bằng CÙNG hàm với bản thảo (`run_g7_auto.KHOI_BO_SUNG_G7`) nên trang kết quả
    và bản thảo không thể in hai số khác nhau. Bỏ nhãn đối chiếu của bản nháp, cảnh báo của G6 viết thành câu. `nhan` =
    nhãn biến của đề tài: có thì tên máy đổi sang nhãn như ở bản thảo (27/12/2026: trang từng in mã trần `nhom_g=6`)."""
    import ban_nop_g7 as BN  # noqa: PLC0415
    import chuan_trinh_bay as CTB  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415 — mô-đun lớn, chỉ nạp khi ghi trang

    if isinstance(kq.get("khong_chay"), dict):
        return [f"Không chạy, theo điều kiện SAP định trước: {kq['khong_chay'].get('ly_do')}.", ""]
    tt = json.loads(json.dumps({"loai_bo_sung": loai, "bo_sung": kq, "dac_ta_phan_tich": dac_ta or {}}))
    ra = []
    for d in G7.gan_ten_bien(G7.hien_so_g6(G7._khoi_bo_sung_g6(tt, f"{gate}_analysis_summary.json", gate)), nhan or {}):
        s = d.replace(G7.NHAN_DOI_CHIEU_G6, "").rstrip()
        if s != d.rstrip() and not s.startswith(("|", "*")) and (s[-1:].isalnum() or s[-1:] in "`)%»"):
            s += "."  # câu bỏ nhãn đối chiếu thì kết bằng dấu chấm
        ra.append(re.sub(r"^\[CẦN THỐNG KÊ VIÊN — G6 (cảnh báo|báo lỗi|không tính được)([^:]*): (.*)\]$",
                         lambda m: f"*{CTB.hoa_dau(m.group(1))}{m.group(2)}:* {m.group(3)}", s))
    return BN._dau_tru("\n".join(ra)).split("\n")


def md_ket_qua(study: str, gate: str, loai: str, kq: Dict[str, Any], dac_ta: Optional[Dict[str, Any]] = None,
               nhan: Optional[Dict[str, Any]] = None) -> str:
    """26/12/2026: trang này từng chỉ có một khối JSON, cắt ở ký tự 20.000 mà không báo — người đọc không có bảng nào,
    và số nằm sau chỗ cắt thì bản diễn giải G6.5 không truy được về tệp."""
    dong = [f"# Kết quả phân tích bổ sung theo SAP — {study} · {gate}", "", f"- Loại: `{loai}`", f"- {NOI_BO}", ""]
    try:
        dong += _bang_doc_duoc(gate, loai, kq, dac_ta, nhan)
    except Exception as e:  # noqa: BLE001 — số đã tính xong; trang không dựng được bảng không được làm hỏng lượt chạy
        dong += [f"Chưa dựng được bảng cho loại này ({type(e).__name__}: {e}); số nguyên văn ở dưới.", ""]
    dong += ["## Số nguyên văn", "", "```json", json.dumps(kq, ensure_ascii=False, indent=1), "```", "", CAN_KIEM]
    return "\n".join(dong) + "\n"


def chay(study: str, gate: str, loai: str, ch: Dict[str, Any], loc: Optional[str]) -> int:
    loi = kiem_cau_hinh(loai, ch)
    if loi:
        raise TuChoi("; ".join(loi))
    _g4_da_khoa(study)
    kq, n, man = tinh(study, loai, ch, loc, gate)
    d = thu_muc_de_tai(study)
    luc = datetime.now().isoformat(timespec="seconds")
    man = man or {}
    tom = {"gate": gate, "study": study, "loai_bo_sung": loai, "n_total": n, "bo_sung": kq,
           "dac_ta_phan_tich": {"loai_bo_sung": loai, "cau_hinh": ch, **({"loc": loc} if loc else {})},
           "generated": luc, "chay_luc": luc,
           "data_lock": {"locked_dataset_path": man.get("locked_dataset_path"), "sha256": man.get("sha256"),
                         "sha256_do_luc_chay": man.get("sha256_do_luc_chay"),
                         "lock_date": man.get("lock_date"), "approved_by": man.get("approved_by"),
                         "sap_version": man.get("sap_version")},
           "disclaimer": CAN_KIEM}
    _ghi(d / f"{gate}_analysis_summary.json", json.dumps(tom, ensure_ascii=False, indent=1))
    import hinh_g6 as HG6  # noqa: PLC0415 — nguồn nhãn biến chung của hình, bản thảo và trang này

    _ghi(d / f"{gate}_ket_qua.md",
         md_ket_qua(study, gate, loai, kq, tom["dac_ta_phan_tich"], HG6._nhan_de_tai(d, study)))
    print(f"✓ {loai}: {d / f'{gate}_ket_qua.md'}\n{CAN_KIEM}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Phân tích SAP bổ sung (trước đây «chờ làm tay») trên dữ liệu đã khoá")
    ap.add_argument("--study", required=True)
    ap.add_argument("--gate", default="G6")
    ap.add_argument("--data", default=None, help="(bỏ qua — luôn dùng dữ liệu ĐÃ KHOÁ của đề tài)")
    ap.add_argument("--loai", required=True, choices=sorted(LOAI))
    ap.add_argument("--cau-hinh", required=True, help="cấu hình JSON của loại")
    ap.add_argument("--loc", default=None)
    ap.add_argument("--kiem-cheo", action="store_true", help="(không áp dụng — phân tích bổ sung không kiểm chéo)")
    a = ap.parse_args(argv)
    try:
        ch = json.loads(a.cau_hinh)
    except ValueError as e:
        print(f"✗ DỪNG: --cau-hinh không phải JSON: {e}\n{CAN_KIEM}")
        return 3
    try:
        return chay(a.study, a.gate, a.loai, ch, a.loc)
    except TuChoi as e:
        print(f"✗ DỪNG: {e}\n{CAN_KIEM}")
        return 3
    except KhongDoDuoc as e:
        print(f"⚪ KHÔNG ĐO ĐƯỢC: {e}\n{CAN_KIEM}")
        return 2
    except Exception as e:  # noqa: BLE001 — lỗi tính phải thành thông điệp, không sập chay_sap_g6
        print(f"✗ LỖI: {type(e).__name__}: {e}\n{CAN_KIEM}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
