"""Gói phát hành G10 không hỏi lại giả thuyết, kế hoạch phổ biến, đăng ký và tài liệu tiếng Việt đã chốt (22/12/2026).

Diễn tập trọn chuỗi BTM: sau chữ ký G9, G10-AUTO-06/09 chặn vì đề cương lắp cuối còn «[CẦN BỔ SUNG]» ở bốn mục mà G0 và
đề cương trình Hội đồng (bản người viết) đã có. Mọi ca chạy trong thư mục tạm, ngoại tuyến."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)]

import dau_may_sinh as DMS  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import research_study_spec as RS  # noqa: E402
import run_g10_assemble as RG  # noqa: E402

ST = "ZZ-DE-CUONG-NOP"
DE_CUONG = """# ĐỀ CƯƠNG

## 2.7. Đạo đức

Không liên quan tới tạp chí.

# TÀI LIỆU THAM KHẢO

**Tài liệu tiếng Việt**

1. Nguyễn Văn A. Bài thứ nhất. Tạp chí X. 2024;1:1-2.
2. Trần Thị B. Bài thứ hai. Tạp chí Y. 2025;2:3-4.

**Tài liệu tiếng Anh**

3. Smith J. Third paper. J Z. 2020;3:5-6.

## Đăng ký nghiên cứu và phổ biến kết quả

Bản kế hoạch được đăng ký trên OSF Registries ngay khi có quyết định phê duyệt (Helsinki 2024, đoạn 35; mục 2.7).
Kết quả được gửi Tạp chí Y Dược Z, chỉ nêu số gộp (mục 2.7).

---

# PHỤ LỤC

