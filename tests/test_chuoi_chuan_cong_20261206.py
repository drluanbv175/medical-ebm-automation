# -*- coding: utf-8 -*-
"""Ma trận chuỗi chuẩn theo cổng (06/12/2026) — cửa vào · bộ sinh riêng · cửa ra nội dung · cửa ra trình bày.

Khoá: (1) ma trận đo trên mã sống — 11 cổng V/S/R-ND đạt; (2) ⚪ «chưa đo được» KHÔNG BAO GIỜ thành đạt (mã 2);
(3) phát hiện gắn đúng cổng («G1» không dính «G10»), phát hiện mồ côi vào dòng «Toàn hệ» chứ không bị bỏ;
(4) bộ sinh thiếu cửa vào / cửa vào đứng sau dòng ghi / ký không qua chốt cửa vào ⇒ đỏ.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import importlib
import json
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import chuoi_chuan_cong as C  # noqa: E402

LQ_XANH = {"phep_do": [{"ma": f"Q{i}", "trang_thai": C.DAT, "chi_tiet": []} for i in range(1, 8)]}


def _lq(*q):
    return {"phep_do": [{"ma": m, "trang_thai": tt, "chi_tiet": list(ct)} for m, tt, ct in q]}


@pytest.fixture(scope="module")
def that():
    return C.do(ROOT, ket_lq=LQ_XANH, phu_ma=[])


# ───────────────────────────────────────────────────────────────────────────── dữ liệu thật
@pytest.mark.parametrize("cong", C.CONG)
def test_bo_sinh_khop_run_pipeline(cong):
    import run_pipeline as RP
    assert (ROOT / C.bo_sinh(cong)).resolve() == RP._script_for(cong).resolve()


def test_that_v_s_rnd_dat_ca_11_cong(that):
    for d in that["cong"]:
        for c in ("V", "S", "R-ND"):
            assert d["o"][c]["trang_thai"] == C.DAT, (d["cong"], c, d["o"][c]["chi_tiet"])
        assert d["o"]["V"]["so_lieu"]["so_truong"] is not None
        assert d["o"]["R-ND"]["so_lieu"]["so_co_so_chuan"] >= 5
        assert d["o"]["R-ND"]["so_lieu"]["so_nguyen_tac"] >= 5
    assert that["ma_thoat"] == 0 and that["tong"][C.DAT] == 11 * 4 + 2


def test_that_lop_quy_chuan_song_khong_co_phat_hien_cong():
    kq = C.do(ROOT, phu_ma=[])
    assert all(d["o"]["R-ND"]["trang_thai"] == C.DAT for d in kq["cong"])
    assert kq["toan_he"]["R-ND"]["trang_thai"] == C.DAT


def test_that_khi_chua_co_bo_kiem_trinh_bay_la_chua_do_khong_phai_dat():
    try:
        importlib.import_module(C.BO_KIEM_TRINH_BAY)
    except ModuleNotFoundError:
        kq = C.do(ROOT, ket_lq=LQ_XANH)
        assert {d["o"]["R-TB"]["trang_thai"] for d in kq["cong"]} == {C.KHONG_DO}
        assert kq["ma_thoat"] == 2 and "PR y khoa #540" in kq["toan_he"]["R-TB"]["chi_tiet"][0]
    else:  # làn #540 đã gộp (06/12/2026) ⇒ cột đo THẬT: mọi điểm lưu đi qua cửa ra chung, không còn ⚪
        kq = C.do(ROOT, ket_lq=LQ_XANH)
        r_tb = {d["cong"]: d["o"]["R-TB"] for d in kq["cong"]}
        assert {o["trang_thai"] for o in r_tb.values()} == {C.DAT}, {c: o["chi_tiet"] for c, o in r_tb.items()}
        assert kq["toan_he"]["R-TB"]["trang_thai"] == C.DAT, kq["toan_he"]["R-TB"]["chi_tiet"]
        # xanh vì ĐÃ đo, không phải vì không có gì để đo
        assert kq["toan_he"]["R-TB"]["so_lieu"]["so_diem_luu"] > 0 and r_tb["G6"]["so_lieu"]["so_diem_luu"] > 0
        assert kq["ma_thoat"] == 0


# ───────────────────────────────────────────────────────────────────────────── ⚪ không bao giờ xanh
@pytest.mark.parametrize("tt, ma", [([C.DAT] * 5, 0), ([C.DAT, C.KHONG_DO], 2), ([C.KHONG_DO, C.VIEC], 1),
                                    ([C.KHONG_DO, C.LOI], 1), ([C.DAT, C.VIEC], 1)])
def test_ma_thoat(tt, ma):
    assert C.ma_thoat(tt) == ma


def test_gop_uu_tien_loi_roi_ra_soat_roi_chua_do():
    assert C._gop(["a"], ["b"], ["c"])["trang_thai"] == C.LOI
    assert C._gop([], ["b"], ["c"])["trang_thai"] == C.VIEC
    assert C._gop([], ["b"])["trang_thai"] == C.KHONG_DO
    assert C._gop([], [])["trang_thai"] == C.DAT


def test_lop_quy_chuan_chua_do_thi_rnd_chua_do(that):
    kq = C.do(ROOT, chi_cong=["G3"], ket_lq=_lq(("Q6", C.KHONG_DO, ["không nạp được g3_quality_gate"])), phu_ma=[])
    assert kq["cong"][0]["o"]["R-ND"]["trang_thai"] == C.KHONG_DO and kq["ma_thoat"] == 2
    kq = C.do(ROOT, chi_cong=["G3"], ket_lq=None, phu_ma=[])
    assert kq["cong"][0]["o"]["R-ND"]["trang_thai"] == C.KHONG_DO
    assert kq["toan_he"]["R-ND"]["trang_thai"] == C.KHONG_DO


# ───────────────────────────────────────────────────────────────────────────── gắn phát hiện đúng cổng
def test_phat_hien_gan_dung_cong_g1_khong_dinh_g10():
    lq = _lq(("Q7", C.LOI, ["NTC-G10-2: viện dẫn TOP-2025 nhưng sổ chưa gắn G10 — …"]))
    kq = C.do(ROOT, chi_cong=["G1", "G10"], ket_lq=lq, phu_ma=[])
    tt = {d["cong"]: d["o"]["R-ND"]["trang_thai"] for d in kq["cong"]}
    assert tt == {"G1": C.DAT, "G10": C.LOI} and kq["ma_thoat"] == 1
    lq = _lq(("Q6", C.LOI, ["ICH-E9: g1_quality_gate thiếu mục khớp"]))
    tt = {d["cong"]: d["o"]["R-ND"]["trang_thai"] for d in C.do(ROOT, chi_cong=["G1", "G10"], ket_lq=lq,
                                                                 phu_ma=[])["cong"]}
    assert tt == {"G1": C.LOI, "G10": C.DAT}


def test_phat_hien_mo_coi_vao_dong_toan_he():
    kq = C.do(ROOT, chi_cong=["G2"], ket_lq=_lq(("Q2", C.LOI, ["SPIRIT-2025: thiếu «nguon»"])), phu_ma=[])
    assert kq["cong"][0]["o"]["R-ND"]["trang_thai"] == C.DAT
    assert kq["toan_he"]["R-ND"]["trang_thai"] == C.LOI and kq["ma_thoat"] == 1


def test_can_ra_soat_la_vang_va_ma_1():
    kq = C.do(ROOT, chi_cong=["G5"], ket_lq=_lq(("Q5", C.VIEC, ["LUAT-91: quá hạn rà soát — gắn G5"])), phu_ma=[])
    assert kq["cong"][0]["o"]["R-ND"]["trang_thai"] == C.VIEC and kq["ma_thoat"] == 1


def test_trinh_bay_gan_dung_cong_va_toan_he():
    phu_ma = [{"tep": "tools/run_g6_auto.py::_RUN_CLI_TEMPLATE", "dong": 1, "loai": "hinh", "ok": False,
               "ly_do": "savefig rời"},
              {"tep": "tools/run_g3_auto.py", "dong": 2, "loai": "docx", "ok": True, "ly_do": ""},
              {"tep": "tools/khac.py", "dong": 3, "loai": "docx", "ok": False, "ly_do": "đi vòng"}]
    kq = C.do(ROOT, chi_cong=["G3", "G6"], ket_lq=LQ_XANH, phu_ma=phu_ma)
    o = {d["cong"]: d["o"]["R-TB"] for d in kq["cong"]}
    assert o["G6"]["trang_thai"] == C.LOI and o["G3"]["trang_thai"] == C.DAT
    assert o["G3"]["so_lieu"]["so_diem_luu"] == 1
    assert kq["toan_he"]["R-TB"]["trang_thai"] == C.LOI and "tools/khac.py" in kq["toan_he"]["R-TB"]["chi_tiet"][0]


def test_bo_kiem_trinh_bay_loi_la_chua_do():
    def nap(ten):
        if ten == C.BO_KIEM_TRINH_BAY:
            raise ModuleNotFoundError(ten)
        return importlib.import_module(ten)
    assert "#540" in C.do_phu_ma_trinh_bay(ROOT, nap)
    hong = types.SimpleNamespace(do_phu_ma=lambda goc: (_ for _ in ()).throw(RuntimeError("x")))
    assert C.do_phu_ma_trinh_bay(ROOT, lambda t: hong).startswith("chưa đo được")
    assert C.o_cua_ra_trinh_bay("G3", "chưa đo được — x")["trang_thai"] == C.KHONG_DO


# ───────────────────────────────────────────────────────────────────────────── V / S / R-ND trên repo giả
def _repo_gia(tmp_path, main_g3, ky="    rc = _chot_cua_vao(args, d)\n"):
    (tmp_path / "tools").mkdir(parents=True)
    (tmp_path / "tools" / "run_g3_auto.py").write_text(main_g3, encoding="utf-8", newline="\n")
    (tmp_path / "tools" / "approve_gate.py").write_text("def _ky(args, d):\n" + ky + "    return 0\n",
                                                        encoding="utf-8", newline="\n")
    return tmp_path


DUNG = 'def main():\n    out.mkdir_khong()\n    CV.chan_neu_loi(out, "G3")\n    out.mkdir(parents=True)\n'


@pytest.mark.parametrize("main_g3, chua", [
    ('def main():\n    out.mkdir(parents=True)\n', "đúng một lần"),
    ('def main():\n    CV.chan_neu_loi(out, "G4")\n', "đúng một lần"),
    ('def main():\n    out.mkdir(parents=True)\n    CV.chan_neu_loi(out, "G3")\n', "SAU dòng ghi đầu tiên"),
    ('def khac():\n    pass\n', "đúng một main()"),
])
def test_cua_vao_do_tren_ma(tmp_path, main_g3, chua):
    o = C.o_cua_vao(_repo_gia(tmp_path, main_g3), "G3", importlib.import_module)
    assert o["trang_thai"] == C.LOI and any(chua in x for x in o["chi_tiet"]), o


def test_cua_vao_dung_va_ky_khong_qua_chot(tmp_path):
    assert C.o_cua_vao(_repo_gia(tmp_path, DUNG), "G3", importlib.import_module)["trang_thai"] == C.DAT
    o = C.o_cua_vao(_repo_gia(tmp_path / "b", DUNG, ky="    pass\n"), "G3", importlib.import_module)
    assert o["trang_thai"] == C.LOI and "_chot_cua_vao" in o["chi_tiet"][0]


def test_cua_vao_thieu_tep_la_chua_do(tmp_path):
    (tmp_path / "tools").mkdir()
    assert C.o_cua_vao(tmp_path, "G3", importlib.import_module)["trang_thai"] == C.KHONG_DO


def test_bo_sinh_thieu_hoac_pipeline_goi_tep_khac(tmp_path):
    o = C.o_bo_sinh(tmp_path, "G3", importlib.import_module)
    assert o["trang_thai"] == C.LOI and any("chưa có bộ sinh" in x for x in o["chi_tiet"])
    gia = types.SimpleNamespace(_script_for=lambda g: ROOT / "tools" / "run_g4_auto.py")
    o = C.o_bo_sinh(ROOT, "G3", lambda t: gia if t == "run_pipeline" else importlib.import_module(t))
    assert o["trang_thai"] == C.LOI and "không phải bộ sinh riêng" in o["chi_tiet"][0]


@pytest.mark.parametrize("co_so, chua", [
    ([{"standard": "X", "scope": "y"}], "không có PMID/DOI/URL"),
    ([], "rỗng"),
    (None, "rỗng"),
])
def test_rnd_co_so_chuan_phai_truy_duoc(co_so, chua):
    gia = types.SimpleNamespace(STANDARDS_BASIS=co_so)
    o = C.o_cua_ra_noi_dung("G3", lambda t: gia, LQ_XANH, None)
    assert o["trang_thai"] == C.LOI and chua in o["chi_tiet"][0]


def test_rnd_doc_ca_ten_rieng_tu():
    gia = types.SimpleNamespace(_STANDARDS_BASIS=({"standard": "X", "doi": "10.1/x"},))
    assert C.o_cua_ra_noi_dung("G0", lambda t: gia, LQ_XANH, None)["trang_thai"] == C.DAT


# ───────────────────────────────────────────────────────────────────────────── CLI
def test_cli(capsys, monkeypatch):
    monkeypatch.setattr(C, "do", lambda chi_cong=None: C.__dict__["_do_goc"](ROOT, chi_cong=chi_cong,
                                                                            ket_lq=LQ_XANH, phu_ma=[]))
    assert C.main(["--cong", "G3"]) == 0
    out = capsys.readouterr().out
    assert "G3" in out and "Toàn hệ" in out and "Cần bác sĩ kiểm chứng." in out
    assert C.main(["--json", "--cong", "G1", "--cong", "G10"]) == 0
    kq = json.loads(capsys.readouterr().out)
    assert [d["cong"] for d in kq["cong"]] == ["G1", "G10"] and kq["schema"] == C.SCHEMA


C._do_goc = C.do
