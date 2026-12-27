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
import g7_quality_gate as G7Q  # noqa: E402
import quet_dien_sai_kieu as QDSK  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402
import the_le_tap_chi as TL  # noqa: E402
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
    assert ra == cau  # không kèm ô chờ: bài chỉ báo kết cục chính vẫn hoàn tất được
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


def test_khoi_chan_doan_noi_bien_nao_da_bo_vi_qua_thua():
    bo = {"tien_xu_ly": {"bien_thua": {"bo": ["hen"], "toi_thieu": 20}}}
    vif = "\n".join(G7._khoi_bs_vif({"n": 90, "vif": {"tuoi": 1.02}, "gvif": {}, "vif_tren_5": [], **bo}, {}, "G6_KD"))
    logit = "\n".join(G7._khoi_bs_chan_doan_logistic({
        "n": 90, "so_tham_so": 3, "tuyen_tinh": [{"bien": "tuoi", "p": 0.4}], "hieu_chuan": {"nhom": []}, **bo}, {},
        "G6_KD"))
    for s in (vif, logit):
        assert "Xử lý định trước: bỏ `hen` vì quá ít ca ở một mức" in s
    assert "Xử lý định trước" not in "\n".join(G7._khoi_bs_vif({"n": 90, "vif": {"tuoi": 1.02}}, {}, "G6_KD"))


# ───────────────────────── câu Kết quả của Tóm tắt lấy từ phân tích chính ─────────────────────────
CHO = "[CẦN KẾT QUẢ THẬT — không điền trước khi phân tích xong]"
THO = f"RR thô = 1,50 (95% CI 1,20–1,90), p < 0,001 {DOI}  "


def _hang(ten: str, khoa: str, so: float, p: float = 0.012, **them) -> dict:
    return {"variable": ten, khoa: so, "CI_95": [1.1, 1.8], "p": p, **them}


def _mo_hinh(khoi: str, khoa: str, *hang: dict) -> dict:
    return {"dac_ta_phan_tich": {"outcome": "y", "group": "g", "covariates": ["tuoi"]},
            khoi: {"model": "x", "n": 200, "results": [*(hang or [_hang("g", khoa, 1.4)]), _hang("tuoi", khoa, 1.01)]}}


@pytest.mark.parametrize("khoi, khoa, chinh, cot", [
    ("poisson_pr", "PR_adj", "poisson_pr", "PR"), ("multivariate", "OR_adj", "multivariate", "OR"),
    ("multiple_imputation", "OR_adj", "mi", "OR"), ("ordinal", "OR_adj", None, "OR")])
def test_tom_tat_lay_hang_phoi_nhiem_cua_mo_hinh_chinh_khong_lay_so_tho(khoi, khoa, chinh, cot):
    """Mục Kết quả in ước lượng thô rồi mới tới mô hình: bản sửa đầu lấy câu gặp trước tiên nên Tóm tắt báo số thô."""
    tt = _mo_hinh(khoi, khoa)
    loai = G7._loai_uoc_luong_chinh_g7(tt, chinh)
    ra = G7.ket_qua_tom_tat_g7({"s3": [THO], "chinh": loai, "bang_chinh": G7.hang_uoc_luong_chinh_g7(tt, loai)})
    assert ra == f"`g`: {cot} hiệu chỉnh = 1.4 (95% CI 1.1–1.8), p = 0.012 {DOI}"


def test_tom_tat_nhieu_muc_moi_muc_mot_ve_va_ty_le_cua_ket_cuc_dung_truoc():
    tt = _mo_hinh("multivariate", "OR_adj", _hang("g_2", "OR_adj", 1.4), _hang("g_3", "OR_adj", 2.5, p=0.00001))
    hang = G7.hien_so_g6(G7.hang_uoc_luong_chinh_g7(tt, "multivariate"))
    bang = [d.replace("`g_2`", "Nhóm: B so với A") for d in hang]
    ra = G7.ket_qua_tom_tat_g7({"chinh": "multivariate", "bang_chinh": bang,
                                "ty_le_chinh": [f"Tỷ lệ «Y»: 60/200 (30,0%; 95% CI 24,1–36,7%) {DOI}"]})
    assert ra == ("Tỷ lệ «Y»: 60/200 (30,0%; 95% CI 24,1–36,7%). Nhóm (B so với A): OR hiệu chỉnh = 1,4 (95% CI "
                  f"1,1–1,8), p = 0,012; `g_3`: OR hiệu chỉnh = 2,5 (95% CI 1,1–1,8), p < 0,0001 {DOI}")


@pytest.mark.parametrize("chinh, ra", [("cox", "HR = 0,80"), ("rd", "HR = 0,80"), (None, "HR = 0,80")])
def test_tom_tat_lay_cau_mang_nhan_phan_tich_chinh(chinh, ra):
    cox = f"Mô hình Cox ({G7.NHAN_UOC_LUONG_CHINH[0]}): HR = 0,80 (95% CI 0,60–1,00), p = 0,05 {DOI}  "
    assert ra in G7.ket_qua_tom_tat_g7({"s3": [THO, cox], "chinh": chinh})


def test_mo_hinh_chinh_chua_ra_so_thi_tom_tat_giu_o_cho_khong_lay_so_tho():
    for chinh in ("poisson_pr", "khong_ro", "ordinal"):
        assert G7.ket_qua_tom_tat_g7({"s3": [THO], "chinh": chinh}) == CHO
    assert G7.ket_qua_tom_tat_g7({"s3": [THO], "chinh": None}) == THO.strip()  # SAP không có mô hình: số thô là chính
    hong = _mo_hinh("multivariate", "OR_adj", {"variable": "g", "khong_hoi_tu": True})
    assert G7.ket_qua_tom_tat_g7({"s3": [THO], "chinh": "multivariate",
                                  "bang_chinh": G7.hang_uoc_luong_chinh_g7(hong, "multivariate")}) == CHO


CHINH = G7.NHAN_UOC_LUONG_CHINH[0]


def _dac_thu(loai: str, *cau: str) -> str:
    s3 = [f"{c} {DOI}  " for c in cau]
    return G7.ket_qua_tom_tat_g7({"s3": s3, "chinh": loai, "tom_tat_g6": {"loai_dac_thu": loai}})


