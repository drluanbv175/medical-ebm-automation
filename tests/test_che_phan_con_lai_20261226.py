# -*- coding: utf-8 -*-
"""Quy tắc công bố áp cả cho PHẦN CÒN LẠI của nhóm (`tools/che_o_nho.py`, 26/12/2026).

«17/20 người hài lòng» cho biết ngay 3 người còn lại. SAP đòi thì bộ dựng bài phải ẩn, cổng G7 phải thấy; SAP không đòi
hoặc nói rõ là không xét thì mọi thứ giữ như trước. Trước 26/12/2026 câu này của SAP được đọc thành ngưỡng 5 rồi bỏ qua
phần còn lại, không khâu nào báo.

Mọi con số là DỮ LIỆU GIẢ đặt tay, không phải kết quả nghiên cứu, không PII. Phép thử chống tính ngược KHÔNG dùng bộ
giải của công cụ: nó liệt kê các bảng số nguyên khớp với những gì đã in rồi đếm xem phần còn lại còn mấy giá trị khả dĩ.
"""
from __future__ import annotations

import itertools
import json
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import che_o_nho as C  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import run_g7_auto as G7A  # noqa: E402
from test_g7_che_o_nho_20261223 import BANG_1, SO_LUONG, _them_quy_tac  # noqa: E402
from test_g7_so_do_luong_bang1_20261122 import _ghi_so  # noqa: E402
from test_g7_tu_dien_ket_qua_g6_20261115 import _ghi_tom_tat, _manifest, _tom_tat_nhi_phan  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

K = 5
QUY_TAC = "- Ở bảng và hình công bố, hàng nào có dưới 5 người thì gộp sang hàng kế bên, không thì ghi «< 5»."
CON_LAI = ("- Quy tắc áp cho cả tử số và phần còn lại của nhóm: khi một trong hai dưới 5 người thì che số đếm, tỷ lệ "
           "và khoảng tin cậy đi kèm.")
KHONG_XET = "không xét phần còn lại của mẫu số nếu bảng để trống phần ấy."


def _che(khoi: str, con_lai: bool = True, **kw) -> tuple[str, list]:
    return C.che_ban_thao(f"## III. KẾT QUẢ\n\n{khoi.strip()}\n", K, con_lai=con_lai, **kw)


def _hang(md: str, nhan: str) -> list[str]:
    return next(C.tach_hang(d) for d in md.split("\n") if d.startswith(f"| {nhan} |"))


# ─────────────────────────────────────────── đọc câu của SAP
@pytest.mark.parametrize("sap, con_lai", [
    (f"{QUY_TAC}\n{CON_LAI}", True),
    (f"{QUY_TAC} {CON_LAI[2:]}", True),
    (f"{QUY_TAC}\n- Áp ngưỡng này cho cả N − n: che khi N − n dưới 5 người.", True),
    (f"{QUY_TAC} Phần bù của nhóm cũng theo ngưỡng này.", True),
    (QUY_TAC, False),
    (f"{QUY_TAC} Quy tắc này {KHONG_XET}", False),
    (f"{QUY_TAC}\n- Khi bỏ một biến khỏi mô hình thì phần còn lại không gộp mức.", False),
    (f"{QUY_TAC}\n- Bỏ câu thiếu dữ liệu, phần còn lại giữ nguyên.", False),
    (f"{QUY_TAC}\n| 1.2 | 2026-01-02 | thêm câu che phần còn lại của nhóm |", False),
])
def test_doc_cau_phan_con_lai_cua_sap(sap, con_lai):
    qt = C.doc_quy_tac(sap)
    assert (qt["trang_thai"], qt["nguong"], qt["phan_con_lai"]) == (C.CO, 5, con_lai), qt
    assert (CON_LAI[2:].casefold().rstrip(".") in " ".join(qt["cau"])) == (CON_LAI[2:] in sap), \
        "nhật ký phải nêu nguyên câu của SAP"


@pytest.mark.parametrize("sap, ly_do", [
    (f"{QUY_TAC}\n{CON_LAI}\n- Quy tắc này {KHONG_XET}", "có câu không xét phần đó"),
    ("- Che số đếm khi phần còn lại của nhóm quá ít.", "không nêu con số"),
])
def test_sap_trai_nhau_hoac_thieu_con_so_thi_chua_do_duoc(sap, ly_do):
    qt = C.doc_quy_tac(sap)
    assert (qt["trang_thai"], qt["nguong"], qt["phan_con_lai"]) == (C.KHONG_DOC_DUOC, None, False)
    assert ly_do in qt["ly_do"]


