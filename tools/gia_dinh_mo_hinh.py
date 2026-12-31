#!/usr/bin/env python3
"""Giả định của mô hình chính được KIỂM và XỬ LÝ THEO SAP — G6-AUTO-15 (NTC-G6-6, 05/12/2026).

VÌ SAO (gói audit/DANH-GIA-CONG-G6-PHAN-TICH-THONG-KE_20261205.md, Đ3 — bác sĩ duyệt phương án (b) nguyên văn 05/12/2026
«Nâng cấp hệ thống với các đè xuất và thực hiện phướng án được khuyến nghị …»): giả định mô hình KHÔNG phải tiêu chí
cổng — Cox ở đường chính không kiểm nguy cơ tỷ lệ, Poisson không ghi phân tán, kết quả kiểm giả định (khi có) không được
cổng đọc. SAMPL (Lang & Altman 2015, PMID 25441757) đòi báo cáo phép kiểm giả định của từng phương pháp và cách xử lý
khi vi phạm.

Nguồn số liệu: tóm tắt của lượt chạy phân tích chính `G6_analysis_summary.json` (bộ máy `run_stats_analysis` /
`phan_tich_thiet_ke_dac_thu` ghi chẩn đoán THẬT tính trên dữ liệu đã khoá). Mô-đun này KHÔNG tính lại thống kê — nó
phán từ các con số đó theo luật cố định, để chay_sap_g6 ghi khối `gia_dinh` vào chỉ mục và cổng G6-AUTO-15 tính lại bằng
ĐÚNG hàm `khoi` rồi so (khối ghi tay/lệch ⇒ chặn).

Luật theo họ mô hình (họ do `g6_quality_gate.ho_mo_hinh_tom_tat` nhận — bộ nhận họ DUY NHẤT, cùng G6-AUTO-09):
  • logistic / logistic có điều kiện — EPV ≥ 10 biến cố/tham số (Peduzzi 1996) và mô hình hội tụ (không tách biệt).
    Rào EPV chặn hồi quy ⇒ cách xử lý là phương pháp biến cố hiếm SAP §5 khai (Firth …) và lượt chạy phải dùng đúng nó.
  • tuyến tính — Breusch–Pagan (phương sai sai số không đổi); vi phạm ⇒ HC3 (bộ máy luôn tính) và SAP §5 «Giả định»
    phải định trước sai số vững. Có hiệu chỉnh cụm ⇒ sai số sandwich vốn vững. Chuẩn phần dư: chỉ ghi thông tin.
  • Poisson vững — sai số sandwich không dựa giả định phương sai = trung bình (Zou 2004, PMID 15033648); phân tán
    Pearson ghi thông tin; mô hình không hội tụ ⇒ vi phạm không có cách xử lý.
  • logistic và Poisson (30/12/2026) — dạng tuyến tính của biến liên tục: số hạng bình phương, Wald; lệch ⇒ thông tin
    nêu rõ biến lệch và ước lượng khi thêm số hạng bình phương (ngoài kế hoạch); không đo được ⇒ nói chưa đo.
  • thứ bậc — Brant (tỷ lệ odds); vi phạm ⇒ SAP định trước tỷ lệ odds từng phần. Từ 07/12/2026 bộ máy CHẠY ĐƯỢC
    (`mo_hinh_po_tung_phan`, cờ `--xu-ly-gia-dinh partial_po`; biến thả = Brant riêng p < 0,05): tóm tắt có khối
    `ordinal.po_tung_phan` hợp lệ ⇒ đã xử lý; khối lỗi/vắng ⇒ chặn. Từ 26/12/2026 SAP có thể định trước cách khác: giữ
    kiểm định của mô hình chính bất kể Brant và LUÔN trình bày tỷ số chênh theo từng ngưỡng (mã `or_tung_nguong`, Long
    2025, PMID 40997285) ⇒ khối `ordinal.or_tung_nguong` phải dùng được KỂ CẢ khi Brant không bác bỏ.
  • Cox — Schoenfeld của biến nhóm (nguy cơ tỷ lệ); vi phạm ⇒ SAP định trước phân tầng/hệ số theo thời gian/RMST. Từ
    07/12/2026 bộ máy chạy (`--xu-ly-gia-dinh cox_thoi_gian`, cox_vi_pham_ph) Cox hệ số theo log t + RMST; đã xử lý khi
    khối `survival.xu_ly_ph` có cách hợp lệ TRÙNG cách SAP định trước (hop_dong_sap.cach_cox_sap). SAP chỉ khai phân
    tầng ⇒ chặn: phân tầng không xử lý được vi phạm của chính biến nhóm.
  • dự báo — EPV ≥ 10 (Peduzzi 1996); vi phạm ⇒ chưa có cách xử lý trong bộ máy ⇒ chặn.
  • gộp — mô hình hiệu ứng ngẫu nhiên không giả định đồng nhất; mô hình cố định làm chính mà Q có p < 0,10 (Cochrane
    Handbook §10.10.2) ⇒ vi phạm.
  • chuỗi thời gian — tự tương quan bậc 1 được mô hình hoá (REML-AR(1)); |ρ| ≥ 0,95 ⇒ vi phạm (xu hướng/mùa vụ chưa
    mô hình hoá — cảnh báo của chính bộ máy).
  • trước–sau ghép cặp (05/12/2026) — nhị phân: xấp xỉ tiệm cận McNemar đối chiếu bằng mid-p bộ máy luôn tính (Fagerland
    2013, PMID 23848987), 0 cặp bất tương hợp ⇒ chưa đo; liên tục: hiệu sau − trước chuẩn (Shapiro–Wilk/D'Agostino),
    bác bỏ ⇒ Wilcoxon dấu-hạng bộ máy G6 CHƯA chạy được ⇒ chặn.
  • đo lặp (06/12/2026, M1) — xu hướng TUYẾN TÍNH theo thời điểm: Wald đồng thời t² (+ nhóm × t²) của mô hình mở
    rộng do bộ máy tính (`mo_hinh_do_lap.kiem_phi_tuyen`); bác bỏ ⇒ thời điểm phân loại/spline bộ máy G6 CHƯA chạy được
    ⇒ chặn; dưới 3 thời điểm ⇒ không áp dụng. LMM: REML hội tụ trong miền (σ²ᵤ = 0 ⇒ thông tin — suy biến thành hồi quy
    thường). GEE: số người > 40 cho sai số chuẩn vững (Mancl & DeRouen 2001, PMID 11252587); ≤ 40 ⇒ hiệu chỉnh nhỏ mẫu
    bộ máy CHƯA chạy được ⇒ chặn.
  • nguy cơ cạnh tranh (06/12/2026, M2) — hazard dưới phân phối TỶ LỆ theo nhóm: Wald vững của nhóm × log t trong mô
    hình Fine–Gray do bộ máy tính (`mo_hinh_canh_tranh.kiem_ti_le`); bác bỏ ⇒ hệ số thay đổi theo thời gian bộ máy G6
    CHƯA chạy được ⇒ chặn. EPV = biến cố quan tâm / số hệ số ≥ 10 (Peduzzi 1995, PMID 8543964); dưới ngưỡng ⇒ chặn (bộ
    máy không tự bỏ hiệp biến). Không có biến cố cạnh tranh ⇒ thông tin (Fine–Gray trùng Cox thường).
  • điểm xu hướng IPTW (06/12/2026, M3) — CÂN BẰNG hiệp biến sau trọng số: mọi |SMD| < 0,1 (Austin 2009,
    PMID 19757444) do bộ máy tính (`mo_hinh_diem_xu_huong.phan_tich`); còn hiệp biến lệch ⇒ mô hình điểm xu hướng phải
    đặc tả lại theo SAP — bộ máy không tự đổi mô hình ⇒ chặn. Chồng lấn (tính dương) và cỡ mẫu hiệu dụng ⇒ thông tin.
  • nhị thức âm (06/12/2026, M4) — EPV = tổng biến cố / số hệ số ≥ 10 (Peduzzi 1995, PMID 8543964); dưới ngưỡng ⇒ chặn
    (bộ máy không tự bỏ hiệp biến). Quá phân tán: kiểm định tỷ số hợp lý so với Poisson (biên, ½χ²₁) có ý nghĩa ⇒ đạt;
    không có ý nghĩa ⇒ thông tin (nhị thức âm chứa Poisson — ước lượng vẫn đúng, gần Poisson). Số người 0 biến cố quan
    sát vs kỳ vọng theo mô hình ⇒ thông tin (zero-inflated/hurdle ngoài phạm vi — SAP định trước nếu cần).
  • đồng thuận hai phương pháp đo (06/12/2026, M5) — CHỆCH TỶ LỆ: độ dốc của hiệu theo trung bình hai phép đo
    (Bland & Altman 1999, PMID 10501650) p ≥ 0,05 ⇒ đạt; p < 0,05 ⇒ giới hạn đồng thuận đơn có thể sai lệch, cách
    xử lý (biến đổi log, giới hạn theo hồi quy) bộ máy KHÔNG chạy ⇒ chặn. Phân phối chuẩn của hiệu (Shapiro–Wilk) và
    số hiệu ngoài giới hạn ⇒ thông tin.
  • tỷ lệ · hiệu số nguy cơ · ROC chẩn đoán · định tính · PLS-SEM — không có giả định mô hình hồi quy để kiểm (ước lượng
    phi tham số / không thống kê suy luận / suy luận bootstrap) ⇒ «không áp dụng» kèm lý do.
Chẩn đoán vắng hoặc lỗi cho họ cần kiểm ⇒ «chưa đo được» (◌, không bao giờ đạt). Họ không nhận ra ⇒ «chưa đo được».

Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

PHIEN_BAN = 2   # 07/12/2026: tỷ lệ odds từng phần + xử lý vi phạm PH (Cox theo log t · RMST) chạy được
NGUONG_P = 0.05          # mức bác bỏ của phép kiểm giả định (Breusch–Pagan, Brant, Schoenfeld)
NGUONG_P_Q_GOP = 0.10    # kiểm định Q dị biệt — Cochrane Handbook §10.10.2 (công suất thấp ⇒ dùng 0,10)
NGUONG_EPV = 10          # Peduzzi 1996 (J Clin Epidemiol 49:1373–1379)
NGUONG_RHO = 0.95        # cùng ngưỡng cảnh báo của phan_tich_thiet_ke_dac_thu.chuoi_thoi_gian
KET_QUA = ("dat", "vi_pham", "khong_ap_dung", "chua_do", "thong_tin")
#: mã cách xử lý — khớp `hop_dong_sap.XU_LY_GIA_DINH`; giá trị: tên đọc + bộ máy G6 đã chạy được chưa
XU_LY: Dict[str, Tuple[str, bool]] = {
    "hc3": ("sai số chuẩn vững HC3", True),
    "partial_po": ("tỷ lệ odds từng phần / logit thứ tự tổng quát", True),
    "or_tung_nguong": ("giữ mô hình tỷ lệ odds, luôn trình bày tỷ số chênh theo từng ngưỡng", True),
    "cox_thoi_gian": ("Cox phân tầng / hệ số thay đổi theo thời gian / RMST", True),
    "bien_co_hiem": ("phương pháp biến cố hiếm SAP §5", True),
    # 17/12/2026 (loại 10/23): `mo_hinh_sccs` luôn ước lượng mô hình có cửa sổ trước tách riêng (mô hình phụ hoặc chính)
    "sccs_cua_so_truoc": ("mô hình có cửa sổ trước phơi nhiễm tách thành tham số riêng", True),
}
#: 07/12/2026 — mã cách xử lý truyền tới bộ máy qua cờ `run_stats_analysis --xu-ly-gia-dinh` (đặc tả chay_sap_g6
#: khoá `tham_so.xu_ly_gia_dinh`). hc3 bộ máy luôn tính; bien_co_hiem có cờ riêng `--bien-co-hiem`.
XU_LY_QUA_CO = ("partial_po", "cox_thoi_gian", "or_tung_nguong")
#: cách con của «cox_thoi_gian» bộ máy chạy được khi vi phạm PH là của BIẾN NHÓM (hop_dong_sap.CACH_COX)
CACH_COX_CHAY = ("tt", "rmst")
CAN_KIEM = "Cần bác sĩ kiểm chứng."


def _p(x: Any) -> Optional[float]:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)):
        return None
    return float(x)


def _so(x: Optional[float], le: int = 4) -> str:
    return "—" if x is None else f"{x:.{le}f}".rstrip("0").rstrip(".").replace(".", ",")


def _chu_p(p: Optional[float]) -> str:
    """26/12/2026: tóm tắt G6 làm tròn p bốn chữ số nên p rất nhỏ thành 0 và bảng giả định in «p = 0»."""
    return "p < 0,001" if p is not None and p < 0.001 else f"p = {_so(p)}"


def _kiem(ho: str, kiem: str, ten: str, ket_qua: str, gia_tri: str = "", xu_ly_can: Optional[str] = None,
          xu_ly_da_chay: Optional[str] = None, ghi_chu: str = "") -> Dict[str, Any]:
    assert ket_qua in KET_QUA
    return {"ho": ho, "kiem": kiem, "ten": ten, "ket_qua": ket_qua, "gia_tri": gia_tri, "xu_ly_can": xu_ly_can,
            "xu_ly_da_chay": xu_ly_da_chay, "ghi_chu": ghi_chu}


def _bien_co_hiem_da_chay(tom: dict) -> Optional[str]:
    b = tom.get("bien_co_hiem") if isinstance(tom.get("bien_co_hiem"), dict) else {}
    return b.get("phuong_phap") if b.get("phuong_phap") and not b.get("error") else None


def _logistic(ho: str, mv: dict, tom: dict) -> List[Dict[str, Any]]:
    ra: List[Dict[str, Any]] = []
    n_bc, n_ts = mv.get("so_bien_co"), mv.get("so_tham_so")
    if mv.get("rao_epv"):
        ra.append(_kiem(ho, "epv", "Số biến cố trên tham số (EPV ≥ 10, Peduzzi 1996)", "vi_pham",
                        f"{n_bc} biến cố / {n_ts} tham số", "bien_co_hiem", _bien_co_hiem_da_chay(tom),
                        "rào EPV chặn hồi quy — dùng phương pháp biến cố hiếm SAP §5 định trước"))
        return ra
    if isinstance(n_bc, int) and isinstance(n_ts, int) and n_ts > 0:
        epv = n_bc / n_ts
        ra.append(_kiem(ho, "epv", "Số biến cố trên tham số (EPV ≥ 10, Peduzzi 1996)",
                        "dat" if epv >= NGUONG_EPV else "vi_pham", f"{n_bc} / {n_ts} = {_so(epv, 1)}",
                        None if epv >= NGUONG_EPV else "bien_co_hiem",
                        None if epv >= NGUONG_EPV else _bien_co_hiem_da_chay(tom)))
    else:
        ra.append(_kiem(ho, "epv", "Số biến cố trên tham số (EPV ≥ 10, Peduzzi 1996)", "chua_do",
                        ghi_chu="tóm tắt không ghi số biến cố/tham số (lượt chạy trước 05/12/2026) — chạy lại"))
    if mv.get("khong_hoi_tu"):
        ra.append(_kiem(ho, "hoi_tu", "Mô hình hội tụ, không tách biệt", "vi_pham",
                        "; ".join(str(x) for x in (mv.get("ly_do") or []))[:200], "bien_co_hiem",
                        _bien_co_hiem_da_chay(tom), "không hội tụ/tách biệt ⇒ ước lượng không tin cậy"))
    else:
        ra.append(_kiem(ho, "hoi_tu", "Mô hình hội tụ, không tách biệt", "dat", "hội tụ"))
    return ra + _dang_tuyen_tinh(ho, mv.get("tuyen_tinh"))


def _dang_tuyen_tinh(ho: str, k: Any) -> List[Dict[str, Any]]:
    """30/12/2026 — dạng tuyến tính của biến liên tục trong mô hình log/logit (`kiem_them_g6.tuyen_tinh`: số hạng bình
    phương). Tóm tắt không có khối (lượt cũ, không có biến liên tục) ⇒ không thêm dòng. Lệch ⇒ THÔNG TIN chứ không «vi
    phạm»: SAP khuôn không định trước cách xử lý, mô hình đã khoá giữ nguyên, nhưng dòng nêu rõ biến lệch và ước lượng
    khi thêm số hạng bình phương để bản thảo khai. Mọi biến đều chưa đo được ⇒ «CHƯA ĐO», không bao giờ đạt."""
    bien = [b for b in (k.get("bien") if isinstance(k, dict) else None) or [] if isinstance(b, dict)]
    if not bien:
        return []
    ten = "Dạng tuyến tính của biến liên tục (thêm số hạng bình phương, Wald)"
    do = [b for b in bien if _p(b.get("p")) is not None]
    lech = [b for b in do if b.get("ket_qua") == "lech"]
    thieu = "; ".join(f"{b.get('bien')}: {b.get('ly_do')}" for b in bien if b not in do)
    gt = "; ".join(f"{b['bien']}: {_chu_p(_p(b['p']))}" for b in do)
    if not do:
        return [_kiem(ho, "tuyen_tinh", ten, "thong_tin", "CHƯA ĐO được biến nào", ghi_chu=thieu)]
    if not lech:
        return [_kiem(ho, "tuyen_tinh", ten, "dat" if not thieu else "thong_tin", gt, ghi_chu=thieu)]
    v = k.get("do_vung") if isinstance(k.get("do_vung"), dict) else {}
    ghi = f"LỆCH ở {', '.join(str(b['bien']) for b in lech)}; mô hình đã định trước giữ nguyên dạng tuyến tính"
    if _p(v.get("uoc_luong")) is not None and isinstance(v.get("CI_95"), list) and len(v["CI_95"]) == 2:
        ghi += (f"; ước lượng của {v.get('bien')} khi thêm {', '.join(v.get('them') or [])}: {v['uoc_luong']} "
                f"({v['CI_95'][0]}–{v['CI_95'][1]}) — {v.get('nhan')}")
    c = k.get("duong_cong") if isinstance(k.get("duong_cong"), dict) else {}
    if _p(c.get("uoc_luong")) is not None and isinstance(c.get("CI_95"), list) and len(c["CI_95"]) == 2:
        ghi += (f"; ước lượng của {c.get('bien')} khi đưa {', '.join(c.get('bien_cong') or [])} vào bằng đường cong "
                f"bậc ba hạn chế {c.get('so_nut')} nút: {c['uoc_luong']} ({c['CI_95'][0]}–{c['CI_95'][1]})")
    elif c.get("ly_do"):
        ghi += f"; đường cong bậc ba hạn chế CHƯA CHẠY được: {c['ly_do']}"
    return [_kiem(ho, "tuyen_tinh", ten, "thong_tin", gt, ghi_chu=ghi + (f"; {thieu}" if thieu else ""))]


def _cum(ho: str, k: dict) -> List[Dict[str, Any]]:
    cl = k.get("cluster") if isinstance(k.get("cluster"), dict) else {}
    if not cl.get("so_cum"):
        return []
    return [_kiem(ho, "so_cum", "Gom cụm — sai số sandwich theo cụm", "thong_tin", f"{cl['so_cum']} cụm",
                  ghi_chu="suy luận t với G−1 bậc tự do (hiệu chỉnh cỡ mẫu nhỏ CR1)")]


def _tuyen_tinh(mv: dict) -> List[Dict[str, Any]]:
    gd = mv.get("gia_dinh") if isinstance(mv.get("gia_dinh"), dict) else None
    if gd is None:
        return [_kiem("linear", "phuong_sai", "Phương sai sai số không đổi (Breusch–Pagan)", "chua_do",
                      ghi_chu="tóm tắt không ghi chẩn đoán tuyến tính (lượt chạy trước 05/12/2026) — chạy lại")]
    ra: List[Dict[str, Any]] = []
    bp = gd.get("breusch_pagan") if isinstance(gd.get("breusch_pagan"), dict) else {}
    p_bp = _p(bp.get("p"))
    co_cum = bool(gd.get("sai_so_vung")) or mv.get("cov_type") == "cluster"
    if p_bp is None:
        ra.append(_kiem("linear", "phuong_sai", "Phương sai sai số không đổi (Breusch–Pagan)", "chua_do",
                        ghi_chu=str(bp.get("loi") or "không có p Breusch–Pagan")))
    elif co_cum:
        ra.append(_kiem("linear", "phuong_sai", "Phương sai sai số không đổi (Breusch–Pagan)", "dat",
                        _chu_p(p_bp), ghi_chu="sai số sandwich theo cụm vốn vững với phương sai không đều"))
    elif p_bp >= NGUONG_P:
        ra.append(_kiem("linear", "phuong_sai", "Phương sai sai số không đổi (Breusch–Pagan)", "dat",
                        _chu_p(p_bp)))
    else:
        hc3 = gd.get("hc3")
        ra.append(_kiem("linear", "phuong_sai", "Phương sai sai số không đổi (Breusch–Pagan)", "vi_pham",
                        _chu_p(p_bp), "hc3", "hc3" if isinstance(hc3, list) and hc3 else None,
                        "báo kèm β/KTC/p theo HC3"))
    cp = gd.get("chuan_phan_du") if isinstance(gd.get("chuan_phan_du"), dict) else {}
    if _p(cp.get("p")) is not None:
        ra.append(_kiem("linear", "chuan_phan_du", f"Chuẩn phần dư ({cp.get('phuong_phap')})", "thong_tin",
                        _chu_p(_p(cp.get('p'))), ghi_chu="suy luận OLS vững với lệch chuẩn khi cỡ mẫu lớn"))
    return ra + _cum("linear", mv)


def _so_sanh_tho(po: dict) -> List[Dict[str, Any]]:
    """Kết cục liên tục chỉ so sánh thô hai nhóm: bộ máy kiểm chuẩn từng nhóm (Shapiro–Wilk n < 50 / D'Agostino n ≥ 50)
    rồi chọn Welch (không giả định phương sai bằng nhau) hoặc Mann–Whitney — giả định được kiểm và xử lý ngay trong
    phép chọn; phép kiểm khác/không rõ ⇒ chưa đo được."""
    test = str(po.get("test") or "")
    ten = "Phân phối chuẩn từng nhóm → chọn phép kiểm (Welch / Mann–Whitney)"
    if test in ("Welch's t-test", "Mann-Whitney"):
        return [_kiem("linear", "chon_phep_kiem", ten, "dat", test,
                      ghi_chu="chuẩn ⇒ Welch (không giả định phương sai bằng nhau); không chuẩn ⇒ Mann–Whitney")]
    return [_kiem("linear", "chon_phep_kiem", ten, "chua_do", test, ghi_chu="không nhận ra phép kiểm thô đã dùng")]


def _poisson(pr: dict) -> List[Dict[str, Any]]:
    ra: List[Dict[str, Any]] = []
    vung = str(pr.get("model") or "").startswith("poisson_robust")
    if pr.get("khong_hoi_tu"):
        ra.append(_kiem("poisson", "hoi_tu", "Mô hình hội tụ", "vi_pham",
                        "; ".join(str(x) for x in (pr.get("ly_do") or []))[:200],
                        ghi_chu="Poisson không hội tụ ⇒ PR không tin cậy"))
    ra.append(_kiem("poisson", "phuong_sai", "Phương sai — sai số vững (sandwich)", "dat" if vung else "chua_do",
                    str(pr.get("phuong_sai") or pr.get("model") or ""),
                    ghi_chu="sai số vững không dựa giả định phương sai = trung bình (Zou 2004, PMID 15033648)"
                    if vung else "không nhận ra kiểu sai số của mô hình Poisson"))
    if _p(pr.get("phan_tan_pearson")) is not None:
        ra.append(_kiem("poisson", "phan_tan", "Phân tán Pearson (χ²/bậc tự do)", "thong_tin",
                        _so(_p(pr.get("phan_tan_pearson")), 3), ghi_chu="thông tin — không ảnh hưởng sai số vững"))
    return ra + _dang_tuyen_tinh("poisson", pr.get("tuyen_tinh")) + _cum("poisson", pr)


def _thu_bac(od: dict) -> List[Dict[str, Any]]:
    br = od.get("brant") if isinstance(od.get("brant"), dict) else None
    ten = "Tỷ lệ odds (Brant, tổng thể)"
    if br is None:
        return [_kiem("ordinal", "ty_le_odds", ten, "chua_do", ghi_chu="tóm tắt không có kiểm định Brant")]
    p = _p((br.get("tong") or {}).get("p")) if isinstance(br.get("tong"), dict) else None
    if p is None:
        return [_kiem("ordinal", "ty_le_odds", ten, "chua_do", ghi_chu=str(br.get("loi") or "không có p Brant"))]
    canh = "; ".join(br.get("canh_bao") or [])
    nguong = _tung_nguong(od)
    if p >= NGUONG_P:
        return ([_kiem("ordinal", "ty_le_odds", ten, "dat", _chu_p(p), ghi_chu=canh)] + nguong
                + _cum("ordinal", od))
    if nguong:
        can, da, ghi = "or_tung_nguong", "or_tung_nguong" if nguong[0]["ket_qua"] == "thong_tin" else None, canh
    else:
        can, (da, ghi) = "partial_po", _po_tung_phan_da_chay(od, canh)
    return ([_kiem("ordinal", "ty_le_odds", ten, "vi_pham", _chu_p(p), can, da, ghi)] + nguong
            + _cum("ordinal", od))


def _tung_nguong(od: dict) -> List[Dict[str, Any]]:
    """26/12/2026 — dòng «tỷ số chênh theo từng ngưỡng» khi lượt chạy có khối `or_tung_nguong` (SAP định trước): dùng
    được ⇒ thông tin (kèm Wald mọi ngưỡng bằng nhau); lỗi/rỗng ⇒ CHƯA ĐO ĐƯỢC, kể cả khi Brant không bác bỏ — SAP hứa
    LUÔN báo."""
    k = od.get("or_tung_nguong")
    if not isinstance(k, dict):
        return []
    ten = "Tỷ số chênh theo từng ngưỡng (SAP: luôn trình bày kèm)"
    if k.get("error") or not k.get("results"):
        return [_kiem("ordinal", "or_tung_nguong", ten, "chua_do",
                      ghi_chu=f"khối không dùng được: {str(k.get('error') or 'không có kết quả')[:200]}")]
    w = [(r.get("variable"), _p((r.get("wald_bang_nhau") or {}).get("p"))) for r in k["results"]]
    return [_kiem("ordinal", "or_tung_nguong", ten, "thong_tin",
                  "; ".join(f"{v}: mọi ngưỡng bằng nhau {_chu_p(x)}" for v, x in w),
                  ghi_chu="kiểm định chính giữ nguyên ở tỷ số chênh chung, không đổi theo Brant")]


def _po_tung_phan_da_chay(od: dict, canh: str) -> Tuple[Optional[str], str]:
    """(xu_ly_da_chay, ghi_chu) của vi phạm Brant: khối `po_tung_phan` hợp lệ (có kết quả, hội tụ, không lỗi) ⇒
    "partial_po"; ngược lại None kèm lý do (lỗi của bộ máy chép nguyên văn) — 07/12/2026."""
    pp = od.get("po_tung_phan") if isinstance(od.get("po_tung_phan"), dict) else None

    def noi(x: str) -> str:
        return "; ".join(t for t in (canh, x) if t)
    if pp is None:
        return None, noi("")
    if pp.get("error"):
        return None, noi(f"tỷ lệ odds từng phần lỗi: {str(pp['error'])[:200]}")
    if pp.get("khong_hoi_tu") or not pp.get("results") or pp.get("khong_can"):
        return None, noi("khối tỷ lệ odds từng phần không có kết quả hội tụ")
    return "partial_po", noi(f"tỷ lệ odds từng phần — thả ràng buộc: {', '.join(map(str, pp.get('bien_tha') or []))}")


def _cox(sv: dict, gan_da_tri: bool = False) -> List[Dict[str, Any]]:
    """`gan_da_tri` (24/12/2026): phép kiểm Schoenfeld luôn chạy trên ca đủ dữ liệu, kể cả khi số chính là số gộp của
    các bộ gán ⇒ nói rõ ở cột trị số, không để người đọc hiểu là đã kiểm trên các bộ gán."""
    mh = sv.get("adjusted") if isinstance(sv.get("adjusted"), dict) else sv.get("crude")
    ten = "Nguy cơ tỷ lệ (Schoenfeld, biến nhóm)"
    if not isinstance(mh, dict):
        return [_kiem("cox", "nguy_co_ty_le", ten, "chua_do", ghi_chu="tóm tắt không có mô hình Cox đã khớp")]
    sc = mh.get("schoenfeld") if isinstance(mh.get("schoenfeld"), dict) else None
    if sc is None:
        return [_kiem("cox", "nguy_co_ty_le", ten, "chua_do",
                      ghi_chu="tóm tắt không ghi Schoenfeld (lượt chạy trước 05/12/2026) — chạy lại")]
    p = _p(sc.get("p_nhom"))
    if p is None:
        return [_kiem("cox", "nguy_co_ty_le", ten, "chua_do", ghi_chu=str(sc.get("loi") or "không có p biến nhóm"))]
    loai = ("hiệu chỉnh" if mh is sv.get("adjusted") else "thô") + (", ca đủ dữ liệu" if gan_da_tri else "")
    if p >= NGUONG_P:
        return [_kiem("cox", "nguy_co_ty_le", ten, "dat", f"{_chu_p(p)} (mô hình {loai})")]
    cach, ghi = _cox_xu_ly_da_chay(sv)
    k = _kiem("cox", "nguy_co_ty_le", ten, "vi_pham", f"{_chu_p(p)} (mô hình {loai})", "cox_thoi_gian",
              "cox_thoi_gian" if cach else None, ghi)
    k["cach_da_chay"] = cach  # 07/12/2026: phan_quyet đối chiếu với cách SAP định trước (hop_dong_sap.cach_cox_sap)
    return [k]


def _cox_xu_ly_da_chay(sv: dict) -> Tuple[List[str], str]:
    """(cách hợp lệ đã chạy ⊆ CACH_COX_CHAY, ghi chú) của khối `survival.xu_ly_ph` khi Schoenfeld bác bỏ — 07/12/2026.
    Cách hợp lệ: Cox theo log t hội tụ có γ · RMST có hiệu số; lỗi của bộ máy chép nguyên văn."""
    xl = sv.get("xu_ly_ph") if isinstance(sv.get("xu_ly_ph"), dict) else None
    if xl is None:
        return [], ""
    if xl.get("error"):
        return [], f"xử lý vi phạm PH lỗi: {str(xl['error'])[:200]}"
    if xl.get("khong_can"):
        return [], "khối xử lý vi phạm PH ghi «không cần» trong khi Schoenfeld bác bỏ — khối không cùng mô hình"
    cach, ghi = [], []
    tt = xl.get("tt") if isinstance(xl.get("tt"), dict) else {}
    if tt.get("hoi_tu") and isinstance(tt.get("tuong_tac_log_t"), dict) and not tt.get("error"):
        cach.append("tt")
    elif tt:
        ly_do = str(tt.get("error") or tt.get("ly_do") or "không hội tụ")[:160]
        ghi.append(f"Cox theo log t không có kết quả: {ly_do}")
    rm = xl.get("rmst") if isinstance(xl.get("rmst"), dict) else {}
    if isinstance(rm.get("hieu"), dict) and not rm.get("error"):
        cach.append("rmst")
    elif rm:
        ghi.append(f"RMST không có kết quả: {str(rm.get('error') or 'thiếu hiệu số')[:160]}")
    if cach:
        ghi.insert(0, "đã chạy: " + ", ".join(cach))
    return sorted(cach), "; ".join(ghi)


def _tuyen_tinh_logit(pt: Any) -> List[Dict[str, Any]]:
    """Quan hệ tuyến tính của yếu tố liên tục với logit ở mô hình dự báo (24/12/2026): phép kiểm chung bằng spline đọc
    từ tóm tắt G6; bác bỏ ⇒ nêu yếu tố lệch. SAP không hứa phép kiểm ⇒ tóm tắt không có khối ⇒ không thêm dòng nào."""
    if not isinstance(pt, dict):
        return []
    ten = "Quan hệ tuyến tính của yếu tố liên tục với logit (spline bốn nút, tỷ số hợp lý)"
    tung = [h for h in pt.get("tung_yeu_to") or [] if isinstance(h, dict)]
    chung = pt.get("chung") if isinstance(pt.get("chung"), dict) else {}
    p = _p(chung.get("p"))
    if p is None:
        return [_kiem("logistic", "tuyen_tinh_logit", ten, "chua_do",
                      ghi_chu="; ".join(f"{h.get('bien')}: {h['ly_do']}" for h in tung if h.get("ly_do"))
                      or "tóm tắt không có phép kiểm chung")]
    gt = f"χ² = {_so(chung.get('chi2'), 3)} (df {chung.get('df')}), {_chu_p(p)}"
    if p >= NGUONG_P:
        return [_kiem("logistic", "tuyen_tinh_logit", ten, "dat", gt)]
    lech = [str(h.get("bien")) for h in tung if (_p(h.get("p")) or 1.0) < NGUONG_P]
    return [_kiem("logistic", "tuyen_tinh_logit", ten, "vi_pham", gt, None, None,
                  (f"lệch ở {', '.join(lech)}; " if lech else "") + "mô hình đã định trước giữ nguyên dạng tuyến tính, "
                  "đổi dạng yếu tố dự báo phải qua sửa đổi SAP")]


def _dac_thu(loai: str, dt: dict, tom: dict) -> List[Dict[str, Any]]:
    if loai == "du_bao":
        epv = _p(dt.get("epv"))
        ten = "Số biến cố trên yếu tố dự báo (EPV ≥ 10, Peduzzi 1996)"
        if epv is None:
            ra = [_kiem("logistic", "epv", ten, "chua_do", ghi_chu="tóm tắt dự báo không ghi EPV")]
        else:
            ra = [_kiem("logistic", "epv", ten, "dat" if epv >= NGUONG_EPV else "vi_pham", _so(epv, 2))]
        return ra + _tuyen_tinh_logit(dt.get("phi_tuyen"))
    if loai == "gop":
        co_dinh = (tom.get("dac_ta_phan_tich") or {}).get("mo_hinh") == "co_dinh"
        q, df = _p(dt.get("q")), dt.get("df")
        i2 = _p(dt.get("i2_pct"))
        if not co_dinh:
            return [_kiem("meta", "di_biet", "Dị biệt giữa nghiên cứu", "dat",
                          f"I² = {_so(i2, 1)}%" if i2 is not None else "",
                          ghi_chu="mô hình hiệu ứng ngẫu nhiên không giả định đồng nhất")]
        if q is None or not isinstance(df, int) or df < 1:
            return [_kiem("meta", "di_biet", "Đồng nhất (kiểm định Q) — mô hình cố định", "chua_do",
                          ghi_chu="tóm tắt không có Q/bậc tự do")]
        from scipy import stats as _st  # noqa: PLC0415

        p_q = float(_st.chi2.sf(q, df))
        return [_kiem("meta", "di_biet", "Đồng nhất (kiểm định Q) — mô hình cố định",
                      "dat" if p_q >= NGUONG_P_Q_GOP else "vi_pham", f"Q = {_so(q, 2)} (df {df}), {_chu_p(p_q)}",
                      ghi_chu="Cochrane Handbook §10.10.2: ngưỡng p 0,10")]
    if loai == "chuoi_thoi_gian":
        rho = _p(dt.get("rho"))
        ten = "Tự tương quan phần dư (AR(1), REML)"
        if rho is None:
            return [_kiem("its", "tu_tuong_quan", ten, "chua_do", ghi_chu="tóm tắt không có ρ")]
        return [_kiem("its", "tu_tuong_quan", ten, "dat" if abs(rho) < NGUONG_RHO else "vi_pham", f"ρ = {_so(rho, 3)}",
                      ghi_chu="tự tương quan được mô hình hoá" if abs(rho) < NGUONG_RHO
                      else "ρ sát biên — xu hướng/mùa vụ chưa mô hình hoá")]
    if loai == "truoc_sau":
        return _truoc_sau(dt)
    if loai == "do_lap":
        return _do_lap(dt)
    if loai == "canh_tranh":
        return _canh_tranh(dt)
    if loai == "ca_thuan_tap":  # 17/12/2026 (loại 8/23)
        return _ca_thuan_tap(dt)
    if loai == "sccs":  # 17/12/2026 (loại 10/23)
        return _sccs(dt)
    if loai == "sinh_thai":  # 17/12/2026 (loại 11/23)
        return _sinh_thai(dt)
    if loai == "di_truyen":  # 17/12/2026 (loại 12/23)
        return _di_truyen(dt)
    if loai == "giai_thua":  # 17/12/2026 (loại 13/23)
        return _giai_thua(dt)
    if loai == "diem_xu_huong":
        return _diem_xu_huong(dt)
    if loai == "nhi_thuc_am":
        return _nhi_thuc_am(dt)
    if loai == "dong_thuan":
        return _dong_thuan(dt)
    if loai == "mot_nhanh":
        return _mot_nhanh(dt)
    if loai == "mr":
        return _mr(dt)
    if loai == "ban_do":
        return _ban_do(dt)
    if loai == "n_cua_1":
        return _n_cua_1(dt)
    if loai == "gop_mang_luoi":
        return _gop_mang_luoi(dt)
    if loai == "mo_ta_ca":
        return _mo_ta_ca(dt)
    if loai == "delphi":
        return _delphi(dt)
    return []


def _mo_ta_ca(dt: dict) -> List[Dict[str, Any]]:
    """Báo cáo ca (họ «mo_ta_ca», `mo_hinh_mo_ta_ca.phan_tich`, 16/12/2026 — loại 3/23). Bộ máy chỉ MÔ TẢ diễn tiến
    của một người bệnh — không có giả định phân phối hay mô hình để kiểm. Hai mục thông tin: dòng thời gian đủ số đo ở
    mọi mốc đã khai (bộ máy từ chối ô trống — không điền khuyết) và giới hạn suy luận (một người bệnh — Murad 2018).
    Số liệu từ kết quả bộ máy — không tính lại."""
    ra = [_kiem("mo_ta_ca", "dong_thoi_gian", "Dòng thời gian đủ số đo ở mọi mốc đã khai", "dat",
                f"{dt.get('so_moc')} mốc, theo dõi {_so(dt.get('thoi_gian_theo_doi'), 1)} ngày",
                ghi_chu="mốc không đo phải bỏ khỏi dòng thời gian ở G1 — bộ máy không điền khuyết")]
    ra.append(_kiem("mo_ta_ca", "suy_luan", "Giới hạn suy luận của một người bệnh", "thong_tin",
                    "mô tả, không kiểm định",
                    ghi_chu="liên hệ can thiệp — diễn tiến là giả thuyết (Murad 2018, PMID 29420178)"))
    return ra


def _delphi(dt: dict) -> List[Dict[str, Any]]:
    """Đồng thuận Delphi (họ «delphi», `mo_hinh_delphi.phan_tich`, 16/12/2026 — loại 4/23). Bộ máy chỉ TỔNG HỢP điểm
    chấm theo định nghĩa đồng thuận định trước — không có mô hình để kiểm giả định. Ba mục: phần trăm phản hồi vòng cuối
    so với số được mời (ACCORD mục R3 — dưới 70% ⇒ «can_nhac»: người rời hội đồng có thể khác ý kiến), mục đổi phân
    loại ở vòng cuối (chưa ổn định — Diamond 2014 coi ổn định là tiêu chí dừng) và giới hạn suy luận (hội đồng chọn có
    chủ đích). Số liệu từ kết quả bộ máy — không tính lại."""
    vong = dt.get("vong") or []
    cuoi = vong[-1] if vong else {}
    tl = cuoi.get("ty_le_phan_hoi")
    ra = [_kiem("delphi", "phan_hoi_vong_cuoi", "Phần trăm phản hồi vòng cuối so với số được mời",
                "chua_do" if tl is None else ("dat" if tl >= 0.70 else "thong_tin"),
                "chưa có số được mời" if tl is None
                else f"{cuoi.get('n_phan_hoi')}/{dt.get('n_moi')} ({tl * 100:.1f}%)",
                ghi_chu="mốc thường dùng ≥ 70%; dưới mốc ⇒ bàn sai lệch do bỏ cuộc ở phần hạn chế (ACCORD 2024 mục "
                        "R3 — Gattrell 2024, PMID 38261576)")]
    doi = int(dt.get("so_doi_trang_thai_cuoi") or 0)
    ra.append(_kiem("delphi", "on_dinh", "Mục đổi phân loại ở vòng cuối", "dat" if doi == 0 else "thong_tin",
                    f"{doi}/{dt.get('so_muc')} mục",
                    ghi_chu="mục đổi phân loại giữa hai vòng cuối là chưa ổn định ⇒ báo cáo rõ, không coi là đồng "
                            "thuận vững (Diamond 2014, PMID 24581294)"))
    ra.append(_kiem("delphi", "suy_luan", "Giới hạn suy luận của hội đồng chọn có chủ đích", "thong_tin",
                    "tổng hợp mô tả, không kiểm định",
                    ghi_chu="đồng thuận là ý kiến chuyên gia, không phải chứng cứ hiệu quả (ACCORD 2024)"))
    return ra


def _gop_mang_luoi(dt: dict) -> List[Dict[str, Any]]:
    """Gộp mạng lưới (họ «gop_mang_luoi», `mo_hinh_gop_mang_luoi.phan_tich`, 11/12/2026 — YC-06). Giả định NHẤT QUÁN
    (chứng cứ trực tiếp và gián tiếp ước lượng cùng một hiệu ứng) kiểm được gián tiếp: Q giữa thiết kế (thiết kế × điều
    trị — Higgins 2012) và tách nút (Dias 2010; công suất thấp — không có ý nghĩa không chứng minh nhất quán). Giả định
    BẮC CẦU (phân bố biến điều chỉnh hiệu ứng tương đương giữa các so sánh) KHÔNG kiểm định được bằng thống kê — đánh
    giá bằng so sánh đặc điểm nghiên cứu theo từng so sánh (Salanti 2012). Không đồng nhất dùng chung τ² cho cả mạng
    lưới (Rücker 2012). Số liệu từ kết quả bộ máy — không tính lại."""
    kd = dt.get("khong_dong_nhat") if isinstance(dt.get("khong_dong_nhat"), dict) else {}
    kn = dt.get("khong_nhat_quan") if isinstance(dt.get("khong_nhat_quan"), dict) else {}
    ra: List[Dict[str, Any]] = []
    ten = "Nhất quán toàn mạng lưới — Q giữa thiết kế (thiết kế × điều trị, Higgins 2012)"
    pg = _p(kn.get("p_giua"))
    if pg is None:
        ra.append(_kiem("gop_mang_luoi", "nhat_quan", ten, "chua_do",
                        ghi_chu="mạng lưới không có vòng (bậc tự do giữa thiết kế = 0) — không kiểm được nhất quán"))
    else:
        gt = f"Q giữa thiết kế = {_so(_p(kn.get('Q_giua')), 2)} (df {kn.get('df_giua')}), {_chu_p(pg)}"
        ra.append(_kiem("gop_mang_luoi", "nhat_quan", ten, "dat", gt,
                        ghi_chu="không có bằng chứng không nhất quán — công suất thấp, không chứng minh nhất quán")
                  if pg >= NGUONG_P else
                  _kiem("gop_mang_luoi", "nhat_quan", ten, "vi_pham", gt, None, None,
                        "chứng cứ trực tiếp và gián tiếp lệch nhau — báo cáo cạnh ước lượng trực tiếp, tìm nguồn gốc "
                        "(biến điều chỉnh hiệu ứng); không tự đổi mô hình"))
    tn = [t for t in kn.get("tach_nut") or [] if isinstance(t, dict)]
    ten = "Tách nút — trực tiếp so với gián tiếp ở từng so sánh có cả hai nguồn (Dias 2010)"
    if not tn:
        ra.append(_kiem("gop_mang_luoi", "tach_nut", ten, "chua_do", ghi_chu="không so sánh nào có cả hai nguồn"))
    else:
        lech = [t for t in tn if (_p(t.get("p")) or 1) < NGUONG_P]
        gt = f"{len(lech)}/{len(tn)} so sánh lệch có ý nghĩa (p nhỏ nhất {_so(min(_p(t.get('p')) or 1 for t in tn))})"
        ra.append(_kiem("gop_mang_luoi", "tach_nut", ten, "dat" if not lech else "vi_pham", gt, None, None,
                        "" if not lech else "so sánh lệch: " + ", ".join(str(t.get("so_sanh")) for t in lech)))
    ten = "Không đồng nhất trong mạng lưới — Q toàn mạng lưới, τ² chung (Rücker 2012)"
    pq = _p(kd.get("p"))
    if pq is None:
        ra.append(_kiem("gop_mang_luoi", "khong_dong_nhat", ten, "chua_do", ghi_chu="bậc tự do = 0"))
    else:
        gt = (f"Q = {_so(_p(kd.get('Q')), 2)} (df {kd.get('df')}), {_chu_p(pq)}; τ² = {_so(_p(kd.get('tau2')), 4)}, "
              f"I² = {_so(100 * (_p(kd.get('I2')) or 0), 1)}%")
        ra.append(_kiem("gop_mang_luoi", "khong_dong_nhat", ten, "dat" if pq >= NGUONG_P_Q_GOP else "thong_tin", gt,
                        ghi_chu="mô hình hiệu ứng ngẫu nhiên (τ² chung) — không đồng nhất đã vào KTC"))
    ra.append(_kiem("gop_mang_luoi", "bac_cau", "Giả định bắc cầu (transitivity)", "thong_tin",
                    "không kiểm định bằng thống kê",
                    ghi_chu="so sánh phân bố biến điều chỉnh hiệu ứng giữa các so sánh trực tiếp (bảng đặc điểm từng "
                            "nghiên cứu — PRISMA-NMA S2; Salanti 2012)"))
    return ra


def _n_cua_1(dt: dict) -> List[Dict[str, Any]]:
    """Loạt thử nghiệm N-of-1 (họ «n_cua_1», `mo_hinh_n_cua_1.phan_tich`, 11/12/2026 — YC-06). Phép thử t gộp giả định
    trung bình từng người phân phối chuẩn (Shapiro–Wilk của bộ máy); bác bỏ ⇒ bộ máy G6 CHƯA chạy phép thay thế
    (Wilcoxon dấu-hạng) ⇒ vi phạm không có cách xử lý (chặn, không tự đổi phép kiểm — như t ghép cặp). KTC từng người
    cần ≥ 2 chu kỳ (bậc tự do k − 1); hiệu ứng mang sang và giai đoạn trong chu kỳ do THIẾT KẾ xử lý (rửa thải, đo cuối
    giai đoạn — SPENT 2019), không kiểm định làm bước chọn mô hình. Số liệu từ kết quả bộ máy — không tính lại."""
    ten = "Phân phối chuẩn của trung bình từng người (t một mẫu gộp)"
    sw = dt.get("shapiro") if isinstance(dt.get("shapiro"), dict) else {}
    p = _p(sw.get("p"))
    if p is None:
        ra = [_kiem("n_cua_1", "chuan_tb_nguoi", ten, "chua_do", ghi_chu="dưới 3 người hoặc tóm tắt không có "
                                                                          "Shapiro–Wilk")]
    elif p >= NGUONG_P:
        ra = [_kiem("n_cua_1", "chuan_tb_nguoi", ten, "dat", f"Shapiro–Wilk W = {_so(sw.get('W'), 3)}, {_chu_p(p)}")]
    else:
        ra = [_kiem("n_cua_1", "chuan_tb_nguoi", ten, "vi_pham", f"Shapiro–Wilk W = {_so(sw.get('W'), 3)}, {_chu_p(p)}",
                    None, None, ghi_chu="bộ máy G6 chưa chạy Wilcoxon dấu-hạng — không tự đổi phép kiểm")]
    pb = dt.get("phan_bo_so_chu_ky") if isinstance(dt.get("phan_bo_so_chu_ky"), dict) else {}
    mot = int(pb.get("1") or 0)
    ra.append(_kiem("n_cua_1", "so_chu_ky", "Số chu kỳ hoàn thành mỗi người (KTC từng người cần ≥ 2 chu kỳ)",
                    "dat" if not mot else "thong_tin",
                    ", ".join(f"{k} chu kỳ: {v} người" for k, v in pb.items()) or "—",
                    ghi_chu="người chỉ có 1 chu kỳ vào ước lượng gộp nhưng không có KTC riêng" if mot else ""))
    ra.append(_kiem("n_cua_1", "mang_sang", "Hiệu ứng mang sang và giai đoạn trong chu kỳ", "thong_tin",
                    "xử lý bằng thiết kế", ghi_chu="rửa thải và đo cuối giai đoạn (SPENT 2019); không kiểm định mang "
                                                   "sang làm bước chọn mô hình"))
    return ra


def _ban_do(dt: dict) -> List[Dict[str, Any]]:
    """Bản đồ chứng cứ của tổng quan phạm vi (họ «ban_do», `mo_hinh_ban_do.phan_tich`, 11/12/2026 — YC-06). Đếm MÔ TẢ —
    không mô hình, không kiểm định, không gộp hiệu ứng ⇒ không có giả định phân phối để kiểm. Hai điều cần báo: KTC
    Wilson giữ độ phủ cả khi n nhỏ/tỷ lệ gần 0–1 (Wilson 1927); nguồn THIẾU mã nhóm bị loại khỏi mẫu số — báo số thiếu
    để người đọc thấy mẫu số thật (PRISMA-ScR mục 10–11, Tricco 2018). Số liệu từ tóm tắt — không tính lại."""
    n, thieu = dt.get("n_nguon"), dt.get("n_thieu")
    ra = [_kiem("ban_do", "mo_ta", "Đếm mô tả + KTC Wilson (không mô hình, không kiểm định, không gộp hiệu ứng)",
                "dat", f"{n} nguồn, {dt.get('so_nhom')} nhóm",
                ghi_chu="KTC điểm số Wilson giữ độ phủ khi n nhỏ hoặc tỷ lệ gần 0/1 — không cần xấp xỉ chuẩn")]
    if isinstance(thieu, int):
        ra.append(_kiem("ban_do", "day_du_ma", "Nguồn thiếu mã nhóm (loại khỏi mẫu số)",
                        "dat" if thieu == 0 else "thong_tin", f"{thieu}/{(n or 0) + thieu} nguồn thiếu",
                        ghi_chu="mẫu số tỷ lệ = số nguồn có mã; số thiếu báo kèm bảng"))
    ch = dt.get("bang_cheo") if isinstance(dt.get("bang_cheo"), dict) else {}
    if ch:
        ra.append(_kiem("ban_do", "o_trong", "Ô trống của bảng chéo (khoảng trống chứng cứ — mô tả, không suy luận)",
                        "thong_tin", f"{ch.get('so_o_trong')}/{ch.get('so_o')} ô",
                        ghi_chu="ô trống là chỗ CHƯA có nguồn trong mẫu đã tìm — không phải bằng chứng «không có tác "
                                "dụng»"))
    return ra


def _mr(dt: dict) -> List[Dict[str, Any]]:
    """Ngẫu nhiên Mendel hai mẫu (họ «mr», `mo_hinh_mr.phan_tich`, 10/12/2026 — YC-06). Ba giả định biến công cụ: LIÊN
    QUAN kiểm được (F từng SNP; ngưỡng quy ước 10 không bảo đảm hết chệch — Burgess & Thompson 2011); ĐỘC LẬP và LOẠI
    TRỪ không kiểm định trực tiếp được — dữ liệu chỉ cho dấu hiệu gián tiếp: hệ số chặn MR-Egger (đa hiệu có hướng —
    Bowden 2015) và Q Cochran (không đồng nhất giữa các tỷ số Wald). I²GX (Bowden 2016) là giả định NOME của chính
    MR-Egger. Số liệu từ tóm tắt — không tính lại."""
    f = dt.get("f") if isinstance(dt.get("f"), dict) else {}
    i_ = dt.get("ivw") if isinstance(dt.get("ivw"), dict) else {}
    e_ = dt.get("egger") if isinstance(dt.get("egger"), dict) else {}
    ra: List[Dict[str, Any]] = []
    ten = "Giả định liên quan — thống kê F từng SNP ≥ 10 (ngưỡng quy ước; chệch công cụ yếu: Burgess & Thompson 2011)"
    fmin, ftb = _p(f.get("min")), _p(f.get("tb"))
    if fmin is None:
        ra.append(_kiem("mr", "lien_quan", ten, "chua_do", ghi_chu="tóm tắt không có F từng SNP"))
    else:
        gt = f"F thấp nhất {_so(fmin, 1)}, trung bình {_so(ftb, 1)}; {f.get('so_duoi_10')} SNP có F < 10"
        ra.append(_kiem("mr", "lien_quan", ten, "dat", gt) if fmin >= 10 else
                  _kiem("mr", "lien_quan", ten, "vi_pham", gt, None, None,
                        "công cụ yếu ⇒ ước lượng hai mẫu chệch về 0; bỏ SNP yếu hoặc báo độ nhạy không có chúng "
                        "phải định trước ở SAP"))
    ten = "Đa hiệu có hướng — hệ số chặn MR-Egger = 0 (Bowden 2015)"
    pc = _p(e_.get("p_chan"))
    if pc is None:
        ra.append(_kiem("mr", "da_hieu", ten, "chua_do", ghi_chu="tóm tắt không có hệ số chặn MR-Egger"))
    else:
        gt = f"hệ số chặn {_so(_p(e_.get('chan')), 4)}, {_chu_p(pc)}"
        ra.append(_kiem("mr", "da_hieu", ten, "dat", gt, ghi_chu="không có bằng chứng đa hiệu có hướng")
                  if pc >= NGUONG_P else
                  _kiem("mr", "da_hieu", ten, "vi_pham", gt, None, None,
                        "IVW có thể chệch do đa hiệu có hướng — ưu tiên MR-Egger/trung vị có trọng số phải định "
                        "trước ở SAP"))
    ten = "Không đồng nhất giữa các tỷ số Wald — Q Cochran"
    pq = _p(i_.get("p_q"))
    if pq is None:
        ra.append(_kiem("mr", "khong_dong_nhat", ten, "chua_do", ghi_chu="tóm tắt không có Q"))
    else:
        gt = f"Q = {_so(_p(i_.get('q')), 2)} (df {i_.get('df')}), {_chu_p(pq)}, I² = {_so(_p(i_.get('i2_pct')), 1)}%"
        ra.append(_kiem("mr", "khong_dong_nhat", ten, "dat" if pq >= NGUONG_P else "thong_tin", gt,
                        ghi_chu="IVW dùng sai số tác động ngẫu nhiên nhân tính — không đồng nhất đã vào KTC"))
    ten = "Giả định NOME của MR-Egger — I²GX ≥ 0,9 (Bowden 2016)"
    i2 = _p(e_.get("i2_gx"))
    if i2 is None:
        ra.append(_kiem("mr", "nome", ten, "chua_do", ghi_chu="tóm tắt không có I²GX"))
    else:
        ra.append(_kiem("mr", "nome", ten, "dat", _so(i2, 3)) if i2 >= 0.9 else
                  _kiem("mr", "nome", ten, "vi_pham", _so(i2, 3), None, None,
                        "MR-Egger chệch về 0 khi I²GX thấp (hiệu chỉnh SIMEX — Bowden 2016); IVW và trung vị không "
                        "cần giả định này"))
    ra.append(_kiem("mr", "doc_lap_loai_tru", "Giả định độc lập và loại trừ (không kiểm định trực tiếp được)",
                    "thong_tin", ghi_chu="dữ liệu chỉ cho dấu hiệu gián tiếp (hệ số chặn, Q, so sánh ba phương pháp); "
                                         "lập luận sinh học và tra cứu liên quan của SNP ở phần bàn luận"))
    return ra


def _mot_nhanh(dt: dict) -> List[Dict[str, Any]]:
    """Thử nghiệm một nhánh (họ «mot_nhanh», `mo_hinh_mot_nhanh.phan_tich`, 08/12/2026). Phép thử nhị thức CHÍNH XÁC —
    không có giả định phân phối tiệm cận để kiểm; thiết kế hai giai đoạn: quy tắc dừng đã khoá được tuân thủ (bộ máy
    TỪ CHỐI chạy khi số người giai đoạn 1 khác n1 hoặc dừng/đi tiếp sai quy tắc — có kết quả nghĩa là đã đạt)."""
    ra = [_kiem("mot_nhanh", "chinh_xac", "Phép thử nhị thức chính xác (không dựa xấp xỉ chuẩn)", "dat",
                f"n = {dt.get('n')}, x = {dt.get('x')}", ghi_chu="phân phối nhị thức chính xác — không cần cỡ mẫu lớn")]
    if dt.get("thiet_ke") == "hai_giai_doan_simon":
        tk = dt.get("tham_so_thiet_ke") or {}
        ra.append(_kiem("mot_nhanh", "quy_tac_dung", "Tuân thủ quy tắc dừng Simon đã khoá", "dat",
                        f"x1 = {dt.get('x1')}, r1 = {tk.get('r1')} — "
                        + ("dừng sau giai đoạn 1" if dt.get("dung_giai_doan_1") else "tuyển tiếp giai đoạn 2"),
                        ghi_chu="bộ máy từ chối khi số người giai đoạn 1 ≠ n1 hoặc dừng/đi tiếp sai quy tắc"))
    return ra


def _nhi_thuc_am(dt: dict) -> List[Dict[str, Any]]:
    """Nhị thức âm (họ «nhi_thuc_am», `mo_hinh_nhi_thuc_am.phan_tich`). Số liệu từ tóm tắt — không tính lại."""
    ra: List[Dict[str, Any]] = []
    ten = f"Số biến cố trên hệ số (EPV ≥ {NGUONG_EPV}, Peduzzi 1995)"
    epv = _p(dt.get("epv"))
    if epv is None:
        ra.append(_kiem("nhi_thuc_am", "epv", ten, "chua_do", ghi_chu="tóm tắt không ghi EPV"))
    elif epv >= NGUONG_EPV:
        ra.append(_kiem("nhi_thuc_am", "epv", ten, "dat", _so(epv, 1)))
    else:
        ra.append(_kiem("nhi_thuc_am", "epv", ten, "vi_pham", _so(epv, 1), None, None,
                        "hệ số có thể lệch, KTC sai độ phủ — bộ máy không tự bỏ hiệp biến; SAP định quy tắc giảm"))
    qpt = dt.get("qua_phan_tan") if isinstance(dt.get("qua_phan_tan"), dict) else {}
    ten = "Quá phân tán so với Poisson (tỷ số hợp lý, α = 0 trên biên — ½χ²₁)"
    p, lr = _p(qpt.get("p")), _p(qpt.get("lr"))
    if p is None or lr is None:
        ra.append(_kiem("nhi_thuc_am", "qua_phan_tan", ten, "chua_do",
                        ghi_chu="tóm tắt không có kiểm định nhị thức âm so với Poisson"))
    else:
        gt = (f"LR = {_so(lr, 2)}, p {'< 0,0001' if p < 1e-4 else '= ' + _so(p)}; "
              f"α = {_so(_p(dt.get('alpha')), 4)}")
        ra.append(_kiem("nhi_thuc_am", "qua_phan_tan", ten, "dat", gt) if p < NGUONG_P else
                  _kiem("nhi_thuc_am", "qua_phan_tan", ten, "thong_tin", gt,
                        ghi_chu="quá phân tán nhỏ — nhị thức âm chứa Poisson nên ước lượng vẫn đúng (gần Poisson)"))
    s0 = dt.get("so_0") if isinstance(dt.get("so_0"), dict) else {}
    qs, kv = s0.get("quan_sat"), _p(s0.get("ky_vong"))
    if isinstance(qs, int) and not isinstance(qs, bool) and kv is not None:
        ra.append(_kiem("nhi_thuc_am", "so_0", "Số người 0 biến cố: quan sát so với kỳ vọng theo mô hình", "thong_tin",
                        f"quan sát {qs} · kỳ vọng {_so(kv, 1)}",
                        ghi_chu="dư số 0 rõ ⇒ cân nhắc mô hình zero-inflated/hurdle — ngoài phạm vi bộ máy, SAP định "
                                "trước nếu cần"))
    return ra


def _dong_thuan(dt: dict) -> List[Dict[str, Any]]:
    """Đồng thuận hai phương pháp đo (họ «dong_thuan», `mo_hinh_dong_thuan.phan_tich`). Số liệu từ tóm tắt — không
    tính lại."""
    ra: List[Dict[str, Any]] = []
    ct = dt.get("chech_ty_le") if isinstance(dt.get("chech_ty_le"), dict) else {}
    ten = "Không chệch tỷ lệ — hiệu không phụ thuộc độ lớn (hồi quy hiệu theo trung bình, Bland & Altman 1999)"
    p, doc = _p(ct.get("p")), _p(ct.get("do_doc"))
    if p is None or doc is None:
        ra.append(_kiem("dong_thuan", "chech_ty_le", ten, "chua_do", ghi_chu="tóm tắt không có kiểm định chệch tỷ lệ"))
    else:
        gt = f"độ dốc {_so(doc)}, p {'< 0,0001' if p < 1e-4 else '= ' + _so(p)}"
        ra.append(_kiem("dong_thuan", "chech_ty_le", ten, "dat", gt) if p >= NGUONG_P else
                  _kiem("dong_thuan", "chech_ty_le", ten, "vi_pham", gt, None, None,
                        "giới hạn đồng thuận đơn có thể sai lệch — biến đổi log/giới hạn theo hồi quy phải định trước "
                        "ở SAP; bộ máy không tự đổi phương pháp"))
    ten = "Phân phối chuẩn của hiệu hai phép đo (Shapiro–Wilk)"
    if "chuan_hieu" not in dt:
        ra.append(_kiem("dong_thuan", "chuan_hieu", ten, "chua_do", ghi_chu="tóm tắt không có kiểm định chuẩn"))
    elif not isinstance(dt.get("chuan_hieu"), dict):
        ra.append(_kiem("dong_thuan", "chuan_hieu", ten, "thong_tin",
                        ghi_chu="Shapiro–Wilk không áp dụng (n > 5000) — xem biểu đồ Bland–Altman"))
    else:
        pw = _p(dt["chuan_hieu"].get("p"))
        if pw is None:
            ra.append(_kiem("dong_thuan", "chuan_hieu", ten, "chua_do", ghi_chu="tóm tắt thiếu p Shapiro–Wilk"))
        else:
            gt = f"W = {_so(_p(dt['chuan_hieu'].get('w')))}, p {'< 0,0001' if pw < 1e-4 else '= ' + _so(pw)}"
            ra.append(_kiem("dong_thuan", "chuan_hieu", ten, "dat", gt) if pw >= NGUONG_P else
                      _kiem("dong_thuan", "chuan_hieu", ten, "thong_tin", gt,
                            ghi_chu="hiệu không chuẩn — độ phủ thực của giới hạn 95% có thể lệch; xem biểu đồ"))
    ngl = dt.get("ngoai_gioi_han") if isinstance(dt.get("ngoai_gioi_han"), dict) else {}
    if isinstance(ngl.get("so"), int) and isinstance(dt.get("n"), int):
        ra.append(_kiem("dong_thuan", "ngoai_gioi_han", "Số hiệu nằm ngoài giới hạn đồng thuận 95%", "thong_tin",
                        f"{ngl['so']}/{dt['n']}", ghi_chu="kỳ vọng khoảng 5% nếu hiệu phân phối chuẩn"))
    return ra


def _diem_xu_huong(dt: dict) -> List[Dict[str, Any]]:
    """Điểm xu hướng IPTW (họ «diem_xu_huong», `mo_hinh_diem_xu_huong.phan_tich`). Số liệu từ tóm tắt — không tính
    lại."""
    import mo_hinh_diem_xu_huong as MDX  # noqa: PLC0415

    ra: List[Dict[str, Any]] = []
    nguong = _p(dt.get("smd_nguong")) or MDX.SMD_NGUONG
    ten = f"Cân bằng hiệp biến sau trọng số (|SMD| < {_so(nguong, 2)}, Austin 2009)"
    cb = [x for x in dt.get("can_bang") or [] if isinstance(x, dict) and _p(x.get("smd_sau")) is not None]
    smax = _p(dt.get("smd_max_sau"))
    if smax is None or not cb:
        ra.append(_kiem("diem_xu_huong", "can_bang", ten, "chua_do", ghi_chu="tóm tắt không có SMD sau "
                                                                              "trọng số"))
    else:
        lech = [str(x.get("bien")) for x in cb if abs(float(x["smd_sau"])) >= nguong]
        gt = f"|SMD| lớn nhất {_so(smax, 3)} trên {len(cb)} hiệp biến"
        ra.append(_kiem("diem_xu_huong", "can_bang", ten, "dat", gt) if not lech else
                  _kiem("diem_xu_huong", "can_bang", ten, "vi_pham", gt, None, None,
                        f"còn lệch: {', '.join(lech)} — mô hình điểm xu hướng phải đặc tả lại theo SAP (tương tác, "
                        "bậc hai); bộ máy không tự đổi mô hình"))
    dxh = dt.get("diem_xu_huong") if isinstance(dt.get("diem_xu_huong"), dict) else {}
    tsw = dt.get("trong_so") if isinstance(dt.get("trong_so"), dict) else {}
    ess = tsw.get("ess") if isinstance(tsw.get("ess"), dict) else {}
    ngoai = dxh.get("ngoai_khoang")
    if isinstance(ngoai, int) and not isinstance(ngoai, bool):
        ra.append(_kiem("diem_xu_huong", "chong_lan", "Chồng lấn điểm xu hướng (tính dương) và cỡ mẫu hiệu dụng",
                        "thong_tin", (f"{ngoai} người" if ngoai else "không người nào")
                        + f" ngoài khoảng chung; cỡ mẫu hiệu dụng nhóm 1 "
                        f"{_so(_p(ess.get('1')), 1)}, nhóm 0 {_so(_p(ess.get('0')), 1)}; trọng số lớn nhất "
                        f"{_so(_p(tsw.get('max')), 2)}",
                        ghi_chu="người ngoài vùng chồng lấn có trọng số dựa vào ngoại suy — đọc cùng cảnh báo của "
                                "bộ máy" if ngoai else "mọi người nằm trong vùng chồng lấn"))
    return ra


def _canh_tranh(dt: dict) -> List[Dict[str, Any]]:
    """Nguy cơ cạnh tranh (họ «canh_tranh», `mo_hinh_canh_tranh.phan_tich`). Số liệu từ tóm tắt — không tính lại."""
    import mo_hinh_canh_tranh as MCT  # noqa: PLC0415

    ra: List[Dict[str, Any]] = []
    tl = dt.get("ti_le") if isinstance(dt.get("ti_le"), dict) else {}
    ten = "Hazard dưới phân phối tỷ lệ theo nhóm (nhóm × log t, Fine–Gray)"
    p = _p(tl.get("p"))
    if p is None:
        ra.append(_kiem("canh_tranh", "ti_le_duoi_phan_phoi", ten, "chua_do",
                        ghi_chu=str(tl.get("ly_do") or "tóm tắt không có kiểm định nhóm × log t")))
    else:
        gt = f"hệ số {_so(_p(tl.get('uoc')), 4)}, {_chu_p(p)}"
        ra.append(_kiem("canh_tranh", "ti_le_duoi_phan_phoi", ten, "dat", gt) if p >= NGUONG_P else
                  _kiem("canh_tranh", "ti_le_duoi_phan_phoi", ten, "vi_pham", gt, "cox_thoi_gian", None,
                        "sHR của nhóm đổi theo thời gian — bộ máy G6 chưa chạy hệ số thay đổi theo thời gian"))
    ten = f"Số biến cố quan tâm trên hệ số (EPV ≥ {MCT.EPV_TOI_THIEU}, Peduzzi 1995)"
    epv = _p(dt.get("epv"))
    if epv is None:
        ra.append(_kiem("canh_tranh", "epv", ten, "chua_do", ghi_chu="tóm tắt không ghi EPV"))
    elif epv >= MCT.EPV_TOI_THIEU:
        ra.append(_kiem("canh_tranh", "epv", ten, "dat", _so(epv, 1)))
    else:
        ra.append(_kiem("canh_tranh", "epv", ten, "vi_pham", _so(epv, 1), None, None,
                        "hệ số có thể lệch, KTC sai độ phủ — bộ máy không tự bỏ hiệp biến; SAP định quy tắc giảm"))
    dem = ((dt.get("dem") or {}).get("tong") or {}) if isinstance(dt.get("dem"), dict) else {}
    if dem.get("canh_tranh") == 0:
        ra.append(_kiem("canh_tranh", "co_canh_tranh", "Có biến cố cạnh tranh", "thong_tin", "0 biến cố cạnh tranh",
                        ghi_chu="Fine–Gray trùng Cox thường — phân tích nguy cơ cạnh tranh không cần cho dữ liệu này"))
    return ra


def _ca_thuan_tap(dt: dict) -> List[Dict[str, Any]]:
    """Ca–thuần tập (họ «ca_thuan_tap», `mo_hinh_ca_thuan_tap.phan_tich`) — 17/12/2026, loại 8/23. Số liệu từ tóm tắt —
    không tính lại. Ba kiểm theo Sharp 2014 (PMID 24972092): hazard tỷ lệ của nhóm trong mô hình có trọng số, đủ ca
    trên hệ số, và có ca ngoài tiểu thuần tập (mọi ca của thuần tập nguồn phải được xác định)."""
    import mo_hinh_ca_thuan_tap as MCTT  # noqa: PLC0415

    ra: List[Dict[str, Any]] = []
    tl = dt.get("ti_le") if isinstance(dt.get("ti_le"), dict) else {}
    ten = "Hazard tỷ lệ theo nhóm (nhóm × log t trong Cox có trọng số, Wald vững)"
    p = _p(tl.get("p"))
    if p is None:
        ra.append(_kiem("ca_thuan_tap", "nguy_co_ty_le", ten, "chua_do",
                        ghi_chu=str(tl.get("ly_do") or "tóm tắt không có kiểm định nhóm × log t")))
    else:
        gt = f"hệ số {_so(_p(tl.get('uoc')), 4)}, {_chu_p(p)}"
        ra.append(_kiem("ca_thuan_tap", "nguy_co_ty_le", ten, "dat", gt) if p >= NGUONG_P else
                  _kiem("ca_thuan_tap", "nguy_co_ty_le", ten, "vi_pham", gt, "cox_thoi_gian", None,
                        "HR của nhóm đổi theo thời gian — một HR là trung bình có trọng số; bộ máy G6 chưa chạy hệ số "
                        "thay đổi theo thời gian cho ca–thuần tập"))
    ten = f"Số ca trên hệ số (EPV ≥ {MCTT.EPV_TOI_THIEU}, Peduzzi 1995)"
    epv = _p(dt.get("epv"))
    if epv is None:
        ra.append(_kiem("ca_thuan_tap", "epv", ten, "chua_do", ghi_chu="tóm tắt không ghi EPV"))
    elif epv >= MCTT.EPV_TOI_THIEU:
        ra.append(_kiem("ca_thuan_tap", "epv", ten, "dat", _so(epv, 1)))
    else:
        ra.append(_kiem("ca_thuan_tap", "epv", ten, "vi_pham", _so(epv, 1), None, None,
                        "hệ số có thể lệch, KTC sai độ phủ — bộ máy không tự bỏ hiệp biến; SAP định quy tắc giảm"))
    a, ngoai = _p(dt.get("ty_le_chon")), dt.get("n_ca_ngoai")
    if ngoai == 0:
        ra.append(_kiem("ca_thuan_tap", "ca_ngoai", "Có ca ngoài tiểu thuần tập", "thong_tin", "0 ca ngoài",
                        ghi_chu="mẫu chỉ gồm tiểu thuần tập — kiểm lại việc xác định MỌI ca của thuần tập nguồn "
                                "(Sharp 2014); Prentice và Barlow trùng Cox trên mẫu ngẫu nhiên"))
    elif a is not None:
        ra.append(_kiem("ca_thuan_tap", "ty_le_chon", "Tỷ lệ chọn tiểu thuần tập α", "thong_tin",
                        f"{_so(100 * a, 1)}%", ghi_chu="trọng số Barlow = 1/α; tỷ suất biến cố theo nhóm nhân 1/α"))
    return ra


def _sccs(dt: dict) -> List[Dict[str, Any]]:
    """Chuỗi ca tự đối chứng (họ «sccs», `mo_hinh_sccs.phan_tich`) — 17/12/2026, loại 10/23. Số liệu từ tóm tắt —
    không tính lại. Ba kiểm theo Whitaker 2006 (PMID 16220518) và Petersen 2016 (PMID 27618829): phơi nhiễm không phụ
    thuộc biến cố (IRR cửa sổ trước phơi nhiễm), đủ biến cố trong cửa sổ nguy cơ cho KTC Wald, và số ca mang thông tin
    (ca không phơi nhiễm trong giai đoạn quan sát không góp vào IRR)."""
    import mo_hinh_sccs as MSC  # noqa: PLC0415

    ra: List[Dict[str, Any]] = []
    kt = dt.get("kiem_truoc") if isinstance(dt.get("kiem_truoc"), dict) else {}
    ten = (f"Phơi nhiễm không phụ thuộc biến cố (IRR cửa sổ {kt.get('do_dai')} ngày trước phơi nhiễm, Farrington "
           "1995)")
    p = _p(kt.get("p"))
    if p is None:
        ra.append(_kiem("sccs", "phoi_nhiem_phu_thuoc", ten, "chua_do",
                        ghi_chu=str(kt.get("ly_do") or "tóm tắt không có kiểm cửa sổ trước phơi nhiễm")))
    else:
        ci = kt.get("irr_ci_95") or [None, None]
        gt = f"IRR {_so(_p(kt.get('irr')))} (KTC 95% {_so(_p(ci[0]))}–{_so(_p(ci[1]))}), {_chu_p(p)}"
        hn = kt.get("nguy_co") if isinstance(kt.get("nguy_co"), dict) else {}
        hci = hn.get("irr_ci_95") or [None, None]
        da = "sccs_cua_so_truoc" if _p(hn.get("irr")) is not None else None
        ra.append(_kiem("sccs", "phoi_nhiem_phu_thuoc", ten, "dat", gt) if p >= NGUONG_P else
                  _kiem("sccs", "phoi_nhiem_phu_thuoc", ten, "vi_pham", gt, "sccs_cua_so_truoc", da,
                        "tỷ suất ngay trước phơi nhiễm khác thời gian đối chứng — gợi ý biến cố làm hoãn hoặc thúc đẩy "
                        "phơi nhiễm; ước lượng dùng là IRR cửa sổ nguy cơ của mô hình có cửa sổ trước tách riêng"
                        + (f": {_so(_p(hn.get('irr')))} (KTC 95% {_so(_p(hci[0]))}–{_so(_p(hci[1]))})" if da else
                           " — mô hình đó không ước lượng được")))
    bc = ((dt.get("dem") or {}).get("nguy_co") or {}).get("bien_co") if isinstance(dt.get("dem"), dict) else None
    ten = f"Số biến cố trong cửa sổ nguy cơ (≥ {MSC.BIEN_CO_TOI_THIEU} cho KTC Wald)"
    if not isinstance(bc, (int, float)):
        ra.append(_kiem("sccs", "bien_co_cua_so", ten, "chua_do", ghi_chu="tóm tắt không ghi số biến cố theo khoảng"))
    elif bc >= MSC.BIEN_CO_TOI_THIEU:
        ra.append(_kiem("sccs", "bien_co_cua_so", ten, "dat", str(int(bc))))
    else:
        ra.append(_kiem("sccs", "bien_co_cua_so", ten, "vi_pham", str(int(bc)), None, None,
                        "ít biến cố trong cửa sổ — KTC Wald có thể sai độ phủ; báo kèm số biến cố, không diễn giải "
                        "mạnh"))
    n, ntt = dt.get("n"), dt.get("n_thong_tin")
    if isinstance(n, int) and isinstance(ntt, int):
        ra.append(_kiem("sccs", "ca_mang_thong_tin", "Ca mang thông tin về IRR", "thong_tin", f"{ntt}/{n} ca",
                        ghi_chu="ca không có cả cửa sổ nguy cơ lẫn thời gian đối chứng trong giai đoạn quan sát không "
                                "góp vào IRR (Whitaker 2006)"))
    return ra


def _sinh_thai(dt: dict) -> List[Dict[str, Any]]:
    """Nghiên cứu sinh thái (họ «sinh_thai», `mo_hinh_sinh_thai.phan_tich`) — 17/12/2026, loại 11/23. Số liệu từ tóm
    tắt — không tính lại. Quá phân tán giữa khu vực (tỷ số hợp lý nhị thức âm so với Poisson — Gardner 1995, PMID
    7501743), đa cộng tuyến giữa phơi nhiễm và hiệp biến khu vực (VIF — Morgenstern 1995, PMID 7639884: phơi nhiễm và
    nhiễu cấp khu vực thường tương quan chặt) và số khu vực trên mỗi tham số (chỉ báo). Không viết «α = …» (G7-AUTO-06
    đối chiếu «α = số» với SAP §12) — báo θ."""
    import mo_hinh_sinh_thai as MST  # noqa: PLC0415

    ra: List[Dict[str, Any]] = []
    qpt = dt.get("qua_phan_tan") if isinstance(dt.get("qua_phan_tan"), dict) else {}
    ten = "Quá phân tán giữa khu vực so với Poisson (tỷ số hợp lý, tham số phân tán trên biên — ½χ²₁)"
    p, lr = _p(qpt.get("p")), _p(qpt.get("lr"))
    th = _p((dt.get("theta") or {}).get("uoc")) if isinstance(dt.get("theta"), dict) else None
    if p is None or lr is None:
        ra.append(_kiem("sinh_thai", "qua_phan_tan", ten, "chua_do",
                        ghi_chu="tóm tắt không có kiểm định nhị thức âm so với Poisson"))
    else:
        gt = (f"LR = {_so(lr, 2)}, p {'< 0,0001' if p < 1e-4 else '= ' + _so(p)}"
              + (f"; θ = {_so(th, 2)}" if th is not None else ""))
        ra.append(_kiem("sinh_thai", "qua_phan_tan", ten, "dat", gt) if p < NGUONG_P else
                  _kiem("sinh_thai", "qua_phan_tan", ten, "thong_tin", gt,
                        ghi_chu="quá phân tán giữa khu vực nhỏ — nhị thức âm chứa Poisson nên ước lượng vẫn đúng"))
    vifs = dt.get("vif") if isinstance(dt.get("vif"), dict) else {}
    ten = f"Đa cộng tuyến giữa phơi nhiễm và hiệp biến khu vực (VIF < {MST.VIF_CANH_BAO:g})"
    so_vif = {k: _p(v) for k, v in vifs.items() if _p(v) is not None}
    if not so_vif:
        ra.append(_kiem("sinh_thai", "vif", ten, "thong_tin" if not vifs else "chua_do",
                        ghi_chu="không có hiệp biến khu vực — mô hình một biến phơi nhiễm" if not vifs else
                        "tóm tắt không ghi VIF"))
    else:
        gt = " · ".join(f"{k} {_so(v, 2)}" for k, v in so_vif.items())
        cao = [k for k, v in so_vif.items() if v >= MST.VIF_CANH_BAO]
        ra.append(_kiem("sinh_thai", "vif", ten, "dat", gt) if not cao else
                  _kiem("sinh_thai", "vif", ten, "vi_pham", gt, None, None,
                        "sai số chuẩn của hệ số phơi nhiễm phình to; bộ máy không tự bỏ hiệp biến — SAP định quy tắc"))
    n, k = dt.get("n"), dt.get("so_tham_so")
    if isinstance(n, int) and isinstance(k, int) and k > 0:
        ra.append(_kiem("sinh_thai", "khu_vuc_moi_tham_so", "Số khu vực trên mỗi tham số của mô hình", "thong_tin",
                        f"{n} khu vực / {k} tham số = {_so(n / k, 1)}",
                        ghi_chu="chỉ báo — ít khu vực trên mỗi tham số làm hệ số kém ổn định"))
    return ra


def _giai_thua(dt: dict) -> List[Dict[str, Any]]:
    """Thử nghiệm giai thừa (họ «giai_thua», `mo_hinh_giai_thua.phan_tich`) — 17/12/2026, loại 13/23. Số liệu từ tóm
    tắt — không tính lại. Phần dư phân phối chuẩn (Shapiro–Wilk), phương sai bốn nhóm điều trị đồng nhất
    (Brown–Forsythe), mỗi nhóm điều trị đủ người, và giả định KHÔNG tương tác của phân tích giai thừa đặt cạnh ước lượng
    tương tác (CONSORT giai thừa 2023 mục 12a, 17a — Kahan 2023, PMID 38051324; Montgomery 2003, PMID 14633287)."""
    ra: List[Dict[str, Any]] = []
    gd = dt.get("gia_dinh") if isinstance(dt.get("gia_dinh"), dict) else {}
    for khoa, ma, ten, loi in (
            ("shapiro_p", "phan_du_chuan", "Phần dư mô hình giai thừa phân phối chuẩn (Shapiro–Wilk)",
             "phần dư lệch chuẩn — với cỡ mẫu lớn hiệu số trung bình vẫn vững; xử lý theo SAP §5"),
            ("bf_p", "dong_nhat_phuong_sai", "Phương sai kết cục bốn nhóm điều trị đồng nhất (Brown–Forsythe)",
             "phương sai khác nhau giữa các nhóm điều trị — xử lý theo SAP §5, bộ máy không tự đổi phương pháp")):
        p = _p(gd.get(khoa))
        if p is None:
            ra.append(_kiem("giai_thua", ma, ten, "chua_do",
                            ghi_chu="tóm tắt không có kiểm định này (quá 5000 người hoặc thiếu nhóm)"))
        else:
            gt = f"p {'< 0,0001' if p < 1e-4 else '= ' + _so(p)}"
            ra.append(_kiem("giai_thua", ma, ten, "dat", gt) if p >= NGUONG_P else
                      _kiem("giai_thua", ma, ten, "vi_pham", gt, None, None, loi))
    tt = ((dt.get("tuong_tac") or {}).get("uoc") or {}) if isinstance(dt.get("tuong_tac"), dict) else {}
    ten = "Giả định không tương tác của phân tích giai thừa đặt cạnh ước lượng tương tác A × B"
    ci = tt.get("ci_95") if isinstance(tt, dict) else None
    if not isinstance(ci, (list, tuple)) or len(ci) != 2:
        ra.append(_kiem("giai_thua", "khong_tuong_tac", ten, "chua_do", ghi_chu="tóm tắt không có ước lượng tương tác"))
    else:
        gt = f"tương tác {_so(_p(tt.get('uoc')), 3)} (KTC 95% {_so(_p(ci[0]), 3)} đến {_so(_p(ci[1]), 3)})"
        co_tt = (_p(ci[0]) or 0) > 0 or (_p(ci[1]) or 0) < 0
        ra.append(_kiem("giai_thua", "khong_tuong_tac", ten, "thong_tin", gt, None, None,
                        ("KTC của tương tác không chứa 0 — hiệu ứng của mỗi yếu tố phụ thuộc mức của yếu tố kia; bộ "
                         "máy GIỮ phân tích giai thừa định trước và báo kèm hiệu ứng theo mức của yếu tố kia")
                        if co_tt else ("KTC của tương tác chứa 0 nhưng thử nghiệm không đủ lực phát hiện tương tác — "
                                       "không kết luận là không có tương tác")))
    dem = dt.get("dem_nhom") if isinstance(dt.get("dem_nhom"), dict) else {}
    ten3 = "Mỗi nhóm điều trị đủ người (≥ 2 để ước lượng phương sai trong nhóm)"
    if not dem:
        ra.append(_kiem("giai_thua", "o_nhom", ten3, "chua_do", ghi_chu="tóm tắt không có số người theo nhóm điều trị"))
    else:
        gt = " · ".join(f"{m} = {dem[m]}" for m in ("00", "10", "01", "11") if m in dem)
        ra.append(_kiem("giai_thua", "o_nhom", ten3, "dat", gt))
    n, k = dt.get("n"), dt.get("so_tham_so")
    if isinstance(n, int) and isinstance(k, int) and k > 0:
        ra.append(_kiem("giai_thua", "nguoi_moi_tham_so", "Số người trên mỗi tham số của mô hình giai thừa",
                        "thong_tin", f"{n} người / {k} tham số = {_so(n / k, 1)}",
                        ghi_chu="chỉ báo — ít người trên mỗi tham số làm hệ số kém ổn định"))
    return ra


def _di_truyen(dt: dict) -> List[Dict[str, Any]]:
    """Liên quan di truyền (họ «di_truyen», `mo_hinh_lien_quan_di_truyen.phan_tich`) — 17/12/2026, loại 12/23. Số liệu
    từ tóm tắt — không tính lại. Cân bằng Hardy–Weinberg ở nhóm CHỨNG (STREGA 2009 mục 9c, PMID 19189221: lệch là dấu
    hiệu lỗi định kiểu gen hoặc phân tầng quần thể — kiểm định CHÍNH XÁC, Wigginton 2005), mô hình di truyền định trước
    (cộng tính) so với mô hình kiểu gen 2 bậc tự do, ô kiểu gen × nhóm nhỏ (xấp xỉ Wald) và số người trên mỗi tham
    số."""
    import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

    ra: List[Dict[str, Any]] = []
    hwe = dt.get("hwe_chung") if isinstance(dt.get("hwe_chung"), dict) else {}
    ten = (f"Cân bằng Hardy–Weinberg ở nhóm chứng (kiểm định chính xác, p ≥ {MLDT.HWE_CANH_BAO:g} — STREGA 9c)")
    p = _p(hwe.get("p_chinh_xac"))
    if p is None:
        ra.append(_kiem("di_truyen", "hardy_weinberg", ten, "chua_do",
                        ghi_chu="tóm tắt không có kiểm định cân bằng Hardy–Weinberg ở nhóm chứng"))
    else:
        gt = (f"p {'< 0,0001' if p < 1e-4 else '= ' + _so(p)}; dị hợp quan sát "
              f"{hwe.get('di_hop_quan_sat')} so với kỳ vọng {_so(_p(hwe.get('di_hop_ky_vong')), 1)}")
        ra.append(_kiem("di_truyen", "hardy_weinberg", ten, "dat", gt) if p >= MLDT.HWE_CANH_BAO else
                  _kiem("di_truyen", "hardy_weinberg", ten, "vi_pham", gt, None, None,
                        "lệch cân bằng ở nhóm chứng — kiểm lỗi định kiểu gen và phân tầng quần thể; bộ máy KHÔNG tự "
                        "loại biến thể, SAP §5 định quy tắc xử lý"))
    mh = dt.get("mo_hinh_khac") if isinstance(dt.get("mo_hinh_khac"), dict) else {}
    g2 = mh.get("kieu_gen_2df") if isinstance(mh.get("kieu_gen_2df"), dict) else None
    ll, ten2 = _p(dt.get("ll")), "Mô hình cộng tính định trước so với mô hình kiểu gen 2 bậc tự do (tỷ số hợp lý)"
    if g2 is None or ll is None or _p(g2.get("ll")) is None:
        ra.append(_kiem("di_truyen", "mo_hinh_di_truyen", ten2, "chua_do",
                        ghi_chu="không ước lượng được mô hình kiểu gen 2 bậc tự do (một ô kiểu gen rỗng) — chỉ có mô "
                                "hình cộng tính" if g2 is None else "tóm tắt không có log hợp lý của hai mô hình"))
    else:
        from scipy.stats import chi2  # noqa: PLC0415

        lr = max(2.0 * (float(g2["ll"]) - float(ll)), 0.0)
        pl = float(chi2.sf(lr, 1))
        gt = f"LR = {_so(lr, 2)}, 1 bậc tự do, p {'< 0,0001' if pl < 1e-4 else '= ' + _so(pl)}"
        ra.append(_kiem("di_truyen", "mo_hinh_di_truyen", ten2, "dat", gt) if pl >= NGUONG_P else
                  _kiem("di_truyen", "mo_hinh_di_truyen", ten2, "thong_tin", gt, None, None,
                        "mô hình kiểu gen hợp dữ liệu hơn cộng tính — bộ máy GIỮ ước lượng chính theo SAP định trước, "
                        "mô hình kiểu gen báo ở phân tích bổ sung"))
    dem = dt.get("dem_kieu_gen") if isinstance(dt.get("dem_kieu_gen"), dict) else {}
    o_nho = [f"{nh} × kiểu gen {k} = {dem[nh][k]}" for nh in ("ca", "chung") if isinstance(dem.get(nh), dict)
             for k in ("0", "1", "2") if isinstance(dem[nh].get(k), int) and dem[nh][k] < 5]
    ten3 = "Mỗi ô kiểu gen × nhóm ≥ 5 người (xấp xỉ Wald của tỷ số chênh)"
    if not dem:
        ra.append(_kiem("di_truyen", "o_kieu_gen", ten3, "chua_do", ghi_chu="tóm tắt không có bảng tần số kiểu gen"))
    else:
        gt = " · ".join(f"{nh} {dem[nh]['0']}/{dem[nh]['1']}/{dem[nh]['2']}" for nh in ("ca", "chung")
                        if isinstance(dem.get(nh), dict))
        ra.append(_kiem("di_truyen", "o_kieu_gen", ten3, "dat", gt) if not o_nho else
                  _kiem("di_truyen", "o_kieu_gen", ten3, "thong_tin", gt + " — ô nhỏ: " + "; ".join(o_nho), None, None,
                        "ô nhỏ làm KTC Wald kém chính xác; kiểm định xu hướng Cochran–Armitage và mô hình trội/lặn "
                        "đứng cạnh để đối chiếu"))
    n, k = dt.get("n"), dt.get("so_tham_so")
    if isinstance(n, int) and isinstance(k, int) and k > 0:
        ra.append(_kiem("di_truyen", "nguoi_moi_tham_so", "Số người trên mỗi tham số của mô hình cộng tính",
                        "thong_tin", f"{n} người / {k} tham số = {_so(n / k, 1)}",
                        ghi_chu="chỉ báo — ít người trên mỗi tham số làm hệ số kém ổn định"))
    return ra


def _do_lap(dt: dict) -> List[Dict[str, Any]]:
    """Đo lặp (họ «do_lap», `mo_hinh_do_lap.phan_tich`). Số liệu từ tóm tắt — không tính lại."""
    import mo_hinh_do_lap as MDL  # noqa: PLC0415

    ra: List[Dict[str, Any]] = []
    pt = dt.get("phi_tuyen") if isinstance(dt.get("phi_tuyen"), dict) else {}
    ten = "Xu hướng tuyến tính theo thời điểm (Wald t² của mô hình mở rộng)"
    p = _p(pt.get("p"))
    if pt.get("ly_do") and p is None:
        ra.append(_kiem("do_lap", "tuyen_tinh_thoi_gian", ten, "khong_ap_dung", ghi_chu=str(pt["ly_do"])))
    elif p is None:
        ra.append(_kiem("do_lap", "tuyen_tinh_thoi_gian", ten, "chua_do",
                        ghi_chu="tóm tắt không có kiểm định phi tuyến"))
    else:
        gt = f"χ² = {_so(pt.get('thong_ke'), 3)} (df {pt.get('df')}), {_chu_p(p)}"
        ra.append(_kiem("do_lap", "tuyen_tinh_thoi_gian", ten, "dat", gt) if p >= NGUONG_P else
                  _kiem("do_lap", "tuyen_tinh_thoi_gian", ten, "vi_pham", gt, None, None,
                        ghi_chu="bộ máy G6 chưa chạy thời điểm phân loại/spline — không tự đổi mô hình"))
    if dt.get("mo_hinh") == "lmm":
        ten = "REML hội tụ trong miền tham số (σ²ᵤ > 0)"
        if dt.get("nghiem_bien") is True:
            ra.append(_kiem("do_lap", "hoi_tu", ten, "thong_tin", "σ²ᵤ = 0",
                            ghi_chu="nghiệm biên — mô hình suy biến thành hồi quy thường, ước lượng vẫn xác định"))
        elif dt.get("nghiem_bien") is False and _p(dt.get("sigma2_u")) is not None:
            ra.append(_kiem("do_lap", "hoi_tu", ten, "dat", f"σ²ᵤ = {_so(dt['sigma2_u'], 4)}"))
        else:
            ra.append(_kiem("do_lap", "hoi_tu", ten, "chua_do", ghi_chu="tóm tắt không ghi trạng thái nghiệm REML"))
    elif dt.get("mo_hinh") == "gee":
        ten = f"Số người đủ cho sai số chuẩn vững (> {MDL.GEE_IT_NGUOI}, Mancl & DeRouen 2001)"
        n = dt.get("n_nguoi")
        if not isinstance(n, int) or isinstance(n, bool):
            ra.append(_kiem("do_lap", "so_nguoi_gee", ten, "chua_do", ghi_chu="tóm tắt không ghi số người"))
        elif n > MDL.GEE_IT_NGUOI:
            ra.append(_kiem("do_lap", "so_nguoi_gee", ten, "dat", f"{n} người"))
        else:
            ra.append(_kiem("do_lap", "so_nguoi_gee", ten, "vi_pham", f"{n} người", None, None,
                            ghi_chu="bộ máy G6 chưa chạy hiệu chỉnh nhỏ mẫu Mancl–DeRouen (PMID 11252587)"))
    else:
        ra.append(_kiem("do_lap", "mo_hinh", "Mô hình đo lặp", "chua_do", ghi_chu="tóm tắt không ghi mô hình"))
    return ra


def _truoc_sau(dt: dict) -> List[Dict[str, Any]]:
    """Trước–sau GHÉP CẶP (họ «paired»). 05/12/2026 — CI #529: G6-AUTO-15 vào nền SAU khi có họ này nên phân tích chính
    trước–sau luôn «chưa đo được» ⇒ G6 kẹt nháp ở kịch bản trọn vòng cohort_truoc_sau.

    Nhị phân: hiệu tỷ lệ Newcombe + McNemar không có mô hình hồi quy; xấp xỉ tiệm cận của McNemar được đối chiếu bằng
    McNemar mid-p mà bộ máy LUÔN tính — mid-p không vượt mức danh nghĩa ở bất kỳ kịch bản nào trong 9595 kịch bản
    (Fagerland 2013, PMID 23848987). 0 cặp bất tương hợp ⇒ McNemar không kiểm định được ⇒ chưa đo.
    Liên tục: t ghép cặp giả định HIỆU sau − trước phân phối chuẩn (`chuan_hieu` của bộ máy); bác bỏ ⇒ bộ máy G6 CHƯA
    chạy phép thay thế (Wilcoxon dấu-hạng) ⇒ vi phạm không có cách xử lý (chặn, không tự đổi phép kiểm)."""
    if dt.get("kieu_ket_cuc") == "nhi_phan":
        ten = "Xấp xỉ tiệm cận McNemar — đối chiếu McNemar mid-p (Fagerland 2013)"
        bc = dt.get("bang_cap") if isinstance(dt.get("bang_cap"), dict) else {}
        b, c = bc.get("truoc_duong_sau_am"), bc.get("truoc_am_sau_duong")
        p, p_mid = _p(dt.get("p")), _p(dt.get("p_mid"))
        if not isinstance(b, int) or not isinstance(c, int) or b + c == 0 or p is None or p_mid is None:
            return [_kiem("paired", "mcnemar", ten, "chua_do",
                          ghi_chu="không có cặp bất tương hợp hoặc tóm tắt thiếu p/mid-p — McNemar không kiểm "
                                  "định được")]
        gt = f"b + c = {b + c}; p tiệm cận {_chu_p(p)[2:]}; p mid-p {_chu_p(p_mid)[2:]}"
        return [_kiem("paired", "mcnemar", ten, "dat", gt,
                      ghi_chu="mid-p không vượt mức danh nghĩa trong 9595 kịch bản (Fagerland 2013, PMID 23848987)")]
    ten = "Phân phối chuẩn của hiệu sau − trước (t ghép cặp)"
    ch = dt.get("chuan_hieu") if isinstance(dt.get("chuan_hieu"), dict) else {}
    p = _p(ch.get("p"))
    if p is None:
        return [_kiem("paired", "chuan_hieu", ten, "chua_do", ghi_chu="tóm tắt không ghi phép kiểm chuẩn của hiệu")]
    gt = f"{ch.get('phep') or '?'} {_chu_p(p)}"
    if p >= NGUONG_P:
        return [_kiem("paired", "chuan_hieu", ten, "dat", gt)]
    return [_kiem("paired", "chuan_hieu", ten, "vi_pham", gt, None, None,
                  ghi_chu="bộ máy G6 chưa chạy Wilcoxon dấu-hạng — không tự đổi phép kiểm")]


_KHONG_AP_DUNG = {
    "proportion": "ước lượng tỷ lệ (Wilson/Clopper–Pearson, hiệu ứng thiết kế khi gom cụm) — không có mô hình hồi quy",
    "risk_diff": "hiệu số nguy cơ (Newcombe/Wald) — không giả định mô hình",
    "roc": "độ chính xác chẩn đoán — Se/Sp/AUC phi tham số, không có mô hình hồi quy",
    "qualitative": "nghiên cứu định tính — không có thống kê suy luận",
    "pls_sem": "PLS-SEM không giả định phân phối chuẩn; suy luận bằng KTC bootstrap (chất lượng đo lường chấm riêng)",
}


def chan_doan(tom: Optional[dict]) -> List[Dict[str, Any]]:
    """Danh sách phép kiểm giả định của MÔ HÌNH CHÍNH theo tóm tắt `tom` — hàm DUY NHẤT (cổng gọi lại để tính lại)."""
    if not isinstance(tom, dict):
        return []
    import g6_quality_gate as G6Q  # noqa: PLC0415 — bộ nhận họ mô hình DUY NHẤT (G6-AUTO-09); import lười tránh vòng

    ho = set(G6Q.ho_mo_hinh_tom_tat(tom))
    mv = tom.get("multivariate") if isinstance(tom.get("multivariate"), dict) else {}
    if mv.get("rao_epv"):  # rào EPV: khối không mang «model» (logistic) — vẫn là họ logistic cần kiểm
        ho.add("logistic_dk" if str(mv.get("model") or "").startswith("logistic_dk") else "logistic")
    ra: List[Dict[str, Any]] = []
    for h in ("logistic", "logistic_dk"):
        if h in ho and mv and (mv.get("rao_epv") or str(mv.get("model") or "").startswith(h)):
            ra += _logistic(h, mv, tom)
    if "linear" in ho and str(mv.get("model") or "").startswith("linear"):
        ra += _tuyen_tinh(mv)
    elif "linear" in ho:  # chỉ có so sánh thô hai nhóm của kết cục liên tục (không có hồi quy tuyến tính)
        ra += _so_sanh_tho(tom.get("primary_outcome") or {})
    if "poisson" in ho:
        ra += _poisson(tom["poisson_pr"])
    if "ordinal" in ho:
        ra += _thu_bac(tom["ordinal"])
    if "cox" in ho:
        mi = tom.get("multiple_imputation") or {}
        ra += _cox(tom["survival"], mi.get("model") == "cox_mi" and bool(mi.get("results")))
    loai = str(tom.get("loai_dac_thu") or "")
    if loai and isinstance(tom.get("dac_thu"), dict):
        ra += _dac_thu(loai, tom["dac_thu"], tom)
    for h, ly in _KHONG_AP_DUNG.items():
        if h in ho:
            ra.append(_kiem(h, "khong_ap_dung", "Giả định mô hình hồi quy", "khong_ap_dung", ghi_chu=ly))
    if not ra:
        ra.append(_kiem("?", "ho_mo_hinh", "Nhận họ mô hình chính", "chua_do",
                        ghi_chu=f"không nhận ra họ mô hình có bộ chẩn đoán (họ: {sorted(ho) or 'trống'})"))
    return ra


def sap_tu_hop_dong(hd: Optional[dict]) -> Optional[Dict[str, Any]]:
    """Phần hợp đồng SAP G6-AUTO-15 cần: ô «Giả định» §5 (`gia_dinh`) + phương pháp biến cố hiếm §5. None = không có
    hợp đồng dùng được."""
    if not isinstance(hd, dict):
        return None
    nd = hd.get("noi_dung") if isinstance(hd.get("noi_dung"), dict) else hd
    gd = nd.get("gia_dinh") if isinstance(nd.get("gia_dinh"), dict) else None
    bch = nd.get("bien_co_hiem") if isinstance(nd.get("bien_co_hiem"), dict) else {}
    import hop_dong_sap as HD  # noqa: PLC0415 — bộ đọc chữ SAP DUY NHẤT

    return {"co_truong": gd is not None, "xu_ly": sorted((gd or {}).get("xu_ly") or []),
            "o_trong": bool((gd or {}).get("o_trong", True)), "bien_co_hiem": bch.get("phuong_phap"),
            "cach_cox": HD.cach_cox_sap((gd or {}).get("nguyen_van"))}


def phan_quyet(kiem: List[Dict[str, Any]], sap: Optional[Dict[str, Any]]) -> Tuple[Optional[bool], List[str]]:
    """(đạt?, lỗi) — vi phạm phải có cách xử lý SAP ĐỊNH TRƯỚC và bộ máy ĐÃ chạy đúng cách đó; chưa đo được ⇒ None."""
    loi: List[str] = []
    for k in kiem:
        if k["ket_qua"] != "vi_pham":
            continue
        can, da = k.get("xu_ly_can"), k.get("xu_ly_da_chay")
        dau = f"{k['ho']} · {k['ten']}: vi phạm ({k['gia_tri']})"
        if can is None:
            loi.append(f"{dau} — bộ máy G6 chưa có cách xử lý định trước cho vi phạm này; ước lượng của mô hình chính "
                       "không dùng được như đã báo")
        elif can == "bien_co_hiem":
            pp = (sap or {}).get("bien_co_hiem")
            if not pp:
                loi.append(f"{dau} — SAP §5 không khai phương pháp biến cố hiếm")
            elif da != pp:
                loi.append(f"{dau} — lượt chạy {'không có' if not da else f'dùng «{da}»'} phương pháp biến cố hiếm SAP "
                           f"§5 khai «{pp}»")
        else:
            ten, chay_duoc = XU_LY[can]
            if sap is None or not sap.get("co_truong"):
                loi.append(f"{dau} — hợp đồng SAP chưa có trường «gia_dinh» (ô «Giả định» §5) để đối chiếu cách xử lý")
            elif can not in sap.get("xu_ly", []):
                loi.append(f"{dau} — SAP §5 «Giả định» không định trước «{ten}»: xử lý ngoài SAP không được tự chọn")
            elif not chay_duoc:
                loi.append(f"{dau} — SAP định trước «{ten}» nhưng bộ máy G6 chưa chạy được cách xử lý này")
            elif da != can:  # 07/12/2026: bộ máy chạy được nhưng lượt này không có kết quả hợp lệ của cách xử lý
                loi.append(f"{dau} — SAP định trước «{ten}» nhưng lượt chạy không có kết quả hợp lệ của cách xử lý "
                           "này (đặc tả chưa giao hoặc bộ máy báo lỗi — xem ghi chú)")
            elif can == "cox_thoi_gian":  # 07/12/2026: chỉ nhận CÁCH CON mà SAP định trước
                sap_cach = set(sap.get("cach_cox") or [])
                if not (set(k.get("cach_da_chay") or []) & sap_cach):
                    if sap_cach and sap_cach <= {"phan_tang"}:
                        loi.append(f"{dau} — SAP chỉ định trước Cox phân tầng: phân tầng KHÔNG xử lý được vi phạm "
                                   "nguy cơ tỷ lệ của chính biến nhóm (phân tầng theo nhóm làm mất HR của nhóm) — "
                                   "SAP cần định trước hệ số theo thời gian hoặc RMST")
                    else:
                        loi.append(f"{dau} — lượt chạy chỉ có {sorted(k.get('cach_da_chay') or []) or 'không cách nào'}"
                                   f" hợp lệ, SAP định trước {sorted(sap_cach) or 'không rõ cách'}")
    if ("or_tung_nguong" in ((sap or {}).get("xu_ly") or []) and any(k["kiem"] == "ty_le_odds" for k in kiem)
            and not any(k["kiem"] == "or_tung_nguong" for k in kiem)):
        loi.append("ordinal · SAP §5 đòi LUÔN trình bày tỷ số chênh theo từng ngưỡng nhưng lượt chạy không có — đặc tả "
                   "phân tích chính phải khai xu_ly_gia_dinh [\"or_tung_nguong\"] rồi chạy lại")
    if loi:
        return False, loi
    if any(k["ket_qua"] == "chua_do" for k in kiem):
        return None, []
    return True, []


def chinh_dinh_tinh(phan_tich: Any) -> bool:
    """Phân tích CHÍNH của lượt chạy (danh sách `phan_tich` của chỉ mục chay_sap_g6) là kiểm bằng chứng thủ tục định
    tính đã đủ (DA_KIEM) — không có mô hình thống kê, không sinh G6_analysis_summary.json. Hàm DUY NHẤT: lượt chạy và
    cổng cùng gọi (định tính không bao giờ có tóm tắt ⇒ nếu không nhận ra, G6-AUTO-15 sẽ «chưa đo được» mãi)."""
    return isinstance(phan_tich, list) and any(
        isinstance(x, dict) and x.get("vai") == "chinh" and x.get("trang_thai") == "DA_KIEM" for x in phan_tich)


def khoi(tom: Optional[dict], hd: Optional[dict], nguon: str = "G6_analysis_summary.json",
         dinh_tinh: bool = False) -> Dict[str, Any]:
    """Khối `gia_dinh` của chỉ mục từ tóm tắt + HỢP ĐỒNG SAP — cổng G6-AUTO-15 gọi để tính lại rồi so."""
    return khoi_tu_sap(tom, sap_tu_hop_dong(hd), nguon, dinh_tinh)


def khoi_tu_sap(tom: Optional[dict], sap: Optional[Dict[str, Any]],
                nguon: str = "G6_analysis_summary.json", dinh_tinh: bool = False) -> Dict[str, Any]:
    """Khối `gia_dinh` từ tóm tắt + phần hợp đồng đã rút (`sap_tu_hop_dong`) — hàm DUY NHẤT dựng khối (chay_sap_g6 ghi,
    `khoi` của cổng đi qua đây). `dinh_tinh` (= `chinh_dinh_tinh` của chỉ mục) ⇒ «không áp dụng», bỏ qua tóm tắt."""
    if dinh_tinh:
        kiem = [_kiem("qualitative", "khong_ap_dung", "Giả định mô hình hồi quy", "khong_ap_dung",
                      ghi_chu=_KHONG_AP_DUNG["qualitative"]
                      + " — phân tích chính là kiểm bằng chứng thủ tục (DA_KIEM)")]
        return {"phien_ban": PHIEN_BAN, "nguon": "chỉ mục (phân tích chính định tính)", "kiem": kiem, "sap": sap,
                "dat": True, "loi": [], "chi_tiet": tom_tat(kiem, True, [])}
    if not isinstance(tom, dict):
        return {"phien_ban": PHIEN_BAN, "nguon": nguon, "kiem": [], "sap": sap, "dat": None, "loi": [],
                "chi_tiet": f"chưa có tóm tắt phân tích chính ({nguon}) — chưa đo được giả định"}
    kiem = chan_doan(tom)
    dat, loi = phan_quyet(kiem, sap)
    return {"phien_ban": PHIEN_BAN, "nguon": nguon, "kiem": kiem, "sap": sap, "dat": dat, "loi": loi,
            "chi_tiet": tom_tat(kiem, dat, loi)}


def tom_tat(kiem: List[Dict[str, Any]], dat: Optional[bool], loi: List[str]) -> str:
    dem = {kq: sum(1 for k in kiem if k["ket_qua"] == kq) for kq in KET_QUA}
    dau = (f"{dem['dat']} đạt · {dem['vi_pham']} vi phạm · {dem['khong_ap_dung']} không áp dụng · "
           f"{dem['chua_do']} chưa đo")
    dau += "".join(f" · dạng tuyến tính: {k['ghi_chu'] if 'LỆCH' in k['ghi_chu'] else k['gia_tri']}"
                   for k in kiem if k["kiem"] == "tuyen_tinh" and k["ket_qua"] == "thong_tin")
    if dat is False:
        return f"{dau} — " + "; ".join(loi)
    if dat is None:
        cho = [f"{k['ho']} · {k['ten']}: {k['ghi_chu']}" for k in kiem if k["ket_qua"] == "chua_do"]
        return f"{dau} — chưa đo được: " + "; ".join(cho)
    vp = [f"{k['ten']} → {XU_LY[k['xu_ly_can']][0] if k['xu_ly_can'] in XU_LY else k['xu_ly_can']}"
          for k in kiem if k["ket_qua"] == "vi_pham"]
    return dau + (f" — vi phạm đã xử lý theo SAP: {'; '.join(vp)}" if vp else "")


def cham(ghi: Any, tom: Optional[dict], hd: Optional[dict], dinh_tinh: bool = False) -> Tuple[Optional[bool], str]:
    """G6-AUTO-15: tính lại khối từ tóm tắt + hợp đồng, so với khối chỉ mục đã ghi; trả (đạt?, chi tiết)."""
    tinh = khoi(tom, hd, dinh_tinh=dinh_tinh)
    if not dinh_tinh and not isinstance(tom, dict):
        return None, tinh["chi_tiet"]
    if not isinstance(ghi, dict):
        return False, ("chỉ mục chưa có khối «gia_dinh» (lượt chạy trước 05/12/2026 hoặc khối bị gỡ) — chạy lại "
                       "chay_sap_g6 để ghi chẩn đoán giả định của mô hình chính")
    lech = [x for x in ("kiem", "dat", "loi") if ghi.get(x) != tinh.get(x)]
    if lech:
        return False, ("khối «gia_dinh» trong chỉ mục lệch so với tính lại từ tóm tắt + hợp đồng SAP "
                       f"({', '.join(lech)}) — chạy lại chay_sap_g6, không sửa tay chỉ mục")
    return tinh["dat"], tinh["chi_tiet"]


def md_gia_dinh(gd: Any) -> List[str]:
    """Mục «Giả định của mô hình chính (SAP §5)» của chỉ mục Markdown — trống khi chưa có khối."""
    if not isinstance(gd, dict) or not gd.get("kiem"):
        return []
    nhan = {"dat": "đạt", "vi_pham": "VI PHẠM", "khong_ap_dung": "không áp dụng", "chua_do": "chưa đo được",
            "thong_tin": "thông tin"}
    dong = ["", "## Giả định của mô hình chính (SAP §5)", "",
            "| họ | phép kiểm | giá trị | kết quả | xử lý | ghi chú |", "|---|---|---|---|---|---|"]
    for k in gd["kiem"]:
        xl = XU_LY[k["xu_ly_can"]][0] if k.get("xu_ly_can") in XU_LY else (k.get("xu_ly_can") or "")
        dong.append(f"| {k['ho']} | {k['ten']} | {k['gia_tri']} | {nhan[k['ket_qua']]} | {xl} | "
                    f"{str(k.get('ghi_chu') or '').replace('|', '/')[:160]} |")
    dat = gd.get("dat")
    dong += ["", f"*Phán quyết:* {'đạt' if dat else 'CHƯA ĐẠT' if dat is False else 'chưa đo được'} — "
                 f"{gd.get('chi_tiet', '')}", "",
             "*Căn cứ:* SAMPL (Lang & Altman 2015, PMID 25441757) — báo cáo phép kiểm giả định và cách xử lý khi vi "
             "phạm."]
    return dong
