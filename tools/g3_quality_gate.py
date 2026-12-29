#!/usr/bin/env python3
"""Hợp đồng chất lượng G3: cỡ mẫu, lực thống kê và NGUỒN của từng giả định.

Vì sao module này tồn tại
─────────────────────────
`run_g3_auto.py` đã có lớp CÔNG THỨC rất chín (đã qua nhiều vòng audit: hệ số 4
của Schoenfeld, hiệu chỉnh liên tục Fleiss, NI một phía, FPC + design effect
cụm). Nhưng lớp guardrail của nó (`guardrail_check`) chỉ soi VĂN BẢN do chính
`generate_artifact()` vừa sinh ra, nên phần lớn luật là TỰ ĐÚNG: R3/R4/R5/R6/R7
kiểm sự hiện diện của những câu in cứng trong template (chữ "DRAFT", tiêu đề
"PHÂN TÍCH ĐỘ NHẠY", ba nhãn "[CẦN BÁC SĨ]", dòng disclaimer) nên không bao giờ
fail được; R1 còn là mã chết vì artifact không bao giờ in PMID thật.

Hệ quả thực tế: "G3 ✅ PASS" hôm nay chỉ có nghĩa "hàm sinh artifact đã chạy
xong", KHÔNG có nghĩa "cỡ mẫu này đáng tin". Một đề tài có thể đi qua G3 với:

- effect size lấy tự động từ abstract, KHÔNG kèm PMID/DOI nào (luật nền của
  doctrine là "KHÔNG bịa effect size — phải từ pilot/y văn có nguồn hoặc MCID",
  nhưng không có chỗ nào chứa nguồn để mà kiểm);
- một OR của y văn bị dùng làm "tỷ lệ hiện mắc" cho nghiên cứu cắt ngang;
- AUC mặc định 0.75 do hệ tự đặt cho nhánh chẩn đoán;
- N do chủ nhiệm chốt THẤP HƠN N tối thiểu (tự khai thiếu lực) vẫn exit 0;
- thiết kế mà G1 đánh dấu `ambiguous=True` (chưa ai chốt) vẫn cho ra N,
  rồi N đó bị G4 KHÓA vào SAP Lock Certificate.

Module này là lớp BỔ SUNG (không thay) hợp đồng dừng của `gate_contract`: nó
kiểm CON SỐ và NGUỒN thay vì kiểm chữ, và tách rời hai sự kiện khác nhau:

1. Máy đã tính được một cỡ mẫu.
2. Người có thẩm quyền (thống kê viên / chủ nhiệm đề tài) đã xác nhận rằng
   TỪNG GIẢ ĐỊNH đưa vào phép tính là có thật và phù hợp.

Chỉ sự kiện thứ hai mới nhận ``PASS_G3_CONFIRMED``.

Giới hạn đã biết (ghi rõ để không ai đọc nhầm)
─────────────────────────────────────────────
G3 KHÔNG phải cổng ký: `gate_contract._GATE_REQUIRED_STAKEHOLDERS` không khai
stakeholder cho G3, nên `approve_gate.py` không ký G3 được và một chữ ký (nếu
có) cũng KHÔNG chứng minh được người ký là thống kê viên. Vì vậy tầng xác nhận
người thật ở đây đi qua `study_meta.json` (giống G1), và `PASS_G3_CONFIRMED`
chỉ có nghĩa "đã có người khai nhận vai trò và xác nhận từng giả định", KHÔNG
phải một bảo đảm mật mã.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

import cong_song as CS
import gate_contract as GC
import pipeline_freshness as PF
import placeholder_contract as PC
import skill_standards as S

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

STATUS_BLOCKED = "BLOCKED"
STATUS_DRAFT_PARAMS = "DRAFT_NEEDS_HUMAN_PARAMETERS"
STATUS_DRAFT_REVIEW = "DRAFT_READY_NEEDS_STATISTICIAN_REVIEW"
STATUS_CONFIRMED = "PASS_G3_CONFIRMED"

QUALITY_CONTRACT_VERSION = "G3-2026.1"

# Ba thiết kế KHÔNG dùng công thức power/effect size truyền thống — n_adjusted=0
# là CÓ CHỦ ĐÍCH (giá trị thật nằm ở confirmed_n, tính bằng RIS/TSA, pmsampsize
# hoặc bão hòa dữ liệu). Phải khớp `run_g3_auto.N_NOT_APPLICABLE_DESIGNS`;
# tests/test_g3_quality_gate.py có kiểm hồi quy chống lệch hai bản.
N_NOT_APPLICABLE_DESIGNS = frozenset({"sr_ma", "prediction", "qualitative"})

# Thiết kế KHÔNG chia hai nhóm — với chúng `n_per_group == n_total` là ĐÚNG,
# nên không được báo lỗi "n_per_group × 2 ≠ n_total".
ONE_GROUP_DESIGNS = frozenset(
    {"cross_sectional", "diagnostic", "prediction", "qualitative", "sr_ma"}
)

CANONICAL_DESIGNS = frozenset(
    {
        "rct",
        "cohort",
        "case_control",
        "cross_sectional",
        "diagnostic",
        "prediction",
        "qualitative",
        "sr_ma",
    }
)

# Loại effect size HỢP LỆ theo thiết kế. Bảng này đóng đúng hai lỗ hổng đã xác
# nhận bằng cách đọc `run_g3_auto.main()`:
#   - `cross_sectional` dùng `effect_val` TRỰC TIẾP làm tỷ lệ hiện mắc p, nên
#     một OR = 0.75 của y văn biến thành "tỷ lệ hiện mắc 75%" mà không cảnh báo;
#   - `diagnostic` thay MỌI effect_type khác AUC bằng hằng 0.75 không nguồn.
# Với hai thiết kế đó, con số đưa vào công thức phải là THAM SỐ RIÊNG có nguồn
# (prevalence / AUC), không phải thước đo liên hệ mượn tạm.
EFFECT_TYPES_BY_DESIGN: Mapping[str, frozenset[str]] = {
    "rct": frozenset({"HR", "OR", "RR", "ARR%", "MD"}),
    "cohort": frozenset({"HR", "OR", "RR", "ARR%", "MD"}),
    # (NI_PROPORTION / «p_test» cũ hợp lệ cho rct/cohort CHỈ khi hypothesis_type là NI/equivalence — xem G3-AUTO-03.)
    "case_control": frozenset({"OR", "RR", "ARR%"}),
    # 23/11/2026: PLS_PATH = |β_min| của PLS-SEM (Kock & Hadaya 2018, phương pháp căn bậc hai nghịch đảo)
    "cross_sectional": frozenset({"PREVALENCE", "PLS_PATH"}),
    "diagnostic": frozenset({"AUC"}),
    "prediction": frozenset(),
    "qualitative": frozenset(),
    "sr_ma": frozenset(),
}

# VÁ 04/10/2026 (soát từng cổng, G3-07): loại hiệu quả của non-inferiority/equivalence hai tỷ lệ (p_test là tỷ lệ
# kết cục nhóm thử nghiệm). «p_test» là tên cũ của bộ sinh — vẫn nhận để checkpoint cũ không kẹt.
NI_EFFECT_TYPES = frozenset({"NI_PROPORTION", "p_test"})
#: 16/12/2026 — biến thể G1 có cỡ mẫu THEO ĐỊNH NGHĨA THIẾT KẾ (không lực, không độ chính xác): báo cáo ca = đúng 1
#: người bệnh (CARE 2013, PMID 24228906). Đã áp (khớp bộ tính) ⇒ G3 không đòi nguồn/ghim tham số của công thức mã chuỗi.
BIEN_THE_N_THEO_DINH_NGHIA = frozenset({"case_report"})
NI_HYPOTHESES = frozenset({"non_inferiority", "equivalence"})

# Thước đo LIÊN HỆ (association) — không bao giờ là một tỷ lệ/xác suất tuyệt đối.
ASSOCIATION_EFFECT_TYPES = frozenset({"HR", "OR", "RR"})

ALPHA_CONVENTIONAL_MAX = 0.05
POWER_CONVENTIONAL_MIN = 0.80
POWER_PIVOTAL_RECOMMENDED = 0.90

_PLACEHOLDER_MARKERS = ("[CẦN", "[REQUIRE_HUMAN", "CHƯA XÁC NHẬN", "<CẦN")

# Định dạng nguồn được chấp nhận cho một giả định: PMID, DOI, mã đăng ký, hoặc
# tuyên bố MCID/pilot do chủ nhiệm ấn định. Cố ý KHÔNG chấp nhận văn bản trống
# hoặc chuỗi chỉ chứa nhãn [CẦN…] — doctrine `tham-dinh-dau-ra` R1b coi việc dán
# nhãn tràn lan là lách nhãn, không phải bằng chứng.
_PMID_RE = re.compile(r"\bPMID[:\s]*([0-9]{1,9})\b", re.IGNORECASE)
_DOI_RE = re.compile(r"\b10\.\d{4,9}/\S+", re.IGNORECASE)
_MCID_RE = re.compile(r"\b(MCID|MID|ngưỡng lâm sàng tối thiểu)\b", re.IGNORECASE)
_PILOT_RE = re.compile(r"\b(pilot|nghiên cứu thử|tiền khả thi)\b", re.IGNORECASE)
_PHU_DINH_NGUON_RE = re.compile(r"\b(chưa có|không có|không áp dụng|chưa áp dụng|chưa tìm|không tìm|n/a)\b",
                                re.IGNORECASE)

STANDARDS_BASIS: Sequence[Mapping[str, str]] = (
    {
        "standard": "DELTA2 guidance (Cook JA và cs., 2018)",
        "scope": (
            "Chọn và BIỆN MINH target difference; 8 mục bắt buộc khi báo cáo "
            "phép tính cỡ mẫu của thử nghiệm ngẫu nhiên"
        ),
        "pmid": "30560792",
        "doi": "10.1136/bmj.k3750",
    },
    {
        "standard": "DELTA2 — báo cáo HTA đầy đủ (2019)",
        "scope": (
            "Target difference phải khớp estimand chính; nêu rõ nếu dùng cách "
            "xác định cỡ mẫu không theo power quy ước"
        ),
        "pmid": "31661431",
        "doi": "10.3310/hta23600",
    },
    {
        "standard": "ICH E9 §3.5 (Statistical Principles for Clinical Trials)",
        "scope": (
            "Đề cương phải ghi phương pháp tính cỡ mẫu, mọi đại lượng đầu vào, "
            "CƠ SỞ của từng ước lượng và một phân tích độ nhạy của cỡ mẫu"
        ),
        "url": "https://database.ich.org/sites/default/files/E9_Guideline.pdf",
    },
    {
        "standard": "ICH E9(R1) §A.4 (Addendum on Estimands)",
        "scope": (
            "Cỡ mẫu phải xuất phát từ mô tả chính xác treatment effect quan tâm; "
            "cẩn trọng khi mượn effect size từ nghiên cứu báo cáo theo estimand khác"
        ),
        "url": (
            "https://database.ich.org/sites/default/files/"
            "E9-R1_Step4_Guideline_2019_1203.pdf"
        ),
    },
    {
        "standard": "CONSORT 2025 — mục 16a/16b",
        "scope": (
            "Nêu cỡ mẫu được xác định thế nào KÈM TẤT CẢ giả định chống đỡ phép "
            "tính; nêu phần mềm; nêu phân tích giữa kỳ và quy tắc dừng"
        ),
        "doi": "10.1136/bmj-2024-081123",
    },
    {
        "standard": "SPIRIT 2025 — mục 19",
        "scope": (
            "Đề cương phải nêu cỡ mẫu và mọi giả định; cỡ mẫu phải nhất quán với "
            "kết cục chính và với bản ghi ở cơ quan đăng ký nghiên cứu"
        ),
        "doi": "10.1136/bmj-2024-081477",
    },
    {
        "standard": "Riley RD và cs., BMJ 2020 — cỡ mẫu mô hình tiên lượng",
        "scope": (
            "Cỡ mẫu phát triển mô hình tính theo shrinkage/R² đích, KHÔNG dùng "
            "quy tắc ngón tay EPV"
        ),
        "pmid": "32188600",
        "doi": "10.1136/bmj.m441",
    },
    {
        "standard": "Riley RD, 2019 — đính chính Part II",
        "scope": "Erratum bắt buộc đọc kèm công thức Part II (nhị phân/time-to-event)",
        "pmid": "31793031",
        "doi": "10.1002/sim.8409",
    },
    {
        "standard": "van Smeden M và cs., 2016",
        "scope": (
            "Bằng chứng ủng hộ ngưỡng EPV cho hồi quy logistic là YẾU — không "
            "dùng EPV làm tiêu chí quyết định cỡ mẫu"
        ),
        "pmid": "27881078",
        "doi": "10.1186/s12874-016-0267-3",
    },
    {
        "standard": "Ogundimu EO và cs., 2016",
        "scope": (
            "Nguồn THẬT của ngưỡng 'EPV ≥ 20' — chỉ áp cho mô hình Cox có nhiều "
            "biến tiên đoán nhị phân tỷ lệ thấp, và phải theo dữ liệu cụ thể"
        ),
        "pmid": "26964707",
        "doi": "10.1016/j.jclinepi.2016.02.031",
    },
    {
        "standard": "TRIPOD+AI (2024) — mục 10",
        "scope": (
            "Giải trình cỡ mẫu RIÊNG cho phát triển và cho đánh giá mô hình, kèm "
            "chi tiết phép tính; thay thế hoàn toàn TRIPOD 2015"
        ),
        "pmid": "38626948",
        "doi": "10.1136/bmj-2023-078378",
    },
    {
        "standard": "Green SB, 1991",
        "scope": "Quy tắc n ≥ 104 + m cho kiểm định từng hệ số hồi quy đa biến",
        "pmid": "26776715",
        "doi": "10.1207/s15327906mbr2603_7",
    },
    {
        "standard": "STARD 2015 — mục 18",
        "scope": "Nêu cỡ mẫu DỰ KIẾN và cách xác định, cho nghiên cứu độ chính xác chẩn đoán",
        "pmid": "26511519",
        "doi": "10.1136/bmj.h5527",
    },
    {
        "standard": "STARD-AI (2025)",
        "scope": (
            "Bản MỞ RỘNG (không thay thế STARD 2015) khi test chỉ số là mô hình AI; "
            "đòi cỡ mẫu của từng tập huấn luyện/hiệu chỉnh/kiểm định"
        ),
        "pmid": "40954311",
        "doi": "10.1038/s41591-025-03953-8",
    },
    {
        "standard": "Buderer NMF, 1996",
        "scope": (
            "Cỡ mẫu độ nhạy/độ đặc hiệu quy ra TỔNG N qua tỷ lệ hiện mắc "
            "(N_Se = n_Se/prev; N_Sp = n_Sp/(1−prev); lấy max)"
        ),
        "pmid": "8870764",
        "doi": "10.1111/j.1553-2712.1996.tb03538.x",
    },
    {
        "standard": "Connor RJ, 1987",
        "scope": "Cỡ mẫu so sánh hai test GHÉP CẶP trên cùng bệnh nhân (nền tảng McNemar)",
        "pmid": "3567305",
    },
    {
        "standard": "STROBE — mục 10 (Study size)",
        "scope": (
            "Nghiên cứu quan sát phải giải thích cỡ mẫu đến từ đâu: theo công thức, "
            "hoặc do ràng buộc thực tế (và nói rõ ràng buộc đó)"
        ),
        "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC2020496/",
    },
    {
        "standard": "Hajian-Tilaki K, 2011",
        "scope": (
            "Cỡ mẫu ước lượng MỘT tỷ lệ theo sai số biên d; dùng p=0,5 khi chưa biết "
            "tỷ lệ thì phải ghi rõ lý do (phương sai lớn nhất)"
        ),
        "pmid": "24551434",
    },
    {
        "standard": "Malterud K và cs., 2016 — information power",
        "scope": "Khung quyết định cỡ mẫu định tính theo 5 chiều, thay cho công thức power",
        "pmid": "26613970",
        "doi": "10.1177/1049732315617444",
    },
    {
        "standard": "COREQ (2007) / SRQR (2014)",
        "scope": "Chuẩn báo cáo nghiên cứu định tính — khai số người tham gia và lý lẽ",
        "pmid": "17872937",
        "doi": "10.1093/intqhc/mzm042",
    },
    {
        "standard": "Wetterslev J và cs., 2017 — TSA/RIS",
        "scope": (
            "Tổng quan hệ thống không dùng công thức power theo nhóm; dùng required "
            "information size có hiệu chỉnh dị biệt (D²/I²)"
        ),
        "pmid": "28264661",
        "doi": "10.1186/s12874-017-0315-7",
    },
    {
        "standard": "FDA Guidance — Non-Inferiority Clinical Trials (11/2016)",
        "scope": (
            "Tách bạch M1 (toàn bộ hiệu quả thuốc chứng, cận dưới KTC từ dữ liệu lịch "
            "sử) và M2 (chênh lệch tối đa chấp nhận được về lâm sàng)"
        ),
        "url": "https://www.fda.gov/media/78504/download",
    },
    {
        "standard": "EMA/CHMP — Choice of the non-inferiority margin (EMEA/CPMP/EWP/2158/99)",
        "scope": (
            "Biên Δ phải biện minh trong đề cương; CẤM định nghĩa Δ như một TỶ LỆ của "
            "hiệu số thuốc chứng–giả dược, CẤM dùng effect size chuẩn hoá, CẤM nới Δ "
            "vì nghiên cứu nhỏ. (Đang có bản dự thảo thay thế EMA/301654/2025 — rà lại.)"
        ),
        "url": (
            "https://www.ema.europa.eu/en/choice-non-inferiority-margin-scientific-guideline"
        ),
    },
    {
        "standard": "CONSORT extension — non-inferiority/equivalence (Piaggio 2012)",
        "scope": "Khai khung NI/tương đương ở tiêu đề, giả thuyết, cỡ mẫu và một/hai phía",
        "pmid": "23268518",
        "doi": "10.1001/jama.2012.87802",
    },
    {
        "standard": "CONSORT extension — cluster randomised trials (2012), mục 7a",
        "scope": (
            "Nêu cách tính, SỐ CHÙM (và giả định cỡ chùm đều/không đều), cỡ chùm, ICC "
            "và độ bất định của ICC"
        ),
        "pmid": "22951546",
        "doi": "10.1136/bmj.e5661",
    },
    {
        "standard": "CONSORT extension — stepped wedge CRT (2018)",
        "scope": (
            "SW-CRT KHÔNG dùng được DE = 1+(m−1)·ICC đơn giản; phải khai đủ tham số "
            "tương quan để tái lập phép tính"
        ),
        "pmid": "30413417",
        "doi": "10.1136/bmj.k1614",
    },
    {
        "standard": "Kahan BC và cs., 2016",
        "scope": (
            "Số chùm nhỏ làm lạm phát sai lầm loại I — cần hiệu chỉnh mẫu nhỏ "
            "(Kenward-Roger/Satterthwaite hoặc sandwich hiệu chỉnh)"
        ),
        "pmid": "27600609",
        "doi": "10.1186/s13063-016-1571-2",
    },
    {
        "standard": "Eldridge SM và cs., 2006",
        "scope": (
            "Cỡ chùm không đều: cần hệ số biến thiên CV; CV < 0,23 thì ảnh hưởng "
            "không đáng kể, từ 0,23 trở lên phải hiệu chỉnh"
        ),
        "pmid": "16943232",
        "doi": "10.1093/ije/dyl129",
    },
    {
        "standard": "Singapore Statement on Research Integrity (2010)",
        "scope": "NTC-G3-1: trung thực về nguồn tham số cỡ mẫu",
        "pmid": "21390871",
        "doi": "10.1080/08989621.2011.557296",
    },
    {
        "standard": "TOP Guidelines 2025 (Transparency and Openness Promotion)",
        "scope": "NTC-G3-3: phép tính cỡ mẫu tái lập được",
        "url": "https://www.cos.io/initiatives/top-guidelines",
    },
    {
        "standard": "WMA Declaration of Helsinki 2024",
        "scope": "NTC-G3-4: không đặt gánh nặng vô ích lên người tham gia",
        "url": "https://www.wma.net/policies-post/wma-declaration-of-helsinki/",
    },
    {
        "standard": "COSMIN (Mokkink và cs., 2010) — thuật ngữ, định nghĩa đo lường",
        "scope": "NTC-G3-5: định nghĩa đo lường của biến số",
        "pmid": "20494804",
        "doi": "10.1016/j.jclinepi.2010.02.006",
    },
)

# Ngưỡng lấy từ chuẩn đã xác minh — đặt tên để không rải "số ma" trong code.
CLUSTER_SMALL_SAMPLE_THRESHOLD = 40  # Kahan 2016: dưới mức này phải hiệu chỉnh mẫu nhỏ
CLUSTER_CV_NEGLIGIBLE = 0.23  # Eldridge 2006: dưới mức này bỏ qua được
# 11/10/2026 (C1a, 50 bàn khám): «thiếu CV cỡ chùm» chỉ giải được bằng SỐ LIỆU ĐỜI THỰC (số lượt khám từng bàn
# trong HIS) hoặc lời khẳng định của PI rằng các chùm đều — agent không được bịa CV hay tự khẳng định. Khi đó là vấn
# đề DUY NHẤT của G3-AUTO-12 thì bằng chứng mở đầu «CHỜ NGƯỜI (…)» để bảng trách nhiệm hội đồng xếp «chờ người» (cơ
# chế 10/10, như G1-AUTO-07); trạng thái tiêu chí KHÔNG đổi — vẫn REVIEW.
VAN_DE_CUM_CHO_SO_LIEU = "cỡ chùm không khẳng định là đều nhưng thiếu hệ số biến thiên CV"
CHO_NGUOI_SO_LIEU_CUM = "CHỜ NGƯỜI (PI — số liệu cỡ chùm từ HIS): "
DESIGN_EFFECT_TOLERANCE = 0.01  # dung sai khi đối chiếu DE tự khai với DE tính lại
CLUSTER_COUNT_TOLERANCE = 1  # lệch ±1 chùm giữa hai số cùng làm tròn lên (khai tay / suy từ N / suy từ N kế hoạch)

# Ba kiểu biện minh biên Δ mà EMA nói rõ là KHÔNG phù hợp. Đây là kiểm VĂN BẢN
# trên chính lời biện minh do bác sĩ viết, không phải kiểm artifact do máy sinh.
_EMA_FORBIDDEN_MARGIN_PATTERNS = (
    (
        re.compile(
            r"(tỷ lệ|phần trăm|proportion|%)\s*(của|of)?\s*(hiệu số|difference|hiệu quả)",
            re.IGNORECASE,
        ),
        "định nghĩa Δ như một TỶ LỆ của hiệu số thuốc chứng–giả dược",
    ),
    (
        re.compile(r"(effect size|cohen'?s d|độ lệch chuẩn chuẩn hoá|standardi[sz]ed)", re.IGNORECASE),
        "dùng effect size chuẩn hoá để biện minh Δ",
    ),
    (
        re.compile(r"(nghiên cứu nhỏ|cỡ mẫu nhỏ|small study|hạn chế nguồn lực)", re.IGNORECASE),
        "nới Δ vì nghiên cứu nhỏ / thiếu nguồn lực",
    ),
)

_NI_FRAMEWORKS = frozenset({"FDA", "EMA", "OTHER"})

# Ngôn ngữ KIỂM ĐỊNH POWER không được xuất hiện trong khối cỡ mẫu của một đề tài
# định tính. Cố ý KHÔNG bắt chữ "Effect size" chung chung: tiêu đề bảng độ nhạy
# do template in cứng cho MỌI thiết kế ("Power × Effect size → N tổng"), bắt ở đó
# là bắt lỗi template chứ không phải lỗi của nhà nghiên cứu.
_POWER_LANGUAGE = re.compile(r"(lực thống kê|power\s*=|1\s*[-−]\s*β|α\s*=)", re.IGNORECASE)


def _protocol_block(artifact_text: str) -> str:
    """Khối "PHẦN 4 — KHỐI CỠ MẪU" — đoạn bác sĩ thật sự dán vào đề cương."""
    start = artifact_text.find("PHẦN 4")
    if start < 0:
        return ""
    block = artifact_text[start:]
    end = block.find("## PHẦN 5")
    return block[:end] if end > 0 else block


# ════════════════════════════════════════════════════════════════════════════
# Tiện ích nhỏ
# ════════════════════════════════════════════════════════════════════════════


def _criterion(
    criterion_id: str,
    label: str,
    status: str,
    evidence: str,
    action: str = "",
) -> dict[str, str]:
    """Một dòng tiêu chí — cùng hình dạng với g1/g2_quality_gate."""
    return {
        "id": criterion_id,
        "label": label,
        "status": status,
        "evidence": evidence,
        "action": action,
    }


def _read_json(path: Path) -> dict[str, Any]:
    """Đọc JSON, trả dict rỗng khi thiếu/hỏng (không ném lỗi lên cổng)."""
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _co_chu(value: Any) -> bool:
    """Ô có CHỮ và không còn nhãn [CẦN…]. Dùng khi một giá trị đã ghi phải đem SO với chỗ khác: chữ gì cũng phải so."""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        text = PC.chu_sach(value).strip()
        if not text:
            return False
        upper = text.upper()
        return not any(marker in upper for marker in _PLACEHOLDER_MARKERS)
    if isinstance(value, Mapping):
        return any(_co_chu(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_co_chu(v) for v in value)
    return True


def _present(value: Any) -> bool:
    """Ô đã ĐIỀN nội dung thật.

    VÁ 29/12/2026: ô nguồn ghi «chưa có nguồn», «chưa có thông tin» từng được tính là có nguồn, nên G3-AUTO-08 báo mọi
    tham số đều có nguồn. Nay câu chỉ khai là chưa có, và mọi dấu hiệu ô trống của hợp đồng chung («TBD», «___», «-»),
    đều là chưa điền. Chỗ nào SO bản ghim với bản tính thì dùng `_co_chu`: ở đó coi là trống nghĩa là bỏ qua phép so."""
    if isinstance(value, Mapping):
        return any(_present(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_present(v) for v in value)
    if isinstance(value, str):
        return _co_chu(value) and PC.co_noi_dung_that(value) and not PC.chi_khai_thieu(value)
    return _co_chu(value)


def _g3_meta(meta: Mapping[str, Any]) -> Mapping[str, Any]:
    """Khối `gate_params.G3` của study_meta.json (nơi bác sĩ ghim xác nhận)."""
    params = meta.get("gate_params")
    if not isinstance(params, Mapping):
        return {}
    value = params.get("G3")
    return value if isinstance(value, Mapping) else {}


def _g1_meta(meta: Mapping[str, Any]) -> Mapping[str, Any]:
    params = meta.get("gate_params")
    if not isinstance(params, Mapping):
        return {}
    value = params.get("G1")
    return value if isinstance(value, Mapping) else {}


def _as_float(value: Any) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def source_kind(value: Any) -> Optional[str]:
    """Phân loại một khai báo nguồn: PMID / DOI / MCID / PILOT, hoặc None.

    Cố ý KHẮT KHE: một chuỗi chỉ chứa "[CẦN PMID/DOI]" KHÔNG phải nguồn — đó
    chính là mẫu "lách nhãn" mà rubric R1b của `tham-dinh-dau-ra` cấm.
    """
    if not _present(value):
        return None
    text = str(value)
    # VÁ 04/10/2026 (soát từng cổng, G3-07): «chưa có pilot», «không có MCID», «không áp dụng» từng được nhận là nguồn
    # loại PILOT/MCID chỉ vì chứa từ khoá. Câu phủ định KHÔNG phải nguồn.
    if _PHU_DINH_NGUON_RE.search(unicodedata.normalize("NFC", text)) and not (_PMID_RE.search(text) or
                                                                               _DOI_RE.search(text)):
        return None
    if _PMID_RE.search(text):
        return "PMID"
    if _DOI_RE.search(text):
        return "DOI"
    if _MCID_RE.search(text):
        return "MCID"
    if _PILOT_RE.search(text):
        return "PILOT"
    return None


def _valid_iso_time(value: Any) -> bool:
    """`reviewed_at` phải là ISO-8601 thật và không nằm ở tương lai."""
    text = str(value or "").strip()
    if not text:
        return False
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return False
    reference = datetime.now(tz=parsed.tzinfo) if parsed.tzinfo else datetime.now()
    return parsed <= reference


def _guardrail_ok(checkpoint: Mapping[str, Any]) -> bool:
    """G3 ghi `guardrail` là CHUỖI ("✅ PASS"), khác G1/G2 dùng dict.

    Bẫy tích hợp thật: sao chép `guardrail.get("passed")` từ g2_quality_gate
    sang đây sẽ luôn cho False. Dùng bộ đọc dùng chung của skill_standards, có
    lối lùi cho cả hai dạng.
    """
    try:
        return bool(S._guardrail_passed(dict(checkpoint)))
    except Exception:  # pragma: no cover - lưới an toàn, không để cổng chết
        raw = checkpoint.get("guardrail")
        if isinstance(raw, Mapping):
            return raw.get("passed") is True
        return "PASS" in str(raw or "").upper() and "FAIL" not in str(raw or "").upper()


# ════════════════════════════════════════════════════════════════════════════
# Đọc bảng phân tích độ nhạy trong artifact A4
# ════════════════════════════════════════════════════════════════════════════


def parse_sensitivity_table(artifact_text: str) -> dict[str, Any]:
    """Bóc bảng PHẦN 3 để kiểm NHẤT QUÁN NỘI BỘ bằng số.

    Trả về: số ô, số ô "N/A", ô cơ sở (power cơ sở × ES ×1.00) và tỷ lệ dropout
    mà TIÊU ĐỀ bảng tự khai. Dùng để bắt hai lỗi đã xác nhận bằng cách chạy
    thật: (1) tiêu đề ghi "điều chỉnh X% dropout" nhưng các ô KHÔNG áp dropout;
    (2) bảng được tính TRƯỚC khi áp FPC/cluster design effect nên lệch khỏi N
    chính ở PHẦN 2.
    """
    result: dict[str, Any] = {
        "found": False,
        "cells_total": 0,
        "cells_na": 0,
        "rows": {},
        "header_dropout_pct": None,
    }
    if not artifact_text:
        return result
    marker = artifact_text.find("PHÂN TÍCH ĐỘ NHẠY")
    if marker < 0:
        return result
    section = artifact_text[marker:]
    end = section.find("## PHẦN 4")
    if end > 0:
        section = section[:end]

    header = re.search(r"điều chỉnh\s+(\d+)%\s+dropout", section)
    if header:
        result["header_dropout_pct"] = int(header.group(1))

    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 4:
            continue
        power_match = re.fullmatch(r"(\d+)%", cells[0])
        if not power_match:
            # THÊM 2026-07-31: thiết kế MÔ TẢ dùng bảng "p × d" chứ không phải
            # "power × effect size" (cỡ mẫu theo độ chính xác không phụ thuộc
            # power). Trước đây parser chỉ nhận hàng mở đầu bằng "NN%", nên với
            # mọi đề tài mô tả nó trả found=False và G3-AUTO-09 báo "không đọc
            # được bảng" — một lỗi không bao giờ sửa được từ phía artifact.
            prev_match = re.fullmatch(r"(0?\.\d+)\s*(\(cơ sở\))?", cells[0])
            if not prev_match:
                continue
            result["found"] = True
            result["kind"] = "prevalence"
            values_p: list[Optional[int]] = []
            for cell in cells[1:4]:
                number = re.fullmatch(r"\*{0,2}(\d+)\*{0,2}\**", cell)
                if number:
                    values_p.append(int(number.group(1)))
                else:
                    values_p.append(None)
                    result["cells_na"] += 1
                result["cells_total"] += 1
            result["rows"][prev_match.group(1)] = values_p
            if prev_match.group(2):
                result["base_row_key"] = prev_match.group(1)
            continue
        result["found"] = True
        values: list[Optional[int]] = []
        for cell in cells[1:4]:
            number = re.fullmatch(r"\*{0,2}(\d+)\*{0,2}\**", cell)
            if number:
                values.append(int(number.group(1)))
            else:
                values.append(None)
                result["cells_na"] += 1
            result["cells_total"] += 1
        result["rows"][int(power_match.group(1))] = values
    return result


def sensitivity_base_cell(
    table: Mapping[str, Any], power: Optional[float]
) -> Optional[int]:
    """Ô cơ sở của bảng độ nhạy.

    Bảng "power × effect size": hàng ứng với power đang dùng, cột ES × 1.00.
    Bảng "p × d" của thiết kế mô tả: hàng được đánh dấu "(cơ sở)", cột d giữa —
    ở đó cỡ mẫu không phụ thuộc power nên không có hàng power để tra.
    """
    rows = table.get("rows") or {}
    if not rows:
        return None
    if table.get("kind") == "prevalence":
        base_key = table.get("base_row_key")
        if base_key is None or base_key not in rows:
            return None
        values = rows[base_key]
        return values[1] if len(values) > 1 else None
    key = None
    if power is not None:
        key = int(round(power * 100))
    if key not in rows:
        return None
    values = rows[key]
    return values[1] if len(values) > 1 else None


# ════════════════════════════════════════════════════════════════════════════
# Lõi đánh giá
# ════════════════════════════════════════════════════════════════════════════


# Giá trị QUYẾT ĐỊNH N trong checkpoint — xác nhận của người gắn với ĐÚNG bộ giá trị này (G3-03).
KHOA_DAU_VAN_TAY_G3 = ("design_code", "effect_val", "effect_type", "sd", "p0", "p_event", "dropout", "hypothesis_type",
                       "margin", "outcome_direction", "icc", "cluster_size", "population_n", "precision", "prevalence",
                       "alpha", "power", "n_adjusted", "confirmed_n")


def dau_van_tay_g3(checkpoint: Mapping[str, Any]) -> str:
    """Dấu 16 hex của các giá trị quyết định N đang có trong G3_checkpoint.

    VÁ 04/10/2026 (soát từng cổng, G3-03): các cờ *_confirmed từng KHÔNG gắn với giá trị — chạy lại với effect size/SD/
    giả thuyết khác vẫn PASS_G3_CONFIRMED. Nay G3-HUMAN-06 đòi gate_params.G3.dau_van_tay_chot = dấu này."""
    gia_tri = {k: checkpoint.get(k) for k in KHOA_DAU_VAN_TAY_G3}
    # 16/10/2026 (F1): CV cỡ cụm quyết định N ⇒ vào dấu — CHỈ khi được khai, để dấu đã xác nhận trước đó không đổi.
    if checkpoint.get("cluster_cv") is not None:
        gia_tri["cluster_cv"] = checkpoint.get("cluster_cv")
    return CS.dau_van_tay(gia_tri)


def _cung_gia_tri(a: Any, b: Any) -> bool:
    fa, fb = _as_float(a), _as_float(b)
    if fa is not None and fb is not None:
        return abs(fa - fb) <= 1e-9 * max(1.0, abs(fa), abs(fb))
    return str(a).strip().casefold() == str(b).strip().casefold()


def _tieu_chi_ma_tran(study: str, out_dir: Path, meta: Mapping[str, Any]) -> dict[str, str]:
    """G3-AUTO-19 — ma trận mục tiêu–biến ĐẠT; không đo được ⇒ REVIEW (không bao giờ «đạt» im lặng)."""
    nhan = "Ma trận mục tiêu → biến → câu hỏi → phân tích SAP đủ, khớp bộ biến và đúng kiểu"
    hanh_dong = (f"Dựng khung: python tools/ma_tran_muc_tieu_bien.py mau --study {study} --ghi; agent "
                 "bien-so-nghien-cuu điền biến/kiểu/câu hỏi/mục SAP cho TỪNG yếu tố mục tiêu nêu; kiểm: python "
                 f"tools/ma_tran_muc_tieu_bien.py kiem --study {study}")
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        kq = MT.kiem(Path(out_dir), study, meta=meta)
    except Exception as exc:  # noqa: BLE001 — bộ kiểm hỏng phải hiện ra
        return _criterion("G3-AUTO-19", nhan, "REVIEW", f"không chạy được bộ kiểm ma trận: {type(exc).__name__}",
                          hanh_dong)
    if kq["trang_thai"] == MT.TRANG_THAI_DAT:
        t = kq["tom_tat"]
        return _criterion("G3-AUTO-19", nhan, "PASS",
                          f"{t['so_dong']} dòng phủ {t['so_muc_tieu']} mục tiêu; {t['so_canh_bao']} cảnh báo",
                          hanh_dong)
    loi = "; ".join(x["noi_dung"] for x in kq["loi"][:4])
    mien, ly_do = MT.da_ky_truoc_moc(Path(out_dir), study, repo_root=Path(out_dir).parent.parent)
    if mien:
        return _criterion("G3-AUTO-19", nhan, "PASS",
                          f"MIỄN TRỪ ({ly_do} — luật mới không hạ cấp quyết định đã ký); VẪN THIẾU: {loi} — phải bổ "
                          "sung trước khi khoá dữ liệu G5 (G5-AUTO-12)", hanh_dong)
    return _criterion("G3-AUTO-19", nhan, "REVIEW", loi or kq["trang_thai"], hanh_dong)


#: Mốc luật của hai phép kiểm hợp lý dưới đây (bác sĩ 29/12/2026: «Sửa ba chỗ hở trước»). G2/G4/G10 đã KÝ trước mốc thì
#: không bị hạ cấp, nhưng điều lệch vẫn được nêu ra.
MOC_HOP_LY = "2026-12-30"
CONG_DA_KY = ("G2", "G4", "G10")
#: Thước đo tính trên TỶ LỆ hoặc nguy cơ — cần kết cục có/không (hoặc thời gian đến sự kiện, số đếm).
_THUOC_DO_TY_LE = frozenset({"OR", "RR", "HR", "ARR%", "NI_PROPORTION", "PREVALENCE"})
_LA_LIEN_TUC = re.compile(r"(?<!\w)(?:(?<!thời )(?<!đặc )(?<!quan )(?<!địa )điểm|thang đo|trung bình|"
                          r"định lượng|score|scale|mean)(?!\w)", re.IGNORECASE)
#: dấu hiệu điểm số đã được cắt thành có/không hoặc là loại khác ⇒ không tự coi là liên tục
_DA_CAT_NGUONG = re.compile(r"[≥≤<>]|(?<!\w)(?:đạt|có\s*/\s*không|tỷ lệ|tỉ lệ|phân loại|phân nhóm|định tính|"
                            r"nhị|cắt|ngưỡng|mức|proportion|responder|rate|shift|cut-?off|binary|dichotom\w*|"
                            r"thứ (?:tự|bậc|hạng)|ordinal|likert|đếm|count|danh định|sống còn|"
                            r"thời gian)(?!\w)", re.IGNORECASE)


def loai_ket_cuc(meta: Mapping[str, Any]) -> tuple[Optional[str], str]:
    """(mã loại kết cục chính, lời đã khai). Cùng bộ đọc với ma trận mục tiêu–biến; thêm cách ghi «điểm số»/«trung bình»
    mà bộ đó chưa nhận là liên tục. Không suy được ⇒ None, không đoán."""
    import khung_de_tai as KDT  # noqa: PLC0415
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    kc = KDT.ket_cuc_chinh(meta)
    khai = unicodedata.normalize("NFC", str((kc.get("type") if isinstance(kc, Mapping) else "") or ""))
    ma = MT.kieu_ket_cuc_g1({"gate_params": {"G1": {"primary_outcome": {"type": khai}}}})
    # mệnh đề có hai loại trở lên thì ma trận trả None vì mơ hồ — chỉ thêm khi KHÔNG có dấu hiệu loại nào khác
    if ma is None and _LA_LIEN_TUC.search(khai) and not _DA_CAT_NGUONG.search(khai):
        ma = "lien_tuc"
    elif ma is None and re.search(r"(?<!\w)định tính|có\s*/\s*không(?!\w)", khai, re.IGNORECASE) and not re.search(
            r"(?<!\w)(?:định lượng|trung bình)(?!\w)", khai, re.IGNORECASE):
        ma = "nhi_phan"
    if ma == "lien_tuc" and re.search(r"(?<!\w)(?:đạt|cắt|nhị phân|phân loại)(?!\w)", khai, re.IGNORECASE):
        ma = None  # «liên tục, cắt ngưỡng…» — hai cách dùng, để người đọc
    return ma, khai


def lech_ket_cuc_thuoc_do(meta: Mapping[str, Any], effect_type: str) -> tuple[Optional[str], str]:
    """(mã cặp lệch hoặc None, câu mô tả). Chỉ kết luận ở hai cặp chắc chắn sai nếu không có giải trình:
    kết cục LIÊN TỤC với thước đo tỷ lệ; kết cục NHỊ PHÂN hoặc thời gian đến sự kiện với hiệu trung bình (MD).

    Không bắt: số đếm với tỷ số tỷ suất, thứ bậc với OR (mô hình tỷ số chênh tỷ lệ), nhị phân với HR, thời gian đến sự
    kiện với RR/OR ở một mốc cố định — đều là cách làm có thật. AUC, PLS_PATH không thuộc phép so này."""
    ma, khai = loai_ket_cuc(meta)
    effect_type = effect_type if isinstance(effect_type, str) else ""
    if effect_type not in _THUOC_DO_TY_LE and effect_type != "MD":
        return None, ""
    if ma is None:
        return None, (f"loại kết cục «{khai[:60] or 'chưa khai'}» máy chưa đọc được nên CHƯA SO được với thước đo "
                      f"{effect_type}")
    # tỷ số trung bình nhân của biến log; số ngày nằm viện so bằng HR; thời gian trung bình hay RMST so bằng hiệu
    co_cach = {("lien_tuc", "RR"): r"\blog|trung bình nhân|geometric", ("lien_tuc", "OR"): r"\blog|trung bình nhân",
               ("lien_tuc", "HR"): r"số ngày|thời gian|\bdays?\b",
               ("thoi_gian_den_su_kien", "MD"): r"trung bình|RMST|\((?:ngày|giờ|phút|tháng)\)"}.get((ma, effect_type))
    if co_cach and re.search(co_cach, khai, re.IGNORECASE):
        return None, f"kết cục «{khai[:60]}» với {effect_type}: có cách phân tích hợp lệ, thống kê viên đọc"
    if ma == "lien_tuc" and effect_type in _THUOC_DO_TY_LE:
        return f"{ma}/{effect_type}", (f"kết cục chính là biến liên tục («{khai[:60]}») nhưng cỡ mẫu tính bằng "
                                       f"thước đo tỷ lệ {effect_type}")
    if ma in ("nhi_phan", "thoi_gian_den_su_kien") and effect_type == "MD":
        return f"{ma}/{effect_type}", f"kết cục chính là «{khai[:60]}» nhưng cỡ mẫu tính bằng hiệu hai trung bình (MD)"
    if ma == "thu_tu":
        return None, f"kết cục thứ bậc với {effect_type}: máy không kết luận, thống kê viên đọc"
    return None, f"loại kết cục ({ma}) hợp với thước đo {effect_type}"


def giai_trinh_thuoc_do(g3: Mapping[str, Any], cap: str) -> Optional[str]:
    """Lời giải trình cho ĐÚNG cặp lệch đang có: gate_params.G3.giai_trinh_thuoc_do = {"cho": "<cặp>", "ly_do": "…"}.
    Đổi kết cục hoặc thước đo ⇒ cặp đổi ⇒ lời cũ hết hiệu lực. None khi vắng, sai cặp, còn ô trống hoặc quá ngắn."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    gt = g3.get("giai_trinh_thuoc_do")
    if not isinstance(gt, Mapping) or str(gt.get("cho") or "").strip() != cap:
        return None
    return MT.ly_do_co_noi_dung(gt.get("ly_do"))


