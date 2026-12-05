"""Kiểm toán hệ nghiên cứu 05/12/2026, việc M9 — công cụ kiểm exports không được giấu cảnh báo.

Ca thật: `exports/` 355 tài liệu, 33 cảnh báo; bản chữ chỉ in 12 rồi «… và 21 cảnh báo nữa», không cờ nào xem đủ.
Vá: luôn in bảng đếm theo mã, `--tat-ca` in đủ, `--json` đủ mọi phát hiện (cùng mã thoát). Luật disclaimer miễn BẢN
LƯU dưới `exports/` (thư mục `_…`, lưu trữ băm `qms/luu_tru/` — bất biến theo P-13); tài liệu hiện hành vẫn bị bắt,
các luật khác vẫn áp cho bản lưu. Gọi thẳng main()/check_file() thật trên cây tạm.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import verify_exports_integrity as VEI  # noqa: E402

NHAN = "Cần bác sĩ kiểm chứng.\n"


def _ghi(p: Path, noi_dung: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(noi_dung, encoding="utf-8", newline="\n")
    return p


def _cay_nhieu_canh_bao(goc: Path, so: int = 15) -> Path:
    """`so` tài liệu hiện hành thiếu nhãn + 1 tài liệu có email (EXP-PII) ⇒ so + 1 cảnh báo."""
    ex = goc / "exports" / "de-tai-a"
    for i in range(so):
        _ghi(ex / f"TAI_LIEU_{i:02d}.md", f"# Tài liệu {i}\n")
    _ghi(ex / "LIEN_HE.md", NHAN + "Liên hệ: nguoi.that@vidu.vn\n")
    return goc / "exports"


def _chay(monkeypatch, capsys, *doi_so):
    monkeypatch.setattr(sys, "argv", ["verify_exports_integrity.py", *doi_so])
    ma = VEI.main()
    return ma, capsys.readouterr().out


# ---- in đủ / bảng đếm ----------------------------------------------------------------------------------------------
def test_mac_dinh_cat_nhung_luon_co_bang_dem_va_chi_cach_xem_du(tmp_path, monkeypatch, capsys):
    goc = _cay_nhieu_canh_bao(tmp_path)
    ma, out = _chay(monkeypatch, capsys, "--path", str(goc))
    assert ma == 0
    assert "CẢNH BÁO (16)" in out
    assert "theo mã: EXP-NO-DISCLAIMER 15 · EXP-PII 1" in out
    assert out.count("[EXP-") == VEI.GIOI_HAN_IN_CANH_BAO
    assert "và 4 cảnh báo nữa" in out and "--tat-ca" in out


def test_tat_ca_in_du_moi_canh_bao(tmp_path, monkeypatch, capsys):
    goc = _cay_nhieu_canh_bao(tmp_path)
    ma, out = _chay(monkeypatch, capsys, "--path", str(goc), "--tat-ca")
    assert ma == 0
    assert out.count("[EXP-") == 16
    assert "cảnh báo nữa" not in out


def test_json_du_moi_phat_hien_va_dem_theo_ma(tmp_path, monkeypatch, capsys):
    goc = _cay_nhieu_canh_bao(tmp_path)
    ma, out = _chay(monkeypatch, capsys, "--path", str(goc), "--json")
    d = json.loads(out)
    assert ma == 0 and d["ma_thoat"] == 0
    assert d["files_checked"] == 16
    assert len(d["warnings"]) == 16 and d["blocking"] == []
    assert d["dem_canh_bao_theo_ma"] == {"EXP-NO-DISCLAIMER": 15, "EXP-PII": 1}
    assert {"file", "line", "code", "message", "evidence"} <= set(d["warnings"][0])


def test_json_giu_ma_thoat_chan(tmp_path, monkeypatch, capsys):
    f = _ghi(tmp_path / "exports" / "de-tai-a" / "BANG.md", NHAN + "| n =, |\n")
    ma, out = _chay(monkeypatch, capsys, "--path", str(f), "--json")
    d = json.loads(out)
    assert ma == 1 and d["ma_thoat"] == 1
    assert d["dem_chan_theo_ma"].get("EXP-PLACEHOLDER-BROKEN") == 1


def test_json_khi_khong_co_tai_lieu(tmp_path, monkeypatch, capsys):
    rong = tmp_path / "exports"
    rong.mkdir()
    ma, out = _chay(monkeypatch, capsys, "--path", str(rong), "--json")
    assert ma == 0 and json.loads(out)["files_checked"] == 0


def test_dem_theo_ma_sap_nhieu_truoc():
    fs = [VEI.Finding("a", 1, "B", "m"), VEI.Finding("a", 1, "A", "m"), VEI.Finding("a", 1, "B", "m")]
    assert list(VEI.dem_theo_ma(fs).items()) == [("B", 2), ("A", 1)]


# ---- miễn nhãn cho bản lưu ---------------------------------------------------------------------------------------
def _thieu_nhan(p: Path) -> bool:
    rep = VEI.Report()
    VEI.check_file(p, rep)
    return any(f.code == "EXP-NO-DISCLAIMER" for f in rep.findings)


@pytest.mark.parametrize("duong", [
    "exports/de-tai-a/_sao_luu/BAN_THAO.bak-20261120.md",
    "exports/de-tai-a/tap_chi/X/_sao_luu/THU.bak.md",
    "exports/de-tai-a/pha_cong_cu/_ban_luu_truoc_bo_sung/PHIEU.md",
    "exports/de-tai-a/qms/luu_tru/G3/v1/G3_BO_BIEN.md",
])
def test_ban_luu_duoi_exports_mien_nhan(tmp_path, duong):
    assert not _thieu_nhan(_ghi(tmp_path / duong, "# Bản lưu\n"))


@pytest.mark.parametrize("duong", [
    "exports/de-tai-a/G3_BO_BIEN.md",
    "exports/de-tai-a/qms/G3_BO_BIEN.md",            # qms nhưng không phải luu_tru
    "exports/de-tai-a/luu_tru/G3_BO_BIEN.md",        # luu_tru nhưng không dưới qms
    "_kho_ca_nhan/exports/de-tai-a/G3_BO_BIEN.md",   # tổ tiên `_` NGOÀI exports không miễn
    "_kho/khong-qua-exports/TAI_LIEU.md",            # không đi qua exports ⇒ không miễn
])
def test_tai_lieu_hien_hanh_van_bi_bat(tmp_path, duong):
    assert _thieu_nhan(_ghi(tmp_path / duong, "# Hiện hành\n"))


def test_ban_luu_van_bi_kiem_pii(tmp_path):
    p = _ghi(tmp_path / "exports" / "de-tai-a" / "_sao_luu" / "LIEN_HE.md", "Liên hệ: nguoi.that@vidu.vn\n")
    rep = VEI.Report()
    VEI.check_file(p, rep)
    assert any(f.code == "EXP-PII" for f in rep.findings)
