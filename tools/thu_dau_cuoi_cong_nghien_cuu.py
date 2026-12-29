#!/usr/bin/env python3
"""Canary đầu-cuối cho chuỗi cổng NGHIÊN CỨU G0–G10 (tác vụ Harness 6.1).

LÝ DO MODULE NÀY TỒN TẠI
------------------------
Dự án này có một bài học nền, đã tái diễn nhiều lần: **công cụ vẫn chạy, vẫn
in ra kết quả trông hợp lệ, nhưng thứ cần kiểm thì không bao giờ được kiểm.**
Ba ca thật (phía chứng cứ lâm sàng, xem CLAUDE.md mục "CANARY ĐẦU-CUỐI"):
``verify_dashboard.py`` có ``return`` sớm che 73 mục nguy hiểm; cổng A12
fail-open ký "all_clean=true" khi không một trích dẫn nào được kiểm; guardrail
G3/G8 phần lớn TAUTOLOGY (đếm chuỗi do chính hàm sinh in cứng).

Phía chứng cứ lâm sàng đã có thuốc chữa: ``tools/thu_dau_cuoi_chung_cu.py``
(repo GỐC — thư mục cha của repo này) gài lỗi biết trước vào một gói giả rồi
đòi dây chuyền bắt đủ, và đã CHỨNG MINH giá trị bằng đột biến (tái hiện lỗi
``return`` sớm → canary đỏ đúng chỗ).

**Phía NGHIÊN CỨU — chuỗi 11 quality gate ``tools/g0..g10_quality_gate.py`` —
KHÔNG có gì tương đương, cho tới module này.**

CÁCH HOẠT ĐỘNG
---------------
Module KHÔNG chạy pipeline `run_g*_auto.py` trên đề tài thật (không đụng
``exports/``, không ký, không gọi mạng). Thay vào đó nó gọi TRỰC TIẾP các hàm
``evaluate_gN_quality(...)`` — đúng bề mặt mà bộ test hồi quy của từng cổng
(``tests/test_g3_quality_gate.py``, ``test_g4_quality_gate.py``,
``test_g8_quality_gate.py``) đã dùng — với dữ liệu TỔNG HỢP (synthetic),
KHÔNG PII.

Mỗi lỗi gài (``InjectedError``) mang: mã, cổng chịu trách nhiệm, một dòng lý
do LỊCH SỬ (lỗi này từng xảy ra thật ở đâu/khi nào, hại gì), tiêu chí (id) kỳ
vọng bị chặn, và một hàm dựng report từ baseline "gói tốt" + MỘT thay đổi duy
nhất tạo ra lỗi đó.

Nếu một lỗi gài mà KHÔNG cổng nào bắt được, đây KHÔNG được coi là bug của
canary để "sửa cho hết đỏ" — nó có thể là một khoảng trống THẬT của hệ cổng.
``run_canary()`` phản ánh đúng sự thật: tách rõ nhóm "đã có gate canh" và
nhóm "chưa ai canh", và không bao giờ tự ý nới lỏng kỳ vọng để canary xanh giả.

Chạy: ``python tools/thu_dau_cuoi_cong_nghien_cuu.py`` — ngoại tuyến, < 5 giây.
Mã thoát: 0 = mọi lỗi gài đều bị đúng cổng bắt; khác 0 = có lỗi gài bị lọt.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cong_song as CS  # noqa: E402
import g2_quality_gate as G2Q  # noqa: E402
import g3_quality_gate as G3Q  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import g8_quality_gate as G8Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402 — hợp đồng SAP máy đọc (G4-AUTO-13)
import kiem_rut_bai_trich_dan as KRB  # noqa: E402
import run_g4_auto as G4  # noqa: E402

STUDY = "CANARY-NC-6.1"


# ════════════════════════════════════════════════════════════════════════════
# Đồ gá — G3 (cỡ mẫu). Mượn đúng hình dạng artifact/checkpoint mà
# tests/test_g3_quality_gate.py đã xác nhận là "gói tốt" đạt PASS.
# ════════════════════════════════════════════════════════════════════════════

def _g3_artifact(
    *,
    n_total: int = 942,
    n_adjusted: int = 1178,
    dropout_pct: int = 20,
    base_cell: Optional[int] = None,
    na_cells: bool = False,
    standard_token: str = "CONSORT 2025",
) -> str:
    base = n_adjusted if base_cell is None else base_cell
    low = "N/A" if na_cells else str(int(base * 1.5))
    high = "N/A" if na_cells else str(int(base * 0.7))
    return f"""# A4 — KẾ HOẠCH CỠ MẪU (DRAFT)

## PHẦN 2 — KẾT QUẢ TÍNH TOÁN

| N tổng (không dropout) | **{n_total}** |
| N điều chỉnh | **{n_adjusted}** |

## PHẦN 3 — PHÂN TÍCH ĐỘ NHẠY (Sensitivity Analysis)

Bảng: Power × Effect size → N tổng (điều chỉnh {dropout_pct}% dropout)

| Power | ES × 0.8 (80%) | ES × 1.0 (cơ sở) | ES × 1.2 (120%) |
|---|---|---|---|
| 70% | {low} | {int(base * 0.8)} | {high} |
| 80% | {low} | {base} | {high} |
| 90% | {low} | {int(base * 1.3)} | {high} |

## PHẦN 4 — KHỐI CỠ MẪU (dán vào đề cương)

Khối này viết theo {standard_token}.