def dinh_danh_nguon(g3: Mapping[str, Any]) -> dict[str, list[str]]:
    """{«pmid:…»/«doi:…»: [khoá nguồn]} của các ô «…_source» ở tầng đầu gate_params.G3, ghi bằng chữ. PMID nằm ở ô
    khác (vd confirmed_n_method) không thuộc phép này; G10 kiểm mọi mã trong văn bản."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    ra: dict[str, list[str]] = {}
    for khoa, v in g3.items():
        if khoa.endswith("_source") and isinstance(v, str):
            for ma in sorted(DMT.dinh_danh(v)):
                ra.setdefault(ma, []).append(khoa)
    return ra


def nguon_khong_doc_duoc(g3: Mapping[str, Any]) -> list[str]:
    """Ô nguồn có dạng PMID/DOI mà bộ kiểm rút bài KHÔNG nhận ra mã (PMID dưới 6 chữ số, nguồn ghi thành danh sách hay
    bảng) ⇒ chưa ai kiểm được. Không nêu ra thì ô đó qua mà không có lời nào."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    ra = []
    for khoa, v in g3.items():
        if not khoa.endswith("_source") or v is None or isinstance(v, bool):
            continue
        chu = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)
        so = {x.lstrip("0") for x in _PMID_RE.findall(chu)}
        nhan = DMT.dinh_danh(v) if isinstance(v, str) else set()
        co = {x.split(":", 1)[1].lstrip("0") for x in nhan if x.startswith("pmid:")}
        la = re.search(r"\bPMC\s*\d|pubmed\.ncbi|\bPMID\b", chu, re.I) and not nhan
        if la or so - co or (
                not isinstance(v, str) and (so or _DOI_RE.search(chu) or re.search(r'"pmid"', chu, re.I))) or (
                isinstance(v, str) and _DOI_RE.search(chu) and not any(x.startswith("doi:") for x in nhan)):
            ra.append(f"{khoa}={chu[:60]}")
    return ra


