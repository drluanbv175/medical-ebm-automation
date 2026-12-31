# -*- coding: utf-8 -*-
"""30/12/2026: hai người chấm độc lập đọc bản thảo G7, tệp gửi tạp chí, phiếu G8 và tờ G9 của ba đề tài giả lập. Mỗi
phép thử giữ một điểm đã sửa: câu máy in phải đúng với chính đề tài, điều hứa mà chưa làm phải khai, ô bảng kiểm chỉ
tích khi đo được."""
from __future__ import annotations

import dataclasses
import json
import re
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import ban_nop_g7 as BN  # noqa: E402
import dien_giai_ket_qua as DG  # noqa: E402
import gia_lap_ho_so_sau_g6 as GLH  # noqa: E402
import gia_lap_kich_ban_them as GLT  # noqa: E402
import md2docx_vn as M2D  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_g8_auto as G8  # noqa: E402
import run_g9_auto as G9  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402

THEO_DOI = {"moc": {"so": 3, "don_vi": "năm"}, "cot": "thoi_gian", "don_vi": "tháng", "moc_theo_don_vi": 36.0,
            "n": 400, "so_bien_co": 40, "khong_bien_co_du_moc": 10, "khong_bien_co_chua_toi_moc": 350,
            "pct_chua_toi_moc": 87.5, "trung_vi_theo_doi": 21.0, "du_moc": False,
            "ty_suat": {"don_vi": "100 người–năm", "nhom": {
                "0": {"so_bien_co": 15, "nguoi_nam": 350.0, "ty_suat": 4.29, "CI_95": [2.4, 7.07]},
                "1": {"so_bien_co": 25, "nguoi_nam": 340.0, "ty_suat": 7.35, "CI_95": [4.76, 10.85]}}}}


def _ghi(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


# ── 1: theo dõi chưa tới mốc ──────────────────────────────────────────────────────────────────────────────────────
def test_theo_doi_chua_toi_moc_noi_that_va_co_ty_suat():
    van = "\n".join(G7._dong_ty_suat_g7({"theo_doi_toi_moc": THEO_DOI}))
    assert "350" in van and "không phải nguy cơ 3 năm" in van and "trung vị 21.0 tháng" in van
    assert "4.29" in van and "7.35" in van  # số chép đúng tệp G6
    han = " ".join(G7.han_che_theo_doi_ngan_g7({"theo_doi_toi_moc": THEO_DOI}, {}, {}))
    assert "350" in han


@pytest.mark.parametrize("td", [None, {}, {**THEO_DOI, "du_moc": True}, {**THEO_DOI, "khong_bien_co_chua_toi_moc": 0}])
def test_ho_so_cu_hoac_theo_doi_du_thi_khong_noi_gi(td):
    tt = {} if td is None else {"theo_doi_toi_moc": td}
    assert G7.theo_doi_chua_toi_moc_g7(tt) == {} and G7._dong_ty_suat_g7(tt) == []


def test_loi_ban_quy_ra_so_nguoi_can_dung_thi_nhac():
    tt = {"theo_doi_toi_moc": THEO_DOI}
    ra = G7.nhac_loi_ban_theo_doi_g7(tt, "Hiệu số nguy cơ tuyệt đối 2,6 điểm phần trăm trong 3 năm, NNH 39.")
    assert len(ra) == 1 and ra[0].startswith("> ") and "NNH" in ra[0] and "[CẦN" not in ra[0]
    assert G7.nhac_loi_ban_theo_doi_g7(tt, "Liên quan có ý nghĩa thống kê.") == []
    assert G7.nhac_loi_ban_theo_doi_g7({}, "NNH 39") == []


# ── 2, 3, 4: khai điều kế hoạch hứa mà chưa làm ───────────────────────────────────────────────────────────────────
def _ho_so_lech(tmp_path, monkeypatch, tt, chi_muc, gia_dinh="kiểm VIF, dạng tuyến tính của tuổi", cheo="Stata"):
    import hop_dong_sap as HD

    _ghi(tmp_path / "study_meta.json", {"gate_params": {"G1": {"estimand": {
        "intercurrent_events_strategy": "Tử vong trước gãy xương: biến cố cạnh tranh"}}}})
    _ghi(tmp_path / G7.TEP_SAP_KET_QUA_G6, chi_muc)
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda _p: {"hop_le": True, "tom_tat": tt})
    monkeypatch.setattr(G7, "_hop_dong_sap", lambda *_a: {})
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda *_a: {"gia_dinh_mo_hinh": gia_dinh, "du_lieu_thieu": "gán đa trị"})
    monkeypatch.setattr(HD, "nhan_tho", lambda *_a, **_k: cheo)
    return G7.cac_lech_ke_hoach_g7(tmp_path, "S")


