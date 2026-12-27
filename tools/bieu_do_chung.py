#!/usr/bin/env python3
"""Nền TRÌNH BÀY chung cho mọi biểu đồ kết quả nghiên cứu (bác sĩ 21/11/2026: «phải thực hiện được tất cả biểu đồ một
cách chi tiết và chính xác nhất»; «tất cả vấn đề trong hệ thống nghiên cứu y khoa phải đạt sự toàn diện, tự động tốt
nhất»).

Một chỗ duy nhất cho các quy ước mà mọi họ biểu đồ (`bieu_do_gop.py` và các họ sau) phải theo:
  - phông có chân (Times New Roman → DejaVu Serif), cỡ 9–10, bỏ viền trên/phải, không 3D, không bóng;
  - số theo NGÔN NGỮ TÀI LIỆU: `vi` dùng dấu phẩy thập phân và dấu trừ «−» (K11 của đề cương/bản thảo tiếng Việt),
    `en` dùng dấu chấm (bản thảo nộp tạp chí quốc tế) — áp cho CẢ nhãn trục lẫn chữ chú thích trong hình;
  - xuất PNG 300 dpi (chèn Word) + PDF vector (tạp chí đòi hình vector), siêu dữ liệu tối thiểu để tệp tái lập được;
  - mỗi lần vẽ trả một từ điển SỐ LIỆU đã dùng (ghi kèm JSON cạnh hình) — chữ trong bài/bảng phải lấy đúng các số này,
    không tính lại ở chỗ khác;
  - kiểm chéo bằng R (Rscript --vanilla qua `cau_noi_r`): không có R ⇒ trạng thái «không kiểm chéo được», KHÔNG bao giờ
    báo là khớp.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import tempfile
import textwrap
from contextlib import contextmanager
from contextvars import ContextVar
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

DPI = 300
NGON_NGU = ("vi", "en")
TRU = "−"  # dấu trừ toán học, không dùng gạch nối
#: đầu dòng cảnh báo của `luu` khi chữ trên hình còn đè nhau; giả lập trọn vòng đọc dấu này ở đầu ra của mọi công cụ
DAU_CHU_DE = "⚠ CHỮ ĐÈ TRÊN HÌNH"

# Nhãn chuẩn hai ngôn ngữ — một chỗ để mọi họ biểu đồ dùng chung, không gõ rải rác.
NHAN: Dict[str, Dict[str, str]] = {
    "do_nhay": {"vi": "Độ nhạy", "en": "Sensitivity"},
    "do_dac_hieu": {"vi": "Độ đặc hiệu", "en": "Specificity"},
    "mot_tru_dac_hieu": {"vi": f"1 {TRU} Độ đặc hiệu", "en": f"1 {TRU} Specificity"},
    "nghien_cuu": {"vi": "Nghiên cứu", "en": "Study"},
    "trong_so": {"vi": "Trọng số", "en": "Weight"},
    "ktc95": {"vi": "KTC 95%", "en": "95% CI"},
    "gop_co_dinh": {"vi": "Gộp — mô hình hiệu ứng cố định", "en": "Common-effect model"},
    "gop_ngau_nhien": {"vi": "Gộp — mô hình hiệu ứng ngẫu nhiên", "en": "Random-effects model"},
    "khoang_du_bao": {"vi": "Khoảng dự báo 95%", "en": "95% prediction interval"},
    "diem_tom_tat": {"vi": "Điểm tóm tắt", "en": "Summary point"},
    "vung_tin_cay": {"vi": "Vùng tin cậy 95%", "en": "95% confidence region"},
    "vung_du_bao": {"vi": "Vùng dự báo 95%", "en": "95% prediction region"},
    "duong_sroc": {"vi": "Đường SROC", "en": "SROC curve"},
    "sai_so_chuan": {"vi": "Sai số chuẩn", "en": "Standard error"},
    "khong_dong_nhat": {"vi": "Không đồng nhất", "en": "Heterogeneity"},
    "kiem_dinh_tong": {"vi": "Kiểm định hiệu ứng chung", "en": "Test for overall effect"},
    "khac_biet_nhom": {"vi": "Khác biệt giữa các phân nhóm", "en": "Test for subgroup differences"},
    "nghien_cuu_bo_sung": {"vi": "Nghiên cứu bù (trim-and-fill)", "en": "Filled studies (trim-and-fill)"},
}


class LoiBieuDo(ValueError):
    """Dữ liệu vào thiếu/sai miền — KHÔNG vẽ «cho có»."""


def nhan(khoa: str, ngon_ngu: str = "vi") -> str:
    return NHAN[khoa]["en" if ngon_ngu == "en" else "vi"]


#: số không đứng đầu dòng một mình: dấu so sánh, «KTC», «PMID» đi liền số đứng sau («≥ 12 tháng», «KTC 95%»)
_CUM_LIEN = re.compile(r"([≥≤<>=±]|\bKTC|\bPMID) (?=[\d−-])")


def giu_lien(chu: str) -> str:
    """Thay khoảng trắng trong các cụm trên bằng khoảng trắng không ngắt, dùng trước khi ngắt dòng."""
    return _CUM_LIEN.sub("\\1\u00a0", str(chu))


def xuong_dong(chu: str, rong: int) -> str:
    """Ngắt nhãn dài thành nhiều dòng ở khoảng trắng (không cắt cụt, không bẻ từ, không tách cụm của `giu_lien`) — chữ
    có sẵn xuống dòng được giữ."""
    chu = str(chu)
    ra = "\n".join(textwrap.fill(d, rong, break_long_words=False, break_on_hyphens=False) if d else d
                   for d in giu_lien(chu).split("\n"))
    return ra if "\u00a0" in chu else ra.replace("\u00a0", " ")


#: {tên cột: nhãn} của đề tài đang vẽ — đặt bằng `dung_nhan_bien`, dùng ở `luu` (mọi chữ trên hình) và ở chú thích hình
_NHAN_BIEN: "ContextVar[Dict[str, str]]" = ContextVar("nhan_bien_tren_hinh", default={})


@contextmanager
def dung_nhan_bien(nhan_cot: Mapping[str, str]) -> Iterator[None]:
    """Hình vẽ trong khối này in nhãn của biến thay tên cột. Khối lồng nhau thì nhãn của khối trong thắng."""
    moi = {str(k): str(v) for k, v in nhan_cot.items() if v and str(v) != str(k)}
    dat = _NHAN_BIEN.set({**_NHAN_BIEN.get(), **moi})
    try:
        yield
    finally:
        _NHAN_BIEN.reset(dat)


def nhan_giua_cau(nhan: str, truoc: str = "của ") -> str:
    """Nhãn của biến đặt sau `truoc`: giữa câu thì hạ chữ đầu theo luật chung của bài
    (`quyet_dinh_da_chot.nhan_giua_cau`), đầu dòng và sau gạch ngang thì giữ nguyên."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    return QD.nhan_giua_cau(nhan, truoc)


