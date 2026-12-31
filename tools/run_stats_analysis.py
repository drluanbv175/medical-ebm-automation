"""
run_stats_analysis.py — Phân tích thống kê tự động từ dữ liệu thật (bác sĩ chỉ cung cấp file)

Sử dụng (kết cục nhị phân/liên tục — logistic/linear regression):
    python tools/run_stats_analysis.py \\
        --data path/to/data.csv \\
        --outcome outcome_col \\
        --group group_col \\
        --covariates age,sex,bmi \\
        --study "TEN-DE-TAI" --gate G6

Sử dụng (thiết kế sống còn/time-to-event — Cox PH + Kaplan-Meier, vá 2026-07-15):
    python tools/run_stats_analysis.py \\
        --data path/to/data.csv \\
        --time follow_time --event outcome_col \\
        --group exposure_col \\
        --covariates age,sex,bmi \\
        --study "TEN-DE-TAI" --gate G6

Trước 2026-07-15, script này KHÔNG hỗ trợ sống còn — Cox/KM thật chỉ tồn tại dưới dạng
CODE NHÚNG trong chuỗi template mà run_g6_auto.py ghi ra exports/<study>/run_analysis_cli.py
để bác sĩ tự chạy tay riêng, tách khỏi cổng G2/G4/G5 mà script NÀY đã có sẵn. Nay `--time`+
`--event` kích hoạt nhánh sống còn, TỰ THỰC THI CoxPHFitter/KaplanMeierFitter thật (lifelines)
— cùng công thức/quy ước đã dùng ở run_g6_auto.py::run_cox/plot_km, qua ĐÚNG cổng data-lock
này (không phải một script riêng biệt ít được kiểm hơn).

Kiểm chéo tư vấn (E4, 14/11/2026): thêm `--kiem-cheo` ⇒ sau khi ghi G6_analysis_summary.json, chạy
`tools/kiem_cheo_g6.py chay --study <mã>` (SPSS + R). Chỉ TƯ VẤN: không đổi mã thoát, không đổi trạng thái cổng;
thiếu SPSS/R hay kiểm chéo lỗi chỉ in ra.

Multiple imputation (vá 2026-07-15): khi biến outcome/group/covariates có dữ liệu thiếu, script
TỰ CHẠY MI thật (m=20 mặc định, --n-imputations để đổi; từ 24/11/2026 bộ gán PMM kiểu 1 tham số bootstrap
`BoGanPMM` thay MICEData của statsmodels) song song với
complete-case — trước đây "MI" trong sensitivity_analysis.py (template do run_g6_auto.py sinh)
chỉ là mean-impute tự khai không phải MI thật.

Đầu ra (tự động vào exports/<study>/):
    G6_table1_descriptive.txt     — Bảng 1 đặc điểm mẫu
    G6_table2_main_outcome.txt    — Kết cục chính (OR/MD + 95%CI) — thiết kế nhị phân/liên tục
    G6_table3_survival.txt        — Cox PH (HR + 95%CI) — thiết kế sống còn (--time/--event)
    G6_km_curve.png               — Đường cong Kaplan-Meier (nếu có matplotlib) — thiết kế sống còn
    G6_table4_multivariate.txt    — Mô hình đa biến (complete-case) — thiết kế nhị phân/liên tục
    G6_table5_multiple_imputation.txt — MI thật (đối chiếu complete-case) — khi có dữ liệu thiếu
    G6_table4_ordinal.txt         — Logistic thứ tự (--outcome-type ordinal)
    G6_table6_sensitivity_linear.txt — OLS nhạy cảm HC3/cụm — nhánh ordinal
    G6_icc_cluster.txt            — ICC(1) + hiệu ứng thiết kế (--cot-cum)
    G6_table1b_proportions.txt    — Tỷ lệ + KTC 95% Wilson (hiệu chỉnh cụm nếu có --cot-cum; --ty-le)
    G6_missing_data_summary.txt   — Tóm tắt dữ liệu thiếu
    G6_analysis_summary.json      — JSON dùng cho agent viet-ban-thao
    G6_analysis_syntax.R          — Script R tái lặp kết quả

Phụ thuộc: pandas, numpy, scipy, statsmodels (pip install scipy statsmodels); thêm lifelines
cho thiết kế sống còn, matplotlib (tuỳ chọn) để vẽ đường cong KM.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import warnings
from datetime import datetime
from pathlib import Path
from statistics import NormalDist
from typing import Any, Iterable

import numpy as np
import pandas as pd

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bien_phai_sinh as BPS  # noqa: E402 — biến phái sinh (F1, 14/11/2026)
import dau_vao_mo_hinh as DV  # noqa: E402 — luật đầu vào chung: mã 0/1, thiếu hạng, sai tên, in p (23/12/2026)
import g5_quality_gate as G5Q  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import gan_theo_loai_bien as GTL  # noqa: E402 — gán dữ liệu thiếu theo loại biến (29/12/2026)
import gate_contract as GC  # noqa: E402
import kiem_them_g6 as KTG  # noqa: E402 — theo dõi tới mốc, dạng tuyến tính (30/12/2026)
import nhom_nhieu_muc as NM  # noqa: E402 — biến nhóm/hiệp biến mã số nhiều mức (23/12/2026)
from bieu_do_chung import p_lien_dong, p_trong_bang  # noqa: E402 — chữ của trị số p

# Gốc repo y khoa — MỐC DUY NHẤT cho exports/<study>/ (checkpoint, artifact, sổ cái, dữ liệu khoá, đầu ra).
# 06/10/2026: bản cũ đọc/ghi exports theo THƯ MỤC ĐANG ĐỨNG nhưng sổ cái/dữ liệu khoá lại theo gốc repo (gate_contract)
# ⇒ chạy từ thư mục khác thì hai nửa lệch nhau. Test cô lập bằng cách vá BASE.
BASE = Path(__file__).resolve().parents[1]
# E4 (14/11/2026): kiểm chéo G6 bằng SPSS + R sau phân tích chính — chỉ khi gọi --kiem-cheo, TƯ VẤN.
TEP_KIEM_CHEO = Path(__file__).resolve().parent / "kiem_cheo_g6.py"
THOI_HAN_KIEM_CHEO = 7200  # giây cho CẢ lượt kiểm chéo (mỗi bước SPSS/R đã có thời hạn riêng trong kiem_cheo_g6.py)
NHAN_MA_KIEM_CHEO = {
    0: "khớp / lệch nhỏ",
    1: "LỆCH hoặc một bước kiểm chéo lỗi — tìm nguyên nhân TRƯỚC khi dùng số",
    2: "không đo được (máy thiếu SPSS/R hoặc chưa đủ đầu vào) — KHÔNG phải «khớp»",
    3: "từ chối (dữ liệu/đặc tả không khớp)",
}


def _thu_muc_de_tai(study: str) -> Path:
    """exports/<study>/ dưới gốc repo (BASE), không theo thư mục làm việc."""
    return BASE / "exports" / study


def chay_kiem_cheo_tu_van(study: str, gate: str) -> int | None:
    """E4 — sau khi G6_analysis_summary.json đã ghi: chạy `kiem_cheo_g6.py chay` (SPSS + R) bằng CHÍNH trình thông
    dịch này, đầu ra chảy thẳng ra màn hình. TƯ VẤN: không đổi mã thoát của phân tích, không đổi trạng thái cổng nào;
    mọi lỗi (thiếu SPSS/R, tiến trình con sập, quá hạn) chỉ IN ra, không ném. Trả mã của kiểm chéo, hoặc None nếu không
    chạy được."""
    print(f"\n{'=' * 60}")
    print("🔁 Kiểm chéo G6 bằng SPSS + R (--kiem-cheo) — TƯ VẤN, không đổi kết quả phân tích hay trạng thái cổng G6")
    try:
        sys.stdout.flush()  # tiến trình con ghi thẳng ra cùng màn hình — không để chữ của hai bên lẫn thứ tự
        kq = subprocess.run(
            [sys.executable, str(TEP_KIEM_CHEO), "chay", "--study", study, "--gate", gate],
            cwd=str(BASE),
            stdin=subprocess.DEVNULL,
            timeout=THOI_HAN_KIEM_CHEO,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print(f"⚠ Kiểm chéo quá {THOI_HAN_KIEM_CHEO} giây — bỏ qua; phân tích chính giữ nguyên")
        return None
    except Exception as e:  # noqa: BLE001 — tư vấn: không bao giờ làm hỏng lượt phân tích chính
        print(f"⚠ Không chạy được kiểm chéo ({type(e).__name__}: {e}) — phân tích chính giữ nguyên")
        return None
    print(
        f"🔁 Kiểm chéo (tư vấn): mã {kq.returncode} — {NHAN_MA_KIEM_CHEO.get(kq.returncode, 'không rõ')}. "
        f"Báo cáo: exports/{study}/{gate}_kiem_cheo.md"
    )
    return kq.returncode

warnings.filterwarnings("ignore")

# ── Kiểm tra thư viện tuỳ chọn ──────────────────────────────────────────────
try:
    from scipy import stats as sp_stats
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False
    print("[CẢNH BÁO] scipy chưa cài — một số kiểm định bị giới hạn. Chạy: pip install scipy")

try:
    import statsmodels.api as sm
    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False
    print("[CẢNH BÁO] statsmodels chưa cài — hồi quy đa biến bị giới hạn. Chạy: pip install statsmodels")

try:
    import lifelines  # noqa: F401  (chỉ để kiểm sự tồn tại; import cụ thể lúc dùng)
    HAS_LIFELINES = True
except ImportError:
    HAS_LIFELINES = False
    print("[CẢNH BÁO] lifelines chưa cài — phân tích sống còn (Cox/KM) bị giới hạn. Chạy: pip install lifelines")

try:
    import matplotlib  # noqa: F401
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


# ════════════════════════════════════════════════════════════════════════════
# 1. TẢI DỮ LIỆU
# ════════════════════════════════════════════════════════════════════════════

def load_data(path: str) -> pd.DataFrame:
    """Đọc CSV hoặc Excel, tự phát hiện định dạng."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Không tìm thấy file dữ liệu: {path}")
    if p.suffix.lower() in (".xlsx", ".xls", ".xlsm"):
        df = pd.read_excel(p)
    else:
        try:
            df = pd.read_csv(p, encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(p, encoding="latin-1")
    print(f"✓ Đọc dữ liệu: {len(df)} hàng × {len(df.columns)} cột từ '{p.name}'")
    return df


# ════════════════════════════════════════════════════════════════════════════
# 2. TỰ PHÁT HIỆN LOẠI BIẾN
# ════════════════════════════════════════════════════════════════════════════

def detect_var_type(series: pd.Series) -> str:
    """Trả về 'binary' | 'continuous' | 'categorical'.

    Vá 2026-07-14: "series.dtype == object" không còn đúng trên pandas 3.x —
    cột chuỗi đọc từ CSV giờ có dtype "str" mới (StringDtype/"str"), không
    phải "object" nữa. Điều kiện cũ khiến cột định danh dạng chữ (vd
    "record_id" = "S001") bị xếp nhầm thành "continuous" rồi crash khi gọi
    scipy.stats.shapiro trên dữ liệu chuỗi. Dùng pandas.api.types.is_numeric_dtype
    — dtype-agnostic, đúng cho mọi phiên bản pandas (object/str/category/bool/
    Int64 nullable…) — thay vì so sánh dtype cụ thể."""
    n_unique = series.dropna().nunique()
    if n_unique == 2:
        return "binary"
    if not pd.api.types.is_numeric_dtype(series):
        return "categorical"
    if n_unique <= 10 and n_unique < series.dropna().count() * 0.05:
        return "categorical"
    return "continuous"


def detect_normality(series: pd.Series) -> bool:
    """Shapiro-Wilk (n<50) hoặc D'Agostino (n≥50). True = phân phối chuẩn."""
    data = series.dropna().values
    if len(data) < 3:
        return False
    if not HAS_SCIPY:
        return True  # giả định chuẩn khi không có scipy
    if len(data) < 50:
        _, p = sp_stats.shapiro(data[:5000])
    else:
        _, p = sp_stats.normaltest(data)
    return p > 0.05


def gan_chuan(series: pd.Series, nguong_do_lech: float | None = None) -> bool:
    """Biến liên tục được trình bày bằng trung bình ± SD (True) hay trung vị [khoảng tứ phân vị] (False).

    `nguong_do_lech` (23/12/2026 — SAP định «theo độ lệch, không theo kiểm định chuẩn»): gần chuẩn khi |độ lệch| dưới
    mốc SAP. Cỡ mẫu vài trăm người thì kiểm định chuẩn bác bỏ cả những phân phối chỉ lệch nhẹ, nên hai cách cho hai
    bảng khác nhau. Không khai ⇒ giữ cách cũ (`detect_normality`)."""
    if nguong_do_lech is None:
        return bool(detect_normality(series)) if HAS_SCIPY else True
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    g1 = PSB.do_lech(series.dropna())
    return g1 is not None and abs(g1) < nguong_do_lech


# ════════════════════════════════════════════════════════════════════════════
# 3. PHÂN TÍCH DỮ LIỆU THIẾU
# ════════════════════════════════════════════════════════════════════════════

def analyze_missingness(df: pd.DataFrame) -> dict:
    """Báo cáo tỷ lệ thiếu cho từng cột."""
    n = len(df)
    # SỬA 2026-09-03 (Workflow đối kháng đa-agent vòng 2, phát hiện MEDIUM): đây là
    # bước ĐẦU TIÊN trong main() (ngay sau load_data()), trước đây n==0 (file --data
    # chỉ có header, có thể do export nhầm từ bước khóa dữ liệu) làm `n_miss / n`
    # ném ZeroDivisionError thô, không có try/except bao quanh ⇒ crash toàn bộ script.
    if n == 0:
        return {"error": "Dataset rỗng (0 dòng) — kiểm tra lại file --data hoặc bước khóa dữ liệu."}
    missing = {}
    for col in df.columns:
        n_miss = df[col].isna().sum()
        pct = n_miss / n * 100
        if pct > 0:
            missing[col] = {"n_missing": int(n_miss), "pct": round(pct, 1)}
    total_complete = int((df.notna().all(axis=1)).sum())
    return {
        "n_total": n,
        "n_complete_cases": total_complete,
        "pct_complete": round(total_complete / n * 100, 1),
        "variables_with_missing": missing,
        "max_missing_pct": max((v["pct"] for v in missing.values()), default=0.0),
        "recommendation": _missing_recommendation(missing, n),
    }


def thieu_bien_phan_tich(df: pd.DataFrame, cot: list) -> dict:
    """Số người đủ dữ liệu trên ĐÚNG các biến của lượt phân tích (22/12/2026). `analyze_missingness` đếm trên mọi cột
    của tệp khoá: tệp có biểu mẫu lặp và trường rẽ nhánh luôn trống ở phần lớn người ⇒ «0/385 người đủ dữ liệu» dù mọi
    biến của mô hình gần đủ — bản thảo không dùng con số đó để nói về độ đầy đủ."""
    cot = [c for c in dict.fromkeys(cot) if c and c in df.columns]
    n = len(df)
    if not cot or not n:
        return {}
    du = int(df[cot].notna().all(axis=1).sum())
    thieu = {c: {"n_missing": int(k), "pct": round(k / n * 100, 1)} for c, k in df[cot].isna().sum().items() if k}
    return {"bien": cot, "n_complete_cases": du, "pct_complete": round(du / n * 100, 1),
            "variables_with_missing": thieu}


def _missing_recommendation(missing: dict, n: int) -> str:
    if not missing:
        return "Không có dữ liệu thiếu — dùng toàn bộ quan sát."
    max_pct = max(v["pct"] for v in missing.values())
    if max_pct < 5:
        return "Thiếu < 5% — Complete Case Analysis chấp nhận được (kiểm MCAR nếu có thể)."
    if max_pct < 20:
        return "Thiếu 5–20% — Xem xét Multiple Imputation (m ≥ 20). [CẦN BIOSTATISTICIAN XÁC NHẬN]"
    return "Thiếu > 20% — Sensitivity analysis best/worst case bắt buộc. [CẦN BIOSTATISTICIAN XÁC NHẬN]"


def _json_safe(obj):
    """Chuyển kiểu numpy/pandas sang JSON thuần để summary không crash.

    SỬA 2026-09-03 (Workflow đối kháng đa-agent vòng 2, phát hiện HIGH): trước đây
    NaN/Inf/-Inf (numpy HAY float thuần) đi thẳng vào json.dumps() mặc định
    (allow_nan=True) — Python ghi ra token `NaN`/`Infinity`/`-Infinity`, KHÔNG hợp lệ
    theo RFC 8259, làm hỏng mọi trình phân tích JSON nghiêm ngặt đọc lại
    G6_analysis_summary.json (file agent viet-ban-thao tiêu thụ). Chặn ở lớp
    sanitize DUY NHẤT này — vá tận gốc là lọc Inf trước khi tính thống kê (xem
    _finite_only), lớp này là hàng rào SAU CÙNG phòng khi giá trị không hữu hạn lọt
    qua từ một nhánh chưa lọc."""
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, tuple):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        f = float(obj)
        return f if np.isfinite(f) else None
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def _finite_only(s: pd.Series) -> tuple[pd.Series, int]:
    """Loại giá trị KHÔNG HỮU HẠN (Inf/-Inf) khỏi một series ĐÃ dropna() — trả về
    series đã lọc + số lượng giá trị bị loại (0 = không có gì bị loại).

    SỬA 2026-09-03 (Workflow đối kháng đa-agent vòng 2, phát hiện HIGH): trước đây
    chỉ .dropna() lọc NaN, không lọc Inf — một giá trị Inf (biến dẫn xuất kiểu
    BMI=cân_nặng/chiều_cao² khi chiều cao=0, hoặc lỗi chuyển đơn vị) làm mean()/std()
    trả inf/nan, lan tới MD/CI/p-value mà KHÔNG có cảnh báo nào — kết quả sai này bị
    ghi thẳng vào báo cáo cạnh dòng "[BÁC SĨ KIỂM TRA]" như thể không có vấn đề gì."""
    if s.empty:
        return s, 0
    finite_mask = np.isfinite(s.astype(float))
    n_dropped = int((~finite_mask).sum())
    return (s[finite_mask], n_dropped) if n_dropped else (s, 0)


# ════════════════════════════════════════════════════════════════════════════
# 4. BẢNG 1 — ĐẶC ĐIỂM MẪU
# ════════════════════════════════════════════════════════════════════════════

def _compare_continuous(a: pd.Series, b: pd.Series) -> dict:
    """t-test hoặc Mann-Whitney tuỳ phân phối. Trả về p, MD (95%CI)."""
    a, b = a.dropna(), b.dropna()
    a, n_inf_a = _finite_only(a)
    b, n_inf_b = _finite_only(b)
    warning = None
    if n_inf_a or n_inf_b:
        warning = (f"Đã loại {n_inf_a + n_inf_b} giá trị Inf/-Inf không hữu hạn trước khi "
                   f"so sánh — kiểm tra dữ liệu nguồn.")
    if len(a) < 2 or len(b) < 2:
        r = {"p": None, "effect": "N/A", "test": "N/A"}
        if warning:
            r["warning"] = warning
        return r
    normal_a = detect_normality(a) if HAS_SCIPY else True
    normal_b = detect_normality(b) if HAS_SCIPY else True
    if normal_a and normal_b and HAS_SCIPY:
        # Vá 2026-07-11 (vòng 8): trước đây ttest_ind() không truyền equal_var → mặc định
        # equal_var=True (Student's, gộp phương sai, giả định 2 nhóm phương sai bằng nhau),
        # NHƯNG SE dựng CI ngay dưới lại là công thức Welch's (không gộp) — 2 giả định phương
        # sai KHÁC NHAU trong CÙNG 1 kết quả (p vs CI có thể mâu thuẫn suy luận khi n1≠n2 hoặc
        # phương sai 2 nhóm lệch nhau). Dùng Welch's cho cả 2 — an toàn hơn, không đòi hỏi giả
        # định phương sai bằng nhau, là mặc định khuyến nghị của thống kê hiện đại.
        t, p = sp_stats.ttest_ind(a, b, equal_var=False)
        md = a.mean() - b.mean()
        v1, v2 = a.std()**2 / len(a), b.std()**2 / len(b)
        se = np.sqrt(v1 + v2)
        # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 22, phát hiện MEDIUM):
        # trước đây dùng z=1.96 cố định cho CI trong khi p ở trên đã dùng bậc tự do
        # Welch-Satterthwaite (nội bộ scipy ttest_ind equal_var=False) — p và CI
        # không cùng phương pháp, có thể mâu thuẫn ở mẫu nhỏ (t_{df,0.975} > 1.96
        # đáng kể khi df nhỏ, vd ≈2.78 ở df≈4 so với 1.96 — CI báo hẹp hơn thực tế,
        # có thể kết luận sai "khác biệt có ý nghĩa" khi CI đúng chuẩn lại chứa 0).
        # Dùng ĐÚNG t-critical theo df Welch-Satterthwaite để nhất quán với p.
        df_ws = (v1 + v2) ** 2 / (v1**2 / (len(a) - 1) + v2**2 / (len(b) - 1))
        t_crit = sp_stats.t.ppf(0.975, df_ws)
        ci = (round(md - t_crit * se, 3), round(md + t_crit * se, 3))
        r = {"p": round(float(p), 4), "effect": f"MD={md:.3f} (95%CI {ci[0]}–{ci[1]})", "test": "Welch's t-test"}
    elif HAS_SCIPY:
        u, p = sp_stats.mannwhitneyu(a, b, alternative="two-sided")
        med_diff = a.median() - b.median()
        r = {"p": round(float(p), 4), "effect": f"Median diff={med_diff:.3f}", "test": "Mann-Whitney"}
    else:
        r = {"p": None, "effect": f"Mean diff={a.mean() - b.mean():.3f}", "test": "basic"}
    if warning:
        r["warning"] = warning
    return r


def kc_hieu_trung_binh_welch(a: pd.Series, b: pd.Series, tron: bool = True) -> tuple | None:
    """KTC 95% Welch của hiệu số trung bình a − b (24/12/2026). Khi phép kiểm là Mann–Whitney, kết quả chỉ có hiệu
    số trung bình trần: bài báo in một ước lượng không kèm độ chính xác (SAMPL, CONSORT 26). None khi không tính được
    (nhóm < 2 người, hai nhóm không dao động, thiếu scipy). `tron=False` ⇒ hai cận chưa làm tròn."""
    if not HAS_SCIPY or len(a) < 2 or len(b) < 2:
        return None
    v1, v2 = a.std() ** 2 / len(a), b.std() ** 2 / len(b)
    if not v1 + v2 > 0:
        return None
    df_ws = (v1 + v2) ** 2 / (v1 ** 2 / (len(a) - 1) + v2 ** 2 / (len(b) - 1))
    md, rong = a.mean() - b.mean(), sp_stats.t.ppf(0.975, df_ws) * np.sqrt(v1 + v2)
    lo, hi = float(md - rong), float(md + rong)
    return (round(lo, 3), round(hi, 3)) if tron else (lo, hi)


def _compare_categorical(col: pd.Series, grp: pd.Series) -> dict:
    """Chi-square hoặc Fisher's exact cho biến phân loại. Quy tắc khai trước: bảng 2×2 có ô mà tần số KỲ VỌNG dưới 5 thì
    dùng Fisher (29/12/2026: bản cũ xét số người QUAN SÁT được, nên ô 3 người ở mẫu lớn chuyển sang Fisher còn ô kỳ vọng
    dưới 5 mà quan sát từ 5 trở lên vẫn chạy χ²); còn lại χ², bảng 2×2 có hiệu chỉnh liên tục Yates."""
    if not HAS_SCIPY:
        return {"p": None, "effect": "N/A", "test": "N/A"}
    ct = pd.crosstab(col, grp)
    if ct.shape[0] < 2:  # 25/12/2026: mọi người cùng một mức thì không có gì để so, χ² bậc tự do 0 trả p = 1
        return {"p": None, "effect": "N/A", "test": KHONG_KIEM_DINH_MOT_MUC}
    if ct.shape == (2, 2):
        _, p, _, ky_vong = sp_stats.chi2_contingency(ct)
        if (ky_vong < 5).any():
            _, p = sp_stats.fisher_exact(ct.values)
            return {"p": round(float(p), 4), "effect": "N/A", "test": "Fisher exact"}
        return {"p": round(float(p), 4), "effect": "N/A", "test": "Chi-square"}
    chi2, p, _, _ = sp_stats.chi2_contingency(ct)
    return {"p": round(float(p), 4), "effect": "N/A", "test": "Chi-square"}


# Chú thích cột p của Bảng 1 RCT (22/11/2026): chuẩn hiện hành là CONSORT 2025 (mục 25 — bảng đặc điểm nền theo nhóm;
# danh mục đối chiếu ở run_g7_auto.CHECKLIST_ITEMS["rct"]); trước ghi «CONSORT 2010». Lý do bỏ kiểm định nền vẫn dẫn bản
# giải thích & chi tiết CONSORT 2010 mục 15 (Moher et al., BMJ 2010, PMID 20332511) — xem docstring dưới.
KHONG_KIEM_DINH_NEN_RCT = "không kiểm định (RCT — CONSORT 2025 mục 25)"

# 22/11/2026 (STARD 2015 mục 21b — biến «chẩn đoán khác» chỉ hỏi ở người KHÔNG có bệnh đích): biến chỉ ghi nhận ở MỘT
# nhóm (logic nhánh của phiếu) thì không có gì để so — chi bình phương trên bảng một cột trả p = 1,0 (bậc tự do 0) và
# Bảng 1 sẽ in «p = 1» như một phép so sánh thật. Không kiểm định, ghi rõ lý do.
KHONG_KIEM_DINH_MOT_NHOM = "không kiểm định (biến chỉ ghi nhận ở một nhóm)"
KHONG_KIEM_DINH_MOT_MUC = "không kiểm định (mọi người cùng một mức)"
KHONG_KIEM_DINH_NEN_SAP = "không kiểm định (bảng mô tả, kế hoạch phân tích không định kiểm định)"  # ≤ 80 ký tự
_BANG_1_SAP = re.compile(r"^\*\*Bảng 1\b.*?(?=^\*\*Bảng |^#|\Z)", re.M | re.S)
_COT_P = re.compile(r"\|\s*(?:(?:giá )?trị (?:số )?)?p(?:[- ]value)?\s*\|", re.I)


def sap_dinh_kiem_nen(study: str) -> bool:
    """SAP đã khoá có định kiểm định đặc điểm nền không: hàng đầu của khung Bảng 1 ở §11 có cột p.

    26/12/2026 (đọc 59 bài như phản biện): 17 bài in p ở Bảng 1; bốn bài chẩn đoán, dự báo in cả khi SAP không có cột
    đó. Bảng mô tả thì không kiểm định (STROBE, bản giải thích, mục 14a, PMID 17941715; CONSORT 2025 mục 25). SAP khoá
    trước ngày này còn định cột p thì vẫn tính: phân tích theo đúng kế hoạch đã khoá. Không đọc được SAP ⇒ không."""
    try:
        sap = (_thu_muc_de_tai(study) / f"G4_A5_SAP_FINAL_{study}.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    khoi = _BANG_1_SAP.search(sap)
    dau = re.search(r"^\|.*$", khoi[0], re.M) if khoi else None
    return bool(dau and _COT_P.search(dau[0]))


def _so_nhom_co_du_lieu(grp_data: dict) -> int:
    """Số nhóm có ít nhất một giá trị không thiếu của biến."""
    return sum(1 for s in grp_data.values() if s.notna().any())


def table1_descriptive(df: pd.DataFrame, group_col: str, vars_: list, kiem_dinh_nen: bool = True,
                       nguong_do_lech: float | None = None, nhieu_muc: Iterable[str] = (),
                       cot_tong: str | None = None, thu_tu: Iterable[str] = (),
                       ly_do_khong_kiem: str = KHONG_KIEM_DINH_NEN_RCT, bien_dem: Iterable[str] = ()) -> dict:
    """Tạo Bảng 1 đặc điểm mẫu theo nhóm.

    `bien_dem`: biến ghi bằng SỐ thật ở phiếu (không phải mã lựa chọn). Ít mức nên bảng in phân bố từng mức như biến
    phân loại, kèm trung vị và tứ phân vị ở khoá `trung_vi` (30/12/2026: SAP §2 hứa «trung vị (tứ phân vị) và phân bố số
    thuốc», G6 chỉ in phân bố mà bản thảo vẫn ghi «theo kế hoạch phân tích»).

    `nhieu_muc`: biến mà phiếu có từ ba lựa chọn; mẫu chỉ gặp hai thì vẫn kể đủ các mức có người kèm số của từng mức
    (25/12/2026: bảng từng in «Nơi phỏng vấn | 5 (25,0%)», không nói đếm nơi nào và người còn lại ở đâu).

    `cot_tong`: tên của một cột thêm gồm MỌI người (người chưa xếp được vào cột nào vẫn nằm ở cột này); `thu_tu`: thứ
    tự cột khi khác thứ tự mã nhóm (25/12/2026: bảng người mất dấu cạnh người đủ hai lần đo). Phép kiểm chỉ xét các
    nhóm thật, không bao giờ xét cột tổng.

    `kiem_dinh_nen=False` (RCT — VÁ 04/10/2026, điều phối G4→G6): KHÔNG kiểm định ý nghĩa khác biệt đặc điểm nền giữa
    các nhóm ngẫu nhiên hoá — khác biệt nền trong RCT là do ngẫu nhiên theo định nghĩa, p-value nền vô nghĩa và gây
    hiểu sai (CONSORT 2010 giải thích & chi tiết, mục 15; Moher et al., BMJ 2010, PMID 20332511). SAP RCT do G4 sinh
    đã bỏ cột p ở Bảng 1; phân tích phải theo đúng SAP. `ly_do_khong_kiem`: câu ghi ở mỗi hàng khi không kiểm định."""
    nhom_that = sorted(df[group_col].dropna().unique())
    thuoc = {g: df[group_col] == g for g in nhom_that}
    if cot_tong:
        thuoc[cot_tong] = pd.Series(True, index=df.index)
    groups = [g for g in (list(thu_tu) or list(thuoc)) if g in thuoc]
    trong_bang = pd.Series(False, index=df.index)
    for g in groups:
        trong_bang |= thuoc[g]
    rows = []
    for var in vars_:
        if var == group_col or var not in df.columns:
            continue
        vtype = detect_var_type(df[var])
        if vtype == "binary" and var in nhieu_muc:
            vtype = "categorical"
        row = {"variable": var, "type": vtype, "n_thieu": int(df.loc[trong_bang, var].isna().sum())}
        grp_data = {g: df.loc[thuoc[g], var] for g in groups}
        so_sanh = {g: grp_data[g] for g in nhom_that if g in grp_data}
        if vtype == "binary":
            # 22/12/2026 (diễn tập C1a/BTM): mức được đếm lấy trên CẢ CỘT và ghi vào hàng. Lấy mức lớn nhất của từng
            # nhóm thì nhóm chỉ có mức 0 (vd không ca tử vong) in ra «50 (100.0%)»; không ghi mức thì «gioi 187 (48.6%)»
            # không biết là nam hay nữ. max() dựng sẵn vì ExtensionArray của pandas không có .max().
            row["muc_dem"] = max(df[var].dropna().unique())
        if vtype == "continuous":
            # 23/12/2026 (đọc như phản biện): huyết áp ban đầu in «151,82 ± 12,92» ở nhóm này mà «151,00 [140–159]» ở
            # nhóm kia, người đọc không so được. Một biến một cách trình bày: mọi nhóm gần chuẩn mới dùng trung bình.
            cac_nhom = [_finite_only(grp_data[g].dropna())[0] for g in groups]
            normal = all(gan_chuan(x, nguong_do_lech) for x in cac_nhom if not x.empty)
            # 26/12/2026 (đọc bài bệnh–chứng như phản biện): số ngày dùng thuốc in «0 [0–0]» ở cả hai cột, người đọc
            # không biết nhóm nào dùng nhiều hơn ⇒ kể thêm số người có giá trị khác giá trị chung đó
            moc = {q for x in cac_nhom if not x.empty for q in x.quantile([.25, .5, .75])}
            chung = min(moc) if len(moc) == 1 and not normal else None
            co_khac = chung is not None and any((x != chung).any() for x in cac_nhom)
            for g in groups:
                s = grp_data[g].dropna()
                # SỬA 2026-09-03 (Workflow đối kháng đa-agent vòng 2, phát hiện HIGH):
                # một biến nền chỉ được ghi nhận ở MỘT nhánh (quy trình thu thập khác
                # nhau giữa 2 nhóm/site) khiến nhóm còn lại s rỗng — trước đây
                # detect_normality([])/s.mean() trên series rỗng crash hoặc trả NaN
                # âm thầm. Cùng đợt: lọc Inf/-Inf (biến dẫn xuất lỗi, vd BMI khi chiều
                # cao=0) trước khi tính mean/std — trước đây không lọc, Inf lan vào
                # Bảng 1 mà không cảnh báo.
                if s.empty:
                    row[f"grp_{g}"] = "N/A (0 quan sát)"
                    continue
                s, n_inf = _finite_only(s)
                if s.empty:
                    row[f"grp_{g}"] = "N/A (toàn bộ giá trị không hữu hạn)"
                    continue
                if normal:
                    row[f"grp_{g}"] = f"{s.mean():.2f} ± {s.std():.2f}"
                else:
                    row[f"grp_{g}"] = f"{s.median():.2f} [{s.quantile(.25):.2f}–{s.quantile(.75):.2f}]"
                    if co_khac:
                        khac = int((s != chung).sum())
                        row[f"grp_{g}"] += f"; khác {chung:g}: {khac} ({khac / len(s) * 100:.1f}%)"
                if n_inf:
                    row[f"grp_{g}"] += f" (⚠loại {n_inf} giá trị Inf)"
            if not kiem_dinh_nen:
                row["test"] = ly_do_khong_kiem
            elif len(so_sanh) == 2 and _so_nhom_co_du_lieu(so_sanh) < 2:
                row["test"] = KHONG_KIEM_DINH_MOT_NHOM
            elif len(so_sanh) == 2 and HAS_SCIPY:
                comp = _compare_continuous(*so_sanh.values())
                row["p"] = comp["p"]
                row["test"] = comp["test"]
        elif vtype in ("binary", "categorical"):
            for g in groups:
                s = grp_data[g].dropna()
                if vtype == "binary":
                    # SỬA 2026-09-03 (Workflow đối kháng đa-agent vòng 2, phát hiện HIGH):
                    # trước đây max(s.dropna().unique()) trên s RỖNG (biến chỉ được ghi
                    # nhận ở MỘT nhánh — vd cờ bệnh đồng mắc, giới tính) ném ValueError
                    # ('max() arg is an empty sequence') thô, không try/except.
                    if s.empty:
                        row[f"grp_{g}"] = "N/A (0 quan sát)"
                        continue
                    n1 = int((s == row["muc_dem"]).sum())
                    row[f"grp_{g}"] = f"{n1} ({n1/len(s)*100:.1f}%)"
                else:
                    if s.empty:  # thẩm định #277 (V2): nhóm thiếu toàn bộ biến này — ghi rõ như nhánh nhị phân/liên tục
                        row[f"grp_{g}"] = "N/A (0 quan sát)"
                        continue
                    # 24/12/2026 (đọc bài dự báo): mức xếp theo số người nên NYHA in «III; IV; II; I», và mức không có
                    # người ở một nhóm biến mất khỏi ô ⇒ mọi nhóm cùng đủ mức, cùng thứ tự của mức
                    counts = s.value_counts().reindex(_thu_tu_muc(df[var]), fill_value=0)
                    row[f"grp_{g}"] = "; ".join(f"{k}: {v}({v/len(s)*100:.0f}%)" for k, v in counts.items())
                    if var in bien_dem and pd.api.types.is_numeric_dtype(s):
                        row.setdefault("trung_vi", {})[str(g)] = (
                            f"{s.median():.2f} [{s.quantile(.25):.2f}–{s.quantile(.75):.2f}]")
            if not kiem_dinh_nen:
                row["test"] = ly_do_khong_kiem
            elif len(so_sanh) == 2 and _so_nhom_co_du_lieu(so_sanh) < 2:
                row["test"] = KHONG_KIEM_DINH_MOT_NHOM
            elif len(so_sanh) == 2 and HAS_SCIPY:
                comp = _compare_categorical(df[var], df[group_col])
                row["p"] = comp["p"]
                row["test"] = comp["test"]
        rows.append(row)

    # Tổng số mỗi nhóm
    n_per_group = {g: int(thuoc[g].sum()) for g in groups}
    return {"groups": [str(g) for g in groups], "n_per_group": n_per_group, "rows": rows,
            **({"cot_tong": cot_tong} if cot_tong else {})}


def _thu_tu_muc(cot: pd.Series) -> list:
    """Các mức có người của một biến phân loại theo thứ tự tự nhiên: số tăng dần, chữ theo thứ tự chữ cái; biến kiểu
    Categorical có thứ tự khai trước thì theo thứ tự đó."""
    co = list(cot.dropna().unique())
    if isinstance(cot.dtype, pd.CategoricalDtype):
        return [k for k in cot.cat.categories if k in set(co)]
    return sorted(co, key=lambda k: (0, float(k), "") if isinstance(k, (int, float, np.number)) else (1, 0.0, str(k)))


# ════════════════════════════════════════════════════════════════════════════
# 5. KẾT CỤC CHÍNH — So sánh 2 nhóm
# ════════════════════════════════════════════════════════════════════════════

# 16/11/2026 (giả lập trọn vòng 8 thiết kế — bệnh–chứng): lấy mẫu THEO tình trạng bệnh ⇒ tỷ lệ «ca» trong từng nhóm
# phơi nhiễm do người nghiên cứu ấn định (tỷ lệ ca:chứng), nên hiệu số/tỷ số nguy cơ KHÔNG ước lượng được — chỉ OR có
# nghĩa. Engine từng ghi «Risk difference» vào Bảng 2 của đề tài bệnh–chứng và người diễn giải có thể chép nó như nguy
# cơ tuyệt đối.
HIEU_SO_KHONG_AP_DUNG_BENH_CHUNG = (
    "Thiết kế bệnh–chứng: lấy mẫu theo tình trạng bệnh nên hiệu số nguy cơ KHÔNG ước lượng được — chỉ báo OR "
    "(odds phơi nhiễm ở nhóm bệnh so với nhóm chứng)")


def bo_hieu_so_benh_chung(res: dict) -> dict:
    """Gỡ hiệu số nguy cơ (kể cả bản hiệu chỉnh cụm) khỏi kết quả kết cục chính của đề tài bệnh–chứng, ghi lý do."""
    if not isinstance(res, dict) or res.get("error") or res.get("outcome_type") != "binary":
        return res
    ra = {k: v for k, v in res.items()
          if k not in ("risk_diff", "risk_diff_ci_95", "risk_diff_ci_method", "risk_diff_ci_ten", "day_du",
                       "risk_diff_it_bien_co")}
    if isinstance(ra.get("cum"), dict):
        ra["cum"] = {k: v for k, v in ra["cum"].items()
                     if k not in ("risk_diff_cum", "risk_diff_ci_95_cum", "p_rd_cum", "day_du_rd")}
    ra["hieu_so_khong_ap_dung"] = HIEU_SO_KHONG_AP_DUNG_BENH_CHUNG
    return ra


# 24/12/2026 (đọc bài bệnh–chứng như phản biện): Bảng 1 và câu kết quả chính chia theo PHƠI NHIỄM, in «146/468 (31,2%)
# mắc bệnh ở nhóm không phơi nhiễm» — tỷ lệ đó do người nghiên cứu ấn định khi chọn hai chứng cho một ca. STROBE mục 14a
# và 15 (bản bệnh–chứng) đòi đặc điểm và phơi nhiễm theo nhóm CA và nhóm CHỨNG; khung bảng của đề cương và SAP cũng vậy.
CA_BENH, NHOM_CHUNG = "ca bệnh", "chứng"
KHONG_KIEM_DINH_GHEP_CAP = "không kiểm định (ca và chứng ghép cặp cá thể)"


def dem_tu_doi_chung(df: pd.DataFrame, bo_ghep: str | None, ten: dict | None) -> dict | None:
    """Thiết kế tự đối chứng khai ở G1 (`bien_the_thiet_ke.tu_doi_chung`): tên gọi của người và của dòng dữ liệu, kèm số
    NGƯỜI và số DÒNG của lượt này. 24/12/2026 (đọc trọn bài ca bắt chéo): 298 người bệnh × 3 cửa sổ in thành «894 người
    được phân tích». Không khai, hoặc lượt chạy không có cột mã người ⇒ None."""
    if not ten or not bo_ghep or bo_ghep not in df.columns:
        return None
    return {**ten, "bo_ghep": bo_ghep, "n_nguoi": int(df[bo_ghep].nunique()), "n_dong": int(len(df))}


def ly_do_khong_kiem_ghep(tu_doi_chung: dict | None = None) -> str:
    """Lý do Bảng 1 không kiểm định khi dữ liệu có bộ ghép: phép kiểm hai mẫu độc lập bỏ qua bộ ghép."""
    return (f"không kiểm định (các {tu_doi_chung['dong']} của cùng một người)" if tu_doi_chung
            else KHONG_KIEM_DINH_GHEP_CAP)


def theo_tinh_trang_benh(df: pd.DataFrame, outcome: str, group: str, vars_: list, ghep_ca_the: bool = False,
                         nguong_do_lech: float | None = None, tu_doi_chung: dict | None = None,
                         kiem_dinh_nen: bool = True) -> dict | None:
    """Đề tài bệnh–chứng: `table1` (phơi nhiễm rồi các biến nền, theo nhóm ca bệnh/chứng, khuôn `bang1_cho_tom_tat`) và
    `phoi_nhiem` (số, mẫu số, phần trăm người ở mức phơi nhiễm trong từng nhóm; chỉ khi phơi nhiễm có hai mức). Mức phơi
    nhiễm là nhóm thứ hai của kết quả thô (`groups[1]`) để cùng chiều với OR. Kết cục không có đúng hai mức ⇒ None.

    `tu_doi_chung` (`dem_tu_doi_chung`): mỗi người là đối chứng của chính mình ⇒ hai cột là hai loại cửa sổ, chỉ mang
    phơi nhiễm và các biến ĐỔI theo cửa sổ; đặc điểm không đổi của người bệnh ra bảng riêng một cột `dac_diem_nguoi`,
    đếm theo người (24/12/2026: tuổi, giới của cùng 298 người từng in hai cột giống hệt nhau, «ca» và «chứng»).
    `kiem_dinh_nen`: SAP có định cột p ở Bảng 1 không (`sap_dinh_kiem_nen`)."""
    if outcome not in df.columns or group not in df.columns:
        return None
    muc_kc = sorted(df[outcome].dropna().unique())
    if len(muc_kc) != 2:
        return None
    ten_ca, ten_chung = (tu_doi_chung["ca"], tu_doi_chung["chung"]) if tu_doi_chung else (CA_BENH, NHOM_CHUNG)
    d = df.loc[df[outcome].notna()]
    d = d.assign(_ca_chung=[ten_ca if v == muc_kc[1] else ten_chung for v in d[outcome]])
    bien = [group, *[v for v in vars_ if v not in (group, outcome)]]
    khong_doi: list = []
    if tu_doi_chung:
        theo_nguoi = d.groupby(tu_doi_chung["bo_ghep"])
        khong_doi = [v for v in bien if v != group and bool((theo_nguoi[v].nunique() <= 1).all())]
        bien = [v for v in bien if v not in khong_doi]
    t1 = table1_descriptive(d, "_ca_chung", bien, kiem_dinh_nen=kiem_dinh_nen and not ghep_ca_the,
                            nguong_do_lech=nguong_do_lech, ly_do_khong_kiem=KHONG_KIEM_DINH_NEN_SAP)
    if ghep_ca_the:  # phép kiểm hai mẫu độc lập bỏ qua bộ ghép; so sánh nằm ở mô hình có điều kiện
        for r in t1["rows"]:
            r["test"] = ly_do_khong_kiem_ghep(tu_doi_chung)
    ra = {"ket_cuc": outcome, "bien_phoi_nhiem": group, "table1": bang1_cho_tom_tat(t1)}
    if khong_doi:
        nguoi = theo_nguoi[khong_doi].first().assign(_nhom_bang1=NHOM_TOAN_BO)
        ra["dac_diem_nguoi"] = bang1_cho_tom_tat(table1_descriptive(nguoi, "_nhom_bang1", khong_doi,
                                                                    nguong_do_lech=nguong_do_lech))
    muc_pn = sorted(d[group].dropna().unique())
    if len(muc_pn) == 2:
        dem = {}
        for ten in (ten_ca, ten_chung):
            s = d.loc[d["_ca_chung"] == ten, group].dropna()
            k = int((s == muc_pn[1]).sum())
            dem[ten] = {"n": int(len(s)), "events": k, "pct": round(k / len(s) * 100, 1) if len(s) else None}
        ra["phoi_nhiem"] = {"muc": _ma_gon(muc_pn[1]), "nhom": dem}
    return ra


# 05/12/2026 (Đ6 — mở rộng G6-AUTO-12, NTC-G6-5; bác sĩ duyệt phương án (b)): kết cục nhị phân chính của thử nghiệm/
# thuần tập (nguy cơ tích luỹ) báo số cần điều trị/phơi nhiễm để thêm hoặc bớt MỘT biến cố. Người diễn giải từng tự tính
# 1/hiệu số rồi làm tròn GẦN NHẤT, không ai đối chiếu được với tệp kết quả. Quy tắc: NNT = 1/|hiệu số nguy cơ| làm tròn
# LÊN số nguyên (Laupacis 1988, PMID 3374545; Altman 1998, BMJ 317:1309, PMID 9804726); KTC 95% của NNT = nghịch đảo hai
# cận KTC hiệu số, CHỈ khi KTC đó không chứa 0 — chứa 0 thì KTC của NNT đi qua vô cực, không báo một NNT điểm (Altman
# 1998). Có ước lượng theo cụm ⇒ dùng hiệu số + KTC theo cụm (KTC thô bỏ qua tương quan trong cụm).
#: giả thuyết so với biên (G3 `hypothesis_type`) — không tính NNT
GIA_THUYET_SO_VOI_BIEN = ("non_inferiority", "equivalence")
NNT_KHONG_BAO = ("KTC 95% của hiệu số nguy cơ chứa 0 — không báo NNT điểm (KTC của NNT đi qua vô cực, báo dạng "
                 "«NNTB … → vô cực → NNTH …»; Altman 1998, PMID 9804726)")


def them_nnt(res: dict) -> dict:
    """Thêm `nnt` (⌈1/|hiệu số|⌉), `nnt_chinh_xac` (1/|hiệu số|, bốn lẻ), `nnt_ci_95` (1/|cận xa|, 1/|cận gần|, một lẻ),
    `nnt_tu` ("cum"/"tho") khi KTC 95% của hiệu số nguy cơ không chứa 0; chứa 0 ⇒ chỉ `nnt_ghi_chu`. Không gán
    NNTB/NNTH: engine không biết nhóm nào là can thiệp, kết cục là lợi hay hại — người diễn giải gọi tên theo bối
    cảnh."""
    if not isinstance(res, dict) or res.get("error") or res.get("outcome_type") != "binary":
        return res
    cum = res.get("cum") if isinstance(res.get("cum"), dict) else {}
    if cum.get("khong_ktc"):  # có cụm mà không ước lượng được phương sai: không lùi về KTC giả định độc lập
        return {**res, "nnt_ghi_chu": f"không có KTC của hiệu số nguy cơ — {cum['khong_ktc']}"}
    if cum.get("risk_diff_ci_95_cum") and cum.get("risk_diff_cum") is not None:
        rd, kc, nguon = cum["risk_diff_cum"], cum["risk_diff_ci_95_cum"], "cum"
    elif res.get("risk_diff_ci_95") and res.get("risk_diff") is not None:
        rd, kc, nguon = res["risk_diff"], res["risk_diff_ci_95"], "tho"
    else:
        return res
    if nguon == "tho" and (dd := res.get("day_du") or {}).get("risk_diff_ci_95"):
        rd, kc = dd["risk_diff"], dd["risk_diff_ci_95"]  # 30/12/2026: cận NNT từng lấy nghịch đảo của số đã làm tròn
    lo, hi = float(kc[0]), float(kc[1])
    ra = dict(res)
    if lo <= 0 <= hi or not rd:
        ra["nnt_ghi_chu"] = NNT_KHONG_BAO
        return ra
    gan, xa = sorted((abs(lo), abs(hi)))
    ra["nnt"] = math.ceil(round(1 / abs(float(rd)), 9))
    ra["nnt_chinh_xac"] = round(1 / abs(float(rd)), 4)  # 4 lẻ: người viết chép 1 hay 2 lẻ đều so được
    ra["nnt_ci_95"] = (round(1 / xa, 1), round(1 / gan, 1))
    ra["nnt_tu"] = nguon
    return ra


def dong_nnt(res: dict) -> str:
    """Dòng NNT cho Bảng 2 (rỗng khi không có gì để báo)."""
    if res.get("nnt") is not None:
        a, b = res["nnt_ci_95"]
        tu = " — từ hiệu số theo cụm" if res.get("nnt_tu") == "cum" else ""
        return (f"  NNT = {res['nnt']} (1/|hiệu số nguy cơ| = {res['nnt_chinh_xac']}, làm tròn lên; 95%CI {a}–{b})"
                f"{tu} — Altman 1998, PMID 9804726\n")
    if res.get("nnt_ghi_chu"):
        return f"  NNT: không báo — {res['nnt_ghi_chu']}\n"
    return ""


# 23/11/2026 (G7 phát hiện G6 lệch SAP ở thử nghiệm không kém hơn): SAP §4 khai «Hiệu tỷ lệ (risk difference) + 95%CI
# (Newcombe)» nhưng engine luôn tính KTC Wald và không ghi tên phương pháp — kết luận không kém hơn đọc VỊ TRÍ cận KTC
# so với biên Δ, nên đổi phương pháp KTC có thể đổi kết luận. Nay: SAP khai phương pháp nào, đặc tả G6 truyền đúng
# phương pháp đó (`--kc-hieu-so`), tóm tắt ghi mã + tên phương pháp; phương pháp ngoài danh sách ⇒ LỖI (không tự lùi
# về Wald). Cầu nối R/SPSS tính lại cùng phương pháp; g6_quality_gate G6-AUTO-09 (phần lượt chạy) đối chiếu SAP
# ↔ tóm tắt.
KC_HIEU_SO = {
    "wald": "Wald (xấp xỉ chuẩn, z = 1,96)",
    "newcombe": "Newcombe hybrid score — ghép hai khoảng Wilson không hiệu chỉnh liên tục (Newcombe 1998, "
                "phương pháp 10; PMID 9595617)",
}
_Z_975 = NormalDist().inv_cdf(0.975)


def _khoang_wilson(e: int, n: int, z: float) -> tuple[float, float]:
    """Khoảng tin cậy Wilson (score, không hiệu chỉnh liên tục) của tỷ lệ e/n — thành phần của KTC Newcombe."""
    p = e / n
    tam = 2 * n * p + z * z
    ban_kinh = z * math.sqrt(z * z + 4 * n * p * (1 - p))
    mau = 2 * (n + z * z)
    return (tam - ban_kinh) / mau, (tam + ban_kinh) / mau


def kc_hieu_so_newcombe(e1: int, n1: int, e0: int, n0: int, z: float = _Z_975) -> tuple[float, float]:
    """KTC của hiệu p1 − p0 theo Newcombe hybrid score (phương pháp 10, Stat Med 1998;17:873–90, PMID 9595617).

    L = d − √((p1 − l1)² + (u0 − p0)²), U = d + √((u1 − p1)² + (p0 − l0)²) với (l, u) là khoảng Wilson từng nhóm.
    Kiểm bằng ví dụ của chính bài gốc (bảng II): 56/70 − 48/80 ⇒ 0,0524 đến 0,3339; 9/10 − 3/10 ⇒ 0,1705 đến 0,8090.
    Khác Wald: không vượt ra ngoài [−1, 1] và vẫn tính được khi một nhóm 0 % hoặc 100 % biến cố."""
    if n1 <= 0 or n0 <= 0:
        raise ValueError("KTC Newcombe cần mỗi nhóm n > 0")
    p1, p0 = e1 / n1, e0 / n0
    l1, u1 = _khoang_wilson(e1, n1, z)
    l0, u0 = _khoang_wilson(e0, n0, z)
    d = p1 - p0
    return d - math.sqrt((p1 - l1) ** 2 + (u0 - p0) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p0 - l0) ** 2)


#: 23/11/2026 — phương pháp biến cố hiếm G6 TỰ CHẠY khi rào EPV chặn hồi quy logistic (mã khớp g4_quality_gate.
#: BIEN_CO_HIEM mục «G6 tự chạy»). Firth: tự chạy từ 23/11/2026 (chiều) — firth_logistic_model, đối chiếu R logistf.
BIEN_CO_HIEM_G6 = {
    "mo_ta_chinh_xac": "mô tả số biến cố từng nhóm + KTC chính xác Clopper–Pearson + p chính xác Fisher",
    "firth": "hồi quy logistic Firth (hợp lý phạt Jeffreys; KTC hợp lý phạt hồ sơ; p kiểm định tỷ số hợp lý phạt)",
    # 30/11/2026 (C1a): thiết kế có cụm — KTC hợp lý phạt coi quan sát độc lập ⇒ bootstrap lấy mẫu lại cả cụm
    "firth_bootstrap_cum": ("hồi quy logistic Firth (hợp lý phạt Jeffreys) với KTC bootstrap theo cụm (lấy mẫu lại cả "
                            "cụm có hoàn lại, KTC bách phân vị; p bootstrap hai phía)"),
    # 23/11/2026: bệnh–chứng ghép cặp cá thể — phương pháp KHÔNG điều kiện ở trên bỏ qua bộ ghép ⇒ dùng bản có điều kiện
    "firth_dk": ("hồi quy logistic có điều kiện có phạt Firth theo bộ ghép (Heinze–Puhr; KTC hợp lý phạt hồ sơ; p kiểm "
                 "định tỷ số hợp lý phạt)"),
}
#: 23/11/2026 — bệnh–chứng ghép cặp cá thể: OR thô của Bảng 2 là OR KHÔNG điều kiện (bỏ qua bộ ghép) — chỉ mô tả.
GHI_CHU_OR_THO_GHEP_CA_THE = ("OR thô ở bảng này KHÔNG điều kiện (bỏ qua bộ ghép) — chỉ để mô tả; ước lượng chính là "
                              "OR có điều kiện theo bộ ghép ở bảng mô hình có điều kiện (thô và hiệu chỉnh)")
#: phương pháp biến cố hiếm KHÔNG điều kiện (mo_ta_chinh_xac, firth) áp lên dữ liệu ghép cá thể là bỏ qua bộ ghép
LOI_BIEN_CO_HIEM_GHEP_CA_THE = ("dữ liệu ghép cặp cá thể: phương pháp biến cố hiếm KHÔNG điều kiện bỏ qua bộ ghép, làm "
                                "lệch ước lượng — SAP §5 của thiết kế ghép cặp cá thể khai hồi quy logistic có điều "
                                "kiện có phạt Firth (firth_dk)")
#: firth_dk là bản CÓ ĐIỀU KIỆN — cần mã bộ ghép
LOI_FIRTH_DK_KHONG_BO_GHEP = ("firth_dk (hồi quy logistic có điều kiện có phạt Firth) chỉ dùng cho dữ liệu ghép cặp cá "
                              "thể — đặc tả phải khai bo_ghep")
#: phân vị χ²(1) 0,95 — ngưỡng của KTC hợp lý hồ sơ 95 % (2·(ℓ*max − ℓ*hồ sơ) = 3,8415)
_CHI2_1_95 = 3.841458820694124


def _hop_ly_phat(X: np.ndarray, y: np.ndarray, b: np.ndarray) -> float:
    """Log hợp lý có phạt Jeffreys của hồi quy logistic: ℓ*(β) = ℓ(β) + ½·log|X'WX| (Firth 1993)."""
    eta = X @ b
    ll = float(np.sum(-y * np.logaddexp(0.0, -eta) - (1.0 - y) * np.logaddexp(0.0, eta)))
    p = 1.0 / (1.0 + np.exp(-eta))
    dau, logdet = np.linalg.slogdet(X.T @ (X * (p * (1.0 - p))[:, None]))
    return ll + 0.5 * logdet if dau > 0 else -math.inf


def _firth_toi_uu(X: np.ndarray, y: np.ndarray, co_dinh: dict | None = None, b0: np.ndarray | None = None,
                  so_vong: int = 500, dung: float = 1e-10) -> tuple[np.ndarray, float, bool]:
    """Cực đại ℓ* bằng Newton–Raphson trên điểm số đã sửa của Firth U*(β) = X'(y − p + h(½ − p)), h = đường chéo ma
    trận mũ W^½X(X'WX)⁻¹X'W^½ (U* là gradient ĐÚNG của ℓ* với liên kết logit); bước giới hạn 5 và chia đôi khi ℓ*
    giảm — như logistf. `co_dinh` {j: giá trị} giữ cố định hệ số j (hồ sơ / mô hình rút gọn) — mức phạt vẫn tính trên
    TOÀN ma trận thiết kế, như logistf. Trả (β, ℓ*, hội tụ?)."""
    co_dinh = co_dinh or {}
    b = np.zeros(X.shape[1]) if b0 is None else np.array(b0, dtype=float)
    for j, v in co_dinh.items():
        b[j] = v
    tu_do = [j for j in range(X.shape[1]) if j not in co_dinh]
    l_cu = _hop_ly_phat(X, y, b)
    for _ in range(so_vong):
        p = 1.0 / (1.0 + np.exp(-(X @ b)))
        w = p * (1.0 - p)
        thong_tin = X.T @ (X * w[:, None])
        h = np.einsum("ij,jk,ik->i", X, np.linalg.inv(thong_tin), X) * w
        diem = (X.T @ (y - p + h * (0.5 - p)))[tu_do]
        buoc = np.linalg.solve(thong_tin[np.ix_(tu_do, tu_do)], diem)
        lon = float(np.max(np.abs(buoc)))
        if lon > 5.0:
            buoc *= 5.0 / lon
        for _chia in range(40):
            moi = b.copy()
            moi[tu_do] += buoc
            l_moi = _hop_ly_phat(X, y, moi)
            if l_moi >= l_cu - 1e-12:
                break
            buoc /= 2.0
        b, l_cu = moi, l_moi
        if float(np.max(np.abs(buoc))) < dung and float(np.max(np.abs(diem))) < dung:
            return b, l_cu, True
    return b, l_cu, False


def _firth_ktc_ho_so(X: np.ndarray, y: np.ndarray, b: np.ndarray, l_max: float, j: int, se: float) -> list:
    """KTC 95 % hợp lý phạt HỒ SƠ của hệ số j: nghiệm của 2·(ℓ*max − ℓ*_j(b)) = χ²(1)0,95, ℓ*_j(b) = cực đại ℓ* khi
    β_j = b (các hệ số còn lại tối ưu lại; mức phạt trên toàn ma trận — Heinze & Schemper 2002, PMID 12210625).
    Không tìm được cận trong 60 bước mở rộng ⇒ None ở cận đó (không đoán)."""
    return _ktc_ho_so_phat(lambda cd, b0: _firth_toi_uu(X, y, cd, b0), b, l_max, j, se)


def _ktc_ho_so_phat(toi_uu, b: np.ndarray, l_max: float, j: int, se: float) -> list:
    """KTC 95 % hợp lý phạt hồ sơ cho MỌI mô hình phạt Firth: `toi_uu(co_dinh, b0)` ⇒ (β, ℓ*, hội tụ?) với hệ số j cố
    định. Nghiệm của 2·(ℓ*max − ℓ*_j(v)) = χ²(1)0,95 hai phía β̂_j; không tìm được trong 60 bước mở rộng ⇒ None."""
    from scipy.optimize import brentq  # noqa: PLC0415

    def f(v: float) -> float:
        return 2.0 * (l_max - toi_uu({j: v}, b)[1]) - _CHI2_1_95

    buoc = se if math.isfinite(se) and se > 0 else 1.0
    can = []
    for huong in (-1.0, 1.0):
        xa = b[j] + huong * 2.0 * buoc
        for _ in range(60):
            if f(xa) > 0:
                break
            xa += huong * buoc
        else:
            can.append(None)
            continue
        a, c = (xa, b[j]) if huong < 0 else (b[j], xa)
        can.append(float(brentq(f, a, c, xtol=1e-12)))
    return can


def firth_logistic_model(df: pd.DataFrame, outcome_col: str, group_col: str, covariates: list,
                         cluster_col: str | None = None, *, nhom_gia: dict | None = None) -> dict:
    """Phương pháp biến cố hiếm «firth» (SAP §5, khi rào EPV chặn hồi quy logistic — 23/11/2026): hồi quy logistic
    hợp lý phạt Jeffreys (Firth 1993, Biometrika 80:27–38, doi:10.1093/biomet/80.1.27; Heinze & Schemper 2002, Stat Med
    21:2409–19, PMID 12210625) trên CÙNG ma trận thiết kế với multivariate_model (kết cục + nhóm + hiệp biến, biến giả
    drop_first, cùng complete-case). OR = exp(β); KTC 95 % hợp lý phạt hồ sơ; p theo kiểm định tỷ số hợp lý phạt
    (2·(ℓ*max − ℓ*|β_j = 0) ~ χ²(1)) — đúng các đại lượng logistf(pl = TRUE) của R in ra.
    Có cụm ⇒ LỖI: KTC hợp lý phạt coi quan sát độc lập (chay_sap_g6 `kiem` chặn từ khâu đặc tả); thiết kế cụm dùng
    firth_bootstrap_cum_model (30/11/2026).
    `nhom_gia` (23/12/2026, mọi hàm mô hình): biến nhóm PHÂN LOẠI — {tham_chieu, muc, ten} của `mo_rong_bien_gia`; các
    biến giả thay cột nhóm trong mô hình, kết quả thêm khối `nhom_phan_loai` (từng cặp + kiểm định chung)."""
    ten = BIEN_CO_HIEM_G6["firth"]
    if cluster_col:
        return {"phuong_phap": "firth", "ten": ten, "error": f"thiết kế cụm («{cluster_col}»): KTC hợp lý phạt của "
                "Firth coi quan sát độc lập (bỏ qua cụm) — SAP thiết kế cụm khai «firth_bootstrap_cum» (Firth + KTC "
                "bootstrap theo cụm)"}
    if not (HAS_STATSMODELS and HAS_SCIPY):
        return {"phuong_phap": "firth", "ten": ten, "error": "statsmodels/scipy chưa cài — không chạy được Firth"}
    available_covs = DV.hiep_bien_co(covariates, df.columns)
    predictors = _cot_nhom(group_col, nhom_gia) + available_covs
    DV.kiem_01(df[outcome_col], outcome_col, "Firth — kết cục")
    data = df[[outcome_col] + predictors].dropna()
    muc_y = sorted(data[outcome_col].unique())
    if len(muc_y) != 2:
        return {"phuong_phap": "firth", "ten": ten, "error": f"kết cục «{outcome_col}» có {len(muc_y)} giá trị "
                "(cần đúng 2)"}
    y = (data[outcome_col] == muc_y[-1]).to_numpy(dtype=float)
    X_df = sm.add_constant(pd.get_dummies(data[predictors], drop_first=True).astype(float), has_constant="add")
    X = X_df.to_numpy(dtype=float)
    ra = {"phuong_phap": "firth", "ten": ten, "outcome": outcome_col, "group": group_col, "bien_co": str(muc_y[-1]),
          "n": int(len(data)), "so_bien_co": int(y.sum()), "so_tham_so": int(X.shape[1] - 1)}
    if loi := DV.loi_thieu_hang(X_df.drop(columns="const")):
        return {**ra, "error": loi}
    try:
        b, l_max, hoi_tu = _firth_toi_uu(X, y)
        if not hoi_tu or not np.all(np.isfinite(b)):
            return {**ra, "error": "hợp lý phạt không hội tụ sau 500 vòng — [CẦN THỐNG KÊ VIÊN]"}
        p = 1.0 / (1.0 + np.exp(-(X @ b)))
        se = np.sqrt(np.diag(np.linalg.inv(X.T @ (X * (p * (1.0 - p))[:, None]))))
        ket = []
        for j, ten_bien in enumerate(X_df.columns):
            if ten_bien == "const":
                continue
            lo, hi = _firth_ktc_ho_so(X, y, b, l_max, j, float(se[j]))
            chi2 = max(0.0, 2.0 * (l_max - _firth_toi_uu(X, y, {j: 0.0}, b)[1]))
            with np.errstate(over="ignore"):
                ket.append({"variable": str(ten_bien), "OR_adj": round(float(np.exp(b[j])), 3),
                            "CI_95": [None if lo is None else round(float(np.exp(lo)), 3),
                                      None if hi is None else round(float(np.exp(hi)), 3)],
                            "p": round(float(sp_stats.chi2.sf(chi2, 1)), 4), "b": round(float(b[j]), 6)})
        if nhom_gia:
            co_dinh = {j: 0.0 for j, t in enumerate(X_df.columns) if t in nhom_gia["ten"]}
            kd = NM.ty_so_hop_ly(l_max, _firth_toi_uu(X, y, co_dinh, b)[1], len(co_dinh), "tỷ số hợp lý phạt χ²")
            ra[NM.KHOA] = NM.khoi(group_col, nhom_gia, ket, kd)
    except np.linalg.LinAlgError as e:
        return {**ra, "error": f"ma trận thông tin suy biến ({e}) — [CẦN THỐNG KÊ VIÊN]"}
    return {**ra, "results": ket, "hop_ly_phat": round(l_max, 6),
            "ktc": "hợp lý phạt hồ sơ (profile penalized likelihood)", "kiem_dinh": "tỷ số hợp lý phạt, χ²(1)"}


# ── Firth + KTC bootstrap theo cụm (thiết kế có cụm, biến cố hiếm — 30/11/2026, C1a) ────────────────────────────────
# Ước lượng điểm = Firth trên toàn bộ dữ liệu (như firth_logistic_model). KTC: lấy mẫu lại CẢ cụm có hoàn lại (G cụm
# mỗi lần), khớp lại Firth trên mỗi mẫu, KTC 95 % bách phân vị của β_j (Field & Welsh 2007, J R Stat Soc B 69:369–90,
# doi:10.1111/j.1467-9868.2007.00593.x) — cùng cách SAP dùng cho mô hình tỷ số chênh tương xứng một phần. Phân vị
# tuyến tính của numpy = quantile type 7 của R. Kế hoạch lấy mẫu lại (lần, thứ tự, nhãn cụm) ghi ra CSV để R khớp
# logistf trên ĐÚNG các mẫu đó (kiểm chéo không phụ thuộc bộ sinh số ngẫu nhiên của hai ngôn ngữ).
#: số lần lấy mẫu lại mặc định (SAP §4 dùng 1.000 cho mô hình tỷ số chênh tương xứng một phần)
SO_LAP_BOOTSTRAP_CUM = 1000
#: tỷ lệ lần lặp hỏng tối đa (ma trận thông tin suy biến — vd biến giả hằng trong mẫu — hoặc không hội tụ); vượt ⇒ lỗi
TRAN_HONG_BOOTSTRAP_CUM = 0.05
#: số cụm tối thiểu cho suy luận xác nhận (30/11/2026): ít cụm hơn ⇒ KTC/p theo cụm kém tin cậy với mọi cách đã đo
#: ⇒ kết quả gắn nhãn THĂM DÒ (không đổi số). Ngưỡng trùng quy tắc «< 15 bàn khám» của SAP C1a §4/§5; mô phỏng của đề
#: tài (G4_MO_PHONG_FIRTH_CUM_20261130_…) đo độ phủ KTC 95 % bootstrap theo cụm 0,927 ở 15 cụm, dưới 15 chưa đo.
SO_CUM_IT_FIRTH = 15


def nhan_cum(v: Any) -> str:
    """Nhãn cụm dạng chuỗi dùng chung Python ↔ R: số nguyên lưu dạng thực (3.0) ⇒ «3» (R as.character(3) = «3»)."""
    if isinstance(v, (float, np.floating)) and float(v).is_integer():
        return str(int(v))
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    return str(v)


def firth_bootstrap_cum_model(df: pd.DataFrame, outcome_col: str, group_col: str, covariates: list,
                              cluster_col: str | None, so_lap: int = SO_LAP_BOOTSTRAP_CUM,
                              hat_giong: int | None = None, tep_ke_hoach: Path | None = None, *,
                              nhom_gia: dict | None = None) -> dict:
    """Phương pháp biến cố hiếm «firth_bootstrap_cum» (SAP §5, thiết kế có cụm, khi rào EPV chặn hồi quy logistic):
    OR Firth (cùng ma trận thiết kế và complete-case với firth_logistic_model, thêm cột cụm vào complete-case), KTC
    95 % bootstrap theo cụm bách phân vị, p bootstrap hai phía = min(1, 2·(k + 1)/(B + 1)), k = số lần lặp ở phía kia
    của 0, B = số lần lặp dùng được (Davison & Hinkley 1997, mục 4.2). Hạt giống =
    hạt giống SAP (`--hat-giong`). Lần lặp hỏng (ma trận thông tin suy biến, không hội tụ) bị loại và đếm; tỷ lệ hỏng
    > TRAN_HONG_BOOTSTRAP_CUM ⇒ lỗi (không báo KTC trên mẫu lặp đã chọn lọc). `tep_ke_hoach` ⇒ ghi kế hoạch lấy mẫu
    lại (lan, thu_tu, cum) cho R. `hat_giong` None ⇒ HAT_GIONG_MI (hạt giống mặc định của lượt G6)."""
    hat_giong = HAT_GIONG_MI if hat_giong is None else int(hat_giong)
    ten = BIEN_CO_HIEM_G6["firth_bootstrap_cum"]
    goc = {"phuong_phap": "firth_bootstrap_cum", "ten": ten}
    if not cluster_col:
        return {**goc, "error": "firth_bootstrap_cum cần cột cụm (cot_cum) — không có đơn vị để lấy mẫu lại"}
    if not (HAS_STATSMODELS and HAS_SCIPY):
        return {**goc, "error": "statsmodels/scipy chưa cài — không chạy được Firth"}
    if int(so_lap) < 200:
        return {**goc, "error": f"so_lap = {so_lap} — KTC bách phân vị 95 % cần ít nhất 200 lần lặp"}
    available_covs = DV.hiep_bien_co(covariates, df.columns)
    predictors = _cot_nhom(group_col, nhom_gia) + available_covs
    if cluster_col not in df.columns:
        return {**goc, "error": f"không có cột cụm «{cluster_col}» trong dữ liệu"}
    DV.kiem_01(df[outcome_col], outcome_col, "Firth bootstrap theo cụm — kết cục")
    data = df[list(dict.fromkeys([outcome_col] + predictors + [cluster_col]))].dropna()
    muc_y = sorted(data[outcome_col].unique())
    if len(muc_y) != 2:
        return {**goc, "error": f"kết cục «{outcome_col}» có {len(muc_y)} giá trị (cần đúng 2)"}
    y = (data[outcome_col] == muc_y[-1]).to_numpy(dtype=float)
    X_df = sm.add_constant(pd.get_dummies(data[predictors], drop_first=True).astype(float), has_constant="add")
    X = X_df.to_numpy(dtype=float)
    nhan = [nhan_cum(v) for v in data[cluster_col].tolist()]
    ds_cum = sorted(set(nhan))
    chi_so = {c: np.flatnonzero(np.array(nhan, dtype=object) == c) for c in ds_cum}
    ra = {**goc, "outcome": outcome_col, "group": group_col, "bien_co": str(muc_y[-1]), "n": int(len(data)),
          "so_bien_co": int(y.sum()), "so_tham_so": int(X.shape[1] - 1), "cot_cum": cluster_col,
          "so_cum": len(ds_cum)}
    if len(ds_cum) < 2:
        return {**ra, "error": f"chỉ có {len(ds_cum)} cụm — không lấy mẫu lại theo cụm được"}
    if len(ds_cum) < SO_CUM_IT_FIRTH:
        ra["tham_do"] = True
        ra["canh_bao"] = [f"chỉ có {len(ds_cum)} cụm (< {SO_CUM_IT_FIRTH}): KTC bootstrap theo cụm kém tin cậy khi ít "
                          "cụm — kết quả chỉ báo là phân tích THĂM DÒ, không dùng để kết luận xác nhận (quy tắc ít "
                          "cụm của SAP)"]
    if loi := DV.loi_thieu_hang(X_df.drop(columns="const")):
        return {**ra, "error": loi}
    try:
        b, l_max, hoi_tu = _firth_toi_uu(X, y)
    except np.linalg.LinAlgError as e:
        return {**ra, "error": f"ma trận thông tin suy biến ({e}) — [CẦN THỐNG KÊ VIÊN]"}
    if not hoi_tu or not np.all(np.isfinite(b)):
        return {**ra, "error": "hợp lý phạt không hội tụ sau 500 vòng — [CẦN THỐNG KÊ VIÊN]"}
    rng = np.random.default_rng(int(hat_giong))
    mau, hong, ke_hoach = [], 0, []
    for lan in range(1, int(so_lap) + 1):
        chon = [ds_cum[i] for i in rng.integers(0, len(ds_cum), size=len(ds_cum))]
        ke_hoach.extend((lan, t, c) for t, c in enumerate(chon, start=1))
        idx = np.concatenate([chi_so[c] for c in chon])
        try:
            bb, _l, ok = _firth_toi_uu(X[idx], y[idx], b0=b)
        except np.linalg.LinAlgError:
            ok = False
        if ok and np.all(np.isfinite(bb)):
            mau.append(bb)
        else:
            hong += 1
    if tep_ke_hoach is not None:
        tep = Path(tep_ke_hoach)
        tam = tep.with_name(tep.name + ".tam")
        pd.DataFrame(ke_hoach, columns=["lan", "thu_tu", "cum"]).to_csv(tam, index=False, encoding="utf-8")
        os.replace(tam, tep)
    bs = {"so_lap": int(so_lap), "hong": hong, "dung": len(mau), "hat_giong": int(hat_giong),
          "cach": "bootstrap theo cụm (lấy mẫu lại cả cụm có hoàn lại), KTC bách phân vị (phân vị tuyến tính)",
          "tep_ke_hoach": None if tep_ke_hoach is None else Path(tep_ke_hoach).name,
          "sha256": None if tep_ke_hoach is None else hashlib.sha256(Path(tep_ke_hoach).read_bytes()).hexdigest()}
    ra["bootstrap"] = bs
    if hong > TRAN_HONG_BOOTSTRAP_CUM * int(so_lap):
        return {**ra, "error": f"{hong}/{so_lap} lần lặp bootstrap hỏng (> {TRAN_HONG_BOOTSTRAP_CUM:.0%}: ma trận "
                "thông tin suy biến hoặc không hội tụ — thường do biến giả hiếm vắng trong mẫu lặp) — KTC trên các lần "
                "lặp còn lại bị chọn lọc; [CẦN THỐNG KÊ VIÊN] gộp mức hiếm theo SAP rồi chạy lại"}
    M = np.vstack(mau)
    ket = []
    for j, ten_bien in enumerate(X_df.columns):
        if ten_bien == "const":
            continue
        lo, hi = np.percentile(M[:, j], [2.5, 97.5])
        # p Monte Carlo hiệu chỉnh 2·(k + 1)/(B + 1), k = số lần lặp phía bên kia 0 (không bao giờ báo p = 0)
        k_ben = min(int(np.sum(M[:, j] <= 0.0)), int(np.sum(M[:, j] >= 0.0)))
        p_bs = min(1.0, 2.0 * (k_ben + 1) / (M.shape[0] + 1))
        with np.errstate(over="ignore"):
            ket.append({"variable": str(ten_bien), "OR_adj": round(float(np.exp(b[j])), 3),
                        "CI_95": [round(float(np.exp(lo)), 3), round(float(np.exp(hi)), 3)],
                        "p": round(p_bs, 4), "b": round(float(b[j]), 6),
                        "b_ci_95": [round(float(lo), 6), round(float(hi), 6)]})
    if nhom_gia:
        jn = [j for j, t in enumerate(X_df.columns) if t in nhom_gia["ten"]]
        ra[NM.KHOA] = NM.khoi(group_col, nhom_gia, ket, NM.wald_bootstrap(b[jn], M[:, jn]))
    return {**ra, "results": ket, "hop_ly_phat": round(float(l_max), 6), "ktc": "bootstrap theo cụm, bách phân vị",
            "kiem_dinh": "p bootstrap hai phía 2·(k + 1)/(B + 1), k = số lần lặp ở phía kia của 0"}


# ── Firth cho hồi quy logistic CÓ ĐIỀU KIỆN (bệnh–chứng ghép cặp cá thể, biến cố hiếm — 23/11/2026) ────────────────
# Heinze G, Puhr R. Bias-reduced and separation-proof conditional logistic regression with small or sparse data sets.
# Stat Med 2010;29:770–7 (PMID 20213709, kiểm rút bài: chưa rút): cực đại hợp lý CÓ ĐIỀU KIỆN có phạt Jeffreys
# ℓ*_c(β) = ℓ_c(β) + ½·log|I_c(β)|; KTC hợp lý phạt hồ sơ và kiểm định tỷ số hợp lý phạt.
#: trần số tập con khi liệt kê một bộ ghép nhiều ca (C(kích thước bộ, số ca))
TRAN_TAP_CON_BO = 20000


def _bo_tap_con(X: np.ndarray, y: np.ndarray, bo: np.ndarray) -> list:
    """Mỗi bộ ghép MANG THÔNG TIN ⇒ (S, i_obs): S = tổng biến dự báo của MỌI tập con cỡ k (k = số ca của bộ), i_obs =
    tập con thật là ca. Hợp lý có điều kiện chính xác của bộ = exp(s_obs·β) / Σ_T exp(s_T·β) (bộ 1 ca ⇒ tập con = từng
    người). Bộ có quá nhiều tập con (> TRAN_TAP_CON_BO) ⇒ ValueError (không xấp xỉ im lặng)."""
    import itertools  # noqa: PLC0415

    ds = []
    for g in pd.unique(bo):
        idx = np.flatnonzero(bo == g)
        k = int(y[idx].sum())
        if k == 0 or k == len(idx):
            continue
        if math.comb(len(idx), k) > TRAN_TAP_CON_BO:
            raise ValueError(f"bộ ghép «{g}» có {len(idx)} người, {k} ca — quá nhiều tập con để liệt kê chính xác")
        tap = list(itertools.combinations(range(len(idx)), k))
        ds.append((np.array([X[idx][list(t)].sum(axis=0) for t in tap], dtype=float),
                   tap.index(tuple(np.flatnonzero(y[idx] == 1)))))
    return ds


def _mo_men_dk(bos: list, b: np.ndarray, bac_ba: bool = True) -> tuple:
    """(ℓ_c, điểm số U, thông tin I = Σ_bộ Var(s), K = Σ_bộ mô men trung tâm bậc ba) của hợp lý có điều kiện tại β."""
    from scipy.special import logsumexp  # noqa: PLC0415

    p = len(b)
    ll, U, I_ = 0.0, np.zeros(p), np.zeros((p, p))
    K = np.zeros((p, p, p)) if bac_ba else None
    for S, i_obs in bos:
        eta = S @ b
        lse = float(logsumexp(eta))
        w = np.exp(eta - lse)
        c = S - w @ S
        ll += float(eta[i_obs]) - lse
        U += c[i_obs]
        I_ += (c * w[:, None]).T @ c
        if bac_ba:
            K += np.einsum("t,ti,tj,tr->ijr", w, c, c, c)
    return ll, U, I_, K


def _hop_ly_phat_dk(bos: list, b: np.ndarray) -> float:
    ll, _u, I_, _k = _mo_men_dk(bos, b, bac_ba=False)
    dau, logdet = np.linalg.slogdet(I_)
    return ll + 0.5 * logdet if dau > 0 else -math.inf


def _firth_dk_toi_uu(bos: list, p: int, co_dinh: dict | None = None, b0: np.ndarray | None = None,
                     so_vong: int = 500, dung: float = 1e-10) -> tuple[np.ndarray, float, bool]:
    """Cực đại ℓ*_c bằng Newton trên điểm số đã sửa U*_r = U_r + ½·tr(I⁻¹ ∂I/∂β_r) (∂I/∂β_r = K[:, :, r]) — gradient
    ĐÚNG của ℓ*_c; bước giới hạn 5, chia đôi khi ℓ*_c giảm, như `_firth_toi_uu`. Mức phạt trên toàn ma trận."""
    co_dinh = co_dinh or {}
    b = np.zeros(p) if b0 is None else np.array(b0, dtype=float)
    for j, v in co_dinh.items():
        b[j] = v
    tu_do = [j for j in range(p) if j not in co_dinh]
    l_cu = _hop_ly_phat_dk(bos, b)
    if not tu_do:  # mô hình một hệ số: kiểm định β = 0 và khoảng hồ sơ cố định HẾT hệ số, không còn gì để tối ưu
        return b, l_cu, True
    for _ in range(so_vong):
        _ll, U, I_, K = _mo_men_dk(bos, b)
        diem = (U + 0.5 * np.einsum("ij,jir->r", np.linalg.inv(I_), K))[tu_do]
        buoc = np.linalg.solve(I_[np.ix_(tu_do, tu_do)], diem)
        lon = float(np.max(np.abs(buoc)))
        if lon > 5.0:
            buoc *= 5.0 / lon
        for _chia in range(40):
            moi = b.copy()
            moi[tu_do] += buoc
            l_moi = _hop_ly_phat_dk(bos, moi)
            if l_moi >= l_cu - 1e-12:
                break
            buoc /= 2.0
        b, l_cu = moi, l_moi
        if float(np.max(np.abs(buoc))) < dung and float(np.max(np.abs(diem))) < dung:
            return b, l_cu, True
    return b, l_cu, False


def firth_conditional_logit_model(df: pd.DataFrame, outcome_col: str, group_col: str, covariates: list,
                                  bo_ghep_col: str, *, nhom_gia: dict | None = None) -> dict:
    """Phương pháp biến cố hiếm «firth_dk» (SAP §5 của bệnh–chứng ghép cặp CÁ THỂ, khi rào EPV chặn hồi quy có điều
    kiện — 23/11/2026): hồi quy logistic có điều kiện có phạt Firth (Heinze & Puhr 2010, PMID 20213709) trên CÙNG ma
    trận thiết kế và cùng bộ ghép với conditional_logit_model. OR = exp(β); KTC 95 % hợp lý phạt hồ sơ; p kiểm định tỷ
    số hợp lý phạt. Biến hằng trong mọi bộ mang thông tin ⇒ lỗi có tên biến (như hồi quy có điều kiện)."""
    ten = BIEN_CO_HIEM_G6["firth_dk"]
    if not HAS_SCIPY:
        return {"phuong_phap": "firth_dk", "ten": ten, "error": "scipy chưa cài — không chạy được Firth có điều kiện"}
    if bo_ghep_col not in df.columns:
        return {"phuong_phap": "firth_dk", "ten": ten,
                "error": f"cột mã bộ ghép «{bo_ghep_col}» không có trong dữ liệu"}
    predictors = _cot_nhom(group_col, nhom_gia) + DV.hiep_bien_co(covariates, df.columns)
    DV.kiem_01(df[outcome_col], outcome_col, "Firth có điều kiện — kết cục (ca/chứng)")
    data = df[[outcome_col] + predictors + [bo_ghep_col]].dropna()
    muc_y = sorted(data[outcome_col].unique())
    if len(muc_y) != 2:
        return {"phuong_phap": "firth_dk", "ten": ten, "error": f"kết cục «{outcome_col}» có {len(muc_y)} giá trị "
                "(cần đúng 2: ca / chứng)"}
    y = (data[outcome_col] == muc_y[-1]).to_numpy(dtype=int)
    X_df = pd.get_dummies(data[predictors], drop_first=True).astype(float)
    bo = data[bo_ghep_col].to_numpy()
    ra = {"phuong_phap": "firth_dk", "ten": ten, "outcome": outcome_col, "group": group_col, "bo_ghep": bo_ghep_col,
          "bien_co": str(muc_y[-1]), "n": int(len(data)), "so_bien_co": int(y.sum()), "so_tham_so": int(X_df.shape[1]),
          "so_bo_ghep": int(pd.Series(bo).nunique())}
    thong_tin = pd.Series(y).groupby(bo).transform(lambda t: t.nunique() > 1).to_numpy(dtype=bool)
    hang = [c for c in X_df.columns
            if bool((X_df[thong_tin].groupby(bo[thong_tin])[c].nunique() <= 1).all())]
    if hang:
        return {**ra, "error": f"biến {', '.join(hang)} HẰNG trong mọi bộ ghép (biến dùng để ghép) — không ước lượng "
                               "được; bỏ khỏi covariates của đặc tả"}
    if loi := DV.loi_thieu_hang(X_df[thong_tin], bo[thong_tin]):
        return {**ra, "error": loi}
    X = X_df.to_numpy(dtype=float)
    try:
        bos = _bo_tap_con(X, y, bo)
        ra["so_bo_thong_tin"] = len(bos)
        p = X.shape[1]
        b, l_max, hoi_tu = _firth_dk_toi_uu(bos, p)
        if not hoi_tu or not np.all(np.isfinite(b)):
            return {**ra, "error": "hợp lý phạt có điều kiện không hội tụ sau 500 vòng — [CẦN THỐNG KÊ VIÊN]"}
        se = np.sqrt(np.diag(np.linalg.inv(_mo_men_dk(bos, b, bac_ba=False)[2])))
        def toi_uu(cd, b0):
            return _firth_dk_toi_uu(bos, p, cd, b0)

        ket = []
        for j, ten_bien in enumerate(X_df.columns):
            lo, hi = _ktc_ho_so_phat(toi_uu, b, l_max, j, float(se[j]))
            chi2 = max(0.0, 2.0 * (l_max - toi_uu({j: 0.0}, b)[1]))
            with np.errstate(over="ignore"):
                ket.append({"variable": str(ten_bien), "OR_adj": round(float(np.exp(b[j])), 3),
                            "CI_95": [None if lo is None else round(float(np.exp(lo)), 3),
                                      None if hi is None else round(float(np.exp(hi)), 3)],
                            "p": round(float(sp_stats.chi2.sf(chi2, 1)), 4), "b": round(float(b[j]), 6)})
        if nhom_gia:
            co_dinh = {j: 0.0 for j, t in enumerate(X_df.columns) if t in nhom_gia["ten"]}
            kd = NM.ty_so_hop_ly(l_max, toi_uu(co_dinh, b)[1], len(co_dinh), "tỷ số hợp lý phạt có điều kiện χ²")
            ra[NM.KHOA] = NM.khoi(group_col, nhom_gia, ket, kd)
    except (ValueError, np.linalg.LinAlgError) as e:
        return {**ra, "error": f"{e} — [CẦN THỐNG KÊ VIÊN]"}
    return {**ra, "results": ket, "hop_ly_phat": round(l_max, 6),
            "ktc": "hợp lý phạt hồ sơ có điều kiện (profile penalized conditional likelihood)",
            "kiem_dinh": "tỷ số hợp lý phạt có điều kiện, χ²(1)"}


def them_tho_firth_dk(bch: dict, df: pd.DataFrame, outcome_col: str, group_col: str, covariates: list,
                      bo_ghep_col: str, nhom_gia: dict | None = None) -> dict:
    """OR thô CÓ ĐIỀU KIỆN (mô hình chỉ có phơi nhiễm, cũng phạt Firth) trên ĐÚNG tập ca của mô hình hiệu chỉnh, ghi ở
    `crude`; không tính được thì `crude_loi`. 24/12/2026: STROBE mục 16a đòi ước lượng chưa hiệu chỉnh đi cùng ước lượng
    hiệu chỉnh, mà bài ghép cặp có biến cố hiếm chỉ còn OR của bảng 2 × 2 bỏ qua bộ ghép. Mô hình vốn chỉ có phơi nhiễm
    thì chính nó là số thô."""
    hb = DV.hiep_bien_co(covariates, df.columns)
    if bch.get("error") or not bch.get("results") or not hb:
        return bch
    du = df.dropna(subset=[outcome_col, *_cot_nhom(group_col, nhom_gia), *hb, bo_ghep_col])
    tho = firth_conditional_logit_model(du, outcome_col, group_col, [], bo_ghep_col, nhom_gia=nhom_gia)
    if tho.get("error"):
        return {**bch, "crude_loi": tho["error"]}
    return {**bch, "crude": tho["results"], **({"nhom_phan_loai_tho": tho[NM.KHOA]} if tho.get(NM.KHOA) else {})}


def format_firth_text(bch: dict) -> list[str]:
    """Các dòng Bảng 4b cho phương pháp Firth (OR hợp lý phạt + KTC hồ sơ + p tỷ số hợp lý phạt)."""
    dong = [f"  n = {bch.get('n')} | số biến cố = {bch.get('so_bien_co')} | số tham số = {bch.get('so_tham_so')}",
            f"  KTC: {bch.get('ktc')} · p: {bch.get('kiem_dinh')}"]
    for ten, ds in (("OR (Firth)", bch.get("results") or []), ("OR thô (Firth)", bch.get("crude") or [])):
        if not ds:
            continue
        dong += [f"  {'Biến số':<28} {ten:>14}  {'95%CI':>22}  {'p':>8}", "  " + "-" * 60]
        for r in ds:
            lo, hi = r["CI_95"]
            ci = f"{'?' if lo is None else lo}–{'?' if hi is None else hi}"
            dong.append(f"  {r['variable'][:28]:<28} {r['OR_adj']:>14}  {ci:>22}  {p_trong_bang(r['p']):>8}")
    if bch.get("crude_loi"):
        dong.append(f"  OR thô (chỉ phơi nhiễm) không tính được: {bch['crude_loi']}")
    return dong + NM.dong_khoi(bch.get(NM.KHOA))


def ktc_clopper_pearson(e: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """KTC chính xác Clopper–Pearson của tỷ lệ e/n (phân vị beta); e = 0 ⇒ cận dưới 0, e = n ⇒ cận trên 1."""
    lo = 0.0 if e == 0 else float(sp_stats.beta.ppf(alpha / 2, e, n - e + 1))
    hi = 1.0 if e == n else float(sp_stats.beta.ppf(1 - alpha / 2, e + 1, n - e))
    return lo, hi


def mo_ta_bien_co_hiem(df: pd.DataFrame, outcome_col: str, group_col: str) -> dict:
    """Phương pháp biến cố hiếm «mo_ta_chinh_xac» (SAP §5, khi rào EPV chặn hồi quy logistic — 23/11/2026): số biến
    cố từng nhóm + KTC 95% chính xác Clopper–Pearson + p chính xác Fisher hai phía (bảng 2×2). Cùng quần thể và cùng
    quy ước biến cố (giá trị LỚN của kết cục 2 mức) như compare_primary_outcome. Không có mô hình, không hiệu chỉnh."""
    if not HAS_SCIPY:
        return {"error": "scipy chưa cài — không tính được KTC chính xác/Fisher"}
    DV.kiem_01(df[outcome_col], outcome_col, "mô tả biến cố hiếm — kết cục")
    d = df[[outcome_col, group_col]].dropna()
    muc_y = sorted(d[outcome_col].unique())
    if len(muc_y) != 2:
        return {"error": f"kết cục «{outcome_col}» có {len(muc_y)} giá trị (cần đúng 2)"}
    bc = muc_y[-1]
    nhom = []
    for g in sorted(d[group_col].unique()):
        y = d.loc[d[group_col] == g, outcome_col]
        n, e = int(len(y)), int((y == bc).sum())
        lo, hi = ktc_clopper_pearson(e, n)
        nhom.append({"gia_tri": str(g), "n": n, "so_bien_co": e, "ty_le": round(e / n, 4),
                     "ci_95_clopper_pearson": [round(lo, 4), round(hi, 4)]})
    ra = {"phuong_phap": "mo_ta_chinh_xac", "ten": BIEN_CO_HIEM_G6["mo_ta_chinh_xac"], "outcome": outcome_col,
          "group": group_col, "bien_co": str(bc), "nhom": nhom}
    if len(nhom) == 2:
        bang = [[nhom[i]["so_bien_co"], nhom[i]["n"] - nhom[i]["so_bien_co"]] for i in (0, 1)]
        ra["fisher_p_hai_phia"] = round(float(sp_stats.fisher_exact(bang, alternative="two-sided")[1]), 4)
    return ra


def format_bien_co_hiem_text(bch: dict) -> str:
    """Bảng 4b — phương pháp biến cố hiếm thay cho mô hình hồi quy bị rào EPV chặn."""
    dong = ["BẢNG 4b — BIẾN CỐ HIẾM (thay mô hình hồi quy bị rào EPV chặn — theo SAP §5)", "=" * 70,
            f"  Phương pháp: {bch.get('ten')}", f"  Lý do: {bch.get('ly_do', '')}"]
    if bch.get("error"):
        return "\n".join(dong + [f"  Lỗi: {bch['error']}"]) + "\n"
    if bch.get("phuong_phap") in ("firth", "firth_dk", "firth_bootstrap_cum"):
        them = []
        if bch.get("phuong_phap") == "firth_bootstrap_cum" and bch.get("bootstrap"):
            b = bch["bootstrap"]
            them = [f"  Cụm: «{bch.get('cot_cum')}» ({bch.get('so_cum')} cụm) | lặp {b.get('so_lap')} lần, hạt giống "
                    f"{b.get('hat_giong')}, hỏng {b.get('hong')}"]
            them += [f"  ⚠ THĂM DÒ — {x}" for x in (bch.get("canh_bao") or []) if bch.get("tham_do")]
        return "\n".join(dong + them + format_firth_text(bch)) + "\n"
    for g in bch.get("nhom") or []:
        lo, hi = g["ci_95_clopper_pearson"]
        dong.append(f"  Nhóm {g['gia_tri']}: {g['so_bien_co']}/{g['n']} ({g['ty_le']}); KTC 95% chính xác {lo}–{hi}")
    if "fisher_p_hai_phia" in bch:
        dong.append(f"  Fisher chính xác (hai phía): {p_lien_dong(bch['fisher_p_hai_phia'])}")
    return "\n".join(dong) + "\n"


def kc_hieu_so(e1: int, n1: int, e0: int, n0: int, phuong_phap: str) -> tuple[float, float]:
    """KTC 95 % của hiệu nguy cơ p1 − p0 theo ĐÚNG phương pháp được khai — tên lạ ⇒ ValueError (không tự lùi Wald)."""
    if phuong_phap not in KC_HIEU_SO:
        raise ValueError(f"phương pháp KTC hiệu số nguy cơ «{phuong_phap}» chưa được G6 hỗ trợ "
                         f"(hỗ trợ: {', '.join(KC_HIEU_SO)}) — không tự lùi về Wald")
    if phuong_phap == "newcombe":
        return kc_hieu_so_newcombe(e1, n1, e0, n0)
    p1, p0 = e1 / n1, e0 / n0
    se = math.sqrt(p0 * (1 - p0) / n0 + p1 * (1 - p1) / n1)
    # 23/11/2026: phân vị chuẩn CHÍNH XÁC (như Newcombe, SPSS, R) — z = 1,96 làm tròn làm nửa độ rộng lớn hơn
    # ≈ 0,0018 %, đủ đẩy cận KTC (làm tròn 4 chữ số) qua ngưỡng ⇒ kiểm chéo SPSS báo LỆCH giả (rct_chan_thuc,
    # rct_kinh_te).
    return p1 - p0 - _Z_975 * se, p1 - p0 + _Z_975 * se


#: nửa hiệu số giai đoạn của thử nghiệm bắt chéo 2 × 2 (Hills–Armitage): «(<cột giai đoạn 1> - <cột giai đoạn 2>) / 2»
_NUA_HIEU_GIAI_DOAN_RE = re.compile(r"^\(\s*([A-Za-z_]\w*)\s*-\s*([A-Za-z_]\w*)\s*\)\s*/\s*2$")


def bat_cheo_theo_giai_doan(df: pd.DataFrame, outcome: str, group: str,
                            phai_sinh: dict | None) -> dict | None:
    """Kết cục chính của thử nghiệm bắt chéo ở TỪNG giai đoạn cho từng trình tự (05/12/2026 — CONSORT crossover 2019
    mục 17a: «results for each intervention in each period are recommended»; Dwan 2019, PMID 31366597). Chỉ khi kết cục
    chính là biến phái sinh ĐÃ DUYỆT có công thức đúng dạng nửa hiệu số «(A - B) / 2» — A, B là cột kết cục giai đoạn 1
    và 2 (khớp cấu trúc công thức, không đoán từ tên cột). Tập mô tả = người có trình tự và đủ kết cục ở hai giai đoạn
    (cùng tập với so sánh kết cục chính trên nửa hiệu số). Không đúng dạng / thiếu cột ⇒ None."""
    ct = ((((phai_sinh or {}).get("bien") or {}).get(outcome) or {}).get("cong_thuc"))
    m = _NUA_HIEU_GIAI_DOAN_RE.match(str(ct or "").strip())
    if not m or group not in df.columns or any(c not in df.columns for c in m.groups()):
        return None
    gd1, gd2 = m.groups()
    d = df[[group, gd1, gd2]].copy()
    for c in (gd1, gd2):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d[d[group].notna() & (d[group].astype(str).str.strip() != "")].dropna(subset=[gd1, gd2])
    if d.empty:
        return None

    def _mo_ta(x: pd.Series) -> dict:
        return {"n": int(x.size), "mean": round(float(x.mean()), 3),
                "sd": round(float(x.std(ddof=1)), 3) if x.size > 1 else None}

    trinh_tu: dict = {}
    for g, sub in d.groupby(d[group].astype(str).str.strip()):
        ma = g[:-2] if g.endswith(".0") else g
        trinh_tu[ma] = {"n": int(len(sub)), "giai_doan_1": _mo_ta(sub[gd1]), "giai_doan_2": _mo_ta(sub[gd2])}
    return {"ket_cuc": outcome, "cong_thuc": ct, "cot_giai_doan": [gd1, gd2], "bien_trinh_tu": group,
            "n": int(len(d)), "trinh_tu": trinh_tu,
            "ghi_chu": "n mỗi trình tự = người có đủ kết cục ở hai giai đoạn (cùng tập với nửa hiệu số)"}


def compare_primary_outcome(df: pd.DataFrame, outcome_col: str,
                             group_col: str, outcome_type: str = "auto",
                             cluster_col: str | None = None, kc_hieu_so_pp: str = "wald",
                             dem_cum_co_ma: bool = False) -> dict:
    """Tính crude effect (OR/MD) + 95%CI cho kết cục chính.

    Có ``cluster_col`` (28/09/2026, N7) ⇒ thêm khoá ``cum`` chứa ước lượng thô với SE sandwich theo cụm
    (``_so_sanh_hai_nhom_cum``). Các khoá cũ KHÔNG đổi (golden GOLDEN-G6-001 là hợp đồng); p Chi-square/t-test cũ
    vẫn giả định độc lập và được dán nhãn như vậy trong Bảng 2.
    ``kc_hieu_so_pp`` (23/11/2026): phương pháp KTC của hiệu nguy cơ do SAP khai (``KC_HIEU_SO``); tên lạ ⇒ ValueError
    ngay cả khi kết cục không nhị phân (không âm thầm bỏ qua lời khai của SAP).
    ``dem_cum_co_ma`` (23/12/2026): xem ``poisson_pr_model`` — ước lượng thô theo cụm đếm G như mô hình.
    """
    if kc_hieu_so_pp not in KC_HIEU_SO:
        raise ValueError(f"phương pháp KTC hiệu số nguy cơ «{kc_hieu_so_pp}» chưa được G6 hỗ trợ "
                         f"(hỗ trợ: {', '.join(KC_HIEU_SO)}) — không tự lùi về Wald")
    if outcome_type == "auto":
        outcome_type = detect_var_type(df[outcome_col])

    groups = sorted(df[group_col].dropna().unique())
    if len(groups) != 2:
        return {"error": f"group_col cần đúng 2 nhóm, tìm thấy {len(groups)}: {groups}"}

    g0, g1 = groups
    s0 = df.loc[df[group_col] == g0, outcome_col].dropna()
    s1 = df.loc[df[group_col] == g1, outcome_col].dropna()

    result = {"outcome_type": outcome_type, "groups": [str(g0), str(g1)]}

    if outcome_type == "binary":
        # SỬA 2026-09-04 (Workflow đối kháng đa-agent vòng 3, phát hiện CRITICAL):
        # `int(s.sum())` đếm biến cố ĐÚNG DUY NHẤT khi mã hoá là literal 0=không biến
        # cố / 1=biến cố. detect_var_type() chỉ đòi ĐÚNG 2 giá trị khác nhau — không
        # đòi hai giá trị đó là {0,1} — nên mọi kiểu mã hoá 2 mức khác (REDCap 1/2,
        # 0/2, chuỗi "0"/"1" object dtype…) lọt qua "binary" mà .sum() tính SAI: với
        # 1/2 hay 0/2 thì .sum() cộng dồn CẢ MÃ "không biến cố" vào; với chuỗi thì
        # .sum() nối chuỗi (Series.sum() trên object dtype = string concatenation),
        # int() trên chuỗi số nối vẫn thành công ⇒ ra số biến cố phi lý (vd
        # events=1010000000) mà KHÔNG báo lỗi/cảnh báo nào — con số sai này đi thẳng
        # vào G6_table2_main_outcome.txt/G6_analysis_summary.json, nguồn mà
        # viet-ban-thao đọc làm kết cục chính. table1_descriptive() (dòng ~365) đã
        # có đúng cách làm — đếm số lần xuất hiện của giá trị LỚN NHẤT trong 2 giá
        # trị khác nhau — nhưng chưa từng được áp cho hàm này. Dùng lại CHÍNH quy
        # ước đó ở đây để nhất quán trong cùng file, và xác định "giá trị biến cố"
        # trên TOÀN BỘ cột (không riêng từng nhóm) — nếu suy trên từng nhóm riêng,
        # một nhóm mà toàn bộ quan sát đều "không biến cố" sẽ khiến max() của CHÍNH
        # nhóm đó nhận nhầm mã "không biến cố" làm mã "biến cố".
        gia_tri_khac_nhau = df[outcome_col].dropna().unique()
        if len(gia_tri_khac_nhau) != 2:
            return {
                "error": f"Kết cục nhị phân '{outcome_col}' có {len(gia_tri_khac_nhau)} giá trị "
                         f"khác nhau (cần đúng 2): {sorted(str(v) for v in gia_tri_khac_nhau)} "
                         "— kiểm tra mã hoá dữ liệu trước khi tính OR/RD.",
            }
        gia_tri_bien_co = max(gia_tri_khac_nhau)
        n0, e0 = len(s0), int((s0 == gia_tri_bien_co).sum())
        n1, e1 = len(s1), int((s1 == gia_tri_bien_co).sum())
        # SỬA 2026-09-03 (Workflow đối kháng đa-agent vòng 2, phát hiện CRITICAL):
        # đây là bước tính KẾT CỤC CHÍNH của G6, gọi trực tiếp trong main() KHÔNG có
        # try/except bao quanh — trước đây n0==0 hoặc n1==0 (một nhánh mất dấu theo
        # dõi/kết cục không được đánh giá TOÀN BỘ ở nhánh đó — kịch bản lâm sàng thực
        # tế) làm `e0 / n0` ném ZeroDivisionError thô, dừng CẢ pipeline giữa chừng
        # (Bảng 1 đã ghi ra trước đó vẫn dở dang, Bảng 4/5 không bao giờ được tạo).
        if n0 == 0 or n1 == 0:
            trong = ", ".join(f"'{g}'" for g, n in ((g0, n0), (g1, n1)) if n == 0)
            return {
                "error": f"Nhóm {trong} không còn quan sát nào cho kết cục '{outcome_col}' "
                         f"sau khi loại giá trị thiếu (n=0) — không thể tính OR/RD.",
                "note": "[CẦN BIOSTATISTICIAN — kiểm tra dữ liệu, có thể do mất dấu theo dõi/"
                        "kết cục không được đánh giá ở nhánh này]",
            }
        p0, p1 = e0 / n0, e1 / n1
        result["group_0"] = {"n": n0, "events": e0, "pct": round(p0 * 100, 1)}
        result["group_1"] = {"n": n1, "events": e1, "pct": round(p1 * 100, 1)}
        if p0 > 0 and p1 > 0 and p0 < 1 and p1 < 1:
            or_crude = (e1 / (n1 - e1)) / (e0 / (n0 - e0))
            se_log = np.sqrt(1/e0 + 1/(n0-e0) + 1/e1 + 1/(n1-e1))
            ci = (round(np.exp(np.log(or_crude) - _Z_975 * se_log), 3),  # phân vị chính xác (23/11/2026)
                  round(np.exp(np.log(or_crude) + _Z_975 * se_log), 3))
            result["or_crude"] = round(or_crude, 3)
            result["ci_95"] = ci
            result["day_du_or"] = _day_du(or_crude=or_crude, ci_95=[
                np.exp(np.log(or_crude) + dau * _Z_975 * se_log) for dau in (-1, 1)])["day_du"]
        # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 16, phát hiện
        # HIGH): risk difference (RD) + CI 95% Wald — vòng 15 vừa thêm
        # --hypothesis-type non_inferiority/equivalence vào run_g3_auto.py
        # (margin định nghĩa trên THANG TỶ LỆ, không phải OR) nhưng
        # compare_primary_outcome() trước đây CHỈ tính OR — không thể so
        # sánh margin (thang tỷ lệ) với CI của OR (thang log-odds, khác thang
        # hoàn toàn). RD cho phép interpret_hypothesis_type() bên dưới so
        # sánh ĐÚNG thang với margin từ G3.
        # 23/11/2026: KTC theo phương pháp SAP khai (`kc_hieu_so`, mặc định Wald như cũ) + ghi tên phương pháp.
        rd = p1 - p0
        lo_rd, hi_rd = kc_hieu_so(e1, n1, e0, n0, kc_hieu_so_pp)
        result["risk_diff"] = round(rd, 4)
        result["risk_diff_ci_95"] = (round(lo_rd, 4), round(hi_rd, 4))
        result |= _day_du(risk_diff=rd, risk_diff_ci_95=(lo_rd, hi_rd))
        result["risk_diff_ci_method"] = kc_hieu_so_pp
        result["risk_diff_ci_ten"] = KC_HIEU_SO[kc_hieu_so_pp]
        if HAS_SCIPY:
            ct = pd.crosstab(df[outcome_col], df[group_col])
            _, p, _, ky_vong = sp_stats.chi2_contingency(ct)
            result["p_value"] = round(float(p), 4)
            result["test"] = "Chi-square"
            if (ky_vong < 5).any():  # 30/12/2026: cùng quy tắc với Bảng 1; hai và một ca từng dùng χ² ở đây
                result["p_chi2_yates"] = result["p_value"]  # cầu nối R/SPSS so đúng phép kiểm này
                result["p_value"] = round(float(sp_stats.fisher_exact(ct.values)[1]), 4)
                result["test"] = "Fisher exact"
                if kc_hieu_so_pp == "wald":
                    lo_nc, hi_nc = kc_hieu_so_newcombe(e1, n1, e0, n0)
                    result["risk_diff_it_bien_co"] = {
                        "ghi_chu": "ít biến cố (tần số kỳ vọng dưới 5): khoảng Wald của hiệu số nguy cơ kém chính xác, "
                                   "đọc kèm khoảng Newcombe",
                        "newcombe_ci_95": [round(lo_nc, 4), round(hi_nc, 4)]}
    else:
        # SỬA 2026-09-03 (Workflow đối kháng đa-agent vòng 2, phát hiện HIGH): lọc
        # Inf/-Inf TRƯỚC khi tính mean/sd trực tiếp ở đây — trước đây chỉ
        # _compare_continuous() nội bộ mới thấy Inf (qua comp), còn group_0/group_1/
        # md_crude tính THẲNG trên s0/s1 chưa lọc vẫn ra inf/nan không cảnh báo.
        s0f, n_inf0 = _finite_only(s0)
        s1f, n_inf1 = _finite_only(s1)
        comp = _compare_continuous(s0, s1)
        for ten, x in (("group_0", s0f), ("group_1", s1f)):
            result[ten] = {"n": len(x), "mean": round(x.mean(), 3), "sd": round(x.std(), 3),
                           **_day_du(mean=x.mean(), sd=x.std())}
        result["md_crude"] = round(s1f.mean() - s0f.mean(), 3)
        kc_md = kc_hieu_trung_binh_welch(s1f, s0f, tron=False)
        if kc_md:
            result["md_crude_ci_95"] = (round(kc_md[0], 3), round(kc_md[1], 3))
        result |= _day_du(md_crude=s1f.mean() - s0f.mean(), **({"md_crude_ci_95": kc_md} if kc_md else {}))
        result["effect"] = comp["effect"]
        result["p_value"] = comp["p"]
        result["test"] = comp["test"]
        if n_inf0 or n_inf1:
            result["data_quality_warning"] = (
                f"Đã loại {n_inf0 + n_inf1} giá trị Inf/-Inf (không hữu hạn) khỏi "
                f"'{outcome_col}' trước khi tính — kiểm tra dữ liệu nguồn (có thể do lỗi "
                f"tính toán/chuyển đơn vị)."
            )

    if cluster_col:
        result["cum"] = _so_sanh_hai_nhom_cum(df, outcome_col, group_col, result["outcome_type"],
                                              cluster_col, g1, dem_cum_co_ma)
    return result


def _so_sanh_hai_nhom_cum(df: pd.DataFrame, outcome_col: str, group_col: str, outcome_type: str,
                          cluster_col: str, g1, dem_cum_co_ma: bool = False) -> dict:
    """Ước lượng THÔ 2 nhóm với SE sandwich theo cụm (N7, 28/09/2026).

    Vì sao: Chi-square/t-test của Bảng 2 giả định các quan sát độc lập; dữ liệu gom cụm (bàn khám, bác sĩ, khoa)
    làm KTC hẹp giả và p nhỏ giả. Nhị phân: Logit y~nhóm (OR) + mô hình xác suất tuyến tính y~nhóm (RD); liên tục:
    OLS y~nhóm (MD). Ước lượng điểm trùng ước lượng thô, chỉ SE/KTC/p đổi. Hàng thiếu mã cụm bị loại (ghi số).

    ``dem_cum_co_ma`` (23/12/2026 — đối chiếu R bắt được: OR/RD thô đếm mỗi người thiếu mã là một cụm, 10 bác sĩ + 45
    người ⇒ t(54) thay vì t(9), KTC hẹp giả): hệ số mẫu nhỏ và bậc tự do theo G = số cụm CÓ MÃ, cùng quy ước
    ``poisson_pr_model``; G < 2 ⇒ chỉ ước lượng điểm (``khong_ktc``).
    """
    if not HAS_STATSMODELS:
        return {"error": "Cần statsmodels để hiệu chỉnh cụm (pip install statsmodels)."}
    data = df[[outcome_col, group_col, cluster_col]].dropna()
    loai_thieu_cum = int(df[[outcome_col, group_col]].dropna().shape[0] - data.shape[0])
    if outcome_type == "binary":
        gia_tri_bien_co = max(df[outcome_col].dropna().unique())
        y = (data[outcome_col] == gia_tri_bien_co).astype(float)
    else:
        y = pd.to_numeric(data[outcome_col], errors="coerce")
        giu = np.isfinite(y)
        data, y = data[giu], y[giu]
    x = sm.add_constant((data[group_col] == g1).astype(float).rename("nhom"))
    k = k_ps = int(data[cluster_col].nunique())
    if dem_cum_co_ma:
        k, k_ps = so_cum_co_ma(data[cluster_col])
    khong_ktc = ly_do_khong_ktc(cluster_col, k) if dem_cum_co_ma and k < 2 else None
    # 27/12/2026 (diễn tập BTM): SAP đã định cách làm khi ít cụm (CR1, t(G−1), mức chỉ mô tả) thì không hỏi lại
    # thống kê viên đúng điều SAP đã quyết — ô hỏi đó từng ở lại bản thảo
    out = {"cot": cluster_col, "so_cum": k, "n": int(len(data)), "cov_type": "cluster",
           "canh_bao": [] if dem_cum_co_ma else canh_bao_so_cum(data[cluster_col])}
    if dem_cum_co_ma:
        out["so_cum_phuong_sai"] = k_ps
    if khong_ktc:
        out |= {"khong_ktc": khong_ktc, "canh_bao": []}
    if loai_thieu_cum:
        out["loai_thieu_ma_cum"] = loai_thieu_cum
    if k < 2 and not khong_ktc:
        return {"cot": cluster_col, "so_cum": k,
                "error": f"Cột cụm «{cluster_col}» chỉ có {k} giá trị — không hiệu chỉnh cụm được."}
    fit_kw = {"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(data[cluster_col])[0]}, "use_t": True}
    if k_ps < 2:  # một cụm duy nhất: chỉ cần ước lượng điểm
        fit_kw = {}

    def _dong(fit):
        b = float(fit.params["nhom"])
        if khong_ktc:
            return b, None, None, None
        if dem_cum_co_ma:
            ci, pv = _suy_luan_t_cum([b], [float(fit.bse["nhom"]) * math.sqrt(he_so_phuong_sai_cum(k, k_ps))], k)
            return b, float(ci[0][0]), float(ci[0][1]), round(float(pv[0]), 4)
        lo, hi = fit.conf_int().loc["nhom"]
        return b, float(lo), float(hi), round(float(fit.pvalues["nhom"]), 4)

    def _kc(lo, hi, so_le: int, ham=float):
        return None if lo is None else (round(float(ham(lo)), so_le), round(float(ham(hi)), so_le))

    try:
        if outcome_type == "binary":
            if y.nunique() < 2 or y.groupby(x["nhom"]).nunique().min() < 2:
                out["ghi_chu"] = "Một nhóm có 0% hoặc 100% biến cố — không ước lượng OR theo cụm được."
            else:
                fit, caught = _chay_fit_bat_canh_bao(
                    lambda: sm.Logit(y, x).fit(disp=False, maxiter=200, **fit_kw))
                b, lo, hi, pv = _dong(fit)
                out.update(or_cum=round(float(np.exp(b)), 3),
                           ci_95_cum=_kc(lo, hi, 3, np.exp),
                           p_cum=pv)
                ly_do = _ly_do_tu_canh_bao(caught)
                out = _gan_co_khong_hoi_tu(out, ly_do, ("or_cum", "ci_95_cum", "p_cum"))
            fit_rd = sm.OLS(y, x).fit(**fit_kw)
            b, lo, hi, pv = _dong(fit_rd)
            out.update(risk_diff_cum=round(b, 4), risk_diff_ci_95_cum=_kc(lo, hi, 4), p_rd_cum=pv)
            if lo is not None:
                out["day_du_rd"] = _day_du(risk_diff_cum=b, risk_diff_ci_95_cum=(lo, hi)).get("day_du", {})
        else:
            fit = sm.OLS(y, x).fit(**fit_kw)
            b, lo, hi, pv = _dong(fit)
            out.update(md_cum=round(b, 3), md_ci_95_cum=_kc(lo, hi, 3), p_cum=pv)
            if lo is not None:
                out |= _day_du(md_cum=b, md_ci_95_cum=(lo, hi))
    except (ValueError, np.linalg.LinAlgError) as exc:
        out["error"] = f"Không ước lượng được theo cụm: {exc}"
    return out


def interpret_hypothesis_type(res: dict, hypothesis_type: str, margin) -> dict:
    """Diễn giải kết cục chính theo ĐÚNG khung giả thuyết đã thiết kế ở G3
    (superiority/non_inferiority/equivalence) — xem run_g3_auto.py::
    n_two_proportion_ni().

    THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 16, phát hiện HIGH):
    trước đây run_stats_analysis.py hoàn toàn không biết hypothesis_type —
    một đề tài NI được tính cỡ mẫu đúng ở G3 nhưng bị phân tích/diễn giải
    y hệt superiority ở G6 (chỉ nhìn p-value hai đuôi), sai nguyên tắc kết
    luận NI kinh điển (dựa vào VỊ TRÍ giới hạn CI so với margin, không phải
    p<0.05). Hàm này CHỈ tính toán số học khách quan (RD + CI đã có ở
    compare_primary_outcome()) và trình bày CẢ HAI khả năng chiều diễn giải
    (nhóm nào là thử nghiệm/chứng) — KHÔNG tự đoán chiều nào đúng, vì
    compare_primary_outcome() chỉ biết "group_0"/"group_1" (sắp theo giá
    trị), không biết ngữ nghĩa lâm sàng nào là can thiệp mới. Tự đoán sai
    chiều ở đây có thể dẫn tới kết luận non-inferiority SAI — rủi ro cao hơn
    hẳn một dòng cảnh báo thiếu, nên cố tình để bác sĩ/thống kê viên xác
    nhận chiều thay vì tự quyết."""
    if hypothesis_type not in ("non_inferiority", "equivalence"):
        return {}
    if res.get("outcome_type") != "binary" or "risk_diff_ci_95" not in res:
        return {"note": (
            "[CẦN THỐNG KÊ VIÊN — diễn giải non_inferiority/equivalence tự động ở đây CHỈ hỗ trợ "
            "kết cục NHỊ PHÂN qua risk difference. Kết cục liên tục/sống còn cần tính tay theo "
            "CÙNG nguyên tắc (so giới hạn CI của MD/HR với margin), KHÔNG dựa vào p-value.]"
        )}
    if margin is None:
        return {"note": "[CẦN — thiếu margin từ G3 checkpoint, KHÔNG thể diễn giải non_inferiority/equivalence.]"}
    # 23/12/2026: thử nghiệm theo cụm phải so biên với KTC hiệu số ĐÃ tính cụm — KTC giả định quan sát độc lập hẹp giả,
    # dễ cho kết luận «đạt không kém hơn» sai
    cu = res.get("cum") if isinstance(res.get("cum"), dict) else None
    ci = cu.get("risk_diff_ci_95_cum") if cu is not None else res["risk_diff_ci_95"]
    if not ci or None in ci:
        return {"note": ("[CẦN THỐNG KÊ VIÊN — thiết kế theo cụm nhưng chưa có KTC hiệu số nguy cơ theo cụm; KHÔNG "
                         "diễn giải non_inferiority/equivalence bằng KTC giả định quan sát độc lập.]")}
    lo, hi = ci
    g0, g1 = res.get("groups", ["A", "B"])
    if hypothesis_type == "non_inferiority":
        cond_group1_is_test = lo > -margin
        cond_group0_is_test = hi < margin
        note = (
            f"[CẦN BÁC SĨ/THỐNG KÊ VIÊN XÁC NHẬN CHIỀU DIỄN GIẢI — hệ KHÔNG tự đoán nhóm nào là "
            f"thử nghiệm]: NẾU nhóm '{g1}' là THỬ NGHIỆM và '{g0}' là CHỨNG → "
            f"{'ĐẠT' if cond_group1_is_test else 'CHƯA ĐẠT'} non-inferiority (cận dưới CI của RD="
            f"{lo} {'>' if cond_group1_is_test else '≤'} −margin={-margin}). NẾU ngược lại "
            f"('{g0}' là thử nghiệm) → {'ĐẠT' if cond_group0_is_test else 'CHƯA ĐẠT'} non-inferiority "
            f"(cận trên CI={hi} {'<' if cond_group0_is_test else '≥'} +margin={margin}). "
            "Kết luận NI dựa trên VỊ TRÍ giới hạn CI so với margin, KHÔNG dựa vào p-value superiority."
        )
    else:  # equivalence
        within = (lo > -margin) and (hi < margin)
        note = (
            f"{'ĐẠT' if within else 'CHƯA ĐẠT'} equivalence theo xấp xỉ CI-vs-margin đơn giản hóa: "
            f"toàn bộ CI của RD [{lo}, {hi}] {'nằm trong' if within else 'KHÔNG nằm hoàn toàn trong'} "
            f"biên [−{margin}, +{margin}]. [CẦN — đây là xấp xỉ dùng CI 95% hai phía làm proxy cho "
            "TOST (Two One-Sided Tests) thật; thống kê viên nên đối chiếu bằng phần mềm chuyên dụng "
            "(R TOSTER/PowerTOST) nếu kết luận equivalence là trọng yếu cho đề tài — cùng caveat đã "
            "ghi ở run_g3_auto.py về việc chưa tự động hóa công thức TOST ở bước cỡ mẫu.]"
        )
    return {"hypothesis_type": hypothesis_type, "margin": margin,
            "risk_diff_ci_95": [lo, hi], "note": note}


# ════════════════════════════════════════════════════════════════════════════
# 6. MÔ HÌNH ĐA BIẾN
# ════════════════════════════════════════════════════════════════════════════

# ════════════════════════════════════════════════════════════════════════════
# 5b. KIỂM HỘI TỤ MÔ HÌNH (Cox/logistic/MI) — vá 2026-09-26 (#10)
# ════════════════════════════════════════════════════════════════════════════
# Lỗi gốc: warnings.filterwarnings("ignore") ở đầu tệp nuốt ConvergenceWarning của
# lifelines/statsmodels; Cox/logistic tách (gần) hoàn toàn in thẳng
# «HR = 255220126.69 (95%CI 0.0–inf)» kèm dòng «số liệu lấy trực tiếp từ dữ liệu
# thật», không cờ nào. Nay: (1) bọc TỪNG lời gọi fit bằng catch_warnings(record=True)
# — KHÔNG bỏ filter toàn cục (làm nhiễu stderr bằng FutureWarning của pandas);
# (2) phép kiểm ĐỘC LẬP với câu chữ cảnh báo (tên lớp đổi theo phiên bản thư viện):
# cận CI không hữu hạn/bằng 0, |hệ số| hoặc sai số chuẩn quá lớn, converged=False;
# (3) có cờ ⇒ con số bị THAY bằng dòng cảnh báo, số thô chỉ còn trong JSON dưới khoá
# «so_tho_khong_tin_cay». KHÔNG tự chuyển Firth/penalizer: SAP đã khoá ở G4, đổi
# phương pháp là quyết định của thống kê viên.

DONG_KHONG_HOI_TU = "⚠ MÔ HÌNH KHÔNG HỘI TỤ — không diễn giải được [CẦN BIOSTATISTICIAN]"
GHI_CHU_KHONG_HOI_TU = (
    "Tách (gần) hoàn toàn / không hội tụ: HR/OR và p Wald KHÔNG diễn giải được "
    "(p≈1 KHÔNG có nghĩa là 'không liên quan'). Đổi phương pháp (Firth, penalizer, "
    "gộp nhóm…) là quyết định của thống kê viên vì SAP đã khoá ở G4 — script KHÔNG tự đổi."
)
# Tên lớp cảnh báo báo hiệu mô hình không ổn định (lifelines + statsmodels).
_TEN_CANH_BAO_HOI_TU = ("ConvergenceWarning", "PerfectSeparationWarning",
                        "HessianInversionWarning")
# Ngưỡng phụ cho phép kiểm độc lập (thang log): |hệ số| > 15 ⇔ HR/OR > ~3,3 triệu;
# sai số chuẩn > 10 ⇔ CI Wald trải hơn e^±19. Tiêu chí chính vẫn là CI không hữu
# hạn/bằng 0 và cờ converged; hai ngưỡng này chỉ bắt thêm ca lifelines/statsmodels
# dừng sớm với số hữu hạn nhưng vô nghĩa.
_NGUONG_HE_SO_LOG = 15.0
_NGUONG_SE_LOG = 10.0


def _ly_do_tu_canh_bao(caught) -> list:
    """Rút lý do từ danh sách cảnh báo bắt được quanh MỘT lời gọi fit."""
    ly_do = []
    for w in caught or []:
        ten = getattr(w.category, "__name__", "")
        if any(k in ten for k in _TEN_CANH_BAO_HOI_TU):
            msg = " ".join(str(w.message).split())[:160]
            item = f"{ten}: {msg}"
            if item not in ly_do:
                ly_do.append(item)
    return ly_do


def _ly_do_tu_uoc_luong(ten: str, coef, se, ci_lo_log, ci_hi_log,
                        kiem_do_lon: bool = True) -> list:
    """Phép kiểm ĐỘC LẬP trên một hệ số (thang log): không dựa vào câu chữ cảnh báo.

    Vá 2026-09-27: kiem_do_lon=False cho HỆ SỐ CHẶN — độ lớn của nó phụ thuộc thang
    đo hiệp biến (vd tuổi tính bằng năm, không căn giữa ⇒ intercept −20 hoàn toàn hợp
    lệ), nên hai ngưỡng |hệ số| / sai số chuẩn làm báo đỏ giả. Hệ số chặn vẫn chịu
    phép kiểm không hữu hạn / CI tràn về 0 hoặc vô cùng."""
    ly_do = []
    vals = {"coef": coef, "se": se, "ci_lo": ci_lo_log, "ci_hi": ci_hi_log}
    for k, v in vals.items():
        if v is None:
            continue
        try:
            fv = float(v)
        except (TypeError, ValueError):
            ly_do.append(f"{ten}: {k} không phải số")
            continue
        if not np.isfinite(fv):
            ly_do.append(f"{ten}: {k} không hữu hạn")
    # Cận CI sau exp bằng 0 (tràn dưới) hoặc vô cùng (tràn trên).
    for k, v in (("cận dưới CI", ci_lo_log), ("cận trên CI", ci_hi_log)):
        if v is None:
            continue
        try:
            with np.errstate(over="ignore", under="ignore"):
                ev = float(np.exp(float(v)))
        except (TypeError, ValueError, OverflowError):
            continue
        if not np.isfinite(ev) or ev <= 0.0:
            ly_do.append(f"{ten}: {k} sau exp = {ev} (không hữu hạn/bằng 0)")
    if not kiem_do_lon:
        return ly_do
    try:
        if coef is not None and np.isfinite(float(coef)) and abs(float(coef)) > _NGUONG_HE_SO_LOG:
            ly_do.append(f"{ten}: |hệ số log| = {abs(float(coef)):.1f} > {_NGUONG_HE_SO_LOG:g}")
    except (TypeError, ValueError):
        pass
    try:
        if se is not None and np.isfinite(float(se)) and float(se) > _NGUONG_SE_LOG:
            ly_do.append(f"{ten}: sai số chuẩn = {float(se):.1f} > {_NGUONG_SE_LOG:g}")
    except (TypeError, ValueError):
        pass
    return ly_do


def _day_du(**so: Any) -> dict:
    """{"day_du": {…}}: chính các số vừa làm tròn, giữ nguyên độ chính xác. 30/12/2026 (người chấm độc lập): tóm tắt chỉ
    lưu số đã làm tròn bốn chữ số lẻ nên bản thảo làm tròn lần hai, 0,18349 ⇒ 0,1835 ⇒ «0,184», đúng ra là 0,183. Nơi in
    ít chữ số hơn thì làm tròn một lần từ đây. Giữ 10 chữ số có nghĩa: chữ số sau đó khác nhau giữa các máy. Số không
    hữu hạn ⇒ bỏ khoá đó."""
    ra = {}
    for k, v in so.items():
        x = [float(f"{float(i):.10g}") for i in v] if isinstance(v, (list, tuple)) else float(f"{float(v):.10g}")
        if all(math.isfinite(i) for i in (x if isinstance(x, list) else [x])):
            ra[k] = x
    return {"day_du": ra} if ra else {}


def _gan_co_khong_hoi_tu(entry: dict, ly_do: list, keys: tuple) -> dict:
    """Có lý do ⇒ gỡ con số khỏi khoá chính (HR/OR/CI/p), giữ số thô dưới khoá
    tên rõ là không tin cậy, gắn cờ khong_hoi_tu. Không có lý do ⇒ trả nguyên
    (không thêm khoá nào — giữ hợp đồng golden cho mô hình hội tụ)."""
    if not ly_do:
        return entry
    out = {k: v for k, v in entry.items() if k not in keys and k != "day_du"}
    out["so_tho_khong_tin_cay"] = {k: entry[k] for k in keys if k in entry}
    out["khong_hoi_tu"] = True
    out["ly_do"] = list(ly_do)
    return out


def _chay_fit_bat_canh_bao(fn):
    """Chạy fn() trong catch_warnings(record=True) cục bộ; trả (kết quả, cảnh báo)."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        kq = fn()
    return kq, list(caught)


def _gan_thong_tin_cum(out: dict, data: pd.DataFrame, cluster_col: str | None) -> dict:
    """Ghi rõ SE hiệu chỉnh cụm vào kết quả đa biến (N6). Không có cụm thì KHÔNG thêm khoá nào — đầu ra cũ giữ
    nguyên từng byte (golden GOLDEN-G6-001 là hợp đồng); vắng ``cov_type`` = SE thường."""
    if cluster_col:
        out["cov_type"] = "cluster"
        k = int(data[cluster_col].nunique())
        out["cluster"] = {"cot": cluster_col, "so_cum": k}
        out.setdefault("canh_bao", []).extend(canh_bao_so_cum(data[cluster_col]))
    return out


def chan_doan_tuyen_tinh(model, y: pd.Series, X: pd.DataFrame, co_cum: bool) -> dict:
    """Chẩn đoán giả định của hồi quy tuyến tính chính (05/12/2026 — G6-AUTO-15, NTC-G6-6; SAMPL PMID 25441757).

    • Breusch–Pagan (statsmodels `het_breuschpagan`, phần dư trên CÙNG ma trận dự báo): H0 phương sai sai số không đổi.
    • Chuẩn phần dư — Shapiro–Wilk (n < 50) / D'Agostino–Pearson (n ≥ 50), cùng quy tắc `detect_normality`: chỉ ghi
      thông tin (suy luận OLS vững với lệch chuẩn khi n lớn), không phải tiêu chí chặn.
    • HC3 (Long & Ervin 2000, Am Stat 54:217–224): β, KTC 95%, p với sai số vững — cách xử lý định sẵn khi Breusch–Pagan
      bác bỏ. Có hiệu chỉnh cụm ⇒ sai số sandwich theo cụm vốn vững với phương sai không đều ⇒ không tính thêm HC3.
    • Dạng tuyến tính — RESET (Ramsey 1969, bình phương trị dự đoán, 27/12/2026): chỉ ghi thông tin. Có hiệu chỉnh cụm
      ⇒ không tính, vì phép kiểm coi mọi quan sát là độc lập nên p nhỏ giả.
    Lỗi tính toán ⇒ ghi {"loi": …}, không bịa thống kê."""
    gd: dict = {}
    try:
        from statsmodels.stats.diagnostic import het_breuschpagan  # noqa: PLC0415

        lm, lm_p, _f, _f_p = het_breuschpagan(np.asarray(model.resid, float), np.asarray(X, float))
        gd["breusch_pagan"] = {"lm": round(float(lm), 3), "p": round(float(lm_p), 4)}
    except Exception as exc:  # noqa: BLE001 — chẩn đoán lỗi ⇒ ghi lỗi, G6-AUTO-15 coi là chưa đo được
        gd["breusch_pagan"] = {"loi": f"{type(exc).__name__}: {exc}"}
    r = np.asarray(model.resid, float)
    if HAS_SCIPY and len(r) >= 3:
        if len(r) < 50:
            _, p_n = sp_stats.shapiro(r[:5000])
            ten = "Shapiro–Wilk"
        else:
            _, p_n = sp_stats.normaltest(r)
            ten = "D'Agostino–Pearson"
        gd["chuan_phan_du"] = {"phuong_phap": ten, "p": round(float(p_n), 4)}
    if co_cum:
        gd["sai_so_vung"] = "sandwich theo cụm (vững với phương sai không đều)"
        return gd
    try:  # 27/12/2026: dạng tuyến tính, RESET của Ramsey 1969 (bình phương trị dự đoán); chỉ ghi thông tin
        from statsmodels.stats.diagnostic import linear_reset  # noqa: PLC0415

        p_r = linear_reset(sm.OLS(y, X).fit(), power=2, use_f=True).pvalue
        gd["dang_tuyen_tinh"] = {"phuong_phap": "RESET", "p": round(float(p_r), 4)}
    except Exception as exc:  # noqa: BLE001
        gd["dang_tuyen_tinh"] = {"loi": f"{type(exc).__name__}: {exc}"}
    try:
        m3 = sm.OLS(y, X).fit(cov_type="HC3")
        c3 = m3.conf_int()
        gd["hc3"] = [{"variable": str(v), "beta": round(float(m3.params[v]), 4),
                      "CI_95": [round(float(c3.loc[v, 0]), 4), round(float(c3.loc[v, 1]), 4)],
                      "p": round(float(m3.pvalues[v]), 4)} for v in m3.params.index if v != "const"]
    except Exception as exc:  # noqa: BLE001
        gd["hc3"] = {"loi": f"{type(exc).__name__}: {exc}"}
    return gd


def _cot_nhom(group_col: str, nhom_gia: dict | None) -> list:
    """Cột của biến nhóm trong ma trận dự báo: chính nó, hoặc các biến giả khi nhóm khai phân loại (23/12/2026)."""
    return list(nhom_gia["ten"]) if nhom_gia else [group_col]


def _kiem_chung_nhom(ten_cot, b, V, nhom_gia: dict, bac_tu_do_mau: float | None = None,
                     ly_do: list | None = None) -> dict:
    """Wald chung cho các hệ số của biến nhóm phân loại trong một mô hình đã khớp; mô hình không hội tụ ⇒ không báo số.
    `ten_cot` = tên tham số theo đúng thứ tự của `b`, `V`."""
    if ly_do:
        return {"loi": DONG_KHONG_HOI_TU}
    ten_cot = [str(t) for t in ten_cot]
    j = [ten_cot.index(t) for t in nhom_gia["ten"]]
    return NM.wald(np.asarray(b, float)[j], np.asarray(V, float)[np.ix_(j, j)], bac_tu_do_mau)


def multivariate_model(df: pd.DataFrame, outcome_col: str, group_col: str,
                        covariates: list, outcome_type: str = "auto",
                        cluster_col: str | None = None, *, nhom_gia: dict | None = None) -> dict:
    """Logistic (nhị phân) hoặc Linear regression (liên tục).

    Có ``cluster_col`` (2026-09-28, N6) ⇒ sai số chuẩn sandwich theo cụm (``cov_type='cluster'``) cho CẢ hai
    nhánh — ước lượng điểm không đổi, chỉ KTC/p phản ánh gom cụm. Dòng thiếu mã cụm bị loại cùng complete-case."""
    if not HAS_STATSMODELS:
        return {
            "error": "statsmodels chưa cài. Chạy: pip install statsmodels",
            "note": "[CẦN BỔ SUNG — Hồi quy đa biến cần statsmodels]",
        }
    if outcome_type == "auto":
        outcome_type = detect_var_type(df[outcome_col])

    available_covs = DV.hiep_bien_co(covariates, df.columns)
    predictors = _cot_nhom(group_col, nhom_gia) + available_covs
    if outcome_type == "binary":
        DV.kiem_01(df[outcome_col], outcome_col, "logistic — kết cục")
    data = df[[outcome_col] + predictors + ([cluster_col] if cluster_col else [])].dropna()
    btd_cum = int(data[cluster_col].nunique()) - 1 if cluster_col else None
    fit_cum = ({"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(data[cluster_col])[0]},
                "use_t": True}
               if cluster_col else {})

    # Audit 2026-07-11: EPV (Events-Per-Variable, Peduzzi 1996) cho hồi quy LOGISTIC
    # phải tính theo SỐ BIẾN CỐ (nhóm hiếm hơn của outcome nhị phân), không phải tổng
    # N — trước đây dùng chung len(data) cho cả 2 nhánh binary/liên tục, âm thầm
    # KHÔNG bảo vệ được trường hợp N lớn nhưng biến cố hiếm (vd 500 dòng, 25 biến cố).
    if outcome_type == "binary":
        y_raw = data[outcome_col]
        n_events = int(min((y_raw == y_raw.unique()[0]).sum(), (y_raw != y_raw.unique()[0]).sum())) \
            if y_raw.nunique() == 2 else len(data)
        if n_events < len(predictors) * 10:
            # 23/11/2026: đánh dấu rào EPV (khác cảnh báo cỡ mẫu của kết cục liên tục) — main() chạy phương pháp biến
            # cố hiếm SAP §5 đã khai (`--bien-co-hiem`) thay cho mô hình bị chặn.
            return {"warning": f"Số biến cố (nhóm hiếm hơn) {n_events} có thể không đủ EPV "
                                f"cho {len(predictors)} biến dự báo (cần ≥ 10 biến cố/biến — Peduzzi 1996).",
                    "rao_epv": True, "so_bien_co": n_events, "so_tham_so": len(predictors)}
    elif len(data) < len(predictors) * 10:
        return {"warning": f"Cỡ mẫu {len(data)} có thể không đủ cho {len(predictors)} biến dự báo."}

    # 17/11/2026 (việc treo từ 14/11): hiệp biến CHỮ (vd nghề: cong_chuc/nong_dan/khac) được get_dummies mã hoá nhưng
    # pandas 3 trả cột giả kiểu bool ⇒ trộn với cột số thành mảng object ⇒ statsmodels từ chối («Pandas data cast to
    # numpy dtype of object») và mô hình bị báo nhầm «không hội tụ». Ép float — cùng cách nhánh Poisson đã làm.
    X = pd.get_dummies(data[predictors], drop_first=True).astype(float)
    if loi := DV.loi_thieu_hang(X):  # 23/12/2026: OLS chia hệ số cho hai biến cộng tuyến, KTC hẹp như thật
        return {"error": loi}
    X = sm.add_constant(X)
    y = data[outcome_col].astype(float)

    try:
        if outcome_type == "binary":
            model, caught = _chay_fit_bat_canh_bao(
                lambda: sm.Logit(y, X).fit(disp=False, maxiter=200, **fit_cum))
            coefs = model.params
            conf = model.conf_int()
            bse = model.bse
            converged = model.mle_retvals.get("converged", True)
            # Lý do cấp MÔ HÌNH (cảnh báo, converged=False, bất kỳ hệ số nào — hằng số
            # chỉ bị kiểm không hữu hạn/CI tràn, không kiểm độ lớn) ⇒ MỌI ước lượng
            # của mô hình đều không tin cậy.
            ly_do_mo_hinh = _ly_do_tu_canh_bao(caught)
            if converged is False:
                ly_do_mo_hinh.append("statsmodels mle_retvals['converged'] = False")
            for var in coefs.index:
                ly_do_mo_hinh.extend(_ly_do_tu_uoc_luong(
                    str(var), coefs[var], bse[var], conf.loc[var, 0], conf.loc[var, 1],
                    kiem_do_lon=(var != "const")))
            results = []
            for var in coefs.index:
                if var == "const":
                    continue
                with np.errstate(over="ignore", under="ignore"):
                    or_adj = round(float(np.exp(coefs[var])), 3)
                    ci_low = round(float(np.exp(conf.loc[var, 0])), 3)
                    ci_up = round(float(np.exp(conf.loc[var, 1])), 3)
                    goc = _day_du(OR_adj=np.exp(coefs[var]), CI_95=np.exp(conf.loc[var].astype(float)).tolist(),
                                  p=model.pvalues[var])
                p = round(float(model.pvalues[var]), 4)
                results.append(_gan_co_khong_hoi_tu(
                    {"variable": var, "OR_adj": or_adj, "CI_95": [ci_low, ci_up], "p": p, **goc},
                    ly_do_mo_hinh, ("OR_adj", "CI_95", "p")))
            out = {"model": "logistic", "n": len(data), "aic": round(model.aic, 2),
                   "results": results, "convergence": converged,
                   # 05/12/2026 (G6-AUTO-15): EPV của mô hình ĐÃ chạy — Peduzzi 1996 (≥ 10 biến cố/tham số)
                   "so_bien_co": n_events, "so_tham_so": len(predictors)}
            if nhom_gia:
                out[NM.KHOA] = NM.khoi(group_col, nhom_gia, results, _kiem_chung_nhom(
                    X.columns, model.params, model.cov_params(), nhom_gia, btd_cum, ly_do_mo_hinh))
            if ly_do_mo_hinh:
                out["khong_hoi_tu"] = True
                out["ly_do"] = ly_do_mo_hinh
            return _gan_thong_tin_cum(out, data, cluster_col)
        else:
            model = sm.OLS(y, X).fit(**fit_cum)
            coefs = model.params
            conf = model.conf_int()
            gia_dinh = chan_doan_tuyen_tinh(model, y, X, bool(cluster_col))
            results = []
            for var in coefs.index:
                if var == "const":
                    continue
                beta = round(float(coefs[var]), 4)
                ci = [round(float(conf.loc[var, 0]), 4), round(float(conf.loc[var, 1]), 4)]
                p = round(float(model.pvalues[var]), 4)
                results.append({"variable": var, "beta": beta, "CI_95": ci, "p": p,
                                **_day_du(beta=coefs[var], CI_95=conf.loc[var].tolist(), p=model.pvalues[var])})
            out = {"model": "linear", "n": len(data), "r_squared": round(model.rsquared, 4),
                   "results": results, "gia_dinh": gia_dinh}
            if nhom_gia:
                out[NM.KHOA] = NM.khoi(group_col, nhom_gia, results, _kiem_chung_nhom(
                    X.columns, model.params, model.cov_params(), nhom_gia,
                    btd_cum if cluster_col else float(model.df_resid)))
            return _gan_thong_tin_cum(out, data, cluster_col)
    except Exception as e:
        # Lỗi ở đây gồm cả lỗi DỮ LIỆU (kiểu biến, ma trận suy biến) — không chỉ không hội tụ; ghi đúng bản chất.
        return {"error": str(e), "note": "[CẦN BIOSTATISTICIAN — mô hình không chạy được (dữ liệu đầu vào, ma trận "
                                         "suy biến hoặc không hội tụ): xem «error»]"}


def _fit_clogit(y: pd.Series, X: pd.DataFrame, nhom: pd.Series) -> tuple:
    """Một mô hình logistic có điều kiện (statsmodels ConditionalLogit, Newton — hợp lý có điều kiện CHÍNH XÁC, cùng
    phương pháp `survival::clogit(method = "exact")` của R). Trả (kết quả, cảnh báo bắt được)."""
    from statsmodels.discrete.conditional_models import ConditionalLogit  # noqa: PLC0415

    return _chay_fit_bat_canh_bao(
        lambda: ConditionalLogit(y, X, groups=nhom.to_numpy()).fit(method="newton", maxiter=200, disp=False))


def _dong_or_clogit(model, var: str, ly_do_mo_hinh: list) -> dict:
    conf = model.conf_int()
    with np.errstate(over="ignore", under="ignore"):
        r = {"variable": var, "OR_adj": round(float(np.exp(model.params[var])), 3),
             "CI_95": [round(float(np.exp(conf.loc[var, 0])), 3), round(float(np.exp(conf.loc[var, 1])), 3)],
             "p": round(float(model.pvalues[var]), 4),
             **_day_du(OR_adj=np.exp(model.params[var]), CI_95=np.exp(conf.loc[var].astype(float)).tolist(),
                       p=model.pvalues[var])}
    return _gan_co_khong_hoi_tu(r, ly_do_mo_hinh, ("OR_adj", "CI_95", "p"))


def conditional_logit_model(df: pd.DataFrame, outcome_col: str, group_col: str, covariates: list,
                            bo_ghep_col: str, *, nhom_gia: dict | None = None) -> dict:
    """Hồi quy logistic CÓ ĐIỀU KIỆN theo bộ ghép (bệnh–chứng ghép cặp CÁ THỂ — 23/11/2026; SAP §4 họ `logistic_dk`).

    Hợp lý có điều kiện trên từng bộ ghép (`bo_ghep_col` = mã bộ ghép thật của dữ liệu): tham số chặn riêng của từng
    bộ bị khử, nên ước lượng không lệch như logistic không điều kiện trên dữ liệu ghép cá thể (Breslow & Day 1980).
    Trả OR hiệu chỉnh (phơi nhiễm + hiệp biến) và OR thô CÓ ĐIỀU KIỆN (chỉ phơi nhiễm) trên CÙNG tập ca, KTC Wald, p z.
    Bộ ghép toàn ca hoặc toàn chứng không mang thông tin (loại khỏi hợp lý — như R clogit), vẫn đếm vào `n`.
    Biến HẰNG trong mọi bộ ghép (biến dùng để ghép, vd giới khi ghép đúng giới) không ước lượng được ⇒ LỖI có tên biến
    (đặc tả bỏ biến đó khỏi covariates) — không tự loại im lặng. Rào EPV như multivariate_model (số ca hoặc chứng, nhóm
    ít hơn, < 10 × số biến) ⇒ cảnh báo `rao_epv`."""
    if not HAS_STATSMODELS:
        return {"error": "statsmodels chưa cài. Chạy: pip install statsmodels",
                "note": "[CẦN BỔ SUNG — Hồi quy có điều kiện cần statsmodels]"}
    if bo_ghep_col not in df.columns:
        return {"error": f"cột mã bộ ghép «{bo_ghep_col}» không có trong dữ liệu"}
    available_covs = DV.hiep_bien_co(covariates, df.columns)
    predictors = _cot_nhom(group_col, nhom_gia) + available_covs
    DV.kiem_01(df[outcome_col], outcome_col, "logistic có điều kiện — kết cục (ca/chứng)")
    data = df[[outcome_col] + predictors + [bo_ghep_col]].dropna()
    muc_y = sorted(data[outcome_col].unique())
    if len(muc_y) != 2:
        return {"error": f"kết cục «{outcome_col}» có {len(muc_y)} giá trị (cần đúng 2: ca / chứng)"}
    y = (data[outcome_col] == muc_y[-1]).astype(float)
    bo = data[bo_ghep_col]
    so_ca_bo = y.groupby(bo).sum()
    thong_tin = y.groupby(bo).transform(lambda s: s.nunique() > 1).astype(bool)
    chung = {"model": "logistic_dk", "n": int(len(data)), "bo_ghep": bo_ghep_col, "so_bo_ghep": int(bo.nunique()),
             "so_bo_thong_tin": int(y[thong_tin].groupby(bo[thong_tin]).ngroups),
             "n_thong_tin": int(thong_tin.sum()), "ca_toi_da_moi_bo": int(so_ca_bo.max()),
             "bien_co": str(muc_y[-1])}
    n_events = int(min(y.sum(), len(y) - y.sum()))
    if n_events < len(predictors) * 10:
        return {"warning": f"Số biến cố (nhóm hiếm hơn) {n_events} có thể không đủ EPV cho {len(predictors)} biến "
                           "dự báo (cần ≥ 10 biến cố/biến — Peduzzi 1996).",
                "rao_epv": True, "so_bien_co": n_events, "so_tham_so": len(predictors), **chung}
    X = pd.get_dummies(data[predictors], drop_first=True).astype(float)
    y_i, X_i, bo_i = y[thong_tin], X[thong_tin], bo[thong_tin]
    hang = [c for c in X.columns if bool((X_i.groupby(bo_i)[c].nunique() <= 1).all())]
    if hang:
        return {"error": f"biến {', '.join(hang)} HẰNG trong mọi bộ ghép (biến dùng để ghép) — hồi quy có điều kiện "
                         "không ước lượng được; bỏ khỏi covariates của đặc tả", **chung}
    if loi := DV.loi_thieu_hang(X_i, bo_i):
        return {"error": loi, **chung}
    # chỉ nhóm CHỮ mới dò theo tiền tố <cột>_<mức> của get_dummies: hiệp biến «nhom_tuoi» cũng bắt đầu bằng «nhom_»
    cot_nhom = _cot_nhom(group_col, nhom_gia)
    if cot_nhom[0] not in X.columns:
        cot_nhom = [c for c in X.columns if c.startswith(f"{group_col}_")]
    try:
        model, caught = _fit_clogit(y_i, X_i, bo_i)
        ly_do = _ly_do_tu_canh_bao(caught)
        for var in model.params.index:
            conf = model.conf_int()
            ly_do.extend(_ly_do_tu_uoc_luong(str(var), model.params[var], model.bse[var], conf.loc[var, 0],
                                             conf.loc[var, 1], kiem_do_lon=True))
        results = [_dong_or_clogit(model, str(v), ly_do) for v in model.params.index]
        tho, caught_t = _fit_clogit(y_i, X_i[cot_nhom], bo_i)
        ly_do_t = _ly_do_tu_canh_bao(caught_t)
        crude = [_dong_or_clogit(tho, str(v), ly_do_t) for v in tho.params.index]
    except Exception as e:  # noqa: BLE001 — ma trận suy biến/không hội tụ: ghi đúng bản chất như multivariate_model
        return {"error": str(e), "note": "[CẦN BIOSTATISTICIAN — hồi quy có điều kiện không chạy được]", **chung}
    out = {**chung, "results": results, "crude": crude, "convergence": not ly_do,
           "phuong_phap": "hợp lý có điều kiện chính xác (statsmodels ConditionalLogit, Newton); KTC Wald, p z",
           # 05/12/2026 (G6-AUTO-15): EPV của mô hình ĐÃ chạy (rào EPV ở trên dùng cùng hai số này)
           "so_bien_co": n_events, "so_tham_so": len(predictors)}
    if nhom_gia:
        out[NM.KHOA] = NM.khoi(group_col, nhom_gia, results, _kiem_chung_nhom(
            model.params.index, model.params, model.cov_params(), nhom_gia, ly_do=ly_do))
        out["nhom_phan_loai_tho"] = NM.khoi(group_col, nhom_gia, crude, _kiem_chung_nhom(
            tho.params.index, tho.params, tho.cov_params(), nhom_gia, ly_do=ly_do_t))
    if ly_do:
        out["khong_hoi_tu"] = True
        out["ly_do"] = ly_do
    return out


# ════════════════════════════════════════════════════════════════════════════
# 6a. MULTIPLE IMPUTATION (thay complete-case khi có dữ liệu thiếu) — vá 2026-07-15
# ════════════════════════════════════════════════════════════════════════════

class LoiBienPhanLoai(ValueError):
    """Hiệp biến khai phân loại không mở rộng được thành biến giả (mã không phải số nguyên ≥ 0, < 2 mức, trùng tên)."""


def mo_rong_bien_gia(df: pd.DataFrame, cot_phan_loai: list) -> tuple[pd.DataFrame, dict]:
    """F2 (14/11/2026): hiệp biến PHÂN LOẠI mã số (radio REDCap: khung giờ 1–4, nhóm đối tượng 1–4…) ⇒ biến giả
    TƯỜNG MINH `<cột>_<mã>` cho mọi mã trừ mã NHỎ NHẤT (tham chiếu). Trước bản vá cả Python, SPSS lẫn R đều coi cột mã
    số là LIÊN TỤC (xu hướng tuyến tính theo mã) — kiểm chéo vẫn «khớp» nhưng mô hình LỆCH SAP («biến phân loại k mức
    tính k−1»). Cùng tên biến giả ở Python · SPSS · R ⇒ phép đối chiếu theo tên dùng lại được.

    Chỉ nhận mã nguyên ≥ 0 (bộ dữ liệu khoá đã qua làm sạch: mã thiếu chữ đã thành ô trống). Biến giả thiếu khi cột gốc
    thiếu. Trả (df có thêm cột, {cột: {tham_chieu, muc, ten}})."""
    ra = df.copy()
    bg: dict = {}
    for c in cot_phan_loai:
        if c not in ra.columns:
            raise LoiBienPhanLoai(f"hiệp biến phân loại «{c}» không có trong dữ liệu")
        s = pd.to_numeric(ra[c], errors="coerce")
        hong = ra[c].notna() & s.isna()
        if hong.any():
            vd = ra.loc[hong, c].astype(str).unique()[:3].tolist()
            raise LoiBienPhanLoai(f"«{c}» có giá trị không phải số ({vd}) — xử lý mã thiếu khi làm sạch trước khi khoá")
        v = s.dropna()
        if ((v % 1) != 0).any() or (v < 0).any():
            raise LoiBienPhanLoai(f"«{c}» cần mã nguyên ≥ 0 (mã lựa chọn REDCap)")
        muc = sorted({int(x) for x in v})
        if len(muc) < 2:
            raise LoiBienPhanLoai(f"«{c}» chỉ có {len(muc)} mức — không làm biến phân loại được")
        ten = []
        for m in muc[1:]:
            t = f"{c}_{m}"
            if t in ra.columns:
                raise LoiBienPhanLoai(f"tên biến giả «{t}» trùng một cột dữ liệu — đổi tên cột")
            ra[t] = (s == m).astype(float).where(s.notna())
            ten.append(t)
        bg[c] = {"tham_chieu": str(muc[0]), "muc": [str(m) for m in muc[1:]], "ten": ten}
    return ra, bg


def mo_rong_hiep_bien(covariates: list, bien_gia: dict) -> list:
    """Danh sách hiệp biến đưa vào mô hình: cột phân loại ⇒ các biến giả của nó (giữ thứ tự)."""
    return [t for c in covariates for t in (bien_gia[c]["ten"] if c in bien_gia else [c])]


def so_cum_co_ma(ma_cum) -> tuple:
    """(G — số cụm CÓ MÃ, số cụm dùng khi tính phương sai) của một cột cụm mà người thiếu mã đã nhận mã riêng một người
    (`PSB.TIEN_TO_THIEU_MA`). 23/12/2026."""
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415 — nạp trễ: mô-đun đó nạp lại tệp này

    ma = pd.Series(ma_cum).dropna().astype(str)
    return int(ma[~ma.str.startswith(PSB.TIEN_TO_THIEU_MA)].nunique()), int(ma.nunique())


def he_so_phuong_sai_cum(so_cum: int, so_cum_phuong_sai: int) -> float:
    """Hệ số đổi hiệu chỉnh mẫu nhỏ CR1 từ mọi cụm (Ga, gồm cụm một người của người thiếu mã) sang số cụm có mã G:
    [G/(G−1)] ÷ [Ga/(Ga−1)]. Tổng sandwich vẫn cộng trên mọi cụm; chỉ hệ số và bậc tự do theo G."""
    return (so_cum / (so_cum - 1)) / (so_cum_phuong_sai / (so_cum_phuong_sai - 1))


def ly_do_khong_ktc(cluster_col: str, so_cum: int) -> str:
    return (f"chỉ có {so_cum} cụm có mã ở cột «{cluster_col}» — không ước lượng được phương sai theo cụm, chỉ báo ước "
            "lượng điểm")


def poisson_pr_model(df: pd.DataFrame, outcome_col: str, group_col: str, covariates: list,
                     bien_gia: dict | None = None, cluster_col: str | None = None, *,
                     dem_cum_co_ma: bool = False) -> dict:
    """F2 (14/11/2026): hồi quy POISSON liên kết log, phương sai VỮNG HC0 (sandwich — Zou 2004, PMID 15033648; Barros
    & Hirakata 2003, PMID 14567763) ⇒ tỷ số tỷ lệ hiện mắc (PR) cho kết cục nhị phân 0/1 (SAP BTM mục tiêu 3).

    PR THÔ từng biến (biến phân loại: các biến giả của nó cùng một mô hình) và PR HIỆU CHỈNH (mô hình đầy đủ) — CÙNG
    tập ca đầy đủ mọi biến của mô hình đầy đủ (để thô và hiệu chỉnh so được với nhau; SPSS/R lọc y hệt). Hiệu chỉnh
    cụm: 16/11/2026 (giả lập biến thể «RCT theo cụm») — có ``cluster_col`` ⇒ sai số chuẩn sandwich THEO CỤM
    (``cov_type='cluster'``, hiệu chỉnh mẫu nhỏ G/(G−1)·(N−1)/(N−K) = R ``vcovCL(type="HC1")``; Zou & Donner, PMID
    22072596) + suy luận t(G−1) — cùng quy ước logistic/tuyến tính theo cụm (N11). Bản cũ trả lỗi ⇒ thử nghiệm cụm
    không có ước lượng PR nào. Dòng thiếu mã cụm bị loại cùng complete-case.

    ``dem_cum_co_ma`` (23/12/2026, quy tắc cụm `luon_theo_cum`): người thiếu mã đã nhận mã riêng một người và ở lại mô
    hình; sandwich cộng trên mọi cụm nhưng hiệu chỉnh mẫu nhỏ và bậc tự do t(G−1) dùng G = số cụm CÓ MÃ trong tập ca
    khớp. G < 2 ⇒ chỉ báo PR, không KTC, không p (`khong_ktc`)."""
    if not HAS_STATSMODELS:
        return {"error": "statsmodels chưa cài. Chạy: pip install statsmodels"}
    bien_gia = bien_gia or {}
    goc = [group_col] + DV.hiep_bien_co(covariates, df.columns)
    DV.kiem_01(df[outcome_col], outcome_col, "Poisson vững cho PR — kết cục")
    nhom_bien = [(b, bien_gia[b]["ten"] if b in bien_gia else [b]) for b in goc]
    cot = [outcome_col] + [t for _b, ds in nhom_bien for t in ds]
    if cluster_col:
        data = df[cot].apply(pd.to_numeric, errors="coerce").assign(_cum_=df[cluster_col]).dropna()
        so_cum = so_cum_ps = int(data["_cum_"].nunique())
        if dem_cum_co_ma:
            so_cum, so_cum_ps = so_cum_co_ma(data["_cum_"])
        if so_cum < 2 and not dem_cum_co_ma:
            return {"error": f"Cột cụm «{cluster_col}» chỉ có {so_cum} giá trị — không hiệu chỉnh cụm được.",
                    "note": "[CẦN THỐNG KÊ VIÊN]"}
        fit_kw = {"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(data["_cum_"])[0]}, "use_t": True}
        if so_cum_ps < 2:  # một cụm duy nhất: chỉ cần ước lượng điểm
            fit_kw = {"cov_type": "HC0"}
        data = data.drop(columns="_cum_")
    else:
        data = df[cot].apply(pd.to_numeric, errors="coerce").dropna()
        fit_kw = {"cov_type": "HC0"}
    y = data[outcome_col].astype(float)
    if len(data) == 0 or y.sum() == 0:
        return {"error": "không có ca đầy đủ dữ liệu hoặc không có biến cố"}
    if loi := DV.loi_thieu_hang(data[[t for _b, ds in nhom_bien for t in ds]]):
        return {"error": loi}
    khong_ktc = ly_do_khong_ktc(cluster_col, so_cum) if cluster_col and so_cum < 2 else None
    nhom_gia, kd_nhom = bien_gia.get(group_col), []  # 23/12/2026: biến nhóm phân loại ⇒ kiểm định chung

    def khop(ds: list) -> tuple:
        X = sm.add_constant(data[ds].astype(float), has_constant="add")
        m, caught = _chay_fit_bat_canh_bao(
            lambda: sm.GLM(y, X, family=sm.families.Poisson()).fit(maxiter=200, **fit_kw))
        ly_do = _ly_do_tu_canh_bao(caught)
        if not getattr(m, "converged", True):
            ly_do.append("statsmodels GLM converged = False")
        if nhom_gia and set(nhom_gia["ten"]) <= set(ds):
            if khong_ktc:
                kd = {"khong_ktc": khong_ktc}
            else:
                he = he_so_phuong_sai_cum(so_cum, so_cum_ps) if dem_cum_co_ma and cluster_col else 1.0
                kd = _kiem_chung_nhom(m.params.index, m.params, np.asarray(m.cov_params()) * he, nhom_gia,
                                      so_cum - 1 if cluster_col else None, ly_do)
            kd_nhom.append(kd)  # lần đầu: mô hình thô của biến nhóm; lần sau cùng: mô hình đầy đủ
        if khong_ktc:
            return m, None, None, ly_do
        bse, conf, pv = m.bse, m.conf_int(), m.pvalues
        if dem_cum_co_ma and cluster_col:
            bse = m.bse * np.sqrt(he_so_phuong_sai_cum(so_cum, so_cum_ps))
            ci, p = _suy_luan_t_cum(m.params, bse, so_cum)
            conf, pv = pd.DataFrame(ci, index=m.params.index), pd.Series(p, index=m.params.index)
        for v in m.params.index:
            ly_do.extend(_ly_do_tu_uoc_luong(str(v), m.params[v], bse[v], conf.loc[v, 0], conf.loc[v, 1],
                                             kiem_do_lon=(v != "const")))
        return m, conf, pv, ly_do

    def dong(m, conf, pv, ly_do: list, ds: list, khoa: str) -> list:
        ra = []
        for v in ds:
            with np.errstate(over="ignore", under="ignore"):
                e = {"variable": v, khoa: round(float(np.exp(m.params[v])), 4)}
                if conf is None:
                    e |= {"CI_95": [None, None], "p": None, "khong_ktc": khong_ktc}
                else:
                    e |= {"CI_95": [round(float(np.exp(conf.loc[v, 0])), 4), round(float(np.exp(conf.loc[v, 1])), 4)],
                          "p": round(float(pv[v]), 4),
                          **_day_du(**{khoa: np.exp(m.params[v])}, p=pv[v],
                                    CI_95=np.exp(conf.loc[v].astype(float)).tolist())}
            ra.append(_gan_co_khong_hoi_tu(e, ly_do, (khoa, "CI_95", "p")))
        return ra

    try:
        tho = []
        for _b, ds in nhom_bien:
            m, conf, pv, ly_do = khop(ds)
            tho += dong(m, conf, pv, ly_do, ds, "PR")
        tat_ca = [t for _b, ds in nhom_bien for t in ds]
        m, conf, pv, ly_do = khop(tat_ca)
        out = {"model": "poisson_robust_cluster" if cluster_col else "poisson_robust_hc0", "n": len(data),
               "n_bien_co": int(y.sum()),
               "phuong_sai": (f"sandwich theo cụm «{cluster_col}» (CR1: G/(G−1)·(N−1)/(N−K), suy luận t(G−1)) — Zou & "
                              "Donner, PMID 22072596" if cluster_col else "HC0 (sandwich) — Zou 2004 PMID 15033648"),
               "tho": tho, "results": dong(m, conf, pv, ly_do, tat_ca, "PR_adj"),
               "nhom_bien": {b: ds for b, ds in nhom_bien},
               # 05/12/2026 (G6-AUTO-15): χ² Pearson / bậc tự do phần dư — chỉ là thông tin: sai số vững (sandwich)
               # không dựa trên giả định phương sai = trung bình (Zou 2004, PMID 15033648)
               "phan_tan_pearson": (round(float(m.pearson_chi2 / m.df_resid), 4)
                                    if getattr(m, "df_resid", 0) else None)}
        if cluster_col:
            out.update(cov_type="cluster", cluster={"cot": cluster_col, "so_cum": so_cum,
                                                    **({"so_cum_phuong_sai": so_cum_ps} if dem_cum_co_ma else {})})
        if khong_ktc:
            out["khong_ktc"] = khong_ktc
        if nhom_gia:
            out[NM.KHOA] = NM.khoi(group_col, nhom_gia, out["results"], kd_nhom[-1])
            out["nhom_phan_loai_tho"] = NM.khoi(group_col, nhom_gia, tho, kd_nhom[0])
        if ly_do:
            out["khong_hoi_tu"] = True
            out["ly_do"] = ly_do
        return out
    except Exception as e:  # noqa: BLE001 — mọi lỗi khớp mô hình ⇒ báo, không sập cả lượt phân tích
        return {"error": str(e), "note": "[CẦN BIOSTATISTICIAN — mô hình Poisson không hội tụ]"}


#: Nguồn phương pháp của bộ gán đa trị tự lập (22/11/2026): gán thụ động (gán biến nguồn rồi tính lại biến phái sinh)
#: và luật Rubin gộp ước lượng — White IR, Royston P, Wood AM. Stat Med 2011;30(4):377-99 (PMID 21225900,
#: doi:10.1002/sim.4067; đã kiểm rút bài 22/11/2026: không rút); luật gộp gốc: Rubin DB 1987 (sách, không có PMID).
NGUON_MI_TU_LAP = "White, Royston & Wood, Stat Med 2011 (PMID 21225900)"


#: 23/11/2026 — nguồn của gán đa trị cho bệnh–chứng ghép cặp (đã tra PubMed, kiểm rút bài: chưa rút)
NGUON_MI_GHEP_CAP = ("Seaman & Keogh, Biometrics 2015 (PMID 26237003) — gán theo phương trình nối tiếp gồm ca/chứng và "
                     "các biến ghép, phân tích có điều kiện trong từng bộ, gộp Rubin")
LOI_MI_THIEU_BIEN_GHEP = ("dữ liệu ghép cặp cá thể có giá trị thiếu nhưng đặc tả chưa khai biến dùng để ghép "
                          "(bien_ghep) — mô hình gán phải gồm tình trạng ca/chứng và các biến ghép (Seaman & "
                          "Keogh 2015, PMID 26237003); không gán thiếu cấu trúc ghép")


#: 24/11/2026 — BỘ GÁN PMM của MỌI đường gán đa trị (`_mi_tu_lap`, `_mi_ghep_cap`, `multiple_imputation_model`). Thay
#: `statsmodels.imputation.mice.MICEData.impute_pmm` sau khi đo được ba lỗi phương pháp của nó: (1) `np.argsort` KHÔNG
#: ổn định trên trung bình dự đoán trùng hàng loạt (biến dự báo rời rạc ⇒ vài mức) — numpy dùng bản sắp xếp SIMD theo
#: CPU nên thứ tự trong nhóm trùng, và do đó người cho mẫu, khác nhau theo máy (λ_x1 = 0,15 / 0,29 / 0,59 trên SkylakeX
#: / Accelerate / Haswell, cùng dữ liệu, cùng hạt giống); (2) cửa sổ `searchsorted ± k` giống nhau cho mọi ca thiếu cùng
#: trung bình dự đoán ⇒ cả ô dùng chung một nhóm nhỏ người cho; (3) so khớp kiểu 2 (cả hai phía dùng tham số đã nhiễu).
#: Cách mới — PMM kiểu 1 với tham số BOOTSTRAP:
#:   • mỗi lần gán một biến: rút mẫu bootstrap các ca quan sát, ước lượng hồi quy trên mẫu đó (β*) — bất định tham số;
#:   • người cho = các ca của mẫu bootstrap; trung bình dự đoán của người cho VÀ người nhận cùng tính bằng β*;
#:   • với TỪNG ca thiếu: k người cho gần nhất, phá thế trùng NGẪU NHIÊN riêng cho ca đó (chọn đều trong toàn bộ nhóm
#:     trùng ở khoảng cách thứ k), rồi lấy một người trong k — k = 10 theo Morris, White & Royston 2014 (PMID 24903709,
#:     doi:10.1186/1471-2288-14-75: tránh một người cho, khuyên khoảng 10);
#:   • biến dự báo rời rạc ⇒ quy về gán nóng Bayes xấp xỉ (ABB) theo ô — đúng lý thuyết khi thiếu ngẫu nhiên (Rubin &
#:     Schenker, JASA 1986, doi:10.1080/01621459.1986.10478280); biến dự báo phân loại vào mô hình gán dạng biến giả;
#:   • mỗi bộ gán là MỘT chuỗi độc lập (khởi tạo bằng rút ngẫu nhiên từ giá trị quan sát, SO_VONG_GAN vòng) — không lấy
#:     các bộ liền nhau của cùng một chuỗi.
#: Tất định theo hạt giống (numpy PCG64), không phụ thuộc CPU: sắp xếp ổn định, trung bình dự đoán làm tròn 10 chữ số
#: theo đơn vị độ lệch chuẩn trước khi so (sai khác bit cuối của BLAS không đổi nhóm trùng).
K_NGUOI_CHO_PMM = 10
SO_VONG_GAN = 10
HAT_GIONG_MI = 20261124
NGUON_PMM = ("PMM kiểu 1 tham số bootstrap, k = 10 người cho chọn riêng từng ca, phá thế trùng ngẫu nhiên — Morris, "
             "White & Royston 2014 (PMID 24903709); dự báo rời rạc ⇒ ABB theo ô (Rubin & Schenker 1986, "
             "doi:10.1080/01621459.1986.10478280)")


def _ma_tran_mi(b: pd.DataFrame, predictors: list, muc: dict) -> pd.DataFrame:
    """Ma trận dự báo của MỘT bộ đã gán: biến phân loại (có trong `muc`) ⇒ biến giả <cột>_<mã>, bỏ mức đầu."""
    X = pd.DataFrame(index=b.index)
    for c in predictors:
        if c in muc:
            for m in muc[c][1:]:
                X[f"{c}_{int(m)}"] = (b[c] == m).astype(float)
        else:
            X[c] = b[c].astype(float)
    return X


def _mi_ghep_cap(df: pd.DataFrame, outcome_col: str, predictors: list, bo_ghep: str, bien_ghep: list,
                 n_imputations: int, bien_gia: dict | None = None, hat_giong: int = HAT_GIONG_MI,
                 bien_phu_tro: list | None = None, phu_tro_phan_loai=(), **gan) -> dict:
    """Gán đa trị cho bệnh–chứng GHÉP CẶP CÁ THỂ (23/11/2026; Seaman & Keogh 2015, PMID 26237003 — cách thứ nhất, hiệu
    quả nhất trong mô phỏng của bài): mô hình gán theo phương trình nối tiếp (`BoGanPMM`, 24/11/2026: PMM kiểu 1 tham số
    bootstrap) cho từng biến thiếu, biến dự báo = tình trạng ca/chứng, phơi nhiễm, hiệp biến VÀ các biến dùng để ghép
    (giữ cấu trúc ghép — biến ghép không vào mô hình phân tích); mỗi bộ một chuỗi độc lập (như `_mi_tu_lap`).
    Trong mỗi bộ gán: hồi quy logistic CÓ ĐIỀU KIỆN theo bộ ghép (cùng hàm `_fit_clogit` của mô hình chính) trên bộ mang
    thông tin; gộp luật Rubin (`_gop_rubin`), KTC/p theo z. Mã bộ ghép không vào mô hình gán. `gan`: xem
    `_cac_bo_da_gan`."""
    bien_gia = bien_gia or {}
    cot_gan = [outcome_col] + predictors + [b for b in bien_ghep if b not in predictors and b != outcome_col]
    cot_gan += [b for b in bien_phu_tro or [] if b not in cot_gan]
    data = df[df[bo_ghep].notna()].reset_index(drop=True)
    khung = data[cot_gan].apply(pd.to_numeric, errors="coerce")
    if khung[outcome_col].isna().any():
        raise LoiGanDaTri("tình trạng ca/chứng thiếu ở một số hàng — không gán biến định nghĩa bộ ghép")
    if khung.isna().all().any():
        raise LoiGanDaTri("cột không có giá trị quan sát nào: " + ", ".join(khung.columns[khung.isna().all()]))
    bo_da_gan, tt_gan = _cac_bo_da_gan(khung, None, [c for c in cot_gan if c in bien_gia or c in phu_tro_phan_loai],
                                       n_imputations, hat_giong, **gan)  # mỗi bộ một chuỗi độc lập
    muc_y = sorted(khung[outcome_col].unique())
    y = pd.Series((khung[outcome_col] == muc_y[-1]).astype(float).to_numpy())
    bo = data[bo_ghep]
    thong_tin = y.groupby(bo).transform(lambda t: t.nunique() > 1).astype(bool).to_numpy()
    he_so, hiep_ps, canh_bao, ten = [], [], [], None
    muc = {c: sorted({float(x) for b in bo_da_gan for x in b[c].unique()}) for c in predictors if c in bien_gia}
    for b in bo_da_gan:
        X = _ma_tran_mi(b, predictors, muc)
        if loi := DV.loi_thieu_hang(X[thong_tin], bo[thong_tin]):
            raise LoiGanDaTri(loi)
        r, caught = _fit_clogit(y[thong_tin], X[thong_tin], bo[thong_tin])
        canh_bao += caught
        if ten is None:
            ten = list(r.params.index)
        elif list(r.params.index) != ten:
            raise LoiGanDaTri("tham số mô hình khác nhau giữa các bộ gán")
        he_so.append(np.asarray(r.params, dtype=float))
        hiep_ps.append(np.asarray(r.cov_params(), dtype=float))
    q_bar, se, lam = _gop_rubin(he_so, hiep_ps)
    u_bo = _ps_trong_bo(hiep_ps)
    z = float(sp_stats.norm.ppf(0.975))
    ly_do = _ly_do_tu_canh_bao(canh_bao)
    nhom, kd = predictors[0], None  # cột đầu của `predictors` là biến nhóm (multiple_imputation_model)
    if nhom in muc:
        kd = _kiem_chung_mi(he_so, hiep_ps, [i for i, t in enumerate(ten) if t in bien_gia[nhom]["ten"]])
    for i, t in enumerate(ten):
        ly_do.extend(_ly_do_tu_uoc_luong(str(t), float(q_bar[i]), float(se[i]), float(q_bar[i] - z * se[i]),
                                         float(q_bar[i] + z * se[i]), kiem_do_lon=True))
    results = []
    for i, t in enumerate(ten):
        est, s_i = float(q_bar[i]), float(se[i])
        e = {"variable": str(t), "OR_adj": round(float(np.exp(est)), 3),
             "CI_95": [round(float(np.exp(est - z * s_i)), 3), round(float(np.exp(est + z * s_i)), 3)],
             "p": round(float(2 * sp_stats.norm.sf(abs(est / s_i))), 4),
             **thang_mo_hinh(est, s_i, lam[i], u_bo[i], n_imputations)}
        results.append(_gan_co_khong_hoi_tu(e, ly_do, ("OR_adj", "CI_95", "p", *KHOA_THANG_MO_HINH)))
    out = {"bo_may": "ghep_cap", "bo_ghep": bo_ghep, "bien_ghep": list(bien_ghep),
           "bien_mo_hinh_gan": list(cot_gan), "so_bo_thong_tin": int(pd.Series(bo[thong_tin]).nunique()),
           "phuong_phap_gop": f"luật Rubin (Q̄, Ū + (1 + 1/m)·B) — {NGUON_MI_GHEP_CAP}",
           "phuong_phap_gan": NGUON_PMM, "hat_giong": int(hat_giong),
           "ty_le_thong_tin_thieu": {str(t): round(float(lam[i]), 3) for i, t in enumerate(ten)
                                     if np.isfinite(lam[i])},
           "results": results, **tt_gan}
    if kd:
        out[NM.KHOA] = NM.khoi(nhom, bien_gia[nhom], results, {"loi": DONG_KHONG_HOI_TU} if ly_do else kd)
    if ly_do:
        out["khong_hoi_tu"] = True
        out["ly_do"] = ly_do
    return out


def _kiem_chung_mi(he_so: list, hiep_ps: list, vi_tri: list, tran_bac_tu_do: float | None = None) -> dict:
    """Kiểm định chung các hệ số ở `vi_tri` trên các bộ gán (D1 — nhom_nhieu_muc.d1)."""
    return NM.d1([np.asarray(q, float)[vi_tri] for q in he_so],
                 [np.asarray(v, float)[np.ix_(vi_tri, vi_tri)] for v in hiep_ps], tran_bac_tu_do)


class LoiGanDaTri(ValueError):
    """Bộ gán đa trị tự lập không chạy được với lý do kỹ thuật cụ thể (trả thành {"error"}, không đoán)."""


def _chon_nguoi_cho(du_doan_cho: np.ndarray, gia_tri_cho: np.ndarray, du_doan_nhan: np.ndarray, k: int,
                    rng: np.random.Generator) -> np.ndarray:
    """Giá trị gán cho từng ca nhận: một người trong k người cho gần nhất theo |trung bình dự đoán|, phá thế trùng
    ngẫu nhiên RIÊNG cho từng ca (tương đương chọn đều trong tập k gồm mọi người gần hơn khoảng cách thứ k cộng một tập
    con ngẫu nhiên của nhóm trùng ở đúng khoảng cách đó). Vector hoá; không phụ thuộc thứ tự hàng ngoài dãy ngẫu
    nhiên."""
    n = len(du_doan_cho)
    k = max(1, min(int(k), n))
    thu_tu = np.argsort(du_doan_cho, kind="stable")
    s, v = du_doan_cho[thu_tu], gia_tri_cho[thu_tu]
    r = np.asarray(du_doan_nhan, dtype=float)
    nr = len(r)
    if nr == 0:
        return np.empty(0, dtype=float)
    pos = np.searchsorted(s, r)
    w = pos[:, None] + np.arange(-k, k)[None, :]
    hop_le = (w >= 0) & (w < n)
    wc = np.clip(w, 0, n - 1)
    d = np.where(hop_le, np.abs(s[wc] - r[:, None]), np.inf)
    dk = np.partition(d, k - 1, axis=1)[:, k - 1]  # khoảng cách thứ k (k người gần nhất nằm trong cửa sổ ±k)
    gan_hon = d < dk[:, None]  # người gần hơn hẳn: < k người, liền khối trong mảng đã sắp
    n_lt = gan_hon.sum(axis=1)
    gia_bang = np.where(d == dk[:, None], s[wc], np.nan)
    v_trai, v_phai = np.nanmin(gia_bang, axis=1), np.nanmax(gia_bang, axis=1)
    dau_t, cuoi_t = np.searchsorted(s, v_trai, "left"), np.searchsorted(s, v_trai, "right")
    dau_p, cuoi_p = np.searchsorted(s, v_phai, "left"), np.searchsorted(s, v_phai, "right")
    so_t = cuoi_t - dau_t
    so_p = np.where(v_phai != v_trai, cuoi_p - dau_p, 0)  # nhóm trùng ở hai phía (tối đa hai giá trị)
    u = rng.random((nr, 2))
    chon_gan = u[:, 0] * k < n_lt  # P(chọn người gần hơn) = n_lt / k
    dau_gan = np.argmax(gan_hon, axis=1)
    j = np.minimum((u[:, 1] * np.maximum(n_lt, 1)).astype(np.int64), np.maximum(n_lt - 1, 0))
    idx_gan = wc[np.arange(nr), np.minimum(dau_gan + j, 2 * k - 1)]
    t = np.minimum((u[:, 1] * (so_t + so_p)).astype(np.int64), so_t + so_p - 1)
    idx_bang = np.where(t < so_t, dau_t + t, dau_p + (t - so_t))
    return v[np.where(chon_gan, idx_gan, idx_bang)]


class BoGanPMM:
    """Gán theo phương trình nối tiếp bằng PMM kiểu 1 tham số bootstrap (xem chú thích `K_NGUOI_CHO_PMM`).

    `khung`: các cột số cần đưa vào mô hình gán (NaN = thiếu). `du_bao`: {cột: [cột dự báo]} — mặc định mọi cột khác.
    `phan_loai`: cột phân loại ⇒ vào mô hình gán của cột khác dưới dạng biến giả (mức tham chiếu nhỏ nhất). Mỗi lần gọi
    `mot_bo()` chạy MỘT chuỗi độc lập và trả DataFrame đã gán (cùng chỉ mục, cùng cột).

    `thu_dong` (23/12/2026): {biến phái sinh trong `khung`: [cột nguồn trong `khung`]} — biến phái sinh không được gán
    trực tiếp; sau mỗi lần gán một cột nguồn, giá trị ở các hàng nó thiếu được `tinh_lai(DataFrame hiện hành, [tên])`
    tính lại ngay trong vòng, nên nó là biến dự báo cho các cột khác (gán thụ động — White, Royston & Wood 2011, PMID
    21225900) nhưng không bao giờ dự báo chính cột nguồn của mình.

    `cach` (29/12/2026): {cột: cách gán} khi đặc tả khai gán theo loại biến — cột ghi logistic hoặc đa danh gán bằng
    `gan_theo_loai_bien.gan`, cột không nêu gán bằng PMM. `tang_cuong` đếm số lần phải dùng dữ liệu tăng cường."""

    def __init__(self, khung: pd.DataFrame, du_bao: dict | None = None, phan_loai=(), *, k: int = K_NGUOI_CHO_PMM,
                 so_vong: int = SO_VONG_GAN, rng: np.random.Generator | None = None, thu_dong: dict | None = None,
                 tinh_lai=None, cach: dict | None = None):
        self.cot = list(khung.columns)
        self.goc = khung.apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
        self.thieu = np.isnan(self.goc)
        if (self.thieu.all(axis=0) & self.thieu.any(axis=0)).any():
            raise LoiGanDaTri("cột không có giá trị quan sát nào: "
                              + ", ".join(c for c, t in zip(self.cot, self.thieu.all(axis=0)) if t))
        mac_dinh = {c: [y for y in self.cot if y != c] for c in self.cot}
        self.thu_dong = {v: [c for c in ds if c in self.cot] for v, ds in (thu_dong or {}).items() if v in self.cot}
        self.tinh_lai = tinh_lai
        self.du_bao = {c: [x for x in (du_bao or {}).get(c, mac_dinh[c])
                           if x in self.cot and x != c and c not in self.thu_dong.get(x, ())] for c in self.cot}
        self.phan_loai = {c for c in phan_loai if c in self.cot}
        self.muc = {c: np.unique(self.goc[~self.thieu[:, i], i]) for i, c in enumerate(self.cot) if c in self.phan_loai}
        self.k, self.so_vong = int(k), int(so_vong)
        self.rng = rng if rng is not None else np.random.default_rng(HAT_GIONG_MI)
        self.can_gan = [i for i, c in enumerate(self.cot) if self.thieu[:, i].any() and c not in self.thu_dong]
        self.cach = {c: v for c, v in (cach or {}).items() if v != GTL.SO_KHOP}
        self.tang_cuong = dict.fromkeys(self.cach, 0)

    def _thiet_ke(self, x: np.ndarray, i: int) -> np.ndarray:
        cot = [np.ones(len(x))]
        for c in self.du_bao[self.cot[i]]:
            j = self.cot.index(c)
            if c in self.phan_loai:
                cot += [(x[:, j] == m).astype(float) for m in self.muc[c][1:]]
            else:
                cot.append(x[:, j])
        return np.column_stack(cot)

    def _cap_nhat_thu_dong(self, x: np.ndarray, ten: list) -> None:
        """Tính lại biến phái sinh `ten` ở đúng các hàng nó thiếu, từ giá trị hiện hành của cột nguồn."""
        for v in ten:
            j = self.cot.index(v)
            hang = np.flatnonzero(self.thieu[:, j])
            if not len(hang):
                continue
            moi = np.asarray(self.tinh_lai(pd.DataFrame(x[hang], columns=self.cot, index=hang), v), dtype=float)
            if np.isnan(moi).any():
                raise LoiGanDaTri(_loi_con_thieu_sau_gan(int(np.isnan(moi).sum())))
            x[hang, j] = moi

    def mot_bo(self) -> pd.DataFrame:
        rng, x = self.rng, self.goc.copy()
        for i in self.can_gan:  # khởi tạo: rút ngẫu nhiên từ giá trị quan sát của chính cột
            t = self.thieu[:, i]
            x[t, i] = rng.choice(self.goc[~t, i], size=int(t.sum()), replace=True)
        theo_nguon = {i: [v for v, ds in self.thu_dong.items() if self.cot[i] in ds] for i in self.can_gan}
        self._cap_nhat_thu_dong(x, list(self.thu_dong))
        for _ in range(self.so_vong):
            for i in self.can_gan:
                t = self.thieu[:, i]
                quan_sat = np.flatnonzero(~t)
                X = self._thiet_ke(x, i)
                if self.cot[i] in self.cach:
                    x[t, i], them = GTL.gan(X[:, 1:], self.goc[:, i], quan_sat, np.flatnonzero(t), rng)
                    self.tang_cuong[self.cot[i]] += them
                else:
                    b = quan_sat[rng.integers(0, len(quan_sat), len(quan_sat))]  # mẫu bootstrap của người cho
                    beta = np.linalg.lstsq(X[b], self.goc[b, i], rcond=None)[0]
                    thang = float(np.std(self.goc[quan_sat, i])) or 1.0
                    du_cho = np.round(X[b] @ beta / thang, 10)
                    du_nhan = np.round(X[t] @ beta / thang, 10)
                    x[t, i] = _chon_nguoi_cho(du_cho, self.goc[b, i], du_nhan, self.k, rng)
                self._cap_nhat_thu_dong(x, theo_nguon[i])
        return pd.DataFrame(x, columns=self.cot)

    def cac_bo_tu(self, gan: dict, m: int) -> list:
        """`m` bộ do lượt gán ngoài (mice) trả về: `gan` = {cột: ma trận ô thiếu × bộ}. Cả ba cách gán chỉ sinh giá
        trị đã quan sát được ở chính cột đó ⇒ lấy đúng giá trị quan sát (số đọc qua tệp có thể lệch bit cuối), khác
        hơn thế là lỗi. Biến phái sinh tính lại từ công thức đã duyệt."""
        gia_tri = {}
        for i in self.can_gan:
            t, v = self.thieu[:, i], np.asarray(gan.get(self.cot[i]), dtype=float)
            co = np.unique(self.goc[~t, i])
            if v.shape != (int(t.sum()), m):
                raise LoiGanDaTri(f"lượt gán trả thiếu ô của «{self.cot[i]}»: {v.shape}, cần {(int(t.sum()), m)}")
            gan_nhat = co[np.searchsorted((co[1:] + co[:-1]) / 2, v)]
            if not np.abs(gan_nhat - v).max() <= 1e-9 * max(1.0, float(np.abs(co).max())):
                raise LoiGanDaTri(f"lượt gán trả giá trị chưa từng quan sát được ở «{self.cot[i]}»")
            gia_tri[i] = gan_nhat
        cac_bo = []
        for j in range(m):
            x = self.goc.copy()
            for i, v in gia_tri.items():
                x[self.thieu[:, i], i] = v[:, j]
            self._cap_nhat_thu_dong(x, list(self.thu_dong))
            cac_bo.append(pd.DataFrame(x, columns=self.cot))
        return cac_bo


def _cac_bo_da_gan(khung: pd.DataFrame, du_bao: dict | None, phan_loai: list, m: int, hat_giong: int, *,
                   cach_gan: str | None = None, bang_r: bool = False, tep_script: Path | None = None,
                   thu_dong: dict | None = None, tinh_lai=None, thu_dong_r: dict | None = None) -> tuple:
    """(`m` bộ đã gán, khoá ghi thêm vào kết quả). Đặc tả không khai cách gán theo loại biến ⇒ mọi biến gán bằng PMM
    của `BoGanPMM`, không thêm khoá nào.

    29/12/2026 — `cach_gan` = theo_loai_bien: hai mức ⇒ hồi quy logistic, định danh từ ba mức ⇒ hồi quy đa danh, còn lại
    ⇒ PMM. `bang_r` ⇒ lượt CHÍNH: phép gán chạy bằng gói mice của R (`cau_noi_r.gan_bang_mice`), Python chỉ nhận giá trị
    các ô thiếu; không ⇒ Python gán lại cùng cách, để so. `thu_dong_r`: phần dịch sang R của biến phái sinh (khung dữ
    liệu kèm cột nguồn, nhánh, mã tính lại)."""
    cach = GTL.cach_theo_loai(khung, phan_loai, thu_dong or ()) if cach_gan == GTL.THEO_LOAI_BIEN else {}
    imp = BoGanPMM(khung, du_bao, phan_loai, rng=np.random.default_rng(hat_giong), thu_dong=thu_dong, tinh_lai=tinh_lai,
                   **({"cach": cach} if cach else {}))
    if cach_gan != GTL.THEO_LOAI_BIEN:
        return [imp.mot_bo() for _ in range(m)], {}
    them = {"cach_gan": cach_gan, "cach_gan_tung_bien": cach, "phuong_phap_gan": GTL.mo_ta(cach)}
    if not bang_r:
        return [imp.mot_bo() for _ in range(m)], {**them, "tang_cuong": imp.tang_cuong}
    import cau_noi_r as CR  # noqa: PLC0415 — nạp trễ: chỉ cần khi SAP khai gán theo loại biến

    r = dict(thu_dong_r or {})
    try:
        kq = CR.gan_bang_mice(r.pop("du_lieu", khung), luu=tep_script, m=m, hat_giong=hat_giong, bien=imp.cot,
                              bien_them=[], phan_loai=phan_loai, thu_dong=list(imp.thu_dong), nguon=imp.thu_dong,
                              cach_gan=cach_gan, **{"nhanh": {}, "tinh_lai": "function(di) di", **r})
    except (CR.KhongDoDuoc, CR.TuChoi) as e:
        raise LoiGanDaTri(str(e)) from e
    if kq["cach"] != cach:
        raise LoiGanDaTri(f"R và Python chọn cách gán khác nhau: {kq['cach']} và {cach}")
    return imp.cac_bo_tu(kq["gan"], m), {
        **them, "tong_lan_gan": m * SO_VONG_GAN,
        "tang_cuong": {c: n for c, n in kq["tang_cuong"].items() if cach[c] != GTL.SO_KHOP},
        "gan_bang": {"r": kq["r"], **kq["phien_ban"], **({"script": tep_script.name} if tep_script else {})}}


def _loi_con_thieu_sau_gan(so_hang: int) -> str:
    return (f"{so_hang} hàng còn thiếu biến phân tích sau gán — biến phái sinh không xác "
            "định ở hàng ngoài nhóm con của nhánh (công thức không có giá trị cho hàng nhánh không "
            "thoả) hoặc cần cột chưa gán được; biến chỉ có nghĩa trong nhóm con không làm hiệp biến "
            "cho cả quần thể; nhánh hỏi «đã tới lần đo» thì khai biến đó ở mat_theo_doi của đặc tả")


def _gia_tri_logic(v) -> str:
    """Giá trị một ô cho bộ đánh giá Branching Logic: trống cho thiếu, số nguyên không «.0»."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    if isinstance(v, (float, np.floating)) and float(v).is_integer():
        return str(int(v))
    return str(v)


def _mat_na_nhanh(data: pd.DataFrame, bieu_thuc: str) -> tuple:
    """(mặt nạ «thoả nhánh», mặt nạ «đánh giá được») của một Branching Logic trên từng hàng — dùng ĐÚNG bộ đánh giá
    dùng chung `nhap_lieu_excel.danh_gia_logic`. Hàng có biến điều kiện còn thiếu ⇒ «không đánh giá được» (không coi
    là ẩn)."""
    import nhap_lieu_excel as NLE  # noqa: PLC0415 — nạp trễ: chỉ cần khi có gán theo nhánh

    cot = BPS.cot_cua_nhanh(bieu_thuc)
    vang = [c for c in cot if c not in data.columns]
    if vang:
        raise LoiGanDaTri(f"nhánh «{bieu_thuc}» cần cột không có trong dữ liệu phân tích: {', '.join(vang)}")
    thoa = np.zeros(len(data), dtype=bool)
    duoc = data[cot].notna().all(axis=1).to_numpy()
    for i, hang in enumerate(data[cot].itertuples(index=False, name=None)):
        if not duoc[i]:
            continue
        try:
            thoa[i] = bool(NLE.danh_gia_logic(bieu_thuc, {c: _gia_tri_logic(v) for c, v in zip(cot, hang)}))
        except NLE.LogicKhongHo as e:
            raise LoiGanDaTri(f"không đánh giá được nhánh «{bieu_thuc}»: {e}") from e
    return thoa, duoc


def _gop_rubin(ds_he_so: list, ds_hiep_phuong_sai: list) -> tuple:
    """Luật Rubin: Q̄ = trung bình hệ số; T = Ū + (1 + 1/m)·B (Ū trung bình hiệp phương sai trong bộ, B hiệp phương sai
    giữa các bộ). Trả (Q̄, SE = √diag T, tỷ lệ thông tin thiếu λ = (1 + 1/m)·B_jj / T_jj)."""
    q = np.asarray(ds_he_so, dtype=float)
    m = q.shape[0]
    u_bar = np.mean(np.asarray(ds_hiep_phuong_sai, dtype=float), axis=0)
    b = np.atleast_2d(np.cov(q, rowvar=False, ddof=1)) if m > 1 else np.zeros_like(u_bar)
    t = u_bar + (1 + 1 / m) * b
    se = np.sqrt(np.diag(t))
    with np.errstate(invalid="ignore", divide="ignore"):
        lam = (1 + 1 / m) * np.diag(b) / np.diag(t)
    return q.mean(axis=0), se, lam


#: Các khoá trên thang mô hình (log với PR, OR, HR) của một hệ số gộp, ghi cho phép đối chiếu với R (`thang_mo_hinh`).
KHOA_THANG_MO_HINH = ("b", "se", "mcse", "ps_trong", "sd_ps_trong")


def _ps_trong_bo(ds_hiep_phuong_sai: list) -> list[tuple]:
    """[(Ū, độ lệch chuẩn của U)] của từng hệ số, qua các bộ gán; U là phương sai TRONG một bộ. 29/12/2026: ít cụm thì
    U chênh nhiều giữa các bộ, nên sai số chuẩn gộp của hai phần mềm chênh nhau dù cùng cách tính; cầu nối R lấy dung
    sai từ số đo này và kiểm lại phép gộp SE² = Ū + (1 + 1/m)·B."""
    u = np.array([np.diag(np.asarray(v, dtype=float)) for v in ds_hiep_phuong_sai])
    sd = u.std(axis=0, ddof=1) if len(u) > 1 else np.full(u.shape[1], np.nan)
    return list(zip(u.mean(axis=0), sd))


def thang_mo_hinh(est: float, s_i: float, lam_i: float, u_i: tuple, m: int) -> dict:
    """Thang mô hình (log với PR, OR, HR) của một hệ số gộp từ `m` bộ gán, cho đối chiếu R theo sai số Monte Carlo:
    mcse = √(B/m); `u_i`: một phần tử của `_ps_trong_bo`. Một bộ gán thì không có độ lệch chuẩn ⇒ ghi trống."""
    b_giua = float(lam_i) * float(s_i) ** 2 / (1 + 1 / m) if np.isfinite(lam_i) else 0.0
    return {"b": round(float(est), 6), "se": round(float(s_i), 6), "mcse": round(float(np.sqrt(b_giua / m)), 6),
            "ps_trong": float(f"{u_i[0]:.8g}"),
            "sd_ps_trong": float(f"{u_i[1]:.8g}") if np.isfinite(u_i[1]) else None}


def _nhanh_mat_theo_doi(data: pd.DataFrame, bieu_thuc: str, mat_theo_doi: list) -> bool:
    """Nhánh `bieu_thuc` chỉ hỏi «đã tới lần đo chưa» (mọi biến điều kiện còn thay đổi trong mẫu đều khai ở
    `mat_theo_doi`)? True ⇒ ngoài nhánh là THIẾU vì mất theo dõi, phải gán; False ⇒ «không áp dụng».

    23/12/2026 (đọc sản phẩm thử nghiệm giả lập): huyết áp tháng 6 mang nhánh «[theo_doi_t6] = '1'»; người bỏ tái khám
    vẫn có huyết áp, chỉ là không đo. Bộ gán coi họ là «không áp dụng» nên biến phái sinh trống ở mọi bộ và phân tích
    rơi về ca đầy đủ. Từ điển không phân biệt được hai nghĩa («không làm HbA1c» có cùng hình dạng) ⇒ đặc tả phải KHAI,
    máy không đoán."""
    dieu_kien = [c for c in BPS.cot_cua_nhanh(bieu_thuc) if c not in data.columns or data[c].nunique(dropna=False) > 1]
    return bool(dieu_kien) and set(dieu_kien) <= set(mat_theo_doi)


def nguy_co_tich_luy(t: np.ndarray, e: np.ndarray) -> np.ndarray:
    """Nguy cơ tích luỹ Nelson–Aalen H(t) tại thời điểm của TỪNG người: Σ d/n trên các mốc biến cố không muộn hơn t."""
    t, e = np.asarray(t, float), np.asarray(e, float)
    moc, dem = np.unique(t[e == 1], return_counts=True)
    con = t.size - np.searchsorted(np.sort(t), moc, side="left")  # số người còn trong tập nguy cơ ở mỗi mốc
    return np.concatenate([[0.0], np.cumsum(dem / con)])[np.searchsorted(moc, t, side="right")]


#: cột nội bộ của mô hình gán cho kết cục sống còn; không bao giờ in ra
COT_NGUY_CO_TICH_LUY = "__nguy_co_tich_luy_nelson_aalen"
NGUON_MI_COX = ("mô hình gán gồm chỉ báo biến cố và nguy cơ tích luỹ Nelson–Aalen tại thời điểm theo dõi của từng "
                "người (White & Royston 2009, PMID 19452569)")


def _mi_tu_lap(df: pd.DataFrame, outcome_col: str, predictors: list, outcome_type: str, poisson: bool,
               bien_gia: dict, cluster_col: str | None, n_imputations: int, gan_thu_dong,
               hat_giong: int = HAT_GIONG_MI, bien_phu_tro: list | None = None, phu_tro_phan_loai=(),
               dich_mnar: dict | None = None, dem_cum_co_ma: bool = False, mat_theo_doi: list | None = None,
               cox: dict | None = None, **gan) -> dict:
    """Bộ gán đa trị TỰ LẬP (22/11/2026) — dùng khi bộ MICE dựng sẵn của statsmodels không làm đúng được:

    (a) GÁN THEO NHÁNH: biến phân tích là biến phái sinh có cột nguồn chỉ áp cho nhóm con (Branching Logic REDCap,
        `BPS.KeHoachGanThuDong`) ⇒ gán cột NGUỒN thay cho biến phái sinh; sau mỗi bộ, cột nguồn ngoài nhóm con (nhánh
        không thoả, đánh giá trên giá trị đã gán của biến điều kiện) trở lại «không áp dụng», rồi TÍNH LẠI biến phái
        sinh từ công thức đã duyệt. Cột nguồn có nhánh không làm biến dự báo cho cột khác (ngoài nhóm con nó không có
        nghĩa). Nhánh luôn thoả trong quần thể phân tích (vd «[du_tieu_chuan] = '1'» sau lọc) coi như không nhánh.
    (b) POISSON VỮNG THEO CỤM: mỗi bộ khớp GLM Poisson liên kết log với sai số chuẩn sandwich theo cụm (CR1), gộp Rubin;
        suy luận t(G−1) như mọi bảng hiệu chỉnh cụm khác (N11).
    (c) 24/11/2026: MỌI gán đa trị không ghép cặp đi qua bộ này (MICE dựng sẵn của statsmodels đã bỏ).
    `bien_phu_tro` (22/12/2026): biến SAP §6 đưa vào mô hình GÁN ngoài biến của mô hình phân tích — làm biến dự báo cho
    mọi cột được gán, KHÔNG vào mô hình phân tích.
    23/12/2026 (SAP BTM §6, §9): (d) biến phái sinh của (a) được tính lại ở MỖI VÒNG và làm biến dự báo khi gán các
    biến khác — bản trước chỉ tính lại sau khi gán xong nên biến đó vắng khỏi mô hình gán, dù nó có trong mô hình phân
    tích; (e) `dich_mnar` {cot, luong, toi_thieu}: cộng `luong` vào ĐÚNG các ô đã gán của một biến (độ nhạy với cơ chế
    thiếu không ngẫu nhiên), không nhỏ hơn `toi_thieu`; (f) Poisson: thêm ước lượng THÔ từng biến trên cùng các bộ gán;
    (g) `dem_cum_co_ma`: xem `poisson_pr_model`; (h) `mat_theo_doi`: xem `_nhanh_mat_theo_doi`.
    24/12/2026: (i) `cox` {thoi_gian, trung_thoi_diem}: `outcome_col` là chỉ báo biến cố; mỗi bộ khớp Cox bằng
    `cox_cach_tinh.khop` (cùng cách xử lý trùng thời điểm với mô hình ca đầy đủ), gộp Rubin trên log HR, suy luận z.
    Gán: `BoGanPMM` (PMM kiểu 1 tham số bootstrap, k = 10 người cho chọn riêng từng ca, mỗi bộ một chuỗi độc lập —
    chú thích `K_NGUOI_CHO_PMM`). Gộp: luật Rubin (`_gop_rubin`; nguồn `NGUON_MI_TU_LAP`). `gan`: cách gán theo loại
    biến, xem `_cac_bo_da_gan`."""
    import statsmodels.formula.api as smf  # noqa: PLC0415

    analysis_cols = [outcome_col] + predictors
    data = df.reset_index(drop=True)
    so = data.apply(pd.to_numeric, errors="coerce")
    nguon_cua = dict(getattr(gan_thu_dong, "nguon_cua", {}) or {})
    nhanh_khai = dict(getattr(gan_thu_dong, "nhanh", {}) or {})
    # chỉ xét nhánh của cột nguồn thuộc biến phái sinh CÒN THIẾU; nhánh CÓ HIỆU LỰC = không thoả ở ít nhất một hàng
    # đánh giá được (nhánh luôn thoả sau lọc quần thể — «[du_tieu_chuan] = '1'» — coi như không nhánh)
    ung_vien = [v for v in dict.fromkeys([*analysis_cols, *(bien_phu_tro or [])])
                if v in nguon_cua and so[v].isna().any()]
    nhanh: dict = {}
    for c in dict.fromkeys(x for v in ung_vien for x in nguon_cua[v]):
        if c not in nhanh_khai or c not in data.columns:
            continue
        thoa, duoc = _mat_na_nhanh(data, nhanh_khai[c])
        if (duoc & ~thoa).any():
            nhanh[c] = nhanh_khai[c]
    ngoai_theo_doi: dict = {}  # nhánh «đã tới lần đo»: ngoài nhánh là THIẾU ⇒ gán như mọi giá trị thiếu khác
    for c in [c for c, bt in nhanh.items() if _nhanh_mat_theo_doi(data, bt, mat_theo_doi or [])]:
        thoa, duoc = _mat_na_nhanh(data, nhanh[c])
        ngoai_theo_doi[c] = {"nhanh": nhanh.pop(c), "so_hang": int((duoc & ~thoa).sum())}
    thu_dong = [v for v in ung_vien if any(c in nhanh for c in nguon_cua[v])]
    ngay = getattr(getattr(gan_thu_dong, "dm", None), "ngay", set()) or set()
    cot_ngay = [c for v in thu_dong for c in nguon_cua[v] if c in ngay]
    if cot_ngay:
        raise LoiGanDaTri(f"cột nguồn là ngày ({', '.join(cot_ngay)}) — bộ gán chưa hỗ trợ gán cột ngày")
    khung_cot = list(analysis_cols)
    khung_cot += [c for c in bien_phu_tro or [] if c not in analysis_cols]
    khung_cot += [c for v in thu_dong for c in nguon_cua[v] if c not in khung_cot]
    nhanh_khung = [c for c in khung_cot if c in nhanh]
    # biến điều kiện của nhánh còn thiếu cũng được gán (không thì không biết hàng có thuộc nhóm con hay không)
    khung_cot += [x for c in nhanh_khung for x in BPS.cot_cua_nhanh(nhanh[c])
                  if x not in khung_cot and x in so.columns and so[x].isna().any()]
    khung = so[khung_cot].copy()
    ngoai_nhanh = {}
    for c in nhanh_khung:  # giá trị ở hàng nhánh không thoả là «không áp dụng» — không làm dữ liệu gán
        thoa, duoc = _mat_na_nhanh(data, nhanh[c])
        an = duoc & ~thoa
        ngoai_nhanh[c] = int(an.sum())
        khung.loc[an, c] = np.nan
    if khung.isna().all().any():
        raise LoiGanDaTri("cột không có giá trị quan sát nào: " + ", ".join(khung.columns[khung.isna().all()]))
    # cột nguồn có nhánh không làm biến dự báo cho cột khác (ngoài nhóm con nó không có nghĩa)
    du_bao = {c: [x for x in khung_cot if x != c and x not in nhanh_khung] for c in khung_cot}

    def tinh_lai_trong_vong(hien: pd.DataFrame, v: str) -> np.ndarray:
        bo = data.loc[hien.index].copy()
        for c in khung_cot:
            bo[c] = hien[c].to_numpy()
        for c in nhanh_khung:
            thoa, _duoc = _mat_na_nhanh(bo, nhanh[c])
            bo.loc[~thoa, c] = np.nan
        return gan_thu_dong.tinh_lai(bo.drop(columns=thu_dong), [v])[v].to_numpy(dtype=float)

    if gan.get("bang_r") and thu_dong:  # R tính lại biến phái sinh trong vòng gán từ cùng công thức đã duyệt
        cot_r = [*khung_cot, *(c for v in thu_dong for c in nguon_cua[v]),
                 *(c for n in nhanh_khung for c in BPS.cot_cua_nhanh(nhanh[n]))]
        gan["thu_dong_r"] = {
            "du_lieu": so[list(dict.fromkeys(cot_r))], "nhanh": {c: nhanh[c] for c in nhanh_khung},
            "tinh_lai": "function(di) {\n" + BPS.ma_r(gan_thu_dong.kq, thu_dong, ngay=ngay, bien_d="di")[0] + "di\n}"}
    # mỗi bộ một chuỗi độc lập (không lấy bộ liền nhau của cùng chuỗi)
    ds_da_gan, tt_gan = _cac_bo_da_gan(
        khung.reset_index(drop=True), du_bao, [c for c in khung_cot if c in bien_gia or c in phu_tro_phan_loai],
        n_imputations, hat_giong, thu_dong={v: nguon_cua[v] for v in thu_dong}, tinh_lai=tinh_lai_trong_vong, **gan)
    cac_bo = []
    for da_gan in ds_da_gan:
        bo = data.copy()
        for c in khung_cot:
            bo[c] = da_gan[c].to_numpy()
        for c in nhanh_khung:
            thoa, _duoc = _mat_na_nhanh(bo, nhanh[c])
            bo.loc[~thoa, c] = np.nan
        if dich_mnar:
            o_gan = so[dich_mnar["cot"]].isna()
            bo.loc[o_gan, dich_mnar["cot"]] = (bo.loc[o_gan, dich_mnar["cot"]] + float(dich_mnar["luong"])).clip(
                lower=dich_mnar.get("toi_thieu"))
        cac_bo.append(bo)
    gan_nhanh: dict = {}
    for v in thu_dong:
        thieu_v = so[v].isna().to_numpy()
        dem = pd.concat([b.loc[thieu_v, v] for b in cac_bo]).value_counts(dropna=False)
        gan_nhanh[v] = {"nguon": nguon_cua[v], "so_o_gan": int(thieu_v.sum()),
                        "ma_da_gan": {_gia_tri_logic(k) or "thiếu": int(n) for k, n in dem.items()}}
    for b in cac_bo:
        con = b[analysis_cols].isna().any(axis=1)
        if con.any():
            raise LoiGanDaTri(_loi_con_thieu_sau_gan(int(con.sum())))
    # mức của biến phân loại: hợp các bộ (mức vắng ở một bộ ⇒ tham số lệch giữa các bộ)
    muc = {c: sorted({float(x) for b in cac_bo for x in pd.to_numeric(b[c], errors="coerce").unique()})
           for c in predictors if c in bien_gia}
    cot_at = {c: f"v{i}" for i, c in enumerate(analysis_cols)}
    rev = {v: k for k, v in cot_at.items()}
    so_cum = so_cum_ps = int(data[cluster_col].nunique()) if cluster_col else 0
    if cluster_col and dem_cum_co_ma:
        so_cum, so_cum_ps = so_cum_co_ma(data[cluster_col])
    khong_ktc = ly_do_khong_ktc(cluster_col, so_cum) if cluster_col and so_cum < 2 else None
    fit_kw = ({"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(data[cluster_col])[0]}}
              if cluster_col and so_cum_ps >= 2 else ({"cov_type": "HC0"} if poisson else {}))
    bo_so = []
    for b in cac_bo:
        d = b[analysis_cols].apply(pd.to_numeric, errors="coerce").rename(columns=cot_at).astype(float)
        if loi := DV.loi_thieu_hang(_ma_tran_mi(d.rename(columns=rev), predictors, muc)):
            raise LoiGanDaTri(loi)
        for c, ds in muc.items():
            d[cot_at[c]] = pd.Categorical(d[cot_at[c]], categories=ds)
        bo_so.append(d)

    def khop_cox(d: pd.DataFrame, ds_bien: list):
        """Cox trên MỘT bộ; tên tham số theo khuôn patsy để dùng chung `ten_goc` và thứ tự bảng."""
        import cox_cach_tinh as CT  # noqa: PLC0415

        cot, ten = [], []
        for c in ds_bien:
            x = d[cot_at[c]].astype(float).to_numpy()
            for m in muc[c][1:] if c in muc else [None]:
                cot.append(x if m is None else (x == m).astype(float))
                ten.append(cot_at[c] if m is None else f"C({cot_at[c]})[T.{m}]")
        try:
            kq = CT.khop(thoi_gian, d[cot_at[outcome_col]].to_numpy(), np.column_stack(cot), cox["trung_thoi_diem"],
                         cum=cum_cox)
        except CT.KhongHoiTu as exc:
            raise LoiGanDaTri(f"mô hình Cox không hội tụ ở một bộ gán: {exc}") from exc
        return ten, kq["beta"], kq["V"]

    thoi_gian = so[cox["thoi_gian"]].to_numpy(float) if cox else None
    cum_cox = None  # 24/12/2026: phương sai trong từng bộ theo cụm (hoặc cấp người bệnh), như mô hình ca đầy đủ
    if cox and cluster_col:
        cum_cox = data[cluster_col].map(nhan_cum).to_numpy(dtype=str)
    elif cox and cox.get("vung_ca_nhan"):
        cum_cox = np.arange(len(data))

    def khop(d: pd.DataFrame, cong_thuc: str):
        if poisson:
            return smf.glm(cong_thuc, d, family=sm.families.Poisson()).fit(maxiter=200, **fit_kw)
        if outcome_type == "binary":
            return smf.logit(cong_thuc, d).fit(disp=0, **fit_kw)
        return smf.ols(cong_thuc, d).fit(**fit_kw)

    def ten_goc(t: str) -> str:
        m = re.fullmatch(r"C\((v\d+)\)\[T\.([^\]]+)\]", t)
        if m:
            return f"{rev[m.group(1)]}_{int(float(m.group(2)))}"
        return rev.get(t, t)

    def khop_va_gop(ds_bien: list) -> tuple:
        """Khớp mô hình với các biến `ds_bien` trên từng bộ, gộp Rubin ⇒ (tên tham số, Q̄, SE, λ, phương sai trong bộ,
        KTC, p, lý do, kiểm định chung của biến nhóm phân loại nếu nó ở trong mô hình)."""
        cong_thuc = f"{cot_at[outcome_col]} ~ " + " + ".join(
            f"C({cot_at[c]})" if c in bien_gia else cot_at[c] for c in ds_bien)
        he_so, hiep_ps, canh_bao = [], [], []
        ten_tham_so = None
        for d in bo_so:
            if cox:
                ten_r, b_r, v_r = khop_cox(d, ds_bien)
            else:
                r, caught = _chay_fit_bat_canh_bao(lambda d=d: khop(d, cong_thuc))
                canh_bao += caught
                ten_r, b_r, v_r = list(r.params.index), r.params.to_numpy(), r.cov_params().to_numpy()
            if ten_tham_so is None:
                ten_tham_so = ten_r
            elif ten_r != ten_tham_so:
                raise LoiGanDaTri("tham số mô hình khác nhau giữa các bộ gán")
            he_so.append(b_r)
            hiep_ps.append(v_r * he_so_phuong_sai_cum(so_cum, so_cum_ps)
                           if dem_cum_co_ma and cluster_col and not khong_ktc else v_r)
        q_bar, se, lam = _gop_rubin(he_so, hiep_ps)
        if cluster_col and not cox:
            ci, pvals = _suy_luan_t_cum(q_bar, se, so_cum)
        else:  # Cox theo cụm suy luận bằng phân phối chuẩn như mô hình ca đầy đủ và như R coxph
            z = float(sp_stats.norm.ppf(0.975))
            ci = np.column_stack([q_bar - z * se, q_bar + z * se])
            pvals = 2 * sp_stats.norm.sf(np.abs(q_bar / se))
        thang_log = poisson or cox or outcome_type == "binary"
        ly_do = _ly_do_tu_canh_bao(canh_bao) if thang_log else []
        if thang_log and not khong_ktc:
            for i, t in enumerate(ten_tham_so):
                ly_do.extend(_ly_do_tu_uoc_luong(ten_goc(t), float(q_bar[i]), float(se[i]), float(ci[i][0]),
                                                 float(ci[i][1]), kiem_do_lon=(t != "Intercept")))
        kd = None
        if nhom_gia and predictors[0] in ds_bien:
            j = [i for i, t in enumerate(ten_tham_so) if ten_goc(t) in nhom_gia["ten"]]
            kd = ({"khong_ktc": khong_ktc} if khong_ktc else {"loi": DONG_KHONG_HOI_TU} if ly_do
                  else _kiem_chung_mi(he_so, hiep_ps, j, so_cum - 1 if cluster_col and not cox else None))
            if cox and not ly_do:  # như mô hình chung ca đầy đủ: HR của MỌI cặp nhóm, không chỉ so với nhóm tham chiếu
                cap_cox[tuple(ds_bien)] = cap_nhom_cox(he_so, hiep_ps, j)
        return ten_tham_so, q_bar, se, lam, _ps_trong_bo(hiep_ps), ci, pvals, ly_do, kd

    cap_cox: dict = {}

    def cap_nhom_cox(he_so: list, hiep_ps: list, j: list) -> list:
        import cox_cach_tinh as CT  # noqa: PLC0415

        m_nhom, ra = muc[predictors[0]], []
        for cao, thap in CT.cap_nhom(m_nhom):
            L = np.zeros(len(he_so[0]))
            for m, dau in ((cao, 1.0), (thap, -1.0)):
                if m_nhom.index(m):
                    L[j[m_nhom.index(m) - 1]] = dau
            ps = [[[float(L @ v @ L)]] for v in hiep_ps]
            q, s_e, la = _gop_rubin([[float(L @ b)] for b in he_so], ps)
            ra.append({"nhom": CT.ma_chu(cao), "chuan": CT.ma_chu(thap),
                       **dong_hr(q[0], s_e[0], la[0], _ps_trong_bo(ps)[0])})
        return ra

    def dong_hr(est: float, s_i: float, lam_i: float, u_i: tuple) -> dict:
        lo, hi = float(est) - _Z_975 * float(s_i), float(est) + _Z_975 * float(s_i)
        return {"HR": round(float(np.exp(est)), 3), "CI_95": [round(float(np.exp(lo)), 3), round(float(np.exp(hi)), 3)],
                "p": round(float(2 * sp_stats.norm.sf(abs(est / s_i))), 4),
                **_day_du(HR=np.exp(est), CI_95=(np.exp(lo), np.exp(hi)), p=2 * sp_stats.norm.sf(abs(est / s_i))),
                **thang_mo_hinh(est, s_i, lam_i, u_i, len(cac_bo))}

    # SAP: dưới 2 cụm có mã ⇒ chỉ ước lượng điểm, không ghi đại lượng nào về phương sai theo cụm
    bo_ktc = {"CI_95": [None, None], "p": None, "se": None, "ps_trong": None, "sd_ps_trong": None,
              "khong_ktc": khong_ktc}

    nhom_gia = bien_gia.get(predictors[0])  # cột đầu của `predictors` là biến nhóm (multiple_imputation_model)
    ten_tham_so, q_bar, se, lam, u_bo, ci, pvals, ly_do, kd_nhom = khop_va_gop(predictors)
    results = []

    for i, t in enumerate(ten_tham_so):
        if t == "Intercept":
            continue
        est, lo, hi, p = float(q_bar[i]), float(ci[i][0]), float(ci[i][1]), round(float(pvals[i]), 4)
        mc = thang_mo_hinh(est, se[i], lam[i], u_bo[i], len(cac_bo))
        if cox:
            results.append(_gan_co_khong_hoi_tu({"variable": ten_goc(t), **dong_hr(est, se[i], lam[i], u_bo[i])}, ly_do,
                                                ("HR", "CI_95", "p", *KHOA_THANG_MO_HINH)))
        elif poisson:
            e = {"variable": ten_goc(t), "PR_adj": round(float(np.exp(est)), 4),
                 "CI_95": [round(float(np.exp(lo)), 4), round(float(np.exp(hi)), 4)], "p": p, **mc,
                 **_day_du(PR_adj=np.exp(est), CI_95=(np.exp(lo), np.exp(hi)), p=pvals[i])}
            if khong_ktc:
                e |= bo_ktc
                e.pop("day_du", None)
            results.append(_gan_co_khong_hoi_tu(e, ly_do, ("PR_adj", "CI_95", "p", *KHOA_THANG_MO_HINH)))
        elif outcome_type == "binary":
            e = {"variable": ten_goc(t), "OR_adj": round(float(np.exp(est)), 3),
                 "CI_95": [round(float(np.exp(lo)), 3), round(float(np.exp(hi)), 3)], "p": p, **mc,
                 **_day_du(OR_adj=np.exp(est), CI_95=(np.exp(lo), np.exp(hi)), p=pvals[i])}
            results.append(_gan_co_khong_hoi_tu(e, ly_do, ("OR_adj", "CI_95", "p", *KHOA_THANG_MO_HINH)))
        else:
            results.append({"variable": ten_goc(t), "beta": round(est, 4), "CI_95": [round(lo, 4), round(hi, 4)],
                            "p": p, **mc, **_day_du(beta=est, CI_95=(lo, hi), p=pvals[i])})
    # bộ dựng công thức đưa biến phân loại lên trước ⇒ xếp lại theo thứ tự khai: biến nhóm đứng đầu bảng mô hình
    cot_thu = {f"v{i + 1}": i for i in range(len(predictors))}  # `cot_at`: v0 là kết cục, v1… theo thứ tự `predictors`
    vi_tri = {ten_goc(t): cot_thu[re.search(r"v\d+", t)[0]] for t in ten_tham_so if t != "Intercept"}
    results.sort(key=lambda r: vi_tri[r["variable"]])
    tho, kd_nhom_tho = [], None
    if poisson or cox:  # 23/12/2026: PR thô trên CÙNG các bộ gán với PR hiệu chỉnh (cùng tập người, so được với nhau)
        for c in predictors:
            ten_c, q_c, se_c, lam_c, u_c, ci_c, p_c, ly_do_c, kd_c = khop_va_gop([c])
            kd_nhom_tho = kd_nhom_tho or kd_c
            for i, t in enumerate(ten_c):
                if t == "Intercept":
                    continue
                if cox:
                    tho.append(_gan_co_khong_hoi_tu(
                        {"variable": ten_goc(t), **dong_hr(q_c[i], se_c[i], lam_c[i], u_c[i])}, ly_do_c,
                        ("HR", "CI_95", "p", *KHOA_THANG_MO_HINH)))
                    continue
                e = {"variable": ten_goc(t), "PR": round(float(np.exp(q_c[i])), 4),
                     "CI_95": [round(float(np.exp(ci_c[i][0])), 4), round(float(np.exp(ci_c[i][1])), 4)],
                     "p": round(float(p_c[i]), 4),
                     **thang_mo_hinh(q_c[i], se_c[i], lam_c[i], u_c[i], len(cac_bo))}
                if khong_ktc:
                    e |= bo_ktc
                tho.append(_gan_co_khong_hoi_tu(e, ly_do_c, ("PR", "CI_95", "p", *KHOA_THANG_MO_HINH)))
    out = {"bo_may": "tu_lap", "phuong_phap_gop": f"luật Rubin (Q̄, Ū + (1 + 1/m)·B) — {NGUON_MI_TU_LAP}",
           "phuong_phap_gan": NGUON_PMM, "hat_giong": int(hat_giong),
           "ty_le_thong_tin_thieu": {ten_goc(t): round(float(lam[i]), 3) for i, t in enumerate(ten_tham_so)
                                     if t != "Intercept" and np.isfinite(lam[i])},
           "results": results, **tt_gan}
    if tho:
        out["tho"] = tho
    if nhom_gia:
        out[NM.KHOA] = NM.khoi(predictors[0], nhom_gia, results, kd_nhom)
        if tho:
            out["nhom_phan_loai_tho"] = NM.khoi(predictors[0], nhom_gia, tho, kd_nhom_tho)
    if cap_cox:
        out["cap"] = cap_cox[tuple(predictors)] if tuple(predictors) in cap_cox else []
        out["cap_tho"] = cap_cox.get((predictors[0],), [])
    if khong_ktc:
        out["khong_ktc"] = khong_ktc
    if cluster_col:
        out["so_cum_suy_luan"] = {"so_cum": so_cum, "so_cum_phuong_sai": so_cum_ps}
    if dich_mnar:
        out["dich_mnar"] = {**dich_mnar, "so_o_dich": int(so[dich_mnar["cot"]].isna().sum())}
    if thu_dong:
        out["gan_theo_nhanh"] = {"bien": gan_nhanh, "nhanh": {c: nhanh[c] for c in nhanh_khung},
                                 "so_hang_ngoai_nhanh": ngoai_nhanh}
    if ngoai_theo_doi:
        out["nhanh_mat_theo_doi"] = ngoai_theo_doi
    if ly_do:
        out["khong_hoi_tu"] = True
        out["ly_do"] = ly_do
    return out


def multiple_imputation_model(df: pd.DataFrame, outcome_col: str, group_col: str,
                               covariates: list, outcome_type: str = "auto",
                               n_imputations: int = 20, cluster_col: str | None = None,
                               bien_gia: dict | None = None, gan_thu_dong=None, bo_ghep: str | None = None,
                               bien_ghep: list | None = None, hat_giong: int = HAT_GIONG_MI,
                               bien_phu_tro: list | None = None, *, bien_phu_tro_phan_loai: list | None = None,
                               theo_ty_le_thieu: bool = False, dich_mnar: dict | None = None,
                               dem_cum_co_ma: bool = False, mat_theo_doi: list | None = None,
                               cox: dict | None = None, cach_gan: str | None = None,
                               tep_script_gan: Path | None = None) -> dict:
    """Multiple imputation THẬT (m=n_imputations mặc định 20, gộp theo luật Rubin) — vá 2026-07-15. 24/11/2026: bộ gán
    là `BoGanPMM` (PMM kiểu 1 tham số bootstrap, chú thích `K_NGUOI_CHO_PMM`) qua `_mi_tu_lap`/`_mi_ghep_cap`; hạt giống
    `hat_giong` (mặc định HAT_GIONG_MI) ⇒ chạy lại cho đúng cùng kết quả trên mọi máy. Các đoạn dưới nhắc MICEData/MICE
    là lịch sử của bản trước. Trước đây
    "MI" trong exports/<study>/sensitivity_analysis.py (template do run_g6_auto.py
    sinh ra) chỉ là mean-impute tự khai KHÔNG PHẢI MI thật ("MI-demo (mean-impute;
    R mice m=20 for real)") — MI thật (mice m=20, method pmm) CHỈ tồn tại trong R
    template, bị comment `#` chờ dữ liệu thật. Hàm này thực thi MI thật bằng
    Python, không cần rời sang R.

    Chỉ chạy khi CÓ dữ liệu thiếu trong chính các biến phân tích (khác
    analyze_missingness() vốn quét TOÀN dataset kể cả biến chỉ dùng cho Bảng 1)
    — trả {"skipped": True, ...} nếu không, để main() không tạo output thừa.

    Đổi tên cột sang định danh an toàn (v0, v1, …) trước khi đưa vào
    MICEData/công thức Patsy — xác nhận bằng test thật: MICEData tự dựng công
    thức nội bộ theo TÊN CỘT GỐC lúc impute từng biến, và patsy.dmatrices ném
    SyntaxError ngay nếu tên cột có khoảng trắng/dấu gạch ngang (rất thường gặp
    trong CSV thật, vd "blood pressure"). Kết quả map ngược lại tên gốc trước
    khi trả về — bác sĩ không thấy tên nội bộ v0/v1 bao giờ.

    Có ``cluster_col`` (28/09/2026, N8) ⇒ mỗi lần fit trong MICE dùng SE sandwich theo cụm (``fit_kwds``), luật Rubin
    gộp đúng các ma trận hiệp phương sai đó. Cột cụm KHÔNG vào mô hình impute (mã bàn khám không phải biến dự báo);
    hàng thiếu mã cụm bị loại TRƯỚC khi impute và được đếm. Không có cụm ⇒ đầu ra cũ giữ nguyên từng khoá.

    F2 (14/11/2026): ``outcome_type="poisson_pr"`` ⇒ GLM Poisson liên kết log, SE vững HC0 trong MỖI lần fit, Rubin gộp
    (PR_adj). ``bien_gia`` (hiệp biến phân loại) ⇒ cột MÃ GỐC vào mô hình impute (pmm rút mã có thật — không impute rời
    từng biến giả, tránh hai biến giả cùng bằng 1) và mã hoá ``C()`` trong công thức phân tích; hệ số đổi tên về
    ``<cột>_<mã>`` như mô hình complete-case.

    ``bien_phu_tro`` (22/12/2026): biến SAP §6 đưa vào mô hình GÁN ngoài biến của mô hình phân tích. Biến hằng hoặc
    trống trong quần thể phân tích không mang thông tin ⇒ bỏ và ghi ở ``bien_phu_tro_bo``. ``bien_phu_tro_phan_loai``
    (23/12/2026): biến phụ trợ mã số vào mô hình gán dưới dạng biến giả.

    ``theo_ty_le_thieu`` (23/12/2026, SAP BTM §6; White 2011 PMID 21225900: m ít nhất bằng % ca thiếu): m = số khai hoặc
    % người thiếu ít nhất một biến của mô hình làm tròn lên, lấy số lớn hơn. ``dich_mnar``, ``dem_cum_co_ma``: xem
    `_mi_tu_lap`. Biến của ``dich_mnar`` không có trong mô hình được chọn hoặc không thiếu ở người nào ⇒ `skipped` kèm
    ``khong_ap_dung`` (không có gì để dịch).

    ``cox`` (24/12/2026) = {"thoi_gian": cột, "trung_thoi_diem": efron|breslow} ⇒ kết cục sống còn, ``outcome_col`` là
    chỉ báo biến cố. Mô hình gán gồm chỉ báo biến cố và nguy cơ tích luỹ Nelson–Aalen tại thời điểm theo dõi của từng
    người, KHÔNG phải thời gian thô (White & Royston 2009, PMID 19452569). Người thiếu thời gian hoặc biến cố không được
    gán: bỏ trước khi gán và đếm ở ``loai_thieu_thoi_gian``. Phân tích theo cụm chưa có ⇒ báo lỗi, không bỏ qua cụm.

    ``cach_gan`` = theo_loai_bien (29/12/2026): biến hai mức gán bằng hồi quy logistic, biến định danh từ ba mức bằng
    hồi quy logistic đa danh, biến còn lại bằng PMM. Lượt CHÍNH gán bằng gói mice của R; Python gán lại cùng cách gán
    (cùng mô hình phân tích, dãy ngẫu nhiên riêng) và hai bên so theo sai số Monte Carlo ở ``kiem_cheo_gan``. Máy
    không có R ⇒ lỗi, không lùi về Python. Không khai (hoặc khai ``pmm``) ⇒ mọi số như trước. ``tep_script_gan``: nơi
    ghi script R."""
    if not HAS_STATSMODELS:
        return {
            "error": "statsmodels chưa cài. Chạy: pip install statsmodels",
            "note": "[CẦN BỔ SUNG — multiple imputation cần statsmodels]",
        }

    bien_gia = bien_gia or {}
    poisson = outcome_type == "poisson_pr"

    if outcome_type == "auto":
        outcome_type = detect_var_type(df[outcome_col])
    available_covs = DV.hiep_bien_co(covariates, df.columns)
    predictors = [group_col] + available_covs
    loai_thieu_tg = 0
    if cox:
        if bo_ghep:
            return {"error": "gán đa trị cho mô hình Cox chưa hỗ trợ phân tích theo bộ ghép",
                    "note": "[CẦN THỐNG KÊ VIÊN]"}
        DV.kiem_01(df[outcome_col], outcome_col, "gán đa trị — biến cố", song_con=True)
        tg = pd.to_numeric(df[cox["thoi_gian"]], errors="coerce")
        du = tg.notna() & df[outcome_col].notna()
        loai_thieu_tg = int((~du).sum())
        df = df[du].assign(**{outcome_col: DV.ve_so_01(df.loc[du, outcome_col])})
        if not len(df) or not (df[outcome_col] == 1).any():
            return {"error": "không có biến cố nào ở người có đủ thời gian theo dõi"}
        df[COT_NGUY_CO_TICH_LUY] = nguy_co_tich_luy(tg[du], df[outcome_col])
        if cluster_col and len(set(df[cluster_col].dropna().map(nhan_cum))) < 2:
            return {"error": f"cột cụm «{cluster_col}» có dưới 2 cụm", "note": "[CẦN THỐNG KÊ VIÊN]"}
    if poisson or bo_ghep or outcome_type == "binary":
        DV.kiem_01(df[outcome_col], outcome_col, "gán đa trị — kết cục")
    analysis_cols = [outcome_col] + predictors
    loai_thieu_cum = 0
    if cluster_col:
        co_cum = df[cluster_col].notna()
        loai_thieu_cum = int((~co_cum).sum())
        df = df[co_cum]
    sub = df[analysis_cols].copy()

    n_total = len(sub)
    n_complete = int(sub.notna().all(axis=1).sum())
    n_missing_rows = n_total - n_complete
    if dich_mnar:
        cot_dich = dich_mnar["cot"]
        ly_do_kad = (f"biến «{cot_dich}» không có trong mô hình được chọn" if cot_dich not in predictors
                     else f"biến «{cot_dich}» không thiếu ở người nào" if not df[cot_dich].isna().any() else "")
        if ly_do_kad:
            return {"skipped": True, "khong_ap_dung": True,
                    "reason": f"độ nhạy dịch giá trị gán không áp dụng: {ly_do_kad}"}
    # 23/11/2026 (G7 phát hiện ở DN_ca_day_du của cohort_mi): đặc tả khai n_imputations = 0 nghĩa là phân tích CA ĐẦY
    # ĐỦ (độ nhạy «complete case vs MI» của SAP §9) — bản cũ vẫn gọi MICE.fit(n_imputations=0) và ghi lỗi nội bộ
    # statsmodels «cannot access local variable 'result'». Nay không gán đa trị; ước lượng là mô hình ca đầy đủ
    # ở Bảng 4.
    if int(n_imputations) < 0:
        return {"error": f"n_imputations = {n_imputations} — phải ≥ 0 (0 = phân tích ca đầy đủ, không gán đa trị)"}
    if int(n_imputations) == 0:
        return {
            "skipped": True, "ca_day_du": True, "n_imputations": 0,
            "n_total": n_total, "n_complete_case": n_complete, "n_missing_rows": n_missing_rows,
            "reason": f"đặc tả khai n_imputations = 0 — phân tích CA ĐẦY ĐỦ, không gán đa trị: ước lượng là mô hình "
                      f"ca đầy đủ ở Bảng {3 if cox else 4} ({n_complete}/{n_total} quan sát đủ dữ liệu ở "
                      f"{len(analysis_cols)} biến phân tích)",
        }
    if n_missing_rows == 0:
        return {
            "skipped": True, "khong_co_o_thieu": True,
            "reason": f"Không có dữ liệu thiếu trong {len(analysis_cols)} biến phân tích "
                      f"({', '.join(analysis_cols)}) — MI không cần thiết, complete-case "
                      f"đã dùng toàn bộ {n_total} quan sát.",
        }

    if loi := DV.loi_thieu_hang_du_lieu(df if bo_ghep else sub, predictors, bo_ghep):
        return {"error": loi}
    n_khai = int(n_imputations)
    if theo_ty_le_thieu:
        n_imputations = max(n_khai, -(-100 * n_missing_rows // n_total))
    phu_tro, phu_tro_bo = [], []
    for c in dict.fromkeys(bien_phu_tro or []):
        if c in analysis_cols or (cox and c == cox["thoi_gian"]):
            continue  # đã là biến của mô hình phân tích ⇒ đã ở trong mô hình gán (thời gian vào qua Nelson–Aalen)
        if c not in df.columns:
            return {"error": f"biến phụ trợ của mô hình gán đa trị «{c}» không có trong dữ liệu"}
        (phu_tro if pd.to_numeric(df[c], errors="coerce").nunique() > 1 else phu_tro_bo).append(c)
    gan_them = {**({"bien_phu_tro": phu_tro} if phu_tro else {}),
                **({"bien_phu_tro_bo": phu_tro_bo} if phu_tro_bo else {}),
                **({"n_imputations_khai": n_khai, "n_imputations_theo_thieu": True} if theo_ty_le_thieu else {})}
    phu_tro_pl = [c for c in bien_phu_tro_phan_loai or [] if c in phu_tro]
    if cox:  # cột nội bộ, không vào danh sách biến phụ trợ được in
        phu_tro.append(COT_NGUY_CO_TICH_LUY)

    lay_r = ({"cach_gan": cach_gan, "bang_r": True, "tep_script": tep_script_gan}
             if cach_gan == GTL.THEO_LOAI_BIEN else {})
    # 23/11/2026: bệnh–chứng ghép cặp cá thể ⇒ gán đa trị giữ cấu trúc ghép (mô hình gán gồm ca/chứng + biến ghép,
    # Seaman & Keogh 2015) và mô hình phân tích trong từng bộ là hồi quy logistic CÓ ĐIỀU KIỆN theo bộ ghép, gộp Rubin
    if bo_ghep:
        if not bien_ghep:
            return {"error": LOI_MI_THIEU_BIEN_GHEP, "n_imputations": n_imputations}
        def chay_ghep_cap(**gan) -> dict:
            return _mi_ghep_cap(df, outcome_col, predictors, bo_ghep, list(bien_ghep), int(n_imputations), bien_gia,
                                hat_giong, phu_tro, phu_tro_pl, **gan)

        try:
            kq_dk = chay_ghep_cap(**lay_r)
        except LoiGanDaTri as e:
            return {"error": f"gán đa trị cho dữ liệu ghép cặp không chạy được: {e}"}
        except Exception as e:  # noqa: BLE001 — lỗi khớp mô hình ⇒ báo, không sập lượt phân tích
            return {"error": f"{type(e).__name__}: {e}", "note": "[CẦN BIOSTATISTICIAN — MI không hội tụ]"}
        return _kem_gan_lai({"model": "logistic_dk_mi", "n_imputations": n_imputations, "n_total": n_total,
                             "n_complete_case": n_complete, "n_missing_rows": n_missing_rows,
                             "pct_missing_rows": round(n_missing_rows / n_total * 100, 1), **gan_them, **kq_dk},
                            chay_ghep_cap)

    # 24/11/2026: MỌI gán đa trị không ghép cặp đi qua bộ máy TỰ LẬP (`_mi_tu_lap`, bộ gán `BoGanPMM`) — gán theo
    # nhánh, Poisson theo cụm và mọi trường hợp còn lại. MICE dựng sẵn của statsmodels (impute_pmm) đã bỏ vì kết quả
    # phụ thuộc CPU và thứ tự hàng (chú thích `K_NGUOI_CHO_PMM`).
    so_cum_tl = int(df[cluster_col].nunique()) if cluster_col else 0
    if cluster_col and so_cum_tl < 2 and not dem_cum_co_ma:
        return {"error": f"Cột cụm «{cluster_col}» chỉ có {so_cum_tl} giá trị — không hiệu chỉnh cụm được.",
                "note": "[CẦN THỐNG KÊ VIÊN]"}
    def chay_tu_lap(**gan) -> dict:
        return _mi_tu_lap(df, outcome_col, predictors, outcome_type, poisson, bien_gia, cluster_col,
                          n_imputations, gan_thu_dong, hat_giong, phu_tro, phu_tro_pl, dich_mnar, dem_cum_co_ma,
                          mat_theo_doi, cox, **gan)

    try:
        kq_tl = chay_tu_lap(**lay_r)
    except LoiGanDaTri as e:
        return {"error": f"gán đa trị tự lập không chạy được: {e}"}
    except Exception as e:  # noqa: BLE001 — lỗi khớp mô hình ⇒ báo, không sập lượt phân tích
        return {"error": f"{type(e).__name__}: {e}", "note": "[CẦN BIOSTATISTICIAN — MI không hội tụ]"}
    ten_mo_hinh = ("poisson_cluster_mi" if cluster_col else "poisson_hc0_mi") if poisson else "cox_mi" if cox else (
        "logistic_mi" if outcome_type == "binary" else "linear_mi")
    out_tl = {"model": ten_mo_hinh, "n_imputations": n_imputations, "n_total": n_total,
              "n_complete_case": n_complete, "n_missing_rows": n_missing_rows,
              "pct_missing_rows": round(n_missing_rows / n_total * 100, 1), **gan_them, **kq_tl}
    dem = out_tl.pop("so_cum_suy_luan", None)
    if cox:
        n_bc, so_ts = int(df[outcome_col].sum()), len(kq_tl["results"])
        out_tl.update(n_events=n_bc, trung_thoi_diem=cox["trung_thoi_diem"], mo_hinh_gan=NGUON_MI_COX)
        if loai_thieu_tg:
            out_tl["loai_thieu_thoi_gian"] = loai_thieu_tg
        if n_bc < 10 * so_ts:
            out_tl["epv_warning"] = (f"Số biến cố {n_bc} có thể không đủ EPV cho {so_ts} tham số (cần ≥ 10 biến "
                                     "cố/tham số — Peduzzi 1995, J Clin Epidemiol 1995;48(12):1503-1510).")
    if cluster_col:
        g = dem["so_cum"]
        out_tl.update(cov_type="cluster", cluster={"cot": cluster_col, **(dem if dem_cum_co_ma else {"so_cum": g})},
                      canh_bao=([canh_bao_it_cum_cox(g)] if g < SO_CUM_IT_COX else []) if cox else
                      [] if dem_cum_co_ma else canh_bao_so_cum(df[cluster_col]))
        if loai_thieu_cum:
            out_tl["loai_thieu_ma_cum"] = loai_thieu_cum
    return _kem_gan_lai(out_tl, chay_tu_lap)


def _kem_gan_lai(mi: dict, chay) -> dict:
    """Lượt chính gán bằng mice (`cach_gan` = theo_loai_bien) ⇒ Python gán lại cùng cách, phân tích lại bằng cùng mô
    hình (`chay`) và so từng hệ số theo sai số Monte Carlo ở khoá `kiem_cheo_gan`. Cách gán khác ⇒ trả nguyên kết
    quả."""
    if mi.get("cach_gan") != GTL.THEO_LOAI_BIEN:
        return mi
    import cau_noi_r as CR  # noqa: PLC0415

    try:
        lai = chay(cach_gan=GTL.THEO_LOAI_BIEN)
    except Exception as e:  # noqa: BLE001 — không gán lại được ⇒ ghi là chưa kiểm chéo được, lượt chính giữ nguyên
        lai = {"error": f"Python không gán lại được: {e}"}
    return {**mi, "kiem_cheo_gan": CR.so_gan_lai(mi, lai)}


# ════════════════════════════════════════════════════════════════════════════
# 6b. PHÂN TÍCH SỐNG CÒN (Cox PH + Kaplan-Meier) — vá 2026-07-15
# ════════════════════════════════════════════════════════════════════════════
# Trước đây Cox/KM thật (lifelines) chỉ tồn tại nhúng trong chuỗi template mà
# run_g6_auto.py ghi ra exports/<study>/run_analysis_cli.py cho bác sĩ tự chạy
# tay, TÁCH khỏi cổng data-lock/G2/G4/G5 của chính script này. Hai hàm dưới đây
# PORT lại đúng công thức/tên cột đã dùng ở run_g6_auto.py::run_cox/plot_km,
# nhưng THỰC THI THẬT tại đây — qua đúng cổng đã kiểm ở main().

def survival_model(df: pd.DataFrame, time_col: str, event_col: str,
                    group_col: str, covariates: list, xu_ly_ph: bool = False,
                    rmst_tau: float | None = None, trung_thoi_diem: str = "efron",
                    cox_nhieu_nhanh: str | None = None, *, nhom_phan_loai: bool = False,
                    cluster_col: str | None = None, vung_ca_nhan: bool = False) -> dict:
    """Cox proportional-hazards THẬT (lifelines.CoxPHFitter) — mô hình thô (chỉ
    group_col) rồi hiệu chỉnh (thêm covariates nếu có). EPV (Events-Per-Variable,
    Peduzzi 1995 — SỬA 2026-07-24, vòng lặp kiểm tra-hoàn thiện vòng 22, phát hiện
    LOW: trước đây ghi nhầm "1996", đó là bài Peduzzi cho hồi quy LOGISTIC, không
    phải Cox; bài đúng cho ngưỡng EPV của Cox là Peduzzi P, Concato J, Feinstein AR,
    Holford TR. "Importance of events per independent variable in proportional
    hazards regression analysis. II." J Clin Epidemiol. 1995;48(12):1503-1510)
    tính theo SỐ BIẾN CỐ — cùng ngưỡng ≥10 biến cố/biến áp dụng cho logistic ở
    multivariate_model() (đó mới đúng là Peduzzi 1996).

    23/12/2026 — hai lựa chọn SAP §4 định trước (cox_cach_tinh, kiểm chéo R survival): `trung_thoi_diem="breslow"` và
    `cox_nhieu_nhanh="chung"` (biến nhóm từ ba mức: MỘT mô hình, HR từng cặp ở khoá `cap`). Không khai ⇒ đường mặc định
    lifelines Efron, kết quả giữ nguyên từng khoá. `nhom_phan_loai` (đặc tả `kieu_nhom` = phan_loai) ⇒ cùng mô hình
    chung đó, nhận cả biến nhóm hai mức.

    24/12/2026 — `cluster_col` (SAP phân tích theo cụm) ⇒ HR giữ nguyên, KTC và p theo phương sai sandwich Lin–Wei cộng
    trong cụm, như R `coxph(…, cluster = )`. `vung_ca_nhan` (quy tắc ít cụm của SAP chuyển về cấp người bệnh) ⇒ cùng
    công thức, mỗi người một cụm. Khoá `cum` ghi cột, số cụm, cỡ cụm."""
    if not HAS_LIFELINES:
        return {
            "error": "lifelines chưa cài. Chạy: pip install lifelines",
            "note": "[CẦN BỔ SUNG — phân tích sống còn cần lifelines]",
        }
    from lifelines import CoxPHFitter
    from lifelines.utils import concordance_index

    avail_covs = DV.hiep_bien_co(covariates, df.columns)
    essential = list(dict.fromkeys([time_col, event_col, group_col] + avail_covs
                                   + ([cluster_col] if cluster_col else [])))
    DV.kiem_01(df[event_col], event_col, "Cox — biến cố", song_con=True)
    data = df[essential].dropna()
    data = data.assign(**{event_col: DV.ve_so_01(data[event_col])})
    n = len(data)
    n_events = int(data[event_col].sum())
    n_predictors = 1 + len(avail_covs)

    result = {"n": n, "n_events": n_events, "time_col": time_col,
              "event_col": event_col, "group_col": group_col}
    if n_events < n_predictors * 10:
        result["epv_warning"] = (
            f"Số biến cố {n_events} có thể không đủ EPV cho {n_predictors} biến dự "
            f"báo (cần ≥ 10 biến cố/biến — Peduzzi 1995, J Clin Epidemiol 1995;48(12):1503-1510)."
        )
    cum = data[cluster_col].map(nhan_cum).to_numpy(dtype=str) if cluster_col else np.arange(n) if vung_ca_nhan else None
    if cluster_col:
        co = pd.Series(cum).value_counts()
        result["cum"] = {"cot": cluster_col, "so_cum": int(co.size), "co_nho_nhat": int(co.min()),
                         "co_lon_nhat": int(co.max()), "phuong_sai": "sandwich Lin–Wei theo cụm"}
        if co.size < SO_CUM_IT_COX:
            result["canh_bao_cum"] = canh_bao_it_cum_cox(int(co.size))
    elif vung_ca_nhan:
        result["cum"] = {"cot": None, "so_cum": n, "phuong_sai": "sandwich Lin–Wei cấp người bệnh"}
    if trung_thoi_diem != "efron" or cox_nhieu_nhanh or nhom_phan_loai or cum is not None:
        return _cox_cach_tinh_sap(result, data, time_col, event_col, group_col, avail_covs, trung_thoi_diem,
                                  cox_nhieu_nhanh, xu_ly_ph, rmst_tau, nhom_phan_loai=nhom_phan_loai, cum=cum)

    def _schoenfeld(cph, cols: list) -> dict:
        """Kiểm định phần dư Schoenfeld (Grambsch & Therneau 1994, Biometrika 81:515–526) cho giả định nguy cơ tỷ lệ —
        lifelines `proportional_hazard_test`, biến đổi thời gian theo hạng (time_transform="rank"). 05/12/2026
        (G6-AUTO-15): trước đây đường chính KHÔNG kiểm PH (Schoenfeld chỉ có trong khuôn CLI cũ, in ra rồi bỏ)."""
        try:
            from lifelines.statistics import proportional_hazard_test  # noqa: PLC0415

            bang = proportional_hazard_test(cph, data[cols], time_transform="rank").summary
            theo = {str(i): {"chi2": round(float(bang.loc[i, "test_statistic"]), 3),
                             "p": round(float(bang.loc[i, "p"]), 4)} for i in bang.index}
            return {"phuong_phap": "Schoenfeld — lifelines proportional_hazard_test, time_transform='rank'",
                    "theo_bien": theo, "bien_nhom": group_col, "p_nhom": (theo.get(group_col) or {}).get("p")}
        except Exception as exc:  # noqa: BLE001 — không tính được ⇒ ghi lỗi, G6-AUTO-15 coi là chưa đo được
            return {"loi": f"{type(exc).__name__}: {exc}"}

    def _fit(cols: list) -> dict:
        if loi := DV.loi_thieu_hang(data[cols[2:]]):
            raise DV.LoiDauVao(loi)
        cph = CoxPHFitter()
        _, caught = _chay_fit_bat_canh_bao(
            lambda: cph.fit(data[cols], duration_col=time_col, event_col=event_col))
        s = cph.summary
        hr = float(s.loc[group_col, "exp(coef)"])
        ci_low = float(s.loc[group_col, "exp(coef) lower 95%"])
        ci_up = float(s.loc[group_col, "exp(coef) upper 95%"])
        p = float(s.loc[group_col, "p"])
        # Vá 2026-09-26 (#10): kiểm hội tụ trên MỌI hệ số của mô hình (hiệp biến
        # tách hoàn toàn cũng làm HR của group_col không tin cậy).
        ly_do = _ly_do_tu_canh_bao(caught)
        for ten in s.index:
            ly_do.extend(_ly_do_tu_uoc_luong(
                str(ten), s.loc[ten, "coef"], s.loc[ten, "se(coef)"],
                s.loc[ten, "coef lower 95%"], s.loc[ten, "coef upper 95%"]))
        # 25/12/2026: `cph.concordance_index_` xếp hạng trên điểm chưa bỏ nhiễu số học, hai người cùng hiệp biến có thể
        # khác hạng; mô hình toàn biến phân loại vì thế lệch chỉ số C ở chữ số lẻ thứ ba, thứ tư
        diem = -np.round(cph.predict_log_partial_hazard(data[cols]).to_numpy(float), 10)
        c_index = concordance_index(data[time_col], diem, data[event_col])
        return _gan_co_khong_hoi_tu({
            "HR": round(hr, 3), "CI_95": [round(ci_low, 3), round(ci_up, 3)],
            "p": round(p, 4), "concordance": round(float(c_index), 4),
            "schoenfeld": _schoenfeld(cph, cols), **_day_du(HR=hr, CI_95=(ci_low, ci_up), p=p),
        }, ly_do, ("HR", "CI_95", "p", "concordance"))

    try:
        result["crude"] = _fit([time_col, event_col, group_col])
    except Exception as e:
        result["crude_error"] = str(e)

    if avail_covs:
        try:
            result["adjusted"] = _fit([time_col, event_col, group_col] + avail_covs)
            result["adjusted_covariates"] = avail_covs
        except Exception as e:
            result["adjusted_error"] = str(e)

    if xu_ly_ph:  # 07/12/2026: SAP §5 định trước cách xử lý khi Schoenfeld bác bỏ (G6-AUTO-15)
        result["xu_ly_ph"] = chay_xu_ly_ph(result, data, time_col, event_col, group_col, avail_covs, rmst_tau)
    return result


def _cox_cach_tinh_sap(result: dict, data: pd.DataFrame, time_col: str, event_col: str, group_col: str, covs: list,
                       trung_thoi_diem: str, cox_nhieu_nhanh: str | None, xu_ly_ph: bool,
                       rmst_tau: float | None, *, nhom_phan_loai: bool = False, cum: np.ndarray | None = None) -> dict:
    """Cox theo cách tính SAP §4 định trước (23/12/2026). Cùng khuôn khoá với đường mặc định; mô hình chung thay `HR`
    đơn bằng `cap` (HR từng cặp nhóm) + `wald_chung`, và luôn ghi `cach_tinh` để bảng, cổng G6 và bản thảo in đúng cách
    đã dùng. Không hội tụ ⇒ `crude_error`/`adjusted_error`, không trả số dở dang."""
    import cox_cach_tinh as CT  # noqa: PLC0415 — chỉ nạp khi SAP định trước
    from lifelines.utils import concordance_index  # noqa: PLC0415

    if trung_thoi_diem not in CT.CACH or cox_nhieu_nhanh not in (None, "", "chung"):
        raise ValueError(f"cách tính Cox không hợp lệ: {trung_thoi_diem!r}, {cox_nhieu_nhanh!r}")
    chung_nhom = bool(cox_nhieu_nhanh or nhom_phan_loai)  # hai cách khai, MỘT mô hình
    ps = "" if cum is None else ("sai số chuẩn sandwich theo cụm" if (result.get("cum") or {}).get("cot") else
                                 "sai số chuẩn sandwich cấp người bệnh")
    result.update({"trung_thoi_diem": trung_thoi_diem, "cach_tinh": CT.mo_ta(trung_thoi_diem, chung_nhom, ps)})
    muc = sorted(float(x) for x in data[group_col].unique())
    if nhom_phan_loai:
        result["kieu_nhom"] = "phan_loai"
    if chung_nhom:
        if cox_nhieu_nhanh:
            result["cox_nhieu_nhanh"] = cox_nhieu_nhanh
        if len(muc) < 2:
            result["error"] = f"biến nhóm «{group_col}» chỉ có {len(muc)} mức trong quần thể phân tích"
            return result
        if cox_nhieu_nhanh and len(muc) < 3:
            result["error"] = (f"SAP định trước mô hình Cox chung nhiều nhóm nhưng «{group_col}» chỉ có {len(muc)} mức "
                               "trong quần thể phân tích — mô hình chung cần từ ba mức")
            return result
        can = len(muc) - 1 + len(covs)
        if result["n_events"] < can * 10:
            result["epv_warning"] = (f"Số biến cố {result['n_events']} có thể không đủ EPV cho {can} tham số "
                                     f"({len(muc)} nhóm và hiệp biến; cần ≥ 10 biến cố/tham số — Peduzzi 1995, J Clin "
                                     "Epidemiol 1995;48(12):1503-1510).")
    nhom = data[group_col].to_numpy(float)
    X_nhom = np.column_stack([(nhom == m).astype(float) for m in muc[1:]]) if chung_nhom else nhom[:, None]
    k_nhom = X_nhom.shape[1]
    t, e = data[time_col].to_numpy(float), data[event_col].to_numpy(float)

    def _hr(b: float, se: float, p: float) -> dict:
        return {"HR": round(float(np.exp(b)), 3),
                "CI_95": [round(float(np.exp(b - _Z_975 * se)), 3), round(float(np.exp(b + _Z_975 * se)), 3)],
                "p": round(p, 4),
                **_day_du(HR=np.exp(b), CI_95=(np.exp(b - _Z_975 * se), np.exp(b + _Z_975 * se)), p=p)}

    def _schoenfeld(kq: dict, hiep_bien: list) -> dict:
        try:
            khoi = {group_col: list(range(k_nhom)), **{c: [k_nhom + i] for i, c in enumerate(hiep_bien)}}
            theo = {}
            for ten, cot in khoi.items():
                s = CT.kiem_schoenfeld(kq, cot)
                theo[ten] = {"chi2": round(s["chi2"], 3), "p": round(s["p"], 4),
                             **({"bac_tu_do": s["bac_tu_do"]} if s["bac_tu_do"] > 1 else {})}
            return {"phuong_phap": f"Schoenfeld theo cách xử lý trùng thời điểm {CT.TEN_CACH[trung_thoi_diem]} "
                                   "(Grambsch–Therneau), thời gian đổi theo hạng", "theo_bien": theo,
                    "bien_nhom": group_col, "p_nhom": theo[group_col]["p"]}
        except Exception as exc:  # noqa: BLE001 — không tính được ⇒ ghi lỗi, G6-AUTO-15 coi là chưa đo được
            return {"loi": f"{type(exc).__name__}: {exc}"}

    def _fit(hiep_bien: list) -> dict:
        X = np.column_stack([X_nhom, data[hiep_bien].to_numpy(float)]) if hiep_bien else X_nhom
        ten_cot = [f"{group_col}_{m:g}" for m in muc[1:]] if chung_nhom else [group_col]
        if loi := DV.loi_thieu_hang(pd.DataFrame(X, columns=ten_cot + hiep_bien)):
            raise DV.LoiDauVao(loi)
        kq = CT.khop(t, e, X, trung_thoi_diem, cum=cum)
        b, se = kq["beta"], np.sqrt(np.diag(kq["V"]))
        ly_do = []
        for i in range(len(b)):
            ten = group_col if i < k_nhom else hiep_bien[i - k_nhom]
            ly_do.extend(_ly_do_tu_uoc_luong(ten, b[i], se[i], b[i] - _Z_975 * se[i], b[i] + _Z_975 * se[i]))
        # 25/12/2026: hai người cùng hiệp biến phải cùng hạng; X·b có thể cho họ hai số khác nhau ở bit cuối
        chung = {"concordance": round(float(concordance_index(t, -np.round(X @ b, 10), e)), 4),
                 "schoenfeld": _schoenfeld(kq, hiep_bien)}
        if not chung_nhom:
            from scipy import stats as st  # noqa: PLC0415

            return _gan_co_khong_hoi_tu({**_hr(b[0], se[0], float(2 * st.norm.sf(abs(b[0] / se[0])))), **chung}, ly_do,
                                        ("HR", "CI_95", "p", "concordance"))
        w = CT.wald_chung(kq, range(k_nhom))
        cap = [{"nhom": c["nhom"], "chuan": c["chuan"], **_hr(c["b"], c["se"], c["p"])}
               for c in CT.tuong_phan(kq, k_nhom, muc)]
        return _gan_co_khong_hoi_tu(
            {"cap": cap,
             "wald_chung": {"chi2": round(w["chi2"], 3), "bac_tu_do": w["bac_tu_do"], "p": round(w["p"], 4)},
             **chung}, ly_do, ("cap", "wald_chung", "concordance"))

    for khoa, hiep_bien in (("crude", []), ("adjusted", covs)):
        if khoa == "adjusted" and not covs:
            continue
        try:
            result[khoa] = _fit(hiep_bien)
            if khoa == "adjusted":
                result["adjusted_covariates"] = covs
        except (ValueError, np.linalg.LinAlgError) as exc:
            result[f"{khoa}_error"] = str(exc)
    if xu_ly_ph:
        result.update(xu_ly_ph=chay_xu_ly_ph(result, data, time_col, event_col, group_col, covs, rmst_tau,
                                             trung_thoi_diem))
    return result


def chay_xu_ly_ph(result: dict, data: pd.DataFrame, time_col: str, event_col: str, group_col: str,
                  covs: list, rmst_tau: float | None = None, trung_thoi_diem: str = "efron") -> dict:
    """Cách xử lý SAP §5 định trước khi Schoenfeld bác bỏ giả định nguy cơ tỷ lệ của BIẾN NHÓM (07/12/2026,
    cox_vi_pham_ph — kiểm chéo R survival). Mô hình xét = hiệu chỉnh nếu có, không thì thô (CÙNG lựa chọn với
    gia_dinh_mo_hinh._cox). Schoenfeld giữ ⇒ {"khong_can"}; không có p ⇒ {"error"} (fail-closed). Vi phạm ⇒ chạy CẢ
    Cox hệ số theo log t (cùng hiệp biến của mô hình xét) LẪN RMST hai nhóm; mỗi cách lỗi riêng ⇒ {"error"} riêng —
    G6-AUTO-15 chỉ nhận cách mà SAP định trước."""
    import cox_vi_pham_ph as CPH  # noqa: PLC0415 — chỉ nạp khi SAP định trước

    mh_hc = result.get("adjusted") if isinstance(result.get("adjusted"), dict) else None
    mh = mh_hc or (result.get("crude") if isinstance(result.get("crude"), dict) else None)
    if mh is None:
        return {"error": "không có mô hình Cox đã khớp — không quyết định được có cần xử lý vi phạm PH"}
    sc = mh.get("schoenfeld") if isinstance(mh.get("schoenfeld"), dict) else {}
    p = sc.get("p_nhom")
    if isinstance(p, bool) or not isinstance(p, (int, float)):
        return {"error": f"không có p Schoenfeld của biến nhóm ({sc.get('loi') or 'Schoenfeld vắng'})"}
    loai = "hiệu chỉnh" if mh_hc is not None else "thô"
    if p >= 0.05:
        return {"khong_can": True, "ly_do": f"Schoenfeld biến nhóm p = {p} ≥ 0,05 (mô hình {loai}) — giả định nguy cơ "
                                            "tỷ lệ giữ, HR của mô hình chính là kết quả"}
    if result.get("cum"):  # Cox theo log t và RMST của bộ máy chưa có phương sai theo cụm
        return {"error": f"Schoenfeld biến nhóm {p_lien_dong(p)} (dưới 0,05) trong mô hình Cox theo cụm — bộ máy chưa "
                         "có cách xử lý vi phạm nguy cơ tỷ lệ kèm phương sai theo cụm"}
    phan_loai = bool(result.get("cox_nhieu_nhanh") or result.get("kieu_nhom") == "phan_loai")
    if phan_loai and data[group_col].nunique() > 2:  # hai cách xử lý dưới đây chỉ định nghĩa cho biến nhóm HAI mức
        return {"error": f"Schoenfeld biến nhóm {p_lien_dong(p)} (dưới 0,05) trong mô hình Cox chung nhiều nhóm — bộ "
                         "máy chưa có cách xử lý vi phạm nguy cơ tỷ lệ cho biến nhóm từ ba mức (Cox theo log t và RMST "
                         "chỉ so hai nhóm)"}
    cot = [group_col] + (list(result.get("adjusted_covariates") or covs) if mh_hc is not None else [])
    ra: dict = {"mo_hinh": loai, "schoenfeld_p_nhom": p}
    try:
        X = data[cot].astype(float).to_numpy()
        if phan_loai:  # hai mức, mã tuỳ ý ⇒ HR giữa hai nhóm, không phải «mỗi một đơn vị mã»
            X[:, 0] = X[:, 0] == X[:, 0].max()
        ra["tt"] = CPH.cox_he_so_theo_thoi_gian(data[time_col], data[event_col], X, cot, gcot=0,
                                                 trung_thoi_diem=trung_thoi_diem)
    except Exception as exc:  # noqa: BLE001 — lỗi riêng của một cách xử lý, không giết cả khối
        ra["tt"] = {"error": f"{type(exc).__name__}: {exc}"}
    try:
        ra["rmst"] = CPH.rmst_hai_nhom(data[time_col], data[event_col], data[group_col], rmst_tau)
    except Exception as exc:  # noqa: BLE001
        ra["rmst"] = {"error": f"{type(exc).__name__}: {exc}"}
    return ra


#: dưới chừng này cụm, phương sai sandwich của Cox (không có hệ số chỉnh, như R) thiên thấp rõ ⇒ kèm cảnh báo
SO_CUM_IT_COX = 40


def canh_bao_it_cum_cox(so_cum: int) -> str:
    return (f"chỉ có {so_cum} cụm (dưới {SO_CUM_IT_COX}): phương sai sandwich thiên thấp khi ít cụm, khoảng tin cậy có "
            "thể hẹp hơn thực tế")


#: biến định lượng có nhiều hơn chừng này giá trị khác nhau không phải là «nhóm» của Kaplan–Meier
KM_SO_NHOM_TOI_DA = 10


def moc_nguy_co_tich_luy(thoi_gian: list) -> float | None:
    """Mốc báo nguy cơ tích luỹ: mốc muộn nhất mà MỌI nhóm còn ít nhất 10% số người (không dưới 10 người) đang được theo
    dõi. Quy tắc cố định trong bộ máy, chỉ đọc thời gian theo dõi, không đọc khác biệt giữa các nhóm. Làm tròn XUỐNG số
    nguyên, thang ngắn dưới 5 đơn vị (vd năm) thì một chữ số lẻ. Nhóm dưới 10 người ⇒ None."""
    can = []
    for t in thoi_gian:
        k = max(10, int(np.ceil(0.1 * len(t))))
        if len(t) < k:
            return None
        can.append(float(np.sort(np.asarray(t, dtype=float))[::-1][k - 1]))
    x = min(can) if can else 0.0
    m = float(np.floor(x)) if x >= 5 else float(np.floor(round(x * 10, 6)) / 10)
    return m if m > 0 else None


def nguy_co_tai_moc(nhom: dict, time_col: str) -> dict | None:
    """Nguy cơ tuyệt đối đi kèm HR (STROBE 2007 mục 14c, 15, 16c; 24/12/2026): ở mốc `moc_nguy_co_tich_luy`, mỗi nhóm có
    1 − Kaplan–Meier với KTC 95% log-log, số người còn theo dõi, tổng thời gian theo dõi; hai nhóm thì thêm hiệu số nguy
    cơ (phương sai Greenwood). Số THÔ, chưa hiệu chỉnh. Trước ngày này bài sống còn chỉ có HR và «chưa đạt trung vị».
    Phần tử thứ ba của mỗi nhóm (mã cụm) có mặt ⇒ phương sai infinitesimal jackknife theo cụm; hiệu số cộng ảnh hưởng
    của hai nhóm trong từng cụm, vì một cụm có thể có người ở cả hai nhóm."""
    import bieu_do_song_con as SC  # noqa: PLC0415 — cùng phép Kaplan–Meier với hình của bài

    moc = moc_nguy_co_tich_luy([x[0] for x in nhom.values()])
    if moc is None:
        return None
    theo_cum = all(len(x) > 2 for x in nhom.values())
    ra, ps, ah = {}, [], []
    for g, (t, e, *cum) in nhom.items():
        t, e = np.asarray(t, dtype=float), np.asarray(e, dtype=int)
        km = SC.kaplan_meier(t, e, cum=cum[0] if theo_cum else None)
        d = SC.tai_moc(km, t, [moc])[0]
        s = d["S"]
        green = sum(b / (n * (n - b)) for u, n, b in zip(km["t"], km["n_nguy_co"], km["so_bien_co"])
                    if u <= moc and n > b)
        ps.append((1 - s, s * s * float(green)))
        if theo_cum:
            i = int(np.searchsorted(km["t"], moc, side="right")) - 1
            ah.append({} if i < 0 else dict(zip(km["ma_cum"].tolist(), (s * km["anh_huong_H"][i]).tolist())))
        ci = None if np.isnan(d["lo"]) else [round(1 - d["hi"], 5), round(1 - d["lo"], 5)]
        ra[str(g)] = {"nguy_co": round(1 - s, 5), "CI_95": ci, "n_con_theo_doi": d["n_nguy_co"],
                      "tong_thoi_gian": round(float(t.sum()), 1)}
    kq = {"moc": int(moc) if moc == int(moc) else moc, "cot_thoi_gian": time_col, "groups": ra,
          "quy_tac": "mốc muộn nhất mà mỗi nhóm còn ít nhất 10% số người (không dưới 10 người) đang được theo dõi",
          "phuong_phap": "1 − Kaplan–Meier, KTC 95% log-log; "
                         + ("phương sai infinitesimal jackknife theo cụm; chưa hiệu chỉnh" if theo_cum else
                            "hiệu số theo phương sai Greenwood; chưa hiệu chỉnh")}
    if len(ps) == 2:
        (r0, v0), (r1, v1) = ps
        h, se = r1 - r0, float(np.sqrt(v0 + v1))
        if theo_cum:
            se = float(np.sqrt(sum((ah[1].get(c, 0.0) - ah[0].get(c, 0.0)) ** 2 for c in {*ah[0], *ah[1]})))
        kq["hieu"] = {"uoc_luong": round(h, 5), "CI_95": [round(h - 1.959964 * se, 5), round(h + 1.959964 * se, 5)]}
    return kq


def thoi_gian_theo_doi(nhom: dict, time_col: str, tach_nhom: bool = True) -> dict:
    """Tổng, trung vị và khoảng của thời gian theo dõi (STROBE 2007 mục 14c), toàn mẫu và theo nhóm (25/12/2026). Bảng
    Kaplan–Meier chỉ có tổng theo nhóm nên bài sống còn không có câu nào nói người bệnh được theo dõi bao lâu. Trung vị
    là trung vị thời gian QUAN SÁT ĐƯỢC tới biến cố hoặc kiểm duyệt, không phải trung vị sống còn."""
    dai = {g: np.asarray(x[0], dtype=float) for g, x in nhom.items()}
    tat = np.concatenate(list(dai.values())) if dai else np.array([])
    if not tat.size:
        return {}
    ra = {"cot": time_col, "tong": round(float(tat.sum()), 1), "trung_vi": round(float(np.median(tat)), 2),
          "khoang": [round(float(tat.min()), 2), round(float(tat.max()), 2)]}
    if tach_nhom:
        ra["nhom"] = {str(g): {"tong": round(float(t.sum()), 1), "trung_vi": round(float(np.median(t)), 2)}
                      for g, t in dai.items() if t.size}
    return ra


def kaplan_meier_summary(df: pd.DataFrame, time_col: str, event_col: str,
                          group_col: str, out_path: Path = None, cluster_col: str | None = None) -> dict:
    """Kaplan-Meier median survival theo nhóm + log-rank test THẬT (lifelines) —
    cùng phép tính run_g6_auto.py::plot_km. Vẽ đường cong (PNG) nếu matplotlib có
    sẵn và out_path được cấp — KHÔNG bắt buộc, script vẫn trả số liệu nếu thiếu.
    `cluster_col` (24/12/2026) ⇒ nguy cơ tại mốc có KTC theo cụm; log-rank không tính vì coi mọi người độc lập, so hai
    nhóm đọc ở mô hình Cox thô với sai số theo cụm."""
    if not HAS_LIFELINES:
        return {"error": "lifelines chưa cài. Chạy: pip install lifelines"}
    from lifelines import KaplanMeierFitter
    from lifelines.statistics import logrank_test

    DV.kiem_01(df[event_col], event_col, "Kaplan–Meier — biến cố", song_con=True)
    df = df.assign(**{event_col: DV.ve_so_01(df[event_col])})
    groups = sorted(df[group_col].dropna().unique())
    if len(groups) > KM_SO_NHOM_TOI_DA and pd.api.types.is_numeric_dtype(df[group_col]):
        # 23/12/2026: phơi nhiễm định lượng (số tháng dùng thuốc, trên 1 SD) từng ra bảng 73 «nhóm»
        ra = {"groups": {}, "bo_qua": f"{group_col} là biến định lượng ({len(groups)} giá trị khác nhau) nên không "
                                      "ước lượng Kaplan–Meier và log-rank theo từng giá trị; đọc ở mô hình Cox"}
        td = thoi_gian_theo_doi({"": (df[[time_col, event_col, group_col]].dropna()[time_col].tolist(),)}, time_col,
                                tach_nhom=False)
        return {**ra, "theo_doi": td} if td else ra
    per_group = {}
    fitted = {}
    du_lieu_nhom: dict = {}
    warnings_km: list[str] = []
    for g in groups:
        sub = df[df[group_col] == g][[time_col, event_col] + ([cluster_col] if cluster_col else [])].dropna()
        if sub.empty:
            # SỬA 2026-09-03 (Workflow đối kháng đa-agent vòng 2, phát hiện MEDIUM):
            # trước đây `continue` lặng lẽ bỏ qua nhóm này — format_survival_text()
            # chỉ lặp qua các khóa CÒN LẠI trong km['groups'], nên báo cáo Bảng 3 chỉ
            # hiện MỘT nhóm với vẻ ngoài bình thường, không dấu hiệu gì cho biết nhóm
            # kia đã bị loại vì thiếu 100% dữ liệu thời gian/biến cố.
            warnings_km.append(
                f"Nhóm '{g}' không có quan sát hợp lệ cho {time_col}/{event_col} — "
                f"đã LOẠI khỏi phân tích Kaplan-Meier."
            )
            continue
        kmf = KaplanMeierFitter()
        kmf.fit(sub[time_col], event_observed=sub[event_col], label=str(g))
        fitted[g] = kmf
        median = kmf.median_survival_time_
        per_group[str(g)] = {
            "n": len(sub),
            "n_events": int(sub[event_col].sum()),
            # median_survival_time_ = inf khi <50% nhóm đã có biến cố (chưa đạt
            # trung vị) — không phải NaN; cả hai đều nghĩa "chưa xác định được".
            "median_survival": (
                None if pd.isna(median) or np.isinf(median) else round(float(median), 2)
            ),
        }
        du_lieu_nhom[str(g)] = (sub[time_col].tolist(), sub[event_col].tolist(),
                                *([sub[cluster_col].map(nhan_cum).to_numpy(dtype=str)] if cluster_col else []))

    result = {"groups": per_group}
    if td := thoi_gian_theo_doi(du_lieu_nhom, time_col):
        result["theo_doi"] = td
    if warnings_km:
        result["warnings"] = warnings_km
    nc = nguy_co_tai_moc(du_lieu_nhom, time_col) if len(du_lieu_nhom) == len(groups) else None
    if nc:
        result["nguy_co_tich_luy"] = nc
    if cluster_col:
        result["logrank_khong_tinh"] = ("log-rank coi mọi người độc lập nên không tính khi phân tích theo cụm; so hai "
                                        "nhóm đọc ở mô hình Cox thô")
    elif len(groups) == 2:
        g0, g1 = groups
        s0 = df[df[group_col] == g0][[time_col, event_col]].dropna()
        s1 = df[df[group_col] == g1][[time_col, event_col]].dropna()
        if not s0.empty and not s1.empty:
            lr = logrank_test(s0[time_col], s1[time_col],
                               event_observed_A=s0[event_col], event_observed_B=s1[event_col])
            result["logrank_p"] = round(float(lr.p_value), 4)

    if out_path is not None and HAS_MATPLOTLIB and fitted:
        try:
            # Chuẩn trình bày chung của hình (06/12/2026): phông có chân, dấu phẩy thập phân, p theo K9, không tiêu
            # đề trong hình (chú thích hình nằm ở văn bản), lưu qua cửa ra `bieu_do_chung.luu` — không savefig rời.
            import bieu_do_chung as BDC  # noqa: PLC0415
            import bieu_do_hinh_hoc as HH  # noqa: PLC0415

            plt = BDC.plt_chuan()
            fig, ax = plt.subplots(figsize=(7, 4.6))
            colors = ["#2E9FDF", "#E7B800", "#66C2A5", "#FC8D62"]
            for (g, kmf), color in zip(fitted.items(), colors):
                kmf.plot_survival_function(ax=ax, color=color, ci_show=not cluster_col)  # dải Greenwood bỏ qua cụm
            if "logrank_p" in result:
                HH.o_chu(ax, f"Log-rank: {BDC.p_chu(result['logrank_p'])}", "lower right")
            ax.set_xlabel("Thời gian theo dõi")
            ax.set_ylabel("Xác suất không có biến cố")
            ax.legend(title=str(group_col))
            ax.set_ylim(0, 1.05)
            ax.grid(alpha=0.3)
            BDC.dinh_dang_truc(ax, "vi")
            BDC.luu(fig, Path(out_path), dinh_dang=(Path(out_path).suffix.lstrip(".") or "png",))
            result["plot_path"] = str(out_path)
        except Exception as e:
            result["plot_error"] = str(e)

    return result


# ════════════════════════════════════════════════════════════════════════════
# 6c. KẾT CỤC THỨ TỰ + GOM CỤM + NHẠY CẢM HC3 — thêm 2026-09-28 (đề xuất N1)
# ════════════════════════════════════════════════════════════════════════════
# Đề tài thật C1a khoá ở SAP (đề cương mục 4.10): mô hình chính là hồi quy logistic THỨ TỰ
# (proportional odds) trên G1 năm mức; sai số chuẩn HIỆU CHỈNH CỤM theo bàn khám + báo ICC;
# phân tích nhạy cảm OLS với sai số HC3. Trước 28/09 engine chỉ có logistic nhị phân / OLS /
# Cox ⇒ tới G6 không chạy được đúng SAP đã khoá. Nhánh này CHỈ bật khi SAP khai tường minh
# --outcome-type ordinal (không tự đoán: thang 1–5 dễ bị auto nhận là "continuous").

def _ma_tran_du_bao(data: pd.DataFrame, predictors: list) -> pd.DataFrame:
    """Biến phân loại → dummy (bỏ mức đầu); ép float để statsmodels không nhận object."""
    return pd.get_dummies(data[predictors], drop_first=True).astype(float)


def _suy_luan_t_cum(params, bse, so_cum: int):
    """KTC 95% + p hai phía theo phân phối t với G−1 bậc tự do (G = số cụm) từ hệ số và SE (N11).

    Trả (ci dạng mảng n×2, p dạng mảng n). Cùng quy ước statsmodels ``use_t=True`` với ``cov_type='cluster'``.
    """
    b = np.asarray(params, dtype=float)
    se = np.asarray(bse, dtype=float)
    df_t = max(int(so_cum) - 1, 1)
    q = float(sp_stats.t.ppf(0.975, df_t))
    ci = np.column_stack([b - q * se, b + q * se])
    p = 2 * sp_stats.t.sf(np.abs(b / se), df_t)
    return ci, p


#: từ chừng này cụm trở lên, sai số chuẩn theo cụm kèm hiệu chỉnh CR1 và phân phối t(G−1) đủ tin cậy, không còn điều gì
#: để thống kê viên quyết: Kahan 2016 (PMID 27600609) và Huang 2016 (PMID 27094487) đặt mốc ít cụm ở 40; cổng G3 dùng
#: cùng mốc này
SO_CUM_IT = 40


def canh_bao_so_cum(ma_cum) -> list[str]:
    """Cảnh báo ít cụm của một cột mã cụm; từ `SO_CUM_IT` cụm CÓ MÃ ⇒ rỗng (27/12/2026: một bài hơn bốn mươi cụm mang
    tám ô hỏi thống kê viên về «số cụm ít»). SAP cho người thiếu mã mỗi người một cụm riêng thì các cụm một người ấy
    không tính vào mốc: 20 cụm có mã kèm 30 người thiếu mã vẫn là ít cụm."""
    co_ma, tat_ca = so_cum_co_ma(ma_cum)
    return [_ghi_chu_so_cum(tat_ca, co_ma)] if co_ma < SO_CUM_IT else []


def _ghi_chu_so_cum(n_cum: int, co_ma: int | None = None) -> str:
    gom = ("" if co_ma in (None, n_cum) else
           f" (gồm {n_cum - co_ma} cụm một người của người thiếu mã, {co_ma} cụm có mã)")
    return (f"Số cụm = {n_cum}{gom}. KTC/p hiệu chỉnh cụm dùng phân phối t với G−1 = {max(n_cum - 1, 1)} bậc tự do "
            "(hiệu chỉnh cỡ mẫu nhỏ CR1) thay cho z. "
            f"Sai số chuẩn hiệu chỉnh cụm (sandwich) vẫn kém tin cậy khi số cụm ít — "
            "thống kê viên quyết định có cần hiệu chỉnh cỡ mẫu nhỏ/bootstrap theo cụm "
            "hay mô hình hỗn hợp không [CẦN THỐNG KÊ VIÊN].")


def loi_dau_vao(df: pd.DataFrame, outcome: str, outcome_type: str, group: str, covariates: list, event: str,
                nhom_gia: dict | None, bo_ghep: str | None) -> list[str]:
    """Các câu lỗi đầu vào làm DỪNG cả lượt trước khi khớp mô hình nào (23/12/2026): kết cục nhị phân và biến cố không
    mã 0/1; ma trận dự báo thiếu hạng ngay trong dữ liệu. `covariates` = tên sau khi mở biến giả."""
    loi = []
    nhi_phan = bool(outcome) and (bo_ghep or outcome_type in ("binary", "poisson_pr")
                                  or (outcome_type == "auto" and detect_var_type(df[outcome]) == "binary"))
    for cot, vai, song_con in ((outcome if nhi_phan else "", "kết cục nhị phân", False),
                               (event, "phân tích sống còn — biến cố", True)):
        if cot and cot in df.columns:
            try:
                DV.kiem_01(df[cot], cot, vai, song_con=song_con)
            except DV.LoiDauVao as e:
                loi.append(str(e))
    thieu_hang = DV.loi_thieu_hang_du_lieu(df, _cot_nhom(group, nhom_gia) + list(covariates), bo_ghep or None)
    return loi + ([thieu_hang] if thieu_hang else [])


def canh_bao_thieu_phoi_nhiem(outcome_type: str, outcome: str, group: str, summary: dict) -> bool:
    """F17: kết cục thứ tự thiếu phơi nhiễm ⇒ mô hình chính KHÔNG chạy — cảnh báo + ghi `mo_hinh_chinh` vào tóm tắt."""
    if outcome_type == "ordinal" and outcome and not group:
        summary["mo_hinh_chinh"] = {"da_chay": False,
                                    "ly_do": "thiếu --group (phơi nhiễm chính theo SAP) — chỉ có thống kê mô tả"}
        print("⚠️  CHƯA CHẠY mô hình chính: kết cục thứ tự cần --group <phơi nhiễm chính theo SAP>.")
        return True
    return False


def ap_don_vi_phoi_nhiem(df: pd.DataFrame, cot: str, don_vi) -> pd.DataFrame:
    """Bản sao `df` với phơi nhiễm liên tục chia cho `don_vi` (F18, 16/10/2026): SAP C1a báo hiệu ứng MỖI 15 PHÚT chờ,
    bản cũ báo mỗi phút (OR ≈ 1,001 — khó đọc, lệch SAP). Không có đơn vị ⇒ trả nguyên `df`; đơn vị ≤ 0 ⇒ lỗi."""
    if don_vi is None:
        return df
    if don_vi <= 0:
        raise ValueError("--don-vi-phoi-nhiem phải > 0")
    ra = df.copy()
    ra[cot] = pd.to_numeric(ra[cot], errors="coerce") / float(don_vi)
    return ra


def se_cr0_fisher_thu_tu(model, X: pd.DataFrame, ma_y: np.ndarray, nhom_cum: np.ndarray) -> list | None:
    """SE sandwich theo cụm CR0 với bánh mì THÔNG TIN KỲ VỌNG (Fisher) cho hệ số dốc của OrderedModel logit — CHỈ để
    đối chiếu SPSS, không thay SE chính.

    23/11/2026 (đo trên dữ liệu thứ tự 600 ca, 30 cụm): SPSS GENLIN MULTINOMIAL CUMLOGIT /REPEATED CORRTYPE=INDEPENDENT
    COVB=ROBUST cho β TRÙNG statsmodels nhưng SE = sandwich CR0 với bánh mì Fisher Σᵢ Σⱼ Pᵢⱼ sᵢⱼ sᵢⱼᵀ (trùng 7–8 chữ
    số), còn statsmodels dùng bánh mì −Hessian QUAN SÁT rồi CR1 G/(G−1)·(N−1)/(N−K) (K = hệ số dốc + ngưỡng) và
    t(G−1). Với liên kết cumulative logit (không chính tắc) hai bánh mì khác nhau theo dữ liệu, không theo một hệ số
    đóng ⇒ cầu nối SPSS cần đúng con số này để quy đổi (cau_noi_spss.quy_doi_thu_tu_cum)."""
    try:
        from scipy.stats import logistic  # noqa: PLC0415

        k = X.shape[1]
        beta = np.asarray(model.params, dtype=float)[:k]
        nguong = np.asarray(model.model.transform_threshold_params(model.params), dtype=float)  # [−∞, θ…, +∞]
        xa = X.to_numpy(dtype=float)
        eta = nguong[None, :] - (xa @ beta)[:, None]
        fe = logistic.pdf(eta)
        P = np.diff(logistic.cdf(eta), axis=1)  # n × J
        n, J = P.shape
        with np.errstate(divide="ignore", invalid="ignore"):
            S = np.zeros((n, J, k + J - 1))
            S[:, :, :k] = (-(fe[:, 1:] - fe[:, :-1]) / P)[:, :, None] * xa[:, None, :]
            for j in range(J):
                if j < J - 1:
                    S[:, j, k + j] += fe[:, j + 1] / P[:, j]
                if j > 0:
                    S[:, j, k + j - 1] -= fe[:, j] / P[:, j]
        if not np.isfinite(S).all():
            return None
        I_kv = np.einsum("nj,nja,njb->ab", P, S, S)
        s_y = S[np.arange(n), np.asarray(ma_y, dtype=int)]
        tong = pd.DataFrame(s_y).groupby(np.asarray(nhom_cum)).sum().to_numpy()
        B = np.linalg.inv(I_kv)
        V = B @ (tong.T @ tong) @ B
        return [float(x) for x in np.sqrt(np.diag(V))[:k]]
    except Exception:  # noqa: BLE001 — chỉ số phụ cho kiểm chéo; không tính được thì bỏ, không làm hỏng mô hình chính
        return None


def ordinal_model(df: pd.DataFrame, outcome_col: str, group_col: str, covariates: list,
                  cluster_col: str | None = None, po_tung_phan: bool = False, *, nhom_gia: dict | None = None,
                  or_tung_nguong: dict | None = None) -> dict:
    """Hồi quy logistic thứ tự (proportional odds, statsmodels OrderedModel) → OR hiệu chỉnh + KTC 95%.

    `or_tung_nguong` (26/12/2026) = {so_lap, hat_giong}: SAP §5 đòi LUÔN trình bày kèm tỷ số chênh của phơi nhiễm theo
    từng ngưỡng, không phụ thuộc Brant (mo_hinh_po_tung_phan.tung_nguong). None ⇒ không chạy.

    Có cluster_col ⇒ sai số chuẩn sandwich theo cụm (cov_type='cluster'). Kèm bảng KIỂM GIẢ ĐỊNH
    tỷ lệ odds: OR của từng biến trong các mô hình logistic nhị phân tách tại TỪNG ngưỡng (Y > k) —
    OR lệch nhau nhiều giữa các ngưỡng gợi ý vi phạm giả định. Công cụ KHÔNG đặt ngưỡng p/độ lệch
    để kết luận — thống kê viên đọc bảng và quyết định (vd mô hình partial proportional odds)."""
    if not HAS_STATSMODELS:
        return {"error": "statsmodels chưa cài. Chạy: pip install statsmodels",
                "note": "[CẦN BỔ SUNG — hồi quy thứ tự cần statsmodels]"}
    from statsmodels.miscmodels.ordinal_model import OrderedModel

    available_covs = DV.hiep_bien_co(covariates, df.columns)
    predictors = _cot_nhom(group_col, nhom_gia) + available_covs
    cols = [outcome_col] + predictors + ([cluster_col] if cluster_col else [])
    data = df[cols].dropna()
    y_num = pd.to_numeric(data[outcome_col], errors="coerce")
    if y_num.isna().any():
        return {"error": f"Kết cục thứ tự «{outcome_col}» phải là mã số có thứ tự (vd 1–5).",
                "note": "[CẦN BIOSTATISTICIAN — kiểm tra mã hoá kết cục]"}
    muc = sorted(y_num.unique())
    if len(muc) < 3:
        return {"error": f"Kết cục chỉ có {len(muc)} mức — hồi quy thứ tự cần ≥ 3 mức; "
                         "2 mức thì dùng --outcome-type binary.",
                "note": "[CẦN BIOSTATISTICIAN]"}
    y = pd.Series(pd.Categorical(y_num, categories=muc, ordered=True), index=data.index)
    X = _ma_tran_du_bao(data, predictors)
    if loi := DV.loi_thieu_hang(X):
        return {"error": loi, "note": "[CẦN BIOSTATISTICIAN]"}
    so_theo_muc = {str(k): int((y_num == k).sum()) for k in muc}
    out: dict = {"model": "ordinal_logit_po", "n": len(data), "so_muc": len(muc),
                 "so_quan_sat_theo_muc": so_theo_muc, "canh_bao": []}
    fit_kw: dict = {"method": "bfgs", "disp": False, "maxiter": 2000}
    if cluster_col:
        n_cum = int(data[cluster_col].nunique())
        out["cluster"] = {"cot": cluster_col, "so_cum": n_cum}
        out["canh_bao"].extend(canh_bao_so_cum(data[cluster_col]))
        if n_cum < 2:
            return {"error": f"Cột cụm «{cluster_col}» chỉ có {n_cum} giá trị — không hiệu chỉnh cụm được.",
                    "note": "[CẦN BIOSTATISTICIAN]"}
        fit_kw.update(cov_type="cluster", cov_kwds={"groups": pd.factorize(data[cluster_col])[0]}, use_t=True)
    try:
        model, caught = _chay_fit_bat_canh_bao(
            lambda: OrderedModel(y, X, distr="logit").fit(**fit_kw))
    except Exception as e:  # noqa: BLE001 — lỗi fit bất kỳ phải thành thông điệp, không giết pipeline
        return {"error": f"Hồi quy thứ tự không chạy được: {e}",
                "note": "[CẦN BIOSTATISTICIAN — mô hình không hội tụ]"}
    coefs, bse, conf = model.params, model.bse, model.conf_int()
    ly_do = _ly_do_tu_canh_bao(caught)
    if model.mle_retvals.get("converged", True) is False:
        ly_do.append("statsmodels mle_retvals['converged'] = False")
    bien = [c for c in X.columns]
    for v in bien:
        ly_do.extend(_ly_do_tu_uoc_luong(str(v), coefs[v], bse[v], conf.loc[v, 0], conf.loc[v, 1]))
    results = []
    for v in bien:
        with np.errstate(over="ignore", under="ignore"):
            entry = {"variable": v, "OR_adj": round(float(np.exp(coefs[v])), 3),
                     "CI_95": [round(float(np.exp(conf.loc[v, 0])), 3),
                               round(float(np.exp(conf.loc[v, 1])), 3)],
                     "p": round(float(model.pvalues[v]), 4)}
        results.append(_gan_co_khong_hoi_tu(entry, ly_do, ("OR_adj", "CI_95", "p")))
    if cluster_col:  # 23/11/2026: SE chính chưa làm tròn + SE bánh mì Fisher CR0 — để cầu nối SPSS quy đổi GEE robust
        se_f = se_cr0_fisher_thu_tu(model, X, np.asarray(y.cat.codes), pd.factorize(data[cluster_col])[0])
        for k_, (v, r) in enumerate(zip(bien, results)):
            r["se"] = float(bse[v])
            if se_f is not None:
                r["se_cr0_fisher"] = se_f[k_]
        out["k_tham_so"] = int(len(model.params))
    out.update({"results": results, "aic": round(float(model.aic), 2),
                "cov_type": "cluster" if cluster_col else "nonrobust",
                "convergence": model.mle_retvals.get("converged", True)})
    if nhom_gia:
        out[NM.KHOA] = NM.khoi(group_col, nhom_gia, results, _kiem_chung_nhom(
            coefs.index, coefs, model.cov_params(), nhom_gia, n_cum - 1 if cluster_col else None, ly_do))
    if ly_do:
        out["khong_hoi_tu"] = True
        out["ly_do"] = ly_do
    # Kiểm giả định tỷ lệ odds: OR tại từng ngưỡng Y > k (k = mọi mức trừ mức cao nhất).
    kiem_po = []
    Xc = sm.add_constant(X, has_constant="add")
    for k in muc[:-1]:
        yk = (y_num > k).astype(float)
        if yk.nunique() < 2:
            continue
        try:
            fk, _ = _chay_fit_bat_canh_bao(lambda: sm.Logit(yk, Xc).fit(disp=False, maxiter=200))
            with np.errstate(over="ignore", under="ignore"):
                kiem_po.append({"nguong": f"Y > {k:g}",
                                "OR": {v: round(float(np.exp(fk.params[v])), 3) for v in bien}})
        except Exception as e:  # noqa: BLE001
            kiem_po.append({"nguong": f"Y > {k:g}", "loi": str(e)[:160]})
    out["kiem_gia_dinh_ty_le_odds"] = kiem_po
    out["brant"] = kiem_dinh_brant(y_num, X, muc, cluster_col, bien_chinh=_cot_nhom(group_col, nhom_gia))
    if po_tung_phan:  # 07/12/2026: SAP §5 định trước tỷ lệ odds từng phần khi Brant bác bỏ (G6-AUTO-15)
        out["po_tung_phan"] = chay_po_tung_phan(y_num, X, out["brant"],
                                                data[cluster_col] if cluster_col else None)
    if or_tung_nguong is not None:
        import mo_hinh_po_tung_phan as PPO  # noqa: PLC0415 — chỉ nạp khi SAP định trước

        out["or_tung_nguong"] = PPO.tung_nguong(
            y_num, X, _cot_nhom(group_col, nhom_gia), cum=list(data[cluster_col]) if cluster_col else None,
            so_lap=or_tung_nguong.get("so_lap"), hat_giong=or_tung_nguong.get("hat_giong"))
    return out


def chay_po_tung_phan(y_num: pd.Series, X: pd.DataFrame, brant: dict, cum=None) -> dict:
    """Cách xử lý SAP §5 định trước khi Brant bác bỏ giả định tỷ lệ odds (07/12/2026): mô hình tỷ lệ odds TỪNG PHẦN
    (mo_hinh_po_tung_phan — Peterson & Harrell 1990, kiểm chéo R ordinal::clm(nominal =)). Chỉ chạy khi Brant TỔNG THỂ
    p < 0,05; biến thả = Brant riêng p < 0,05 (luật định trước). Brant giữ ⇒ {"khong_can": True} — mô hình PO chính là
    kết quả. Không xác định được biến vi phạm / mô hình không đơn điệu ⇒ {"error"} (fail-closed, không tự chọn)."""
    import mo_hinh_po_tung_phan as PPO  # noqa: PLC0415 — chỉ nạp khi SAP định trước

    tong = brant.get("tong") if isinstance(brant, dict) else None
    p = tong.get("p") if isinstance(tong, dict) else None
    if isinstance(p, bool) or not isinstance(p, (int, float)):
        return {"error": "không có p Brant tổng thể — không quyết định được có cần tỷ lệ odds từng phần "
                         f"({(brant or {}).get('loi') or 'Brant vắng'})"}
    if p >= PPO.NGUONG_P_BRANT:
        return {"khong_can": True, "ly_do": f"Brant tổng thể p = {p} ≥ 0,05 — giả định tỷ lệ odds giữ, mô hình chính "
                                            "là tỷ lệ odds (PO)"}
    chon = PPO.bien_tha_theo_brant(brant, list(X.columns))
    if chon["loi"]:
        return {"error": chon["loi"]}
    return PPO.phan_tich(y_num, X, chon["bien"], cum=None if cum is None else list(cum))


def xu_ly_gia_dinh_cli(gia_tri: str | None) -> set:
    """Tập mã của cờ --xu-ly-gia-dinh (07/12/2026; danh mục DUY NHẤT `gia_dinh_mo_hinh.XU_LY_QUA_CO`); mã lạ ⇒ dừng
    (không bỏ qua im lặng một cách xử lý SAP định trước)."""
    import gia_dinh_mo_hinh as GD  # noqa: PLC0415

    ma = {x.strip() for x in str(gia_tri or "").split(",") if x.strip()}
    la = sorted(ma - set(GD.XU_LY_QUA_CO))
    if la:
        raise SystemExit(f"✗ DỪNG: --xu-ly-gia-dinh có mã bộ máy chưa chạy được: {', '.join(la)}")
    return ma


def _logit_irls_kieu_r(yk: np.ndarray, Xa: np.ndarray) -> tuple | None:
    """(hệ số, xác suất, nghịch đảo ma trận thông tin) của logistic theo đúng thuật toán và tiêu chí dừng mặc định của R
    `glm` (bình phương tối thiểu có trọng số lặp, |Δ lệch| / (|lệch| + 0,1) < 1e-8, tối đa 25 vòng) — thứ gói R `brant`
    dùng ở từng ngưỡng. Một mức thưa không có ca nào ở một phía ngưỡng làm hệ số của RIÊNG mức đó đi ra vô hạn: tiêu chí
    theo độ lệch dừng ở hệ số lớn với sai số chuẩn rất lớn, các hệ số khác không đổi. None ⇒ không dùng được (tách biệt
    hoàn toàn cả mô hình, không hội tụ, ma trận suy biến)."""
    mu = (yk + 0.5) / 2
    eta, lech_cu, b = np.log(mu / (1 - mu)), float("inf"), None
    for _ in range(25):
        w = np.clip(mu * (1 - mu), 1e-300, None)
        z = eta + (yk - mu) / w
        A = Xa.T @ (Xa * w[:, None])
        b = np.linalg.solve(A, Xa.T @ (w * z))
        eta = Xa @ b
        mu = np.clip(1 / (1 + np.exp(-np.clip(eta, -700, 700))), 1e-15, 1 - 1e-15)
        lech = float(-2 * np.sum(np.where(yk > 0, np.log(mu), np.log1p(-mu))))
        if abs(lech - lech_cu) / (abs(lech) + 0.1) < 1e-8:
            break
        lech_cu = lech
    else:
        return None
    if lech < 1e-4 or not np.isfinite(b).all():  # tách biệt HOÀN TOÀN: không có thông tin nào để so hệ số
        return None
    nghich = np.linalg.inv(Xa.T @ (Xa * (mu * (1 - mu))[:, None]))
    return (b, mu, nghich) if np.isfinite(nghich).all() and (np.diag(nghich) > 0).all() else None


#: sai số chuẩn trên thang log odds vượt mốc này ⇒ hệ số ở ngưỡng đó không có thông tin (mức thưa tách biệt)
SE_TACH_BIET_BRANT = 50.0


def kiem_dinh_brant(y_num: pd.Series, X: pd.DataFrame, muc: list, cluster_col: str | None = None,
                    bien_chinh: str | list | None = None) -> dict:
    """Kiểm định Brant (Brant 1990, Biometrics 46:1171–1178) cho giả định tỷ lệ odds (N10, 28/09/2026).

    Ước lượng J−1 mô hình logistic nhị phân tại từng ngưỡng Y > k trên CÙNG ma trận dự báo, dựng hiệp phương
    sai chéo giữa các ước lượng (Cov(y_j, y_l) = π_l(1 − π_j) với j ≤ l), rồi kiểm định Wald H0: hệ số dốc bằng
    nhau ở mọi ngưỡng — tổng thể (df = (J−2)·p) và theo từng biến (df = J−2). Giả định quan sát ĐỘC LẬP (không
    hiệu chỉnh cụm). Công cụ chỉ báo số, KHÔNG tự đổi mô hình: p nhỏ ⇒ thống kê viên cân nhắc partial
    proportional odds theo SAP. Lỗi số học/tách hoàn toàn ⇒ trả {"loi": ...}, không bịa thống kê.

    22/12/2026: một mức thưa tách biệt ở MỘT ngưỡng (vd không ai mức «khác» trả lời «rất không hài lòng») làm Newton
    suy biến ⇒ trước đây cả kiểm định báo lỗi, giả định của mô hình chính «chưa đo được». Nay ngưỡng đó khớp bằng đúng
    thuật toán của gói R `brant` (`_logit_irls_kieu_r`). Hệ số của mức tách biệt không có thông tin: `tong`, `theo_bien`
    chỉ so các hệ số so được (bậc tự do giảm theo — giữ đủ bậc tự do thì p lớn giả), `tach_biet` ghi mức nào ở ngưỡng
    nào. Chính phơi nhiễm (`bien_chinh`) bị tách biệt ⇒ vẫn trả lỗi.

    `tong_goi_r` là con số gói R `brant` 0.3.0 in ra, để đối chiếu: gói chép khối hiệp phương sai chéo xuống dưới đường
    chéo mà không chuyển vị (ma trận không đối xứng) và tính đủ bậc tự do cho hệ số tách biệt ⇒ lệch nhẹ so với `tong`.
    """
    if not HAS_SCIPY:
        return {"loi": "Cần scipy để tính p của kiểm định Brant."}
    Xc = sm.add_constant(X, has_constant="add")
    ten, Xa = list(X.columns), Xc.to_numpy(float)
    chinh = {bien_chinh} if isinstance(bien_chinh, str) else set(bien_chinh or ())
    y = pd.to_numeric(y_num, errors="coerce").to_numpy(float)
    q, m = Xa.shape[1], len(muc) - 1
    if m < 2:
        return {"loi": "Cần ≥ 3 mức kết cục cho kiểm định Brant."}
    try:
        betas, pis, nghich, tach = [], [], [], {}
        for k in muc[:-1]:
            yk = (y > k).astype(float)
            loi_nguong = {"loi": f"Logistic tại ngưỡng Y > {k:g} không hội tụ/tách hoàn toàn — không tính Brant."}
            try:
                fk, caught = _chay_fit_bat_canh_bao(lambda: sm.Logit(yk, Xa).fit(disp=False, maxiter=200))
                hong = bool(_ly_do_tu_canh_bao(caught)) or not fk.mle_retvals.get("converged", True)
            except (np.linalg.LinAlgError, ValueError):
                hong = True
            if hong:
                try:
                    thay = _logit_irls_kieu_r(yk, Xa)
                except (np.linalg.LinAlgError, ValueError, FloatingPointError):
                    thay = None
                khong_so = [ten[i - 1] for i in range(1, q) if thay and thay[2][i, i] > SE_TACH_BIET_BRANT ** 2]
                # chỉ nhận khi đúng là vài mức tách biệt: không có mức nào ⇒ lỗi khác; mọi hệ số ⇒ không còn gì để so
                if not khong_so or len(khong_so) == q - 1 or chinh & set(khong_so):
                    return loi_nguong
                tach[f"{k:g}"] = khong_so
                betas.append(thay[0])
                pis.append(thay[1])
                nghich.append(thay[2])
                continue
            pi = fk.predict(Xa)
            betas.append(np.asarray(fk.params, float))
            pis.append(pi)
            nghich.append(np.linalg.inv(Xa.T @ (Xa * (pi * (1 - pi))[:, None])))
        V, V_goi = np.zeros((m * q, m * q)), np.zeros((m * q, m * q))
        for j in range(m):
            for k2 in range(j, m):
                c = nghich[j] @ (Xa.T @ (Xa * (pis[k2] * (1 - pis[j]))[:, None])) @ nghich[k2]
                V[j * q:(j + 1) * q, k2 * q:(k2 + 1) * q] = c
                V[k2 * q:(k2 + 1) * q, j * q:(j + 1) * q] = c.T
                V_goi[j * q:(j + 1) * q, k2 * q:(k2 + 1) * q] = c
                V_goi[k2 * q:(k2 + 1) * q, j * q:(j + 1) * q] = c
        b = np.concatenate(betas)

        nguong = [f"{k:g}" for k in muc[:-1]]

        def _wald(chi_so, bo_tach=True, V=V):
            dong = []
            for v in chi_so:
                # so từng ngưỡng với ngưỡng đầu tiên CÓ thông tin về hệ số này
                co = [t for t in range(m) if not (bo_tach and ten[v] in tach.get(nguong[t], ()))]
                for t in co[1:]:
                    r = np.zeros(m * q)
                    r[co[0] * q + 1 + v], r[t * q + 1 + v] = 1.0, -1.0
                    dong.append(r)
            if not dong:
                return {"chi2": None, "df": 0, "p": None}
            D = np.array(dong)
            d = D @ b
            chi = float(d @ np.linalg.solve(D @ V @ D.T, d))
            return {"chi2": round(chi, 3), "df": len(dong), "p": round(float(sp_stats.chi2.sf(chi, len(dong))), 4)}

        out = {"tong": _wald(range(len(ten))), "theo_bien": {v: _wald([i]) for i, v in enumerate(ten)}}
        out["tong_goi_r"] = _wald(range(len(ten)), bo_tach=False, V=V_goi)
        if tach:
            out["tach_biet"] = tach
    except (np.linalg.LinAlgError, ValueError) as exc:
        return {"loi": f"Không tính được kiểm định Brant: {exc}"}
    if cluster_col:
        out["canh_bao"] = [f"Kiểm định Brant giả định quan sát độc lập — dữ liệu gom cụm «{cluster_col}» làm p nhỏ "
                           "giả; đọc cùng bảng OR theo ngưỡng [CẦN THỐNG KÊ VIÊN]."]
    return out


def icc_cum(df: pd.DataFrame, outcome_col: str, cluster_col: str) -> dict:
    """ICC(1) một chiều (ANOVA, cỡ cụm không đều hiệu chỉnh bằng n0) + hiệu ứng thiết kế.

    ICC = (MSB − MSW) / (MSB + (n0 − 1)·MSW),  n0 = (N − Σnᵢ²/N) / (k − 1)
    DE = 1 + (m̄ − 1)·ICC (m̄ = cỡ cụm trung bình; ICC âm tính thành 0 khi dùng cho DE)
    Dạng ICC(1) theo Shrout & Fleiss 1979 (PMID 18839484). Tính trên ĐIỂM SỐ của kết cục (thang
    1–5 coi như số) — là xấp xỉ tuyến tính, không phải ICC trên thang tiềm ẩn của mô hình thứ tự."""
    data = df[[outcome_col, cluster_col]].dropna()
    y = pd.to_numeric(data[outcome_col], errors="coerce")
    if y.isna().any():
        return {"error": f"«{outcome_col}» phải là số để tính ICC"}
    nhom = data.assign(_y=y).groupby(cluster_col)["_y"]
    n_i = nhom.size()
    k, N = int(len(n_i)), int(n_i.sum())
    if k < 2 or N - k < 1:
        return {"error": f"Cần ≥ 2 cụm và nhiều quan sát hơn số cụm (đang có {k} cụm, {N} quan sát)"}
    tb = y.mean()
    ssb = float((n_i * (nhom.mean() - tb) ** 2).sum())
    ssw = float(((y - nhom.transform("mean")) ** 2).sum())
    msb, msw = ssb / (k - 1), ssw / (N - k)
    n0 = (N - float((n_i ** 2).sum()) / N) / (k - 1)
    mau = msb + (n0 - 1) * msw
    icc = float((msb - msw) / mau) if mau > 0 else float("nan")
    m_tb = N / k
    de = 1 + (m_tb - 1) * max(icc, 0.0) if np.isfinite(icc) else float("nan")
    return {"cot_cum": cluster_col, "so_cum": k, "n": N, "co_cum_trung_binh": round(m_tb, 2),
            "co_cum_min": int(n_i.min()), "co_cum_max": int(n_i.max()), "n0": round(n0, 3),
            "icc": round(icc, 4) if np.isfinite(icc) else None,
            "hieu_ung_thiet_ke": round(de, 3) if np.isfinite(de) else None,
            "co_mau_hieu_dung": round(N / de, 1) if np.isfinite(de) and de > 0 else None,
            "ghi_chu": "ICC(1) ANOVA một chiều trên điểm số (xấp xỉ tuyến tính); ICC âm → dùng 0 cho DE."}


Z_95 = 1.959963984540054


def he_so_bac_tu_do(so_cum: int) -> float:
    """(z₀,₉₇₅ ÷ t₀,₉₇₅; K−1)² — hiệu chỉnh bậc tự do thiết kế cho cỡ mẫu hiệu dụng của mẫu chùm.

    THÊM 17/10/2026 (SAP C1a 1.2 §3, thẩm định độc lập): Dean & Pagano 2015 (J Surv Stat Methodol 3(4):484–503,
    doi:10.1093/jssam/smv024) — KTC kiểu Wilson trên cỡ mẫu hiệu dụng cần nhân n hiệu dụng với hệ số này (K = số cụm);
    K = 50 ⇒ ≈ 0,951. Thiếu scipy ⇒ 1 (không hiệu chỉnh) — nơi gọi ghi cảnh báo."""
    if so_cum < 2 or not HAS_SCIPY:
        return 1.0
    return float((Z_95 / sp_stats.t.ppf(0.975, so_cum - 1)) ** 2)


def _wilson(p: float, n: float, z: float = Z_95) -> list:
    """KTC Wilson score cho một tỷ lệ; n có thể là cỡ mẫu hiệu dụng (không nguyên). Tỷ lệ 0 ⇒ cận dưới ĐÚNG 0, tỷ lệ
    1 ⇒ cận trên ĐÚNG 1: hai số hạng triệt tiêu nhau, phép trừ dấu phẩy động để lại cỡ 10⁻¹⁸ và bảng in «< 0,1» cho
    0/469 cạnh «0,0» cho 0/385 (27/12/2026)."""
    if n <= 0:
        return [float("nan"), float("nan")]
    mau = 1 + z * z / n
    tam = (p + z * z / (2 * n)) / mau
    nua = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / mau
    return [0.0 if p == 0 else max(0.0, tam - nua), 1.0 if p == 1 else min(1.0, tam + nua)]


def ty_le_wilson_cum(df: pd.DataFrame, col: str, nguong: float | None = None,
                     cluster_col: str | None = None, mau_so_toi_thieu: int | None = None,
                     mau_so_mo_ta: int | None = None) -> dict:
    """Tỷ lệ + KTC 95% Wilson; có cụm thì Wilson trên CỠ MẪU HIỆU DỤNG n/DE.

    - Không có ``nguong``: cột phải là 0/1 (1 = sự kiện). Có ``nguong``: sự kiện = giá trị ≥ ngưỡng
      (vd hài lòng = G1 ≥ 4 theo SAP C1a) — ngưỡng do SAP khoá, công cụ không tự chọn.
    - DE thiết kế (tuyến tính hoá, ước lượng tỷ số theo cụm):
      Var(p̂) = K/(K−1) · Σ_c (t_c − p̂·m_c)² / n², DE = Var(p̂) / [p̂(1−p̂)/n], chặn dưới 1
      (không để gom cụm làm KTC HẸP hơn giả định độc lập). DE theo ICC(1) báo kèm để đối chiếu.
    - 17/10/2026 (SAP C1a 1.2 §3): KTC chính = Wilson trên n hiệu dụng ĐÃ hiệu chỉnh bậc tự do thiết kế
      n/DE × (z/t_{K−1})² (Dean & Pagano 2015); báo kèm CV cỡ cụm (độ lệch chuẩn tổng thể ÷ trung bình số quan sát
      mỗi cụm) và DE theo ICC công thức cụm không đều 1 + ((CV²+1)·m̄ − 1)·ICC (Eldridge 2006, doi:10.1093/ije/dyl129).
    - 23/12/2026 (SAP BTM §4): ``mau_so_toi_thieu`` — mẫu số nhỏ hơn mức này ⇒ `chi_dem`: chỉ n/N, không tỷ lệ, không
      KTC; ``mau_so_mo_ta`` — mẫu số nhỏ hơn mức này ⇒ `chi_mo_ta`: có tỷ lệ và KTC, chỉ diễn giải mô tả. Mức do SAP
      khai.
    """
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415 — nạp trễ: mô-đun đó nạp lại tệp này

    if col not in df.columns:
        return {"cot": col, "error": f"không có cột «{col}»"}
    cols = [col] + ([cluster_col] if cluster_col else [])
    data = df[cols].dropna()
    x = pd.to_numeric(data[col], errors="coerce")
    if x.isna().any():
        return {"cot": col, "error": f"«{col}» phải là số"}
    if nguong is None:
        if not set(x.unique()) <= {0, 1}:
            return {"cot": col, "error": f"«{col}» không phải 0/1 — cần --nguong-ty-le do SAP khoá"}
        y = x.astype(int)
    else:
        y = (x >= nguong).astype(int)
    n = int(len(y))
    theo_nguong = PSB.nguong_mau_so(n, mau_so_toi_thieu, mau_so_mo_ta)
    if theo_nguong.get("chi_dem"):
        return {"cot": col, "dinh_nghia": (f"{col} ≥ {nguong:g}" if nguong is not None else f"{col} = 1"),
                "n": n, "so_su_kien": int(y.sum()), "ty_le": None, "so_thieu_bo_qua": int(len(df) - n),
                "canh_bao": [], "phuong_phap": "chỉ báo số người (n/N)", **theo_nguong}
    if n == 0:
        return {"cot": col, "error": "không còn quan sát sau khi bỏ dữ liệu thiếu"}
    su_kien = int(y.sum())
    p = su_kien / n
    ci_doc_lap = _wilson(p, n)
    out = {"cot": col, "dinh_nghia": (f"{col} ≥ {nguong:g}" if nguong is not None else f"{col} = 1"),
           # sáu chữ số: bốn chữ số rồi in phần trăm một chữ số lẻ là làm tròn HAI lần (27/12/2026: 0,52153 ⇒ 0,5215 ⇒
           # «52,1%» ở kết cục chính, «52,2%» ở chuỗi chăm sóc của cùng một bài)
           "n": n, "so_su_kien": su_kien, "ty_le": round(p, 6),
           "CI_95_wilson_doc_lap": [round(v, 6) for v in ci_doc_lap],
           "so_thieu_bo_qua": int(len(df) - n), "canh_bao": [], **theo_nguong}
    if not cluster_col:
        out["phuong_phap"] = "Wilson score (giả định quan sát độc lập)"
        return out
    nhom = pd.DataFrame({"y": y.values, "c": data[cluster_col].values}).groupby("c")["y"]
    t_c, m_c = nhom.sum(), nhom.size()
    K = int(len(m_c))
    out["cluster"] = {"cot": cluster_col, "so_cum": K}
    if K < 2:
        out["error"] = f"Cần ≥ 2 cụm để hiệu chỉnh (đang có {K})"
        return out
    var_lin = K / (K - 1) * float(((t_c - p * m_c) ** 2).sum()) / (n * n)
    var_srs = p * (1 - p) / n
    ic = icc_cum(pd.DataFrame({"y": y.values, "c": data[cluster_col].values}), "y", "c")
    out["de_theo_icc"] = ic.get("hieu_ung_thiet_ke")
    out["icc"] = ic.get("icc")
    m_tb = float(m_c.mean())
    cv = float(m_c.std(ddof=0) / m_tb) if m_tb > 0 else float("nan")
    out["cv_co_cum"] = round(cv, 3) if np.isfinite(cv) else None
    if ic.get("icc") is not None and np.isfinite(cv):
        out["de_theo_icc_eldridge"] = round(1 + ((cv * cv + 1) * m_tb - 1) * max(float(ic["icc"]), 0.0), 3)
    if var_srs > 0:
        de_tho = var_lin / var_srs
        de = max(1.0, de_tho)
        out["de_thiet_ke_tho"] = round(de_tho, 3)
    else:
        de = 1.0
        out["canh_bao"].append("Tỷ lệ bằng 0 hoặc 1 — không ước lượng được DE; KTC dưới đây là Wilson độc lập.")
    n_hd = n / de
    hs = he_so_bac_tu_do(K)
    out["hieu_ung_thiet_ke"] = round(de, 3)
    out["co_mau_hieu_dung"] = round(n_hd, 1)
    out["he_so_bac_tu_do"] = round(hs, 4)
    out["co_mau_hieu_dung_hieu_chinh_bac_tu_do"] = round(n_hd * hs, 1)
    out["CI_95"] = [round(v, 6) for v in _wilson(p, n_hd * hs)]
    out["phuong_phap"] = ("Wilson score trên cỡ mẫu hiệu dụng n/DE × (z/t_{K−1})²; DE từ phương sai tuyến tính hoá "
                          "theo cụm (chặn dưới 1); hiệu chỉnh bậc tự do theo Dean & Pagano 2015")
    if not HAS_SCIPY:
        out["canh_bao"].append("Thiếu scipy — KHÔNG hiệu chỉnh được bậc tự do thiết kế; KTC hẹp hơn SAP quy định.")
    out["canh_bao"].extend(canh_bao_so_cum(data[cluster_col]))
    return out


def them_thuoc_dien(ds: list, df: pd.DataFrame, nhanh: dict) -> list:
    """Ghi `n_thuoc_dien` — số người THUỘC DIỆN ĐO — vào từng tỷ lệ có Branching Logic trong từ điển của đề tài.

    26/12/2026 (đọc bài thử nghiệm thí điểm): tuân thủ tin nhắn chỉ hỏi ở nhóm nhận tin còn ở lại, bản thảo in «25/60»
    như thể 35 người thiếu dữ liệu. Nhánh không đánh giá được, hay có người ngoài diện mà vẫn có số ⇒ không ghi: thà
    giữ mẫu số chung còn hơn in một số người thuộc diện sai."""
    for r in ds:
        bt = nhanh.get(r.get("cot"))
        if not bt or "error" in r:
            continue
        try:
            thoa, _duoc = _mat_na_nhanh(df, bt)
        except LoiGanDaTri:
            continue
        if not df[r["cot"]].notna().to_numpy()[~thoa].any():
            r["n_thuoc_dien"] = int(thoa.sum())
    return ds


def format_ty_le_text(ds: list) -> str:
    lines = ["BẢNG 1b — TỶ LỆ + KTC 95% WILSON (Mục tiêu mô tả)", "=" * 70]
    for r in ds:
        if "error" in r:
            lines.append(f"  {r['cot']}: LỖI — {r['error']}")
            continue
        if r.get("chi_dem"):
            lines.append(f"\n  {r['dinh_nghia']}: {r['so_su_kien']}/{r['n']}  (bỏ {r['so_thieu_bo_qua']} thiếu)")
            lines.append(f"    Chỉ báo số người — {r['ly_do_nguong']}")
            continue
        lines.append(f"\n  {r['dinh_nghia']}: {r['so_su_kien']}/{r['n']} = {r['ty_le'] * 100:.1f}%"
                     f"  (bỏ {r['so_thieu_bo_qua']} thiếu)")
        a, b = r["CI_95_wilson_doc_lap"]
        lines.append(f"    KTC 95% Wilson giả định độc lập: {a * 100:.1f}%–{b * 100:.1f}%")
        if "CI_95" in r:
            a, b = r["CI_95"]
            lines.append(f"    KTC 95% hiệu chỉnh cụm «{r['cluster']['cot']}» ({r['cluster']['so_cum']} cụm): "
                         f"{a * 100:.1f}%–{b * 100:.1f}%  | DE = {r['hieu_ung_thiet_ke']}"
                         f" (thô {r.get('de_thiet_ke_tho', '—')}; theo ICC {r.get('de_theo_icc')},"
                         f" ICC = {r.get('icc')}; CV cỡ cụm {r.get('cv_co_cum')} ⇒ DE Eldridge"
                         f" {r.get('de_theo_icc_eldridge')})"
                         f" | n hiệu dụng ≈ {r['co_mau_hieu_dung']}"
                         f" (× bậc tự do {r.get('he_so_bac_tu_do')} ⇒"
                         f" {r.get('co_mau_hieu_dung_hieu_chinh_bac_tu_do')})")
        if r.get("chi_mo_ta"):
            lines.append(f"    Chỉ diễn giải mô tả — {r['ly_do_nguong']}")
        for cb in r.get("canh_bao", []):
            lines.append(f"    ⚠ {cb}")
    lines.append("\n  " + "Báo KTC hiệu chỉnh cụm làm kết quả chính khi dữ liệu gom cụm; KTC độc lập chỉ để đối chiếu.")
    return "\n".join(lines)


def linear_hc3(df: pd.DataFrame, outcome_col: str, group_col: str, covariates: list,
               cluster_col: str | None = None, *, nhom_gia: dict | None = None) -> dict:
    """Phân tích nhạy cảm: OLS coi kết cục là liên tục, sai số HC3 (hoặc sandwich theo cụm nếu có cụm)."""
    if not HAS_STATSMODELS:
        return {"error": "statsmodels chưa cài. Chạy: pip install statsmodels"}
    available_covs = DV.hiep_bien_co(covariates, df.columns)
    predictors = _cot_nhom(group_col, nhom_gia) + available_covs
    cols = [outcome_col] + predictors + ([cluster_col] if cluster_col else [])
    data = df[cols].dropna()
    X = _ma_tran_du_bao(data, predictors)
    if loi := DV.loi_thieu_hang(X):
        return {"error": loi}
    X = sm.add_constant(X, has_constant="add")
    y = pd.to_numeric(data[outcome_col], errors="coerce").astype(float)
    if cluster_col:
        cov_type, kw = "cluster", {"cov_kwds": {"groups": pd.factorize(data[cluster_col])[0]}, "use_t": True}
    else:
        cov_type, kw = "HC3", {}
    try:
        model = sm.OLS(y, X).fit(cov_type=cov_type, **kw)
    except Exception as e:  # noqa: BLE001
        return {"error": f"OLS nhạy cảm không chạy được: {e}"}
    conf = model.conf_int()
    results = [{"variable": v, "beta": round(float(model.params[v]), 4),
                "CI_95": [round(float(conf.loc[v, 0]), 4), round(float(conf.loc[v, 1]), 4)],
                "p": round(float(model.pvalues[v]), 4)}
               for v in model.params.index if v != "const"]
    out = {"model": "linear_sensitivity", "cov_type": cov_type, "n": len(data),
           "r_squared": round(float(model.rsquared), 4), "results": results}
    if nhom_gia:
        out[NM.KHOA] = NM.khoi(group_col, nhom_gia, results, _kiem_chung_nhom(
            model.params.index, model.params, model.cov_params(), nhom_gia,
            int(data[cluster_col].nunique()) - 1 if cluster_col else None))
    if cluster_col:
        out["cluster"] = {"cot": cluster_col, "so_cum": int(data[cluster_col].nunique())}
    return out


def format_ordinal_text(od: dict) -> str:
    if "error" in od:
        return f"HỒI QUY THỨ TỰ: {od['error']}\n{od.get('note', '')}"
    se = "hiệu chỉnh cụm theo «" + od["cluster"]["cot"] + "»" if od.get("cluster") else "thường (không hiệu chỉnh cụm)"
    lines = ["BẢNG 4 — HỒI QUY LOGISTIC THỨ TỰ (PROPORTIONAL ODDS)", "=" * 70,
             f"  n = {od['n']} | số mức kết cục = {od['so_muc']} | AIC = {od.get('aic', '?')} | sai số chuẩn: {se}",
             "  Số quan sát theo mức: " + ", ".join(f"{k}: {v}" for k, v in od["so_quan_sat_theo_muc"].items())]
    if od.get("don_vi_phoi_nhiem"):
        lines.append(f"  Đơn vị phơi nhiễm: {od['don_vi_phoi_nhiem']['dien_giai']}")
    if od.get("khong_hoi_tu"):
        lines += [f"  {DONG_KHONG_HOI_TU}", f"  {GHI_CHU_KHONG_HOI_TU}"]
        lines += [f"    - {ld}" for ld in od.get("ly_do", [])[:6]]
    lines += [f"\n  {'Biến số':<28} {'OR':>14}  {'95%CI':>20}  {'p':>8}", "  " + "-" * 60]
    for r in od.get("results", []):
        if r.get("khong_hoi_tu") or "CI_95" not in r:
            lines.append(f"  {r['variable'][:28]:<28} {DONG_KHONG_HOI_TU}")
            continue
        ci = f"{r['CI_95'][0]}–{r['CI_95'][1]}"
        lines.append(f"  {r['variable'][:28]:<28} {r['OR_adj']:>14}  {ci:>20}  {p_trong_bang(r['p']):>8}")
    lines.append("\n  OR > 1: tăng odds ở mức kết cục CAO HƠN (mọi ngưỡng, theo giả định tỷ lệ odds).")
    po = od.get("kiem_gia_dinh_ty_le_odds") or []
    lines += NM.dong_khoi(od.get(NM.KHOA))
    if po:
        lines += ["\n  KIỂM GIẢ ĐỊNH TỶ LỆ ODDS — OR của logistic nhị phân tách tại từng ngưỡng:"]
        for row in po:
            if "loi" in row:
                lines.append(f"    {row['nguong']}: lỗi — {row['loi']}")
            else:
                lines.append(f"    {row['nguong']}: " + ", ".join(f"{k}={v}" for k, v in row["OR"].items()))
        lines.append("    OR lệch nhiều giữa các ngưỡng gợi ý vi phạm giả định — công cụ KHÔNG tự kết luận "
                     "[CẦN THỐNG KÊ VIÊN].")
    br = od.get("brant")
    if br:
        lines.append("\n  KIỂM ĐỊNH BRANT (H0: hệ số bằng nhau ở mọi ngưỡng — Brant 1990):")
        if br.get("loi"):
            lines.append(f"    {br['loi']} [CẦN THỐNG KÊ VIÊN]")
        else:
            t = br["tong"]
            lines.append(f"    Tổng thể: χ² = {t['chi2']}, df = {t['df']}, {p_lien_dong(t['p'])}")
            for v, r in br["theo_bien"].items():
                lines.append(f"    {v[:28]:<28} χ² = {r['chi2']}, df = {r['df']}, {p_lien_dong(r['p'])}")
            lines.append("    p nhỏ gợi ý vi phạm giả định; mô hình thay thế (partial proportional odds) là quyết "
                         "định của thống kê viên theo SAP — công cụ KHÔNG tự đổi [CẦN THỐNG KÊ VIÊN].")
        lines += [f"    ⚠ {c}" for c in br.get("canh_bao", [])]
    for cb in od.get("canh_bao", []):
        lines.append(f"  ⚠ {cb}")
    pp = od.get("po_tung_phan")
    if isinstance(pp, dict):
        if pp.get("khong_can"):
            lines.append(f"\n  TỶ LỆ ODDS TỪNG PHẦN (SAP §5): không cần — {pp['ly_do']}")
        else:
            import mo_hinh_po_tung_phan as PPO  # noqa: PLC0415
            lines += PPO.format_text(pp)
    if isinstance(od.get("or_tung_nguong"), dict):
        import mo_hinh_po_tung_phan as PPO  # noqa: PLC0415
        lines += PPO.dong_tung_nguong(od["or_tung_nguong"])
    return "\n".join(lines)


def format_icc_text(ic: dict) -> str:
    if "error" in ic:
        return f"ICC THEO CỤM: {ic['error']}"
    return "\n".join([
        f"ICC THEO CỤM «{ic['cot_cum']}» — hiệu ứng thiết kế", "=" * 70,
        f"  Số cụm = {ic['so_cum']} | n = {ic['n']} | cỡ cụm TB = {ic['co_cum_trung_binh']} "
        f"(min {ic['co_cum_min']}, max {ic['co_cum_max']})",
        f"  ICC(1) = {ic['icc']} | DE = {ic['hieu_ung_thiet_ke']} | cỡ mẫu hiệu dụng ≈ {ic['co_mau_hieu_dung']}",
        f"  {ic['ghi_chu']} Nguồn dạng ICC(1): Shrout & Fleiss 1979, PMID 18839484.",
    ])


def format_hc3_text(lh: dict) -> str:
    if "error" in lh:
        return f"PHÂN TÍCH NHẠY CẢM: {lh['error']}"
    se = f"sandwich theo cụm «{lh['cluster']['cot']}» ({lh['cluster']['so_cum']} cụm)" if lh.get("cluster") else "HC3"
    lines = ["BẢNG 6 — PHÂN TÍCH NHẠY CẢM: OLS (kết cục coi là liên tục)", "=" * 70,
             f"  n = {lh['n']} | R² = {lh['r_squared']} | sai số chuẩn: {se}",
             f"\n  {'Biến số':<28} {'β':>12}  {'95%CI':>24}  {'p':>8}", "  " + "-" * 60]
    for r in lh["results"]:
        ci = f"{r['CI_95'][0]}–{r['CI_95'][1]}"
        lines.append(f"  {r['variable'][:28]:<28} {r['beta']:>12}  {ci:>24}  {p_trong_bang(r['p']):>8}")
    return "\n".join(lines + NM.dong_khoi(lh.get(NM.KHOA)))


def generate_r_script_ordinal(study: str, gate: str, outcome_col: str, group_col: str,
                              covariates: list, cluster_col: str | None, phan_loai: list | None = None) -> str:
    """Script R đối chiếu: ordinal::clm (+ clmm nếu có cụm), lm + sandwich HC3/vcovCL. `phan_loai` ⇒ factor()."""
    formula = " + ".join(f"factor({c})" if c in (phan_loai or []) else c for c in [group_col] + covariates)
    run_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    cum = (
        f"# Mô hình hỗn hợp (hệ số chặn ngẫu nhiên theo cụm) — KHÁC sai số sandwich của Python:\n"
        f"m_clmm <- clmm(y_ord ~ {formula} + (1 | {cluster_col}), data = data)\n"
        "summary(m_clmm)\n"
        f"vc <- sandwich::vcovCL(m_lm, cluster = ~{cluster_col}, type = \"HC1\")\n"
        f"df_suy_luan <- length(unique(na.omit(data${cluster_col}))) - 1  # t(G−1), như Python (N11)\n"
        if cluster_col else
        "vc <- sandwich::vcovHC(m_lm, type = \"HC3\")\n"
        "df_suy_luan <- Inf  # z, như Python (HC3 không cụm)\n"
    )
    return (
        f"# ══════════════════════════════════════════════\n"
        f"# Script R tái lặp (kết cục THỨ TỰ) — {study} | {gate}\n"
        f"# Tạo tự động bởi run_stats_analysis.py · Ngày: {run_date}\n"
        f"# ══════════════════════════════════════════════\n"
        "library(ordinal); library(sandwich); library(lmtest)\n"
        'data <- read.csv("data.csv")  # thay đường dẫn tới bộ dữ liệu ĐÃ KHOÁ\n'
        f"data$y_ord <- factor(data${outcome_col}, ordered = TRUE)\n\n"
        "# 1. Logistic thứ tự (proportional odds) — OR + 95%CI\n"
        f"m_clm <- clm(y_ord ~ {formula}, data = data, link = \"logit\")\n"
        "exp(cbind(OR = coef(m_clm), confint(m_clm)))[names(coef(m_clm)) %in% names(m_clm$beta), ]\n"
        "nominal_test(m_clm)  # kiểm giả định tỷ lệ odds (thống kê viên đọc)\n\n"
        "# 2. Phân tích nhạy cảm OLS\n"
        f"m_lm <- lm({outcome_col} ~ {formula}, data = data)\n"
        f"{cum}coeftest(m_lm, vcov = vc, df = df_suy_luan)\n\n"
        'sink("session_info.txt"); sessionInfo(); sink()\n'
    )


# ════════════════════════════════════════════════════════════════════════════
# 7. ĐỊNH DẠNG ĐẦU RA CHO AGENT
# ════════════════════════════════════════════════════════════════════════════

NHOM_TOAN_BO = "Toàn bộ"
# 22/11/2026: «ma_dang_ky» — mã đăng ký thử nghiệm của bảng trích xuất tổng quan (định danh báo cáo nguồn, PRISMA 2020
# mục 17), không phải đặc điểm để đếm tần suất
_COT_DINH_DANH_BANG1 = frozenset({"record_id", "ma_nguoi_tham_gia", "study_id", "transcript_id", "ma_phieu",
                                  "ma_dang_ky", "trich_dan"})


def _la_cot_ngay_thang(ten: str, cot: pd.Series) -> bool:
    """Cột tên «ngay…» là NGÀY THÁNG, trừ khi nó là mã phân loại (số nguyên, ≤ 10 mức).

    22/12/2026 (C1a, B1): `ngay_trong_tuan` — thứ trong tuần, mã 1–7, SAP §11 đòi có ở Bảng 1 — từng bị bỏ lặng lẽ chỉ
    vì tên bắt đầu bằng «ngay»."""
    if not str(ten).startswith("ngay"):
        return False
    s = cot.dropna()
    ma = pd.api.types.is_numeric_dtype(s) and s.nunique() <= 10 and bool((s.astype(float) % 1 == 0).all())
    return not ma


def cot_thu_tu_trong_bo(df: pd.DataFrame, bo_ghep: str, toi_thieu: int = 10) -> list:
    """Cột chỉ đánh số các dòng của bộ ghép: trong mỗi bộ không trị nào lặp lại, và cả tệp chỉ có đúng bấy nhiêu trị như
    số dòng của bộ lớn nhất. Dưới `toi_thieu` bộ thì không kết luận (một biến hai mức có thể tình cờ khác nhau ở mọi
    cặp)."""
    nhom = df.groupby(bo_ghep)
    co = nhom.size()
    if len(co) < toi_thieu or co.max() < 2:
        return []
    return [c for c in df.columns if c != bo_ghep and df[c].notna().all() and df[c].nunique() == co.max()
            and bool((nhom[c].nunique() == co).all())]


def cot_ma_bang1(df: pd.DataFrame, bo_ghep: str | None, cot_cum: str | None, da_khai: bool) -> tuple:
    """Cột MÃ không phải đặc điểm của người nên không vào Bảng 1: mã bộ ghép (luôn bỏ), cột đánh số thứ tự dòng trong
    bộ ghép (cửa sổ thứ mấy, chứng thứ mấy) và mã cụm có trên 10 mức khi SAP không tự khai biến của bảng. 24/12/2026:
    năm bài ghép cặp in «Mã bộ ghép: 149,50 [75,00–224,00]»."""
    ra = [bo_ghep, *cot_thu_tu_trong_bo(df, bo_ghep)] if bo_ghep else []
    if cot_cum and not da_khai and cot_cum in df.columns and df[cot_cum].nunique() > 10:
        ra.append(cot_cum)
    return tuple(ra)


def bien_bang1_mo_ta(df: pd.DataFrame, ung_vien: list, bo: tuple = ()) -> list:
    """Biến mô tả của Bảng 1 (17/11/2026, dùng chung với phan_tich_thiet_ke_dac_thu): bỏ cột định danh, ngày, văn bản
    tự do (chữ có nhiều giá trị), cột rỗng và các cột `bo` (biến chia nhóm, kết cục trình bày ở bảng khác). Bảng 1 của
    tóm tắt từng chép cả «R0001: 1(0%); R0002: …» khi đưa nguyên mọi cột vào."""
    loai = set(_COT_DINH_DANH_BANG1) | {str(b) for b in bo if b}
    ra = []
    for c in ung_vien:
        if c in loai or c not in df.columns or _la_cot_ngay_thang(c, df[c]):
            continue
        cot = df[c].dropna()
        if cot.empty:
            continue
        if not pd.api.types.is_numeric_dtype(cot):
            chu = cot.astype(str)
            if chu.str.match(r"^\d{4}-\d{2}-\d{2}").mean() > 0.5 or chu.nunique() > max(10, len(chu) // 2):
                continue
        ra.append(c)
    return ra


def phoi_nhiem_khong_chia_cot(cot: pd.Series, kieu_ket_cuc: str, co_mo_hinh: bool, phan_loai: bool = False) -> bool:
    """Phơi nhiễm là CON SỐ nhiều giá trị (tuổi, thời gian chờ) thì Bảng 1 trình bày một nhóm, không chia cột theo nó.

    28/12/2026 (diễn tập trọn kế hoạch phân tích trên phiếu giả): luật này chỉ áp cho kết cục thứ bậc, nên mô hình có
    biến đầu tiên là tuổi ra Bảng 1 chia 53 cột, mỗi tuổi một cột vài người — vô nghĩa và lộ ô rất ít người. Nhóm khai
    phân loại, và bảng mô tả theo nhóm không kèm mô hình (theo tháng, theo khoa) thì vẫn chia cột."""
    if cot.nunique() <= 10:
        return False
    return kieu_ket_cuc == "ordinal" or (co_mo_hinh and not phan_loai and pd.api.types.is_numeric_dtype(cot))


def bo_ngoai_bang1(df: pd.DataFrame, cot: list, out_dir: Path) -> tuple:
    """(cột còn lại, {cột bỏ: lý do}) cho Bảng 1 mà đặc tả KHÔNG khai biến (25/12/2026): chỉ giữ đặc điểm lúc vào nghiên
    cứu theo ma trận mục tiêu – biến của đề tài (`ma_tran_muc_tieu_bien.bien_ngoai_bang1`)."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    hang_so = [c for c in cot if c in df.columns and df[c].nunique(dropna=True) <= 1]
    bo = MT.bien_ngoai_bang1(out_dir, cot, hang_so)
    return [c for c in cot if c not in bo], bo


def nhom_phan_bo_bang1(df: pd.DataFrame, out_dir: Path) -> str | None:
    """Biến phân bổ để chia cột Bảng 1 của THỬ NGHIỆM khi phân tích không có nhóm so sánh (thử nghiệm thí điểm ước lượng
    tỷ lệ giữ chân, tuân thủ). CONSORT 2025 mục 25 đòi đặc điểm nền theo TỪNG NHÓM dù mục tiêu không phải so sánh
    (25/12/2026: bài thí điểm in một cột «Toàn bộ», trái với SAP §3 của chính nó). Dữ liệu chỉ còn một nhánh ⇒ None."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    c = MT.bien_phan_bo(out_dir)
    return c if c in df.columns and 2 <= df[c].nunique(dropna=True) <= 6 else None


def _ma_gon(v) -> str:
    """Mã mức dạng chuỗi như từ điển G5: 1.0 ⇒ «1»."""
    return str(int(v)) if isinstance(v, (float, np.floating)) and float(v).is_integer() else str(v)


def bang1_cho_tom_tat(t1: dict) -> dict:
    """Bảng 1 dạng JSON cho G6_analysis_summary.json (15/11/2026, giả lập lần 3): trước đây tóm tắt chỉ mang
    n_per_group ⇒ G7 không có giá trị từng biến để chép, Bảng 1 của bản thảo luôn là ô trống dù G6 đã tính. Khoá nhóm
    là CHUỖI (khoá số numpy làm lệch tra cứu và không ghi được JSON); giá trị từng ô giữ NGUYÊN chuỗi G6 đã định dạng —
    G7 chép nguyên văn, không tính lại."""
    groups = [str(g) for g in t1.get("groups") or []]
    n = {str(k): int(v) for k, v in (t1.get("n_per_group") or {}).items()}
    rows = []
    for r in t1.get("rows") or []:
        p_val = r.get("p")
        try:
            p_val = float(p_val) if p_val is not None and math.isfinite(float(p_val)) else None
        except (TypeError, ValueError):
            p_val = None
        rows.append({"variable": str(r.get("variable")), "type": r.get("type"),
                     "gia_tri": {g: str(r.get(f"grp_{g}", "N/A")) for g in groups},
                     "p": p_val, "test": r.get("test"),
                     **({"trung_vi": dict(r["trung_vi"])} if r.get("trung_vi") else {}),
                     **({"n_thieu": int(r["n_thieu"])} if r.get("n_thieu") is not None else {}),
                     **({"muc_dem": _ma_gon(r["muc_dem"])} if r.get("muc_dem") is not None else {})})
    return {"n_per_group": n, "groups": groups, "rows": rows,
            **({"bien_nhom": str(t1["bien_nhom"])} if t1.get("bien_nhom") else {}),
            **({"cot_tong": str(t1["cot_tong"])} if t1.get("cot_tong") else {}),
            **({"tu_khai": True} if t1.get("tu_khai") else {}),
            **({"bo_ngoai": {str(k): str(v) for k, v in t1["bo_ngoai"].items()}} if t1.get("bo_ngoai") else {})}


def format_table1_text(t1: dict) -> str:
    groups = [str(g) for g in t1["groups"]]
    # SỬA 15/11/2026 (giả lập lần 3): khoá n_per_group là giá trị nhóm GỐC (số) còn `groups` là chuỗi ⇒ tiêu đề luôn
    # «n=-»; cột cố định 22 ký tự ⇒ ô phân loại dài («1: 47(43%); 2: 35(32%); …») dính liền sang cột nhóm kế tiếp.
    n = {str(k): v for k, v in (t1.get("n_per_group") or {}).items()}
    tieu_de_nhom = [f"{'' if t1.get('cot_tong') else 'Nhóm '}{g} (n={n.get(g, '-')})" for g in groups]
    rong = {g: max([len(tieu_de_nhom[i])] + [len(str(r.get("grp_" + g, "N/A"))) for r in t1["rows"]]) + 2
            for i, g in enumerate(groups)}
    header = "BẢNG 1 — ĐẶC ĐIỂM MẪU\n" + "=" * 70
    group_headers = "".join(f"{tieu_de_nhom[i]:<{rong[g]}}" for i, g in enumerate(groups))
    header += f"\n{'Biến số':<30}" + group_headers
    header += f"{'p':>10}  {'Kiểm định'}"
    lines = [header, "-" * 70]
    for row in t1["rows"]:
        var = row["variable"][:28]
        grp_vals = "".join(f"{str(row.get('grp_' + g, 'N/A')):<{rong[g]}}" for g in groups)
        p = p_trong_bang(row["p"]) if row.get("p") is not None else ""
        test = row.get("test", "")
        lines.append(f"{var:<30}{grp_vals}{p:>10}  {test}")
        if row.get("trung_vi"):
            o_tv = "".join(f"{str(row['trung_vi'].get(g, 'N/A')):<{rong[g]}}" for g in groups)
            lines.append(f"{'  trung vị [tứ phân vị]':<30}{o_tv}")
    if t1.get("bo_ngoai"):  # 25/12/2026: bỏ cột nào thì nói tên và lý do, thống kê viên thấy được để khai lại
        lines += ["", "Không đưa vào Bảng 1 (không phải đặc điểm lúc vào nghiên cứu; cần thì khai `vars` ở đặc tả):",
                  *(f"  {c}: {ly_do}" for c, ly_do in t1["bo_ngoai"].items())]
    return "\n".join(lines)


def format_outcome_text(res: dict, outcome_col: str, hypothesis_interp: dict = None) -> str:
    if "error" in res:
        return f"LỖI: {res['error']}"
    if res.get("skipped"):  # F3: phơi nhiễm liên tục/nhiều mức — bỏ so sánh thô có chủ đích
        return (f"BẢNG 2 — KẾT CỤC CHÍNH: {outcome_col}\n  Không so sánh thô hai nhóm: {res['reason']}\n"
                "Cần bác sĩ kiểm chứng.\n")
    g = res.get("groups", ["A", "B"])
    n0 = res.get("group_0", {})
    n1 = res.get("group_1", {})
    lines = [f"BẢNG 2 — KẾT CỤC CHÍNH: {outcome_col}", "=" * 70]
    if res["outcome_type"] == "binary":
        lines.append(f"  Nhóm {g[0]}: {n0.get('events','?')}/{n0.get('n','?')} ({n0.get('pct','?')}%)")
        lines.append(f"  Nhóm {g[1]}: {n1.get('events','?')}/{n1.get('n','?')} ({n1.get('pct','?')}%)")
        if "or_crude" in res:
            ci = res["ci_95"]
            lines.append(f"  OR thô = {res['or_crude']} (95%CI {ci[0]}–{ci[1]})")
        if "risk_diff" in res:
            rd_ci = res["risk_diff_ci_95"]
            lines.append(f"  Risk difference = {res['risk_diff']} (95%CI {rd_ci[0]}–{rd_ci[1]})")
            if res.get("risk_diff_ci_ten"):
                lines.append(f"  Phương pháp KTC của hiệu số nguy cơ: {res['risk_diff_ci_ten']}")
    else:
        lines.append(f"  Nhóm {g[0]}: Mean={n0.get('mean','?')} ± SD={n0.get('sd','?')}")
        lines.append(f"  Nhóm {g[1]}: Mean={n1.get('mean','?')} ± SD={n1.get('sd','?')}")
        # 24/12/2026: phép kiểm tính nhóm đầu trừ nhóm sau, `md_crude` tính ngược lại; bảng cũ chỉ in «MD=4.278» còn tóm
        # tắt ghi −4.278 mà không nói lấy nhóm nào trừ nhóm nào.
        nguoc = ""
        if res.get("md_crude") is not None:
            kc = res.get("md_crude_ci_95")
            lines.append(f"  MD thô (nhóm {g[1]} − nhóm {g[0]}) = {res['md_crude']}"
                         + (f" (95%CI {kc[0]} đến {kc[1]})" if kc else ""))
            nguoc = f"Ước lượng của phép kiểm, chiều ngược lại (nhóm {g[0]} − nhóm {g[1]}): "
        lines.append(f"  {nguoc}{res.get('effect', 'N/A')}")
    if "p_value" in res:
        doc_lap = " — giả định quan sát ĐỘC LẬP" if res.get("cum") else ""
        lines.append(f"  {p_lien_dong(res['p_value'])} ({res.get('test','')}){doc_lap}")
    if res.get("cum"):
        lines.extend(_dong_bang2_cum(res["cum"]))
    if res.get("data_quality_warning"):
        lines.append(f"  ⚠ {res['data_quality_warning']} [CẦN BIOSTATISTICIAN XÁC NHẬN]")
    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 16, phát hiện HIGH):
    # xem interpret_hypothesis_type() — chỉ xuất hiện khi G3 thiết kế NI/
    # equivalence, KHÔNG đổi gì cho đề tài superiority (mặc định, đa số).
    # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 22, phát hiện liên quan
    # tới HIGH #7): điều kiện cũ `hypothesis_interp.get("hypothesis_type")` chỉ
    # đúng cho nhánh đã tính đủ (kết cục nhị phân + có margin) — 2 nhánh dự
    # phòng của interpret_hypothesis_type() (kết cục KHÔNG nhị phân; thiếu
    # margin) chỉ trả về {"note": ...} không có khóa "hypothesis_type", nên
    # cảnh báo "[CẦN THỐNG KÊ VIÊN]"/"[CẦN — thiếu margin]" bị ÂM THẦM rớt
    # mất khỏi file kết quả thật dù đã được TÍNH — bác sĩ không bao giờ thấy.
    if hypothesis_interp and hypothesis_interp.get("note"):
        lines.append("")
        if hypothesis_interp.get("hypothesis_type"):
            lines.append(f"  ── DIỄN GIẢI {hypothesis_interp['hypothesis_type'].upper()} "
                          f"(margin=±{hypothesis_interp['margin']}) ──")
        else:
            lines.append("  ── DIỄN GIẢI GIẢ THUYẾT NON_INFERIORITY/EQUIVALENCE ──")
        lines.append(f"  {hypothesis_interp['note']}")
    lines.append("\n[BÁC SĨ KIỂM TRA: số liệu lấy trực tiếp từ dữ liệu thật]")
    return "\n".join(lines)


def _dong_bang2_cum(cu: dict) -> list:
    """Các dòng Bảng 2 cho ước lượng thô hiệu chỉnh cụm (N7)."""
    dau = f"  ── HIỆU CHỈNH CỤM «{cu.get('cot')}» ({cu.get('so_cum')} cụm) — SE sandwich theo cụm ──"
    if cu.get("error"):
        return ["", dau, f"  {cu['error']} [CẦN THỐNG KÊ VIÊN]"]

    def kc_p(ci, p) -> str:
        return f"(95%CI {ci[0]}–{ci[1]}), {p_lien_dong(p)}" if ci else "(không báo KTC, p)"

    dong = ["", dau, f"  n phân tích = {cu.get('n')}"]
    if cu.get("khong_ktc"):
        dong.append(f"  {cu['khong_ktc']}.")
    if cu.get("loai_thieu_ma_cum"):
        dong.append(f"  Loại {cu['loai_thieu_ma_cum']} hàng thiếu mã cụm.")
    if cu.get("khong_hoi_tu"):
        dong.append(f"  OR theo cụm: {DONG_KHONG_HOI_TU}")
    elif "or_cum" in cu:
        dong.append(f"  OR thô (cụm) = {cu['or_cum']} " + kc_p(cu["ci_95_cum"], cu["p_cum"]))
    if cu.get("ghi_chu"):
        dong.append(f"  {cu['ghi_chu']}")
    if "risk_diff_cum" in cu:
        dong.append(f"  Risk difference (cụm) = {cu['risk_diff_cum']} "
                    + kc_p(cu["risk_diff_ci_95_cum"], cu["p_rd_cum"]))
    if "md_cum" in cu:
        dong.append(f"  MD thô (cụm) = {cu['md_cum']} " + kc_p(cu["md_ci_95_cum"], cu["p_cum"]))
    dong += [f"  ⚠ {c}" for c in cu.get("canh_bao", [])]
    return dong


def _format_clogit_text(mv: dict) -> str:
    """Bảng 4 — hồi quy logistic có điều kiện theo bộ ghép: OR thô có điều kiện + OR hiệu chỉnh."""
    lines = [f"BẢNG 4 — HỒI QUY LOGISTIC CÓ ĐIỀU KIỆN (theo bộ ghép «{mv.get('bo_ghep')}»)", "=" * 70,
             f"  n = {mv.get('n')} ({mv.get('so_bo_ghep')} bộ ghép; {mv.get('so_bo_thong_tin')} bộ mang thông tin, "
             f"{mv.get('n_thong_tin')} quan sát) | ca tối đa mỗi bộ = {mv.get('ca_toi_da_moi_bo')}",
             f"  {mv.get('phuong_phap', '')}"]
    if mv.get("khong_hoi_tu"):
        lines += [f"  {DONG_KHONG_HOI_TU}", f"  {GHI_CHU_KHONG_HOI_TU}"]
        lines += [f"    - {x}" for x in mv.get("ly_do", [])[:6]]
    for nhan, ds in (("OR thô có điều kiện (chỉ phơi nhiễm)", mv.get("crude") or []),
                     ("OR hiệu chỉnh có điều kiện", mv.get("results") or [])):
        lines += [f"\n  {nhan}", f"  {'Biến số':<28} {'OR':>12}  {'95%CI':>20}  {'p':>8}", "  " + "-" * 60]
        for r in ds:
            if r.get("khong_hoi_tu") or "CI_95" not in r:
                lines.append(f"  {r['variable'][:28]:<28} {DONG_KHONG_HOI_TU}")
                continue
            lines.append(f"  {r['variable'][:28]:<28} {r['OR_adj']:>12}  {r['CI_95'][0]}–{r['CI_95'][1]:<10}  "
                         f"{p_trong_bang(r['p']):>8}{' *' if r['p'] < 0.05 else ''}")
    lines += NM.dong_khoi(mv.get(NM.KHOA))
    return "\n".join(lines + ["\n* p < 0.05", "[CẦN BIOSTATISTICIAN XÁC NHẬN]"]) + "\n"


def format_multivariate_text(mv: dict) -> str:
    if "error" in mv:
        return f"HỒI QUY ĐA BIẾN: {mv['error']}\n{mv.get('note','')}"
    if "warning" in mv:
        return f"HỒI QUY ĐA BIẾN: {mv['warning']}\n[CẦN BIOSTATISTICIAN XÁC NHẬN]"
    if mv["model"] == "logistic_dk":
        return _format_clogit_text(mv)
    lines = [f"BẢNG 4 — MÔ HÌNH ĐA BIẾN ({mv['model'].upper()})", "=" * 70]
    metric_label = "AIC" if mv["model"] == "logistic" else "R²"
    metric_value = mv.get("aic", mv.get("r_squared", "?"))
    se = (f"sandwich theo cụm «{mv['cluster']['cot']}» ({mv['cluster']['so_cum']} cụm)" if mv.get("cluster")
          else "thường (không hiệu chỉnh cụm)")
    lines.append(f"  n = {mv['n']} | {metric_label} = {metric_value} | sai số chuẩn: {se}")
    # Vá 2026-09-26 (#10): đọc cờ hội tụ — trước đây trường convergence bị bỏ qua.
    if mv.get("khong_hoi_tu") or mv.get("convergence") is False:
        lines.append(f"  {DONG_KHONG_HOI_TU}")
        lines.append(f"  {GHI_CHU_KHONG_HOI_TU}")
        for ld in mv.get("ly_do", [])[:6]:
            lines.append(f"    - {ld}")
    lines.append(f"\n  {'Biến số':<28} {'OR/β hiệu chỉnh':>18}  {'95%CI':>20}  {'p':>8}")
    lines.append("  " + "-" * 60)
    for r in mv.get("results", []):
        if r.get("khong_hoi_tu") or "CI_95" not in r:
            lines.append(f"  {r['variable'][:28]:<28} {DONG_KHONG_HOI_TU}")
            continue
        est = r.get("OR_adj", r.get("beta", "?"))
        ci = r["CI_95"]
        ci_str = f"{ci[0]}–{ci[1]}"
        p = r["p"]
        star = " *" if p < 0.05 else ""
        lines.append(f"  {r['variable'][:28]:<28} {est:>18}  {ci_str:>20}  {p_trong_bang(p):>8}{star}")
    lines += NM.dong_khoi(mv.get(NM.KHOA))
    lines.append("\n* p < 0.05")
    for cb in mv.get("canh_bao", []):
        lines.append(f"  ⚠ {cb}")
    return "\n".join(lines)


# 16/11/2026 (giả lập trọn vòng — RCT/thuần tập): cùng mô hình Poisson vững nhưng kết cục của thử nghiệm/thuần tập là
# nguy cơ TÍCH LUỸ ⇒ tỷ số là nguy cơ tương đối (RR), không phải «tỷ lệ hiện mắc». Bảng cũ in «PR — tỷ lệ hiện mắc» cho
# mọi thiết kế; người phản biện giả lập phải góp ý gọi đúng RR. Khoá JSON (PR/PR_adj) giữ nguyên — hợp đồng dữ liệu.
THIET_KE_NGUY_CO_TICH_LUY = ("rct", "cohort")


def ten_ty_so_poisson(design_code: str | None) -> str:
    """Tên tỷ số của hồi quy Poisson vững theo thiết kế: «RR» khi kết cục là nguy cơ tích luỹ, «PR» khi là tỷ lệ
    hiện mắc.

    27/12/2026: chỉ bảng chữ của bộ máy gọi đúng tên; bản thảo, chỉ mục và bảng đối chiếu đọc khoá JSON `PR_adj` nên
    bài thử nghiệm và thuần tập in «PR hiệu chỉnh» trong khi phần Phương pháp nói RR. Tên nay ghi vào `ten_ty_so` của
    khối kết quả."""
    return "RR" if design_code in THIET_KE_NGUY_CO_TICH_LUY else "PR"


def dong_ktc_p(r: dict) -> str:
    """«(KTC 95% a–b)  p = …» của một ước lượng; không có KTC ⇒ nói lý do; ước lượng chỉ mô tả ⇒ nói kèm."""
    ci = r.get("CI_95") or [None, None]
    cau = (f"(không báo KTC: {r['khong_ktc']})" if r.get("khong_ktc")
           else f"(KTC 95% {ci[0]}–{ci[1]})  {p_lien_dong(r.get('p'))}")
    return cau + (f"  [chỉ mô tả — {r['chi_mo_ta']}]" if r.get("chi_mo_ta") else "")


def format_poisson_text(pr: dict, design_code: str | None = None) -> str:
    """Bảng PR/RR thô + hiệu chỉnh (Poisson log-link, SE vững HC0)."""
    ty_so = ten_ty_so_poisson(design_code)
    if pr.get("error"):
        return f"POISSON VỮNG ({ty_so}) — LỖI: {pr['error']}\n{pr.get('note', '')}\nCần bác sĩ kiểm chứng.\n"
    tieu_de = (f"tỷ số nguy cơ — nguy cơ tương đối, RR (thiết kế {design_code}: nguy cơ tích luỹ)" if ty_so == "RR"
               else "tỷ số tỷ lệ hiện mắc, PR")
    dong = [f"BẢNG 4 — HỒI QUY POISSON LIÊN KẾT LOG, PHƯƠNG SAI VỮNG HC0 ({tieu_de})",
            f"Zou 2004 (PMID 15033648) · n = {pr['n']} ca đầy đủ dữ liệu · {pr['n_bien_co']} biến cố",
            f"{ty_so} thô và hiệu chỉnh trên CÙNG tập ca. Biến phân loại: <cột>_<mã> so với mã tham chiếu.", ""]
    for nhan, ds, khoa in ((f"{ty_so} THÔ (từng biến)", pr.get("tho") or [], "PR"),
                           (f"{ty_so} HIỆU CHỈNH (mô hình đầy đủ)", pr.get("results") or [], "PR_adj")):
        dong.append(nhan)
        dong += [f"  {r['variable']:30} {r.get(khoa)}  {dong_ktc_p(r)}" for r in ds]
        dong += NM.dong_khoi(pr.get(NM.KHOA if khoa == "PR_adj" else "nhom_phan_loai_tho"))
        dong.append("")
    if pr.get("khong_hoi_tu"):
        dong.append(f"{DONG_KHONG_HOI_TU}: " + "; ".join(pr.get("ly_do", [])[:5]))
    dong.append("Cần bác sĩ kiểm chứng.")
    return "\n".join(dong) + "\n"


def _ca_day_du_cox(surv: dict | None) -> dict:
    """Mô hình Cox ca đầy đủ dạng {"results": …} để đặt cạnh số gán đa trị; mô hình chung nhiều nhóm ⇒ từng nhóm so với
    nhóm nhỏ nhất. Bảng Cox ca đầy đủ chỉ báo biến nhóm nên hiệp biến không có số đối chiếu."""
    c = next((surv[k] for k in ("adjusted", "crude") if isinstance((surv or {}).get(k), dict)), {})
    ten = str((surv or {}).get("group_col"))
    if c.get("cap"):
        chuan = c["cap"][0]["chuan"]
        return {"results": [{"variable": f"{ten}_{x['nhom']}", **x} for x in c["cap"] if x["chuan"] == chuan]}
    return {"results": [{"variable": ten, **c}]} if c else {}


def _dong_cach_gan(mi: dict) -> list:
    """Các dòng của Bảng 5 nói phép gán theo loại biến đã chạy thế nào: phần mềm, cách gán từng biến, số lần phải dùng
    dữ liệu tăng cường, kết quả Python gán lại."""
    lines = [f"  Phép gán: gói mice {mi['gan_bang']['mice']} của R {mi['gan_bang']['r']}"]
    for k, ten in GTL.TEN_CACH.items():
        if cot := [c for c, v in mi["cach_gan_tung_bien"].items() if v == k]:
            lines.append(f"    {ten}: {', '.join(cot)}")
    tang = [f"{c} {n}/{mi['tong_lan_gan']} lần gán" for c, n in mi["tang_cuong"].items() if n]
    if tang:
        lines.append(f"    dùng dữ liệu tăng cường vì có mức hoặc ô quá ít người: {', '.join(tang)}")
    dong = mi["kiem_cheo_gan"]["dong"]
    lech = [d["muc"] for d in dong if d["trang_thai"] != "khop"]
    lines.append(f"    Python gán lại cùng cách: {len(dong) - len(lech)}/{len(dong)} hệ số khớp trong sai số Monte "
                 "Carlo" + (f"; CHƯA KHỚP: {'; '.join(lech)}" if lech else ""))
    return lines


def format_mi_text(mi: dict, mv: dict = None) -> str:
    """mv (kết quả complete-case của multivariate_model(), nếu có) được đặt cạnh
    MI để bác sĩ thấy trực tiếp mức chênh — đúng mục đích sensitivity analysis
    (không chỉ chạy MI rồi báo số, mà cho thấy MI đổi kết luận đến đâu)."""
    if mi.get("skipped"):
        return f"MULTIPLE IMPUTATION: {mi['reason']}"
    if "error" in mi:
        return f"MULTIPLE IMPUTATION: {mi['error']}\n{mi.get('note', '')}"
    lines = [f"BẢNG 5 — MULTIPLE IMPUTATION ({mi['model'].upper()}, m={mi['n_imputations']})", "=" * 70]
    lines.append(f"  Complete-case: n = {mi['n_complete_case']}/{mi['n_total']} "
                 f"({mi['n_missing_rows']} hàng thiếu, {mi['pct_missing_rows']}%)")
    if mi.get("cluster"):
        lines.append(f"  Sai số chuẩn: sandwich theo cụm «{mi['cluster']['cot']}» ({mi['cluster']['so_cum']} cụm) "
                     "trong từng lần fit, gộp theo luật Rubin")
        if mi.get("loai_thieu_ma_cum"):
            lines.append(f"  Loại {mi['loai_thieu_ma_cum']} hàng thiếu mã cụm trước khi impute.")
    lines += [f"  ⚠ {c}" for c in mi.get("canh_bao", [])]
    if mi.get("n_imputations_theo_thieu"):
        lines.append(f"  Số bộ gán m = {mi['n_imputations']}: lấy số lớn hơn giữa {mi['n_imputations_khai']} (SAP "
                     f"khai) và % người thiếu ít nhất một biến của mô hình ({mi['pct_missing_rows']}%, làm tròn lên)")
    if mi.get("cach_gan"):
        lines += _dong_cach_gan(mi)
    if mi.get("dich_mnar"):
        dm = mi["dich_mnar"]
        lines.append(f"  Độ nhạy thiếu không ngẫu nhiên: cộng {dm['luong']:g} vào {dm['so_o_dich']} ô đã gán của "
                     f"«{dm['cot']}»" + (f" (không nhỏ hơn {dm['toi_thieu']:g})" if dm.get("toi_thieu") is not None
                                          else ""))
    if mi.get("mo_hinh_gan"):
        lines.append(f"  Số biến cố: {mi['n_events']}; {mi['mo_hinh_gan']}; trùng thời điểm theo "
                     f"{mi['trung_thoi_diem'].capitalize()}")
    if mi.get("loai_thieu_thoi_gian"):
        lines.append(f"  Loại {mi['loai_thieu_thoi_gian']} hàng thiếu thời gian theo dõi hoặc biến cố trước khi gán.")
    if mi.get("epv_warning"):
        lines.append(f"  ⚠ {mi['epv_warning']} [CẦN BIOSTATISTICIAN XÁC NHẬN]")
    if mi.get("bien_phu_tro"):
        lines.append(f"  Biến phụ trợ của mô hình gán (không vào mô hình phân tích): {', '.join(mi['bien_phu_tro'])}")
    if mi.get("bien_phu_tro_bo"):
        lines.append(f"  Biến phụ trợ không mang thông tin (một giá trị hoặc trống), không dùng: "
                     f"{', '.join(mi['bien_phu_tro_bo'])}")
    gn = mi.get("gan_theo_nhanh") or {}
    for v, tt in (gn.get("bien") or {}).items():
        ma = ", ".join(f"mã {k}: {n}" for k, n in sorted(tt.get("ma_da_gan", {}).items()))
        lines.append(f"  Gán theo nhánh «{v}»: gán cột nguồn {', '.join(tt.get('nguon', []))} trong đúng nhóm con "
                     f"thoả nhánh rồi tính lại từ công thức ({tt.get('so_o_gan', 0)} ô × m bộ — {ma})")
    for c, bt in (gn.get("nhanh") or {}).items():
        lines.append(f"    nhánh «{c}»: {bt} — {gn.get('so_hang_ngoai_nhanh', {}).get(c, 0)} hàng ngoài nhóm con "
                     "không gán")
    for c, x in (mi.get("nhanh_mat_theo_doi") or {}).items():
        lines.append(f"  «{c}» không đo được ở {x['so_hang']} người ngoài nhánh {x['nhanh']} (mất theo dõi): kết cục "
                     "của họ là giá trị thiếu và được gán, không phải «không áp dụng»")
    if mi.get("khong_hoi_tu"):
        lines.append(f"  {DONG_KHONG_HOI_TU}")
        lines.append(f"  {GHI_CHU_KHONG_HOI_TU}")
        for ld in mi.get("ly_do", [])[:6]:
            lines.append(f"    - {ld}")
    # 16/11/2026 (giả lập biến thể «dữ liệu thiếu»): MI Poisson ghi PR_adj — bản cũ chỉ đọc OR_adj/beta ⇒ cột ước
    # lượng in «?» (cả cột complete-case), tiêu đề ghi «OR/β» cho mô hình PR; người diễn giải không chép được số.
    poisson_mi = any("PR_adj" in r for r in mi.get("results", []))
    cox_mi = mi["model"] == "cox_mi"
    ty_so = mi.get("ten_ty_so") or "PR"
    nhan_uoc = f"{ty_so} (MI)" if poisson_mi else "HR (MI)" if cox_mi else "OR/β (MI)"
    lines.append(f"\n  {'Biến số':<22} {nhan_uoc:>14}  {'95%CI (MI)':>18}  {'p':>7}   {'so complete-case'}")
    lines.append("  " + "-" * 90)
    mv_lookup = {r["variable"]: r for r in (mv.get("results", []) if mv else [])}
    for r in mi.get("results", []):
        cc = mv_lookup.get(r["variable"])
        cc_str = ""
        if cc and (cc.get("khong_hoi_tu") or "CI_95" not in cc):
            cc_str = "complete-case: " + DONG_KHONG_HOI_TU
        elif cc and cc.get("khong_ktc"):
            cc_str = f"{cc.get('PR_adj')} (không báo KTC)"
        elif cc:
            cc_est = cc.get("PR_adj", cc.get("OR_adj", cc.get("HR", cc.get("beta", "?"))))
            cc_str = f"{cc_est} ({cc['CI_95'][0]}–{cc['CI_95'][1]}, {p_lien_dong(cc['p'])})"
        if r.get("khong_hoi_tu") or "CI_95" not in r:
            lines.append(f"  {r['variable'][:20]:<22} {DONG_KHONG_HOI_TU}   {cc_str}")
            continue
        est = r.get("PR_adj", r.get("OR_adj", r.get("HR", r.get("beta", "?"))))
        if r.get("khong_ktc"):
            lines.append(f"  {r['variable'][:20]:<22} {est:>14}  không báo KTC   {cc_str}")
            continue
        ci = r["CI_95"]
        p = r["p"]
        star = "*" if p < 0.05 else " "
        lines.append(f"  {r['variable'][:20]:<22} {est:>14}  {ci[0]}–{ci[1]:<10}  {p_trong_bang(p):>7}{star}  {cc_str}"
                     + ("  [chỉ mô tả]" if r.get("chi_mo_ta") else ""))
    if mi.get("khong_ktc"):
        lines.append(f"  Không báo khoảng tin cậy: {mi['khong_ktc']}")
    lines += NM.dong_khoi(mi.get(NM.KHOA))
    if len(mi.get("cap") or []) > 1:
        lines.append("\n  HR TỪNG CẶP NHÓM (mô hình hiệu chỉnh, cùng các bộ gán)")
        lines += [f"  nhóm {c['nhom']} so với nhóm {c['chuan']}: {c['HR']}  {dong_ktc_p(c)}" for c in mi["cap"]]
    if mi.get("tho"):
        do = "HR" if cox_mi else "PR"
        lines.append(f"\n  {'HR' if cox_mi else ty_so} THÔ (từng biến, cùng các bộ gán)")
        lines += [f"  {r['variable']:30} {r.get(do)}  {dong_ktc_p(r)}" for r in mi["tho"]]
    lines.append("\n* p < 0.05 (MI). So sánh với complete-case để đánh giá độ nhạy với giả định thiếu dữ liệu.")
    gan = mi.get("phuong_phap_gan") or "PMM"
    lines.append("Phương pháp: " + (f"gán đa trị tự lập ({gan}) — {mi['phuong_phap_gop']}"
                                     if mi.get("bo_may") == "tu_lap"
                                     else (f"gán đa trị ghép cặp ({gan}; biến dự báo của mô hình gán: "
                                           f"{', '.join(mi.get('bien_mo_hinh_gan') or [])}; hồi quy logistic có điều "
                                           f"kiện theo bộ ghép «{mi.get('bo_ghep')}» trong từng bộ) — "
                                           f"{mi.get('phuong_phap_gop')}")
                                     if mi.get("bo_may") == "ghep_cap"
                                     else "statsmodels MICEData/MICE, gộp theo luật Rubin"))
    return "\n".join(lines)


def cox_khong_co_so(c: dict) -> bool:
    """Mô hình Cox không có con số dùng được: gắn cờ không hội tụ, hoặc thiếu cả HR đơn lẫn HR từng cặp (`cap`)."""
    return bool(c.get("khong_hoi_tu") or ("HR" not in c and not c.get("cap")))


def dong_cox(c: dict) -> str:
    """Số của MỘT mô hình Cox: HR đơn, hoặc từng cặp nhóm của mô hình chung (23/12/2026)."""
    if not c.get("cap"):
        return (f"HR = {c['HR']} (95%CI {c['CI_95'][0]}–{c['CI_95'][1]}), {p_lien_dong(c['p'])}, "
                f"C-index = {c['concordance']}")
    w = c["wald_chung"]
    return (f"mọi nhóm cùng nguy cơ — Wald χ² = {w['chi2']} ({w['bac_tu_do']} bậc tự do), {p_lien_dong(w['p'])}, "
            f"C-index = {c['concordance']}" + "".join(
                f"\n    Nhóm {x['nhom']} so với nhóm {x['chuan']}: HR = {x['HR']} "
                f"(95%CI {x['CI_95'][0]}–{x['CI_95'][1]}), "
                f"{p_lien_dong(x['p'])}" for x in c["cap"]))


def format_survival_text(res: dict, km: dict = None, hypothesis_interp: dict = None) -> str:
    if "error" in res:
        return f"PHÂN TÍCH SỐNG CÒN: {res['error']}\n{res.get('note', '')}"
    lines = [f"BẢNG 3 — PHÂN TÍCH SỐNG CÒN (Cox PH) — {res.get('group_col', '')}", "=" * 70]
    lines.append(f"  n = {res.get('n', '?')} | Biến cố = {res.get('n_events', '?')}")
    lines.append("  Cách tính: " + (f"{res['cach_tinh']} (SAP định trước)" if res.get("cach_tinh") else
                                    "Cox, trùng thời điểm theo Efron (mặc định của bộ máy)"))
    if isinstance(res.get("cum"), dict) and res["cum"].get("cot"):
        k = res["cum"]
        lines.append(f"  Cụm «{k['cot']}»: {k['so_cum']} cụm, cỡ {k['co_nho_nhat']}–{k['co_lon_nhat']} người")
    if res.get("canh_bao_cum"):
        lines.append(f"  ⚠ {res['canh_bao_cum'][:1].upper()}{res['canh_bao_cum'][1:]} [CẦN BIOSTATISTICIAN XÁC NHẬN]")
    if res.get("pham_vi_gan_da_tri"):
        lines.append(f"  Dữ liệu thiếu: {res['pham_vi_gan_da_tri']}")
    if res.get("epv_warning"):
        lines.append(f"  ⚠ {res['epv_warning']} [CẦN BIOSTATISTICIAN XÁC NHẬN]")
    if "crude_error" in res:
        lines.append(f"  Mô hình thô: LỖI — {res['crude_error']}")
    elif "crude" in res and cox_khong_co_so(res["crude"]):
        lines.append(f"  Thô: {DONG_KHONG_HOI_TU}")
        lines.append(f"    {GHI_CHU_KHONG_HOI_TU}")
        for ld in res["crude"].get("ly_do", [])[:6]:
            lines.append(f"    - {ld}")
    elif "crude" in res:
        lines.append(f"  Thô: {dong_cox(res['crude'])}")
    if "adjusted_error" in res:
        lines.append(f"  Mô hình hiệu chỉnh: LỖI — {res['adjusted_error']}")
    elif "adjusted" in res and cox_khong_co_so(res["adjusted"]):
        covs = ", ".join(res.get("adjusted_covariates", [])[:4])
        lines.append(f"  Hiệu chỉnh ({covs}): {DONG_KHONG_HOI_TU}")
        lines.append(f"    {GHI_CHU_KHONG_HOI_TU}")
        for ld in res["adjusted"].get("ly_do", [])[:6]:
            lines.append(f"    - {ld}")
    elif "adjusted" in res:
        covs = ", ".join(res.get("adjusted_covariates", [])[:4])
        lines.append(f"  Hiệu chỉnh ({covs}): {dong_cox(res['adjusted'])}")
    if km and km.get("theo_doi"):
        td = km["theo_doi"]
        lines.append(f"\n  THỜI GIAN THEO DÕI (đơn vị của {td['cot']}): tổng {td['tong']}; trung vị {td['trung_vi']}; "
                     f"khoảng {td['khoang'][0]} đến {td['khoang'][1]}")
        lines += [f"    Nhóm {g}: tổng {x['tong']}; trung vị {x['trung_vi']}"
                  for g, x in (td.get("nhom") or {}).items()]
    if km and km.get("bo_qua"):
        lines.append(f"\n  KAPLAN-MEIER: {km['bo_qua']}")
    elif km and not km.get("error"):
        lines.append("\n  KAPLAN-MEIER:")
        for g, info in km.get("groups", {}).items():
            med = info.get("median_survival")
            med_str = f"{med}" if med is not None else "chưa đạt (> 50% còn sống)"
            lines.append(f"    Nhóm {g}: n={info['n']}, biến cố={info['n_events']}, "
                          f"trung vị sống còn={med_str}")
        nc = km.get("nguy_co_tich_luy") or {}
        if nc:
            lines.append(f"    Nguy cơ tích luỹ tới mốc {nc['moc']} ({nc['quy_tac']}); {nc['phuong_phap']}:")
            for g, x in nc["groups"].items():
                ci = f" (KTC95% {x['CI_95'][0]}–{x['CI_95'][1]})" if x.get("CI_95") else ""
                lines.append(f"      Nhóm {g}: {x['nguy_co']}{ci}; còn theo dõi {x['n_con_theo_doi']}; tổng thời gian "
                             f"theo dõi {x['tong_thoi_gian']}")
            if nc.get("hieu"):
                h = nc["hieu"]
                lines.append(f"      Hiệu số nguy cơ: {h['uoc_luong']} (KTC95% {h['CI_95'][0]} đến {h['CI_95'][1]})")
        if "logrank_p" in km:
            lines.append(f"    Log-rank: {p_lien_dong(km['logrank_p'])}")
        elif km.get("logrank_khong_tinh"):
            lines.append(f"    Log-rank: {km['logrank_khong_tinh']}")
        if km.get("plot_path"):
            lines.append(f"    Đường cong: {km['plot_path']}")
        for w in km.get("warnings", []):
            lines.append(f"    ⚠ {w} [CẦN BIOSTATISTICIAN XÁC NHẬN]")
    if isinstance(res.get("xu_ly_ph"), dict):  # 07/12/2026 — cách xử lý vi phạm PH SAP §5 định trước
        import cox_vi_pham_ph as CPH  # noqa: PLC0415

        lines.append("")
        lines += ["  " + x for x in CPH.format_text(res["xu_ly_ph"])]
    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 22, phát hiện HIGH):
    # xem chú thích ở điểm gọi (main()) — nhánh sống còn trước đây không hề
    # diễn giải hypothesis_type/margin dù đã đọc từ G3 checkpoint.
    if hypothesis_interp and hypothesis_interp.get("note"):
        lines.append("")
        lines.append("  ── DIỄN GIẢI GIẢ THUYẾT NON_INFERIORITY/EQUIVALENCE ──")
        lines.append(f"  {hypothesis_interp['note']}")
    lines.append("\n[BÁC SĨ KIỂM TRA: số liệu lấy trực tiếp từ dữ liệu thật]")
    return "\n".join(lines)


def _r_theo_loai_bien(khung: str, mi: dict | None) -> tuple:
    """(dòng R đổi cột gán bằng hồi quy logistic hoặc đa danh thành factor trong `khung`, tham số cách gán của `mice()`)
    cho script tái lặp. Lượt G6 không gán theo loại biến ⇒ mọi biến "pmm" như trước. 29/12/2026: script này dùng hàm gán
    dựng sẵn của mice (logreg, polyreg), khác phép gán tham số bootstrap của lượt chính nên số chỉ gần bằng Bảng 5."""
    cach = (mi or {}).get("cach_gan_tung_bien")
    if not cach:
        return "", 'method = "pmm"'
    cot = [f'"{c}"' for c, v in cach.items() if v != GTL.SO_KHOP]
    doi = (f"for (v in intersect(c({', '.join(cot)}), names({khung}))) {khung}[[v]] <- factor({khung}[[v]])\n"
           if cot else "")
    script = mi["gan_bang"].get("script", "script gán của G6")
    return ("# Gán theo loại biến bằng hàm dựng sẵn của mice: số đo pmm, hai mức logreg, định danh từ ba mức polyreg.\n"
            f"# Lượt chính chạy {script} (tham số bootstrap), nên số ở đây chỉ gần bằng Bảng 5.\n{doi}",
            'defaultMethod = c("pmm", "logreg", "polyreg", "polr")')


def _generate_r_script_survival(study: str, gate: str, time_col: str, event_col: str,
                                 group_col: str, covariates: list, trung_thoi_diem: str = "efron",
                                 cox_nhieu_nhanh: str | None = None, phan_loai: list | None = None,
                                 gan_da_tri: dict | None = None, cot_cum: str | None = None,
                                 cap_nguoi: bool = False, cum_rieng: bool = False, hat_giong: int = 42) -> str:
    """Script R tái lặp cho thiết kế sống còn (coxph, package `survival`) — KHÔNG
    comment sẵn như bản Cox trong run_g6_auto.py's template (nơi Cox bị # vì chờ
    dữ liệu thật/G4 SAP locked); script NÀY mô tả một phân tích ĐÃ CHẠY THẬT trên
    dataset đã khóa (qua _require_locked_analysis_dataset ở main()), nên chạy được
    ngay để đối chiếu độc lập."""
    pl = set(phan_loai or [])
    chung = bool(cox_nhieu_nhanh or group_col in pl)
    nhom = f"factor({group_col})" if chung else group_col
    hiep_bien = [f"factor({c})" if c in pl else c for c in covariates]
    formula = " + ".join([nhom] + hiep_bien)
    # 23/12/2026: script tái lặp PHẢI khai cùng cách xử lý trùng thời điểm với lượt G6 (R mặc định Efron)
    ties = f', ties = "{trung_thoi_diem}"' if trung_thoi_diem != "efron" else ""
    # 24/12/2026: phương sai sandwich Lin–Wei theo cụm (hoặc cấp người bệnh khi quy tắc ít cụm của SAP chuyển về đó)
    ties += ", cluster = cum_pt" if cot_cum else ", robust = TRUE" if cap_nguoi else ""
    khoi_cum = (f"# 1b. Mã cụm của phương sai theo cụm\ndata$cum_pt <- as.character(data${cot_cum})\n"
                + ("data$cum_pt[is.na(data$cum_pt)] <- paste0(\"thieu_\", which(is.na(data$cum_pt)))  # SAP: mỗi người "
                   "thiếu mã là một cụm\n" if cum_rieng else
                   "data <- data[!is.na(data$cum_pt), ]  # người thiếu mã cụm không vào phân tích\n")
                + "data$cum_pt <- as.integer(factor(data$cum_pt))\n\n"
                if cot_cum else "")
    cap = ("# HR từng cặp nhóm: đổi mức chuẩn rồi khớp lại CÙNG mô hình chung\n"
           f"for (m in levels(factor(data${group_col}))) {{\n"
           f"  data$nhom_chuan <- relevel(factor(data${group_col}), ref = m)\n"
           f"  fit_m <- coxph(Surv({time_col}, {event_col}) ~ {' + '.join(['nhom_chuan'] + hiep_bien)}, "
           f"data = data{ties})\n"
           "  cat(\"Mức chuẩn:\", m, \"\\n\"); print(exp(cbind(HR = coef(fit_m), confint(fit_m))))\n"
           "}\n\n" if chung else "")
    khoi_mi = ""
    if (gan_da_tri or {}).get("results"):  # 24/12/2026: lượt G6 đã gán đa trị cho mô hình Cox ⇒ script tái lặp phải có
        cot = ", ".join(f'"{c}"' for c in dict.fromkeys(
            [event_col, group_col, *covariates, *(gan_da_tri.get("bien_phu_tro") or []),
             *(["cum_pt"] if cot_cum else [])]))
        doi_kieu, cach_mice = _r_theo_loai_bien("d_mi", gan_da_tri)
        khoi_mi = (
            "# 4b. Gán đa trị rồi Cox trên từng bộ, gộp theo luật Rubin. Mô hình gán gồm chỉ báo biến cố và nguy cơ\n"
            "# tích luỹ Nelson-Aalen của từng người (White & Royston 2009, PMID 19452569), không phải thời gian thô.\n"
            "library(mice)\n"
            f"vars_mi <- c({cot})\n"
            f"d_mi <- data[!is.na(data${time_col}) & !is.na(data${event_col}), c(vars_mi, \"{time_col}\")]\n"
            f"na_mi <- survfit(Surv({time_col}, {event_col}) ~ 1, data = d_mi)\n"
            f"d_mi$nguy_co_tich_luy <- na_mi$cumhaz[findInterval(d_mi${time_col} * (1 + 1e-9), na_mi$time)]\n"
            + doi_kieu +
            "pred_mi <- make.predictorMatrix(d_mi)\n"
            f"pred_mi[, \"{time_col}\"] <- 0\n"
            + ("pred_mi[, \"cum_pt\"] <- 0  # mã cụm không phải biến dự báo\n" if cot_cum else "") +
            f"imp_mi <- mice(d_mi, m = {int(gan_da_tri['n_imputations'])}, {cach_mice}, "
            f"predictorMatrix = pred_mi, seed = {int(hat_giong)}, printFlag = FALSE)\n"
            f"fit_mi <- with(imp_mi, coxph(Surv({time_col}, {event_col}) ~ {formula}{ties}))\n"
            "print(summary(pool(fit_mi), conf.int = TRUE, exponentiate = TRUE))\n\n")
    run_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    return (
        f"# ══════════════════════════════════════════════\n"
        f"# Script R tái lặp (sống còn) — {study} | {gate}\n"
        f"# Tạo tự động bởi run_stats_analysis.py\n"
        f"# Ngày: {run_date}\n"
        f"# ══════════════════════════════════════════════\n"
        f"set.seed({int(hat_giong)})  # CỐ ĐỊNH SEED (hạt giống của lượt G6)\n\n"
        "library(survival); library(survminer); library(tableone); library(dplyr)\n\n"
        "# 1. Đọc dữ liệu (thay đường dẫn)\n"
        'data <- read.csv("data.csv")  # hoặc read.xlsx\n\n'
        + khoi_cum +
        "# 2. Bảng 1\n"
        f'vars_all <- setdiff(names(data), c("{group_col}", "{event_col}", "{time_col}"))\n'
        '# Bỏ cột MÃ và biến HẰNG (vd giới sau lọc nhóm con): CreateTableOne treo với mã nhiều mức (16/11/2026)\n'
        'vars_all <- setdiff(vars_all, c("record_id", "study_id", "ma_nguoi_tham_gia", "participant_id",'
        ' "transcript_id", "cum_pt"))\n'
        'vars_all <- vars_all[vapply(data[vars_all], function(x) length(unique(stats::na.omit(x))) > 1,'
        ' logical(1))]\n'
        f'tab1 <- CreateTableOne(vars = vars_all, strata = "{group_col}", data = data)\n'
        "print(tab1, showAllLevels = TRUE, smd = TRUE, test = FALSE)  # bảng mô tả, không kiểm định\n\n"
        + (f'# 3. Kaplan-Meier, khoảng tin cậy theo cụm. Log-rank coi mọi người độc lập nên không tính\n'
           f'fit_km <- survfit(Surv({time_col}, {event_col}) ~ {group_col}, data = data, cluster = cum_pt)\n'
           'ggsurvplot(fit_km, data = data, pval = FALSE, conf.int = TRUE, risk.table = TRUE)\n\n' if cot_cum else
           f'# 3. Kaplan-Meier + log-rank\n'
           f'fit_km <- survfit(Surv({time_col}, {event_col}) ~ {group_col}, data = data)\n'
           f'survdiff(Surv({time_col}, {event_col}) ~ {group_col}, data = data)  # log-rank p\n'
           'ggsurvplot(fit_km, data = data, pval = TRUE, conf.int = TRUE, risk.table = TRUE)\n\n') +
        f"# 4. Cox proportional-hazards\n"
        f"model_crude <- coxph(Surv({time_col}, {event_col}) ~ {nhom}, data = data{ties})\n"
        f"model_adj   <- coxph(Surv({time_col}, {event_col}) ~ {formula}, data = data{ties})\n\n"
        "# HR + 95%CI (không chỉ p-value)\n"
        "exp(cbind(HR = coef(model_adj), confint(model_adj)))\n\n"
        + cap + khoi_mi +
        "# 5. Kiểm tra giả định proportional-hazards (Schoenfeld residuals)\n"
        "cox.zph(model_adj)\n\n"
        "# 6. Ghi session info (tái lặp)\n"
        'sink("session_info.txt"); sessionInfo(); sink()\n'
    )


def _r_khoi_mi(outcome_col: str, bien: list, family: str, cluster_col: str | None, phan_loai=(),
               mi: dict | None = None, hat_giong: int = 42) -> str:
    """Khối R «3d» tái lặp Bảng 5 (MI) của Python — thêm 29/09/2026.

    Trước đây script R không có MI nên Bảng 5 không tái lặp độc lập được. Chỉ chạy khi các biến phân tích CÓ thiếu
    (giống Python). Không cụm ⇒ `mice::pool()` chuẩn. Có cụm ⇒ gộp Rubin THỦ CÔNG trên `vcovCL` từng bộ dữ liệu
    (pool() của mice chỉ dùng vcov mô hình) rồi suy luận t(G−1) — đúng quy ước `_suy_luan_t_cum` của Python (N11);
    cột cụm không vào mô hình impute, hàng thiếu mã cụm bị loại trước. `mi`: kết quả gán của lượt G6 — gán theo loại
    biến thì khối này cũng gán theo loại biến, đúng số bộ đã chạy.
    """
    cot = ", ".join(f'"{c}"' for c in [outcome_col] + bien)
    cong_thuc = f"{outcome_col} ~ {' + '.join(f'factor({c})' if c in phan_loai else c for c in bien)}"
    doi_kieu, cach_mice = _r_theo_loai_bien("d_mi", mi)
    theo_loai = bool(doi_kieu)
    m = int(mi["n_imputations"]) if theo_loai else 20
    dau = (
        f"# 3d. Bảng 5 — Multiple imputation (mice m={m}, {'theo loại biến' if theo_loai else 'pmm'}), chỉ khi biến "
        "phân tích có thiếu\n"
        "library(mice)\n"
        f"vars_mi <- c({cot})\n"
    )
    if not cluster_col:
        khung = "d_mi" if theo_loai else "data[, vars_mi]"
        return dau + (
            "if (anyNA(data[, vars_mi])) {\n"
            + (f"  d_mi <- data[, vars_mi]\n{_thut(doi_kieu)}" if theo_loai else "") +
            f"  imp <- mice({khung}, m = {m}, {cach_mice}, seed = {int(hat_giong)}, printFlag = FALSE)\n"
            f"  fit_mi <- with(imp, glm({cong_thuc}, family = {family}))\n"
            "  print(summary(pool(fit_mi), conf.int = TRUE))\n"
            "}\n\n"
        )
    return dau + (
        f"d_mi <- data[!is.na(data${cluster_col}), c(vars_mi, \"{cluster_col}\")]\n"
        "if (anyNA(d_mi[, vars_mi])) {\n"
        f"  d_mi${cluster_col} <- as.factor(d_mi${cluster_col})\n"
        + _thut(doi_kieu) +
        "  pred <- make.predictorMatrix(d_mi)\n"
        f"  pred[, \"{cluster_col}\"] <- 0  # mã cụm không phải biến dự báo\n"
        f"  imp <- mice(d_mi, m = {m}, {cach_mice}, predictorMatrix = pred, seed = {int(hat_giong)}, "
        "printFlag = FALSE)\n"
        "  fits <- lapply(seq_len(imp$m), function(i) {\n"
        "    d_i <- complete(imp, i)\n"
        f"    m_i <- glm({cong_thuc}, data = d_i, family = {family})\n"
        f"    list(b = coef(m_i), v = vcovCL(m_i, cluster = ~ {cluster_col}))\n"
        "  })\n"
        "  B_mat <- do.call(rbind, lapply(fits, `[[`, \"b\"))\n"
        "  q_bar <- colMeans(B_mat)\n"
        "  u_bar <- Reduce(`+`, lapply(fits, `[[`, \"v\")) / imp$m\n"
        "  t_tot <- u_bar + (1 + 1 / imp$m) * cov(B_mat)  # luật Rubin\n"
        "  se_mi <- sqrt(diag(t_tot))\n"
        f"  df_mi <- length(unique(d_mi${cluster_col})) - 1  # t(G−1) như Python\n"
        "  q_t <- qt(0.975, df_mi)\n"
        "  bang5 <- cbind(est = q_bar, lo = q_bar - q_t * se_mi, hi = q_bar + q_t * se_mi,\n"
        "                 p = 2 * pt(abs(q_bar / se_mi), df_mi, lower.tail = FALSE))\n"
        + ("  bang5[, 1:3] <- exp(bang5[, 1:3])  # OR\n" if family == "binomial" else "")
        + "  print(bang5)\n"
        "}\n\n"
    )


def _thut(khoi: str) -> str:
    return "".join(f"  {d}\n" for d in khoi.splitlines())


def generate_r_script(study: str, gate: str, outcome_col: str, group_col: str,
                       covariates: list, outcome_type: str, cluster_col: str | None = None,
                       phan_loai: list | None = None, mi: dict | None = None, hat_giong: int = 42) -> str:
    """Script R tái lặp kết quả (để audit/tái lặp độc lập). Có cụm ⇒ thêm KTC sandwich theo cụm (vcovCL).
    F2: hiệp biến phân loại ⇒ factor(); poisson_pr ⇒ glm Poisson log + KTC sandwich HC0 (PR)."""
    pl = set(phan_loai or [])
    nhom = f"factor({group_col})" if group_col in pl else group_col  # 23/12/2026: nhóm khai phân loại
    formula = " + ".join([nhom] + [f"factor({c})" if c in pl else c for c in covariates])
    if outcome_type == "poisson_pr":
        if cluster_col:
            vc_dong = (f"vc <- vcovCL(model_adj, cluster = ~ {cluster_col}, type = 'HC1')  # = cov_type='cluster'\n"
                       f"df_cum <- length(unique(na.omit(data${cluster_col}))) - 1  # t(G−1), như Python (N11)\n"
                       "print(coeftest(model_adj, vcov. = vc, df = df_cum))\n"
                       "print(exp(cbind(PR = coef(model_adj), coefci(model_adj, vcov. = vc, df = df_cum))))\n")
        else:
            vc_dong = ("vc <- vcovHC(model_adj, type = 'HC0')\n"
                       "print(coeftest(model_adj, vcov. = vc))\n"
                       "print(exp(cbind(PR = coef(model_adj), coefci(model_adj, vcov. = vc))))\n")
        return (f"# Script R tái lặp G6 — {study} ({gate}) — Poisson log-link, SE vững "
                f"{'theo cụm' if cluster_col else 'HC0'} (Zou 2004).\n"
                "# Cần bác sĩ kiểm chứng.\n"
                "library(sandwich); library(lmtest)\n"
                "data <- read.csv('<CSV đã khoá>', check.names = FALSE)\n"
                f"model_adj <- glm({outcome_col} ~ {formula}, family = poisson(link = 'log'), data = data)\n"
                + vc_dong)
    family = "binomial" if outcome_type == "binary" else "gaussian"
    # Pre-compute conditionals to avoid backslash-in-f-string (Python < 3.12)
    model_comment = "# Logistic regression" if family == "binomial" else "# Linear regression"
    coef_code = ("exp(cbind(OR = coef(model_adj), confint(model_adj)))"
                 if family == "binomial"
                 else "cbind(beta = coef(model_adj), confint(model_adj))")
    hosmer_block = (
        "# Hosmer-Lemeshow (logistic)\n"
        # 16/11/2026: gói tuỳ chọn — thiếu thì báo cách cài, KHÔNG dừng cả kịch bản tái lặp (máy bác sĩ chưa cài)
        'if (requireNamespace("ResourceSelection", quietly = TRUE)) {\n'
        f"  print(ResourceSelection::hoslem.test(data${outcome_col}, fitted(model_adj)))\n"
        "} else message(\"Chưa cài gói ResourceSelection (Hosmer-Lemeshow): install.packages('ResourceSelection')\")"
        if family == "binomial" else ""
    )
    if cluster_col:
        dao = "exp(ci_cum)" if family == "binomial" else "ci_cum"
        cluster_block = (
            f"# 3b. KTC hiệu chỉnh cụm «{cluster_col}» (sandwich) — khớp Bảng 4 của Python\n"
            "library(sandwich); library(lmtest)\n"
            "# Suy luận theo t với G−1 bậc tự do (G = số cụm) — cùng quy ước Python (N11)\n"
            f"df_cum <- length(unique(na.omit(data${cluster_col}))) - 1\n"
            f"vc_cum <- vcovCL(model_adj, cluster = ~ {cluster_col})\n"
            "print(coeftest(model_adj, vcov. = vc_cum, df = df_cum))\n"
            "ci_cum <- coefci(model_adj, vcov. = vc_cum, df = df_cum)\n"
            f"print({dao})\n"
            f"# 3c. Bảng 2 (ước lượng thô) theo cụm — khớp khoá `cum` của Python\n"
            f"vc_tho <- vcovCL(model_crude, cluster = ~ {cluster_col})\n"
            "print(coeftest(model_crude, vcov. = vc_tho, df = df_cum))\n"
            "ci_tho <- coefci(model_crude, vcov. = vc_tho, df = df_cum)\n"
            f"print({dao.replace('ci_cum', 'ci_tho')})\n"
            + (
                "# RD thô theo cụm: mô hình xác suất tuyến tính (biến cố = giá trị lớn nhất, như Python)\n"
                f"data$y_bc <- as.numeric(data${outcome_col} == max(data${outcome_col}, na.rm = TRUE))\n"
                f"model_rd <- lm(y_bc ~ {nhom}, data = data)\n"
                f"print(coefci(model_rd, vcov. = vcovCL(model_rd, cluster = ~ {cluster_col}), df = df_cum))\n"
                if family == "binomial" else ""
            )
            + "\n"
        )
    else:
        cluster_block = ""
    mi_block = _r_khoi_mi(outcome_col, [group_col] + covariates, family, cluster_col, pl, mi, hat_giong)
    run_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    return (
        f"# ══════════════════════════════════════════════\n"
        f"# Script R tái lặp — {study} | {gate}\n"
        f"# Tạo tự động bởi run_stats_analysis.py\n"
        f"# Ngày: {run_date}\n"
        f"# ══════════════════════════════════════════════\n"
        f"set.seed({int(hat_giong)})  # CỐ ĐỊNH SEED (hạt giống của lượt G6)\n\n"
        "library(tableone); library(dplyr)\n\n"
        "# 1. Đọc dữ liệu (thay đường dẫn)\n"
        'data <- read.csv("data.csv")  # hoặc read.xlsx\n\n'
        "# 2. Bảng 1\n"
        f'vars_all <- setdiff(names(data), c("{group_col}", "{outcome_col}"))\n'
        '# Bỏ cột MÃ và biến HẰNG (vd giới sau lọc nhóm con): CreateTableOne treo với mã nhiều mức (16/11/2026)\n'
        'vars_all <- setdiff(vars_all, c("record_id", "study_id", "ma_nguoi_tham_gia", "participant_id",'
        ' "transcript_id"))\n'
        'vars_all <- vars_all[vapply(data[vars_all], function(x) length(unique(stats::na.omit(x))) > 1,'
        ' logical(1))]\n'
        f'tab1 <- CreateTableOne(vars = vars_all, strata = "{group_col}", data = data)\n'
        "print(tab1, showAllLevels = TRUE, smd = TRUE, test = FALSE)  # bảng mô tả, không kiểm định\n\n"
        f"# 3. Kết cục chính\n{model_comment}\n"
        f"model_crude <- glm({outcome_col} ~ {nhom}, data = data, family = {family})\n"
        f"model_adj   <- glm({outcome_col} ~ {formula}, data = data, family = {family})\n\n"
        f"# OR/β + 95%CI (không chỉ p-value)\n{coef_code}\n\n"
        f"{cluster_block}"
        f"{mi_block}"
        "# 4. Kiểm tra giả định\n"
        f"library(car); vif(model_adj)\n{hosmer_block}\n\n"
        "# 5. Ghi session info (tái lặp)\n"
        'sink("session_info.txt"); sessionInfo(); sink()\n'
    )


# ════════════════════════════════════════════════════════════════════════════
# 8. ĐIỂM VÀO CHÍNH (CLI)
# ════════════════════════════════════════════════════════════════════════════

def _is_locked(status) -> bool:
    """Kiểm tra trạng thái đã LOCKED chính xác (không khớp nhầm "CHƯA LOCKED"/"UNLOCKED").
    Cùng logic với run_g6_auto.py — giữ đồng bộ nếu sửa 1 trong 2 chỗ."""
    import re
    s = str(status or "").strip().upper()
    if re.search(r'(UN|CH[ƯU]A|KH[ÔO]NG|NOT)\s*LOCKED', s):
        return False
    return bool(re.match(r'^LOCKED\b', s))


def _load_checkpoint(study: str, gate: str) -> dict:
    p = _thu_muc_de_tai(study) / f"{gate}_checkpoint.json"
    if p.exists():
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def _ledger_approved(study: str, gate_id: str, artifact_path: Path) -> bool:
    """Vá 2026-07-09 (kiểm định đối kháng độc lập — phát hiện qua audit guardrail):
    TRƯỚC ĐÂY hàm này không tồn tại — _is_locked() (chỉ đọc 1 trường text tự do
    trong checkpoint JSON) là điều kiện DUY NHẤT để cho chạy phân tích thật.

    Vá 2026-07-12 (audit toàn diện cổng G0-G9): ủy quyền cho gate_contract.
    ledger_approved() — nơi DUY NHẤT còn giữ logic hash+not-synthetic+not-agent
    (trước đây có 6 bản sao gần-giống-nhau rải khắp hệ thống, kể cả script THẬT
    chạy dữ liệu bệnh nhân này — sửa 1 nơi từng quên 5 nơi khác). Đồng thời có
    thêm xác minh CHỮ KÝ actor thật (HMAC, xem gate_contract.py) nếu máy đã thiết
    lập khóa ký — script này chạy TRỰC TIẾP trên dữ liệu thật nên đây là nơi
    QUAN TRỌNG NHẤT để có chữ ký thật, không chỉ hash+cờ tự khai."""
    return GC.ledger_approved(gate_id, study, artifact_path, repo_root=BASE)


def _g4_khoa_song(study: str) -> tuple[bool, str]:
    """(G4 đã khoá THEO TRẠNG THÁI SỐNG?, nguồn/lý do) — dùng ĐÚNG hàm cổng G6 dùng: `g6_quality_gate._g4_da_khoa`
    = chữ ký sổ cái đúng vai khớp băm SAP HIỆN TẠI (`gate_contract.ledger_approved`) VÀ G4 chấm trực tiếp
    PASS_G4_SAP_LOCKED (`gate_contract.g4_quality_contract_satisfied` — cũng là hàm G5-AUTO-05 dùng).
    Không viết luật mới.

    VÁ 14/11/2026 (giả lập RCT lần 2, N1 — mức CAO): bản cũ đòi `g4_status` của G4_checkpoint mang chữ LOCKED — trường
    mà `approve_gate.py` và `g4_quality_gate.refresh_checkpoint` KHÔNG BAO GIỜ ghi ⇒ đề tài ký G4 đúng quy trình vẫn bị
    G6 từ chối, chỉ chạy được nhờ cờ `--i-confirm-sap-locked` (diễn tập C1a 16/10 truyền sẵn cờ nên che lỗi).

    Fail-closed: mọi lỗi khi đo ⇒ (False, «không đo được …») — «không đo được» KHÔNG BAO GIỜ là «đã khoá»; chỉ nhận đúng
    giá trị `True` (không nhận chuỗi/giá trị truthy khác)."""
    sap = _thu_muc_de_tai(study) / f"G4_A5_SAP_FINAL_{study}.md"
    try:
        ok, nguon = G6Q._g4_da_khoa(study, sap, BASE)
    except Exception as exc:  # noqa: BLE001 — không đo được không phải «đã khoá»
        return False, f"không đo được ({type(exc).__name__})"
    return ok is True, str(nguon)


def _sha256_file(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_json(path: Path) -> dict:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}
    return {}


def _data_lock_manifest_path(study: str) -> Path:
    study_dir = _thu_muc_de_tai(study)
    meta = _load_json(study_dir / "study_meta.json")
    rel = ((meta.get("real_data_lock") or {}).get("manifest"))
    if rel:
        return study_dir / rel
    return study_dir / "DATA_LOCK_manifest.json"


def _require_locked_analysis_dataset(study: str, data_arg: str) -> dict:
    """Chặn phân tích chính nếu --data không phải dataset đã khóa trong manifest.

    SỬA 2026-07-30 (audit G0-G10, G6-02): logic tính blocker rút ra thành
    ``gate_contract.locked_analysis_dataset_blockers()`` — dùng CHUNG với 4 template
    CLI mà ``run_g6_auto.py`` sinh ra (trước đây hoàn toàn không kiểm việc này). Hàm
    này chỉ còn giữ phần in/thoát theo văn phong đã có, không tính lại blocker.
    """
    study_dir = _thu_muc_de_tai(study)
    manifest_path = _data_lock_manifest_path(study)
    blockers, manifest = GC.locked_analysis_dataset_blockers(study, data_arg, repo_root=BASE)
    locked_rel = manifest.get("locked_dataset_path") if manifest else None
    locked_path = study_dir / locked_rel if locked_rel else None

    if blockers:
        print("✗ DỪNG: DATA LOCK — --data phải là dataset phân tích đã khóa.")
        print(f"   Manifest: {manifest_path}")
        print(f"   File --data: {data_arg}")
        if locked_rel:
            print(f"   Dataset khóa kỳ vọng: {locked_path}")
        print("   Lý do:")
        for blocker in blockers:
            print(f"   - {blocker}")
        print("   Khóa dữ liệu bằng:")
        import lock_analysis_dataset as LAD  # noqa: PLC0415 — chỉ cần khi chưa khoá

        print("     " + LAD.lenh_mau())
        sys.exit(1)

    print(f"✓ DATA LOCK: dùng dataset đã khóa ({locked_rel}); checksum khớp.")
    return manifest


def _gan_tuyen_tinh(mv: dict, df: pd.DataFrame, args: Any, nhom_gia: dict | None, covariates: list,
                    bien_gia: set, ho: str, cum: str | None) -> None:
    """Ghi khối `tuyen_tinh` vào kết quả mô hình đã khớp được (30/12/2026: SAP §5 hứa kiểm dạng tuyến tính của tuổi, bản
    thảo nhắc phép kiểm ở Phương pháp mà bộ máy chưa từng chạy). Lỗi ⇒ ghi lý do, không đụng tới mô hình chính."""
    if mv.get("error") or mv.get("khong_hoi_tu") or not mv.get("results"):
        return
    try:
        k = KTG.tuyen_tinh(df, args.outcome, _cot_nhom(args.group, nhom_gia),
                           [c for c in covariates if c not in bien_gia] + [c for c in covariates if c in bien_gia],
                           ho, cum)
    except Exception as e:  # noqa: BLE001 — phép kiểm thêm hỏng không được làm mất kết quả chính
        k = {"phep_kiem": "thêm số hạng bình phương", "bien": [{"bien": "?", "ly_do": f"chưa đo: {str(e)[:160]}"}]}
    if k:
        mv["tuyen_tinh"] = k


def main():
    parser = argparse.ArgumentParser(
        description="Phân tích thống kê tự động từ file dữ liệu thật"
    )
    parser.add_argument("--data", required=True, help="Đường dẫn file CSV/Excel")
    parser.add_argument("--outcome", help="Cột kết cục chính (nhị phân 0/1 hoặc liên tục)")
    parser.add_argument("--group", help="Cột nhóm/phơi nhiễm (so sánh 2 nhóm; cũng là biến "
                                        "chính trong mô hình Cox khi dùng --time/--event). Từ ba mức thì phải khai "
                                        "--kieu-nhom hoặc --don-vi-phoi-nhiem")
    parser.add_argument("--kieu-nhom", default=None, choices=NM.KIEU_NHOM,
                        help="23/12/2026: biến nhóm từ ba mức là PHÂN LOẠI (phan_loai: biến giả so với mã nhỏ nhất, "
                             "từng cặp + một kiểm định chung) hay là SỐ theo xu hướng tuyến tính mà SAP viết "
                             "(xu_huong). Không khai và không có --don-vi-phoi-nhiem ⇒ dừng trước khi chạy mô hình")
    parser.add_argument("--time", help="Cột thời gian theo dõi (kích hoạt Cox PH/Kaplan-Meier "
                                       "cùng --event, vá 2026-07-15) — số, cùng đơn vị mọi hàng")
    parser.add_argument("--event", help="Cột biến cố (0/1; kích hoạt Cox PH/Kaplan-Meier "
                                        "cùng --time, vá 2026-07-15)")
    parser.add_argument("--covariates", default="",
                        help="Danh sách biến hiệu chỉnh, phân cách bằng dấu phẩy")
    parser.add_argument("--n-imputations", type=int, default=None,
                        help="Số bộ dữ liệu impute (m) cho multiple imputation khi biến phân "
                             "tích có dữ liệu thiếu — mặc định 20 (vá 2026-07-15). Phân tích sống còn (--time, "
                             "--event) chỉ gán đa trị khi khai số này (24/12/2026)")
    parser.add_argument("--hat-giong", type=int, default=HAT_GIONG_MI,
                        help="Hạt giống của bộ gán đa trị (PMM kiểu 1 tham số bootstrap) — đúng «Random seed» SAP "
                             f"khai; mặc định {HAT_GIONG_MI}. Cùng hạt giống ⇒ cùng kết quả trên mọi máy (24/11/2026)")
    parser.add_argument("--cach-gan", default=None, choices=GTL.CACH_GAN,
                        help="Cách gán dữ liệu thiếu SAP §6 định trước: theo_loai_bien = hai mức ⇒ hồi quy logistic, "
                             "định danh từ ba mức ⇒ hồi quy logistic đa danh, còn lại ⇒ so khớp trung bình dự đoán; "
                             "lượt chính chạy bằng gói mice của R, Python gán lại để kiểm chéo. pmm (như khi không "
                             "khai) = mọi biến so khớp trung bình dự đoán, bằng Python. 29/12/2026")
    parser.add_argument("--outcome-type", default="auto",
                        choices=["auto", "binary", "continuous", "ordinal", "poisson_pr"],
                        help="Loại kết cục (mặc định: tự phát hiện). 'ordinal' = logistic thứ tự "
                             "(proportional odds) — chỉ bật khi SAP khai tường minh, không tự đoán. "
                             "'poisson_pr' = Poisson log-link phương sai vững HC0 ⇒ tỷ số tỷ lệ hiện mắc (PR) cho "
                             "kết cục 0/1 (Zou 2004) — chỉ khi SAP khai")
    parser.add_argument("--kc-hieu-so", default="wald", choices=sorted(KC_HIEU_SO),
                        help="Phương pháp KTC 95%% của hiệu số nguy cơ ở kết cục chính nhị phân — ĐÚNG phương pháp "
                             "SAP §4 khai (newcombe = Newcombe hybrid score, PMID 9595617; wald = mặc định cũ). "
                             "Phương pháp khác chưa hỗ trợ ⇒ từ chối, không tự lùi về Wald (23/11/2026)")
    parser.add_argument("--xu-ly-gia-dinh", default=None,
                        help="07/12/2026: cách xử lý vi phạm giả định SAP §5 ĐỊNH TRƯỚC, cách nhau dấu phẩy — "
                             "partial_po (Brant bác bỏ ⇒ tỷ lệ odds từng phần) · cox_thoi_gian (Schoenfeld bác bỏ ⇒ "
                             "Cox hệ số theo log t + RMST) · or_tung_nguong (luôn trình bày tỷ số chênh theo từng "
                             "ngưỡng, không phụ thuộc Brant). chay_sap_g6 truyền từ đặc tả; mã lạ ⇒ dừng")
    parser.add_argument("--so-lap-nguong", type=int, default=None,
                        help="26/12/2026: số lần lặp bootstrap cho KTC của tỷ số chênh theo từng ngưỡng (đi cùng "
                             "--xu-ly-gia-dinh or_tung_nguong; có --cot-cum ⇒ lấy lại cả cụm). Vắng ⇒ sai số vững")
    parser.add_argument("--rmst-tau", type=float, default=None,
                        help="07/12/2026: τ của RMST SAP định trước (đơn vị thời gian của --time); vắng ⇒ quy tắc "
                             "mặc định min theo nhóm của thời gian theo dõi lớn nhất (survRM2)")
    parser.add_argument("--trung-thoi-diem", default="efron", choices=("efron", "breslow"),
                        help="23/12/2026: cách xử lý trùng thời điểm của Cox (--time, --event) mà SAP §4 định trước; "
                             "mặc định efron. chay_sap_g6 truyền từ đặc tả và đối chiếu hai chiều với SAP")
    parser.add_argument("--cox-nhieu-nhanh", default=None, choices=("chung",),
                        help="23/12/2026: biến nhóm từ ba mức ⇒ MỘT mô hình Cox chung, báo HR từng cặp nhóm — SAP §4 "
                             "định trước")
    parser.add_argument("--bien-co-hiem", default=None, choices=sorted(BIEN_CO_HIEM_G6),
                        help="Phương pháp biến cố hiếm SAP §5 khai, chạy khi rào EPV chặn hồi quy logistic "
                             "(mo_ta_chinh_xac = số biến cố từng nhóm + KTC Clopper–Pearson + p Fisher; firth = hồi "
                             "quy logistic Firth, KTC hợp lý phạt hồ sơ; firth_bootstrap_cum = Firth + KTC bootstrap "
                             "theo cụm, cần --cot-cum). 23/11/2026")
    parser.add_argument("--so-lap-bootstrap", type=int, default=SO_LAP_BOOTSTRAP_CUM,
                        help="Số lần lấy mẫu lại cụm của firth_bootstrap_cum (≥ 200; mặc định "
                             f"{SO_LAP_BOOTSTRAP_CUM}, đúng số SAP khai). 30/11/2026")
    parser.add_argument("--bien-ghep", default="",
                        help="Biến DÙNG ĐỂ GHÉP (vd gioi,tuoi) của bệnh–chứng ghép cặp cá thể — biến dự báo của mô "
                             "hình gán đa trị cùng tình trạng ca/chứng (Seaman & Keogh 2015, PMID 26237003). "
                             "23/11/2026")
    parser.add_argument("--bien-phu-tro-gan", default="",
                        help="Biến SAP §6 đưa vào mô hình GÁN đa trị ngoài biến của mô hình phân tích, cách nhau dấu "
                             "phẩy (vd vao_truoc_0107). 22/12/2026")
    parser.add_argument("--bien-phu-tro-phan-loai", default="",
                        help="Trong các biến của --bien-phu-tro-gan, biến nào là mã PHÂN LOẠI (vào mô hình gán dưới "
                             "dạng biến giả), cách nhau dấu phẩy. 23/12/2026")
    parser.add_argument("--n-imputations-theo-thieu", action="store_true",
                        help="Số bộ gán m = số lớn hơn giữa --n-imputations và %% người thiếu ít nhất một biến của "
                             "mô hình (làm tròn lên) — khi SAP §6 khai như vậy. 23/12/2026")
    parser.add_argument("--mat-theo-doi", default="",
                        help="Biến ghi «đã tới lần đo» (vd theo_doi_t6): cột nguồn có Branching Logic theo biến này là "
                             "THIẾU ở người mất theo dõi và được gán; không khai ⇒ coi là «không áp dụng», không gán")
    parser.add_argument("--dich-mnar", default="",
                        help="Độ nhạy thiếu KHÔNG ngẫu nhiên, JSON {cot, luong, toi_thieu}: cộng `luong` vào đúng các "
                             "ô đã gán của biến `cot`, không nhỏ hơn `toi_thieu` (tuỳ chọn). 23/12/2026")
    parser.add_argument("--quy-tac-cum", default="",
                        help="Quy tắc cụm định trước của SAP §5, JSON {toi_thieu, ty_le_lon_nhat, thieu_ma} — ít cụm "
                             "hoặc một cụm áp đảo ⇒ sai số vững cấp người bệnh; thieu_ma = cum_rieng ⇒ người thiếu mã "
                             "cụm là một cụm riêng. Hoặc {kieu: luon_theo_cum, …} ⇒ sai số theo cụm ở mọi số cụm, G "
                             "chỉ đếm cụm có mã (23/12/2026). Cần --cot-cum. 22/12/2026")
    parser.add_argument("--bo-ghep", default="",
                        help="Cột MÃ BỘ GHÉP của bệnh–chứng ghép cặp cá thể (SAP §4 «logistic có điều kiện») ⇒ mô hình "
                             "đa biến là hồi quy logistic có điều kiện theo bộ ghép. 23/11/2026")
    parser.add_argument("--loc", default="",
                        help="Quần thể phân tích theo SAP — biểu thức ngôn ngữ công thức (docs/BIEN-PHAI-SINH.md), giữ "
                             "ca có giá trị = 1, vd \"PhieuHopLe == 1\". Cầu nối SPSS/R lọc y hệt")
    parser.add_argument("--hiep-bien-phan-loai", default="",
                        help="Hiệp biến PHÂN LOẠI mã số (radio REDCap), cách nhau dấu phẩy — mỗi cột thành biến giả "
                             "<cột>_<mã>, tham chiếu = mã nhỏ nhất (SAP: «biến phân loại k mức tính k−1»). Phải nằm "
                             "trong --covariates")
    parser.add_argument("--hiep-bien-so", default="",
                        help="23/12/2026: hiệp biến mã số 3–10 mức mà SAP giữ dạng SỐ (thang bậc, biến đếm), cách nhau "
                             "dấu phẩy. Hiệp biến như vậy không khai ở đây cũng không ở --hiep-bien-phan-loai ⇒ dừng")
    parser.add_argument("--don-vi-phoi-nhiem", type=float, default=None,
                        help="Đơn vị báo hiệu ứng của phơi nhiễm LIÊN TỤC (vd 15 ⇒ OR mỗi 15 phút như SAP); chia cột "
                             "--group cho giá trị này trước khi đưa vào mô hình (thêm 16/10/2026, F18)")
    parser.add_argument("--cot-cum", default="",
                        help="Cột cụm (vd ma_ban_kham): sai số chuẩn hiệu chỉnh cụm cho nhánh ordinal "
                             "+ OLS nhạy cảm, và báo ICC/hiệu ứng thiết kế (thêm 2026-09-28)")
    parser.add_argument("--ty-le", nargs="*", default=[],
                        help="Cột cần báo TỶ LỆ + KTC 95%% Wilson (Mục tiêu mô tả); hiệu chỉnh cụm khi có "
                             "--cot-cum (thêm 2026-09-28, N2)")
    parser.add_argument("--nguong-ty-le", type=float, default=None,
                        help="Ngưỡng sự kiện cho --ty-le (sự kiện = giá trị ≥ ngưỡng, vd 4 cho G1 ≥ 4/5). "
                             "Bỏ trống thì cột phải là 0/1. Ngưỡng phải lấy từ SAP đã khoá")
    parser.add_argument("--nguong-do-lech", type=float, default=None,
                        help="Bảng 1: |độ lệch| dưới mốc này thì trình bày trung bình ± SD, ngược lại trung vị "
                             "[khoảng tứ phân vị] (SAP định theo độ lệch, không theo kiểm định chuẩn)")
    parser.add_argument("--mau-so-toi-thieu", type=int, default=None,
                        help="Mức SAP khai cho --ty-le: mẫu số nhỏ hơn ⇒ chỉ báo n/N, không tỷ lệ, không KTC. "
                             "23/12/2026")
    parser.add_argument("--mau-so-mo-ta", type=int, default=None,
                        help="Mức SAP khai cho --ty-le: mẫu số nhỏ hơn ⇒ có tỷ lệ và KTC nhưng chỉ diễn giải mô tả. "
                             "23/12/2026")
    parser.add_argument("--study", default="STUDY", help="Tên đề tài (dùng đặt tên file đầu ra)")
    parser.add_argument("--gate", default="G6", help="Cổng phân tích (mặc định: G6)")
    parser.add_argument("--vars", default="", help="Biến cho Bảng 1 (mặc định: tất cả)")
    parser.add_argument("--i-confirm-sap-locked", action="store_true",
                        help="GHI ĐÈ CÓ CHỦ Ý (đường thường KHÔNG cần): thay phần chấm sống G4 và trạng thái G5 "
                             "trong checkpoint — KHÔNG BAO GIỜ thay chữ ký sổ cái khớp băm SAP/G5 hiện tại hay G5 chấm "
                             "sống. Khi dùng thật sự, lượt chạy in cảnh báo và ghi vào G6_analysis_summary.json "
                             "(khoá khoa_g4). KHÔNG dùng để né việc chưa khóa thật.")
    parser.add_argument("--kiem-cheo", action="store_true",
                        help="Sau khi ghi G6_analysis_summary.json, chạy kiểm chéo bằng SPSS + R "
                             "(tools/kiem_cheo_g6.py chay) — TƯ VẤN: không đổi mã thoát hay trạng thái cổng")
    parser.add_argument("--i-confirm-irb-approved", action="store_true",
                        help="Ghi đè kiểm tra G2 (đạo đức/IRB) khi không có file checkpoint "
                             "nhưng IRB thực tế ĐÃ phê duyệt. KHÔNG dùng để né việc chưa duyệt thật.")
    args = parser.parse_args()
    khai_mi = args.n_imputations is not None  # Cox chỉ gán đa trị khi đặc tả khai số bộ gán
    if not khai_mi:
        args.n_imputations = 20

    if bool(args.time) != bool(args.event):
        print("✗ DỪNG: --time và --event phải đi CÙNG NHAU (thiết kế sống còn cần cả hai).")
        sys.exit(1)
    if args.time and args.event and str(args.time).strip().lower() == str(args.event).strip().lower():
        # 06/12/2026 (sửa Cox lấy nhầm biến thời gian làm biến cố): biến thời gian làm cột biến cố ⇒ mọi giá trị > 0 là
        # «biến cố», HR vô nghĩa mà vẫn chạy ra số — dừng trước khi mở dữ liệu
        print(f"✗ DỪNG: --event `{args.event}` trùng --time — --event phải là CHỈ BÁO biến cố (1 = biến cố, 0 = kiểm "
              "duyệt; ma trận mục tiêu–biến, vai «su_kien»).")
        sys.exit(1)
    # 23/12/2026: cách tính Cox SAP định trước mà lượt chạy không có mô hình Cox ⇒ DỪNG, không lặng lẽ bỏ qua lựa chọn
    if (args.trung_thoi_diem != "efron" or args.cox_nhieu_nhanh) and not (args.time and args.event):
        print("✗ DỪNG: --trung-thoi-diem/--cox-nhieu-nhanh chỉ dùng cho phân tích sống còn (cần --time và --event).")
        sys.exit(1)
    if args.cox_nhieu_nhanh and args.don_vi_phoi_nhiem:
        print("✗ DỪNG: --cox-nhieu-nhanh coi biến nhóm là các mức riêng — không đi cùng --don-vi-phoi-nhiem.")
        sys.exit(1)
    if args.kieu_nhom and not args.group:
        print("✗ DỪNG: --kieu-nhom chỉ dùng kèm --group.")
        sys.exit(1)
    if args.time and args.event and not args.group:
        print("✗ DỪNG: Cox PH cần --group (biến phơi nhiễm/exposure chính của mô hình).")
        sys.exit(1)

    # 2026-07-07: cổng kỹ thuật chặn chạy phân tích thật khi G4 (SAP)/G5 (DB) chưa khóa —
    # trước đây script này không kiểm tra gì, chỉ agent tự nhớ nhắc (đã xảy ra rủi ro
    # data dredging/p-hacking nếu SAP còn nháp). Không có checkpoint + không có cờ
    # --i-confirm-sap-locked → coi như CHƯA khóa, từ chối chạy.
    #
    # Vá 2026-07-09 (kiểm định đối kháng — checkpoint text tự do vẫn có thể bị sửa tay):
    # BẮT BUỘC CẢ HAI — checkpoint nói LOCKED VÀ có phê duyệt thật khớp hash trong
    # approval_ledger.json (_ledger_approved) — không còn chỉ dựa vào 1 trường text.
    #
    # Vá 2026-07-10 (kiểm định đối kháng đa-agent): THÊM cổng G2 (đạo đức/IRB) — trước đây
    # script CHẠY-DỮ-LIỆU-THẬT này chỉ chặn theo G4/G5, KHÔNG hề kiểm G2, dù sibling
    # run_g6_auto.py (vốn chỉ SINH template, không đụng dữ liệu thật) đã có cổng G2. Nghĩa là
    # có thể chạy phân tích thật trên dữ liệu bệnh nhân THẬT mà không có cổng kỹ thuật nào
    # xác nhận đã được Hội đồng Đạo đức phê duyệt — đúng rủi ro dùng-dữ-liệu-chưa-được-duyệt
    # mà cơ chế approval_ledger (BL-06) sinh ra để chặn. Nay chặn cả G2 (checkpoint VÀ ledger).
    # Vá 2026-07-12 (audit toàn diện): --i-confirm-* trước đây bỏ qua TOÀN BỘ kiểm
    # tra kể cả ledger — cờ tự khai trần, không xác minh gì, đủ để chạy phân tích
    # trên dữ liệu bệnh nhân THẬT không có phê duyệt nào (kiểm định đối kháng xác
    # nhận bypass này thật). Nay cờ CHỈ thay thế checkpoint-file (đúng ý nghĩa gốc
    # "checkpoint mất nhưng phê duyệt thật đã có") — ledger_approved() LUÔN bắt
    # buộc, không cờ nào bỏ qua được.
    g2_cp = _load_checkpoint(args.study, "G2")
    g2_checkpoint_locked = _is_locked(g2_cp.get("g2_status", g2_cp.get("G2_STATUS")))
    g2_ledger_ok = _ledger_approved(
        args.study, "G2", _thu_muc_de_tai(args.study) / f"G2_A3_ETHICS_PACKAGE_{args.study}.md")
    g2_quality_ok = GC.g2_quality_contract_satisfied(
        g2_cp,
        GC.load_study_meta(_thu_muc_de_tai(args.study)),
        study=args.study,
        out_dir=_thu_muc_de_tai(args.study),
    )
    g2_locked = (
        (g2_checkpoint_locked or args.i_confirm_irb_approved)
        and g2_ledger_ok
        and g2_quality_ok
    )
    if not g2_locked:
        print("✗ DỪNG: G2 (phê duyệt đạo đức/IRB) chưa xác nhận LOCKED bằng phê duyệt thật.")
        print(f"   G2 checkpoint: {'✅ LOCKED' if g2_checkpoint_locked else '⚠️ chưa LOCKED/không tìm thấy'}"
              f"  |  approval_ledger (chữ ký thật): {'✅ khớp' if g2_ledger_ok else '⚠️ thiếu/không khớp'}")
        if not g2_quality_ok:
            print("   G2 quality: ⚠️ chưa PASS_G2_APPROVED "
                  "(thiếu metadata/phiên bản/hiệu lực/đăng ký hợp lệ).")
        # VÁ 2026-07-27 vòng 6: in RÕ LÝ DO. Vòng kiểm định thứ năm chỉ ra bản vá chẩn
        # đoán trước đó chỉ nối vào run_g10_assemble.py (G8/G9) — CHÍNH CHỖ NGUY HIỂM
        # NHẤT này thì bỏ sót: cổng G2 gác việc phân tích dữ liệu BỆNH NHÂN THẬT, lại
        # chỉ in "thiếu/không khớp" y hệt nhau cho ba tình huống khác hẳn nhau, và ở đây
        # KHÔNG có cờ bỏ qua nào — nên một dòng rác trong sổ cái là chặn cứng cả đề tài
        # mà bác sĩ không có manh mối nào để gỡ. Đúng mẫu "sửa 1 chỗ quên chỗ anh em".
        _why = GC.gate_block_reason(
            "G2", args.study,
            _thu_muc_de_tai(args.study) / f"G2_A3_ETHICS_PACKAGE_{args.study}.md", repo_root=BASE)
        if _why:
            print(f"   ⚠️  LÝ DO: {_why}")
        print("   KHÔNG chạy phân tích trên dữ liệu bệnh nhân THẬT khi chưa có phê duyệt đạo đức thật.")
        print("   Ghi phê duyệt thật bằng (bác sĩ TỰ TAY chạy, không nhờ agent):")
        print(f"     python tools/approve_gate.py --study \"{args.study}\" --gate G2 "
              f"--artifact exports/{args.study}/G2_A3_ETHICS_PACKAGE_{args.study}.md ...")
        print("   --i-confirm-irb-approved chỉ thay được checkpoint-file bị mất — KHÔNG thay được ledger.")
        sys.exit(1)
    # G4 KHÔNG đọc checkpoint nữa (N1, 14/11/2026) — xem _g4_khoa_song.
    g5_cp = _load_checkpoint(args.study, "G5")
    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 16, phát hiện HIGH):
    # đọc lại hypothesis_type/margin đã ghim ở G3 (run_g3_auto.py) để diễn
    # giải kết cục chính đúng khung — xem interpret_hypothesis_type().
    g3_cp = _load_checkpoint(args.study, "G3")
    hypothesis_type = g3_cp.get("hypothesis_type", "superiority")
    hypothesis_margin = g3_cp.get("margin")
    # 05/12/2026 (Đ6): biến thể thiết kế khai ở G1 (bắt chéo, bậc thang, trước–sau, ITS…) — có cặp/đo lặp/cụm theo thời
    # gian nên NNT từ so sánh thô hai nhóm KHÔNG đúng phương pháp ⇒ không tính (thiết kế song song chuẩn mới tính)
    import bien_the_thiet_ke as BTT  # noqa: PLC0415

    bien_the_g1 = str(BTT.khoi(GC.load_study_meta(_thu_muc_de_tai(args.study))).get("ma") or "")
    if hypothesis_type and hypothesis_type != "superiority":
        print(f"ℹ️  G3 checkpoint: hypothesis_type={hypothesis_type}, margin={hypothesis_margin} "
              "— sẽ diễn giải kết cục chính theo khung này (không chỉ p-value superiority).")

    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 22, phát hiện CRITICAL):
    # trước đây script này (engine THỰC THI phân tích trên dữ liệu đã khóa)
    # hoàn toàn không đọc G0/G1 checkpoint — chạy y hệt một quy trình so sánh
    # 2 nhóm kiểu cohort/RCT (Bảng 1, OR/MD thô, logistic/linear đa biến, Cox)
    # cho BẤT KỲ design_code nào, kể cả "qualitative"/"sr_ma" (không có trục
    # phơi nhiễm/kết cục participant-level phù hợp khuôn này) và "prediction"/
    # "diagnostic" (cần AUC/calibration hoặc Se/Sp/PPV/NPV — không phải OR/HR
    # thô). Không có cảnh báo/guardrail nào chặn — khác hẳn sibling
    # run_g6_auto.py vốn đã có _WRONG_METHOD_DESIGNS cho các thiết kế này (chỉ
    # sinh TEMPLATE, không chạy thật). Vì script NÀY chạy dữ liệu THẬT đã khóa,
    # một kết quả sai-phương-pháp ở đây có nguy cơ bị dùng thẳng làm "kết cục
    # chính" trong bản thảo mà không ai được cảnh báo là sai phương pháp.
    g1_cp = _load_checkpoint(args.study, "G1")
    # SỬA 2026-07-29 (soi cổng G6, phát hiện HIGH): trước đây chỗ này đọc THẲNG
    # G1_checkpoint.json, KHÔNG qua bộ giải dùng chung gate_contract.resolve_design_code().
    # Bộ giải đó ra đời đúng vì lỗi "`--design` bác sĩ truyền TƯỜNG MINH ở G2 bị nuốt"
    # (vá 2026-07-27) — và đã được nối vào run_g3_auto.py, run_g4_auto.py,
    # run_g6_auto.py, nhưng BỎ SÓT đúng file này. Đây là file nguy hiểm nhất để sót:
    # 3 file kia chỉ SINH TEMPLATE, còn file này CHẠY THẬT trên dữ liệu đã khóa.
    # Kịch bản hỏng: G0/G1 suy sai thành "cohort", bác sĩ sửa bằng `--design case_control`
    # ở G2 → G3/G4/G6 đều tôn trọng case_control, riêng engine này vẫn chạy khuôn cohort
    # trên dữ liệu thật, và cảnh báo _WRONG_PRIMARY_MEASURE_HINT cũng không bắn vì
    # "cohort" không nằm trong đó. Kết quả sai phương pháp đi thẳng vào bản thảo.
    design_code, _design_warn = GC.resolve_design_code(
        _thu_muc_de_tai(args.study),
        default=(
            g1_cp.get("design_code")
            or (g1_cp.get("design") or {}).get("internal_code")
            or "cohort"
        ),
    )
    if _design_warn:
        print(f"ℹ️  {_design_warn}")
    specialist_modules = g1_cp.get("specialist_modules") or []
    # "qualitative"/"sr_ma": KHÔNG có trục so sánh 2-nhóm participant-level phù
    # hợp khuôn cohort/RCT của engine này — DỪNG thay vì âm thầm ép dữ liệu
    # vào Bảng 1/chi-square (định tính) hay coi mỗi study là 1 "participant"
    # (sr_ma, vốn cần pooling/heterogeneity ở tầng study, không phải cá thể).
    if design_code in ("qualitative", "sr_ma"):
        print(f"✗ DỪNG: design_code='{design_code}' (từ G1 checkpoint) KHÔNG được engine "
              "so sánh 2-nhóm cohort/RCT của run_stats_analysis.py hỗ trợ.")
        if design_code == "qualitative":
            print("   Định tính cần mã hóa chủ đề (COREQ/SRQR), KHÔNG có mô hình thống kê suy diễn "
                  "kiểu OR/MD/HR — dùng quy trình phân tích định tính chuyên biệt (agent "
                  "`nghien-cuu-dinh-tinh`), KHÔNG chạy script này.")
        else:
            print("   SR/MA cần phân tích gộp (pooled effect + heterogeneity I²/Q/τ², forest/funnel "
                  "plot) trên bảng STUDY-LEVEL, không phải participant-level — dùng agent "
                  "`meta-phan-tich`, KHÔNG chạy script này.")
        sys.exit(1)
    # "prediction"/"diagnostic": có dữ liệu định lượng nhưng thước đo ĐÚNG khác
    # hẳn OR/MD/HR thô — CẢNH BÁO rõ (không chặn cứng, vì vẫn có thể có mục
    # tiêu phụ/khám phá hợp lệ dùng đúng engine 2-nhóm này).
    _WRONG_PRIMARY_MEASURE_HINT = {
        "prediction": "AUC/C-statistic + calibration (TRIPOD+AI) — KHÔNG phải OR/HR đơn biến/đa biến",
        "diagnostic": "Se/Sp/PPV/NPV + ROC (STARD) — KHÔNG phải OR/MD so sánh 2 nhóm kiểu cohort",
    }
    if design_code in _WRONG_PRIMARY_MEASURE_HINT:
        print(f"⚠️  [CẦN THỐNG KÊ VIÊN] design_code='{design_code}' — kết quả OR/MD/HR mà script này "
              f"tính KHÔNG phải thước đo chính xác cho thiết kế này (cần {_WRONG_PRIMARY_MEASURE_HINT[design_code]}). "
              "Chỉ dùng làm phân tích PHỤ/khám phá nếu có mục tiêu phụ phù hợp; KHÔNG báo cáo làm kết cục chính.")
    if "economic" in specialist_modules:
        print("⚠️  [CẦN THỐNG KÊ VIÊN] specialist_modules phát hiện cấu phần KINH TẾ Y TẾ cộng thêm "
              "(G1) — script này KHÔNG tính ICER/chi phí-hiệu quả (CHEERS 2022); cần phân tích riêng "
              "cho cấu phần đó, không suy ra được từ Bảng 1/2/3 ở đây.")
    # VÁ 14/11/2026 (giả lập RCT lần 2, N1 — CAO): «G4 đã khoá» = TRẠNG THÁI SỐNG (_g4_khoa_song: chữ ký sổ cái khớp
    # băm SAP hiện tại + G4 chấm trực tiếp PASS_G4_SAP_LOCKED) — KHÔNG đọc `g4_status` (approve_gate không bao giờ ghi
    # trường đó ⇒ G4 ký đúng quy trình vẫn bị từ chối). G5 giữ nguyên: `g5_status` do lock_analysis_dataset /
    # g5_quality_gate ghi thật, lại còn G5 chấm sống (g5_quality_ok) đi kèm.
    g4_song_ok, g4_song_nguon = _g4_khoa_song(args.study)
    g5_checkpoint_locked = _is_locked(g5_cp.get("g5_status", g5_cp.get("G5_STATUS")))
    g4_ledger_ok = _ledger_approved(
        args.study, "G4", _thu_muc_de_tai(args.study) / f"G4_A5_SAP_FINAL_{args.study}.md")
    g5_ledger_ok = _ledger_approved(
        args.study, "G5", _thu_muc_de_tai(args.study) / "G5_checkpoint.json")
    g5_quality = G5Q.evaluate_study(
        args.study,
        _thu_muc_de_tai(args.study),
        repo_root=BASE,
        write=False,
    )
    g5_quality_ok = g5_quality["status"] == G5Q.STATUS_LOCKED
    # Cờ --i-confirm-sap-locked: đường GHI ĐÈ CÓ CHỦ Ý cho phần chấm sống G4 — CHỈ khi chữ ký sổ cái G4 khớp băm SAP
    # HIỆN TẠI (sửa SAP sau khi ký ⇒ cờ cũng không cứu). Thực tế G5 chấm sống (g5_quality_ok, không cờ nào thay) vẫn đòi
    # G4 khoá sống ở G5-AUTO-05, nên cờ không mở được G6 cho một G4 thật sự chưa khoá.
    g4_ghi_de = bool(args.i_confirm_sap_locked and g4_ledger_ok and not g4_song_ok)
    g4_locked = g4_song_ok or g4_ghi_de
    g5_locked = (
        (g5_checkpoint_locked or args.i_confirm_sap_locked)
        and g5_ledger_ok
        and g5_quality_ok
    )
    if not (g4_locked and g5_locked):
        print("✗ DỪNG: G4 (SAP) hoặc G5 (khóa DB) chưa xác nhận LOCKED bằng phê duyệt thật.")
        print(f"   G4 trạng thái sống: {'✅ ĐÃ KHOÁ' if g4_song_ok else '⚠️ CHƯA khoá/không đo được'} ({g4_song_nguon})"
              f"  |  approval_ledger (chữ ký thật): {'✅ khớp' if g4_ledger_ok else '⚠️ thiếu/không khớp'}")
        print(f"   G5 checkpoint: {'✅ LOCKED' if g5_checkpoint_locked else '⚠️ chưa LOCKED/không tìm thấy'}"
              f"  |  approval_ledger (chữ ký thật): {'✅ khớp' if g5_ledger_ok else '⚠️ thiếu/không khớp'}"
              f"  |  quality: {g5_quality['status']}")
        for _g, _art in (("G4", f"G4_A5_SAP_FINAL_{args.study}.md"),
                         ("G5", "G5_checkpoint.json")):
            _why = GC.gate_block_reason(_g, args.study, _thu_muc_de_tai(args.study) / _art, repo_root=BASE)
            if _why:
                print(f"   ⚠️  LÝ DO {_g}: {_why}")
        print("   Không thể chạy phân tích xác nhận trên dữ liệu chưa khóa (chống p-hacking/HARKing).")
        print("   Checkpoint 'LOCKED' không còn đủ — cần bác sĩ tự tay ghi phê duyệt thật bằng:")
        print(f"     python tools/approve_gate.py --study \"{args.study}\" --gate G4 "
              f"--artifact exports/{args.study}/G4_A5_SAP_FINAL_{args.study}.md ...")
        print("   --i-confirm-sap-locked chỉ thay phần chấm sống G4/checkpoint G5 — KHÔNG thay được ledger.")
        sys.exit(1)
    # Ghi nhận cách xác định khoá G4 cho lượt này (in ra + vào G6_analysis_summary.json, khoá «khoa_g4»).
    khoa_g4 = {
        "trang_thai_song": g4_song_ok,
        "nguon": g4_song_nguon,
        "so_cai_khop_sap": g4_ledger_ok,
        "ghi_de_i_confirm_sap_locked": g4_ghi_de,
        "co_truyen_i_confirm_sap_locked": bool(args.i_confirm_sap_locked),
    }
    if g4_ghi_de:
        print("⚠️  GHI ĐÈ CÓ CHỦ Ý (--i-confirm-sap-locked): G4 KHÔNG được xác nhận khoá theo trạng thái sống "
              f"({g4_song_nguon}); chạy tiếp nhờ chữ ký sổ cái G4 khớp băm SAP hiện tại. Người truyền cờ chịu trách "
              "nhiệm — đã ghi vào G6_analysis_summary.json (khoa_g4.ghi_de_i_confirm_sap_locked = true).")
    else:
        print(f"✅ G4 đã khoá theo trạng thái sống: {g4_song_nguon}"
              + (" — cờ --i-confirm-sap-locked KHÔNG cần cho G4 ở lượt này." if args.i_confirm_sap_locked else ""))

    data_lock_manifest = _require_locked_analysis_dataset(args.study, args.data)

    # 1. Tải dữ liệu
    df = load_data(args.data)

    covariates = [c.strip() for c in args.covariates.split(",") if c.strip()]
    bien_phu_tro = [c.strip() for c in (args.bien_phu_tro_gan or "").split(",") if c.strip()]
    mat_theo_doi = [c.strip() for c in (args.mat_theo_doi or "").split(",") if c.strip()]
    phu_tro_pl = [c.strip() for c in (args.bien_phu_tro_phan_loai or "").split(",") if c.strip()]
    if set(phu_tro_pl) - set(bien_phu_tro):
        print("✗ DỪNG: --bien-phu-tro-phan-loai nêu biến không có ở --bien-phu-tro-gan: "
              + ", ".join(sorted(set(phu_tro_pl) - set(bien_phu_tro))))
        sys.exit(1)
    dich_mnar = {}
    if (args.dich_mnar or "").strip():
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        try:
            dich_mnar = json.loads(args.dich_mnar)
            loi_dm = PSB.kiem_dich_mnar(dich_mnar, "--dich-mnar")
        except ValueError as e:
            loi_dm = [f"--dich-mnar không phải JSON hợp lệ ({e})"]
        if loi_dm:
            print("✗ DỪNG: " + "; ".join(loi_dm))
            sys.exit(1)
    quy_tac_cum = {}
    if (args.quy_tac_cum or "").strip():
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        try:
            quy_tac_cum = json.loads(args.quy_tac_cum)
            loi_qt = PSB.kiem_quy_tac_cum(quy_tac_cum, "--quy-tac-cum")
        except ValueError as e:
            loi_qt = [f"--quy-tac-cum không phải JSON hợp lệ ({e})"]
        if not (args.cot_cum or "").strip():
            loi_qt.append("--quy-tac-cum chỉ dùng kèm --cot-cum")
        if loi_qt:
            print("✗ DỪNG: " + "; ".join(loi_qt))
            sys.exit(1)

    # 1b. BIẾN PHÁI SINH (F1, 14/11/2026 — bác sĩ chọn «biến phái sinh tự động»): biến mà đặc tả dùng tới nhưng dữ liệu
    # khoá không có, có công thức trong exports/<mã>/_bien-phai-sinh.csv ⇒ tính TẤT ĐỊNH ngay đây (dữ liệu khoá không
    # đổi, lượt sau tính lại ra đúng số). Công thức dùng tới chưa được thống kê viên/PI duyệt ⇒ DỪNG (đề tài giả lập:
    # cảnh báo). Trước bản vá: kết cục chính phái sinh (vd `xn_du` của BTM) không tồn tại ⇒ phân tích không chạy được.
    can_phai_sinh = [args.outcome, args.group, args.time, args.event, args.cot_cum, *covariates, *(args.ty_le or []),
                     *bien_phu_tro,
                     *[v.strip() for v in args.vars.split(",") if v.strip()]]  # fmt: skip
    if args.loc.strip():  # F3: biến phái sinh mà biểu thức lọc dùng cũng phải tính (và đã duyệt)
        try:
            can_phai_sinh += BPS.cot_cua_cay(BPS.phan_tich(args.loc))
        except BPS.LoiCongThuc as e:
            print(f"✗ DỪNG: biểu thức --loc không hợp lệ — {e}")
            sys.exit(1)
    try:
        df, thong_tin_phai_sinh = BPS.ap_dung_cho_phan_tich(df, _thu_muc_de_tai(args.study), args.study, can_phai_sinh)
    except (BPS.TuChoi, BPS.LoiCongThuc) as e:
        print(f"✗ DỪNG: biến phái sinh — {e}")
        sys.exit(1)
    if thong_tin_phai_sinh:
        print(f"✓ Biến phái sinh tính từ {BPS.TEP_DAC_TA}: " + ", ".join(
            f"{t} ({v['so_co_gia_tri']} ca có giá trị, {v['duyet']})" for t, v in thong_tin_phai_sinh["bien"].items()))
        for cb in thong_tin_phai_sinh["canh_bao"]:
            print(f"  ⚠️  {cb}")

    # 1b'. LỌC QUẦN THỂ PHÂN TÍCH (F3, 14/11/2026) — TRƯỚC biến giả: mức của biến phân loại theo đúng quần thể này
    loc_cot_ngay: list = []
    n_truoc_loc = len(df)
    if args.loc.strip():
        try:
            mat_na, loc_cot_ngay = BPS.loc_python(df, _thu_muc_de_tai(args.study), args.study, args.loc)
        except (BPS.TuChoi, BPS.LoiCongThuc) as e:
            print(f"✗ DỪNG: lọc quần thể — {e}")
            sys.exit(1)
        df = df[mat_na.to_numpy()].copy()
        print(f"✓ Lọc quần thể «{args.loc}»: {len(df)}/{n_truoc_loc} ca")
        if len(df) == 0:
            print("✗ DỪNG: lọc quần thể không còn ca nào")
            sys.exit(1)

    # 1b*. TÊN CỘT (23/12/2026 — dau_vao_mo_hinh): hiệp biến gõ sai từng bị bỏ khỏi mô hình không một dòng báo; kết cục
    # gõ sai ⇒ lượt chạy «HOÀN THÀNH» mà không có ước lượng nào.
    vang = [f"{vai} «{c}»" for vai, c in (("kết cục", args.outcome), ("biến nhóm", args.group))
            if c and c not in df.columns]
    if vang:
        print(f"✗ DỪNG: thiếu cột trong dữ liệu — {', '.join(vang)}.")
        sys.exit(1)
    try:
        covariates = DV.hiep_bien_co(covariates, df.columns)
    except DV.LoiDauVao as e:
        print(f"✗ DỪNG: {e}")
        sys.exit(1)

    # 1b'. (16/11/2026 — giả lập trọn vòng 8 thiết kế) Phân tích NHÓM CON lọc theo một hiệp biến («gioi == 1») làm
    # biến đó HẰNG trong quần thể đã lọc ⇒ không ước lượng được hệ số (RCT: «gioi» 1 mức ⇒ DỪNG cả hai nhóm con).
    # Thông lệ chuẩn: loại khỏi mô hình CỦA phân tích nhóm con đó và ghi lại; tóm tắt lưu danh sách đã loại nên SPSS/R
    # kiểm chéo cùng mô hình. Không lọc ⇒ không đổi gì (hiệp biến hằng trên toàn bộ dữ liệu vẫn DỪNG như cũ).
    hang_sau_loc: list = []
    if args.loc.strip():
        hang_sau_loc = [c for c in covariates if c in df.columns and df[c].dropna().nunique() <= 1]
        if hang_sau_loc:
            covariates = [c for c in covariates if c not in hang_sau_loc]
            args.hiep_bien_phan_loai = ",".join(c.strip() for c in args.hiep_bien_phan_loai.split(",")
                                                if c.strip() and c.strip() not in hang_sau_loc)
            print(f"ℹ️  Hiệp biến hằng định sau lọc «{args.loc}» — loại khỏi mô hình nhóm con: "
                  f"{', '.join(hang_sau_loc)}")

    # 1b''. BIẾN MÃ SỐ NHIỀU MỨC PHẢI KHAI (23/12/2026 — nhom_nhieu_muc): nhóm mã 0/1/2 không khai từng vào mô hình như
    # một cột số và ra một tỷ số ≈ 1 không cảnh báo. Kiểm trên quần thể SAU lọc, trước mọi mô hình.
    co_mo_hinh = bool(args.group and args.group in df.columns
                      and ((args.outcome and args.outcome in df.columns) or (args.time and args.event)))
    cot_hb_so = [c.strip() for c in args.hiep_bien_so.split(",") if c.strip()]
    if co_mo_hinh:
        loi_khai = [NM.loi_khai_nhom(df[args.group], args.group, args.kieu_nhom, args.don_vi_phoi_nhiem,
                                     bool(args.cox_nhieu_nhanh)),
                    NM.loi_khai_hiep_bien(NM.hiep_bien_chua_khai(
                        df, covariates, [c.strip() for c in args.hiep_bien_phan_loai.split(",")], cot_hb_so))]
        for cau in filter(None, loi_khai):
            print(f"✗ DỪNG: {cau}")
        if any(loi_khai):
            sys.exit(1)

    # mã 9 «không phân loại được», «không trả lời» bị đếm là đạt ngưỡng hoặc bị tính như điểm số (27/12/2026) — cùng
    # luật với kiểm đặc tả
    ts_ma = {**{k: getattr(args, k) for k in ("ty_le", "nguong_ty_le", "loc", "outcome", "outcome_type", "group",
                                              "don_vi_phoi_nhiem", "kieu_nhom")}, "covariates": covariates,
             "hiep_bien_phan_loai": [c.strip() for c in args.hiep_bien_phan_loai.split(",")]}
    ma_bien = NM.ma_cua_bien(_thu_muc_de_tai(args.study), args.study)
    loi_ma = NM.loi_nguong(ts_ma, ma_bien) + NM.loi_ma_tinh_nhu_so(ts_ma, ma_bien)
    for cau in loi_ma:
        print(f"✗ DỪNG: {cau}")
    if loi_ma:
        sys.exit(1)

    # 1c. HIỆP BIẾN PHÂN LOẠI (F2, 14/11/2026): cột mã số khai phân loại ⇒ biến giả tường minh <cột>_<mã> (tham chiếu =
    # mã nhỏ nhất) dùng cho MỌI mô hình complete-case; MI nhận cột gốc + C(). Cầu nối SPSS/R dựng đúng các biến giả này.
    cot_phan_loai = [c.strip() for c in args.hiep_bien_phan_loai.split(",") if c.strip()]
    ngoai_cov = [c for c in cot_phan_loai if c not in covariates]
    if ngoai_cov:
        print(f"✗ DỪNG: --hiep-bien-phan-loai phải nằm trong --covariates: {', '.join(ngoai_cov)}")
        sys.exit(1)
    try:
        df, bien_gia = mo_rong_bien_gia(df, cot_phan_loai)
    except LoiBienPhanLoai as e:
        print(f"✗ DỪNG: hiệp biến phân loại — {e}")
        sys.exit(1)
    covariates_mh = mo_rong_hiep_bien(covariates, bien_gia)
    # biến nhóm phân loại: cùng cách mã hoá. SAP khai Cox chung mà lượt chạy còn mô hình của --outcome ⇒ mô hình đó cũng
    # coi nhóm là phân loại.
    nhom_gia = None
    if co_mo_hinh and (args.kieu_nhom == "phan_loai" or args.cox_nhieu_nhanh):
        try:
            df, bg_nhom = mo_rong_bien_gia(df, [args.group])
        except LoiBienPhanLoai as e:
            print(f"✗ DỪNG: biến nhóm phân loại — {e}")
            sys.exit(1)
        nhom_gia = bg_nhom[args.group]
        print(f"✓ Biến nhóm phân loại: {', '.join(nhom_gia['ten'])} (tham chiếu {nhom_gia['tham_chieu']})")
    bien_gia_mh = {**bien_gia, **({args.group: nhom_gia} if nhom_gia else {})}
    bo_ghep = (args.bo_ghep or "").strip() or None
    if bo_ghep and bo_ghep not in df.columns:
        print(f"✗ DỪNG: --bo-ghep «{bo_ghep}» không có trong dữ liệu.")
        sys.exit(1)
    bien_ghep = [c.strip() for c in (args.bien_ghep or "").split(",") if c.strip()]
    if [c for c in bien_ghep if c not in df.columns]:
        print(f"✗ DỪNG: --bien-ghep {[c for c in bien_ghep if c not in df.columns]} không có trong dữ liệu.")
        sys.exit(1)
    if [c for c in mat_theo_doi if c not in df.columns]:
        print(f"✗ DỪNG: --mat-theo-doi {[c for c in mat_theo_doi if c not in df.columns]} không có trong dữ liệu.")
        sys.exit(1)
    if [c for c in bien_phu_tro if c not in df.columns]:
        print(f"✗ DỪNG: --bien-phu-tro-gan {[c for c in bien_phu_tro if c not in df.columns]} không có trong dữ liệu.")
        sys.exit(1)
    # 1c'. MÃ 0/1 và MA TRẬN ĐỦ HẠNG (23/12/2026 — dau_vao_mo_hinh), trên đúng quần thể phân tích, trước mọi mô hình
    if co_mo_hinh:
        loi_dv = loi_dau_vao(df, args.outcome, args.outcome_type, args.group, covariates_mh,
                             args.event if args.time else "", nhom_gia, bo_ghep)
        for cau in loi_dv:
            print(f"✗ DỪNG: {cau}")
        if loi_dv:
            sys.exit(1)
    ten_bien_gia = {t for v in bien_gia_mh.values() for t in v["ten"]}
    if bien_gia:
        print("✓ Hiệp biến phân loại (biến giả, tham chiếu = mã nhỏ nhất): " + "; ".join(
            f"{c} → {', '.join(v['ten'])} (tham chiếu {v['tham_chieu']})" for c, v in bien_gia.items()))
    poisson = args.outcome_type == "poisson_pr"
    dem_co_ma = quy_tac_cum.get("kieu") == "luon_theo_cum"
    if dem_co_ma and (not poisson or args.ty_le):  # các hàm khác đếm mọi cụm (gồm người thiếu mã) ⇒ KTC hẹp giả
        print("✗ DỪNG: quy tắc cụm «luon_theo_cum» chỉ áp cho mô hình poisson_pr, không kèm --ty-le.")
        sys.exit(1)

    def ke_hoach_gan(cot: list) -> tuple:
        """(kế hoạch gán theo nhánh của biến phái sinh, lý do không đọc được nhánh)."""
        try:
            return BPS.ke_hoach_gan_thu_dong(_thu_muc_de_tai(args.study), args.study, cot, df.columns), ""
        except (BPS.KhongDoDuoc, BPS.TuChoi, BPS.LoiCongThuc, OSError) as e:
            return None, (f"không đọc được nhánh của biến phái sinh ({e}) — biến phái sinh còn thiếu được gán trực "
                          "tiếp")

    vars_for_t1 = ([v.strip() for v in args.vars.split(",") if v.strip()]
                   or [c for c in df.columns if c not in [args.group, args.outcome] and c not in ten_bien_gia])

    # 2. Output dir
    out_dir = _thu_muc_de_tai(args.study)
    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = out_dir / f"{args.gate}"
    cach_gan_mi = ({"cach_gan": args.cach_gan, "tep_script_gan": out_dir / f"{args.gate}_gan_da_tri.R"}
                   if args.cach_gan else {})  # 29/12/2026: chỉ truyền khi SAP khai cách gán

    summary = {
        "study": args.study, "gate": args.gate,
        "generated": datetime.now().isoformat(),
        "data_source": str(args.data),
        "data_lock": {
            "manifest": str(_data_lock_manifest_path(args.study)),
            "locked_dataset_path": data_lock_manifest.get("locked_dataset_path"),
            "sha256": data_lock_manifest.get("sha256"),
            # 05/12/2026 (G6-AUTO-14, NTC-G6-1): sha256 ĐO LẠI trên chính tệp vừa đọc — bằng chứng độc lập với bản chép
            # manifest; cổng G6 so ba bên (đo lúc chạy · manifest hiện hành · tệp khoá đo lại khi chấm).
            "sha256_do_luc_chay": _sha256_file(Path(args.data)),
            "lock_date": data_lock_manifest.get("lock_date"),
            "approved_by": data_lock_manifest.get("approved_by"),
            "sap_version": data_lock_manifest.get("sap_version"),
        },
        "n_total": len(df),
        "khoa_g4": khoa_g4,
        "disclaimer": "Cần bác sĩ kiểm chứng."
    }
    if thong_tin_phai_sinh:
        summary["bien_phai_sinh"] = thong_tin_phai_sinh  # cầu nối SPSS/R tự tính lại ĐỘC LẬP từ cùng công thức
    # ĐẶC TẢ phân tích đúng như lượt chạy này (14/11/2026) — để tools/cau_noi_spss.py sinh cú pháp SPSS khớp TỪNG biến
    # và đối chiếu kết quả bằng phần mềm thứ hai, không bắt người dùng khai lại tham số.
    summary["dac_ta_phan_tich"] = {
        "outcome": args.outcome, "group": args.group, "covariates": covariates,
        "outcome_type": args.outcome_type, "time": args.time, "event": args.event,
        "cot_cum": (args.cot_cum or "").strip() or None,
        "don_vi_phoi_nhiem": args.don_vi_phoi_nhiem,  # OR cho MỖI k đơn vị (C1a: 15 phút) — SPSS phải chia cùng k
        # F2: biến giả của hiệp biến phân loại — cầu nối SPSS/R dựng ĐÚNG các mức này (tên hệ số trùng nhau)
        "hiep_bien_phan_loai": bien_gia,
        # 23/12/2026: cách coi biến mã số nhiều mức — cổng G6 nhận ra tóm tắt sinh trước luật nhờ thiếu `so_muc_nhom`;
        # `nhom_phan_loai` {tham_chieu, muc, ten} cho cầu nối SPSS/R dựng cùng biến giả. Ba khoá sau chỉ ghi khi có khai
        **({"so_muc_nhom": len(NM.muc_quan_sat(df[args.group])[0])} if co_mo_hinh else {}),
        **({"kieu_nhom": args.kieu_nhom} if args.kieu_nhom else {}),
        **({"nhom_phan_loai": nhom_gia} if nhom_gia else {}),
        **({"hiep_bien_so": hb_so} if (hb_so := [c for c in cot_hb_so if c in covariates]) else {}),
        # F3: quần thể phân tích — cầu nối lọc y hệt (cùng biểu thức, cùng cột ngày)
        "loc": args.loc.strip() or None,
        "loc_cot_ngay": loc_cot_ngay,
        "hiep_bien_hang_sau_loc": hang_sau_loc,  # 16/11/2026: đã loại khỏi mô hình nhóm con (hằng sau lọc)
        # 22/11/2026 (việc G): tỷ lệ Wilson của Bảng 1b — cầu nối R tái lập đúng cột + ngưỡng SAP
        "ty_le": list(args.ty_le or []), "nguong_ty_le": args.nguong_ty_le,
        # 23/11/2026: phương pháp KTC hiệu số nguy cơ — cầu nối R/SPSS tính lại ĐÚNG phương pháp này
        "kc_hieu_so": args.kc_hieu_so,
        "bien_co_hiem": args.bien_co_hiem,  # 23/11/2026: phương pháp biến cố hiếm SAP §5 (khi rào EPV chặn)
        # 07/12/2026: cách xử lý vi phạm giả định SAP §5 định trước mà lượt chạy được giao (vết truy nguyên)
        "xu_ly_gia_dinh": sorted(xu_ly_gia_dinh_cli(args.xu_ly_gia_dinh)),
        **({"so_lap_nguong": args.so_lap_nguong} if args.so_lap_nguong else {}),
        "bo_ghep": (args.bo_ghep or "").strip() or None,  # 23/11/2026: mã bộ ghép ⇒ logistic có điều kiện
        # 23/11/2026: biến dùng để ghép — vào mô hình GÁN (không vào mô hình có điều kiện)
        "bien_ghep": [c.strip() for c in (args.bien_ghep or "").split(",") if c.strip()],
        **({"mat_theo_doi": mat_theo_doi} if mat_theo_doi else {}),
        **({"bien_phu_tro_gan": bien_phu_tro} if bien_phu_tro else {}),  # 22/12/2026, SAP §6: chỉ vào mô hình GÁN
        # 23/12/2026: quy tắc SAP mà cầu nối SPSS/R phải làm y hệt
        **({"bien_phu_tro_phan_loai": phu_tro_pl} if phu_tro_pl else {}),
        **({"n_imputations_theo_thieu": True} if args.n_imputations_theo_thieu else {}),
        **({"dich_mnar": dich_mnar} if dich_mnar else {}),
        **({"cach_gan": args.cach_gan} if args.cach_gan else {}),  # 29/12/2026, SAP §6: gán theo loại biến
        **({"nguong_do_lech": args.nguong_do_lech} if args.nguong_do_lech is not None else {}),
        **({"mau_so_toi_thieu": args.mau_so_toi_thieu} if args.mau_so_toi_thieu else {}),
        **({"mau_so_mo_ta": args.mau_so_mo_ta} if args.mau_so_mo_ta else {}),
        # 23/12/2026: cách tính của mô hình Cox — G6-AUTO-09 đối chiếu với hợp đồng SAP, cầu nối R/SPSS tính lại ĐÚNG
        # cách
        **({"trung_thoi_diem": args.trung_thoi_diem, "cox_nhieu_nhanh": args.cox_nhieu_nhanh}
           if args.time and args.event else {}),
    }
    if args.loc.strip():
        summary["loc"] = {"bieu_thuc": args.loc.strip(), "n_truoc": n_truoc_loc, "n_sau": len(df)}
    tu_doi_chung = dem_tu_doi_chung(df, bo_ghep, BTT.tu_doi_chung(GC.load_study_meta(_thu_muc_de_tai(args.study))))
    if tu_doi_chung:
        summary["tu_doi_chung"] = tu_doi_chung
        print(f"ℹ️  Mỗi {tu_doi_chung['nguoi']} tự đối chứng: {tu_doi_chung['n_nguoi']} {tu_doi_chung['nguoi']}, "
              f"{tu_doi_chung['n_dong']} {tu_doi_chung['dong']}.")
    ma_bang1 = cot_ma_bang1(df, bo_ghep, (args.cot_cum or "").strip() or None, bool(args.vars.strip()))

    # 3. Dữ liệu thiếu
    # SỬA 2026-09-03 (Workflow đối kháng đa-agent vòng 2, phát hiện MEDIUM+CRITICAL+
    # HIGH): 3 bước dưới đây (dữ liệu thiếu, Bảng 1, kết cục chính) trước đây gọi
    # TRỰC TIẾP không try/except — một lỗi CỤC BỘ (dataset rỗng, một nhóm mất 100%
    # dữ liệu ở MỘT biến/kết cục) sẽ giết TOÀN BỘ pipeline, kể cả các bước SAU đó
    # (Bảng 4/5, JSON summary) vốn không liên quan gì tới lỗi đó. Mỗi bước nay tự
    # bọc try/except CỤ THỂ cho lỗi ĐÃ BIẾT (ZeroDivisionError/ValueError) — không
    # nuốt lỗi LẠ (bare except) để không che mất bug thật khác.
    try:
        # 29/12/2026: biến giả do máy thêm ở bước 1c trống ở đúng những người biến gốc trống ⇒ không đếm, nếu không bản
        # thảo kể một biến định danh nhiều lần dưới mã «<biến>_2», «<biến>_3»
        miss = analyze_missingness(df.drop(columns=sorted(ten_bien_gia)))
    except (ZeroDivisionError, ValueError) as exc:
        miss = {"error": f"Lỗi tính dữ liệu thiếu: {exc}"}
    bpt = thieu_bien_phan_tich(df, [args.outcome, args.group, args.time, args.event, (args.cot_cum or "").strip(),
                                    *covariates, *(args.ty_le or [])])
    if bpt and not miss.get("error") and any(bpt[k] != miss[k] for k in ("n_complete_cases", "variables_with_missing")):
        # chỉ ghi khi KHÁC khối đếm trên cả tệp: khác số người đủ dữ liệu, hoặc (29/12/2026) tệp còn cột ngoài mô hình
        # có người thiếu — bản thảo chỉ kể biến của phân tích
        miss["bien_phan_tich"] = bpt
    summary["missing_data"] = miss
    if miss.get("error"):
        miss_txt = f"TÓM TẮT DỮ LIỆU THIẾU\n{'='*50}\nLỖI: {miss['error']}\n"
        print(f"✗ Phân tích dữ liệu thiếu THẤT BẠI: {miss['error']}")
    else:
        miss_txt = (
            f"TÓM TẮT DỮ LIỆU THIẾU\n{'='*50}\n"
            f"Tổng n = {miss['n_total']} | Hoàn chỉnh = {miss['n_complete_cases']} ({miss['pct_complete']}%)\n"
            f"Khuyến nghị: {miss['recommendation']}\n"
        )
        if miss["variables_with_missing"]:
            miss_txt += "\nChi tiết:\n"
            for col, info in miss["variables_with_missing"].items():
                miss_txt += f"  {col}: {info['n_missing']} thiếu ({info['pct']}%)\n"
        print(f"✓ Phân tích dữ liệu thiếu: {miss['pct_complete']}% hoàn chỉnh")
    (prefix.parent / f"{args.gate}_missing_data_summary.txt").write_text(miss_txt, encoding="utf-8", newline="\n")

    bien_dem = KTG.bien_so_dem(out_dir, args.study)
    # 4. Bảng 1 — phơi nhiễm liên tục (nhiều giá trị, vd thời gian chờ) không làm biến phân nhóm được
    bo_ngoai: dict = {}
    if not args.vars.strip():
        vars_for_t1, bo_ngoai = bo_ngoai_bang1(df, vars_for_t1, out_dir)
        if bo_ngoai:
            print(f"ℹ️  Bảng 1: bỏ {len(bo_ngoai)} cột không phải đặc điểm lúc vào nghiên cứu: "
                  f"{', '.join(list(bo_ngoai)[:8])}{'…' if len(bo_ngoai) > 8 else ''}")
    if design_code == "case_control" and args.outcome_type != "ordinal" and args.group and args.outcome:
        theo_benh = theo_tinh_trang_benh(
            df, args.outcome, args.group, bien_bang1_mo_ta(df, vars_for_t1, (args.group, args.outcome, *ma_bang1)),
            ghep_ca_the=bool(bo_ghep), nguong_do_lech=args.nguong_do_lech, tu_doi_chung=tu_doi_chung,
            kiem_dinh_nen=sap_dinh_kiem_nen(args.study))
        if theo_benh:
            summary["theo_benh"] = theo_benh
    phoi_nhiem_lien_tuc = bool(args.group and args.group in df.columns and phoi_nhiem_khong_chia_cot(
        df[args.group], args.outcome_type, co_mo_hinh, args.kieu_nhom == "phan_loai" or bool(args.cox_nhieu_nhanh)))
    if phoi_nhiem_lien_tuc:
        print(f"ℹ️  Bảng 1: không chia nhóm theo «{args.group}» ({df[args.group].nunique()} giá trị — biến liên tục).")
        # 22/12/2026 (diễn tập C1a): phơi nhiễm liên tục ⇒ Bảng 1 MỘT nhóm, không phải «không có Bảng 1». Đặc tả không
        # khai `vars` thì mô tả phơi nhiễm và các hiệp biến của mô hình, không đổ mọi cột của tệp vào bảng.
        if not args.vars.strip():
            vars_for_t1 = [args.group, *[c for c in covariates if c != args.group]]
    if args.group and args.group in df.columns and not phoi_nhiem_lien_tuc:
        try:
            # 22/11/2026 (bản thảo G7 RCT giả lập): nhánh CÓ nhóm so sánh từng đưa nguyên `vars_for_t1` (mọi cột khi
            # không khai --vars) vào Bảng 1 ⇒ hàng `record_id`, `ngay_ngau_nhien` lọt vào bảng đặc điểm nền bản thảo.
            # Cùng bộ lọc với nhánh một nhóm: bỏ định danh, ngày, văn bản tự do, cột rỗng.
            bien_t1 = bien_bang1_mo_ta(df, vars_for_t1, (args.group, args.outcome, *ma_bang1))
            bo_t1 = [c for c in vars_for_t1 if c not in bien_t1 and c not in (args.group, args.outcome)]
            if bo_t1:
                print(f"ℹ️  Bảng 1: bỏ {len(bo_t1)} cột định danh/ngày/văn bản tự do/rỗng: {', '.join(bo_t1[:8])}")
            la_rct = design_code == "rct"
            t1 = table1_descriptive(df, args.group, bien_t1, nguong_do_lech=args.nguong_do_lech, bien_dem=bien_dem,
                                    kiem_dinh_nen=not la_rct and sap_dinh_kiem_nen(args.study),
                                    ly_do_khong_kiem=KHONG_KIEM_DINH_NEN_RCT if la_rct else KHONG_KIEM_DINH_NEN_SAP)
            t1["bo_ngoai"] = bo_ngoai
            if bo_ghep:  # phép kiểm hai mẫu độc lập bỏ qua bộ ghép (cùng lý do với `theo_tinh_trang_benh`)
                for r in t1["rows"]:
                    r.pop("p", None)
                    r["test"] = ly_do_khong_kiem_ghep(tu_doi_chung)
            t1_txt = format_table1_text(t1)
            if tu_doi_chung:
                t1_txt += (f"\nĐơn vị của bảng: {tu_doi_chung['dong']} ({tu_doi_chung['n_dong']} "
                           f"{tu_doi_chung['dong']} của {tu_doi_chung['n_nguoi']} {tu_doi_chung['nguoi']})")
            summary["table1"] = bang1_cho_tom_tat(t1)
            print(f"✓ Bảng 1: {len(t1['rows'])} biến, {len(t1['groups'])} nhóm")
        except (ZeroDivisionError, ValueError) as exc:
            t1_txt = f"BẢNG 1 — ĐẶC ĐIỂM MẪU\nLỖI: {exc}\n[CẦN BIOSTATISTICIAN XÁC NHẬN]"
            summary["table1"] = {"error": str(exc)}
            print(f"✗ Bảng 1 THẤT BẠI: {exc}")
        (prefix.parent / f"{args.gate}_table1_descriptive.txt").write_text(t1_txt, encoding="utf-8", newline="\n")
    elif not args.group or phoi_nhiem_lien_tuc:
        # 17/11/2026: thiết kế MÔ TẢ (không có nhóm so sánh — vd cắt ngang ước lượng tỷ lệ) từng không có Bảng 1 nào ⇒
        # G7 không chép được đặc điểm mẫu, bản thảo chỉ còn ô trống. Nay một nhóm «Toàn bộ», không kiểm định.
        try:
            nhom_t1 = nhom_phan_bo_bang1(df, out_dir) if design_code == "rct" and not args.group else None
            df_t1 = df if nhom_t1 else df.assign(_nhom_bang1=NHOM_TOAN_BO)
            bien_t1 = bien_bang1_mo_ta(df, vars_for_t1, (args.outcome, nhom_t1, *ma_bang1))
            t1 = table1_descriptive(df_t1, nhom_t1 or "_nhom_bang1", bien_t1, kiem_dinh_nen=not nhom_t1,
                                    nguong_do_lech=args.nguong_do_lech, bien_dem=bien_dem)
            t1["bo_ngoai"], t1["bien_nhom"] = bo_ngoai, nhom_t1
            t1["tu_khai"] = bool(args.vars)  # 25/12/2026: biến do đặc tả khai là kết quả đã hứa, bản thảo phải in
            t1_txt = format_table1_text(t1)
            summary["table1"] = bang1_cho_tom_tat(t1)
            # 22/12/2026: biến SAP đã khai cho Bảng 1 mà không vào bảng thì nói tên, không bỏ im lặng
            thieu_t1 = [c for c in vars_for_t1 if c not in bien_t1 and c not in (args.outcome, *ma_bang1)] \
                if args.vars.strip() else []
            if thieu_t1:
                t1_txt += ("\n⚠ Biến SAP khai cho Bảng 1 nhưng KHÔNG vào bảng (vắng cột, cột rỗng, định danh, ngày "
                           f"tháng hoặc văn bản tự do): {', '.join(thieu_t1)}")
                summary["table1"]["bien_khai_khong_vao_bang"] = thieu_t1
                print(f"⚠ Bảng 1: biến đã khai nhưng không vào bảng: {', '.join(thieu_t1)}")
            print(f"✓ Bảng 1 (mô tả, {'theo nhóm phân bổ «' + nhom_t1 + '»' if nhom_t1 else 'một nhóm'}): "
                  f"{len(t1['rows'])} biến")
        except (ZeroDivisionError, ValueError) as exc:
            t1_txt = f"BẢNG 1 — ĐẶC ĐIỂM MẪU\nLỖI: {exc}\n[CẦN BIOSTATISTICIAN XÁC NHẬN]"
            summary["table1"] = {"error": str(exc)}
            print(f"✗ Bảng 1 THẤT BẠI: {exc}")
        (prefix.parent / f"{args.gate}_table1_descriptive.txt").write_text(t1_txt, encoding="utf-8", newline="\n")

    cot_cum = args.cot_cum.strip() or None
    if cot_cum and cot_cum not in df.columns:
        print(f"✗ DỪNG: không có cột cụm «{cot_cum}» trong dữ liệu.")
        sys.exit(1)
    cot_cum_khai = cot_cum
    if cot_cum and quy_tac_cum:  # 22/12/2026: quyết định MỘT lần trên quần thể phân tích, trước khi bỏ ca thiếu
        df, cot_cum, nk_cum = PSB.ap_quy_tac_cum(df, cot_cum, quy_tac_cum)
        summary["quy_tac_cum"] = nk_cum
        if args.time and args.event and nk_cum["kich_hoat"]:
            nk_cum["sai_so_chuan"] = "sandwich ở cấp người bệnh (Lin–Wei)"
        # cầu nối SPSS/R chạy ĐÚNG cột cụm hiệu lực và cho người thiếu mã một cụm riêng y hệt
        summary["dac_ta_phan_tich"]["cot_cum"] = cot_cum
        if cot_cum and nk_cum["so_thieu_ma"] and quy_tac_cum.get("thieu_ma"):
            summary["dac_ta_phan_tich"]["cum_thieu_ma"] = quy_tac_cum["thieu_ma"]
        print(f"{'⚠' if nk_cum['kich_hoat'] else '✓'} {PSB.dong_quy_tac_cum(nk_cum)}")
    if args.time and args.event and cot_cum and quy_tac_cum and PSB.la_quy_tac_moi_so_cum(quy_tac_cum):
        # quy tắc «luôn theo cụm» đổi hệ số chỉnh và phân phối t theo số cụm; Cox theo Lin–Wei không có phần đó
        print("✗ DỪNG: quy tắc cụm «luôn theo cụm» của SAP chưa có cách tính cho mô hình Cox [CẦN THỐNG KÊ VIÊN]")
        sys.exit(1)
    # SAP: ít cụm ⇒ sai số vững ở cấp người bệnh; ghi lại để cầu nối SPSS/R chạy đúng phương sai đó
    vung_ca_nhan_cox = bool(args.time and args.event and cot_cum_khai and not cot_cum)
    if vung_ca_nhan_cox:
        summary["dac_ta_phan_tich"]["cox_cap_nguoi"] = True
    if cot_cum_khai and args.outcome and args.outcome in df.columns:
        # 23/12/2026: người thiếu mã (mỗi người một cụm khi tính phương sai) không phải cụm thật ⇒ không vào ICC
        that = ~df[cot_cum_khai].astype(str).str.startswith(PSB.TIEN_TO_THIEU_MA) if dem_co_ma else slice(None)
        ic = icc_cum(df.loc[that], args.outcome, cot_cum_khai)
        summary["icc_cluster"] = ic
        (prefix.parent / f"{args.gate}_icc_cluster.txt").write_text(format_icc_text(ic), encoding="utf-8",
                                                                     newline="\n")
        print(f"✓ ICC theo cụm «{cot_cum_khai}»: {ic.get('icc', ic.get('error'))}")
        if cot_cum and args.outcome_type != "ordinal":
            print("⚠ --cot-cum: Bảng 2 có thêm dòng ước lượng thô hiệu chỉnh cụm; Bảng 4 (đa biến) và Bảng 5 (MI) "
                  "dùng SE hiệu chỉnh cụm; p Chi-square/t-test của Bảng 2 vẫn giả định độc lập — không dùng làm "
                  "kết quả chính [CẦN THỐNG KÊ VIÊN].")

    if args.ty_le:
        ds_ty_le = [ty_le_wilson_cum(df, c, args.nguong_ty_le, cot_cum, args.mau_so_toi_thieu, args.mau_so_mo_ta)
                    for c in args.ty_le]
        try:
            them_thuoc_dien(ds_ty_le, df, BPS.doc_danh_muc_tu_dien(out_dir, args.study).nhanh)
        except (BPS.KhongDoDuoc, BPS.TuChoi, BPS.LoiCongThuc, OSError):
            pass  # không đọc được từ điển: tỷ lệ giữ nguyên, bản thảo dùng số người chung làm mẫu số
        summary["ty_le"] = ds_ty_le
        (prefix.parent / f"{args.gate}_table1b_proportions.txt").write_text(
            format_ty_le_text(ds_ty_le), encoding="utf-8", newline="\n")
        print(f"✓ Tỷ lệ + KTC Wilson cho {len(ds_ty_le)} cột" + (f" (hiệu chỉnh cụm «{cot_cum}»)" if cot_cum else ""))

    # F17 (16/10/2026, diễn tập C1a): kết cục thứ tự mà thiếu --group thì mô hình chính KHÔNG chạy — bản cũ vẫn in
    # «HOÀN THÀNH» và tóm tắt G6 không có ước lượng nào, bản thảo G7 lặng lẽ còn ô trống. Nói rõ + ghi vào tóm tắt.
    canh_bao_thieu_phoi_nhiem(args.outcome_type, args.outcome, args.group, summary)
    # 5'. Kết cục THỨ TỰ (proportional odds) — nhánh riêng, thêm 2026-09-28 (N1)
    if args.outcome_type == "ordinal" and args.outcome and args.group:
        missing_cols = [c for c in (args.outcome, args.group) if c not in df.columns]
        if missing_cols:
            print(f"✗ DỪNG: thiếu cột {missing_cols} cho hồi quy thứ tự.")
            sys.exit(1)
        df_mh = ap_don_vi_phoi_nhiem(df, args.group, args.don_vi_phoi_nhiem)
        od = ordinal_model(df_mh, args.outcome, args.group, covariates_mh, cot_cum,
                           or_tung_nguong={"so_lap": args.so_lap_nguong, "hat_giong": args.hat_giong}
                           if "or_tung_nguong" in xu_ly_gia_dinh_cli(args.xu_ly_gia_dinh) else None,
                           po_tung_phan="partial_po" in xu_ly_gia_dinh_cli(args.xu_ly_gia_dinh), nhom_gia=nhom_gia)
        if args.don_vi_phoi_nhiem:
            od["don_vi_phoi_nhiem"] = {"cot": args.group, "don_vi": args.don_vi_phoi_nhiem,
                                       "dien_giai": f"OR cho MỖI {args.don_vi_phoi_nhiem:g} đơn vị «{args.group}»"}
        (prefix.parent / f"{args.gate}_table4_ordinal.txt").write_text(format_ordinal_text(od), encoding="utf-8",
                                                                        newline="\n")
        summary["ordinal"] = od
        dau = "✗" if "error" in od else ("⚠" if od.get("khong_hoi_tu") else "✓")
        print(f"{dau} Hồi quy thứ tự: {od.get('error') or str(od.get('n')) + ' quan sát'}")
        lh = linear_hc3(df_mh, args.outcome, args.group, covariates_mh, cot_cum, nhom_gia=nhom_gia)
        (prefix.parent / f"{args.gate}_table6_sensitivity_linear.txt").write_text(
            format_hc3_text(lh), encoding="utf-8", newline="\n")
        summary["sensitivity_linear"] = lh
        print(f"✓ Nhạy cảm OLS ({lh.get('cov_type', '?')})" if "error" not in lh else f"✗ {lh['error']}")
        if df[[args.outcome, args.group] + [c for c in covariates if c in df.columns]].isna().any().any():
            summary["multiple_imputation"] = {"skipped": True,
                                              "reason": "MI chưa hỗ trợ kết cục thứ tự — complete-case "
                                                        "[CẦN THỐNG KÊ VIÊN nếu tỷ lệ thiếu đáng kể]"}
            print("ℹ️  Multiple imputation: chưa hỗ trợ kết cục thứ tự — đang dùng complete-case.")
        (prefix.parent / f"{args.gate}_analysis_syntax.R").write_text(
            generate_r_script_ordinal(args.study, args.gate, args.outcome, args.group, covariates, cot_cum,
                                      list(bien_gia_mh)),
            encoding="utf-8", newline="\n")
        print("✓ Script R (thứ tự) tái lặp đã tạo")

    # 22/11/2026: --don-vi-phoi-nhiem áp cho MỌI mô hình (Poisson/logistic/tuyến tính/Cox/MI), không riêng nhánh thứ
    # tự — định nghĩa thay thế SAP §9 «phơi nhiễm liên tục, mỗi 1 SD» (chay_sap_g6 tính SD) cần đúng đơn vị ở mọi họ.
    if (args.don_vi_phoi_nhiem and args.outcome_type != "ordinal" and args.group
            and args.group in df.columns):
        df = ap_don_vi_phoi_nhiem(df, args.group, args.don_vi_phoi_nhiem)
        summary["don_vi_phoi_nhiem_ap"] = {"cot": args.group, "don_vi": args.don_vi_phoi_nhiem,
                                           "dien_giai": f"hiệu ứng cho MỖI {args.don_vi_phoi_nhiem:g} đơn vị "
                                                        f"«{args.group}»"}
    # 5. Kết cục chính
    if args.outcome_type != "ordinal" and args.outcome and args.group and args.outcome in df.columns:
        so_nhom = int(df[args.group].dropna().nunique()) if args.group in df.columns else 0
        # 30/12/2026: kết cục «trong 3 năm» mà người không có biến cố chưa được theo dõi tới mốc ⇒ nêu số, không NNT
        theo_doi_moc = None
        if design_code in THIET_KE_NGUY_CO_TICH_LUY and not args.time:
            theo_doi_moc = KTG.theo_doi_toi_moc(df, args.outcome, args.group, covariates_mh,
                                                KTG.nhan_bien(out_dir, args.study), cot_cum)
        if theo_doi_moc:
            summary["theo_doi_toi_moc"] = theo_doi_moc
            if theo_doi_moc.get("canh_bao"):
                print(f"⚠ {theo_doi_moc['canh_bao']}.")
        try:
            if so_nhom != 2:
                # F3 (14/11/2026): phơi nhiễm LIÊN TỤC/nhiều mức — so sánh thô HAI nhóm không có nghĩa; bỏ CÓ CHỦ ĐÍCH
                # (trước đây ghi «lỗi» và cầu nối SPSS từ chối cả cú pháp). Ước lượng nằm ở mô hình đa biến.
                res = {"skipped": True, "reason": f"biến nhóm «{args.group}» có {so_nhom} mức — không so sánh thô "
                                                  "hai nhóm (phơi nhiễm liên tục/nhiều mức); xem mô hình đa biến"}
            else:
                res = compare_primary_outcome(df, args.outcome, args.group,
                                              "binary" if poisson else args.outcome_type, cot_cum,
                                              kc_hieu_so_pp=args.kc_hieu_so, dem_cum_co_ma=dem_co_ma)
                if design_code == "case_control":
                    res = bo_hieu_so_benh_chung(res)
                    phoi_nhiem = (summary.get("theo_benh") or {}).get("phoi_nhiem")
                    if phoi_nhiem and not res.get("error"):
                        res["phoi_nhiem_theo_benh"] = phoi_nhiem
                elif (design_code in THIET_KE_NGUY_CO_TICH_LUY and hypothesis_type not in GIA_THUYET_SO_VOI_BIEN
                      and not bien_the_g1):
                    # 05/12/2026 Đ6: NNT có nguồn trong tệp kết quả — chỉ thiết kế song song chuẩn, giả thuyết vượt
                    # trội. Không kém hơn/tương đương: độ lớn lâm sàng so với BIÊN đã khoá ở G3
                    # (interpret_hypothesis_type), NNT không phải thước đo của khung đó.
                    res = them_nnt(res)
                    res = KTG.bo_nnt(res, theo_doi_moc)
                if bo_ghep and not res.get("error"):
                    res["ghep_ca_the"] = GHI_CHU_OR_THO_GHEP_CA_THE
                    if tu_doi_chung:
                        res["tu_doi_chung"] = {k: tu_doi_chung[k] for k in ("nguoi", "dong", "ca", "chung")}
        except (ZeroDivisionError, ValueError) as exc:
            res = {"error": f"Lỗi tính kết cục chính: {exc}",
                   "note": "[CẦN BIOSTATISTICIAN — kiểm tra dữ liệu]"}
        hypothesis_interp = interpret_hypothesis_type(res, hypothesis_type, hypothesis_margin)
        res_txt = format_outcome_text(res, args.outcome, hypothesis_interp)
        if res.get("hieu_so_khong_ap_dung"):
            res_txt = res_txt.rstrip("\n") + f"\n  Hiệu số nguy cơ: không báo — {res['hieu_so_khong_ap_dung']}\n"
        if dong_nnt(res):
            res_txt = res_txt.rstrip("\n") + "\n" + dong_nnt(res)
        if res.get("risk_diff_it_bien_co"):
            x = res["risk_diff_it_bien_co"]
            res_txt = res_txt.rstrip("\n") + (f"\n  ⚠ {x['ghi_chu']}: {x['newcombe_ci_95'][0]}–"
                                              f"{x['newcombe_ci_95'][1]}\n")
        if nhom_ten := KTG.nhan_nhom(out_dir, args.study, args.group):
            summary["nhan_nhom"] = nhom_ten
            res_txt = res_txt.rstrip("\n") + (f"\n  Mã nhóm ({nhom_ten['nhan']}): "
                                              + "; ".join(f"{k} = {v}" for k, v in nhom_ten["muc"].items()) + "\n")
        if dong_td := KTG.dong_theo_doi(theo_doi_moc):
            res_txt = "\n".join([res_txt.rstrip("\n"), *dong_td]) + "\n"
        if res.get("ghep_ca_the"):
            res_txt = res_txt.rstrip("\n") + f"\n  Ghép cặp cá thể: {res['ghep_ca_the']}\n"
        (prefix.parent / f"{args.gate}_table2_main_outcome.txt").write_text(res_txt, encoding="utf-8", newline="\n")
        summary["primary_outcome"] = res
        if bien_the_g1 == "crossover":
            # 05/12/2026: thử nghiệm bắt chéo — kết cục ở từng giai đoạn của từng trình tự (CONSORT crossover 2019 17a)
            _bc = bat_cheo_theo_giai_doan(df, args.outcome, args.group, thong_tin_phai_sinh)
            if _bc:
                summary["bat_cheo_theo_giai_doan"] = _bc
        if hypothesis_interp:
            summary["hypothesis_interpretation"] = hypothesis_interp
        if res.get("error"):
            print(f"✗ Kết cục chính THẤT BẠI: {res['error']}")
        elif res.get("skipped"):
            print(f"ℹ️  Kết cục chính: {res['reason']}")
        else:
            print(f"✓ Kết cục chính ({res.get('outcome_type','')}): {p_lien_dong(res.get('p_value', '?'))}")
        # SỬA 2026-07-24 (vòng lặp vòng 22): dùng .get("note") thay vì
        # .get("hypothesis_type") — xem chú thích tương ứng trong format_outcome_text().
        if hypothesis_interp.get("note"):
            print(f"  ℹ️  Diễn giải {hypothesis_type}: xem {args.gate}_table2_main_outcome.txt")

        # 6. Đa biến — Poisson vững (F2) thay logistic khi SAP khai PR
        if poisson:
            mv = poisson_pr_model(df, args.outcome, args.group, covariates, bien_gia_mh, cot_cum,
                                  dem_cum_co_ma=dem_co_ma)
            mv["ten_ty_so"] = ten_ty_so_poisson(design_code)
            _gan_tuyen_tinh(mv, df, args, nhom_gia, covariates_mh, ten_bien_gia, "poisson", cot_cum)
            if dem_co_ma:
                PSB.danh_dau_chi_mo_ta(summary["quy_tac_cum"], mv)
            (prefix.parent / f"{args.gate}_table4_poisson_pr.txt").write_text(
                format_poisson_text(mv, design_code), encoding="utf-8", newline="\n")
            summary["poisson_pr"] = mv
        else:
            # 23/11/2026: bệnh–chứng ghép cặp CÁ THỂ (đặc tả khai mã bộ ghép) ⇒ hồi quy logistic có điều kiện theo bộ
            # ghép — SAP §4 họ `logistic_dk`; G6-AUTO-09 (lượt chạy) đối chiếu họ đã chạy với SAP.
            if bo_ghep:
                mv = conditional_logit_model(df, args.outcome, args.group, covariates_mh, bo_ghep, nhom_gia=nhom_gia)
                if tu_doi_chung:  # tên của bộ ghép và của dòng dữ liệu, để bảng nói «298 người bệnh», «894 cửa sổ»
                    mv |= {"ten_bo": tu_doi_chung["nguoi"], "ten_dong": tu_doi_chung["dong"]}
            else:
                mv = multivariate_model(df, args.outcome, args.group, covariates_mh, args.outcome_type, cot_cum,
                                        nhom_gia=nhom_gia)
                if mv.get("model") == "logistic":
                    _gan_tuyen_tinh(mv, df, args, nhom_gia, covariates_mh, ten_bien_gia, "logistic", cot_cum)
            mv_txt = format_multivariate_text(mv)
            (prefix.parent / f"{args.gate}_table4_multivariate.txt").write_text(mv_txt, encoding="utf-8",
                                                                                 newline="\n")
            summary["multivariate"] = mv
            # 23/11/2026: rào EPV chặn hồi quy logistic ⇒ chạy ĐÚNG phương pháp biến cố hiếm SAP §5 khai (không để bảng
            # đa biến trống im lặng). Không khai ⇒ giữ cảnh báo; G6-AUTO-09 chặn khi SAP có khai mà lượt chạy thiếu.
            if mv.get("rao_epv") and args.bien_co_hiem:
                # 23/11/2026: ghép cặp cá thể ⇒ CHỈ phương pháp có điều kiện (firth_dk); không điều kiện ⇒ báo lỗi
                if bo_ghep and args.bien_co_hiem == "firth_dk":
                    bch = firth_conditional_logit_model(df, args.outcome, args.group, covariates_mh, bo_ghep,
                                                        nhom_gia=nhom_gia)
                    bch = them_tho_firth_dk(bch, df, args.outcome, args.group, covariates_mh, bo_ghep, nhom_gia)
                    if tu_doi_chung:
                        bch |= {"ten_bo": tu_doi_chung["nguoi"], "ten_dong": tu_doi_chung["dong"]}
                elif bo_ghep or args.bien_co_hiem == "firth_dk":
                    bch = {"phuong_phap": args.bien_co_hiem, "ten": BIEN_CO_HIEM_G6[args.bien_co_hiem],
                           "error": LOI_BIEN_CO_HIEM_GHEP_CA_THE if bo_ghep else LOI_FIRTH_DK_KHONG_BO_GHEP}
                elif args.bien_co_hiem == "firth":
                    bch = firth_logistic_model(df, args.outcome, args.group, covariates_mh, cot_cum,
                                               nhom_gia=nhom_gia)
                elif args.bien_co_hiem == "firth_bootstrap_cum":
                    # 30/11/2026: hạt giống SAP (--hat-giong) cho MỌI thủ tục ngẫu nhiên; kế hoạch lấy mẫu lại cho R
                    bch = firth_bootstrap_cum_model(
                        df, args.outcome, args.group, covariates_mh, cot_cum, so_lap=args.so_lap_bootstrap,
                        hat_giong=args.hat_giong,
                        tep_ke_hoach=prefix.parent / f"{args.gate}_firth_bootstrap_ke_hoach.csv", nhom_gia=nhom_gia)
                else:
                    bch = mo_ta_bien_co_hiem(df, args.outcome, args.group)
                bch["ly_do"] = mv.get("warning")
                summary["bien_co_hiem"] = bch
                mv["thay_the_theo_sap"] = "bien_co_hiem"
                (prefix.parent / f"{args.gate}_table4b_bien_co_hiem.txt").write_text(
                    format_bien_co_hiem_text(bch), encoding="utf-8", newline="\n")
                print(f"✗ Biến cố hiếm (rào EPV): {bch['error']}" if bch.get("error")
                      else f"✓ Biến cố hiếm (rào EPV) — theo SAP §5: {bch.get('ten')}")
        if mv.get("error"):
            print(f"✗ Mô hình đa biến: {mv['error']}")
        elif mv.get("khong_hoi_tu") or mv.get("convergence") is False:
            print(f"⚠ Mô hình đa biến: {mv.get('model','?')} ({mv.get('n','?')} quan sát) — "
                  f"{DONG_KHONG_HOI_TU}")
        else:
            print(f"✓ Mô hình đa biến: {mv.get('model','?')} ({mv.get('n','?')} quan sát)")

        # 6a. Multiple imputation (chỉ khi biến phân tích có dữ liệu thiếu) — vá 2026-07-15
        # 22/11/2026: biến phái sinh có cột nguồn chỉ áp cho nhóm con (Branching Logic của từ điển đề tài) ⇒ gán cột
        # nguồn trong đúng nhóm con rồi tính lại (BPS.ke_hoach_gan_thu_dong). Không đọc được từ điển ⇒ ghi lý do.
        gan_thu_dong, ly_do_khong_nhanh = ke_hoach_gan([args.outcome, args.group, *covariates, *bien_phu_tro])
        mi = multiple_imputation_model(df, args.outcome, args.group, covariates,
                                        args.outcome_type, args.n_imputations, cot_cum, bien_gia_mh, gan_thu_dong,
                                        bo_ghep=bo_ghep, bien_ghep=bien_ghep, hat_giong=args.hat_giong,
                                        bien_phu_tro=bien_phu_tro, bien_phu_tro_phan_loai=phu_tro_pl,
                                        theo_ty_le_thieu=args.n_imputations_theo_thieu, dich_mnar=dich_mnar or None,
                                        **cach_gan_mi, dem_cum_co_ma=dem_co_ma, mat_theo_doi=mat_theo_doi)
        if dem_co_ma:
            PSB.danh_dau_chi_mo_ta(summary["quy_tac_cum"], mi)
        if ly_do_khong_nhanh and not mi.get("skipped"):
            mi.setdefault("canh_bao", []).append(ly_do_khong_nhanh)
        if poisson:
            mi["ten_ty_so"] = ten_ty_so_poisson(design_code)
        summary["multiple_imputation"] = mi
        if mi.get("skipped"):
            print(f"ℹ️  Multiple imputation: bỏ qua ({mi['reason']})")
        elif "error" in mi:
            print(f"✗ Multiple imputation: {mi['error']}")
        else:
            mi_txt = format_mi_text(mi, mv)
            (prefix.parent / f"{args.gate}_table5_multiple_imputation.txt").write_text(
                mi_txt, encoding="utf-8", newline="\n")
            dau_mi = "⚠" if mi.get("khong_hoi_tu") else "✓"
            print(f"{dau_mi} Multiple imputation (m={mi['n_imputations']}): "
                  f"{mi['n_missing_rows']}/{mi['n_total']} hàng thiếu được impute")
            if mi.get("khong_hoi_tu"):
                print(f"  {DONG_KHONG_HOI_TU}")

        # 7. Script R tái lặp
        r_script = generate_r_script(args.study, args.gate, args.outcome,
                                      args.group, covariates, args.outcome_type, cot_cum, list(bien_gia_mh), mi,
                                      hat_giong=args.hat_giong)
        (prefix.parent / f"{args.gate}_analysis_syntax.R").write_text(r_script, encoding="utf-8", newline="\n")
        print("✓ Script R tái lặp đã tạo")

    # 5b/6b/7b. Thiết kế sống còn (Cox PH + Kaplan-Meier) — vá 2026-07-15
    if args.time and args.event:
        missing_cols = [c for c in (args.time, args.event, args.group) if c not in df.columns]
        if missing_cols:
            print(f"✗ DỪNG: thiếu cột {missing_cols} trong dữ liệu cho phân tích sống còn.")
            sys.exit(1)
        surv = survival_model(df, args.time, args.event, args.group, covariates_mh,
                              xu_ly_ph="cox_thoi_gian" in xu_ly_gia_dinh_cli(args.xu_ly_gia_dinh),
                              rmst_tau=args.rmst_tau, trung_thoi_diem=args.trung_thoi_diem,
                              cox_nhieu_nhanh=args.cox_nhieu_nhanh, nhom_phan_loai=args.kieu_nhom == "phan_loai",
                              cluster_col=cot_cum, vung_ca_nhan=vung_ca_nhan_cox)
        km_path = prefix.parent / f"{args.gate}_km_curve.png"
        km = kaplan_meier_summary(df, args.time, args.event, args.group, out_path=km_path, cluster_col=cot_cum)
        # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 22, phát hiện HIGH):
        # trước đây hypothesis_type/margin (G3) chỉ được diễn giải cho nhánh
        # kết cục nhị phân/liên tục (--outcome) — nhánh sống còn (--time/--event,
        # dùng ĐỘC LẬP không cần --outcome) hoàn toàn không gọi interpret_
        # hypothesis_type(), dù thông báo đầu main() đã in "sẽ diễn giải theo
        # khung này" bất kể loại kết cục. Dùng res giả outcome_type="survival"
        # để tái dùng đúng nhánh dự phòng (không nhị phân) đã có sẵn — tránh
        # đoán/tính tay HR-vs-margin (rủi ro cao hơn một dòng [CẦN] rõ ràng).
        surv_hyp_interp = interpret_hypothesis_type({"outcome_type": "survival"},
                                                     hypothesis_type, hypothesis_margin)
        if khai_mi and args.n_imputations > 0 and args.outcome:
            # một lượt gán đa trị cho MỘT mô hình; đặc tả SAP phải tách hai phân tích (chay_sap_g6.kiem_dac_ta)
            surv["pham_vi_gan_da_tri"] = (f"gán đa trị của lượt này thuộc mô hình của «{args.outcome}»; mô hình Cox "
                                          "chạy trên ca đủ dữ liệu")
            print(f"⚠ {surv['pham_vi_gan_da_tri'][0].upper()}{surv['pham_vi_gan_da_tri'][1:]}.")
        surv_txt = format_survival_text(surv, km, surv_hyp_interp)
        (prefix.parent / f"{args.gate}_table3_survival.txt").write_text(surv_txt, encoding="utf-8", newline="\n")
        summary["survival"] = surv
        summary["kaplan_meier"] = km
        if khai_mi and not args.outcome:  # 24/12/2026: SAP §6 định gán đa trị cho cả mô hình Cox
            gan_thu_dong, ly_do_khong_nhanh = ke_hoach_gan([args.event, args.group, *covariates, *bien_phu_tro])
            mi = multiple_imputation_model(
                df, args.event, args.group, covariates, "cox", args.n_imputations, cot_cum, bien_gia_mh,
                gan_thu_dong, bo_ghep=bo_ghep, bien_ghep=bien_ghep, hat_giong=args.hat_giong, bien_phu_tro=bien_phu_tro,
                bien_phu_tro_phan_loai=phu_tro_pl, theo_ty_le_thieu=args.n_imputations_theo_thieu,
                dich_mnar=dich_mnar or None, mat_theo_doi=mat_theo_doi, **cach_gan_mi,
                cox={"thoi_gian": args.time, "trung_thoi_diem": args.trung_thoi_diem,
                     "vung_ca_nhan": vung_ca_nhan_cox})
            if ly_do_khong_nhanh and not mi.get("skipped"):
                mi.setdefault("canh_bao", []).append(ly_do_khong_nhanh)
            summary["multiple_imputation"] = mi
            if mi.get("skipped"):
                print(f"ℹ️  Multiple imputation (Cox): bỏ qua ({mi['reason']})")
            elif "error" in mi:
                print(f"✗ Multiple imputation (Cox): {mi['error']}")
            else:
                (prefix.parent / f"{args.gate}_table5_multiple_imputation.txt").write_text(
                    format_mi_text(mi, _ca_day_du_cox(surv)), encoding="utf-8", newline="\n")
                print(f"{'⚠' if mi.get('khong_hoi_tu') else '✓'} Multiple imputation (Cox, m={mi['n_imputations']}): "
                      f"{mi['n_missing_rows']}/{mi['n_total']} hàng thiếu được impute")
        if surv_hyp_interp.get("note"):
            summary["survival_hypothesis_interpretation"] = surv_hyp_interp
        if "crude" in surv and cox_khong_co_so(surv["crude"]):
            print(f"⚠ Cox PH thô: {DONG_KHONG_HOI_TU}")
        elif (surv.get("crude") or {}).get("cap"):
            print(f"✓ Cox PH thô — {surv['cach_tinh']}: {dong_cox(surv['crude'])}")
        elif "crude" in surv:
            c = surv["crude"]
            print(f"✓ Cox PH thô: HR={c['HR']} (95%CI {c['CI_95'][0]}–{c['CI_95'][1]}), {p_lien_dong(c['p'])}")
        elif "error" in surv:
            print(f"✗ Cox PH: {surv['error']}")
        for khoa, chu in (("crude_error", "thô"), ("adjusted_error", "hiệu chỉnh")):
            if surv.get(khoa):
                print(f"✗ Cox PH {chu}: {surv[khoa]}")

        r_script_surv = _generate_r_script_survival(
            args.study, args.gate, args.time, args.event, args.group, covariates, args.trung_thoi_diem,
            args.cox_nhieu_nhanh, list(bien_gia_mh), summary.get("multiple_imputation"), cot_cum=cot_cum_khai
            if cot_cum else None, cap_nguoi=vung_ca_nhan_cox,
            cum_rieng=bool(summary["dac_ta_phan_tich"].get("cum_thieu_ma")), hat_giong=args.hat_giong)
        (prefix.parent / f"{args.gate}_survival_syntax.R").write_text(r_script_surv, encoding="utf-8", newline="\n")
        print("✓ Script R (sống còn) tái lặp đã tạo")

    # 27/12/2026: đa cộng tuyến của mô hình hiệu chỉnh (SAP khuôn: «VIF < 5 cho mọi biến»)
    if args.group and covariates_mh and any(isinstance(summary.get(k), dict) for k in (
            "multivariate", "poisson_pr", "ordinal", "survival")):
        gia = {c: b["ten"] for c, b in bien_gia_mh.items()}
        vif = DV.da_cong_tuyen(df, [*_cot_nhom(args.group, nhom_gia), *covariates_mh],
                               [c for c in (args.outcome, args.time, args.event) if c], gia, bo_ghep)
        if vif:
            summary["da_cong_tuyen"] = vif

    # 8. JSON summary (cho agent)
    json_path = prefix.parent / f"{args.gate}_analysis_summary.json"
    json_path.write_text(json.dumps(_json_safe(summary), ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    print(f"\n{'='*60}")
    print(f"✅ HOÀN THÀNH — Đầu ra tại: {out_dir}/")
    print(f"   Dùng cho viet-ban-thao: {args.gate}_analysis_summary.json")
    if args.kiem_cheo:
        chay_kiem_cheo_tu_van(args.study, args.gate)
    print("\nCần bác sĩ kiểm chứng.")
    return summary


if __name__ == "__main__":
    main()
