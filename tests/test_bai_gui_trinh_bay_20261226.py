"""Lỗi tìm được khi đọc bản gửi đi của 59 bài thử như phản biện (26/12/2026): dòng phương pháp của Tóm tắt đứng sau Kết
quả, tài trợ chen giữa phương pháp; mục Kết cục chính và tên bảng chính không nói là kết cục nào; bài bắt chéo trỏ tới
«Bảng 2b» không có, kể số người ba lần, gọi một trình tự bằng hai tên; thử nghiệm viết «giá trị không có liên quan»; một
bảng nhiều kiểu số lẻ; bài ca–thuần tập không nêu chênh lệch tuyệt đối và không nói tỷ suất tính theo tháng hay năm; câu
mẫu dẫn hướng dẫn bị bộ giả lập đổi năm."""
from __future__ import annotations

import ast
import inspect
import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GOC / "tools"), str(GOC / "tests")]

import ban_nop_g7 as BN  # noqa: E402
import bang_hinh_ban_nop as BH  # noqa: E402
import bien_the_thiet_ke as BT  # noqa: E402
import gia_lap_dinh_ky as KB  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import mo_hinh_ca_thuan_tap as MCT  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import the_le_tap_chi as TL  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402


# ──────────────────────── Tóm tắt: phương pháp, số người, kết quả, kết luận, khai báo ────────────────────────
def test_tom_tat_xep_phuong_phap_truoc_ket_qua_va_tai_tro_canh_dang_ky():
    from test_its_gia_lap_20261204 import _kw_ban_thao  # noqa: PLC0415

    khoi = ["**Risk of bias:** RoB 2.  ", "", "**Included studies:** 15 thử nghiệm.  ", "",
            "**Cấu phần định tính:** hai chủ đề.  ", "", "**Limitations:** ít thử nghiệm.  ", ""]
    van = G7.generate_manuscript(**_kw_ban_thao(
        khoi_chuan={"tom_tat": khoi},
        tom_tat_tong_quan=["**Information sources:** PubMed.  ", "", "**Funding:** không.  ", ""]))
    tt = van.split("## TÓM TẮT", 1)[1].split("\n---\n", 1)[0]
    nhan = re.findall(r"^\*\*([^*\n]+?):\*\*", tt, re.M)
    can = ["Information sources", "Risk of bias", "Included studies", "Results", "Cấu phần định tính", "Limitations",
           "Conclusions", "Funding", "Registration"]
    assert [n for n in nhan if n in can] == can
    assert "\n\n\n" not in tt  # dời dòng không để lại dòng trống kép


@pytest.mark.parametrize("nhan, phan", [("Nghiên cứu được đưa vào", "ket_qua"), ("Số người được phân tích", "ket_qua"),
                                        ("Số người được phân bổ và được phân tích", "ket_qua"),
                                        ("Nguồn dữ liệu", "phuong_phap"), ("Tài trợ", "ket_luan")])
def test_tom_tat_bon_phan_xep_so_nguoi_vao_ket_qua_du_dong_dung_truoc(nhan, phan):
    tt = f"**Mục tiêu:** So sánh A với B.\n\n**{nhan}:** 85 người.\n\n**Kết quả:** Hiệu 4 mmHg.\n\n**Kết luận:** Xong."
    assert {m.phan for m in TL.tach_manh(tt) if m.nhan == nhan} == {phan}


@pytest.mark.parametrize("sau, nhan", [
    ("", "**Số người được phân bổ:**"),
    ("; 74 người được phân tích (37 người ở trình tự tối trước, 37 người ở trình tự sáng trước)",
     "**Số người được phân bổ và được phân tích:**")])
def test_nhan_khong_hua_so_phan_tich_da_bo(sau, nhan):
    ten = "Số người được phân bổ và được phân tích"
    ds = TL.tach_manh(f"**Mục tiêu:** A.\n\n**{ten}:** 85 người được phân bổ ngẫu nhiên{sau}.\n\n**Kết quả:** B.")
    assert nhan in TL.ghep([m for m in ds if m.nhan == ten], "nhan_cu")


