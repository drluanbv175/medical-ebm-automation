"""Biến thể CA BẮT CHÉO — case_crossover (17/12/2026, phạm vi mọi loại nghiên cứu, loại 9/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «ca bắt chéo» (STROBE 2007) là loại chưa có đường trong chuỗi
G0–G10, mã chuỗi dự kiến bệnh–chứng. Thiết kế chỉ gồm ca: phơi nhiễm trong cửa sổ nguy cơ ngay trước biến cố được so
với phơi nhiễm trong các cửa sổ đối chứng của CHÍNH người đó (Maclure 1991, PMID 1985444; Maclure & Mittleman 2000,
PMID 10884952); mỗi người là một tầng ⇒ logistic có điều kiện theo người (Mittleman 1995, PMID 7785679); cách chọn thời
gian đối chứng quyết định sai lệch do xu hướng phơi nhiễm (Janes 2005, PMID 16222160). Mỗi người cùng các cửa sổ là một
bộ ghép ⇒ biến thể chạy NGUYÊN bộ máy bệnh–chứng ghép cặp cá thể của mã chuỗi (cỡ mẫu Dupont 1988 với M = số cửa sổ
đối chứng, logistic có điều kiện theo mã bộ ghép), báo cáo theo STROBE 2007 của mã chuỗi. Mỗi test khoá một hành vi:

  · mục sổ: mã chuỗi bệnh–chứng, KHÔNG kế thừa bộ máy biến thể khác, cỡ mẫu theo mã chuỗi, 6 mục, nguồn phương pháp
    đã tra; bí danh; KHÔNG vào tập ICMJE;
  · K17/K18 giữ STROBE 2007 (không có chuẩn thay), bảng kiểm chính G7 là STROBE;
  · mục in ĐÚNG phần STROBE chấm — nguồn ca và thời gian đối chứng ở 4.x.1 (6a/6b), cửa sổ nguy cơ và đo phơi nhiễm ở
    mục phơi nhiễm; dòng nhóm bệnh–chứng của đề cương đủ yếu tố STROBE 6a, 6b; mục phân tích đủ 12d;
  · kịch bản: không chọn người chứng, số cửa sổ đối chứng khớp bộ ghép dữ liệu và cỡ mẫu; đặc điểm không đổi của người
    bệnh trùng trong bộ và ra khỏi mô hình, chỉ hiệp biến đổi theo cửa sổ vào mô hình; độ nhạy giữ trọn bộ ghép;
  · kịch bản gốc bệnh–chứng ghép cặp không bị đổi; sổ phạm vi đo loại này trọn vòng.
"""
from __future__ import annotations

import random
import re
import sys
import types
import unicodedata
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import dinh_nghia_thay_the as DN  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SD  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402

CC = "case_crossover"
_KB = BTK.kich_ban_kho()
KB_CC, KB_GC = _KB["benh_chung_ca_bat_cheo"], _KB["benh_chung_ghep_cap"]
RIENG = ["nguon_ca_ngay_chi_diem", "cua_so_nguy_co", "cua_so_doi_chung", "phoi_nhiem_cung_cach", "gia_dinh_thiet_ke",
         "phan_tich_tu_doi_chung"]
KHONG_DOI = ["gioi", "tuoi", "tien_su_loet"]


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


def _n_gia(kb: dict) -> types.SimpleNamespace:
    return types.SimpleNamespace(meta=_meta(kb), thiet_ke="case_control", g3cp={}, sap_text="",
                                 g1={"objectives": ["Ước lượng liên quan"]}, s=lambda *_a: None,
                                 td=types.SimpleNamespace(thay=lambda x: x, so=lambda _p: 21, thu_tu=[]))


# ═══════════════════════════════════ sổ biến thể
def test_ca_bat_cheo_dung_bo_may_ma_chuoi_va_sau_muc():
    cc = BT.BIEN_THE[CC]
    assert cc["ma_chuoi"] == ("case_control",) and "bo_may" not in cc
    assert cc["co_mau"] == "chuoi" and cc["nguon_co_mau"] == ()
    assert [k for k, _ in cc["muc"]] == RIENG
    assert cc["chuan_bao_cao"] == () and all(f" {m}" in cc["ghi_chu_chuan"] for m in ("6a", "6b", "12d"))
    assert "Case-crossover" in cc["nhan_thiet_ke"]
    assert {c[2] for c in cc["nguon_phuong_phap"]} == {"1985444", "10884952", "7785679", "16222160"}
    assert len(cc["danh_gia_sai_lech"]) == 1 and cc["danh_gia_sai_lech"][0].startswith("ROBINS-E (PMID 38555664)")
    assert "Janes 2005" in cc["danh_gia_sai_lech"][0]
    assert BT._kiem_bo_tinh(CC, {}) == []  # cỡ mẫu theo mã chuỗi (Dupont 1988, M = số cửa sổ đối chứng)


