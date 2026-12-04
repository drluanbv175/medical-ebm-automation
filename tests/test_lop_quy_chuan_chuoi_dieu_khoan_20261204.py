# -*- coding: utf-8 -*-
"""Lớp quy chuẩn Q3 bắt CẢ CHUỖI điều khoản của văn bản pháp quy Việt Nam (04/12/2026).

Sự cố đo được 04/12/2026: mẫu `MAU["TT-43-2024-BYT"]` (cùng Luật 91/2025, NĐ 356/2025) chỉ bắt điều khoản ĐẦU TIÊN
sau tiền tố văn bản, và quét mã theo từng token chuỗi nên mảnh sau của hằng chuỗi nối ngầm bị bỏ. Căn cứ «Thông tư
43/2024/TT-BYT, Điều 7 khoản 1 điểm a; Điều 18 khoản 2 điểm đ; Điều 19 khoản 2;» « Phụ lục I mục 6 khoản 3.» chỉ có
7.1.a được đối chiếu với sổ — 18.2.đ, 19.2, 20.1, 6.1.c, 8.2 và các mục Phụ lục I lọt qua Q3.

Luật được canh:
  * mọi «Điều N [khoản K] [điểm x]» và «Phụ lục R [mục M] [khoản K]» nối bằng «;» «,» «và» «·» (cho phép chú giải
    trong ngoặc trước dấu nối) đều được bắt; chuỗi DỪNG ở chữ không phải điều khoản và ở tiền tố văn bản KHÁC;
  * dải được tách theo quy ước: «khoản 2–3» ⇒ 2, 3; «điểm a–đ» ⇒ a, b, c, d, đ (bảng chữ đặt tên điểm không có f, j,
    w, z); «Phụ lục I–V» ⇒ I…V; dải không hợp lệ ⇒ chỉ hai đầu;
  * viết tắt «Điều 7.1b» ⇒ 7.1.b (không phải «7»);
  * hằng chuỗi nối ngầm là MỘT chuỗi; được qua một chỗ xuống dòng giữa tiền tố và điều khoản đầu;
  * mã sống: mọi điều khoản trong CAN_CU / CAN_CU_THU_NGHIEM của hồ sơ sau chấp thuận được quét ở mức thi hành.
Ngoại tuyến. Đầu ra không phải ý kiến pháp lý. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import lop_quy_chuan as LQ  # noqa: E402

TT43 = LQ.TIEN_TO_VN["TT-43-2024-BYT"]
L91 = LQ.TIEN_TO_VN["LUAT-91-2025"]
ND356 = LQ.TIEN_TO_VN["ND-356-2025"]


def _tt43(s: str) -> list:
    return LQ.chuoi_dieu_khoan(TT43, s)


def test_ca_chuoi_can_cu_ho_so_sau_chap_thuan():
    s = ("Thông tư 43/2024/TT-BYT, Điều 6 khoản 1 điểm a; Điều 8 khoản 2; Điều 18 khoản 2 điểm a–đ; Điều 20 khoản 1;"
         " Điều 6 khoản 1 điểm c; Phụ lục I mục 6 khoản 4 và 5.")
    assert _tt43(s) == ["6.1.a", "8.2", "18.2.a", "18.2.b", "18.2.c", "18.2.d", "18.2.đ", "20.1", "6.1.c",
                        "PL-I.6.4", "PL-I.6.5"]


@pytest.mark.parametrize(("s", "ky_vong"), [
    ("Thông tư 43/2024/TT-BYT Điều 7 khoản 1 điểm b (Hội đồng chấp thuận miễn bản thông tin) và Điều 16 khoản 6",
     ["7.1.b", "16.6"]),                                                   # chú giải trong ngoặc trước dấu nối
    ("TT43/2024/TT-BYT Điều 15 · Helsinki (WMA, bản sửa 2024) §29", ["15"]),  # dừng ở chữ không phải điều khoản
    ("Thông tư 43/2024/TT-BYT, Điều 7 khoản 1 điểm a và các điều khác", ["7.1.a"]),
    ("Thông tư 43/2024/TT-BYT, Điều 18 khoản 2–3, Điều 19 khoản 2–3", ["18.2", "18.3", "19.2", "19.3"]),
    ("Thông tư 43/2024/TT-BYT, Điều 18 khoản 2, khoản 3 điểm c", ["18.2", "18.3.c"]),  # khoản nối tiếp kế thừa điều
    ("Thông tư 43/2024/TT-BYT, Phụ lục I mục 6 khoản 3).", ["PL-I.6.3"]),
    ("Thông tư 43/2024/TT-BYT (Phụ lục I–V là văn bản Hội đồng)", ["PL-I", "PL-II", "PL-III", "PL-IV", "PL-V"]),
    ("TT43/2024 Điều 7.1b)", ["7.1.b"]),                                   # viết tắt có dấu chấm
    ("Thông tư 43/2024/TT-BYT, Điều 5 khoản 1 điểm d–g", ["5.1.d", "5.1.đ", "5.1.e", "5.1.g"]),  # không có «f»
    ("Thông tư 43/2024/TT-BYT, Điều 5 khoản 1 điểm c–a", ["5.1.c", "5.1.a"]),  # dải ngược ⇒ chỉ hai đầu
    ("Thông tư 43/2024/TT-BYT, Điều 5 khoản 4–2", ["5.4", "5.2"]),
    ("Thông tư 43/2024/TT-BYT ngày 12/12/2024\n    Điều 2 khoản 1 (định nghĩa)", ["2.1"]),  # qua một chỗ xuống dòng
    ("Thông tư 43/2024/TT-BYT", []),
])
def test_chuoi_dieu_khoan_tt43(s, ky_vong):
    assert _tt43(s) == ky_vong


def test_khong_tinh_dieu_cua_van_ban_khac_cho_tt43():
    """«…; Luật 91/2025 Điều 23» là điều của Luật 91, không phải của Thông tư 43 — ở khe đầu lẫn giữa chuỗi."""
    assert _tt43("TT43/2024; Luật 91/2025/QH15 Điều 23 khoản 1") == []
    s = "Thông tư 43/2024/TT-BYT, Điều 7 khoản 1 điểm b; Luật 91/2025/QH15 Điều 23 khoản 1"
    assert _tt43(s) == ["7.1.b"] and LQ.chuoi_dieu_khoan(L91, s) == ["23.1"]


def test_chuoi_luat_91_va_nghi_dinh_356():
    assert LQ.chuoi_dieu_khoan(L91, "Luật 91/2025/QH15, Điều 3 khoản 3; Điều 23 khoản 1") == ["3.3", "23.1"]
    s = "Nghị định 356/2025/NĐ-CP (Công báo số 18 ngày 18/01/2026): Điều 4 khoản 2 và Điều 28 — nội dung"
    assert LQ.chuoi_dieu_khoan(ND356, s) == ["4.2", "28"]


def _cong_cu(tmp_path: Path, nguon: str) -> Path:
    d = tmp_path / "tools"
    d.mkdir(exist_ok=True)
    (d / "a.py").write_text(nguon, encoding="utf-8", newline="\n")
    return d


def test_quet_hang_chuoi_noi_ngam_la_mot_chuoi_thi_hanh(tmp_path):
    d = _cong_cu(tmp_path, 'CAN_CU = ("Thông tư 43/2024/TT-BYT, Điều 7 khoản 1 điểm a;"\n'
                           '          " Điều 20 khoản 1; Phụ lục I mục 6 khoản 4 và 5.")\n')
    kq = LQ.quet(d)["TT-43-2024-BYT"]
    for dk in ("7.1.a", "20.1", "PL-I.6.4", "PL-I.6.5"):
        assert kq[dk]["thi_hanh"] == ["tools/a.py:1"] and not kq[dk]["chu_thich"], dk


def test_quet_phan_chu_cua_f_string_va_docstring(tmp_path):
    d = _cong_cu(tmp_path, '"""Thông tư 43/2024/TT-BYT, Điều 15; Điều 16 khoản 6."""\n'
                           'X = f"Thông tư 43/2024/TT-BYT, Điều 8 khoản 2; Điều 20 khoản 1 — {1}"\n')
    kq = LQ.quet(d)["TT-43-2024-BYT"]
    assert kq["15"]["chu_thich"] and not kq["15"]["thi_hanh"] and kq["16.6"]["chu_thich"]
    assert kq["8.2"]["thi_hanh"] == ["tools/a.py:2"] and kq["20.1"]["thi_hanh"] == ["tools/a.py:2"]


def test_ma_song_can_cu_sau_chap_thuan_quet_du_o_muc_thi_hanh():
    """Mọi điều khoản của CAN_CU / CAN_CU_THU_NGHIEM được Q3 thấy ở mức thi hành (và Q3 trên sổ thật đạt)."""
    import ho_so_sau_chap_thuan as SCT

    kq = LQ.quet(LQ.REPO / "tools")["TT-43-2024-BYT"]
    can = {dk for bo in (SCT.CAN_CU, SCT.CAN_CU_THU_NGHIEM) for s in bo.values() for dk in _tt43(s)}
    assert {"6.1.a", "6.1.c", "7.1.a", "8.2", "18.2.đ", "18.3.c", "19.2", "19.3", "20.1", "PL-I.6.3", "PL-I.6.6"} <= can
    for dk in sorted(can):
        assert any("ho_so_sau_chap_thuan.py" in v for v in kq.get(dk, {}).get("thi_hanh", [])), dk
    so = {c["ma"]: set(c["dieu_khoan"]) for c in LQ.json.loads(LQ.TEP_SO.read_text(encoding="utf-8"))["chuan"]}
    assert can <= so["TT-43-2024-BYT"], sorted(can - so["TT-43-2024-BYT"])
    assert "7" not in so["TT-43-2024-BYT"], "«Điều 7» trơn chỉ là dấu vết mẫu cũ đọc «Điều 7.1b»"
