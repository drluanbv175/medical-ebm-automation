"""Ký tự không hiện trong chữ dán từ web, Word, khung chat (27/12/2026, bác sĩ gửi một trang dạy làm sạch ký tự ẩn).

Đo trước khi sửa: chen một khoảng rộng 0 vào «[CẦN…]» là chín cổng tính ô đó đã điền, chen vào số điện thoại là bộ dò
thông tin cá nhân bỏ sót, và ký tự ẩn đi nguyên vào bản gửi tạp chí. Số liệu tự đặt, không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]
import ban_nop_g7 as BN  # noqa: E402
import chuan_trinh_bay as CTB  # noqa: E402
import g0_quality_gate as G0Q  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import g2_quality_gate as G2Q  # noqa: E402
import g3_quality_gate as G3Q  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import g5_quality_gate as G5Q  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import g8_quality_gate as G8Q  # noqa: E402
import g9_quality_gate as G9Q  # noqa: E402
import g10_quality_gate as G10Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import lock_analysis_dataset as KHOA  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import pii_van_ban as PII  # noqa: E402
import placeholder_contract as PC  # noqa: E402
import qms_chung as QMS  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import test_g0_khoa_he_dot_bien_20261208 as T0  # noqa: E402
import test_g1_khoa_he_dot_bien_20261208 as T1  # noqa: E402
import test_g2_hoan_thien_20261004 as T2  # noqa: E402
import test_g3_quality_gate as T3  # noqa: E402
import test_g4_khoa_he_dot_bien_20261208 as T4  # noqa: E402
import test_g5_hoan_thien_20261004 as T5  # noqa: E402
import test_g7_khoa_he_dot_bien_20261208 as T7  # noqa: E402
import test_g10_de_cuong_nop_hoi_dong_20261015 as T10  # noqa: E402

from tests.test_ban_nop_g7_20261223 import MA as MA_BN  # noqa: E402
from tests.test_ban_nop_g7_20261223 import VAN, out  # noqa: E402, F401
from tests.test_g6_quality_gate_20260815 import de_tai_g6  # noqa: E402, F401

RONG_0 = "\u200b"
KHONG_HIEN = ("\u00ad", RONG_0, "\u200d", "\u200e", "\u202e", "\u2060", "\u2066", "\ufeff", "\U000e0041")
O_CHO = "[CẦN BÁC SĨ ẤN ĐỊNH]"


def _chen(chu: str, cum: str = "[CẦN") -> str:
    """Chen một khoảng rộng 0 vào sau hai ký tự đầu của mọi chỗ có `cum`."""
    assert cum in chu, cum
    return chu.replace(cum, cum[:2] + RONG_0 + cum[2:])


# ───────────────────────── hàm chung ─────────────────────────
@pytest.mark.parametrize("an", KHONG_HIEN, ids=lambda c: f"U+{ord(c):04X}")
def test_bo_tung_loai_ky_tu_khong_hien(an):
    assert PC.chu_sach(f"Tỷ lệ{an} đạt") == "Tỷ lệ đạt"
    assert PC.co_o_trong(f"[C{an}ẦN BÁC SĨ ẤN ĐỊNH]") and not PC.co_noi_dung_that(an)


def test_giu_chu_nguoi_doc_thay_va_ghep_dau_tach_roi():
    chu = "⚠\ufe0f 1\u00a0234 người, 10⁵ tế bào, «đạt»"
    assert PC.chu_sach(chu) == chu
    tach = unicodedata.normalize("NFD", "Tỷ lệ")
    assert PC.chu_sach(tach) == "Tỷ lệ" == PC.chu_sach(tach[:2] + RONG_0 + tach[2:])


@pytest.mark.parametrize("ham", [G0Q._present, G1Q._present, G2Q._real_text, G3Q._present, G3Q._co_chu, G4Q._present,
                                 G7Q._present, G8Q._present, G9Q._real_text, G10Q._real_text, KHOA._is_filled,
                                 NQ._co_that, HD.co_noi_dung, QD.co_noi_dung],
                         ids=lambda f: f"{f.__module__}.{f.__name__}")
def test_o_cho_co_ky_tu_an_khong_duoc_tinh_la_da_dien(ham):
    """29/12/2026: `_present` của G3, G4 gọi thêm hợp đồng ô trống chung, hàm ấy tự làm sạch chữ, nên bỏ lớp làm sạch
    của riêng cổng thì các ca cũ vẫn xanh. Hai ca chỉ lớp của cổng giữ: `G3Q._co_chu` (chỗ so bản ghim với bản tính) và
    ô chờ gõ không dấu mà hợp đồng chung chưa nhận (G4)."""
    assert not ham(RONG_0) and not ham(_chen(O_CHO)) and not ham(unicodedata.normalize("NFD", O_CHO))
    assert ham("Tỷ lệ" + RONG_0 + " đạt")
    if ham is G4Q._present:
        khong_dau = "[can lam ro bien delta]"
        assert not ham(khong_dau) and not ham(_chen(khong_dau, "[can"))


def test_ly_do_chi_co_ky_tu_an_khong_phai_la_ly_do():
    assert not QMS.co_noi_dung(RONG_0) and QMS.co_noi_dung("Sửa mục 3")


def test_bo_do_thong_tin_ca_nhan_khong_bi_ky_tu_an_qua_mat():
    assert [x.loai for x in PII.quet_pii_van_ban("Gọi 0912" + RONG_0 + "345678")] == ["số điện thoại"]
    assert PII.co_nhan("Số C" + RONG_0 + "CCD: …", "cccd") and PII.nhan_so_ho_so("Số hồ s" + RONG_0 + "ơ: 12345")
    assert not PII.quet_pii_van_ban("Mã IRB-0912" + RONG_0 + "345678", mien=["IRB-0912345678"])


# ───────────────────────── từng cổng ─────────────────────────
def test_g0_de_muc_co_ky_tu_an_van_la_de_muc_do():
    chu, muc = T0._artifact_text(), G0Q.REQUIRED_A1_SECTIONS[0]
    cp, meta = T0._checkpoint(), {"gate_params": {"G0": T0._confirmed_g0_meta()}}
    sach, an = (G0Q.evaluate_g0_quality(checkpoint=cp, meta=meta, artifact_text=c, registry_check=cp["registry_check"])
                for c in (chu, _chen(chu, muc)))
    assert an["automatic_criteria"] == sach["automatic_criteria"]


def test_g1_phan_tich_trai_thiet_ke_van_bi_chan(tmp_path):
    a2 = T1._a2_text() + f"\nPhân tích chính: Co{RONG_0}x regression\n"
    r = T1._cham_a2(tmp_path, a2, design=T1._design_bc(), meta=T1._meta_bc("none"))
    assert T1._row(r, "G1-AUTO-04c")["status"] == "BLOCK"


def test_g2_ho_so_dao_duc_con_o_cho_va_thong_tin_ca_nhan(tmp_path):
    goi = T2._package()
    assert not G2Q.kiem_liem_chinh_noi_dung(goi)
    assert G2Q.kiem_liem_chinh_noi_dung(goi + f"\nSố CCCD: 0790{RONG_0}90123456\n")
    assert G2Q.unresolved_critical_placeholders(goi + "\nĐịa điểm: " + _chen(O_CHO) + "\n")
    ke_hoach = "# Kế hoạch\n\n" + "".join(f"## {so}. {ten}\n\nNội dung.\n\n" for so, ten in G2Q.MUC_KE_HOACH_AN_TOAN)
    tep, ket = tmp_path / G2Q.ten_ke_hoach_an_toan("S"), []
    for chu in (ke_hoach, _chen(ke_hoach, "## ")):
        tep.write_text(chu, encoding="utf-8", newline="\n")
        ket.append(G2Q.kiem_ke_hoach_an_toan(tmp_path, "S", "rct", T2._meta()))
    assert ket[0] == ket[1] and "thiếu mục" not in ket[0][1]


def test_g3_bang_do_nhay_van_doc_duoc(tmp_path):
    chu = T3._artifact()
    sach, an = (T3._evaluate(tmp_path, artifact=c) for c in (chu, _chen(chu, "PHÂN TÍCH ĐỘ NHẠY")))
    assert an["automatic_criteria"] == sach["automatic_criteria"]


def test_g4_muc_sap_van_doc_duoc_va_dau_noi_dung_tinh_tren_chu_goc(monkeypatch):
    chu = T4._sap()
    sach, an = (T4._cham(c) for c in (chu, _chen(chu, "### §6")))
    assert an["automatic_criteria"] == sach["automatic_criteria"]
    thay = []
    monkeypatch.setattr(G4Q, "dau_van_tay_g4", lambda c: thay.append(c) or "x")
    T4._cham(_chen(chu, "### §6"))
    assert thay and set(thay) == {_chen(chu, "### §6")}


def test_g5_kich_ban_va_ban_go_bang(tmp_path):
    tep = tmp_path / "a.md"
    tep.write_text(_chen(O_CHO), encoding="utf-8", newline="\n")
    assert G5Q._contains_placeholder([tep])
    ra = tmp_path / "dt"
    ra.mkdir()
    du_lieu = T5._csv(tmp_path / "dl.csv", T5._NGUON_DT)
    T5._ghi_ban_go_bang(ra, {**T5._SACH, "T01": f"Người tham gia đọc số 0912{RONG_0}345678 để hẹn."})
    assert any(x.startswith("T01:pii_") for x in G5Q.danh_gia_transcript(ra, du_lieu)["issues"])


def _diem_g6(study: str, thu_muc: Path, goc: Path) -> list:
    bao = G6Q.evaluate_study(study, thu_muc, write=False, repo_root=goc)
    return [(x["id"], x["pass"]) for x in bao["checks"]]


def test_g5_g6_tren_mot_de_tai_du_bo(de_tai_g6):  # noqa: F811
    study, thu_muc, goc = de_tai_g6
    dmp = next(thu_muc.glob("G5_A6_*.md"))
    dmp.write_text(_chen(dmp.read_text(encoding="utf-8"), G5Q._REQUIRED_DMP_TOKENS[0]), encoding="utf-8", newline="\n")
    muc = {x["id"]: x["status"] for x in G5Q.evaluate_study(study, thu_muc, repo_root=goc)["automatic_criteria"]}
    # nội dung kế hoạch dữ liệu vẫn đọc được; tệp đã khoá mà sửa thì tiêu chí mã băm chặn, đúng như trước
    assert muc["G5-AUTO-03"] == "PASS" and muc["G5-AUTO-09"] == "BLOCK"
    tep = next(p for p in sorted((thu_muc / "scripts").glob("03_*.R")))
    goc_r, ra = tep.read_text(encoding="utf-8"), []
    sach = _diem_g6(study, thu_muc, goc)
    for nhan in ("[CẦN TÊN BIẾN]", _chen("[CẦN TÊN BIẾN]")):
        tep.write_text(goc_r + f'\ncum <- "{nhan}"\n', encoding="utf-8", newline="\n")
        ra.append(_diem_g6(study, thu_muc, goc))
    assert ra[0] == ra[1] != sach


def test_g7_ban_thao_con_o_cho(tmp_path, monkeypatch):
    chu = T7._ban_thao(them_pp=f"\n{O_CHO}")
    sach, an = (T7._cham(c) for c in (chu, _chen(chu)))
    assert T7._ck(an, "G7-AUTO-05") == T7._ck(sach, "G7-AUTO-05") and T7._ck(an, "G7-AUTO-05")["status"] != "PASS"
    assert T7._cham(_chen(chu, "III. KẾT QUẢ"))["automatic_criteria"] == sach["automatic_criteria"]
    (tmp_path / "G7_A8_MANUSCRIPT_ZZ.md").write_text(_chen(chu), encoding="utf-8", newline="\n")
    nhan = {}
    monkeypatch.setattr(G7Q, "evaluate_g7_quality", lambda **kw: nhan.update(kw) or {"status": "X"})
    G7Q.evaluate_study("ZZ", tmp_path, write=False)
    assert nhan["manuscript_text"] == chu


def test_g8_quet_ban_thao():
    chu = T7._ban_thao(them_pp=f"\n{O_CHO}\nKết quả do agent tra-cuu-chung-cu tổng hợp.")
    an = _chen(_chen(chu), "tra-cuu-chung-cu")
    assert G8Q.manuscript_residues(an) == G8Q.manuscript_residues(chu) != []
    assert G8Q.scan_internal_traces(an) == G8Q.scan_internal_traces(chu) != []


def test_g9_g10_tai_lieu_nop(tmp_path):
    tep = tmp_path / "thu.md"
    tep.write_text(f"Liên hệ 0912{RONG_0}345678\n", encoding="utf-8", newline="\n")
    assert G9Q.quet_lien_he(tep)[0] is True and G10Q.quet_lien_he(tep)[0] is True
    assert G10Q._co_lien_lac_ca_nhan(f"Liên hệ 0912{RONG_0}345678")
    thu, soat = tmp_path / "bia.md", tmp_path / "soat.md"
    soat.write_text("Bản soát.\n", encoding="utf-8", newline="\n")
    goi = {**dict.fromkeys(("integrity_package", "manuscript", "reporting_checklist", "citation_verification",
                            "citation_retraction_receipt", "citation_metadata_receipt", "publication_readiness"), tep),
           "presubmission_review": soat, "cover_letter": thu}
    for chu, co in (("Kính gửi ban biên tập.", False), (_chen(O_CHO), True), (f"chain{RONG_0}-of-thought", True)):
        thu.write_text(chu, encoding="utf-8", newline="\n")
        assert ("cover_letter" in G9Q._documents_clean(goi)[1]) is co, chu
    for cach in ({"nop_md": T10.SACH + _chen(O_CHO)}, {"nop_docx": T10.SACH + _chen(O_CHO)}):
        d = tmp_path / next(iter(cach))
        d.mkdir()
        dat, chung_cu = T10._sach(T10._goi(d, **cach))
        assert not dat and "irb_protocol" in chung_cu, chung_cu
    d = tmp_path / "lap"
    d.mkdir()
    tep_dc = T10._goi(d)
    p = tep_dc["final_protocol_md"]
    p.write_text(p.read_text(encoding="utf-8") + f"\nchain{RONG_0}-of-thought\n", encoding="utf-8", newline="\n")
    assert not T10._sach(tep_dc)[0]


# ───────────────────────── bản gửi đi ─────────────────────────
def test_ban_gui_tap_chi_va_tep_word_khong_con_ky_tu_an(out, monkeypatch):  # noqa: F811
    sach = BN.ban_sach(VAN, out, MA_BN)[0]
    an = _chen(_chen(VAN, "## III. KẾT QUẢ"), "Nhóm 1")
    assert BN.ban_sach(an, out, MA_BN)[0] == sach
    goc = BN._dong_bo_chuan_bao_cao
    monkeypatch.setattr(BN, "_dong_bo_chuan_bao_cao", lambda s, d: goc(s, d) + "Tên bài\u00ad từ kho.\n")
    assert "Tên bài từ kho." in BN.ban_sach(VAN, out, MA_BN)[0]
    assert CTB.lam_sach_van_ban("a\u2060b\u00adc\ufeffd\u200be ⚠\ufe0f") == CTB.lam_sach_van_ban("abcde ⚠\ufe0f")
