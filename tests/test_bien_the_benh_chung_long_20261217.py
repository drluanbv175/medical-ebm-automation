"""Biến thể BỆNH–CHỨNG LỒNG TRONG THUẦN TẬP — nested_case_control (17/12/2026, phạm vi mọi loại nghiên cứu, loại 7/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «bệnh–chứng lồng trong thuần tập» (STROBE 2007) là loại chưa có
đường trong chuỗi G0–G10, mã chuỗi dự kiến bệnh–chứng. Ca là mọi biến cố mới phát sinh trong một thuần tập nguồn; với
mỗi ca, chứng lấy ngẫu nhiên trong TẬP NGUY CƠ tại ngày chỉ điểm — người còn theo dõi, chưa có biến cố, kể cả người
về sau thành ca (Ernster 1994, PMID 7845919; Lubin & Gail 1984, PMID 6375751: loại ca tương lai khỏi chứng làm lệch
ước lượng). Mỗi ca cùng các chứng là một bộ ghép ⇒ biến thể chạy NGUYÊN bộ máy bệnh–chứng ghép cặp cá thể của mã chuỗi
(cỡ mẫu Dupont 1988, hồi quy logistic có điều kiện theo mã bộ ghép), báo cáo theo STROBE 2007 của mã chuỗi. Mỗi test
khoá một hành vi:

  · mục sổ: mã chuỗi bệnh–chứng, KHÔNG kế thừa bộ máy biến thể khác, cỡ mẫu theo mã chuỗi, 6 mục, nguồn phương pháp
    đã tra; bí danh; KHÔNG vào tập ICMJE;
  · K17/K18 giữ STROBE 2007 (không có chuẩn thay), bảng kiểm chính G7 là STROBE;
  · mục in ĐÚNG phần STROBE chấm — xác định ca, chọn chứng theo tập nguy cơ, tiêu chí ghép ở 4.x.1 (6a/6b), đo phơi
    nhiễm ở mục phơi nhiễm; dòng in ra đủ yếu tố STROBE 6a, 6b, 12d;
  · kịch bản: chứng theo tập nguy cơ (giữ người về sau thành ca), phơi nhiễm từ đơn thuốc ghi TRƯỚC biến cố — không
    còn phỏng vấn hồi tưởng ở G1, ma trận biến, G10; OR diễn giải là tỷ số nguy cơ tức thời của thuần tập nguồn, không
    dựa giả định bệnh hiếm;
  · kịch bản gốc bệnh–chứng ghép cặp không bị đổi; sổ phạm vi đo loại này trọn vòng.
"""
from __future__ import annotations

import inspect
import json
import re
import sys
import types
import unicodedata
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SD  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402

NC = "nested_case_control"
_KB = BTK.kich_ban_kho()
KB_NC, KB_GC = _KB["benh_chung_long_thuan_tap"], _KB["benh_chung_ghep_cap"]
RIENG = ["thuan_tap_nguon", "dinh_nghia_ca_ngay_chi_diem", "lay_mau_tap_nguy_co", "tieu_chi_ghep_so_chung",
         "phoi_nhiem_truoc_ngay_chi_diem", "phan_tich_tap_nguy_co"]


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


def _n_gia(kb: dict) -> types.SimpleNamespace:
    return types.SimpleNamespace(meta=_meta(kb), thiet_ke="case_control", g3cp={}, sap_text="",
                                 g1={"objectives": ["Ước lượng liên quan"]}, s=lambda *_a: None,
                                 td=types.SimpleNamespace(thay=lambda x: x, so=lambda _p: 21, thu_tu=[]))


