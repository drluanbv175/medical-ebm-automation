#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KIỂM NHANH TRƯỚC KHI ĐẨY — bắt lỗi CƠ HỌC trong 1–3 phút thay vì chờ CI 40–90 phút (16/12/2026).

VÌ SAO CÓ
=========
Bác sĩ 16/12/2026: «Giải quyết từng vấn đề theo từng phiên riêng một cách hoàn chỉnh cho tôi để không bị quên làm quá
trình hoàn thiện bị nhầm lẫn». Vấn đề của phiên này: CI repo y khoa tốn 40–90 phút mỗi PR và hay đỏ vì lỗi CƠ HỌC bắt
được cục bộ trong vài giây. Đo 16/12 trên 60 lượt CI đỏ gần nhất của `drluanbv175/medical-ebm-automation`: `write_text`
thiếu `newline="\\n"` (8 lượt), sổ đột biến lệch chuỗi `cu` («SỔ LỆCH», 5), ruff (4), manifest agent chưa sinh lại (3),
thiếu mục kiểm soát thay đổi sau khoá hệ thống (1), sổ phân công công cụ / sổ chuẩn chưa ghi (≥ 15 lượt «NỀN ĐỎ» ở
job đột biến). Pre-commit y khoa ĐÃ có chốt ruff + newline nhưng `core.hooksPath` của repo y khoa trên máy Mac đang là
`/dev/null` (pre-commit tìm hook gốc ở thư mục CHA nên chặn mọi commit từ worktree `~/.ebm-worktrees/*`), nên lỗi lọt.

LÀM GÌ
======
  1. Dựng worktree TẠM, tách rời, của ĐÚNG commit sắp đẩy (không đụng cây làm việc, không lẫn tệp chưa commit) dưới
     `~/.ebm-worktrees/kiem-nhanh-tam-*` (ngoài OneDrive) rồi xoá sau khi kiểm; `--tai-cho` kiểm cây làm việc hiện tại.
  2. Tệp đổi = `git diff` từ điểm rẽ nhánh với `origin/<nhánh chính>` tới commit đó.
  3. Chạy các bước của HỒ SƠ repo (tự nhận: repo y khoa có `runtime/agent_registry.py`; repo gốc có
     `tools/kiem_tuong_thich_da_nen.py` + `.claude/agents`). Mỗi bước dùng CHÍNH công cụ/test của commit được kiểm —
     không chép lại luật của chốt (một nguồn sự thật: chốt CI).
     • y_khoa: bien_dich (tệp .py đổi) · ruff (tệp .py đổi; cả repo khi đổi cấu hình ruff) · newline
       (`tools/kiem_newline_vung_ky.py`) · so_dot_bien (mọi sổ `config/dot_bien_dinh_ky.json` +
       `config/dot_bien/*.json`: khoá đủ, mã duy nhất, mỗi `cu` khớp ĐÚNG MỘT chỗ) · manifest
       (`scripts/regenerate_agent_manifest.py --check`) · quan_tri_agent (hai bước đầu của
       `scripts/run_offline_ci.sh`) · kiem_soat_thay_doi (`khoa_he_thong.kiem_thay_doi`, cùng tập trạng thái
       chấp nhận với `tests/test_khoa_he_thong_rang_buoc_20261210.py`) · nap_test (`pytest --collect-only` cả bộ như
       CI, giấu R và SPSS: một tệp không nạp được làm dừng cả mảnh bộ thử) · thu_doi (chạy mọi tệp phép thử mà phần
       sắp đẩy đã thêm hoặc sửa, và mọi tệp phép thử đọc một tệp chỉ dẫn vừa đổi) · he_that (các test «hệ THẬT» từng
       làm CI đỏ: sổ phân công công cụ, tiêu chuẩn agent, nguyên tắc cổng, sổ chuẩn, manifest, sổ đột biến) ·
       chep_ho_so (`tools/kiem_chep_ho_so.py --tat-ca`: không tệp nào chép một đoạn dài của hồ sơ đề tài thật; CI
       không có kho hồ sơ riêng nên chỉ đo được ở máy này).
     • goc: bien_dich · da_nen (`tools/kiem_tuong_thich_da_nen.py`, đỏ khi mã ≥ 2 như CI) · dinh_tuyen_agent
       (`tools/verify_agent_routing.py --strict`) · suc_khoe_agent (`tools/kiem_suc_khoe_agent.py`) · quet_cay (các
       phép thử quét CẢ CÂY mã: đỏ vì một tệp mới bất kỳ, nên chạy «phép thử liên quan» không gặp) · thu_doi ·
       chep_ho_so (công cụ lấy ở repo y khoa) · ban_sao (nhắc 🟡 khi bản công cụ này ở hai repo lệch nhau — KHÔNG chặn).
  4. Fail-closed: công cụ con chết/hết giờ ⇒ ĐỎ; công cụ con in dấu lỗi (🔴, «✗ », «SỔ LỆCH», Traceback) mà mã thoát 0
     ⇒ ĐỎ (bắt lớp lỗi «kiểm sổ in lỗi mà mã thoát 0»). Công cụ/test vắng ở commit được kiểm, thiếu ruff/pytest, không
     xác định được nền ⇒ ⚪ CHƯA ĐO ĐƯỢC — không bao giờ in thành xanh.
  5. Chỉ đổi tệp dữ liệu (y_khoa: `exports/`, `reports/`; goc: `audit/`, `alerts/`, `cloud-mirror/`, `data/`,
     `vn-guidelines/`) ⇒ mọi bước ⏭ bỏ qua (lượt đẩy tự động của lịch nền không phải chờ), trừ chep_ho_so (~10 giây):
     gói quyết định và nhật ký ở `audit/` là nơi câu của hồ sơ hay lọt vào kho công khai nhất.

Nối vào `.githooks/pre-push` của hai repo (`--pre-push` đọc stdin của git: `<ref> <sha> <ref đích> <sha đích>`).
KHÔNG thay CI; CI vẫn là cổng cuối.

Mã thoát: 0 mọi bước xanh/bỏ qua (🟡 nhắc không tính) · 1 có bước ĐỎ hoặc công cụ này hỏng · 2 không đỏ nhưng có bước
⚪ chưa đo được. Đỏ (1) thắng ⚪ (2).

Dùng:  python tools/kiem_nhanh_truoc_day.py [--sha REV] [--nen REV] [--repo DIR] [--ho-so y_khoa|goc]
                                             [--chi BUOC,...] [--tai-cho] [--json] [--pre-push]
Tệp này GIỐNG TỪNG BYTE ở hai repo (`tools/kiem_nhanh_truoc_day.py`); sửa một bản thì chép sang bản kia.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

GOC_CONG_CU = Path(__file__).resolve().parents[1]
TEN_TEP = "tools/kiem_nhanh_truoc_day.py"
NHANH_CHINH = {"y_khoa": "feat/r1-1-2-design-gap-remediation", "goc": "master"}
TIEN_TO_TAM = "kiem-nhanh-tam-"
TUOI_TAM_CU_GIAY = 6 * 3600     # worktree tạm sót lại (tiến trình chết giữa chừng) cũ hơn mức này thì dọn
TRAN_GIAY_BUOC = 600            # trần mỗi công cụ con — treo là ĐỎ, không chờ vô hạn
TRAN_GIAY_THU_DOI = 900         # trần cả bước thu_doi; tệp chưa kịp chạy là ⚪ kèm tên, không phải xanh