# ───────────────────────────── kết cục chính và bảng chính nói rõ là kết cục nào ─────────────────────────────
_NHAN = {"ha_dat": {"nhan": "KẾT CỤC CHÍNH — kiểm soát huyết áp tháng 6 (< 140/90 mmHg)"},
         "nsaid": {"nhan": "Dùng NSAID trong 30 ngày"}, "xhth": {"nhan": "Nhóm (xuất huyết tiêu hoá trên)"},
         "cua_so": {"nhan": "Cửa sổ thời gian (ca hay chứng)"}}
_DEM = "Nhóm chăm sóc thường quy: 57/118 (48,3%); nhóm tin nhắn SMS: 67/100 (67,0%).  "


def _tt(outcome="ha_dat", group="nhom", **po) -> dict:
    return {"primary_outcome": {"loai": "binary", **po}, "dac_ta_phan_tich": {"outcome": outcome, "group": group}}


@pytest.mark.parametrize("cau", [_DEM, "Nhóm sáng trước: n = 37, trung bình 3,35 (SD 5,21).  ",
                                 "Cửa sổ ca: 12/40 (30%).  "])
def test_cau_dem_theo_nhom_neu_ten_ket_cuc(cau):
    ra = G7.neu_ten_ket_cuc_g7(["RR = 1,39.  ", cau, _DEM], _tt(), _NHAN)
    assert ra[0] == "RR = 1,39.  " and ra[2] == _DEM  # chỉ câu đếm đầu tiên của mục
    assert ra[1] == f"Kiểm soát huyết áp tháng 6 (< 140/90 mmHg) — {cau[0].lower()}{cau[1:]}"


def test_benh_chung_neu_ten_phoi_nhiem_thay_chu_co_phoi_nhiem():
    cau = "Nhóm ca bệnh: 52/212 (24,5%) có phơi nhiễm; nhóm chứng: 66/424 (15,6%) có phơi nhiễm.  "
    tt = _tt(outcome="xhth", group="nsaid", phoi_nhiem_theo_benh=True)
    assert G7.neu_ten_ket_cuc_g7([cau], tt, _NHAN) == [
        "Dùng NSAID trong 30 ngày — nhóm ca bệnh: 52/212 (24,5%); nhóm chứng: 66/424 (15,6%).  "]
    muc = "Nhóm ca bệnh: 52/212 (24,5%) có phơi nhiễm ở mức cao.  "  # phơi nhiễm nhiều mức: chữ này là tên mức
    assert "có phơi nhiễm ở mức cao" in G7.neu_ten_ket_cuc_g7([muc], tt, _NHAN)[0]


@pytest.mark.parametrize("dong, tt, nhan", [
    ([_DEM], _tt(), {}), ([_DEM], None, _NHAN), ([_DEM], {"x": 1}, _NHAN),
    (["Nhóm được so sánh: theo ý định điều trị.  "], _tt(), _NHAN), (None, _tt(), _NHAN)])
def test_khong_co_nhan_hay_khong_phai_cau_dem_thi_giu_nguyen(dong, tt, nhan):
    assert G7.neu_ten_ket_cuc_g7(dong, tt, nhan) == list(dong or [])


def test_ham_main_neu_ten_ket_cuc_cua_muc_ket_cuc_chinh():
    gan = [n for n in ast.walk(ast.parse(inspect.getsource(G7.main))) if isinstance(n, ast.Assign)
           and ast.unparse(n.targets[0]) == "ket_qua_g6['s3']"]
    goi = [ast.unparse(c) for n in gan for c in ast.walk(n) if isinstance(c, ast.Call)
           and getattr(c.func, "id", "") == "neu_ten_ket_cuc_g7"]
    assert goi == ["neu_ten_ket_cuc_g7(ket_qua_g6['s3'], ket_qua_g6.get('tom_tat_g6'), nhan_bien_g7(out_dir, study))"]


@pytest.mark.parametrize("dac_ta, ten", [
    ({"outcome": "ha_dat"}, "kiểm soát huyết áp tháng 6 (< 140/90 mmHg)"),
    ({"outcome": "xhth"}, "xuất huyết tiêu hoá trên"),  # bệnh–chứng: bệnh của nhóm ca, không phải «Nhóm (…)»
    ({"event": "nsaid", "outcome": "ha_dat"}, "dùng NSAID trong 30 ngày"),  # sống còn: cột biến cố
    ({"outcome": "cua_so"}, ""), ({"outcome": "khac"}, ""), ({}, "")])
