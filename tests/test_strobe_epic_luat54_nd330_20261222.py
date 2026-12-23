"""STROBE-EPIC 2026 · Luật số 54/2026/QH16 · Nghị định 330/2026/NĐ-CP vào hệ (22/12/2026).

Bác sĩ yêu cầu 22/12/2026: mọi thứ bác sĩ ký phải được kiểm chứng ở độ tin cậy cao nhất và mới nhất. Ba văn bản đọc từ
bản gốc ngày 22/12/2026. Mỗi test khoá một hành vi:

  · STROBE-EPIC (Murthy 2026, PMID 42475690) kích hoạt khi MỤC TIÊU là ước lượng tỷ lệ hiện mắc/mới mắc ở thiết kế cắt
    ngang; không kích hoạt với tỷ lệ của quá trình chăm sóc, tỷ số tỷ lệ hiện mắc (PR), câu trích nghiên cứu khác, câu
    nói chung về thiết kế;
  · bảng đủ 47 mục của bảng gốc; mục nào cũng có tiêu chí đo được ở đề cương hoặc bài báo;
  · mức chặn theo ĐỢT CHUẨN: dự thảo ⇒ chỉ cảnh báo kèm mã đợt; hiệu lực/đã xử lý ⇒ chặn; sổ đợt hỏng
    hoặc mất đợt ⇒ chặn;
  · STROBE bị CARE/ACCORD/TARGET thay thì STROBE-EPIC cũng không áp (K17 và K18);
  · ma trận tám nguyên tắc bỏ qua chuẩn của đợt dự thảo, đo đủ khi đợt có hiệu lực;
  · hai phép đo tác động chỉ đọc đề cương hiện hành, không bao giờ trả KHONG_DAT;
  · pháp lý: đề tài có mốc từ 01/03/2027 phải dẫn Luật 15/2023 «được sửa đổi, bổ sung bởi Luật số 54/2026/QH16»; chín
    nội dung dữ liệu cá nhân theo Nghị định 330/2026, phân biệt đề tài có đồng thuận và đề tài xin miễn; chỉ cảnh báo.

Văn bản mẫu là câu do hệ viết, không có thông tin người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import can_cu_dao_duc as CC  # noqa: E402
import dot_chuan as DC  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KNH  # noqa: E402
import skill_standards as SK  # noqa: E402
import tam_nguyen_tac_de_cuong as TNT  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

EPIC = "STROBE-EPIC 2026"
DOT_EPIC = "DC-20261222-STROBE-EPIC"
DOT_PL = "DC-20261222-LUAT-54-ND-330"
BTM = "btm-dtd2-ngoai-tru-BVQY175"
C1A = "hai-long-benh-nhan-C1a-BVQY175"


def _dc(muc_tieu: str, van: str = "Nghiên cứu cắt ngang mô tả.", *, dat_van_de: str = "Bối cảnh chung.") -> str:
    return "\n\n".join(["# ĐỀ CƯƠNG", "## ĐẶT VẤN ĐỀ", dat_van_de, "## MỤC TIÊU NGHIÊN CỨU", muc_tieu,
                        "## ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU", van]) + "\n"


TY_LE = _dc("Xác định tỷ lệ hiện mắc bệnh thận mạn ở người bệnh đái tháo đường típ 2.")


def _chuan(md: str, thiet_ke: str = "cross_sectional", bien_the: str | None = None) -> set:
    return {c for c, _ in K.chuan_ap_dung(thiet_ke, md, bien_the)}


def _so_dot(tmp_path: Path, monkeypatch, *, trang_thai: str | None = None, bo: str = "", hong: bool = False) -> None:
    """Đặt sổ đợt chuẩn tạm: đổi trạng thái đợt EPIC, bỏ một đợt, hoặc làm hỏng JSON."""
    so = json.loads(DC.TEP_SO.read_text(encoding="utf-8"))
    so["dot"] = [d for d in so["dot"] if d["ma"] != bo]
    for d in so["dot"]:
        if d["ma"] == DOT_EPIC and trang_thai:
            d.update(trang_thai=trang_thai, hieu_luc="2027-01-05", duyet="bác sĩ duyệt (bản thử của test)")
            if trang_thai == "da_xu_ly":
                d["xu_ly"] = ["bản thử của test"]
    tep = tmp_path / "dot_chuan_cong.json"
    tep.write_text("{hỏng" if hong else json.dumps(so, ensure_ascii=False), encoding="utf-8", newline="\n")
    monkeypatch.setattr(DC, "TEP_SO", tep)


# ───────────────────────────── STROBE-EPIC: kích hoạt ─────────────────────────────
@pytest.mark.parametrize("muc_tieu", [
    "Xác định tỷ lệ hiện mắc bệnh thận mạn ở người bệnh đái tháo đường típ 2.",
    "Mô tả tỷ lệ mắc trầm cảm ở điều dưỡng.",
    "Xác định tỉ lệ tăng huyết áp ở người từ 60 tuổi.",
    "Xác định tỷ lệ người bệnh có biến chứng thận.",
    "Ước lượng tỷ suất mới mắc lao trong năm 2027.",
    "Mô tả thực trạng mắc sâu răng ở học sinh.",
    "Objective: to estimate the prevalence of chronic kidney disease.",
    "Xác định tỷ lệ suy thận và một số yếu tố liên quan đến việc được kê thuốc.",
])
def test_epic_kich_hoat_khi_muc_tieu_la_ty_le_mac(muc_tieu: str) -> None:
    assert EPIC in _chuan(_dc(muc_tieu))
    assert "STROBE 2007" in _chuan(_dc(muc_tieu))  # cộng thêm, không thay


@pytest.mark.parametrize("muc_tieu", [
    "Xác định tỷ lệ người bệnh hài lòng với dịch vụ khám ngoại trú.",
    "Xác định tỷ lệ bệnh thận mạn được kê thuốc ức chế SGLT2.",
    "Xác định tỷ lệ tăng huyết áp đạt mục tiêu điều trị.",
    "Mô tả tỷ lệ tuân thủ điều trị của người bệnh.",
    "Phân tích yếu tố liên quan tới hài lòng qua tỷ số tỷ lệ hiện mắc (PR).",
    "Objective: to estimate the prevalence ratio of dissatisfaction.",
    "Xác định tỷ lệ bệnh nhân tái khám đúng hẹn.",
])
def test_epic_khong_kich_hoat_voi_ty_le_khac(muc_tieu: str) -> None:
    assert EPIC not in _chuan(_dc(muc_tieu)), muc_tieu


def test_epic_khong_doc_cau_ngoai_muc_tieu() -> None:
    trich = "Tỷ lệ hiện mắc bệnh thận mạn ở người trưởng thành là 12% theo một nghiên cứu trước."
    assert EPIC not in _chuan(_dc("Xác định tỷ lệ hài lòng của người bệnh.", dat_van_de=trich))
    chung = ("Với Mục tiêu 1, đây là thiết kế chuẩn để ước lượng tỷ lệ hiện mắc của một trạng thái trong quần thể.")
    assert EPIC not in _chuan(_dc("Xác định tỷ lệ hài lòng của người bệnh.", chung))


@pytest.mark.parametrize("thiet_ke", sorted(set(K.CHUAN_CO_SO) - {"cross_sectional"}))
def test_epic_chi_ap_cho_cat_ngang(thiet_ke: str) -> None:
    assert EPIC not in _chuan(TY_LE, thiet_ke)


@pytest.mark.parametrize("bien_the,thay", [("case_report", "CARE 2013"), ("consensus_delphi", "ACCORD 2024"),
                                           ("target_trial_emulation", "TARGET 2025")])
def test_epic_bi_thay_cung_strobe(bien_the: str, thay: str) -> None:
    for ham in (_chuan(TY_LE, bien_the=bien_the),
                {c for c, _ in TB.chuan_ap_dung_ban_thao("cross_sectional", TY_LE, None, bien_the)}):
        assert thay in ham and not ham & {"STROBE 2007", EPIC}, (bien_the, ham)


def test_van_ban_that_btm_kich_hoat_c1a_khong() -> None:
    for study, co in ((BTM, True), (C1A, False)):
        ten = f"DE_CUONG_NOP_HOI_DONG_{study}.md"
        md = (DTM.ho_so_that(study, ten) / ten).read_text(encoding="utf-8")
        assert (EPIC in _chuan(md)) is co, study


# ───────────────────────────── STROBE-EPIC: bảng mục ─────────────────────────────
def test_bang_du_47_muc_dung_phan_bo_cua_bang_goc() -> None:
    assert set(TC._STROBE_EPIC) == set(TC._STROBE_EPIC_CHU_DE) and len(TC._STROBE_EPIC) == 47
    mien = Counter(int(re.match(r"\d+", m).group()) for m in TC._STROBE_EPIC)
    # 15 miền của STROBE + tiểu miền mới 23; theo phần bài: 1 · 2 · 1 · 25 · 6 · 7 · 5
    assert sorted(mien) == [1, 2, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 16, 19, 21, 23]
    assert mien[1] == 3 and mien[2] == 1 and sum(mien[i] for i in (4, 5, 6, 7, 8, 10, 11, 12)) == 25
    assert sum(mien[i] for i in (14, 15, 16)) == 6 and mien[19] + mien[21] == 7 and mien[23] == 5


def test_moi_muc_do_duoc_o_de_cuong_hoac_bai_bao() -> None:
    dc = {m.ma: m for m in K.danh_sach_muc(EPIC, "cross_sectional")}
    bt = {m.ma: m for m in TB.danh_sach_muc_ban_thao(EPIC, "cross_sectional")}
    assert len(dc) == len(bt) == 47
    assert {ma for ma, m in dc.items() if m.muc_do == "bao_cao"} == {"1.1", "1.2", "1.3"}
    assert all(m.yeu_to for ma, m in dc.items() if m.muc_do != "bao_cao")
    assert all(m.yeu_to for m in bt.values())
    assert EPIC in K.NGUON_CHUAN and "42475690" in K.NGUON_CHUAN[EPIC] and "42636454" in K.NGUON_CHUAN[EPIC]


def test_bai_bao_doi_so_that_o_ket_qua() -> None:
    muc = {m.ma: m for m in TB.danh_sach_muc_ban_thao(EPIC, "cross_sectional")}

    def do(kq: str) -> dict:
        md = "\n\n".join(["# Tỷ lệ hiện mắc bệnh thận mạn", "## TÓM TẮT",
                          "Mục tiêu: Xác định tỷ lệ hiện mắc bệnh thận mạn.", "## ĐẶT VẤN ĐỀ", "Bối cảnh.",
                          "## ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU", "Nghiên cứu cắt ngang mô tả.", "## KẾT QUẢ", kq,
                          "## BÀN LUẬN", "Bàn luận."]) + "\n"
        r = TB.doi_chieu_ban_thao(md, "cross_sectional", co_so_lieu=True)
        return {x.ma: x.trang_thai for x in r["ket_qua"] if x.chuan == EPIC}

    co = do("Tỷ lệ hiện mắc bệnh thận mạn là 30,0% (120/400; KTC 95%: 25,6–34,7).")
    khong = do("Tỷ lệ hiện mắc bệnh thận mạn cao hơn nghiên cứu trước.")
    assert co["16.1"] == co["16.2"] == "dat"
    assert khong["16.1"] == khong["16.2"] == "canh_bao"
    assert muc["16.1"].ly_do_khong_chan.startswith(f"đợt chuẩn {DOT_EPIC}")


@pytest.mark.parametrize("ma,dat,thieu", [
    ("5.1", "Bệnh viện được chọn vì là tuyến cuối, tiếp nhận người bệnh đái tháo đường của khu vực.",
     "Nghiên cứu tiến hành tại Khoa Khám bệnh."),
    ("8.1", "Xét nghiệm creatinin được nội kiểm hằng ngày và ngoại kiểm theo ISO 15189.",
     "Kiểm định độ tin cậy bằng Cronbach alpha không thuộc phạm vi nghiên cứu."),
])
def test_tieu_chi_phan_biet_du_va_thieu(ma: str, dat: str, thieu: str) -> None:
    def tt(van: str) -> str:
        r = K.doi_chieu(_dc("Xác định tỷ lệ hiện mắc bệnh thận mạn.",
                            "### Địa điểm nghiên cứu\n\n" + van + "\n\n### Công cụ và phương pháp đo lường\n\n" + van),
                        "cross_sectional")
        return next(x.trang_thai for x in r["ket_qua"] if x.chuan == EPIC and x.ma == ma)
    assert tt(dat) == "dat" and tt(thieu) == "canh_bao"


# ───────────────────────────── mức chặn theo đợt chuẩn ─────────────────────────────
def _epic_o(dong: list) -> list:
    return [d for d in dong if EPIC in d]


def test_dot_du_thao_chi_canh_bao_kem_ma_dot() -> None:
    so = DC.doc_so()
    if DC.tim_dot(so, DOT_EPIC)["trang_thai"] != "du_thao":
        pytest.skip("đợt đã được bác sĩ duyệt — nhánh dự thảo kiểm ở test_theo_trang_thai_dot")
    assert not _epic_o(K.loi_k17(TY_LE, "cross_sectional"))
    canh = _epic_o(K.canh_bao_k17(TY_LE, "cross_sectional"))
    assert canh and all(DOT_EPIC in d and "không tính là đạt]" in d for d in canh)
    assert all("chưa đối chiếu bảng gốc" not in d for d in canh)


@pytest.mark.parametrize("kieu", ["hieu_luc", "da_xu_ly", "mat_dot", "hong"])
def test_theo_trang_thai_dot_thi_chan(kieu: str, tmp_path: Path, monkeypatch) -> None:
    _so_dot(tmp_path, monkeypatch, trang_thai=kieu if kieu in ("hieu_luc", "da_xu_ly") else None,
            bo=DOT_EPIC if kieu == "mat_dot" else "", hong=kieu == "hong")
    assert K.cho_dot_chuan(EPIC) == ""
    assert _epic_o(K.loi_k17(TY_LE, "cross_sectional")), kieu
    assert not _epic_o(K.canh_bao_k17(TY_LE, "cross_sectional"))
    assert all(m.chan for m in TB.danh_sach_muc_ban_thao(EPIC, "cross_sectional"))


def test_chuan_ngoai_dot_khong_bi_anh_huong() -> None:
    assert K.cho_dot_chuan("STROBE 2007") == "" and set(K.CHUAN_THEO_DOT) == {EPIC}
    assert all(m.chan for m in K.danh_sach_muc("STROBE 2007", "cross_sectional"))


def test_so_dot_hai_dot_moi_khop_ham_do() -> None:
    so = DC.doc_so()
    for ma, cong, mo_dun, ham in ((DOT_EPIC, ["G1", "G7"], "kiem_chuan_de_cuong_theo_muc", "do_tac_dong_strobe_epic"),
                                  (DOT_PL, ["G2", "G5"], "can_cu_dao_duc", "do_tac_dong_van_ban_moi")):
        d = DC.tim_dot(so, ma)
        assert d["cong"] == cong and d["phep_do"] == {"mo_dun": mo_dun, "ham": ham}
        assert callable(DC._ham_do(d["phep_do"]))
        if "bác sĩ duyệt nguyên văn" not in d["duyet"]:
            assert d["trang_thai"] == "du_thao" and d["hieu_luc"] is None


# ───────────────────────────── ma trận tám nguyên tắc ─────────────────────────────
def _de_tai(tmp_path: Path, md: str, study: str = "ZZ-EPIC") -> Path:
    out = tmp_path / study
    out.mkdir(parents=True, exist_ok=True)
    (out / f"DE_CUONG_NOP_HOI_DONG_{study}.md").write_text(md, encoding="utf-8", newline="\n")
    (out / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": "cross_sectional"}}}),
                                         encoding="utf-8", newline="\n")
    return out


def test_ma_tran_bo_qua_dot_du_thao_va_do_du_khi_hieu_luc(tmp_path: Path, monkeypatch) -> None:
    out = _de_tai(tmp_path, TY_LE)
    _so_dot(tmp_path, monkeypatch)
    if K.cho_dot_chuan(EPIC):
        o = TNT.do_k17(TNT.NguCanh(out, "ZZ-EPIC"))
        assert o and not [x for x in o if EPIC in x.ma]
    _so_dot(tmp_path, monkeypatch, trang_thai="hieu_luc")
    o = [x for x in TNT.do_k17(TNT.NguCanh(out, "ZZ-EPIC")) if EPIC in x.ma]
    assert o and any(x.trang_thai == TNT.DO for x in o)  # mục thiếu thành ô đỏ, không vỡ bộ đo


# ───────────────────────────── phép đo tác động ─────────────────────────────
def test_phep_do_epic_chi_doc_va_khong_bao_gio_khong_dat(tmp_path: Path) -> None:
    out = _de_tai(tmp_path, TY_LE)
    truoc = {p.name: p.read_bytes() for p in out.iterdir()}
    r = K.do_tac_dong_strobe_epic("ZZ-EPIC", "G1", out, "v1")
    assert r["ket"] == "CHUA_DO" and any("mục 5.1" in x for x in r["chi_tiet"])
    assert {p.name: p.read_bytes() for p in out.iterdir()} == truoc
    assert K.do_tac_dong_strobe_epic("ZZ-EPIC", "G7", out, "v1")["ket"] == "CHUA_DO"
    assert K.do_tac_dong_strobe_epic("KHONG-CO", "G1", out, "v1")["ket"] == "CHUA_DO"
    khac = _de_tai(tmp_path, _dc("Xác định tỷ lệ hài lòng của người bệnh."), "ZZ-HL")
    assert K.do_tac_dong_strobe_epic("ZZ-HL", "G1", khac, "v1")["ket"] == "DAT"


# ───────────────────────────── sổ quy chuẩn ─────────────────────────────
def test_so_quy_chuan_co_du_ba_muc_doc_tu_ban_goc() -> None:
    so = {c["ma"]: c for c in json.loads((BASE / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))["chuan"]}
    luat, nd, epic = so["LUAT-54-2026"], so["ND-330-2026"], so["STROBE-EPIC-2026"]
    assert "01/03/2027" in luat["phien_ban"] and {"3", "7.1"} <= set(luat["dieu_khoan"])
    assert any("KHÔNG sửa Điều 69" in x for x in luat["luu_y_ap_dung"])
    assert "19/08/2026" in nd["phien_ban"] and nd["ap_dung_cong"] == ["G2", "G5"]
    assert {"42475690", "42636454"} == set(epic["pmid"]) and epic["ap_dung_cong"] == ["G1", "G7"]
    assert any("ĐÍNH CHÍNH" in x for x in epic["luu_y_ap_dung"])
    for c in (luat, nd):
        assert "chinhphu.vn" in c["can_cu_ra_soat"] and c["bac_uu_tien"] == 1
    assert "PMC13571762" in epic["can_cu_ra_soat"]


def test_ten_strobe_epic_doc_thanh_mot_chuan() -> None:
    for dong in ("STROBE-EPIC 2026", "strobe-epic".upper(), "STROBE–EPIC"):
        assert SK.chuan_trong_dong(dong) == ["STROBE-EPIC"], dong
    assert SK.chuan_bao_cao_de_tai("cross_sectional", {"reporting_extensions": ["strobe-epic"]})["mo_rong"] == [
        "STROBE-EPIC"]


# ───────────────────────────── pháp lý: Luật 54/2026 ─────────────────────────────
KBCB = "Hồ sơ bệnh án được khai thác theo khoản 3 Điều 69 Luật Khám bệnh, chữa bệnh số 15/2023/QH15."


def _luat(ds: list) -> list:
    return [d for d in ds if "54/2026" in d or "bị sửa đổi từ 01/03/2027" in d]


@pytest.mark.parametrize("moc,co", [("02/2027", False), ("28/02/2027", False), ("03/2027", True), ("01/03/2027", True),
                                    ("tháng 5 năm 2027", True), ("12/2026", False)])
def test_moc_hieu_luc_luat_54(moc: str, co: bool) -> None:
    assert bool(_luat(CC.canh_bao_van_ban_moi(f"{KBCB} Kết thúc thu thập {moc}."))) is co


def test_dan_dung_luat_54_thi_het_canh_bao_va_moc_som_nhat() -> None:
    vb = f"{KBCB} Nghiệm thu 12/2028; bắt đầu thu thập 05/2027."
    assert "có mốc 05/2027" in _luat(CC.canh_bao_van_ban_moi(vb))[0]
    assert not _luat(CC.canh_bao_van_ban_moi(vb + " " + CC.CAN_CU_LUAT_KBCB_TU_01_03_2027))
    assert not _luat(CC.canh_bao_van_ban_moi("Thu thập 05/2027, không dẫn luật khám chữa bệnh."))


def test_dan_dieu_bi_sua_thi_nhac_doc_lai_dieu_69_thi_khong() -> None:
    vb = f"Theo Điều 94 Luật Khám bệnh, chữa bệnh số 15/2023/QH15. {KBCB} Thu thập 05/2027. "
    vb += CC.CAN_CU_LUAT_KBCB_TU_01_03_2027
    dong = _luat(CC.canh_bao_van_ban_moi(vb))
    assert len(dong) == 1 and dong[0].startswith("Điều 94")
    assert "69" not in CC.DIEU_KBCB_BI_SUA and len(CC.DIEU_KBCB_BI_SUA) == 12


# ───────────────────────────── pháp lý: Nghị định 330/2026 ─────────────────────────────
DU = {
    "tac_dong": "Hồ sơ đánh giá tác động xử lý dữ liệu cá nhân được gửi cơ quan chuyên trách trong 60 ngày.",
    "tai_nhan_dang": "Nhóm nghiên cứu cam kết không tái nhận dạng người bệnh.",
    "vi_pham_72_gio": "Khi có sự cố, chủ nhiệm thông báo cho cơ quan chuyên trách trong 72 giờ.",
    "rut_dong_y": "Khi người tham gia rút đồng ý, dữ liệu được xoá trong 15 ngày.",
    "quyen_xem_sua": "Người tham gia gửi yêu cầu xem hoặc chỉnh sửa dữ liệu, được trả lời trong 10 ngày.",
    "quyen_xoa": "Người tham gia gửi yêu cầu xoá dữ liệu tới phòng đầu mối, được thực hiện trong 20 ngày.",
    "kiem_tra_dinh_ky": "Nhật ký truy cập được kiểm tra hằng tháng.",
    "tiep_nhan_phan_anh": "Phòng Kế hoạch tổng hợp tiếp nhận phản ánh của người bệnh.",
    "danh_gia_rui_ro": "Đánh giá rủi ro khi xử lý dữ liệu nêu ở Bảng 2.",
    "can_cu_mien": "Căn cứ Điều 19 Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15.",
}
NEN = {"dong_thuan": "Người tham gia ký phiếu đồng thuận; dữ liệu được mã hoá.",
       "mien": "Đề tài xin miễn lấy đồng thuận; dữ liệu bệnh án được mã hoá."}


@pytest.mark.parametrize("kieu", ["dong_thuan", "mien"])
def test_tung_noi_dung_nd_330_thieu_la_canh_bao_dung_cho(kieu: str) -> None:
    ap = [m for m, *_, khi in CC.NOI_DUNG_THEO_ND_330 if khi in ("", kieu)]
    assert {m for m, *_ in CC.NOI_DUNG_THEO_ND_330} == set(DU)
    assert len(ap) == {"dong_thuan": 6, "mien": 7}[kieu]
    du = "\n\n".join([NEN[kieu], *(DU[m] for m in ap)])
    assert CC.canh_bao_van_ban_moi(du) == []
    nd = {m: (noi, can_cu) for m, noi, can_cu, *_ in CC.NOI_DUNG_THEO_ND_330}
    for bo in ap:
        thieu = CC.canh_bao_van_ban_moi("\n\n".join([NEN[kieu], *(DU[m] for m in ap if m != bo)]))
        assert thieu == [f"chưa nêu {nd[bo][0]} — {nd[bo][1]}"], bo


@pytest.mark.parametrize("ma,van", [
    ("vi_pham_72_gio", "Vi phạm dữ liệu được thông báo theo Điều 23 Luật Bảo vệ dữ liệu cá nhân."),
    ("tac_dong", "Đánh giá tác động xử lý dữ liệu: pháp chế xác nhận đề tài không phải lập."),
])
def test_cach_neu_khac_van_nhan(ma: str, van: str) -> None:
    ap = [m for m, *_, khi in CC.NOI_DUNG_THEO_ND_330 if khi in ("", "mien") and m != ma]
    assert CC.canh_bao_van_ban_moi("\n\n".join([NEN["mien"], van, *(DU[m] for m in ap)])) == []


@pytest.mark.parametrize("van", [
    "Phòng phản hồi trong 02 ngày làm việc và xóa trong 20 ngày, kể từ ngày nhận được yêu cầu.",
    "Phòng phản hồi trong 02 ngày làm việc và xoá trong 20 ngày, kể từ ngày nhận yêu cầu.",
])
def test_chi_neu_quy_trinh_xoa_thi_con_thieu_phan_xem_chinh_sua(van: str) -> None:
    """Đề cương nêu thời hạn xoá ở câu riêng (cách viết của C1a) ⇒ nhận phần xoá, vẫn báo phần xem, chỉnh sửa."""
    ap = [m for m, *_, khi in CC.NOI_DUNG_THEO_ND_330 if khi in ("", "dong_thuan") and not m.startswith("quyen_")]
    ra = CC.canh_bao_van_ban_moi("\n\n".join([NEN["dong_thuan"], van, *(DU[m] for m in ap)]))
    assert len(ra) == 1 and "yêu cầu xem, chỉnh sửa" in ra[0]


def test_yeu_cau_xem_xet_khong_phai_quyen_xem_du_lieu() -> None:
    ap = [m for m, *_, khi in CC.NOI_DUNG_THEO_ND_330 if khi in ("", "dong_thuan") and m != "quyen_xem_sua"]
    van = "Chủ nhiệm đề nghị xem xét sửa đổi đề cương trong 15 ngày."
    ra = CC.canh_bao_van_ban_moi("\n\n".join([NEN["dong_thuan"], van, *(DU[m] for m in ap)]))
    assert len(ra) == 1 and "yêu cầu xem, chỉnh sửa" in ra[0]


def test_rut_dong_y_nhan_ca_hai_cach_dat_dau() -> None:
    ap = [m for m, *_, khi in CC.NOI_DUNG_THEO_ND_330 if khi in ("", "dong_thuan") and m != "rut_dong_y"]
    for cach in ("hủy", "huỷ", "xóa", "xoá"):
        van = f"Khi người tham gia rút lại đồng ý, phiếu được {cach}."
        assert CC.canh_bao_van_ban_moi("\n\n".join([NEN["dong_thuan"], van, *(DU[m] for m in ap)])) == []


def test_danh_gia_benh_dinh_ky_khong_phai_kiem_tra_tuan_thu() -> None:
    ap = [m for m, *_, khi in CC.NOI_DUNG_THEO_ND_330 if khi in ("", "mien") and m != "kiem_tra_dinh_ky"]
    kdigo = "KDIGO khuyến cáo đánh giá định kỳ chức năng thận dựa trên dữ liệu thu thập."
    ra = CC.canh_bao_van_ban_moi("\n\n".join([NEN["mien"], kdigo, *(DU[m] for m in ap)]))
    assert len(ra) == 1 and "kiểm tra, đánh giá định kỳ" in ra[0]


def test_cho_phep_tai_nhan_dang_khong_phai_cam_ket() -> None:
    ap = [m for m, *_, khi in CC.NOI_DUNG_THEO_ND_330 if khi in ("", "mien") and m != "tai_nhan_dang"]
    cho = "Bảng khoá mã cho phép tái nhận dạng người bệnh khi cần liên hệ."
    ra = CC.canh_bao_van_ban_moi("\n\n".join([NEN["mien"], cho, *(DU[m] for m in ap)]))
    assert len(ra) == 1 and "không tái nhận dạng" in ra[0]


def test_khong_xu_ly_du_lieu_ca_nhan_thi_khong_canh_bao_nd_330() -> None:
    assert CC.canh_bao_van_ban_moi("Tổng quan hệ thống các nghiên cứu đã công bố.") == []


def test_can_cu_nam_trong_dieu_khoan_cua_so() -> None:
    """Mỗi điều khoản dẫn ở danh sách rà đều có trong sổ quy chuẩn (hai chiều do Q3 của `lop_quy_chuan.py` giữ)."""
    so = {c["ma"]: c for c in json.loads((BASE / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))["chuan"]}
    dieu = {x.split(".")[0] for x in so["ND-330-2026"]["dieu_khoan"]}
    dan = {d for *_, can_cu, _m, _k in CC.NOI_DUNG_THEO_ND_330 for d in re.findall(r"Điều (\d+)", can_cu)}
    assert dan == {"44", "45", "47", "51", "54", "55"} and dan <= dieu


def test_phap_ly_chi_canh_bao_khong_doi_ma_thoat(tmp_path: Path, monkeypatch, capsys) -> None:
    out = _de_tai(tmp_path / "exports", f"{KBCB} {NEN['mien']} Thu thập 05/2027.", "ZZ-PL")
    ds = KNH.canh_bao_phap_ly(out, "ZZ-PL")
    assert ds and all(d.startswith("Pháp lý: ") for d in ds)
    assert KNH.canh_bao_phap_ly(out, "KHONG-CO") == []
    monkeypatch.setattr(KNH, "BASE", tmp_path)
    for ten in ("canh_bao_k20_k21", "canh_bao_k17"):
        monkeypatch.setattr(KNH, ten, lambda *_a, **_k: [])
    monkeypatch.setattr(KNH, "kiem", lambda *_a, **_k: [])
    for ten in ("cho_qua_muc_tieu", "cho_qua_dat_van_de"):
        monkeypatch.setattr(KNH, ten, lambda *_a, **_k: None)
    assert KNH.main(["--study", "ZZ-PL"]) == 0
    assert "⚠ Pháp lý: " in capsys.readouterr().out


def test_phep_do_phap_ly(tmp_path: Path) -> None:
    out = _de_tai(tmp_path, f"{KBCB} {NEN['mien']} Thu thập 05/2027.", "ZZ-PL")
    r = CC.do_tac_dong_van_ban_moi("ZZ-PL", "G2", out, "v1")
    assert r["ket"] == "CHUA_DO" and any("54/2026" in x for x in r["chi_tiet"])
    assert CC.do_tac_dong_van_ban_moi("KHONG-CO", "G2", out, "v1")["ket"] == "CHUA_DO"
    ap = [m for m, *_, khi in CC.NOI_DUNG_THEO_ND_330 if khi in ("", "mien")]
    du = _de_tai(tmp_path, "\n\n".join([NEN["mien"], *(DU[m] for m in ap)]), "ZZ-DU")
    assert CC.do_tac_dong_van_ban_moi("ZZ-DU", "G5", du, "v1")["ket"] == "DAT"


def test_goi_ky_mang_canh_bao_phap_ly(monkeypatch, tmp_path: Path) -> None:
    import dung_goi_ky as G  # noqa: PLC0415
    import so_doc_de_cuong as SDD  # noqa: PLC0415

    monkeypatch.setattr(KNH, "kiem", lambda *_a, **_k: [])
    monkeypatch.setattr(KNH, "canh_bao_k20_k21", lambda *_a, **_k: [])
    monkeypatch.setattr(KNH, "canh_bao_k17", lambda *_a, **_k: [])
    monkeypatch.setattr(KNH, "canh_bao_phap_ly", lambda *_a, **_k: ["Pháp lý: dòng thử"])
    monkeypatch.setattr(G, "phai_sinh_cho_ky", lambda *_a, **_k: {"loi": [], "cho_ky": []})
    monkeypatch.setattr(SDD, "trang_thai", lambda *_a, **_k: {})
    ctx = type("Ctx", (), {"out_dir": tmp_path, "study": "ZZ"})()
    assert "Pháp lý: dòng thử" in json.dumps(G.khau_kiem_de_cuong(ctx), ensure_ascii=False)
