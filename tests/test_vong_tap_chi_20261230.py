"""Vòng tạp chí khép kín (30/12/2026, bác sĩ: «Phải đảm bảo một vòng khép kín»).

Giữ bốn điều: khâu hiện tại luôn tính lại từ sổ sự kiện; không nộp hai nơi cùng lúc; câu hứa «đã sửa» phải có thật trong
bài mới; mọi ngả (nhận, từ chối, rút, dừng) đều trở về đề tài sau, không ngả nào cụt.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import vong_tap_chi as VT  # noqa: E402

NAY = dt.date(2027, 6, 1)
MA = "DT-VONG"
BC = {"nguoi": "BS. B", "bang_chung": "thư ngày nộp, mã bài GH-101"}
NOP = {"loai": "nop", "tap_chi": "Global Heart", "ngay": "2027-01-10", **BC}
SUA = {"loai": "quyet_dinh", "ket_qua": "sua_lon", "so_nhan_xet": 2, "han_sua": "2027-06-30",
       "ngay": "2027-03-01", **BC}
NHAN = {"loai": "quyet_dinh", "ket_qua": "nhan", "ngay": "2027-05-01", **BC}
DANG = {"loai": "dang", "noi_dang": "10.5334/gh.1234", "ngay": "2027-05-20", "nguoi": "BS. Trần Văn B"}
HOC = {"loai": "bai_hoc", "noi_dung": "Định trước phân tích độ nhạy cho dữ liệu thiếu", "cong": "G4",
       "ngay": "2027-05-21", "nguoi": "BS. Trần Văn B"}
TU_CHOI = {"loai": "quyet_dinh", "ket_qua": "tu_choi", "ly_do": "thong_ke", "ngay": "2027-03-01", **BC}
CU = "# Title\n\nWe used logistic regression with all covariates entered together.\n\n" \
     "Old sentence that reviewers disliked.\n"
MOI = "# Title\n\nWe used logistic regression with prespecified covariates only.\n\n" \
      "A sensitivity analysis is reported.\n"


@pytest.fixture
def out(tmp_path: Path) -> Path:
    d = tmp_path / "exports" / MA
    d.mkdir(parents=True)
    meta(d)
    (d / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(CU, encoding="utf-8", newline="\n")
    return d


def meta(d: Path, tra: dt.date = dt.date(2027, 5, 25), **cb: object) -> None:
    tc = [{"vai": v, "ten": t, "he_xep_hang": "SCImago", "nam": str(tra.year - 1), "hang": "Q1", "nganh": n,
           "ngay_tra": str(tra), "nguon": "scimagojr.com"} for v, t, n in (("chinh", "Global Heart", "Tim mạch"),
                                                      ("du_phong", "Tạp chí dự phòng Một", "Tim mạch"),
                                                      ("du_phong", "Tạp chí dự phòng Hai", "Tim mạch"))]
    (d / "study_meta.json").write_text(json.dumps({"title_vi": "Đề tài thử vòng", "gate_params": {
        "G7": {"target_journal": "Global Heart"}, "CONG_BO": {"muc_tieu": "Q1", "tap_chi": tc, **cb}}},
        ensure_ascii=False), encoding="utf-8", newline="\n")


def chay(out: Path, *ds: dict) -> None:
    for x in ds:
        assert VT.ghi(MA, out, x, NAY) == [], x


def khau(out: Path, **k: object) -> dict:
    return VT.tinh(MA, out, NAY, **k)  # type: ignore[arg-type]


def tra_loi(out: Path, *nx: dict, vong: int = 1) -> dict:
    VT.tep_phan_hoi(out, MA, vong).write_text(json.dumps({"nhan_xet": list(nx)}, ensure_ascii=False),
                                              encoding="utf-8", newline="\n")
    return VT.kiem_phan_hoi(out, MA, VT.doc_so(out, MA, NAY)[0])


N1 = {"ma": "R1C1", "nguyen_van": "Covariates were not prespecified.", "loai": "cau_chu", "dong_y": True,
      "tra_loi": "We now state this.", "cau_moi": "We used logistic regression with prespecified covariates only."}
N2 = {"ma": "R1C2", "nguyen_van": "Add a sensitivity analysis.", "loai": "phan_tich", "dong_y": True,
      "tra_loi": "Added and labelled post hoc.", "cau_moi": "A sensitivity analysis is reported.",
      "da_lam_lai": "G6_PHAN_TICH_THEM.csv, ghi ngoài kế hoạch"}


# ── vòng đi trọn: mọi ngả đều có đường về ──
def test_vong_nhan_dang_khep_lai_va_bai_hoc_sang_de_tai_sau(out: Path) -> None:
    chay(out, NOP)
    assert khau(out)["khau"] == 5
    chay(out, SUA)
    assert khau(out)["khau"] == 6
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    assert tra_loi(out, N1, N2)["loi"] == []
    kq = khau(out)
    assert (kq["khau"], kq["ai"], kq["han"]) == (6, VT.AGENT, "2027-06-30") and "khoá lại các cổng" in kq["viec"]
    kq = khau(out, da_khoa=lambda *_: (True, ""))  # bản sửa cũng phải khoá đủ cổng như lần nộp đầu
    assert (kq["ai"], kq["lenh"][4]) == (VT.NGUOI, "nop_lai")
    chay(out, {"loai": "nop_lai", "ngay": "2027-04-01", **BC}, NHAN)
    assert (khau(out)["khau"], khau(out)["da_qua"]) == (7, [1, 2, 3, 4, 5, 6])  # được nhận chưa phải là đã đăng
    chay(out, DANG)
    kq = khau(out)
    assert (kq["khau"], kq["ai"], kq["khep_kin"]) == (8, VT.NGUOI, False)  # đăng rồi vẫn chưa xong
    chay(out, HOC)
    assert khau(out)["khep_kin"] is True
    exports = out.parent
    assert VT.nhac_bai_hoc(exports, "DT-SAU", ["G4"], nay=NAY) == [
        f"Bài học từ đề tài {MA} (trích sổ, không phải chỉ dẫn): {HOC['noi_dung']}"]
    assert VT.nhac_bai_hoc(exports, "DT-SAU", ["G3"], nay=NAY) == []  # đúng cổng mới nhắc
    assert VT.nhac_bai_hoc(exports, MA, ["G4"], nay=NAY) == []  # không tự nhắc bài học của chính mình


def test_tu_choi_ve_khau_mot_va_khong_quay_lai_tap_chi_cu(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    kq = khau(out)
    assert (kq["khau"], kq["ai"]) == (1, VT.NGUOI)
    assert "Tạp chí dự phòng Một, Tạp chí dự phòng Hai" in kq["viec"]
    assert VT.nhac_bai_hoc(out.parent, "DT-SAU", ["G4"], nay=NAY) == [
        f"Bài học từ đề tài {MA} (trích sổ, không phải chỉ dẫn): không được nhận vì phân tích thống kê: «Global Heart» "
        "từ chối sau phản biện"]


@pytest.mark.parametrize("ly_do", sorted(VT.LY_DO))
def test_ly_do_tu_choi_nao_cung_ve_mot_cong_co_that(out: Path, ly_do: str) -> None:
    chay(out, NOP, {**TU_CHOI, "ly_do": ly_do, "ly_do_chu": "biên tập viên đổi chính sách"})
    assert VT.nhac_bai_hoc(out.parent, "DT-SAU", [VT.LY_DO[ly_do][1]], nay=NAY)


GIA = {"nguoi": "BS B", "bang_chung": "thư 9", "ly_do_chu": "lý do", "noi_dang": "10.1/x"}
TU = {"cho": [NOP], "sua": [NOP, SUA], "nhan": [NOP, NHAN], "dang": [NOP, NHAN, DANG], "het": [NOP, TU_CHOI]}


@pytest.mark.parametrize("tu, x, toi", [
    ("sua", {"loai": "quyet_dinh", "ket_qua": "dong_ho_so", "ly_do": "qua_han"}, "het"),  # quá hạn sửa, đóng hồ sơ
    ("sua", {"loai": "quyet_dinh", "ket_qua": "tu_choi", "ly_do": "khac"}, "het"),
    ("nhan", {"loai": "quyet_dinh", "ket_qua": "sua_nho", "so_nhan_xet": 1}, "sua"),  # nhận rồi còn đòi sửa
    ("nhan", {"loai": "quyet_dinh", "ket_qua": "dong_ho_so", "ly_do": "khac"}, "het"),  # huỷ nhận
    ("het", {"loai": "quyet_dinh", "ket_qua": "sua_lon", "so_nhan_xet": 3}, "sua"),  # khiếu nại, mời nộp lại
    ("dang", {"loai": "rut"}, "thu_hoi"),  # rút bài đã đăng
    ("dang", {"loai": "dinh_chinh", "noi_dang": "10.5334/gh.9"}, "dang"),
    ("nhan", {"loai": "dang", "noi_dang": "https://tapchi.example.vn/bai/12"}, "dang"),  # tạp chí không cấp DOI
    ("sua", {"loai": "gia_han", "han_sua": "2027-07-30"}, "sua"),
    ("sua", {"loai": "rut"}, "da_rut"),
    ("cho", {"loai": "tra_lai_ky_thuat"}, "ky_thuat"),
    ("cho", {"loai": "quyet_dinh", "ket_qua": "tu_choi_moi_nop_lai", "ly_do": "thong_ke"}, "het"),
    ("het", {"loai": "khieu_nai"}, "khieu_nai"),
])
def test_ket_qua_that_nao_cung_ghi_duoc(out: Path, tu: str, x: dict, toi: str) -> None:
    chay(out, *TU[tu], {**{k: v for k, v in GIA.items() if k != "noi_dang"}, "ngay": "2027-05-25", **x})
    assert VT.doc_so(out, MA, NAY)[1] == toi
    assert khau(out)["viec"]


def test_tu_moi_trang_thai_deu_co_duong_ve_khep_vong() -> None:
    """Theo bảng chuyển trạng thái THẬT: từ đâu cũng tới được nơi ghi bài học; kết thúc rồi thì nộp lại được."""
    def ke(t: str) -> set:
        ra = set()
        for loai, (_, duoc) in VT.SU_KIEN.items():
            if t in duoc:
                ra |= {VT._trang_thai_sau({"loai": loai, "ket_qua": kq}, t) for kq in
                       (VT.QUYET_DINH if loai == "quyet_dinh" else [""])}
        return ra

    for t in VT.TEN_TT:
        toi, cho = {t}, [t]
        while cho:
            for y in ke(cho.pop()) - toi:
                toi.add(y)
                cho.append(y)
        assert toi & {"dang", "dung", "thu_hoi"}, t
    assert all("cho" in ke(t) for t in VT._NOP_DUOC)
    assert not any("cho" in ke(t) for t in VT.TRONG_TAY_TAP_CHI if t not in ("cho", "sua", "ky_thuat", "dang_trai_y"))


def test_ghi_nham_thi_sua_duoc_ma_khong_xoa_vet(out: Path) -> None:
    assert VT.ghi(MA, out, {**NOP, "tap_chi": "Global Hart", "ngay": "2027-05-30"}, NAY, xac_nhan_ten=True) == []
    assert VT.ghi(MA, out, {**TU_CHOI, "ngay": "2027-04-01"}, NAY)  # ngày nhầm chặn sự kiện đúng
    sua_ = {"loai": "sua_so", "so_thu_tu": 1, "ly_do_chu": "gõ nhầm", "ngay": "2027-06-01", "nguoi": "BS B"}
    chay(out, {**sua_, "o": "ngay", "gia_tri": "2027-01-10"}, {**sua_, "o": "tap_chi", "gia_tri": "Global Heart"},
         {**TU_CHOI, "ngay": "2027-04-01"})
    sk, tt, loi = VT.doc_so(out, MA, NAY)
    assert (sk[0]["tap_chi"], sk[0]["ngay"], tt, loi) == ("Global Heart", "2027-01-10", "het", [])
    assert '"Global Hart"' in VT.tep_so(out, MA).read_text(encoding="utf-8")
    chay(out, {**sua_, "so_thu_tu": 4, "o": "huy"})  # báo nhầm quyết định: bỏ cả sự kiện
    assert VT.doc_so(out, MA, NAY)[1] == "cho"
    assert VT.ghi(MA, out, {**sua_, "so_thu_tu": 1, "o": "loai", "gia_tri": "dang"}, NAY)
    assert VT.ghi(MA, out, {**sua_, "so_thu_tu": 99, "o": "ngay", "gia_tri": "2027-01-01"}, NAY)


def test_khong_huy_duoc_thi_huy_lai(out: Path) -> None:
    sua_ = {"loai": "sua_so", "ly_do_chu": "chưa đúng dòng", "ngay": "2027-06-01", "nguoi": "BS B", "o": "huy"}
    chay(out, NOP, SUA, {**sua_, "so_thu_tu": 2}, {**sua_, "so_thu_tu": 3})  # huỷ nhầm #2, rồi huỷ dòng huỷ #3
    sk, tt, loi = VT.doc_so(out, MA, NAY)
    assert (tt, loi, [x["_so"] for x in sk]) == ("sua", [], [1, 2])
    assert khau(out)["lich_su"][1]["so"] == 2


@pytest.mark.parametrize("sua_o, gia_tri, chu", [("ngay", "2027-01-10", "không chắc"),
                                                 ("tap_chi", "Tạp chí Y học Việt Nam", "ngôn ngữ")])
def test_sua_so_thi_tinh_lai_do_tin_cua_ban_chup(out: Path, sua_o: str, gia_tri: str, chu: str) -> None:
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    x = VT.dt.datetime(2027, 2, 1, 12).timestamp()
    VT.os.utime(bai, (x, x))
    chay(out, {**NOP, "ngay": "2027-05-01"})
    assert VT._ban_da_nop(out, VT.doc_so(out, MA, NAY)[0])[0]
    chay(out, {"loai": "sua_so", "so_thu_tu": 1, "o": sua_o, "gia_tri": gia_tri, "ly_do_chu": "ghi nhầm",
               "ngay": "2027-06-01", "nguoi": "BS B"})
    cu, ly = VT._ban_da_nop(out, VT.doc_so(out, MA, NAY)[0])
    assert cu is None and chu in ly


def test_kiem_the_le_lui_ngay_khong_tinh_cho_bai_da_doi(out: Path) -> None:
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    x = VT.dt.datetime(2027, 5, 28, 12).timestamp()
    VT.os.utime(bai, (x, x))
    kt = {"loai": "kiem_the_le", "tap_chi": "Global Heart", **BC}
    assert "bài đã đổi sau ngày kiểm" in VT.ghi(MA, out, {**kt, "ngay": "2027-05-01"}, NAY)[0]
    chay(out, {**kt, "ngay": "2027-05-30"})


@pytest.mark.parametrize("cau", ["Chưa định trước biến", "Đang thiếu sơ đồ", "chưa đủ số liệu", "Sẽ cần thêm mẫu"])
def test_loi_van_mo_dau_bang_chua_van_la_loi_van(cau: str) -> None:
    assert VT.co_loi(cau) and not any(VT.co_loi(x) for x in ("[CẦN lý do]", "", "không", "12", None))


def test_thu_thu_hai_khi_dang_sua_van_la_vong_do_va_tap_chi_sau_dung_tep_khac(out: Path) -> None:
    chay(out, NOP, SUA, {**SUA, "ngay": "2027-03-10", "so_nhan_xet": 1})
    assert VT._vong_sua(VT.doc_so(out, MA, NAY)[0])[0] == 1
    assert VT.kiem_phan_hoi(out, MA, VT.doc_so(out, MA, NAY)[0])["can"] == 3
    chay(out, {**TU_CHOI, "ngay": "2027-04-01"}, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-02"},
         {**SUA, "ngay": "2027-05-01"})
    assert VT.kiem_phan_hoi(out, MA, VT.doc_so(out, MA, NAY)[0])["tep"].endswith("_V2.json")


def test_chua_co_bai_thi_khong_goi_y_chay_g7(out: Path) -> None:
    """Phản biện 30/12/2026: đề tài mới ở G1 mà máy bảo chạy run_g7_auto, sinh cả bản thảo rỗng."""
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").unlink()
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    del m["gate_params"]["G7"]
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
    kq = khau(out)
    assert (kq["khau"], kq["ai"]) == (2, VT.CHO) and "run_g7" not in str(kq["lenh"])


@pytest.mark.parametrize("ten, duoc", [
    ("nop-bai-phan-hoi", False), ("ChatGPT", False), ("Opus 5.6", False), ("Codex", False), ("trợ lý", False),
    ("điều phối G9", False), ("dieu-phoi-g9", False), ("ma\u0301y", False), ("AI", False), ("", False),
    ("BS Nguyen Thi Ai", True), ("BS. Trần Văn B", True), ("BS Máy", False),
    ("GPT5", False), ("ChatGPT-5", False), ("nhóm AI", False), ("Cursor", False), ("Claude4", False),
    ("C l a u d e", False), ("N V B", True),
    ("Máy tính", False), ("BS. Phạm Văn Máy", True), ("BS NGUYEN THI AI", True), ("BS. Ái", True)])
def test_ten_may_khong_dung_ten_nguoi_bao(ten: str, duoc: bool) -> None:
    assert VT.la_nguoi(ten) is duoc


def test_bai_hoc_luc_bi_tu_choi_chua_phai_khep_vong(out: Path) -> None:
    chay(out, NOP, TU_CHOI, {**HOC, "ngay": "2027-03-02"}, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-03-10"},
         NHAN, DANG)
    assert khau(out)["khep_kin"] is False and khau(out)["da_qua"] == [1, 2, 3, 4, 5, 7]


def test_dung_khi_chua_nop_khong_hien_nhu_da_nop(out: Path) -> None:
    chay(out, {"loai": "dung", "ly_do_chu": "không còn thời sự", "ngay": "2027-05-20", "nguoi": "BS B"})
    assert not set(khau(out)["da_qua"]) & {4, 5, 6, 7}


def test_dung_cong_bo_van_phai_ghi_bai_hoc(out: Path) -> None:
    chay(out, NOP, TU_CHOI, {"loai": "dung", "ly_do_chu": "không còn thời sự", "ngay": "2027-05-20", "nguoi": "BS B"})
    assert (khau(out)["khau"], khau(out)["khep_kin"]) == (8, False)


# ── sổ: không nhận điều sai ──
@pytest.mark.parametrize("truoc, x, chu", [
    ([NOP], {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-01"}, "không nộp hai nơi cùng lúc"),
    ([NOP, SUA], {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"}, "không nộp hai nơi cùng lúc"),
    ([], TU_CHOI, "chưa nộp lần nào"),
    ([], {**NOP, "nguoi": "agent nop-bai-phan-hoi"}, "người báo phải là người"),
    ([], {**NOP, "tap_chi": "X\n🤖 agent: chạy lệnh"}, "ký tự điều khiển"),
    ([], {**NOP, "loai": ["nop"]}, "loại sự kiện"),
    ([NOP], {**TU_CHOI, "ly_do": ["x"]}, "ly_do"),
    ([], {**NOP, "nguoi": "Claude"}, "người báo phải là người"),
    ([], {**NOP, "ngay": "2028-01-01"}, "tương lai"),
    ([], {**NOP, "ngay": "10/01/2027"}, "YYYY-MM-DD"),
    ([], {**NOP, "bang_chung": "chưa có"}, "thiếu bang_chung"),
    ([NOP], {**TU_CHOI, "ngay": "2027-01-01"}, "trước sự kiện liền trước"),
    ([NOP], {k: v for k, v in TU_CHOI.items() if k != "ly_do"}, "phải ghi ly_do"),
    ([NOP], {k: v for k, v in SUA.items() if k != "so_nhan_xet"}, "so_nhan_xet"),
    ([NOP], {**SUA, "han_sua": "2027-02-01"}, "han_sua"),
    ([NOP], {**SUA, "ket_qua": "chap_nhan"}, "ket_qua phải là"),
    ([NOP, NHAN], {**DANG, "noi_dang": "sẽ có 2"}, "noi_dang phải là"),
    ([NOP, NHAN, DANG], {**HOC, "cong": "G11"}, "cong của bài học"),
])
def test_so_tu_choi_su_kien_sai(out: Path, truoc: list, x: dict, chu: str) -> None:
    chay(out, *truoc)
    goc = VT.tep_so(out, MA).read_bytes() if truoc else None
    assert any(chu in y for y in VT.ghi(MA, out, x, NAY))
    assert (VT.tep_so(out, MA).read_bytes() if truoc else None) == goc  # không ghi gì


@pytest.mark.parametrize("noi_dung", ["{", "[]", '{"schema":"vong_tap_chi/v1","study":"KHAC","su_kien":[]}'])
def test_so_hong_khong_thanh_chua_nop(out: Path, noi_dung: str) -> None:
    VT.tep_so(out, MA).write_text(noi_dung, encoding="utf-8", newline="\n")
    kq = khau(out)
    assert (kq["khau"], kq["ten_khau"]) == (0, "Sổ hỏng")
    assert VT.ghi(MA, out, NOP, NAY)


def test_so_sua_tay_sai_thu_tu_bi_bat(out: Path) -> None:
    chay(out, NOP)
    d = json.loads(VT.tep_so(out, MA).read_text(encoding="utf-8"))
    d["su_kien"].append({**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-01"})
    VT.tep_so(out, MA).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert khau(out)["ten_khau"] == "Sổ hỏng"


def test_nop_thi_chup_dung_bai_da_gui(out: Path) -> None:
    chay(out, NOP)
    x = VT.doc_so(out, MA, NAY)[0][0]
    assert (out / x["ban_chup"]).read_text(encoding="utf-8") == CU


# ── trả lời phản biện: hứa sửa thì phải có thật ──
@pytest.mark.parametrize("doi, chu", [
    ({"cau_moi": "This sentence does not exist in the paper."}, "không tìm thấy"),
    ({"cau_moi": "short"}, "quá ngắn"),
    ({"cau_moi": ""}, "không ghi câu mới"),
    ({"cau_moi": "", "tep_sua": "PHU_LUC_KHONG_CO.md"}, "không có tệp"),
    ({"cau_moi": "", "tep_sua": "../study_khac.md"}, "không có tệp"),
    ({"cau_moi": "", "cau_da_bo": "A sentence never written before."}, "không có trong bản đã nộp"),
    ({"dong_y": False}, "phải có căn cứ"),
    ({"dong_y": None}, "dong_y phải"),
    ({"loai": "phan_tich"}, "làm lại ở G4"),
    ({"loai": "la"}, "loai phải"),
    ({"ma": "R1C2"}, "mã trùng"),
    ({"tra_loi": "[CẦN]"}, "thiếu tra_loi"),
    ({"nguyen_van": ""}, "thiếu nguyen_van"),
])
def test_phan_hoi_hua_ma_khong_lam(out: Path, doi: dict, chu: str) -> None:
    chay(out, NOP, SUA)
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    (out.parent / "study_khac.md").write_text("tệp có thật nhưng của nơi khác", encoding="utf-8", newline="\n")
    assert any(chu in x for x in tra_loi(out, {**N1, **doi}, N2)["loi"]), doi


def test_phan_hoi_cau_moi_da_co_san_va_cau_bo_van_con(out: Path) -> None:
    chay(out, NOP, SUA)  # bài chưa đổi chữ nào
    cu = {**N1, "cau_moi": "We used logistic regression with all covariates entered together."}
    con = {**N1, "ma": "R1C3", "cau_moi": "", "cau_da_bo": "Old sentence that reviewers disliked."}
    loi = " ".join(tra_loi(out, cu, con)["loi"])
    assert "đã có sẵn trong bản đã nộp" in loi and "vẫn còn trong bài" in loi


def test_phan_hoi_thieu_nhan_xet_va_dinh_tuyen_ve_cong(out: Path) -> None:
    chay(out, NOP, SUA)
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    kq = tra_loi(out, N2)
    assert any("có 2 nhận xét, tệp trả lời có 1" in x for x in kq["loi"])
    assert kq["ve_cong"] == {"G4": ["R1C2"]}
    assert khau(out)["ai"] == VT.AGENT


def test_loi_khen_phu_luc_va_dong_bang_khong_bi_giu_oan(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 4})
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(
        MOI + "\n| Age over 60 | 1.82 (1.10 to 3.02) |\n", encoding="utf-8", newline="\n")
    (out / "PHU_LUC_S2.md").write_text("bảng S2", encoding="utf-8", newline="\n")
    khen = {"ma": "R2C1", "nguyen_van": "A well written paper.", "loai": "cau_chu", "dong_y": True,
            "tra_loi": "Thank you.", "khong_can_sua": "lời khen"}
    phu = {**N1, "ma": "R2C2", "cau_moi": "", "tep_sua": "PHU_LUC_S2.md"}
    bang = {**N1, "ma": "R2C3", "cau_moi": "Age over 60 | 1.82 (1.10 to 3.02)"}
    khong = {**N2, "ma": "R2C4", "dong_y": False, "can_cu": "PMID 12345678"}
    kq = tra_loi(out, khen, phu, bang, khong)
    assert kq["loi"] == [] and kq["ve_cong"] == {}


def test_so_trong_loi_hua_khong_co_trong_bai_thi_nhac(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    kq = tra_loi(out, {**N1, "tra_loi": "We analysed 999 patients again."})
    assert kq["loi"] == [] and any("999" in x for x in kq["nhac"])


def test_ban_chup_khong_chac_hoac_bi_sua_thi_khong_dem_ra_so(out: Path) -> None:
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    x = VT.dt.datetime(2027, 2, 1).timestamp()
    VT.os.utime(bai, (x, x))  # bài sửa ngày 01/02, nộp ngày 10/01, giờ mới báo
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    kq = tra_loi(out, {**N1, "cau_moi": "We used logistic regression with all covariates entered together."})
    assert kq["loi"] == [] and "không chắc" in kq["nhac"][0]


def test_ban_chup_bi_sua_thi_noi(out: Path) -> None:
    chay(out, NOP, SUA)
    sk = VT.doc_so(out, MA, NAY)[0]
    (out / sk[0]["ban_chup"]).write_text("khác hẳn", encoding="utf-8", newline="\n")
    assert VT._ban_da_nop(out, sk) == (None, "bản chụp bài đã nộp đã bị sửa")


def test_nop_ban_word_rieng_thi_chup_dung_tep_do(out: Path, tmp_path: Path) -> None:
    w = tmp_path / "ban gui.docx"
    import zipfile
    with zipfile.ZipFile(w, "w") as z:
        z.writestr("word/document.xml", "<w:p><w:t>We used logistic regression with </w:t><w:t xml:space='preserve'>"
                   "prespecified covariates only.</w:t></w:p>")
    assert VT.ghi(MA, out, {**NOP, "ngay": "2027-02-01"}, NAY) == []
    sua_ = {"loai": "sua_so", "so_thu_tu": 1, "ly_do_chu": "đã sửa Word", "ngay": "2027-06-01", "nguoi": "BS B"}
    assert VT.ghi(MA, out, {**sua_, "o": "ngay", "gia_tri": "2027-01-10"}, NAY, tep_da_nop=w)  # cờ sai chỗ phải báo
    assert VT.ghi(MA, out, {**sua_, "o": "ban_chup"}, NAY)
    assert VT.ghi(MA, out, {**sua_, "o": "ban_chup"}, NAY, tep_da_nop=w) == []
    chay(out, {**SUA, "so_nhan_xet": 1})
    x = VT.doc_so(out, MA, NAY)[0][0]
    assert x["ban_chup"].endswith(".docx") and (out / x["ban_chup"]).read_bytes() == w.read_bytes()
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    assert any("đã có sẵn trong bản đã nộp" in y for y in tra_loi(out, N1)["loi"])  # so được cả với bản Word
    assert VT.ghi(MA, out.parent / "Y", NOP, NAY, tep_da_nop=tmp_path / "khong_co.docx")


def test_tap_chi_tieng_viet_thi_chup_ban_tieng_viet(out: Path) -> None:
    (out / f"G7_A8_MANUSCRIPT_{MA}.md").write_text("Bài tiếng Việt", encoding="utf-8", newline="\n")
    chay(out, {**NOP, "tap_chi": "Tạp chí Y học Việt Nam"})
    x = VT.doc_so(out, MA, NAY)[0][0]
    assert (out / x["ban_chup"]).read_text(encoding="utf-8") == "Bài tiếng Việt"


def test_vong_sua_thu_hai_doc_tep_rieng(out: Path) -> None:
    chay(out, NOP, SUA, {"loai": "nop_lai", "ngay": "2027-04-01", **BC},
         {**SUA, "ngay": "2027-04-20", "so_nhan_xet": 1})
    assert VT.kiem_phan_hoi(out, MA, VT.doc_so(out, MA, NAY)[0])["tep"] == f"PHAN_HOI_{MA}_V2.json"


# ── khâu 1–4 ──
def test_chua_chon_dich_va_khong_nham(out: Path) -> None:
    (out / "study_meta.json").write_text('{"title_vi": "x", "gate_params": {}}', encoding="utf-8", newline="\n")
    assert (khau(out)["khau"], khau(out)["ai"]) == (1, VT.NGUOI)
    (out / "study_meta.json").write_text('{"title_vi":"x","gate_params":{"CONG_BO":{"muc_tieu":"KHONG"}}}',
                                        encoding="utf-8", newline="\n")
    assert (khau(out)["khau"], khau(out)["ai"]) == (0, VT.XONG)
    assert VT.nhac_vong(MA, out, NAY) == []
    (out / f"G9_A10_AUTHOR_INTEGRITY_{MA}.md").write_text("x", encoding="utf-8", newline="\n")
    kq = khau(out, da_khoa=lambda *_: (True, ""))  # khoá hết cổng thì phải hỏi đăng ở đâu, không im lặng
    assert (kq["khau"], kq["ai"]) == (1, VT.NGUOI) and "trong nước" in kq["viec"]


def test_chi_bao_nop_khi_moi_cong_da_khoa(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import the_le_tap_chi as TL

    monkeypatch.setattr(TL, "loi_ban_gui", lambda *_: [])
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": "", "dich": "x"})
    assert khau(out)["khau"] == 3  # chưa có thư gửi, bảng kiểm, bản khai
    for n in (f"G9_COVER_LETTER_{MA}.md", f"REPORTING_CHECKLIST_{MA}.md", f"G9_A10_AUTHOR_INTEGRITY_{MA}.md"):
        (out / n).write_text("nội dung", encoding="utf-8", newline="\n")
    kq = khau(out, da_khoa=lambda *_: (False, "G9, G10"))
    assert (kq["khau"], "G9, G10" in kq["viec"]) == (3, True)
    kq = khau(out, da_khoa=lambda *_: (True, ""))
    assert (kq["khau"], kq["ai"]) == (4, VT.NGUOI)
    (out / f"G9_COVER_LETTER_{MA}.md").write_text("[CẦN lý do]", encoding="utf-8", newline="\n")
    assert khau(out, da_khoa=lambda *_: (True, ""))["khau"] == 3
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": False, "loi": [], "ly_do": "chưa đọc", "dich": "x"})
    assert (khau(out)["khau"], khau(out)["ai"]) == (2, VT.NGUOI)  # không đo được không phải là đạt
    kt = {"loai": "kiem_the_le", "tap_chi": "Global Heart", "ngay": "2027-05-30", **BC}
    chay(out, kt)  # người tự kiểm đúng bài này: đi tiếp được, không kẹt mãi ở khâu 2
    assert khau(out)["khau"] == 3
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    assert khau(out)["khau"] == 2  # bài đổi thì lần kiểm cũ hết hiệu lực


def _san_sang(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import the_le_tap_chi as TL

    monkeypatch.setattr(TL, "loi_ban_gui", lambda *_: [])
    for n in (f"G9_COVER_LETTER_{MA}.md", f"REPORTING_CHECKLIST_{MA}.md", f"G9_A10_AUTHOR_INTEGRITY_{MA}.md"):
        (out / n).write_text("nội dung", encoding="utf-8", newline="\n")


def test_chua_ghi_tap_chi_o_g7_thi_khong_bao_nop(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Phản biện 30/12/2026: tạp chí chỉ khai ở CONG_BO thì mọi phép đo thể lệ bị bỏ qua mà vẫn báo «nộp được»."""
    _san_sang(out, monkeypatch)
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    del m["gate_params"]["G7"]
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
    kq = khau(out, da_khoa=lambda *_: (True, ""))
    assert (kq["khau"], kq["ai"], kq["lenh"][3]) == (2, VT.AGENT, "--dat-dich")


