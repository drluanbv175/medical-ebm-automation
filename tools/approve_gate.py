#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
approve_gate.py — Ghi PHÊ DUYỆT THẬT (ràng buộc mật mã) cho một cổng G, vá 2026-07-08 (BL-06);
nâng cấp CHỮ KÝ ACTOR THẬT 2026-07-12 (audit toàn diện cổng G0-G9).

Bối cảnh: "runtime/approval_ledger.py::ApprovalLedger" đã có cơ chế chống Agent tự phê duyệt
(add_approval() chặn created_by_agent=True) + evidence_hash (SHA256 nội dung artifact tại thời
điểm duyệt) — nhưng CHƯA từng được nối vào các cổng CLI (run_g4_auto.py/run_g5_auto.py) vì lớp
đó chỉ sống TRONG BỘ NHỚ một tiến trình. Script này là điểm NHẬP DUY NHẤT để bác sĩ tự tay ghi
một phê duyệt THẬT.

★ QUAN TRỌNG — KHÔNG BAO GIỜ để agent (Claude Code/Codex) tự chạy lệnh này thay bác sĩ. Trước
2026-07-12, script CHỈ kiểm tra kỹ thuật (artifact tồn tại, hash khớp), không có cách nào biết
"ai đang gõ lệnh" — một agent tự gọi script này tạo ra bản ghi KHÔNG THỂ PHÂN BIỆT với phê duyệt
bác sĩ thật (đã kiểm định đối kháng xác nhận: agent tự phê duyệt rồi chạy trót lọt phân tích
thống kê, không có bác sĩ nào tham gia). Nay có CHỮ KÝ HMAC-SHA256 bằng khóa cục bộ
~/.ebm-secrets/gate_approval_key (đặt ngoài OneDrive, đúng quy ước secrets sẵn có của dự án) —
BÁC SĨ tự thiết lập MỘT LẦN bằng `python3 tools/setup_gate_approval_key.py` (script đó PHẢI do
bác sĩ tự chạy, KHÔNG nhờ agent — nếu agent chạy hộ, agent sẽ biết khóa và tính năng vô nghĩa).
Sau khi có khóa, mọi phê duyệt được ký; downstream (gate_contract.py::ledger_approved(), dùng ở
run_g6_auto.py/run_g9_auto.py) xác minh LẠI chữ ký bằng ĐÚNG khóa đó trước khi coi một cổng là
khóa thật — không còn chỉ dựa vào "reviewer_ref tự khai". GIỚI HẠN THẬT (không giấu): nếu bác sĩ
TỰ NHỜ agent chạy script duyệt này (thay vì tự tay), chữ ký vẫn được tạo nhưng không còn ý nghĩa
độc lập — kỷ luật vận hành ("chỉ bác sĩ tự tay chạy") vẫn là lớp bảo vệ cuối cùng, không thể thay
hoàn toàn bằng kỹ thuật trong một hệ mà agent có quyền đọc toàn bộ filesystem.

Dùng:
    python3 tools/approve_gate.py --study <tên> --gate G4 \\
        --artifact exports/<tên>/G4_A5_SAP_FINAL_<tên>.md \\
        --reviewer-role "METHODS_STATISTICS_REVIEWER" --reviewer-ref "<mã/tên viết tắt, KHÔNG PII đầy đủ>"

G2 cần thêm metadata quyết định thật (số/ngày/hiệu lực, phiên bản protocol/ICF,
loại tuyển mẫu và đăng ký). Xem ``python3 tools/approve_gate.py --help``.

Role bắt buộc theo cổng (vá 2026-07-14 — nâng cấp kiểm soát PI/IRB/thống kê viên/
phản biện; G4 nới thêm PI vì doctrine hướng dẫn "Chủ nhiệm đề tài" tự ký khóa SAP
khi không có thống kê viên riêng; G8 mới thêm — trước đây bình duyệt không có cổng
cứng nào):
    G2  → IRB / IRB_ETHICS_COMMITTEE / ETHICS_COMMITTEE
    G4  → METHODS_STATISTICS_REVIEWER / BIOSTATISTICIAN / STATISTICIAN
          HOẶC PI / PI_PROJECT_OWNER / PRINCIPAL_INVESTIGATOR
    G5  → DATA_MANAGER / DATA_STEWARD / DATA_GOVERNANCE_QA_REVIEWER
          HOẶC PI / PI_PROJECT_OWNER / PRINCIPAL_INVESTIGATOR
    G8  → PHAN_BIEN / PEER_REVIEWER / EXTERNAL_REVIEWER (bình duyệt độc lập)
    G9  → PI / PI_PROJECT_OWNER / PRINCIPAL_INVESTIGATOR
    G10 → PI / PI_PROJECT_OWNER / PRINCIPAL_INVESTIGATOR

Sau khi chạy: exports/<tên>/approval_ledger.json có thêm 1 dòng phê duyệt, evidence_hash =
SHA256 của ĐÚNG nội dung file --artifact TẠI THỜI ĐIỂM CHẠY LỆNH NÀY. Nếu artifact bị sửa SAU
khi duyệt, lần kiểm tiếp theo (run_g6_auto.py/run_g9_auto.py/run_stats_analysis.py — các script
THỰC SỰ nối gate_contract.ledger_approved()) sẽ thấy hash KHÔNG khớp → không còn được coi là "đã
khóa" nữa — đây chính là ý nghĩa "ràng buộc mật mã" (khác hoàn toàn so với gõ tay "LOCKED" vào
checkpoint, vốn không biết nội dung có bị đổi sau đó hay không).

CHỐT THỨ TỰ KHÂU (29/11/2026): trước mọi bước ghi, lệnh đo các cổng ĐỨNG TRƯỚC cổng đang ký bằng
`buoc_dang_mo.khau_truoc_chua_khoa` — còn cổng nào chưa khoá (READY, DRAFT, chưa có tài liệu, không đo được) thì
TỪ CHỐI ký, không ghi ledger, chỉ đúng khâu cần quay lại. REJECTED và GATE_A/GATE_B không bị chặn. Ký theo đúng
thứ tự G0→G10: `python tools/buoc_dang_mo.py --study <mã>` in danh sách khoá theo thứ tự.

KHÔNG dùng để tự động hóa duyệt hàng loạt — mỗi lần gọi là một hành động có chủ ý của một người.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import buoc_dang_mo as BDM  # noqa: E402 — cần sys.path.insert trước
import g2_quality_gate as G2Q  # noqa: E402 — cần sys.path.insert trước
import g4_khung_gamble as G19  # noqa: E402 — §19 Gamble 2017/Hiemstra 2019 (08/12/2026)
import g4_quality_gate as G4Q  # noqa: E402 — cần sys.path.insert trước
import g5_quality_gate as G5Q  # noqa: E402 — cần sys.path.insert trước
import g8_quality_gate as G8Q  # noqa: E402 — cần sys.path.insert trước
import g9_quality_gate as G9Q  # noqa: E402 — cần sys.path.insert trước
import g10_quality_gate as G10Q  # noqa: E402 — cần sys.path.insert trước
import gate_contract as GC  # noqa: E402 — cần sys.path.insert trước

from app.utils.console import configure_unicode_console  # noqa: E402 — cần sys.path.insert trước
from runtime.approval_ledger import (  # noqa: E402 — cần sys.path.insert trước
    LEDGER_RECOVERY_HINT,
    ApprovalLedger,
    LedgerLockInvalidated,
    LedgerUnreadable,
    read_ledger_raw_strict,
)
from runtime.schemas import ApprovalDecisionEnum  # noqa: E402 — cần sys.path.insert trước

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


# SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15, phát hiện HIGH): trước
# đây KHÔNG có chỗ nào trong chuỗi khóa G4 thật (approve_gate.py →
# ApprovalLedger.add_approval() → gate_contract.ledger_approved()) kiểm nội
# dung artifact còn placeholder "[CẦN" hay chưa trước khi cho ký/coi LOCKED —
# khóa mật mã (evidence_hash + chữ ký) chỉ bảo vệ TÍNH TOÀN VẸN của một nội
# dung, không đảm bảo nội dung đó có Ý NGHĨA (không rỗng). Một SAP vừa sinh ra
# (nguyên placeholder "[CẦN BÁC SĨ ĐIỀN]" ở §2 kết cục chính/§5 covariates/
# §10 phần mềm+seed) vẫn ký được — phá vỡ mục đích chống HARKing/p-hacking mà
# G4 hướng tới. Tái dùng khái niệm đếm "[CẦN" đã có ở run_g4_auto.py::
# guardrail() R6, nhưng áp NGAY TRƯỚC lúc ký thay vì chỉ trên bản DRAFT gốc.
#
# VÁ 04/10/2026 (soát từng cổng G0–G10): tập này từng THIẾU §4 PHÂN TÍCH CHÍNH và §9 PHÂN TÍCH ĐỘ NHẠY — hai mục
# mà hướng dẫn nội dung SAP (Gamble C et al. JAMA 2017;318(23):2337-43) coi là lõi — trong khi run_g4_auto.py điền
# «[CẦN]» vào phương pháp chính khi thiết kế không có khuôn ⇒ SAP KÝ KHOÁ ĐƯỢC dù phân tích chính còn trống.
_G4_REQUIRED_SECTIONS = {
    "§1": "Tiêu chí nhận/loại (Quần thể phân tích)",
    "§2": "Kết cục chính",
    "§4": "Phân tích chính",
    "§5": "Covariates/Phân tích đa biến",
    "§9": "Phân tích độ nhạy",
    "§10": "Phần mềm + seed",
}
# VÁ 04/10/2026 (soát từng cổng, G4-02 — QĐ-1, mặc định an toàn chờ bác sĩ duyệt qua PR): SAP RCT ký khoá được khi
# §13 giữa kỳ/quy tắc dừng, §14 DMC, §15 tổn hại còn NGUYÊN placeholder — doctrine thiet-ke-nghien-cuu lại dạy «đạt G4
# khi 15 mục nếu RCT». Nay ba mục này BẮT BUỘC cho RCT (thiết kế khác không sinh chúng). SAP đã ký trước 04/10/2026
# không bị hạ cấp vì chúng (xem g4_quality_gate._G4_MUC_BAT_BUOC_TU_20261004).
_G4_REQUIRED_SECTIONS_RCT = {
    "§13": "Phân tích giữa kỳ / quy tắc dừng",
    "§14": "Hội đồng theo dõi dữ liệu (DMC/DSMB)",
    "§15": "Tổn hại; ngừng/đổi can thiệp và tuân thủ",
}


# 16/11/2026 (giả lập biến thể khó «kinh tế y tế»): đề tài khai cấu phần đánh giá kinh tế (gate_params.G1.
# economic_evaluation) ⇒ §16 của SAP BẮT BUỘC; SAP mang §16 thì cũng phải điền (như §13–§15).
_G4_REQUIRED_SECTIONS_KINH_TE = {"§16": "Đánh giá kinh tế y tế (CHEERS 2022)"}

# 08/12/2026 (đối chiếu từng mục Gamble 2017 — tools/g4_doi_chieu_gamble.py): ~19–20 mục của danh mục nội dung SAP
# (Gamble 2017, PMID 29260229; Hiemstra 2019 cho quan sát, PMID 31818263) không có ô nào trong khuôn ⇒ không cổng nào
# đòi. §19 gom chúng, BẮT BUỘC với RCT và thiết kế quan sát (thuần tập/bệnh–chứng/cắt ngang) — đủ TỪNG dòng (nguồn
# g4_khung_gamble.DONG_19) và không còn ô trống. SAP đã ký trước mốc không bị hạ cấp (g4_quality_gate
# ._G4_MUC_BAT_BUOC_TU_20261208).
_G4_REQUIRED_SECTIONS_GAMBLE = {G19.MUC_19: G19.NHAN_MUC_19}


