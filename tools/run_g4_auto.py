#!/usr/bin/env python3
"""
run_g4_auto.py — Cổng G4: SAP Final + SAP Lock Certificate
Đọc G1+G3 checkpoints → SAP Final đầy đủ + chứng chỉ khóa → A5 .md + .docx + G4_checkpoint.json
G4 là CỔNG CỨNG: bác sĩ phải ký SAP Lock Certificate mới LOCKED được.
"""
import argparse
import json
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
from datetime import datetime
from pathlib import Path

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parent.parent
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(TOOLS))

import bien_the_thiet_ke as BT  # noqa: E402  (biến thể thiết kế ngoài 8 mã — §18, 01/12/2026)
import cong_song as CS  # noqa: E402  (chấm sống G3 trước khi sinh SAP — G4-04)
import dau_may_sinh as DMS  # noqa: E402  (dấu SHA-256 bản máy sinh — K6, 14/11/2026)
import doi_chieu_ho_so_g2 as DHS  # noqa: E402  (định nghĩa tổn hại đã trình Hội đồng — 30/12/2026)
import g4_khung_gamble as G19  # noqa: E402  (§19 mục Gamble 2017/Hiemstra 2019 chưa có chỗ — 08/12/2026)
import g4_quality_gate as G4Q  # noqa: E402  (khung §12 dùng chung với bộ chấm — G4-06)
import gate_contract as GC  # noqa: E402  (hợp đồng DỪNG dùng chung)
import hon_hop as HH  # noqa: E402  (thiết kế hỗn hợp — §17, 17/11/2026)
import hop_dong_sap as HD  # noqa: E402  (hợp đồng SAP máy đọc — 23/11/2026)
import pls_sem as PLS  # noqa: E402  (khối PLS-SEM của §4 — 23/11/2026)
import quet_dien_sai_kieu as QDSK  # noqa: E402  (quy ước số tiếng Việt — K11 nhóm nghìn, 23/11/2026)
import skill_standards as S  # noqa: E402  (đặc tả thiết kế khoá ở G1, chuẩn báo cáo theo thiết kế)
import so_sanh_phan_nhom as SPN  # noqa: E402  (câu SAP §7: phép so sánh phân nhóm G6 chạy được — 23/12/2026)
import ten_de_tai as TDT  # noqa: E402  (tên đề tài chính thức — 15/11/2026)
import vn_prose_style as _VNSTYLE  # noqa: E402  (chuẩn hoá văn phong artifact)

# THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG, xác nhận bằng thực
# nghiệm chạy thật G3→G4): 3 thiết kế KHÔNG dùng công thức cỡ mẫu power/
# effect size — n_adjusted=0 là CÓ CHỦ ĐÍCH (G3 đã ghi formula_used giải
# thích phương pháp thay thế: RIS/TSA cho sr_ma, pmsampsize cho prediction,
# bão hòa dữ liệu cho qualitative). ĐỒNG BỘ TAY với
# run_g3_auto.py::N_NOT_APPLICABLE_DESIGNS — sửa 1 nơi phải sửa cả 2 (2 file
# độc lập, không cross-import CLI script khác để tránh side-effect).
N_NOT_APPLICABLE_DESIGNS = {"sr_ma", "prediction", "qualitative"}
#: phiên bản đầu của SAP sinh tự động — tiêu đề, PHẦN 1, PHẦN 2 và chứng chỉ PHẦN 5 cùng lấy từ đây
PHIEN_BAN_SAP_DAU = "1.0"
#: 11/12/2026: hai câu khuôn SAP của mã chuỗi sr_ma (phân tích gộp) — biến thể không gộp thay qua sổ biến thể
_TUONG_TAC_SR = "kiểm định khác biệt giữa phân nhóm (Q giữa nhóm) hoặc meta-regression khi đủ nghiên cứu"
_PHAN_MEM_SR = ("Python 3 qua công cụ phân tích của hệ thống (`tools/phan_tich_thiet_ke_dac_thu.py`) cho gộp hiệu ứng "
                "ngẫu nhiên và cố định, kiểm định bất đối xứng và phân nhóm; R ≥ 4.3 (metafor) chạy lại độc lập cùng "
                "phép tính để kiểm tra chéo trước khi báo cáo; phiên bản thực chạy ghi trong nhật ký phân tích")

#: 24/12/2026: mô hình gộp thống kê viên định trước (`gate_params.G4.cach_gop`) → câu §5 của SAP. Khoá trùng giá trị
#: `cach_gop` của đặc tả G6 (`hop_dong_sap.CACH_TINH`): câu in ra phải được `cach_tinh_sap` đọc lại đúng khoá đó, để
#: G6 chạy đúng mô hình SAP hứa. Vắng ⇒ DerSimonian–Laird như mọi SAP đã lập.
_MO_HINH_GOP = {
    "nghich_dao": "hiệu ứng ngẫu nhiên (phương sai giữa các nghiên cứu theo DerSimonian–Laird) là chính; hiệu ứng cố "
                  "định ở độ nhạy",
    "mantel_haenszel": "hiệu ứng ngẫu nhiên (phương sai giữa các nghiên cứu theo DerSimonian–Laird; Q, I² và τ² tính "
                       "quanh ước lượng Mantel–Haenszel) là chính; hiệu ứng cố định ở độ nhạy",
    "reml": "hiệu ứng ngẫu nhiên (phương sai giữa các nghiên cứu theo REML) là chính; hiệu ứng cố định ở độ nhạy",
    "reml_hk": "hiệu ứng ngẫu nhiên (phương sai giữa các nghiên cứu theo REML, khoảng tin cậy Hartung–Knapp) là chính; "
               "hiệu ứng cố định ở độ nhạy",
    "dl_hk": "hiệu ứng ngẫu nhiên (phương sai giữa các nghiên cứu theo DerSimonian–Laird, khoảng tin cậy "
             "Hartung–Knapp) là chính; hiệu ứng cố định ở độ nhạy",
}


def _mo_hinh_gop(meta) -> str:
    """Câu «Mô hình gộp» của §5 theo lựa chọn khai trước; giá trị lạ ⇒ ô [CẦN], không lặng lẽ về mặc định."""
    g4 = ((meta.get("gate_params") or {}).get("G4") or {}) if isinstance(meta, dict) else {}
    khai = str(g4.get("cach_gop") or "nghich_dao").strip()
    return _MO_HINH_GOP.get(khai) or (f"[CẦN THỐNG KÊ VIÊN — gate_params.G4.cach_gop ghi «{khai}», chỉ nhận: "
                                      f"{' · '.join(_MO_HINH_GOP)}]")


def chuoi_muc_bat_buoc(design_code) -> str:
    """Chuỗi mục bắt buộc in ở PHẦN 6 và checkpoint — cùng tập với approve_gate._g4_muc_bat_buoc (RCT thêm §13–§15;
    RCT và quan sát thêm §19 Gamble 2017/Hiemstra 2019 từ 08/12/2026)."""
    return ("§1/§2/§4/§5/§9/§10" + ("/§13/§14/§15" if design_code == "rct" else "")
            + (f"/{G19.MUC_19}" if G19.nhom_cua_thiet_ke(design_code) else ""))


def load_cp(path):
    if Path(path).exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}

def guardrail(artifact):
    errors, warnings = [], []
    if "APPROVED_EXTERNALLY" in artifact:
        errors.append("R3 🔴 Không ghi APPROVED_EXTERNALLY")
    else:
        warnings.append("R3 ✅ Không tự claim approved")
    draft_n = artifact.count("DRAFT") + artifact.count("CHỜ KÝ")
    if draft_n < 2:
        errors.append("R4 🔴 Thiếu nhãn DRAFT/CHỜ KÝ")
    else:
        warnings.append(f"R4 ✅ Nhãn DRAFT/CHỜ KÝ đủ ({draft_n} lần)")
    # SỬA 2026-07-31 (audit tautology vòng 2 — reverse-tautology CRITICAL):
    # R6 TỪNG BLOCK khi can_n<5 — nhưng một SAP được điền THẬT SỰ đầy đủ (kể
    # cả Lock Certificate: "KQ chính"/"Phân tích") xóa gần hết placeholder,
    # khiến can_n giảm về 0-2, dưới ngưỡng 5 — R6 BLOCK đúng lúc SAP hoàn
    # thiện thật, không phải lúc còn thiếu. g4_quality_gate.py::G4-AUTO-00
    # (thêm 2026-07-30, chạy lại guardrail() trên artifact_text sống) khiến
    # lỗi này lan ra evaluate_g4_quality(): BẤT KỲ BLOCK nào từ guardrail()
    # đều ép report['status']=BLOCKED, đè cả ledger_signed/human_complete.
    # Xác nhận thực nghiệm: SAP điền thật (EPV/VIF đúng, MI đúng biến, subgroup
    # tiền định, R v4.3.1+seed, outcome khớp SAP) + ledger_signed=True +
    # mọi gate_params.G4 human attestations=True → status vẫn BLOCKED chỉ vì
    # G4-AUTO-00 (guardrail_passed=False do R6). Hạ xuống CẢNH BÁO thông tin
    # (không còn chặn) — đúng tiền lệ đã áp cho R6 tương tự của G8. Kiểm
    # placeholder THẬT còn sót ở mục BẮT BUỘC (§1/§2/§4/§5/§9/§10, RCT thêm §13–§15) đã có sẵn ở
    # approve_gate.py::_g4_sections_still_draft() — chốt trước-ký thật sự,
    # không nhân đôi logic sai ở đây.
    can_n = len(re.findall(r'\[CẦN', artifact))
    warnings.append(f"R6 ✅ {can_n} trường [CẦN...] còn lại (thông tin, không chặn)")
    if "Cần bác sĩ kiểm chứng" not in artifact:
        errors.append("R7 🔴 Thiếu disclaimer")
    else:
        warnings.append("R7 ✅ Có disclaimer")
    # SỬA: check cũ "G4_STATUS: LOCKED" in artifact luôn True (template hướng
    # dẫn LUÔN chứa chuỗi này), nên luôn push vào warnings bất kể artifact có
    # tự ý claim đã khóa/đã duyệt thật hay không — guardrail "chết", chỉ tạo
    # cảm giác an toàn giả (đã verify bằng test: artifact giả claim "đã khóa
    # SAP thành công, đã được duyệt" vẫn lọt qua). Sửa: tìm các cụm CÔNG BỐ
    # HOÀN TẤT cụ thể (không phải câu hướng dẫn quy trình) mà KHÔNG có [CẦN]
    # ngay trong câu đó — đây là tín hiệu artifact tự nhận đã xong thật.
    _FALSE_COMPLETION_PATTERNS = [
        r'đã khóa SAP thành công', r'đã được duyệt', r'đã hoàn tất SAP',
        r'SAP đã (được )?khóa(?! CHỜ)', r'nghiên cứu đã khóa',
    ]
    # SỬA: câu mô tả QUY TRÌNH/ĐIỀU KIỆN ("Nếu SAP đã được duyệt bởi PI, hệ
    # thống sẽ cập nhật trạng thái", "sau khi ký, SAP đã khóa...") bị báo lỗi
    # oan — đây không phải công bố ĐÃ XONG THẬT mà là câu hướng dẫn/điều
    # kiện. Phát hiện bởi vòng kiểm định độc lập sau khi sửa R3 lần đầu.
    # Loại trừ dòng có từ điều kiện/tương lai/hướng dẫn đứng trước cụm khớp.
    _PROCESS_MARKERS = ("nếu ", "sau khi", "khi nào", "khi đã", "sẽ ", "để ")
    # Kiểm theo TỪNG DÒNG (không phải cửa sổ ký tự cố định) — cửa sổ ký tự
    # dễ bị "ăn theo" các [CẦN]/CHỜ KÝ KHÔNG LIÊN QUAN nằm tình cờ gần đó
    # trong văn bản ngắn (đã tự phát hiện lỗi này khi test với artifact giả
    # ngắn — [CẦN] ở dòng trên vẫn lọt vào cửa sổ ±100 ký tự dù không liên
    # quan gì đến câu công bố). Dòng chứa công bố hoàn tất phải TỰ nó có
    # [CẦN]/CHỜ KÝ mới được coi là placeholder, không mượn từ dòng khác.
    found_false_completion = False
    for line in artifact.split("\n"):
        if "[CẦN" in line or "CHỜ KÝ" in line:
            continue
        line_lower = line.lower()
        for pat in _FALSE_COMPLETION_PATTERNS:
            m = re.search(pat, line, re.IGNORECASE)
            if not m:
                continue
            before = line_lower[:m.start()]
            if any(marker in before for marker in _PROCESS_MARKERS):
                continue  # câu điều kiện/quy trình, không phải công bố thật
            found_false_completion = True
            errors.append(f"R3 🔴 Artifact tự công bố đã khóa/duyệt SAP mà không có nhãn "
                           f"[CẦN]/'CHỜ KÝ' ngay trong dòng đó — nghi tự vượt cổng: '{line.strip()}'")
            break
    if not found_false_completion:
        warnings.append("R3 ✅ Không tìm thấy công bố tự vượt cổng khóa SAP")
    return errors, warnings

def _so(gia_tri, mac_dinh="[CẦN từ G3]"):
    """Số tham số in ĐÚNG giá trị G3 (định dạng :g) — None ⇒ nhãn chờ G3.

    VÁ 04/10/2026 (soát từng cổng, G4-06/G4-08): bản cũ in effect size bằng :.2f (0,855 ⇒ «0.85») — văn bản KÝ phải ghi
    đúng tham số đã dùng để tính N; alpha/power vắng từng rơi về 0,05/80% im lặng (CHUNG-F).
    23/11/2026 (chốt «điền sai kiểu» Q4): SAP là văn bản tiếng Việt ⇒ dấu phẩy thập phân («0,05», «0,855») — bộ chấm
    `g4_quality_gate.parse_signed_numbers` đọc cả hai dấu (SAP đã ký trước ngày này ghi dấu chấm)."""
    if gia_tri is None or gia_tri == "":
        return mac_dinh
    try:
        return f"{float(gia_tri):g}".replace(".", ",")
    except (TypeError, ValueError):
        return str(gia_tri)


def _n(gia_tri):
    """Số NGUYÊN của SAP (N, số cụm, số ca, quần thể FPC) theo K11: từ 5 chữ số nhóm nghìn («25462» ⇒ «25.462») —
    23/11/2026; `g4_quality_gate.parse_signed_numbers` đọc cả dạng có và không nhóm nghìn (SAP đã ký trước)."""
    return QDSK.viet_so(gia_tri) if isinstance(gia_tri, int) and not isinstance(gia_tri, bool) else str(gia_tri)


def _phuong_phap_du_bao(khung):
    """SAP §4 của mô hình dự báo theo LOẠI kết cục đã chốt ở G1 (24/12/2026): nhị phân ⇒ logistic, thời gian tới biến cố
    ⇒ Cox. Chưa chốt ⇒ ô [CẦN …] như kiểu ghép của bệnh–chứng — bản thảo từng in «logistic/Cox hoặc ML»."""
    loai = str(((khung or {}).get("ket_cuc") or {}).get("type") or "").casefold()
    if not loai.strip():
        return ("[CẦN CHỐT loại kết cục ở G1 (gate_params.G1.primary_outcome.type: nhị phân | thời gian tới biến cố) — "
                "quyết định hồi quy logistic hay Cox]")
    ho = "Cox" if re.search(r"thời gian|sống còn|time|survival", loai) else "logistic"
    return (f"Hồi quy {ho}; đánh giá độ phân biệt (C-statistic), độ hiệu chuẩn và lợi ích ròng bằng đường cong quyết "
            "định (DCA)")


#: dòng §4 của mô hình dự báo (24/12/2026): dải ngưỡng là lựa chọn LÂM SÀNG, chốt trước dữ liệu; `chay_sap_g6.kiem` so
#: đúng dải này với đặc tả, nên bộ máy không tự chọn dải sau khi thấy phân bố nguy cơ
DONG_DAI_NGUONG = ("- **Dải ngưỡng quyết định (DCA):** [CẦN CHỐT — khoảng xác suất mà người bệnh và bác sĩ còn cân nhắc can "
                   "thiệp, kèm bước; ví dụ «5–40%, bước 5%»]  ")


def _phan_tram(ty_le, mac_dinh="[CẦN từ G3]"):
    """0.8 ⇒ «80%» (làm tròn — int(0.29 * 100) của bản cũ ra 28)."""
    try:
        return f"{round(float(ty_le) * 100)}%"
    except (TypeError, ValueError):
        return mac_dinh


# Nhãn hai nhóm của bảng giả cho thiết kế so sánh (§11).
_NHOM_BANG_GIA = {
    "rct": ("Nhóm can thiệp", "Nhóm chứng"),
    "cohort": ("Phơi nhiễm", "Không phơi nhiễm"),
    "case_control": ("Nhóm bệnh (ca)", "Nhóm chứng"),
}


#: 26/12/2026 (đọc 59 bài như phản biện): SAP của thiết kế quan sát từng định cột p ở bảng đặc điểm nền, trái luật K9 của
#: chính đề cương. STROBE, bản giải thích, mục 14a (Vandenbroucke 2007, toàn văn PMC2020496): «significance tests should
#: be avoided in descriptive tables»
CAN_CU_KHONG_P_NEN = "STROBE, bản giải thích, mục 14a; PMID 17941715"


def _bang1_ngau_nhien():
    """Khung Bảng 1 của thử nghiệm ngẫu nhiên: theo nhóm phân bổ, không cột p."""
    nhom1, nhom2 = _NHOM_BANG_GIA["rct"]
    return [
        "**Bảng 1 — Đặc điểm nền theo nhóm ngẫu nhiên hoá:**",
        f"| Biến | {nhom1} | {nhom2} | Toàn bộ |",
        "|---|---|---|---|",
        "| Tuổi (năm) | ___ ± ___ | ___ ± ___ | ___ ± ___ |",
        "| Giới nữ, n (%) | ___ (_) | ___ (_) | ___ (_) |",
        "| [CẦN thêm biến] | | | |",
        "",
        "> Không có cột p: không kiểm định ý nghĩa khác biệt nền giữa các nhóm đã ngẫu nhiên hoá "
        "(CONSORT 2010 E&E, PMID 20332511).",
    ]


def _bang_gia_benh_chung(ghep_ca_the, tu):
    """§11 của bệnh–chứng (24/12/2026, đọc trọn bài ca bắt chéo): kết quả là PHƠI NHIỄM trong nhóm bệnh và nhóm chứng kèm
    OR (STROBE mục 15). Bảng 1 không có cột p: bảng mô tả thì không kiểm định, và khi ghép cặp cá thể thì phép kiểm hai
    mẫu độc lập còn bỏ qua bộ ghép; `tu` (thiết kế tự đối chứng) ⇒ đặc điểm của người bệnh một cột, phơi nhiễm so giữa
    các cửa sổ."""
    nhom1, nhom2 = _NHOM_BANG_GIA["case_control"]
    if tu:
        ca, chung, nguoi = tu["ca"], tu["chung"], tu["nguoi"]
        return [
            f"**Bảng 1 — Đặc điểm của {nguoi} (mỗi người là đối chứng của chính mình):**",
            f"| Biến | {nguoi[:1].upper() + nguoi[1:]} |",
            "|---|---|",
            "| Tuổi (năm) | ___ ± ___ |",
            "| Giới nữ, n (%) | ___ (_) |",
            "| [CẦN thêm biến] | |",
            "",
            f"**Bảng 2 — Phơi nhiễm và đặc điểm đổi theo thời gian, {ca} so với {chung}:**",
            f"| Biến | {ca[:1].upper() + ca[1:]} | {chung[:1].upper() + chung[1:]} | OR có điều kiện (95%CI) |",
            "|---|---|---|---|",
            "| Phơi nhiễm, n (%) | ___ (_) | ___ (_) | [CẦN KẾT QUẢ THẬT] |",
            "| [CẦN thêm biến đổi theo cửa sổ] | | | |",
            "",
            f"> Không có cột p ở Bảng 1 và Bảng 2: các {tu['dong']} của cùng một người không độc lập; so sánh nằm ở mô "
            f"hình có điều kiện theo {nguoi}.",
        ]
    return [
        "**Bảng 1 — Đặc điểm của nhóm bệnh và nhóm chứng:**",
        f"| Biến | {nhom1} | {nhom2} |",
        "|---|---|---|",
        "| Tuổi (năm) | ___ ± ___ | ___ ± ___ |",
        "| Giới nữ, n (%) | ___ (_) | ___ (_) |",
        "| [CẦN thêm biến] | | |",
        "",
        "> Không có cột p: ca và chứng ghép cặp cá thể nên không độc lập; so sánh nằm ở mô hình có điều kiện theo bộ "
        "ghép." if ghep_ca_the else f"> Không có cột p: bảng mô tả thì không kiểm định ý nghĩa ({CAN_CU_KHONG_P_NEN}).",
        "",
        "**Bảng 2 — Phơi nhiễm theo tình trạng bệnh và ước lượng chính:**",
        f"| Phơi nhiễm | {nhom1}: n (%) | {nhom2}: n (%) | OR (95%CI) | p |",
        "|---|---|---|---|---|",
        "| [CẦN KẾT QUẢ THẬT] | | | | |",
    ]