def _nguon_da_giai_trinh(g3: Mapping[str, Any], ma: str, trang_thai: str) -> Optional[str]:
    """gate_params.G3.giai_trinh_nguon = {"<mã>": {"trang_thai": "<trạng thái>", "ly_do": "…"}} — cho mã mà nguồn tra
    không có bản ghi (DOI cấp ngoài Crossref) hoặc bài có quan ngại. Bài ĐÃ RÚT thì không có đường giải trình."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    gt = g3.get("giai_trinh_nguon")
    # người gõ «10.5281/Zenodo.1» hay «DOI:10.5281/zenodo.1» đều là một mã
    chuan = {(k if ":" in k.split("/", 1)[0] else f"doi:{k}"): v for k, v in (
        (re.sub(r"\s+", "", str(k)).lower(), v) for k, v in (gt.items() if isinstance(gt, Mapping) else []))}
    muc = chuan.get(ma)
    if trang_thai == "retracted" or not isinstance(muc, Mapping) or muc.get("trang_thai") != trang_thai:
        return None
    return MT.ly_do_co_noi_dung(muc.get("ly_do"))


def kiem_nguon_co_that(study: str, out_dir: Path, g3: Mapping[str, Any]) -> dict[str, list[str]]:
    """Đọc biên nhận kiểm rút bài theo từng mã (kiem_rut_bai_trich_dan.py) cho các nguồn của G3 — không gọi mạng.

    Trả {xau, khong_thay, chua_kiem, chua_do, giai_trinh, ma_chua_kiem}: đã rút hoặc có quan ngại; nguồn tra trả lời là
    không có bản ghi; chưa có trong biên nhận; đã tra mà nguồn không trả lời được (mạng); đã có lời giải trình đúng mã
    và đúng trạng thái; mã trần của nhóm chưa kiểm (cho chuỗi điều phối); «giu_cu»: lượt tra mới nhất không lấy được
    bản ghi nên kết quả là của lượt trước. «chua_do» không phải «đạt»."""
    import kiem_rut_bai_trich_dan as KRB  # noqa: PLC0415
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    so = KRB.doc_ket_qua(Path(out_dir), study).get("ket_qua")
    so = so if isinstance(so, Mapping) else {}
    can = dinh_danh_nguon(g3)
    # bài có cả PMID và DOI trong tài liệu tham khảo thì biên nhận chỉ ghi theo PMID — DOI đi theo kết quả đó
    cung_bai = {f"doi:{m['doi']}": f"pmid:{m['pmid']}" for m in (
        KRB.thu_thap(Path(out_dir), study) if any(ma.startswith("doi:") and ma not in so for ma in can) else [])
        if m.get("doi") and m.get("pmid")}
    ra: dict[str, list[str]] = {"xau": [], "khong_thay": [], "chua_kiem": [], "chua_do": [], "giai_trinh": [],
                                "ma_chua_kiem": [], "khoa_giai_trinh": [], "giu_cu": []}
    for ma, khoa in can.items():
        muc = so.get(ma) or so.get(cung_bai.get(ma, ""))
        tt = str(muc.get("status") or "") if isinstance(muc, Mapping) else ""
        nhan = f"{ma} ({', '.join(khoa)})"
        ly_do = _nguon_da_giai_trinh(g3, ma, tt) if tt in (*KRB.DUONG_TINH, "unresolved") else None
        if ly_do:
            ra["giai_trinh"].append(f"{nhan}: {tt}; {ly_do[:120]}")
        elif tt in (*KRB.DUONG_TINH, "unresolved"):
            gt = g3.get("giai_trinh_nguon")
            chua = f" ({MT.LY_DO_CHUA_NHAN})" if isinstance(gt, Mapping) and gt.get(ma) and tt != "retracted" else ""
            if tt in KRB.DUONG_TINH:
                ra["xau"].append(f"{nhan}: {tt}{chua}")
            else:
                ra["khong_thay"].append(nhan + chua)
            if tt != "retracted":
                ra["khoa_giai_trinh"].append(f'"{ma}": {{"trang_thai": "{tt}", "ly_do": "…"}}')
        elif not tt:
            ra["chua_kiem"].append(nhan)
            ra["ma_chua_kiem"].append(ma)
        elif tt not in KRB.CO_PHAN_QUYET:
            ra["chua_do"].append(nhan)
        elif muc.get("luot_sau"):
            ra["giu_cu"].append(f"{nhan}, kiểm {str(muc.get('kiem_luc') or '')[:10]}")
    return ra


def _mien_tru_da_ky(study: str, out_dir: Path, g3: Mapping[str, Any]) -> tuple[bool, str]:
    """Đã có G2/G4/G10 ký trước mốc ⇒ không hạ cấp. Tham số G3 được xác nhận lại SAU mốc thì chữ ký cũ không phủ nội
    dung mới ⇒ không miễn trừ."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    if str(g3.get("reviewed_at") or "")[:10] >= MOC_HOP_LY:
        return False, ""
    return MT.da_ky_truoc_moc(Path(out_dir), study, repo_root=Path(out_dir).parent.parent, cong=CONG_DA_KY,
                              moc_luat=MOC_HOP_LY)


