"""M2 khoá hệ G0 (08/12/2026) — nháp câu hỏi của máy `G0_NHAP_CAU_HOI_<mã>.json` (agent `cau-hoi-nghien-cuu`, G0-T1).

Hở (c) của báo cáo đánh giá cổng G0 08/12: PI phải tự viết câu hỏi từ khung trống dù T3 đã đọc bài và T4 đã nêu khoảng
trống — máy không đề xuất phương án nào. M2 thêm tệp NHÁP tuỳ chọn: 2–3 phương án (đủ thành phần khung, loại câu hỏi,
một kết cục chính, H0/H1 khi có so sánh, điểm yếu, căn cứ PMID đã sàng ở T3). Bất biến kiểm ở đây:
- máy KHÔNG ghi `gate_params`, KHÔNG ghi lựa chọn của PI (khoá «da_chon»… bị chặn);
- tệp vắng ⇒ A1 và kiểm máy y như trước (đề tài cũ/đã khoá như BTM không đổi);
- PI đã chốt ⇒ A1 chỉ còn một dòng «lịch sử», không trình lại phương án;
- luật khung–loại dùng CHUNG bảng của G0-HUMAN-01 (không có luật thứ hai lệch nhau).
Kiểm hành vi, không gọi mạng.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import g0_quality_gate as G0Q  # noqa: E402
import g0_tong_hop as GT  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402
import run_g0_auto as G0  # noqa: E402
from test_g0_tong_hop_bien_ban_20261010 import PMIDS, _Rec, _results, _tong_hop_hop_le  # noqa: E402

STUDY = "S-G0M2"


def _nhap() -> dict:
    """Nháp hợp lệ: khung PICO, hai phương án điều trị, căn cứ là PMID đã sàng ở T3 (`_tong_hop_hop_le`)."""
    return {
        "schema": GT.SCHEMA_NHAP_CAU_HOI, "nguoi_soan": "cau-hoi-nghien-cuu", "ngay_soan": "2026-12-08",
        "nhan": "Máy đề xuất — PI chọn/sửa rồi tự ghi gate_params.G0",
        "khung_cau_hoi": "pico",
        "phuong_an": [
            {"ma": "A", "question_type": "treatment",
             "thanh_phan": {"population": "Người bệnh ngoại trú", "intervention": "Hẹn giờ khám",
                            "comparison": "Khám theo thứ tự đến", "outcomes": "Hài lòng"},
             "ket_cuc_chinh": "Điểm hài lòng chung lúc ra về",
             "gia_thuyet": {"h0": "Không khác biệt điểm hài lòng", "h1": "Hẹn giờ tăng điểm hài lòng"},
             "diem_manh": "Bám khoảng trống bối cảnh ở T4", "diem_yeu": "Cần hai nhóm, khó ngẫu nhiên hoá",
             "pmid": ["34445940"]},
            {"ma": "B", "question_type": "descriptive",
             "thanh_phan": {"population": "Người bệnh ngoại trú", "intervention": "Không can thiệp",
                            "comparison": "Không có nhóm so sánh — mô tả", "outcomes": "Tỷ lệ hài lòng"},
             "ket_cuc_chinh": "Tỷ lệ hài lòng chung",
             "diem_manh": "Khả thi trong một năm", "diem_yeu": "Không trả lời câu hỏi nhân quả",
             "pmid": ["34445940", "32992600"]},
        ],
    }


def _ghi(d: Path, ten: str, obj) -> None:
    (d / ten.format(study=STUDY)).write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8", newline="\n")


# ═══════════════════════════════ bộ kiểm cấu trúc ═══════════════════════════════

def test_nhap_hop_le_khong_loi():
    assert GT.kiem_nhap_cau_hoi(_nhap()) == []
    assert GT.kiem_nhap_cau_hoi(_nhap(), GT.pmid_da_sang(_tong_hop_hop_le())) == []


@pytest.mark.parametrize("ten, sua, mau", [
    ("sai schema", lambda d: d.update(schema="g0/nhap/v0"), "«schema» phải là"),
    ("thiếu người soạn", lambda d: d.pop("nguoi_soan"), "thiếu «nguoi_soan»"),
    ("ngày tương lai", lambda d: d.update(ngay_soan="2999-01-01"), "«ngay_soan» phải là ngày ISO"),
    ("thiếu nhãn máy đề xuất", lambda d: d.update(nhan="Câu hỏi nghiên cứu"), "«máy đề xuất»"),
    ("máy ghi lựa chọn PI", lambda d: d.update(da_chon="A"), "máy KHÔNG ghi lựa chọn của PI"),
    ("máy ghi pi_chon", lambda d: d.update(pi_chon="B"), "máy KHÔNG ghi lựa chọn của PI"),
    ("khung lạ", lambda d: d.update(khung_cau_hoi="xyz"), "«khung_cau_hoi» «xyz» không thuộc"),
    ("một phương án", lambda d: d["phuong_an"].pop(), "2–3 phương án"),
    ("bốn phương án", lambda d: d["phuong_an"].extend(copy.deepcopy(d["phuong_an"])), "2–3 phương án"),
    ("phuong_an không phải list", lambda d: d.update(phuong_an={"A": 1}), "2–3 phương án"),
    ("thiếu mã", lambda d: d["phuong_an"][0].pop("ma"), "thiếu «ma»"),
    ("trùng mã", lambda d: d["phuong_an"][1].update(ma="A"), "trùng mã"),
    ("thiếu thành phần C", lambda d: d["phuong_an"][0]["thanh_phan"].pop("comparison"),
     "thiếu thành phần khung PICO: comparison"),
    ("loại câu hỏi lạ", lambda d: d["phuong_an"][0].update(question_type="xyz"), "«question_type» «xyz»"),
    ("kết cục chính là danh sách", lambda d: d["phuong_an"][0].update(ket_cuc_chinh=["a", "b"]),
     "MỘT kết cục"),
    ("thiếu H1 khi có so sánh", lambda d: d["phuong_an"][0]["gia_thuyet"].pop("h1"), "cần «gia_thuyet»"),
    ("thiếu điểm yếu", lambda d: d["phuong_an"][1].update(diem_yeu=" "), "thiếu «diem_yeu»"),
    ("khẳng định tuyệt đối", lambda d: d["phuong_an"][0].update(diem_manh="Chưa có nghiên cứu nào ở VN"),
     "khẳng định tuyệt đối"),
    ("không có PMID", lambda d: d["phuong_an"][0].update(pmid=[]), "«pmid» cần ≥ 1 PMID"),
    ("PMID sai dạng", lambda d: d["phuong_an"][0].update(pmid=["PMID123"]), "«pmid» cần ≥ 1 PMID"),
    ("hai phương án trùng nội dung", lambda d: d["phuong_an"].__setitem__(
        1, {**copy.deepcopy(d["phuong_an"][0]), "ma": "B"}), "trùng nội dung với phương án «A»"),
    ("khuyến nghị trỏ mã không có", lambda d: d.update(khuyen_nghi={"ma": "Z", "ly_do": "x"}), "«khuyen_nghi»"),
    ("khuyến nghị thiếu lý do", lambda d: d.update(khuyen_nghi={"ma": "A"}), "«khuyen_nghi»"),
    ("ngày dd/mm/yyyy", lambda d: d["phuong_an"][0].update(diem_manh="Đo ngày 01/02/2026"), "dd/mm/yyyy"),
])
def test_moi_vi_pham_bi_bat(ten, sua, mau):
    d = _nhap()
    sua(d)
    loi = GT.kiem_nhap_cau_hoi(d)
    assert any(mau in x for x in loi), f"{ten}: {loi}"


def test_khung_pcc_cau_hoi_co_so_sanh_bi_bat_cung_luat_g0_human_01():
    """PCC/SPIDER không có so sánh/kết cục ⇒ không dùng cho loại có so sánh — CÙNG bảng `_KHUNG_KHONG_SO_SANH` và
    `_QUESTION_TYPES_CO_GIA_THUYET` của G0-HUMAN-01 (không có luật thứ hai)."""
    d = _nhap()
    d["khung_cau_hoi"] = "pcc"
    for pa in d["phuong_an"]:
        pa["thanh_phan"] = {"population": "Người lớn", "concept": "Hài lòng", "context": "Ngoại trú"}
    d["phuong_an"][1]["thanh_phan"]["concept"] = "Trải nghiệm chờ khám"
    loi = GT.kiem_nhap_cau_hoi(d)
    assert any("«A»" in x and "không hợp loại câu hỏi «treatment»" in x for x in loi), loi
    assert not any("«B»" in x and "không hợp loại" in x for x in loi), "mô tả hợp khung PCC"
    assert not any("MỘT kết cục" in x for x in loi), "PCC không đòi kết cục chính"
    assert G0Q._KHUNG_KHONG_SO_SANH == frozenset({"pcc", "spider"})


def test_khuyen_nghi_hop_le_duoc_nhan():
    d = _nhap()
    d["khuyen_nghi"] = {"ma": "B", "ly_do": "Khả thi hơn trong nguồn lực hiện có"}
    assert GT.kiem_nhap_cau_hoi(d) == []


def test_pmid_ngoai_t3_bi_bat_khi_co_t3():
    d = _nhap()
    d["phuong_an"][0]["pmid"] = ["39999999"]
    assert GT.kiem_nhap_cau_hoi(d) == [], "chưa có T3 thì chỉ kiểm dạng"
    loi = GT.kiem_nhap_cau_hoi(d, GT.pmid_da_sang(_tong_hop_hop_le()))
    assert any("39999999 chưa được sàng ở T3" in x for x in loi), loi


def test_khong_phai_object():
    assert GT.kiem_nhap_cau_hoi([]) == ["nháp câu hỏi G0-T1: không phải object JSON"]


# ═══════════════════════════════ kiểm máy cấp nhiệm vụ G0-T1 ═══════════════════════════════

def test_kiem_may_g0_t1_tep_vang_thi_khong_co_viec(tmp_path):
    assert "G0-T1" in HD.KIEM_NHIEM_VU
    assert HD.KIEM_NHIEM_VU["G0-T1"][1](tmp_path, STUDY) == []


def test_kiem_may_g0_t1_doi_chieu_t3(tmp_path):
    _ghi(tmp_path, GT.TEP_NHAP_CAU_HOI, _nhap())
    assert HD.KIEM_NHIEM_VU["G0-T1"][1](tmp_path, STUDY) == []
    _ghi(tmp_path, GT.TEP_TONG_HOP, _tong_hop_hop_le())
    assert HD.KIEM_NHIEM_VU["G0-T1"][1](tmp_path, STUDY) == []
    d = _nhap()
    d["phuong_an"][1]["pmid"] = ["39999999"]
    _ghi(tmp_path, GT.TEP_NHAP_CAU_HOI, d)
    assert any("39999999" in x for x in HD.KIEM_NHIEM_VU["G0-T1"][1](tmp_path, STUDY))


def test_kiem_may_g0_t1_tep_hong(tmp_path):
    (tmp_path / GT.TEP_NHAP_CAU_HOI.format(study=STUDY)).write_text("{hỏng", encoding="utf-8", newline="\n")
    loi = HD.KIEM_NHIEM_VU["G0-T1"][1](tmp_path, STUDY)
    assert loi and "không đọc được" in loi[0]


def test_nhap_khong_nam_trong_dau_ra_bat_buoc():
    """Tệp TUỲ CHỌN: không đưa vào `dau_ra` của G0-T1 ⇒ vắng không thành «thiếu đầu ra» (đề tài đã khoá không tụt)."""
    nv = {n["ma"]: n for n in HD.NHIEM_VU["G0"]}
    assert "G0_NHAP_CAU_HOI_<mã>.json" not in nv["G0-T1"]["dau_ra"]


# ═══════════════════════════════ trình bày trong A1 ═══════════════════════════════

def _a1(out_dir, meta=None) -> str:
    res = _results(n_obs=0)
    res["observational"] = [_Rec(p) for p in PMIDS]
    res["all_pmids"] = list(PMIDS)
    gaps = G0.analyze_evidence_gaps(res, "x", meta=meta, base_query="q")
    return G0.generate_a1_artifact("x", STUDY, {"base": "q"}, res, gaps, "2026-12-08 09:00", meta=meta,
                                   out_dir=out_dir)


def test_a1_khong_co_nhap_thi_y_nhu_truoc(tmp_path):
    """Tệp vắng ⇒ khối rỗng ⇒ A1 từng byte như khi không có M2 (so với out_dir=None ở cùng đầu vào)."""
    assert GT.khoi_nhap_cau_hoi(tmp_path, STUDY) == ""
    assert GT.khoi_nhap_cau_hoi(None, STUDY) == ""
    assert _a1(tmp_path) == _a1(tmp_path.parent / "khong-co")
    assert "Nháp câu hỏi" not in _a1(tmp_path)


def test_a1_trinh_bay_nhap_khi_chua_chot(tmp_path):
    _ghi(tmp_path, GT.TEP_TONG_HOP, _tong_hop_hop_le())
    _ghi(tmp_path, GT.TEP_NHAP_CAU_HOI, _nhap())
    art = _a1(tmp_path)
    assert "MÁY ĐỀ XUẤT" in art and "**Phương án A**" in art and "**Phương án B**" in art
    assert "Máy không ghi `gate_params`" in art
    assert "Điểm yếu: Không trả lời câu hỏi nhân quả" in art and "PMID 32992600" in art
    assert "còn lỗi cấu trúc" not in art
    # Khối nháp nằm TRONG phần 1, trước khung PICO trống.
    assert art.index("## PHẦN 1") < art.index("**Phương án A**") < art.index("CÂU HỎI NGHIÊN CỨU (dự thảo")
    import re
    assert re.search(r"\b\d{2}[/-]\d{2}[/-](19|20)\d{2}\b", art) is None, "không vấp guardrail R2"


def test_a1_nhap_loi_thi_hien_canh_bao(tmp_path):
    d = _nhap()
    d["da_chon"] = "A"
    _ghi(tmp_path, GT.TEP_NHAP_CAU_HOI, d)
    art = _a1(tmp_path)
    assert "Nháp câu hỏi còn lỗi cấu trúc" in art and "máy KHÔNG ghi lựa chọn của PI" in art


def test_khoi_da_chot_chi_con_dong_lich_su(tmp_path):
    _ghi(tmp_path, GT.TEP_NHAP_CAU_HOI, _nhap())
    khoi = GT.khoi_nhap_cau_hoi(tmp_path, STUDY, da_chot=True)
    assert "chỉ còn là lịch sử" in khoi and "Phương án" not in khoi


def test_khoi_tep_hong_bao_loi_doc(tmp_path):
    (tmp_path / GT.TEP_NHAP_CAU_HOI.format(study=STUDY)).write_text("[", encoding="utf-8", newline="\n")
    assert "không đọc được" in GT.khoi_nhap_cau_hoi(tmp_path, STUDY)


def test_may_khong_ghi_gate_params(tmp_path):
    """Dựng A1 với nháp KHÔNG được đụng study_meta.json (nơi duy nhất PI ghi câu hỏi đã chốt)."""
    meta_p = tmp_path / "study_meta.json"
    meta_p.write_text(json.dumps({"gate_params": {"G0": {}}}), encoding="utf-8", newline="\n")
    truoc = meta_p.read_bytes()
    _ghi(tmp_path, GT.TEP_NHAP_CAU_HOI, _nhap())
    _a1(tmp_path)
    HD.KIEM_NHIEM_VU["G0-T1"][1](tmp_path, STUDY)
    assert meta_p.read_bytes() == truoc
