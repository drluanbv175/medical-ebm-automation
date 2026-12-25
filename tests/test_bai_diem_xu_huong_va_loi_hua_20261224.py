"""Lỗi tìm được khi đọc bài điểm xu hướng, chuỗi ca và thuần tập sống còn như phản biện (24/12/2026): bảng sai lệch
hứa gán đa trị và phân tích độ nhạy không ai chạy (SL-10); bài viết «gán đa trị, m = 20» trong khi mô hình Cox chỉ
dùng ca đủ dữ liệu; p = 0,00145 in thành 0,002 ở bảng và 0,001 ở lời bàn; «iPTW»; tỷ lệ kết cục in 0,0849 cạnh 8,5%;
kết cục «trong 3 năm» mà ba phần tư số người theo dõi dưới 3 năm, phần Hạn chế không nhắc. Mọi số liệu là giả."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BTTK  # noqa: E402
import doi_chieu_sai_lech_sap as DSL  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from test_g7_diem_manh_du_kien_20261123 import KHUNG  # noqa: E402
from test_g7_tu_dien_ket_qua_g6_20261115 import _ghi_tom_tat, _manifest, _tom_tat_nhi_phan  # noqa: E402
from test_thiet_ke_20261115 import BIAS, STUDY, _bang_sai_lech, _de_tai  # noqa: E402


# ───────────────────────────── SL-10: hứa gì làm nấy ─────────────────────────────
def _g1(bien_phap: str, ten: str = "Sai lệch do mất theo dõi") -> list:
    return [{"sai_lech": ten, "bien_phap": bien_phap}]


def _dn(mo_ta: str, **ts) -> dict:
    return {"id": "DN", "vai": "do_nhay", "mo_ta": mo_ta, "tham_so": ts}


CHINH = {"id": "PT1", "vai": "chinh", "mo_ta": "Cox hiệu chỉnh", "tham_so": {"outcome": "y"}}


@pytest.mark.parametrize("bien_phap, gan, do_nhay", [
    ("Gán đa trị (MICE); phân tích độ nhạy loại người theo dõi dưới 12 tháng", True,
     ["loại người theo dõi dưới 12 tháng"]),
    ("Kết cục thiếu không gán đa trị; phân tích ca đầy đủ", False, []),
    ("Đọc phim mù với phơi nhiễm", False, [])])
def test_tach_loi_hua_trong_bien_phap(bien_phap, gan, do_nhay):
    assert DSL.phan_tich_da_hua(bien_phap) == (gan, do_nhay)


def test_hua_gan_da_tri_ma_khong_phan_tich_nao_gan():
    vd = DSL.hua_ma_khong_lam(_g1("Gán đa trị kết cục thiếu"), [CHINH])
    assert [(x["ma"], x["muc"]) for x in vd] == [("SL-10", "loi")] and "gán đa trị" in vd[0]["noi_dung"]
    for ts in ({"n_imputations": 20}, {"cau_hinh": {"mi": {"m": 20}}}):
        assert DSL.hua_ma_khong_lam(_g1("Gán đa trị kết cục thiếu"), [CHINH, _dn("Gán đa trị", **ts)]) == []


def test_hua_do_nhay_nhieu_hon_so_dac_ta_co():
    hua = "Báo số mất; phân tích độ nhạy loại người theo dõi dưới 12 tháng"
    vd = DSL.hua_ma_khong_lam(_g1(hua), [CHINH])
    assert [(x["ma"], x["muc"]) for x in vd] == [("SL-10", "loi")]
    assert "loại người theo dõi dưới 12 tháng" in vd[0]["noi_dung"] and "đặc tả G6 có 0" in vd[0]["noi_dung"]
    assert DSL.hua_ma_khong_lam(_g1(hua), [CHINH, _dn("Loại người theo dõi dưới 12 tháng")]) == []
    # có độ nhạy nhưng chữ khác hẳn: máy không đoán đúng sai, chỉ nhắc đọc lại
    lac = DSL.hua_ma_khong_lam(_g1(hua), [CHINH, _dn("Định nghĩa thay thế của phơi nhiễm")])
    assert [(x["ma"], x["muc"]) for x in lac] == [("SL-10", "canh_bao")]


def test_kiem_doc_dac_ta_g6_va_chua_co_dac_ta_thi_chua_so(tmp_path):
    bias = [*BIAS[:2], dict(BIAS[2], bien_phap=BIAS[2]["bien_phap"] + "; gán đa trị kết cục thiếu")]
    d = _de_tai(tmp_path, bias=bias)
    _bang_sai_lech(d, [("Sai lệch chọn mẫu", "co", "§1", "tỷ lệ đồng ý", "", ""),
                       ("Sai lệch nhớ lại", "khong", "", "", "đề cương 4.7", ""),
                       ("Gom cụm", "co", "§4", "robust theo chùm | báo ICC", "", "")])
    assert DSL.kiem(d, STUDY)["loi"] == []  # chưa có đặc tả G6: chưa tới lúc so, không báo lỗi giả
    (d / DSL.TEP_DAC_TA_G6).write_text(json.dumps({"phan_tich": [CHINH]}, ensure_ascii=False), encoding="utf-8",
                                       newline="\n")
    assert [x["ma"] for x in DSL.kiem(d, STUDY)["loi"]] == ["SL-10"]


def test_do_ga_khong_hua_dieu_khong_lam():
    """Bảng sai lệch của mọi kịch bản giả lập: hứa gán đa trị thì đặc tả đồ gá phải có lượt gán."""
    for khoa, kb in BTK.kich_ban_kho().items():
        hs, g1 = kb.get("ho_so_tron_vong") or {}, (kb.get("pi") or {}).get("G1") or {}
        dac_ta = [x for x in hs.get("g6") or [] if isinstance(x, dict)]
        if not dac_ta:
            continue
        gan = [b["sai_lech"] for b in g1.get("bias_controls") or [] if DSL.phan_tich_da_hua(b["bien_phap"])[0]]
        chu = json.dumps(dac_ta, ensure_ascii=False)
        co = "n_imputations" in chu or '"mi"' in chu
        assert not gan or co, (khoa, gan)


def test_sap_chuoi_ca_dinh_ca_day_du():
    chien_luoc, gia_dinh = BTTK.BIEN_THE["case_series"]["sap_g4"]["du_lieu_thieu"]
    kq = HD._du_lieu_thieu({"Chiến lược": chien_luoc}, "")
    assert (kq["phuong_phap"], kq["phan_tich_chinh"], kq["m"]) == ("complete_case", "complete_case", None)
    assert "không kiểm chứng được" in gia_dinh


# ───────────────────────────── «gán đa trị» mà không gán ─────────────────────────────
SAP_MI = {"du_lieu_thieu": "Multiple Imputation (MI, m=20, method=pmm)"}


@pytest.mark.parametrize("tt, du, sap, chu", [
    ({"survival": {"crude": {}}}, 400, SAP_MI, "không cần dùng"),
    ({"survival": {"crude": {}}}, 380, SAP_MI, "[CẦN THỐNG KÊ VIÊN"),
    ({"ty_le": {"pct": 40.0}}, 380, SAP_MI, "không dùng giá trị gán"),
    ({"survival": {"crude": {}}}, 380, {"du_lieu_thieu": "Phân tích chính là complete case"}, None),
    ({"survival": {"crude": {}}, "multiple_imputation": {"m": 20}}, 380, SAP_MI, None),
    ({"primary_outcome": {}}, 380, SAP_MI, None)])
def test_phuong_phap_noi_that_ve_gan_da_tri(tt, du, sap, chu):
    cau = G7._cau_khong_gan(tt, {"n_complete_cases": du, "n_total": 400}, sap)
    assert (cau == []) if chu is None else (len(cau) == 1 and chu in cau[0])


def test_ban_thao_goi_cau_khong_gan(monkeypatch, tmp_path):
    """Đoạn dữ liệu thiếu của Kết quả mang câu nói thật; phần Điểm mạnh không khoe phép gán không chạy."""
    tt = {k: v for k, v in _tom_tat_nhi_phan().items() if k not in ("multiple_imputation", "primary_outcome",
                                                                   "multivariate")}
    tt["ty_le"] = {"pct": 40.0}
    goi = []
    monkeypatch.setattr(G7, "_cau_khong_gan", lambda *a: goi.append(a) or ["CÂU KHÔNG GÁN.  "])
    d = tmp_path / "exports" / "THU"
    _manifest(d)
    _ghi_tom_tat(d, _tom_tat_nhi_phan())
    ra = G7.dung_ket_qua_tu_g6(G7.doc_tom_tat_g6_hop_le(d), sap=SAP_MI)
    assert ra["da_dung"] and "CÂU KHÔNG GÁN." in json.dumps(ra, ensure_ascii=False) and goi[0][2] is SAP_MI
    monkeypatch.undo()
    dm = " ".join(G7.diem_manh_tu_du_kien_g7(**KHUNG, bias_controls=None, tom_tat_g6=tt, sap_tom_tat=SAP_MI))
    assert "Độ đầy đủ dữ liệu" in dm and "Multiple Imputation" not in dm
    dm = " ".join(G7.diem_manh_tu_du_kien_g7(**KHUNG, bias_controls=None, sap_tom_tat=SAP_MI,
                                             tom_tat_g6={**tt, "multiple_imputation": {"m": 20}}))
    assert "Multiple Imputation" in dm


# ───────────────────────────── số in ─────────────────────────────
@pytest.mark.parametrize("goc", [0.00145, 0.00245, 0.01245, 0.0014499, 0.0123, 0.4, 0.0494999])
def test_p_lam_tron_mot_lan_tu_so_goc(goc):
    in_ra = G7.hien_so_g6(G7._p_g6(goc)).replace(",", ".")
    from decimal import ROUND_HALF_UP, Decimal  # noqa: PLC0415
    ba = lambda x: Decimal(x).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)  # noqa: E731
    assert ba(in_ra) == ba(repr(goc)), (goc, in_ra)
    # bốn chữ số lẻ là trần của mọi số in trong bản thảo (Q3) — bản vá đầu in «0,00145» và chặn cổng G10
    assert len(in_ra.split(".")[1]) <= 4, (goc, in_ra)


def test_ha_chu_dau_giu_chu_viet_tat():
    for giu in ("IPTW với trọng số ổn định", "BMI ≥ 23", "T-score", "ĐN2", "R"):
        assert HD._ha_chu_dau(giu) == giu
    # 25/12/2026: «Cox» là tên người, giữa câu vẫn viết hoa
    assert HD._ha_chu_dau("Cox hiệu chỉnh") == "Cox hiệu chỉnh" and HD._ha_chu_dau("Ở nhóm nữ") == "ở nhóm nữ"
    assert HD._ha_chu_dau("") == ""


def _khoi_dx(kq: dict, d: Path) -> str:
    van = "\n".join(G7._khoi_diem_xu_huong_g6(kq, "PT1.json", " (chính)"))
    return BN.ban_sach(G7.hien_so_g6(van), d, "ZZ")[0]


KQ_DX = {"n": 400, "n_nhom": {"0": 280, "1": 120}, "uoc_luong": "ATE", "kieu_ket_cuc": "nhi_phan", "cot": {"nhom": "t"},
         "diem_xu_huong": {"khoang_chung": [0.1, 0.8], "ngoai_khoang": 0},
         "trong_so": {"max": 4.2, "ess": {"0": 260, "1": 90}},
         "ket_cuc_tho": {"0": {"bien_co": 24, "n": 280, "ty_le": 0.085714},
                         "1": {"bien_co": 15, "n": 120, "ty_le": 0.125}},
         "ket_cuc_co_trong_so": {"0": 0.08486, "1": 0.11912}}


def test_khoi_diem_xu_huong_in_phan_tram_va_khong_nguoi_nao(tmp_path):
    van = _khoi_dx(KQ_DX, tmp_path)
    assert "8,5%" in van and "11,9%" in van and "8,6%" in van and "0,0849" not in van
    assert "không người nào ngoài khoảng chung" in van and " 0 người" not in van
    lt = {**KQ_DX, "kieu_ket_cuc": "lien_tuc", "ket_cuc_co_trong_so": {"0": 7.25, "1": 6.5},
          "diem_xu_huong": {"khoang_chung": [0.1, 0.8], "ngoai_khoang": 3}}
    van = _khoi_dx(lt, tmp_path)
    assert "Trung bình kết cục có trọng số: nhóm 0 = 7,25" in van and "3 người ngoài khoảng chung" in van


def test_gia_dinh_chong_lan_khong_viet_0_nguoi():
    k = [x for x in GD._dac_thu("diem_xu_huong", {**KQ_DX, "smd_nguong": 0.1, "smd_max_sau": 0.04, "can_bang": [
        {"bien": "x1", "smd_truoc": 0.3, "smd_sau": 0.04}]}, {}) if x["kiem"] == "chong_lan"]
    assert len(k) == 1 and "không người nào ngoài khoảng chung" in k[0]["gia_tri"]


# ───────────────────────────── kết cục «trong N năm», theo dõi ngắn hơn ─────────────────────────────
def _tt(*o: str, **them) -> dict:
    return {"dac_thu": {"ket_cuc_tho": KQ_DX["ket_cuc_tho"]}, "table1": {"rows": [
        {"variable": "tuoi", "gia_tri": {"0": "60 [50–70]", "1": "61 [51–70]"}},
        {"variable": "tg", "gia_tri": dict(zip(("0", "1"), o))}]}, **them}


NHAN = {"tg": {"nhan": "Thời gian theo dõi (tháng)"}, "tuoi": {"nhan": "Tuổi (năm)"}}
MOC_3_NAM = {"primary_outcome": {"timepoint": "Trong 3 năm kể từ ngày kê đơn đầu"}}


def test_theo_doi_ngan_hon_moc_ket_cuc_thi_han_che_noi_ra():
    dong = G7.han_che_theo_doi_ngan_g7(_tt("21 [14–28]", "20.5 [13–28]"), MOC_3_NAM, NHAN)
    assert len(dong) == 1 and "21 [14–28] và 20,5 [13–28] tháng" in dong[0]
    assert "mốc 3 năm" in dong[0] and "thấp hơn nguy cơ 3 năm thực tế" in dong[0]
    assert "ở mỗi nhóm" in dong[0] and dong[0].rstrip().endswith(G7.NHAN_DOI_CHIEU_G6)


@pytest.mark.parametrize("tt, g1, nhan, da_viet", [
    (_tt("36 [30–36]", "36 [30–36]"), MOC_3_NAM, NHAN, ""),                      # phần lớn đủ mốc
    (_tt("21 [14–28]", "36 [30–36]"), MOC_3_NAM, NHAN, ""),                      # chỉ một nhóm ngắn
    (_tt("21 [14–28]", "21 [14–28]", survival={"crude": {}}), MOC_3_NAM, NHAN, ""),  # đã dùng thời gian đến biến cố
    (_tt("21 [14–28]", "21 [14–28]"), {"primary_outcome": {"timepoint": "lúc xuất viện"}}, NHAN, ""),
    (_tt("21 [14–28]", "21 [14–28]"), MOC_3_NAM, {}, ""),                        # không biết đơn vị đo
    (_tt("21 [14–28]", "21 [14–28]"), MOC_3_NAM, NHAN, "Nhiều người chưa được theo dõi đủ 3 năm."),
    ({**_tt("21 [14–28]", "21 [14–28]"), "dac_thu": {"ket_cuc_tho": {"0": {"ty_le": 0.7}, "1": {"ty_le": 0.8}}}},
     MOC_3_NAM, NHAN, ""),                                                       # đa số có biến cố nên dừng theo dõi
    (None, MOC_3_NAM, NHAN, "")])
def test_theo_doi_du_hoac_khong_do_duoc_thi_khong_noi(tt, g1, nhan, da_viet):
    assert G7.han_che_theo_doi_ngan_g7(tt, g1, nhan, da_viet) == []


def test_ban_thao_goi_cau_theo_doi_ngan(monkeypatch, tmp_path):
    from tests.test_g7_bien_the_k18_20261122 import _meta  # noqa: PLC0415 — chung bộ tham số đề tài tối thiểu

    monkeypatch.setattr(G7, "han_che_theo_doi_ngan_g7", lambda *a: ["CÂU THEO DÕI NGẮN.  "])
    for loai, co in (("cohort", True), ("sr_ma", False)):
        d = _meta(tmp_path / loai, {"G1": {"design_code": loai}})
        van = "".join(G7.khoi_chuan_bao_cao_g7(d, d.name, loai, None, [])["ban_luan_han_che"])
        assert ("CÂU THEO DÕI NGẮN." in van) is co, loai
