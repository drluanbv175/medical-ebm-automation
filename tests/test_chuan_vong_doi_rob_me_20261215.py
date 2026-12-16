"""ROB-ME 2023 (BMJ 2023;383:e076754, PMID 37984978) thi hành ở G6 (G6-AUTO-18) và chép vào bản thảo G7 (PRISMA 21).

Thêm 15/12/2026.

Trước đó sổ phạm vi đo ROB-ME «CHUA_CO»: chuỗi sr_ma chỉ có kiểm định Egger (không chạy khi dưới ngưỡng số nghiên cứu)
và không ai phán xét nguy cơ sai lệch do thiếu bằng chứng cho từng phép gộp, tách hai vế kết quả đã biết vắng / chưa
biết vắng.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import g6_quality_gate as G6Q  # noqa: E402
import gia_lap_kich_ban_them as KBT  # noqa: E402
import rob_me as ROBME  # noqa: E402
import run_g7_auto as G7  # noqa: E402

MUC = {
    "tong_hop": "Tử vong mọi nguyên nhân — thuốc A so với giả dược (RR gộp)",
    "ket_qua_biet_vang": "đối chiếu đăng ký và đề cương: hai thử nghiệm đo mà không báo cáo",
    "ket_qua_chua_biet_vang": "tìm sổ đăng ký thử nghiệm; biểu đồ phễu không bất đối xứng rõ",
    "phan_doan": "mot_so_lo_ngai",
    "ly_do": "hai thử nghiệm nhỏ thiếu kết quả, trọng số thấp",
}


def _meta(rob_me=None, bien_the: str = "", gop=True) -> dict:
    g1 = {"bien_the_thiet_ke": {"ma": bien_the}} if bien_the else {}
    meta = {"gate_params": {"G1": g1, "G6": {}}}
    if rob_me is not None:
        meta["gate_params"]["G6"]["rob_me"] = rob_me
    return meta


# ── rob_me.ap_dung ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_ap_dung_chi_sr_ma_co_gop_cap_doi():
    assert ROBME.ap_dung(_meta(), "sr_ma") is True
    for tk in ("rct", "cohort", "", None):
        assert ROBME.ap_dung(_meta(), tk) is False
    for bt in sorted(ROBME.BIEN_THE_KHONG_AP_DUNG):
        assert ROBME.ap_dung(_meta(bien_the=bt), "sr_ma") is False, bt


def test_bien_the_khong_ap_dung_co_that_trong_so_bien_the():
    import bien_the_thiet_ke as BTTK

    assert ROBME.BIEN_THE_KHONG_AP_DUNG <= set(BTTK.BIEN_THE)


# ── rob_me.kiem ─────────────────────────────────────────────────────────────────────────────────────────────────────
def test_chua_khai_la_van_de():
    assert ROBME.kiem(_meta()) and ROBME.kiem(_meta(rob_me=[])) and ROBME.kiem(_meta(rob_me={"a": 1}))


def test_khai_du_thi_dat():
    assert ROBME.kiem(_meta(rob_me=[MUC])) == []


def test_muc_phan_doan_la_bi_bat():
    m = dict(MUC, phan_doan="trung_binh")
    assert any("phan_doan" in x for x in ROBME.kiem(_meta(rob_me=[m])))


def test_thieu_tung_truong_bi_bat():
    for khoa in ROBME.TRUONG:
        m = {k: v for k, v in MUC.items() if k != khoa}
        assert any(f".{khoa}" in x for x in ROBME.kiem(_meta(rob_me=[m]))), khoa


def test_o_can_dien_bi_bat():
    m = dict(MUC, ket_qua_biet_vang="[CẦN — nhóm tổng quan điền]")
    assert any("ket_qua_biet_vang" in x for x in ROBME.kiem(_meta(rob_me=[m])))


def test_muc_khong_phai_doi_tuong_bi_bat():
    assert any("phải là đối tượng" in x for x in ROBME.kiem(_meta(rob_me=[MUC, "sai"])))


def test_dong_ban_thao_chep_dung_phan_xet():
    dong = ROBME.dong_ban_thao(_meta(rob_me=[MUC]))
    assert len(dong) == 1 and MUC["tong_hop"] in dong[0] and MUC["ly_do"] in dong[0]
    assert ROBME.PHAN_DOAN["mot_so_lo_ngai"] in dong[0]
    assert ROBME.dong_ban_thao(_meta(rob_me=[dict(MUC, phan_doan="x")])) == []


# ── G6-AUTO-18 ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _thu_muc(tmp: Path, meta: dict, thiet_ke: str = "sr_ma") -> Path:
    (tmp / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    (tmp / "G1_checkpoint.json").write_text(json.dumps({"design": {"internal_code": thiet_ke}}),
        encoding="utf-8", newline="\n")
    return tmp


def _cham(tmp: Path):
    ghi = []
    tt = G6Q._cham_rob_me(tmp, lambda *a: ghi.append(a), "PASS")
    assert len(ghi) == 1 and ghi[0][0] == "G6-AUTO-18"
    return tt, ghi[0]


def test_g6_chua_khai_la_ban_nhap_chua_do(tmp_path):
    tt, (_, dat, chi_tiet, *_) = _cham(_thu_muc(tmp_path, _meta()))
    assert tt == G6Q._DRAFT and dat is None and ROBME.VERSION in chi_tiet


def test_g6_khai_sai_la_chan(tmp_path):
    tt, (_, dat, _, *chan) = _cham(_thu_muc(tmp_path, _meta(rob_me=[dict(MUC, phan_doan="x")])))
    assert tt == G6Q._DRAFT and dat is False and chan == [True]


def test_g6_khai_du_dat(tmp_path):
    tt, (_, dat, chi_tiet, *_) = _cham(_thu_muc(tmp_path, _meta(rob_me=[MUC])))
    assert tt == "PASS" and dat is True and "1 phép gộp" in chi_tiet


def test_g6_khong_phai_sr_ma_khong_ap_dung(tmp_path):
    tt, (_, dat, chi_tiet, *_) = _cham(_thu_muc(tmp_path, _meta(), thiet_ke="rct"))
    assert tt == "PASS" and dat is True and "không áp dụng" in chi_tiet


def test_g6_tong_quan_pham_vi_khong_ap_dung(tmp_path):
    tt, (_, dat, _, *_) = _cham(_thu_muc(tmp_path, _meta(bien_the="scoping_review")))
    assert tt == "PASS" and dat is True


def test_g6_tieu_chi_duoc_goi_trong_evaluate_study():
    src = (GOC / "tools" / "g6_quality_gate.py").read_text(encoding="utf-8")
    dong = [d.strip() for d in src.splitlines() if not d.strip().startswith("#")]
    assert "trang_thai = _cham_rob_me(thu_muc, add, trang_thai)" in dong


def test_g6_co_so_chuan_co_rob_me():
    assert any(c.get("standard") == ROBME.VERSION and c.get("pmid") == ROBME.PMID and c.get("doi") == ROBME.DOI
               for c in G6Q.STANDARDS_BASIS)


# ── G7: PRISMA 2020 mục 21 ──────────────────────────────────────────────────────────────────────────────────────────
def test_g7_chep_phan_xet_vao_ket_qua(tmp_path):
    _thu_muc(tmp_path, _meta(rob_me=[MUC]))
    khoi = G7._khoi_rob_me_g7(tmp_path)
    assert any(MUC["tong_hop"] in d for d in khoi) and any("PRISMA 2020 mục 21" in d for d in khoi)


def test_g7_chua_khai_de_o_can(tmp_path):
    _thu_muc(tmp_path, _meta())
    assert any("[CẦN" in d and "G6-AUTO-18" in d for d in G7._khoi_rob_me_g7(tmp_path))


def test_g7_khong_ap_dung_thi_rong(tmp_path):
    _thu_muc(tmp_path, _meta(bien_the="umbrella_review"))
    assert G7._khoi_rob_me_g7(tmp_path) == []


def test_g7_generate_manuscript_dat_khoi_vao_ket_qua():
    src = (GOC / "tools" / "run_g7_auto.py").read_text(encoding="utf-8")
    dong = [d.strip() for d in src.splitlines() if not d.strip().startswith("#")]
    assert "*(khoi_rob_me or [])," in dong
    assert 'khoi_rob_me=(_khoi_rob_me_g7(out_dir) if design_code == "sr_ma" else None),' in dong


# ── Giả lập + sổ ────────────────────────────────────────────────────────────────────────────────────────────────────
def test_gia_lap_tong_quan_gop_khai_rob_me_hop_le():
    hs = KBT.ho_so_tron_vong()["tong_quan_gop"]
    assert ROBME.kiem({"gate_params": copy.deepcopy({"G6": hs["G6"]})}) == []


def test_gia_lap_tron_vong_chep_khai_bao_g6():
    src = (GOC / "tools" / "gia_lap_tron_vong.py").read_text(encoding="utf-8")
    assert ('meta["gate_params"]["G6"].update((self.kb.get("ho_so_tron_vong") or {}).get("G6") or {})'
            in [d.strip() for d in src.splitlines()])


def test_so_quy_chuan_va_so_pham_vi():
    so = json.loads((GOC / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))
    muc = next(m for m in so["chuan"] if m.get("ma") == "ROB-ME-2023")
    assert muc["pmid"] == [ROBME.PMID] and muc["ap_dung_cong"] == ["G6"]
    assert muc["phien_ban_trong_ma"] == [{"tep": "tools/rob_me.py", "chuoi": ROBME.VERSION}]
    pv = (GOC / "config" / "pham_vi_loai_nghien_cuu.json").read_text(encoding="utf-8")
    assert '{"ma_so": "ROB-ME-2023", "cong": ["G6"]}' in pv
