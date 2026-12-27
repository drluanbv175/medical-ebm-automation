# -*- coding: utf-8 -*-
"""Bộ che ô nhỏ khi công bố (`tools/che_o_nho.py`, 23/12/2026): đọc quy tắc của SAP, che bảng, câu, sơ đồ luồng, và
phép đo của cổng.

Mọi con số ở đây là DỮ LIỆU GIẢ đặt tay để thử — không phải kết quả nghiên cứu, không PII. Câu quy tắc cũng là câu
giả. Phép thử chống tính ngược KHÔNG dùng bộ giải của công cụ: nó liệt kê các bảng số nguyên khớp với những gì đã in
rồi đếm xem ô «< k» còn mấy giá trị khả dĩ.
"""
from __future__ import annotations

import itertools
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import che_o_nho as C  # noqa: E402

K = 5
QUY_TAC = ("ở bảng và hình công bố, hàng nào có dưới 5 người thì gộp sang hàng kế bên; gộp rồi mà còn dưới 5 người thì "
           "ghi «< 5»")


def _che(bang: str, **kw) -> tuple[str, list]:
    """Che một bảng đứng trong phần Kết quả; trả (phần sau tiêu đề, nhật ký)."""
    md, nk = C.che_ban_thao(f"## III. KẾT QUẢ\n\n{bang.strip()}\n", K, **kw)
    return md, nk


def _hang(md: str, nhan: str) -> list[str]:
    return next(C.tach_hang(d) for d in md.split("\n") if d.startswith(f"| {nhan} |"))


# ═════════════════════════════════════════════════════════════════════════════ 1. Đọc quy tắc từ SAP
@pytest.mark.parametrize("cau, trang_thai, nguong", [
    (QUY_TAC, C.CO, 5),
    ("Trong bảng công bố, nhóm dưới mười người thì ghi «< 10».", C.CO, 10),
    ("Nhóm có ít hơn 7 người bệnh thì không trình bày số đếm riêng.", C.CO, 7),
    ("Tuổi trình bày trung bình và độ lệch chuẩn.", C.KHONG_CO, None),
    # ngưỡng của mô hình, của tỷ lệ thiếu dữ liệu: không phải quy tắc công bố
    ("Mức của biến có dưới 20 người thì gộp với mức liền kề trước khi vào mô hình.", C.KHONG_CO, None),
    ("Biến thiếu dưới 5% thì không trình bày riêng.", C.KHONG_CO, None),
    # mệnh đề mô hình đứng cùng dòng với «bảng công bố», mà dòng ấy không định ngưỡng nào khi công bố: 20 là ngưỡng
    # của mô hình, nhận nhầm thì mọi ô dưới 20 người bị che
    ("Mọi bảng công bố theo mẫu của tạp chí; mô hình bỏ biến có mức dưới 20 người, không gộp.", C.KHONG_CO, None),
    # nhắc quy tắc mà không có con số, hoặc hai con số khác nhau ⇒ không tự chọn
    ("Trong mọi bảng công bố, gộp nhóm quá ít người.", C.KHONG_DOC_DUOC, None),
    ("Khi công bố, ô dưới 5 người bị che; ô dưới 10 người gộp trong bảng.", C.KHONG_DOC_DUOC, None),
])
def test_doc_quy_tac_tu_sap(cau, trang_thai, nguong):
    qt = C.doc_quy_tac(f"### §3 THỐNG KÊ MÔ TẢ\n- {cau}\n")
    assert (qt["trang_thai"], qt["nguong"]) == (trang_thai, nguong), qt
    assert bool(qt["ly_do"]) == (trang_thai == C.KHONG_DOC_DUOC)


