# -*- coding: utf-8 -*-
"""So sánh ước lượng giữa các phân nhóm theo SAP §7 (23/12/2026).

Vì sao: đọc sản phẩm của ba đề tài giả lập như một phản biện thì thấy SAP hứa «kiểm định tương tác» cho mọi thiết kế,
G6 chỉ chạy riêng từng phân nhóm, bản thảo đặt hai ước lượng nam/nữ cạnh nhau mà không so sánh, và mọi cổng vẫn xanh.
Dữ liệu tổng hợp, không mạng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bien_the_thiet_ke as BT  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import run_g4_auto as R4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402

SHA = "a" * 64


# ─────────────────────────────── đồ gá ───────────────────────────────
def _hd(cau: str = SPN.CAU_SO_SANH, nhom: str = "Giới (nam/nữ) — ghi trước khi xem dữ liệu") -> dict:
    return {"noi_dung": {"muc": {"7": {"tieu_de": "PHÂN TÍCH NHÓM NHỎ", "dong": [
        f"- **Nhóm nhỏ tiền định:** {nhom}", f"- **Kiểm định tương tác:** {cau}",
        "- **Cảnh báo:** Phân tích nhóm nhỏ chỉ diễn giải thăm dò"]}}}}


def _dac_ta(*nhom: tuple, chinh: dict | None = None) -> list:
    """Đặc tả: một phân tích chính Poisson và các phân nhóm (mã, điều kiện lọc, tên[, ghi đè tham số])."""
    ts = {"outcome": "y", "group": "nhom", "covariates": ["tuoi", "gioi"], **(chinh or {})}
    return [{"id": "CHINH", "vai": "chinh", "mo_ta": "Chính", "tham_so": ts},
            *({"id": n[0], "vai": "nhom_con", "mo_ta": f"Nhóm nhỏ tiền định: {n[2]}",
               "tham_so": {**ts, "loc": n[1], "covariates": ["tuoi"], **(n[3] if len(n) > 3 else {})}} for n in nhom)]


GIOI = (("NC_nam", "gioi == 1", "nam"), ("NC_nu", "gioi == 2", "nữ"))


def _pr(ma: str, pr: float, lo: float, hi: float, n: int = 100, vai: str = "nhom_con", **u) -> dict:
    return {"id": ma, "vai": vai, "trang_thai": "DA_CHAY",
            "uoc_luong": {"n_total": n, "poisson_pr": {"PR_adj": pr, "CI_95": [lo, hi], "p": 0.04}, **u}}


KET = [_pr("CHINH", 0.8, 0.6, 1.0, 200, "chinh"), _pr("NC_nam", 0.88, 0.71, 1.08), _pr("NC_nu", 0.67, 0.46, 0.98)]


def _khoi(ds=None, ket=None, cach=SPN.CACH_SO_SANH) -> dict:
    return SPN.khoi(cach, _dac_ta(*GIOI) if ds is None else ds, KET if ket is None else ket)


# ─────────────────────────────── phép tính ───────────────────────────────
def test_p_chi2_khop_scipy():
    st = pytest.importorskip("scipy.stats")
    for df in range(1, 9):
        for q in (0.0, 0.05, 1.3, 3.84, 9.0, 40.0):
            assert SPN.p_chi2(q, df) == pytest.approx(st.chi2.sf(q, df), rel=1e-9, abs=1e-14)


def test_hai_phan_nhom_khop_phep_tinh_tay_tren_thang_log():
    s = SPN.so_sanh("PR", [{"uoc_luong": 0.88, "ci_95": [0.71, 1.08]}, {"uoc_luong": 0.67, "ci_95": [0.46, 0.98]}])
    se = [(math.log(b) - math.log(a)) / (2 * 1.959964) for a, b in ((0.71, 1.08), (0.46, 0.98))]
    d, sd = math.log(0.67) - math.log(0.88), math.hypot(*se)
    assert s["uoc_luong"] == pytest.approx(math.exp(d), abs=1e-5) and s["kieu"] == "ty_so" and s["df"] == 1
    assert s["ci_95"] == pytest.approx([math.exp(d - 1.959964 * sd), math.exp(d + 1.959964 * sd)], abs=1e-5)
    assert s["p"] == pytest.approx(math.erfc(abs(d / sd) / math.sqrt(2)), abs=1e-5)


def test_thang_cong_bao_hieu_va_ba_phan_nhom_bao_cochran_q():
    hai = SPN.so_sanh("β", [{"uoc_luong": -2.0, "ci_95": [-4, 0]}, {"uoc_luong": -5.0, "ci_95": [-7, -3]}])
    assert hai["kieu"] == "hieu" and hai["uoc_luong"] == -3.0 and hai["ci_95"][0] < hai["uoc_luong"] < hai["ci_95"][1]
    ba = SPN.so_sanh("RR", [{"uoc_luong": u, "ci_95": [u / 1.2, u * 1.2]} for u in (1.0, 1.1, 2.0)])
    assert ba["df"] == 2 and "kieu" not in ba and ba["p"] < 0.001


def test_ktc_khong_dung_duoc_thi_khong_tinh():
    for ci in ([0.0, 1.0], [1.2, 1.2], [0.5, math.inf]):
        assert "ly_do" in SPN.so_sanh("OR", [{"ten": "a", "uoc_luong": 1.0, "ci_95": ci},
                                             {"ten": "b", "uoc_luong": 1.0, "ci_95": [0.5, 2.0]}])


# ─────────────────────────────── ghép phân nhóm từ đặc tả ───────────────────────────────
@pytest.mark.parametrize("nhom, so_ho", [
    (GIOI, 1),
    ((("a", "tuoi < 60", "dưới 60"), ("b", "tuoi >= 60 and tuoi < 75", "60–74"), ("c", "tuoi >= 75", "từ 75")), 1),
    ((*GIOI, ("a", "tuoi < 60", "dưới 60"), ("b", "tuoi >= 60", "từ 60")), 2),
])
def test_ghep_phan_nhom_theo_bien(nhom, so_ho):
    ho, le = SPN.nhom_dac_ta(_dac_ta(*nhom))
    assert len(ho) == so_ho and le == [], (ho, le)


@pytest.mark.parametrize("nhom, chu", [
    ((("a", "tuoi <= 60", "tới 60"), ("b", "tuoi >= 60", "từ 60")), "không loại trừ nhau"),
    ((("a", "gioi == 1", "nam"),), "chỉ có một phân nhóm"),
    ((("a", "gioi == 1 or tuoi > 60", "x"),), "đúng một biến"),
    ((("a", "gioi == 1 and tuoi > 60", "x"),), "đúng một biến"),
])
def test_phan_nhom_khong_so_duoc_co_ly_do(nhom, chu):
    ho, le = SPN.nhom_dac_ta(_dac_ta(*nhom))
    assert ho == [] and all(x["do"] == "dac_ta" for x in le) and chu in le[0]["ly_do"]


def test_phan_nhom_mo_ta_ty_le_khong_bi_coi_la_so_sanh():
    ds = [{"id": "MT", "vai": "chinh", "tham_so": {"ty_le": ["y"]}},
          {"id": "a", "vai": "nhom_con", "tham_so": {"ty_le": ["y"], "loc": "gioi == 1"}},
          {"id": "b", "vai": "nhom_con", "tham_so": {"ty_le": ["y"], "loc": "gioi == 2"}}]
    assert SPN.khoi(SPN.CACH_SO_SANH, ds, [])["trang_thai"] == "KHONG_CO_PHAN_NHOM"
    loi, canh = SPN.kiem_dac_ta(ds, _hd())
    assert loi == [] and "Không áp dụng" in canh[0]


# ─────────────────────────────── khối chỉ mục ───────────────────────────────
def test_khoi_so_sanh_dung_uoc_luong_cua_chi_muc():
    k = _khoi()
    s = k["so_sanh"][0]
    assert k["trang_thai"] == "DA_SO_SANH" and [m["ten"] for m in s["muc"]] == ["nam", "nữ"]
    assert s["bien"] == "gioi" and s["thuoc_do"] == "PR" and s["uoc_luong"] == pytest.approx(0.761, abs=1e-3)
    assert s["p"] == pytest.approx(0.217, abs=1e-3)


def test_khong_tinh_p_khi_sap_khong_dinh_truoc_phep_so_sanh():
    for cach, tt in ((SPN.CACH_KHONG, "SAP_KHONG_KIEM_DINH"), (SPN.CACH_SO_HANG, "SAP_HUA_SO_HANG_TUONG_TAC"),
                     (None, "CHUA_DOC_DUOC_SAP")):
        k = _khoi(cach=cach)
        assert k["trang_thai"] == tt and k["so_sanh"] == []


def test_so_mo_hinh_cua_sap_khong_lay_ca_day_du():
    """SAP lấy gán đa trị làm chính ⇒ so hai ước lượng gán đa trị, không so ca đầy đủ hay ước lượng thô."""
    ket = copy.deepcopy(KET)
    for x, tho in zip(ket[1:], (0.5, 0.9)):
        x["uoc_luong"]["poisson_pr"] |= {"gan_da_tri": True,
                                          "ca_day_du": {"PR_adj": tho, "CI_95": [0.1, 5.0], "p": 0.5}}
        x["uoc_luong"]["or_tho"] = {"uoc_luong": 3.0, "ci_95": [1.0, 9.0], "p": 0.05}
    s = _khoi(ket=ket)["so_sanh"]
    assert len(s) == 1 and [m["uoc_luong"] for m in s[0]["muc"]] == [0.88, 0.67] and s[0]["mo_hinh"] == "Hiệu chỉnh"


def test_phan_nhom_thieu_ket_qua_hoac_chung_nguoi():
    loi = copy.deepcopy(KET)
    loi[2]["trang_thai"] = "LOI"
    assert _khoi(ket=loi)["khong_so"][0]["do"] == "he"
    loi[2]["trang_thai"] = "KHONG_CHAY_THEO_SAP"
    assert _khoi(ket=loi)["khong_so"][0]["do"] == "du_lieu"
    chung = [*KET[:2], _pr("NC_nu", 0.67, 0.46, 0.98, 150)]  # 100 + 150 > 200 người của phân tích chính
    k = _khoi(ket=chung)
    assert k["so_sanh"] == [] and "chung người" in k["khong_so"][0]["ly_do"]


# ─────────────────────────────── SAP §7 ───────────────────────────────
@pytest.mark.parametrize("cau, cach", [
    (SPN.CAU_SO_SANH, SPN.CACH_SO_SANH), (SPN.CAU_KHONG_AP_DUNG, SPN.CACH_KHONG),
    ("Mô hình với interaction term", SPN.CACH_SO_HANG), ("Mô hình có số hạng tương tác", SPN.CACH_SO_HANG),
    ("Không kiểm định tương tác", SPN.CACH_KHONG), ("[CẦN]", None)])
def test_doc_cach_so_sanh_tu_sap(cau, cach):
    assert SPN.cach_sap7(_hd(cau)) == cach


def test_khuon_sap_chi_hua_phep_g6_chay_duoc():
    """Mọi câu §7 của khuôn và của biến thể: không câu nào hứa mô hình có số hạng tương tác, trừ giai thừa A × B."""
    for ma in ("rct", "cohort", "case_control", "cross_sectional"):
        assert SPN.phan_cach(SPN.cau_sap7(ma)) == SPN.CACH_SO_SANH
    assert SPN.phan_cach(SPN.cau_sap7("cross_sectional", True)) == SPN.CACH_KHONG
    assert SPN.phan_cach(SPN.cau_sap7("diagnostic")) == SPN.CACH_KHONG
    for ten, bt in BT.BIEN_THE.items():
        cau = bt.get("tuong_tac_sap7") or ()
        for c in cau.values() if isinstance(cau, dict) else [cau] if cau else []:
            assert SPN.phan_cach(c) in (SPN.CACH_KHONG, SPN.CACH_SO_SANH), (ten, c)
    assert "interaction term" not in SPN.CAU_SO_SANH + SPN.CAU_KHONG_AP_DUNG
    assert R4.SPN is SPN


def test_kiem_dac_ta_bao_truoc_khi_chay():
    assert SPN.kiem_dac_ta(_dac_ta(*GIOI), _hd()) == ([], [])
    loi, _ = SPN.kiem_dac_ta(_dac_ta(GIOI[0]), _hd())
    assert "không so được" in loi[0]
    loi, _ = SPN.kiem_dac_ta(_dac_ta(*GIOI), _hd("Mô hình với interaction term"))
    assert "số hạng tương tác" in loi[0]
    cho = [*_dac_ta(*GIOI),
           {"id": "TT", "vai": "phu", "chua_tu_dong": True, "mo_ta": "Mô hình có tương tác nhóm × giới"}]
    assert SPN.kiem_dac_ta(cho, _hd("Mô hình với interaction term")) == ([], [])
    loi, canh = SPN.kiem_dac_ta(_dac_ta(*GIOI), _hd("[CẦN]"))
    assert loi == [] and "không nói cách so sánh" in canh[0]


# ─────────────────────────────── cổng G6-AUTO-05 ───────────────────────────────
def _chi_muc(**doi) -> dict:
    return {"phan_tich": KET, "phan_nhom": json.loads(json.dumps(_khoi())), **doi}


def test_cong_g6_tinh_lai_va_bat_khoi_thieu_hoac_lech():
    ds, hd = _dac_ta(*GIOI), _hd()
    assert SPN.cham(hd, ds, _chi_muc())[0] is True
    assert SPN.cham(hd, ds, {"phan_tich": KET}) == (False, SPN.cham(hd, ds, {"phan_tich": KET})[1])
    lech = _chi_muc()
    lech["phan_nhom"]["so_sanh"][0]["p"] = 0.04
    assert SPN.cham(hd, ds, lech)[0] is False
    loi = copy.deepcopy(KET)
    loi[2]["trang_thai"] = "LOI"
    dat, chu = SPN.cham(hd, ds, {"phan_tich": loi, "phan_nhom": json.loads(json.dumps(_khoi(ket=loi)))})
    assert dat is False and "không so được" in chu
    dat, chu = SPN.cham(_hd("Không kiểm định tương tác"), ds, _chi_muc())
    assert dat is False and "không định trước" in chu


def _thu_muc(tmp_path: Path, cm: dict) -> Path:
    (tmp_path / "G6_SAP_ket_qua.json").write_text(
        json.dumps({"du_lieu_khoa": {"sha256": SHA}, **cm}, ensure_ascii=False), encoding="utf-8", newline="\n")
    (tmp_path / "G6_DAC_TA_SAP.json").write_text(
        json.dumps({"phan_tich": _dac_ta(*GIOI)}, ensure_ascii=False), encoding="utf-8", newline="\n")
    (tmp_path / "DATA_LOCK_manifest.json").write_text(
        json.dumps({"status": "LOCKED_FOR_ANALYSIS", "sha256": SHA}), encoding="utf-8", newline="\n")
    return tmp_path


def test_g6_quality_gate_doc_chi_muc_that(tmp_path):
    assert G6Q._so_sanh_phan_nhom(tmp_path, _hd()) == (True, "")  # SAP chưa chạy ⇒ không áp dụng
    assert G6Q._so_sanh_phan_nhom(_thu_muc(tmp_path, _chi_muc()), _hd())[0] is True
    dat, chu = G6Q._so_sanh_phan_nhom(_thu_muc(tmp_path, {"phan_tich": KET}), _hd())
    assert dat is False and "chưa có khối so sánh" in chu
    (tmp_path / "G6_DAC_TA_SAP.json").write_text("{", encoding="utf-8", newline="\n")
    assert G6Q._so_sanh_phan_nhom(tmp_path, _hd())[0] is False


# ─────────────────────────────── bản thảo G7 ───────────────────────────────
def _ban_thao(dong: list) -> str:
    return "\n".join(["## III. KẾT QUẢ", "**§3b Phân nhóm tiền định (SAP):**  ", *dong, "", "**§4 Kết cục phụ:**  ",
                      "## IV. BÀN LUẬN", ""])


def test_ban_thao_co_phep_so_sanh_va_cong_g7_doi_chieu(tmp_path):
    d = _thu_muc(tmp_path, _chi_muc())
    dong = G7.khoi_so_sanh_phan_nhom_g7(d)
    van = "\n".join(dong)
    assert "PR hiệu chỉnh 0,880 (95% CI 0,710–1,080) ở phân nhóm nam và 0,670" in van, van
    assert "tỷ số giữa hai phân nhóm (nữ so với nam) 0,761" in van and "p tương tác = 0,217" in van
    assert "không chứng minh các phân nhóm như nhau" in van
    assert G7Q.doi_chieu_so_sanh_phan_nhom_g6(d, _ban_thao(dong))["status"] == "PASS"
    assert G7Q.doi_chieu_so_sanh_phan_nhom_g6(d, _ban_thao([]))["status"] == "BLOCK"
    sai = _ban_thao(dong).replace("p tương tác = 0,217", "p tương tác = 0,021")
    assert G7Q.doi_chieu_so_sanh_phan_nhom_g6(d, sai)["status"] == "BLOCK"
    gop = G7Q.doi_chieu_phan_tich_sap_g6(d, _ban_thao([]))
    assert gop["status"] == "BLOCK" and "So sánh ước lượng giữa các phân nhóm" in gop["evidence"]


def test_ban_thao_noi_ro_khi_khong_so_duoc_vi_du_lieu(tmp_path):
    thieu = copy.deepcopy(KET)
    thieu[2]["trang_thai"] = "KHONG_CHAY_THEO_SAP"
    d = _thu_muc(tmp_path, {"phan_tich": thieu, "phan_nhom": _khoi(ket=thieu)})
    dong = G7.khoi_so_sanh_phan_nhom_g7(d)
    assert any(x.startswith("Không so sánh được ước lượng giữa các phân nhóm theo `gioi`") for x in dong), dong
    assert G7Q.doi_chieu_so_sanh_phan_nhom_g6(d, _ban_thao(dong))["status"] == "PASS"
    assert G7Q.doi_chieu_so_sanh_phan_nhom_g6(d, _ban_thao(dong[:2]))["status"] == "BLOCK"


def test_ban_thao_khong_chep_khi_du_lieu_khac_ban_khoa(tmp_path):
    d = _thu_muc(tmp_path, _chi_muc())
    (d / "DATA_LOCK_manifest.json").write_text(json.dumps({"status": "LOCKED_FOR_ANALYSIS", "sha256": "b" * 64}),
                                               encoding="utf-8", newline="\n")
    van = "\n".join(G7.khoi_so_sanh_phan_nhom_g7(d))
    assert "[CẦN KẾT QUẢ THẬT" in van and "0,761" not in van


def test_sap_khong_dinh_truoc_thi_ban_thao_khong_in_gi(tmp_path):
    d = _thu_muc(tmp_path, {"phan_tich": KET, "phan_nhom": _khoi(cach=SPN.CACH_KHONG)})
    assert G7.khoi_so_sanh_phan_nhom_g7(d) == [] and G7Q.doi_chieu_so_sanh_phan_nhom_g6(d, "") is None


def test_cau_phuong_phap_theo_sap():
    so_sanh = SPN.cau_phuong_phap(_hd())
    assert so_sanh.startswith("Phân tích phân nhóm định trước theo giới (nam/nữ). Ước lượng")
    assert "z cho hiệu" in so_sanh
    assert "không kiểm định tương tác" in SPN.cau_phuong_phap(_hd("Không kiểm định tương tác"))
    assert "số hạng tương tác" in SPN.cau_phuong_phap(_hd("Mô hình với interaction term"))
    assert "z cho hiệu" not in SPN.cau_phuong_phap(_hd(), co_hieu_qua=False)
    for trong in ("Không có — cỡ mẫu nhỏ", "[CẦN BÁC SĨ — phải ghi TRƯỚC khi xem dữ liệu]"):
        assert SPN.cau_phuong_phap(_hd(nhom=trong)) == ""


def test_ngu_nghia_p_nho_va_p_lon():
    assert SPN.chu_p(0.0004) == "< 0,001" and SPN.chu_p(0.2174) == "= 0,217"
    assert "cần nghiên cứu khác xác nhận" in SPN.cau_dien_giai({"p": 0.01})
    assert "lực thấp" in SPN.cau_dien_giai({"p": 0.03}, alpha=0.01)


def test_ten_phan_nhom_co_so_khong_bi_coi_la_so_sai(tmp_path):
    """Tên phân nhóm mang số («60–74 tuổi») không phải số G6 ⇒ không làm đoạn so sánh rơi về ô chờ."""
    nhom = (("a", "tuoi < 60", "dưới 60 tuổi"), ("b", "tuoi >= 60 and tuoi < 75", "60–74 tuổi"),
            ("c", "tuoi >= 75", "từ 75 tuổi"))
    ket = [KET[0], _pr("a", 0.9, 0.7, 1.2, 60), _pr("b", 0.8, 0.6, 1.1, 60), _pr("c", 0.7, 0.5, 0.95, 60)]
    d = _thu_muc(tmp_path, {"phan_tich": ket, "phan_nhom": SPN.khoi(SPN.CACH_SO_SANH, _dac_ta(*nhom), ket)})
    van = "\n".join(G7.khoi_so_sanh_phan_nhom_g7(d))
    assert "ở phân nhóm 60–74 tuổi và 0,700" in van and "Cochran Q với 2 bậc tự do" in van
    assert "[CẦN THỐNG KÊ" not in van
