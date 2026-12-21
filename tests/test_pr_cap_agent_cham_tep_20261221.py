# -*- coding: utf-8 -*-
"""PR CẶP AGENT — PR cặp phải THỰC SỰ ĐỔI tệp (21/12/2026, kiểm tra toàn diện N3).

Đo 21/12/2026: PR gốc #850 (Obsidian, 10 tệp, không chạm `.claude/agents/`) rẽ nhánh trước lần dạy agent #847 nên đầu
nhánh còn byte cũ của `dieu-phoi-nghien-cuu.md` — trùng byte bản sao y khoa ⇒ `pr_cap_agent` xếp «y khoa đã gộp, chờ
PR gốc #850», hạ một lệch THẬT (không PR nào mang byte nguồn gốc: #726, #727 mỗi PR một byte khác) thành ⏳ tạm ở khoá
hệ thống (1)(6). Test khoá:
  • ba chiều chờ chỉ nhận PR có tệp trong danh sách tệp đổi; nhánh cũ mang byte trùng mà không đổi tệp ⇒ lệch thật;
  • danh sách tệp không rõ (thiếu khối `files`, PR đổi quá 100 tệp) ⇒ không tính là cặp, lý do nêu tên PR;
  • GraphQL hỏi `files` của PR; PR mang byte khác nhưng không đổi tệp không được gọi là «PR xếp chồng».
Ngoại tuyến. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pr_cap_agent as PC  # noqa: E402
from test_pr_cap_agent_20261216 import BG, BM, BY, CU, MOI, D, _pl, _pr  # noqa: E402

LUC = dt.datetime(2026, 12, 16, 12, 0, tzinfo=dt.timezone.utc)


def test_nhanh_goc_cu_mang_byte_ban_sao_ma_khong_doi_tep_la_lech_that():
    # đúng ca #850: PR gốc không chạm tệp agent, đầu nhánh còn byte bản sao y khoa
    kq = _pl(pr_goc=[_pr(850, BY, cham=False)])
    assert kq["cho"] == [] and "không có PR cặp mở nào" in kq["that"][0]["ly_do"]


def test_nhanh_y_khoa_cu_mang_byte_nguon_ma_khong_doi_tep_la_lech_that():
    kq = _pl(pr_yk=[_pr(700, BG, cham=False)])
    assert kq["cho"] == [] and "không có PR cặp mở nào" in kq["that"][0]["ly_do"]


def test_pr_doi_tep_that_van_la_cho():
    assert _pl(pr_goc=[_pr(851, BY)])["cho"][0]["chieu"] == "y_khoa_truoc"
    assert _pl(pr_yk=[_pr(726, BG)])["cho"][0]["chieu"] == "goc_truoc"


def test_hoi_tu_mot_ben_khong_doi_tep_la_lech_that():
    kq = _pl(pr_yk=[_pr(670, BM)], pr_goc=[_pr(789, BM, cham=False)])
    assert kq["cho"] == []
    kq = _pl(pr_yk=[_pr(670, BM, cham=False)], pr_goc=[_pr(789, BM)])
    assert kq["cho"] == []


def test_danh_sach_tep_khong_ro_khong_tinh_la_cap_va_neu_ten():
    kq = _pl(pr_goc=[_pr(900, BY, cham=None)])
    assert kq["cho"] == []
    ly = kq["that"][0]["ly_do"]
    assert "gốc #900" in ly and "không đọc được danh sách tệp đổi" in ly and "không tính là PR cặp" in ly
    kq = _pl(pr_yk=[_pr(901, BG, cham=None)])
    assert kq["cho"] == [] and "y khoa #901" in kq["that"][0]["ly_do"]


def test_pr_khong_doi_tep_mang_byte_khac_khong_goi_la_xep_chong():
    kq = _pl(pr_yk=[_pr(669, BM, cham=False)])
    assert kq["cho"] == [] and "PR xếp chồng" not in kq["that"][0]["ly_do"]
    kq = _pl(pr_yk=[_pr(669, BM)])
    assert "PR xếp chồng" in kq["that"][0]["ly_do"]


def test_pr_cap_qua_han_van_qua_han_khi_doi_tep():
    kq = _pl(pr_yk=[_pr(670, BG, tao=CU)])
    assert kq["cho"] == [] and "quá hạn chờ" in kq["that"][0]["ly_do"]


def _nut(so, files, oid=BY):
    return {"number": so, "isDraft": False, "createdAt": MOI, "url": "u", "files": files,
            "headRef": {"target": {"f0": {"oid": oid}}}}


def test_doc_ket_qua_doc_danh_sach_tep_doi():
    du = {"data": {"repository": {"pullRequests": {"totalCount": 4, "nodes": [
        _nut(1, {"totalCount": 2, "nodes": [{"path": D}, {"path": "x.py"}]}),
        _nut(2, {"totalCount": 101, "nodes": [{"path": D}]}),          # PR đổi nhiều hơn số đọc được
        _nut(3, None),                                                    # thiếu khối files
        _nut(4, {"totalCount": 0, "nodes": []})]}}}}
    ds = PC.doc_ket_qua(du, [D])
    assert ds[0]["cham"] == sorted([D, "x.py"])
    assert ds[1]["cham"] is None and ds[2]["cham"] is None
    assert ds[3]["cham"] == []
    assert PC._cham(ds[0], D) and not PC._cham(ds[1], D) and not PC._cham(ds[2], D) and not PC._cham(ds[3], D)


def test_truy_van_hoi_tep_doi_cua_pr():
    q = PC._truy_van([D])
    assert f"files(first: {PC.TRAN_TEP_PR})" in q and "nodes { path }" in q


def test_do_song_ca_850_khong_con_la_cho():
    # đo sống tiêm tra_pr: y khoa không PR cặp; gốc chỉ có nhánh cũ #850 mang byte bản sao mà không đổi tệp
    def tra(goc, duong):
        return [] if "yk" in str(goc) else [_pr(850, BY, cham=False)]
    ten = D.split("/")[-1]
    kq = PC.phan_loai([ten], {ten: BG}, {ten: BY}, tra(Path("yk"), [D]), tra(Path("goc"), [D]), bay_gio=LUC)
    assert kq["cho"] == [] and len(kq["that"]) == 1
