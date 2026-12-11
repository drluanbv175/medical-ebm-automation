# -*- coding: utf-8 -*-
"""Q8 lớp quy chuẩn — chuẩn mà mã THI HÀNH ↔ sổ quy chuẩn, khép kín (10/12/2026).

Bác sĩ yêu cầu 10/12/2026: «Hãy đảm bảo hệ thống đã đạt tất cả các tiêu chuẩn quốc tế cho nghiên cứu y khoa.» Đo
trước khi vá: 49 chuẩn/công cụ mà công cụ THI HÀNH (bảng mục K17/K18, sổ biến thể thiết kế, bảng mục gốc, công cụ
thẩm định nguy cơ sai lệch) không có trong `config/lop_quy_chuan.json` — Q1–Q7 vẫn xanh vì chỉ nhìn chuẩn mà cổng khai
hoặc nguyên tắc viện dẫn. Test này khoá:
  • sổ thật khép kín (Q8 đạt) và đọc được MỌI danh mục khai trong `DANH_MUC_THI_HANH`;
  • danh mục chuẩn mới thêm vào tools/ mà chưa khai vào `DANH_MUC_THI_HANH` ⇒ đỏ (không lọt khỏi phép đo);
  • tên thiếu · mẫu quá rộng · PMID trùng chủ · PMID không thuộc chuẩn nào · mẫu chết · công cụ mới trong văn tự
    do ⇒ lỗi;
  • danh mục không nạp được ⇒ ⚪, không bao giờ «đạt», và không suy «mất chốt» từ dữ liệu thiếu.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import ast
import copy
import importlib
import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import lop_quy_chuan as LQ  # noqa: E402

SO_THAT = json.loads((ROOT / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))

#: Tên hằng danh mục chuẩn — hằng cùng tên ở mô-đun cấp cao nhất của tools/ phải có trong DANH_MUC_THI_HANH.
TEN_DANH_MUC = {"NGUON_CHUAN", "NGUON_CHUAN_THEM", "CHUAN_CHUA_CO_NGUON", "CHUAN_BAN_THAO", "NGUON_CHUAN_BAN_THAO",
                "CHUAN_BAO_CAO", "REPORTING_STANDARDS", "CHUAN_MO_RONG", "NGUON_CHUAN_MO_RONG", "_CHUAN_GOC_BAO_CAO"}


def _so(**sua):
    so = copy.deepcopy(SO_THAT)
    for ma, thay in sua.items():
        c = next(x for x in so["chuan"] if x["ma"] == ma.replace("_", "-"))
        c.update(thay)
    return so


def _bo(so, ma):
    so["chuan"] = [c for c in so["chuan"] if c["ma"] != ma]
    return so


def _nap_gia(**thay):
    """Nạp mô-đun thật, thay thuộc tính theo {mô-đun: {thuộc tính: giá trị}}; giá trị Exception ⇒ không nạp được."""
    def nap(ten):
        if isinstance(thay.get(ten), Exception):
            raise thay[ten]
        m = importlib.import_module(ten)
        if ten in thay:
            g = types.SimpleNamespace(**{k: getattr(m, k) for k in dir(m) if not k.startswith("__")})
            for k, v in thay[ten].items():
                setattr(g, k, v)
            return g
        return m
    return nap


def test_so_that_khep_kin():
    kq = LQ.do_q8(SO_THAT)
    assert kq["trang_thai"] == LQ.DAT, kq["chi_tiet"]
    assert kq["so_ten"] >= 80 and kq["so_pmid"] >= 50


def test_moi_danh_muc_doc_duoc():
    th = LQ.chuan_thi_hanh()
    assert th["khong_do"] == []
    for mod, thuoc_tinh, _ in LQ.DANH_MUC_THI_HANH:
        assert (ROOT / "tools" / f"{mod}.py").is_file()
        assert getattr(importlib.import_module(mod), thuoc_tinh)


def test_danh_muc_moi_trong_tools_phai_khai():
    khai = {(m, t) for m, t, _ in LQ.DANH_MUC_THI_HANH}
    thieu = []
    for p in sorted((ROOT / "tools").glob("*.py")):
        for n in ast.parse(p.read_text(encoding="utf-8")).body:
            tg = n.targets if isinstance(n, ast.Assign) else ([n.target] if isinstance(n, ast.AnnAssign) else [])
            for t in tg:
                if isinstance(t, ast.Name) and t.id in TEN_DANH_MUC and (p.stem, t.id) not in khai:
                    thieu.append(f"{p.stem}.{t.id}")
    assert thieu == []


def test_kiem_gom_q8_va_so_hong_la_chua_do():
    kq = LQ.kiem(so=SO_THAT, ket_quet={})
    assert [x["ma"] for x in kq["phep_do"]][-1] == "Q8"
    hong = LQ.kiem(so={"schema": "khac"}, ket_quet={})
    q8 = next(x for x in hong["phep_do"] if x["ma"] == "Q8")
    assert q8["trang_thai"] == LQ.KHONG_DO


def test_ten_thi_hanh_thieu_trong_so():
    kq = LQ.do_q8(_bo(copy.deepcopy(SO_THAT), "COREQ-2007"))
    assert kq["trang_thai"] == LQ.LOI
    assert any(x.startswith("«COREQ 2007»") for x in kq["chi_tiet"])
    assert any("PMID 17872937" in x for x in kq["chi_tiet"])


def test_mau_qua_rong_nuot_phan_mo_rong():
    kq = LQ.do_q8(_so(STROBE_2007={"khop_thi_hanh": r"STROBE.*"}))
    assert any("«STROBE-MR 2021»" in x and "quá rộng" in x for x in kq["chi_tiet"])


def test_pmid_hai_chu():
    kq = LQ.do_q8(_so(SRQR_2014={"pmid": ["24979285", "17872937"]}))
    assert any("PMID 17872937" in x and "nhiều chuẩn" in x for x in kq["chi_tiet"])


def test_pmid_chi_lo_qua_gia_tri_danh_muc():
    """PRISMA-S chỉ xuất hiện dưới dạng PMID trong giá trị của danh mục — bỏ PMID khỏi sổ ⇒ lỗi."""
    kq = LQ.do_q8(_so(PRISMA_S_2021={"pmid": []}))
    assert any(x.startswith("PMID 34285662") for x in kq["chi_tiet"])


def test_mau_chet_trong_so():
    so = copy.deepcopy(SO_THAT)
    so["chuan"].append({"ma": "CHET-1", "khop_thi_hanh": "XYZ-9999"})
    kq = LQ.do_q8(so)
    assert any(x.startswith("CHET-1:") and "mất chốt" in x for x in kq["chi_tiet"])


def test_cong_cu_moi_trong_van_tu_do_bi_bat():
    bt = copy.deepcopy(importlib.import_module("bien_the_thiet_ke").BIEN_THE)
    k = next(iter(bt))
    bt[k] = dict(bt[k], danh_gia_sai_lech=("MINORS cho nghiên cứu không ngẫu nhiên",))
    kq = LQ.do_q8(SO_THAT, nap=_nap_gia(bien_the_thiet_ke={"BIEN_THE": bt}))
    assert any(x.startswith("«MINORS»") for x in kq["chi_tiet"])


def test_ten_va_pmid_bien_the_moi_bi_bat():
    bt = copy.deepcopy(importlib.import_module("bien_the_thiet_ke").BIEN_THE)
    k = next(iter(bt))
    bt[k] = dict(bt[k], chuan_bao_cao=(("FOO-EXT 2030", "Ai đó 2030", "99999999"),))
    kq = LQ.do_q8(SO_THAT, nap=_nap_gia(bien_the_thiet_ke={"BIEN_THE": bt}))
    assert any(x.startswith("«FOO-EXT 2030»") for x in kq["chi_tiet"])
    assert any(x.startswith("PMID 99999999") for x in kq["chi_tiet"])


def test_danh_muc_khong_nap_duoc_la_chua_do():
    # Sổ có một mẫu không khớp tên nào: khi danh mục thiếu, KHÔNG được suy «mất chốt» từ dữ liệu thiếu.
    so = copy.deepcopy(SO_THAT)
    so["chuan"].append({"ma": "CHET-1", "khop_thi_hanh": "XYZ-9999"})
    kq = LQ.do_q8(so, nap=_nap_gia(tieu_chi_ban_thao=ImportError("x")))
    assert kq["trang_thai"] == LQ.KHONG_DO
    assert not any("mất chốt" in x for x in kq["chi_tiet"])


def test_cong_khai_chuan_thi_hanh_co_nguon():
    """G1/G7 khai chuẩn thi hành trong STANDARDS_BASIS, mỗi mục truy được nguồn — Q1 và Q6 đạt trên mã thật."""
    for q in (LQ.do_q1(), LQ.do_q6(SO_THAT)):
        assert q["trang_thai"] == LQ.DAT, q["chi_tiet"]
    ds1 = [x["standard"] for x in importlib.import_module("g1_quality_gate")._STANDARDS_BASIS]
    ds7 = [x["standard"] for x in importlib.import_module("g7_quality_gate")._STANDARDS_BASIS]
    assert len(ds1) == len(set(ds1)) and len(ds7) == len(set(ds7)), "một chuẩn khai hai lần trong STANDARDS_BASIS"
    g1, g7 = set(ds1), set(ds7)
    assert {"PRISMA-P 2015", "RoB 2 (2019)", "QUADAS-3 (2026)", "SPIRIT-AI 2020"} <= g1
    assert {"CONSORT-AI 2020", "COREQ 2007", "PRIOR 2022"} <= g7 and "SPIRIT-AI 2020" not in g7


def test_nguon_phuong_phap_giu_cho_thi_hanh_khong_doi_dang_ky():
    """11/12/2026 (#602 dời JBI 2015 sang «nguon_phuong_phap»): mẫu sổ khớp tên nguồn phương pháp KHÔNG «mất chốt»;
    nguồn phương pháp chưa có trong sổ KHÔNG bị đòi đăng ký (tài liệu phương pháp không phải chuẩn quốc tế)."""
    th = LQ.chuan_thi_hanh()
    assert any(t.startswith("JBI 2015") for t in th["phuong_phap"])
    assert not any(t.startswith("JBI 2015") for t in th["ten"])
    bt = copy.deepcopy(importlib.import_module("bien_the_thiet_ke").BIEN_THE)
    k = next(iter(bt))
    bt[k] = dict(bt[k], nguon_phuong_phap=tuple(bt[k].get("nguon_phuong_phap") or ())
                 + (("PHUONG-PHAP-LA 2031", "Ai đó 2031", "88888888"),))
    so = copy.deepcopy(SO_THAT)
    so["chuan"].append({"ma": "PP-CHI-PHUONG-PHAP", "khop_thi_hanh": r"PHUONG-PHAP-LA 2031"})
    kq = LQ.do_q8(so, nap=_nap_gia(bien_the_thiet_ke={"BIEN_THE": bt}))
    assert kq["trang_thai"] == LQ.DAT, kq["chi_tiet"]
    kq2 = LQ.do_q8(SO_THAT, nap=_nap_gia(bien_the_thiet_ke={"BIEN_THE": bt}))
    assert kq2["trang_thai"] == LQ.DAT, kq2["chi_tiet"]


def test_nguon_phuong_phap_vang_thi_mau_van_mat_chot():
    """Bỏ JBI 2015 khỏi «nguon_phuong_phap» của tổng quan ô ⇒ mẫu sổ JBI-UMBRELLA-2015 «mất chốt» trở lại."""
    bt = copy.deepcopy(importlib.import_module("bien_the_thiet_ke").BIEN_THE)
    bt["umbrella_review"] = dict(bt["umbrella_review"], nguon_phuong_phap=())
    kq = LQ.do_q8(SO_THAT, nap=_nap_gia(bien_the_thiet_ke={"BIEN_THE": bt}))
    assert any(x.startswith("JBI-UMBRELLA-2015:") and "mất chốt" in x for x in kq["chi_tiet"])
