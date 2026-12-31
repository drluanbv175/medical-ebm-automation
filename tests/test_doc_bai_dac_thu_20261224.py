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
import g7_quality_gate as G7Q  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from test_g7_bang1_ket_cuc_phu_tu_g6_20261115 import _chi_muc as _chi_muc_g7  # noqa: E402
from test_g7_bang1_ket_cuc_phu_tu_g6_20261115 import _de_tai as de_tai_g7  # noqa: E402
from test_g7_tu_dien_ket_qua_g6_20261115 import _ghi_tom_tat, _tom_tat_nhi_phan  # noqa: E402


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


@pytest.mark.parametrize("da_ban,con_cau", [
    ({"diem_manh": "Phơi nhiễm phụ thuộc biến cố được kiểm bằng cửa sổ trước phơi nhiễm."}, True),
    ({"doi_chieu": "Các nghiên cứu trước cũng kiểm phơi nhiễm phụ thuộc biến cố."}, True),
    ({"han_che": "Phơi nhiễm phụ thuộc biến cố có thể làm IRR lệch lên."}, False),
    ({"phat_hien": "IRR cần đọc cùng khả năng phơi nhiễm phụ thuộc biến cố."}, False),
    ({"ham_y": "Phơi nhiễm phụ thuộc biến cố khiến chưa thể khuyến cáo."}, False)])
def test_diem_manh_noi_co_kiem_khong_phai_la_da_ban_gia_dinh_bi_bac_bo(monkeypatch, tmp_path, da_ban, con_cau):
    """25/12/2026: đoạn Điểm mạnh khoe «giả định được kiểm bằng cửa sổ trước phơi nhiễm» nên máy tưởng tác giả đã bàn;
    phép kiểm bác bỏ giả định (p = 0,012) mà Hạn chế không có câu nào."""
    from tests.test_g7_bien_the_k18_20261122 import _meta  # noqa: PLC0415

    d = _meta(tmp_path, {"G1": {"design_code": "cohort"}})
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda x: {"hop_le": True, "tom_tat": _sccs(0.3197, 0.0121)})
    monkeypatch.setattr(G7, "ban_luan_tu_dien_giai_g7", lambda _d, _s: da_ban)
    han_che = "\n".join(G7.khoi_chuan_bao_cao_g7(d, d.name, "cohort", None, [])["ban_luan_han_che"])
    assert ("Giả định của phân tích chính không giữ được" in han_che) is con_cau


def test_bai_n_cua_1_noi_hieu_lay_theo_chieu_nao():
    """25/12/2026: mọi bảng in «Hiệu B − A» mà không chỗ nào nói B, A là điều kiện gì — người đọc không biết dấu âm
    nghĩa là can thiệp hạ hay nâng kết cục. Tên cột của chu kỳ đầu (thay bằng nhãn ở bước sau) nói đúng chiều."""
    kq = {"n": 3, "theo_chu_ky": [{"chu_ky": 1, "cot": "hieu_1", "n": 3, "tb": -3.0, "sd": 1.0},
                                  {"chu_ky": 2, "cot": "hieu_2", "n": 3, "tb": -2.0, "sd": 1.0}]}
    ra = G7._khoi_n_cua_1_g6(kq, "G6_x.json", "", None)
    assert ra[1].startswith("Hiệu B − A của chu kỳ đầu là «`hieu_1`»; các chu kỳ sau lấy hiệu cùng chiều")
    assert "Hiệu B − A của chu kỳ đầu" not in "\n".join(G7._khoi_n_cua_1_g6({"n": 3}, "G6_x.json", "", None))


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
    assert "độ nhạy: cửa sổ" not in cau.lower()  # đầu câu đã nói «độ nhạy»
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


@pytest.mark.parametrize("nhan, ra", [
    ("thời gian đến gãy xương hoặc kiểm duyệt (tháng)", "| Nhóm | Mốc (tháng) | Số người còn nguy cơ |"),
    ("số ngày theo dõi", "| Nhóm | Mốc (đơn vị của biến số ngày theo dõi) | Số người còn nguy cơ |")])
def test_cot_moc_cua_bang_ty_le_mac_tich_luy_noi_don_vi(nhan, ra):
    """26/12/2026 (đọc bài đoàn hệ nguy cơ cạnh tranh): cột «Mốc» in 12, 24, 36 mà không nói là tháng hay năm."""
    m = {"moc": 12.0, "n_rui_ro": 3532, "quan_tam": {"uoc": 0.037, "ci_95": [0.032, 0.043]}}
    kq = {"n": 6000, "cif": {"nhom": {"0": [m], "1": [m]}}, "cot": {"thoi_gian": "tg_gay"}}
    dong = G7._khoi_canh_tranh_g6(kq, "x", "")
    dau = next(d for d in dong if d.startswith("| Nhóm | Mốc"))
    assert dau.startswith("| Nhóm | Mốc (đơn vị của biến `tg_gay`) | Số người còn nguy cơ |")
    than = next(d for d in dong if d.startswith("| Nhóm 0"))
    van = BN._tron_so([BN._doi_khoi_ten_may(d, {}, {}) for d in (
        "## III. KẾT QUẢ", dau.replace("`tg_gay`", nhan), "|" + "---|" * 7, than.replace("12.0", "12,0"))])
    assert van[1].startswith(ra), van[1]
    assert van[3].startswith("| Nhóm 0 | 12 |"), "mốc là số nguyên thì in 12, không in 12,0"
    khong = G7._khoi_canh_tranh_g6({**kq, "cot": {}}, "x", "")
    assert any(d.startswith("| Nhóm | Mốc | Số người") for d in khong)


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


# ───────────────────────────── bài liên quan di truyền, đọc như phản biện ─────────────────────────────
def _de_tai(tmp_path: Path, ma: str, so: list, g6: dict, bien_the: str = "") -> Path:
    d = tmp_path / "X"
    d.mkdir()
    (d / "G1_checkpoint.json").write_text(json.dumps({"design": {"internal_code": ma}}), encoding="utf-8", newline="\n")
    (d / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": bien_the}}}}),
                                       encoding="utf-8", newline="\n")
    (d / "SO_DO_LUONG_X.csv").write_text("buoc,n,loai,nhanh,ly_do\n" + "".join(
        f"Tiềm năng,{n + 10},chinh,{t},\nKhông tham gia,10,loai,{t},Từ chối: 10\nĐưa vào phân tích,{n},chinh,{t},\n"
        for t, n in so), encoding="utf-8", newline="\n")
    (d / "G6_analysis_summary.json").write_text(json.dumps(g6), encoding="utf-8", newline="\n")
    return d


