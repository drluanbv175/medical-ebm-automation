"""Danh sách phương pháp NGOÀI PHẠM VI bộ máy G6 — máy đọc (06/12/2026, phần B của đánh giá cổng G6, bác sĩ duyệt (b)).

Vì sao: trước bản vá, SAP §4 khai một phương pháp bộ máy CHƯA chạy thì bộ đọc vẫn quy về họ gần nhất và mọi chốt xanh
âm thầm — «zero-inflated nhị thức âm» ⇒ họ nhi_thuc_am (bộ máy chạy nhị thức âm thường, script glm.nb qua G6-AUTO-09);
«IPTW rồi Cox có trọng số» ⇒ họ cox (script coxph KHÔNG trọng số qua); «ghép cặp điểm xu hướng rồi logistic» ⇒ họ
logistic (logistic trên mẫu chưa ghép qua); «Bland–Altman có đo lặp» ⇒ họ linear. Nay: `hop_dong_sap.NGOAI_PHAM_VI` +
`phuong_phap_ngoai_pham_vi` (hợp đồng v6 `ngoai_pham_vi`) ⇒ chay_sap_g6 từ chối chạy; G6-AUTO-09 ĐỎ khi script không có
lời gọi đúng phương pháp hoặc tóm tắt có lượt chạy của bộ máy, ⚪ (chưa đo được — không bao giờ xanh) khi script có.

Nguồn tham chiếu phương pháp (đã tra 06/12/2026): Bland & Altman 1999 (PMID 10501650 — Bland–Altman có đo lặp); Austin
2011 (PMID 21818162 — ghép cặp điểm xu hướng); Gardner 1995 (PMID 7501743 — quasi-Poisson/nhị thức âm). Cần bác sĩ kiểm
chứng.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT / "tools"), str(REPO_ROOT / "tests"), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chay_sap_g6 as CS6  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402

from tests.test_hop_dong_sap_20261123 import MA, _sap, _so_cai_g4, _thu_muc  # noqa: E402


def _ma(sap4: str) -> list[str]:
    return [x["ma"] for x in HD.phuong_phap_ngoai_pham_vi(sap4)]


# ───────────────────────────── (a) bảng máy đọc nhất quán ─────────────────────────────
def test_bang_ngoai_pham_vi_nhat_quan():
    ma = [m for m, _, _ in HD.NGOAI_PHAM_VI]
    # 17/12/2026: + hai mục kết hợp ca–thuần tập, + ba mục chuỗi ca tự đối chứng, + ba mục nghiên cứu sinh thái,
    # + bốn mục liên quan di truyền (loại 12), + bốn mục thử nghiệm giai thừa (loại 13)
    # 24/12/2026: + mô hình dự báo kết cục thời gian tới biến cố
    assert len(ma) == len(set(ma)) == 35
    assert set(HD.GOI_Y_NGOAI_PHAM_VI) == set(ma) and all(HD.GOI_Y_NGOAI_PHAM_VI.values())
    # mọi mục có mẫu nhận diện script (thiếu ⇒ G6-AUTO-09 đỏ vĩnh viễn kể cả khi thống kê viên chạy đúng)
    assert set(G6Q._NGOAI_PHAM_VI_SCRIPT) == set(ma)
    # mã ngoài phạm vi KHÔNG trùng họ bộ máy chạy được (dời mục khỏi bảng CÙNG lúc thêm họ vào HO_SAP)
    assert not set(ma) & {ho for ho, _ in HD.HO_SAP}
    # mỗi mục hoặc có mẫu dò trực tiếp, hoặc là mục kết hợp dò trong phuong_phap_ngoai_pham_vi
    ket_hop = {"chon_poisson_nb", "nb_hon_hop", "iptw_nb", "iptw_song_con", "iptw_do_lap", "bland_altman_lap",
               "dong_thuan_nhieu_pp", "mot_nhanh_nhieu_giai_doan",
               # 11/12/2026 (YC-06): gộp mạng lưới hai nhánh có bộ máy — chỉ «có thử nghiệm nhiều nhánh» còn ngoài
               "gop_mang_luoi_nhieu_nhanh",
               # 17/12/2026 (ca–thuần tập, loại 8/23): tiểu thuần tập phân tầng · ca–thuần tập + nguy cơ cạnh tranh
               "ca_thuan_tap_phan_tang", "ca_thuan_tap_canh_tranh",
               # 17/12/2026 (chuỗi ca tự đối chứng, loại 10/23): chỉ dò khi §4 là SCCS (tuổi/mùa · nhiều đợt · kết thúc
               # quan sát phụ thuộc biến cố)
               "sccs_tuoi_mua", "sccs_nhieu_dot", "sccs_ket_thuc_phu_thuoc",
               # 17/12/2026 (nghiên cứu sinh thái, loại 11/23): chỉ dò khi §4 là sinh thái (không gian · đa mức ·
               # chuỗi thời gian)
               "sinh_thai_khong_gian", "sinh_thai_da_muc", "sinh_thai_chuoi_thoi_gian",
               # 17/12/2026 (liên quan di truyền, loại 12/23 · thử nghiệm giai thừa, loại 13/23): chỉ dò khi §4 là
               # họ đó
               "di_truyen_toan_he_gen", "di_truyen_don_boi", "di_truyen_gan_kieu_gen", "di_truyen_gia_dinh",
               "giai_thua_bo_phan", "giai_thua_nhieu_yeu_to", "giai_thua_cum", "giai_thua_ket_cuc_khac",
               "du_bao_song_con"}
    assert set(HD._NPV_MAU) | ket_hop == set(ma) and not set(HD._NPV_MAU) & (ket_hop - {"nb_hon_hop"})


# ───────────────────────────── (b) dò đúng — mỗi mục một câu SAP thật ─────────────────────────────
@pytest.mark.parametrize("sap4, mong", [
    ("Hồi quy nhị thức âm zero-inflated (ZINB) cho số đợt cấp", ["zero_inflated"]),
    ("Mô hình zero-inflated Poisson cho số lần nhập viện", ["zero_inflated"]),
    ("Zero-inflated negative binomial regression (pscl::zeroinfl)", ["zero_inflated"]),
    ("Mô hình hurdle nhị thức âm", ["hurdle"]),
    ("Hồi quy nhị thức âm NB1 (phương sai tuyến tính), glmmTMB nbinom1", ["nb1"]),
    ("Negative binomial type 1 regression with log link", ["nb1"]),
    ("Hồi quy quasi-Poisson với offset log(thời gian)", ["quasi_poisson"]),
    ("Hồi quy Poisson; nếu quá phân tán (p < 0,05) thì dùng nhị thức âm", ["chon_poisson_nb"]),
    ("Poisson regression; if overdispersion is present, negative binomial regression", ["chon_poisson_nb"]),
    ("Mô hình hỗn hợp nhị thức âm cho số đợt cấp lặp lại", ["nb_hon_hop"]),
    ("Nhị thức âm có hiệu ứng ngẫu nhiên (glmer.nb) theo người", ["nb_hon_hop"]),
    ("IPTW (trọng số nghịch đảo xác suất điều trị) rồi hồi quy nhị thức âm", ["iptw_nb"]),
    ("Ghép cặp điểm xu hướng 1:1 (PSM) rồi hồi quy logistic; IPTW độ nhạy", ["ghep_cap_ps"]),
    ("Propensity score matching (caliper 0,2 SD) then conditional analysis", ["ghep_cap_ps"]),
    ("IPTW rồi mô hình Cox có trọng số; hazard ratio", ["iptw_song_con"]),
    ("IPTW; đường Kaplan–Meier có trọng số", ["iptw_song_con"]),
    ("IPTW; mô hình Fine–Gray có trọng số cho biến cố cạnh tranh", ["iptw_song_con"]),
    ("IPTW; mô hình hỗn hợp cho đo lặp", ["iptw_do_lap"]),
    ("Bland–Altman có đo lặp bằng mô hình hỗn hợp tuyến tính", ["bland_altman_lap"]),
    ("Bland–Altman cho nhiều lần đo trên mỗi người (giới hạn đồng thuận)", ["bland_altman_lap"]),
    ("Bland–Altman; giới hạn đồng thuận từ mô hình hỗn hợp tuyến tính, hệ số chặn ngẫu nhiên theo người",
     ["bland_altman_lap"]),
    ("Bland–Altman cho ba máy đo; ICC(A,1) đồng thuận", ["dong_thuan_nhieu_pp"]),
    # 08/12/2026: một nhánh nhiều hơn hai giai đoạn — bộ máy chỉ suy luận Simon 1–2 giai đoạn
    ("Thử nghiệm một nhánh ba giai đoạn; kiểm định nhị thức chính xác một phía so với p0",
     ["mot_nhanh_nhieu_giai_doan"]),
    ("Single-arm multi-stage design (Fleming 1982)", ["mot_nhanh_nhieu_giai_doan"]),
    ("Limits of agreement among more than two methods", ["dong_thuan_nhieu_pp"]),
    # 24/12/2026: nguyên câu `run_g4_auto._phuong_phap_du_bao` sinh cho kết cục thời gian tới biến cố
    ("Hồi quy Cox; đánh giá độ phân biệt (C-statistic), độ hiệu chuẩn và lợi ích ròng bằng đường cong quyết định (DCA)",
     ["du_bao_song_con"]),
    ("Development of a prognostic model with Cox regression; hazard ratio", ["du_bao_song_con"]),
    ("Bland–Altman; hồi quy Passing–Bablok; hồi quy Deming", ["passing_bablok", "deming"]),
    ("Bland–Altman và hệ số tương hợp Lin (CCC)", ["ccc_lin"]),
    ("Lin's concordance correlation coefficient with 95% CI", ["ccc_lin"]),
    # 11/12/2026 (YC-06): gộp mạng lưới tần suất hai nhánh có bộ máy (họ «gop_mang_luoi»); chỉ mạng lưới có thử nghiệm
    # nhiều nhánh còn ngoài phạm vi
    ("Phân tích gộp mạng lưới (network meta-analysis) theo tần suất", []),
    ("Phân tích gộp mạng lưới tần suất, gồm cả thử nghiệm ba nhánh", ["gop_mang_luoi_nhieu_nhanh"]),
    ("Network meta-analysis including multi-arm trials", ["gop_mang_luoi_nhieu_nhanh"]),
    # 17/12/2026 (loại 10/23): bộ máy chuỗi ca tự đối chứng — một đợt phơi nhiễm, tỷ suất nền không đổi, giai đoạn quan
    # sát độc lập với biến cố; ngoài ba điều đó là ngoài phạm vi
    ("Chuỗi ca tự đối chứng — Poisson có điều kiện theo người, cửa sổ nguy cơ 0–29 ngày", []),
    ("Chuỗi ca tự đối chứng (Poisson có điều kiện theo người), hiệu chỉnh theo nhóm tuổi 5 năm", ["sccs_tuoi_mua"]),
    ("Self-controlled case series with recurrent events and multiple exposure episodes", ["sccs_nhieu_dot"]),
    ("Chuỗi ca tự đối chứng; kết thúc quan sát phụ thuộc biến cố", ["sccs_ket_thuc_phu_thuoc"]),
    # 17/12/2026 (loại 11/23): bộ máy nghiên cứu sinh thái — khu vực độc lập, một mức, một giai đoạn; quasi-Poisson là
    # thành phần bổ sung của cùng bộ máy (không còn là ngoài phạm vi khi §4 là sinh thái)
    ("Phân tích nghiên cứu sinh thái: hồi quy nhị thức âm theo khu vực, offset log số ca kỳ vọng; quasi-Poisson bổ "
     "sung", []),
    ("Nghiên cứu sinh thái; mô hình không gian BYM cho tự tương quan giữa khu vực kề nhau", ["sinh_thai_khong_gian"]),
    ("Nghiên cứu sinh thái đa mức: cá thể lồng trong khu vực, hiệu ứng ngữ cảnh", ["sinh_thai_da_muc"]),
    ("Nghiên cứu sinh thái chuỗi thời gian theo ngày với trễ phân phối", ["sinh_thai_chuoi_thoi_gian"]),
    ("Mô hình Bayes phân cấp; phân phối tiên nghiệm yếu; MCMC 4 chuỗi", ["bayes"]),
    ("Bayesian logistic regression (brms) with weakly informative priors; 95% credible interval", ["bayes"]),
])
def test_do_dung_tung_phuong_phap(sap4, mong):
    assert _ma(sap4) == mong, sap4


# ───────────────────────────── (c) KHÔNG báo nhầm — phương pháp bộ máy chạy được, từ trùng nghĩa ───────────────
@pytest.mark.parametrize("sap4", [
    # phép kiểm giả định của bộ máy nhị thức âm (M4) — không phải mô hình zero-inflated / quy tắc chọn Poisson↔NB
    "Hồi quy nhị thức âm (NB2, liên kết log) với offset log(thời gian theo dõi); kiểm định quá phân tán so với "
    "Poisson; tỷ số tỷ suất (IRR) và KTC 95%",
    "Hồi quy nhị thức âm (NB2); kiểm tra zero-inflation bằng so sánh số 0 quan sát và kỳ vọng",
    "Hồi quy nhị thức âm; kiểm định quá phân tán so với Poisson; nếu không hội tụ thì báo cáo",
    "Hồi quy nhị thức âm; kiểm định quá phân tán so với Poisson. Nếu dữ liệu thiếu > 5% thì đa quy gán",
    # «Bayes» trùng nghĩa: BIC, empirical Bayes, naive Bayes, định lý Bayes của chẩn đoán
    "Phân tích lớp tiềm ẩn; chọn số lớp theo tiêu chí thông tin Bayes (BIC)",
    "Model selection by Bayesian information criterion",
    "Độ nhạy, độ đặc hiệu, LR; xác suất hậu nghiệm theo định lý Bayes",
    "Mô hình hỗn hợp tuyến tính; dự đoán empirical Bayes của hệ số ngẫu nhiên",
    # ô «[…]» chưa điền là khung gợi ý, không phải phương pháp đã khai
    "[CẦN THỐNG KÊ VIÊN: zero-inflated hoặc hurdle nếu dư số 0] hồi quy nhị thức âm",
    "[CẦN THỐNG KÊ VIÊN: IPTW hoặc ghép cặp điểm xu hướng] hồi quy logistic; tỷ số chênh",
    # các họ bộ máy chạy được (M1–M5 và họ cũ)
    "Phân tích Bland–Altman giữa máy A và máy B; ICC(A,1) đồng thuận tuyệt đối; ngưỡng chấp nhận ±5",
    "Trọng số nghịch đảo xác suất điều trị (IPTW); tỷ số chênh",
    "Mô hình hỗn hợp tuyến tính, hệ số chặn ngẫu nhiên theo người; REML",
    "Mô hình Fine–Gray; HR dưới phân phối",
    "Hồi quy Cox; hazard ratio; Kaplan–Meier",
    "Hồi quy Poisson với sai số chuẩn vững; nguy cơ tương đối",
    # 24/12/2026: dự báo kết cục nhị phân (bộ máy chạy được) và Cox tìm yếu tố tiên lượng (không phải mô hình dự báo)
    "Hồi quy logistic; đánh giá độ phân biệt (C-statistic), độ hiệu chuẩn và lợi ích ròng bằng đường cong quyết định",
    "Hồi quy Cox đa biến xác định yếu tố tiên lượng độc lập của tử vong; tỷ số nguy cơ",
    "Phân tích gộp random-effects (REML); I²",
    "Hồi quy logistic hiệu chỉnh điểm xu hướng như hiệp biến; tỷ số chênh",
])
def test_khong_bao_nham(sap4):
    assert _ma(sap4) == [], sap4


def test_pls_sem_doc_quyen_khong_do_ngoai_pham_vi():
    """Khối PLS-SEM có bộ máy riêng: chữ trong khối (vd «Bayesian» của tài liệu tham khảo) không làm hợp đồng mang mục
    ngoài phạm vi."""
    from tests.test_pls_sem_20261123 import _sap as _sap_pls

    them = "\n- Ghi chú: không dùng tiếp cận Bayesian SEM (so sánh trong y văn)."
    assert _ma(them) == ["bayes"]  # tiền đề: câu này ngoài khối PLS-SEM thì có kích hoạt
    nd = HD.rut_noi_dung(_sap_pls(them4=them))
    assert nd["phan_tich_chinh"]["ho_mo_hinh"] == ["pls_sem"] and nd["ngoai_pham_vi"] == []


# ───────────────────────────── (d) hợp đồng v6 + phiên bản cũ ─────────────────────────────
def test_hop_dong_v6_mang_ngoai_pham_vi():
    nd = HD.rut_noi_dung(_sap(pp4="Hồi quy nhị thức âm zero-inflated (ZINB); IRR"))
    # 23/12/2026: hiện hành lên v7 (`cach_tinh`); v6 — phiên bản đưa `ngoai_pham_vi` vào — vẫn hợp lệ
    assert HD.SCHEMA_V6 == "ebm.g4_sap_contract/6" and HD.SCHEMA_V6 in HD.SCHEMA_HO_TRO
    assert HD.KHOA_V6 == HD.KHOA_V5 + ("ngoai_pham_vi",) and HD.KHOA_THEO_SCHEMA[HD.SCHEMA_V6] == HD.KHOA_V6
    assert nd["ngoai_pham_vi"] == [{"ma": "zero_inflated", "ten": "mô hình zero-inflated (dư số 0)"}]
    assert nd["phan_tich_chinh"]["ho_mo_hinh"] == ["nhi_thuc_am"]  # họ giữ nguyên — bộ máy từ chối ở chay_sap_g6
    assert HD.rut_noi_dung(_sap())["ngoai_pham_vi"] == []
    # v5 khoá ĐÚNG các khoá v4 + `gia_dinh` (không thêm `ngoai_pham_vi` — trường v6 suy từ văn bản khi đọc)
    assert HD.KHOA_V5 == HD.KHOA_V4 + ("gia_dinh",) and HD.KHOA_THEO_SCHEMA[HD.SCHEMA_V5] == HD.KHOA_V5


def test_hop_dong_v5_van_hop_le_va_nang_cap_tu_chinh_van_ban(tmp_path):
    """Hợp đồng v5 (lập trước 06/12) vẫn hợp lệ: `kiem` chỉ so khoá v5; `ngoai_pham_vi` suy từ CHÍNH văn bản SAP đã
    khớp băm — không lập lại, không ký lại SAP. Lệch khoá v5 ⇒ vẫn chặn."""
    sap = _sap(pp4="Ghép cặp điểm xu hướng 1:1 (PSM) rồi hồi quy logistic → OR")
    d = _thu_muc(tmp_path, sap, tong_hop=False)
    _so_cai_g4(d, d / HD.ten_sap(MA))
    hd = HD.lap((d / HD.ten_sap(MA)).read_text(encoding="utf-8"), MA, d, HD.NGUON_SUY)
    # dựng khoá v5 ĐỘC LẬP với hằng của mô-đun (hợp đồng v5 thật lập 05/12 mang đúng các khoá này)
    v5 = {**hd, "schema": HD.SCHEMA_V5, "noi_dung": {k: hd["noi_dung"][k] for k in HD.KHOA_V4 + ("gia_dinh",)}}
    v5["sha256_hop_dong"] = HD.bam_hop_dong(v5)
    HD.luu(d, MA, v5)
    doc, loi = HD.doc(d, MA)
    assert loi == [] and doc["nang_cap_tu"] == HD.SCHEMA_V5
    assert [x["ma"] for x in doc["noi_dung"]["ngoai_pham_vi"]] == ["ghep_cap_ps"]
    v5["noi_dung"]["gia_dinh"] = {"bi_sua": True}
    v5["sha256_hop_dong"] = HD.bam_hop_dong(v5)
    HD.luu(d, MA, v5)
    assert any("LỆCH văn bản SAP" in x for x in HD.doc(d, MA)[1])


# ───────────────────────────── (e) chay_sap_g6 từ chối ─────────────────────────────
def test_chay_sap_g6_tu_choi_phuong_phap_ngoai_pham_vi():
    loi = CS6.kiem_ngoai_pham_vi_sap(_sap(pp4="IPTW rồi mô hình Cox có trọng số; hazard ratio"))
    assert len(loi) == 1 and "IPTW kết hợp phân tích sống còn" in loi[0] and "NGOÀI PHẠM VI" in loi[0]
    assert "survival::coxph(weights" in loi[0] and "kiểm chéo độc lập" in loi[0]
    assert CS6.kiem_ngoai_pham_vi_sap(_sap()) == []
    # nhận cả hợp đồng (đường chạy thật): đọc trường v6, không dò chữ SAP
    hd = {"noi_dung": {"ngoai_pham_vi": [{"ma": "bayes", "ten": "phân tích Bayes"}]}}
    assert "R brms" in CS6.kiem_ngoai_pham_vi_sap(hd)[0]
    hd = {"noi_dung": {"ngoai_pham_vi": [{"ma": "ma_la", "ten": "phương pháp lạ"}]}}
    assert "script riêng" in CS6.kiem_ngoai_pham_vi_sap(hd)[0]


def test_kiem_dac_ta_chay_sap_g6_goi_kiem_ngoai_pham_vi():
    """Lời gọi nằm TRONG đường `kiem` (đặc tả có SAP + hợp đồng hợp lệ) — không phải hàm mồ côi."""
    nguon = Path(CS6.__file__).read_text(encoding="utf-8")
    dong = [d for d in nguon.splitlines() if "+= kiem_ngoai_pham_vi_sap(" in d and not d.lstrip().startswith("#")]
    assert dong == ["        loi += kiem_ngoai_pham_vi_sap(hd_so)"], dong


# ───────────────────────────── (f) cổng G6-AUTO-09 ─────────────────────────────
@pytest.mark.parametrize("ma, script", [
    ("zero_inflated", 'm <- pscl::zeroinfl(y ~ t | 1, dist = "negbin", data = d)'),
    ("zero_inflated", "m <- glmmTMB(y ~ t, ziformula = ~1, family = nbinom2, data = d)"),
    ("hurdle", 'm <- pscl::hurdle(y ~ t, dist = "negbin", data = d)'),
    ("nb1", "m <- glmmTMB(y ~ t, family = nbinom1, data = d)"),
    ("quasi_poisson", "m <- glm(y ~ t, family = quasipoisson, data = d)"),
    ("chon_poisson_nb", "p <- glm(y ~ t, family = poisson, data = d)\nnb <- MASS::glm.nb(y ~ t, data = d)"),
    ("nb_hon_hop", "m <- lme4::glmer.nb(y ~ t + (1 | id), data = d)"),
    ("iptw_nb", "w <- weightit(t ~ x, data = d)\nm <- glm.nb(y ~ t, data = d, weights = w$weights)"),
    ("ghep_cap_ps", "mm <- matchit(t ~ x, data = d, caliper = 0.2)"),
    ("iptw_song_con", "w <- weightit(t ~ x, data = d)\nm <- coxph(Surv(tg, su) ~ t, data = d, weights = w$weights)"),
    ("iptw_do_lap", "w <- weightit(t ~ x, data = d)\nm <- geeglm(y ~ t, id = id, data = d, weights = w$weights)"),
    ("bland_altman_lap", 'kq <- SimplyAgree::agree_reps(x = "a", y = "b", id = "id", data = d)'),
    ("dong_thuan_nhieu_pp", 'kq <- irr::icc(d[, c("a", "b", "c")], model = "twoway", type = "agreement")'),
    ("passing_bablok", 'kq <- mcr::mcreg(d$a, d$b, method.reg = "PaBa")'),
    ("deming", 'kq <- mcr::mcreg(d$a, d$b, method.reg = "Deming")'),
    ("ccc_lin", "kq <- epiR::epi.ccc(d$a, d$b)"),
    ("gop_mang_luoi_nhieu_nhanh", 'p <- pairwise(treat, event, n, studlab = id)\nkq <- netmeta(p, sm = "OR")'),
    ("bayes", "m <- brm(y ~ t, family = bernoulli(), data = d)"),
    ("du_bao_song_con", "m <- cph(Surv(tg, su) ~ x1 + x2, data = d, x = TRUE, y = TRUE)\nvalidate(m, B = 500)"),
    ("sccs_tuoi_mua", "kq <- standardsccs(event ~ adrug + age, indiv = id, astart = a, aend = b, aevent = d, "
                      "adrug = e, aedrug = e + 29, agegrp = c(365, 730), data = s)"),
    ("sccs_nhieu_dot", "kq <- standardsccs(event ~ adrug, indiv = id, astart = a, aend = b, aevent = d, "
                       "adrug = cbind(e1, e2), aedrug = cbind(e1 + 29, e2 + 29), data = s)"),
    ("sccs_ket_thuc_phu_thuoc", "kq <- eventdepenobs(event ~ adrug, indiv = id, astart = a, aend = b, aevent = d, "
                                "adrug = e, aedrug = e + 29, censor = cen, data = s)"),
])
def test_script_co_loi_goi_dung_phuong_phap(ma, script):
    ten = dict((m, t) for m, t, _ in HD.NGOAI_PHAM_VI)[ma]
    assert G6Q.phuong_phap_npv_thieu_trong_script([{"ma": ma, "ten": ten}], script) == [], ma


@pytest.mark.parametrize("ma, script", [
    ("zero_inflated", "m <- MASS::glm.nb(y ~ t, data = d)"),  # nhị thức âm thường thay zero-inflated
    ("iptw_song_con", "w <- weightit(t ~ x, data = d)\nm <- coxph(Surv(tg, su) ~ t, data = d)"),  # Cox KHÔNG trọng số
    ("iptw_nb", "m <- glm.nb(y ~ t, data = d)"),
    ("ghep_cap_ps", "m <- glm(y ~ t + x, family = binomial, data = d)"),  # logistic trên mẫu chưa ghép
    ("bland_altman_lap", "kq <- BlandAltmanLeh::bland.altman.stats(d$a, d$b)"),  # Bland–Altman bỏ qua đo lặp
    ("chon_poisson_nb", "nb <- MASS::glm.nb(y ~ t, data = d)"),  # thiếu nhánh Poisson của quy tắc chọn
    ("quasi_poisson", "m <- glm(y ~ t, family = poisson, data = d)"),
    ("du_bao_song_con", "m <- coxph(Surv(tg, su) ~ x1 + x2, data = d)"),  # có mô hình, không thẩm định nội bộ
    ("bayes", "m <- glm(y ~ t, family = binomial, data = d)"),
    # bộ máy hai nhánh của hệ chạy trên mạng lưới có thử nghiệm nhiều nhánh (bộ máy từ chối — script phải tự viết)
    ("gop_mang_luoi_nhieu_nhanh", "kq <- gop_mang_luoi(d, \"study\", \"t1\", \"t2\", \"te\", \"se\")"),
    # bộ máy của hệ (một đợt, tỷ suất nền không đổi) thay cho cách SAP đã khoá
    ("sccs_tuoi_mua", "kq <- sccs_poisson_dk(s, \"qs\", \"ngay\", \"pn\", 0, 29)"),
    ("sccs_nhieu_dot", "kq <- standardsccs(event ~ adrug, indiv = id, astart = a, aend = b, aevent = d, adrug = e, "
                       "aedrug = e + 29, data = s)"),
    ("sccs_ket_thuc_phu_thuoc", "kq <- standardsccs(event ~ adrug, indiv = id, astart = a, aend = b, aevent = d, "
                                "adrug = e, aedrug = e + 29, data = s)"),
])
def test_script_phuong_phap_gan_nhat_la_thieu(ma, script):
    ten = dict((m, t) for m, t, _ in HD.NGOAI_PHAM_VI)[ma]
    assert G6Q.phuong_phap_npv_thieu_trong_script([{"ma": ma, "ten": ten}], script) == [ten], ma
    # mục không có mẫu nhận diện ⇒ thiếu (fail-closed)
    assert G6Q.phuong_phap_npv_thieu_trong_script([{"ma": "ma_la", "ten": "lạ"}], script) == ["lạ"]


def test_luot_chay_cua_bo_may_khi_sap_ngoai_pham_vi_la_do():
    hd_nd = {"phan_tich_chinh": {"ho_mo_hinh": ["nhi_thuc_am"]},
             "ngoai_pham_vi": [{"ma": "zero_inflated", "ten": "mô hình zero-inflated (dư số 0)"}]}
    tom = {"loai_dac_thu": "nhi_thuc_am", "dac_thu": {"loai": "nhi_thuc_am", "irr": 1.4}}
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay(hd_nd, tom)
    assert dat is False and "zero-inflated" in ct and "không phải phương pháp SAP đã khoá" in ct, ct
    # chưa có lượt chạy ⇒ chưa đo (giữ kết quả theo script), không đỏ giả
    assert G6Q.doi_chieu_hop_dong_da_chay(hd_nd, None)[0] is None
    # bản nhận CHỮ §4 (kiểm đơn vị) dựng cùng trường bằng bộ đọc SAP duy nhất
    dat, ct = G6Q.doi_chieu_phuong_phap_da_chay("Hồi quy nhị thức âm zero-inflated (ZINB)", tom)
    assert dat is False and "zero-inflated" in ct


# ───────────── tích hợp: G6-AUTO-09 trong evaluate_study (đề tài RCT chuỗi thật, SAP mang mục ngoài phạm vi) ─────────
from tests import _g6_luot_chay_tron as _G6LT  # noqa: E402
from tests.test_g6_quality_gate_20260815 import de_tai_g6  # noqa: E402,F401 — fixture đề tài G6 chuỗi thật

ZI = {"ma": "zero_inflated", "ten": "mô hình zero-inflated (dư số 0)"}


@pytest.fixture()
def de_tai_npv(request, monkeypatch):
    """Đề tài RCT chuỗi thật mà bộ đọc SAP thấy mục «zero-inflated» ở §4 — vá TRƯỚC khi dựng để hợp đồng, chữ ký G4 và
    chứng chỉ khoá nhất quán với nhau (đề tài không bị chặn vì lý do khác)."""
    monkeypatch.setattr(HD, "phuong_phap_ngoai_pham_vi", lambda sap4: [dict(ZI)])
    return request.getfixturevalue("de_tai_g6")


def _ck(bao, ma):
    return next(k for k in bao["checks"] if k["id"] == ma)


def _script_chinh(out: Path) -> Path:
    ung = sorted(out.rglob("03_analysis.R"))
    assert len(ung) == 1, ung
    return ung[0]


def test_auto09_ngoai_pham_vi_trong_cong(de_tai_npv):  # noqa: F811
    study, out, goc = de_tai_npv
    # đường THẬT: chay_sap_g6 `kiem` từ chối đặc tả của đề tài này (bộ máy không chạy phương pháp gần nhất thay)
    with pytest.raises(AssertionError, match="NGOÀI PHẠM VI bộ máy G6"):
        _G6LT.ghi(out, study, phan_tich=_G6LT.phan_tich_chuoi_that(), tu_ghi_tom_tat=False)
    # chỉ để dựng chỉ mục chạy TRỌN SAP lành (G6-AUTO-13/14) — cô lập G6-AUTO-09; lời từ chối có test riêng ở trên
    with pytest.MonkeyPatch.context() as m:
        m.setattr(CS6, "kiem_ngoai_pham_vi_sap", lambda sap: [])
        _G6LT.ghi(out, study, phan_tich=_G6LT.phan_tich_chuoi_that(), tu_ghi_tom_tat=False)
    hd = json.loads((out / HD.ten_tep(study)).read_text(encoding="utf-8"))
    assert hd["noi_dung"]["ngoai_pham_vi"] == [ZI]  # tiền đề: hợp đồng thật mang mục, chữ ký khớp
    # (1) script chạy phương pháp gần nhất (lm của bộ sinh), không có lời gọi zero-inflated ⇒ ĐỎ, chặn
    bao = G6Q.evaluate_study(study, out, write=False, repo_root=goc)
    k = _ck(bao, "G6-AUTO-09")
    assert k["pass"] is False and k["blocking"] and bao["status"] == "BLOCKED", k
    assert "NGOÀI PHẠM VI bộ máy G6" in k["detail"] and "zero-inflated" in k["detail"], k
    # (2) thống kê viên viết lời gọi đúng phương pháp (dòng thi hành) ⇒ ⚪ chưa đo được — KHÔNG xanh
    p = _script_chinh(out)
    p.write_text(p.read_text(encoding="utf-8") + '\nm_zi <- pscl::zeroinfl(primary_outcome ~ exposure_var | 1, '
                 'dist = "negbin", data = d)\n', encoding="utf-8", newline="\n")
    bao = G6Q.evaluate_study(study, out, write=False, repo_root=goc)
    k = _ck(bao, "G6-AUTO-09")
    assert k["pass"] is None and bao["status"] == "DRAFT_NEEDS_HUMAN_PARAMETERS", (k, bao["status"])
    assert "máy không chạy/đối chiếu được" in k["detail"] and "chưa có G6_analysis_summary.json" in k["detail"], k
    # lời gọi chỉ nằm trong CHÚ THÍCH không tính (chốt khớp dòng thi hành)
    p.write_text(re.sub(r"\nm_zi <- ", "\n# m_zi <- ", p.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    assert _ck(G6Q.evaluate_study(study, out, write=False, repo_root=goc), "G6-AUTO-09")["pass"] is False
    p.write_text(p.read_text(encoding="utf-8").replace("\n# m_zi <- ", "\nm_zi <- "), encoding="utf-8", newline="\n")
    # (3) tóm tắt có lượt chạy của bộ máy (phương pháp gần nhất) ⇒ ĐỎ, chặn
    _G6LT.ghi_tom_tat(out, {"multivariate": {"model": "linear"}})
    bao = G6Q.evaluate_study(study, out, write=False, repo_root=goc)
    k = _ck(bao, "G6-AUTO-09")
    assert k["pass"] is False and k["blocking"] and bao["status"] == "BLOCKED", k
    assert "LƯỢT CHẠY" in k["detail"] and "không dùng làm phân tích chính" in k["detail"], k