def test_khai_du_bon_dieu_ke_hoach_chua_lam(tmp_path, monkeypatch):
    ra = "; ".join(_ho_so_lech(tmp_path, monkeypatch, {"poisson_pr": {"results": []}, "theo_doi_toi_moc": THEO_DOI},
                               {"phan_tich": [{"vai": "chinh", "kiem_cheo": "CHUA_DO"}]}))
    assert "biến cố cạnh tranh" in ra and "ngừng theo dõi trước mốc" in ra
    assert "phần mềm thứ hai" in ra and "tuyến tính" in ra


def test_da_lam_thi_khong_khai_la_chua(tmp_path, monkeypatch):
    tt = {"poisson_pr": {"tuyen_tinh": {"phep_kiem": "thêm số hạng bình phương", "bien": [{"bien": "tuoi", "p": 0.4}]}},
          "canh_tranh": {"sHR": 1.2}}
    assert _ho_so_lech(tmp_path, monkeypatch, tt, {"phan_tich": [], "kiem_cheo_tom": {"trang_thai": "da_do"}}) == []


# ── 5: điểm mạnh theo đúng thứ tự ngày ───────────────────────────────────────────────────────────────────────────
def test_thu_tu_ngay_do_tren_ho_so(tmp_path):
    assert G7.thu_tu_ngay_g7(tmp_path, "2026-12-30") == {}  # không biết ngày thu thập thì không nói
    _ghi(tmp_path / "study_meta.json", {"gate_params": {"G5": {"thoi_gian_thu_thap": {
        "tu": "2026-11-01", "den": "2026-11-30"}}}})
    _ghi(tmp_path / "G3_checkpoint.json", {"run_date": "2026-12-30"})
    ra = G7.thu_tu_ngay_g7(tmp_path, "2026-12-30T09:12:25+00:00")
    assert ra["sap_sau_thu_thap"] is True and ra["co_mau_truoc"] is False
    _ghi(tmp_path / "G3_checkpoint.json", {"run_date": "2026-10-01"})
    ra = G7.thu_tu_ngay_g7(tmp_path, "2026-10-15")
    assert ra["sap_sau_thu_thap"] is False and ra["co_mau_truoc"] is True


# ── 7, 8, 9: câu mở không suy từ số bản ghi ──────────────────────────────────────────────────────────────────────
def test_cau_mo_chi_la_loi_khoang_trong_da_chot():
    cau = G7.cau_khoang_trong_g7("chưa có số liệu ở người Việt Nam ngoại trú.")
    assert cau.startswith("Chưa có số liệu") and "bằng chứng đáng kể" not in cau and "[" not in cau
    assert "bằng chứng đáng kể trên thế giới" not in re.sub(
        r'"""[\s\S]*?"""|#.*', "", Path(G7.__file__).read_text(encoding="utf-8"))


# ── 10: bằng chứng chủ nhiệm đã khai ─────────────────────────────────────────────────────────────────────────────
def test_bang_chung_da_khai_vao_ban_luan_nguyen_van(tmp_path):
    khai = "Phân tích gộp 16 thử nghiệm ghi nhận tin nhắn tăng tuân thủ (PMID 26831740)"
    _ghi(tmp_path / "study_meta.json", {"gate_params": {"G1": {"evidence_summary": khai}}})
    assert khai[1:] in G7.bang_chung_da_khai_g7(tmp_path)
    assert G7.bang_chung_da_khai_g7(tmp_path, "Theo Thakkar (PMID 26831740) …") == ""  # lời bàn đã dẫn thì không lặp
    _ghi(tmp_path / "study_meta.json", {"gate_params": {"G1": {"evidence_summary": "Có nhiều bằng chứng"}}})
    assert G7.bang_chung_da_khai_g7(tmp_path) == ""  # không nguồn thì không in


