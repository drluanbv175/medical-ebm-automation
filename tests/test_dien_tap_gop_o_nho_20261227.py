# -*- coding: utf-8 -*-
"""Bộ che ô nhỏ gộp mức trước khi che (27/12/2026, chạy thử trọn một đề tài trên dữ liệu giả): một mức dưới 5 người từng
làm phần lớn ô của bảng thành «không nêu» mà nhóm nhỏ vẫn tính ngược ra được từ cỡ mẫu của bài. Số tự đặt, không PII."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
import che_o_nho as C  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402

K = 5


def _pt(x: float) -> str:
    return f"{100 * x:.1f}".replace(".", ",")


def _ty(n: int, mau: int) -> str:
    lo, hi = P.wilson(n, mau)
    return f"{_pt(n / mau)}% | {_pt(lo)}–{_pt(hi)}%"


def _che(bang: str) -> str:
    return C.che_ban_thao(f"## III. KẾT QUẢ\n\n{bang}\n", K)[0]


def _mot_chieu(hang, n: int) -> str:
    return "\n".join(["| Mức | n | Tỷ lệ | 95% CI |", "|---|---|---|---|",
                      *(f"| {t} | {x} | {_ty(x, n)} |" for t, x in hang)])


def _phan_so(hang) -> str:
    return "\n".join(["| Mức | n/N | Tỷ lệ | 95% CI |", "|---|---|---|---|",
                      *(f"| {t} | {x}/{n} | {_ty(x, n)} |" for t, x, n in hang)])


def _cheo(a, hang, cot) -> str:
    n = sum(map(sum, a))

    def o(x: int) -> str:
        return f"{x} ({_ty(x, n).replace('% | ', '%; ')})"

    return "\n".join([f"| Mức | {' | '.join(cot)} | Tổng |", "|" + "---|" * (len(cot) + 2),
                      *(f"| {t} | {' | '.join(map(o, h))} | {sum(h)} |" for t, h in zip(hang, a)),
                      f"| Tổng | {' | '.join(str(sum(h[j] for h in a)) for j in range(len(cot)))} | {n} |"])


# ───────────────────────── bảng một chiều ─────────────────────────
def test_hang_gop_co_du_ty_le_va_khoang_tin_cay():
    """11 + 3 người trên 120: hàng gộp in 14, tỷ lệ và khoảng Wilson của 14/120, không để «—»."""
    md = _che(_mot_chieu([("G1", 60), ("G2", 43), ("G3", 11), ("G4", 3), ("G5", 3)], 120))
    assert "| G3 | 11 |" in md and f"| G4 hoặc G5 | 6 | {_ty(6, 120)} |" in md and "không nêu |" not in md


def test_muc_ngoai_thang_khong_gop_voi_mot_bac_cua_thang():
    """«G4» 3 người gộp với «G3», không gộp với «Chưa có creatinin dùng được» dù hàng đó đứng kề và ít người hơn."""
    md = _che(_mot_chieu([("G1", 60), ("G2", 40), ("G3", 11), ("G4", 3), ("Chưa có creatinin dùng được", 6)], 120))
    assert f"| G3 hoặc G4 | 14 | {_ty(14, 120)} |" in md and "| Chưa có creatinin dùng được | 6 |" in md


def test_khoang_khong_phai_wilson_thi_hang_gop_khong_bia_khoang():
    bang = _mot_chieu([("G1", 60), ("G2", 43), ("G3", 14), ("G4", 3)], 120)
    goc = next(d for d in bang.split("\n") if d.startswith("| G3 |"))
    sai = goc.rsplit(" | ", 1)[0] + " | 5,0–20,0% |"  # khoảng tính cách khác (vd theo cụm)
    md = _che(bang.replace(goc, sai))
    assert "| G3 hoặc G4 | 17 | 14,2% | — |" in md


# ───────────────────────── bảng n/N theo mức ─────────────────────────
HANG = [("Nhóm: nội trú", 20, 60), ("Nhóm: ngoại trú", 10, 40), ("Nhóm: dịch vụ", 7, 16), ("Nhóm: khác", 2, 4),
        ("Giới: nam", 18, 57), ("Giới: nữ", 21, 63)]


def test_mau_so_duoi_k_gop_voi_muc_khac_cua_cung_bien():
    md = _che(_phan_so(HANG))
    assert f"| Nhóm: dịch vụ hoặc khác | 9/20 | {_ty(9, 20)} |" in md
    assert "không nêu |" not in md and "| Giới: nam | 18/57 |" in md and "/4 |" not in md


def test_tu_so_nho_tren_mau_so_du_nguoi_thi_khong_gop():
    md = _che(_phan_so([("Nhóm: a", 20, 60), ("Nhóm: b", 3, 40), ("Nhóm: c", 7, 20)]))
    assert "| Nhóm: b | < 5/40 | — | — |" in md and "hoặc" not in md.split("| Mức |")[1]


# ───────────────────────── bảng chéo ─────────────────────────
def test_bang_cheo_gop_ca_hang_lan_cot_co_tong_duoi_k():
    a = [[30, 12, 1], [25, 9, 1], [8, 7, 0], [1, 1, 0]]
    md = _che(_cheo(a, ["G1", "G2", "G3", "G4"], ["A1", "A2", "A3"]))
    assert "| Mức | A1 | A2 hoặc A3 | Tổng |" in md and "| Tổng | 64 | 31 | 95 |" in md
    for nhan, x, y, tong in (("G1", 30, 13, 43), ("G2", 25, 10, 35), ("G3 hoặc G4", 9, 8, 17)):
        o = [f"{n} ({_ty(n, 95).replace('% | ', '%; ')})" for n in (x, y)]
        assert f"| {nhan} | {o[0]} | {o[1]} | {tong} |" in md
    assert "không nêu |" not in md and "< 5 |" not in md


def test_bang_cheo_tong_du_nguoi_thi_khong_gop_chi_che():
    md = _che(_cheo([[30, 12, 6], [25, 3, 9], [8, 7, 10]], ["G1", "G2", "G3"], ["A1", "A2", "A3"]))
    assert "| Mức | A1 | A2 | A3 | Tổng |" in md and "< 5" in md.split("| Mức |")[1]


def test_so_cua_muc_da_gop_khong_con_la_so_da_in_o_noi_khac():
    """Bảng một chiều gộp «G4» vào «G3» nên số riêng của G4 không còn in ở đâu; bảng chéo không được giữ nó lại."""
    dong = _mot_chieu([("G1", 60), ("G2", 43), ("G3", 14), ("G4", 3)], 120).split("\n")
    khoi = ["## III. KẾT QUẢ", "", *dong, ""]
    assert C._da_in(khoi, K).get("g4") is None and C._da_in(khoi, K).get("g3") is None
    assert C._da_in(khoi, K).get("g1") == 60 and C._da_in(khoi, K, gop=False).get("g3") == 14


def test_cong_do_ban_da_gop_khong_bao_loi():
    for bang in (_phan_so(HANG), _cheo([[30, 12, 1], [25, 9, 1], [8, 7, 0], [1, 1, 0]], ["G1", "G2", "G3", "G4"],
                                       ["A1", "A2", "A3"])):
        assert C.kiem_ban_thao(_che(bang), K)["vi_pham"] == []


#: bảng chéo in số trần, tổng của G2 và G3 đã ẩn; tổng của G3 là 14 nên ô «< 5» đúng bằng 2
CHEO_TRAN = """| Mức | A1 | A2 | A3 | Tổng |
|---|---|---|---|---|
| G1 | 30 | 20 | 10 | 60 |
| G2 | 20 | không nêu | 10 | không nêu |
| G3 | 6 | < 5 | 6 | không nêu |
| Tổng | 56 | không nêu | 26 | không nêu |"""


def _hai_bang(hang) -> str:
    return f"## III. KẾT QUẢ\n\n{_mot_chieu(hang, 120)}\n\nPhân bố hai chiều.\n\n{CHEO_TRAN}\n"


def test_bang_cheo_so_tran_khong_bi_doc_thanh_bang_mot_chieu():
    """Cột «A1», «A2» in số trần nên không nhận ra tên; bảng từng bị coi là bảng một cột đếm và số của cột cuối (6) đè
    lên tổng thật của hàng (14)."""
    assert C._da_in(["## III. KẾT QUẢ", "", *CHEO_TRAN.split("\n"), ""], K) == {"g1": 60}
    md = _hai_bang([("G1", 60), ("G2", 43), ("G3", 14)])
    assert C._da_in(md.split("\n"), K) == {"g1": 60, "g2": 43, "g3": 14}


def test_cong_do_bao_o_nho_tinh_nguoc_duoc_tu_tong_in_o_bang_khac():
    loi = C.kiem_ban_thao(_hai_bang([("G1", 60), ("G2", 43), ("G3", 14)]), K)["vi_pham"]
    assert len(loi) == 1 and "hàng «G3», cột «A2»: tính ngược được ô «< 5»" in loi[0]


def test_cong_do_doc_dung_so_dang_in_ke_ca_khi_con_muc_nho():
    """Bản thảo còn in «G4: 3 người»: cổng nêu cả hai lỗi trong một lượt, không tự coi G4 đã gộp vào G3."""
    loi = C.kiem_ban_thao(_hai_bang([("G1", 60), ("G2", 43), ("G3", 14), ("G4", 3)]), K)["vi_pham"]
    assert [x for x in loi if "in 3 người" in x] and [x for x in loi if "hàng «G3», cột «A2»: tính ngược" in x]


@pytest.mark.parametrize("nhan, ngoai", [
    ("Chưa có kết quả dùng được", True), ("Không phân loại được", True), ("Thiếu", True), ("Không rõ", True),
    ("G3a", False), ("Không hài lòng", False), ("Không bệnh", False), ("Chưa đạt đích", False)])
def test_nhan_ngoai_thang(nhan, ngoai):
    assert bool(C._NGOAI_THANG.match(C._chuan(nhan))) is ngoai


def test_so_nguoi_thieu_du_lieu_o_nhan_hang_cung_ghi_nho_hon():
    """Câu văn ghi «< 5 người thiếu số đo» mà nhãn hàng của Bảng 1 còn «(thiếu 3)»: hai cách viết của một con số."""
    bang = ("| Biến | Toàn bộ (N = 98) |\n|---|---|\n| Tuổi (năm) (thiếu 3) | 47,0 [37,0–57,0] |\n"
            "| Cân nặng (kg) (thiếu 12) | 60,1 ± 9,8 |")
    md = f"## III. KẾT QUẢ\n\n{bang}\n"
    ra, nk = C.che_ban_thao(md, 5)
    assert "| Tuổi (năm) (thiếu < 5) |" in ra and "| Cân nặng (kg) (thiếu 12) |" in ra and len(nk) == 1
    assert any("in số người thiếu dưới 5" in x for x in C.kiem_ban_thao(md, 5)["vi_pham"])
    assert C.kiem_ban_thao(ra, 5)["vi_pham"] == []
    assert re.search(TB.THIEU_TUNG_BIEN, "Tuổi (năm) (thiếu < 5)")  # vẫn là bằng chứng của STROBE mục 14b


# ───────────────────────── tổng các mức khi có người thiếu dữ liệu ─────────────────────────
def _nhom_mau(o: str, ab: str, thieu: bool) -> str:
    """60 người, 35 người chưa định nhóm máu: 10 + 7 + 6 + 2 = 25."""
    hang = [("A", "10 (40,0%)", "100 (41,7%)"), ("B", "7 (28,0%)", "70 (29,2%)"), ("O", o, "50 (20,8%)"),
            ("AB", ab, "20 (8,3%)")] + ([("thiếu dữ liệu", "35", "0")] if thieu else [])
    return "\n".join(["| Đặc điểm | Nhóm X (n = 60) | Nhóm Y (n = 240) |", "|---|---|---|",
                      *(f"| Nhóm máu: {t} | {x} | {y} |" for t, x, y in hang)])


@pytest.mark.parametrize("thieu", [True, False])
def test_o_nho_khong_tinh_nguoc_duoc_qua_so_nguoi_thieu(thieu):
    """«< 5» cạnh 10, 7, 6 người và 35 người thiếu trên N = 60 thì ai cũng trừ ra 2; bảng không in số thiếu mà in tỷ
    lệ thì 10 (40,0%) cũng cho biết mẫu số 25."""
    lo = C.kiem_ban_thao(f"## III. KẾT QUẢ\n\n{_nhom_mau('6 (24,0%)', '< 5', thieu)}\n", K)["vi_pham"]
    assert len(lo) == 1 and "hàng «Nhóm máu: AB»" in lo[0] and "tính ngược được" in lo[0]
    ra = _che(_nhom_mau("6 (24,0%)", "2 (8,0%)", thieu))
    assert "| Nhóm máu: AB | < 5 | 20 (8,3%) |" in ra and "| Nhóm máu: O | không nêu | 50 (20,8%) |" in ra
    assert "| Nhóm máu: A | 10 (40,0%) | 100 (41,7%) |" in ra
    assert C.kiem_ban_thao(ra, K)["vi_pham"] == []


def test_bang_khong_in_ty_le_thi_so_nguoi_thieu_cho_biet_tong_cac_muc():
    dong = ["| Đặc điểm | Nhóm X (n = 60) |", "|---|---|", *(f"| Nhóm máu: {t} | {x} |" for t, x in (
        ("A", 10), ("B", 7), ("O", 6), ("AB", "< 5"), ("thiếu dữ liệu", 35)))]
    lo = C.kiem_ban_thao("## III. KẾT QUẢ\n\n" + "\n".join(dong) + "\n", K)["vi_pham"]
    assert len(lo) == 1 and "hàng «Nhóm máu: AB»" in lo[0]
    assert C.kiem_ban_thao("## III. KẾT QUẢ\n\n" + "\n".join(dong[:-1]) + "\n", K)["vi_pham"] == []


def test_it_nguoi_thieu_thi_ty_le_van_cho_biet_mau_so():
    """58 người có số liệu trên 60: số thiếu ghi «< 5», nhưng 30 (51,7%) cho biết mẫu số là 58."""
    bang = "\n".join(["| Đặc điểm | Nhóm X (n = 60) |", "|---|---|", "| Mức: a | 30 (51,7%) |",
                      "| Mức: b | 24 (41,4%) |", "| Mức: c | 4 (6,9%) |", "| Mức: thiếu dữ liệu | 2 |"])
    ra = _che(bang)
    assert "| Mức: c | < 5 |" in ra and "| Mức: thiếu dữ liệu | < 5 |" in ra and ra.count("| không nêu |") == 1


def test_cau_chon_nhieu_dap_an_khong_bi_coi_la_cac_muc_cong_lai():
    """Bệnh kèm chọn được nhiều ô: 40 + 30 + 3 không phải tổng của ai, nên chỉ ô nhỏ bị che."""
    bang = "\n".join(["| Đặc điểm | Nhóm X (n = 60) |", "|---|---|", "| Bệnh kèm: a | 40 (66,7%) |",
                      "| Bệnh kèm: b | 30 (50,0%) |", "| Bệnh kèm: c | 3 (5,0%) |"])
    ra = _che(bang)
    assert "| Bệnh kèm: c | < 5 |" in ra and "| không nêu |" not in ra


@pytest.mark.parametrize("cot, mau", [
    (["10 (40,0%)", "7 (28,0%)", "8 (32,0%)"], 25),   # chung một mẫu số
    (["17 (85,0%)", "30 (75,0%)"], None),             # tỷ lệ theo hàng: 20 và 40 người
    (["8 (40,0%)", "12 (30,0%)"], None),              # cũng 20 và 40 người, mà cộng ra đúng 20
    (["40 (66,7%)", "30 (50,0%)"], None),             # chọn nhiều đáp án: cùng 60 người nhưng cộng ra 70
    (["30 (43%)", "25 (36%)", "15 (21%)"], 70),       # mỗi tỷ lệ tròn cho vài mẫu số, chỉ 70 hợp với cả ba
    (["10", "7"], None)])                             # không in tỷ lệ
def test_mau_so_chung_suy_tu_ty_le(cot, mau):
    b = C.Bang(["| Đặc điểm | Nhóm X (n = 60) |", "|---|---|", *(f"| Mức: m{i} | {x} |" for i, x in enumerate(cot))], K)
    assert b._mau_chung([(i, 1, "tu") for i in range(len(cot))]) == mau


# ───────────────────────── bảng so hai nhóm chia trọn mẫu, tổng in ở bảng một chiều ─────────────────────────
def _bai_hai_nhom(tong, x, y, ten: str = "*Phân bố Nhóm máu (n = 265)*  ") -> str:
    """Bảng một chiều của cả mẫu rồi bảng so nhóm X (25 người biết nhóm máu) với nhóm Y."""
    muc = ("A", "B", "O", "AB")
    mot = _mot_chieu(list(zip(muc, tong)), sum(tong))
    hai = "\n".join(["| Đặc điểm | Nhóm X (n = 60) | Nhóm Y (n = 240) |", "|---|---|---|",
                     *(f"| Nhóm máu: {t} | {a} | {b} |" for t, a, b in zip(muc, x, y))])
    return f"## III. KẾT QUẢ\n\n{ten}\n\n{mot}\n\n*So sánh đặc điểm hai nhóm*  \n\n{hai}\n"


TONG, NHOM_X = (110, 77, 56, 22), ("10 (40,0%)", "7 (28,0%)", "6 (24,0%)", "2 (8,0%)")
NHOM_Y = ("100 (41,7%)", "70 (29,2%)", "50 (20,8%)", "20 (8,3%)")


def test_nhom_nho_khong_suy_ra_duoc_tu_bang_mot_chieu():
    """Bảng một chiều in 22 người nhóm AB, cột Y in 20: «< 5» ở cột X là 2 dù trong bảng đã ẩn thêm một ô."""
    lo = C.kiem_ban_thao(_bai_hai_nhom(TONG, (*NHOM_X[:2], "không nêu", "< 5"), NHOM_Y), K)["vi_pham"]
    assert len(lo) == 1 and "hàng «Nhóm máu: AB», cột «Nhóm X (n = 60)»: tính ngược được" in lo[0]
    ra = C.che_ban_thao(_bai_hai_nhom(TONG, NHOM_X, NHOM_Y), K)[0]
    assert "| Nhóm máu: AB | < 5 | không nêu |" in ra and "| Nhóm máu: O | không nêu | không nêu |" in ra
    assert "| Nhóm máu: A | 10 (40,0%) | 100 (41,7%) |" in ra and "| Nhóm máu: B | 7 (28,0%) | 70 (29,2%) |" in ra
    assert C.kiem_ban_thao(ra, K)["vi_pham"] == []


@pytest.mark.parametrize("tong, ten", [
    ((150, 90, 70, 40), "*Phân bố Nhóm máu (n = 350)*  "),       # mẫu còn nhóm thứ ba: hai cột không cộng thành tổng
    ((150, 90, 56, 40), "*Phân bố Nhóm máu (n = 336)*  "),       # một mức tình cờ khớp (6 + 50 = 56), mức khác không
    (TONG, "*Phân bố Nhóm khác (n = 265)*  ")])                  # bảng một chiều của biến khác
def test_hai_nhom_khong_chia_tron_mau_thi_khong_che_them(tong, ten):
    ra = C.che_ban_thao(_bai_hai_nhom(tong, NHOM_X, NHOM_Y, ten), K)[0]
    assert "| Nhóm máu: AB | < 5 | 20 (8,3%) |" in ra and "| Nhóm máu: O | không nêu | 50 (20,8%) |" in ra


def test_tong_duoi_nguong_o_bang_mot_chieu_khong_tinh_la_da_biet():
    """AB có 1 người ở X và 1 ở Y: bảng một chiều cũng ghi «< 5», nên không ai trừ ra được."""
    b = C.Bang(["| Đặc điểm | Nhóm X (n = 60) | Nhóm Y (n = 240) |", "|---|---|---|", "| Nhóm máu: O | 24 | 238 |",
                "| Nhóm máu: AB | 1 | 1 |"], K)
    assert b.tong_qua_nhom({"nhóm máu: o": 262, "nhóm máu: ab": 2}) == [({(0, 1, "tu"): 1, (0, 2, "tu"): 1}, 262)]


def test_ten_bien_cua_bang_mot_chieu_lay_lan_phan_bo_gan_nhat():
    md = _bai_hai_nhom(TONG, NHOM_X, NHOM_Y, "*Bảng 4. Phân bố nhóm máu, n (%): phân bố Nhóm máu (n = 265)*  ")
    assert C._da_in(md.split("\n"), K)["nhóm máu: ab"] == 22


# ───────────────────────── sơ đồ luồng và bảng đáp ứng cùng một bài ─────────────────────────
def _hop(buoc, n, loai="chinh", ly=()):
    return {"buoc": buoc, "n": n, "loai": loai, "ly_do": [{"ly_do": x, "n": m} for x, m in ly]}


TIEP_CAN = {"duoc_moi": 300, "dong_y": 280, "tu_choi": 20, "phieu_nhan_lai": 271, "phieu_rut": 2, "phieu_hop_le": 256}
LUONG = {"": [_hop("Được mời", 300), _hop("Từ chối", 20, "loai"), _hop("Đồng ý", 280),
              _hop("Không nộp phiếu", 9, "loai"), _hop("Nộp phiếu", 271), _hop("Rút phiếu", 2, "loai"),
              _hop("Phiếu bị loại", 13, "loai", [("thiếu kết cục chính", 10), ("bỏ trống quá nửa", 3)]),
              _hop("Phân tích", 256)]}


def _luong_cong_bo(da_in: bool = True):
    du = C.che_dap_ung(TIEP_CAN, K)
    assert du["che"]["phieu_rut"] == "nho" and du["che"]["phieu_loai"] == "an" and du["so"]["phieu_mat"] == 9
    in_san = {v for x, v in du["so"].items() if x not in du["che"]} if da_in else ()
    return C.che_luong(LUONG, K, in_san, du["so_an"] if da_in else ())


def _bai_luong(nhanh) -> str:
    cau = " ".join(f"{b['buoc']}: {b['n']} người." for b in nhanh[""])
    return (f"## III. KẾT QUẢ\n\n{cau}  \n\n| Kết quả tiếp cận | Số người |\n|---|---|\n| Được mời | 300 |\n"
            "| Đồng ý tham gia | 280 |\n| Từ chối | 20 |\n| Phiếu nhận lại | 271 |\n| Phiếu hợp lệ | 256 |\n"
            "| Phiếu rút theo yêu cầu | < 5 |\n")


def test_khong_gop_buoc_loai_voi_so_da_in_o_bang_dap_ung():
    """9 người không nộp nhập với 2 người rút thành «11»: bảng đáp ứng in 280 và 271 (hiệu 9) nên trừ ra được 2."""
    moi = _luong_cong_bo()["nhanh"]
    assert [(b["buoc"], b["n"]) for b in moi[""]] == [
        ("Được mời", 300), ("Từ chối", 20), ("Đồng ý", 280), ("Không nộp phiếu", 9), ("Nộp phiếu", 271),
        ("Rút phiếu; phiếu bị loại", 15), ("Phân tích", 256)]
    assert [(d["ly_do"], d["n"]) for d in moi[""][5]["ly_do"]] == [("thiếu kết cục chính", 10), ("lý do khác", 5)]
    assert C._doi_chieu_nguon(_bai_luong(moi), K, LUONG, TIEP_CAN) == []


def test_cong_thay_buoc_gop_tru_ra_duoc_tu_bang_dap_ung():
    cu = {"": [_hop("Được mời", 300), _hop("Từ chối", 20, "loai"), _hop("Đồng ý", 280),
               _hop("Không nộp phiếu; rút phiếu", 11, "loai"), _hop("Phân tích", 256)]}
    loi = C._doi_chieu_nguon(_bai_luong(cu), K, LUONG, TIEP_CAN)
    assert loi == ["luồng người tham gia — «Rút phiếu»: tính ngược được số dưới 5 người từ các số đã in"]
    khong_bang = _bai_luong(cu).split("| Kết quả tiếp cận")[0]
    assert C._doi_chieu_nguon(khong_bang, K, LUONG, {}) == [], "không in số phiếu nhận lại thì «11» không trừ ra được"


def test_gop_buoc_loai_uu_tien_cap_khong_phai_bo_hop_chinh():
    moi = _luong_cong_bo(da_in=False)["nhanh"][""]
    assert ("Nộp phiếu", 271) in [(b["buoc"], b["n"]) for b in moi] and len(moi) == 7


def test_moi_buoc_ke_deu_da_in_thi_khong_gop_ma_che():
    """Chỉ còn bước kề đã biết số: gộp là lộ, nên giữ bước riêng ghi «< 5»; không giấu nổi thì báo người quyết."""
    ds = {"": [_hop("Đồng ý", 280), _hop("Không nộp phiếu", 9, "loai"), _hop("Nộp phiếu", 271),
               _hop("Rút phiếu", 2, "loai"), _hop("Phân tích", 269)]}
    kq = C.che_luong(ds, K, {280, 9, 271})
    assert [(b["buoc"], b.get("che")) for b in kq["nhanh"][""]][3] == ("Rút phiếu", "nho")
    assert kq["con"] == ["Rút phiếu"]
