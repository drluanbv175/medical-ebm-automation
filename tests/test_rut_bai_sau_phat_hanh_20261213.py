# -*- coding: utf-8 -*-
"""Rút bài SAU phát hành (G10 đã khoá) — công cụ `tools/rut_bai_sau_phat_hanh.py` + phép đo ⑯ của Research Governor.

Bác sĩ 13/12/2026: «Nếu cổng nào chưa đạt 100% hãy hoàn thiện cho đạt 100% giúp tôi». Hướng hoàn thiện G10 của khung
cổng (bác sĩ duyệt 30/11/2026) đòi đo lại rút bài «định kỳ sau phát hành»; trước đó chỉ có kiểm lúc PI ký
(G10-AUTO-05). Test giữ: (1) gộp bất đối xứng — tín hiệu dương luôn nhận, chỉ «ok» là sạch, không đọc được ≠ sạch;
(2) hạn biên nhận dùng chung một nguồn với G10-AUTO-05; (3) Governor chỉ gọi khi G10 đã khoá, phân loại đúng nhóm
việc, mã lệch ⇒ ⚪. Ngoại tuyến.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
import run_g10_assemble as G10  # noqa: E402
import rut_bai_sau_phat_hanh as RB  # noqa: E402
import test_governor_nghien_cuu_20261201 as TG  # noqa: E402

BAY_GIO = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
ST = "de-tai-thu"


def _bien_nhan(d: Path, ket: dict, tuoi_ngay: float = 3, pmids=None) -> None:
    moc = (BAY_GIO - timedelta(days=tuoi_ngay)).isoformat().replace("+00:00", "Z")
    bn = {"checked_at_utc": moc, "pmids_checked": list(pmids if pmids is not None else ket),
          "all_clean": all(v == "ok" for v in ket.values()), "results": {p: {"status": s} for p, s in ket.items()}}
    (d / RB.TEP_BIEN_NHAN).write_text(json.dumps(bn), encoding="utf-8", newline="\n")


def _kiem(d: Path, khoa: bool = True) -> dict:
    return RB.kiem(ST, d, g10_da_khoa=khoa, bay_gio=BAY_GIO)


# ── Công cụ ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g10_chua_khoa_khong_ap_dung_ke_ca_khi_khong_co_bien_nhan(tmp_path):
    kq = _kiem(tmp_path, khoa=False)
    assert kq["ket"] == RB.KHONG_AP_DUNG and RB.MA_THOAT[kq["ket"]] == 0
    assert "G10-AUTO-05" in kq["ly_do"]


def test_con_han_moi_pmid_ok(tmp_path):
    _bien_nhan(tmp_path, {"111": "ok", "222": "ok"}, tuoi_ngay=10)
    kq = _kiem(tmp_path)
    assert kq["ket"] == RB.CON_HAN and RB.MA_THOAT[kq["ket"]] == 0
    assert kq["han_ngay"] == G10.A12_RUT_BAI_HAN_NGAY and kq["so_pmid"] == 2
    assert kq["bai_rut"] == [] and kq["chua_kiem_duoc"] == []


def test_qua_han_dung_chung_han_voi_g10_auto_05(tmp_path):
    _bien_nhan(tmp_path, {"111": "ok"}, tuoi_ngay=G10.A12_RUT_BAI_HAN_NGAY + 5)
    kq = _kiem(tmp_path)
    assert kq["ket"] == RB.QUA_HAN and RB.MA_THOAT[kq["ket"]] == 1
    assert "ngày" in kq["ly_do"]
    assert kq["lenh"] == f"python3 tools/check_citation_retraction.py --study {ST} --pmids 111"
    assert (ROOT / "tools" / "check_citation_retraction.py").is_file()


@pytest.mark.parametrize("trang_thai", ["unknown", "error", "", None])
def test_trang_thai_khac_ok_khong_bao_gio_la_sach(tmp_path, trang_thai):
    _bien_nhan(tmp_path, {"111": "ok", "222": trang_thai}, tuoi_ngay=2)
    kq = _kiem(tmp_path)
    assert kq["ket"] == RB.QUA_HAN
    assert kq["chua_kiem_duoc"] == ["222"]
    assert "không coi là sạch" in kq["ly_do"]


def test_pmid_trong_danh_sach_ma_thieu_ket_qua_la_chua_kiem(tmp_path):
    _bien_nhan(tmp_path, {"111": "ok"}, tuoi_ngay=2, pmids=["111", "333"])
    kq = _kiem(tmp_path)
    assert kq["ket"] == RB.QUA_HAN and kq["chua_kiem_duoc"] == ["333"]


@pytest.mark.parametrize("duong", ["retracted", "expression_of_concern"])
def test_tin_hieu_duong_thang_ca_bien_nhan_con_han(tmp_path, duong):
    assert RB.DUONG_TINH == {"retracted", "expression_of_concern"}
    _bien_nhan(tmp_path, {"111": "ok", "222": duong, "333": "unknown"}, tuoi_ngay=1)
    kq = _kiem(tmp_path)
    assert kq["ket"] == RB.CO_BAI_RUT and RB.MA_THOAT[kq["ket"]] == 1
    assert kq["bai_rut"] == ["222"] and "222" in kq["ly_do"] and "PI" in kq["ly_do"]


def test_tin_hieu_duong_thang_ca_bien_nhan_qua_han(tmp_path):
    _bien_nhan(tmp_path, {"222": "retracted"}, tuoi_ngay=400)
    assert _kiem(tmp_path)["ket"] == RB.CO_BAI_RUT


def test_khong_co_bien_nhan_la_khong_do(tmp_path):
    kq = _kiem(tmp_path)
    assert kq["ket"] == RB.KHONG_DO and RB.MA_THOAT[kq["ket"]] == 2
    assert "không đo được ≠ sạch" in kq["ly_do"]


@pytest.mark.parametrize("noi_dung", ["{hỏng", json.dumps([1, 2]), json.dumps({"results": {}, "pmids_checked": []}),
                                      json.dumps({"results": "x", "pmids_checked": ["1"]})])
def test_bien_nhan_hong_hoac_rong_la_khong_do(tmp_path, noi_dung):
    (tmp_path / RB.TEP_BIEN_NHAN).write_text(noi_dung, encoding="utf-8", newline="\n")
    assert _kiem(tmp_path)["ket"] == RB.KHONG_DO


def test_moc_kiem_khong_doc_duoc_la_qua_han_khong_phai_con_han(tmp_path):
    bn = {"checked_at_utc": "không phải ngày", "pmids_checked": ["111"], "results": {"111": {"status": "ok"}}}
    (tmp_path / RB.TEP_BIEN_NHAN).write_text(json.dumps(bn), encoding="utf-8", newline="\n")
    kq = _kiem(tmp_path)
    assert kq["ket"] == RB.QUA_HAN and kq["tuoi_ngay"] is None


def test_bien_nhan_khong_thuoc_noi_dung_khoa_g10():
    import so_khoa as SK

    assert not RB.TEP_BIEN_NHAN.startswith("G10_")
    assert SK.tep_noi_dung  # chạy lại kiểm rút bài không phá dấu vân tay khoá G10 (chỉ tệp «G10_*»)


def test_cli_ma_thoat_va_json(tmp_path, monkeypatch, capsys):
    d = tmp_path / "exports" / ST
    d.mkdir(parents=True)
    _bien_nhan(d, {"111": "retracted"}, tuoi_ngay=1)
    monkeypatch.setattr(RB, "GOC", tmp_path)
    assert RB.main(["--study", ST, "--g10-da-khoa", "--json"]) == 1
    ra = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert ra["ket"] == RB.CO_BAI_RUT and ra["disclaimer"] == RB.CAN_KIEM
    assert RB.main(["--study", "khong-co"]) == 3
    assert RB.main(["--sai"]) == 3


def test_cli_cham_khoa_hong_la_khong_do_khong_phai_khong_ap_dung(tmp_path, monkeypatch, capsys):
    (tmp_path / "exports" / ST).mkdir(parents=True)
    monkeypatch.setattr(RB, "GOC", tmp_path)

    def _hong(*_a, **_k):
        raise RuntimeError("sổ khoá hỏng")

    monkeypatch.setattr(RB, "g10_da_khoa_that", _hong)
    assert RB.main(["--study", ST]) == 2
    assert "KHONG_DO" in capsys.readouterr().out


# ── Governor ⑯ ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _rb(ket, **them):
    d = {"study": TG.ST, "ket": ket, "ly_do": f"lý do {ket}", "lenh": "python3 tools/check_citation_retraction.py --x",
         "bai_rut": [], "chua_kiem_duoc": [], **them}
    return (RB.MA_THOAT[ket], json.dumps(d, ensure_ascii=False), "")


def _do_g10_khoa(rut_bai):
    chay = TG.Chay(buoc_dang_mo_py=(0, TG._j(TG._bdm(dang_mo=None, can_ht=None, khoa=tuple(TG.CONG))), ""),
                   rut_bai_sau_phat_hanh_py=rut_bai)
    return G.do_mot_de_tai(TG.ST, chay, []), chay


def test_lenh_duoc_goi_chi_doc():
    assert ("rut_bai_sau_phat_hanh.py", None) in G.LENH_DUOC_GOI
    with pytest.raises(PermissionError):
        G._goi(TG.Chay(), ["check_citation_retraction.py", "--study", TG.ST, "--pmids", "1"], 5)


def test_governor_khong_goi_khi_g10_chua_khoa():
    chay = TG.Chay()
    kq = G.do_mot_de_tai(TG.ST, chay, [])
    assert "G10" not in kq["da_khoa"] and chay.da_goi("rut_bai_sau_phat_hanh.py") == []
    assert "rut_bai_sau_phat_hanh" not in kq


def test_governor_goi_dung_lenh_khi_g10_da_khoa():
    kq, chay = _do_g10_khoa(_rb("CON_HAN"))
    assert chay.da_goi("rut_bai_sau_phat_hanh.py") == [
        ["rut_bai_sau_phat_hanh.py", "--study", TG.ST, "--g10-da-khoa", "--json"]]
    assert kq["rut_bai_sau_phat_hanh"]["ket"] == "CON_HAN"
    assert not [x for k in ("viec_he", "cho_nguoi", "khong_do") for x in kq[k] if x["nguon"] == "rut_bai_sau_phat_hanh"]


def test_governor_co_bai_rut_la_viec_nguoi_vai_pi():
    kq, _ = _do_g10_khoa(_rb("CO_BAI_RUT", bai_rut=["222"]))
    viec = [x for x in kq["cho_nguoi"] if x["nguon"] == "rut_bai_sau_phat_hanh"]
    assert len(viec) == 1 and viec[0]["vai"] == "PI" and "ĐÃ PHÁT HÀNH" in viec[0]["mo_ta"]
    assert kq["rut_bai_sau_phat_hanh"]["bai_rut"] == ["222"]
    assert kq["ket_luan"] != "DA_KHOA_HET"


def test_governor_qua_han_la_viec_he_voi_lenh_chay_lai():
    kq, _ = _do_g10_khoa(_rb("QUA_HAN"))
    viec = [x for x in kq["viec_he"] if x["nguon"] == "rut_bai_sau_phat_hanh"]
    assert len(viec) == 1 and viec[0]["lenh"] == "python3 tools/check_citation_retraction.py --x"
    assert kq["ket_luan"] == "CO_VIEC_HE"


def test_governor_khong_do_la_trang_khong_bao_gio_xanh():
    kq, _ = _do_g10_khoa(_rb("KHONG_DO"))
    assert [x for x in kq["khong_do"] if x["nguon"] == "rut_bai_sau_phat_hanh"]
    assert kq["ket_luan"] != "DA_KHOA_HET"


@pytest.mark.parametrize("ra", [(0, json.dumps({"ket": "CO_BAI_RUT"}), ""), (1, json.dumps({"ket": "CON_HAN"}), ""),
                                (0, "không phải json", ""), (3, "", "tham số sai"), (0, json.dumps([1]), "")])
def test_governor_ma_lech_noi_dung_la_khong_do(ra):
    kq, _ = _do_g10_khoa(ra)
    assert kq["rut_bai_sau_phat_hanh"] == {"ket": "KHONG_DO"}
    assert [x for x in kq["khong_do"] if x["nguon"] == "rut_bai_sau_phat_hanh"]
    assert not [x for x in kq["cho_nguoi"] + kq["viec_he"] if x["nguon"] == "rut_bai_sau_phat_hanh"]