def _bang_gia(design_code, loai12, ghep_ca_the=False, tu=None):
    """§11 — khung bảng kết quả THEO THIẾT KẾ.

    VÁ 04/10/2026 (soát từng cổng, G4-06): bản cũ in «Nhóm 1 | Nhóm 2 | p» cho MỌI thiết kế — định tính có cột p mâu
    thuẫn §8, chẩn đoán thiếu bảng 2×2/độ nhạy-độ đặc hiệu, cắt ngang mô tả không có nhóm, và RCT có cột p cho đặc
    điểm nền dù khác biệt nền giữa các nhóm ĐÃ NGẪU NHIÊN HOÁ là do may rủi (CONSORT 2010 E&E, PMID 20332511)."""
    if design_code == "qualitative":
        return [
            "**Bảng 1 — Đặc điểm người tham gia (mô tả, không kiểm định):**",
            "| Đặc điểm | n (%) |",
            "|---|---|",
            "| [CẦN thêm đặc điểm theo tiêu chí đa dạng §7] | |",
            "",
            "**Bảng 2 — Chủ đề và chủ đề con (COREQ/SRQR):**",
            "| Chủ đề | Chủ đề con | Trích dẫn minh hoạ (ẩn danh, mã người tham gia) |",
            "|---|---|---|",
            "| [CẦN KẾT QUẢ THẬT — sau khi mã hoá] | | |",
        ]
    if design_code == "diagnostic":
        return [
            "**Bảng 1 — Đặc điểm người tham gia theo tiêu chuẩn tham chiếu (STARD 2015):**",
            "| Biến | Có bệnh (tham chiếu +) | Không bệnh (tham chiếu −) |",
            "|---|---|---|",
            "| [CẦN thêm biến] | | |",
            "",
            "**Bảng 2 — Xét nghiệm chỉ số × tiêu chuẩn tham chiếu (2×2):**",
            "| Xét nghiệm chỉ số | Tham chiếu + | Tham chiếu − |",
            "|---|---|---|",
            "| Dương tính | a | b |",
            "| Âm tính | c | d |",
            "",
            "**Bảng 3 — Độ chính xác chẩn đoán (ước lượng + 95%CI):**",
            "| Chỉ số | Ước lượng | 95%CI |",
            "|---|---|---|",
            "| Độ nhạy · độ đặc hiệu · LR+ · LR− · AUC | [CẦN KẾT QUẢ THẬT] | |",
        ]
    if design_code == "sr_ma":
        return [
            "**Bảng 1 — Đặc điểm các nghiên cứu được đưa vào (PRISMA 2020):**",
            "| Nghiên cứu | Thiết kế | Cỡ mẫu | Quần thể | Can thiệp/so sánh | Nguy cơ sai lệch |",
            "|---|---|---|---|---|---|",
            "| [CẦN KẾT QUẢ THẬT — sau sàng lọc] | | | | | |",
            "",
            "**Bảng 2 — Ước lượng gộp:**",
            "| Kết cục | Số nghiên cứu (k) | Hiệu ứng gộp (95%CI) | I² | τ² |",
            "|---|---|---|---|---|",
            "| [CẦN KẾT QUẢ THẬT] | | | | |",
        ]
    if design_code == "prediction":
        return [
            "**Bảng 1 — Đặc điểm người tham gia (TRIPOD+AI):**",
            "| Biến | Tập phát triển | Tập kiểm định |",
            "|---|---|---|",
            "| [CẦN thêm biến dự báo] | | |",
            "",
            "**Bảng 2 — Hiệu năng mô hình (ước lượng + 95%CI):**",
            "| Chỉ số | Tập phát triển (đã hiệu chỉnh lạc quan) | Tập kiểm định |",
            "|---|---|---|",
            "| C-statistic · độ dốc/hệ số chặn hiệu chuẩn | [CẦN KẾT QUẢ THẬT] | |",
        ]
    if loai12 == "chinh_xac":
        # 25/12/2026: thử nghiệm thí điểm ước lượng tỷ lệ nhưng vẫn ngẫu nhiên hoá — §3 của SAP ghi đặc điểm nền theo nhóm
        # phân bổ (CONSORT 2025 mục 25) mà khung ở §11 từng ghi «mô tả toàn mẫu»
        nen = _bang1_ngau_nhien() if design_code == "rct" else [
            "**Bảng 1 — Đặc điểm mẫu nghiên cứu (mô tả toàn mẫu):**",
            "| Biến | Toàn mẫu: n (%) hoặc trung bình ± SD |",
            "|---|---|",
            "| [CẦN thêm biến] | |",
        ]
        return [
            *nen,
            "",
            "**Bảng 2 — Kết cục chính (ước lượng theo độ chính xác):**",
            "| Kết cục | Tỷ lệ (%) | 95%CI |",
            "|---|---|---|",
            "| [CẦN KẾT QUẢ THẬT] | | |",
        ]
    if design_code == "case_control":
        return _bang_gia_benh_chung(ghep_ca_the, tu)
    nhom1, nhom2 = _NHOM_BANG_GIA.get(design_code, ("Nhóm 1", "Nhóm 2"))
    if design_code == "rct":
        return [
            *_bang1_ngau_nhien(),
            "",
            "**Bảng 2 — Kết cục chính:**",
            f"| Kết cục | {nhom1} | {nhom2} | Hiệu ứng (95%CI) |",
            "|---|---|---|---|",
            "| [CẦN KẾT QUẢ THẬT] | | | |",
        ]
    return [
        "**Bảng 1 — Đặc điểm nền:**",
        f"| Biến | {nhom1} | {nhom2} |",
        "|---|---|---|",
        "| Tuổi (năm) | ___ ± ___ | ___ ± ___ |",
        "| Giới nữ, n (%) | ___ (_) | ___ (_) |",
        "| [CẦN thêm biến] | | |",
        "",
        f"> Không có cột p: bảng mô tả thì không kiểm định ý nghĩa ({CAN_CU_KHONG_P_NEN}).",
        "",
        "**Bảng 2 — Kết cục chính:**",
        "| Kết cục | N (%) / Trung vị | 95%CI | p |",
        "|---|---|---|---|",
        "| [CẦN KẾT QUẢ THẬT] | | | |",
    ]


_RE_MT_PHAN_TICH = re.compile(r"phân\s+tích|yếu\s+tố\s+liên\s+quan|so\s+sánh", re.I)


def _bang_theo_muc_tieu(muc_tieu, dinh_tinh=frozenset()):
    """§11 — MỖI mục tiêu G1 một bảng giả gắn nhãn «MTk» (15/11/2026, giai đoạn «Mục tiêu»; luật MT-11 của
    ma_tran_muc_tieu_bien: mục tiêu không có đầu ra định trước là mục tiêu không được trả lời). Mục tiêu phân tích
    («phân tích», «yếu tố liên quan», «so sánh») ⇒ bảng hiệu ứng thô/hiệu chỉnh (§5); còn lại ⇒ bảng ước lượng (§4).
    Ô kết quả là [CẦN KẾT QUẢ THẬT] — không bịa số. Chưa chốt mục tiêu ⇒ không thêm gì."""
    ob = muc_tieu if isinstance(muc_tieu, list) else ([muc_tieu] if muc_tieu else [])
    ra = []
    for k, o in enumerate((str(x) for x in ob if str(x).strip()), 1):
        ten = re.sub(r"^\s*MT\s*\d+\s*(?:\([^)]*\))?\s*[:.]\s*", "", o).strip()
        # 17/11/2026 (phản biện máy): cắt ở 140 ký tự giữa chữ («nhằm giải thích k…») — tiêu đề giữ trọn mục tiêu.
        ra += ["", f"**Bảng MT{k} — Kết quả trả lời Mục tiêu {k} (MT{k}): {ten}**"]
        if k in dinh_tinh:  # mục tiêu của cấu phần định tính (đề tài hỗn hợp, 17/11/2026) — bảng chủ đề, theo §17
            ra += ["| Chủ đề | Mô tả chủ đề | Trích dẫn minh hoạ (đã khử định danh) |", "|---|---|---|",
                   "| [CẦN KẾT QUẢ THẬT — theo §17] | | |"]
        elif _RE_MT_PHAN_TICH.search(o):
            ra += ["| Yếu tố | Hiệu ứng thô (95%CI) | Hiệu ứng hiệu chỉnh (95%CI) |", "|---|---|---|",
                   "| [CẦN KẾT QUẢ THẬT — theo §5] | | |"]
        else:
            ra += ["| Chỉ số | Ước lượng | 95%CI |", "|---|---|---|", "| [CẦN KẾT QUẢ THẬT — theo §4] | | |"]
    return ra


def _thong_ke_mo_ta(design_code, loai12, so_sanh_bien_the=None, ghep_ca_the=False):
    """§3 — mô tả theo thiết kế (VÁ 04/10/2026, G4-06: bản cũ «so sánh đặc điểm nền t-test…» cho MỌI thiết kế).

    05/12/2026: biến thể khai câu so sánh riêng (`BT.sap_g4(meta, "mo_ta")` — trước–sau ghép cặp: một nhóm tự đối chứng,
    so người thiếu lần đo sau với người đủ hai lần đo) ⇒ câu đó thay dòng «so sánh đặc điểm nền giữa các nhóm».
    24/12/2026: `ghep_ca_the` (bệnh–chứng ghép cặp cá thể) ⇒ không hứa kiểm định đặc điểm nền: ca và chứng cùng bộ
    không độc lập với nhau, §11 và G6 cũng không làm phép kiểm đó."""
    chung = [
        "- Biến liên tục: trung bình ± SD (phân phối chuẩn) hoặc trung vị [IQR] (lệch)  ",
        "- Biến phân loại: n (%)  ",
    ]
    if design_code == "qualitative":
        return ["- Đặc điểm người tham gia: mô tả tần số, không kiểm định thống kê (COREQ/SRQR)  "]
    if so_sanh_bien_the:
        return chung + [f"- {so_sanh_bien_the}  "]
    if design_code == "rct":
        return chung + [
            "- Đặc điểm nền trình bày theo nhóm ngẫu nhiên hoá; KHÔNG kiểm định ý nghĩa khác biệt nền — khác biệt "
            "giữa các nhóm đã ngẫu nhiên hoá là do may rủi (CONSORT 2010 E&E, PMID 20332511)  ",
        ]
    if design_code == "case_control" and ghep_ca_the:
        return chung + [
            "- Đặc điểm nền trình bày theo ca và chứng; KHÔNG kiểm định ý nghĩa vì ca và chứng ghép cặp không độc lập "
            "với nhau; so sánh phơi nhiễm dùng phân tích có điều kiện theo bộ ghép  ",
        ]
    if design_code in ("cohort", "case_control") or (design_code == "cross_sectional" and loai12 != "chinh_xac"):
        return chung + [
            f"- Đặc điểm nền trình bày theo nhóm; KHÔNG kiểm định ý nghĩa trong bảng mô tả ({CAN_CU_KHONG_P_NEN}); mất "
            "cân bằng giữa các nhóm được xử lý bằng phân tích đa biến  ",
        ]
    if design_code == "diagnostic":
        return chung + ["- Mô tả người tham gia theo kết quả tiêu chuẩn tham chiếu (có bệnh/không bệnh) — STARD 2015  "]
    if design_code == "sr_ma":
        return ["- Mô tả đặc điểm các nghiên cứu được đưa vào (thiết kế, cỡ mẫu, quần thể, can thiệp) — PRISMA 2020  "]
    if design_code == "prediction":
        return chung + ["- Mô tả người tham gia ở tập phát triển (và tập kiểm định nếu có) — TRIPOD+AI  "]
    return chung + ["- Mô tả toàn mẫu; kết cục chính trình bày tỷ lệ kèm khoảng tin cậy 95%  "]


def _dong_muc_2(design_code, ket_cuc_chinh_da_chot=None):
    """Dòng §2 KẾT CỤC của SAP. Nhãn «Kết cục chính:» GIỮ cho MỌI thiết kế — G4-AUTO-11, G8-AUTO-05 và đối chiếu xuyên
    cổng (G10-AUTO-11) cùng đọc dòng này để truy điều đã định trước.

    ĐỊNH TÍNH (06/10/2026, bác sĩ yêu cầu «giải quyết theo hướng tốt nhất»): bản cũ in khuôn ĐỊNH LƯỢNG («ví dụ: tỷ lệ
    nhập viện…», «Đơn vị / ngưỡng», «Kết cục an toàn») cho cả đề tài định tính. Nay «Kết cục chính» là HIỆN TƯỢNG / CÂU
    HỎI NGHIÊN CỨU TRỌNG TÂM đã chốt ở G1 (điền sẵn — không hỏi lại điều đã chốt), kèm dòng diễn giải (SRQR: mục đích/câu
    hỏi nghiên cứu; không kiểm định giả thuyết); đơn vị/ngưỡng và kết cục an toàn KHÔNG ÁP DỤNG."""
    if design_code == "qualitative":
        chinh = str(ket_cuc_chinh_da_chot or "").strip() or (
            "[CẦN BÁC SĨ ĐIỀN — hiện tượng/câu hỏi nghiên cứu trọng tâm đã chốt ở G1, ví dụ: trải nghiệm của người bệnh "
            "về …]")
        return [
            f"- **Kết cục chính:** {chinh}  ",
            "- **Ý nghĩa với thiết kế định tính:** «kết cục chính» ở đây là HIỆN TƯỢNG / CÂU HỎI NGHIÊN CỨU TRỌNG TÂM đã "
            "định trước (SRQR — mục đích/câu hỏi nghiên cứu), không phải biến kiểm định giả thuyết; không có p-value/"
            "alpha. Phải khớp G1 và đề cương; đổi sau khi đã thu thập dữ liệu là sửa đổi phải giải trình công khai "
            "(gate_params.G10.sua_doi_ket_cuc_chinh).  ",
            "- **Đơn vị / ngưỡng:** KHÔNG ÁP DỤNG (định tính — không đo lường định lượng)  ",
            "- **Kết cục phụ 1:** [CẦN — câu hỏi/chủ đề nghiên cứu phụ, hoặc KHÔNG ÁP DỤNG]  ",
            "- **Kết cục phụ 2:** [CẦN — câu hỏi/chủ đề nghiên cứu phụ, hoặc KHÔNG ÁP DỤNG]  ",
            "- **Kết cục an toàn:** KHÔNG ÁP DỤNG (định tính) — rủi ro tâm lý khi phỏng vấn và cách xử trí nằm ở hồ sơ "
            "đạo đức G2  ",
        ]
    return [
        "- **Kết cục chính:** [CẦN BÁC SĨ ĐIỀN — ví dụ: tỷ lệ nhập viện tim mạch trong 12 tháng]  ",
        "- **Đơn vị / ngưỡng:** [CẦN]  ",
        "- **Kết cục phụ 1:** [CẦN]  ",
        "- **Kết cục phụ 2:** [CẦN]  ",
        "- **Kết cục an toàn:** [CẦN — đặc biệt với RCT]  ",
    ]


# 16/11/2026 (giả lập biến thể khó «kinh tế y tế»): đề tài có cấu phần đánh giá kinh tế (gate_params.G1.
# economic_evaluation) mà SAP KHÔNG có mục nào cho nó ⇒ ICER/bootstrap/CEAC chạy ở G6 không truy nguyên được về kế hoạch
# đã khoá (CHEERS 2022 mục 4 «health economic analysis plan»). Mục §16 nối SAU §12/§15, chỉ sinh khi G1 khai; ô vắng là
# [CẦN …] của người — approve_gate chặn ký khi §16 còn ô trống.
KINH_TE_O = (
    ("loai_phan_tich", "Loại phân tích", "CEA/CUA/CBA — tác động ngân sách (BIA) theo ISPOR BIA GPP II, không theo CHEERS"),
    ("perspective", "Góc nhìn (perspective)", "cơ sở y tế/người chi trả/xã hội"),
    ("comparator", "So sánh (comparator)", "phương án so sánh và lý do chọn"),
    ("time_horizon", "Khung thời gian", "bằng thời gian theo dõi hay ngoại suy (mô hình)"),
    ("discounting", "Chiết khấu", "tỷ lệ + nguồn; khung ≤ 1 năm thường không chiết khấu — ghi rõ"),
    ("currency_year", "Đơn vị tiền tệ và năm giá", "vd VND, giá năm 2026"),
    ("cost_items", "Hạng mục chi phí và nguồn đơn giá", "nhân công, thuốc, xét nghiệm, chương trình… + nguồn giá"),
    ("effect_measure", "Đơn vị hiệu quả", "đơn vị tự nhiên hoặc QALY/DALY tránh được"),
    # 22/11/2026 (giả lập biến thể kinh tế y tế — K18 bản thảo báo thiếu CHEERS 2022 mục 13, 18, 19): mục báo cáo bắt
    # buộc của CHEERS mà SAP chưa có chỗ khai (mục 19 «distributional_effects» ở cuối bảng); chuẩn đòi nêu rõ cả khi
    # KHÔNG làm (vd đơn vị tự nhiên không quy đổi thoả dụng, không phân tích theo phân nhóm) — bản thảo G7 chép nguyên
    # chữ dòng SAP (`_khoi_kinh_te_g7`).
    ("outcome_valuation", "Định giá kết cục hiệu quả (CHEERS 2022 mục 13)",
     "quần thể và phương pháp định giá kết cục (bộ trọng số thoả dụng), hoặc nêu kết cục đo bằng đơn vị tự nhiên, "
     "không quy đổi thoả dụng"),
    ("wtp", "Ngưỡng sẵn lòng chi trả (WTP)", "số tiền cho một đơn vị hiệu quả"),
    ("wtp_source", "Nguồn/biện minh ngưỡng WTP", "nguồn PMID/DOI hoặc quyết định của chủ nhiệm — không tự đặt"),
    ("heterogeneity", "Khác biệt kết quả theo phân nhóm (CHEERS 2022 mục 18)",
     "có ước lượng chi phí–hiệu quả theo phân nhóm không, phân nhóm nào và cách ước lượng"),
    ("patient_involvement", "Sự tham gia của người bệnh/bên liên quan (CHEERS 2022 mục 21)", "có/không và cách nào"),
    # 22/11/2026 (CHEERS 2022 mục 19 — phân bố tác động giữa các cá nhân/nhóm, công bằng)
    ("distributional_effects", "Tác động phân bố (công bằng)",
     "có phân tích tác động theo nhóm người bệnh (thu nhập, vùng, giới) không và cách nào; không phân tích ⇒ ghi lý do"),
)


# 08/12/2026 (chip «Hỗ trợ BIA trong SAP §16 và G6»): §16 cũ LUÔN in khuôn CEA (ICER/NMB/CEAC, chuẩn CHEERS) kể cả khi
# «Loại phân tích» là phân tích TÁC ĐỘNG NGÂN SÁCH (BIA). BIA trả lời câu hỏi khác — «người giữ ngân sách phải chi thêm
# bao nhiêu mỗi năm nếu đưa can thiệp vào» — và báo cáo theo ISPOR BIA Good Practice II (Sullivan 2014, PMID 24438712;
# bản I: Mauskopf 2007, PMID 17888098); luật hệ thống (hoi_dong_cong G1-T8, agent kinh-te-y-te) không chấm BIA theo
# CHEERS. Các phần tử dưới đây lấy từ phần tóm tắt GPP II: quy mô quần thể đủ điều kiện, cơ cấu điều trị hiện tại và dự
# kiến, chi phí của từng cơ cấu, thay đổi chi phí liên quan bệnh, khung thời gian theo người giữ ngân sách, phân tích độ
# nhạy theo kịch bản, kiểm định mô hình (face validity + kiểm tra phép tính).
_LOAI_KT_RE = re.compile(r"\b(CEA|CUA|CBA|BIA)\b")
_BIA_CHU_RE = re.compile(r"tác\s+động\s+ngân\s+sách|budget\s+impact", re.I)

KINH_TE_O_BIA = (
    ("loai_phan_tich", "Loại phân tích", "BIA — phân tích tác động ngân sách theo ISPOR BIA GPP II"),
    ("perspective", "Góc nhìn người giữ ngân sách", "ai chi trả: quỹ BHYT/cơ sở y tế/chương trình — một góc nhìn chính"),
    ("eligible_population", "Quần thể đủ điều kiện và quy mô",
     "định nghĩa quần thể dùng can thiệp + số người mỗi năm (tỷ lệ mắc/hiện mắc × dân số, nguồn số liệu)"),
    ("current_mix", "Cơ cấu điều trị hiện tại", "các phương án đang dùng và tỷ lệ mỗi phương án (nguồn)"),
    ("new_mix", "Cơ cấu điều trị dự kiến (mức chấp nhận theo từng năm)",
     "tỷ lệ chuyển sang can thiệp mới ở năm 1, 2, … và phương án bị thay thế"),
    ("time_horizon", "Khung thời gian", "theo chu kỳ ngân sách của người ra quyết định, báo theo từng năm"),
    ("cost_items", "Hạng mục chi phí và nguồn đơn giá",
     "chi phí can thiệp + chi phí liên quan bệnh thay đổi theo cơ cấu; nguồn giá — không tự đặt đơn giá"),
    ("currency_year", "Đơn vị tiền tệ và năm giá", "vd VND, giá năm 2026"),
    ("discounting", "Chiết khấu",
     "có/không và lý do — đối chiếu nguyên văn ISPOR BIA GPP về chiết khấu trước khi khai"),
    ("scenarios", "Phân tích độ nhạy (kịch bản + một chiều)",
     "kịch bản mức chấp nhận/quy mô quần thể/đơn giá và khoảng thấp–cao của từng tham số (nguồn)"),
    ("validation", "Kiểm định mô hình", "face validity với người giữ ngân sách + kiểm tra lại phép tính"),
)


def loai_kinh_te(kt) -> set:
    """Tập loại phân tích kinh tế khai ở «loai_phan_tich» (CEA/CUA/CBA/BIA); chữ «tác động ngân sách»/«budget impact»
    tính là BIA. Không khai ⇒ tập rỗng."""
    if not isinstance(kt, dict):
        return set()
    chu = str(kt.get("loai_phan_tich") or "")
    loai = set(_LOAI_KT_RE.findall(chu.upper()))
    if _BIA_CHU_RE.search(chu):
        loai.add("BIA")
    return loai


def la_bia_thuan(loai) -> bool:
    """True khi chỉ có BIA (không kèm CEA/CUA/CBA) — §16 dùng khuôn BIA thay khuôn CEA."""
    loai = loai_kinh_te(loai) if isinstance(loai, dict) else set(loai or ())
    return "BIA" in loai and not (loai & {"CEA", "CUA", "CBA"})


def _muc_bia(kt: dict) -> list:
    """§16 khuôn BIA (ISPOR BIA GPP II) — ô vắng là [CẦN BÁC SĨ …]; không có ICER/WTP/QALY/kiểm định giả thuyết."""
    dong = ["", "### §16 PHÂN TÍCH TÁC ĐỘNG NGÂN SÁCH (ISPOR BIA GPP II — PMID 24438712)", ""]
    for khoa, nhan, goi_y in KINH_TE_O_BIA:
        v = kt.get(khoa)
        dong.append(f"- **{nhan}:** {v}  " if v not in (None, "", []) else
                    f"- **{nhan}:** [CẦN BÁC SĨ — {goi_y}; khai ở gate_params.G1.economic_evaluation.{khoa}]  ")
    nguon = kt.get("bien_tham_so")
    dong.append("- **Nguồn tham số:** " + (f"{nguon}  " if nguon not in (None, "", []) else
                                          "[CẦN BÁC SĨ — nguồn quy mô quần thể, mức chấp nhận, đơn giá (PMID/DOI/văn "
                                          "bản giá) hoặc biến trong bộ biến G3; khai bien_tham_so]  "))
    dong += ["- **Phân tích chính:** ngân sách hai kịch bản (hiện tại và có can thiệp mới) theo từng năm; tác động ngân "
             "sách ΔB_t = chi phí kịch bản mới − chi phí kịch bản hiện tại ở năm t, kèm tổng cộng dồn; không tính "
             "ICER, không dùng ngưỡng WTP hay QALY, không kiểm định giả thuyết  ",
             "- **Bất định:** phân tích theo kịch bản và độ nhạy một chiều (biểu đồ tornado trên ΔB cộng dồn) bằng lệnh "
             "tất định `health_econ_calc.py bia` với tham số khai ở mục này  ",
             "- **Chuẩn báo cáo:** ISPOR BIA GPP II (Sullivan 2014, PMID 24438712); theo luật hệ thống (G1-T8), BIA "
             "không chấm theo CHEERS 2022  ", ""]
    return dong


def muc_kinh_te(kt) -> list:
    """§16 ĐÁNH GIÁ KINH TẾ Y TẾ — [] khi G1 không khai economic_evaluation. «Loại phân tích» chỉ là BIA ⇒ khuôn BIA
    (`_muc_bia`); có CEA/CUA/CBA (kể cả kèm BIA) ⇒ khuôn CEA giữ nguyên, kèm dòng BIA khi có BIA."""
    if not isinstance(kt, dict) or not kt:
        return []
    loai = loai_kinh_te(kt)
    if la_bia_thuan(loai):
        return _muc_bia(kt)
    dong = ["", "### §16 ĐÁNH GIÁ KINH TẾ Y TẾ (CHEERS 2022 — PMID 35017145)", ""]
    for khoa, nhan, goi_y in KINH_TE_O:
        v = kt.get(khoa)
        dong.append(f"- **{nhan}:** {v}  " if v not in (None, "", []) else
                    f"- **{nhan}:** [CẦN BÁC SĨ — {goi_y}; khai ở gate_params.G1.economic_evaluation.{khoa}]  ")
    bien = [kt.get(k) for k in ("bien_nhom", "bien_chi_phi", "bien_hieu_qua")]
    dong.append("- **Biến phân tích:** " + (f"nhánh `{bien[0]}`, chi phí `{bien[1]}`, hiệu quả `{bien[2]}`  "
                                           if all(bien) else "[CẦN BÁC SĨ — biến nhánh/chi phí/hiệu quả trong bộ biến "
                                           "G3; khai bien_nhom/bien_chi_phi/bien_hieu_qua]  "))
    dong += ["- **Phân tích chính:** ICER = ΔC/ΔE (chi phí gia tăng trên một đơn vị hiệu quả gia tăng), đọc cùng góc "
             "phần tư của mặt phẳng chi phí–hiệu quả; lợi ích ròng gia tăng NMB = WTP × ΔE − ΔC tại ngưỡng WTP  ",
             "- **Bất định:** bootstrap phi tham số phân tầng theo nhánh (B = 2000, seed 20261115 cố định trong công cụ "
             "phan_tich_thiet_ke_dac_thu.py), KTC 95% phân vị cho ΔC, ΔE và NMB; đường CEAC tại 0–3 × WTP  ",
             "- **Chuẩn báo cáo:** CHEERS 2022 (28 mục) kèm chuẩn báo cáo của thiết kế chính  "]
    if "BIA" in loai:  # CEA kèm BIA: phần BIA khai ở economic_evaluation.bia, báo cáo theo ISPOR BIA GPP II
        bia = kt.get("bia") if isinstance(kt.get("bia"), dict) else {}
        thieu = [nhan for khoa, nhan, _g in KINH_TE_O_BIA[1:] if bia.get(khoa) in (None, "", [])]
        dong.append("- **Phân tích tác động ngân sách kèm theo:** " + (
            "khai đủ ở gate_params.G1.economic_evaluation.bia; ΔB theo từng năm bằng `health_econ_calc.py bia`, báo "
            "cáo theo ISPOR BIA GPP II (PMID 24438712)  " if not thieu else
            f"[CẦN BÁC SĨ — khai ở gate_params.G1.economic_evaluation.bia: {'; '.join(thieu)}]  "))
    return dong + [""]


