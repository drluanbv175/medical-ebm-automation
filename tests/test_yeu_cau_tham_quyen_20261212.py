# -*- coding: utf-8 -*-
"""MỤC CHỜ BÁC SĨ MANG MÃ THẨM QUYỀN (12/12/2026) — sửa tại nguồn lỗi NTD-01 gắn nhầm «ngoài danh mục thẩm quyền».

Đo 11/12/2026: hòm việc ở repo gốc in dòng Research Governor «Yêu cầu hoàn thiện của bác sĩ: 6 mục chờ bác sĩ duyệt
(YC-05, YC-10, YC-12, YC-15, YC-16, YC-19C)» thành «🤖 [NTD-01 ngoài danh mục thẩm quyền — hệ làm]». Nguyên nhân gốc: bộ
phân loại NTD-01 (`tools/nguyen_tac_duyet.py::phan_loai` ở repo gốc) chỉ dò TỪ KHOÁ trong chữ của dòng, mà dòng gộp của
governor không mang mã thẩm quyền nào — dù sổ `config/yeu_cau_hoan_thien.json` khai `duyet.tham_quyen = "TQ-11"` cho
YC-12/15/16/19C, còn YC-05 (phụ thuộc YC-12) và YC-10 (phụ thuộc YC-15/16/19C) chờ đúng các mục đó.

Chốt giữ (phía repo y khoa):
  • `ma_tham_quyen` chỉ lấy đúng mã TQ-xx (sổ khai kèm chú thích «TQ-11 (KNT-03 đang khoá)»), không trùng, giữ thứ tự;
  • mục CHO_BAC_SI mang khoá `tham_quyen` từ `duyet.tham_quyen` của chính nó; mục chờ vì PHỤ THUỘC kế thừa mã của
    mục nó phụ thuộc (dù mục đó đứng trước hay sau trong sổ); phụ thuộc mục đã đạt không kế thừa gì; mục không chờ
    không mang khoá;
  • governor gom `viec_nguoi` theo bộ mã thẩm quyền — mỗi nhóm một dòng mang `tham_quyen`; mục không khai ⇒ dòng không
    mang khoá (hòm việc dò chữ như cũ, NTD-01 báo để sổ khai thẩm quyền);
  • mục chờ mang `du_thao` = bản dự thảo MỚI NHẤT (đường dẫn tương đối: «goc:» so với repo gốc, còn lại so với repo
    y khoa), kế thừa từ mục phụ thuộc; governor gộp `du_thao` của nhóm không trùng (sai khuôn bỏ qua);
  • sổ THẬT: mọi mục đang CHO_BAC_SI đều khai được thẩm quyền.
Fixture tự dựng, ngoại tuyến. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
import yeu_cau_hoan_thien as Y  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _j  # noqa: E402
from test_yeu_cau_hoan_thien_20261207 import VANG, _co, _ghi, _kiem, _yc  # noqa: E402

LUC = dt.datetime(2026, 12, 12, tzinfo=dt.timezone.utc)


def _duyet(tmp_path, ten: str, tq: str | None) -> dict:
    _ghi(tmp_path / f"goc/audit/GOI-QUYET-DINH-{ten}_20261212.md", "# gói\n")
    return {"du_thao": f"goc:audit/GOI-QUYET-DINH-{ten}_*.md", **({"tham_quyen": tq} if tq is not None else {})}


def _phu(*ma) -> dict:
    return {"loai": "phu_thuoc", "yeu_cau": list(ma)}


# ───────────────────────────────────────────────────────────────────────────── tách mã
@pytest.mark.parametrize("chu, mong", [
    ("TQ-11", ["TQ-11"]),
    ("TQ-11 (KNT-03 đang khoá)", ["TQ-11"]),
    ("TQ-11, TQ-04 · TQ-11", ["TQ-11", "TQ-04"]),
    ("TQ-1", []),
    ("", []),
    (None, []),
    (["TQ-11"], []),
])
def test_ma_tham_quyen_chi_lay_dung_ma(chu, mong):
    assert Y.ma_tham_quyen(chu) == mong


# ───────────────────────────────────────────────────────────────────────────── sổ yêu cầu
def test_cho_bac_si_mang_ma_cua_chinh_no_muc_khac_khong_mang_khoa(tmp_path):
    co = _co(tmp_path)
    kq = _kiem(tmp_path, _yc("YC-A", VANG, duyet=_duyet(tmp_path, "A", "TQ-11 (KNT-03 đang khoá)")),
               _yc("YC-B", co), _yc("YC-C", VANG))
    x = {y["ma"]: y for y in kq["yeu_cau"]}
    assert x["YC-A"]["trang_thai"] == Y.CHO and x["YC-A"]["tham_quyen"] == ["TQ-11"]
    assert "tham_quyen" not in x["YC-B"] and "tham_quyen" not in x["YC-C"]  # DAT / HONG không mang khoá


@pytest.mark.parametrize("dep_truoc", [True, False], ids=["muc-phu-thuoc-do-truoc", "do-qua-de-quy"])
def test_phu_thuoc_ke_thua_tham_quyen_cua_muc_dang_cho(tmp_path, dep_truoc):
    """YC-05 ⇐ YC-12; YC-10 ⇐ YC-15/16/19C — cùng khuôn sổ thật, theo cả hai thứ tự đo."""
    b = _yc("YC-B", VANG, duyet=_duyet(tmp_path, "B", "TQ-11"))
    a = _yc("YC-A", _phu("YC-B"))
    kq = _kiem(tmp_path, *((b, a) if dep_truoc else (a, b)))
    x = {y["ma"]: y for y in kq["yeu_cau"]}
    assert x["YC-A"]["trang_thai"] == Y.CHO and x["YC-A"]["tham_quyen"] == ["TQ-11"]
    assert x["YC-B"]["tham_quyen"] == ["TQ-11"]


def test_phu_thuoc_nhieu_muc_gop_ma_khong_trung_bo_muc_da_dat(tmp_path):
    co = _co(tmp_path)
    kq = _kiem(tmp_path,
               _yc("YC-A", _phu("YC-B", "YC-C", "YC-D", "YC-E")),
               _yc("YC-B", VANG, duyet=_duyet(tmp_path, "B", "TQ-11")),
               _yc("YC-C", VANG, duyet=_duyet(tmp_path, "C", "TQ-04")),
               _yc("YC-D", VANG, duyet=_duyet(tmp_path, "D", "TQ-11")),
               _yc("YC-E", co))
    a = kq["yeu_cau"][0]
    assert a["trang_thai"] == Y.CHO and a["tham_quyen"] == ["TQ-11", "TQ-04"]


def test_cho_bac_si_khong_khai_tham_quyen_la_danh_sach_rong(tmp_path):
    kq = _kiem(tmp_path, _yc("YC-A", VANG, duyet=_duyet(tmp_path, "A", None)), _yc("YC-B", _phu("YC-A")))
    assert [(y["trang_thai"], y["tham_quyen"]) for y in kq["yeu_cau"]] == [(Y.CHO, []), (Y.CHO, [])]


def test_phu_thuoc_muc_cho_nhung_ban_than_hong_thi_khong_mang_khoa(tmp_path):
    kq = _kiem(tmp_path, _yc("YC-B", VANG, duyet=_duyet(tmp_path, "B", "TQ-11")), _yc("YC-A", VANG, _phu("YC-B")))
    a = kq["yeu_cau"][1]
    assert a["trang_thai"] == Y.HONG and "tham_quyen" not in a


# ───────────────────────────────────────────────────────────────────────────── governor
def _ket(*muc, ma_thoat=0):
    yc = []
    for i, (tt, tq) in enumerate(muc):
        d = {"ma": f"YC-{i}", "trang_thai": tt, "chi_tiet": [f"ct {i}"], "lenh": f"lệnh {i}"}
        if tq is not None:
            d["tham_quyen"] = tq
        yc.append(d)
    return (ma_thoat, _j({"yeu_cau": yc, "ma_thoat": ma_thoat}), "")


KET_TRON = _ket(("CHO_BAC_SI", ["TQ-11"]), ("DAT", None), ("CHO_BAC_SI", ["TQ-04"]), ("CHO_BAC_SI", ["TQ-11"]),
                ("CHO_BAC_SI", None), ("CHO_BAC_SI", "TQ-11"))


def _nguoi_yc(ds):
    return [x for x in ds if x["nguon"] == "yeu_cau_hoan_thien"]


def test_governor_gom_viec_nguoi_theo_tham_quyen_mang_khoa():
    kq = G.lop_he_song(Chay(yeu_cau_hoan_thien_py__kiem=KET_TRON), bay_gio=LUC)
    vn = _nguoi_yc(kq["viec_nguoi"])
    assert [(x.get("tham_quyen"), x["mo_ta"].split(": ", 1)[1].split(" (")[0]) for x in vn] == [
        (["TQ-11"], "2 mục chờ bác sĩ duyệt"), (["TQ-04"], "1 mục chờ bác sĩ duyệt"), (None, "2 mục chờ bác sĩ duyệt")]
    assert "(YC-0, YC-3)" in vn[0]["mo_ta"] and vn[0]["lenh"] == "lệnh 0"
    assert "(YC-4, YC-5)" in vn[2]["mo_ta"] and "tham_quyen" not in vn[2]  # sai khuôn/không khai ⇒ không mang khoá
    assert kq["ma_thoat"] == 0 and kq["tom_tat"]["yeu_cau_hoan_thien"]["cho_bac_si"] == 5
    json.dumps(kq, ensure_ascii=False)  # khoá mới vẫn tuần tự hoá được cho `lop-he --json`


def test_luot_tuan_viec_nguoi_chung_cung_mang_tham_quyen():
    kq = G.luot([ST], Chay(yeu_cau_hoan_thien_py__kiem=KET_TRON), bay_gio=LUC)
    assert [x.get("tham_quyen") for x in _nguoi_yc(kq["viec_nguoi_chung"])] == [["TQ-11"], ["TQ-04"], None]


def test_hop_dong_that_moi_muc_cho_bac_si_deu_khai_tham_quyen(capsys):
    """Sổ THẬT: mục đang chờ bác sĩ phải thuộc danh mục thẩm quyền đóng — thiếu mã ⇒ hòm việc gắn NTD-01 sai."""
    rc = Y.main(["kiem", "--json"])
    kq = json.loads(capsys.readouterr().out)
    thieu = [x["ma"] for x in kq["yeu_cau"] if x["trang_thai"] == Y.CHO and not x.get("tham_quyen")]
    assert not thieu, f"mục CHO_BAC_SI chưa khai thẩm quyền: {thieu}"
    g = G.lop_he_song(Chay(yeu_cau_hoan_thien_py__kiem=(rc, json.dumps(kq, ensure_ascii=False), "")), bay_gio=LUC)
    assert all(x.get("tham_quyen") for x in _nguoi_yc(g["viec_nguoi"]))


# ───────────────────────────────────────────────────────────────────────────── dự thảo cho gói NTD-00
def test_du_thao_tuong_doi_moi_nhat_va_ke_thua(tmp_path):
    _ghi(tmp_path / "goc/audit/GOI-QUYET-DINH-B_20261201.md", "# cũ\n")
    b = _yc("YC-B", VANG, duyet=_duyet(tmp_path, "B", "TQ-11"))  # thêm bản 20261212 ⇒ bản mới nhất
    c = _yc("YC-C", VANG, duyet=_duyet(tmp_path, "C", "TQ-11"))
    kq = _kiem(tmp_path, _yc("YC-A", _phu("YC-B", "YC-C")), b, c, _yc("YC-D", _co(tmp_path)))
    x = {y["ma"]: y for y in kq["yeu_cau"]}
    assert x["YC-B"]["du_thao"] == ["audit/GOI-QUYET-DINH-B_20261212.md"]
    assert x["YC-A"]["du_thao"] == ["audit/GOI-QUYET-DINH-B_20261212.md", "audit/GOI-QUYET-DINH-C_20261212.md"]
    assert "du_thao" not in x["YC-D"]


def test_du_thao_trong_repo_y_khoa_tuong_doi_voi_repo_y_khoa(tmp_path):
    _ghi(tmp_path / "yk/docs/du-thao/GOI-X_20261212.md", "# gói\n")
    kq = _kiem(tmp_path, _yc("YC-A", VANG, duyet={"du_thao": "docs/du-thao/GOI-X_*.md", "tham_quyen": "TQ-04"}))
    assert kq["yeu_cau"][0]["du_thao"] == ["docs/du-thao/GOI-X_20261212.md"]


def test_governor_gop_du_thao_cua_nhom_khong_trung():
    ket = (0, _j({"yeu_cau": [
        {"ma": "YC-0", "trang_thai": "CHO_BAC_SI", "chi_tiet": [], "lenh": "l", "tham_quyen": ["TQ-11"],
         "du_thao": ["audit/A.md"]},
        {"ma": "YC-1", "trang_thai": "CHO_BAC_SI", "chi_tiet": [], "lenh": "l", "tham_quyen": ["TQ-11"],
         "du_thao": ["audit/A.md", "audit/B.md"]},
        {"ma": "YC-2", "trang_thai": "CHO_BAC_SI", "chi_tiet": [], "lenh": "l", "tham_quyen": ["TQ-04"],
         "du_thao": "audit/C.md"},
        {"ma": "YC-3", "trang_thai": "CHO_BAC_SI", "chi_tiet": [], "lenh": "l", "tham_quyen": ["TQ-04"]},
    ], "ma_thoat": 0}), "")
    vn = _nguoi_yc(G.lop_he_song(Chay(yeu_cau_hoan_thien_py__kiem=ket), bay_gio=LUC)["viec_nguoi"])
    assert [(x["tham_quyen"], x.get("du_thao")) for x in vn] == [(["TQ-11"], ["audit/A.md", "audit/B.md"]),
                                                                 (["TQ-04"], None)]