def test_moi_trang_thai_deu_mang_khoa_phan_con_lai():
    for sap in ("", QUY_TAC, "- Trong mọi bảng công bố, gộp nhóm quá ít người.",
                "- Khi công bố, ô dưới 5 người bị che; ô dưới 10 người gộp trong bảng.",
                "- Khi công bố, ô dưới 1 người bị che."):
        assert C.doc_quy_tac(sap)["phan_con_lai"] is False, sap


# ─────────────────────────────────────────── bảng
BANG = """
**Tỷ lệ hài lòng theo bàn khám**

| Nhóm | n/N | Tỷ lệ | 95% CI |
|---|---|---|---|
| Bàn A | 17/20 | 85,0% | 64,0–94,8 |
| Bàn B | 60/90 | 66,7% | 56,4–75,5 |
"""


def test_sap_khong_doi_thi_bang_giu_nguyen_va_cong_khong_bao():
    md, nk = _che(BANG, con_lai=False)
    assert nk == [] and _hang(md, "Bàn A")[1] == "17/20" and C.kiem_ban_thao(md, K)["vi_pham"] == []


def test_tu_so_canh_mau_so_an_ca_ty_le_va_khoang_tin_cay():
    goc = f"## III. KẾT QUẢ\n{BANG}"
    loi = C.kiem_ban_thao(goc, K, True)["vi_pham"]
    assert len(loi) == 1 and "hàng «Bàn A»" in loi[0] and "phần còn lại của nhóm dưới 5 người" in loi[0]
    md, nk = _che(BANG)
    assert _hang(md, "Bàn A") == ["Bàn A", "không nêu/20", "—", "—"]
    assert _hang(md, "Bàn B") == ["Bàn B", "60/90", "66,7%", "56,4–75,5"]
    assert C.ghi_chu_quy_tac(K, True) in md.split("\n") and "phần còn lại của nhóm" in C.ghi_chu_quy_tac(K, True)
    assert [e["cach"] for e in nk] == ["ghi «không nêu» vì phần còn lại của nhóm dưới 5 người"] and "17" not in str(nk)
    assert C.kiem_ban_thao(md, K, True)["vi_pham"] == []
    con = md.replace("| không nêu/20 | — |", "| không nêu/20 | 85,0% |")
    assert any("ô đã che mà còn Tỷ lệ" in x for x in C.kiem_ban_thao(con, K, True)["vi_pham"])


def test_hang_tong_khong_cho_tru_nguoc():
    """117 − 60 − 40 = 17: phải ẩn thêm một bàn; ẩn thiếu thì cổng phải thấy."""
    md, _ = _che(BANG.rstrip() + "\n| Bàn C | 40/60 | 66,7% | 54,1–77,3 |\n| Tổng | 117/170 | 68,8% | 61,5–75,3 |\n")
    assert _hang(md, "Tổng")[1] == "117/170"
    assert sorted(_hang(md, f"Bàn {x}")[1].split("/")[0] for x in "ABC") == ["60", "không nêu", "không nêu"]
    assert C.kiem_ban_thao(md, K, True)["vi_pham"] == []
    hong = md.replace("| Bàn C | không nêu/60 |", "| Bàn C | 40/60 |")
    assert any("tính ngược được, lộ phần còn lại" in x for x in C.kiem_ban_thao(hong, K, True)["vi_pham"])


@pytest.mark.parametrize("con_lai, a", [(False, 3), (True, 37)])
def test_hai_hang_cung_mau_so_khong_bi_doan_la_bu_nhau_khi_trai_hang_tong(con_lai, a):
    """Trước 26/12/2026 cổng coi hai bàn cùng 40 người là «có» và «không» của một nhóm, rồi báo sai trên chính bài đã
    che đúng."""
    md, _ = _che(f"| Nhóm | n/N |\n|---|---|\n| Bàn A | {a}/40 |\n| Bàn B | 30/40 |\n| Bàn C | 20/30 |\n"
                 f"| Tổng | {a + 50}/110 |", con_lai=con_lai)
    assert sorted(_hang(md, f"Bàn {x}")[1].count("/") for x in "ABC") == [1, 1, 1]
    assert C.kiem_ban_thao(md, K, con_lai)["vi_pham"] == [], md
    # hai hàng thật sự bù nhau thì vẫn phải thấy
    lo = "## III. KẾT QUẢ\n\n| Trả lời | n/N |\n|---|---|\n| Có | < 5/40 |\n| Không | 37/40 |\n"
    assert any("tính ngược được" in x for x in C.kiem_ban_thao(lo, K, con_lai)["vi_pham"])