def muc_hon_hop(meta) -> list:
    """§17 CẤU PHẦN ĐỊNH TÍNH VÀ TÍCH HỢP (17/11/2026) — [] khi đề tài không khai gate_params.G1.mixed_methods.

    SAP của đề tài hỗn hợp khoá luôn kế hoạch phân tích cấu phần định tính và cách tích hợp (GRAMMS mục 3–4) để phần
    tích hợp ở báo cáo truy nguyên được về kế hoạch đã khoá, không dựng sau khi xem kết quả. Khối G1 đã qua
    G1-AUTO-02d nên mọi ô có giá trị; ô vắng ⇒ [CẦN …] của chủ nhiệm."""
    if not HH.khoi(meta):
        return []
    mt, dt, th = HH.mo_ta(meta), HH.dinh_tinh(meta), HH.tich_hop(meta)

    def _o(d, k, goi_y):
        v = d.get(k)
        return v if v not in (None, "", []) else f"[CẦN BÁC SĨ — {goi_y}; khai ở gate_params.G1.mixed_methods]"

    dong = ["", "### §17 CẤU PHẦN ĐỊNH TÍNH VÀ TÍCH HỢP DỮ LIỆU (THIẾT KẾ HỖN HỢP — GRAMMS, PMID 18416914)", "",
            f"- **Mô hình thiết kế:** {mt['ten'] or '[CẦN BÁC SĨ — thiet_ke]'} — {mt['mo_ta']}; {mt['uu_tien']}  ",
            f"- **Cách tiếp cận định tính:** {_o(dt, 'qualitative_approach', 'cách tiếp cận')}  ",
            f"- **Chọn người tham gia và cỡ mẫu:** {_o(dt, 'chon_mau', 'chiến lược chọn mẫu')}; "
            f"{_o(dt, 'co_mau_du_kien', 'cỡ mẫu dự kiến')}  ",
            f"- **Tiêu chí bão hoà:** {_o(dt, 'saturation_criterion', 'tiêu chí bão hoà')}  ",
            f"- **Phân tích dữ liệu định tính:** {_o(dt, 'phan_tich', 'phương pháp phân tích')}  ",
            f"- **Thời điểm tích hợp:** {_o(th, 'thoi_diem', 'thời điểm tích hợp')}  ",
            f"- **Cách tích hợp:** {_o(th, 'cach', 'cách tích hợp')}  ",
            f"- **Người thực hiện tích hợp:** {_o(th, 'nguoi', 'người thực hiện')}  ",
            "- **Trình bày tích hợp:** bảng tích hợp (joint display) theo từng nội dung; mỗi nội dung kết luận hội tụ, "
            "bổ sung hoặc bất đồng — bất đồng được phân tích, không loại bỏ  ",
            "- **Chuẩn báo cáo:** GRAMMS cho toàn nghiên cứu; COREQ (PMID 17872937) cho cấu phần định tính, kèm chuẩn "
            "của cấu phần định lượng  ", ""]
    return dong


#: 23/11/2026 — SAP §6 của bệnh–chứng ghép cặp cá thể (Seaman & Keogh 2015, PMID 26237003; G6 _mi_ghep_cap)
DONG_MI_GHEP_CAP = ("- **Gán đa trị cho thiết kế ghép cặp cá thể:** mô hình gán gồm tình trạng ca/chứng, phơi nhiễm, hiệp "
                    "biến và các biến dùng để ghép (Seaman & Keogh 2015); mô hình phân tích trong từng bộ gán là hồi quy "
                    "logistic có điều kiện theo bộ ghép; gộp theo luật Rubin  ")
#: 24/12/2026 — SAP §6 của thiết kế tự đối chứng (ca bắt chéo): mỗi bộ là một người, không có ca/chứng hay biến ghép
DONG_MI_TU_DOI_CHUNG = ("- **Gán đa trị cho thiết kế tự đối chứng:** mô hình gán gồm loại cửa sổ (nguy cơ hoặc đối "
                        "chứng), phơi nhiễm, các đặc điểm đổi theo cửa sổ và các đặc điểm không đổi của người bệnh, theo "
                        "cách gán cho dữ liệu ghép cặp (Seaman & Keogh 2015); mô hình phân tích trong từng bộ gán là hồi "
                        "quy logistic có điều kiện theo người bệnh; gộp theo luật Rubin  ")
#: 24/12/2026 — SAP §6 khi phân tích chính là hồi quy Cox (White & Royston 2009, PMID 19452569; G6 `cox_mi`). Trước đó khuôn
#: hứa gán đa trị mà không nói thời gian và biến cố vào mô hình gán ra sao, còn G6 thì không gán cho mô hình Cox.
#: SAP §7 của mô hình dự báo: `hop_dong_sap.hua_du_bao` đọc câu này, `chay_sap_g6.kiem_du_bao_sap` đòi đặc tả khai
#: `hieu_nang_theo`
DONG_HIEU_NANG_PHAN_NHOM = (
    "- **Hiệu năng theo phân nhóm:** C-statistic kèm khoảng tin cậy 95%, độ dốc hiệu chuẩn, tỷ số quan sát trên kỳ vọng "
    "và điểm Brier của cùng mô hình phân tích chính, tính riêng ở từng phân nhóm định trước, không khớp lại mô hình "
    "(TRIPOD+AI 2024 mục 14, 23a)  ")

DONG_MI_SONG_CON = ("- **Gán đa trị cho phân tích sống còn:** mô hình gán gồm chỉ báo biến cố và nguy cơ tích luỹ "
                    "Nelson–Aalen tại thời điểm theo dõi của từng người, không dùng thời gian thô (White & Royston 2009); "
                    "người thiếu thời gian theo dõi hoặc biến cố không được gán; mô hình phân tích trong từng bộ gán là "
                    "hồi quy Cox; gộp log(HR) theo luật Rubin  ")


def _dong_xen_ngang(estimand, phuong_phap_chinh) -> list:
    """Biến cố xen ngang mà PI đã khai ở G1 của đề tài KHÔNG phải RCT (30/12/2026). RCT in ở §4 cùng estimand; thiết kế
    khác trước đây im lặng, nên «tử vong trước gãy xương: biến cố cạnh tranh» khai ở G1 mà SAP không nói gì. Đặt ở §1:
    bộ đọc họ mô hình đọc §4, chữ «cạnh tranh» ở đó sẽ bị hiểu là phân tích chính Fine–Gray.

    Phân tích chính không xử lý được biến cố cạnh tranh ⇒ ô trống để thống kê viên chọn, máy không tự chọn."""
    xen = str((estimand if isinstance(estimand, dict) else {}).get("intercurrent_events_strategy") or "").strip()
    if not xen or "[" in xen or re.match(r"(?:không áp dụng|n/?a)\b", xen, re.I):
        return []
    dong = [f"- **Biến cố xen ngang và cách xử lý (đã khai ở G1):** {xen.rstrip('.')}  "]
    canh_tranh = r"cạnh\s+tranh|competing|fine\s*[-–—]?\s*gray"
    if re.search(canh_tranh, xen, re.I) and not re.search(canh_tranh, str(phuong_phap_chinh or ""), re.I):
        dong.append("- **Cách đưa biến cố cạnh tranh vào phân tích:** [CẦN THỐNG KÊ VIÊN — phương pháp chính ở mục 4 chưa "
                    "tính tới biến cố này; chọn: thêm phân tích nguy cơ cạnh tranh (cần ghi ngày xảy ra biến cố), hoặc "
                    "báo số người gặp biến cố theo từng nhóm và nêu ở hạn chế]  ")
    return dong


def _hiep_bien_lien_tuc(khung) -> list:
    """Hiệp biến và yếu tố LIÊN TỤC của ma trận mục tiêu–biến: chỉ chúng mới có giả định tuyến tính để vi phạm."""
    return [b for b in (khung or {}).get("bien_lien_tuc_mo_hinh") or [] if b]


def _dong_phi_tuyen(khung, design_code) -> list:
    """SAP §5: làm gì khi giả định tuyến tính không đạt (30/12/2026; Gamble 2017 mục 27d). Trước đó SAP chỉ nói «kiểm
    dạng tuyến tính của tuổi» mà không nói kiểm xong không đạt thì làm gì."""
    lt = _hiep_bien_lien_tuc(khung)
    if not lt or design_code not in ("rct", "cohort", "case_control", "cross_sectional"):
        return []
    return ["- **Khi giả định tuyến tính không đạt:** kết quả chính vẫn lấy từ mô hình định trước; thêm một phân tích độ nhạy "
            f"đưa {', '.join(f'`{b}`' for b in lt)} vào mô hình bằng đường cong bậc ba hạn chế (restricted cubic "
            "spline, bốn nút ở phân vị 5, 35, 65 và 95) thay cho dạng đường thẳng, trình bày cạnh kết quả chính; không đổi mô hình chính theo dữ liệu "
            "*(thống kê viên xác nhận)*  "]


