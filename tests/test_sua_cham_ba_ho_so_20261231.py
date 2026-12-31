# -*- coding: utf-8 -*-
"""Sửa theo người chấm đọc ba bộ hồ sơ giả lập (31/12/2026): thử nghiệm, cắt ngang, thuần tập hồi cứu.

Mỗi phép thử giữ một lỗi người chấm nêu và đã kiểm lại trên hồ sơ gốc: kế hoạch hứa đường cong bậc ba mà bộ máy không
chạy; đơn xin miễn phiếu đồng ý ở đề tài gặp từng người; rủi ro của một nghiên cứu khác; phiếu tiếng Anh còn tiếng Việt;
lời hứa đề cương không có; hai quy tắc xoá dữ liệu trái nhau; chữ điều khiển phần mềm trong tài liệu nộp.
Cần bác sĩ kiểm chứng.
"""
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

GOC = Path(__file__).resolve().parents[1]
for _p in (str(GOC / "tests"), str(GOC / "tools"), str(GOC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gia_dinh_mo_hinh as GD  # noqa: E402
import kiem_them_g6 as KTG  # noqa: E402
import run_g2_auto as G2  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402

_VIET = re.compile(r"[ăâđêôơưàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ]", re.IGNORECASE)


# ───────────────────────── 1. đường cong bậc ba mà SAP §5 định trước
def _cong(n: int = 1500) -> pd.DataFrame:
    """Tuổi liên quan theo đường cong KHÔNG đối xứng với cả nhóm lẫn kết cục: bỏ một trong hai cột phi tuyến là ước
    lượng của nhóm đổi hẳn (1,12 thành 1,38), nên phép so với bản tính lại mới bắt được."""
    r = np.random.default_rng(7)
    x = r.normal(0, 1, n)
    luon = np.sin(2.2 * x)
    g = (r.random(n) < 1 / (1 + np.exp(-1.2 * luon))).astype(int)
    y = (r.random(n) < np.clip(0.2 * np.exp(0.2 * g + 0.3 * (x ** 2 - 1) + 0.6 * luon), 0, 1)).astype(int)
    return pd.DataFrame({"y": y, "g": g, "x": 50 + 10 * x})


def _harrell(x: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Cột phi tuyến của đường cong bậc ba hạn chế viết lại từ công thức (Harrell), độc lập với bộ máy."""
    k = len(t)
    p = lambda u: np.where(u > 0, u, 0.0) ** 3  # noqa: E731
    return np.column_stack([p(x - t[j]) - p(x - t[k - 2]) * (t[k - 1] - t[j]) / (t[k - 1] - t[k - 2])
                            + p(x - t[k - 1]) * (t[k - 2] - t[j]) / (t[k - 1] - t[k - 2]) for j in range(k - 2)])


@pytest.mark.parametrize("ho", ["poisson", "logistic"])
def test_duong_cong_bac_ba_khop_tinh_lai(ho):
    import statsmodels.api as sm

    d = _cong()
    c = KTG.tuyen_tinh(d, "y", ["g"], ["x"], ho)["duong_cong"]
    z = ((d.x - d.x.mean()) / d.x.std()).to_numpy()
    cot = _harrell(z, np.quantile(z, [0.05, 0.35, 0.65, 0.95]))
    X = sm.add_constant(np.column_stack([d.g, z, cot]))
    m = sm.GLM(d.y, X, family=sm.families.Poisson()).fit(cov_type="HC0") if ho == "poisson" else \
        sm.Logit(d.y, X).fit(disp=False, maxiter=200)
    lo, hi = np.exp(np.asarray(m.conf_int())[1])
    assert (c["bien"], c["bien_cong"], c["so_nut"], c["phan_vi_nut"]) == ("g", ["x"], 4, [5, 35, 65, 95])
    assert c["uoc_luong"] == pytest.approx(math.exp(np.asarray(m.params)[1]), rel=1e-3)
    assert c["CI_95"] == [pytest.approx(lo, rel=2e-3), pytest.approx(hi, rel=2e-3)]


def test_duong_cong_chi_chay_khi_lech_va_ghi_ly_do_khi_khong_dat_nut():
    r = np.random.default_rng(3)
    g, x = r.integers(0, 2, 900), r.normal(0, 1, 900)
    thang = pd.DataFrame({"y": (r.random(900) < 0.2 * np.exp(0.2 * g + 0.1 * x)).astype(int), "g": g, "x": x})
    assert "duong_cong" not in KTG.tuyen_tinh(thang, "y", ["g"], ["x"], "poisson")
    d = _cong()
    d["x"] = np.where(d.x > 62, 3, np.where(d.x > 60, 2, np.where(d.x < 38, 4, np.where(d.x < 40, 5, 1))))
    c = KTG._duong_cong(lambda _t: pytest.fail("không được khớp"), d[["g", "x"]].astype(float), ["x"], "g")
    assert "bốn nút" not in c.get("ly_do", "") and "đặt 4 nút" in c["ly_do"] and "uoc_luong" not in c


TT_LECH = {"poisson_pr": {"tuyen_tinh": {
    "phep_kiem": "thêm số hạng bình phương", "bien": [{"bien": "tuoi", "p": 0.004, "ket_qua": "lech"}],
    "do_vung": {"bien": "nhom", "uoc_luong": 1.41, "CI_95": [1.11, 1.79], "nhan": KTG.NHAN_NGOAI_KE_HOACH},
    "duong_cong": {"bien": "nhom", "bien_cong": ["tuoi"], "so_nut": 4, "uoc_luong": 1.37, "CI_95": [1.08, 1.74],
                   "p": 0.01}}}}
GIA_DINH = "Kiểm dạng tuyến tính của tuổi; VIF < 5"


def test_bai_bao_dung_phan_tich_da_dinh_truoc():
    hua = " ".join(G7._ve_tuyen_tinh_phan_tan_g7(TT_LECH, None, GIA_DINH, hua_cong=True))
    assert "định trước" in hua and "đường cong bậc ba" in hua
    assert re.search(r"1[.,]37", hua) and not re.search(r"1[.,]41", hua)
    khong = " ".join(G7._ve_tuyen_tinh_phan_tan_g7(TT_LECH, None, GIA_DINH))
    assert "số hạng bình phương, ước lượng" in khong and re.search(r"1[.,]41", khong) and "đường cong" not in khong


def test_ke_hoach_hua_duong_cong_ma_chua_chay_thi_bai_khai(tmp_path, monkeypatch):
    import copy

    monkeypatch.setattr(G7, "_hop_dong_sap", lambda *_a: {})
    sap = {"gia_dinh_mo_hinh": GIA_DINH, "phi_tuyen": "thêm đường cong bậc ba hạn chế (restricted cubic spline)"}
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda *_a: sap)
    tt = copy.deepcopy(TT_LECH)
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda _p: {"hop_le": True, "tom_tat": tt})
    assert not any("đường cong bậc ba" in x for x in G7.cac_lech_ke_hoach_g7(tmp_path, "S"))
    tt["poisson_pr"]["tuyen_tinh"]["duong_cong"] = {"ly_do": "không hội tụ"}
    assert any("đường cong bậc ba đã định trước chưa chạy" in x for x in G7.cac_lech_ke_hoach_g7(tmp_path, "S"))
    sap.pop("phi_tuyen")
    assert not any("đường cong bậc ba" in x for x in G7.cac_lech_ke_hoach_g7(tmp_path, "S"))


def test_hop_dong_doc_dong_phi_tuyen_va_khuon_neu_so_nut(monkeypatch):
    import hop_dong_sap as HD

    dong = G4._dong_phi_tuyen({"bien_lien_tuc_mo_hinh": ["tuoi"]}, "rct")[0]
    assert "bốn nút ở phân vị 5, 35, 65 và 95" in dong
    nhan, loi = re.match(r"- \*\*(.+?):\*\* (.+)", dong).groups()
    monkeypatch.setattr(HD, "nhan_tho", lambda _hd, so, ten: loi if (so, ten) == (5, nhan) else "")
    assert G7._hua_duong_cong_g7(HD.tom_tat_g7({"muc": {}}))  # dòng khuôn G4 in ra là dòng G7 đọc được


def test_bang_gia_dinh_neu_ket_qua_duong_cong():
    k = TT_LECH["poisson_pr"]["tuyen_tinh"]
    ghi = str(GD._dang_tuyen_tinh("poisson", k))
    assert "đường cong bậc ba hạn chế 4 nút: 1.37 (1.08–1.74)" in ghi and "tuoi" in ghi
    assert "CHƯA CHẠY được: vì sao" in str(GD._dang_tuyen_tinh("poisson", {**k, "duong_cong": {"ly_do": "vì sao"}}))


@pytest.mark.parametrize("dau,ngay", [
    ("2026-12-30T23:51:23.555604+00:00", "2026-12-31"),  # 06:51 ngày 31/12 ở Việt Nam
    ("2026-12-30T16:59:59Z", "2026-12-30"), ("2026-12-31T06:51:00+07:00", "2026-12-31"),
    ("2026-12-31", "2026-12-31"), ("2026-12-31T23:30:00", "2026-12-31"),
])
def test_ngay_ky_ke_hoach_theo_gio_viet_nam(dau, ngay):
    assert G7._ngay_khoa_sap("S", {"g4_lock_date": dau}) == ngay


# ───────────────────────── 2. hồ sơ đạo đức và phiếu đồng ý
QT = [{"muc": "an_danh", "gia_tri": "Phiếu chỉ mang mã nghiên cứu", "nguon": "G1"},
      {"muc": "huy_bang_noi", "gia_tri": "Bảng nối lưu riêng, huỷ sau khi khoá dữ liệu", "nguon": "SOP"}]
KHAO_SAT = "phỏng vấn và đo huyết áp một lần tại phòng khám"
HO_SO = "Trích hồ sơ bệnh án điện tử có sẵn"


def _goi(ma: str, g1=None, g2=None, risk=None, qt=QT) -> str:
    meta = {"gate_params": {"G1": g1 or {}, "G2": g2 or {}}}
    r = risk or G2.ap_nguon_du_lieu(G2.ap_xin_mien_icf(G2.get_risk_profile(ma), ma, meta), ma, meta)
    van = G2.generate_g2_full_package(
        topic="Chủ đề", study_name="ZZTEST-G2-CHAM", design_code=ma, design_primary=ma, reporting_std="STROBE", n_sr=3,
        n_rct=2, evidence_level="MẠNH — có SR/MA", registry=None, risk=r, run_date="2026-12-31T10:00:00", meta=meta,
        quy_trinh=qt)
    return G2.thu_gon_icf_khi_xin_mien(van, ma, meta)


def _nop(van: str) -> str:
    """Phần tài liệu nộp, bỏ ô [CẦN …]: ô còn trống nói cho người soạn biết khai ở đâu và mất đi khi đã điền."""
    return re.sub(r"\[CẦN[^\]]*\]", "", van[:van.index("## CƠ CHẾ MỞ KHÓA G2")])


@pytest.mark.parametrize("g1,g2,co", [
    ({"data_collection_method": KHAO_SAT}, {}, False),
    ({}, {"recruitment_mode": "PROSPECTIVE_NEW_PARTICIPANTS"}, False),
    ({"data_collection_method": "Trích kết quả đo huyết áp từ hồ sơ bệnh án"}, {}, True),
    ({"data_collection_method": KHAO_SAT}, {"icf_waiver_requested": True}, True),
    ({"data_collection_method": HO_SO}, {}, True),
    ({}, {}, True),
])
def test_don_xin_mien_chi_khi_khong_gap_nguoi_tham_gia_hoac_da_xin(g1, g2, co):
    assert ("## TÀI LIỆU 9" in _goi("cross_sectional", g1, g2)) is co


@pytest.mark.parametrize("ma", ["cohort", "case_control", "prediction", "cross_sectional"])
def test_rui_ro_cua_de_tai_chi_dung_ho_so(ma):
    goc = G2.get_risk_profile(ma)
    for meta in ({"gate_params": {"G1": {"data_collection_method": HO_SO}}},
                 {"gate_params": {"G2": {"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA"}}}):
        chu = " ".join(" ".join(r) for r in G2.ap_nguon_du_lieu(goc, ma, meta)["risks"])
        assert "Không tiếp xúc người bệnh" in chu and not re.search(r"mẫu máu|bộ câu hỏi|phỏng vấn", chu, re.I)
    assert G2.ap_nguon_du_lieu(goc, ma, {"gate_params": {"G1": {"data_collection_method": KHAO_SAT}}}) is goc


def _dong_khuon():
    ds = [r for v in G2.RISK_PROFILES.values() for r in v["risks"]]
    ds += [r for v in G2._RUI_RO_RCT_THEO_LOAI.values() for r in v]
    ds += G2.ap_nguon_du_lieu(G2.get_risk_profile("cohort"), "cohort",
                              {"gate_params": {"G1": {"data_collection_method": HO_SO}}})["risks"]
    return [r for r in G2.rui_ro_cho_nguoi_tham_gia(ds) if "[CẦN" not in r[0]]


def test_moi_dong_rui_ro_khuon_co_ban_tieng_anh():
    dong = _dong_khuon()
    assert len(dong) > 20
    for r in dong:
        en = " ".join(G2._dong_rui_ro([r], en=True).split())
        assert not _VIET.search(en), en
        assert re.search(r"\((?:very low|low|moderate|high|none)(?:–\w+)? probability, \w+(?:–\w+)? severity\)", en), en
    la = ("Rủi ro riêng của đề tài", "Thấp", "Nhẹ", "Biện pháp riêng")
    assert "Rủi ro riêng của đề tài" in G2._dong_rui_ro([la], en=True)  # câu của đề tài: máy không tự dịch


def test_phieu_chi_hua_dieu_moi_de_tai_lam_duoc():
    chu = " ".join(" ".join(r) for r in _dong_khuon())
    assert "chọn số nhận" not in chu and "giảm" not in chu and "ngừng nhận được" in chu.lower()
    van = _goi("cross_sectional", {"data_collection_method": KHAO_SAT})
    assert "sẽ nhận được tóm tắt kết quả" not in van and "muốn biết kết quả chung thì hỏi chủ nhiệm" in van


def test_mot_quy_tac_xoa_du_lieu():
    rct = " ".join(_goi("rct").split())
    assert "yêu cầu xóa dữ liệu được giải quyết như nêu ở mục 6g" in rct and "sửa hoặc xóa dữ liệu của mình" not in rct
    assert "kể cả khi anh/chị yêu cầu xóa" in rct
    assert "sửa hoặc xóa dữ liệu của mình" in " ".join(_goi("cohort", {"data_collection_method": KHAO_SAT}).split())
    assert "mục 6g" in G2._icf_quyen_du_lieu([], True) and "mục 6g" not in G2._icf_quyen_du_lieu([])


def test_o_chon_da_quyet_thi_in_mot_cau():
    g1 = {"data_collection_method": KHAO_SAT}
    van = " ".join(_goi("cross_sectional", g1, {"ho_tro_nguoi_tham_gia": "Không có khoản hỗ trợ nào.",
                                                "du_lieu_khi_rut_lui": "được giữ ở dạng đã khử định danh"}).split())
    assert "Không có khoản hỗ trợ nào." in van and "☐ Có hỗ trợ" not in van and "☐ Không có hỗ trợ" not in van
    assert "dữ liệu đã thu thập được giữ ở dạng đã khử định danh" in van and "☐ sẽ bị xóa" not in van
    van = _goi("cross_sectional", g1)
    assert "☐ Có hỗ trợ" in van and "☐ sẽ bị xóa" in van


@pytest.mark.parametrize("ma,g1,g2", [
    ("rct", {}, {"recruitment_mode": "PROSPECTIVE_NEW_PARTICIPANTS", "intervention_type": "behavioral"}),
    ("cohort", {"data_collection_method": HO_SO}, {"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA",
                                                   "icf_waiver_requested": True}),
    ("cross_sectional", {"data_collection_method": KHAO_SAT}, {"recruitment_mode": "PROSPECTIVE_NEW_PARTICIPANTS",
                                                               "registration_registry": "ClinicalTrials.gov"}),
])
def test_tai_lieu_nop_khong_con_chu_dieu_khien_phan_mem(ma, g1, g2):
    van = _goi(ma, g1, g2)
    assert "<!--" not in van and "prior art thật" not in van
    chu_may = r"gate_params|study_meta|G2_STATUS|G2 LOCKED|HMAC|\brun_g\d+_auto|icf_waiver_requested"
    assert not re.search(chu_may, _nop(van))
    assert "không phải mức chứng cứ" in van and "MẠNH" not in _nop(van)
    assert "Không lưu PII" not in van and "bảng liên kết lưu riêng, có mật khẩu" in van


def test_ghi_chu_mien_van_la_dau_hieu_may_doc():
    van = _goi("cohort", {"data_collection_method": HO_SO}, {"icf_waiver_requested": True})
    assert G2.la_ho_so_xin_mien_icf(van)


# ───────────────────────── 3. đề cương nộp: nối dòng ngắt cứng không mất dấu câu
def test_noi_dong_phieu_dong_y_giu_dau_cau():
    class N:
        g2_text = ("## TÀI LIỆU 4 — ICF\n\n```\n3. RỦI RO VÀ BẤT TIỆN CÓ THỂ XẢY RA\n"
                   "   • Gánh nặng thời gian: Nhẹ → Các lần hẹn được xếp trùng lần tái khám khi có thể;\n"
                   "     anh/chị dừng được bất cứ lúc nào\n\n5. BẢO MẬT THÔNG TIN CÁ NHÂN\n"
                   "   Khi bảng nối chưa bị huỷ, anh/chị có quyền yêu cầu xem,\n"
                   "   sửa hoặc xóa dữ liệu của mình.\n\n"
                   "   Kính gửi Ông/Bà,\n   Chúng tôi mời Ông/Bà tham gia.\n```\n\n"
                   "## TÀI LIỆU 5 — EN\n")

    van = "\n".join(SDC.phieu_dong_y(N()))
    assert "khi có thể; anh/chị dừng được" in van
    assert "yêu cầu xem, sửa hoặc xóa dữ liệu của mình" in van
    assert "Kính gửi Ông/Bà\n\nChúng tôi mời" in van  # lời chào vẫn đứng riêng một đoạn


# ───────────────────────── 4. bộ diễn tập trả lời theo đề tài
def test_bo_dien_tap_tra_loi_theo_cach_gap_nguoi_tham_gia():
    import gia_lap_tron_vong as GLT

    class V(GLT.TronVong):
        def __init__(self, thiet_ke, meta):  # noqa: D107 — chỉ dùng hai hàm thuần
            self.thiet_ke, self._m = thiet_ke, meta

        def _meta(self):
            return self._m

        def _ngay(self, x):
            return x.replace("<NAM_CHAP_THUAN>", "2026")

    mot_lan = {"gate_params": {"G1": {"data_collection_method": KHAO_SAT}, "G2": {}}}
    v = V("cross_sectional", mot_lan)
    v._quyet_dinh_phieu_dong_y(mot_lan)
    assert "Không có khoản hỗ trợ" in mot_lan["gate_params"]["G2"]["ho_tro_nguoi_tham_gia"]
    tra = v._tra_loi_g2_theo_de_tai({"ky_G2": {"--g2-approval-number": "GL-001/<NAM_CHAP_THUAN>"}})
    assert ("se co so irb", "Số phê duyệt của Hội đồng: GL-001/2026") == (tra[0][0], tra[0][1])
    ho_so = {"gate_params": {"G1": {"data_collection_method": HO_SO}, "G2": {"icf_waiver_requested": True}}}
    v = V("cohort", ho_so)
    v._quyet_dinh_phieu_dong_y(ho_so)
    import can_cu_dao_duc as CC
    khoa = {k for k, _ in (*CC.BA_DIEU_KIEN_CIOMS, CC.DIEU_KIEN_TT43)}
    assert set(ho_so["gate_params"]["G2"]["mien_icf_lap_luan"]) == khoa
    assert "ho_tro_nguoi_tham_gia" not in ho_so["gate_params"]["G2"]
    assert any("chỉ dùng hồ sơ có sẵn" in t for _, t in v._tra_loi_g2_theo_de_tai({}))


class _VongGia:
    """Vỏ tối thiểu để gọi hàm của bộ diễn tập mà không chạy cả vòng."""

    def __new__(cls, out, kb, meta=None):
        import gia_lap_tron_vong as GLT

        v = object.__new__(GLT.TronVong)
        v.out, v.kb, v.study, v.o, v.thiet_ke = out, kb, "S", [], "rct"
        v._meta = lambda: meta or {}
        return v


def test_phieu_dien_tap_khong_trung_ma_cau(tmp_path):
    bien = [("record_id", "text", "Mã nghiên cứu", "", "", "", ""), ("ngay", "text", "Ngày", "", "", "", ""),
            ("kc", "radio", "Kết cục", "0, Không | 1, Có", "", "", "")]
    v = _VongGia(tmp_path, {"topic": "Đề tài", "bien_so": {
        "bo_bien": bien, "ma_tran": [("MT1", "Kết cục", "ket_cuc", "kc", "", "C1")]}})
    v._soan_phieu_thu_thap()
    ma = re.findall(r"(?m)^- ([A-Z]\d+)\. ", (tmp_path / "PHIEU_THU_THAP_SO_LIEU_S.md").read_text(encoding="utf-8"))
    assert ma == ["H1", "H2", "C1"]


def test_hieu_so_nguy_co_lay_tu_so_du_chu_so(tmp_path):
    import json

    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({"primary_outcome": {
        "risk_diff": 0.1835, "risk_diff_ci_95": [0.0536, 0.3134], "p_value": 0.01,
        "day_du": {"risk_diff": 20 / 109, "risk_diff_ci_95": [0.05361, 0.31336]}}}), encoding="utf-8", newline="\n")
    u = _VongGia(tmp_path, {})._uoc_luong("hieu_so_nguy_co", "G6")
    assert u["uoc"] == 20 / 109 and f"{u['uoc']:.3f}" == "0.183"


# ───────────────────────── số bài sàng lọc trong đề cương cộng khớp với bảng nguồn
def _tong_hop_g0(tmp_path, **kw):
    import json

    from test_sinh_de_cuong_dat_k17_20261121 import _nguon
    from test_sinh_de_cuong_nop_hoi_dong_20261116 import MA

    n = _nguon(tmp_path, "cohort")
    bai = lambda a, b, lq, **x: [{"pmid": str(30000000 + i), "lien_quan": lq, **x} for i in range(a, b)]  # noqa: E731
    khong_loc = "PubMed E-utilities (esearch), nhánh không lọc thiết kế của truy vấn G0: (a) AND (b), ngày 2026-11-19"
    th = {"cach_doc": "Sàng lọc theo tiêu đề", "tong_hop": "", "sang_loc": bai(0, 3, "truc_tiep"),
          "nguon_bo_sung": bai(3, 8, "gian_tiep", cach_tim=khong_loc), "sang_loc_khong_loc": bai(8, 15, "khong"), **kw}
    (n.out / f"G0_TONG_HOP_BANG_CHUNG_{MA}.json").write_text(
        json.dumps(th, ensure_ascii=False), encoding="utf-8", newline="\n")
    n = SDC.Nguon(n.out, MA)
    return "\n".join(SDC.cau_bang_chung_g0(n)), "\n".join(SDC.hang_tim_kiem(n)), bai


def test_so_bai_sang_loc_cong_khop_voi_bang_nguon(tmp_path):
    cau, bang, _ = _tong_hop_g0(tmp_path)
    assert "Trong 15 bài được sàng lọc (3 bài từ lần tìm chính, 12 bài từ lần tra bổ sung) theo tiêu đề" in cau
    assert "12 bài được sàng lọc thêm, 5 bài được giữ lại" in bang
    assert "3 bài liên quan trực tiếp và 5 bài chỉ liên quan gián tiếp" in cau


def test_khong_co_tra_bo_sung_thi_khong_tach_so(tmp_path):
    cau, bang, bai = _tong_hop_g0(tmp_path, nguon_bo_sung=[], sang_loc_khong_loc=[])
    assert "Trong 3 bài được sàng lọc theo tiêu đề" in cau and "lần tra bổ sung" not in cau + bang


def test_nguon_bo_sung_khac_khong_nhan_so_bai_loai_cua_nhanh_khong_loc(tmp_path):
    _, _, bai = _tong_hop_g0(tmp_path / "a")
    _, bang, _ = _tong_hop_g0(tmp_path / "b", nguon_bo_sung=bai(3, 8, "gian_tiep", cach_tim="Europe PMC: (a) AND (b)"))
    assert "5 bài được giữ lại" in bang and "sàng lọc thêm" not in bang


# ───────────────────────── tiến độ viết bằng mũi tên của đề tài thật không bị thay bằng dấu chấm
@pytest.mark.parametrize("chuoi", [
    "T0 = ngày Hội đồng đồng ý. Các bước: chọn địa điểm (03/2031) → tập huấn (đến 20/06/2031) → viết bài (09/2031)",
    "Chuẩn bị (03/2031) → lấy mẫu (06/2031) → báo cáo (09/2031)",
    "Mốc T0 = ngày khởi động: phê duyệt đạo đức (T0) → thu thập đợt chính n = 64 → khoá dữ liệu → phân tích"])
def test_tien_do_viet_bang_mui_ten_duoc_giu(chuoi):
    assert SDC._tien_do(chuoi) == [f"- Tiến độ: {SDC._cau(SDC.lam_sach(chuoi))}"]


@pytest.mark.parametrize("chuoi", [
    "Sàng lọc → ngẫu nhiên hoá → can thiệp 6 tháng → theo dõi 12 tháng", "T0 (ban đầu) → T1 (tuần 12) → phân tích ITT",
    "Chuẩn bị, thu thập rồi phân tích"])
def test_so_do_mot_nguoi_tham_gia_va_loi_khong_co_so_thi_de_trong(chuoi):
    assert SDC._tien_do(chuoi) == [f"- Tiến độ: {SDC.CHAM}"]


def test_tien_do_mui_ten_co_so_thang_van_len_bang():
    bang = SDC._tien_do("Chuẩn bị và đạo đức 3 tháng → thu thập 6 tháng → phân tích 2 tháng")
    assert [d.split("|")[1:4] for d in bang[2:]] == [
        [" Chuẩn bị và đạo đức ", " 3 tháng ", " 1–3 "], [" Thu thập ", " 6 tháng ", " 4–9 "],
        [" Phân tích ", " 2 tháng ", " 10–11 "]]


# ───────────────────────── Word của hồ sơ đạo đức không kèm chỉ dẫn mở cổng
def test_word_ho_so_dao_duc_khong_kem_phan_noi_bo(tmp_path):
    from docx import Document

    van = _goi("rct", {"data_collection_method": KHAO_SAT})
    assert "## CƠ CHẾ MỞ KHÓA G2" in van and "G2_STATUS" in van, "tệp .md vẫn giữ phần nội bộ cho bộ chấm"
    d = Document(G2.export_docx_g2(van, "S", tmp_path))
    chu = "\n".join([p.text for p in d.paragraphs] + [o.text for b in d.tables for h in b.rows for o in h.cells])
    assert not re.search(r"G2_STATUS|G2_QUALITY_REPORT|HMAC|approval ledger|CƠ CHẾ MỞ KHÓA", chu)
    assert "TÀI LIỆU 8" in chu and "WHO TRIAL REGISTRATION DATA SET" in chu


def test_van_ban_khong_co_phan_noi_bo_thi_giu_nguyen():
    import xuat_docx_chuan as XDC

    van = "# SAP\n\n## PHẦN 6 — TIÊU CHÍ QUA CỔNG G4 + CƠ CHẾ MỞ KHÓA\nNội dung.\n\n---\n"
    assert XDC.phan_trinh_nop(van) == van
    assert XDC.phan_trinh_nop("# A\nx\n\n---\n\n## CƠ CHẾ MỞ KHÓA G2\n\ny\n") == "# A\nx\n"