def _g4_muc_bat_buoc(content: str, design_code: str | None = None, co_kinh_te: bool = False) -> dict[str, str]:
    """Tập mục bắt buộc của MỘT SAP: 6 mục lõi; thêm §13–§15 khi thiết kế là RCT HOẶC chính văn bản đã có các mục đó
    (SAP mang §13–§15 thì phải điền chúng — không cần biết thiết kế mới chặn được ô trống); thêm §16 khi G1 khai đánh
    giá kinh tế (`co_kinh_te`) HOẶC văn bản đã có §16."""
    muc = dict(_G4_REQUIRED_SECTIONS)
    co_muc_rct = any(re.search(rf"^#{{2,3}}\s+{re.escape(so)}\b", content, re.MULTILINE)
                     for so in _G4_REQUIRED_SECTIONS_RCT)
    if str(design_code or "").strip().lower() == "rct" or co_muc_rct:
        muc.update(_G4_REQUIRED_SECTIONS_RCT)
    if co_kinh_te or re.search(r"^#{2,3}\s+§16\b", content, re.MULTILINE):
        muc.update(_G4_REQUIRED_SECTIONS_KINH_TE)
    if G19.nhom_cua_thiet_ke(design_code) or re.search(rf"^#{{2,3}}\s+{G19.MUC_19}\b", content, re.MULTILINE):
        muc.update(_G4_REQUIRED_SECTIONS_GAMBLE)
    return muc


