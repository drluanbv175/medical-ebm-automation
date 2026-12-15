"""Chốt 15/12/2026 — ô bảng của MỌI báo cáo máy không mang dấu in đậm «**» lẻ.

Sự cố đo trên dữ liệu thật: `verify_exports_integrity` trả mã 1 vì
`exports/hai-long-benh-nhan-C1a-BVQY175/kiem_may_api/PHAN_BIEN_MAY_hai-long-benh-nhan-C1a-BVQY175.md` có 3 dấu «**»
(EXP-MD-BOLD-UNBALANCED). Ô «Trích» chép nguyên văn đoạn đề cương bị cắt GIỮA cụm in đậm
(«Phần 2 – Mức độ hài lòng theo lĩnh vực** (30 câu…»). Bảy công cụ báo cáo máy tự viết bảy bản `_o` chỉ thay «|» và
xuống dòng. Bản vá: hàm dùng chung `api_claude_nc.o_bang` bỏ mọi chuỗi «**»/«***» trong ô; `phan_bien_may_de_cuong
--dung-lai` dựng lại báo cáo Markdown từ JSON đã có (không gọi API).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import api_claude_nc as API  # noqa: E402
import hoi_dong_khoa_hoc as HDKH  # noqa: E402
import kiem_api_truoc_ky as KAT  # noqa: E402
import kiem_noi_dung_trich_dan as KND  # noqa: E402
import kiem_tong_quan_g0_api as KTQ  # noqa: E402
import kiem_trich_dan_toan_van as KTV  # noqa: E402
import phan_bien_doc_lap_api as PBDL  # noqa: E402
import phan_bien_may_de_cuong as PBM  # noqa: E402

#: Đoạn trích THẬT của lượt phản biện máy C1a 14/12/2026 (dòng 443 đề cương nộp) — cắt giữa cụm in đậm.
TRICH_CAT_GIUA = "Phần 2 – Mức độ hài lòng theo lĩnh vực** (30 câu, thang Likert 5 mức"
STUDY = "de-tai-thu-o-bang"


def test_o_bang_bo_dau_in_dam_le_va_giu_chu():
    assert API.o_bang(TRICH_CAT_GIUA) == "Phần 2 – Mức độ hài lòng theo lĩnh vực (30 câu, thang Likert 5 mức"
    assert API.o_bang("cỡ mẫu = **630**") == "cỡ mẫu = 630"
    assert API.o_bang("***đậm nghiêng***") == "đậm nghiêng"


def test_o_bang_mot_dong_khong_gach_dung_none_rong_so_khong_giu():
    assert API.o_bang("a | b\nc") == "a / b c"
    assert API.o_bang(None) == ""
    assert API.o_bang(0) == "0"


def test_cat_do_dai_sau_o_bang_khong_sinh_dau_le():
    dai = "x" * 50 + "**đậm**" + "y" * 50
    for n in range(1, len(dai) + 1):
        assert API.o_bang(dai)[:n].count("**") == 0


@pytest.mark.parametrize(
    "ham",
    [PBM._o, KTQ._o, KTV._o, PBDL._o, KAT._o, KND._o, HDKH._o_bang],
    ids=["phan_bien_may", "kiem_tong_quan_g0", "kiem_trich_dan_toan_van", "phan_bien_doc_lap", "kiem_api_truoc_ky",
         "kiem_noi_dung_trich_dan", "hoi_dong_khoa_hoc"],
)
def test_moi_cong_cu_bao_cao_may_dung_o_bang(ham):
    ra = ham(TRICH_CAT_GIUA)
    assert "**" not in ra
    assert "theo lĩnh vực (30 câu" in ra
    assert "|" not in ham("a | b")


def _phat_hien(trich: str) -> dict:
    return {"muc": "thap", "loai": "mau_thuan_so_lieu", "dong": 443, "trich": trich, "van_de": "**vấn đề** lẻ**",
            "goi_y": "sửa", "doi_chieu": {"dong": 12, "trich": "đối chiếu **lẻ"}}


def test_bao_cao_md_phan_bien_may_so_dau_in_dam_chan():
    md = PBM.bao_cao_md(STUDY, Path("DE_CUONG.md"), [], [_phat_hien(TRICH_CAT_GIUA)], [], "claude-sonnet-5-5",
                        None, "2026-12-15T09:00:00", [_phat_hien("loại **lẻ")], None)
    assert md.count("**") % 2 == 0
    assert "theo lĩnh vực (30 câu" in md


def _ghi_json(ra: Path, **doi) -> None:
    d = {"schema": "phan_bien_may_de_cuong/v1", "study": STUDY, "tep": "DE_CUONG_NOP_HOI_DONG_x.md",
         "luc": "2026-12-14T17:00:11", "model": "claude-sonnet-5-5", "token": {"vao": 1000, "ra": 200},
         "trich_dan_tat_dinh": [], "phat_hien": [_phat_hien(TRICH_CAT_GIUA)], "khong_xac_minh": [],
         "tham_tra": None, "loai_sau_tham_tra": []}
    d.update(doi)
    ra.mkdir(parents=True, exist_ok=True)
    (ra / f"PHAN_BIEN_MAY_{STUDY}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8",
                                                     newline="\n")


def test_dung_lai_tu_json_khong_goi_api(tmp_path, capsys):
    ra = tmp_path / "kiem_may_api"
    _ghi_json(ra)
    assert PBM.main(["--study", STUDY, "--dung-lai", "--ra", str(ra)], goc=tmp_path) == 0
    md = (ra / f"PHAN_BIEN_MAY_{STUDY}.md").read_text(encoding="utf-8")
    assert md.count("**") % 2 == 0
    assert "theo lĩnh vực (30 câu" in md
    assert "lúc 2026-12-14T17:00:11 · model `claude-sonnet-5-5`" in md
    assert "không gọi API" in capsys.readouterr().out


def test_dung_lai_tu_choi_json_sai_khuon_hoac_sai_de_tai(tmp_path):
    ra = tmp_path / "a"
    _ghi_json(ra, schema="khac/v1")
    assert PBM.main(["--study", STUDY, "--dung-lai", "--ra", str(ra)], goc=tmp_path) == 3
    assert not (ra / f"PHAN_BIEN_MAY_{STUDY}.md").exists()
    rb = tmp_path / "b"
    _ghi_json(rb, study="de-tai-khac")
    assert PBM.main(["--study", STUDY, "--dung-lai", "--ra", str(rb)], goc=tmp_path) == 3
    assert not (rb / f"PHAN_BIEN_MAY_{STUDY}.md").exists()


def test_dung_lai_khong_di_kem_goi_api(tmp_path):
    ra = tmp_path / "kiem_may_api"
    _ghi_json(ra)
    assert PBM.main(["--study", STUDY, "--dung-lai", "--goi-api", "--ra", str(ra)], goc=tmp_path) == 3
    assert not (ra / f"PHAN_BIEN_MAY_{STUDY}.md").exists()
