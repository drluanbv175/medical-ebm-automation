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



def test_moi_so_muc_trong_menh_de_trich_de_cuong_deu_duoc_kiem(tmp_path):
    # Đo trên BTM (29/11/2026): «Đề cương nộp §4.4.2 và §4.9» — chốt cũ chỉ kiểm số đầu, §4.9 của đề cương cũ lọt
    dong = [_dong(nguon="Sơ đồ chọn (đề cương nộp Hội đồng mục 2.6.1.1 và §4.9)"),
            _dong("a2", ly_do="Biến hiệu chỉnh (đề cương nộp Hội đồng mục 2.6.4.2, 4.5.2; SAP §5 và §12)"),
            _dong("a3", nguon="Cỡ mẫu (đề cương nộp §4.4.1–2.6.1.1)")]
    loi = HD._kiem_noi_dung_truy_xuat(_out(tmp_path), "S", dong)
    assert len(loi) == 1 and "3 trích dẫn tới mục/phụ lục đề cương không còn" in loi[0], loi
    assert "a1: §4.9" in loi[0] and "a2: §4.5.2" in loi[0] and "a3: §4.4.1" in loi[0]
    # Mọi số trong danh sách đều là mục hiện hành ⇒ sạch
    sach = [_dong(nguon="Bộ câu hỏi (đề cương nộp Hội đồng mục 2.6.1.1 và 2.6.4.2, Phụ lục C)")]
    assert HD._kiem_noi_dung_truy_xuat(_out(tmp_path / "z"), "S", sach) == []

DE_CUONG_TLTK = """# ĐỀ CƯƠNG

## 2.6.3. Biến số

Bệnh thận mạn theo KDIGO 2024 [2]; eGFR theo phương trình năm 2021 [3].

#### 2.6.1.1. Bộ câu hỏi

#### 2.6.4.2. Biến độc lập

# TÀI LIỆU THAM KHẢO

1. Tác giả A. Bài trong nước. Tạp chí Y học. 2024;534(2):1-5.
2. KDIGO CKD Work Group. KDIGO 2024 Clinical Practice Guideline. Kidney Int. 2024;105(4S):S117-S314.
3. Inker LA, et al. New Creatinine-Based Equations. N Engl J Med. 2021;385(19):1737-1749.

# PHỤ LỤC C. PHIẾU THU THẬP SỐ LIỆU

| Câu | Nội dung | Trả lời | Mã biến |
|---|---|---|---|
| 1 | Mã nghiên cứu | ……… | record_id |
| 9a | Nếu câu 9 = Không: tuổi | ……… năm | sl_tuoi |

# PHỤ LỤC D. BẢNG BIẾN SỐ
"""


def _out_tltk(tmp_path: Path) -> Path:
    out = tmp_path / "S"
    out.mkdir(parents=True)
    (out / "DE_CUONG_NOP_HOI_DONG_S.md").write_text(DE_CUONG_TLTK, encoding="utf-8", newline="\n")
    return out


def test_so_tltk_phai_khop_danh_muc_cua_de_cuong_nop(tmp_path):
    # Đo trên BTM (29/11/2026): «KDIGO 2024 [3]», «ADA 2026 [2]», «CKD-EPI 2021 [39]» theo số của đề cương cũ
    ok = "Nguồn (đề cương nộp Hội đồng mục 2.6.3; KDIGO 2024 [2]; CKD-EPI 2021 [3])"
    dong = [_dong("record_id", nguon=ok), _dong("sl_tuoi", nguon=ok),
            _dong("a1", nguon="Định nghĩa (KDIGO 2024 [1])"),      # mục 1 mang năm 2024, nhưng đề cương trích là [2]
            _dong("a2", nguon="Phương trình (CKD-EPI 2021 [2])"),  # mục 2 không mang năm 2021
            _dong("a3", ly_do="Chỉ định ([9])")]                   # số không có trong danh mục
    loi = HD._kiem_noi_dung_truy_xuat(_out_tltk(tmp_path), "S", dong)
    tltk = [x for x in loi if "trích tài liệu tham khảo" in x]
    assert len(tltk) == 1 and "3 trích tài liệu tham khảo không khớp" in tltk[0], loi
    assert "a1: «KDIGO 2024 [1]» — đề cương nộp trích KDIGO 2024 là [2]" in tltk[0]
    assert "a2: «CKD-EPI 2021 [2]» — TLTK 2 không mang năm 2021" in tltk[0]
    assert "a3: [9] không có trong danh mục" in tltk[0]
    # Trích đúng (kể cả dạng danh sách «[2, 3]») ⇒ không báo
    sach = [_dong("record_id", nguon=ok), _dong("sl_tuoi", ly_do="Theo [2, 3] và [1–3]")]
    assert HD._kiem_noi_dung_truy_xuat(_out_tltk(tmp_path / "z"), "S", sach) == []


def test_bang_phai_phu_moi_cau_cua_phieu_in_co_cot_ma_bien(tmp_path):
    # Đo trên BTM (29/11/2026): câu 9a–9c của phiếu in không có trong bảng truy xuất, đề tài chưa có từ điển G5
    loi = HD._kiem_noi_dung_truy_xuat(_out_tltk(tmp_path), "S", [_dong("record_id")])
    assert any("chưa phủ 1 câu của phiếu in (PHỤ LỤC C, cột «Mã biến»: sl_tuoi)" in x for x in loi), loi
    # Phiếu không có cột «Mã biến» (bộ câu hỏi Likert, cột «Mã») ⇒ không kiểm phần này
    assert HD._kiem_noi_dung_truy_xuat(_out(tmp_path / "y"), "S", [_dong()]) == []


def test_khong_kiem_trich_dan_ngoai_de_cuong_va_khi_chua_co_de_cuong(tmp_path):
    # «SAP §5» không phải trích đề cương; mục một cấp («§5») không bị coi là mục đề cương
    assert HD._kiem_noi_dung_truy_xuat(_out(tmp_path), "S", [_dong(ly_do="Theo SAP §5 và §12")]) == []
    # Chưa có đề cương nộp ⇒ không so mục (vẫn kiểm nhãn chờ)
    loi = HD._kiem_noi_dung_truy_xuat(_out(tmp_path / "y", co_de_cuong=False), "S",
                                      [_dong(nguon="Lĩnh vực A (đề cương nộp Hội đồng §4.5.1)")])
    assert loi == []
