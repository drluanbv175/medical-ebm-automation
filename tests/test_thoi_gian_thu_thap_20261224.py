"""Kỳ thu thập số liệu in trong bài phải là kỳ ĐÃ DIỄN RA (24/12/2026 — đọc bài thử nghiệm giả lập như phản biện: dữ
liệu khoá ngày 24/12/2026 mà bài in «Thời gian nghiên cứu: 2027-03 đến 2028-03»; không cổng nào so kỳ thu thập với ngày
Hội đồng Đạo đức chấp thuận, ngày đăng ký hay ngày khoá dữ liệu). Dữ liệu GIẢ, không PII."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO, REPO / "tools"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import approve_gate as AG  # noqa: E402
import g2_quality_gate as G2Q  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gia_lap_chan_thuc as CT  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import run_g7_auto as G7  # noqa: E402

from tests.test_chay_xuyen_suot_20261222 import Ctx  # noqa: E402

MA = "ZZ-THOI-GIAN"
KHOA = "2026-12-24"
THAT = {"tu": "2026-02-02", "den": "2026-11-27"}


def _ghi(p: Path, noi_dung) -> Path:
    p.write_text(noi_dung if isinstance(noi_dung, str) else json.dumps(noi_dung, ensure_ascii=False), encoding="utf-8",
                 newline="\n")
    return p


def _de_tai(d: Path, ke_hoach: str, khai=None, *, co_g6: bool = True, g1=None, g2=None, khoa: str = KHOA,
            thiet_ke: str = "cross_sectional") -> Path:
    if co_g6:
        _ghi(d / "G6_analysis_summary.json", {"n_total": 1})
        _ghi(d / "DATA_LOCK_manifest.json", {"lock_date": khoa})
    _ghi(d / "study_meta.json", {"gate_params": {
        "G1": {"design": thiet_ke, "study_period": ke_hoach, **(g1 or {})}, "G2": g2 or {},
        "G5": {"thoi_gian_thu_thap": khai} if khai else {}}})
    return d


# ───────────── bản thảo ─────────────
@pytest.mark.parametrize("ke_hoach", [
    "2027-03 đến 2028-03", "03/2027–03/2028", "Từ tháng 3 năm 2027 đến tháng 3 năm 2028", "2027",
    "Dự kiến từ tháng 02/2026 đến tháng 04/2026"])
def test_ky_chua_dien_ra_khong_in_nhu_da_xay_ra(tmp_path, ke_hoach):
    """Khoảng trơn không có chữ «dự kiến» mà muộn hơn tháng khoá dữ liệu vẫn là kế hoạch."""
    cau = G7.cau_thoi_gian_g7(_de_tai(tmp_path, ke_hoach))
    assert cau.startswith("[CẦN") and "gate_params.G5.thoi_gian_thu_thap" in cau and ke_hoach not in cau


def test_ky_trong_de_cuong_da_qua_thi_dung_nguyen(tmp_path):
    assert G7.cau_thoi_gian_g7(_de_tai(tmp_path, "2026-02 đến 2026-12")) is None  # tới đúng tháng khoá dữ liệu
    assert G7.cau_thoi_gian_g7(_de_tai(tmp_path, "2026-02 đến 2026-12", khoa="2026-11-30")).startswith("[CẦN")
    assert G7.cau_thoi_gian_g7(_de_tai(tmp_path / "x", "2027-03 đến 2028-03", co_g6=False)
                               if (tmp_path / "x").mkdir() is None else tmp_path) is None, "bản khung in kế hoạch"


def test_da_khai_thi_luon_in_ngay_that(tmp_path):
    """Bản cũ chỉ thay khi đề cương nói «dự kiến»: khai ngày thật rồi mà bài vẫn in khoảng của kế hoạch."""
    d = _de_tai(tmp_path, "2027-03 đến 2027-09", THAT)
    assert G7.cau_thoi_gian_g7(d) == "Thu thập số liệu từ ngày 02/02/2026 đến ngày 27/11/2026."
    van = G7.thoi_gian_thu_thap_g7("*Thời gian:* 2027-03 đến 2027-09. Tài liệu: Nguyen 2027.", d)
    assert van == "*Thời gian:* Từ ngày 02/02/2026 đến ngày 27/11/2026. Tài liệu: Nguyen 2027."
    assert G7.thoi_gian_thu_thap_g7(van, d) == van, "chạy lại không thay chồng"


@pytest.mark.parametrize("truoc,sau", [
    ("Từ 2027-03 đến 2027-09.", "."), ("(2027-03 đến 2027-09)", ")"),
    ("Kỳ 2027-03 đến 2027-09, tại phòng khám.", ", tại phòng khám."),
    ("Kỳ 2027-03 đến 2027-09 tại phòng khám.", " tại phòng khám."),
    ("2027-03 đến 2027-09\nDòng sau", ".\nDòng sau"), ("2027-03 đến 2027-09 Câu sau", ". Câu sau")])
def test_dau_cau_quanh_cho_thay(tmp_path, truoc, sau):
    """Lời đề cương đứng trước dấu chấm từng thành «27/11/2026..» — dấu câu theo chỗ đứng, mỗi câu một dấu."""
    ra = G7.thoi_gian_thu_thap_g7(truoc, _de_tai(tmp_path, "2027-03 đến 2027-09", THAT))
    assert ra.endswith("ngày 27/11/2026" + sau), ra
    assert ("Kỳ Thu" not in ra) and ("Từ Thu" not in ra), "đứng giữa câu thì không viết hoa: " + ra


def test_cau_moi_mang_nguyen_loi_cu_thi_khong_thay_chong(tmp_path):
    """Lời đề cương chỉ có cửa sổ hồ sơ: câu mới giữ nguyên vế ấy; ô đã lấy câu mới từ nguồn thì không thay lần hai."""
    ke, dau = "Dữ liệu 2020-01 đến 2025-12", "*Thời gian:* "
    d, moi = _de_tai(tmp_path, ke, THAT), ke + "; trích số liệu từ ngày 02/02/2026 đến ngày 27/11/2026."
    assert G7.cau_thoi_gian_g7(d) == moi
    assert G7.thoi_gian_thu_thap_g7(dau + moi, d) == dau + moi
    assert G7.thoi_gian_thu_thap_g7(dau + ke + ".", d) == dau + moi


def test_ngay_tuyen_nguoi_cuoi_duoc_in(tmp_path):
    d = _de_tai(tmp_path, "2027-03 đến 2028-03", {**THAT, "tuyen_den": "2026-05-29"})
    assert G7.cau_thoi_gian_g7(d) == ("Thu thập số liệu từ ngày 02/02/2026 đến ngày 27/11/2026, "
                                      "tuyển người tham gia đến ngày 29/05/2026.")


@pytest.mark.parametrize("khai,ly_do", [
    (None, "chưa khai"), ({"tu": "02/02/2026", "den": "2026-11-27"}, "YYYY-MM-DD"),
    ({"tu": "2026-02-02"}, "YYYY-MM-DD"),
    ({"tu": "2026-11-27", "den": "2026-02-02"}, "trước ngày bắt đầu"),
    ({**THAT, "tuyen_den": "2026-01-01"}, "trước ngày bắt đầu"), ({**THAT, "tuyen_den": "2026-12-01"}, "trước ngày")])
def test_khai_sai_thi_coi_nhu_chua_khai(tmp_path, khai, ly_do):
    moc, noi = G7.thoi_gian_that_g7(_de_tai(tmp_path, "2027-03 đến 2027-09", khai))
    assert moc is None and ly_do in noi
    assert G7.cau_thoi_gian_g7(tmp_path).startswith("[CẦN")


def test_hoi_cuu_giu_cua_so_ho_so_va_noi_trich_so_lieu(tmp_path):
    ke = "Dữ liệu 2020-01 đến 2025-12; phân tích 2027-03 đến 2027-09"
    assert G7.cau_thoi_gian_g7(_de_tai(tmp_path, ke, THAT)) == (
        "Dữ liệu 2020-01 đến 2025-12; trích số liệu từ ngày 02/02/2026 đến ngày 27/11/2026.")
    chua = G7.cau_thoi_gian_g7(_de_tai(tmp_path, ke))
    assert chua.startswith("Dữ liệu 2020-01 đến 2025-12; [CẦN") and "2027" not in chua


def test_dong_tu_theo_loai_tuyen(tmp_path):
    for che_do, dau in (("RETROSPECTIVE_SECONDARY_DATA", "Trích số liệu"), ("NOT_APPLICABLE", "Thực hiện nghiên cứu"),
                        ("PROSPECTIVE_NEW_PARTICIPANTS", "Thu thập số liệu")):
        cau = G7.cau_thoi_gian_g7(_de_tai(tmp_path, "2027-03 đến 2027-09", THAT, g2={"recruitment_mode": che_do}))
        assert cau.startswith(dau + " từ ngày"), cau


def test_loi_de_cuong_chi_co_nam_khong_sua_nam_cua_tai_lieu(tmp_path):
    """«2027» đứng lẻ: thay theo chữ sẽ đổi luôn năm của tài liệu tham khảo; ô thời gian lấy câu đúng từ nguồn."""
    d = _de_tai(tmp_path, "2027", THAT)
    van = "Nguyen A. Bài báo. Tap chi. 2027;12:1–9."
    assert G7.thoi_gian_thu_thap_g7(van, d) == van
    ra, _ = G7.lap_o_da_chot_g7("[CẦN — đơn vị/bệnh viện, tỉnh/thành, thời gian nghiên cứu]", d, MA)
    assert "từ ngày 02/02/2026 đến ngày 27/11/2026" in ra and "2027" not in ra, ra


def test_khoi_tuyen_chon_va_theo_doi_cua_thu_nghiem(tmp_path):
    """CONSORT 2025 mục 23a đòi ngày THẬT; chưa có kết quả thì bản khung in kế hoạch và nói rõ là theo đề cương."""
    g1 = {"follow_up_schedule": "Ban đầu, tháng 3 và tháng 6"}

    def dong(**kw) -> str:
        d = _de_tai(tmp_path, "03/2027–03/2028", thiet_ke="rct", g1=g1, **kw)
        ds = [x for x in G7.khoi_consort_bo_sung_g7(d, MA, "rct")["ket_qua"] if "Thời gian tuyển chọn" in x]
        assert len(ds) == 1, ds
        return ds[0]

    assert "theo đề cương:* 03/2027–03/2028" in dong(co_g6=False)
    cho = dong()
    assert "[CẦN" in cho and "tuyen_den" in cho and "2027" not in cho
    assert dong(khai={**THAT, "tuyen_den": "2026-05-29"}) == (
        "*Thời gian tuyển chọn và theo dõi:* tuyển người tham gia từ ngày 02/02/2026 đến ngày 29/05/2026, theo dõi đến "
        "ngày 27/11/2026; lịch đánh giá: ban đầu, tháng 3 và tháng 6.  ")


# ───────────── cổng G7 ─────────────
BAI = "Thu thập số liệu từ ngày 02/02/2026 đến ngày 27/11/2026."


def _cong_g7(d: Path, *, khai=THAT, duyet="2026-01-12", khoa=KHOA, dang_ky=None, thiet_ke="cross_sectional", g2=None,
             bai: str = BAI, khoa_g2: str = "LOCKED"):
    _de_tai(d, "2027-03 đến 2027-09", khai, khoa=khoa, thiet_ke=thiet_ke, g2=g2)
    _ghi(d / "G2_checkpoint.json", {"g2_status": khoa_g2, "g2_approval_date": duyet})
    goi = d / f"G2_A3_ETHICS_PACKAGE_{d.name}.md"
    goi.unlink(missing_ok=True)
    if dang_ky:
        _ghi(goi, G2Q.append_attestation("Hồ sơ đạo đức thử.\n", {"registration": {"registration_date": dang_ky}}))
    return G7Q.doi_chieu_thoi_gian_thu_thap(d, bai)


def test_cong_g7_dung_thu_tu_thi_dat_va_chua_khai_thi_khong_cham(tmp_path):
    r = _cong_g7(tmp_path)
    assert r["status"] == "PASS", r
    assert _cong_g7(tmp_path, khai=None) is None
    assert _cong_g7(tmp_path, duyet="2026-02-02", khoa="2026-11-27")["status"] == "PASS", "cùng ngày là đúng thứ tự"


def test_cong_g7_chan_thu_thap_sau_ngay_khoa_du_lieu(tmp_path):
    r = _cong_g7(tmp_path, khoa="2026-11-26")
    assert r["status"] == "BLOCK" and "sau ngày khoá dữ liệu 26/11/2026" in r["evidence"]
    gop = G7Q.doi_chieu_phan_tich_sap_g6(tmp_path, BAI)
    assert gop["status"] == "BLOCK" and "ngày khoá dữ liệu" in gop["evidence"], "phải nối vào G7-AUTO-08"


def test_cong_g7_chan_thu_thap_truoc_ngay_hoi_dong_chap_thuan(tmp_path):
    r = _cong_g7(tmp_path, duyet="2026-02-03")
    assert r["status"] == "BLOCK" and "trước ngày Hội đồng Đạo đức chấp thuận 03/02/2026" in r["evidence"]
    assert "khai ngày TRÍCH số liệu" in r["evidence"], "hồ sơ có sẵn: chỉ rõ ngày nào phải khai"
    assert _cong_g7(tmp_path, duyet="2026-02-03", khoa_g2="PENDING")["status"] == "PASS", "quyết định chưa có hiệu lực"
    thu = _cong_g7(tmp_path, duyet="2026-02-03", thiet_ke="rct")
    assert thu["status"] == "BLOCK" and "TRÍCH" not in thu["evidence"]


def test_cong_g7_chap_thuan_lai_sau_sua_doi_thi_nguoi_doi_chieu(tmp_path):
    r = _cong_g7(tmp_path, duyet="2026-06-01", g2={"ngay_chap_thuan_lan_dau": "2026-01-12"})
    assert r["status"] == "REVIEW" and "lần chấp thuận đầu 12/01/2026" in r["evidence"]
    r = _cong_g7(tmp_path, duyet="2026-06-01", g2={"ngay_chap_thuan_lan_dau": "2026-03-01"})
    assert r["status"] == "BLOCK", "lần chấp thuận đầu cũng sau ngày bắt đầu thì vẫn là thu thập khi chưa được phép"


def test_cong_g7_thu_nghiem_dang_ky_sau_khi_da_tuyen_phai_noi_thang(tmp_path):
    r = _cong_g7(tmp_path, dang_ky="2026-03-01", thiet_ke="rct")
    assert r["status"] == "BLOCK" and "đăng ký thử nghiệm 01/03/2026" in r["evidence"]
    noi = _cong_g7(tmp_path, dang_ky="2026-03-01", thiet_ke="rct",
                   bai=BAI + " Thử nghiệm được đăng ký sau khi đã tuyển.")
    assert noi["status"] == "PASS", noi
    assert _cong_g7(tmp_path, dang_ky="2026-03-01")["status"] == "PASS", "cắt ngang không thuộc nghĩa vụ ICMJE"
    assert _cong_g7(tmp_path, dang_ky="2026-02-02", thiet_ke="rct")["status"] == "PASS"


@pytest.mark.parametrize("bai,trang_thai", [
    ("Thu thập từ tháng 2/2026 đến tháng 11/2026.", "PASS"), ("Từ tháng 02 năm 2026 đến tháng 11 năm 2026.", "PASS"),
    ("Thu thập từ ngày 02/02/2026.", "REVIEW"), ("Không nói gì.", "REVIEW")])
def test_cong_g7_bai_phai_neu_dung_ky_da_khai(tmp_path, bai, trang_thai):
    r = _cong_g7(tmp_path, bai=bai)
    assert r["status"] == trang_thai, r
    if trang_thai == "REVIEW":
        assert "27/11/2026" in r["evidence"]


# ───────────── cổng G2, lệnh ký, lệnh chạy xuyên suốt ─────────────
def test_tuyen_truoc_chap_thuan():
    n = date.fromisoformat
    f = G2Q.tuyen_truoc_chap_thuan
    assert f(n("2026-02-01"), n("2026-02-02"), {}) and not f(n("2026-02-02"), n("2026-02-02"), {})
    assert not f(None, n("2026-02-02"), {}) and not f(n("2026-02-01"), None, {})
    assert not f(n("2026-02-01"), n("2026-06-01"), {"ngay_chap_thuan_lan_dau": "2026-01-12"})
    assert f(n("2026-02-01"), n("2026-06-01"), {"ngay_chap_thuan_lan_dau": "2026-03-01"})
    assert f(n("2026-02-01"), n("2026-02-02"), {"ngay_chap_thuan_lan_dau": "2026-03-01"}), "ngày khai muộn không nới"


@pytest.mark.parametrize("tuyen,sai", [("2026-07-26", True), ("2026-08-15", False)])
def test_ho_so_ky_g2_doi_tuyen_sau_ngay_chap_thuan(tuyen, sai):
    from tests.test_g2_quality_gate import _attestation, _meta  # noqa: PLC0415

    meta = _meta()
    att = _attestation("TEST-G2", "gói", meta=meta, approval_date="2026-07-27", first_enrolment_date=tuyen)
    att["registration"]["registration_date"] = "2026-07-25"
    loi = G2Q.validate_attestation(attestation=att, package_text=G2Q.append_attestation("gói", att), study="TEST-G2",
                                   design_code="rct", meta=meta, today=date(2026, 7, 27))
    assert (G2Q.LOI_TUYEN_TRUOC_CHAP_THUAN in loi) is sai, loi


@pytest.mark.parametrize("lan_dau,tu_choi", [(None, True), ("2026-01-05", False)])
def test_lenh_ky_g2_tu_choi_tuyen_truoc_chap_thuan(tmp_path, lan_dau, tu_choi):
    d = tmp_path / MA
    d.mkdir()
    _ghi(d / "study_meta.json", {"design_code": "rct", "gate_params": {
        "G1": {"design": "rct"}, "G2": {"ngay_chap_thuan_lan_dau": lan_dau} if lan_dau else {}}})
    goi = _ghi(d / f"G2_A3_ETHICS_PACKAGE_{MA}.md", "Hồ sơ đạo đức thử.\n")
    args = argparse.Namespace(
        study=MA, reviewer_ref="IRB-01", scope="", g2_ethics_decision="APPROVED", g2_ethics_committee_ref="IRB-01",
        g2_approval_scope=None, g2_approval_number="GL-1", g2_approval_date="2026-06-01",
        g2_valid_until=(date.today() + timedelta(days=300)).isoformat(), g2_no_expiry_confirmed=False,
        g2_protocol_version="1.0", g2_icf_version="1.0", g2_icf_waiver_approved=False,
        g2_recruitment_mode="PROSPECTIVE_NEW_PARTICIPANTS", g2_registration_status="REGISTERED",
        g2_registry="ClinicalTrials.gov", g2_registration_id="NCT00000001", g2_registration_date="2026-01-10",
        g2_first_enrolment_date="2026-02-01", g2_first_search_date=None)
    _, loi = AG._prepare_g2_attestation(args, goi, goi.read_text(encoding="utf-8"), d)
    assert (G2Q.LOI_TUYEN_TRUOC_CHAP_THUAN in loi) is tu_choi, loi


def test_chay_xuyen_suot_bao_truoc_khi_khoa_du_lieu(tmp_path):
    c = Ctx(tmp_path)
    c.ghi("G2_checkpoint.json", {"g2_status": "LOCKED", "g2_approval_date": "2026-01-12"})

    def thieu(khai):
        c.ghi("study_meta.json", {"gate_params": {"G5": {"thoi_gian_thu_thap": khai}}})
        return c.thieu_thoi_gian_thu_thap()

    assert thieu(THAT) == []
    mai = (date.today() + timedelta(days=1)).isoformat()
    assert any("còn ở tương lai" in x for x in thieu({"tu": "2026-02-02", "den": mai}))
    truoc = thieu({"tu": "2026-01-11", "den": "2026-11-27"})
    assert len(truoc) == 1 and "trước ngày Hội đồng Đạo đức chấp thuận 12/01/2026" in truoc[0] and "TRÍCH" in truoc[0]
    assert "tuyen_den" in thieu(None)[0], "thử nghiệm phải biết khai thêm ngày tuyển người cuối"


# ───────────── lịch của bộ giả lập ─────────────
def _moi_kich_ban():
    return {**TV.GL.KICH_BAN, **TV._kich_ban_kho(), **CT.kich_ban_chan_thuc()}


@pytest.mark.parametrize("hom_nay", [date(2026, 12, 24), date(2027, 1, 1), date(2027, 3, 31), date(2028, 2, 29)])
def test_lich_moi_kich_ban_da_dien_ra_vao_ngay_chay(hom_nay):
    kb = _moi_kich_ban()
    assert len(kb) == 60
    for ma, k in kb.items():
        moi, lich = TV.lich_da_dien_ra(k, hom_nay)
        assert lich["tu"] <= lich["tuyen_den"] <= lich["den"] < hom_nay, (ma, lich)
        con = [m[0] for m in TV._MOC_LICH.finditer(repr({**moi, "ho_so_tron_vong": None}))
               if (int(m["n1"] or m["n2"] or m["n3"]), int(m["t1"] or m["t2"] or 1)) > (hom_nay.year, hom_nay.month)]
        assert not con, (ma, "còn mốc ở tương lai", con[:4])
        assert (k is not moi) and TV.lich_da_dien_ra(k, hom_nay)[1] == lich, "kịch bản gốc không bị sửa tại chỗ"


def test_lich_giu_cua_so_du_lieu_co_san_va_do_dai_ky():
    kb = _moi_kich_ban()
    moi, lich = TV.lich_da_dien_ra(kb["thuan_tap_phoi_nhiem"], date(2026, 12, 24))
    assert moi["pi"]["G1"]["study_period"] == "Dữ liệu 2020-01 đến 2025-12; phân tích 2026-05 đến 2026-11"
    assert (lich["tu"], lich["den"]) == (date(2026, 5, 1), date(2026, 11, 30))
    moi, lich = TV.lich_da_dien_ra(kb["thuan_tap_truoc_sau"], date(2026, 12, 24))  # «Tuyển …; đo lần 2 …; phân tích …»
    assert (lich["tu"], lich["tuyen_den"], lich["den"]) == (date(2025, 9, 1), date(2026, 2, 28), date(2026, 8, 31))
    _, lich = TV.lich_da_dien_ra(kb["cat_ngang_doi_chung_qft"], date(2026, 12, 24))
    assert lich["tu"] == date(2026, 1, 1), "năm đứng lẻ: kỳ nằm trong đúng năm được in"
    goc = kb["rct_nhi_phan"]["pi"]["G1"]["study_period"]
    moi, _ = TV.lich_da_dien_ra(kb["rct_nhi_phan"], date(2029, 5, 2))
    assert moi["pi"]["G1"]["study_period"] == goc, "kế hoạch đã ở quá khứ thì không lùi"


def test_cot_ngay_nam_trong_ky_tuyen_va_doi_ky_khong_doi_so_lieu():
    kb = _moi_kich_ban()["rct_nhi_phan"]
    moi, lich = TV.lich_da_dien_ra(kb, date(2026, 12, 24))
    g3 = {"p0": 0.48, "effect_size": 1.4}
    cu = TV.sinh_du_lieu("rct", kb["bien_so"], g3, 300)
    ra = TV.sinh_du_lieu("rct", moi["bien_so"], g3, 300, ky=(lich["tu"], lich["tuyen_den"]))
    ngay = [date.fromisoformat(r["ngay_ngau_nhien"]) for r in ra]
    assert lich["tu"] <= min(ngay) and max(ngay) <= lich["tuyen_den"] and max(ngay) - min(ngay) > timedelta(days=120)
    bo = [{k: v for k, v in r.items() if k != "ngay_ngau_nhien"} for r in ra]
    assert bo == [{k: v for k, v in r.items() if k != "ngay_ngau_nhien"} for r in cu]


@pytest.mark.parametrize("ma,ten", [("rct_buoc_thang", "buoc_thang"), ("thuan_tap_ban_thuc_nghiem", "ban_thuc_nghiem")])
def test_hai_bo_sinh_tu_rai_ngay_theo_lich_moi(ma, ten):
    """Bậc thang và bán thực nghiệm tự rải ngày theo bước, theo tuần: phải bắt đầu từ ngày của lịch đã lùi."""
    kb = _moi_kich_ban()[ma]
    moi, lich = TV.lich_da_dien_ra(kb, date(2026, 12, 24))
    hang = TV.sinh_du_lieu(kb["thiet_ke"], moi["bien_so"], kb["pi"]["G3"], 600, bien_the=moi["bien_the"])
    ngay = sorted(date.fromisoformat(v) for r in hang for v in r.values()
                  if isinstance(v, str) and len(v) == 10 and v[4] == v[7] == "-")
    assert ngay and ngay[0] >= lich["tu"] and ngay[-1] <= lich["den"], (ngay[0], ngay[-1], lich)
    assert date.fromisoformat(moi["bien_the"][ten]["bat_dau"]) >= lich["tu"]


def test_ho_so_g2_cua_gia_lap_xep_dung_thu_tu(tmp_path):
    """Chấp thuận → đăng ký → người đầu tiên → khoá; số quyết định mang năm của ngày chấp thuận."""
    dem = 0
    for ma in _moi_kich_ban():
        tv = TV.TronVong(ma, tmp_path / ma, hom_nay=date(2026, 12, 24), chay=lambda *a, **k: {"ma": 0, "dong": []})
        ky = {k: tv._ngay(v) for k, v in ((tv.kb.get("ho_so_tron_vong") or {}).get("ky_G2") or {}).items()
              if isinstance(v, str)}
        if "--g2-approval-date" not in ky:
            continue
        dem += 1
        duyet, tu = date.fromisoformat(ky["--g2-approval-date"]), tv.lich["tu"]
        moc = [duyet, *(date.fromisoformat(ky[k]) for k in ("--g2-registration-date", "--g2-first-enrolment-date",
                                                            "--g2-first-search-date") if ky.get(k))]
        assert moc == sorted(moc) and duyet < tu and moc[-1] <= tu, (ma, moc, tu)
        assert ky["--g2-approval-number"].endswith(f"/{duyet.year}"), (ma, ky["--g2-approval-number"])
    assert dem >= 50, dem


def test_gia_lap_khai_ky_thu_thap_truoc_khi_khoa(tmp_path):
    tv = TV.TronVong("rct_nhi_phan", tmp_path, hom_nay=date(2026, 12, 24), chay=lambda *a, **k: {"ma": 0, "dong": []})
    tv.out.mkdir(parents=True, exist_ok=True)
    tv._khai_thoi_gian_thu_thap([{"ngay_ngau_nhien": "2025-12-01"}, {"ngay_ngau_nhien": "2026-05-03"}, {}])
    meta = json.loads((tv.out / "study_meta.json").read_text(encoding="utf-8"))
    khai = meta["gate_params"]["G5"]["thoi_gian_thu_thap"]
    assert khai == {"tu": "2025-11-01", "den": "2026-11-30", "tuyen_den": "2026-05-03"}


def test_buoc_g5_dung_lich_moi_va_khai_ky_truoc_khi_nhap_lieu(tmp_path, monkeypatch):
    """Nối thật ở bước G5 của bộ giả lập: cột ngày sinh trong kỳ tuyển và kỳ thu thập được khai trước mọi bước nhập
    liệu, khoá dữ liệu."""
    class _Dung(Exception):
        pass

    tv = TV.TronVong("rct_nhi_phan", tmp_path, hom_nay=date(2026, 12, 24), chay=lambda *a, **k: {"ma": 0, "dong": []})
    tv.out.mkdir(parents=True, exist_ok=True)
    nhan: dict = {}

    def _sinh(*a, **k):
        nhan.update(k)
        return [{"ngay_ngau_nhien": "2026-05-03"}]

    def _toi_buoc_nhap_lieu(hs):
        raise _Dung

    monkeypatch.setattr(TV, "sinh_du_lieu", _sinh)
    monkeypatch.setattr(tv, "_n_g3", lambda: 10)
    monkeypatch.setattr(tv, "_khai_nguong_sai_nhap_lieu", _toi_buoc_nhap_lieu)
    with pytest.raises(_Dung):
        tv.g5()
    assert nhan["ky"] == (tv.lich["tu"], tv.lich["tuyen_den"]) and tv.lich["tuyen_den"] < date(2026, 12, 24)
    meta = json.loads((tv.out / "study_meta.json").read_text(encoding="utf-8"))
    assert meta["gate_params"]["G5"]["thoi_gian_thu_thap"]["tuyen_den"] == "2026-05-03"