def generate(study, topic, design_code, design_primary, reporting_std,
             n_adjusted, alpha, power, effect_val, effect_type, run_date, sd=None,
             hypothesis_type="superiority", margin=None, n_statistical_min=None, *,
             g3=None, estimand=None, giai_trinh_thieu_luc=None, ket_cuc_chinh_da_chot=None, gia_thuyet_phu=None,
             khung=None, muc_tieu=None, kinh_te=None, hon_hop=None, pls_sem=None):
    """Sinh SAP Final + chứng chỉ khoá (DRAFT — CHỜ KÝ).

    Tham số vị trí giữ nguyên hợp đồng cũ. Từ khoá mới (VÁ 04/10/2026, soát từng cổng):
      g3  — G3_checkpoint đầy đủ: sai số d/p ước lượng (thiết kế theo độ chính xác), p0, p_event, tỷ lệ bỏ cuộc, chiều
            kết cục NI, cụm (ICC/m/DE/số cụm), chẩn đoán (số ca bệnh/không bệnh, tỷ lệ hiện mắc), FPC — G4-06/G4-08.
      estimand — gate_params.G1.estimand (5 thuộc tính ICH E9(R1)) cho §4 của RCT — G4-03; vắng ⇒ ô [CẦN].
      giai_trinh_thieu_luc — gate_params.G3.underpowered_acceptance_justification khi N kế hoạch < N tối thiểu — G4-05.
      ket_cuc_chinh_da_chot — kết cục chính ĐÃ CHỐT ở G1 (rồi G0); thiết kế ĐỊNH TÍNH điền sẵn vào §2 (06/10/2026).
      khung — (15/11/2026, bác sĩ duyệt) khung đề tài ĐÃ CHỐT (_khung_sap): tiêu chí chọn/loại G1, kết cục chính 4 thành
            phần G1/G0 + biến của ma trận, kết cục phụ, biến phân tích §5/§6 từ ma trận mục tiêu–biến — điền sẵn ô mà bản
            cũ bắt thống kê viên gõ lại lần thứ ba (lý do lâm sàng/DAG vẫn là [CẦN …] của người).
      muc_tieu — gate_params.G1.objectives (15/11/2026): §11 thêm MỖI mục tiêu một bảng giả gắn nhãn «MTk» (MT-11).
      pls_sem — (23/11/2026) gate_params.G1.pls_sem: mô hình PLS-SEM PI chốt ở G1 (cấu trúc, chỉ báo, Mode A/B, đường
            dẫn, biện minh chọn PLS-SEM thay CB-SEM, bootstrap, PLSpredict, xử lý thiếu) ⇒ §4 in khối PLS-SEM máy đọc được
            (pls_sem.dong_sap — G6 đọc lại đúng khối này bằng pls_sem.doc_sap); §5/§6 theo PLS-SEM.
      gia_thuyet_phu — gate_params.G0.hypothesis_secondary: giả thuyết định trước của MỤC TIÊU PHỤ phân tích ở đề tài
            mô tả theo độ chính xác (25/10/2026, hội đồng G1 C1a DP-G1-2) — §12 không còn nói cả đề tài «không kiểm
            định giả thuyết».
    """
    g3 = dict(g3 or {})
    # 10/12/2026 (YC-06): khung §12 theo CÁCH N được quyết định — bộ tính theo lực của biến thể G1 (ngẫu nhiên Mendel)
    # nằm trong checkpoint G3 «bien_the_co_mau»
    loai12 = G4Q.loai_muc_12(design_code, {"effect_type": effect_type,
                                           "bien_the_co_mau": g3.get("bien_the_co_mau")})
    sap_sections = {
        "rct": ("như quần thể phân tích chính ở §4", None, "t-test hoặc Mann-Whitney; logistic/log-rank"),
        "cohort": ("Nhóm phơi nhiễm vs không phơi nhiễm", "Phân tích đầy đủ (complete case + MI)", "Cox regression; logistic regression"),
        "cross_sectional": ("Toàn bộ mẫu đủ tiêu chí", "Phân tích đầy đủ", "Hồi quy logistic/tuyến tính"),
        "diagnostic": ("Bệnh nhân có xét nghiệm chỉ số và tiêu chuẩn vàng", "Phân tích đầy đủ", "ROC, AUC, độ nhạy/đặc hiệu"),
        # 24/12/2026 (đọc bản thảo như phản biện): «Random/Fixed effects», «logistic/Cox hoặc ML», «Poisson (hoặc
        # log-binomial)» đi thẳng vào Phương pháp của bài báo — người đọc không biết đã dùng cách nào
        "sr_ma": ("Tất cả nghiên cứu đủ tiêu chí đưa vào", "Phân tích đầy đủ",
                  "Phân tích gộp (meta-analysis) theo mô hình hiệu ứng ngẫu nhiên"),
        # 23/11/2026: bệnh–chứng chọn phương pháp theo KIỂU GHÉP G1 đã chốt (khối dưới) — giá trị này chỉ là chỗ giữ.
        "case_control": ("Ca bệnh vs chứng", "Phân tích đầy đủ", "[CẦN]"),
        # THÊM 2026-07-17 (round audit gate — tiếp nối vòng 5): "prediction"
        # (mô hình tiên lượng/TRIPOD+AI) trước đây rơi vào .get() fallback
        # ("Toàn bộ mẫu", "Phân tích đầy đủ", "[CẦN]") — an toàn (không bịa
        # phương pháp) nhưng mơ hồ. Nêu đúng thuật ngữ TRIPOD+AI thay vì để
        # trống hoàn toàn.
        "prediction": ("Người tham gia đủ tiêu chí phát triển/đánh giá mô hình",
                       "Phân tích đầy đủ (complete case + MI); internal validation qua bootstrap",
                       _phuong_phap_du_bao(khung)),
        # THÊM 2026-07-20 (vòng lặp kiểm tra-hoàn thiện): trước rơi vào .get()
        # fallback ("Toàn bộ mẫu", "Phân tích đầy đủ", "[CẦN]") — an toàn
        # nhưng mơ hồ, cùng lớp thiếu sót vừa vá cho §5-§9 bên dưới.
        "qualitative": ("Người tham gia phỏng vấn/nhóm tiêu điểm đủ tiêu chí (chọn mẫu có chủ đích)",
                        "Toàn bộ bản ghi/bản gỡ băng đã mã hóa tới khi bão hòa dữ liệu",
                        HH.phuong_phap_dinh_tinh((khung or {}).get("tiep_can"))),
    }
    pop, analysis_pop, main_method = sap_sections.get(design_code, ("Toàn bộ mẫu", "Phân tích đầy đủ", "[CẦN]"))
    if design_code == "rct" and (khung or {}).get("itt_tu_estimand"):  # estimand chưa chốt thì §1 không chốt thay người
        pop = f"ITT — {(khung or {}).get('cau_itt') or BT.CAU_ITT}"
    # VÁ 04/10/2026 (điều phối G4↔G6, lộ khi soát G6-04): RCT/cohort từng in phương pháp CHUNG CHUNG theo thiết kế
    # («t-test hoặc Mann-Whitney; logistic/log-rank» cho mọi RCT) — không nói phân tích chính dùng thước đo nào trong khi
    # G3 đã chốt effect_type, nên G6 không có căn cứ đối chiếu họ mô hình của script với SAP. Nay chọn theo effect_type.
    if design_code in ("rct", "cohort"):
        main_method = {
            "HR": "Cox proportional hazards (HR) + Kaplan–Meier, log-rank cho so sánh thô",
            "RR": "Hồi quy Poisson với sai số chuẩn robust → RR",
            "OR": "Hồi quy logistic → OR",
            "ARR%": "Hiệu nguy cơ (risk difference) + 95%CI; hiệu chỉnh: hồi quy nhị thức liên kết đồng nhất",
            "NI_PROPORTION": "Hiệu tỷ lệ (risk difference) + 95%CI (Newcombe) so với biên Δ",
            # 27/12/2026 (hai đề tài diễn tập có kết cục là số đo): khuôn cũ «t-test hoặc Mann-Whitney; ANCOVA/…» không
            # nói phân tích chính dùng cách nào và trái estimand G1 «hiệu số trung bình hiệu chỉnh»; bộ máy G6 luôn chạy
            # hồi quy tuyến tính với các hiệp biến ở §5, hiệu số thô kèm KTC Welch chỉ đặt cạnh.
            "MD": ("Hồi quy tuyến tính, ước lượng hiệu số trung bình giữa hai nhóm đã hiệu chỉnh các hiệp biến định "
                   "trước, kèm KTC 95%; hiệu số trung bình thô kèm KTC 95% (Welch) đặt cạnh để đối chiếu"),
        }.get(str(effect_type or "").upper().replace("ARR", "ARR%").replace("%%", "%"), main_method)

    # 23/11/2026 (G7 phát hiện G6 lệch SAP bệnh–chứng): khuôn cũ in CỨNG «Conditional logistic regression» cho mọi đề tài
    # bệnh–chứng, kể cả khi G1 ghép theo TẦN SUẤT (dữ liệu không có bộ ghép) ⇒ G6 chạy logistic không điều kiện, lệch
    # SAP. Nay theo kiểu ghép G1 đã chốt (khung_de_tai.kieu_ghep_benh_chung, cùng hàm cổng G1-AUTO-04c dùng): cá thể ⇒
    # logistic có điều kiện theo bộ ghép; tần suất ⇒ logistic không điều kiện hiệu chỉnh biến ghép; không ghép ⇒
    # logistic không điều kiện. Chưa chốt ⇒ ô [CẦN …] (G4 không khoá được §4 còn ô trống).
    if design_code == "case_control":
        import khung_de_tai as KD  # noqa: PLC0415

        kieu_ghep = (khung or {}).get("kieu_ghep")
        if kieu_ghep in KD.KIEU_GHEP:
            ten_ghep, main_method = KD.KIEU_GHEP[kieu_ghep]
            pop = f"Ca bệnh vs chứng — {ten_ghep}"
        else:
            main_method = ("[CẦN CHỐT kiểu ghép nhóm chứng ở G1 (gate_params.G1.matching_type: individual | frequency "
                           "| none) — quyết định logistic có/không điều kiện]")

    # THÊM 16/11/2026 (giả lập trọn vòng 8 thiết kế): cắt ngang MÔ TẢ (G3 «descriptive…» hoặc cỡ mẫu theo độ chính xác
    # của tỷ lệ, không thước đo hiệu ứng) — phân tích chính là ƯỚC LƯỢNG TỶ LỆ + KTC, không phải hồi quy. Khuôn cũ in
    # «Hồi quy logistic/tuyến tính» ⇒ G6 sinh script logistic trái mục tiêu đã chốt và G6-AUTO-09 không đối chiếu được.
    cat_ngang_mo_ta = design_code == "cross_sectional" and (
        str(hypothesis_type or "").lower().startswith("descriptive") or bool(g3.get("precision") and not effect_type))
    if cat_ngang_mo_ta:
        main_method = "Ước lượng tỷ lệ + KTC 95% (Wilson); tỷ lệ theo phân nhóm tiền định ở §7"

    # 04/12/2026 (kịch bản trọn vòng cohort_its): biến thể có phân tích chính RIÊNG (chuỗi thời gian ngắt quãng ⇒ hồi
    # quy phân đoạn) — dòng theo effect_type của mã chuỗi («t-test…» cho MD) sẽ khoá họ tuyến tính vào SAP trong khi G6
    # chạy hồi quy phân đoạn ⇒ G6-AUTO-09 báo lệch. hon_hop = study_meta đầy đủ (cùng nguồn của §18).
    main_method = BT.phuong_phap_sap4(hon_hop) or main_method
    # 05/12/2026 (trước–sau ghép cặp): quần thể và dữ liệu thiếu theo phân tích chính của biến thể (ca đủ, không MI)
    analysis_pop = BT.sap_g4(hon_hop, "quan_the") or analysis_pop
    # 08/12/2026 (lượt trọn vòng 4 single_arm, đọc tay đề cương nộp): §1 in «Nhóm phơi nhiễm vs không phơi nhiễm» của mã
    # chuỗi thuần tập cho thiết kế MỘT NHÓM (một nhánh, trước–sau ghép cặp) — sai sự thật cấu trúc; biến thể khai câu
    # đúng (gồm đơn vị phân tích — TREND 2004 mục 10)
    pop = BT.sap_g4(hon_hop, "quan_the_chinh") or pop
    thieu_bt = BT.sap_g4(hon_hop, "du_lieu_thieu")
    da_bien_bt = BT.sap_g4(hon_hop, "da_bien")

    # THÊM 2026-07-24 (vòng 18): nhãn một/hai phía theo hypothesis_type — non_inferiority dùng z MỘT PHÍA.
    _alpha_sidedness = "one-sided" if hypothesis_type == "non_inferiority" else "two-sided"
    # 08/12/2026 (việc 3): biến thể có kiểm định một phía theo chính thiết kế (single_arm — Simon: H0 π ≤ p0) khai số
    # phía; giá trị lạ bị bỏ qua (giữ nhãn theo hypothesis_type)
    _phia_bt = BT.sap_g4(hon_hop, "alpha_phia")
    if _phia_bt in ("one-sided", "two-sided"):
        _alpha_sidedness = _phia_bt

    # THÊM 2026-07-19 (audit vòng 3, D1): sr_ma/prediction/qualitative — n_adjusted=0 CÓ CHỦ ĐÍCH (không dùng power);
    # N thật (nếu bác sĩ chốt qua --confirmed-n) đã được main() gán vào n_adjusted trước khi gọi.
    n_not_applicable = design_code in N_NOT_APPLICABLE_DESIGNS and not n_adjusted
    _kcm = BT.ly_do_khong_co_mau(hon_hop) if n_not_applicable else None
    n_na_note = (f"{_kcm.rstrip('.')} (xem A4)" if _kcm
                 else f"N/A — {design_code} không dùng power (xem A4)")
    effect_size_not_applicable = design_code in N_NOT_APPLICABLE_DESIGNS
    precision = g3.get("precision")
    do_tin_cay = _phan_tram(1 - float(alpha)) if alpha is not None else "[CẦN từ G3]"

    # ── §1: dòng cỡ mẫu theo cách N được quyết định ──
    if n_not_applicable:
        dong_co_mau_1 = f"- **Cỡ mẫu:** {n_na_note}  "
    elif not n_adjusted:
        dong_co_mau_1 = "- **Cỡ mẫu:** [CẦN từ G3]  "
    elif loai12 == "power":
        dong_co_mau_1 = f"- **Cỡ mẫu cuối:** N = {_n(n_adjusted)} (alpha={_so(alpha)}, power={_phan_tram(power)})  "
    elif loai12 == "chinh_xac":
        dong_co_mau_1 = (f"- **Cỡ mẫu cuối:** N = {_n(n_adjusted)} (độ tin cậy {do_tin_cay}, sai số tuyệt đối "
                         f"d = ±{_so(precision)})  ")
    else:
        dong_co_mau_1 = f"- **Cỡ mẫu cuối:** N = {_n(n_adjusted)} (phương pháp riêng của thiết kế — xem A4)  "
    # VÁ 04/10/2026 (soát từng cổng, G4-05): câu «N kế hoạch … lớn hơn mức tối thiểu» từng in chỉ với điều kiện hai số
    # KHÁC nhau — không xét CHIỀU — nên SAP ký khẳng định SAI khi chủ nhiệm chốt N THẤP hơn N tối thiểu (đề tài thiếu
    # lực). Nay rẽ nhánh theo chiều; chiều thấp hơn phải có giải trình của người thật (ô [CẦN] nếu chưa khai).
    dong_n_toi_thieu = []
    if n_statistical_min and n_adjusted and n_statistical_min != n_adjusted:
        if n_adjusted > n_statistical_min:
            dong_n_toi_thieu = [f"- **N tối thiểu theo thống kê (từ G3):** {n_statistical_min} — "
                                "N ở trên là cỡ mẫu KẾ HOẠCH do chủ nhiệm/Hội đồng chốt, lớn hơn mức tối thiểu.  "]
        else:
            he_qua = ("đề tài THIẾU LỰC THỐNG KÊ so với giả định ở G3" if loai12 == "power"
                      else "ước lượng KHÔNG đạt độ chính xác đã đặt ở G3")
            giai_trinh = str(giai_trinh_thieu_luc or "").strip()
            if not giai_trinh or "[CẦN" in giai_trinh.upper():
                giai_trinh = ("[CẦN THỐNG KÊ VIÊN/PI GIẢI TRÌNH — vì sao chấp nhận N thấp hơn, hệ quả lên diễn giải; "
                              "ghi gate_params.G3.underpowered_acceptance_justification]")
            dong_n_toi_thieu = [
                f"- **N tối thiểu theo thống kê (từ G3):** {n_statistical_min} — ⚠ N kế hoạch ở trên "
                f"{G4Q.NHAN_LOAI_THIEU_LUC}: {he_qua}.  ",
                f"- **Giải trình chấp nhận:** {giai_trinh}  ",
            ]

    # ── §4: phân tích chính; RCT có estimand + quần thể phân tích CHÍNH ──
    dong_muc4 = [f"- **Phương pháp:** {main_method}  "]
    if design_code == "prediction" and "đường cong quyết định" in main_method:
        dong_muc4.append(DONG_DAI_NGUONG)
    if pls_sem:  # 23/11/2026: đề tài PLS-SEM — khối mô hình máy đọc được thay dòng phương pháp chung theo thiết kế
        dong_muc4 = PLS.dong_sap(pls_sem)
    if design_code == "rct":
        # VÁ 04/10/2026 (soát từng cổng, G4-03 ≡ G1-08): SAP RCT từng in cứng «ITT, PP» mà không nói cái nào CHÍNH và
        # không có estimand dù STANDARDS_BASIS tuyên bố đối chiếu ICH E9(R1). Nay in ĐÚNG estimand PI đã khai ở G1 (đặc
        # tả thiết kế khoá ở G1 — không suy lại); chưa khai ⇒ ô [CẦN]. Quần thể phân tích chính là quyết định người.
        est = estimand if isinstance(estimand, dict) else {}

        def _est(khoa, goi_y):
            gia_tri = str(est.get(khoa) or "").strip()
            return gia_tri if gia_tri else f"[CẦN — {goi_y}; khai ở gate_params.G1.estimand.{khoa}]"

        dong_muc4 += [
            "- **Estimand chính (ICH E9(R1); Kahan BC et al. BMJ 2024, PMID 38262663) — lấy từ G1:**  ",
            f"  - Quần thể (population): {_est('population', 'quần thể đích')}  ",
            f"  - Điều kiện điều trị so sánh: {_est('treatment_condition', 'can thiệp và đối chứng')}  ",
            f"  - Biến kết cục (variable): {_est('variable', 'kết cục chính')}  ",
            f"  - Biến cố xen ngang + chiến lược: {_est('intercurrent_events_strategy', 'biến cố và chiến lược')}  ",
            f"  - Thước đo tổng hợp quần thể: {_est('population_summary_measure', 'RR/OR/RD/HR/MD')}  ",
            "- **Quần thể phân tích CHÍNH:** [CẦN THỐNG KÊ VIÊN/PI CHỐT — phải khớp chiến lược biến cố xen ngang của "
            "estimand (vd treatment-policy ⇒ ITT); quần thể khác (vd per-protocol) chỉ là phân tích độ nhạy ở §9]  ",
        ]
    else:
        dong_muc4.append(f"- **Quần thể:** {analysis_pop}  ")
    icc, cluster_size, design_effect = g3.get("icc"), g3.get("cluster_size"), g3.get("design_effect")
    # 23/11/2026 (chốt «điền sai kiểu» Q3): DE là số TÍNH RA (C1a: 1.38784) — in 4 chữ số lẻ, nằm trong dung sai 1e-4
    # của G4-AUTO-03; tham số NHẬP (ICC, m, α…) giữ đúng chữ số người khai
    if isinstance(design_effect, (int, float)) and not isinstance(design_effect, bool):
        design_effect = round(float(design_effect), 4)
    co_cum = icc is not None and cluster_size is not None
    if co_cum:
        # 24/12/2026 (đọc bài bậc thang như phản biện): bộ tính Hussey–Hughes không qua hiệu ứng thiết kế ⇒ G3 không có
        # DE; ô «DE = [CẦN từ G3]» nằm TRƯỚC ô chọn phương pháp nên câu trả lời của thống kê viên rơi nhầm vào đó
        de = f"DE = {_so(design_effect)}, " if design_effect not in (None, "") else ""
        dong_muc4.append(
            f"- **Hiệu chỉnh cụm:** phân tích chính phải tính cấu trúc cụm ({de}ICC = {_so(icc)}, "
            f"m = {_so(cluster_size)}) — [CẦN THỐNG KÊ VIÊN chọn phương pháp, vd mô hình hiệu ứng hỗn hợp hoặc GEE]  ")
    if hypothesis_type in ("non_inferiority", "equivalence"):
        # 22/11/2026 (CONSORT mở rộng NI mục 12a — khoảng tin cậy một phía hay hai phía): G3 tính cỡ mẫu với α MỘT
        # phía ⇒ kết luận dựa trên khoảng tin cậy HAI phía mức (1 − 2α), đúng tương đương kiểm định một phía mức α
        try:
            muc_ktc = f"khoảng tin cậy hai phía {_phan_tram(1 - 2 * float(alpha))} (tương ứng kiểm định một phía " \
                      f"α = {_so(alpha)})"
        except (TypeError, ValueError):
            muc_ktc = "khoảng tin cậy [CẦN từ G3 — α]"
        dong_muc4.append(
            f"- **Kết luận {'không kém hơn' if hypothesis_type == 'non_inferiority' else 'tương đương'}:** so cận "
            f"{muc_ktc} với biên Δ = {_so(margin)} theo chiều kết cục {g3.get('outcome_direction') or '[CẦN từ G3]'} "
            "— không dựa vào p-value của kiểm định vượt trội  ")
    if design_code == "qualitative":
        dong_muc4.append("- **Trình bày:** chủ đề, chủ đề con và trích dẫn minh hoạ ẩn danh (COREQ/SRQR)  ")
    else:
        # 08/12/2026: biến thể có cách trình bày riêng (một nhánh Simon: KTC 90% theo thứ tự giai đoạn, không phải 95%)
        dong_muc4.append(f"- **Trình bày:** {BT.sap_g4(hon_hop, 'trinh_bay') or 'ước lượng + 95%CI; không báo p-value đơn độc'}  ")

    # THÊM 2026-07-20: §5-§9 cho định tính theo khung COREQ/SRQR (không MI/Bonferroni vô nghĩa).
    if design_code == "qualitative":
        sap_sections_5_to_9 = [
            "### §5 CHIẾN LƯỢC MÃ HÓA (thay Phân tích đa biến — không áp dụng cho định tính)",
            "",
            "- **Tiếp cận:** [CẦN BÁC SĨ — quy nạp (inductive)/diễn dịch (deductive)/hỗn hợp]  ",
            "- **Mã hóa:** [CẦN — số người mã hóa độc lập, phần mềm QDA (NVivo/ATLAS.ti/MAXQDA) hoặc mã tay theo codebook]  ",
            # 24/12/2026: phân tích chủ đề PHẢN TƯ không đo độ thống nhất giữa hai người mã hoá (hon_hop.la_phan_tu)
            ("- **Độ tin cậy liên-người-mã:** KHÔNG ÁP DỤNG — phân tích chủ đề phản tư không tính độ thống nhất giữa hai "
             "người mã hoá; người thứ hai cùng thảo luận để làm giàu diễn giải, nhật ký phản tư ghi lại thay đổi  "
             if HH.la_phan_tu((khung or {}).get("tiep_can")) else
             "- **Độ tin cậy liên-người-mã (nếu ≥ 2 người):** [CẦN — Cohen's kappa hoặc thảo luận đồng thuận]  "),
            "",
            "### §6 BÃO HÒA DỮ LIỆU (thay Dữ liệu thiếu — không áp dụng cho định tính)",
            "",
            "- **Tiêu chí bão hòa:** [CẦN BÁC SĨ — vd không còn mã/chủ đề mới sau N cuộc phỏng vấn liên tiếp]  ",
            "- **Cỡ mẫu dự kiến:** xem A4 (chọn mẫu có chủ đích, không tính power)  ",
            "",
            "### §7 CHỌN MẪU ĐA DẠNG (thay Phân tích nhóm nhỏ — không áp dụng cho định tính)",
            "",
            "- **Chiến lược chọn mẫu:** [CẦN BÁC SĨ — purposive/maximum variation/theoretical sampling]  ",
            "- **Tiêu chí đa dạng:** [CẦN — vd tuổi, giới, mức độ nặng bệnh, thời gian mắc bệnh]  ",
            "",
            "### §8 KHÔNG ÁP DỤNG (Đa so sánh — chỉ dành cho kiểm định giả thuyết thống kê)",
            "",
            "- Nghiên cứu định tính không kiểm định giả thuyết bằng p-value → không có đa so sánh cần hiệu chỉnh.  ",
            "",
            "### §9 TRUSTWORTHINESS (thay Phân tích độ nhạy — khung Lincoln & Guba cho định tính)",
            "",
            "- **Credibility:** [CẦN — member checking / triangulation nguồn dữ liệu]  ",
            "- **Transferability:** [CẦN — mô tả bối cảnh dày (thick description)]  ",
            "- **Dependability:** [CẦN — audit trail quá trình mã hóa]  ",
            "- **Confirmability:** [CẦN — nhật ký phản tư (reflexivity journal)]  ",
            "",
        ]
        muc_10 = [
            "### §10 PHẦN MỀM + SEED",
            "",
            # 02/12/2026 (TN-TT-08): phần định lượng của đặc tả G6 (nếu có) chạy bằng Python — câu phần mềm phải nêu
            # đúng động cơ đó; ô [CẦN] chỉ còn cho phần mềm mã hoá định tính (việc hệ không làm thay).
            "- **Phần mềm:** [CẦN — phần mềm phân tích định tính và phiên bản (vd NVivo 14 / ATLAS.ti 23 / "
            "MAXQDA 2022) hoặc mã tay theo codebook]; phần định lượng nếu kế hoạch có (vd mô tả đặc điểm người tham "
            "gia) chạy bằng Python 3 (statsmodels, pandas) qua công cụ phân tích của hệ thống "
            "(`tools/run_stats_analysis.py`)  ",
            "- **Packages:** KHÔNG ÁP DỤNG (định tính)  ",
            "- **Random seed:** KHÔNG ÁP DỤNG — định tính không có bước ngẫu nhiên trong phân tích  ",
            "",
        ]
    elif design_code == "sr_ma":
        # THÊM 16/11/2026 (giả lập trọn vòng — tổng quan + gộp): gộp ở CẤP NGHIÊN CỨU. Khuôn cá thể in sẵn «EPV/VIF»,
        # «Multiple Imputation (MI, m=20)», «±1 SD», «Complete case vs MI», «mice» — vô nghĩa cho phân tích gộp và
        # chảy thẳng vào đề cương G10 thành kế hoạch gán đa trị cho dữ liệu cấp nghiên cứu.
        sap_sections_5_to_9 = [
            # 11/12/2026 (YC-06): biến thể không gộp (tổng quan phạm vi) thay CẢ khối §5 khuôn phân tích gộp
            (BT.sap_g4(hon_hop, "tieu_de_5_sr")
             or "### §5 TỔNG HỢP ĐỊNH LƯỢNG (thay Phân tích đa biến — gộp ở cấp nghiên cứu)"),
            "",
            *(BT.sap_g4(hon_hop, "tong_hop_sr") or [
                "- **Thước đo hiệu ứng:** [CẦN THỐNG KÊ VIÊN — RR/OR/HR cho kết cục nhị phân/sống còn; MD/SMD cho liên "
                "tục]  ",
                f"- **Mô hình gộp:** {_mo_hinh_gop(hon_hop)}  ",
                "- **Không đồng nhất:** I², τ², kiểm định Q và khoảng dự báo 95%  ",
                "- **Sai lệch công bố / hiệu ứng nghiên cứu nhỏ:** biểu đồ phễu + kiểm định Egger khi ≥ 10 nghiên cứu  ",
                "- **Mức chắc chắn:** GRADE cho từng kết cục (bảng tóm tắt phát hiện)  ",
                # 22/11/2026 (PRISMA-P 2015 mục 15a, 15d): tiêu chí quyết định gộp định lượng và cách tổng hợp khi không
                # gộp được là quyết định của thống kê viên — khoá cùng kế hoạch tổng hợp, không để máy đặt sẵn
                "- **Điều kiện gộp định lượng:** [CẦN THỐNG KÊ VIÊN — chỉ gộp khi nào: số nghiên cứu tối thiểu, mức tương "
                "đồng lâm sàng và phương pháp]  ",
                "- **Tổng hợp khi không gộp được:** [CẦN THỐNG KÊ VIÊN — tổng hợp mô tả theo SWiM: nhóm nghiên cứu, thước đo "
                "chuẩn hoá, cách trình bày]  ",
            ]),
            "",
            (BT.sap_g4(hon_hop, "tieu_de_6_sr")
             or "### §6 DỮ LIỆU THIẾU CẤP NGHIÊN CỨU (thay Dữ liệu thiếu cá thể — không gán đa trị)"),
            "",
            *([f"- **Chiến lược:** {thieu_bt[0]}  ", f"- **Giả định:** {thieu_bt[1]}  "] if thieu_bt else [
                "- **Chiến lược:** liên hệ tác giả xin dữ liệu thiếu; nghiên cứu không đủ dữ liệu kết cục được ghi lại "
                "và không đưa vào gộp (phân tích trên dữ liệu có sẵn)  ",
                "- **Giả định:** dữ liệu thiếu cấp nghiên cứu không liên quan kết quả — kiểm bằng phân tích độ nhạy  "]),
            "",
            "### §7 PHÂN NHÓM (Subgroup / meta-regression)",
            "",
            "- **Nhóm nhỏ tiền định:** [CẦN BÁC SĨ — phải ghi TRƯỚC khi xem dữ liệu]  ",
            f"- **Kiểm định tương tác:** {BT.tuong_tac_sap7(hon_hop) or _TUONG_TAC_SR}  ",
            "- **Cảnh báo:** Phân tích nhóm nhỏ chỉ diễn giải thăm dò  ",
            "",
            "### §8 ĐA SO SÁNH",
            "",
            "- **Điều chỉnh:** [CẦN — Bonferroni / FDR nếu > 3 kết cục chính]  ",
            "- **Kết cục được coi là kết cục chính:** chỉ 1  ",
            "",
            "### §9 PHÂN TÍCH ĐỘ NHẠY",
            "",
            # biến thể không gộp: không có «cố định vs ngẫu nhiên» (do_nhay_sr = ()) — chỉ kịch bản người khai
            *(f"- {x}  " for x in (BT.sap_g4(hon_hop, "do_nhay_sr")
                                   if BT.sap_g4(hon_hop, "do_nhay_sr") is not None
                                   else ("Hiệu ứng cố định so với hiệu ứng ngẫu nhiên",))),
            "- [CẦN BÁC SĨ thêm kịch bản cụ thể]  ",
            "",
        ]
        muc_10 = [
            "### §10 PHẦN MỀM + SEED",
            "",
            # 02/12/2026 (TN-TT-08): G6 gộp bằng Python (`phan_tich_thiet_ke_dac_thu.py`, DerSimonian–Laird + cố định,
            # Egger, phân nhóm); R metafor chỉ chạy lại để KIỂM CHÉO. Ô cũ mời khai «R/Stata/RevMan» — phần mềm hệ
            # không chạy — nên câu khai đúng động cơ thật, không để trống. 11/12/2026: biến thể khai động cơ riêng.
            f"- **Phần mềm:** {BT.sap_g4(hon_hop, 'phan_mem') or _PHAN_MEM_SR}  ",
            "- **Packages:** [CẦN — metafor, meta...]  ",
            "- **Random seed:** [CẦN BÁC SĨ ẤN ĐỊNH — ví dụ: set.seed(2026); cần cho bootstrap/hoán vị/Bayes của phân "
            "tích gộp]  ",
            "",
        ]
    else:
        sap_sections_5_to_9 = [
            "### §5 PHÂN TÍCH ĐA BIẾN",
            "",
            # «§N» trần bị bộ sinh đề cương nộp gỡ (còn câu cụt) ⇒ viết «SAP §N» (đổi thành «kế hoạch phân tích …»)
            # bản thảo G7 chép nguyên dòng này («Mô hình đa biến gồm các biến định trước: …») ⇒ câu tự đủ nghĩa, không «§»
            *(["- **Biến độc lập đưa vào:** các cấu trúc tiền tố theo mô hình cấu trúc định trước; mỗi hệ số đường dẫn "
               "hiệu chỉnh cho các tiền tố còn lại của cùng cấu trúc nội sinh; mô hình lý thuyết chốt trước khi thu thập, "
               "không chọn biến theo dữ liệu  ",
               "- **Kiểm soát nhiễu:** mỗi hệ số đường dẫn được ước lượng đồng thời với các cấu trúc tiền tố còn lại của "
               "cùng cấu trúc nội sinh (hiệu chỉnh lẫn nhau theo mô hình lý thuyết); biến gây nhiễu ngoài mô hình không "
               "đưa vào mô hình chính — đặc điểm nền mô tả ở Bảng 1, nhóm nhỏ tiền định phân tích riêng  ",
               "- **Đa cộng tuyến:** VIF của chỉ báo cấu tạo và VIF của các cấu trúc tiền tố, ngưỡng ghi ở SAP §4  ",
               "- **Giả định:** PLS-SEM không giả định phân phối chuẩn của chỉ báo; suy luận bằng KTC bootstrap phân vị  "]
              if pls_sem else []),
            # 05/12/2026: biến thể không có mô hình đa biến (trước–sau ghép cặp) ⇒ dòng «Không áp dụng — …» từ sổ biến
            # thể (hop_dong_sap bỏ «Không áp dụng» khỏi biến đa biến của G7; G4-AUTO-04 đọc đúng câu này), không hỏi
            # bác sĩ liệt kê biến, không dòng chọn biến, không khuôn biến cố hiếm của hồi quy
            *([] if pls_sem else [f"- **Biến độc lập đưa vào:** Không áp dụng — {da_bien_bt}  "] if da_bien_bt else
              ["- **Biến độc lập đưa vào:** [CẦN BÁC SĨ LIỆT KÊ — kèm lý do lâm sàng / DAG]  "]),
            *([] if da_bien_bt else ["- **Phương pháp chọn biến:** Đưa vào toàn bộ (không stepwise)  "]),
            *([] if pls_sem else [G4Q.dong_khuon_gia_dinh(design_code, main_method, hon_hop)]),
            *([] if pls_sem or da_bien_bt else _dong_phi_tuyen(khung, design_code)),
            # 23/11/2026 (G7 phát hiện ở rct_cum: tổn hại 2 biến cố ⇒ rào EPV chặn logistic, bảng đa biến bản thảo để
            # trống): khai TRƯỚC phương pháp khi số biến cố không đủ cho hồi quy — G6 chạy đúng phương pháp này.
            # 23/11/2026: ghép cặp cá thể ⇒ khuôn chỉ có phương pháp có điều kiện (firth_dk)
            # 30/11/2026: §4 có «Hiệu chỉnh cụm» ⇒ khuôn thay Firth thường bằng Firth + KTC bootstrap theo cụm
            *([G4Q.dong_khuon_bien_co_hiem((khung or {}).get("kieu_ghep") if design_code == "case_control" else None,
                                          co_cum)]
              if not da_bien_bt and G4Q.ap_dung_bien_co_hiem(design_code, main_method,
                                                             bool(str(gia_thuyet_phu or "").strip()))
              else []),
            "",
            "### §6 DỮ LIỆU THIẾU",
            "",
            # chiến lược viết TRỌN câu (bản thảo G7 chép nguyên dòng này vào phần Phương pháp)
            *(["- **Chiến lược:** " + PLS.CAU_THIEU.get(str((pls_sem or {}).get("du_lieu_thieu")),
                                                         "theo dòng «Dữ liệu thiếu (PLS-SEM)» của SAP §4")
               + "; seminr và cSEM nhận cùng ma trận đã xử lý  ",
               "- **Giả định:** loại ca thiếu hoặc thay trung bình chỉ hợp lý khi ô thiếu ít và thiếu hoàn toàn ngẫu nhiên "
               "(MCAR); nếu nghi MAR/MNAR thì diễn giải thận trọng, đối chiếu phân tích độ nhạy của SAP §9  ",
               "- **Báo cáo:** số ô thiếu từng chỉ báo và số ca phân tích  "] if pls_sem else [
                f"- **Chiến lược:** {thieu_bt[0]}  ", f"- **Giả định:** {thieu_bt[1]}  "] if thieu_bt else [
                "- **Chiến lược:** Multiple Imputation (MI, m=20, method=pmm)  ",
                "- **Giả định:** MAR (missing at random)  ",
                "- **Biến đưa vào mô hình imputation:** [CẦN BÁC SĨ ĐIỀN]  "]),
            # 23/11/2026: bệnh–chứng ghép cặp cá thể — gán giữ cấu trúc ghép, phân tích có điều kiện trong từng bộ
            *([DONG_MI_TU_DOI_CHUNG if BT.tu_doi_chung(hon_hop) else DONG_MI_GHEP_CAP]
              if design_code == "case_control" and (khung or {}).get("kieu_ghep") == "ca_the" else []),
            *([DONG_MI_SONG_CON] if main_method.startswith("Cox proportional hazards") and not (pls_sem or thieu_bt)
              else []),
            # 23/12/2026: «báo cáo song song» không nói cách nào là kết quả chính ⇒ G6/G7 trình ca đầy đủ ở chỗ phân tích
            # chính; thiết kế có mô hình so sánh nhóm nói thẳng vai của từng cách
            *([] if pls_sem or thieu_bt else ["- **Phân tích hoàn chỉnh (complete case):** " + (
                "phân tích độ nhạy; kết quả chính là ước lượng gộp từ gán đa trị. Không ai thiếu dữ liệu ở biến của mô "
                "hình thì hai cách cho cùng một kết quả và báo cáo một lần  "
                if design_code in ("rct", "cohort", "case_control") else "báo cáo song song với MI  ")]),
            "",
            "### §7 PHÂN TÍCH NHÓM NHỎ (Subgroup Analysis)",
            "",
            "- **Nhóm nhỏ tiền định:** [CẦN BÁC SĨ — phải ghi TRƯỚC khi xem dữ liệu]  ",
            ("- **So sánh nhóm:** mô hình PLS-SEM riêng từng nhóm, mô tả hệ số đường dẫn kèm KTC (thăm dò — không kiểm "
             "định khác biệt giữa nhóm)  " if pls_sem else
             # 23/12/2026: khuôn từng hứa «Mô hình với interaction term» cho mọi thiết kế, G6 không chạy mô hình nào như
             # vậy ⇒ chỉ hứa phép so sánh ước lượng mà `so_sanh_phan_nhom.khoi` chạy, hoặc «Không áp dụng»
             f"- **Kiểm định tương tác:** {BT.tuong_tac_sap7(hon_hop) or SPN.cau_sap7(design_code, cat_ngang_mo_ta)}  "),
            # 25/12/2026 (TRIPOD+AI 2024 mục 14, 23a): «hiệu năng ở nam và ở nữ» là của CHÍNH mô hình đề xuất, không phải của
            # hai mô hình khớp lại trong từng giới
            *([DONG_HIEU_NANG_PHAN_NHOM] if design_code == "prediction" else []),
            "- **Cảnh báo:** Phân tích nhóm nhỏ chỉ diễn giải thăm dò  ",
            "",
            "### §8 ĐA SO SÁNH",
            "",
            "- **Điều chỉnh:** [CẦN — Bonferroni / FDR nếu > 3 kết cục chính]  ",
            "- **Kết cục được coi là kết cục chính:** chỉ 1  ",
            "",
            "### §9 PHÂN TÍCH ĐỘ NHẠY",
            "",
            # 17/11/2026 (phản biện máy, 9/16 đề tài): «±1 SD» vô nghĩa với phơi nhiễm/kết cục nhị phân.
            # 23/11/2026: PLS-SEM — độ nhạy theo cách xử lý ô thiếu (pls_sem.py --du-lieu-thieu); không có MI
            # gạch đầu dòng THƯỜNG (không nhãn đậm) — G7 chỉ chép gạch thường của §9 vào «Phân tích độ nhạy»
            *(["- Dữ liệu thiếu: ước lượng lại mô hình với ô thiếu thay bằng trung bình chỉ báo (phân tích chính xử lý "
                "theo dòng dữ liệu thiếu của SAP §4), so sánh hệ số đường dẫn và R²  "] if pls_sem else [
                "- Định nghĩa thay thế của phơi nhiễm/kết cục, khai trước khi xem dữ liệu  ",
                *([] if thieu_bt else ["- Complete case vs MI  "]),
                "- [CẦN BÁC SĨ thêm kịch bản cụ thể]  "]),
            "",
        ]
        muc_10 = [
            "### §10 PHẦN MỀM + SEED",
            "",
            *(["- **Phần mềm:** R v4.3 trở lên; seminr v2.6.0 trở lên (ước lượng chính; bản sửa lỗi lặp fold của "
               "PLSpredict), cSEM v0.7.1 (kiểm chéo độc lập); phiên bản thực chạy ghi trong tóm tắt G6  ",
               "- **Packages:** seminr, cSEM, jsonlite  "] if pls_sem else [
                # 02/12/2026 (TN-TT-08): ô cũ «[CẦN — R v4.x / Stata v18 / SPSS v29]» mời khai một phần mềm mà G6
                # không chạy — gốc của lệch ở C1a (đề cương + SAP khai «R ≥ 4.3» trong khi mô hình chính chạy Python
                # statsmodels). Động cơ G6 là sự thật của hệ: Python cho mô tả/phân tích chính/phụ, R cho các loại
                # `phan_tich_sap_bo_sung.LOAI_R` và phân tích nhân tố ⇒ khuôn khai đúng động cơ, không để trống.
                # Câu phần mềm KHÔNG được mang cụm «phân tích phụ»/«phân tích bổ sung»: bộ dò hợp đồng SAP
                # (`hop_dong_sap.menh_de_phan_tich_phu`) đọc cụm đó là một lời hứa phân tích phụ phải có mục đặc tả
                # (giả lập cohort 02/12/2026 bắt đúng lỗi này ở K20 «Tính tái lập»).
                "- **Phần mềm:** Python 3 (statsmodels, pandas, numpy) qua công cụ phân tích của hệ thống "
                "(`tools/run_stats_analysis.py`, `tools/phan_tich_thiet_ke_dac_thu.py`) cho thống kê mô tả và các "
                "mô hình đã khai trong kế hoạch này; R ≥ 4.3 cho các phân tích cần gói chuyên dụng khi SAP có (biến thể mô "
                "hình thứ tự, hiệu chỉnh Firth, mô hình hỗn hợp, trọng số, trung gian, phân tích nhân tố); phiên bản "
                "thực chạy ghi trong nhật ký phân tích  ",
                "- **Packages:** [CẦN — survival, lme4, mice, gtsummary...]  ",
                # 02/12/2026 (ma trận 8 nguyên tắc TN-QC-08 ⚪ ở cả hai đề tài thật): G6 luôn có bước kiểm chéo bằng
                # phần mềm thứ hai (tools/kiem_cheo_g6.py — SPSS + R) nhưng SAP/đề cương không cam kết ⇒ ô «kiểm soát
                # chất lượng» của phần phân tích không chứng minh được. Khuôn mang cam kết đúng việc hệ làm thật.
                "- **Kiểm tra chéo:** trước khi báo cáo, phân tích chính được chạy lại độc lập bằng phần mềm thứ hai "
                "(R; IBM SPSS Statistics khi sẵn có) trên cùng cơ sở dữ liệu đã khoá (`tools/kiem_cheo_g6.py`); chênh lệch "
                "vượt sai số làm tròn được truy nguyên và giải quyết trước khi báo cáo; báo cáo đối chiếu lưu cùng gói tái lập  "]),
            "- **Random seed:** [CẦN BÁC SĨ ẤN ĐỊNH — ví dụ: set.seed(2026)]  ",
            "",
        ]

    # THÊM 2026-09-06 (bác sĩ duyệt «thêm mục 13–15 có điều kiện»): SPIRIT 2025 28b/28a/17/15b/15c CHỈ cho RCT — nối SAU
    # §12, KHÔNG đánh số lại §1-§12. VÁ 04/10/2026 (soát từng cổng, G4-02 — QĐ-1): §13/§14/§15 nay BẮT BUỘC khi ký SAP
    # RCT (approve_gate._G4_REQUIRED_SECTIONS_RCT) — doctrine thiet-ke-nghien-cuu đã dạy «đạt G4 khi 15 mục nếu RCT».
    sap_sections_13_to_15 = [
        "",
        "### §13 PHÂN TÍCH GIỮA KỲ VÀ QUY TẮC DỪNG (SPIRIT 2025 mục 28b)",
        "",
        "- **Có phân tích giữa kỳ:** [CẦN BÁC SĨ/THỐNG KÊ VIÊN — có/không; nếu có, số lần và mốc "
        "(thời gian hoặc % cỡ mẫu đã thu)]  ",
        "- **Quy tắc dừng (stopping rule):** [CẦN — vd O'Brien-Fleming/Pocock, ngưỡng alpha spending]  ",
        "- **Ai xem kết quả giữa kỳ và ai quyết định dừng:** [CẦN — thường là DMC/DSMB độc lập, "
        "KHÔNG phải nghiên cứu viên chính]  ",
        "- Nếu KHÔNG có phân tích giữa kỳ: [CẦN — nêu lý do, vd thời gian theo dõi ngắn/cỡ mẫu nhỏ/"
        "can thiệp nguy cơ thấp]  ",
        "",
        "### §14 HỘI ĐỒNG THEO DÕI DỮ LIỆU (DMC/DSMB, SPIRIT 2025 mục 28a)",
        "",
        "- **Có DMC/DSMB:** [CẦN — có/không]  ",
        "- **Thành phần và vai trò:** [CẦN — số thành viên, chuyên môn, cơ chế báo cáo]  ",
        "- **Độc lập với nhà tài trợ/nghiên cứu viên:** [CẦN — xác nhận độc lập + khai xung đột "
        "lợi ích]  ",
        "- **Điều lệ (charter):** [CẦN — trích dẫn/đính kèm, hoặc ghi rõ chưa lập và vì sao]  ",
        "- Nếu KHÔNG cần DMC/DSMB: [CẦN — giải thích vì sao không cần (SPIRIT 2025 mục 28a), vd "
        "can thiệp nguy cơ thấp/thời gian ngắn]  ",
        "",
        "### §15 TỔN HẠI; NGỪNG/ĐỔI CAN THIỆP VÀ TUÂN THỦ (SPIRIT 2025 mục 17, 15b, 15c)",
        "",
        "- **Định nghĩa tổn hại (harms):** [CẦN — thang phân độ biến cố bất lợi dùng, vd CTCAE]  ",
        "- **Cách đánh giá:** [CẦN — hệ thống (hỏi chủ động mỗi lần khám) hay không hệ thống "
        "(người tham gia tự báo cáo)]  ",
        # 22/11/2026: CONSORT 2025 mục 27 đòi báo tác hại ở TỪNG nhóm — SAP phải định trước cách tóm tắt (số và tỷ lệ
        # người có biến cố theo nhóm, biến cố nghiêm trọng riêng, quần thể phân tích) thay vì để lúc viết bài mới chọn.
        "- **Cách phân tích tổn hại:** [CẦN — vd số và tỷ lệ người có ≥ 1 biến cố bất lợi và có biến cố nghiêm "
        "trọng ở TỪNG nhóm; quần thể phân tích; có/không ước lượng chênh lệch kèm KTC 95%]  ",
        "- **Tiêu chí ngừng/đổi can thiệp cho MỘT người tham gia:** [CẦN — vd đổi liều khi có tác "
        "dụng phụ, tiêu chí rút khỏi nghiên cứu — khác quy tắc dừng CẢ nghiên cứu ở §13]  ",
        "- **Chiến lược cải thiện và theo dõi tuân thủ:** [CẦN — vd đếm viên thuốc hoàn trả, số "
        "buổi tham dự]  ",
        "",
    ]

    # ── §12 + chứng chỉ khoá theo khung (G4-06/G4-08) ──
    # 17/10/2026 (hội đồng G0 C1a, DP-G0-1): lực cho mục tiêu phụ G3 đã tính ⇒ §12 in CÙNG câu với A4 PHẦN 4.
    dong_luc_phu = None
    if g3.get("luc_muc_tieu_phu"):
        import run_g3_auto as _G3A  # noqa: PLC0415 — chỉ cần khi G3 có khai lực mục tiêu phụ
        dong_luc_phu = _G3A.dong_luc_muc_tieu_phu(g3.get("luc_muc_tieu_phu"))
    dong_n_12 = (f"- **Cỡ mẫu:** {n_na_note}  " if n_not_applicable else
                 (f"- **Cỡ mẫu:** N = {_n(n_adjusted)}  " if n_adjusted else "- **Cỡ mẫu:** [CẦN từ G3]  "))
    if loai12 == "dinh_tinh":
        tieu_de_12 = "### §12 KHÔNG KIỂM ĐỊNH GIẢ THUYẾT (định tính)"
        muc_12 = [
            "- **Alpha:** KHÔNG ÁP DỤNG — định tính không kiểm định giả thuyết bằng p-value  ",
            "- **Power:** KHÔNG ÁP DỤNG — cỡ mẫu theo bão hoà dữ liệu (xem §6 và A4)  ",
            dong_n_12,
            f"- **Effect size:** N/A — {design_code} không dùng effect size  ",
        ]
    elif loai12 == "khong_power":
        tieu_de_12 = "### §12 ALPHA + CỠ MẪU (không dùng power của G3)"
        muc_12 = [
            f"- **Alpha ({_alpha_sidedness}):** {_so(alpha)}  ",
            f"- **Power:** KHÔNG ÁP DỤNG cho công thức của G3 — {design_code} dùng phương pháp riêng (xem A4)  ",
            dong_n_12,
            f"- **Effect size:** N/A — {design_code} không dùng effect size  ",
        ]
    elif loai12 == "chinh_xac":
        tieu_de_12 = "### §12 ALPHA + ĐỘ CHÍNH XÁC (cỡ mẫu theo sai số cho phép)"
        muc_12 = [
            f"- **Alpha ({_alpha_sidedness}):** {_so(alpha)} — độ tin cậy {do_tin_cay}  ",
            f"- **Tỷ lệ ước lượng (p):** {_so(effect_val)}  ",
            f"- **Sai số tuyệt đối cho phép (d):** ±{_so(precision)}  ",
            dong_n_12,
            ("- **Power:** kết cục chính không dùng — cỡ mẫu theo độ chính xác của ước lượng, không kiểm định giả "
             "thuyết; mục tiêu phụ xem dòng «Lực cho mục tiêu phụ»  " if dong_luc_phu else
             "- **Power:** kết cục chính không dùng — cỡ mẫu theo độ chính xác của ước lượng, không kiểm định giả "
             "thuyết; mục tiêu phụ xem dòng «Giả thuyết mục tiêu phụ»  " if gia_thuyet_phu else
             "- **Power:** không dùng — cỡ mẫu theo độ chính xác của ước lượng, không kiểm định giả thuyết  "),
        ]
    else:
        tieu_de_12 = "### §12 ALPHA + POWER"
        _bt_luc = g3.get("bien_the_co_mau") if loai12 == "power" and design_code == "cross_sectional" else None
        _bt_luc = _bt_luc if isinstance(_bt_luc, dict) and _bt_luc.get("nguon") else None
        muc_12 = [
            f"- **Alpha ({_alpha_sidedness}):** {_so(alpha)}  ",
            f"- **Power:** {_phan_tram(power)}  ",
            dong_n_12,
            (f"- **Effect size:** N/A — {design_code} không dùng effect size  " if effect_size_not_applicable else
             # 10/12/2026 (YC-06): N theo bộ tính LỰC của biến thể ⇒ hiệu ứng cần phát hiện là tham số của bộ tính đó
             # (đặc tả cỡ mẫu biến thể ở §18), không phải tỷ lệ đối chiếu PREVALENCE của mã chuỗi
             (f"- **Effect size dự kiến:** theo bộ tính của biến thể ({_bt_luc['nguon']}) — hiệu ứng cần phát hiện "
              "và nguồn ở dòng «Cỡ mẫu theo thiết kế biến thể»  " if _bt_luc else
              f"- **Effect size dự kiến:** {effect_type} = {_so(effect_val)}  " if effect_val is not None
              else "- **Effect size:** [CẦN từ G3]  ")),
        ]
        if hypothesis_type in ("non_inferiority", "equivalence"):
            # THÊM 2026-07-24 (vòng 18): margin Δ phải có trong SAP được ký. VÁ 04/10/2026: chỉ NI/tương đương —
            # cắt ngang phân tích có hypothesis_type=descriptive_precision từng bị in khối margin «[CẦN từ G3]».
            muc_12 += [f"- **Loại giả thuyết:** {hypothesis_type}  ",
                       f"- **Biên (margin, Δ):** {_so(margin)} "
                       "— [CẦN Hội đồng/thống kê viên xác nhận biện minh lâm sàng TRƯỚC KHI KÝ]  "]
            if g3.get("outcome_direction"):
                muc_12.append(f"- **Chiều kết cục:** {g3.get('outcome_direction')}  ")
        if effect_type == "MD":
            # THÊM 2026-07-06: SD bắt buộc để tái tạo cỡ mẫu kết cục liên tục.
            muc_12.append(f"- **Độ lệch chuẩn (SD) kết cục:** {_so(sd)}  " if sd is not None
                          else "- **SD kết cục:** [CẦN từ G3 — bắt buộc khi effect_type=MD]  ")
        # 24/12/2026: ở bệnh–chứng p0 là tỷ lệ PHƠI NHIỄM của nhóm chứng (G3 tính cỡ mẫu và đề cương đều gọi đúng thế)
        nhan_p0 = ("Tỷ lệ biến cố nhóm chứng (p0)" if design_code != "case_control" else
                   f"Tỷ lệ phơi nhiễm ở {(BT.tu_doi_chung(hon_hop) or {}).get('chung') or 'nhóm chứng'} (p0)")
        for khoa, nhan in (("p0", nhan_p0), ("p_event", "Tỷ lệ biến cố (log-rank, p_event)")):
            # 10/12/2026 (YC-06): bộ tính theo lực của biến thể không dùng p0/p_event (mặc định máy còn trong checkpoint)
            # 23/12/2026: p_event là tham số của công thức log-rank — đề tài khác HR vẫn mang giá trị mặc định 0,25 của bộ
            # tính trong checkpoint, in ra là đưa con số không ai giả định vào khối người ký
            if g3.get(khoa) is not None and not _bt_luc and not (khoa == "p_event" and effect_type != "HR"):
                muc_12.append(f"- **{nhan}:** {_so(g3.get(khoa))}  ")
        if design_code == "diagnostic" and g3.get("n_benh") is not None:
            muc_12 += [f"- **Số ca bệnh cần:** {_n(g3.get('n_benh'))}  ",
                       f"- **Số ca không bệnh cần:** {_n(g3.get('n_khong_benh'))}  ",
                       f"- **Tỷ lệ hiện mắc dự kiến:** {_so(g3.get('prevalence'))}  "]
    if gia_thuyet_phu and str(gia_thuyet_phu).strip() and loai12 != "dinh_tinh":
        muc_12.append(f"- **Giả thuyết mục tiêu phụ (định trước, gate_params.G0.hypothesis_secondary):** "
                      f"{' '.join(str(gia_thuyet_phu).split())}  ")
    if dong_luc_phu and loai12 != "dinh_tinh":
        muc_12.append(f"- **Lực cho mục tiêu phụ:** {dong_luc_phu} (G3 A4 PHẦN 2c)  ")
    if loai12 != "dinh_tinh" and g3.get("dropout") is not None:
        muc_12.append(f"- **Tỷ lệ bỏ cuộc dự kiến:** {_so(g3.get('dropout'))}  ")
    if co_cum:
        muc_12 += [f"- **Hiệu ứng thiết kế (DE):** {_so(design_effect)}  ",
                   f"- **ICC:** {_so(icc)}  ",
                   f"- **Cỡ cụm trung bình (m):** {_so(cluster_size)}  "]
        if g3.get("n_clusters") is not None:
            muc_12.append(f"- **Số cụm:** {_n(g3.get('n_clusters'))}  ")
    if g3.get("population_n") is not None:
        muc_12.append(f"- **Quần thể hữu hạn (FPC):** N = {_n(g3.get('population_n'))}  ")

    # khung chứng chỉ rộng cố định ⇒ lý do dài của biến thể chỉ in bản gọn (đủ ở §1/§12)
    _na_cc = "Không tính cỡ mẫu (biến thể — xem A4)" if _kcm else n_na_note
    dong_co_mau_cc = (f"║ Cỡ mẫu   : {_na_cc:<49} ║" if n_not_applicable else
                      (f"║ Cỡ mẫu   : N = {_n(n_adjusted):<45} ║" if n_adjusted
                       else "║ Cỡ mẫu   : [CẦN từ G3]                                      ║"))
    def _o_khung(nhan, gia_tri):
        return f"║ {nhan:<10}: {gia_tri:<48} ║"

    if loai12 == "dinh_tinh":
        chung_chi_so = [_o_khung("Alpha", "KHÔNG ÁP DỤNG (định tính)"),
                        _o_khung("Power", "KHÔNG ÁP DỤNG (bão hoà dữ liệu)")]
    elif loai12 == "khong_power":
        chung_chi_so = [_o_khung("Alpha", f"{_so(alpha)} ({_alpha_sidedness})"),
                        _o_khung("Power", "KHÔNG ÁP DỤNG (xem A4)")]
    elif loai12 == "chinh_xac":
        chung_chi_so = [_o_khung("Alpha", f"{_so(alpha)} (độ tin cậy {do_tin_cay})"),
                        _o_khung("Sai số d", f"±{_so(precision)} (p = {_so(effect_val)})")]
    else:
        chung_chi_so = [f"║ Alpha     : {_so(alpha)} ({_alpha_sidedness})                                  ║",
                        f"║ Power     : {_phan_tram(power)}                                            ║"]
        if effect_type == "MD":
            chung_chi_so.append(f"║ SD kết cục: {_so(sd):<48} ║" if sd is not None
                                else "║ SD kết cục: [CẦN từ G3 — bắt buộc khi effect_type=MD]       ║")
        if hypothesis_type in ("non_inferiority", "equivalence"):
            chung_chi_so += [f"║ Giả thuyết: {hypothesis_type:<48} ║",
                             f"║ Margin (Δ): {_so(margin):<48} ║"]

    muc_bat_buoc = chuoi_muc_bat_buoc(design_code)
    vai_tro_ky = GC.required_reviewer_role_hint("G4")
    lines = [
        "# A5 — SAP FINAL + SAP LOCK CERTIFICATE (DRAFT — CHỜ BÁC SĨ KÝ)",
        f"**Đề tài:** {TDT.ten_chinh_thuc(BASE / 'exports' / study, topic)}  ",
        f"**Mã:** {study} | **Phiên bản SAP:** {PHIEN_BAN_SAP_DAU} | **Ngày sinh:** {run_date}",
        f"**Chuẩn báo cáo:** {reporting_std}",
        "",
        "> ⚠️ **CỔNG G4 — SAP LOCK:** SAP này ở trạng thái DRAFT. Bác sĩ phải đọc, điền [CẦN...], KÝ ở Phần 5.",
        "> Sau khi ký: KHÔNG thay đổi kết cục chính / mô hình chính. Phân tích thêm sau khi xem dữ liệu → ghi THĂM DÒ.",
        "",
        "---",
        "",
        "## PHẦN 1 — THÔNG TIN ĐỀ TÀI",
        "",
        "| Mục | Nội dung |",
        "|---|---|",
        f"| Tên đề tài | {TDT.ten_chinh_thuc(BASE / 'exports' / study, topic)} |",
        f"| Mã nghiên cứu | {study} |",
        f"| Thiết kế | {design_primary} |",
        f"| Chuẩn báo cáo | {reporting_std} |",
        f"| Ngày soạn SAP | {run_date} |",
        f"| Phiên bản | {PHIEN_BAN_SAP_DAU} |",
        "",
        "---",
        "",
        "## PHẦN 2 — LỊCH SỬ PHIÊN BẢN SAP",
        "",
        "| Phiên bản | Ngày | Người soạn | Thay đổi chính |",
        "|---|---|---|---|",
        f"| {PHIEN_BAN_SAP_DAU} | {run_date} | [CẦN TÊN TÁC GIẢ] | Bản đầu tiên (tự động từ G1) |",
        "",
        "---",
        "",
        f"## PHẦN 3 — SAP {'15' if design_code == 'rct' else '12'} MỤC CUỐI",
        "",
        "### §1 QUẦN THỂ PHÂN TÍCH",
        "",
        f"- **Quần thể chính:** {pop}  ",
        # THÊM 06/09/2026: RCT trỏ NGƯỢC sang đề cương §6.2 (TIDieR) thay vì chép lại.
        *(["- **Mô tả can thiệp/đối chứng (TIDieR):** xem mục «Can thiệp và đối chứng» của "
           "đề cương (§6.2 ở bản đề cương thống nhất) — không lặp lại ở đây để tránh hai nơi "
           "cùng một sự thật dễ lệch nhau.  "] if design_code == "rct" else []),
        dong_co_mau_1,
        *dong_n_toi_thieu,
        "- **Tiêu chí nhận:** [CẦN BÁC SĨ ĐIỀN — từ đề cương]  ",
        "- **Tiêu chí loại:** [CẦN BÁC SĨ ĐIỀN]  ",
        *([] if design_code == "rct" else _dong_xen_ngang(estimand, main_method)),
        "",
        "### §2 KẾT CỤC",
        "",
        *_dong_muc_2(design_code, ket_cuc_chinh_da_chot),
        "",
        "### §3 THỐNG KÊ MÔ TẢ",
        "",
        *_thong_ke_mo_ta(design_code, loai12, BT.sap_g4(hon_hop, "mo_ta"),
                         ghep_ca_the=(khung or {}).get("kieu_ghep") == "ca_the"),
        "",
        "### §4 PHÂN TÍCH CHÍNH",
        "",
        *dong_muc4,
        "",
        *sap_sections_5_to_9,
        *muc_10,
        "### §11 DUMMY TABLES (Khung bảng kết quả)",
        "",
        # 10/12/2026 (YC-06): biến thể khai khung bảng riêng (ngẫu nhiên Mendel — đơn vị là SNP, không có người)
        *(BT.sap_g4(hon_hop, "bang_gia") or
          _bang_gia(design_code, loai12, bool(g3.get("ghep_ca_the")), BT.tu_doi_chung(hon_hop))),
        *_bang_theo_muc_tieu(muc_tieu, HH.muc_tieu_dinh_tinh(hon_hop) if HH.khoi(hon_hop) else frozenset()),
        "",
        tieu_de_12,
        "",
        *muc_12,
        *(sap_sections_13_to_15 if design_code == "rct" else []),
        *muc_kinh_te(kinh_te),
        *muc_hon_hop(hon_hop),
        *BT.muc_sap(hon_hop),  # §18 — [] khi G1 không khai bien_the_thiet_ke (hon_hop = study_meta đầy đủ)
        # §19 (08/12/2026) — mục Gamble 2017/Hiemstra 2019 chưa có chỗ ở §1–§18; chỉ RCT và quan sát, [] với thiết kế khác
        *G19.dong_muc_19(design_code, study, hon_hop if isinstance(hon_hop, dict) else None),
        "",
        "---",
        "",
        "## PHẦN 4 — THAY ĐỔI SAU KHI KHÓA",
        "",
        "| Ngày | Mô tả thay đổi | Loại | Người duyệt |",
        "|---|---|---|---|",
        "| (chưa có) | | | |",
        "",
        "> **Quy tắc:** Mọi thay đổi sau khi ký → phân loại TIỀN ĐỊNH / THĂM DÒ / SAP AMENDMENT.  ",
        "> Không được thay đổi kết cục chính hoặc mô hình chính sau khi xem dữ liệu.",
        "",
        "---",
        "",
        "## PHẦN 5 — SAP LOCK CERTIFICATE (DRAFT — CHỜ KÝ)",
        "",
        "```",
        "╔══════════════════════════════════════════════════════════════╗",
        f"║              SAP LOCK CERTIFICATE — PHIÊN BẢN {PHIEN_BAN_SAP_DAU}          ║",
        "╠══════════════════════════════════════════════════════════════╣",
        f"║ Đề tài    : {study:<48} ║",
        f"║ Ngày soạn : {run_date:<48} ║",
        dong_co_mau_cc,
        *chung_chi_so,
        "║ KQ chính  : [CẦN BÁC SĨ ĐIỀN — từ SAP §2]                 ║",
        "║ Phân tích : [CẦN BÁC SĨ ĐIỀN — quần thể phân tích]        ║",
        "╠══════════════════════════════════════════════════════════════╣",
        "║ TRẠNG THÁI: DRAFT — CHỜ KÝ                                 ║",
        "╠══════════════════════════════════════════════════════════════╣",
        "║ Chủ nhiệm đề tài: _________________________ Ngày: ___/___/ ║",
        "║ Đồng tác giả:     _________________________ Ngày: ___/___/ ║",
        "╚══════════════════════════════════════════════════════════════╝",
        "",
        # VÁ 04/10/2026 (soát từng cổng, G4-11): hướng dẫn cũ «Cung cấp ngày ký → hệ thống ghi G4_STATUS: LOCKED» trái
        # cơ chế thật — chốt khoá là bản ghi phê duyệt có niêm phong do thống kê viên/PI TỰ ký bằng approve_gate.py.
        "  → Ký số: thống kê viên/PI TỰ chạy approve_gate.py --gate G4 (sổ cái phê duyệt có niêm phong)",
        "  → Bản giấy có chữ ký (nếu đơn vị yêu cầu): scan lưu exports/<study>/G4_SAP_SIGNED.pdf",
        "  → Chỉ khi sổ cái có phê duyệt G4 hợp lệ mới được xem dữ liệu (G5→G6)",
        "```",
        "",
        "---",
        "",
        "## PHẦN 6 — TIÊU CHÍ QUA CỔNG G4 + CƠ CHẾ MỞ KHÓA",
        "",
        "**Để G4 đạt PASS_G4_SAP_LOCKED:**",
        f"1. Điền TẤT CẢ ô [CẦN...] ở các mục bắt buộc {muc_bat_buoc} và ở chứng chỉ khoá (Phần 5); "
        "không xoá mục bắt buộc nào",
        f"2. Chạy `python3 tools/hop_dong_sap.py ghi --study {study}` sau khi điền xong (lập hợp đồng SAP máy đọc "
        f"G4_SAP_CONTRACT_{study}.json, ghi băm vào chứng chỉ khoá), rồi `python3 tools/g4_quality_gate.py --study "
        f"{study}` — trạng thái phải là READY_FOR_SIGNATURE (G3 đã chốt PASS_G3_CONFIRMED, số liệu ký khớp G3)",
        "3. Thống kê viên/PI ghi xác nhận vào study_meta.json → gate_params.G4 (epv_vif_reviewed, "
        "missing_data_mechanism_confirmed, subgroup_multiplicity_predefined_confirmed, reviewed_by_role, reviewed_at "
        "ISO-8601, dau_van_tay_chot = dấu nội dung SAP mà bộ chấm in)",
        f"4. Thống kê viên/PI TỰ ký: `python3 tools/approve_gate.py --study {study} --gate G4 --artifact "
        f"exports/{study}/G4_A5_SAP_FINAL_{study}.md --reviewer-role <{vai_tro_ky}> --reviewer-ref <mã người duyệt>` "
        "— hệ thống KHÔNG tự ghi trạng thái khoá",
        "",
        "**Chỉ sau khi G4 được ký trên sổ cái:**",
        "- Mới được mở dữ liệu (G5)",
        "- Mới được chạy phân tích chính (G6)",
        "- Mọi phân tích trước khi ký bị coi là 'thăm dò'",
        "",
        "---",
        "*Cần bác sĩ kiểm chứng. SAP này chỉ có hiệu lực pháp lý sau khi được ký.*",
    ]
    return _dong_bo_chung_chi(_dien_khung("\n".join(lines), khung, design_code, hypothesis_type))


