# -*- coding: utf-8 -*-
"""Lỗi trình bày mà mọi cổng vẫn cho qua, thấy khi đọc bài bệnh–chứng giả lập như một phản biện (24/12/2026).

Bảng 1, câu kết quả chính và hình chia theo phơi nhiễm thay vì theo nhóm ca và nhóm chứng; bản nộp đổi khoảng tứ phân
vị thành số trích dẫn; phân tích độ nhạy khác phía với phân tích chính không được nhắc; bảng mô hình in «Giới | 0,926»
mà không nói giới nào so với giới nào; phần mềm chép câu kế hoạch thay vì phiên bản đã chạy. Dữ liệu tổng hợp, không
mạng."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")

import ban_nop_g7 as BN  # noqa: E402
import bao_cao_tong_hop as BC  # noqa: E402
import cap_trich_dan as CTD  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import kiem_ban_thao_tap_chi as KB  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402
import tai_chay_g6 as TC  # noqa: E402
import tieu_chi_chuan_de_cuong as TCDC  # noqa: E402

DE_TAI = "ZZ-BC"


def _ghi(p: Path, d: dict) -> None:
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


# ── bệnh–chứng: đặc điểm và phơi nhiễm theo nhóm ca và nhóm chứng (STROBE mục 14a, 15) ───────────────────────────────
def _benh_chung(n_ca: int = 60) -> "pd.DataFrame":
    """Hai chứng cho một ca; phơi nhiễm 30/60 ca và 24/120 chứng."""
    benh = np.r_[np.ones(n_ca, int), np.zeros(2 * n_ca, int)]
    pn = np.r_[np.repeat([1, 0], [30, n_ca - 30]), np.repeat([1, 0], [24, 2 * n_ca - 24])]
    rng = np.random.default_rng(3)
    return pd.DataFrame({"record_id": [f"R{i:03d}" for i in range(3 * n_ca)], "benh": benh, "thuoc": pn,
                         "tuoi": rng.integers(40, 80, 3 * n_ca), "gioi": rng.integers(0, 2, 3 * n_ca)})


def test_bang1_va_phoi_nhiem_theo_ca_chung():
    tb = RSA.theo_tinh_trang_benh(_benh_chung(), "benh", "thuoc", ["tuoi", "gioi", "benh", "thuoc"])
    assert tb["table1"]["n_per_group"] == {"ca bệnh": 60, "chứng": 120}
    assert [r["variable"] for r in tb["table1"]["rows"]] == ["thuoc", "tuoi", "gioi"]
    assert tb["phoi_nhiem"] == {"muc": "1", "nhom": {"ca bệnh": {"n": 60, "events": 30, "pct": 50.0},
                                                      "chứng": {"n": 120, "events": 24, "pct": 20.0}}}


def test_ghep_cap_ca_the_khong_kiem_dinh_va_phoi_nhiem_nhieu_muc_khong_dem():
    df = _benh_chung()
    tb = RSA.theo_tinh_trang_benh(df, "benh", "thuoc", ["tuoi"], ghep_ca_the=True)
    assert all(r["p"] is None and "ghép cặp" in r["test"] for r in tb["table1"]["rows"])
    df["thuoc"] = [i % 3 for i in range(len(df))]
    assert "phoi_nhiem" not in RSA.theo_tinh_trang_benh(df, "benh", "thuoc", ["tuoi"])
    df["benh"] = [i % 3 for i in range(len(df))]
    assert RSA.theo_tinh_trang_benh(df, "benh", "thuoc", ["tuoi"]) is None


def _chay_g6(tmp_path: Path, monkeypatch, thiet_ke: str) -> dict:
    """`run_stats_analysis.main` thật trên dữ liệu bệnh–chứng, cổng trước giả đã khoá."""
    pytest.importorskip("statsmodels")
    monkeypatch.setattr(RSA, "BASE", tmp_path)
    monkeypatch.setattr(RSA, "_load_checkpoint", lambda study, gate: {"g2_status": "LOCKED", "g5_status": "LOCKED"})
    monkeypatch.setattr(RSA, "_ledger_approved", lambda *a, **k: True)
    monkeypatch.setattr(RSA, "_g4_khoa_song", lambda study: (True, "giả lập: G4 khoá sống"))
    monkeypatch.setattr(RSA.GC, "g2_quality_contract_satisfied", lambda *a, **k: True)
    monkeypatch.setattr(RSA.GC, "resolve_design_code", lambda *a, **k: (thiet_ke, None))
    monkeypatch.setattr(RSA.G5Q, "evaluate_study", lambda *a, **k: {"status": RSA.G5Q.STATUS_LOCKED})
    d = tmp_path / "exports" / DE_TAI
    (d / "05_clean_locked").mkdir(parents=True)
    k = d / "05_clean_locked" / "k.csv"
    _benh_chung().to_csv(k, index=False)
    man = {"locked_dataset_path": "05_clean_locked/k.csv", "sha256": hashlib.sha256(k.read_bytes()).hexdigest(),
           "status": "LOCKED_FOR_ANALYSIS", "analysis_allowed": True}
    monkeypatch.setattr(RSA, "_require_locked_analysis_dataset", lambda study, _d: man)
    monkeypatch.setattr(sys, "argv", ["run_stats_analysis.py", "--data", str(k), "--study", DE_TAI, "--gate", "G6",
                                      "--outcome", "benh", "--group", "thuoc", "--covariates", "tuoi,gioi",
                                      "--outcome-type", "binary"])
    with contextlib.redirect_stdout(io.StringIO()):
        RSA.main()
    return json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))


def _ket_qua(tt: dict) -> dict:
    ket = G7.dung_ket_qua_tu_g6({"hop_le": True, "tom_tat": tt, "nguon": "G6_analysis_summary.json",
                                 "van_ban": json.dumps(tt, ensure_ascii=False)})
    assert ket["da_dung"], ket.get("ly_do")
    return ket


def test_luot_g6_that_ghi_khoi_theo_benh_va_ban_thao_dung_khoi_do(tmp_path, monkeypatch):
    tt = _chay_g6(tmp_path, monkeypatch, "case_control")
    assert tt["primary_outcome"]["phoi_nhiem_theo_benh"] == tt["theo_benh"]["phoi_nhiem"]
    ket = _ket_qua(tt)
    s2, s3 = "\n".join(ket["s2"]), "\n".join(ket["s3"])
    assert "ca bệnh (N=60) |" in s2 and "chứng (N=120) |" in s2 and ket["bang1_theo_benh"] is True
    assert "Nhóm ca bệnh: 30/60 (50,0%) có phơi nhiễm; nhóm chứng: 24/120 (20,0%) có phơi nhiễm" in s3
    assert "STROBE mục 14a và 15" in G7.chu_giai_bang1_g6([], ["thuoc"], theo_benh=True)


def test_thiet_ke_khac_giu_bang_theo_phoi_nhiem(tmp_path, monkeypatch):
    tt = _chay_g6(tmp_path, monkeypatch, "cohort")
    assert "theo_benh" not in tt and "phoi_nhiem_theo_benh" not in tt["primary_outcome"]
    ket = _ket_qua(tt)
    assert ket["bang1_theo_benh"] is False and "ca bệnh" not in "\n".join([*ket["s2"], *ket["s3"]])


@pytest.mark.parametrize("thiet_ke, cot, nhom", [("case_control", "thuoc", "benh"), ("cohort", "benh", "thuoc")])
def test_hinh_cot_cua_benh_chung_la_ty_le_phoi_nhiem(tmp_path, monkeypatch, thiet_ke, cot, nhom):
    import bieu_do_mo_ta as MT
    import hinh_g6 as H

    goi = []
    monkeypatch.setattr(MT, "ve_cot_ktc", lambda dong, bien, dich, **k: goi.append((bien, k)))
    df = _benh_chung().astype({"benh": float, "thuoc": float})
    pt = {"id": "P", "vai": "chinh", "tham_so": {"outcome": "benh", "group": "thuoc", "outcome_type": "binary",
                                                 "group_type": "binary"}}
    H.hinh_cua_phan_tich(DE_TAI, pt, tmp_path, lambda _s, can, _l: df, thiet_ke=thiet_ke)
    assert [(b, k["cot_nhom"]) for b, k in goi] == [(cot, nhom)]


# ── «[a–b]» sau một số là khoảng giá trị, không phải số trích dẫn ────────────────────────────────────────────────────
@pytest.mark.parametrize("truoc, trong, khoang", [
    ("| LDL (mmol/L) | 6,90 ", "6,50–7,10", True), ("| Tuổi | 62 ", "51–72", True),
    ("tuổi trung vị là 62 ", "51–72", True),
    ("tỷ lệ là 24,9% ", "20,1–30,2", True), ("OR ", "1,08–2,54", True),
    ("bệnh thận mạn giai đoạn 3 ", "1–5", False), ("| Bệnh thận mạn giai đoạn 3 ", "1–5", False),
    ("năm 2014 ", "2–4", False), ("cao gấp 4,3 lần ", "12", False), ("các thử nghiệm trước ", "3–6", False)])
def test_phan_biet_khoang_gia_tri_voi_so_trich_dan(truoc, trong, khoang):
    assert CTD.la_khoang_so(truoc, trong) is khoang


VAN = ("## KẾT QUẢ\n\n| Biến | Ca | Chứng |\n|---|---|---|\n| Số ngày | 6 [5–7] | 3,50 [2,25–6,75] |\n\n"
       "Kết quả này phù hợp các nghiên cứu trước [3–4], kể cả ở bệnh thận giai đoạn 3 [1].\n\n"
       "## TÀI LIỆU THAM KHẢO\n\n" + "\n".join(f"[{i}] Tài liệu số {i}." for i in range(1, 8)) + "\n")


def test_ban_nop_khong_doi_khoang_tu_phan_vi_thanh_trich_dan():
    van, khong_dan = BN._danh_so_lai(VAN)
    assert "| Số ngày | 6 [5–7] | 3,50 [2,25–6,75] |" in van
    assert "nghiên cứu trước [1][2], kể cả ở bệnh thận giai đoạn 3 [3]" in van
    assert "[1] Tài liệu số 3." in van and len(khong_dan) == 4


def test_khoang_so_trung_so_tai_lieu_dang_dan_van_giu_nguyen():
    """Khoảng 1–3 trùng đúng ba số tài liệu bài có dẫn: chỉ ngữ cảnh ô bảng cho biết đó là khoảng tứ phân vị."""
    van, _ = BN._danh_so_lai("## III. KẾT QUẢ\n\n| Biến | Trung vị [TPV] |\n|---|---|\n| Số ngày | 2 [1–3] |\n\n"
                             "## IV. BÀN LUẬN\n\nPhù hợp nghiên cứu trước [3], [2] và [1].\n\n"
                             "## TÀI LIỆU THAM KHẢO\n\n[1] Tài liệu A.\n[2] Tài liệu B.\n[3] Tài liệu C.\n")
    assert "| Số ngày | 2 [1–3] |" in van and "nghiên cứu trước [1], [2] và [3]" in van


def test_cac_bo_doc_trich_dan_khac_cung_bo_qua_khoang_gia_tri():
    van, _ = BC.doi_so_trich_dan("| Số ngày | 6 [5–7] | thấy ở [5] |", {"5": 1, "6": 2, "7": 3})
    assert van == "| Số ngày | 6 [5–7] | thấy ở [1] |"
    assert CTD.tach_cau_khang_dinh("| Số ngày | 6 [5–7] | 3 [2–6] |") == []
    assert "20,1" in " ".join(CTD.so_lieu("tỷ lệ là 24,9% [20,1–30,2]")).replace(".", ",")
    gop = [m[0] for m in CTD.tim_dau_trich(KB._TRICH_GOP_RE, "| 6 [5–7] | theo [2–4] |")]
    assert gop and all("5–7" not in x for x in gop)


# ── phân tích độ nhạy khác phía với phân tích chính phải được nói ra ─────────────────────────────────────────────────
def _pt(ma: str, vai: str, mo_ta: str, uoc: float, lo: float, hi: float) -> dict:
    return {"id": ma, "vai": vai, "mo_ta": mo_ta, "trang_thai": "DA_CHAY",
            "uoc_luong": {"n_total": 300,
                          "da_bien": {"variable": "thuoc", "OR_adj": uoc, "CI_95": [lo, hi], "p": 0.03}}}


CHINH = _pt("P1", "chinh", "Chính", 1.655, 1.078, 2.541)
KHAC = _pt("DN_ngay", "do_nhay", "Định nghĩa thay thế: số ngày dùng thuốc", 1.106, 0.934, 1.308)
CUNG = _pt("DN_cc", "do_nhay", "Ca đầy đủ", 1.7, 1.1, 2.6)
DAC_TA = [{"id": x["id"], "vai": x["vai"], "tham_so": {"outcome": "benh", "group": "thuoc"}}
          for x in (CHINH, KHAC, CUNG)]


def _dt(tmp_path: Path, monkeypatch, *pt: dict, loai: str = "") -> Path:
    _ghi(tmp_path / G7.TEP_SAP_KET_QUA_G6, {"phan_tich": list(pt)})
    monkeypatch.setattr(G7, "_phan_tich_dac_ta_g7", lambda d: DAC_TA)
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda d, s: {"loai_gia_thuyet": loai})
    return tmp_path


def test_doi_chieu_do_nhay_dem_dung_phan_tich_khac_phia():
    dc = SPN.doi_chieu_do_nhay(DAC_TA, [CHINH, KHAC, CUNG])
    assert dc["tong"] == 2 and [x["id"] for x in dc["khac"]] == ["DN_ngay"]
    assert SPN.doi_chieu_do_nhay(DAC_TA, [CHINH, {**KHAC, "vai": "phu"}]) == {"tong": 0, "khac": []}


def test_do_nhay_trung_phan_tich_chinh_khong_tinh_vao_so_cung_phia():
    """Phân tích chính đã dùng ca đầy đủ ⇒ độ nhạy «ca đầy đủ» là cùng một phép tính, không nói gì về độ vững."""
    trung = {**CHINH, "id": CUNG["id"], "vai": "do_nhay"}
    assert SPN.doi_chieu_do_nhay(DAC_TA, [CHINH, trung]) == {"tong": 0, "khac": []}


def test_ket_qua_va_han_che_noi_ro_do_nhay_khac_phia(tmp_path, monkeypatch):
    d = _dt(tmp_path, monkeypatch, CHINH, KHAC, CUNG)
    cau = "".join(G7.cau_doi_chieu_do_nhay_g7(d, DE_TAI, {}))
    assert cau.startswith("Đối chiếu với phân tích chính: 1/2 phân tích độ nhạy có khoảng tin cậy chứa giá trị")
    assert "OR = 1,655 (95% CI 1,078–2,541)" in cau and "số ngày dùng thuốc, OR = 1,106 (95% CI 0,934–1,308)" in cau
    assert "Kết quả chính chưa vững: 1/2" in "".join(G7.han_che_do_nhay_g7(d, DE_TAI))
    assert G7.han_che_do_nhay_g7(d, DE_TAI, "Phân tích độ nhạy theo số ngày cho kết quả yếu hơn.") == []


def test_do_nhay_cung_phia_hoac_gia_thuyet_co_bien(tmp_path, monkeypatch):
    d = _dt(tmp_path, monkeypatch, CHINH, CUNG)
    assert "cùng phía với phân tích chính" in "".join(G7.cau_doi_chieu_do_nhay_g7(d, DE_TAI, {}))
    assert G7.han_che_do_nhay_g7(d, DE_TAI) == []
    d = _dt(tmp_path, monkeypatch, CHINH, KHAC, loai="non_inferiority")
    assert G7.cau_doi_chieu_do_nhay_g7(d, DE_TAI, {}) == []


def test_ban_nop_giu_cau_doi_chieu_o_phan_chinh():
    cau = G7.DAU_DOI_CHIEU_DO_NHAY + "1/2 phân tích độ nhạy có khoảng tin cậy chứa giá trị không có liên quan.  "
    chinh, phu = BN._rut_ket_qua(["**Kết cục chính:**  ", "OR.  ", "**Phân tích độ nhạy:**  ", cau, "Chi tiết dài.  "],
                                 ["| Phân tích | OR |", "|---|---|"])
    assert cau in chinh and cau not in phu and "Chi tiết dài.  " in phu


def test_cau_doi_chieu_khong_roi_khi_khoi_dung_truoc_la_tac_hai_theo_cum():
    """25/12/2026 (đọc bài thử nghiệm theo cụm): phân nhóm đứng trước, độ nhạy đứng sau khối tác hại, nên câu trái chiều
    rơi vào cuối khối tác hại; bộ gọn khối ấy chỉ giữ dòng của mình ⇒ bài nộp mất hẳn câu «1/3 phân tích độ nhạy…»."""
    cau = G7.DAU_DOI_CHIEU_DO_NHAY + "1/3 phân tích độ nhạy có khoảng tin cậy chứa giá trị không có liên quan.  "
    dong = ["**§3 Kết cục chính — Bảng 2:**  ", "RD = 0,130.  ", "**§3b Phân nhóm tiền định (SAP):**  ",
            "Chi tiết nhóm.  ", "**§4b Tác hại theo nhóm — biến cố bất lợi (CONSORT 2025 mục 27):**  ",
            "**`TH_bcbl`** (SAP §15) — Tác hại: người có biến cố bất lợi, theo nhóm  ",
            "Nhóm chứng: 7/160 (4,4%); nhóm can thiệp: 14/160 (8,8%)  ",
            "Hiệu chỉnh cụm (nhóm can thiệp − nhóm chứng): RD = 0,0438 (KTC 95% -0,0131 đến 0,1006), p = 0,1280  ",
            "**§5 Phân tích nhạy cảm:**  ", cau, "**`DN_tho`** (SAP §9) — So sánh thô  ", "Chi tiết độ nhạy.  "]
    chinh, phu = BN._rut_ket_qua(dong, ["| Phân tích | RD |", "|---|---|"])
    gon = BN._gon_so_sanh_tho(chinh, True)
    assert gon.count(cau) == 1 and cau not in phu and "Chi tiết độ nhạy.  " in phu
    vi_tri = [next(i for i, d in enumerate(gon) if d.startswith(x)) for x in ("| Phân tích", cau, "**§4b Tác hại")]
    assert vi_tri == sorted(vi_tri)


def test_sap_khong_neu_phep_so_sanh_thi_phuong_phap_noi_khong_kiem_dinh():
    hd = {"noi_dung": {"muc": {"7": {"tieu_de": "PHÂN TÍCH NHÓM NHỎ", "dong": ["- **Nhóm nhỏ tiền định:** Giới"]}}}}
    assert "không kiểm định tương tác" in SPN.cau_phuong_phap(hd, co_hieu_qua=False)


# ── bảng và câu văn đọc được mà không cần từ điển ────────────────────────────────────────────────────────────────────
NHAN = {"gioi": {"nhan": "Giới", "ma": {"0": "Nữ", "1": "Nam"}}, "tuoi": {"nhan": "Tuổi", "ma": {}},
        "bac": {"nhan": "Bậc", "ma": {"1": "Thấp", "3": "Cao"}}}


def test_bang_mo_hinh_noi_muc_nao_so_voi_muc_nao():
    bang = ["| Biến | OR hiệu chỉnh | 95% CI | p |", "|---|---|---|---|", "| `gioi` | 0,926 | 0,63–1,37 | 0,70 |",
            "| `bac` | 1,2 | 0,9–1,5 | 0,2 |", "| `tuoi` | 1,01 | 0,99–1,03 | 0,3 |"]
    ra = G7.gan_ten_bien(bang, NHAN)
    assert ra[2] == "| Giới: Nam so với Nữ | 0,926 | 0,63–1,37 | 0,70 |"
    assert ra[3].startswith("| Bậc |") and ra[4].startswith("| Tuổi |")  # mã cách nhau, biến liên tục: không ghi
    khac = G7.gan_ten_bien(["| Biến | Nhóm A | Nhóm B |", "|---|---|---|", "| `gioi` | 10 | 12 |"], NHAN)
    assert khac[2] == "| Giới | 10 | 12 |"


def _po(p: float, ci: list, test: str = "Chi-square") -> dict:
    return {"outcome_type": "binary", "groups": ["0", "1"], "group_0": {"n": 100, "events": 20, "pct": 20.0},
            "group_1": {"n": 100, "events": 30, "pct": 30.0}, "or_crude": 1.71, "ci_95": ci, "p_value": p, "test": test}


def test_ten_phep_kiem_day_du_va_giai_thich_khi_ktc_va_p_khac_phia():
    van = "\n".join(G7._khoi_ket_cuc_chinh_g6(_po(0.061, [1.01, 2.9])))
    assert "(kiểm định χ² có hiệu chỉnh liên tục Yates)" in van and "tính theo hai cách khác nhau" in van
    assert "hai cách khác nhau" not in "\n".join(G7._khoi_ket_cuc_chinh_g6(_po(0.04, [1.01, 2.9])))
    assert "(phép kiểm chính xác Fisher)" in "\n".join(G7._khoi_ket_cuc_chinh_g6(_po(0.3, [0.8, 2.9], "Fisher exact")))


def test_cau_co_mau_la_cau_van():
    f = "Two-proportion (case-control, OR=1,84 → tỷ lệ phơi nhiễm ca≈0,25 vs chứng=0,15). [CẦN — xác nhận p0]"
    assert G7._cong_thuc_g3_sach(f) == ("công thức so sánh hai tỷ lệ (OR = 1,84; tỷ lệ phơi nhiễm khoảng 0,25 ở nhóm "
                                        "ca và 0,15 ở nhóm chứng).")
    assert G7.chi_tiet_co_mau_g7(120, "5%", "α = 0,05", 0.8).endswith("lực mẫu (power) 80%")


@pytest.mark.parametrize("nhan, so, nguon, cong_thuc, dung", [
    # công thức đã nêu 1,46 ⇒ không nêu lại 1,4583; tên bài trong ngoặc đã có ở danh mục tham khảo
    ("RR", 1.4583, "PMID: 35342691 (TEXT4BP)", "so sánh hai tỷ lệ (RR = 1,46; tỷ lệ biến cố khoảng 0,70)",
     "với giá trị RR lấy theo PMID: 35342691"),
    ("HR", 1.33, "PMID: 26462494 (Zhou 2016, Osteoporos Int)", "Schoenfeld log-rank: d = 387 biến cố",
     "với HR = 1,33 (theo PMID: 26462494)"),
    ("OR", 1.84, "PMID: 23137151", "so sánh hai tỷ lệ (OR = 2,10)", "với OR = 1,84 (theo PMID: 23137151)"),
    ("HR", 1.33, "PMID: 26462494", "phát hiện SHR = 1,33", "với HR = 1,33 (theo PMID: 26462494)"),
    ("HR", 1.33, "PMID: 26462494", "lực mẫu 80,0% phát hiện HR 1,33 với tỷ lệ biến cố 0,08",
     "với giá trị HR lấy theo PMID: 26462494"),
    ("HR", 1.33, "PMID: 26462494", "phát hiện SHR 1,33", "với HR = 1,33 (theo PMID: 26462494)"),
    # giả định không có mã nguồn: giữ nguyên lý do
    ("tỷ lệ ước tính", 0.5, "Giả định p = 0,5 khi chưa có ước tính", "tỷ lệ ước tính = 0,50",
     "với tỷ lệ ước tính = 0,5 (giả định p = 0,5 khi chưa có ước tính)"),
    ("hệ số đường dẫn |β|", "0,20", "PMID: 28821002", "căn bậc hai nghịch đảo",
     "với hệ số đường dẫn |β| = 0,20 (theo PMID: 28821002)"),
    # bộ tính ghép cặp gọi đủ tên «OR có điều kiện (…)»; số khác nhau thì vẫn phải nêu
    ("OR", 4.3, "PMID: 17099194", "OR có điều kiện (cặp lệch p10/p01)=4,30, p0=0,15",
     "với giá trị OR lấy theo PMID: 17099194"),
    ("OR", 4.3, "PMID: 17099194", "OR có điều kiện (cặp lệch p10/p01)=3,40, p0=0,15",
     "với OR = 4,3 (theo PMID: 17099194)"),
    # bài không kém hơn: lời công thức đã nêu tỷ lệ kỳ vọng của nhóm can thiệp
    (G7.NHAN_KY_VONG_CAN_THIEP, 0.6, "PMID: 35342691", "tỷ lệ kỳ vọng 0,60 ở nhóm can thiệp và 0,60 ở nhóm chứng",
     "với tỷ lệ kỳ vọng ở nhóm can thiệp lấy theo PMID: 35342691"),
    (G7.NHAN_KY_VONG_CAN_THIEP, 0.6, "PMID: 35342691", "tỷ lệ kỳ vọng 0,55 ở nhóm can thiệp và 0,60 ở nhóm chứng",
     "với tỷ lệ kỳ vọng ở nhóm can thiệp = 0,6 (theo PMID: 35342691)"),
])
def test_hieu_qua_co_mau_khong_neu_hai_cach_lam_tron(nhan, so, nguon, cong_thuc, dung):
    assert G7.hieu_qua_co_mau_g7(nhan, so, nguon, cong_thuc) == dung


@pytest.mark.parametrize("cong_thuc, giua", [
    ("so sánh hai tỷ lệ (RR = 1,46). Đã áp hiệu chỉnh liên tục Fleiss (cỡ mẫu nhỏ)", ". Cỡ mẫu chốt: N = 218"),
    ("Austin 2021: 5653 người. N phân tích được 5653. Công thức của mã thiết kế chuỗi x — chỉ để đối chiếu.",
     ". Cỡ mẫu chốt: N = 218"),
    ("n×DE = 235 (~30 cụm). Làm tròn 235 lên 236 cho chia đều 2 nhóm.", ". Cỡ mẫu chốt: N = 218"),
    # dấu chấm trong tên bài báo không phải hết câu của công thức
    ("Dupont WD. Power calculations for matched case-control studies. Biometrics 1988;44:1157–68 (OR = 2,1)",
     ", N = 218"),
    ("công thức log-rank", ", N = 218"),
])
def test_cong_thuc_da_het_cau_thi_n_mo_cau_moi(cong_thuc, giua):
    cau = G7.cau_co_mau_g7(cong_thuc, "N = 218 người tham gia, α = 0,05", "với RR = 1,46 (theo PMID: 35342691)")
    assert cau.startswith("Cỡ mẫu được tính theo ") and cau.endswith("(theo PMID: 35342691).  ")
    assert cong_thuc.rstrip(".") + giua in cau and cau.count("N = 218") == 1


def test_doan_co_mau_neu_n_mot_lan_kem_don_vi():
    """Đoạn này từng viết «N = 298 (bao gồm…) … Cần 298 người bệnh»: một con số hai lần, lần đầu không có đơn vị."""
    from tests.test_g7_ordinal_hint_20260901 import _kwargs

    m = G7.generate_manuscript(**_kwargs(
        effect_type="OR", effect_val=1.84, nguon_effect="PMID: 23137151 (Castellsague 2012, Drug Saf)",
        formula_used="so sánh hai tỷ lệ (OR = 1,84; tỷ lệ phơi nhiễm 0,25 và 0,15)", don_vi_co_mau="người bệnh"))
    doan = m.split("**§5 Cỡ mẫu:**")[1].split("**§6")[0]
    # 30/12/2026: đồ gá là thiết kế cắt ngang, không theo dõi ai nên không có «thất lạc»
    assert "N = 1000 người bệnh (đã cộng 15% bù phiếu không dùng được)" in doan and doan.count("1000") == 1
    assert "với giá trị OR lấy theo PMID: 23137151." in doan and "Castellsague" not in doan
    # điểm thời gian: đơn vị đã nằm trong lời khai «không bù bỏ cuộc», không thêm lần nữa
    its = G7.chi_tiet_co_mau_g7(48, None, "α = 0,05", 0.8, True, don_vi="điểm thời gian")
    assert its.count("điểm thời gian") == 1


def test_ten_bien_co_loi_giai_nghia_mang_ngoac_rieng():
    ra = BN._doi_khoi_ten_may("Hiệu chỉnh cho gioi (Giới (biến ghép theo tần suất)) và tuoi (Tuổi).", NHAN, {})
    assert ra == "Hiệu chỉnh cho giới (biến ghép theo tần suất) và tuổi."


# ── phần mềm: phiên bản thực chạy ────────────────────────────────────────────────────────────────────────────────────
def test_chi_muc_g6_ghi_phien_ban_va_tai_chay_khong_so_phien_ban():
    pm = CS6.phan_mem_da_dung()
    assert pm["python"] == ".".join(map(str, sys.version_info[:3])) and pm["goi"]["numpy"] == np.__version__
    assert TC._bo_qua("phan_mem")


def test_ban_thao_neu_phan_mem_thuc_chay(tmp_path):
    assert G7.phan_mem_da_chay_g7(tmp_path) == ""
    _ghi(tmp_path / G7.TEP_SAP_KET_QUA_G6, {"phan_mem": {"python": "3.12.1", "goi": {"statsmodels": "0.14.6",
                                                                                      "lifelines": "0.30.0"}}})
    assert G7.phan_mem_da_chay_g7(tmp_path) == "Python 3.12.1 (statsmodels 0.14.6)"
    _ghi(tmp_path / "G6_kiem_cheo.json", {"phan_mem": {"r": {"trang_thai": "KHOP"}, "spss": {"trang_thai": "LECH"}}})
    _ghi(tmp_path / "G6_r_ket_qua.json", {"r_phien_ban": "R version 4.6.2 (2026-10-29)"})
    _ghi(tmp_path / "G6_spss_ket_qua.json", {"spss_phien_ban": "31.0"})
    _ghi(tmp_path / "G6_analysis_summary.json", {"kaplan_meier": {}})
    cau = G7.phan_mem_da_chay_g7(tmp_path)
    assert "lifelines 0.30.0" in cau and "SPSS" not in cau
    assert "tính lại độc lập bằng R 4.6.2 và cho kết quả khớp" in cau


@pytest.mark.parametrize("loai,dac_thu,muc,cho", [
    ("di_truyen", {}, TCDC._STREGA["12a"], "thiết lập tối đa 100 vòng lặp và dừng khi mọi hệ số đổi dưới 10⁻¹²"),
    ("mr", {"trung_vi": {"so_lan_bootstrap": 2000, "hat_giong": 7}}, TCDC._STROBE_MR["9a"],
     "2000 lần bootstrap tham số, hạt giống ngẫu nhiên 7")])
def test_phan_mem_kem_thiet_lap_khi_chuan_doi(tmp_path, loai, dac_thu, muc, cho):
    """Bài liên quan di truyền và ngẫu nhiên Mendel phải nêu cả thiết lập, không chỉ phiên bản (24/12/2026: thiếu mục
    STREGA 12a khi câu phần mềm lấy phiên bản thực chạy thay câu kế hoạch của SAP)."""
    _ghi(tmp_path / G7.TEP_SAP_KET_QUA_G6, {"phan_mem": {"python": "3.12.1", "goi": {"numpy": "2.4.6"}}})
    _ghi(tmp_path / "G6_analysis_summary.json", {"loai_dac_thu": loai, "dac_thu": dac_thu})
    cau = G7.phan_mem_da_chay_g7(tmp_path)
    assert cau.startswith("Python 3.12.1 (numpy 2.4.6); ") and cho in cau
    assert [y.ten for y in muc[3] if not re.search(y.mau, "Phần mềm: " + cau)] == []  # đủ yếu tố của mục chuẩn báo cáo


def test_phuong_phap_uu_tien_phien_ban_thuc_chay():
    def cau(sap: dict, tk: str = "cohort") -> str:
        k = G7.khung_theo_thiet_ke_g7(tk, [], sap_tom_tat=sap)
        return "\n".join(k["muc_phan_tich"]("kế hoạch", "", "", "0,05"))

    sap = {"phan_mem": "R ≥ 4.3 khi SAP có", "phan_mem_da_chay": "Python 3.12.1"}
    assert "Phần mềm: Python 3.12.1." in cau(sap) and "R ≥ 4.3" not in cau(sap)
    assert "R ≥ 4.3 khi SAP có" in cau(sap, "qualitative")  # định tính: công cụ mã hoá do SAP nêu
