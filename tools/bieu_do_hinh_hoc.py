#!/usr/bin/env python3
"""Hình học của chữ trên hình: sửa và đo ngay trước khi ghi tệp ảnh (25/12/2026).

Nhìn bằng mắt 44 loại hình của 60 bài ra 14 loại lỗi mà quét chữ không thấy: nhãn trục dài mất hai đầu trong tệp ảnh,
nhãn vạch dính nhau, ô chữ và chú giải đè lên đường, hai tiêu đề cột đè nhau. Cửa lưu chung `bieu_do_chung.luu` gọi
`hoan_thien` cho mọi hình, nên hình thêm sau này cũng qua cùng phép sửa và phép đo:

  - nhãn trục dài hơn trục ⇒ ngắt dòng. `bbox_inches="tight"` của matplotlib cố ý bỏ qua chiều dài nhãn trục, nên phần
    thò ra ngoài bị cắt mà không báo;
  - nhãn vạch dính nhau ⇒ trục số bớt vạch, trục nhóm ngắt dòng hẹp hơn, từ vẫn quá dài thì xoay;
  - chú giải, và ô chữ tạo bằng `o_chu`, nằm trên đường, điểm hoặc cột ⇒ dời sang góc trống; hết chỗ thì đưa lên trên
    khung. Chữ mang nghĩa theo vị trí (tỷ lệ của từng góc phần tư) KHÔNG dùng `o_chu`, nên không bao giờ bị dời;
  - chỗ còn đè nhau ⇒ `loi_hinh_hoc` nêu tên, ghi vào tệp số liệu cạnh hình và vào chỉ mục hình G6.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, List, Optional, Sequence, Tuple

GID_DOI = "chu-doi-cho"
#: góc đặt chữ trong khung: (tỷ lệ ngang, tỷ lệ dọc, căn ngang, căn dọc); tên góc theo `Legend.set_loc`
GOC = {"upper right": (1.0, 1.0, "right", "top"), "upper left": (0.0, 1.0, "left", "top"),
       "lower left": (0.0, 0.0, "left", "bottom"), "lower right": (1.0, 0.0, "right", "bottom"),
       "center right": (1.0, 0.5, "right", "center"), "center left": (0.0, 0.5, "left", "center"),
       "upper center": (0.5, 1.0, "center", "top"), "lower center": (0.5, 0.0, "center", "bottom")}
LE = 0.02          # lề của ô chữ, tính theo khung trục
HO_TREN_KHUNG = 4  # khoảng hở (point) giữa khung trục và chữ đưa lên trên khung


def o_chu(ax, chu: str, goc: str = "upper right", **kieu):
    """Ô chữ chú thích đặt theo khung trục, được dời sang góc khác khi đè lên dữ liệu."""
    x, y, ha, va = GOC[goc]
    return ax.text(LE + x * (1 - 2 * LE), LE + y * (1 - 2 * LE), chu, transform=ax.transAxes, ha=ha, va=va,
                   gid=GID_DOI, **kieu)


def ghi_diem(ax, x: float, y: float, chu: str, **kieu):
    """Ghi chữ cạnh điểm (x, y), ở phía đầu tiên không đè lên điểm, đường hay chữ khác: trên, phải trên, trái trên, phải
    dưới, trái dưới, dưới. Gọi sau khi đã vẽ hết dữ liệu và chốt giới hạn trục."""
    ax.get_xlim()  # áp giới hạn trục tự động còn treo, nếu không phép biến đổi của dữ liệu vẫn là khung mặc định
    ax.get_ylim()
    can, khac = vat_can(ax), [h for t in ax.texts if (h := _hop(t)) is not None]
    cho = [(0, 4), (3, 3), (-3, 3), (3, -3), (-3, -3), (0, -4)]
    t = ax.annotate(chu, (x, y), textcoords="offset points", xytext=cho[0], **kieu)
    for dx, dy in [*cho, cho[0]]:  # không phía nào trống thì về chỗ đầu
        t.set_position((dx, dy))
        t.set_ha("center" if not dx else "left" if dx > 0 else "right")
        t.set_va("bottom" if dy > 0 else "top")
        h = _hop(t)
        if h is None or not (can.dem(h.padded(1.5), 0.0) or any(de_nhau(h, k) for k in khac)):
            break
    return t


def gian_deu(vi_tri: Sequence[float], cach: float, tran: float = float("inf")) -> List[float]:
    """Chỗ đặt nhãn trên một trục cho các giá trị xếp tăng dần: hai nhãn cách nhau ít nhất `cach`, không vượt `tran`."""
    ra = [float(v) for v in vi_tri]
    for i in range(1, len(ra)):
        ra[i] = max(ra[i], ra[i - 1] + cach)
    for i in range(len(ra) - 1, -1, -1):  # chạm trần thì đẩy ngược xuống
        ra[i] = min(ra[i], tran)
        tran = ra[i] - cach
    return ra


# ── Đo ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def _hop(t) -> Optional[Any]:
    """Hộp bao (điểm ảnh) của một chữ đang hiện; chữ rỗng hoặc ẩn ⇒ None."""
    if t is None or not t.get_visible() or not t.get_text().strip():
        return None
    h = t.get_window_extent()
    return h if h.width > 0 and h.height > 0 else None


def _thang(t) -> bool:
    """Chữ nằm ngang hoặc dọc; chữ xiên có hộp bao rộng hơn nét chữ nên không so được."""
    return abs(t.get_rotation() % 90) < 1e-6


def _dung(t) -> bool:
    """Chữ viết dọc (nhãn trục tung, nhãn vạch xoay 90°)."""
    return abs(t.get_rotation() % 180 - 90) < 1e-6


def de_nhau(a, b, dung: bool = False) -> bool:
    """Hai hộp chữ đè nhau thật: hộp của matplotlib gồm cả khoảng trống trên và dưới dòng chữ, chạm mép không tính.
    Hai chữ cùng một dòng mà cách nhau dưới 2 điểm ảnh thì đọc liền thành một («…1991» và «16» thành «199116»).
    `dung`: cả hai chữ viết dọc, khoảng trống của dòng nằm ở hai bên."""
    doc_dong, ngang_dong = min(a.x1, b.x1) - max(a.x0, b.x0), min(a.y1, b.y1) - max(a.y0, b.y0)
    cao = min(a.height, b.height)
    if dung:
        doc_dong, ngang_dong, cao = ngang_dong, doc_dong, min(a.width, b.width)
    return (doc_dong > 1.5 and ngang_dong > 0.25 * cao) or (doc_dong > -2.0 and ngang_dong > 0.6 * cao)


def _xien_de_nhau(a, b) -> bool:
    """Hai nhãn vạch xiên cùng góc: hai dòng song song cách nhau ít hơn chiều cao chữ."""
    goc = math.radians(a.get_rotation())
    if _thang(a) or abs(a.get_rotation() - b.get_rotation()) > 1e-6:
        return False
    (xa, ya), (xb, yb) = (t.get_transform().transform(t.get_position()) for t in (a, b))
    dong = max(t.get_text().count("\n") for t in (a, b))
    cao = a.get_fontsize() * a.get_figure(root=True).dpi / 72 * (0.7 + 1.2 * dong)
    return abs((xb - xa) * math.sin(goc) - (yb - ya) * math.cos(goc)) < cao


def _nhan_vach(truc) -> List[Any]:
    """Nhãn vạch chính đang hiện và nằm trong khoảng nhìn thấy của trục."""
    lo, hi = sorted(truc.get_view_interval())
    dem = 1e-9 * max(1.0, abs(hi - lo))
    return [v.label1 for v in truc.get_major_ticks() if _hop(v.label1) is not None and lo - dem <= v.get_loc() <= hi
            + dem]


Lop = Tuple[float, int]
LOP_DAY: Lop = (float("-inf"), -1)  # dưới mọi lớp: tính mọi vật


def _lop(ax) -> Any:
    """{id(vật vẽ): lớp}: matplotlib vẽ theo thứ tự lớp, cùng lớp thì vật thêm sau vẽ sau (đè lên vật thêm trước)."""
    return {id(a): (a.get_zorder(), i) for i, a in enumerate(ax.get_children())}


@dataclass
class VatCan:
    """Những gì chữ không được che trong một khung trục, tính theo điểm ảnh. Mỗi vật kèm lớp vẽ (thứ tự lớp, thứ tự
    thêm vào khung); loạt điểm kèm bán kính ký hiệu; cột kèm việc nền có đặc không."""
    duong: List[Tuple[Any, Lop]]
    diem: List[Tuple[Any, float, Lop]]
    cot: List[Tuple[Any, bool, Lop]]
    khung: Any

    def dem(self, hop, bot: float = 2.0, trong_cot: bool = False, tu_lop: Lop = LOP_DAY) -> int:
        """Số đường, điểm, cột nằm dưới hộp chữ. `bot`: điểm ảnh bỏ ở mép trên và dưới hộp (khoảng trống của dòng).
        `trong_cot`: chữ nằm trọn trong một cột là nhãn của cột đó, không tính. `tu_lop`: chỉ tính vật vẽ sau lớp này
        (chữ có nền đặc chỉ bị che bởi nét vẽ sau nó)."""
        from matplotlib.transforms import Bbox  # noqa: PLC0415

        giao = Bbox.intersection(Bbox.from_extents(hop.x0 + 1, hop.y0 + bot, hop.x1 - 1, hop.y1 - bot), self.khung)
        if giao is None:
            return 0
        chua = [(c, dac, lop, c.x0 <= giao.x0 and giao.x1 <= c.x1 and c.y0 <= giao.y0 and giao.y1 <= c.y1)
                for c, dac, lop in self.cot]
        khuat = max([tu_lop, *(lop for _c, dac, lop, tron in chua if tron and dac)])
        # nét nằm dưới một cột đặc chứa trọn chữ thì người đọc không thấy (trục 0 của thang Likert đi sau các cột);
        # điểm đè lên chữ khi MÉP ký hiệu chạm chữ: chỉ tính tâm thì chữ lọt giữa hai hàng điểm vẫn bị coi là chỗ trống
        return (sum(bool(p.intersects_bbox(giao, filled=False)) for p, lop in self.duong if lop > khuat)
                + sum(int(giao.padded(0.7 * r).count_contains(d)) for d, r, lop in self.diem if lop > tu_lop)
                + sum(bool(giao.overlaps(c)) and not (trong_cot and tron) for c, _dac, lop, tron in chua
                      if lop > tu_lop))


def vat_can(ax) -> VatCan:
    """Đường, điểm, cột và đường trục của khung. Dải tô (khoảng tin cậy, vùng ngưỡng) không phải vật cản: chữ đọc được
    trên nền nhạt. Sơ đồ (khung ẩn trục): hình chữ nhật là ô chứa chữ, chỉ viền của ô là vật cản."""
    import numpy as np  # noqa: PLC0415
    from matplotlib.collections import LineCollection, PathCollection  # noqa: PLC0415
    from matplotlib.colors import to_rgba  # noqa: PLC0415
    from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: PLC0415

    trong = {"none", "", " "}
    duong, diem, lop = [], [], _lop(ax)
    pt = ax.figure.dpi / 72
    if ax.axison:
        duong += [(s.get_transform().transform_path(s.get_path()), lop[id(s)]) for s in ax.spines.values()
                  if s.get_visible()]
    for ln in ax.lines:
        if ln.get_visible():
            p = ln.get_transform().transform_path(ln.get_path())
            if str(ln.get_linestyle()).lower() not in trong:
                duong.append((p, lop[id(ln)]))
            if str(ln.get_marker()).lower() not in trong:
                diem.append((p.vertices, ln.get_markersize() / 2 * pt, lop[id(ln)]))
    for c in ax.collections:
        if c.get_visible() and isinstance(c, LineCollection):
            duong += [(c.get_transform().transform_path(p), lop[id(c)]) for p in c.get_paths()]
        elif c.get_visible() and isinstance(c, PathCollection) and len(c.get_offsets()):
            cho = np.ma.filled(np.ma.asarray(c.get_offsets(), float), np.nan)
            diem.append((c.get_offset_transform().transform(cho),
                         float(max(c.get_sizes(), default=0)) ** 0.5 / 2 * pt, lop[id(c)]))
    o = [p for p in ax.patches if p.get_visible() and isinstance(p, (Rectangle, FancyBboxPatch))
         and p.get_data_transform().contains_branch(ax.transData)]
    if not ax.axison:
        duong, o = duong + [(p.get_transform().transform_path(p.get_path()), lop[id(p)]) for p in o], []
    cot = [(p.get_window_extent(), p.get_fill() and to_rgba(p.get_facecolor())[3] > 0.99, lop[id(p)]) for p in o]
    # nới một điểm ảnh: đường trục nằm đúng mép khung, cắt theo mép thì chữ vắt qua đường trục có lúc không bị tính
    return VatCan(duong, diem, cot, ax.get_window_extent().padded(1.0))


# ── Sửa ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def _nhan_truc(ax) -> List[Tuple[Any, bool]]:
    """(nhãn trục, trục nằm ngang?) của khung đang hiện trục."""
    return [(n, ngang) for n, ngang in ((ax.xaxis.label, True), (ax.yaxis.label, False))
            if ax.axison and ax.get_visible() and _hop(n) is not None]


def _dong_can(chu: str, rong: int) -> str:
    """Ngắt dòng ở bề rộng `rong` rồi thu hẹp dần khi số dòng chưa tăng: các dòng dài gần bằng nhau, dòng cuối không
    còn lẻ một chữ «(mmHg)»."""
    from bieu_do_chung import giu_lien, xuong_dong  # noqa: PLC0415

    lien = giu_lien(chu)
    ra = xuong_dong(lien, rong)
    tu_dai = max(map(len, lien.split(" ")), default=1)
    while rong > tu_dai and (hep := xuong_dong(lien, rong - 1)).count("\n") == ra.count("\n"):
        ra, rong = hep, rong - 1
    return ra.replace("\u00a0", " ")


def _ngat_nhan_truc(ax) -> None:
    """Nhãn trục dài hơn trục ⇒ ngắt dòng ở khoảng trắng cho tới khi vừa (không cắt chữ, không thu cỡ chữ)."""
    khung = ax.get_window_extent()
    for n, ngang in _nhan_truc(ax):
        tran = khung.width if ngang else khung.height

        def dai() -> float:
            h = n.get_window_extent()
            return h.width if ngang else h.height

        if dai() <= tran:
            continue
        chu = " ".join(n.get_text().split())
        rong = len(chu)
        while dai() > tran and rong > 8:
            rong = min(rong - 1, max(8, int(rong * tran / dai()) + 1))
            n.set_text(_dong_can(chu, rong))


def _ngat_nhan_nhom(ax, nhan: Sequence[Any]) -> None:
    """Nhãn nhóm trên trục ngang dính nhau ⇒ ngắt dòng vừa khoảng cách hai nhóm; một từ dài hơn khoảng đó ⇒ xoay."""
    from bieu_do_chung import xuong_dong  # noqa: PLC0415

    tam = [(h.x0 + h.x1) / 2 for h in map(_hop, nhan)]
    khoang = 0.94 * min(b - a for a, b in zip(tam, tam[1:], strict=False))
    vua = True
    for t in nhan:
        goc = [" ".join(d.split()) for d in t.get_text().split("\n")]
        rong = max(map(len, goc))
        while t.get_window_extent().width > khoang and rong > 4:
            rong -= 1
            t.set_text("\n".join(xuong_dong(d, rong) for d in goc))
        vua = vua and t.get_window_extent().width <= khoang
    moi = {v.get_loc(): v.label1.get_text() for v in ax.xaxis.get_major_ticks()}
    # xiên vừa đủ để hai dòng chữ cạnh nhau không chồng; nhóm quá sát thì dựng đứng
    cao = max(t.get_fontsize() * (0.7 + 1.2 * t.get_text().count("\n")) for t in nhan) * ax.figure.dpi / 72
    goc_xoay = next((g for g in (30, 45, 60) if khoang * math.sin(math.radians(g)) >= cao), 90)
    kieu = {} if vua else {"rotation": goc_xoay, "ha": "right", "rotation_mode": "anchor",
                           **({"va": "center"} if goc_xoay == 90 else {})}
    ax.xaxis.set_ticks(list(moi), labels=list(moi.values()), **kieu)


def _gian_nhan_vach(fig, ax) -> None:
    """Nhãn vạch dính nhau: trục số (vị trí vạch tự chọn) bớt vạch dần, trục nhóm ngắt dòng hoặc xoay."""
    from matplotlib.ticker import MaxNLocator  # noqa: PLC0415

    for truc, ngang in ((ax.xaxis, True), (ax.yaxis, False)):
        for _lan in range(8):
            nhan = _nhan_vach(truc)
            hop = [_hop(t) for t in nhan]
            ho = 3.0 if ngang else 0.0
            dinh = any((b.x0 - a.x1 < ho) if ngang else de_nhau(a, b) for a, b in zip(hop, hop[1:], strict=False))
            if len(nhan) < 2 or not dinh or not all(map(_thang, nhan)):
                break
            if isinstance(truc.get_major_locator(), MaxNLocator):
                truc.set_major_locator(MaxNLocator(nbins=max(1, len(nhan) - 2)))
            elif ngang:
                _ngat_nhan_nhom(ax, nhan)
            else:
                break
            fig.draw_without_rendering()


def _hop_tai(khung, rong: float, cao: float, le_x: float, le_y: float, goc: str):
    from matplotlib.transforms import Bbox  # noqa: PLC0415

    fx, fy = GOC[goc][:2]
    return Bbox.from_bounds(khung.x0 + le_x + fx * (khung.width - 2 * le_x - rong),
                            khung.y0 + le_y + fy * (khung.height - 2 * le_y - cao), rong, cao)


def _dua_len_tren(fig, ax, da_dung: float, cao: float):
    """Phép dời đặt chữ ngay trên khung (chồng lên phần đã dùng), đẩy tiêu đề nếu có. Trả (phép dời, phần đã dùng)."""
    from matplotlib.transforms import ScaledTranslation  # noqa: PLC0415

    bat_dau = da_dung + HO_TREN_KHUNG
    dung = bat_dau + cao * 72 / fig.dpi
    if ax.title.get_text().strip():
        ax.set_title(ax.title.get_text(), fontsize=ax.title.get_fontsize(), pad=dung + 6)
    return ax.transAxes + ScaledTranslation(0, bat_dau / 72, fig.dpi_scale_trans), dung


def _doi_cho(fig, ax) -> None:
    """Dời chú giải rồi tới các ô chữ `o_chu` ra khỏi đường, điểm, cột và chữ khác."""
    can, da_dung = vat_can(ax), 0.0
    o = [t for t in ax.texts if t.get_gid() == GID_DOI and _hop(t) is not None]
    chan = [h for t in ax.texts if t not in o and (h := _hop(t)) is not None]

    def vuong(h) -> int:
        return can.dem(h) + sum(de_nhau(h, c) for c in chan)

    cg = ax.get_legend()
    if cg is not None and cg.get_visible():
        h = cg.get_window_extent()
        if vuong(h):
            le = cg.borderaxespad * cg.get_texts()[0].get_fontsize() * fig.dpi / 72 if cg.get_texts() else 4.0
            moi = next((g for g in GOC if h.width <= ax.bbox.width - 2 * le
                        and not vuong(_hop_tai(ax.bbox, h.width, h.height, le, le, g))), None)
            if moi:
                cg.set_loc(moi)
                cg.set_bbox_to_anchor(None)
            else:
                doi, da_dung = _dua_len_tren(fig, ax, da_dung, h.height)
                cg.borderaxespad = 0.0
                cg.set_loc("lower left")
                cg.set_bbox_to_anchor((0.0, 1.0), transform=doi)
            fig.draw_without_rendering()
        chan.append(cg.get_window_extent())
    for t in o:
        h = _hop(t)
        if vuong(h):
            lx, ly = LE * ax.bbox.width, LE * ax.bbox.height
            moi = next((g for g in GOC if h.width <= ax.bbox.width - 2 * lx
                        and not vuong(_hop_tai(ax.bbox, h.width, h.height, lx, ly, g))), None)
            if moi:
                x, y, ha, va = GOC[moi]
                t.set_position((LE + x * (1 - 2 * LE), LE + y * (1 - 2 * LE)))
            else:
                doi, da_dung = _dua_len_tren(fig, ax, da_dung, h.height)
                t.set_transform(doi)
                t.set_position((0.0, 1.0))
                ha, va = "left", "bottom"
            t.set_ha(ha)
            t.set_va(va)
        chan.append(_hop(t))


# ── Phán ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _ten(t) -> str:
    chu = " ".join(t.get_text().split())
    return f"«{chu if len(chu) <= 44 else chu[:43] + '…'}»"


def _bi_che(t, ax, can: VatCan, khung_ben: Sequence[VatCan] = ()) -> bool:
    """Chữ đặt theo khung trục: chạm đường, điểm, cột là lỗi. Chữ ghi tại một giá trị (điểm cắt, giới hạn, số trên cạnh)
    đứng sát đường của nó là đúng chỗ, chỉ lỗi khi nét đi qua GIỮA dòng chữ. Chữ nền đặc chỉ bị che bởi vật vẽ SAU nó.
    `khung_ben`: chữ của cột tên lấn sang khung vẽ bên cạnh thì đường của khung đó cũng là vật cản."""
    from matplotlib.colors import to_rgba  # noqa: PLC0415

    nen, h, b = t.get_bbox_patch(), _hop(t), t.get_transform()
    if nen is not None and to_rgba(nen.get_facecolor())[3] > 0.7:
        return bool(can.dem(h, tu_lop=_lop(ax)[id(t)]))
    # phép biến đổi của dữ liệu cũng đi qua khung trục, nên «theo khung» phải loại nó ra
    theo_khung = b.contains_branch(ax.transAxes) and not b.contains_branch(ax.transData)
    return bool((can.dem(h) if theo_khung else can.dem(h, 0.3 * h.height, trong_cot=True))
                or any(k.dem(h) for k in khung_ben))


def loi_hinh_hoc(fig) -> List[str]:
    """Những chỗ người đọc không đọc được trên hình đã dựng: chữ đè chữ (cả hình); chú giải hoặc chữ trong khung nằm
    trên đường, điểm, cột."""
    loi: List[str] = []
    chu: List[Any] = [t for t in fig.texts if _hop(t) is not None]
    for lg in fig.legends:
        chu += [t for t in lg.get_texts() if _hop(t) is not None]
    vat = [(ax, vat_can(ax)) for ax in fig.axes if ax.get_visible()]
    for ax, can in vat:
        cg = ax.get_legend()
        ben = [k for b, k in vat if b is not ax]
        trong_cg = [t for t in (*cg.get_texts(), cg.get_title()) if _hop(t) is not None] if cg is not None else []
        o = [t for t in ax.texts if _hop(t) is not None]
        chu += [*o, *trong_cg, *(t for t in (ax.title, ax._left_title, ax._right_title) if _hop(t) is not None)]
        if ax.axison:
            chu += [*(n for n, _ngang in _nhan_truc(ax)), *_nhan_vach(ax.xaxis), *_nhan_vach(ax.yaxis)]
        loi += [f"chú giải {_ten(t)} nằm trên dữ liệu" for t in trong_cg if can.dem(_hop(t))]
        loi += [f"chữ {_ten(t)} nằm trên dữ liệu" for t in o if _thang(t) and _bi_che(t, ax, can, ben)]
        for truc in (ax.xaxis, ax.yaxis) if ax.axison else ():
            nv = _nhan_vach(truc)
            loi += [f"chữ {_ten(a)} đè chữ {_ten(b)}" for a, b in zip(nv, nv[1:], strict=False) if _xien_de_nhau(a, b)]
    chu = [(t, _hop(t)) for t in chu if _thang(t)]
    loi += [f"chữ {_ten(a)} đè chữ {_ten(b)}" for i, (a, ha) in enumerate(chu) for b, hb in chu[i + 1:]
            if de_nhau(ha, hb, _dung(a) and _dung(b))]
    return loi


def khung_anh(fig) -> Any:
    """Khung cắt của tệp ảnh: «tight», trừ khi nhãn trục vẫn dài hơn trục (một từ quá dài) ⇒ nới cho đủ chữ."""
    from matplotlib import rcParams  # noqa: PLC0415
    from matplotlib.transforms import Bbox  # noqa: PLC0415

    vua = fig.get_tightbbox()
    nhan = [Bbox(_hop(n).get_points() / fig.dpi) for ax in fig.axes for n, _ngang in _nhan_truc(ax)]
    du = [h for h in nhan if h.x0 < vua.x0 - 0.02 or h.x1 > vua.x1 + 0.02 or h.y0 < vua.y0 - 0.02
          or h.y1 > vua.y1 + 0.02]
    return Bbox.union([vua, *du]).padded(rcParams["savefig.pad_inches"]) if du else "tight"


def hoan_thien(fig) -> List[str]:
    """Sửa chữ trên hình rồi đo lại; trả danh sách chỗ còn lỗi (rỗng khi hình đọc được)."""
    fig.draw_without_rendering()
    for ax in fig.axes:
        if ax.get_visible():
            _ngat_nhan_truc(ax)
            _gian_nhan_vach(fig, ax)
            _doi_cho(fig, ax)
    fig.draw_without_rendering()
    return loi_hinh_hoc(fig)