def _dong_bo_chung_chi(sap: str) -> str:
    """Ô «KQ chính» của chứng chỉ khoá (PHẦN 5) = ĐÚNG dòng «Kết cục chính» của §2 khi §2 đã có nội dung (16/11/2026).

    Giả lập trọn vòng: ô này luôn sinh «[CẦN BÁC SĨ ĐIỀN — từ SAP §2]» ⇒ người điền chép lại §2 bằng lời khác (thêm
    cách đo, thời điểm) và G4-AUTO-13 chặn vì «KQ chính» khác §2 (đề tài định tính). Chép đúng chuỗi §2 (bỏ chú thích
    điền sẵn); §2 còn ô trống ⇒ giữ nguyên ô [CẦN …] cho người điền. 27/12/2026: ô «Phân tích» chép dòng «Quần thể phân
    tích CHÍNH» của §4 khi SAP có dòng đó (thử nghiệm ngẫu nhiên) — trước đó người ký phải viết lại điều đã chốt cách
    đó hai mục; thiết kế khác chỉ có «Phân tích đầy đủ» ở §4 nên ô vẫn chờ người."""
    import placeholder_contract as PC  # noqa: PLC0415
    import quyet_dinh_da_chot as QD  # noqa: PLC0415 — mẫu chú thích điền sẵn dùng chung

    qt = re.search(r"^- \*\*Quần thể phân tích CHÍNH:\*\*\s*([^\n]+?)\s*$", sap, re.M)
    qt_cau = HD._quan_the_chinh_bai_bao(QD.GHI_CHU_DIEN_SAN_RE.sub("", qt.group(1))) if qt else ""
    if qt_cau:
        sap = sap.replace("║ Phân tích : [CẦN BÁC SĨ ĐIỀN — quần thể phân tích]        ║", f"║ Phân tích : {qt_cau} ║", 1)
    m = re.search(r"^- \*\*Kết cục chính:\*\*\s*([^\n]+?)\s*$", sap, re.M)
    if not m:
        return sap
    kc = QD.GHI_CHU_DIEN_SAN_RE.sub("", m.group(1)).strip()
    if not kc or PC.co_o_trong(kc):
        return sap
    return sap.replace("║ KQ chính  : [CẦN BÁC SĨ ĐIỀN — từ SAP §2]                 ║", f"║ KQ chính  : {kc} ║", 1)