def test_doc_cach_gop_va_cach_bo_tong():
    qt = C.doc_quy_tac(f"- {QUY_TAC}")
    assert qt["gop"] is True and qt["bo_tong"] is False
    qt = C.doc_quy_tac("- Khi công bố, ô dưới 5 người ghi «< 5» và không trình bày tổng hàng, tổng cột cho phép tính "
                       "ngược.")
    assert qt["gop"] is False and qt["bo_tong"] is True
    assert qt["cau"] and "không trình bày tổng hàng" in qt["cau"][0], "nhật ký cần nguyên câu của SAP"
    # cách làm viết ở mệnh đề sau của cùng dòng vẫn thuộc quy tắc; «không gộp» không phải là cho gộp
    qt = C.doc_quy_tac("- Mọi bảng công bố ghi «< 5» cho ô dưới 5 người, không gộp mức; bỏ tổng hàng và tổng cột.")
    assert (qt["nguong"], qt["gop"], qt["bo_tong"]) == (5, False, True)
    assert "bỏ tổng hàng và tổng cột" in " ".join(qt["cau"])
    # hàng của bảng lịch sử sửa đổi kể cả ngưỡng mô hình lẫn quy tắc công bố: không thành ngưỡng thứ hai
    qt = C.doc_quy_tac("| 0.9 | 2026-01-02 | Mức dưới 12 người được gộp trước khi hồi quy; có quy tắc công bố ô nhỏ |\n"
                       "- Mọi bảng công bố ghi «< 5» cho ô dưới 5 người; mô hình bỏ biến có mức dưới 20 người, không "
                       "gộp.")
    assert (qt["trang_thai"], qt["nguong"]) == (C.CO, 5)
    qt = C.doc_quy_tac("- Mọi bảng công bố ghi «< 5» cho ô dưới 5 người. Mức quá ít người gộp với mức liền kề.\n"
                       "- Biến hiếm: bỏ tổng điểm khỏi mô hình.")
    assert (qt["nguong"], qt["gop"], qt["bo_tong"]) == (5, True, False)


# ═════════════════════════════════════════════════════════════════════════════ 2. Bảng
BANG_1 = """
| Biến | Nhóm `A` (N=100) | Nhóm `B` (N=120) | p |
|---|---|---|---|
| Tuổi | 60,1 ± 3,2 | 61,0 ± 4,1 | 0,40 |
| Bệnh kèm | 3 (3%) | 60 (50%) | 0,01 |
| Dị ứng | 0 (0%) | 12 (10%) | 0,02 |
"""


def test_o_nho_ghi_nho_hon_k_so_0_giu_nguyen_o_du_nguoi_giu_nguyen():
    md, nk = _che(BANG_1)
    assert _hang(md, "Bệnh kèm") == ["Bệnh kèm", "< 5", "60 (50%)", "0,01"]
    assert _hang(md, "Dị ứng") == ["Dị ứng", "0 (0%)", "12 (10%)", "0,02"]
    assert _hang(md, "Tuổi") == ["Tuổi", "60,1 ± 3,2", "61,0 ± 4,1", "0,40"]
    assert C.ghi_chu_quy_tac(K) in md.split("\n")
    assert [e["hang"] for e in nk] == ["Bệnh kèm"] and "3 (3%)" not in str(nk), "nhật ký không chép số thật"


def test_khong_o_nao_nho_thi_tra_nguyen_van():
    goc = "## III. KẾT QUẢ\n" + BANG_1.replace("3 (3%)", "30 (30%)")
    assert C.che_ban_thao(goc, K) == (goc, [])


def test_tu_so_nho_ghi_tren_mau_so_bo_ty_le_va_khoang_tin_cay():
    md, _ = _che("""
| Nhóm | n/N | Tỷ lệ | 95% CI |
|---|---|---|---|
| Nam | 4/50 | 8,0% | 3–19% |
| Nữ | 10/60 | 16,7% | 9–28% |
""")
    assert _hang(md, "Nam") == ["Nam", "< 5/50", "—", "—"]
    assert _hang(md, "Nữ") == ["Nữ", "10/60", "16,7%", "9–28%"]


