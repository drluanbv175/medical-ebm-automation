"""Kiểm máy G1-T4: bảng truy xuất câu hỏi phải đủ NỘI DUNG CÓ NGUỒN trước khi G1 được khoá — THÊM 29/11/2026.

Lỗi đã đo trên C1a (29/11/2026): 55/60 ô nguồn gốc và 47/60 ô lý do còn «[CẦN CHỦ NHIỆM…]», nhiều ô trích «đề cương
§4.5.1» mà đề cương hiện hành không còn mục đó, hai dòng mới thiếu nguyên văn phiếu — G1 vẫn báo «đạt chuẩn».
Test chốt ba luật của `hoi_dong_cong._kiem_noi_dung_truy_xuat`. Ngoại tuyến, dữ liệu giả, không PII.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hoi_dong_cong as HD  # noqa: E402

DE_CUONG = """# ĐỀ CƯƠNG

## 2. PHƯƠNG PHÁP

#### 2.6.1.1. Bộ câu hỏi

#### 2.6.4.2. Biến độc lập

# PHỤ LỤC C. PHIẾU KHẢO SÁT

# PHỤ LỤC D. SƠ ĐỒ NHÂN QUẢ
"""


def _dong(muc="a1", nguon="Câu do đề tài xây dựng (đề cương nộp Hội đồng mục 2.6.1.1)",
          ly_do="Biến hiệu chỉnh (đề cương nộp Hội đồng mục 2.6.4.2, Phụ lục D; SAP §5)", nguyen_van="Câu hỏi?"):
    return {"muc": muc, "noi_dung": "A1. Câu", "phan_linh_vuc": "Phần 2", "nguon_goc": nguon, "ly_do_dua_vao": ly_do,
            "ghi_chu_tu_dien": "", "nguyen_van_phieu": nguyen_van}


def _out(tmp_path: Path, co_de_cuong: bool = True) -> Path:
    out = tmp_path / "S"
    out.mkdir(parents=True)
    if co_de_cuong:
        (out / "DE_CUONG_NOP_HOI_DONG_S.md").write_text(DE_CUONG, encoding="utf-8", newline="\n")
    return out


def test_bang_du_nguon_trich_dung_muc_hien_hanh_thi_sach(tmp_path):
    assert HD._kiem_noi_dung_truy_xuat(_out(tmp_path), "S", [_dong(), _dong("a2")]) == []


def test_nhan_can_va_o_trong_la_viec_cua_he(tmp_path):
    dong = [_dong(nguon="[CẦN CHỦ NHIỆM]"), _dong("a2", ly_do="  "),
            _dong("a3", nguon="Lĩnh vực A (đề cương nộp Hội đồng mục 2.6.1.1); [CẦN CHỦ NHIỆM: câu tương ứng]")]
    loi = HD._kiem_noi_dung_truy_xuat(_out(tmp_path), "S", dong)
    assert any("2 ô nguồn gốc còn nhãn [CẦN…] hoặc trống (a1, a3)" in x for x in loi), loi
    assert any("1 ô lý do đưa vào còn nhãn [CẦN…] hoặc trống (a2)" in x for x in loi), loi


def test_nhan_cho_may_dien_trong_ngoac_cung_la_viec_cua_he(tmp_path):
    # Đo trên BTM (29/11/2026): ô «… · [máy điền từ đề cương nộp — CẦN CHỦ NHIỆM xác nhận]» lọt chốt vì không có «[CẦN»
    nhan = "[máy điền từ đề cương nộp — CẦN CHỦ NHIỆM xác nhận]"
    dong = [_dong(nguon=f"Tiêu chuẩn lựa chọn 1 (đề cương nộp Hội đồng mục 2.6.1.1) · {nhan}"), _dong("a2")]
    loi = HD._kiem_noi_dung_truy_xuat(_out(tmp_path), "S", dong)
    assert any("1 ô nguồn gốc còn nhãn [CẦN…] hoặc trống (a1)" in x for x in loi), loi
    # Chữ «cần» thường trong câu văn không phải nhãn chờ
    sach = [_dong(ly_do="Biến cần cho mô hình hiệu chỉnh (đề cương nộp Hội đồng mục 2.6.4.2)")]
    assert HD._kiem_noi_dung_truy_xuat(_out(tmp_path / "z"), "S", sach) == []


def test_thieu_nguyen_van_khi_bang_da_dung_cot_nguyen_van(tmp_path):
    loi = HD._kiem_noi_dung_truy_xuat(_out(tmp_path), "S", [_dong(), _dong("a2", nguyen_van="")])
    assert len(loi) == 1 and "1 mục thiếu nguyên văn câu trên phiếu in (a2)" in loi[0], loi
    assert "--nguyen-van exports/S/DE_CUONG_NOP_HOI_DONG_S.md" in loi[0]
    # Bảng chưa dùng cột nguyên văn (cột trống cả bảng) ⇒ không đòi
    chua_dung = [_dong(nguyen_van=""), _dong("a2", nguyen_van="")]
    assert HD._kiem_noi_dung_truy_xuat(_out(tmp_path / "x"), "S", chua_dung) == []


def test_trich_muc_va_phu_luc_khong_con_trong_de_cuong_la_loi_thoi(tmp_path):
    dong = [_dong(nguon="Lĩnh vực A (đề cương nộp Hội đồng §4.5.1)"),
            _dong("a2", ly_do="Sơ đồ nhân quả (đề cương nộp Hội đồng, Phụ lục E)")]
    loi = HD._kiem_noi_dung_truy_xuat(_out(tmp_path), "S", dong)
    assert len(loi) == 1 and "2 trích dẫn tới mục/phụ lục đề cương không còn" in loi[0], loi
    assert "a1: §4.5.1" in loi[0] and "a2: Phụ lục E" in loi[0]


def test_khong_kiem_trich_dan_ngoai_de_cuong_va_khi_chua_co_de_cuong(tmp_path):
    # «SAP §5» không phải trích đề cương; mục một cấp («§5») không bị coi là mục đề cương
    assert HD._kiem_noi_dung_truy_xuat(_out(tmp_path), "S", [_dong(ly_do="Theo SAP §5 và §12")]) == []
    # Chưa có đề cương nộp ⇒ không so mục (vẫn kiểm nhãn chờ)
    loi = HD._kiem_noi_dung_truy_xuat(_out(tmp_path / "y", co_de_cuong=False), "S",
                                      [_dong(nguon="Lĩnh vực A (đề cương nộp Hội đồng §4.5.1)")])
    assert loi == []
