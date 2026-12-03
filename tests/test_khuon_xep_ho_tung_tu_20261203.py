"""Xếp TLTK ngoại ngữ theo HỌ, so TỪNG TỪ (03/12/2026).

Lỗi có thật: `khoa_viet` gán dấu cách mã 132 (> mọi chữ cái) nên khoá cũ so LIỀN CHỮ — «Liu L» xếp trước «Li Y»
(C1a, TLTK 31/32) và «Liew A» trước «Li PK» (BTM, TLTK 44/45), trái docstring «tác giả nước ngoài theo HỌ» và cách
xếp họ của Vancouver/NLM (họ ngắn cùng tiền tố đứng trước). Thẩm định độc lập đầu ra 03/12/2026 bắt được.

Fixture tự soạn, ngoại tuyến, không dữ liệu thật."""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (REPO_ROOT, REPO_ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import khuon_de_cuong_bvqy175 as K  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: E402


def test_ho_ngan_dung_truoc_ho_dai_cung_tien_to():
    muc = {1: "Liu L, Liu J. Fit cutoffs. Behav Res Methods. 2026;58:341.",
           2: "Li Y, Gong W. Outpatient satisfaction. BMJ Open. 2020;10:1.",
           3: "Liew A, Lydia A. SGLT2 use. Kidney Int. 2023;1:1.",
           4: "Lee H, Cashin AG. AGReMA. JAMA. 2021;326:1045."}
    _viet, ngoai, ban_do = K.xep_tltk(muc)
    # Lee < Li < Liew < Liu: «Li» là tiền tố của «Liew»/«Liu» ⇒ đứng trước
    assert [k for k, _v in ngoai] == [4, 2, 3, 1]
    assert ban_do == {4: 1, 2: 2, 3: 3, 1: 4}


def test_cung_ho_xep_theo_chu_dau_ten_roi_ca_danh_sach_tac_gia():
    muc = {1: "Smith LH, VanderWeele TJ. E-values. Epidemiology. 2019;30:835.",
           2: "Smith J, Brown K. Review. BMJ. 2021;1:1.",
           3: "Smithson A. Other. Lancet. 2019;1:1."}
    _viet, ngoai, _bd = K.xep_tltk(muc)
    assert [k for k, _v in ngoai] == [2, 1, 3]


def test_ho_nhieu_tu_va_tien_to_thuong_khong_vo_khoa():
    # «van Smeden» / «von Elm» (tiền tố viết thường) và họ hai từ «Duc Thanh» vẫn xếp được, không lỗi so kiểu
    muc = {1: "von Elm E, Altman DG. STROBE. Lancet. 2007;370:1453.",
           2: "van Smeden M, Moons KG. Sample size. Stat Methods Med Res. 2019;28:2455.",
           3: "Duc Thanh N, My Anh BT. Satisfaction. Int J Public Health. 2022;67:1605055.",
           4: "Dang KT, Quang NA. Outpatient satisfaction. Front Health Serv. 2026;6:1.",
           5: "World Health Organization. Report. Geneva: WHO; 2020."}
    _viet, ngoai, _bd = K.xep_tltk(muc)
    assert [k for k, _v in ngoai] == [4, 3, 2, 1, 5]


def test_nhom_tieng_viet_khong_doi_cach_xep():
    muc = {1: "Bộ Y tế. Quyết định. 2024.", 3: "Nguyễn Văn Bình. Bài Việt. Tạp chí. 2023;1:1.",
           5: "Lê Thị Cúc. Bài khác. Tạp chí. 2022;1:1."}
    viet, _ngoai, _bd = K.xep_tltk(muc)
    assert [k for k, _v in viet] == [3, 1, 5]


def test_k14_bat_thu_tu_lien_chu_cu():
    """Danh mục xếp theo khoá cũ («Liu» trước «Li») ⇒ K14 phải báo sai thứ tự."""
    def _dc(*tltk: str) -> str:
        return ("# CHƯƠNG 1. TỔNG QUAN TÀI LIỆU\n\nCâu dẫn [1, 2].\n\n# TÀI LIỆU THAM KHẢO\n\n"
                + "\n".join(f"{i}. {t}" for i, t in enumerate(tltk, 1)) + "\n")
    sai = _dc("Liu L, Liu J. Fit cutoffs. Behav Res Methods. 2026;58:341.",
              "Li Y, Gong W. Outpatient satisfaction. BMJ Open. 2020;10:1.")
    dung = _dc("Li Y, Gong W. Outpatient satisfaction. BMJ Open. 2020;10:1.",
               "Liu L, Liu J. Fit cutoffs. Behav Res Methods. 2026;58:341.")
    assert any("ABC" in x or "thứ tự" in x for x in KDN.loi_k14(sai)), KDN.loi_k14(sai)
    assert not any("ABC" in x or "thứ tự" in x for x in KDN.loi_k14(dung)), KDN.loi_k14(dung)
