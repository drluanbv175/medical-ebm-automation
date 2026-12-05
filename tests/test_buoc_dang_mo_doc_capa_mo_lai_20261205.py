# -*- coding: utf-8 -*-
"""KHÂU CAPA KHAI «PHẢI MỞ LẠI» MÀ CHƯA MỞ PHIÊN BẢN MỚI không phải «đã khoá» (05/12/2026 — kiểm toán, việc N2).

Đo trên dữ liệu thật (chỉ đọc) của btm-dtd2-ngoai-tru-BVQY175: CAPA-20261203-01 ở DANG_KHAC_PHUC khai
`anh_huong.khau_phai_mo_lai` = G0, G1, G3; vết kiểm toán chỉ có MO_KHOA của CAPA đó cho G1 (G1 đã khoá lại v2). Ba
công cụ kể ba chuyện: `capa kiem` 🟡 đòi mở G0, G3; `buoc_dang_mo` báo G0 ✅ đã khoá, khâu đang mở G2; chốt thứ tự của
`approve_gate` (dùng `khau_truoc_chua_khoa`) vì thế cho ký G2 trên phiên bản G0 mà CAPA đã kết luận phải làm lại — trái
P-13 (bác sĩ 03/12/2026: «Một cổng đã khóa không bao giờ bị chỉnh sửa trực tiếp; nó chỉ được thay thế bằng một phiên
bản mới thông qua quy trình thay đổi có kiểm soát.»).

Test khoá HÀNH VI:
  • bộ đo tiêm vào: khâu phải mở lại ⇒ da_khoa False (giữ da_khoa_song), KHÂU CẦN HOÀN THIỆN với lệnh `so_khoa.py mo`
    đúng cổng + CAPA, chặn gói ký phía sau; đọc CAPA lỗi ⇒ cổng PASS thành không đo được (mã 2); chốt thứ tự coi khâu
    đó là chưa khoá; bản in không còn câu «chưa đạt chuẩn (DAT_TIEU_CHI, 0 việc)» và không bảo sửa thẳng nguồn;
  • bộ đo thật `_phai_mo_lai_that` trên CAPA + sổ khoá + vết kiểm toán thật (thư mục tạm): cùng phép đo với
    `capa.khau_chua_mo_theo_capa`; chỉ CAPA từ DANG_KHAC_PHUC; `ly_do_khong_mo` (người bớt) được tôn trọng; bản ghi
    CAPA hỏng / vết hỏng ⇒ ném lỗi; trọn đường `phan_tich` + `khau_truoc_chua_khoa` với bộ đọc sổ/CAPA thật;
  • `nguyen_tac_cong.thong_bao`: cổng chặn CHỈ vì CAPA phải mở lại không xin bác sĩ «cho qua» (việc hệ).
Dữ liệu tổng hợp, không PII, không gọi mạng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import pytest

_TESTS = Path(__file__).resolve().parent
_TOOLS = _TESTS.parent / "tools"
for _p in (str(_TOOLS), str(_TESTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import buoc_dang_mo as B  # noqa: E402
import capa as C  # noqa: E402
import phan_tich_tac_dong as PTD  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402

ST = "de-tai-phai-mo-lai"
CAPA = "CAPA-20991231-01"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}
DA_KHOA = ("G0", "G1", "G3")
PHAN_TICH = {
    "nguyen_nhan_goc": {"phuong_phap": "5_tai_sao", "chuoi": ["PICO đổi", "quyết định mới", "khâu sau đọc PICO"],
                        "ket_luan": "quyết định mới của bác sĩ đổi PICO"},
    "anh_huong": {"nguoi_tham_gia": False, "du_lieu": False, "ket_qua": True, "khau_phai_mo_lai": ["G0"]},
    "hieu_chinh_tuc_thi": "dừng sinh khâu sau tới khi sửa xong G0",
}
KHAC_PHUC = {
    "khac_phuc": [{"mo_ta": "sửa PICO tại G0", "khau": "G0", "xong": False}],
    "phong_ngua": [{"mo_ta": "chốt mở lại", "loai": "chot_may", "chot": "tests/test_x.py", "xong": False}],
}


# ───────────────────────────────────────────────────────────────────────────── phần 1 — bộ đo tiêm vào
def _thu_muc(tmp_path: Path) -> Path:
    d = tmp_path / "exports" / ST
    d.mkdir(parents=True)
    for g in B.CONG:
        (d / f"{g}_checkpoint.json").write_text("{}\n", encoding="utf-8", newline="\n")
    return d


def _bo_do(muc: Optional[Dict[str, str]] = None):
    """Giống BTM 05/12: G0, G1, G3 PASS (chấm sống) · G2 READY chờ ký · phần còn lại DRAFT."""
    muc = {"G0": "PASS", "G1": "PASS", "G2": "READY", "G3": "PASS", **(muc or {})}

    def cham(gate: str, study: str, out_dir: Path) -> Dict[str, Any]:
        m = muc.get(gate, "DRAFT")
        return {"muc": m, "status": f"{m}_GIA", "nguon": "song", "ly_do": "giả"}

    def khoa_g2(study: str, out_dir: Path):
        return False, "giả — chưa ký"

    def trach(study: str, gate: str, out_dir: Path) -> Dict[str, Any]:
        return {"ket_luan": "AGENT_XONG_CHO_NGUOI", "cho_nguoi": [{"id": f"{gate}-HUMAN-01", "vai": "PI"}],
                "agent_con_viec": [], "cho_cong_truoc": []}

    return cham, khoa_g2, trach


def _rong(s, o):
    return {}


def _phan_tich(d: Path, pm=None, mo=None, tc=None, muc=None):
    cham, g2, tn = _bo_do(muc)
    return B.phan_tich(ST, d, cham=cham, khoa_g2=g2, trach_nhiem=tn, mo_khoa=mo or _rong,
                       tu_choi_khoa=tc or _rong, phai_mo_lai=pm or _rong)


def _hang(kq, g):
    return next(r for r in kq["cong"] if r["gate"] == g)


def test_khong_co_capa_thi_nhu_cu(tmp_path):
    kq = _phan_tich(_thu_muc(tmp_path))
    assert kq["khau_dang_mo"] == "G2" and [m["gate"] for m in kq["danh_sach_khoa"]] == ["G2"]
    assert _hang(kq, "G0")["da_khoa"] is True and _hang(kq, "G0")["phai_mo_lai_capa"] is None


def test_khau_phai_mo_lai_la_khau_can_hoan_thien_va_chan_goi_ky(tmp_path):
    kq = _phan_tich(_thu_muc(tmp_path), pm=lambda s, o: {"G0": CAPA, "G3": CAPA})
    g0 = _hang(kq, "G0")
    assert g0["da_khoa"] is False and g0["da_khoa_song"] is True and g0["phai_mo_lai_capa"] == CAPA
    assert "PHẢI MỞ LẠI" in g0["ly_do_khoa"] and CAPA in g0["ly_do_khoa"]
    assert kq["khau_dang_mo"] == "G0" and kq["khau_can_hoan_thien"] == "G0" and kq["ma_thoat"] == 1
    assert g0["vi_tri"] == B.KHAU_CAN_HOAN_THIEN
    assert f"so_khoa.py mo --study {ST} --cong G0 --capa {CAPA}" in g0["ghi_chu"]
    assert "ly_do_khong_mo[G0]" in g0["ghi_chu"]  # đường người bớt khâu — máy không tự bớt
    assert kq["danh_sach_khoa"] == []  # G2 READY không được trình ký trên G0 phải làm lại
    assert _hang(kq, "G1")["vi_tri"] == B.KHOA_NGOAI_THU_TU
    assert _hang(kq, "G2")["vi_tri"] == B.CHUA_LAM_TIEP


def test_khau_phai_mo_lai_dung_sau_cho_ky_van_chan_tai_do(tmp_path):
    """Khâu phải mở lại nằm SAU gói ký (G3) và chấm sống không PASS: gói ký G2 giữ, G3 là khâu cần hoàn thiện với
    việc mở phiên bản mới (P-13 — không sửa thẳng nguồn của khâu còn trong sổ khoá)."""
    kq = _phan_tich(_thu_muc(tmp_path), pm=lambda s, o: {"G3": CAPA}, muc={"G3": "DRAFT"})
    assert [m["gate"] for m in kq["danh_sach_khoa"]] == ["G2"]
    g3 = _hang(kq, "G3")
    assert g3["vi_tri"] == B.KHAU_CAN_HOAN_THIEN and g3["phai_mo_lai_capa"] == CAPA
    assert f"--cong G3 --capa {CAPA}" in g3["ghi_chu"]


def test_dang_mo_boi_capa_uu_tien_hon_phai_mo_lai(tmp_path):
    kq = _phan_tich(_thu_muc(tmp_path), mo=lambda s, o: {"G0": CAPA}, pm=lambda s, o: {"G0": CAPA})
    g0 = _hang(kq, "G0")
    assert g0["mo_boi_capa"] == CAPA and g0["phai_mo_lai_capa"] is None
    assert "MỞ CÓ KIỂM SOÁT" in g0["ghi_chu"] and "so_khoa.py mo " not in g0["ghi_chu"]


def test_phai_mo_lai_uu_tien_hon_tu_choi_khoa(tmp_path):
    kq = _phan_tich(_thu_muc(tmp_path), pm=lambda s, o: {"G0": CAPA}, tc=lambda s, o: {"G0": "CHUA_DAT lúc x: y"})
    g0 = _hang(kq, "G0")
    assert g0["tu_choi_khoa"] is None and "so_khoa.py mo " in g0["ghi_chu"]


def test_doc_capa_loi_thi_cong_pass_khong_do_duoc(tmp_path):
    def hong(s, o):
        raise ValueError("vết kiểm toán hỏng (giả)")

    kq = _phan_tich(_thu_muc(tmp_path), pm=hong)
    g0 = _hang(kq, "G0")
    assert g0["da_khoa"] is None and "CAPA: ValueError" in g0["ly_do_khoa"]
    assert kq["khau_dang_mo"] == "G0" and kq["ma_thoat"] == 2


def test_chot_thu_tu_khau_coi_khau_phai_mo_lai_la_chua_khoa(tmp_path):
    d = _thu_muc(tmp_path)
    cham, g2, _tn = _bo_do()
    kw = {"cham": cham, "khoa_g2": g2, "mo_khoa": _rong, "tu_choi_khoa": _rong}
    assert B.khau_truoc_chua_khoa(ST, "G2", d, phai_mo_lai=_rong, **kw) == []
    chua = B.khau_truoc_chua_khoa(ST, "G2", d, phai_mo_lai=lambda s, o: {"G0": CAPA}, **kw)
    assert [c["gate"] for c in chua] == ["G0"] and "PHẢI MỞ LẠI" in chua[0]["ly_do"]


def test_ban_in_dung_ghi_chu_capa_khong_bao_sua_thang_nguon(tmp_path):
    out = B.in_bao_cao(_phan_tich(_thu_muc(tmp_path), pm=lambda s, o: {"G0": CAPA}))
    dong = next(x for x in out.splitlines() if x.startswith("KHÂU CẦN HOÀN THIỆN:"))
    assert f"--cong G0 --capa {CAPA}" in dong and "DAT_TIEU_CHI, 0 việc" not in dong
    assert "sửa/điền tại NGUỒN của G0" not in out


def test_ban_in_khau_mo_boi_capa_khong_con_cau_sai_nghia(tmp_path):
    """Cùng lỗi trình bày ở khâu đang mở bởi CAPA (03/12): dòng tóm tắt từng in «chưa đạt chuẩn (… 0 việc)»."""
    out = B.in_bao_cao(_phan_tich(_thu_muc(tmp_path), mo=lambda s, o: {"G1": CAPA}))
    dong = next(x for x in out.splitlines() if x.startswith("KHÂU CẦN HOÀN THIỆN:"))
    assert "MỞ CÓ KIỂM SOÁT" in dong and "0 việc" not in dong


# ───────────────────────────────────────────────────────────────────────────── phần 2 — CAPA/sổ/vết thật
@pytest.fixture()
def ngoai_tuyen(monkeypatch):
    """Chuẩn khoá DAT + nguồn đo tác động ngoại tuyến; `so_khoa.mo` nhận nguyên nhân mặc định."""
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": [], "bam": "dat"})
    monkeypatch.setattr(PTD, "_thong_so_that", lambda s, o: [])
    monkeypatch.setattr(PTD, "_so_cai_that", lambda o: {})
    goc = K.mo
    monkeypatch.setattr(K, "mo", lambda *a, **k: goc(*a, **{
        "nguyen_nhan": {"loai": "quyet_dinh_bac_si", "loi_bac_si": "duyệt sửa"}, **k}))


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def _q(g: Path) -> Path:
    return Q.thu_muc_qms(ST, g)


def _out(g: Path) -> Path:
    return g / "exports" / ST


@pytest.fixture()
def goc(tmp_path, ngoai_tuyen):
    out = _out(tmp_path)
    _ghi(out / "study_meta.json", json.dumps({"gate_params": {"G0": {"pico": "P"}}}, ensure_ascii=False))
    for g in B.CONG:
        _ghi(out / f"{g}_checkpoint.json", "{}\n")
    K.chup(_q(tmp_path), out, ST, TN, ghi=True, trang_thai=lambda s, o: {g: g in DA_KHOA for g in Q.CONG})
    return tmp_path


def _capa(q: Path, phan_tich: Optional[Dict[str, Any]] = None) -> str:
    nhap = {"muc_do": "chinh", "loai_van_de": "VD-07",
            "nguon_phat_hien": {"loai": "nguoi", "tham_chieu": "quyết định bác sĩ 05/12"},
            "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"], "nguyen_tac": [], "rui_ro": []},
            "van_de": {"mo_ta": "bác sĩ đổi PICO sau khi G0 đã khoá",
                       "can_cu": [{"loai": "tieu_chi", "gia_tri": "QUYET_DINH"}]}}
    ma = C.mo(q, nhap, TN, study=ST)["ma"]
    C.cap_nhat(q, ma, phan_tich or PHAN_TICH, TN)
    C.tac_dong(q, ma, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    return ma


def _toi_khac_phuc(q: Path, phan_tich: Optional[Dict[str, Any]] = None) -> str:
    ma = _capa(q, phan_tich)
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    return ma


def _khoa_lai(g: Path) -> None:
    K.chup(_q(g), _out(g), ST, TN, ghi=True, trang_thai=lambda s, o: {x: x in DA_KHOA for x in Q.CONG})


def test_that_chua_co_capa_la_rong(goc, tmp_path):
    assert B._phai_mo_lai_that(ST, _out(goc)) == {}
    assert B._phai_mo_lai_that(ST, tmp_path / "exports" / "khong-co") == {}


def test_that_chi_tinh_capa_tu_dang_khac_phuc(goc):
    q = _q(goc)
    ma = _capa(q)  # DA_PHAN_TICH: danh sách đã đầy G0, G1, G3 nhưng mở khoá là bước của khắc phục
    assert C.doc_capa(q, ma)["anh_huong"]["khau_phai_mo_lai"] == list(DA_KHOA)
    assert B._phai_mo_lai_that(ST, _out(goc)) == {}
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    assert B._phai_mo_lai_that(ST, _out(goc)) == {g: ma for g in DA_KHOA}


def test_that_khop_capa_khau_chua_mo_va_giam_khi_mo(goc):
    """Đúng hình dạng CAPA-20261203-01 của BTM: chỉ G1 được mở rồi khoá lại v2 ⇒ còn G0, G3."""
    q = _q(goc)
    ma = _toi_khac_phuc(q)
    K.mo(q, "G1", ma, TN, f"sửa G1 theo {ma}")
    assert B._phai_mo_lai_that(ST, _out(goc)) == {"G0": ma, "G3": ma}
    _khoa_lai(goc)  # khoá lại KHÔNG xoá dấu đã mở: MO_KHOA vẫn nằm trong vết
    pm = B._phai_mo_lai_that(ST, _out(goc))
    assert pm == {"G0": ma, "G3": ma}
    assert sorted(pm) == C.khau_chua_mo_theo_capa(q, C.doc_capa(q, ma))  # cùng phép đo với `capa kiem`
    for g in ("G0", "G3"):
        K.mo(q, g, ma, TN, f"sửa {g} theo {ma}")
    assert B._phai_mo_lai_that(ST, _out(goc)) == {}


def test_that_ton_trong_ly_do_khong_mo(goc):
    q = _q(goc)
    pt = dict(PHAN_TICH, anh_huong=dict(PHAN_TICH["anh_huong"], ly_do_khong_mo={
        "G1": "G1 không đọc PICO", "G3": "G3 sinh lại không đổi nội dung"}))
    ma = _toi_khac_phuc(q, pt)
    assert B._phai_mo_lai_that(ST, _out(goc)) == {"G0": ma}


def test_that_ban_ghi_capa_hong_nem_loi(goc):
    q = _q(goc)
    _toi_khac_phuc(q)
    _ghi(C.thu_muc_capa(q) / "CAPA-20991231-99.json", "{hỏng")
    with pytest.raises(ValueError, match="bản ghi CAPA hỏng"):
        B._phai_mo_lai_that(ST, _out(goc))


def test_that_vet_hong_nem_loi(goc):
    q = _q(goc)
    _toi_khac_phuc(q)
    tep = q / "VET_KIEM_TOAN.jsonl"
    dong = tep.read_text(encoding="utf-8").splitlines()
    sk = json.loads(dong[0])
    sk["ly_do"] = "sửa tay"
    _ghi(tep, "\n".join([json.dumps(sk, ensure_ascii=False)] + dong[1:]) + "\n")
    with pytest.raises(ValueError, match="vết kiểm toán hỏng"):
        B._phai_mo_lai_that(ST, _out(goc))


def test_tron_duong_voi_bo_doc_that(goc):
    """phan_tich + khau_truoc_chua_khoa với bộ đọc sổ khoá/từ chối/CAPA THẬT (chỉ chấm sống tiêm vào)."""
    q = _q(goc)
    ma = _toi_khac_phuc(q)
    K.mo(q, "G1", ma, TN, f"sửa G1 theo {ma}")
    _khoa_lai(goc)
    cham, g2, tn = _bo_do()
    kq = B.phan_tich(ST, _out(goc), cham=cham, khoa_g2=g2, trach_nhiem=tn)
    assert kq["khau_dang_mo"] == "G0" and kq["khau_can_hoan_thien"] == "G0" and kq["danh_sach_khoa"] == []
    assert _hang(kq, "G0")["phai_mo_lai_capa"] == ma and _hang(kq, "G1")["phai_mo_lai_capa"] is None
    # G3 cũng phải mở lại ⇒ không còn là «khoá ngoài thứ tự» mà là khâu chưa được làm tiếp
    assert _hang(kq, "G3")["phai_mo_lai_capa"] == ma and _hang(kq, "G3")["vi_tri"] == B.CHUA_LAM_TIEP
    chua = B.khau_truoc_chua_khoa(ST, "G2", _out(goc), cham=cham, khoa_g2=g2)
    assert [c["gate"] for c in chua] == ["G0"]


# ───────────────────────────────────────────────────────────────────────────── phần 3 — thông báo cổng chặn
def _ly_capa(g: str) -> str:
    return f"CAPA {CAPA} (chinh, DANG_KHAC_PHUC) còn mở ở {g}"


def test_thong_bao_khong_xin_cho_qua_khi_chi_chan_vi_capa_phai_mo_lai(monkeypatch, tmp_path):
    """Đo trên BTM sau vá (chỉ đọc): `thong_bao` báo G0 (khâu cần hoàn thiện) và G1 (khoá ngoài thứ tự) bị chặn CHỈ vì
    «CAPA … còn mở» ⇒ hòm việc xin bác sĩ «cho qua» cho đúng việc HỆ phải làm (mở phiên bản mới theo CAPA). Lý do khác
    (khoá bị phá) vẫn báo; CAPA khác vẫn báo."""
    import nguyen_tac_cong as N

    hang = [{"gate": "G0", "vi_tri": B.KHAU_CAN_HOAN_THIEN, "mo_boi_capa": None, "phai_mo_lai_capa": CAPA},
            {"gate": "G1", "vi_tri": B.KHOA_NGOAI_THU_TU, "mo_boi_capa": None, "phai_mo_lai_capa": None},
            {"gate": "G3", "vi_tri": B.KHOA_NGOAI_THU_TU, "mo_boi_capa": None, "phai_mo_lai_capa": None},
            {"gate": "G4", "vi_tri": B.KHOA_NGOAI_THU_TU, "mo_boi_capa": None, "phai_mo_lai_capa": None}]
    ly = {"G0": [_ly_capa("G0")], "G1": [_ly_capa("G0, G1")],
          "G3": [_ly_capa("G0"), "G3: KHOÁ BỊ PHÁ — nội dung đổi"],
          "G4": ["CAPA CAPA-20991231-02 (chinh, DANG_KHAC_PHUC) còn mở ở G4"]}
    monkeypatch.setattr(B, "phan_tich", lambda study, out_dir: {"cong": hang})
    monkeypatch.setattr(N, "trinh_ky", lambda study, g, out_dir: {"trang_thai": "CHUA_DUOC_TRINH",
                                                                  "ly_do_chan": ly[g]})
    assert [x["gate"] for x in N.thong_bao(ST, tmp_path)] == ["G3", "G4"]


def test_thong_bao_tach_nhieu_ma_capa(monkeypatch, tmp_path):
    import nguyen_tac_cong as N

    hai = "CAPA-20991231-02"
    hang = [{"gate": "G0", "vi_tri": B.KHAU_CAN_HOAN_THIEN, "mo_boi_capa": None,
             "phai_mo_lai_capa": f"{CAPA}, {hai}"}]
    monkeypatch.setattr(B, "phan_tich", lambda study, out_dir: {"cong": hang})
    monkeypatch.setattr(N, "trinh_ky", lambda study, g, out_dir: {
        "trang_thai": "CHUA_DUOC_TRINH",
        "ly_do_chan": [_ly_capa("G0"), f"CAPA {hai} (nhe, DANG_KHAC_PHUC) còn mở ở G0"]})
    assert N.thong_bao(ST, tmp_path) == []
