"""Biến thể ĐỒNG THUẬN CHUYÊN GIA DELPHI — consensus_delphi (16/12/2026, phạm vi mọi loại nghiên cứu, loại 4/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «đồng thuận Delphi» (ACCORD 2024, Gattrell 2024, PMID 38261576)
là loại chưa có đường trong chuỗi G0–G10. Biến thể chạy trên mã chuỗi cắt ngang nhưng đơn vị phân tích là MỤC do hội
đồng chọn có chủ đích chấm qua các vòng: bộ máy suy luận của mã chuỗi (tỷ lệ + KTC Wilson, hồi quy) sai đối tượng ⇒ bộ
máy riêng `mo_hinh_delphi` chỉ MÔ TẢ (phần trăm chấm 7–9 và 1–3, trung vị, tứ phân vị) và phân loại theo định nghĩa
đồng thuận định trước (Diamond 2014, PMID 24581294). Mỗi test khoá một hành vi:

  · sổ biến thể: ACCORD 2024 là chuẩn báo cáo, bí danh, nhóm đặt chỗ, lời khai tác giả R1/R2/R5/D2;
  · G3: bộ tính số MỜI từ số phản hồi tối thiểu ở vòng cuối (Akins 2005, PMID 16321161); từ chối tham số sai;
  · K17/K18: ACCORD THAY STROBE (và RECORD, CROSS) của mã chuỗi cắt ngang; 35 mục, chặn được;
  · bộ máy G6: phản hồi từng vòng, phân loại từng mục đúng ngưỡng; từ chối điểm ngoài 1–9, ngưỡng ≤ 0,5, cột lệch vòng;
  · G6 ghép cột mục × vòng từ ma trận (vai «lan_do» + kết cục) và số vòng/ngưỡng/số mời từ G1;
  · hợp đồng SAP §4 «Delphi» ⇒ họ «delphi» độc quyền; script phải gọi `dong_thuan_delphi(`;
  · bảng diễn giải G6.5: «—» ở cột KTC được nhận cho biến thể consensus_delphi;
  · G7: bảng phản hồi từng vòng + từng mục (chép nguyên văn tóm tắt G6, không KTC) và khối ACCORD (§3e, lời khai);
  · guardrail R6 ⚪ cho «Phân tích chính: Đồng thuận chuyên gia Delphi»;
  · kịch bản giả lập `cat_ngang_delphi`: dữ liệu tất định, logic nhánh cột vòng sau, sơ đồ luồng mời → phân tích.
"""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import bieu_do_delphi as BDD  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import dien_giai_ket_qua as DG  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as GLT  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import mo_hinh_delphi as MDP  # noqa: E402
import phan_tich_thiet_ke_dac_thu as PT  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import tieu_chi_chuan_de_cuong as TCC  # noqa: E402

DP = "consensus_delphi"
KB = BTK.kich_ban_kho()["cat_ngang_delphi"]
KHOI = KB["pi"]["G1"]["bien_the_thiet_ke"]


def _meta(khoi: dict | None = None) -> dict:
    return {"gate_params": {"G1": {"design": "cross_sectional", BT.KHOA_G1: khoi if khoi is not None else KHOI}}}


# ═══════════════════════════════════ sổ biến thể
def test_so_bien_the_delphi_chuan_accord_va_nhom_dat_cho():
    bt = BT.BIEN_THE[DP]
    assert bt["ma_chuoi"] == ("cross_sectional",) and bt["co_mau"] == "rieng"
    assert [c[0] for c in bt["chuan_bao_cao"]] == ["ACCORD 2024"] and bt["chuan_bao_cao"][0][2] == "38261576"
    assert bt["muc_tai_tong_quan"] == ("ly_do_dong_thuan",) and bt["muc_tai_cau_hoi"] == ("muc_dich_pham_vi",)
    assert bt["muc_tieu_chuan_chon"] == ("tieu_chi_thanh_vien",) and bt["muc_tai_dao_duc"] == ("to_chuc_bao_tro",)
    assert [(k, c) for k, _n, c in bt["bao_cao_tac_gia"]] == [
        ("thoi_gian_thuc_hien", "ket_qua"), ("sai_lech_de_cuong", "ket_qua"), ("muc_sua_bo", "ket_qua"),
        ("doi_chieu_y_van", "ban_luan_ap_dung")]
    assert bt["thiet_ke_hinh"] == "delphi" and len(bt["muc"]) == 20


