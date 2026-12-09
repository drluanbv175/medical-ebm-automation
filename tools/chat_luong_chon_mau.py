# -*- coding: utf-8 -*-
"""Engine «Điểm chất lượng chọn mẫu» (Sampling Quality Score) của một đề cương — 08/12/2026.

Vì sao có tệp này
-----------------
Sổ yêu cầu YC-17 (`config/yeu_cau_hoan_thien.json`, bác sĩ liệt kê «Sampling Quality Score»). Trước đây hệ chỉ kiểm kỹ
thuật chọn mẫu có NHẤT QUÁN giữa G1 ↔ đề cương ↔ SAP hay không (`nhat_quan_xuyen_cong._truc_ky_thuat_chon_mau`), chưa
chấm CHẤT LƯỢNG chọn mẫu.

Căn cứ (tra PubMed ngày 08/12/2026; đọc toàn văn CC-BY của Munn 2014, phụ lục 1)
---------------------------------------------------------------------------------
- Munn Z, Moola S, Riitano D, Lisy K. The development of a critical appraisal tool for use in systematic reviews
  addressing questions of prevalence. Int J Health Policy Manag. 2014;3(3):123-8. PMID 25197676,
  doi:10.15171/ijhpm.2014.71. Công cụ JBI 10 mục, mỗi mục trả lời Có / Không / Không rõ / Không áp dụng. Bốn mục
  chạm tới chọn mẫu: (1) mẫu có đại diện quần thể đích không; (2) người tham gia có được tuyển chọn phù hợp không —
  khung mẫu, khảo sát toàn bộ, hoặc chọn ngẫu nhiên (kể cả ngẫu nhiên phân tầng) từ một tập xác định; (3) cỡ mẫu có
  đủ không; (5) phân tích có phủ đủ mẫu đã xác định không — lý do không đáp ứng, so sánh người tham gia với người
  không tham gia.
- Jüni P, Witschi A, Bloch R, Egger M. The hazards of scoring the quality of clinical trials for meta-analysis. JAMA.
  1999;282(11):1054-60. PMID 10493204, doi:10.1001/jama.282.11.1054. Điểm tổng gộp có trọng số không đáng tin, nên đánh
  giá từng khía cạnh riêng. Vì vậy engine KHÔNG cộng điểm có trọng số: «điểm» là HỒ SƠ MIỀN (số mục «Có» trên số mục),
  còn kết luận đi theo mục yếu nhất.

Phạm vi và giới hạn (nói thật)
------------------------------
- Công cụ JBI dành cho nghiên cứu báo cáo tỷ lệ hiện mắc ⇒ engine áp cho thiết kế CẮT NGANG. Thiết kế khác ⇒
  `KHONG_AP_DUNG`, kèm gợi ý công cụ nguy cơ sai lệch của thiết kế đó. G1 khai chọn mẫu «không áp dụng» (vd tổng quan
  hệ thống) ⇒ `KHONG_AP_DUNG`.
- Mục 1 (tính đại diện) đòi hiểu biết về đặc điểm quần thể đích ⇒ máy LUÔN trả «CAN_NGUOI», không bao giờ tự cho «Có».
  Máy chỉ chép bằng chứng (quần thể, bối cảnh) để người đánh giá đọc.
- Đây là đánh giá HỖ TRỢ trên hồ sơ đề cương, không phải cổng chặn; không đổi hợp đồng G1/G3. Cần bác sĩ kiểm chứng.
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

import hop_dong_sap as HD  # noqa: E402  — dùng CHUNG bộ nhận diện kỹ thuật chọn mẫu, tránh hai định nghĩa lệch nhau

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

PHIEN_BAN = "2026.1"

# Kết quả từng mục: theo đúng bốn câu trả lời của JBI, thêm «CAN_NGUOI» cho mục máy không được phép phán.
CO, KHONG, KHONG_RO, CAN_NGUOI = "CO", "KHONG", "KHONG_RO", "CAN_NGUOI"
KHONG_AP_DUNG = "KHONG_AP_DUNG"
NHAN = {CO: "Có", KHONG: "Không", KHONG_RO: "Không rõ", CAN_NGUOI: "Cần người đánh giá",
        KHONG_AP_DUNG: "Không áp dụng"}

# Kết luận chung (theo mục yếu nhất — Jüni 1999)
CAN_SUA = "CAN_SUA"                  # có mục «Không»
CHUA_DU_THONG_TIN = "CHUA_DU_THONG_TIN"  # không có «Không» nhưng còn «Không rõ»
DAT_PHAN_MAY = "DAT_PHAN_MAY"        # mọi mục máy phán được là «Có»; mục cần người vẫn chờ người

THIET_KE_AP_DUNG = ("cross_sectional",)
XAC_SUAT = ("toan_bo", "ngau_nhien_don", "he_thong", "phan_tang", "cum")
PHI_XAC_SUAT = ("thuan_tien", "chu_dich", "lien_tiep")

# Khung mẫu: danh sách/sổ đăng ký, hoặc dòng người bệnh có đánh số thứ tự (chọn hệ thống theo dòng).
_KHUNG_MAU = re.compile(r"khung\s+mẫu|sampling\s+frame|danh\s+sách|sổ\s+đăng\s+ký|registry|dòng\s+người\s+bệnh|"
                        r"số\s+thứ\s+tự", re.I)
_LY_DO = re.compile(r"lý\s+do|reason", re.I)
_SO_SANH = re.compile(r"so\s+sánh|compar", re.I)
_KHONG_AP_DUNG_CHON_MAU = re.compile(r"không\s+áp\s+dụng", re.I)

CAN_CU = [
    "Munn Z, et al. Int J Health Policy Manag. 2014;3(3):123-8. PMID 25197676. doi:10.15171/ijhpm.2014.71",
    "Jüni P, et al. JAMA. 1999;282(11):1054-60. PMID 10493204. doi:10.1001/jama.282.11.1054",
]
GOI_Y_THIET_KE_KHAC = {
    "rct": "RoB 2 (thử nghiệm ngẫu nhiên)",
    "cohort": "ROBINS-E / ROBINS-I V2 (miền chọn người tham gia)",
    "case_control": "ROBINS-E (miền chọn người tham gia) — chọn nhóm chứng là vấn đề riêng",
    "diagnostic_accuracy": "QUADAS-3 (miền chọn bệnh nhân)",
}


def _nfc(x: Any) -> str:
    return unicodedata.normalize("NFC", str(x or "")).strip()


def ma_chon_mau(g1: Dict[str, Any]) -> List[str]:
    """Mã kỹ thuật chọn mẫu G1 đã khai; mục «khac:<mô tả>» được nhận diện bằng CÙNG bộ regex của hợp đồng SAP."""
    tk = g1.get("sampling_design") or []
    tk = [_nfc(x) for x in (tk if isinstance(tk, list) else [tk]) if _nfc(x)]
    ma = [x for x in tk if not x.startswith("khac")]
    for x in tk:
        if x.startswith("khac") and ":" in x:
            mo_ta = x.split(":", 1)[1]
            ma += [k for k, rx in HD.KY_THUAT_CHON_MAU.items() if re.search(rx, mo_ta, re.I) and k not in ma]
    return ma


def chon_mau_khong_ap_dung(g1: Dict[str, Any]) -> bool:
    """G1 khai chọn mẫu «không áp dụng» và không khai mã nào (vd tổng quan hệ thống: dữ liệu đã công bố)."""
    tk = g1.get("sampling_design") or []
    tk = [_nfc(x) for x in (tk if isinstance(tk, list) else [tk]) if _nfc(x)]
    khac = [x.split(":", 1)[1] for x in tk if x.startswith("khac") and ":" in x]
    return bool(khac) and not [x for x in tk if not x.startswith("khac")] and \
        all(_KHONG_AP_DUNG_CHON_MAU.search(k) for k in khac)


def _muc(ma: str, ten: str, ket_qua: str, ly_do: str, bang_chung: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {"ma": ma, "ten": ten, "ket_qua": ket_qua, "nhan": NHAN[ket_qua], "ly_do": ly_do,
            "bang_chung": bang_chung or {}}


def muc_dai_dien(g1: Dict[str, Any]) -> Dict[str, Any]:
    """JBI mục 1 — mẫu có đại diện quần thể đích không. Máy KHÔNG phán «Có»: cần hiểu biết đặc điểm quần thể."""
    ten = "JBI 1 — Mẫu đại diện quần thể đích"
    qt, bc = _nfc(g1.get("population")), _nfc(g1.get("setting"))
    if not qt:
        return _muc("JBI-1", ten, KHONG, "G1 chưa khai quần thể đích (population) — không có gì để so tính đại diện")
    return _muc("JBI-1", ten, CAN_NGUOI,
                "Cần người hiểu đặc điểm quần thể đích (tuổi, giới, bệnh kèm, thuốc…) xét mẫu có đại diện không; "
                "nếu mẫu lấy từ một cơ sở/nhóm mà kết quả suy rộng ra quần thể lớn hơn thì JBI coi là không đại diện",
                {"population": qt[:400], "setting": bc[:400]})


def muc_tuyen_chon(g1: Dict[str, Any]) -> Dict[str, Any]:
    """JBI mục 2 — tuyển chọn phù hợp: khảo sát toàn bộ hoặc chọn ngẫu nhiên từ một tập xác định (khung mẫu)."""
    ten = "JBI 2 — Tuyển chọn phù hợp (khung mẫu, toàn bộ hoặc ngẫu nhiên)"
    ma = ma_chon_mau(g1)
    rs = _nfc(g1.get("recruitment_strategy"))
    bc = {"sampling_design": ma, "recruitment_strategy": rs[:400]}
    if not ma:
        return _muc("JBI-2", ten, KHONG_RO, "G1 chưa khai sampling_design", bc)
    xs = [x for x in ma if x in XAC_SUAT]
    pxs = [x for x in ma if x in PHI_XAC_SUAT]
    if pxs and not xs:
        return _muc("JBI-2", ten, KHONG,
                    f"chọn mẫu phi xác suất ({', '.join(pxs)}) — JBI hỏi khảo sát toàn bộ hoặc chọn ngẫu nhiên từ tập "
                    "xác định", bc)
    if pxs and xs:
        return _muc("JBI-2", ten, KHONG_RO,
                    f"trộn bước xác suất ({', '.join(xs)}) với bước phi xác suất ({', '.join(pxs)}) — cần người xét "
                    "bước phi xác suất có làm lệch mẫu không", bc)
    if not xs:
        return _muc("JBI-2", ten, KHONG_RO, f"mã chọn mẫu không nhận diện được: {', '.join(ma)}", bc)
    if not _KHUNG_MAU.search(rs):
        return _muc("JBI-2", ten, KHONG_RO,
                    f"chọn mẫu xác suất ({', '.join(xs)}) nhưng chiến lược tuyển chọn chưa nói khung mẫu "
                    "(danh sách, sổ đăng ký hoặc dòng người bệnh đánh số thứ tự)", bc)
    return _muc("JBI-2", ten, CO, f"chọn mẫu xác suất ({', '.join(xs)}) từ khung mẫu đã khai", bc)


def muc_co_mau(g3_bao_cao: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """JBI mục 3 — cỡ mẫu đủ: dựa trên trạng thái cổng G3 (cỡ mẫu có nguồn giả định và người xác nhận)."""
    ten = "JBI 3 — Cỡ mẫu đủ"
    if not isinstance(g3_bao_cao, dict):
        return _muc("JBI-3", ten, KHONG_RO, "chưa có báo cáo G3 (G3_QUALITY_REPORT.json)")
    tt = _nfc(g3_bao_cao.get("status"))
    bc = {"g3_status": tt, "g3_contract": _nfc(g3_bao_cao.get("contract_version"))}
    if tt == "PASS_G3_CONFIRMED":
        return _muc("JBI-3", ten, CO, "G3 PASS_G3_CONFIRMED — phép tính cỡ mẫu có nguồn giả định và người xác nhận", bc)
    if tt == "BLOCKED" or tt.startswith("FAIL"):
        return _muc("JBI-3", ten, KHONG, f"G3 {tt} — cỡ mẫu chưa đạt hợp đồng", bc)
    return _muc("JBI-3", ten, KHONG_RO, f"G3 chưa chốt ({tt or 'không rõ trạng thái'})", bc)


def muc_do_phu(g1: Dict[str, Any]) -> Dict[str, Any]:
    """JBI mục 5 — độ phủ mẫu đã xác định: kế hoạch ghi lý do không đáp ứng/không tìm thấy và so sánh hai nhóm."""
    ten = "JBI 5 — Độ phủ mẫu đã xác định (không đáp ứng, không tìm thấy)"
    kh = _nfc(g1.get("non_response_plan"))
    bc = {"non_response_plan": kh[:400]}
    if not kh:
        return _muc("JBI-5", ten, KHONG, "G1 chưa có kế hoạch xử lý không đáp ứng / hồ sơ không tìm thấy", bc)
    thieu = [t for t, rx in (("ghi lý do", _LY_DO), ("so sánh người tham gia với người không", _SO_SANH))
             if not rx.search(kh)]
    if thieu:
        return _muc("JBI-5", ten, KHONG_RO, f"kế hoạch chưa nói: {'; '.join(thieu)}", bc)
    return _muc("JBI-5", ten, CO, "kế hoạch ghi lý do và so sánh người tham gia với người không tham gia", bc)


def ket_luan_chung(muc: List[Dict[str, Any]]) -> str:
    """Theo mục yếu nhất (Jüni 1999): có «Không» ⇒ CAN_SUA; còn «Không rõ» ⇒ CHUA_DU_THONG_TIN; còn lại DAT_PHAN_MAY."""
    kq = [m["ket_qua"] for m in muc]
    if KHONG in kq:
        return CAN_SUA
    if KHONG_RO in kq:
        return CHUA_DU_THONG_TIN
    return DAT_PHAN_MAY


def danh_gia(meta: Dict[str, Any], g3_bao_cao: Optional[Dict[str, Any]] = None, study: str = "") -> Dict[str, Any]:
    """Chấm chất lượng chọn mẫu của MỘT đề cương từ `study_meta.json` (+ báo cáo G3 nếu có)."""
    gp = meta.get("gate_params") if isinstance(meta, dict) else None
    g1 = (gp or {}).get("G1") if isinstance(gp, dict) else None
    g1 = g1 if isinstance(g1, dict) else {}
    tk = _nfc(g1.get("design"))
    kq: Dict[str, Any] = {"engine": "chat_luong_chon_mau", "phien_ban": PHIEN_BAN, "study": study, "thiet_ke": tk,
                          "can_cu": CAN_CU, "disclaimer": "Cần bác sĩ kiểm chứng."}
    if chon_mau_khong_ap_dung(g1):
        return {**kq, "ap_dung": False, "ket_luan": KHONG_AP_DUNG,
                "ly_do": "G1 khai chọn mẫu «không áp dụng» (không chọn người tham gia)", "muc": [], "diem": None}
    if tk not in THIET_KE_AP_DUNG:
        goi_y = GOI_Y_THIET_KE_KHAC.get(tk, "công cụ nguy cơ sai lệch theo thiết kế")
        return {**kq, "ap_dung": False, "ket_luan": KHONG_AP_DUNG,
                "ly_do": "công cụ JBI dành cho nghiên cứu báo cáo tỷ lệ hiện mắc (cắt ngang); "
                         f"thiết kế «{tk or 'chưa khai'}» ⇒ dùng {goi_y}", "muc": [], "diem": None}
    muc = [muc_dai_dien(g1), muc_tuyen_chon(g1), muc_co_mau(g3_bao_cao), muc_do_phu(g1)]
    so_co = sum(1 for m in muc if m["ket_qua"] == CO)
    return {**kq, "ap_dung": True, "muc": muc, "ket_luan": ket_luan_chung(muc),
            "diem": {"co": so_co, "tong": len(muc),
                     "chu_thich": "hồ sơ miền, KHÔNG phải điểm cộng có trọng số (Jüni 1999); mục JBI 1 luôn chờ người"}}


def danh_gia_de_tai(study: str, goc: Path = GOC) -> Dict[str, Any]:
    """Đọc `exports/<study>/study_meta.json` và `G3_QUALITY_REPORT.json` (nếu có) rồi chấm."""
    thu_muc = goc / "exports" / study
    meta = json.loads((thu_muc / "study_meta.json").read_text(encoding="utf-8"))
    p3 = thu_muc / "G3_QUALITY_REPORT.json"
    g3 = json.loads(p3.read_text(encoding="utf-8")) if p3.is_file() else None
    return danh_gia(meta, g3, study)


def ra_markdown(kq: Dict[str, Any]) -> str:
    dong = [f"# Chất lượng chọn mẫu — {kq.get('study') or '(không tên)'}",
            f"- Engine `chat_luong_chon_mau` {kq['phien_ban']} · thiết kế: {kq.get('thiet_ke') or 'chưa khai'}",
            f"- Kết luận: **{kq['ket_luan']}**"]
    if not kq.get("ap_dung"):
        dong.append(f"- {kq.get('ly_do')}")
    else:
        d = kq["diem"]
        dong.append(f"- Hồ sơ miền: {d['co']}/{d['tong']} mục «Có» ({d['chu_thich']})")
        dong += ["", "| Mục | Kết quả | Lý do |", "|---|---|---|"]
        dong += [f"| {m['ten']} | {m['nhan']} | {m['ly_do'].replace('|', '/')} |" for m in kq["muc"]]
    dong += ["", "Căn cứ: " + " · ".join(kq["can_cu"]), "", "Cần bác sĩ kiểm chứng."]
    return "\n".join(dong)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Chấm chất lượng chọn mẫu của một đề cương (JBI 2014, hồ sơ miền).")
    ap.add_argument("--study", required=True, help="mã đề tài (thư mục exports/<mã>)")
    ap.add_argument("--goc", default=str(GOC), help="gốc repo y khoa (mặc định: repo chứa công cụ)")
    ap.add_argument("--json", action="store_true", help="in JSON thay vì Markdown")
    a = ap.parse_args(argv)
    try:
        kq = danh_gia_de_tai(a.study, Path(a.goc))
    except (OSError, ValueError) as e:
        print(f"⛔ không đọc được hồ sơ đề tài {a.study}: {e}", file=sys.stderr)
        return 2
    print(json.dumps(kq, ensure_ascii=False, indent=2) if a.json else ra_markdown(kq))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
