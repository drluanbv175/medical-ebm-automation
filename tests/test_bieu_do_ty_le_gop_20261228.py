"""Biểu đồ gộp các phân tích một tỷ lệ ở bước vẽ kết quả G6 (28/12/2026).

Đề cương của đề tài cắt ngang hứa biểu đồ tỷ lệ các chỉ số chính của từng mục tiêu và biểu đồ tỷ lệ theo nhóm nhỏ;
mỗi cột, mỗi nhóm lại là một phân tích riêng chỉ có một tỷ lệ nên bước vẽ bỏ qua từng cái và các biểu đồ đó không bao
giờ ra. Số liệu ở đây dựng riêng cho kiểm thử."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import bieu_do_mo_ta as MT  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
from bieu_do_chung import LoiBieuDo  # noqa: E402

MA = "ZZTHU"
TU_DIEN = [("dat", "Đạt đích điều trị"), ("kham_mat", "Được khám đáy mắt"), ("dung_a", "Đang dùng thuốc A"),
           ("dung_b", "Đang dùng thuốc B")]
NHOM = [("NC1", "Tỷ lệ dat — khu khám A; nhóm dưới 30 người chỉ báo số đếm", 60, 100, {}),
        ("NC2", "Tỷ lệ dat — khu khám B; nhóm dưới 30 người chỉ báo số đếm", 20, 80, {}),
        ("NC3", "Tỷ lệ dat — khu khám C; nhóm dưới 30 người chỉ báo số đếm", 9, 22, {"chi_dem": True})]


def _ghi(p: Path, noi_dung: dict) -> None:
    p.write_text(json.dumps(noi_dung), encoding="utf-8", newline="\n")


def _wilson(k: int, n: int) -> list:
    return [round(v, 6) for v in MT.ktc_ty_le(k, n, "wilson")]


def _tom_tat(cot: str, k: int, n: int, **them) -> dict:
    r = {"cot": cot, "n": n, "so_su_kien": k, "ty_le": round(k / n, 6), "CI_95_wilson_doc_lap": _wilson(k, n)}
    if them.get("chi_dem"):
        r |= {"ty_le": None}
        r.pop("CI_95_wilson_doc_lap")
    return {"ty_le": [r | them]}


@pytest.fixture()
def de_tai(tmp_path):
    """Thư mục đề tài cắt ngang: hai mục tiêu, mỗi mục tiêu hai tỷ lệ, ba nhóm nhỏ của kết cục chính."""
    d = tmp_path / MA
    d.mkdir()
    _ghi(d / "study_meta.json", {"gate_params": {"G1": {
        "design": "cross_sectional", "objectives": ["Xác định tỷ lệ đạt đích điều trị", "Mô tả việc dùng thuốc"]}}})
    with (d / "_bo-bien-rieng.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Variable / Field Name", "Form Name", "Field Type", "Field Label",
                    "Choices, Calculations, OR Slider Labels"])
        w.writerows([[ten, "phieu", "radio", nhan, "1, Có | 0, Không"] for ten, nhan in TU_DIEN])
    with (d / "_ma-tran-muc-tieu-bien.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["muc_tieu", "khai_niem", "vai_tro", "bien", "kieu", "cau_hoi", "cong_cu", "phan_tich_sap",
                    "ghi_chu"])
        w.writerows([["1", "tỷ lệ đạt đích điều trị", "ket_cuc_chinh", "dat", "nhi_phan", "", "", "", ""],
                     ["1", "tỷ lệ được khám đáy mắt", "ket_cuc_phu", "kham_mat", "nhi_phan", "", "", "", ""],
                     ["2", "đang dùng thuốc A", "ket_cuc_phu", "dung_a", "nhi_phan", "", "", "", ""],
                     ["2", "đang dùng thuốc B", "ket_cuc_phu", "dung_b", "nhi_phan", "", "", "", ""]])
    pt = [{"id": "CHINH", "vai": "chinh", "mo_ta": "Tỷ lệ đạt đích", "tham_so": {"ty_le": ["dat"]}},
          {"id": "MAT", "vai": "phu", "mo_ta": "Tỷ lệ khám mắt", "tham_so": {"ty_le": ["kham_mat"]}},
          {"id": "A", "vai": "phu", "mo_ta": "Tỷ lệ dùng A", "tham_so": {"ty_le": ["dung_a"]}},
          {"id": "B", "vai": "phu", "mo_ta": "Tỷ lệ dùng B", "tham_so": {"ty_le": ["dung_b"]}},
          *({"id": i, "vai": "nhom_con", "mo_ta": m, "tham_so": {"ty_le": ["dat"], "loc": "x == 1"}}
            for i, m, *_ in NHOM),
          {"id": "DN", "vai": "do_nhay", "mo_ta": "ĐN1 — kết cục chính, định nghĩa rộng",
           "tham_so": {"ty_le": ["dat"]}}]
    _ghi(d / "G6_DAC_TA_SAP.json", {"phan_tich": pt})
    so = {"CHINH": _tom_tat("dat", 89, 202), "MAT": _tom_tat("kham_mat", 50, 202, CI_95=[0.17, 0.35]),
          "A": _tom_tat("dung_a", 30, 60), "B": _tom_tat("dung_b", 12, 40), "DN": _tom_tat("dat", 101, 202),
          **{i: _tom_tat("dat", k, n, **t) for i, _m, k, n, t in NHOM}}
    cm = {"phan_tich": [{"id": p["id"], "vai": p["vai"], "trang_thai": "DA_CHAY", "mo_ta": p["mo_ta"],
                         "gate": f"G6_{p['id']}"} for p in pt]}
    for ma, tom in so.items():
        _ghi(d / f"G6_{ma}_analysis_summary.json", tom)
    return d, pt, cm, so


def _gop(d, cm, ngon_ngu="vi"):
    (d / "bieu-bang").mkdir(exist_ok=True)
    return HG._bieu_do_ty_le_gop(MA, d, d / "bieu-bang", cm, ngon_ngu)


def _so_lieu(d, h):
    return json.loads((d / h["tep"]).with_suffix(".json").read_text(encoding="utf-8"))


def test_ra_du_bieu_do_de_cuong_da_hua(de_tai):
    """Mỗi biểu đồ tỷ lệ của khung đề cương có một hình thật cùng tên."""
    d, _pt, cm, _so = de_tai
    ra, trong = _gop(d, cm)
    hua = [kh.ten for m in KBB.dung_khung(KBB.nap_ngu_canh(d, MA)) for kh in m.khung if kh.loai == "bieu_do"]
    assert len(hua) == 3 and [h["mo_ta"] for h in ra] == hua
    assert all(h["trang_thai"] == "DA_VE" and (d / h["tep"]).is_file() for h in ra)
    assert set(trong) == {"CHINH", "MAT", "A", "B", "NC1", "NC2", "NC3"}  # phân tích độ nhạy không vào biểu đồ


def test_so_tren_bieu_do_muc_tieu_chep_tu_bang_ket_qua(de_tai):
    """Số người, tỷ lệ, khoảng tin cậy đúng bằng tệp tóm tắt; có khoảng tính theo cụm thì dùng khoảng đó như bảng."""
    d, _pt, cm, _so = de_tai
    ra, _ = _gop(d, cm)
    mot = _so_lieu(d, ra[0])
    assert mot["loai"] == "cot_ktc"
    assert list(mot["nhom"]) == ["Tỷ lệ đạt đích điều trị", "Tỷ lệ được khám đáy mắt"]
    dau, sau = mot["nhom"].values()
    assert (dau["k"], dau["n"]) == (89, 202) and [dau["duoi"], dau["tren"]] == _wilson(89, 202)
    assert (sau["k"], sau["n"], sau["duoi"], sau["tren"]) == (50, 202, 0.17, 0.35)
    assert [v["n"] for v in _so_lieu(d, ra[1])["nhom"].values()] == [60, 40]


def test_bieu_do_nhom_nho_co_hang_chung_va_giu_nhom_it_nguoi(de_tai):
    """Nhóm dưới mức mẫu số định trước vẫn có hàng, chỉ in số người; hàng «Chung» là phân tích chính."""
    d, _pt, cm, _so = de_tai
    ra, _ = _gop(d, cm)
    dong = _so_lieu(d, ra[2])["dong"]
    assert [x["nhan"] for x in dong] == ["Khu khám A", "Khu khám B", "Khu khám C", "Chung"]
    assert dong[0]["ty_le"] == 0.6 and [dong[0]["duoi"], dong[0]["tren"]] == _wilson(60, 100)
    assert (dong[2]["k"], dong[2]["n"], dong[2]["chi_dem"]) == (9, 22, True) and "ty_le" not in dong[2]
    assert dong[3]["chung"] is True and (dong[3]["k"], dong[3]["n"]) == (89, 202)


def test_con_mot_ty_le_thi_noi_ly_do_khong_ve(de_tai):
    """Một trong hai chỉ số có mẫu số nhỏ: không vẽ biểu đồ một cột, nêu số người của chỉ số kia."""
    d, _pt, cm, _so = de_tai
    _ghi(d / "G6_A_analysis_summary.json", _tom_tat("dung_a", 3, 4, chi_dem=True))
    ra, trong = _gop(d, cm)
    assert [h["trang_thai"] for h in ra] == ["DA_VE", "KHONG_CAN", "DA_VE"]
    assert "3/4 người" in ra[1]["ly_do"] and "B" not in trong


def test_phan_tich_chua_chay_khong_vao_bieu_do(de_tai):
    d, _pt, cm, _so = de_tai
    for x in cm["phan_tich"]:
        if x["id"] in ("MAT", "NC2"):
            x["trang_thai"] = "LOI"
    ra, trong = _gop(d, cm)
    assert "MAT" not in trong and "NC2" not in trong and "CHINH" not in trong
    assert [h["loai"] for h in ra if h["trang_thai"] == "DA_VE"] == ["cot-ktc", "nhom-nho"]


def test_de_tai_khong_co_khung_thi_khong_ve_va_khong_loi(tmp_path):
    d = tmp_path / MA
    d.mkdir()
    _ghi(d / "G6_CHINH_analysis_summary.json", _tom_tat("dat", 5, 10))
    cm = {"phan_tich": [{"id": "CHINH", "vai": "chinh", "trang_thai": "DA_CHAY", "gate": "G6_CHINH"}]}
    assert _gop(d, cm) == ([], {})


def test_sinh_khong_lap_lai_cot_don_cua_phan_tich_chinh(de_tai):
    """Phân tích chính đã có trong biểu đồ mục tiêu thì không vẽ thêm hình một cột; hình bắt buộc của chuẩn vẫn đủ."""
    d, pt, cm, _so = de_tai

    def nap(*_a, **_k):
        raise AssertionError("mọi tỷ lệ đã có ở biểu đồ gộp, không cần đọc dữ liệu")

    kq = HG.sinh(MA, d, [p for p in pt if p["id"] != "DN"], cm, "cross_sectional", nap=nap)
    chinh = [h for h in kq["hinh"] if h.get("id") == "CHINH"]
    assert [h["trang_thai"] for h in chinh] == ["KHONG_CAN"] and "Mục tiêu 1" in chinh[0]["ly_do"]
    assert kq["dem"]["LOI"] == 0 and "cot_ktc" not in kq["kiem_danh_muc"]["thieu_bat_buoc"]
    assert len(kq["kiem_danh_muc"]["da_co"]["cot_ktc"]) == 2 and kq["kiem_danh_muc"]["da_co"]["nhom_nho"]


def test_khung_hong_thi_tung_phan_tich_van_co_hinh(de_tai, monkeypatch):
    """Khung đề cương lỗi: ghi lỗi, phân tích chính vẫn vẽ hình của nó."""
    import pandas as pd

    d, pt, cm, _so = de_tai
    monkeypatch.setattr(KBB, "dung_khung", lambda _nc: (_ for _ in ()).throw(ValueError("khung hỏng")))
    kq = HG.sinh(MA, d, pt[:1], cm, "cross_sectional", nap=lambda *_a: pd.DataFrame({"dat": [0, 1, 1, 0]}))
    assert [(h["id"], h["trang_thai"]) for h in kq["hinh"][:2]] == [("G6", "LOI"), ("CHINH", "DA_VE")]


@pytest.mark.parametrize("sai, loi", [
    ({"nhan": "A", "k": 1, "n": 2, "ty_le": 0.5, "duoi": 0.6, "tren": 0.9}, "0 ≤ dưới"),
    ({"nhan": "A", "k": 1, "n": 2}, "chưa có tỷ lệ")])
def test_ve_ty_le_nhom_tu_choi_so_khong_hop_le(tmp_path, sai, loi):
    with pytest.raises(LoiBieuDo, match=loi):
        MT.ve_ty_le_nhom([sai], tmp_path / "h")


def test_bang_chi_muc_khong_lam_tron_hai_lan():
    """115/205: cận dưới 49,2538% phải in «49,3» như biểu đồ và bài; trước đây chỉ mục in «49,2»."""
    import chay_sap_g6 as CS

    tom = {"n_total": 205, "ty_le": [{"cot": "dat", "n": 205, "so_su_kien": 115, "ty_le": 0.560976,
                                      "CI_95_wilson_doc_lap": [0.492538, 0.62717]}]}
    assert "49,3–62,7" in CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong(tom)).replace(".", ",")
