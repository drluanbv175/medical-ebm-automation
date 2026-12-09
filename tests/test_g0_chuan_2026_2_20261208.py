"""Chuẩn G0-2026.2 — bác sĩ duyệt phương án (b) của gói quyết định cổng G0 ngày 08/12/2026.

Lời duyệt nguyên văn: «(b) Duyệt (i)+(ii)+(iii) (Recommended)».
- (i) G0-AUTO-09 (NTC-G0-2): T3/T4 phải có và đạt kiểm máy; T4 theo `g0/khoang_trong/v2` nêu đặc trưng PICOS + lý do
  khoảng trống theo khung Robinson 2011 (PMID 21937195) + tổng quan hệ thống làm nền đã sàng ở T3 (Lund 2016, PMID
  27797786).
- (ii) NTC-G0-1: khung câu hỏi phù hợp loại đề tài (PICO/PECO, PCC, SPIDER…) đủ thành phần của khung đó (G0-HUMAN-01).
- (iii) NTC-G0-6 + G0-HUMAN-09: kết cục chính đối chiếu bộ kết cục cốt lõi (COMET Handbook v1.0, PMID 28681707) và nêu
  vì sao quan trọng với người bệnh.
- Hiệu lực TIẾN CỨU từ 2026-12-08: G0 khoá trước ngày đó, không mở bởi CAPA, nội dung còn khớp dấu khoá ⇒ hai tiêu chí
  mới vẫn được chấm nhưng nằm ở `chuan_moi_chua_ap`, không hạ trạng thái.
"""
from __future__ import annotations

import copy
import json
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))

import g0_quality_gate as G0Q  # noqa: E402
import g0_tong_hop as GT  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402
import so_khoa as SK  # noqa: E402
from _chuoi_da_chot import ghi_t3_t4_hop_le  # noqa: E402
from test_g0_quality_gate_20260728 import (  # noqa: E402
    T3_T4_DAT,
    _artifact_text,
    _checkpoint,
    _confirmed_g0_meta,
)

STUDY = "S-G0-2026-2"


def _chot(g0: dict, cp: dict | None = None) -> dict:
    g0 = copy.deepcopy(g0)
    g0["dau_van_tay_chot"] = G0Q.dau_van_tay_g0(cp or _checkpoint(), {"gate_params": {"G0": g0}})
    return g0


def _cham(g0=None, t3_t4=T3_T4_DAT, **kw):
    g0 = _chot(g0 if g0 is not None else _confirmed_g0_meta())
    return G0Q.evaluate_g0_quality(checkpoint=_checkpoint(), meta={"gate_params": {"G0": g0}},
                                   artifact_text=_artifact_text(), registry_check=_checkpoint().get("registry_check"),
                                   t3_t4_check=t3_t4, **kw)


def _row(r, tid):
    return next(c for c in r["automatic_criteria"] + r["human_criteria"] if c["id"] == tid)


def _g0_khung(khung: str, qtype: str, **truong) -> dict:
    g0 = _confirmed_g0_meta()
    for k in ("population", "intervention", "comparison", "outcomes"):
        g0.pop(k, None)
    g0.update({"khung_cau_hoi": khung, "question_type": qtype, "test_type": "descriptive",
               "hypothesis_h0": "Không áp dụng — mô tả", "hypothesis_h1": "Không áp dụng — mô tả",
               "expected_direction": "Không áp dụng",
               "descriptive_justification": "Mục tiêu mô tả/khám phá, không so sánh nhóm", **truong})
    return g0


# ═══════════════════════════════ (ii) khung câu hỏi theo loại đề tài — G0-HUMAN-01 ═══════════════════════════════

def test_pico_mac_dinh_giu_nguyen_hanh_vi_cu():
    r = _cham()
    assert _row(r, "G0-HUMAN-01")["status"] == "PASS"
    assert _row(r, "G0-HUMAN-01")["evidence"] == "P/I/C/O đều có nội dung"
    assert r["khung_cau_hoi"] == "pico"