def test_muc_thu_bac_gop_voi_muc_lien_ke_muc_dinh_danh_gop_vao_khac():
    bang = """
| Biến | Toàn mẫu (N=100) |
|---|---|
| Mức độ | Nhẹ: 50 (50%); Vừa: 47 (47%); Nặng: 2 (2%); Rất nặng: 1 (1%) |
| Nghề | Nông dân: 40 (40%); Bộ đội: 3 (3%); Thợ: 50 (50%); Khác: 7 (7%) |
"""
    md, nk = _che(bang)
    assert _hang(md, "Mức độ")[1] == "Nhẹ: 50 (50%); Vừa, Nặng hoặc Rất nặng: 50 (50%)"
    assert _hang(md, "Nghề")[1] == "Nông dân: 40 (40%); Bộ đội hoặc Khác: 10 (10%); Thợ: 50 (50%)"
    assert {e["cach"] for e in nk} == {"gộp mức"}
    # mức liền kề ít người nhất, KHÔNG phải mức ít người nhất trong cả thang
    md, _ = _che("| Biến | Toàn mẫu (N=100) |\n|---|---|\n| Mức độ | Nhẹ: 10 (10%); Vừa: 60 (60%); Nặng: 3 (3%); "
                 "Rất nặng: 27 (27%) |")
    assert _hang(md, "Mức độ")[1] == "Nhẹ: 10 (10%); Vừa: 60 (60%); Nặng hoặc Rất nặng: 30 (30%)"
    # SAP chỉ cho che, không cho gộp ⇒ giữ đủ mức, che ô nhỏ
    md, _ = _che(bang, gop=False)
    assert "hoặc" not in _hang(md, "Nghề")[1] and "Bộ đội: < 5" in _hang(md, "Nghề")[1]


def test_bien_moi_nguoi_mot_muc_thi_khong_ke_muc():
    muc = "; ".join(f"Mã {i}: 3 (3%)" for i in range(40))
    md, _ = _che(f"| Biến | Toàn mẫu (N=120) |\n|---|---|\n| Mã | {muc} |")
    assert _hang(md, "Mã")[1] == "không nêu (40 mức, có mức dưới 5 người)"


# ─────────────────────────────────────────── chống tính ngược: liệt kê mọi bảng khớp, không dùng bộ giải của công cụ
def _bang_cheo(a: list[list[int]]) -> str:
    n, cot = sum(map(sum, a)), range(len(a[0]))
    d = ["| Mức | " + " | ".join(f"Nhóm {j}" for j in cot) + " | Tổng |", "|---" * (len(a[0]) + 2) + "|"]
    d += [f"| h{i} | " + " | ".join(f"{x} ({100 * x / n:.1f}%)" for x in h) + f" | {sum(h)} |" for i, h in enumerate(a)]
    return "\n".join([*d, "| Tổng | " + " | ".join(str(sum(h[j] for h in a)) for j in cot) + f" | {n} |"])


def _khop(chu: str, so: int) -> bool:
    """Con số `so` có thể đứng sau chữ đã in `chu` hay không («không nêu» = từ 5 người trở lên)."""
    return 1 <= so < K if chu == "< 5" else so >= K if chu == C.AN else so == int(chu.split()[0])


def _gia_tri_kha_di(in_ra: list[list[str]], goc: list[list[int]]) -> dict[tuple, set]:
    """Giá trị còn khả dĩ của từng ô «< 5» (kể cả ô tổng), bằng cách thử các bảng số nguyên khớp với mọi chữ đã in.
    Ô «không nêu» chỉ thử quanh số thật (±4): tìm được hai giá trị trong vùng đó là đủ chứng minh không tính ngược
    được."""
    m, n = len(goc), len(goc[0])

    def thu(i: int, j: int) -> list[int]:
        return [x for x in range(max(0, goc[i][j] - 4), goc[i][j] + 5) if _khop(in_ra[i][j], x)]

    hang = [[h for h in itertools.product(*(thu(i, j) for j in range(n))) if _khop(in_ra[i][n], sum(h))]
            for i in range(m)]
    ra: dict[tuple, set] = {(i, j): set() for i in range(m + 1) for j in range(n + 1) if in_ra[i][j] == "< 5"}
    for b in itertools.product(*hang):
        day = [[*h, sum(h)] for h in b]
        day.append([sum(c) for c in zip(*day)])
        if all(_khop(in_ra[m][j], day[m][j]) for j in range(n + 1)):
            for (i, j), gt in ra.items():
                gt.add(day[i][j])
            if all(len(gt) >= 2 for gt in ra.values()):
                break
    return ra