#: Cách phân tích một kết cục phụ theo kiểu biến của ma trận G3 — (đề tài so sánh nhóm, đề tài mô tả). Thước đo gọi tên
#: ở đây là thước đo đặc tả G6 phải tính (`hop_dong_sap.kiem_thuoc_do_phu_sap`)
_CACH_PHU = {
    "nhi_phan": ("tỷ lệ từng nhóm, hiệu số nguy cơ thô và tỷ số nguy cơ (RR) kèm KTC 95%, RR", "tỷ lệ kèm KTC 95%"),
    "lien_tuc": ("trung bình từng nhóm, hiệu số trung bình kèm KTC 95%", "trung bình (độ lệch chuẩn) hoặc trung vị (tứ "
                 "phân vị)"),
    "dem": ("tần suất từng nhóm, tỷ số tỷ suất kèm KTC 95%", "trung vị (tứ phân vị)"),
    "thoi_gian_den_su_kien": ("đường Kaplan–Meier, tỷ số hazard kèm KTC 95%", "đường Kaplan–Meier"),
}
_CACH_PHU_KHAC = ("phân bố theo mức ở từng nhóm", "phân bố theo mức kèm tỷ lệ")
#: bệnh–chứng không ước lượng được nguy cơ nên không có RR, hiệu số nguy cơ
_CACH_PHU_BENH_CHUNG = {"nhi_phan": "tỷ lệ từng nhóm, tỷ số chênh (OR) kèm KTC 95%, OR"}


def _dong_ket_cuc_phu(ten: str, dc, design_code, bien_the: bool) -> str:
    """Nội dung dòng «Kết cục phụ» của SAP §2 (23/12/2026): kết cục G1 + biến + cách phân tích. Trước đây máy chỉ chép
    tên kết cục ⇒ SAP khoá lời hứa không có biến, không phương pháp, G6 bỏ qua mà không cổng nào hỏi. `dc` là mục của
    `ma_tran_muc_tieu_bien.doi_chieu_ket_cuc_phu`; None (đề tài chưa có ma trận) ⇒ chép tên như cũ."""
    if not dc:
        return ten
    if dc["trang_thai"] == "khong_phan_tich":
        return f"{ten} — KHÔNG phân tích trong đề tài này: {dc['ly_do'].rstrip('. ')} (PI chốt ở G3)"
    if dc["trang_thai"] == "chua_co":
        return f"{ten} — [CẦN biến và cách phân tích — khai gate_params.G3.ket_cuc_phu_khai rồi chạy lại G3 → G4]"
    thieu = [f"`{b}`" for b, _ in dc["bien"] if f"`{b}`" not in ten]
    cach = dc["cach"]
    if not cach:
        o = 0 if design_code in ("rct", "cohort", "case_control") and not bien_the else 1
        rieng = _CACH_PHU_BENH_CHUNG if design_code == "case_control" and o == 0 else {}
        cach = "; ".join(dict.fromkeys(rieng.get(k) or _CACH_PHU.get(k, _CACH_PHU_KHAC)[o] for _, k in dc["bien"]))
        if bien_the:
            cach += ", theo khung phân tích của §4"
        elif o == 0:
            cach += (" " if cach.endswith((" RR", " OR")) else ", ") + "hiệu chỉnh cùng hiệp biến với phân tích chính"
    return f"{ten}" + (f" — biến {', '.join(thieu)}" if thieu else "") + f"; phân tích: {cach}; diễn giải thăm dò"


def _dien_khung(sap: str, khung, design_code, hypothesis_type: str = "superiority") -> str:
    """Điền ô [CẦN …] của SAP bằng khung đề tài ĐÃ CHỐT (15/11/2026). Chỉ thay đúng các dòng khuôn; vắng dữ kiện ⇒ giữ
    nguyên [CẦN …]. §2 định tính có nhánh riêng; riêng hai dòng «Kết cục phụ 1/2» định tính điền theo danh sách G1
    đã chốt (23/11/2026)."""
    if not khung:
        return sap
    nhan = " *(điền sẵn từ quyết định đã chốt — thống kê viên/PI sửa nếu cần)*"
    # 22/11/2026: §9 «định nghĩa thay thế» — chép CỤ THỂ từng định nghĩa đã khai ở ma trận G3 (biến, định nghĩa, căn
    # cứ) thay dòng chung; G6 chạy tự động theo đúng các dòng này (tools/dinh_nghia_thay_the.py)
    import dinh_nghia_thay_the as DTT  # noqa: PLC0415

    sap = DTT.thay_dong_chung(sap, khung.get("dinh_nghia_thay_the") or [], co_ma_tran=bool(khung.get("co_ma_tran_g3")))
    if design_code == "rct":  # CONSORT: quần thể theo đề cương định trước bằng biến tuân thủ của ma trận G3
        sap = DTT.chen_theo_de_cuong(sap, khung.get("tuan_thu_de_cuong"), hypothesis_type,
                                     *(("quần thể phân tích chính ở §4",) if khung.get("quan_the_phan_tich_bien_the")
                                       else ()))
    thay = {}
    if khung.get("tieu_chi_nhan"):
        thay["- **Tiêu chí nhận:** [CẦN BÁC SĨ ĐIỀN — từ đề cương]  "] = (
            f"- **Tiêu chí nhận:** {'; '.join(khung['tieu_chi_nhan'])}{nhan}  ")
    if khung.get("tieu_chi_loai"):
        thay["- **Tiêu chí loại:** [CẦN BÁC SĨ ĐIỀN]  "] = (
            f"- **Tiêu chí loại:** {'; '.join(khung['tieu_chi_loai'])}{nhan}  ")
    kc = khung.get("ket_cuc") or {}
    if design_code != "qualitative" and kc.get("name"):
        phan = [str(kc["name"])]
        if kc.get("measure"):
            phan.append(f"đo bằng {kc['measure']}")
        if kc.get("timepoint"):
            phan.append(f"thời điểm: {kc['timepoint']}")
        bien = f" — biến `{khung['ket_cuc_bien']}`" if khung.get("ket_cuc_bien") else ""
        thay["- **Kết cục chính:** [CẦN BÁC SĨ ĐIỀN — ví dụ: tỷ lệ nhập viện tim mạch trong 12 tháng]  "] = (
            f"- **Kết cục chính:** {'; '.join(phan)}{bien}{nhan}  ")
        if kc.get("type"):
            thay["- **Đơn vị / ngưỡng:** [CẦN]  "] = (
                f"- **Đơn vị / ngưỡng:** {kc['type']}" + (f" — {kc['measure']}" if kc.get("measure") else "") + "  ")
    phu = list(khung.get("ket_cuc_phu") or [])
    if design_code != "qualitative":
        dc = {x["ten"]: x for x in khung.get("ket_cuc_phu_ma_tran") or []}
        phu = [_dong_ket_cuc_phu(str(x), dc.get(str(x)), design_code, bool(khung.get("bien_the_thiet_ke")))
               for x in phu]
    # 15/12/2026 (giả lập thí điểm — 4 kết cục phụ): khuôn có HAI ô; kết cục phụ thứ 3 trở đi G1 đã chốt nối ngay sau
    # ô 2 (trước đây bị cắt mất ⇒ SAP không nhắc biến của chúng, MT-09 «SAP chưa gọi đúng tên biến»)
    du_phu = "".join(f"\n- **Kết cục phụ {j + 1}:** {phu[j]}{nhan}  " for j in range(2, len(phu)))
    for i, dong in enumerate(("- **Kết cục phụ 1:** [CẦN]  ", "- **Kết cục phụ 2:** [CẦN]  ")):
        if i < len(phu):
            thay[dong] = f"- **Kết cục phụ {i + 1}:** {phu[i]}{nhan}  " + (du_phu if i == 1 else "")
        elif khung.get("phu_da_khai"):  # 16/11/2026: G1 đã chốt ÍT kết cục phụ hơn số ô ⇒ ô dư ghi «không có»
            thay[dong] = f"- **Kết cục phụ {i + 1}:** Không có — G1 chốt {len(phu)} kết cục phụ{nhan}  "
    if khung.get("phu_da_khai") and not phu:
        thay["- **Kết cục phụ 2:** [CẦN — câu hỏi/chủ đề nghiên cứu phụ, hoặc KHÔNG ÁP DỤNG]  "] = (
            f"- **Kết cục phụ 2:** Không áp dụng — G1 không chốt kết cục/chủ đề phụ{nhan}  ")
    # 23/11/2026 (giả lập định tính): SAP định tính để NGUYÊN cả hai ô «Kết cục phụ 1/2» khi G1 chốt KHÔNG có câu hỏi
    # phụ mà G0 còn mang một chủ đề phụ cũ (danh sách gộp `ket_cuc_phu` lấy G0 khi G1 rỗng) ⇒ ô rơi về «chưa có thông
    # tin». Định tính quyết bằng danh sách G1 ĐÃ CHỐT: có ⇒ chép từng câu hỏi/chủ đề phụ; rỗng ⇒ không áp dụng.
    if design_code == "qualitative" and isinstance(khung.get("ket_cuc_phu_g1"), list):
        phu_g1 = [str(x).strip() for x in khung["ket_cuc_phu_g1"] if str(x).strip()]
        for i in (1, 2):
            thay[f"- **Kết cục phụ {i}:** [CẦN — câu hỏi/chủ đề nghiên cứu phụ, hoặc KHÔNG ÁP DỤNG]  "] = (
                f"- **Kết cục phụ {i}:** {phu_g1[i - 1]}{nhan}  " if i <= len(phu_g1) else
                f"- **Kết cục phụ {i}:** Không áp dụng — G1 không chốt câu hỏi/chủ đề nghiên cứu phụ{nhan}  "
                if not phu_g1 else
                f"- **Kết cục phụ {i}:** Không có — G1 chốt {len(phu_g1)} câu hỏi/chủ đề nghiên cứu phụ{nhan}  ")
    # 16/11/2026: tiêu chí ngừng/cứu trợ cho TỪNG người tham gia (SPIRIT 15b) G1 đã chốt ⇒ §15 không hỏi lại
    if str(khung.get("ngung_mot_nguoi") or "").strip():
        thay["- **Tiêu chí ngừng/đổi can thiệp cho MỘT người tham gia:** [CẦN — vd đổi liều khi có tác "
             "dụng phụ, tiêu chí rút khỏi nghiên cứu — khác quy tắc dừng CẢ nghiên cứu ở §13]  "] = (
            f"- **Tiêu chí ngừng/đổi can thiệp cho MỘT người tham gia:** {khung['ngung_mot_nguoi']}{nhan}  ")
    if khung.get("dinh_nghia_ton_hai_g2"):
        thay["- **Định nghĩa tổn hại (harms):** [CẦN — thang phân độ biến cố bất lợi dùng, vd CTCAE]  "] = (
            f"- **Định nghĩa tổn hại (harms):** {khung['dinh_nghia_ton_hai_g2']} *(theo mục 1 kế hoạch an toàn G2)*  ")
    # quần thể phân tích CHÍNH suy từ chiến lược biến cố xen ngang của estimand G1 (treatment-policy ⇒ ITT); 15/12/2026
    # (giả lập thí điểm): biến thể đã khai câu quần thể riêng thì điền cả khi estimand dùng chiến lược khác — trước đó ô
    # [CẦN] hỏi lại điều G1 đã chốt
    if khung.get("itt_tu_estimand") or khung.get("quan_the_phan_tich_bien_the"):
        # 11/12/2026 (YC-06): biến thể không có nhóm (loạt N-of-1) khai câu quần thể riêng — «phân tích theo nhóm được
        # phân bổ» sai sự thật cấu trúc
        qt_bt = khung.get("quan_the_phan_tich_bien_the")
        thay["- **Quần thể phân tích CHÍNH:** [CẦN THỐNG KÊ VIÊN/PI CHỐT — phải khớp chiến lược biến cố xen ngang của "
             "estimand (vd treatment-policy ⇒ ITT); quần thể khác (vd per-protocol) chỉ là phân tích độ nhạy ở §9]  "] = (
            f"- **Quần thể phân tích CHÍNH:** {qt_bt}{nhan}  " if qt_bt else
            f"- **Quần thể phân tích CHÍNH:** ITT — {khung.get('cau_itt') or BT.CAU_ITT} "
            "(suy từ chiến lược treatment-policy của estimand G1); per-protocol chỉ là phân tích độ nhạy ở §9"
            f"{nhan}  ")
    if khung.get("bien_phan_tich"):
        thay["- **Biến độc lập đưa vào:** [CẦN BÁC SĨ LIỆT KÊ — kèm lý do lâm sàng / DAG]  "] = (
            f"- **Biến độc lập đưa vào:** {', '.join(khung['bien_phan_tich'])} *(từ ma trận mục tiêu–biến)* — lý do "
            "lâm sàng/DAG cho từng biến: [CẦN THỐNG KÊ VIÊN/PI]  ")
    if khung.get("bien_imputation"):
        thay["- **Biến đưa vào mô hình imputation:** [CẦN BÁC SĨ ĐIỀN]  "] = (
            f"- **Biến đưa vào mô hình imputation:** {', '.join(f'`{b}`' for b in khung['bien_imputation'])} *(mọi "
            "biến phân tích của ma trận — thống kê viên xác nhận; biến của phân tích nhóm nhỏ ở mục 7 mà chưa có tên ở "
            "đây thì thêm vào)*  ")
    if design_code == "qualitative":
        for nhan_o, khoa, mau in (
                ("Tiếp cận", "tiep_can", "- **Tiếp cận:** [CẦN BÁC SĨ — quy nạp (inductive)/diễn dịch (deductive)/hỗn hợp]  "),
                ("Tiêu chí bão hòa", "bao_hoa",
                 "- **Tiêu chí bão hòa:** [CẦN BÁC SĨ — vd không còn mã/chủ đề mới sau N cuộc phỏng vấn liên tiếp]  "),
                ("Chiến lược chọn mẫu", "chon_mau",
                 "- **Chiến lược chọn mẫu:** [CẦN BÁC SĨ — purposive/maximum variation/theoretical sampling]  ")):
            if str(khung.get(khoa) or "").strip() and "[CẦN" not in str(khung[khoa]):
                thay[mau] = f"- **{nhan_o}:** {khung[khoa]}{nhan}  "
    for cu, moi in thay.items():
        sap = sap.replace(cu, moi)
    return _them_bien_vai_tro(sap, khung)


# 06/12/2026 (trọn vòng đồng thuận M5): «phep_do_so_sanh» — giá trị của phương pháp so sánh trên cùng người; thiếu tên
# biến ở §4 ⇒ MT-09 «SAP chưa gọi đúng tên biến».
# 24/12/2026: vai «thoi_gian» còn là tháng thứ của chuỗi (ITS), số ngày quan sát (chuỗi ca tự đối chứng), số ca kỳ vọng
# (sinh thái) ⇒ nhãn chung «biến thời gian»; biến thể mang nghĩa khác khai ở `_NHAN_VAI_TRO_BIEN_THE`
_NHAN_VAI_TRO_BIEN_THE = {"ecological": {"thoi_gian": "biến mẫu số của tỷ suất"}}
_NHAN_VAI_TRO_CAU_TRUC = (("cum", "biến cụm"), ("thoi_gian", "biến thời gian"), ("su_kien", "biến sự kiện"),
                          ("trong_so", "biến trọng số"), ("bo_ghep", "biến bộ ghép"),
                          ("phep_do_so_sanh", "biến đo bằng phương pháp so sánh"),
                          # 08/12/2026 (việc 3): giai đoạn tuyển của thiết kế hai giai đoạn Simon
                          ("giai_doan", "biến thiết kế Simon (1/2)"),
                          # 10/12/2026 (YC-06): ngẫu nhiên Mendel hai mẫu — cột ghép cặp của thống kê tóm tắt
                          ("ma_bien_the", "biến định danh SNP"), ("sai_so_phoi_nhiem", "sai số chuẩn của β SNP–phơi nhiễm"),
                          # 11/12/2026 (YC-06, gộp mạng lưới): vai «sai_so_ket_cuc» dùng chung cho MR (SE của β SNP–kết
                          # cục) và gộp mạng lưới (SE của log HR) ⇒ nhãn nói đúng vai, khái niệm trong ngoặc nói đúng cột;
                          # nhãn cũ «β SNP–kết cục» in vào SAP/đề cương của mạng lưới là chữ của thiết kế khác
                          ("sai_so_ket_cuc", "sai số chuẩn của kết cục chính"),
                          # 17/12/2026 (loại 8/23): cờ tiểu thuần tập 0/1 của thiết kế ca–thuần tập
                          ("tieu_thuan_tap", "biến cờ tiểu thuần tập (0/1)"))