def thay_ten_cot(chu: str) -> str:
    """Đổi tên cột đứng trong `chu` sang nhãn của biến; nhãn rơi vào giữa câu thì hạ chữ đầu (25/12/2026: «Phân bố Số
    liều thuốc hạ áp bỏ lỡ…»).

    25/12/2026 (đọc hình của 60 bài): khoảng 45 hình in «thang_thu», «diem_xu_huong», «loang_xuong» trên trục, vì nhiều
    hàm vẽ lấy thẳng tên cột làm chữ. Tên có gạch dưới thay ở mọi chỗ. Tên một từ («tuoi», «thang») chỉ thay khi đứng
    trong «…», đứng riêng, hoặc mở đầu chữ rồi tới dấu câu — chữ thường trong câu có thể trùng tên cột."""
    nhan_cot = _NHAN_BIEN.get()
    if not nhan_cot or not chu:
        return chu
    ghep = sorted((k for k in nhan_cot if "_" in k), key=len, reverse=True)
    if ghep:
        chu = re.sub(rf"(?<!\w)({'|'.join(map(re.escape, ghep))})(?!\w)",
                     lambda m: nhan_giua_cau(nhan_cot[m[1]], m.string[:m.start()]), chu)
    chu = re.sub(r"(?<=«)([A-Za-z]\w*)(?=»)", lambda m: nhan_cot.get(m[1], m[1]), chu)
    m = re.match(r"[A-Za-z][A-Za-z0-9]*(?=$| ?[(=:]| —)", chu)
    return nhan_cot[m[0]] + chu[m.end():] if m and m[0] in nhan_cot else chu


