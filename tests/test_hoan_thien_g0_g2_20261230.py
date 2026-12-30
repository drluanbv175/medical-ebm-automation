# -*- coding: utf-8 -*-
"""Bốn chỗ còn hở của G0 và G2 (30/12/2026, bác sĩ: hoàn thiện cả hệ nghiên cứu).

G0: ô FINER chỉ ghi «ok», ô tính mới tự nói «không còn khoảng trống» vẫn qua. G2: đăng ký tự nguyện thì mã và ngày không
ai kiểm; phiếu đồng ý không có chỗ hỏi việc dùng lại dữ liệu. Ngoại tuyến, dữ liệu giả.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g0_quality_gate as G0Q  # noqa: E402
import g2_quality_gate as G2Q  # noqa: E402
import lo_trinh_cong_bo as LT  # noqa: E402
import run_g2_auto as R2  # noqa: E402
import test_g0_chuan_2026_2_20261208 as TK  # noqa: E402
import test_g0_hoan_thien_20261004 as T0  # noqa: E402
import test_g2_khoa_he_dot_bien_20261208 as T2  # noqa: E402

NAY = dt.date(2026, 12, 30)


def _g0(**doi: object) -> dict:
    g0 = {**T0._confirmed_g0_meta(), **doi}
    return T0._chot_lai(g0)


# ── G0: lời kết luận chưa phải là lý do ──
@pytest.mark.parametrize("cau, ket", [
    ("ok", "can_ly_do"), ("Đạt", "can_ly_do"), ("ĐẠT — khả thi", "can_ly_do"), ("Rất cần thiết.", "can_ly_do"),
    ("Có tính mới, tốt", "can_ly_do"), ("Đạt x", "can_ly_do"), ("đạt vì đông", "dat"),
    ("Ưu tiên của khoa", "dat"), ("Đủ 320 BN/năm", "dat"), ("Nguy cơ tối thiểu", "dat"), ("Có thể đổi phác đồ", "dat"),
    ("Dễ làm", "can_ly_do"), ("Chắc chắn làm được", "can_ly_do"), ("Khả thi cao, không khó khăn gì", "can_ly_do"),
    ("Không vi phạm đạo đức vì chỉ dùng hồ sơ cũ", "dat"), ("Vi phạm đạo đức vì không xin phép", "khong_dat"),
    ("Đạt nhanh", "can_ly_do"), ("dat, kha thi", "can_ly_do"), ("Hoàn toàn khả thi", "can_ly_do"),
    ("Đảm bảo y đức", "can_ly_do"), ("Không có vấn đề đạo đức", "can_ly_do"), ("Có ý nghĩa thực tiễn", "can_ly_do"),
    ("Có, 300 BN/năm", "dat"), ("Ẩn danh", "dat"), ("Giúp BN", "dat"),
    ("Yes, 300 patients per year", "dat"), ("Đa\u0323t", "can_ly_do")])
def test_loi_ket_luan_tron_thi_doi_ly_do(cau: str, ket: str) -> None:
    assert G0Q._finer_ket_luan(cau, "finer_relevant") == ket


@pytest.mark.parametrize("cau, khong", [
    ("Không còn khoảng trống nào về chủ đề này", True), ("Đề tài không có tính mới", True), ("không mới", True),
    ("Đã được nghiên cứu đầy đủ ở nhiều nước", True), ("There is no evidence gap here", True),
    ("Không mới, nhưng cần lặp lại ở người Việt Nam ngoại trú", False), ("Không mới nhưng vẫn làm", True),
    ("Không còn khoảng trống ở châu Âu, riêng Việt Nam chưa có dữ liệu ngoại trú", False),
    ("Khong moi", True), ("Khong con khoang trong", True), ("K có gì mới", True), ("Không có điểm gì mới", True),
    ("Không hề mới", True), ("Không có khoảng trống", True), ("Đề tài cũ, đã làm nhiều", True),
    ("Chưa có gì mới", True),
    ("Lacks novelty", True), ("Không mới, nhưng thôi cứ làm cho đủ đề tài", True),
    ("Không còn khoảng trống nào chưa được giải quyết", True), ("Đã được trả lời triệt để", True),
    ("Không mới trên thế giới, chưa có tại Việt Nam", False), ("Không mới nhưng cần ở VN", False),
    ("Không mới ở nước ngoài nhưng VN chưa có", False), ("Thuốc không mới, chưa ai làm ở BN ngoại trú VN", False),
    ("Đã được nghiên cứu đầy đủ ở người trẻ, chưa ở người ≥ 80 tuổi", False),
    ("Không phải là không mới, vì thiếu số liệu", False), ("Khong moi nhung can lap lai o VN", False),
    ("Đã làm nhiều ở trẻ em, chưa được làm ở người lớn", False), ("Khong phai moi benh nhan deu co", False),
    ("Đã nghiên cứu nhiều ở người trẻ; người cao tuổi còn ít", False),
    ("no evidence gap has been closed yet in Vietnam", False),
    ("Trước đây nhiều người làm rồi", True), ("Vấn đề này ai cũng biết", True), ("Tính mới: không", True),
    ("Tính mới không cao, đã có nhiều đề tài tương tự", True), ("Đề tài này cũ rồi", True),
    ("Lặp lại nghiên cứu trước", True), ("Không có gì đặc biệt so với các nghiên cứu trước", True),
    ("Trên thế giới đã làm nhiều, tại Việt Nam mới có 2 nghiên cứu cỡ mẫu nhỏ", False),
    ("Không mới về phương pháp, điểm mới là đối tượng ≥80 tuổi đa bệnh", False),
    ("Can thiệp này không mới; Việt Nam đang thiếu số liệu ngoại trú", False),
    ("Thuốc không mới, đây là nghiên cứu đầu tiên tại bệnh viện", False),
    ("Đã được nghiên cứu nhiều ở phương Tây, số liệu Đông Nam Á hầu như không có", False),
    ("Không còn khoảng trống về hiệu quả, khoảng trống nằm ở tuân trị", False),
    ("Dữ liệu về hiệu quả không mới; gánh nặng dùng thuốc còn trống", False),
    ("Ko mới ở nước ngoài, ở VN thì mới", False),
    ("Lặp lại nghiên cứu trước có chủ đích, không mới về câu hỏi", False),
    ("Chưa có dữ liệu Việt Nam", False), ("Không tìm thấy nghiên cứu mới nào sau 2020 tại Việt Nam", False),
    ("Đã có nhiều nghiên cứu ở nước ngoài, chưa có ở Việt Nam", False)])
def test_o_tinh_moi_tu_noi_khong_moi(cau: str, khong: bool) -> None:
    assert G0Q.khong_moi(cau) is khong
    assert (G0Q._finer_ket_luan(cau, "finer_novel") == "can_ly_do") is khong


def test_g0_cham_that_giu_lai_cho_nguoi_va_noi_ro_o_nao() -> None:
    r = T0._cham(_g0(finer_relevant="ok", finer_novel="không còn khoảng trống"))
    h5 = T0._row(r, "G0-HUMAN-05")
    assert h5["status"] == "REVIEW" and "chưa có lý do: novel, relevant" in h5["evidence"]
    r = T0._cham(_g0(novelty_justification="Chủ đề này không còn khoảng trống"))
    assert T0._row(r, "G0-HUMAN-06")["status"] == "REVIEW" and "không mới" in T0._row(r, "G0-HUMAN-06")["evidence"]
    assert "nêu phần chưa ai làm" in h5["evidence"]
    r = T0._cham(_g0(novelty_justification="ok, có tính mới"))
    h6 = T0._row(r, "G0-HUMAN-06")
    assert h6["status"] == "REVIEW" and "chưa nêu mới ở điểm nào" in h6["evidence"]
    assert "nêu phần chưa ai làm" not in T0._row(r, "G0-HUMAN-05")["evidence"]
    assert T0._cham(_g0())["status"] == G0Q.STATUS_CONFIRMED


def test_g0_da_khoa_truoc_moc_thi_khong_ha_cap_nhung_van_neu(tmp_path: Path) -> None:
    d = TK._thu_muc_de_tai(tmp_path)

    def cham(khoa_luc: str = "", **lech: object) -> dict:
        meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
        g0 = {**meta["gate_params"]["G0"], **lech, "reviewed_at": "2026-12-01T08:00:00"}
        meta["gate_params"]["G0"] = TK._chot(g0, TK._checkpoint(study=TK.STUDY))
        (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
        if khoa_luc:
            TK._so_khoa(d, khoa_luc)
        r = G0Q.evaluate_study(TK.STUDY, d, write=False)
        return {c["id"]: c for c in r["human_criteria"]}
    lech = {"finer_relevant": "ok", "novelty_justification": "không còn khoảng trống"}
    # ngày chốt tự khai lùi lại không miễn trừ được: chỉ sổ khoá mới có tiếng nói
    r = cham(**lech)
    assert r["G0-HUMAN-05"]["status"] == r["G0-HUMAN-06"]["status"] == "REVIEW"
    r = cham("2026-12-30T23:59:59Z", **lech)
    assert r["G0-HUMAN-05"]["status"] == r["G0-HUMAN-06"]["status"] == "PASS"
    assert "MIỄN TRỪ" in r["G0-HUMAN-05"]["evidence"] and "relevant" in r["G0-HUMAN-05"]["evidence"]
    assert cham("2026-12-31T00:00:00Z", **lech)["G0-HUMAN-05"]["status"] == "REVIEW"
    # luật cũ (phủ định mạnh, cờ trơn) thì không miễn trừ
    for cu in ("Không khả thi", True):
        assert cham("2026-12-30T08:00:00Z", finer_feasible=cu)["G0-HUMAN-05"]["status"] == "REVIEW"


# ── G2: đăng ký tự nguyện ──
def _tn(ma: object = "osf.io/ab3de", ngay: object = "2026-12-01", noi: str = "OSF Registries") -> dict:
    return {"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA", "registration_required": False, "registration_id": ma,
            "registration_date": ngay, "dang_ky_tu_nguyen": {"noi_dang_ky": noi, "thoi_diem": "trước khi trích số"}}


@pytest.mark.parametrize("g2, co", [
    (_tn(), ""), (_tn("https://osf.io/AB3DE/"), ""), (_tn("10.17605/OSF.IO/AB3DE"), ""),
    (_tn("OSF-1234"), "không đúng dạng mã của OSF"), (_tn("NCT01234567"), "không đúng dạng mã của OSF"),
    (_tn("NCT0123456", noi="ClinicalTrials.gov"), "ClinicalTrials.gov"),
    (_tn("NCT01234567", noi="ClinicalTrials.gov"), ""),
    (_tn("CRD420261234567", noi="PROSPERO"), ""), (_tn("ISRCTN1234", noi="ISRCTN registry"), "ISRCTN"),
    (_tn("https://www.osf.io/ab3de/overview"), ""), (_tn("ab3de"), ""), (_tn("osf.io/registries"), "OSF"),
    (_tn("osf.io/myprojects"), "OSF"), (_tn("PROSPERO CRD42020123456", noi="PROSPERO"), ""),
    (_tn("CRD12345678", noi="PROSPERO"), "PROSPERO"), (_tn("10.1186/ISRCTN12345678", noi="ISRCTN"), ""),
    (_tn("https://clinicaltrials.gov/study/NCT01234567", noi="ClinicalTrials.gov"), ""),
    (_tn("TCTR20240101001", noi="Thai Clinical Trials Registry (TCTR)"), ""),
    (_tn("ACTRN12624000000000", noi="Australian New Zealand Clinical Trials Registry"), ""),
    (_tn("CRD420261234567", noi="OSF và PROSPERO"), ""), (_tn("X-1", noi="OSF và PROSPERO"), "OSF hay PROSPERO"),
    (_tn("https://www.crd.york.ac.uk/PROSPERO/view/CRD420261234567", noi="PROSPERO"), ""),
    (_tn("https://classic.clinicaltrials.gov/ct2/show/NCT01234567", noi="ClinicalTrials.gov"), ""),
    (_tn("NCT0123", noi="ClinicalTrials"), "ClinicalTrials.gov"), (_tn("https://doi.org/10.17605/OSF.IO/AB3DE"), ""),
    (_tn("2020-000123-11", noi="clinicaltrialsregister.eu"), ""),
    (_tn(ngay="2026-12-30"), ""),
    (_tn(ngay=None), "chưa ghi dạng YYYY-MM-DD"), (_tn(ngay="01/12/2026"), "chưa ghi dạng"),
    (_tn(ngay="2027-01-05"), "ở tương lai"), (_tn(None, None), ""), (_tn("[CẦN — mã]", None), "")])
def test_ma_va_ngay_dang_ky_tu_nguyen(g2: dict, co: str) -> None:
    loi, _ = G2Q.loi_dang_ky_tu_nguyen(g2, NAY)
    assert (co in "; ".join(loi)) if co else loi == []


def test_noi_dang_ky_la_thi_noi_may_khong_biet() -> None:
    loi, biet = G2Q.loi_dang_ky_tu_nguyen(_tn("RR-7", noi="Sổ đăng ký của trường"), NAY)
    assert loi == [] and "người mở trang đăng ký" in biet
    assert "chưa có mã" in G2Q.loi_dang_ky_tu_nguyen(_tn(None, None), NAY)[1]
    assert G2Q.loi_dang_ky_tu_nguyen({}, NAY) == ([], "")


def test_g2_cham_that_ma_sai_thi_cho_nguoi(tmp_path: Path) -> None:
    def dong(g2: dict, **k: object) -> dict:
        bc = T2._cham(tmp_path, meta=T2._meta_dang_ky(**g2), design_code="cohort", **k)
        return T2._row(bc, "G2-AUTO-11")
    truoc = "2026-07-01"  # bộ chấm của tệp kia đặt hôm nay là 27/07/2026
    d = dong(_tn("OSF-1234", truoc))
    assert d["status"] == "REVIEW" and "OSF-1234" in d["evidence"] and "chép đúng" in d["action"]
    assert dong(_tn(ngay=truoc))["status"] == "PASS" and dong(_tn())["status"] == "REVIEW"
    # diện bắt buộc thì vẫn theo luật cũ, không chồng thêm lời của đăng ký tự nguyện
    d = dong({**_tn("OSF-1234"), "recruitment_mode": "PROSPECTIVE_NEW_PARTICIPANTS"})
    assert d["status"] == "BLOCK" and "OSF-1234" not in d["evidence"]
    d = dong({**_tn("OSF-1234"), "recruitment_mode": "PROSPECTIVE_NEW_PARTICIPANTS", "registration_required": None})
    assert d["status"] == "PASS" and "OSF-1234" not in d["evidence"]


def test_g2_da_duyet_truoc_moc_thi_chi_neu_khong_ha_cap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from test_g2_quality_gate import _attestation, _package

    STUDY = T2.STUDY

    def dong(**doi: object) -> dict:
        att = {**_attestation(STUDY, _package()), **doi}
        bc = T2._cham(tmp_path, package=G2Q.append_attestation(_package(), att),
                      meta=T2._meta_dang_ky(**_tn("OSF-1234", "2026-07-01")), design_code="cohort")
        return T2._row(bc, "G2-AUTO-11")
    assert dong()["status"] == "PASS" and "không hạ cấp" in dong()["evidence"] and "OSF-1234" in dong()["evidence"]
    # chưa được duyệt, hoặc ngày không đọc được, thì không có gì để miễn trừ
    for doi in ({"ethics_decision": "REJECTED"}, {"ethics_decision": "PENDING"}, {"approval_date": "01/07/2026"}):
        assert dong(**doi)["status"] == "REVIEW", doi
    monkeypatch.setattr(G2Q, "MOC_DANG_KY_TU_NGUYEN", "2020-01-01")
    assert dong()["status"] == "REVIEW"


# ── G2: phiếu đồng ý hỏi việc dùng lại dữ liệu ──
def _goi(cs: object, thiet_ke: str = "cohort", **them: object) -> str:
    return R2.generate_g2_full_package(
        topic="Đề tài thử", study_name="TEST-ICF", design_code=thiet_ke, design_primary="Thuần tập",
        reporting_std="STROBE", n_sr=0, n_rct=0, evidence_level="", registry=None,
        risk=R2.get_risk_profile(thiet_ke, "Thuần tập"), run_date="2026-12-30T10:00:00", n_adjusted=100,
        meta={"gate_params": {"G2": {"chia_se_du_lieu": cs}}, **them})


def test_phieu_dong_y_chi_hoi_khi_chu_nhiem_chon() -> None:
    nen, co = _goi({}), _goi({"hoi_trong_phieu": True})
    assert "DÙNG LẠI DỮ LIỆU" not in nen and "REUSE OF DE-IDENTIFIED" not in nen
    assert _goi({"hoi_trong_phieu": "có"}) == nen == _goi(None)
    vi, en = co[co.index("TÀI LIỆU 4"):co.index("TÀI LIỆU 5")], co[co.index("TÀI LIỆU 5"):co.index("TÀI LIỆU 6")]
    assert vi.count("☐ Tôi đồng ý      ☐ Tôi không đồng ý") == 1 and en.count("☐ I agree      ☐ I do not agree") == 1
    assert vi.index("DÙNG LẠI DỮ LIỆU") < vi.index("6. QUYỀN TỰ NGUYỆN")
    # câu chữ người bệnh dựa vào: tự nguyện, tách riêng, giới hạn của việc đổi ý, nguy cơ còn lại
    phang_vi, phang_en = " ".join(vi.split()), " ".join(en.split())
    for cau in ("anh/chị không đồng ý thì vẫn tham gia nghiên cứu này như thường",
                "Phần đã chia sẻ thì không lấy lại được",
                "chừng nào dữ liệu chưa chia sẻ và chúng tôi còn tìm lại được phần của anh/chị",
                "vẫn còn một khả năng nhỏ nhận ra anh/chị", "Ai được dùng: [CẦN BỔ SUNG", "Lưu ở đâu: [CẦN BỔ SUNG",
                "Lưu bao lâu: [CẦN BỔ SUNG"):
        assert cau in phang_vi, cau
    for cau in ("if you do not agree, you can still take part in this study",
                "Data already shared cannot be taken back",
                "as long as the data have not been shared and we can still find your part",
                "a small chance of re-identification remains", "Who may use the data: [TO BE COMPLETED"):
        assert cau in phang_en, cau
    dien = _goi({"hoi_trong_phieu": True, "bao_lau": "10 năm. ", "bao_lau_en": "10 years"})
    assert "Lưu bao lâu: 10 năm." in dien and "How long the data are kept: 10 years." in dien
    assert G2Q.kiem_icf(co, "cohort") == G2Q.kiem_icf(nen, "cohort")  # không làm lệch bộ mục Việt và Anh


def test_ho_so_tu_mau_thuan_thi_noi_ngay_trong_phieu() -> None:
    co = {"hoi_trong_phieu": True}
    lech = _goi(co, data_governance={"sharing_choice": "khong"})
    assert "[CẦN SỬA — Tài liệu 6" in lech and "[TO BE CORRECTED" in lech
    assert "[CẦN SỬA — Tài liệu 6" not in _goi(co, data_governance={"sharing_choice": "theo_yeu_cau"})
    assert "[CẦN SỬA — Tài liệu 6" not in _goi({}, data_governance={"sharing_choice": "khong"})


def test_doi_loi_hua_trong_phieu_thi_dau_cua_ho_so_g2_doi(tmp_path: Path) -> None:
    import gate_contract as GC

    p, bam = tmp_path / "study_meta.json", []
    for ai in ("nghiên cứu đã được Hội đồng duyệt", "mọi công ty"):
        p.write_text(json.dumps({"gate_params": {"G2": {"chia_se_du_lieu": {"cho_ai": ai}}, "CONG_BO": {}}}), "utf-8")
        bam.append(GC.bam_ho_so(p))
    assert bam[0] != bam[1]


DU = {"hoi_trong_phieu": True, **{k + d: "đã điền" for k in ("cho_ai", "luu_o_dau", "bao_lau") for d in ("", "_en")}}


def test_lo_trinh_chi_nhan_khi_phieu_da_co_cau_hoi(tmp_path: Path) -> None:
    p = tmp_path / "G2_A3_ETHICS_PACKAGE_X.md"

    def do(cs: dict, goi: object = None, cb: object = None, **g2: object) -> str:
        if goi is not None:
            p.write_text(_goi(goi), encoding="utf-8", newline="\n")
        return LT._chia_se(cb or {}, {"chia_se_du_lieu": cs, **g2}, p)["trang_thai"]
    cau = {"cau_chia_se_du_lieu": "câu trong phiếu mục 5"}
    assert do(DU, cb=cau) == do(DU, {}, cau) == LT.CHUA_DAT  # chưa có hồ sơ, hoặc hồ sơ cũ chưa có câu hỏi
    assert do(DU, {"hoi_trong_phieu": True}) == LT.CHUA_DAT  # còn ô chờ điền
    assert do(DU, DU) == LT.DAT
    assert do({}, {}, cau) == LT.DAT and do({}, {}) == LT.CHUA_DAT
    # xin miễn phiếu đồng ý thì hồ sơ không có phiếu để in câu hỏi: căn cứ là quyết định miễn
    assert do(DU, {}, cau, icf_waiver_requested=True) == LT.DAT
    assert do(DU, {}, icf_waiver_requested=True) == LT.CHUA_DAT


# ── Khuôn tự viết sai, các agent dự thi tìm ra 30/12/2026 ──

def test_khuon_khong_hua_khoa_ke_hoach_truoc_khi_thu_thap() -> None:
    """Kế hoạch phân tích khoá ở G4, thường sau khi đã thu thập: khuôn chỉ được nói khoá trước khi mở dữ liệu."""
    for tep in ("sinh_de_cuong_nop_hoi_dong.py", "run_pipeline_integrated.py"):
        chu = (ROOT / "tools" / tep).read_text(encoding="utf-8")
        assert "trước khi thu thập số liệu" not in chu and "trước khi mở dữ liệu để phân tích" in chu


@pytest.mark.parametrize("bien_the,co", [
    (None, "phân tích theo nhóm được phân bổ"), ("crossover", "theo trình tự được phân bổ")])
def test_quan_the_chinh_cua_rct_khop_muc_4(bien_the, co) -> None:
    """§1 lấy đúng câu của §4 theo thiết kế; estimand chưa chốt thì §1 không chốt thay người."""
    import bien_the_thiet_ke as BT
    import run_g4_auto as G4A

    meta = {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": bien_the}} if bien_the else {}}}
    assert co in BT.cau_itt(meta)
    for khung, muon in (({"itt_tu_estimand": True, "cau_itt": BT.cau_itt(meta)}, co), ({}, "ở §4")):
        chu = G4A.generate("S", "t", "rct", "RCT", "CONSORT", 200, 0.05, 0.8, 0.7, "RR", "2026-12-30", khung=khung,
                           hon_hop=meta)
        chu = chu if isinstance(chu, str) else "\n".join(map(str, chu))
        dong = next(x for x in chu.splitlines() if "**Quần thể chính:**" in x)
        assert muon in dong and "Nhóm can thiệp vs" not in dong


def test_ban_dang_ky_nhac_cap_nhat_tinh_trang_sau_khi_duyet() -> None:
    chu = (ROOT / "tools" / "run_g2_auto.py").read_text(encoding="utf-8")
    assert "Trường 16, 18 và 21 ghi tình trạng LÚC SOẠN" in chu


def test_da_chon_khong_chia_se_thi_phu_luc_thu_nghiem_cung_noi_khong(tmp_path) -> None:
    import run_g9_auto as G9A

    (tmp_path / "G9_PUBLICATION_READINESS.json").write_text(json.dumps({"data_availability": {
        "decision": "NOT_SHARED_WITH_JUSTIFICATION", "clinical_trial": True}}), encoding="utf-8", newline="\n")
    a10, da = G9A.lap_o_da_chot_g9(G9A.build_part3_data_availability({}, "S"), tmp_path, "S")
    assert "- Dữ liệu sẽ chia sẻ: Không chia sẻ" in a10 and "- Bắt đầu/thời hạn: Không áp dụng" in a10
    assert "repository: Không áp dụng" in a10
    assert "- Tài liệu liên quan: [CẦN]" in a10 and "phu_luc_thu_nghiem" in da  # đề cương vẫn là việc người khai


def test_ma_khac_co_loi_khong_moi_thi_khong_bi_giu() -> None:
    """Chỉ ô tính mới mới xét lời «không mới»: làm được bằng kỹ thuật không mới là lý do tốt cho tính khả thi."""
    chu = "Kỹ thuật đo không có gì mới, ba điều dưỡng làm được trong sáu tháng"
    assert G0Q._finer_ket_luan(chu, "finer_feasible") == "dat"
    assert G0Q._finer_ket_luan(chu, "finer_novel") == "can_ly_do"
