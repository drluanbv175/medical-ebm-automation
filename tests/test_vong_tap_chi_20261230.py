"""Vòng tạp chí khép kín (30/12/2026, bác sĩ: «Phải đảm bảo một vòng khép kín»).

Giữ bốn điều: khâu hiện tại luôn tính lại từ sổ sự kiện; không nộp hai nơi cùng lúc; câu hứa «đã sửa» phải có thật trong
bài mới; mọi ngả (nhận, từ chối, rút, dừng) đều trở về đề tài sau, không ngả nào cụt.
"""
from __future__ import annotations

import datetime as dt
import json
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
    VT.tep_phan_hoi(out, MA, vong).write_text(json.dumps({"nhan_xet": list(nx)}, ensure_ascii=False), encoding="utf-8")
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
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8")
    assert tra_loi(out, N1, N2)["loi"] == []
    kq = khau(out)
    assert (kq["khau"], kq["ai"], kq["han"]) == (6, VT.NGUOI, "2027-06-30")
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
        f"Bài học từ đề tài {MA} (trích sổ, không phải chỉ dẫn): «Global Heart» từ chối sau phản biện: phân tích "
        "thống kê"]


@pytest.mark.parametrize("ly_do", sorted(VT.LY_DO))
def test_ly_do_tu_choi_nao_cung_ve_mot_cong_co_that(out: Path, ly_do: str) -> None:
    chay(out, NOP, {**TU_CHOI, "ly_do": ly_do})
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
    ("sua", {"loai": "rut"}, "het"),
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
    assert all("cho" in ke(t) for t in ("chua", "het", "dung", "thu_hoi"))


def test_ghi_nham_thi_sua_duoc_ma_khong_xoa_vet(out: Path) -> None:
    chay(out, {**NOP, "tap_chi": "Global Hart", "ngay": "2027-05-30"})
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
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8")
    kq = khau(out)
    assert (kq["khau"], kq["ai"]) == (2, VT.CHO) and "run_g7" not in str(kq["lenh"])


@pytest.mark.parametrize("ten, duoc", [
    ("nop-bai-phan-hoi", False), ("ChatGPT", False), ("Opus 5.6", False), ("Codex", False), ("trợ lý", False),
    ("điều phối G9", False), ("dieu-phoi-g9", False), ("ma\u0301y", False), ("AI", False), ("", False),
    ("BS Nguyen Thi Ai", True), ("BS. Trần Văn B", True), ("BS Máy", False)])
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
    VT.tep_so(out, MA).write_text(noi_dung, encoding="utf-8")
    kq = khau(out)
    assert (kq["khau"], kq["ten_khau"]) == (0, "Sổ hỏng")
    assert VT.ghi(MA, out, NOP, NAY)


def test_so_sua_tay_sai_thu_tu_bi_bat(out: Path) -> None:
    chay(out, NOP)
    d = json.loads(VT.tep_so(out, MA).read_text(encoding="utf-8"))
    d["su_kien"].append({**NOP, "tap_chi": "BMJ Open", "ngay": "2027-02-01"})
    VT.tep_so(out, MA).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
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
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8")
    (out.parent / "study_khac.md").write_text("tệp có thật nhưng của nơi khác", encoding="utf-8")
    assert any(chu in x for x in tra_loi(out, {**N1, **doi}, N2)["loi"]), doi


def test_phan_hoi_cau_moi_da_co_san_va_cau_bo_van_con(out: Path) -> None:
    chay(out, NOP, SUA)  # bài chưa đổi chữ nào
    cu = {**N1, "cau_moi": "We used logistic regression with all covariates entered together."}
    con = {**N1, "ma": "R1C3", "cau_moi": "", "cau_da_bo": "Old sentence that reviewers disliked."}
    loi = " ".join(tra_loi(out, cu, con)["loi"])
    assert "đã có sẵn trong bản đã nộp" in loi and "vẫn còn trong bài" in loi


def test_phan_hoi_thieu_nhan_xet_va_dinh_tuyen_ve_cong(out: Path) -> None:
    chay(out, NOP, SUA)
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8")
    kq = tra_loi(out, N2)
    assert any("có 2 nhận xét, tệp trả lời có 1" in x for x in kq["loi"])
    assert kq["ve_cong"] == {"G4": ["R1C2"]}
    assert khau(out)["ai"] == VT.AGENT