@pytest.mark.parametrize("pin", ["consensus_delphi", "delphi", "dong_thuan_delphi", "ACCORD"])
def test_bi_danh_delphi(pin):
    assert BT.goi_y_tu_pin(pin) == (DP, "cross_sectional")


def test_khoi_kich_ban_dat_va_thieu_muc_accord_thi_bao():
    assert BT.kiem(_meta()) == []
    for khoa in ("dinh_nghia_dong_thuan", "an_danh"):
        loi = BT.kiem(_meta({x: v for x, v in KHOI.items() if x != khoa}))
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


# ═══════════════════════════════════ G3
def test_bo_tinh_g3_delphi_so_moi_tu_so_phan_hoi_vong_cuoi():
    ts = {"n_toi_thieu": 23, "so_vong": 3, "p_phan_hoi": 0.8, "ty_le_giu": 0.9, "nguong_dong_thuan": 0.75}
    kq = CMB.tinh(DP, ts)
    assert kq["loi"] == [] and kq["ket_qua"]["n"] == 23 and kq["ket_qua"]["n_moi"] == 36
    assert kq["ket_qua"]["con_lai"] == pytest.approx(0.648) and kq["ket_qua"]["ky_vong_vong"] == [28, 25, 23]
    assert kq["can_co"] == ["36 chuyên gia được mời", "23 người phản hồi ở vòng cuối"]
    assert any("< 36" in x for x in CMB.tinh(DP, {**ts, "n_moi": 30})["loi"])  # khai mời ít hơn bộ tính ⇒ báo
    assert CMB.tinh(DP, {**ts, "n_moi": 40})["loi"] == []
    for xau in ({"nguong_dong_thuan": 0.5}, {"so_vong": 1}, {"p_phan_hoi": 0}, {"n_toi_thieu": 3}):
        assert CMB.tinh(DP, {**ts, **xau})["loi"], xau


def test_quy_tac_delphi_doc_tu_g1_chi_khi_bien_the_delphi():
    assert BT.quy_tac_delphi(_meta()) == {"so_vong": 3, "nguong": 0.75, "n_moi": 36}
    assert BT.quy_tac_delphi({"gate_params": {"G1": {"design": "cross_sectional"}}}) is None
    assert BT.quy_tac_delphi(_meta({**KHOI, "ma": "case_report"})) is None


# ═══════════════════════════════════ K17 / K18
def test_k17_k18_accord_thay_strobe_cua_ma_chuoi_cat_ngang():
    ds = [c for c, _ in K.chuan_ap_dung("cross_sectional", "", DP)]
    assert "ACCORD 2024" in ds and "STROBE 2007" not in ds
    ban = [c for c, _ in TBT.chuan_ap_dung_ban_thao("cross_sectional", "", bien_the=DP)]
    assert "ACCORD 2024" in ban and "STROBE 2007" not in ban
    assert TBT.THAY_BAI_BAO_BOI_BIEN_THE["ACCORD 2024"] == ("STROBE 2007", "RECORD 2015", "CROSS 2021")
    muc = TCC.danh_sach_muc_them("ACCORD 2024") or []
    assert len(muc) == 35 and all(m.chan for m in muc)  # Bảng 4 Gattrell 2024: T1, I1–I3, M1–M21, R1–R5, D1–D2, O1–O3
    assert {m.ma for m in muc if m.ap_dung_khi} == {"I3", "M7"}  # hai mục có điều kiện


# ═══════════════════════════════════ bộ máy G6
#: 5 thành viên, 2 mục × 2 vòng; thành viên 5 bỏ vòng 2
HANG = [{"a1": 8, "a2": 9, "b1": 2, "b2": 1}, {"a1": 7, "a2": 8, "b1": 3, "b2": 2},
        {"a1": 5, "a2": 7, "b1": 5, "b2": 3}, {"a1": 9, "a2": 9, "b1": 1, "b2": 4},
        {"a1": 2, "a2": "", "b1": 6, "b2": ""}]
