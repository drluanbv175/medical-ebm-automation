"""Gói ký G0 mang khối «AI đối chiếu với agent» (13/12/2026).

Rà soát độc lập (phiên đám mây 13/12, bác sĩ «Gửi sang Mac») ghi hở «G0: engine khoảng trống AI chưa ghi độ lệch
AI↔agent». Đo trên Mac: `engine_khoang_trong.py` CÓ ghi độ lệch vào `kiem_may_api/G0_AI_KHOANG_TRONG_<mã>.json` nhưng
KHÔNG công cụ nào đọc tệp đó — PI chốt G0 mà không thấy. Khối này đưa kết quả vào mục G0 của gói ký; thông tin, không
chặn; thiếu/hỏng ⇒ «chưa đo được». Dữ liệu tổng hợp trong test, không đọc exports thật.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from tools import dung_goi_ky as DGK  # noqa: E402

STUDY = "de-tai-gia-ai-g0"


def _bao_cao(out_dir: Path, **de) -> Path:
    d = {"schema": "engine_khoang_trong/v1", "study": STUDY, "luc": "2026-12-13T18:00:00", "model": "claude-opus-5-5",
         "khoang_trong_ai": [{"dac_trung": "boi_canh", "trang_thai": "co_can_cu"},
                             {"dac_trung": "ket_cuc", "trang_thai": "khong_xac_minh"}],
         "tinh_moi_ai": {"muc": "mo_rong_boi_canh", "muc_agent": "hoan_toan_moi", "so_voi_agent": "lech"},
         "de_xuat_them": ["so_sanh"], "can_pi_xem": 3}
    d.update(de)
    p = out_dir / "kiem_may_api" / f"G0_AI_KHOANG_TRONG_{STUDY}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")
    return p


def test_chua_co_luot_la_chua_do_duoc(tmp_path):
    x = DGK.ai_doi_chieu_agent_g0(tmp_path, STUDY)
    assert "chưa đo được" in x["loi"]
    md = "\n".join(DGK._dong_ai_g0(x))
    assert "⚪" in md and "chưa có lượt" in md


def test_sai_schema_la_chua_do_duoc(tmp_path):
    _bao_cao(tmp_path, schema="khac/v0")
    assert "chưa đo được" in DGK.ai_doi_chieu_agent_g0(tmp_path, STUDY)["loi"]


def test_bao_cao_cua_de_tai_khac_la_chua_do_duoc(tmp_path):
    _bao_cao(tmp_path, study="de-tai-khac")
    assert "chưa đo được" in DGK.ai_doi_chieu_agent_g0(tmp_path, STUDY)["loi"]


def test_doc_du_do_lech_va_so_muc_can_pi_xem(tmp_path):
    _bao_cao(tmp_path)
    x = DGK.ai_doi_chieu_agent_g0(tmp_path, STUDY)
    assert "loi" not in x
    assert x["tinh_moi"] == {"ai": "mo_rong_boi_canh", "agent": "hoan_toan_moi", "so_voi_agent": "lech"}
    assert (x["khoang_trong_co_can_cu"], x["khoang_trong_khong_xac_minh"]) == (1, 1)
    assert x["de_xuat_them"] == ["so_sanh"] and x["can_pi_xem"] == 3
    md = "\n".join(DGK._dong_ai_g0(x))
    assert "agent `hoan_toan_moi` ⇒ `lech`" in md and "Cần PI xem: 3 mục" in md and "so_sanh" in md


def test_can_pi_xem_khong_phai_so_nguyen_thi_khong_doc_duoc(tmp_path):
    _bao_cao(tmp_path, can_pi_xem="nhiều")
    md = "\n".join(DGK._dong_ai_g0(DGK.ai_doi_chieu_agent_g0(tmp_path, STUDY)))
    assert "Cần PI xem: ⚪ không đọc được mục" in md


def _bdm():
    cong = [{"gate": f"G{i}", "da_khoa": False, "status": "READY", "muc": "READY"} for i in range(11)]
    return {"cong": cong, "danh_sach_khoa": [{"gate": "G0", "vai": ["PI"]}, {"gate": "G3", "vai": ["PI"]}]}


def test_goi_ky_muc_g0_mang_khoi_ai_va_khong_thanh_dieu_kien(tmp_path, monkeypatch):
    ctx = DGK.NguCanh(STUDY, True, goc=tmp_path)
    ctx.out_dir.mkdir(parents=True, exist_ok=True)
    (ctx.out_dir / "study_meta.json").write_text(json.dumps({"gate_params": {}}), encoding="utf-8", newline="\n")
    _bao_cao(ctx.out_dir)
    monkeypatch.setattr(DGK, "_cham_cong_thuong", lambda gate, study, out_dir: {"dau": None, "muc": []})
    ctx.kq["khau_dang_mo"] = {"du_lieu": _bdm()}
    ctx.kq["kiem_de_cuong"] = {"du_lieu": {}}
    g = DGK.lap_goi_ky(ctx)
    m = {(x["gate"], x["loai"]): x for x in g["muc"]}
    g0 = m[("G0", "chot_cong")]
    assert g0["ai_doi_chieu_agent"]["can_pi_xem"] == 3
    assert all("ai_doi_chieu_agent" not in x for k, x in m.items() if k[0] != "G0"), "khối AI chỉ ở mục G0"
    assert not any("AI" in str(dk) for dk in g0.get("dieu_kien") or []), "đánh giá hỗ trợ không thành điều kiện ký"
    md = DGK.goi_ky_md({**g, "khau": []})
    phan_g0 = md.split("G0 — Chốt cổng")[1].split("### ")[0]
    assert "AI đối chiếu với agent" in phan_g0 and "Cần PI xem: 3 mục" in phan_g0
