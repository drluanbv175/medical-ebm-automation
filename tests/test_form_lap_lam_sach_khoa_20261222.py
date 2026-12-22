"""Biểu mẫu LẶP đi trọn làm sạch → khoá → cổng G5/G6 (22/12/2026, diễn tập G5→G10 đúng bộ biến hai đề tài thật).

Từ điển khai trường dạng dài (`creat_ngay`, `creat_gt`) còn bộ dữ liệu qua cổng tiếp nhận là bảng RỘNG sau xoay
(`creat_1_ngay` … `creat_3_gt`). Trước bản vá: bộ làm sạch coi ngày xét nghiệm là định danh, bộ khoá và cổng G5 coi cột
rộng là «ngoài từ điển» ⇒ dữ liệu của đề tài có biểu mẫu lặp không bao giờ khoá được. Bộ test giữ thêm bốn lỗi cùng
buổi diễn tập: cận ngày của từ điển, nhãn người làm ở việc DMP đã xong, ngưỡng sai nhập liệu phải khai trước lần đo,
và dòng băm hợp đồng do máy chèn không được làm đặc tả G6 thành «SAP đã đổi». Dữ liệu GIẢ, không PII.
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import chay_sap_g6 as CS6  # noqa: E402
import clean_research_dataset as CLEAN  # noqa: E402
import g5_quality_gate as G5Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import lock_analysis_dataset as LOCK  # noqa: E402
import nhap_lieu_excel as NLE  # noqa: E402

STUDY = "ZZ-FORM-LAP-THU"
COT_TD = [
    "Variable / Field Name", "Form Name", "Section Header", "Field Type", "Field Label",
    "Choices, Calculations, OR Slider Labels", "Field Note", "Text Validation Type OR Show Slider Number",
    "Text Validation Min", "Text Validation Max", "Identifier?", "Branching Logic (Show field only if...)",
    "Required Field?", "Custom Alignment", "Question Number (surveys only)", "Matrix Group Name", "Matrix Ranking?",
    "Field Annotation",
]  # fmt: skip
# ten, form, loai, lua_chon, kiem, min, max, nhanh, bat_buoc
TRUONG = [
    ("record_id", "goc", "text", "", "", "", "", "", "y"),
    ("tuoi", "goc", "text", "", "integer", "18", "120", "", "y"),
    ("so_lan_creat", "goc", "text", "", "integer", "0", "3", "", "y"),
    ("creat_ngay", "ket_qua_creat", "text", "", "date_ymd", "2026-01-01", "2026-12-31", "", "y"),
    ("creat_co", "ket_qua_creat", "yesno", "", "", "", "", "", "y"),
    ("creat_gt", "ket_qua_creat", "text", "", "number", "10", "2000", "[creat_co] = '1'", "y"),
]
COT_RONG = ["record_id", "tuoi", "so_lan_creat"] + [f"creat_{k}_{c}" for k in (1, 2, 3) for c in ("ngay", "co", "gt")]
HAI_LAN = ["R01", "61", "2", "2026-02-03", "1", "88", "2026-08-10", "1", "95", "", "", ""]
MOT_LAN = ["R02", "70", "1", "2026-03-04", "1", "120", "", "", "", "", "", ""]
KHONG = ["R03", "55", "0"] + [""] * 9


def _csv(p: Path, tieu_de: list[str], hang: list) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(tieu_de)
        w.writerows(hang)
    return p


NHOM_LAP = (("creat", "ket_qua_creat", "creat_ngay", "3", "so_lan_creat", ""),)


def _tu_dien(d: Path, truong=TRUONG, nhom_lap=NHOM_LAP) -> Path:
    vi_tri = (0, 1, 3, 5, 7, 8, 9, 11, 12)
    hang = []
    for t in truong:
        o = [""] * len(COT_TD)
        for i, v in zip(vi_tri, t):
            o[i] = v
        o[4] = t[0]
        hang.append(o)
    if nhom_lap:
        _csv(d / CLEAN.TEP_NHOM_LAP, ["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"], list(nhom_lap))
    return _csv(d / "tu_dien.csv", COT_TD, hang)


def _lam_sach(tmp_path: Path, hang, *, ma_thieu=(), **k) -> dict:
    ex = tmp_path / "exports"
    if ma_thieu:
        _csv(ex / STUDY / CLEAN.MA_THIEU_TEN_FILE, ["bien", "ma", "nhan"], [[b, m, "nhãn"] for b, m in ma_thieu])
    return CLEAN.clean_dataset(STUDY, _csv(tmp_path / "du_lieu.csv", COT_RONG, hang),
                               dictionary_path=_tu_dien(tmp_path / "td", **k), exports_root=ex)


# ─────────────────────────── làm sạch ───────────────────────────


def test_bang_rong_cua_form_lap_sach_thi_san_sang_khoa(tmp_path):
    rp = _lam_sach(tmp_path, [HAI_LAN, MOT_LAN, KHONG])
    assert rp["query_summary"] == {}, rp["query_summary"]
    assert rp["status"] == CLEAN.CLEAN_READY_STATUS and rp["ready_for_lock"] is True
    assert rp["branching_logic"]["o_lap_trong_dung"] == 3 + 6 + 9


def test_khong_khai_nhom_lap_thi_van_bi_chan_nhu_cu(tmp_path):
    rp = _lam_sach(tmp_path, [HAI_LAN], nhom_lap=())
    assert rp["ready_for_lock"] is False


@pytest.mark.parametrize("sua, loai, cot", [
    ({5: "5"}, "range_low", "creat_1_gt"),  # giá trị ngoài cận ở ô ảo
    ({4: "7"}, None, "creat_1_co"),  # mã lạ ở ô ảo
    ({3: "2025-12-31"}, "range_low", "creat_1_ngay"),  # ngày trước kỳ nghiên cứu
    ({6: "2027-01-01"}, "range_high", "creat_2_ngay"),  # ngày sau kỳ nghiên cứu
    ({4: "0"}, "value_when_branch_hidden", "creat_1_gt"),  # nhánh viết lại theo từng ô
    ({2: "1"}, "repeat_count_mismatch", "so_lan_creat"),  # khai 1, tệp có 2
    ({2: "3"}, "repeat_count_mismatch", "so_lan_creat"),  # khai 3, tệp có 2
    ({8: ""}, "missing_required_value", "creat_2_gt"),  # ô có thật nhưng bỏ trống câu bắt buộc
])
def test_loi_o_cot_rong_ao_deu_sinh_truy_van(tmp_path, sua, loai, cot):
    h = [sua.get(i, v) for i, v in enumerate(HAI_LAN)]
    rp = _lam_sach(tmp_path, [h])
    with open(tmp_path / "exports" / STUDY / rp["query_log"], encoding="utf-8", newline="") as f:
        q = [r for r in csv.DictReader(f) if r["status"] == "open"]
    loi = {(r["issue_type"], r["column"]) for r in q}
    assert rp["ready_for_lock"] is False
    assert any(c == cot and (loai is None or t == loai) for t, c in loi), loi


def test_ma_thieu_khai_cho_truong_dai_ap_cho_moi_o(tmp_path):
    h = list(HAI_LAN)
    h[8] = "KDD"
    assert _lam_sach(tmp_path / "a", [h])["ready_for_lock"] is False
    rp = _lam_sach(tmp_path / "b", [h], ma_thieu=[("creat_gt", "KDD")])
    assert rp["query_summary"] == {} and rp["ready_for_lock"] is True


@pytest.mark.parametrize("nhom, chu", [
    ((("creat", "form_khong_co", "creat_ngay", "3", "so_lan_creat", ""),), "nhom_lap_khong_khop_tu_dien"),
    ((("creat", "ket_qua_creat", "creat_ngay", "ba", "so_lan_creat", ""),), "nhom_lap_invalid"),
])
def test_khai_nhom_lap_sai_thi_chan_khong_doan(tmp_path, nhom, chu):
    rp = _lam_sach(tmp_path, [HAI_LAN], nhom_lap=nhom)
    assert rp["ready_for_lock"] is False and chu in json.dumps(rp, ensure_ascii=False)
    assert any(chu in x for x in G5Q._read_redcap_dictionary(tmp_path / "td" / "tu_dien.csv")["issues"])


def test_cong_g5_nhan_cot_rong_ao_va_khong_doi_truong_dang_dai(tmp_path):
    td = G5Q._read_redcap_dictionary(_tu_dien(tmp_path))
    assert td["issues"] == []
    assert set(COT_RONG) <= set(td["export_names"])
    assert "creat_gt" not in td["required_names"] and "creat_3_ngay" in td["required_names"]


# ─────────────────────────── DMP, ngưỡng, băm SAP ───────────────────────────


def test_nhan_nguoi_lam_o_viec_da_xong_khong_phai_o_trong():
    xong = "- [x] **[CẦN BÁC SĨ + ĐỘI NC]** Thu thập dữ liệu thật theo CRF\n"
    assert G5Q.dmp_o_trong_muc_song(xong) == []
    assert len(G5Q.dmp_o_trong_muc_song(xong.replace("[x]", "[ ]"))) == 1  # việc chưa xong vẫn đếm
    assert len(G5Q.dmp_o_trong_muc_song("- [x] **[CẦN BÁC SĨ]** Ngày khoá: [CẦN BÁC SĨ ĐIỀN]\n")) == 1  # ô trong chữ


def test_nhac_khai_nguong_truoc_khi_do(tmp_path):
    assert G5Q.nhac_khai_nguong(STUDY, tmp_path) == ""  # chưa phải thư mục đề tài
    p = tmp_path / "study_meta.json"
    p.write_text("{}", encoding="utf-8", newline="\n")
    assert "nguong_sai_nhap_lieu" in G5Q.nhac_khai_nguong(STUDY, tmp_path)
    p.write_text(json.dumps({"gate_params": {"G5": {"nguong_sai_nhap_lieu": {
        "ty_le_toi_da": 0.005, "khai_luc": "2026-01-01T08:00:00"}}}}), encoding="utf-8", newline="\n")
    assert G5Q.nhac_khai_nguong(STUDY, tmp_path) == ""


def test_so_sanh_nhap_kep_tu_choi_khi_chua_khai_nguong(tmp_path, monkeypatch):
    import types

    monkeypatch.setattr(NLE, "_nhac_nguong", lambda study: "chưa khai ngưỡng")
    a = types.SimpleNamespace(study=STUDY, excel1=str(tmp_path / "a.xlsx"), excel2=str(tmp_path / "b.xlsx"), ra="")
    with pytest.raises(NLE.TuChoi, match="chưa so nhập kép"):
        NLE.lenh_so_sanh(a)


def test_dong_bam_hop_dong_do_may_chen_khong_lam_dac_ta_g6_lech(tmp_path):
    sap = tmp_path / "SAP.md"
    goc = "# SAP\n\n## PHẦN 1\nMô hình chính.\n\n## PHẦN 5 — KHOÁ\n╔═══╗\n║ PHIÊN BẢN 1.0 ║\n╚═══╝\n"
    bam = hashlib.sha256(goc.encode("utf-8")).hexdigest()
    sap.write_text(goc, encoding="utf-8", newline="\n")
    assert CS6.sap_khop_bam(sap, bam)
    co_dong = HD.chen_dong_bam(goc, STUDY, "a" * 64)
    assert co_dong and co_dong != goc
    sap.write_text(co_dong, encoding="utf-8", newline="\n")
    assert CS6.sap_khop_bam(sap, bam)
    sap.write_text(co_dong.replace("Mô hình chính", "Mô hình phụ"), encoding="utf-8", newline="\n")
    assert not CS6.sap_khop_bam(sap, bam)


def test_bo_khoa_dung_chung_cach_mo_rong(tmp_path):
    """Bộ khoá đọc từ điển qua ĐÚNG `clean_research_dataset._load_dictionary` — không có bản sao thứ hai."""
    ten = {r["name"] for r in LOCK.CLEAN._load_dictionary(_tu_dien(tmp_path))["variables"]}
    assert set(COT_RONG) <= ten


def test_cong_g7_dung_cung_phep_so_bam_sap(tmp_path):
    """Dòng băm máy chèn không làm G7 báo «SAP đã ĐỔI»; sửa chữ của SAP thì vẫn báo."""
    import g7_quality_gate as G7Q

    sap = tmp_path / f"G4_A5_SAP_FINAL_{STUDY}.md"
    goc = "# SAP\n\n## PHẦN 5 — KHOÁ\n╔═══╗\n║ PHIÊN BẢN 1.0 ║\n╚═══╝\n"
    sap.write_text(HD.chen_dong_bam(goc, STUDY, "b" * 64), encoding="utf-8", newline="\n")
    (tmp_path / G7Q.TEP_DAC_TA_G6).write_text(json.dumps({
        "nguon_sap": sap.name, "sha256_sap": hashlib.sha256(goc.encode("utf-8")).hexdigest(), "phan_tich": []}),
        encoding="utf-8", newline="\n")
    assert "SAP đã ĐỔI" not in str((G7Q.doi_chieu_do_nhay_g6(tmp_path, "") or {}).get("evidence"))
    sap.write_text(sap.read_text(encoding="utf-8") + "Thêm một câu.\n", encoding="utf-8", newline="\n")
    assert "SAP đã ĐỔI" in G7Q.doi_chieu_do_nhay_g6(tmp_path, "")["evidence"]


def test_bao_cao_lech_cua_may_nhap_tu_choi_khi_chua_khai_nguong(monkeypatch):
    import types

    import nhap_lieu_cuc_bo as NCB

    monkeypatch.setattr(NLE, "_nhac_nguong", lambda study: "chưa khai ngưỡng")
    monkeypatch.setattr(NCB, "_mo_kho", lambda args: types.SimpleNamespace())
    with pytest.raises(NCB.TuChoi, match="chưa đo tỷ lệ lệch"):
        NCB.lenh_bao_cao_lech(types.SimpleNamespace(study=STUDY))
