"""Cửa vào chung G0–G10 (tools/cua_vao_cong.py, 06/12/2026).

Bác sĩ 06/12/2026: «chuẩn hoá từ dữ liệu đầu vào, có bộ sinh riêng và cửa ra … đúng tiêu chuẩn, chuẩn mực quốc tế của
từng cổng». Đo trên mã sống trước khi vá: `gate_params.G3.alpha = "0,05"` bị run_g3 bỏ và thay bằng mặc định máy;
`G2.registration_date = "15/01/2027"` bị G2 coi là chưa có ngày; `G9.n_authors = "3"` làm run_g9 TypeError; tệp
study_meta có BOM bị `gate_contract.load_study_meta` đọc thành {}. Các test dưới khoá: bộ đọc nhận ra quy ước Việt Nam
và chỉ đúng cách ghi chuẩn (không tự sửa); hợp đồng dùng lại đúng bộ từ vựng của cổng; 11 bộ sinh dừng TRƯỚC mọi bước
ghi (mã 2); approve_gate từ chối ký; run_pipeline báo đúng thông điệp; 34 kịch bản giả lập đúng hợp đồng.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import cua_vao_cong as CV  # noqa: E402
import gate_contract as GC  # noqa: E402


def _loi(ph):
    return [p for p in ph if p.muc == CV.LOI]


def _canh_bao(ph):
    return [p for p in ph if p.muc == CV.CANH_BAO]


def _mot(meta_gp, den_cong=None):
    return CV.kiem_meta({"gate_params": meta_gp}, den_cong)


# ── BỘ ĐỌC ──────────────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("v, ky_vong", [(0.05, 0.05), (1, 1.0), ("0.05", 0.05), (".5", 0.5), ("1e-3", 0.001),
                                        ("-0.2", -0.2)])
def test_doc_so_nhan_cach_ghi_chuan(v, ky_vong):
    assert CV.doc_so(v) == pytest.approx(ky_vong)


@pytest.mark.parametrize("v, de_nghi", [("0,05", "0.05"), ("0,050", "0.050"), ("5%", "0.05"), ("12,5 %", "0.125"),
                                        ("1.000.000", "1000000")])
def test_doc_so_nhan_ra_quy_uoc_viet_va_chi_cach_ghi_chuan(v, de_nghi):
    with pytest.raises(CV.LoiDauVao) as e:
        CV.doc_so(v)
    assert e.value.de_nghi == de_nghi


@pytest.mark.parametrize("v", ["1,000", "12,345", "1,000,000"])
def test_doc_so_dau_phay_nghin_la_mo_ho_khong_doan(v):
    with pytest.raises(CV.LoiDauVao) as e:
        CV.doc_so(v)
    assert "mơ hồ" in e.value.ly_do and e.value.de_nghi == ""


@pytest.mark.parametrize("v", [True, False, float("nan"), float("inf"), "abc", "1.5,2", [], {}])
def test_doc_so_tu_choi_khong_phai_so(v):
    with pytest.raises(CV.LoiDauVao):
        CV.doc_so(v)


def test_doc_nguyen():
    assert CV.doc_nguyen(300) == 300 and CV.doc_nguyen(300.0) == 300 and CV.doc_nguyen("300") == 300
    for v, de_nghi in (("1.200", "1200"), ("1,200", "1200")):
        with pytest.raises(CV.LoiDauVao) as e:
            CV.doc_nguyen(v)
        assert e.value.de_nghi == de_nghi
    for v in (True, 2.5, "2.5", "ba"):
        with pytest.raises(CV.LoiDauVao):
            CV.doc_nguyen(v)


def test_doc_ngay():
    assert CV.doc_ngay("2027-01-15") == "2027-01-15"
    for v, de_nghi in (("15/01/2027", "2027-01-15"), ("5-1-2027", "2027-01-05"), ("15.01.2027", "2027-01-15"),
                       ("2027/01/15", "2027-01-15"), ("2027-01-15T10:00:00", "2027-01-15")):
        with pytest.raises(CV.LoiDauVao) as e:
            CV.doc_ngay(v)
        assert e.value.de_nghi == de_nghi, v
    for v in ("30/02/2027", "2027-02-30", "tháng 1/2027", 20270115):
        with pytest.raises(CV.LoiDauVao):
            CV.doc_ngay(v)


def test_doc_thoi_diem():
    qua_khu = "2026-12-02T17:38:27+07"
    assert CV.doc_thoi_diem(qua_khu).tzinfo is not None
    assert CV.doc_thoi_diem("2026-10-28T08:10:15Z").tzinfo is not None
    tuong_lai = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    with pytest.raises(CV.LoiDauVao) as e:
        CV.doc_thoi_diem(tuong_lai)
    assert "TƯƠNG LAI" in e.value.ly_do
    with pytest.raises(CV.LoiDauVao) as e:
        CV.doc_thoi_diem("06/12/2026 17:38")
    assert e.value.de_nghi.startswith("2026-12-06T17:38:00+07:00")


def test_doc_co_khong():
    assert CV.doc_co_khong(True) is True and CV.doc_co_khong(False) is False
    for v, de_nghi in (("true", "true"), ("có", "true"), ("không", "false"), (1, "true"), (0, "false")):
        with pytest.raises(CV.LoiDauVao) as e:
            CV.doc_co_khong(v)
        assert e.value.de_nghi.startswith(de_nghi), v


# ── HỢP ĐỒNG — dùng lại đúng từ vựng của cổng ──────────────────────────────────────────────────────────────────────

def test_ma_thoat_chan_bang_exit_blocked_cua_hop_dong_cong():
    assert CV.MA_THOAT_CHAN == GC.EXIT_BLOCKED


def test_hop_dong_phu_du_chuoi_g0_g10_va_tu_vung_dung_ham_cua_cong():
    assert tuple(CV.HOP_DONG_VAO) == CV.CONG
    assert CV._chuan_design("Cắt ngang") == "cross_sectional" and CV._chuan_design("quasi") is None
    assert CV._chuan_test_type(" Non-Inferiority ") == "non-inferiority"
    assert CV._chuan_question_type("therapy") == "treatment"
    assert CV._chuan_effect_type("hazard ratio") == "HR" and CV._chuan_effect_type("NI_PROPORTION")
    assert CV._chuan_effect_type("PLS_PATH") and CV._chuan_effect_type("p_test")
    assert CV._chuan_effect_type("beta") is None
    assert CV._chuan_outcome_direction("cao là tốt") == "higher_better"
    assert CV._chuan_matching("Individual") == "ca_the"
    assert CV._chuan_recruitment("NOT_APPLICABLE") and CV._chuan_recruitment("not_applicable") is None
    assert CV._chuan_ni_framework("ema") == "EMA"


def test_meta_sach_khong_phat_hien():
    gp = {"G0": {"question_type": "therapy", "test_type": "superiority", "pico_confirmed": True,
                 "reviewed_at": "2026-12-02T17:38:27+07:00"},
          "G1": {"design": "rct", "design_confirmed": True, "search_last_date": "2027-06-30"},
          "G2": {"recruitment_mode": "PROSPECTIVE_NEW_PARTICIPANTS", "intervention_type": ["drug", "Thuốc"],
                 "registration_date": "2027-01-15", "registration_required": True},
          "G3": {"alpha": 0.05, "power": 0.8, "dropout": 0.1, "effect_size": 0.7, "effect_type": "HR",
                 "confirmed_n": 300, "hypothesis_type": "superiority", "icc": 0.02, "cluster_size": 20},
          "G9": {"n_authors": 3}}
    assert _mot(gp) == []


def test_o_trong_va_o_cho_khong_phai_viec_cua_cua_vao():
    gp = {"G3": {"alpha": None, "power": "", "p0": "[CẦN PI ẤN ĐỊNH]", "icc": "………"}, "G1": {"design": "  "}}
    assert _mot(gp) == []


@pytest.mark.parametrize("cong, truong, gia_tri, chua", [
    ("G3", "alpha", "0,05", "0.05"),
    ("G3", "alpha", 5, "0.05"),
    ("G3", "power", 80, "0.8"),
    ("G3", "dropout", 1.0, ""),
    ("G3", "icc", -0.1, ""),
    ("G3", "sd", 0, ""),
    ("G3", "cluster_size", 1, ""),
    ("G3", "confirmed_n", "1.200", "1200"),
    ("G3", "effect_type", "beta", ""),
    ("G3", "hypothesis_type", "tốt hơn", ""),
    ("G3", "outcome_direction", "tăng", ""),
    ("G3", "ni_regulatory_framework", "BYT", ""),
    ("G0", "question_type", "khảo sát", ""),
    ("G0", "test_type", "hai phía", ""),
    ("G0", "pico_confirmed", "true", "true"),
    ("G0", "reviewed_at", "06/12/2026 17:38", "2026-12-06T17:38:00+07:00"),
    ("G1", "design", "quasi_experimental", ""),
    ("G1", "matching_type", "ghép cặp", ""),
    ("G1", "search_last_date", "30/06/2027", "2027-06-30"),
    ("G2", "recruitment_mode", "retrospective_secondary_data", "RETROSPECTIVE_SECONDARY_DATA"),
    ("G2", "registration_date", "15/01/2027", "2027-01-15"),
    ("G2", "icf_waiver_requested", "không", "false"),
    ("G4", "epv_vif_reviewed", 1, "true"),
    ("G7", "manuscript_reviewed_confirmed", "có", "true"),
    ("G8", "ipd_sharing", "no", "false"),
    ("G9", "n_authors", "ba", ""),
    ("G9", "n_authors", 0, ""),
])
def test_moi_truong_sai_la_loi_kem_cach_ghi_chuan(cong, truong, gia_tri, chua):
    loi = _loi(_mot({cong: {truong: gia_tri}}))
    assert len(loi) == 1 and loi[0].truong == f"gate_params.{cong}.{truong}", loi
    assert chua in loi[0].de_nghi


def test_so_dang_chuoi_chuan_chi_canh_bao_vi_bo_sinh_van_doc_duoc():
    ph = _mot({"G3": {"power": "0.8", "confirmed_n": "300"}})
    assert _loi(ph) == [] and len(_canh_bao(ph)) == 2


def test_loai_can_thiep_la_chi_canh_bao_giong_run_g2():
    ph = _mot({"G2": {"intervention_type": "other"}})
    assert _loi(ph) == [] and len(_canh_bao(ph)) == 1


@pytest.mark.parametrize("loai, gia_tri", [("HR", -0.7), ("OR", 0), ("AUC", 1.2), ("AUC", 0)])
def test_hieu_ung_ngoai_mien_toan_hoc_cua_loai(loai, gia_tri):
    loi = _loi(_mot({"G3": {"effect_type": loai, "effect_size": gia_tri}}))
    assert [p.truong for p in loi] == ["gate_params.G3.effect_size"]


def test_hieu_ung_hieu_so_khong_bi_chan_dau():
    assert _mot({"G3": {"effect_type": "MD", "effect_size": -4}}) == []


def test_ten_khoi_sai_chu_hoa_va_khoi_khong_phai_doi_tuong():
    loi = _loi(_mot({"g3": {"alpha": 0.05}, "G1": ["rct"]}))
    assert {p.truong for p in loi} == {"gate_params['g3']", "gate_params.G1"}
    assert _loi(CV.kiem_meta({"gate_params": ["G0"]}))


def test_pham_vi_den_cong_chi_kiem_g0_den_cong_dang_sinh():
    gp = {"G3": {"alpha": "0,05"}, "G7": {"manuscript_reviewed_confirmed": "có"}}
    assert {p.cong for p in _loi(_mot(gp, "G3"))} == {"G3"}
    assert {p.cong for p in _loi(_mot(gp, "G7"))} == {"G3", "G7"}
    assert _mot(gp, "GATE_A") == []


def test_chuoi_nfd_chi_canh_bao():
    import unicodedata
    ph = _mot({"G1": {"setting": unicodedata.normalize("NFD", "Phòng khám ngoại trú")}})
    assert _loi(ph) == [] and len(_canh_bao(ph)) == 1


# ── NẠP study_meta NGHIÊM ───────────────────────────────────────────────────────────────────────────────────────────

def test_bom_va_json_hong_la_loi_con_load_study_meta_tra_rong(tmp_path):
    (tmp_path / "study_meta.json").write_bytes(b"\xef\xbb\xbf" + json.dumps({"gate_params": {}}).encode())
    assert GC.load_study_meta(tmp_path) == {}
    bom = _loi(CV.kiem_thu_muc(tmp_path))
    # Phát hiện BOM RIÊNG (kèm cách ghi chuẩn) — không phải lỗi cú pháp chung mà json.loads cũng nêu chữ «BOM».
    assert len(bom) == 1 and bom[0].gia_tri == "BOM" and bom[0].de_nghi == "lưu lại dạng UTF-8 KHÔNG BOM"
    assert "Notepad" in bom[0].ly_do and "cú pháp JSON" not in bom[0].ly_do
    (tmp_path / "study_meta.json").write_text('{"gate_params": {"G3": {"alpha": 0.05,}}}',
        encoding="utf-8", newline="\n")
    assert GC.load_study_meta(tmp_path) == {}
    assert "cú pháp JSON" in _loi(CV.kiem_thu_muc(tmp_path))[0].ly_do


def test_khong_co_study_meta_la_de_tai_moi(tmp_path):
    assert CV.kiem_thu_muc(tmp_path) == []


def test_chan_neu_loi_thoat_ma_2_va_dong_tom_tat_cuoi(tmp_path, capsys):
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G3": {"alpha": "0,05"}}}),
                                              encoding="utf-8", newline="\n")
    with pytest.raises(SystemExit) as e:
        CV.chan_neu_loi(tmp_path, "G3")
    assert e.value.code == 2
    dong = capsys.readouterr().out.strip().splitlines()
    assert dong[-1].startswith(CV.DAU_CUA_VAO + " G3") and any("0.05" in x for x in dong)


def test_chan_neu_loi_chi_canh_bao_thi_cho_chay(tmp_path, capsys):
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G3": {"power": "0.8"}}}),
                                              encoding="utf-8", newline="\n")
    assert len(CV.chan_neu_loi(tmp_path, "G3")) == 1
    assert CV.DAU_CUA_VAO not in capsys.readouterr().out


def test_cli_kiem_va_hop_dong(tmp_path, capsys):
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G2": {"registration_date": "1/2/2027"}}}),
                                              encoding="utf-8", newline="\n")
    assert CV.main(["kiem", "--out-dir", str(tmp_path), "--json"]) == 1
    kq = json.loads(capsys.readouterr().out)
    assert kq["co_loi"] and kq["phat_hien"][0]["de_nghi"] == "2027-02-01"
    assert CV.main(["kiem", "--out-dir", str(tmp_path / "khong-co")]) == 2
    assert CV.main(["hop-dong", "--json"]) == 0
    bang = json.loads(capsys.readouterr().out)
    assert bang["G3"]["truong"]["alpha"]["mien"] == "> 0 và ≤ 0.5" and bang["G5"]["cua_vao_chuyen_biet"]


# ── NỐI DÂY ─────────────────────────────────────────────────────────────────────────────────────────────────────────

BO_SINH = {"G0": "run_g0_auto.py", "G1": "run_g1_auto.py", "G2": "run_g2_auto.py", "G3": "run_g3_auto.py",
           "G4": "run_g4_auto.py", "G5": "run_g5_auto.py", "G6": "run_g6_auto.py", "G7": "run_g7_auto.py",
           "G8": "run_g8_auto.py", "G9": "run_g9_auto.py", "G10": "run_g10_assemble.py"}
_GHI_RE = re.compile(r"\.(mkdir|write_text|write_bytes)\(|\bopen\([^)]*[\"'][wa]")


@pytest.mark.parametrize("cong", list(BO_SINH))
def test_moi_bo_sinh_goi_cua_vao_trong_main_truoc_moi_buoc_ghi(cong):
    """Lời gọi phải nằm trong `main()` cấp đỉnh (không phải main trong chuỗi mẫu), đúng mã cổng, và đứng TRƯỚC dòng
    ghi đầu tiên của main (mkdir/write_text/open ghi) — đầu vào sai thì không được ghi gì."""
    tep = TOOLS / BO_SINH[cong]
    src = tep.read_text(encoding="utf-8")
    mains = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "main"]
    assert len(mains) == 1
    goi = [n for n in ast.walk(mains[0]) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "chan_neu_loi"
           and isinstance(n.func.value, ast.Name) and n.func.value.id == "CV"]
    assert len(goi) == 1 and ast.literal_eval(goi[0].args[1]) == cong
    dong = src.splitlines()
    ghi_dau = next((i + 1 for i in range(mains[0].lineno - 1, mains[0].end_lineno)
                    if _GHI_RE.search(dong[i]) and not dong[i].lstrip().startswith("#")), None)
    assert ghi_dau is None or goi[0].lineno < ghi_dau, (goi[0].lineno, ghi_dau)


def test_run_g3_that_dung_truoc_khi_ghi_khi_alpha_phay(tmp_path, monkeypatch, capsys):
    """Chạy THẬT run_g3_auto.main() (BASE tạm): alpha «0,05» ⇒ mã 2, có thông điệp cửa vào, KHÔNG ghi checkpoint
    (trước bản vá: alpha PI ghim bị thay bằng mặc định máy rồi vẫn sinh G3)."""
    import run_g3_auto as R3
    out = tmp_path / "exports" / "cv-g3"
    out.mkdir(parents=True)
    (out / "study_meta.json").write_text(json.dumps({"gate_params": {"G3": {"alpha": "0,05"}}}),
        encoding="utf-8", newline="\n")
    monkeypatch.setattr(R3, "BASE", tmp_path)
    monkeypatch.setattr(sys, "argv", ["run_g3_auto.py", "--study", "cv-g3", "--effect-size", "0.7",
                                      "--effect-type", "HR"])
    with pytest.raises(SystemExit) as e:
        R3.main()
    assert e.value.code == 2
    assert CV.DAU_CUA_VAO in capsys.readouterr().out
    assert not (out / "G3_checkpoint.json").exists()


def test_run_g9_that_dung_khi_n_authors_chuoi(tmp_path, monkeypatch, capsys):
    import run_g9_auto as R9
    out = tmp_path / "exports" / "cv-g9"
    out.mkdir(parents=True)
    (out / "study_meta.json").write_text(json.dumps({"gate_params": {"G9": {"n_authors": "ba"}}}),
        encoding="utf-8", newline="\n")
    monkeypatch.setattr(R9, "_REPO_ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["run_g9_auto.py", "--study", "cv-g9"])
    with pytest.raises(SystemExit) as e:
        R9.main()
    assert e.value.code == 2 and CV.DAU_CUA_VAO in capsys.readouterr().out


def test_approve_gate_tu_choi_ky_khi_dau_vao_sai(tmp_path, capsys):
    import approve_gate as AG
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G2": {"registration_date": "15/01/2027"}}}),
                                              encoding="utf-8", newline="\n")
    ns = argparse.Namespace(decision="APPROVED", gate="G3", study="cv")
    assert AG._chot_cua_vao(ns, tmp_path) == 1
    out = capsys.readouterr().out
    assert "TỪ CHỐI ký G3" in out and "2027-01-15" in out
    assert AG._chot_cua_vao(argparse.Namespace(decision="REJECTED", gate="G3", study="cv"), tmp_path) == 0
    assert AG._chot_cua_vao(argparse.Namespace(decision="APPROVED", gate="G1", study="cv"), tmp_path) == 0
    assert AG._chot_cua_vao(argparse.Namespace(decision="APPROVED", gate="GATE_A", study="cv"), tmp_path) == 0


def test_approve_gate_goi_chot_cua_vao_trong_luong_ky():
    src = (TOOLS / "approve_gate.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "_ky")
    ten = [n.func.id for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    assert "_chot_cua_vao" in ten


def test_run_pipeline_lay_thong_diep_cua_vao_thay_needs_input_cu(tmp_path, monkeypatch):
    import run_pipeline as RP
    out = tmp_path / "exports" / "cv"
    out.mkdir(parents=True)
    (out / "G3_checkpoint.json").write_text(json.dumps({"needs_input": {
        "blocked": True, "human_message": "THÔNG ĐIỆP CŨ", "command": "x", "must_not_fabricate": []}}),
        encoding="utf-8", newline="\n")
    tom_tat = f"{CV.DAU_CUA_VAO} G3: 1 lỗi đầu vào (đầu tiên: gate_params.G3.alpha)"
    monkeypatch.setattr(RP, "_run_gate_once", lambda cmd, od: {"exit_code": 2, "stdout_tail": tom_tat,
                                                               "stderr_tail": ""})
    kq = RP.run_gate_with_healing("G3", "cv", out, None, {}, 3, cmd=["x"])
    assert kq["status"] == "blocked_missing_input" and kq["attempts"] == 1 and kq["detail"] == tom_tat


# ── KỊCH BẢN GIẢ LẬP ĐÚNG HỢP ĐỒNG ──────────────────────────────────────────────────────────────────────────────────

def _gp_kich_ban(v):
    gp = {}
    for nhom in ("pi", "xac_nhan"):
        for g, b in (v.get(nhom) or {}).items():
            if isinstance(b, dict):
                gp.setdefault(g, {}).update(b)
    for k, b in (v.get("ho_so_tron_vong") or {}).items():
        m = re.search(r"G(\d+)$", k)
        if isinstance(b, dict) and m and not k.startswith("ky_"):
            gp.setdefault("G" + m.group(1), {}).update(b)
    return gp


def test_moi_kich_ban_gia_lap_dung_hop_dong_vao():
    import gia_lap_tron_vong as TV
    kb = {**TV.GL.KICH_BAN, **TV._kich_ban_kho()}
    assert len(kb) >= 34
    loi = {ma: [p.dong() for p in _loi(_mot(_gp_kich_ban(v)))] for ma, v in kb.items()}
    assert {ma: x for ma, x in loi.items() if x} == {}