@pytest.mark.parametrize("pin", ["case_crossover", "case-crossover", "ca bắt chéo", "ca_bat_cheo",
                                 "nghiên cứu ca bắt chéo"])
def test_bi_danh_ca_bat_cheo(pin):
    assert BT.goi_y_tu_pin(pin) == (CC, "case_control")


def test_ca_bat_cheo_khong_vao_tap_icmje():
    """Quan sát: người nghiên cứu không phân bổ phơi nhiễm ⇒ không phải thử nghiệm lâm sàng theo ICMJE."""
    assert CC not in BT.BIEN_THE_CAN_KHAI_ICMJE and CC not in BT.BIEN_THE_THU_NGHIEM_ICMJE


def test_khoi_kich_ban_dat_va_thieu_muc_thi_bao():
    assert BT.kiem(_meta(KB_CC)) == []
    k = dict(KB_CC["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("cua_so_doi_chung", "gia_dinh_thiet_ke"):
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


def test_k17_k18_giu_strobe_bang_kiem_chinh_g7_la_strobe():
    assert "STROBE 2007" in [c for c, _ in K.chuan_ap_dung("case_control", "", CC)]
    assert "STROBE 2007" in [c for c, _ in TBT.chuan_ap_dung_ban_thao("case_control", "", bien_the=CC)]
    assert G7.CHUAN_K18_BANG_KIEM["case_control"] == "STROBE 2007"
    assert G7.chuan_bai_bao_bien_the_g7("case_control", CC) == ""
    assert CC not in K._THAY_BOI_BIEN_THE


# ═══════════════════════════════════ đặt mục đúng phần đề cương
def test_nhom_dat_cho_dung_phan_strobe_cham():
    cc = BT.BIEN_THE[CC]
    assert cc["muc_tieu_chuan_chon"] == ("nguon_ca_ngay_chi_diem", "cua_so_doi_chung")
    assert cc["muc_tai_phoi_nhiem"] == ("cua_so_nguy_co", "phoi_nhiem_cung_cach")
    khoi41 = "\n".join(SD.khoi_bien_the_thiet_ke(_n_gia(KB_CC)))
    for nhan in ("Giả định của thiết kế", "Phân tích tự đối chứng"):
        assert nhan in khoi41, nhan
    for nhan in ("Nguồn ca và ngày chỉ điểm", "Thời gian đối chứng", "Cửa sổ nguy cơ", "Đo phơi nhiễm cùng nguồn"):
        assert nhan not in khoi41, nhan
    pn = "\n".join(SD.dong_muc_bien_the(_n_gia(KB_CC), "muc_tai_phoi_nhiem"))
    assert "Cửa sổ nguy cơ" in pn and "cùng phiếu cho cả 3 cửa sổ" in pn


def _yeu_to_dat(ma: str, van: str) -> set:
    m = next(x for x in K.danh_sach_muc("STROBE 2007", "case_control") if x.ma == ma)
    return {y.ten for y in m.yeu_to if re.search(y.mau, van, re.IGNORECASE)}


def test_dong_nhom_benh_chung_du_yeu_to_strobe_6a_6b_va_12d():
    """Đề cương in «Nhóm bệnh / Nhóm chứng / Lý do chọn» từ G1 case_definition + control_source: lượt giả lập đầu tiên
    (17/12/2026) cho thấy văn ca bắt chéo viết theo ngôn ngữ cửa sổ không khớp mẫu K17 nào của 6a/6b — khoá văn nêu
    nhóm chứng là thời gian đối chứng của chính ca, ghép theo chính người bệnh, tỷ lệ 1:2 và lý do đại diện."""
    dong = SD.nhom_benh_chung(types.SimpleNamespace(g1=KB_CC["pi"]["G1"],
                                                    td=types.SimpleNamespace(thay=lambda x: x)))
    noi_dung = "\n".join(d.split(": ", 1)[1] for d in dong)  # bỏ nhãn — nhãn có mặt ≠ nội dung có mặt
    assert {"cách xác định ca", "cách chọn chứng", "lý do chọn ca và chứng"} <= _yeu_to_dat("6a", noi_dung)
    assert _yeu_to_dat("6b", dong[1].split(": ", 1)[1]) == {"tiêu chí ghép", "số chứng mỗi ca"}
    assert "cách đo" in _yeu_to_dat("8", KB_CC["pi"]["G1"]["data_collection_method"])
    assert _yeu_to_dat("12d", KB_CC["pi"]["G1"][BT.KHOA_G1]["phan_tich_tu_doi_chung"])


def test_kich_ban_gia_tri_muc_khong_lap_nhan():
    """Bộ sinh in «<nhãn mục>: <giá trị>» ⇒ giá trị mở đầu bằng hai chữ đầu của nhãn thành nhãn lặp (đề cương, G7)."""
    khoi = KB_CC["pi"]["G1"][BT.KHOA_G1]
    for khoa, nhan in BT.BIEN_THE[CC]["muc"]:
        dau = " ".join(unicodedata.normalize("NFC", nhan).casefold().split()[:2])
        gia_tri = unicodedata.normalize("NFC", str(khoi.get(khoa) or "")).casefold()
        assert gia_tri and not gia_tri.startswith(dau), (khoa, gia_tri[:80])



def test_ten_thiet_ke_ca_bat_cheo_duoc_nhan_o_de_cuong_va_ban_thao():
    """Lượt giả lập 17/12/2026: đề cương ghi đúng «Nghiên cứu ca bắt chéo (Case-crossover study)» mà K17 STROBE mục 4
    báo thiếu tên thiết kế (mẫu chỉ có «bệnh–chứng») — tên biến thể là tên thiết kế đúng, như chuỗi ca, ngẫu nhiên
    Mendel; bản thảo dùng cùng danh sách tên."""
    ten = BT.BIEN_THE[CC]["nhan_thiet_ke"]
    assert "tên thiết kế" in _yeu_to_dat("4", ten)
    assert "tên thiết kế" in _yeu_to_dat("4", "Thiết kế case-crossover, hồi cứu")
    assert "tên thiết kế" in _yeu_to_dat("4", "Nghiên cứu ca bắt chéo, hồi cứu hồ sơ kê đơn")  # chỉ tên tiếng Việt
    assert re.search(TBT.THIET_KE_QS, "nghiên cứu ca bắt chéo", re.IGNORECASE)
    assert re.search(TBT.THIET_KE_QS, "a case–crossover study", re.IGNORECASE)
    assert not re.search(TBT.THIET_KE_QS, "thử nghiệm bắt chéo hai giai đoạn", re.IGNORECASE)

# ═══════════════════════════════════ kịch bản
def test_kich_ban_khong_chon_nguoi_chung_so_cua_so_khop_bo_ghep_va_co_mau():
    """Chỉ gồm ca: số cửa sổ đối chứng mỗi ca là M của Dupont 1988 và là số dòng chứng của mỗi bộ ghép dữ liệu."""
    g1 = KB_CC["pi"]["G1"]
    khoi = g1[BT.KHOA_G1]
    assert "Không chọn người chứng" in g1["control_source"] and "không chọn người chứng" in khoi[
        "nguon_ca_ngay_chi_diem"]
    so = KB_CC["bien_the"]["ghep_cap"]["so_chung"]
    assert so == KB_CC["pi"]["G3"]["so_chung_moi_ca"] == 2
    assert f"{so} cửa sổ đối chứng mỗi ca" in khoi["cua_so_doi_chung"]
    assert "1:2" in g1["control_source"] and "rửa trôi" in khoi["cua_so_doi_chung"]
    assert KB_CC["pi"]["G3"]["phi"] == 0.3 and "3233252" in KB_CC["pi"]["G3"]["phi_source"]


def test_du_lieu_dac_diem_khong_doi_trung_trong_bo_hiep_bien_doi_theo_cua_so():
    """Bộ sinh dữ liệu ghép cặp chép tuổi, giới, tiền sử loét của dòng ca sang 2 dòng cửa sổ đối chứng (một người);
    thuốc chống đông sinh riêng từng cửa sổ — đúng cấu trúc ca bắt chéo."""
    rng = random.Random(17)
    rows = [{"nhom_ca": 0, "nsaid_30ngay": 0, "gioi": rng.randint(0, 1), "tuoi": rng.randint(60, 90),
             "tien_su_loet": rng.randint(0, 1), "chong_dong": rng.randint(0, 1)} for _ in range(300)]
    GL._ap_bien_the(rows, KB_CC["bien_the"], "nhom_ca", "nsaid_30ngay", KB_CC["pi"]["G3"], rng)
    bo: dict = {}
    for r in rows:
        bo.setdefault(r["ma_bo_ghep"], []).append(r)
    assert len(bo) == 100 and all(len(v) == 3 and sum(x["nhom_ca"] for x in v) == 1 for v in bo.values())
    for v in bo.values():
        for b in KHONG_DOI:
            assert len({x[b] for x in v}) == 1, (b, v)
    assert any(len({x["chong_dong"] for x in v}) > 1 for v in bo.values())


def test_mo_hinh_chi_hiep_bien_doi_theo_cua_so_do_nhay_giu_tron_bo():
    """Đặc tả G6 từ chối hiệp biến rỗng (lượt giả lập 17/12/2026 dừng ở G6): độ nhạy lọc theo đặc điểm KHÔNG ĐỔI
    (tiền sử loét) nên giữ trọn bộ ghép và còn hiệp biến chống đông; không lọc theo hiệp biến đổi theo cửa sổ."""
    hs = KB_CC["ho_so_tron_vong"]
    for pt in hs["g6"]:
        cov = (pt.get("tham_so") or {}).get("covariates")
        if cov is not None:
            assert cov == ["chong_dong"], pt
        loc = (pt.get("tham_so") or {}).get("loc") or ""
        assert "chong_dong" not in loc, pt
    dn = next(pt for pt in hs["g6"] if pt["id"] == "DN_khong_tien_su_loet")
    assert dn["tham_so"]["loc"] == "tien_su_loet == 0" and "tien_su_loet" in KB_CC["bien_the"]["ghep_cap"]["dung"]
    assert any(r["gate"] == "G6_DN_khong_tien_su_loet" for r in hs["dien_giai"]["bang"])
    assert all("khong_chong_dong" not in r["gate"] for r in hs["dien_giai"]["bang"])
    vai = {d[3]: d[2] for d in KB_CC["bien_so"]["ma_tran"]}
    assert all(vai[b] == "bien_ghep" for b in KHONG_DOI) and vai["chong_dong"] == "hiep_bien"



def _dinh_nghia_thay_the(kb: dict) -> list:
    cot = ("muc_tieu", "khai_niem", "vai_tro", "bien", "kieu", "ma_crf", "cong_cu", "phan_tich_sap")
    return DN.tu_dong_ma_tran([dict(zip(cot, d)) for d in kb["bien_so"]["ma_tran"]])


def test_dinh_nghia_thay_the_cua_phoi_nhiem_khong_thanh_ket_cuc():
    """23/12/2026: kịch bản đổi tên khái niệm của phơi nhiễm mà quên dòng định nghĩa thay thế ⇒ không khớp, rơi về mặc
    định «thay cho kết cục chính»; G6 lấy số ngày dùng NSAID (0–30) làm kết cục mà vẫn ghi «đã chạy»."""
    ds = _dinh_nghia_thay_the(KB_CC)
    assert [(d["bien"], d["thay"], d["vai_thay"]) for d in ds] == [("so_ngay_nsaid_30", "nsaid_30ngay", "phoi_nhiem")]
    chinh = {"outcome": "nhom_ca", "group": "nsaid_30ngay", "covariates": ["chong_dong"]}
    ts = DN.phan_tich_g6(ds, chinh)[0]["tham_so"]
    assert ts["outcome"] == "nhom_ca" and ts["group"] == "so_ngay_nsaid_30" and ts["don_vi_phoi_nhiem"] == "1SD"


@pytest.mark.parametrize("ten", sorted(k for k, v in _KB.items() if (v.get("bien_so") or {}).get("ma_tran")))
def test_moi_kich_ban_dinh_nghia_thay_the_trung_khai_niem_dong_duoc_thay(ten):
    mt = _KB[ten]["bien_so"]["ma_tran"]
    khai_niem = {DN._chuan(d[1]) for d in mt if d[2] in DN._VAI_DICH}
    lac = [d[3] for d in mt if d[2] == DN.VAI_TRO and DN._chuan(d[1]) not in khai_niem]
    assert not lac, f"{ten}: định nghĩa thay thế không khớp khái niệm nào ⇒ bị coi là thay cho kết cục chính: {lac}"


def test_bien_phap_sai_lech_noi_duoc_sap_va_khong_hua_phan_tich_khong_chay():
    """Lượt giả lập 17/12/2026: biện pháp kiểm soát nhiễu viết «hiệu chỉnh trong logistic có điều kiện» (thiếu «hồi
    quy») nên không nối được SAP §4 (DC-SAI-LECH SL-05); biện pháp xu hướng phơi nhiễm hứa «phân tích độ nhạy đổi độ dài
    cửa sổ» mà G6 không chạy. 24/12/2026 (đọc trọn bài như phản biện): câu thay thế «so tần suất dùng NSAID giữa 2 cửa
    sổ đối chứng» cũng không có phân tích nào, Kết quả im lặng. Khoá: nhiễu nêu đúng cụm phương pháp của SAP; lời hứa
    kiểm xu hướng phơi nhiễm là hai phân tích CÓ trong đặc tả G6, trong SAP §9 và trong bảng diễn giải."""
    g1 = KB_CC["pi"]["G1"]
    bc = {x["sai_lech"]: x["bien_phap"] for x in g1["bias_controls"]}
    nhieu = next(v for k, v in bc.items() if k.startswith("Nhiễu"))
    assert "hồi quy logistic có điều kiện" in nhieu
    van = " ".join([*bc.values(), g1[BT.KHOA_G1]["gia_dinh_thiet_ke"]])
    assert "độ dài cửa sổ" not in van and "so tần suất" not in van
    # giả định nói chung hai phân tích; biện pháp gọi đích danh từng câu của SAP §9 để đối chiếu nối được (SL-05)
    assert "hai phân tích độ nhạy, mỗi phân tích chỉ dùng một cửa sổ đối chứng" in g1[BT.KHOA_G1]["gia_dinh_thiet_ke"]
    xu_huong = next(v for k, v in bc.items() if "xu hướng" in k.casefold())
    hs = KB_CC["ho_so_tron_vong"]
    rieng = {p["id"]: p for p in hs["g6"] if p["id"].startswith("DN_cua_so_")}
    assert {k: p["tham_so"]["loc"] for k, p in rieng.items()} == {"DN_cua_so_gan": "thu_tu_cua_so != 2",
                                                                  "DN_cua_so_xa": "thu_tu_cua_so != 1"}
    sap9 = dict(hs["tra_loi_G4"])["kich ban cu the"]
    assert all(p["sap_neo"] in sap9 and p["sap_muc"] == "§9" for p in rieng.values())
    for cau in ("chỉ dùng cửa sổ đối chứng gần (ngày 61–90)", "chỉ dùng cửa sổ đối chứng xa (ngày 121–150)"):
        assert f"phân tích độ nhạy {cau}" in xu_huong and cau in sap9.replace("Chỉ dùng", "chỉ dùng"), cau
    assert {f"G6_{k}" for k in rieng} <= {r["gate"] for r in hs["dien_giai"]["bang"]}

def test_kich_ban_or_la_ty_so_nguy_co_tuc_thoi():
    khoi = KB_CC["pi"]["G1"][BT.KHOA_G1]
    assert "tỷ số nguy cơ tức thời" in khoi["phan_tich_tu_doi_chung"]
    dg = KB_CC["ho_so_tron_vong"]["dien_giai"]["muc_2"]
    assert "tỷ số nguy cơ tức thời" in dg and "ý nghĩa lâm sàng" in dg.casefold()
    assert "biến cố hiếm" not in dg


def test_kich_ban_dung_nen_g0_benh_chung_va_khong_doi_kich_ban_goc():
    assert KB_CC["study"] == KB_GC["study"] and KB_CC["nen_g0_tu"] == "benh_chung"
    assert KB_CC["id_test"] == "case_control_ca_bat_cheo" and "ca bắt chéo" in KB_CC["tieu_de"]
    assert KB_CC["pi"]["G1"][BT.KHOA_G1]["ma"] == CC
    assert BT.KHOA_G1 not in KB_GC["pi"]["G1"]
    assert KB_GC["bien_the"]["ghep_cap"]["dung"] == ["gioi"]
    assert any(pt["id"] == "DN_khong_chong_dong" for pt in KB_GC["ho_so_tron_vong"]["g6"])
    assert KB_CC["ho_so_tron_vong"]["ky_G2"]["--g2-registration-id"] != KB_GC["ho_so_tron_vong"]["ky_G2"][
        "--g2-registration-id"]


def test_so_pham_vi_do_ca_bat_cheo_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[CC]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["case_control_ca_bat_cheo"]
