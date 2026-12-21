"""G2 + nhất quán xuyên cổng: phân loại THỬ NGHIỆM theo biến thể thiết kế (08/12/2026).

Bác sĩ (08/12/2026): «Thực hiện tác vụ này tại đây: "G2 + nhất quán xuyên cổng: phân loại thử nghiệm theo biến thể"».

Lỗi gốc (lộ khi khoá hệ G8): thử nghiệm một nhánh (`single_arm`) và can thiệp có nhóm chứng không ngẫu nhiên
(`quasi_experimental`) chạy trên mã chuỗi «cohort» nên G2 khai WHO TRDS mục 15 «Observational», mục 13 «no
prospectively assigned intervention», không đòi kế hoạch an toàn, không đòi các yếu tố đồng thuận của thử nghiệm
(ICH E6(R3) 2.8.10), cho xin miễn phiếu đồng ý; còn `nhat_quan_xuyen_cong` mong đợi Observational ⇒ đăng ký khai ĐÚNG
«Interventional» lại bị báo LỆCH CỨNG. Theo ICMJE, thử nghiệm là mọi nghiên cứu phân bổ TIẾN CỨU người tham gia vào can
thiệp «with or without concurrent comparison or control groups». Nay mọi nơi phân loại qua MỘT nguồn
`bien_the_thiet_ke.phan_loai_de_tai` (mã chuỗi + biến thể + lời khai `gate_params.G1.interventional`, lùi về
`gate_params.G8.interventional`). Trước–sau / chuỗi thời gian gián đoạn chưa khai ⇒ None (G2 REVIEW, nhất quán CẦN XEM).

Mỗi test nhắm MỘT dòng quyết định (tên test ghi mã đột biến trong `config/dot_bien_dinh_ky.json`, tiền tố G2P-).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bien_the_thiet_ke as BTTK  # noqa: E402
import g2_quality_gate as G2Q  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import run_g2_auto as R2  # noqa: E402
import run_pipeline as RP  # noqa: E402

from tests.de_tai_tam import ten_tam  # noqa: E402

STUDY = "TEST-G2P"


def _meta(ma_chuoi="cohort", bien_the=None, g1=None, g8=None, g2=None):
    g1_ = {"design": ma_chuoi, **(g1 or {})}
    if bien_the:
        g1_["bien_the_thiet_ke"] = {"ma": bien_the}
    gp = {"G1": g1_}
    if g8 is not None:
        gp["G8"] = g8
    if g2 is not None:
        gp["G2"] = g2
    return {"design_code": ma_chuoi, "gate_params": gp}


MOT_NHANH = _meta(bien_the="single_arm")
QUASI = _meta(bien_the="quasi_experimental")
TRUOC_SAU = _meta(bien_the="before_after")
ITS = _meta("cross_sectional", bien_the="interrupted_time_series")
THUAN_TAP = _meta()


# ── bien_the_thiet_ke: lời khai và phân loại ─────────────────────────────────────────────────────────────────────
def test_g2p_khai_doc_g1_va_g8():
    """G2P-KHAI-DOC — khoá chuẩn G1, G8 là nguồn lùi; chỉ bool là lời khai."""
    assert BTTK.khai_can_thiep(_meta(g1={"interventional": True})) == (True, False)
    assert BTTK.khai_can_thiep(_meta(g8={"interventional": False})) == (False, False)
    assert BTTK.khai_can_thiep(_meta()) == (None, False)
    assert BTTK.khai_can_thiep(_meta(g1={"interventional": "true"})) == (None, False)
    assert BTTK.khai_can_thiep(None) == (None, False)


def test_g2p_khai_nguoc_nhau_chieu_an_toan():
    """G2P-KHAI-NGUOC — G1 và G8 khai ngược ⇒ coi là thử nghiệm và bật cờ ngược."""
    assert BTTK.khai_can_thiep(_meta(g1={"interventional": False}, g8={"interventional": True})) == (True, True)
    assert BTTK.khai_can_thiep(_meta(g1={"interventional": True}, g8={"interventional": True})) == (True, False)


@pytest.mark.parametrize("meta, mong", [
    (MOT_NHANH, True), (QUASI, True), (TRUOC_SAU, None), (ITS, None), (THUAN_TAP, False),
    (_meta(bien_the="before_after", g1={"interventional": False}), False),
    (_meta(bien_the="before_after", g1={"interventional": True}), True),
    (_meta(bien_the="interrupted_time_series", g8={"interventional": False}), False),
    (_meta("rct"), True), (_meta("cross_sectional"), False),
])
def test_g2p_phan_loai_de_tai(meta, mong):
    """G2P-PHAN-LOAI — một cửa phân loại (mã chuỗi + biến thể + lời khai)."""
    assert BTTK.phan_loai_de_tai(meta)[0] is mong


def test_g2p_phan_loai_nguoc_ghi_ly_do():
    """G2P-NGUOC-LY-DO — hai nơi khai ngược nhau ⇒ lý do nói rõ để PI sửa."""
    kq, ly_do = BTTK.phan_loai_de_tai(_meta(bien_the="before_after", g1={"interventional": False},
                                            g8={"interventional": True}))
    assert kq is True
    assert "NGƯỢC" in ly_do


def test_g2p_phan_loai_uu_tien_design_code_truyen_vao():
    """G2P-MA-TRUYEN — design_code truyền vào thắng mã trong meta; vắng thì đọc G1."""
    assert BTTK.phan_loai_de_tai(_meta("cohort"), "rct")[0] is True
    assert BTTK.phan_loai_de_tai(_meta("rct"))[0] is True


def test_g2p_non_randomized_la_thu_nghiem():
    """G2P-NON-RANDOMIZED — mã TREND «non_randomized» là thử nghiệm (gom từ nhat_quan/g1_quality_gate)."""
    assert BTTK.la_thu_nghiem_icmje("non_randomized")[0] is True


# ── g2_quality_gate ──────────────────────────────────────────────────────────────────────────────────────────────
def _trds(meta, ma="cohort"):
    return G2Q.who_trds_values(topic="Đề tài thử", design_code=ma, design_primary="mô tả", n_target=46, meta=meta)


def test_g2p_trds_mot_nhanh_la_interventional():
    """G2P-TRDS-LOAI · G2P-TRDS-MUC-DICH · G2P-TRDS-MOT-NHOM — một nhánh khai đúng thử nghiệm một nhóm."""
    v = _trds(MOT_NHANH)
    assert v[15]["design"] == "Interventional"
    assert v[15]["primary_purpose"] == G2Q.MUC_DICH_CAN_KHAI
    assert v[15]["allocation"] == G2Q.PHAN_BO_MOT_NHOM
    assert v[13]["comparator"] == G2Q.KHONG_NHOM_CHUNG
    assert "assigned_intervention" not in v[13]
    assert v[15]["masking"] != G2Q.MASKING_KHONG_AP_DUNG


def test_g2p_trds_quasi_khong_ngau_nhien():
    """G2P-TRDS-QUASI — bán thực nghiệm: Interventional, Non-randomized, có nhóm chứng thật."""
    meta = _meta(bien_the="quasi_experimental", g1={"comparator": "Chăm sóc thường quy đồng thời"},
                 g2={"primary_purpose": "Health services research"})
    v = _trds(meta)
    assert v[15]["design"] == "Interventional"
    assert v[15]["allocation"] == "Non-randomized"
    assert v[15]["primary_purpose"] == "Health services research"
    assert v[13]["comparator"] == "Chăm sóc thường quy đồng thời"


def test_g2p_trds_truoc_sau_chua_khai_la_o_can():
    """G2P-TRDS-CAN-KHAI — trước–sau chưa khai ⇒ ô [CẦN], không im lặng Observational."""
    assert _trds(TRUOC_SAU)[15]["design"] == G2Q.LOAI_CAN_KHAI
    assert _trds(_meta(bien_the="before_after", g1={"interventional": False}))[15]["design"] == "Observational"


def test_g2p_trds_thuan_tap_va_rct_giu_nguyen():
    """Đối chứng — thuần tập quan sát và RCT không đổi so với trước."""
    v = _trds(THUAN_TAP)
    assert v[15]["design"] == "Observational"
    assert v[15]["masking"] == G2Q.MASKING_KHONG_AP_DUNG
    r = _trds(_meta("rct"), "rct")
    assert r[15]["design"] == "Interventional" and r[15]["allocation"] == "Randomized"


def _doc_dang_ky(meta, ma="cohort"):
    return {"items": [{"number": k, "value": v} for k, v in _trds(meta, ma).items()]}


def test_g2p_khai_pi_mot_nhanh_doi_masking_va_muc_dich():
    """G2P-GAP-MASKING · G2P-GAP-MUC-DICH — thử nghiệm không ngẫu nhiên phải khai masking và mục đích."""
    gaps = G2Q.registration_pi_confirmation_gaps(_doc_dang_ky(MOT_NHANH), "cohort", MOT_NHANH)
    assert any("masking" in g for g in gaps)
    assert any("mục đích chính" in g for g in gaps)
    meta_du = _meta(bien_the="single_arm", g1={"blinding": "Không làm mù"}, g2={"primary_purpose": "Treatment"})
    gaps_du = G2Q.registration_pi_confirmation_gaps(_doc_dang_ky(meta_du), "cohort", meta_du)
    assert not any("masking" in g or "mục đích chính" in g for g in gaps_du)


def test_g2p_khai_pi_truoc_sau_chua_phan_loai():
    """G2P-GAP-CHUA-LOAI — trước–sau chưa khai ⇒ một dòng chờ PI."""
    gaps = G2Q.registration_pi_confirmation_gaps(_doc_dang_ky(TRUOC_SAU), "cohort", TRUOC_SAU)
    assert any("chưa phân loại" in g for g in gaps)
    meta = _meta(bien_the="before_after", g1={"interventional": False})
    assert not any("chưa phân loại" in g for g in
                   G2Q.registration_pi_confirmation_gaps(_doc_dang_ky(meta), "cohort", meta))


def test_g2p_khai_pi_nguoc_nhau():
    """G2P-GAP-NGUOC — G1/G8 khai ngược ⇒ một dòng chờ PI sửa cho thống nhất."""
    meta = _meta(bien_the="before_after", g1={"interventional": False}, g8={"interventional": True},
                 g2={"primary_purpose": "Treatment"})
    gaps = G2Q.registration_pi_confirmation_gaps(_doc_dang_ky(meta), "cohort", meta)
    assert any("NGƯỢC" in g for g in gaps)


def test_g2p_khai_pi_thuan_tap_khong_them_dong():
    """Đối chứng — thuần tập quan sát không có dòng masking/mục đích/phân loại."""
    gaps = G2Q.registration_pi_confirmation_gaps(_doc_dang_ky(THUAN_TAP), "cohort", THUAN_TAP)
    assert not any("masking" in g or "mục đích chính" in g or "chưa phân loại" in g for g in gaps)


def test_g2p_ke_hoach_an_toan_cho_thu_nghiem_khong_ngau_nhien():
    """G2P-AN-TOAN — một nhánh/bán thực nghiệm phải có kế hoạch an toàn; thuần tập quan sát thì không."""
    assert G2Q.can_ke_hoach_an_toan("cohort", MOT_NHANH) is True
    assert G2Q.can_ke_hoach_an_toan("cohort", QUASI) is True
    assert G2Q.can_ke_hoach_an_toan("cohort", THUAN_TAP) is False


def _goi_icf(nhan_vi, nhan_en=None):
    def khoi(nhan):
        return "\n".join(f"{n}. MỤC {n}" for n in nhan)
    nhan_en = nhan_vi if nhan_en is None else nhan_en
    return f"## TÀI LIỆU 4 — ICF\n{khoi(nhan_vi)}\n## TÀI LIỆU 5 — ICF EN\n{khoi(nhan_en)}\n## TÀI LIỆU 6\n"


def test_g2p_icf_thu_nghiem_khong_ngau_nhien_doi_yeu_to_ich_e6():
    """G2P-ICF-THU-NGHIEM · G2P-ICF-NHAN — đòi 5b/6b/6d/6f/6g/6h, KHÔNG đòi 2b (không có phân nhóm ngẫu nhiên)."""
    chung = sorted(G2Q.NHAN_ICF_CHUNG)
    thieu, _ = G2Q.kiem_icf(_goi_icf(chung), "cohort", True)
    assert set(thieu) == G2Q.NHAN_ICF_RCT - {"2b"}
    du = chung + sorted(G2Q.NHAN_ICF_THU_NGHIEM)
    assert G2Q.kiem_icf(_goi_icf(du), "cohort", True)[0] == []
    assert G2Q.kiem_icf(_goi_icf(chung), "cohort", False)[0] == []
    assert "2b" in G2Q.kiem_icf(_goi_icf(du), "rct", True)[0]


def test_g2p_tuyen_tien_cuu_cho_thu_nghiem():
    """G2P-TUYEN — attestation của thử nghiệm không ngẫu nhiên phải tuyển tiến cứu."""
    att = {"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA"}
    loi = G2Q.validate_attestation(attestation=att, package_text="", study=STUDY, design_code="cohort",
                                   meta=MOT_NHANH)
    assert any("Thử nghiệm can thiệp" in x for x in loi)
    loi_tt = G2Q.validate_attestation(attestation=att, package_text="", study=STUDY, design_code="cohort",
                                      meta=THUAN_TAP)
    assert not any("Thử nghiệm can thiệp" in x for x in loi_tt)


def test_g2p_muc_13_thu_nghiem_doi_can_thiep_va_nhom_chung():
    """G2P-MUC-13 — mục 13 dạng thử nghiệm thiếu can thiệp ⇒ báo thiếu dù mã chuỗi không phải rct."""
    doc = _doc_dang_ky(MOT_NHANH)
    assert "#13 Intervention(s)" in G2Q.scientific_registration_item_gaps(doc, "cohort")
    meta = _meta(bien_the="single_arm", g1={"intervention_or_exposure": "Chương trình chuẩn hoá"})
    assert "#13 Intervention(s)" not in G2Q.scientific_registration_item_gaps(_doc_dang_ky(meta), "cohort")


# ── run_g2_auto: bộ sinh hồ sơ theo CÙNG phân loại ──────────────────────────────────────────────────────────────
def test_g2p_sinh_ho_so_nguy_co_thu_nghiem():
    """G2P-SINH-HO-SO — một nhánh nhận hồ sơ nguy cơ thử nghiệm (đăng ký bắt buộc) kèm ghi chú thông tin."""
    ra = R2.ap_thu_nghiem(dict(R2.RISK_PROFILES["cohort"]), "cohort", MOT_NHANH)
    assert ra["registration"] == R2.RISK_PROFILES["rct"]["registration"]
    assert ra["irb_route"] == R2.RISK_PROFILES["rct"]["irb_route"]
    assert "single_arm" in ra["_ghi_chu_thu_nghiem"]
    assert "_fallback_warning" not in ra


def test_g2p_sinh_ho_so_giu_canh_bao_va_khong_ha():
    """G2P-SINH-GIU — giữ cảnh báo đỏ sẵn có; thuần tập quan sát và RCT không đổi."""
    risk = {**R2.RISK_PROFILES["cohort"], "_fallback_warning": "🔴 cảnh báo"}
    assert R2.ap_thu_nghiem(risk, "cohort", MOT_NHANH)["_fallback_warning"] == "🔴 cảnh báo"
    tt = dict(R2.RISK_PROFILES["cohort"])
    assert R2.ap_thu_nghiem(tt, "cohort", THUAN_TAP) is tt
    rct = dict(R2.RISK_PROFILES["rct"])
    assert R2.ap_thu_nghiem(rct, "rct", _meta("rct")) is rct


def test_g2p_sinh_loai_can_thiep_cho_thu_nghiem():
    """G2P-SINH-LOAI-CT — bảng rủi ro theo loại can thiệp áp cho một nhánh (không chỉ rct)."""
    risk = R2.ap_thu_nghiem(dict(R2.RISK_PROFILES["cohort"]), "cohort", MOT_NHANH)
    assert "_ghi_chu_can_thiep" in R2.ap_loai_can_thiep(risk, "cohort", MOT_NHANH)
    assert "_ghi_chu_can_thiep" not in R2.ap_loai_can_thiep(dict(R2.RISK_PROFILES["cohort"]), "cohort", THUAN_TAP)


def test_g2p_sinh_khong_mien_icf_cho_thu_nghiem():
    """G2P-SINH-MIEN — thử nghiệm không được xin miễn phiếu đồng ý; thuần tập quan sát vẫn được."""
    xin = {"icf_waiver_requested": True}
    assert R2._pi_xin_mien_icf("cohort", _meta(bien_the="single_arm", g2=xin)) is False
    assert R2._pi_xin_mien_icf("cohort", _meta(g2=xin)) is True


def test_g2p_sinh_buoc_2_thu_nghiem():
    """G2P-SINH-BUOC2 — bước 2 của phiếu đồng ý nói nhận can thiệp (một nhóm / phân nhóm không ngẫu nhiên)."""
    assert R2._icf_tu_g1(MOT_NHANH, "cohort")["buoc_2"] == R2.BUOC2_THU_NGHIEM_MOT_NHOM
    assert R2._icf_tu_g1(QUASI, "cohort")["buoc_2"] == R2.BUOC2_THU_NGHIEM_CO_NHOM_CHUNG
    assert R2._icf_tu_g1(THUAN_TAP, "cohort")["buoc_2"].startswith("Trả lời phỏng vấn và được khám")
    assert R2._icf_en(MOT_NHANH, "cohort", "")["step2"] == R2.STEP2_TRIAL_SINGLE_GROUP
    assert R2._icf_en(QUASI, "cohort", "")["step2"] == R2.STEP2_TRIAL_NONRANDOM_GROUPS


def test_g2p_sinh_thay_the_khong_chep_nhanh_chung():
    """G2P-SINH-THAY-THE — nhánh chứng của bán thực nghiệm không thành «lựa chọn thay thế ngoài nghiên cứu»."""
    meta = _meta(bien_the="quasi_experimental", g1={"comparator": "Chăm sóc thường quy (tuần chẵn)",
                                                     "intervention_or_exposure": "Chương trình"})
    assert "thay_the" not in R2._icf_tu_g1(meta, "cohort")


def _sinh(meta, ma="cohort"):
    risk = R2.ap_thu_nghiem(dict(R2.RISK_PROFILES[ma]), ma, meta)
    return R2.generate_g2_full_package(
        topic="Đề tài thử", study_name=STUDY, design_code=ma, design_primary="Thiết kế thử", reporting_std="TREND",
        n_sr=1, n_rct=0, evidence_level="TRUNG BÌNH", registry=None, risk=risk, run_date="2026-12-08",
        n_adjusted=46, meta=meta)


def test_g2p_sinh_icf_mot_nhanh_du_muc_thu_nghiem_khong_2b():
    """G2P-SINH-ICF — hồ sơ máy sinh cho một nhánh qua đúng luật ICF của bộ chấm (cùng hàm phân loại)."""
    doc = _sinh(MOT_NHANH)
    thieu, lech = G2Q.kiem_icf(doc, "cohort", True)
    assert thieu == [] and lech == []
    vi = G2Q.nhan_muc_icf(G2Q.khoi_tai_lieu(doc, 4))
    assert "2b" not in vi and {"5b", "6b", "6d", "6f", "6g", "6h"} <= vi
    assert R2.GHI_CHU_HO_SO_THU_NGHIEM.format(ma="single_arm") in doc


def test_g2p_sinh_icf_thuan_tap_khong_them_muc():
    """Đối chứng — thuần tập quan sát không có các mục của thử nghiệm."""
    vi = G2Q.nhan_muc_icf(G2Q.khoi_tai_lieu(_sinh(THUAN_TAP), 4))
    assert not ({"5b", "6b", "6d", "6f", "6g", "6h", "2b"} & vi)


# ── nhat_quan_xuyen_cong + run_pipeline ─────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("meta, tk, mong", [
    (MOT_NHANH, "cohort", "interventional"), (QUASI, "cohort", "interventional"),
    (THUAN_TAP, "cohort", "observational"), (TRUOC_SAU, "cohort", None),
    (_meta(bien_the="before_after", g1={"interventional": False}), "cohort", "observational"),
    (_meta("rct"), "rct", "interventional"), (_meta("diagnostic"), "diagnostic", None),
])
def test_g2p_nq_loai_mong_doi(meta, tk, mong):
    """G2P-NQ-MONG — loại đăng ký mong đợi theo CẢ biến thể."""
    assert NQ.loai_dang_ky_mong_doi(tk, meta)[0] == mong


def test_g2p_nq_ly_do_khi_chua_khai():
    """G2P-NQ-LY-DO — trước–sau chưa khai ⇒ có lý do để báo CẦN XEM."""
    mong, ly_do = NQ.loai_dang_ky_mong_doi("cohort", TRUOC_SAU)
    assert mong is None and "gate_params.G1.interventional" in ly_do
    assert NQ.loai_dang_ky_mong_doi("diagnostic", _meta("diagnostic")) == (None, "")


def _de_tai(tmp_path, meta, loai_15):
    d = tmp_path / STUDY
    d.mkdir()
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / f"G2_REGISTRATION_DRAFT_{STUDY}.json").write_text(json.dumps(
        {"items": [{"number": 15, "value": {"design": loai_15}}]}, ensure_ascii=False), encoding="utf-8", newline="\n")
    kq = NQ.doi_chieu(d, STUDY)
    return next(k for k in kq["thong_so"] if k["ma"] == "thiet_ke")


def test_g2p_nq_mot_nhanh_khai_interventional_khong_lech(tmp_path):
    """G2P-NQ-KHOP — một nhánh khai đúng Interventional KHÔNG còn bị báo lệch cứng."""
    k = _de_tai(tmp_path, MOT_NHANH, "Interventional")
    assert k["muc"] != NQ.MUC_LECH_CUNG
    assert k["mong_dang_ky"] == "interventional"


def test_g2p_nq_mot_nhanh_khai_observational_lech_cung(tmp_path):
    """G2P-NQ-LECH — một nhánh khai Observational ⇒ LỆCH CỨNG, nêu lý do biến thể."""
    k = _de_tai(tmp_path, MOT_NHANH, "Observational")
    assert k["muc"] == NQ.MUC_LECH_CUNG
    assert "single_arm" in k["ghi_chu"]


def test_g2p_nq_truoc_sau_chua_khai_can_xem(tmp_path):
    """G2P-NQ-CAN-XEM — trước–sau chưa khai ⇒ CẦN XEM, không so cứng."""
    k = _de_tai(tmp_path, TRUOC_SAU, "Observational")
    assert k["muc"] == NQ.MUC_CAN_XEM
    assert "gate_params.G1.interventional" in k["ghi_chu"]


def test_g2p_nq_thuan_tap_khai_interventional_van_lech(tmp_path):
    """Đối chứng — thuần tập quan sát khai Interventional vẫn LỆCH CỨNG như cũ."""
    assert _de_tai(tmp_path, THUAN_TAP, "Interventional")["muc"] == NQ.MUC_LECH_CUNG


def _nguon_tk(loai):
    return [{"cong": "G1", "noi": "study_meta.gate_params.G1.design", "gia_tri": "cohort"},
            {"cong": "G2", "noi": "đăng ký TRDS mục 15 (Study Type)", "gia_tri": loai}]


def test_g2p_pipeline_doc_loai_mong_doi_cua_nhat_quan():
    """G2P-PIPE-MONG — pipeline dùng loại mong đợi nhat_quan đã tính (theo biến thể), không suy lại theo mã chuỗi."""
    nguon = _nguon_tk("Interventional")
    k = {"ma": "thiet_ke", "nguon": nguon, "mong_dang_ky": "interventional"}
    assert RP._con_lech_trong(k, nguon) is False
    k_cu = {"ma": "thiet_ke", "nguon": nguon}  # kết quả cũ không mang khoá ⇒ suy theo mã chuỗi như trước
    assert RP._con_lech_trong(k_cu, nguon) is True


# ── evaluate_g2_quality: cờ thử nghiệm đi tới đúng tiêu chí ────────────────────────────────────────────────────
def _meta_g2_bien_the(bien_the, **g2):
    from test_g2_quality_gate import _meta as _meta_g2  # noqa: PLC0415

    m = _meta_g2()
    m["design_code"] = "cohort"
    m["gate_params"]["G1"]["design"] = "cohort"
    if bien_the:
        m["gate_params"]["G1"]["bien_the_thiet_ke"] = {"ma": bien_the}
    m["gate_params"]["G2"].update(g2)
    return m


def _goi_khong_muc_thu_nghiem():
    import re  # noqa: PLC0415

    from test_g2_quality_gate import _package  # noqa: PLC0415

    s = _package()
    for nhan in ("2b", "5b", "6b", "6d", "6f", "6g", "6h"):
        s = re.sub(rf"^{nhan}\. .*\n   Nội dung đã hoàn thiện\.\n", "", s, flags=re.M)
    return s


def _danh_gia(tmp_path, meta, goi):
    from datetime import date  # noqa: PLC0415

    from test_g2_quality_gate import _g1_confirmed, _ke_hoach_an_toan_day_du  # noqa: PLC0415

    p = tmp_path / f"G2_A3_ETHICS_PACKAGE_{STUDY}.md"
    p.write_text(goi, encoding="utf-8", newline="\n")
    (tmp_path / G2Q.ten_ke_hoach_an_toan(STUDY)).write_text(_ke_hoach_an_toan_day_du(STUDY), encoding="utf-8",
                                                           newline="\n")
    reg = G2Q.build_registration_draft(
        study=STUDY, topic="Can thiệp X ở người trưởng thành", design_code="cohort",
        design_primary="Thử nghiệm can thiệp",
        risk={"registration": "BẮT BUỘC", "register_where": "ClinicalTrials.gov"},
        n_target=46, out_dir=tmp_path, generated_at="2026-12-08T10:00:00+07:00", meta=meta)
    return G2Q.evaluate_g2_quality(
        study=STUDY, design_code="cohort", package_path=p, registration_path=reg, g1_checkpoint=_g1_confirmed(),
        meta=meta, guardrail_passed=True, ledger_approved=False, today=date(2026, 12, 8))


def _dong(report, ma):
    return next(r for r in report["automatic_criteria"] if r["id"] == ma)


def test_g2p_danh_gia_icf_mot_nhanh_thieu_muc_thu_nghiem(tmp_path):
    """G2P-ICF-TRUYEN — evaluate truyền cờ thử nghiệm vào kiem_icf: ICF kiểu quan sát của một nhánh ⇒ BLOCK."""
    r = _dong(_danh_gia(tmp_path, _meta_g2_bien_the("single_arm"), _goi_khong_muc_thu_nghiem()), "G2-AUTO-03")
    assert r["status"] == "BLOCK" and "5b" in r["evidence"]
    assert "2b" not in r["evidence"]


def test_g2p_danh_gia_icf_thuan_tap_khong_doi(tmp_path):
    """Đối chứng — thuần tập quan sát với cùng ICF không bị đòi mục thử nghiệm."""
    r = _dong(_danh_gia(tmp_path, _meta_g2_bien_the(None), _goi_khong_muc_thu_nghiem()), "G2-AUTO-03")
    assert "5b" not in r["evidence"]


def test_g2p_danh_gia_khong_mien_icf_cho_thu_nghiem(tmp_path):
    """G2P-MIEN-ICF — một nhánh xin miễn ICF vẫn bị đòi đủ mục (bộ chấm không miễn thử nghiệm)."""
    meta = _meta_g2_bien_the("single_arm", icf_waiver_requested=True)
    r = _dong(_danh_gia(tmp_path, meta, _goi_khong_muc_thu_nghiem()), "G2-AUTO-03")
    assert "thiếu mục" in r["evidence"]


def test_g2p_danh_gia_08b_doc_bien_the(tmp_path):
    """G2P-GAP-TRUYEN-META — G2-AUTO-08b phân loại theo biến thể (meta tới được bộ kiểm khai PI)."""
    r = _dong(_danh_gia(tmp_path, _meta_g2_bien_the("single_arm"), _goi_khong_muc_thu_nghiem()), "G2-AUTO-08b")
    assert r["status"] == "REVIEW" and "mục đích chính" in r["evidence"]


# ── G8 đọc lời khai chuẩn ở G1 ─────────────────────────────────────────────────────────────────────────────────
def test_g2p_g8_doc_loi_khai_g1():
    """G2P-G8-KHAI-G1 — trước–sau khai không can thiệp ở G1 (G8 chưa khai) ⇒ AUTO-07 không REVIEW vì «chưa khai»."""
    import test_g8_quality_gate as T8  # noqa: PLC0415

    meta = T8._meta()
    for k in ("interventional", "registration_id", "registration_date", "first_enrolment_date"):
        meta["gate_params"]["G8"].pop(k, None)
    meta["gate_params"]["G1"] = {"design": "cohort", "bien_the_thiet_ke": {"ma": "before_after"},
                                 "interventional": False}
    row = next(r for r in T8._evaluate(design_code="cohort", meta=meta)["automatic_criteria"]
               if r["id"] == "G8-AUTO-07")
    assert row["status"] == "PASS", row
    meta["gate_params"]["G1"].pop("interventional")
    row = next(r for r in T8._evaluate(design_code="cohort", meta=meta)["automatic_criteria"]
               if r["id"] == "G8-AUTO-07")
    assert row["status"] == "REVIEW"


# ── đầu–cuối: run_g2_auto trên đề tài một nhánh ──────────────────────────────────────────────────────────────
def test_g2p_dau_cuoi_mot_nhanh_dung_ho_so_thu_nghiem():
    """G2P-SINH-GOI — main() gắn hồ sơ nguy cơ thử nghiệm khi đề tài là thử nghiệm trên mã chuỗi «cohort».

    Dùng lời khai `gate_params.G1.interventional=true` (cùng nhánh phân loại với biến thể một nhánh) vì khối biến thể
    single_arm đầy đủ cần ~10 trường thiết kế mà fixture chuỗi G0–G1 chưa có; G1 phải chốt hợp lệ để G2 chạy."""
    import shutil  # noqa: PLC0415
    import subprocess  # noqa: PLC0415

    from _chuoi_da_chot import dung_g0_g1_da_chot  # noqa: PLC0415

    study = ten_tam("PYTEST-G2P-MOT-NHANH-20261208")
    d = ROOT / "exports" / study
    shutil.rmtree(d, ignore_errors=True)
    try:
        dung_g0_g1_da_chot(d, study, thiet_ke="cohort", them_meta={"G1": {"interventional": True}})
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "run_g2_auto.py"), "--study", study, "--design",
                            "cohort", "--skip-registry"], cwd=ROOT, capture_output=True, text=True, timeout=240)
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-800:]
        cp = json.loads((d / "G2_checkpoint.json").read_text(encoding="utf-8"))
        assert cp["registration_required"] == R2.RISK_PROFILES["rct"]["registration"]
        md = (d / f"G2_A3_ETHICS_PACKAGE_{study}.md").read_text(encoding="utf-8")
        # bước chuẩn văn phong của main() đổi dấu gạch dài ⇒ so cụm ổn định của ghi chú
        assert "KHÔNG ngẫu nhiên (cohort)" in md and "vẫn là thử nghiệm lâm sàng" in md
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_g2p_gia_lap_nhan_interventional_khong_la_cau_hoi_can_thiep():
    """Bộ giả lập trọn vòng: ô mục đích chính TRDS 15 đứng sau GIÁ TRỊ «Interventional ·» — không phải câu hỏi lại can
    thiệp G1 đã chốt (bản cũ khớp «^intervention» ⇒ chép tên can thiệp vào ô mục đích, đếm «hỏi lại» là lỗi máy).
    Nhãn «Intervention:» thật vẫn là câu hỏi lại can thiệp đã chốt."""
    import gia_lap_tron_vong as GL  # noqa: PLC0415

    meta = {"gate_params": {"G1": {"intervention_or_exposure": "Chương trình chuẩn hoá kiểm soát tăng huyết áp"}}}
    dong = f"Trường 15, Study type:\n Interventional · {G2Q.MUC_DICH_CAN_KHAI} · {G2Q.PHAN_BO_MOT_NHOM}\n"
    o = GL.phan_loai_o(dong, "G2", "G2_A3.md", meta, {}, "rct", [], {})
    assert o and all(x["loai"] != "hoi_lai_da_chot" for x in o), o
    o2 = GL.phan_loai_o("Intervention: [CẦN mô tả can thiệp]\n", "G2", "G2_A3.md", meta, {}, "rct", [], {})
    assert [x["loai"] for x in o2] == ["hoi_lai_da_chot"], o2


@pytest.mark.parametrize("ma", ["thuan_tap_mot_nhanh", "thuan_tap_ban_thuc_nghiem"])
def test_g2p_gia_lap_ke_hoach_an_toan_thu_nghiem_bien_the(ma, tmp_path):
    """Hai biến thể nay là thử nghiệm can thiệp ⇒ G2-AUTO-07 đòi kế hoạch an toàn 5 mục + PI xác nhận.

    Hồ sơ giả lập phải có 5 mục chủ nhiệm khai, và bước giả lập chép ĐÚNG 5 mục đó vào tệp — không điền tên chủ nhiệm
    vào ô khung «[CẦN — chủ nhiệm điền]» (lỗi khớp nhãn «chủ nhiệm» của bước điền chung)."""
    import types  # noqa: PLC0415

    import gia_lap_bien_the_kho as GBK  # noqa: PLC0415
    import gia_lap_tron_vong as GL  # noqa: PLC0415

    hs = GBK.kich_ban_kho()[ma]["ho_so_tron_vong"]
    kh = hs["ke_hoach_an_toan"]
    assert hs["G2"]["safety_plan_confirmed"] is True
    assert sorted(kh) == [so for so, _ in G2Q.MUC_KE_HOACH_AN_TOAN] and all(str(v).strip() for v in kh.values())
    study = "ZZ-G2P-AT"
    tep = tmp_path / G2Q.ten_ke_hoach_an_toan(study)
    tep.write_text(G2Q.khung_ke_hoach_an_toan(study), encoding="utf-8", newline="\n")
    GL.TronVong._dien_ke_hoach_an_toan(types.SimpleNamespace(out=tmp_path, study=study), kh)
    text = tep.read_text(encoding="utf-8")
    assert "[CẦN" not in text and GL.TEN_CHU_NHIEM not in text
    meta = {"gate_params": {"G1": {"interventional": True}, "G2": {"safety_plan_confirmed": True}}}
    tt, bc = G2Q.kiem_ke_hoach_an_toan(tmp_path, study, "cohort", meta)
    assert tt == "PASS", bc


def test_g2p_gia_lap_g2_goi_chep_ke_hoach_an_toan_truoc_buoc_dien_chung():
    """Bước G2 của giả lập GỌI chép kế hoạch an toàn ngay sau khi sinh hồ sơ đạo đức và TRƯỚC bước điền chung.

    Bước điền chung điền tên chủ nhiệm vào ô khung. Kiểm trên cây cú pháp: chỉ dòng thi hành, không khớp chú thích."""
    import ast  # noqa: PLC0415
    import inspect  # noqa: PLC0415
    import textwrap  # noqa: PLC0415

    import gia_lap_tron_vong as GL  # noqa: PLC0415

    than = ast.parse(textwrap.dedent(inspect.getsource(GL.TronVong.g2))).body[0].body
    vi_tri = {}
    for i, cau in enumerate(than):
        for nut in ast.walk(cau):
            if isinstance(nut, ast.Call) and isinstance(nut.func, ast.Attribute):
                if nut.func.attr == "_dien_ke_hoach_an_toan":
                    assert ast.unparse(nut.args[0]) == "hs.get('ke_hoach_an_toan')", ast.unparse(nut)
                    vi_tri.setdefault("chep", i)
                elif nut.func.attr == "chay" and any("run_g2_auto" in ast.unparse(a) for a in nut.args):
                    vi_tri.setdefault("sinh", i)
                elif nut.func.attr == "hoan_thien_tep":
                    vi_tri.setdefault("dien", i)
    assert set(vi_tri) == {"sinh", "chep", "dien"}, vi_tri
    assert vi_tri["sinh"] < vi_tri["chep"] < vi_tri["dien"], vi_tri