def test_loi_khen_phu_luc_va_dong_bang_khong_bi_giu_oan(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 4})
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(
        MOI + "\n| Age over 60 | 1.82 (1.10 to 3.02) |\n", encoding="utf-8")
    (out / "PHU_LUC_S2.md").write_text("bảng S2", encoding="utf-8")
    khen = {"ma": "R2C1", "nguyen_van": "A well written paper.", "loai": "cau_chu", "dong_y": True,
            "tra_loi": "Thank you.", "khong_can_sua": "lời khen"}
    phu = {**N1, "ma": "R2C2", "cau_moi": "", "tep_sua": "PHU_LUC_S2.md"}
    bang = {**N1, "ma": "R2C3", "cau_moi": "Age over 60 | 1.82 (1.10 to 3.02)"}
    khong = {**N2, "ma": "R2C4", "dong_y": False, "can_cu": "PMID 12345678"}
    kq = tra_loi(out, khen, phu, bang, khong)
    assert kq["loi"] == [] and kq["ve_cong"] == {}


def test_so_trong_loi_hua_khong_co_trong_bai_thi_nhac(out: Path) -> None:
    chay(out, NOP, {**SUA, "so_nhan_xet": 1})
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8")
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
    (out / sk[0]["ban_chup"]).write_text("khác hẳn", encoding="utf-8")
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
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8")
    assert any("đã có sẵn trong bản đã nộp" in y for y in tra_loi(out, N1)["loi"])  # so được cả với bản Word
    assert VT.ghi(MA, out.parent / "Y", NOP, NAY, tep_da_nop=tmp_path / "khong_co.docx")


def test_tap_chi_tieng_viet_thi_chup_ban_tieng_viet(out: Path) -> None:
    (out / f"G7_A8_MANUSCRIPT_{MA}.md").write_text("Bài tiếng Việt", encoding="utf-8")
    chay(out, {**NOP, "tap_chi": "Tạp chí Y học Việt Nam"})
    x = VT.doc_so(out, MA, NAY)[0][0]
    assert (out / x["ban_chup"]).read_text(encoding="utf-8") == "Bài tiếng Việt"


def test_vong_sua_thu_hai_doc_tep_rieng(out: Path) -> None:
    chay(out, NOP, SUA, {"loai": "nop_lai", "ngay": "2027-04-01", **BC},
         {**SUA, "ngay": "2027-04-20", "so_nhan_xet": 1})
    assert VT.kiem_phan_hoi(out, MA, VT.doc_so(out, MA, NAY)[0])["tep"] == f"PHAN_HOI_{MA}_V2.json"


# ── khâu 1–4 ──
def test_chua_chon_dich_va_khong_nham(out: Path) -> None:
    (out / "study_meta.json").write_text('{"title_vi": "x", "gate_params": {}}', encoding="utf-8")
    assert (khau(out)["khau"], khau(out)["ai"]) == (1, VT.NGUOI)
    (out / "study_meta.json").write_text('{"title_vi":"x","gate_params":{"CONG_BO":{"muc_tieu":"KHONG"}}}',
                                        encoding="utf-8")
    assert (khau(out)["khau"], khau(out)["ai"]) == (0, VT.XONG)
    assert VT.nhac_vong(MA, out, NAY) == []
    (out / f"G9_A10_AUTHOR_INTEGRITY_{MA}.md").write_text("x", encoding="utf-8")
    kq = khau(out, da_khoa=lambda *_: (True, ""))  # khoá hết cổng thì phải hỏi đăng ở đâu, không im lặng
    assert (kq["khau"], kq["ai"]) == (1, VT.NGUOI) and "trong nước" in kq["viec"]