def test_ten_ket_cuc_cua_bang_chinh(tmp_path, monkeypatch, dac_ta, ten):
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda d, s: _NHAN)
    assert BN._ten_ket_cuc_chinh({"dac_ta_phan_tich": dac_ta}, tmp_path, "X") == ten
    assert BN._ten_ket_cuc_chinh(None, tmp_path, "X") == ""


_BANG = "| Biến | RR |\n|---|---|\n| Tuổi | 1,01 |"
_HAI_BANG = ("## III. KẾT QUẢ\n\nXem Bảng 2 và Bảng 3.\n\n*Bảng 2. Phân tích chính: hồi quy Poisson, n = 218*  \n\n"
             f"{_BANG}\n\n*Bảng 3. Phân nhóm nữ: hồi quy Poisson*  \n\n{_BANG}\n")


def test_ten_bang_chinh_kem_ket_cuc_bang_khac_thi_khong():
    van = BH.hoan_thien(_HAI_BANG, "kiểm soát huyết áp tháng 6")
    assert "*Bảng 2. Phân tích chính: hồi quy Poisson, n = 218; kết cục: kiểm soát huyết áp tháng 6*" in van
    assert van.count("kết cục:") == 1 and "kết cục:" not in BH.hoan_thien(_HAI_BANG)


def test_ban_sach_dua_ten_ket_cuc_vao_bang_chinh(tmp_path, monkeypatch):
    monkeypatch.setattr(BN, "_ten_ket_cuc_chinh", lambda tom, d, s: f"kết cục của {s}")
    sach = BN.ban_sach("# Tên bài\n\n" + _HAI_BANG, tmp_path, "X", the_le=False)[0]
    assert "n = 218; kết cục: kết cục của X*" in sach


# ───────────────────────────── câu trỏ tới bảng không có ─────────────────────────────
@pytest.mark.parametrize("nhac, loi", [("Bảng 2b", "Bảng 2b"), ("Bảng 7", "Bảng 7"), ("Hình S1a", "Hình S1a"),
                                       ("Bảng 3", "")])
def test_tu_kiem_bao_cau_nhac_bang_khong_co(nhac, loi):
    van = _HAI_BANG.replace("Xem Bảng 2 và Bảng 3.", f"Xem Bảng 2 và Bảng 3; kết cục chính theo giai đoạn ở {nhac}.")
    bao = [x for x in BH.loi_bang_hinh(van) if x.startswith("câu nhắc tới bảng, hình không có trong bài")]
    assert bao == ([f"câu nhắc tới bảng, hình không có trong bài: {loi}"] if loi else [])


# ───────────────────────────── bài bắt chéo ─────────────────────────────
def _khoi_bat_cheo(tmp_path, monkeypatch, nhan=True) -> dict:
    from test_k18_bien_the_20261205 import _so_bien_the  # noqa: PLC0415

    d = _so_bien_the(tmp_path, "crossover")
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    BT.khoi(meta)["trinh_tu"] = "Hai trình tự: tối → sáng và sáng → tối, tỷ lệ 1:1"
    tt = {"dac_ta_phan_tich": {"group": "trinh_tu"}, "table1": {"n_per_group": {"0": 37, "1": 37}},
          "multivariate": {"n": 74, "results": [{"variable": "trinh_tu", "beta": -4.26, "CI_95": [-6.99, -1.52]}]},
          "bat_cheo_theo_giai_doan": {"trinh_tu": {"0": {"n": 37}, "1": {"n": 37}}}}
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda _d: {"hop_le": True, "tom_tat": tt})
    chon = "1, Tối trước (tối → sáng) | 0, Sáng trước (sáng → tối)" if nhan else ""
    return G7._khoi_bat_cheo_g7(d, "X", meta, {"blinding": "người đo không biết"},
                                [{"variable": "trinh_tu", "label": "Trình tự được phân bổ", "choices": chon}])


def test_bai_bat_cheo_khong_tro_bang_khong_co_va_moi_trinh_tu_mot_ten(tmp_path, monkeypatch):
    ra = _khoi_bat_cheo(tmp_path, monkeypatch)
    kq, pp = "\n".join(ra["ket_qua"]), "\n".join(ra["phuong_phap_3"])
    assert "Bảng 2b" not in kq and "trước giai đoạn 1.  " in kq
    assert "37 người ở trình tự sáng trước (sáng → tối), 37 người ở trình tự tối trước (tối → sáng)" in kq
    assert "trình tự can thiệp trước là tối trước (tối → sáng), trình tự chứng trước là sáng trước (sáng → tối)" in pp