_DI_TRUYEN = {"n_total": 960, "loai_dac_thu": "di_truyen", "dac_thu": {"n": 960, "n_ca": 320, "n_chung": 640}}
_BENH_CHUNG = {"n_total": 960, "table1": {"n_per_group": {"0": 700, "1": 260}},
               "theo_benh": {"table1": {"n_per_group": {"ca bệnh": 320, "chứng": 640}}}}
_RCT = {"n_total": 960, "table1": {"n_per_group": {"0": 640, "1": 320}}}


@pytest.mark.parametrize("ma, g6, ten", [
    ("case_control", _DI_TRUYEN, ("Ca bệnh", "Chứng")), ("case_control", _BENH_CHUNG, ("Ca bệnh", "Chứng")),
    ("rct", _RCT, ("Can thiệp", "Chứng"))])
def test_so_do_cung_tong_nhung_khac_tung_nhom_thi_chan(tmp_path, ma, g6, ten):
    d = _de_tai(tmp_path, ma, list(zip(ten, (480, 480))), g6)
    kq = G7Q.doi_chieu_luong_theo_nhom(d, "X")
    assert kq["status"] == "BLOCK" and "480 + 480" in kq["evidence"]
    (d / "SO_DO_LUONG_X.csv").write_text(
        (d / "SO_DO_LUONG_X.csv").read_text(encoding="utf-8").replace(f"480,chinh,{ten[0]}", f"320,chinh,{ten[0]}")
        .replace(f"490,chinh,{ten[0]}", f"330,chinh,{ten[0]}").replace(f"480,chinh,{ten[1]}", f"640,chinh,{ten[1]}")
        .replace(f"490,chinh,{ten[1]}", f"650,chinh,{ten[1]}"), encoding="utf-8", newline="\n")
    assert G7Q.doi_chieu_luong_theo_nhom(d, "X")["status"] == "PASS"


@pytest.mark.parametrize("ma, so, bien_the", [
    ("rct", (480, 480), "crossover"),  # nhánh là trình tự, không phải nhóm so sánh
    ("cohort", (480, 480), ""),
    ("rct", (400, 400), "")])  # khác tổng: phép so N đã lo
def test_khong_phai_nhom_so_sanh_hoac_khac_tong_thi_khong_doi_chieu(tmp_path, ma, so, bien_the):
    d = _de_tai(tmp_path, ma, list(zip(("Can thiệp", "Chứng"), so)), _RCT, bien_the)
    assert G7Q.doi_chieu_luong_theo_nhom(d, "X") is None


def test_cong_g7_goi_doi_chieu_theo_nhom(monkeypatch, tmp_path):
    (tmp_path / "G6_analysis_summary.json").write_text("{}", encoding="utf-8", newline="\n")
    (tmp_path / "DATA_LOCK_manifest.json").write_text(json.dumps(
        {"status": "LOCKED_FOR_ANALYSIS", "locked_at": "2026-12-01T00:00:00+07:00"}), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7Q, "_cham_mot_tom_tat", lambda *a, **k: {"status": "PASS", "evidence": "đủ"})
    monkeypatch.setattr(G7Q, "doi_chieu_luong_theo_nhom", lambda *a: {"status": "BLOCK", "evidence": "lệch nhóm"})
    kq = G7Q.doi_chieu_ket_qua_g6("X", tmp_path, "")
    assert kq == {"status": "BLOCK", "evidence": "lệch nhóm"}


def test_so_do_gia_lap_chia_nhanh_theo_cot_ca_chung(tmp_path):
    import gia_lap_tron_vong as GL

    m = object.__new__(GL.TronVong)
    m.thiet_ke, m.kb, m.out, m.study = "case_control", {}, tmp_path, "ZZTEST"
    (tmp_path / "05_clean_locked").mkdir()
    (tmp_path / "05_clean_locked" / "a.csv").write_text("nhom_ca\n" + "1\n" * 2 + "0\n" * 4, encoding="utf-8",
                                                        newline="\n")
    dt = {"phan_tich": [{"vai": "chinh", "tham_so": {"loai_dac_thu": "di_truyen", "nhom": "nhom_ca"}}]}
    assert m._chia_nhanh_luong(["Ca bệnh", "Chứng"], 960, dt) == {"Ca bệnh": 320, "Chứng": 640}


def test_so_do_gia_lap_chi_dem_nguoi_thuoc_quan_the_phan_tich(tmp_path):
    """Bộ dữ liệu ghi cả người bị loại ở sàng lọc: đếm ca, chứng phải theo bộ lọc của phân tích chính."""
    import gia_lap_tron_vong as GL

    m = object.__new__(GL.TronVong)
    m.thiet_ke, m.kb, m.out, m.study = "case_control", {}, tmp_path, "ZZTEST"
    (tmp_path / "05_clean_locked").mkdir()
    tep = tmp_path / "05_clean_locked" / "a.csv"
    tep.write_text("nhom_ca,du\n" + "1,1.0\n" * 2 + "1,0\n" * 4 + "0,1\n" * 6, encoding="utf-8", newline="\n")
    dt = {"phan_tich": [{"vai": "chinh", "tham_so": {"outcome": "nhom_ca", "loc": "du == 1"}}]}
    assert m._chia_nhanh_luong(["Ca bệnh", "Chứng"], 8, dt) == {"Ca bệnh": 2, "Chứng": 6}
    # người thiếu hiệp biến không vào phân tích ca đầy đủ: đếm đúng từng nhóm, không chia theo tỷ lệ của cả bộ
    dt["phan_tich"][0]["tham_so"]["covariates"] = ["tuoi"]
    tep.write_text("nhom_ca,du,tuoi\n" + "1,1,60\n" * 2 + "1,1,\n" * 4 + "0,1,70\n" * 6, encoding="utf-8", newline="\n")
    assert m._chia_nhanh_luong(["Ca bệnh", "Chứng"], 8, dt) == {"Ca bệnh": 2, "Chứng": 6}


