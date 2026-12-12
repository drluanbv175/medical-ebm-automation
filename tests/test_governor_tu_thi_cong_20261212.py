# -*- coding: utf-8 -*-
"""RESEARCH GOVERNOR — vòng tự thi công việc 🤖 (YC-12, R-30, F-23; bác sĩ duyệt 12/12/2026 «Duyệt cả ba», lựa chọn A).

Test khoá:
  • mỗi lượt chọn TỐI ĐA MỘT việc hệ; việc thứ hai trở đi để lượt sau;
  • việc chạm vùng cần bác sĩ duyệt (sổ cái, seal, study_meta, dữ liệu thật, nguyên tắc, hiến chương, cờ V7, khoá) ⇒
    chuyển 👤, không bao giờ được chọn;
  • CI đỏ đủ ngưỡng liên tiếp ⇒ chuyển 👤; CI xanh đưa bộ đếm về 0;
  • trong cửa sổ thử nghiệm chế độ là «pr_nhap» (không tự gộp); trước ngày bắt đầu hoặc ngày hỏng ⇒ không thi công;
  • chưa khai nhip.tu_thi_cong ⇒ mã 2, không đo, không ghi;
  • --ghi lưu phiếu việc và một dòng vết nối chuỗi băm; không --ghi thì không ghi gì;
  • hiến chương thật khai đủ rào và lời duyệt nguyên văn; kiểm hiến chương bắt cấu hình thiếu rào.
Ngoại tuyến. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import governor_nghien_cuu as G  # noqa: E402

CH = {"lenh": "python3 tools/governor_nghien_cuu.py tu-thi-cong --ghi", "toi_da_moi_luot": 1,
      "dung_khi_ci_do_lien_tiep": 2, "thu_nghiem": {"tu": "2026-12-12", "den": "2027-01-09", "che_do": "pr_nhap"},
      "duyet": {"loi_bac_si": "Duyệt cả ba"}}
HC = {"nhip": {"tu_thi_cong": CH}}
NGAY = dt.date(2026, 12, 20)
LUC = dt.datetime(2026, 12, 20, 8, 0, tzinfo=dt.timezone.utc)


def _v(nguon, mo_ta="sửa", lenh="tools/x.py"):
    return {"nguon": nguon, "mo_ta": mo_ta, "lenh": lenh}


def test_chon_toi_da_mot_viec():
    kq = G.chon_viec_tu_thi_cong([_v("a"), _v("b"), _v("c")], CH, {}, NGAY)
    assert kq["chon"]["nguon"] == "a" and kq["chon"]["khoa"] == "a|tools/x.py"
    assert [x["nguon"] for x in kq["bo_qua"]] == ["b", "c"]
    assert kq["che_do"] == "pr_nhap" and not kq["loi"] and not kq["chuyen_nguoi"]


@pytest.mark.parametrize("cam", ["approval_ledger_C1a.json", "exports/C1a/x.csv", "abc.seal.json", "study_meta",
                                 "config/nguyen_tac_cong.json", "config/research_governor.json", "data/raw.sav",
                                 "app/core/feature_flags.py", "--no-verify", "gate_params"])
def test_vung_cam_chuyen_nguoi_khong_bao_gio_chon(cam):
    kq = G.chon_viec_tu_thi_cong([_v("a", lenh=cam), _v("b")], CH, {}, NGAY)
    assert kq["chon"]["nguon"] == "b"
    assert [x["nguon"] for x in kq["chuyen_nguoi"]] == ["a"]
    assert "vùng cần bác sĩ duyệt" in kq["chuyen_nguoi"][0]["ly_do"]


def test_vung_cam_trong_mo_ta_cung_bi_chan():
    kq = G.chon_viec_tu_thi_cong([_v("a", mo_ta="ghi lại approval_ledger")], CH, {}, NGAY)
    assert kq["chon"] is None and len(kq["chuyen_nguoi"]) == 1


def test_ci_do_du_nguong_chuyen_nguoi():
    ls = {"a|tools/x.py": {"do_lien_tiep": 2}}
    kq = G.chon_viec_tu_thi_cong([_v("a"), _v("b")], CH, ls, NGAY)
    assert kq["chon"]["nguon"] == "b" and kq["chuyen_nguoi"][0]["ly_do"].startswith("CI đỏ 2 lần")
    ls1 = {"a|tools/x.py": {"do_lien_tiep": 1}}
    assert G.chon_viec_tu_thi_cong([_v("a")], CH, ls1, NGAY)["chon"]["nguon"] == "a"


def test_ghi_ket_qua_ci_dem_va_ve_khong():
    ls = G.ghi_ket_qua_ci({}, "k", "do")
    ls = G.ghi_ket_qua_ci(ls, "k", "do")
    assert ls["k"]["do_lien_tiep"] == 2
    cu = dict(ls)
    ls2 = G.ghi_ket_qua_ci(ls, "k", "xanh")
    assert ls2["k"]["do_lien_tiep"] == 0 and cu["k"]["do_lien_tiep"] == 2


def test_che_do_thu_nghiem_va_sau_thu_nghiem():
    assert G.che_do_tu_thi_cong(CH, dt.date(2026, 12, 12)) == "pr_nhap"
    assert G.che_do_tu_thi_cong(CH, dt.date(2027, 1, 9)) == "pr_nhap"
    assert G.che_do_tu_thi_cong(CH, dt.date(2027, 1, 10)) == "theo_luat_gop"
    assert G.che_do_tu_thi_cong(CH, dt.date(2026, 12, 11)) is None
    assert G.che_do_tu_thi_cong({"thu_nghiem": {"tu": "sai", "den": "2027-01-09"}}, NGAY) is None


@pytest.mark.parametrize("ch", [None, {}, {**CH, "toi_da_moi_luot": 2}, {**CH, "dung_khi_ci_do_lien_tiep": 0},
                                {**CH, "thu_nghiem": {}}])
def test_cau_hinh_hong_khong_thi_cong(ch):
    kq = G.chon_viec_tu_thi_cong([_v("a")], ch, {}, NGAY)
    assert kq["chon"] is None and kq["loi"]


def test_chua_bat_ma_2_khong_do_khong_ghi(tmp_path, monkeypatch):
    goi = []
    monkeypatch.setattr(G, "lop_he_song", lambda *a, **k: goi.append(1))
    kq = G.tu_thi_cong(hien_chuong={"nhip": {}}, thu_muc=tmp_path, bay_gio=LUC, ghi=True)
    assert kq["ma_thoat"] == 2 and kq["chon"] is None and not goi and not list(tmp_path.iterdir())


def _lh(viec):
    return lambda *a, **k: {"viec_he": viec, "khong_do": [], "viec_nguoi": [], "tom_tat": {}, "ma_thoat": 1}


def test_khong_ghi_khi_khong_co_co_ghi(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "lop_he_song", _lh([_v("a")]))
    kq = G.tu_thi_cong(hien_chuong=HC, thu_muc=tmp_path, bay_gio=LUC)
    assert kq["ma_thoat"] == 1 and kq["chon"]["nguon"] == "a" and not list(tmp_path.iterdir())
    assert kq["schema"] == G.SCHEMA_TU_THI_CONG and kq["rao"] == list(G.RAO_TU_THI_CONG)


def test_ghi_phieu_va_vet_noi_chuoi(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "lop_he_song", _lh([_v("a"), _v("b", lenh="exports/x")]))
    G.tu_thi_cong(hien_chuong=HC, thu_muc=tmp_path, bay_gio=LUC, ghi=True)
    G.tu_thi_cong(hien_chuong=HC, thu_muc=tmp_path, bay_gio=LUC, ghi=True)
    phieu = json.loads((tmp_path / "tu-thi-cong-gan-nhat.json").read_text(encoding="utf-8"))
    assert phieu["chon"]["khoa"] == "a|tools/x.py" and phieu["chuyen_nguoi"][0]["nguon"] == "b"
    dong = (tmp_path / "tu-thi-cong-vet.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(dong) == 2
    assert json.loads(dong[0])["truoc"] == "0" * 64
    assert json.loads(dong[1])["truoc"] == hashlib.sha256(dong[0].encode("utf-8")).hexdigest()
    assert json.loads(dong[1])["chuyen_nguoi"] == ["b|exports/x"]


def test_khong_con_viec_ma_0(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "lop_he_song", _lh([]))
    assert G.tu_thi_cong(hien_chuong=HC, thu_muc=tmp_path, bay_gio=LUC)["ma_thoat"] == 0


def test_hien_chuong_that_khai_du_rao_va_loi_duyet():
    hc = json.loads((ROOT / "config" / "research_governor.json").read_text(encoding="utf-8"))
    ttc = hc["nhip"]["tu_thi_cong"]
    assert ttc["toi_da_moi_luot"] == 1 and ttc["dung_khi_ci_do_lien_tiep"] == 2
    assert ttc["thu_nghiem"] == {"tu": "2026-12-12", "den": "2027-01-09", "che_do": "pr_nhap"}
    assert ttc["duyet"]["loi_bac_si"] == "Duyệt cả ba"
    assert any(r["ma"] == "R-30" for r in hc["yeu_cau"]) and any(f["ma"] == "F-23" for f in hc["chuc_nang"])


@pytest.mark.parametrize("sua,chu", [({"toi_da_moi_luot": 3}, "toi_da_moi_luot"),
                                     ({"dung_khi_ci_do_lien_tiep": 0}, "dung_khi_ci_do_lien_tiep"),
                                     ({"thu_nghiem": {"tu": "x"}}, "thu_nghiem"),
                                     ({"duyet": {}}, "lời duyệt"),
                                     ({"lenh": "python3 tools/khac.py"}, "tu-thi-cong")])
def test_kiem_hien_chuong_bat_cau_hinh_thieu_rao(sua, chu):
    hc = json.loads((ROOT / "config" / "research_governor.json").read_text(encoding="utf-8"))
    hc["nhip"]["tu_thi_cong"] = {**hc["nhip"]["tu_thi_cong"], **sua}
    kq = G.kiem_hien_chuong(hc, repo=ROOT, goc=ROOT / "khong-co", agent_md=None, phan_cong=None, so_khoa_nt=None,
                            ntd=None)
    assert any("tu_thi_cong" in x and chu in x for x in kq["loi"]), kq["loi"]


def test_cli_ket_qua_va_ci_phai_di_cung():
    assert G.main(["tu-thi-cong", "--ket-qua", "k"]) == 3
    assert G.main(["tu-thi-cong", "--ci", "do"]) == 3