def test_mau_so_doc_tu_dau_cot_tu_ty_le_va_tu_cot_ty_le():
    md, _ = _che("""
| Biến | Nhóm `A` (N=100) | Nhóm `B` (N=120) | p |
|---|---|---|---|
| Có BHYT | 97 (97%) | 60 (50%) | 0,01 |
| Hẹn giờ (thiếu 10) | 87 (96,7%) | 12 (10%) | 0,02 |
| Hút thuốc | 96 | 30 | 0,03 |
| Đủ cả | 100 (100%) | 120 (100%) | — |
""")
    assert _hang(md, "Có BHYT") == ["Có BHYT", "không nêu", "60 (50%)", "0,01"]
    assert _hang(md, "Hẹn giờ (thiếu 10)")[1] == "không nêu", "87/0,967 = 90 người có số liệu, còn lại 3"
    assert _hang(md, "Hút thuốc")[1:3] == ["không nêu", "30"], "không có tỷ lệ thì lấy N ở đầu cột"
    assert _hang(md, "Đủ cả")[1:3] == ["100 (100%)", "120 (100%)"], "không còn ai thì không có gì để giấu"
    assert C.kiem_ban_thao(md, K, True)["vi_pham"] == []
    md, _ = _che("| Đặc điểm | n | Tỷ lệ (%) |\n|---|---|---|\n| Tái khám | 57 | 95,0 |\n| Có hẹn | 30 | 50,0 |")
    assert _hang(md, "Tái khám") == ["Tái khám", "không nêu", "—"] and _hang(md, "Có hẹn")[1] == "30"


@pytest.mark.parametrize("n, ty_le, an", [("996", "99,6", True), ("4998", "100,0", False), ("9970", "99,7", False),
                                          ("995", "99,5", False)])
def test_ty_le_lam_tron_chi_an_khi_chac_chan_duoi_k(n, ty_le, an):
    """996 (99,6%) chỉ có thể là 996/1000. 4998 (100,0%) có thể là 4998/4998 nên chưa lộ gì; 9970 (99,7%) còn ít nhất
    25 người."""
    md, _ = _che(f"| Đặc điểm | Toàn mẫu |\n|---|---|\n| Hài lòng | {n} ({ty_le}%) |")
    assert (_hang(md, "Hài lòng")[1] == "không nêu") is an, md
    assert C.kiem_ban_thao(f"## III. KẾT QUẢ\n\n| Đặc điểm | Toàn mẫu |\n|---|---|\n| Hài lòng | {n} ({ty_le}%) |\n", K,
                           True)["vi_pham"] == [] or an


def test_muc_khong_gop_van_an_muc_lon_khi_cac_muc_kia_cong_lai_duoi_k():
    bang = "| Biến | Toàn mẫu (N=60) |\n|---|---|\n| Nghề | Bộ đội: 57 (95%); Thợ: 2 (3%); Nông dân: 1 (2%) |"
    md, _ = _che(bang, gop=False)
    assert _hang(md, "Nghề")[1] == "Bộ đội: không nêu; Thợ: < 5; Nông dân: < 5"
    md, _ = _che(bang, gop=False, con_lai=False)
    assert "Bộ đội: 57 (95%)" in _hang(md, "Nghề")[1], "SAP không đòi thì giữ như cũ"


def test_nhom_la_mau_so_cua_hang_khong_phai_tong_tu_so_cua_cot():
    """Nhóm A có 97 biến cố trong 200 người; hai nhóm kia có 2 và 1 biến cố. 97 không để lộ ai trong nhóm A nên giữ."""
    md, _ = _che("| Mức | n/N |\n|---|---|\n| A | 97/200 |\n| B | 2/10 |\n| C | 1/9 |")
    assert [_hang(md, x)[1] for x in "ABC"] == ["97/200", "< 5/10", "< 5/9"]


def test_ty_so_tho_canh_tu_so_an_cung_bi_bo_va_cong_thay_neu_con():
    bang = """
| Biến | Mức nêu trước: có kết cục/số người | Mức nêu sau: có kết cục/số người | OR | 95% CI | p |
|---|---|---|---|---|---|
| BHYT | 17/20 | 60/90 | 2,833 | 0,77–10,4 | 0,12 |
| Giới | 40/60 | 37/50 | 0,703 | 0,3–1,6 | 0,40 |
"""
    md, _ = _che(bang)
    assert _hang(md, "BHYT") == ["BHYT", "không nêu/20", "60/90", "—", "—", "0,12"]
    assert _hang(md, "Giới")[3:] == ["0,703", "0,3–1,6", "0,40"] and C.kiem_ban_thao(md, K, True)["vi_pham"] == []
    con = md.replace("| không nêu/20 | 60/90 | — |", "| không nêu/20 | 60/90 | 2,833 |")
    assert any("«OR» 2,833 cho tính ngược" in x for x in C.kiem_ban_thao(con, K, True)["vi_pham"])
    hieu_chinh = md.replace("| không nêu/20 | 60/90 | — |", "| không nêu/20 | 60/90 | 1,911 |")
    assert C.kiem_ban_thao(hieu_chinh, K, True)["vi_pham"] == [], "hệ số đã hiệu chỉnh không giải ra được"


