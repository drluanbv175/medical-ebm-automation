# -*- coding: utf-8 -*-
"""Bài «tỷ lệ và một số yếu tố liên quan»: mười hai yếu tố một bảng, ô đã che không tính ngược được (24/12/2026).

Đọc trọn bài phân tích lại bộ dữ liệu công khai 202 người: mỗi yếu tố đơn biến là một mục riêng hai bảng nên bài có 28
bảng; sổ sàng lọc giả lập bịa 309 hồ sơ; câu mục tiêu có chữ hoa giữa câu. Khi thử quy tắc ô nhỏ trên bảng gộp thì thấy
thêm một khe: ô «< 5/40» đứng cạnh OR thô còn nguyên, người đọc giải ra đúng số người.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO / "tests"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import che_o_nho as CON  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from test_g7_bang1_ket_cuc_phu_tu_g6_20261115 import _chi_muc, _de_tai  # noqa: E402
from test_g7_tu_dien_ket_qua_g6_20261115 import _ghi_tom_tat, _tom_tat_nhi_phan  # noqa: E402


def _tt(bien: str, truoc: tuple, sau: tuple, he_so: float, khoa: str = "multivariate", cot: str = "OR_adj", **dac_ta):
    """(tóm tắt G6, chữ của tệp) của một phân tích chỉ có một yếu tố; `truoc`: nhóm mã 0, `sau`: nhóm mã 1."""
    nhom = [{"events": a, "n": n, "pct": round(100 * a / n, 1)} for a, n in (truoc, sau)]
    tt = {"dac_ta_phan_tich": {"group": bien, "outcome": "kc", **dac_ta},
          "primary_outcome": {"groups": ["0.0", "1.0"], "group_0": nhom[0], "group_1": nhom[1]},
          khoa: {"results": [{"variable": bien, cot: he_so, "CI_95": [0.9, 4.1], "p": 0.041}]}}
    return tt, " ".join(map(str, [*(x for n in nhom for x in n.values()), he_so, 0.9, 4.1, 0.041]))


def _ds(so: int, **dac_ta):
    ra = []
    for i in range(so):
        tt, chu = _tt(f"yt_{i}", (20 + i, 60), (30 + i, 50), 2.5 + i, **dac_ta)
        ra.append((f"DB_{i}", tt, chu))
    return ra


def _hang(khoi: list) -> list:
    return [d for d in khoi if d.startswith("| `")]


def test_tu_ba_yeu_to_tro_len_ra_mot_bang_du_so():
    khoi = G7.bang_gop_don_bien_g7(_ds(4), {"kc": {"nhan": "Kết quả xét nghiệm"}})
    assert len(_hang(khoi)) == 4
    assert _hang(khoi)[0] == "| `yt_0` | 30/50 (60,0%) | 20/60 (33,3%) | 2,5 | 0,9–4,1 | 0,041 |"
    van = "\n".join(khoi)
    assert "(OR thô)" in van and "«Kết quả xét nghiệm»" in van
    assert "`DB_0`, `DB_1`, `DB_2`, `DB_3`" in van


def test_hai_yeu_to_thi_khong_can_bang_gop():
    assert G7.bang_gop_don_bien_g7(_ds(2), {}) == []


def test_ty_so_hien_mac_khong_tron_voi_or():
    pr = [(f"PR_{i}", *_tt(f"yt_{i}", (20 + i, 60), (30 + i, 50), 1.5 + i, "poisson_pr", "PR_adj")) for i in range(2)]
    khoi = G7.bang_gop_don_bien_g7(_ds(3) + pr, {})
    assert len(_hang(khoi)) == 3 and "PR thô" not in "\n".join(khoi)
    pr.append(("PR_2", *_tt("yt_9", (9, 60), (12, 50), 1.7, "poisson_pr", "PR_adj")))
    khoi = G7.bang_gop_don_bien_g7(_ds(3) + pr, {})
    assert len(_hang(khoi)) == 6 and "(PR thô)" in "\n".join(khoi)


@pytest.mark.parametrize("doi", [{"loc": "tuoi >= 65"}, {"covariates": ["tuoi"]}, {"outcome": "kc_khac"}])
def test_khac_tap_nguoi_ket_cuc_hoac_co_hiep_bien_thi_khong_vao_bang(doi):
    ds = _ds(3)
    ds[2][1]["dac_ta_phan_tich"].update(doi)
    assert G7.bang_gop_don_bien_g7(ds, {}) == []


def test_so_khong_co_trong_tep_g6_thi_khong_dung_bang():
    ds = _ds(3)
    ds[1] = (ds[1][0], ds[1][1], "tệp khác")
    assert G7.bang_gop_don_bien_g7(ds, {}) == []


def test_tham_do_thi_bang_mang_nhan_tham_do():
    assert G7.G7Q.NHAN_THAM_DO_G6 in "\n".join(G7.bang_gop_don_bien_g7(_ds(3), {}, {"DB_1"}))
    assert G7.G7Q.NHAN_THAM_DO_G6 not in "\n".join(G7.bang_gop_don_bien_g7(_ds(3), {}, {"KHAC"}))


def test_khoi_ket_cuc_phu_mo_dau_bang_bang_gop(tmp_path):
    """Từ tệp G6 của từng phân tích: bảng gộp đứng đầu khối, chi tiết vẫn đủ ở dưới; tác hại không gộp kiểu này."""
    out = _de_tai(tmp_path)
    muc = []
    for i, b in enumerate(("hut_thuoc", "nam", "dai_thao_duong")):
        tt, _ = _tt(b, (20 + i, 60), (30 + i, 50), 2.5 + i)
        _ghi_tom_tat(out, _tom_tat_nhi_phan(
            dac_ta_phan_tich=tt["dac_ta_phan_tich"], multiple_imputation=None, table1=None, n_total=110,
            primary_outcome={"outcome_type": "binary", **tt["primary_outcome"]},
            multivariate={"n_obs": 110, "model": "logistic", "reference_group": 0, **tt["multivariate"]},
        ), f"G6_DB_{i}_analysis_summary.json")
        muc.append({"id": f"DB_{i}", "vai": "phu", "sap_muc": "§5", "trang_thai": "DA_CHAY", "gate": f"G6_DB_{i}"})
    _chi_muc(out, muc)
    van = "\n".join(G7.dung_ket_cuc_phu_g6(out))
    assert 0 <= van.find("Phân tích đơn biến từng yếu tố (OR thô)") < van.find("**`DB_0`** (SAP §5)")
    assert van.count("| `hut_thuoc` | 30/50 (60,0%) | 20/60 (33,3%) | 2,5 |") == 1


def test_hang_bang_gop_noi_ro_muc_nao_so_voi_muc_nao():
    khoi = G7.bang_gop_don_bien_g7(_ds(3), {})
    ten = {"yt_0": {"nhan": "Giới", "ma": {"0": "Nữ", "1": "Nam"}}}
    hang = [d for d in G7.gan_ten_bien(khoi, ten) if "2,5 |" in d]
    assert len(hang) == 1 and hang[0].startswith("| Giới: Nam so với Nữ | 30/50 (60,0%) | 20/60 (33,3%) |")


def test_ban_nop_doi_chi_tiet_sang_ket_qua_bo_sung():
    muc = ["### Kết cục phụ", "", "**Phân tích đơn biến từng yếu tố (OR thô)**  ", "| Biến | OR |", "|---|---|",
           "| `a` | 2 |", f"{G7.DAU_GOP_DON_BIEN}`DB_a`, `DB_b`.*  ", "", "**`DB_a`** (SAP §5)  ", "chi tiết a", "",
           "**`MT2`** (SAP §5)  ", "mô hình nhiều biến", "", "**`DB_b`** (SAP §5)  ", "chi tiết b", "",
           "**Tác hại:**  ", "không tự nguyện khai báo"]
    giu, doi = BN._tach_don_bien(muc, G7.DAU_GOP_DON_BIEN)
    assert "chi tiết a" not in giu and "chi tiết b" not in giu
    assert "mô hình nhiều biến" in giu and "không tự nguyện khai báo" in giu
    assert "chi tiết a" in doi and "chi tiết b" in doi and "mô hình nhiều biến" not in doi
    assert not any("`DB_a`" in d for d in giu)
    assert BN._tach_don_bien(muc[8:], G7.DAU_GOP_DON_BIEN) == (muc[8:], [])


_BANG = """## KẾT QUẢ

