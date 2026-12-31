"""Khung §19 của SAP G4 — các mục Gamble 2017 (+ Hiemstra 2019) mà khuôn §1–§18 chưa có chỗ.

Vì sao có tệp này (08/12/2026): phép đo `tools/g4_doi_chieu_gamble.py` cho thấy khoảng 19–20 mục trong 55 mục của
hướng dẫn nội dung SAP thử nghiệm (Gamble C et al. JAMA 2017;318:2337 — PMID 29260229) và bản áp cho nghiên cứu quan
sát (Hiemstra B et al. BMC Med Res Methodol 2019;19:233 — PMID 31818263) không có ô nào trong khuôn SAP, nên không cổng
nào đòi. §19 gom các mục đó thành MỘT mục, mỗi dòng mang nhãn + mã mục Gamble.

Một nguồn dùng chung cho:
- khuôn: `run_g4_auto.generate()` in §19 bằng `dong_muc_19()`;
- chốt ký: `approve_gate._g4_sections_still_draft()` đòi §19 có mặt, đủ TỪNG dòng (`dong_thieu()`) và không còn ô
  trống — với RCT và thiết kế quan sát (thuần tập, bệnh–chứng, cắt ngang);
- phép đo: `config/g4_gamble_2017_ma_tran.json` trỏ mốc khuôn vào đúng nhãn dòng ở tệp này.

Thiết kế ngoài phạm vi (độ chính xác chẩn đoán, mô hình tiên lượng, tổng quan hệ thống, định tính…) KHÔNG sinh §19 —
Gamble/Hiemstra không áp cho chúng; chuẩn riêng của chúng (STARD, TRIPOD+AI, PRISMA, COREQ/SRQR) do khuôn hiện có lo.
Nhãn dòng không dùng gạch ngang (vn_prose_style chuẩn hoá gạch ngang của văn bản sinh ra).
"""
from __future__ import annotations

import re
from typing import Any, Mapping, Optional

# ── nhóm thiết kế theo phạm vi Gamble (RCT) / Hiemstra (quan sát) ─────────────
NHOM = ("rct", "quan_sat")
THIET_KE_THEO_NHOM = {"rct": frozenset({"rct"}), "quan_sat": frozenset({"cohort", "case_control", "cross_sectional"})}

MUC_19 = "§19"
NHAN_MUC_19 = "Khung quản trị và báo cáo của SAP theo Gamble 2017/Hiemstra 2019"
TIEU_DE_19 = ("### §19 KHUNG QUẢN TRỊ VÀ BÁO CÁO CỦA SAP (Gamble 2017, PMID 29260229; Hiemstra 2019, "
              "PMID 31818263)")

_CA_HAI = frozenset(NHOM)
_RCT = frozenset({"rct"})
_QUAN_SAT = frozenset({"quan_sat"})

# (mã mục Gamble, nhãn dòng, nhóm áp dụng). Thứ tự = thứ tự in trong §19 = thứ tự mục của Gamble.
DONG_19: tuple[tuple[str, str, frozenset[str]], ...] = (
    ("1b", "Số đăng ký nghiên cứu", _CA_HAI),
    ("3", "Phiên bản đề cương tham chiếu", _CA_HAI),
    ("5, 6a", "Người soạn SAP", _CA_HAI),
    ("7", "Bối cảnh và lý do", _CA_HAI),
    ("10", "Ngẫu nhiên hoá", _RCT),
    ("13a, 13b, 13c", "Phân tích giữa kỳ", _QUAN_SAT),
    ("14", "Thời điểm phân tích cuối", _CA_HAI),
    ("19a, 19b", "Tuân thủ can thiệp", _RCT),
    ("19c, 19d", "Sai lệch đề cương", _CA_HAI),
    ("21", "Dữ liệu sàng lọc", _CA_HAI),
    ("23", "Sơ đồ dòng người tham gia", _CA_HAI),
    ("24a, 24b, 24c", "Rút khỏi và mất theo dõi", _CA_HAI),
    ("26c", "Biến phái sinh của kết cục", _CA_HAI),
    ("27d", "Phương án khi giả định không đạt", _CA_HAI),
    ("30", "Tổn hại", _QUAN_SAT),
    ("32a", "Tài liệu tham chiếu cho phương pháp không chuẩn", _CA_HAI),
    ("32b", "Tài liệu tham chiếu: kế hoạch quản lý dữ liệu", _CA_HAI),
    ("32c", "Tài liệu tham chiếu: hồ sơ gốc đề tài", _CA_HAI),
    ("32d", "Tài liệu tham chiếu: quy trình thao tác chuẩn", _CA_HAI),
)


def nhom_cua_thiet_ke(design_code: Any) -> Optional[str]:
    """«rct» / «quan_sat» theo mã thiết kế; thiết kế ngoài phạm vi Gamble/Hiemstra ⇒ None."""
    ma = str(design_code or "").strip().lower()
    for nhom, tap in THIET_KE_THEO_NHOM.items():
        if ma in tap:
            return nhom
    return None


