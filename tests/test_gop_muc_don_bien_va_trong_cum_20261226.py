"""26/12/2026 — hai chỗ kế hoạch phân tích hứa mà đặc tả G6 không khai được:

• Bảng đơn biến gộp mức thưa: quy tắc «mức dưới N phiếu gộp vào mức liền kề» không có khoá nào để khai, và phép gộp sẵn
  có chạy mọi bước cùng lúc nên chuỗi 1 → 2 → 3 để người mức 1 nằm lại ở mã 2.
• Độ nhạy tách phơi nhiễm trong từng cụm: SAP viết «phiếu thiếu mã là một cụm riêng» thì chốt đối chiếu đòi khai quy
  tắc, chốt đặc tả từ chối — không đặc tả nào qua được cả hai.

Dữ liệu sinh ngẫu nhiên, không có dữ liệu người bệnh.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import chay_sap_g6 as CS6  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from test_phan_tich_sap_bo_sung_20261122 import _SC4, CHINH, _dac_ta, _de_tai  # noqa: E402 — đề tài giả

BAC = {"1": "2", "2": "3", "5": "4", "4": "3"}  # biến thứ bậc năm mức, gộp dần về mức giữa
CH = {"ket_cuc": "g1", "kieu_ket_cuc": "thu_tu", "yeu_to_phan_loai": ["hoc", "nghe"], "so_lap": 50,
      "nguong_hai_long": 4,
      "gop_muc_thua": {"hoc": {"toi_thieu": 60, "dich": BAC}, "nghe": {"toi_thieu": 60, "dich": {"*": "9"}}}}
RIENG = {"thieu_ma": "cum_rieng"}


def _cot(**dem) -> pd.Series:
    return pd.Series([float(k[1:]) for k, n in dem.items() for _ in range(n)])


# ─────────────────────────────── gộp theo chuỗi ───────────────────────────────
@pytest.mark.parametrize("dem,sau", [
    (dict(m1=10, m2=20, m3=200, m4=70, m5=65), {3: 230, 4: 70, 5: 65}),     # mức 2 vẫn thưa sau khi nhận mức 1
    (dict(m1=10, m2=55, m3=200, m4=70, m5=65), {2: 65, 3: 200, 4: 70, 5: 65}),  # nhận mức 1 rồi thì đủ: dừng ở 2
    (dict(m1=10, m3=200, m4=30, m5=40), {3: 210, 4: 70}),                   # mức 2 không có người; 5 vào 4 thì đủ
    (dict(m1=10, m2=80, m3=5, m4=70, m5=65), {2: 90, 3: 5, 4: 70, 5: 65}),  # mức nhận cuối thưa: giữ, phải nói ra
])
def test_gop_theo_chuoi_tu_muc_ngoai_cung(dem, sau):
    s = _cot(**dem)
    moi, nk = P.gop_muc_thua_yeu_to(s, 60, BAC)
    assert {int(m): int(n) for m, n in moi.value_counts().items()} == sau and len(moi) == len(s)
    con_thua = [m for m, n in sau.items() if n < 60]
    assert [x for x in nk if "không nêu mức nhận" in x] == [
        f"mức {m} còn n = {sau[m]} < 60, quy tắc không nêu mức nhận" for m in con_thua]


def test_nhat_ky_noi_muc_da_gom():
    _, nk = P.gop_muc_thua_yeu_to(_cot(m1=10, m2=20, m3=200), 60, BAC)
    assert nk == ["gộp mức 1 (n = 10 < 60) vào 2", "gộp mức 2 (n = 30 < 60, đã gồm mức 1) vào 3"]


@pytest.mark.parametrize("dich,mau", [
    ({"1": "2", "2": "1"}, "quay vòng (1 → 2 → 1)"), ({"*": "9", "9": "1"}, "quay vòng (9 → 1 → 9)"),
    ({"1": "khac"}, "mã đích phải là số")])
def test_quy_tac_khong_co_muc_nhan_cuoi_bi_tu_choi(dich, mau):
    loi = P.kiem_cau_hinh("don_bien", dict(CH, gop_muc_thua={"hoc": {"toi_thieu": 60, "dich": dich}}))
    assert len(loi) == 1 and mau in loi[0]


# ─────────────────────────────── bảng đơn biến ───────────────────────────────
def _bo() -> pd.DataFrame:
    r = np.random.default_rng(5)
    hoc = np.repeat([1.0, 2, 3, 4, 5], [10, 20, 200, 70, 65])
    return pd.DataFrame({"hoc": r.permutation(hoc), "nghe": r.permutation(np.repeat([1.0, 2, 9], [300, 25, 40])),
                         "g1": r.integers(1, 6, len(hoc)).astype(float)})


def test_bang_don_bien_gop_truoc_khi_tinh_moi_so():
    df = _bo()
    assert P.kiem_cau_hinh("don_bien", CH) == []
    kq = P.don_bien(df, CH)
    tay = P.don_bien(df.assign(hoc=df["hoc"].replace({1.0: 3.0, 2.0: 3.0}), nghe=df["nghe"].replace({2.0: 9.0})),
                     {k: v for k, v in CH.items() if k != "gop_muc_thua"})
    assert kq["yeu_to"] == tay["yeu_to"]
    assert set(kq["yeu_to"]["hoc"]["theo_muc"]) == {"3", "4", "5"}
    assert set(kq["yeu_to"]["nghe"]["theo_muc"]) == {"1", "9"}
    assert kq["yeu_to"]["nghe"]["theo_muc"]["9"]["n"] == 65 and df["hoc"].nunique() == 5  # dữ liệu gốc còn nguyên
    van = "\n".join(G7._khoi_bs_don_bien(kq, {}, "G6"))
    assert ("`hoc`: gộp `hoc=1` (n = 10) vào `hoc=2` vì dưới 60 người, gộp `hoc=2` (n = 30, đã gồm `hoc=1`) vào "
            "`hoc=3`") in van
    assert "`nghe`: gộp `nghe=2` (n = 25) vào `nghe=9` vì dưới 60 người" in van


def test_nhom_tham_chieu_bi_gop_thi_muc_nhan_lam_tham_chieu():
    """Người của nhóm tham chiếu vẫn nằm trọn trong nhóm nhận; bản thảo phải nói nhóm nào."""
    kq = P.don_bien(_bo(), dict(CH, tham_chieu={"nghe": 2}))
    assert set(kq["yeu_to"]["nghe"]["cor_tho"]) == {"nghe_1"}
    assert list(kq["yeu_to"]["nghe"]["theo_muc"]) == ["9", "1"]
    assert kq["gop_muc_thua"]["nghe"][-1] == "nhóm tham chiếu là mức 9 (đã nhận mức 2)"
    ch = {"outcome": "g1", "x": "hoc", "x_phan_loai": True, "covariates": ["nghe"], "cum": "nghe",
          "phan_loai": ["nghe"], "bien_the": "yeu_to", "tham_chieu": {"hoc": 1}, "gop_muc_thua": CH["gop_muc_thua"]}
    nk = P.chuan_bi_r("thu_tu", ch, _bo())[3]
    assert nk["tham_chieu"]["hoc"] == 3 and "nhóm tham chiếu là mức 3 (đã nhận mức 1)" in nk["gop_muc_thua"]["hoc"]


def test_khai_gop_cho_bien_khong_co_trong_bang_bi_tu_choi():
    loi = P.kiem_cau_hinh("don_bien", dict(CH, gop_muc_thua={"khac": {"toi_thieu": 60, "dich": {"1": "2"}}}))
    assert loi == ["gop_muc_thua.khac: không phải yếu tố phân loại của bảng đơn biến này"]


# ─────────────────────────────── kế hoạch ↔ đặc tả ───────────────────────────────
def _sap(**muc) -> dict:
    return {"noi_dung": {"muc": {k[1:]: {"dong": [v]} for k, v in muc.items()}}}


CAU = "Ở bảng phân tích đơn biến (Bảng 3.5 đề cương), mức có dưới 60 phiếu được gộp với mức liền kề trước khi lập bảng"


@pytest.mark.parametrize("gop,mau", [
    (None, "không có gop_muc_thua"), ({"hoc": {"toi_thieu": 20, "dich": BAC}}, "ngưỡng 20"),
    (CH["gop_muc_thua"], None)])
def test_ke_hoach_dinh_nguong_gop_thi_dac_ta_phai_khai(gop, mau):
    ch = {k: v for k, v in CH.items() if k != "gop_muc_thua"} | ({"gop_muc_thua": gop} if gop else {})
    ds = [{"id": "DB", "tham_so": {"loai_bo_sung": "don_bien", "cau_hinh": ch}}]
    loi = CS6.kiem_gop_muc_don_bien_sap(ds, _sap(m3=CAU))
    assert loi == [] if mau is None else (len(loi) == 1 and "dưới 60" in loi[0] and mau in loi[0])


@pytest.mark.parametrize("cau", [
    "Mức có dưới 5 người được gộp trước khi công bố", "Phân tích đơn biến chỉ mô tả. Mức có dưới 60 phiếu được gộp"])
def test_cau_khong_noi_ve_bang_don_bien_thi_khong_doi(cau):
    ds = [{"id": "DB", "tham_so": {"loai_bo_sung": "don_bien", "cau_hinh": {"yeu_to_phan_loai": ["hoc"]}}}]
    assert CS6.kiem_gop_muc_don_bien_sap(ds, _sap(m3=cau)) == []


CUM = "Sai số chuẩn vững theo cụm `bs`; phiếu thiếu mã bác sĩ là một cụm riêng"


def _mot(bien_the: str, **them) -> list:
    return [{"id": "A", "tham_so": {"loai_bo_sung": "thu_tu", "cau_hinh": {
        "outcome": "g1", "x": "cho", "covariates": ["tuoi"], "cum": "bs", "bien_the": bien_the, **them}}}]


def test_tach_trong_cum_khong_bi_doi_quy_tac_no_khong_dung_duoc():
    """Hai chốt phải nhận cùng một đặc tả; quy tắc khác của SAP mà loại này chưa làm được thì vẫn bị báo."""
    sap = _sap(m4=CUM)
    assert CS6.cum_sap(sap) == {"cot": "bs", "quy_tac": RIENG}
    assert CS6.kiem_cum_sap(_mot("trong_cum"), sap) == []
    assert P.kiem_cau_hinh("thu_tu", _mot("trong_cum")[0]["tham_so"]["cau_hinh"]) == []
    assert "khai quy_tac_cum đúng SAP" in CS6.kiem_cum_sap(_mot("thuong"), sap)[0]
    assert CS6.kiem_cum_sap(_mot("thuong", quy_tac_cum=RIENG), sap) == []
    it = _sap(m4=CUM + "; khi có dưới 20 cụm thì dùng sai số chuẩn vững ở cấp người bệnh")
    assert CS6.cum_sap(it)["quy_tac"] == dict(RIENG, toi_thieu=20)
    assert "chưa thực hiện được" in CS6.kiem_cum_sap(_mot("trong_cum"), it)[0]


def test_phep_so_trong_cum_dem_nguoi_thieu_ma():
    r = np.random.default_rng(3)
    df = pd.DataFrame({"g1": r.integers(1, 6, 300).astype(float), "cho": r.normal(40, 10, 300),
                       "tuoi": r.normal(50, 9, 300), "bs": [f"B{i % 12}" for i in range(300)]})
    df.loc[:16, "bs"] = None
    df.loc[0, "tuoi"] = None  # thiếu tuổi thì ra khỏi mô hình vì lý do khác, không đếm vào nhóm thiếu mã
    _, giu, _, nk = P.chuan_bi_r("thu_tu", _mot("trong_cum")[0]["tham_so"]["cau_hinh"], df)
    assert len(giu) == 283 and nk["trong_cum"]["so_thieu_ma_cum"] == 16
    ul = {"uoc_luong": 0.8, "ci_95": [0.7, 0.9], "p": 0.01}
    b = {"bien_the": "trong_cum", "n": 283, "so_cum": 12, "x_trong_cum": ul, "x_giua_cum": ul, "giua_so_trong": ul,
         "tien_xu_ly": nk}
    van = "\n".join(G7._khoi_bs_thu_tu(b, {"dac_ta_phan_tich": {"cau_hinh": {"x": "cho", "cum": "bs"}}}, "G6"))
    assert "trên 12 cụm; 16 người thiếu mã cụm không vào phép so này" in van


def test_ca_ke_hoach_va_dac_ta_qua_cung_mot_lan_kiem(tmp_path):
    """Kế hoạch có cả hai quy tắc: đặc tả khai đủ thì không còn lỗi nào, quên quy tắc nào thì lệnh kiểm nói ra."""
    goc = _de_tai(tmp_path)
    (goc / "G4_A5_SAP_FINAL_BS.md").write_text(
        "# SAP\n### §3 PHÂN TÍCH MÔ TẢ\n- Ở bảng phân tích đơn biến (Bảng 3.5), mức có dưới 90 người được gộp với mức "
        "liền kề.\n### §4 PHÂN TÍCH CHÍNH\n- **Phương pháp:** hồi quy logistic thứ tự; sai số chuẩn theo cụm "
        "`ban`; người thiếu mã bàn khám là một cụm riêng.\n", encoding="utf-8", newline="\n")
    _SC4.ghi(goc)
    chinh = {**CHINH, "tham_so": dict(CHINH["tham_so"], quy_tac_cum=RIENG)}
    chinh["tham_so"].pop("bien_thua")
    don = {"id": "db", "vai": "mo_ta", "sap_muc": "§3", "mo_ta": "đơn biến", "tham_so": {
        "loai_bo_sung": "don_bien",
        "cau_hinh": {"ket_cuc": "g1", "kieu_ket_cuc": "thu_tu", "yeu_to_phan_loai": ["kg"]}}}
    tach = {"id": "tc", "vai": "do_nhay", "sap_muc": "§4", "mo_ta": "trong bàn", "tham_so": {
        "loai_bo_sung": "thu_tu", "cau_hinh": {"outcome": "g1", "x": "cho", "covariates": ["kg"], "phan_loai": ["kg"],
                                               "cum": "ban", "bien_the": "trong_cum"}}}
    loi = CS6.kiem_dac_ta(goc, _dac_ta(goc, [chinh, don, tach]))["loi"]
    assert len(loi) == 1 and "gộp mức dưới 90" in loi[0]
    don["tham_so"]["cau_hinh"]["gop_muc_thua"] = {"kg": {"toi_thieu": 90, "dich": {"1": "2", "3": "2"}}}
    assert CS6.kiem_dac_ta(goc, _dac_ta(goc, [chinh, don, tach]))["loi"] == []