def _doc_bang_da_che(md: str, goc: list[list[int]]) -> tuple[list[list[str]], list[list[int]]]:
    """(chữ từng ô, số thật từng ô) theo đúng các mức công cụ đã gộp: hàng «h0 hoặc h1», cột «Nhóm 0 hoặc Nhóm 1»."""
    dong = [C.tach_hang(d) for d in md.split("\n") if d.startswith("| ")]
    cot, hang = ([[int(x) for x in re.findall(r"\d+", nhan)] for nhan in ds]
                 for ds in (dong[0][1:-1], [d[0] for d in dong[1:-1]]))
    return [d[1:] for d in dong[1:]], [[sum(goc[i][j] for i in h for j in c) for c in cot] for h in hang]


@pytest.mark.parametrize("gop", [False, True], ids=["chi_che", "gop_roi_che"])
@pytest.mark.parametrize("bo_tong", [False, True], ids=["giu_tong", "bo_tong"])
def test_khong_o_nho_nao_tinh_nguoc_duoc_liet_ke_het(bo_tong, gop):
    ngau = random.Random(20261223)
    so_o = so_cho = 0
    for _ in range(80):
        m, n = ngau.choice([(2, 2), (2, 3), (3, 2)])
        a = [[ngau.choice([0, 1, 3, 4, 6, 9, 14, 30]) for _ in range(n)] for _ in range(m)]
        if sum(map(sum, a)) < K:
            continue
        md, _ = _che(_bang_cheo(a), bo_tong=bo_tong, gop=gop)
        in_ra, a = _doc_bang_da_che(md, a)
        m, n = len(a), len(a[0])
        assert gop or (m, n) == (len(in_ra) - 1, len(in_ra[0]) - 1)
        for i, j in itertools.product(range(m), range(n)):
            assert (in_ra[i][j] == "< 5") == (1 <= a[i][j] < K), (a, in_ra)
        if "[CẦN CHỦ NHIỆM QUYẾT" in md:      # công cụ tự nhận không giấu được ⇒ có ô chờ cho người, không giả vờ
            so_cho += 1
            assert any(len(gt) < 2 for gt in _gia_tri_kha_di(in_ra, a).values()), ("báo khó mà thật ra đã giấu được", a)
            continue
        for o, gt in _gia_tri_kha_di(in_ra, a).items():
            assert len(gt) >= 2, (a, in_ra, o, gt)
            so_o += 1
    assert so_o >= 60 and so_cho < 30, (so_o, so_cho)


def test_bang_mot_chieu_hai_muc_an_ca_hai_vi_tong_la_n():
    md, _ = _che("""
**Phân bố giới (n = 60)**

| Mức | n | Tỷ lệ |
|---|---|---|
| Giới: nam | 57 | 95,0% |
| Giới: nữ | 3 | 5,0% |
""")
    assert _hang(md, "Giới: nam")[1:] == ["không nêu", "—"] and _hang(md, "Giới: nữ")[1:] == ["< 5", "—"]


def _hai_bang(nam: str, nu: str, tong: str, n_nam: int = 50, n_nu: int = 50) -> str:
    """Bảng một chiều in số nam, số nữ rồi tới bảng chéo cùng hai mức đó."""
    n = n_nam + n_nu
    return "\n".join(["## III. KẾT QUẢ", "", f"**Phân bố giới (n = {n})**", "", "| Mức | n | Tỷ lệ |", "|---|---|---|",
                      f"| Giới: nam | {n_nam} | {n_nam}% |", f"| Giới: nữ | {n_nu} | {n_nu}% |", "",
                      f"**Bảng chéo (n = {n})**", "", "| Mức | Đạt | Không đạt | Tổng |", "|---|---|---|---|",
                      f"| Giới: nam | {nam} |", f"| Giới: nữ | {nu} |", f"| Tổng | {tong} |", ""])