# ── 11: tuân thủ từng nhóm, và cổng so số nhận đúng các số ấy ─────────────────────────────────────────────────────
def _ho_so_tuan_thu(d: Path):
    _ghi(d / "G6_analysis_summary.json", {"primary_outcome": {"groups": ["0", "1"], "group_0": {"n": 109},
                                                              "group_1": {"n": 109}}})
    ten = "G6_DN_theo_de_cuong_analysis_summary.json"
    _ghi(d / ten, {"primary_outcome": {"groups": ["0", "1"], "group_0": {"n": 94}, "group_1": {"n": 81}}})
    _ghi(d / G7.TEP_SAP_KET_QUA_G6, {"phan_tich": [
        {"id": "DN_theo_de_cuong", "vai": "do_nhay", "trang_thai": "DA_CHAY", "gate": "G6_DN_theo_de_cuong",
         "mo_ta": "Phân tích theo đề cương (per-protocol): tuân thủ ≥ 80%"}]})


def test_tuan_thu_theo_nhom_va_bo_so_so(tmp_path):
    import khop_so_ban_thao as KS

    _ho_so_tuan_thu(tmp_path)
    so = G7.so_tuan_thu_theo_nhom_g7(tmp_path)
    assert [(tu, mau) for _m, tu, mau in so] == [(94, 109), (81, 109)]
    assert [dataclasses.astuple(b)[0][:2] for b in KS._so_tuan_thu(tmp_path)] == [(94, 109), (81, 109)]


# ── 12, 23: tệp gửi đi ───────────────────────────────────────────────────────────────────────────────────────────
def test_phan_tich_cung_ket_qua_khong_ke_la_ngoai_bang():
    a = "Nhóm chứng: 10/50\nRR = 1,2 (95% CI 0,9–1,6)"
    assert BN._cung_so(a + "\nTheo giới tính, tỷ lệ gần nhau.", a) and not BN._cung_so(a, "RR = 1,3") and \
        not BN._cung_so("", "")


def test_tep_bo_sung_cung_ten_bai_va_noi_danh_muc_nao():
    ra = BN._dau_tep_bo_sung("# Tỷ lệ kiểm soát huyết áp\n\nThân bài", "**Bài:** TỶ LỆ KIỂM SOÁT\n\nTheo tài liệu [7].")
    assert "**Bài:** Tỷ lệ kiểm soát huyết áp" in ra and "danh mục tài liệu tham khảo của bài chính" in ra
    assert "danh mục" not in BN._dau_tep_bo_sung("# A\n", "**Bài:** a\n\nKhông dẫn tài liệu.")


# ── 14: cảnh báo của hệ không nằm trong bài gửi tạp chí ──────────────────────────────────────────────────────────
@pytest.mark.parametrize("ban_gui,co", [(True, False), (False, True)])
def test_canh_bao_dinh_dang_ra_tep_rieng(tmp_path, ban_gui, co):
    import docx

    hs = M2D.resolve_journal_profile("Tạp chí Y học Việt Nam")
    ra = tmp_path / "a.docx"
    M2D.markdown_to_docx("# Tên bài\n\nNội dung.\n", ra, journal_profile=hs, ban_gui=ban_gui)
    assert ("CẦN XÁC MINH" in "\n".join(p.text for p in docx.Document(str(ra)).paragraphs)) is co
    loi = BN._ghi_luu_y_dinh_dang(tmp_path, "S", "Tạp chí Y học Việt Nam")
    assert "XÁC MINH" in loi and loi in (tmp_path / "G7_LUU_Y_DINH_DANG_S.md").read_text(encoding="utf-8")


# ── 16, 9 (thống kê), 22 (thống kê) ──────────────────────────────────────────────────────────────────────────────
def test_nnt_kem_khoang_tin_cay():
    tt = {"primary_outcome": {"nnt": 6, "nnt_ci_95": [3.2, 18.5], "nnt_tu": "tho"}}
    s3 = ["Kết cục", "Hiệu số nguy cơ thô: RD = 0,1835", "p = 0,01"]
    ra = G7.chen_nnt_g7(list(s3), tt, "rct")
    assert any("NNT" in d and "6 (95% CI 3,2–18,5)" in d for d in ra), ra
    assert G7.chen_nnt_g7(list(s3), tt, "cross_sectional") == s3
    assert G7.chen_nnt_g7(list(s3), {"primary_outcome": {"nnt": 6}}, "rct") == s3  # không khoảng tin cậy thì không in