# ═══════════════════════════════════ sổ biến thể
def test_benh_chung_long_dung_bo_may_ma_chuoi_va_sau_muc():
    nc = BT.BIEN_THE[NC]
    assert nc["ma_chuoi"] == ("case_control",) and "bo_may" not in nc
    assert nc["co_mau"] == "chuoi" and nc["nguon_co_mau"] == ()
    assert [k for k, _ in nc["muc"]] == RIENG
    assert nc["chuan_bao_cao"] == () and all(f" {m}" in nc["ghi_chu_chuan"] for m in ("6a", "6b", "12d"))
    assert "Nested case–control" in nc["nhan_thiet_ke"]
    assert {c[2] for c in nc["nguon_phuong_phap"]} == {"7845919", "6375751", "14564310"}
    assert len(nc["danh_gia_sai_lech"]) == 1 and nc["danh_gia_sai_lech"][0].startswith("ROBINS-E (PMID 38555664)")
    assert BT._kiem_bo_tinh(NC, {}) == []  # cỡ mẫu theo mã chuỗi (Dupont 1988 khi ghép cặp cá thể)


@pytest.mark.parametrize("pin", ["nested_case_control", "nested case-control", "bệnh–chứng lồng", "benh_chung_long",
                                 "ncc"])
def test_bi_danh_benh_chung_long(pin):
    assert BT.goi_y_tu_pin(pin) == (NC, "case_control")


def test_benh_chung_long_khong_vao_tap_icmje():
    """Quan sát: người nghiên cứu không phân bổ phơi nhiễm ⇒ không phải thử nghiệm lâm sàng theo ICMJE."""
    assert NC not in BT.BIEN_THE_CAN_KHAI_ICMJE and NC not in BT.BIEN_THE_THU_NGHIEM_ICMJE


