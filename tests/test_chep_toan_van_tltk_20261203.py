# -*- coding: utf-8 -*-
"""Chép toàn văn TLTK từ EndNote vào `exports/<mã>/toan_van_tltk/` (03/12/2026).

Ô DC-SO-LIEU-TOAN-VAN cố ý không đọc EndNote. Thư mục đề tài BTM chỉ có 20 toàn văn, trong khi đối chiếu kèm EndNote
thấy đủ con số (0 vế chưa thấy, 0 vế chưa đối chiếu được), nên ô vẫn ⚪ và CAPA-20261203-01 bước G0 không khép được
bằng số đo trên tệp đề tài.

Kiểm HÀNH VI bằng thư viện EndNote giả và bộ đọc PDF giả: nội dung tệp là khoá tra lớp chữ. Ngoại tuyến, không đọc dữ
liệu đề tài thật.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import chep_toan_van_tltk as C  # noqa: E402
import kiem_so_lieu_toan_van as KSL  # noqa: E402

ST = "de-tai-a"
DAI = " Lorem ipsum methods results discussion." * 80  # đủ CHU_TOI_THIEU ký tự
VAN_1 = ("Chronic kidney disease prevalence among outpatients with diabetes. https://doi.org/10.1000/abc.1 "
         "Prevalence was 24.9%." + DAI)
VAN_2 = "Glycemic control and albuminuria progression in elderly patients: a cohort. 31.5%" + DAI
VAN_KHAC = "Hip fracture surgery outcomes in orthopaedic wards of rural hospitals." + DAI

MD = """# ĐẶT VẤN ĐỀ

Tỉ lệ bệnh thận mạn là 24,9% [1]; albumin niệu tiến triển 31,5% [2].

# ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP

Mô tả.

# TÀI LIỆU THAM KHẢO