def test_cot_tho_chi_khi_du_moi_hang():
    kq = [{"variable": "nhom", "PR_adj": 1.4}, {"variable": "tuoi", "PR_adj": 1.0}]
    tho = [{"variable": "nhom", "PR": 1.39, "CI_95": [1.09, 1.77]},
           {"variable": "tuoi", "PR": 0.99, "CI_95": [0.98, 1.0]}]
    du = G7._cot_tho_g6({"tho": tho}, kq, "RR hiệu chỉnh")
    assert set(du) == {"nhom", "tuoi"} and "1.39" in du["nhom"].replace(",", ".")
    assert G7._cot_tho_g6({"tho": tho[:1]}, kq, "RR hiệu chỉnh") == {} and G7._cot_tho_g6({}, kq, "RR hiệu chỉnh") == {}


def test_do_nhay_noi_du_phan_tich_con_lai():
    pt = [{"id": "C", "vai": "chinh", "trang_thai": "DA_CHAY", "uoc_luong": {"RR": 1.3}},
          {"id": "D1", "vai": "do_nhay", "trang_thai": "DA_CHAY", "uoc_luong": {"RR": 1.3}},
          {"id": "D2", "vai": "do_nhay", "trang_thai": "DA_CHAY", "uoc_luong": {"RR": 1.5}}]
    assert G7._do_nhay_chua_ke_g7({"phan_tich": pt}, 1) and G7._do_nhay_chua_ke_g7({"phan_tich": pt}, 2) == ""


# ── 6: độ lớn viết bằng chữ ──────────────────────────────────────────────────────────────────────────────────────
def test_mot_phan_ba_khong_khop_tang_29_phan_tram():
    assert DG.do_lon_viet_sai("Tăng nguy cơ tương đối khoảng một phần ba", [1.287])
    assert not DG.do_lon_viet_sai("Tăng nguy cơ tương đối khoảng một phần ba", [1.33])


@pytest.mark.parametrize("du_moc", [None, True, False])
def test_dien_giai_khong_doi_nnh_khi_theo_doi_chua_toi_moc(tmp_path, du_moc):
    """Bộ kiểm từng đòi NNH ở mọi bài có khoảng tin cậy không chứa 0, kể cả khi 89% người chưa được theo dõi đủ."""
    tom = {"primary_outcome": {"outcome_type": "binary", "risk_diff_ci_95": [0.007, 0.044], "nnt": 39}}
    if du_moc is not None:
        tom["theo_doi_toi_moc"] = {"du_moc": du_moc}
    _ghi(tmp_path / "G6_analysis_summary.json", tom)
    _ghi(tmp_path / "study_meta.json", {"study_design_code": "cohort", "design_code": "cohort"})

    def loi(van):
        return [x for x in DG.kiem_y_nghia_lam_sang(tmp_path, van, None, "cohort") if "NNT/NNH" in x]

    co, khong = loi("Số người phơi nhiễm để thêm một ca (NNH) 39."), loi("Dùng tỷ suất.")
    assert (len(co), len(khong)) == ((1, 0) if du_moc is False else (0, 1))


def test_loi_ho_so_thuan_tap_khong_quy_ra_nguy_co_ba_nam():
    van = json.dumps([GLT._DIEN_GIAI_THUAN_TAP["muc_2"], [d["y_nghia"] for d in GLT._DIEN_GIAI_THUAN_TAP["bang"]],
                      GLT._TRA_LOI_G7_THUAN_TAP], ensure_ascii=False)
    assert "một phần ba" not in van and "{nnh}" not in van and "NNH" not in van and "nguy cơ gãy xương 3 năm" not in van


def test_loi_phan_bien_gia_lap_khop_bai_that():
    van = (TOOLS / "gia_lap_ho_so_sau_g6.py").read_text(encoding="utf-8") + json.dumps(
        GLT._PHAN_BIEN_THUAN_TAP, ensure_ascii=False)
    assert "máy tách từng chữ" not in van and "SAP §9 chưa khai cụ thể" not in van
    assert "sơ đồ dòng người tham gia" not in GLT._PHAN_BIEN_THUAN_TAP["checklist_thieu"]
    assert GLH.TAP_CHI


