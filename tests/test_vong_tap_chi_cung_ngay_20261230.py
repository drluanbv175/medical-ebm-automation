# -*- coding: utf-8 -*-
"""Vòng tạp chí: hai việc cùng ngày, dòng huỷ chưa ghi lại (người chấm độc lập cho 1.500 sổ giả làm theo lời máy)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_vong_tap_chi_20261230 as GOC  # noqa: E402
import test_vong_tap_chi_cham_lai_20261230 as CL  # noqa: E402

VT, BC, MA, NAY, NOP, SUA, NHAN, TU_CHOI = (GOC.VT, GOC.BC, GOC.MA, GOC.NAY, GOC.NOP, GOC.SUA, GOC.NHAN, GOC.TU_CHOI)
chay, out = GOC.chay, GOC.out
SUA_SO = CL.SUA_SO
LAI = {"loai": "nop_lai", "ngay": "2027-04-01", **BC}


def _huy(*so: int) -> list:
    return [{**SUA_SO, "so_thu_tu": i, "o": "huy"} for i in so]


def _tt(out: Path) -> str:
    return VT.doc_so(out, MA, NAY)[1]


def _cuoi(out: Path) -> dict:
    return VT._doc_ca(out, MA)["su_kien"][-1]


# ───── 1a: việc bị sót cùng ngày với dòng đã ghi
def test_sot_viec_cung_ngay_thi_van_co_loi(out: Path) -> None:
    """Sót lần nộp lại, thư quyết định cùng ngày đã ghi: lời máy phải kể cả các dòng của chính ngày ấy."""
    qd2 = {**SUA, "ngay": LAI["ngay"], "bang_chung": "thư số 2"}
    chay(out, NOP, SUA, qd2, {**NHAN, "ngay": "2027-05-01"})
    loi = " ".join(VT.ghi(MA, out, LAI, NAY))
    assert "huỷ các dòng từ ngày đó trở đi, từ dưới lên" in loi
    chay(out, *_huy(4, 3), LAI, qd2, {**LAI, "ngay": "2027-04-20", "bang_chung": "thư số 3"}, NHAN)
    assert _tt(out) == "nhan"


def test_bi_tu_choi_ma_cung_ngay_thi_chi_loi(out: Path) -> None:
    chay(out, NOP, SUA, {**TU_CHOI, "ngay": LAI["ngay"]})
    loi = " ".join(VT.ghi(MA, out, LAI, NAY))
    assert "sổ đã có việc cùng ngày 2027-04-01" in loi and "từ dưới lên" in loi
    assert "cùng ngày" not in " ".join(VT.ghi(MA, out, {**LAI, "ngay": "2027-04-02"}, NAY))


def test_ghi_viec_cung_ngay_thi_nhac_thu_tu(out: Path) -> None:
    chay(out, NOP, {**SUA, "ngay": LAI["ngay"]}, LAI)
    assert "cùng ngày với dòng #2, máy hiểu là việc này xảy ra sau" in _cuoi(out)["ghi_chu_may"]
    chay(out, {**NHAN, "ngay": "2027-05-02"})
    assert "cùng ngày" not in str(_cuoi(out).get("ghi_chu_may"))


def test_hai_dong_cung_ngay_ghi_nguoc_thi_neu_dung_cap(out: Path) -> None:
    """Thư quyết định hai ghi trước lần nộp lại cùng ngày: lần nộp lại sau đó bị từ chối, máy nêu đúng cặp ấy."""
    qd2 = {**SUA, "ngay": LAI["ngay"], "bang_chung": "thư số 2"}
    lai2 = {**LAI, "ngay": "2027-04-20", "bang_chung": "thư số 3"}
    chay(out, NOP, SUA, qd2, LAI)
    loi = " ".join(VT.ghi(MA, out, lai2, NAY))
    assert "#3 và #4 cùng ngày 2027-04-01; #4 xảy ra trước thì huỷ các dòng từ #3 trở đi" in loi
    chay(out, *_huy(4, 3), LAI, qd2, lai2)
    assert _tt(out) == "cho"
    assert "và #" not in " ".join(VT.ghi(MA, out, {**lai2, "ngay": "2027-04-21", "bang_chung": "thư số 4"}, NAY))


# ───── 1b: huỷ dòng để ghi bù rồi bỏ dở
@pytest.mark.parametrize("dong,huy", [((NOP,), (1,)), ((NOP, TU_CHOI, {**SUA, "ngay": "2027-04-02"}), (3,)),
                                      ((NOP, TU_CHOI, {"loai": "khieu_nai", "ngay": "2027-03-05", "ly_do_chu": "hiểu "
                                        "sai số liệu", **BC}), (3,))])
def test_huy_ma_chua_ghi_lai_thi_chua_bao_nop_noi_khac(out: Path, dong: tuple, huy: tuple) -> None:
    chay(out, *dong, *_huy(*huy))
    kq = VT.tinh(MA, out, NAY)
    assert _tt(out) in VT._NOP_DUOC and kq["khau"] == 0 and "chưa nộp nơi nào" in kq["viec"]
    assert f"#{huy[0]} (" in kq["chi_tiet"][0] and f"--so-thu-tu {huy[0]} --o xac_nhan" in kq["chi_tiet"][0]
    chay(out, {**SUA_SO, "so_thu_tu": huy[0], "o": "xac_nhan"})  # nhận là ghi nhầm thật
    assert VT.tinh(MA, out, NAY)["khau"] != 0


def test_da_ghi_lai_hay_thoi_huy_thi_het_nhac(out: Path) -> None:
    def con() -> list:
        return VT._huy_chua_ghi_lai(VT._doc_ca(out, MA))

    chay(out, NOP, TU_CHOI, *_huy(2, 1))
    assert [i for i, _ in con()] == [1, 2]
    chay(out, {**NOP, "ngay": "2027-01-11"})  # sửa ngày, cùng tạp chí
    assert [i for i, _ in con()] == [2]
    chay(out, TU_CHOI)
    assert con() == []
    chay(out, *_huy(6))
    assert [i for i, _ in con()] == [2, 6]
    chay(out, *_huy(7))  # huỷ chính dòng huỷ: thư còn hiệu lực
    assert con() == []


def test_huy_dong_ghi_trung_thi_khong_doi_ghi_lai(out: Path) -> None:
    chay(out, NOP, SUA, {**SUA, "bang_chung": "thư số 2"}, *_huy(3), {**TU_CHOI, "ngay": "2027-04-02"})
    assert VT._huy_chua_ghi_lai(VT._doc_ca(out, MA)) == []


# ───── 1c: ghi lại lần kiểm thể lệ
def test_ghi_lai_lan_kiem_the_le_thi_giu_ban_bai_hom_do(out: Path) -> None:
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    kiem = {"loai": "kiem_the_le", "ngay": "2027-01-08", "tap_chi": "Global Heart", **BC}
    bai.write_text("bài hôm kiểm\n", encoding="utf-8", newline="\n")
    os.utime(bai, (1.79e9, 1.79e9))
    chay(out, kiem)
    bam = _cuoi(out)["bam_bai"]
    bai.write_text("bài đã sửa về sau\n", encoding="utf-8", newline="\n")
    os.utime(bai, (1.802e9, 1.802e9))  # 07/02/2027, sau ngày kiểm
    assert "kiểm lại bản hiện tại" in " ".join(VT.ghi(MA, out, {**kiem, "tap_chi": "BMJ Open"}, NAY))
    chay(out, *_huy(1), kiem)
    assert _cuoi(out)["bam_bai"] == bam
    bai.unlink()
    loi = " ".join(VT.ghi(MA, out, {**kiem, "tap_chi": "BMJ Open"}, NAY))
    assert "không có tệp bài" in loi and "--tep-da-nop" not in loi


# ───── 1d: hai lần nộp lại cùng ngày
def _hai_lan(out: Path) -> tuple:
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    a, b = {**LAI, "bang_chung": "thư số A"}, {**LAI, "bang_chung": "thư số B"}
    kt = {"loai": "tra_lai_ky_thuat", "ngay": LAI["ngay"], "ly_do_chu": "thiếu bảng kiểm", **BC}
    chay(out, NOP, SUA)
    bai.write_text("bản A\n", encoding="utf-8", newline="\n")
    chay(out, a, kt)
    bai.write_text("bản B\n", encoding="utf-8", newline="\n")
    chay(out, b)
    bai.write_text("bản đang sửa\n", encoding="utf-8", newline="\n")
    chay(out, *_huy(5, 4, 3))
    return a, kt, b


def _bai(out: Path) -> str:
    return (out / _cuoi(out)["ban_chup"]).read_text(encoding="utf-8")


def test_hai_lan_cung_ngay_thi_lay_dung_ban_theo_bang_chung(out: Path) -> None:
    a, kt, b = _hai_lan(out)
    chay(out, a)
    assert _bai(out) == "bản A\n" and _cuoi(out)["ghi_lai_dong"] == 3 and not _cuoi(out).get("ban_khong_chac")
    chay(out, kt, {**b, "bang_chung": "thư B, bản in"})  # dòng A đã dùng rồi, chỉ còn B
    assert _bai(out) == "bản B\n" and _cuoi(out)["ban_khong_chac"] is True
    assert "chưa chắc là bài đã gửi" in _cuoi(out)["ghi_chu_may"]
    assert "không chắc là bài đã gửi" in VT._ban_da_nop(out, VT.doc_so(out, MA, NAY)[0])[1]


def test_khong_biet_la_lan_nao_thi_hoi(out: Path) -> None:
    _hai_lan(out)
    loi = " ".join(VT.ghi(MA, out, {**LAI, "bang_chung": "thư khác"}, NAY))
    assert "#3 là" in loi and "#5 là" in loi and "--tep-da-nop" in loi
    ban = out / VT._doc_ca(out, MA)["su_kien"][2]["ban_chup"]
    assert VT.ghi(MA, out, {**LAI, "bang_chung": "thư khác"}, NAY, tep_da_nop=ban) == []
    assert _bai(out) == "bản A\n"


# ───── lượt chấm của người mới: 2.300 sổ, tám điểm phải sửa
def test_con_dong_huy_truoc_do_thi_khong_nhan_nop_noi_khac(out: Path) -> None:
    chay(out, NOP, *_huy(1))
    khac = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-01"}
    loi = VT.ghi(MA, out, khac, NAY)
    assert "có thể là bài còn ở tạp chí khác" in loi[0] and "#1 (nop ngày" in loi[1]
    chay(out, {**khac, "ngay": NOP["ngay"], "bang_chung": "thư của BMJ"})  # cùng ngày: nhắc, không chặn
    assert "#1 (nop ngày" in _cuoi(out)["ghi_chu_may"]
    kq = VT.tinh(MA, out, NAY)
    assert kq["khau"] == 5 and any("#1 (nop" in x for x in kq["chi_tiet"])  # vẫn nhắc khi đang chờ nơi mới


def test_mot_dong_chi_tra_no_cho_mot_dong_huy(out: Path) -> None:
    """Bằng chứng nào cũng ghi «thư điện tử»: ghi lại hai dòng đầu không được xoá nợ của lần nộp thứ hai."""
    nop_b = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-02"}
    chay(out, NOP, TU_CHOI, nop_b, *_huy(3, 2, 1), NOP, TU_CHOI)
    assert [i for i, _ in VT._huy_chua_ghi_lai(VT._doc_ca(out, MA))] == [3]
    kq = VT.tinh(MA, out, NAY)
    assert kq["khau"] == 0 and kq["ten_khau"] == "Sổ chưa ghi lại đủ"
    chay(out, nop_b)
    assert VT._huy_chua_ghi_lai(VT._doc_ca(out, MA)) == []


def test_hai_lan_nop_cung_tap_chi_va_thu_khac_ket_qua(out: Path) -> None:
    moi = {**TU_CHOI, "ket_qua": "tu_choi_moi_nop_lai"}
    chay(out, NOP, moi, {**NOP, "ngay": "2027-04-02"}, *_huy(3, 2, 1), NOP)
    assert [i for i, _ in VT._huy_chua_ghi_lai(VT._doc_ca(out, MA))] == [2, 3]
    chay(out, {**TU_CHOI, "bang_chung": "thư khác"})
    assert [i for i, _ in VT._huy_chua_ghi_lai(VT._doc_ca(out, MA))] == [2, 3]


def test_ghi_di_ghi_lai_mot_viec_thi_mot_dong_tra_du(out: Path) -> None:
    chay(out, NOP, *_huy(1), NOP, *_huy(3), NOP)
    assert VT._huy_chua_ghi_lai(VT._doc_ca(out, MA)) == []


def test_nhan_dong_dung_roi_moi_huy_thi_van_con_no(out: Path) -> None:
    chay(out, NOP, {**SUA_SO, "so_thu_tu": 1, "o": "xac_nhan"}, *_huy(1))
    assert [i for i, _ in VT._huy_chua_ghi_lai(VT._doc_ca(out, MA))] == [1]
    chay(out, {**SUA_SO, "so_thu_tu": 1, "o": "xac_nhan"})
    assert VT._huy_chua_ghi_lai(VT._doc_ca(out, MA)) == []


def test_ban_chup_bi_sua_thi_lay_lai_khong_thanh_chac(out: Path) -> None:
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text("bản đã gửi\n", encoding="utf-8", newline="\n")
    chay(out, NOP)
    ban = out / _cuoi(out)["ban_chup"]
    ban.write_text("bị ai đó sửa\n", encoding="utf-8", newline="\n")
    chay(out, *_huy(1), NOP)
    assert _cuoi(out)["ban_khong_chac"] is True and "chưa chắc" in _cuoi(out)["ghi_chu_may"]
    chay(out, *_huy(3), NOP)  # lần ghi lại nữa không rửa được dấu không chắc
    assert _cuoi(out)["ban_khong_chac"] is True and _cuoi(out)["nguoi_dua_tep"] is False
    for q in (out / "BAI_DA_NOP").glob("*"):
        q.unlink()
    chay(out, *_huy(5), NOP)
    assert "đã huỷ không còn" in _cuoi(out)["ghi_chu_may"]


@pytest.mark.parametrize("nen,x,loi", [
    ((NOP, TU_CHOI), {**TU_CHOI, "bang_chung": "thư số 9"}, "đã kết thúc rồi"),
    ((NOP, GOC.RUT, {**NOP, "tap_chi": "BMJ Open", "ngay": GOC.RUT["ngay"]}),
     {**SUA, "tap_chi": "Global Heart", "ngay": GOC.RUT["ngay"]}, "không ghi lẫn"),
    ((NOP, GOC.RUT, {"loai": "noi_cu_dang", "tap_chi": "Global Heart", "ngay": GOC.RUT["ngay"], "noi_dang":
                     "10.5334/gh.9", **BC}), {**NOP, "tap_chi": "BMJ Open", "ngay": GOC.RUT["ngay"]}, "chưa gỡ bài")])
def test_loi_nao_cung_ngay_cung_co_loi_ghi_bu(out: Path, nen: tuple, x: dict, loi: str) -> None:
    chay(out, *nen)
    ra = [y for y in VT.ghi(MA, out, x, NAY) if loi in y]
    assert ra and VT.GHI_BU in ra[0]


def test_huy_dong_noi_cu_dang_thi_van_nhac(out: Path) -> None:
    chay(out, NOP, GOC.RUT, {"loai": "noi_cu_dang", "tap_chi": "Global Heart", "ngay": GOC.RUT["ngay"],
                             "noi_dang": "10.5334/gh.9", **BC}, *_huy(3))
    assert VT.tinh(MA, out, NAY)["khau"] == 0


def test_sua_dong_chon_dich_thi_bao_ho_so_con_ghi_ten_cu(out: Path) -> None:
    assert VT.dat_dich(MA, out, "Global Heart", "BS B", NAY) == []
    chay(out, {**SUA_SO, "so_thu_tu": 1, "o": "tap_chi", "gia_tri": "BMJ Open"})
    kq = VT.tinh(MA, out, NAY)
    assert "sổ ghi bác sĩ chọn «BMJ Open» mà hồ sơ còn ghi «Global Heart»" in kq["viec"]
    assert kq["lenh"][kq["lenh"].index("--dat-dich") + 1] == "BMJ Open"
    assert VT.dat_dich(MA, out, "BMJ Open", "BS B", NAY) == []
    assert "sổ ghi bác sĩ chọn" not in VT.tinh(MA, out, NAY)["viec"]
    chay(out, *_huy(3, 1))
    assert "lựa chọn tạp chí trong sổ đã huỷ" in VT.tinh(MA, out, NAY)["viec"]


def test_nhac_dung_so_dong_va_goi_ten_theo_tap_chi(out: Path) -> None:
    """Hai dòng huỷ cùng ngày khác tạp chí, bằng chứng mới: lấy đúng bản của tạp chí đang ghi."""
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    khac = {**NOP, "tap_chi": "BMJ Open", "bang_chung": "thư B"}
    for x, chu in ((NOP, "bản GH\n"), (khac, "bản BMJ\n")):
        bai.write_text(chu, encoding="utf-8", newline="\n")
        chay(out, x, *_huy(len(VT._doc_ca(out, MA)["su_kien"]) + 1 if VT.tep_so(out, MA).is_file() else 1))
    chay(out, {**NOP, "bang_chung": "thư chép lại"})
    assert _bai(out) == "bản GH\n" and _cuoi(out)["ghi_lai_dong"] == 1


def test_hai_thu_cung_ngay_doi_cho_thi_bai_con_o_tap_chi(out: Path) -> None:
    moi = {**TU_CHOI, "ket_qua": "tu_choi_moi_nop_lai", "ngay": SUA["ngay"], "bang_chung": "thư sáng"}
    chay(out, NOP, {**SUA, "bang_chung": "thư chiều"}, moi)
    ct = VT.tinh(MA, out, NAY)["chi_tiet"]
    assert any("#2 và #3 cùng ngày" in x and "xem giờ của hai thư" in x for x in ct)
    chay(out, *_huy(3), {**moi, "ngay": "2027-04-20"})
    assert not any("xem giờ của hai thư" in x for x in VT.tinh(MA, out, NAY)["chi_tiet"])


def test_con_dong_huy_chua_ghi_lai_thi_viec_dau_la_ghi_lai(out: Path) -> None:
    """Lần nộp lại ngày khác, bằng chứng khác không trả nợ cho dòng đã huỷ; bị từ chối rồi vẫn phải ghi lại đã."""
    chay(out, NOP, SUA, LAI, *_huy(3), {**LAI, "ngay": "2027-04-02", "bang_chung": "thư số 3"},
         {**TU_CHOI, "ngay": "2027-05-01"})
    r = VT.tinh(MA, out, NAY)
    assert r["khau"] == 0 and r["viec"].startswith("ghi lại vào sổ các dòng đã huỷ")
    chay(out, {**SUA_SO, "so_thu_tu": 3, "o": "xac_nhan"})
    assert VT.tinh(MA, out, NAY)["khau"] in (1, 2, 3, 4)