def _them_bien_vai_tro(sap: str, khung) -> str:
    """Gọi đúng TÊN biến của các vai trò cấu trúc (cụm, thời gian, sự kiện, trọng số) ở §4 và biến mô tả đặc điểm mẫu
    ở §3, lấy từ ma trận mục tiêu–biến ĐẠT (17/11/2026). Trước đó SAP chỉ nêu biến độc lập + kết cục ⇒ MT-09 cảnh báo
    «SAP chưa gọi đúng tên biến» ở RCT cụm (`ma_phong_kham`), thuần tập sống còn (biến sự kiện) và định tính (biến
    mô tả người tham gia). Biến SAP đã nhắc thì không lặp lại; khuôn §3/§4 không thấy ⇒ giữ nguyên."""
    khai = khung.get("khai_niem") or {}

    def _chua_nhac(b):
        return b and not re.search(rf"(?<![A-Za-z0-9_]){re.escape(b)}(?![A-Za-z0-9_])", sap)

    bt = khung.get("bien_the_thiet_ke")
    rieng = _NHAN_VAI_TRO_BIEN_THE.get(str((bt.get("ma") if isinstance(bt, dict) else bt) or ""), {})
    cau_truc = [f"{rieng.get(k, nhan)} `{b}` ({khai.get(b) or b})" for k, nhan in _NHAN_VAI_TRO_CAU_TRUC
                for b in [(khung.get("bien_cau_truc") or {}).get(k)] if _chua_nhac(b)]
    # 15/12/2026 (MT-09, giả lập thí điểm): biến nhóm phân bổ/phơi nhiễm mà SAP chưa gọi tên — thiết kế không có mô
    # hình đa biến ghi §5 «không áp dụng» nên dòng «Biến độc lập đưa vào» không nhắc nó, dù §4 vẫn trình bày theo nhóm
    # — cùng điều kiện của MT-09: chưa có tên biến lẫn khái niệm của nó trong SAP
    from ma_tran_muc_tieu_bien import bo_dau  # noqa: PLC0415

    cau_truc += [f"biến nhóm phân bổ/phơi nhiễm `{b}` ({khai.get(b) or b})" for b in khung.get("bien_phoi_nhiem") or []
                 if _chua_nhac(b) and not (khai.get(b) and bo_dau(khai[b]) in bo_dau(sap))]
    m4 = re.search(r"^### §4[^\n]*\n", sap, re.M)
    if cau_truc and m4:
        tb = re.compile(r"^- \*\*Trình bày:\*\*", re.M).search(sap, m4.end())
        if tb:
            sap = (sap[:tb.start()] + f"- **Biến cấu trúc của phân tích:** {'; '.join(cau_truc)} *(từ ma trận mục "
                   "tiêu–biến)*  \n" + sap[tb.start():])
    mo_ta = [f"`{b}` ({khai.get(b) or b})" for b in (khung.get("bien_mo_ta") or []) if _chua_nhac(b)]
    m3 = re.search(r"^### §3[^\n]*\n", sap, re.M)
    if mo_ta and m3:
        m4 = re.compile(r"^### §4", re.M).search(sap, m3.end())
        if m4:
            cuoi = sap[:m4.start()].rstrip("\n")
            sap = (cuoi + f"\n- **Biến mô tả đặc điểm mẫu:** {', '.join(mo_ta)} *(từ ma trận mục tiêu–biến)*  \n\n"
                   + sap[m4.start():])
    return _them_bien_ton_hai(sap, khung, _chua_nhac)


def _them_bien_ton_hai(sap: str, khung, chua_nhac) -> str:
    """Biến TỔN HẠI của ma trận (vai «ton_hai», 05/12/2026) gọi đúng tên ở SAP §15 — ngay dưới tiêu đề mục, trước các
    dòng định nghĩa/cách phân tích tổn hại — để thống kê viên tóm tắt THEO NHÓM (CONSORT 2025 mục 27). Không bao giờ
    vào «Biến mô tả đặc điểm mẫu» §3: biến cố xảy ra sau phân bổ không phải đặc điểm nền (CONSORT 2025 mục 25). SAP
    không có §15 (thiết kế không can thiệp) ⇒ ghi riêng cuối §3, nói rõ không thuộc bảng đặc điểm mẫu."""
    khai = khung.get("khai_niem") or {}
    # mục §15 đã là tổn hại ⇒ bỏ đuôi «(tổn hại)» của khái niệm (tránh «(biến cố bất lợi (tổn hại))»)
    ten = {b: re.sub(r"\s*\(tổn hại\)\s*$", "", str(khai.get(b) or b)) for b in khung.get("bien_ton_hai") or []}
    th = [f"`{b}` ({t})" for b, t in ten.items() if chua_nhac(b)]
    if not th:
        return sap
    m15 = re.search(r"^### §15[^\n]*\n\n?", sap, re.M)
    if m15:
        return (sap[:m15.end()] + f"- **Biến tổn hại theo dõi:** {', '.join(th)} *(từ ma trận mục tiêu–biến; tóm tắt "
                "theo nhóm, không đưa vào Bảng 1 đặc điểm nền)*  \n" + sap[m15.end():])
    m3 = re.search(r"^### §3[^\n]*\n", sap, re.M)
    m4 = re.compile(r"^### §4", re.M).search(sap, m3.end()) if m3 else None
    if not m4:
        return sap
    cuoi = sap[:m4.start()].rstrip("\n")
    return (cuoi + f"\n- **Biến tổn hại (báo riêng, không thuộc đặc điểm mẫu):** {', '.join(th)} *(từ ma trận "
            "mục tiêu–biến)*  \n\n" + sap[m4.start():])


def _quan_the_phan_tich_bien_the(meta) -> str:
    """Câu «Quần thể phân tích CHÍNH» riêng của biến thể thiết kế (`sap_g4.quan_the_phan_tich`); không có ⇒ ""."""
    try:
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    except Exception:  # noqa: BLE001 — thiếu mô-đun ⇒ khuôn của mã chuỗi
        return ""
    v = BTTK.sap_g4(meta, "quan_the_phan_tich")
    return str(v).strip() if v else ""


def _khung_sap(out, meta):
    """Khung đề tài cho SAP: G1/G0 đã chốt (khung_de_tai) + ma trận mục tiêu–biến ĐẠT (ma_tran_muc_tieu_bien)."""
    try:
        import khung_de_tai as KD  # noqa: PLC0415
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415
    except Exception:  # noqa: BLE001 — thiếu mô-đun ⇒ SAP giữ ô [CẦN …] như cũ
        return None
    meta = meta if isinstance(meta, dict) else {}
    g1 = (meta.get("gate_params") or {}).get("G1") or {}
    vt = MT.vai_tro_bien(Path(out), Path(out).name) or {}
    dong_mt = (MT.doc_ma_tran(Path(out))[0] or []) if vt else []
    khai = {r.get("bien"): r.get("khai_niem") for r in dong_mt}
    phan_tich = [*vt.get("phoi_nhiem", []), *vt.get("yeu_to", []), *vt.get("hiep_bien", [])]
    return {
        "tieu_chi_nhan": KD.danh_sach(g1.get("inclusion_criteria")),
        "tieu_chi_loai": KD.danh_sach(g1.get("exclusion_criteria")),
        "ket_cuc": KD.ket_cuc_chinh(meta), "ket_cuc_bien": vt.get("ket_cuc"),
        "ket_cuc_phu": KD.danh_sach(KD.gia_tri(meta, "secondary_outcomes")[0]),
        "phu_da_khai": isinstance(g1.get("secondary_outcomes"), list),
        # 23/12/2026: mỗi kết cục phụ ↔ biến và cách phân tích (chỉ khi có ma trận mục tiêu–biến ĐẠT)
        "ket_cuc_phu_ma_tran": MT.doi_chieu_ket_cuc_phu(dong_mt, meta) if dong_mt else [],
        "bien_the_thiet_ke": g1.get("bien_the_thiet_ke"),
        # 23/11/2026: danh sách G1 ĐÃ CHỐT nguyên dạng (định tính quyết câu hỏi/chủ đề phụ theo G1, không lùi về G0)
        "ket_cuc_phu_g1": g1.get("secondary_outcomes") if isinstance(g1.get("secondary_outcomes"), list) else None,
        "ngung_mot_nguoi": g1.get("stopping_rescue_rules"),
        # 30/12/2026: định nghĩa tổn hại Hội đồng đã nhận ở kế hoạch an toàn G2 ⇒ SAP chép nguyên, không hỏi lại
        "dinh_nghia_ton_hai_g2": DHS.dinh_nghia_an_toan_g2(Path(out), Path(out).name),
        "quan_the_phan_tich_bien_the": _quan_the_phan_tich_bien_the(meta),
        "cau_itt": BT.cau_itt(meta),
        "itt_tu_estimand": bool(re.search(r"treatment[\s-]*policy", str(
            ((g1.get("estimand") or {}) if isinstance(g1.get("estimand"), dict) else {}).get(
                "intercurrent_events_strategy") or ""), re.I)),
        "bien_phan_tich": [f"`{b}` ({khai.get(b) or b})" for b in phan_tich],
        # 24/12/2026: kết cục thời gian đến biến cố ⇒ mô hình gán nhận CHỈ BÁO BIẾN CỐ (kèm nguy cơ tích luỹ ở dòng
        # `DONG_MI_SONG_CON`), không nhận thời gian thô
        "bien_imputation": _bien_gan(vt, phan_tich, {r.get("bien"): r.get("kieu") for r in dong_mt},
                                     _bien_gioi(Path(out))),
        "bien_lien_tuc_mo_hinh": [r.get("bien") for r in dong_mt if r.get("vai_tro") in ("hiep_bien", "yeu_to")
                                  and str(r.get("kieu") or "").strip() == "lien_tuc"],
        "khai_niem": khai,
        "bien_cau_truc": {k: vt.get(k) for k, _ in _NHAN_VAI_TRO_CAU_TRUC},
        "bien_mo_ta": list(vt.get("mo_ta") or []),
        "bien_phoi_nhiem": list(vt.get("phoi_nhiem") or []),
        # 05/12/2026: biến tổn hại (vai «ton_hai») ⇒ SAP §15, không vào §3/Bảng 1
        "bien_ton_hai": list(vt.get("ton_hai") or []),
        "dinh_nghia_thay_the": _DTT_tu_ma_tran(dong_mt),
        # 05/12/2026: ma trận ĐẠT có mặt ⇒ §9 nói rõ «không có» khi ma trận không khai định nghĩa thay thế nào
        "co_ma_tran_g3": bool(dong_mt),
        "tuan_thu_de_cuong": _DTT_tuan_thu(dong_mt),
        # 16/11/2026 (giả lập trọn vòng — định tính): G1 đã chốt cách tiếp cận, tiêu chí bão hoà và chiến lược chọn mẫu
        # ⇒ SAP định tính không hỏi lại
        "tiep_can": g1.get("qualitative_approach"), "bao_hoa": g1.get("saturation_criterion"),
        "chon_mau": g1.get("recruitment_strategy") if str(g1.get("recruitment_strategy") or "").strip() else None,
        # 23/11/2026: kiểu ghép nhóm chứng của đề tài bệnh–chứng ⇒ họ mô hình §4 (logistic có/không điều kiện)
        "kieu_ghep": KD.kieu_ghep_benh_chung(g1)[0],
    }


def _bien_gioi(out: Path) -> str:
    """Tên biến giới tính của bộ biến; không có ⇒ "". Phân tích theo giới là phân nhóm thường gặp nhất (SAGER 2016) mà ma
    trận nhiều khi không giao vai, nên mô hình gán thiếu biến đó."""
    import csv  # noqa: PLC0415

    for ten in (f"G5_REDCap_dictionary_{out.name}.csv", "_bo-bien-rieng.csv"):
        try:
            with (out / ten).open(encoding="utf-8-sig", newline="") as fh:
                for r in csv.DictReader(fh):
                    if re.match(r"giới(?: tính)?\s*(?:$|[(:,;])", str(r.get("Field Label") or "").strip(), re.I):
                        return str(r.get("Variable / Field Name") or "").strip()
        except (OSError, UnicodeDecodeError, csv.Error):
            continue
    return ""


def _bien_gan(vt, phan_tich, kieu, gioi: str = "") -> list:
    """Biến của mô hình gán đa trị: kết cục, mọi biến của mô hình phân tích và biến phân nhóm (thiếu biến phân nhóm thì
    ước lượng theo nhóm nhỏ bị kéo về nhau). 30/12/2026: đề tài mô tả không có hiệp biến nên danh sách chỉ còn chính kết
    cục, không có gì để dự đoán giá trị thiếu ⇒ thêm biến mô tả của mẫu làm biến phụ trợ."""
    kc = (vt.get("ket_cuc") if vt.get("ket_cuc_kieu") != "thoi_gian_den_su_kien"
          else vt.get("su_kien") or vt.get("ket_cuc"))
    ra = [kc, *phan_tich, *(vt.get("phan_tang") or [])]
    if len([b for b in ra if b]) <= 1:
        ra += [b for b in vt.get("mo_ta") or [] if str(kieu.get(b) or "").strip() not in ("van_ban", "ngay")]
    if kc and vt.get("ket_cuc_kieu") != "thoi_gian_den_su_kien" and not vt.get("bo_ghep"):
        ra.append(gioi)  # ghép cặp và sống còn: mô hình gán có cấu trúc riêng, để người thêm
    return list(dict.fromkeys(b for b in ra if b))


def _DTT_tu_ma_tran(dong_mt):  # noqa: N802 — tên gắn với mô-đun dinh_nghia_thay_the
    import dinh_nghia_thay_the as DTT  # noqa: PLC0415

    return DTT.tu_dong_ma_tran(dong_mt)


def _DTT_tuan_thu(dong_mt):  # noqa: N802
    import dinh_nghia_thay_the as DTT  # noqa: PLC0415

    return DTT.tuan_thu_tu_dong_ma_tran(dong_mt)


def _ket_cuc_chinh_da_chot(meta):
    """Kết cục chính đã chốt — G1 (ghim có cấu trúc {name,…}) rồi G0; CÙNG cách G4-AUTO-11 đọc để đối chiếu §2."""
    gp = (meta.get("gate_params") or {}) if isinstance(meta, dict) else {}
    for cong in ("G1", "G0"):
        v = (gp.get(cong) or {}).get("primary_outcome") if isinstance(gp.get(cong), dict) else None
        if isinstance(v, dict):
            v = v.get("name") or v.get("text")
        if str(v or "").strip():
            return str(v).strip()
    return None


def write_docx(artifact, path) -> bool:
    """Xuất Word của A5 (SAP) qua CỬA RA WORD CHUNG.

    06/12/2026 — thay bộ dựng riêng của cổng (in nguyên «>», «**», «`», «[x]», bảng Markdown thành chữ, đề mục không
    mang cấp ⇒ Mục lục/ngăn Điều hướng trống) — nguyên nhân gốc Word artifact chưa đạt chuẩn trình bày; mọi cổng nay
    ra Word qua MỘT đường `xuat_docx_chuan.xuat_word`."""
    try:
        import xuat_docx_chuan as XDC  # noqa: PLC0415

        XDC.xuat_word(artifact, Path(path))
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠ Lỗi xuất DOCX: {e}")
        return False

def _sap_hien_hanh_da_ky(study: str, md: Path) -> bool:
    """Sổ phê duyệt có chữ ký G4 HỢP LỆ (xác minh được) cho đúng từng byte SAP hiện hành không.

    Chỉ dùng chiều xác minh được (GC.ledger_approved) — KHÔNG dùng so_cai_co_duyet_trung_noi_dung (chiều bảo toàn khi
    máy thiếu khoá), vì kết quả ở đây quyết định có chấm lại để ghi `g4_lock_date` hay không."""
    try:
        return bool(md.exists() and GC.ledger_approved("G4", study, md, repo_root=BASE))
    except (OSError, ValueError, json.JSONDecodeError):
        return False


