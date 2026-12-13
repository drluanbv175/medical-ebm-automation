"""Dàn trang bản Word NỘP ≤ trần số trang (13/12/2026).

Đo Word thật 13/12/2026: thân đề cương BTM 77 trang, C1a 97 trang (hướng dẫn chung mục II: tối đa 30–35 trang); hằng
K14 cũ 2.500 ký tự/trang báo 45 trang. Bộ dàn trang `khuon_de_cuong_bvqy175.rut_gon_ban_nop` dời NGUYÊN VĂN chi tiết
của các mục lớn sang phụ lục cuối — sau dàn trang Word thật: BTM 29 trang, C1a 29 trang. Test dựng đề cương tổng hợp
ngay trong tệp (không đọc exports thật)."""
from __future__ import annotations

import inspect
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import khuon_de_cuong_bvqy175 as KDC  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as K  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402

LOI_DAN = "Đoạn mở đầu ngắn của mục."


def _muc(so: str, ten: str, chi_tiet: int, cap: int = 3, bang: int = 0) -> list[str]:
    d = [f"{'#' * cap} {so}. {ten}", "", LOI_DAN, "", "y" * chi_tiet, ""]
    if bang:
        d += ["| Cột A | Cột B |", "|---|---|"] + [f"| ô {i} | ô {i} |" for i in range(bang)] + [""]
    return d


def _de_cuong(chi_tiet: int = 6000, bang: int = 0) -> str:
    d = ["**BỆNH VIỆN QUÂN Y 175**", "", "# MỤC LỤC", "", "- ĐẶT VẤN ĐỀ", "- CHƯƠNG 1. TỔNG QUAN TÀI LIỆU", "",
         "---", "", "# ĐẶT VẤN ĐỀ", "", "Vấn đề.", "", "## MỤC TIÊU NGHIÊN CỨU", "", "1. ***Mục tiêu 1***", "",
         "---", "", "# CHƯƠNG 1. TỔNG QUAN TÀI LIỆU", ""]
    d += _muc("1.1", "Bệnh học", chi_tiet, cap=2) + _muc("1.2", "Khoảng trống nghiên cứu", chi_tiet, cap=2)
    d += ["---", "", "# CHƯƠNG 2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU", "", "## 2.1. Đối tượng nghiên cứu", ""]
    d += _muc("2.1.1", "Tiêu chuẩn lựa chọn", chi_tiet) + _muc("2.3", "Thiết kế nghiên cứu", chi_tiet, cap=2)
    d += _muc("2.5", "Cỡ mẫu", chi_tiet, cap=2)
    d += ["## 2.6. Phương pháp nghiên cứu", ""] + _muc("2.6.1", "Xử lý và phân tích số liệu", chi_tiet * 2)
    d += ["---", "", "# CHƯƠNG 3. DỰ KIẾN KẾT QUẢ VÀ BÀN LUẬN", ""]
    d += _muc("3.1", "Kết quả theo mục tiêu 1", 500, cap=2, bang=bang)
    d += _muc("3.2", "Dự kiến bàn luận", chi_tiet, cap=2) + _muc("3.3", "Hạn chế của nghiên cứu", chi_tiet, cap=2)
    d += ["---", "", "# TÀI LIỆU THAM KHẢO", "", "1. Tác giả A. Tên bài. Tạp chí. 2024;1(1):1-2.", "",
          "---", "", "# PHỤ LỤC A. PHIẾU THU THẬP", "", "Phiếu."]
    return "\n".join(d) + "\n"


def _than(md: str) -> list[str]:
    d = md.split("\n")
    return d[d.index("# ĐẶT VẤN ĐỀ"):d.index("# TÀI LIỆU THAM KHẢO")]


def _trang(md: str) -> float:
    return K.uoc_trang(_than(md), K.KY_TU_MOI_TRANG_DO, K.HANG_BANG_MOI_TRANG_DO)


def test_than_ngan_khong_doi():
    md = _de_cuong(chi_tiet=500)
    assert _trang(md) <= K.SO_TRANG_MUC_TIEU_BAN_NOP
    assert KDC.rut_gon_ban_nop(md) == (md, [])


def test_van_ban_chua_theo_khuon_khong_doi():
    md = _de_cuong().replace("# CHƯƠNG 1.", "# 3.")
    assert KDC.rut_gon_ban_nop(md) == (md, [])


def test_dan_trang_dua_than_ve_muc_tieu_va_khoi_phuc_dung_tung_byte():
    md = _de_cuong(chi_tiet=9000)
    assert _trang(md) > K.SO_TRANG_MUC_TIEU_BAN_NOP
    # ba mục cốt lõi không dời (khoảng trống · tiêu chuẩn chọn · thiết kế) đã ≈ 18,6 trang ⇒ mục tiêu 20 với tới được
    nop, bao = KDC.rut_gon_ban_nop(md, trang_muc_tieu=20)
    assert bao and _trang(nop) <= 20
    assert KDC.khoi_phuc_ban_day_du(nop) == md
    assert KDC.rut_gon_ban_nop(nop) == (nop, [])  # đã dàn ⇒ không dàn lần hai


def test_chi_doi_cho_khong_them_bot_chu():
    md = _de_cuong(chi_tiet=9000)
    nop, _bao = KDC.rut_gon_ban_nop(md, trang_muc_tieu=12)
    assert nop.count("y" * 9000) == md.count("y" * 9000)
    assert nop.count(LOI_DAN) == md.count(LOI_DAN)  # đoạn mở đầu không nhân đôi
    # đoạn mở đầu của mục đã dời Ở LẠI THÂN (người đọc thân vẫn có câu tóm của mục)
    assert "\n".join(_than(nop)).count(LOI_DAN) == "\n".join(_than(md)).count(LOI_DAN)