def test_tong_da_in_o_bang_khac_thi_khong_dua_vao_viec_an_tong():
    """SAP chọn bỏ tổng: tổng hàng «nam» đã in ở bảng một chiều nên bỏ ở bảng chéo không giấu được gì — cổng phải
    thấy."""
    md, _ = C.che_ban_thao(_hai_bang("3 (3%) | 47 (47%) | 50", "20 (20%) | 30 (30%) | 50", "23 | 77 | 100"), K,
                           bo_tong=True)
    assert C.kiem_ban_thao(md, K)["vi_pham"] == []
    # chỉ nhìn bảng chéo thì hai ô nhỏ là (3, 4) hoặc (4, 3); biết 50 nam từ bảng kia thì ra đúng 3
    hong = _hai_bang("< 5 | 47 (47%) | không nêu", "< 5 | 46 (46%) | không nêu", "7 | 93 | 100")
    assert any("tính ngược được" in x for x in C.kiem_ban_thao(hong, K)["vi_pham"])


@pytest.mark.parametrize("bo_tong", [False, True], ids=["giu_tong", "bo_tong"])
def test_khong_giau_duoc_thi_de_o_cho_chu_nhiem_khong_gia_vo_da_giau(bo_tong):
    """8 nam (đã in ở bảng một chiều) = 4 + 4: hai ô «< 5» cộng lại bằng 8 thì chỉ có thể là 4 và 4."""
    md, nk = C.che_ban_thao(_hai_bang("4 (4%) | 4 (4%) | 8", "60 (60%) | 32 (32%) | 92", "64 | 36 | 100", 8, 92), K,
                            bo_tong=bo_tong)
    assert "[CẦN CHỦ NHIỆM QUYẾT — quy tắc công bố ô nhỏ" in md and "hàng Giới: nam" in md
    assert any(e["cach"] == "chờ chủ nhiệm quyết" for e in nk)
    assert "4 (4%)" not in md, "chờ người quyết thì ô nhỏ vẫn phải che"


def test_cong_thay_o_chi_lo_khi_cong_tru_nhieu_dong_tong():
    """Ô «< 5» ở hàng B không lộ từ riêng dòng nào; (hàng A + hàng B) − (nhóm 1 + nhóm 2) mới trả lại đúng 3."""
    bang = """
| Mức | Nhóm 1 | Nhóm 2 | Nhóm 3 | Nhóm 4 | Tổng |
|---|---|---|---|---|---|
| A | không nêu | không nêu | 11 | 12 | 73 |
| B | không nêu | không nêu | < 5 | 14 | 77 |
| C | 15 | 16 | không nêu | không nêu | 86 |
| D | 17 | 18 | không nêu | không nêu | 95 |
| Tổng | 77 | 99 | 60 | 95 | 331 |
"""
    loi = C.kiem_ban_thao("## III. KẾT QUẢ\n" + bang, K)["vi_pham"]
    assert len(loi) == 1 and "hàng «B», cột «Nhóm 3»: tính ngược được" in loi[0]


# ═════════════════════════════════════════════════════════════════════════════ 3. Bảng chẩn đoán
CHAN_DOAN = """
**`CD`** Độ chính xác của xét nghiệm (n = 11)

| Chỉ số | Ước lượng | 95% CI | k/n |
|---|---|---|---|
| Độ nhạy | 0,75 | 0,30–0,95 | 3/4 |
| Độ đặc hiệu | 0,8571 | 0,49–0,97 | 6/7 |
| Giá trị tiên đoán dương | 0,75 | 0,30–0,95 | 3/4 |
| Giá trị tiên đoán âm | 0,8571 | 0,49–0,97 | 6/7 |

Tỷ số khả dĩ: LR+ = 5,2500; LR− = 0,2917
"""