def _dat_nhan_len_hinh(fig) -> None:
    """Thay tên cột bằng nhãn ở nhãn trục, tiêu đề, chú giải, chữ trong hình và nhãn vạch; chữ không có tên cột thì giữ
    nguyên từng ký tự. Nhãn dài được ngắt dòng."""
    if not _NHAN_BIEN.get():
        return
    chu_hinh: List[Tuple[Any, int]] = [(t, 90) for t in fig.texts]
    for ax in fig.axes:
        chu_hinh += [(ax.xaxis.label, 60), (ax.yaxis.label, 48), (ax.title, 70), *((t, 60) for t in ax.texts)]
        for truc in (ax.xaxis, ax.yaxis):
            vi_tri, cu = list(truc.get_ticklocs()), [t.get_text() for t in truc.get_ticklabels()]
            moi = [thay_ten_cot(c) for c in cu]
            if len(vi_tri) == len(cu) and moi != cu:
                truc.set_ticks(vi_tri, labels=[xuong_dong(m, 34) if m != c else c for m, c in zip(moi, cu)])
    for chu_giai in [*fig.legends, *(ax.get_legend() for ax in fig.axes)]:
        if chu_giai is not None:
            chu_hinh += [(t, 48) for t in (*chu_giai.get_texts(), chu_giai.get_title())]
    for t, rong in chu_hinh:
        moi_t = thay_ten_cot(t.get_text())
        if moi_t != t.get_text():
            t.set_text(xuong_dong(moi_t, rong))


def kiem_ngon_ngu(ngon_ngu: str) -> str:
    if ngon_ngu not in NGON_NGU:
        raise LoiBieuDo(f"ngon_ngu phải là {'/'.join(NGON_NGU)}, nhận «{ngon_ngu}»")
    return ngon_ngu


def so(x: Optional[float], nd: int = 2, ngon_ngu: str = "vi") -> str:
    """Định dạng số theo ngôn ngữ tài liệu: vi ⇒ «0,49», «−1,20»; en ⇒ «0.49», «−1.20». None/NaN ⇒ «—»."""
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "—"
    s = f"{x:.{nd}f}"
    if s.startswith("-"):
        s = TRU + s[1:]
        if float(x) == 0 or re.fullmatch(TRU + r"0(\.0*)?", s):
            s = s[1:]
    return s.replace(".", ",") if ngon_ngu == "vi" else s


def so_gon(x: Optional[float], nd: int = 2, ngon_ngu: str = "vi") -> str:
    """Như `so` nhưng bỏ số 0 thừa ở cuối phần thập phân: 2,670 ⇒ «2,67»; 3,000 ⇒ «3»."""
    s = so(x, nd, ngon_ngu)
    return s.rstrip("0").rstrip(",.") if "," in s or "." in s else s


def so_nghin(x: float, ngon_ngu: str = "vi") -> str:
    """Số nguyên lớn có dấu tách nghìn: vi ⇒ «3.247.421», en ⇒ «3,247,421» (24/12/2026: hình kinh tế in «14000000»)."""
    s = f"{x:,.0f}".replace("-", TRU)
    return s.replace(",", ".") if ngon_ngu == "vi" else s


def so_dem(n: int, ngon_ngu: str = "vi") -> str:
    """Số đếm in trên hình: từ 10.000 có dấu tách nghìn, dưới đó viết liền, như bài (`run_g7_auto._n_nghin`).
    25/12/2026: hình ghi «n = 42420» trong khi bài ghi «42.420»."""
    return so_nghin(n, ngon_ngu) if abs(n) >= 10_000 else str(n)


def _nua_len(x: float, nd: int) -> Decimal:
    """x làm tròn nửa lên còn `nd` chữ số lẻ, tính trên cách viết thập phân của x: 1,095 ⇒ 1,10. Định dạng thường tính
    trên trị nhị phân nên ra 1,09."""
    return Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)