# ── 13: K18 không tích mục mới báo cáo một phần, và không giữ cổng vì điều đó ────────────────────────────────────
def _bai(pp: str, kq: str) -> str:
    return f"## TÓM TẮT\nTóm tắt.\n\n## I. GIỚI THIỆU\nMở.\n\n## II. PHƯƠNG PHÁP\n{pp}\n\n## III. KẾT QUẢ\n{kq}\n\n" \
           "## IV. BÀN LUẬN\nBàn.\n\n## V. KẾT LUẬN\nKết.\n"


BANG_1 = ("*Bảng 1. Đặc điểm nền người tham gia (N = 218)*\nSố người theo nhóm: chứng: 109; can thiệp: 109\n\n"
          "| Biến | Chứng (N=109) | Can thiệp (N=109) |\n|---|---|---|\n| Tuổi (năm) | 63 | 66 |\n"
          "| Giới: Nữ | 38 | 32 |\n{}"
          "\n**Bảng 2**\n\n| Biến | RR |\n|---|---|\n| Nhóm phân bổ | 1,4 |\n")
HAI = "Biến cố bất lợi: nhóm chứng 8/109 (7,3%), nhóm can thiệp 10/109 (9,2%)."


def _k18(pp, kq, thiet_ke, ma):
    r = TB.doi_chieu_ban_thao(_bai(pp, kq), thiet_ke, co_so_lieu=True)
    return next(x for x in r["ket_qua"] if x.ma == ma and x.chuan in ("CONSORT 2025", "STROBE 2007"))


@pytest.mark.parametrize("them,tt", [("", "canh_bao"), ("| Huyết áp tâm thu (mmHg) | 150 | 151 |\n", "dat"),
                                     ("| Biến chứng đái tháo đường | 3 | 4 |\n", "dat")])
def test_consort_25_can_dac_diem_lam_sang(them, tt):
    r = _k18("Phương pháp.", BANG_1.format(them), "rct", "25")
    assert r.trang_thai == tt, r
    if tt == "canh_bao":
        assert "nhân khẩu" in r.thieu[0]
        dau, chu = G7.o_trang_thai_k18([r])
        assert dau != G7.DAU_DAT_K18 and chu.startswith("Mới báo cáo một phần")
        assert "khuyến nghị" not in G7._o_noi_bao_cao(r) and "một phần" in G7._o_noi_bao_cao(r)


@pytest.mark.parametrize("pp,kq,tt", [
    ("Phân độ nhẹ, vừa, nặng; đánh giá liên quan với tin nhắn.", HAI, "canh_bao"),
    ("Ghi phiếu biến cố.", HAI, "dat"),
    ("Phân độ nhẹ, vừa, nặng; đánh giá liên quan với tin nhắn.",
     HAI + "\n\nTrong 18 biến cố có 12 biến cố nhẹ, 5 vừa, 1 nặng; 2 biến cố liên quan với tin nhắn.", "dat"),
])
def test_consort_27_bao_du_dieu_da_hua(pp, kq, tt):
    assert _k18(pp, kq, "rct", "27").trang_thai == tt


def test_strobe_16a_va_8():
    chung = "Mô hình đa biến: RR hiệu chỉnh theo tuổi, giới 1,29 (KTC 95% 1,08–1,54). Hiệu số nguy cơ thô 0,03."
    pp = "Mục tiêu: phân tích yếu tố liên quan tới gãy xương."
    r = _k18(pp, chung, "cohort", "16a")
    assert r.trang_thai in ("canh_bao", "khong_ap_dung")
    if r.trang_thai == "canh_bao":
        assert _k18(pp, chung + " RR thô 1,31.", "cohort", "16a").trang_thai == "dat"
    bt = TB.tach_ban_thao(_bai("Nguồn: phiếu. Đo huyết áp hai lần bằng máy đã hiệu chuẩn.", "x"))
    assert "tư thế" in TB._mot_phan_do_luong(bt) and "dụng cụ" not in TB._mot_phan_do_luong(bt)
    bt = TB.tach_ban_thao(_bai("Đo huyết áp bằng máy đã hiệu chuẩn, ngồi nghỉ 5 phút.", "x"))
    assert TB._mot_phan_do_luong(bt) is None
    assert TB._mot_phan_do_luong(TB.tach_ban_thao(_bai("Trích hồ sơ bệnh án.", "x"))) is None