def test_uoc_luong_canh_tu_so_an_cho_tinh_nguoc():
    hong = "| Nhóm | Ước lượng | k/n |\n|---|---|---|\n| Nam | 0,85 | không nêu/20 |"
    assert any("cho tính ngược" in x for x in C.kiem_ban_thao(f"## III. KẾT QUẢ\n\n{hong}\n", K, True)["vi_pham"])
    assert C.kiem_ban_thao(f"## III. KẾT QUẢ\n\n{hong.replace('0,85', '0,50')}\n", K, True)["vi_pham"] == []


CHAN_DOAN = """
**`CD`** Độ chính xác của xét nghiệm (n = 80)

| Chỉ số | Ước lượng | 95% CI | k/n |
|---|---|---|---|
| Độ nhạy | 0,85 | 0,64–0,95 | 17/20 |
| Độ đặc hiệu | 0,8333 | 0,72–0,91 | 50/60 |
| Giá trị tiên đoán dương | 0,6296 | 0,44–0,78 | 17/27 |
| Giá trị tiên đoán âm | 0,9434 | 0,85–0,98 | 50/53 |

Tỷ số khả dĩ: LR+ = 5,1000; LR− = 0,1800
"""


def test_bang_chan_doan_khong_de_lo_am_tinh_gia():
    """20 − 17 = 53 − 50 = 3 âm tính giả; mọi ô bốn hàng là một bảng 2×2 nên phải kín cùng lúc."""
    md, _ = _che(CHAN_DOAN)
    assert C.kiem_ban_thao(md, K, True)["vi_pham"] == [] and "5,1000" not in md and "0,85" not in md
    in_ra = {x: _hang(md, x)[3] for x in ("Độ nhạy", "Độ đặc hiệu", "Giá trị tiên đoán dương", "Giá trị tiên đoán âm")}
    so = {x: [int(y) if y.isdigit() else None for y in v.split("/")] for x, v in in_ra.items()}
    # liệt kê mọi bảng 2×2 cộng đủ 80 người khớp với các số còn in
    am_gia = set()
    for tp, fp, fn in itertools.product(range(81), repeat=3):
        tn = 80 - tp - fp - fn
        that = {"Độ nhạy": (tp, tp + fn), "Độ đặc hiệu": (tn, tn + fp), "Giá trị tiên đoán dương": (tp, tp + fp),
                "Giá trị tiên đoán âm": (tn, tn + fn)}
        if tn >= 0 and all(x is None or x == y for ten, v in that.items() for x, y in zip(so[ten], v)):
            am_gia.add(fn)
    assert len(am_gia) >= 2, (in_ra, am_gia)
    assert _che(CHAN_DOAN, con_lai=False)[1] == []


# ─────────────────────────────────────────── chống tính ngược: liệt kê, không dùng bộ giải của công cụ
def _cac_tong(khoang: list) -> set:
    ra = {0}
    for k in khoang:
        ra = {a + x for a in ra for x in k}
    return ra


def test_liet_ke_bang_ty_le_co_hang_tong():
    ngau = random.Random(20261226)
    an = cho = 0
    for _ in range(150):
        n_ = [ngau.randint(7, 40) for _ in range(ngau.choice([2, 3, 4]))]
        a_ = [max(0, n - ngau.choice([0, 1, 2, 3, 4, 5, 6, 9, 15])) for n in n_]
        d = [f"| Bàn {i} | {a}/{n} | {100 * a / n:.1f}% |".replace(".", ",") for i, (a, n) in enumerate(zip(a_, n_))]
        md, _ = _che("\n".join(["| Nhóm | n/N | Tỷ lệ |", "|---|---|---|", *d, f"| Tổng | {sum(a_)}/{sum(n_)} | — |"]))
        assert C.kiem_ban_thao(md, K, True)["vi_pham"] == [] or "[CẦN CHỦ NHIỆM QUYẾT" in md, md
        chu = [_hang(md, f"Bàn {i}")[1].split("/")[0] for i in range(len(n_))]
        khoang = [range(1, K) if c.startswith("<") else range(K, n + 1) if c == C.AN else [int(c)]
                  for c, n in zip(chu, n_)]
        tong = _hang(md, "Tổng")[1].split("/")[0]
        for i, (a, n) in enumerate(zip(a_, n_)):
            if not (1 <= n - a < K and a >= K):
                continue
            assert chu[i] == C.AN, ("còn in tử số cạnh mẫu số", a, n, md)
            gt = {x for x in khoang[i] if not tong.isdigit() or int(tong) - x in _cac_tong(khoang[:i] + khoang[i + 1:])}
            if "[CẦN CHỦ NHIỆM QUYẾT" in md:
                cho += 1
                continue
            assert len(gt) >= 2, (a_, n_, md)
            an += 1
    assert an >= 150 and cho < 25, (an, cho)