def _co_kinh_te_g1(study_dir: Path) -> bool:
    """G1 khai cấu phần đánh giá kinh tế (gate_params.G1.economic_evaluation không rỗng)?"""
    try:
        meta = json.loads((Path(study_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    g1 = ((meta.get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
    return bool(isinstance(g1, dict) and g1.get("economic_evaluation"))


def _g4_sections_still_draft(content: str, design_code: str | None = None, co_kinh_te: bool = False) -> list[str]:
    """Trả về danh sách mục §N BẮT BUỘC của SAP còn ô trống chưa điền HOẶC vắng hẳn.

    VÁ 04/10/2026 (soát từng cổng, G4-01): bản cũ `if start is None: continue` cho qua MỤC BẮT BUỘC VẮNG HẲN với lý do
    «biến thể thiết kế» — nhưng run_g4_auto.generate() in đủ §1–§12 có đánh số cho CẢ 8 thiết kế (định tính vẫn giữ
    số §5–§9, chỉ đổi tiêu đề), nên «vắng» chỉ có thể là bị XOÁ. Tái hiện: xoá trọn §2/§4/§7/§9 khỏi SAP cohort ⇒
    still_draft=[] ⇒ ký khoá một SAP không có kết cục chính lẫn phân tích chính. Nay mục bắt buộc vắng ⇒ «— VẮNG».
    Giữ ngoại lệ BH97: vắng SẠCH mọi mục ⇒ báo một lần «VẮNG SẠCH» (tài liệu rỗng/sai khuôn).

    Ranh giới thân mục: tới tiêu đề §-kế-tiếp HOẶC «## PHẦN» (cùng quy ước g4_quality_gate._section_body) — §15 của RCT
    là mục cuối PHẦN 3, không được nuốt chứng chỉ khoá PHẦN 5 (PHẦN 5 có tiêu chí riêng G4-AUTO-13).
    Ô trống nhận diện theo hợp đồng dùng chung `placeholder_contract` (CHUNG-B: «[CẦN», «[CAN …», «[TBD]», «<CẦN»…),
    không chỉ chuỗi «[CẦN»."""
    import placeholder_contract as PC  # noqa: PLC0415 — import lười, giữ thời gian nạp approve_gate

    lines = content.splitlines()
    muc_bat_buoc = _g4_muc_bat_buoc(content, design_code, co_kinh_te)
    ket_qua: list[str] = []
    tim_thay = 0
    for section_num, label in muc_bat_buoc.items():
        start = None
        for i, line in enumerate(lines):
            if re.match(rf'^#{{2,3}}\s+{re.escape(section_num)}\b', line):
                start = i
                break
        if start is None:
            ket_qua.append(f"{section_num} ({label}) — VẮNG")
            continue
        tim_thay += 1
        end = len(lines)
        for j in range(start + 1, len(lines)):
            if re.match(r'^#{2,3}\s+§\d', lines[j]) or re.match(r'^##\s+PHẦN', lines[j]):
                end = j
                break
        body = "\n".join(lines[start:end])
        # §19: từng dòng Gamble phải có mặt (xoá một dòng mà giữ tiêu đề mục vẫn bị bắt), rồi mới xét ô trống.
        thieu = G19.dong_thieu(body, G19.nhom_cua_thiet_ke(design_code)) if section_num == G19.MUC_19 else []
        if thieu:
            ket_qua.append(f"{section_num} ({label}) — THIẾU DÒNG Gamble {'; '.join(thieu)}")
        elif PC.co_o_trong(body):
            ket_qua.append(f"{section_num} ({label})")
    if tim_thay == 0:
        return [f"{so_muc} ({nhan}) — VẮNG SẠCH, tài liệu không có mục bắt buộc nào"
                for so_muc, nhan in muc_bat_buoc.items()]
    return ket_qua


# VÁ 04/10/2026 (soát từng cổng, CHUNG-D): bộ chấm G2/G8 cho trạng thái «sẵn sàng ký» khi tiêu chí MÁY đạt, kể cả khi
# một tiêu chí NGƯỜI vốn kiểm được TRƯỚC lúc ký còn REVIEW (G2: quyết định IRB có cấu trúc đủ trường; G8: bản nhận xét
# phản biện thật + khai COI/độc lập/AI của người phản biện). Tiêu chí phụ thuộc chính chữ ký (sổ cái) không nằm ở đây.
_TIEU_CHI_NGUOI_TRUOC_KY: dict[str, tuple[str, ...]] = {
    "G2": ("G2-HUMAN-01",),
    # VÁ 04/10/2026 (soát từng cổng G4): xác nhận EPV/VIF, cơ chế dữ liệu thiếu, nhóm nhỏ tiền định, vai trò người rà và
    # dấu nội dung SAP đều kiểm được TRƯỚC lúc ký. Thiếu chúng mà vẫn ghi sổ cái thì tầng sau (G5/G6 đọc
    # ledger_approved("G4")) mở dữ liệu trong khi G4 không bao giờ đạt PASS_G4_SAP_LOCKED.
    "G4": ("G4-HUMAN-04", "G4-HUMAN-05", "G4-HUMAN-06", "G4-HUMAN-07", "G4-HUMAN-08"),
    # 05/10/2026 (soát từng cổng G8-01): kết luận phản biện phải CHO PHÉP nộp (G8-HUMAN-06) — kiểm được TRƯỚC khi ký;
    # bản cũ ký được G8 khi người phản biện khuyến nghị TỪ CHỐI/SỬA LỚN hoặc kết luận «cần sửa thêm».
    "G8": ("G8-HUMAN-01", "G8-HUMAN-05", "G8-HUMAN-06"),
}


def _tieu_chi_nguoi_chua_dat(gate: str, report: dict) -> list[str]:
    """Các tiêu chí người kiểm được TRƯỚC khi ký mà chưa PASS (vắng trong báo cáo ⇒ coi là chưa đạt — fail-closed)."""
    hang: list = []
    for khoa in ("approval_criteria", "human_approval_criteria", "human_criteria"):
        v = report.get(khoa) if isinstance(report, dict) else None
        if isinstance(v, list):
            hang.extend(r for r in v if isinstance(r, dict))
    ra = []
    for tid in _TIEU_CHI_NGUOI_TRUOC_KY.get(gate, ()):
        row = next((r for r in hang if r.get("id") == tid), None)
        if row is None:
            ra.append(f"{tid}: không thấy trong báo cáo chấm (fail-closed)")
        elif row.get("status") != "PASS":
            ra.append(f"{tid}: {row.get('label')} ({row.get('evidence')})")
    return ra


def _valid_iso_date(value: str | None) -> bool:
    """Ngày G2 phải là ISO YYYY-MM-DD để so sánh không mơ hồ."""
    if not value:
        return False
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return False
    return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value))


def _thiet_ke_g4(study_dir: Path) -> str | None:
    """Mã thiết kế chuỗi của SAP sắp ký: G4_checkpoint.design_code (thiết kế SAP được sinh theo), vắng thì thiết kế các
    cổng đã ghi. Dùng để biết SAP có phải RCT (§13–§15 bắt buộc) — None khi không xác định (khi đó chính văn bản có
    §13–§15 vẫn bắt các mục đó phải điền)."""
    import skill_standards as SK  # noqa: PLC0415 — import lười

    try:
        cp = json.loads((study_dir / "G4_checkpoint.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        cp = {}
    tho = cp.get("design_code") if isinstance(cp, dict) else None
    if not (isinstance(tho, str) and tho.strip()):
        tho, _canh_bao = GC.resolve_design_code(study_dir, default="")
    return SK.ma_thiet_ke_chuoi(tho) if isinstance(tho, str) and tho.strip() else None


def _thiet_ke_cho_g2(study_dir: Path) -> tuple[str, list[str]]:
    """(mã thiết kế chuỗi, lỗi) cho bước ký G2: pin của bác sĩ trong study_meta đối chiếu thiết kế các cổng đã ghi."""
    import skill_standards as SK  # noqa: PLC0415 — import lười

    loi: list[str] = []
    try:
        meta = json.loads((study_dir / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        meta = {}
    pin_tho = meta.get("design_code") if isinstance(meta, dict) else None
    pin = SK.ma_thiet_ke_chuoi(pin_tho) if isinstance(pin_tho, str) else None
    cong, canh_bao = GC.resolve_design_code(study_dir, default="")
    cong = SK.ma_thiet_ke_chuoi(cong) if cong else None
    if canh_bao:
        loi.append("Thiết kế lệch giữa G1 và G2 — chạy lại G1/G2 cho khớp trước khi ký")
    if pin and cong and pin != cong:
        loi.append(f"Thiết kế bác sĩ ghim «{pin}» khác thiết kế các cổng đã ghi «{cong}» — thống nhất trước khi ký")
    return (pin or cong or ""), loi


def _hom_nay_muon_nhat() -> str:
    """Ngày «hôm nay» muộn nhất giữa giờ UTC và giờ máy (ISO) — mốc so «ngày không được ở tương lai».

    17/11/2026 (giả lập 15 kịch bản chạy qua nửa đêm): bác sĩ ở UTC+7 ký lúc 00:00–07:00 ghi ngày địa phương (17/11)
    trong khi ngày UTC vẫn là 16/11 ⇒ cổng từ chối «ngày phê duyệt ở tương lai» một quyết định ký đúng hôm nay. So với
    ngày muộn hơn của hai đồng hồ: vẫn chặn ngày thật sự ở tương lai, không chặn ngày hôm nay theo giờ địa phương."""
    return max(datetime.now(timezone.utc).date(), datetime.now().astimezone().date()).isoformat()


def _prepare_g2_attestation(
    args: argparse.Namespace,
    artifact_path: Path,
    evidence_content: str,
    study_dir: Path,
) -> tuple[str | None, list[str]]:
    """Kiểm semantic G2 và gắn attestation có cấu trúc vào đúng A3.

    Trả ``(nội_dung_mới, lỗi)``. Hàm không ký và không ghi ledger.
    """
    errors: list[str] = []

    # SỬA 2026-09-04 (Workflow đối kháng đa-agent vòng 2): trước đây kiểm tra
    # containment (nằm-trong-cây study_dir) ∧ tên file — nghĩa là một file MANG
    # ĐÚNG TÊN canonical đặt trong một THƯ MỤC CON bất kỳ của study_dir (vd
    # exports/<study>/thu-muc-con/G2_A3_ETHICS_PACKAGE_<study>.md) vẫn qua được,
    # trong khi vị trí canonical thật (out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md"
    # — nơi DUY NHẤT mà g2/g5/g9/g10_quality_gate.py, run_g6_auto.py,
    # run_stats_analysis.py, gen_research_docx.py đọc, không glob) chưa từng bị
    # đụng tới. Ký thành công trên file decoy đó ghi một bản ghi ledger đã niêm
    # phong với evidence_hash KHÔNG khớp nội dung file canonical — đúng loại
    # "nhiễu sổ audit" mà chốt full-path của G4/G5/G8/G9/G10 sinh ra để chặn,
    # nhưng G2 bị bỏ sót vì bị coi nhầm là "đã có cơ chế tương đương". Nay đổi
    # ĐIỀU KIỆN QUYẾT ĐỊNH thành so khớp TOÀN ĐƯỜNG DẪN, cùng khuôn 5 cổng kia;
    # giữ hai thông điệp lỗi riêng biệt (ngoài cây hoàn toàn vs đúng cây nhưng
    # sai vị trí/tên) để dễ chẩn đoán hơn khi bị từ chối.
    expected_name = f"G2_A3_ETHICS_PACKAGE_{args.study}.md"
    expected_artifact = study_dir / expected_name
    try:
        artifact_matches = artifact_path.resolve() == expected_artifact.resolve()
    except OSError:
        artifact_matches = False
    if not artifact_matches:
        try:
            artifact_path.resolve().relative_to(study_dir.resolve())
        except (OSError, ValueError):
            errors.append("Artifact G2 phải nằm trong đúng thư mục exports/<study>")
        else:
            errors.append(
                f"Artifact G2 phải là {expected_name} trong đúng thư mục đề tài "
                "(không được ở thư mục con)"
            )

    required = (
        ("g2_approval_number", "số quyết định/phê duyệt IRB"),
        ("g2_approval_date", "ngày phê duyệt"),
        ("g2_protocol_version", "phiên bản protocol được duyệt"),
        ("g2_ethics_decision", "loại quyết định đạo đức"),
        ("g2_recruitment_mode", "loại tuyển mẫu"),
        ("g2_registration_status", "trạng thái đăng ký"),
    )
    for field, label in required:
        if not str(getattr(args, field, "") or "").strip():
            errors.append(f"Thiếu {label}")

    if args.g2_approval_date and not _valid_iso_date(args.g2_approval_date):
        errors.append("--g2-approval-date phải theo YYYY-MM-DD")
    elif (
        args.g2_approval_date
        and args.g2_approval_date > _hom_nay_muon_nhat()
    ):
        errors.append("--g2-approval-date không được ở tương lai")
    if args.g2_valid_until and not _valid_iso_date(args.g2_valid_until):
        errors.append("--g2-valid-until phải theo YYYY-MM-DD")
    elif (
        args.g2_valid_until
        and args.g2_valid_until < datetime.now(timezone.utc).date().isoformat()
    ):
        errors.append("Quyết định G2 đã hết hiệu lực")
    if not args.g2_valid_until and not args.g2_no_expiry_confirmed:
        errors.append(
            "Phải có --g2-valid-until hoặc --g2-no-expiry-confirmed"
        )
    if args.g2_valid_until and args.g2_no_expiry_confirmed:
        errors.append(
            "Không dùng đồng thời --g2-valid-until và --g2-no-expiry-confirmed"
        )
    if (
        args.g2_approval_date
        and args.g2_valid_until
        and _valid_iso_date(args.g2_approval_date)
        and _valid_iso_date(args.g2_valid_until)
        and args.g2_valid_until < args.g2_approval_date
    ):
        errors.append("Ngày hết hiệu lực không được trước ngày phê duyệt")
    if not args.g2_icf_version and not args.g2_icf_waiver_approved:
        errors.append(
            "Phải có --g2-icf-version hoặc --g2-icf-waiver-approved"
        )
    if args.g2_icf_version and args.g2_icf_waiver_approved:
        errors.append(
            "Không dùng đồng thời phiên bản ICF và xác nhận miễn ICF"
        )

    # VÁ 04/10/2026 (soát từng cổng, CHUNG-D): bản cũ đọc design_code từ G2_checkpoint.json — tệp KHÔNG ký, sửa tay
    # được — để quyết định có bắt đăng ký hay không. Nay lấy thiết kế bác sĩ GHIM (study_meta) đối chiếu với thiết
    # kế các cổng đã ghi (gate_contract.resolve_design_code); hai nơi lệch nhau ⇒ từ chối, không tự chọn một bên.
    design_code, design_errors = _thiet_ke_cho_g2(study_dir)
    errors.extend(design_errors)
    if design_code == "rct" and args.g2_recruitment_mode != "PROSPECTIVE_NEW_PARTICIPANTS":
        errors.append("RCT phải ghi --g2-recruitment-mode PROSPECTIVE_NEW_PARTICIPANTS (tuyển mới tiến cứu)")
    registration_required = (
        args.g2_recruitment_mode == "PROSPECTIVE_NEW_PARTICIPANTS"
        or design_code == "sr_ma"
    )
    if registration_required:
        if args.g2_registration_status != "REGISTERED":
            errors.append(
                "Thiết kế này phải có trạng thái REGISTERED "
                "(registry người tham gia hoặc registry protocol phù hợp)"
            )
        for field, label in (
            ("g2_registry", "tên registry"),
            ("g2_registration_id", "mã đăng ký"),
            ("g2_registration_date", "ngày đăng ký"),
        ):
            if not str(getattr(args, field, "") or "").strip():
                errors.append(f"Thiếu {label}")
        if args.g2_registration_date and not _valid_iso_date(args.g2_registration_date):
            errors.append("--g2-registration-date phải theo YYYY-MM-DD")
        elif (
            args.g2_registration_date
            and args.g2_registration_date
            > _hom_nay_muon_nhat()
        ):
            errors.append("--g2-registration-date không được ở tương lai")
    elif args.g2_registration_status != "NOT_REQUIRED":
        errors.append(
            "Không tuyển mới phải ghi --g2-registration-status NOT_REQUIRED"
        )

    if args.g2_first_enrolment_date:
        if not _valid_iso_date(args.g2_first_enrolment_date):
            errors.append("--g2-first-enrolment-date phải theo YYYY-MM-DD")
        elif (
            args.g2_registration_date
            and _valid_iso_date(args.g2_registration_date)
            and args.g2_registration_date > args.g2_first_enrolment_date
        ):
            errors.append("Ngày đăng ký không được muộn hơn ngày tuyển đầu tiên")
        if G2Q.tuyen_truoc_chap_thuan(G2Q._parse_iso_date(args.g2_first_enrolment_date),
                                      G2Q._parse_iso_date(args.g2_approval_date),
                                      G2Q._g2_meta(GC.load_study_meta(study_dir))):
            errors.append(G2Q.LOI_TUYEN_TRUOC_CHAP_THUAN)
    if design_code == "sr_ma":
        if not args.g2_first_search_date:
            errors.append("SR/MA phải có --g2-first-search-date")
        elif not _valid_iso_date(args.g2_first_search_date):
            errors.append("--g2-first-search-date phải theo YYYY-MM-DD")
        elif (
            args.g2_registration_date
            and _valid_iso_date(args.g2_registration_date)
            and args.g2_registration_date > args.g2_first_search_date
        ):
            errors.append("Đăng ký protocol muộn hơn ngày bắt đầu tìm kiếm")

    unresolved = G2Q.unresolved_critical_placeholders(evidence_content)
    if unresolved:
        errors.append(
            f"Hồ sơ còn {len(unresolved)} placeholder khoa học/vận hành '[CẦN]'"
        )

    if errors:
        return None, errors

    base = G2Q.strip_attestation(evidence_content)
    # VÁ 04/10/2026 (soát từng cổng, G2-08): ghi DẤU ĐẦU VÀO (thiết kế + quyết định G1 + cỡ mẫu G3) mà Hội đồng duyệt —
    # sửa đề cương/cỡ mẫu sau khi ký làm validate_attestation thất bại (cần sửa đổi đề cương được Hội đồng duyệt).
    dau_dau_vao, thanh_phan_dau = G2Q.dau_dau_vao_g2(study_dir)
    attestation = {
        "schema_version": G2Q.ATTESTATION_SCHEMA,
        "study": args.study,
        "ethics_decision": args.g2_ethics_decision,
        "ethics_committee_ref": args.g2_ethics_committee_ref or args.reviewer_ref,
        "ethics_committee_ref_source": (
            "explicit" if args.g2_ethics_committee_ref else "reviewer_ref_fallback"
        ),
        "approval_number": args.g2_approval_number,
        "approval_date": args.g2_approval_date,
        "valid_until": args.g2_valid_until,
        "no_expiry_confirmed": bool(args.g2_no_expiry_confirmed),
        "approval_scope": args.g2_approval_scope or args.scope,
        "approved_protocol_version": args.g2_protocol_version,
        "approved_icf_version": args.g2_icf_version,
        "icf_waiver_approved": bool(args.g2_icf_waiver_approved),
        "recruitment_mode": args.g2_recruitment_mode,
        "first_enrolment_date": args.g2_first_enrolment_date,
        "first_search_date": args.g2_first_search_date,
        "registration": {
            "required": registration_required,
            "status": args.g2_registration_status,
            "registry": args.g2_registry,
            "registration_id": args.g2_registration_id,
            "registration_date": args.g2_registration_date,
        },
        "package_sha256_before_attestation": hashlib.sha256(
            base.encode("utf-8")
        ).hexdigest(),
        "dau_dau_vao": dau_dau_vao,
        "dau_dau_vao_gom": {"design_code": thanh_phan_dau.get("design_code"), "g3_n": thanh_phan_dau.get("g3_n"),
                            "khoa_g1": sorted((thanh_phan_dau.get("g1") or {}).keys())},
        "attested_at": datetime.now(timezone.utc).isoformat(),
        "pii_policy": "Reviewer reference only; no full name/contact/identity document.",
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }
    return G2Q.append_attestation(base, attestation), []


class LedgerTailChanged(RuntimeError):
    """Đuôi sổ cái đọc lại DƯỚI KHOÁ khác đuôi đã dùng để ký prev_hash (#27) — một
    tiến trình khác vừa ghi xen vào. Không ghi; chạy lại lệnh."""


def bao_loai_khoa_ky(signature: str, role_group: str, gate: str) -> list:
    """Các dòng báo người duyệt biết bản ghi vừa được ký bằng LOẠI KHOÁ nào và mức bảo đảm thật của nó.

    SỬA 18/10/2026 (đo thật trên C1a: PI ký G10 hai lần đều được báo «khóa CHUNG của máy», trong khi sổ cái ghi
    `ed1:role:…`): bản cũ chỉ hỏi `per_role_key_available()` — khoá HMAC theo vai — nên chữ ký Ed25519 (mà
    `sign_approval()` ƯU TIÊN khi nhóm vai có khoá riêng Ed25519) bị báo nhầm là khoá chung, hạ thấp mức bảo đảm thật.
    Nay suy loại khoá từ CHÍNH chuỗi chữ ký vừa ký, bằng hai hàm đọc chính thức `signature_scheme`/`signature_scope`."""
    ban_ghi = {"approver_signature": signature}
    scheme, scope = GC.signature_scheme(ban_ghi), GC.signature_scope(ban_ghi)
    if scheme == "ed1" and scope == GC.SIGNATURE_SCOPE_ROLE:
        return [
            f"🔑 Đã ký bằng KHÓA RIÊNG Ed25519 của nhóm {role_group} (chữ ký bất đối xứng «ed1:role»).",
            "   → Xác minh chỉ cần KHÓA CÔNG (config/gate_ed25519_pubkeys/): máy kiểm không cần giữ bí mật.",
            "   ⚠️  GIỚI HẠN THẬT: khóa riêng đang nằm trên máy đã ký — ai truy cập được máy đó thì ký được vai",
            f"      {role_group}. Chữ ký chứng minh người giữ khóa riêng đã ký, KHÔNG chứng minh người đó độc lập",
            "      với chủ nhiệm đề tài nếu hai người dùng chung máy hoặc chung khóa.",
        ]
    if scope == GC.SIGNATURE_SCOPE_ROLE:
        # SỬA 2026-07-26 vòng 2: dòng này TỪNG ghi "bằng chứng TÁCH VAI TRÒ thật" — red-team độc lập chỉ ra là NÓI
        # QUÁ. HMAC đối xứng: máy này xác minh được nghĩa là chính nó đang giữ khóa đó, nên không thể loại trừ khả
        # năng chủ nhiệm đề tài tự ký. Nói đúng mức bảo đảm thay vì trấn an.
        return [
            f"🔑 Đã ký bằng KHÓA RIÊNG HMAC của nhóm {role_group} (~/.ebm-secrets/gate_approval_key_{role_group}).",
            "   → Tách bạch VẬN HÀNH: khóa riêng cho vai trò này, không dùng chung với vai trò khác.",
            "   ⚠️  KHÔNG phải bằng chứng mật mã về tính độc lập: máy này xác minh được",
            "      nghĩa là chính nó đang giữ khóa đó. Bảo đảm độc lập thật cần chữ ký",
            "      bất đối xứng (người duyệt giữ khóa riêng, máy chỉ giữ khóa công).",
        ]
    if scope == GC.SIGNATURE_SCOPE_SHARED:
        dong = [
            "🔑 Đã ký bằng khóa CHUNG của máy (~/.ebm-secrets/gate_approval_key).",
            "   ⚠️  GIỚI HẠN THẬT — nói rõ để không hiểu nhầm mức bảo đảm: khóa chung ký được",
            "      MỌI vai trò, nên chữ ký này CHỨNG MINH 'có người truy cập được máy đã ký',",
            "      KHÔNG chứng minh người ký độc lập với chủ nhiệm đề tài.",
        ]
        if role_group in ("IRB", "INDEPENDENT_PEER_REVIEWER"):
            dong += [f"      Với {gate} ({role_group}) — vai trò BẮT BUỘC phải độc lập — muốn có",
                     "      bằng chứng tách vai trò thật, tạo khóa riêng cho người duyệt đó:",
                     f"      python3 tools/setup_gate_approval_key.py --role {role_group}"]
        return dong
    # Không nhận ra định dạng: KHÔNG đoán loại khoá — báo để kiểm lại, không trấn an.
    return [f"⚠️  Đã ký nhưng không nhận ra định dạng chữ ký («{str(signature).split(':', 1)[0]}…»).",
            "   Không suy được loại khóa — kiểm lại chữ ký bằng gate_contract.verify_approval_signature()",
            "   trước khi dựa vào phê duyệt này."]


def loi_bao_da_ghi(decision: str, gate: str) -> tuple[str, str]:
    """(dòng tiêu đề, dòng ý nghĩa) in sau khi ghi sổ cái — nói ĐÚNG quyết định vừa ghi.

    22/12/2026 (chạy thử QĐ-1): lệnh `--decision REJECTED` từng in «✅ Đã ghi phê duyệt THẬT» — người thu hồi chữ ký đọc
    màn hình tưởng vừa phê duyệt."""
    if decision == "REJECTED":
        return (f"⛔ Đã ghi QUYẾT ĐỊNH TỪ CHỐI (REJECTED) cho {gate} — KHÔNG phải phê duyệt",
                "   Phê duyệt cũ của cùng vai không còn hiệu lực: bản ghi mới nhất là từ chối, cổng không mở.\n"
                "      Khi tới lượt, người có vai ký lại bằng một bản ghi APPROVED mới.")
    if decision == "CONDITIONAL":
        return (f"📝 Đã ghi quyết định CÓ ĐIỀU KIỆN (CONDITIONAL) cho {gate} — chưa phải phê duyệt",
                "   Cổng chỉ mở khi có bản ghi APPROVED của đúng vai.")
    return (f"✅ Đã ghi phê duyệt THẬT cho {gate}",
            "   ⚠️  Nếu file artifact bị sửa SAU thời điểm này, phê duyệt sẽ KHÔNG còn khớp hash\n"
            "      (lần kiểm tiếp theo sẽ coi như chưa duyệt) — đúng ý nghĩa ràng buộc mật mã.")


def hoi_mat_khau_ed(group: str) -> Optional[bytes]:
    """Nguồn mật khẩu khoá Ed25519 (QĐ-2, bác sĩ duyệt 21/12/2026 «Duyệt B — mã hoá bằng mật khẩu (Khuyến nghị)»):
    CHỈ hỏi ở Terminal có TTY (người giữ vai gõ); tiến trình không TTY (agent, lịch nền, ống dẫn) ⇒ None ⇒ không ký."""
    import getpass  # noqa: PLC0415

    if not (sys.stdin and sys.stdin.isatty()):
        return None
    try:
        mk = getpass.getpass(f"Mật khẩu khoá Ed25519 vai {group} (gõ không hiện chữ): ")
    except (EOFError, KeyboardInterrupt):
        return None
    return mk.encode("utf-8") if mk else None


def main() -> int:
    configure_unicode_console()
    ap = argparse.ArgumentParser(description=__doc__.split("Dùng:")[0])
    ap.add_argument("--study", required=True, help="Tên đề tài (khớp thư mục exports/<tên>)")
    ap.add_argument(
        "--gate",
        required=True,
        choices=["G2", "G4", "G5", "G8", "G9", "G10", "GATE_A", "GATE_B"],
    )
    ap.add_argument("--artifact", required=True, help="File đại diện cho nội dung được duyệt (SAP/checkpoint/...)")
    ap.add_argument("--reviewer-role", required=True, help='vd "Chủ nhiệm đề tài", "Nghiên cứu viên chính"')
    ap.add_argument("--reviewer-ref", required=True,
                    help="Mã/tên viết tắt định danh người duyệt — KHÔNG ghi tên đầy đủ/CCCD/số điện thoại")
    ap.add_argument("--scope", default="", help="Mô tả ngắn phạm vi duyệt (tùy chọn)")
    ap.add_argument("--decision", default="APPROVED", choices=["APPROVED", "REJECTED", "CONDITIONAL"])
    # G2 hard gate: metadata chỉ bắt buộc khi ghi quyết định APPROVED. Agent
    # không được chạy lệnh này; người có thẩm quyền IRB tự nhập dữ kiện thật.
    # SỬA 2026-07-30 (audit toàn diện G0-G10, G2-F5): --reviewer-ref là định
    # danh NGƯỜI DUYỆT dùng CHUNG cho MỌI gate/vai trò (help text: "định danh
    # người duyệt"), không phải mã Hội đồng Đạo đức — trước đây ethics_
    # committee_ref luôn = reviewer_ref nên validate_attestation() kiểm
    # "không rỗng" vacuously PASS với bất kỳ giá trị reviewer_ref nào, kể cả
    # khi đó KHÔNG phải mã hội đồng thật. Cờ này TÙY CHỌN để tách biệt ngữ
    # nghĩa; thiếu thì fallback về reviewer_ref (giữ nguyên hành vi CLI cũ,
    # không phá vỡ test/luồng ký hiện có) và G2-AUTO-09 chỉ REVIEW nhắc bác
    # sĩ, không BLOCK cổng.
    ap.add_argument(
        "--g2-ethics-committee-ref",
        help="Mã/tên viết tắt Hội đồng Đạo đức đã duyệt (khác --reviewer-ref "
        "là định danh người duyệt chung); thiếu thì fallback về --reviewer-ref",
    )
    ap.add_argument("--g2-approval-number")
    ap.add_argument("--g2-approval-date")
    ap.add_argument("--g2-valid-until")
    ap.add_argument("--g2-no-expiry-confirmed", action="store_true")
    ap.add_argument("--g2-protocol-version")
    ap.add_argument("--g2-icf-version")
    ap.add_argument("--g2-icf-waiver-approved", action="store_true")
    ap.add_argument(
        "--g2-ethics-decision",
        choices=["APPROVED", "EXEMPT", "WAIVER"],
    )
    ap.add_argument(
        "--g2-recruitment-mode",
        choices=[
            "PROSPECTIVE_NEW_PARTICIPANTS",
            "RETROSPECTIVE_SECONDARY_DATA",
            "NOT_APPLICABLE",
        ],
    )
    ap.add_argument(
        "--g2-registration-status",
        choices=["REGISTERED", "NOT_REQUIRED"],
    )
    ap.add_argument("--g2-registry")
    ap.add_argument("--g2-registration-id")
    ap.add_argument("--g2-registration-date")
    ap.add_argument("--g2-first-enrolment-date")
    ap.add_argument("--g2-first-search-date")
    ap.add_argument("--g2-approval-scope")
    args = ap.parse_args()
    return _ky_co_hoan_nguyen(args)


# Trạng thái một lượt ký: đã ghi sổ cái chưa (sau mốc này KHÔNG hoàn nguyên artifact — bản ghi đã ràng buộc đúng byte).
_TRANG_THAI_KY = {"da_ghi_so_cai": False}


def _hoan_nguyen_artifact(path: Path, goc: bytes | None) -> None:
    """Trả artifact về ĐÚNG byte trước lệnh nếu lệnh thất bại trước khi ghi sổ cái (CHUNG-D, soát 04/10/2026)."""
    if goc is None or _TRANG_THAI_KY["da_ghi_so_cai"]:
        return
    try:
        if path.read_bytes() != goc:
            path.write_bytes(goc)
            print(f"↩️  Đã hoàn nguyên {path.name} về đúng byte trước lệnh — không ký thì không để lại thay đổi "
                  "dở dang.")
    except OSError as exc:
        print(f"⚠️  Không hoàn nguyên được {path.name}: {exc} — cần kiểm tra tay trước khi chạy lại.")


def _ky_co_hoan_nguyen(args: argparse.Namespace) -> int:
    """Chạy _ky(); lệnh trả mã ≠ 0 hoặc ném lỗi TRƯỚC khi ghi sổ cái ⇒ hoàn nguyên artifact.

    VÁ 04/10/2026 (soát từng cổng, CHUNG-D): G2 ghi phụ lục quyết định IRB vào gói đạo đức, G10 dọn needs_input khỏi
    checkpoint — đều TRƯỚC khi chấm; chấm thất bại thì tệp vẫn mang thay đổi đó dù không có chữ ký nào."""
    artifact_path = Path(args.artifact)
    try:
        goc = artifact_path.read_bytes() if artifact_path.is_file() else None
    except OSError:
        goc = None
    _TRANG_THAI_KY["da_ghi_so_cai"] = False
    try:
        rc = _ky(args)
    except BaseException:
        _hoan_nguyen_artifact(artifact_path, goc)
        raise
    if rc != 0:
        _hoan_nguyen_artifact(artifact_path, goc)
    return rc


def _chot_bo_may(args: argparse.Namespace, study_dir: Path) -> int:
    """CHỐT TOÀN VẸN BỘ MÁY (21/12/2026 — P0, phát hiện F3 của đánh giá khoá cổng 21/12): ký ghi sổ cái THẬT của đề tài
    nằm trong repo này ⇒ mã đang chạy phải trùng HEAD = origin ở vùng khoá và sync_safety không 🔴 (`tools/
    toan_ven_bo_may.py`). OneDrive từng để mã 05–17/12 trên đĩa khi HEAD là 20/12 — ký lúc đó thì bộ chấm cổng và chữ
    ký chạy bằng luật cũ. Đích ngoài repo (thư mục tạm của kiểm thử) ⇒ chốt không áp. Trả 0 khi được ký."""
    import toan_ven_bo_may as TVBM  # noqa: PLC0415

    kq = TVBM.kiem_truoc_ghi(study_dir, f"ký {args.gate}")
    for x in kq["canh_bao"]:
        print(f"⚠️  {x}")
    if kq["cho_ghi"]:
        return 0
    print(f"✗ TỪ CHỐI ký {args.gate} — bộ máy khoá chưa toàn vẹn:")
    for x in kq["ly_do"]:
        print(f"   - {x}")
    print("   Đo riêng: python tools/toan_ven_bo_may.py. Không ghi ledger.")
    return 1


def _chot_thu_tu_khau(args: argparse.Namespace, study_dir: Path) -> int:
    """CHỐT THỨ TỰ KHÂU (bác sĩ 22/11 + 29/11/2026): chỉ khoá một cổng khi MỌI khâu trước nó đã khoá.

    «Khi một cổng chưa hoàn thiện thì hệ thống phải quay lại bước đó để sửa, kiểm tra lại, sau khi đạt chuẩn thì
    khoá bước đó và mới cho phép chuyển sang bước tiếp theo.» Trước đây thứ tự chỉ là khuyến nghị (buoc_dang_mo in
    ra) cộng vài phép kiểm cổng liền trước; nay ký cổng sau khi khâu trước còn mở bị TỪ CHỐI, không ghi ledger.
    REJECTED không bị chặn (ghi nhận từ chối không mở cổng nào). GATE_A/GATE_B ngoài chuỗi G0–G10. Không đo được các
    khâu trước ⇒ từ chối (fail-closed). Trả 0 khi được phép ký."""
    if args.decision == "REJECTED" or args.gate not in BDM.CONG:
        return 0
    try:
        chua = BDM.khau_truoc_chua_khoa(args.study, args.gate, study_dir)
    except Exception as exc:  # noqa: BLE001 — không đo được ⇒ không cho khoá
        print(f"✗ TỪ CHỐI ký {args.gate} — không đo được các khâu trước: {type(exc).__name__}: {str(exc)[:160]}")
        print("   Không ghi ledger. Chạy: python tools/buoc_dang_mo.py --study <mã> để xem khâu nào hỏng.")
        return 1
    if not chua:
        return 0
    print(f"✗ TỪ CHỐI ký {args.gate} — khâu trước CHƯA khoá (chỉ khoá đúng thứ tự G0→G10):")
    for x in chua:
        print(f"   - {x['gate']} [{x['muc']}]: {x['ly_do']}")
    print(f"   Quay lại khâu {chua[0]['gate']}: sửa tại nguồn → kiểm bằng chốt của chính nó → đạt chuẩn thì khoá, "
          f"rồi mới ký {args.gate}.")
    print(f"   Xem: python tools/buoc_dang_mo.py --study {args.study}. Không ghi ledger.")
    return 1


def _chot_cua_vao(args: argparse.Namespace, study_dir: Path) -> int:
    """CHỐT CỬA VÀO (06/12/2026): không ký cổng khi đầu vào `gate_params` của G0…cổng đó sai hợp đồng.

    Cổng chất lượng đọc `study_meta.json` thô: giá trị sai kiểu bị nuốt im lặng (vd `G3.icc = "0,05"` ⇒ «chưa khai»,
    `G2.registration_date = "15/01/2027"` ⇒ «chưa có ngày», tệp có BOM ⇒ cả study_meta coi như rỗng) nên cổng có thể
    PASS trên một quyết định mà nó không đọc được. Nay ký dùng CÙNG phép kiểm với bộ sinh (`cua_vao_cong.kiem_thu_muc`
    đến cổng đang ký): còn LỖI ⇒ TỪ CHỐI, in từng trường kèm cách ghi chuẩn. REJECTED và GATE_A/GATE_B không qua chốt
    này. Không đo được ⇒ từ chối (fail-closed). Trả 0 khi được phép ký."""
    if args.decision == "REJECTED" or args.gate not in BDM.CONG:
        return 0
    import cua_vao_cong as CV  # noqa: PLC0415 — nạp trễ như các chốt khác

    try:
        phat_hien = CV.kiem_thu_muc(study_dir, args.gate)
    except Exception as exc:  # noqa: BLE001 — không đo được đầu vào ⇒ không cho khoá
        print(f"✗ TỪ CHỐI ký {args.gate} — không kiểm được cửa vào: {type(exc).__name__}: {str(exc)[:160]}")
        print(f"   Không ghi ledger. Xem: python tools/cua_vao_cong.py kiem --study {args.study} "
              f"--den-cong {args.gate}")
        return 1
    loi = [x for x in phat_hien if x.muc == CV.LOI]
    if not loi:
        return 0
    print(f"✗ TỪ CHỐI ký {args.gate} — đầu vào gate_params SAI hợp đồng ({len(loi)} lỗi); cổng không đọc được đúng "
          "quyết định đã ghi:")
    for x in loi:
        print(x.dong())
    print(f"   Sửa study_meta.json theo cách ghi chuẩn → chạy lại bộ sinh → chấm lại → mới ký. Kiểm: python "
          f"tools/cua_vao_cong.py kiem --study {args.study} --den-cong {args.gate}. Không ghi ledger.")
    return 1


def _chot_ba_truc(args: argparse.Namespace, study_dir: Path) -> int:
    """CHỐT BA TRỤC (bác sĩ 01/12/2026): chỉ khoá bước hiện tại khi đủ khoa học · đạo đức & nguyên tắc · chất lượng.

    «Không cho phép bất kỳ nghiên cứu nào chuyển sang bước tiếp theo cho đến khi bước hiện tại đáp ứng đầy đủ các tiêu
    chuẩn khoa học, đạo đức và chất lượng đã được định nghĩa trước, đồng thời mọi quyết định phải có khả năng giải thích
    và truy vết.» Trước bản vá, đường ký chỉ kiểm thứ tự khâu + bộ chấm của chính cổng; nguyên tắc riêng của cổng
    (`config/nguyen_tac_cong.json`, bác sĩ duyệt 30/11), sổ khoá, CAPA mở, vết kiểm toán hỏng chỉ được `trinh-ky` BÁO —
    người ký vẫn ký được. Nay `nguyen_tac_cong.kiem_ba_truc` là điều kiện ký: còn lý do ở bất kỳ trục nào ⇒ TỪ CHỐI
    (in từng lý do theo trục + lệnh xem), mỗi lần kiểm để lại MỘT sự kiện trong vết kiểm toán băm chuỗi; không đo
    được hay không ghi được vết ⇒ từ chối (fail-closed). Bác sĩ đã cho qua đúng bộ lý do hiện tại ⇒ ký được, in rõ.
    REJECTED và GATE_A/GATE_B không qua chốt này (như chốt thứ tự khâu). Trả 0 khi được phép ký."""
    if args.decision == "REJECTED" or args.gate not in BDM.CONG:
        return 0
    import nguyen_tac_cong as NTC  # noqa: PLC0415 — nạp trễ: tránh vòng import, test thay được trong sys.modules

    try:
        kq = NTC.kiem_ba_truc(args.study, args.gate, study_dir, ghi_vet=True)
    except Exception as exc:  # noqa: BLE001 — không đo/không ghi được vết ⇒ không cho khoá
        print(f"✗ TỪ CHỐI ký {args.gate} — không kiểm được ba trục hoặc không ghi được vết kiểm toán: "
              f"{type(exc).__name__}: {str(exc)[:160]}")
        print(f"   Không ghi ledger. Xem: python tools/nguyen_tac_cong.py ba-truc --study {args.study} "
              f"--cong {args.gate}")
        return 1
    vet = kq.get("vet") or {}
    dau_vet = f"vết kiểm toán #{vet.get('stt')} băm {str(vet.get('bam'))[:12]}"
    if not kq["cho_ky"]:
        print(f"✗ TỪ CHỐI ký {args.gate} — bước hiện tại CHƯA đủ ba trục ({kq['trang_thai']}; {dau_vet}):")
        for t in NTC.TRUC:
            for x in kq["theo_truc"][t]:
                print(f"   - [{NTC.TEN_TRUC[t]}] {x}")
        print("   Sửa tại nguồn của khâu này → kiểm lại bằng chốt của nó → đủ ba trục mới khoá. Cho qua là quyền của "
              "bác sĩ (nguyen_tac_cong.py cho-qua ghi nguyên văn lời bác sĩ). Không ghi ledger.")
        return 1
    if kq["trang_thai"] == "BAC_SI_CHO_QUA":
        q = kq.get("quyet_dinh_bac_si") or {}
        print(f"⚖ {args.gate}: bác sĩ đã cho qua lúc {q.get('luc')} — «{q.get('loi_bac_si')}». Lý do chặn vẫn được "
              f"ghi ({dau_vet}).")
    else:
        print(f"✓ Ba trục {args.gate} đạt ({kq['trang_thai']}; {dau_vet}).")
    for x in kq.get("trung_thuc") or []:
        print(f"   ⓘ {x}")
    return 0


def _ky(args: argparse.Namespace) -> int:
    """Thân lệnh ký (tách khỏi main 04/10/2026 để main hoàn nguyên artifact khi lệnh thất bại)."""
    artifact_path = Path(args.artifact)
    if not artifact_path.exists():
        print(f"✗ Không thấy file artifact: {artifact_path}")
        return 1
    if not GC.reviewer_role_satisfies_gate(args.gate, args.reviewer_role):
        print(f"✗ Role người duyệt không đúng stakeholder bắt buộc cho {args.gate}.")
        print(f"   {args.gate} cần: {GC.required_reviewer_role_hint(args.gate)}")
        print("   Không ghi ledger để tránh cổng có approval nhưng sai thẩm quyền.")
        return 1
    study_dir = Path(__file__).resolve().parents[1] / "exports" / args.study
    if not study_dir.exists():
        print(f"✗ Không thấy thư mục đề tài: {study_dir}")
        return 1
    # VÁ 2026-09-26 (#8): kiểm sổ cái đọc được NGAY ĐẦU — trước mọi bước ghi artifact
    # (attestation G2, checkpoint G10…) và trước khi ký. Sổ tồn tại mà hỏng ⇒ mã 1.
    try:
        read_ledger_raw_strict(study_dir / "approval_ledger.json")
    except LedgerUnreadable as exc:
        print(f"✗ TỪ CHỐI ghi phê duyệt — sổ cái KHÔNG đọc được: {exc}")
        print(LEDGER_RECOVERY_HINT)
        return 1
    rc_bo_may = _chot_bo_may(args, study_dir)
    if rc_bo_may:
        return rc_bo_may
    rc_thu_tu = _chot_thu_tu_khau(args, study_dir)
    if rc_thu_tu:
        return rc_thu_tu
    rc_cua_vao = _chot_cua_vao(args, study_dir)
    if rc_cua_vao:
        return rc_cua_vao
    rc_ba_truc = _chot_ba_truc(args, study_dir)
    if rc_ba_truc:
        return rc_ba_truc
    # RÀNG BUỘC HASH VÀO ĐÚNG BYTES TRÊN ĐĨA (vá 2026-07-09): make_human_approval tính
    # evidence_hash = sha256(evidence_content.encode("utf-8")), CÒN _ledger_approved ở
    # run_g6/run_g9/run_stats_analysis kiểm sha256(artifact_path.read_bytes()). Hai bên
    # CHỈ khớp khi content.encode("utf-8") == bytes gốc. read_text(errors="replace") cũ
    # có thể thay byte hỏng bằng U+FFFD → hash lệch ÂM THẦM (bác sĩ duyệt thật mà cổng
    # vẫn báo "chưa duyệt" — fail-closed nhưng khó hiểu, nhất là repo đồng bộ Mac↔Windows
    # dễ dính BOM). Nay decode STRICT: file UTF-8 hợp lệ (kể cả có BOM) round-trip đúng
    # byte; file KHÔNG phải UTF-8 → báo lỗi RÕ thay vì tạo hash lệch (fail loud > fail silent).
    try:
        evidence_content = artifact_path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        print(f"✗ Artifact không phải UTF-8 hợp lệ, không thể ràng buộc hash an toàn: {artifact_path}")
        print("   (Kiểm tra lại encoding file — mọi artifact pipeline phải là UTF-8 không BOM.)")
        return 1

    if args.gate == "G2" and args.decision == "APPROVED":
        prepared, g2_errors = _prepare_g2_attestation(
            args,
            artifact_path,
            evidence_content,
            study_dir,
        )
        if g2_errors:
            print("✗ TỪ CHỐI ký G2 — hồ sơ/metadata phê duyệt chưa đủ:")
            for item in g2_errors:
                print(f"   - {item}")
            print("   Không ghi ledger và không tự suy diễn quyết định IRB.")
            return 1
        evidence_content = prepared or evidence_content
        artifact_path.write_text(evidence_content, encoding="utf-8", newline="\n")

        # SỬA 2026-08-24 (audit đa-agent G0-G10): trước đây tiêu chí đầy đủ của
        # G2Q (24 mục WHO TRDS, guardrail, đăng ký...) chỉ được gọi SAU khi ledger
        # đã ghi (dòng advisory cuối file) — thuần báo cáo, không chặn được gì.
        # Nay gọi TRƯỚC khi ghi ledger, NGAY SAU khi attestation vừa ghi vào file
        # (nên G2Q đọc đúng bản mới nhất). Chỉ chặn ở auto_blocked/auto_review
        # (BLOCKED/DRAFT) — không đòi ledger_approved=True (vòng lặp: ledger chưa
        # ghi ở bước này) nên status tối đa đạt được ở đây là PENDING, đúng ý nghĩa.
        try:
            g2_report = G2Q.evaluate_study(
                args.study,
                study_dir,
                repo_root=Path(__file__).resolve().parents[1],
                write=False,
            )
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"✗ TỪ CHỐI ký G2 — không thẩm định được hồ sơ: {exc}")
            return 1
        if g2_report.get("status") in (G2Q.STATUS_BLOCKED, G2Q.STATUS_DRAFT):
            print(
                "✗ TỪ CHỐI ký G2 — hồ sơ chưa qua đủ tiêu chí tự động "
                f"(trạng thái hiện tại: {g2_report.get('status', 'UNKNOWN')})."
            )
            for item in g2_report.get("automatic_criteria", []):
                if item.get("status") != "PASS":
                    print(f"   - {item.get('id')}: {item.get('label')} ({item.get('evidence')})")
            print("   Không ghi ledger; xử lý hết mục BLOCK/REVIEW ở trên trước khi ký.")
            return 1
        chua_dat = _tieu_chi_nguoi_chua_dat("G2", g2_report)
        if chua_dat:
            print("✗ TỪ CHỐI ký G2 — tiêu chí người kiểm được TRƯỚC khi ký chưa đạt:")
            for item in chua_dat:
                print(f"   - {item}")
            print("   Không ghi ledger; hồ sơ được hoàn nguyên về đúng byte trước lệnh.")
            return 1

    # SỬA 2026-09-04 (Workflow đối kháng đa-agent vòng 2, phát hiện phụ, LOW):
    # khối trên chỉ chạy khi decision=="APPROVED" — với REJECTED/CONDITIONAL,
    # G2 (và tương tự G5/G8/G9/G10 bên dưới) trước đây KHÔNG kiểm tra --artifact
    # nào cả: ký được với MỘT FILE BẤT KỲ, ở BẤT KỲ ĐÂU trên đĩa, nội dung không
    # liên quan gì tới hồ sơ đang bị từ chối, vẫn ghi ledger + niêm phong thành
    # công. Không mở được cổng (REJECTED không bao giờ làm ledger_approved() trả
    # True) nhưng evidence_hash của một bản ghi THU HỒI mất hết ý nghĩa "nội dung
    # nào bị từ chối" — sổ audit không còn trả lời được câu đó. File canonical vẫn
    # là đại diện DUY NHẤT hợp lệ cho MỌI quyết định trên cổng này, kể cả từ chối,
    # nên vẫn ràng buộc path — không gọi lại _prepare_g2_attestation (chỉ dành cho
    # APPROVED: đòi đủ metadata phê duyệt IRB và ghi attestation vào file, vô nghĩa
    # khi từ chối).
    if args.gate == "G2" and args.decision != "APPROVED":
        expected_artifact = study_dir / f"G2_A3_ETHICS_PACKAGE_{args.study}.md"
        try:
            artifact_matches = artifact_path.resolve() == expected_artifact.resolve()
        except OSError:
            artifact_matches = False
        if not artifact_matches:
            print(
                "✗ TỪ CHỐI ghi quyết định G2 — artifact phải là "
                f"{expected_artifact.name} trong đúng thư mục đề tài."
            )
            print("   Quyết định (kể cả từ chối) phải ràng buộc vào đúng hồ sơ đạo đức, không phải file tự chọn.")
            return 1

    if args.gate == "G4":
        # THÊM 2026-09-03 (Workflow đối kháng đa-agent): nhánh G4 là nhánh DUY NHẤT
        # trong 6 cổng cứng thiếu phép so khớp đường dẫn artifact canonical mà
        # G5/G8/G9/G10 đều có (G2 có cơ chế tương đương qua _prepare_g2_attestation,
        # SỬA 2026-09-04: nay full-path cho cả APPROVED lẫn REJECTED/CONDITIONAL).
        # Không có chốt này thì --artifact <file bất kỳ> vẫn ký được: chữ ký/con dấu
        # đúng về mặt mật mã nhưng evidence_hash không khớp NỘI DUNG SAP THẬT — phá
        # vỡ bất biến "evidence_hash = SHA256 của ĐÚNG nội dung file --artifact" mà
        # chính docstring đầu file này tuyên bố áp dụng cho MỌI cổng. G4Q.evaluate_
        # study() bên dưới vẫn đọc đúng SAP thật (đường dẫn canonical, tách khỏi
        # evidence_content) nên hướng lệch là fail-closed (G4 không bao giờ LOCKED),
        # nhưng một bản ghi ràng buộc-sai-nội-dung vẫn nằm vĩnh viễn trong sổ cái đã
        # niêm phong, gây nhiễu sổ audit. Đặt TRƯỚC _g4_sections_still_draft, không
        # gắn điều kiện decision=="APPROVED" (khác G5/G8/G9/G10): SAP là artifact
        # DUY NHẤT hợp lệ cho cổng này bất kể quyết định ký hay từ chối.
        expected_artifact = study_dir / G4Q.sap_artifact_name(args.study)
        try:
            artifact_matches = artifact_path.resolve() == expected_artifact.resolve()
        except OSError:
            artifact_matches = False
        if not artifact_matches:
            print(
                "✗ TỪ CHỐI ký G4 — artifact phải là "
                f"{expected_artifact.name} trong đúng thư mục đề tài."
            )
            print("   Không cho dùng file tự chọn để thay thế SAP thật đã khóa.")
            return 1

        kt = {"co_kinh_te": True} if _co_kinh_te_g1(study_dir) else {}  # §16 bắt buộc khi G1 khai kinh tế
        still_draft = _g4_sections_still_draft(evidence_content, _thiet_ke_g4(study_dir), **kt)
        if still_draft:
            print("✗ TỪ CHỐI ký G4 — SAP còn ô trống hoặc VẮNG ở mục bắt buộc:")
            for item in still_draft:
                print(f"   - {item}")
            print("   Bác sĩ/thống kê viên PHẢI điền (và khôi phục nếu đã xoá) các mục này TRƯỚC khi ký khóa G4")
            print("   (khóa mật mã bảo vệ TÍNH TOÀN VẸN nội dung, không tự đảm bảo nội dung có ý nghĩa).")
            print("   Không ghi ledger để tránh SAP rỗng bị coi là đã khóa.")
            return 1
        if args.decision == "APPROVED":
            # VÁ 04/10/2026 (soát từng cổng, G4-07): ký (hoặc ký LẠI) SAP SAU ngày khoá dữ liệu mà PHẦN 4 không khai
            # «SAP AMENDMENT» là dấu hiệu đổi kế hoạch phân tích sau khi đã thấy dữ liệu (HARKing) ⇒ từ chối.
            try:
                _meta_g4 = json.loads((study_dir / "study_meta.json").read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                _meta_g4 = {}
            ky_sau = G4Q.ky_sau_khoa_du_lieu(
                evidence_content, (_meta_g4 or {}).get("data_lock_date") if isinstance(_meta_g4, dict) else None,
                datetime.now(timezone.utc).isoformat(timespec="seconds"))
            if ky_sau:
                print(f"✗ TỪ CHỐI ký G4 — {ky_sau}.")
                print("   Sửa SAP sau khi khoá dữ liệu phải ghi một dòng «SAP AMENDMENT» (ngày, mô tả, người duyệt) ở "
                      "PHẦN 4 rồi mới ký lại.")
                return 1
        # SỬA 2026-08-24 (audit đa-agent G0-G10): tương tự G2 — G4Q (12 tiêu chí,
        # gồm G4-AUTO-03 đối chiếu SAP đã ký với G3_checkpoint.json HIỆN TẠI và
        # G4-AUTO-09 chặn thiếu margin NI/equivalence) trước đây chỉ chạy SAU khi
        # đã ghi ledger. Nay gọi TRƯỚC — status TỐI ĐA đạt được ở đây là READY_
        # FOR_SIGNATURE (human_complete đòi ledger_signed=True, chưa xảy ra ở bước
        # này) nên đây đúng là ngưỡng cần đạt trước khi cho ký, giống khuôn G5/G9/G10.
        if args.decision == "APPROVED":
            try:
                g4_report = G4Q.evaluate_study(
                    args.study,
                    study_dir,
                    repo_root=Path(__file__).resolve().parents[1],
                    write=False,
                )
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                print(f"✗ TỪ CHỐI ký G4 — không thẩm định được SAP: {exc}")
                return 1
            if g4_report.get("status") in (G4Q.STATUS_BLOCKED, G4Q.STATUS_DRAFT):
                print(
                    "✗ TỪ CHỐI ký G4 — SAP chưa qua đủ tiêu chí tự động "
                    f"(trạng thái hiện tại: {g4_report.get('status', 'UNKNOWN')})."
                )
                for item in g4_report.get("automatic_criteria", []):
                    if item.get("status") != "PASS":
                        print(f"   - {item.get('id')}: {item.get('label')} ({item.get('evidence')})")
                print("   Không ghi ledger; xử lý hết mục BLOCK/REVIEW ở trên trước khi ký.")
                return 1
            chua_dat = _tieu_chi_nguoi_chua_dat("G4", g4_report)
            if chua_dat:
                print("✗ TỪ CHỐI ký G4 — xác nhận của thống kê viên/PI kiểm được TRƯỚC khi ký chưa đạt:")
                for item in chua_dat:
                    print(f"   - {item}")
                print("   Không ghi ledger; ghi các xác nhận vào study_meta.json → gate_params.G4 "
                      "(gắn dấu nội dung SAP).")
                return 1

    if args.gate == "G5":
        # SỬA 2026-09-04 (Workflow đối kháng đa-agent vòng 2, LOW): chốt path
        # trước đây chỉ chạy khi APPROVED — REJECTED/CONDITIONAL ký được với
        # MỘT FILE BẤT KỲ (kể cả ngoài exports/<study>), làm evidence_hash của
        # bản ghi thu hồi mất ý nghĩa "nội dung nào bị từ chối". Nay ràng buộc
        # path KHÔNG điều kiện theo decision; chấm chất lượng (G5Q.evaluate_
        # study) vẫn CHỈ chạy khi APPROVED — chấm tiêu chí "sẵn sàng khóa" cho
        # một quyết định từ chối là vô nghĩa.
        expected_artifact = study_dir / "G5_checkpoint.json"
        try:
            artifact_matches = (
                artifact_path.resolve() == expected_artifact.resolve()
            )
        except OSError:
            artifact_matches = False
        if not artifact_matches:
            print(
                "✗ TỪ CHỐI ghi quyết định G5 — artifact phải là "
                f"{expected_artifact.name} trong đúng thư mục đề tài."
            )
            print("   Không cho dùng file tự chọn để thay thế hồ sơ khóa dữ liệu.")
            return 1
        if args.decision == "APPROVED":
            try:
                g5_report = G5Q.evaluate_study(
                    args.study,
                    study_dir,
                    repo_root=Path(__file__).resolve().parents[1],
                    write=False,
                )
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                print(f"✗ TỪ CHỐI ký G5 — không thẩm định được hồ sơ: {exc}")
                return 1
            # SỬA 16/10/2026 (diễn tập C1a): G5 = quản trị dữ liệu HOẶC PI ký; người thứ hai ĐỒNG KÝ khoá dữ liệu
            # từng bị từ chối vì chữ ký đầu đã đưa hồ sơ sang PASS_G5_DATA_LOCKED (G4 nhận đồng ký từ lâu). Nay nhận
            # đồng ký khi đã khoá VÀ mọi tiêu chí tự động PASS — trạng thái khoá không hạ vì REVIEW mới nảy sinh sau
            # chữ ký đầu, nên chỉ nhãn LOCKED thì chưa đủ để ký thêm.
            dong_ky = g5_report.get("status") == G5Q.STATUS_LOCKED and all(
                item.get("status") == "PASS" for item in g5_report.get("automatic_criteria", []))
            if g5_report.get("status") != G5Q.STATUS_READY and not dong_ky:
                print(
                    "✗ TỪ CHỐI ký G5 — hồ sơ chưa ở trạng thái "
                    f"{G5Q.STATUS_READY}."
                )
                print(f"   Trạng thái hiện tại: {g5_report.get('status', 'UNKNOWN')}")
                if g5_report.get("status") == G5Q.STATUS_LOCKED:
                    print("   G5 đã khoá — đồng ký chỉ nhận khi MỌI tiêu chí tự động đều PASS (mục chưa đạt ở dưới).")
                blocked = [
                    item
                    for item in g5_report.get("automatic_criteria", [])
                    if item.get("status") == "BLOCK"
                ]
                for item in blocked[:10]:
                    print(
                        f"   - {item.get('id')}: {item.get('label')} "
                        f"({item.get('evidence')})"
                    )
                if not blocked and g5_report.get("status") in (G5Q.STATUS_DRAFT_REVIEW, G5Q.STATUS_LOCKED):
                    # VÁ 04/10/2026 (G5): trạng thái «đã khoá, còn mục REVIEW» — liệt kê mục cần người rà (trừ chính
                    # chữ ký G5-HUMAN-01) thay vì in danh sách BLOCK rỗng.
                    for item in [i for i in g5_report.get("automatic_criteria", [])
                                 if i.get("status") == "REVIEW" and i.get("id") != "G5-HUMAN-01"][:10]:
                        print(f"   - REVIEW {item.get('id')}: {item.get('label')} ({item.get('evidence')})")
                print("   Không ghi ledger; phải xử lý hết lỗi dữ liệu trước.")
                return 1

    # THÊM 2026-08-24 (audit đa-agent G0-G10, phát hiện NGHIÊM TRỌNG): G8 (bình
    # duyệt độc lập) trước đây KHÔNG có bất kỳ chốt chất lượng nào — g8_quality_
    # gate.py tồn tại, logic đúng, có test, nhưng approve_gate.py chưa từng import
    # hay gọi nó. Ai giữ khóa vai trò PHAN_BIEN/PEER_REVIEWER có thể ký "đã bình
    # duyệt độc lập" mà không cần đáp ứng bất kỳ tiêu chí nào — kể cả tự duyệt cho
    # chính đề tài mình đứng tên thống kê viên (G4), hoặc trước khi cổng kiểm rút
    # bài A12 từng chạy. evaluate_g8_quality() tự đọc ledger để tính G8-HUMAN-03/04
    # (mức bảo đảm khóa, reviewer_ref không trùng cổng khác) — hai tiêu chí này
    # LUÔN "REVIEW" khi gọi TRƯỚC lúc ghi ledger (chưa có gì để đối chiếu), nên
    # STATUS_REVIEWED (PASS_G8_REVIEW_RECORDED) không bao giờ đạt được ở bước
    # này — status TỐI ĐA hợp lệ trước khi ký là STATUS_PENDING (PENDING_REAL_
    # REVIEW_SIGNATURE, đúng tên gọi). STATUS_READY (READY_FOR_INDEPENDENT_REVIEW)
    # nghĩa là CHƯA có bản nhận xét phản biện thật — vẫn bị từ chối, vì mục đích
    # của chốt này chính là đòi bản nhận xét thật tồn tại trước khi cho ký.
    if args.gate == "G8":
        # SỬA 2026-09-04 (Workflow đối kháng đa-agent vòng 2, LOW): path check
        # nay KHÔNG điều kiện theo decision (cùng lý do đã ghi ở nhánh G5).
        expected_artifact = study_dir / G8Q.presubmission_artifact_name(args.study)
        try:
            artifact_matches = artifact_path.resolve() == expected_artifact.resolve()
        except OSError:
            artifact_matches = False
        if not artifact_matches:
            print(
                "✗ TỪ CHỐI ghi quyết định G8 — artifact phải là "
                f"{expected_artifact.name} trong đúng thư mục đề tài."
            )
            print("   Chỉ bản tự kiểm G0-G7 này ràng buộc đúng nội dung được bình duyệt.")
            return 1
        if args.decision == "APPROVED":
            try:
                g8_report = G8Q.evaluate_study(
                    args.study,
                    study_dir,
                    repo_root=Path(__file__).resolve().parents[1],
                    write=False,
                )
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                print(f"✗ TỪ CHỐI ký G8 — không thẩm định được hồ sơ: {exc}")
                return 1
            _g8_status = g8_report.get("status")
            if _g8_status not in (G8Q.STATUS_PENDING, G8Q.STATUS_REVIEWED):
                print(
                    "✗ TỪ CHỐI ký G8 — hồ sơ chưa sẵn sàng để ký "
                    f"(trạng thái hiện tại: {_g8_status or 'UNKNOWN'})."
                )
                if _g8_status == G8Q.STATUS_READY:
                    print("   Thiếu bản nhận xét phản biện THẬT (G8_PEER_REVIEW_REPORT_<study>.md)")
                    print("   — máy KHÔNG được tự sinh nội dung này thay người phản biện.")
                for item in g8_report.get("automatic_criteria", []):
                    if item.get("status") != "PASS":
                        print(f"   - {item.get('id')}: {item.get('label')} ({item.get('evidence')})")
                print("   Không ghi ledger; người phản biện phải hoàn tất bản nhận xét thật trước khi ký.")
                return 1
            chua_dat = _tieu_chi_nguoi_chua_dat("G8", g8_report)
            if chua_dat:
                print("✗ TỪ CHỐI ký G8 — tiêu chí người kiểm được TRƯỚC khi ký chưa đạt:")
                for item in chua_dat:
                    print(f"   - {item}")
                print("   Không ghi ledger; người phản biện hoàn tất bản nhận xét + khai COI/độc lập/AI, và kết luận "
                      "phải CHO PHÉP nộp (chấp nhận/sửa nhỏ, «sẵn sàng nộp», không còn lỗi nghiêm trọng) trước khi ký.")
                return 1

    if args.gate == "G9":
        # SỬA 2026-09-04 (Workflow đối kháng đa-agent vòng 2, LOW): path check
        # nay KHÔNG điều kiện theo decision (cùng lý do đã ghi ở nhánh G5).
        expected_artifact = study_dir / G9Q.CHECKPOINT_JSON
        try:
            artifact_matches = artifact_path.resolve() == expected_artifact.resolve()
        except OSError:
            artifact_matches = False
        if not artifact_matches:
            print(
                "✗ TỪ CHỐI ghi quyết định G9 — artifact phải là "
                f"{expected_artifact.name} trong đúng thư mục đề tài."
            )
            print("   Gói A10 riêng lẻ không ràng buộc manuscript/readiness/G8/A12.")
            return 1
        if args.decision == "APPROVED":
            try:
                g9_report = G9Q.evaluate_study(
                    args.study,
                    study_dir,
                    repo_root=Path(__file__).resolve().parents[1],
                    write=False,
                )
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                print(f"✗ TỪ CHỐI ký G9 — không thẩm định được hồ sơ: {exc}")
                return 1
            if g9_report.get("status") != G9Q.STATUS_READY:
                print(
                    "✗ TỪ CHỐI ký G9 — hồ sơ chưa ở trạng thái "
                    f"{G9Q.STATUS_READY}."
                )
                print(f"   Trạng thái hiện tại: {g9_report.get('status', 'UNKNOWN')}")
                for item in g9_report.get("automatic_criteria", []):
                    if item.get("status") != "PASS":
                        print(
                            f"   - {item.get('id')}: {item.get('label')} "
                            f"({item.get('evidence')})"
                        )
                print("   Không ghi ledger; PI phải kiểm đủ form thật của từng tác giả.")
                return 1

    if args.gate == "G10":
        # SỬA 2026-09-04 (Workflow đối kháng đa-agent vòng 2, LOW): path check
        # nay KHÔNG điều kiện theo decision (cùng lý do đã ghi ở nhánh G5); phần
        # chấm chất lượng + dọn needs_input/gate_status vẫn CHỈ chạy khi APPROVED
        # (dọn trạng thái chờ trước khi ký là bước chuẩn bị cho việc KÝ, không áp
        # dụng khi từ chối).
        expected_artifact = study_dir / G10Q.CHECKPOINT_JSON
        try:
            artifact_matches = artifact_path.resolve() == expected_artifact.resolve()
        except OSError:
            artifact_matches = False
        if not artifact_matches:
            print(
                "✗ TỪ CHỐI ghi quyết định G10 — artifact phải là "
                f"{expected_artifact.name} trong đúng thư mục đề tài."
            )
            print("   Chỉ checkpoint này ràng buộc manifest của toàn bộ gói phát hành.")
            return 1
        if args.decision == "APPROVED":
            try:
                g10_report = G10Q.evaluate_study(
                    args.study,
                    study_dir,
                    repo_root=Path(__file__).resolve().parents[1],
                    write=False,
                )
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                print(f"✗ TỪ CHỐI ký G10 — không thẩm định được gói cuối: {exc}")
                return 1
            if g10_report.get("status") != G10Q.STATUS_READY:
                print(
                    "✗ TỪ CHỐI ký G10 — gói chưa ở trạng thái "
                    f"{G10Q.STATUS_READY}."
                )
                print(f"   Trạng thái hiện tại: {g10_report.get('status', 'UNKNOWN')}")
                for item in g10_report.get("automatic_criteria", []):
                    if item.get("status") != "PASS":
                        print(
                            f"   - {item.get('id')}: {item.get('label')} "
                            f"({item.get('evidence')})"
                        )
                print("   Không ghi ledger; PI phải rà đúng gói cuối và xử lý hết mục còn lại.")
                return 1
            # Dọn tín hiệu BLOCKED trước khi ký. Đây vẫn là thay đổi TRƯỚC chữ ký;
            # manifest G10 không chứa chính checkpoint nên không tạo vòng hash.
            # Sau bước này, hash ledger ràng buộc đúng bytes không còn needs_input cũ.
            try:
                g10_checkpoint = json.loads(artifact_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                print("✗ TỪ CHỐI ký G10 — không đọc được checkpoint để dọn trạng thái chờ.")
                return 1
            if not isinstance(g10_checkpoint, dict):
                print("✗ TỪ CHỐI ký G10 — checkpoint không phải JSON object.")
                return 1
            g10_checkpoint.pop("needs_input", None)
            g10_checkpoint["gate_status"] = G10Q.STATUS_READY
            artifact_path.write_text(
                json.dumps(g10_checkpoint, ensure_ascii=False, indent=2),
                encoding="utf-8", newline="\n"
            )
            evidence_content = artifact_path.read_text(encoding="utf-8")

    ledger_path = study_dir / "approval_ledger.json"

    # Chữ ký (2026-07-12): cần evidence_hash + timestamp TRƯỚC khi ký (payload chữ ký
    # gồm cả hai) — tính thủ công ở đây thay vì để make_human_approval() tự sinh, để
    # ký ĐÚNG giá trị sẽ được ghi vào bản ghi (không lệch múi giờ/độ chính xác giây).
    import hashlib as _hashlib
    evidence_hash = _hashlib.sha256(evidence_content.encode("utf-8")).hexdigest()
    timestamp_utc = datetime.now(timezone.utc).isoformat()
    # VÁ 2026-07-26: truyền reviewer_role + reviewer_ref vào chữ ký. Trước đây payload
    # chỉ gồm gate/study/hash/timestamp, nên MỘT chữ ký hợp lệ dùng lại được cho BẤT KỲ
    # vai trò nào (đổi nhãn reviewer_role trong JSON là xong) — tách vai trò IRB/thống
    # kê/phản biện/PI chỉ tồn tại trên giấy. Nay role nằm trong nội dung được ký.
    role_group = GC.role_group_for(args.reviewer_role)
    # SỔ CÁI CHUỖI BĂM (v4, 2026-07-27): mắt xích = vân tay bản ghi ĐANG ĐỨNG CUỐI sổ cái.
    # Nhờ vậy, xóa/đảo/chèn bản ghi về sau sẽ làm đứt xích và bị phát hiện — điều mà chữ
    # ký một mình KHÔNG làm được (sổ cái bị cắt bớt trông y hệt sổ cái ngắn). Đọc ở đây
    # (trước khi ký) để có prev_hash đưa vào chữ ký. ĐÍNH CHÍNH 2026-09-26 (#27): chú
    # thích cũ nói «có tiến trình khác chen vào thì khóa xếp hàng và lần chạy này ghi
    # tiếp vào đuôi mới» là SAI — khoá chỉ chống MẤT bản ghi, không làm prev_hash đã ký
    # tự cập nhật; hai lượt ký chồng nhau từng làm ĐỨT CHUỖI vĩnh viễn (đã tái lập bằng
    # 2 tiến trình thật). Nay đuôi sổ được đọc LẠI DƯỚI KHOÁ; lệch ⇒ từ chối, mã 1.
    # VÁ 2026-09-26 (#8): sổ TỒN TẠI mà hỏng ⇒ TỪ CHỐI (mã 1) TRƯỚC khi ký. Trước đây
    # lỗi đọc bị nuốt thành `_existing = []` ⇒ prev_hash = GENESIS, rồi locked_update
    # ghi đè sổ bằng đúng 1 bản ghi mới và niêm phong lại — xoá sạch lịch sử phê duyệt.
    try:
        _existing = read_ledger_raw_strict(ledger_path)
    except LedgerUnreadable as exc:
        print(f"✗ TỪ CHỐI ghi phê duyệt — sổ cái KHÔNG đọc được: {exc}")
        print(LEDGER_RECOVERY_HINT)
        return 1
    _prev = _existing[-1] if _existing else None
    prev_hash = GC.chain_prev_hash(_prev if isinstance(_prev, dict) else None)
    # decision NẰM TRONG payload từ v3 (2026-07-27): trước đây ký mà không gồm quyết định,
    # nên một bản ghi REJECTED đã ký hợp lệ chỉ cần sửa chuỗi thành APPROVED là qua cổng.
    GC.dat_nguon_mat_khau_ed(hoi_mat_khau_ed)  # QĐ-2: khoá ed1 có mật khẩu — người giữ vai gõ ở Terminal
    signature = GC.sign_approval(args.gate, args.study, evidence_hash, timestamp_utc,
                                 reviewer_role=args.reviewer_role, reviewer_ref=args.reviewer_ref,
                                 decision=args.decision, is_synthetic=False,
                                 prev_hash=prev_hash)
    # YC-22 (bác sĩ duyệt 10/12/2026: «YC-22 duyệt A»): đề tài thật chỉ nhận chữ ký ed1 — bản ghi v4/không chữ ký sẽ
    # không bao giờ được ledger_approved() tính, nên KHÔNG ghi vào sổ cái; nói rõ vai nào thiếu khoá riêng ed1.
    ly_do_ed1 = GC.ly_do_chua_ky_ed1({"approver_signature": signature}, args.study,
                                     Path(__file__).resolve().parents[1])
    if ly_do_ed1:
        print(f"✗ TỪ CHỐI ghi phê duyệt — {ly_do_ed1}.")
        ly_khoa = GC.ly_do_khong_nap_khoa_ed(role_group or "")
        if ly_khoa:
            print(f"   {ly_khoa}.")
        else:
            print(f"   Vai {args.reviewer_role} (nhóm {role_group or '?'}) chưa có khoá riêng Ed25519 trên máy này:"
                  " phát khoá bằng nút «Phat Khoa Ed25519.command» (HUONG-DAN-PHAT-KHOA-ED25519.md), rồi chạy lại.")
        print("   Không ghi gì — sổ cái và chuỗi băm nguyên vẹn.")
        return 1
    if signature:
        for dong in bao_loai_khoa_ky(signature, role_group or "", args.gate):
            print(dong)
    else:
        print("⚠️  CHƯA THIẾT LẬP KHÓA KÝ — phê duyệt này KHÔNG có chữ ký mật mã.")
        print("   Chạy MỘT LẦN (TỰ TAY, không nhờ agent): python3 tools/setup_gate_approval_key.py")
        print("   ⚠️  SỬA 2026-07-26: phê duyệt KHÔNG chữ ký nay KHÔNG còn được các cổng downstream")
        print("      coi là 'đã duyệt' (fail-closed), trừ đề tài đã đánh dấu synthetic_test.")

    # locked_update() khóa file độc quyền quanh load→mutate→save (thêm 2026-07-15
    # sau red-team đối kháng — vá lost-update race khi 2 tiến trình duyệt gần như
    # đồng thời trên cùng ledger; xem docstring ApprovalLedger.locked_update).
    # Bắt TimeoutError/LedgerLockInvalidated (thêm 2026-07-16, red-team vòng 2) —
    # đây là lỗi TẠM THỜI/hiếm (tiến trình khác đang giữ khóa, hoặc file .lock bị
    # xóa/thay giữa chừng), KHÔNG để traceback thô lộ ra — báo rõ để bác sĩ chạy lại.
    try:
        with ApprovalLedger.locked_update(ledger_path) as ledger:
            # VÁ 2026-09-26 (#27): đọc LẠI đuôi sổ DƯỚI KHOÁ (đúng thứ tự export_json sẽ
            # ghi). Lệch với prev_hash đã ký ⇒ tiến trình khác vừa ghi xen vào ⇒ KHÔNG
            # ghi (raise thoát khối with trước to_file), bác sĩ chạy lại lệnh. KHÔNG
            # được «vá» bằng cách nới verify_ledger_chain.
            prev_hash_now = GC.chain_prev_hash(ledger.export_tail())
            if prev_hash_now != prev_hash:
                raise LedgerTailChanged(
                    "sổ cái vừa được tiến trình khác cập nhật trong lúc lệnh này đang chạy "
                    f"(đuôi đã ký {prev_hash[:12]}… ≠ đuôi hiện tại {prev_hash_now[:12]}…)"
                )
            record = ApprovalLedger.make_human_approval(
                gate_id=args.gate,
                reviewer_role=args.reviewer_role,
                reviewer_ref=args.reviewer_ref,
                scope=args.scope or f"Duyệt {args.gate} cho đề tài {args.study}",
                evidence_content=evidence_content,
                decision=ApprovalDecisionEnum(args.decision),
                approver_signature=signature,
                timestamp_utc=timestamp_utc,
                # VÁ 2026-07-27: prev_hash PHẢI vào cả BẢN GHI, không chỉ vào chữ ký.
                # Trước đó nó được tính và đưa vào sign_approval() nhưng KHÔNG truyền
                # xuống make_human_approval(), nên bản ghi ghi ra đĩa có prev_hash=None
                # trong khi chữ ký lại tính theo prev_hash THẬT ⇒ từ bản ghi THỨ HAI trở
                # đi chữ ký KHÔNG XÁC MINH ĐƯỢC. Hệ quả: đường ký hợp lệ bị đóng hoàn
                # toàn — bác sĩ ký đúng quy trình mà cổng vẫn báo "chưa duyệt". Lỗi do
                # chính đợt thêm chuỗi băm hôm nay gây ra; phát hiện qua đánh giá độc lập.
                prev_hash=prev_hash,
            )
            ok, reason = ledger.add_approval(record, created_by_agent=False)
    except LedgerUnreadable as exc:
        print(f"✗ TỪ CHỐI ghi phê duyệt — sổ cái KHÔNG đọc được: {exc}")
        print(LEDGER_RECOVERY_HINT)
        return 1
    except LedgerTailChanged as exc:
        print(f"✗ TỪ CHỐI ghi phê duyệt: {exc}. Không ghi gì — sổ cái và chuỗi băm nguyên vẹn.")
        print("   Chạy lại chính xác lệnh này (chữ ký sẽ được tính theo đuôi sổ mới).")
        return 1
    except (TimeoutError, LedgerLockInvalidated) as exc:
        print(f"✗ TỪ CHỐI ghi phê duyệt (khóa ledger): {exc}")
        print("   Đây là lỗi tạm thời — chạy lại chính xác lệnh này.")
        return 1
    if not ok:
        print(f"✗ TỪ CHỐI ghi phê duyệt: {reason}")
        return 1
    _TRANG_THAI_KY["da_ghi_so_cai"] = True

    # Niêm phong lại sổ cái NGAY SAU khi ghi — con dấu (số bản ghi + vân tay đuôi, đã ký)
    # là mốc neo NGOÀI file, thứ duy nhất phát hiện được việc CẮT ĐUÔI sổ cái. Xem
    # gate_contract.write_ledger_seal().
    try:
        _sealed = GC.write_ledger_seal(
            args.study, json.loads(ledger_path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        _sealed = False
    if _sealed:
        print("🔏 Đã niêm phong lại sổ cái (approval_ledger.seal.json) — chống cắt đuôi.")

    # Kết nối PHỤ (KN-09, 03/12/2026): sổ cái + niêm phong đã xong ⇒ đăng ký làm mới bản sao Obsidian lúc
    # thoát (nền, tách tiến trình) để lớp «Nghiên cứu» của vault hiện ngay chữ ký mới. Nuốt mọi lỗi: KHÔNG
    # đổi mã thoát, sổ cái hay con dấu.
    try:
        import lam_moi_obsidian_sau_ky as _LMO
        _LMO.dang_ky_khi_thoat(ledger_path)
    except Exception:  # noqa: BLE001 — vault là bản sao phụ, không bao giờ chặn việc ký
        pass

    tieu_de, y_nghia = loi_bao_da_ghi(args.decision, args.gate)
    print(f"{tieu_de} — đề tài {args.study}")
    print(f"   approval_id : {record.approval_id}")
    print(f"   evidence_hash (SHA256 của {artifact_path.name}): {record.evidence_hash[:16]}…")
    print(f"   Ghi vào     : {ledger_path}")
    print(y_nghia)
    if args.gate == "G2":
        try:
            report = G2Q.evaluate_study(
                args.study,
                study_dir,
                repo_root=Path(__file__).resolve().parents[1],
                write=True,
            )
            print(f"   G2 quality status: {report['status']}")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"⚠️  Đã ghi ledger nhưng chưa cập nhật được G2 quality report: {exc}")
    elif args.gate == "G4":
        try:
            report = G4Q.evaluate_study(
                args.study,
                study_dir,
                repo_root=Path(__file__).resolve().parents[1],
                write=True,
            )
            print(f"   G4 quality status: {report['status']}")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"⚠️  Đã ghi ledger nhưng chưa cập nhật được G4 quality report: {exc}")
    elif args.gate == "G5":
        try:
            report = G5Q.evaluate_study(
                args.study,
                study_dir,
                repo_root=Path(__file__).resolve().parents[1],
                write=True,
            )
            print(f"   G5 quality status: {report['status']}")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"⚠️  Đã ghi ledger nhưng chưa cập nhật được G5 quality report: {exc}")
    elif args.gate == "G8":
        try:
            report = G8Q.evaluate_study(
                args.study,
                study_dir,
                repo_root=Path(__file__).resolve().parents[1],
                write=True,
            )
            print(f"   G8 quality status: {report['status']}")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"⚠️  Đã ghi ledger nhưng chưa cập nhật được G8 quality report: {exc}")
    elif args.gate == "G9":
        try:
            report = G9Q.evaluate_study(
                args.study,
                study_dir,
                repo_root=Path(__file__).resolve().parents[1],
                write=True,
            )
            print(f"   G9 quality status: {report['status']}")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"⚠️  Đã ghi ledger nhưng chưa cập nhật được G9 quality report: {exc}")
    elif args.gate == "G10":
        try:
            report = G10Q.evaluate_study(
                args.study,
                study_dir,
                repo_root=Path(__file__).resolve().parents[1],
                write=True,
            )
            print(f"   G10 quality status: {report['status']}")
            print("   Việc nộp bên ngoài: CHƯA được G10 thực hiện hoặc chứng minh.")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"⚠️  Đã ghi ledger nhưng chưa cập nhật được G10 quality report: {exc}")
    return 0


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
