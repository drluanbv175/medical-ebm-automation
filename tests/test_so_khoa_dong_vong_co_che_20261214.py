"""Đóng vòng theo cơ chế (14/12/2026 — dự thảo chờ bác sĩ duyệt, gói TQ-11) cho chỉ tiêu hiệu lực biện pháp khoá.

Lời bác sĩ 03/12/2026: «Nếu một lỗi hệ thống cùng loại tái diễn thì Research Governor báo đỏ. Chỉ tiêu: không còn lần mở
khoá nào do lỗi hệ thống.» Luật kiểm ở đây:
- lần mở do lỗi hệ thống sau mốc ⇒ 🔴 cho tới khi cơ chế của nó có biện pháp hiệu lực SAU lần mở (đóng vòng);
- mã hứng LH-04 không có biện pháp ⇒ chỉ đóng vòng khi GẮN (sự kiện GAN_CO_CHE nối đuôi) sang cơ chế đã có biện pháp;
- xảy ra khi biện pháp của cơ chế đã hiệu lực ⇒ biện pháp hỏng ⇒ 🔴 tới khi thêm mốc TĂNG CƯỜNG;
- hai lần LH-04 không phải «cùng loại»; chỉ tiêu nguyên văn luôn in kèm số thật (đóng vòng không xoá lần lỗi);
- bản ghi gắn sai dạng/sửa tay ⇒ bỏ qua (vẫn 🔴). Fixture tự dựng trong thư mục tạm, ngoại tuyến, đồng hồ do test giữ.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import phan_tich_tac_dong as PTD  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

ST1 = "de-tai-mot"
ST2 = "de-tai-hai"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}
TRUOC = "2026-12-02T08:00:00Z"        # trước mốc biện pháp chung 03/12
LUC_LOI = "2026-12-14T10:00:00Z"      # sau mốc chung, TRƯỚC biện pháp LH-05
SAU_LH05 = "2026-12-15T08:00:00Z"     # sau khi biện pháp LH-05 có hiệu lực
CHOT = ["tests/test_so_khoa_dong_vong_co_che_20261214.py"]
BC = ["pr:#653", "commit:b4360717"]
BS = {"loai": "quyet_dinh_bac_si", "loi_bac_si": "Duyệt cả hai (Recommended)"}


def _lh(ma: str = "LH-04", mo_ta: str = "G0 soạn từ tóm tắt") -> dict:
    return {"loai": "loi_he_thong", "ma_loi": ma, "mo_ta": mo_ta}


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


@pytest.fixture(autouse=True)
def _ngoai_tuyen(monkeypatch):
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": [], "bam": "dat"})
    monkeypatch.setattr(PTD, "_thong_so_that", lambda s, o: [])
    monkeypatch.setattr(PTD, "_so_cai_that", lambda o: {})
    # Ghim bộ mốc biện pháp của KỊCH BẢN test (mốc chung 03/12 + LH-05): mốc thật được THÊM khi tăng cường một cơ chế
    # (vd LH-01 ngày 14/12 — CAPA-20261214-02); kịch bản ở đây dựng lỗi ở giờ cố định nên không được đổi theo sổ thật.
    # Mốc thật có chốt riêng: tests/test_so_khoa_tang_cuong_lh01_20261214.py.
    monkeypatch.setattr(K, "BIEN_PHAP_TU", {"LH-01": [K.MOC_BIEN_PHAP], "LH-02": [K.MOC_BIEN_PHAP],
                                            "LH-03": [K.MOC_BIEN_PHAP], "LH-05": ["2026-12-14T11:32:59Z"]})


@pytest.fixture()
def dong_ho(monkeypatch):
    gio = [TRUOC]
    monkeypatch.setattr(Q, "bay_gio", lambda: gio[0])
    return gio


def _dung_de_tai(goc: Path, st: str) -> Path:
    out = goc / "exports" / st
    _ghi(out / "study_meta.json", json.dumps({"gate_params": {"G0": {"pico": "P"}}}, ensure_ascii=False))
    _ghi(out / "G0_A1_PICO.md", "PICO đã chốt\n")
    _ghi(out / "G1_A2.md", "thiết kế\n")
    _ghi(out / "G3_A6.md", "cỡ mẫu\n")
    q = Q.thu_muc_qms(st, goc)
    K.chup(q, out, st, TN, ghi=True, trang_thai=lambda s, o: {g: g in ("G0", "G1", "G3") for g in Q.CONG})
    return q


@pytest.fixture()
def goc(tmp_path, dong_ho):
    _dung_de_tai(tmp_path, ST1)
    _dung_de_tai(tmp_path, ST2)
    return tmp_path


def _capa(q: Path, st: str, vd: str = "VD-09") -> str:
    ma = C.mo(q, {"muc_do": "chinh", "loai_van_de": vd,
                  "nguon_phat_hien": {"loai": "nguoi", "tham_chieu": "kiểm thử đóng vòng"},
                  "pham_vi": {"loai": "de_tai", "study": st, "cong": ["G0"], "nguyen_tac": [], "rui_ro": []},
                  "van_de": {"mo_ta": "cần sửa G0 đã khoá", "can_cu": [{"loai": "tieu_chi", "gia_tri": "X"}]}},
             TN, study=st)["ma"]
    C.tac_dong(q, ma, TN)
    return ma


def _mo(q: Path, gate: str, ma: str, nn: dict) -> int:
    K.mo(q, gate, ma, TN, "sửa", nguyen_nhan=nn)
    return [s for s in V.doc(q) if s.get("loai") == "MO_KHOA"][-1]["stt"]


def _hai_lan_lh04(goc: Path, dong_ho) -> tuple:
    """Như 14/12: cùng một nguyên nhân gốc phát hiện ở HAI đề tài, ghi mã hứng LH-04 (chưa có biện pháp)."""
    q1, q2 = Q.thu_muc_qms(ST1, goc), Q.thu_muc_qms(ST2, goc)
    ma1, ma2 = _capa(q1, ST1), _capa(q2, ST2)
    dong_ho[0] = LUC_LOI
    return q1, q2, ma1, ma2, _mo(q1, "G0", ma1, _lh()), _mo(q2, "G0", ma2, _lh())


def _exports(goc: Path) -> Path:
    return goc / "exports"


# ───────────────────────────────────────────────────────────────────────────── chưa gắn: đỏ, không gọi là tái diễn
def test_lh04_chua_gan_la_do_khong_goi_tai_dien(goc, dong_ho):
    _hai_lan_lh04(goc, dong_ho)
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DAT" and len(kq["do"]) == 2 and kq["da_dong_vong"] == []
    assert all("chưa có biện pháp hiệu lực sau lần mở" in x and "gan-co-che" in x for x in kq["do"])
    assert not any("TÁI DIỄN" in x for x in kq["do"])  # mã hứng không phải MỘT cơ chế
    assert kq["lap_lai_cung_loai"] == {}
    assert kq["chi_tieu_goc"]["thuc_te"] == 2 and kq["chi_tieu_goc"]["dat"] is False


# ───────────────────────────────────────────────────────────────────────────── gắn ⇒ đóng vòng, số thật vẫn in
def test_gan_co_che_dong_vong_va_van_in_so_that(goc, dong_ho):
    q1, q2, ma1, ma2, s1, s2 = _hai_lan_lh04(goc, dong_ho)
    dong_ho[0] = SAU_LH05
    n = len(V.doc(q1))
    kho = K.gan_co_che(q1, s1, "LH-05", CHOT, BC, TN, goc=ROOT)
    assert kho["da_ghi"] is False and len(V.doc(q1)) == n  # chạy khô không ghi
    K.gan_co_che(q1, s1, "LH-05", CHOT, BC, TN, goc=ROOT, ghi=True)
    K.gan_co_che(q2, s2, "LH-05", CHOT, BC, TN, goc=ROOT, ghi=True)
    ev = [s for s in V.doc(q1) if s.get("loai") == "GAN_CO_CHE"]
    assert len(ev) == 1 and ev[0]["chi_tiet"]["ma_loi_cu"] == "LH-04"
    assert [s for s in V.doc(q1) if s.get("stt") == s1][0]["chi_tiet"]["nguyen_nhan"]["ma_loi"] == "LH-04"  # gốc giữ
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "DAT" and kq["do"] == [] and len(kq["da_dong_vong"]) == 2
    assert all("LH-04→LH-05" in x and "ĐÃ ĐÓNG VÒNG" in x for x in kq["da_dong_vong"])
    assert kq["theo_co_che"] == {"LH-05": sorted([f"{ST1} {ma1}", f"{ST2} {ma2}"])}
    assert kq["chi_tieu_goc"] == {"mo_ta": K.CHI_TIEU_GOC, "thuc_te": 2, "dat": False}


# ───────────────────────────────────────────────────────────────────────────── tái diễn SAU biện pháp ⇒ đỏ
def test_tai_dien_sau_bien_phap_la_do_toi_khi_tang_cuong(goc, dong_ho, monkeypatch):
    q1, q2, ma1, ma2, s1, s2 = _hai_lan_lh04(goc, dong_ho)
    dong_ho[0] = SAU_LH05
    K.gan_co_che(q1, s1, "LH-05", CHOT, BC, TN, goc=ROOT, ghi=True)
    K.gan_co_che(q2, s2, "LH-05", CHOT, BC, TN, goc=ROOT, ghi=True)
    ma3 = _capa(q1, ST1)
    _mo(q1, "G1", ma3, _lh("LH-05", "lại soạn G1 từ tóm tắt"))
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DAT"
    (do,) = kq["do"]
    assert "TÁI DIỄN cùng loại" in do and f"{ST2} {ma2}" in do and "CHƯA hiệu lực" in do
    assert K.BIEN_PHAP_TU["LH-05"][0] in do
    # tăng cường = THÊM mốc mới (không sửa mốc cũ) ⇒ lần tái diễn đóng vòng, ghi rõ đã tăng cường
    monkeypatch.setitem(K.BIEN_PHAP_TU, "LH-05", K.BIEN_PHAP_TU["LH-05"] + ["2026-12-16T00:00:00Z"])
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "DAT" and kq["do"] == []
    assert any("TĂNG CƯỜNG" in x and "TÁI DIỄN" in x for x in kq["da_dong_vong"])
    assert kq["chi_tieu_goc"]["thuc_te"] == 3


def test_co_che_co_bien_phap_xay_ra_sau_moc_la_do(goc, dong_ho, monkeypatch):
    # 20/12/2026: LH-01 là lỗi lọt khoá — giờ lỗi = lần khoá (TRUOC 02/12) ⇒ biện pháp «đã hiệu lực» phải có trước đó
    monkeypatch.setitem(K.BIEN_PHAP_TU, "LH-01", ["2026-12-01T00:00:00Z"])
    q1 = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q1, ST1)
    dong_ho[0] = LUC_LOI
    _mo(q1, "G0", ma, _lh("LH-01", "khoá khi ô ⚪"))
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DAT" and "đã hiệu lực từ" in kq["do"][0] and "TÁI DIỄN" not in kq["do"][0]


# ───────────────────────────────────────────────────────────────────────────── gắn: các đường từ chối
def test_gan_co_che_tu_choi(goc, dong_ho):
    q1, q2, ma1, ma2, s1, s2 = _hai_lan_lh04(goc, dong_ho)
    stt_bs = _mo(q1, "G1", ma1, BS)  # lần mở do quyết định bác sĩ
    with pytest.raises(ValueError, match="chỉ mã hứng"):
        K.gan_co_che(q1, stt_bs, "LH-05", CHOT, BC, TN, goc=ROOT)
    with pytest.raises(ValueError, match="không có sự kiện"):
        K.gan_co_che(q1, 10_000, "LH-05", CHOT, BC, TN, goc=ROOT)
    for dich in ("LH-04", "LH-01"):  # mã hứng / cơ chế chỉ có biện pháp TRƯỚC lần mở
        with pytest.raises(ValueError, match="chưa có biện pháp hiệu lực SAU"):
            K.gan_co_che(q1, s1, dich, CHOT, BC, TN, goc=ROOT)
    with pytest.raises(ValueError, match="thiếu: tests/khong_co.py"):
        K.gan_co_che(q1, s1, "LH-05", ["tests/khong_co.py"], BC, TN, goc=ROOT)
    with pytest.raises(ValueError, match="--chot"):
        K.gan_co_che(q1, s1, "LH-05", [" "], BC, TN, goc=ROOT)
    with pytest.raises(ValueError, match="bằng chứng"):
        K.gan_co_che(q1, s1, "LH-05", CHOT, ["  "], TN, goc=ROOT)
    K.gan_co_che(q1, s1, "LH-05", CHOT, BC, TN, goc=ROOT, ghi=True)
    with pytest.raises(ValueError, match="đã gắn"):
        K.gan_co_che(q1, s1, "LH-05", CHOT, BC, TN, goc=ROOT, ghi=True)


def test_gan_tu_choi_lan_mo_truoc_moc_va_co_che_da_co_ma(goc, dong_ho):
    q1, q2 = Q.thu_muc_qms(ST1, goc), Q.thu_muc_qms(ST2, goc)
    s_truoc = _mo(q1, "G0", _capa(q1, ST1), _lh())  # đồng hồ đang TRUOC
    dong_ho[0] = LUC_LOI
    s_lh01 = _mo(q2, "G0", _capa(q2, ST2), _lh("LH-01", "khoá khi ô ⚪"))
    for q, stt in ((q1, s_truoc), (q2, s_lh01)):
        with pytest.raises(ValueError, match="chỉ mã hứng"):
            K.gan_co_che(q, stt, "LH-05", CHOT, BC, TN, goc=ROOT)


def test_lan_mo_sau_bien_phap_khong_gan_duoc(goc, dong_ho):
    q1 = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q1, ST1)
    dong_ho[0] = SAU_LH05
    stt = _mo(q1, "G0", ma, _lh())
    with pytest.raises(ValueError, match="chưa có biện pháp hiệu lực SAU"):
        K.gan_co_che(q1, stt, "LH-05", CHOT, BC, TN, goc=ROOT)


# ───────────────────────────────────────────────────────────────────────────── bản ghi sửa tay sai dạng ⇒ bỏ qua
@pytest.mark.parametrize("sua", [
    {"bien_phap_tu": "2026-12-20T00:00:00Z"},   # mốc không có trong sổ biện pháp
    {"ma_loi": "LH-04"},                         # gắn về mã hứng
    {"chot": []},                                # không chốt máy
    {"bang_chung": [""]},                        # bằng chứng rỗng
    {"stt_mo": 1},                               # trỏ sai lần mở
])
def test_gan_sua_tay_sai_dang_khong_dong_vong(goc, dong_ho, sua):
    q1, q2, ma1, ma2, s1, s2 = _hai_lan_lh04(goc, dong_ho)
    ct = dict({"stt_mo": s1, "ma_loi_cu": "LH-04", "ma_loi": "LH-05", "bien_phap_tu": K.BIEN_PHAP_TU["LH-05"][0],
               "chot": CHOT, "bang_chung": BC}, **sua)
    V.ghi_su_kien(q1, "GAN_CO_CHE", "G0", TN, "gắn (sửa tay)", ct)
    kq = K.hieu_luc(_exports(goc), ST1)
    assert kq["ket"] == "KHONG_DAT" and kq["da_dong_vong"] == [] and len(kq["do"]) == 1


def test_gan_hop_le_thi_dong_vong_doi_chung(goc, dong_ho):
    """Đối chứng của phép thử trên: bản ghi ĐÚNG dạng thì đóng vòng (bắt được nhầm nhánh)."""
    q1, q2, ma1, ma2, s1, s2 = _hai_lan_lh04(goc, dong_ho)
    ct = {"stt_mo": s1, "ma_loi_cu": "LH-04", "ma_loi": "LH-05", "bien_phap_tu": K.BIEN_PHAP_TU["LH-05"][0],
          "chot": CHOT, "bang_chung": BC}
    V.ghi_su_kien(q1, "GAN_CO_CHE", "G0", TN, "gắn", ct)
    kq = K.hieu_luc(_exports(goc), ST1)
    assert kq["ket"] == "DAT" and len(kq["da_dong_vong"]) == 1


# ───────────────────────────────────────────────────────────────────────────── CLI
def test_cli_gan_co_che(goc, dong_ho, monkeypatch, capsys):
    q1, q2, ma1, ma2, s1, s2 = _hai_lan_lh04(goc, dong_ho)
    monkeypatch.setattr(Q, "thu_muc_de_tai", lambda study: goc / "exports" / study)
    monkeypatch.setattr(Q, "thu_muc_qms", lambda study, *a: goc / "exports" / study / Q.THU_MUC_QMS)
    lenh = ["gan-co-che", "--study", ST1, "--stt", str(s1), "--ma-loi", "LH-05", "--chot", CHOT[0],
            "--bang-chung", BC[0], "--vai", "agent", "--ma", "x"]
    assert K.main(lenh) == 0 and "chạy khô" in capsys.readouterr().out
    assert not [s for s in V.doc(q1) if s.get("loai") == "GAN_CO_CHE"]
    assert K.main(lenh + ["--ghi"]) == 0 and "đã ghi" in capsys.readouterr().out
    assert K.main(lenh + ["--ghi"]) != 0  # gắn lại bị từ chối
    with pytest.raises(SystemExit):
        K.main([*lenh[:5], "LH-04", *lenh[6:]])  # mã hứng không phải lựa chọn