*Cần bác sĩ kiểm chứng.*
"""


def _g3_checkpoint(**overrides) -> Dict[str, Any]:
    value = {
        "gate": "G3",
        "study": STUDY,
        "design_code": "rct",
        "design_ambiguous": False,
        "alpha": 0.05,
        "power": 0.80,
        "effect_val": 8.0,
        "effect_type": "ARR%",
        "effect_quality": "labeled",
        "n_per_group": 471,
        "n_total": 942,
        "n_adjusted": 1178,
        "confirmed_n": None,
        "dropout": 0.20,
        "formula_used": "Hai tỷ lệ độc lập (xấp xỉ chuẩn), z(α/2)=1.96",
        "p_event": 0.30,
        "p0": 0.30,
        "sd": None,
        "hypothesis_type": "superiority",
        "margin": None,
        "guardrail": "✅ PASS",
    }
    value.update(overrides)
    return value


def _g3_full_meta(**g3_overrides) -> Dict[str, Any]:
    g3 = {
        "effect_size": 8.0,
        "effect_type": "ARR%",
        "effect_source": "PMID: 30560792",
        "effect_source_confirmed": True,
        "p0_source": "PMID: 30560792 — tỷ lệ biến cố nhóm chứng 30%",
        "dropout_source": "Pilot nội bộ tổng hợp, tỷ lệ bỏ cuộc 18%",
        "assumptions_confirmed": True,
        "hypothesis_confirmed": True,
        "powered_for_outcome": "Kết cục tổng hợp canary",
        "recruitment_feasibility_confirmed": True,
        "reviewed_by_role": "BIOSTATISTICIAN",
        "reviewed_at": "2026-08-22T09:00:00",
        "software": "run_g3_auto.py + scipy",
    }
    g3.update(g3_overrides)
    return {
        "gate_params": {
            "G1": {"primary_outcome": "Kết cục tổng hợp canary",
                   "objectives": ["Xác định kết cục tổng hợp canary ở quần thể tổng hợp"]},
            "G3": g3,
        }
    }


def _ghi_bo_bien_ma_tran_g3(tmp_path: Path) -> None:
    """Gói TỐT có bộ biến + ma trận mục tiêu → biến hợp lệ (G3-AUTO-19, 15/11/2026) — như một đề tài làm đúng."""
    (tmp_path / "_bo-bien-rieng.csv").write_text(
        'Variable / Field Name,Form Name,Field Type,Field Label,"Choices, Calculations, OR Slider Labels"\n'
        "record_id,phieu,text,Mã nghiên cứu,\n"
        'ket_cuc_canary,phieu,radio,Kết cục tổng hợp canary,"0, Không | 1, Có"\n',
        encoding="utf-8", newline="\n")
    (tmp_path / "_ma-tran-muc-tieu-bien.csv").write_text(
        "muc_tieu,khai_niem,vai_tro,bien,kieu,cau_hoi,cong_cu,phan_tich_sap,ghi_chu\n"
        "1,Kết cục tổng hợp canary,ket_cuc_chinh,ket_cuc_canary,nhi_phan,,hồ sơ,§4,\n",
        encoding="utf-8", newline="\n")


def _evaluate_g3(tmp_path: Path, *, checkpoint=None, meta=None, artifact=None, nguon: str = "ok") -> Dict[str, Any]:
    _ghi_bo_bien_ma_tran_g3(tmp_path)
    # 29/12/2026 (G3-AUTO-05): gói TỐT đã kiểm nguồn tham số có thật và chưa rút; `nguon` đổi kết quả để gài lỗi
    KRB.ghi(tmp_path, STUDY, {"pmid:30560792": {"status": nguon, "source": "đồ gá canary", "reason": "",
                                                        "nguon": "G3"}})
    artifact_path = tmp_path / f"G3_A4_SAMPLE_SIZE_{STUDY}.md"
    artifact_path.write_text(
        _g3_artifact() if artifact is None else artifact, encoding="utf-8", newline="\n"
    )
    checkpoint = _g3_checkpoint() if checkpoint is None else checkpoint
    if meta is None:
        # 04/10/2026 (soát từng cổng G3-03): xác nhận của thống kê viên trong gói TỐT gắn dấu vân tay của ĐÚNG các giá
        # trị quyết định N đang chấm (lỗi gài đổi giá trị thì dấu lệch ⇒ bị bắt đúng luật).
        meta = _g3_full_meta()
        meta["gate_params"]["G3"]["dau_van_tay_chot"] = G3Q.dau_van_tay_g3(_g3_checkpoint())
    return G3Q.evaluate_g3_quality(
        study=STUDY,
        checkpoint=checkpoint,
        artifact_path=artifact_path,
        g0_checkpoint={"gate": "G0"},
        g1_checkpoint={"gate": "G1"},
        meta=meta,
    )


# ════════════════════════════════════════════════════════════════════════════
# Đồ gá — G4 (khóa SAP). Mượn từ tests/test_g4_quality_gate.py.
# ════════════════════════════════════════════════════════════════════════════

_COMPARATIVE_FILLS: Sequence[tuple] = (
    # 23/11/2026: SAP §5 khai phương pháp biến cố hiếm (G4-AUTO-04) — cùng đồ gá với tests/test_g4_quality_gate.py
    (G4Q.DONG_KHUON_BIEN_CO_HIEM,
     f"- **{G4Q.NHAN_BIEN_CO_HIEM}:** {G4Q.BIEN_CO_HIEM['mo_ta_chinh_xac'][0]}  "),
    ("- **Tiêu chí nhận:** [CẦN BÁC SĨ ĐIỀN — từ đề cương]  ", "- **Tiêu chí nhận:** Tuổi 18-75  "),
    ("- **Tiêu chí loại:** [CẦN BÁC SĨ ĐIỀN]  ", "- **Tiêu chí loại:** Chống chỉ định  "),
    ("- **Kết cục chính:** [CẦN BÁC SĨ ĐIỀN — ví dụ: tỷ lệ nhập viện tim mạch trong 12 tháng]  ",
     "- **Kết cục chính:** Kết cục tổng hợp canary  "),
    ("- **Đơn vị / ngưỡng:** [CẦN]  ", "- **Đơn vị / ngưỡng:** %  "),
    # 23/12/2026: gói TỐT phải nêu biến và cách phân tích của từng kết cục phụ (G4-AUTO-11, «Hứa và làm»)
    ("- **Kết cục phụ 1:** [CẦN]  ", "- **Kết cục phụ 1:** Tử vong toàn bộ — biến `tu_vong`; phân tích: tỷ lệ "
                                         "từng nhóm, RR kèm KTC 95%  "),
    ("- **Kết cục phụ 2:** [CẦN]  ", "- **Kết cục phụ 2:** Đột quỵ — biến `dot_quy`; phân tích: tỷ lệ từng nhóm, RR "
                                         "kèm KTC 95%  "),
    ("- **Kết cục an toàn:** [CẦN — đặc biệt với RCT]  ", "- **Kết cục an toàn:** Tiêu cơ vân  "),
    ("- **Biến độc lập đưa vào:** [CẦN BÁC SĨ LIỆT KÊ — kèm lý do lâm sàng / DAG]  ",
     "- **Biến độc lập đưa vào:** Tuổi, HbA1c — EPV = 15 cho 8 biến, VIF < 5  "),
    ("- **Giả định:** [CẦN kiểm tra PH / normality theo thiết kế]  ", "- **Giả định:** Kiểm PH bằng cox.zph  "),
    ("- **Biến đưa vào mô hình imputation:** [CẦN BÁC SĨ ĐIỀN]  ",
     "- **Biến đưa vào mô hình imputation:** Tuổi, giới, HbA1c nền  "),
    ("- **Nhóm nhỏ tiền định:** [CẦN BÁC SĨ — phải ghi TRƯỚC khi xem dữ liệu]  ",
     "- **Nhóm nhỏ tiền định:** Theo tuổi < 65/≥ 65 — TIỀN ĐỊNH  "),
    ("- **Điều chỉnh:** [CẦN — Bonferroni / FDR nếu > 3 kết cục chính]  ",
     "- **Điều chỉnh:** Chỉ 1 kết cục chính nên không cần hiệu chỉnh  "),
    ("- [CẦN BÁC SĨ thêm kịch bản cụ thể]  ", "- Kịch bản: loại trừ bỏ thuốc > 30% thời gian theo dõi  "),
    # 02/12/2026 (TN-TT-08): §10 «Phần mềm» không còn ô trống — khuôn khai đúng động cơ G6.
    ("- **Packages:** [CẦN — survival, lme4, mice, gtsummary...]  ", "- **Packages:** survival, mice  "),
    ("- **Random seed:** [CẦN BÁC SĨ ẤN ĐỊNH — ví dụ: set.seed(2026)]  ", "- **Random seed:** set.seed(20260822)  "),
    ("| 1.0 | 2026-08-22 | [CẦN TÊN TÁC GIẢ] | Bản đầu tiên (tự động từ G1) |",
     "| 1.0 | 2026-08-22 | BS. Canary  | Bản đầu tiên (tự động từ G1) |"),
    ("| [CẦN thêm biến] | | |", "| age, hba1c_baseline | | |"),
    ("| [CẦN KẾT QUẢ THẬT] | | | |", "| (điền sau khi có dữ liệu thật) | | | |"),
    ("║ KQ chính  : [CẦN BÁC SĨ ĐIỀN — từ SAP §2]                 ║",
     "║ KQ chính  : Kết cục tổng hợp canary                        ║"),
    ("║ Phân tích : [CẦN BÁC SĨ ĐIỀN — quần thể phân tích]        ║",
     "║ Phân tích : Intention-to-treat (ITT)                      ║"),
)


# 04/10/2026 (soát từng cổng G4): SAP RCT in estimand G1 (G4-03) — đồ gá truyền estimand đủ 5 thuộc tính và bộ chấm
# nhận CÙNG đặc tả (G4-AUTO-15); G3 chấm sống truyền dạng đã chốt (G4-AUTO-12); xác nhận G4 gắn dấu nội dung SAP.
_G4_ESTIMAND: Dict[str, str] = {
    "population": "Người trưởng thành tổng hợp canary",
    "treatment_condition": "Can thiệp canary so với chăm sóc chuẩn",
    "variable": "Kết cục tổng hợp canary",
    "intercurrent_events_strategy": "Treatment-policy cho ngừng điều trị",
    "population_summary_measure": "Tỷ số nguy cơ",
}
_G4_G3_SONG_PASS: Dict[str, Any] = {"gate": "G3", "status": "PASS_G3_CONFIRMED", "muc": "PASS", "dat": True,
                                     "bi_chan": False, "nguon": "song", "ly_do": "đồ gá canary"}


def _g4_dien_phan_rct(text: str) -> str:
    """Điền phần riêng SAP RCT: «Quần thể phân tích CHÍNH» (§4) và mọi ô §13–§15 (bắt buộc từ 04/10/2026)."""
    text = re.sub(r"(- \*\*Quần thể phân tích CHÍNH:\*\*) \[CẦN[^\]]*\]",
                  r"\1 ITT — khớp chiến lược treatment-policy; per-protocol là phân tích độ nhạy ở §9", text)
    dau, cuoi = text.index("### §13"), text.index("## PHẦN 4")
    khoi = re.sub(r"\[CẦN[^\]]*\]", "Không — can thiệp canary nguy cơ thấp, theo dõi ngắn; lý do ghi trong đề cương",
                  text[dau:cuoi])
    return text[:dau] + khoi + text[cuoi:]


def _g4_fresh_sap(design_code: str = "rct", **overrides) -> str:
    kwargs = dict(
        study=STUDY, topic="Đề tài canary G4", design_primary="RCT song song",
        reporting_std="CONSORT 2025", n_adjusted=400, alpha=0.05, power=0.8,
        effect_val=0.7, effect_type="RR", run_date="2026-08-22",
    )
    kwargs.update(overrides)
    return G4.generate(
        kwargs["study"], kwargs["topic"], design_code, kwargs["design_primary"],
        kwargs["reporting_std"], kwargs["n_adjusted"], kwargs["alpha"],
        kwargs["power"], kwargs["effect_val"], kwargs["effect_type"],
        kwargs["run_date"], kwargs.get("sd"),
        hypothesis_type=kwargs.get("hypothesis_type", "superiority"),
        margin=kwargs.get("margin"),
        estimand=kwargs.get("estimand", _G4_ESTIMAND),
    )


def _g4_filled_sap(**overrides) -> str:
    design_code = overrides.pop("design_code", "rct")
    text = _g4_fresh_sap(design_code=design_code, **overrides)
    for old, new in _COMPARATIVE_FILLS:
        if old not in text:
            raise AssertionError(f"template G4 đã đổi hình dạng, thiếu placeholder: {old[:50]!r}")
        text = text.replace(old, new)
    return _g4_dien_phan_rct(text) if design_code == "rct" else text


def _g4_checkpoint(**overrides) -> Dict[str, Any]:
    value = {"gate": "G4", "study": STUDY, "design_code": "rct", "guardrail": "✅ PASS"}
    value.update(overrides)
    return value


def _g4_g3_checkpoint(**overrides) -> Dict[str, Any]:
    value = {
        "design_code": "rct", "alpha": 0.05, "power": 0.8, "n_adjusted": 400,
        "confirmed_n": None, "effect_val": 0.7, "effect_type": "RR",
        "hypothesis_type": "superiority", "margin": None, "sd": None,
    }
    value.update(overrides)
    return value


def _g4_meta(g4_overrides=None, g3_overrides=None) -> Dict[str, Any]:
    g4 = {
        "epv_vif_reviewed": True, "missing_data_mechanism_confirmed": True,
        "subgroup_multiplicity_predefined_confirmed": True,
        "reviewed_by_role": "STATISTICIAN", "reviewed_at": "2026-08-22T08:00:00+00:00",
    }
    g4.update(g4_overrides or {})
    g3 = dict(g3_overrides or {})
    return {"gate_params": {"G4": g4, "G0": {}, "G1": {}, "G3": g3}}


def _evaluate_g4(**overrides) -> Dict[str, Any]:
    kwargs = dict(
        study=STUDY,
        checkpoint=_g4_checkpoint(),
        artifact_text=_g4_filled_sap(),
        g3_checkpoint=_g4_g3_checkpoint(),
        g1_checkpoint={"design": {"internal_code": "rct"}},
        meta=_g4_meta(),
        ledger_signed=True,
        ledger_reason="",
        signature_scope="role",
        role_key_available=True,
        cross_gate_refs={"G2": "IRB-CANARY", "G4": "STAT-CANARY", "G8": "REV-CANARY", "G9": "PI-CANARY"},
        g3_song=_G4_G3_SONG_PASS,
        dac_ta={"estimand": _G4_ESTIMAND},
    )
    kwargs.update(overrides)
    # 23/11/2026: SAP đem ký đã qua bước lập hợp đồng SAP máy đọc (băm trong chứng chỉ khoá — G4-AUTO-13)
    co_bam, _hd = HD.gan_vao_sap(kwargs["artifact_text"], kwargs["study"], None)
    kwargs["artifact_text"] = co_bam if co_bam is not None else kwargs["artifact_text"]
    kwargs.setdefault("hop_dong_loi", HD.loi_bam_van_ban(kwargs["artifact_text"], kwargs["study"]))
    meta = json.loads(json.dumps(kwargs["meta"]))
    meta.setdefault("gate_params", {}).setdefault("G4", {}).setdefault(
        "dau_van_tay_chot", G4Q.dau_van_tay_g4(kwargs["artifact_text"]))
    kwargs["meta"] = meta
    return G4Q.evaluate_g4_quality(**kwargs)


# ════════════════════════════════════════════════════════════════════════════
# Đồ gá — G8 (bình duyệt độc lập). Mượn từ tests/test_g8_quality_gate.py.
# SỬA 05/10/2026 (soát từng cổng G8): «gói TỐT» phải hợp lệ theo hợp đồng G8-2026.2 — bản nhận xét cũ khuyến nghị kèm
# MỘT lỗi nghiêm trọng + «Cần sửa thêm», không có khối khai báo người phản biện; A9 không nhúng băm; bản thảo còn «Kết
# quả sẽ được điền sau…» — chính các ca G8 nay CHẶN/REVIEW (G8-01/02/03/04). Không nới luật: sửa đồ gá cho hợp lệ.
# ════════════════════════════════════════════════════════════════════════════

_G8_CLEAN_MANUSCRIPT = """# Bản thảo