@pytest.mark.parametrize("loai, cau", [
    ("mr", "Giả định biến công cụ: F trung bình 40,2; hệ số chặn MR-Egger 0,01 (95% CI -0,02–0,04; p = 0,4)"),
    ("du_bao", "C-statistic (AUC trong mẫu) = 0,72 (95% CI 0,68–0,76)"),   # chưa hiệu chỉnh lạc quan
    ("chan_doan", "AUC = 0,81 (95% CI 0,74–0,88)"),                        # kết quả chính là Se và Sp
    ("chuoi_thoi_gian", "Thay đổi mức ngay sau can thiệp 4,2 (95% CI 1,1–7,3)"),
    ("dong_thuan", f"Ước lượng chính — {CHINH}: độ chệch = 1,2 (95% CI 0,4–2,0)"),  # thiếu giới hạn đồng thuận
    ("giai_thua", f"Ước lượng chính — {CHINH} — hiệu ứng chính của yếu tố A: hiệu = -3,1 (95% CI -5,9–-0,3)"),
    ("gop", f"Ước lượng gộp — {CHINH}: RR = 0,82 (95% CI 0,70–0,96)"),   # thiếu số người tham gia (PRISMA)
    ("nhi_thuc_am", f"IRR — {CHINH}: 0,61 (95% CI 0,44–0,85)"),          # thiếu kết quả từng nhóm (CONSORT)
    ("do_lap", f"Chênh lệch tại 12 tuần — {CHINH}: -2,4 (95% CI -4,1–-0,7)")])
def test_thiet_ke_ma_mot_cau_khong_du_thi_tom_tat_giu_o_cho(loai, cau):
    """Soi 55 bài thử: mỗi loại này từng chép một câu đứng cạnh kết quả chính vào Tóm tắt."""
    assert _dac_thu(loai, cau) == CHO


def test_loai_dac_thu_du_mot_cau_thi_chep_cau_mang_nhan_chinh():
    phu, chinh = "Chỉ số lúc vào 0,31 (95% CI 0,25–0,37)", f"Hiệu hai tỷ lệ ghép cặp — {CHINH}: 0,14 (95% CI 0,05–0,23)"
    assert _dac_thu("truoc_sau", phu, chinh) == f"{chinh} {DOI}"
    assert _dac_thu("truoc_sau", phu) == CHO            # không có câu mang nhãn chính thì không lấy câu đứng cạnh
    for loai in G7._DAC_THU_DU_MOT_CAU:
        assert chinh in _dac_thu(loai, chinh), loai


@pytest.mark.parametrize("bien_the, giu_cho", [
    ("crossover", True), ("stepped_wedge", True), ("", False), ("pilot", False)])
def test_bien_the_co_tom_tat_rieng_thi_nguoi_viet_soan(bien_the, giu_cho):
    """Bắt chéo và bậc thang phải nêu số người, số cụm theo trình tự; hệ số của bài bắt chéo mang tên biến trình tự."""
    tt = _mo_hinh("multivariate", "OR_adj")
    kq = {"chinh": "multivariate", "bang_chinh": G7.hang_uoc_luong_chinh_g7(tt, "multivariate")}
    assert (G7.ket_qua_tom_tat_g7(kq, bien_the) == CHO) is giu_cho


@pytest.mark.parametrize("nhom, co", [
    ("Khỏi bệnh — nhóm A: 57/118 (48,3%); nhóm B: 40/120 (33,3%)", True),
    ("Điểm đau — nhóm Can thiệp: 3,1 ± 1,2; nhóm Chứng: 4,0 ± 1,3; nhóm Giả dược: 4,2 ± 1,1", True),
    ("Khỏi bệnh — nhóm A: 57/118 (48,3%)", False),                          # chỉ một nhóm
    ("| Khỏi bệnh — nhóm A: 57/118; nhóm B: 40/120 |", False),              # hàng của bảng
    ("Kết cục — nhóm A: chưa có; nhóm B: 40/120 (33,3%)", False),
    ("Kết cục — nhóm A: 57/118 (48,3%); nhóm B: chưa có", False)])
def test_tom_tat_neu_ket_qua_tung_nhom_truoc_uoc_luong_chinh(nhom, co):
    """CONSORT cho tóm tắt đòi kết quả của từng nhóm cùng cỡ hiệu ứng và độ chính xác."""
    kq = {"s3": [THO, f"{nhom} {DOI}  "], "chinh": None}
    assert G7.ket_qua_tom_tat_g7(kq) == (f"{nhom}. {THO.strip()}" if co else THO.strip())
    kq["s3"][1] = nhom                                                     # câu không mang nhãn đối chiếu với G6
    assert G7.ket_qua_tom_tat_g7(kq) == THO.strip()


def test_tom_tat_da_co_cau_ty_le_cua_ket_cuc_chinh_thi_khong_them_cau_tung_nhom():
    nhom, ty_le = "Khỏi bệnh — nhóm A: 57/118 (48,3%); nhóm B: 40/120 (33,3%)", "Tỷ lệ «Y»: 60/200 (30,0%)"
    ra = G7.ket_qua_tom_tat_g7({"s3": [f"{nhom} {DOI}", THO], "chinh": None, "ty_le_chinh": [f"{ty_le} {DOI}"]})
    assert ra == f"{ty_le}. {THO.strip()}"


@pytest.mark.parametrize("cau, co_so", [
    ("Gộp 30 người, KTC 95% theo t (bậc tự do số chu kỳ − 1)", False),
    ("Tần suất của 42 nguồn (n, %, KTC 95% Wilson), không gộp", False),
    ("RD = -0,04 (95% CI -0,11–0,02)", True), ("tỷ lệ thô kèm 95% CI Clopper–Pearson 39,0–69,1%", True),
    ("hiệu −3,3 mmHg (KTC 95% −6,1 đến −0,5)", True)])
def test_cau_ta_cach_tinh_khong_phai_la_ket_qua(cau, co_so):
    assert (G7.ket_qua_tom_tat_g7({"s3": [f"{cau} {DOI}"], "chinh": None}) != CHO) is co_so