XANH, DO, CHUA_DO, BO_QUA, CANH_BAO = "xanh", "do", "chua_do", "bo_qua", "canh_bao"
KY_HIEU = {XANH: "🟢", DO: "🔴", CHUA_DO: "⚪", BO_QUA: "⏭", CANH_BAO: "🟡"}

# Dấu lỗi in ra stdout/stderr của công cụ con. Thấy dấu này mà mã thoát 0 ⇒ ĐỎ (công cụ báo lỗi nhưng «quên» mã thoát).
DAU_LOI = re.compile(r"^\s*(?:🔴|✗ |SỔ LỆCH|Traceback \(most recent call last\))", re.MULTILINE)

# Biến môi trường git rò từ hook (worktree liên kết đặt GIT_DIR/GIT_INDEX_FILE trỏ về cây ĐANG đẩy) — phải gỡ, nếu không
# mọi lệnh git trong worktree tạm sẽ đọc nhầm chỉ mục của cây khác (bài học pre-commit y khoa 12/09/2026).
BIEN_GIT_RO = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_OBJECT_DIRECTORY",
               "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_QUARANTINE_PATH")

CHI_DU_LIEU = {
    "y_khoa": ("exports/", "reports/"),
    "goc": ("audit/", "alerts/", "cloud-mirror/", "data/", "vn-guidelines/"),
}
THU_MUC_THU = {"y_khoa": "tests/", "goc": "tools/"}
# Tệp chỉ dẫn: văn bản cho agent. Nhiều phép thử gác câu chữ ở đây mà không tệp .py nào đổi theo.
THU_MUC_CHI_DAN = (".claude/agents/", ".claude/rules/")
CAU_HINH_RUFF = ("ruff.toml", ".ruff.toml", "pyproject.toml")

# Test «hệ THẬT» của repo y khoa từng làm CI/đột biến đỏ (đo 16/12/2026 trên 60 lượt đỏ) — mỗi node kiểm SỔ THẬT của
# repo, chạy nhanh (cả bộ ≈ 25 s trên Mac). Node vắng ở commit được kiểm ⇒ ⚪ cho node đó (không làm cả bước đỏ).
# Thêm một lỗi cơ học mới = thêm một node ở đây (kèm lượt CI đỏ làm căn cứ).
NUT_HE_THAT_Y_KHOA = (
    # NỀN ĐỎ test_phan_cong_cong_cu ở 11 lượt (vd 49312423843, 48101743899): công cụ mới chưa vào
    # config/phan_cong_cong_cu.json
    "tests/test_phan_cong_cong_cu_20261122.py::test_he_that_c1_c6_dat_va_so_do_bang_0",
    # 49546012628: agent mới chưa đạt tiêu chuẩn hoàn thiện
    "tests/test_tieu_chuan_hoan_thien_20261010.py::test_moi_agent_va_dieu_phoi_dat_tieu_chuan",
    # 49568076257/49568076423: tiêu chí mới chưa thuộc nguyên tắc cổng
    "tests/test_nguyen_tac_cong_20261130.py::test_phu_du_moi_tieu_chi_va_du_11_cong",
    "tests/test_nguyen_tac_cong_20261130.py::test_cli_kiem_phu_xanh",
    "tests/test_bien_the_thiet_ke_20261201.py::test_tieu_chi_moi_co_chu_va_thuoc_nguyen_tac",
    # 48684719612/48692022482/48028069090: sổ chuẩn/lớp quy chuẩn chưa khép kín
    "tests/test_lop_quy_chuan_q8_20261210.py::test_so_that_khep_kin",
    "tests/test_chuoi_chuan_cong_20261206.py::test_that_lop_quy_chuan_song_khong_co_phat_hien_cong",
    "tests/test_lop_quy_chuan_20261203.py::test_so_that_khop_ma_song",
    "tests/test_lop_quy_chuan_20261203.py::test_so_that_ra_soat_chi_con_viec_khong_loi",
    "tests/test_lop_quy_chuan_q7_20261206.py::test_q7_that_dat_va_moi_manh_deu_co_chu",
    # 49528345831: manifest agent chưa sinh lại
    "tests/test_agent_manifest_khong_diem_nong_20261209.py::test_manifest_that_trung_tung_byte_ban_chuan_tac",
    # 49303924665: thiếu mục kiểm soát thay đổi sau khoá hệ thống
    "tests/test_khoa_he_thong_rang_buoc_20261210.py::test_khong_co_thay_doi_ngoai_kiem_soat_sau_khoa_he_thong",
    # 48300583586: sổ đột biến / cấu hình kiểm chứng / chia mảnh lệch nhau
    "tests/test_kiem_dot_bien_dinh_ky_20261123.py::test_so_that_cua_repo_hop_le",
    "tests/test_kiem_chung_he_thong_20261203.py::test_cau_hinh_that_phu_moi_yeu_cau_va_khop_so_dot_bien",
    "tests/test_chia_manh_dot_bien_20261207.py::test_chia_so_that_theo_so_manh_workflow_phu_kin_va_can_doi",
    # 26/12/2026: sổ đột biến lớn dần nên dự báo mảnh nặng nhất vượt trần 60 % mà chín mục kiểm nhanh vẫn xanh
    "tests/test_can_manh_thoi_gian_20261210.py::test_bang_that_phu_so_va_bon_manh_can_theo_gio",
    "tests/test_can_manh_thoi_gian_20261210.py::test_manh_nang_nhat_du_bao_duoi_tran_job",
    # 49109153214: hằng mô hình AI mới chưa kiểm kê trong config/anh_xa_nist_ai.json (đo lại 16/12 tại 0a2a1946)
    "tests/test_anh_xa_nist_ai_20261213.py::test_so_that_cua_repo",
    # cùng họ «sổ thật của repo» — quên ghi sổ khi thêm mã (đo 16/12: mỗi node ≤ 2,4 s)
    "tests/test_manh_so_dot_bien_20261208.py::test_so_that_cua_repo_doc_duoc_va_khong_trung_ma",
    "tests/test_yeu_cau_hoan_thien_20261207.py::test_so_that_hop_le_va_chay_duoc",
    "tests/test_giam_sat_agent_20261203.py::test_gs07_gate_contract_that_doc_dung_bang_vai_va_khoa_cong_cua_repo",
    "tests/test_trinh_bay_nghien_cuu_20261206.py::test_phu_ma_repo_that_khong_diem_nao_di_vong",
    "tests/test_khoa_he_thong_nam_truc_20261211.py::test_co_rui_ro_repo_that_xanh",
    # 51060652983: mô-đun dùng chung nhập thư viện ngoài THU_VIEN_CHUOI_CONG (lxml, 22/12)
    "tests/test_moi_truong_venv_20261118.py::test_danh_sach_thu_vien_phu_du_cay_import_cua_moi_diem_vao",
    "tests/test_doi_chieu_nguon_g0_20261216.py::test_chot_noi_dung_g0_khong_keo_thu_vien_api_vao_chuoi_cong",
)

