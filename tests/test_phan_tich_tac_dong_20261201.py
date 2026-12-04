# -*- coding: utf-8 -*-
"""Kiểm công cụ PHÂN TÍCH TÁC ĐỘNG giữa các cổng (tools/phan_tich_tac_dong.py — 01/12/2026).

Bác sĩ 01/12/2026 yêu cầu hoàn thiện «Cơ chế đánh giá tác động giữa các cổng (Impact Analysis)»; NTD-00 đòi «xem
xét tác động» trước mọi quyết định. Các ca dưới khoá đúng hợp đồng: (a) bản đồ phụ thuộc lấy từ pipeline_freshness
(một nguồn sự thật); (b) mức tác động theo tiêu chí rõ ràng, thiếu phép đo ⇒ KHONG_DO_DUOC (⚪ không thành THẤP),
CAO đo được thì giữ làm cận dưới; (c) «sửa đúng khâu»: thông số chỉ là bản chép thì chỉ về nguồn chuẩn, không lan
ngược lên khâu trước; (d) trình tự làm lại: mở khoá có kiểm soát → sửa nguồn → ba trục → khoá → khâu sau.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import phan_tich_tac_dong as P  # noqa: E402
import pipeline_freshness as PF  # noqa: E402

DEPS = {g: list(v) for g, v in PF.GATE_DEPS.items()}


def _hang(**ghi):
    """Bảng trạng thái giả: mặc định chưa có tài liệu, chưa khoá; ghi đè theo cổng: {"G3": (co_tai_lieu, da_khoa)}."""
    ds = []
    for g in P.CONG:
        co, khoa = ghi.get(g, (False, False))
        ds.append({"gate": g, "co_tai_lieu": co, "da_khoa": khoa})
    return lambda study, out: {"cong": ds}


def _ky(**vai):
    return lambda out: {g: list(v) for g, v in vai.items()}


def _ts(*ds):
    return lambda study, out: list(ds)


def _tham_so(ma, *noi):
    return {"ma": ma, "ten": ma, "muc": "khop", "nguon": [{"cong": c, "noi": f"nơi {i}"} for i, c in enumerate(noi)]}


def _chay(**kw):
    kw.setdefault("trang_thai", _hang())
    kw.setdefault("so_cai", _ky())
    kw.setdefault("ds_thong_so", _ts())
    kw.setdefault("deps", DEPS)
    return P.phan_tich("ST-TAC-DONG", Path("/khong/ton/tai"), **kw)


# ---------------------------------------------------------------- bản đồ phụ thuộc + tiện ích thuần
def test_phu_thuoc_la_ban_sao_dung_cua_pipeline_freshness():
    assert P.phu_thuoc() == DEPS


def test_ha_nguon_bac_cau_khong_gom_chinh_cong_goc_va_khong_gom_thuong_nguon():
    assert P.ha_nguon(["G8"], DEPS) == ["G9", "G10"]
    ha = P.ha_nguon(["G2"], DEPS)
    assert "G2" not in ha and "G0" not in ha and "G1" not in ha
    assert ha[0] == "G3" and ha[-1] == "G10"  # G3 đọc G2 (phụ thuộc hai chiều G2↔G3 theo GATE_DEPS)


def test_ha_nguon_bac_cau_qua_trung_gian():
    deps = {"G0": [], "G1": ["G0"], "G2": ["G1"], "G3": []}
    assert P.ha_nguon(["G0"], deps) == ["G1", "G2"]


@pytest.mark.parametrize("ten,cong", [("G4_A5_SAP_FINAL_x.md", "G4"), ("G10_checkpoint.json", "G10"),
                                      ("exports/x/G1-A2.md", "G1"), ("G3.json", "G3"), ("study_meta.json", None),
                                      ("G1x_ban.md", None), ("ghi_chu_G2.md", None)])
def test_cong_cua_tep(ten, cong):
    assert P.cong_cua_tep(ten) == cong


def test_mo_rong_dai_cong_va_nguon_chuan():
    assert P._mo_rong_cong("G1–G4") == ["G1", "G2", "G3", "G4"]
    assert P._mo_rong_cong("G4-G2") == ["G2", "G3", "G4"]
    assert P._mo_rong_cong("—") == [] and P._mo_rong_cong(None) == []
    assert P.nguon_chuan(_tham_so("co_mau", "G3", "G2", "G4")) == "G3"
    assert P.nguon_chuan(_tham_so("ma_tran", "G1–G4")) == "G1"
    assert P.nguon_chuan({"ma": "x", "nguon": [{"cong": "—"}]}) is None


# ---------------------------------------------------------------- mức tác động
def test_chua_co_tai_lieu_o_dau_ca_la_thap_ma_0():
    kq = _chay(cong="G7")
    assert kq["muc_do"] == "THAP" and P.ma_thoat(kq) == 0
    assert [a["gate"] for a in kq["anh_huong"]] == ["G7", "G8", "G9", "G10"]


def test_co_tai_lieu_khong_khoa_khong_ky_la_trung_binh():
    kq = _chay(cong="G7", trang_thai=_hang(G9=(True, False)))
    assert kq["muc_do"] == "TRUNG_BINH" and P.ma_thoat(kq) == 1
    assert any("G9" in x for x in kq["ly_do_muc_do"])


def test_cong_ha_nguon_da_khoa_la_cao_va_trinh_tu_khoa_lai():
    kq = _chay(cong="G7", trang_thai=_hang(G8=(True, True)))
    assert kq["muc_do"] == "CAO"
    g8 = next(a for a in kq["anh_huong"] if a["gate"] == "G8")
    assert any("ĐANG KHOÁ" in h for h in g8["hau_qua"])
    assert any(b.startswith("G8: sinh lại") for b in kq["trinh_tu"])


def test_chu_ky_o_so_cai_la_cao_va_goi_ky_lai_dung_vai():
    kq = _chay(cong="G7", trang_thai=_hang(G10=(True, False)), so_cai=_ky(G10=["PI"]))
    assert kq["muc_do"] == "CAO"
    assert any("G10" in b and "gói ký lại: PI" in b for b in kq["trinh_tu"])


def test_cong_goc_da_khoa_buoc_dau_la_mo_khoa_co_kiem_soat():
    kq = _chay(cong="G3", trang_thai=_hang(G3=(True, True)))
    assert kq["muc_do"] == "CAO"
    assert "Mở khoá CÓ KIỂM SOÁT G3" in kq["trinh_tu"][0] and "capa.py" in kq["trinh_tu"][0]
    i_sua = next(i for i, b in enumerate(kq["trinh_tu"]) if b.startswith("Sửa tại nguồn G3"))
    assert "ba-truc" in kq["trinh_tu"][i_sua]
    assert kq["trinh_tu"][i_sua + 1].startswith("Đủ ba trục ⇒ khoá lại G3")
    assert kq["trinh_tu"][-1].startswith("Kiểm vỡ khoá")


def test_so_cai_hong_ma_khong_co_khoa_la_khong_do_duoc_khong_phai_thap():
    def hong(out):
        raise ValueError("niêm phong lệch")
    kq = _chay(cong="G7", so_cai=hong)
    assert kq["muc_do"] == "KHONG_DO_DUOC" and P.ma_thoat(kq) == 2
    assert any("sổ cái" in x for x in kq["khong_do"])


def test_trang_thai_hong_la_khong_do_duoc():
    def hong(study, out):
        raise RuntimeError("không chấm được")
    kq = _chay(cong="G7", trang_thai=hong)
    assert kq["muc_do"] == "KHONG_DO_DUOC" and P.ma_thoat(kq) == 2


def test_cao_da_do_duoc_giu_lam_can_duoi_khi_phan_khac_thieu_do():
    def hong(study, out):
        raise RuntimeError("không chấm được")
    kq = _chay(cong="G7", trang_thai=hong, so_cai=_ky(G9=["PI"]))
    assert kq["muc_do"] == "CAO" and any("cận dưới" in x for x in kq["ly_do_muc_do"])


def test_mot_cong_anh_huong_khong_do_duoc_khoa_la_khong_do_duoc():
    kq = _chay(cong="G7", trang_thai=_hang(G9=(True, None)))
    assert kq["muc_do"] == "KHONG_DO_DUOC"
    assert any(x.startswith("G9") for x in kq["khong_do"])


def test_nhat_quan_hong_la_khong_do_duoc():
    def hong(study, out):
        raise OSError("đọc hỏng")
    kq = _chay(cong="G7", ds_thong_so=hong)
    assert kq["muc_do"] == "KHONG_DO_DUOC"


# ---------------------------------------------------------------- thông số & «sửa đúng khâu»
def test_thong_so_goc_la_nguon_chuan_va_ban_chep_khau_sau_phai_dong_bo():
    ts = _tham_so("co_mau", "G3", "G2", "G4")
    kq = _chay(thong_so="co_mau", ds_thong_so=_ts(ts))
    assert kq["cong_goc"] == ["G3"]
    g4 = next(a for a in kq["anh_huong"] if a["gate"] == "G4")
    assert any("co_mau" in h for h in g4["hau_qua"])
    assert any("nhat_quan_xuyen_cong" in b for b in kq["trinh_tu"])


def test_thong_so_khong_co_la_khong_do_duoc_ma_2():
    kq = _chay(thong_so="khong_co", ds_thong_so=_ts(_tham_so("co_mau", "G3")))
    assert kq["muc_do"] == "KHONG_DO_DUOC" and P.ma_thoat(kq) == 2 and not kq["anh_huong"]


def test_thong_so_chi_la_ban_chep_o_cong_goc_thi_canh_bao_nguon_khong_keo_khau_truoc():
    ts = _tham_so("ket_cuc_chinh", "G0", "G1", "G4")
    kq = _chay(cong="G4", ds_thong_so=_ts(ts), trang_thai=_hang(G0=(True, True), G1=(True, True)))
    assert [c["ma"] for c in kq["canh_bao_nguon"]] == ["ket_cuc_chinh"]
    assert kq["canh_bao_nguon"][0]["nguon_chuan"] == "G0"
    assert {a["gate"] for a in kq["anh_huong"]}.isdisjoint({"G0", "G1"})
    assert "nguồn chuẩn G0" in kq["trinh_tu"][0] and "DỪNG" in kq["trinh_tu"][0]
    assert kq["muc_do"] != "CAO"  # khoá G0/G1 KHÔNG bị kéo theo khi chỉ sửa G4


def test_thong_so_nguon_o_khau_sau_khong_lan_nguoc_len_khau_truoc():
    # Ca đo sống 01/12: «de_cuong_nop» khai G10 trước, có cả nơi ở G1 ⇒ sửa SAP G4 từng kéo G1 đã khoá vào.
    ts = _tham_so("de_cuong_nop", "G10", "G1", "G4")
    kq = _chay(cong="G4", ds_thong_so=_ts(ts), trang_thai=_hang(G1=(True, True)))
    assert "G1" not in {a["gate"] for a in kq["anh_huong"]}
    g10 = next(a for a in kq["anh_huong"] if a["gate"] == "G10")
    assert any("de_cuong_nop" in h for h in g10["hau_qua"])
    assert not kq["canh_bao_nguon"]


def test_tep_khong_mang_tien_to_cong_khong_doan():
    kq = _chay(tep="study_meta.json")
    assert kq["muc_do"] == "KHONG_DO_DUOC" and kq["cong_goc"] == []
    assert any("tiền tố" in x for x in kq["khong_do"])


def test_tep_mang_tien_to_cong_la_cong_goc():
    kq = _chay(tep="G4_A5_SAP_FINAL_ST.md")
    assert kq["cong_goc"] == ["G4"] and kq["diem_goc"] == {"loai": "tep", "gia_tri": "G4_A5_SAP_FINAL_ST.md"}


def test_bao_cao_chu_doc_co_canh_bao_va_luu_y():
    ts = _tham_so("thiet_ke", "G1", "G4")
    kq = _chay(cong="G4", ds_thong_so=_ts(ts))
    van = P.in_bao_cao(kq)
    assert "BẢN CHÉP (nguồn chuẩn G1): thiet_ke" in van
    assert "Chỉ đọc" in van and "Cần bác sĩ kiểm chứng" in van


# ---------------------------------------------------------------- CLI + bộ đọc thật
def test_cli_tham_so_sai_tra_3(capsys):
    assert P.main(["--study", "../ngoai", "--cong", "G2"]) == 3
    assert P.main(["--study", "x", "--cong", "G11"]) == 3


def test_so_cai_that_khong_co_tep_la_rong(tmp_path):
    assert P._so_cai_that(tmp_path) == {}


def test_cong_cu_khong_co_lenh_ghi():
    """Chỉ đọc: mã nguồn không mở tệp để ghi, không gọi approve_gate/so_khoa mo/capa mo (chỉ IN lệnh cho người)."""
    src = (ROOT / "tools" / "phan_tich_tac_dong.py").read_text(encoding="utf-8")
    dong_thi_hanh = [d for d in src.splitlines() if d.strip() and not d.strip().startswith("#")
                     and not d.strip().startswith(("buoc.append", "f\"", "\"", "hau_qua.append"))]
    van = "\n".join(dong_thi_hanh)
    for cam in ("write_text(", "write_bytes(", "open(", "subprocess", "os.replace(", "approve_gate"):
        assert cam not in van, cam


def test_chu_ky_lap_lai_o_so_cai_chi_liet_ke_moi_vai_mot_lan():
    """Đo C1a 03/12: sổ cái giữ mọi lần ký lại ⇒ «STATISTICIAN» ×4 trong danh sách trình bác sĩ."""
    kq = _chay(cong="G3", trang_thai=_hang(G4=(True, True)), so_cai=_ky(G4=["STATISTICIAN", "PI", "STATISTICIAN"]))
    assert next(a for a in kq["anh_huong"] if a["gate"] == "G4")["chu_ky"] == ["PI", "STATISTICIAN"]