def bo_ba(u: float, lo: float, hi: float, ngon_ngu: str = "vi", ty_le: bool = False,
          hieu: bool = False) -> Tuple[str, str, str]:
    """(ước lượng, cận dưới, cận trên) để in trên hình, cùng số chữ số lẻ và cùng cách làm tròn với bản nộp
    (`ban_nop_g7._chu_so_bo_ba`), 25/12/2026. Hình rừng từng in cứng hai chữ số lẻ: cận 1,095 thành «1,09» trong khi
    bài in 1,10; cận 1,003 thành «1,00», không còn biết khoảng tin cậy có chứa 1 hay không; hiệu số nguy cơ 0,025
    thành «0,03». `ty_le`: ước lượng là hiệu số của hai tỷ lệ; `hieu`: hiệu số hoặc hệ số trên thang của số đo."""
    import ban_nop_g7 as BN  # noqa: PLC0415 — luật làm tròn chỉ có một chỗ
    import quet_dien_sai_kieu as QDSK  # noqa: PLC0415

    x = [float(v) for v in (u, lo, hi)]
    if not all(map(math.isfinite, x)):
        return so(x[0], 2, ngon_ngu), so(x[1], 2, ngon_ngu), so(x[2], 2, ngon_ngu)
    nd = BN._chu_so_bo_ba(*map(QDSK.viet_so, x), ty_le, hieu=hieu) or 2

    def _in(v: float) -> str:
        # bài in từ số đã làm tròn còn `LE_TOI_DA` chữ số lẻ, nên khi cần đúng chừng ấy chữ số thì lấy lại số đó
        t = _nua_len(round(v, QDSK.LE_TOI_DA) if nd >= QDSK.LE_TOI_DA else v, nd)
        chu = f"{abs(t):,.{nd}f}" if abs(t) >= 10000 else f"{abs(t):.{nd}f}"
        if ngon_ngu == "vi":
            chu = chu.replace(",", "·").replace(".", ",").replace("·", ".")
        return (TRU if t < 0 else "") + chu

    return _in(x[0]), _in(x[1]), _in(x[2])


def p_chu(p: Optional[float], ngon_ngu: str = "vi") -> str:
    """p ba chữ số thập phân; < 0,001 viết «< 0,001» (chuẩn trình bày K9). 25/12/2026: làm tròn như cột p của bản nộp
    (`ban_nop_g7._p_ba_so`) — nửa lên, và khi làm tròn chạm đúng mốc 0,05 thì in bốn chữ số («0,0496»)."""
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "p = —"
    if p < 0.001:
        return "p < " + so(0.001, 3, ngon_ngu)
    nd = 4 if _nua_len(p, 3) == Decimal("0.05") != _nua_len(p, 4) else 3
    chu = f"{_nua_len(p, nd):.{nd}f}"
    return "p = " + (chu.replace(".", ",") if ngon_ngu == "vi" else chu)


def p_trong_bang(p) -> str:
    """Trị số p ở cột p của bảng kết quả G6: dưới 0,001 ⇒ «< 0,001» (K9); còn lại in như số bộ máy đã làm tròn.
    23/12/2026: p làm tròn bốn chữ số từng in thành «0.0» — không trị số p nào bằng 0. Chỉ đổi chữ in, JSON giữ nguyên.
    """
    if isinstance(p, (int, float)) and not isinstance(p, bool) and 0 <= p < 0.001:
        return "< 0,001"
    return str(p)


def p_lien_dong(p) -> str:
    """«p = 0.012» hoặc «p < 0,001» cho chỗ in p giữa dòng chữ."""
    chu = p_trong_bang(p)
    return f"p {chu}" if chu.startswith("<") else f"p = {chu}"


def phan_tram(x: float, nd: int = 0, ngon_ngu: str = "vi") -> str:
    return so(100 * x, nd, ngon_ngu) + "%"


def plt_chuan():
    """matplotlib chạy không màn hình, phông có chân, tái lập được (hashsalt cố định, phông nhúng TrueType)."""
    import logging  # noqa: PLC0415

    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    import matplotlib  # noqa: PLC0415

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: PLC0415

    plt.rcParams.update({
        # 10/12/2026 (YC-06, lượt trọn vòng ngẫu nhiên Mendel): «font.family» là MỘT họ chung «serif» ⇒ matplotlib chỉ
        # lấy phông đầu tìm thấy của «font.serif» (Times New Roman), KHÔNG dự phòng theo glyph ⇒ «10⁻⁸» in ô trống.
        # Danh sách họ ⇒ glyph Times thiếu (chữ mũ ⁻ ⁸…) lấy từ DejaVu Serif.
        "font.family": ["serif", "DejaVu Serif"], "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
        "font.size": 9.5, "axes.titlesize": 10, "axes.labelsize": 9.5, "legend.fontsize": 8.5,
        "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8,
        "xtick.major.width": 0.8, "ytick.major.width": 0.8, "lines.linewidth": 1.0,
        "svg.hashsalt": "ebm-bieu-do", "pdf.fonttype": 42, "ps.fonttype": 42,
        "axes.unicode_minus": True, "figure.dpi": 100,
    })
    return plt