# ── 15: phiếu trước khi nộp (G8) đo thật ─────────────────────────────────────────────────────────────────────────
def _bai_g8(tieu_de="Hiệu quả của tin nhắn: thử nghiệm ngẫu nhiên có đối chứng", tac_gia="BS. A · ThS. B",
            ma="A: 0000-0001-2345-6789\nB: 0000-0002-2345-678X", so_tu=200):
    return (f"# G7\n\n## TIÊU ĐỀ\n\n{tieu_de}\n\n## TÁC GIẢ\n\n{tac_gia}\n{ma}\n\n## TÓM TẮT  *(150–300 từ)*\n\n"
            f"{'từ ' * so_tu}\n**Keywords:** một; hai\n\n## I. GIỚI THIỆU\nMở.\n")


@pytest.mark.parametrize("sua,muc_hong", [
    ({}, None), ({"tieu_de": "Hiệu quả của tin nhắn " * 8 + "thử nghiệm ngẫu nhiên"}, "Tieu de"),
    ({"tieu_de": "Hiệu quả của tin nhắn nhắc uống thuốc"}, "Tieu de"), ({"so_tu": 300}, "Tom tat"),
    ({"ma": "[CẦN ORCID]"}, "Danh sach"), ({"ma": "A: 0000-0001-2345-6789"}, "Danh sach")])
def test_g8_trinh_bay_do_tren_bai(tmp_path, sua, muc_hong):
    _ghi(tmp_path / "G7_A8_MANUSCRIPT_S.md", _bai_g8(**sua))
    gates = {f"G{i}": {"_file_exists": True} for i in range(8)}
    gates["G7"]["_g7_song_pass"] = True
    bao = G8.build_presubmission_checklist(
        {"n_pass": 8, "n_total": 8}, {"standard_name": "CONSORT", "score_pct": 80, "checked": 18, "total": 22},
        {"passed_count": 4}, gates, [], study="S", out_dir=tmp_path)
    for it in bao["items"]:
        if it["description"].startswith(("Tieu de", "Tom tat", "Danh sach tac gia")):
            assert it["passed"] is not bool(muc_hong and it["description"].startswith(muc_hong)), it
            assert "Do duoc" in it["note"] or "chua do" in it["note"]


@pytest.mark.parametrize("kiem,dat", [
    ([{"ten": "VIF", "ket_qua": "dat"}], True),
    ([{"ten": "VIF", "ket_qua": "dat"}, {"ten": "PH", "ket_qua": "chua_do"}], False),
    ([{"ten": "không mô hình", "ket_qua": "khong_ap_dung"}], True), ([], False), (None, False)])
def test_g8_gia_dinh_do_tu_ket_qua(tmp_path, monkeypatch, kiem, dat):
    monkeypatch.setattr(G7, "cac_lech_ke_hoach_g7", lambda *_a: [])
    if kiem is not None:
        _ghi(tmp_path / "G6_SAP_ket_qua.json", {"gia_dinh": {"kiem": kiem}})
    assert G8.do_gia_dinh(tmp_path)[0] is dat
    monkeypatch.setattr(G7, "cac_lech_ke_hoach_g7", lambda *_a: ["chưa kiểm dạng tuyến tính"])
    assert G8.do_gia_dinh(tmp_path)[0] is False


def test_g8_phan_tich_ngoai_ke_hoach_do_tren_chi_muc(tmp_path):
    p = tmp_path / "G6_SAP_ket_qua.json"
    assert G8.do_ngoai_ke_hoach(tmp_path, "S")[0] is False  # chưa có kết quả thì chưa đo
    _ghi(p, {"phan_tich": [{"id": "A", "sap_muc": "§4"}, {"id": "B"}]})
    assert G8.do_ngoai_ke_hoach(tmp_path, "S") == (False, "[CAN] khong co muc SAP: B")
    _ghi(p, {"phan_tich": [{"id": "A", "sap_muc": "§4"}], "theo_doi_toi_moc": {"do_vung": {"nhan": "phân tích thêm"}}})
    assert G8.do_ngoai_ke_hoach(tmp_path, "S")[0] is False
    _ghi(tmp_path / "G7_A8_MANUSCRIPT_S.md", "Phân tích thêm, ngoài kế hoạch: …")
    assert G8.do_ngoai_ke_hoach(tmp_path, "S")[0] is True


@pytest.mark.parametrize("g3,co,khong", [
    ({"hypothesis_type": "descriptive_precision", "precision": 0.05}, "d=0,05", "power="),
    ({"hypothesis_type": "superiority"}, "power=80%", "do chinh xac")])
