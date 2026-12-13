# -*- coding: utf-8 -*-
"""SỔ YÊU CẦU HOÀN THIỆN CỦA BÁC SĨ (07/12/2026) — chống «báo hoàn thiện» bằng lời tự khai và chống quên giữa phiên.

Bác sĩ 07/12/2026 (nguyên văn): «Đó là tất cả vấn đề được báo là giao hoàn thiện và báo là hoàn thiện không biết đã đúng
và trung thực chưa» và «Thực hiện tất cả các vấn đề hoàn thiện cho tôi đảm bảo sự trung thực và đừng để quên sau đó xây
đi xây lại hệ thống mất thời gian;Tất cả đã có nguyên tắc hãy thực hiện đúng trung thực».

Chốt giữ:
  • từng loại phép đo: đạt / hệ còn việc / chưa đo được đúng nghĩa (docstring không làm xanh giả; vắng repo gốc ⇒ ⚪);
  • gộp xấu nhất, phụ thuộc, phụ thuộc vòng ⇒ ⚪;
  • việc cần lời bác sĩ: chưa có dự thảo ⇒ 🤖 (hệ soạn trước — NTD-00); có dự thảo ⇒ 👤; đã duyệt ⇒ 🤖 áp ngay;
    quyết định «không làm» ⇒ đóng có ghi rõ; «hoãn» chỉ tới ngày hẹn;
  • mã thoát đúng khuôn lớp Governor (CHO_BAC_SI không đổi mã), lỗi sổ ⇒ lỗi chung;
  • Governor: CHO_BAC_SI ⇒ dòng 👤 `viec_nguoi`, KHÔNG đếm là đạt; lượt tuần cộng vào `cho_nguoi`;
  • sổ THẬT: mọi yêu cầu có lời bác sĩ, loại phép đo hợp lệ, chạy được không lỗi.
Fixture tự dựng, ngoại tuyến. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
import yeu_cau_hoan_thien as Y  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _j  # noqa: E402

HOM_NAY = dt.date(2026, 12, 7)


def _ghi(p: Path, noi_dung: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(noi_dung, encoding="utf-8", newline="\n")
    return p


def _ng(tmp_path, goc=True, so=None):
    repo = tmp_path / "yk"
    repo.mkdir(exist_ok=True)
    g = None
    if goc:
        g = tmp_path / "goc"
        (g / "sync").mkdir(parents=True, exist_ok=True)
        (g / "tools").mkdir(parents=True, exist_ok=True)
    return Y._NgCanh(repo, g, so or {"yeu_cau": []})


def _so(*yc, engine=None):
    return {"schema": Y.SCHEMA_SO, "yeu_cau": list(yc), **({"engine": engine} if engine is not None else {})}


def _yc(ma, *phep, **them):
    return {"ma": ma, "ten": ma, "loi_bac_si": "lời nguyên văn", "phep_do": list(phep), **them}


# ───────────────────────────────────────────────────────────────────────────── từng loại phép đo
def test_ton_tai_dat_thieu_va_vang_goc(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "tools/a.py", "x = 1\n")
    assert Y.do_ton_tai(ng, {"tep": ["tools/a.py"]})[0] == Y.DAT
    tt, ct = Y.do_ton_tai(ng, {"tep": ["tools/a.py", "tools/b.py"]})
    assert tt == Y.HONG and "tools/b.py" in ct[0]
    assert Y.do_ton_tai(_ng(tmp_path, goc=False), {"tep": ["goc:tools/x.py"]})[0] == Y.CHUA_DO
    assert Y.do_ton_tai(ng, {"tep": []})[0] == Y.CHUA_DO


def test_ham_ast_chi_nhan_dinh_nghia_that(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "tools/m.py",
         '"""cham_chon_mau là hàm sẽ có"""\n# def cham_chon_mau(): pass\ndef khac():\n    pass\n')
    tt, ct = Y.do_ham_ast(ng, {"tep": "tools/m.py", "ham": ["cham_chon_mau"]})
    assert tt == Y.HONG and "cham_chon_mau" in ct[0]
    _ghi(ng.repo / "tools/m.py", "class K:\n    def cham_chon_mau(self):\n        pass\n")
    assert Y.do_ham_ast(ng, {"tep": "tools/m.py", "ham": ["cham_chon_mau"]})[0] == Y.DAT
    assert Y.do_ham_ast(ng, {"tep": "tools/vang.py", "ham": ["x"]})[0] == Y.HONG
    _ghi(ng.repo / "tools/hong.py", "def (:\n")
    assert Y.do_ham_ast(ng, {"tep": "tools/hong.py", "ham": ["x"]})[0] == Y.CHUA_DO


def test_lenh_con_ast_doc_add_parser_that(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "tools/c.py", 'import argparse\nap = argparse.ArgumentParser()\nsub = ap.add_subparsers()\n'
                                 'sub.add_parser("kiem")\n# sub.add_parser("trich-dan")\nx = "trich-dan"\n')
    tt, ct = Y.do_lenh_con_ast(ng, {"tep": "tools/c.py", "lenh": ["kiem", "trich-dan"]})
    assert tt == Y.HONG and "trich-dan" in ct[0]
    _ghi(ng.repo / "tools/c.py", 'sub.add_parser("kiem")\nsub.add_parser("trich-dan")\n')
    assert Y.do_lenh_con_ast(ng, {"tep": "tools/c.py", "lenh": ["kiem", "trich-dan"]})[0] == Y.DAT


def test_json_co_ma(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "config/q.json", json.dumps({"chuan": [{"ma": "FAIR-2016"}, {"ma": "GRADE-2008"}]}))
    pd = {"tep": "config/q.json", "duong": "chuan", "khoa": "ma", "mau": ["^FAIR", "^ALCOA", "^GRADE"]}
    tt, ct = Y.do_json_co_ma(ng, pd)
    assert tt == Y.HONG and "^ALCOA" in ct[0] and "^GRADE" not in ct[0]
    _ghi(ng.repo / "config/q.json", json.dumps({"chuan": [{"ma": "FAIR-2016"}, {"ma": "GRADE-2008"},
                                                          {"ma": "ALCOA-PLUS"}]}))
    assert Y.do_json_co_ma(ng, pd)[0] == Y.DAT
    _ghi(ng.repo / "config/q.json", "{hỏng")
    assert Y.do_json_co_ma(ng, pd)[0] == Y.CHUA_DO


def test_json_truong_khoa_truong_hoac_toi_thieu_va_chuoi(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "c.json", json.dumps({"cong": {"G0": [{"ma": "A", "x": "1"}], "G1": [{"ma": "B", "x": ""}]},
                                         "r": {"R-1": {"test": [], "test_goc": ["t"]}, "R-2": {"test": []}},
                                         "s": {"TT": "Trung thực", "KH": ""}}))
    tt, ct = Y.do_json_truong(ng, {"tep": "c.json", "duong": "cong", "khoa": ["G0", "G1", "G2"], "truong": ["x"]})
    assert tt == Y.HONG and any("G2" in c for c in ct) and any("B: thiếu x" in c for c in ct)
    tt, ct = Y.do_json_truong(ng, {"tep": "c.json", "duong": "r", "truong": [], "truong_hoac": [["test", "test_goc"]]})
    assert tt == Y.HONG and ct == ["R-2: thiếu test/test_goc"]
    tt, ct = Y.do_json_truong(ng, {"tep": "c.json", "duong": "s", "truong": []})
    assert tt == Y.HONG and ct == ["KH: rỗng"]
    tt, ct = Y.do_json_truong(ng, {"tep": "c.json", "duong": "cong", "truong": ["ma"], "toi_thieu": 3})
    assert tt == Y.HONG and "cần ≥ 3" in ct[-1]
    assert Y.do_json_truong(ng, {"tep": "c.json", "duong": "cong", "truong": ["ma"]})[0] == Y.DAT
    assert Y.do_json_truong(ng, {"tep": "c.json", "duong": "vang", "truong": ["ma"]})[0] == Y.HONG


def test_json_chua_do_chu_sau_nfc(tmp_path):
    """YC-25 (13/12/2026): đo CHỮ nguyên tắc — json_duong không phân biệt chữ cũ với chữ mới."""
    import unicodedata
    ng = _ng(tmp_path)
    nfd = unicodedata.normalize("NFD", "phản biện có nguồn gốc kiểm được")
    _ghi(ng.repo / "n.json", json.dumps({"cong": {"G8": [{"noi_dung": nfd}, {"noi_dung": 3}]}}, ensure_ascii=False))
    assert Y.do_json_chua(ng, {"tep": "n.json", "duong": "cong.G8.0.noi_dung", "chua": ["nguồn gốc kiểm được"]})[0] \
        == Y.DAT
    tt, ct = Y.do_json_chua(ng, {"tep": "n.json", "duong": "cong.G8.0.noi_dung", "chua": ["nguồn gốc", "Claude API"]})
    assert tt == Y.HONG and "Claude API" in ct[0] and "nguồn gốc»" not in ct[0]
    assert Y.do_json_chua(ng, {"tep": "n.json", "duong": "cong.G8.1.noi_dung", "chua": ["x"]})[0] == Y.HONG
    assert Y.do_json_chua(ng, {"tep": "n.json", "duong": "cong.G9.0", "chua": ["x"]})[0] == Y.HONG
    assert Y.do_json_chua(ng, {"tep": "n.json", "duong": "cong.G8.0.noi_dung", "chua": []})[0] == Y.CHUA_DO
    assert Y._PHEP_DO["json_chua"] is Y.do_json_chua


def test_json_duong_va_so_toi_da(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.goc / "state/hom-viec.json", json.dumps({"giay_chay": 95.5, "nhip": {"tu_thi_cong": {}}}))
    assert Y.do_json_so_toi_da(ng, {"tep": "goc:state/hom-viec.json", "duong": "giay_chay", "toi_da": 120})[0] == Y.DAT
    assert Y.do_json_so_toi_da(ng, {"tep": "goc:state/hom-viec.json", "duong": "giay_chay", "toi_da": 60})[0] == Y.HONG
    tt, ct = Y.do_json_so_toi_da(ng, {"tep": "goc:state/hom-viec.json", "duong": "khac", "toi_da": 60})
    assert tt == Y.HONG and "chưa ghi số" in ct[0]
    assert Y.do_json_duong(ng, {"tep": "goc:state/hom-viec.json", "duong": "nhip.tu_thi_cong"})[0] == Y.HONG  # rỗng
    assert Y.do_json_duong(ng, {"tep": "goc:state/hom-viec.json", "duong": "giay_chay"})[0] == Y.DAT


def test_ast_chuoi_bo_docstring(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "tools/g7.py", '"""đọc khối da_so_sanh"""\ndef f():\n    """da_so_sanh"""\n    return 1\n')
    tt, ct = Y.do_ast_chuoi(ng, {"tep": ["tools/g7.py"], "chuoi": ["da_so_sanh"]})
    assert tt == Y.HONG and "da_so_sanh" in ct[0]
    _ghi(ng.repo / "tools/g7b.py", 'def f(d):\n    return d.get("da_so_sanh")\n')
    assert Y.do_ast_chuoi(ng, {"tep": ["tools/g7.py", "tools/g7b.py"], "chuoi": ["da_so_sanh"]})[0] == Y.DAT


def _cong_cu_gia(ng, bien_the, kich_ban, xu_ly=None):
    _ghi(ng.repo / "tools/bien_the_thiet_ke.py", f"BIEN_THE = {bien_the!r}\n")
    _ghi(ng.repo / "tools/gia_lap_bien_the_kho.py", f"def kich_ban_kho():\n    return {kich_ban!r}\n")
    if xu_ly is not None:
        _ghi(ng.repo / "tools/gia_dinh_mo_hinh.py", f"XU_LY = {xu_ly!r}\n")


def test_bien_the_tron_vong(tmp_path):
    ng = _ng(tmp_path)
    ci = ng.repo / ".github/workflows/gia-lap-16.yml"
    _ghi(ci, '          - { kb: kb_a, node: "test_gia_lap_bien_the_kho[kb_a]" }\n')
    kb = {"a": {"id_test": "kb_a", "pi": {"G1": {"bien_the_thiet_ke": {"ma": "crossover"}}}},
          "b": {"id_test": "kb_b", "pi": {"G1": {}}}}
    _cong_cu_gia(ng, {"crossover": {}, "single_arm": {}}, kb)
    tt, ct = Y.do_bien_the_tron_vong(ng, {})
    assert tt == Y.HONG and "1/2" in ct[0] and "single_arm" in ct[0] and "chưa vào CI" not in ct[0]
    kb["b"]["pi"]["G1"]["bien_the_thiet_ke"] = {"ma": "single_arm"}
    _cong_cu_gia(ng, {"crossover": {}, "single_arm": {}}, kb)
    # 10/12/2026 (YC-06): có kịch bản mà chưa vào ma trận CI ⇒ chưa tính (giám khảo chưa chấm)
    tt, ct = Y.do_bien_the_tron_vong(ng, {})
    assert tt == Y.HONG and "1/2" in ct[0] and "chưa vào CI: single_arm" in ct[0]
    _ghi(ci, '          - { kb: kb_a, node: "x[kb_a]" }\n          - { kb: kb_b, node: "x[kb_b]" }\n')
    assert Y.do_bien_the_tron_vong(ng, {})[0] == Y.DAT
    ci.unlink()
    assert Y.do_bien_the_tron_vong(ng, {})[0] == Y.HONG
    _ghi(ng.repo / "tools/gia_lap_bien_the_kho.py", "raise RuntimeError('hỏng')\n")
    assert Y.do_bien_the_tron_vong(ng, {})[0] == Y.CHUA_DO


def test_xu_ly_gia_dinh(tmp_path):
    ng = _ng(tmp_path)
    _cong_cu_gia(ng, {}, {}, {"hc3": ("HC3", True), "partial_po": ("PO từng phần", False)})
    tt, ct = Y.do_xu_ly_gia_dinh(ng, {})
    assert tt == Y.HONG and "partial_po" in ct[0] and "hc3" not in ct[0]
    _cong_cu_gia(ng, {}, {}, {"hc3": ("HC3", True), "partial_po": ("PO từng phần", True)})
    assert Y.do_xu_ly_gia_dinh(ng, {})[0] == Y.DAT


def _khung(g, vh, toi_cao="Một câu.", hht=("x",)):
    return {"toi_cao": toi_cao, "van_hanh": vh, "huong_hoan_thien": list(hht)}


def test_khung_cong(tmp_path):
    ng = _ng(tmp_path)
    cong = {f"G{i}": [{"ma": f"N{i}-{j}"} for j in range(1, 6)] for i in range(11)}
    so = {"cong": cong}
    _ghi(ng.repo / "config/nguyen_tac_cong.json", json.dumps(so))
    tt, ct = Y.do_khung_cong(ng, {})
    assert tt == Y.HONG and "chưa có «khung_cong»" in ct[0]
    so["khung_cong"] = {g: _khung(g, [f"{g.replace('G', 'N')}-{j}" for j in (1, 2, 3)]) for g in cong}
    so["anh_xa_khung_bac_si"] = {f"G{i}": ["G0"] for i in range(1, 11)}
    _ghi(ng.repo / "config/nguyen_tac_cong.json", json.dumps(so))
    assert Y.do_khung_cong(ng, {})[0] == Y.DAT
    so["khung_cong"]["G3"] = _khung("G3", ["N3-1", "N3-2"])            # < 3 vận hành
    so["khung_cong"]["G4"] = _khung("G4", ["N4-1", "N4-2", "N9-9"])    # mã không thuộc cổng
    so["khung_cong"]["G5"] = _khung("G5", ["N5-1", "N5-2", "N5-3"], toi_cao="")
    del so["anh_xa_khung_bac_si"]["G7"]
    _ghi(ng.repo / "config/nguyen_tac_cong.json", json.dumps(so))
    tt, ct = Y.do_khung_cong(ng, {})
    noi = " | ".join(ct)
    assert tt == Y.HONG and "G3: nguyên tắc vận hành phải 3–7" in noi and "N9-9" in noi
    assert "G5: thiếu nguyên tắc tối cao" in noi and "G7" in noi


def test_engine_khung(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "tools/e.py", "def co_that():\n    pass\nMAU = \'\'\'\ndef chi_trong_chuoi():\n    pass\n\'\'\'\n")
    _ghi(ng.repo / "tests/test_e.py", "def test_x():\n    pass\n")
    co = {"ten": "A", "cong_khung": "G1", "trang_thai": "CO",
          "anh_xa": [{"tep": "tools/e.py", "ham": "co_that"}], "test": ["tests/test_e.py"]}
    ng.so = {"engine": [co]}
    tt, ct = Y.do_engine_khung(ng, {})
    assert tt == Y.DAT and "1 có · 0 một phần · 0 chưa có / 1 engine" in ct[0]
    ng.so["engine"] += [
        {"ten": "B", "cong_khung": "G6", "trang_thai": "CHUA", "thieu": "chưa có hàm"},
        {"ten": "C", "cong_khung": "G9", "trang_thai": "MOT_PHAN", "thieu": "chưa có điểm",
         "anh_xa": [{"tep": "tools/e.py", "ham": "da_xoa_khoi_ma"}]},
        {"ten": "D", "cong_khung": "G2", "trang_thai": "CO", "test": ["tests/test_e.py"],
         "anh_xa": [{"tep": "tools/e.py", "ham": "chi_trong_chuoi"}]},
        {"ten": "E", "cong_khung": "G3", "trang_thai": "CO", "test": ["tests/test_e.py"]},
        {"ten": "F", "cong_khung": "G4", "trang_thai": "CO", "anh_xa": [{"tep": "tools/e.py", "ham": "co_that"}]},
        {"ten": "H", "cong_khung": "G5", "trang_thai": "CO", "test": ["tests/khong_co.py"],
         "anh_xa": [{"tep": "tools/e.py", "ham": "co_that"}]},
        {"ten": "K", "cong_khung": "G7", "trang_thai": "DA_XONG", "anh_xa": []},
    ]
    tt, ct = Y.do_engine_khung(ng, {})
    assert tt == Y.HONG and "5 có · 1 một phần · 1 chưa có / 8 engine" in ct[0]
    for chu in ("G6 B: chưa có — chưa có hàm", "G9 C: một phần — chưa có điểm",
                "G9 C: ánh xạ gãy — tools/e.py không còn hàm da_xoa_khoi_ma",   # mục một phần cũng kiểm ánh xạ
                "G2 D: ánh xạ gãy — tools/e.py không còn hàm chi_trong_chuoi",  # hàm trong chuỗi mẫu ≠ hàm thật
                "G3 E: khai CO mà không có ánh xạ", "G4 F: khai CO mà không có tệp test",
                "G5 H: tệp test không tồn tại — tests/khong_co.py", "G7 K: trạng thái lạ"):
        assert chu in "\n".join(ct), chu
    ng.so = {"engine": []}
    assert Y.do_engine_khung(ng, {})[0] == Y.CHUA_DO


def test_engine_khung_thong_bao_gom_khong_cat_dem(tmp_path):
    ng = _ng(tmp_path)
    ng.so = {"engine": [{"ten": f"X{i}", "cong_khung": "G1", "trang_thai": "CHUA"} for i in range(9)]}
    tt, ct = Y.do_engine_khung(ng, {})
    assert tt == Y.HONG and "9 điểm chưa đạt" in ct[0] and "… và 3 điểm khác (dòng dưới)" in ct[0]
    assert ct[1:] == ["G1 X6: chưa có", "G1 X7: chưa có", "G1 X8: chưa có"]


def _kiem(tmp_path, *yc, goc=True, hom_nay=HOM_NAY, engine=None):
    repo = tmp_path / "yk"
    repo.mkdir(exist_ok=True)
    g = tmp_path / "goc"
    if goc:
        (g / "sync").mkdir(parents=True, exist_ok=True)
        (g / "tools").mkdir(parents=True, exist_ok=True)
    return Y.kiem(repo, so=_so(*yc, engine=engine), goc=g if goc else None, hom_nay=hom_nay)


def _co(tmp_path, ten="tools/co.py"):
    _ghi(tmp_path / "yk" / ten, "x = 1\n")
    return {"loai": "ton_tai", "tep": [ten]}


VANG = {"loai": "ton_tai", "tep": ["tools/vang.py"]}
VANG_GOC = {"loai": "ton_tai", "tep": ["goc:tools/vang.py"]}


def test_gop_xau_nhat_va_ma_thoat(tmp_path):
    co = _co(tmp_path)
    kq = _kiem(tmp_path, _yc("YC-A", co), _yc("YC-B", co, VANG))
    assert [x["trang_thai"] for x in kq["yeu_cau"]] == [Y.DAT, Y.HONG] and kq["ma_thoat"] == 1
    kq = _kiem(tmp_path, _yc("YC-A", co), _yc("YC-B", co, VANG_GOC), goc=False)
    assert kq["yeu_cau"][1]["trang_thai"] == Y.CHUA_DO and kq["ma_thoat"] == 2
    kq = _kiem(tmp_path, _yc("YC-A", co, VANG, VANG_GOC), goc=False)
    assert kq["yeu_cau"][0]["trang_thai"] == Y.HONG  # việc hệ thắng ⚪
    assert _kiem(tmp_path, _yc("YC-A", co))["ma_thoat"] == 0
    assert _kiem(tmp_path)["ma_thoat"] == 2  # sổ rỗng ⇒ chưa đo được


def test_loai_la_va_khong_phep_do_la_chua_do(tmp_path):
    kq = _kiem(tmp_path, _yc("YC-A", {"loai": "doan_mo"}), _yc("YC-B"))
    assert [x["trang_thai"] for x in kq["yeu_cau"]] == [Y.CHUA_DO, Y.CHUA_DO]
    assert "loại phép đo lạ" in kq["yeu_cau"][0]["chi_tiet"][0]


def test_phu_thuoc_va_vong(tmp_path):
    co = _co(tmp_path)
    kq = _kiem(tmp_path, _yc("YC-A", {"loai": "phu_thuoc", "yeu_cau": ["YC-B"]}), _yc("YC-B", VANG),
               _yc("YC-C", {"loai": "phu_thuoc", "yeu_cau": ["YC-D"]}), _yc("YC-D", co),
               _yc("YC-E", {"loai": "phu_thuoc", "yeu_cau": ["YC-F"]}),
               _yc("YC-F", {"loai": "phu_thuoc", "yeu_cau": ["YC-E"]}),
               _yc("YC-G", {"loai": "phu_thuoc", "yeu_cau": ["YC-VANG"]}))
    tt = {x["ma"]: x["trang_thai"] for x in kq["yeu_cau"]}
    assert tt["YC-A"] == Y.HONG and tt["YC-C"] == Y.DAT
    assert tt["YC-E"] == Y.CHUA_DO and tt["YC-F"] == Y.CHUA_DO and tt["YC-G"] == Y.CHUA_DO


def test_duyet_chua_du_thao_la_viec_he_co_du_thao_la_cho_bac_si(tmp_path):
    duyet = {"du_thao": "goc:audit/GOI-QUYET-DINH-X_*.md", "tham_quyen": "TQ-11"}
    kq = _kiem(tmp_path, _yc("YC-A", VANG, duyet=duyet))
    x = kq["yeu_cau"][0]
    assert x["trang_thai"] == Y.HONG and "chưa có dự thảo + gói 8 thành phần" in x["chi_tiet"][0]
    _ghi(tmp_path / "goc/audit/GOI-QUYET-DINH-X_20261207.md", "# gói\n")
    kq = _kiem(tmp_path, _yc("YC-A", VANG, duyet=duyet))
    x = kq["yeu_cau"][0]
    assert x["trang_thai"] == Y.CHO
    assert "GOI-QUYET-DINH-X_20261207.md" in x["chi_tiet"][0] and "TQ-11" in x["chi_tiet"][0]
    assert kq["ma_thoat"] == 0 and kq["tong"][Y.CHO] == 1  # chờ bác sĩ không phải lỗi của hệ


def test_duyet_da_duyet_thanh_viec_he_ap_ngay(tmp_path):
    _ghi(tmp_path / "goc/audit/GOI-QUYET-DINH-X_20261207.md", "# gói\n")
    duyet = {"du_thao": "goc:audit/GOI-QUYET-DINH-X_*.md", "da_duyet": {"ngay": "2026-12-08", "loi_bac_si": "Duyệt"}}
    x = _kiem(tmp_path, _yc("YC-A", VANG, duyet=duyet))["yeu_cau"][0]
    assert x["trang_thai"] == Y.HONG and "hệ áp ngay" in x["chi_tiet"][0]


def test_quyet_dinh_khong_lam_va_hoan(tmp_path):
    qd = {"ket": "khong_lam", "ngay": "2026-12-08", "loi_bac_si": "Không làm"}
    x = _kiem(tmp_path, _yc("YC-A", VANG, duyet={"quyet_dinh": qd}))["yeu_cau"][0]
    assert x["trang_thai"] == Y.DAT and "không làm" in x["chi_tiet"][0] and "chưa xây" in x["chi_tiet"][0]
    qd = {"ket": "khong_lam", "ngay": "2026-12-08", "loi_bac_si": ""}  # không có lời bác sĩ ⇒ không đóng
    assert _kiem(tmp_path, _yc("YC-A", VANG, duyet={"quyet_dinh": qd}))["yeu_cau"][0]["trang_thai"] == Y.HONG
    qd = {"ket": "hoan", "den_ngay": "2026-12-20", "ngay": "2026-12-08", "loi_bac_si": "Hoãn"}
    assert _kiem(tmp_path, _yc("YC-A", VANG, duyet={"quyet_dinh": qd}))["yeu_cau"][0]["trang_thai"] == Y.DAT
    qua_han = _kiem(tmp_path, _yc("YC-A", VANG, duyet={"quyet_dinh": qd}), hom_nay=dt.date(2026, 12, 21))
    assert qua_han["yeu_cau"][0]["trang_thai"] == Y.HONG


def test_gioi_han_in_khi_dat(tmp_path):
    co = _co(tmp_path)
    x = _kiem(tmp_path, _yc("YC-A", co, gioi_han="chỉ kiểm cấu trúc"))["yeu_cau"][0]
    assert x["trang_thai"] == Y.DAT and x["chi_tiet"] == ["giới hạn: chỉ kiểm cấu trúc"]


def test_loi_so_la_loi_chung(tmp_path):
    co = _co(tmp_path)
    kq = _kiem(tmp_path, _yc("YC-A", co), _yc("YC-A", co), {"ten": "không mã"},
               {"ma": "YC-B", "phep_do": [co], "loi_bac_si": " "})
    assert kq["ma_thoat"] == 1
    noi = " | ".join(kq["loi_chung"])
    assert "trùng: YC-A" in noi and "không có mã" in noi and "YC-B: thiếu lời bác sĩ" in noi
    repo = tmp_path / "yk"
    kq = Y.kiem(repo, so={"schema": "khac"}, goc=None, hom_nay=HOM_NAY)
    assert kq["ma_thoat"] == 1 and "sai khuôn" in kq["loi_chung"][0]
    kq = Y.kiem(tmp_path / "khong-co", goc=None, hom_nay=HOM_NAY)
    assert kq["ma_thoat"] == 2 and kq["yeu_cau"] == [] and "không đọc được" in kq["chua_doc_duoc"]


# ───────────────────────────────────────────────────────────────────────────── sổ THẬT
def test_so_that_hop_le_va_chay_duoc():
    so = json.loads(Y.TEP_SO.read_text(encoding="utf-8"))
    assert so["schema"] == Y.SCHEMA_SO and so["nguon"]["chi_thi"].startswith("Thực hiện tất cả các vấn đề hoàn thiện")
    ma = [x["ma"] for x in so["yeu_cau"]]
    assert len(ma) == len(set(ma)) >= 26
    for x in so["yeu_cau"]:
        assert x["loi_bac_si"].strip() and x["phep_do"], x["ma"]
        for pd in x["phep_do"]:
            assert pd["loai"] in Y._PHEP_DO or pd["loai"] == "phu_thuoc", (x["ma"], pd["loai"])
        assert x.get("viec") is None or 1 <= x["viec"] <= 10
        if x.get("duyet"):
            assert x["duyet"]["du_thao"].startswith("goc:audit/GOI-QUYET-DINH-"), x["ma"]
    kq = Y.kiem(hom_nay=HOM_NAY)
    assert kq["loi_chung"] == [] and len(kq["yeu_cau"]) == len(ma)
    for x in kq["yeu_cau"]:
        assert not any("loại phép đo lạ" in c or "lỗi:" in c for c in x["chi_tiet"]), x


def test_cli_ma_thoat_khop_json(capsys):
    rc = Y.main(["kiem", "--json"])
    kq = json.loads(capsys.readouterr().out)
    assert rc == kq["ma_thoat"] and kq["schema"] == Y.SCHEMA_KQ


# ───────────────────────────────────────────────────────────────────────────── Governor
LUC = dt.datetime(2026, 12, 7, tzinfo=dt.timezone.utc)


def _ket_yc(*tt, ma_thoat):
    return (ma_thoat, _j({"yeu_cau": [{"ma": f"YC-{i}", "trang_thai": t, "chi_tiet": [f"ct {i}"],
                                       "lenh": f"lệnh {i}"} for i, t in enumerate(tt)], "ma_thoat": ma_thoat}), "")


def test_governor_cho_bac_si_thanh_viec_nguoi_khong_dem_dat():
    kq = G.luot([ST], Chay(yeu_cau_hoan_thien_py__kiem=_ket_yc("DAT", "CHO_BAC_SI", "CHO_BAC_SI", ma_thoat=0)),
                bay_gio=LUC)
    vn = [x for x in kq["viec_nguoi_chung"] if x["nguon"] == "yeu_cau_hoan_thien"]
    assert len(vn) == 1 and "2 mục chờ bác sĩ duyệt" in vn[0]["mo_ta"] and vn[0]["lenh"] == "lệnh 1"
    tt = kq["lop_he"]["yeu_cau_hoan_thien"]
    assert tt["dat"] == 1 and tt["cho_bac_si"] == 2 and tt["can_sua"] == 0
    assert kq["tong"]["cho_nguoi"] >= 1
    assert not [x for x in kq["khong_do_chung"] + kq["viec_he_chung"] if x["nguon"] == "yeu_cau_hoan_thien"]
    assert "👤" in G.bao_cao_md(kq) and "2 chờ bác sĩ duyệt" in G.bao_cao_md(kq)


def test_governor_hong_va_trang_thai_la():
    kq = G.luot([ST], Chay(yeu_cau_hoan_thien_py__kiem=_ket_yc("HONG", "XANH_LA", ma_thoat=1)), bay_gio=LUC)
    assert [x for x in kq["viec_he_chung"] if x["nguon"] == "yeu_cau_hoan_thien"]
    assert [x for x in kq["khong_do_chung"] if x["nguon"] == "yeu_cau_hoan_thien"]  # trạng thái lạ ⇒ ⚪
    assert kq["lop_he"]["yeu_cau_hoan_thien"]["dat"] == 0


def test_governor_lop_he_song_viec_nguoi_khong_doi_ma():
    kq = G.lop_he_song(Chay(yeu_cau_hoan_thien_py__kiem=_ket_yc("DAT", "CHO_BAC_SI", ma_thoat=0)), bay_gio=LUC)
    assert kq["ma_thoat"] == 0 and len(kq["viec_nguoi"]) == 1
    assert kq["viec_nguoi"][0]["nguon"] == "yeu_cau_hoan_thien"


def test_governor_goi_dung_kiem_json_va_hien_chuong_co_r29():
    chay = Chay()
    G.lop_he_song(chay, bay_gio=LUC)
    assert chay.da_goi("yeu_cau_hoan_thien.py") == [["yeu_cau_hoan_thien.py", "kiem", "--json"]]
    hc = json.loads(G.TEP_HIEN_CHUONG.read_text(encoding="utf-8"))
    r29 = next(r for r in hc["yeu_cau"] if r["ma"] == "R-29")
    assert "tools/yeu_cau_hoan_thien.py" in r29["do_bang"]
    assert any("R-29" in f["dap_ung"] for f in hc["chuc_nang"])
    assert G.kiem_hien_chuong_tep()["loi"] == []


def test_hop_dong_that_governor_doc_dau_ra_that(capsys):
    """Đưa (mã, stdout) THẬT của `yeu_cau_hoan_thien.main` vào governor ⇒ không có dòng «lệch»/«mâu thuẫn»."""
    rc = Y.main(["kiem", "--json"])
    out = capsys.readouterr().out
    kq = G.lop_he_song(Chay(yeu_cau_hoan_thien_py__kiem=(rc, out, "")), bay_gio=LUC)
    dong = [x["mo_ta"] for x in kq["khong_do"] if x["nguon"] == "yeu_cau_hoan_thien"]
    assert not any("lệch" in d or "mâu thuẫn" in d or "không đọc được" in d for d in dong), dong
    assert kq["tom_tat"]["yeu_cau_hoan_thien"]["doc_duoc"]