**Phân tích đơn biến từng yếu tố ({ten} thô)**

| Biến | Mức nêu trước: có kết cục/số người | Mức nêu sau: có kết cục/số người | {ten} | 95% CI | p |
|---|---|---|---|---|---|
| `yt_1` | {truoc} | 30/60 (50,0%) | {v} | 0,02–0,29 | 0,0002 |
| `yt_2` | 28/40 (70,0%) | 30/60 (50,0%) | 2,333 | 1,005–5,42 | 0,0489 |

## BÀN LUẬN
"""


@pytest.mark.parametrize("ten,v", [("OR", "0,081"), ("PR", "0,15"), ("RD", "-0,425"), ("OR", "12,333"),
                                   ("RR", "6,667")])
def test_ty_so_tho_canh_o_da_che_thi_an_theo(ten, v):
    """3/40 so với 30/60: OR 0,081, PR 0,15, RD −0,425 (và chiều ngược lại) đều giải ra đúng số 3."""
    m, _ = CON.che_ban_thao(_BANG.format(ten=ten, v=v, truoc="3/40 (7,5%)"), 5)
    assert "| `yt_1` | < 5/40 | 30/60 (50,0%) | — | — | 0,0002 |" in m
    assert "| 2,333 | 1,005–5,42 |" in m, "hàng không có ô nhỏ thì giữ nguyên"
    assert CON.kiem_ban_thao(m, 5)["vi_pham"] == []


def test_cong_bat_ty_so_con_lai_canh_o_da_che():
    cu = _BANG.format(ten="OR", v="0,081", truoc="< 5/40").replace("0,02–0,29", "—")
    assert any("«OR» 0,081 cho tính ngược" in x for x in CON.kiem_ban_thao(cu, 5)["vi_pham"])
    hieu_chinh = _BANG.format(ten="OR", v="0,612", truoc="< 5/40").replace("0,02–0,29", "—")
    assert CON.kiem_ban_thao(hieu_chinh, 5)["vi_pham"] == [], "hệ số không phải tỷ số thô thì không giải ra được"


def test_so_sang_loc_cua_bo_du_lieu_that_khong_bia_nguoi_bi_loai():
    import gia_lap_tron_vong as GL

    dong = [{"buoc": "Hồ sơ trong khung chọn mẫu", "loai": "chinh", "ly_do": ""},
            {"buoc": "Không đủ tiêu chuẩn lựa chọn", "loai": "loai", "ly_do": "Không đạt: ; Thiếu dữ liệu: "},
            {"buoc": "Đưa vào phân tích", "loai": "chinh", "ly_do": ""}]
    ra = GL._luong_du_lieu_that(dong, 202)
    assert [r["n"] for r in ra] == ["202", "0", "202"]
    assert ra[1]["ly_do"] == "Không đạt: 0; Thiếu dữ liệu: 0"


def test_muc_tieu_thu_hai_khong_viet_hoa_giua_cau():
    assert G7._ghep_muc_tieu(["Xác định tỷ lệ nhiễm.", "Xác định yếu tố liên quan.", "So sánh hai nhóm."]) == (
        "Xác định tỷ lệ nhiễm; xác định yếu tố liên quan; so sánh hai nhóm.")
    assert G7._ghep_muc_tieu(["Xác định tỷ lệ nhiễm."]) == "Xác định tỷ lệ nhiễm."
    assert G7._ghep_muc_tieu([]) == "" and G7._ghep_muc_tieu("Xác định tỷ lệ") == "Xác định tỷ lệ"
