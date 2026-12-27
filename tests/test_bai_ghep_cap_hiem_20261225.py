"""25/12/2026 — đọc bài bệnh–chứng ghép cặp có biến cố hiếm như phản biện: con số đúng mà lời kể quanh con số sai.

Năm chỗ, không chỗ nào làm sai ước lượng: Phương pháp không khai hồi quy có phạt Firth đã dùng cho kết cục chính; tỷ số
chênh của số ngày dùng thuốc không nói cho mỗi bao nhiêu ngày; bài ghi tổng số bộ ghép thay vì số bộ góp vào ước lượng;
«không chạy hồi quy» đứng ngay trên một bảng hồi quy; Hạn chế nói «khác phía» khi khoảng tin cậy chỉ chứa giá trị không
có liên quan. Thêm một chỗ ở bài ca bắt chéo do cổng G7 chặn được: 894 cửa sổ thời gian bị gọi là 894 người."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GOC / "tools"), str(GOC / "tests"), str(GOC)]

import run_g7_auto as G7  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402

DE_TAI = "THU-GHEP-CAP-HIEM"
HUT = {"so_bo_ghep": 257, "so_bo_thong_tin": 172, "n": 561, "n_thong_tin": 442}


def _ghi(p: Path, o: object) -> None:
    p.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8", newline="\n")


# ── số bộ ghép góp vào ước lượng có điều kiện ───────────────────────────────────────────────────────────
def test_bo_ghep_hut_mot_ben_duoc_noi_ra():
    cau = G7._dong_bo_gop_g7(HUT)[0]
    assert cau.startswith("Ước lượng có điều kiện chỉ dựa trên 172/257 bộ ghép còn đủ ca và chứng (442/561 người); ")
    assert "bộ ghép đã hụt một bên thì không góp vào ước lượng" in cau
    assert G7._dong_bo_gop_g7({**HUT, "so_bo_thong_tin": 257}) == []  # mọi bộ còn đủ ⇒ không có gì phải nói
    assert G7._dong_bo_gop_g7({"so_bo_ghep": 257}) == []  # hồ sơ cũ chưa đếm bộ góp ⇒ không đoán
    assert "(442/" not in G7._dong_bo_gop_g7({k: HUT[k] for k in ("so_bo_ghep", "so_bo_thong_tin")})[0]


def test_bo_ghep_cua_ca_bat_cheo_goi_dung_ten():
    cau = G7._dong_bo_gop_g7({**HUT, "ten_bo": "người bệnh", "ten_dong": "cửa sổ thời gian"})[0]
    assert "172/257 người bệnh còn đủ cửa sổ thời gian ca và chứng (442/561 cửa sổ thời gian)" in cau


def test_bang_or_tho_ghi_so_bo_gop_va_giu_cau_bo_hut():
    crude = [{"variable": "nsaid", "OR": 1.4, "CI_95": [0.9, 2.2], "p": 0.13}]
    dong = G7._dong_or_tho_dk_g6({**HUT, "crude": crude}, phat=True)
    assert dong[0] == G7._dong_bo_gop_g7(HUT)[0]
    ten = next(d for d in dong if d.startswith("*OR thô có điều kiện"))
    assert "(172 bộ ghép, phạt Firth)" in ten and "257" not in ten
    assert "(257 bộ ghép)" in "".join(G7._dong_or_tho_dk_g6({"so_bo_ghep": 257, "crude": crude}))
    # không có hoặc không tính được ước lượng thô thì câu về bộ hụt vẫn phải còn
    assert G7._dong_or_tho_dk_g6(HUT) == G7._dong_bo_gop_g7(HUT)
    loi = G7._dong_or_tho_dk_g6({**HUT, "crude_loi": "không hội tụ"})
    assert loi[0] == G7._dong_bo_gop_g7(HUT)[0] and any("[CẦN THỐNG KÊ VIÊN" in d for d in loi)


# ── mô hình bị thay vì biến cố hiếm ─────────────────────────────────────────────────────────────────────
THAY = {"thay_the_theo_sap": True, "so_bien_co": 28, "so_tham_so": 3, "warning": "EPV = 9,3 < 10 (Peduzzi 1996)"}


def test_mo_hinh_bi_thay_noi_ly_do_bang_loi():
    cau = "".join(G7._bang_mo_hinh_g6("Mô hình đa biến", THAY))
    assert "nhóm ít hơn của kết cục có 28 người cho 3 tham số của mô hình, dưới 10 cho mỗi tham số" in cau
    assert "được thay bằng phương pháp dành cho biến cố hiếm (bảng ngay dưới)" in cau
    assert "không chạy hồi quy" not in cau and "Peduzzi" not in cau
    assert "28 cửa sổ thời gian cho 3 tham số" in "".join(
        G7._bang_mo_hinh_g6("Mô hình đa biến", {**THAY, "ten_dong": "cửa sổ thời gian"}))
    # G6 cũ không ghi số biến cố ⇒ giữ lý do G6 ghi, không in số trống
    cu = "".join(G7._bang_mo_hinh_g6("Mô hình đa biến", {"thay_the_theo_sap": True, "warning": "biến cố quá ít"}))
    assert "biến cố quá ít; theo kế hoạch phân tích" in cu and "None" not in cu


def _lan(gate: str, vai: str, muc: str = "", trang_thai: str = "DA_CHAY") -> dict:
    return {"id": gate, "gate": gate, "vai": vai, "sap_muc": muc, "trang_thai": trang_thai}


def _ho_so(tmp_path: Path, lan: list, phuong_phap: dict) -> Path:
    _ghi(tmp_path / G7.TEP_SAP_KET_QUA_G6, {"phan_tich": lan})
    for gate, ma in phuong_phap.items():
        _ghi(tmp_path / f"{gate}_analysis_summary.json", {"bien_co_hiem": {"phuong_phap": ma}} if ma else {})
    return tmp_path


def test_phuong_phap_khai_mo_hinh_da_thay_va_dung_o_dau(tmp_path):
    lan = [_lan("G6", "chinh"), _lan("G6_PN_1", "nhom_con"), _lan("G6_PN_2", "nhom_con"), _lan("G6_DN_1", "do_nhay"),
           _lan("G6_P_1", "phu")]
    d = _ho_so(tmp_path, lan, {"G6": "firth_dk", "G6_PN_1": "firth_dk", "G6_PN_2": "firth_dk", "G6_DN_1": "firth_dk",
                               "G6_P_1": None})
    cau = G7.cau_bien_co_hiem_g7(d)
    assert cau.count("Khi nhóm ít hơn của kết cục có dưới 10 người cho mỗi tham số") == 1
    assert "bằng hồi quy logistic có điều kiện có phạt Firth theo bộ ghép" in cau
    assert cau.endswith("cách này được dùng cho phân tích kết cục chính, phân nhóm và phân tích độ nhạy. ")
    assert "kết cục phụ" not in cau  # phân tích phụ không bị thay mô hình


def test_moi_cach_thay_mot_cau_va_bo_qua_tac_hai_lan_chua_chay(tmp_path):
    lan = [_lan("G6", "chinh"), _lan("G6_TH_1", "phu", G7.SAP_MUC_TON_HAI),
           _lan("G6_DN_1", "do_nhay", trang_thai="LOI"), _lan("G6_P_1", "phu"), _lan("../G6", "phu"), "hỏng",
           _lan("G6_DN_2", "do_nhay")]
    d = _ho_so(tmp_path, lan, {"G6": "firth", "G6_TH_1": "mo_ta_chinh_xac", "G6_DN_1": "firth_dk",
                               "G6_P_1": "mo_ta_chinh_xac"})
    _ghi(d / "G6_DN_2_analysis_summary.json", {"bien_co_hiem": {"phuong_phap": "firth", "error": "không hội tụ"}})
    cau = G7.cau_bien_co_hiem_g7(d)
    assert cau.count("Khi nhóm ít hơn của kết cục") == 2
    assert "có phạt Firth, với khoảng tin cậy 95% theo hợp lý phạt hồ sơ" in cau and "theo bộ ghép" not in cau
    assert "phân tích độ nhạy" not in cau  # một lần chưa chạy, một lần chạy lỗi
    assert cau.endswith("chính xác Fisher; cách này được dùng cho kết cục phụ. ")
    # chỉ tác hại dùng cách này ⇒ bản nộp chỉ mô tả tác hại, không khai một mô hình không có trong bài
    _ghi(d / G7.TEP_SAP_KET_QUA_G6, {"phan_tich": lan[1:2]})
    assert G7.cau_bien_co_hiem_g7(d) == ""


def test_khong_thay_mo_hinh_nao_thi_khong_co_cau(tmp_path):
    assert G7.cau_bien_co_hiem_g7(tmp_path) == ""
    assert G7.cau_bien_co_hiem_g7(_ho_so(tmp_path, [_lan("G6", "chinh")], {"G6": None})) == ""


def test_moi_phuong_phap_bien_co_hiem_cua_g6_deu_co_loi_van():
    """G6 thêm một cách thay mô hình mà bản thảo không có câu cho nó thì Phương pháp lại im lặng."""
    import re  # noqa: PLC0415

    nguon = (GOC / "tools" / "run_stats_analysis.py").read_text(encoding="utf-8")
    ma = set(re.findall(r'"phuong_phap": "((?:firth|mo_ta)[a-z_]*)"', nguon))
    assert {"firth", "firth_dk"} <= ma and ma <= set(G7._CAU_BIEN_CO_HIEM_G7)


def test_cau_thay_mo_hinh_dung_sau_phuong_phap_chinh(tmp_path, monkeypatch):
    sap = {"thay_mo_hinh": "CÂU THAY. ", "do_nhay": "ca đầy đủ"}
    than = G7.khung_theo_thiet_ke_g7("case_control", [], sap)["muc_phan_tich"]("SAP", "CÂU CHÍNH. ", "", "α = 0,05")[1]
    assert "CÂU CHÍNH. CÂU THAY. Phân tích độ nhạy" in than
    # và câu ấy tới được tóm tắt SAP của bản thảo, chỉ khi hợp đồng SAP hợp lệ
    import hop_dong_sap as HD  # noqa: PLC0415

    monkeypatch.setattr(G7, "cau_bien_co_hiem_g7", lambda d: "CÂU THAY. ")
    monkeypatch.setattr(HD, "tom_tat_g7", lambda hd: {})
    monkeypatch.setattr(HD, "hua_du_bao", lambda hd: {"nguong": None})
    monkeypatch.setattr(HD, "chu_dai_nguong", lambda n: "")
    monkeypatch.setattr(SPN, "cau_phuong_phap", lambda *a: "")
    monkeypatch.setattr(G7, "phan_mem_da_chay_g7", lambda d: "")
    monkeypatch.setattr(G7, "_hop_dong_sap", lambda d, s: {"noi_dung": {}})
    assert G7._sap_tom_tat(tmp_path, DE_TAI) == {"thay_mo_hinh": "CÂU THAY. "}
    monkeypatch.setattr(G7, "_hop_dong_sap", lambda d, s: None)
    assert "thay_mo_hinh" not in G7._sap_tom_tat(tmp_path, DE_TAI)


# ── đối chiếu độ nhạy: đơn vị của phơi nhiễm liên tục, và «chứa» khác «khác phía» ───────────────────────
def _pt(ma: str, vai: str, uoc: float, lo: float, hi: float, don_vi: float | None = None, mo_ta: str = "") -> dict:
    ul = {"n_total": 168, "da_bien": {"variable": "thuoc", "OR_adj": uoc, "CI_95": [lo, hi], "p": 0.03}}
    return {"id": ma, "vai": vai, "mo_ta": mo_ta, "trang_thai": "DA_CHAY",
            "uoc_luong": ul | ({"don_vi_phoi_nhiem": don_vi} if don_vi else {})}


def _de_tai(tmp_path: Path, monkeypatch, *pt: dict) -> Path:
    _ghi(tmp_path / G7.TEP_SAP_KET_QUA_G6, {"phan_tich": list(pt)})
    monkeypatch.setattr(G7, "_phan_tich_dac_ta_g7", lambda d: [])
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda d, s: {})
    return tmp_path


CHINH = _pt("MT1", "chinh", 2.9, 1.3, 6.8)
NGAY = _pt("DN_ngay", "do_nhay", 1.3859, 0.9552, 2.0111, 6.9169, "Định nghĩa thay thế: số ngày dùng thuốc")


def test_do_nhay_phoi_nhiem_lien_tuc_noi_cho_moi_bao_nhieu_don_vi(tmp_path, monkeypatch):
    cau = "".join(G7.cau_doi_chieu_do_nhay_g7(_de_tai(tmp_path, monkeypatch, CHINH, NGAY), DE_TAI, {}))
    assert "OR cho mỗi mức tăng 6,9169 = 1,3859 (95% CI 0,9552–2,0111)" in cau
    assert "OR = 2,9 (95% CI 1,3–6,8)" in cau  # phơi nhiễm có/không ⇒ không gắn đơn vị
    khac = SPN.doi_chieu_do_nhay([], [CHINH, NGAY])["khac"][0]
    assert khac["do_nhay"]["don_vi"] == 6.9169 and "don_vi" not in khac["chinh"]
    nguoc = SPN.doi_chieu_do_nhay([], [_pt("MT1", "chinh", 2.9, 1.3, 6.8, 5.0), _pt("DN", "do_nhay", 1.2, 0.9, 1.6)])
    assert nguoc["khac"][0]["chinh"]["don_vi"] == 5.0 and "don_vi" not in nguoc["khac"][0]["do_nhay"]


@pytest.mark.parametrize("dn, co, khong", [
    (NGAY, "chứa giá trị không có liên quan, khác với phân tích chính", "khác phía"),
    (_pt("DN_nguoc", "do_nhay", 0.4, 0.2, 0.8), "khác phía với phân tích chính so với giá trị không có liên quan",
     "chứa giá trị")])
def test_han_che_noi_dung_kieu_lech_cua_khoang_tin_cay(tmp_path, monkeypatch, dn, co, khong):
    cau = "".join(G7.han_che_do_nhay_g7(_de_tai(tmp_path, monkeypatch, CHINH, dn), DE_TAI))
    assert cau.startswith("Kết quả chính chưa vững: 1/1 phân tích độ nhạy định trước có khoảng tin cậy ")
    assert co in cau and khong not in cau


# ── bài ca bắt chéo không ai thiếu dữ liệu: đếm cửa sổ thời gian, không gọi cửa sổ là người ─────────────
def test_khong_ai_thieu_goi_dung_don_vi_cua_ca_bat_cheo():
    tu = {"nguoi": "người bệnh", "dong": "cửa sổ thời gian", "ca": "cửa sổ nguy cơ", "chung": "cửa sổ đối chứng",
          "n_nguoi": 298, "n_dong": 894}
    tt = {"n_total": 894, "multiple_imputation": {"skipped": True, "khong_co_o_thieu": True}, "tu_doi_chung": tu}
    md = {"n_complete_cases": 894, "n_total": 894}
    sap = {"du_lieu_thieu": "gán đa trị, m = 20", "do_nhay": "ca đầy đủ"}
    cau = "".join(G7._cau_khong_gan(tt, md, sap))
    assert cau.startswith("Không cửa sổ thời gian nào thiếu dữ liệu trong số 894 cửa sổ thời gian của 298 người bệnh ")
    assert "894 người" not in cau and "phân tích ca đầy đủ trùng với phân tích chính" in cau
    thuong = "".join(G7._cau_khong_gan({k: v for k, v in tt.items() if k != "tu_doi_chung"}, md, sap))
    assert thuong.startswith("Không người nào thiếu dữ liệu trong số 894 người được phân tích")