def _khop(chu: str, so: int) -> bool:
    return 1 <= so < K if chu == "< 5" else so >= K if chu == C.AN else so == int(chu)


HANG_CHEO, COT_CHEO = ("h0", "h1", "h2"), ("Hài lòng", "Bình thường", "Không hài lòng")


def _bang_cheo_da_in(md: str, a: list[list[int]]) -> tuple[list[list[str]], list[list[int]]]:
    """(chữ từng ô, số thật từng ô kể cả hàng và cột tổng) theo đúng các mức công cụ đã gộp («h0 hoặc h1»)."""
    dong = [C.tach_hang(d) for d in md.split("\n") if d.startswith("| ")]
    cot, hang = ([[ten.index(x) for x in re.split(r", | hoặc ", t)] for t in ds]
                 for ten, ds in ((COT_CHEO, dong[0][1:-1]), (HANG_CHEO, [d[0] for d in dong[1:-1]])))
    day = [[sum(a[i][j] for i in h for j in c) for c in cot] for h in hang]
    day = [[*h, sum(h)] for h in day]
    return [d[1:] for d in dong[1:]], [*day, [sum(c) for c in zip(*day)]]


@pytest.mark.parametrize("gop", [False, True], ids=["chi_che", "gop_roi_che"])
@pytest.mark.parametrize("bo_tong", [False, True], ids=["giu_tong", "bo_tong"])
def test_liet_ke_bang_cheo_ba_muc(bo_tong, gop):
    """17, 2, 1 trên tổng 20: hai ô nhỏ đã ghi «< 5» mà 17 cạnh 20 vẫn cho biết 3 người còn lại."""
    ngau = random.Random(26122026)
    so_o = cho = 0
    for _ in range(60):
        a = [[ngau.choice([0, 1, 2, 3, 9, 14, 30]) for _ in range(3)] for _ in range(3)]
        d = [f"| Mức | {' | '.join(COT_CHEO)} | Tổng |", "|---|---|---|---|---|"]
        d += [f"| {t} | " + " | ".join(map(str, [*h, sum(h)])) + " |"
              for t, h in zip((*HANG_CHEO, "Tổng"), [*a, [sum(c) for c in zip(*a)]])]
        md, _ = _che("\n".join(d), bo_tong=bo_tong, gop=gop)
        if "[CẦN CHỦ NHIỆM QUYẾT" in md:
            cho += 1
            continue
        assert C.kiem_ban_thao(md, K, True)["vi_pham"] == [], md
        in_ra, day = _bang_cheo_da_in(md, a)
        h_, c_ = len(day) - 1, len(day[0]) - 1
        assert gop or (h_, c_) == (3, 3)
        # (ô, ô tổng của hàng hoặc cột chứa nó) mà phần còn lại dưới 5 người
        cap = [((i, j), t) for i in range(h_) for j in range(c_) for t in ((i, c_), (h_, j))
               if day[i][j] >= K and 1 <= day[t[0]][t[1]] - day[i][j] < K]
        for (i, j), t in cap:
            assert not (in_ra[i][j].isdigit() and in_ra[t[0]][t[1]].isdigit()), (day, in_ra)
        gt: dict = {c: set() for c in cap}
        thu = [[x for x in range(max(0, day[i][j] - 4), day[i][j] + 5) if _khop(in_ra[i][j], x)]
               for i in range(h_) for j in range(c_)]
        for b in itertools.product(*thu):
            m = [[*b[c_ * i:c_ * i + c_], sum(b[c_ * i:c_ * i + c_])] for i in range(h_)]
            if not all(_khop(in_ra[i][c_], m[i][c_]) for i in range(h_)):
                continue
            m.append([sum(c) for c in zip(*m)])
            if all(_khop(in_ra[h_][j], m[h_][j]) for j in range(c_ + 1)):
                for (o, t), s in gt.items():
                    s.add(m[t[0]][t[1]] - m[o[0]][o[1]])
                if all(len(s) >= 2 for s in gt.values()):
                    break
        for c, s in gt.items():
            assert len(s) >= 2, (day, in_ra, c, s)
            so_o += 1
    assert so_o >= 25 and cho < 30, (so_o, cho)


