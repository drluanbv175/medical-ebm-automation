"""Đính chính vết kiểm toán hệ thống cho mục kiểm soát thay đổi ghi TRÙNG MÃ — 16/12/2026.

Sự cố thật (16/12/2026): một lượt `khoa_he_thong.py them-thay-doi` ở cây chính đặt tạm sổ TD của một PR chưa gộp để lấy
số kế tiếp, nhưng bản tạm thiếu TD của PR khác ⇒ sự kiện THAY_DOI_HE_THONG #71 mang mã TD-20261215-v1-35 trùng sự kiện
#70 của PR khác. Đối chiếu mục ↔ vết đòi ĐÚNG MỘT sự kiện mỗi mã ⇒ mục thật của PR kia sẽ báo HONG. Vết là chuỗi băm chỉ
nối — không xoá/sửa được. Cách đúng (ALCOA+): giữ bản gốc, nối sự kiện ĐÍNH CHÍNH kèm lý do; bộ đối chiếu chỉ bỏ qua sự
kiện được đính chính khớp stt + bam, và đính chính không bao giờ được làm một mục mất bản ghi duy nhất.
Ngoại tuyến; chỉ dùng tmp_path.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import khoa_he_thong as KH  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

from tests.test_khoa_he_thong_toan_dien_20261211 import TN, Gia, _khoa, _td  # noqa: E402 — dùng lại đồ gá


@pytest.fixture()
def goc(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "config").mkdir()
    return tmp_path


LY_DO = "ghi nhầm số TD do bản sổ tạm thiếu mục của PR khác; mục đúng của thay đổi này mang số kế tiếp"


def _trung_ma(goc: Path) -> tuple[Gia, dict, dict]:
    """Tái hiện sự cố: ghi mục A (TD-…-01), trả bản khoá về trước A (như trả nguyên tệp ở cây chính), ghi mục B cũng ra
    TD-…-01 ⇒ vết có HAI sự kiện cùng mã, bản khoá chỉ giữ mục B."""
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    tep = goc / KH.TEP_KHOA
    truoc = tep.read_bytes()
    a = KH.them_thay_doi(goc, "mục A ghi nhầm số ở cây chính", ["tools/a.py"], [{"loai": "pr", "gia_tri": "x#1"}], TN)
    tep.write_bytes(truoc)
    (goc / KH.THU_MUC_THAY_DOI / f"{a['ma']}.json").unlink()   # 17/12/2026: mục là tệp riêng — trả về trước A
    # Từ 16/12/2026 số TD lấy theo vết (ma_thay_doi_moi) nên không còn tự trùng; tái hiện bản ghi trùng KIỂU CŨ (vết đã
    # có từ trước bản vá) bằng cách ép cấp lại đúng mã của A.
    cap_so = KH.ma_thay_doi_moi
    KH.ma_thay_doi_moi = lambda *_a: a["ma"]
    try:
        b = KH.them_thay_doi(goc, "mục B — thay đổi thật của PR kia", ["tools/*"], [{"loai": "pr", "gia_tri": "x#2"}],
                             TN)
    finally:
        KH.ma_thay_doi_moi = cap_so
    assert a["ma"] == b["ma"]                                                     # tự kiểm: trùng mã thật
    return g, a, b


def _sk(goc: Path, ma: str) -> list[dict]:
    return [e for e in V.su_kien_cua(goc / "qms", KH.TEP_KHOA)
            if e.get("loai") == KH.LOAI_THAY_DOI and (e.get("chi_tiet") or {}).get("ma") == ma]


def test_trung_ma_chua_dinh_chinh_la_hong(goc):
    g, a, _ = _trung_ma(goc)
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any(f"{a['ma']}: 2 sự kiện" in c for c in td["chi_tiet"])


def test_dinh_chinh_ban_ghi_nham_thi_muc_that_khop_vet(goc):
    g, a, _ = _trung_ma(goc)
    nham = _sk(goc, a["ma"])[0]
    sk = KH.dinh_chinh_vet(goc, nham["stt"], LY_DO, TN)
    assert sk["loai"] == "GHI_CHU" and sk["chi_tiet"]["dinh_chinh"] == {"stt": nham["stt"], "bam": nham["bam"],
                                                                         "ma": a["ma"]}
    td = _td(goc, g)
    assert td["trang_thai"] == "CO_KIEM_SOAT"
    assert any(f"sự kiện #{nham['stt']} ({a['ma']}) đã đính chính ở #{sk['stt']}" in c for c in td["chi_tiet"])
    ok, loi, _ = V.kiem_chuoi(goc / "qms")
    assert ok and not loi and len(_sk(goc, a["ma"])) == 2                        # bản gốc còn nguyên trong chuỗi


def test_dinh_chinh_nham_ban_ghi_that_bi_bat(goc):
    # Đính chính nhầm bản ghi của mục THẬT ⇒ sự kiện còn lại không khớp nội dung mục ⇒ vẫn HONG (không che được).
    g, a, _ = _trung_ma(goc)
    that = _sk(goc, a["ma"])[1]
    KH.dinh_chinh_vet(goc, that["stt"], LY_DO, TN)
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("khác vết kiểm toán" in c for c in td["chi_tiet"])


def test_khong_dinh_chinh_ban_ghi_duy_nhat_cua_ma(goc):
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    m = KH.them_thay_doi(goc, "thay đổi duy nhất của mã này", ["tools/a.py"], [{"loai": "pr", "gia_tri": "x#1"}], TN)
    with pytest.raises(ValueError, match="chỉ còn MỘT sự kiện"):
        KH.dinh_chinh_vet(goc, _sk(goc, m["ma"])[0]["stt"], LY_DO, TN)


def test_khong_dinh_chinh_hai_lan_hay_lam_mat_ca_hai(goc):
    g, a, _ = _trung_ma(goc)
    s1, s2 = (e["stt"] for e in _sk(goc, a["ma"]))
    KH.dinh_chinh_vet(goc, s1, LY_DO, TN)
    with pytest.raises(ValueError, match="đã được đính chính"):
        KH.dinh_chinh_vet(goc, s1, LY_DO, TN)
    with pytest.raises(ValueError, match="chỉ còn MỘT sự kiện"):
        KH.dinh_chinh_vet(goc, s2, LY_DO, TN)


@pytest.mark.parametrize("stt_loi", ["khong_ton_tai", "su_kien_khoa", "ly_do_ngan"])
def test_tu_choi_dinh_chinh_sai_dich(goc, stt_loi):
    _trung_ma(goc)
    sk = V.su_kien_cua(goc / "qms", KH.TEP_KHOA)
    khoa = next(e for e in sk if e.get("loai") == KH.LOAI_SU_KIEN)
    # Khớp ĐÚNG thông điệp của từng chốt: sự kiện khoá cũng rơi vào nhánh «chỉ còn MỘT sự kiện» (mã None) nếu thiếu
    # chốt loại — so thông điệp mới bắt được chốt bị gỡ (đột biến KC-KHT-DINH-CHINH-LOAI-DICH).
    stt, ly_do, thong_diep = {
        "khong_ton_tai": (999, LY_DO, "không phải THAY_DOI_HE_THONG"),
        "su_kien_khoa": (khoa["stt"], LY_DO, "không phải THAY_DOI_HE_THONG"),
        "ly_do_ngan": (sk[-1]["stt"], "nhầm", "quá ngắn")}[stt_loi]
    with pytest.raises(ValueError, match=thong_diep):
        KH.dinh_chinh_vet(goc, stt, ly_do, TN)


def test_dinh_chinh_tro_sai_bam_khong_ap(goc):
    # Ghi tay một GHI_CHU «đính chính» bỏ qua công cụ, bam sai ⇒ không áp, ghi chú «trỏ sai», mục vẫn HONG.
    g, a, _ = _trung_ma(goc)
    nham = _sk(goc, a["ma"])[0]
    V.ghi_su_kien(goc / "qms", "GHI_CHU", KH.TEP_KHOA, TN, "đính chính tay sai băm để thử",
                  {"dinh_chinh": {"stt": nham["stt"], "bam": "0" * 64, "ma": a["ma"]}})
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any(f"{a['ma']}: 2 sự kiện" in c for c in td["chi_tiet"])
    loi_vet, ghi_vet = KH.doi_chieu_vet(goc, KH.doc_ban_khoa(goc), True)
    assert loi_vet and any("trỏ sai" in c for c in ghi_vet)


def test_dinh_chinh_tay_ban_ghi_duy_nhat_van_bat_muc_mat_vet(goc):
    # Ghi tay đính chính ĐÚNG bam cho bản ghi duy nhất (lách công cụ) ⇒ mục còn 0 sự kiện ⇒ HONG — không che được mục.
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    m = KH.them_thay_doi(goc, "thay đổi duy nhất của mã này", ["tools/a.py"], [{"loai": "pr", "gia_tri": "x#1"}], TN)
    duy_nhat = _sk(goc, m["ma"])[0]
    V.ghi_su_kien(goc / "qms", "GHI_CHU", KH.TEP_KHOA, TN, "đính chính tay bản ghi duy nhất",
                  {"dinh_chinh": {"stt": duy_nhat["stt"], "bam": duy_nhat["bam"], "ma": m["ma"]}})
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any(f"{m['ma']}: 0 sự kiện" in c for c in td["chi_tiet"])


def test_cli_dinh_chinh_vet(goc, capsys):
    _, a, _ = _trung_ma(goc)
    nham = _sk(goc, a["ma"])[0]
    assert KH.main(["dinh-chinh-vet", "--goc", str(goc), "--stt", str(nham["stt"]), "--ly-do", LY_DO]) == 0
    assert f"cho sự kiện #{nham['stt']}" in capsys.readouterr().out
    assert KH.main(["dinh-chinh-vet", "--goc", str(goc), "--ly-do", LY_DO]) == 3
    assert "cần --stt" in capsys.readouterr().err
