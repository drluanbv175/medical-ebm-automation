"""Tên chuẩn báo cáo có GẠCH NỐI trên trục nhất quán xuyên cổng (08/12/2026).

Bác sĩ 08/12/2026: «Thực hiện tác vụ này tại đây: “Đọc tên chuẩn có gạch nối ở nhất quán xuyên cổng”». Lỗi đã đo:
`skill_standards.CHUAN_BAO_CAO_RE` có đuôi `(?![A-Za-z\\-])` nên bỏ ÂM THẦM cả cụm có gạch nối — «STARD 2015 + STARD-AI
2025» đọc thành {STARD}, «CONSORT-AI 2020», «STROBE-Equity», «TRIPOD-LLM», «PRISMA-P» thành {}. Hệ quả fail-open:
  · trục `chuan_bao_cao` (nhat_quan_xuyen_cong) coi «STARD 2015 + STARD-AI» ở cổng này và «STARD 2015» ở cổng kia
    là KHỚP;
  · chuẩn mở rộng PI khai ở `gate_params.G1.reporting_extensions` biến mất khỏi chuỗi chuẩn của đề tài
    (`chuan_bao_cao_de_tai` → G1/G2/G4/G10) và khỏi danh sách TN-KH-01 đòi đề cương gọi tên.
Mỗi test khoá một hành vi; đề tài giả lập (không phải dữ liệu thật, không có thông tin người bệnh).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import skill_standards as SK  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

STUDY = "ZZTEST-GACH-NOI-20261208"


# ───────────────────────────── đọc token ─────────────────────────────
@pytest.mark.parametrize("dong,mong", [
    ("STARD 2015 + STARD-AI 2025", ["STARD", "STARD-AI"]),
    ("CONSORT-AI 2020", ["CONSORT-AI"]),
    ("SPIRIT 2025 và SPIRIT-AI 2020", ["SPIRIT", "SPIRIT-AI"]),
    ("TRIPOD+AI 2024; TRIPOD-LLM 2025", ["TRIPOD", "TRIPOD-LLM"]),
    ("STROBE + STROBE-Equity", ["STROBE", "STROBE-Equity"]),
    ("STROBE-EQUITY", ["STROBE-Equity"]),
    ("PRISMA-P 2015", ["PRISMA-P"]),
    ("PRISMA-ScR 2018 / PRISMA-SCR", ["PRISMA-ScR"]),
    ("PRISMA-S", ["PRISMA-S"]),
    ("CONSORT 2025 + CONSORT-SW 2018", ["CONSORT", "CONSORT-SW"]),
    ("STARD–AI 2025", ["STARD-AI"]),
    ("STARD-2015", ["STARD"]),
    ("STROBE-RECORD", ["STROBE", "RECORD"]),
    ("STROBE–RECORD", ["STROBE", "RECORD"]),
    ("CONSORT-XYZ 2030", ["CONSORT-XYZ"]),
])
def test_doc_ten_chuan_co_gach_noi(dong: str, mong: list) -> None:
    assert SK.chuan_trong_dong(dong) == mong


@pytest.mark.parametrize("dong,mong", [
    ("STROBE (cắt ngang) và CROSS (khảo sát)", ["STROBE", "CROSS"]),
    ("Nghiên cứu Cắt ngang Mô tả (Cross-sectional / Prevalence)", []),
    ("CROSS-SECTIONAL", []),
    ("TRIPOD+AI", ["TRIPOD"]),
    ("STROBE–2007", ["STROBE"]),
    ("STROBE–(nghiên cứu cắt ngang)", ["STROBE"]),
    ("STROBE (nghiên cứu cắt ngang), CROSS (nghiên cứu khảo sát) và RECORD (phần số liệu trích từ HIS)",
     ["STROBE", "CROSS", "RECORD"]),
])
def test_hanh_vi_cu_giu_nguyen(dong: str, mong: list) -> None:
    assert SK.chuan_trong_dong(dong) == mong


def _ten_co_gach_noi() -> set:
    """Mọi tên chuẩn có gạch nối mà K17/K18 và sổ nguồn của hệ đang dùng (một nguồn sự thật cho bộ đọc)."""
    ten = set(K.NGUON_CHUAN) | set(TC.CHUAN_CHUA_CO_NGUON) | set(TC.NGUON_CHUAN_THEM) | set(TB.CHUAN_BAN_THAO.values())
    for bo in (K.CHUAN_DIEU_KIEN, K.CHUAN_DIEU_KIEN_RCT):
        ten |= {x[0] for x in bo}
    for x in getattr(K, "CHUAN_THEO_CAU_PHAN", ()):
        ten.add(x[0])
    mau = re.compile(r"^(" + "|".join(SK._CHUAN_GOC_BAO_CAO) + r")-([A-Za-z][A-Za-z0-9]*)")
    return {m.group(0) for t in ten for m in [mau.match(t)] if m}


def test_moi_ten_co_gach_noi_cua_he_doc_dung_chinh_no() -> None:
    ten = _ten_co_gach_noi()
    assert {"PRISMA-P", "CONSORT-SW"} <= ten, ten  # sổ chuẩn K17 thật sự có tên gạch nối để đối chiếu
    for t in sorted(ten):
        assert t in SK.chuan_trong_dong(f"{t} 2025"), t
        assert t in SK.chuan_trong_dong(t.upper()), t  # PI khai được viết HOA trước khi đọc


# ───────────────────────────── chuẩn của đề tài ─────────────────────────────
def test_pi_khai_chuan_mo_rong_gach_noi_vao_chuoi_chuan_de_tai() -> None:
    cb = SK.chuan_bao_cao_de_tai("diagnostic", {"reporting_extensions": ["STARD-AI"]})
    assert cb["mo_rong"] == ["STARD-AI"] and cb["chuoi"] == "STARD + STARD-AI"
    cb = SK.chuan_bao_cao_de_tai("cohort", {"reporting_extensions": ["strobe-equity", "RECORD"]})
    assert cb["mo_rong"] == ["STROBE-Equity", "RECORD"]
    cb = SK.chuan_bao_cao_de_tai("cross_sectional", {"reporting_extensions": ["Cross-sectional"]})
    assert cb["mo_rong"] == []


# ───────────────────────────── trục nhất quán ─────────────────────────────
def _de_tai(tmp_path: Path, *, g1_chuan: str, dc_chuan: str, pi: list | None = None) -> tuple:
    d = tmp_path / "exports" / STUDY
    d.mkdir(parents=True)
    g1 = {"design": "diagnostic"}
    if pi is not None:
        g1["reporting_extensions"] = pi
    meta = {"design_code": "diagnostic", "gate_params": {"G1": g1}}
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / "G1_checkpoint.json").write_text(json.dumps(
        {"design": {"internal_code": "diagnostic", "reporting_standard": g1_chuan}}, ensure_ascii=False),
        encoding="utf-8", newline="\n")
    (d / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md").write_text(f"| Chuẩn báo cáo áp dụng | {dc_chuan} |\n",
                                                          encoding="utf-8", newline="\n")
    return d, meta


def test_truc_lech_khi_mot_noi_bo_phan_mo_rong(tmp_path: Path) -> None:
    d, meta = _de_tai(tmp_path, g1_chuan="STARD 2015 + STARD-AI 2025", dc_chuan="STARD 2015")
    k = NQ._truc_chuan_bao_cao(d, STUDY, meta, "")
    assert k["muc"] == NQ.MUC_LECH_MEM and "STARD-AI" in k["ghi_chu"], k["ghi_chu"]


def test_truc_lech_pi_khai_mo_rong_ma_noi_khai_thieu(tmp_path: Path) -> None:
    d, meta = _de_tai(tmp_path, g1_chuan="STARD 2015 + STARD-AI 2025", dc_chuan="STARD 2015", pi=["STARD-AI"])
    k = NQ._truc_chuan_bao_cao(d, STUDY, meta, "")
    assert k["muc"] == NQ.MUC_LECH_MEM and "STARD-AI" in k["ghi_chu"], k["ghi_chu"]


def test_truc_khop_khi_moi_noi_cung_khai_mo_rong(tmp_path: Path) -> None:
    d, meta = _de_tai(tmp_path, g1_chuan="STARD 2015 + STARD-AI 2025", dc_chuan="STARD 2015 và STARD–AI 2025",
                      pi=["STARD-AI"])
    k = NQ._truc_chuan_bao_cao(d, STUDY, meta, "")
    assert k["muc"] == NQ.MUC_KHOP, k["ghi_chu"]


def test_truc_lech_cung_khi_chi_khai_phan_mo_rong(tmp_path: Path) -> None:
    """STARD-AI CỘNG THÊM vào STARD 2015 — nơi chỉ ghi STARD-AI là thiếu chuẩn chính."""
    d, meta = _de_tai(tmp_path, g1_chuan="STARD 2015 + STARD-AI 2025", dc_chuan="STARD-AI 2025")
    k = NQ._truc_chuan_bao_cao(d, STUDY, meta, "")
    assert k["muc"] == NQ.MUC_LECH_CUNG, k["ghi_chu"]


# ───────────────────────────── TN-KH-01 ─────────────────────────────
def _ctx(tmp_path: Path, md: str, pi: list) -> T.NguCanh:
    d = tmp_path / "exports" / STUDY
    d.mkdir(parents=True)
    (d / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md").write_text(md, encoding="utf-8", newline="\n")
    meta = {"gate_params": {"G1": {"design": "diagnostic", "reporting_extensions": pi}}}
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    return T.NguCanh(d, STUDY)


_DC = "# ĐỀ CƯƠNG\n\n## ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP\n\nKết quả sẽ được báo cáo theo {c}.\n"


def test_tn_kh_01_doi_de_cuong_goi_ten_mo_rong_pi_khai(tmp_path: Path) -> None:
    k = T.tn_kh_01(_ctx(tmp_path, _DC.format(c="STARD 2015"), ["STARD-AI"]))
    assert k is not None and k.trang_thai == T.DO and "STARD-AI" in " ".join(k.chi_tiet), k


def test_tn_kh_01_xanh_khi_goi_ten_du(tmp_path: Path) -> None:
    k = T.tn_kh_01(_ctx(tmp_path, _DC.format(c="STARD 2015 và STARD-AI 2025"), ["STARD-AI"]))
    assert k is not None and k.trang_thai == T.XANH, k
