"""Chốt TRƯỚC khoá cho hai cơ chế mở khoá còn hở vòng (20/12/2026) — chỉ tiêu bác sĩ 03/12/2026 «0 lần mở khoá cổng do
lỗi hệ thống».

Đo 20/12/2026 (`so_khoa.py hieu-luc`, cây chính): 🔴 — 17 lần mở do lỗi hệ thống sau mốc, 7 chưa đóng vòng:
  · LH-01 (6 lần, CAPA-20261216-01): C1a G0/G1 13:15Z 16/12 mở lại vì bản ghi nguồn G0 neo «quần thể» vào CÂU MỤC TIÊU
    (doi:10.51298/vmj.v540i1.10302) mà tiêu chuẩn chọn của toàn văn chỉ nhận người bệnh có ≥ 1 chỉ định cận lâm sàng —
    quần thể con; chốt nội dung G0 (#677) không kiểm câu neo quần thể là câu gì ⇒ biện pháp N5 của `doi_chieu_nguon_g0`.
    Sáu lần 06:57Z là do chính #677 phát hiện, mốc #677 (gộp 08:56:12Z) trước đó bị rơi khi giải xung đột ⇒ ghi lại.
  · LH-03 (1 lần, CAPA-20261219-01): BTM G3 mở lại 19/12 02:30Z vì quyết định 23/11 «bệnh viện chưa có REDCap» không tới
    bảng bộ biến («nhập vào một dự án REDCap riêng») ⇒ biện pháp `lan_quyet_dinh` + sổ
    `config/quyet_dinh_moi_de_tai.json` gộp vào trục nhất quán của `chuan_khoa` (khoá bị từ chối khi nội dung khoá còn
    câu trái quyết định).
Fixture dựng từ CÂU NEO NGUYÊN VĂN của bản ghi nguồn thật (không chép toàn văn); ngoại tuyến, không ghi ngoài tmp_path.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import chuan_khoa as CK  # noqa: E402
import doi_chieu_nguon_g0 as D  # noqa: E402
import lan_quyet_dinh as L  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402

sys.path.insert(0, str(ROOT / "tests"))
import ho_tro_nam_truc_20261210 as NT5  # noqa: E402

ST = "de-tai-lh01-lh03"
DOI_VMJ = "10.51298/vmj.v540i1.10302"
KHOA_VMJ = f"doi:{DOI_VMJ}"
# câu neo nguyên văn của bản ghi nguồn C1a (exports/…/nguon_g0) — bản ghi cũ neo quần thể vào câu MỤC TIÊU
MUC_TIEU = "Phân tích một số yếu tố liên quan đến sự hài lòng của người bệnh khám bệnh Yêu cầu tại Khoa Khám bệnh"
TIEU_CHUAN = "có thực hiện ít nhất 1 chỉ định cận lâm sàng (CLS) và đồng ý tham gia nghiên cứu"
LOAI_TRU = "Không có chỉ định thực hiện CLS"
KET_QUA = "Tỷ lệ hài lòng chung của người bệnh khám yêu cầu là 90,2%"
CO_MAU = "Cỡ mẫu được tính theo công thức ước lượng 1 tỷ lệ với kết quả n = 309"
TOAN_VAN = (f"Mục tiêu: {MUC_TIEU}. {CO_MAU}. Tiêu chuẩn lựa chọn: người bệnh {TIEU_CHUAN}. "
            f"Tiêu chuẩn loại trừ: {LOAI_TRU}. Kết quả: {KET_QUA}.")


@pytest.fixture(autouse=True)
def _van_thuan(monkeypatch):
    """Toàn văn fixture là chữ thuần — bộ đọc PDF thật có test riêng ở test_doi_chieu_nguon_g0_20261216."""
    monkeypatch.setattr(D, "_doc_van", lambda p: Path(p).read_text(encoding="utf-8"))


def _ghi(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


def _ban_ghi(quan_the: str, neo_qt, *, nguon_qt: str = "toan_van") -> dict:
    neo = [{"nguon": "toan_van", "trich": CO_MAU, "ung_ho": ["co_mau"]},
           {"nguon": "toan_van", "trich": KET_QUA, "ung_ho": ["khai_niem"]}]
    neo += [{"nguon": nguon_qt, "trich": x, "ung_ho": ["quan_the"]} for x in neo_qt]
    return {"thuc_nghiem": True, "doi_tuong_do": "nguoi_benh", "khai_niem": "phu", "quan_the": quan_the,
            "cach_do": ["phong_van"], "co_mau": {"tong": 309}, "cap_so": [], "neo": neo, "ghi_chu": "fixture"}


def _dung_g0(tmp: Path, rec: dict, *, lien_quan: str = "truc_tiep", toan_van: str = TOAN_VAN,
             tom_tat: str = "") -> Path:
    out = tmp / ST
    bang = {n: [] for n in D.NHOM_BANG}
    bang["nguon_bo_sung"].append({"doi": DOI_VMJ, "lien_quan": lien_quan, "thiet_ke_that": "Cắt ngang",
                                  "tom_tat": "Hài lòng người bệnh khám yêu cầu", "ly_do": "kết cục phụ"})
    _ghi(D.tep_bang(out, ST), bang)
    _ghi(D.tep_so(out, ST), {"schema": D.SCHEMA_SO, "study": ST, "ban_ghi": {KHOA_VMJ: rec}})
    ban = {}
    if tom_tat:
        v = {"title": "Hài lòng người bệnh khám yêu cầu", "abstract": tom_tat, "publication_types": []}
        v["sha256"] = hashlib.sha256(D.van_tom_tat(v).encode("utf-8")).hexdigest()
        ban[KHOA_VMJ] = v
    _ghi(D.tep_tom_tat(out, ST), {"schema": D.SCHEMA_TOM_TAT, "study": ST, "ban": ban})
    if toan_van:
        p = out / "toan_van_trong_nuoc" / f"DOI-{DOI_VMJ.replace('/', '_')}.pdf"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(toan_van, encoding="utf-8", newline="\n")
    return out


def _n5(kq) -> list:
    return [x for h in kq["hang"] for x in h["chua_do"] if x.startswith("N5 ")]


# ── LH-01 · N5: câu neo quần thể của nhãn «trực tiếp» phải là câu tiêu chuẩn chọn/loại trừ ─────────────────────────
def test_n5_phat_lai_ban_ghi_cu_vmj_thi_g0_khong_duoc_khoa(tmp_path):
    """Bản ghi TRƯỚC 16/12 13:15Z: quần thể «cùng», câu neo là câu mục tiêu ⇒ N5 ⚪ ⇒ chuẩn khoá G0 không DAT ⇒
    `so_khoa chup` từ chối — lần mở lại C1a G0/G1 lúc 13:15Z lẽ ra không xảy ra."""
    out = _dung_g0(tmp_path, _ban_ghi("cung", [MUC_TIEU]))
    kq = D.doi_chieu(ST, out)
    assert kq["ket"] == D.CHUA_DO_KET and D.MA_THOAT[kq["ket"]] == 2
    n5 = _n5(kq)
    assert len(n5) == 1 and KHOA_VMJ in n5[0]
    assert "chỉ định cận lâm sàng" in n5[0], "gợi ý phải chỉ ra câu tiêu chuẩn chọn có trong toàn văn"
    lech, chua = D.muc_chan(ST, "G0", out)
    td = CK.gop_doi_chieu_nguon(CK._truc(), lech, chua)
    assert td["ket"] == CK.CHUA_DO and any("N5" in x for x in td["chua_do"])


def test_n5_ban_ghi_neo_tieu_chuan_lo_ra_lech_nhan(tmp_path):
    """Bản ghi đã sửa (neo tiêu chuẩn chọn + loại trừ ⇒ quần thể con ⇒ «gián tiếp»), bảng còn «trực tiếp» ⇒ N1 🔴."""
    out = _dung_g0(tmp_path, _ban_ghi("con", [MUC_TIEU, TIEU_CHUAN, LOAI_TRU]))
    kq = D.doi_chieu(ST, out)
    assert kq["ket"] == D.KHONG_DAT and not _n5(kq)
    assert any(x.startswith("N1 ") for h in kq["hang"] for x in h["lech"])


def test_n5_dat_khi_cau_neo_quan_the_la_tieu_chuan(tmp_path):
    van = (f"Mục tiêu: {MUC_TIEU}. Tiêu chuẩn lựa chọn: người bệnh từ 18 tuổi trở lên đến khám và đồng ý tham gia "
           f"nghiên cứu. {CO_MAU}. {KET_QUA}.")
    rec = _ban_ghi("cung", ["người bệnh từ 18 tuổi trở lên đến khám và đồng ý tham gia nghiên cứu"])
    kq = D.doi_chieu(ST, _dung_g0(tmp_path, rec, toan_van=van))
    assert kq["ket"] == D.DAT and not _n5(kq)


def test_n5_nguon_khong_neu_tieu_chuan_thi_cau_mo_ta_mau_la_du(tmp_path):
    """Ngoại lệ duy nhất: văn nguồn không có câu tiêu chuẩn nào (máy tự quét) ⇒ câu mô tả mẫu là căn cứ tốt nhất."""
    mau = "Khảo sát 309 người bệnh khám dịch vụ yêu cầu tại Khoa Khám bệnh"
    van = f"{mau}. {CO_MAU}. {KET_QUA}."
    kq = D.doi_chieu(ST, _dung_g0(tmp_path, _ban_ghi("cung", [mau]), toan_van=van))
    assert kq["ket"] == D.DAT and not _n5(kq)


def test_n5_toan_van_duoc_phep_thi_neo_tieu_chuan_tu_tom_tat_khong_du(tmp_path):
    tt = f"Đối tượng: người bệnh {TIEU_CHUAN}."
    rec = _ban_ghi("cung", [TIEU_CHUAN], nguon_qt="tom_tat")
    kq = D.doi_chieu(ST, _dung_g0(tmp_path, rec, tom_tat=tt))
    assert kq["ket"] == D.CHUA_DO_KET and len(_n5(kq)) == 1 and "từ toàn văn" in _n5(kq)[0]


def test_n5_khong_ap_khi_nhan_suy_gian_tiep(tmp_path):
    kq = D.doi_chieu(ST, _dung_g0(tmp_path, _ban_ghi("con", [MUC_TIEU]), lien_quan="gian_tiep"))
    assert kq["ket"] == D.DAT and not _n5(kq)


@pytest.mark.parametrize("cau", [
    "The researchers included data from participants older than 18 years of age.",
    "Eligible participants included all outpatients who had completed the clinical examination process.",
    "The criteria for inclusion in this study were as follows: (1) those who were patients;",
    "Patients aged 18 years and above who attended any OPD specialty during the study period.",
    "Các tiêu chí lựa chọn đối tượng bao gồm: Người bệnh có đủ năng lực hành vi và đồng ý tham gia khảo sát;",
    "Tiêu chuẩn lựa chọn: Đủ 18 tuổi, hệ dân sự, đủ nhận thức tham gia nghiên cứu.",
    "Tiêu chuẩn loại trừ: Thai kỳ, bệnh cấp cứu, không đồng ý tham gia.",
    TIEU_CHUAN,
])
def test_mau_tieu_chuan_nhan_cau_tieu_chuan_that(cau):
    assert D.TIEU_CHUAN_CHON.search(cau)


@pytest.mark.parametrize("cau", [
    MUC_TIEU,
    "The participants aged between 30 and 39 accounted for the lowest proportion, 25.9%.",
    "In Vietnam, the Ministry of Health issued the hospital quality criteria for measuring patient satisfaction.",
    "The studied individuals signed the informed consent form.",
    "This was explained by the fact that specialized physicians were recruited in the clinic.",
    "eGFR và UACR theo tiêu chuẩn chẩn đoán bệnh thận mạn theo tiêu chuẩn KDIGO.",
    "Nghiên cứu cắt ngang, chọn mẫu thuận tiện, đối tượng nghiên cứu là người bệnh ngoại trú.",
])
def test_mau_tieu_chuan_khong_nhan_cau_muc_tieu_ket_qua(cau):
    assert not D.TIEU_CHUAN_CHON.search(cau)


def test_kiem_n5_don_vi():
    neo_mt = [{"nguon": "toan_van", "trich": MUC_TIEU, "ung_ho": ["quan_the"]}]
    neo_tc = [{"nguon": "toan_van", "trich": TIEU_CHUAN, "ung_ho": ["quan_the"]}]
    assert D.kiem_n5(neo_tc, True, [TOAN_VAN]) is None
    assert D.kiem_n5(neo_mt, True, [TOAN_VAN]) is not None
    assert D.kiem_n5(neo_mt, True, ["Không có câu nào về đối tượng."]) is None
    assert D.kiem_n5([], True, ["Không có câu nào về đối tượng."]) is not None, "không có câu neo quần thể ⇒ ⚪"
    assert D.kiem_n5([dict(neo_tc[0], nguon="tom_tat")], False, [TOAN_VAN]) is None


# ── LH-03 · Q1: nội dung khoá không còn câu trái quyết định áp mọi đề tài ─────────────────────────────────────────
G3_V2 = "| `nguoi_trich` | Người trích — Bản trích lại 10% nhập vào một dự án REDCap riêng dùng chung từ điển này |"
G3_V3 = "| `nguoi_trich` | Người trích — Bản trích lại 10% nhập vào kho nhập liệu riêng dùng chung từ điển này |"
# ── đợt chuẩn: mỗi đợt đo ĐÚNG luật của nó (N5 có đợt riêng, đợt nội dung G0 đã duyệt giữ nguyên phép đo) ────────
def _luu_g0(out: Path, so: int = 7) -> str:
    """Chép bảng G0 sống vào bản lưu bất biến vN (nơi phép đo đợt chuẩn đọc nội dung ĐÃ KHOÁ)."""
    dich = D.tep_bang(out, ST, f"v{so}")
    dich.parent.mkdir(parents=True, exist_ok=True)
    dich.write_text(D.tep_bang(out, ST).read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    return f"v{so}"


def test_dot_noi_dung_g0_da_duyet_khong_bi_n5_doi_ket_qua(tmp_path):
    """DC-20261216-G0-NOI-DUNG đã duyệt trước N5 ⇒ phép đo của nó KHÔNG được tự nhận luật N5 (đổi luật một đợt đã
    duyệt là việc của bác sĩ). Bản ghi cũ vmj: đợt cũ ra DAT, đợt N5 ra CHUA_DO."""
    out = _dung_g0(tmp_path, _ban_ghi("cung", [MUC_TIEU]))
    bl = _luu_g0(out)
    assert D.do_tac_dong(ST, "G0", out, bl)["ket"] == D.DAT
    n5 = D.do_tac_dong_n5(ST, "G0", out, bl)
    assert n5["ket"] == D.CHUA_DO_KET and any(KHOA_VMJ in x and x.startswith("N5 ") for x in n5["chi_tiet"])


def test_dot_n5_dat_khi_neo_tieu_chuan_va_khong_ap_cong_khac(tmp_path):
    van = (f"Mục tiêu: {MUC_TIEU}. Tiêu chuẩn lựa chọn: người bệnh từ 18 tuổi trở lên đến khám và đồng ý tham gia "
           f"nghiên cứu. {CO_MAU}. {KET_QUA}.")
    rec = _ban_ghi("cung", ["người bệnh từ 18 tuổi trở lên đến khám và đồng ý tham gia nghiên cứu"])
    out = _dung_g0(tmp_path, rec, toan_van=van)
    assert D.do_tac_dong_n5(ST, "G0", out, _luu_g0(out))["ket"] == D.DAT
    assert D.do_tac_dong_n5(ST, "G1", out, "v1")["ket"] == D.CHUA_DO_KET
    # Đo NỘI DUNG ĐÃ KHOÁ: bản lưu không có ⇒ chưa đo, dù bảng sống đạt (không lấy bảng sống thay bản lưu).
    assert D.do_tac_dong_n5(ST, "G0", out, "v99")["ket"] == D.CHUA_DO_KET


def test_dot_n5_hang_truc_tiep_chua_cham_duoc_khong_xanh_gia(tmp_path):
    """Hàng «trực tiếp» chưa có bản ghi nguồn ⇒ N5 chưa chấm được ⇒ CHUA_DO, không DAT; bản lưu thiếu ⇒ CHUA_DO."""
    out = _dung_g0(tmp_path, _ban_ghi("cung", [MUC_TIEU]))
    _ghi(D.tep_so(out, ST), {"schema": D.SCHEMA_SO, "study": ST, "ban_ghi": {}})
    kq = D.do_tac_dong_n5(ST, "G0", out, _luu_g0(out))
    assert kq["ket"] == D.CHUA_DO_KET and any("chưa chấm được" in x for x in kq["chi_tiet"])
    assert D.do_tac_dong_n5(ST, "G0", out, "v99")["ket"] == D.CHUA_DO_KET


def test_dot_lan_quyet_dinh_do_noi_dung_da_khoa(tmp_path):
    out = tmp_path / ST
    _ban_luu(out, "G3", 2, {f"G3_BO_BIEN_SO_{ST}.md": G3_V2})
    _ban_luu(out, "G3", 3, {f"G3_BO_BIEN_SO_{ST}.md": G3_V3})
    v2 = L.do_tac_dong(ST, "G3", out, "v2")
    assert v2["ket"] == L.KHONG_DAT and any("QD-20261123-NHAP-LIEU-CUC-BO" in x for x in v2["chi_tiet"])
    assert L.do_tac_dong(ST, "G3", out, "v3")["ket"] == L.DAT
    assert L.do_tac_dong(ST, "G3", out, "v9")["ket"] == L.CHUA_DO


def test_so_dot_chuan_co_hai_dot_moi_du_thao_va_phep_do_noi_dung():
    import dot_chuan as DC  # noqa: PLC0415

    so = DC.doc_so()
    for ma, mo_dun, ham, cong in (("DC-20261220-G0-N5", "doi_chieu_nguon_g0", "do_tac_dong_n5", ["G0"]),
                                  ("DC-20261220-QD-LAN", "lan_quyet_dinh", "do_tac_dong", list(Q.CONG))):
        d = DC.tim_dot(so, ma)
        assert d["phep_do"] == {"mo_dun": mo_dun, "ham": ham} and d["cong"] == cong
        # Chưa có lời duyệt nguyên văn của bác sĩ ⇒ chỉ là dự thảo, chưa có ngày hiệu lực (không là căn cứ mở khoá).
        if "bác sĩ duyệt" not in d["duyet"]:
            assert d["trang_thai"] == "du_thao" and d["hieu_luc"] is None
    cu = DC.tim_dot(so, "DC-20261216-G0-NOI-DUNG")
    assert cu["phep_do"] == {"mo_dun": "doi_chieu_nguon_g0", "ham": "do_tac_dong"}


G1_V5 = ("| R11 | Người quản lý dữ liệu (chọn hồ sơ trích lại) và nhà phương pháp/thống kê — cả hai khác chủ nhiệm "
         "| Mở |")


def _ban_luu(out: Path, gate: str, so: int, tep: dict, gp=None) -> None:
    tm = K.thu_muc_ban_luu(out / Q.THU_MUC_QMS, gate, so)
    tm.mkdir(parents=True, exist_ok=True)
    for ten, noi in tep.items():
        (tm / ten).write_text(noi, encoding="utf-8", newline="\n")
    if gp is not None:
        (tm / K.TEP_GATE_PARAMS).write_text(json.dumps(gp, ensure_ascii=False), encoding="utf-8", newline="\n")


def test_q1_phat_lai_btm_g3_v2_bi_chan_v3_dat(tmp_path):
    """BTM G3 v2 (khoá 12/12, sau quyết định 23/11) mang «dự án REDCap riêng» ⇒ chặn; v3 (sau CAPA-20261219-01) đạt."""
    out = tmp_path / ST
    _ban_luu(out, "G3", 2, {f"G3_BO_BIEN_SO_{ST}.md": G3_V2})
    _ban_luu(out, "G3", 3, {f"G3_BO_BIEN_SO_{ST}.md": G3_V3})
    v2 = L.quet_khau(ST, "G3", out, ban_luu="v2")
    assert v2["ket"] == L.KHONG_DAT and v2["trai"][0].startswith("QD-20261123-NHAP-LIEU-CUC-BO")
    assert L.quet_khau(ST, "G3", out, ban_luu="v3")["ket"] == L.DAT


def test_q1_phat_lai_btm_g1_v5_phuong_an_b_ca_tep_va_gate_params(tmp_path):
    out = tmp_path / ST
    gp = {"risk_register": [{"chu_nhan": "Người quản lý dữ liệu và nhà phương pháp/thống kê — cả hai khác chủ nhiệm"}]}
    _ban_luu(out, "G1", 5, {f"G1_A13b_RISK_REGISTER_{ST}.md": G1_V5}, gp=gp)
    kq = L.quet_khau(ST, "G1", out, ban_luu="v5")
    assert kq["ket"] == L.KHONG_DAT
    assert {x.split(" · ")[1].split(":")[0] for x in kq["trai"]} == {f"G1/G1_A13b_RISK_REGISTER_{ST}.md",
                                                                     "G1/gate_params.G1"}
    assert all(x.startswith("QD-20261219-PHUONG-AN-B") for x in kq["trai"])


def test_q1_noi_dung_song_va_gate_params_tu_study_meta(tmp_path):
    out = tmp_path / ST
    out.mkdir(parents=True)
    (out / f"G5_A6_DATA_MGMT_{ST}.md").write_text("Báo lỗi trùng ID — hệ thống REDCap tự phát hiện",
                                                  encoding="utf-8", newline="\n")
    _ghi(out / "study_meta.json", {"gate_params": {"G4": {"vai": "thống kê viên độc lập với chủ nhiệm"}}})
    assert L.quet_khau(ST, "G5", out)["ket"] == L.KHONG_DAT
    g4 = L.quet_khau(ST, "G4", out)
    assert g4["ket"] == L.KHONG_DAT and "gate_params.G4" in g4["trai"][0]
    assert L.quet_khau(ST, "G3", out)["ket"] == L.DAT


@pytest.mark.parametrize("van", [
    "Nhập liệu theo đúng từ điển G5: import vào REDCap cơ sở, hoặc (chưa có REDCap) hệ nhập liệu cục bộ",
    "CAPA sửa «nhập vào một dự án REDCap riêng» thành «kho nhập liệu riêng».",
    "Xuất CSV khuôn REDCap để nạp vào bộ làm sạch; từ điển REDCap của G5; ☐ REDCap ☐ Excel",
    "Chủ nhiệm kiêm nhà phương pháp/thống kê (phương án B, 19/12/2026).",
])
def test_q1_khong_bao_do_gia(van):
    assert L.quet_van(van, L.doc_so()) == []


def test_q1_tai_lieu_lich_su_chi_ghi_chu_tai_lieu_moi_van_chan(tmp_path):
    out = tmp_path / ST
    out.mkdir(parents=True)
    (out / f"G1_DE_XUAT_KIEM_DINH_PHIEU_TRICH_20261119_{ST}.md").write_text("dự án REDCap riêng", encoding="utf-8",
                                                                            newline="\n")
    kq = L.quet_khau(ST, "G1", out)
    assert kq["ket"] == L.DAT and len(kq["lich_su"]) == 1
    (out / f"G1_DE_XUAT_MOI_20261201_{ST}.md").write_text("dự án REDCap riêng", encoding="utf-8", newline="\n")
    kq = L.quet_khau(ST, "G1", out)
    assert kq["ket"] == L.KHONG_DAT and len(kq["trai"]) == 1 and "20261201" in kq["trai"][0]


def test_q1_so_that_hop_le_va_moi_quyet_dinh_co_can_cu():
    so = L.doc_so()
    assert {x["ma"] for x in so} == {"QD-20261123-NHAP-LIEU-CUC-BO", "QD-20261219-PHUONG-AN-B"}
    tho = json.loads(L.TEP_SO.read_text(encoding="utf-8"))
    assert all(qd["can_cu"] and all(c.get("trich") and c.get("ref") for c in qd["can_cu"]) for qd in tho["quyet_dinh"])


@pytest.mark.parametrize("hong", [
    {"schema": "khac/v1", "quyet_dinh": []},
    {"schema": L.SCHEMA, "quyet_dinh": [{"ma": "QD-X", "ngay": "2026-12-20", "noi_dung": "x", "can_cu": [],
                                          "cau_trai": ["a"]}]},
    {"schema": L.SCHEMA, "quyet_dinh": [{"ma": "QD-X", "ngay": "2026-12-20", "noi_dung": "x",
                                          "can_cu": [{"ref": "r", "trich": "t"}], "cau_trai": ["(" ]}]},
])
def test_q1_so_hong_la_khong_do_duoc(tmp_path, hong):
    p = tmp_path / "so.json"
    _ghi(p, hong)
    with pytest.raises(ValueError):
        L.doc_so(p)


def test_gop_quyet_dinh_vao_truc_nhat_quan():
    assert CK.gop_quyet_dinh(CK._truc(), trai=["QD-X · G3/x: «y»"])["ket"] == CK.CHUA_DAT
    assert CK.gop_quyet_dinh(CK._truc(), loi="ValueError: sổ hỏng")["ket"] == CK.CHUA_DO
    ls = CK.gop_quyet_dinh(CK._truc(), lich_su=["QD-X · G1/cu_20261119.md: «y»"])
    assert ls["ket"] == CK.DAT and ls["ghi_chu"]


def _nguon(quyet_dinh):
    return {"ba_truc": lambda st, g, o: NT5.tk_dat(g), "ma_tran": lambda st, o: {"o": {}},
            "thong_so": lambda st, o: [], "trich_dan": lambda o, st, g, m: CK._truc(),
            "kiem_may": lambda st, g, o: ([], []), "doi_chieu_nguon": lambda st, g, o: ([], []),
            "quyet_dinh": quyet_dinh}


def test_chuan_khoa_tu_choi_khoa_khi_con_cau_trai_quyet_dinh(tmp_path):
    def trai(st, g, o):
        return ([f"QD-20261123-NHAP-LIEU-CUC-BO · {g}/G3_BO_BIEN_SO.md: «dự án REDCap riêng»"], [])

    kq = CK.danh_gia(ST, "G3", tmp_path, bo_dem=CK.BoDem(_nguon(trai)))
    assert kq["ket"] == CK.CHUA_DAT and any(x.startswith("[nhat_quan] quyết định áp mọi đề tài") for x in kq["do"])
    assert CK.danh_gia(ST, "G3", tmp_path, bo_dem=CK.BoDem(_nguon(lambda st, g, o: ([], []))))["ket"] == CK.DAT


def test_chuan_khoa_so_quyet_dinh_hong_la_chua_do(tmp_path):
    def hong(st, g, o):
        raise ValueError("schema phải là quyet_dinh_moi_de_tai/v1")

    kq = CK.danh_gia(ST, "G2", tmp_path, bo_dem=CK.BoDem(_nguon(hong)))
    assert kq["ket"] == CK.CHUA_DO and any("không đo được" in x for x in kq["chua_do"])


def test_chuan_khoa_dung_nguon_that_quyet_dinh():
    assert CK.nguon_that()["quyet_dinh"] is CK._quyet_dinh_that


def test_bo_sinh_g5_khong_viet_cau_trai_quyet_dinh():
    """Nguồn sinh G5: hai câu từng lọt vào G5 của C1a («hệ thống REDCap tự phát hiện», «REDCap Logging»)."""
    src = (ROOT / "tools" / "run_g5_auto.py").read_text(encoding="utf-8")
    cay = ast.parse(src)
    quy = next(n.value for n in ast.walk(cay) if isinstance(n, ast.Assign)
               and any(getattr(t, "id", None) == "VALIDATION_RULES" for t in n.targets))
    van = json.dumps(ast.literal_eval(quy), ensure_ascii=False)
    van += "\n".join(re.findall(r'"evidence_ref": "([^"]*)"', src))
    assert L.quet_van(van, L.doc_so()) == []


# ── mốc biện pháp: đóng vòng bằng biện pháp SAU lần mở, tái diễn sau mốc mới lại 🔴 ─────────────────────────────
MO_LH01 = "2026-12-16T13:15:28Z"
MO_LH03 = "2026-12-19T02:30:01Z"
MOC_677 = "2026-12-16T08:56:12Z"


def _lan(ma: str, luc: str) -> dict:
    return {"luc": luc, "sau_moc": True, "gan_co_che": None,
            "nguyen_nhan": {"loai": "loi_he_thong", "ma_loi": ma, "mo_ta": "x"}}


def test_moc_lh01_giu_moc_cu_them_677_va_n5():
    moc = K.BIEN_PHAP_TU["LH-01"]
    assert moc[:3] == [K.MOC_BIEN_PHAP, "2026-12-14T14:26:53Z", "2026-12-15T21:52:52Z"], "không sửa mốc cũ"
    assert MOC_677 in moc and moc == sorted(moc)
    assert K._sau_hon(moc[-1], MO_LH01) is True  # noqa: SLF001


def test_moc_lh03_sau_lan_mo_btm_g3():
    moc = K.BIEN_PHAP_TU["LH-03"]
    assert moc[0] == K.MOC_BIEN_PHAP and K._sau_hon(moc[-1], MO_LH03) is True  # noqa: SLF001


@pytest.mark.parametrize("ma,luc", [("LH-01", "2026-12-16T06:57:06Z"), ("LH-01", MO_LH01), ("LH-03", MO_LH03)])
def test_lan_mo_con_ho_nay_dong_vong_bang_bien_phap_tang_cuong(ma, luc):
    dv = K.danh_gia_dong_vong(_lan(ma, luc))
    assert dv["dong_vong"] is True and dv["bien_phap_truoc"], "biện pháp cũ đã có ⇒ đóng vòng nhờ TĂNG CƯỜNG"


@pytest.mark.parametrize("ma", ["LH-01", "LH-03"])
def test_tai_dien_sau_moc_moi_nhat_lai_do(ma):
    sau = "2027-01-15T00:00:00Z"
    assert K._sau_hon(K.BIEN_PHAP_TU[ma][-1], sau) is False  # noqa: SLF001
    dv = K.danh_gia_dong_vong(_lan(ma, sau))
    assert dv["dong_vong"] is False and dv["bien_phap_truoc"][-1] == K.BIEN_PHAP_TU[ma][-1]


def test_mo_ta_bien_phap_tro_dung_chot():
    # Mô tả phải trỏ ĐÚNG hàm chốt (mô-đun.hàm), không chỉ nhắc tên tệp — hàm đó phải tồn tại thật.
    assert "doi_chieu_nguon_g0.kiem_n5" in K.LOI_HE_THONG["LH-01"][1] and "N5" in K.LOI_HE_THONG["LH-01"][1]
    assert "lan_quyet_dinh.muc_chan" in K.LOI_HE_THONG["LH-03"][1]
    assert callable(D.kiem_n5) and callable(L.muc_chan)
    for tep in ("tools/doi_chieu_nguon_g0.py", "tools/lan_quyet_dinh.py", "config/quyet_dinh_moi_de_tai.json"):
        assert (ROOT / tep).is_file()