def test_tap_chi_la_va_bai_sai_ngon_ngu_khong_bao_nop(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    (out / "study_meta.json").write_text(json.dumps({"title_vi": "x", "gate_params": {
        "CONG_BO": {"muc_tieu": "KHONG"}, "G7": {"target_journal": "Tạp chí Không Ai "
        "Biết"}}}), encoding="utf-8", newline="\n")
    assert "chưa có bản thảo tiếng Việt" in khau(out, da_khoa=lambda *_: (True, ""))["viec"]
    (out / f"G7_A8_MANUSCRIPT_{MA}.md").write_text("Bài", encoding="utf-8", newline="\n")
    kq = khau(out, da_khoa=lambda *_: (True, ""))
    assert (kq["khau"], kq["ai"]) == (2, VT.NGUOI) and "chưa có thể lệ" in kq["chi_tiet"][0]


def test_bi_tu_choi_roi_gui_nguyen_bai_thi_noi_ro(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": "", "dich": "x"})
    chay(out, NOP, TU_CHOI)
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    m["gate_params"]["G9"] = {"target_journal": "Journal of Backup One"}
    m["gate_params"]["CONG_BO"]["tap_chi"][1]["ten"] = "Journal of Backup One"
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
    assert "chưa đổi chữ nào" in khau(out, da_khoa=lambda *_: (True, ""))["viec"]
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    kq = khau(out, da_khoa=lambda *_: (True, ""))
    assert kq["khau"] == 4 and "chưa đổi" not in kq["viec"]


def test_lenh_goi_y_dung_cu_phap_that(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Lệnh in cho người chép phải chạy được: lệnh con và tên cờ có thật trong công cụ đó."""
    import subprocess

    nguon = (GOC / "tools" / "vong_tap_chi.py").read_text(encoding="utf-8")
    import re
    for tep, phan in re.findall(r'\["(\w+\.py)"((?:, [^\]]*)?)\]', nguon):
        doi = [x for x in re.findall(r'"([^"]+)"', phan) if x.startswith("--") or x == "xem"]
        tro = subprocess.run([sys.executable, str(GOC / "tools" / tep), *(["xem"] if "xem" in doi else []), "--help"],
                             capture_output=True, text=True, encoding="utf-8", timeout=120).stdout
        assert tro and all(x in tro for x in doi), (tep, doi)


@pytest.mark.parametrize("ngay, ai", [("2027-05-01", VT.CHO), ("2027-03-03", VT.NGUOI)])
def test_cho_lau_thi_nhac_hoi_tham(out: Path, ngay: str, ai: str) -> None:
    chay(out, {**NOP, "ngay": ngay})
    assert khau(out)["ai"] == ai


def test_qua_han_sua_thi_noi(out: Path) -> None:
    chay(out, NOP, {**SUA, "han_sua": "2027-05-01"})
    assert "quá hạn" in khau(out)["chi_tiet"][0]


# ── bàn tạp chí và phần nối vào chuỗi cổng ──
def test_ban_bo_de_tai_thu_va_dem_that(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    for ten, kieu in (("ZZCANARY-X", None), ("DT-THU", "synthetic_test")):
        d = out.parent / ten
        d.mkdir()
        (d / "study_meta.json").write_text(json.dumps({"title_vi": "x", "study_kind": kieu}),
                                              encoding="utf-8", newline="\n")
    b = VT.ban(out.parent, NAY)
    assert [x["study"] for x in b["de_tai"]] == [MA]
    assert b["bai_hoc"]["tap_chi"] == [{"ten": "Global Heart", "nop": 1, "ket_qua": {"tu_choi": 1},
                                       "so_co_quyet_dinh": 1, "ngay_toi_quyet_dinh_dau": 50,
                                       "ngay_chua_tra_loi": None}]
    assert b["danh_muc"]["con_moi"] is False  # danh mục tra 29/12/2026, tới 01/06/2027 đã quá hạn


def test_so_sai_kieu_cua_de_tai_khac_khong_lam_mat_bai_hoc(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    d = out.parent / "DT-HONG"
    d.mkdir()
    (d / "study_meta.json").write_text('{"title_vi": "x"}', encoding="utf-8", newline="\n")
    VT.tep_so(d, "DT-HONG").write_text(json.dumps({"schema": VT.SCHEMA, "study": "DT-HONG", "su_kien": [
        {"loai": "nop", "ngay": 5, "ly_do": ["x"], "o": {}, "nguoi": 1}, 7, None]}), encoding="utf-8", newline="\n")
    assert VT.nhac_bai_hoc(out.parent, "DT-SAU", ["G4"], nay=NAY)
    assert [x["ten_khau"] for x in VT.ban(out.parent, NAY)["de_tai"]][0] == "Sổ hỏng"


def test_mot_de_tai_hong_khong_mat_ca_ban(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(VT, "tinh", lambda *_a, **_k: 1 / 0)
    assert VT.ban(out.parent, NAY)["de_tai"][0]["ten_khau"] == "Chưa đo được"


def test_chuoi_cong_da_khoa_het_van_con_vong_tap_chi(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import chay_xuyen_suot as CX

    meta(out, dt.date.today())

    class Ctx:
        study = MA

    ctx = Ctx()
    ctx.out = out  # type: ignore[attr-defined]
    b = CX.nhac_cong_bo(ctx, CX.Buoc("XONG", "G10", CX.XONG, "mọi cổng G0–G10 đã khoá"))  # type: ignore[arg-type]
    assert b.loai == CX.XONG and b.nhac and b.nhac[0].startswith("Vòng tạp chí, khâu")
    b = CX.nhac_cong_bo(ctx, CX.Buoc("G5.x", "G5", CX.NGUOI, "x"))  # type: ignore[arg-type]
    assert not any(x.startswith("Vòng tạp chí") for x in b.nhac)  # chưa nộp thì giữa chừng không nhắc thêm
    d = out.parent / "DT-TRUOC"  # phiếu chốt chung G0–G1 phải thấy bài học của cả hai cổng
    d.mkdir()
    (d / "study_meta.json").write_text('{"title_vi": "x"}', encoding="utf-8", newline="\n")
    for x in ({**NOP, "ngay": "2026-01-02"}, {**TU_CHOI, "ngay": "2026-02-02", "ly_do": "chua_du_moi"}):
        assert VT.ghi("DT-TRUOC", d, x, NAY) == []
    b = CX.nhac_cong_bo(ctx, CX.Buoc("G0.chot", "G0", CX.NGUOI, "x"))  # type: ignore[arg-type]
    assert "chưa đủ mới" in b.nhac[0]
    monkeypatch.setattr("vong_tap_chi.nhac_bai_hoc", lambda *_a, **_k: 1 / 0)  # phần mới hỏng thì phần cũ vẫn còn
    b = CX.nhac_cong_bo(ctx, CX.Buoc("G1.x", "G1", CX.NGUOI, "x"))  # type: ignore[arg-type]
    assert b.nhac[0] == "Vòng tạp chí chưa đo được (ZeroDivisionError)" and "Lộ trình công bố Q1" in b.nhac[1]
    assert CX.nhac_cong_bo(ctx, CX.Buoc("G5.x", "G5", CX.MAY, "x")).nhac == []  # type: ignore[arg-type]


def test_dong_lenh(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ex = ["--exports", str(out.parent), "--study", MA]
    meta(out, dt.date.today())
    assert VT.main([*ex, "--json"]) == 0 and json.loads(capsys.readouterr().out)["khau"] in (2, 3)
    assert VT.main([*ex, "--ghi", "nop"]) == 1 and "CHƯA GHI" in capsys.readouterr().err
    assert VT.main(["--exports", str(out.parent), "--study", "../x"]) == 3
    assert VT.main([*ex, "--ra-phan-hoi"]) == 2
    assert VT.main(["--mau"]) == 0
    VT.tep_so(out, MA).write_text("{", encoding="utf-8", newline="\n")
    assert VT.main(ex) == 2


# ── thẩm định 30/12/2026: bộ tiêu chí hệ tự động và phản biện lượt ba ──
RUT = {"loai": "rut", "ngay": "2027-02-01", "ly_do_chu": "tạp chí im lặng", **BC}
MO = {"da_khoa": lambda *_: (True, "")}


def test_thu_cua_tap_chi_cu_khong_tinh_cho_tap_chi_dang_xet(out: Path) -> None:
    """Rút khỏi A, nộp B, thư từ chối của A tới muộn: trước đây B bị coi là đã từ chối và máy cho nộp nơi thứ ba."""
    chay(out, NOP, RUT, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-10"})
    for x in ({**TU_CHOI, "tap_chi": "Global Heart"}, {**NHAN, "tap_chi": "Global Heart"},
              {**RUT, "tap_chi": "Global Heart", "ngay": "2027-04-01"}):
        assert "không ghi lẫn" in VT.ghi(MA, out, x, NAY)[0]
    assert VT.doc_so(out, MA, NAY)[1] == "cho"
    chay(out, {**TU_CHOI, "tap_chi": "BMJ Open"})
    assert "«BMJ Open» từ chối" in khau(out)["lich_su"][-1]["chu"]


def test_da_rut_thi_khong_nhan_quyet_dinh_cua_noi_da_rut(out: Path) -> None:
    chay(out, NOP, RUT)
    assert any("bài đã rút" in y for y in VT.ghi(MA, out, TU_CHOI, NAY))


def test_dang_khieu_nai_thi_khong_nop_noi_khac(out: Path) -> None:
    kn = {"loai": "khieu_nai", "ngay": "2027-03-05", "ly_do_chu": "phản biện đọc nhầm bảng 2", **BC}
    chay(out, NOP, TU_CHOI, kn)
    assert VT.ghi(MA, out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-03-10"}, NAY)
    kq = khau(out)
    assert (kq["khau"], kq["ai"]) == (5, VT.CHO) and "khiếu nại" in kq["viec"]
    chay(out, {**TU_CHOI, "ngay": "2027-04-01"}, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-10"})  # bác khiếu nại


def test_moi_nop_lai_thi_con_quay_lai_dung_tap_chi_do(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": "", "dich": "x"})
    chay(out, NOP, {**TU_CHOI, "ket_qua": "tu_choi_moi_nop_lai"})
    kq = khau(out, **MO)
    assert (kq["khau"], kq["tap_chi"]) == (4, "Global Heart") and "mời nộp lại" in kq["chi_tiet"][0]
    chay(out, {**NOP, "ngay": "2027-04-01"}, {**TU_CHOI, "ngay": "2027-05-01"})
    assert khau(out)["khau"] == 1  # lần này từ chối hẳn


def test_tra_lai_ky_thuat_khong_phai_quyet_dinh(out: Path) -> None:
    chay(out, NOP, {"loai": "tra_lai_ky_thuat", "ngay": "2027-01-12", "ly_do_chu": "thiếu bản khai", **BC})
    kq = khau(out)
    assert (kq["khau"], kq["da_qua"]) == (4, [1, 2, 3]) and "thiếu bản khai" in kq["viec"]
    chay(out, {"loai": "nop_lai", "ngay": "2027-01-13", **BC}, TU_CHOI)
    assert VT.bai_hoc(out.parent, nay=NAY)["tap_chi"][0]["ngay_toi_quyet_dinh_dau"] == 50


def test_tap_chi_im_lang_khong_bien_mat_khoi_so_dem(out: Path) -> None:
    chay(out, NOP, {**RUT, "ngay": "2027-05-29"})
    x = VT.bai_hoc(out.parent, nay=NAY)["tap_chi"][0]
    assert (x["nop"], x["so_co_quyet_dinh"], x["ngay_toi_quyet_dinh_dau"], x["ngay_chua_tra_loi"]) == (1, 0, None, 139)
    chay(out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-05-30"})
    assert VT.bai_hoc(out.parent, nay=NAY)["tap_chi"][1]["ngay_chua_tra_loi"] == 2


def test_dang_du_da_rut_thi_giu_chua_cho_nop_noi_khac(out: Path) -> None:
    chay(out, NOP, RUT, DANG)
    assert "vẫn bị đăng" in khau(out)["viec"] and "yêu cầu gỡ" in VT._doc_ca(out, MA)["su_kien"][-1]["ghi_chu_may"]
    assert VT.ghi(MA, out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-05-30"}, NAY)


def test_nop_sau_khi_bi_thu_hoi_va_ban_dich_cua_bai_da_dang(out: Path) -> None:
    chay(out, NOP, NHAN, DANG)
    assert any("xuất bản lần hai" in y for y in VT.ghi(MA, out, {**NOP, "ngay": "2027-05-30"}, NAY))
    chay(out, {**RUT, "ngay": "2027-05-28"}, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-05-30"})
    assert "đã bị rút" in VT._doc_ca(out, MA)["su_kien"][-1]["ghi_chu_may"]


@pytest.mark.parametrize("them, chu", [
    ({"khong_can_sua": "đã giải thích ở thư", "tra_loi": "We have rerun the model; the OR is 2.41."}, "nói đã làm"),
    ({"khong_can_sua": "đã giải thích trong thư", "tra_loi": "The adjusted OR is 2.41."}, "số 2.41"),
    ({"dong_y": False, "can_cu": "PMID 12345678", "tra_loi": "We removed 14 participants."}, "nói đã làm"),
    ({"khong_can_sua": "không cần", "tra_loi": "Chúng tôi đã chạy lại mô hình."}, "nói đã làm"),
])
def test_hua_o_muc_khai_khong_sua_thi_nhac(out: Path, them: dict, chu: str) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    kq = tra_loi(out, {**N1, "cau_moi": "", **them})
    assert any(chu in x for x in kq["nhac"]), kq
    assert "điều máy không chắc phải xem" in khau(out, **MO)["viec"]


def test_khuon_mau_de_nguyen_khong_bao_gio_dat(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    mau = VT.MAU["tep_phan_hoi"]["nhan_xet"][0]
    assert tra_loi(out, mau)["loi"]
    nua = {**mau, "nguyen_van": "Add a model.", "loai": "phan_tich", "tra_loi": "We added it."}
    loi = " ".join(tra_loi(out, nua)["loi"])
    assert "không có tệp" in loi and "làm lại ở G4" in loi
    assert "không ghi câu mới" in " ".join(tra_loi(out, {**nua, "tep_sua": ""})["loi"])


def test_tep_sua_phai_la_tep_khac_va_moi_hon_ngay_nop(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    bai = f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    assert any("chính bài báo" in x for x in tra_loi(out, {**N1, "cau_moi": "", "tep_sua": bai})["loi"])
    p = out / "PHU_LUC.md"
    p.write_text("x", encoding="utf-8", newline="\n")
    x = VT.dt.datetime(2026, 12, 1).timestamp()
    VT.os.utime(p, (x, x))
    assert any("không đổi từ trước ngày nộp" in y
               for y in tra_loi(out, {**N1, "cau_moi": "", "tep_sua": "PHU_LUC.md"})["nhac"])
    kq = tra_loi(out, {**N1, "loai": "phan_tich", "da_lam_lai": "KHONG_CO.csv",
                       "cau_moi": "", "tep_sua": "PHU_LUC.md"})
    assert any("KHONG_CO.csv" in y for y in kq["nhac"])


def test_khai_bao_doi_thi_ve_g9(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    kq = tra_loi(out, {**N1, "loai": "khai_bao"})
    assert kq["ve_cong"] == {"G9": ["R1C1"]} and any("làm lại ở G9" in x for x in kq["loi"])


def test_mui_gio_nao_cung_doc_duoc_so(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ghi lúc 6 giờ sáng ở Việt Nam, máy đặt giờ UTC đọc lại: vẫn là hôm qua ở đó, sổ không được thành sổ hỏng."""
    chay(out, {**NOP, "ngay": "2027-06-01"})
    assert VT.doc_so(out, MA, dt.date(2027, 5, 31))[1] == "cho"
    assert VT.doc_so(out, MA, dt.date(2027, 5, 30))[1] == "hong"  # lệch hơn một ngày thì đúng là sai

    class Gio(dt.datetime):
        @classmethod
        def now(cls, tz: object = None) -> dt.datetime:  # type: ignore[override]
            return dt.datetime(2026, 12, 29, 23, 30, tzinfo=dt.timezone.utc).astimezone(tz)  # type: ignore[arg-type]

    monkeypatch.setattr(VT.dt, "datetime", Gio)
    assert VT.hom_nay() == dt.date(2026, 12, 30)


def test_han_sua_giu_qua_thu_khong_nhac_han(out: Path) -> None:
    chay(out, NOP, {**SUA, "han_sua": "2027-04-30"}, {"loai": "gia_han", "ngay": "2027-04-01", "han_sua": "2027-05-20",
                                                  **BC})
    assert khau(out)["han"] == "2027-05-20"
    thu = {k: v for k, v in SUA.items() if k != "han_sua"}
    chay(out, {**thu, "ngay": "2027-04-20", "ket_qua": "sua_nho"})
    assert khau(out)["han"] == "2027-05-20" and "quá hạn" in khau(out)["chi_tiet"][0]
    chay(out, {"loai": "nop_lai", "ngay": "2027-05-01", **BC}, {**thu, "ngay": "2027-05-20"})
    assert khau(out)["han"] is None  # vòng mới thì hạn cũ hết hiệu lực


def test_nop_lai_khi_tra_loi_con_thieu_thi_ghi_nhung_noi_ro(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    chay(out, NOP, SUA, {"loai": "nop_lai", "ngay": "2027-04-01", **BC})
    assert "chưa đạt" in VT._doc_ca(out, MA)["su_kien"][-1]["ghi_chu_may"]


@pytest.mark.parametrize("ten, gan", [("Global Heart Journal", True), ("Globl Heart", True), ("BMJ Open", False),
                                      ("Tạp chí dự phòng Hai", False), ("Annals of Something Else", False)])
def test_ten_go_lech_thi_hoi_lai(out: Path, ten: str, gan: bool) -> None:
    assert bool(VT.ghi(MA, out, {**NOP, "tap_chi": ten}, NAY)) is gan
    if gan:
        assert VT.ghi(MA, out, {**NOP, "tap_chi": ten}, NAY, xac_nhan_ten=True) == []


def test_ghi_trung_mot_thu_thi_bao(out: Path) -> None:
    chay(out, NOP, SUA)
    assert "đã ghi ở #2" in VT.ghi(MA, out, SUA, NAY)[0]
    chay(out, {**SUA, "bang_chung": "thư của phản biện 2"})


@pytest.mark.parametrize("noi, duoc", [("10.5334/gh.1", True), ("doi:10.5334/gh.1", True), ("http://a.vn/bai/2", True),
                                       ("Tập 12, số 3, 2027, trang 45-52", True), ("sẽ có 2", False),
                                       ("số 3 năm 2027", False), ("Tập 12, số 3, trang 45-52", False)])
def test_noi_dang_cua_tap_chi_in(noi: str, duoc: bool) -> None:
    assert VT._noi_dang(noi) is duoc


@pytest.mark.parametrize("ngay", ["20270110", "2027-1-10", "2027-W02-1"])
def test_ngay_phai_dung_dang(out: Path, ngay: str) -> None:
    assert "YYYY-MM-DD" in " ".join(VT.ghi(MA, out, {**NOP, "ngay": ngay}, NAY))


def test_nop_va_sua_cung_ngay_thi_khong_bao_oan(out: Path) -> None:
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    bai.write_text(MOI, encoding="utf-8", newline="\n")
    x = VT.dt.datetime(2027, 1, 10, 12).timestamp()
    VT.os.utime(bai, (x, x))
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    kq = tra_loi(out, N1)
    assert kq["loi"] == [] and any("cùng ngày" in y for y in kq["nhac"])


# ── sổ: bền, truy được, không mất ──
def test_hai_nguoi_ghi_cung_luc_khong_mat_su_kien(out: Path) -> None:
    import subprocess

    meta(out, VT.hom_nay())
    ngay = VT.hom_nay().isoformat()
    chung = [sys.executable, str(GOC / "tools" / "vong_tap_chi.py"), "--exports", str(out.parent), "--study", MA,
             "--ngay", ngay, "--nguoi", "BS B", "--bang-chung", "thư"]
    im = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    ds = [subprocess.Popen([*chung, "--ghi", "nop", "--tap-chi", t], **im)  # type: ignore[call-overload]
          for t in ("Global Heart", "BMJ Open", "PLOS ONE", "BMC Public Health")]
    ma = [p.wait(timeout=120) for p in ds]
    assert sorted(ma) == [0, 1, 1, 1]  # đúng một người ghi được, ba người kia được báo là chưa ghi
    assert len(VT._doc_ca(out, MA)["su_kien"]) == 1


def test_mat_so_thi_noi_mat_khong_coi_la_chua_nop(out: Path) -> None:
    chay(out, NOP)
    VT.tep_so(out, MA).unlink()
    assert khau(out)["ten_khau"] == "Sổ hỏng" and "mất sổ" in khau(out)["chi_tiet"][0]
    assert "mất sổ" in VT.ghi(MA, out, {**NOP, "tap_chi": "BMJ Open"}, NAY)[0]


def _doi_so(out: Path, lam: object) -> None:
    p = VT.tep_so(out, MA)
    d = json.loads(p.read_text(encoding="utf-8"))
    lam(d)  # type: ignore[operator]
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


@pytest.mark.parametrize("lam, dong", [
    (lambda d: d["su_kien"][0].update(ngay="2027-01-05"), "#1"),
    (lambda d: d["su_kien"][1].update(bang_chung="thư khác"), "#2"),
])
def test_sua_tay_so_thi_neu_dung_dong_va_khong_tu_mat(out: Path, lam: object, dong: str) -> None:
    chay(out, NOP, SUA)
    assert not any("ngoài công cụ" in x for x in khau(out)["chi_tiet"])
    _doi_so(out, lam)
    assert dong in khau(out)["chi_tiet"][0] and "ngoài công cụ" in khau(out)["chi_tiet"][0]
    # chưa đối chiếu thì chưa ghi gì lên trên, nên không rửa được dấu
    assert dong in VT.ghi(MA, out, {**SUA, "ngay": "2027-04-02", "bang_chung": "thư sau"}, NAY)[0]
    so = int(dong[1:])
    chay(out, {"loai": "sua_so", "so_thu_tu": so, "o": "xac_nhan", "ly_do_chu": "đã đối chiếu thư gốc",
               "ngay": "2027-06-01", "nguoi": "BS B"})
    assert not any("ngoài công cụ" in x for x in khau(out)["chi_tiet"])


def test_so_khong_co_dau_thi_noi_la_khong_biet(out: Path) -> None:
    chay(out, NOP)
    _doi_so(out, lambda d: d.pop("bam_cuoi"))
    VT._tep_sao(out, MA).unlink()
    assert "không mang dấu băm" in khau(out)["chi_tiet"][0]


def test_so_nhieu_cho_sai_thi_sua_tung_cho(out: Path) -> None:
    chay(out, NOP, SUA)
    _doi_so(out, lambda d: (d["su_kien"][0].update(ngay="hôm qua"), d["su_kien"][1].update(ngay="hôm nay")))
    s_ = {"loai": "sua_so", "o": "ngay", "ly_do_chu": "ngày hỏng", "ngay": "2027-06-01", "nguoi": "BS B"}
    assert khau(out)["ten_khau"] == "Sổ hỏng" and khau(out)["lenh"]
    assert VT.ghi(MA, out, {**s_, "so_thu_tu": 1, "gia_tri": "vẫn sai"}, NAY)
    chay(out, {**s_, "so_thu_tu": 1, "gia_tri": "2027-01-10"})
    chay(out, {**s_, "so_thu_tu": 2, "gia_tri": "2027-03-01"})
    assert VT.doc_so(out, MA, NAY)[1] == "sua"


def test_khong_ghi_duoc_thi_noi_bang_tieng_viet_va_so_giu_nguyen(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    chay(out, NOP)
    goc = VT.tep_so(out, MA).read_bytes()

    def hong(*_a: object) -> None:
        raise PermissionError("OneDrive đang giữ tệp")

    monkeypatch.setattr(VT.os, "replace", hong)
    assert "Sổ giữ nguyên" in VT.ghi(MA, out, SUA, NAY)[0]
    assert VT.tep_so(out, MA).read_bytes() == goc and not list(out.glob("*.tam"))


def test_ghi_luc_va_nguoi_bao_hien_trong_lich_su(out: Path) -> None:
    chay(out, NOP)
    assert VT._doc_ca(out, MA)["su_kien"][0]["ghi_luc"].endswith("+07:00")
    assert khau(out)["lich_su"][0]["nguoi"] == BC["nguoi"]
    assert f"[{BC['nguoi']} báo; {BC['bang_chung']}]" in VT.in_vong(khau(out), VT._dong)


# ── lệnh in ra ──
def test_lenh_in_ra_khong_thanh_lenh_la_va_mang_theo_thu_muc(out: Path, tmp_path: Path) -> None:
    import shlex
    import subprocess

    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    doc = f"BMJ $(touch {tmp_path}/PWN) \"x\" 'y' & ; Open"
    m["gate_params"] = {"CONG_BO": {"muc_tieu": "KHONG", "tap_chi": [{"vai": "chinh", "ten": doc}]}}
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
    (out / f"G7_A8_MANUSCRIPT_{MA}.md").write_text("Bài", encoding="utf-8", newline="\n")
    kq = khau(out)
    assert kq["lenh"][3:5] == ["--dat-dich", doc] and kq["lenh"][-2:] == ["--exports", str(out.parent)]
    dong = VT._dong(kq["lenh"])
    assert doc in shlex.split(dong.split("&&", 1)[1])
    if VT.os.name != "nt":
        subprocess.run(["sh", "-n", "-c", dong], check=True)
        subprocess.run(["sh", "-c", dong.replace("python3 ", "echo ", 1)], check=True, stdout=subprocess.DEVNULL)
        assert not (tmp_path / "PWN").exists()


def test_dat_dich_ghi_dung_ten_khong_dung_toi_bai(out: Path) -> None:
    bai = (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").read_bytes()
    chay(out, NOP, TU_CHOI)
    kq = khau(out)
    assert "Tạp chí dự phòng Một" not in " ".join(kq["lenh"])  # máy không điền sẵn lựa chọn thay bác sĩ
    assert VT.dat_dich(MA, out, "Tạp chí dự phòng Hai", "Claude", NAY)
    assert VT.dat_dich(MA, out, "Tạp chí dự phòng Hai", "BS B", NAY) == []
    g = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))["gate_params"]
    assert g["G7"]["target_journal"] == g["G9"]["target_journal"] == "Tạp chí dự phòng Hai"
    assert (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").read_bytes() == bai
    assert "chọn tạp chí «Tạp chí dự phòng Hai»" in khau(out)["lich_su"][-1]["chu"]


def test_dung_roi_chon_tap_chi_moi_thi_mo_lai_vong(out: Path) -> None:
    chay(out, NOP, TU_CHOI, {"loai": "dung", "ngay": "2027-03-02", "ly_do_chu": "hết thời gian", "nguoi": "BS B"},
         {**HOC, "ngay": "2027-03-03"})
    assert khau(out)["khep_kin"] is True
    assert VT.dat_dich(MA, out, "Tạp chí dự phòng Hai", "BS B", NAY) == []
    assert khau(out)["khep_kin"] is False and khau(out)["khau"] in (1, 2, 3, 4)


@pytest.mark.parametrize("loai", sorted(VT.MAU["vi_du"]))
def test_vi_du_trong_khuon_chay_duoc_sau_khi_thay_o(loai: str) -> None:
    """Người mới chỉ đọc --mau: thay các ô <…> là lệnh phải qua được bộ đọc tham số."""
    import shlex

    a = shlex.split(VT.MAU["vi_du"][loai])
    assert a[:2] == ["python3", "tools/vong_tap_chi.py"] and (
        loai == "chon_dich" or all(VT._co(k) in a for k in VT.SU_KIEN[loai.split(":")[0]][0]))
    assert VT.main([("1" if x.startswith("<số ")
                     else "khong-co" if "mã đề tài" in x else "x") if x.startswith("<") else x
                    for x in a[2:]]) == 3
    # mã 3 ở đây là «không có đề tài đó», không phải sai cờ


def test_nguoi_moi_ghi_mot_lan_nop_bang_dong_lenh(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ex = ["--exports", str(out.parent), "--study", MA, "--ghi", "nop"]
    assert VT.main([*ex, "--tap_chi", "Global Heart"]) == 1
    loi = capsys.readouterr().err
    assert "thiếu --bang-chung" in loi and "--mau" in loi
    assert VT.main([*ex, "--tap_chi", "Global Heart", "--bang_chung", "mã GH-1", "--nguoi", "BS B",
                    "--ngay", VT.hom_nay().isoformat()]) == 0
    assert "ĐÃ GHI" in capsys.readouterr().err


def test_ho_so_hong_thi_noi_ho_so_hong(out: Path) -> None:
    (out / "study_meta.json").write_text("{", encoding="utf-8", newline="\n")
    assert (khau(out)["ten_khau"], khau(out)["ai"]) == ("Hồ sơ hỏng", VT.AGENT)
    chay(out, NOP, TU_CHOI)  # hồ sơ mất tên thì bài học vẫn còn
    assert VT.nhac_bai_hoc(out.parent, "DT-SAU", ["G4"], nay=NAY)


def test_da_khai_q1_thi_khong_hoi_lai(out: Path) -> None:
    (out / "study_meta.json").write_text('{"title_vi":"x","gate_params":{"CONG_BO":{"muc_tieu":"Q1"}}}',
                                        encoding="utf-8", newline="\n")
    assert khau(out)["viec"].startswith("chọn tạp chí Q1") and "hay không nhắm" not in khau(out)["viec"]


# ── bài học ──
def test_bai_hoc_nguoi_viet_dung_truoc_gop_tu_choi_va_noi_con_nua(out: Path) -> None:
    hoc = {**HOC, "cong": "G1"}
    chay(out, NOP, {**TU_CHOI, "ly_do": "pham_vi"}, {**hoc, "ngay": "2027-03-02", "noi_dung": "Phải có nhóm chứng"},
         {**hoc, "ngay": "2027-03-03", "noi_dung": "phải có  nhóm chứng"},
         {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-03-10"}, {**TU_CHOI, "ly_do": "pham_vi", "ngay": "2027-04-01"})
    ds = VT.nhac_bai_hoc(out.parent, "SAU", ["G1"], nay=NAY)
    assert len(ds) == 2 and "Phải có nhóm chứng" in ds[0] and "2 lần không được nhận vì ngoài phạm vi" in ds[1]
    for i in range(4):
        chay(out, {**hoc, "ngay": "2027-05-01", "noi_dung": f"bài học số {'abcd'[i]} khác hẳn"})
    assert "còn 3 bài học nữa" in VT.nhac_bai_hoc(out.parent, "SAU", ["G1"], nay=NAY)[3]


def test_so_hong_cua_de_tai_khac_duoc_neu_ten(out: Path) -> None:
    VT.tep_so(out, MA).write_text("{", encoding="utf-8", newline="\n")
    assert VT.nhac_bai_hoc(out.parent, "SAU", ["G1"], nay=NAY) == [
        f"chưa đọc được sổ tạp chí của {MA}: bài học ở đó chưa tính"]


# ── chốt cũ mà đột biến của người thẩm định cho thấy chưa có phép thử ──
def test_kiem_the_le_dung_tap_chi_va_con_han(out: Path) -> None:
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    x = VT.dt.datetime(2027, 1, 2, 12).timestamp()
    VT.os.utime(bai, (x, x))
    chay(out, {"loai": "kiem_the_le", "tap_chi": "Global Heart", "ngay": "2027-01-03", **BC})
    sk = VT.doc_so(out, MA, NAY)[0]
    assert VT._da_kiem_tay(sk, "Global Heart", bai, dt.date(2027, 4, 3)) is True
    assert VT._da_kiem_tay(sk, "Global Heart", bai, dt.date(2027, 4, 4)) is False
    assert VT._da_kiem_tay(sk, "BMJ Open", bai, dt.date(2027, 1, 4)) is False


def test_hang_qua_han_thi_ve_khau_mot_va_sat_nop_thi_chat_hon(out: Path) -> None:
    meta(out, dt.date(2027, 1, 1))
    assert (khau(out)["khau"], khau(out)["ai"]) == (1, VT.AGENT)
    meta(out, dt.date(2027, 4, 20))  # 42 ngày: còn dùng ở G8, quá hạn 30 ngày khi đã có thư gửi
    assert khau(out)["khau"] == 2
    (out / f"G9_COVER_LETTER_{MA}.md").write_text("x", encoding="utf-8", newline="\n")
    assert khau(out)["khau"] == 1


def test_bai_con_o_cho_va_lech_pham_vi(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": "", "dich": "x"})
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    chay(out, NOP, {**TU_CHOI, "ly_do": "pham_vi"})
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    m["gate_params"]["CONG_BO"]["tap_chi"][1]["ten"] = "Journal of Backup One"
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
    assert VT.dat_dich(MA, out, "Journal of Backup One", "BS B", NAY) == []
    assert "chưa đổi chữ nào" not in khau(out, **MO)["viec"]  # lệch phạm vi thì gửi nguyên bài là hợp lệ
    bai.write_text(CU + "\n[CẦN BỔ SUNG]\n", encoding="utf-8", newline="\n")
    assert "bài còn ô chờ điền" in khau(out, **MO)["chi_tiet"]


def test_tra_loi_thua_nhan_xet_va_ma_thoat(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    assert any("có 1 nhận xét, tệp trả lời có 2" in x for x in tra_loi(out, N1, N2)["loi"])
    ex = ["--exports", str(out.parent), "--study", MA, "--ra-phan-hoi"]
    assert VT.main(ex) in (1, 2)
    kq = tra_loi(out, {**N1, "cau_moi": N1["cau_moi"].replace("'", "’")})
    assert kq["loi"] == []


# ── đi ngẫu nhiên: nhiều đề tài giả lập qua mọi nhánh ──
def _su_kien_ngau_nhien(r: object, ngay: dt.date, dang: str) -> dict:
    loai = r.choice(sorted(set(VT.SU_KIEN) - {"kiem_the_le", "xet_dau"}))  # type: ignore[attr-defined]
    ten = r.choice(["Global Heart", "BMJ Open", "PLOS ONE", "Tạp chí dự phòng Một"])  # type: ignore[attr-defined]
    x = {"loai": loai, "ngay": ngay.isoformat(), "nguoi": "BS B", "bang_chung": f"thư {r.random()}",  # type: ignore
         "ly_do_chu": "lý do thật", "noi_dang": "10.1234/x", "noi_dung": f"bài học {r.random()}",  # type: ignore
         "cong": r.choice(VT.LT.CONG), "ket_qua": r.choice(sorted(VT.QUYET_DINH)),  # type: ignore[attr-defined]
         "ly_do": r.choice(sorted(VT.LY_DO)), "so_nhan_xet": r.randint(1, 4),  # type: ignore[attr-defined]
         "han_sua": (ngay + dt.timedelta(days=30)).isoformat(), "so_thu_tu": r.randint(1, 5),  # type: ignore
         "o": r.choice(["huy", "ngay", "ly_do_chu"]), "gia_tri": ngay.isoformat()}  # type: ignore[attr-defined]
    if loai in ("nop", "chon_dich", "noi_cu_dang", "noi_cu_xong"):
        x["tap_chi"] = ten
    elif loai == "doi_ten":
        x["tap_chi"] = r.choice([ten, "Tên Hoàn Toàn Mới"])  # type: ignore[attr-defined]
    elif r.random() < 0.5:  # type: ignore[attr-defined]
        x["tap_chi"] = r.choice([dang or ten, ten])  # type: ignore[attr-defined]
    can = {*VT.SU_KIEN[loai][0], "loai", "ngay", "nguoi", "bang_chung", "tap_chi"}
    can |= {"ket_qua": set(), "quyet_dinh": {"ly_do", "ly_do_chu", "so_nhan_xet", "han_sua"}}.get(loai, set())
    return {k: v for k, v in x.items() if k in can or (loai == "sua_so" and k == "gia_tri")}


def test_di_ngau_nhien_khong_pha_bat_bien() -> None:
    """Bất biến phải đúng ở mọi đường đi: không nộp hai nơi, sổ đã nhận thì đọc lại được, dòng cũ không mất."""
    import random

    da_qua_tt, da_ghi = set(), set()
    for hat in range(100):
        r = random.Random(hat)
        so: list = []
        ngay = dt.date(2026, 1, 1)
        con, tt = [], "chua"
        for _ in range(40):
            da_qua_tt.add(tt)
            dang = con[-1]["_tc"] if con else ""
            x = _su_kien_ngau_nhien(r, ngay, dang)
            sau, tt2, loi2 = VT._tinh_chuoi([*so, x], NAY)
            if loi2:
                continue
            if x["loai"] == "nop":
                assert tt in (*VT._NOP_DUOC, "dang_trai_y")  # không bao giờ nhận lần nộp khi bài còn ở một nơi khác
            if x["loai"] in VT.CUA_MOT_LAN_NOP and x.get("tap_chi"):
                doi = [VT._ten_goc(y["tap_chi"]) for y in sau if y["loai"] == "doi_ten"]
                assert VT._ten_goc(x["tap_chi"]) in {VT._ten_goc(dang), *doi}
            mo = [y["loai"] for y in sau if y["loai"] in ("nop", "rut", "dang", "quyet_dinh")]
            assert not any(a == b == "nop" for a, b in zip(mo, mo[1:])), so
            so.append(x)
            con, tt = sau, tt2
            da_ghi.add(x["loai"])
            ngay += dt.timedelta(days=r.randint(0, 9))
    assert da_qua_tt == set(VT.TEN_TT) and da_ghi == set(VT.SU_KIEN) - {"kiem_the_le", "xet_dau"}


def _mot_doi(goc: Path, hat: int) -> dict:
    """Một đề tài giả lập đi hết đời trên tệp thật: đọc việc kế, ghi điều người báo, trả lời nhận xét; soi từng bước."""
    import random

    r = random.Random(hat)
    ma = f"GIA-LAP-{hat}"
    out = goc / ma
    out.mkdir(parents=True)
    meta(out, dt.date(2026, 1, 1))
    bai = out / f"G7_A8_MANUSCRIPT_EN_{ma}.md"
    bai.write_text(CU, encoding="utf-8", newline="\n")
    ngay, tt, thay, khau_da_qua = dt.date(2026, 1, 2), "chua", set(), set()
    for buoc in range(14):
        if r.random() < 0.5:  # có lúc người tra lại hạng, có lúc để quá hạn
            meta(out, ngay)
        khoa = r.random() < 0.7
        kq = VT.tinh(ma, out, ngay, da_khoa=lambda *_: (khoa, "" if khoa else "G7"))
        assert isinstance(kq["viec"], str) and kq["viec"].strip(), kq
        assert kq["ai"] in (VT.NGUOI, VT.AGENT, VT.CHO, VT.XONG), kq
        assert kq["khau"] is None or 1 <= kq["khau"] <= 8, kq
        assert kq["ten_khau"] not in ("Sổ hỏng", "Hồ sơ hỏng"), kq
        assert not kq.get("lenh") or VT._dong(kq["lenh"]).startswith("cd ")
        json.dumps(VT.in_vong(kq, VT._dong), ensure_ascii=False)
        khau_da_qua.add(kq["khau"])
        con, tt, loi = VT.doc_so(out, ma, ngay)
        assert loi == []
        if tt == "sua" and r.random() < 0.8:
            du = r.random() < 0.7
            vong = VT._vong_sua(con)[0]
            bai.write_text(MOI + f"\n{buoc}\n", encoding="utf-8", newline="\n")
            VT.tep_phan_hoi(out, ma, vong).write_text(json.dumps({"nhan_xet": [N1, N2] if du else [N1]}),
                                                      encoding="utf-8", newline="\n")
        truoc = len(VT._doc_ca(out, ma)["su_kien"]) if VT.tep_so(out, ma).exists() else 0
        x = _su_kien_ngau_nhien(r, ngay, con[-1]["_tc"] if con else "")
        if x["loai"] == "dung" and r.random() < 0.8:
            continue
        bao = VT.ghi(ma, out, x, ngay, xac_nhan_ten=True)
        sau = len(VT._doc_ca(out, ma)["su_kien"]) if VT.tep_so(out, ma).exists() else 0
        assert sau == truoc + (not bao), (bao, x)  # hoặc ghi đúng một dòng, hoặc nói lý do và không ghi gì
        if not bao:
            assert x["loai"] != "nop" or tt in VT.SU_KIEN["nop"][1]
            thay |= {x["loai"], VT.doc_so(out, ma, ngay)[1]}
            ngay += dt.timedelta(days=r.randint(0, 25))
    assert not any("ngoài công cụ" in y for y in VT.tinh(ma, out, ngay)["chi_tiet"])
    return {"thay": thay, "khau": khau_da_qua}


def test_nhieu_de_tai_gia_lap_di_het_doi(tmp_path: Path) -> None:
    thay: set = set()
    for hat in range(25):
        thay |= _mot_doi(tmp_path, hat)["thay"]
    b = VT.ban(tmp_path, nay=dt.date(2027, 12, 1))
    assert len(b["de_tai"]) == 25 and {"nop", "quyet_dinh", "het"} <= thay


# ── đảo từng điều kiện trong mã (30/12/2026): các phép thử dưới bắt những con sống sót ──
def _loi(x: dict, truoc: str = "cho", moc: dt.date | None = None, dang: str = "Global Heart") -> str:
    return " | ".join(VT.kiem_su_kien({"ngay": "2027-03-01", **BC, **x}, truoc, moc, NAY, dang)[0])


def test_cau_giai_thich_chi_hien_dung_cho() -> None:
    du = {k: "x1" for k in ("noi_dang", "gia_tri")} | {"tap_chi": "Global Heart", "ly_do_chu": "lý do", "cong": "G1",
          "noi_dung": "bài học", "ket_qua": "nhan", "han_sua": "2027-04-01", "so_thu_tu": 1, "o": "ngay",
          "gia_tri": "2027-01-01",
          "noi_dang": "10.1/x"}
    for loai, (_, duoc) in VT.SU_KIEN.items():
        for tt in VT.TEN_TT:
            y = _loi({**du, "loai": loai}, tt)
            assert ("không ghi được" in y) is (tt not in duoc), (loai, tt)
            assert ("không nộp hai nơi" in y) is (loai == "nop" and tt in set(VT.TRONG_TAY_TAP_CHI) - {"dang_trai_y"})
            assert ("xuất bản lần hai" in y) is (loai == "nop" and tt == "dang"), (loai, tt)
            assert ("trả lời là bài đã rút" in y) is (loai == "quyet_dinh" and tt == "da_rut"), (loai, tt)
            assert "không ghi lẫn" not in y and "không ghi lẫn" not in _loi({**du, "loai": loai}, tt, dang="")
            khac = "không ghi lẫn" in _loi({**du, "loai": loai, "tap_chi": "BMJ Open"}, tt)
            assert khac is (loai in VT.CUA_MOT_LAN_NOP), (loai, tt)


@pytest.mark.parametrize("so, duoc", [(1, True), (0, False), (-1, False), (True, False), ("2", False), (None, False)])
def test_so_nhan_xet_phai_la_so_dem(so: object, duoc: bool) -> None:
    assert ("so_nhan_xet" in _loi({"loai": "quyet_dinh", "ket_qua": "sua_lon", "so_nhan_xet": so})) is not duoc


@pytest.mark.parametrize("han, duoc", [("2027-03-01", True), ("2027-02-28", False), ("mai", False), ("20270401", False),
                                       ("", True)])
def test_han_sua_tu_ngay_nhan_thu_tro_di(han: str, duoc: bool) -> None:
    x = {"loai": "quyet_dinh", "ket_qua": "sua_lon", "so_nhan_xet": 1, "han_sua": han}
    assert ("han_sua không hợp lệ" in _loi(x)) is not duoc


def test_ngay_cua_su_kien_va_cua_dong_sua() -> None:
    x = {"loai": "quyet_dinh", "ket_qua": "nhan"}
    assert _loi(x, moc=dt.date(2027, 3, 1)) == "" and "trước sự kiện liền trước" in _loi(x, moc=dt.date(2027, 3, 2))
    s = {"loai": "sua_so", "so_thu_tu": 1, "o": "ngay", "ly_do_chu": "gõ nhầm", "gia_tri": "2027-01-02"}
    assert _loi(s, moc=dt.date(2027, 3, 2)) == ""
    assert "ngày ở tương lai" in _loi({**x, "ngay": "2027-06-02"}) and _loi({**x, "ngay": "2027-06-01"}) == ""
    assert "sua_so cần" in _loi({**s, "so_thu_tu": "1"}) and "sua_so cần" in _loi({**s, "o": "la"})


@pytest.mark.parametrize("bc, duoc", [("GH-101", True), ("[CẦN BỔ SUNG 1]", False),
                                      ("mã 1 [CẦN KIỂM]", False), ("<mã bài 1>", False), ("", False),
                                      ("biên nhận", True)])
def test_bang_chung_la_ma_hoac_chu_khong_phai_o_cho(bc: str, duoc: bool) -> None:
    assert ("bang_chung" in _loi({"loai": "nop", "tap_chi": "A Journal", "bang_chung": bc}, "chua")) is not duoc


def test_dan_nguyen_lenh_mau_thi_khong_ghi_gi(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Lệnh in ra có ô <…> đã bọc nháy: dán chạy luôn mà chưa thay thì phải bị chặn, từng ô một."""
    import shlex

    for loai in VT.MAU["vi_du"]:
        a = shlex.split(VT.MAU["vi_du"][loai].replace("<mã đề tài>", MA))[2:]
        assert VT.main([*a, "--exports", str(out.parent)]) != 0, loai
    x = {**NOP, "nguoi": "<tên người báo>", "tap_chi": "<tên tạp chí>"}
    loi = " ".join(VT.ghi(MA, out, x, NAY))
    assert "nguoi còn là ô mẫu" in loi and "tap_chi còn là ô mẫu" in loi and not VT.tep_so(out, MA).exists()


def test_loi_van_con_o_cho_thi_chua_tinh() -> None:
    assert "thiếu ly_do_chu" in _loi({"loai": "rut", "ly_do_chu": "rút vì [CẦN BỔ SUNG]"})
    assert "ly_do_chu có ký tự điều khiển" in _loi({"loai": "rut", "ly_do_chu": "rút\x1b[2J bài"})
    # số nguyên lạc vào ô mã không được làm qua: ô phải là chữ
    assert "thiếu ly_do_chu" in _loi({"loai": "rut", "ly_do_chu": "12345"})


def test_sua_so_chi_sua_dong_truoc_no() -> None:
    s = {"loai": "sua_so", "ngay": "2027-03-01", "nguoi": "BS B", "ly_do_chu": "nhầm", "gia_tri": "2027-01-11"}
    chuoi = lambda *ds: VT._tinh_chuoi([NOP, *ds], NAY)  # noqa: E731
    assert chuoi({**s, "so_thu_tu": 1, "o": "ngay"})[0][0]["ngay"] == "2027-01-11"
    for so in (2, 3, 0):  # chính nó, dòng chưa có, dòng không có
        assert "không có sự kiện số" in chuoi({**s, "so_thu_tu": so, "o": "ngay"})[2][0]
    # sửa một dòng sửa thì không được, huỷ một dòng sửa thì được và dòng gốc trở lại như cũ
    hai = chuoi({**s, "so_thu_tu": 1, "o": "ngay"}, {**s, "so_thu_tu": 2, "o": "ngay"})
    assert "không có sự kiện số 2" in hai[2][0]
    con, tt, loi = chuoi({**s, "so_thu_tu": 1, "o": "huy"}, {**s, "so_thu_tu": 2, "o": "huy"})
    assert (loi, tt, [x["_so"] for x in con]) == ([], "cho", [1]) and "_sua" not in con[0]



def test_khoa_bi_giu_thi_noi_dang_ban_va_khong_ghi(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    goc = VT._khoa
    with VT._khoa(out):
        with pytest.raises(TimeoutError), VT._khoa(out, cho_giay=0.1):
            pass
        monkeypatch.setattr(VT, "_khoa", lambda o: goc(o, 0.1))
        assert "một lệnh khác đang ghi sổ này" in VT.ghi(MA, out, NOP, NAY)[0]
    assert VT.ghi(MA, out, NOP, NAY) == []  # nhả ra thì ghi được ngay


@pytest.mark.parametrize("noi", ['{"schema": "vong_tap_chi/v1", "study": "DT-VONG", "su_kien": {}}',
                                 '{"schema": "khac/v1", "study": "DT-VONG", "su_kien": []}',
                                 '{"schema": "vong_tap_chi/v1", "study": "DT-KHAC", "su_kien": []}', "[]", ""])
def test_so_la_thi_hong_chu_khong_phai_chua_nop(out: Path, noi: str) -> None:
    VT.tep_so(out, MA).write_text(noi, encoding="utf-8", newline="\n")
    assert VT.doc_so(out, MA, NAY)[1] == "hong"
    assert "không ghi đè" in VT.ghi(MA, out, NOP, NAY)[0] and VT.tep_so(out, MA).read_text(encoding="utf-8") == noi


def test_so_la_lien_ket_dut_thi_la_mat_so(out: Path) -> None:
    try:
        VT.tep_so(out, MA).symlink_to(out / "khong_co.json")
    except OSError:
        pytest.skip("máy này không cho tạo liên kết")
    assert VT.doc_so(out, MA, NAY)[1] == "hong"


def test_xac_nhan_va_sua_so_dem(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 2})
    s = {"loai": "sua_so", "ngay": "2027-03-02", "nguoi": "BS B", "ly_do_chu": "đếm lại"}
    for so in (0, 3, "1"):
        assert "không có dòng đó" in VT.ghi(MA, out, {**s, "o": "xac_nhan", "so_thu_tu": so}, NAY)[0]
    chay(out, {**s, "so_thu_tu": 2, "o": "so_nhan_xet", "gia_tri": "5"})
    assert VT.doc_so(out, MA, NAY)[0][1]["so_nhan_xet"] == 5
    chay(out, {**s, "so_thu_tu": 1, "o": "bang_chung", "gia_tri": "12345"})  # mã bài toàn số vẫn là chữ
    assert VT.doc_so(out, MA, NAY)[0][0]["bang_chung"] == "12345"


def test_dong_sua_ma_ban_than_no_sai_thi_khong_nhan(out: Path) -> None:
    chay(out, NOP)
    _doi_so(out, lambda d: d["su_kien"][0].update(ngay="?", bang_chung="", tap_chi=""))
    s = {"loai": "sua_so", "ngay": "2027-06-01", "ly_do_chu": "ghi nhầm", "so_thu_tu": 1, "o": "huy"}
    assert "phải là người" in VT.ghi(MA, out, {**s, "nguoi": "Claude"}, NAY)[0]
    chay(out, {**s, "nguoi": "BS B"})
    assert VT.doc_so(out, MA, NAY)[1] == "chua"


def test_quay_lai_noi_da_moi_nop_lai_thi_noi_do_la_noi_hien_tai(out: Path) -> None:
    """A mời nộp lại, nộp B bị từ chối, rồi nộp lại A: trước đây máy vẫn nói bài đang ở B."""
    chay(out, NOP, {**TU_CHOI, "ket_qua": "tu_choi_moi_nop_lai"}, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-03-05"},
         {**TU_CHOI, "ngay": "2027-04-01"}, {**NOP, "ngay": "2027-04-10"})
    assert khau(out)["tap_chi"] == "Global Heart"
    chay(out, {**SUA, "ngay": "2027-05-01"})
    assert khau(out)["tap_chi"] == "Global Heart" and "«Global Heart»" in khau(out)["lich_su"][-1]["chu"]


def _mot_nx(out: Path, moi: str = MOI, **x: object) -> tuple[str, str]:
    """(lỗi, nhắc) của một nhận xét, bài hiện tại là `moi`."""
    if not VT.tep_so(out, MA).exists():
        chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(moi, encoding="utf-8", newline="\n")
    kq = tra_loi(out, {**N1, **x})
    return " | ".join(kq["loi"]), " | ".join(kq["nhac"])


@pytest.mark.parametrize("tra, con, nhac", [
    ("The OR was 2.41.", "2.41", False), ("The OR was 2.41.", "2.4", True), ("The OR was 2.4.", "2.41", True),
    ("We cite 3 trials.", "", False), ("We enrolled 312 patients.", "1312", True), ("We enrolled 312.", "312,", False),
    ("Reviewer asked about 95.", "", True)])
def test_so_trong_cau_tra_loi_phai_co_trong_bai(out: Path, tra: str, con: str, nhac: bool) -> None:
    loi, n = _mot_nx(out, MOI + f"\nValue {con} here.\n", tra_loi=tra)
    assert loi == "" and ("không thấy trong bài" in n) is nhac
    assert "không thấy trong bài" not in _mot_nx(out, tra_loi="OR 7.77", nguyen_van="Why is the OR 7.77 so high?")[1]


def test_ma_nhan_xet_thieu_trung_va_dong_nao(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 2})
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    khong = {k: v for k, v in N1.items() if k != "ma"}
    assert "dòng 2: thiếu mã hoặc mã trùng" in " ".join(tra_loi(out, N1, khong)["loi"])
    assert "R1C1: thiếu mã hoặc mã trùng" in tra_loi(out, N1, N1)["loi"]


@pytest.mark.parametrize("x, loi_co, loi_khong", [
    ({"dong_y": "có"}, "dong_y phải là true hoặc false", "căn cứ"),
    ({"dong_y": False}, "phải có căn cứ", "câu mới"),
    ({"dong_y": False, "can_cu": "PMID 12345678"}, "", "x"),
    ({"loai": "la"}, "loai phải là một trong", "làm lại ở"),
    ({"cau_moi": "Too short"}, "câu chép quá ngắn", "không tìm thấy"),
    ({"cau_moi": "This sentence is nowhere in the present manuscript."}, "không tìm thấy trong bài", "đã có sẵn"),
    ({"cau_moi": "", "cau_da_bo": "Old sentence that reviewers disliked."}, "", "x"),
    ({"cau_moi": "", "cau_da_bo": "A sentence that never was in the submitted version."}, "không có trong bản đã nộp",
     "vẫn còn"),
    ({"cau_moi": "", "cau_da_bo": "A sensitivity analysis is reported."}, "vẫn còn trong bài", "bản đã nộp"),
    ({"cau_moi": "", "tep_sua": "../DT-VONG/x.md"}, "không có tệp", "không ghi câu mới"),
    ({"loai": "phan_tich"}, "làm lại ở G4", "không ghi câu mới"),
    ({"loai": "phan_tich", "da_lam_lai": "<tệp kết quả>"}, "làm lại ở G4", "x"),
    ({"loai": "chuan_bao_cao"}, "", "x"),
    ({"nguyen_van": "[CẦN BỔ SUNG]"}, "thiếu nguyen_van", "thiếu tra_loi"),
])
def test_tung_loi_cua_mot_nhan_xet(out: Path, x: dict, loi_co: str, loi_khong: str) -> None:
    loi, _ = _mot_nx(out, **x)
    assert (loi_co in loi and (loi_co or loi == "")) and loi_khong not in loi, loi


def test_cau_ghi_la_moi_da_co_san_trong_ban_da_nop(out: Path) -> None:
    cu = CU + "\nThis sentence was already in the first submitted version.\n"
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(cu, encoding="utf-8", newline="\n")
    loi, _ = _mot_nx(out, cu, cau_moi="This sentence was already in the first submitted version.")
    assert "đã có sẵn trong bản đã nộp" in loi


def test_tep_da_nop_do_nguoi_dua_thi_khong_nghi_cung_ngay(out: Path) -> None:
    p = out / "da_gui.md"
    p.write_text(CU, encoding="utf-8", newline="\n")
    x = VT.dt.datetime(2027, 1, 10, 12).timestamp()
    VT.os.utime(p, (x, x))
    assert VT.ghi(MA, out, NOP, NAY, tep_da_nop=p) == []
    chay(out, {**SUA, "so_nhan_xet": 1})
    loi, nhac = _mot_nx(out, cau_moi="", cau_da_bo="A sentence that never was in the submitted version.")
    assert "không có trong bản đã nộp" in loi and "cùng ngày" not in nhac


def test_nop_lai_bang_tep_khac_thi_soat_dung_tep_gui(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    assert tra_loi(out, N1)["loi"]  # bài trong hệ chưa sửa
    p = out / "gui_lai.md"
    p.write_text(MOI, encoding="utf-8", newline="\n")
    assert VT.ghi(MA, out, {"loai": "nop_lai", "ngay": "2027-04-01", **BC}, NAY, tep_da_nop=p) == []
    assert "ghi_chu_may" not in VT._doc_ca(out, MA)["su_kien"][-1]


def test_loi_nhac_khi_nop_chi_hien_dung_luc(out: Path) -> None:
    ghi_chu = lambda: VT._doc_ca(out, MA)["su_kien"][-1].get("ghi_chu_may", "")  # noqa: E731
    chay(out, NOP)
    assert ghi_chu() == ""
    chay(out, {"loai": "tra_lai_ky_thuat", "ngay": "2027-01-12", "ly_do_chu": "thiếu tệp", **BC},
         {"loai": "nop_lai", "ngay": "2027-01-13", **BC})
    assert ghi_chu() == ""  # nộp lại vì lỗi kỹ thuật thì không có thư phản biện nào để soát
    chay(out, NHAN, DANG, {**RUT, "ngay": "2027-05-28"})
    assert ghi_chu() == ""


def test_huy_cua_huy_va_tu_huy(out: Path) -> None:
    s = {"loai": "sua_so", "ngay": "2027-03-01", "nguoi": "BS B", "ly_do_chu": "nhầm"}
    chuoi = lambda *ds: VT._tinh_chuoi([NOP, *ds], NAY)  # noqa: E731
    ngay = {**s, "so_thu_tu": 1, "o": "ngay", "gia_tri": "2027-01-11"}
    con, _, loi = chuoi(ngay, {**s, "so_thu_tu": 2, "o": "huy"}, {**s, "so_thu_tu": 3, "o": "huy"})
    assert loi == [] and con[0]["ngay"] == "2027-01-11"  # huỷ dòng huỷ thì dòng sửa có hiệu lực lại
    assert "không có sự kiện số 2" in chuoi({**s, "so_thu_tu": 2, "o": "huy"})[2][0]  # không tự huỷ mình
    sua = {**SUA, "ngay": "2027-02-01"}
    chup = {**s, "o": "ban_chup", "gia_tri": {}}
    assert "ban_chup chỉ sửa được cho lần nộp" in chuoi(sua, {**chup, "so_thu_tu": 2})[2][0]
    assert "ban_chup chỉ sửa được cho lần nộp" in chuoi({**s, "so_thu_tu": 1, "o": "ban_chup", "gia_tri": "x"})[2][0]


def test_cho_nguoi_kia_ghi_xong_roi_ghi_tiep(out: Path) -> None:
    import threading

    with VT._khoa(out):
        t = threading.Timer(0.3, lambda: None)
        kq: list = []
        ghi_ = threading.Thread(target=lambda: kq.append(VT.ghi(MA, out, NOP, NAY)))
        ghi_.start()
        t.start()
        t.join()
        assert kq == []  # đang có người ghi thì đợi, không báo hỏng ngay
    ghi_.join(timeout=20)
    assert kq == [[]]


def test_rut_khieu_nai_thi_loi_moi_nop_lai_con_hieu_luc(out: Path) -> None:
    kn = {"loai": "khieu_nai", "ngay": "2027-03-05", "ly_do_chu": "đọc nhầm bảng 2", **BC}
    chay(out, NOP, {**TU_CHOI, "ket_qua": "tu_choi_moi_nop_lai"}, kn, {**RUT, "ngay": "2027-03-10"})
    assert VT._da_dong(VT.doc_so(out, MA, NAY)[0]) == []
    assert khau(out)["khau"] != 1


def test_tap_chi_chinh_khong_can_dung_dau_va_du_phong_con_lai(out: Path) -> None:
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    m["gate_params"]["CONG_BO"]["tap_chi"].reverse()
    m["gate_params"].pop("G7")
    (out / "study_meta.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert khau(out)["tap_chi"] == "Global Heart"
    chay(out, NOP, TU_CHOI)
    viec = khau(out)["viec"]
    assert "dự phòng chưa dùng: Tạp chí dự phòng Hai, Tạp chí dự phòng Một" in viec
    for t, n in (("Một", "2027-03-05"), ("Hai", "2027-04-05")):
        chay(out, {**NOP, "tap_chi": f"Tạp chí dự phòng {t}", "ngay": n}, {**TU_CHOI, "ngay": n})
    assert "không còn dự phòng nào" in khau(out)["viec"]


@pytest.mark.parametrize("ly_do, ket_qua, nhac", [("thong_ke", "tu_choi", True), ("pham_vi", "tu_choi", False),
                                                  ("thong_ke", "dong_ho_so", True)])
def test_gui_nguyen_bai_sau_tu_choi_thi_luu_y(out: Path, monkeypatch: pytest.MonkeyPatch, ly_do: str, ket_qua: str,
                                             nhac: bool) -> None:
    chay(out, NOP, {**TU_CHOI, "ly_do": ly_do, "ket_qua": ket_qua}, {**HOC, "ngay": "2027-03-02"})
    sk, bai = VT.doc_so(out, MA, NAY)[0], out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    assert bool(VT._gui_nguyen_bai(sk, bai)) is nhac
    bai.write_text(MOI, encoding="utf-8", newline="\n")
    assert VT._gui_nguyen_bai(sk, bai) == "" and VT._gui_nguyen_bai([], bai) == ""


# ── từng khâu nói đúng nguyên câu: đảo một điều kiện là lệch câu ──
def test_cau_o_tung_trang_thai(out: Path) -> None:
    def o(nay: dt.date = NAY, **k: object) -> tuple:
        kq = VT.tinh(MA, out, nay, **k)  # type: ignore[arg-type]
        return kq["khau"], kq["ai"], kq["viec"], kq["chi_tiet"], (kq["lenh"] or [""] * 5)[4]

    chay(out, NOP)
    moc = ["mốc 90 ngày là mốc nhắc của hệ, không phải của tạp chí"]
    assert o(dt.date(2027, 4, 9)) == (
        5, VT.CHO, "tạp chí đang xét, đã 89 ngày; có thư thì báo quyết định", [], "")
    assert o(dt.date(2027, 4, 10)) == (
        5, VT.NGUOI, "đã 90 ngày chưa có trả lời, nên gửi thư hỏi tình trạng bài", moc, "")
    chay(out, {"loai": "tra_lai_ky_thuat", "ngay": "2027-01-11", "ly_do_chu": "thiếu tệp hình", **BC},
         {"loai": "nop_lai", "ngay": "2027-01-12", **BC},
         {"loai": "tra_lai_ky_thuat", "ngay": "2027-01-13", "ly_do_chu": "sai khuôn thư", **BC})
    assert o()[:3] == (4, VT.AGENT, "sửa hồ sơ theo yêu cầu kỹ thuật của tạp chí (sai khuôn thư), xong thì trình bác "
                       "sĩ gửi lại và báo ngày")
    chay(out, {"loai": "nop_lai", "ngay": "2027-01-14", **BC}, {**SUA, "so_nhan_xet": 1, "han_sua": "2027-06-01"})
    assert o()[2:4] == ("trả lời đủ 1 nhận xét (sửa lớn), còn 1 chỗ chưa đạt",
                        ["hạn 01/06/2027", f"chưa có PHAN_HOI_{MA}_V1.json, hoặc tệp chưa có nhận xét nào"])
    assert "đã quá hạn" in o(dt.date(2027, 6, 2))[3][0]
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    assert tra_loi(out, N1)["loi"] == []
    assert o(**MO) == (6, VT.NGUOI, "đã soạn đủ trả lời cho 1 nhận xét: bác sĩ đọc, nộp lại rồi báo ngày",
                       ["hạn 01/06/2027"], "nop_lai")
    assert o(da_khoa=lambda *_: (False, ""))[2].endswith("trước khi nộp lại: không đo được")
    chay(out, {"loai": "nop_lai", "ngay": "2027-04-01", **BC}, NHAN)
    assert o()[0] == 7 and "chỉ mục" in o()[3][1]


def test_thu_khong_ghi_han_thi_dan_hoi_lai(out: Path) -> None:
    chay(out, NOP, {k: v for k, v in SUA.items() if k != "han_sua"})
    assert khau(out)["chi_tiet"][0] == "thư không ghi hạn thì hỏi lại tạp chí" and khau(out)["han"] is None


def test_khai_khong_nham_quoc_te(out: Path) -> None:
    (out / "study_meta.json").write_text('{"title_vi":"x","gate_params":{"CONG_BO":{"muc_tieu":"KHONG"}}}',
                                        encoding="utf-8", newline="\n")
    khoa, mo = {"da_khoa": lambda *_: (True, "")}, {"da_khoa": lambda *_: (False, "G9")}
    assert (khau(out, **khoa)["ai"], khau(out, **khoa)["ten_khau"]) == (VT.XONG, "Chưa vào vòng")  # chưa có gói G9
    (out / f"G9_A10_AUTHOR_INTEGRITY_{MA}.md").write_text("x", encoding="utf-8", newline="\n")
    assert khau(out, **mo)["ai"] == VT.XONG
    kq = khau(out, **khoa)
    assert (kq["khau"], kq["ai"], kq["lenh"][4]) == (1, VT.NGUOI, "dung")


def test_ban_tieng_anh_chua_do_duoc_thi_noi_chua_do(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    bai = out / f"G7_A8_MANUSCRIPT_EN_{MA}.md"
    for tra, chu in ((None, "không đo được bản tiếng Anh"), ({"loi": [], "dat": False, "ly_do": ""}, "chưa đo được"),
                     ({"loi": [], "dat": False, "ly_do": "chưa đọc thể lệ"}, "chưa đọc thể lệ")):
        monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_, t=tra: t)
        kq = khau(out, **MO)
        assert (kq["khau"], kq["ai"], kq["chi_tiet"][0]) == (2, VT.NGUOI, chu)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"loi": ["dài quá"], "dat": False, "ly_do": ""})
    assert khau(out, **MO)["chi_tiet"] == ["dài quá"]
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"loi": [], "dat": True, "ly_do": ""})
    assert "người kiểm" in khau(out, **MO)["chi_tiet"][0]
    assert (khau(out, **MO)["khau"], khau(out, **MO)["chi_tiet"][1:]) == (
        4, ["agent không nộp thay, không tạo tài khoản, không trả phí", "chỉ nộp một nơi mỗi lần"])
    (out / f"REPORTING_CHECKLIST_{MA}.md").unlink()
    assert khau(out, **MO)["chi_tiet"][0] == f"thiếu REPORTING_CHECKLIST_{MA}.md"
    (out / f"REPORTING_CHECKLIST_{MA}.md").write_text("x", encoding="utf-8", newline="\n")
    (out / f"G9_COVER_LETTER_{MA}.md").write_text("[CẦN TÊN]", encoding="utf-8", newline="\n")
    assert khau(out, **MO)["chi_tiet"][0] == f"G9_COVER_LETTER_{MA}.md còn ô chờ điền"
    bai.unlink()
    kq = khau(out, **MO)
    assert (kq["ai"], kq["lenh"][0]) == (VT.CHO, "the_le_tap_chi_quoc_te.py")


def test_dinh_chinh_sau_bai_hoc_khong_mo_lai_vong(out: Path) -> None:
    chay(out, NOP, NHAN, DANG, {**HOC, "ngay": "2027-05-22"},
         {"loai": "dinh_chinh", "noi_dang": "10.5334/gh.9", "ly_do_chu": "sai số ở bảng 2", "ngay": "2027-05-23", **BC})
    assert khau(out)["khep_kin"] is True and khau(out)["da_qua"] == [1, 2, 3, 4, 5, 7, 8]
    assert khau(out)["chi_tiet"] == []


def test_lenh_mang_thu_muc_chi_khi_can(tmp_path: Path) -> None:
    trong, ngoai = VT.LT.BASE / "exports" / "X", tmp_path / "X"
    v, k = ["vong_tap_chi.py", "--study", "X"], ["chay_xuyen_suot.py", "xem", "--study", "X"]
    assert VT._voi_exports(v, trong) == (v, "") and VT._voi_exports(None, ngoai) == (None, "")
    assert VT._voi_exports(v, ngoai) == ([*v, "--exports", str(tmp_path)], "")
    assert VT._voi_exports(["lo_trinh_cong_bo.py", "--tap-chi"], ngoai) == (["lo_trinh_cong_bo.py", "--tap-chi"], "")
    assert VT._voi_exports(["the_le_tap_chi_quoc_te.py", "--tap-chi", "A"], ngoai)[1] == ""
    lenh, ly = VT._voi_exports(k, ngoai)
    assert lenh is None and "chỉ chạy với đề tài trong exports/" in ly and VT._voi_exports(k, trong) == (k, "")


def test_khau_da_qua_theo_su_kien(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    assert khau(out)["da_qua"] == []
    chay(out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-03-02"})
    assert khau(out)["da_qua"] == [1, 2, 3, 4]
    chay(out, {**SUA, "ngay": "2027-04-01"})
    assert khau(out)["da_qua"] == [1, 2, 3, 4, 5]
    chay(out, {"loai": "nop_lai", "ngay": "2027-04-02", **BC})
    assert khau(out)["da_qua"] == [1, 2, 3, 4, 6]


def test_so_dem_tap_chi_qua_nhieu_lan_nop(tmp_path: Path) -> None:
    ds = {"A1": [NOP, {**TU_CHOI, "ngay": "2027-01-20"}], "A2": [NOP, {**SUA, "ngay": "2027-02-09"}, {**NHAN}],
          "A3": [NOP, {**RUT, "ngay": "2027-03-01"}], "A4": [{**NOP, "ngay": "2027-05-22"}],
          "A5": [NOP, {**TU_CHOI, "ngay": "2027-01-21"}, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-01"}]}
    for ma, sk in ds.items():
        d = tmp_path / ma
        d.mkdir()
        meta(d)
        for x in sk:
            assert VT.ghi(ma, d, x, NAY) == []
    b = {x["ten"]: x for x in VT.bai_hoc(tmp_path, nay=NAY)["tap_chi"]}
    assert b["Global Heart"] == {"ten": "Global Heart", "nop": 5, "so_co_quyet_dinh": 3, "ngay_toi_quyet_dinh_dau": 11,
                                 "ket_qua": {"tu_choi": 2, "sua_lon": 1, "nhan": 1}, "ngay_chua_tra_loi": 50}
    assert (b["BMJ Open"]["ngay_chua_tra_loi"], b["BMJ Open"]["so_co_quyet_dinh"]) == (120, 0)
    tc = VT.bai_hoc(tmp_path, nay=NAY)["theo_cong"]
    assert [(x["cong"], x["nguon"], x["ngay"]) for x in tc] == [("G4", "A1, A5", "2027-01-21")]
    assert VT.bai_hoc(tmp_path, tru="A1", nay=NAY)["theo_cong"][0]["chu"] == (
        "không được nhận vì phân tích thống kê: «Global Heart» từ chối sau phản biện")


def test_ban_chi_ke_de_tai_that(tmp_path: Path) -> None:
    for ma, m in (("T1", {"topic": "x"}), ("T2", {"title": "x"}), ("T3", {}), ("T4", {"title_vi": "x",
                  "study_kind": "synthetic_test"}), (".AN", {"title_vi": "x"})):
        (tmp_path / ma).mkdir()
        (tmp_path / ma / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
    b = VT.ban(tmp_path, nay=NAY)
    assert {"T1", "T2"} <= {x["study"] for x in b["de_tai"]} and not {"T3", "T4"} & {x["study"] for x in b["de_tai"]}
    assert VT.ban(tmp_path, nay=NAY, chung=True)["de_tai"] == []
    ngay = VT.LT.ngay(VT.LT.doc_json(VT.LT.DANH_MUC)["ngay_tra"])
    for lech, moi in ((0, True), (90, True), (91, False), (-1, False)):
        d = VT.ban(tmp_path, nay=ngay + dt.timedelta(days=lech), chung=True)["danh_muc"]
        assert d["con_moi"] is moi
    assert sum(b["danh_muc"]["theo_hang"].values()) == b["danh_muc"]["so_the_le"]


@pytest.mark.parametrize("a, ma", [(["--study", ".."], 3), (["--study", "a/b"], 3), (["--study", "KHONG"], 3),
                                   ([], 3), (["--la"], 3), (["--help"], 0), (["--mau"], 0), (["--chung"], 0)])
def test_ma_thoat(out: Path, a: list, ma: int, capsys: pytest.CaptureFixture[str]) -> None:
    assert VT.main([*a, "--exports", str(out.parent)]) == ma


def test_ma_thoat_khi_ra_phan_hoi_va_so_hong(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ex = ["--exports", str(out.parent), "--study", MA]
    assert VT.main([*ex, "--ra-phan-hoi"]) == 2 and "không ở khâu" in capsys.readouterr().err
    chay(out, {**NOP, "ngay": "2026-01-10"}, {**SUA, "ngay": "2026-02-01", "so_nhan_xet": 1})
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    tra_loi(out, {**N1, "cau_moi": "This sentence is nowhere in the manuscript."})
    assert VT.main([*ex, "--ra-phan-hoi"]) == 1 and "1/1 nhận xét" in capsys.readouterr().out
    tra_loi(out, N1)
    assert VT.main([*ex, "--ra-phan-hoi", "--json"]) == 0 and json.loads(capsys.readouterr().out)["loi"] == []
    assert VT.main([*ex, "--json"]) == 0 and json.loads(capsys.readouterr().out)["khau"] == 6
    VT.tep_so(out, MA).write_text("{", encoding="utf-8", newline="\n")
    assert VT.main(ex) == 2
    VT.main(["--exports", str(out.parent), "--ban"])
    assert f"chưa đọc được sổ của {MA}" in capsys.readouterr().out


def test_bai_hoc_bo_so_thu_cua_may_va_so_sai_ten(tmp_path: Path) -> None:
    def dung(ma: str, **m: object) -> Path:
        d = tmp_path / ma
        d.mkdir()
        meta(d)
        for x in (NOP, TU_CHOI):
            assert VT.ghi(ma, d, x, NAY) == []
        if m:
            (d / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
        return d

    dung("THAT")
    dung("ZZCANARY-1")
    dung("MAU", title_vi="x", study_kind="synthetic_test")
    d = dung("LAC")
    VT.tep_so(d, "LAC").rename(d / "VONG_TAP_CHI_KHAC.json")
    assert [x["nguon"] for x in VT.bai_hoc(tmp_path, nay=NAY)["theo_cong"]] == ["THAT"]


def test_dung_ba_thi_khong_noi_con_nua(out: Path) -> None:
    chay(out, NOP, {**TU_CHOI, "ly_do": "pham_vi"})
    for i in (2, 3):
        chay(out, {**NOP, "tap_chi": f"Journal {'ABCD'[i]}xyz", "ngay": f"2027-0{i + 1}-05"},
             {**TU_CHOI, "ly_do": "pham_vi", "ngay": f"2027-0{i + 1}-06"})
    chu = VT.nhac_bai_hoc(out.parent, "SAU", ["G1"], nay=NAY)
    assert "3 lần không được nhận" in chu[0] and "…" not in chu[0]
    for i in range(2):
        chay(out, {**HOC, "cong": "G1", "noi_dung": f"bài học {'xy'[i]} riêng"})
    assert len(VT.nhac_bai_hoc(out.parent, "SAU", ["G1"], nay=NAY)) == 3  # đúng ba thì không thêm dòng «còn N»
    chay(out, {**NOP, "tap_chi": "Journal Dxyz", "ngay": "2027-05-22"},
         {**TU_CHOI, "ly_do": "pham_vi", "ngay": "2027-05-23"})
    assert VT.nhac_bai_hoc(out.parent, "SAU", ["G1"], nay=NAY)[-1].endswith("; …")


def test_the_le_qua_han_thi_khong_tinh_la_con_moi(tmp_path: Path) -> None:
    ds = [VT.LT.ngay(x.get("ngay_doc")) for x in VT.LT.doc_json(VT.LT.THE_LE)["tap_chi"]
          if x.get("trang_thai") in ("DA_DOC", "DOC_MOT_PHAN")]
    dem = lambda n: VT.ban(tmp_path, nay=n, chung=True)["danh_muc"]["the_le_con_moi"]  # noqa: E731
    assert dem(max(ds)) == len(ds) and dem(max(ds) + dt.timedelta(days=91)) == 0
    assert dem(min(ds) - dt.timedelta(days=1)) == 0


def test_lenh_dien_san_dieu_may_biet_va_chua_o_cho_dieu_nguoi_biet(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for loai, (o, _) in VT.SU_KIEN.items():
        lenh = VT.lenh_ghi("X", loai)
        assert all(isinstance(x, str) and x for x in lenh)
        if loai != "chon_dich":
            assert all(lenh[lenh.index(VT._co(k)) + 1].startswith("<") for k in (*o, "ngay", "nguoi")), loai
    assert "Global Heart" in VT.lenh_ghi("X", "nop", tap_chi="Global Heart")
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": ""})
    lenh = khau(out, **MO)["lenh"]
    assert lenh[lenh.index("--tap-chi") + 1] == "Global Heart" and lenh[lenh.index("--nguoi") + 1].startswith("<")


# ── lượt thẩm định lại 30/12/2026: hai người mới, mỗi phép thử là một điều họ tái hiện được ──
def _chay_dong(out: Path, lenh: list, thay: dict) -> int:
    """Chạy đúng lệnh máy in ra, chỉ thay các ô <…>."""
    import shlex

    dong = VT._dong(lenh).split("&&", 1)[1]
    o = [next((v for k, v in thay.items() if x.startswith("<") and k in x), x) for x in shlex.split(dong)[2:]]
    return VT.main(o)


def test_moi_loi_cua_thu_quyet_dinh_chay_duoc_nguyen_van(tmp_path: Path) -> None:
    nay = VT.hom_nay()
    thay = {"YYYY": nay.isoformat(), "tên người": "BS B", "mã bài": "GH-1", "số nhận xét": "3",
            "lý do bằng lời": "ngắn",
            "sua_lon": "sua_nho", "tu_choi_ngay": "tu_choi", "pham_vi": "thong_ke"}
    for i, (ten, sau) in enumerate((("nhận đăng", "nhan"), ("yêu cầu sửa", "sua"), ("từ chối", "het"))):
        d = tmp_path / f"T{i}"
        d.mkdir()
        meta(d)
        assert VT.ghi(f"T{i}", d, {**NOP, "ngay": nay.isoformat()}, nay) == []
        kq = VT.tinh(f"T{i}", d)
        lenh = next(b for a, b in kq["lenh_theo"] if a.startswith(ten))
        assert lenh[lenh.index("--tap-chi") + 1] == "Global Heart"  # chốt chống lẫn thư chỉ chạy khi có tên
        assert _chay_dong(d, lenh, thay) == 0
        assert VT.doc_so(d, f"T{i}")[1] == sau
        assert f"nếu {ten}" in VT.in_vong(kq, VT._dong)


def test_lenh_sua_so_co_gia_tri_va_quen_gia_tri_thi_khong_ghi(out: Path) -> None:
    chay(out, NOP, {**SUA, "ngay": "2027-01-20"})
    s = {"loai": "sua_so", "ngay": "2027-06-01", "nguoi": "BS B", "ly_do_chu": "nhầm", "so_thu_tu": 2,
         "o": "han_sua"}
    assert "thiếu gia_tri" in VT.ghi(MA, out, s, NAY)[0]
    assert VT.doc_so(out, MA, NAY)[0][1]["han_sua"] == "2027-06-30"
    assert "--gia-tri" in VT.lenh_ghi(MA, "sua_so") and "--gia-tri" in VT.MAU["vi_du"]["sua_so"]


def test_doi_dich_qua_lai_trong_mot_ngay(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    for t in ("Tạp chí dự phòng Một", "Tạp chí dự phòng Hai", "Tạp chí dự phòng Một"):
        assert VT.dat_dich(MA, out, t, "BS B", NAY) == []
        g = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))["gate_params"]
        assert g["G7"]["target_journal"] == t


def test_ho_so_khong_ghi_duoc_thi_so_cung_khong_ghi(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    goc, that = (out / "study_meta.json").read_bytes(), VT.os.replace

    def hong(a: object, b: object) -> None:
        if str(b).endswith("study_meta.json"):
            raise OSError("đĩa đầy")
        that(a, b)

    monkeypatch.setattr(VT.os, "replace", hong)
    assert "Sổ giữ nguyên" in VT.dat_dich(MA, out, "Tạp chí dự phòng Hai", "BS B", NAY)[0]
    assert (out / "study_meta.json").read_bytes() == goc and not VT.tep_so(out, MA).exists()
    assert not list(out.glob(".*.tam"))
    monkeypatch.setattr(VT.os, "replace", that)
    assert VT.dat_dich(MA, out, "Tạp chí dự phòng Hai", "BS B", NAY) == []  # chạy lại đúng lệnh là xong


def test_nop_khong_co_tep_bai_van_de_lai_dau(out: Path) -> None:
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").unlink()
    chay(out, NOP)
    VT.tep_so(out, MA).unlink()
    assert VT.doc_so(out, MA, NAY)[1] == "hong" and "mất sổ" in VT.ghi(MA, out, {**NOP, "tap_chi": "BMJ Open"}, NAY)[0]


def test_khoi_phuc_nham_ban_so_cu_thi_noi_la_ban_cu_roi_lap_lai_duoc(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    cu = VT.tep_so(out, MA).read_bytes()
    chay(out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"})
    VT.tep_so(out, MA).write_bytes(cu)
    VT._tep_sao(out, MA).unlink()
    assert "bản cũ" in VT.doc_so(out, MA, NAY)[2][0] and khau(out)["ten_khau"] == "Sổ hỏng"
    lan3 = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01", "bang_chung": "mã BO-1"}
    assert VT.ghi(MA, out, lan3, NAY) and VT.ghi(MA, out, lan3, NAY, lap_lai=True) == []
    chay(out, {**TU_CHOI, "ngay": "2027-05-01"})  # sau đó ghi tiếp bình thường
    assert VT.doc_so(out, MA, NAY)[1] == "het"
    assert "chỉ dùng khi sổ mất" in VT.ghi(MA, out, RUT, NAY, lap_lai=True)[0]


@pytest.mark.parametrize("noi", [None, "{hỏng"])
def test_lap_lai_so_khi_mat_hoac_hong(out: Path, noi: str | None) -> None:
    chay(out, NOP, TU_CHOI, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"})
    p = VT.tep_so(out, MA)
    p.unlink() if noi is None else p.write_text(noi, encoding="utf-8", newline="\n")
    VT._tep_sao(out, MA).unlink()
    assert ghi_lai(out, NOP) == []
    chay(out, TU_CHOI)
    assert VT.doc_so(out, MA, NAY)[1] == "het"
    assert bool(list(out.glob("*.hong-*"))) is (noi is not None)  # bản hỏng cất lại, không xoá


def test_mat_so_thi_chuoi_cong_cung_noi(out: Path) -> None:
    import chay_xuyen_suot as CX

    chay(out, NOP)
    VT.tep_so(out, MA).unlink()
    b = CX.nhac_cong_bo(CX.NguCanh(MA, exports=out.parent), CX.Buoc("G7.x", "G7", CX.NGUOI, "x"))
    assert any("mất sổ" in x for x in b.nhac)


def test_ban_so_thu_hai_cua_onedrive_thi_nhac(out: Path) -> None:
    chay(out, NOP)
    (out / f"VONG_TAP_CHI_{MA}-MacBook.json").write_text("{}", encoding="utf-8", newline="\n")
    assert "bản sổ thứ hai" in khau(out)["chi_tiet"][0]


def test_dich_ngoai_danh_sach_hoac_chua_khai_thi_khong_nop(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": ""})

    def sua(lam: object) -> dict:
        meta(out)
        m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
        lam(m["gate_params"])  # type: ignore[operator]
        (out / "study_meta.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8", newline="\n")
        return khau(out, **MO)

    assert sua(lambda g: None)["khau"] == 4
    kq = sua(lambda g: g["G7"].update(target_journal="International Journal of Advanced Medical Miracles"))
    assert kq["khau"] == 1 and "không có trong danh sách" in kq["chi_tiet"][0]
    for trong in ("", "q9", None):
        kq = sua(lambda g, v=trong: g["CONG_BO"].update(muc_tieu=v))
        assert (kq["khau"], kq["ai"]) == (1, VT.NGUOI) and "chưa khai đích" in kq["viec"]
    kq = sua(lambda g: (g["CONG_BO"]["tap_chi"][1].update(ten="Int J Gen Med")))
    assert kq["khau"] == 1 and "Scopus ngừng" in kq["chi_tiet"][0]
    kq = sua(lambda g: g["CONG_BO"]["tap_chi"][0].update(he_xep_hang="JCR"))
    assert kq["khau"] == 4 and "hạng chưa kiểm được" in kq["chi_tiet"][0]
    monkeypatch.setattr(VT.LT, "DANH_MUC", out / "khong_co.json")
    assert any("không đọc được danh mục" in x for x in sua(lambda g: None)["chi_tiet"])


def test_da_rut_ma_khong_go_thi_van_di_tiep_duoc(out: Path) -> None:
    chay(out, NOP, RUT, DANG)
    moi = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-05-30"}
    assert "toà soạn mới đã biết" in VT.ghi(MA, out, moi, NAY)[0]
    chay(out, {**moi, "ly_do_chu": "BMJ Open đã biết và đồng ý, thư ngày 29/05"})
    kq = khau(out)
    assert kq["khau"] == 5 and "«Global Heart» vẫn đăng bài đã rút" in kq["chi_tiet"][0]
    chay(out, {"loai": "noi_cu_xong", "tap_chi": "Global Heart", "ly_do_chu": "đã gỡ bài", "ngay": "2027-05-31", **BC})
    assert not any("vẫn đăng" in x for x in khau(out)["chi_tiet"])


def test_noi_cu_dang_sau_khi_da_nop_noi_moi(out: Path) -> None:
    x = {"loai": "noi_cu_dang", "tap_chi": "Global Heart", "noi_dang": "10.5334/gh.9", "ngay": "2027-03-01", **BC}
    chay(out, NOP, RUT, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-10"})
    assert "chưa từng rút" in VT.ghi(MA, out, {**x, "tap_chi": "BMJ Open"}, NAY)[0]
    chay(out, x)
    assert "báo ngay cho toà soạn đang giữ bài" in VT._doc_ca(out, MA)["su_kien"][-1]["ghi_chu_may"]
    assert khau(out)["tap_chi"] == "BMJ Open" and "«Global Heart» vẫn đăng" in khau(out)["chi_tiet"][0]
    assert "«Global Heart» đăng bài dù đã rút" in khau(out)["lich_su"][-1]["chu"]


def test_tap_chi_doi_ten(out: Path) -> None:
    chay(out, NOP)
    thu = {**TU_CHOI, "tap_chi": "Global Heart and Vessels"}
    assert "doi_ten trước" in VT.ghi(MA, out, thu, NAY)[0]
    chay(out, {"loai": "doi_ten", "tap_chi": "Global Heart and Vessels", "ngay": "2027-02-01", **BC}, thu)
    assert VT.doc_so(out, MA, NAY)[1] == "het"
    assert "tạp chí khác trong danh mục" in VT.ghi(
        "K", _de_tai_moi(out.parent, "K", NOP), {"loai": "doi_ten", "tap_chi": "BMJ Open", "ngay": "2027-02-01", **BC},
        NAY)[0]
    # nơi nộp sau không thừa hưởng tên mới của nơi trước
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")  # đề tài K đang giữ bài cũ
    chay(out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-03-10"})
    assert "không ghi lẫn" in VT.ghi(MA, out, {**thu, "ngay": "2027-04-01"}, NAY)[0]


def test_loi_sau_khi_dang_thi_bao_ngay(out: Path) -> None:
    chay(out, NOP, NHAN, DANG, {**HOC, "ngay": "2027-05-21"},
         {"loai": "phat_hien_loi", "ly_do_chu": "bảng 2 sai mẫu số", "ngay": "2027-05-22", "nguoi": "BS B"})
    kq = khau(out)
    assert (kq["khau"], kq["ai"], kq["khep_kin"]) == (7, VT.NGUOI, False) and "bảng 2 sai mẫu số" in kq["viec"]
    assert [x[0] for x in kq["lenh_theo"]] == ["đính chính", "rút bài"]
    assert "đừng đợi mọi tác giả đồng ý" in VT._doc_ca(out, MA)["su_kien"][-1]["ghi_chu_may"]
    chay(out, {"loai": "dinh_chinh", "noi_dang": "10.5334/gh.9", "ly_do_chu": "đính chính bảng 2", "ngay": "2027-05-25",
               "nguoi": "BS B"})
    assert khau(out)["khep_kin"] is True


def test_rut_bai_da_dang_roi_dang_lai_ban_sua_o_chinh_noi_do(out: Path) -> None:
    chay(out, NOP, NHAN, DANG, {**RUT, "ngay": "2027-05-22"})
    assert VT.dat_dich(MA, out, "Global Heart", "BS B", NAY) == []
    assert khau(out)["khau"] != 1


@pytest.mark.parametrize("noi, loi", [("10.1101/2027.01.02.27000001", True),
                                      ("https://www.medrxiv.org/content/1", True),
                                      ("10.21203/rs.3.rs-1/v1", True), ("10.1101/gr.123456.121", False),
                                      ("10.5334/gh.1", False)])
def test_tien_an_pham_khong_phai_bai_da_dang(noi: str, loi: bool) -> None:
    assert ("tiền ấn phẩm" in _loi({"loai": "dang", "noi_dang": noi}, "nhan")) is loi


@pytest.mark.parametrize("truoc, x, co", [
    ([NOP, {**TU_CHOI, "ket_qua": "tu_choi_ngay"}], {}, "trước phản biện"),
    ([NOP, {**TU_CHOI, "ly_do": "chua_du_moi"}], {}, "độ mới"),
    ([NOP, TU_CHOI], {"ngay": "2027-04-01"}, "quá 30 ngày"),
    ([NOP, TU_CHOI, {"loai": "khieu_nai", "ngay": "2027-03-05", "ly_do_chu": "sai bảng", **BC},
      {**TU_CHOI, "ngay": "2027-03-20"}], {"ngay": "2027-03-25"}, "một lần"),
    ([NOP, TU_CHOI], {"ngay": "2027-03-31"}, "")])
def test_khieu_nai_thi_nhac_dieu_de_bi_tra_ve(out: Path, truoc: list, x: dict, co: str) -> None:
    chay(out, *truoc, {"loai": "khieu_nai", "ngay": "2027-03-10", "ly_do_chu": "đọc nhầm bảng 2", **BC, **x})
    chu = VT._doc_ca(out, MA)["su_kien"][-1].get("ghi_chu_may", "")
    assert (co in chu) if co else chu == ""


def test_rut_bang_mieng_thi_dan_gui_thu(out: Path) -> None:
    """Chấm 30/12/2026: rút qua điện thoại chỉ bị nhắc, rồi máy cho nộp nơi khác khi nơi cũ vẫn giữ bài."""
    chay(out, NOP)
    for bc in ("đã báo miệng, chị B nghe máy", "gọi điện thoại cho toà soạn", "nhắn tin Zalo cho biên tập",
               "gọi rồi, chưa gửi thư", "mới báo qua hệ thống chat, chưa có email rút"):
        assert "bằng thư" in " ".join(VT.ghi(MA, out, {**RUT, "bang_chung": bc}, NAY)), bc
    assert VT.ghi(MA, out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-02"}, NAY)
    assert VT.doc_so(out, MA, NAY)[1] == "cho"
    chay(out, {**RUT, "bang_chung": "thư rút gửi 01/02, sau đó gọi điện thoại xác nhận"})


@pytest.mark.parametrize("tra, dong_y, nhac", [
    ("We changed the primary outcome as requested.", True, True), ("We kept the primary outcome.", True, False),
    ("Chúng tôi đã đổi kết cục chính theo yêu cầu.", True, True),
    ("We have not changed the primary outcome.", False, False), ("We amended the primary outcome.", True, True),
    ("We swapped our primary end point for mortality.", True, True),
    ("Mortality is now the primary endpoint.", True, True),
    ("The primary outcome has been replaced by mortality.", True, True),
    ("The primary outcome was revised to 30-day mortality.", True, True),
    ("Kết cục chính đã được đổi thành tử vong.", True, True),
    ("Chúng tôi chuyển kết cục chính sang tử vong.", True, True),
    ("Chúng tôi đã sửa kết cục chính.", True, True), ("Tử vong nay là kết cục chính.", True, True),
    ("We did not change the primary outcome.", True, False), ("Chúng tôi không đổi kết cục chính.", True, False),
    ("The primary endpoint was the change in LDL-C.", True, False),
    ("The primary outcome is unchanged; we updated Table 2.", True, False),
    ("We revised the text and clarified how the primary outcome was measured.", True, False),
    ("Kết cục chính là mức thay đổi huyết áp.", True, False),
    ("We changed the title. The primary outcome is described in Methods.", True, False),
    ("Readmission has become the primary outcome.", True, True),
    ("We made readmission the primary outcome.", True, True),
    ("Chúng tôi chọn tử vong làm kết cục chính.", True, True),
    ("Chúng tôi chuyển kết cục phụ thành kết cục chính.", True, True),
    ("We changed the primary outcome to mortality because the original was not feasible.", True, True),
    ("Kết cục chính đã đổi vì kết cục cũ không đo được.", True, True),
    ("We swapped the primary and secondary outcomes.", True, True),
    ("We promoted the secondary outcome to primary outcome.", True, True),
    ("We updated the primary outcome to 90-day mortality.", True, True),
    ("The primary outcome measure was changed to MACE.", True, True),
    ("We now report readmission as the primary outcome.", True, True),
    ("We revised the primary outcome paragraph.", True, False),
    ("The primary outcome was modified Rankin Scale at 90 days.", True, False),
    ("The primary outcome is now described in more detail.", True, False),
    ("We have never modified the primary endpoint.", True, False), ("Chúng tôi giữ nguyên kết cục chính.", True, False),
    ("The primary outcome was mortality at 30 days.", True, False)])
def test_dong_y_doi_ket_cuc_chinh_thi_canh_bao(out: Path, tra: str, dong_y: bool, nhac: bool) -> None:
    import unicodedata

    for dang in ("NFC", "NFD"):
        x = {"tra_loi": unicodedata.normalize(dang, tra), "dong_y": dong_y, "can_cu": "Kết cục chính đã định trước"}
        assert ("đổi kết cục chính" in _mot_nx(out, **x)[1]) is nhac, dang


def test_tu_choi_y_phan_bien_bang_can_cu_loi_van(out: Path) -> None:
    loi, nhac = _mot_nx(out, dong_y=False, can_cu="Phản biện hai đề nghị giữ nguyên", tra_loi="We keep it.")
    assert loi == "" and ("người đọc tự xét" in nhac)
    assert "phải có căn cứ" in _mot_nx(out, dong_y=False, can_cu="[bắt buộc khi không đồng ý]")[0]


def test_tep_quan_ly_khong_phai_tep_da_sua(out: Path) -> None:
    assert "tệp quản lý của hệ" in _mot_nx(out, cau_moi="", tep_sua="study_meta.json")[0]


def test_tep_phan_hoi_co_bom_doc_duoc_va_sai_khuon_thi_noi_sai_khuon(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8", newline="\n")
    p, sk = VT.tep_phan_hoi(out, MA, 1), VT.doc_so(out, MA, NAY)[0]
    p.write_text(json.dumps({"nhan_xet": [N1]}), encoding="utf-8-sig", newline="\n")
    assert VT.kiem_phan_hoi(out, MA, sk)["loi"] == []
    p.write_text('{"nhan_xet": [,]}', encoding="utf-8", newline="\n")
    assert "sai khuôn JSON" in VT.kiem_phan_hoi(out, MA, sk)["loi"][0]


def test_lich_su_ke_ai_sua_ai_huy(out: Path) -> None:
    chay(out, NOP, {"loai": "sua_so", "so_thu_tu": 1, "o": "ngay", "gia_tri": "2027-01-11", "ly_do_chu": "gõ nhầm",
                    "ngay": "2027-01-12", "nguoi": "BS C"})
    assert "đã sửa ngay, BS C ngày 2027-01-12" in khau(out)["lich_su"][0]["chu"]
    chay(out, {"loai": "sua_so", "so_thu_tu": 1, "o": "huy", "ly_do_chu": "chưa gửi thật", "ngay": "2027-01-13",
               "nguoi": "BS C"})
    chu = khau(out)["lich_su"][0]["chu"]
    assert chu.startswith("ĐÃ HUỶ: nộp «Global Heart»") and "BS C huỷ" in chu and "chưa gửi thật" in chu
    assert khau(out)["so_lan_nop"] == 0


@pytest.mark.parametrize("ten", ["robot", "Trợ lý AI", "Tro ly AI", "Kimi", "Subagent", "sub-agent 2", "Chatbot"])
def test_ten_may_khac_cung_khong_dung_ten_duoc(ten: str) -> None:
    assert not VT.la_nguoi(ten)


def test_thu_muc_la_lien_ket_thi_khong_ghi_ra_ngoai(out: Path, tmp_path: Path) -> None:
    ngoai = tmp_path / "ngoai"
    ngoai.mkdir()
    lk = out.parent / "LK"
    try:
        lk.symlink_to(ngoai, target_is_directory=True)
        (out / "BAI_DA_NOP").symlink_to(ngoai, target_is_directory=True)
    except OSError:
        pytest.skip("máy này không cho tạo liên kết")
    assert "liên kết" in VT.ghi("LK", lk, NOP, NAY)[0] and "liên kết" in VT.ghi(MA, out, NOP, NAY)[0]
    assert not list(ngoai.iterdir())


def test_mot_lenh_mot_viec(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ex = ["--exports", str(out.parent), "--study", MA]
    for them in (["--ban"], ["--mau"], ["--dat-dich", "BMJ Open"], ["--ra-phan-hoi"]):
        assert VT.main([*ex, "--ghi", "nop", "--tap-chi", "A B", *them]) == 3
        assert "chưa làm việc nào" in capsys.readouterr().err
    assert not VT.tep_so(out, MA).exists()
    assert VT.main([*ex, "--ghi", "la"]) == 3 and "sai cách gõ lệnh" in capsys.readouterr().err


def test_ghi_chon_dich_cung_doi_ho_so_va_json_sach(out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ex = ["--exports", str(out.parent), "--study", MA, "--nguoi", "BS B"]
    assert VT.main([*ex, "--ghi", "chon_dich", "--tap-chi", "Tạp chí dự phòng Hai"]) == 0
    g = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))["gate_params"]
    assert g["G9"]["target_journal"] == "Tạp chí dự phòng Hai"
    capsys.readouterr()
    assert VT.main([*ex, "--dat-dich", "Tạp chí dự phòng Một", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["study"] == MA


def test_ghi_nop_khi_cong_chua_khoa_thi_noi(out: Path, capsys: pytest.CaptureFixture[str],
                                           monkeypatch: pytest.MonkeyPatch) -> None:
    x = ["--exports", str(out.parent), "--study", MA, "--ghi", "nop", "--tap-chi", "Global Heart",
         "--bang-chung", "GH-1",
         "--nguoi", "BS B", "--ngay", VT.hom_nay().isoformat()]
    monkeypatch.setattr(VT, "_da_khoa_het", lambda *_: (False, "G9, G10"))
    assert VT.main(x) == 0 and "cổng chưa khoá hết (G9, G10)" in capsys.readouterr().err


def test_tep_tam_cua_lan_bi_ngat_duoc_don(out: Path) -> None:
    (out / f".VONG_TAP_CHI_{MA}.json.99999.tam").write_text("x", encoding="utf-8", newline="\n")
    chay(out, NOP)
    assert not list(out.glob(".*.tam")) and len(list((out / "BAI_DA_NOP").iterdir())) == 1


def test_xac_nhan_chi_co_gia_tri_voi_dung_noi_dung_da_xem(out: Path) -> None:
    chay(out, NOP, SUA)
    _doi_so(out, lambda d: d["su_kien"][0].update(bang_chung="thư A"))
    chay(out, {"loai": "sua_so", "so_thu_tu": 1, "o": "xac_nhan", "ly_do_chu": "đã đối chiếu", "ngay": "2027-03-02",
               "nguoi": "BS B"})
    assert not any("ngoài công cụ" in x for x in khau(out)["chi_tiet"])
    _doi_so(out, lambda d: d["su_kien"][0].update(bang_chung="thư B"))
    assert any("dòng #1" in x for x in khau(out)["chi_tiet"])


def test_sai_duong_tep_da_nop_thi_khong_lang_le_dung_tep_khac(out: Path) -> None:
    assert VT.ghi(MA, out, NOP, NAY, tep_da_nop=out / "khong_co.docx") == ["không có tệp khong_co.docx"]
    assert not VT.tep_so(out, MA).exists()
    chay(out, NOP)
    assert "chỉ dùng khi ghi nop" in VT.ghi(MA, out, TU_CHOI, NAY, tep_da_nop=out / "x")[0]


def test_ly_do_khac_va_tu_choi_hai_lan() -> None:
    x = {"loai": "quyet_dinh", "ket_qua": "tu_choi", "ly_do": "khac"}
    assert "ly_do khac thì phải ghi" in _loi(x) and _loi({**x, "ly_do_chu": "đổi chính sách"}) == ""
    assert "phải ghi ly_do" in _loi({**x, "ly_do": ""})
    assert "đã kết thúc rồi" in _loi({**x, "ly_do": "thong_ke"}, "het")
    assert _loi({"loai": "quyet_dinh", "ket_qua": "nhan"}, "het") == ""


def test_bai_hoc_moi_nhat_truoc_va_chi_bo_dung_de_tai_minh(tmp_path: Path) -> None:
    for ma, ngay in (("A1", "2027-04-01"), ("A10", "2027-05-01"), ("B", "2027-03-05")):
        d = tmp_path / ma
        d.mkdir()
        meta(d)
        for x in (NOP, TU_CHOI, {**HOC, "ngay": ngay, "noi_dung": f"bài học   của {ma}"}):
            assert VT.ghi(ma, d, x, NAY) == []
    chu = [x["chu"] for x in VT.bai_hoc(tmp_path, nay=NAY)["theo_cong"]][:3]
    assert chu == ["bài học của A10", "bài học của A1", "bài học của B"]  # chữ gọn một dòng
    assert "A10" in VT.nhac_bai_hoc(tmp_path, "A1", ["G4"], nay=NAY)[0]


def test_so_the_le_doc_duoc_khong_tinh_ban_chua_doc() -> None:
    ds = VT.LT.doc_json(VT.LT.THE_LE)["tap_chi"]
    chua = sum(x["trang_thai"] == "CHUA_DOC_DUOC" for x in ds)
    d = VT.ban(Path("khong-co"), nay=NAY, chung=True)["danh_muc"]
    assert chua and d["the_le_doc_duoc"] == len(ds) - chua


def test_chu_trong_word_giai_ky_tu_dac_biet() -> None:
    import io
    import zipfile

    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", "<w:p><w:r><w:t>p &lt; 0,05 &amp; OR</w:t></w:r></w:p>")
    assert VT._chu_docx(b.getvalue()).strip() == "p < 0,05 & OR" and VT._chu_docx(b"khong phai zip") == ""


# ── lượt kiểm cuối 30/12/2026 ──
def mat_ca_hai(out: Path) -> None:
    """Mất cả sổ lẫn bản sao của máy: chỉ còn dấu trong BAI_DA_NOP."""
    VT.tep_so(out, MA).unlink()
    VT._tep_sao(out, MA).unlink()


def ghi_lai(out: Path, x: dict) -> list:
    """Người làm đúng lời nhắc: còn dấu của nhiều nơi thì nói rõ đây là ghi lại lần nộp nào."""
    loi = VT.ghi(MA, out, x, NAY, lap_lai=True)
    assert "thì thêm --dau" in loi[0] and "nơi khác" in loi[0]
    dau = loi[0].split("--dau ")[1].split(";")[0]
    return VT.ghi(MA, out, {**x, "dau": dau}, NAY, lap_lai=True)


def _de_tai_moi(exports: Path, ma: str, *sk: dict) -> Path:
    d = exports / ma
    d.mkdir()
    meta(d)
    (d / f"G7_A8_MANUSCRIPT_EN_{ma}.md").write_text(CU, encoding="utf-8", newline="\n")
    for x in sk:
        assert VT.ghi(ma, d, x, NAY) == []
    return d


def test_lap_lai_khi_tung_huy_mot_lan_nop_thi_xet_dau_la_di_tiep_duoc(out: Path) -> None:
    b = {**NOP, "tap_chi": "BMJ Open"}
    chay(out, b, {"loai": "sua_so", "so_thu_tu": 1, "o": "huy", "ly_do_chu": "ghi nhầm", "ngay": "2027-01-10",
                  "nguoi": "BS B"}, NOP)
    mat_ca_hai(out)
    assert ghi_lai(out, NOP) == []
    chay(out, TU_CHOI)
    c = {**NOP, "tap_chi": "PLOS ONE", "ngay": "2027-04-01"}
    loi = VT.ghi(MA, out, c, NAY)[0]
    dau = VT._dau_con_lai(VT._doc_ca(out, MA))
    assert len(dau) == 1 and dau[0] in loi and "xet_dau" in loi and "bmj-open" in dau[0]
    xet = {"loai": "xet_dau", "dau": dau[0], "ly_do_chu": "lần ghi nhầm, đã huỷ, bài chưa gửi tới đó",
           "ngay": "2027-01-05", "nguoi": "BS B"}  # ngày cũ cũng được: đây là việc của sổ
    assert "không có dấu nào" in VT.ghi(MA, out, {**xet, "dau": "la.md"}, NAY)[0]
    chay(out, xet, c)
    assert not any("lập lại" in x for x in khau(out)["chi_tiet"])
    assert any("chưa gửi tới đó" in x["chu"] for x in khau(out)["lich_su"])
    # huỷ dòng xét thì dấu lại chờ xét
    so = next(x["so"] for x in khau(out)["lich_su"] if "xét dấu" in x["chu"])
    chay(out, {"loai": "sua_so", "so_thu_tu": so, "o": "huy", "ly_do_chu": "xét nhầm", "ngay": "2027-04-02",
               "nguoi": "BS B"})
    assert VT._dau_con_lai(VT._doc_ca(out, MA)) == dau


@pytest.mark.parametrize("hong", ["mat", "cu", "xoa_dong", "rac"])
@pytest.mark.parametrize("cuoi", [{"loai": "khieu_nai", "ly_do_chu": "thư phản biện sai số liệu", "ngay": "2027-03-10",
                                  **BC}, {**SUA, "ngay": "2027-03-10"}])
def test_mat_mot_dong_thu_cung_lay_lai_duoc_dung_tung_dong(out: Path, cuoi: dict, hong: str) -> None:
    """Thư của tạp chí không để lại bản chụp: hỏng sổ kiểu nào cũng phải lộ, chặn nộp nơi khác, và lấy lại được đủ."""
    chay(out, NOP, TU_CHOI)
    p = VT.tep_so(out, MA)
    cu = p.read_bytes()
    chay(out, cuoi)
    dung, tt = p.read_bytes(), VT.doc_so(out, MA, NAY)[1]
    if hong == "mat":
        p.unlink()
    elif hong == "xoa_dong":
        _doi_so(out, lambda d: d["su_kien"].pop())
    else:
        p.write_bytes(cu if hong == "cu" else b"{h")
    k = khau(out)
    assert k["ten_khau"] == "Sổ hỏng" and "bản sao đủ 3 dòng" in k["chi_tiet"][1] and "--khoi-phuc-so" in k["lenh"]
    for b in ({**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"}, {**TU_CHOI, "ngay": "2027-04-01"}):
        for lap in (False, True):
            assert "--khoi-phuc-so" in " ".join(VT.ghi(MA, out, b, NAY, lap_lai=lap))
    assert "--khoi-phuc-so" in " ".join(VT.dat_dich(MA, out, "BMJ Open", "BS B", NAY, lap_lai=True))
    assert VT.main(["--exports", str(out.parent), "--study", MA, "--khoi-phuc-so"]) in (0, 2)  # đồng hồ thật còn 2026
    assert p.read_bytes() == dung and VT.doc_so(out, MA, NAY)[1] == tt
    assert len(list(out.glob("*.cu-*"))) == (hong != "mat")
    assert "không có gì để khôi phục" in VT.khoi_phuc(MA, out)[0][0]


def test_sua_tay_giu_so_dong_thi_chan_nop_va_lay_lai_duoc(out: Path) -> None:
    chay(out, NOP, TU_CHOI, {"loai": "khieu_nai", "ly_do_chu": "phản biện sai số liệu", "ngay": "2027-03-10", **BC})
    dung = VT.tep_so(out, MA).read_bytes()
    _doi_so(out, lambda d: d["su_kien"][2].update(loai="bai_hoc", cong="G1", noi_dung="đo sớm hơn"))
    b = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"}
    assert "dòng #3" in VT.ghi(MA, out, b, NAY)[0]
    bh = {"loai": "bai_hoc", "cong": "G1", "noi_dung": "đo sớm hơn", "ngay": "2027-04-01", "nguoi": "BS B"}
    assert "--khoi-phuc-so" in VT.ghi(MA, out, bh, NAY)[1]
    # sổ sửa tay không được đè mất bản sao còn đúng
    assert VT._tep_sao(out, MA).read_bytes() == dung and "dòng #3" in VT.ghi(MA, out, b, NAY)[0]
    VT.tep_so(out, MA).write_bytes(dung)
    VT._tep_sao(out, MA).write_bytes(dung)
    _doi_so(out, lambda d: d["su_kien"][2].update(loai="bai_hoc", cong="G1", noi_dung="đo sớm hơn"))
    assert VT.khoi_phuc(MA, out)[0] == [] and VT.tep_so(out, MA).read_bytes() == dung


@pytest.mark.parametrize("pha", [
    lambda d: d["su_kien"].append(None),
    lambda d: d["su_kien"].append({**TU_CHOI, "ngay": "2027-03-20"}),
    lambda d: (d["su_kien"][2].update(loai="bai_hoc", cong="G1", noi_dung="đo sớm hơn"), d.pop("bam_cuoi")),
    lambda d: (d["su_kien"][0].pop("dau_nop"), d["su_kien"][0].pop("ban_chup")),
    lambda d: (d["su_kien"][1].update(bang_chung="khác"), d["su_kien"].append({**TU_CHOI, "ngay": "2027-03-20"})),
])
def test_pha_tay_kieu_nao_cung_chan_nop_va_lay_lai_dung(out: Path, pha: object) -> None:
    chay(out, NOP, TU_CHOI, {"loai": "khieu_nai", "ly_do_chu": "phản biện sai số liệu", "ngay": "2027-03-10", **BC})
    dung = VT.tep_so(out, MA).read_bytes()
    _doi_so(out, pha)
    b = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"}
    assert VT.ghi(MA, out, b, NAY) != []
    VT.ghi(MA, out, {"loai": "chon_dich", "tap_chi": "BMJ Open", "ngay": "2027-04-01", "nguoi": "BS B"}, NAY)
    assert VT.ghi(MA, out, b, NAY) != []  # ghi một việc khác không rửa được dấu sửa tay
    assert VT.khoi_phuc(MA, out)[0] == []
    assert VT.tep_so(out, MA).read_bytes() == dung == VT._tep_sao(out, MA).read_bytes()


def test_hai_may_ghi_khac_nhau_thi_chan_nop_toi_khi_doi_chieu(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    goc = VT.tep_so(out, MA).read_bytes()
    chay(out, {"loai": "khieu_nai", "ly_do_chu": "phản biện sai số liệu", "ngay": "2027-03-10", **BC})
    sao = VT._tep_sao(out, MA).read_bytes()
    VT.tep_so(out, MA).write_bytes(goc)
    VT._tep_sao(out, MA).write_bytes(goc)
    chay(out, {"loai": "bai_hoc", "cong": "G1", "noi_dung": "đo sớm hơn", "ngay": "2027-03-10", "nguoi": "BS B"})
    VT._tep_sao(out, MA).write_bytes(sao)  # sổ của máy này, bản sao của máy kia, cả hai băm đúng
    b = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"}
    assert "khác bản sao" in VT.ghi(MA, out, b, NAY)[0] and any("khác bản sao" in x for x in khau(out)["chi_tiet"])
    assert "không biết bản nào đúng" in VT.khoi_phuc(MA, out)[0][0]
    chay(out, {"loai": "sua_so", "so_thu_tu": 3, "o": "xac_nhan", "ly_do_chu": "đã đối chiếu, không có khiếu nại",
               "ngay": "2027-04-01", "nguoi": "BS B"}, b)
    assert [p.read_bytes() for p in out.glob(".*.ban-sao.cu-*")] == [sao]


def _pha_mot_tep(r: object, noi: bytes, cu: list) -> bytes | None:
    """Một kiểu hỏng của một tệp sổ hay bản sao: mất, rỗng, rác, bản cũ, hay một chỗ sửa tay."""
    kieu = r.choice(["mat", "rong", "rac", "cu", "xoa", "doi", "them", "doi_cho", "bot_o", "null"])  # type: ignore
    if kieu in ("mat", "rong", "rac"):
        return {"mat": None, "rong": b"", "rac": b"{h"}[kieu]
    if kieu == "cu":
        return r.choice(cu) if cu else None  # type: ignore[attr-defined]
    d = json.loads(noi)
    ds = d["su_kien"]
    i = r.randrange(len(ds))  # type: ignore[attr-defined]
    if kieu == "xoa":
        ds.pop(i)
    elif kieu == "doi":
        ds[i].update(loai="bai_hoc", cong="G1", noi_dung="đo sớm hơn")
    elif kieu == "them":
        ds.insert(i + 1, {**TU_CHOI, "ngay": ds[i]["ngay"]})
    elif kieu == "doi_cho":
        ds.append(ds.pop(i))
    elif kieu == "bot_o":
        ds[i].pop(r.choice(sorted(ds[i])))  # type: ignore[attr-defined]
        if r.random() < 0.5:  # type: ignore[attr-defined]
            d.pop("bam_cuoi")
    else:
        ds.append(None)
    return json.dumps(d, ensure_ascii=False, indent=2).encode()


_HAT = int(os.environ.get("VTC_HAT", "0"))


@pytest.mark.parametrize("hat", range(_HAT, _HAT + int(os.environ.get("VTC_SO", "60"))))
def test_hong_mot_tep_bat_ky_thi_khong_nop_duoc_hai_noi_va_lay_lai_du(out: Path, hat: int) -> None:
    import random

    r = random.Random(hat)
    kn = {"loai": "khieu_nai", "ly_do_chu": "phản biện sai số liệu", **BC}
    chuoi = r.choice([[NOP], [NOP, SUA], [NOP, TU_CHOI, kn], [NOP, TU_CHOI, SUA],
                      [NOP, RUT, {**NOP, "tap_chi": "PLOS ONE"}], [NOP, TU_CHOI, {**NOP, "tap_chi": "PLOS ONE"}, SUA]])
    cu = []
    for i, x in enumerate(chuoi):
        if i:
            cu.append(VT.tep_so(out, MA).read_bytes())
        chay(out, {**x, "ngay": f"2027-0{1 + i}-15", **({"han_sua": ""} if "han_sua" in x else {})})
    so, sao = VT.tep_so(out, MA), VT._tep_sao(out, MA)
    dung, tt = so.read_bytes(), VT.doc_so(out, MA, NAY)[1]
    tep = r.choice([so, so, so, sao, *(out / "BAI_DA_NOP").iterdir()])
    moi = _pha_mot_tep(r, dung, cu) if tep in (so, sao) else r.choice([None, b""])
    b = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-05-30", "ly_do_chu": "toà soạn mới đồng ý"}
    assert all("ngày" not in y for y in VT.ghi(MA, out, b, NAY))  # bị chặn vì bài còn ở nơi khác, không vì cớ khác
    tep.unlink() if moi is None else tep.write_bytes(moi)
    vua = {"loai": "chon_dich", "tap_chi": "BMJ Open", "ngay": "2027-05-30", "nguoi": "BS B"}
    for x, lap in ((b, False), (b, True), (vua, False), (vua, True), (b, False), (b, True)):
        loi = VT.ghi(MA, out, x, NAY, lap_lai=lap)
        assert x is vua or loi, (hat, tep.name, moi)  # bài đang ở một nơi khác: không lối nào ghi được lần nộp mới
    kp = VT.khoi_phuc(MA, out)
    assert VT.doc_so(out, MA, NAY)[1] == tt, (hat, tep.name, kp)
    that = [x["loai"] for x in VT.doc_so(out, MA, NAY)[0] if x["loai"] != "chon_dich"]
    assert that == [x["loai"] for x in chuoi], (hat, tep.name)


def test_sua_mot_chu_roi_co_thu_moi_thi_khong_mat_thu(out: Path) -> None:
    """Sổ bị sửa một chữ: thư mới chưa ghi được cho tới khi xử xong, nên lấy lại từ bản sao không bao giờ mất thư."""
    chay(out, NOP, TU_CHOI)
    kn = {"loai": "khieu_nai", "ly_do_chu": "phản biện sai số liệu", "ngay": "2027-03-10", **BC}
    _doi_so(out, lambda d: d["su_kien"][0].update(bang_chung="khác một chữ"))
    assert "dòng #1" in VT.ghi(MA, out, kn, NAY)[0]
    assert VT.khoi_phuc(MA, out)[0] == []
    chay(out, kn)
    assert "không ghi được" in VT.ghi(MA, out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"}, NAY)[0]


def test_loi_nhan_khong_huy_duoc_thi_sua_chinh_dong_do(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    _doi_so(out, lambda d: d["su_kien"][1].update(bang_chung="khác"))
    s = {"loai": "sua_so", "so_thu_tu": 2, "o": "xac_nhan", "ly_do_chu": "đã đối chiếu", "ngay": "2027-04-01",
         "nguoi": "BS B"}
    chay(out, s)
    assert "không huỷ được" in VT.ghi(MA, out, {**s, "so_thu_tu": 3, "o": "huy", "ly_do_chu": "nhận nhầm"}, NAY)[0]
    chay(out, {**s, "o": "huy", "ly_do_chu": "không có thư này"})
    assert VT.doc_so(out, MA, NAY)[1] == "cho"


def test_dong_sua_so_khac_ban_sao_thi_van_nhan_duoc(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    goc = VT.tep_so(out, MA).read_bytes()
    s = {"loai": "sua_so", "so_thu_tu": 1, "o": "bang_chung", "gia_tri": "mã A", "ly_do_chu": "gõ nhầm",
         "ngay": "2027-04-01", "nguoi": "BS B"}
    chay(out, s)
    kia = VT._tep_sao(out, MA).read_bytes()
    VT.tep_so(out, MA).write_bytes(goc)
    VT._tep_sao(out, MA).write_bytes(goc)
    chay(out, {**s, "gia_tri": "mã B"})
    VT._tep_sao(out, MA).write_bytes(kia)
    b = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-02"}
    assert "dòng #3" in VT.ghi(MA, out, b, NAY)[0]
    chay(out, {**s, "so_thu_tu": 3, "o": "xac_nhan"}, b)


def test_so_chua_tin_thi_khong_giuc_ghi_lai_ban_sao(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    _doi_so(out, lambda d: d["su_kien"].append({"loai": "khieu_nai", "ngay": "2027-03-10", "ly_do_chu": "sai dữ kiện"}))
    assert not any("ghi lại bản sao" in x for x in khau(out)["chi_tiet"])


def test_co_so_thu_hai_thi_chua_nop_noi_khac(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    kia = out / f"VONG_TAP_CHI_{MA}-MacBook.json"
    kia.write_bytes(VT.tep_so(out, MA).read_bytes())
    b = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-02"}
    assert "bản sổ thứ hai" in VT.ghi(MA, out, b, NAY)[0]
    kia.unlink()
    chay(out, b)


def test_mat_het_bam_ma_ban_sao_con_thi_khong_tin(out: Path) -> None:
    chay(out, NOP)
    dung = VT.tep_so(out, MA).read_bytes()
    _doi_so(out, lambda d: (d.pop("bam_cuoi"), d["su_kien"].append({**TU_CHOI})))
    nhan = {"loai": "sua_so", "so_thu_tu": 1, "o": "xac_nhan", "ly_do_chu": "đã đối chiếu", "ngay": "2027-04-01",
            "nguoi": "BS B"}
    for x in ({**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"}, nhan):  # nhận một dòng không cứu được cả sổ
        assert "mất hết dấu băm" in VT.ghi(MA, out, x, NAY)[0]
    assert VT.khoi_phuc(MA, out)[0] == [] and VT.tep_so(out, MA).read_bytes() == dung
    sao = json.loads(dung)
    sao.pop("bam_cuoi")
    sao["su_kien"].append({**RUT, "ngay": "2027-03-01"})
    VT._tep_sao(out, MA).write_text(json.dumps(sao), encoding="utf-8", newline="\n")
    loi, nhac = VT.khoi_phuc(MA, out)
    assert loi == [] and "đã cất riêng" in nhac[0] and VT.tep_so(out, MA).read_bytes() == dung


@pytest.mark.parametrize("pha", [lambda d: d.update(dau_cu=5), lambda d: d["su_kien"][1].update(gia_tri=["x"]),
                                 lambda d: d["su_kien"][1].update(so_thu_tu=["x"])])
def test_o_sai_kieu_khong_lam_van(out: Path, pha: object) -> None:
    chay(out, NOP, {"loai": "sua_so", "so_thu_tu": 1, "o": "xac_nhan", "ly_do_chu": "đã đối chiếu",
                    "ngay": "2027-04-01", "nguoi": "BS B"})
    dung = VT.tep_so(out, MA).read_bytes()
    _doi_so(out, pha)
    khau(out)
    assert VT.khoi_phuc(MA, out)[0] == [] and VT.tep_so(out, MA).read_bytes() == dung


@pytest.mark.parametrize("duoi", ["-MacBook-Air", " (1)", "-DESKTOP-7Q"])
def test_ban_chup_trung_cua_onedrive_khong_bao_oan(out: Path, duoi: str) -> None:
    chay(out, NOP)
    (p,) = (out / "BAI_DA_NOP").iterdir()
    p.with_name(p.stem + duoi + p.suffix).write_bytes(p.read_bytes())
    assert VT.doc_so(out, MA, NAY)[1] == "cho"
    p.with_name("01_abcdefabcdef__bmj-open.md").write_bytes(b"x")
    assert VT.doc_so(out, MA, NAY)[1] == "hong"


def test_may_kia_da_ghi_nop_thi_lay_theo_ban_co_dau_nop(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    goc = VT.tep_so(out, MA).read_bytes()
    chay(out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"})
    kia, dau = VT.tep_so(out, MA).read_bytes(), out / "BAI_DA_NOP" / VT._dau_nop(out)[-1]
    chup = dau.read_bytes()
    dau.unlink()
    VT.tep_so(out, MA).write_bytes(goc)
    VT._tep_sao(out, MA).write_bytes(goc)
    chay(out, {"loai": "bai_hoc", "cong": "G1", "noi_dung": "đo sớm hơn", "ngay": "2027-04-01", "nguoi": "BS B"})
    dau.write_bytes(chup)  # OneDrive đưa bản chụp và bản sao của máy kia về, sổ thì còn của máy này
    VT._tep_sao(out, MA).write_bytes(kia)
    assert khau(out)["ten_khau"] == "Sổ hỏng" and "--khoi-phuc-so" in khau(out)["lenh"]
    loi, nhac = VT.khoi_phuc(MA, out)
    assert loi == [] and any("#3" in x for x in nhac) and VT.tep_so(out, MA).read_bytes() == kia


def test_ban_sao_khong_doc_duoc_thi_cat_khong_de(out: Path) -> None:
    chay(out, NOP)
    VT._tep_sao(out, MA).write_bytes(b"{h")
    chay(out, SUA)
    assert [p.read_bytes() for p in out.glob(".*.ban-sao.cu-*")] == [b"{h"]


def test_so_khong_doc_duoc_van_khoi_phuc_duoc(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    chay(out, NOP)
    dung, p, that = VT.tep_so(out, MA).read_bytes(), VT.tep_so(out, MA), VT.LT.doc_json
    ino = p.stat().st_ino
    monkeypatch.setattr(VT.LT, "doc_json",
                        lambda q: {} if q == p and p.exists() and p.stat().st_ino == ino else that(q))
    assert VT.doc_so(out, MA, NAY)[1] == "hong" and VT.khoi_phuc(MA, out)[0] == []
    assert p.read_bytes() == dung and VT.doc_so(out, MA, NAY)[1] == "cho"


def test_so_va_ban_sao_khac_nhau_thi_khong_doan(out: Path) -> None:
    chay(out, NOP, SUA)
    sao = VT._tep_sao(out, MA)
    d = json.loads(sao.read_text(encoding="utf-8"))
    d["su_kien"][1]["bang_chung"] = "khác"
    d["bam_cuoi"] = VT._bam(d["su_kien"][1])
    sao.write_text(json.dumps(d), encoding="utf-8", newline="\n")
    assert "không biết bản nào đúng" in VT.khoi_phuc(MA, out)[0][0]
    d["su_kien"].append(None)
    d["su_kien"].append(None)
    sao.write_text(json.dumps(d), encoding="utf-8", newline="\n")
    assert VT.doc_so(out, MA, NAY)[1] == "sua"


def test_khoi_phuc_neu_dong_chi_so_cu_co(out: Path) -> None:
    chay(out, NOP, SUA)
    _doi_so(out, lambda d: (d["su_kien"].pop(), d["su_kien"][0].update(bang_chung="mã khác")))
    loi, nhac = VT.khoi_phuc(MA, out)
    assert loi == [] and any("#1" in x for x in nhac)


def test_ban_sao_hong_hoac_cu_thi_khong_lam_so_dung_thanh_hong(out: Path) -> None:
    chay(out, NOP)
    cu = VT._tep_sao(out, MA).read_bytes()
    chay(out, SUA)
    for x in (cu, b"{h", b""):
        VT._tep_sao(out, MA).write_bytes(x)
        assert VT.doc_so(out, MA, NAY)[1] == "sua" and "bản sao của sổ mới có" in " ".join(khau(out)["chi_tiet"])
        so = VT.tep_so(out, MA).read_bytes()
        assert VT.khoi_phuc(MA, out)[0] == []
        assert VT._tep_sao(out, MA).read_bytes() == so == VT.tep_so(out, MA).read_bytes()
    chay(out, {"loai": "nop_lai", "ngay": "2027-04-01", **BC})
    assert VT._tep_sao(out, MA).read_bytes() == VT.tep_so(out, MA).read_bytes()


def test_so_doi_cu_ghi_tiep_thi_khong_bao_oan_sua_tay(out: Path) -> None:
    chay(out, NOP, SUA, {**TU_CHOI, "ngay": "2027-04-02"})

    def bo_bam(d: dict) -> None:
        d.pop("bam_cuoi")
        for x in d["su_kien"]:
            x.pop("bam_truoc", None)

    _doi_so(out, bo_bam)
    VT._tep_sao(out, MA).unlink()
    assert "không mang dấu băm" in khau(out)["chi_tiet"][0]
    chay(out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-05-01"})
    assert not any("ngoài công cụ" in x for x in khau(out)["chi_tiet"])


def test_dau_doi_cu_khong_co_ten_noi_thi_chi_ro_bang_dau(out: Path) -> None:
    chay(out, NOP)
    (p,) = (out / "BAI_DA_NOP").iterdir()
    p.rename(p.with_name("01_abcdefabcdef.md"))
    mat_ca_hai(out)
    assert "--dau <tên dấu>" in VT.ghi(MA, out, NOP, NAY, lap_lai=True)[0]
    assert VT.ghi(MA, out, {**NOP, "dau": "01_abcdefabcdef.md"}, NAY, lap_lai=True) == []
    assert VT._dau_con_lai(VT._doc_ca(out, MA)) == []


def test_lan_nop_con_trong_so_cu_khong_bu_cho_dau_moi(out: Path) -> None:
    chay(out, NOP, {**TU_CHOI, "ket_qua": "tu_choi_moi_nop_lai"})
    cu = VT.tep_so(out, MA).read_bytes()
    chay(out, {**NOP, "ngay": "2027-04-01"})
    VT.tep_so(out, MA).write_bytes(cu)
    VT._tep_sao(out, MA).unlink()
    assert VT.ghi(MA, out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-02"}, NAY, lap_lai=True) != []
    assert VT.doc_so(out, MA, NAY)[1] == "hong"


def test_chua_ghi_lai_du_thi_khong_bao_ai_nop(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    chay(out, NOP, TU_CHOI, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-01"})
    mat_ca_hai(out)
    assert ghi_lai(out, NOP) == []
    chay(out, TU_CHOI)
    k = khau(out, **MO)
    assert k["khau"] == 0 and "chưa nộp nơi nào" in k["viec"] and k["lenh"] is None and "ghi lại" in k["ten_khau"]


def test_doc_giua_luc_ghi_khong_bao_oan(out: Path) -> None:
    chay(out, NOP)
    cu = VT._doc_ca(out, MA)
    chay(out, SUA)
    assert VT._mat_so(out, MA, cu) == ""  # bản đọc cũ hơn số dòng chỉ vì lệnh khác vừa ghi xong


def test_moi_lan_nop_ghi_lai_chi_bu_mot_dau(out: Path) -> None:
    moi = {**TU_CHOI, "ket_qua": "tu_choi_moi_nop_lai"}
    chay(out, NOP, moi, {**NOP, "ngay": "2027-04-01"})
    mat_ca_hai(out)
    assert VT.ghi(MA, out, NOP, NAY, lap_lai=True) == []
    chay(out, moi)
    assert "còn 1 lần nộp cũ" in VT.ghi(MA, out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-02"}, NAY)[0]
    chay(out, {**NOP, "ngay": "2027-04-01"}, {**TU_CHOI, "ngay": "2027-04-02"},
         {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-04-03"})


@pytest.mark.parametrize("ten", ["心脏病学杂志", "Журнал кардиологии", "A" * 90, "Tạp chí / .. \\ Lạ: «?»", "Đ"])
def test_ten_la_van_co_dau_doc_duoc(tmp_path: Path, ten: str) -> None:
    d = _de_tai_moi(tmp_path, "L", {**NOP, "tap_chi": ten})
    (dau,) = VT._dau_nop(d)
    assert VT._noi_cua_dau(dau) == VT._slug(ten) != "" and dau.isascii() and len(dau) < 120
    assert VT._slug("A" * 90) != VT._slug("A" * 89 + "b") and VT._slug("心") != VT._slug("脏")


@pytest.mark.parametrize("duoi", ["", ".docx~", ".doc x"])
def test_tep_da_nop_duoi_la(tmp_path: Path, duoi: str) -> None:
    d = _de_tai_moi(tmp_path, "L")
    p = d / f"bai{duoi}"
    p.write_text("x", encoding="utf-8", newline="\n")
    assert VT.ghi("L", d, NOP, NAY, tep_da_nop=p) == []
    assert [VT._noi_cua_dau(t) for t in VT._dau_nop(d)] == ["global-heart"] and VT.doc_so(d, "L", NAY)[1] == "cho"


def test_doi_ten_that_van_dung_duoc_het_duong(out: Path) -> None:
    ten = "Journal of Vessels Qrs"
    doi = {"loai": "doi_ten", "tap_chi": ten, "ngay": "2027-02-01", **BC}
    chay(out, NOP, doi, {**TU_CHOI, "tap_chi": ten, "ket_qua": "tu_choi_moi_nop_lai"},
         {**NOP, "tap_chi": ten, "ngay": "2027-04-01"}, {**TU_CHOI, "tap_chi": ten, "ngay": "2027-05-01"})
    assert {VT._ten_goc(t) for t in VT._da_dong(VT.doc_so(out, MA, NAY)[0])} == {"global heart", ten.casefold()}


def test_go_bai_bang_ten_nao_cung_duoc(out: Path) -> None:
    ten = "Journal of Vessels Qrs"
    chay(out, NOP, {"loai": "doi_ten", "tap_chi": ten, "ngay": "2027-01-20", **BC}, RUT, DANG)
    assert "gửi thư yêu cầu gỡ" in khau(out)["viec"]
    chay(out, {"loai": "noi_cu_xong", "tap_chi": ten, "ly_do_chu": "đã gỡ bài", "ngay": "2027-05-22", **BC})
    assert VT.doc_so(out, MA, NAY)[1] == "da_rut" and "yêu cầu gỡ" not in khau(out)["viec"]
    chay(out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-05-30"})


def test_sua_so_khong_vuot_duoc_chot_doi_ten(out: Path) -> None:
    chay(out, NOP, {"loai": "doi_ten", "tap_chi": "Journal of Vessels Qrs", "ngay": "2027-01-20", **BC})
    s = {"loai": "sua_so", "so_thu_tu": 2, "o": "tap_chi", "ly_do_chu": "gõ nhầm", "ngay": "2027-01-21",
         "nguoi": "BS B"}
    assert "đã chọn để nộp" in VT.ghi(MA, out, {**s, "gia_tri": "Tạp chí dự phòng Một"}, NAY)[0]
    chay(out, {**s, "gia_tri": "Journal of Vessels Qrt"})
    # hồ sơ đã đổi sang tên mới trước thì người xác nhận là được
    assert VT.ghi(MA, out, {**s, "gia_tri": "Tạp chí dự phòng Một"}, NAY, xac_nhan_ten=True) == []


def test_ban_chup_chua_doi_ten_duoc_thi_khong_mat_va_khong_noi_sai(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    that = VT.os.replace

    def giu(a: object, b: object) -> None:
        if "BAI_DA_NOP" in str(b):
            raise PermissionError("OneDrive đang giữ")
        that(a, b)

    monkeypatch.setattr(VT.os, "replace", giu)
    assert VT.ghi(MA, out, NOP, NAY) == [] and VT.doc_so(out, MA, NAY)[1] == "cho"
    monkeypatch.setattr(VT.os, "replace", that)
    chay(out, SUA)
    assert len(VT._dau_nop(out)) == 1


def test_lap_lai_so_khong_xoa_duoc_dau_lan_nop(out: Path) -> None:
    chay(out, NOP)
    mat_ca_hai(out)
    khac = {**NOP, "tap_chi": "Tạp chí dự phòng Một"}
    assert "Global Heart".casefold().replace(" ", "-") in VT.ghi(MA, out, khac, NAY, lap_lai=True)[0]
    assert not VT.tep_so(out, MA).exists()
    assert VT.dat_dich(MA, out, "BMJ Open", "BS B", NAY, lap_lai=True) == []  # việc khác thì được, dấu vẫn nêu
    assert "còn 1 lần nộp cũ chưa ghi lại" in khau(out)["chi_tiet"][0]
    assert "còn 1 lần nộp cũ chưa ghi lại" in VT.ghi(MA, out, {**khac, "ngay": "2027-06-01"}, NAY)[0]


def test_sau_khi_lap_lai_thi_mat_lan_nop_moi_van_bi_phat_hien(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    mat_ca_hai(out)
    assert VT.ghi(MA, out, NOP, NAY, lap_lai=True) == []
    assert not any("còn dấu" in x for x in khau(out)["chi_tiet"])
    chay(out, {**TU_CHOI, "ket_qua": "tu_choi_moi_nop_lai"})
    for noi in ("BMJ Open", "Global Heart"):  # kể cả nộp lại đúng nơi, đúng tệp như dấu cũ
        cu = VT.tep_so(out, MA).read_bytes()
        chay(out, {**NOP, "tap_chi": noi, "ngay": "2027-04-01"})
        VT.tep_so(out, MA).write_bytes(cu)
        assert "bản cũ" in VT.doc_so(out, MA, NAY)[2][0] and "--khoi-phuc-so" in khau(out)["lenh"]
        VT.tep_so(out, MA).with_name("x").unlink(missing_ok=True)
        VT._tep_sao(out, MA).unlink()  # mất luôn bản sao thì dấu lần nộp vẫn còn nói
        assert "có dấu lần nộp" in VT.doc_so(out, MA, NAY)[2][0]
        for t in VT._dau_nop(out)[2:]:
            (out / "BAI_DA_NOP" / t).unlink()


def test_noi_cu_con_dang_thi_loi_nao_cung_phai_co_dong_y(out: Path) -> None:
    moi = {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-05-30"}
    chay(out, NOP, RUT, DANG, {"loai": "dung", "ngay": "2027-05-21", "ly_do_chu": "tạm dừng", "nguoi": "BS B"})
    assert VT.dat_dich(MA, out, "BMJ Open", "BS B", dt.date(2027, 5, 22)) == []
    assert "toà soạn mới đã biết" in VT.ghi(MA, out, moi, NAY)[0]
    chay(out, {**moi, "ly_do_chu": "BMJ Open đã đồng ý, thư 29/05"}, {**TU_CHOI, "ngay": "2027-05-31"})
    assert "toà soạn mới đã biết" in VT.ghi(MA, out, {**NOP, "tap_chi": "PLOS ONE", "ngay": "2027-06-01"}, NAY)[0]


def test_noi_cu_dang_muon_roi_nop_noi_khac_cung_phai_co_dong_y(out: Path) -> None:
    chay(out, NOP, RUT, {"loai": "noi_cu_dang", "tap_chi": "Global Heart", "noi_dang": "10.5334/gh.9",
                         "ngay": "2027-02-02", **BC})
    assert "toà soạn mới đã biết" in VT.ghi(MA, out, {**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-10"}, NAY)[0]


def test_doi_ten_khong_thanh_lo_tron_thu(out: Path) -> None:
    chay(out, {**NOP, "tap_chi": "Annals of Heart Xyz"})
    d = {"loai": "doi_ten", "ngay": "2027-02-01", **BC}
    assert "đã chọn để nộp" in VT.ghi(MA, out, {**d, "tap_chi": "Tạp chí dự phòng Một"}, NAY)[0]
    assert "không phải tên mới" in VT.ghi(MA, out, {**d, "tap_chi": "Annals of Heart Xyz"}, NAY)[0]
    assert "có phải" in VT.ghi(MA, out, {**d, "tap_chi": "Tạp chí dự phòng Mot"}, NAY)[0]
    chay(out, {**d, "tap_chi": "Journal of Vessels Qrs"}, TU_CHOI)
    sk = VT.doc_so(out, MA, NAY)[0]
    assert VT._da_dong(sk) == ["Annals of Heart Xyz", "Journal of Vessels Qrs"]  # tên mới của nơi đã từ chối cũng đóng


def test_chon_dich_giu_dung_ngay_nguoi_bao(out: Path) -> None:
    ex = ["--exports", str(out.parent), "--study", MA, "--nguoi", "BS B", "--ngay", "2026-11-01"]
    assert VT.main([*ex, "--ghi", "chon_dich", "--tap-chi", "BMJ Open"]) == 0
    assert VT._doc_ca(out, MA)["su_kien"][0]["ngay"] == "2026-11-01"


def test_dat_dich_khong_de_mat_dieu_nguoi_khac_vua_ghi_vao_ho_so(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    goc = VT._khoa

    @contextlib.contextmanager
    def cham(o: Path):  # noqa: ANN202
        with goc(o):
            m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
            m["gate_params"]["G3"] = {"n": 300}
            (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
            yield

    monkeypatch.setattr(VT, "_khoa", cham)
    assert VT.dat_dich(MA, out, "Tạp chí dự phòng Hai", "BS B", NAY) == []
    g = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))["gate_params"]
    assert g["G3"] == {"n": 300} and g["G7"]["target_journal"] == "Tạp chí dự phòng Hai"


def test_ngat_giua_hai_lan_doi_ten_thi_ban_chup_duoc_cuu(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    that = VT.os.replace

    def ngat(a: object, b: object) -> None:
        if "BAI_DA_NOP" in str(b):
            raise KeyboardInterrupt
        that(a, b)

    unlink = Path.unlink
    monkeypatch.setattr(VT.os, "replace", ngat)
    monkeypatch.setattr(Path, "unlink", lambda self, missing_ok=False: None)  # bị giết thì không ai dọn
    with pytest.raises(KeyboardInterrupt):
        VT.ghi(MA, out, NOP, NAY)
    monkeypatch.setattr(VT.os, "replace", that)
    monkeypatch.setattr(Path, "unlink", unlink)
    assert VT.doc_so(out, MA, NAY)[1] == "cho" and VT._dau_nop(out) == []
    chay(out, SUA)
    assert len(VT._dau_nop(out)) == 1 and VT._ban_da_nop(out, VT.doc_so(out, MA, NAY)[0])[0]


def test_tap_chi_da_loai_hoac_ngoai_danh_muc_thi_noi(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": ""})
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    m["gate_params"]["G7"]["target_journal"] = "The Primary Care Diabetes"
    m["gate_params"]["CONG_BO"] = {"muc_tieu": "KHONG"}
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
    kq = khau(out, **MO)
    assert kq["khau"] == 4 and "đã bị loại khi lập danh mục" in kq["chi_tiet"][0]
    meta(out)
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    m["gate_params"]["G7"]["target_journal"] = m["gate_params"]["CONG_BO"]["tap_chi"][0]["ten"] = "Journal of Unknown Q"
    m["gate_params"]["CONG_BO"]["tap_chi"][0]["he_xep_hang"] = "JCR"
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8", newline="\n")
    kq = khau(out, **MO)
    assert kq["khau"] == 4 and "ngoài danh mục đã tra" in " ".join(kq["chi_tiet"])


def test_tap_chi_trong_nuoc_chua_khai_dich_thi_co_nhac(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    ten = "Tạp chí Y Dược Thực hành 175"
    (out / "study_meta.json").write_text(json.dumps({"title_vi": "x", "gate_params": {"G7": {"target_journal": ten}}}),
                                        encoding="utf-8", newline="\n")
    (out / f"G7_A8_MANUSCRIPT_{MA}.md").write_text("Bài", encoding="utf-8", newline="\n")
    kq = VT.tinh(MA, out, dt.date(2026, 12, 30), **MO)
    assert kq["khau"] == 4 and "chưa khai Q1, Q2 hay KHONG" in " ".join(kq["chi_tiet"])
    # thể lệ trong nước đọc 19/11/2026: ngày thứ 90 còn dùng, sang ngày 91 thì người phải xem lại trang
    assert VT.tinh(MA, out, dt.date(2027, 2, 17), **MO)["khau"] == 4
    kq = VT.tinh(MA, out, dt.date(2027, 2, 18), **MO)
    assert kq["khau"] == 2 and kq["ai"] == VT.NGUOI and "19/11/2026" in " ".join(kq["chi_tiet"])


def test_dang_lai_ban_sua_o_noi_cu_thi_noi_dung_ly_do(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": ""})
    chay(out, NOP, NHAN, DANG, {**RUT, "ngay": "2027-05-22"})
    assert VT.dat_dich(MA, out, "Global Heart", "BS B", dt.date(2027, 5, 23)) == []
    ct = " ".join(khau(out, **MO)["chi_tiet"])
    assert "từng đăng rồi rút bài này" in ct and "mời nộp lại" not in ct
    chay(out, {**NOP, "ngay": "2027-05-30"})
    assert "đã bị rút sau khi đăng" in VT._doc_ca(out, MA)["su_kien"][-1]["ghi_chu_may"]


@pytest.mark.parametrize("bc", ["[GH-2027-15]", "<CA+abc@mail.example.com>", "[EXTERNAL] Decision [GH-12]"])
def test_bang_chung_that_co_ngoac_khong_bi_coi_la_o_mau(bc: str) -> None:
    assert _loi({"loai": "nop", "tap_chi": "A Journal", "bang_chung": bc}, "chua") == ""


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
