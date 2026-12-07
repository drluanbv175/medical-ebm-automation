# -*- coding: utf-8 -*-
"""Lớp chữ OCR cho bản quét không có lớp chữ — `chep_toan_van_tltk.py --ocr` + `kiem_so_lieu_toan_van` (07/12/2026).

Đo thật 07/12/2026 (C1a): TLTK 2 (QĐ 56/QĐ-BYT) là bản quét 22 trang không có lớp chữ ⇒ vế «100% cơ sở … đo lường hằng
năm [2]» mãi «chưa đối chiếu được», ô DC-SO-LIEU-TOAN-VAN ⚪ (24/25) chặn khoá G0 v2 — dù agent đã đọc ảnh trang và phân
xử «ủng hộ» (30/11). Thử Vision của macOS trên chính bản quét: 22 trang, ~55 giây, ra nguyên văn câu được dẫn.

Kiểm HÀNH VI bằng bộ đọc PDF giả và bộ OCR giả (ngoại tuyến, không chạy Vision, không đọc dữ liệu đề tài thật): tệp kèm
chỉ có hiệu lực khi băm trùng PDF; PDF gốc không bị sửa; PDF có lớp chữ thắng tệp kèm; máy không OCR được ⇒ mã 2.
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

ST = "de-tai-quet"
MD = """# ĐẶT VẤN ĐỀ

Bộ Y tế đặt chỉ tiêu 100% cơ sở công lập đo lường hằng năm [1].

# ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP

Mô tả.

# TÀI LIỆU THAM KHẢO