COT = ["a1", "a2", "b1", "b2"]


def test_mo_hinh_delphi_phan_hoi_va_phan_loai_dung_so():
    kq = MDP.phan_tich(HANG, COT, 2, 0.75, 6)
    assert [(v["n_phan_hoi"], v["giu_lai"]) for v in kq["vong"]] == [(5, None), (4, 4)]
    assert kq["vong"][1]["ty_le_phan_hoi"] == pytest.approx(4 / 6)
    a, b = kq["muc"]
    assert a["vong"][0]["p_dong_y"] == pytest.approx(3 / 5) and a["vong"][0]["trang_thai"] == "chua_dong_thuan"
    assert a["vong"][1]["p_dong_y"] == 1.0 and a["trang_thai_cuoi"] == "dua_vao" and a["vong_on_dinh"] == 2
    assert a["vong"][1]["trung_vi"] == 8.5 and b["vong"][1]["p_loai"] == 0.75 and b["trang_thai_cuoi"] == "loai"
    assert (kq["so_dua_vao"], kq["so_loai"], kq["so_chua_dong_thuan"], kq["so_doi_trang_thai_cuoi"]) == (1, 1, 0, 2)
    so = MDP.so_doi_chieu(kq)
    assert set(MDP.ten_khoa_doi_chieu({"cot_muc": COT, "so_vong": 2})) == set(so)
    assert "library(" not in MDP.kich_ban_r({"cot_muc": COT, "so_vong": 2, "nguong_dong_thuan": 0.75})  # base R


def test_vong_on_dinh_dem_lui_qua_nhieu_vong():
    """Vòng ổn định = vòng SỚM NHẤT mà trạng thái đã bằng trạng thái cuối và giữ tới cuối (đếm lùi qua mọi vòng).

    Mục x đồng thuận đưa vào từ vòng 1 ⇒ 1; mục y chỉ đạt từ vòng 2 ⇒ 2; mục z đổi ở vòng 3 ⇒ 3. Dữ liệu chỉ
    2 vòng không phân biệt «đếm lùi» với «luôn lấy vòng cuối» (đột biến DP-ENGINE-ON-DINH sống sót 16/12).
    """
    cot = ["x1", "x2", "x3", "y1", "y2", "y3", "z1", "z2", "z3"]
    hang = [{"x1": 8, "x2": 9, "x3": 9, "y1": 5, "y2": 8, "y3": 8, "z1": 8, "z2": 8, "z3": 2},
            {"x1": 9, "x2": 8, "x3": 8, "y1": 4, "y2": 9, "y3": 9, "z1": 9, "z2": 9, "z3": 1},
            {"x1": 7, "x2": 9, "x3": 9, "y1": 8, "y2": 7, "y3": 8, "z1": 7, "z2": 8, "z3": 3},
            {"x1": 8, "x2": 7, "x3": 8, "y1": 2, "y2": 8, "y3": 9, "z1": 8, "z2": 7, "z3": 2}]
    kq = MDP.phan_tich(hang, cot, 3, 0.75, 4)
    x, y, z = kq["muc"]
    assert [v["trang_thai"] for v in x["vong"]] == ["dua_vao"] * 3 and x["vong_on_dinh"] == 1
    assert [v["trang_thai"] for v in y["vong"]] == ["chua_dong_thuan", "dua_vao", "dua_vao"]
    assert y["vong_on_dinh"] == 2
    assert z["trang_thai_cuoi"] == "loai" and z["vong_on_dinh"] == 3