def nhan_day_du(ma: str, nhan: str) -> str:
    """Nhãn in đậm của một dòng §19 — «<nhãn> (Gamble <mã>)»."""
    return f"{nhan} (Gamble {ma})"


def dong_cua_nhom(nhom: Optional[str]) -> list[tuple[str, str]]:
    """Các dòng (mã, nhãn) bắt buộc của §19 cho một nhóm. Nhóm không rõ ⇒ chỉ các dòng chung của CẢ HAI nhóm
    (SAP mang §19 mà không biết thiết kế: không đòi dòng riêng của một nhóm, cũng không bỏ dòng chung)."""
    if nhom in NHOM:
        return [(ma, nhan) for ma, nhan, ap in DONG_19 if nhom in ap]
    return [(ma, nhan) for ma, nhan, ap in DONG_19 if ap == _CA_HAI]


def dong_thieu(than_muc: str, nhom: Optional[str]) -> list[str]:
    """Mã mục Gamble có dòng bắt buộc VẮNG trong thân §19 (nhãn in đậm đúng khuôn «- **<nhãn> (Gamble <mã>):**»)."""
    thieu = []
    for ma, nhan in dong_cua_nhom(nhom):
        mau = rf"^\s*-\s+\*\*{re.escape(nhan_day_du(ma, nhan))}:\*\*"
        if not re.search(mau, than_muc, re.MULTILINE):
            thieu.append(ma)
    return thieu


def _g(meta: Optional[Mapping[str, Any]], cong: str) -> Mapping[str, Any]:
    gp = (meta or {}).get("gate_params") if isinstance(meta, Mapping) else None
    khoi = (gp or {}).get(cong) if isinstance(gp, Mapping) else None
    return khoi if isinstance(khoi, Mapping) else {}


def _so_dang_ky(meta: Optional[Mapping[str, Any]]) -> str:
    """Số đăng ký lấy từ hồ sơ G2 khi đã có; G2 khai không bắt buộc ⇒ nói đúng vậy; còn lại ⇒ ô trống."""
    g2 = _g(meta, "G2")
    so = str(g2.get("registration_id") or "").strip()
    if so:
        noi = str(g2.get("registration_registry") or "").strip()
        ngay = str(g2.get("registration_date") or "").strip()
        return f"{noi + ': ' if noi else ''}{so}{f' (ngày {ngay})' if ngay else ''} — theo hồ sơ G2"
    if g2.get("registration_required") is False:
        return ("hồ sơ G2 khai không bắt buộc đăng ký (`registration_required = false`); "
                "[CẦN lý do không đăng ký, hoặc số đăng ký nếu vẫn đăng ký tự nguyện]")
    return "[CẦN số đăng ký (ClinicalTrials.gov / WHO ICTRP / đăng ký trong nước) từ hồ sơ G2]"


def _phien_ban_de_cuong(meta: Optional[Mapping[str, Any]]) -> str:
    """Gamble 3 (tham chiếu phiên bản đề cương): G1 đã chốt `protocol_version` ⇒ máy điền, không hỏi lại người
    (09/12/2026 — giả lập RCT đếm ô này là «hỏi lại điều đã chốt»). Chưa có ⇒ ô trống như cũ."""
    pv = str(_g(meta, "G1").get("protocol_version") or "").strip()
    if pv:
        return f"đề cương phiên bản {pv} — theo hồ sơ G1 (`protocol_version`)"
    return "[CẦN số phiên bản và ngày của đề cương mà SAP này bám theo]"


def _ngau_nhien_hoa(meta: Optional[Mapping[str, Any]]) -> str:
    """Gamble 10 (chi tiết ngẫu nhiên hoá: có phân tầng/tối thiểu hoá không, hoặc nơi ghi thông tin đó): G1 đã chốt
    `randomisation` ⇒ máy chép kèm nguồn (và `allocation_concealment` nếu có), không hỏi lại người (09/12/2026).
    Chưa có ⇒ ô trống như cũ."""
    g1 = _g(meta, "G1")
    nn = str(g1.get("randomisation") or "").strip().rstrip(".")
    if not nn:
        return ("[CẦN cách sinh chuỗi ngẫu nhiên, phân tầng/khối, cách che giấu phân bổ; biến phân tầng có đưa vào mô "
                "hình phân tích không]")
    cg = str(g1.get("allocation_concealment") or "").strip().rstrip(".")
    them = f"; che giấu phân bổ: {cg}" if cg else ""
    nguon = "`randomisation`, `allocation_concealment`" if cg else "`randomisation`"
    return f"{nn}{them} — theo đề cương (hồ sơ G1, {nguon})"