def test_bai_bat_cheo_khong_co_nhan_thi_giu_ma_va_khong_noi_hai_ten(tmp_path, monkeypatch):
    ra = _khoi_bat_cheo(tmp_path, monkeypatch, nhan=False)
    pp = "\n".join(ra["phuong_phap_3"])
    assert "trình tự `0`" in "\n".join(ra["ket_qua"])
    assert "sáng → tối, tỷ lệ 1:1" in pp and "trình tự can thiệp trước là" not in pp


_TUNG = "*Trình tự {t} trước:* Được phân bổ trình tự {t} trước: {n} người. Đưa vào phân tích: 37 người.  \n"
_LUONG = ("Số người theo từng trình tự và giai đoạn: trình tự can thiệp trước — 42 người được phân bổ.  \n"
          "Số người không nhận can thiệp, mất theo dõi hoặc ngừng theo từng trình tự và giai đoạn, kèm lý do: Trình tự "
          "can thiệp trước — giai đoạn 1: 1 người.  \n")


def _bai_luong(luong: str = _LUONG) -> str:
    return ("**Tuyển chọn:**  \nPhân bổ ngẫu nhiên: 85 người.  \n" + _TUNG.format(t="can thiệp", n=42)
            + _TUNG.format(t="chứng", n=43) + "74 người được phân tích.  \n\n**Thử nghiệm bắt chéo:**  \n" + luong
            + "Đặc điểm nền ở Bảng 1.  \n")


def test_so_nguoi_theo_trinh_tu_chi_ke_mot_lan():
    van = G7._bo_dong_bat_cheo_lap_g7(_bai_luong())
    assert "Được phân bổ trình tự" not in van and van.count("theo từng trình tự và giai đoạn") == 2
    # đứng đúng chỗ của hai đoạn liệt kê, trước câu số người phân tích
    vi = [van.index(x) for x in ("85 người.", "Số người theo từng", "Số người không nhận", "74 người")]
    assert vi == sorted(vi)
    assert van.endswith("**Thử nghiệm bắt chéo:**  \nĐặc điểm nền ở Bảng 1.  \n")


@pytest.mark.parametrize("luong", ["Số người theo từng trình tự và giai đoạn: [CẦN số 85 người]  \n",
                                   _LUONG.replace("1 người.", "[CẦN BỔ SUNG] 1 người."),
                                   _LUONG.split("\n")[0] + "\n"])  # thiếu câu lý do mất theo dõi
def test_so_sang_loc_chua_du_thi_giu_doan_liet_ke(luong):
    assert G7._bo_dong_bat_cheo_lap_g7(_bai_luong(luong)) == _bai_luong(luong)


# ───────────────────────────── tên gọi giá trị trung tính ─────────────────────────────
@pytest.mark.parametrize("tk, chu", [("rct", "giá trị không khác biệt"), ("cohort", "giá trị không có liên quan"),
                                     ("case_control", "giá trị không có liên quan")])
def test_thu_nghiem_noi_khong_khac_biet_quan_sat_noi_khong_lien_quan(tmp_path, monkeypatch, tk, chu):
    monkeypatch.setattr(G7.GC, "resolve_design_code", lambda d: (tk, "x"))
    chinh = {"thuoc_do": "MD", "uoc_luong": -4.3, "ci_95": [-7.0, -1.5]}
    khac = {"id": "x", "mo_ta": "Độ nhạy: gán xấu nhất — lý do", "chinh": chinh,
            "do_nhay": {"thuoc_do": "MD", "uoc_luong": -1.0, "ci_95": [-3.0, 1.0]}}
    monkeypatch.setattr(G7, "_doi_chieu_do_nhay_g7", lambda d, s: {"tong": 3, "khac": []})
    assert G7.cau_doi_chieu_do_nhay_g7(tmp_path, "X", {})[0].endswith(f"cùng phía với phân tích chính so với {chu}.  ")
    monkeypatch.setattr(G7, "_doi_chieu_do_nhay_g7", lambda d, s: {"tong": 3, "khac": [khac]})
    assert f"chứa {chu}" in G7.cau_doi_chieu_do_nhay_g7(tmp_path, "X", {})[0]
    assert f"chứa {chu}, khác với phân tích chính" in G7.han_che_do_nhay_g7(tmp_path, "X")[0]
    khac["do_nhay"] = {"thuoc_do": "MD", "uoc_luong": 4.0, "ci_95": [1.0, 7.0]}
    assert f"khác phía với phân tích chính so với {chu}" in G7.han_che_do_nhay_g7(tmp_path, "X")[0]


