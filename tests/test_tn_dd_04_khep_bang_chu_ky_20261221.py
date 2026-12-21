"""TN-DD-04 khép bằng CHÍNH chữ ký Hội đồng Y đức G2 + nhãn chuẩn khoá của gói ký trên governor (21/12/2026).

Lỗi có thật (kiểm tra toàn diện hệ nghiên cứu 21/12): FINER «đạo đức» G0 của C1a ghi «ĐẠT CÓ ĐIỀU KIỆN» (biện pháp
riêng tư ở khâu ghép mốc HIS). `chuan_khoa.KHAU_PHEP_DO` giao ô TN-DD-04 cho G2 vì điều kiện chỉ khép khi Hội đồng Y
đức duyệt biện pháp — nhưng phép đo chỉ đọc chữ G0 nên ô ⚪ MÃI MÃI: chuẩn khoá gói ký G2 (`--truoc-ky`) không bao
giờ DAT ⇒ theo NTD-00 gói không bao giờ được trình; kể cả khi Hội đồng đã ký, ô vẫn ⚪ ⇒ G2 không bao giờ khoá được.
Vòng khoá chết. Cùng lượt: governor in «ba trục 🟢 đạt» cạnh gói có chuẩn khoá ⚪ (N4 — hai thước đo hai màu).

Fixture tự dựng, ngoại tuyến; chữ ký G2 tiêm qua monkeypatch — không đọc/ghi sổ cái thật, không cần khoá ký."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import chuan_khoa as CK  # noqa: E402
import gate_contract as GC  # noqa: E402
import governor_nghien_cuu as GOV  # noqa: E402
import ho_tro_nam_truc_20261210 as NT5  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402

ST = "de-tai-tn-dd-04"
DIEU_KIEN = "ĐẠT CÓ ĐIỀU KIỆN — rủi ro đã cân nhắc, xử lý theo đề cương: riêng tư ở khâu ghép mốc HIS"


class _Ctx:
    """Ngữ cảnh tối thiểu cho `tn_dd_04`: chỉ cần gate_params G0 và câu trả lời «G2 đã ký chưa»."""

    def __init__(self, gia_tri, ky=False):
        self.gp = {"G0": {"finer_ethical": gia_tri}} if gia_tri is not None else {}
        self._ky = ky
        self.goi_ky = 0

    def g2_da_ky(self):
        self.goi_ky += 1
        return self._ky


# ───────────────────────────────────────────────────────────────────────────── phép đo TN-DD-04
def test_dat_co_dieu_kien_chua_ky_la_cho_chinh_chu_ky_g2():
    k = T.tn_dd_04(_Ctx(DIEU_KIEN, ky=False))
    assert k.trang_thai == T.CHUA_DO
    assert k.chi_tiet[0].startswith(f"{T.CHO_CHU_KY_KHAU} G2")


def test_dat_co_dieu_kien_da_ky_g2_thi_xanh():
    k = T.tn_dd_04(_Ctx(DIEU_KIEN, ky=True))
    assert k.trang_thai == T.XANH and "chữ ký Hội đồng Y đức G2 còn hiệu lực" in k.chi_tiet[0]


def test_khong_kiem_duoc_chu_ky_thi_chua_do_khong_mang_tien_to():
    k = T.tn_dd_04(_Ctx(DIEU_KIEN, ky=RuntimeError("sổ cái hỏng")))
    assert k.trang_thai == T.CHUA_DO and not k.chi_tiet[0].startswith(T.CHO_CHU_KY_KHAU)


@pytest.mark.parametrize("gia_tri, mong", [
    ("ĐẠT — hồi cứu, rủi ro tối thiểu", T.XANH), ("KHÔNG ĐẠT — nguy cơ không biện minh được", T.DO),
    (None, T.CHUA_DO), ("[CẦN CHỦ NHIỆM CHỐT]", T.CHUA_DO), (True, T.XANH), (False, T.DO)])
def test_gia_tri_khac_khong_hoi_chu_ky(gia_tri, mong):
    """Chỉ «ĐẠT CÓ ĐIỀU KIỆN» mới hỏi chữ ký G2; G0 chưa chốt vẫn ⚪ thường (không tiền tố — vẫn chặn gói)."""
    c = _Ctx(gia_tri, ky=True)
    k = T.tn_dd_04(c)
    assert k.trang_thai == mong and c.goi_ky == 0
    assert not any(str(x).startswith(T.CHO_CHU_KY_KHAU) for x in k.chi_tiet)


def test_g2_da_ky_hoi_dung_tep_ho_so_dao_duc(tmp_path, monkeypatch):
    """Cùng tệp đích chữ ký G2 mà G5 dùng (`G2_A3_ETHICS_PACKAGE_<mã>.md`), repo_root suy từ thư mục đề tài."""
    hoi = []
    monkeypatch.setattr(GC, "ledger_approved", lambda g, st, tep, repo_root=None: hoi.append((g, st, tep, repo_root))
                        or True)
    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)
    ctx = T.NguCanh(out, ST)
    assert ctx.g2_da_ky() is True
    g, st, tep, goc = hoi[0]
    assert (g, st, Path(tep).name, Path(goc)) == ("G2", ST, f"G2_A3_ETHICS_PACKAGE_{ST}.md", tmp_path.resolve())


# ───────────────────────────────────────────────────────────────────────────── chuẩn khoá: trục ma trận
def _pd(ma="TN-DD-04", tt="chua_do", ct=None):
    mac_dinh = [f"{T.CHO_CHU_KY_KHAU} G2 — x", DIEU_KIEN]
    return {"ma": ma, "trang_thai": tt, "chi_tiet": ct if ct is not None else mac_dinh}


def _mt(*pds, phan="cauhoi", cot="dao_duc"):
    return {"o": {phan: {cot: {"phep_do": list(pds)}}}}


def test_ma_tran_truoc_ky_cho_chinh_chu_ky_la_ghi_chu():
    kq = CK.truc_ma_tran(_mt(_pd()), "G2", truoc_ky=True)
    assert kq["ket"] == CK.DAT and kq["chua_do"] == [] and kq["ghi_chu"][0].startswith("trước khi ký: TN-DD-04")


def test_ma_tran_khi_khoa_van_cho_do():
    """Không phải kiểm trước ký (tức đang khoá) mà chưa có chữ ký ⇒ ô vẫn ⚪ — khoá không ghi."""
    kq = CK.truc_ma_tran(_mt(_pd()), "G2")
    assert kq["ket"] == CK.CHUA_DO and kq["chua_do"][0].startswith("TN-DD-04 [cauhoi×dao_duc]")


@pytest.mark.parametrize("pd, gate", [
    (_pd(ct=["chưa chốt"]), "G2"),                                   # G0 chưa chốt: ⚪ thường
    (_pd(ct=[f"{T.CHO_CHU_KY_KHAU} G4 — x"]), "G2"),                 # tiền tố đúng nhưng khâu khác
    (_pd(tt="do"), "G2"),                                            # 🔴 không bao giờ thành ghi chú
    (_pd(ma="TN-QC-10"), "G2"),                                      # mã khác mang cùng tiền tố
    (_pd(), "G4"),                                                   # TN-DD-04 không thuộc G4
])
def test_cho_chinh_chu_ky_chi_dung_ca(pd, gate):
    assert CK.cho_chinh_chu_ky(pd, gate) is False


def test_cho_chinh_chu_ky_dung_ca():
    assert CK.cho_chinh_chu_ky(_pd(), "G2") is True


def test_ma_tran_truoc_ky_o_cho_thuong_van_chan():
    kq = CK.truc_ma_tran(_mt(_pd(ct=["chưa chốt"])), "G2", truoc_ky=True)
    assert kq["ket"] == CK.CHUA_DO


# ───────────────────────────────────────────────────────────────────────────── chuẩn khoá: trục năm trục
def _nam(truoc_ky):
    truc = {"ba_truc": CK._truc(), "trich_dan": CK._truc(), "nhat_quan": CK._truc()}
    return CK.truc_nam_truc("G2", NT5.tk_dat("G2"), _mt(_pd()), truc, truoc_ky=truoc_ky)


def test_nam_truc_dao_duc_truoc_ky_khong_con_cho_do():
    assert _nam(True)["nam"]["dao_duc"]["ket"] == CK.DAT


def test_nam_truc_dao_duc_khi_khoa_van_cho_do():
    assert _nam(False)["nam"]["dao_duc"]["ket"] == CK.CHUA_DO


# ───────────────────────────────────────────────────────────────────────────── governor: nhãn chuẩn khoá (N4)
@pytest.mark.parametrize("ket, chu", [
    ("DAT", "được trình"), ("CHUA_DAT", "chưa trình"), ("CHUA_DO", "chưa trình"), ("KHONG_DO", "chưa trình"),
    (None, "chưa trình")])
def test_nhan_chuan_khoa_goi_ky(ket, chu):
    g = {"gate": "G2", "chuan_khoa": {"ket": ket}} if ket else {"gate": "G2"}
    nhan = GOV.nhan_chuan_khoa(g)
    assert chu in nhan and ("được trình" not in nhan or ket == "DAT")


def test_giai_thich_neu_chuan_khoa_canh_ba_truc():
    kq = {"ket_luan": "CO_VIEC_HE", "goi_ky": [{"gate": "G2", "ba_truc": {"ket": "DAT"},
                                               "chuan_khoa": {"ket": "CHUA_DO"}}]}
    dong = [x for x in GOV.giai_thich(kq) if x.startswith("gói ký")][0]
    assert "G2=DAT/chuẩn khoá CHUA_DO" in dong