def test_g8_co_mau_theo_do_chinh_xac_khong_ke_luc(g3, co, khong):
    g3 = {"_file_exists": True, "n_adjusted": 428, "n_target": 428, "alpha": 0.05, "power": 0.8,
          "effect_type": "PREVALENCE", "effect_value": 0.5, **g3}
    nguon = Path(G8.__file__).read_text(encoding="utf-8")
    ten = re.search(r"def (check_statistical_integrity)\(([^)]*)\)", nguon)
    gates = {f"G{i}": {"_file_exists": True} for i in range(8)} | {"G3": g3}
    kq = G8.check_statistical_integrity(*([gates] if ten[2].count(",") == 0 else [gates, "cross_sectional"]))
    dong = next((d for d in json.loads(json.dumps(kq, ensure_ascii=False)).get("checks", []) if "Co mau" in d), "")
    assert co in dong and khong not in dong, kq


# ── 25: tờ G9 ────────────────────────────────────────────────────────────────────────────────────────────────────
TO_G9 = ("A1. ICMJE\n    ☐ Chưa ký  ☐ Đã ký đầy đủ -> [CẦN ngày ký: ___/___/2026]\n"
         "A3. Tuyên bố\n    ☐ Chưa ký  ☐ PI đã ký  Ngày: [CẦN ___/___/2026]\n"
         "C3. Trùng lặp\n    Tỷ lệ thực tế: [CẦN điền sau khi chạy iThenticate/Turnitin]%\n    ☐ Chưa chạy  ☐ Đã rà\n")


def test_g9_khong_tich_canh_o_ngay_hay_ty_le_con_trong():
    tt = {"G9-HUMAN-01": "PASS", "G9-HUMAN-06": "PASS"}
    assert "☑" not in G9.tich_phan_8(TO_G9, tt, {})
    rd = {"authors": [{"attested_at": "2026-12-29"}, {"attested_at": "2026-12-30"}],
          "publication_integrity": {"plagiarism_review_completed": True, "similarity_percent": 12.5}}
    ra = G9.tich_phan_8(G9.dien_ngay_ho_so(TO_G9, rd), tt, rd)
    assert "☑ Đã ký đầy đủ -> ngày 30/12/2026" in ra and "Tỷ lệ thực tế: 12,5%\n" in ra and "☑ Đã rà" in ra
    assert "☐ PI đã ký" in ra  # hồ sơ không có ngày chủ nhiệm ký ⇒ để trống
    del rd["publication_integrity"]["similarity_percent"]
    assert "☐ Đã rà" in G9.tich_phan_8(G9.dien_ngay_ho_so(TO_G9, rd), tt, rd)


# ── 17: kết cục phụ chỉ mô tả ở Bảng 1 ───────────────────────────────────────────────────────────────────────────
def test_ket_cuc_phu_bang_1_co_trung_vi(tmp_path):
    _ghi(tmp_path / G7.TEP_SAP_KET_QUA_G6, {"ket_cuc_phu_bang1": [
        {"bien": "so_thuoc", "trung_vi": {"Toàn bộ": "3.00 [2.00–3.00]"}}, {"bien": "loai_thuoc"}]})
    ra = G7.ket_cuc_phu_bang1_g7(tmp_path)
    assert len(ra) == 2 and "trung vị 3,00 (khoảng tứ phân vị 2,00–3,00)" in ra[0] and "Bảng 1" in ra[1]
    _ghi(tmp_path / G7.TEP_SAP_KET_QUA_G6, {"phan_tich": []})
    assert G7.ket_cuc_phu_bang1_g7(tmp_path) == []


@pytest.mark.parametrize("cau,tt", [("Bệnh thường gặp (PMID 40583484), chưa có số liệu trong nước.", "dat"),
                                    ("Bệnh thường gặp [1], chưa có số liệu trong nước.", "dat"),
                                    ("Bệnh thường gặp, chưa có số liệu trong nước.", "thieu")])
def test_gioi_thieu_dan_bang_pmid_cung_la_co_nguon(cau, tt):
    bai = _bai("Phương pháp.", "Kết quả 10/20 (50%).").replace("\nMở.\n", f"\n{cau}\n")
    r = TB.doi_chieu_ban_thao(bai, "cohort", co_so_lieu=True)
    assert next(x for x in r["ket_qua"] if x.ma == "2" and x.chuan == "STROBE 2007").trang_thai == tt