def test_khoi_kich_ban_dat_va_thieu_muc_thi_bao():
    assert BT.kiem(_meta(KB_NC)) == []
    k = dict(KB_NC["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("lay_mau_tap_nguy_co", "phoi_nhiem_truoc_ngay_chi_diem"):
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


def test_k17_k18_giu_strobe_bang_kiem_chinh_g7_la_strobe():
    assert "STROBE 2007" in [c for c, _ in K.chuan_ap_dung("case_control", "", NC)]
    assert "STROBE 2007" in [c for c, _ in TBT.chuan_ap_dung_ban_thao("case_control", "", bien_the=NC)]
    assert G7.CHUAN_K18_BANG_KIEM["case_control"] == "STROBE 2007"
    assert G7.chuan_bai_bao_bien_the_g7("case_control", NC) == ""
    assert NC not in K._THAY_BOI_BIEN_THE


# ═══════════════════════════════════ đặt mục đúng phần đề cương
def test_nhom_dat_cho_dung_phan_strobe_cham():
    nc = BT.BIEN_THE[NC]
    assert nc["muc_tieu_chuan_chon"] == ("dinh_nghia_ca_ngay_chi_diem", "lay_mau_tap_nguy_co",
                                         "tieu_chi_ghep_so_chung")
    assert nc["muc_tai_phoi_nhiem"] == ("phoi_nhiem_truoc_ngay_chi_diem",)
    khoi41 = "\n".join(SD.khoi_bien_the_thiet_ke(_n_gia(KB_NC)))
    for nhan in ("Thuần tập nguồn sinh ra ca và chứng", "Phân tích theo tập nguy cơ"):
        assert nhan in khoi41, nhan
    for nhan in ("Xác định ca trong thuần tập", "Chọn chứng theo tập nguy cơ", "Tiêu chí ghép và số chứng",
                 "Đo phơi nhiễm trước ngày chỉ điểm"):
        assert nhan not in khoi41, nhan


def _yeu_to_dat(ma: str, van: str) -> set:
    m = next(x for x in K.danh_sach_muc("STROBE 2007", "case_control") if x.ma == ma)
    return {y.ten for y in m.yeu_to if re.search(y.mau, van, re.IGNORECASE)}


def test_dong_in_ra_du_yeu_to_strobe_6a_6b_va_12d():
    """Dòng 4.x.1 (nhãn: giá trị) nêu cách xác định ca, cách chọn chứng, tiêu chí ghép và số chứng mỗi ca (STROBE
    6a/6b); mục phân tích nêu phân tích có điều kiện (12d)."""
    n = _n_gia(KB_NC)
    tc = "\n".join(SD.dong_tieu_chuan_bien_the(n))
    assert {"cách xác định ca", "cách chọn chứng"} <= _yeu_to_dat("6a", tc)
    assert _yeu_to_dat("6b", tc) == {"tiêu chí ghép", "số chứng mỗi ca"}
    pn = "\n".join(SD.dong_muc_bien_the(n, "muc_tai_phoi_nhiem"))
    assert "trước biến cố" in pn and "cùng phiếu trích cho ca và 2 chứng" in pn
    assert _yeu_to_dat("12d", KB_NC["pi"]["G1"][BT.KHOA_G1]["phan_tich_tap_nguy_co"])


def test_kich_ban_gia_tri_muc_khong_lap_nhan():
    """Bộ sinh in «<nhãn mục>: <giá trị>» ⇒ giá trị mở đầu bằng hai chữ đầu của nhãn thành nhãn lặp (đề cương, G7)."""
    khoi = KB_NC["pi"]["G1"][BT.KHOA_G1]
    for khoa, nhan in BT.muc_rieng(NC):
        dau = " ".join(unicodedata.normalize("NFC", nhan).casefold().split()[:2])
        gia_tri = unicodedata.normalize("NFC", str(khoi.get(khoa) or "")).casefold()
        assert gia_tri and not gia_tri.startswith(dau), (khoa, gia_tri[:80])


# ═══════════════════════════════════ kịch bản
def test_kich_ban_chung_theo_tap_nguy_co_giu_nguoi_ve_sau_thanh_ca():
    """Lubin & Gail 1984: chứng lấy trong số người còn nguy cơ tại thời điểm ca mắc; loại người về sau thành ca khỏi
    nhóm chứng gây lệch ⇒ kịch bản khai rõ cả hai ở mục sổ lẫn nguồn chứng G1, số chứng khớp bộ ghép dữ liệu."""
    g1 = KB_NC["pi"]["G1"]
    khoi = g1[BT.KHOA_G1]
    for van in (khoi["lay_mau_tap_nguy_co"], g1["control_source"]):
        assert re.search(r"chưa xuất huyết[^;]*tại ngày chỉ điểm", van), van
        assert "người về sau thành ca vẫn được chọn làm chứng" in van
    assert g1["matching_type"] == "individual"
    so = KB_NC["bien_the"]["ghep_cap"]["so_chung"]
    assert so == KB_NC["pi"]["G3"]["so_chung_moi_ca"] == 2
    assert f"{so} chứng cho mỗi ca" in khoi["tieu_chi_ghep_so_chung"]


def test_kich_ban_phoi_nhiem_ghi_truoc_bien_co_khong_con_phong_van():
    """Ưu điểm cốt lõi của thiết kế lồng: phơi nhiễm ghi trong thuần tập trước biến cố. Kịch bản gốc phỏng vấn hồi
    tưởng — bản lồng không được để sót chữ «phỏng vấn» ở G1, ma trận biến hay đặc tả G10 (G2 sẽ khai lộ trình đồng thuận
    sai, Bàn luận nêu sai lệch nhớ lại không có thật)."""
    g1 = KB_NC["pi"]["G1"]
    van = "\n".join([str(g1), str(KB_NC["bien_so"]["ma_tran"]), str(KB_NC["ho_so_tron_vong"]["dac_ta_G10"])])
    assert "phỏng vấn" not in van.casefold()
    assert g1["data_collection_method"].startswith("Thu mới:") and "thuần tập" in g1["data_collection_method"]
    assert "nhớ lại" not in KB_NC["ho_so_tron_vong"]["dien_giai"]["muc_4"].replace("không có sai lệch nhớ lại", "")


def test_kich_ban_or_la_ty_so_nguy_co_tuong_doi_khong_dua_gia_dinh_benh_hiem():
    khoi = KB_NC["pi"]["G1"][BT.KHOA_G1]
    assert "tỷ số nguy cơ tức thời của thuần tập nguồn" in khoi["phan_tich_tap_nguy_co"]
    dg = KB_NC["ho_so_tron_vong"]["dien_giai"]["muc_2"]
    assert "tỷ số nguy cơ tức thời của thuần tập nguồn" in dg and "biến cố hiếm" not in dg
    assert "biến cố hiếm" in KB_GC["ho_so_tron_vong"]["dien_giai"]["muc_2"]  # bệnh–chứng thường giữ câu cũ


def test_kich_ban_van_g1_du_yeu_to_strobe_6b_8_va_y_nghia_lam_sang():
    """Bản thảo G7 và báo cáo tổng hợp G10 lấy phần phương pháp từ G1: lượt giả lập đầu tiên (17/12/2026) bị chặn vì
    thiếu STROBE 6b (tiêu chí ghép + số chứng mỗi ca) và 8 (tương đồng cách đo giữa hai nhóm), còn G6.5 thiếu ý nghĩa
    lâm sàng ở mục 2 — khoá văn đúng mẫu K17 để không tái diễn."""
    g1 = KB_NC["pi"]["G1"]
    assert re.search(r"ghép (cặp )?theo", g1["control_source"]) and "2 chứng cho mỗi ca" in g1["control_source"]
    assert re.search(r"cùng (phiếu|định nghĩa)", g1["data_collection_method"])
    assert "cho cả hai nhóm" in g1["data_collection_method"]
    assert "ý nghĩa lâm sàng" in KB_NC["ho_so_tron_vong"]["dien_giai"]["muc_2"].casefold()


def test_kich_ban_dung_nen_g0_benh_chung_va_khong_doi_kich_ban_goc():
    assert KB_NC["study"] == KB_GC["study"] and KB_NC["nen_g0_tu"] == "benh_chung"
    assert KB_NC["id_test"] == "case_control_long_thuan_tap" and "lồng trong thuần tập" in KB_NC["tieu_de"]
    assert KB_NC["pi"]["G1"][BT.KHOA_G1]["ma"] == NC
    assert BT.KHOA_G1 not in KB_GC["pi"]["G1"]
    assert "phỏng vấn" in KB_GC["pi"]["G1"]["data_collection_method"]
    assert KB_NC["ho_so_tron_vong"]["ky_G2"]["--g2-registration-id"] != KB_GC["ho_so_tron_vong"]["ky_G2"][
        "--g2-registration-id"]


def test_doan_tuyen_chon_noi_ro_dem_theo_luot_chon(tmp_path):
    """25/12/2026 — đọc bài giả lập như phản biện: «300 ca bệnh, 600 chứng» bị hiểu là 900 NGƯỜI khác nhau, trong khi
    chứng lấy theo tập nguy cơ (Lubin & Gail 1984, PMID 6375751) có thể vào nhiều bộ ghép và về sau thành ca. Đoạn
    tuyển chọn phải nói rõ đang đếm lượt chọn; thiết kế khác không có câu này."""
    meta = tmp_path / "study_meta.json"
    meta.write_text(json.dumps(_meta(KB_NC), ensure_ascii=False), encoding="utf-8", newline="\n")
    k = {"da_co_so": True}
    cau = G7._cau_cuoi_luong_g7(tmp_path, k)
    assert len(cau) == 1 and "đếm theo lượt chọn vào bộ ghép" in cau[0] and "hơn một bộ ghép" in cau[0]
    assert cau[0].endswith(".  ")  # đứng trong cùng đoạn với các con số, không dính câu sau
    # sổ sàng lọc chưa dùng được thì đoạn còn là chỗ trống: không có «các con số ở đoạn này» để giải thích
    assert G7._cau_cuoi_luong_g7(tmp_path, None) == []
    for tk in ("case_control", "cohort"):  # bệnh–chứng ghép cặp thường và thuần tập: không có câu này
        meta.write_text(json.dumps({"gate_params": {"G1": {"design": tk}}}), encoding="utf-8", newline="\n")
        assert G7._cau_cuoi_luong_g7(tmp_path, k) == [], tk
    # dây nối: lời gọi dựng đoạn tuyển chọn phải nối câu này sau các con số
    assert "\n             + _cau_cuoi_luong_g7(out_dir, k))(doc_so_do_luong_g7(out_dir, study))," in inspect.getsource(
        G7.main)


def test_so_pham_vi_do_benh_chung_long_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[NC]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["case_control_long_thuan_tap"]