#: phần bề ngang hình mà các ô vẽ chiếm được: lề mặc định của matplotlib (0,125–0,9) trừ khe hở giữa ba ô
PHAN_KHUNG = 0.76


def rong_chu_inch(chu: str, dam: bool = False, co: Optional[float] = None) -> float:
    """Bề ngang (inch) của khối chữ (nhiều dòng: dòng dài nhất) theo ĐÚNG phông đang dùng trên máy."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: PLC0415
    from matplotlib.figure import Figure  # noqa: PLC0415

    fig = Figure(dpi=100)
    FigureCanvasAgg(fig)
    t = fig.text(0, 0, chu, weight="bold" if dam else "normal", **({"fontsize": co} if co else {}))
    return float(t.get_window_extent(fig.canvas.get_renderer()).width) / 100


def vua_be_ngang(chu: str, rong_inch: float, dam: bool = False, co: Optional[float] = None) -> str:
    """Ngắt dòng `chu` cho vừa bề ngang (inch), đo bằng phông đang dùng trên máy; từ dài hơn bề ngang thì để nguyên từ.
    Khoảng trắng không ngắt (U+00A0) giữ hai từ trên một dòng rồi in như khoảng trắng thường."""
    rong, ra = len(chu), chu
    while rong > 6 and (thuc := rong_chu_inch(ra, dam, co)) > rong_inch:
        rong = min(rong - 1, int(rong * rong_inch / thuc) + 1)
        ra = xuong_dong(chu, rong)
    return ra.replace("\u00a0", " ")


def so_truc(v: float, ngon_ngu: str = "vi") -> str:
    """Số trên trục: bỏ số 0 thừa, số nguyên từ 10.000 có dấu tách nghìn."""
    if abs(v) >= 10_000 and float(v).is_integer():
        return so_nghin(v, ngon_ngu)
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    s = (s if s not in ("-0", "") else "0").replace("-", TRU)
    return s.replace(".", ",") if ngon_ngu == "vi" else s


def _so_le_vach(truc, nd: int) -> int:
    """Số chữ số thập phân để MỌI nhãn vạch đúng với vị trí của vạch, ít nhất `nd`, thêm nhiều nhất hai chữ số.
    25/12/2026: thang màu tương quan có vạch ở 0,75 và 0,25 mà in «0,8» và «0,2»."""
    vach = [float(v) for v in truc.get_majorticklocs()]
    return next((k for k in range(nd, nd + 2) if all(abs(round(v, k) - v) < 1e-9 for v in vach)), nd + 2)


def dinh_dang_truc(ax, ngon_ngu: str = "vi", truc: str = "xy", nd: Optional[int] = None) -> None:
    """Nhãn vạch trục theo ngôn ngữ (dấu phẩy thập phân cho vi). `nd` None ⇒ số chữ số tự gọn (bỏ số 0 thừa); `nd` có
    giá trị ⇒ ít nhất chừng ấy chữ số, tự thêm khi vạch rơi vào chỗ lẻ hơn."""
    from matplotlib.ticker import FuncFormatter  # noqa: PLC0415

    for t, tr in (("x", ax.xaxis), ("y", ax.yaxis)):
        if t in truc:
            tr.set_major_formatter(FuncFormatter(
                (lambda v, _pos: so_truc(v, ngon_ngu)) if nd is None else
                (lambda v, _pos, tr=tr: so(v, _so_le_vach(tr, nd), ngon_ngu))))


_DUOI_HINH = frozenset({"png", "pdf", "svg", "eps", "tif", "tiff", "jpg", "jpeg", "json"})


def luu(fig, dich: Path, dinh_dang: Sequence[str] = ("png", "pdf"),
        so_lieu: Optional[Dict[str, Any]] = None) -> List[Path]:
    """Ghi hình ra PNG (300 dpi) + PDF vector cùng tên gốc; `so_lieu` ⇒ thêm `<tên>.json` (số liệu đã vẽ). Chữ trên
    hình được hoàn thiện trước khi ghi (`bieu_do_hinh_hoc`); chỗ còn đè nhau ghi ở khoá `hinh_hoc` của tệp số liệu và
    in ra luồng lỗi chuẩn. Hình không kèm số liệu thì KHÔNG tạo tệp `.json`: G7 hiểu tệp đó là «đã đo được số trên hình»
    khi che ô nhỏ.

    Ghi qua tệp tạm rồi đổi tên (không để lại tệp dở nếu lỗi giữa chừng).

    06/12/2026: đây là CỬA RA DUY NHẤT ghi hình của hệ nghiên cứu. Không gọi lại `plt_chuan()` ở đây — hình đã vẽ xong,
    đặt lại rcParams lúc lưu chỉ làm lệch các hình vẽ SAU đó của bộ gọi có rcParams riêng (vd `khung_bieu_bang`)."""
    import matplotlib.pyplot as plt  # noqa: PLC0415 — hình đã tồn tại nên pyplot đã nạp với backend của bộ gọi
    dich = Path(dich)
    dich.parent.mkdir(parents=True, exist_ok=True)
    # Chỉ bỏ ĐUÔI ẢNH cuối rồi NỐI đuôi mới — không dùng `with_suffix` cho tên nhiều dấu chấm: tên tạm
    # «bieu-do-5-1.tam-ve-lai.png» mà qua `with_suffix` sẽ thành «bieu-do-5-1.png» và ghi đè ảnh thật.
    goc = dich.with_suffix("") if dich.suffix.lstrip(".").lower() in _DUOI_HINH else dich
    import bieu_do_hinh_hoc as HH  # noqa: PLC0415 — mô-đun đó dùng lại phép ngắt dòng của tệp này

    _dat_nhan_len_hinh(fig)
    loi = HH.hoan_thien(fig)
    if loi:
        print(f"{DAU_CHU_DE}: {goc.name}: {'; '.join(loi)}", file=sys.stderr)
        if so_lieu is not None:
            so_lieu["hinh_hoc"] = loi
    khung = HH.khung_anh(fig)
    ra: List[Path] = []
    for dd in dinh_dang:
        p = goc.with_name(goc.name + "." + dd)
        tam = p.with_name(p.stem + ".tam." + dd)
        meta = {"Software": None} if dd == "png" else {"Creator": None, "Producer": None, "CreationDate": None}
        fig.savefig(tam, dpi=DPI, bbox_inches=khung, metadata=meta)
        os.replace(tam, p)
        ra.append(p)
    if so_lieu is not None:
        p = goc.with_name(goc.name + ".json")
        tam = p.with_name(p.stem + ".tam.json")
        tam.write_text(json.dumps(so_lieu, ensure_ascii=False, indent=1, default=_json_mac_dinh) + "\n",
                       encoding="utf-8", newline="\n")
        os.replace(tam, p)
        ra.append(p)
    plt.close(fig)
    return ra


def _json_mac_dinh(o: Any) -> Any:
    try:
        import numpy as np  # noqa: PLC0415

        if isinstance(o, np.generic):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
    except ImportError:  # pragma: no cover
        pass
    raise TypeError(f"không ghi JSON được kiểu {type(o).__name__}")


# ── Kiểm chéo bằng R ─────────────────────────────────────────────────────────────────────────────────────────────
def chay_r_kiem_cheo(ma_r: str, *, thoi_han: int = 300) -> Dict[str, Any]:
    """Chạy một đoạn R (in các dòng `KQ <khoá> <số>`); trả {"trang_thai": "da_chay"|"khong_kiem_cheo_duoc", "kq"}.

    Thiếu Rscript, gói R, hoặc R lỗi ⇒ «khong_kiem_cheo_duoc» kèm lý do — không bao giờ coi là khớp."""
    try:
        import cau_noi_r as CR  # noqa: PLC0415

        rscript = CR.tim_r()
    except Exception as exc:  # noqa: BLE001 — KhongDoDuoc hoặc thiếu mô-đun: chỉ là không đo được
        return {"trang_thai": "khong_kiem_cheo_duoc", "ly_do": str(exc)[:300], "kq": {}}
    with tempfile.TemporaryDirectory(prefix="bd-r-") as td:
        p = Path(td) / "kc.R"
        # cat() của R mặc định in 7 chữ số có nghĩa — không đủ để so ở dung sai chặt (đo 21/11/2026: DCA lệch 1e-8)
        p.write_text("options(digits = 15)\n" + ma_r, encoding="utf-8", newline="\n")
        ma, out, err = CR.chay_r(rscript, [str(p)], thu_muc=Path(td), thoi_han=thoi_han)
    kq: Dict[str, float] = {}
    for dong in out.splitlines():
        m = re.match(r"^KQ\s+(\S+)\s+(\S+)\s*$", dong.strip())
        if m:
            try:
                kq[m.group(1)] = float(m.group(2))
            except ValueError:
                pass
    if ma != 0 or not kq:
        return {"trang_thai": "khong_kiem_cheo_duoc", "ly_do": (err or out)[-400:], "kq": kq}
    return {"trang_thai": "da_chay", "kq": kq}


def doi_chieu(python: Dict[str, float], r: Dict[str, Any], dung_sai: float = 1e-4) -> Dict[str, Any]:
    """So từng khoá Python ↔ R: lệch tương đối (hoặc tuyệt đối khi giá trị gần 0) ≤ dung_sai ⇒ khớp.

    Trạng thái: «khop» chỉ khi R đã chạy VÀ mọi khoá có mặt ở cả hai bên đều khớp; thiếu khoá phía R ⇒ «thieu_khoa»."""
    if r.get("trang_thai") != "da_chay":
        return {"trang_thai": "khong_kiem_cheo_duoc", "ly_do": r.get("ly_do", ""), "chi_tiet": []}
    chi_tiet, lech, thieu = [], 0, 0
    for k, v in python.items():
        if k not in r["kq"]:
            thieu += 1
            chi_tiet.append({"khoa": k, "python": v, "r": None, "khop": False})
            continue
        rv = r["kq"][k]
        mau = max(abs(rv), 1.0)
        ok = abs(v - rv) / mau <= dung_sai
        lech += 0 if ok else 1
        chi_tiet.append({"khoa": k, "python": v, "r": rv, "khop": ok})
    tt = "khop" if not lech and not thieu else ("lech" if lech else "thieu_khoa")
    return {"trang_thai": tt, "dung_sai": dung_sai, "chi_tiet": chi_tiet}


def r_vec(xs: Iterable[float]) -> str:
    return "c(" + ", ".join(repr(float(x)) for x in xs) + ")"


def do_dai_ktc(diem: Sequence[float], duoi: Sequence[float], tren: Sequence[float]) -> List[List[float]]:
    """Độ dài hai phía của thanh sai số (`xerr`/`yerr`). 25/12/2026: nhóm có tỷ lệ đúng 0% hoặc 100% thì một cận trùng
    điểm ước lượng, sai số làm tròn cho −1e−16 và matplotlib từ chối vẽ, mất cả hình ⇒ lệch cỡ làm tròn tính là 0;
    điểm nằm ngoài khoảng tin cậy thật thì vẫn báo lỗi."""
    ra = [[a - b for a, b in zip(diem, duoi, strict=True)], [c - a for a, c in zip(diem, tren, strict=True)]]
    for a, *phia in zip(diem, *ra, strict=True):
        if min(phia) < -1e-9 * max(1.0, abs(a)):
            raise LoiBieuDo(f"điểm ước lượng {a} nằm ngoài khoảng tin cậy của nó")
    return [[max(0.0, h) for h in phia] for phia in ra]


def mui_ten_vuot(ax, y: float, x_min: float, x_max: float, lo: float, hi: float, log: bool) -> Tuple[float, float]:
    """KTC vượt khung trục ⇒ cắt tại mép + vẽ đầu mũi tên (không âm thầm cắt cụt). Trả (lo, hi) đã kẹp."""
    lo_k, hi_k = max(lo, x_min), min(hi, x_max)
    kw = {"arrowstyle": "-|>", "lw": 0.8, "color": "#222222", "mutation_scale": 7}
    if lo < x_min:
        ax.annotate("", xy=(x_min, y), xytext=(x_min * 1.25 if log else x_min + (x_max - x_min) * 0.04, y),
                    arrowprops=kw)
    if hi > x_max:
        ax.annotate("", xy=(x_max, y), xytext=(x_max / 1.25 if log else x_max - (x_max - x_min) * 0.04, y),
                    arrowprops=kw)
    return lo_k, hi_k