@pytest.mark.parametrize("kieu", ["nhan_cu", "bon_phan", "mot_doan"])
def test_rut_gon_tom_tat_theo_gioi_han_tu_khong_bo_uoc_luong_chinh(kieu):
    """Bài vừa mô tả vừa phân tích: rút xuống giới hạn từ của tạp chí từng bỏ mất câu của mô hình chính."""
    ty_le = "Tỷ lệ “Y”: 60/200 = 30,0% (KTC 95% 24,1–36,7%)."
    chinh = "Thời gian tập, mỗi 10 phút: OR = 0,80 (KTC 95% 0,71–0,90), p < 0,001."
    tt = f"**Đặt vấn đề:** A. B.\n\n**Mục tiêu:** C.\n\n**Kết quả:** {ty_le} {chinh} Câu phụ.\n\n**Kết luận:** D."
    ra, bo = TL.rut_gon(tt, 5, kieu, lambda _t: frozenset())
    assert ty_le in ra and "OR = 0,80 (KTC 95% 0,71–0,90)" in ra and bo[-1] == "Câu phụ"
    nhom = "Khỏi bệnh — nhóm A: 57/118 (48,3%); nhóm B: 40/120 (33,3%)."   # kết quả từng nhóm rồi tới ước lượng chính
    hai, bo = TL.rut_gon(tt.replace(ty_le, nhom), 5, kieu, lambda _t: frozenset())
    assert nhom in hai and "OR = 0,80 (KTC 95% 0,71–0,90)" in hai and bo[-1] == "Câu phụ"
    mot, _bo = TL.rut_gon(tt.replace(ty_le, "Nhóm A giảm 3 ngày (KTC 95% 1–5)."), 5, kieu, lambda _t: frozenset())
    assert "OR = 0,80" not in mot and "giảm 3 ngày" in mot  # câu đầu đã là ước lượng chính


def test_loai_uoc_luong_chinh_khong_doan_khi_vai_chua_ro():
    co = _mo_hinh("multivariate", "OR_adj")
    khong_hiep_bien = co | {"dac_ta_phan_tich": {"group": "g", "covariates": []}}
    assert [G7._loai_uoc_luong_chinh_g7(tt, None) for tt in (
        co, khong_hiep_bien, {"survival": {"adjusted": {}}}, {"survival": {}}, {"ordinal": {}},
        {"ordinal": {}, "loai_dac_thu": "gop"}, {})] == ["khong_ro", None, "khong_ro", None, "ordinal", None, None]


# ───────────────────────── tên bảng, tên phân tích ─────────────────────────
def test_cau_dan_bang_khong_dung_o_dau_cham_trong_ngoac_kep():
    ten = "Mô hình chính thay “Câu 3. Có hút thuốc không?” bằng “Câu 4. Có uống rượu không?”"
    assert BH.doan_dau(f"{ten}; độ nhạy (n = 20)") == ten
    assert BH.doan_dau("Tỷ lệ theo «Tầng 1; tầng 2» (SAP 4). Ghi chú") == "Tỷ lệ theo «Tầng 1; tầng 2»"
    assert BH.dau_ngoai_ngoac("a “b; c”; d", "; ") == [8]


def test_ten_gon_van_noi_la_phan_tich_tham_do():
    nhan = " — _Phân tích thăm dò: giá trị p chưa hiệu chỉnh cho nhiều so sánh_"
    ten = ("Mô hình Poisson của số lần quay lại theo thời gian tập, hiệu chỉnh tuổi, giới, số thuốc đang dùng và số "
           "bệnh kèm; nhóm dưới 30 người chỉ mô tả")
    assert BH.ten_gon_pt(ten + nhan) == BH.ten_gon_pt(ten) + nhan and "chỉ mô tả" not in BH.ten_gon_pt(ten)


def test_cau_dan_bang_khong_viet_ket_qua_phan_tich_ket_qua():
    da: set = set()
    assert BH._cau_bang("4", "Gán đa trị: hồi quy Poisson", "", {}, da) == "Kết quả sau gán đa trị trình bày ở Bảng 4."
    assert da == {"Kết quả sau gán đa trị"}


# ───────────────────────── biến bị bỏ, mức bị gộp, đơn vị thật ─────────────────────────
NHAN2 = {"vl": {"nhan": "Việc làm", "ma": {"1": "Nông dân", "2": "Công nhân", "7": "Nội trợ", "8": "Sinh viên",
                                           "9": "Khác"}},
         "tap": {"nhan": "Thời gian tập (phút)"}, "ho": {"nhan": "Điểm hỗ trợ", "ma": {"1": "Thấp", "2": "Cao"}},
         "tuoi": NHAN["tuoi"], "gioi": NHAN["gioi"],
         "thu": {"nhan": "Thứ trong tuần", "ma": {"2": "Thứ Hai", "3": "Thứ Ba", "7": "Thứ Bảy"}}}


def test_nhat_ky_gop_muc_viet_thanh_cau_co_nhan():
    nk = ["gộp mức 8 (n = 3 < 50) vào 9", "gộp mức 7 (n = 40 < 50) vào 9", "gộp mức 9 (n < 50, đã gồm mức 7, 8) vào 1",
          "mức 2 còn n = 46 < 50, quy tắc không nêu mức nhận"]
    cau = G7._dong_tien_xu_ly_bs({"gop_muc": {"nhat_ky": nk}}, "vl")[0]
    assert G7.gan_ten_bien([cau], NHAN2) == [
        "Xử lý định trước: việc làm: gộp «Sinh viên» (n = 3) và «Nội trợ» (n = 40) vào «Khác» vì dưới 50 người, gộp "
        "«Khác» (đã gồm «Nội trợ», «Sinh viên») vào «Nông dân» vì dưới 50 người, «Công nhân» có 46 người, dưới mốc 50, "
        f"giữ riêng vì kế hoạch phân tích không nêu mức để gộp vào {DOI}  "]
    assert "ghi chú lạ" in G7._cau_gop_muc_g7("vl", ["ghi chú lạ"]) and G7._cau_gop_muc_g7("vl", []) == ""


def test_cau_bo_bien_noi_muc_nao_co_bao_nhieu_nguoi():
    bo = {"bo": ["gioi"], "toi_thieu": 20, "phan_bo": {"gioi": {"1": 16, "2": 300}}}
    cau = G7.gan_ten_bien(G7._dong_tien_xu_ly_bs({"bien_thua": bo}), NHAN2)[0]
    assert cau.startswith("Xử lý định trước: bỏ giới vì «Nam» chỉ có 16 người, dưới mốc 20 ")
    assert "vì quá ít ca ở một mức" in G7._dong_tien_xu_ly_bs({"bien_thua": {"bo": ["gioi"]}})[0]


