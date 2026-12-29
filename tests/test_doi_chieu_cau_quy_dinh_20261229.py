# -*- coding: utf-8 -*-
"""Máy canh câu quy định trong mẫu G0–G9 (29/12/2026).

Rà tay một lượt thấy nhiều câu nói khác điều chuẩn đòi mà không bài kiểm nào đỏ. Từ nay mỗi câu dẫn chuẩn và mỗi mục
bảng kiểm có một dòng ở `config/doi_chieu_cau_quy_dinh.json`; đổi chữ, thêm câu, bỏ câu hoặc sửa sổ bằng tay đều đỏ.
Các ca dưới đây làm hỏng một bản chép ở thư mục tạm, không đụng cây thật. Ngoại tuyến.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import doi_chieu_cau_quy_dinh as DC  # noqa: E402

MAU = "run_g9_auto.py"


@pytest.fixture
def cay(tmp_path):
    """Bản chép các mẫu, bảng kiểm và sổ."""
    for thu_muc, ten in [("tools", t) for t in (*DC.TEP_MAU, "bang_kiem_bao_cao.py")] + [("config", DC.SO.name)]:
        (tmp_path / thu_muc).mkdir(exist_ok=True)
        shutil.copy(ROOT / thu_muc / ten, tmp_path / thu_muc / ten)
    return tmp_path


def _thay(tep: Path, cu: str, moi: str) -> None:
    chu = tep.read_text(encoding="utf-8")
    assert chu.count(cu) >= 1, f"không thấy «{cu}» ở {tep.name}"
    tep.write_text(chu.replace(cu, moi), encoding="utf-8", newline="\n")


def _mot_cau() -> dict:
    """Một câu đã đối chiếu của mẫu, nằm gọn trên một dòng mã, để thay bằng chữ."""
    chu = (ROOT / "tools" / MAU).read_text(encoding="utf-8")
    return next(x for x in DC.doc_so()["cau"] if x["tep"] == MAU and x["loai"] in DC.CAN_NGUON
                and chu.count(x["cau"]) == 1)


# ── Cây thật ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_cay_that_moi_cau_va_moi_muc_khop_so(capsys):
    kq = DC.kiem()
    assert not any(kq.values()), json.dumps(kq, ensure_ascii=False, indent=1)
    assert DC.main([]) == 0 and "khớp sổ đối chiếu" in capsys.readouterr().out


def test_so_khong_co_ket_luan_bo_lung():
    """Câu nói khớp hay đã sửa phải kèm chuẩn và vị trí đã mở; quy ước của hệ phải kèm lý do; đã sửa phải kèm câu cũ."""
    so = DC.doc_so()
    assert {x["loai"] for x in so["cau"]} <= set(DC.LOAI)
    for x in so["cau"]:
        if x["loai"] in DC.CAN_NGUON:
            assert x["chuan"].strip() and x["vi_tri"].strip(), x["cau"]
        if x["loai"] in DC.CAN_LY_DO:
            assert x["ghi_chu"].strip(), x["cau"]
        if x["loai"] == "da_sua":
            assert x["cau_cu"].strip() and x["lech"].strip() and x["cau_cu"] != x["cau"], x["cau"]
    assert {x["bang"] for x in so["muc"]} == set(so["ten_bang"])


# ── Đổi chữ ở mã ─────────────────────────────────────────────────────────────────────────────────────────────────────
def test_doi_mot_chu_cua_cau_da_doi_chieu_thi_do(cay):
    x = _mot_cau()
    _thay(cay / "tools" / MAU, x["cau"], x["cau"].replace(" ", " không ", 1))
    kq = DC.kiem(cay)
    assert len(kq["doi_chu"]) == 1 and x["cau"] in kq["doi_chu"][0] and not kq["cau_mat"]


@pytest.mark.parametrize("cau", [
    "Theo ICMJE mục II.A.2, người ký tên phải đạt ba trong bốn tiêu chí",
    "Cỡ mẫu bắt buộc phải từ 385 người trở lên cho mọi khảo sát",
])
def test_them_cau_quy_dinh_chua_doi_chieu_thi_do(cay, cau):
    with (cay / "tools" / MAU).open("a", encoding="utf-8", newline="\n") as f:
        f.write(f'\nCAU_MOI = "{cau}"\n')
    kq = DC.kiem(cay)
    assert [c.split(": ", 1)[1] for c in kq["cau_moi"]] == [cau] and not kq["doi_chu"]


def test_cau_co_cho_chen_gia_tri_cung_bi_canh(cay):
    with (cay / "tools" / MAU).open("a", encoding="utf-8", newline="\n") as f:
        f.write('\nN = 3\nCAU_CHEN = f"STROBE mục {N} đòi nêu rõ lý do chọn cỡ mẫu"\n')
    assert any("STROBE mục {…} đòi nêu rõ" in c for c in DC.kiem(cay)["cau_moi"])


def test_chu_thich_va_docstring_khong_phai_cau_in_ra(cay):
    with (cay / "tools" / MAU).open("a", encoding="utf-8", newline="\n") as f:
        f.write('\n# CONSORT 2025 mục 99 đòi điều này\ndef _x():\n    """STARD 2015 mục 99 đòi điều kia."""\n')
    assert not any(DC.kiem(cay).values())


def test_bo_mot_cau_khoi_ma_thi_so_phai_bo_theo(cay):
    x = _mot_cau()
    _thay(cay / "tools" / MAU, x["cau"], "")
    assert any(x["cau"] in c for c in DC.kiem(cay)["cau_mat"])


def test_doi_mot_muc_bang_kiem_thi_do(cay):
    x = next(m for m in DC.doc_so()["muc"] if m["bang"] == "sr_ma" and m["ma"] == "7")
    tep = cay / "tools" / "bang_kiem_bao_cao.py"
    chu = tep.read_text(encoding="utf-8")
    dau = x["cau"][:25]
    assert chu.count(dau) == 1
    tep.write_text(chu.replace(dau, "Ít nhất một cơ sở. " + dau), encoding="utf-8", newline="\n")
    kq = DC.kiem(cay)
    assert len(kq["doi_chu"]) == 1 and kq["doi_chu"][0].startswith("sr_ma mục 7")


# ── Sửa sổ bằng tay ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_thay_ca_ma_lan_so_thi_bam_lech(cay):
    x = _mot_cau()
    moi = x["cau"].replace(" ", " không ", 1)
    _thay(cay / "tools" / MAU, x["cau"], moi)
    _thay(cay / "config" / DC.SO.name, json.dumps(x["cau"], ensure_ascii=False)[1:-1],
          json.dumps(moi, ensure_ascii=False)[1:-1])
    kq = DC.kiem(cay)
    assert not kq["doi_chu"] and any("băm lệch" in c for c in kq["loi_so"])


@pytest.mark.parametrize("doi, mong", [
    ({"loai": "khop", "vi_tri": ""}, "thiếu chuẩn hoặc vị trí đã mở"),
    ({"loai": "quy_uoc", "ghi_chu": ""}, "quy ước của hệ mà không ghi lý do"),
    ({"loai": "da_sua", "cau_cu": "", "lech": ""}, "đã sửa mà thiếu câu cũ hoặc chỗ lệch"),
    ({"loai": "chac_dung"}, "không hợp lệ"),
])
def test_ket_luan_thieu_nguon_thi_do_du_bam_dung(cay, doi, mong):
    tep = cay / "config" / DC.SO.name
    so = json.loads(tep.read_text(encoding="utf-8"))
    dong = next(x for x in so["cau"] if x["loai"] == "khop")
    dong.update(doi)
    dong["bam"] = DC.bam(dong)
    tep.write_text(json.dumps(so, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert any(mong in c for c in DC.kiem(cay)["loi_so"])


# ── Nhập câu mới ─────────────────────────────────────────────────────────────────────────────────────────────────────
def test_khung_chua_dien_thi_khong_nhap_duoc_va_so_giu_nguyen(cay):
    """Máy không tự kết luận «khớp»: khung để ô chờ, nhập nguyên khung thì bị trả lại."""
    with (cay / "tools" / MAU).open("a", encoding="utf-8", newline="\n") as f:
        f.write('\nCAU_MOI = "Theo STARD 2015 mục 18, phải nêu cỡ mẫu dự kiến và cách tính"\n')
    khung = DC.khung(cay)
    assert len(khung["cau"]) == 1 and khung["cau"][0]["loai"] not in DC.LOAI and not khung["muc"]
    truoc = (cay / "config" / DC.SO.name).read_bytes()
    assert DC.ghi(khung, cay) == 1 and (cay / "config" / DC.SO.name).read_bytes() == truoc
    khung["cau"][0].update(loai="khop", chuan="STARD 2015", vi_tri="mục 18")
    assert DC.ghi(khung, cay) == 0 and not any(DC.kiem(cay).values())


def test_bang_cho_nguoi_doc_neu_cau_cu_va_cho_lech():
    so = DC.doc_so()
    x = next(c for c in so["cau"] if c["loai"] == "da_sua")
    chu = DC.bang(so)
    assert x["cau_cu"][:40].replace("|", "\\|") in chu and "đã lệch, đã sửa" in chu and "Cần bác sĩ kiểm chứng" in chu


def test_dong_lenh_lam_dung_viec_va_lenh_la_thi_ma_2(tmp_path):
    """Gõ sai lệnh con phải dừng ở mã 2, không lặng lẽ thành lượt kiểm xanh."""
    khung, bang = tmp_path / "khung.json", tmp_path / "bang.md"
    assert DC.main(["khung", str(khung)]) == 0 and DC.main(["bang", str(bang)]) == 0
    assert json.loads(khung.read_text(encoding="utf-8")) == {"cau": [], "muc": []}
    assert bang.read_text(encoding="utf-8").startswith("# Đối chiếu câu quy định")
    with pytest.raises(SystemExit) as dung:
        DC.main(["la"])
    assert dung.value.code == 2
