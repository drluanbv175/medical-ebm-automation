# -*- coding: utf-8 -*-
"""Chốt phòng tái diễn của CAPA-20261202-01 (đề tài C1a): công cụ ghi tài liệu cổng KHÔNG được ghi đè cổng đang KHOÁ.

Sự cố thật đo 02/12/2026: sổ khoá ghi G1 của C1a KHOÁ lúc 00:07Z; lúc 04:20Z `run_g1_auto.py --khong-tra-pubmed` sinh
lại G1_A1b/A2/A2b mà không mở CAPA ⇒ «KHOÁ BỊ PHÁ», chặn trình ký mọi cổng của đề tài. Nguyên nhân gốc: lớp GHI
(run_g0…g9_auto, run_g10_assemble) không đọc sổ khoá — khoá chỉ có phát hiện sau, thiếu chặn trước.
Hợp đồng khoá ở đây:
  (a) `so_khoa.chan_ghi_cong_khoa`: chưa có sổ / cổng chưa vào sổ / cổng đang mở bởi CAPA ⇒ được ghi; cổng đang KHOÁ
      ⇒ chặn kèm hướng dẫn CAPA; sổ hỏng hoặc sai cấu trúc ⇒ chặn (fail-closed);
  (b) `dung_neu_cong_khoa` in lý do ra stderr và thoát mã 2 (= gate_contract.EXIT_BLOCKED);
  (c) MỌI công cụ ghi tài liệu cổng gọi chốt NGAY trong thân main(), đúng mã cổng của mình, TRƯỚC mọi thao tác ghi;
  (d) chạy thật (tiến trình con, --repo-root tạm) G0/G1/G2 trên cổng đang khoá ⇒ mã 2, tệp cổng không đổi.
"""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import gate_contract as GC  # noqa: E402
import so_khoa as SK  # noqa: E402

ST = "de-tai-thu-khoa"
CONG_CU = {f"run_g{i}_auto.py": f"G{i}" for i in range(10)}
CONG_CU["run_g10_assemble.py"] = "G10"
GHI_ATTR = {"mkdir", "write_text", "write_bytes", "dump", "ghi_json"}
GHI_TEN = {"open", "assemble", "dung_lai_a1", "dung_lai_ho_tro"}


def _de_tai(goc: Path, cong: dict) -> Path:
    out = goc / "exports" / ST
    (out / "qms").mkdir(parents=True)
    (out / "qms" / "SO_KHOA.json").write_text(json.dumps({"schema": SK.SCHEMA, "study": ST, "cong": cong}),
                                              encoding="utf-8", newline="\n")
    return out


def _khoa(capa=None):
    return {"bam": "abc", "tep": [], "khoa_luc": "2026-12-02T00:07:16Z", "mo_boi_capa": capa}


# ───────────────────────────────────────────────────────────────────────── (a) quyết định chặn/cho
def test_chua_co_so_thi_duoc_ghi(tmp_path):
    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)
    assert SK.chan_ghi_cong_khoa(out, "G1") is None


def test_cong_chua_vao_so_thi_duoc_ghi(tmp_path):
    out = _de_tai(tmp_path, {"G0": _khoa()})
    assert SK.chan_ghi_cong_khoa(out, "G1") is None


def test_cong_dang_khoa_thi_chan_kem_huong_dan_capa(tmp_path):
    out = _de_tai(tmp_path, {"G1": _khoa()})
    ly_do = SK.chan_ghi_cong_khoa(out, "G1")
    assert ly_do and "G1 đang KHOÁ" in ly_do
    assert "capa.py mo" in ly_do and "so_khoa.py mo" in ly_do and "--cong G1" in ly_do


def test_cong_mo_boi_capa_thi_duoc_ghi(tmp_path):
    out = _de_tai(tmp_path, {"G1": _khoa("CAPA-20261202-01")})
    assert SK.chan_ghi_cong_khoa(out, "G1") is None


@pytest.mark.parametrize("noi_dung", ["{không phải json", "[]", json.dumps({"cong": []}),
                                      json.dumps({"cong": {"G1": "KHOA"}})])
def test_so_hong_hoac_sai_cau_truc_thi_chan(tmp_path, noi_dung):
    out = _de_tai(tmp_path, {})
    (out / "qms" / "SO_KHOA.json").write_text(noi_dung, encoding="utf-8", newline="\n")
    ly_do = SK.chan_ghi_cong_khoa(out, "G1")
    assert ly_do and "fail-closed" in ly_do