def _cham_lai_chat_luong_sau_ghi(study: str, out: Path) -> None:
    """Chạy CÙNG đường ghi của tools/g4_quality_gate.py (và của approve_gate.py sau khi ký) lên checkpoint vừa ghi.

    VÁ 22/11/2026 (làm mới chuỗi G2–G5 của C1a, PR #423): checkpoint do main() dựng lại từ đầu có `g4_lock_date: None`
    và không có khối `quality_gate`/`quality_contract_version`. Chạy lại G4 (không --regenerate) trên đề tài mà SAP ĐÃ
    KÝ (SAP 1.5, STATISTICIAN ký 19/11) giữ đúng SAP từng byte, chữ ký vẫn hiệu lực (evidence_hash băm nguyên byte SAP),
    nhưng checkpoint lưu thành «SAP chưa khoá» ⇒ G7, đề cương thống nhất và real_world_signals (nhánh không có thư mục
    để chấm sống) đọc sai; phiên đó phải chạy tay g4_quality_gate.py --study để ghi lại.

    Hàm này KHÔNG tự bật cờ: `g4_lock_date` chỉ được ghi khi bộ chấm báo PASS_G4_SAP_LOCKED VÀ sổ phê duyệt có chữ ký
    hợp lệ cho đúng SAP hiện hành — lấy từ dấu thời gian sổ (g4_quality_gate.refresh_checkpoint). SAP sửa sau khi ký ⇒
    chữ ký không còn khớp ⇒ không khoá, `g4_lock_date` giữ None. Lỗi ở bước chấm không đổi mã thoát của run_g4_auto
    (checkpoint vừa ghi vẫn đúng như trước bản vá) nhưng in rõ lệnh chạy tay."""
    try:
        bao_cao = G4Q.evaluate_study(study, out, repo_root=BASE, write=True)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"  ⚠ Chưa chấm lại được hợp đồng chất lượng G4 lên checkpoint vừa ghi: {exc}")
        print(f"     Chạy tay: python3 tools/g4_quality_gate.py --study {study}")
        return
    try:
        ngay_khoa = (json.loads((out / "G4_checkpoint.json").read_text(encoding="utf-8")) or {}).get("g4_lock_date")
    except (OSError, ValueError):
        ngay_khoa = None
    print(f"  ↻ Chấm lại hợp đồng chất lượng G4 (cùng đường ghi g4_quality_gate.py): {bao_cao.get('status')}"
          f" — g4_lock_date={ngay_khoa or 'chưa khoá'}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study", required=True)
    # THÊM 2026-09-01 (kiểm toàn diện): cờ ghi đè CÓ CHỦ ĐÍCH cho rào chống
    # đè SAP đã biên tập (xem khối rào trước md.write_text bên dưới).
    # 14/11/2026 (K6): thêm bí danh CHUNG «--regenerate» (G2 nhận cùng tên) và «--regenerate-artifact» (tên của G2) —
    # giữ nguyên cờ cũ --regenerate-sap.
    parser.add_argument("--regenerate-sap", "--regenerate", "--regenerate-artifact", dest="regenerate_sap",
                        action="store_true",
                        help="Ép sinh lại SAP từ template dù bản đang có đã được sửa tay "
                             "(bản cũ vẫn được sao lưu .bak-* trước khi đè). Bí danh chung với G2: --regenerate")
    args = parser.parse_args()
    GC.ensure_utf8_stdout()
    study = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))
    out = BASE / "exports" / study
    import so_khoa as SK  # noqa: PLC0415 — chặn ghi đè cổng đang KHOÁ (sổ khoá; CAPA-20261202-01)
    SK.dung_neu_cong_khoa(out, "G4")
    import cua_vao_cong as CV  # noqa: PLC0415 — cửa vào chung G0–G10 (06/12/2026): đầu vào sai hợp đồng ⇒ dừng TRƯỚC mọi bước ghi
    CV.chan_neu_loi(out, "G4")
    out.mkdir(parents=True, exist_ok=True)
    run_date = datetime.now().strftime("%Y-%m-%d")

    print(f"📋 G4 — SAP Lock: {study}")
    # SỬA LỖI NGHIÊM TRỌNG: trước đây G4 KHÔNG đọc G0 checkpoint, và đọc SAI
    # đường dẫn key của G1 — G1 lưu topic ở G0 (không có trong G1), còn
    # design_code/design_primary/reporting_standard lưu LỒNG trong G1's
    # "design": {...}, không phải top-level. Mọi lần .get("topic"/"design_code"
    # /"design_primary"/"reporting_standard", default) trước đây LUÔN miss
    # (key không tồn tại ở vị trí được tìm) nên LUÔN âm thầm rơi về default
    # ("cohort", tên mã đề tài thay vì câu hỏi nghiên cứu thật) — bất kể G1
    # thực sự xác định thiết kế gì. Bug này bị che giấu suốt phiên vì mọi ca
    # test đều tình cờ là cohort. Sửa: nạp thêm G0, đọc đúng đường dẫn G1.design.*
    g0 = load_cp(out / "G0_checkpoint.json")
    g1 = load_cp(out / "G1_checkpoint.json")
    g3 = load_cp(out / "G3_checkpoint.json")
    g1_design = g1.get("design") or {}
    topic = (g0.get("topic") or None) or study
    # VÁ 2026-07-27: dùng bộ giải quyết DÙNG CHUNG. Trước đây cổng này chỉ đọc
    # G1_checkpoint rồi mặc định "cohort", nên `--design` bác sĩ truyền TƯỜNG MINH ở
    # G2 bị NUỐT — chuẩn báo cáo/công thức cỡ mẫu chọn sai mà không cảnh báo.
    # Xem gate_contract.resolve_design_code().
    design_code, _design_warn = GC.resolve_design_code(out)
    if _design_warn:
        print(_design_warn)
    # VÁ 04/10/2026 (soát từng cổng, CHUNG-F): mặc định im lặng «Cohort tiến cứu»/«STROBE 2007» từng in vào SAP của MỌI
    # thiết kế khi G1 thiếu khoá — một RCT tự khai là cohort. Nay chuẩn báo cáo lấy theo thiết kế đã giải quyết; mô tả
    # thiết kế vắng ⇒ ô [CẦN].
    design_primary = g1_design.get("primary") or f"{design_code} — [CẦN mô tả thiết kế từ G1]"
    reporting_std = g1_design.get("reporting_standard") or S.reporting_standards_for(design_code).get("primary")
    # SỬA: n_adjusted có thể là string nếu checkpoint bị ghi/sửa bởi nguồn
    # khác (vd tay sửa JSON) — "n_adjusted <= 0" crash TypeError khi so sánh
    # str với int. Ép kiểu an toàn, giá trị không hợp lệ → coi như 0 (sẽ bị
    # hard-stop chặn ngay dưới, không lan truyền số rác).
    try:
        n_adjusted = int(g3.get("n_adjusted") or 0)
    except (TypeError, ValueError):
        n_adjusted = 0
    # THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG, xác nhận thực nghiệm
    # G3→G4 thật): với sr_ma/prediction/qualitative, n_adjusted (kết quả
    # công thức power/effect size) LUÔN 0 CÓ CHỦ ĐÍCH — N thật (nếu bác sĩ đã
    # tự tính NGOÀI hệ thống bằng RIS/pmsampsize/bão hòa dữ liệu) nằm ở
    # `confirmed_n` (G3 ghi vào checkpoint khi chạy `--confirmed-n`). Dùng
    # confirmed_n làm N hiệu lực cho 3 thiết kế này — KHÔNG đổi hành vi cho
    # thiết kế khác (rct/cohort/... vẫn chỉ dùng n_adjusted như cũ).
    try:
        confirmed_n = int(g3.get("confirmed_n")) if g3.get("confirmed_n") is not None else None
    except (TypeError, ValueError):
        confirmed_n = None
    # SỬA 2026-07-31 (đề tài THẬT đầu tiên đi qua G4 — hài lòng người bệnh C1a):
    # trước đây confirmed_n CHỈ được dùng cho sr_ma/prediction/qualitative, còn
    # mọi thiết kế khác luôn lấy n_adjusted. Nhưng trường hợp "chủ nhiệm/Hội đồng
    # chốt N LỚN HƠN N tối thiểu" là rất phổ biến (khả năng thu thập, yêu cầu
    # hành chính, biên an toàn cho outcome lệch phân bố). Khi đó SAP — tài liệu
    # ĐƯỢC KÝ VÀ KHÓA — ghi N tối thiểu thay vì N thật sẽ thu, nên phân tích sau
    # này trên N thật sẽ lệch khỏi chính SAP đã khóa. Với C1a: SAP ghi N=453
    # trong khi đề cương và Hội đồng chốt n=1000.
    # N hiệu lực nay là confirmed_n cho MỌI thiết kế; n_adjusted vẫn được in kèm
    # để không mất thông tin "N tối thiểu theo thống kê".
    n_statistical_min = n_adjusted
    if confirmed_n:
        n_adjusted = confirmed_n
    # VÁ 04/10/2026 (soát từng cổng, CHUNG-F/G4-06): «alpha or 0.05», «power or 0.80», «effect_type or "HR"» là giá trị
    # mặc định IM LẶNG trong văn bản sẽ KÝ. G3 (từ 04/10) luôn ghi alpha/power kèm nguồn; vắng ⇒ SAP in [CẦN từ G3].
    alpha = g3.get("alpha")
    power = g3.get("power")
    effect_val = g3.get("effect_val")
    effect_type = g3.get("effect_type")
    sd = g3.get("sd")  # THÊM 2026-07-06: SD kết cục liên tục (effect_type=MD), từng bị rớt khi truyền G3→G4
    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 18, phát hiện HIGH):
    # hypothesis_type/margin bị RỚT khi truyền G3→G4 — cùng lớp lỗi với SD
    # ở trên (2026-07-06), nay áp cùng cách vá.
    hypothesis_type = g3.get("hypothesis_type") or "superiority"
    margin = g3.get("margin")

    # SỬA: trước đây N=0 (G3 chưa chạy/chưa tính được) vẫn cho SAP hoàn tất
    # với guardrail PASS im lặng — một SAP không có cỡ mẫu là vô nghĩa để
    # khóa. Nay hard-stop, không ghi artifact/checkpoint nào khi thiếu N thật.
    # 11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): biến thể mà sổ biến thể khai KHÔNG có cỡ mẫu (không gộp hiệu
    # ứng — `bien_the_thiet_ke.ly_do_khong_co_mau`) thì N=0 là CHỦ ĐÍCH, không phải thiếu đầu vào: SAP in lý do thay vì
    # DỪNG. Chỉ áp cho thiết kế không dùng power (N_NOT_APPLICABLE_DESIGNS); G3 chấm sống vẫn phải PASS ở dưới.
    _ly_do_kcm = (BT.ly_do_khong_co_mau(GC.load_study_meta(out)) if design_code in N_NOT_APPLICABLE_DESIGNS
                  else None)
    if not g3 or (n_adjusted <= 0 and not _ly_do_kcm):
        # HỢP ĐỒNG DỪNG: trước đây exit 1 KHÔNG ghi checkpoint → pipeline nhầm là
        # CRASH, báo "❌ failed" trống, không remediation. Nay GHI checkpoint
        # BLOCKED + needs_input trỏ NGƯỢC về G3 (cổng chặn thật là G3 thiếu effect
        # size), rồi exit 2 (blocked, KHÔNG phải lỗi). G4 vẫn TỪ CHỐI sinh SAP
        # Final rỗng — chỉ khác ở chỗ DỪNG có thể hành động ngay.
        print(f"🚧 G4 DỪNG: Chưa có cỡ mẫu hợp lệ từ G3 (n_adjusted={n_adjusted}).")
        need = GC.needs_input(
            GC.REASON_MISSING_SAMPLE_SIZE,
            "G4 (khóa SAP) chưa thể sinh SAP Final vì G3 chưa cho cỡ mẫu hợp lệ "
            f"(N={n_adjusted}). Cổng chặn thật là G3 — cần effect size để tính N.",
            f'python tools/run_g3_auto.py --study {study} --effect-size <giá_trị> '
            '--effect-type <HR|OR|RR|ARR%|AUC>',
            must_not_fabricate=["n_adjusted", "effect_size", "PMID"],
            study_meta_patch={"gate_params": {"G3": {
                "effect_size": "<CẦN BÁC SĨ CẤP — kèm PMID/DOI hoặc MCID>",
                "effect_type": "<HR|OR|RR|ARR%|AUC>"}}},
        )
        cp = {
            "gate": "G4", "study": study, "run_date": run_date,
            "g4_status": "BLOCKED — CHỜ CỠ MẪU TỪ G3",
            "g4_sap_version": None, "g4_lock_date": None,
            "n_from_g3": n_adjusted,
            "guardrail": GC.BLOCKED_GUARDRAIL_STR,
            "core_value": GC.core_value("n_from_g3", n_adjusted, is_empty=True),
            "needs_input": need,
            "pending_doctor_actions": [
                "Cấp effect size cho G3 (PMID/DOI hoặc MCID) rồi chạy lại G3 → G4",
            ],
        }
        (out / "G4_checkpoint.json").write_text(
            json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print(f"   → {GC.blocked_detail(cp)}")
        print("   💾 Đã ghi G4_checkpoint.json (BLOCKED) để pipeline đọc remediation.")
        raise SystemExit(GC.EXIT_BLOCKED)

    # VÁ 04/10/2026 (soát từng cổng, G4-04 ≡ G3-05): run_g3_auto ghi G3_checkpoint (kèm N) TRƯỚC khi chấm rồi mới thoát
    # mã 3 khi BLOCKED ⇒ G4 từng sinh (và cho ký) SAP khoá một N mà chính G3 đánh giá là sai. Nay CHẤM SỐNG G3: bị chặn
    # ⇒ TỪ CHỐI sinh SAP, ghi checkpoint DỪNG trỏ về G3; chưa chốt ⇒ vẫn sinh bản DỰ THẢO để soạn song song nhưng nói rõ
    # G4 không ký được tới khi G3 = PASS_G3_CONFIRMED (g4_quality_gate G4-AUTO-12).
    g3_song = CS.trang_thai_song("G3", study, out, repo_root=BASE)
    if g3_song.get("muc") == "BLOCKED":
        _bc3 = g3_song.get("bao_cao") if isinstance(g3_song.get("bao_cao"), dict) else {}
        _chan3 = [str(r.get("id")) for r in _bc3.get("automatic_criteria") or []
                  if isinstance(r, dict) and r.get("status") == "BLOCK"]
        print(f"🚧 G4 DỪNG: G3 chấm sống = BLOCKED ({', '.join(_chan3) or g3_song.get('ly_do')}) — không khoá SAP "
              "trên cỡ mẫu bị chặn.")
        need = GC.needs_input(
            GC.REASON_MISSING_SAMPLE_SIZE,
            "G4 (khóa SAP) không sinh SAP vì G3 (cỡ mẫu) đang BỊ CHẶN khi chấm sống — N trong G3_checkpoint chưa hợp "
            "lệ. Xử lý các mục BLOCK của G3 trước.",
            f"python3 tools/g3_quality_gate.py --study {study}",
            must_not_fabricate=["n_adjusted", "effect_size", "PMID"],
        )
        cp = {
            "gate": "G4", "study": study, "run_date": run_date,
            "g4_status": "BLOCKED — G3 BỊ CHẶN KHI CHẤM SỐNG",
            "g4_sap_version": None, "g4_lock_date": None,
            "n_from_g3": n_adjusted, "design_code": design_code,
            "g3_trang_thai_luc_sinh": g3_song.get("status"),
            "guardrail": GC.BLOCKED_GUARDRAIL_STR,
            "core_value": GC.core_value("n_from_g3", n_adjusted, is_empty=True),
            "needs_input": need,
            "pending_doctor_actions": ["Xử lý mục BLOCK của G3 (g3_quality_gate.py) rồi chạy lại G3 → G4"],
        }
        (out / "G4_checkpoint.json").write_text(
            json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print("   💾 Đã ghi G4_checkpoint.json (BLOCKED) — remediation trỏ về G3.")
        raise SystemExit(GC.EXIT_BLOCKED)
    if g3_song.get("muc") != "PASS":
        print(f"  ⚠ G3 chấm sống = {g3_song.get('status')} — SAP sinh ra là DỰ THẢO để soạn song song; G4 KHÔNG ký "
              "được tới khi G3 = PASS_G3_CONFIRMED (thống kê viên/PI xác nhận tham số cỡ mẫu).")

    print(f"  → Topic: {topic[:60]}")
    print(f"  → Design: {design_code} | N={n_adjusted}")

    meta_cp = GC.load_study_meta(out)
    g3_meta = ((meta_cp.get("gate_params") or {}).get("G3") or {}) if isinstance(meta_cp, dict) else {}
    artifact = generate(study, topic, design_code, design_primary, reporting_std,
                        n_adjusted, alpha, power, effect_val, effect_type, run_date, sd,
                        hypothesis_type=hypothesis_type, margin=margin,
                        n_statistical_min=n_statistical_min,
                        g3=g3, estimand=S.dac_ta_thiet_ke(out).get("estimand"),
                        giai_trinh_thieu_luc=g3_meta.get("underpowered_acceptance_justification"),
                        ket_cuc_chinh_da_chot=_ket_cuc_chinh_da_chot(meta_cp),
                        khung=_khung_sap(out, meta_cp),
                        muc_tieu=(((meta_cp.get("gate_params") or {}).get("G1") or {}).get("objectives")
                                  if isinstance(meta_cp, dict) else None),
                        kinh_te=(((meta_cp.get("gate_params") or {}).get("G1") or {}).get("economic_evaluation")
                                 if isinstance(meta_cp, dict) else None),
                        hon_hop=meta_cp if isinstance(meta_cp, dict) else None,
                        pls_sem=PLS.khoi_g1(meta_cp if isinstance(meta_cp, dict) else None),
                        gia_thuyet_phu=(((meta_cp.get("gate_params") or {}).get("G0") or {}).get("hypothesis_secondary")
                                        if isinstance(meta_cp, dict) else None))
    md = out / f"G4_A5_SAP_FINAL_{study}.md"
    # SAP là tài liệu bác sĩ/thống kê viên ĐỌC RỒI KÝ, nên chuẩn hoá văn phong
    # trước khi ghi. keep_box=True: khung của SAP LOCK CERTIFICATE đóng vai con
    # dấu, giữ nguyên có chủ đích (tools/vn_prose_style.py).
    artifact = _VNSTYLE.clean_generated_prose(artifact, keep_box=True)
    # ★ RÀO CHỐNG ĐÈ MẤT SAP ĐÃ BIÊN TẬP (kiểm toàn diện 01/09/2026): trước
    # bản vá này md.write_text() đè VÔ ĐIỀU KIỆN — không sao lưu, không rào.
    # Ca thật suýt xảy ra: SAP v1.1 của C1a (12 mục đồng bộ từ đề cương đã
    # duyệt, 12/13 tiêu chí G4 PASS) sẽ bị thay bằng template [CẦN] trống nếu
    # ai chạy lại G4 — kể cả chỉ để xoá cảnh báo freshness của run_pipeline.
    # Luật nội dung 21/08 (họ BH71): bản đích ĐẦY ĐỦ HƠN bản máy sắp sinh
    # (ÍT nhãn [CẦN hơn) → TỪ CHỐI đè; chỉ người thật quyết bằng
    # --regenerate-sap (vẫn sao lưu .bak-* trước). SAP cũ KÉM đầy đủ hơn →
    # đè như cũ nhưng nay LUÔN có .bak-* (cùng khuôn G0 đã làm từ 28/07).
    # SỬA 11/10/2026 (G10 trước dữ liệu trên C1a): nhánh từ chối cũ thoát NGAY, trước khi ghi checkpoint ⇒ SAP đã biên
    # tập (luôn có ở đề tài thật) làm G4_checkpoint.json không bao giờ làm tươi được ⇒ pipeline_freshness xếp G4 «cũ
    # hơn thượng nguồn» vĩnh viễn ⇒ G10-AUTO-03 CHẶN mọi gói G10 (kể cả gói trình Hội đồng). Nay vẫn GIỮ NGUYÊN SAP
    # từng byte và vẫn thoát mã 2, nhưng chấm guardrail trên CHÍNH bản đã biên tập và ghi lại checkpoint theo thượng
    # nguồn hiện hành. Nội dung lệch thượng nguồn vẫn bị bắt bằng phép chấm SỐNG (G4-AUTO-03 §12 ↔ G3, G10-AUTO-11).
    # SỬA 14/11/2026 (K6, giả lập đề tài RCT): phép ĐẾM nhãn coi SAP máy sinh cho thiết kế CŨ (chưa ai sửa) là «đã biên
    # tập» chỉ vì SAP RCT có thêm §13–§15 ⇒ giữ SAP cắt ngang sau khi PI đổi sang RCT. Nay nhận biết «đã sửa tay» bằng DẤU
    # SHA-256 của bản máy ghi lần trước (tools/dau_may_sinh.py): khớp ⇒ sinh lại; lệch ⇒ giữ; chưa có dấu (SAP cũ, vd
    # C1a) ⇒ luật đếm cũ, hành vi cũ nguyên vẹn.
    giu_ban_bien_tap = False
    quyet_dinh_de: dict = {}
    dau_vao_sinh = {"design_code": design_code, "n": n_adjusted or None}
    if md.exists():
        ban_cu = md.read_text(encoding="utf-8")
        bak = md.with_name(md.name + f".bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        bak.write_text(ban_cu, encoding="utf-8", newline="\n")
        print(f"  → Sao lưu SAP hiện có: {bak.name}")
        _cp_g4_cu = load_cp(out / "G4_checkpoint.json")
        quyet_dinh_de = DMS.quyet_dinh_ghi_de(
            md, ban_cu, dau_vao_sinh,
            ep_sinh_lai=bool(getattr(args, "regenerate_sap", False)),
            cu_day_du_hon_theo_luat_cu=ban_cu.count("[CẦN") < artifact.count("[CẦN"),
            chi_tiet_luat_cu=f"{ban_cu.count('[CẦN')} vs {artifact.count('[CẦN')} nhãn [CẦN...]",
            # «Không hạ cấp quyết định đã ký»: chữ ký xác minh được HOẶC (chiều bảo toàn, máy thiếu khoá/niêm phong
            # hỏng) bản ghi APPROVED trùng SHA-256 nội dung hiện tại ⇒ GIỮ (sửa sau thẩm định #248).
            da_ky=lambda: (GC.ledger_approved("G4", study, md, repo_root=BASE)
                           or DMS.so_cai_co_duyet_trung_noi_dung(
                               BASE / "exports" / study / "approval_ledger.json", "G4", md)),
            thiet_ke_cu_checkpoint=(_cp_g4_cu.get("design_code") if isinstance(_cp_g4_cu, dict) else None),
        )
        if quyet_dinh_de["giu"]:
            print(f"⛔ TỪ CHỐI đè SAP: {quyet_dinh_de['ly_do']}.")
            if quyet_dinh_de["doi"]:
                print(f"   ⚠ Đầu vào đã đổi kể từ lần máy sinh: {quyet_dinh_de['mo_ta_doi']} — SAP đã biên tập có thể "
                      "KHÔNG còn khớp thiết kế/cỡ mẫu hiện hành; thống kê viên/PI rà lại hoặc sinh lại có chủ đích.")
            print(f"   Muốn sinh lại từ template CÓ CHỦ ĐÍCH: python3 tools/run_g4_auto.py --study {study} --regenerate "
                  "(bí danh cũ --regenerate-sap; bản cũ vẫn được sao lưu .bak-* ở trên).")
            print("   Chỉ cần bản .docx CHUẨN TRÌNH BÀY từ bản đã biên tập (không sinh lại nội dung):\n"
                  f"     python3 tools/xuat_docx_chuan.py --study {study}")
            print("   ↻ Giữ NGUYÊN SAP đã biên tập; vẫn làm mới G4_checkpoint.json theo thượng nguồn hiện hành.")
            giu_ban_bien_tap = True
            artifact = ban_cu
        elif quyet_dinh_de["ghi_chu"]:
            print(f"  ↻ {quyet_dinh_de['ghi_chu']}.")
    if not giu_ban_bien_tap:
        # 23/11/2026 (hợp đồng SAP máy đọc, bác sĩ duyệt): G4 dựng SAP ⇒ xuất kèm G4_SAP_CONTRACT_<mã>.json và ghi băm
        # hợp đồng vào chứng chỉ khoá (PHẦN 5). Điền xong SAP thì thống kê viên chạy lại `hop_dong_sap.py ghi` (văn bản
        # đổi ⇒ hợp đồng cũ — G4-AUTO-13 chặn ký tới khi làm mới). Bản đã biên tập (giữ nguyên) không bị đụng.
        sap_co_bam, hop_dong = HD.gan_vao_sap(artifact, study, out)
        if sap_co_bam is not None:
            artifact = sap_co_bam
        md.write_text(artifact, encoding="utf-8", newline="\n")
        print(f"  → Lưu: {md} ({len(artifact)//1000}KB)")
        DMS.ghi_dau(md, artifact, dau_vao_sinh, "run_g4_auto.py")
        if sap_co_bam is not None:
            print(f"  → Hợp đồng SAP máy đọc: {HD.luu(out, study, hop_dong).name} (sha256 "
                  f"{hop_dong['sha256_hop_dong'][:16]}…, băm trong chứng chỉ khoá)")

    print("🛡️  Kiểm guardrail...")
    errors, warnings = guardrail(artifact)
    for w in warnings:
        print(f"  {w}")
    for e in errors:
        print(f"  {e}")
    status = "✅ PASS" if not errors else f"⚠ {len(errors)} LỖI"
    print(f"  → Guardrail: {status}")

    docx = out / f"G4_A5_SAP_FINAL_{study}.docx"
    if not giu_ban_bien_tap:  # bản đã biên tập: .docx chuẩn do xuat_docx_chuan.py dựng — không đè bằng khuôn máy
        write_docx(artifact, docx)
        print(f"  → DOCX: {docx}")

    muc_bat_buoc = chuoi_muc_bat_buoc(design_code)
    cp = {
        "gate": "G4", "study": study, "run_date": run_date,
        "g4_status": "PENDING — CHỜ BÁC SĨ KÝ SAP",
        "g4_sap_version": "1.0", "g4_lock_date": None,
        "n_from_g3": n_adjusted, "alpha": alpha, "power": power,
        "design_code": design_code, "reporting_standard": reporting_std,
        "loai_muc_12": G4Q.loai_muc_12(design_code, g3),
        "g3_trang_thai_luc_sinh": g3_song.get("status"),
        "guardrail": status,
        # VÁ 04/10/2026 (soát từng cổng, G4-11): danh sách cũ bỏ sót §1/§4/§6–§9 và dạy «cung cấp ngày ký → ghi
        # G4_STATUS=LOCKED» — trái cơ chế thật (approve_gate + sổ cái niêm phong + mục bắt buộc + chất lượng READY).
        "pending_doctor_actions": [
            f"Điền mọi ô [CẦN…] ở mục bắt buộc {muc_bat_buoc} và chứng chỉ khoá (Phần 5); không xoá mục bắt buộc",
            f"Điền xong thì chạy python3 tools/hop_dong_sap.py ghi --study {study} (hợp đồng SAP máy đọc + băm vào "
            "chứng chỉ khoá — G6/G7 đọc hợp đồng này)",
            "Xử lý các mục REVIEW/BLOCK của python3 tools/g4_quality_gate.py (G3 phải PASS_G3_CONFIRMED)",
            "Thống kê viên/PI ghi gate_params.G4 (EPV/VIF, cơ chế dữ liệu thiếu, nhóm nhỏ tiền định, reviewed_by_role, "
            "reviewed_at ISO, dau_van_tay_chot theo dấu bộ chấm in)",
            "Thống kê viên/PI TỰ ký: python3 tools/approve_gate.py --gate G4 (agent không ký thay)",
        ],
        "lock_instruction": ("G4 chỉ khoá khi thống kê viên/PI TỰ ký bằng approve_gate.py --gate G4 (sổ cái phê duyệt "
                             "có niêm phong) sau khi g4_quality_gate.py báo READY_FOR_SIGNATURE — hệ thống không tự "
                             "ghi trạng thái khoá"),
    }
    if giu_ban_bien_tap:
        cp["sap_giu_ban_bien_tap"] = True
    if quyet_dinh_de or giu_ban_bien_tap:
        # 14/11/2026 (K6): khối máy-đọc-được — sinh lại hay giữ, vì sao, cờ cần dùng (chỉ để báo, không phải needs_input).
        cp["sinh_lai"] = DMS.khoi_checkpoint(quyet_dinh_de, giu_ban_bien_tap, dau_vao_sinh)
    cp_path = out / "G4_checkpoint.json"
    cp_path.write_text(json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"💾 Lưu: {cp_path}")
    if giu_ban_bien_tap or _sap_hien_hanh_da_ky(study, md):
        _cham_lai_chat_luong_sau_ghi(study, out)
    if giu_ban_bien_tap:
        # Mã 2 giữ nguyên hợp đồng «từ chối đè»: không sinh nội dung mới; guardrail/chất lượng của bản người viết do bộ
        # chấm SỐNG (g4_quality_gate) báo — checkpoint đã ghi đúng kết quả guardrail ở trên.
        print(f"\n🟡 G4: GIỮ SAP ĐÃ BIÊN TẬP, checkpoint đã làm mới — {study} (mã 2: không sinh lại nội dung)")
        print(f"  → Guardrail (trên bản đã biên tập): {status}")
        # 14/11/2026 (K6): 6 dòng CUỐI là LÝ DO + CỜ — run_pipeline lấy đúng 6 dòng cuối làm lời giải thích mã 2 (bản
        # cũ để lọt dòng «R3 ✅ …» của guardrail).
        for dong in DMS.dong_cuoi_giu_ban_bien_tap("G4", study, quyet_dinh_de, "tools/run_g4_auto.py"):
            print(dong)
        raise SystemExit(GC.EXIT_BLOCKED)
    # Vá 2026-07-11 (vòng 9): trước đây banner "HOÀN THÀNH" in vô điều kiện + exit code luôn
    # 0 dù guardrail có lỗi thật (errors không rỗng) — checkpoint ĐÃ ghi đúng "guardrail":
    # status ở trên, nhưng process exit code không phản ánh, nên chạy trực tiếp (không qua
    # run_pipeline.py) sẽ tưởng nhầm là xong. Đối xứng cách G3/G9 đã làm.
    if errors:
        print(f"\n⚠ G4 CÓ {len(errors)} LỖI GUARDRAIL — CHƯA HOÀN THÀNH — {study}")
        print(f"  → Guardrail: {status}")
        raise SystemExit(GC.EXIT_GUARDRAIL_FAIL)
    # ★ SỬA 2026-07-29: banner cũ in "✅ G4 HOÀN THÀNH" ngay dòng dưới dòng
    # "G4 Status: PENDING — CHỜ BÁC SĨ KÝ SAP" — hai câu liền kề tự mâu thuẫn.
    # G4 là CỔNG CỨNG: chỉ thật sự "hoàn thành" sau khi SAP được KÝ (kiểm bằng
    # GC.ledger_approved("G4", ...), do run_g5_auto.py đòi trước khi mở dữ
    # liệu — chốt fail-closed thật nằm ở đó, không phải ở banner này). Rủi ro
    # bị giới hạn (không hạ tầng nào khác tin banner: run_pipeline.py dùng
    # skill_standards.real_world_signals độc lập), nhưng nói đúng vẫn tốt hơn.
    print(f"\n🟡 G4 ĐÃ SINH SAP DỰ THẢO — CHỜ BÁC SĨ/THỐNG KÊ VIÊN KÝ — {study}")
    print(f"  SAP version: 1.0, N (từ G3): {n_adjusted}")
    print("  G4 Status: PENDING — CHỜ BÁC SĨ KÝ SAP")
    print(f"  → Guardrail: {status}")
    print("\n  Sau khi điền đủ [CẦN...] và bác sĩ/thống kê viên đồng ý, ký thật bằng:")
    print(f'     python3 tools/approve_gate.py --study "{study}" --gate G4 \\')
    print(f"       --artifact exports/{study}/G4_A5_SAP_FINAL_{study}.md \\")
    print('       --reviewer-role "METHODS_STATISTICS_REVIEWER" --reviewer-ref "<mã người duyệt>"')

if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    main()