# ─────────────────────────────────────────── câu văn
AN_20 = "không nêu/20 (tỷ lệ và khoảng tin cậy không nêu vì phần còn lại của nhóm dưới 5 người)"


@pytest.mark.parametrize("cau, moi", [
    ("Tỷ lệ hài lòng là 17/20 = 85,0% (KTC 95%: 64,0–94,8).", f"Tỷ lệ hài lòng là {AN_20}."),
    ("Tỷ lệ hài lòng là 85,0% (17/20; KTC 95% 64,0–94,8).", f"Tỷ lệ hài lòng là {AN_20}."),
    ("Nhóm chứng: 38/40 (95,0%); nhóm can thiệp: 17/40 (42,5%).",
     "Nhóm chứng: không nêu/40; nhóm can thiệp: 17/40 (42,5%)."),
    ("Hài lòng: 996 người bệnh (99,6%).", "Hài lòng: (không nêu số người bệnh)."),
    ("Có 20/20 người (100%) hoàn thành.", None), ("Trả lời đúng 17/20 câu.", None),
    ("Tỷ lệ là 85,0% (850/1000).", None), ("Có 4998 người (100,0%) hài lòng.", None),
])
def test_cau_van_co_phan_con_lai_duoi_k(cau, moi):
    assert C.che_cau(cau, K, True)[0] == (moi or cau)
    assert C.che_cau(moi or cau, K, True)[0] == (moi or cau), "che lần hai không đổi gì"
    assert C.che_cau(cau, K)[0] == cau, "SAP không đòi thì câu giữ nguyên"
    loi = C.kiem_ban_thao(f"## III. KẾT QUẢ\n\n{cau}\n", K, True)["vi_pham"]
    assert bool(loi) == bool(moi) and all("phần còn lại của nhóm dưới 5 người" in x for x in loi)


def test_ty_le_dung_truoc_phan_so_cung_bi_bo_khi_tu_so_duoi_k():
    """Trước 26/12/2026 «15,0% (3/20)» thành «15,0% (< 5/20)»: 15% của 20 là 3."""
    moi = C.che_cau("Tử vong 15,0% (3/20; KTC 95% 5,2–36,0).", K)[0]
    assert moi == "Tử vong < 5/20 (tỷ lệ và khoảng tin cậy không nêu vì ô dưới 5 người)."
    assert C.che_cau(moi, K)[0] == moi


@pytest.mark.parametrize("cau, lo", [
    ("Tử vong 15,0% (< 5/20).", True), ("Tử vong < 5/20 (15,0%).", True), ("Tử vong < 5/20 = 15,0%.", True),
    ("Tử vong < 5/20 (95% CI 5,2–36,0).", True), ("Hài lòng không nêu/20 (85,0%).", True),
    ("Tử vong < 5/20; tái nhập viện 30/60 (50,0%).", False),
    ("Tử vong < 5/20 (tỷ lệ và khoảng tin cậy không nêu vì ô dưới 5 người).", False),
])
def test_cong_thay_tu_so_da_che_ma_con_ty_le(cau, lo):
    loi = C.kiem_ban_thao(f"## III. KẾT QUẢ\n\n{cau}\n", K)["vi_pham"]
    assert any("đã che mà còn tỷ lệ hoặc khoảng tin cậy" in x for x in loi) is lo, loi


def test_cau_lap_o_ban_luan_duoc_thay_theo():
    goc = "## III. KẾT QUẢ\n\nHài lòng: 38/40 (95,0%).\n\n## IV. BÀN LUẬN\n\nTỷ lệ 38/40 (95,0%) là cao.\n"
    md, nk = C.che_ban_thao(goc, K, con_lai=True)
    assert "Tỷ lệ không nêu/40 là cao." in md and "95,0%" not in md
    assert nk[0]["cach"] == "ghi «không nêu» vì phần còn lại của nhóm dưới 5 người"