## Tóm tắt
Nghiên cứu canary đánh giá can thiệp tổng hợp.

## Phương pháp
Kết cục chính là kết cục tổng hợp canary.
Nhóm nghiên cứu có sử dụng công cụ trí tuệ nhân tạo để hiệu đính ngôn ngữ.

## Kết quả
Tổng cộng 120 người tham gia được phân tích; tỷ lệ kết cục tổng hợp canary là 8%.

## TÀI LIỆU THAM KHẢO
1. Tác giả canary. Tạp chí tổng hợp 2026.
"""

_G8_SAP_TEXT = "# SAP\nKết cục chính: kết cục tổng hợp canary.\n"

_G8_REVIEW_REPORT = """# NHẬN XÉT PHẢN BIỆN

## KHUYẾN NGHỊ
SỬA NHỎ
Lý do: phương pháp phù hợp thiết kế, kết cục chính khớp SAP; chỉ còn góp ý trình bày nhỏ.

## LỖI NGHIÊM TRỌNG (phải sửa trước khi nộp)
Không có.

## GÓP Ý NHỎ
- Rút gọn phần mở đầu.

## CÂU HỎI CHO TÁC GIẢ
1. Vì sao chọn ngưỡng này?

## KHAI BÁO CỦA NGƯỜI PHẢN BIỆN
Xung đột lợi ích với nhóm nghiên cứu: ☑ Không có ☐ Có (ghi rõ):
Có phải đồng tác giả/cấp trên/cấp dưới trực tiếp của tác giả không: ☑ Không ☐ Có
Có dùng AI khi phản biện không: ☑ Không ☐ Có (tên công cụ + mục đích):
Cam kết không tải bản thảo lên công cụ AI thiếu bảo mật khi chưa được cho phép: ☑ Xác nhận

