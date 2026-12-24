"""Lỗi tìm được khi đọc bài ca–thuần tập và chuỗi ca tự đối chứng như phản biện (24/12/2026): giả định của phân tích
chính bị bác bỏ mà Bàn luận im lặng; cùng một cận khoảng tin cậy in hai kiểu do làm tròn hai lần; bảng tỷ suất và bảng
mốc thời gian gọi nhóm là «0», «1»; «1000,0 đơn vị», «12,0»; mục lọc hồ sơ (RECORD 13.1) để trống dù G6 đã đếm người
thiếu dữ liệu. Bài nguy cơ cạnh tranh: tiêu đề bảng lọt tên biến máy, cột Fine–Gray ghi «HR», ước lượng khác nhau theo
giới (p tương tác 0,009) mà Bàn luận không nhắc."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]

import ban_nop_g7 as BN  # noqa: E402
import run_g7_auto as G7  # noqa: E402


def _sccs(irr: float, p: float, mo_hinh: str = "phu") -> dict:
    return {"loai_dac_thu": "sccs", "dac_thu": {"kiem_truoc": {
        "do_dai": 30, "mo_hinh": mo_hinh, "irr": irr, "irr_ci_95": [0.1313, 0.7787], "p": p,
        "nguy_co": {"irr": 1.5346, "irr_ci_95": [0.9991, 2.3572], "p": 0.0505}}}}


# ───────────────────────────── giả định bị bác bỏ ─────────────────────────────
def test_phoi_nhiem_phu_thuoc_bien_co_phai_noi_chieu_lech():
    khoa, cau = G7.gia_dinh_bi_bac_bo_g7(_sccs(0.3197, 0.0121))
    assert khoa == "sccs" and "phơi nhiễm phụ thuộc biến cố" in cau
    assert "có thể cao hơn thực tế" in cau and "IRR 1.5346" in cau  # biến cố thưa đi ngay trước phơi nhiễm
    assert "có thể thấp hơn thực tế" in G7.gia_dinh_bi_bac_bo_g7(_sccs(2.4, 0.01))[1]
    # mô hình chính đã tách khoảng trước phơi nhiễm ⇒ không nói ước lượng chính lệch
    assert "thực tế" not in G7.gia_dinh_bi_bac_bo_g7(_sccs(0.3197, 0.0121, "chinh"))[1]


@pytest.mark.parametrize("tt", [
    _sccs(0.8, 0.3), {"loai_dac_thu": "sccs", "dac_thu": {}}, {"loai_dac_thu": "sccs"}, {},
    {"loai_dac_thu": "canh_tranh", "dac_thu": {"ti_le": {"p": 0.17}}},
    {"survival": {"adjusted": {"schoenfeld": {"p_nhom": 0.45}}, "crude": {"schoenfeld": {"p_nhom": 0.01}}}}])
def test_gia_dinh_giu_hoac_khong_do_duoc_thi_khong_noi(tt):
    assert G7.gia_dinh_bi_bac_bo_g7(tt) is None


@pytest.mark.parametrize("tt", [
    {"loai_dac_thu": "canh_tranh", "dac_thu": {"ti_le": {"p": 0.004}}},
    {"loai_dac_thu": "ca_thuan_tap", "dac_thu": {"ti_le": {"p": 0.004}}},
    {"survival": {"adjusted": {"schoenfeld": {"p_nhom": 0.01}}}},
    {"survival": {"crude": {"schoenfeld": {"p_nhom": 0.01}}}}])
def test_hazard_khong_ty_le_thi_noi_hr_la_trung_binh(tt):
    khoa, cau = G7.gia_dinh_bi_bac_bo_g7(tt)
    assert khoa == "ti_le" and "hiệu ứng đổi theo thời gian" in cau


def test_han_che_chi_them_khi_tac_gia_chua_ban(monkeypatch, tmp_path):
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda d: {"hop_le": True, "tom_tat": _sccs(0.3197, 0.0121)})
    dong = G7.han_che_gia_dinh_g7(tmp_path, "Thuốc tự mua không có trong hồ sơ.")
    assert len(dong) == 1 and dong[0].startswith("Giả định của phân tích chính không giữ được:") and "0,3197" in dong[0]
    assert dong[0].rstrip().endswith(G7.NHAN_DOI_CHIEU_G6)
    assert G7.han_che_gia_dinh_g7(tmp_path, "Phơi nhiễm phụ thuộc biến cố có thể làm IRR lệch lên.") == []
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda d: {"hop_le": False})
    assert G7.han_che_gia_dinh_g7(tmp_path) == []


def _chi_muc(d: Path, p: float, alpha=None) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    van = json.dumps({"phan_nhom": {"so_sanh": [{"bien": "gioi", "p": p}]}, "da_so_sanh": {"alpha": alpha}})
    (d / G7.TEP_SAP_KET_QUA_G6).write_text(van, encoding="utf-8", newline="\n")
    return d


def test_uoc_luong_khac_nhau_giua_phan_nhom_phai_vao_han_che(tmp_path):
    dong = G7.han_che_phan_nhom_g7(_chi_muc(tmp_path / "a", 0.009), "Sai lệch nhớ lại.")
    assert len(dong) == 1 and "theo `gioi` (p tương tác = 0,009)" in dong[0] and "kết quả thăm dò" in dong[0]
    assert G7.han_che_phan_nhom_g7(tmp_path / "a", "Ước lượng ở phân nhóm nam thấp hơn.") == []  # tác giả đã bàn
    assert G7.han_che_phan_nhom_g7(_chi_muc(tmp_path / "b", 0.2), "") == []
    assert G7.han_che_phan_nhom_g7(_chi_muc(tmp_path / "c", 0.04, 0.0125), "") == []  # ngưỡng theo SAP
    assert G7.han_che_phan_nhom_g7(tmp_path, "") == []


def test_ban_thao_goi_cau_gia_dinh(monkeypatch, tmp_path):
    from tests.test_g7_bien_the_k18_20261122 import _meta  # noqa: PLC0415 — chung bộ tham số đề tài tối thiểu

    d = _meta(tmp_path, {"G1": {"design_code": "cohort"}})
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda x: {"hop_le": True, "tom_tat": _sccs(0.3197, 0.0121)})
    _chi_muc(d, 0.009)
    han_che = "\n".join(G7.khoi_chuan_bao_cao_g7(d, d.name, "cohort", None, [])["ban_luan_han_che"])
    assert "Giả định của phân tích chính không giữ được" in han_che
    assert "có thể khác nhau giữa các phân nhóm" in han_che


# ───────────────────────────── một cận, một cách in ─────────────────────────────
def test_cau_doi_chieu_do_nhay_khong_lam_tron_hai_lan(monkeypatch, tmp_path):
    chinh = {"thuoc_do": "IRR", "uoc_luong": 1.6341, "ci_95": [1.0648, 2.50804]}
    phu = {"thuoc_do": "IRR", "uoc_luong": 1.419, "ci_95": [0.932, 2.1]}
    monkeypatch.setattr(G7, "_doi_chieu_do_nhay_g7", lambda d, s: {"tong": 1, "khac": [
        {"id": "x", "mo_ta": "Độ nhạy: cửa sổ nguy cơ ngày 0–13 — lý do", "chinh": chinh, "do_nhay": phu}]})
    cau = G7.cau_doi_chieu_do_nhay_g7(tmp_path, "X", {})[0]
    assert "IRR = 1,6341 (95% CI 1,0648–2,508)" in cau  # nguyên văn tệp G6, bản nộp mới làm tròn
    assert "IRR = 1,419 (95% CI 0,932–2,1)" in cau  # «1.419» với dấu chấm bị đọc thành một nghìn bốn trăm
    assert ": cửa sổ nguy cơ ngày 0–13, IRR" in cau
    assert "(95% CI 1,06–2,51)" in BN._tron_so(["## III. KẾT QUẢ", cau])[1]


# ───────────────────────────── tên nhóm và số nguyên trong bảng ─────────────────────────────
def test_bang_ty_suat_ca_thuan_tap_goi_nhom_bang_ten():
    ts = {g: {"ca": 41, "nguoi_thoi_gian_uoc": 342063.0, "ty_suat": 2.0698} for g in ("0", "1", "tong")}
    van = "\n".join(G7._khoi_ca_thuan_tap_g6({"n": 1794, "ty_suat": ts, "he_so_ty_suat": 1000.0}, "x", ""))
    assert "| Nhóm 0 | 41 |" in van and "| Nhóm 1 | 41 |" in van and "| Toàn mẫu | 41 |" in van


def test_bang_moc_nguy_co_canh_tranh_goi_nhom_bang_ten():
    m = {"moc": 12.0, "n_rui_ro": 3532, "quan_tam": {"uoc": 0.037, "ci_95": [0.032, 0.043]},
         "canh_tranh": {"uoc": 0.039, "ci_95": [0.033, 0.045]}}
    van = "\n".join(G7._khoi_canh_tranh_g6({"n": 6000, "cif": {"nhom": {"0": [m], "1": [m]}}}, "x", ""))
    assert "| Nhóm 0 | 12.0 | 3532 |" in van and "| Nhóm 1 | 12.0 | 3532 |" in van


def test_bang_fine_gray_ghi_shr_va_bang_theo_nguyen_nhan_ghi_hr():
    m = {"nhom": {"hr": 1.34, "hr_ci_95": [1.12, 1.6], "p": 0.001}}
    van = "\n".join(G7._khoi_canh_tranh_g6({"n": 6000, "fine_gray": m, "nguyen_nhan": {"quan_tam": m}}, "x", ""))
    dau = [d for d in van.splitlines() if d.startswith("| Biến |")]
    assert dau == ["| Biến | SHR | 95% CI | p |", "| Biến | HR | 95% CI | p |"]


def test_ten_bien_o_cuoi_tieu_de_bang_thanh_nhan():
    nhan = {"tuoi": {"nhan": "Tuổi (năm)"}, "corticoid": {"nhan": "Dùng corticoid"}, "loang": {"nhan": "Loãng xương"}}
    dong = BN._doi_khoi_ten_may("*Mô hình hiệu chỉnh theo các hiệp biến định trước tuoi, corticoid, loang:*", nhan, {})
    assert dong == "*Mô hình hiệu chỉnh theo các hiệp biến định trước tuổi, dùng corticoid, loãng xương:*"


def test_ban_nop_khong_in_so_nguyen_kem_phay_khong():
    dau, gach = "| Nhóm | Mốc | Số người còn nguy cơ |", "|---|---|---|"
    van = BN._tron_so(["## III. KẾT QUẢ", "*Bảng 3 (mỗi 1000,0 đơn vị người–thời gian)*", dau, gach,
                       "| a | 12,0 | 3532 |", "| b | 24,0 | 3176 |"])
    assert "(mỗi 1000 đơn vị người–thời gian)" in van[1] and van[4:] == ["| a | 12 | 3532 |", "| b | 24 | 3176 |"]
    # mốc có phần lẻ thật thì cả cột giữ nguyên
    assert BN._tron_so(["## III. KẾT QUẢ", dau, gach, "| a | 12,0 | 1 |", "| b | 4,5 | 1 |"])[3] == "| a | 12,0 | 1 |"


# ───────────────────────────── RECORD 13.1 ─────────────────────────────
@pytest.mark.parametrize("n, tb, co", [
    (0, {"tuoi": 0}, "Không hồ sơ nào thiếu dữ liệu ở các biến của phân tích chính"),
    (37, {"tuoi": 0, "egfr": 37}, "37 hồ sơ không vào phân tích chính vì thiếu dữ liệu ở `egfr` (37)"),
    (37, {}, "37 hồ sơ không vào phân tích chính vì thiếu dữ liệu (phân tích ca đầy đủ, G6)")])
def test_loc_ho_so_cua_phan_tich_dac_thu(monkeypatch, tmp_path, n, tb, co):
    tt = {"loai_dac_thu": "sccs", "n_loai_thieu": n, "thieu_theo_bien": tb}
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda d: {"hop_le": True, "tom_tat": tt})
    monkeypatch.setattr(G7, "doc_so_do_luong_g7", lambda d, s: None)
    dong = G7._loc_du_lieu_record_g7(tmp_path, "X")[2]
    assert co in dong and dong.rstrip().endswith(G7.NHAN_DOI_CHIEU_G6)
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda d: {"hop_le": True, "tom_tat": {"loai_dac_thu": "sccs"}})
    assert "[CẦN" in G7._loc_du_lieu_record_g7(tmp_path, "X")[2]