def test_uoc_luong_tho_canh_tu_so_an_thi_de_nguoi_quyet():
    md = ("## III. KẾT QUẢ\n\nHài lòng: không nêu/20; 60/90.  \n"
          "Ước lượng thô (nhóm 1 so với 0): OR = 2,83 (95% CI 0,77–10,4)  \n")
    kq = C.kiem_ban_thao(md, K, True)
    assert kq["vi_pham"] == [] and len(kq["chua_do"]) == 1 and "người quyết giữ hay bỏ" in kq["chua_do"][0]


# ─────────────────────────────────────────── số tiếp cận, hình
TIEP_CAN = {"duoc_chon": 500, "khong_vao_buong_kham": 40, "khong_du_tieu_chuan": 30, "khong_gap_duoc": 10,
            "duoc_moi": 420, "dong_y": 400, "tu_choi": 20, "phieu_nhan_lai": 380, "phieu_mat": 20, "phieu_rut": 1,
            "phieu_loai": 2, "phieu_hop_le": 377}


def test_ty_le_dap_ung_khong_de_lo_phan_con_lai():
    """377 phiếu hợp lệ trong 380 phiếu nhận lại: 1 và 2 phiếu đã ghi «< 5» mà hiệu 3 vẫn lộ."""
    cu, moi = C.che_dap_ung(TIEP_CAN, K), C.che_dap_ung(TIEP_CAN, K, True)
    assert set(cu["che"]) == {"phieu_rut", "phieu_loai"}
    assert not moi["con"] and moi["che"]["phieu_nhan_lai"] == "an" and "phieu_hop_le" not in moi["che"]
    assert all(isinstance(x, str) for x in [*moi["che"], *moi["so"]]), "ô ảo không lọt ra ngoài"
    for tu, mau in C.TY_LE_DAP_UNG.values():
        con = moi["so"][mau] - moi["so"][tu]
        assert not (1 <= con < K and tu not in moi["che"] and mau not in moi["che"]), (tu, mau)
    # số nhận lại không còn tính được: đồng ý − mất phiếu cũng phải kín
    assert {"dong_y", "phieu_mat"} & set(moi["che"])


@pytest.mark.parametrize("js, duong", [
    ({"loai": "cot_ktc", "nhom": {"A": {"k": 17, "n": 20, "ty_le": .85}, "B": {"k": 60, "n": 90}}}, "nhom.A.k"),
    ({"loai": "likert", "cau_hoi": {"c1": {"n": 30, "dem": {"1": 0, "2": 27, "3": 0}}}}, "cau_hoi.c1.dem.2"),
    ({"loai": "chu_de", "n": 20, "chu_de": [{"chu_de": "a", "n": 18}, {"chu_de": "b", "n": 10}]}, "chu_de[0].n"),
    ({"loai": "km", "nhom": {"0": {"n": 60, "bien_co": 58}}}, "nhom.0.bien_co"),
    ({"loai": "thieu", "N": 100, "du_lieu_day_du": 97}, "du_lieu_day_du"),
])
def test_hinh_mang_so_dem_co_phan_con_lai_duoi_k(js, duong):
    assert C.so_nho_trong_hinh(js, K) == [], "SAP không đòi thì hình vẫn được nhúng"
    assert C.so_nho_trong_hinh(js, K, True) == [f"{duong}: phần còn lại"]


def test_toan_do_fagan_co_am_tinh_gia_duoi_k(tmp_path):
    (tmp_path / "G6_CD_analysis_summary.json").write_text(json.dumps({"dac_thu": {
        "lr_duong": 5.1, "lr_am": 0.18, "bang_2x2": {"tp": 17, "fp": 10, "fn": 3, "tn": 50}}}), encoding="utf-8",
        newline="\n")
    js = {"loai": "fagan", "lr_duong": {"lr": 5.1}, "lr_am": {"lr": 0.18}}
    assert C.ty_so_da_an(js, tmp_path, K) == [] and C.ty_so_da_an(js, tmp_path, K, True) != []


# ─────────────────────────────────────────── nối vào khâu dựng bài và cổng G7
@pytest.fixture
def de_tai(tmp_path) -> Path:
    return DTM.chep_mau(tmp_path / "goc" / "exports")


BAI = "## III. KẾT QUẢ\n\nHài lòng ở bàn A: 17/20 (85,0%).\n"


@pytest.mark.parametrize("cau, trang_thai", [(QUY_TAC, "PASS"), (f"{QUY_TAC}\n{CON_LAI}", "BLOCK"),
                                             (f"{QUY_TAC} Quy tắc này {KHONG_XET}", "PASS")])
def test_cong_g7_theo_dung_cau_cua_sap(de_tai, cau, trang_thai):
    _them_quy_tac(de_tai, cau + "\n")
    kq = G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, BAI)
    assert kq["status"] == trang_thai, kq
    assert ("áp cả cho phần còn lại của nhóm" in kq["evidence"]) == (trang_thai == "BLOCK")