# Phép thử của repo gốc quét CẢ CÂY mã. Một tệp mới ở đâu cũng làm chúng đỏ, mà tên chúng không dính gì tới tệp đó, nên
# người sửa chạy «phép thử liên quan» sẽ không gặp. 25/12/2026: PR gốc 952 đỏ cả ba lane vì đúng một phép thử loại này
# (công cụ mới ghi cứng `~/.claude`). Cả danh sách chạy khoảng 10 giây.
NUT_QUET_CAY_GOC = (
    "tools/test_thu_muc_claude_20261222.py::test_khong_con_cho_nao_ghi_cung_thu_muc_cau_hinh",
    "tools/test_email_lien_he_20260927.py::test_khong_email_ca_nhan_viet_cung_trong_ma",
    "tools/test_an09_khong_track_trang_thai_harness_20261003.py::test_khong_tep_trang_thai_harness_nao_bi_track",
    "tools/test_kin_mang_mo_rong_20261212.py::test_khong_tep_nao_o_tools_nhap_socket_c_truc_tiep",
    "tools/test_kin_mang_chot_ket_noi_20261212.py::test_moi_tep_trong_so_chot_va_ho_ket_noi_deu_kin_mang",
    "tools/test_endnote_ket_noi_20261019.py::test_khong_chuoi_lenh_nao_chua_delete_record",
    "tools/test_endnote_doc_khong_khoa_20261222.py::test_khong_cong_cu_nao_khac_mo_thang_thu_vien",
    "tools/test_cong_toan_van_tuong_phi_20261015.py::test_moi_noi_goi_truyen_nguyen_van_html",
    "tools/test_lenh_kiem_rut_bai_co_co_20261223.py::test_moi_huong_dan_deu_mang_co",
    "tools/test_obsidian_bases_20261202.py::"
    "test_khong_cong_cu_hay_chot_nao_con_noi_duong_dan_vault_bang_ten_thu_muc_cu",
)

# Môi trường hermetic giống `scripts/run_offline_ci.sh` (không khoá API, chặn mạng, nguồn giả).
MOI_TRUONG_OFFLINE = {"MRAQ_OFFLINE_CI": "1", "USE_MOCK_SOURCES": "true", "ANTHROPIC_API_KEY": "", "OPENAI_API_KEY": ""}
# Máy CI không có R và SPSS. Trỏ hai biến này vào chỗ không có để máy đã cài cũng nạp phép thử trong điều kiện đó.
GIAU_R_SPSS = {"EBM_RSCRIPT": "/khong-co/Rscript", "EBM_SPSS_PYTHON": "/khong-co/python"}


@dataclass
class KetQua:
    trang_thai: str
    chi_tiet: List[str] = field(default_factory=list)
    goi_y: str = ""
    giay: float = 0.0


@dataclass
class BoiCanh:
    goc: Path                                  # cây chứa ĐÚNG nội dung được kiểm (worktree tạm hoặc cây làm việc)
    ho_so: str
    sha: str
    nen: Optional[str]                         # điểm rẽ nhánh; None = không xác định ⇒ bước cần tệp đổi là ⚪
    doi: Optional[List[Tuple[str, str]]]       # (mã trạng thái git A/M/D/R…, đường dẫn) — None khi không có nền
    python: str = sys.executable
    repo_that: Optional[Path] = None


# ───────────────────────────── tiện ích ─────────────────────────────