# ───────────────────────────── một bảng, một kiểu số lẻ ─────────────────────────────
def test_cac_o_trung_binh_cua_mot_hang_cung_so_chu_so_le():
    ra = BN._tron_so(["## III. KẾT QUẢ", "", "| Trình tự | Giai đoạn 1 | Giai đoạn 2 |", "|---|---|---|",
                      "| Sáng trước | n = 37; 87,811 (SD 10,125) | n = 37; 81,135 (SD 9,362) |"])
    assert "n = 37; 87,8 (SD 10,1) | n = 37; 81,1 (SD 9,4)" in "\n".join(ra)


def test_bang_mot_trung_binh_moi_nguoi_cung_so_chu_so_le():
    ra = "\n".join(BN._tron_so([
        "## III. KẾT QUẢ", "", "| Người | Số chu kỳ | Trung bình | KTC 95% | Kết luận |", "|---|---|---|---|---|",
        "| R0003 | 3 | 12,3333 | −5,7456 đến 30,4123 | chứa 0 |",
        "| R0008 | 3 | 3,0000 | −1,9012 đến 7,9012 | chứa 0 |"]))
    so = re.findall(r"\| (−?[\d,]+) \| (−?[\d,]+) đến (−?[\d,]+) \|", ra)
    # 27/12/2026: hiệu số giữ hai chữ số lẻ tới 100, nên cả hai người cùng hai chữ số (trước đó cùng một)
    assert len(so) == 2 and {len(x.split(",")[1]) for r in so for x in r} == {2}, ra
    # một người có hiệu từ 100 trở lên (một chữ số lẻ) thì người còn lại theo cùng số chữ số
    ra = "\n".join(BN._tron_so([
        "## III. KẾT QUẢ", "", "| Người | Số chu kỳ | Trung bình | KTC 95% | Kết luận |", "|---|---|---|---|---|",
        "| R0003 | 3 | 112,3333 | −15,7456 đến 240,4123 | chứa 0 |",
        "| R0008 | 3 | 3,0000 | −1,9012 đến 7,9012 | chứa 0 |"]))
    assert "| 112,3 | −15,7 đến 240,4 |" in ra and "| 3,0 | −1,9 đến 7,9 |" in ra, ra


def test_bang_nhieu_bien_van_lam_tron_theo_tung_hang():
    ra = "\n".join(BN._tron_so([
        "## III. KẾT QUẢ", "", "| Biến | β | KTC 95% | p |", "|---|---|---|---|",
        "| Tiểu cầu | 112,3333 | −15,7456 đến 240,4123 | 0,2 |", "| Giới | 3,0000 | −1,9012 đến 7,9012 | 0,3 |"]))
    assert "| 112,3 | −15,7 đến 240,4 |" in ra and "| 3,00 | −1,90 đến 7,90 |" in ra


# ───────────────────────────── ca–thuần tập: chênh lệch tuyệt đối và đơn vị ─────────────────────────────
_TS = {"0": {"ca": 705, "nguoi_thoi_gian_uoc": 342582.6, "ty_suat": 2.058},
       "1": {"ca": 377, "nguoi_thoi_gian_uoc": 131054.9, "ty_suat": 2.877},
       "tong": {"ca": 1082, "nguoi_thoi_gian_uoc": 473637.5, "ty_suat": 2.284}}
_KQ_CTT = {"n": 1785, "cot": {"thoi_gian": "thang_td", "nhom": "ppi"}, "ty_suat": _TS, "he_so_ty_suat": 1000.0,
           "chenh_ty_suat": 0.819}


def _sach_ctt(kq: dict, vai: str = "") -> str:
    khoi = G7.hien_so_g6("\n".join(G7._khoi_ca_thuan_tap_g6(kq, "x", vai)))
    nhan = {"thang_td": {"nhan": "Thời gian theo dõi (tháng)"}}
    return "\n".join(BN._tron_so(["## III. KẾT QUẢ", *(BN._doi_khoi_ten_may(d, nhan, {}) for d in khoi.split("\n"))]))


