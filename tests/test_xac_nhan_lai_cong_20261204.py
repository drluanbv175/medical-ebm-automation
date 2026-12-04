"""Gói ký xác nhận lại cổng (G0/G1/G3/G4) sau khi nội dung đã chốt bị sửa — 04/12/2026.

Ca thật: CAPA-20261203-01 (BTM) bổ sung R10–R13 vào sổ rủi ro G1 ⇒ G1-HUMAN-08 về REVIEW (dấu bf5ea4ffe3612398 →
01bae922182beffc); governor chỉ ghi «👤 chờ người [PI]», người ký phải gõ tay chuỗi hex vào study_meta.json.
Phần lớn test dùng bộ chấm GIẢ (cùng luật `cong_song.xac_nhan_gan_noi_dung`) để kiểm luồng ghi, hoàn nguyên, rào
terminal; một test chạy bộ chấm G1 THẬT trên bản sao tạm của đề tài BTM.
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import cong_song as CS  # noqa: E402
import xac_nhan_lai_cong as XNL  # noqa: E402

STUDY = "PYTEST-xac-nhan-lai"
KHOA_XN = {"reviewed_by_role", "reviewed_at", "dau_van_tay_chot"}


def _dau(meta: dict) -> str:
    g1 = {k: v for k, v in meta["gate_params"]["G1"].items() if k not in KHOA_XN}
    return hashlib.sha256(json.dumps(g1, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def _bo_cham_gia(pass_chi_o_ban_sao: bool = False, lech_dau: bool = False):
    """Bộ chấm giả cho G1 — cùng luật gắn dấu với bộ chấm thật."""
    goi_ghi: list = []

    def evaluate_study(study, out_dir, *, write=True, repo_root=None):
        out_dir = Path(out_dir)
        meta = json.loads((out_dir / "study_meta.json").read_text(encoding="utf-8"))
        g1 = meta["gate_params"]["G1"]
        dau = _dau(meta)
        xn_ok, ly_do = CS.xac_nhan_gan_noi_dung(
            {"reviewed_at": g1.get("reviewed_at"), "dau_van_tay": g1.get("dau_van_tay_chot")}, dau)
        ok = g1.get("reviewed_by_role") in {"chủ nhiệm", "PI"} and xn_ok
        if pass_chi_o_ban_sao and "xac-nhan-lai-" not in str(out_dir):
            ok = False  # mô phỏng: bản sao tạm dự kiến PASS nhưng tệp thật vẫn chưa PASS
        if write:
            goi_ghi.append(str(out_dir))
        dau_hanh_dong = ("f" * 16) if lech_dau else dau
        return {
            "status": "PASS" if ok else "DRAFT_READY_NEEDS_HUMAN_REVIEW",
            "dau_van_tay_hien_tai": dau,
            "human_criteria": [{
                "id": "G1-HUMAN-08", "label": "xác nhận gắn đúng nội dung", "status": "PASS" if ok else "REVIEW",
                "evidence": f"reviewed_by_role={g1.get('reviewed_by_role') or 'thiếu'}; {ly_do}",
                "action": f'Ghi reviewed_at và dau_van_tay_chot="{dau_hanh_dong}"',
            }],
            "artifact_manifest": {"A2": {"path": f"exports/{study}/G1_A2.md", "sha256": "ab" * 32}},
        }

    mod = types.SimpleNamespace(evaluate_study=evaluate_study)
    return (lambda gate: mod), goi_ghi


def _de_tai(tmp_path: Path, *, role="chủ nhiệm", dau_cu="bf5ea4ffe3612398") -> Path:
    out = tmp_path / "exports" / STUDY
    out.mkdir(parents=True)
    meta = {"title": "Đề tài giả", "gate_params": {"G1": {
        "risk_register": [{"id": "R1"}, {"id": "R10"}], "reviewed_by_role": role,
        "reviewed_at": "2026-12-02T17:38:27+07:00", "dau_van_tay_chot": dau_cu}, "G2": {"x": 1}}}
    if role is None:
        del meta["gate_params"]["G1"]["reviewed_by_role"]
    (out / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                                         newline="\n")
    return out


def test_xem_goi_dau_cu_san_sang_va_khong_ghi_tep_that(tmp_path):
    out = _de_tai(tmp_path)
    goc = (out / "study_meta.json").read_bytes()
    nap, goi_ghi = _bo_cham_gia()
    goi = XNL.dung_goi(STUDY, "G1", tmp_path, nap=nap)
    meta = json.loads(goc)
    assert goi["trang_thai"] == "REVIEW" and goi["san_sang"] is True and goi["du_kien"] == "PASS"
    assert goi["dau_cu"] == "bf5ea4ffe3612398" and goi["dau_moi"] == _dau(meta)
    assert goi["tai_lieu"] and goi["tai_lieu"][0]["sha256"] == "ab" * 32
    assert (out / "study_meta.json").read_bytes() == goc, "chế độ xem không được ghi tệp thật"
    assert not goi_ghi, "chế độ xem không được ghi báo cáo chất lượng"
    assert not (out / XNL.TEP_BIEN_NHAN).exists()


def test_xem_thieu_vai_khong_phai_viec_xac_nhan_lai(tmp_path):
    _de_tai(tmp_path, role=None)
    nap, _ = _bo_cham_gia()
    goi = XNL.dung_goi(STUDY, "G1", tmp_path, nap=nap)
    assert goi["san_sang"] is False and goi["du_kien"] == "REVIEW"
    assert "CHƯA phải việc xác nhận lại" in goi["ket_luan"]


def test_tieu_chi_da_pass_khong_moi_ky(tmp_path):
    out = _de_tai(tmp_path)
    meta = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    _de_tai(tmp_path / "b", dau_cu=_dau(meta))
    nap, _ = _bo_cham_gia()
    goi = XNL.dung_goi(STUDY, "G1", tmp_path / "b", nap=nap)
    assert goi["trang_thai"] == "PASS" and goi["san_sang"] is False


def test_go_dong_y_ghi_dung_hai_truong_va_bien_nhan(tmp_path):
    out = _de_tai(tmp_path)
    truoc = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    nap, goi_ghi = _bo_cham_gia()
    rc = XNL.xac_nhan(STUDY, "G1", tmp_path, nhap=lambda _: "DONG-Y", nap=nap)
    sau = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    assert rc == 0
    g1_truoc, g1_sau = truoc["gate_params"]["G1"], sau["gate_params"]["G1"]
    assert g1_sau["dau_van_tay_chot"] == _dau(truoc)
    assert CS.iso_khong_tuong_lai(g1_sau["reviewed_at"]) and g1_sau["reviewed_at"] != g1_truoc["reviewed_at"]
    # Chỉ hai trường đổi; thứ tự khoá, vai, nội dung và cổng khác giữ nguyên.
    assert {k: v for k, v in g1_sau.items() if k not in {"reviewed_at", "dau_van_tay_chot"}} == \
        {k: v for k, v in g1_truoc.items() if k not in {"reviewed_at", "dau_van_tay_chot"}}
    assert list(g1_sau) == list(g1_truoc) and sau["gate_params"]["G2"] == truoc["gate_params"]["G2"]
    assert (out / "study_meta.json").read_text(encoding="utf-8").endswith("}\n")
    assert goi_ghi == [str(out)], "PASS ⇒ ghi lại báo cáo chất lượng đúng một lần, trên thư mục thật"
    dong = (out / XNL.TEP_BIEN_NHAN).read_text(encoding="utf-8").splitlines()
    bn = json.loads(dong[-1])
    assert len(dong) == 1 and bn["dau_cu"] == "bf5ea4ffe3612398" and bn["dau_moi"] == _dau(truoc)
    assert bn["tieu_chi"] == "G1-HUMAN-08" and bn["thoi_diem"] == g1_sau["reviewed_at"]


@pytest.mark.parametrize("tra_loi", ["dong y", "DONG Y", "", "dong-y", "DONG-Y nhưng"])
def test_khong_go_dung_dong_y_khong_ghi(tmp_path, tra_loi):
    out = _de_tai(tmp_path)
    goc = (out / "study_meta.json").read_bytes()
    nap, goi_ghi = _bo_cham_gia()
    assert XNL.xac_nhan(STUDY, "G1", tmp_path, nhap=lambda _: tra_loi, nap=nap) == 1
    assert (out / "study_meta.json").read_bytes() == goc and not goi_ghi
    assert not (out / XNL.TEP_BIEN_NHAN).exists()


def test_cham_lai_tep_that_chua_pass_thi_hoan_nguyen(tmp_path):
    out = _de_tai(tmp_path)
    goc = (out / "study_meta.json").read_bytes()
    nap, goi_ghi = _bo_cham_gia(pass_chi_o_ban_sao=True)
    assert XNL.xac_nhan(STUDY, "G1", tmp_path, nhap=lambda _: "DONG-Y", nap=nap) == 1
    assert (out / "study_meta.json").read_bytes() == goc, "phải hoàn nguyên nguyên byte"
    assert not goi_ghi and not (out / XNL.TEP_BIEN_NHAN).exists()


def test_hai_nguon_dau_lech_la_khong_do_duoc(tmp_path):
    _de_tai(tmp_path)
    nap, _ = _bo_cham_gia(lech_dau=True)
    with pytest.raises(XNL.KhongDoDuoc):
        XNL.dung_goi(STUDY, "G1", tmp_path, nap=nap)


def test_main_xac_nhan_khong_co_terminal_bi_tu_choi(tmp_path, monkeypatch):
    out = _de_tai(tmp_path)
    goc = (out / "study_meta.json").read_bytes()
    nap, _ = _bo_cham_gia()
    monkeypatch.setattr(XNL, "_nap_bo_cham", nap)
    monkeypatch.setattr(sys, "stdin", io.StringIO("DONG-Y\n"))
    rc = XNL.main(["--study", STUDY, "--gate", "G1", "--xac-nhan", "--goc", str(tmp_path)])
    assert rc == 3 and (out / "study_meta.json").read_bytes() == goc


def test_main_xem_ma_thoat(tmp_path, monkeypatch, capsys):
    _de_tai(tmp_path)
    nap, _ = _bo_cham_gia()
    monkeypatch.setattr(XNL, "_nap_bo_cham", nap)
    assert XNL.main(["--study", STUDY, "--gate", "g1", "--goc", str(tmp_path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["san_sang"] is True
    _de_tai(tmp_path / "b", role=None)
    assert XNL.main(["--study", STUDY, "--gate", "G1", "--goc", str(tmp_path / "b")]) == 1
    assert XNL.main(["--study", "khong-co", "--gate", "G1", "--goc", str(tmp_path)]) == 2
    assert XNL.main(["--study", STUDY, "--gate", "G2", "--goc", str(tmp_path)]) == 3


def test_bang_cong_khop_bo_cham_that():
    """Mỗi cổng hỗ trợ: bộ chấm có evaluate_study và phát đúng mã tiêu chí gắn dấu trên gate_params.GN."""
    for gate, (mod_ten, ma, _vai) in XNL.CONG_HO_TRO.items():
        nguon = (ROOT / "tools" / f"{mod_ten}.py").read_text(encoding="utf-8")
        assert f'"{ma}"' in nguon, f"{mod_ten} không phát {ma}"
        assert "xac_nhan_gan_noi_dung(" in nguon and "dau_van_tay_chot" in nguon
        assert callable(getattr(XNL._nap_bo_cham(gate), "evaluate_study", None))


def test_governor_tro_viec_xac_nhan_lai_toi_goi_ky():
    import governor_nghien_cuu as GOV

    mac_dinh = "python3 tools/hoi_dong_cong.py trach-nhiem --study X --gate G1"
    assert GOV._lenh_cho_nguoi("X", "G1", {"id": "G1-HUMAN-08"}, mac_dinh) == XNL.lenh_xem("X", "G1")
    assert GOV._lenh_cho_nguoi("X", "G4", {"id": "G4-HUMAN-08"}, mac_dinh) == XNL.lenh_xem("X", "G4")
    # Tiêu chí người khác, hoặc mã tiêu chí không thuộc đúng cổng ⇒ giữ lệnh mặc định.
    assert GOV._lenh_cho_nguoi("X", "G1", {"id": "G1-HUMAN-06"}, mac_dinh) == mac_dinh
    assert GOV._lenh_cho_nguoi("X", "G3", {"id": "G1-HUMAN-08"}, mac_dinh) == mac_dinh
    assert GOV._lenh_cho_nguoi("X", "G2", {"id": "G2-HUMAN-01"}, mac_dinh) == mac_dinh


BTM = ROOT / "exports" / "btm-dtd2-ngoai-tru-BVQY175"


@pytest.mark.skipif(not (BTM / "G1_checkpoint.json").exists(), reason="không có đề tài BTM trong cây này")
def test_bo_cham_g1_that_tren_ban_sao_btm(tmp_path):
    """Bộ chấm G1 THẬT: dấu cũ ⇒ REVIEW; gói tính đúng dấu hiện tại; xác nhận ⇒ PASS; nội dung không đổi."""
    dich = tmp_path / "exports" / BTM.name
    shutil.copytree(BTM, dich, ignore=shutil.ignore_patterns("*.pdf", "*.docx", "*.xlsx"))
    p = dich / "study_meta.json"
    meta = json.loads(p.read_text(encoding="utf-8"))
    meta["gate_params"]["G1"]["dau_van_tay_chot"] = "0000000000000000"
    meta["gate_params"]["G1"]["reviewed_by_role"] = "chủ nhiệm"
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    goi = XNL.dung_goi(BTM.name, "G1", tmp_path)
    assert goi["trang_thai"] == "REVIEW" and goi["dau_cu"] == "0000000000000000"
    assert goi["du_kien"] == "PASS" and goi["san_sang"] is True
    rc = XNL.xac_nhan(BTM.name, "G1", tmp_path, nhap=lambda _: "DONG-Y")
    sau = json.loads(p.read_text(encoding="utf-8"))
    assert rc == 0 and sau["gate_params"]["G1"]["dau_van_tay_chot"] == goi["dau_moi"]
    assert XNL.dung_goi(BTM.name, "G1", tmp_path)["trang_thai"] == "PASS"
    sau["gate_params"]["G1"].pop("reviewed_at"), meta["gate_params"]["G1"].pop("reviewed_at")
    sau["gate_params"]["G1"].pop("dau_van_tay_chot"), meta["gate_params"]["G1"].pop("dau_van_tay_chot")
    assert sau == meta, "ngoài hai trường xác nhận, study_meta không được đổi"