@pytest.mark.parametrize("vao, ra", [
    ("hiệu ứng cho mỗi 10 đơn vị `tap`", "hiệu ứng cho mỗi 10 phút của thời gian tập"),
    ("OR cho MỖI 10 đơn vị «tap»", "OR cho MỖI 10 phút của thời gian tập"),
    ("`tuoi`, mỗi 1 đơn vị", "`tuoi`, mỗi 1 năm"), ("mỗi 2 đơn vị `ho`", "mỗi 2 mức của điểm hỗ trợ"),
    ("mỗi 5 đơn vị `la`", "mỗi 5 đơn vị `la`"), ("`la`, mỗi 3 đơn vị", "`la`, mỗi 3 đơn vị")])
def test_cau_noi_don_vi_that_cua_bien(vao, ra):
    assert G7._don_vi_trong_cau_g7(vao, NHAN2) == ra


def test_muc_khong_nguoi_nao_khong_lam_mat_muc_tham_chieu():
    """Khoa không khám Thứ Bảy: mức ấy không có trong bảng vì không có ai, không phải vì là mức tham chiếu."""
    bang = ["| Biến | OR | 95% CI | p |", "|---|---|---|---|", "| `thu_3` | 1,12 | 1,01–1,23 | 0,031 |"]
    tt = {"table1": {"rows": [
        {"variable": "thu", "type": "categorical", "gia_tri": {"Chung": "2.0: 60(50%); 3.0: 60(50%)"}},
        {"variable": "tuoi", "type": "continuous", "gia_tri": {"Chung": "50 (12)"}}]}}
    co = G7._muc_co_nguoi_g7(tt)
    assert co == {"thu": {"2", "3"}} and G7._muc_co_nguoi_g7(None) == {}
    assert G7.gan_ten_bien(bang, NHAN2, co_nguoi=co)[2].startswith("| Thứ trong tuần: Thứ Ba so với Thứ Hai |")
    assert G7.gan_ten_bien(bang, NHAN2)[2].startswith("| Thứ trong tuần: Thứ Ba |")


@pytest.mark.parametrize("vao, ra", [
    ("OR (mức 2 so với 1)", "OR (`gioi=2` so với `gioi=1`)"),
    ("chênh trung bình (mức 2 − 1)", "chênh trung bình (`gioi=2` trừ `gioi=1`)"),
    ("xác suất trội của mức 2 (AUC)", "xác suất trội của nhóm `gioi=2` (AUC)"), ("Spearman ρ", "Spearman ρ")])
def test_ten_co_hieu_ung_noi_muc_bang_nhan(vao, ra):
    assert G7._ten_hieu_ung_g7(vao, "gioi") == ra
    kb = {"ket_cuc": "y", "yeu_to": {"gioi": {"n": 50, "hieu_ung": {"ten": vao, "uoc_luong": 1.5, "ci_95": [1.1, 2.0]},
                                              "kiem_dinh": {"ten": "χ²", "p": 0.02}}}}
    assert f"; 0.02 | {ra}: 1.5" in next(d for d in G7._khoi_bs_don_bien(kb, {}, "G6") if d.startswith("| `gioi`"))


# ───────────────────────── giả định, hệ số của biến điều chỉnh, câu chữ ─────────────────────────
def test_p_cua_kiem_dinh_brant_duoc_bao_khi_sap_da_dinh_cach_lam():
    nguong = {"results": [{"variable": "g", "nguong": 2, "OR": 1.1}]}
    br = {"tong": {"p": 0.0009}, "canh_bao": ["cụm"]}
    cau = G7._dong_brant_g7(br, nguong, DOI)[0]
    assert "toàn mô hình: p = 0.0009; kiểm định này coi các quan sát là độc lập" in cau and cau.endswith(f"{DOI}  ")
    assert "độc lập" not in G7._dong_brant_g7({"tong": {"p": 0.4}}, nguong, DOI)[0]
    for khong in (None, {}, {"error": "x", **nguong}, {"results": []}):
        assert G7._dong_brant_g7(br, khong, DOI) == []  # SAP không định: giữ ô hỏi thống kê viên
    assert G7._dong_brant_g7({"tong": {}}, nguong, DOI) == []
    tt = _mo_hinh("ordinal", "OR_adj")
    tt["ordinal"].update(brant=br, or_tung_nguong={"results": [_hang("g", "OR_adj", 1.1) | {"nguong": 2}]})
    assert cau in G7._khoi_uoc_luong_g6(tt, "x.json")  # khối kết quả có in câu đó


def test_bang_bien_co_hiem_cung_chi_con_phoi_nhiem_khi_sap_cam():
    tt = G7.loc_phoi_nhiem_g6(_mo_hinh("bien_co_hiem", "OR_adj"))
    assert [r["variable"] for r in tt["bien_co_hiem"]["results"]] == ["g"] and tt["bien_dieu_chinh"] == ["tuoi"]


def test_he_so_thiet_ke_cum_khong_deu_viet_thanh_cau():
    vao = ("N = 200 với d = 0,05 Đã áp design effect cụm (DE=1+((CV²+1)m-1)×ICC, CV=0,14 — Rutterford 2015, PT "
           "(17)=1,39, m=20, ICC=0,02): n 200→278 (~14 cụm)")
    assert BN._mot_kieu_viet(vao) == (
        "N = 200 với d = 0,05. Hiệu chỉnh theo cụm với hệ số thiết kế (DE) bằng 1 + ((CV² + 1)m − 1) × ICC = 1,39, "
        "với CV = 0,14 (Rutterford 2015, phương trình 17), trong đó m = 20 người mỗi cụm và ICC = 0,02: số người tăng "
        "từ 200 lên 278, khoảng 14 cụm")


@pytest.mark.parametrize("cau, so_loi", [
    ("*Thang D: α = 0,581 < 0,7 [11]*  ", 0), ("Cronbach alpha = 0,81 ở thang chung.", 0),
    ("Độ nhất quán nội tại (α = 0,81).", 0), ("Cronbach alpha: thang A, α = 0,81; thang B, α = 0,75.", 0),
    ("Ngưỡng ý nghĩa: α = 0,01 (hai phía).", 1),
    ("Độ tin cậy đo bằng Cronbach alpha. Ngưỡng ý nghĩa α = 0,01.", 1),
    ("Thang đạt khi Cronbach alpha từ 0,7; ngưỡng ý nghĩa α = 0,01", 1),
    ("Cronbach alpha và kiểm định dùng α = 0,01 (hai phía)", 1)])
