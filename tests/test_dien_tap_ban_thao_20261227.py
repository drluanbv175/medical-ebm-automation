# -*- coding: utf-8 -*-
"""Bản thảo dựng từ kết quả của một đề tài cắt ngang có nhiều phân tích độ nhạy (27/12/2026).

Chạy thử trên dữ liệu giả rồi đọc như một phản biện: tên máy, câu lặp, đoạn quá dài, bảng không nói so với mức nào, Tóm
tắt còn ô trống dù đã có số. Câu và số ở đây tự đặt, không lấy từ đề tài nào, không PII. Cần bác sĩ kiểm chứng."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import ban_nop_g7 as BN  # noqa: E402
import bang_hinh_ban_nop as BH  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import viet_tat_ban_nop as VT  # noqa: E402

DOI = G7.NHAN_DOI_CHIEU_G6
NHAN = {"tuoi": {"nhan": "Tuổi (năm) tại lượt khám đầu"}, "gioi": {"nhan": "Giới", "ma": {"1": "Nam", "2": "Nữ"}},
        "hba": {"nhan": "HbA1c 3 mức", "ma": {"1": "< 7%", "2": "≥ 7%", "9": "Không làm"}},
        "dung": {"nhan": "Đang dùng thuốc A"}, "nhom_g": {"nhan": "Nhóm eGFR", "ma": {"1": "G1", "2": "G2"}}}


# ───────────────────────── câu lặp dưới mỗi phân tích ─────────────────────────
CUM = f"Cụm «bs»: 27 cụm {DOI}  "
BANG = ["| Biến | OR | 95% CI | p |", "|---|---|---|---|", "| `a` | 1,2 | 1,0–1,4 | 0,03 |", ""]


def _khoi(ma: str, cau: list[str], bang: bool = True) -> list[str]:
    return [f"**`{ma}`** (SAP 9) — tên {ma} — `G6_{ma}_x.json`  ", "", *cau, "", *(BANG if bang else [])]


def test_cau_giong_het_duoi_ba_phan_tich_noi_mot_lan_o_dau_muc():
    dv = [f"Đơn vị phơi nhiễm (G6): hiệu ứng cho mỗi {k} đơn vị {DOI}  " for k in (10, 5)]
    dong = ["đầu", *_khoi("A", [CUM, dv[0]]), *_khoi("B", [CUM, dv[0]]), *_khoi("C", [CUM, dv[1]])]
    ra = G7._gop_cau_chung_g7(dong, 1)
    assert ra[:4] == ["đầu", G7.DAU_CAU_CHUNG_G7, "", f"- Cụm «bs»: 27 cụm. {DOI}  "]  # đúng một dấu chấm
    assert "\n".join(ra).count("27 cụm") == 1 and sum(d in dv for d in ra) == 3  # đơn vị khác nhau: giữ ở từng nơi


@pytest.mark.parametrize("ds", [
    [("A", [CUM]), ("B", [CUM])],                                   # mới hai phân tích
    [("A", [CUM]), ("B", [CUM]), ("C", [CUM]), ("D", [])]])         # mô hình D im lặng: câu chung sẽ nói thay cho nó
def test_cau_chung_khong_gop_khi_it_hoac_khi_co_mo_hinh_im_lang(ds):
    dong = ["đầu", *(d for ma, cau in ds for d in _khoi(ma, cau))]
    assert G7._gop_cau_chung_g7(dong, 1) == dong


def test_phan_tich_khong_co_bang_mo_hinh_khong_can_nhac_cau_chung():
    dong = ["đầu", *_khoi("A", [CUM]), *_khoi("B", [CUM]), *_khoi("C", [CUM]), *_khoi("D", ["12/40 người"], bang=False)]
    assert "\n".join(G7._gop_cau_chung_g7(dong, 1)).count("27 cụm") == 1


# ───────────────────────── độ nhạy so với phân tích gốc ─────────────────────────
def test_goi_phan_tich_goc_bang_ten_khong_chi_bang_ma():
    dt = {"phan_tich": [{"id": "chinh", "vai": "chinh", "mo_ta": "x"},
                        {"id": "MT3", "vai": "phu", "mo_ta": "Mô hình yếu tố liên quan — hồi quy Poisson (thăm dò)"}]}
    assert G7._ten_phan_tich_goc_g7("chinh", dt) == "phân tích chính (`chinh`)"
    assert G7._ten_phan_tich_goc_g7("MT3", dt) == "phân tích «Mô hình yếu tố liên quan» (`MT3`)"
    ta_san = "mô hình tuyến tính trên cùng tập ca đầy đủ"
    assert G7._ten_phan_tich_goc_g7(ta_san, dt) == ta_san


def test_moc_doi_ket_qua_noi_mot_lan_va_noi_ro_tinh_truoc_khi_lam_tron():
    dong = G7._dong_moc_do_nhay_g7({"ty_le": 5.0, "ty_so": 10.0})
    assert len(dong) == 2 and "chênh từ 5 điểm phần trăm; tỷ số đổi chiều hoặc đổi từ 10%" in dong[0]
    assert "trước khi làm tròn" in dong[0] and G7._dong_moc_do_nhay_g7(None) == [] == G7._dong_moc_do_nhay_g7({})


def _so_voi(**kw) -> str:
    return "\n".join(G7.hien_so_g6(G7._dong_so_voi_goc_g7(
        {"id": "chinh", "moc": {"ty_le": 5.0, "ty_so": 10.0}, "nhay": [], "chi_mot_ben": [], "hang": [], **kw},
        "phân tích chính")))


def test_cau_so_voi_goc_khong_lap_moc_va_ke_bien_chia_phan_vi_mot_lan():
    h = {"ten": "y", "loai": "ty_le", "goc": 57.14, "do_nhay": 62.1, "chenh": 4.96, "nhay": False}
    cau = _so_voi(hang=[h], chi_mot_ben=["t", "t_q_2", "t_q_3"])
    assert "không qua mốc định trước: `y`: 57,1% → 62,1% (chênh 5,0 điểm phần trăm)" in cau
    assert "không so: `t` " in cau and "SAP" not in cau
    doi = {"ten": "a", "loai": "ty_so", "goc": 1.02, "do_nhay": 0.998, "chenh": -2.2, "doi_chieu": True, "nhay": True}
    assert "`a`: 1,020 → 0,998 (đổi -2,2%, đổi chiều)" in _so_voi(hang=[doi], nhay=["a"]).replace("−", "-")


def test_chi_bao_so_nguoi_theo_sap_thi_khong_de_o_cho_thong_ke_vien():
    assert _so_voi(khong_so_duoc="phân tích gốc có mẫu số 9 người", theo_sap=True).startswith(
        "Không so với phân tích chính vì phân tích gốc có mẫu số 9 người")
    assert "[CẦN THỐNG KÊ VIÊN — chưa so được với phân tích chính" in _so_voi(khong_so_duoc="khác thước đo")


# ───────────────────────── Tóm tắt ─────────────────────────
def test_ket_qua_tom_tat_chep_cau_ket_cuc_chinh_da_co():
    cau = f"Tỷ lệ «Đạt»: 60/100 (60,0%; 95% CI 50,2–69,1%, phương pháp Wilson) {DOI}"
    ra = G7.ket_qua_tom_tat_g7({"s3": ["*Bảng*", "| x | 95% CI 1–2 |", cau + "  "]})
    assert ra.startswith(cau) and "[CẦN — thêm một đến hai câu" in ra
    for kq in (None, {}, {"s3": [f"[CẦN KẾT QUẢ THẬT — 95% CI 1–2] {DOI}"]}, {"s3": ["Ba chủ đề được rút ra."]}):
        assert G7.ket_qua_tom_tat_g7(kq) == "[CẦN KẾT QUẢ THẬT — không điền trước khi phân tích xong]"


def test_tom_tat_ban_nop_noi_dieu_kien_khong_chep_cau_ma_hoa():
    dong = BN._bo_trich_dan_tom_tat([
        "**Outcomes:** Kết cục chính: Được đo đủ — = 1 khi có cả hai kết quả trong năm; = 0 khi thiếu một. Không thể "
        "thiếu dữ liệu (biến tính từ hồ sơ);  ", "**Background:** Nền [1, 2] (PMID 11111111, 22222222).  "])
    assert dong == ["**Outcomes:** Kết cục chính: Được đo đủ, nghĩa là có cả hai kết quả trong năm;  ",
                    "**Background:** Nền.  "]


@pytest.mark.parametrize("ten, gon", [
    ("Phụ 1 — bệnh thận mạn theo xét nghiệm: hai lần đo cách nhau 90 ngày (PMID 12345678).",
     "bệnh thận mạn theo xét nghiệm"),
    ("Kết cục phụ 2: tỷ lệ tái khám đúng hẹn.", "tỷ lệ tái khám đúng hẹn"),
    ("Tử vong: do mọi nguyên nhân trong 12 tháng", "Tử vong: do mọi nguyên nhân trong 12 tháng")])
def test_ten_ket_cuc_phu_o_tom_tat_khong_mang_dinh_nghia(ten, gon):
    assert G7._ten_ket_cuc_phu_tom_tat(ten) == gon


# ───────────────────────── tên biến, mức và đơn vị trong bảng ─────────────────────────
HE_SO = ["| Biến | PR | 95% CI | p |", "|---|---|---|---|", "| `tuoi` | 1,12 | 1,01–1,23 | 0,031 |",
         "| `gioi_2` | 0,90 | 0,70–1,20 | 0,400 |", "| `hba_2` | 0,96 | 0,80–1,10 | 0,600 |",
         "| `hba_9` | 1,20 | 0,90–1,60 | 0,100 |"]


def test_bang_he_so_noi_so_voi_muc_nao_va_cho_moi_bao_nhieu_don_vi():
    tt = {"dac_ta_phan_tich": {"group": "tuoi", "don_vi_phoi_nhiem": 10}}
    bang = G7.gan_ten_bien(G7.kem_don_vi_hang_g7(HE_SO, tt, NHAN), NHAN)
    assert [d.split(" | ")[0] for d in bang[2:]] == [
        "| Tuổi (năm) tại lượt khám đầu, mỗi 10 năm", "| Giới: Nữ so với Nam", "| HbA1c 3 mức: ≥ 7% so với < 7%",
        "| HbA1c 3 mức: Không làm so với < 7%"]


def test_vang_hai_muc_thi_khong_doan_muc_tham_chieu():
    bang = G7.gan_ten_bien([d for d in HE_SO if "hba_9" not in d], NHAN)
    assert any(d.startswith("| HbA1c 3 mức: ≥ 7% |") for d in bang)


def test_don_vi_khai_o_cau_hinh_cua_phan_tich_bo_sung_cung_vao_hang():
    tt = {"dac_ta_phan_tich": {"group": None, "cau_hinh": {"group": "tuoi", "don_vi_phoi_nhiem": 10}}}
    dong = ["| Biến | PR hiệu chỉnh | 95% CI | p |", "|---|---|---|---|", "| `tuoi_q_2` | 1,1 | — | — |",
            "| `tuoi` | 1,06 | — | — |"]
    assert G7.kem_don_vi_hang_g7(dong, tt, NHAN) == [*dong[:3], "| `tuoi`, mỗi 10 năm | 1,06 | — | — |"]


@pytest.mark.parametrize("tt", [None, {}, {"dac_ta_phan_tich": {"group": "tuoi", "don_vi_phoi_nhiem": 6.92}},
                                {"dac_ta_phan_tich": {"group": "tuoi", "don_vi_phoi_nhiem": 1}}])
def test_don_vi_le_hoac_bang_mot_thi_hang_giu_nguyen(tt):
    assert G7.kem_don_vi_hang_g7(HE_SO, tt, NHAN) == HE_SO


def test_bang_cheo_da_neu_ten_bien_o_tieu_de_thi_o_chi_in_muc():
    bang = ["*Bảng chéo `nhom_g` (hàng) và `gioi` (cột)*  ", "", "| Mức | `gioi=1` | `gioi=2` | Tổng |",
            "|---|---|---|---|", "| `nhom_g=1` | 10 | 12 | 22 |", "| Tổng | 10 | 12 | 22 |"]
    ra = G7.gan_ten_bien(bang, NHAN)
    assert ra[2] == "| Mức | Nam | Nữ | Tổng |" and ra[4] == "| G1 | 10 | 12 | 22 |"
    assert G7.gan_ten_bien(bang[2:], NHAN)[2].startswith("| Nhóm eGFR: G1 |")  # tiêu đề không nêu: vẫn đủ tên


def test_cau_co_ma_muc_doi_sang_nhan():
    assert G7.gan_ten_bien(["điều kiện: `gioi` (mức 2 có 3 người, dưới 10)", "Số người dung = 1: 3/9 người"], NHAN) == [
        "điều kiện: Giới (mức «Nữ» có 3 người, dưới 10)", "Số người «Đang dùng thuốc A»: 3/9 người"]
    assert G7._ten_bien_doc_duoc("tuoi_q", NHAN).endswith("(chia nhóm theo phân vị)")
    assert G7._ten_bien_doc_duoc("tuoi_q=3", NHAN).endswith(", nhóm phân vị thứ 3")


# ───────────────────────── thứ tự và lựa chọn nội dung ─────────────────────────
@pytest.mark.parametrize("mo_ta, ve_tuyen_chon", [
    ("Sơ đồ chọn: số hồ sơ mở, số bị loại theo lý do", True),
    ("So sánh tuổi giữa người bị loại và người vào mẫu", True),
    ("Đặc điểm người không đồng ý tham gia", True), ("Đồng thuận hai người trích; sàng lọc lại hồ sơ bị loại", False),
    ("Tỷ lệ từng thành phần của kết cục chính", False)])
def test_phan_tich_mo_ta_ve_tuyen_chon_chi_xet_ve_dau(mo_ta, ve_tuyen_chon):
    assert G7.ve_tuyen_chon_g7(mo_ta) is ve_tuyen_chon


def test_bai_doi_chieu_o_ban_luan_chon_dung_loai():
    pmids, nhom = ["1", "2", "3", "4"], {"1": {"guideline"}, "2": {"rct"}, "3": {"observational"}, "4": {"sr_ma"}}
    assert G7.bai_doi_chieu_g7(pmids, nhom, quan_sat=True, toi_da=2) == [3, 4]
    assert G7.bai_doi_chieu_g7(pmids, nhom, quan_sat=False, toi_da=2) == [2, 4]
    assert G7.bai_doi_chieu_g7(pmids, None, quan_sat=True) == [1, 2, 3]
    assert G7.bai_doi_chieu_g7(pmids[:1], nhom, quan_sat=True) == [1]


def test_cau_so_nguon_khong_noi_bai_tim_duoc_lam_tai_benh_vien_cua_de_tai():
    ten = "Thực trạng tầm soát ở người bệnh ngoại trú tại Bệnh viện X theo KDIGO 2022"
    cau = G7.cau_so_nguon_g7(1, 0, 0, ten, "cross")
    assert "về thực trạng tầm soát ở người bệnh ngoại trú" in cau and "Bệnh viện X" not in cau and "KDIGO" not in cau
    assert "ở người cao tuổi" in G7.cau_so_nguon_g7(1, 0, 0, "Té ngã ở người cao tuổi", "cross")


def test_co_phan_tich_khac_gan_da_tri_thi_khong_noi_phep_gan_khong_can_dung(tmp_path):
    md = {"n_total": 200, "n_complete_cases": 200, "variables_with_missing": {}}
    sap = {"du_lieu_thieu": "gán đa trị, m = 20"}
    tt = {"ty_le": [{"cot": "y", "ty_le": 0.5}]}
    assert "không cần dùng" in "".join(G7._cau_khong_gan(tt, md, sap))
    khac = "".join(G7._cau_khong_gan(tt, md, sap, True))
    assert "không cần dùng" not in khac and "trình bày ở từng phân tích đó" in khac
    (tmp_path / "G6_MT3_analysis_summary.json").write_text(json.dumps({"multiple_imputation": {"model": "poisson"}}),
                                                           encoding="utf-8", newline="\n")
    ds = [{"id": "chinh", "vai": "chinh", "trang_thai": "DA_CHAY", "gate": "G6"},
          {"id": "MT3", "vai": "phu", "trang_thai": "DA_CHAY", "gate": "G6_MT3"}]
    for dem, ket in ((1, False), (2, True)):
        chi_muc = json.dumps({"phan_tich": ds[:dem]})
        (tmp_path / G7.TEP_SAP_KET_QUA_G6).write_text(chi_muc, encoding="utf-8", newline="\n")
        assert G7._gan_o_phan_tich_khac(tmp_path) is ket


def test_do_nhay_khac_ho_mo_hinh_voi_phan_tich_chinh_van_doc_khoi_gan_da_tri():
    """SAP chốt phương pháp chính là một tỷ lệ kèm KTC Wilson; độ nhạy là Poisson có gán đa trị ⇒ khối gán là chính."""
    ts = {"n_imputations": 20, "outcome_type": "poisson_pr"}
    tt = {"poisson_pr": {"results": [{"variable": "a", "PR_adj": 1.05}]}, "dac_ta_phan_tich": ts,
          "multiple_imputation": {"model": "poisson_pr", "n_imputations": 20,
                                  "results": [{"variable": "a", "PR_adj": 1.1}]}}
    sap = {"phuong_phap_chinh": "ước lượng tỷ lệ kèm KTC 95% Wilson", "du_lieu_thieu": "gán đa trị, m = 20"}
    assert G7._chinh_cua_do_nhay(tt, ts, sap) == "mi" == G7._phan_tich_chinh_g6(tt, ts, None)


def test_diem_cat_khong_in_gia_tri_cua_mot_nguoi():
    """Giá trị nhỏ nhất và lớn nhất của biến là số liệu của một người: bản thảo chỉ in các điểm cắt ở giữa."""
    b = {"diem_cat": {"tuoi": [31.0, 55.0, 62.5, 71.0, 97.0]}}
    cau = "\n".join(G7._khoi_bs_poisson_chia_nhom(b, {}, "G6_X"))
    assert "55" in cau and "62,5" in "\n".join(G7.hien_so_g6([cau])) and "31" not in cau and "97" not in cau


def test_epv_cua_tap_hep_hon_bao_kem():
    q = {"nguong": 10, "epv_cuoi": 11.8, "dat_nguong": True, "cac_buoc": [{"epv": 11.8}],
         "tap_nay": {"so_nguoi_nhom_it_hon": 87, "so_tham_so": 14, "epv": 6.2}}
    cau = "\n".join(G7.hien_so_g6(G7._dong_epv_bs(q)))
    assert "tính trên người của riêng phân tích này là 6,2 (87 người ở nhóm ít hơn, 14 tham số), dưới ngưỡng" in cau
    q["tap_nay"]["epv"] = 12.0
    assert "dưới ngưỡng" not in "\n".join(G7._dong_epv_bs(q))


def test_bang_dong_thuan_chi_ke_truong_co_lech():
    w = {"ci_95": [0.9, 1.0]}
    b = {"n_cap": 39, "truong": {"a": {"dong_thuan": 38, "n": 39, "cung_trong": 0, "ty_le": 38 / 39, **w},
                                 "b": {"dong_thuan": 39, "n": 39, "cung_trong": 2, "ty_le": 1.0, **w},
                                 "c": {"dong_thuan": 39, "n": 39, "cung_trong": 39, "ty_le": 1.0, **w}},
         "tom_truong": {"so_truong": 3, "co_lech": 1, "khop_het": 1, "ty_le_khop_het": 1.0, "trong_het": 1,
                        "ci_95_khop_het": [0.91, 1.0], "khac_don_vi": {}}}
    chu = "\n".join(G7._khoi_bs_dong_thuan(b, {}, "G6_X"))
    assert "| `a` | 38/39 |" in chu and "| `b` |" not in chu and "1 trường khớp ở mọi hồ sơ | 39/39 |" in chu
    assert "1 trường cả hai bản để trống ở mọi hồ sơ nên không vào bảng" in chu


# ───────────────────────── bản sạch ─────────────────────────
def test_tieu_de_phan_tich_duoi_nam_nguoi_va_ma_phan_tich():
    dau = "**`P1_x`** (SAP §6) — Tỷ lệ dùng thuốc — `G6_P1_analysis_summary.json`"
    assert BN._lam_sach_dong(f"{dau}, n < 5  ", {}, {}) == "**Tỷ lệ dùng thuốc** (n < 5)"
    assert BN._lam_sach_dong(f"{dau}, n = 385  ", {}, {}) == "**Tỷ lệ dùng thuốc** (n = 385)"
    theo_sap = dau.replace("Tỷ lệ dùng thuốc", "Tỷ lệ dùng thuốc, theo SAP §6–§7")
    assert BN._lam_sach_dong(f"{theo_sap}, n = 385  ", {}, {}) == "**Tỷ lệ dùng thuốc** (n = 385)"
    assert BN._lam_sach_dong("So với phân tích «Mô hình» (`MT3`), không qua mốc", {}, {}) == (
        "So với phân tích «Mô hình», không qua mốc")


@pytest.mark.parametrize("ten, gon", [
    ("Bảng 5: tỷ lệ theo giai đoạn (SAP §6), KTC Wilson", "Tỷ lệ theo giai đoạn, KTC Wilson"),
    ("Tỷ lệ đạt đích huyết áp ở phòng khám = 1 (nội tiết); nhóm dưới 30 người chỉ báo số đếm",
     "Tỷ lệ đạt đích huyết áp ở phòng khám: nội tiết"),
    ("Tuổi; giới", "Tuổi; giới"), ("Tỷ lệ (a; b)", "Tỷ lệ (a; b)")])
def test_ten_gon_cua_phan_tich(ten, gon):
    assert BH.ten_gon_pt(ten) == gon


def test_ten_rat_dai_dung_o_dau_phay_ngoai_ngoac():
    ten = ("Tỷ lệ người bệnh đang dùng thuốc nhóm A trong số người đủ chỉ định theo hướng dẫn (loại người có chống "
           "chỉ định ghi rõ trong hồ sơ hoặc không dung nạp), tính trên mọi lượt khám trong năm, kể cả lượt khám ở "
           "phòng khám khác của bệnh viện và lượt khám cấp cứu ngoài giờ")
    gon = BH.ten_gon_pt(ten)
    assert gon.endswith("tính trên mọi lượt khám trong năm") and "chống chỉ định" not in gon and len(gon) <= 180
    assert BH.dau_ngoai_ngoac("a (b; c); d «e; f»; g", "; ") == [8, 18]


def test_ten_bang_khong_keo_ca_loi_ta_cua_phan_tich():
    pt = "Tỷ lệ dùng thuốc A ở người đủ chỉ định — mẫu số không phụ thuộc kết quả"
    gon = "Tỷ lệ dùng thuốc A ở người đủ chỉ định"
    assert BN._ten_bang_pt(pt, "Số người và tỷ lệ từng dòng, KTC 95% Wilson") == gon
    assert BN._ten_bang_pt(pt, "Bảng chéo") == f"{gon} — Bảng chéo"
    assert BN.ten_phan_tich_gon("ĐN13a: dịch giá trị rồi chạy lại MT3 (như P1_ab)") == (
        "ĐN13a: dịch giá trị rồi chạy lại mô hình của mục tiêu 3")


@pytest.mark.parametrize("so", ["n < 5", "n = 41"])
def test_bang_cua_phan_tich_mang_ten_gon_ke_ca_khi_duoi_nam_nguoi(so):
    dong = ["## KẾT QUẢ BỔ SUNG", "", f"**Tỷ lệ dùng thuốc A ở người đủ chỉ định — mẫu số giữ nguyên** ({so})", "",
            "*Số người và tỷ lệ từng dòng, KTC 95% Wilson*  ", "", "| a |", "|---|", "| 1 |"]
    assert "*Bảng S1. Tỷ lệ dùng thuốc A ở người đủ chỉ định*  " in BN._danh_so_bang(dong)


def test_ten_bang_ca_day_du_khong_nhac_lai_mo_hinh():
    ten = ("Phân tích ca đầy đủ (không gán đa trị) — độ nhạy so với gán đa trị theo SAP: Mô hình Poisson đa biến — "
           "Tuổi và số thuốc")
    assert BH.ten_bang(ten) == "Phân tích ca đầy đủ (không gán đa trị): tuổi và số thuốc"


def test_so_do_luong_da_che_ve_dung_muc_tuyen_chon():
    assert all(BH._CHO_HINH[0][0].search(f"bieu-bang/{t}.png") for t in (
        "g6-so-do-luong", "g7-so-do-luong-cong-bo", "g6-so-do-thiet-ke"))
    assert not BH._CHO_HINH[0][0].search("bieu-bang/g6-mt1-cot-ktc.png")


def test_moi_ma_trong_day_pmid_deu_doi_duoc_thanh_so():
    assert BN._du_chu_pmid("nền (PMID 11111111, 22222222; 33333333) và 2026") == (
        "nền (PMID 11111111, PMID 22222222; PMID 33333333) và 2026")
    van = ("Nền đã rõ (theo hướng dẫn A, PMID 11111111, 22222222).\n\n## TÀI LIỆU THAM KHẢO\n\n"
           "[1] Bài A. 2024. PMID: 11111111\n[2] Bài B. 2025. PMID: 22222222\n")
    than = BN._danh_so_lai(van)[0].split("## TÀI LIỆU")[0]
    assert "[1]" in than and "[2]" in than and "22222222" not in than


@pytest.mark.parametrize("so, nhan, cau", [
    ("10", "Tuổi (năm) tại lượt khám đầu", "mỗi 10 năm tăng thêm của «Tuổi tại lượt khám đầu»."),
    ("2", "Số tháng dùng thuốc A", "mỗi 2 tháng tăng thêm của «Số tháng dùng thuốc A»."),
    ("5", "Điểm chất lượng (thang 0–100)", "mỗi 5 điểm tăng thêm của «Điểm chất lượng (thang 0–100)»."),
    ("5", "Chỉ số khối cơ thể (kg/m²)", "mỗi 5 kg/m² tăng thêm của «Chỉ số khối cơ thể».")])
def test_don_vi_phoi_nhiem_lay_o_giua_nhan(so, nhan, cau):
    for cua, dau in (("", " tính cho"), (" của mô hình tuyến tính", " của mô hình tuyến tính ứng với")):
        vao = f"Đơn vị phơi nhiễm{cua}: hiệu ứng cho mỗi {so} đơn vị «{nhan}»."
        assert BN._mot_kieu_viet(vao) == f"Ước lượng{dau} {cau}"


def test_diem_cat_cua_bien_da_chia_don_vi_doi_ve_don_vi_goc():
    van = ("Các điểm cắt chia nhóm theo phân vị (theo đơn vị ghi ở tên biến) — Thời gian mắc (đơn vị 5 năm): 1; 1,8; "
           "2,8. Số lượt khám: 3; 4")
    assert BN._mot_kieu_viet(van) == (
        "Các điểm cắt chia nhóm theo phân vị: Thời gian mắc (năm): 5; 9; 14. Số lượt khám: 3; 4")


def test_muc_tieu_danh_so_chi_khi_bai_co_liet_ke():
    van = "**Mục tiêu:** MT1: Mô tả tỷ lệ; MT2: Phân tích yếu tố.\n\nMô hình MT2 gồm bốn biến; MT2 là thăm dò."
    assert BN._muc_tieu_danh_so(van) == ("**Mục tiêu:** (1) mô tả tỷ lệ; (2) phân tích yếu tố.\n\nMô hình của mục "
                                         "tiêu 2 gồm bốn biến; mục tiêu 2 là thăm dò.")
    ten_rieng = "Thụ thể MT1 và MT2 của melatonin."
    assert BN._muc_tieu_danh_so(ten_rieng) == ten_rieng


def test_doan_thong_ke_dai_tach_theo_y_bai_ngan_giu_nguyen():
    dem = "chi tiết " * 300
    van = ("**Phân tích thống kê:**  \nPhân tích theo SAP. Phân tích độ nhạy: ĐN1 — định nghĩa khác; ĐN2 — dữ liệu "
           f"thiếu. Lý do: xem [7]; ĐN3 — dạng biến. Lý do: theo khuyến cáo [9]. Dữ liệu thiếu: gán đa trị {dem}. "
           "Ngưỡng ý nghĩa thống kê: 0,05.\n\nChỗ khác dẫn [7].")
    ra = BN.tach_doan_thong_ke(van).split("\n")
    assert "- ĐN1 — định nghĩa khác.  " in ra and "- ĐN2 — dữ liệu thiếu.  " in ra  # [7] còn dẫn ở chỗ khác
    assert "- ĐN3 — dạng biến. Lý do: theo khuyến cáo [9].  " in ra  # bỏ câu này thì mất tài liệu số 9
    assert "Ngưỡng ý nghĩa thống kê: 0,05.  " in ra and ra[-1] == "Chỗ khác dẫn [7]."
    ngan = van.replace(dem, "")
    assert BN.tach_doan_thong_ke(ngan) == ngan


def test_tieu_de_dam_mo_bang_chu_viet_tat_thi_viet_hoa_dau():
    assert VT.giai_nghia("**VIF cho mọi biến** (n = 385)\n\nBài dùng VIF.", {"VIF": "hệ số phóng đại phương sai"}) == (
        "**Hệ số phóng đại phương sai (VIF) cho mọi biến** (n = 385)\n\nBài dùng VIF.")