def test_muc_cot_loi_khong_bao_gio_doi():
    md = _de_cuong(chi_tiet=9000)
    nop, bao = KDC.rut_gon_ban_nop(md, trang_muc_tieu=1)  # mục tiêu không với tới ⇒ dời mọi mục được phép
    doi = {x.split(" ")[1] for x in bao}
    assert {"1.2", "2.1.1", "2.3"}.isdisjoint(doi)  # khoảng trống · tiêu chuẩn chọn · thiết kế
    assert {"1.1", "2.5", "2.6.1", "3.1", "3.2", "3.3"} <= doi
    than = "\n".join(_than(nop))
    for so in ("1.2", "2.1.1", "2.3"):
        i = than.index(f" {so}. ")
        assert "y" * 9000 in than[i:i + 9200]


def test_thu_tu_doi_chi_tiet_ky_thuat_truoc_tong_quan_va_khung_bang_sau_cung():
    md = _de_cuong(chi_tiet=9000)
    _nop, bao = KDC.rut_gon_ban_nop(md, trang_muc_tieu=_trang(md) - 6.5)  # chỉ cần dời một mục bậc 1 lớn nhất
    assert [x.split(" ")[1] for x in bao] == ["2.6.1"]


def test_hang_bang_duoc_tinh_vao_so_trang():
    it, nhieu = _de_cuong(chi_tiet=500, bang=0), _de_cuong(chi_tiet=500, bang=240)
    assert _trang(nhieu) - _trang(it) >= 240 / K.HANG_BANG_MOI_TRANG_DO - 0.01
    assert K.uoc_trang(["| a | b |", "|---|---|", "| c | d |"], 1000, 2) == 1.0  # dòng kẻ không là hàng


def test_dong_dan_va_muc_luc_tro_dung_phu_luc_moi():
    md = _de_cuong(chi_tiet=9000)
    nop, bao = KDC.rut_gon_ban_nop(md, trang_muc_tieu=12)
    assert f"# PHỤ LỤC B. {KDC.TEN_PHU_LUC_CHI_TIET}" in nop  # sau phụ lục A sẵn có
    assert f"- PHỤ LỤC B. {KDC.TEN_PHU_LUC_CHI_TIET}" in nop
    for k in range(1, len(bao) + 1):
        assert f"Phụ lục B, mục B.{k}.*" in nop and f"## B.{k}. Chi tiết mục " in nop


def test_k14_do_than_ban_nop_khong_do_ban_day_du():
    md = _de_cuong(chi_tiet=9000)
    than_day_du = K.uoc_trang(_than(md))
    assert than_day_du > K.SO_TRANG_TOI_DA
    assert not [x for x in K.loi_k14_do_dai(md) if "thân" in x]


def test_k14_ban_word_phai_mang_phu_luc_khi_can_doi():
    md = _de_cuong(chi_tiet=9000)
    nop, _ = KDC.rut_gon_ban_nop(md)
    assert K.loi_k14_ban_word(md, nop) == []
    loi = K.loi_k14_ban_word(md, md)  # Word xuất từ bản đầy đủ (trước bộ dàn trang)
    assert len(loi) == 1 and "chưa dàn trang" in loi[0]
    ngan = _de_cuong(chi_tiet=500)
    assert len(K.loi_k14_ban_word(ngan, nop)) == 1  # Word cũ mang phụ lục mà bản .md không cần dời
    assert K.loi_k14_ban_word(md, None) == []  # thiếu Word ⇒ K1 báo


def test_hang_so_hieu_chuan_word_that():
    # 13/12/2026 — đo trên Word thật (BTM 77 trang/113.292 ký tự; C1a 97 trang/137.213 ký tự; sau dàn trang 29 và 29);
    # đổi hằng số là đổi phép đo — sửa test có chủ đích kèm lượt đo mới.
    assert (K.KY_TU_MOI_TRANG_RONG, K.HANG_BANG_MOI_TRANG_RONG) == (1600, 14)
    assert (K.KY_TU_MOI_TRANG_DO, K.HANG_BANG_MOI_TRANG_DO, K.SO_TRANG_MUC_TIEU_BAN_NOP) == (1450, 12, 31)


def test_xuat_word_dung_ban_dan_trang(tmp_path, monkeypatch):
    ghi = {}

    class _Gia:
        @staticmethod
        def markdown_to_docx(van, p, **kw):
            ghi["van"], ghi["kw"] = van, kw

    monkeypatch.setitem(sys.modules, "md2docx_vn", _Gia)
    md = _de_cuong(chi_tiet=9000)
    KDC.xuat_word(md, tmp_path / "x.docx")
    assert ghi["van"] == KDC.rut_gon_ban_nop(md)[0] and ghi["kw"] == {"khuon_bvqy175": True}


def test_kiem_goi_luat_ban_word_tren_dong_thi_hanh():
    dong_thi_hanh = [d.strip() for d in inspect.getsource(K.kiem).splitlines() if not d.strip().startswith("#")]
    assert "loi.extend(loi_k14_ban_word(md, docx_chu))" in dong_thi_hanh


def test_bo_sinh_de_cuong_xuat_word_qua_bo_dan_trang(tmp_path, monkeypatch):
    ghi = {}

    class _Gia:
        @staticmethod
        def markdown_to_docx(van, p, **kw):
            ghi["van"] = van

    monkeypatch.setitem(sys.modules, "md2docx_vn", _Gia)
    md = _de_cuong(chi_tiet=9000)
    SDC.xuat_word(tmp_path, "de-tai-thu", md, n=object())
    assert ghi["van"] == KDC.rut_gon_ban_nop(md)[0] != md
