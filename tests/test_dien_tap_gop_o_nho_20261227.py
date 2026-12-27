# -*- coding: utf-8 -*-
"""Bộ che ô nhỏ gộp mức trước khi che (27/12/2026, chạy thử trọn một đề tài trên dữ liệu giả): một mức dưới 5 người từng
làm phần lớn ô của bảng thành «không nêu» mà nhóm nhỏ vẫn tính ngược ra được từ cỡ mẫu của bài. Số tự đặt, không PII."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
import che_o_nho as C  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402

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
    ("Chưa có creatinin dùng được", True), ("Không phân loại được", True), ("Thiếu", True), ("Không rõ", True),
    ("G3a", False), ("Không hài lòng", False), ("Không bệnh", False), ("Chưa đạt đích", False)])
def test_nhan_ngoai_thang(nhan, ngoai):
    assert bool(C._NGOAI_THANG.match(C._chuan(nhan))) is ngoai