def test_pcc_du_thanh_phan_dat_thieu_concept_thi_review():
    g0 = _g0_khung("pcc", "descriptive", population="Người lớn ngoại trú", concept="Chăm sóc theo nhóm",
                   context="Phòng khám tuyến cuối")
    assert _row(_cham(g0), "G0-HUMAN-01")["status"] == "PASS"
    assert "khung PCC" in _row(_cham(g0), "G0-HUMAN-01")["evidence"]
    g0.pop("concept")
    row = _row(_cham(g0), "G0-HUMAN-01")
    assert row["status"] == "REVIEW" and "concept" in row["evidence"]


def test_spider_du_thanh_phan_dat():
    g0 = _g0_khung("spider", "qualitative", sample="Người bệnh ĐTĐ", phenomenon_of_interest="Trải nghiệm tự quản",
                   design="Phỏng vấn sâu", evaluation="Quan điểm, rào cản", research_type="Định tính")
    assert _row(_cham(g0), "G0-HUMAN-01")["status"] == "PASS"
    g0["research_type"] = "[CẦN BÁC SĨ ẤN ĐỊNH]"
    row = _row(_cham(g0), "G0-HUMAN-01")
    assert row["status"] == "REVIEW" and "research_type" in row["evidence"]


def test_khung_khong_so_sanh_voi_cau_hoi_hieu_ung_thi_review():
    g0 = _confirmed_g0_meta()
    g0.update({"khung_cau_hoi": "pcc", "concept": "x", "context": "y"})  # câu hỏi therapy
    row = _row(_cham(g0), "G0-HUMAN-01")
    assert row["status"] == "REVIEW" and "không hợp loại câu hỏi" in row["evidence"]


def test_khung_la_thi_review():
    g0 = _confirmed_g0_meta()
    g0["khung_cau_hoi"] = "picot"
    row = _row(_cham(g0), "G0-HUMAN-01")
    assert row["status"] == "REVIEW" and "không thuộc" in row["evidence"]


# ═══════════════════════════════ (i) G0-AUTO-09 — T3/T4 có và đạt kiểm máy ═══════════════════════════════════

def test_auto09_dat_khi_t3_t4_khong_loi():
    r = _cham()
    assert _row(r, "G0-AUTO-09")["status"] == "PASS"
    assert r["status"] == G0Q.STATUS_CONFIRMED, r["pending_actions"]


def test_auto09_loi_t3_hoac_t4_giu_du_thao():
    for kt in ({"loi_t3": ["thiếu PMID nền"], "loi_t4": []}, {"loi_t3": [], "loi_t4": ["thiếu lý do Robinson"]}):
        r = _cham(t3_t4=kt)
        row = _row(r, "G0-AUTO-09")
        assert row["status"] == "REVIEW" and ("T3 1 lỗi" in row["evidence"] or "T4 1 lỗi" in row["evidence"])
        assert r["status"] == G0Q.STATUS_DRAFT_READY


def test_auto09_khong_dinh_vi_duoc_thu_muc_thi_review_khong_phai_dat():
    r = _cham(t3_t4=None)
    row = _row(r, "G0-AUTO-09")
    assert row["status"] == "REVIEW" and "không định vị được" in row["evidence"]