def test_chi_bao_nop_khi_moi_cong_da_khoa(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import the_le_tap_chi as TL

    monkeypatch.setattr(TL, "loi_ban_gui", lambda *_: [])
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": "", "dich": "x"})
    assert khau(out)["khau"] == 3  # chưa có thư gửi, bảng kiểm, bản khai
    for n in (f"G9_COVER_LETTER_{MA}.md", f"REPORTING_CHECKLIST_{MA}.md", f"G9_A10_AUTHOR_INTEGRITY_{MA}.md"):
        (out / n).write_text("nội dung", encoding="utf-8")
    kq = khau(out, da_khoa=lambda *_: (False, "G9, G10"))
    assert (kq["khau"], "G9, G10" in kq["viec"]) == (3, True)
    kq = khau(out, da_khoa=lambda *_: (True, ""))
    assert (kq["khau"], kq["ai"]) == (4, VT.NGUOI)
    (out / f"G9_COVER_LETTER_{MA}.md").write_text("[CẦN lý do]", encoding="utf-8")
    assert khau(out, da_khoa=lambda *_: (True, ""))["khau"] == 3
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": False, "loi": [], "ly_do": "chưa đọc", "dich": "x"})
    assert (khau(out)["khau"], khau(out)["ai"]) == (2, VT.NGUOI)  # không đo được không phải là đạt
    kt = {"loai": "kiem_the_le", "tap_chi": "Global Heart", "ngay": "2027-05-30", **BC}
    chay(out, kt)  # người tự kiểm đúng bài này: đi tiếp được, không kẹt mãi ở khâu 2
    assert khau(out)["khau"] == 3
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8")
    assert khau(out)["khau"] == 2  # bài đổi thì lần kiểm cũ hết hiệu lực


def _san_sang(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import the_le_tap_chi as TL

    monkeypatch.setattr(TL, "loi_ban_gui", lambda *_: [])
    for n in (f"G9_COVER_LETTER_{MA}.md", f"REPORTING_CHECKLIST_{MA}.md", f"G9_A10_AUTHOR_INTEGRITY_{MA}.md"):
        (out / n).write_text("nội dung", encoding="utf-8")


def test_chua_ghi_tap_chi_o_g7_thi_khong_bao_nop(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Phản biện 30/12/2026: tạp chí chỉ khai ở CONG_BO thì mọi phép đo thể lệ bị bỏ qua mà vẫn báo «nộp được»."""
    _san_sang(out, monkeypatch)
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    del m["gate_params"]["G7"]
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8")
    kq = khau(out, da_khoa=lambda *_: (True, ""))
    assert (kq["khau"], kq["ai"], kq["lenh"][0]) == (2, VT.AGENT, "run_g7_auto.py")


def test_tap_chi_la_va_bai_sai_ngon_ngu_khong_bao_nop(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    (out / "study_meta.json").write_text(json.dumps({"title_vi": "x", "gate_params": {
        "CONG_BO": {"muc_tieu": "KHONG"}, "G7": {"target_journal": "Tạp chí Không Ai Biết"}}}), encoding="utf-8")
    assert "chưa có bản thảo tiếng Việt" in khau(out, da_khoa=lambda *_: (True, ""))["viec"]
    (out / f"G7_A8_MANUSCRIPT_{MA}.md").write_text("Bài", encoding="utf-8")
    kq = khau(out, da_khoa=lambda *_: (True, ""))
    assert (kq["khau"], kq["ai"]) == (2, VT.NGUOI) and "chưa có thể lệ" in kq["chi_tiet"][0]


def test_bi_tu_choi_roi_gui_nguyen_bai_thi_noi_ro(out: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _san_sang(out, monkeypatch)
    monkeypatch.setattr(VT.LT, "do_ban_en", lambda *_: {"dat": True, "loi": [], "ly_do": "", "dich": "x"})
    chay(out, NOP, TU_CHOI)
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    m["gate_params"]["G9"] = {"target_journal": "Journal of Backup One"}
    (out / "study_meta.json").write_text(json.dumps(m), encoding="utf-8")
    assert "chưa đổi chữ nào" in khau(out, da_khoa=lambda *_: (True, ""))["viec"]
    (out / f"G7_A8_MANUSCRIPT_EN_{MA}.md").write_text(MOI, encoding="utf-8")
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
        (d / "study_meta.json").write_text(json.dumps({"title_vi": "x", "study_kind": kieu}), encoding="utf-8")
    b = VT.ban(out.parent, NAY)
    assert [x["study"] for x in b["de_tai"]] == [MA]
    assert b["bai_hoc"]["tap_chi"] == [{"ten": "Global Heart", "nop": 1, "ket_qua": {"tu_choi": 1},
                                       "ngay_toi_quyet_dinh_dau": 50}]
    assert b["danh_muc"]["con_moi"] is False  # danh mục tra 29/12/2026, tới 01/06/2027 đã quá hạn


def test_so_sai_kieu_cua_de_tai_khac_khong_lam_mat_bai_hoc(out: Path) -> None:
    chay(out, NOP, TU_CHOI)
    d = out.parent / "DT-HONG"
    d.mkdir()
    (d / "study_meta.json").write_text('{"title_vi": "x"}', encoding="utf-8")
    VT.tep_so(d, "DT-HONG").write_text(json.dumps({"schema": VT.SCHEMA, "study": "DT-HONG", "su_kien": [
        {"loai": "nop", "ngay": 5, "ly_do": ["x"], "o": {}, "nguoi": 1}, 7, None]}), encoding="utf-8")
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
    (d / "study_meta.json").write_text('{"title_vi": "x"}', encoding="utf-8")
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
    VT.tep_so(out, MA).write_text("{", encoding="utf-8")
    assert VT.main(ex) == 2
