# -*- coding: utf-8 -*-
"""Khâu dựng bản thảo G7 và cổng G7 với quy tắc công bố «ô có dưới k người» của SAP (23/12/2026).

Chạy trên đề tài mẫu `tests/fixtures/de_tai_mau/` (hồ sơ giả lập) cộng tóm tắt G6 và sổ sàng lọc đặt tay: DỮ LIỆU GIẢ,
không phải kết quả nghiên cứu, không PII. Bộ che thử riêng ở `test_che_o_nho_20261223.py`; tệp này thử phần nối:
  • SAP không ghi quy tắc ⇒ bản thảo, sổ luồng, hình giữ nguyên;
  • SAP ghi ⇒ bản thảo Markdown, Word và sơ đồ luồng công bố không còn ô 1–4 người, tệp kết quả G6 không đổi một byte;
  • cổng đo lại trên chính bản thảo: còn ô ⇒ chặn, không đo được ⇒ «chưa đo được», không tính là đạt.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import che_o_nho as CON  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import run_g7_auto as G7A  # noqa: E402
from test_g7_so_do_luong_bang1_20261122 import SO_RCT, _ghi_so  # noqa: E402
from test_g7_tu_dien_ket_qua_g6_20261115 import _ghi_tom_tat, _manifest, _tom_tat_nhi_phan  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

CAU = ("- **Bảo mật khi công bố:** trong mọi bảng và hình công bố, mức hoặc nhóm có dưới 5 người được gộp với mức liền "
       "kề; vẫn dưới 5 người thì ghi «< 5».\n")
CAU_KHONG_SO = "- **Bảo mật khi công bố:** trong mọi bảng công bố, nhóm quá ít người được gộp với mức liền kề.\n"
SO_LUONG = [("Được tiếp cận", "260", "chinh", "", ""),
            ("Không tham gia", "38", "loai", "", "Từ chối: 35; Không gặp được: 3"),
            ("Đồng ý tham gia", "222", "chinh", "", ""),
            ("Không trả lại phiếu", "4", "loai", "", "Mất phiếu: 4"),
            ("Đưa vào phân tích", "218", "chinh", "", "")]
BANG_1 = {"n_per_group": {"0": 109, "1": 109}, "groups": ["0", "1"], "rows": [
    {"variable": "tuoi", "type": "continuous", "gia_tri": {"0": "59.56 ± 10.84", "1": "59.60 ± 9.66"}, "p": 0.97,
     "test": "t"},
    {"variable": "benh_kem", "type": "categorical",
     "gia_tri": {"0": "1: 106(97%); 2: 3(3%)", "1": "1: 100(92%); 2: 9(8%)"}, "p": 0.13, "test": "Fisher"}]}


@pytest.fixture
def de_tai(tmp_path) -> Path:
    return DTM.chep_mau(tmp_path / "goc" / "exports")


def _them_quy_tac(out: Path, cau: str = CAU, truoc: str = "### §4 PHÂN TÍCH") -> None:
    p = out / f"G4_A5_SAP_FINAL_{DTM.MAU}.md"
    s = p.read_text(encoding="utf-8")
    assert s.count(truoc) >= 1
    p.write_text(s.replace(truoc, cau + "\n" + truoc, 1), encoding="utf-8", newline="\n")


def _nhanh(out: Path) -> dict:
    return G7A.doc_so_do_luong_g7(out, DTM.MAU)["nhanh"][""]


# ═════════════════════════════════════════════════════════════════════════════ Đọc quy tắc của đề tài
def test_de_tai_mau_khong_co_quy_tac_thi_moi_thu_giu_nguyen(de_tai):
    _ghi_so(de_tai, SO_LUONG, DTM.MAU)
    assert CON.doc_quy_tac_de_tai(de_tai, DTM.MAU)["trang_thai"] == CON.KHONG_CO
    assert G7A.doc_so_do_luong_g7(de_tai, DTM.MAU) == G7A._so_do_luong_goc_g7(de_tai, DTM.MAU)
    md = "## III. KẾT QUẢ\n\nCó 3 người bệnh ngừng thuốc: 3/109 (2,8%).\n"
    assert G7A.che_o_nho_g7(md, de_tai, DTM.MAU) == (md, "")
    assert not (de_tai / CON.TEP_NHAT_KY.format(study=DTM.MAU)).exists()
    hinh = [{"tep": "bieu-bang/khong-co.png", "loai": "cot"}]
    assert G7A.hinh_cong_bo_g7(de_tai, hinh) == (hinh, [], [])
    assert G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, md) is None, "SAP không ghi quy tắc ⇒ cổng không tự đặt ngưỡng"


def test_doc_nguong_tu_sap_cua_de_tai(de_tai):
    _them_quy_tac(de_tai)
    qt = CON.doc_quy_tac_de_tai(de_tai, DTM.MAU)
    assert (qt["trang_thai"], qt["nguong"], qt["gop"]) == (CON.CO, 5, True)


def test_cau_quy_tac_nam_ngoai_muc_danh_so_van_doc_duoc(de_tai):
    _them_quy_tac(de_tai, truoc="## PHẦN 1, THÔNG TIN ĐỀ TÀI")
    assert CON.doc_quy_tac_de_tai(de_tai, DTM.MAU)["nguong"] == 5


# ═════════════════════════════════════════════════════════════════════════════ Sơ đồ luồng
def test_so_luong_cho_ban_cong_bo_khong_con_hop_duoi_k(de_tai):
    _ghi_so(de_tai, SO_LUONG, DTM.MAU)
    _them_quy_tac(de_tai)
    ds = _nhanh(de_tai)
    assert [(b["buoc"], b["n"]) for b in ds] == [
        ("Được tiếp cận", 260), ("Không tham gia; không trả lại phiếu", 42), ("Đưa vào phân tích", 218)]
    khoi = "\n".join(G7A.khoi_tuyen_chon_g7(G7A.doc_so_do_luong_g7(de_tai, DTM.MAU), "cross_sectional"))
    assert "42 người, vì từ chối (35) và lý do khác (7)" in khoi
    assert "222" not in khoi, "số người đồng ý cho trừ ra bước 4 người"
    goc = G7A._so_do_luong_goc_g7(de_tai, DTM.MAU)["nhanh"][""]
    assert [b["n"] for b in goc] == [260, 38, 222, 4, 218], "sổ gốc giữ số đủ"


def test_thu_nghiem_hai_nhom_mat_vai_nguoi_thi_cau_can_thiep_khong_de_lo(de_tai):
    _ghi_so(de_tai, SO_RCT, DTM.MAU)
    _them_quy_tac(de_tai)
    khoi = "\n".join(G7A.khoi_tuyen_chon_g7(G7A.doc_so_do_luong_g7(de_tai, DTM.MAU), "rct"))
    assert not re.search(r"\b126 người|\(3\)|\(1\)|: 4 người", khoi), khoi
    can_thiep = " ".join(G7A._can_thiep_thuc_te_g7(de_tai, DTM.MAU))
    assert "126/130" not in can_thiep and "không nêu riêng" in can_thiep


def test_so_do_tong_quan_dem_nghien_cuu_thi_giu_nguyen(de_tai):
    _ghi_so(de_tai, [("Bản ghi được sàng lọc", "120", "chinh", "", ""),
                     ("Báo cáo bị loại", "117", "loai", "", "Sai quần thể: 115; Sai thiết kế: 2"),
                     ("Nghiên cứu đưa vào tổng quan", "3", "chinh", "", "")], DTM.MAU)
    _them_quy_tac(de_tai)
    assert G7A.doc_so_do_luong_g7(de_tai, DTM.MAU) == G7A._so_do_luong_goc_g7(de_tai, DTM.MAU)


def test_chi_so_do_luong_bi_che_thi_ban_thao_van_co_chu_thich(de_tai):
    """Hộp «< 5» do bộ dựng câu luồng in ra: bảng không có ô nào phải che nhưng người đọc vẫn cần biết «< 5» là gì."""
    _ghi_so(de_tai, [("Đồng ý tham gia", "222", "chinh", "", ""), ("Không trả lại phiếu", "4", "loai", "", ""),
                     ("Đưa vào phân tích", "218", "chinh", "", "")], DTM.MAU)
    _them_quy_tac(de_tai)
    khoi = "\n".join(G7A.khoi_tuyen_chon_g7(G7A.doc_so_do_luong_g7(de_tai, DTM.MAU), "cross_sectional"))
    assert "Không trả lại phiếu: < 5 người" in khoi and "không nêu số" in khoi and "222" not in khoi
    md, bao = G7A.che_o_nho_g7(f"## III. KẾT QUẢ\n\n{khoi}\n", de_tai, DTM.MAU)
    assert CON.ghi_chu_quy_tac(5) in md.split("\n") and "2 chỗ gộp hoặc che" in bao


def test_hinh_so_do_luong_cong_bo_va_hinh_khac(de_tai):
    """Hình G6 đủ số giữ nguyên ở chỗ của nó; bản thảo nhúng bản vẽ riêng đã che; hình còn nhóm ít người không được
    nhúng."""
    import bieu_do_bao_cao as BB

    _ghi_so(de_tai, SO_LUONG, DTM.MAU)
    _them_quy_tac(de_tai)
    bb = de_tai / "bieu-bang"
    bb.mkdir()
    BB.ve_so_do_luong(G7A._dong_so_do_luong_g7(de_tai, DTM.MAU), bb / "g6-so-do-luong", "STROBE")
    goc = (bb / "g6-so-do-luong.json").read_bytes()
    for ten, nho in (("cot-nho", 3), ("cot-du", 30)):
        (bb / f"{ten}.json").write_text(json.dumps({"loai": "cot", "muc": [{"n": 40}, {"n": nho}]}), encoding="utf-8",
                                        newline="\n")
    hinh = [{"tep": f"bieu-bang/{x}.png", "loai": "x", "mo_ta": x}
            for x in ("g6-so-do-luong", "cot-nho", "cot-du", "mat-json")]
    giu, bo, nk = G7A.hinh_cong_bo_g7(de_tai, hinh)
    assert [h["tep"] for h in giu] == [G7A.HINH_LUONG_CONG_BO + ".png", "bieu-bang/cot-du.png"]
    assert [t for t, _ in bo] == ["cot-nho", "mat-json"] and len(nk) == 3
    moi = json.loads((de_tai / (G7A.HINH_LUONG_CONG_BO + ".json")).read_text(encoding="utf-8"))
    assert CON.so_nho_trong_hinh(moi, 5) == [] and CON.kiem_hinh_luong(moi, 5) == []
    assert "222" not in json.dumps(moi, ensure_ascii=False), "tệp số liệu cạnh hình cũng chỉ mang bản đã che"
    assert (bb / "g6-so-do-luong.json").read_bytes() == goc


# ═════════════════════════════════════════════════════════════════════════════ Cổng
KQ_SACH = "## III. KẾT QUẢ\n\nCó 12 người bệnh ngừng thuốc: 12/109 (11,0%).\n"
KQ_BAN = "## III. KẾT QUẢ\n\nCó 3 người bệnh ngừng thuốc: 3/109 (2,8%).\n"


def test_cong_doi_chieu_hai_chieu_voi_sap(de_tai):
    che = KQ_BAN.replace("3 người", "< 5 người").replace("3/109 (2,8%)", "< 5/109")
    bang_che = "## III. KẾT QUẢ\n\n| Biến | Toàn mẫu (N=100) |\n|---|---|\n| Dị ứng | < 5 |\n"
    assert G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, bang_che)["status"] == "BLOCK", "che ô mà SAP không định trước"
    _them_quy_tac(de_tai)
    kq = G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, KQ_BAN)
    assert kq["status"] == "BLOCK" and "ô dưới 5 người" in kq["evidence"]
    assert G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, KQ_SACH)["status"] == "PASS"
    assert G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, che)["status"] == "PASS"


def test_gop_hai_phep_do_lay_trang_thai_xau_nhat_giu_ca_hai_bang_chung():
    dat, chan = {"status": "PASS", "evidence": "đủ phân tích"}, {"status": "BLOCK", "evidence": "còn ô"}
    assert G7Q.gop_xau_nhat(dat, chan) == G7Q.gop_xau_nhat(dat, None, chan) \
        == {"status": "BLOCK", "evidence": "đủ phân tích · còn ô"}
    assert G7Q.gop_xau_nhat(None, dat) == dat and G7Q.gop_xau_nhat(None, None) is None


def test_khong_do_duoc_thi_noi_chua_do_duoc_khong_tinh_la_dat(de_tai, monkeypatch):
    _them_quy_tac(de_tai)
    trong = G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, "## III. KẾT QUẢ\n\n[CẦN KẾT QUẢ THẬT]\n")
    assert trong["status"] == "REVIEW" and "chưa đo được" in trong["evidence"]

    def hong(*_a, **_k):
        raise ValueError("thử")
    monkeypatch.setattr(CON, "cham", hong)
    kq = G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, KQ_SACH)
    assert kq["status"] == "REVIEW" and "chưa đo được" in kq["evidence"], "phép đo hỏng không được im lặng thành đạt"


def test_sap_nhac_quy_tac_ma_khong_co_con_so_thi_chua_do_duoc(de_tai):
    _them_quy_tac(de_tai, CAU_KHONG_SO)
    kq = G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, KQ_BAN)
    assert kq["status"] == "REVIEW" and "không nêu con số" in kq["evidence"]
    md, bao = G7A.che_o_nho_g7(KQ_BAN, de_tai, DTM.MAU)
    assert md == KQ_BAN and "chưa đọc được ngưỡng" in bao, "không tự đặt ngưỡng"


def test_cong_do_ca_so_luong_con_lo_trong_cau_va_hinh_thieu_tep_so_lieu(de_tai):
    _ghi_so(de_tai, SO_LUONG, DTM.MAU)
    _them_quy_tac(de_tai)
    lo = "## III. KẾT QUẢ\n\n222 người đồng ý tham gia. 218 người được đưa vào phân tích.\n"
    kq = G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, lo)
    assert kq["status"] == "BLOCK" and "Không trả lại phiếu" in kq["evidence"], "222 − 218 trả lại bước 4 người"
    kq = G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, KQ_SACH + "\n![Hình 1. x](bieu-bang/mat-json.png)\n")
    assert kq["status"] == "REVIEW" and "không có tệp số liệu" in kq["evidence"]


def test_ty_so_kha_di_tren_hinh_fagan_cung_bi_an(de_tai):
    _them_quy_tac(de_tai)
    _ghi_tom_tat(de_tai, {"dac_thu": {"lr_duong": 5.25, "lr_am": 0.2917,
                                      "bang_2x2": {"tp": 3, "fp": 1, "fn": 1, "tn": 6}}}, "G6_CD_analysis_summary.json")
    (de_tai / "bieu-bang").mkdir()
    (de_tai / "bieu-bang/fagan.json").write_text(json.dumps(
        {"loai": "fagan", "lr_duong": {"lr": 5.25}, "lr_am": {"lr": 0.2917}}), encoding="utf-8",
        newline="\n")
    giu, bo, _ = G7A.hinh_cong_bo_g7(de_tai, [{"tep": "bieu-bang/fagan.png", "loai": "fagan", "mo_ta": "Fagan"}])
    assert giu == [] and "tỷ số khả dĩ" in bo[0][1]
    kq = G7Q.doi_chieu_o_nho(de_tai, DTM.MAU, KQ_SACH + "\n![Hình 1. x](bieu-bang/fagan.png)\n")
    assert kq["status"] == "BLOCK" and "fagan" in kq["evidence"]


# ═════════════════════════════════════════════════════════════════════════════ Đầu–cuối: run_g7_auto.main()
def test_dau_cuoi_ban_thao_va_word_da_che_tep_g6_khong_doi_cong_do_lai(de_tai, monkeypatch):
    from docx import Document
    from test_g7_hoan_thien_20261004 import _chay_g7

    _manifest(de_tai)
    _them_quy_tac(de_tai)
    _ghi_so(de_tai, SO_LUONG, DTM.MAU)
    _ghi_tom_tat(de_tai, _tom_tat_nhi_phan(study=DTM.MAU, table1=BANG_1, primary_outcome={
        "outcome_type": "binary", "groups": ["0", "1"], "group_0": {"n": 94, "events": 3, "pct": 3.2},
        "group_1": {"n": 90, "events": 52, "pct": 57.8}, "p_value": 0.0001, "test": "Fisher"}))
    g6 = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in de_tai.glob("G6*")}
    _chay_g7(de_tai.parents[1], DTM.MAU, monkeypatch)

    md = (de_tai / f"G7_A8_MANUSCRIPT_{DTM.MAU}.md").read_text(encoding="utf-8")
    kq = md[md.index("## III. KẾT QUẢ"):md.index("## IV. BÀN LUẬN")]
    assert "< 5/94" in kq and "52/90" in kq and "3/94" not in md
    hang = next(d for d in kq.split("\n") if d.startswith("|") and "benh_kem" in d)
    assert "< 5" in hang and "3 (3%)" not in hang and "106" not in hang, "106 = 109 − 3 cũng phải ẩn"
    assert "Không tham gia; không trả lại phiếu: 42 người" in kq and "222" not in kq
    assert CON.ghi_chu_quy_tac(5).strip() in kq

    word = Document(str(de_tai / f"G7_A8_MANUSCRIPT_{DTM.MAU}.docx"))
    chu = "\n".join([p.text for p in word.paragraphs] + [c.text for t in word.tables for r in t.rows for c in r.cells])
    assert "< 5/94" in chu and "3/94 (" not in chu and "222 người" not in chu

    assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in de_tai.glob("G6*")} == g6
    nk = json.loads((de_tai / CON.TEP_NHAT_KY.format(study=DTM.MAU)).read_text(encoding="utf-8"))
    assert nk["nguong"] == 5 and nk["bang_va_cau"] and nk["luong_nguoi_tham_gia"]
    assert any("dưới 5 người được gộp" in c for c in nk["cau_sap"]), "nhật ký nêu câu của SAP"

    def o_08(text: str) -> dict:
        (de_tai / f"G7_A8_MANUSCRIPT_{DTM.MAU}.md").write_text(text, encoding="utf-8", newline="\n")
        bao = G7Q.evaluate_study(DTM.MAU, de_tai, write=False, repo_root=de_tai.parents[1])
        return next(c for c in bao["automatic_criteria"] if c["id"] == "G7-AUTO-08")

    sach = o_08(md)
    assert "quy tắc công bố của SAP" in sach["evidence"] and "chỗ vi phạm" not in sach["evidence"], sach
    ban = o_08(md.replace("< 5/94", "3/94 (3,2%)", 1))
    assert ban["status"] == "BLOCK" and "vi phạm" in ban["evidence"], ban