def _thu_muc_de_tai(tmp_path: Path, t4_v1: bool = False, bo_t3: bool = False) -> Path:
    d = tmp_path / STUDY
    d.mkdir()
    cp = _checkpoint(study=STUDY)
    (d / "G0_checkpoint.json").write_text(json.dumps(cp, ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / f"G0_A1_PICO_FINER_{STUDY}.md").write_text(_artifact_text(), encoding="utf-8", newline="\n")
    ghi_t3_t4_hop_le(d, STUDY, cp["pubmed_results"]["all_pmids"])
    if t4_v1:
        p4 = d / GT.TEP_KHOANG_TRONG.format(study=STUDY)
        t4 = json.loads(p4.read_text(encoding="utf-8"))
        for k in ("dac_trung_picos", "ly_do_khoang_trong", "tong_quan_lam_nen"):
            t4.pop(k)
        t4["schema"] = "g0/khoang_trong/v1"
        p4.write_text(json.dumps(t4, ensure_ascii=False), encoding="utf-8", newline="\n")
    if bo_t3:
        (d / GT.TEP_TONG_HOP.format(study=STUDY)).unlink()
    g0 = _chot(_confirmed_g0_meta(), cp)
    (d / "study_meta.json").write_text(json.dumps({"gate_params": {"G0": g0}}, ensure_ascii=False),
                                       encoding="utf-8", newline="\n")
    return d


def test_auto09_doc_tep_that_trong_thu_muc_de_tai(tmp_path):
    d = _thu_muc_de_tai(tmp_path)
    r = G0Q.evaluate_study(STUDY, d, write=False)
    assert _row(r, "G0-AUTO-09")["status"] == "PASS", _row(r, "G0-AUTO-09")
    assert r["status"] == G0Q.STATUS_CONFIRMED, r["pending_actions"]


def test_auto09_t4_chuan_cu_v1_thi_review(tmp_path):
    r = G0Q.evaluate_study(STUDY, _thu_muc_de_tai(tmp_path, t4_v1=True), write=False)
    row = _row(r, "G0-AUTO-09")
    assert row["status"] == "REVIEW" and "chuẩn cũ" in row["evidence"]
    assert r["status"] == G0Q.STATUS_DRAFT_READY


def test_auto09_vang_t3_la_loi_khong_phai_bo_qua(tmp_path):
    r = G0Q.evaluate_study(STUDY, _thu_muc_de_tai(tmp_path, bo_t3=True), write=False)
    row = _row(r, "G0-AUTO-09")
    assert row["status"] == "REVIEW" and "thiếu G0_TONG_HOP_BANG_CHUNG" in row["evidence"]


def test_kiem_t3_t4_vang_ca_hai_bao_ca_hai(tmp_path):
    l3, l4 = GT.kiem_t3_t4(tmp_path, STUDY, ["30000001"])
    assert l3 and l4 and "G0-T3" in l3[0] and "G0-T4" in l4[0]


def test_hoi_dong_t4_doi_chieu_tong_quan_nen_voi_t3(tmp_path):
    """Bảng trách nhiệm hội đồng dùng CÙNG phép đối chiếu với G0-AUTO-09: tổng quan nền ngoài T3 ⇒ lỗi T4."""
    d = _thu_muc_de_tai(tmp_path)
    assert HD.KIEM_NHIEM_VU["G0-T4"][1](d, STUDY) == []
    p4 = d / GT.TEP_KHOANG_TRONG.format(study=STUDY)
    t4 = json.loads(p4.read_text(encoding="utf-8"))
    t4["tong_quan_lam_nen"] = {"pmid": ["39999999"]}
    p4.write_text(json.dumps(t4, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert any("39999999 chưa được sàng ở T3" in x for x in HD.KIEM_NHIEM_VU["G0-T4"][1](d, STUDY))
    _, l4 = GT.kiem_t3_t4(d, STUDY, ["30000001"])
    assert any("39999999" in x for x in l4)


def test_phan_cong_hai_tieu_chi_moi_moi_tieu_chi_mot_chu():
    pc = HD.PHAN_CONG["G0"]
    assert pc["G0-AUTO-09"] == "G0-T4" and pc["G0-HUMAN-09"] == "PI@G0-T1"


# ═══════════════════════════════ (iii) G0-HUMAN-09 — bộ kết cục cốt lõi (COMET) ═══════════════════════════════

def _cos(**over):
    g0 = _confirmed_g0_meta()
    g0["bo_ket_cuc_cot_loi"] = {"ngay_tra": "2026-12-08", "ket_qua": "co_dung", "ten_bo": "COS-X",
                                "nguon": "PMID 28681707"}
    g0["bo_ket_cuc_cot_loi"].update(over)
    return g0


def test_human09_cac_ket_qua_hop_le_dat():
    assert _row(_cham(), "G0-HUMAN-09")["status"] == "PASS"  # chua_co (đồ gá chung)
    assert _row(_cham(_cos()), "G0-HUMAN-09")["status"] == "PASS"
    g0 = _cos(ket_qua="co_khong_dung", ly_do_khong_dung="Bộ cốt lõi cho nội trú, đề tài ngoại trú")
    row = _row(_cham(g0), "G0-HUMAN-09")
    assert row["status"] == "PASS" and "COS-X" in row["evidence"]
    for nguon in ("10.1186/s13063-017-1978-4", "doi:10.1186/s13063-017-1978-4", "https://www.comet-initiative.org/x",
                  "28681707"):
        assert _row(_cham(_cos(nguon=nguon)), "G0-HUMAN-09")["status"] == "PASS", nguon


def test_human09_tung_vi_pham_bi_bat():
    tuong_lai = (date.today() + timedelta(days=3)).isoformat()
    ca = {
        "thiếu khối": lambda g: g.pop("bo_ket_cuc_cot_loi"),
        "khối không phải object": lambda g: g.update(bo_ket_cuc_cot_loi="đã tra"),
        "kết quả lạ": lambda g: g["bo_ket_cuc_cot_loi"].update(ket_qua="co"),
        "thiếu ngày tra": lambda g: g["bo_ket_cuc_cot_loi"].pop("ngay_tra"),
        "ngày tra tương lai": lambda g: g["bo_ket_cuc_cot_loi"].update(ngay_tra=tuong_lai),
        "có COS thiếu tên": lambda g: g["bo_ket_cuc_cot_loi"].pop("ten_bo"),
        "có COS nguồn không phải PMID/DOI/URL": lambda g: g["bo_ket_cuc_cot_loi"].update(nguon="COMET"),
        "có COS không dùng thiếu lý do": lambda g: g["bo_ket_cuc_cot_loi"].update(ket_qua="co_khong_dung"),
        "thiếu câu quan trọng với người bệnh": lambda g: g.pop("ket_cuc_quan_trong_voi_nguoi_benh"),
        "không áp dụng với khung PICO": lambda g: g["bo_ket_cuc_cot_loi"].update(
            ket_qua="khong_ap_dung", ly_do="Đề tài cho rằng không có kết cục so sánh"),
    }
    for ten, sua in ca.items():
        g0 = _cos()
        g0["ket_cuc_quan_trong_voi_nguoi_benh"] = "Người bệnh trực tiếp cảm nhận"
        sua(g0)
        r = _cham(g0)
        assert _row(r, "G0-HUMAN-09")["status"] == "REVIEW", ten
        assert r["status"] == G0Q.STATUS_DRAFT_READY, ten
    # Ca khung PICO phải REVIEW vì ĐÚNG luật khung (lý do đã có nội dung thật) — fixture «ly_do="x"» cũ bị
    # _present() coi là trống nên REVIEW vì «thiếu ly_do», che mất chốt khung (đột biến G0M-H09-KAD-KHUNG sống sót).
    g0 = _cos()
    g0["ket_cuc_quan_trong_voi_nguoi_benh"] = "Người bệnh trực tiếp cảm nhận"
    ca["không áp dụng với khung PICO"](g0)
    ev = _row(_cham(g0), "G0-HUMAN-09")["evidence"]
    assert "chỉ dành cho khung PCC/SPIDER" in ev and "thiếu ly_do" not in ev, ev


def test_human09_khong_ap_dung_chi_cho_pcc_spider_va_can_ly_do():
    g0 = _g0_khung("pcc", "descriptive", population="Người lớn", concept="Mô hình chăm sóc", context="Ngoại trú")
    g0["bo_ket_cuc_cot_loi"] = {"ngay_tra": "2026-12-08", "ket_qua": "khong_ap_dung",
                                "ly_do": "Tổng quan phạm vi không có kết cục so sánh"}
    g0.pop("ket_cuc_quan_trong_voi_nguoi_benh", None)
    assert _row(_cham(g0), "G0-HUMAN-09")["status"] == "PASS"
    g0["bo_ket_cuc_cot_loi"].pop("ly_do")
    assert _row(_cham(g0), "G0-HUMAN-09")["status"] == "REVIEW"


def test_dau_van_tay_phu_truong_comet():
    """Sửa kết quả tra COMET sau khi PI xác nhận ⇒ dấu đổi ⇒ G0-HUMAN-07 đòi xác nhận lại."""
    g0 = _chot(_confirmed_g0_meta())
    g0["bo_ket_cuc_cot_loi"] = {"ngay_tra": "2026-12-08", "ket_qua": "co_dung", "ten_bo": "COS-Y",
                                "nguon": "PMID 28681707"}
    r = G0Q.evaluate_g0_quality(checkpoint=_checkpoint(), meta={"gate_params": {"G0": g0}},
                                artifact_text=_artifact_text(), registry_check=_checkpoint().get("registry_check"),
                                t3_t4_check=T3_T4_DAT)
    assert _row(r, "G0-HUMAN-07")["status"] == "REVIEW"


# ═══════════════════════════════ Hiệu lực TIẾN CỨU — không hạ G0 đã khoá trước 2026-12-08 ═══════════════════════

def _so_khoa(d: Path, khoa_luc: str, capa=None, bam=None) -> None:
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    b, tep = SK.noi_dung_khoa(d, "G0", meta)
    e = {"bam": bam or b, "khoa_luc": khoa_luc, "phien_ban_hien_hanh": 1,
         "phien_ban": [{"so": 1, "bam": bam or b, "khoa_luc": khoa_luc, "trang_thai": "hien_hanh", "tep": tep}]}
    if capa:
        e["mo_boi_capa"] = capa
    (d / "qms").mkdir(exist_ok=True)
    (d / "qms" / "SO_KHOA.json").write_text(json.dumps({"cong": {"G0": e}}, ensure_ascii=False), encoding="utf-8",
                                            newline="\n")


def _de_tai_cu_khoa(tmp_path: Path) -> Path:
    """G0 chốt theo chuẩn CŨ: T4 v1, chưa có trường COMET."""
    d = _thu_muc_de_tai(tmp_path, t4_v1=True)
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    g0 = meta["gate_params"]["G0"]
    for k in ("bo_ket_cuc_cot_loi", "ket_cuc_quan_trong_voi_nguoi_benh"):
        g0.pop(k)
    meta["gate_params"]["G0"] = _chot(g0, _checkpoint(study=STUDY))
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    return d


def test_khoa_truoc_ngay_hieu_luc_khong_bi_ha_nhung_van_hien(tmp_path):
    d = _de_tai_cu_khoa(tmp_path)
    _so_khoa(d, "2026-12-02T12:35:31Z")
    r = G0Q.evaluate_study(STUDY, d, write=False)
    assert r["status"] == G0Q.STATUS_CONFIRMED, r["pending_actions"]
    cm = r["chuan_moi_chua_ap"]
    assert cm["ban_chuan"] == G0Q.QUALITY_CONTRACT_VERSION and cm["ngay_hieu_luc"] == "2026-12-08"
    assert {t["id"] for t in cm["tieu_chi"]} == set(G0Q.TIEU_CHI_CHUAN_2026_2)
    assert all(t["status"] == "REVIEW" for t in cm["tieu_chi"]), "vẫn chấm thật, không tô xanh"
    assert "so_khoa.py mo" in cm["huong_dan"] and "--capa" in cm["huong_dan"]
    ids = {c["id"] for c in r["automatic_criteria"] + r["human_criteria"]}
    assert not (ids & G0Q.TIEU_CHI_CHUAN_2026_2)
    md = G0Q.write_quality_report(STUDY, tmp_path / "bc", r)
    assert "chưa áp cho phiên bản đang khoá" in md.read_text(encoding="utf-8")


def test_mo_boi_capa_thi_ap_day_du(tmp_path):
    d = _de_tai_cu_khoa(tmp_path)
    _so_khoa(d, "2026-12-02T12:35:31Z", capa="CAPA-20261208-01")
    r = G0Q.evaluate_study(STUDY, d, write=False)
    assert "chuan_moi_chua_ap" not in r and r["status"] == G0Q.STATUS_DRAFT_READY


def test_khoa_tu_ngay_hieu_luc_tro_di_thi_ap_day_du(tmp_path):
    d = _de_tai_cu_khoa(tmp_path)
    _so_khoa(d, "2026-12-08T00:00:01Z")
    r = G0Q.evaluate_study(STUDY, d, write=False)
    assert "chuan_moi_chua_ap" not in r and r["status"] == G0Q.STATUS_DRAFT_READY


def test_noi_dung_lech_dau_khoa_thi_khong_duoc_mien(tmp_path):
    d = _de_tai_cu_khoa(tmp_path)
    _so_khoa(d, "2026-12-02T12:35:31Z", bam="0" * 64)
    r = G0Q.evaluate_study(STUDY, d, write=False)
    assert "chuan_moi_chua_ap" not in r and r["status"] == G0Q.STATUS_DRAFT_READY


def test_so_khoa_hong_thi_ap_day_du(tmp_path):
    d = _de_tai_cu_khoa(tmp_path)
    (d / "qms").mkdir()
    (d / "qms" / "SO_KHOA.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    r = G0Q.evaluate_study(STUDY, d, write=False)
    assert "chuan_moi_chua_ap" not in r and r["status"] == G0Q.STATUS_DRAFT_READY


# ═══════════════════════════════ Nguyên tắc + nền chuẩn ═════════════════════════════════════════════════════════

def test_nguyen_tac_g0_khop_loi_duyet():
    d = json.loads((ROOT / "config" / "nguyen_tac_cong.json").read_text(encoding="utf-8"))
    g0 = {n["ma"]: n for n in d["cong"]["G0"]}
    assert g0["NTC-G0-1"]["noi_dung"].startswith(
        "Khung câu hỏi phù hợp loại đề tài (PICO/PECO, PCC, SPIDER…) đủ thành phần của khung đó")
    assert "G0-AUTO-09" in g0["NTC-G0-2"]["tieu_chi"]
    assert g0["NTC-G0-6"]["ten"] == ("Kết cục chính được đối chiếu bộ kết cục cốt lõi và quan trọng với người "
                                     "bệnh")
    assert g0["NTC-G0-6"]["tieu_chi"] == ["G0-HUMAN-09"] and "28681707" in g0["NTC-G0-6"]["can_cu"]
    # Lọc theo GÓI G0 (không chỉ theo ngày): cùng ngày 08/12 còn bản ghi «duyệt A» của gói NTD-00 cổng G5.
    loi = [x for x in d["duyet_anh_xa"] if x["ngay"] == "2026-12-08" and "gói quyết định cổng G0" in x["pham_vi"]]
    assert len(loi) == 3 and all(x["loi_bac_si"] == "(b) Duyệt (i)+(ii)+(iii) (Recommended)" for x in loi)
    assert "GRIPP2" in loi[-1]["pham_vi"] and "KHÔNG duyệt" in loi[-1]["pham_vi"]


def test_nen_chuan_co_nguon_moi():
    nen = " ".join(str(x) for x in G0Q._STANDARDS_BASIS)
    for dinh_danh in ("21937195", "27797786", "28681707", "22829486", "10.46658/JBIMES-24-01"):
        assert dinh_danh in nen, dinh_danh


def test_auto09_ngoai_le_khi_kiem_thi_review(tmp_path, monkeypatch):
    d = _thu_muc_de_tai(tmp_path)

    def _no(*_a, **_k):
        raise OSError("đĩa lỗi")

    monkeypatch.setattr(GT, "kiem_t3_t4", _no)
    row = _row(G0Q.evaluate_study(STUDY, d, write=False), "G0-AUTO-09")
    assert row["status"] == "REVIEW" and "không kiểm được T3/T4: OSError" in row["evidence"]


# ═══════════════════════════════ Checklist A1 PHẦN 6 + bộ sinh T4 giả lập ════════════════════════════════════════

def _phan6(meta: dict, out_dir: Path) -> str:
    import run_g0_auto as G0  # noqa: PLC0415
    from test_g0_tong_hop_bien_ban_20261010 import _results  # noqa: PLC0415

    res = _results()
    gaps = G0.analyze_evidence_gaps(res, "x", meta=meta, base_query="q")
    art = G0.generate_a1_artifact("x", STUDY, {"base": "q"}, res, gaps, "2026-12-08 09:00", meta=meta,
                                  out_dir=out_dir)
    return art.split("## PHẦN 6", 1)[1]


def test_a1_o_t3_t4_do_that(tmp_path):
    d = tmp_path / STUDY
    d.mkdir()
    meta = {"gate_params": {"G0": _confirmed_g0_meta()}}
    assert "☐ T3 (G0_TONG_HOP) và T4 (G0_KHOANG_TRONG v2)" in _phan6(meta, d)
    ghi_t3_t4_hop_le(d, STUDY, [f"{30000000 + i}" for i in range(12)])
    assert "☑ T3 (G0_TONG_HOP) và T4 (G0_KHOANG_TRONG v2) có và đạt kiểm máy (G0-AUTO-09)" in _phan6(meta, d)


def test_a1_o_comet_va_khung(tmp_path):
    d = tmp_path / STUDY
    d.mkdir()
    g0 = _confirmed_g0_meta()
    assert "☑ Đối chiếu bộ kết cục cốt lõi (COMET)" in _phan6({"gate_params": {"G0": g0}}, d)
    g0.pop("ket_cuc_quan_trong_voi_nguoi_benh")
    assert "☐ Đối chiếu bộ kết cục cốt lõi (COMET)" in _phan6({"gate_params": {"G0": g0}}, d)
    assert "☑ PICO/PECO 4 thành phần" in _phan6({"gate_params": {"G0": g0}}, d)
    pcc = _g0_khung("pcc", "descriptive", population="Người lớn", concept="Mô hình chăm sóc")
    p6 = _phan6({"gate_params": {"G0": pcc}}, d)
    assert "☐ PCC 3 thành phần" in p6 and "PICO/PECO 4 thành phần" not in p6
    pcc["context"] = "Ngoại trú"
    assert "☑ PCC 3 thành phần" in _phan6({"gate_params": {"G0": pcc}}, d)


def test_bo_sinh_t4_gia_lap_lay_tong_quan_nen_tu_t3(tmp_path):
    import gia_lap_van_ban_tac_tu as VB  # noqa: PLC0415

    d = _thu_muc_de_tai(tmp_path)
    g0 = {"gate_params": {"G0": _confirmed_g0_meta()}}
    kt = VB.soan_khoang_trong(d, STUDY, g0, date(2026, 12, 8))
    assert "khong_co" in kt["tong_quan_lam_nen"] and kt["schema"] == GT.SCHEMA_KHOANG_TRONG
    p3 = d / GT.TEP_TONG_HOP.format(study=STUDY)
    t3 = json.loads(p3.read_text(encoding="utf-8"))
    t3["nguon_bo_sung"] = [{"pmid": "32992600", "tieu_de": "SR", "thiet_ke_that": "Tổng quan hệ thống (loại xuất bản "
                            "PubMed)", "lien_quan": "gian_tiep", "tom_tat": "x", "cach_tim": "PubMed · 2026-12-08"}]
    p3.write_text(json.dumps(t3, ensure_ascii=False), encoding="utf-8", newline="\n")
    kt = VB.soan_khoang_trong(d, STUDY, g0, date(2026, 12, 8))
    assert kt["tong_quan_lam_nen"] == {"pmid": ["32992600"]}
    assert GT.kiem_khoang_trong(kt, GT.pmid_da_sang(t3)) == []
    assert kt["dac_trung_picos"] and kt["ly_do_khoang_trong"][0]["ly_do"] in GT.LY_DO_KHOANG_TRONG