def test_cu_phap_spss_delphi_goi_dong_ngan_cho_hoi_dong_lon():
    """Đo 16/12/2026 trên IBM SPSS thật (lượt trọn vòng 12 mục × 3 vòng): dòng AGGREGATE/VARSTOCASES vài nghìn byte ⇒
    «Cannot complete this action while the syntax is incomplete» (R vẫn khớp). Mọi dòng cú pháp phải ≤ 1024 byte."""
    cot = [f"m{j:02d}_v{r}" for j in range(1, 31) for r in (1, 2, 3)]
    ts = {"cot_muc": cot, "so_vong": 3, "nguong_dong_thuan": 0.75}
    than = MDP.kich_ban_spss(ts, "/tmp/kq.csv")
    dong = [x for lenh in than for x in lenh.split("\n")]
    assert max(len(x.encode("utf-8")) for x in dong) <= 1024
    van = "\n".join(than)
    assert "/n_30_3=NU(m30_v3)" in van and "tv_30_3" in van and "/INDEX=khoa(gia_tri)." in van
    dau = PT.kich_ban_spss("delphi", ts, Path("/tmp/dl.csv"), Path("/tmp/kq.csv"))
    assert max(len(x.encode("utf-8")) for x in dau.splitlines()) <= 1024 and "m30_v3 F8.0." in dau


@pytest.mark.parametrize("hang,cot,so_vong,nguong,n_moi,thong_diep", [
    ([{**HANG[0], "a1": 10}], COT, 2, 0.75, None, "1–9"),
    ([{**HANG[0], "a1": 7.5}], COT, 2, 0.75, None, "1–9"),
    (HANG, COT, 2, 0.5, None, "0,5; 1"),
    (HANG, COT, 1, 0.75, None, "2 vòng"),
    (HANG, ["a1", "a2", "b1"], 2, 0.75, None, "chia hết"),
    (HANG, ["a1", "a2", "a1", "b2"], 2, 0.75, None, "trùng"),
    (HANG, COT, 2, 0.75, 4, "được mời"),
    ([{**r, "b2": ""} for r in HANG], COT, 2, 0.75, None, "không có điểm"),
])
def test_mo_hinh_delphi_tu_choi(hang, cot, so_vong, nguong, n_moi, thong_diep):
    with pytest.raises(MDP.TuChoi, match=thong_diep):
        MDP.phan_tich(hang, cot, so_vong, nguong, n_moi)


def test_g6_ghep_cot_muc_vong_tu_ma_tran_va_quy_tac_tu_g1():
    lan = {f"m{j:02d}_v3": [f"m{j:02d}_v1", f"m{j:02d}_v2"] for j in (1, 2)}
    v = {"vai_tro_ma_tran": {"ket_cuc": "m01_v3", "lan_do": lan, "ket_cuc_phu": ["m02_v3"]},
         "all_vars": [f"m{j:02d}_v{r}" for j in (1, 2) for r in (1, 2, 3)]}
    assert G6.ap_delphi(v, _meta()) is None
    assert v["dp_cot"] == ["m01_v1", "m01_v2", "m01_v3", "m02_v1", "m02_v2", "m02_v3"]
    assert (v["dp_vong"], v["dp_nguong"], v["dp_moi"], v["outcome"]) == (3, 0.75, 36, "m01_v3")
    # mục phụ thiếu một vòng ⇒ DỪNG; số vòng G1 lệch ma trận ⇒ DỪNG; không có vai lan_do ⇒ DỪNG
    thieu = json.loads(json.dumps(v))
    thieu["vai_tro_ma_tran"]["lan_do"]["m02_v3"] = ["m02_v2"]
    assert "đủ một cột cho mỗi vòng" in (G6.ap_delphi(thieu, _meta()) or "")
    lech = {**KHOI, "co_mau": {**KHOI["co_mau"], "tham_so": {**KHOI["co_mau"]["tham_so"], "so_vong": 2}}}
    assert "sửa một trong hai" in (G6.ap_delphi(json.loads(json.dumps(v)), _meta(lech)) or "")
    assert "vai ma trận" in (G6.ap_delphi({"vai_tro_ma_tran": {"ket_cuc": "m01_v3"}}, _meta()) or "")


def test_hop_dong_sap_ho_delphi_doc_quyen_va_script_phai_goi_dong_thuan_delphi():
    sap4 = BT.BIEN_THE[DP]["phuong_phap_sap4"]
    assert HD.ho_mo_hinh(sap4) == {"delphi"}
    assert HD.ho_mo_hinh("Tỷ lệ hiện mắc kèm KTC 95% Wilson") != {"delphi"}
    assert G6Q._ho_mo_hinh_script("kq <- dong_thuan_delphi(df, nhom)\n") == ["delphi"]
    assert "delphi" not in G6Q._ho_mo_hinh_script("binom.test(1, 1)\n")
    assert "dong_thuan_delphi <- function" in G6.HAM_R_DELPHI


