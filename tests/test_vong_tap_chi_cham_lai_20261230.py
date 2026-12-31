# -*- coding: utf-8 -*-
"""Vòng tạp chí: các chốt thêm sau lượt chấm độc lập đủ 16 tiêu chí ngày 30/12/2026.

Để riêng khỏi `test_vong_tap_chi_20261230.py` cho mỗi đột biến chạy nhanh; dùng chung bộ dựng đề tài giả ở tệp đó.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_vong_tap_chi_20261230 as GOC  # noqa: E402

VT = GOC.VT
BC = GOC.BC
CU = GOC.CU
DANG = GOC.DANG
MA = GOC.MA
MO = GOC.MO
MOI = GOC.MOI
N1 = GOC.N1
NAY = GOC.NAY
NHAN = GOC.NHAN
NOP = GOC.NOP
RUT = GOC.RUT
SUA = GOC.SUA
TU_CHOI = GOC.TU_CHOI
_doi_so = GOC._doi_so
_san_sang = GOC._san_sang
chay = GOC.chay
khau = GOC.khau
out = GOC.out

# ── chấm lại 30/12/2026, lượt đủ 16 tiêu chí ──

def test_mot_bai_hai_ma_de_tai_thi_khong_nop_hai_noi(out: Path) -> None:
    chay(out, NOP)
    kia = out.parent / "DT-KIA"
    kia.mkdir()
    (kia / "study_meta.json").write_bytes((out / "study_meta.json").read_bytes())
    bai = kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md"
    bai.write_text(CU, encoding="utf-8", newline="\n")
    b = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-01-20"}
    loi = " ".join(VT.ghi("DT-KIA", kia, b, NAY))
    assert "Global Heart" in loi and MA in loi and not VT.tep_so(kia, "DT-KIA").exists()
    chay(out, SUA, {**TU_CHOI, "ngay": "2027-04-02"})  # nơi kia đã trả bài thì nộp được
    assert VT.ghi("DT-KIA", kia, {**b, "ngay": "2027-04-03"}, NAY) == []


def test_bai_khac_o_de_tai_khac_thi_khong_can(out: Path) -> None:
    chay(out, NOP)
    kia = out.parent / "DT-KIA"
    kia.mkdir()
    (kia / "study_meta.json").write_bytes((out / "study_meta.json").read_bytes())
    (kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md").write_text(MOI, encoding="utf-8", newline="\n")
    assert VT.ghi("DT-KIA", kia, {**NOP, "tap_chi": "BMJ Open"}, NAY) == []


def test_thu_muc_va_tep_khoa_la_lien_ket_thi_khong_dung(out: Path, tmp_path: Path) -> None:
    ngoai = tmp_path / "ngoai.txt"
    try:
        (out / ".VONG_TAP_CHI.khoa").symlink_to(ngoai)
        (out.parent / "DT-LK").symlink_to(out, target_is_directory=True)
    except OSError:
        pytest.skip("máy này không tạo được liên kết")
    assert VT.ghi(MA, out, NOP, NAY) and not ngoai.exists() and not VT.tep_so(out, MA).exists()
    assert [p.name for p in VT.cac_de_tai(out.parent)] == [MA]
    assert VT.main(["--exports", str(out.parent), "--study", "DT-LK"]) == 3


def test_loi_nao_cung_noi_cach_sua(out: Path) -> None:
    assert "ghi ngày việc đã xảy ra" in " ".join(VT.ghi(MA, out, {**NOP, "ngay": "2027-06-02"}, NAY))
    assert "lúc này ghi được: " in " ".join(VT.ghi(MA, out, SUA, NAY))
    chay(out, NOP)
    assert "YYYY-MM-DD" in " ".join(VT.ghi(MA, out, {**SUA, "han_sua": "30/6"}, NAY))


def test_ghi_ngay_mai_thi_khong_nhan(out: Path) -> None:
    """Đọc sổ thì cho lệch một ngày, ghi thì không."""
    assert "tương lai" in " ".join(VT.ghi(MA, out, {**NOP, "ngay": str(NAY + dt.timedelta(days=1))}, NAY))
    assert not VT.tep_so(out, MA).exists()


def test_ngay_khong_duoc_lui_so_voi_dong_ngay_truoc(out: Path) -> None:
    chay(out, NOP, SUA)
    assert VT.ghi(MA, out, {**TU_CHOI, "ngay": "2027-02-01"}, NAY)  # sau lần nộp nhưng trước thư đòi sửa
    assert len(VT.doc_so(out, MA, NAY)[0]) == 2


def test_go_o_mot_noi_khong_xoa_noi_kia(out: Path) -> None:
    def con_dang(tc: str, ngay: str) -> dict:
        return {"loai": "noi_cu_dang", "tap_chi": tc, "noi_dang": "10.5334/gh.9", "ngay": ngay, **BC}
    chay(out, NOP, RUT, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-02"}, {**RUT, "ngay": "2027-02-10"},
         con_dang("Global Heart", "2027-02-11"), con_dang("BMJ Open", "2027-02-12"),
         {"loai": "noi_cu_xong", "tap_chi": "Global Heart", "ly_do_chu": "đã gỡ", "ngay": "2027-02-13", **BC})
    assert VT.doc_so(out, MA, NAY)[0][-1]["_con_dang"] == ["BMJ Open"]


def test_rut_khieu_nai_thi_ve_da_ket_thuc_khong_phai_da_rut_bai(out: Path) -> None:
    chay(out, NOP, TU_CHOI, {"loai": "khieu_nai", "ngay": "2027-03-05", "ly_do_chu": "sai bảng", **BC},
         {**RUT, "ngay": "2027-03-06"})
    assert VT.doc_so(out, MA, NAY)[1] == "het"


def test_so_va_ban_chup_duoc_day_xuong_dia_truoc_khi_doi_ten(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    viec: list = []
    fs, rp = VT.os.fsync, VT.os.replace
    monkeypatch.setattr(VT.os, "fsync", lambda n: (viec.append("day"), fs(n))[1])
    monkeypatch.setattr(VT.os, "replace", lambda a, b: (viec.append(Path(b).name), rp(a, b))[1])
    chay(out, NOP)
    assert viec[:viec.index(VT.tep_so(out, MA).name)].count("day") >= 2 and viec.count("day") >= 3


def test_khong_xoa_duoc_tep_tam_sau_khi_so_da_ghi_thi_khong_bao_hong(out: Path, monkeypatch: pytest.MonkeyPatch
                                                                    ) -> None:
    def hong(*_: object, **__: object) -> None:
        raise PermissionError("tệp đang mở ở chương trình khác")
    monkeypatch.setattr(VT.Path, "unlink", hong)
    assert VT.ghi(MA, out, NOP, NAY) == [] and VT.doc_so(out, MA, NAY)[1] == "cho"


def test_phu_dinh_dung_xa_khong_che_cau_doi_ket_cuc() -> None:
    assert VT._doi_ket_cuc("We did not alter the title or the abstract, but the primary outcome was changed.")
    assert not VT._doi_ket_cuc("We have not changed the primary outcome.")


def test_hai_cho_sua_tay_nhan_mot_cho_thi_ban_sao_van_nguyen(out: Path) -> None:
    chay(out, NOP, SUA)
    sao = VT._tep_sao(out, MA).read_bytes()
    _doi_so(out, lambda d: (d["su_kien"][0].update(bang_chung="khác 1"), d["su_kien"][1].update(bang_chung="khác 2")))
    chay(out, {"loai": "sua_so", "so_thu_tu": 1, "o": "xac_nhan", "ly_do_chu": "đã đối chiếu thư gốc",
               "ngay": "2027-06-01", "nguoi": "BS B"})
    assert VT._tep_sao(out, MA).read_bytes() == sao
    d = VT._doc_ca(out, MA)  # sổ dài hơn bản sao mà chưa tin được thì không giục chép đè lên bản sao
    assert len(d["su_kien"]) > 2 and VT._sao_chua_du(out, MA, d) == []


def test_so_co_dong_khong_phai_su_kien_la_so_hong(out: Path) -> None:
    chay(out, NOP, SUA)
    dung = VT.tep_so(out, MA).read_bytes()
    _doi_so(out, lambda d: d["su_kien"].append("chữ lạc"))
    assert VT._doc_so_tai(VT.tep_so(out, MA), MA) is None and khau(out)["ten_khau"] == "Sổ hỏng"
    assert VT.khoi_phuc(MA, out)[0] == [] and VT.tep_so(out, MA).read_bytes() == dung


def _de_tai_kia(out: Path, ma: str = "DT-KIA") -> Path:
    kia = out.parent / ma
    kia.mkdir()
    (kia / "study_meta.json").write_bytes((out / "study_meta.json").read_bytes())
    (kia / f"G7_A8_MANUSCRIPT_EN_{ma}.md").write_text(CU, encoding="utf-8", newline="\n")
    return kia


B_OPEN = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-05-26"}


def test_bai_da_dang_o_ma_kia_thi_khong_nop_lai(out: Path) -> None:
    chay(out, NOP, NHAN, DANG)
    assert "không nộp hai nơi" in " ".join(VT.ghi("DT-KIA", _de_tai_kia(out), B_OPEN, NAY))


def test_ma_kia_da_nop_lai_ban_moi_thi_ban_cu_van_la_mot_bai(out: Path) -> None:
    kia = _de_tai_kia(out)
    chay(out, NOP, SUA)
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    chay(out, {"loai": "nop_lai", "ngay": "2027-04-01", **BC})
    assert "không nộp hai nơi" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))


def test_nop_lai_dung_bai_cua_ma_kia_cung_bi_chan(out: Path) -> None:
    kia = _de_tai_kia(out)
    bai = kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md"
    bai.write_text(MOI, encoding="utf-8", newline="\n")
    chay(out, NOP)
    for x in ({**NOP, "tap_chi": "BMJ Open"}, SUA):
        assert VT.ghi("DT-KIA", kia, x, NAY) == []
    bai.write_text(CU, encoding="utf-8", newline="\n")
    assert "không nộp hai nơi" in " ".join(VT.ghi("DT-KIA", kia, {"loai": "nop_lai", "ngay": "2027-04-01", **BC}, NAY))


@pytest.mark.parametrize("hong", ["mat", "hong"])
def test_so_cua_ma_kia_mat_hay_hong_thi_noi_lay_lai_truoc(out: Path, hong: str) -> None:
    kia = _de_tai_kia(out)
    chay(out, NOP)
    p = VT.tep_so(out, MA)
    p.unlink() if hong == "mat" else p.write_text("{hỏng", encoding="utf-8", newline="\n")
    loi = " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))
    assert MA in loi and "--khoi-phuc-so" in loi
    (kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md").write_text(MOI, encoding="utf-8", newline="\n")  # bài khác
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []


def test_huy_dong_rut_khi_bai_da_o_noi_khac_theo_ma_kia_thi_khong_nhan(out: Path) -> None:
    kia = _de_tai_kia(out)
    chay(out, NOP, RUT)
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []
    huy = {"loai": "sua_so", "so_thu_tu": 2, "o": "huy", "ly_do_chu": "ghi nhầm", "ngay": "2027-05-27", "nguoi": "BS B"}
    assert "DT-KIA" in " ".join(VT.ghi(MA, out, huy, NAY)) and VT.doc_so(out, MA, NAY)[1] == "da_rut"


def test_de_tai_thu_ban_chep_va_lien_ket_khong_chan_de_tai_that(out: Path) -> None:
    import shutil

    thu = _de_tai_kia(out, "TEST-A")
    (thu / "study_meta.json").write_text('{"study_kind": "synthetic_test"}', encoding="utf-8", newline="\n")
    pytest_thu = _de_tai_kia(out, "PYTEST-B")
    assert VT.ghi("TEST-A", thu, NOP, NAY) == VT.ghi("PYTEST-B", pytest_thu, NOP, NAY) == []
    chay(out, NOP, {"loai": "tra_lai_ky_thuat", "ly_do_chu": "sai mẫu", "ngay": "2027-02-01", **BC})
    shutil.copytree(out, out.parent / f"{MA} - bản sao")
    try:
        (out.parent / "DT-LK").symlink_to(out, target_is_directory=True)
    except OSError:
        pass
    chay(out, {"loai": "nop_lai", "ngay": "2027-02-02", **BC})


def test_vong_sua_hai_chi_dem_nhan_xet_cua_vong_hai(out: Path) -> None:
    chay(out, NOP, SUA, {"loai": "nop_lai", "ngay": "2027-04-01", **BC},
         {**SUA, "ket_qua": "sua_nho", "so_nhan_xet": 1, "ngay": "2027-05-01", "han_sua": "2027-06-30"})
    assert VT.kiem_phan_hoi(out, MA, VT.doc_so(out, MA, NAY)[0])["can"] == 1


def test_dang_cho_thi_khong_co_gi_de_gia_han(out: Path) -> None:
    chay(out, NOP)
    x = {"loai": "gia_han", "han_sua": "2027-07-01", "ngay": "2027-02-01", **BC}
    assert "không ghi được" in " ".join(VT.ghi(MA, out, x, NAY))


def test_noi_cu_go_xong_thi_nop_noi_moi_khong_can_xin(out: Path) -> None:
    chay(out, NOP, RUT, {**DANG, "ngay": "2027-02-05"}, {**RUT, "ngay": "2027-02-20", "bang_chung": "thư báo đã gỡ"})
    assert VT.doc_so(out, MA, NAY)[0][-1]["_con_dang"] == []
    chay(out, B_OPEN)


def test_rut_vi_loi_da_phat_hien_thi_noi_cu_van_con_duong(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": ""})
    chay(out, NOP, NHAN, DANG, {"loai": "phat_hien_loi", "ly_do_chu": "sai bảng 2", "ngay": "2027-05-21", **BC},
         {**RUT, "ngay": "2027-05-22", "cach_rut": "toa_soan"})
    assert VT.dat_dich(MA, out, "Global Heart", "BS B", dt.date(2027, 5, 23)) == []
    assert "từng đăng rồi rút bài này" in " ".join(khau(out, **MO)["chi_tiet"])


def test_ten_moi_khong_the_la_noi_bai_da_nop_hay_ten_dang_dung(out: Path) -> None:
    chay(out, NOP, TU_CHOI, B_OPEN)
    doi = {"loai": "doi_ten", "ngay": "2027-05-27", **BC}
    assert "nơi bài đã nộp" in " ".join(VT.ghi(MA, out, {**doi, "tap_chi": "Global Heart"}, NAY, xac_nhan_ten=True))
    assert "tên đang dùng" in " ".join(VT.ghi(MA, out, {**doi, "tap_chi": "BMJ Open"}, NAY, xac_nhan_ten=True))


def test_the_le_trong_nuoc_qua_han_hoac_ngay_la_thi_khong_coi_la_moi(out: Path, monkeypatch: pytest.MonkeyPatch,
                                                                     capsys: pytest.CaptureFixture[str]) -> None:
    import the_le_tap_chi as TL

    ten = "Tạp chí Y Dược Thực hành 175"
    assert TL.ngay_doc(ten) == dt.date(2026, 11, 19)
    assert [TL.qua_han(ten, dt.date(*n)) for n in ((2026, 11, 18), (2026, 11, 19), (2027, 2, 17), (2027, 2, 18))] == [
        True, False, False, True]
    assert TL.ngay_doc("Tạp chí chưa đọc") is None and TL.qua_han("Tạp chí chưa đọc", NAY)


def test_im_lang_tinh_ca_khi_dang_sua_ky_thuat(out: Path) -> None:
    chay(out, NOP, {"loai": "tra_lai_ky_thuat", "ly_do_chu": "sai mẫu", "ngay": "2027-01-20", **BC})
    assert VT.bai_hoc(out.parent, nay=NAY)["tap_chi"][0]["ngay_chua_tra_loi"] == (NAY - dt.date(2027, 1, 10)).days


@pytest.mark.parametrize("lam", ["sua", "mat"])
def test_ban_chup_bi_sua_hay_mat_thi_bao_ngay_khi_dang_cho(out: Path, lam: str) -> None:
    chay(out, NOP)
    assert not any("bản chụp" in x for x in khau(out)["chi_tiet"])
    p = out / VT.doc_so(out, MA, NAY)[0][0]["ban_chup"]
    p.write_text("khác", encoding="utf-8", newline="\n") if lam == "sua" else p.unlink()
    assert any("bản chụp" in x and "--tep-da-nop" in x for x in khau(out)["chi_tiet"])


def test_lien_ket_khong_dan_ra_ngoai_thu_muc(out: Path, tmp_path: Path) -> None:
    ngoai = tmp_path / "ngoai"
    ngoai.mkdir()
    (ngoai / ".quantrong.tam").write_text("giữ", encoding="utf-8", newline="\n")
    (ngoai / "mat.md").write_text("BÍ MẬT", encoding="utf-8", newline="\n")
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    noi = bai.read_bytes()
    bai.unlink()
    try:
        bai.symlink_to(ngoai / "mat.md")
    except OSError:
        pytest.skip("máy này không tạo được liên kết")
    assert "liên kết" in " ".join(VT.ghi(MA, out, NOP, NAY)) and not (out / "BAI_DA_NOP").exists()
    bai.unlink()
    bai.write_bytes(noi)
    chay(out, NOP, SUA)
    (ngoai / "p.json").write_text(json.dumps({"nhan_xet": [N1]}), encoding="utf-8", newline="\n")
    VT.tep_phan_hoi(out, MA, 1).symlink_to(ngoai / "p.json")
    assert "liên kết" in VT.kiem_phan_hoi(out, MA, VT.doc_so(out, MA, NAY)[0])["loi"][0]
    (out / "BAI_DA_NOP").rename(tmp_path / "cu")
    (out / "BAI_DA_NOP").symlink_to(ngoai, target_is_directory=True)
    VT.tep_so(out, MA).unlink()
    assert "liên kết" in VT.khoi_phuc(MA, out)[0][0] and (ngoai / ".quantrong.tam").exists()


def test_so_la_lien_ket_thi_khong_doc_ra_ngoai(out: Path, tmp_path: Path) -> None:
    chay(out, NOP)
    p = VT.tep_so(out, MA)
    p.rename(tmp_path / "so.json")
    try:
        p.symlink_to(tmp_path / "so.json")
        (out.parent / "DT-LK").symlink_to(out, target_is_directory=True)
    except OSError:
        pytest.skip("máy này không tạo được liên kết")
    assert khau(out)["ten_khau"] == "Sổ hỏng" and [x.name for x in VT._co_so(out.parent)] == [MA]


def test_ten_thu_muc_co_xuong_dong_khong_gia_duoc_dong_khac(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    la = "A\n✅ xong"
    try:
        out.rename(out.parent / la)
    except OSError:
        pytest.skip("máy này không đặt được tên đó")
    assert VT.main(["--exports", str(out.parent), "--study", la]) == 3
    assert VT.main(["--exports", str(out.parent), "--ban"]) == 0 and "\n✅ xong" not in capsys.readouterr().out
    d = out.parent / la
    for x in (NOP, TU_CHOI):
        assert VT.ghi(la, d, x, NAY) == []
    assert "\n" not in " ".join(VT.nhac_bai_hoc(out.parent, "DT-SAU", ["G4"], nay=NAY))


def test_thieu_ho_so_thi_noi_la_thieu(out: Path) -> None:
    (out / "study_meta.json").unlink()
    assert "chưa có study_meta.json" in VT.dat_dich(MA, out, "Global Heart", "BS B", NAY)[0]


@pytest.mark.parametrize("ten, duoc", [
    ("nop-bai-phan-hoi", False), ("ChatGPT", False), ("Opus 5.6", False), ("Codex", False), ("trợ lý", False),
    ("điều phối G9", False), ("dieu-phoi-g9", False), ("ma\u0301y", False), ("AI", False), ("", False),
    ("BS Nguyen Thi Ai", True), ("BS. Trần Văn B", True), ("BS Máy", False), ("GPT5", False), ("ChatGPT-5", False),
    ("nhóm AI", False), ("Cursor", False), ("Claude4", False), ("C l a u d e", False), ("N V B", True),
    ("Máy tính", False), ("BS. Phạm Văn Máy", True), ("BS NGUYEN THI AI", True), ("BS. Ái", True),
    ("opus5.6", False), ("Gemini2.5", False), ("agent_tap_chi", False), ("nop_bai_phan_hoi", False), ("ai", False),
    ("o3", False), ("hệ", False), ("TS. Claude Martin", True), ("ThS.BS. Lê Kimi", True), ("Lê Kimi", False),
    ("BS. Claude AI", False), ("BS. AI tạp chí", False), ("CN. Trợ lý Mai", True), ("Claudia Bao", True),
    ("Trợ lí ảo", False), ("Tác tử", False), ("Gemma", False), ("tự động", False), ("BS. Claude Code", False),
    ("bác sĩ", False), ("BS.", False), ("user", False), ("Bác sĩ Lan", True),
    ("Tran Thi Ai", True), ("Nguyễn Thị Thu Ai", True), ("Claude Thi Ai", False), ("Chat Ai", False),
    ("Trợ lý nghiên cứu", False), ("G.P.T", False), ("N.V.B", True), ("LLMs", False), ("Bao3 Nguyễn", True)])
def test_ten_may_khong_dung_ten_nguoi_bao(ten: str, duoc: bool) -> None:
    assert VT.la_nguoi(ten) is duoc


@pytest.mark.parametrize("tu, noi", [([NOP], "BMJ Open"), ([NOP, NHAN, DANG], "BMJ Open")])
def test_rut_khong_co_van_ban_thi_chua_phai_la_da_rut(out: Path, tu: list, noi: str) -> None:
    """Chấm 30/12/2026: rút qua điện thoại mà vẫn nộp nơi khác được. Đoán theo chữ thì vừa lọt vừa chặn oan."""
    chay(out, *tu)
    truoc = VT.doc_so(out, MA, NAY)[1]
    for cach in (None, "dien_thoai", "sẽ gửi thư"):
        loi = " ".join(VT.ghi(MA, out, {**RUT, "ngay": "2027-05-25", "cach_rut": cach}, NAY))
        assert "phải có văn bản" in loi and "gửi thư rút trước" in loi and "he_thong" in loi
    assert VT.ghi(MA, out, {**NOP, "tap_chi": noi, "ngay": "2027-05-26"}, NAY)
    assert VT.doc_so(out, MA, NAY)[1] == truoc
    chay(out, {**RUT, "ngay": "2027-05-25", "bang_chung": "thư rút gửi 25/05, chưa có thư trả lời của toà soạn"})


def test_bang_chung_noi_nguoc_loi_khai_da_rut_thi_khong_nhan(out: Path) -> None:
    chay(out, NOP)
    nguoc = ("gọi điện thoại cho thư ký toà soạn", "sẽ gửi thư rút tuần sau", "thư rút chưa gửi", "báo miệng 01/02",
             "thư rút đang soạn",
             "đã soạn thư rút, chưa kịp gửi", "bài đã gửi 01/11, thư rút chưa gửi", "thư rút sẽ gửi ngày 05/12",
             "đã gửi bài ngày 01/11; thư rút sẽ gửi tuần sau", "sẽ gửi ngày 05/12", "thư rút dự kiến gửi 05/12",
             "đã gửi thư nộp 01/11, đang soạn thư rút", "đã gửi thư rút cho trưởng khoa duyệt, chưa gửi tạp chí",
             "thư rút 05/12, chưa gửi",
             "thư rút soạn 05/12, chưa ký", "công văn rút số 12/BV, chưa gửi",
             "đã gửi email hỏi toà soạn, đang soạn thư rút", "đã gửi thư rút cho đồng tác giả ký, chưa gửi đi",
             "đã gửi email 01/12, thư rút chưa gửi",
             "đã gửi thư trả lời phản biện 01/12, thư rút đang soạn",
             "thư rút ký ngày 05/12, mai gửi", "email rút soạn 05/12 còn để nháp")
    for bc in nguoc:
        assert "thư rút chưa gửi, hoặc chỉ nêu lời nói" in " ".join(VT.ghi(MA, out, {**RUT, "bang_chung": bc}, NAY)), bc
    for bc in ("thư rút gửi 01/02, sau đó gọi điện thoại xác nhận", "email rút 01/02, toà soạn không trả lời email",
               "bấm rút trên hệ thống nộp bài 01/02, gọi điện thoại báo thêm", "thư rút 01/02, chưa có thư trả lời",
               "đã gửi thư rút 05/12, toà soạn chưa gửi xác nhận", "email rút 05/12, họ sẽ gửi giấy xác nhận",
               "thư rút gửi ngày 05/12, phí chưa gửi", "email rút 05/12, sẽ gửi thêm bản giấy", "đã gửi email 05/12, "
               "đang viết lại bài", "thư xin rút ngày 05/12, đang viết lại bài", "đã gửi đơn, sẽ gửi bản gốc",
               "đã gửi thư rút ngày 05/12, chưa gửi cho tạp chí khác",
               "bấm rút trên trang nộp bài, sẽ gửi phí sau", "trang nộp bài báo đã rút, phí chưa gửi",
               "đã rút bằng mail, đang chuẩn bị gửi nơi mới", "đã gửi thư rút 05/12, chưa gửi nơi khác"):
        assert not VT._rut_chua_xong(bc), bc
    chay(out, RUT)
    x = {"loai": "sua_so", "so_thu_tu": 2, "o": "bang_chung", "ly_do_chu": "ghi lại", "ngay": "2027-02-02",
         "nguoi": "BS B"}
    assert "thư rút chưa gửi" in " ".join(VT.ghi(MA, out, {**x, "gia_tri": "gọi điện thoại, chưa gửi thư"}, NAY))
    chay(out, {**x, "gia_tri": "thư rút gửi 01/02, mã 7"}, {**x, "so_thu_tu": 1, "gia_tri": "biên nhận, chưa gửi phí"})


# ── chấm lần nữa: thư mục chép, đổi tên; báo trước khi nộp ──
CHO_TRANG_THAI = {
    "cho": [NOP], "sua": [NOP, SUA], "nhan": [NOP, NHAN], "khieu_nai": [NOP, TU_CHOI, {
        "loai": "khieu_nai", "ly_do_chu": "sai bảng", "ngay": "2027-03-05", **BC}],
    "ky_thuat": [NOP, {"loai": "tra_lai_ky_thuat", "ly_do_chu": "sai mẫu", "ngay": "2027-01-20", **BC}],
    "dang_trai_y": [NOP, RUT, {**DANG, "ngay": "2027-02-05"}], "dang": [NOP, NHAN, DANG],
    "co_loi": [NOP, NHAN, DANG, {"loai": "phat_hien_loi", "ly_do_chu": "sai bảng 2", "ngay": "2027-05-21", **BC}]}


@pytest.mark.parametrize("tt", sorted(CHO_TRANG_THAI))
def test_ma_kia_dang_giu_bai_o_trang_thai_nao_cung_chan(out: Path, tt: str) -> None:
    kia = _de_tai_kia(out)
    chay(out, *CHO_TRANG_THAI[tt])
    assert VT.doc_so(out, MA, NAY)[1] == tt
    assert "không nộp hai nơi" in " ".join(VT.ghi("DT-KIA", kia, {**B_OPEN, "ly_do_chu": "cứ nộp"}, NAY))
    assert not VT.tep_so(kia, "DT-KIA").exists()


def test_bang_thu_tu_su_kien_dung_nhu_da_dinh() -> None:
    """Đổi bảng này là đổi luật của vòng: phải sửa ở đây có chủ ý, không trôi theo mã."""
    duoc = ("chua", "het", "da_rut", "dung", "thu_hoi")
    giu = ("cho", "sua", "nhan", "ky_thuat", "khieu_nai", "dang", "dang_trai_y", "co_loi")
    dinh = {"chon_dich": duoc, "kiem_the_le": duoc, "nop": (*duoc, "dang_trai_y"), "tra_lai_ky_thuat": ("cho",),
            "quyet_dinh": ("cho", "sua", "nhan", "het", "ky_thuat", "khieu_nai"), "khieu_nai": ("het",),
            "gia_han": ("sua",), "nop_lai": ("sua", "ky_thuat"), "rut": giu, "dang": ("nhan", "da_rut"),
            "phat_hien_loi": ("dang",), "dinh_chinh": ("dang", "co_loi"), "doi_ten": giu,
            "dung": ("chua", "het", "da_rut", "dang_trai_y"),
            "bai_hoc": ("dang", "het", "da_rut", "dung", "thu_hoi", "dang_trai_y", "co_loi")}
    for k, v in dinh.items():
        assert set(VT.SU_KIEN[k][1]) == set(v), k
    assert set(VT.SU_KIEN) - set(dinh) == {"noi_cu_dang", "noi_cu_xong", "xet_dau", "sua_so"}


def _chep(out: Path, ten: str, bo_so: bool = False) -> Path:
    import shutil

    moi = out.parent / ten
    shutil.copytree(out, moi)
    (moi / f"G7_A8_MANUSCRIPT_EN_{MA}.md").rename(moi / f"G7_A8_MANUSCRIPT_EN_{ten}.md")
    return moi


def test_chep_thu_muc_thanh_de_tai_moi_van_la_mot_bai(out: Path) -> None:
    chay(out, {"loai": "chon_dich", "tap_chi": "Global Heart", "ngay": "2027-01-02", "nguoi": "BS B"})
    kia = _chep(out, "DT-HAI")
    assert VT.ghi("DT-HAI", kia, NOP, NAY) == []
    assert "DT-HAI" in " ".join(VT.ghi(MA, out, B_OPEN, NAY)) and VT.doc_so(out, MA, NAY)[1] == "chua"


def test_ban_chep_de_danh_khong_chan_de_tai_khac(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    _chep(out, f"{MA} - Copy")
    kia = _de_tai_kia(out)
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []


def test_doi_ten_thu_muc_thi_noi_ro_va_van_chan_bai_trung(out: Path) -> None:
    chay(out, NOP)
    kia = _de_tai_kia(out)
    moi = out.rename(out.parent / "DT-TEN-MOI")
    assert "không nộp hai nơi" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))
    kq = VT.tinh("DT-TEN-MOI", moi, NAY)
    assert kq["ten_khau"] == "Sổ hỏng" and f"mang mã {MA}" in kq["chi_tiet"][0]
    assert f"đổi lại thành {MA}" in VT.khoi_phuc("DT-TEN-MOI", moi)[0][0]
    moi.rename(out)
    assert VT.doc_so(out, MA, NAY)[1] == "cho"


def test_bao_truoc_khi_nop_chu_khong_doi_toi_luc_ghi(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": ""})
    assert "bác sĩ nộp bài" in khau(out, **MO)["viec"]
    kia = _de_tai_kia(out)
    assert VT.ghi("DT-KIA", kia, {**NOP, "tap_chi": "BMJ Open"}, NAY) == []
    kq = khau(out, **MO)
    assert kq["khau"] == 4 and kq["viec"].startswith("chưa nộp được") and "DT-KIA" in kq["viec"] and not kq["lenh"]


def test_noi_cu_cua_ma_kia_con_dang_thi_phai_xin_phep(out: Path) -> None:
    kia = _de_tai_kia(out)
    chay(out, NOP, RUT, {"loai": "noi_cu_dang", "tap_chi": "Global Heart", "noi_dang": "10.5334/gh.9",
                         "ngay": "2027-02-11", **BC})
    assert "đã biết và đồng ý" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))
    assert VT.ghi("DT-KIA", kia, {**B_OPEN, "ly_do_chu": "ban biên tập BMJ Open đồng ý ngày 20/05"}, NAY) == []


def test_thu_moi_nop_lai_toi_khi_bai_da_o_noi_khac_thi_ghi_duoc_va_bao(out: Path) -> None:
    kia = _de_tai_kia(out)
    chay(out, NOP, TU_CHOI)
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []
    chay(out, {"loai": "khieu_nai", "ly_do_chu": "sai bảng", "ngay": "2027-05-27", **BC})
    assert "DT-KIA" in VT._doc_ca(out, MA)["su_kien"][-1]["ghi_chu_may"]


def test_so_cu_ma_khong_con_ban_sao_thi_khong_bao_da_khoi_phuc(out: Path) -> None:
    chay(out, NOP, RUT)
    cu = VT.tep_so(out, MA).read_bytes()
    chay(out, B_OPEN)
    VT.tep_so(out, MA).write_bytes(cu)
    VT._tep_sao(out, MA).unlink()
    assert "không còn bản sao" in VT.khoi_phuc(MA, out)[0][0]


def test_cach_rut_ghi_nham_thi_sua_duoc(out: Path) -> None:
    chay(out, NOP, RUT)
    x = {"loai": "sua_so", "so_thu_tu": 2, "o": "cach_rut", "ly_do_chu": "ghi lại", "ngay": "2027-02-02",
         "nguoi": "BS B"}
    assert "một trong" in " ".join(VT.ghi(MA, out, {**x, "gia_tri": "miệng"}, NAY))
    chay(out, {**x, "gia_tri": "he_thong"})
    assert VT.doc_so(out, MA, NAY)[0][1]["cach_rut"] == "he_thong"


def test_test_nhanh_la_de_tai_that_va_sai_duong_exports_thi_noi(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert not VT._de_tai_thu(out.parent / "test-nhanh-cum-A") and VT._de_tai_thu(out.parent / "test-abc")
    assert VT.main(["--ban", "--exports", str(out / "khong-co")]) == 3 and "--exports" in capsys.readouterr().err


def test_de_tai_la_lien_ket_ra_ngoai_thi_khong_doc(out: Path, tmp_path: Path) -> None:
    kia = _de_tai_kia(out)
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []
    kia.rename(tmp_path / "DT-KIA")
    try:
        kia.symlink_to(tmp_path / "DT-KIA", target_is_directory=True)
    except OSError:
        pytest.skip("máy này không tạo được liên kết")
    chay(out, NOP)


# ── chấm lần ba: đổi tên rồi dựng lại, lập lại sổ, thư mục lồng, đổi cả tên tệp ──
def _dung_lai(out: Path) -> Path:
    """Đề tài đổi tên thành «…-cu», rồi có lại thư mục mang mã cũ, chưa có sổ."""
    cu = out.rename(out.parent / f"{MA}-cu")
    out.mkdir()
    for t in ("study_meta.json", f"G7_A8_MANUSCRIPT_EN_{MA}.md"):
        (out / t).write_bytes((cu / t).read_bytes())
    return cu


def test_doi_ten_roi_dung_lai_thu_muc_cu_van_la_mot_bai(out: Path) -> None:
    chay(out, NOP)
    kia = _de_tai_kia(out)
    _dung_lai(out)
    for ma, d in ((MA, out), ("DT-KIA", kia)):
        loi = " ".join(VT.ghi(ma, d, B_OPEN, NAY))
        assert "không nộp hai nơi" in loi and f"đề tài {MA}-cu" in loi, ma
    # sổ mới của thư mục dựng lại không phải là sổ cũ: thư mục đổi tên vẫn phải xét
    chay(out, {"loai": "chon_dich", "tap_chi": "BMJ Open", "ngay": "2027-05-20", "nguoi": "BS B"})
    assert f"đề tài {MA}-cu" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))


def test_ban_chep_co_them_dong_thi_khong_phai_ban_chep_de_danh(out: Path) -> None:
    chay(out, {"loai": "chon_dich", "tap_chi": "Global Heart", "ngay": "2027-01-02", "nguoi": "BS B"})
    sao = _chep(out, f"{MA} - Copy")
    (sao / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(CU, encoding="utf-8", newline="\n")
    assert VT.ghi(MA, sao, NOP, NAY) == []  # ghi nhầm vào bản chép
    kia = _de_tai_kia(out)
    assert "không nộp hai nơi" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))


def test_ban_chep_luc_dang_cho_khong_chan_khi_so_that_da_ket_thuc(out: Path) -> None:
    chay(out, NOP)
    _chep(out, f"{MA} - Copy")
    chay(out, TU_CHOI)
    assert VT.ghi("DT-KIA", _de_tai_kia(out), B_OPEN, NAY) == []


def _mat_het_so(out: Path) -> None:
    for p in (VT.tep_so(out, MA), VT._tep_sao(out, MA)):
        p.unlink()


def test_ma_kia_lap_lai_so_ma_chua_ghi_lai_lan_nop_thi_van_chan(out: Path) -> None:
    chay(out, NOP)
    kia = _de_tai_kia(out)
    _mat_het_so(out)
    dich = {"loai": "chon_dich", "tap_chi": "Global Heart", "ngay": "2027-05-20", "nguoi": "BS B"}
    assert VT.ghi(MA, out, dich, NAY, lap_lai=True) == []
    assert "ghi nốt ở đề tài đó trước" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))
    dau = VT._dau_nop(out)[0]
    x = {"loai": "xet_dau", "dau": dau, "ly_do_chu": "lần đó đã huỷ", "ngay": "2027-05-21", "nguoi": "BS B"}
    assert VT.ghi(MA, out, x, NAY) == [] == VT.ghi("DT-KIA", kia, B_OPEN, NAY)


def test_ghi_lai_lan_nop_cu_khi_bai_da_sua_thi_van_nho_bai_cu(out: Path) -> None:
    chay(out, NOP)
    kia = _de_tai_kia(out)
    _mat_het_so(out)
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    assert VT.ghi(MA, out, NOP, NAY, lap_lai=True) == []
    assert "không nộp hai nơi" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))


def test_thu_muc_long_mot_tang_va_ten_bat_dau_bang_test_van_xet(out: Path) -> None:
    chay(out, NOP)
    kia, cat = _de_tai_kia(out), out.parent / "da-nop"
    cat.mkdir()
    out.rename(cat / MA)
    loi = " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))
    assert "không nộp hai nơi" in loi and f"da-nop/{MA}" in loi
    (cat / MA).rename(out)
    thu = _de_tai_kia(out, "test-hiv-cong-dong")
    chay(out, TU_CHOI)
    assert VT.ghi("test-hiv-cong-dong", thu, {**NOP, "ngay": "2027-03-02"}, NAY) == []
    assert "test-hiv" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))


def _doi_ca_ten_tep(out: Path, ten: str) -> Path:
    moi = _chep(out, ten)
    for p in [*moi.rglob("*")]:
        if p.is_file() and MA in p.name:
            p.rename(p.with_name(p.name.replace(MA, ten)))
    return moi


def test_chep_roi_doi_ca_ten_tep_thi_noi_dung_va_khong_giu_oan(out: Path) -> None:
    chay(out, NOP)
    hai = _doi_ca_ten_tep(out, "DT-HAI")
    kq = VT.tinh("DT-HAI", hai, NAY)
    assert kq["ten_khau"] == "Sổ hỏng" and f"mang mã {MA}" in kq["chi_tiet"][0] and "cả tệp ẩn" in kq["chi_tiet"][0]
    assert "OneDrive" not in " ".join(kq["chi_tiet"])
    assert f"mang mã {MA}" in VT.khoi_phuc("DT-HAI", hai)[0][0]
    chay(out, TU_CHOI)
    assert VT.ghi(MA, out, B_OPEN, NAY) == []  # bản chép không giữ oan đề tài gốc
    # làm theo lời máy thì đề tài mới ghi được
    for p in [*hai.glob("VONG_TAP_CHI*"), *hai.glob(".VONG_TAP_CHI*")]:
        p.unlink()
    (hai / "BAI_DA_NOP").rename(out.parent.parent / "cat-di")
    assert "không nộp hai nơi" in " ".join(VT.ghi("DT-HAI", hai, {**B_OPEN, "tap_chi": "Global Health"}, NAY))


def test_doi_ten_roi_mat_so_chinh_thi_van_chi_ra_ban_sao(out: Path) -> None:
    chay(out, NOP)
    moi = out.rename(out.parent / "DT-MOI")
    VT.tep_so(moi, MA).unlink()
    kq = VT.tinh("DT-MOI", moi, NAY)
    assert f"đổi lại thành {MA}" in kq["chi_tiet"][0]
    assert f"đổi lại thành {MA}" in VT.khoi_phuc("DT-MOI", moi)[0][0]
    moi.rename(out)
    assert VT.khoi_phuc(MA, out)[0] == [] and VT.doc_so(out, MA, NAY)[1] == "cho"


def test_so_cua_minh_hong_thi_khong_do_cho_so_mang_ma_khac(out: Path) -> None:
    chay(out, NOP)
    khac = VT.tep_so(out, "DT-KHAC")
    khac.write_bytes(VT.tep_so(out, MA).read_bytes().replace(MA.encode(), b"DT-KHAC"))
    VT.tep_so(out, MA).write_text("{hỏng", encoding="utf-8", newline="\n")
    assert VT._ma_la(out, MA) == ""
    VT._tep_sao(out, MA).unlink()
    assert VT._ma_la(out, MA) == ""
    VT.tep_so(out, MA).unlink()
    assert VT._ma_la(out, MA) == "DT-KHAC"


def _bai_dai(hat: int, tu: int = 1500) -> str:
    """Bài giả đủ dài để so: chữ có dấu, chia đoạn, lặp lại được theo hạt giống."""
    import random

    rd = random.Random(hat)
    vong = [a + b + c for a in ("ng", "Tr", "ph", "h", "b") for b in ("ư", "ệ", "ô", "a", "ấ")
            for c in ("n", "m", "", "c")]
    ds = [rd.choice(vong) for _ in range(tu)]
    return "\n\n".join(" ".join(ds[k:k + 60]) + "." for k in range(0, tu, 60)) + "\n"


def _docx(p: Path, dai: str) -> Path:
    import zipfile

    with zipfile.ZipFile(p, "w") as z:
        z.writestr("word/document.xml", "".join(f"<w:p><w:r><w:t>{d}</w:t></w:r></w:p>" for d in dai.split("\n")))
    return p


@pytest.mark.parametrize("dang", ["docx", "crlf", "hoa", "nfd", "hinh", "so_mu", "dam", "sua_it", "utf16",
                                  "sua_mot_phan_bay"])
def test_mot_bai_luu_dang_khac_hay_sua_it_van_la_mot_bai(out: Path, tmp_path: Path, dang: str) -> None:
    import unicodedata as U

    dai = _bai_dai(1)
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    bai.write_text(dai, encoding="utf-8", newline="\n")
    w = _docx(tmp_path / "ban gui.DOCX", dai) if dang == "docx" else None
    assert VT.ghi(MA, out, NOP, NAY, tep_da_nop=w) == []
    kia = _de_tai_kia(out)
    tu = dai.split(" ")
    noi = {"crlf": dai.replace("\n", "\r\n"), "hoa": dai.upper(), "nfd": U.normalize("NFD", dai),
           "hinh": dai.replace("\n\n", "\n\n![Hình 1. Sơ đồ người bệnh đi qua các bước](h/a.png)\n\n"),
           "so_mu": dai.replace(".", "¹."), "dam": dai.replace(tu[9] + " ", f"**{tu[9]}** "),
           "sua_mot_phan_bay": " ".join("khác" if k % 7 == 0 else t for k, t in enumerate(tu)),
           "sua_it": " ".join("khác" if k % 25 == 0 else t for k, t in enumerate(tu))}.get(dang, dai)
    (kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md").write_bytes(noi.encode("utf-16" if dang == "utf16" else "utf-8"))
    loi = " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))
    assert "bài này giống" in loi and MA in loi and "ly_do_chu" in loi
    # máy ước chứ không biết chắc: người nói rõ là hai bài khác nhau thì ghi được
    assert VT.ghi("DT-KIA", kia, {**B_OPEN, "ly_do_chu": "bài về tuân trị, bài kia về chi phí"}, NAY) == []


def test_hai_bai_chung_mot_nua_so_chu_thi_khong_can(out: Path) -> None:
    """Hai bài của cùng một nhóm hay chép nhau phần phương pháp: chung tới nửa bài vẫn là hai bài."""
    chung = _bai_dai(7, 1500)
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(_bai_dai(1) + chung, encoding="utf-8", newline="\n")
    chay(out, NOP)
    kia = _de_tai_kia(out)
    b = kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md"
    b.write_text(_bai_dai(2) + chung, encoding="utf-8", newline="\n")
    assert 0.25 < VT._giong(VT._net(b), VT._net(out / f"G7_A8_MANUSCRIPT_EN_{MA}.md")) < 0.4
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []


def test_nhan_ra_ca_bai_chi_dai_tram_tu(out: Path) -> None:
    dai = _bai_dai(3, 110)
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(dai, encoding="utf-8", newline="\n")
    chay(out, NOP)
    kia = _de_tai_kia(out)
    (kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md").write_text(dai + "Xin cảm ơn.\n", encoding="utf-8", newline="\n")
    assert "bài này giống" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))


def test_bai_ngan_chia_theo_so_cum_co_that(tmp_path: Path) -> None:
    a, b = tmp_path / "a.md", tmp_path / "b.md"
    a.write_text(_bai_dai(3, 60), encoding="utf-8", newline="\n")
    b.write_text(_bai_dai(3, 60) + "Xin cảm ơn.\n", encoding="utf-8", newline="\n")
    assert VT._giong(VT._net(a), VT._net(b)) > 0.9


def test_duoi_docx_viet_hoa_o_de_tai_dang_ghi(out: Path, tmp_path: Path) -> None:
    import zipfile

    dai = _bai_dai(5)
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(dai, encoding="utf-8", newline="\n")
    chay(out, NOP)
    t = tmp_path / "BAI GUI.DOCX"
    with zipfile.ZipFile(t, "w") as z:
        z.writestr("word/document.xml", "".join(f"<w:p><w:r><w:t>{d}</w:t></w:r></w:p>" for d in dai.split("\n") if d))
    assert "bài này giống" in " ".join(VT.ghi("DT-KIA", _de_tai_kia(out), B_OPEN, NAY, tep_da_nop=t))


def test_de_tai_kia_nop_tep_khong_doc_duoc_thi_noi_chua_so(out: Path, tmp_path: Path) -> None:
    t = tmp_path / "bai.pdf"
    t.write_bytes(b"%PDF-1.7 khong doc duoc")
    assert VT.ghi(MA, out, NOP, NAY, tep_da_nop=t) == []
    kia = _de_tai_kia(out)
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []
    assert f"của đề tài {MA}" in " ".join(VT._cau_chua_so(kia, NAY))
    ghi_chu = VT._doc_ca(kia, "DT-KIA")["su_kien"][-1]["ghi_chu_may"]
    assert f"chưa so được với bài đang ở tạp chí của đề tài {MA}" in ghi_chu
    ba = _de_tai_kia(out, "DT-BA")  # bài kia đã bị từ chối thì không còn gì phải so
    assert VT.ghi(MA, out, TU_CHOI, NAY) == [] and VT.ghi("DT-KIA", kia, {**TU_CHOI, "ngay": "2027-05-27"}, NAY) == []
    assert VT.ghi("DT-BA", ba, {**B_OPEN, "ngay": "2027-05-28"}, NAY) == []
    assert "chưa so được" not in str(VT._doc_ca(ba, "DT-BA")["su_kien"][-1].get("ghi_chu_may"))


def test_khau_bon_noi_chua_so_truoc_khi_bac_si_bam_nop(out: Path, monkeypatch) -> None:
    """Đề tài kia không giữ tệp bài nào: phải nói ở khâu nộp, không đợi tới lúc ghi."""
    kia = _de_tai_kia(out)
    (kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md").unlink()
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": ""})
    r = khau(out, **MO)
    assert r["khau"] == 4 and "chưa so được với bài đang ở tạp chí của đề tài DT-KIA" in " ".join(r["chi_tiet"])


def test_neu_ly_do_san_thi_van_ghi_lai_loi_nhac_giong(out: Path) -> None:
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(_bai_dai(1), encoding="utf-8", newline="\n")
    chay(out, NOP)
    kia = _de_tai_kia(out)
    (kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md").write_text(_bai_dai(1) + "Khác.\n", encoding="utf-8", newline="\n")
    assert VT.ghi("DT-KIA", kia, {**B_OPEN, "ly_do_chu": "nộp lần đầu"}, NAY) == []
    assert "máy vẫn thấy bài này giống" in VT._doc_ca(kia, "DT-KIA")["su_kien"][-1]["ghi_chu_may"]


SUA_SO = {"loai": "sua_so", "ly_do_chu": "ghi nhầm", "ngay": "2027-05-25", "nguoi": "BS B"}


def test_sua_nhan_thanh_sua_nho_thi_loi_may_dan_duoc_toi_noi(out: Path) -> None:
    chay(out, NOP, NHAN)
    sai = " ".join(VT.ghi(MA, out, {**SUA_SO, "so_thu_tu": 2, "o": "ket_qua", "gia_tri": "sua_nho"}, NAY))
    assert "sửa so_nhan_xet trước, ket_qua sau" in sai
    chay(out, {**SUA_SO, "so_thu_tu": 2, "o": "so_nhan_xet", "gia_tri": 3},
         {**SUA_SO, "so_thu_tu": 2, "o": "ket_qua", "gia_tri": "sua_nho"})
    assert VT.doc_so(out, MA, NAY)[1] == "sua"


@pytest.mark.parametrize("sai", [{"ngay": ""}, {"ngay": "25/5/2027"}, {"ngay": "2099-01-01"}, {"ly_do_chu": ""},
                                 {"nguoi": ""}, {"nguoi": "Claude"}, {"o": "ly_doo"}, {"gia_tri": ""}])
def test_sua_so_go_thieu_mot_o_thi_khong_bao_huy_dong_nao(out: Path, sai: dict) -> None:
    """Chấm 30/12/2026: quên --ngay mà máy bảo huỷ #3, dòng không có trong sổ."""
    chay(out, NOP, TU_CHOI)
    loi = VT.ghi(MA, out, {**SUA_SO, "so_thu_tu": 2, "o": "ly_do", "gia_tri": "ngoai_pham_vi", **sai}, NAY)
    assert loi and "huỷ #" not in " ".join(loi)


