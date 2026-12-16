"""ĐỢT CHUẨN và đánh giá tác động lên khoá hiện có (`tools/dot_chuan.py`, 16/12/2026).

Gốc: 6/25 lần mở cổng (24 %) là «chuẩn đổi» (CAPA-20261209-01) — chuẩn G0-2026.2 có hiệu lực thì khoá cũ bị mở lại mà
không đo trước khoá nào thật sự không đạt. Test khoá: lược đồ sổ đợt fail-closed; mỗi khoá hiện hành được đo trên NỘI
DUNG ĐÃ KHOÁ; đạt ⇒ giữ khoá; chưa đo được / phép đo hỏng ⇒ ⚪ (không bao giờ «đạt»); không đạt ⇒ danh sách CAPA có
chủ đích; khoá đang mở bởi CAPA không tính là khoá hiện hành; công cụ chỉ đọc.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import doi_chieu_nguon_g0 as D  # noqa: E402
import dot_chuan as DC  # noqa: E402
import test_doi_chieu_nguon_g0_20261216 as T  # noqa: E402

_van_thuan = T._van_thuan  # bộ đọc chữ thuần cho toàn văn fixture (autouse)

DOT = {"ma": "DC-20261216-THU", "ten": "đợt thử", "cong": ["G0"], "hieu_luc": "2026-12-10", "trang_thai": "hieu_luc",
       "duyet": "thử", "phep_do": None, "xu_ly": []}


def test_so_that_hop_le_va_co_dot_noi_dung_g0():
    so = DC.doc_so()
    d = DC.tim_dot(so, "DC-20261216-G0-NOI-DUNG")
    assert d["phep_do"] == {"mo_dun": "doi_chieu_nguon_g0", "ham": "do_tac_dong"} and d["cong"] == ["G0"]
    assert callable(DC._ham_do(d["phep_do"]))
    assert DC.main(["kiem"]) == 0


@pytest.mark.parametrize("sua,thong_bao", [
    (lambda s: s.update(schema="khac/v1"), "schema"),
    (lambda s: s["dot"].append(copy.deepcopy(s["dot"][0])), "trùng mã"),
    (lambda s: s["dot"][0].update(cong=["G11"]), "cong"),
    (lambda s: s["dot"][0].update(trang_thai="xong"), "trang_thai"),
    (lambda s: s["dot"][0].update(hieu_luc=None), "du_thao"),
    (lambda s: s["dot"][0].update(hieu_luc="08/12/2026"), "ngày ISO"),
    (lambda s: s["dot"][0].update(ten=""), "thiếu «ten»"),
    (lambda s: s["dot"][0].update(phep_do={"mo_dun": "khong_ton_tai_xyz", "ham": "f"}), "không có tools/"),
    (lambda s: s["dot"][0].update(phep_do={"mo_dun": "doi_chieu_nguon_g0"}), "mo_dun, ham"),
    (lambda s: s["dot"][0].update(xu_ly=[]), "da_xu_ly"),
    (lambda s: s["dot"][0].update(ma="DC-sai"), "DC-YYYYMMDD"),
])
def test_so_hong_bi_tu_choi(sua, thong_bao):
    so = json.loads(DC.TEP_SO.read_text(encoding="utf-8"))
    sua(so)
    loi = DC.kiem_so(so)
    assert loi and any(thong_bao in x for x in loi), loi


def _khoa(*ds):
    return lambda exports, cong, study=None: [dict(study=s, gate=g, phien_ban=v, khoa_luc=t) for s, g, v, t in ds]


def test_tac_dong_phan_loai_tung_khoa_va_capa_co_chu_dich(tmp_path):
    ket = {"a": DC.DAT, "b": DC.KHONG_DAT, "c": DC.CHUA_DO}
    kq = DC.tac_dong(DOT, tmp_path, doc_khoa=_khoa(("a", "G0", 2, "2026-12-09T23:00:00Z"),
                                                   ("b", "G0", 5, "2026-12-10T01:00:00Z"),
                                                   ("c", "G0", 1, "2026-12-15T00:00:00Z")),
                     ham_do=lambda st, g, out, ban: {"ket": ket[st], "chi_tiet": [f"{st} {ban}"]})
    assert kq["ket"] == DC.KHONG_DAT and DC.MA_THOAT[kq["ket"]] == 1
    by = {x["study"]: x for x in kq["khoa"]}
    assert by["a"]["truoc_hieu_luc"] is True and by["b"]["truoc_hieu_luc"] is False  # cùng ngày hiệu lực ⇒ không trước
    assert by["a"]["de_xuat"].startswith("giữ khoá") and by["c"]["de_xuat"].startswith("giữ khoá; việc HỆ")
    assert by["b"]["chi_tiet"] == ["b v5"]  # đo đúng bản lưu của phiên bản hiện hành
    assert kq["capa_co_chu_dich"] == ["b G0 v5"]


def test_moi_khoa_dat_thi_dat(tmp_path):
    kq = DC.tac_dong(DOT, tmp_path, doc_khoa=_khoa(("a", "G0", 2, "2026-12-01T00:00:00Z")),
                     ham_do=lambda *a: {"ket": DC.DAT, "chi_tiet": []})
    assert kq["ket"] == DC.DAT and kq["capa_co_chu_dich"] == []


def test_phep_do_hong_hoac_khong_co_phep_do_la_chua_do(tmp_path):
    def hong(*a):
        raise ValueError("sổ hỏng")

    kq = DC.tac_dong(DOT, tmp_path, doc_khoa=_khoa(("a", "G0", 2, "2026-12-01T00:00:00Z")), ham_do=hong)
    assert kq["ket"] == DC.CHUA_DO and "phép đo hỏng" in kq["khoa"][0]["chi_tiet"][0]
    kq = DC.tac_dong(DOT, tmp_path, doc_khoa=_khoa(("a", "G0", 2, "2026-12-01T00:00:00Z")))
    assert kq["ket"] == DC.CHUA_DO and "không có phép đo máy" in kq["khoa"][0]["chi_tiet"][0]
    kq = DC.tac_dong(DOT, tmp_path, doc_khoa=_khoa(("a", "G0", 2, "2026-12-01T00:00:00Z")),
                     ham_do=lambda *a: {"ket": "LA", "chi_tiet": []})
    assert kq["ket"] == DC.CHUA_DO  # kết luận lạ không bao giờ là «đạt»


def test_so_khoa_khong_doc_duoc_la_chua_do(tmp_path):
    def hong(*a):
        raise ValueError("SO_KHOA hỏng")

    kq = DC.tac_dong(DOT, tmp_path, doc_khoa=hong, ham_do=lambda *a: {"ket": DC.DAT})
    assert kq["ket"] == DC.CHUA_DO and "không đọc được sổ khoá" in kq["loi"][0]


def test_khoa_hien_hanh_bo_cong_dang_mo_va_de_tai_gia_lap(tmp_path):
    def de_tai(st, cong, meta=None):
        q = tmp_path / st / "qms"
        q.mkdir(parents=True)
        (q / "VET_KIEM_TOAN.jsonl").write_text("", encoding="utf-8", newline="\n")
        (q / "SO_KHOA.json").write_text(json.dumps({"schema": "x", "cong": cong}), encoding="utf-8", newline="\n")
        if meta:
            (tmp_path / st / "study_meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")

    de_tai("that", {"G0": {"khoa_luc": "2026-12-15T07:08:25Z", "phien_ban_hien_hanh": 6, "mo_boi_capa": None},
                    "G1": {"khoa_luc": "2026-12-15T07:09:00Z", "phien_ban_hien_hanh": 5, "mo_boi_capa": "CAPA-1"}})
    de_tai("gia", {"G0": {"khoa_luc": "2026-12-15T07:08:25Z", "phien_ban_hien_hanh": 1}},
           meta={"study_kind": "synthetic_test"})
    assert DC.khoa_hien_hanh(tmp_path, ["G0", "G1"]) == [
        {"study": "that", "gate": "G0", "phien_ban": 6, "khoa_luc": "2026-12-15T07:08:25Z"}]


def test_phep_do_noi_dung_g0_tren_ban_luu(tmp_path):
    out = T._dung(tmp_path, T.C1A, "v3")
    p = D.tep_bang(out, T.C1A)
    dich = D.tep_bang(out, T.C1A, "v3")
    dich.parent.mkdir(parents=True)
    dich.write_text(p.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    # bản sống khác: đo phải theo bản lưu
    p.write_text(json.dumps({n: [] for n in D.NHOM_BANG}), encoding="utf-8", newline="\n")
    r = D.do_tac_dong(T.C1A, "G0", out, "v3")
    assert r["ket"] == D.KHONG_DAT and r["chi_tiet"][0].startswith("4 nguồn · 4 có bản ghi · 4 lệch")
    assert D.do_tac_dong(T.C1A, "G1", out, "v3")["ket"] == D.CHUA_DO_KET


def test_cli_tac_dong_khong_ghi_tep(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(DC, "khoa_hien_hanh", lambda *a, **k: [])
    truoc = sorted(p.name for p in tmp_path.iterdir())
    assert DC.main(["tac-dong", "--dot", "DC-20261216-G0-NOI-DUNG", "--exports", str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == truoc
    assert DC.main(["tac-dong", "--dot", "DC-KHONG-CO"]) == 3