# ───────────────────────────────────────────────────────────────────────── (b) dừng + mã thoát
def test_dung_neu_cong_khoa_thoat_ma_2_va_in_stderr(tmp_path, capsys):
    out = _de_tai(tmp_path, {"G3": _khoa()})
    with pytest.raises(SystemExit) as e:
        SK.dung_neu_cong_khoa(out, "G3")
    assert e.value.code == SK.MA_THOAT_CONG_KHOA == GC.EXIT_BLOCKED == 2
    assert "G3 đang KHOÁ" in capsys.readouterr().err


def test_dung_neu_cong_khoa_im_lang_khi_duoc_ghi(tmp_path, capsys):
    out = _de_tai(tmp_path, {"G3": _khoa("CAPA-20261202-01")})
    SK.dung_neu_cong_khoa(out, "G3")
    assert capsys.readouterr().err == ""


# ───────────────────────────────────────────────────────────────────────── (c) mọi công cụ ghi đều gọi chốt
def _main(cay: ast.Module) -> ast.FunctionDef:
    ds = [n for n in cay.body if isinstance(n, ast.FunctionDef) and n.name == "main"]
    assert ds, "không thấy main() cấp module"
    return ds[-1]


def _la_chot(n: ast.AST) -> bool:
    return (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
            and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == "dung_neu_cong_khoa")


def _dong_ghi(main: ast.FunctionDef):
    for n in ast.walk(main):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if (isinstance(f, ast.Attribute) and f.attr in GHI_ATTR) or (isinstance(f, ast.Name) and f.id in GHI_TEN):
            yield n.lineno


@pytest.mark.parametrize("ten,gate", sorted(CONG_CU.items()))
def test_moi_cong_cu_ghi_goi_chot_truoc_khi_ghi(ten, gate):
    main = _main(ast.parse((TOOLS / ten).read_text(encoding="utf-8")))
    chot = [n for n in main.body if _la_chot(n)]  # thân main() trực tiếp — không nằm trong nhánh có thể bị bỏ qua
    assert len(chot) == 1, f"{ten}: main() phải gọi so_khoa.dung_neu_cong_khoa đúng một lần ở thân hàm"
    goi = chot[0].value
    assert isinstance(goi.args[1], ast.Constant) and goi.args[1].value == gate, f"{ten}: chốt phải dùng mã {gate}"
    nhap = [n for n in main.body if isinstance(n, ast.Import) and any(a.name == "so_khoa" for a in n.names)]
    assert nhap and nhap[0].lineno < goi.lineno, f"{ten}: thiếu `import so_khoa` trước chốt"
    truoc = [d for d in _dong_ghi(main) if d < goi.lineno]
    assert not truoc, f"{ten}: có thao tác ghi ở dòng {truoc} TRƯỚC chốt sổ khoá (dòng {goi.lineno})"


# ───────────────────────────────────────────────────────────────────────── (d) chạy thật trên cổng đang khoá
@pytest.mark.parametrize("ten,gate,them", [
    ("run_g0_auto.py", "G0", ["--dung-lai-a1"]),
    ("run_g1_auto.py", "G1", ["--dung-lai-ho-tro"]),
    ("run_g1_auto.py", "G1", ["--khong-tra-pubmed"]),
    ("run_g2_auto.py", "G2", []),
])
def test_chay_that_tren_cong_dang_khoa_bi_chan_va_khong_ghi(tmp_path, ten, gate, them):
    out = _de_tai(tmp_path, {gate: _khoa()})
    tep = out / f"{gate}_A_THU_{ST}.md"
    tep.write_text("nội dung đã khoá\n", encoding="utf-8", newline="\n")
    truoc = sorted(p.name for p in out.iterdir())
    kq = subprocess.run([sys.executable, "-B", str(TOOLS / ten), "--study", ST, "--repo-root", str(tmp_path), *them],
                        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert kq.returncode == 2, kq.stdout[-800:] + kq.stderr[-800:]
    assert f"{gate} đang KHOÁ" in kq.stderr
    assert tep.read_text(encoding="utf-8") == "nội dung đã khoá\n"
    assert sorted(p.name for p in out.iterdir()) == truoc  # không sinh tệp mới nào


def test_chay_that_khi_cong_mo_boi_capa_qua_duoc_chot(tmp_path):
    out = _de_tai(tmp_path, {"G1": _khoa("CAPA-20261202-01")})
    assert out.is_dir()
    kq = subprocess.run([sys.executable, "-B", str(TOOLS / "run_g1_auto.py"), "--study", ST, "--repo-root",
                         str(tmp_path), "--dung-lai-ho-tro"],
                        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert "đang KHOÁ" not in kq.stderr  # có thể lỗi vì thiếu dữ liệu đề tài thử — nhưng không phải do chốt