def n_khong_chia_het(checkpoint: Mapping[str, Any], n_total: Any, n_adjusted: Any) -> list[str]:
    """N không chia hết cho số nhóm hay số người trong một bộ ghép (24/12/2026) — [] khi đạt.

    Bài bệnh–chứng ghép 1:2 từng chốt «784 người (262 ca, mỗi ca 2 chứng)» trong khi 262 × 3 = 786: bộ ghép cuối thiếu
    chứng nên không vào được phân tích có điều kiện. N do người chốt (`confirmed_n`) chỉ bị xét khi ghép bộ; hai nhóm
    chênh một người thì phân bổ vẫn làm được. Checkpoint sinh trước ngày này chưa ghi `chia_nhom` ⇒ không xét."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    chia = checkpoint.get("chia_nhom")
    if not isinstance(chia, Mapping):
        return []
    boi = CMB.boi_so(chia)
    ghep_bo = chia.get("kieu") == "bo_ghep"
    ten = "số người của một bộ ghép" if ghep_bo or chia.get("kieu") == "ca_chung" else "số nhóm"
    so = [("n_total", n_total), ("n_adjusted", n_adjusted)]
    if ghep_bo:
        so.append(("confirmed_n", _as_int(checkpoint.get("confirmed_n"))))
    return [f"{k}={v} không chia hết cho {boi} ({ten})" for k, v in so if boi > 1 and v and int(v) % boi]


def lech_ty_le_nhom_voi_g1(checkpoint: Mapping[str, Any], g1: Mapping[str, Any], design_code: str) -> list[str]:
    """N dùng tỷ lệ hai nhóm khác lời đề cương G1 (26/12/2026) — [] khi khớp hoặc G1 không nói. Bài bệnh–chứng thử chọn
    2 chứng cho mỗi ca mà N = 578 tính như hai nhóm bằng nhau, nên lực thật 78,6% thay vì 80%."""
    import co_mau_bien_the as CMB  # noqa: PLC0415
    import khung_de_tai as KDT  # noqa: PLC0415

    chia = CMB.chia_cua_checkpoint(checkpoint)
    m = KDT.so_chung_moi_ca_g1(g1) if design_code == "case_control" else None
    if m and chia.get("kieu") in ("deu", "ca_chung", "bo_ghep") and float(chia.get("so_chung") or 1) != m:
        return [f"G1 chọn {m} chứng cho mỗi ca nhưng N tính theo {float(chia.get('so_chung') or 1):g} chứng mỗi ca"]
    pb = KDT.ty_le_phan_bo_g1(g1) if design_code == "rct" else None
    if pb and (chia.get("kieu") == "lech" or chia.get("kieu") == "deu" and chia.get("so_nhom") == 2):
        w = CMB.ty_le_nhom_dau(chia) or 0.5
        if abs(pb[0] / sum(pb) - w) > 1e-3:
            return [f"G1 phân bổ can thiệp:chứng là {pb[0]}:{pb[1]} nhưng N tính với {CMB.phan_tram(w)} người thuộc "
                    "nhóm can thiệp"]
    return []


def kiem_bien_the_co_mau(meta: Mapping[str, Any], checkpoint: Mapping[str, Any], n_total: int, n_adjusted: int,
                         dropout: Optional[float], alpha: Optional[float],
                         power: Optional[float]) -> tuple[Optional[str], str, bool]:
    """(vấn đề | None, bằng chứng, N đang theo bộ tính) — biến thể thiết kế G1 có bộ tính của hệ (04/12/2026).

    Tính lại SỐNG từ study_meta (bien_the_thiet_ke.co_mau_cho_g3 — cùng hàm bộ sinh dùng) với α/lực của G3 rồi đối
    chiếu checkpoint: G1 khai biến thể có bộ tính mà checkpoint còn N của công thức mã chuỗi, N lệch bộ tính, bộ tính
    báo lỗi, hay α/lực khai ở co_mau.tham_so lệch α/lực của G3 ⇒ vấn đề. Vì sao: kịch bản trọn vòng bậc thang cho thấy
    G3 tính stepped-wedge như RCT cụm song song (N tối thiểu 1.484 thay vì 960 người phân tích được của Hussey & Hughes
    2007) — cổng không có phép nào bắt được vì nó cũng không đọc khối biến thể."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import co_mau_bien_the as CMB  # noqa: PLC0415

    cp = checkpoint.get("bien_the_co_mau")
    song = BTTK.co_mau_cho_g3(meta, luc=power, alpha=alpha)
    if song is None or (song.get("chua_do") and not song.get("loi")):
        if isinstance(cp, Mapping) and not cp.get("loi"):
            return ("checkpoint tính N theo bộ tính biến thể nhưng study_meta không còn khai biến thể có bộ tính — "
                    "chạy lại run_g3_auto", "", False)
        return None, "", False
    ma = song["ma"]
    if song.get("loi"):
        return f"bộ tính biến thể «{ma}» báo lỗi: {'; '.join(song['loi'])[:200]}", "", False
    n = int(song["n"])
    diem = song.get("don_vi") == "diem_thoi_gian"  # ITS: điểm thời gian, không bù bỏ cuộc (04/12/2026)
    if diem:
        n_adj = n
    elif isinstance(checkpoint.get("chia_nhom"), Mapping):
        # 24/12/2026: N sau dự phòng là bội của số nhóm — cùng hàm với bộ sinh G3
        n_adj = CMB.n_sau_du_phong(n, dropout, CMB.boi_so(song.get("phan_bo") or {}))
    else:  # checkpoint sinh trước 24/12/2026: đúng biểu thức của G3 lúc đó (luật mới không hạ cấp số đã chốt)
        n_adj = math.ceil(n / (1 - (dropout or 0.0)))
    # 17/12/2026 (nghiên cứu sinh thái): đơn vị phân tích là khu vực
    don_vi = "điểm thời gian" if diem else ("khu vực phân tích được" if song.get("don_vi") == "khu_vuc"
                                            else "người phân tích được")
    ts = (BTTK.khoi(meta).get("co_mau") or {}).get("tham_so") or {}
    lech = []
    luc_khai = ts.get("luc") if ma != "single_arm" else (1 - float(ts["beta"]) if _as_float(ts.get("beta")) is not None
                                                         else None)
    for ten, khai, g3v in (("alpha", ts.get("alpha"), alpha), ("lực", luc_khai, power)):
        if _as_float(khai) is not None and g3v is not None and abs(float(khai) - g3v) > 1e-6:
            lech.append(f"{ten} khai ở G1 co_mau.tham_so = {khai} ≠ G3 = {g3v}")
    if lech:
        return "; ".join(lech) + " — thống nhất một giá trị (G3 là chủ của α/lực)", "", False
    if not isinstance(cp, Mapping) or cp.get("loi"):
        return (f"G1 khai biến thể «{ma}» có bộ tính ({song['nguon']}: N tối thiểu {n} {don_vi}) nhưng "
                "checkpoint G3 còn N của công thức mã chuỗi — chạy lại run_g3_auto", "", False)
    if n_total != n or n_adjusted != n_adj:
        return (f"N checkpoint {n_total} (bù bỏ cuộc {n_adjusted}) ≠ bộ tính biến thể «{ma}» tính lại {n} (bù bỏ cuộc "
                f"{n_adj}) — chạy lại run_g3_auto", "", False)
    return None, (f"N theo bộ tính biến thể «{ma}» ({song['nguon']}) = {n} {don_vi}, "
                  + ("không bù bỏ cuộc" if diem else f"{n_adj} sau bù bỏ cuộc") + " — khớp tính lại sống"), True