def test_so_do_gia_lap_loc_theo_bien_phai_sinh(tmp_path):
    """Cột lọc «đủ tiêu chuẩn» do máy tính, không nằm trong tệp khoá: đọc thẳng tệp thì mọi hàng trượt và sơ đồ chia đều
    288/289 trong khi phân tích có 195 ca, 382 chứng."""
    import bien_phai_sinh as BPS
    import gia_lap_tron_vong as GL

    (tmp_path / "study_meta.json").write_text('{"study_kind": "synthetic_test"}', encoding="utf-8", newline="\n")
    ct = "neu(tc == 1 and lt == 0, 1, 0)"
    hang = dict.fromkeys(BPS.COT_DAC_TA_CHUAN, "") | {"ten_bien": "du", "cong_thuc": f'"{ct}"', "bien_nguon": "tc lt"}
    (tmp_path / BPS.TEP_DAC_TA).write_text(
        ",".join(BPS.COT_DAC_TA_CHUAN) + "\n" + ",".join(hang.values()) + "\n", encoding="utf-8", newline="\n")
    m = object.__new__(GL.TronVong)
    m.thiet_ke, m.kb, m.out, m.study = "case_control", {}, tmp_path, "ZZTEST"
    (tmp_path / "05_clean_locked").mkdir()
    (tmp_path / "05_clean_locked" / "a.csv").write_text(
        "nhom_ca,tc,lt\n" + "1,1,0\n" * 2 + "1,1,1\n" * 4 + "0,1,0\n" * 6 + "0,0,0\n", encoding="utf-8", newline="\n")
    dt = {"phan_tich": [{"vai": "chinh", "tham_so": {"outcome": "nhom_ca", "loc": "du == 1"}}]}
    assert m._chia_nhanh_luong(["Ca bệnh", "Chứng"], 8, dt) == {"Ca bệnh": 2, "Chứng": 6}


def test_cau_phuong_phap_tron_menh_de():
    dai = "Hồi quy logistic " + "a" * 500 + "; mô hình trội"
    assert G7._phuong_phap_g6({"phuong_phap": dai}).endswith("; mô hình trội")
    assert G7._phuong_phap_g6({"phuong_phap": dai}).startswith("hồi quy logistic")
    assert G7._phuong_phap_g6({"phuong_phap": "Cox có trọng số"}) == "Cox có trọng số"
    assert G7._phuong_phap_g6({"phuong_phap": "Fine–Gray (HR)"}) == "Fine–Gray (HR)"
    assert G7._phuong_phap_g6({"phuong_phap": "tổng hợp điểm chấm"}, dau_cau=True) == "Tổng hợp điểm chấm"
    rat_dai = "Hồi quy; " + "b" * 880 + "; phần cuối bị bỏ trọn mệnh đề"
    assert G7._phuong_phap_g6({"phuong_phap": rat_dai}) == "hồi quy; " + "b" * 880


def test_chu_thich_hinh_giu_dau_sao_cua_ten_alen():
    assert G7._BO_DAU_NHAN_MANH.sub("", "**Tỷ số chênh** mỗi alen CYP2C9*3 (*chính*)") == \
        "Tỷ số chênh mỗi alen CYP2C9*3 (chính)"


def test_ban_word_khong_in_nghieng_giua_hai_ten_alen():
    import md2docx_vn as MD

    van = "alen CYP2C9*3 và alen CYP2C9*2"
    assert MD._INLINE_RE.split(van) == [van]
    assert "*chính*" in MD._INLINE_RE.split("mô hình *chính* và alen")


def test_phan_tich_phu_trung_luot_chinh_khong_in_lai_bang(monkeypatch, tmp_path):
    out = de_tai_g7(tmp_path)
    kq = {"n": 200, "or_moi_alen": {"uoc": 1.53}}
    chung = {"loai_dac_thu": "di_truyen", "multivariate": None, "multiple_imputation": None, "table1": None}
    _ghi_tom_tat(out, _tom_tat_nhi_phan(**chung, dac_thu=kq))
    _ghi_tom_tat(out, _tom_tat_nhi_phan(**chung, dac_thu=kq), "G6_P1_analysis_summary.json")
    _ghi_tom_tat(out, _tom_tat_nhi_phan(**chung, dac_thu={**kq, "or_moi_alen": {"uoc": 1.77}}),
                 "G6_P2_analysis_summary.json")
    _chi_muc_g7(out, [{"id": i, "vai": "phu", "sap_muc": "§4", "mo_ta": m, "trang_thai": "DA_CHAY", "gate": f"G6_{i}"}
                      for i, m in (("P1", "ước lượng thô"), ("P2", "mô hình khác"))])
    monkeypatch.setattr(G7, "_khoi_mac_dinh_g6", lambda t, *a: [f"OR = {t['dac_thu']['or_moi_alen']['uoc']}"])
    p1, p2 = "\n".join(G7.dung_ket_cuc_phu_g6(out)).split("**`P2`**")
    assert G7.CAU_TRUNG_CHINH_G7.strip() in p1 and "OR = " not in p1
    assert G7.CAU_TRUNG_CHINH_G7.strip() not in p2 and "OR = 1" in p2


@pytest.mark.parametrize("bien_the, g3, chinh, kem", [
    ("genetic_association", {}, "STROBE 2007", " và STREGA 2009"),
    ("", {"hypothesis_type": "non_inferiority"}, "CONSORT 2025",
     " và phần mở rộng CONSORT 2012 cho thử nghiệm không kém hơn và tương đương"),
    ("n_of_1", {}, "CONSORT 2025", " và CENT 2015"),  # SPENT là chuẩn của đề cương
    ("case_report", {}, "CARE 2013", ""), ("", {"hypothesis_type": "superiority"}, "CONSORT 2025", "")])
