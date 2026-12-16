# -*- coding: utf-8 -*-
"""Giải trình sổ cái phê duyệt (16/12/2026) — bộ sinh + chốt fail-closed (`tools/giai_trinh_so_cai.py`).

Dựng một sổ cái KÝ THẬT (khoá giả của conftest, chuỗi băm + niêm phong như approve_gate) trong một kho git tạm, mô
phỏng đúng kiểu sổ cái C1a đo 16/12: G4/G10 ký khi G2 chưa ký, G10 thu hồi rồi ký lại, rồi SAP + checkpoint G10 sửa
sau khi ký. Kiểm: đo đúng từng bản ghi và lý do, truy được commit nội dung đã ký, mô phỏng «sống lại», chốt đỏ khi gói
thiếu/lệch giải trình, xanh khi đủ, tiền tố sổ cái không gây vòng ký lại, không áp dụng cho đề tài chưa có sổ cái/giả
lập, bản nộp Hội đồng Đạo đức không dấu vết máy. Không chạm ~/.ebm-secrets. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import g4_quality_gate as G4Q  # noqa: E402
import g10_quality_gate as G10Q  # noqa: E402
import gate_contract as GC  # noqa: E402
import giai_trinh_so_cai as GT  # noqa: E402

STUDY = "de-tai-that-giai-trinh-gt"


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                    *args], cwd=root, check=True, capture_output=True)


class SoCai:
    """Sổ cái thử: mỗi lần `ky` ghi một bản ghi đúng như approve_gate (prev_hash + chữ ký + niêm phong lại)."""

    def __init__(self, root: Path, study: str = STUDY, meta: dict | None = None) -> None:
        self.root, self.study = root, study
        self.d = root / "exports" / study
        self.d.mkdir(parents=True)
        (self.d / "study_meta.json").write_text(json.dumps(meta or {"title": "Đề tài thử"}), encoding="utf-8",
                                                newline="\n")
        self.ban_ghi: list[dict] = []
        self.sap = self.d / G4Q.sap_artifact_name(study)
        self.g10 = self.d / G10Q.CHECKPOINT_JSON
        self.g2 = self.d / f"G2_A3_ETHICS_PACKAGE_{study}.md"
        _git(root, "init", "-q")

    def viet(self, tep: Path, noi_dung: str, *, commit: bool = True) -> None:
        tep.write_text(noi_dung, encoding="utf-8", newline="\n")
        if commit:
            _git(self.root, "add", "-f", str(tep.relative_to(self.root)))
            _git(self.root, "commit", "-q", "-m", f"ghi {tep.name}")

    def ky(self, gate: str, decision: str, role: str, ts: str, tep: Path) -> dict:
        ev = hashlib.sha256(tep.read_bytes()).hexdigest()
        prev = GC.chain_prev_hash(self.ban_ghi[-1] if self.ban_ghi else None)
        ref = f"{role}-01"
        sig = GC.sign_approval(gate, self.study, ev, ts, reviewer_role=role, reviewer_ref=ref, decision=decision,
                               is_synthetic=False, prev_hash=prev)
        assert sig, "conftest phải cấp khoá giả"
        rec = {"approval_id": secrets.token_hex(8), "gate_id": gate, "decision": decision, "is_synthetic": False,
               "reviewer_role": role, "reviewer_identity_reference": ref, "evidence_hash": ev, "timestamp_utc": ts,
               "prev_hash": prev, "scope": f"Duyệt {gate}", "approver_signature": sig}
        self.ban_ghi.append(rec)
        (self.d / "approval_ledger.json").write_text(json.dumps(self.ban_ghi, ensure_ascii=False, indent=2),
                                                     encoding="utf-8", newline="\n")
        assert GC.write_ledger_seal(self.study, self.ban_ghi, repo_root=self.root)
        return rec


def _kieu_c1a(tmp_path: Path) -> SoCai:
    """Sổ cái kiểu C1a: 6 bản ghi G4/G10 trước G2, rồi SAP + checkpoint G10 sửa sau khi ký."""
    s = SoCai(tmp_path)
    s.viet(s.sap, "# SAP v1\n")
    s.viet(s.g10, '{"v": 1}\n')
    s.ky("G4", "APPROVED", "STATISTICIAN", "2026-10-17T10:06:00+00:00", s.sap)
    s.ky("G10", "APPROVED", "PI", "2026-10-17T10:08:00+00:00", s.g10)
    s.ky("G10", "REJECTED", "PI", "2026-10-17T10:25:00+00:00", s.g10)
    s.viet(s.g10, '{"v": 2}\n')
    s.ky("G10", "APPROVED", "PI", "2026-10-28T12:19:00+00:00", s.g10)
    s.viet(s.sap, "# SAP v2\n")
    s.ky("G4", "APPROVED", "STATISTICIAN", "2026-11-18T21:08:00+00:00", s.sap)
    s.viet(s.sap, "# SAP v3 — sửa sau khi ký\n")
    s.viet(s.g10, '{"v": 3}\n')
    return s


def _theo_id(kq: dict) -> dict:
    return {m["approval_id"]: m for m in kq["ban_ghi"]}


def test_do_kieu_c1a_moi_ban_ghi_va_ly_do(tmp_path):
    s = _kieu_c1a(tmp_path)
    kq = GT.do(STUDY, tmp_path)
    assert kq["ap_dung"] and kq["do_duoc"], kq["ly_do_khong_do_duoc"]
    assert kq["chuoi"]["ok"] and kq["niem_phong"]["ok"]
    assert kq["so_ban_ghi"] == 5 and kq["dau_chuoi"] == GC.chain_prev_hash(s.ban_ghi[-1])
    assert kq["can_giai_trinh"] == [r["approval_id"] for r in s.ban_ghi], "mọi bản ghi đều phải giải trình"
    m = _theo_id(kq)
    g4_1, g10_1, g10_tu_choi, g10_2, g4_2 = (m[r["approval_id"]] for r in s.ban_ghi)
    ma = {k: {x["ma"] for x in v["ly_do"]} for k, v in m.items()}
    assert ma[g4_1["approval_id"]] == {"BI_THAY_THE", "KY_NGOAI_THU_TU"}
    assert ma[g10_tu_choi["approval_id"]] == {"BI_THAY_THE"}, "thu hồi không xét thứ tự"
    assert ma[g4_2["approval_id"]] == {"NOI_DUNG_DA_DOI", "KY_NGOAI_THU_TU"}
    assert ma[g10_2["approval_id"]] == {"NOI_DUNG_DA_DOI", "KY_NGOAI_THU_TU"}
    assert g4_1["cong_cung_truoc_chua_duyet"] == ["G2"]
    assert g10_1["cong_cung_truoc_chua_duyet"] == ["G2", "G5", "G8", "G9"], "G4 đã duyệt trước G10 nên không thiếu"
    assert all(x["truoc_moc_chot"] for x in m.values())
    assert {x["hieu_luc"] for x in m.values()} == {GT.HET_HIEU_LUC}
    # truy nội dung đã ký: mỗi bản ghi trỏ đúng commit mang đúng băm
    for r in s.ban_ghi:
        assert m[r["approval_id"]]["noi_dung_ky_git"], r["gate_id"]
    # bản ghi có thẩm quyền trùng bộ đọc chuẩn
    for g in ("G4", "G10"):
        auth = GC._latest_authoritative_record(s.ban_ghi, g, STUDY, tmp_path)
        assert [k for k, v in m.items() if v["la_quyet_dinh_hien_hanh"] and v["gate_id"] == g] == [auth["approval_id"]]
    # «chữ ký ngủ»: hai bản ghi mới nhất sống lại nếu tài liệu quay về bản đã ký
    assert sorted(kq["song_lai"]) == sorted([g4_2["approval_id"], g10_2["approval_id"]])
    assert g4_1["song_lai_neu_khoi_phuc"] is False


def test_song_lai_do_bang_bo_doc_chuan(tmp_path):
    s = _kieu_c1a(tmp_path)
    assert GC.ledger_approved("G4", STUDY, s.sap, repo_root=tmp_path) is False
    s.viet(s.sap, "# SAP v2\n", commit=False)  # quay về đúng bản đã ký
    assert GC.ledger_approved("G4", STUDY, s.sap, repo_root=tmp_path) is True, "mô phỏng phải khớp thực tế"


def test_kiem_do_khi_thieu_xanh_khi_du(tmp_path):
    _kieu_c1a(tmp_path)
    kq0 = GT.kiem(STUDY, tmp_path)
    assert kq0["ma_thoat"] == 1 and any("chưa lập bản ghi giải trình" in x for x in kq0["loi_theo"]["json"])
    kq = GT.ghi(STUDY, tmp_path)
    assert (tmp_path / "exports" / STUDY / GT.TEN_JSON.format(study=STUDY)).is_file()
    assert GT.kiem(STUDY, tmp_path)["ma_thoat"] == 0
    goi = tmp_path / "exports" / STUDY / f"GOI_QUYET_DINH_{STUDY}.md"
    goi.write_text("# Gói quyết định\n\n## Mục khác\n\nnội dung\n", encoding="utf-8", newline="\n")
    r = GT.kiem(STUDY, tmp_path)
    assert r["ma_thoat"] == 1 and any("THIẾU mục giải trình" in x for x in r["loi_theo"]["g10"]), r
    goi.write_text("# Gói quyết định\n\n" + GT.khoi_md(kq) + "\n## Căn cứ pháp lý\n", encoding="utf-8", newline="\n")
    assert GT.kiem(STUDY, tmp_path)["ma_thoat"] == 0
    # bỏ sót một bản ghi ⇒ đỏ, nêu đúng mã
    bo = kq["can_giai_trinh"][2]
    van = "\n".join(d for d in goi.read_text(encoding="utf-8").splitlines() if bo not in d)
    goi.write_text(van, encoding="utf-8", newline="\n")
    r = GT.kiem(STUDY, tmp_path)
    assert r["ma_thoat"] == 1 and any("bỏ sót 1" in x and bo in x for x in r["loi"]), r["loi"]


def test_dau_chuoi_lech_thi_do(tmp_path):
    _kieu_c1a(tmp_path)
    kq = GT.ghi(STUDY, tmp_path)
    goi = tmp_path / "exports" / STUDY / f"GOI_QUYET_DINH_{STUDY}.md"
    khoi = GT.khoi_md(kq).replace(kq["dau_chuoi"][:16], "0" * 16)
    goi.write_text(khoi, encoding="utf-8", newline="\n")
    r = GT.kiem(STUDY, tmp_path)
    assert any("dấu chuỗi" in x for x in r["loi_theo"]["g10"]), r


def test_tien_to_khong_gay_vong_ky_lai(tmp_path):
    s = _kieu_c1a(tmp_path)
    kq = GT.ghi(STUDY, tmp_path)
    goi = tmp_path / "exports" / STUDY / f"GOI_QUYET_DINH_{STUDY}.md"
    goi.write_text(GT.khoi_md(kq), encoding="utf-8", newline="\n")
    # ký G2 HAI lần SAU khi gói đã lập (bản ghi 6, 7): bản 6 bị bản 7 thay ⇒ cần giải trình, nhưng nằm NGOÀI tiền tố
    # 5 bản ghi của gói ⇒ gói vừa lập (và có thể đã ký) vẫn đạt, không phải lập lại
    s.viet(s.g2, "# Hồ sơ đạo đức\n")
    s.ky("G2", "APPROVED", "IRB", "2026-12-20T00:00:00+00:00", s.g2)
    s.ky("G2", "APPROVED", "IRB", "2026-12-21T00:00:00+00:00", s.g2)
    kq2 = GT.do(STUDY, tmp_path)
    assert kq2["so_ban_ghi"] == 7 and s.ban_ghi[5]["approval_id"] in kq2["can_giai_trinh"]
    r = GT.kiem(STUDY, tmp_path, pham_vi=("g10",))
    assert r["ma_thoat"] == 0, r["loi"]


def test_ban_ghi_het_hieu_luc_song_lai_bi_bat(tmp_path):
    s = _kieu_c1a(tmp_path)
    GT.ghi(STUDY, tmp_path)
    s.viet(s.sap, "# SAP v2\n", commit=False)  # tài liệu quay về đúng bản đã ký ngoài thứ tự
    r = GT.kiem(STUDY, tmp_path)
    assert r["ma_thoat"] == 1
    assert any("CÓ HIỆU LỰC trở lại" in x for x in r["loi_theo"]["so_cai"]), r["loi"]
    assert any("NGOAI_THU_TU_DANG_HIEU_LUC" in x for x in r["loi_theo"]["so_cai"]), r["loi"]


def test_ky_ngoai_thu_tu_sau_moc_la_bat_thuong(tmp_path):
    s = SoCai(tmp_path)
    s.viet(s.sap, "# SAP\n")
    s.ky("G4", "APPROVED", "STATISTICIAN", "2026-12-01T00:00:00+00:00", s.sap)
    kq = GT.do(STUDY, tmp_path)
    assert any(x["ma"] == "KY_NGOAI_THU_TU_SAU_MOC" for x in kq["bat_thuong"])
    assert GT.kiem(STUDY, tmp_path)["ma_thoat"] == 1


def test_dung_thu_tu_khong_can_giai_trinh(tmp_path):
    s = SoCai(tmp_path)
    s.viet(s.g2, "# Hồ sơ đạo đức\n")
    s.ky("G2", "APPROVED", "IRB", "2026-12-02T00:00:00+00:00", s.g2)
    s.viet(s.sap, "# SAP\n")
    s.ky("G4", "APPROVED", "STATISTICIAN", "2026-12-03T00:00:00+00:00", s.sap)
    kq = GT.do(STUDY, tmp_path)
    assert kq["can_giai_trinh"] == [] and {m["hieu_luc"] for m in kq["ban_ghi"]} == {GT.CO_HIEU_LUC}
    assert GT.kiem(STUDY, tmp_path)["trang_thai"] == "DAT"


def test_chuoi_dut_la_bat_thuong(tmp_path):
    s = _kieu_c1a(tmp_path)
    ds = json.loads((s.d / "approval_ledger.json").read_text(encoding="utf-8"))
    del ds[1]
    (s.d / "approval_ledger.json").write_text(json.dumps(ds), encoding="utf-8", newline="\n")
    r = GT.kiem(STUDY, tmp_path)
    assert r["ma_thoat"] == 1 and any("DUT_CHUOI" in x for x in r["loi_theo"]["so_cai"]), r


def test_khong_ap_dung_chua_co_so_cai_va_gia_lap(tmp_path):
    (tmp_path / "exports" / "btm-chua-ky").mkdir(parents=True)
    r = GT.kiem("btm-chua-ky", tmp_path)
    assert r["ma_thoat"] == 0 and r["trang_thai"] == "KHONG_AP_DUNG" and "chưa có sổ cái" in r["ghi_chu"][0]
    s = SoCai(tmp_path, "de-tai-gia-lap-gt", meta={"study_kind": "synthetic_test"})
    s.viet(s.sap, "# SAP\n")
    s.ky("G4", "APPROVED", "STATISTICIAN", "2026-10-17T00:00:00+00:00", s.sap)
    r = GT.kiem("de-tai-gia-lap-gt", tmp_path)
    assert r["trang_thai"] == "KHONG_AP_DUNG" and "giả lập" in r["ghi_chu"][0]


def test_khong_khoa_xac_minh_thi_khong_do_duoc(tmp_path, monkeypatch):
    _kieu_c1a(tmp_path)
    monkeypatch.setattr(GC, "any_signing_key_available", lambda: False)
    r = GT.kiem(STUDY, tmp_path)
    assert r["ma_thoat"] == 2 and r["trang_thai"] == "KHONG_DO_DUOC"


def test_khoi_noi_bo_khong_tao_o_trong_g10(tmp_path):
    _kieu_c1a(tmp_path)
    khoi = GT.khoi_md(GT.do(STUDY, tmp_path))
    assert G10Q._placeholder_hits(khoi) == []
    n, dau, ids = GT._doc_khoi_md("# Gói\n\n" + khoi)
    assert n == 5 and len(ids) == 5


def test_phu_luc_nop_khong_dau_vet_may(tmp_path):
    pytest.importorskip("docx")
    import ho_so_hdd_bvqy175 as HDD  # noqa: PLC0415
    import kiem_trinh_bay_nghien_cuu as KTB  # noqa: PLC0415
    _kieu_c1a(tmp_path)
    kq = GT.do(STUDY, tmp_path)
    van = GT.khoi_md(kq, loi="nop")
    assert "G4" not in van and "G10" not in van and "APPROVED" not in van
    pl = tmp_path / "exports" / STUDY / "ho_so_hdd" / GT.TEN_PHU_LUC_HDD.format(study=STUDY)
    pl.parent.mkdir()
    GT.ghi_phu_luc_hdd(pl, kq)
    assert HDD.tim_dau_vet_may("\n".join(HDD._van_ban_docx(pl))) == []
    assert KTB.do_tep(pl, f"ho_so_hdd/{pl.name}")["loi"] == []
    n, dau, ids = GT._doc_phu_luc_docx(pl)
    assert n == 5 and kq["dau_chuoi"].startswith(dau) and ids == set(kq["can_giai_trinh"])


def test_ho_so_hdd_dung_va_kiem_phu_luc(tmp_path):
    pytest.importorskip("docx")
    import ho_so_hdd_bvqy175 as HDD  # noqa: PLC0415
    _kieu_c1a(tmp_path)
    hdd = tmp_path / "exports" / STUDY / "ho_so_hdd"
    hdd.mkdir()
    (hdd / "HO_SO_HDD_BVQY175.json").write_text("{}", encoding="utf-8", newline="\n")
    exports_root = tmp_path / "exports"
    loi = HDD._kiem_giai_trinh_so_cai(exports_root, STUDY)
    assert any("THIẾU phụ lục giải trình" in x for x in loi), loi
    bo_ghi = HDD.BoGhiAnToan(hdd)
    da_sinh: list[str] = []
    van_de: list[str] = []
    HDD._dung_phu_luc_giai_trinh(exports_root, STUDY, hdd, bo_ghi, da_sinh, van_de)
    assert van_de == [] and da_sinh == [GT.TEN_PHU_LUC_HDD.format(study=STUDY)]
    assert HDD._kiem_giai_trinh_so_cai(exports_root, STUDY) == []


def test_run_g10_chen_khoi_cho_de_tai_that_khong_chen_cho_gia_lap(tmp_path):
    import run_g10_assemble as R  # noqa: PLC0415
    s = _kieu_c1a(tmp_path)
    khoi = R._khoi_giai_trinh_so_cai(STUDY, s.d)
    assert khoi.startswith(f"## {GT.TIEU_DE_NOI_BO}") and all(r["approval_id"] in khoi for r in s.ban_ghi)
    g = SoCai(tmp_path, "de-tai-gia-lap-g10", meta={"study_kind": "synthetic_test"})
    assert R._khoi_giai_trinh_so_cai("de-tai-gia-lap-g10", g.d) == ""


def test_kiem_chi_tiet_g10_chua_toi_luot_la_trang(tmp_path, monkeypatch):
    import kiem_chi_tiet_he_nghien_cuu as K  # noqa: PLC0415
    import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415
    s = _kieu_c1a(tmp_path)
    GT.ghi(STUDY, tmp_path)
    (s.d / f"GOI_QUYET_DINH_{STUDY}.md").write_text("# Gói\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(NQ, "doc_khau_mo", lambda *_a, **_k: {"vi_tri": {"G10": "CHUA_LAM_TIEP"}})
    m = K.kiem_giai_trinh_so_cai(STUDY, s.d)
    assert [x.muc for x in m] == [K.TRANG] and "CHƯA TỚI LƯỢT" in m[0].bang_chung
    monkeypatch.setattr(NQ, "doc_khau_mo", lambda *_a, **_k: {"vi_tri": {"G10": "KHAU_CAN_HOAN_THIEN"}})
    m = K.kiem_giai_trinh_so_cai(STUDY, s.d)
    assert [x.muc for x in m] == [K.DO] and m[0].may_sua


# ─────────────── nối dây: các bộ sinh/bộ kiểm thật sự GỌI giải trình ───────────────
_DAU = "DẤU-NỐI-DÂY-GIẢI-TRÌNH"


def test_noi_day_assemble_g10_dua_khoi_vao_ca_hai_goi(tmp_path, monkeypatch):
    import run_g10_assemble as R  # noqa: PLC0415

    from tests import test_g10_assemble as TGA  # noqa: PLC0415
    d = tmp_path / "exports" / "FIXT"
    d.mkdir(parents=True)
    TGA._write_cross_sectional_fixture(d)
    monkeypatch.setattr(R, "_khoi_giai_trinh_so_cai", lambda *_a, **_k: f"## {GT.TIEU_DE_NOI_BO}\n\n{_DAU}\n")
    res = R.assemble("FIXT", d)
    assert _DAU in Path(res["decision_package"]).read_text(encoding="utf-8")
    assert _DAU in Path(res["md"]).read_text(encoding="utf-8")


def test_noi_day_ho_so_hdd_dung_va_kiem(tmp_path, monkeypatch):
    pytest.importorskip("docx")
    from tests import test_ho_so_hdd_bvqy175_20261119 as THD  # noqa: PLC0415
    hs = THD.hs
    mau = tmp_path / "mau"
    THD._tao_bo_mau_gia(mau)
    monkeypatch.setenv("EBM_MAU_HDD_BVQY175", str(mau))
    s = "gia-dinh-noi-day-gt"
    exports_root = THD._tao_de_tai_hoi_cuu(tmp_path, s)
    p = THD._trich(exports_root, s)

    def dien(d: dict) -> None:
        THD._dien_het(d)
        d["ly_lich_khoa_hoc"][0]["kinh_nghiem_nghien_cuu"] = ["Chưa có"]
        d["mien_icf"]["cam_ket"] = ["Cam kết giả định."]

    THD._sua_json(p, dien)
    goi: list = []
    monkeypatch.setattr(hs, "_dung_phu_luc_giai_trinh", lambda *a, **_k: goi.append(a[1]))
    assert THD._dung(exports_root, s, "rut_gon") == 0
    assert goi == [s], "lenh_dung phải gọi bộ dựng phụ lục giải trình"
    assert THD._kiem(exports_root, s) == 0
    monkeypatch.setattr(hs, "_kiem_giai_trinh_so_cai", lambda *_a, **_k: [f"GIẢI TRÌNH SỔ CÁI: {_DAU}"])
    assert THD._kiem(exports_root, s) == 1, "lenh_kiem phải đỏ khi giải trình sổ cái thiếu"


def test_noi_day_kiem_chi_tiet_co_muc_giai_trinh(tmp_path, monkeypatch):
    import kiem_chi_tiet_he_nghien_cuu as K  # noqa: PLC0415

    from tests import test_g10_assemble as TGA  # noqa: PLC0415
    d = tmp_path / "exports" / "FIXT"
    d.mkdir(parents=True)
    TGA._write_cross_sectional_fixture(d)
    monkeypatch.setattr(K, "kiem_giai_trinh_so_cai", lambda *_a, **_k: [K.Muc("XUYÊN", "X", K.DO, _DAU, "x")])
    r = K.kiem_de_tai("FIXT", d, canary=False)
    assert any(m["nhan"] == _DAU for m in r["muc"])
