"""YC-17 (10/12/2026) — sáu engine hoàn thiện khung hệ nghiên cứu.

engine_cau_hoi (PICO · PECO · đề xuất gọt câu hỏi) · engine_khoang_trong (điểm tính mới · AI khoảng trống chạy khô) ·
engine_thiet_ke (SMART · điểm khớp mục tiêu · CONSORT đề cương) · prisma_tu_dong · redcap_api · diem_san_sang_cong_bo.
Fixture tổng hợp trong tmp_path; không gọi mạng, không gọi Claude API thật (khách giả tiêm vào).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO, REPO / "tools"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import diem_san_sang_cong_bo as SS  # noqa: E402
import engine_cau_hoi as CH  # noqa: E402
import engine_khoang_trong as KT  # noqa: E402
import engine_thiet_ke as TK  # noqa: E402
import prisma_tu_dong as PR  # noqa: E402
import redcap_api as RC  # noqa: E402

S = "S1"
RQ = ("Ở người bệnh đái tháo đường típ 2 ngoại trú, tư vấn dinh dưỡng cá thể hoá so với chăm sóc thường quy có làm "
      "giảm HbA1c sau 6 tháng không?")


def _meta(**g1_them) -> dict:
    g1 = {"objectives": ["MT1: So sánh HbA1c sau 6 tháng giữa nhóm tư vấn dinh dưỡng và nhóm chăm sóc thường quy ở "
                         "người bệnh đái tháo đường típ 2 ngoại trú",
                         "MT2: Mô tả mức tuân thủ chế độ dinh dưỡng trên cùng quần thể trong cùng giai đoạn"],
          "setting": "phòng khám nội tiết ngoại trú", "study_period": "2027", "design": "rct",
          "research_question": RQ, "feasibility_confirmed": True,
          "intervention_or_exposure": "tư vấn dinh dưỡng cá thể hoá", "comparator": "chăm sóc thường quy"}
    g1.update(g1_them)
    return {"population": "Người bệnh đái tháo đường típ 2 ≥ 40 tuổi điều trị ngoại trú tại phòng khám nội tiết",
            "gate_params": {
                "G0": {"khung_cau_hoi": "pico", "question_type": "treatment",
                       "population": "Người bệnh đái tháo đường típ 2 ≥ 40 tuổi điều trị ngoại trú tại phòng khám",
                       "intervention": "tư vấn dinh dưỡng cá thể hoá", "comparison": "chăm sóc thường quy",
                       "outcomes": ["HbA1c"], "primary_outcome": "HbA1c sau 6 tháng"},
                "G1": g1,
                "G3": {"recruitment_feasibility_confirmed": True, "powered_for_outcome": "HbA1c"}}}


MA_TRAN = [
    {"muc_tieu": "MT1", "khai_niem": "kiểm soát đường huyết", "vai_tro": "ket_cuc_chinh", "bien": "hba1c_6t",
     "kieu": "so", "cau_hoi": "phiếu xét nghiệm", "cong_cu": "HPLC", "phan_tich_sap": "§9.1", "ghi_chu": ""},
    {"muc_tieu": "MT1", "khai_niem": "nhóm can thiệp", "vai_tro": "phoi_nhiem", "bien": "nhom",
     "kieu": "nhi_phan", "cau_hoi": "phiếu phân nhóm", "cong_cu": "danh sách ngẫu nhiên", "phan_tich_sap": "§9.1",
     "ghi_chu": ""},
    {"muc_tieu": "MT2", "khai_niem": "tuân thủ", "vai_tro": "mo_ta", "bien": "tuan_thu_an", "kieu": "so",
     "cau_hoi": "bộ câu hỏi", "cong_cu": "thang tuân thủ chế độ ăn", "phan_tich_sap": "§9.2", "ghi_chu": ""},
    {"muc_tieu": "MT1", "khai_niem": "tuổi", "vai_tro": "hiep_bien", "bien": "tuoi", "kieu": "so",
     "cau_hoi": "phiếu hành chính", "cong_cu": "năm sinh", "phan_tich_sap": "§9.1", "ghi_chu": ""},
]


def _csv(p: Path, dong, cot=None) -> None:
    cot = cot or list(dong[0])
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot, lineterminator="\n")
        w.writeheader()
        for r in dong:
            w.writerow(r)


def _de_tai(tmp_path: Path, meta=None, ma_tran=None, g3="PASS_G3_LOCKED", sap="MT1 và MT2 phân tích ở §9",
            de_cuong=None) -> Path:
    out = tmp_path / "exports" / S
    out.mkdir(parents=True, exist_ok=True)
    (out / "study_meta.json").write_text(json.dumps(meta or _meta(), ensure_ascii=False),
                                         encoding="utf-8", newline="\n")
    _csv(out / "_ma-tran-muc-tieu-bien.csv", ma_tran or MA_TRAN)
    _csv(out / "_bo-bien-rieng.csv", [{"Variable / Field Name": b, "Form Name": "f", "Field Type": "text",
                                       "Field Label": b, "Identifier?": ""} for b in ("hba1c_6t", "nhom", "tuoi")])
    _csv(out / "_bien-phai-sinh.csv", [{"ten_bien": "tuan_thu_an", "cong_thuc": "tong"}])
    if g3:
        (out / "G3_QUALITY_REPORT.json").write_text(json.dumps({"status": g3}), encoding="utf-8", newline="\n")
    if sap is not None:
        (out / f"G4_A5_SAP_FINAL_{S}.md").write_text(sap, encoding="utf-8", newline="\n")
    if de_cuong is not None:
        (out / f"DE_CUONG_NOP_HOI_DONG_{S}.md").write_text(de_cuong, encoding="utf-8", newline="\n")
    return out


# ════════════════════════════════════════════ engine_thiet_ke ══════════════════════════════════════════════════════
def test_smart_dat_ca_hai_muc_tieu(tmp_path):
    out = _de_tai(tmp_path)
    kq = TK.cham_smart(_meta(), out)
    assert kq["ket"] == TK.DAT, kq
    assert [x["diem"] for x in kq["muc_tieu"]] == [5, 5]


def test_smart_dong_tu_mo_ho_truot_S(tmp_path):
    m = _meta(objectives=["MT1: Tìm hiểu HbA1c sau 6 tháng ở người bệnh đái tháo đường típ 2 ngoại trú"])
    kq = TK.cham_smart(m, _de_tai(tmp_path, meta=m))
    assert kq["muc_tieu"][0]["chieu"]["S"]["ket"] == TK.O_CHUA_DAT
    assert kq["ket"] == TK.CHUA_DAT


def test_smart_khong_mo_dau_bang_dong_tu_cu_the_truot_S(tmp_path):
    """Mục tiêu mở đầu bằng danh từ (không động từ hành động) ⇒ S trượt, dù không có động từ mơ hồ."""
    m = _meta(objectives=["MT1: HbA1c sau 6 tháng ở người bệnh đái tháo đường típ 2 ngoại trú"])
    kq = TK.cham_smart(m, _de_tai(tmp_path, meta=m))
    s = kq["muc_tieu"][0]["chieu"]["S"]
    assert s["ket"] == TK.O_CHUA_DAT
    assert "động từ hành động cụ thể" in s["can_cu"]
    assert kq["ket"] == TK.CHUA_DAT


def test_smart_thieu_cong_cu_truot_M(tmp_path):
    mt = [dict(MA_TRAN[0], cong_cu="")] + MA_TRAN[1:]
    kq = TK.cham_smart(_meta(), _de_tai(tmp_path, ma_tran=mt))
    assert kq["muc_tieu"][0]["chieu"]["M"]["ket"] == TK.O_CHUA_DAT
    assert "hba1c_6t" in kq["muc_tieu"][0]["chieu"]["M"]["can_cu"]


def test_smart_bien_khong_co_trong_bo_truot_M(tmp_path):
    mt = [dict(MA_TRAN[0], bien="hba1c_la")] + MA_TRAN[1:]
    kq = TK.cham_smart(_meta(), _de_tai(tmp_path, ma_tran=mt))
    assert kq["muc_tieu"][0]["chieu"]["M"]["ket"] == TK.O_CHUA_DAT


def test_smart_g3_chua_pass_truot_A(tmp_path):
    kq = TK.cham_smart(_meta(), _de_tai(tmp_path, g3="DRAFT_NEEDS_HUMAN_PARAMETERS"))
    assert all(x["chieu"]["A"]["ket"] == TK.O_CHUA_DAT for x in kq["muc_tieu"])


def test_smart_muc_tieu_chinh_can_powered_for_outcome(tmp_path):
    m = _meta()
    m["gate_params"]["G3"]["powered_for_outcome"] = ""
    kq = TK.cham_smart(m, _de_tai(tmp_path, meta=m))
    assert kq["muc_tieu"][0]["chieu"]["A"]["ket"] == TK.O_CHUA_DAT
    assert kq["muc_tieu"][1]["chieu"]["A"]["ket"] == TK.O_DAT  # mục tiêu phụ không đòi


def test_smart_khong_moc_thoi_gian_truot_T(tmp_path):
    m = _meta(objectives=["MT1: So sánh HbA1c giữa nhóm tư vấn dinh dưỡng và nhóm chăm sóc thường quy ở người bệnh "
                          "đái tháo đường típ 2 ngoại trú"])
    kq = TK.cham_smart(m, _de_tai(tmp_path, meta=m))
    assert kq["muc_tieu"][0]["chieu"]["T"]["ket"] == TK.O_CHUA_DAT


def test_smart_ke_thua_thoi_gian_chi_khi_muc_truoc_dat(tmp_path):
    ds = ["MT1: So sánh HbA1c giữa nhóm tư vấn dinh dưỡng và nhóm chăm sóc ở người bệnh đái tháo đường típ 2 ngoại trú",
          "MT2: Mô tả mức tuân thủ chế độ dinh dưỡng trên cùng quần thể trong cùng thời gian"]
    m = _meta(objectives=ds)
    kq = TK.cham_smart(m, _de_tai(tmp_path, meta=m))
    assert kq["muc_tieu"][1]["chieu"]["T"]["ket"] == TK.O_CHUA_DAT  # MT1 không có mốc ⇒ không kế thừa được
    ds[0] += " sau 6 tháng"
    m = _meta(objectives=ds)
    kq = TK.cham_smart(m, _de_tai(tmp_path, meta=m))
    assert kq["muc_tieu"][1]["chieu"]["T"]["ket"] == TK.O_DAT


def test_smart_khong_muc_tieu_chua_do(tmp_path):
    m = _meta(objectives=[])
    assert TK.cham_smart(m, _de_tai(tmp_path, meta=m))["ket"] == TK.CHUA_DO


def test_khop_muc_tieu_100(tmp_path):
    kq = TK.diem_khop_muc_tieu(_de_tai(tmp_path), S, _meta())
    assert kq["ket"] == TK.DAT and kq["diem"] == 100.0 and kq["phu"] == 1.0


def test_khop_sap_khong_goi_ten_mt2(tmp_path):
    kq = TK.diem_khop_muc_tieu(_de_tai(tmp_path, sap="Phân tích MT1 ở §9.1"), S, _meta())
    assert kq["ket"] == TK.CHUA_DAT
    assert kq["muc_tieu"][1]["lien_ket"]["sap_goi_ten"]["ket"] == TK.O_CHUA_DAT
    assert kq["diem"] < 100


def test_khop_thieu_muc_sap_tru_diem(tmp_path):
    mt = [dict(MA_TRAN[0], phan_tich_sap="")] + MA_TRAN[1:]
    kq = TK.diem_khop_muc_tieu(_de_tai(tmp_path, ma_tran=mt), S, _meta())
    assert kq["muc_tieu"][0]["lien_ket"]["muc_sap"]["ket"] == TK.O_CHUA_DAT


def test_khop_chua_co_sap_la_chua_do_khong_tinh_diem(tmp_path):
    kq = TK.diem_khop_muc_tieu(_de_tai(tmp_path, sap=None), S, _meta())
    assert kq["ket"] == TK.CHUA_DO
    assert kq["phu"] < 1.0 and kq["diem"] == 100.0  # điểm chỉ trên liên kết ĐO ĐƯỢC


def test_consort_khong_phai_rct():
    assert TK.kiem_consort_de_cuong("# Phương pháp\nCắt ngang.", "cross_sectional")["ket"] == TK.KHONG_AP_DUNG


def test_consort_de_cuong_mong_chua_dat_va_tach_muc_ban_thao():
    md = "# 2. Phương pháp\n\n## 2.1 Thiết kế\nThử nghiệm ngẫu nhiên có đối chứng, hai nhóm song song.\n"
    kq = TK.kiem_consort_de_cuong(md, "rct")
    assert kq["ket"] == TK.CHUA_DAT
    assert any(x["ket"] == "chi_ban_thao" for x in kq["muc"])
    assert not any(x["ket"] == TK.O_DAT and x["ket"] == "chi_ban_thao" for x in kq["muc"])


# ════════════════════════════════════════════ engine_cau_hoi ═══════════════════════════════════════════════════════
def test_pico_dat():
    kq = CH.cau_truc_cau_hoi(_meta())
    assert kq["ket"] == CH.DAT and kq["khung"] == "pico", kq


def test_pico_cau_hoi_khong_nhac_so_sanh():
    m = _meta(research_question="Ở người bệnh đái tháo đường típ 2 ngoại trú, tư vấn dinh dưỡng cá thể hoá có làm "
                                "giảm HbA1c sau 6 tháng không?")
    kq = CH.cau_truc_cau_hoi(m)
    c = next(x for x in kq["thanh_phan"] if x["khoa"] == "comparison")
    assert c["ket"] == CH.O_CHUA_DAT and c["can_cu"] == CH.KHONG_NHAC


def test_pico_so_sanh_na_co_ly_do_duoc_nhan():
    m = _meta()
    m["gate_params"]["G0"]["comparison"] = "N/A — thiết kế mô tả"
    c = next(x for x in CH.cau_truc_cau_hoi(m)["thanh_phan"] if x["khoa"] == "comparison")
    assert c["ket"] == CH.O_DAT


def test_pico_khung_la_chua_dat():
    m = _meta()
    m["gate_params"]["G0"]["khung_cau_hoi"] = "abc"
    assert CH.cau_truc_cau_hoi(m)["ket"] == CH.CHUA_DAT


@pytest.mark.parametrize("cau,khung,khoa", [
    ("Ở người cao tuổi tăng huyết áp, amlodipine so với losartan có làm giảm đột quỵ không?", "pico", "C"),
    ("Ở người hút thuốc, uống rượu có liên quan đến xơ gan không?", "peco", "O"),
    ("In adults with type 2 diabetes, does empagliflozin compared with placebo reduce cardiovascular death?",
     "pico", "I"),
])
def test_tach_tu_van_de_theo_mau(cau, khung, khoa):
    kq = CH.tach_tu_van_de(cau)
    assert kq["khop"] and kq["khung"] == khung and kq["thanh_phan"].get(khoa)


def test_tach_khong_khop_khong_doan():
    kq = CH.tach_tu_van_de("Bệnh nhân hay quên uống thuốc.")
    assert kq["khop"] is False and kq["thanh_phan"] == {}


def _meta_peco(design="cohort", **g1) -> dict:
    g1 = {"intervention_or_exposure": "hút thuốc lá", "comparator": "không hút thuốc", **g1}
    m = _meta(design=design, **g1)
    m["gate_params"]["G0"].update({"khung_cau_hoi": "peco", "question_type": "harm"})
    return m


def test_peco_khong_ap_dung_khi_khong_co_phoi_nhiem(tmp_path):
    mt = [r for r in MA_TRAN if r["vai_tro"] != "phoi_nhiem"]
    assert CH.kiem_peco(_meta(), _de_tai(tmp_path, ma_tran=mt))["ket"] == CH.KHONG_AP_DUNG


def test_peco_doan_he_dat(tmp_path):
    m = _meta_peco(follow_up_schedule="0, 3, 6 tháng")
    kq = CH.kiem_peco(m, _de_tai(tmp_path, meta=m))
    assert kq["ket"] == CH.DAT, kq


def test_peco_doan_he_thieu_lich_theo_doi(tmp_path):
    m = _meta_peco()
    kq = CH.kiem_peco(m, _de_tai(tmp_path, meta=m))
    assert kq["chieu"]["E4_thoi_diem"]["ket"] == CH.O_CHUA_DAT


def test_peco_cat_ngang_doc_de_cuong(tmp_path):
    m = _meta_peco(design="cross_sectional")
    out = _de_tai(tmp_path, meta=m, de_cuong="Thiết kế cắt ngang không xác lập được trình tự thời gian.")
    assert CH.kiem_peco(m, out)["chieu"]["E4_thoi_diem"]["ket"] == CH.O_DAT
    (out / f"DE_CUONG_NOP_HOI_DONG_{S}.md").write_text("Thiết kế cắt ngang.", encoding="utf-8", newline="\n")
    assert CH.kiem_peco(m, out)["chieu"]["E4_thoi_diem"]["ket"] == CH.O_CHUA_DAT


def test_peco_khong_tham_chieu_va_khong_nhieu(tmp_path):
    m = _meta_peco(follow_up_schedule="0, 6 tháng", comparator="")
    m["gate_params"]["G0"]["comparison"] = ""
    mt = [r for r in MA_TRAN if r["vai_tro"] != "hiep_bien"]
    kq = CH.kiem_peco(m, _de_tai(tmp_path, meta=m, ma_tran=mt))
    assert kq["chieu"]["E3_tham_chieu"]["ket"] == CH.O_CHUA_DAT
    assert kq["chieu"]["E5_nhieu"]["ket"] == CH.O_CHUA_DAT


def test_got_cau_hoi_sach_la_dat(tmp_path):
    kq = CH.de_xuat_got_cau_hoi(_meta(), _de_tai(tmp_path), S)
    assert kq["ket"] == CH.DAT and kq["de_xuat"] == [], kq


def test_got_cau_hoi_khong_bao_gio_sua_meta(tmp_path):
    m = _meta()
    m["population"] = ""
    m["gate_params"]["G0"]["population"] = "Người bệnh đái tháo đường"
    m["gate_params"]["G0"]["comparison"] = ""
    truoc = json.dumps(m, sort_keys=True, ensure_ascii=False)
    out = _de_tai(tmp_path, meta=m)
    (out / f"G0_KHOANG_TRONG_{S}.json").write_text(json.dumps({"muc_novelty": {"muc": "cap_nhat"}}),
                                                   encoding="utf-8", newline="\n")
    kq = CH.de_xuat_got_cau_hoi(m, out, S)
    ma = {x["ma"] for x in kq["de_xuat"]}
    assert {"GQ-01", "GQ-03", "GQ-08"} <= ma, ma
    assert json.dumps(m, sort_keys=True, ensure_ascii=False) == truoc


# ════════════════════════════════════════════ engine_khoang_trong ══════════════════════════════════════════════════
TH = {"sang_loc": [{"pmid": "11111111", "thiet_ke_that": "RCT", "lien_quan": "gian_tiep", "tom_tat": "x"},
                   {"pmid": "22222222", "thiet_ke_that": "SR", "lien_quan": "truc_tiep", "tom_tat": "y"}],
      "tong_hop": "Tổng quan nền (PMID 22222222)."}


def _kt(**them) -> dict:
    kt = {"phat_bieu_khoang_trong": "Chưa có RCT tại Việt Nam (PMID 11111111).",
          "loai_khoang_trong": ["boi_canh"],
          "ly_do_khoang_trong": [{"ly_do": "thieu_hoac_khong_chinh_xac", "giai_thich": "chưa có ở VN"}],
          "muc_novelty": {"muc": "mo_rong_boi_canh", "y_nghia": "Mở rộng bối cảnh."},
          "tong_quan_lam_nen": {"pmid": ["22222222"]},
          "trang_thai_nguon": {"pubmed": "day_du", "clinicaltrials_gov": "day_du", "who_ictrp": "day_du"},
          "dac_trung_picos": {"boi_canh": "Việt Nam"}}
    kt.update(them)
    return kt


def test_diem_tinh_moi_dat():
    kq = KT.diem_tinh_moi(TH, _kt())
    assert kq["ket"] == KT.DAT and kq["diem"] == 75, kq


def test_diem_moi_hoan_toan_mau_thuan_tong_quan_nen():
    kq = KT.diem_tinh_moi(TH, _kt(muc_novelty={"muc": "moi_hoan_toan"}))
    assert kq["kiem"]["KT2_moi_hoan_toan"]["ket"] == KT.O_CHUA_DAT and kq["ket"] == KT.CHUA_DAT


def test_diem_pmid_ngoai_tap_g0():
    kq = KT.diem_tinh_moi(TH, _kt(phat_bieu_khoang_trong="Khoảng trống (PMID 99999999)."))
    assert kq["kiem"]["KT3_pmid_trong_tap"]["ket"] == KT.O_CHUA_DAT


def test_diem_muc_la():
    kq = KT.diem_tinh_moi(TH, _kt(muc_novelty={"muc": "rat_moi"}))
    assert kq["kiem"]["KT1_muc_hop_le"]["ket"] == KT.O_CHUA_DAT and kq["diem"] is None


def test_diem_thieu_ly_do_robinson():
    assert KT.diem_tinh_moi(TH, _kt(ly_do_khoang_trong=[]))["kiem"]["KT4_dac_trung_ly_do"]["ket"] == KT.O_CHUA_DAT


def test_diem_nguon_partial_can_giai_thich():
    tt = {"pubmed": "partial", "clinicaltrials_gov": "day_du", "who_ictrp": "day_du"}
    assert KT.diem_tinh_moi(TH, _kt(trang_thai_nguon=tt))["kiem"]["KT5_nguon_du"]["ket"] == KT.O_CHUA_DAT
    kq = KT.diem_tinh_moi(TH, _kt(trang_thai_nguon=tt, ghi_chu_trang_thai_nguon="NCBI chặn IP ngày tra"))
    assert kq["kiem"]["KT5_nguon_du"]["ket"] == KT.O_DAT
    tt["who_ictrp"] = "chua_tra"
    kq = KT.diem_tinh_moi(TH, _kt(trang_thai_nguon=tt, ghi_chu_trang_thai_nguon="có ghi chú"))
    assert kq["kiem"]["KT5_nguon_du"]["ket"] == KT.O_CHUA_DAT  # chưa tra thì ghi chú không cứu


def test_diem_chua_co_t4():
    assert KT.diem_tinh_moi(TH, None)["ket"] == KT.CHUA_DO


TAI_LIEU = {"PMID 11111111": {"title": "a", "abstract": "b"}, "PMID 22222222": {"title": "c", "abstract": "d"}}


def test_kiem_ai_xac_minh_dinh_danh_va_nhan():
    dl = {"khoang_trong": [
        {"dac_trung": "boi_canh", "ly_do": "thieu_hoac_khong_chinh_xac", "phat_bieu": "x",
         "dinh_danh": ["PMID 11111111"]},
        {"dac_trung": "ket_cuc", "ly_do": "thieu_hoac_khong_chinh_xac", "phat_bieu": "y", "dinh_danh": ["PMID 1"]},
        {"dac_trung": "la", "ly_do": "sai_lech", "phat_bieu": "z", "dinh_danh": ["PMID 22222222"]}],
        "tinh_moi": {"muc": "trung_lap", "ly_do": "r", "dinh_danh": ["PMID 22222222"]}}
    kq = KT.kiem_ai(dl, TAI_LIEU, _kt())
    tt = [g["trang_thai"] for g in kq["khoang_trong_ai"]]
    assert tt == ["co_can_cu", "khong_xac_minh", "khong_xac_minh"]
    assert kq["tinh_moi_ai"]["so_voi_agent"] == "lech"
    assert kq["de_xuat_them"] == []  # boi_canh đã khai
    assert kq["can_pi_xem"] == 3


def _goc_kt(tmp_path) -> Path:
    out = tmp_path / "exports" / S
    out.mkdir(parents=True)
    (out / f"G0_TONG_HOP_BANG_CHUNG_{S}.json").write_text(json.dumps(TH), encoding="utf-8", newline="\n")
    (out / f"G0_KHOANG_TRONG_{S}.json").write_text(json.dumps(_kt(), ensure_ascii=False),
                                                   encoding="utf-8", newline="\n")
    (out / "study_meta.json").write_text(json.dumps(_meta(), ensure_ascii=False), encoding="utf-8", newline="\n")
    return tmp_path


class _KhachCam:
    def __init__(self, tra_ve=None):
        self.goi = []
        self.tra_ve = tra_ve
        self.messages = self
        self.beta = SimpleNamespace(messages=self)

    def create(self, **kw):
        if self.tra_ve is None:
            raise AssertionError("chạy khô không được gọi API")
        self.goi.append(kw)
        return SimpleNamespace(content=[SimpleNamespace(text=self.tra_ve)], stop_reason="end_turn",
                               model="claude-sonnet-5-5", usage=SimpleNamespace(input_tokens=10, output_tokens=5),
                               stop_details=None)


def test_ai_chay_kho_khong_goi_api(tmp_path, capsys):
    ma = KT.main(["ai", "--study", S], client=_KhachCam(), goc=_goc_kt(tmp_path))
    assert ma == 0 and "CHẠY KHÔ" in capsys.readouterr().out
    assert not (tmp_path / "exports" / S / "kiem_may_api").exists()


def test_ai_goi_that_ghi_bao_cao(tmp_path):
    tra = json.dumps({"khoang_trong": [{"dac_trung": "boi_canh", "ly_do": "thieu_hoac_khong_chinh_xac",
                                        "phat_bieu": "x", "dinh_danh": ["PMID 11111111"]}],
                      "tinh_moi": {"muc": "mo_rong_boi_canh", "ly_do": "r", "dinh_danh": ["PMID 22222222"]}})
    kh = _KhachCam(tra)
    abs_ = {p: {"status": "resolved", "title": "t", "abstract": "a"} for p in ("11111111", "22222222")}
    ma = KT.main(["ai", "--study", S, "--goi-api"], client=kh, goc=_goc_kt(tmp_path), lay=lambda p: abs_)
    assert ma == 0 and len(kh.goi) == 1
    bc = json.loads((tmp_path / "exports" / S / "kiem_may_api" / f"G0_AI_KHOANG_TRONG_{S}.json").read_text("utf-8"))
    assert bc["tinh_moi_ai"]["so_voi_agent"] == "khop" and bc["can_pi_xem"] == 0


# ════════════════════════════════════════════ prisma_tu_dong ═══════════════════════════════════════════════════════
NBIB = """PMID- 11111111
TI  - Empagliflozin and cardiovascular outcomes in type 2
      diabetes.