def evaluate_g3_quality(
    *,
    study: str,
    checkpoint: Mapping[str, Any],
    artifact_path: Path,
    g0_checkpoint: Mapping[str, Any],
    g1_checkpoint: Mapping[str, Any],
    meta: Mapping[str, Any],
    g1_song: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    """Chấm G3 theo hai tầng: máy kiểm SỐ, rồi người thật xác nhận GIẢ ĐỊNH.

    g1_song: kết quả cong_song.trang_thai_song("G1") — G1 CHẤM SỐNG (evaluate_study truyền vào). Vắng thì dùng sự có
    mặt của G1_checkpoint như trước (đường tương thích cho nơi gọi trực tiếp)."""
    artifact_path = Path(artifact_path)
    artifact_text = PC.chu_sach(
        artifact_path.read_text(encoding="utf-8") if artifact_path.exists() else ""
    )
    g3 = _g3_meta(meta)
    g1_params = _g1_meta(meta)

    design_code = str(checkpoint.get("design_code") or "")
    design_ambiguous = bool(checkpoint.get("design_ambiguous"))
    effect_val = _as_float(checkpoint.get("effect_val"))
    effect_type = checkpoint.get("effect_type")
    effect_type = str(effect_type).strip() if effect_type else ""
    effect_quality = checkpoint.get("effect_quality")
    alpha = _as_float(checkpoint.get("alpha"))
    power = _as_float(checkpoint.get("power"))
    dropout = _as_float(checkpoint.get("dropout"))
    n_total = _as_int(checkpoint.get("n_total")) or 0
    n_per_group = _as_int(checkpoint.get("n_per_group")) or 0
    n_adjusted = _as_int(checkpoint.get("n_adjusted")) or 0
    confirmed_n = _as_int(checkpoint.get("confirmed_n"))
    hypothesis_type = str(checkpoint.get("hypothesis_type") or "superiority")
    margin = _as_float(checkpoint.get("margin"))
    formula_used = str(checkpoint.get("formula_used") or "")

    n_not_applicable = design_code in N_NOT_APPLICABLE_DESIGNS
    table = parse_sensitivity_table(artifact_text)
    # 11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): biến thể không gộp hiệu ứng ⇒ không có N (lý do của sổ biến thể,
    # CÙNG hàm bộ sinh dùng). Chỉ áp cho mã chuỗi không dùng công thức lực (sr_ma) — biến thể khác vẫn đòi N/RIS.
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import co_mau_bien_the as CMB  # noqa: PLC0415

    ly_do_kcm = BTTK.ly_do_khong_co_mau(meta) if n_not_applicable else None

    automatic: list[dict[str, str]] = []
    human: list[dict[str, str]] = []

    # ── G3-AUTO-00 — liêm chính nền ────────────────────────────────────────
    guardrail_passed = _guardrail_ok(checkpoint)
    automatic.append(
        _criterion(
            "G3-AUTO-00",
            "Guardrail liêm chính G3 sạch",
            "PASS" if guardrail_passed else "BLOCK",
            f"guardrail={checkpoint.get('guardrail')!r}",
            "Sửa lỗi liêm chính (nguồn, PII, tự claim đã duyệt) trước khi chấm chất lượng.",
        )
    )

    # ── G3-AUTO-01 — tiền đề G0/G1 ─────────────────────────────────────────
    # `resolve_design_code()` rơi về "cohort" IM LẶNG khi không có G0 lẫn G1,
    # nên `run_g3_auto.py --study X --effect-size 0.7 --effect-type HR` trên
    # thư mục trống vẫn tính N như thể là cohort rồi exit 0.
    has_g1 = bool(g1_checkpoint)
    has_g0 = bool(g0_checkpoint)
    pin_tu_choi = (g1_checkpoint.get("design") or {}).get("pin_bi_tu_choi") if isinstance(
        g1_checkpoint.get("design"), Mapping) else None
    # VÁ 04/10/2026 (soát từng cổng, G1-05 phía tiêu thụ): G1 được CHẤM SỐNG — một đề tài có G1 BỊ CHẶN (vd thiết kế
    # bác sĩ ghim bị từ chối) từng đi thẳng tới khoá SAP vì G3 chỉ cần G1_checkpoint tồn tại.
    if has_g1 and isinstance(g1_song, Mapping) and g1_song.get("nguon") in (CS.NGUON_SONG, CS.NGUON_LOI):
        muc_g1 = g1_song.get("muc")
        if pin_tu_choi or muc_g1 == "BLOCKED":
            premise_status = "BLOCK"
            ly_do_pin = f" (thiết kế ghim «{pin_tu_choi}» bị từ chối)" if pin_tu_choi else ""
            premise_evidence = f"G1 chấm sống=BLOCKED{ly_do_pin} — cỡ mẫu không được tính trên thiết kế bị chặn"
        elif muc_g1 == "PASS" and not design_ambiguous:
            premise_status, premise_evidence = "PASS", f"G1 chấm sống={g1_song.get('status')}"
        elif muc_g1 == CS.KHONG_DO_DUOC:
            premise_status = "REVIEW"
            premise_evidence = f"G1 KHÔNG ĐO ĐƯỢC ({g1_song.get('ly_do')}) — không phải «đạt»"
        else:
            premise_status = "REVIEW"
            premise_evidence = (f"G1 chấm sống={g1_song.get('status')}"
                                + ("; G1 gắn cờ design.ambiguous=true" if design_ambiguous else "")
                                + " — thiết kế chưa được PI/methodologist chốt")
    elif pin_tu_choi:
        premise_status = "BLOCK"
        premise_evidence = f"G1 đang chặn: thiết kế ghim «{pin_tu_choi}» bị từ chối"
    elif has_g1 and design_ambiguous:
        # G1 tự đánh dấu thiết kế chỉ là placeholder tạm (bác sĩ CHƯA xác nhận
        # khoảng trống thật). N tính ra đúng công thức cho mã thiết kế đó, nhưng
        # đổi thiết kế thường đổi luôn công thức — nên không được để trôi xuống
        # G4 rồi bị khóa vào SAP.
        premise_status = "REVIEW"
        premise_evidence = (
            "G1 gắn cờ design.ambiguous=true — thiết kế mới là placeholder tạm, "
            "chưa được người thật chốt"
        )
    elif has_g1:
        premise_status, premise_evidence = "PASS", "có G1_checkpoint làm nguồn thiết kế"
    elif has_g0:
        premise_status = "REVIEW"
        premise_evidence = "có G0 nhưng THIẾU G1 — thiết kế chưa qua bước chốt"
    else:
        premise_status = "BLOCK"
        premise_evidence = (
            "KHÔNG có G0 lẫn G1 — design_code là giá trị mặc định im lặng, "
            "không phải thiết kế của đề tài"
        )
    automatic.append(
        _criterion(
            "G3-AUTO-01",
            "Tiền đề G0/G1 có thật (thiết kế không do mặc định im lặng)",
            premise_status,
            premise_evidence,
            "Chạy G0/G1 trước; không tính cỡ mẫu trên thiết kế mặc định.",
        )
    )

    # ── G3-AUTO-02 — mã thiết kế canonical ─────────────────────────────────
    automatic.append(
        _criterion(
            "G3-AUTO-02",
            "Mã thiết kế thuộc từ vựng canonical",
            "PASS" if design_code in CANONICAL_DESIGNS else "BLOCK",
            f"design_code={design_code!r}",
            "Chốt lại thiết kế ở G1; công thức cỡ mẫu chọn theo thiết kế.",
        )
    )

    # ── G3-AUTO-03 — loại effect size phải TƯƠNG THÍCH thiết kế ────────────
    allowed = EFFECT_TYPES_BY_DESIGN.get(design_code, frozenset())
    if not effect_type:
        compat_status = "PASS" if (n_not_applicable or n_adjusted == 0) else "REVIEW"
        compat_evidence = "chưa có effect_type"
    elif design_code == "cross_sectional" and effect_type in ASSOCIATION_EFFECT_TYPES:
        compat_status = "BLOCK"
        compat_evidence = (
            f"design=cross_sectional nhưng effect_type={effect_type} — "
            f"{effect_type} là thước đo LIÊN HỆ, bị nhánh cắt ngang dùng thẳng "
            "làm TỶ LỆ HIỆN MẮC p (sai bản chất tham số)"
        )
    elif design_code == "diagnostic" and effect_type != "AUC":
        compat_status = "BLOCK"
        compat_evidence = (
            f"design=diagnostic nhưng effect_type={effect_type} — nhánh chẩn đoán "
            "thay mọi loại khác bằng hằng AUC=0.75 không nguồn"
        )
    elif effect_type in NI_EFFECT_TYPES:
        if design_code in {"rct", "cohort"} and hypothesis_type in NI_HYPOTHESES:
            compat_status = "PASS"
            compat_evidence = f"effect_type={effect_type} (tỷ lệ kết cục nhóm thử nghiệm) cho {hypothesis_type}"
        else:
            compat_status = "REVIEW"
            compat_evidence = (f"effect_type={effect_type} chỉ hợp lệ cho non-inferiority/equivalence trên rct/cohort "
                               f"(đang: {design_code}, {hypothesis_type})")
    elif effect_type == "PREVALENCE" and design_code in {"rct", "cohort"}:
        # 15/12/2026 (biến thể pilot_feasibility): RCT/thuần tập theo ĐỘ CHÍNH XÁC (thí điểm/khả thi — ước lượng chỉ số
        # khả thi kèm KTC) dùng tỷ lệ ước lượng làm tham số; khung so sánh hai nhóm thì tỷ lệ đơn không phải hiệu ứng
        if hypothesis_type == "descriptive_precision":
            compat_status = "PASS"
            compat_evidence = (f"effect_type=PREVALENCE (tỷ lệ ước lượng theo độ chính xác) cho {design_code} khung "
                               "descriptive_precision")
        else:
            compat_status = "REVIEW"
            compat_evidence = (f"effect_type=PREVALENCE chỉ hợp lệ cho {design_code} khi khung là "
                               f"descriptive_precision (đang: {hypothesis_type})")
    elif allowed and effect_type in allowed:
        compat_status = "PASS"
        compat_evidence = f"effect_type={effect_type} hợp lệ cho {design_code}"
    elif not allowed:
        compat_status = "PASS" if n_not_applicable else "REVIEW"
        compat_evidence = (
            f"thiết kế {design_code} không dùng effect size kiểu so sánh 2 nhóm"
        )
    else:
        compat_status = "REVIEW"
        compat_evidence = (
            f"effect_type={effect_type} không nằm trong tập hợp lệ của "
            f"{design_code} ({', '.join(sorted(allowed))})"
        )
    automatic.append(
        _criterion(
            "G3-AUTO-03",
            "Loại effect size tương thích với thiết kế và dạng kết cục",
            compat_status,
            compat_evidence,
            "Cấp tham số ĐÚNG loại (tỷ lệ hiện mắc cho cắt ngang, AUC cho chẩn đoán) kèm nguồn.",
        )
    )

    # ── G3-AUTO-04 — giá trị lõi ───────────────────────────────────────────
    if n_adjusted > 0:
        core_status = "PASS"
        core_evidence = f"n_adjusted={n_adjusted}"
    elif n_not_applicable and confirmed_n and confirmed_n > 0:
        core_status = "PASS"
        core_evidence = (
            f"thiết kế {design_code} không dùng công thức power; "
            f"N thực tế = {confirmed_n}"
        )
    elif ly_do_kcm and ly_do_kcm in formula_used:
        core_status = "PASS"
        core_evidence = f"biến thể không có cỡ mẫu: {ly_do_kcm[:160]}"
    else:
        core_status = "BLOCK"
        core_evidence = (
            f"chưa có cỡ mẫu dùng được (n_adjusted={n_adjusted}, "
            f"confirmed_n={confirmed_n})"
        )
    # 04/12/2026: biến thể thiết kế G1 có bộ tính của hệ ⇒ N phải theo bộ tính (tính lại sống, cùng hàm bộ sinh dùng)
    bt_van_de, bt_bang_chung, bien_the_ap = kiem_bien_the_co_mau(meta, checkpoint, n_total, n_adjusted, dropout,
                                                                  alpha, power)
    # 04/12/2026: biến thể đã áp (khớp tính lại sống) ⇒ số nhóm/đơn vị của N theo BỘ TÍNH, không theo mã chuỗi — ITS là
    # MỘT chuỗi đếm ĐIỂM THỜI GIAN (không bù bỏ cuộc), MR/Simon một nhóm (dùng ở G3-AUTO-08/09).
    bt_cp = checkpoint.get("bien_the_co_mau") if isinstance(checkpoint.get("bien_the_co_mau"), Mapping) else {}
    diem_tg = bool(bien_the_ap and bt_cp.get("don_vi") == "diem_thoi_gian")
    # 16/12/2026 (loại 3/23): biến thể có N THEO ĐỊNH NGHĨA THIẾT KẾ (báo cáo ca: đúng 1 người bệnh, CARE 2013) —
    # không effect size, không tỷ lệ ước lượng p, không sai số d: tham số của công thức mã chuỗi (chỉ để đối chiếu)
    # KHÔNG vào N nên không đòi nguồn/ghim chúng (G3-AUTO-05/08/14, G3-HUMAN-01); thứ phải có nguồn là chính định
    # nghĩa thiết kế.
    n_dinh_nghia = bool(bien_the_ap and bt_cp.get("ma") in BIEN_THE_N_THEO_DINH_NGHIA)
    if bt_van_de:
        core_status = "REVIEW" if core_status == "PASS" else core_status
        core_evidence += f"; {bt_van_de}"
    elif bt_bang_chung:
        core_evidence += f"; {bt_bang_chung}"
    automatic.append(
        _criterion(
            "G3-AUTO-04",
            "Có giá trị cỡ mẫu dùng được (hoặc N thay thế hợp lệ)",
            core_status,
            core_evidence,
            "Cấp effect size có nguồn, hoặc N tính bằng phương pháp thay thế của thiết kế; biến thể G1 có bộ tính "
            "của hệ ⇒ N theo bộ tính (chạy lại run_g3_auto).",
        )
    )

    # ── G3-AUTO-05 — NGUỒN của effect size (luật nền của doctrine) ─────────
    effect_source = g3.get("effect_source") or g3.get("effect_size_source")
    kind = source_kind(effect_source)
    needs_effect = bool(effect_val) or (effect_type and not n_not_applicable)
    if n_dinh_nghia:
        source_status = "PASS"
        source_evidence = (f"biến thể «{bt_cp.get('ma')}»: N theo định nghĩa thiết kế ({bt_cp.get('n')} người) — "
                           "không dùng effect size hay tỷ lệ ước lượng; nguồn của định nghĩa: "
                           f"{bt_cp.get('nguon') or 'thiếu'}")
    elif effect_type == "PREVALENCE":
        # THÊM 2026-07-31: thiết kế MÔ TẢ không có effect size — cỡ mẫu tính theo
        # ĐỘ CHÍNH XÁC, nên "nguồn của tham số cỡ mẫu" chính là nguồn của tỷ lệ
        # ước lượng p (đã kiểm riêng ở G3-AUTO-08 qua prevalence_source). Trước
        # đây tiêu chí này đòi PMID/DOI/MCID/pilot cho effect size, một thứ
        # thiết kế mô tả không thể có, nên mọi đề tài mô tả kẹt REVIEW vĩnh viễn.
        if _present(g3.get("prevalence_source")):
            source_status = "PASS"
            source_evidence = (
                "thiết kế mô tả: cỡ mẫu theo độ chính xác, không dùng effect size; "
                f"nguồn tỷ lệ ước lượng p đã ghi: {str(g3.get('prevalence_source'))[:100]}"
            )
        else:
            source_status = "REVIEW"
            source_evidence = (
                "thiết kế mô tả nhưng chưa ghi nguồn của tỷ lệ ước lượng p — "
                "điền gate_params.G3.prevalence_source"
            )
    elif not needs_effect:
        source_status = "PASS"
        source_evidence = "thiết kế không dùng effect size kiểu này"
    elif kind:
        source_status = "PASS"
        source_evidence = f"nguồn loại {kind}: {str(effect_source)[:120]}"
    else:
        source_status = "REVIEW"
        source_evidence = (
            "KHÔNG có PMID/DOI/MCID/pilot cho effect size — "
            f"gate_params.G3.effect_source={effect_source!r}"
        )
    # 29/12/2026: đúng DẠNG PMID/DOI chưa phải là có thật — «PMID: 999999999» và bài đã rút từng qua ô này.
    nguon = kiem_nguon_co_that(study, artifact_path.parent, g3)
    khong_doc = nguon_khong_doc_duoc(g3)
    nguon_loi = [f"{ten}: {', '.join(ds)}" for ten, ds in (
        ("ĐÃ RÚT hoặc có quan ngại", nguon["xau"]),
        ("PubMed hoặc Crossref không có bản ghi mang mã này", nguon["khong_thay"]),
        ("chưa kiểm có thật và rút bài", nguon["chua_kiem"]),
        ("máy chưa đọc được mã nên CHƯA KIỂM", khong_doc)) if ds]
    if nguon_loi:
        mien, ly_do_mien = _mien_tru_da_ky(study, artifact_path.parent, g3)
        source_evidence += "; " + (f"MIỄN TRỪ ({ly_do_mien}) nhưng VẪN LỆCH: " if mien else "") + "; ".join(nguon_loi)
        if not mien and source_status == "PASS":
            source_status = "REVIEW"
    if nguon["giai_trinh"]:
        source_evidence += f"; giải trình đã khai (máy không thẩm định): {'; '.join(nguon['giai_trinh'])}"
    if nguon["chua_do"]:  # nêu ra, không tự hạ: G3-HUMAN-01 đã đòi người đọc bài gốc xác nhận nguồn
        source_evidence += (f"; CHƯA ĐO ĐƯỢC rút bài (đã tra, nguồn không trả lời): {', '.join(nguon['chua_do'])} — "
                            "G10 kiểm lại")
    if nguon["giu_cu"]:
        source_evidence += ("; lượt tra gần nhất không lấy được bản ghi, dùng kết quả lượt trước: "
                            + "; ".join(nguon["giu_cu"]))
    viec_nguon = [v for v, co in (
        (f"Kiểm nguồn: python tools/kiem_rut_bai_trich_dan.py --study {study} --ghi.", nguon["chua_kiem"]),
        ("Bài đã rút: thay nguồn và tính lại cỡ mẫu; bài chỉ nêu để nói vì sao loại thì chuyển khỏi ô nguồn.",
         nguon["xau"]),
        ("Mã không có bản ghi: sửa mã cho đúng. DOI thật cấp ngoài Crossref, hoặc bài có quan ngại mà vẫn dùng, thì "
         f"thêm vào gate_params.G3.giai_trinh_nguon (giữ các khoá đã có): {', '.join(nguon['khoa_giai_trinh'])}.",
         nguon["khoa_giai_trinh"]),
        ("Ghi nguồn thành một dòng chữ có «PMID: » 6 tới 9 chữ số hoặc DOI (bài cũ có PMID "
         "ngắn hơn thì ghi DOI và bỏ PMID khỏi ô).",
         khong_doc)) if co]
    automatic.append(
        _criterion(
            "G3-AUTO-05",
            "Effect size có định danh nguồn thật (PMID/DOI/MCID/pilot)",
            source_status,
            source_evidence,
            "Ghi gate_params.G3.effect_source = PMID/DOI của y văn, hoặc tuyên bố\n"
            "MCID do chủ nhiệm ấn định."
            + "".join(f" {v}" for v in viec_nguon),
        )
    )

    # ── G3-AUTO-06 — chất lượng effect size ────────────────────────────────
    if effect_quality == "crude":
        quality_status = "REVIEW"
        quality_evidence = (
            "effect_quality='crude' — số thô trích từ abstract, không kèm 95%CI, "
            "có thể lẫn ARR%/RR"
        )
    elif effect_quality == "labeled":
        quality_status = "PASS"
        quality_evidence = "effect_quality='labeled' (trích kèm 95%CI)"
    else:
        quality_status = "PASS"
        quality_evidence = "effect size do bác sĩ cấp trực tiếp hoặc không áp dụng"
    automatic.append(
        _criterion(
            "G3-AUTO-06",
            "Effect size không phải số THÔ chưa đọc toàn văn",
            quality_status,
            quality_evidence,
            "Đọc toàn văn nguồn, lấy ước lượng kèm 95%CI; cân nhắc dùng CẬN DƯỚI CI thay điểm ước lượng.",
        )
    )

    # ── G3-AUTO-07 — alpha / power ─────────────────────────────────────────
    alpha_issues: list[str] = []
    if alpha is None:
        alpha_issues.append("thiếu alpha")
    elif alpha > ALPHA_CONVENTIONAL_MAX:
        alpha_issues.append(f"alpha={alpha} > {ALPHA_CONVENTIONAL_MAX} (quy ước)")
    if power is None and not n_not_applicable:
        alpha_issues.append("thiếu power")
    elif power is None:
        # 22/11/2026: thiết kế không dùng công thức lực mẫu — trước đây tiêu chí này chỉ «PASS» nhờ số MẶC ĐỊNH MÁY 0,8
        # mà run_g3_auto ghi vào checkpoint (xanh giả); nay checkpoint để None ⇒ «không áp dụng», không phải thiếu.
        pass
    elif power < POWER_CONVENTIONAL_MIN:
        alpha_issues.append(f"power={power} < {POWER_CONVENTIONAL_MIN} (quy ước)")
    multiplicity = g3.get("multiplicity_strategy")
    primary_outcome_count = _as_int(g3.get("primary_outcome_count")) or 1
    interim_planned = bool(g3.get("interim_analysis_planned"))
    if (primary_outcome_count > 1 or interim_planned) and not _present(multiplicity):
        alpha_issues.append(
            "có nhiều kết cục chính hoặc phân tích giữa kỳ nhưng chưa khai "
            "chiến lược alpha (Bonferroni/Holm/alpha-spending)"
        )
    automatic.append(
        _criterion(
            "G3-AUTO-07",
            "Alpha/power trong quy ước và đã xử lý bội/giữa kỳ",
            "REVIEW" if alpha_issues else "PASS",
            "; ".join(alpha_issues) if alpha_issues else (
                f"alpha={alpha}, power={power}" if power is not None
                else f"alpha={alpha}; power không áp dụng cho thiết kế {design_code}"),
            "Biện minh alpha/power ngoài quy ước; khai chiến lược alpha khi đa kết cục hoặc có giữa kỳ.",
        )
    )

    # ── G3-AUTO-08 — nguồn của các tham số nuisance ĐANG ĐƯỢC DÙNG ─────────
    # Chỉ đòi nguồn cho tham số THỰC SỰ vào công thức của thiết kế này, để
    # không bắt lỗi oan.
    nuisance_missing: list[str] = []
    if effect_type == "HR" and not _present(g3.get("p_event_source")):
        nuisance_missing.append("p_event (tỷ lệ biến cố nền cho log-rank)")
    if effect_type == "MD" and not _present(g3.get("sd_source")):
        nuisance_missing.append("SD (độ lệch chuẩn kết cục liên tục)")
    if (effect_type in {"OR", "RR", "ARR%"} or effect_type in NI_EFFECT_TYPES) and not _present(g3.get("p0_source")):
        nuisance_missing.append("p0 (tỷ lệ kết cục nhóm chứng)")
    if design_code == "cross_sectional" and effect_type != "PLS_PATH" and not _present(g3.get("prevalence_source")):
        if not n_dinh_nghia:  # 16/12/2026: báo cáo ca — tỷ lệ p chỉ vào công thức mã chuỗi để đối chiếu, không vào N
            nuisance_missing.append("tỷ lệ hiện mắc p (quy ước thận trọng là p=0,5)")
    if design_code == "diagnostic" and not _present(g3.get("prevalence_source")):
        nuisance_missing.append("tỷ lệ hiện mắc để quy Se/Sp ra tổng N")
    # 23/11/2026: bệnh–chứng ghép cặp cá thể (Dupont 1988) — φ vào công thức nên phải có nguồn
    ghep = checkpoint.get("ghep_ca_the") if isinstance(checkpoint.get("ghep_ca_the"), Mapping) else None
    if ghep and ghep.get("phi") is not None and not _present(g3.get("phi_source")):
        nuisance_missing.append("φ (tương quan phơi nhiễm giữa ca và chứng cùng bộ ghép — Dupont 1988)")
    # 26/12/2026: tỷ lệ hai nhóm vào thẳng công thức. Thuần tập: tỷ lệ phơi nhiễm do quần thể quyết định, chưa khai thì
    # N ngầm lấy một nửa (35% phơi nhiễm mà tính như một nửa thì thiếu người); thử nghiệm phân bổ không bằng nhau phải
    # nêu lý do (CONSORT 2025, bản giải thích, mục 16a)
    chia_cp = CMB.chia_cua_checkpoint(checkpoint)
    if (n_total and not bien_the_ap and not _present(g3.get("ty_le_nhom_source"))
            and (chia_cp.get("kieu") == "lech" or design_code == "cohort" and chia_cp.get("kieu") == "deu")):
        nuisance_missing.append(
            "tỷ lệ người thuộc nhóm phơi nhiễm (ty_le_nhom" + (")" if chia_cp.get("kieu") == "lech" else
                                                               "; chưa khai nên N lấy một nửa)")
            if design_code == "cohort" else "lý do phân bổ hai nhóm không bằng nhau (ty_le_nhom)")
    # Chỉ đòi nguồn cho dropout khi nó THỰC SỰ được áp (n_adjusted suy từ
    # n_total). Với sr_ma/prediction/qualitative, n_total=0 nên giá trị dropout
    # mặc định nằm trong checkpoint mà không vào phép tính nào — bắt lỗi ở đây
    # là bắt oan.
    if (
        n_total > 0
        and dropout is not None
        and dropout > 0
        and not diem_tg  # ITS: điểm thời gian của chuỗi tổng hợp — tỷ lệ bỏ cuộc không vào phép tính nào
        and not _present(g3.get("dropout_source"))
    ):
        nuisance_missing.append("tỷ lệ bỏ cuộc dự kiến")
    automatic.append(
        _criterion(
            "G3-AUTO-08",
            "Mọi tham số phụ đưa vào công thức đều có nguồn",
            "REVIEW" if nuisance_missing else "PASS",
            (
                "thiếu nguồn: " + "; ".join(nuisance_missing)
                if nuisance_missing
                else "các tham số phụ đang dùng đều có khai nguồn"
            ),
            "Ghi <tên>_source trong gate_params.G3 (vd p_event_source,\n"
            "dropout_source) kèm PMID/DOI hoặc cơ sở.",
        )
    )

    # ── G3-AUTO-09 — nhất quán nội bộ bằng SỐ ──────────────────────────────
    consistency: list[str] = []
    # 23/11/2026: bệnh–chứng ghép cặp cá thể 1:M — n_per_group là số ca (= số bộ ghép), N tổng = số ca × (1 + M)
    so_nhom = 1 + int(_as_int(ghep.get("so_chung_moi_ca")) or 1) if ghep else 2
    if ghep and ghep.get("tu_doi_chung"):  # 24/12/2026: ca bắt chéo — mỗi người là một bộ ghép, N đếm người
        so_nhom = 1
    if bien_the_ap and _as_int(bt_cp.get("so_nhom")):
        so_nhom = int(_as_int(bt_cp.get("so_nhom")))  # ITS: 1 chuỗi ⇒ n_per_group = n_total (trước: 40×2 ≠ 40)
    if n_total and n_per_group and design_code not in ONE_GROUP_DESIGNS:
        if abs(n_per_group * so_nhom - n_total) > 1:
            consistency.append(
                f"n_per_group×{so_nhom}={n_per_group * so_nhom} ≠ n_total={n_total}"
            )
    if n_total and n_per_group and design_code in ONE_GROUP_DESIGNS:
        if n_per_group not in (n_total, 0):
            consistency.append(
                f"thiết kế một nhóm nhưng n_per_group={n_per_group} ≠ n_total={n_total}"
            )
    consistency += n_khong_chia_het(checkpoint, n_total, n_adjusted)
    if n_total and not bien_the_ap:
        consistency += lech_ty_le_nhom_voi_g1(checkpoint, g1_params, design_code)
    if n_total and n_adjusted and dropout is not None and dropout > 0:
        if n_adjusted < n_total:
            consistency.append(
                f"n_adjusted={n_adjusted} < n_total={n_total} dù có dropout"
            )
    if table.get("found"):
        base = sensitivity_base_cell(table, power)
        if table.get("cells_na"):
            consistency.append(
                f"bảng độ nhạy có {table['cells_na']}/{table['cells_total']} ô N/A "
                "không nêu lý do"
            )
        if base is not None and n_total and base != n_total and base != n_adjusted:
            consistency.append(
                f"ô cơ sở bảng độ nhạy={base} không khớp n_total={n_total} "
                f"hay n_adjusted={n_adjusted}"
            )
        header_pct = table.get("header_dropout_pct")
        if (
            base is not None
            and header_pct
            and n_total
            and base == n_total
            and n_adjusted != n_total
        ):
            consistency.append(
                f"tiêu đề bảng tự khai 'điều chỉnh {header_pct}% dropout' nhưng ô "
                "cơ sở là N TRƯỚC dropout"
            )
    elif n_adjusted > 0:
        consistency.append("không đọc được bảng phân tích độ nhạy trong artifact")
    automatic.append(
        _criterion(
            "G3-AUTO-09",
            "Các con số trong artifact nhất quán với nhau",
            "REVIEW" if consistency else "PASS",
            "; ".join(consistency) if consistency else "N, bảng độ nhạy và dropout khớp nhau",
            "Sinh lại artifact sau khi sửa; bảng độ nhạy phải neo vào chính N đã kết luận; tỷ lệ hai nhóm khai ở "
            "gate_params.G3 (so_chung_moi_ca, ty_le_nhom) phải là tỷ lệ đề cương G1 đã chọn.",
        )
    )

    # ── G3-AUTO-10 — chuẩn báo cáo theo thiết kế ───────────────────────────
    standards = S.reporting_standards_for(design_code) if design_code else {}
    primary_standard = str(standards.get("primary") or "")
    token = primary_standard.split("(")[0].split("—")[0].strip()
    reporting_ok = bool(token) and token.casefold() in artifact_text.casefold()
    automatic.append(
        _criterion(
            "G3-AUTO-10",
            "Artifact nhắc đúng chuẩn báo cáo của thiết kế",
            "PASS" if reporting_ok else "REVIEW",
            (
                f"tìm thấy {token!r} trong artifact"
                if reporting_ok
                else f"artifact không nhắc {token!r} (chuẩn: {primary_standard!r})"
            ),
            "Thêm khối cỡ mẫu theo văn phong chuẩn báo cáo (CONSORT 2025 mục 16a /\n"
            "SPIRIT 2025 mục 19 / STROBE mục 10 / STARD 2015 mục 18 / TRIPOD+AI mục 10).",
        )
    )

    # ── G3-AUTO-11 — non-inferiority / equivalence ─────────────────────────
    # FDA và EMA MÂU THUẪN nhau ở đây: FDA coi "M2 = 50% của M1" là thông lệ, còn
    # EMA nói rõ KHÔNG phù hợp khi định nghĩa Δ như một tỷ lệ của hiệu số thuốc
    # chứng–giả dược. Vì vậy cổng KHÔNG đứng về một phía — nó buộc đề tài KHAI
    # khung quy định đang theo, rồi mới áp bộ kiểm tương ứng.
    justification = str(g3.get("margin_justification") or "")
    framework = str(g3.get("ni_regulatory_framework") or "").strip().upper()
    outcome_direction = str(checkpoint.get("outcome_direction") or "").strip()
    if hypothesis_type not in NI_HYPOTHESES:
        ni_status, ni_evidence = "PASS", f"giả thuyết {hypothesis_type} (không phải NI/equivalence)"
    else:
        ni_problems: list[str] = []
        if margin is None or margin <= 0:
            ni_problems.append("thiếu biên Δ hợp lệ")
        thieu_chieu = hypothesis_type == "non_inferiority" and outcome_direction not in {"higher_better",
                                                                                          "lower_better"}
        if thieu_chieu:
            ni_problems.append("thiếu CHIỀU kết cục (higher_better/lower_better) — công thức NI đổi mẫu số theo chiều")
        if not _present(justification):
            ni_problems.append("thiếu BIỆN MINH LÂM SÀNG cho biên Δ")
        if not source_kind(g3.get("margin_source")):
            ni_problems.append("thiếu nguồn (PMID/DOI) cho biên Δ")
        if framework not in _NI_FRAMEWORKS:
            ni_problems.append(
                "chưa khai khung quy định cho biên Δ (FDA/EMA/OTHER) — hai khung "
                "mâu thuẫn nhau nên phải nói rõ đang theo khung nào"
            )
        if framework == "EMA" and _present(justification):
            for pattern, label in _EMA_FORBIDDEN_MARGIN_PATTERNS:
                if pattern.search(justification):
                    ni_problems.append(f"biện minh rơi vào dạng EMA nói rõ là KHÔNG phù hợp: {label}")
        if framework == "FDA" and _present(justification):
            if not re.search(r"\bM1\b", justification) or not re.search(r"\bM2\b", justification):
                ni_problems.append(
                    "theo khung FDA nhưng biện minh không tách bạch M1 và M2"
                )
        ni_status = "BLOCK" if (margin is None or margin <= 0 or thieu_chieu) else "REVIEW"
        ni_status = "PASS" if not ni_problems else ni_status
        ni_evidence = (
            "; ".join(ni_problems)
            if ni_problems
            else f"hypothesis_type={hypothesis_type}, margin={margin}, khung={framework}"
        )
    automatic.append(
        _criterion(
            "G3-AUTO-11",
            "Non-inferiority/equivalence: biên Δ có khung quy định, biện minh và nguồn",
            ni_status,
            ni_evidence,
            "Khai ni_regulatory_framework (FDA/EMA) + margin_justification +\n"
            "margin_source; biên Δ quá rộng làm kết luận 'không kém hơn' quá dễ đạt.",
        )
    )

    # ── G3-AUTO-12 — thiết kế theo chùm ────────────────────────────────────
    # VÁ 04/10/2026 (soát từng cổng, G3-02): bộ sinh từng chỉ đọc CLI còn bộ chấm chỉ đọc study_meta — khai cụm trong
    # study_meta đạt PASS với N CHƯA nhân hệ số thiết kế; ICC truyền qua CLI thì tiêu chí báo «không khai cụm». Nay đọc
    # HỢP hai nguồn, lệch nhau ⇒ REVIEW, và kiểm N trong checkpoint ĐÃ nhân DE.
    icc_cp, icc_meta = _as_float(checkpoint.get("icc")), _as_float(g3.get("icc"))
    m_cp, m_meta = _as_int(checkpoint.get("cluster_size")), _as_int(g3.get("cluster_size"))
    icc = icc_cp if icc_cp is not None else icc_meta
    cluster_size = m_cp if m_cp is not None else m_meta
    is_cluster = bool(g3.get("cluster_randomised")) or icc is not None
    if not is_cluster:
        cluster_status, cluster_evidence = "PASS", "không khai thiết kế theo chùm"
    else:
        cluster_problems = []
        cluster_block = False
        if icc_cp is not None and icc_meta is not None and not _cung_gia_tri(icc_cp, icc_meta):
            cluster_problems.append(f"ICC lệch: checkpoint {icc_cp} ≠ study_meta {icc_meta}")
        if m_cp is not None and m_meta is not None and m_cp != m_meta:
            cluster_problems.append(f"cỡ chùm lệch: checkpoint {m_cp} ≠ study_meta {m_meta}")
        de_cp = _as_float(checkpoint.get("design_effect"))
        n_truoc = _as_int(checkpoint.get("n_total_truoc_de"))
        # 04/12/2026: N theo bộ tính biến thể (vd stepped-wedge — Hussey & Hughes đã gồm ICC trong phương sai) ⇒ KHÔNG
        # đòi nhân hệ số thiết kế của RCT cụm song song
        if icc is not None and cluster_size and n_total and not bien_the_ap:
            if de_cp is None:
                cluster_block = True
                cluster_problems.append("khai thiết kế theo chùm nhưng N trong checkpoint CHƯA nhân hệ số thiết kế "
                                        "(chạy lại run_g3_auto — tham số cụm nay được đọc từ study_meta)")
            elif n_truoc and n_total < n_truoc * de_cp - 1:
                cluster_block = True
                cluster_problems.append(f"n_total={n_total} < N trước DE {n_truoc} × DE {de_cp:.3f}")
        if icc is None:
            cluster_problems.append("thiếu ICC")
        elif not source_kind(g3.get("icc_source")):
            cluster_problems.append("thiếu NGUỒN của ICC")
        if not cluster_size:
            cluster_problems.append("thiếu cỡ chùm trung bình m")

        # Kiểm SỐ HỌC design effect thay vì tin con số tự khai (CONSORT cluster
        # extension mục 7a đòi nêu cách tính; ở đây ta tính lại và đối chiếu).
        declared_de = _as_float(g3.get("design_effect"))
        cv = _as_float(checkpoint.get("cluster_cv"))
        # Khoá chuẩn của study_meta là `cluster_size_cv` (G3-AUTO-12); `cluster_cv` chỉ là tên trường checkpoint.
        # CV khai < CLUSTER_CV_NEGLIGIBLE (0,23) ⇒ công thức cụm đều vẫn chấp nhận được (cùng ngưỡng G3-AUTO-12).
        cv_khai = _as_float(g3.get("cluster_size_cv", g3.get("cluster_cv")))
        if cv is None and cv_khai is not None and cv_khai >= CLUSTER_CV_NEGLIGIBLE:
            cv = cv_khai
        if declared_de is not None and icc is not None and cluster_size:
            # F1 (16/10/2026): khai CV cỡ cụm ⇒ công thức cụm không đều (Eldridge 2006) thay cho 1+(m−1)·ICC.
            expected_de = ((1 + (cluster_size - 1) * icc) if cv is None
                           else (1 + ((cv ** 2 + 1) * cluster_size - 1) * icc))
            if abs(declared_de - expected_de) > DESIGN_EFFECT_TOLERANCE:
                cluster_problems.append(
                    f"design_effect tự khai={declared_de} nhưng "
                    + ("1+(m−1)·ICC=" if cv is None else f"1+((CV²+1)m−1)·ICC (CV={cv:g})=")
                    + f"{expected_de:.3f}"
                )
        # SỬA 17/10/2026: CV của checkpoint phải khớp CV PI khai, và DE CỦA CHECKPOINT (con số G3 thật nhân vào N) phải
        # khớp công thức với CV đó. PI khai cluster_size_cv SAU lượt chạy G3 (C1a 14/10) ⇒ checkpoint còn DE cụm đều
        # 1,38 / N tối thiểu 626 trong khi đúng là 1,78 / 808 — bản cũ không kiểm DE checkpoint nên vẫn PASS.
        cv_cp = _as_float(checkpoint.get("cluster_cv"))
        cv_meta = cv_khai
        if cv_cp is not None and cv_meta is not None and not _cung_gia_tri(cv_cp, cv_meta):
            cluster_problems.append(f"CV cỡ chùm lệch: checkpoint {cv_cp:g} ≠ study_meta {cv_meta:g}")
        if de_cp is not None and icc is not None and cluster_size:
            de_dung = ((1 + (cluster_size - 1) * icc) if cv is None
                       else (1 + ((cv ** 2 + 1) * cluster_size - 1) * icc))
            if abs(de_cp - de_dung) > DESIGN_EFFECT_TOLERANCE:
                cluster_problems.append(
                    f"design_effect của checkpoint={de_cp:g} nhưng "
                    + ("1+(m−1)·ICC=" if cv is None else f"1+((CV²+1)m−1)·ICC (CV={cv:g})=")
                    + f"{de_dung:.3f} — chạy lại run_g3_auto (CV đọc từ study_meta.gate_params.G3.cluster_size_cv)"
                )

        # Số chùm là thứ chi phối lực của thử nghiệm theo chùm, không phải tổng N.
        # VÁ 09/10/2026 (C1a: 50 bàn khám cố định, N kế hoạch 1000, N tối thiểu 532): checkpoint["n_clusters"] là số
        # chùm TỐI THIỂU cần cho N tối thiểu (⌈n_total/m⌉ = 27), KHÔNG phải số chùm của đề tài. Bản cũ coi nó là số chùm
        # thật: khai n_clusters=50 bị báo «khác số chùm suy từ N=27», còn không khai thì phép thử mẫu nhỏ chạy trên 27.
        # Nay n_clusters khai tay là SỰ THẬT THIẾT KẾ (số chùm cố định), chỉ được TIN để nới phép thử mẫu nhỏ khi nó
        # (a) nhiều hơn mức tối thiểu VÀ (b) khớp N kế hoạch (confirmed_n) ÷ m. Mọi ca còn lại giữ phía thận trọng:
        # khai ít hơn mức tối thiểu thì phép thử chạy trên số ÍT hơn; nhiều hơn mà không đối chiếu được thì chạy trên
        # mức tối thiểu. KHÔNG tự suy số chùm từ N kế hoạch khi bác sĩ không khai: N tăng có thể do chùm TO hơn chứ
        # không do thêm chùm.
        n_clusters_khai = _as_int(g3.get("n_clusters"))
        n_clusters_toi_thieu = _as_int(checkpoint.get("n_clusters"))
        if n_clusters_toi_thieu is None and cluster_size and n_total:
            n_clusters_toi_thieu = -(-n_total // cluster_size)  # làm tròn lên
        n_clusters = n_clusters_toi_thieu  # số chùm HIỆU LỰC cho phép thử mẫu nhỏ — mặc định là mức tối thiểu
        ghi_chu_chum = ""
        if n_clusters_khai is not None and n_clusters_toi_thieu is not None:
            n_clusters_ke_hoach = None
            if confirmed_n and confirmed_n > 0 and cluster_size and cluster_size > 0:
                n_clusters_ke_hoach = -(-confirmed_n // cluster_size)
            lech = f"số chùm khai tay={n_clusters_khai} khác số chùm suy từ N={n_clusters_toi_thieu}"
            if n_clusters_khai < n_clusters_toi_thieu - CLUSTER_COUNT_TOLERANCE:
                cluster_problems.append(f"{lech}: ít hơn số chùm tối thiểu nên N tối thiểu không đạt được")
                n_clusters = n_clusters_khai
            elif n_clusters_khai > n_clusters_toi_thieu + CLUSTER_COUNT_TOLERANCE:
                khop_ke_hoach = (n_clusters_ke_hoach is not None
                                 and abs(n_clusters_khai - n_clusters_ke_hoach) <= CLUSTER_COUNT_TOLERANCE)
                if khop_ke_hoach:
                    n_clusters = n_clusters_khai
                    ghi_chu_chum = (f" (cố định, khớp N kế hoạch {confirmed_n} ÷ m={cluster_size}; "
                                    f"tối thiểu cần {n_clusters_toi_thieu})")
                else:
                    ly_do = ("chưa có N kế hoạch (confirmed_n) và cỡ chùm để đối chiếu số chùm × m"
                             if n_clusters_ke_hoach is None else
                             f"không khớp N kế hoạch confirmed_n={confirmed_n} ÷ m={cluster_size} ≈ "
                             f"{n_clusters_ke_hoach} chùm")
                    cluster_problems.append(f"{lech}: nhiều hơn số chùm tối thiểu nhưng {ly_do} — phép thử mẫu nhỏ "
                                            "vẫn tính trên mức tối thiểu")
        elif n_clusters_khai is not None:
            n_clusters = n_clusters_khai
        if n_clusters is None:
            cluster_problems.append("thiếu SỐ CHÙM (không suy ra được)")
        elif n_clusters < CLUSTER_SMALL_SAMPLE_THRESHOLD and not _present(
            g3.get("small_sample_correction")
        ):
            cluster_problems.append(
                f"số chùm={n_clusters} < {CLUSTER_SMALL_SAMPLE_THRESHOLD} nhưng chưa "
                "khai hiệu chỉnh mẫu nhỏ (Kenward-Roger/Satterthwaite hoặc sandwich)"
            )

        # Cỡ chùm không đều làm N thay đổi đáng kể khi CV ≥ 0,23.
        if g3.get("equal_cluster_sizes") is not True:
            cv = _as_float(g3.get("cluster_size_cv"))
            if cv is None:
                cluster_problems.append(VAN_DE_CUM_CHO_SO_LIEU)
            elif cv >= CLUSTER_CV_NEGLIGIBLE and not _present(
                g3.get("unequal_cluster_adjustment")
            ):
                cluster_problems.append(
                    f"CV cỡ chùm={cv} ≥ {CLUSTER_CV_NEGLIGIBLE} nhưng chưa khai hiệu chỉnh"
                )

        cluster_status = ("BLOCK" if cluster_block else "REVIEW") if cluster_problems else "PASS"
        chi_cho_so_lieu = (not cluster_block and bool(cluster_problems)
                           and all(v == VAN_DE_CUM_CHO_SO_LIEU for v in cluster_problems))
        cluster_evidence = (
            (CHO_NGUOI_SO_LIEU_CUM if chi_cho_so_lieu else "") + "; ".join(cluster_problems)
            if cluster_problems
            else f"ICC={icc} có nguồn, m={cluster_size}, số chùm={n_clusters}{ghi_chu_chum}"
        )
    automatic.append(
        _criterion(
            "G3-AUTO-12",
            "Thiết kế theo chùm: ICC có nguồn, design effect đúng số học, đủ số chùm",
            cluster_status,
            cluster_evidence,
            "Khai icc/icc_source/cluster_size/n_clusters; số chùm nhỏ phải khai hiệu chỉnh mẫu nhỏ.\n"
            "Số chùm CỐ ĐỊNH nhiều hơn mức tối thiểu: khai n_clusters kèm confirmed_n (= số chùm × cỡ chùm m).\n"
            "Cỡ chùm không đều: PI khai cluster_size_cv từ số liệu thật (HIS: số lượt khám từng chùm trong kỳ) hoặc "
            "equal_cluster_sizes=true nếu khẳng định chùm đều — KHÔNG ước đoán.",
        )
    )

    # ── G3-AUTO-16 — hiệu chỉnh quần thể hữu hạn dùng ĐÚNG CHỖ ─────────────
    # FPC chỉ đúng khi chọn mẫu không hoàn lại từ một quần thể HỮU HẠN đếm được
    # và suy luận nhắm vào chính quần thể đó (khảo sát cắt ngang/mô tả). Với
    # thử nghiệm ngẫu nhiên, suy luận nhắm vào quá trình sinh dữ liệu, nên FPC
    # chỉ làm N NHỎ ĐI một cách sai lầm → thiếu lực.
    population_n = _as_int(checkpoint.get("population_n"))
    if population_n is None:
        population_n = _as_int(g3.get("population_n"))
    if population_n is None:
        fpc_status, fpc_evidence = "PASS", "không dùng hiệu chỉnh quần thể hữu hạn"
    elif design_code == "rct" or is_cluster:
        fpc_status = "BLOCK"
        fpc_evidence = (
            f"dùng FPC (population_n={population_n}) cho thử nghiệm ngẫu nhiên — "
            "FPC chỉ đúng cho khảo sát trên quần thể hữu hạn, ở đây nó làm N nhỏ "
            "đi một cách sai lầm"
        )
    elif design_code in {"cross_sectional", "cohort", "case_control"}:
        if not _present(g3.get("population_n_source")):
            fpc_status = "REVIEW"
            fpc_evidence = f"có population_n={population_n} nhưng thiếu nguồn của quần thể"
        else:
            fpc_status = "PASS"
            fpc_evidence = f"FPC trên quần thể hữu hạn N={population_n} có nguồn"
    else:
        fpc_status = "REVIEW"
        fpc_evidence = (
            f"dùng FPC với thiết kế {design_code} — cần thống kê viên xác nhận là phù hợp"
        )
    automatic.append(
        _criterion(
            "G3-AUTO-16",
            "Hiệu chỉnh quần thể hữu hạn (FPC) chỉ dùng cho khảo sát quần thể hữu hạn",
            fpc_status,
            fpc_evidence,
            "Bỏ --population-n với thử nghiệm ngẫu nhiên; với khảo sát thì ghi population_n_source.",
        )
    )

    # ── G3-AUTO-17 — thiết kế không dùng power phải dùng ĐÚNG khung thay thế ─
    if design_code == "qualitative":
        alt_problems = []
        if _POWER_LANGUAGE.search(_protocol_block(artifact_text)):
            alt_problems.append(
                "khối cỡ mẫu dán vào đề cương của đề tài ĐỊNH TÍNH lại chứa ngôn ngữ "
                "kiểm định power/alpha — sai khung"
            )
        if not _present(g3.get("saturation_stopping_rule")) and not _present(
            g3.get("information_power_rationale")
        ):
            alt_problems.append(
                "thiếu QUY TẮC DỪNG bão hòa kiểm chứng được hoặc lý lẽ information power"
            )
        alt_status = "REVIEW" if alt_problems else "PASS"
        alt_evidence = "; ".join(alt_problems) or "có khung cỡ mẫu định tính hợp lệ"
    elif design_code == "sr_ma":
        # SỬA 2026-07-29 (phát hiện qua kiểm định độc lập, HIGH — tautology):
        # bản cũ tìm "RIS/TSA" trong CẢ `artifact_text` — nhưng formula_used
        # của nhánh sr_ma LUÔN tự in sẵn câu "[CẦN — Tổng quan hệ thống dùng
        # RIS/TSA, không dùng công thức power]" một cách VÔ ĐIỀU KIỆN (xem
        # generate_artifact()), nên artifact_text luôn chứa chữ "RIS"/"TSA"
        # bất kể ai đã thực sự tính RIS/TSA hay chưa — tiêu chí không bao giờ
        # có thể REVIEW. Nay CHỈ chấp nhận giá trị THẬT do người điền ở
        # gate_params.G3.confirmed_n_method (cùng nguồn mà G3-AUTO-13 đã dùng
        # cho tiêu chí "N chốt có phương pháp"), không soi lại chuỗi tự sinh.
        method_text = str(g3.get("confirmed_n_method") or "")
        has_ris = bool(
            re.search(r"\b(RIS|required information size|TSA|trial sequential)\b",
                      method_text, re.IGNORECASE)
        )
        # 11/12/2026: tổng quan phạm vi không gộp ⇒ RIS/TSA sai mục đích; nhận lý do của sổ biến thể khi người chốt
        # cùng lý do ở confirmed_n_method (không để máy tự «đạt»)
        if ly_do_kcm and re.search(r"không (tính|áp dụng)[^.]{0,40}cỡ mẫu|không gộp", method_text, re.IGNORECASE):
            has_ris = True
            method_text = f"{method_text} (biến thể không gộp hiệu ứng — không dùng RIS/TSA)"
        alt_status = "PASS" if has_ris else "REVIEW"
        alt_evidence = (
            f"phương pháp: {method_text[:80]}"
            if has_ris
            else "tổng quan hệ thống nhưng gate_params.G3.confirmed_n_method chưa "
                 "nhắc required information size / TSA"
        )
    elif design_code == "prediction":
        alt_status = "PASS" if _present(g3.get("confirmed_n_method")) else "REVIEW"
        alt_evidence = (
            f"phương pháp: {str(g3.get('confirmed_n_method'))[:80]}"
            if _present(g3.get("confirmed_n_method"))
            else "mô hình tiên lượng nhưng chưa khai phương pháp (pmsampsize/Riley)"
        )
    else:
        alt_status, alt_evidence = "PASS", "thiết kế dùng công thức power thông thường"
    automatic.append(
        _criterion(
            "G3-AUTO-17",
            "Thiết kế không dùng power đã dùng đúng khung thay thế",
            alt_status,
            alt_evidence,
            "Định tính: quy tắc dừng bão hòa/information power. SR-MA: RIS + TSA\n"
            "có hiệu chỉnh dị biệt. Tiên lượng: pmsampsize theo Riley.",
        )
    )

    # ── G3-AUTO-18 — tham số đã GHIM trong study_meta khớp checkpoint (G3-03) ─────────────────────────────────────
    # Dòng lệnh từng thắng bản ghim một cách im lặng (ensure_study_meta không đè) và bộ chấm không so: đề tài ghim
    # non_inferiority chạy lại thành superiority mà vẫn PASS. Lệch giả thuyết ⇒ CHẶN; lệch tham số khác ⇒ REVIEW.
    lech: list[str] = []
    lech_gia_thuyet = False
    ghim_gt = g3.get("hypothesis_type")
    if _co_chu(ghim_gt):
        ghim_chuan = S.chuan_hoa_hypothesis_type(ghim_gt) or str(ghim_gt)
        if ghim_chuan != hypothesis_type:
            lech_gia_thuyet = True
            lech.append(f"giả thuyết ghim «{ghim_chuan}» ≠ checkpoint «{hypothesis_type}»")
    for khoa_ghim, khoa_cp in (("effect_size", "effect_val"), ("effect_type", "effect_type"), ("sd", "sd"),
                               ("margin", "margin"), ("outcome_direction", "outcome_direction"), ("icc", "icc"),
                               ("cluster_size", "cluster_size"), ("population_n", "population_n"),
                               ("prevalence", "prevalence"), ("precision", "precision")):
        ghim = g3.get(khoa_ghim)
        if not _co_chu(ghim) or khoa_cp not in checkpoint:
            continue
        gia_tri_cp = checkpoint.get(khoa_cp)
        if khoa_ghim == "effect_type" and str(ghim).strip().upper() == "PREVALENCE":
            gia_tri_cp = gia_tri_cp or ("PREVALENCE" if design_code == "cross_sectional" else gia_tri_cp)
        if gia_tri_cp is None or not _cung_gia_tri(ghim, gia_tri_cp):
            lech.append(f"{khoa_ghim} ghim={ghim!r} ≠ checkpoint {khoa_cp}={gia_tri_cp!r}")
    automatic.append(
        _criterion(
            "G3-AUTO-18",
            "Tham số đã ghim trong study_meta khớp giá trị thật sự đem vào phép tính",
            ("BLOCK" if lech_gia_thuyet else "REVIEW") if lech else "PASS",
            "; ".join(lech) if lech else "các tham số đã ghim khớp checkpoint",
            "Chạy lại run_g3_auto chỉ với --study (dùng bản ghim), hoặc sửa bản ghim trong study_meta nếu giá trị mới "
            "mới là quyết định thật — rồi xác nhận lại.",
        )
    )

    # ── G3-AUTO-13 — N chốt có đủ lực không ────────────────────────────────
    if confirmed_n is None:
        confirmed_status = "PASS"
        confirmed_evidence = "chưa chốt N thực tế"
    elif n_adjusted > 0 and confirmed_n < n_adjusted and not _present(g3.get("underpowered_acceptance_justification")):
        confirmed_status = "REVIEW"
        confirmed_evidence = (
            f"N chốt={confirmed_n} THẤP HƠN N tối thiểu={n_adjusted} — "
            "đề tài tự khai thiếu lực thống kê; chưa có giải trình chấp nhận ở "
            "gate_params.G3.underpowered_acceptance_justification"
        )
    elif n_adjusted > 0 and confirmed_n < n_adjusted:
        # VÁ 04/10/2026 (soát từng cổng, G4-05 phía G3): hành động của tiêu chí này từ lâu đã dạy «ghi rõ chấp nhận giảm
        # lực kèm hệ quả» nhưng KHÔNG có trường nào được đọc ⇒ đề tài chủ động chấp nhận N thấp hơn (pilot, giới hạn
        # nguồn lực) kẹt REVIEW mãi, kéo theo G4 (chấm sống G3) không bao giờ ký được. Nay giải trình của thống kê
        # viên/PI ⇒ PASS, và bằng chứng vẫn nói rõ đề tài THIẾU LỰC (SAP phải nói thật — G4-AUTO-14).
        confirmed_status = "PASS"
        confirmed_evidence = (
            f"N chốt={confirmed_n} THẤP HƠN N tối thiểu={n_adjusted} — đề tài thiếu lực, ĐÃ có giải trình chấp nhận: "
            f"{str(g3.get('underpowered_acceptance_justification'))[:80]}"
        )
    elif n_not_applicable and not _present(g3.get("confirmed_n_method")):
        confirmed_status = "REVIEW"
        confirmed_evidence = (
            f"N chốt={confirmed_n} cho thiết kế {design_code} nhưng chưa ghi "
            "phương pháp tính (RIS/TSA, pmsampsize, bão hòa dữ liệu)"
        )
    else:
        confirmed_status = "PASS"
        confirmed_evidence = f"N chốt={confirmed_n} ≥ N tối thiểu={n_adjusted}"
    automatic.append(
        _criterion(
            "G3-AUTO-13",
            "N thực tế đã chốt đủ lực và có phương pháp",
            confirmed_status,
            confirmed_evidence,
            "Nâng N, hoặc ghi rõ chấp nhận giảm lực kèm hệ quả; ghi confirmed_n_method cho thiết kế không dùng power.",
        )
    )

    # ── G3-AUTO-19 — ma trận MỤC TIÊU → BIẾN → CÂU HỎI → PHÂN TÍCH (bác sĩ duyệt 15/11/2026) ────────────────────────
    # G3 là cổng «Cỡ mẫu & bộ biến số» nhưng chưa từng đọc bộ biến: giả lập trung thực ZZSIM-DONGBO-TUANTHU-THA-20261115
    # thiếu 2 yếu tố của Mục tiêu 2 + kết cục chính nhị phân khai kiểu text vẫn qua mọi cổng, rồi SPSS/R báo «✓ khớp»
    # trên bộ biến sai. Nay G3 đòi ma trận ĐẠT (tools/ma_tran_muc_tieu_bien.py). Đề tài đã KÝ G4/G10 trước mốc luật
    # không bị hạ cấp ở đây (luật mới không hạ cấp quyết định đã ký) — G5 vẫn đòi ma trận trước khi khoá dữ liệu.
    automatic.append(_tieu_chi_ma_tran(study, artifact_path.parent, meta))

    # ── G3-AUTO-14 — tái lập được ──────────────────────────────────────────
    # audit_research_gates coi gate_params.G3.effect_size + p_event là metadata
    # BẮT BUỘC để chạy lại; nhưng run_g3_auto chỉ ghim khi bác sĩ truyền cả
    # effect_size lẫn effect_type qua CLI, và KHÔNG bao giờ đọc lại p_event.
    # VÁ 04/10/2026 (soát từng cổng — lộ khi dựng chuỗi G0→G4 tổng hợp cho 8 thiết kế): thiết kế theo ĐỘ CHÍNH XÁC
    # (PREVALENCE) không có effect size — tham số quyết định N là tỷ lệ ước lượng p và sai số d. Bản cũ đòi ghim
    # effect_size/effect_type mà run_g3_auto không bao giờ ghim cho nhánh này ⇒ đề tài mô tả (như C1a) kẹt REVIEW mãi.
    if n_dinh_nghia:
        # N theo định nghĩa: tham số quyết định là chính khai báo biến thể ở G1 (vd n = 1 và ngày các mốc theo dõi)
        tham_so_bt = ((((meta.get("gate_params") or {}).get("G1") or {}).get("bien_the_thiet_ke") or {})
                      .get("co_mau") or {}).get("tham_so")
        pin_missing = [] if tham_so_bt else ["gate_params.G1.bien_the_thiet_ke.co_mau.tham_so"]
    elif effect_type == "PREVALENCE":
        # p ghim dạng mới (prevalence) HOẶC dạng cũ (effect_size + effect_type=PREVALENCE — C1a ghim kiểu này) đều
        # là ghim.
        p_da_ghim = _present(g3.get("prevalence")) or (
            _present(g3.get("effect_size")) and str(g3.get("effect_type") or "").strip().upper() == "PREVALENCE")
        pin_missing = ([] if p_da_ghim else ["prevalence"]) + ([] if _present(g3.get("precision")) else ["precision"])
    else:
        pin_missing = [
            key
            for key in ("effect_size", "effect_type")
            if needs_effect and not _present(g3.get(key))
        ]
    automatic.append(
        _criterion(
            "G3-AUTO-14",
            "Tham số đã ghim đủ để chạy lại ra cùng một N",
            "REVIEW" if pin_missing else "PASS",
            (
                "chưa ghim: " + ", ".join(pin_missing)
                if pin_missing
                else "tham số quyết định đã ghim trong study_meta"
            ),
            # SỬA 2026-07-30 (audit toàn diện G0-G10, G3-QG-06 — LOW, đã biết):
            # action text cũ hứa kiểm "p_event, dropout…" nhưng pin_missing ở
            # trên CHỈ kiểm 2 khóa (effect_size/effect_type) — run_g3_auto.py
            # chưa bao giờ ghim p_event/dropout vào gate_params.G3 nên mở rộng
            # check sẽ khiến tiêu chí này REVIEW vĩnh viễn cho thiết kế cần
            # p_event (case_control/cross_sectional/diagnostic) thay vì đóng
            # đúng khoảng trống — sửa CÂU CHỮ khớp với những gì thật sự kiểm.
            "Ghim gate_params.G3 (effect_size, effect_type — thiết kế theo độ chính xác: prevalence, precision) để "
            "chạy lại không trôi giá trị.",
        )
    )

    # ── G3-AUTO-15 — công thức và phần mềm ─────────────────────────────────
    # `formula_used` của các thiết kế không dùng power là một CÂU GIẢI THÍCH
    # phương pháp thay thế (bắt đầu bằng "[CẦN — Mô hình tiên lượng…") — đó là
    # khai báo phương pháp hợp lệ, không phải ô trống. Chỉ ba mẫu dưới đây mới
    # thật sự nghĩa là "chưa có công thức".
    _NO_FORMULA_PREFIXES = ("[CẦN EFFECT SIZE", "[CẦN CÔNG THỨC", "[LỖI")
    formula_text = formula_used.strip()
    formula_ok = bool(formula_text) and not formula_text.upper().startswith(
        tuple(prefix.upper() for prefix in _NO_FORMULA_PREFIXES)
    )
    software_ok = _present(g3.get("software"))
    automatic.append(
        _criterion(
            "G3-AUTO-15",
            "Khai rõ công thức đã dùng và phần mềm/phiên bản",
            "PASS" if (formula_ok and software_ok) else "REVIEW",
            (
                f"formula={'có' if formula_ok else 'thiếu'}; "
                f"software={g3.get('software') or 'thiếu'}"
            ),
            "Ghi gate_params.G3.software (vd 'run_g3_auto.py + scipy 1.18.0',\n"
            "G*Power 3.1, R pwr, pmsampsize 1.1.3).",
        )
    )

    # ── Tầng NGƯỜI THẬT ────────────────────────────────────────────────────
    # VÁ 04/10/2026 (soát từng cổng, G3-07): nguồn đòi hỏi THEO THIẾT KẾ — trước đây đòi PMID/DOI cho effect size kể cả
    # thiết kế không có effect size (mô tả, định tính, SR/MA, tiên lượng) ⇒ ép điền chữ «pilot» cho có.
    if n_dinh_nghia:
        nguon_chinh_ok = _present(g3.get("confirmed_n_method"))
        mo_ta_nguon = (f"N theo định nghĩa thiết kế={'có' if nguon_chinh_ok else 'thiếu'} (confirmed_n_method; "
                       f"biến thể {bt_cp.get('ma')})")
    elif effect_type == "PREVALENCE":
        nguon_chinh_ok = _present(g3.get("prevalence_source"))
        mo_ta_nguon = f"nguồn tỷ lệ ước lượng={'có' if nguon_chinh_ok else 'thiếu'} (prevalence_source)"
    elif n_not_applicable:
        nguon_chinh_ok = _present(g3.get("confirmed_n_method"))
        mo_ta_nguon = f"phương pháp N thay thế={'có' if nguon_chinh_ok else 'thiếu'} (confirmed_n_method)"
    elif hypothesis_type in NI_HYPOTHESES:
        nguon_chinh_ok = bool(source_kind(g3.get("margin_source"))) and _present(g3.get("p0_source"))
        mo_ta_nguon = (f"nguồn biên Δ={source_kind(g3.get('margin_source')) or 'thiếu'}; "
                       f"nguồn p_control={'có' if _present(g3.get('p0_source')) else 'thiếu'}")
    else:
        nguon_chinh_ok = bool(kind)
        mo_ta_nguon = f"nguồn={kind or 'thiếu'}"
    human.append(
        _criterion(
            "G3-HUMAN-01",
            "Chủ nhiệm/thống kê viên xác nhận tham số chính của phép tính và nguồn của nó",
            "PASS" if (g3.get("effect_source_confirmed") is True and nguon_chinh_ok) else "REVIEW",
            f"effect_source_confirmed={g3.get('effect_source_confirmed') is True}; {mo_ta_nguon}",
            "Đọc toàn văn nguồn rồi đặt gate_params.G3.effect_source_confirmed=true.",
        )
    )
    human.append(
        _criterion(
            "G3-HUMAN-02",
            "Đã xác nhận các giả định phụ (bỏ cuộc, tỷ lệ biến cố, SD, tỷ lệ hiện mắc)",
            "PASS" if g3.get("assumptions_confirmed") is True else "REVIEW",
            f"assumptions_confirmed={g3.get('assumptions_confirmed') is True}",
            "Rà từng dòng bảng tham số của artifact A4 rồi đặt assumptions_confirmed=true.",
        )
    )
    hypothesis_confirmed = g3.get("hypothesis_confirmed") is True
    human.append(
        _criterion(
            "G3-HUMAN-03",
            "Đã xác nhận loại giả thuyết (superiority / không thua kém / tương đương)",
            "PASS" if hypothesis_confirmed else "REVIEW",
            (
                f"hypothesis_type={hypothesis_type} "
                f"(mặc định của hệ là superiority); confirmed={hypothesis_confirmed}"
            ),
            "Chọn nhầm loại giả thuyết là sai toàn bộ phép tính — xác nhận rồi đặt hypothesis_confirmed=true.",
        )
    )
    powered_for = g3.get("powered_for_outcome")
    primary_outcome = g1_params.get("primary_outcome") or g1_params.get("primary_endpoint")
    if isinstance(primary_outcome, Mapping):
        # VÁ 04/10/2026 (soát từng cổng G3): G1 ghim kết cục chính CÓ CẤU TRÚC {name, measure, timepoint, type} — so
        # với TÊN kết cục, không so với chuỗi repr của dict (luôn lệch ⇒ REVIEW oan).
        primary_outcome = primary_outcome.get("name") or primary_outcome.get("text")
    if not _present(powered_for):
        outcome_status = "REVIEW"
        outcome_evidence = "chưa ghi N này được tính cho KẾT CỤC nào"
    elif _co_chu(primary_outcome) and str(powered_for).strip().casefold() != str(
        primary_outcome
    ).strip().casefold():
        outcome_status = "REVIEW"
        outcome_evidence = (
            f"powered_for_outcome={str(powered_for)[:60]!r} khác kết cục chính "
            f"của G1 ({str(primary_outcome)[:60]!r})"
        )
    else:
        outcome_status = "PASS"
        outcome_evidence = f"N tính cho kết cục: {str(powered_for)[:80]}"
    # 29/12/2026: đúng TÊN kết cục mà sai LOẠI thì N vẫn sai — kết cục là điểm số từng qua với cỡ mẫu tính bằng tỷ lệ.
    # N lấy từ bộ tính của biến thể hoặc phương pháp thay thế thì thước đo không quyết định N ⇒ không so.
    # Biến thể (ngẫu nhiên Mendel, Delphi…) để thước đo của mã chuỗi trong checkpoint chỉ để đối chiếu.
    cap_lech, mo_ta_cap = lech_ket_cuc_thuoc_do(meta, effect_type)
    if bien_the_ap or n_not_applicable:
        cap_lech, mo_ta_cap = None, ("N theo bộ tính của biến thể thiết kế nên không so với thước đo của mã chuỗi"
                                     if bien_the_ap else "")
    if cap_lech:
        ly_do_cap = giai_trinh_thuoc_do(g3, cap_lech)
        mien, ly_do_mien = (False, "") if ly_do_cap else _mien_tru_da_ky(study, artifact_path.parent, g3)
        if ly_do_cap:
            mo_ta_cap += f"; giải trình đã khai (máy không thẩm định): {ly_do_cap[:120]}"
        elif mien:
            mo_ta_cap += f"; MIỄN TRỪ ({ly_do_mien}) nhưng VẪN LỆCH"
        else:
            outcome_status = "REVIEW"
            gt_cu = g3.get("giai_trinh_thuoc_do")
            if isinstance(gt_cu, Mapping) and gt_cu.get("cho") == cap_lech:
                import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415
                mo_ta_cap += f" ({MT.LY_DO_CHUA_NHAN})"
    if mo_ta_cap:
        outcome_evidence += f"; {mo_ta_cap}"
    human.append(
        _criterion(
            "G3-HUMAN-04",
            "Cỡ mẫu được tính cho ĐÚNG kết cục chính đã chốt ở G1",
            outcome_status,
            outcome_evidence,
            "Ghi gate_params.G3.powered_for_outcome khớp\n"
            "gate_params.G1.primary_outcome; nếu tính cho kết cục khác thì phải nói\n"
            "rõ và biện minh."
            + (" Loại kết cục và thước đo phải hợp nhau: tính lại N theo đúng loại (liên tục: MD và SD), hoặc thống kê "
               "viên ghi gate_params.G3.giai_trinh_thuoc_do = {\"cho\": \"" + cap_lech + "\", \"ly_do\": \"…\"}, vd "
               "điểm số được cắt ngưỡng định trước theo tài liệu nào." if cap_lech else ""),
        )
    )
    human.append(
        _criterion(
            "G3-HUMAN-05",
            "Đã xác nhận khả thi tuyển đủ cỡ mẫu tại cơ sở",
            "PASS" if g3.get("recruitment_feasibility_confirmed") is True else "REVIEW",
            (
                "recruitment_feasibility_confirmed="
                f"{g3.get('recruitment_feasibility_confirmed') is True}"
            ),
            "Đối chiếu N với lưu lượng bệnh nhân thật và thời gian thu thập, rồi xác nhận.",
        )
    )
    role_raw = str(g3.get("reviewed_by_role") or "")
    role_group = GC.role_group_for(role_raw) if role_raw else None
    dau_hien_tai = dau_van_tay_g3(checkpoint)
    xn_ok, xn_ly_do = CS.xac_nhan_gan_noi_dung(
        {"reviewed_at": g3.get("reviewed_at"), "dau_van_tay": g3.get("dau_van_tay_chot")}, dau_hien_tai)
    review_ok = role_group in {"STATISTICIAN", "PI"} and _valid_iso_time(g3.get("reviewed_at")) and xn_ok
    human.append(
        _criterion(
            "G3-HUMAN-06",
            "Có vai trò (thống kê viên/chủ nhiệm), thời điểm rà soát và xác nhận gắn đúng các giá trị đã tính",
            "PASS" if review_ok else "REVIEW",
            (
                f"reviewed_by_role={role_raw or 'thiếu'} (nhóm={role_group or 'không nhận diện'}); "
                f"reviewed_at={g3.get('reviewed_at') or 'thiếu'}; {xn_ly_do}"
            ),
            "Ghi reviewed_by_role (STATISTICIAN hoặc PI), reviewed_at dạng ISO-8601 (không ở tương lai) và "
            f'dau_van_tay_chot="{dau_hien_tai}" (dấu của các giá trị quyết định N hiện tại); không lưu danh tính.',
        )
    )
    if g3.get("pivotal_trial") is True:
        pivotal_problems = []
        if g3.get("independent_statistician_confirmed") is not True:
            pivotal_problems.append("chưa có xác nhận nhà thống kê ĐỘC LẬP")
        if power is not None and power < POWER_PIVOTAL_RECOMMENDED:
            pivotal_problems.append(
                f"power={power} < {POWER_PIVOTAL_RECOMMENDED} (khuyến nghị cho thử nghiệm then chốt)"
            )
        pivotal_status = "REVIEW" if pivotal_problems else "PASS"
        pivotal_evidence = "; ".join(pivotal_problems) or "đủ điều kiện cho thử nghiệm then chốt"
    else:
        pivotal_status = "PASS"
        pivotal_evidence = "không khai là thử nghiệm then chốt"
    human.append(
        _criterion(
            "G3-HUMAN-07",
            "Thử nghiệm then chốt: có nhà thống kê độc lập và lực đủ cao",
            pivotal_status,
            pivotal_evidence,
            "Với thử nghiệm quyết định, mời nhà thống kê độc lập xác nhận và cân nhắc power 90%.",
        )
    )

    # ── Tổng hợp ───────────────────────────────────────────────────────────
    auto_blocked = any(row["status"] == "BLOCK" for row in automatic)
    auto_review = any(row["status"] == "REVIEW" for row in automatic)
    human_complete = all(row["status"] == "PASS" for row in human)

    if auto_blocked:
        status = STATUS_BLOCKED
    elif auto_review:
        status = STATUS_DRAFT_PARAMS
    elif not human_complete:
        status = STATUS_DRAFT_REVIEW
    else:
        status = STATUS_CONFIRMED

    pending = [
        row["action"]
        for row in automatic + human
        if row["status"] != "PASS" and row.get("action")
    ]

    artifact_manifest: dict[str, dict[str, str]] = {}
    if artifact_path.exists():
        artifact_manifest["A4_SAMPLE_SIZE"] = {
            "path": CS.duong_dan_bao_cao(artifact_path),  # tương đối theo gốc repo — không ghi /Users/… của máy sinh
            "sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
        }

    return {
        "schema_version": "1.0",
        "contract_version": QUALITY_CONTRACT_VERSION,
        "study": study,
        "gate": "G3",
        "status": status,
        "automated_checks_passed": not auto_blocked,
        "parameters_ready_for_review": not auto_blocked and not auto_review,
        "human_confirmation_complete": human_complete,
        "automatic_criteria": automatic,
        "human_criteria": human,
        "pending_actions": list(dict.fromkeys(pending)),
        "dau_van_tay_hien_tai": dau_hien_tai,
        "artifact_manifest": artifact_manifest,
        "sensitivity_table": {
            "found": table.get("found"),
            "cells_total": table.get("cells_total"),
            "cells_na": table.get("cells_na"),
            "base_cell": sensitivity_base_cell(table, power),
        },
        "standards_basis": [dict(item) for item in STANDARDS_BASIS],
        "scope_statement": (
            "PASS_G3_CONFIRMED chỉ xác nhận rằng từng giả định đưa vào phép tính "
            "cỡ mẫu đã có nguồn khai báo và đã được người nhận vai trò thống kê "
            "viên/chủ nhiệm xác nhận. G3 KHÔNG phải cổng ký mật mã: chữ ký sổ cái "
            "không áp dụng cho cổng này, nên đây là lời tự khai có dấu vết, không "
            "phải bằng chứng độc lập. Hợp đồng này cũng không kiểm được tính đúng "
            "đắn lâm sàng của effect size — việc đó thuộc thống kê viên và bác sĩ."
        ),
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }


# ════════════════════════════════════════════════════════════════════════════
# Xuất báo cáo và cập nhật checkpoint
# ════════════════════════════════════════════════════════════════════════════


def write_quality_report(study: str, out_dir: Path, report: Mapping[str, Any]) -> Path:
    """Ghi song song bản máy đọc (.json) và bản bác sĩ rà (.md)."""
    out_dir = Path(out_dir)
    json_path = out_dir / "G3_QUALITY_REPORT.json"
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )

    lines = [
        f"# BÁO CÁO CHẤT LƯỢNG G3 (CỠ MẪU) — {study}",
        "",
        f"**Trạng thái:** `{report.get('status')}`",
        f"**Phiên bản hợp đồng:** {report.get('contract_version')}",
        "",
        "## Kiểm tự động (máy kiểm SỐ và NGUỒN)",
        "| Mã | Tiêu chí | Trạng thái | Bằng chứng |",
        "|---|---|---|---|",
    ]
    for row in report.get("automatic_criteria", []):
        evidence = str(row.get("evidence") or "").replace("|", "/")
        lines.append(f"| {row['id']} | {row['label']} | {row['status']} | {evidence} |")

    lines.extend(
        [
            "",
            "## Xác nhận người thật (thống kê viên / chủ nhiệm đề tài)",
            "| Mã | Tiêu chí | Trạng thái | Bằng chứng |",
            "|---|---|---|---|",
        ]
    )
    for row in report.get("human_criteria", []):
        evidence = str(row.get("evidence") or "").replace("|", "/")
        lines.append(f"| {row['id']} | {row['label']} | {row['status']} | {evidence} |")

    lines.extend(["", "## Việc còn lại"])
    pending = report.get("pending_actions") or []
    lines.extend(f"- {item}" for item in pending)
    if not pending:
        lines.append("- Không còn mục chờ trong hợp đồng G3.")

    lines.extend(
        [
            "",
            "## Nền chuẩn",
            "| Chuẩn | Phạm vi | PMID/DOI/URL |",
            "|---|---|---|",
        ]
    )
    for item in report.get("standards_basis", []):
        parts = []
        if item.get("pmid"):
            parts.append(f"PMID:{item['pmid']}")
        if item.get("doi"):
            parts.append(f"DOI:{item['doi']}")
        if item.get("url"):
            parts.append(str(item["url"]))
        source = "; ".join(parts).replace("|", "/")
        lines.append(
            f"| {item.get('standard')} | {item.get('scope')} | {source} |"
        )

    lines.extend(
        [
            "",
            "## Giới hạn phán định",
            str(report.get("scope_statement") or ""),
            "",
            "> Cần bác sĩ kiểm chứng.",
        ]
    )
    md_path = out_dir / "G3_QUALITY_REPORT.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return md_path


def refresh_checkpoint(
    *,
    study: str,
    out_dir: Path,
    report: Mapping[str, Any],
    quality_report_path: Path,
) -> Path:
    """Gắn kết quả chất lượng vào G3_checkpoint mà KHÔNG đụng khóa downstream.

    Cố ý giữ nguyên n_adjusted/confirmed_n/alpha/power/effect_*/hypothesis_type/
    margin: `run_g4_auto.py` đọc đúng những khóa này để dựng SAP, đổi tên hay
    đổi ngữ nghĩa sẽ phá cổng kế tiếp.
    """
    out_dir = Path(out_dir)
    checkpoint_path = out_dir / "G3_checkpoint.json"
    checkpoint = _read_json(checkpoint_path)
    checkpoint.update(
        {
            "study": study,
            "gate": "G3",
            "quality_contract_version": QUALITY_CONTRACT_VERSION,
            "quality_gate": dict(report),
        }
    )
    merged = list(checkpoint.get("pending_doctor_actions") or [])
    for action in report.get("pending_actions") or []:
        if action not in merged:
            merged.append(action)
    checkpoint["pending_doctor_actions"] = merged
    artifacts = checkpoint.get("artifacts")
    if not isinstance(artifacts, dict):
        artifacts = {}
        checkpoint["artifacts"] = artifacts
    artifacts["quality_report"] = str(quality_report_path)
    checkpoint["disclaimer"] = "Cần bác sĩ kiểm chứng."
    PF.ghi_checkpoint_giu_moc_sinh(checkpoint_path, json.dumps(checkpoint, ensure_ascii=False, indent=2))
    return checkpoint_path


def evaluate_study(
    study: str,
    out_dir: Path,
    *,
    write: bool = True,
) -> dict[str, Any]:
    """Chấm lại G3 từ artifact đã có; KHÔNG tính lại cỡ mẫu, KHÔNG tự xác nhận."""
    out_dir = Path(out_dir)
    checkpoint = _read_json(out_dir / "G3_checkpoint.json")
    g1_checkpoint = _read_json(out_dir / "G1_checkpoint.json")
    report = evaluate_g3_quality(
        study=study,
        checkpoint=checkpoint,
        artifact_path=out_dir / f"G3_A4_SAMPLE_SIZE_{study}.md",
        g0_checkpoint=_read_json(out_dir / "G0_checkpoint.json"),
        g1_checkpoint=g1_checkpoint,
        meta=GC.load_study_meta(out_dir),
        g1_song=CS.trang_thai_song("G1", study, out_dir) if g1_checkpoint else None,
    )
    if write:
        report_path = write_quality_report(study, out_dir, report)
        # VÁ 26/08/2026 (cùng họ lỗi BH06 với g2/g4/g8_quality_gate.py): out_dir ở
        # đây luôn tuyệt đối (main() truyền repo_root/"exports"/study) nên
        # report_path cũng tuyệt đối. Hàm này không nhận repo_root riêng, nhưng
        # out_dir.parent.parent == repo_root đúng theo cách out_dir được dựng —
        # chỉ đổi CHUỖI ghi vào checkpoint sang tương đối, không đổi hành vi ghi
        # file thật.
        try:
            recorded_path = report_path.relative_to(out_dir.parent.parent)
        except ValueError:
            recorded_path = report_path
        refresh_checkpoint(
            study=study,
            out_dir=out_dir,
            report=report,
            quality_report_path=recorded_path,
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Chấm lại hợp đồng chất lượng G3; không tính lại cỡ mẫu, không tự xác nhận."
    )
    parser.add_argument("--study", required=True)
    parser.add_argument("--no-write", action="store_true",
                        help="chỉ chấm và in, KHÔNG ghi báo cáo/checkpoint (đo trên checkout chính, 20/11/2026)")
    args = parser.parse_args()
    GC.ensure_utf8_stdout()
    repo_root = Path(__file__).resolve().parents[1]
    study = re.sub(r"[^\w\-]", "_", args.study.strip().replace(" ", "-"))
    out_dir = repo_root / "exports" / study
    report = evaluate_study(study, out_dir, write=not args.no_write)
    print(f"G3 quality status: {report['status']}")
    for row in report["automatic_criteria"] + report["human_criteria"]:
        if row["status"] != "PASS":
            print(f"  {row['status']:6} {row['id']} — {row['label']}")
            print(f"         ↳ {row['evidence']}")
    print(f"Báo cáo: {out_dir / 'G3_QUALITY_REPORT.md'}")
    print("Cần bác sĩ kiểm chứng.")
    return 0 if report["status"] != STATUS_BLOCKED else GC.EXIT_GUARDRAIL_FAIL


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