def test_ghi_bu_thu_bi_sot_thi_may_chi_loi(out: Path) -> None:
    chay(out, NOP, NHAN)
    assert "huỷ các dòng từ ngày đó trở đi, từ dưới lên" in " ".join(VT.ghi(MA, out, SUA, NAY))
    chay(out, {**SUA_SO, "so_thu_tu": 2, "o": "huy"}, SUA, {"loai": "nop_lai", "ngay": "2027-04-01", **GOC.BC}, NHAN)
    assert VT.doc_so(out, MA, NAY)[1] == "nhan"


def test_ghi_lai_lan_nop_da_huy_thi_giu_dung_ban_da_gui(out: Path, tmp_path: Path) -> None:
    """Chấm 30/12/2026: sửa tên tạp chí theo lời máy xong, bài đang sửa dở bị chụp thành bản đã nộp hôm trước."""
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    bai.write_text(CU, encoding="utf-8", newline="\n")
    chay(out, NOP, SUA)
    bai.write_text(MOI, encoding="utf-8", newline="\n")
    chay(out, *({**SUA_SO, "so_thu_tu": i, "o": "huy"} for i in (2, 1)), {**NOP, "tap_chi": "BMJ Open"})
    x = VT._doc_ca(out, MA)["su_kien"][-1]
    assert (out / x["ban_chup"]).read_text(encoding="utf-8") == CU and "bản bài đã chụp ở #1" in x["ghi_chu_may"]
    assert (x["ngon_ngu"], x["nguoi_dua_tep"]) == ("en", False)
    # đưa thẳng tệp thì theo tệp đó; khác ngày là lần nộp khác, lấy bài đang có
    khac = tmp_path / "gui.md"
    khac.write_text("bản tôi đã gửi thật\n", encoding="utf-8", newline="\n")
    chay(out, {**SUA_SO, "so_thu_tu": 5, "o": "huy"})
    assert VT.ghi(MA, out, NOP, NAY, tep_da_nop=khac) == []
    y = VT._doc_ca(out, MA)["su_kien"][-1]
    assert (out / y["ban_chup"]).read_text(encoding="utf-8") == "bản tôi đã gửi thật\n"
    chay(out, {**SUA_SO, "so_thu_tu": 7, "o": "huy"})
    assert "có thể là bài còn ở tạp chí khác" in VT.ghi(MA, out, {**NOP, "ngay": "2027-01-20"}, NAY)[0]
    chay(out, *({**SUA_SO, "so_thu_tu": i, "o": "xac_nhan"} for i in (2, 5, 7)), {**NOP, "ngay": "2027-01-20"})
    assert (out / VT._doc_ca(out, MA)["su_kien"][-1]["ban_chup"]).read_text(encoding="utf-8") == MOI