def test_ca_thuan_tap_neu_chenh_lech_ty_suat_theo_nguoi_thang():
    van = _sach_ctt(_KQ_CTT)
    assert re.search(r"Chênh lệch tỷ suất biến cố giữa hai nhóm \(nhóm 1 trừ nhóm 0\), chưa hiệu chỉnh: 0,819? ca mỗi "
                     r"1000 người–tháng", van), van
    assert "mỗi 1000 người–tháng):*" in van and "| Người–tháng ước tính |" in van and "đơn vị người" not in van
    # phân tích phụ không lặp câu này; bản G6 cũ chưa có số thì không có câu
    assert "Chênh lệch tỷ suất" not in _sach_ctt(_KQ_CTT, " (phân tích phụ)")
    assert "Chênh lệch tỷ suất" not in _sach_ctt({k: v for k, v in _KQ_CTT.items() if k != "chenh_ty_suat"})


def test_g6_tinh_chenh_lech_ty_suat():
    hang = [{"t": 1 + (i * 7) % 36, "e": int(i % 3 == 0), "s": int(i % 3 != 0 or i % 2 == 0), "g": int(i % 4 < 2)}
            for i in range(60)]  # ngoài tiểu thuần tập chỉ có ca
    kq = MCT.phan_tich(hang, "t", "e", "s", "g", 600)
    ts = kq["ty_suat"]
    assert kq["chenh_ty_suat"] == pytest.approx(ts["1"]["ty_suat"] - ts["0"]["ty_suat"]) and kq["chenh_ty_suat"] != 0


@pytest.mark.parametrize("cau, dat", [
    ("Chênh lệch tỷ suất biến cố giữa hai nhóm, chưa hiệu chỉnh: 0,82 ca mỗi 1000 người–tháng.", True),
    ("Chênh lệch tỷ suất biến cố giữa hai nhóm không được tính.", False), ("", False)])
def test_strobe_16c_nhan_chenh_lech_ty_suat_kem_so(cau, dat):
    md = ("## III. KẾT QUẢ\n\n**Kết cục chính:**  \nHR hiệu chỉnh 1,39 (KTC 95% 1,12–1,71).  \n" + cau
          + "\n\n## IV. BÀN LUẬN\n\nKết quả chính.\n")
    r = next(r for r in TB.doi_chieu_ban_thao(md, "cohort")["ket_qua"] if (r.chuan, r.ma) == ("STROBE 2007", "16c"))
    assert (r.trang_thai == "dat") is dat, r


@pytest.mark.parametrize("cau, dat", [
    ("Kết quả chi tiết của từng phân tích trình bày ở phần Kết quả bổ sung (Bảng S1 đến Bảng S6).", True),
    ("Kết quả chi tiết của từng phân tích trình bày ở phần sau.", False)])
def test_grras_15_nhan_phan_ket_qua_bo_sung(cau, dat):
    assert bool(re.search(TB.TC._cung_cau(TB.KET_QUA_CHI_TIET, TB.NOI_BO_SUNG, 120), cau, re.IGNORECASE)) is dat


# ───────────────────────────── câu mẫu dẫn hướng dẫn không bị bộ giả lập đổi năm ─────────────────────────────
def _chuoi(x) -> list:
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [c for v in x.values() for c in _chuoi(v)]
    return [c for v in x for c in _chuoi(v)] if isinstance(x, (list, tuple)) else []


def test_cau_dan_tai_lieu_khong_mang_nam_bi_doi_lich():
    """Bộ giả lập lùi mọi năm từ 2027 về quá khứ; câu «… Hoa Kỳ 2027 (PMID 43183014)» từng ra «2026» cạnh bản 2027."""
    lech = []
    for ten, kb in KB.KICH_BAN.items():
        moi, _ky = GL.lich_da_dien_ra(kb, date(2026, 12, 26))
        truoc = [c for c in _chuoi(kb) if re.search(r"\bPMID:? ?\d", c)]
        sau = set(_chuoi(moi))
        lech += [(ten, c[:90]) for c in truoc if c not in sau]
    assert not lech, lech[:5]
