"""08/12/2026 — G6 phương án (b), phần «nhãn thăm dò + p hiệu chỉnh sang G7».

G6 (chay_sap_g6.khoi_da_so_sanh, cổng G6-AUTO-16) đã tính khối `da_so_sanh` của chỉ mục: p thô + p hiệu chỉnh của họ
SAP §8 và danh sách phân tích phụ/nhóm nhỏ THĂM DÒ (có p mà ngoài họ). Trước bản này bộ sinh G7 không đọc khối đó:
bản thảo in p thô của kết cục phụ như kết quả xác nhận, không có p hiệu chỉnh SAP đã cam kết. Nay:
- bộ sinh (run_g7_auto) gắn nhãn thăm dò trên dòng tiêu đề từng phân tích thăm dò và chép bảng p hiệu chỉnh;
- cổng G7-AUTO-03 (NTC-G7-1 «số liệu lấy từ đầu ra G6») đối chiếu lại với chỉ mục — thiếu nhãn/thiếu bảng/sai p ⇒ CHẶN.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for _p in (str(ROOT), str(TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chay_sap_g6 as CS  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import run_g7_auto as G7  # noqa: E402

from tests.test_g6_auto_16_da_so_sanh_sap_20261205 import _cm, _de_tai_8  # noqa: E402


def _ban_thao(*dong: str) -> str:
    return "\n".join(["# BẢN THẢO", "## III. KẾT QUẢ", "", *dong, "", "## IV. BÀN LUẬN", "bàn luận"])


def _chi_muc(tmp_path: Path, dss: dict) -> Path:
    (tmp_path / G7Q.TEP_SAP_KET_QUA_G6).write_text(json.dumps({"phan_tich": [], "da_so_sanh": dss},
                                                              ensure_ascii=False), encoding="utf-8",
                                                   newline="\n")
    return tmp_path


_HOLM = {"phuong_phap_sap": "holm", "trang_thai": "DA_HIEU_CHINH",
         "ho": [{"id": "chinh", "p_tho": 0.012345678, "p_hieu_chinh": 0.024691356},
                {"id": "dn_tu", "p_tho": 0.04, "p_hieu_chinh": 0.04}],
         "tham_do": ["phu_ldl"]}


def _bang_dung() -> list[str]:
    return [f"*{G7Q.TIEU_DE_DA_SO_SANH_G6} — Holm, họ 2 phân tích*  ", "",
            "| Phân tích | p chưa hiệu chỉnh | p hiệu chỉnh |", "|---|---|---|",
            "| `chinh` | 0,0123 | 0,0247 |", "| `dn_tu` | 0,04 | 0,04 |"]


# ─────────────────────────── đơn vị: cổng ───────────────────────────


def test_khong_co_khoi_da_so_sanh_thi_khong_xet(tmp_path):
    (tmp_path / G7Q.TEP_SAP_KET_QUA_G6).write_text(json.dumps({"phan_tich": []}), encoding="utf-8", newline="\n")
    assert G7Q.doi_chieu_da_so_sanh_g6(tmp_path, _ban_thao("x")) is None
    assert G7Q.doi_chieu_da_so_sanh_g6(tmp_path / "khong_co", _ban_thao("x")) is None


def test_du_bang_va_nhan_thi_dat(tmp_path):
    d = _chi_muc(tmp_path, _HOLM)
    t = _ban_thao(*_bang_dung(), "", f"**`phu_ldl`** (SAP §5) — LDL — _{G7Q.NHAN_THAM_DO_G6}_  ")
    r = G7Q.doi_chieu_da_so_sanh_g6(d, t)
    assert r["status"] == "PASS", r
    assert "2/2" in r["evidence"] and "1 phân tích thăm dò có nhãn" in r["evidence"]


def test_thieu_nhan_tham_do_bi_chan(tmp_path):
    d = _chi_muc(tmp_path, _HOLM)
    r = G7Q.doi_chieu_da_so_sanh_g6(d, _ban_thao(*_bang_dung(), "", "**`phu_ldl`** (SAP §5) — LDL  "))
    assert r["status"] == "BLOCK" and "phu_ldl" in r["evidence"] and "thăm dò" in r["evidence"], r


def test_nhan_o_dong_khac_khong_tinh(tmp_path):
    """Nhãn phải trên CHÍNH dòng tiêu đề của phân tích — một nhãn ở đoạn khác không miễn trừ."""
    d = _chi_muc(tmp_path, _HOLM)
    t = _ban_thao(*_bang_dung(), "", "**`phu_ldl`** (SAP §5) — LDL  ", f"_{G7Q.NHAN_THAM_DO_G6}_")
    assert G7Q.doi_chieu_da_so_sanh_g6(d, t)["status"] == "BLOCK"


def test_phan_tich_tham_do_vang_mat_khong_xet_o_day(tmp_path):
    d = _chi_muc(tmp_path, _HOLM)
    assert G7Q.doi_chieu_da_so_sanh_g6(d, _ban_thao(*_bang_dung()))["status"] == "PASS"


def test_thieu_bang_p_hieu_chinh_bi_chan(tmp_path):
    d = _chi_muc(tmp_path, _HOLM)
    r = G7Q.doi_chieu_da_so_sanh_g6(d, _ban_thao("không có bảng"))
    assert r["status"] == "BLOCK" and G7Q.TIEU_DE_DA_SO_SANH_G6 in r["evidence"], r


def test_bang_o_ngoai_muc_ket_qua_khong_tinh(tmp_path):
    d = _chi_muc(tmp_path, _HOLM)
    t = "\n".join(["## III. KẾT QUẢ", "x", "## IV. BÀN LUẬN", *_bang_dung()])
    assert G7Q.doi_chieu_da_so_sanh_g6(d, t)["status"] == "BLOCK"


@pytest.mark.parametrize("dong_sai", ["| `chinh` | 0,0123 | 0,0123 |",   # in p thô vào cột hiệu chỉnh
                                      "| `chinh` | 0,012 | 0,0247 |",    # làm tròn lại
                                      ])
def test_p_sai_bi_chan(tmp_path, dong_sai):
    d = _chi_muc(tmp_path, _HOLM)
    bang = [dong_sai if x.startswith("| `chinh`") else x for x in _bang_dung()]
    r = G7Q.doi_chieu_da_so_sanh_g6(d, _ban_thao(*bang))
    assert r["status"] == "BLOCK" and "chinh" in r["evidence"], r


def test_thieu_dong_cua_ho_bi_chan(tmp_path):
    d = _chi_muc(tmp_path, _HOLM)
    bang = [x for x in _bang_dung() if not x.startswith("| `dn_tu`")]
    r = G7Q.doi_chieu_da_so_sanh_g6(d, _ban_thao(*bang))
    assert r["status"] == "BLOCK" and "dn_tu" in r["evidence"], r


def test_khong_tinh_duoc_la_chua_do_duoc(tmp_path):
    d = _chi_muc(tmp_path, {"phuong_phap_sap": "holm", "trang_thai": "KHONG_TINH_DUOC", "ho": [],
                            "ly_do": "họ hiệu chỉnh trống", "tham_do": []})
    r = G7Q.doi_chieu_da_so_sanh_g6(d, _ban_thao("x"))
    assert r["status"] == "REVIEW" and "chưa đo được" in r["evidence"], r


def test_khong_hieu_chinh_chi_xet_nhan(tmp_path):
    d = _chi_muc(tmp_path, {"phuong_phap_sap": "khong", "trang_thai": "KHONG_HIEU_CHINH", "tham_do": ["phu_ldl"]})
    assert G7Q.doi_chieu_da_so_sanh_g6(d, _ban_thao("**`phu_ldl`** — LDL  "))["status"] == "BLOCK"
    r = G7Q.doi_chieu_da_so_sanh_g6(d, _ban_thao(f"**`phu_ldl`** — LDL — _{G7Q.NHAN_THAM_DO_G6}_  "))
    assert r["status"] == "PASS", r


def test_so_p_ban_thao_cung_duong_bo_sinh():
    for v in (0.012345678, 0.04, 1.0, 3.2e-05, 0.5):
        assert G7Q.so_p_ban_thao(v) == G7.hien_so_g6(G7._p_g6(v))
    for v in (None, True, -0.1, 1.5, float("nan"), "0.1"):
        assert G7Q.so_p_ban_thao(v) is None


# ─────────────────── đầu cuối: chạy SAP thật → bộ sinh G7 → cổng G7-AUTO-03 ───────────────────


def _khoa_cho_g7(d: Path) -> Path:
    """Manifest của đề tài thử chay_sap_g6 có `lock_date` mà thiếu `locked_at` — hợp đồng khoá G7 đọc `locked_at`
    (G7Q._thoi_diem). Bổ sung cho manifest HỢP LỆ với G7; không nới chốt nào."""
    p = d / "DATA_LOCK_manifest.json"
    man = json.loads(p.read_text(encoding="utf-8"))
    man.setdefault("locked_at", "2026-11-14T00:00:00+00:00")
    p.write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8", newline="\n")
    return d


def _phan_ket_qua(d: Path) -> tuple[list[str], list[str]]:
    s4 = G7.dung_ket_cuc_phu_g6(d) or []
    dss = G7.khoi_da_so_sanh_g7(d) or []
    return s4, dss


def test_dau_cuoi_holm_bo_sinh_va_cong_khop(tmp_path, monkeypatch):
    d = _khoa_cho_g7(_de_tai_8(tmp_path, monkeypatch, "Holm cho 2 so sánh", ho=True))
    k = _cm(d)["da_so_sanh"]
    assert k["trang_thai"] == "DA_HIEU_CHINH" and k["tham_do"] == ["phu_mode2"]
    s4, dss = _phan_ket_qua(d)
    (tieu_de,) = [x for x in s4 if x.startswith("**`phu_mode2`**")]
    assert G7Q.NHAN_THAM_DO_G6 in tieu_de, tieu_de
    assert any(G7Q.TIEU_DE_DA_SO_SANH_G6 in x and "Holm" in x for x in dss), dss
    for x in k["ho"]:
        (dong,) = [r for r in dss if f"`{x['id']}`" in r]
        assert G7Q.so_p_ban_thao(x["p_hieu_chinh"]) in dong and G7Q.so_p_ban_thao(x["p_tho"]) in dong
    t = _ban_thao(*s4, *dss)
    r = G7Q.doi_chieu_da_so_sanh_g6(d, t)
    assert r["status"] == "PASS", r
    # người sửa tay bỏ nhãn ⇒ cổng chặn
    r2 = G7Q.doi_chieu_da_so_sanh_g6(d, t.replace(f" — _{G7Q.NHAN_THAM_DO_G6}_", ""))
    assert r2["status"] == "BLOCK", r2


def test_dau_cuoi_khong_hieu_chinh_khong_in_bang_van_dan_nhan(tmp_path, monkeypatch):
    d = _khoa_cho_g7(_de_tai_8(tmp_path, monkeypatch, "Không hiệu chỉnh (1 kết cục chính)", ho=False))
    s4, dss = _phan_ket_qua(d)
    assert dss == []
    assert any(x.startswith("**`phu_mode2`**") and G7Q.NHAN_THAM_DO_G6 in x for x in s4), s4
    assert G7Q.doi_chieu_da_so_sanh_g6(d, _ban_thao(*s4))["status"] == "PASS"


def test_dau_cuoi_chi_muc_lech_ban_khoa_khong_chep_bang(tmp_path, monkeypatch):
    d = _de_tai_8(tmp_path, monkeypatch, "Holm cho 2 so sánh", ho=True)
    p = d / CS.TEP_KQ_JSON
    cm = _cm(d)
    cm.setdefault("du_lieu_khoa", {})["sha256"] = "0" * 64
    p.write_text(json.dumps(cm, ensure_ascii=False), encoding="utf-8", newline="\n")
    (dong,) = G7.khoi_da_so_sanh_g7(d)
    assert dong.startswith("[CẦN KẾT QUẢ THẬT") and "bản khoá" in dong


def test_dau_cuoi_gop_vao_g7_auto_03(tmp_path, monkeypatch):
    """Lỗi đa so sánh đi qua `doi_chieu_ket_qua_g6` (nguồn của G7-AUTO-03) — không phải một chốt đứng riêng."""
    d = _khoa_cho_g7(_de_tai_8(tmp_path, monkeypatch, "Holm cho 2 so sánh", ho=True))
    s4, _dss = _phan_ket_qua(d)
    t = "\n".join(["## TÓM TẮT", "x", "## I. GIỚI THIỆU", _ban_thao(*s4)])   # thiếu bảng p hiệu chỉnh
    r = G7Q.doi_chieu_ket_qua_g6("SAP", d, t)
    assert r["status"] == "BLOCK" and "đa so sánh" in r["evidence"], r


# ─────────────────────────── nối dây ───────────────────────────


def _goi_trong(tep: Path, ham: str) -> set[str]:
    cay = ast.parse(tep.read_text(encoding="utf-8"))
    (fn,) = [n for n in ast.walk(cay) if isinstance(n, ast.FunctionDef) and n.name == ham]
    return {n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", "")
            for n in ast.walk(fn) if isinstance(n, ast.Call)}


def test_noi_day_bo_sinh_va_cong():
    assert "doi_chieu_da_so_sanh_g6" in _goi_trong(TOOLS / "g7_quality_gate.py", "doi_chieu_ket_qua_g6")
    assert "khoi_da_so_sanh_g7" in _goi_trong(TOOLS / "run_g7_auto.py", "main")


def test_noi_day_bang_vao_muc_ket_qua():
    """Bảng p hiệu chỉnh phải được CHÈN vào §III (đọc khoá `da_so_sanh` khi dựng dòng Kết quả), không chỉ được tính."""
    cay = ast.parse((TOOLS / "run_g7_auto.py").read_text(encoding="utf-8"))
    (fn,) = [n for n in ast.walk(cay) if isinstance(n, ast.FunctionDef) and n.name == "generate_manuscript"]
    doc = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "get"
           and isinstance(getattr(n.func, "value", None), ast.Name) and n.func.value.id == "kq6"
           and n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == "da_so_sanh"]
    assert doc, "generate_manuscript() không chèn kq6['da_so_sanh'] vào dòng Kết quả"