def test_huy_du_moi_dong_sau_thi_ghi_lai_duoc(out: Path) -> None:
    """Hai dòng sau: chỉ huỷ dòng hỏng đầu tiên thì không ghi lại được vì ngày trước sự kiện liền trước."""
    lai, nhan = {"loai": "nop_lai", "ngay": "2027-04-01", **GOC.BC}, NHAN
    chay(out, NOP, SUA, lai, nhan, {**SUA_SO, "so_thu_tu": 2, "o": "ly_do", "gia_tri": "thong_ke"})
    sua = {**SUA_SO, "so_thu_tu": 2, "o": "ket_qua", "gia_tri": "tu_choi"}
    loi = " ".join(VT.ghi(MA, out, sua, NAY))
    assert "huỷ #4, #3 trước" in loi and "#5" not in loi
    chay(out, *({**SUA_SO, "so_thu_tu": i, "o": "huy"} for i in (4, 3)), sua)
    assert VT.doc_so(out, MA, NAY)[1] == "het"


def test_sua_dong_co_dong_sau_dua_vao_thi_chi_thu_tu(out: Path) -> None:
    """Ghi nhầm tên tạp chí từ lúc nộp: huỷ dòng thư, sửa tên, ghi lại thư."""
    chay(out, {**NOP, "tap_chi": "BMJ Open"}, {**TU_CHOI, "tap_chi": "BMJ Open"})
    ten = {**SUA_SO, "o": "tap_chi", "gia_tri": "Global Heart"}
    loi = " ".join(VT.ghi(MA, out, {**ten, "so_thu_tu": 1}, NAY))
    assert "huỷ #2 trước, lần lượt từng dòng (sua_so --o huy), sửa #1, rồi ghi lại" in loi
    assert "huỷ #2, sửa tên ở dòng nộp, rồi ghi lại #2" in " ".join(VT.ghi(MA, out, {**ten, "so_thu_tu": 2}, NAY))
    chay(out, {**SUA_SO, "so_thu_tu": 2, "o": "huy"}, {**ten, "so_thu_tu": 1}, {**TU_CHOI, "tap_chi": "Global Heart"})
    assert VT.doc_so(out, MA, NAY)[1] == "het"