def test_he_so_tin_cay_cua_thang_do_khong_phai_muc_y_nghia(tmp_path, cau, so_loi):
    """Chỉ câu nói về thang đo mới được miễn: cùng đoạn mà mức ý nghĩa ghi sai thì vẫn báo."""
    (tmp_path / "G3_checkpoint.json").write_text('{"alpha": 0.05}', encoding="utf-8", newline="\n")
    assert len(G7Q.lech_alpha_g7(tmp_path, "X", cau)) == so_loi


# ───────────────────────── câu mô tả, giá trị p, cách tính nói một lần ─────────────────────────
def _tt_mo_ta(v: str) -> dict:
    return {"ty_le": [{"cot": "dat", "n": 30, "co": 12}], "dac_ta_phan_tich": {"ty_le": ["dat"], "vars": ["tuoi"]},
            "table1": {"tu_khai": True, "n_per_group": {"Tổng": 30}, "rows": [
                {"variable": "tuoi", "type": "continuous", "gia_tri": {"Tổng": v}, "n_thieu": 6}]}}


def test_cau_mo_ta_so_do_cung_so_chu_so_le_voi_bang_1():
    """«47 [37–57]» giữa câu dễ đọc nhầm là số trích dẫn nên viết bằng chữ; «47,00» cạnh «47» của Bảng 1 là hai kiểu."""
    cau = G7._dong_mo_ta_bien_g6(_tt_mo_ta("47.00 (37.00–57.00)"))[0]
    assert "`tuoi`: trung vị 47.00 (khoảng tứ phân vị 37.00–57.00; n = 30, trong đó 6 người thiếu số đo)" in cau
    assert BN._tron_cau_mo_ta("Mô tả tuổi: trung vị 47,00 (khoảng tứ phân vị 37,00–57,00; n = 30)") == (
        "Mô tả tuổi: trung vị 47 (khoảng tứ phân vị 37–57; n = 30)")
    assert BN._tron_cau_mo_ta("Mô tả chênh: trung vị −5,00 (khoảng tứ phân vị −28,00 đến 11,25; n = 30)") == (
        "Mô tả chênh: trung vị −5,00 (khoảng tứ phân vị −28,00 đến 11,25; n = 30)")
    assert BN._tron_cau_mo_ta("Mô tả huyết áp: 134,90 ± 12,30 (n = 30)") == "Mô tả huyết áp: 134,9 ± 12,3 (n = 30)"
    dong = "Mô tả tuổi: trung vị 47,00 (khoảng tứ phân vị 37,00–57,00; n = 30)"
    assert BN._tron_so(["## III. KẾT QUẢ", dong, "## IV. BÀN LUẬN", dong])[1::2] == [
        "Mô tả tuổi: trung vị 47 (khoảng tứ phân vị 37–57; n = 30)", dong]  # Bàn luận có thể trích số của bài khác
    tb = G7._dong_mo_ta_bien_g6(_tt_mo_ta("134.90 ± 12.30"))[0]
    assert "134.90 ± 12.30 (trung bình ± độ lệch chuẩn; n = 30" in tb


def test_gia_tri_p_trong_cot_ghep_cung_ba_chu_so():
    bang = ["| Yếu tố | Kiểm định; p |", "|---|---|", "| a | Spearman; 0,0013 |", "| b | Spearman; < 0,0001 |",
            "| c | Fisher; 0,0499 |", "| d | — |"]
    assert [d.split(" | ")[1].rstrip(" |") for d in BN._p_cua_ban_nop(bang)[2:]] == [
        "Spearman; 0,001", "Spearman; < 0,001", "Fisher; 0,0499", "—"]


def test_cach_tinh_khoang_tin_cay_cua_day_ty_le_noi_mot_lan():
    cach = ("Wilson score trên cỡ mẫu hiệu dụng n/DE × (z/t_{K−1})²; DE từ phương sai tuyến tính hoá theo cụm (chặn "
            "dưới 1); hiệu chỉnh bậc tự do theo Dean & Pagano 2015")
    ds = [f"Tỷ lệ “{x}”: 1/2 = 50,0% (KTC 95% 9,5–90,5%; {cach}).  " for x in "ABC"]
    ra = BN._cach_tinh_ktc_mot_lan(["x", *ds, "", *ds[:2]])
    assert ra[1:4] == [f"Tỷ lệ “{x}”: 1/2 = 50,0% (KTC 95% 9,5–90,5%).  " for x in "ABC"]
    assert ra[4].startswith("Khoảng tin cậy của các tỷ lệ trên: phương pháp Wilson trên cỡ mẫu hiệu dụng n/DE × "
                            "(z/t_{K−1})², DE từ phương sai") and ra[4].endswith("Dean & Pagano 2015.  ")
    assert ra[5:7] == ["", ra[1]] and ra[-1] == ra[4] and len(ra) == 9  # cách tính dài thì hai dòng cũng nói một lần
    ngan = [d.replace(cach, "Wilson score trên cỡ mẫu hiệu dụng của bài, có hiệu chỉnh cụm") for d in ds[:2]]
    assert BN._cach_tinh_ktc_mot_lan(ngan) == ngan
    khac = [ds[0], ds[1].replace("2015", "2016"), ds[2]]
    assert BN._cach_tinh_ktc_mot_lan(khac) == khac


# ───────────────────────── đối chiếu độ nhạy với phân tích chính ─────────────────────────
def _bs(ma: str, vai: str, *dong: dict) -> dict:
    """Phân tích SAP bổ sung ở chỉ mục G6: mỗi dòng một ước lượng."""
    return {"id": ma, "vai": vai, "mo_ta": f"tên {ma}", "trang_thai": "DA_CHAY",
            "uoc_luong": {"bo_sung": {"dong": list(dong)}}}


def _or(u: float, lo: float, hi: float, nhan: str = "OR chung hiệu chỉnh (mỗi 7,5 đơn vị)", **them) -> dict:
    return {"nhan": nhan, "kieu": "ty_so", "uoc_luong": u, "ci_95": [lo, hi], "p": 0.01, **them}


CHINH_BS = _bs("MT", "chinh", _or(0.7004, 0.6001, 0.8199))
DN_GAN = _bs("DN_gan", "do_nhay", _or(0.7004, 0.6001, 0.8199),
             _or(0.9512, 0.8801, 1.0279, "gán đa trị m = 20", phu=True, gan_da_tri=20))
DN_NGAU = _bs("DN_ngau", "do_nhay", _or(0.6903, 0.5904, 0.8102, "OR chung hiệu chỉnh (mỗi 7,5 đơn vị), hệ số chặn",
                                        thuoc_do="OR chung hiệu chỉnh (mỗi 7,5 đơn vị)"))
