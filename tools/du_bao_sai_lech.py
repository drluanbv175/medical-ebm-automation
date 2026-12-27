# -*- coding: utf-8 -*-
"""Engine «Dự báo sai lệch» (Bias Prediction) cho từng đề cương quan sát — 08/12/2026.

Vì sao có tệp này
-----------------
Sổ yêu cầu YC-17 (bác sĩ liệt kê «Bias Prediction»). Trước đây hệ có bảng tra sai lệch theo thiết kế, kiểm biện pháp
G1 ↔ SAP (`doi_chieu_sai_lech_sap.py`) và kịch bản E-value sinh SAU phân tích — chưa có phép dự báo cho TỪNG đề tài,
TRƯỚC khi có dữ liệu: sai lệch nào có tín hiệu, chiều ra sao, đã có kế hoạch định lượng độ lớn chưa.

Căn cứ (tra PubMed ngày 08/12/2026)
-----------------------------------
- Higgins JPT, Morgan RL, Rooney AA, et al. A tool to assess risk of bias in non-randomized follow-up studies of
  exposure effects (ROBINS-E). Environ Int. 2024;186:108602. PMID 38555664, doi:10.1016/j.envint.2024.108602 (đọc toàn
  văn PMC11098530). Bảy miền: nhiễu · đo phơi nhiễm · chọn người tham gia · can thiệp sau phơi nhiễm · dữ liệu thiếu ·
  đo kết cục · chọn kết quả báo cáo. Mỗi miền có ba phán định: mức nguy cơ, CHIỀU dự báo, đe doạ kết luận. Với nhiễu,
  phán định tốt nhất có thể vẫn là «thấp, trừ nhiễu không kiểm soát được». Phán định chung mặc định là miền nặng nhất.
- Jurek AM, Greenland S, Maldonado G, Church TR. Proper interpretation of non-differential misclassification effects:
  expectations vs observations. Int J Epidemiol. 2005;34(3):680-7. PMID 15802377, doi:10.1093/ije/dyi060. Phân loại
  sai không khác biệt KHÔNG bảo đảm lệch về phía không ⇒ engine KHÔNG tự suy chiều; chiều chỉ lấy từ lập luận đề cương.
- Lash TL, Fox MP, MacLehose RF, et al. Good practices for quantitative bias analysis. Int J Epidemiol.
  2014;43(6):1969-85. PMID 25080530, doi:10.1093/ije/dyu149. Phân tích sai lệch định lượng (QBA) ước lượng chiều, độ lớn
  và độ bất định — cần tham số sai lệch ⇒ độ lớn KHÔNG dự báo được bằng con số trước dữ liệu; engine chỉ kiểm đề cương
  đã có KẾ HOẠCH định lượng hay chưa.
- VanderWeele TJ, Ding P. Sensitivity analysis in observational research: introducing the E-value. Ann Intern Med.
  2017;167(4):268-74. PMID 28693043, doi:10.7326/M16-2607 — một cách định lượng cho miền nhiễu.

Engine làm gì (và không làm gì)
-------------------------------
- Với mỗi miền ROBINS-E: miền có áp dụng không; TÍN HIỆU nguy cơ suy từ hồ sơ (nguồn dữ liệu, cách chọn mẫu, làm mù,
  SAP đã khoá chưa…); sai lệch PI đã khai ở `G1.bias_controls` thuộc miền đó; CHIỀU đọc từ cột «chieu» của PI; có kế
  hoạch định lượng độ lớn chưa.
- Đầu ra chính: KHOẢNG TRỐNG — miền có tín hiệu mà đề cương chưa khai sai lệch nào. Không có tín hiệu ⇒ «không thấy
  tín hiệu», KHÔNG phải «nguy cơ thấp»: mức nguy cơ là phán định của người (ROBINS-E).
- ROBINS-E viết cho đoàn hệ; engine dùng khung bảy miền cho cả cắt ngang và bệnh–chứng (cắt ngang không có theo dõi ⇒
  miền «can thiệp sau phơi nhiễm» không áp dụng). Thử nghiệm ngẫu nhiên ⇒ KHONG_AP_DUNG (dùng RoB 2).
- Đánh giá hỗ trợ, không phải cổng chặn; không đổi hợp đồng G1/G4. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional

GOC = Path(__file__).resolve().parents[1]
if str(GOC / "tools") not in sys.path:
    sys.path.insert(0, str(GOC / "tools"))

import chat_luong_chon_mau as CL  # noqa: E402  — miền chọn người tham gia dùng CHUNG phán định JBI 2

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

PHIEN_BAN = "2026.1"
THIET_KE_AP_DUNG = ("cross_sectional", "cohort", "case_control")
CO_THEO_DOI = ("cohort",)

# Trạng thái tín hiệu của một miền
CO_TIN_HIEU = "CO_TIN_HIEU"
KHONG_THAY_TIN_HIEU = "KHONG_THAY_TIN_HIEU"   # KHÔNG có nghĩa «nguy cơ thấp»
KHONG_DO_DUOC = "KHONG_DO_DUOC"
KHONG_AP_DUNG = "KHONG_AP_DUNG"

# Chiều dự báo (chỉ đọc từ lập luận của đề cương — Jurek 2005)
PHONG_DAI, THU_NHO, VE_NULL, CHUA_RO, CHUA_DU_BAO = "PHONG_DAI", "THU_NHO", "VE_NULL", "CHUA_RO", "CHUA_DU_BAO"
#: Cụm «về phía giá trị không» — MỘT mẫu cho mọi luật đọc chiều sai lệch (tệp này, bản diễn giải, STROBE mục 19 ở K17
#: và K18, TN-TT-06). 27/12/2026 (hai đề tài diễn tập có kết cục là số đo): bốn luật viết bốn mẫu và không luật nào nhận
#: «kéo hiệu số về phía 0», «kéo tỷ số chênh về phía 1» ⇒ câu nêu đúng chiều bị báo thiếu, bảng dự báo ghi «chưa rõ
#: chiều». Giá trị không của hiệu số là 0, của tỷ số là 1. Số lớn hơn («về phía 10», «về phía 1,5») không phải giá trị
#: không; «kéo dài … về …» không phải động từ kéo.
_SO_KHONG = r"(?:không|null|[01](?![\d.,]*\d))"
VE_GIA_TRI_KHONG = (rf"về\s+phía\s+(?:giá\s+trị\s+)?{_SO_KHONG}|về\s+(?:giá\s+trị\s+)?null|"
                    rf"(?:hướng|kéo\s+(?!dài)[^.|\n]{{0,60}}?)\s*về\s+(?:giá\s+trị\s+)?{_SO_KHONG}")
_CHIEU = ((VE_NULL, re.compile(VE_GIA_TRI_KHONG + r"|towards?\s+the\s+null|làm\s+yếu|giảm\s+độ\s+mạnh", re.I)),
          (PHONG_DAI, re.compile(r"ước\s+(?:lượng|tính)\s+cao|cao\s+hơn\s+thực\s+tế|phóng\s+đại|overestimat|"
                                 r"dồn\s+về\s+mức\s+cao|thổi\s+phồng", re.I)),
          (THU_NHO, re.compile(r"ước\s+(?:lượng|tính)\s+thấp|thấp\s+hơn\s+thực\s+tế|underestimat|bỏ\s+sót", re.I)))
# Cụm như «người mệt đánh giá thấp hơn» tả CƠ CHẾ, không nói ước lượng lệch về đâu ⇒ CHUA_RO (không đoán chiều).

# Bảy miền ROBINS-E và cách nhận sai lệch PI đã khai thuộc miền nào (một dòng có thể thuộc nhiều miền)
MIEN = (
    ("D1", "Nhiễu", re.compile(r"nhiễu|confound", re.I)),
    ("D2", "Đo phơi nhiễm", re.compile(r"phơi\s+nhiễm|exposure|thời\s+gian\s+chờ", re.I)),
    ("D3", "Chọn người tham gia", re.compile(r"chọn\s+mẫu|sai\s+lệch\s+chọn|selection|tuyển|không\s+đáp\s+ứng|"
                                            r"từ\s+chối|bỏ\s+về|tiêu\s+chí", re.I)),
    ("D4", "Can thiệp sau phơi nhiễm", re.compile(r"can\s+thiệp\s+sau|post-exposure|đồng\s+can\s+thiệp", re.I)),
    ("D5", "Dữ liệu thiếu", re.compile(r"thiếu|missing|mất\s+theo\s+dõi", re.I)),
    ("D6", "Đo kết cục", re.compile(r"đo\s+lường|kết\s+cục|nhớ\s+lại|mong\s+muốn\s+xã\s+hội|điều\s+tra\s+viên|"
                                   r"thông\s+tin|phân\s+loại|recall|measurement|người\s+trích", re.I)),
    ("D7", "Chọn kết quả báo cáo", re.compile(r"báo\s+cáo\s+(?:và\s+phân\s+tích\s+)?có\s+chọn\s+lọc|chọn\s+lọc|"
                                             r"selective\s+report", re.I)),
)
_DINH_LUONG = re.compile(r"định\s+lượng|độ\s+nhạy|E-value|phân\s+tích\s+giới\s+hạn|bias\s+analysis|QBA|"
                         r"phân\s+tích\s+sai\s+lệch", re.I)
_TU_BAO_CAO = re.compile(r"tự\s+điền|tự\s+báo\s+cáo|phỏng\s+vấn|bộ\s+câu\s+hỏi|phiếu\s+(?:tự|khảo\s+sát|hỏi)|"
                         r"questionnaire|self-report", re.I)
_HO_SO = re.compile(r"hồ\s+sơ|bệnh\s+án|eHospital|\bHIS\b|có\s+sẵn|thường\s+quy|registry|sổ\s+đăng\s+ký", re.I)
# Kế hoạch định lượng nhiễu không đo trong SAP: E-value, hoặc phân tích ĐỘ NHẠY gắn với nhiễu không đo (nhắc «nhiễu
# không đo» trong mục hạn chế thì KHÔNG tính là kế hoạch).
_E_VALUE = re.compile(r"E-?value|giá\s+trị\s+E\b|độ\s+nhạy[^.]{0,40}nhiễu\s+không\s+đo|"
                      r"sensitivity[^.]{0,40}unmeasured\s+confound", re.I)
# Miền có thể đã được xử lý NGOÀI bảng sai lệch — kế hoạch không đáp ứng/dữ liệu thiếu của G1
_PHU_O_NOI_KHAC = {"D3": re.compile(r"từ\s+chối|không\s+đáp\s+ứng|bị\s+loại", re.I),
                   "D5": re.compile(r"thiếu|missing", re.I)}
_SU_DUNG_DICH_VU = re.compile(r"ít\s+nhất\s+\d+\s+lượt|≥\s*\d+\s+lượt|đã\s+(?:được\s+)?xét\s+nghiệm|"
                              r"hoàn\s+thành\s+quy\s+trình", re.I)

CAN_CU = [
    "Higgins JPT, et al. Environ Int. 2024;186:108602. PMID 38555664. doi:10.1016/j.envint.2024.108602",
    "Jurek AM, et al. Int J Epidemiol. 2005;34(3):680-7. PMID 15802377. doi:10.1093/ije/dyi060",
    "Lash TL, et al. Int J Epidemiol. 2014;43(6):1969-85. PMID 25080530. doi:10.1093/ije/dyu149",
    "VanderWeele TJ, Ding P. Ann Intern Med. 2017;167(4):268-74. PMID 28693043. doi:10.7326/M16-2607",
]


def _nfc(x: Any) -> str:
    return unicodedata.normalize("NFC", str(x or "")).strip()


def _van_ban(x: Any) -> str:
    """Gộp chuỗi/list/dict thành một văn bản để dò từ khoá."""
    if isinstance(x, dict):
        return " ".join(_van_ban(v) for v in x.values())
    if isinstance(x, (list, tuple)):
        return " ".join(_van_ban(v) for v in x)
    return _nfc(x)


def doc_chieu(chieu: str) -> str:
    """Chiều PI đã nêu: VE_NULL / PHONG_DAI / THU_NHO; có chữ mà không nói chiều ⇒ CHUA_RO; rỗng ⇒ CHUA_DU_BAO."""
    c = _nfc(chieu)
    if not c:
        return CHUA_DU_BAO
    for ma, rx in _CHIEU:
        if rx.search(c):
            return ma
    return CHUA_RO


def co_muc_tieu_lien_quan(g1: Dict[str, Any]) -> bool:
    """Đề cương có ước lượng mối liên quan/hiệu ứng (không chỉ mô tả tỷ lệ) — miền nhiễu, đo phơi nhiễm mới áp dụng."""
    do = g1.get("association_measures") or []
    do = [_nfc(x) for x in (do if isinstance(do, list) else [do]) if _nfc(x)]
    return any(x not in ("prevalence", "incidence", "mean", "proportion") for x in do)


def _sai_lech_g1(g1: Dict[str, Any]) -> List[Dict[str, str]]:
    ds = g1.get("bias_controls") or []
    ra = []
    for x in ds if isinstance(ds, list) else []:
        if isinstance(x, dict) and _nfc(x.get("sai_lech")):
            ra.append({k: _nfc(x.get(k)) for k in ("sai_lech", "bien_phap", "chieu", "trang_thai")})
    return ra


def _tin_hieu(ma: str, g1: Dict[str, Any], g3: Dict[str, Any], g4_bao_cao: Optional[Dict[str, Any]]) -> List[str]:
    """Tín hiệu nguy cơ suy từ hồ sơ cho một miền. Rỗng ⇒ máy không thấy tín hiệu (KHÔNG phải nguy cơ thấp)."""
    nguon = _van_ban(g1.get("data_collection_method"))
    kc = _van_ban(g1.get("primary_outcome"))
    th: List[str] = []
    if ma == "D1":
        th.append("nghiên cứu không ngẫu nhiên ước lượng mối liên quan — không loại trừ được nhiễu không đo (ROBINS-E)")
    elif ma == "D2":
        if _TU_BAO_CAO.search(nguon):
            th.append("phơi nhiễm/biến giải thích thu bằng tự báo cáo hoặc phỏng vấn — có thể phân loại sai")
        if _HO_SO.search(nguon):
            th.append("phơi nhiễm/biến giải thích lấy từ hồ sơ thường quy — có thể ghi thiếu hoặc sai mã")
    elif ma == "D3":
        jbi2 = CL.muc_tuyen_chon(g1)
        if jbi2["ket_qua"] in (CL.KHONG, CL.KHONG_RO):
            th.append(f"chọn mẫu: {jbi2['ly_do']}")
        if _SU_DUNG_DICH_VU.search(_van_ban(g1.get("inclusion_criteria"))):
            th.append("tiêu chí chọn dựa vào mức sử dụng dịch vụ (số lượt khám, đã xét nghiệm, hoàn thành quy trình)")
        try:
            if float(g3.get("dropout") or 0) > 0:
                th.append(f"G3 dự phòng {float(g3['dropout']):.0%} không đáp ứng/không dùng được")
        except (TypeError, ValueError):
            pass
    elif ma == "D5":
        if _HO_SO.search(nguon):
            th.append("dữ liệu từ hồ sơ có sẵn — biến có thể không được ghi")
        if _TU_BAO_CAO.search(nguon):
            th.append("phiếu tự điền/phỏng vấn — có thể bỏ trống câu hỏi")
    elif ma == "D6":
        if _TU_BAO_CAO.search(kc) or (_TU_BAO_CAO.search(nguon) and re.search(r"likert|hài\s+lòng|phiếu", kc, re.I)):
            th.append("kết cục đo bằng tự báo cáo — sai lệch nhớ lại/mong muốn xã hội")
        if _HO_SO.search(kc):
            th.append("kết cục xác định từ hồ sơ — phụ thuộc việc xét nghiệm/ghi nhận thường quy")
        if co_muc_tieu_lien_quan(g1) and not _nfc(g1.get("blinding")):
            th.append("không khai làm mù người đo kết cục với phơi nhiễm")
    elif ma == "D7":
        tt = _nfc((g4_bao_cao or {}).get("status")) if isinstance(g4_bao_cao, dict) else ""
        if tt != "PASS_G4_SAP_LOCKED":
            th.append(f"SAP chưa khoá trước dữ liệu (G4 {tt or 'chưa có báo cáo'})")
    return th


def danh_gia_mien(ma: str, ten: str, rx: "re.Pattern[str]", g1: Dict[str, Any], g3: Dict[str, Any],
                  g4_bao_cao: Optional[Dict[str, Any]], tk: str, lien_quan: bool, sap_text: str = "") -> Dict[str, Any]:
    """Một miền ROBINS-E: áp dụng? tín hiệu · sai lệch PI đã khai · chiều · kế hoạch định lượng · khoảng trống."""
    kq: Dict[str, Any] = {"ma": ma, "ten": ten}
    if ma in ("D1", "D2") and not lien_quan:
        return {**kq, "trang_thai": KHONG_AP_DUNG, "ly_do": "đề cương chỉ mô tả tỷ lệ, không ước lượng mối liên quan"}
    if ma == "D4" and tk not in CO_THEO_DOI:
        return {**kq, "trang_thai": KHONG_AP_DUNG, "ly_do": "thiết kế không có giai đoạn theo dõi sau phơi nhiễm"}
    da_khai = [x for x in _sai_lech_g1(g1) if rx.search(x["sai_lech"])]
    chieu = [{"sai_lech": x["sai_lech"], "chieu": doc_chieu(x["chieu"])} for x in da_khai]
    dinh_luong = any(_DINH_LUONG.search(x["trang_thai"]) or _DINH_LUONG.search(x["bien_phap"]) for x in da_khai)
    if ma == "D1" and _E_VALUE.search(sap_text or ""):
        dinh_luong = True
    noi_khac = []
    rx_khac = _PHU_O_NOI_KHAC.get(ma)
    if rx_khac and rx_khac.search(_nfc(g1.get("non_response_plan"))):
        noi_khac.append("G1.non_response_plan")
    if ma == "D4":
        th: List[str] = []
        trang_thai = KHONG_DO_DUOC
        ly_do = "cần người xét có can thiệp nào xảy ra sau phơi nhiễm và bị phơi nhiễm ảnh hưởng không"
    else:
        th = _tin_hieu(ma, g1, g3, g4_bao_cao)
        trang_thai = CO_TIN_HIEU if th else KHONG_THAY_TIN_HIEU
        ly_do = "; ".join(th) if th else "máy không thấy tín hiệu từ hồ sơ — KHÔNG có nghĩa nguy cơ thấp"
    return {**kq, "trang_thai": trang_thai, "ly_do": ly_do, "tin_hieu": th,
            "da_khai": [x["sai_lech"] for x in da_khai], "phu_o_noi_khac": noi_khac, "chieu": chieu,
            "ke_hoach_dinh_luong": dinh_luong,
            "khoang_trong": trang_thai == CO_TIN_HIEU and not da_khai and not noi_khac}


def du_bao(meta: Dict[str, Any], g4_bao_cao: Optional[Dict[str, Any]] = None, study: str = "",
           sap_text: str = "") -> Dict[str, Any]:
    """Dự báo sai lệch cho MỘT đề cương từ `study_meta.json` (+ báo cáo G4 và văn bản SAP nếu có)."""
    gp = meta.get("gate_params") if isinstance(meta, dict) else None
    gp = gp if isinstance(gp, dict) else {}
    g1 = gp.get("G1") if isinstance(gp.get("G1"), dict) else {}
    g3 = gp.get("G3") if isinstance(gp.get("G3"), dict) else {}
    tk = _nfc(g1.get("design"))
    kq: Dict[str, Any] = {"engine": "du_bao_sai_lech", "phien_ban": PHIEN_BAN, "study": study, "thiet_ke": tk,
                          "can_cu": CAN_CU, "disclaimer": "Cần bác sĩ kiểm chứng."}
    if tk not in THIET_KE_AP_DUNG:
        goi_y = "RoB 2" if tk == "rct" else "công cụ nguy cơ sai lệch theo thiết kế"
        return {**kq, "ap_dung": False, "ket_luan": KHONG_AP_DUNG, "mien": [],
                "ly_do": "khung bảy miền ROBINS-E dành cho nghiên cứu quan sát; "
                         f"thiết kế «{tk or 'chưa khai'}» ⇒ {goi_y}"}
    lq = co_muc_tieu_lien_quan(g1)
    mien = [danh_gia_mien(ma, ten, rx, g1, g3, g4_bao_cao, tk, lq, sap_text) for ma, ten, rx in MIEN]
    co_th = [m for m in mien if m["trang_thai"] == CO_TIN_HIEU]
    khoang_trong = [m["ma"] for m in co_th if m["khoang_trong"]]
    chua_chieu = [f"{m['ma']}: {c['sai_lech']}" for m in co_th for c in m["chieu"]
                  if c["chieu"] in (CHUA_RO, CHUA_DU_BAO)]
    chua_dinh_luong = [m["ma"] for m in co_th if m["da_khai"] and not m["ke_hoach_dinh_luong"]]
    da_mien = {t for m in mien for t in m.get("da_khai", [])}
    ngoai_mien = [x["sai_lech"] for x in _sai_lech_g1(g1) if x["sai_lech"] not in da_mien]
    return {**kq, "ap_dung": True, "muc_tieu_lien_quan": lq, "mien": mien,
            "khoang_trong": khoang_trong, "chua_neu_chieu": chua_chieu, "chua_dinh_luong": chua_dinh_luong,
            "sai_lech_ngoai_mien": ngoai_mien,
            "ket_luan": "CAN_BO_SUNG" if khoang_trong else "DA_PHU_MIEN_CO_TIN_HIEU",
            "do_lon": "không dự báo bằng con số trước dữ liệu — cần tham số sai lệch (Lash 2014); engine chỉ kiểm "
                      "đã có kế hoạch định lượng (phân tích độ nhạy, E-value, phân tích giới hạn) hay chưa"}


def du_bao_de_tai(study: str, goc: Path = GOC) -> Dict[str, Any]:
    thu_muc = goc / "exports" / study
    meta = json.loads((thu_muc / "study_meta.json").read_text(encoding="utf-8"))
    p4 = thu_muc / "G4_QUALITY_REPORT.json"
    g4 = json.loads(p4.read_text(encoding="utf-8")) if p4.is_file() else None
    ps = thu_muc / f"G4_A5_SAP_FINAL_{study}.md"
    return du_bao(meta, g4, study, ps.read_text(encoding="utf-8") if ps.is_file() else "")


_NHAN_CHIEU = {PHONG_DAI: "phóng đại", THU_NHO: "thu nhỏ", VE_NULL: "về phía không", CHUA_RO: "chưa rõ chiều",
               CHUA_DU_BAO: "chưa dự báo chiều"}


def ra_markdown(kq: Dict[str, Any]) -> str:
    d = [f"# Dự báo sai lệch — {kq.get('study') or '(không tên)'}",
         f"- Engine `du_bao_sai_lech` {kq['phien_ban']} · thiết kế: {kq.get('thiet_ke') or 'chưa khai'}",
         f"- Kết luận: **{kq['ket_luan']}**"]
    if not kq.get("ap_dung"):
        d.append(f"- {kq.get('ly_do')}")
    else:
        kt = ", ".join(kq["khoang_trong"]) or "không"
        d.append(f"- Khoảng trống (miền có tín hiệu mà đề cương chưa khai sai lệch): {kt}")
        d.append(f"- Độ lớn: {kq['do_lon']}")
        d += ["", "| Miền | Trạng thái | Tín hiệu / lý do | PI đã khai | Chiều PI nêu | Kế hoạch định lượng |",
              "|---|---|---|---|---|---|"]
        for m in kq["mien"]:
            chieu = "; ".join(_NHAN_CHIEU[c["chieu"]] for c in m.get("chieu", [])) or "—"
            dl = ("có" if m.get("ke_hoach_dinh_luong") else "chưa") if m.get("da_khai") else "—"
            d.append(f"| {m['ma']} {m['ten']} | {m['trang_thai']} | {m['ly_do'].replace('|', '/')} | "
                     f"{len(m.get('da_khai', []))} | {chieu} | {dl} |")
        if kq["sai_lech_ngoai_mien"]:
            d.append(f"- Sai lệch PI khai không thuộc miền nào (xem lại): {'; '.join(kq['sai_lech_ngoai_mien'])}")
    d += ["", "Căn cứ: " + " · ".join(kq["can_cu"]), "", "Cần bác sĩ kiểm chứng."]
    return "\n".join(d)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Dự báo sai lệch theo bảy miền ROBINS-E cho một đề cương quan sát.")
    ap.add_argument("--study", required=True, help="mã đề tài (thư mục exports/<mã>)")
    ap.add_argument("--goc", default=str(GOC), help="gốc repo y khoa (mặc định: repo chứa công cụ)")
    ap.add_argument("--json", action="store_true", help="in JSON thay vì Markdown")
    a = ap.parse_args(argv)
    try:
        kq = du_bao_de_tai(a.study, Path(a.goc))
    except (OSError, ValueError) as e:
        print(f"⛔ không đọc được hồ sơ đề tài {a.study}: {e}", file=sys.stderr)
        return 2
    print(json.dumps(kq, ensure_ascii=False, indent=2) if a.json else ra_markdown(kq))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