def test_khai_du_chuan_bao_cao_cua_bien_the(tmp_path, bien_the, g3, chinh, kem):
    (tmp_path / "study_meta.json").write_text(json.dumps(
        {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": bien_the}}}}), encoding="utf-8", newline="\n")
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps(g3), encoding="utf-8", newline="\n")
    assert G7.chuan_kem_g7(tmp_path, chinh) == kem


@pytest.mark.parametrize("dac_thu, khoa", [
    ({"hwe_chung": {"p_chinh_xac": 0.0004}, "dem_kieu_gen": {"ca": {"0": 9, "1": 9, "2": 2}}}, "hwe"),
    ({"hwe_chung": {"p_chinh_xac": 0.4}, "dem_kieu_gen": {"ca": {"0": 9, "1": 9, "2": 4}}}, "o_kieu_gen"),
    ({"hwe_chung": {"p_chinh_xac": 0.001}, "dem_kieu_gen": {"ca": {"0": 9, "1": 9, "2": 5}}}, None)])
def test_o_kieu_gen_nho_va_lech_hardy_weinberg_phai_vao_han_che(dac_thu, khoa):
    kq = G7.gia_dinh_bi_bac_bo_g7({"loai_dac_thu": "di_truyen", "dac_thu": dac_thu})
    assert (kq[0] if kq else None) == khoa
    if khoa == "o_kieu_gen":
        assert "dưới 5 người" in kq[1] and " 4 " not in kq[1]  # số thật của ô có thể phải che
        assert G7.re.search(G7._DA_BAN_GIA_DINH[khoa], "Ô đồng hợp alen thứ yếu có ít người", G7.re.IGNORECASE)


_NHAN = {"tuoi": {"nhan": "Tuổi (năm)"}, "gioi": {"nhan": "Giới"}}


@pytest.mark.parametrize("cu, moi", [
    ("Hồi quy logistic, hiệu chỉnh tuoi, gioi; KTC", "Hồi quy logistic, hiệu chỉnh tuổi, giới; KTC"),
    ("Lưu ý diễn giải của G6: liên quan", "Lưu ý: liên quan"), ("Cảnh báo của G6: chỉ 8", "Lưu ý: chỉ 8"),
    ("Dữ liệu thiếu (đếm trước khi loại, G6): 0", "Dữ liệu thiếu (đếm trước khi loại): 0"),
    ("gán đa trị (m = 20, G6).", "gán đa trị (m = 20)."),
    ("Mẫu (STREGA 2009 mục 8b): máu; không suy luận kiểu gen (mục 12g).", "Mẫu: máu; không suy luận kiểu gen."),
    ("ước lượng thô (chỉ kiểu gen, STROBE 16a) — bảng", "ước lượng thô (chỉ kiểu gen) — bảng"),
    ("**Kiểm soát sai lệch — STROBE mục 9:**", "**Kiểm soát sai lệch:**"),
    ("*Bảng 1 (STROBE mục 14a và 15 cho nghiên cứu bệnh–chứng): a*", "*Bảng 1: a*"),
    ("| STREGA 2009 (STREGA 2009 mục 8b) | x |", "| STREGA 2009 (STREGA 2009 mục 8b) | x |"),
    ("Cỡ mẫu được tính theo bộ tính của biến thể nghiên cứu (genetic — x), một biến thể — Slager 2001: 320 ca",
     "Cỡ mẫu được tính theo Slager 2001: 320 ca"),
    ("Báo cáo theo thêm TREND 2004 — chuẩn báo cáo", "Bài cũng theo TREND 2004, chuẩn báo cáo")])
def test_ban_nop_khong_con_chu_cua_he_va_so_muc_bang_kiem(cu, moi):
    assert BN._lam_sach_dong(cu, _NHAN, {}) == moi


def test_luu_y_giong_nhau_chi_in_mot_lan():
    assert BN._bo_luu_y_lap(["Lưu ý: a", "x", "Lưu ý: a  ", "Lưu ý: b", "x"]) == ["Lưu ý: a", "x", "Lưu ý: b", "x"]


def test_so_muc_bang_kiem_khong_bi_coi_la_so_lieu_mat():
    van = "## III. KẾT QUẢ\n\n**Chọn quần thể (RECORD 2015 mục 13.1):** 25,7 người\n"
    assert BN.so_mat(van, "## III. KẾT QUẢ\n\n**Chọn quần thể:** 25,7 người\n") == []
    assert BN.so_mat(van, "## III. KẾT QUẢ\n\n**Chọn quần thể:** người\n") == ["25,7"]


# ───────────────────────────── can thiệp có nhóm chứng không ngẫu nhiên ─────────────────────────────
def test_hieu_so_trung_binh_tho_co_ktc_welch_khi_kiem_dinh_mann_whitney():
    """Kết cục liên tục lệch: bài in «MD = -2,30» trần, không khoảng tin cậy (SAMPL, CONSORT mục 26)."""
    import pandas as pd
    import run_stats_analysis as RSA
    from scipy import stats

    a = pd.Series([1.0, 1, 1, 2, 2, 3, 4, 9, 15, 30] * 6)
    b = pd.Series([1.0, 1, 2, 2, 3, 3, 6, 12, 22, 41] * 6)
    po = RSA.compare_primary_outcome(pd.DataFrame({"y": pd.concat([a, b], ignore_index=True),
                                                   "nhom": [0] * len(a) + [1] * len(b)}), "y", "nhom")
    assert po["test"] == "Mann-Whitney"
    kc = stats.ttest_ind(b, a, equal_var=False).confidence_interval(0.95)
    assert po["md_crude_ci_95"] == (round(kc.low, 3), round(kc.high, 3))
    po = json.loads(json.dumps(po, default=float))  # bản thảo đọc số từ tệp JSON của G6
    van = "\n".join(G7._khoi_ket_cuc_chinh_g6(po))
    assert "theo Welch)" in van and G7._ci_g6(po["md_crude_ci_95"]) in van
    tho = [d.replace(G7.NHAN_DOI_CHIEU_G6, "").replace(" (G6; chiều", " (chiều").rstrip() for d in van.split("\n")]
    sach = "\n".join(BN._gon_so_sanh_tho(["**Kết cục phụ**", *tho], False))
    assert "Hiệu số trung vị thô" in sach and "ngược chiều" not in sach.lower()
    # một người mỗi nhóm hoặc không dao động ⇒ không có khoảng tin cậy, không bịa
    assert RSA.kc_hieu_trung_binh_welch(pd.Series([1.0]), pd.Series([1.0, 2.0])) is None
    assert RSA.kc_hieu_trung_binh_welch(pd.Series([1.0, 1.0]), pd.Series([1.0, 1.0])) is None


@pytest.mark.parametrize("ci, p, noi", [((-5.0, 1.0), 0.03, True), ((0.4, 6.0), 0.2, True), ((-5.0, 1.0), 0.4, False),
                                        ((0.4, 6.0), 0.01, False)])
def test_ktc_welch_va_p_mann_whitney_khac_phia_thi_noi_ro(ci, p, noi):
    dong = G7._ktc_va_p_khac_cach({"md_crude": 1.0, "md_crude_ci_95": ci, "p_value": p, "test": "Mann-Whitney"})
    assert bool(dong) is noi and (not noi or "Welch" in dong[0])


def test_o_bien_co_bat_loi_khong_nhan_ten_nguoi():
    """TREND mục 19 ở bản thảo giả lập từng in «ThS. …»: mẫu «tac gia» khớp chữ «tác giả tổng hợp từ sổ biến cố»."""
    import re

    import gia_lap_bien_the_kho as BTK
    import gia_lap_tron_vong as TV

    def dien(nhan: str) -> str:
        return next((v for m, v in TV.TRA_LOI_CHUNG if re.search(m, nhan)), "")

    ten = dien("ten tac gia")
    assert ten and dien("ten dong tac gia") == ten and dien("tac gia thu hai") == ten
    assert dien("bien co bat loi va tac dung ngoai y muon quan trong ghi nhan — tac gia tong hop tu so") != ten
    khai = BTK.kich_ban_kho()["thuan_tap_ban_thuc_nghiem"]["ho_so_tron_vong"]["tac_gia_G7"]["adverse_events_actual"]
    assert "nhóm chương trình" in khai and "nhóm chăm sóc thường quy" in khai  # TREND 19: theo từng điều kiện


def test_dien_giai_khong_viet_nnt_khi_engine_khong_tinh():
    import gia_lap_tron_vong as TV

    vong = TV.TronVong.__new__(TV.TronVong)
    vong.thiet_ke = "cohort"
    with pytest.raises(ValueError, match="NNT/NNH"):
        vong._muc_dien_giai({"muc_2": "cứ {nnh} người thì thêm một người"}, 2, {"nnh": "—"})
    assert vong._muc_dien_giai({"muc_2": "cứ {nnh} người"}, 2, {"nnh": 14}) == "cứ 14 người"


# ───────────────────────────── đơn vị đếm, Bảng 1, cỡ mẫu của loại không đếm người ─────────────────────────────
def _ghi_meta(d: Path, bien_the: str, g3_meta: dict | None = None, g3_cp: dict | None = None,
              ma: str = "cross_sectional") -> Path:
    g1 = {"design": ma, **({"bien_the_thiet_ke": {"ma": bien_the}} if bien_the else {})}
    for ten, nd in (("study_meta.json", {"design_code": ma, "gate_params": {"G1": g1, "G3": g3_meta or {}}}),
                    ("G3_checkpoint.json", g3_cp or {})):
        (d / ten).write_text(json.dumps(nd, ensure_ascii=False), encoding="utf-8", newline="\n")
    return d


@pytest.mark.parametrize("bien_the, g3, ma, dem, ke_hoach", [
    ("ecological", {"bien_the_co_mau": {"don_vi": "khu_vuc"}}, "cross_sectional", "khu vực", "khu vực"),
    ("mendelian_randomization", {}, "cross_sectional", "SNP", "người trong GWAS kết cục"),
    ("", {}, "cohort", "người", "người tham gia")])
def test_don_vi_dem_theo_loai_nghien_cuu(tmp_path, bien_the, g3, ma, dem, ke_hoach):
    _ghi_meta(tmp_path, bien_the, g3_cp=g3, ma=ma)
    assert G7.don_vi_dem_g7(tmp_path) == dem == BN._don_vi_bai(tmp_path)
    assert G7.don_vi_co_mau_g7(tmp_path, g3) == ke_hoach
    dong = G7._dong_co_mau_ke_hoach(287, ma, None, ke_hoach)
    assert dong == ("Cỡ mẫu kế hoạch (G3): N = 287.  " if ke_hoach == "người tham gia" else
                    f"Cỡ mẫu kế hoạch (G3): N = 287 {ke_hoach}.  ")


def test_ban_nop_doi_don_vi_dem_cua_bai_khu_vuc():
    van = ("**Tuyển chọn người tham gia:**  \nSố người được phân tích: 290   \n*Bảng 1. Đặc điểm nền người tham gia "
           "(N = 290)*\nGiá trị là số người (phần trăm) của mức nêu; phần trăm tính trên số người có dữ liệu.\n")
    sach = BN._chuan_thuat_ngu(van, "cross_sectional", "khu vực")
    assert "người" not in sach and "Số khu vực được phân tích: 290" in sach
    assert "Đặc điểm khu vực (N = 290)" in sach and "phần trăm tính trên số khu vực có dữ liệu" in sach
    assert BN._chuan_thuat_ngu(van, "cross_sectional", "người") == van


@pytest.mark.parametrize("nguon, dung", [
    ("Không áp dụng — số liệu gộp theo khu vực lấy từ hệ thống báo cáo", True),
    ("không áp dụng: một người bệnh, lịch hẹn định trước", True),
    ("Không áp dụng", False), ("Không áp dụng — [CẦN lý do của chủ nhiệm]", False), ("", False)])
def test_ly_do_khong_bu_that_lac(tmp_path, nguon, dung):
    _ghi_meta(tmp_path, "", {"dropout": 0, "dropout_source": nguon})
    assert G7.khong_bu_that_lac_g3(tmp_path) is dung


def test_ty_le_bu_in_dung_ty_le_g3_khai(tmp_path):
    _ghi_meta(tmp_path, "", {"dropout": 0.1})
    assert G7.ty_le_bu_g3(tmp_path) == 0.1
    assert G7.chu_bu_that_lac_g7(31, 35, 0.1) == "10%"          # làm tròn lên từng nhóm: tính ngược ra 11%
    assert G7.chu_bu_that_lac_g7(31, 35, None) == "11%"
    assert G7.chu_bu_that_lac_g7(1000, 1250, 0.1) == "20%"      # N không phải kết quả của 10% ⇒ không in 10%
    assert G7.chu_bu_that_lac_g7(1000, 1143, 0.125) == "12,5%"


def test_cau_n_phan_tich_khong_lap_n_ke_hoach():
    cau = "tính theo Brion 2013; NCP 7,85. N phân tích được 42.420 người (trước bù bỏ cuộc). Công thức khác"
    assert G7.gon_n_phan_tich_g7(cau, 42420) == "tính theo Brion 2013; NCP 7,85. Công thức khác"
    assert "Số người cần có dữ liệu để phân tích: 42.420." in G7.gon_n_phan_tich_g7(cau, 47134)


def test_ten_thiet_ke_giu_ten_rieng():
    assert G7.ha_chu_ten_thiet_ke_g7("Ngẫu nhiên Mendel hai mẫu") == "ngẫu nhiên Mendel hai mẫu"
    assert G7.ha_chu_ten_thiet_ke_g7("đồng thuận chuyên gia — kỹ thuật Delphi").endswith("kỹ thuật Delphi")
    assert G7.ha_chu_ten_thiet_ke_g7("Loạt thử nghiệm N-of-1") == "loạt thử nghiệm N-of-1"
    assert G7.ha_chu_ten_thiet_ke_g7("Cắt ngang Mô tả có phân tích") == "cắt ngang mô tả có phân tích"


def _ban_thao(**them) -> str:
    from test_its_gia_lap_20261204 import _kw_ban_thao  # noqa: PLC0415

    return G7.generate_manuscript(**_kw_ban_thao(**{"design_code": "cross_sectional", **them}))


def test_bao_cao_ca_khong_luc_khong_alpha_khong_bang_mot(tmp_path):
    _ghi_meta(tmp_path, "case_report")
    kq = {"da_dung": True, "nguon": "G6", "n_total_txt": "1", "s1": ["x"], "s2": ["Bảng nền rỗng"], "s3": ["y"],
          "s5": [], "tom_tat_g6": {}}
    cau = {k: G7._cau_bien_the_g7(tmp_path, k) for k in ("thay_bang1", "khong_kiem_dinh")}
    assert all(cau.values())
    ly_do = G7._ly_do_kcm_g7(tmp_path)
    assert "một người bệnh" in ly_do and "không đặt giả thuyết thống kê" in G7._cau_gia_thuyet_g7(tmp_path)
    m = _ban_thao(ket_qua_g6=kq, ly_do_khong_co_mau=ly_do, n_adjusted=1, n_total=1, **cau)
    assert "Không tính cỡ mẫu: báo cáo một người bệnh" in m and "Cỡ mẫu kế hoạch" not in m
    assert "Ngưỡng ý nghĩa thống kê" not in m and "Không kiểm định giả thuyết, không tính khoảng tin cậy" in m
    assert "phần Trình bày ca" in m and "Bảng nền rỗng" not in m and "Đặc điểm nền người tham gia" not in m
    # điểm mạnh không kể cỡ mẫu, viết theo lối nào cũng vậy; bài có tính cỡ mẫu thì vẫn kể (30/12/2026 câu này đổi chữ
    # khi không rõ ngày tính, nên phép thử chỉ tìm chữ cũ thôi bắt được lỗi)
    assert "*(2)* Cỡ mẫu" not in m and "*(2)* Cỡ mẫu" in _ban_thao(ket_qua_g6=kq)
    # cùng bản thảo, G6 có bảng đặc điểm thật ⇒ vẫn in bảng
    assert "Bảng nền rỗng" in _ban_thao(ket_qua_g6={**kq, "bien_bang1": ["tuoi"]}, **cau)
    assert "Ngưỡng ý nghĩa thống kê" in _ban_thao(ket_qua_g6=kq)


def test_bao_cao_ca_khong_bi_gan_chuan_du_lieu_thuong_quy():
    import skill_standards as SS  # noqa: PLC0415

    g1 = {"data_collection_method": "Trích từ hồ sơ bệnh án điện tử và kết quả xét nghiệm có sẵn"}
    ca = {**g1, "bien_the_thiet_ke": {"ma": "case_report"}}
    assert "RECORD" in SS.chuan_bao_cao_de_tai("cross_sectional", g1)["mo_rong"]
    assert "RECORD" not in SS.chuan_bao_cao_de_tai("cross_sectional", ca)["mo_rong"]
    # PI khai thì theo PI
    assert "RECORD" in SS.chuan_bao_cao_de_tai("cross_sectional", {**ca, "reporting_extensions": ["RECORD"]})["mo_rong"]


def test_bai_sinh_thai_goi_dung_ten_bien_trong_vif_va_khong_lot_ten_ham():
    import mo_hinh_sinh_thai as M  # noqa: PLC0415
    from test_bien_the_sinh_thai_20261217 import _mau_tham_chieu  # noqa: PLC0415

    ra = "\n".join(G7._khoi_sinh_thai_g6(M.phan_tich(_mau_tham_chieu(), "so_ca", "ky_vong", "pt", 10, ["hb"]), "s", ""))
    vif = next(x for x in ra.splitlines() if x.startswith("Hệ số phóng đại phương sai"))
    assert "`pt`" in vif and "`phoi_nhiem`" not in vif
    assert G7._phuong_phap_g6({"phuong_phap": "hồi quy nhị thức âm NB2 (= MASS::glm.nb) trên số ca (O)"}) == (
        "hồi quy nhị thức âm NB2 trên số ca (O)")


def test_ban_nop_bo_dong_may_cua_bang_mot():
    assert BN._DONG_MAY.search("*Bảng 1 có 4 biến — tự sinh từ từ điển dữ liệu G5*")
    assert not BN._DONG_MAY.search("Bảng 1 có 4 biến nền.")


# ═══════════════════════════════════ bài đồng thuận Delphi (24/12/2026, đọc trọn bài)
def test_bang_delphi_in_noi_dung_tieu_chi_khong_in_ma_cot():
    nhan = {f"m01_v{r}": {"nhan": f"Tiêu chí 1 (kháng trị, dùng đủ ba thuốc) — điểm vòng {r}, thang 1–9"}
            for r in (1, 2, 3)}
    nhan["m02_v1"] = {"nhan": "Đau ngực: điểm chấm ở vòng 1"}
    tom = {"dac_thu": {"muc": [{"ten": "m01", "cot": ["m01_v1", "m01_v2", "m01_v3"]}, {"ten": "m02", "cot": ["m02_v1"]},
                               {"ten": "m03", "cot": ["m03_v1"]}]}}
    ra = G7.nhan_muc_delphi_g7(tom, nhan)
    assert ra == {"m01": {"nhan": "Tiêu chí 1 (kháng trị, dùng đủ ba thuốc)"}, "m02": {"nhan": "Đau ngực"}}
    bang = G7.gan_ten_bien(["| 1 | `m01` | 25 |", "| 3 | `m03` | 25 |"], {**nhan, **ra})
    assert bang == ["| 1 | Tiêu chí 1 (kháng trị, dùng đủ ba thuốc) | 25 |", "| 3 | `m03` | 25 |"]
    # tên mục trùng tên một biến của từ điển, hoặc tóm tắt không phải Delphi ⇒ không đổi gì
    assert G7.nhan_muc_delphi_g7(tom, {**nhan, "m01": {"nhan": "Biến khác"}}) == {"m02": {"nhan": "Đau ngực"}}
    assert G7.nhan_muc_delphi_g7({"dac_thu": {"muc": 3}}, nhan) == {} == G7.nhan_muc_delphi_g7(None, nhan)


def test_co_mau_khong_tinh_theo_luc_khong_in_alpha_va_luc():
    a = G7.chi_tiet_co_mau_g7(36, "35,2%", "α = 0,05 (hai phía)", 0.8,
                              cong_thuc="Mời 36 chuyên gia — không tính theo lực")
    assert a == "N = 36 (bao gồm bù thất lạc 35,2%)"
    chinh_xac = "tính theo công thức độ chính xác (Rothman & Greenland 2018) thay cho lực mẫu — chuỗi ca"
    assert G7.chi_tiet_co_mau_g7(104, "11%", "α = 0,05 (hai phía)", 0.8, cong_thuc=chinh_xac) == (
        "N = 104 (bao gồm bù thất lạc 11%)")
    b = G7.chi_tiet_co_mau_g7(36, "35,2%", "α = 0,05 (hai phía)", 0.8, cong_thuc="so hai tỷ lệ")
    assert b.endswith("α = 0,05 (hai phía), lực mẫu (power) 80%")


def test_bai_delphi_goi_dung_don_vi_va_khong_dat_gia_thuyet(tmp_path):
    (tmp_path / "study_meta.json").write_text(json.dumps(
        {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": "consensus_delphi"}}}}), encoding="utf-8", newline="\n")
    assert G7.don_vi_dem_g7(tmp_path) == "chuyên gia" == G7.don_vi_co_mau_g7(tmp_path, {})
    assert "không đặt giả thuyết thống kê" in G7._cau_gia_thuyet_g7(tmp_path)
    assert "có chủ đích" in G7._cau_bien_the_g7(tmp_path, "khong_kiem_dinh")


@pytest.mark.parametrize("ma,khoa", [
    ("consensus_delphi", "phuong_phap_sap4"), ("pilot_feasibility", "phuong_phap_sap4"),
    ("pilot_feasibility", "quan_the"), ("quasi_experimental", "quan_the_chinh")])
def test_cau_phuong_phap_khong_bi_cat_cut_khi_doi_gach_dai(ma, khoa):
    """Bộ văn phong đổi « — » thành «. » khi vế sau dài — câu Phương pháp Delphi từng thành «với từng mục ở từng vòng.
    Số điểm, trung vị…»."""
    import bien_the_thiet_ke as BTTK
    import vn_prose_style as VPS

    bt = BTTK.BIEN_THE[ma]
    cau = bt.get(khoa) or bt["sap_g4"][khoa]
    ra = VPS.clean_generated_prose(cau)
    for cut in ("ở từng vòng.", "chỉ số khả thi.", "giữ chân.", "hai nhóm đồng thời.", "nhóm chứng."):
        assert cut not in ra, ra


# ═══════════════════════════════════ bài chuỗi ca và mục Tuyển chọn (24/12/2026)
def test_ty_le_cua_bien_nhi_phan_khong_nhan_ma_khong_in_muc_1():
    nhan = {"dat130": {"nhan": "Đạt đích huyết áp tâm thu < 130 mmHg", "ma": {}},
            "dat140": {"nhan": "Đạt kiểm soát huyết áp", "ma": {"1": "Có"}}, "nyha": {"nhan": "Phân độ NYHA", "ma": {}}}
    ra = G7.gan_ten_bien(["Tỷ lệ dat130 = 1: 34/104", "Tỷ lệ dat140 = 1: 50/104", "Tỷ lệ nyha = 2: 9/104"], nhan)
    assert ra == ["Tỷ lệ «Đạt đích huyết áp tâm thu < 130 mmHg»: 34/104", "Tỷ lệ «Đạt kiểm soát huyết áp: Có»: 50/104",
                  "Tỷ lệ «Phân độ NYHA: mức 2»: 9/104"]


@pytest.mark.parametrize("dong,giu", [
    (["Tham gia: 104 người. Đưa vào phân tích: 104 người.  ", "104 người được đưa vào phân tích.  ",
      "Số người được phân tích: 104   ", "Cỡ mẫu kế hoạch: 104.  "], (0, 3)),
    (["*Nhánh Ca:* Đưa vào phân tích: 193 người.  ", "*Nhánh Chứng:* Đưa vào phân tích: 384 người.  ",
      "577 người được đưa vào phân tích (193 người ở nhóm ca bệnh, 384 người ở nhóm chứng).  ",
      "Số người được phân tích: 577   "], (0, 1, 2)),
    (["Khu vực đưa vào phân tích: 290 khu vực.  ", "290 khu vực ở bước cuối (khu vực đưa vào phân tích).  ",
      "Số người được phân tích: 290   "], (0,)),
    # số khác nhau, hoặc không có sổ sàng lọc ⇒ giữ đủ
    (["Đưa vào phân tích: 120 người.  ", "Số người được phân tích: 118   "], (0, 1)),
    (["Số người được phân tích: 104   ", "Cỡ mẫu kế hoạch: 104.  "], (0, 1)),
])
def test_muc_tuyen_chon_khong_noi_mot_so_ba_lan(dong, giu):
    assert BN._gon_so_nguoi_phan_tich(dong) == [dong[i] for i in giu]


def test_cau_du_du_lieu_khong_con_chu_tieng_anh():
    for pham_vi in ("phân tích", "của phân tích chính"):
        assert BN._gon_so_nguoi_phan_tich([f"Đủ dữ liệu mọi biến {pham_vi} (complete case): 540/600 (90,0%)   "]) == [
            f"Đủ dữ liệu ở mọi biến {pham_vi}: 540/600 người (90,0%).  "]


# ───────────────────────────── làm tròn hai lần, dấu trừ, biến không ai thiếu ─────────────────────────────
def _tom_tat_g6(out: Path, **so) -> Path:
    (out / "G6_analysis_summary.json").write_text(json.dumps({"dac_thu": so}), encoding="utf-8", newline="\n")
    return out


@pytest.mark.parametrize("goc,van,ra", [
    ({"ty_le": 25 / 46}, "Tỷ lệ đáp ứng: 0,5435 so với ngưỡng", "0,543"),            # 0,54348 ⇒ xuống
    ({"ty_le": 0.54353}, "Tỷ lệ đáp ứng: 0,5435 so với ngưỡng", "0,544"),            # số gốc lớn hơn ⇒ lên
    ({"a": 0.54348, "b": 0.54353}, "Tỷ lệ đáp ứng: 0,5435 so với ngưỡng", "0,544"),  # hai số gốc trái nhau ⇒ như thường
    ({"khac": 0.9}, "Tỷ lệ đáp ứng: 0,5435 so với ngưỡng", "0,544"),                 # không có số gốc ⇒ như thường
    ({"hr": 1.06497, "ci": [-0.51, 2.0]}, "HR = 1,065 (KTC 95% 0,512–2,004)", "HR = 1,06 (KTC 95% 0,51–2,00)"),
])
def test_ban_nop_lam_tron_tu_so_goc_cua_g6(tmp_path, goc, van, ra):
    """Bản .md đã làm tròn một lần: 25/46 = 0,54348 ⇒ «0,5435» ⇒ «0,544», trong khi Bàn luận in 54,3%."""
    with BN._theo_so_goc(_tom_tat_g6(tmp_path, **goc)):
        assert ra in BN._tron_so(["## III. KẾT QUẢ", van])[1]
    assert BN._SO_GOC == []


def test_gia_tri_p_lam_tron_tu_so_goc(tmp_path):
    with BN._theo_so_goc(_tom_tat_g6(tmp_path, p=0.04648)):
        assert BN._p_ba_so("0,0465") == "0,046"
    assert BN._p_ba_so("0,0465") == "0,047"


def test_ban_sach_va_kiem_roi_so_dung_cung_so_goc(tmp_path):
    out = _tom_tat_g6(tmp_path, ty_le=25 / 46)
    (out / "study_meta.json").write_text("{}", encoding="utf-8", newline="\n")
    van = "## TIÊU ĐỀ\nBài thử\n\n## III. KẾT QUẢ\n\nTỷ lệ đáp ứng là 0,5435, hiệu -2,5 mmHg (từ -3,1 đến 10-12).  \n"
    sach, _ = BN.ban_sach(van, out, "THU")
    assert "0,543," in sach and "hiệu −2,5 mmHg (từ −3,1 đến 10-12)" in sach
    assert BN.so_mat(van, sach, out) == [] and BN.so_mat(van, sach) == ["0,5435"]


@pytest.mark.parametrize("d", ["![Hình 1. Lệch -2](bieu-bang/g6-mt1-3.png)", "[3] Bland JM. Lancet. 1986;1(8476):-310.",
                               "ICD-10, 96-106, S0140-6736(98)12-4, 2026-12-24"])
def test_gach_khong_phai_dau_tru_giu_nguyen(d):
    assert BN._dau_tru(d) == d


@pytest.mark.parametrize("vao,ra", [
    ("Dữ liệu thiếu theo từng biến phân tích (đếm trước khi loại): Đáp ứng thiếu ở 0 người · Giai đoạn thiếu ở 0 "
     "người; 0 người thiếu bị loại khỏi phân tích  ",
     "Dữ liệu thiếu: không người nào thiếu «Đáp ứng» hoặc «Giai đoạn».  "),
    ("Dữ liệu thiếu theo từng biến phân tích (đếm trước khi loại, G6): `a` thiếu ở 0 SNP",
     "Dữ liệu thiếu: không SNP nào thiếu «a».  "),
    ("Dữ liệu thiếu theo từng biến lập bản đồ: A thiếu ở 0 nguồn  ", "Dữ liệu thiếu: không nguồn nào thiếu «A».  "),
    ("Dữ liệu thiếu theo từng phép đo (đếm trước khi loại): A thiếu ở 3 người · B thiếu ở 0 người; 3 người bị loại",
     None),
    # 26/12/2026: mã bản ghi không phải số liệu; từ ba biến thì nói gộp (bài gộp mạng lưới từng kể đủ chín tên cột)
    ("Dữ liệu thiếu theo từng biến lập bản đồ: Khu vực thiếu ở 0 nguồn · Mã nguồn (tác giả–năm) thiếu ở 0 nguồn",
     "Dữ liệu thiếu: không nguồn nào thiếu «Khu vực».  "),
    ("Dữ liệu thiếu theo từng biến lập bản đồ: Mã nguồn thiếu ở 0 nguồn",
     "Dữ liệu thiếu: không nguồn nào thiếu «Mã nguồn».  "),
    ("Dữ liệu thiếu theo từng biến phân tích (đếm trước khi loại): A thiếu ở 0 thử nghiệm · B thiếu ở 0 thử nghiệm · "
     "C thiếu ở 0 thử nghiệm", "Dữ liệu thiếu: không thử nghiệm nào thiếu dữ liệu ở các biến của phân tích này.  ")])
def test_khong_ai_thieu_thi_noi_mot_cau(vao, ra):
    assert BN._khong_ai_thieu(vao) == (ra or vao)


def test_o_bang_khong_lap_chu_ktc_cua_tieu_de_cot():
    """26/12/2026 (bài gộp mạng lưới): cột «HR gộp (KTC 95%)» mà mỗi ô lại in «0,92 (KTC 95% 0,81–1,05)»."""
    van = BN._tron_so(["## III. KẾT QUẢ", "| So sánh | HR gộp (KTC 95%) | Ghi chú |", "|---|---|---|",
                       "| A so với B | 0,92 (KTC 95% 0,81–1,05) | HR 0,9 (KTC 95% 0,8–1,1) |"])
    assert van[3] == "| A so với B | 0,92 (0,81–1,05) | HR 0,9 (KTC 95% 0,8–1,1) |"


def test_ghi_chu_gop_mang_luoi_khong_noi_chuyen_bo_may():
    van = (ROOT / "tools" / "mo_hinh_gop_mang_luoi.py").read_text(encoding="utf-8")
    ghi_chu = van[van.index('"ghi_chu": ('):van.index('"nguon": list(NGUON)')]
    assert "bộ máy" not in ghi_chu and "do người thẩm định đánh " in ghi_chu


def test_ty_le_dap_ung_mot_nhanh_in_phan_tram():
    kq = {"thiet_ke": "hai_giai_doan_simon", "n": 46, "x": 25, "ty_le": 25 / 46, "p0": 0.3, "muc_ktc_chinh": 0.9,
          "uoc_luong_trung_vi": 0.53444, "ci_chinh": [0.41369, 0.65437], "ci_95_clopper_pearson": [0.39013, 0.69102],
          "p_thu_tu_giai_doan": 0.00047, "p_quy_uoc": 0.00049, "bac_bo_h0": True}
    van = G7.hien_so_g6("\n".join(G7._khoi_mot_nhanh_g6(kq, "G6", "")))
    assert "Tỷ lệ đáp ứng: 54,3% so với p0 = 30,0%; ước lượng không chệch trung vị 53,4%" in van
    assert "(mức tin cậy 90,0%): 41,4–65,4%" in van and "Clopper–Pearson 39,0–69,1%" in van


def test_chu_nhiem_an_dinh_la_nhom_nghien_cuu():
    assert BN._chuan_thuat_ngu("ngưỡng chủ nhiệm ấn định trước (giả định của chủ nhiệm đề tài)", "rct") == (
        "ngưỡng nhóm nghiên cứu ấn định trước (giả định của nhóm nghiên cứu)")
    assert BN._chuan_thuat_ngu("chỉ chủ nhiệm giữ bảng nối mã", "rct") == "chỉ chủ nhiệm giữ bảng nối mã"