DN_NHOM = _bs("DN_nhom", "do_nhay", _or(0.81, 0.6, 1.1, "Q2 so với Q1", ve=False), _or(0.5, 0.3, 0.8, "Q3", ve=False))
DN_TY_LE = _bs("DN_ty_le", "do_nhay", {"nhan": "tỷ lệ", "kieu": "phan_tram", "uoc_luong": 0.6, "ci_95": [0.5, 0.7]})


def test_do_nhay_cua_phan_tich_bo_sung_cung_duoc_doi_chieu():
    """Mười phân tích độ nhạy loại này từng bị bỏ im: một phân tích đổi kết luận thì bài không nói ra."""
    dc = SPN.doi_chieu_do_nhay([], [CHINH_BS, DN_GAN, DN_NGAU, DN_NHOM, DN_TY_LE])
    assert (dc["tong"], dc["khac_dang"], [x["id"] for x in dc["khac"]]) == (2, 2, ["DN_gan"])
    assert dc["khac"][0]["do_nhay"] == {"thuoc_do": "OR", "mo_hinh": "Bổ sung", "co_p": True, "cap": "",
                                        "uoc_luong": 0.951, "ci_95": [0.88, 1.028], "don_vi": 7.5}
    assert dc["khac"][0]["chinh"]["don_vi"] == 7.5


def test_do_nhay_bo_sung_trung_phan_tich_chinh_khong_tinh():
    lap = _bs("DN_lap", "do_nhay", _or(0.70041, 0.60012, 0.81987))
    assert SPN.doi_chieu_do_nhay([], [CHINH_BS, lap]) == {"tong": 0, "khac": []}


@pytest.mark.parametrize("ds, co, khong", [
    ([DN_NGAU, DN_NHOM, DN_TY_LE], ["khoảng tin cậy của 1 phân tích độ nhạy có cùng dạng ước lượng cùng phía",
                                    "Còn 2 phân tích độ nhạy cho kết quả dạng khác"], ["cả 1", "đều"]),
    ([DN_NGAU, _bs("DN_hai", "do_nhay", _or(0.71, 0.61, 0.83))],
     ["khoảng tin cậy của cả 2 phân tích độ nhạy đều cùng phía"], ["có cùng dạng", "Còn "]),
    ([DN_GAN, DN_NGAU, DN_TY_LE], ["1/2 phân tích độ nhạy có cùng dạng ước lượng có khoảng tin cậy chứa giá trị",
                                   "OR cho mỗi mức tăng 7,5 = 0,951 (95% CI 0,88–1,028)",
                                   "Còn 1 phân tích độ nhạy cho kết quả dạng khác"], ["cùng phía"])])
def test_cau_doi_chieu_noi_ro_con_bao_nhieu_phan_tich_khong_so_duoc(ds, co, khong, tmp_path, monkeypatch):
    (tmp_path / G7.TEP_SAP_KET_QUA_G6).write_text(json.dumps({"phan_tich": [CHINH_BS, *ds]}), encoding="utf-8",
                                                  newline="\n")
    monkeypatch.setattr(G7, "_phan_tich_dac_ta_g7", lambda d: [])
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda d, s: {})
    cau = "".join(G7.cau_doi_chieu_do_nhay_g7(tmp_path, "DE_TAI", {}))
    assert all(x in cau for x in co) and not any(x in cau for x in khong)


def test_cau_han_che_do_nhay_noi_dung_mau_so(tmp_path, monkeypatch):
    (tmp_path / G7.TEP_SAP_KET_QUA_G6).write_text(json.dumps({"phan_tich": [CHINH_BS, DN_GAN, DN_NGAU, DN_TY_LE]}),
                                                  encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7, "_phan_tich_dac_ta_g7", lambda d: [])
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda d, s: {})
    cau = "".join(G7.han_che_do_nhay_g7(tmp_path, "DE_TAI"))
    assert "chưa vững: 1/2 phân tích độ nhạy có cùng dạng ước lượng, định trước, có khoảng tin cậy" in cau


# ───────────────────────── bảng trùng ─────────────────────────
TRONG_SO = ["| Cách tính | Tỷ lệ | KTC 95% |", "|---|---|---|", "| Có trọng số | 61,2% | 55,1–67,0% |",
            "| Không trọng số | 60,8% | 54,9–66,4% |"]


def _muc_bang(ten: str, bang: list[str]) -> list[str]:
    return [f"**{ten}** (n = 240)", "", "*tỷ lệ có và không có trọng số; n = 240:*", "", *bang, "",
            f"Câu của {ten}.", ""]


def test_bang_trung_tung_o_khong_in_lai():
    khac = [*TRONG_SO[:3], "| Không trọng số | 60,9% | 54,9–66,4% |"]
    ra = BN._danh_so_bang(["## III. KẾT QUẢ", "", *_muc_bang("Quy tắc trọng số", TRONG_SO),
                           *_muc_bang("Ước lượng theo thiết kế", TRONG_SO), *_muc_bang("Giới hạn", khac)])
    van = "\n".join(ra)
    assert van.count("| Có trọng số |") == 2 and van.count("| 60,8% |") == 1 and "| 60,9% |" in van
    assert "Tỷ lệ có và không có trọng số; n = 240: số liệu trùng với Bảng 1, không in lại." in van
    assert "*Bảng 2. Giới hạn" in van and "Bảng 3." not in van  # số bảng liền nhau
    assert all(f"Câu của {t}." in van for t in ("Quy tắc trọng số", "Ước lượng theo thiết kế", "Giới hạn"))


@pytest.mark.parametrize("bang", [
    ["| Mức | n |", "|---|---|", "| Có | 12 |", "| Không | 8 |"],      # số đếm nhỏ có thể giống nhau tình cờ
    [*TRONG_SO[:3]]])                                                  # một dòng: người đọc cần thấy số ngay tại chỗ
def test_bang_nho_giong_nhau_van_in(bang):
    van = "\n".join(BN._danh_so_bang(["## III. KẾT QUẢ", "", *_muc_bang("A", bang), *_muc_bang("B", bang)]))
    assert van.count(bang[2]) == 2 and "*Bảng 2. " in van


