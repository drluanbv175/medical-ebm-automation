"""Lời nói «ổn định», «vững» ở phân tích độ nhạy phải đúng với số (24/12/2026, đọc bài n-của-1 và bệnh–chứng).

Bài n-của-1 giả lập: hiệu chính −3,29 (−6,14 đến −0,45), chỉ hai chu kỳ đầu −1,65 (−5,11 đến 1,81) mà bảng diễn giải
viết «ước lượng gộp ổn định … không phụ thuộc chu kỳ cuối»; câu đối chiếu của bản thảo im lặng vì phép so chưa đọc được
thiết kế này. Cùng lượt đọc: người đã tuyển mà không được phân tích thì Bàn luận phải nói ra. Mọi cổng đều xanh."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import ban_nop_g7 as BN  # noqa: E402
import dien_giai_ket_qua as DG  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402

from tests.test_dien_giai_so_trang_thai_20261010 import BAN, STUDY  # noqa: E402
from tests.test_dien_giai_so_trang_thai_20261010 import _de_tai as _de_tai_dien_giai  # noqa: E402

DE_TAI = "ZZTEST"


def _pt(ma: str, vai: str, ul: dict, mo_ta: str = "") -> dict:
    return {"id": ma, "vai": vai, "mo_ta": mo_ta or ma, "trang_thai": "DA_CHAY", "uoc_luong": ul}


def _n1(ma: str, vai: str, tb: float, lo: float, hi: float) -> dict:
    return _pt(ma, vai, {"n_total": 33, "n_cua_1": {"tb": tb, "ci_95": [lo, hi], "p": 0.02}},
               {"DN_hai": "chỉ hai chu kỳ đầu"}.get(ma, ma))


N1_CHINH, N1_DE, N1_HAI = (_n1("MT1", "chinh", -3.293, -6.135, -0.45), _n1("DN_de", "do_nhay", -3.631, -6.907, -0.355),
                           _n1("DN_hai", "do_nhay", -1.652, -5.111, 1.808))


def _gt(ma: str, vai: str, a: tuple, b: tuple) -> dict:
    return _pt(ma, vai, {"n_total": 676, "giai_thua": {
        "hieu_a": a[0], "ci_a": list(a[1:]), "p_a": 0.02, "hieu_b": b[0], "ci_b": list(b[1:]), "p_b": 0.1}},
        {"DN_de": "chỉ người theo đúng đề cương"}.get(ma, ma))


def test_loat_n_cua_1_co_doi_chieu_do_nhay():
    dc = SPN.doi_chieu_do_nhay([], [N1_CHINH, N1_DE, N1_HAI])
    assert dc["tong"] == 2 and [(x["id"], x["cap"]) for x in dc["khac"]] == [("DN_hai", "")]


def test_giai_thua_so_tung_yeu_to_va_dem_theo_phan_tich():
    """Yếu tố A: chính −3,42 (−6,34 đến −0,51), theo đề cương −2,27 (−5,46 đến 0,92); yếu tố B hai lần đều chứa 0."""
    ket = [_gt("MT1", "chinh", (-3.42, -6.34, -0.51), (-2.41, -5.34, 0.52)),
           _gt("DN_de", "do_nhay", (-2.27, -5.46, 0.92), (-2.41, -5.6, 0.78))]
    dc = SPN.doi_chieu_do_nhay([], ket)
    assert dc["tong"] == 1 and [(x["id"], x["cap"]) for x in dc["khac"]] == [("DN_de", "yếu tố A")]
    ket[1]["uoc_luong"]["giai_thua"] |= {"hieu_b": 3.1, "ci_b": [0.4, 5.8]}
    dc = SPN.doi_chieu_do_nhay([], ket)
    assert len(dc["khac"]) == 2 and G7.so_do_nhay_khac_g7(dc) == 1


def test_chuoi_thoi_gian_ket_cuc_khac_nguoc_dau_khong_so_duoc():
    """Tỷ lệ kiểm soát tăng 16,2 điểm và huyết áp trung bình giảm 5,7 mmHg là cùng một chiều cải thiện."""
    def its(ma: str, vai: str, u: float, lo: float, hi: float) -> dict:
        return _pt(ma, vai, {"n_total": 48, "chuoi_thoi_gian": {"muc": {"uoc_luong": u, "ci_95": [lo, hi]}}})

    ket = [its("MT1", "chinh", 16.2, 11.5, 20.8), its("DN_ha", "do_nhay", -5.7, -8.6, -2.8)]
    kc = [{"id": "MT1", "tham_so": {"outcome": "ty_le"}}, {"id": "DN_ha", "tham_so": {"outcome": "ha_tb"}}]
    assert SPN.doi_chieu_do_nhay(kc, ket) == {"tong": 0, "khac": []}
    # cùng một kết cục mà dấu ngược thì là khác thật
    kc[1]["tham_so"]["outcome"] = "ty_le"
    assert [x["id"] for x in SPN.doi_chieu_do_nhay(kc, ket)["khac"]] == ["DN_ha"]


def test_truoc_sau_co_doi_chieu():
    ts = [_pt(m, v, {"n_total": 100, "truoc_sau": {"hieu_ty_le": u, "ci_95": c}})
          for m, v, u, c in (("MT1", "chinh", 0.19, [0.08, 0.3]), ("DN", "do_nhay", 0.1, [-0.02, 0.22]))]
    assert [x["id"] for x in SPN.doi_chieu_do_nhay([], ts)["khac"]] == ["DN"]


# ── bảng diễn giải và lời văn ─────────────────────────────────────────────────────────────────────────────────────────
KHAC = SPN.doi_chieu_do_nhay([], [N1_CHINH, N1_DE, N1_HAI])["khac"]


def _bang(y: str, uoc: str = "-1,65", nguon: str = "`G6_DN_hai_analysis_summary.json`") -> list:
    return [list(DG.COT_BANG_CHINH),
            ["Huyết áp", "Hiệu trung bình, mmHg", "-3,29", "-6,14–-0,45", "0,025", "Ước lượng chính", "`G6_a.json`"],
            ["Độ nhạy: hai chu kỳ đầu", "Hiệu trung bình, mmHg", uoc, "-5,11–1,81", "0,338", y, nguon]]


@pytest.mark.parametrize("y, loi", [
    ("Ước lượng gộp ổn định khi bớt một chu kỳ — kết luận không phụ thuộc chu kỳ cuối", True),
    ("Liên quan còn khi loại nhóm nguy cơ cao", True),
    ("Không đổi chiều khi bớt một chu kỳ", False),
    ("Khoảng tin cậy nay chứa 0: kết quả chính chưa vững ở điểm này", False),
    ("Cùng phép tính trên hai chu kỳ đầu", False)])
def test_o_y_nghia_khong_noi_vung_khi_so_da_doi(y, loi):
    assert bool(DG.kiem_loi_vung("", _bang(y), KHAC)) is loi


def test_dong_bang_ghep_dung_tep_va_dung_tri_so():
    y = "Ước lượng ổn định"
    assert DG.kiem_loi_vung("", _bang(y, nguon="`G6_DN_de_analysis_summary.json`"), KHAC) == []
    assert DG.kiem_loi_vung("", _bang(y, uoc="-2,41"), KHAC) == []  # cặp so sánh khác trong cùng tệp
    assert DG.kiem_loi_vung("", _bang(y), []) == []


def test_loi_van_noi_vung_o_do_nhay():
    van = "Kết quả ổn định qua các phân tích độ nhạy. Huyết áp ổn định là tiêu chuẩn chọn."
    assert len(DG.loi_vung_viet_sai(van, KHAC)) == 1 and DG.loi_vung_viet_sai(van, []) == []
    ngoai_le = "Kết quả giữ nguyên ở các phân tích độ nhạy, trừ khi chỉ dùng hai chu kỳ đầu."
    assert DG.loi_vung_viet_sai(ngoai_le, KHAC) == []


def test_bo_kiem_ban_dien_giai_goi_chot(tmp_path, monkeypatch):
    """Cổng G6 và agent diễn giải cùng gọi `kiem()` ⇒ chốt phải nằm trong đó, không đứng riêng."""
    ban = BAN.replace("Cần thử nghiệm ngẫu nhiên để kiểm chứng.", "Kết quả ổn định qua các phân tích độ nhạy.")
    out = _de_tai_dien_giai(tmp_path, ban)
    monkeypatch.setattr(DG, "do_nhay_khac_ket_luan", lambda s, d: KHAC)
    assert [x for x in DG.kiem(STUDY, out, "cohort") if "trái với số" in x and "DN_hai" in x]
    monkeypatch.setattr(DG, "do_nhay_khac_ket_luan", lambda s, d: [])
    assert not [x for x in DG.kiem(STUDY, out, "cohort") if "trái với số" in x]


def _de_tai(tmp_path: Path, monkeypatch, *pt: dict) -> Path:
    (tmp_path / G7.TEP_SAP_KET_QUA_G6).write_text(json.dumps({"phan_tich": list(pt)}), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7, "_phan_tich_dac_ta_g7", lambda d: [])
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda d, s: {})
    return tmp_path


def test_ban_thao_neu_yeu_to_nao_cua_giai_thua_doi_ket_luan(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, monkeypatch, _gt("MT1", "chinh", (-3.42, -6.34, -0.51), (-2.41, -5.34, 0.52)),
                _gt("DN_de", "do_nhay", (-2.27, -5.46, 0.92), (-2.41, -5.6, 0.78)))
    cau = "".join(G7.cau_doi_chieu_do_nhay_g7(d, DE_TAI, {}))
    assert "1/1 phân tích độ nhạy" in cau and "chỉ người theo đúng đề cương (yếu tố A), MD = -2,27" in cau
    assert "phân tích chính cho MD = -3,42 (95% CI -6,34 đến -0,51)" in cau
    assert "1/1 phân tích độ nhạy" in "".join(G7.han_che_do_nhay_g7(d, DE_TAI))


def test_nhac_chu_do_nhay_chua_phai_da_ban(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, monkeypatch, N1_CHINH, N1_DE, N1_HAI)
    assert G7.han_che_do_nhay_g7(d, DE_TAI, "Phân tích theo SAP đã khoá, kèm hai phân tích độ nhạy.")
    assert G7.han_che_do_nhay_g7(d, DE_TAI, "Ở độ nhạy chỉ hai chu kỳ đầu, KTC chứa 0.") == []


@pytest.mark.parametrize("tom_tat, ban_luan", [
    ("Kết quả ổn định qua các phân tích độ nhạy.", "Bàn."),
    ("Tóm tắt.", "Điểm mạnh: kết quả vững ở mọi phân tích độ nhạy.")])
def test_cong_g7_doc_tom_tat_va_ca_ban_luan(tmp_path, monkeypatch, tom_tat, ban_luan):
    monkeypatch.setattr(DG, "do_nhay_khac_ket_luan", lambda s, d: KHAC)
    van = (f"## TÓM TẮT\n\n{tom_tat}\n\n## I. GIỚI THIỆU\n\nMở đầu.\n\n## IV. BÀN LUẬN\n\n{ban_luan}\n\n"
           "## V. KẾT LUẬN\n\nHết.\n")
    r = G7Q.cham_chong_spin(van, tmp_path, DE_TAI, {}, "cohort")
    assert r["status"] == "BLOCK" and "DN_hai" in r["evidence"]
    monkeypatch.setattr(DG, "do_nhay_khac_ket_luan", lambda s, d: [])
    assert "DN_hai" not in G7Q.cham_chong_spin(van, tmp_path, DE_TAI, {}, "cohort")["evidence"]


# ── người đã tuyển mà không được phân tích ───────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("cau, itt", [
    ("Mọi người được ngẫu nhiên hoá, phân tích theo nhóm điều trị được phân bổ (ITT) bất kể tuân thủ", True),
    ("Tất cả người tham gia đã được phân bổ ngẫu nhiên, theo nhóm được phân", True),
    ("ITT. Mọi người được ngẫu nhiên hoá", True),
    ("Mọi người được ngẫu nhiên hoá và có ít nhất một lần đo", False),
    ("Người có hiệu B − A ở mọi chu kỳ đã định", False)])
def test_nhan_ra_y_dinh_dieu_tri_du_khong_mo_dau_bang_itt(cau, itt):
    """Thử nghiệm giai thừa: 60/736 người vắng mặt mà bài ghi «không có thay đổi nào so với đề cương»."""
    assert bool(G7._ITT_SAP.match(cau) and not G7._ITT_SUA_DOI.match(cau)) is itt


def _luong(n_cuoi: int, che: bool = False) -> dict:
    hop = [("Đánh giá đủ tiêu chuẩn", 62), ("Tuyển vào loạt thử nghiệm", 48), ("Đưa vào phân tích", n_cuoi)]
    return {"nhanh": {"": [{"buoc": b, "n": "< 5" if che and i == 1 else n, "loai": "chinh", "ly_do": []}
                           for i, (b, n) in enumerate(hop)]}}


def test_han_che_noi_ve_nguoi_da_tuyen_ma_khong_phan_tich(tmp_path, monkeypatch):
    monkeypatch.setattr(G7, "lech_quan_the_itt_g7", lambda *a: None)
    monkeypatch.setattr(G7, "_so_do_luong_goc_g7", lambda *a: _luong(33))
    monkeypatch.setattr(G7, "doc_so_do_luong_g7", lambda *a: _luong(33))
    cau = G7.han_che_hao_hut_g7(tmp_path, DE_TAI)
    assert len(cau) == 1 and cau[0].startswith("15 trong 48 người đã tuyển vào (31,2%)")
    assert G7.han_che_hao_hut_g7(tmp_path, DE_TAI, "Tỷ lệ bỏ cuộc cao có thể làm lệch ước lượng.") == []
    # ô nhỏ bị che ở bản thảo ⇒ không nêu số (người đọc trừ ra được)
    monkeypatch.setattr(G7, "doc_so_do_luong_g7", lambda *a: _luong(33, che=True))
    assert G7.han_che_hao_hut_g7(tmp_path, DE_TAI)[0].startswith("Một số người đã tuyển vào không có trong")
    monkeypatch.setattr(G7, "_so_do_luong_goc_g7", lambda *a: _luong(48))
    assert G7.han_che_hao_hut_g7(tmp_path, DE_TAI) == []


def test_thu_nghiem_theo_y_dinh_dieu_tri_khong_nhac_hai_lan(tmp_path, monkeypatch):
    monkeypatch.setattr(G7, "lech_quan_the_itt_g7", lambda *a: {"ngoai": 15})
    monkeypatch.setattr(G7, "_so_do_luong_goc_g7", lambda *a: _luong(33))
    monkeypatch.setattr(G7, "doc_so_do_luong_g7", lambda *a: _luong(33))
    assert G7.han_che_hao_hut_g7(tmp_path, DE_TAI) == []


def test_ma_phan_tich_khong_lot_vao_ban_nop(tmp_path):
    (tmp_path / "G6_SAP_ket_qua.json").write_text(
        json.dumps({"phan_tich": [{"id": "DN_hai"}, {"id": "chinh"}]}), encoding="utf-8", newline="\n")
    ma = BN._ma_phan_tich(tmp_path)
    assert ma == ["DN_hai"] and BN._ma_phan_tich(tmp_path / "khong_co") == []
    van = "Phân tích DN_hai cho kết quả.\n![Hình 1](bieu-bang/DN_hai.png)\nPhân tích chính.\n"
    assert BN.chu_cua_he_con_lai(van, ma) == ["Phân tích DN_hai cho kết quả."]
    assert BN.chu_cua_he_con_lai(van) == []