def test_bang_chan_doan_an_ca_uoc_luong_va_ty_so_kha_di():
    md, _ = _che(CHAN_DOAN)
    assert _hang(md, "Độ nhạy")[1:] == ["—", "—", "< 5/< 5"]
    assert _hang(md, "Độ đặc hiệu") == ["Độ đặc hiệu", "—", "—", "6/không nêu"]
    assert "5,2500" not in md and "0,2917" not in md and "LR+ và LR− không nêu" in md
    assert C.kiem_ban_thao(md, K)["vi_pham"] == []
    con_lr = md.replace("LR+ và LR− không nêu vì cho tính ngược ô dưới 5 người", "LR+ = 5,2500; LR− = 0,2917")
    assert any("tỷ số khả dĩ" in x for x in C.kiem_ban_thao(con_lr, K)["vi_pham"])
    con_uoc = md.replace("| Độ nhạy | — |", "| Độ nhạy | 0,75 |")
    assert any("cho tính ngược" in x for x in C.kiem_ban_thao(con_uoc, K)["vi_pham"])


# ═════════════════════════════════════════════════════════════════════════════ 4. Câu văn
@pytest.mark.parametrize("cau, moi", [
    ("Nhóm chứng: 3/40 (7,5%); nhóm can thiệp: 17/40 (42,5%).", "Nhóm chứng: < 5/40; nhóm can thiệp: 17/40 (42,5%)."),
    ("Có 4 người bệnh từ chối và 12 người đồng ý.", "Có < 5 người bệnh từ chối và 12 người đồng ý."),
    ("Tái nhập viện ở 2 người (1,3%).", "Tái nhập viện ở < 5 người."),
    ("Phân nhóm nữ, n = 4.", "Phân nhóm nữ, n < 5."),
    ("Số biến cố ở nhóm chứng: 3", "Số biến cố ở nhóm chứng: < 5"),
])
def test_cau_van_in_so_nguoi_duoi_k(cau, moi):
    assert C.che_cau(cau, K)[0] == moi
    assert C.che_cau(moi, K)[0] == moi, "che lần hai không đổi gì"


@pytest.mark.parametrize("cau", [
    "Thu thập đến ngày 3/12/2026.", "Hai lần đo cách nhau 3 tháng.", "Hai kết quả do 2 người đánh giá độc lập.",
    "Nhóm dưới 5 người được gộp.", "Trung bình 4,2 người mỗi phòng.", "Không có người nào bỏ cuộc: 0/40.",
    "Trả lời đúng ở 3/4 câu.", "[CẦN — điền 3 người vào đây]", "OR = 2,1 (95% CI 1,1–4,0).",
])
def test_so_khong_phai_dem_nguoi_thi_giu(cau):
    assert C.che_cau(cau, K)[0] == cau


def test_ty_le_da_che_lap_o_ban_luan_duoc_thay_cau_trich_dan_thi_giu():
    goc = ("## III. KẾT QUẢ\n\nBiến cố: 3/40 (7,5%).\n\n## IV. BÀN LUẬN\n\nTỷ lệ 3/40 (7,5%) là thấp.\n\n"
           "Một nghiên cứu khác ghi 3/40 (7,5%) [12].\n")
    md, _ = C.che_ban_thao(goc, K)
    assert "Tỷ lệ < 5/40 là thấp." in md and "ghi 3/40 (7,5%) [12]" in md


# ═════════════════════════════════════════════════════════════════════════════ 5. Sơ đồ luồng
def _hop(buoc, n, loai="chinh", ly=()):
    return {"buoc": buoc, "n": n, "loai": loai, "ly_do": [{"ly_do": t, "n": x} for t, x in ly]}


def test_ly_do_loai_qua_it_nguoi_gop_vao_ly_do_khac():
    kq = C.che_luong({"": [_hop("Sàng lọc", 500), _hop("Loại trừ", 103, "loai", [("dưới 18 tuổi", 60), ("có thai", 41),
                                                                                  ("rút đồng ý", 2)]),
                           _hop("Phân tích", 397)]}, K)
    ly = kq["nhanh"][""][1]["ly_do"]
    assert [(d["ly_do"], d["n"]) for d in ly] == [("dưới 18 tuổi", 60), ("lý do khác", 43)]
    assert kq["nhanh"][""][1]["n"] == 103 and not kq["con"] and kq["nhat_ky"][0]["o"] == "rút đồng ý; có thai"


