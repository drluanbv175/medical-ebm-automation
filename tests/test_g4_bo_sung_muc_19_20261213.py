"""Test đích của `tools/g4_bo_sung_muc_19.py` — bổ sung §19 vào SAP đã có, không sinh lại SAP (13/12/2026).

Bối cảnh: SAP sinh trước 08/12/2026 thiếu §19; sinh lại bằng run_g4_auto.py làm mất nội dung đã sửa đổi (đo trên bản
sao SAP C1a: 66 KB → 23 KB). Fixture ở đây là SAP do chính bộ sinh tạo rồi CẮT §19 — đúng hình dạng một SAP cũ.
Mỗi test nhắm một dòng quyết định (sổ đột biến `G4BS-*`). Ngoại tuyến, không đọc exports/ thật.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tests"))

import approve_gate as AG  # noqa: E402
import g4_bo_sung_muc_19 as BS  # noqa: E402
import g4_khung_gamble as G19  # noqa: E402
import run_g4_auto as R4  # noqa: E402

STUDY = "S19BS"
DESIGN = "cross_sectional"
META = {"gate_params": {"G1": {"research_question": "Tỷ lệ X ở người Y là bao nhiêu?", "protocol_version": "1.0"},
                        "G2": {"registration_registry": "OSF Registries"}}}
NGAY = "2026-12-13"


def _sinh(design: str = DESIGN) -> str:
    return R4.generate(STUDY, "Đề tài bổ sung §19", design, "tk", "chuẩn", 400, 0.05, 0.8, 0.7, "RR", "2026-07-31",
                       hon_hop=META)


def _cat_19(text: str) -> str:
    """SAP «cũ»: bỏ trọn khối §19 (từ dòng trống trước tiêu đề tới trước «---» kết PHẦN 3)."""
    dong = text.split("\n")
    dau = next(i for i, d in enumerate(dong) if d.startswith("### §19"))
    cuoi = next(j for j in range(dau, len(dong)) if dong[j] == "---")
    while dau > 0 and dong[dau - 1] == "":
        dau -= 1
    while cuoi > dau and dong[cuoi - 1] == "":
        cuoi -= 1
    return "\n".join(dong[:dau] + dong[cuoi:])


def _bo_dong_lich_su(text: str) -> str:
    return "\n".join(d for d in text.split("\n") if "(bổ sung §19 " not in d)


def _o_chung() -> list:
    """Mã Gamble của nhóm quan sát mà bộ sinh để ô trống chung «[CẦN …]»."""
    khoi = "\n".join(G19.dong_muc_19(DESIGN, STUDY, META))
    return [ma for ma, nhan in G19.dong_cua_nhom("quan_sat")
            if "[CẦN" in next(d for d in khoi.split("\n") if d.startswith(f"- **{G19.nhan_day_du(ma, nhan)}:**"))]


def _dien_het(the_vai: str = "") -> dict:
    ra = {ma: ("nội dung điền thử từ hồ sơ", "đề cương mục 2.1") for ma in _o_chung()}
    if the_vai:
        ra["1b"] = (f"chưa có số đăng ký; {the_vai}", "hồ sơ G2")
    return ra


@pytest.fixture()
def sap_cu() -> str:
    goc = _sinh()
    cu = _cat_19(goc)
    assert "### §19" not in cu and "### §19" in goc
    return cu


# ── chèn: đúng khối của bộ sinh, đúng chỗ, phần còn lại giữ nguyên ──────────────────────────────────────────────
def test_chen_trung_khop_bo_sinh(sap_cu):
    """Không điền ô nào ⇒ kết quả (bỏ dòng lịch sử) TRÙNG từng byte SAP bộ sinh tạo (§19 cùng chỗ, cùng chữ)."""
    moi = BS.bo_sung(sap_cu, DESIGN, STUDY, META, {}, "Trợ lý", NGAY)
    assert _bo_dong_lich_su(moi) == _sinh()


def test_phan_con_lai_giu_nguyen_thu_tu(sap_cu):
    moi = BS.bo_sung(sap_cu, DESIGN, STUDY, META, {}, "Trợ lý", NGAY).split("\n")
    cu = sap_cu.split("\n")
    it = iter(moi)
    assert all(any(d == x for x in it) for d in cu), "một dòng của SAP cũ bị mất hoặc đổi thứ tự"


def test_19_nam_truoc_ranh_gioi_phan_4(sap_cu):
    moi = BS.bo_sung(sap_cu, DESIGN, STUDY, META, {}, "Trợ lý", NGAY)
    i19 = moi.index("### §19")
    assert moi.index("### §12") < i19 < moi.index("## PHẦN 4")
    than = moi[i19:moi.index("## PHẦN 4")]
    assert G19.dong_thieu(than, "quan_sat") == []


def test_dong_lich_su_ngay_sau_bang_phan_2(sap_cu):
    moi = BS.bo_sung(sap_cu, DESIGN, STUDY, META, {}, "Trợ lý kiểm", NGAY).split("\n")
    i = next(k for k, d in enumerate(moi) if "(bổ sung §19 13/12)" in d)
    assert moi[i - 1].startswith("|") and "Trợ lý kiểm" in moi[i] and NGAY in moi[i]
    p2 = next(k for k, d in enumerate(moi) if d.startswith("## PHẦN 2"))
    p3 = next(k for k, d in enumerate(moi) if d.startswith("## PHẦN 3"))
    assert p2 < i < p3
    assert not moi[i + 1].startswith("|")


# ── điền ô: thay đúng dòng, ghi nguồn, quyết định ô trống/việc người ─────────────────────────────────────────────
def test_dien_thay_o_va_ghi_nguon(sap_cu):
    dien = {"13a, 13b, 13c": ("không có phân tích giữa kỳ", "đề cương Phụ lục F")}
    moi = BS.bo_sung(sap_cu, DESIGN, STUDY, META, dien, "Trợ lý", NGAY)
    dong = next(d for d in moi.split("\n") if "(Gamble 13a, 13b, 13c):**" in d)
    assert "không có phân tích giữa kỳ _(nguồn: đề cương Phụ lục F)_" in dong
    assert "[CẦN" not in dong


def test_dien_het_thi_khong_con_o_trong(sap_cu):
    moi = BS.bo_sung(sap_cu, DESIGN, STUDY, META, _dien_het(), "Trợ lý", NGAY)
    assert [m for m in AG._g4_sections_still_draft(moi, DESIGN) if m.startswith("§19")] == []
    assert BS.kiem_muc_19(moi, DESIGN) == ([], [])


def test_the_dich_danh_la_viec_cua_nguoi(sap_cu):
    moi = BS.bo_sung(sap_cu, DESIGN, STUDY, META, _dien_het("[CẦN CHỦ NHIỆM XÁC NHẬN: số đăng ký OSF]"), "T", NGAY)
    con, vai = BS.kiem_muc_19(moi, DESIGN)
    assert con and con[0].startswith("§19") and vai == ["PI"]


def test_o_chung_con_lai_la_viec_cua_agent(sap_cu):
    moi = BS.bo_sung(sap_cu, DESIGN, STUDY, META, {}, "Trợ lý", NGAY)
    con, vai = BS.kiem_muc_19(moi, DESIGN)
    assert con and vai == []


# ── rào ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_tu_choi_khi_da_co_19():
    with pytest.raises(BS.LoiBoSung, match="đã có §19"):
        BS.bo_sung(_sinh(), DESIGN, STUDY, META, {}, "Trợ lý", NGAY)


def test_tu_choi_thiet_ke_ngoai_pham_vi(sap_cu):
    with pytest.raises(BS.LoiBoSung, match="ngoài phạm vi"):
        BS.bo_sung(sap_cu, "diagnostic_accuracy", STUDY, META, {}, "Trợ lý", NGAY)


def test_tu_choi_khi_khong_co_phan_3():
    with pytest.raises(BS.LoiBoSung, match="PHẦN 3"):
        BS.bo_sung("## PHẦN 2, X\n\n| a |\n\n## PHẦN 4, Y\n", DESIGN, STUDY, META, {}, "T", NGAY)


def _tep_dien(tmp_path: Path, du_lieu) -> Path:
    p = tmp_path / "dien.json"
    p.write_text(json.dumps(du_lieu, ensure_ascii=False), encoding="utf-8", newline="\n")
    return p


def test_tep_dien_hop_le(tmp_path):
    p = _tep_dien(tmp_path, {"30": {"noi_dung": "không thu thập", "nguon": "SAP §2"}})
    assert BS.doc_tep_dien(p, "quan_sat") == {"30": ("không thu thập", "SAP §2")}


@pytest.mark.parametrize("du_lieu, khop", [
    ({"10": {"noi_dung": "x", "nguon": "y"}}, "không thuộc §19"),  # mã của RCT, không thuộc nhóm quan sát
    ({"30": {"noi_dung": "x", "nguon": ""}}, "thiếu «nguon»"),
    ({"30": {"noi_dung": "", "nguon": "y"}}, "thiếu «noi_dung»"),
    ({"30": {"noi_dung": "dòng 1\ndòng 2", "nguon": "y"}}, "MỘT dòng"),
    ({"30": "chuỗi trơn"}, "phải là"),
    (["30"], "đối tượng JSON"),
])
def test_tep_dien_sai_bi_tu_choi(tmp_path, du_lieu, khop):
    with pytest.raises(BS.LoiBoSung, match=khop):
        BS.doc_tep_dien(_tep_dien(tmp_path, du_lieu), "quan_sat")


# ── main: chạy thử không ghi, áp dụng có sao lưu, cổng khoá thì dừng ─────────────────────────────────────────────
def _de_tai(tmp_path: Path, sap: str) -> Path:
    d = tmp_path / STUDY
    d.mkdir()
    (d / "G4_checkpoint.json").write_text(json.dumps({"design_code": DESIGN}), encoding="utf-8", newline="\n")
    (d / "study_meta.json").write_text(json.dumps(META, ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / f"G4_A5_SAP_FINAL_{STUDY}.md").write_text(sap, encoding="utf-8", newline="\n")
    return d


def test_main_chay_thu_khong_ghi(tmp_path, sap_cu):
    d = _de_tai(tmp_path, sap_cu)
    assert BS.main(["--study", STUDY, "--thu-muc-de-tai", str(d)]) == 0
    assert (d / f"G4_A5_SAP_FINAL_{STUDY}.md").read_text(encoding="utf-8") == sap_cu
    assert not list(d.glob("*.bak-*"))


def test_main_ap_dung_ghi_va_sao_luu(tmp_path, sap_cu):
    d = _de_tai(tmp_path, sap_cu)
    assert BS.main(["--study", STUDY, "--thu-muc-de-tai", str(d), "--ap-dung"]) == 0
    sap = d / f"G4_A5_SAP_FINAL_{STUDY}.md"
    assert "### §19" in sap.read_text(encoding="utf-8")
    bak = list(d.glob(f"G4_A5_SAP_FINAL_{STUDY}.md.bak-*"))
    assert len(bak) == 1 and bak[0].read_text(encoding="utf-8") == sap_cu
    assert b"\r\n" not in sap.read_bytes()


def test_main_cong_g4_khoa_thi_dung(tmp_path, sap_cu):
    d = _de_tai(tmp_path, sap_cu)
    (d / "qms").mkdir()
    (d / "qms" / "SO_KHOA.json").write_text(json.dumps({"cong": {"G4": {"khoa_luc": "2026-12-01"}}}),
                                            encoding="utf-8", newline="\n")
    with pytest.raises(SystemExit) as e:
        BS.main(["--study", STUDY, "--thu-muc-de-tai", str(d), "--ap-dung"])
    assert e.value.code == 2
    assert (d / f"G4_A5_SAP_FINAL_{STUDY}.md").read_text(encoding="utf-8") == sap_cu


def test_main_thieu_sap(tmp_path):
    d = tmp_path / STUDY
    d.mkdir()
    assert BS.main(["--study", STUDY, "--thu-muc-de-tai", str(d)]) == 2


def test_ma_thiet_ke_doc_g1_khi_vang_g4(tmp_path):
    (tmp_path / "G1_checkpoint.json").write_text(json.dumps({"design": {"internal_code": "cohort"}}),
                                                 encoding="utf-8", newline="\n")
    assert BS.ma_thiet_ke(tmp_path) == "cohort"


def test_cong_g4_chi_duong_cong_cu_bo_sung():
    """Hướng dẫn của G4-AUTO-10 trỏ công cụ bổ sung, không còn chỉ «sinh lại» (sinh lại làm mất nội dung sửa đổi)."""
    van = (REPO / "tools" / "g4_quality_gate.py").read_text(encoding="utf-8")
    assert "bổ sung bằng g4_bo_sung_muc_19.py" in van


# ── chốt nhất quán: chữ khuôn §19 không phải nguồn bằng chứng của đề tài ─────────────────────────────────────────
def test_trich_dan_khong_dem_dinh_danh_tieu_de_khuon_19(tmp_path, monkeypatch):
    """SAP mang tiêu đề §19 (Gamble 2017, Hiemstra 2019) không bị báo «dẫn nguồn chưa có trong TLTK»; nguồn khác SAP
    dẫn mà TLTK thiếu vẫn bị báo."""
    import test_tong_quan_trich_dan_20261115 as T  # noqa: PLC0415 — dùng lại fixture đề cương sạch

    T._hom_nay(monkeypatch)
    T._sach(tmp_path)
    T._ghi(tmp_path, f"G4_A5_SAP_FINAL_{T.S}.md", f"{G19.TIEU_DE_19}\n\nPhương pháp (PMID 11111111).\n")
    k = T._truc(tmp_path)
    assert "SAP dẫn nguồn chưa có" not in (k.get("ghi_chu") or "")
    T._ghi(tmp_path, f"G4_A5_SAP_FINAL_{T.S}.md", f"{G19.TIEU_DE_19}\n\nTrọng số (doi:10.18637/jss.v009.i08).\n")
    k = T._truc(tmp_path)
    assert "SAP dẫn nguồn chưa có trong TLTK đề cương nộp: 10.18637/jss.v009.i08" in k["ghi_chu"]
    assert "29260229" not in k["ghi_chu"] and "31818263" not in k["ghi_chu"]