def test_hinh_co_so_dem_lo_phan_con_lai_khong_duoc_nhung(de_tai):
    (de_tai / "bieu-bang").mkdir()
    js = {"loai": "cot_ktc", "nhom": {"A": {"k": 17, "n": 20}, "B": {"k": 60, "n": 90}}}
    (de_tai / "bieu-bang/cot.json").write_text(json.dumps(js), encoding="utf-8", newline="\n")
    hinh = [{"tep": "bieu-bang/cot.png", "loai": "cot_ktc", "mo_ta": "Tỷ lệ theo bàn"}]
    bai = "## III. KẾT QUẢ\n\nHài lòng: 60/90 (66,7%).\n\n![Hình 1. x](bieu-bang/cot.png)\n"
    _them_quy_tac(de_tai, QUY_TAC + "\n")
    assert G7A.hinh_cong_bo_g7(de_tai, hinh)[0] == hinh
    assert G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, bai)["status"] == "PASS"
    _them_quy_tac(de_tai, CON_LAI + "\n")
    giu, bo, _ = G7A.hinh_cong_bo_g7(de_tai, hinh)
    assert giu == [] and "cần gộp mức" in bo[0][1]
    kq = G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, bai)
    assert kq["status"] == "BLOCK" and "nhom.A.k: phần còn lại" in kq["evidence"]


def test_so_tiep_can_viet_tay_de_lo_phan_con_lai_thi_cong_thay():
    md = ("## III. KẾT QUẢ\n\n| Kết quả tiếp cận | Số người |\n|---|---|\n| Phiếu nhận lại | 380 |\n"
          "| Phiếu hợp lệ | 377 |\n")
    assert C._doi_chieu_nguon(md, K, None, TIEP_CAN) == []
    loi = C._doi_chieu_nguon(md, K, None, TIEP_CAN, (), True)
    assert len(loi) == 1 and "phần còn lại của phiếu hợp lệ" in loi[0]


def test_dau_cuoi_bai_word_va_cong(de_tai, monkeypatch):
    """91/94 người có kết cục: bài, tệp Word không nêu 91 hay 96,8%; người sửa tay thêm lại thì cổng thấy."""
    from docx import Document
    from test_g7_hoan_thien_20261004 import _chay_g7

    _manifest(de_tai)
    _them_quy_tac(de_tai, f"{QUY_TAC}\n{CON_LAI}\n")
    _ghi_so(de_tai, SO_LUONG, DTM.MAU)
    _ghi_tom_tat(de_tai, _tom_tat_nhi_phan(study=DTM.MAU, table1=BANG_1, primary_outcome={
        "outcome_type": "binary", "groups": ["0", "1"], "group_0": {"n": 94, "events": 91, "pct": 96.8},
        "group_1": {"n": 90, "events": 52, "pct": 57.8}, "p_value": 0.0001, "test": "Fisher"}))
    _chay_g7(de_tai.parents[1], DTM.MAU, monkeypatch)
    p = de_tai / f"G7_A8_MANUSCRIPT_{DTM.MAU}.md"
    md = p.read_text(encoding="utf-8")
    word = Document(str(de_tai / f"G7_A8_MANUSCRIPT_{DTM.MAU}.docx"))
    chu = "\n".join([x.text for x in word.paragraphs] + [c.text for t in word.tables for r in t.rows for c in r.cells])
    for bai in (md, chu):
        assert "không nêu/94" in bai and "52/90" in bai and "91/94" not in bai and "96,8%" not in bai
    assert C.ghi_chu_quy_tac(K, True).strip() in md
    nk = json.loads((de_tai / C.TEP_NHAT_KY.format(study=DTM.MAU)).read_text(encoding="utf-8"))
    assert nk["phan_con_lai"] is True and any("vì phần còn lại của nhóm" in x["cach"] for x in nk["bang_va_cau"])

    def o_08(text: str) -> str:
        p.write_text(text, encoding="utf-8", newline="\n")
        bao = G7Q.evaluate_study(DTM.MAU, de_tai, write=False, repo_root=de_tai.parents[1])
        return next(c for c in bao["automatic_criteria"] if c["id"] == "G7-AUTO-08")["evidence"]

    assert "áp cả cho phần còn lại của nhóm" in o_08(md) and "chỗ vi phạm" not in o_08(md)
    assert "phần còn lại của nhóm dưới 5 người" in o_08(md.replace("không nêu/94", "91/94 (96,8%)", 1))