@pytest.mark.parametrize("duoi", [".doc", ".pdf", ".odt"])
def test_tep_khong_doc_duoc_chu_thi_noi_la_chua_so(out: Path, tmp_path: Path, duoi: str) -> None:
    t = tmp_path / f"bai{duoi}"
    t.write_bytes(b"\xd0\xcf\x11\xe0 khong doc duoc")
    assert VT.ghi(MA, out, NOP, NAY, tep_da_nop=t) == []
    ghi_chu = VT._doc_ca(out, MA)["su_kien"][-1]["ghi_chu_may"]
    assert "chưa so được bài có trùng" in ghi_chu and duoi in ghi_chu


def test_nop_tep_doc_duoc_thi_khong_noi_chua_so(out: Path) -> None:
    chay(out, NOP)
    assert "chưa so được" not in str(VT._doc_ca(out, MA)["su_kien"][-1].get("ghi_chu_may"))


def test_phan_tram_giong_tinh_theo_ban_dang_o_tap_chi(out: Path) -> None:
    """Bản cũ đã bị từ chối giống hệt thì không được lấy làm con số nói về bản đang xét."""
    bai, cu = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md", _bai_dai(1)
    bai.write_text(cu, encoding="utf-8", newline="\n")
    chay(out, {**NOP, "tap_chi": "Global Health"}, TU_CHOI)
    moi = " ".join("khác" if k % 12 == 0 else t for k, t in enumerate(cu.split(" ")))
    bai.write_text(moi, encoding="utf-8", newline="\n")
    chay(out, {**NOP, "ngay": "2027-03-05"})
    kia = _de_tai_kia(out)
    (kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md").write_text(cu + "\n", encoding="utf-8", newline="\n")
    loi = " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))
    assert "«Global Heart»" in loi and "giống 100%" not in loi


def test_da_noi_ro_hai_bai_khac_nhau_thi_sua_so_khong_vao_ngo_cut(out: Path) -> None:
    """Chấm 30/12/2026: huỷ một dòng ghi nhầm cũng bị đòi nêu lý do mãi, dù lý do đã nêu."""
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(_bai_dai(1), encoding="utf-8", newline="\n")
    chay(out, NOP)
    kia = _de_tai_kia(out)
    (kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md").write_text(_bai_dai(1) + "Khác.\n", encoding="utf-8", newline="\n")
    for x in ({**NOP, "tap_chi": "BMJ Open", "ly_do_chu": "bài này về muối ăn"}, TU_CHOI):
        assert VT.ghi("DT-KIA", kia, x, NAY) == []
    huy = {"loai": "sua_so", "so_thu_tu": 2, "o": "huy", "ly_do_chu": "ghi nhầm thư", "ngay": "2027-03-02",
           "nguoi": "BS B"}
    assert VT.ghi("DT-KIA", kia, huy, NAY) == [] and VT.doc_so(kia, "DT-KIA", NAY)[1] == "cho"
    assert "bài này giống" in VT._doc_ca(kia, "DT-KIA")["su_kien"][-1]["ghi_chu_may"]


def test_net_cua_bai_ngan_va_tep_khong_doc_duoc_la_rong(tmp_path: Path) -> None:
    for ten, noi in (("a.md", "một hai ba bốn năm sáu"), ("b.md", "ab " * 500), ("c.pdf", _bai_dai(1)), ("d.md", "")):
        (tmp_path / ten).write_text(noi, encoding="utf-8", newline="\n")
        assert VT._net(tmp_path / ten) == frozenset(), ten
    assert VT._giong(frozenset(), frozenset()) == 0.0


def test_hinh_va_so_mu_khong_doi_net_cua_bai(tmp_path: Path) -> None:
    dai = _bai_dai(1)
    noi = {"goc": dai, "hinh": dai.replace("\n\n", "\n\n![Hình một. Sơ đồ người bệnh qua các bước](h/a.png)\n\n"),
           "so": dai.replace(" ", " 12 ", 90), "chu_thich": dai.replace("\n\n", "\n\n<!-- còn sửa đoạn này -->\n\n")}
    net = {}
    for k, v in noi.items():
        (tmp_path / f"{k}.md").write_text(v, encoding="utf-8", newline="\n")
        net[k] = VT._net(tmp_path / f"{k}.md")
    assert net["goc"] and net["goc"] == net["hinh"] == net["so"] == net["chu_thich"]


def test_thu_muc_cha_la_lien_ket_ra_ngoai_thi_khong_doc(out: Path, tmp_path: Path) -> None:
    kia = _de_tai_kia(out)
    chay(out, NOP)
    ngoai = tmp_path / "ngoai"
    ngoai.mkdir()
    out.rename(ngoai / MA)
    try:
        (kia.parent / "lk").symlink_to(ngoai, target_is_directory=True)
    except OSError:
        pytest.skip("máy này không cho tạo liên kết")
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []


def test_sua_tep_xong_thi_net_tinh_lai(tmp_path: Path) -> None:
    p = tmp_path / "a.md"
    p.write_text(_bai_dai(1), encoding="utf-8", newline="\n")
    a = VT._net(p)
    p.write_text(_bai_dai(2), encoding="utf-8", newline="\n")
    os.utime(p, ns=(1, 1))
    assert VT._giong(a, VT._net(p)) < 0.1


def test_khong_doc_duoc_so_de_tai_khac_thi_noi_doi_onedrive(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    chay(out, NOP)
    kia = _de_tai_kia(out)

    def _no(_d: Path) -> list:
        raise OSError(362, "cloud file")
    monkeypatch.setattr(VT, "_tep_so_trong", _no)
    assert "đợi OneDrive tải xong" in VT._bai_o_de_tai_khac(kia, kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md", NAY)


# ── chấm lần tư: lời chỉ đường đúng cho từng ca, bản cất không giữ oan ──
def test_ban_doi_ten_khi_ma_cu_da_dung_lai_thi_bao_dua_so_ve(out: Path) -> None:
    chay(out, NOP)
    cu = _dung_lai(out)
    loi = VT.tinh(cu.name, cu, NAY)["chi_tiet"][0]
    assert "đây mới là sổ thật, đừng bỏ" in loi and f"về thư mục {MA}" in loi
    for p in [cu / "BAI_DA_NOP", *cu.glob("VONG_TAP_CHI*"), *cu.glob(".VONG_TAP_CHI*")]:  # làm đúng lời máy
        p.replace(out / p.name)
    assert VT.doc_so(out, MA, NAY)[1] == "cho" and VT.ghi(MA, out, B_OPEN, NAY)


def test_mat_so_ma_ban_chep_con_thi_chi_toi_ban_chep(out: Path) -> None:
    chay(out, NOP)
    sao = _chep(out, f"{MA} - Copy")
    assert "Đây là bản chép" in VT.tinh(sao.name, sao, NAY)["chi_tiet"][0]
    _mat_het_so(out)
    for loi in (" ".join(VT.tinh(MA, out, NAY)["chi_tiet"]), VT.khoi_phuc(MA, out)[0][0]):
        assert f"«{MA} - Copy» còn sổ" in loi and "đừng lập lại sổ" in loi
    import shutil
    shutil.rmtree(out / "BAI_DA_NOP")
    for p in [sao / "BAI_DA_NOP", *sao.glob("VONG_TAP_CHI*"), *sao.glob(".VONG_TAP_CHI*")]:
        p.replace(out / p.name)  # tệp khoá đã có ở đích: `rename` đè được trên Mac, Linux nhưng lỗi trên Windows
    assert VT.doc_so(out, MA, NAY)[1] == "cho"


def test_ban_cat_bai_da_nop_khong_giu_oan(out: Path) -> None:
    import shutil

    chay(out, NOP, TU_CHOI)
    shutil.copytree(out / "BAI_DA_NOP", out / "gui-dong-tac-gia" / "BAI_DA_NOP")
    shutil.copytree(out / "BAI_DA_NOP", out.parent / "cat-di" / "BAI_DA_NOP")
    assert VT.ghi(MA, out, B_OPEN, NAY) == []


def test_dau_nop_khong_co_so_nao_thi_noi_ca_loi_ra(out: Path) -> None:
    chay(out, NOP)
    kia = _de_tai_kia(out)
    _mat_het_so(out)
    loi = " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))
    assert "mất hoặc hỏng" in loi and "chỉ là bản cất thì chuyển" in loi


def test_de_tai_that_mat_so_ma_con_ban_sao_thi_khong_khuyen_doi_di(out: Path) -> None:
    chay(out, NOP)
    kia = _de_tai_kia(out)
    VT.tep_so(out, MA).unlink()
    loi = " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))
    assert "mất hoặc hỏng" in loi and "chỉ là bản cất" not in loi


def test_chi_duong_toi_so_o_thu_muc_long_va_khong_chi_nham_de_tai(out: Path) -> None:
    import shutil

    chay(out, NOP)
    khac = _de_tai_kia(out, "AAA")
    (khac / "G7_A8_MANUSCRIPT_EN_AAA.md").write_text(MOI, encoding="utf-8", newline="\n")
    assert VT.ghi("AAA", khac, NOP, NAY) == []
    shutil.copytree(out, out.parent / "sao-luu" / MA)
    _mat_het_so(out)
    assert f"«sao-luu/{MA}» còn sổ" in " ".join(VT.tinh(MA, out, NAY)["chi_tiet"])
    shutil.rmtree(out.parent / "sao-luu")
    assert "còn sổ của đề tài này" not in " ".join(VT.tinh(MA, out, NAY)["chi_tiet"])


def test_chi_con_ban_sao_mang_ma_cu_van_chan_noi_khac(out: Path) -> None:
    chay(out, NOP)
    kia = _de_tai_kia(out)
    moi = out.rename(out.parent / "DT-MOI")
    VT.tep_so(moi, MA).unlink()
    import shutil
    shutil.rmtree(moi / "BAI_DA_NOP")  # chỉ còn tệp ẩn
    assert "không nộp hai nơi" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))


def test_so_mang_ma_khac_thieu_lan_nop_thi_coi_la_hong(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    kia = _de_tai_kia(out)
    cu = out.rename(out.parent / "DT-MOI")
    dau = cu / "BAI_DA_NOP" / VT._dau_nop(cu)[0]
    dau.with_name("09" + dau.name[2:].replace("global-heart", "bmj-open")).write_bytes(dau.read_bytes())
    assert "mất hoặc hỏng" in " ".join(VT.ghi("DT-KIA", kia, B_OPEN, NAY))


def test_ten_thu_muc_co_hai_dau_cach_van_nhan_ra_ban_chep(out: Path) -> None:
    kep = out.rename(out.parent / "DT  HAI CACH")
    (kep / f"G7_A8_MANUSCRIPT_EN_{MA}.md").rename(kep / "G7_A8_MANUSCRIPT_EN_DT  HAI CACH.md")
    assert VT.ghi(kep.name, kep, NOP, NAY) == []
    import shutil
    shutil.copytree(kep, kep.parent / "ban cat")
    assert VT.ghi(kep.name, kep, TU_CHOI, NAY) == []
    assert VT.ghi(kep.name, kep, B_OPEN, NAY) == []


def test_con_vuong_noi_cu_dang_thi_in_lenh_kem_o_xin_phep(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": ""})
    kia = _de_tai_kia(out)
    for x in ({**NOP, "tap_chi": "BMJ Open"}, RUT, {"loai": "noi_cu_dang", "tap_chi": "BMJ Open", "ngay": "2027-02-11",
                                                    "noi_dang": "10.5334/gh.9", **BC}):
        assert VT.ghi("DT-KIA", kia, x, NAY) == []
    kq = khau(out, **MO)
    assert kq["viec"].startswith("chưa nộp được") and "--ly-do-chu" in kq["lenh"]


def test_sua_ban_chup_thanh_bai_cua_ma_kia_thi_khong_nhan(out: Path, tmp_path: Path) -> None:
    kia = _de_tai_kia(out)
    (kia / "G7_A8_MANUSCRIPT_EN_DT-KIA.md").write_text(MOI, encoding="utf-8", newline="\n")
    assert VT.ghi("DT-KIA", kia, {**NOP, "tap_chi": "BMJ Open"}, NAY) == []
    chay(out, NOP)
    t = tmp_path / "gui.md"
    t.write_text(MOI, encoding="utf-8", newline="\n")
    x = {"loai": "sua_so", "so_thu_tu": 1, "o": "ban_chup", "ly_do_chu": "chụp nhầm", "ngay": "2027-02-01",
         "nguoi": "BS B"}
    assert "không nộp hai nơi" in " ".join(VT.ghi(MA, out, x, NAY, tep_da_nop=t))


def test_quyet_dinh_moi_nop_lai_khi_bai_o_noi_khac_thi_bao(out: Path) -> None:
    kia = _de_tai_kia(out)
    chay(out, NOP, TU_CHOI)
    assert VT.ghi("DT-KIA", kia, B_OPEN, NAY) == []
    chay(out, {**SUA, "ngay": "2027-05-27"})
    assert "DT-KIA" in VT._doc_ca(out, MA)["su_kien"][-1]["ghi_chu_may"]