# ═══════════════════════════════════ bảng diễn giải G6.5
def _bang(ktc: str) -> list:
    return [list(DG.COT_BANG_CHINH), ["Tiêu chí 1", "%", "92,0", ktc, "—", "Đưa vào", "G6_ket_qua.json"]]


@pytest.mark.parametrize("ma,nhan", [("consensus_delphi", True), ("case_series", False), ("", False)])
def test_dien_giai_ktc_gach_chi_nhan_cho_delphi(tmp_path, ma, nhan):
    meta = json.dumps(_meta({"ma": ma} if ma else {}))
    (tmp_path / "study_meta.json").write_text(meta, encoding="utf-8", newline="\n")
    (tmp_path / "G6_ket_qua.json").write_text('{"p": 92.0}', encoding="utf-8", newline="\n")
    ra: list = []
    DG._kiem_bang_chinh(tmp_path, _bang("—"), ra)
    assert (not any("phải ghi hai cận" in x for x in ra)) is nhan, ra


# ═══════════════════════════════════ G7 + K18
KQ = MDP.phan_tich(HANG, COT, 2, 0.75, 6)


def test_g7_khoi_g6_delphi_chep_phan_hoi_va_tung_muc_khong_ktc():
    van = "\n".join(G7._khoi_delphi_g6(KQ, "G6_tom_tat.json", ""))
    # số chép NGUYÊN VĂN tóm tắt G6 kèm dấu in (bộ tự kiểm `kiem_so_trich_g6` đòi khớp chuỗi); bản đọc in phần
    # trăm và một chữ số lẻ (24/12/2026)
    assert "| 2 | 4 | 0.6666666666666666⟦%⟧ | 4 |" in van
    assert ("| 1 | `a` | 4 | 8.5⟦1⟧ | 7.75⟦1⟧–9.0⟦1⟧ | 1.0⟦%⟧ | 0.0⟦%⟧ | đồng thuận đưa vào | 2 |") in van
    assert ("| 2 | `b` | 4 | 2.5⟦1⟧ | 1.75⟦1⟧–3.25⟦1⟧ | 0.0⟦%⟧ | 0.75⟦%⟧ | đồng thuận loại | 2 |") in van
    doc = G7.hien_so_g6(van)
    assert "| 2 | 4 | 66,7% | 4 |" in doc and "ngưỡng đồng thuận 75,0%" in doc and "(tỷ lệ)" not in doc
    assert "95%" not in van and "p =" not in van
    assert G7._khoi_dac_thu_g6("delphi", KQ, "G6_tom_tat.json")  # nhánh định tuyến họ «delphi»