def _noi_dung(ma: str, design_code: str, study: str, meta: Optional[Mapping[str, Any]]) -> str:
    rct = nhom_cua_thiet_ke(design_code) == "rct"
    if ma == "1b":
        return _so_dang_ky(meta)
    if ma == "3":
        return _phien_ban_de_cuong(meta)
    if ma == "5, 6a":
        return ("[CẦN họ tên, đơn vị, vai trò của từng người soạn/góp ý SAP; bản nháp do máy sinh từ G1–G3 thì ghi "
                "rõ ai rà và chịu trách nhiệm nội dung]")
    if ma == "7":
        # 09/12/2026: ô trống đứng ngay sau NHÃN CON riêng — trước đây đứng sau câu hỏi G1 nên người điền (và bộ giả
        # lập) đọc câu hỏi thành nhãn ô («phơi nhiễm NSAID…» ⇒ tưởng hỏi lại phơi nhiễm đã chốt); câu hỏi đã có dấu
        # kết câu thì không thêm dấu chấm («…không?.»)
        cau_hoi = str(_g(meta, "G1").get("research_question") or "").strip()
        cau_hoi = cau_hoi if not cau_hoi or cau_hoi[-1] in ".?!" else cau_hoi + "."
        dau = f"Câu hỏi nghiên cứu (G1): {cau_hoi} " if cau_hoi else ""
        return dau + ("Tóm tắt bối cảnh và lý do: [CẦN 2–4 câu: bối cảnh, khoảng trống bằng chứng, lý do tiến hành — "
                      "từ đề cương]")
    if ma == "10":
        return _ngau_nhien_hoa(meta)
    if ma == "13a, 13b, 13c":
        return ("[CẦN khai «không có phân tích giữa kỳ», hoặc thời điểm, điều chỉnh mức ý nghĩa và quy tắc dừng "
                "sớm]")
    if ma == "14":
        return ("chỉ sau khi SAP được ký khoá (G4) và dữ liệu được khoá (G5); mốc kết thúc thu dữ liệu: [CẦN vd khi "
                "người tham gia cuối cùng hoàn tất lần đánh giá cuối]")
    if ma == "19a, 19b":
        return "[CẦN định nghĩa tuân thủ (ngưỡng liều/buổi/thời gian) và cách trình bày theo từng nhóm]"
    if ma == "19c, 19d":
        return ("định nghĩa sai lệch quan trọng: [CẦN]; trình bày: số và tỷ lệ người tham gia có sai lệch theo loại"
                + (" và theo từng nhóm" if rct else ""))
    if ma == "21":
        return ("[CẦN có ghi số người được sàng lọc, đủ tiêu chuẩn, được mời, đồng ý không; cách dùng để mô tả tính "
                "đại diện]")
    if ma == "23":
        chuan = "CONSORT 2025" if rct else "STROBE"
        buoc = "được phân bổ, nhận can thiệp" if rct else "được chọn vào mẫu"
        return (f"Hình 1 theo {chuan}: số được đánh giá đủ tiêu chuẩn, {buoc}, được theo dõi và được phân tích, kèm "
                "số và lý do loại ở từng bước")
    if ma == "24a, 24b, 24c":
        return ("mức rút: [CẦN phân biệt ngừng can thiệp/ngừng theo dõi/rút đồng ý, hoặc khai không áp dụng cho thiết "
                "kế một lần đo]; trình bày: số, thời điểm và lý do" + (" theo từng nhóm" if rct else ""))
    if ma == "26c":
        return ("[CẦN công thức tính biến phái sinh của kết cục (điểm thang đo, biến gộp, biến đổi), hoặc khai "
                "«không có biến phái sinh»]")
    if ma == "27d":
        return "[CẦN giả định nào được kiểm, ngưỡng coi là vi phạm, phương pháp thay thế khi vi phạm]"
    if ma == "30":
        return ("[CẦN biến cố bất lợi có được thu thập không; nếu có: định nghĩa, cách đánh giá và cách tóm tắt]")
    if ma == "32a":
        return "[CẦN trích dẫn (PMID/DOI) cho mỗi phương pháp không chuẩn, hoặc khai «không có»]"
    if ma == "32b":
        return (f"kế hoạch quản lý dữ liệu (DMP) trong hồ sơ G2 và bộ khoá dữ liệu G5 của đề tài, lưu tại "
                f"`exports/{study}/`")
    if ma == "32c":
        return f"quyết định phê duyệt, sổ phê duyệt và sản phẩm từng bước của đề tài, lưu tại `exports/{study}/`"
    if ma == "32d":
        return ("[CẦN quy trình thao tác chuẩn (SOP) thống kê/quản lý dữ liệu của đơn vị, hoặc khai «không có SOP "
                "riêng»]")
    raise KeyError(ma)


def dong_muc_19(design_code: Any, study: str, meta: Optional[Mapping[str, Any]] = None) -> list[str]:
    """Các dòng §19 của SAP (kèm dòng trống bao quanh); thiết kế ngoài phạm vi Gamble/Hiemstra ⇒ []."""
    nhom = nhom_cua_thiet_ke(design_code)
    if nhom is None:
        return []
    dong = ["", TIEU_DE_19, "",
            "> Mỗi dòng ứng với một mục trong danh mục nội dung SAP của Gamble 2017 (Hiemstra 2019 cho nghiên cứu quan "
            "sát) mà §1–§18 chưa có chỗ. Mục bắt buộc: điền mọi ô, không xoá dòng nào.",
            ""]
    for ma, nhan in dong_cua_nhom(nhom):
        dong.append(f"- **{nhan_day_du(ma, nhan)}:** {_noi_dung(ma, str(design_code), study, meta)}  ")
    dong.append("")
    return dong