1. Bộ Y tế. Quyết định số 56/QĐ-BYT ban hành Hướng dẫn phương pháp đo lường sự hài lòng. Hà Nội: Bộ Y tế; 2024.
"""
TRANG_OCR = ["BỘ Y TẾ\nSố: 56/QĐ-BYT",
             "c) Chỉ tiêu thực hiện\n- Hằng năm, 100% các cơ sở khám chữa bệnh công lập và trạm y tế "
             "thực hiện đo lường"]


def _de_tai(tmp_path: Path, monkeypatch, lop_chu: dict | None = None):
    """Đề tài giả: TLTK-1.pdf là bản quét (bộ đọc PDF giả trả rỗng trừ tệp khai trong `lop_chu`)."""
    out = tmp_path / "exports" / ST
    tv = out / "toan_van_tltk"
    tv.mkdir(parents=True)
    (out / f"DE_CUONG_NOP_HOI_DONG_{ST}.md").write_text(MD, encoding="utf-8", newline="\n")
    pdf = tv / "TLTK-1.pdf"
    pdf.write_bytes(b"%PDF-1.4 anh quet 22 trang")
    bang = lop_chu or {}
    monkeypatch.setattr(KSL, "_van_pdf", lambda p: bang.get(Path(p).name, ""))
    return out, pdf


def _ocr_gia(trang=TRANG_OCR, goi: list | None = None):
    def ocr(p):
        if goi is not None:
            goi.append(Path(p).name)
        return {"so_trang": len(trang), "trang": [{"trang": i + 1, "van": v} for i, v in enumerate(trang)]}
    return ocr


def _may_ok():
    return None


# ── bộ ghi: chep_toan_van_tltk --ocr ───────────────────────────────────────────────────────────────────────────────
def test_chay_kho_chi_liet_ke_khong_ghi(tmp_path, monkeypatch):
    out, pdf = _de_tai(tmp_path, monkeypatch)
    goi: list = []
    bc = C.ocr_ban_quet(out, ap_dung=False, ocr=_ocr_gia(goi=goi), kiem_may=_may_ok)
    assert bc["can_ocr"] == ["toan_van_tltk/TLTK-1.pdf"] and not goi
    assert not KSL.tep_ocr(pdf).exists() and C.ma_thoat_ocr(bc, da_ap_dung=False) == 0


def test_ap_dung_ghi_tep_kem_bam_trung_va_khong_sua_pdf(tmp_path, monkeypatch):
    out, pdf = _de_tai(tmp_path, monkeypatch)
    bam_truoc = KSL.sha256_tep(pdf)
    bc = C.ocr_ban_quet(out, ap_dung=True, ocr=_ocr_gia(), kiem_may=_may_ok, luc="2026-12-07T20:00:00")
    assert bc["da_ocr"] == ["toan_van_tltk/TLTK-1.pdf"] and bc["can_ocr"] == [] and bc["loi"] == []
    d = json.loads(KSL.tep_ocr(pdf).read_text(encoding="utf-8"))
    assert (d["schema"], d["tep_pdf"], d["sha256_pdf"], d["so_trang"]) == (KSL.SCHEMA_OCR, "TLTK-1.pdf", bam_truoc, 2)
    assert "Vision" in d["cong_cu"] and d["gioi_han"]
    assert KSL.sha256_tep(pdf) == bam_truoc, "PDF gốc không được sửa"
    assert C.ma_thoat_ocr(bc, da_ap_dung=True) == 0


def test_bo_qua_pdf_co_lop_chu_va_pdf_da_co_ocr(tmp_path, monkeypatch):
    out, _pdf = _de_tai(tmp_path, monkeypatch, lop_chu={"DOI-10.1000_x.pdf": "Full text " * 50})
    (out / "toan_van_tltk" / "DOI-10.1000_x.pdf").write_bytes(b"%PDF-1.4 co lop chu")
    C.ocr_ban_quet(out, ap_dung=True, ocr=_ocr_gia(), kiem_may=_may_ok)
    goi: list = []
    bc = C.ocr_ban_quet(out, ap_dung=True, ocr=_ocr_gia(goi=goi), kiem_may=_may_ok)
    assert bc["co_lop_chu"] == ["toan_van_tltk/DOI-10.1000_x.pdf"]
    assert bc["da_co_ocr"] == ["toan_van_tltk/TLTK-1.pdf"] and goi == [], "không OCR lại tệp đã có tệp kèm hợp lệ"


def test_may_khong_ocr_duoc_ma_2_va_khong_ghi(tmp_path, monkeypatch):
    out, pdf = _de_tai(tmp_path, monkeypatch)
    bc = C.ocr_ban_quet(out, ap_dung=True, ocr=_ocr_gia(), kiem_may=lambda: "OCR cần macOS (Vision) — máy này là win32")
    assert C.ma_thoat_ocr(bc, da_ap_dung=True) == 2 and not KSL.tep_ocr(pdf).exists()


def test_khong_phai_mac_thi_bo_ocr_vision_tu_choi(monkeypatch):
    monkeypatch.setattr(C.sys, "platform", "win32")
    assert "macOS" in (C.co_the_ocr() or "")
    with pytest.raises(C.KhongOcrDuoc):
        C.chay_ocr_vision(Path("khong-can.pdf"))


def test_ocr_khong_ra_chu_la_loi_khong_ghi(tmp_path, monkeypatch):
    out, pdf = _de_tai(tmp_path, monkeypatch)
    bc = C.ocr_ban_quet(out, ap_dung=True, ocr=_ocr_gia(trang=["", "  "]), kiem_may=_may_ok)
    assert bc["loi"] and not KSL.tep_ocr(pdf).exists() and C.ma_thoat_ocr(bc, da_ap_dung=True) == 1


def test_main_ocr_chay_kho_json(tmp_path, monkeypatch, capsys):
    out, _pdf = _de_tai(tmp_path, monkeypatch)
    monkeypatch.setattr(C, "co_the_ocr", _may_ok)
    ma = C.main(["--study", ST, "--goc", str(tmp_path), "--ocr", "--json"])
    d = json.loads(capsys.readouterr().out)
    assert ma == 0 and d["can_ocr"] == ["toan_van_tltk/TLTK-1.pdf"] and d["ap_dung"] is False


# ── bộ đọc: kiem_so_lieu_toan_van ──────────────────────────────────────────────────────────────────────────────────
def test_tep_kem_bam_lech_hoac_sai_schema_thi_khong_dung(tmp_path, monkeypatch):
    out, pdf = _de_tai(tmp_path, monkeypatch)
    C.ocr_ban_quet(out, ap_dung=True, ocr=_ocr_gia(), kiem_may=_may_ok)
    assert "100%" in KSL.van_ocr(pdf)
    t = KSL.tep_ocr(pdf)
    d = json.loads(t.read_text(encoding="utf-8"))
    t.write_text(json.dumps({**d, "schema": "khac/v0"}), encoding="utf-8", newline="\n")
    assert KSL.van_ocr(pdf) == ""
    t.write_text(json.dumps(d), encoding="utf-8", newline="\n")
    pdf.write_bytes(b"%PDF-1.4 ban quet KHAC")  # PDF đổi ⇒ tệp kèm cũ hết hiệu lực
    assert KSL.van_ocr(pdf) == ""


def test_pdf_co_lop_chu_thang_tep_kem_ocr(tmp_path, monkeypatch):
    out, pdf = _de_tai(tmp_path, monkeypatch)
    C.ocr_ban_quet(out, ap_dung=True, ocr=_ocr_gia(), kiem_may=_may_ok)
    monkeypatch.setattr(KSL, "_van_pdf", lambda p: "lop chu that cua PDF")
    tep, van = KSL.tep_va_van_toan_van(out, {"so": "1", "pmid": None, "doi": None}, None)
    assert (tep, van) == (pdf, "lop chu that cua PDF")


def test_o_ma_tran_doi_chieu_duoc_qua_ocr_va_neu_ro_nguon(tmp_path, monkeypatch):
    import tam_nguyen_tac_de_cuong as T
    out, _pdf = _de_tai(tmp_path, monkeypatch)

    class _Ctx:
        md, out_dir, study = MD, out, ST
    (truoc,) = T.do_so_lieu_toan_van(_Ctx())
    assert truoc.trang_thai == T.CHUA_DO and any("--ocr" in c for c in truoc.chi_tiet)
    C.ocr_ban_quet(out, ap_dung=True, ocr=_ocr_gia(), kiem_may=_may_ok)
    (sau,) = T.do_so_lieu_toan_van(_Ctx())
    assert sau.trang_thai == T.XANH, sau.chi_tiet
    assert any("lớp chữ OCR" in c and "[1]" in c for c in sau.chi_tiet), "phải nêu rõ tài liệu đối chiếu qua OCR"


def test_ocr_sai_so_thi_van_chua_thay(tmp_path, monkeypatch):
    """Lớp chữ OCR không chứa con số được dẫn ⇒ «chưa thấy» (⚪), không bao giờ xanh."""
    import tam_nguyen_tac_de_cuong as T
    out, _pdf = _de_tai(tmp_path, monkeypatch)
    C.ocr_ban_quet(out, ap_dung=True, ocr=_ocr_gia(trang=["Hằng năm, 90% các cơ sở"]), kiem_may=_may_ok)

    class _Ctx:
        md, out_dir, study = MD, out, ST
    (kq,) = T.do_so_lieu_toan_van(_Ctx())
    assert kq.trang_thai == T.CHUA_DO