## KẾT LUẬN TỔNG THỂ
Sẵn sàng nộp.
"""


def _g8_a9(manuscript_text: str, review_report_text: str) -> str:
    """A9 đúng khuôn run_g8_auto: nhúng băm bản thảo + bản nhận xét (hợp đồng CHUNG-E) của CHÍNH văn bản đang chấm."""
    dong = ["# A9 — GÓI TIỀN NỘP BÀI", "Nội dung tự kiểm toàn bộ pipeline G0-G7."]
    if manuscript_text.strip():
        dong.append(CS.dong_bam_a9(CS.NHAN_BAM_BAN_THAO, f"G7_A8_MANUSCRIPT_{STUDY}.md",
                                   hashlib.sha256(manuscript_text.encode("utf-8")).hexdigest()))
    if review_report_text.strip():
        dong.append(CS.dong_bam_a9(CS.NHAN_BAM_BAO_CAO_PHAN_BIEN, f"G8_PEER_REVIEW_REPORT_{STUDY}.md",
                                   hashlib.sha256(review_report_text.encode("utf-8")).hexdigest()))
    dong += ["[CAN] Vài mục hành chính (CRediT/COI) còn chờ bác sĩ điền.", "Cần bác sĩ kiểm chứng."]
    return "\n".join(dong) + "\n"


_G8_PRESUBMISSION_TEXT = _g8_a9(_G8_CLEAN_MANUSCRIPT, _G8_REVIEW_REPORT)


def _g8_checkpoint(**overrides) -> Dict[str, Any]:
    value = {
        "gate": "G8",
        "study": STUDY,
        "guardrail": {"passed": True},
        "reporting_score_pct": 82.0,
        "pipeline_completeness": {
            f"G{i}": {"status": "PASS", "artifact": f"G{i}_ARTIFACT", "checkpoint_exists": True}
            for i in range(8)
        },
        "pipeline_pass_count": 8,
    }
    value.update(overrides)
    return value


def _g8_meta(**g8_overrides) -> Dict[str, Any]:
    g8 = {
        "primary_outcome": "kết cục tổng hợp canary",
        "ai_use_declared": True,
        "ai_tools": "Claude Opus 5",
        "ai_purpose": "hiệu đính ngôn ngữ",
        "ai_declared_in_cover_letter": True,
        "interventional": True,
        "registration_id": "NCT00000000",
        "registration_date": "2026-01-10",
        "first_enrolment_date": "2026-02-01",
        "data_sharing_statement": (
            "Chúng tôi sẽ chia sẻ dữ liệu cá nhân đã khử định danh; dữ liệu nào: bộ "
            "biến kết cục chính; kèm đề cương và SAP; thời gian: từ 6 tháng sau công "
            "bố, không có ngày kết thúc; tiêu chí truy cập: nhà nghiên cứu có đề cương "
            "được duyệt, qua cơ chế kho dữ liệu của đơn vị."
        ),
        "cover_letter_no_duplicate_submission": True,
        "cover_letter_coi_declared": True,
        "cover_letter_all_authors_approved": True,
        "cover_letter_corresponding_contact": True,
        "cover_letter_preprint_status": True,
        "reviewer_coi_declared": True,
        "reviewer_independence_declared": True,
        "reviewer_ai_use_declared": True,
        "reviewer_confidentiality_declared": True,
    }
    g8.update(g8_overrides)
    return {"gate_params": {"G8": g8}}


def _evaluate_g8(**overrides) -> Dict[str, Any]:
    kwargs = dict(
        study=STUDY,
        checkpoint=_g8_checkpoint(),
        presubmission_text=_G8_PRESUBMISSION_TEXT,
        manuscript_text=_G8_CLEAN_MANUSCRIPT,
        sap_text=_G8_SAP_TEXT,
        review_report_text=_G8_REVIEW_REPORT,
        g2_checkpoint={},
        meta=_g8_meta(),
        citation_ok=True,
        citation_detail="A12 đạt (canary)",
        ledger_signed=True,
        ledger_reason="",
        signature_scope="role",
        role_key_available=True,
        cross_gate_refs={"G2": "IRB-CANARY", "G4": "STAT-CANARY", "G8": "REV-CANARY", "G9": "PI-CANARY"},
        # 05/10/2026: thiết kế sống (G8-10) + tiền đề G7 chấm sống PASS (G8-06) — evaluate_study tính, ở đây truyền tay.
        design_code="rct",
        tien_de_g7={"status": "PASS", "evidence": "G7=PASS_G7_CONFIRMED (canary)"},
    )
    kwargs.update(overrides)
    if "presubmission_text" not in overrides and (
            "manuscript_text" in overrides or "review_report_text" in overrides):
        kwargs["presubmission_text"] = _g8_a9(kwargs["manuscript_text"], kwargs["review_report_text"])
    return G8Q.evaluate_g8_quality(**kwargs)


# ════════════════════════════════════════════════════════════════════════════
# Đồ gá — G2 (đạo đức/IRB + phiếu đồng thuận). Thêm 03/10/2026 (hợp đồng ô trống chung
# `placeholder_contract`). Mượn đúng hình dạng gói hồ sơ + bản đăng ký WHO TRDS + attestation mà
# tests/test_g2_quality_gate.py xác nhận là "gói tốt" đạt PASS_G2_APPROVED; dữ liệu TỔNG HỢP, không PII.
# ════════════════════════════════════════════════════════════════════════════

# Hai dòng ICF ĐÃ ĐIỀN THẬT của gói tốt — lỗi gài thay đúng MỘT dòng bằng ô mẫu khuôn sinh run_g2_auto.py in ra.
_G2_ICF_VI_LINE = "Mục đích: tìm hiểu hiệu quả của can thiệp canary ở người trưởng thành."
_G2_ICF_EN_LINE = "Location: Canary outpatient clinic."
# Dòng kế hoạch quản lý dữ liệu ĐÃ ĐIỀN — ca gài thay bằng ô «___» mà chỉ bộ dò mới (hợp đồng chung, họ TRONG) thấy.
_G2_DMP_LINE = "Thời gian lưu: 10 năm sau kết thúc nghiên cứu."
# Ngày chấm CỐ ĐỊNH: attestation có hạn 2026-07-20 → 2027-07-20; dùng date.today() thì canary tự đỏ khi hết hạn.
_G2_TODAY = date(2026, 7, 27)

# 04/10/2026 (soát từng cổng G2-04/G2-11): ICF của RCT phải đủ nhãn mục theo thiết kế ở đầu dòng và bản tiếng Anh
# cùng tập mục — gói TỐT có đủ (nội dung tổng hợp).
_G2_NHAN_ICF_RCT = ("1", "1b", "2", "2b", "3", "4", "4b", "4c", "5", "5b", "6", "6b", "6c", "6d", "6f", "6g", "6h", "7")
_G2_ICF_VI_MUC = "\n".join(f"{n}. MỤC {n.upper()}\n   Nội dung đã hoàn thiện." for n in _G2_NHAN_ICF_RCT)
_G2_ICF_EN_MUC = "\n".join(f"{n}. SECTION {n.upper()}\n   Completed content." for n in _G2_NHAN_ICF_RCT)

_G2_CLEAN_PACKAGE = f"""# A3 — HỒ SƠ ĐẠO ĐỨC
## TÀI LIỆU 1 — Đơn xin phê duyệt IRB
## TÀI LIỆU 2 — Tóm tắt đề cương
## TÀI LIỆU 3 — Bảng RỦI RO lợi ích
## TÀI LIỆU 4 — PHIẾU ĐỒNG Ý THAM GIA NGHIÊN CỨU
{_G2_ICF_VI_LINE}
{_G2_ICF_VI_MUC}
## TÀI LIỆU 5 — English informed consent
{_G2_ICF_EN_LINE}
{_G2_ICF_EN_MUC}
## TÀI LIỆU 6 — KẾ HOẠCH QUẢN LÝ DỮ LIỆU
{_G2_DMP_LINE}
## TÀI LIỆU 7 — Checklist nộp Hội đồng
## TÀI LIỆU 8 — NGUỒN TÀI TRỢ VÀ XUNG ĐỘT LỢI ÍCH
### BỒI THƯỜNG KHI CÓ TỔN HẠI
Chính sách đã được đơn vị và Hội đồng rà soát.
### Kế hoạch an toàn
Theo dõi AE/SAE; DSMB/DMC độc lập; quy tắc dừng tiền định.
> Cần bác sĩ kiểm chứng.
"""


def _g2_meta() -> Dict[str, Any]:
    return {
        "gate_params": {
            "G0": {
                "population": "Người trưởng thành mắc bệnh canary",
                "intervention": "Can thiệp canary",
                "comparison": "Chăm sóc chuẩn",
                "outcomes": ["Kết cục tổng hợp canary", "Nhập viện"],
                "primary_outcome": "Kết cục tổng hợp canary",
                "primary_outcome_measure": "Tỷ lệ người đạt đáp ứng",
                "primary_outcome_timepoint": "12 tuần",
            },
            "G1": {
                "intervention_or_exposure": "Can thiệp canary theo protocol",
                "comparator": "Chăm sóc chuẩn",
                "inclusion_criteria": ["Tuổi từ 18", "Chẩn đoán bệnh canary"],
                "exclusion_criteria": ["Chống chỉ định can thiệp canary"],
                "primary_outcome": "Kết cục tổng hợp canary",
                "secondary_outcomes": ["Nhập viện"],
                # 04/10/2026 (G1-11 / QĐ-15): gói TỐT của RCT phải KHAI tường minh Annex 2 (không phương pháp mới).
                "annex2": {"applicable": False},
                # 04/10/2026 (G2-07): masking RCT do PI khai (WHO TRDS mục 15).
                "blinding": "Double blind",
            },
            # 04/10/2026 (G2-07, G2-03): mục WHO TRDS 9/12 do PI khai; kế hoạch an toàn RCT đã được PI xác nhận.
            "G2": {"protocol_version": "2.1", "icf_version": "2.0",
                   "public_title": "Can thiệp canary có giúp người lớn khỏe hơn không",
                   "health_condition": "Bệnh canary ở người trưởng thành", "safety_plan_confirmed": True},
        }
    }


def _g2_attestation(package_text: str) -> Dict[str, Any]:
    return {
        "schema_version": G2Q.ATTESTATION_SCHEMA,
        "study": STUDY,
        "ethics_decision": "APPROVED",
        "ethics_committee_ref": "IRB-CANARY",
        "approval_number": "IRB-CANARY-2026-001",
        "approval_date": "2026-07-20",
        "valid_until": "2027-07-20",
        "no_expiry_confirmed": False,
        "approval_scope": "Protocol 2.1 và ICF 2.0",
        "approved_protocol_version": "2.1",
        "approved_icf_version": "2.0",
        "icf_waiver_approved": False,
        "recruitment_mode": "PROSPECTIVE_NEW_PARTICIPANTS",
        "first_enrolment_date": "2026-08-15",
        "registration": {
            "required": True,
            "status": "REGISTERED",
            "registry": "ClinicalTrials.gov",
            "registration_id": "NCT00000001",
            "registration_date": "2026-07-25",
        },
        "package_sha256_before_attestation": hashlib.sha256(
            G2Q.strip_attestation(package_text).encode("utf-8")
        ).hexdigest(),
        "attested_at": "2026-07-27T10:00:00+07:00",
        # 04/10/2026 (G2-08): dấu đầu vào lúc ký (thư mục canary không có G1/G3 checkpoint ⇒ chỉ phụ thuộc meta).
        "dau_dau_vao": G2Q.dau_dau_vao_g2(Path("/khong-ton-tai-canary-g2"), _g2_meta())[0],
        "ethics_committee_ref_source": "explicit",
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }


def _g2_package_with(old_line: str, new_line: str) -> str:
    """Gói tốt với ĐÚNG MỘT dòng ICF bị thay (lỗi gài một-thay-đổi)."""
    if _G2_CLEAN_PACKAGE.count(old_line) != 1:
        raise AssertionError(f"gói G2 canary đã đổi hình dạng, thiếu dòng: {old_line[:50]!r}")
    return _G2_CLEAN_PACKAGE.replace(old_line, new_line)


def _evaluate_g2(tmp_path: Path, package_text: Optional[str] = None) -> Dict[str, Any]:
    """Chấm G2 THẬT (evaluate_g2_quality) trên gói ĐÃ có attestation IRB + sổ cái hợp lệ — gói tốt đạt
    PASS_G2_APPROVED, nên mọi lỗi gài kéo được trạng thái xuống là do chính nội dung gài."""
    base = _G2_CLEAN_PACKAGE if package_text is None else package_text
    signed = G2Q.append_attestation(base, _g2_attestation(base))
    g2_dir = tmp_path / "g2-canary"
    g2_dir.mkdir(parents=True, exist_ok=True)
    package_path = g2_dir / f"G2_A3_ETHICS_PACKAGE_{STUDY}.md"
    package_path.write_text(signed, encoding="utf-8", newline="\n")
    # 04/10/2026 (G2-03): gói TỐT của RCT có kế hoạch an toàn riêng đủ 5 mục (nội dung tổng hợp).
    # 15/12/2026 (DAMOCLES 2005): mục 4 khai rõ có/không lập DSMB/DMC (G2-AUTO-07)
    tieu_de_4 = dict(G2Q.MUC_KE_HOACH_AN_TOAN)["4"]
    (g2_dir / G2Q.ten_ke_hoach_an_toan(STUDY)).write_text(
        G2Q.khung_ke_hoach_an_toan(STUDY).replace(
            f"## {tieu_de_4}\n\n[CẦN — chủ nhiệm điền]",
            f"## {tieu_de_4}\n\nKhông lập DSMB/DMC: can thiệp nguy cơ thấp, theo dõi ngắn, không phân tích giữa kỳ.", 1,
        ).replace("[CẦN — chủ nhiệm điền]", "Nội dung đã điền và rà."),
        encoding="utf-8", newline="\n")
    registration_path = G2Q.build_registration_draft(
        study=STUDY,
        topic="Can thiệp canary ở người trưởng thành",
        design_code="rct",
        design_primary="Thử nghiệm ngẫu nhiên có đối chứng",
        risk={"registration": "BẮT BUỘC trước tuyển mẫu", "register_where": "ClinicalTrials.gov"},
        n_target=200,
        out_dir=g2_dir,
        generated_at="2026-07-27T10:00:00+07:00",
        meta=_g2_meta(),
    )
    return G2Q.evaluate_g2_quality(
        study=STUDY,
        design_code="rct",
        package_path=package_path,
        registration_path=registration_path,
        g1_checkpoint={"quality_gate": {"status": "PASS_G1_CONFIRMED"}},
        meta=_g2_meta(),
        guardrail_passed=True,
        ledger_approved=True,
        today=_G2_TODAY,
    )


# ════════════════════════════════════════════════════════════════════════════
# Khung lỗi gài
# ════════════════════════════════════════════════════════════════════════════

@dataclass
class InjectedError:
    code: str
    gate: str
    history: str
    build_report: Callable[[], Dict[str, Any]]
    criterion_id: str
    expect_criterion_status: frozenset
    bad_overall_statuses: frozenset  # tổng trạng thái KHÔNG được rơi vào đây
    tmp_needed: bool = False


def _row(report: Mapping[str, Any], criterion_id: str) -> Optional[Dict[str, Any]]:
    for key in ("automatic_criteria", "approval_criteria", "human_criteria", "human_approval_criteria"):
        for row in report.get(key, []):
            if row["id"] == criterion_id:
                return row
    return None


def build_injected_errors(tmp_path: Optional[Path] = None) -> List[InjectedError]:
    """Danh sách N lỗi BIẾT TRƯỚC, ưu tiên đúng các họ lỗi mà chuỗi cổng G0–G10
    đã từng mắc thật (xem CLAUDE.md + docstring các module gN_quality_gate.py)."""
    tmp_path = tmp_path or Path.cwd()

    errors: List[InjectedError] = []

    # ── G3 — bảng độ nhạy tự mâu thuẫn với N chính đã kết luận ─────────────
    errors.append(InjectedError(
        code="G3-SENS-TABLE-BASE-DRIFT",
        gate="G3 (cỡ mẫu)",
        history=(
            "guardrail_check() cũ của G3 chỉ soi VĂN BẢN do chính run_g3_auto.py "
            "sinh ra (tautology), không kiểm SỐ — bảng độ nhạy có thể tự mâu thuẫn "
            "với N đã kết luận mà không ai bắt được. Vá 2026-07-28, criterion "
            "G3-AUTO-09."
        ),
        build_report=lambda: _evaluate_g3(tmp_path, artifact=_g3_artifact(base_cell=245)),
        criterion_id="G3-AUTO-09",
        expect_criterion_status=frozenset({"REVIEW", "BLOCK"}),
        bad_overall_statuses=frozenset({"PASS_G3_CONFIRMED"}),
    ))

    errors.append(InjectedError(
        code="G3-N-PER-GROUP-MISMATCH",
        gate="G3 (cỡ mẫu)",
        history=(
            "checkpoint n_per_group không khớp phép cộng ra N tổng (n_per_group×2 "
            "≠ n_adjusted) — cùng lớp lỗi 'con số không đo thứ nó tự nhận' đã tìm "
            "thấy nhiều lần trong dự án (BH30-33). Criterion G3-AUTO-09."
        ),
        build_report=lambda: _evaluate_g3(tmp_path, checkpoint=_g3_checkpoint(n_per_group=100)),
        criterion_id="G3-AUTO-09",
        expect_criterion_status=frozenset({"REVIEW", "BLOCK"}),
        bad_overall_statuses=frozenset({"PASS_G3_CONFIRMED"}),
    ))

    errors.append(InjectedError(
        code="G3-NI-MARGIN-MISSING",
        gate="G3 (cỡ mẫu)",
        history=(
            "hypothesis_type=non_inferiority nhưng margin(Δ) rỗng — an toàn tối "
            "quan trọng cho NI/equivalence (FDA/EMA đều đòi Δ có nguồn). Criterion "
            "G3-AUTO-11, vá 2026-07-28."
        ),
        build_report=lambda: _evaluate_g3(
            tmp_path, checkpoint=_g3_checkpoint(hypothesis_type="non_inferiority", margin=None)
        ),
        criterion_id="G3-AUTO-11",
        expect_criterion_status=frozenset({"BLOCK"}),
        bad_overall_statuses=frozenset({"PASS_G3_CONFIRMED"}),
    ))

    errors.append(InjectedError(
        code="G3-NGUON-DA-RUT",
        gate="G3 (cỡ mẫu)",
        history=(
            "Nguồn của cỡ mẫu chỉ được soi DẠNG PMID/DOI: bài đã rút và PMID không tồn tại đều qua G3. "
            "Criterion G3-AUTO-05, vá 2026-12-29."
        ),
        build_report=lambda: _evaluate_g3(tmp_path, nguon="retracted"),
        criterion_id="G3-AUTO-05",
        expect_criterion_status=frozenset({"REVIEW", "BLOCK"}),
        bad_overall_statuses=frozenset({"PASS_G3_CONFIRMED"}),
    ))

    # ── G4 — SAP đã ký không còn khớp G3_checkpoint HIỆN TẠI (F5) ──────────
    errors.append(InjectedError(
        code="G4-SAP-ALPHA-DRIFT",
        gate="G4 (khóa SAP)",
        history=(
            "SAP §12 ký alpha=0.05, nhưng G3 chạy LẠI SAU khi sinh SAP với "
            "alpha=0.10 — chữ ký mật mã chỉ bảo vệ TOÀN VẸN nội dung đang có, "
            "không bảo đảm nội dung đó còn ĐÚNG với cỡ mẫu thật. Phát hiện F5, "
            "audit toàn diện G0-G10 2026-07-29. Criterion G4-AUTO-03."
        ),
        build_report=lambda: _evaluate_g4(g3_checkpoint=_g4_g3_checkpoint(alpha=0.10)),
        criterion_id="G4-AUTO-03",
        expect_criterion_status=frozenset({"BLOCK"}),
        bad_overall_statuses=frozenset({G4Q.STATUS_LOCKED}),
    ))

    errors.append(InjectedError(
        code="G4-SAP-N-DRIFT",
        gate="G4 (khóa SAP)",
        history=(
            "SAP đã ký N=400, G3_checkpoint HIỆN TẠI N=999 (G3 rerun sau khi SAP "
            "sinh, không ai ký lại) — SAP của Hội đồng ghi một N khác với cỡ mẫu "
            "kế hoạch thật. Cùng phát hiện F5, criterion G4-AUTO-03."
        ),
        build_report=lambda: _evaluate_g4(g3_checkpoint=_g4_g3_checkpoint(n_adjusted=999)),
        criterion_id="G4-AUTO-03",
        expect_criterion_status=frozenset({"BLOCK"}),
        bad_overall_statuses=frozenset({G4Q.STATUS_LOCKED}),
    ))

    errors.append(InjectedError(
        code="G4-NI-MARGIN-MISSING",
        gate="G4 (khóa SAP)",
        history=(
            "Cùng lỗ hổng an toàn NI/equivalence như ở G3, nhưng kiểm ĐỘC LẬP ở "
            "tầng G4 (đối chiếu ngược lại G3_checkpoint tại thời điểm ký) — hai "
            "cổng canh cùng một rủi ro theo hai đường khác nhau. Criterion "
            "G4-AUTO-09."
        ),
        build_report=lambda: _evaluate_g4(
            g3_checkpoint=_g4_g3_checkpoint(hypothesis_type="non_inferiority", margin=None)
        ),
        criterion_id="G4-AUTO-09",
        expect_criterion_status=frozenset({"BLOCK"}),
        bad_overall_statuses=frozenset({G4Q.STATUS_LOCKED}),
    ))

    errors.append(InjectedError(
        code="G4-SAP-UNFILLED-PLACEHOLDER",
        gate="G4 (khóa SAP)",
        history=(
            "SAP còn NGUYÊN placeholder '[CẦN...]' (chưa ai điền) mà chốt gác cũ "
            "(_g4_sections_still_draft) chỉ đếm 4/12 mục — SAP có thể ký dù §6/§7/"
            "§8/§10 còn trống hoàn toàn. Đúng họ lỗi 'cổng tuyên bố ĐẠT khi nội "
            "dung then chốt vẫn placeholder'. Criterion G4-AUTO-10."
        ),
        build_report=lambda: _evaluate_g4(artifact_text=_g4_fresh_sap()),
        criterion_id="G4-AUTO-10",
        expect_criterion_status=frozenset({"REVIEW", "BLOCK"}),
        bad_overall_statuses=frozenset({G4Q.STATUS_LOCKED}),
    ))

    # ── G8 — trích dẫn/rút bài chưa xác minh bị đọc thành 'không vấn đề' ───
    # ── G2 — hồ sơ IRB còn ô mẫu khuôn sinh (03/10/2026, hợp đồng ô trống chung) ──────────────────────────────
    errors.append(InjectedError(
        code="G2-ICF-EN-TO-BE-COMPLETED",
        gate="G2 (đạo đức/IRB)",
        history=(
            "Sự cố 03/10/2026 (C1a): ICF tiếng Anh còn 14 ô «[TO BE COMPLETED]» của khuôn sinh trong khi G2 chỉ đếm "
            "«[CẦN» — hồ sơ người bệnh ký có thể được báo sẵn sàng. Criterion G2-AUTO-05."
        ),
        build_report=lambda: _evaluate_g2(
            tmp_path / "g2-icf-en", _g2_package_with(_G2_ICF_EN_LINE, "Location: [TO BE COMPLETED]")
        ),
        criterion_id="G2-AUTO-05",
        expect_criterion_status=frozenset({"REVIEW", "BLOCK"}),
        bad_overall_statuses=frozenset({G2Q.STATUS_APPROVED}),
        tmp_needed=True,
    ))
    errors.append(InjectedError(
        code="G2-DMP-O-GACH-DUOI",
        gate="G2 (đạo đức/IRB)",
        history=(
            "Đo 03/10/2026: «Thời gian lưu: ___ năm» (ô không nhãn của khuôn sinh) lọt mọi bộ dò cũ — chỉ hợp đồng ô "
            "trống chung (họ TRONG, đã che chỗ ký/ngày) bắt. Criterion G2-AUTO-05."
        ),
        build_report=lambda: _evaluate_g2(
            tmp_path / "g2-dmp", _g2_package_with(_G2_DMP_LINE, "Thời gian lưu: ___ năm sau kết thúc nghiên cứu.")
        ),
        criterion_id="G2-AUTO-05",
        expect_criterion_status=frozenset({"REVIEW", "BLOCK"}),
        bad_overall_statuses=frozenset({G2Q.STATUS_APPROVED}),
        tmp_needed=True,
    ))

    errors.append(InjectedError(
        code="G8-CITATION-NOT-VERIFIED",
        gate="G8 (bình duyệt độc lập)",
        history=(
            "Cổng A12 (kiểm chứng trích dẫn/rút bài) chưa từng chạy hoặc chưa "
            "sạch — đúng họ lỗi FAIL-OPEN của BH27 (2026-08-14): khi trạng thái "
            "'chưa kiểm được' bị đọc nhầm thành 'không có vấn đề', all_clean=true "
            "được KÝ dù không một trích dẫn nào được kiểm. Criterion G8-AUTO-03."
        ),
        build_report=lambda: _evaluate_g8(citation_ok=False, citation_detail="A12 chưa chạy (canary)"),
        criterion_id="G8-AUTO-03",
        expect_criterion_status=frozenset({"BLOCK"}),
        bad_overall_statuses=frozenset({G8Q.STATUS_REVIEWED}),
    ))

    errors.append(InjectedError(
        code="G8-REVIEWER-NOT-INDEPENDENT",
        gate="G8 (bình duyệt độc lập)",
        history=(
            "Người ký G8 (reviewer_ref) TRÙNG với người ký G4 — một người đang "
            "tự duyệt cả cỡ mẫu lẫn bản thảo của chính mình. HMAC đối xứng không "
            "chứng minh được độc lập bằng mật mã; dấu hiệu rẻ nhất là đối chiếu "
            "reviewer_ref chéo cổng. Criterion G8-HUMAN-04, audit 2026-07-30/31."
        ),
        build_report=lambda: _evaluate_g8(
            cross_gate_refs={"G2": "IRB-CANARY", "G4": "SAME-PERSON", "G8": "SAME-PERSON", "G9": "PI-CANARY"}
        ),
        criterion_id="G8-HUMAN-04",
        expect_criterion_status=frozenset({"REVIEW"}),
        bad_overall_statuses=frozenset({G8Q.STATUS_REVIEWED}),
    ))

    return errors


# ════════════════════════════════════════════════════════════════════════════
# Chạy canary
# ════════════════════════════════════════════════════════════════════════════

def _clean_baselines(tmp_path: Path) -> Dict[str, Dict[str, Any]]:
    return {
        "G3": _evaluate_g3(tmp_path),
        "G4": _evaluate_g4(),
        "G8": _evaluate_g8(),
        "G2": _evaluate_g2(tmp_path / "g2-baseline"),
    }


_CLEAN_BEST_STATUS = {
    "G3": {G3Q.STATUS_CONFIRMED},
    "G4": {G4Q.STATUS_LOCKED},
    "G8": {G8Q.STATUS_REVIEWED},
    "G2": {G2Q.STATUS_APPROVED},
}


def run_canary(tmp_path: Optional[Path] = None) -> Dict[str, Any]:
    """Chạy toàn bộ canary: (1) xác nhận gói TỐT xanh trên cả 3 cổng đã nối
    dây, (2) gài từng lỗi biết trước và kiểm cổng có bắt đúng không."""
    import tempfile

    if tmp_path is None:
        with tempfile.TemporaryDirectory(prefix="canary-nc-") as td:
            return run_canary(Path(td))

    baselines = _clean_baselines(tmp_path)
    clean_findings: List[str] = []
    for gate, report in baselines.items():
        status = report["status"]
        if status not in _CLEAN_BEST_STATUS[gate]:
            clean_findings.append(f"{gate}: gói TỐT không đạt trạng thái tốt nhất (status={status!r})")
        bad_rows = [
            r for r in report.get("automatic_criteria", []) + report.get("approval_criteria", [])
            if r["status"] not in ("PASS",)
        ]
        for row in bad_rows:
            clean_findings.append(f"{gate}: gói TỐT vẫn bị {row['id']}={row['status']} ({row['evidence']})")

    injected_results: List[Dict[str, Any]] = []
    for err in build_injected_errors(tmp_path):
        report = err.build_report()
        row = _row(report, err.criterion_id)
        caught = bool(
            row is not None
            and row["status"] in err.expect_criterion_status
            and report["status"] not in err.bad_overall_statuses
        )
        injected_results.append({
            "code": err.code,
            "gate": err.gate,
            "history": err.history,
            "criterion_id": err.criterion_id,
            "criterion_status": row["status"] if row else None,
            "overall_status": report["status"],
            "caught": caught,
        })

    all_caught = all(r["caught"] for r in injected_results)
    clean_ok = not clean_findings
    exit_code = 0 if (all_caught and clean_ok) else 1

    return {
        "study": STUDY,
        "clean_baseline_ok": clean_ok,
        "clean_baseline_findings": clean_findings,
        "clean_baseline_statuses": {g: r["status"] for g, r in baselines.items()},
        "injected_results": injected_results,
        "exit_code": exit_code,
    }


def _print_report(result: Mapping[str, Any]) -> None:
    print("=" * 78)
    print(f"CANARY ĐẦU-CUỐI — chuỗi cổng NGHIÊN CỨU G0–G10 (đề tài giả: {result['study']})")
    print("=" * 78)
    print()
    print("① Gói TỐT (baseline sạch) trên các cổng đã nối dây:")
    for gate, status in result["clean_baseline_statuses"].items():
        mark = "✅" if not result["clean_baseline_findings"] else "⚠️"
        print(f"   {mark} {gate}: {status}")
    if result["clean_baseline_findings"]:
        print("   PHÁT HIỆN (gói TỐT lẽ ra phải sạch nhưng không):")
        for f in result["clean_baseline_findings"]:
            print(f"     - {f}")
    print()
    print("② Lỗi gài BIẾT TRƯỚC — cổng nào phải bắt, đã bắt chưa:")
    for r in result["injected_results"]:
        mark = "✅ BẮT ĐƯỢC" if r["caught"] else "❌ LỌT"
        print(f"   [{mark}] {r['code']} — {r['gate']} — tiêu chí {r['criterion_id']}="
              f"{r['criterion_status']!r}, tổng trạng thái={r['overall_status']!r}")
        print(f"        Lý do lịch sử: {r['history']}")
    print()
    n_total = len(result["injected_results"])
    n_caught = sum(1 for r in result["injected_results"] if r["caught"])
    print(f"Tổng kết: {n_caught}/{n_total} lỗi gài bị bắt đúng cổng.")
    if result["exit_code"] == 0:
        print("CANARY XANH — chuỗi cổng NGHIÊN CỨU G0–G10 bắt đủ lỗi biết trước.")
    else:
        print("CANARY ĐỎ — có lỗi gài KHÔNG bị cổng nào bắt, hoặc gói TỐT không sạch.")
        print("KHÔNG tự sửa canary cho hết đỏ mà không xác minh gate thật đã bắt —")
        print("một lỗi lọt có thể là khoảng trống THẬT của hệ cổng, không phải bug canary.")
    print("=" * 78)


# ════════════════════════════════════════════════════════════════════════════
# Wiring canary — chứng minh DÂY NỐI vào approve_gate.py THẬT (Sprint 9, task
# 9.5, thêm 2026-08-24). Canary phía trên gọi THẲNG evaluate_gN_quality() —
# đúng bề mặt logic tính điểm, nhưng KHÔNG đi qua approve_gate.py. Audit đa-
# agent 24/08 phát hiện: trước bản vá 9.1, approve_gate.py --gate G8 hoàn
# toàn KHÔNG gọi g8_quality_gate (import thiếu), và G2/G4 chỉ gọi SAU khi đã
# ghi ledger (advisory, không chặn). Canary gốc KHÔNG THỂ bắt được lỗ hổng
# này vì nó không chạm approve_gate.py — nếu ai revert bản vá 9.1, canary
# gốc VẪN XANH. Phần dưới đây gọi approve_gate.main() TRỰC TIẾP (đúng hàm
# CLI thật, không phải subprocess giả lập) với study/artifact THẬT trong
# exports/ (dọn sạch bằng try/finally, không đụng đề tài thật — tên study có
# tiền tố CANARY-WIRING riêng biệt), patch riêng evaluate_study của từng cổng
# để mô phỏng "cổng báo BLOCKED" — nếu dây nối còn nguyên, approve_gate PHẢI
# từ chối ghi ledger; nếu dây nối bị đứt (patch không bao giờ được gọi vì
# approve_gate.py không import/gọi module đó), ledger vẫn được ghi bình
# thường dù patch trả BLOCKED — đây chính là tín hiệu "dây nối đã đứt".
#
# TÊN ĐỀ TÀI RIÊNG MỖI LƯỢT (21/12/2026 — sự cố OneDrive tự ngắt sáng 21/12):
# approve_gate dựng thư mục đề tài cố định `<repo>/exports/<study>` nên canary
# phải ghi vào cây OneDrive. Trước bản vá, mỗi lượt tạo rồi xoá ĐÚNG năm tên
# `CANARY-WIRING-NC-{G8,G4,G2,THU-TU,BA-TRUC}`; lượt sau tạo lại đúng đường dẫn
# vừa xoá ⇒ OneDrive xử lý như tệp «tái chế» (HandleRecycledFile — nhật ký
# 21/12 lúc 11:36 và 12:15), cùng cơ chế đã làm OneDrive tự ngắt 4 lần sáng đó
# (bộ sinh vault Obsidian tạo lại 176 tệp vừa xoá). Nay mỗi lượt thêm hậu tố
# `-<pid>-<UTC>-<n>`: một đường dẫn chỉ được tạo một lần, xoá một lần, không
# bao giờ tái sinh. Thư mục sót của lượt bị giết giữa chừng (finally không
# chạy) được dọn ở đầu lượt sau khi đủ cũ — trước đây lượt sau tự dọn nhờ
# trùng tên.
#
# TỪ CHỐI ĐÚNG CHỐT, KHÔNG CHỈ «CÓ TỪ CHỐI» (21/12/2026 — sau #725): approve_gate
# chạy một CHUỖI chốt trước khi ghi ledger: bộ máy toàn vẹn → thứ tự khâu →
# (cửa vào) → ba trục → bộ chấm của cổng. Mỗi dây nối đặt tiền đề «đạt» cho mọi
# chốt khác trong chuỗi, ép đúng chốt cần kiểm báo chặn, rồi chỉ tính «bắt
# được» khi (1) hàm của chốt đó THẬT SỰ được gọi và (2) không chốt nào ĐỨNG
# SAU nó bị chạm tới — tức approve_gate dừng đúng tại chốt này. Thiếu (1):
# từ chối ở chốt đứng trước (lớp lỗi BH72). Thiếu (2): chốt được gọi nhưng
# kết quả bị bỏ qua, từ chối đến từ chốt sau. Cả hai đều là «đúng kết luận,
# sai lý do» và đều tính là DÂY NỐI ĐỨT.
# ════════════════════════════════════════════════════════════════════════════

import itertools as _itertools  # noqa: E402
import json as _json  # noqa: E402
import os as _os  # noqa: E402
import pkgutil as _pkgutil  # noqa: E402
import shutil as _shutil  # noqa: E402
import time as _time  # noqa: E402
from unittest import mock as _mock  # noqa: E402

import approve_gate as AG  # noqa: E402

_TIEN_TO_WIRING = "CANARY-WIRING-NC-"
# Đếm lượt trong cùng tiến trình: hai lượt cùng pid trong cùng giây (test gọi liền hai lần) vẫn khác tên.
_DEM_LUOT_WIRING = _itertools.count(1)
# Thư mục canary chỉ coi là SÓT khi cũ hơn ngưỡng này: một lượt chạy vài giây, nên không bao giờ dọn nhầm thư mục
# của lượt đang chạy song song ở tiến trình khác.
_TUOI_SOT_GIAY = 3600
_MAU_TEN_LUOT = re.compile(r"-\d+-\d{8}T\d{6}Z-\d+")


def _hau_to_luot_wiring() -> str:
    """Hậu tố riêng của một lượt canary dây nối: `<pid>-<UTC yyyymmddThhmmssZ>-<số lượt trong tiến trình>`."""
    return f"{_os.getpid()}-{_time.strftime('%Y%m%dT%H%M%SZ', _time.gmtime())}-{next(_DEM_LUOT_WIRING)}"


def _don_canary_sot(exports_dir: Path, ten_goc: Sequence[str], *, bay_gio: Optional[float] = None) -> List[str]:
    """Dọn thư mục canary dây nối SÓT (lượt trước bị giết trước khi `finally` chạy). Trả danh sách tên đã dọn.

    Chỉ đụng thư mục có tên ĐÚNG khuôn canary — tên gốc cố định của bản cũ, hoặc tên gốc + hậu tố lượt — và cũ hơn
    `_TUOI_SOT_GIAY`. Đề tài thật, thư mục khác khuôn và thư mục của lượt đang chạy đều không bị đụng."""
    if not exports_dir.is_dir():
        return []
    moc = (bay_gio if bay_gio is not None else _time.time()) - _TUOI_SOT_GIAY
    khuon = re.compile(
        "(?:" + "|".join(re.escape(t) for t in ten_goc) + ")(?:" + _MAU_TEN_LUOT.pattern + ")?"
    )
    da_don: List[str] = []
    for p in sorted(exports_dir.iterdir()):
        if not (p.name.startswith(_TIEN_TO_WIRING) and khuon.fullmatch(p.name)):
            continue
        try:
            if p.is_symlink() or not p.is_dir() or p.stat().st_mtime > moc:
                continue
        except OSError:
            continue
        _shutil.rmtree(p, ignore_errors=True)
        da_don.append(p.name)
    return da_don


@dataclass
class WiringCheck:
    code: str
    gate: str
    history: str
    study: str
    seed: Callable[[Path], Path]  # (study_dir) -> artifact_path đã ghi sẵn nội dung hợp lệ
    cli_args: Callable[[Path], List[str]]  # (artifact_path) -> list args CLI thêm
    patch_target: str  # "g8_quality_gate.evaluate_study" | "g4_quality_gate.evaluate_study" | ...
    patch_report: Any  # giá trị GIẢ LẬP mà hàm bị patch phải trả về (report BLOCKED, danh sách khâu chưa khoá…)
    # Bộ chấm của cổng mà lệnh ký đi qua (luôn đứng SAU mọi chốt chung). Dây nối của chính bộ chấm ⇒ trùng patch_target;
    # dây nối của một chốt chung ⇒ canary gắn mock THEO DÕI (wraps, không đổi hành vi) để biết approve_gate có đi quá
    # chốt đó hay không.
    cham_cong: str = ""
    # 29/11/2026: True ⇒ chỉ tính «bắt được» khi hàm bị patch THẬT SỰ được gọi — chống «đúng kết luận, sai lý do»
    # (approve_gate từ chối ở một bước khác mà dây nối cần kiểm đã đứt). 21/12/2026: mặc định True cho MỌI dây nối —
    # từ #725 chốt bộ máy chặn trước mọi chốt khác, dây nào để False sẽ «bắt được» nhờ chốt bộ máy khi chạy ngoài
    # pytest (CLI, kiem_chi_tiet_he_nghien_cuu S7).
    bat_buoc_goi: bool = True


# CHỐT THỨ TỰ KHÂU (29/11/2026): approve_gate đo các khâu trước bằng hàm này TRƯỚC khi chấm cổng. Đề tài canary không
# có chuỗi G0→G(n−1) ⇒ phép kiểm dây nối BỘ CHẤM phải đặt tiền đề «khâu trước đã khoá», nếu không approve_gate từ chối
# ở chốt thứ tự và canary báo «bắt được» vì SAI lý do (đúng lớp lỗi BH72). Dây nối của CHÍNH chốt thứ tự được kiểm
# riêng bằng WIRING-ORDER-LOCK-NOT-ENFORCED.
_DICH_CHOT_THU_TU = "approve_gate.BDM.khau_truoc_chua_khoa"
# CHỐT BA TRỤC (01/12/2026): approve_gate gọi nguyen_tac_cong.kiem_ba_truc (khoa học · đạo đức & nguyên tắc · chất
# lượng) sau chốt thứ tự. Cùng lý do: phép kiểm dây nối khác đặt tiền đề «đủ ba trục»; dây nối của CHÍNH chốt ba trục
# kiểm riêng bằng WIRING-THREE-AXIS-NOT-ENFORCED.
_DICH_CHOT_BA_TRUC = "nguyen_tac_cong.kiem_ba_truc"
_BA_TRUC_DAT = {"gate": "?", "trang_thai": "DUOC_TRINH", "cho_ky": True,
                "theo_truc": {"khoa_hoc": [], "nguyen_tac": [], "chat_luong": []}, "bam_ly_do": "canary",
                "trung_thuc": [], "quyet_dinh_bac_si": None, "vet": None}
# CHỐT TOÀN VẸN BỘ MÁY (21/12/2026, #725): approve_gate._chot_bo_may gọi toan_ven_bo_may.kiem_truoc_ghi TRƯỚC mọi chốt
# khác. Chốt đo TRẠNG THÁI MÁY (sync_safety ở repo gốc, mã = HEAD = origin ở vùng khoá) nên worktree, CI và cây đang
# sửa đều bị chặn đúng luật; dưới pytest conftest cách ly nó, nhưng chạy CLI hay qua kiem_chi_tiet_he_nghien_cuu thì
# không. Canary kiểm DÂY NỐI, không kiểm trạng thái máy ⇒ các dây nối khác đặt tiền đề «bộ máy toàn vẹn»; dây nối của
# CHÍNH chốt này kiểm riêng bằng WIRING-BO-MAY-NOT-ENFORCED.
_DICH_CHOT_BO_MAY = "toan_ven_bo_may.kiem_truoc_ghi"
_BO_MAY_TOAN_VEN = {"ap_dung": True, "cho_ghi": True, "ly_do": [], "canh_bao": [], "viec": "canary",
                    "do": {"commit": None, "theo_doi": None, "sync_safety": "canary", "git": "canary"}}
# Chuỗi chốt chung theo ĐÚNG thứ tự approve_gate.main gọi (chốt cửa vào nằm giữa thứ tự khâu và ba trục; đề tài canary
# không có study_meta nên nó cho qua, không cần tiền đề). Bộ chấm của cổng (WiringCheck.cham_cong) luôn đứng sau cả
# chuỗi. Mỗi dây nối: chốt khác trong chuỗi nhận tiền đề «đạt», chốt cần kiểm nhận patch_report.
_CHUOI_CHOT = (_DICH_CHOT_BO_MAY, _DICH_CHOT_THU_TU, _DICH_CHOT_BA_TRUC)
_TIEN_DE_DAT: Dict[str, Callable[[], Any]] = {
    _DICH_CHOT_BO_MAY: lambda: _json.loads(_json.dumps(_BO_MAY_TOAN_VEN)),
    _DICH_CHOT_THU_TU: lambda: [],
    _DICH_CHOT_BA_TRUC: lambda: _json.loads(_json.dumps(_BA_TRUC_DAT)),
}
_CHAM_G4 = "approve_gate.G4Q.evaluate_study"


def _wiring_seed_g8(study_dir: Path) -> Path:
    artifact = study_dir / G8Q.presubmission_artifact_name(study_dir.name)
    artifact.write_text(_G8_PRESUBMISSION_TEXT, encoding="utf-8", newline="\n")
    return artifact


def _wiring_seed_g4(study_dir: Path) -> Path:
    # SỬA vòng 27 (2026-09-06): tên cũ "G4_A5_SAP_FINAL.md" thiếu hậu tố
    # "_{study}" — approve_gate.py so khớp artifact với
    # G4Q.sap_artifact_name(args.study) TRƯỚC KHI gọi G4Q.evaluate_study()
    # bị patch (dòng ~521-536), nên với tên sai này approve_gate LUÔN từ
    # chối ngay ở bước so tên file, KHÔNG BAO GIỜ chạm tới patch —
    # caught=True bị suy ra từ lý do SAI (đúng lớp lỗi tautology BH72 mà
    # module này sinh ra để triệt tiêu, nay tái phát ngay trong chính nó).
    # Dùng đúng hàm hợp đồng dùng chung, khớp cách _wiring_seed_g8() đã
    # làm đúng với G8Q.presubmission_artifact_name().
    artifact = study_dir / G4Q.sap_artifact_name(study_dir.name)
    artifact.write_text(_g4_filled_sap(), encoding="utf-8", newline="\n")
    return artifact


def _wiring_seed_g2(study_dir: Path) -> Path:
    artifact = study_dir / f"G2_A3_ETHICS_PACKAGE_{study_dir.name}.md"
    artifact.write_text(
        "# A3 — HỒ SƠ ĐẠO ĐỨC\nNội dung đầy đủ, không placeholder.\nCần bác sĩ kiểm chứng.\n",
        encoding="utf-8", newline="\n",
    )
    return artifact


def build_wiring_checks() -> List[WiringCheck]:
    """Mỗi check patch evaluate_study của ĐÚNG module mà approve_gate.py phải
    gọi, ép nó trả BLOCKED — nếu approve_gate.py vẫn ghi ledger (không từ
    chối), nghĩa là dây nối đã đứt (đúng lỗ hổng 9.1 nếu tái diễn)."""
    checks: List[WiringCheck] = []

    checks.append(WiringCheck(
        code="WIRING-G8-BLOCK-NOT-ENFORCED",
        gate="G8 (bình duyệt độc lập)",
        history=(
            "Trước bản vá 2026-08-24 (Sprint 9, task 9.1): approve_gate.py "
            "hoàn toàn KHÔNG import/gọi g8_quality_gate — ai giữ khóa vai trò "
            "PHAN_BIEN ký được 'đã bình duyệt độc lập' mà không cần bản nhận "
            "xét thật, kể cả tự duyệt cho chính đề tài mình đứng tên G4."
        ),
        study="CANARY-WIRING-NC-G8",
        seed=_wiring_seed_g8,
        cli_args=lambda artifact: [
            "--study", artifact.parent.name, "--gate", "G8", "--artifact", str(artifact),
            "--reviewer-role", "PHAN_BIEN", "--reviewer-ref", "REV-WIRING",
        ],
        patch_target="approve_gate.G8Q.evaluate_study",
        patch_report={"status": "BLOCKED", "automatic_criteria": [
            {"id": "G8-AUTO-99", "label": "giả lập canary", "status": "BLOCK", "evidence": "wiring canary"},
        ]},
        cham_cong="approve_gate.G8Q.evaluate_study",
        bat_buoc_goi=True,
    ))

    checks.append(WiringCheck(
        code="WIRING-G4-BLOCK-NOT-ENFORCED",
        gate="G4 (khóa SAP)",
        history=(
            "Trước bản vá 2026-08-24: G4Q (12 tiêu chí, gồm đối chiếu SAP đã "
            "ký với G3_checkpoint HIỆN TẠI) chỉ chạy SAU khi đã ghi ledger — "
            "thuần advisory, không chặn được SAP đã trôi khỏi G3 thật."
        ),
        study="CANARY-WIRING-NC-G4",
        seed=_wiring_seed_g4,
        cli_args=lambda artifact: [
            "--study", artifact.parent.name, "--gate", "G4", "--artifact", str(artifact),
            "--reviewer-role", "PI", "--reviewer-ref", "PI-WIRING",
        ],
        patch_target="approve_gate.G4Q.evaluate_study",
        patch_report={"status": "BLOCKED", "automatic_criteria": [
            {"id": "G4-AUTO-99", "label": "giả lập canary", "status": "BLOCK", "evidence": "wiring canary"},
        ]},
        cham_cong="approve_gate.G4Q.evaluate_study",
        bat_buoc_goi=True,
    ))

    checks.append(WiringCheck(
        code="WIRING-G2-BLOCK-NOT-ENFORCED",
        gate="G2 (đạo đức/đăng ký)",
        history=(
            "Trước bản vá 2026-08-24: 24 mục WHO TRDS v1.3.1 (gồm mục "
            "13/14/19/20) chỉ chạy SAU khi đã ghi ledger — hồ sơ IRB thiếu "
            "dữ kiện khoa học vẫn ký sạch."
        ),
        study="CANARY-WIRING-NC-G2",
        seed=_wiring_seed_g2,
        cli_args=lambda artifact: [
            "--study", artifact.parent.name, "--gate", "G2", "--artifact", str(artifact),
            "--reviewer-role", "IRB", "--reviewer-ref", "IRB-WIRING",
            "--g2-approval-number", "IRB-CANARY-001",
            "--g2-approval-date", "2026-08-01",
            "--g2-valid-until", "2027-08-01",
            "--g2-protocol-version", "v1.0",
            "--g2-icf-version", "v1.0",
            "--g2-ethics-decision", "APPROVED",
            "--g2-recruitment-mode", "NOT_APPLICABLE",
            "--g2-registration-status", "NOT_REQUIRED",
        ],
        patch_target="approve_gate.G2Q.evaluate_study",
        patch_report={"status": "BLOCKED", "automatic_criteria": [
            {"id": "G2-AUTO-99", "label": "giả lập canary", "status": "BLOCK", "evidence": "wiring canary"},
        ]},
        cham_cong="approve_gate.G2Q.evaluate_study",
        bat_buoc_goi=True,
    ))

    checks.append(WiringCheck(
        code="WIRING-ORDER-LOCK-NOT-ENFORCED",
        gate="Chốt thứ tự khâu G0→G10 (ký G4 khi G2 chưa khoá)",
        history=(
            "Trước 29/11/2026 thứ tự khâu chỉ là khuyến nghị in ra (buoc_dang_mo): approve_gate ký được G4 khi G2 "
            "chưa ký hay G0 đã trôi về DRAFT — trái chỉ thị bác sĩ «chưa hoàn thiện thì quay lại sửa, đạt chuẩn mới "
            "khoá và chuyển bước»."
        ),
        study="CANARY-WIRING-NC-THU-TU",
        seed=_wiring_seed_g4,
        cli_args=lambda artifact: [
            "--study", artifact.parent.name, "--gate", "G4", "--artifact", str(artifact),
            "--reviewer-role", "PI", "--reviewer-ref", "PI-WIRING",
        ],
        patch_target=_DICH_CHOT_THU_TU,
        patch_report=[{"gate": "G2", "muc": "READY", "status": "READY", "da_khoa": False,
                       "ly_do": "giả lập canary — G2 chưa ký"}],
        cham_cong=_CHAM_G4,
        bat_buoc_goi=True,
    ))

    checks.append(WiringCheck(
        code="WIRING-THREE-AXIS-NOT-ENFORCED",
        gate="Chốt ba trục trước khi chuyển bước (khoa học · đạo đức & nguyên tắc · chất lượng)",
        history=(
            "Trước 01/12/2026 nguyên tắc riêng của cổng, sổ khoá, CAPA mở, vết kiểm toán hỏng chỉ được trinh-ky BÁO — "
            "approve_gate vẫn ký được; trái chỉ thị bác sĩ «không cho phép bất kỳ nghiên cứu nào chuyển sang bước "
            "tiếp theo cho đến khi bước hiện tại đáp ứng đầy đủ các tiêu chuẩn khoa học, đạo đức và chất lượng»."
        ),
        study="CANARY-WIRING-NC-BA-TRUC",
        seed=_wiring_seed_g4,
        cli_args=lambda artifact: [
            "--study", artifact.parent.name, "--gate", "G4", "--artifact", str(artifact),
            "--reviewer-role", "PI", "--reviewer-ref", "PI-WIRING",
        ],
        patch_target=_DICH_CHOT_BA_TRUC,
        patch_report={**_BA_TRUC_DAT, "trang_thai": "CHUA_DUOC_TRINH", "cho_ky": False,
                      "theo_truc": {"khoa_hoc": [], "nguyen_tac": ["nguyên tắc NTC-G4-1 đang ĐỎ: giả lập canary"],
                                    "chat_luong": []}},
        cham_cong=_CHAM_G4,
        bat_buoc_goi=True,
    ))

    checks.append(WiringCheck(
        code="WIRING-BO-MAY-NOT-ENFORCED",
        gate="Chốt toàn vẹn bộ máy trước khi ghi sổ cái (mã = HEAD = origin ở vùng khoá, sync_safety không 🔴)",
        history=(
            "Trước 21/12/2026 (P0, phát hiện F3 của đánh giá khoá cổng 21/12): approve_gate ký ghi sổ cái thật bằng "
            "bất kỳ mã nào đang nằm trên đĩa — OneDrive từng để mã 05–17/12 trên đĩa khi HEAD là 20/12; ký lúc đó thì "
            "bộ chấm cổng và chữ ký chạy bằng luật cũ."
        ),
        study="CANARY-WIRING-NC-BO-MAY",
        seed=_wiring_seed_g4,
        cli_args=lambda artifact: [
            "--study", artifact.parent.name, "--gate", "G4", "--artifact", str(artifact),
            "--reviewer-role", "PI", "--reviewer-ref", "PI-WIRING",
        ],
        patch_target=_DICH_CHOT_BO_MAY,
        patch_report={**_BO_MAY_TOAN_VEN, "cho_ghi": False,
                      "ly_do": ["giả lập canary — mã đang chạy lệch origin ở vùng khoá"]},
        cham_cong=_CHAM_G4,
        bat_buoc_goi=True,
    ))

    return checks


def _chot_dung_sau(chk: WiringCheck) -> List[str]:
    """Các đích approve_gate chỉ chạm tới khi ĐÃ QUA chốt của `chk`: chốt chung đứng sau nó trong `_CHUOI_CHOT`, rồi bộ
    chấm cổng. Dây nối của chính bộ chấm ⇒ rỗng (sau bộ chấm chỉ còn ghi ledger — đã kiểm bằng ledger_has_record)."""
    if chk.patch_target not in _CHUOI_CHOT:
        return []
    sau = list(_CHUOI_CHOT[_CHUOI_CHOT.index(chk.patch_target) + 1:])
    if chk.cham_cong and chk.cham_cong not in sau:
        sau.append(chk.cham_cong)
    return sau


def run_wiring_canary() -> Dict[str, Any]:
    results: List[Dict[str, Any]] = []
    checks = build_wiring_checks()
    exports_dir = REPO_ROOT / "exports"
    _don_canary_sot(exports_dir, [chk.study for chk in checks])
    hau_to = _hau_to_luot_wiring()
    for chk in checks:
        # Tên riêng của lượt này (xem khối chú thích đầu phần wiring): không tái tạo đường dẫn vừa xoá trong OneDrive.
        study = f"{chk.study}-{hau_to}"
        study_dir = exports_dir / study
        # exist_ok=False: tên riêng chưa từng có; có rồi là thư mục của người khác — báo lỗi, không ghi đè/không xoá.
        study_dir.mkdir(parents=True)
        try:
            artifact = chk.seed(study_dir)
            argv = ["approve_gate.py", *chk.cli_args(artifact)]
            _orig_argv = sys.argv
            sys.argv = argv
            try:
                with contextlib.ExitStack() as stack:
                    # Tiền đề «đạt» cho mọi chốt chung khác chốt cần kiểm (bộ máy toàn vẹn · khâu trước đã khoá · đủ
                    # ba trục); bộ chấm cổng đứng sau chuỗi được gắn mock theo dõi (wraps) khi nó không phải đích.
                    moc: Dict[str, Any] = {}
                    for dich in (*_CHUOI_CHOT, chk.cham_cong):
                        if dich == chk.patch_target or dich in moc:
                            continue
                        if dich in _TIEN_DE_DAT:
                            moc[dich] = stack.enter_context(_mock.patch(dich, return_value=_TIEN_DE_DAT[dich]()))
                        else:
                            moc[dich] = stack.enter_context(_mock.patch(dich, wraps=_pkgutil.resolve_name(dich)))
                    m = stack.enter_context(_mock.patch(chk.patch_target, return_value=chk.patch_report))
                    rc = AG.main()
                    da_goi = m.called
                    chot_sau_da_goi = [d for d in _chot_dung_sau(chk) if moc[d].called]
            finally:
                sys.argv = _orig_argv
            ledger_path = study_dir / "approval_ledger.json"
            ledger_has_record = False
            if ledger_path.exists():
                try:
                    records = _json.loads(ledger_path.read_text(encoding="utf-8"))
                    ledger_has_record = bool(records)
                except (OSError, ValueError):
                    ledger_has_record = False
            # Kỳ vọng: report BLOCKED ⇒ approve_gate PHẢI từ chối (rc != 0 và
            # KHÔNG ghi ledger). Nếu ledger CÓ bản ghi dù patch trả BLOCKED,
            # dây nối đã đứt (patch không bao giờ được gọi tới).
            # Từ chối ĐÚNG chốt: hàm của chốt được gọi (không bị chốt đứng trước chặn mất) VÀ không chốt nào đứng sau
            # được chạm tới (kết quả chốt không bị bỏ qua). Xem khối chú thích đầu phần wiring.
            caught = ((rc != 0) and (not ledger_has_record) and (da_goi or not chk.bat_buoc_goi)
                      and not chot_sau_da_goi)
            results.append({
                "code": chk.code, "gate": chk.gate, "history": chk.history, "study": study,
                "returncode": rc, "ledger_has_record": ledger_has_record, "patch_called": da_goi,
                "chot_sau_da_goi": chot_sau_da_goi, "caught": caught,
            })
        finally:
            _shutil.rmtree(study_dir, ignore_errors=True)

    all_caught = all(r["caught"] for r in results)
    return {"wiring_results": results, "wiring_exit_code": 0 if all_caught else 1}


def _print_wiring_report(result: Mapping[str, Any]) -> None:
    print()
    print("③ Wiring canary — dây nối vào approve_gate.py THẬT (không chỉ logic nội bộ):")
    for r in result["wiring_results"]:
        mark = "✅ BẮT ĐƯỢC" if r["caught"] else "❌ DÂY NỐI ĐỨT"
        print(f"   [{mark}] {r['code']} — {r['gate']} — rc={r['returncode']}, "
              f"ledger_has_record={r['ledger_has_record']}, chốt được gọi={r.get('patch_called')}")
        if r.get("chot_sau_da_goi"):
            print(f"        Kết quả chốt bị bỏ qua — approve_gate đi tiếp tới: {', '.join(r['chot_sau_da_goi'])}")
        print(f"        Lý do lịch sử: {r['history']}")
    n_total = len(result["wiring_results"])
    n_caught = sum(1 for r in result["wiring_results"] if r["caught"])
    print(f"   Tổng kết wiring: {n_caught}/{n_total} cổng có dây nối còn nguyên.")


def main() -> int:
    result = run_canary()
    _print_report(result)
    wiring = run_wiring_canary()
    _print_wiring_report(wiring)
    print("=" * 78)
    return result["exit_code"] or wiring["wiring_exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
