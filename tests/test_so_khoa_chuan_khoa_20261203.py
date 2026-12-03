"""Bước 2 bác sĩ duyệt 03/12/2026 («làm theo thứ tự 1 → 2 → 3 → 4 các bước chưa»): ĐỔI ĐIỀU KIỆN KHOÁ.

«Chỉ khoá được khi mọi chuẩn của khâu đã đo và đều đạt. Còn ô ⚪ «chưa đo» thì không được khoá. Bỏ cách chụp lại
trạng thái.»

Trước đây `so_khoa.py chup` CHÉP trạng thái «chấm sống đang khoá» vào sổ ⇒ khâu khoá khi ô ⚪ còn đó (BTM G1 02/12,
TN-QC-10), rồi mỗi lỗi lộ ra là một lần mở khoá (4 CAPA, 8 lần mở khoá 02–03/12). Nay MỌI lần ghi khoá — v1 mới, khoá
lại không đổi nội dung, v(N+1), xác nhận lại khâu «cần chấm lại» — đi qua chuẩn khoá 4 trục (`tools/chuan_khoa.py`):
khác DAT ⇒ TỪ CHỐI (sổ ghi `tu_choi`, vết TU_CHOI_KHOA), khâu sau không khoá khi khâu trước còn mở/bị từ chối;
`buoc_dang_mo` coi khâu bị từ chối là CHƯA khoá; `so_khoa kiem` báo 🟡 việc hệ.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import buoc_dang_mo as B  # noqa: E402
import capa as C  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402
import vet_kiem_toan as V  # noqa: E402


@pytest.fixture(autouse=True)
def _nguyen_nhan_mo(monkeypatch):
    """Bước 4 (03/12/2026): `so_khoa.mo` bắt buộc nguyên nhân — test cũ (không đo nguyên nhân) được tiêm mặc định
    «quyết định mới của bác sĩ»; test nào truyền `nguyen_nhan` thì giữ nguyên của nó."""
    goc = K.mo
    monkeypatch.setattr(K, "mo", lambda *a, **k: goc(*a, **{
        "nguyen_nhan": {"loai": "quyet_dinh_bac_si", "loi_bac_si": "duyệt sửa"}, **k}))


@pytest.fixture(autouse=True)
def _tac_dong_dat(monkeypatch):
    """03/12/2026 (bước 3): CAPA đề tài phải kèm danh sách khâu bị ảnh hưởng do máy tính (`capa.py tac-dong`). Tệp này
    không kiểm luật đó (có tệp riêng `test_capa_tac_dong_khau_20261203.py`) ⇒ coi danh sách là đạt."""
    monkeypatch.setattr(C, "loi_tac_dong", lambda capa: [])
    monkeypatch.setattr(C, "kiem_tac_dong_moi", lambda *a, **k: [])


ST = "de-tai-chuan-khoa"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


@pytest.fixture()
def repo(tmp_path):
    out = tmp_path / "exports" / ST
    _ghi(out / "study_meta.json", json.dumps({"gate_params": {"G0": {"pico": "P"}, "G1": {"thiet_ke": "cắt ngang"}}},
                                             ensure_ascii=False))
    _ghi(out / "G0_A1_PICO.md", "PICO đã chốt\n")
    _ghi(out / "G0_checkpoint.json", '{"luc": 1}')
    _ghi(out / "G1_A2.md", "thiết kế\n")
    return tmp_path


def _q(goc: Path) -> Path:
    return Q.thu_muc_qms(ST, goc)


def _out(goc: Path) -> Path:
    return goc / "exports" / ST


def _khoa(*cong):
    return lambda study, out: {g: g in cong for g in Q.CONG}


class Chuan:
    """Bộ chấm chuẩn khoá giả: ket theo cổng; ghi lại mọi lần gọi (cổng, capa_mo)."""

    def __init__(self, ket: Dict[str, str], ly: str = "ô ⚪ TN-QC-10 chưa đo"):
        self.ket, self.ly, self.goi = dict(ket), ly, []  # type: ignore[var-annotated]

    def __call__(self, study, gate, out_dir, *, capa_mo=None, meta=None, dem=None) -> Dict[str, Any]:
        self.goi.append((gate, capa_mo))
        k = self.ket.get(gate, "DAT")
        if k == "LOI":
            raise RuntimeError("bộ chấm hỏng")
        do = [f"[ma_tran] {self.ly}"] if k == "CHUA_DAT" else []
        chua = [f"[ma_tran] {self.ly}"] if k == "CHUA_DO" else []
        return {"ket": k, "do": do, "chua_do": chua, "bam": Q.bam({"gate": gate, "k": k, "ly": self.ly})}


def _chup(goc, khoa, chuan, ghi=True) -> Dict[str, Any]:
    return K.chup(_q(goc), _out(goc), ST, TN, ghi=ghi, trang_thai=khoa, chuan=chuan)


def _su_kien(goc, loai: str) -> List[Dict[str, Any]]:
    return [s for s in V.doc(_q(goc)) if s.get("loai") == loai]


def _so(goc) -> Dict[str, Any]:
    return K.doc_so(_q(goc))


def _capa(goc) -> str:
    nhap = {"muc_do": "chinh", "loai_van_de": "VD-07", "nguon_phat_hien": {"loai": "chot_may", "tham_chieu": "TEST"},
            "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0", "G1"], "nguyen_tac": [], "rui_ro": []},
            "van_de": {"mo_ta": "sửa có kiểm soát", "can_cu": [{"loai": "tieu_chi", "gia_tri": "TEST"}]}}
    return C.mo(_q(goc), nhap, TN, study=ST)["ma"]


# ───────────────────────────────────────────────────────────────────────────── khoá mới v1
@pytest.mark.parametrize("ket", ["CHUA_DO", "CHUA_DAT", "LOI"])
def test_khoa_moi_khong_dat_chuan_thi_tu_choi(repo, ket):
    kq = _chup(repo, _khoa("G0"), Chuan({"G0": ket}))
    so = _so(repo)
    assert "G0" not in (so.get("cong") or {}), "khâu chưa đạt chuẩn khoá mà vẫn ghi khoá — vẫn «chụp lại trạng thái»"
    assert [g for g, _ in kq["tu_choi"]] == ["G0"]
    tc = so["tu_choi"]["G0"]
    assert tc["ket"] == ("CHUA_DO" if ket == "LOI" else ket) and tc["ly_do"]
    assert [s["doi_tuong"] for s in _su_kien(repo, "TU_CHOI_KHOA")] == ["G0"]
    assert not _su_kien(repo, "KHOA")


def test_khoa_moi_dat_chuan_thi_khoa_v1_va_xoa_tu_choi(repo):
    _chup(repo, _khoa("G0"), Chuan({"G0": "CHUA_DO"}))
    kq = _chup(repo, _khoa("G0"), Chuan({"G0": "DAT"}))
    so = _so(repo)
    assert so["cong"]["G0"]["phien_ban_hien_hanh"] == 1 and not (so.get("tu_choi") or {}).get("G0")
    assert kq["tu_choi"] == [] and [s["doi_tuong"] for s in _su_kien(repo, "KHOA")] == ["G0"]


def test_tu_choi_khong_ghi_lap_khi_cung_dau(repo):
    _chup(repo, _khoa("G0"), Chuan({"G0": "CHUA_DO"}))
    kq = _chup(repo, _khoa("G0"), Chuan({"G0": "CHUA_DO"}))
    assert kq["viec"] == [] and [g for g, _ in kq["tu_choi"]] == ["G0"]  # vẫn báo, không ghi thêm
    assert len(_su_kien(repo, "TU_CHOI_KHOA")) == 1
    _chup(repo, _khoa("G0"), Chuan({"G0": "CHUA_DO"}, ly="ô khác chưa đo"))  # lý do đổi ⇒ dấu chuẩn đổi
    assert len(_su_kien(repo, "TU_CHOI_KHOA")) == 2


def test_chay_thu_khong_ghi_gi(repo):
    kq = _chup(repo, _khoa("G0"), Chuan({"G0": "CHUA_DO"}), ghi=False)
    assert [lo for lo, _, _ in kq["viec"]] == ["TU_CHOI_KHOA"] and not _su_kien(repo, "TU_CHOI_KHOA")


def test_khau_khong_con_khoa_song_thi_go_tu_choi_cu(repo):
    _chup(repo, _khoa("G0", "G1"), Chuan({"G0": "DAT", "G1": "CHUA_DO"}))
    assert "G1" in _so(repo)["tu_choi"]
    _chup(repo, _khoa("G0", "G2"), Chuan({"G2": "CHUA_DO"}))  # G1 không còn khoá sống; G2 bị từ chối ⇒ có lần ghi
    assert set(_so(repo)["tu_choi"]) == {"G2"}


# ───────────────────────────────────────────────────────────────────────────── thay đổi có kiểm soát
def _khoa_v1_roi_mo(repo) -> str:
    _chup(repo, _khoa("G0", "G1"), Chuan({}))
    ma = _capa(repo)
    for g in ("G0", "G1"):
        assert K.mo(_q(repo), g, ma, TN, "sửa có kiểm soát")["capa"] == ma
    return ma


def test_phien_ban_moi_chi_khoa_khi_dat_chuan(repo):
    ma = _khoa_v1_roi_mo(repo)
    _ghi(_out(repo) / "G0_A1_PICO.md", "PICO SỬA có kiểm soát\n")
    ch = Chuan({"G0": "CHUA_DO"})
    kq = _chup(repo, _khoa("G0", "G1"), ch)
    e = _so(repo)["cong"]["G0"]
    assert e["mo_boi_capa"] == ma and e["phien_ban_hien_hanh"] == 1, "v2 khoá khi chuẩn còn ⚪"
    assert ("G0", ma) in ch.goi, "chuẩn khoá phải nhận CAPA đang mở phiên bản của chính khâu"
    assert [g for g, _ in kq["tu_choi"]] == ["G0", "G1"]
    _chup(repo, _khoa("G0", "G1"), Chuan({}))
    so = _so(repo)
    assert so["cong"]["G0"]["phien_ban_hien_hanh"] == 2 and so["cong"]["G0"]["mo_boi_capa"] is None
    assert so["cong"]["G1"]["mo_boi_capa"] is None and not so.get("tu_choi")


def test_khoa_lai_khong_doi_noi_dung_cung_qua_chuan(repo):
    ma = _khoa_v1_roi_mo(repo)
    _chup(repo, _khoa("G0", "G1"), Chuan({"G0": "CHUA_DAT"}))
    assert _so(repo)["cong"]["G0"]["mo_boi_capa"] == ma


def test_khau_sau_khong_khoa_khi_khau_truoc_bi_tu_choi(repo):
    """Cùng một CAPA mở G0 và G1: trục ba_truc bỏ lý do «CAPA … còn mở» của chính CAPA ⇒ không thấy G0 còn mở. Chốt
    thứ tự trong `chup` phải chặn G1 (NGUYÊN TẮC TỔNG) và không cần gọi bộ chấm cho G1."""
    _khoa_v1_roi_mo(repo)
    ch = Chuan({"G0": "CHUA_DO", "G1": "DAT"})
    kq = _chup(repo, _khoa("G0", "G1"), ch)
    assert [g for g, _ in ch.goi] == ["G0"]
    assert _so(repo)["cong"]["G1"]["mo_boi_capa"]
    g1 = dict(kq["tu_choi"])["G1"]
    assert "[thu_tu]" in g1 and "G0" in g1


def test_cham_lai_vi_khau_truoc_cung_qua_chuan(repo):
    _chup(repo, _khoa("G0", "G1"), Chuan({}))
    ma = _capa(repo)
    assert K.mo(_q(repo), "G0", ma, TN, "sửa PICO")["capa"] == ma
    _ghi(_out(repo) / "G0_A1_PICO.md", "PICO SỬA có kiểm soát\n")
    _chup(repo, _khoa("G0", "G1"), Chuan({"G1": "CHUA_DO"}))  # G0 lên v2 ⇒ G1 cần chấm lại; chuẩn G1 chưa đạt
    so = _so(repo)
    assert so["cong"]["G0"]["phien_ban_hien_hanh"] == 2
    assert so["cong"]["G1"].get("can_cham_lai_vi") == "G0" and "G1" in so["tu_choi"]
    _chup(repo, _khoa("G0", "G1"), Chuan({}))
    assert not _so(repo)["cong"]["G1"].get("can_cham_lai_vi")


# ───────────────────────────────────────────────────────────────────────────── kiem · CLI · vết
def test_kiem_bao_vang_cho_khau_bi_tu_choi(repo):
    _chup(repo, _khoa("G0", "G1"), Chuan({"G0": "DAT", "G1": "CHUA_DO"}))
    kq = K.kiem(_q(repo), _out(repo))
    assert kq["do"] == [] and kq["xanh"] == ["G0"]
    assert any(x.startswith("G1: chuẩn khoá TỪ CHỐI khoá") and "TN-QC-10" in x for x in kq["vang"])


def test_loai_su_kien_moi_co_trong_vet():
    assert "TU_CHOI_KHOA" in V.LOAI


@pytest.mark.parametrize("viec,tu_choi,ma", [
    ([], [], 0),
    ([("TU_CHOI_KHOA", "G1", "G1: TỪ CHỐI")], [("G1", "CHUA_DO: x")], 2),
    ([], [("G1", "CHUA_DO: x")], 2),  # đã ghi từ trước — vẫn mã 2, không im lặng như xanh
    ([("KHOA_BI_PHA", "G0", "G0: phá"), ("TU_CHOI_KHOA", "G1", "G1: TỪ CHỐI")], [("G1", "CHUA_DO: x")], 1),
])
def test_cli_chup_ma_thoat(repo, monkeypatch, capsys, viec, tu_choi, ma):
    out, q = _out(repo), _q(repo)
    monkeypatch.setattr(Q, "thu_muc_de_tai", lambda study: out)
    monkeypatch.setattr(Q, "thu_muc_qms", lambda study, *a: q)
    monkeypatch.setattr(K, "chup", lambda *a, **k: {"viec": viec, "khoa_song": {}, "da_ghi": True,
                                                    "tu_choi": tu_choi})
    assert K.main(["chup", "--study", ST]) == ma
    if tu_choi:
        assert "TỪ CHỐI" in capsys.readouterr().out


# ───────────────────────────────────────────────────────────────────────────── buoc_dang_mo
def _bo_do():
    muc = {"G0": "PASS", "G1": "PASS", "G2": "READY"}

    def cham(gate, study, out_dir):
        m = muc.get(gate, "DRAFT")
        return {"muc": m, "status": f"{m}_GIA", "nguon": "song", "ly_do": "giả"}

    def trach(study, gate, out_dir):
        return {"ket_luan": "AGENT_XONG_CHO_NGUOI", "cho_nguoi": [{"id": f"{gate}-HUMAN-01", "vai": "PI"}],
                "agent_con_viec": [], "cho_cong_truoc": []}

    return cham, (lambda study, out_dir: (False, "giả")), trach


def _thu_muc(goc: Path) -> Path:
    d = goc / "exports" / "de-tai-bdm"
    d.mkdir(parents=True)
    for g in B.CONG:
        _ghi(d / f"{g}_checkpoint.json", "{}\n")
    return d


def test_buoc_dang_mo_khau_bi_tu_choi_la_chua_khoa(tmp_path):
    cham, g2, tn = _bo_do()
    d = _thu_muc(tmp_path)
    kq = B.phan_tich("de-tai-bdm", d, cham=cham, khoa_g2=g2, trach_nhiem=tn, mo_khoa=lambda s, o: {},
                     tu_choi_khoa=lambda s, o: {"G1": "CHUA_DO lúc x: ô ⚪"})
    g1 = next(r for r in kq["cong"] if r["gate"] == "G1")
    assert g1["da_khoa"] is False and g1["da_khoa_song"] is True and g1["tu_choi_khoa"]
    assert g1["vi_tri"] == B.KHAU_CAN_HOAN_THIEN and "chuan_khoa.py kiem" in g1["ghi_chu"]
    assert kq["khau_dang_mo"] == "G1" and kq["danh_sach_khoa"] == []  # G2 READY không được trình ký
    chua = B.khau_truoc_chua_khoa("de-tai-bdm", "G2", d, cham=cham, khoa_g2=g2, mo_khoa=lambda s, o: {},
                                  tu_choi_khoa=lambda s, o: {"G1": "x"})
    assert [c["gate"] for c in chua] == ["G1"]


def test_buoc_dang_mo_khong_tu_choi_thi_nhu_cu(tmp_path):
    cham, g2, tn = _bo_do()
    kq = B.phan_tich("de-tai-bdm", _thu_muc(tmp_path), cham=cham, khoa_g2=g2, trach_nhiem=tn,
                     mo_khoa=lambda s, o: {}, tu_choi_khoa=lambda s, o: {})
    assert kq["khau_dang_mo"] == "G2" and [m["gate"] for m in kq["danh_sach_khoa"]] == ["G2"]


def test_buoc_dang_mo_doc_so_tu_choi_that(tmp_path):
    d = tmp_path / "out"
    assert B._tu_choi_that(ST, d) == {}
    _ghi(d / "qms" / "SO_KHOA.json", json.dumps({"cong": {}, "tu_choi": {"G1": {"ket": "CHUA_DO", "luc": "t",
                                                                               "ly_do": ["ô ⚪ A", "ô ⚪ B"]}}}))
    tc = B._tu_choi_that(ST, d)
    assert list(tc) == ["G1"] and "ô ⚪ A" in tc["G1"]
    _ghi(d / "qms" / "SO_KHOA.json", json.dumps({"cong": {}, "tu_choi": ["G1"]}))
    with pytest.raises(ValueError):
        B._tu_choi_that(ST, d)


def test_buoc_dang_mo_so_tu_choi_hong_la_khong_do_duoc(tmp_path):
    cham, g2, tn = _bo_do()

    def hong(s, o):
        raise ValueError("sổ hỏng")

    kq = B.phan_tich("de-tai-bdm", _thu_muc(tmp_path), cham=cham, khoa_g2=g2, trach_nhiem=tn,
                     mo_khoa=lambda s, o: {}, tu_choi_khoa=hong)
    assert next(r for r in kq["cong"] if r["gate"] == "G0")["da_khoa"] is None
