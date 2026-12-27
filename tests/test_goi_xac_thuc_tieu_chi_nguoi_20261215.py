"""Gói xác thực tiêu chí người (15/12/2026) — máy kiểm xong, người chỉ xác thực; chỉ trình mục đã kiểm trung thực.

Bác sĩ 15/12/2026: «Tất cả chốt duyệt,khoá SAP,khoá dữ liệu hãy tất cả vấn đề của người sẽ được máy kiểm tra và xác
thực đầy đủ hết rồi,phần còn lại của người chỉ việc xác thực chứ không cần phải kiểm tra lại tất cả nữa» · «Khi đưa
một vấn đề tôi xác thực thì phải đảm bảo vấn đề đó đã được kiểm một cách trung thực nhất và đúng đắn nhất».

Chốt: sổ phần người phủ ĐÚNG bộ mã HUMAN của PHAN_CONG; công cụ khai có thật; trạng thái gói fail-closed (phần máy
chưa xong, chốt trước ký còn lý do, hội đồng treo, chất lượng chưa bảo đảm, không đo được ⇒ không bao giờ «sẵn sàng»);
bằng chứng bộ chấm giữ nguyên văn. Ngoại tuyến: bộ chấm/bảng trách nhiệm/chốt trước ký là bản giả tiêm vào.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "tools"))

import goi_xac_thuc as GX  # noqa: E402
import hoi_dong_cong as H  # noqa: E402

SO = GX.doc_so(GOC)
GATE = "G4"
MA = GX.ma_human(GATE)


def _human_pc() -> set[str]:
    return {k for m in H.PHAN_CONG.values() for k in m if "-HUMAN-" in k}


# ── sổ phần người ────────────────────────────────────────────────────────────────────────────────────────────────
def test_so_phu_dung_bo_ma_human_cua_phan_cong():
    co, can = set(SO), _human_pc()
    assert not sorted(can - co), f"sổ thiếu phần người: {sorted(can - co)}"
    assert not sorted(co - can), f"sổ có mã không còn trong PHAN_CONG: {sorted(co - can)}"


@pytest.mark.parametrize("gate", GX.CONG)
def test_goi_moi_cong_phu_du_ma_human(gate):
    """Gói của từng cổng phải có ĐỦ mã HUMAN của PHAN_CONG cho cổng đó — bỏ sót một mã là giấu một việc người."""
    can = [k for k in H.PHAN_CONG.get(gate, {}) if "-HUMAN-" in k]
    assert GX.ma_human(gate) == can
    assert set(can) == {k for k in SO if k.split("-")[0] == gate}


@pytest.mark.parametrize("ma", sorted(SO))
def test_moi_muc_co_phan_nguoi_va_cong_cu_that(ma):
    d = SO[ma]
    assert len(str(d.get("phan_nguoi") or "").strip()) >= 10, f"{ma}: phần người trống/quá ngắn"
    assert d.get("cong_cu"), f"{ma}: không khai công cụ lập phần máy"
    for t in d["cong_cu"]:
        assert (GOC / t).is_file(), f"{ma}: công cụ không có thật {t}"
    so_cong = ma.split("-")[0][1:]
    assert f"tools/g{so_cong}_quality_gate.py" in d["cong_cu"], f"{ma}: phải khai bộ chấm của chính cổng"


# ── trạng thái gói (fail-closed) ─────────────────────────────────────────────────────────────────────────────────
def _cham(trang_thai_hang):
    """Bộ chấm giả: {mã: trạng thái}; mã vắng ⇒ bộ chấm không phát dòng đó."""
    def f(study, gate, out_dir):
        hang = [{"id": ma, "status": st, "label": f"nhãn {ma}", "evidence": f"bằng chứng {ma} " + "x" * 400,
                 "action": f"việc {ma}"} for ma, st in trang_thai_hang.items()]
        return {"status": "DRAFT_NEEDS_HUMAN_CONTENT", "_bao_cao": {"approval_criteria": hang}}
    return f


def _trach(ket_luan="AGENT_XONG_CHO_NGUOI", **them):
    def f(study, gate, out_dir):
        return {"ket_luan": ket_luan, "thiet_ke": None, "agent_con_viec": [], "cho_cong_truoc": [],
                "chua_phan_cong": [], "hoi_dong_treo": None, "chat_luong_chua_bao_dam": [], **them}
    return f


def _chot(*ly):
    return lambda study, gate, out_dir: list(ly)


def _goi(tmp_path, hang=None, trach=None, chot=None, so=None, chuan=None):
    hang = {m: "REVIEW" for m in MA} if hang is None else hang
    return GX.lap_goi_cong("de-tai-gia", GATE, tmp_path, SO if so is None else so, cham=_cham(hang),
                           trach=trach or _trach(), chot=chot or _chot(), chuan=chuan or _chot())


def _tt(goi):
    return {m["id"]: m["trang_thai_goi"] for m in goi["muc"]}


def test_phan_may_xong_va_chot_sach_thi_san_sang(tmp_path):
    g = _goi(tmp_path)
    assert set(_tt(g).values()) == {GX.SAN_SANG}
    assert [m["id"] for m in g["muc"]] == MA


def test_pass_la_da_xac_thuc(tmp_path):
    hang = {m: "REVIEW" for m in MA}
    hang[MA[0]] = "PASS"
    assert _tt(_goi(tmp_path, hang=hang))[MA[0]] == GX.DA_XAC_THUC


@pytest.mark.parametrize("ket_luan", ["AGENT_CON_VIEC", "CHO_CONG_TRUOC", "CHUA_PHAN_CONG", "DAT_TIEU_CHI"])
def test_phan_may_chua_xong_thi_khong_trinh(tmp_path, ket_luan):
    tr = _trach(ket_luan, agent_con_viec=[{"id": "G4-AUTO-10", "agent": "thiet-ke-nghien-cuu", "viec": "điền §5"}])
    g = _goi(tmp_path, trach=tr)
    assert set(_tt(g).values()) == {GX.CHUA_SAN_SANG}
    ly = g["muc"][0]["ly_do"]
    assert any(ket_luan in x for x in ly)
    if ket_luan == "AGENT_CON_VIEC":
        assert any("G4-AUTO-10" in x for x in ly)


def test_chot_truoc_ky_con_ly_do_thi_khong_trinh(tmp_path):
    g = _goi(tmp_path, chot=_chot("ba trục [chat_luong]: CAPA CAPA-X còn mở ở G4"))
    assert set(_tt(g).values()) == {GX.CHUA_SAN_SANG}
    assert any("CAPA-X" in x for x in g["muc"][0]["ly_do"])


def test_chuan_khoa_chua_dat_thi_khong_trinh_va_chi_do_khi_sap_bao_san_sang(tmp_path):
    """27/12/2026: công cụ này báo G0 «sẵn sàng» trong khi chuẩn khoá nói chưa đo đủ: xác thực xong vẫn không khoá."""
    g = _goi(tmp_path, chuan=_chot("chuẩn khoá CHUA_DO: [trich_dan] chưa có biên nhận toàn văn"))
    assert set(_tt(g).values()) == {GX.CHUA_SAN_SANG} and "toàn văn" in g["muc"][0]["ly_do"][0]
    goi_lan = []

    def do(*_a):
        goi_lan.append(1)
        return []
    _goi(tmp_path, trach=_trach("AGENT_CON_VIEC"), chuan=do)
    _goi(tmp_path, chot=_chot("khâu trước chưa khoá G2"), chuan=do)
    _goi(tmp_path, hang={m: "PASS" for m in MA}, chuan=do)
    assert goi_lan == [], "phép đo nặng: còn lý do khác hoặc đã xác thực hết thì không chạy"
    assert set(_tt(_goi(tmp_path, chuan=do)).values()) == {GX.SAN_SANG} and goi_lan == [1]


def _meta(tmp_path, gate, **gp):
    noi_dung = json.dumps({"gate_params": {gate: gp}}, ensure_ascii=False)
    (tmp_path / "study_meta.json").write_text(noi_dung, encoding="utf-8", newline="\n")


@pytest.mark.parametrize("gate", ["G0", "G1"])
def test_chua_chot_lan_dau_thi_chi_duong_toi_phieu_de_xuat(tmp_path, monkeypatch, gate):
    import chuan_khoa as CK
    monkeypatch.setattr(CK, "danh_gia", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": []})
    _meta(tmp_path, gate)
    ly = GX.chot_chuan_khoa("x", gate, tmp_path)
    assert len(ly) == 1 and "chưa chốt lần đầu" in ly[0] and "de_xuat_g0_g1.py" in ly[0]
    _meta(tmp_path, gate, dau_van_tay_chot="ab")
    assert GX.chot_chuan_khoa("x", gate, tmp_path) == []


def test_chuan_khoa_do_nhu_goi_sap_trinh_va_hong_thi_khong_san_sang(tmp_path, monkeypatch):
    import chuan_khoa as CK
    import so_khoa as SK
    thay = []
    monkeypatch.setattr(SK, "doc_so", lambda _q: {"cong": {"G4": {"mo_boi_capa": "CAPA-1"}}})
    monkeypatch.setattr(CK, "danh_gia", lambda *a, **k: thay.append((a[1], k)) or {
        "ket": "CHUA_DAT", "do": ["đỏ một"], "chua_do": ["trắng một"]})
    _meta(tmp_path, "G4")
    assert GX.chot_chuan_khoa("x", "G4", tmp_path) == ["chuẩn khoá CHUA_DAT: đỏ một", "chuẩn khoá CHUA_DAT: trắng một"]
    assert thay == [("G4", {"capa_mo": "CAPA-1", "truoc_ky": True})]
    (tmp_path / "study_meta.json").unlink()
    ly = GX.chot_chuan_khoa("x", "G4", tmp_path)
    assert len(ly) == 1 and "không đo được chuẩn khoá" in ly[0]


def test_hoi_dong_treo_thi_khong_trinh(tmp_path):
    g = _goi(tmp_path, trach=_trach(hoi_dong_treo={"trang_thai": "BẤT ĐỒNG", "ly_do": []}))
    assert set(_tt(g).values()) == {GX.CHUA_SAN_SANG}


def test_chat_luong_chua_bao_dam_thi_khong_trinh(tmp_path):
    g = _goi(tmp_path, trach=_trach(chat_luong_chua_bao_dam=["G4-T2"]))
    assert set(_tt(g).values()) == {GX.CHUA_SAN_SANG}


def test_bo_cham_khong_phat_tieu_chi_thi_khong_trinh(tmp_path):
    hang = {m: "REVIEW" for m in MA[1:]}
    assert _tt(_goi(tmp_path, hang=hang))[MA[0]] == GX.CHUA_SAN_SANG


def test_so_thieu_phan_nguoi_thi_khong_trinh(tmp_path):
    so = {k: v for k, v in SO.items() if k != MA[0]}
    assert _tt(_goi(tmp_path, so=so))[MA[0]] == GX.CHUA_SAN_SANG


def test_khong_do_duoc_khong_bao_gio_san_sang(tmp_path):
    g = _goi(tmp_path, trach=_trach("KHONG_DO_DUOC"))
    assert g["trang_thai"] == GX.KHONG_DO and g["muc"] == []

    def hong(study, gate, out_dir):
        raise RuntimeError("bộ chấm sập")
    g2 = GX.lap_goi_cong("de-tai-gia", GATE, tmp_path, SO, cham=hong, trach=_trach(), chot=_chot())
    assert g2["trang_thai"] == GX.KHONG_DO and "bộ chấm sập" in g2["ly_do"][0]


def test_bang_chung_giu_nguyen_van(tmp_path):
    g = _goi(tmp_path)
    m = g["muc"][0]
    assert m["evidence"] == f"bằng chứng {m['id']} " + "x" * 400
    assert m["action"] == f"việc {m['id']}"


def test_ma_nam_hai_khoi_lech_trang_thai_lay_xau_nhat(tmp_path):
    """G5/G9/G10 gộp HUMAN vào automatic_criteria: một khối PASS, khối kia REVIEW ⇒ KHÔNG được coi là đã xác thực."""
    def cham(study, gate, out_dir):
        hai = [{"id": m, "status": "REVIEW", "label": "x", "evidence": "khối hai", "action": "a2"} for m in MA]
        mot = [{"id": MA[0], "status": "PASS", "label": "x", "evidence": "khối một", "action": "a1"}]
        return {"status": "DRAFT", "_bao_cao": {"automatic_criteria": mot, "human_criteria": hai}}
    g = GX.lap_goi_cong("de-tai-gia", GATE, tmp_path, SO, cham=cham, trach=_trach(), chot=_chot(), chuan=_chot())
    m = g["muc"][0]
    assert m["trang_thai_goi"] == GX.SAN_SANG and m["status"] == "REVIEW"
    assert "khối một" in m["evidence"] and "khối hai" in m["evidence"]


def test_chot_truoc_ky_khong_do_duoc_la_ly_do(tmp_path, monkeypatch):
    import buoc_dang_mo as BDM
    import cua_vao_cong as CV
    import nguyen_tac_cong as NTC

    def sap(*a, **k):
        raise OSError("không đọc được")
    monkeypatch.setattr(BDM, "khau_truoc_chua_khoa", sap)
    monkeypatch.setattr(CV, "kiem_thu_muc", sap)
    monkeypatch.setattr(NTC, "kiem_ba_truc", sap)
    ly = GX.chot_truoc_ky("de-tai-gia", GATE, tmp_path)
    assert len(ly) == 3 and all("không đo được" in x for x in ly)


def test_chi_muc_san_sang_vao_danh_sach_trinh(tmp_path, monkeypatch):
    hang = {m: "REVIEW" for m in MA}
    hang[MA[0]] = "PASS"
    kq = GX.lap_goi("de-tai-gia", [GATE], tmp_path, GOC, cham=_cham(hang), trach=_trach(), chot=_chot(), chuan=_chot())
    assert [t["id"] for t in kq["trinh_nguoi_xac_thuc"]] == MA[1:]
    kq2 = GX.lap_goi("de-tai-gia", [GATE], tmp_path, GOC, cham=_cham(hang), trach=_trach(),
                     chot=_chot("khâu trước chưa khoá G2"))
    assert kq2["trinh_nguoi_xac_thuc"] == []


# ── dòng lệnh ────────────────────────────────────────────────────────────────────────────────────────────────────
def test_cli_tham_so_sai_tra_3(tmp_path, capsys):
    assert GX.main(["--study", "../x"]) == 3
    assert GX.main(["--study", "de-tai-gia", "--gate", "G11", "--exports-dir", str(tmp_path)]) == 3
    assert GX.main(["--study", "khong-co", "--exports-dir", str(tmp_path)]) == 3