DP  - 2015 Nov
AID - 10.1056/NEJMoa1504720 [doi]

PMID- 22222222
TI  - A cohort study of metformin adherence in Vietnam outpatients.
DP  - 2020
"""
RIS = """TY  - JOUR
TI  - Empagliflozin and Cardiovascular Outcomes in Type 2 Diabetes
PY  - 2015
DO  - https://doi.org/10.1056/nejmoa1504720
ER  -
TY  - JOUR
TI  - Sodium glucose cotransporter 2 inhibitors meta analysis
PY  - 2019
DO  - 10.1016/S0140-6736(18)32590-X
ER  -
"""


def _bg():
    return PR.doc_medline(NBIB, "pubmed") + PR.doc_ris(RIS, "embase")


def _so(*dong):
    return [dict(zip(PR.COT_SO, d + ("",) * (5 - len(d)))) for d in dong]


SO_DU = _so(("pmid:11111111", "sang_loc", "chon"), ("pmid:22222222", "sang_loc", "loai", "ngoài chủ đề"),
            ("doi:10.1016/s0140-6736(18)32590-x", "sang_loc", "chon"),
            ("doi:10.1056/nejmoa1504720", "toan_van", "chon", "", "EMPA-REG"),
            ("doi:10.1016/s0140-6736(18)32590-x", "toan_van", "loai", "Sai thiết kế: tổng quan"))


def test_prisma_doc_va_chuan_hoa():
    bg = _bg()
    assert len(bg) == 4
    assert bg[0]["doi"] == "10.1056/nejmoa1504720" and "type 2 diabetes" in bg[0]["tieu_de"]
    assert bg[2]["doi"] == "10.1056/nejmoa1504720"


def test_prisma_loai_trung_doi_pmid_tieu_de():
    lt = PR.loai_trung(_bg())
    assert lt["trung"] == 1 and len(lt["duy_nhat"]) == 3
    gop = next(d for d in lt["duy_nhat"] if d["so_ban_sao"] == 2)
    assert gop["nguon"] == ["embase", "pubmed"]
    # trùng chỉ theo tiêu đề + năm (không DOI/PMID)
    a = [PR._ban_ghi("x", "Một tiêu đề khá dài để gộp", "2020"),
         PR._ban_ghi("y", "MỘT tiêu-đề khá dài để gộp!", "2020")]
    assert PR.loai_trung(a)["trung"] == 1
    a[1]["nam"] = "2021"
    assert PR.loai_trung(a)["trung"] == 0


def test_prisma_so_hop_va_so_hoc_dat():
    kq = PR.tinh_so_prisma(_bg(), SO_DU)
    s = kq["so_hop"]
    assert kq["trang_thai"] == "DAT", kq["loi"]
    assert (s["dinh_danh"], s["trung"], s["sang_loc"], s["loai_sang_loc"], s["tim_toan_van"],
            s["danh_gia_toan_van"], s["bao_cao_dua_vao"], s["nghien_cuu_dua_vao"]) == (4, 1, 3, 1, 2, 2, 1, 1)
    assert PR.kiem_so_hoc(PR.dong_luong(s)) == []


def test_prisma_luong_tron_nhung_chua_biet_cat_van_chua_dat():
    """Sàng lọc đủ nhưng một nguồn không đếm được hit ⇒ CHUA_DAT (chưa chứng minh tải trọn), số học vẫn kiểm."""
    nk = [{"nguon": "pubmed", "so_hit": None, "da_tai": 2, "bi_cat": None}]
    kq = PR.ap_so_hoc(PR.tinh_so_prisma(_bg(), SO_DU, nk))
    assert kq["chua_ro_cat"] == ["pubmed"] and kq["trang_thai"] == "CHUA_DAT" and kq["so_hoc"] == "DAT"


def test_prisma_luong_tron_ap_so_hoc_dat():
    kq = PR.ap_so_hoc(PR.tinh_so_prisma(_bg(), SO_DU))
    assert kq["trang_thai"] == "DAT" and kq["so_hoc"] == "DAT" and kq["loi_so_hoc"] == []


def test_prisma_so_thieu_quyet_dinh_la_chua_dat():
    kq = PR.tinh_so_prisma(_bg(), SO_DU[:1])
    assert kq["trang_thai"] == "CHUA_DAT"
    assert len(kq["con_thieu"]["sang_loc"]) == 2 and len(kq["con_thieu"]["toan_van"]) == 1


@pytest.mark.parametrize("dong,chu", [
    (("pmid:99", "sang_loc", "chon"), "không có trong bản ghi"),
    (("pmid:11111111", "sang_loc", "loai"), "trái nhau"),
    (("pmid:22222222", "toan_van", "chon"), "ra khỏi luồng"),
    (("pmid:11111111", "toan_van", "loai"), "không ghi lý do"),
    (("pmid:11111111", "xet_lai", "chon"), "không hợp lệ"),
])
def test_prisma_so_sai_bi_bat(dong, chu):
    so = [r for r in SO_DU if not (dong[0] == "pmid:11111111" and r["giai_doan"] == dong[1]
                                   and dong[1] == "toan_van")]
    kq = PR.tinh_so_prisma(_bg(), so + _so(dong))
    assert kq["trang_thai"] == "LOI_SO" and any(chu in x for x in kq["loi"]), kq["loi"]


def test_prisma_khong_lay_duoc_toan_van():
    so = SO_DU[:3] + _so(("doi:10.1056/nejmoa1504720", "lay_toan_van", "khong_lay_duoc"),
                         ("doi:10.1016/s0140-6736(18)32590-x", "toan_van", "chon"))
    s = PR.tinh_so_prisma(_bg(), so)["so_hop"]
    assert s["khong_lay_duoc"] == 1 and s["danh_gia_toan_van"] == 1 and s["bao_cao_dua_vao"] == 1


def test_prisma_tu_choi_nguon_gia_lap():
    with pytest.raises(PR.LoiPrisma, match="GIẢ LẬP"):
        PR.tim("q", ["pubmed"], may_khach=lambda _t: SimpleNamespace(use_mock=True))


def test_prisma_tim_ghi_bi_cat():
    rec = SimpleNamespace(title="Một bài báo đủ dài", publication_date="2024", doi="10.1/x", pmid="123")
    kh = SimpleNamespace(use_mock=False, count_hits=lambda q: 5, search=lambda q, max_results, pubtype_filter: [rec])
    kq = PR.tim("q", ["pubmed"], may_khach=lambda _t: kh)
    assert kq["nhat_ky"][0]["bi_cat"] is True
    assert PR.tinh_so_prisma(kq["ban_ghi"], [], kq["nhat_ky"])["trang_thai"] == "CHUA_DAT"


def test_prisma_dem_hit_cung_dieu_kien_voi_lenh_tai():
    """Chạy thật 10/12: count_hits mặc định lọc loại bài ⇒ «hit 1» khi tải 28 — phải đếm KHÔNG lọc."""
    recs = [SimpleNamespace(title=f"Bài số {i} đủ dài để phân biệt", publication_date="2024", doi=f"10.1/{i}",
                            pmid=str(100 + i)) for i in range(3)]

    def dem(q, pubtype_filter="systematic[sb]"):
        return 1 if pubtype_filter else 3

    kh = SimpleNamespace(use_mock=False, count_hits=dem, search=lambda q, max_results, pubtype_filter: recs)
    nk = PR.tim("q", ["pubmed"], may_khach=lambda _t: kh)["nhat_ky"][0]
    assert nk["so_hit"] == 3 and nk["bi_cat"] is False


def test_prisma_dem_hit_europepmc_doc_hitcount():
    rec = SimpleNamespace(title="Một bài báo Europe PMC đủ dài", publication_date="2024", doi="10.1/e", pmid="9")
    http = SimpleNamespace(get_json=lambda url, params: {"hitCount": 2023, "resultList": {"result": []}})
    kh = SimpleNamespace(use_mock=False, http=http, search=lambda q, max_results: [rec])
    nk = PR.tim("q", ["europepmc"], may_khach=lambda _t: kh)["nhat_ky"][0]
    assert nk["so_hit"] == 2023 and nk["bi_cat"] is True


def test_prisma_khong_dem_duoc_hit_la_chua_biet_khong_phai_khong_cat(capsys):
    rec = SimpleNamespace(title="Một bài báo không đếm được hit", publication_date="2024", doi="10.1/n", pmid="8")
    http = SimpleNamespace(get_json=lambda url, params: {"resultList": {}})  # thiếu hitCount
    kh = SimpleNamespace(use_mock=False, http=http, search=lambda q, max_results: [rec])
    kq = PR.tim("q", ["europepmc"], may_khach=lambda _t: kh)
    assert kq["nhat_ky"][0]["so_hit"] is None and kq["nhat_ky"][0]["bi_cat"] is None
    tong = PR.tinh_so_prisma(kq["ban_ghi"], [], kq["nhat_ky"])
    assert tong["chua_ro_cat"] == ["europepmc"] and tong["trang_thai"] == "CHUA_DAT"
    assert "không đếm được số hit" in PR.in_bao_cao(PR.ap_so_hoc(tong))


def test_prisma_cli_tim_chua_biet_cat_tra_ma_1(tmp_path, capsys):
    rec = SimpleNamespace(title="Một bài báo không đếm được hit", publication_date="2024", doi="10.1/n", pmid="8")
    kh = SimpleNamespace(use_mock=False, search=lambda q, max_results: [rec])
    ma = PR.main(["tim", "--truy-van", "q", "--csdl", "khac", "--ra", str(tmp_path)], may_khach=lambda _t: kh)
    assert ma == 1 and "CHƯA BIẾT có bị cắt" in capsys.readouterr().out


def test_prisma_luong_do_khong_bao_loi_so_hoc():
    """Chạy thật 10/12: 513 bản ghi chưa sàng lọc bị báo LOI_SO — luồng dở phải là CHUA_DAT, số học «chưa kiểm»."""
    recs = [PR._ban_ghi("pubmed", f"Tiêu đề bài báo thứ {i} đủ dài", "2024", f"10.9/{i}", str(500 + i))
            for i in range(4)]
    kq = PR.ap_so_hoc(PR.tinh_so_prisma(recs, [], []))
    assert kq["trang_thai"] == "CHUA_DAT" and kq["so_hoc"] == "CHUA_KIEM" and kq["loi_so_hoc"] == []
    assert "chưa kiểm" in PR.in_bao_cao(kq)


def test_prisma_cli_ghi_tep(tmp_path, capsys):
    (tmp_path / "pm.nbib").write_text(NBIB, encoding="utf-8", newline="\n")
    (tmp_path / "em.ris").write_text(RIS, encoding="utf-8", newline="\n")
    _csv(tmp_path / "so.csv", SO_DU)
    ma = PR.main(["tong-hop", "--nguon", f"pubmed={tmp_path / 'pm.nbib'}", "--nguon", f"embase={tmp_path / 'em.ris'}",
                  "--so-sang-loc", str(tmp_path / "so.csv"), "--ra", str(tmp_path / "ra")])
    assert ma == 0 and "DAT" in capsys.readouterr().out
    assert (tmp_path / "ra" / PR.TEP_DONG).exists() and (tmp_path / "ra" / PR.TEP_KQ).exists()
    assert PR.main(["tong-hop", "--nguon", f"x={tmp_path / 'khong_co.ris'}"]) == 2


# ════════════════════════════════════════════ redcap_api ═══════════════════════════════════════════════════════════
TOKEN = "0123456789ABCDEF0123456789ABCDEF"
URL = "https://redcap.vi-du.test/api/"
META_RC = [{"field_name": "record_id", "form_name": "f", "field_type": "text", "field_label": "ID", "identifier": ""},
           {"field_name": "ho_ten", "form_name": "f", "field_type": "text", "field_label": "Họ tên", "identifier": "y"},
           {"field_name": "hba1c", "form_name": "f", "field_type": "text", "field_label": "HbA1c", "identifier": ""},
           {"field_name": "ghi_chu", "form_name": "f", "field_type": "descriptive", "field_label": "",
            "identifier": ""}]


class _DuongTruyen:
    def __init__(self, *tra_ve):
        self.tra_ve, self.goi = list(tra_ve), []

    def __call__(self, url, du_lieu, cho):
        self.goi.append(dict(du_lieu))
        x = self.tra_ve.pop(0)
        if isinstance(x, Exception):
            raise x
        return x


def test_redcap_cau_hinh():
    assert RC.kiem_cau_hinh(URL, TOKEN) == []
    assert any("https" in x for x in RC.kiem_cau_hinh("http://redcap.vi-du.test/api/", TOKEN))
    assert RC.kiem_cau_hinh("http://localhost/api/", TOKEN) == []
    assert any("32" in x for x in RC.kiem_cau_hinh(URL, "abc"))
    with pytest.raises(RC.LoiRedcap):
        RC.KetNoiRedcap(URL, "")


def test_redcap_xuat_ban_ghi_bo_dinh_danh():
    dt = _DuongTruyen((200, json.dumps([{"record_id": "1", "hba1c": "7.1"}])))
    kn = RC.KetNoiRedcap(URL, TOKEN, duong_truyen=dt)
    x = kn.xuat_ban_ghi(META_RC)
    xin = [v for k, v in dt.goi[0].items() if k.startswith("fields[")]
    assert xin == ["record_id", "hba1c"] and x["bo_dinh_danh"] == ["ho_ten"]
    assert dt.goi[0]["content"] == "record" and dt.goi[0]["token"] == TOKEN


def test_redcap_ban_ghi_con_dinh_danh_thi_dung():
    dt = _DuongTruyen((200, json.dumps([{"record_id": "1", "ho_ten": "A"}])))
    with pytest.raises(RC.LoiRedcap, match="định danh"):
        RC.KetNoiRedcap(URL, TOKEN, duong_truyen=dt).xuat_ban_ghi(META_RC)


def test_redcap_thu_lai_5xx_khong_thu_lai_4xx():
    ngu = []
    dt = _DuongTruyen((503, ""), OSError("mạng"), (200, json.dumps({"version": "14.5.0"})))
    kn = RC.KetNoiRedcap(URL, TOKEN, duong_truyen=dt, ngu=ngu.append)
    assert kn.xuat_phien_ban() == "14.5.0" and ngu == [1.0, 2.0]
    dt = _DuongTruyen((403, '{"error":"You do not have permissions"}'))
    with pytest.raises(RC.LoiRedcap) as e:
        RC.KetNoiRedcap(URL, TOKEN, duong_truyen=dt, ngu=ngu.append).xuat_tu_dien()
    assert len(dt.goi) == 1 and TOKEN not in str(e.value) and "****CDEF" in str(e.value)


def test_redcap_tu_dien_csv_va_doi_chieu(tmp_path):
    csv_tu_dien = RC.tu_dien_sang_csv(META_RC)
    (tmp_path / "td.csv").write_text(csv_tu_dien, encoding="utf-8", newline="\n")
    assert RC.ten_bien_cuc_bo(tmp_path / "td.csv") == ["record_id", "ho_ten", "hba1c", "ghi_chu"]
    assert csv_tu_dien.splitlines()[0].startswith("Variable / Field Name,Form Name,Section Header")
    dc = RC.doi_chieu(META_RC, ["record_id", "hba1c", "egfr"])
    assert not dc["khop"] and dc["thieu_tren_may_chu"] == ["egfr"] and "ho_ten" in dc["chi_co_tren_may_chu"]


def test_redcap_cli_chay_kho_khong_mo_mang(capsys):
    def cam(*_a):
        raise AssertionError("chạy khô không được mở mạng")

    ma = RC.main(["kiem"], duong_truyen=cam, moi_truong={"REDCAP_API_URL": URL, "REDCAP_API_TOKEN": TOKEN})
    ra = capsys.readouterr().out
    assert ma == 0 and "CHẠY KHÔ" in ra and TOKEN not in ra


def test_redcap_cli_ban_ghi_ghi_csv(tmp_path, capsys):
    dt = _DuongTruyen((200, json.dumps(META_RC)), (200, json.dumps([{"record_id": "1", "hba1c": "7.1"}])))
    ma = RC.main(["ban-ghi", "--chay", "--ra", str(tmp_path / "bg.csv")], duong_truyen=dt,
                 moi_truong={"REDCAP_API_URL": URL, "REDCAP_API_TOKEN": TOKEN})
    assert ma == 0 and "ho_ten" not in (tmp_path / "bg.csv").read_text(encoding="utf-8")
    assert RC.main(["ban-ghi", "--chay"], moi_truong={}) == 3


# ════════════════════════════════════════════ diem_san_sang_cong_bo ════════════════════════════════════════════════
def _bang(**tt):
    return lambda *_a, **_k: {"cong": [{"gate": g, "trang_thai": tt.get(g, "DAT")}
                                       for g in SS.CONG_CONG_BO],
                              "diem_de_tai": 90}


def _tp(trang_thai):
    return lambda: {"trang_thai": trang_thai, "ly_do": "x"}


def test_san_sang_khi_du_bon_thanh_phan(tmp_path):
    kq = SS.tinh(S, tmp_path, do={k: _tp("DAT") for k in SS.THANH_PHAN})
    assert kq["ket_luan"] == "SAN_SANG" and kq["diem"] == 100.0 and kq["do_phu"] == "4/4"


def test_san_sang_chua_do_khong_tinh_dat(tmp_path):
    do = {k: _tp("DAT") for k in SS.THANH_PHAN}
    do["P2_ban_thao"] = _tp("CHUA_DO")
    kq = SS.tinh(S, tmp_path, do=do)
    assert kq["ket_luan"] == "CHUA_DO_DU" and kq["diem"] == 100.0 and kq["do_phu"] == "3/4"
    do["P4_liem_chinh"] = _tp("CHUA_DAT")
    kq = SS.tinh(S, tmp_path, do=do)
    assert kq["ket_luan"] == "CHUA_SAN_SANG" and kq["diem"] == pytest.approx(66.7)


def test_san_sang_p1_cong():
    assert SS.do_cong(S, Path("."), cham=_bang())["trang_thai"] == "DAT"
    assert SS.do_cong(S, Path("."), cham=_bang(G8="CHUA_TOI"))["trang_thai"] == "CHUA_DAT"
    assert SS.do_cong(S, Path("."), cham=_bang(G6="CHUA_DO_DU"))["trang_thai"] == "CHUA_DO"

    def hong(*_a, **_k):
        raise RuntimeError("x")

    assert SS.do_cong(S, Path("."), cham=hong)["trang_thai"] == "CHUA_DO"


def test_san_sang_p2_ban_thao(tmp_path):
    assert SS.do_ban_thao(None, None)["trang_thai"] == "CHUA_DO"
    kq = SS.do_ban_thao(tmp_path / "bt.md", "bmj", kiem=lambda p, t, nop: {"ma": 1, "vi_pham": ["K18 thiếu 7a"]})
    assert kq["trang_thai"] == "CHUA_DAT" and kq["vi_pham"] == ["K18 thiếu 7a"]
    assert SS.do_ban_thao(tmp_path / "bt.md", "bmj", kiem=lambda p, t, nop: {"ma": 0, "vi_pham": []})[
        "trang_thai"] == "DAT"


def test_san_sang_p3_p4(tmp_path):
    assert SS.do_trich_dan(S, tmp_path)["trang_thai"] == "CHUA_DO"
    (tmp_path / f"A12_CITATION_VERIFICATION_{S}.md").write_text("x", encoding="utf-8", newline="\n")
    assert SS.do_trich_dan(S, tmp_path, kiem=lambda s, o: (False, "PARTIAL"))["trang_thai"] == "CHUA_DAT"
    assert SS.do_trich_dan(S, tmp_path, kiem=lambda s, o: (True, ""))["trang_thai"] == "DAT"
    assert SS.do_liem_chinh(tmp_path)["trang_thai"] == "CHUA_DO"
    (tmp_path / "G9_QUALITY_REPORT.json").write_text(json.dumps({"status": "FAIL_G9_MISSING"}),
                                                     encoding="utf-8", newline="\n")
    assert SS.do_liem_chinh(tmp_path)["trang_thai"] == "CHUA_DAT"
    (tmp_path / "G9_QUALITY_REPORT.json").write_text(json.dumps({"status": "PASS_G9"}), encoding="utf-8", newline="\n")
    assert SS.do_liem_chinh(tmp_path)["trang_thai"] == "DAT"