def test_bang_cung_so_nhung_khac_ten_van_in():
    ds = ["## III. KẾT QUẢ", "", *_muc_bang("A", TRONG_SO),
          *(d.replace("có và không có trọng số", "theo hai cách khác") for d in _muc_bang("B", TRONG_SO))]
    van = "\n".join(BN._danh_so_bang(ds))
    assert van.count("| Có trọng số |") == 2 and "không in lại" not in van


@pytest.mark.parametrize("mo_ta, con", [
    ("Mô hình chính thay điểm đau lúc nghỉ bằng điểm đau khi vận động (kế hoạch bản 2; đề cương mục 7)",
     "Mô hình chính thay điểm đau lúc nghỉ bằng điểm đau khi vận động"),
    ("Mô hình chính (bản 2; mục 7) trên người đủ dữ liệu; hiệu chỉnh cho tuổi, giới và thời gian mắc bệnh",
     "Mô hình chính (bản 2; mục 7) trên người đủ dữ liệu"),
    ("Mô hình chính; hiệu chỉnh cho tuổi, giới, thời gian mắc bệnh và số thuốc đang dùng", "Mô hình chính")])
def test_ten_hinh_khong_cat_giua_ngoac(mo_ta, con):
    d = G7.gon_chu_thich_hinh_g7([f"**Hình 3. {mo_ta} — Xác suất các mức (theo tháng)**"], {}, dai=40)
    assert d == [f"**Hình 3. {con} — Xác suất các mức (theo tháng)**"]


# ───────────────────────── lời khai của đề cương chép sang bài ─────────────────────────
@pytest.mark.parametrize("cau, ra", [
    ("câu hỏi ở Phụ lục B.3, đã thử trước", "câu hỏi ở Phụ lục B.3 của đề cương, đã thử trước"),
    ("cách đo (đề cương §4.2, Phụ lục B.3)", ""), ("cách đo ở Phụ lục B.3 đề cương", ""),
    ("theo đề cương, Phụ lục C", "")])
def test_phu_luc_co_so_muc_con_va_cum_da_noi_la_cua_de_cuong(cau, ra):
    """«Phụ lục B.3» từng thành «Phụ lục B của đề cương.3»."""
    assert G7._phu_luc_de_cuong_g7(cau) == (ra or cau)
    van = "{}\n\n## IV. BÀN LUẬN\n\nX.\n"
    assert not [x for x in QDSK.quet(van.format(ra or cau)) if "không có phụ lục đó" in x]


def test_dan_muc_con_cua_phu_luc_co_that_thi_khong_bao():
    van = "Xem Phụ lục B.3.\n\n## IV. BÀN LUẬN\n\nX.\n\n## PHỤ LỤC {}. BẢNG KIỂM\n\nX.\n"
    assert not [x for x in QDSK.quet(van.format("B")) if "không có phụ lục đó" in x]
    assert [x for x in QDSK.quet(van.format("A")) if "«Phụ lục B.3» nhưng không có phụ lục đó" in x]


@pytest.mark.parametrize("cau, ra", [
    ("Cách pha thuốc ở Bảng 3.2; ghi vào sổ.", "Cách pha thuốc ở Bảng 3.2 của đề cương; ghi vào sổ."),
    ("Cách đo ở Bảng 3.2–3.4.", "Cách đo ở Bảng 3.2–3.4 của đề cương."),
    ("Kết quả ở Bảng 3. Bảng 4 nêu tiếp.", ""), ("*Bảng 3.2. Tên bảng*", ""), ("| Nhóm (Bảng 3.2) | 5 |", ""),
    ("Cách đo (đề cương, Bảng 3.2) như cũ.", "")])
def test_so_bang_cua_de_cuong_duoc_noi_ro(cau, ra):
    """Bảng của bài đánh số liền; «Bảng 3.2» là số của đề cương, người đọc bài không có bảng đó."""
    assert G7.bo_dau_vet_noi_bo_g7(cau) == (ra or cau)


@pytest.mark.parametrize("cau, ra", [
    ("Cân nặng lúc vào viện (Bảng 3.2): Dưới 40", "Cân nặng lúc vào viện: Dưới 40"),
    ("Cách pha thuốc ở Bảng 3.2; ghi", "Cách pha thuốc ở Bảng 3.2 của đề cương; ghi"),
    ("Mô hình chính (đề cương (8)): hồi quy", "Mô hình chính: hồi quy"),
    ("Mô hình chính (SAP §8.2) và", "Mô hình chính và"),
    ("liều thấp hơn (đề cương, phần hạn chế)", ""), ("theo SAP (kế hoạch phân tích)", "")])
def test_ban_nop_khong_con_so_muc_cua_ke_hoach(cau, ra):
    assert BN._mot_kieu_viet(cau) == (ra or cau)


def test_bang_cua_de_cuong_khong_tinh_la_loi_nhac_bang_cua_bai():
    """«Bảng 3.2 của đề cương» từng được tính là đã nhắc Bảng 3, nên Bảng 3 của bài mất câu dẫn."""
    assert BH.duoc_nhac("ở Bảng 3.2 của đề cương") == set() and BH.duoc_nhac("ở Bảng 3.") == {"Bảng 3"}
    assert BH.duoc_nhac("Bảng 2 và 4.6") == {"Bảng 2"}
    assert BH.duoc_nhac("Bảng 2 đến 4") == {"Bảng 2", "Bảng 3", "Bảng 4"}


def test_moi_nguon_sai_lech_la_mot_cau():
    g1 = {"bias_controls": [{"sai_lech": "Sai lệch chọn mẫu", "chieu": "Người ở xa ít đến; mẫu thiên về người ở gần"},
                            {"sai_lech": "sai lệch nhớ lại", "chieu": "Ước lượng thấp hơn thực tế."}]}
    assert G7._sai_lech_chot_g7({}, g1) == ("Sai lệch chọn mẫu — người ở xa ít đến; mẫu thiên về người ở gần. Sai lệch "
                                            "nhớ lại — ước lượng thấp hơn thực tế")


@pytest.mark.parametrize("khoang_trong, so_nguon, ra", [
    ("Khoảng trống ở trẻ dưới 5 tuổi (chưa có bài nào) và về liều", 3,
     "Mặc dù đã có nghiên cứu trên thế giới[2], vẫn còn khoảng trống ở trẻ dưới 5 tuổi (chưa có bài nào) và về liều"),
    ("Khoảng trống ở trẻ dưới 5 tuổi (chưa có bài nào) và về liều", 0,
     "Vẫn còn khoảng trống ở trẻ dưới 5 tuổi (chưa có bài nào) và về liều"),
    ("Khoảng trống ở Việt Nam là thiếu số liệu", 3,
     "Mặc dù đã có nghiên cứu trên thế giới[2], khoảng trống ở Việt Nam là thiếu số liệu")])