def test_g7_khoi_accord_co_3e_va_loi_khai_tac_gia():
    m = _meta()
    m["gate_params"]["G7"] = {"bien_the_bao_cao": KB["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]}
    ra = G7._khoi_delphi_g7(m)
    gt, pp, kq, bl = ("\n".join(ra[k]) for k in ("gioi_thieu", "phuong_phap_3", "ket_qua", "ban_luan_ap_dung"))
    assert "Delphi" in "\n".join(ra["goi_y_tieu_de"])
    assert "chưa có bộ tiêu chí" in gt and "dành cho bác sĩ" in gt
    assert "Báo cáo theo ACCORD 2024" in pp and "75%" in pp and "ẩn danh" in pp
    assert "[CẦN" not in kq + bl and "10 tuần" in kq and "Carey 2018" in bl
    # lời khai vắng ⇒ ô [CẦN] (K18 vẫn báo thiếu); biến thể khác ⇒ rỗng
    assert "[CẦN" in "\n".join(G7._khoi_delphi_g7(_meta())["ket_qua"])
    assert not any(G7._khoi_delphi_g7(_meta({**KHOI, "ma": "case_report"})).values())


def test_g7_bang_kiem_bai_bao_la_accord():
    assert G7.chuan_bai_bao_bien_the_g7("cross_sectional", DP) == "ACCORD 2024"


def test_g6_guardrail_r6_khong_doi_ktc_cho_delphi():
    dp = ("**Thiết kế:** cross_sectional | **Chuẩn báo cáo:** STROBE\n"
          "**Phân tích chính:** Đồng thuận chuyên gia Delphi — phân loại từng mục\n[CẦN A] [CẦN B] [CẦN C] DRAFT\n")
    loi, canh = G6.guardrail(dp, "")
    assert not [e for e in loi if e.startswith("R6")], loi
    assert any(w.startswith("R6 ⚪") and "Delphi" in w for w in canh)
    loi2, _ = G6.guardrail(dp.replace("Đồng thuận chuyên gia Delphi —", "Tỷ lệ hiện mắc —"), "")
    assert any(e.startswith("R6 🔴") for e in loi2), loi2


def test_bieu_do_delphi_ve_tu_cung_ket_qua(tmp_path):
    ra = BDD.ve_phan_tram(KQ, tmp_path / "h.png")
    assert (tmp_path / "h.png").exists() and ra
    with pytest.raises(BDD.LoiBieuDo):
        BDD.ve_phan_tram({"muc": []}, tmp_path / "x.png")


# ═══════════════════════════════════ kịch bản giả lập
def test_kich_ban_du_lieu_tat_dinh_va_logic_nhanh_vong_sau():
    hang = GLT.sinh_du_lieu("cross_sectional", KB["bien_so"], KB["pi"]["G3"], 1, 1, KB["bien_the"])
    assert len(hang) == 30 and hang[0]["record_id"] == "CG-01"
    assert [sum(1 for r in hang if r["vong_cuoi"] == v) for v in (1, 2, 3)] == [3, 2, 25]
    assert all(r["m01_v3"] is None for r in hang if r["vong_cuoi"] < 3)
    nhanh = KB["bien_so"]["meta_bien"]
    assert nhanh["m01_v2"] == {"nhanh": "[vong_cuoi] >= 2"} and nhanh["m12_v3"] == {"nhanh": "[vong_cuoi] >= 3"}
    assert "m01_v1" not in nhanh
    ts = KB["ho_so_tron_vong"]["g6"][0]["tham_so"]
    kq = MDP.phan_tich(hang, ts["cot_muc"], ts["so_vong"], ts["nguong_dong_thuan"], ts["n_moi"])
    assert (kq["so_dua_vao"], kq["so_loai"], kq["so_chua_dong_thuan"]) == (6, 3, 3)
    assert [v["n_phan_hoi"] for v in kq["vong"]] == [30, 27, 25]
    dn = KB["ho_so_tron_vong"]["g6"][1]["tham_so"]
    assert MDP.phan_tich(hang, dn["cot_muc"], 3, dn["nguong_dong_thuan"], 36)["so_dua_vao"] == 5
    assert KB["ho_so_tron_vong"]["ky_G2"]["--g2-registration-id"] == "NCT99999972"


def test_gia_tri_cho_giu_loi_van_delphi():
    tv = types.SimpleNamespace(_so_vn=GLT.TronVong._so_vn)  # staticmethod — không cần dựng cả lượt giả lập
    gt = GLT.TronVong._gia_tri_delphi(tv, KQ)
    assert gt["dp_moi"] == 6 and gt["dp_n"] == 5 and gt["dp_vong"] == 2 and gt["dp_nguong"] == "75"
    assert gt["dp_ph2"] == 4 and gt["dp_ph_cuoi_pt"] == "66,7" and gt["dp_m1"] == "100,0"


def test_tong_quan_g10_delphi_chi_dan_nguon_cua_ban_thao():
    g10 = KB["ho_so_tron_vong"]["dac_ta_G10"]
    van = " ".join(str(v) for v in g10.values())
    assert "34450083" not in van
    for k in ("literature_review", "literature_consensus", "literature_disagreements"):
        assert "30354828" in g10[k] or "24581294" in g10[k], k
