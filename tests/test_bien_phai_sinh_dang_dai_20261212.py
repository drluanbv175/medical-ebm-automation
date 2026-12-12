"""Nhóm kết quả LẶP dạng dài + chốt «mất kết quả» (12/12/2026, CAPA-20261212-01 đề tài BTM).

Bác sĩ chọn QĐ-2 phương án (a): ghi MỌI kết quả creatinin/UACR năm 2026 dạng dài. Bộ máy biến phái sinh cũ chỉ nhận
họ ô CỐ ĐỊNH (`ho("creat_{k}_gt", 1, 6)`), trong khi từ điển cho `so_lan_creat` tới 100 ⇒ kết quả thứ 7 trở đi không
bao giờ vào `co_hai_lan` (cặp bất thường cách ≥ 90 ngày có thể nằm ngoài ô ⇒ phân loại bệnh thận sai). Bộ test giữ:
(1) `_nhom-lap.csv` khai nhóm lặp, cận nhóm trong `lap_k`/`ho`, dấu công thức không đổi khi nâng số ô; (2) từ điển
khai triển trường form lặp thành cột rộng ảo; (3) chốt «mất kết quả» bắt đúng mẫu BTM v1; (4) lệnh `xoay` dạng dài ⇒
rộng, xếp theo ngày, CHẶN mọi vi phạm thay vì cắt bớt/đoán. Dữ liệu giả, không PII.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import bien_phai_sinh as B  # noqa: E402

pd = pytest.importorskip("pandas")

COT_TD = ["Variable / Field Name", "Form Name", "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
          "Text Validation Type OR Show Slider Number", "Text Validation Min", "Text Validation Max",
          "Branching Logic (Show field only if...)"]  # fmt: skip
COT_PS = ["ten_bien", "nhan", "kieu", "cong_thuc", "lap_k", "nhan_gia_tri", "nguoi_duyet"]
COT_NL = ["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"]

# (tên, form, loại, lựa chọn, kiểu kiểm, tối đa, nhánh)
TD_DAI = [
    ("record_id", "goc", "text", "", "", "", ""),
    ("tuoi", "goc", "text", "", "integer", "120", ""),
    ("so_lan_creat", "goc", "text", "", "integer", "", ""),
    ("creat_ngay", "ket_qua_creat", "text", "", "date_ymd", "", ""),
    ("creat_co", "ket_qua_creat", "yesno", "", "", "", ""),
    ("creat_gt", "ket_qua_creat", "text", "", "number", "", "[creat_co] = '1'"),
    ("creat_loai", "ket_qua_creat", "checkbox", "1, máu | 2, nước tiểu", "", "", ""),
]


def _td(d: Path, hang: list[tuple]) -> None:
    with open(d / "_bo-bien-rieng.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COT_TD)
        for t, form, loai, lc, kt, toi_da, nh in hang:
            w.writerow([t, form, loai, t, lc, kt, "", toi_da, nh])


def _nl(d: Path, dong: list[tuple]) -> None:
    with open(d / B.TEP_NHOM_LAP, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COT_NL)
        for x in dong:
            w.writerow(list(x) + [""] * (len(COT_NL) - len(x)))


def _ps(d: Path, dong: list[tuple], duyet: bool = True) -> None:
    with open(d / B.TEP_DAC_TA, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COT_PS)
        for x in dong:
            ten, ct = x[0], x[1]
            lk = x[2] if len(x) > 2 else ""
            nd = f"THONG_KE_VIEN:TEST:2026-12-12:{B.dau_cong_thuc(ten, ct, lk)}" if duyet else ""
            w.writerow([ten, f"nhãn {ten}", "", ct, lk, "", nd])


def _de_tai(d: Path, so_o: int = 5) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    _td(d, TD_DAI)
    _nl(d, [("creat", "ket_qua_creat", "creat_ngay", str(so_o), "so_lan_creat")])
    return d


def _kq(d: Path, study: str = "T"):
    dm = B.doc_danh_muc_tu_dien(d, study)
    return B.kiem_dac_ta(B.doc_dac_ta(d), dm), dm


# ─────────────────────────── (1) khai nhóm lặp, cận nhóm ───────────────────────────


def test_doc_nhom_lap_hop_le_va_vang_tep(tmp_path):
    assert B.doc_nhom_lap(tmp_path) == {}
    _de_tai(tmp_path)
    nl = B.doc_nhom_lap(tmp_path)["creat"]
    assert (nl.form, nl.truong_ngay, nl.so_o, nl.truong_dem) == ("ket_qua_creat", "creat_ngay", 5, "so_lan_creat")


@pytest.mark.parametrize(
    "dong, mau",
    [
        (("cre_at", "f", "cre_at_ngay", "5"), "KHÔNG có «_»"),
        (("creat", "f", "ngay", "5"), "bắt đầu bằng «creat_»"),
        (("creat", "f", "creat_ngay", "0"), "so_o"),
        (("creat", "f", "creat_ngay", "ba"), "so_o"),
        (("creat", "f", "creat_ngay", "5", "creat_dem"), "KHÔNG lặp"),
        (("creat", "", "creat_ngay", "5"), "form"),
    ],
)
def test_doc_nhom_lap_khai_sai_bi_tu_choi(tmp_path, dong, mau):
    _nl(tmp_path, [dong])
    with pytest.raises(B.LoiCongThuc, match=mau):
        B.doc_nhom_lap(tmp_path)


def test_doc_nhom_lap_nhom_trung_hoac_form_trung(tmp_path):
    _nl(tmp_path, [("creat", "f", "creat_ngay", "5"), ("creat", "g", "creat_ngay", "5")])
    with pytest.raises(B.LoiCongThuc, match="hai lần"):
        B.doc_nhom_lap(tmp_path)
    _nl(tmp_path, [("creat", "f", "creat_ngay", "5"), ("uacr", "f", "uacr_ngay", "5")])
    with pytest.raises(B.LoiCongThuc, match="đã thuộc nhóm khác"):
        B.doc_nhom_lap(tmp_path)


def test_lap_k_va_ho_theo_can_nhom(tmp_path):
    _de_tai(tmp_path, so_o=5)
    _ps(tmp_path, [
        ("gt_k", "creat_{k}_gt * 1", "1-creat"),
        ("so_kq", 'dem_co_gt(ho("creat_{k}_gt", 1, "creat"))'),
        ("gt_cuoi", 'gt_moi_nhat(ho("gt_{k}", 1, "creat"), ho("creat_{k}_ngay", 1, "creat"))'),
    ])  # fmt: skip
    bien = B.doc_dac_ta(tmp_path)
    ten = [b.ten for b in bien]
    assert ten[:5] == [f"gt_{k}" for k in range(1, 6)]
    so_kq = next(b for b in bien if b.ten == "so_kq")
    assert 'ho("creat_{k}_gt", 1, 5)' in so_kq.cong_thuc and '"creat")' in so_kq.cong_thuc_goc
    kq, _ = _kq(tmp_path)
    assert not kq.loi, kq.loi
    assert set(kq.trang_thai.values()) == {"DA_DUYET"}


def test_nang_so_o_khong_lam_het_hieu_luc_lan_duyet(tmp_path):
    """Dấu công thức tính trên VĂN BẢN GỐC: «mọi kết quả của nhóm» không đổi nghĩa khi nâng số ô."""
    _de_tai(tmp_path, so_o=5)
    _ps(tmp_path, [("so_kq", 'dem_co_gt(ho("creat_{k}_gt", 1, "creat"))'), ("gt_k", "creat_{k}_gt * 1", "1-creat")])
    dau5 = {b.ten: b.dau for b in B.doc_dac_ta(tmp_path)}
    _nl(tmp_path, [("creat", "ket_qua_creat", "creat_ngay", "9", "so_lan_creat")])
    bien9 = B.doc_dac_ta(tmp_path)
    assert {b.ten: b.dau for b in bien9 if b.ten in dau5} == dau5
    assert len([b for b in bien9 if b.goc == "gt_k"]) == 9
    kq, _ = _kq(tmp_path)
    assert not kq.loi and set(kq.trang_thai.values()) == {"DA_DUYET"}


def test_can_nhom_khong_khai_bi_bao_loi(tmp_path):
    _de_tai(tmp_path)
    _ps(tmp_path, [("so_kq", 'dem_co_gt(ho("creat_{k}_gt", 1, "uacr"))')])
    kq, _ = _kq(tmp_path)
    assert "không phải nhóm lặp" in kq.loi["so_kq"]
    _ps(tmp_path, [("gt_k", "creat_{k}_gt * 1", "1-uacr")])
    with pytest.raises(B.LoiCongThuc, match="không phải nhóm lặp"):
        B.doc_dac_ta(tmp_path)


def test_khoang_k_giu_dang_so_cu():
    assert B._khoang_k("1-6") == [1, 2, 3, 4, 5, 6]
    with pytest.raises(B.LoiCongThuc, match="phải dạng"):
        B._khoang_k("6-1")
    with pytest.raises(B.LoiCongThuc, match="phải dạng"):
        B._khoang_k("1-")


# ─────────────────────────── (2) từ điển: cột rộng ảo ───────────────────────────


def test_tu_dien_khai_trien_form_lap_thanh_cot_rong_ao(tmp_path):
    _de_tai(tmp_path, so_o=3)
    dm = B.doc_danh_muc_tu_dien(tmp_path, "T")
    for k in (1, 2, 3):
        assert {f"creat_{k}_ngay", f"creat_{k}_gt", f"creat_{k}_co", f"creat_{k}_loai___1"} <= dm.cot
        assert f"creat_{k}_ngay" in dm.ngay
        assert dm.nhanh[f"creat_{k}_gt"] == f"[creat_{k}_co] = '1'"
    assert "creat_4_gt" not in dm.cot and "creat_gt" not in dm.cot
    assert dm.cot_dai["creat"] == ["creat_ngay", "creat_co", "creat_gt", "creat_loai___1", "creat_loai___2"]
    assert "so_lan_creat" not in dm.toi_da and dm.toi_da["tuoi"] == 120.0 and dm.khoa == "record_id"


@pytest.mark.parametrize(
    "sua, mau",
    [
        (lambda h: h + [("gt_le", "ket_qua_creat", "text", "", "", "", "")], "phải bắt đầu bằng «creat_»"),
        (lambda h: h + [("creat_1_x", "goc", "text", "", "", "", "")], "trùng tên cột ảo"),
        (lambda h: [x if x[0] != "creat_ngay" else ("creat_ngay", "ket_qua_creat", "text", "", "", "", "")
                    for x in h], "trường NGÀY"),  # fmt: skip
        (lambda h: [x for x in h if x[0] != "so_lan_creat"], "truong_dem"),
    ],
)
def test_tu_dien_lech_khai_bao_nhom_bi_tu_choi(tmp_path, sua, mau):
    _de_tai(tmp_path)
    _td(tmp_path, sua(list(TD_DAI)))
    with pytest.raises(B.LoiCongThuc, match=mau):
        B.doc_danh_muc_tu_dien(tmp_path, "T")


def test_tu_dien_so_o_nho_hon_tran_truong_dem_bi_tu_choi(tmp_path):
    """so_lan_creat tới 24 mà nhóm chỉ 5 ô ⇒ thiết kế tự mâu thuẫn (bản ghi hợp lệ vẫn bị xoay chặn)."""
    _de_tai(tmp_path, so_o=24)
    _td(tmp_path, [x if x[0] != "so_lan_creat" else (*x[:5], "24", "") for x in TD_DAI])
    B.doc_danh_muc_tu_dien(tmp_path, "T")
    _nl(tmp_path, [("creat", "ket_qua_creat", "creat_ngay", "23", "so_lan_creat")])
    with pytest.raises(B.LoiCongThuc, match="23 ô nhưng .* tới 24"):
        B.doc_danh_muc_tu_dien(tmp_path, "T")


def test_tu_dien_thieu_cot_form_name_khi_co_nhom_la_khong_do_duoc(tmp_path):
    _de_tai(tmp_path)
    with open(tmp_path / "_bo-bien-rieng.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Variable / Field Name", "Field Type", "Choices, Calculations", "Text Validation Type"])
        w.writerow(["record_id", "text", "", ""])
    with pytest.raises(B.KhongDoDuoc, match="Form Name"):
        B.doc_danh_muc_tu_dien(tmp_path, "T")


# ─────────────────────────── (3) chốt «mất kết quả» ───────────────────────────

TD_V1 = [  # mẫu BTM v1 (28/10): đếm tới 100 nhưng chỉ 6 ô cố định
    ("record_id", "goc", "text", "", "", "", ""),
    ("so_lan_creat", "goc", "text", "", "integer", "100", ""),
] + [(f"creat_{k}_{p}", "goc", "text", "", "date_ymd" if p == "ngay" else "number", "", "")
     for k in range(1, 7) for p in ("ngay", "gt")]  # fmt: skip
CT_V1 = 'co_hai_lan(ho("creat_{k}_gt", 1, 6), ho("creat_{k}_ngay", 1, 6), ">", 1.5, cach_ngay=90)'


def _v1(d: Path, toi_da: str = "100", them: list | None = None) -> None:
    d.mkdir(parents=True, exist_ok=True)
    _td(d, [x if x[0] != "so_lan_creat" else (*x[:5], toi_da, "") for x in TD_V1])
    _ps(d, [("bat_thuong", CT_V1)] + (them or []))


def test_chot_bat_mau_btm_v1_va_bien_phu_thuoc(tmp_path):
    _v1(tmp_path, them=[("phan_loai", "neu(bat_thuong, 2, 1)")])
    kq, _ = _kq(tmp_path)
    assert "mất kết quả" in kq.loi["bat_thuong"] and "so_lan_creat tới 100" in kq.loi["bat_thuong"]
    assert "phụ thuộc biến chưa tính được" in kq.loi["phan_loai"]
    assert kq.trang_thai["bat_thuong"] == "LOI"


def test_chot_khong_dat_tran_cung_la_mat_ket_qua(tmp_path):
    _v1(tmp_path, toi_da="")
    kq, _ = _kq(tmp_path)
    assert "không đặt trần" in kq.loi["bat_thuong"]


def test_chot_tran_bang_so_o_thi_khong_mat(tmp_path):
    _v1(tmp_path, toi_da="6")
    kq, _ = _kq(tmp_path)
    assert not kq.loi, kq.loi


def test_chot_khong_co_truong_dem_thi_khong_phan_xu(tmp_path):
    tmp_path.mkdir(exist_ok=True)
    _td(tmp_path, [x for x in TD_V1 if x[0] != "so_lan_creat"])
    _ps(tmp_path, [("bat_thuong", CT_V1)])
    kq, _ = _kq(tmp_path)
    assert not kq.loi, kq.loi


def test_chot_bat_ca_ham_long_va_gt_moi_nhat(tmp_path):
    _v1(tmp_path, them=[
        ("long", f"neu(la_thieu(record_id), 0, {CT_V1})"),
        ("cuoi", 'gt_moi_nhat(ho("creat_{k}_gt", 1, 6), ho("creat_{k}_ngay", 1, 6))'),
        ("dem_6", 'dem_co_gt(ho("creat_{k}_gt", 1, 6))'),
    ])  # fmt: skip
    kq, _ = _kq(tmp_path)
    assert "mất kết quả" in kq.loi["long"] and "gt_moi_nhat" in kq.loi["cuoi"]
    assert "dem_co_gt đọc creat_1…" in kq.loi["dem_6"]  # mọi hàm nhận danh sách cột


def test_chot_ho_khong_co_truong_dem_va_bien_lap_k_so_co_dinh(tmp_path):
    """Họ câu hỏi q_1…q_3 không có so_lan_q ⇒ không phán; biến lặp egfr_k «1-6» từ creat_{k}_gt (đếm tới 100) ⇒ mất."""
    tmp_path.mkdir(exist_ok=True)
    _td(tmp_path, [x if x[0] != "so_lan_creat" else (*x[:5], "100", "") for x in TD_V1]
        + [(f"q_{k}", "goc", "text", "", "integer", "", "") for k in (1, 2, 3)])  # fmt: skip
    _ps(tmp_path, [("diem", 'dem_co_gt(ho("q_{k}", 1, 3))'), ("gt_k", "creat_{k}_gt * 1", "1-6"),
                   ("qq_k", "q_{k} * 1", "1-3")])  # fmt: skip
    kq, _ = _kq(tmp_path)
    assert "diem" not in kq.loi and "qq_3" not in kq.loi
    assert "biến lặp gt_k (lap_k «1-6»)" in kq.loi["gt_1"] and "khai nhóm lặp «creat»" in kq.loi["gt_6"]


def test_chot_nhom_lap_doc_thieu_o(tmp_path):
    _de_tai(tmp_path, so_o=5)
    _ps(tmp_path, [("cuoi", 'gt_moi_nhat(ho("creat_{k}_gt", 1, 3), ho("creat_{k}_ngay", 1, 3))'),
                   ("gt_k", "creat_{k}_gt * 1", "1-4")])  # fmt: skip
    kq, _ = _kq(tmp_path)
    assert "chỉ tới creat_3 trong khi nhóm lặp «creat» có 5 ô" in kq.loi["cuoi"]
    assert "dùng lap_k «1-creat»" in kq.loi["gt_4"]


# ─────────────────────────── (4) xoay dạng dài ⇒ rộng ───────────────────────────

COT_DAI = ["record_id", "redcap_repeat_instrument", "redcap_repeat_instance", "tuoi", "so_lan_creat", "creat_ngay",
           "creat_co", "creat_gt", "creat_loai___1", "creat_loai___2", "ket_qua_creat_complete"]  # fmt: skip


def _dong(bg: str, inst: str = "", n: str = "", tuoi: str = "", so: str = "", ngay: str = "", gt: str = "") -> dict:
    r = dict.fromkeys(COT_DAI, "")
    r.update(record_id=bg, redcap_repeat_instrument="ket_qua_creat" if n else inst, redcap_repeat_instance=n)
    if n:
        r.update(creat_ngay=ngay, creat_co="1" if gt else "0", creat_gt=gt, creat_loai___1="1",
                 ket_qua_creat_complete="2")  # fmt: skip
    else:
        r.update(tuoi=tuoi, so_lan_creat=so)
    return r


def _du_lieu_f02() -> list[dict]:
    """Tái hiện F02: 7 kết quả; bất thường ở lần ĐẦU (10/01) và lần CUỐI (01/12) — lần cuối nằm ngoài 6 ô cố định."""
    kq = [("1", "2026-01-10", "1.8"), ("2", "2026-02-10", "1.0"), ("3", "2026-03-10", "1.1"),
          ("4", "2026-04-10", "1.0"), ("5", "2026-05-10", "0.9"), ("6", "2026-06-10", "1.0"),
          ("7", "2026-12-01", "1.9")]  # fmt: skip
    return [_dong("BTM-001", tuoi="61", so="7")] + [_dong("BTM-001", n=n, ngay=ng, gt=g) for n, ng, g in kq] + [
        _dong("BTM-002", tuoi="70", so="0")]


def _df(dong: list[dict]):
    df = pd.DataFrame(dong, columns=COT_DAI, dtype=str)
    return df.mask(df.eq(""))


def test_xoay_va_tai_hien_f02_dang_dai_bat_duoc_cap_ngoai_6_o(tmp_path):
    _de_tai(tmp_path, so_o=8)
    ct = 'co_hai_lan(ho("creat_{k}_gt", 1, "creat"), ho("creat_{k}_ngay", 1, "creat"), ">", 1.5, cach_ngay=90)'
    ct6 = 'co_hai_lan(ho("creat_{k}_gt", 1, 6), ho("creat_{k}_ngay", 1, 6), ">", 1.5, cach_ngay=90)'
    _ps(tmp_path, [("bat_thuong", ct), ("bat_thuong_6o", ct6)])
    kq, dm = _kq(tmp_path)
    assert "mất kết quả" in kq.loi["bat_thuong_6o"]  # cận cố định trên nhóm 8 ô ⇒ chốt bắt
    rong, vp, tom = B.xoay_dai_sang_rong(_df(_du_lieu_f02()), dm)
    assert vp == [] and rong is not None
    assert tom["nhom"]["creat"]["nhieu_nhat"] == 7 and tom["ban_ghi"] == 2
    assert list(rong["creat_7_gt"]) == ["1.9", ""] and list(rong["creat_8_gt"]) == ["", ""]
    assert "ket_qua_creat_complete" not in rong.columns and "creat_gt" not in rong.columns
    kq_dung = B.KetQuaKiem(bien=kq.bien, loi={}, thu_tu=["bat_thuong"], trang_thai=kq.trang_thai)
    df_rong = rong.mask(rong.eq(""))
    assert B.tinh_df(df_rong, kq_dung, dm, ["bat_thuong"])["bat_thuong"].tolist()[0] == 1
    # cùng dữ liệu, chỉ 6 ô đầu (thiết kế v1) ⇒ mất lần thứ 7 ⇒ không còn cặp cách ≥ 90 ngày
    ps6 = next(b for b in kq.bien if b.ten == "bat_thuong_6o")
    ps6.cay = B.phan_tich(ps6.cong_thuc)
    ps6.nguon = B.cot_cua_cay(ps6.cay)
    kq6 = B.KetQuaKiem(bien=[ps6], loi={}, thu_tu=["bat_thuong_6o"], trang_thai={"bat_thuong_6o": "DA_DUYET"})
    assert B.tinh_df(df_rong, kq6, dm, ["bat_thuong_6o"])["bat_thuong_6o"].tolist()[0] == 0


def test_xoay_xep_theo_ngay_roi_theo_lan_lap(tmp_path):
    _de_tai(tmp_path, so_o=4)
    dm = B.doc_danh_muc_tu_dien(tmp_path, "T")
    dong = [_dong("A", tuoi="50", so="3"), _dong("A", n="3", ngay="2026-05-01", gt="3"),
            _dong("A", n="1", ngay="2026-09-01", gt="1"), _dong("A", n="2", ngay="2026-05-01", gt="2")]  # fmt: skip
    rong, vp, _ = B.xoay_dai_sang_rong(_df(dong), dm)
    assert vp == []
    assert [rong.loc[0, f"creat_{k}_gt"] for k in (1, 2, 3, 4)] == ["2", "3", "1", ""]
    assert rong.loc[0, "creat_1_loai___1"] == "1" and rong.loc[0, "tuoi"] == "50"


def _vp(tmp_path, dong: list[dict], so_o: int = 8) -> list[str]:
    _de_tai(tmp_path, so_o=so_o)
    rong, vp, _ = B.xoay_dai_sang_rong(_df(dong), B.doc_danh_muc_tu_dien(tmp_path, "T"))
    assert (rong is None) == bool(vp)
    return vp


def test_xoay_chan_vuot_so_o_khong_cat_bot(tmp_path):
    assert any("vượt 6 ô" in x for x in _vp(tmp_path, _du_lieu_f02(), so_o=6))


def test_xoay_chan_thieu_ngay_va_sai_ngay(tmp_path):
    dong = [_dong("A", tuoi="50", so="2"), _dong("A", n="1", ngay="", gt="1"), _dong("A", n="2", ngay="10/05/2026",
                                                                                     gt="1")]  # fmt: skip
    vp = _vp(tmp_path, dong)
    assert any("thiếu ngày" in x for x in vp) and any("không đọc được" in x for x in vp)


def test_xoay_chan_truong_dem_lech(tmp_path):
    vp = _vp(tmp_path, [_dong("A", tuoi="50", so="3"), _dong("A", n="1", ngay="2026-01-01", gt="1")])
    assert any("so_lan_creat = 3 nhưng có 1" in x for x in vp)
    vp = _vp(tmp_path, [_dong("A", tuoi="50", so=""), _dong("A", n="1", ngay="2026-01-01", gt="1")])
    assert any("trống nhưng có 1" in x for x in vp)
    vp = _vp(tmp_path, [_dong("A", tuoi="50", so="KDD")])
    assert any("không đọc được thành số" in x for x in vp)


def test_xoay_chan_form_la_goc_trung_goc_thieu_lan_lap_trung(tmp_path):
    la = _dong("A", n="1", ngay="2026-01-01", gt="1")
    la["redcap_repeat_instrument"] = "ket_qua_khac"
    vp = _vp(tmp_path, [_dong("A", tuoi="50", so="0"), la])
    assert any("form lặp «ket_qua_khac» không khai" in x for x in vp)
    vp = _vp(tmp_path, [_dong("A", tuoi="50", so="0"), _dong("A", tuoi="51", so="0")])
    assert any("dòng gốc xuất hiện 2 lần" in x for x in vp)
    vp = _vp(tmp_path, [_dong("A", tuoi="50", so="0"), _dong("B", n="1", ngay="2026-01-01", gt="1")])
    assert any("B: dòng form lặp" in x and "không có dòng gốc" in x for x in vp)
    vp = _vp(tmp_path, [_dong("A", tuoi="50", so="2"), _dong("A", n="1", ngay="2026-01-01", gt="1"),
                        _dong("A", n="1", ngay="2026-02-01", gt="1")])  # fmt: skip
    assert any("lần lặp 1 xuất hiện hai lần" in x for x in vp)


def test_xoay_chan_gia_tri_lac_dong(tmp_path):
    lap = _dong("A", n="1", ngay="2026-01-01", gt="1")
    lap["tuoi"] = "50"
    vp = _vp(tmp_path, [_dong("A", tuoi="50", so="1"), lap])
    assert any("dòng lặp mang giá trị trường gốc «tuoi»" in x for x in vp)
    goc = _dong("A", tuoi="50", so="0")
    goc["creat_gt"] = "1.2"
    vp = _vp(tmp_path, [goc])
    assert any("dòng gốc mang giá trị trường lặp «creat_gt»" in x for x in vp)


def test_xoay_thieu_cot_redcap_la_khong_do_duoc(tmp_path):
    _de_tai(tmp_path)
    dm = B.doc_danh_muc_tu_dien(tmp_path, "T")
    with pytest.raises(B.KhongDoDuoc, match="dạng dài"):
        B.xoay_dai_sang_rong(pd.DataFrame({"record_id": ["A"]}, dtype=str), dm)
    dm.nhom_lap = {}
    with pytest.raises(B.KhongDoDuoc, match="chưa khai nhóm lặp"):
        B.xoay_dai_sang_rong(_df([_dong("A", tuoi="50", so="0")]), dm)


def test_cli_xoay_ma_thoat_va_khong_ghi_khi_vi_pham(tmp_path, monkeypatch, capsys):
    goc = tmp_path / "repo"
    _de_tai(goc / "exports" / "DT", so_o=8)
    monkeypatch.setattr(B, "BASE", goc)
    ngoai = tmp_path / "ngoai"
    ngoai.mkdir()
    vao = ngoai / "dai.csv"
    pd.DataFrame(_du_lieu_f02(), columns=COT_DAI).to_csv(vao, index=False)
    assert B.main(["xoay", "--study", "DT", "--vao", str(vao), "--ra", str(goc / "ra.csv")]) == 3
    assert B.main(["xoay", "--study", "DT", "--vao", str(vao), "--ra", str(ngoai / "ra.txt")]) == 3
    assert B.main(["xoay", "--study", "DT", "--vao", str(ngoai / "khong.csv"), "--ra", str(ngoai / "r.csv")]) == 2
    assert B.main(["xoay", "--study", "DT", "--vao", str(vao), "--ra", str(ngoai / "rong.csv")]) == 0
    rong = pd.read_csv(ngoai / "rong.csv", dtype=str, keep_default_na=False)
    assert rong.loc[0, "creat_7_gt"] == "1.9" and rong.loc[0, "creat_7_ngay"] == "2026-12-01"
    bc = json.loads((ngoai / "rong_xoay_bao_cao.json").read_text(encoding="utf-8"))
    assert bc["dat"] is True and bc["tom_tat"]["nhom"]["creat"]["nhieu_nhat"] == 7
    _nl(goc / "exports" / "DT", [("creat", "ket_qua_creat", "creat_ngay", "6", "so_lan_creat")])
    assert B.main(["xoay", "--study", "DT", "--vao", str(vao), "--ra", str(ngoai / "rong6.csv")]) == 1
    assert not (ngoai / "rong6.csv").exists()
    assert json.loads((ngoai / "rong6_xoay_bao_cao.json").read_text(encoding="utf-8"))["dat"] is False
    assert "KHÔNG ghi bảng rộng" in capsys.readouterr().out
    (goc / "exports" / "DT" / B.TEP_NHOM_LAP).unlink()
    assert B.main(["xoay", "--study", "DT", "--vao", str(vao), "--ra", str(ngoai / "r2.csv")]) == 2


# ─────────────── (5) công cụ G3 hiểu nhóm lặp: ma trận MT-08 · thay bảng người soạn khi mở G3 qua CAPA ───────────────
# Đo 12/12/2026 trên bộ biến BTM v2 nháp: MT-08 báo «nhom_a lấy từ biến không có trong bộ biến: uacr_k_ngay» (cột ảo của
# nhóm lặp) ⇒ G3-AUTO-19 REVIEW oan; bảng G3 v1 do người soạn chặn mọi đường sinh bảng v2 dù G3 đã mở qua CAPA.

COT_MT = ["muc_tieu", "khai_niem", "vai_tro", "bien", "kieu", "cau_hoi", "cong_cu", "phan_tich_sap", "ghi_chu"]
COT_PS_MT = ["ten_bien", "nhan", "kieu", "dinh_nghia", "bien_nguon", "cong_thuc", "lap_k", "nhan_gia_tri",
             "nguoi_duyet"]


def _ma_tran_nhom_lap(d: Path) -> None:
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    with open(d / MT.TEP_PHAI_SINH, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COT_PS_MT)
        w.writerow(["egfr_k", "eGFR từng kết quả", "Định lượng", "x", "creat_k_gt tuoi", "creat_{k}_gt * 1", "1-creat",
                    "", ""])
    with open(d / MT.TEP_MA_TRAN, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COT_MT)
        w.writerow(["1", "eGFR", "ket_cuc_chinh", "egfr_k", "lien_tuc", "mục D", "phiếu", "§4", ""])


def _mt08(d: Path) -> list[str]:
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    return [v["noi_dung"] for v in MT.kiem(d, "T", meta={})["loi"] if v["ma"] == "MT-08"]


def test_ma_tran_nhan_cot_ao_nhom_lap_lam_nguon_bien_phai_sinh(tmp_path):
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    d = _de_tai(tmp_path / "d", so_o=4)
    _ma_tran_nhom_lap(d)
    assert _mt08(d) == []
    ao = MT.cot_ao_nhom_lap(d, MT.doc_bo_bien(d)[0])
    assert {"creat_1_gt", "creat_4_ngay", "creat_2_loai"} <= set(ao) and "creat_5_gt" not in set(ao)
    assert ao["creat_3_gt"]["Variable / Field Name"] == "creat_gt"
    # không khai nhóm lặp ⇒ creat_k_gt KHÔNG có thật (trường dài không tự thành cột rộng)
    (d / B.TEP_NHOM_LAP).unlink()
    assert any("creat_k_gt" in x for x in _mt08(d))
    # tệp nhóm lặp khai sai ⇒ không cộng cột ảo nào (lỗi khai báo do bien_phai_sinh báo), không sập
    _nl(d, [("cre_at", "ket_qua_creat", "cre_at_ngay", "4")])
    assert any("creat_k_gt" in x for x in _mt08(d))


def _bang_nguoi_soan_da_luu(tmp_path, *, trang_thai_capa="DA_PHAN_TICH", mo=True):
    """Đề tài giả: bảng G3 NGƯỜI SOẠN + sổ khoá G3 v1 có bản lưu bất biến; G3 đang mở bởi CAPA (mo=True)."""
    import hashlib  # noqa: PLC0415

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import bang_bien_g3 as BB  # noqa: PLC0415
    from test_dong_bo_xuyen_cong_20261115 import STUDY, _de_tai_e5  # noqa: PLC0415

    d, _, _ = _de_tai_e5(tmp_path)
    p = d / BB.ten_tep(STUDY)
    p.write_text("# bảng người soạn\n\n| Tên biến | Nhãn | Loại | Giá trị hợp lệ |\n|---|---|---|---|\n"
                 "| `tuoi` | Tuổi | số nguyên | 18 – 100 |\n", encoding="utf-8", newline="\n")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    luu = d / "qms" / "luu_tru" / "G3" / "v1"
    luu.mkdir(parents=True)
    (luu / p.name).write_bytes(p.read_bytes())
    e = {"bam": "x", "tep": [p.name], "khoa_luc": "2026-12-01T00:00:00Z", "phien_ban_hien_hanh": 1,
         "phien_ban": [{"so": 1, "trang_thai": "HIEN_HANH", "luu_tru": "luu_tru/G3/v1", "tep_sha256": {p.name: sha}}]}
    if mo:
        e.update(mo_boi_capa="CAPA-20261212-01", mo_luc="2026-12-12T00:00:00Z")
    (d / "qms" / "SO_KHOA.json").write_text(json.dumps({"schema": "so_khoa/v2", "cong": {"G3": e}}), encoding="utf-8",
                                                 newline="\n")
    (d / "qms" / "CAPA").mkdir()
    (d / "qms" / "CAPA" / "CAPA-20261212-01.json").write_text(
        json.dumps({"ma": "CAPA-20261212-01", "trang_thai": trang_thai_capa}), encoding="utf-8", newline="\n")
    return BB, d, STUDY, p, luu / p.name


def test_bang_nguoi_soan_chi_thay_khi_g3_mo_qua_capa_va_trung_ban_luu(tmp_path):
    BB, d, study, p, ban_luu = _bang_nguoi_soan_da_luu(tmp_path)
    goc = p.read_bytes()
    tep, tb, ma = BB.ghi(d, study, ghi_de=True)
    assert tep is None and ma == 1 and "KHÔNG BAO GIỜ ghi đè" in tb, "không cờ ⇒ giữ luật cũ"
    tep, tb, ma = BB.ghi(d, study, thay_ban_da_luu=True)
    assert tep == p and ma == 0 and "CHƯA DUYỆT" in tb and "luu_tru/G3/v1" in tb
    assert BB.trang_thai(d, study)["trang_thai"] == BB.CHUA_DUYET, "bản thay vào chưa phải nguồn người duyệt"
    assert ban_luu.read_bytes() == goc, "bản lưu bất biến không bị đụng"


@pytest.mark.parametrize(
    "bien_doi, mau",
    [
        ("khoa", "đang KHOÁ"),
        ("capa_dong", "không còn mở"),
        ("sua_sau_khoa", "khác bản lưu"),
        ("mat_ban_luu", "thiếu hoặc lệch"),
        ("khong_so", "chưa có sổ khoá"),
    ],
)
def test_bang_nguoi_soan_tu_choi_thay_khi_thieu_dieu_kien(tmp_path, bien_doi, mau):
    BB, d, study, p, ban_luu = _bang_nguoi_soan_da_luu(
        tmp_path, mo=bien_doi != "khoa", trang_thai_capa="DONG" if bien_doi == "capa_dong" else "DA_PHAN_TICH")
    if bien_doi == "sua_sau_khoa":
        p.write_text(p.read_text(encoding="utf-8") + "| `gioi` | Giới | chọn một | 1, Nam |\n", encoding="utf-8",
                     newline="\n")
    elif bien_doi == "mat_ban_luu":
        ban_luu.unlink()
    elif bien_doi == "khong_so":
        (d / "qms" / "SO_KHOA.json").unlink()
    truoc = p.read_bytes()
    tep, tb, ma = BB.ghi(d, study, thay_ban_da_luu=True)
    assert tep is None and ma == 1 and mau in tb
    assert p.read_bytes() == truoc and BB.trang_thai(d, study)["trang_thai"] == BB.NGUOI_SOAN