1. Nguyen A, Tran B. Chronic kidney disease prevalence among outpatients with diabetes. J Diab. 2024. doi:10.1000/abc.1
2. Smith J. Glycemic control and albuminuria progression in elderly patients. Lancet. 2020. PMID: 123456
3. Bộ Y tế. Quyết định số 56/QĐ-BYT về hướng dẫn chẩn đoán và điều trị đái tháo đường típ 2.
"""


class _EndNoteGia:
    """Thư viện EndNote giả: tra theo PMID/DOI ra đường dẫn PDF."""

    def __init__(self, bang: dict, doc_duoc: bool = True):
        self.db = object() if doc_duoc else None
        self.bang = bang
        self.da_dong = False

    def tim(self, pmid, doi):
        return self.bang.get(doi) or self.bang.get(pmid)

    def dong(self):
        self.da_dong = True


@pytest.fixture
def moi_truong(tmp_path, monkeypatch):
    """Thư mục đề tài + PDF EndNote giả; bộ đọc PDF tra lớp chữ theo NỘI DUNG tệp (bản chép mang cùng lớp chữ)."""
    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)
    (out / f"DE_CUONG_NOP_HOI_DONG_{ST}.md").write_text(MD, encoding="utf-8", newline="\n")
    pdf = tmp_path / "EndNote.Data" / "PDF"
    pdf.mkdir(parents=True)
    a, b = pdf / "a.pdf", pdf / "b.pdf"
    a.write_bytes(b"%PDF-nguon-1")
    b.write_bytes(b"%PDF-nguon-2")
    lop_chu = {b"%PDF-nguon-1": (6, VAN_1), b"%PDF-nguon-2": (8, VAN_2)}

    def doc(p):
        return lop_chu.get(Path(p).read_bytes(), (0, ""))

    monkeypatch.setattr(C, "doc_pdf", doc)
    monkeypatch.setattr(KSL, "_van_pdf", lambda p: doc(p)[1])
    en = _EndNoteGia({"10.1000/abc.1": a, "123456": b})
    return {"out": out, "pdf": pdf, "lop_chu": lop_chu, "en": en, "goc": tmp_path}


def _theo_so(kh):
    return {d["so"]: d for d in kh}


# ─────────────────────────────────────────────────────────── kế hoạch
def test_ke_hoach_ten_theo_dinh_danh_va_tltk_khong_dinh_danh(moi_truong):
    kh = _theo_so(C.lap_ke_hoach(moi_truong["out"], MD, moi_truong["en"]))
    assert kh[1]["trang_thai"] == C.SE_CHEP and kh[1]["tep"] == "DOI-10.1000_abc.1.pdf"
    assert "DOI 10.1000/abc.1" in kh[1]["dinh_danh"]
    assert kh[2]["trang_thai"] == C.SE_CHEP and kh[2]["tep"] == "PMID-123456.pdf"
    assert kh[3]["trang_thai"] == C.KHONG_DINH_DANH and "TLTK-3.pdf" in kh[3]["ly_do"]
    assert not (moi_truong["out"] / C.THU_MUC).exists()          # lập kế hoạch không ghi gì


def test_ap_dung_chep_dung_byte_ghi_bien_nhan_roi_phep_do_thay(moi_truong):
    out = moi_truong["out"]
    kh = C.ap_dung(C.lap_ke_hoach(out, MD, moi_truong["en"]), out, luc="2026-12-03T22:00:00")
    assert [d["trang_thai"] for d in kh] == [C.DA_CHEP, C.DA_CHEP, C.KHONG_DINH_DANH]
    assert (out / C.THU_MUC / "DOI-10.1000_abc.1.pdf").read_bytes() == b"%PDF-nguon-1"
    assert (out / C.THU_MUC / "PMID-123456.pdf").read_bytes() == b"%PDF-nguon-2"
    assert not list((out / C.THU_MUC).glob("*.dang-chep"))
    dong = [json.loads(x) for x in (out / C.THU_MUC / C.BIEN_NHAN).read_text(encoding="utf-8").splitlines()]
    assert [d["tep"] for d in dong] == ["DOI-10.1000_abc.1.pdf", "PMID-123456.pdf"]
    assert dong[0]["sha256"] == C.sha256(moi_truong["pdf"] / "a.pdf") and dong[0]["schema"] == C.SCHEMA_DONG
    # lượt sau: luật tìm tệp của PHÉP ĐO (không EndNote) thấy cả hai — kể cả PMID-<pmid>.pdf
    kh2 = _theo_so(C.lap_ke_hoach(out, MD, _EndNoteGia({})))
    assert kh2[1]["trang_thai"] == C.DA_CO and kh2[2]["trang_thai"] == C.DA_CO
    assert KSL.van_toan_van(out, KSL._khoa_muc(KDN_MUC(2), 2), None) == VAN_2


def KDN_MUC(so):
    import kiem_de_cuong_nop_hoi_dong as KDN
    return KDN._tach_tltk(MD)[1][so]


def test_phep_do_ksl_nhan_tep_pmid(moi_truong):
    out = moi_truong["out"]
    (out / "toan_van_tltk").mkdir()
    (out / "toan_van_tltk" / "PMID-123456_UPW.pdf").write_bytes(b"%PDF-nguon-2")
    tep, van = KSL.tep_va_van_toan_van(out, {"so": "2", "pmid": "123456", "doi": None}, None)
    assert tep.name == "PMID-123456_UPW.pdf" and van == VAN_2


def test_khong_ghi_de_tep_co_san(moi_truong):
    out = moi_truong["out"]
    (out / C.THU_MUC).mkdir()
    dich = out / C.THU_MUC / "DOI-10.1000_abc.1.pdf"
    dich.write_bytes(b"anh-quet-khong-co-chu")
    kh = _theo_so(C.ap_dung(C.lap_ke_hoach(out, MD, moi_truong["en"]), out))
    assert kh[1]["trang_thai"] == C.DICH_KHONG_DOC_DUOC
    assert dich.read_bytes() == b"anh-quet-khong-co-chu"


@pytest.mark.parametrize("trang,van", [(1, VAN_1), (6, VAN_1[:300])])
def test_nghi_tom_tat_khong_chep(moi_truong, trang, van):
    moi_truong["lop_chu"][b"%PDF-nguon-1"] = (trang, van)
    out = moi_truong["out"]
    kh = _theo_so(C.ap_dung(C.lap_ke_hoach(out, MD, moi_truong["en"]), out))
    assert kh[1]["trang_thai"] == C.NGHI_TOM_TAT
    assert not (out / C.THU_MUC / "DOI-10.1000_abc.1.pdf").exists()


def test_pdf_cua_bai_khac_khong_chep(moi_truong):
    moi_truong["lop_chu"][b"%PDF-nguon-2"] = (8, VAN_KHAC)
    out = moi_truong["out"]
    kh = _theo_so(C.ap_dung(C.lap_ke_hoach(out, MD, moi_truong["en"]), out))
    assert kh[2]["trang_thai"] == C.SAI_DINH_DANH and "nhầm PDF" in kh[2]["ly_do"]
    assert not (out / C.THU_MUC / "PMID-123456.pdf").exists()


def test_endnote_khong_co_va_khong_doc_duoc(moi_truong):
    out = moi_truong["out"]
    kh = _theo_so(C.lap_ke_hoach(out, MD, _EndNoteGia({})))
    assert kh[1]["trang_thai"] == C.ENDNOTE_KHONG_CO
    kh = C.lap_ke_hoach(out, MD, _EndNoteGia({}, doc_duoc=False))
    assert _theo_so(kh)[1]["trang_thai"] == C.KHONG_DO and C.ma_thoat(kh, da_ap_dung=False) == 2


def test_bam_lech_thi_huy_ban_chep(moi_truong, monkeypatch):
    out = moi_truong["out"]
    kh = C.lap_ke_hoach(out, MD, moi_truong["en"])
    goc = C.sha256
    dem = {"n": 0}

    def bam(p):
        dem["n"] += 1
        return goc(p) if Path(p).suffix != ".dang-chep" else "lech"
    monkeypatch.setattr(C, "sha256", bam)
    kh = _theo_so(C.ap_dung(kh, out))
    assert kh[1]["trang_thai"] == C.KHONG_DO and "băm" in kh[1]["ly_do"]
    assert not list((out / C.THU_MUC).glob("*.pdf*"))


# ─────────────────────────────────────────────────────────── định danh
def test_dinh_danh_doi_bi_ngat_dong():
    ok, ly = C.xac_minh_dinh_danh("see https://doi.org/10.1000/\nabc.1 for details", {"doi": "10.1000/abc.1"}, "x")
    assert ok and "DOI" in ly


def test_dinh_danh_pmid_dung_so_khong_nhan_so_dai_hon():
    assert C.xac_minh_dinh_danh("PMID: 123456", {"pmid": "123456"}, "x")[0]
    ok, _ = C.xac_minh_dinh_danh("id 91234567", {"pmid": "123456"}, "a b")
    assert not ok


def test_dinh_danh_tieng_viet_bo_dau():
    muc = "Nguyễn Văn Đức. Tỉ lệ bệnh thận mạn ở người đái tháo đường điều trị ngoại trú tại bệnh viện quân đội. 2024."
    van = "TỈ LỆ BỆNH THẬN MẠN Ở NGƯỜI ĐÁI THÁO ĐƯỜNG ĐIỀU TRỊ NGOẠI TRÚ TẠI BỆNH VIỆN QUÂN ĐỘI — Nguyễn Văn Đức"
    ok, ly = C.xac_minh_dinh_danh(van, {"doi": "10.9/x"}, muc)
    assert ok and "cặp từ của tiêu đề TLTK" in ly


def test_tu_le_trung_khong_du_nhan_dinh_danh():
    """Bài khác cùng chủ đề có đủ từ lẻ («benh», «than», «duong»…) nhưng KHÔNG có cặp từ của tiêu đề ⇒ không nhận."""
    muc = "Lê A. Tỉ lệ bệnh thận mạn ở người đái tháo đường điều trị ngoại trú. Tạp chí Y học. 2024."
    van = "Đường huyết, thận, bệnh, người, mạn, tỉ, lệ, đái, tháo, trị, ngoại, trú, điều — các từ rời rạc."
    assert not C.xac_minh_dinh_danh(van, {"doi": "10.9/x"}, muc)[0]


def test_tieu_de_la_doan_dai_nhat_trong_ba_doan_dau():
    nd = "Nguyen A, Tran B. Chronic kidney disease prevalence among outpatients. J Diabetes. 2024. doi:10.1/x"
    assert C.tieu_de(nd) == "Chronic kidney disease prevalence among outpatients"


def test_tieu_de_ngan_hon_danh_sach_tac_gia():
    """BTM TLTK 23 (03/12/2026): tiêu đề ngắn hơn danh sách tác giả — vẫn phải lấy tiêu đề."""
    nd = "Byrt T, Bishop J, Carlin JB. Bias, prevalence and kappa. J Clin Epidemiol. 1993;46(5):423-9. PMID: 8501467."
    assert C.tieu_de(nd) == "Bias, prevalence and kappa"
    van = "J Clin Epidemiol Vol. 46 | BIAS, PREVALENCE AND KAPPA | TED BYRT, JANET BISHOP and JOHN B. CARLIN" + DAI
    assert C.xac_minh_dinh_danh(van, {"pmid": "8501467", "doi": None}, nd)[0]


def test_tieu_de_ada_mo_bang_so_chuong():
    nd = ("American Diabetes Association Professional Practice Committee. 11. Chronic Kidney Disease and Risk "
          "Management: Standards of Care in Diabetes-2026. Diabetes Care. 2026;49:S1. doi:10.2337/dc26-s011")
    assert C.tieu_de(nd).startswith("Chronic Kidney Disease and Risk Management")


def test_muc_qua_ngan_khong_tu_nhan():
    ok, ly = C.xac_minh_dinh_danh("anything", {"doi": "10.9/x"}, "WHO. 2020.")
    assert not ok and "không đủ" in ly


def test_ten_tep_dich():
    assert C.ten_tep_dich({"doi": "10.1000/ABC.1", "pmid": "1"}) == "DOI-10.1000_abc.1.pdf"
    assert C.ten_tep_dich({"doi": None, "pmid": "77"}) == "PMID-77.pdf"
    assert C.ten_tep_dich({"doi": None, "pmid": None}) is None
    assert C.ten_tep_dich({"doi": "10.1002/(sici)1:2<3>", "pmid": None}) is None    # ký tự Windows cấm


# ─────────────────────────────────────────────────────────── mã thoát + CLI
def test_ma_thoat():
    assert C.ma_thoat([{"trang_thai": C.DA_CO}], da_ap_dung=False) == 0
    assert C.ma_thoat([{"trang_thai": C.SE_CHEP}], da_ap_dung=False) == 0
    assert C.ma_thoat([{"trang_thai": C.DA_CHEP}], da_ap_dung=True) == 0
    assert C.ma_thoat([{"trang_thai": C.DA_CO}, {"trang_thai": C.NGHI_TOM_TAT}], da_ap_dung=True) == 1
    assert C.ma_thoat([{"trang_thai": C.KHONG_DO}, {"trang_thai": C.NGHI_TOM_TAT}], da_ap_dung=True) == 2


def test_main_chay_kho_khong_ghi_ap_dung_moi_chep(moi_truong, monkeypatch, capsys):
    monkeypatch.setattr(KSL, "NguonEndNote", lambda: moi_truong["en"])
    goc, out = moi_truong["goc"], moi_truong["out"]
    assert C.main(["--study", ST, "--goc", str(goc)]) == 1                 # TLTK 3 không định danh ⇒ còn việc
    assert not (out / C.THU_MUC).exists() and moi_truong["en"].da_dong
    assert "CHẠY KHÔ" in capsys.readouterr().out
    assert C.main(["--study", ST, "--goc", str(goc), "--ap-dung", "--json"]) == 1
    ra = json.loads(capsys.readouterr().out)
    assert [m["trang_thai"] for m in ra["muc"]] == [C.DA_CHEP, C.DA_CHEP, C.KHONG_DINH_DANH]
    assert all(not k.startswith("_") for m in ra["muc"] for k in m)    # không lộ đường dẫn đầy đủ của máy


def test_main_khong_co_de_cuong_va_tham_so_sai(tmp_path):
    assert C.main(["--study", ST, "--goc", str(tmp_path)]) == 2
    assert C.main(["--khong-co-co-nay"]) == 3


# ─────────────────────────────────────────────────────────── có người gọi (dạy cùng lúc với công cụ)
def test_o_ma_tran_va_kiem_so_lieu_chi_toi_cong_cu():
    """Khớp DÒNG THI HÀNH: ô DC-SO-LIEU-TOAN-VAN và lời hướng xử lý của kiem_so_lieu_toan_van gọi đúng công cụ."""
    for ten in ("tam_nguyen_tac_de_cuong.py", "kiem_so_lieu_toan_van.py"):
        dong = [x.strip() for x in (TOOLS / ten).read_text(encoding="utf-8").splitlines()]
        assert any("python3 tools/chep_toan_van_tltk.py" in x and not x.startswith("#") for x in dong), ten


def test_o_ma_tran_goi_y_khi_chua_doi_chieu_duoc(tmp_path, monkeypatch):
    import tam_nguyen_tac_de_cuong as T
    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)

    class _Ctx:
        md, out_dir, study = MD, out, ST
    monkeypatch.setattr(KSL, "_van_pdf", lambda p: "")
    (kq,) = T.do_so_lieu_toan_van(_Ctx())
    assert kq.trang_thai == T.CHUA_DO
    assert any(f"chep_toan_van_tltk.py --study {ST}" in c for c in kq.chi_tiet)