Nộp hội nghị khác.
"""


def _de_tai(tmp_path, van=DE_CUONG, may=False, g0=None, g2=None, g3=None, ma="cross_sectional", **them) -> Path:
    out = tmp_path / ST
    out.mkdir()
    meta = {"gate_params": {"G0": {"test_type": "descriptive", **(g0 or {})}, "G1": {}, "G3": g3 or {},
                            "G2": {"registration_required": False, **(g2 or {})}}, **them}
    for ten, d in (("study_meta.json", meta), ("G1_checkpoint.json", {"design": {"internal_code": ma}})):
        (out / ten).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")
    if van is not None:
        p = out / f"DE_CUONG_NOP_HOI_DONG_{ST}.md"
        p.write_text(van, encoding="utf-8", newline="\n")
        if may:
            DMS.ghi_dau(p, van, {}, "thu")
    return out


def _phu(out: Path):
    return QD.lop_phu(json.loads((out / "study_meta.json").read_text(encoding="utf-8")), out, ST)


# ═══════════════════ đề cương nộp: phổ biến kết quả · đăng ký · tài liệu tiếng Việt ═══════════════════
def test_lay_dung_ba_muc_cua_de_cuong_nguoi_viet(tmp_path):
    moi, ng = _phu(_de_tai(tmp_path))
    assert moi["dissemination_plan"] == "Kết quả được gửi Tạp chí Y Dược Z, chỉ nêu số gộp"
    assert "«Đăng ký nghiên cứu và phổ biến kết quả»" in ng["dissemination_plan"]
    assert moi["registration_plan"] == ("Không bắt buộc đăng ký (PI chốt ở G2); đề tài tự nguyện đăng ký. Bản kế "
                                        "hoạch được đăng ký trên OSF Registries ngay khi có quyết định phê duyệt "
                                        "(Helsinki 2024, đoạn 35)")
    assert moi["vietnamese_references"] == ["Nguyễn Văn A. Bài thứ nhất. Tạp chí X. 2024;1:1-2.",
                                            "Trần Thị B. Bài thứ hai. Tạp chí Y. 2025;2:3-4."]


def test_ban_may_hay_vang_thi_khong_lay(tmp_path):
    for ten, kw in (("may", {"may": True}), ("vang", {"van": None})):
        (tmp_path / ten).mkdir()
        moi, ng = _phu(_de_tai(tmp_path / ten, **kw))
        assert not {"dissemination_plan", "vietnamese_references"} & set(ng), ten
        assert moi["registration_plan"] == "Không bắt buộc đăng ký (PI chốt ở G2)", ten


def test_cam_ket_bao_cao_moi_ket_cuc_chua_phai_ke_hoach_pho_bien(tmp_path):
    van = "## Phổ biến kết quả\n\nMọi kết cục đã định trước được báo cáo bất kể kết quả.\n"
    assert "dissemination_plan" not in _phu(_de_tai(tmp_path, van=van))[1]


@pytest.mark.parametrize("them", [{"registration": {"dissemination": "PI khai"}},
                                  {"knowledge_translation_plan": "PI khai"}, {"dissemination_plan": "PI khai"}])
def test_loi_chu_nhiem_ve_pho_bien_khong_bi_de(tmp_path, them):
    moi, ng = _phu(_de_tai(tmp_path, **them))
    assert "dissemination_plan" not in ng and moi.get("dissemination_plan", "PI khai") == "PI khai"


@pytest.mark.parametrize("khoa", ["tai_lieu_tieng_viet", "vietnamese_references_not_applicable",
                                  "tai_lieu_tieng_viet_khong_ap_dung"])
def test_loi_chu_nhiem_ve_tai_lieu_tieng_viet_khong_bi_de(tmp_path, khoa):
    assert "vietnamese_references" not in _phu(_de_tai(tmp_path, **{khoa: "PI khai"}))[1]


def test_dang_ky_bat_buoc_thi_theo_g2_khong_theo_cau_tu_nguyen(tmp_path):
    moi, _ = _phu(_de_tai(tmp_path, g2={"registration_required": True, "registration_registry": "ClinicalTrials.gov"}))
    assert moi["registration_plan"].startswith("Đăng ký trên ClinicalTrials.gov")


# ═══════════════════ giả thuyết ═══════════════════
@pytest.mark.parametrize("ma,dau", [("cross_sectional", "Không kiểm định giả thuyết thống kê"),
                                    ("qualitative", "Không áp dụng"), ("sr_ma", "Không áp dụng")])
def test_de_tai_mo_ta_noi_thang_khong_kiem_dinh_gia_thuyet(tmp_path, ma, dau):
    moi, ng = _phu(_de_tai(tmp_path, ma=ma))
    assert moi["hypothesis"].startswith(dau) and ng["hypothesis"] == "G0 (test_type=descriptive)"


@pytest.mark.parametrize("kw", [{"g0": {"hypothesis_h0": "OR = 1"}}, {"g0": {"hypothesis_h1": "OR khác 1"}},
                                {"g0": {"test_type": "superiority"}}, {"g0": {"test_type": None}},
                                {"g3": {"hypothesis_type": "superiority"}}])
def test_may_khong_noi_thay_khi_co_gia_thuyet_hoac_hai_cong_khac_loai(tmp_path, kw):
    assert "hypothesis" not in _phu(_de_tai(tmp_path, **kw))[1]


def test_bien_the_co_cau_gia_thuyet_rieng_thi_dung_cau_do(tmp_path, monkeypatch):
    import bien_the_thiet_ke as BTTK
    monkeypatch.setattr(BTTK, "tra", lambda _m: {"cau_gia_thuyet": "thí điểm không kiểm định"})
    assert "hypothesis" not in _phu(_de_tai(tmp_path))[1]


# ═══════════════════ đề cương lắp cuối ═══════════════════
def test_de_cuong_lap_cuoi_khong_con_o_trong_o_bon_muc(tmp_path):
    moi, _ = _phu(_de_tai(tmp_path))
    cps = {f"G{i}": {} for i in range(11)}
    moi = RS.meta_for_render(moi, RS.build_study_spec(ST, cps, moi))  # đúng đường `run_g10_assemble` dựng văn bản
    hoi = RG.sec_cauhoi(cps, {**moi, "research_question": "Câu hỏi", "pico": {k: "x" for k in ("p", "i_e", "c", "o")}})
    pho_bien = RG.sec_phobien(cps, moi)
    tltk = RG.sec_tltk(cps, moi)
    assert "**Giả thuyết:** Không kiểm định" in hoi and "[CẦN" not in hoi.split("**Giả thuyết:**")[1].split("\n")[0]
    assert "[CẦN" not in pho_bien and "Tạp chí Y Dược Z" in pho_bien and "OSF Registries" in pho_bien
    assert "- Trần Thị B. Bài thứ hai." in tltk and "TIẾNG VIỆT (luận văn" not in tltk