def moi_truong_sach(them: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Môi trường cho tiến trình con: gỡ biến git rò từ hook, ép UTF-8, thêm biến riêng của bước."""
    env = {k: v for k, v in os.environ.items() if k not in BIEN_GIT_RO}
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if them:
        env.update(them)
    return env


def chay_lenh(lenh: Sequence[str], cwd: Path, them_env: Optional[Dict[str, str]] = None,
              tran: int = TRAN_GIAY_BUOC) -> Tuple[Optional[int], str]:
    """Chạy lệnh, trả (mã thoát, stdout+stderr). Hết giờ ⇒ (None, …); không chạy được ⇒ (None, lý do)."""
    try:
        r = subprocess.run(list(lenh), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=moi_truong_sach(them_env), timeout=tran)
    except subprocess.TimeoutExpired:
        return None, f"hết giờ sau {tran} s"
    except OSError as exc:
        return None, f"không chạy được: {type(exc).__name__}: {exc}"
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=moi_truong_sach())


def dong_dau_loi(out: str, toi_da: int = 12) -> List[str]:
    """Các dòng mang dấu lỗi (để in chi tiết)."""
    return [d.strip() for d in out.splitlines() if DAU_LOI.match(d)][:toi_da]


def duoi(out: str, so_dong: int = 8) -> List[str]:
    return [d.rstrip() for d in out.strip().splitlines()[-so_dong:]] if out.strip() else []


def ket_qua_lenh(ma: Optional[int], out: str, ma_xanh: Sequence[int] = (0,)) -> KetQua:
    """Diễn giải fail-closed một lệnh kiểm: chết/hết giờ ⇒ ĐỎ; mã ngoài `ma_xanh` ⇒ ĐỎ; mã xanh mà in dấu lỗi ⇒ ĐỎ."""
    if ma is None:
        return KetQua(DO, [f"công cụ không chạy trọn: {out.strip()[:300]}"])
    if ma not in ma_xanh:
        return KetQua(DO, dong_dau_loi(out) or duoi(out) or [f"mã thoát {ma}"])
    loi = dong_dau_loi(out)
    if loi:
        return KetQua(DO, [f"công cụ in dấu lỗi mà mã thoát {ma} (fail-closed):", *loi])
    return KetQua(XANH, duoi(out, 1))


def tep_py_doi(bc: BoiCanh) -> Optional[List[str]]:
    """Tệp .py thêm/sửa/đổi tên (còn tồn tại) — None khi không có nền."""
    if bc.doi is None:
        return None
    return sorted({p for tt, p in bc.doi if not tt.startswith("D") and p.endswith(".py") and (bc.goc / p).is_file()})


def chi_du_lieu(ho_so: str, doi: Optional[List[Tuple[str, str]]]) -> bool:
    """True khi MỌI tệp đổi nằm trong thư mục dữ liệu của hồ sơ (không có gì để kiểm cơ học)."""
    if not doi:
        return False
    tien_to = CHI_DU_LIEU.get(ho_so, ())
    return all(p.startswith(tien_to) for _, p in doi)


def _chay_doan_python(bc: BoiCanh, doan: str, them_env: Optional[Dict[str, str]] = None) -> Tuple[Optional[int], str]:
    """Chạy một đoạn Python trong cây được kiểm (import công cụ của CHÍNH commit đó); đoạn in JSON ở dòng cuối."""
    return chay_lenh([bc.python, "-c", doan, str(bc.goc)], cwd=bc.goc, them_env=them_env)


def _json_dong_cuoi(out: str) -> Optional[dict]:
    for d in reversed(out.strip().splitlines()):
        d = d.strip()
        if d.startswith("{"):
            try:
                return json.loads(d)
            except ValueError:
                return None
    return None


# ───────────────────────────── các bước ─────────────────────────────

def b_bien_dich(bc: BoiCanh) -> KetQua:
    """Biên dịch (trong bộ nhớ, không ghi .pyc) mọi tệp .py đổi — lỗi cú pháp là ĐỎ."""
    tep = tep_py_doi(bc)
    if tep is None:
        return KetQua(CHUA_DO, ["không xác định được nền ⇒ không biết tệp đổi"])
    if not tep:
        return KetQua(BO_QUA, ["không có tệp .py đổi"])
    loi = []
    for p in tep:
        try:
            compile((bc.goc / p).read_bytes(), p, "exec", dont_inherit=True)
        except (SyntaxError, ValueError) as exc:
            loi.append(f"{p}: {type(exc).__name__}: {exc}")
    if loi:
        return KetQua(DO, loi, "sửa lỗi cú pháp ở dòng báo")
    return KetQua(XANH, [f"biên dịch {len(tep)} tệp .py đổi"])


def tim_ruff(python: str) -> Optional[str]:
    """ruff của venv đang chạy → ~/.ebm-venv → PATH."""
    ung_vien = [Path(python).parent / "ruff", Path(python).parent / "ruff.exe",
                Path.home() / ".ebm-venv" / "bin" / "ruff", Path.home() / ".ebm-venv" / "Scripts" / "ruff.exe"]
    for p in ung_vien:
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    return shutil.which("ruff")


def b_ruff(bc: BoiCanh) -> KetQua:
    """`ruff check` các tệp .py đổi (CI chạy `ruff check .`; đổi cấu hình ruff ⇒ kiểm cả repo)."""
    tep = tep_py_doi(bc)
    if tep is None:
        return KetQua(CHUA_DO, ["không xác định được nền ⇒ không biết tệp đổi"])
    ca_repo = any(p in CAU_HINH_RUFF for _, p in bc.doi or [])
    if not tep and not ca_repo:
        return KetQua(BO_QUA, ["không có tệp .py đổi"])
    ruff = tim_ruff(bc.python)
    if not ruff:
        return KetQua(CHUA_DO, ["máy này không có ruff (~/.ebm-venv) — CI vẫn chạy «ruff check .»"])
    dich = ["."] if ca_repo else tep
    ma, out = chay_lenh([ruff, "check", "--no-cache", "--force-exclude", "--output-format", "concise", *dich],
                        cwd=bc.goc)
    if ma == 0:
        return KetQua(XANH, [f"ruff check {'cả repo' if ca_repo else f'{len(tep)} tệp đổi'}"])
    if ma == 1:
        dong = [d for d in out.splitlines() if re.search(r"\b[A-Z]{1,4}\d{3,4}\b", d)][:12]
        return KetQua(DO, dong or duoi(out), f"{ruff} check --fix <tệp> (xem lại thay đổi), hoặc sửa tay")
    return ket_qua_lenh(ma, out)


def b_newline(bc: BoiCanh) -> KetQua:
    """Chốt CI «Bất biến newline vùng chuỗi-ký» (`tools/kiem_newline_vung_ky.py`, mã 2 = vi phạm)."""
    cong_cu = bc.goc / "tools" / "kiem_newline_vung_ky.py"
    if not cong_cu.is_file():
        return KetQua(CHUA_DO, ["commit này không có tools/kiem_newline_vung_ky.py"])
    ma, out = chay_lenh([bc.python, str(cong_cu)], cwd=bc.goc)
    kq = ket_qua_lenh(ma, out)
    if kq.trang_thai == DO:
        kq.goi_y = "thêm newline=\"\\n\" cho write_text/open ở dòng báo (hoặc miễn trừ `# da-nen: bo-qua` KÈM LÝ DO)"
    else:
        kq.chi_tiet = [d.strip() for d in out.splitlines() if d.startswith("KẾT")][:1]
    return kq


DOAN_SO_DOT_BIEN = r"""
import json, sys
from pathlib import Path
g = Path(sys.argv[1]); sys.path.insert(0, str(g / "tools"))
import kiem_dot_bien_dinh_ky as K
try:
    ds = K.doc_so(g)
except (OSError, ValueError) as e:
    print(json.dumps({"hong": type(e).__name__ + ": " + str(e)}, ensure_ascii=False)); raise SystemExit(0)
print(json.dumps({"n": len(ds), "loi": K.kiem_so(g, ds)}, ensure_ascii=False))
"""


def b_so_dot_bien(bc: BoiCanh) -> KetQua:
    """Mọi sổ đột biến (tệp gốc + mảnh): đọc được, khoá đủ, mã duy nhất, mỗi `cu` khớp ĐÚNG MỘT chỗ trong `tep`."""
    if not (bc.goc / "tools" / "kiem_dot_bien_dinh_ky.py").is_file():
        return KetQua(CHUA_DO, ["commit này không có tools/kiem_dot_bien_dinh_ky.py"])
    ma, out = _chay_doan_python(bc, DOAN_SO_DOT_BIEN)
    du = _json_dong_cuoi(out) if ma == 0 else None
    if du is None:
        return KetQua(DO, ["không đọc được kết quả kiểm sổ (fail-closed):", *duoi(out)])
    goi_y = ("sửa «cu» của mục đột biến trong config/dot_bien*.json cho khớp ĐÚNG MỘT chỗ trong tệp đích — sửa sổ "
             "CÙNG LÚC sửa chốt (chèn mã mới cạnh đoạn cũ có thể làm «cu» khớp 0 hoặc 2 lần)")
    if du.get("hong"):
        return KetQua(DO, [f"sổ hỏng: {du['hong']}"], goi_y)
    if du.get("loi"):
        return KetQua(DO, [f"SỔ LỆCH {x}" for x in du["loi"][:12]], goi_y)
    return KetQua(XANH, [f"{du.get('n')} đột biến, mọi «cu» khớp đúng một chỗ"])


def b_manifest(bc: BoiCanh) -> KetQua:
    """Manifest agent runtime trùng từng byte bản sinh từ `.claude/agents` (`regenerate_agent_manifest.py --check`)."""
    sc = bc.goc / "scripts" / "regenerate_agent_manifest.py"
    if not sc.is_file():
        return KetQua(CHUA_DO, ["commit này không có scripts/regenerate_agent_manifest.py"])
    ma, out = chay_lenh([bc.python, str(sc), "--check"], cwd=bc.goc)
    kq = ket_qua_lenh(ma, out)
    if kq.trang_thai == DO:
        kq.goi_y = "python scripts/regenerate_agent_manifest.py (sinh lại) rồi commit tệp manifest"
    return kq


def b_quan_tri_agent(bc: BoiCanh) -> KetQua:
    """Hai bước chặn đầu của `scripts/run_offline_ci.sh`: verify manifest+registry và governance agent/cổng."""
    lenh = [("scripts/verify_manifest_registry.py", "python scripts/verify_manifest_registry.py"),
            ("tools/agent_gate_governance.py", "python tools/agent_gate_governance.py")]
    co = [(t, g) for t, g in lenh if (bc.goc / t).is_file()]
    if not co:
        return KetQua(CHUA_DO, ["commit này không có công cụ quản trị agent"])
    for t, goi_y in co:
        ma, out = chay_lenh([bc.python, t], cwd=bc.goc, them_env=MOI_TRUONG_OFFLINE)
        kq = ket_qua_lenh(ma, out)
        if kq.trang_thai == DO:
            kq.chi_tiet.insert(0, f"{t}:")
            kq.goi_y = goi_y
            return kq
    return KetQua(XANH, [f"{len(co)} công cụ quản trị agent xanh"])


DOAN_KIEM_SOAT_THAY_DOI = r"""
import json, sys
from pathlib import Path
g = Path(sys.argv[1]); sys.path.insert(0, str(g / "tools"))
import khoa_he_thong as KH
td = KH.kiem_thay_doi(g)
print(json.dumps({"tt": td.get("trang_thai"), "ct": td.get("chi_tiet") or []}, ensure_ascii=False))
"""
TD_CHAP_NHAN = ("CHUA_KHOA", "SACH", "CO_KIEM_SOAT")   # đúng tập của test_khoa_he_thong_rang_buoc_20261210


def b_kiem_soat_thay_doi(bc: BoiCanh) -> KetQua:
    """Đổi vùng khoá sau khoá hệ thống phải có mục `thay_doi` NGAY TRONG PR (`khoa_he_thong.kiem_thay_doi`)."""
    if not (bc.goc / "tools" / "khoa_he_thong.py").is_file():
        return KetQua(CHUA_DO, ["commit này không có tools/khoa_he_thong.py"])
    ma, out = _chay_doan_python(bc, DOAN_KIEM_SOAT_THAY_DOI)
    du = _json_dong_cuoi(out) if ma == 0 else None
    if du is None:
        return KetQua(DO, ["không đọc được kết quả kiểm soát thay đổi (fail-closed):", *duoi(out)])
    tt, ct = du.get("tt"), [str(x) for x in du.get("ct") or []]
    if tt in TD_CHAP_NHAN:
        return KetQua(XANH, [f"{tt}"] + ct[:1])
    if tt == "CHUA_DO":
        return KetQua(CHUA_DO, [f"{tt}"] + ct[:3])
    return KetQua(DO, [f"{tt}"] + ct[:4],
                  "python3 tools/khoa_he_thong.py them-thay-doi --ly-do \"<vì sao>\" --tep \"<mẫu>\" "
                  "--can-cu pr:<repo#số> — ghi NGAY TRONG PR (cẩn thận số TD trùng PR song song chưa gộp)")


def b_nap_test(bc: BoiCanh) -> KetQua:
    """Nạp cả bộ phép thử như CI, giấu R và SPSS. 25/12/2026: một phép thử gọi hàm tìm R trong điều kiện `skipif` làm ba
    mảnh bộ thử trên CI dừng ở bước nạp (lượt 51737073468), còn máy đã cài R thì không thấy gì."""
    if bc.doi is None:
        return KetQua(CHUA_DO, ["không xác định được nền ⇒ không biết tệp đổi"])
    if not any(p.endswith(".py") for _, p in bc.doi):
        return KetQua(BO_QUA, ["không có tệp .py đổi"])
    ma_pt, _ = chay_lenh([bc.python, "-c", "import pytest"], cwd=bc.goc)
    if ma_pt != 0:
        return KetQua(CHUA_DO, [f"{bc.python} không có pytest"])
    ma, out = chay_lenh([bc.python, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "--no-header"],
                        cwd=bc.goc, them_env={**MOI_TRUONG_OFFLINE, **GIAU_R_SPSS})
    if ma == 0:
        return KetQua(XANH, [f"{(duoi(out, 1) or ['?'])[0].strip()} (không R, không SPSS)"])
    if ma == 5:
        return KetQua(CHUA_DO, ["pytest không thu được phép thử nào"])
    hong = [d.strip() for d in out.splitlines() if d.startswith("ERROR ")][:12]
    return KetQua(DO, hong or duoi(out),
                  "sửa tệp không nạp được; điều kiện bỏ qua phải dùng hàm không ném lỗi khi thiếu phần mềm "
                  "(`cau_noi_r.ung_vien_rscript()`, không phải `tim_r()`)")


def tep_thu_doc_chi_dan(bc: BoiCanh) -> List[str]:
    """Tệp phép thử ghi thẳng đường dẫn một tệp chỉ dẫn vừa đổi (`.claude/agents`, `.claude/rules`, `CLAUDE.md`).

    27/12/2026, lượt CI 52120864717: PR gốc 1013 đỏ cả ba máy vì đúng một phép thử gác chữ trong tệp quy trình vừa sửa.
    Chỉ nhận tên đứng ngay trước dấu nháy (một đường dẫn trong mã). Tên agent dùng làm dữ liệu mẫu có ở hàng chục tệp
    thử không đọc tệp chỉ dẫn; kéo hết vào thì mỗi lượt đẩy chờ thêm nhiều phút mà không bắt thêm lỗi."""
    ten = set()
    for _tt, p in bc.doi or []:
        if p == "CLAUDE.md" or (p.startswith(THU_MUC_CHI_DAN) and p.endswith(".md")):
            ten.add("/".join(p.split("/")[-2:]) if p.endswith("/README.md") else p.rsplit("/", 1)[-1])
    if not ten:
        return []
    mau = re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(t) for t in sorted(ten)) + r")[\"']")
    thu = THU_MUC_THU[bc.ho_so]
    return [thu + f.name for f in sorted((bc.goc / thu).glob("test_*.py"))
            if mau.search(f.read_text(encoding="utf-8", errors="replace"))]


def b_thu_doi(bc: BoiCanh) -> KetQua:
    """Chạy mọi tệp phép thử mà phần sắp đẩy đã thêm hoặc sửa, và tệp phép thử đọc tệp chỉ dẫn vừa đổi, giấu R và SPSS
    như CI, mỗi tệp một tiến trình.

    26/12/2026: PR y khoa 784 đỏ hai mảnh bộ thử sau 28 phút vì một tệp thử có thêm một ô chờ ở dữ liệu mẫu mà con số
    mong đợi chưa đổi; chín bước còn lại đều xanh vì không bước nào chạy tệp thử vừa sửa."""
    doi = tep_py_doi(bc)
    if doi is None:
        return KetQua(CHUA_DO, ["không xác định được nền ⇒ không biết tệp đổi"])
    tep = [p for p in doi if p.startswith(THU_MUC_THU[bc.ho_so]) and Path(p).name.startswith("test_")]
    doc = [p for p in tep_thu_doc_chi_dan(bc) if p not in tep]
    if not tep and not doc:
        return KetQua(BO_QUA, ["không có tệp phép thử nào đổi"])
    ma_pt, _ = chay_lenh([bc.python, "-c", "import pytest"], cwd=bc.goc)
    if ma_pt != 0:
        return KetQua(CHUA_DO, [f"{bc.python} không có pytest"])
    han = time.time() + TRAN_GIAY_THU_DOI

    def _mot(p: str) -> Tuple[str, Optional[int], str]:
        con = han - time.time()
        if con <= 0:
            return p, None, "chưa kịp chạy"
        return (p, *chay_lenh([bc.python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--no-header", "-rfE", p],
                              cwd=bc.goc, them_env={**MOI_TRUONG_OFFLINE, **GIAU_R_SPSS}, tran=con))

    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as ex:
        ket = list(ex.map(_mot, tep + doc))
    # Tệp đỏ chạy lại MỘT MÌNH rồi mới kết luận: hai lượt pytest cùng cây thấy thư mục đề tài tạm của nhau trong
    # `exports/`, nên chốt «thư mục test sót» đánh đỏ cả lượt dù mọi phép thử đạt (đo 26/12/2026: 16 phép thử đạt).
    mot_minh = []
    for i, (p, ma, _out) in enumerate(ket):
        lai = _mot(p) if ma not in (0, 5, None) else (p, None, "")
        if lai[1] is not None:
            ket[i] = lai
            mot_minh += [p] if lai[1] in (0, 5) else []
    hong = [d.strip() for _p, ma, out in ket if ma not in (0, 5, None)
            for d in ([x for x in out.splitlines() if x.startswith(("FAILED ", "ERROR "))] or duoi(out, 3))]
    cho = [f"⚪ {p}: {out.strip()[:120]}" for p, ma, out in ket if ma is None]
    if hong:
        return KetQua(DO, hong[:12] + cho, "chạy lại tệp đỏ: python -m pytest -q <tệp>")
    if cho:
        return KetQua(CHUA_DO, cho[:12])
    noi = [f"{len(tep)} tệp phép thử đã đổi đều xanh"] if tep else []
    noi += [f"{len(doc)} tệp phép thử đọc tệp chỉ dẫn vừa đổi đều xanh"] if doc else []
    return KetQua(XANH, noi
                  + [f"đỏ khi chạy cùng lúc với tệp khác, xanh khi chạy một mình: {p}" for p in mot_minh[:12]])


def nut_co_that(goc: Path, nut: str) -> bool:
    """Node pytest `tệp::tên` có tồn tại ở commit được kiểm (tệp có, có dòng `def tên(`)."""
    tep, _, ten = nut.partition("::")
    p = goc / tep
    if not p.is_file():
        return False
    return re.search(rf"^def {re.escape(ten)}\(", p.read_text(encoding="utf-8", errors="replace"), re.M) is not None


def b_he_that(bc: BoiCanh, nut: Sequence[str] = NUT_HE_THAT_Y_KHOA) -> KetQua:
    """Các test «hệ THẬT» từng làm CI đỏ vì quên ghi sổ — chạy đúng node, môi trường hermetic như CI."""
    co = [n for n in nut if nut_co_that(bc.goc, n)]
    vang = [n for n in nut if n not in co]
    if not co:
        return KetQua(CHUA_DO, ["commit này không có node test hệ thật nào trong danh sách"])
    ma_pt, _ = chay_lenh([bc.python, "-c", "import pytest"], cwd=bc.goc)
    if ma_pt != 0:
        return KetQua(CHUA_DO, [f"{bc.python} không có pytest"])
    ma, out = chay_lenh([bc.python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--no-header", "-rfE", *co],
                        cwd=bc.goc, them_env=MOI_TRUONG_OFFLINE)
    ghi_vang = [f"⚪ {len(vang)} node vắng ở commit này (không chạy)"] if vang else []
    if ma == 0:
        return KetQua(XANH, [f"{len(co)} node hệ thật xanh"] + ghi_vang)
    if ma in (4, 5):
        return KetQua(CHUA_DO, [f"pytest mã {ma} (không thu được node)"] + duoi(out, 4))
    hong = [d.strip() for d in out.splitlines() if d.startswith(("FAILED ", "ERROR "))][:12]
    return KetQua(DO, (hong or duoi(out)) + ghi_vang,
                  "chạy lại đúng node đỏ: python -m pytest -q <node> — thường do quên ghi sổ (phan_cong_cong_cu.json, "
                  "sổ chuẩn, nguyên tắc cổng, manifest) khi thêm công cụ/agent/tiêu chí")


def b_quet_cay(bc: BoiCanh) -> KetQua:
    """Phép thử quét cả cây mã của repo gốc (`NUT_QUET_CAY_GOC`), chạy trên đúng commit sắp đẩy."""
    kq = b_he_that(bc, NUT_QUET_CAY_GOC)
    if kq.trang_thai == DO:
        kq.goi_y = "sửa tệp mà phép thử nêu tên (thường là tệp vừa thêm): python -m pytest -q <node>"
    return kq


def b_da_nen(bc: BoiCanh) -> KetQua:
    """Chốt đa nền R1–R7 repo gốc — CI chỉ đỏ khi mã ≥ 2 (🔴); mã 1 là 🟡 tồn kho."""
    cc = bc.goc / "tools" / "kiem_tuong_thich_da_nen.py"
    if not cc.is_file():
        return KetQua(CHUA_DO, ["commit này không có tools/kiem_tuong_thich_da_nen.py"])
    ma, out = chay_lenh([bc.python, str(cc)], cwd=bc.goc)
    if ma is None:
        return ket_qua_lenh(ma, out)
    ket = [d.strip() for d in out.splitlines() if d.startswith("KẾT")][:1]
    if ma in (0, 1):
        return KetQua(XANH, ket)
    return KetQua(DO, dong_dau_loi(out) or duoi(out),
                  "sửa vi phạm 🔴 R1–R7 ở dòng báo (python tools/kiem_tuong_thich_da_nen.py)")


def _buoc_lenh(tep: str, *doi_so: str, goi_y: str = "") -> Callable[[BoiCanh], KetQua]:
    def ham(bc: BoiCanh) -> KetQua:
        if not (bc.goc / tep).is_file():
            return KetQua(CHUA_DO, [f"commit này không có {tep}"])
        ma, out = chay_lenh([bc.python, tep, *doi_so], cwd=bc.goc)
        kq = ket_qua_lenh(ma, out)
        if kq.trang_thai == DO:
            kq.goi_y = goi_y
        return kq
    ham.__doc__ = f"`python {tep} {' '.join(doi_so)}`".strip()
    return ham


def tim_repo_y_khoa(repo_goc: Path) -> Optional[Path]:
    """Repo y khoa lồng trong repo gốc (máy Mac/Windows) hoặc anh em (phiên Cloud); worktree ngoài cây ⇒ đi qua cây
    chính của repo gốc (`git config ebm.cayChinh`, B1 — .git ngoài cây)."""
    goc = [repo_goc]
    r = git(repo_goc, "config", "--get", "ebm.cayChinh")
    if r.returncode == 0 and r.stdout.strip():
        goc.append(Path(r.stdout.strip()))
    for g in goc:
        for p in (g / "medical-ebm-automation", g.parent / "medical-ebm-automation"):
            if (p / "runtime" / "agent_registry.py").is_file():
                return p
    return None


def b_chep_ho_so(bc: BoiCanh) -> KetQua:
    """Không tệp nào ở chỉ mục chép một đoạn dài của hồ sơ đề tài thật; máy không có kho hồ sơ riêng ⇒ ⚪."""
    yk = bc.goc if bc.ho_so == "y_khoa" else tim_repo_y_khoa(bc.repo_that or bc.goc)
    cong_cu = (yk or bc.goc) / "tools" / "kiem_chep_ho_so.py"
    if not cong_cu.is_file():
        return KetQua(CHUA_DO, ["không thấy tools/kiem_chep_ho_so.py của repo y khoa"])
    ma, out = chay_lenh([bc.python, str(cong_cu), "--tat-ca", "--repo", str(bc.goc)], cwd=bc.goc)
    if ma == 2:
        return KetQua(CHUA_DO, duoi(out, 1))
    kq = ket_qua_lenh(ma, out)
    if kq.trang_thai == DO:
        kq.chi_tiet = [d.strip() for d in out.splitlines() if d.strip()][:12] or kq.chi_tiet
        kq.goi_y = "viết lại bằng câu tự đặt giữ đúng cấu trúc, hoặc để tệp ở kho hồ sơ riêng và thôi theo dõi ở đây"
    return kq


def b_ban_sao(bc: BoiCanh) -> KetQua:
    """Nhắc 🟡 (KHÔNG chặn) khi bản công cụ này ở repo gốc khác bản trên nhánh chính origin của repo y khoa."""
    yk = tim_repo_y_khoa(bc.repo_that or bc.goc)
    if yk is None:
        return KetQua(BO_QUA, ["không có repo y khoa cạnh repo gốc"])
    r = git(yk, "show", f"origin/{NHANH_CHINH['y_khoa']}:{TEN_TEP}")
    ban_nay = bc.goc / TEN_TEP
    if r.returncode != 0 or not ban_nay.is_file():
        return KetQua(BO_QUA, ["một trong hai bản chưa có trên nhánh chính"])
    if r.stdout.encode("utf-8") == ban_nay.read_text(encoding="utf-8").encode("utf-8"):
        return KetQua(XANH, ["hai bản giống nhau"])
    return KetQua(CANH_BAO, [f"{TEN_TEP} ở repo gốc khác bản origin/{NHANH_CHINH['y_khoa']} của repo y khoa"],
                  "chép bản mới sang repo kia (PR cặp) — hai bản phải giống từng byte")


Buoc = Tuple[str, Callable[[BoiCanh], KetQua]]

HO_SO: Dict[str, List[Buoc]] = {
    "y_khoa": [
        ("bien_dich", b_bien_dich),
        ("ruff", b_ruff),
        ("newline", b_newline),
        ("so_dot_bien", b_so_dot_bien),
        ("manifest", b_manifest),
        ("quan_tri_agent", b_quan_tri_agent),
        ("kiem_soat_thay_doi", b_kiem_soat_thay_doi),
        ("nap_test", b_nap_test),
        ("thu_doi", b_thu_doi),
        ("he_that", b_he_that),
        ("chep_ho_so", b_chep_ho_so),
    ],
    "goc": [
        ("bien_dich", b_bien_dich),
        ("da_nen", b_da_nen),
        ("dinh_tuyen_agent", _buoc_lenh("tools/verify_agent_routing.py", "--strict",
                                        goi_y="sửa tham chiếu treo / tiêu đề số agent "
                                              "(python tools/verify_agent_routing.py)")),
        ("suc_khoe_agent", _buoc_lenh("tools/kiem_suc_khoe_agent.py",
                                      goi_y="python tools/enforce_agent_guardrails.py → "
                                            "python tools/kiem_suc_khoe_agent.py")),
        ("quet_cay", b_quet_cay),
        ("thu_doi", b_thu_doi),
        ("chep_ho_so", b_chep_ho_so),
        ("ban_sao", b_ban_sao),
    ],
}


# ───────────────────────────── điều phối ─────────────────────────────

def nhan_ho_so(goc: Path) -> Optional[str]:
    if (goc / "runtime" / "agent_registry.py").is_file():
        return "y_khoa"
    if (goc / "tools" / "kiem_tuong_thich_da_nen.py").is_file() and (goc / ".claude" / "agents").is_dir():
        return "goc"
    return None


def tim_nen(repo: Path, sha: str, ho_so: str) -> Optional[str]:
    """Điểm rẽ nhánh của `sha` với origin/<nhánh chính> (None khi không có ref origin)."""
    r = git(repo, "merge-base", sha, f"origin/{NHANH_CHINH[ho_so]}")
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def tep_doi(repo: Path, nen: str, sha: Optional[str]) -> List[Tuple[str, str]]:
    """`git diff --name-status nen..sha` (sha None ⇒ so cây làm việc + tệp chưa track)."""
    args = ["diff", "--name-status", "--no-renames", nen] + ([sha] if sha else [])
    r = git(repo, "-c", "core.quotePath=false", *args)
    if r.returncode != 0:
        raise RuntimeError(f"git diff lỗi: {r.stderr.strip()[:200]}")
    doi = [tuple(d.split("\t", 1)) for d in r.stdout.splitlines() if "\t" in d]
    if sha is None:
        r2 = git(repo, "-c", "core.quotePath=false", "ls-files", "--others", "--exclude-standard")
        doi += [("A", p) for p in r2.stdout.splitlines() if p.strip()]
    return [(a, b) for a, b in doi]


def don_tam_cu(repo: Path, thu_muc: Path) -> None:
    """Gỡ worktree tạm sót lại (tiến trình trước chết giữa chừng) — CHỈ tên `kiem-nhanh-tam-*` và qua
    `git worktree remove` (git từ chối nếu thư mục không phải worktree của repo này) — không xoá thư mục nào khác."""
    if not thu_muc.is_dir():
        return
    bay_gio = time.time()
    for p in thu_muc.glob(f"{TIEN_TO_TAM}*"):
        try:
            cu = bay_gio - p.stat().st_mtime > TUOI_TAM_CU_GIAY
        except OSError:
            continue
        if cu:
            git(repo, "worktree", "remove", "--force", str(p))
    git(repo, "worktree", "prune")


def thu_muc_tam() -> Path:
    return Path(os.environ.get("EBM_KIEM_NHANH_TAM") or (Path.home() / ".ebm-worktrees"))


def dung_cay_tam(repo: Path, sha: str) -> Path:
    tm = thu_muc_tam()
    tm.mkdir(parents=True, exist_ok=True)
    don_tam_cu(repo, tm)
    p = tm / f"{TIEN_TO_TAM}{sha[:10]}-{os.getpid()}"
    r = git(repo, "worktree", "add", "--detach", "-q", str(p), sha)
    if r.returncode != 0:
        raise RuntimeError(f"không dựng được worktree tạm cho {sha[:10]}: {r.stderr.strip()[:300]}")
    return p


def go_cay_tam(repo: Path, p: Path) -> None:
    git(repo, "worktree", "remove", "--force", str(p))
    if p.exists() and p.name.startswith(TIEN_TO_TAM):
        shutil.rmtree(p, ignore_errors=True)
    git(repo, "worktree", "prune")


def chay_cac_buoc(bc: BoiCanh, chi: Optional[List[str]] = None) -> List[Tuple[str, KetQua]]:
    buoc = HO_SO[bc.ho_so]
    if chi:
        buoc = [(m, h) for m, h in buoc if m in chi]
    ket: List[Tuple[str, KetQua]] = []
    du_lieu = chi_du_lieu(bc.ho_so, bc.doi)
    for ma, ham in buoc:
        t0 = time.time()
        if bc.doi is not None and not bc.doi:
            kq = KetQua(BO_QUA, ["không có tệp đổi so với nền"])
        elif du_lieu and ham is not b_chep_ho_so:
            kq = KetQua(BO_QUA, ["chỉ đổi tệp dữ liệu " + ", ".join(CHI_DU_LIEU[bc.ho_so])])
        else:
            try:
                kq = ham(bc)
            except Exception as exc:  # noqa: BLE001 — bước hỏng là ĐỎ (fail-closed), không làm sập cả lượt
                kq = KetQua(DO, [f"bước hỏng: {type(exc).__name__}: {exc}"])
        kq.giay = round(time.time() - t0, 1)
        ket.append((ma, kq))
    return ket


def ma_thoat(ket: List[Tuple[str, KetQua]]) -> int:
    tt = {k.trang_thai for _, k in ket}
    if DO in tt:
        return 1
    if CHUA_DO in tt:
        return 2
    return 0


def kiem_mot(repo: Path, sha: Optional[str], nen: Optional[str], ho_so: Optional[str], chi: Optional[List[str]],
             tai_cho: bool, python: str = sys.executable) -> Dict:
    """Kiểm một commit (hoặc cây làm việc khi `tai_cho`). Trả từ điển kết quả có `ma_thoat`."""
    t0 = time.time()
    rev = "HEAD" if sha is None else sha
    r = git(repo, "rev-parse", "--verify", f"{rev}^{{commit}}")
    if r.returncode != 0:
        raise RuntimeError(f"không phân giải được commit {rev}: {r.stderr.strip()[:200]}")
    sha_day_du = r.stdout.strip()
    ho = ho_so or nhan_ho_so(repo)
    if ho not in HO_SO:
        raise RuntimeError(f"không nhận được hồ sơ repo cho {repo} (dùng --ho-so y_khoa|goc)")
    if nen:
        rn = git(repo, "rev-parse", "--verify", f"{nen}^{{commit}}")
        nen_sha = rn.stdout.strip() if rn.returncode == 0 else None
        if nen_sha is None:
            raise RuntimeError(f"không phân giải được nền {nen}")
    else:
        nen_sha = tim_nen(repo, sha_day_du, ho)
    doi = tep_doi(repo, nen_sha, None if tai_cho else sha_day_du) if nen_sha else None
    cay = repo if tai_cho else dung_cay_tam(repo, sha_day_du)
    try:
        bc = BoiCanh(goc=cay, ho_so=ho, sha=sha_day_du, nen=nen_sha, doi=doi, python=python, repo_that=repo)
        ket = chay_cac_buoc(bc, chi)
    finally:
        if not tai_cho:
            go_cay_tam(repo, cay)
    return {"ho_so": ho, "sha": sha_day_du, "nen": nen_sha, "tai_cho": tai_cho,
            "so_tep_doi": None if doi is None else len(doi),
            "buoc": [{"ma": m, "trang_thai": k.trang_thai, "giay": k.giay, "chi_tiet": k.chi_tiet, "goi_y": k.goi_y}
                     for m, k in ket],
            "tong_giay": round(time.time() - t0, 1), "ma_thoat": ma_thoat(ket)}


def in_bao_cao(kq: Dict) -> None:
    nen = (kq["nen"] or "?")[:8]
    doi = "?" if kq["so_tep_doi"] is None else kq["so_tep_doi"]
    noi = "cây làm việc" if kq["tai_cho"] else f"commit {kq['sha'][:8]}"
    print(f"KIỂM NHANH TRƯỚC KHI ĐẨY — {kq['ho_so']} · {noi} (nền {nen} · {doi} tệp đổi)")
    for b in kq["buoc"]:
        dau = b["chi_tiet"][0] if b["chi_tiet"] else ""
        print(f"  {KY_HIEU[b['trang_thai']]} {b['ma']:<19} {b['giay']:>5.1f} s  {dau}")
        if b["trang_thai"] in (DO, CHUA_DO, CANH_BAO):
            for d in b["chi_tiet"][1:]:
                print(f"        {d}")
            if b["goi_y"]:
                print(f"        ↳ sửa: {b['goi_y']}")
    so = {t: sum(1 for b in kq["buoc"] if b["trang_thai"] == t) for t in KY_HIEU}
    ket = {0: "🟢 không có lỗi cơ học", 1: "🔴 CÓ LỖI CƠ HỌC — CI sẽ đỏ", 2: "⚪ chưa đo được trọn"}[kq["ma_thoat"]]
    print(f"KẾT: {ket} · 🔴 {so[DO]} · ⚪ {so[CHUA_DO]} · 🟡 {so[CANH_BAO]} · ⏭ {so[BO_QUA]} · "
          f"tổng {kq['tong_giay']} s. Cần bác sĩ kiểm chứng.")


def doc_pre_push(dong: Sequence[str]) -> List[str]:
    """Từ stdin của hook pre-push lấy các sha cần kiểm: bỏ ref xoá (sha toàn 0) và tag; giữ thứ tự, bỏ trùng."""
    ra: List[str] = []
    for d in dong:
        phan = d.split()
        if len(phan) < 4:
            continue
        ref_dia, sha_dia = phan[0], phan[1]
        if set(sha_dia) == {"0"} or ref_dia.startswith("refs/tags/"):
            continue
        if sha_dia not in ra:
            ra.append(sha_dia)
    return ra


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Kiểm nhanh lỗi cơ học trước khi đẩy (thay vì chờ CI).")
    ap.add_argument("--sha", default=None, help="commit cần kiểm (mặc định HEAD)")
    ap.add_argument("--nen", default=None, help="nền so tệp đổi (mặc định: điểm rẽ nhánh với origin/<nhánh chính>)")
    ap.add_argument("--repo", type=Path, default=None, help="repo cần kiểm (mặc định: repo chứa công cụ)")
    ap.add_argument("--ho-so", choices=sorted(HO_SO), default=None, help="ép hồ sơ (mặc định tự nhận)")
    ap.add_argument("--chi", default="", help="chỉ các bước, ngăn bằng dấu phẩy")
    ap.add_argument("--tai-cho", action="store_true", help="kiểm cây làm việc hiện tại (gồm thay đổi chưa commit)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--pre-push", action="store_true", help="đọc stdin của hook git pre-push")
    a = ap.parse_args(argv)
    repo = (a.repo or GOC_CONG_CU).resolve()
    r = git(repo, "rev-parse", "--show-toplevel")
    if r.returncode != 0:
        print(f"🔴 {repo} không phải repo git: {r.stderr.strip()[:200]}", file=sys.stderr)
        return 1
    repo = Path(r.stdout.strip())
    chi = [c.strip() for c in a.chi.split(",") if c.strip()] or None
    if chi:
        biet = {m for b in HO_SO.values() for m, _ in b}
        la = [c for c in chi if c not in biet]
        if la:
            print(f"🔴 bước không có: {la} (có: {sorted(biet)})", file=sys.stderr)
            return 1
    if a.pre_push:
        cac_sha = doc_pre_push(sys.stdin.read().splitlines())
        if not cac_sha:
            print("⏭ kiểm nhanh: lượt đẩy không có commit nào để kiểm (xoá ref/tag).")
            return 0
    else:
        cac_sha = [a.sha]
    ma_chung = 0
    for sha in cac_sha:
        try:
            kq = kiem_mot(repo, sha, a.nen, a.ho_so, chi, a.tai_cho and not a.pre_push)
        except Exception as exc:  # noqa: BLE001 — công cụ hỏng ⇒ CHẶN (fail-closed)
            print(f"🔴 kiểm nhanh hỏng: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            in_bao_cao(kq)
        m = kq["ma_thoat"]
        ma_chung = 1 if 1 in (m, ma_chung) else max(ma_chung, m)
    return ma_chung


if __name__ == "__main__":
    sys.exit(main())