def test_hop_loai_duoi_k_gop_hoac_che_khong_de_tru_ra():
    # hai hộp loại kề nhau: gộp thành một bước đủ người
    kq = C.che_luong({"": [_hop("Sàng lọc", 100), _hop("Loại trừ", 20, "loai"), _hop("Đồng ý", 80),
                           _hop("Mất phiếu", 2, "loai"), _hop("Phân tích", 78)]}, K)
    assert [(b["buoc"], b["n"]) for b in kq["nhanh"][""]] == [
        ("Sàng lọc", 100), ("Loại trừ; mất phiếu", 22), ("Phân tích", 78)]
    # chỉ một hộp loại: che hộp loại và ẩn hộp trước nó, vì N phân tích luôn được in
    kq = C.che_luong({"": [_hop("Đồng ý", 80), _hop("Mất phiếu", 2, "loai"), _hop("Phân tích", 78)]}, K)
    assert [(b["n"], b.get("che")) for b in kq["nhanh"][""]] == [(None, "an"), (None, "nho"), (78, None)]
    assert kq["so_an"] == [80] and not kq["con"]
    # hai nhánh đều in N phân bổ và N phân tích ⇒ không giấu được, phải nói ra
    kq = C.che_luong({
        "": [_hop("Phân bổ", 100)],
        "A": [_hop("Phân bổ A", 50), _hop("Mất dấu", 3, "loai"), _hop("Phân tích A", 47)],
        "B": [_hop("Phân bổ B", 50), _hop("Mất dấu", 8, "loai"), _hop("Phân tích B", 42)]}, K)
    assert kq["con"] == ["Mất dấu"]


def test_so_do_dem_ban_ghi_khong_phai_nguoi_thi_khong_ap():
    prisma = {"": [_hop("Bản ghi được sàng lọc", 120), _hop("Nghiên cứu đưa vào tổng quan", 3)]}
    assert C.luong_dem_nguoi(prisma) is False
    assert C.luong_dem_nguoi({"": [_hop("Được mời", 120)]}) is True
    assert C.so_nho_trong_hinh({"loai": "so_do_luong", "nhanh": prisma}, K) == []


def test_so_che_khong_mang_so_that_va_cong_tru_van_la_che():
    s = C.SoChe(K)
    assert f"{s}" == "< 5" and str(s + 40) == str(100 - s) == str(C.SoChe()) == "không nêu số"
    assert s > 0 and not s == 0 and not hasattr(s, "n")


def test_so_tiep_can_dung_mot_mat_na_ty_le_dap_ung_chung_duoc_giu():
    so = {"duoc_chon": 500, "khong_vao_buong_kham": 40, "khong_du_tieu_chuan": 30, "khong_gap_duoc": 3, "duoc_moi": 427,
          "dong_y": 400, "tu_choi": 27, "phieu_nhan_lai": 398, "phieu_mat": 2, "phieu_rut": 0, "phieu_loai": 6,
          "phieu_hop_le": 392}
    mn = C.che_dap_ung(so, K)
    assert mn["che"]["khong_gap_duoc"] == mn["che"]["phieu_mat"] == "nho" and not mn["con"]
    assert "phieu_hop_le" not in mn["che"] and "mau_dap_ung" not in mn["che"], \
        "tử và mẫu của tỷ lệ đáp ứng chung phải còn"
    assert 427 in mn["so_an"], "số người được mời phải ẩn: 430 − 427 trả lại ô 3 người"
    # chỉ một ô nhỏ: ẩn mẫu số rẻ hơn về số ô, nhưng phải chọn cách khác để tỷ lệ đáp ứng chung còn đủ tử và mẫu
    mn = C.che_dap_ung({**so, "phieu_nhan_lai": 390, "phieu_mat": 10, "phieu_hop_le": 384}, K)
    assert "mau_dap_ung" not in mn["che"] and not mn["con"]