def test_khoang_trong_khai_bang_cum_danh_tu_thi_viet_thanh_cau(khoang_trong, so_nguon, ra):
    assert G7.cau_khoang_trong_g7(khoang_trong, so_nguon, "[2]") == ra


# ───────────────────────── Tóm tắt và câu chữ của bản nộp ─────────────────────────
@pytest.mark.parametrize("dong, ra", [
    ("**Background:** Đã có hai thử nghiệm ở người lớn (doi:10.1234/abc.v1.55; doi:10.1234/abc.v2.7), và một ở trẻ em.",
     "**Background:** Đã có hai thử nghiệm ở người lớn, và một ở trẻ em."),
    ("**Background:** Một thử nghiệm (doi:10.1234/S01-67(20)30-5) cho kết quả khác.",
     "**Background:** Một thử nghiệm cho kết quả khác."),
    ("**Background:** Theo khảo sát trước (Nguyễn 2020, doi:10.1234/x.1).",
     "**Background:** Theo khảo sát trước (Nguyễn 2020)."),
    ("**Background:** Đã có hai khảo sát ([3]; https://doi.org/10.1234/x.1).", "**Background:** Đã có hai khảo sát."),
    ("**Registration:** OSF, doi:10.1234/OSF.IO/ABC", "**Registration:** OSF, doi:10.1234/OSF.IO/ABC")])
def test_tom_tat_ban_nop_khong_con_doi_tru_dong_dang_ky(dong, ra):
    assert BN._bo_trich_dan_tom_tat([dong]) == [ra]


@pytest.mark.parametrize("nhan, giu", [
    ("Người mắc hen từ đủ 18 tuổi khám tại phòng khám; Đã uống đủ bốn tuần thuốc; Biết đọc", [0, 1]),
    ("Từ đủ 18 tuổi trở lên; Đã uống đủ bốn tuần thuốc; Biết đọc", [1]),
    ("Người từ 18 tuổi trở lên; Đã uống đủ bốn tuần thuốc; Biết đọc", [1])])
def test_dong_doi_tuong_cua_tom_tat_luon_noi_quan_the(nhan, giu):
    """Rút Tóm tắt từng chỉ giữ tiêu chí gần tên bài nhất, dòng Đối tượng không còn nói người tham gia là ai."""
    chu = f"200 người được phân tích; tiêu chí nhận: {nhan}; tiêu chí loại: Có thai."
    m = TL._manh_doi_tuong("phuong_phap", chu, "", "Mức đau sau khi đã uống đủ bốn tuần thuốc", "")
    con = [x.chu for x in m if not x.bo and "người được phân tích" not in x.chu]
    assert con == [TL.QD.ha_chu_dau(nhan.split("; ")[i]) for i in giu]


@pytest.mark.parametrize("nhan", ["Từ đủ 18 tuổi trở lên", "Từ 18 tuổi trở lên", "Đủ 18 tuổi", "Tuổi ≥ 60"])
def test_tu_du_bao_nhieu_tuoi_la_tieu_chi_tuoi(nhan):
    m = TL._manh_doi_tuong("phuong_phap", f"tiêu chí nhận: {nhan}; Tăng huyết áp.", "", "", "")
    assert [x.bo for x in m] == ["chu_dan", "tuoi", ""]


def test_ty_le_khong_phai_cua_benh_thi_khong_goi_la_hien_mac():
    van = "Công thức một tỷ lệ: tỷ lệ hiện mắc ước lượng p = 0,50.\nMục tiêu: tỷ lệ {}."
    assert "một tỷ lệ: tỷ lệ ước tính p = 0,50" in BN._ty_le_dung_ten(van.format("uống đủ thuốc"))
    assert BN._ty_le_dung_ten(van.format("hiện mắc hen")) == van.format("hiện mắc hen")


def test_chu_dam_nhan_manh_giua_cau_khong_vao_ban_nop():
    van = ("**Phân tích:** hồi quy **bậc thang**, báo **mỗi 5 năm**.\n- **Mục a:** chữ **đậm**\n"
           "| **x** | a |\n**Bảng 1. Tên** (n = 5)")
    assert BN._bo_dam_giua_cau(van) == ("**Phân tích:** hồi quy bậc thang, báo mỗi 5 năm.\n- **Mục a:** chữ đậm\n"
                                        "| **x** | a |\n**Bảng 1. Tên** (n = 5)")


@pytest.mark.parametrize("dong, ra", [
    ("*Hướng thời gian:* thu thập tiến cứu.", "*Hướng thời gian:* Thu thập tiến cứu."),
    ("**Mô hình thô:**  \nhồi quy tuyến tính.", "**Mô hình thô:**  \nHồi quy tuyến tính."),
    ("**Từ khoá:** đau lưng; tuổi già", ""), ("*Hệ số:* β = 0,3", ""), ("*Thận:* eGFR giảm", ""),
    ("*Ghi chú* chữ thường", "")])
def test_loi_van_sau_nhan_mo_bang_chu_hoa(dong, ra):
    assert BN._hoa_sau_nhan(dong) == (ra or dong)


def test_ban_sach_di_qua_cac_buoc_don_chu(tmp_path, monkeypatch):
    """Nối dây: các bước trên nằm trong đường dựng bản gửi tạp chí, không chỉ đúng khi gọi riêng."""
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda *_a: {})
    monkeypatch.setattr(G7, "mat_na_g7", lambda *_a: {"quy_tac": {"trang_thai": "KHONG"}})
    monkeypatch.setattr(BN, "_nhom_cua", lambda *_a: {})
    van = ("## TIÊU ĐỀ\n\nMột bài\n\n## TÓM TẮT\n\n**Background:** Đã có khảo sát (doi:10.1234/x.1).\n\n"
           "## II. PHƯƠNG PHÁP\n\n*Cỡ mẫu:* theo tỷ lệ hiện mắc ước lượng p = 0,50, dùng **một** công thức.\n\n"
           "## III. KẾT QUẢ\n\nCó 12 người.\n")
    sach, _ = BN.ban_sach(van, tmp_path, "X", the_le=False)
    assert "Đã có khảo sát." in sach
    assert "*Cỡ mẫu:* Theo tỷ lệ ước tính p = 0,50, dùng một công thức." in sach