# ═════════════════════════════════════════════════════════════════ 6. Phép đo của cổng — độc lập với bộ dựng
@pytest.mark.parametrize("bang, chu", [
    ("| Biến | Toàn mẫu (N=100) |\n|---|---|\n| Dị ứng | 3 (3%) |", "in 3 người"),
    ("| Mức | Đạt | Không đạt | Tổng |\n|---|---|---|---|\n| A | < 5 | 47 (47%) | 50 |\n"
     "| B | 20 (20%) | 30 (30%) | 50 |", "tính ngược được"),
    ("| Biến | Toàn mẫu (N=100) |\n|---|---|\n| Dị ứng | < 10 |", "khác ngưỡng 5"),
    ("| Nhóm | n/N | Tỷ lệ |\n|---|---|---|\n| Nam | < 5/50 | 8,0% |", "ô đã che mà còn Tỷ lệ"),
    ("| Biến | Nhóm `A` (n=3) | Nhóm `B` (n=60) |\n|---|---|---|\n| Dị ứng | 0 (0%) | 12 (20%) |",
     "nhóm «Nhóm `A` (n=3)»"),
    ("Có 2 người bệnh ngừng thuốc.", "in số người dưới 5"),
    ("[CẦN CHỦ NHIỆM QUYẾT — quy tắc công bố ô nhỏ: thử; gộp nhóm]", "còn ô chờ chủ nhiệm quyết"),
])
def test_cong_thay_tung_kieu_vi_pham(bang, chu):
    kq = C.kiem_ban_thao(f"## III. KẾT QUẢ\n\n{bang}\n", K)
    assert any(chu in x for x in kq["vi_pham"]), kq


def test_cong_khong_biet_cot_la_gi_thi_noi_chua_do_duoc():
    kq = C.kiem_ban_thao("## III. KẾT QUẢ\n\n| Hạng | Alpha tự đặt |\n|---|---|\n| x | 3 |\n", K)
    assert kq["vi_pham"] == [] and kq["chua_do"] == [] and kq["so_o"] == 0
    kq = C.kiem_ban_thao("## III. KẾT QUẢ\n\n| Hạng | Đại lượng lạ |\n|---|---|\n| x | 3 |\n", K)
    assert kq["vi_pham"] == [] and any("chưa biết «3» có phải số người" in x for x in kq["chua_do"])


def test_uoc_luong_tho_canh_tu_so_da_che_thi_de_nguoi_quyet():
    md = ("## III. KẾT QUẢ\n\nTác hại: < 5/118; < 5/100.  \n"
          "Ước lượng thô (nhóm 1 so với 0): OR = 1,20 (95% CI 0,3–4,1)  \n")
    kq = C.kiem_ban_thao(md, K)
    assert kq["vi_pham"] == [] and len(kq["chua_do"]) == 1 and "người quyết giữ hay bỏ" in kq["chua_do"][0]
    sang_muc_khac = md.replace("Ước lượng thô", "**§4 Kết cục phụ:**\n\nƯớc lượng thô")
    assert C.kiem_ban_thao(sang_muc_khac, K)["chua_do"] == [], "ô che của phân tích trước không kéo sang phân tích sau"


def test_so_nho_trong_tep_so_lieu_canh_hinh():
    assert C.so_nho_trong_hinh({"loai": "cot", "muc": [{"ten": "a", "n": 40}, {"ten": "b", "n": 3}]}, K) == ["muc[1].n"]
    assert C.so_nho_trong_hinh({"loai": "cot", "muc": [{"ten": "a", "n": 0}, {"ten": "b", "n": 40}]}, K) == []
    assert C.so_nho_trong_hinh({"loai": "forest", "n": 3}, K) == [], "hình gộp đếm nghiên cứu, không đếm người"


def test_hinh_luong_con_tinh_nguoc_duoc_thi_bao():
    def js(n_giua: dict) -> dict:
        return {"loai": "so_do_luong", "nhanh": {"": [
            {"buoc": "Đồng ý", "loai": "chinh", **n_giua},
            {"buoc": "Mất phiếu", "n": None, "che": "nho", "nguong": 5, "loai": "loai"},
            {"buoc": "Phân tích", "n": 78, "loai": "chinh"}]}}

    assert C.kiem_hinh_luong(js({"n": 80}), K) == ["Mất phiếu"]
    assert C.kiem_hinh_luong(js({"n": None, "che": "an"}), K) == []
