"""Kịch bản trọn vòng TRƯỚC–SAU GHÉP CẶP (05/12/2026, M7 bước 3): ma trận MT-13, bộ sinh, thước đo «ts_*», độ khớp.

Vì sao có tệp này: `thuan_tap_truoc_sau` (gia_lap_bien_the_kho) là kịch bản trọn vòng đầu tiên cho thiết kế trước–sau
ghép cặp (cùng người đo hai lần). Bốn chỗ nối mới phải khớp nhau, nếu không G6 phân tích một cặp khác với cặp đã khoá:
(1) ma trận mục tiêu–biến có vai «do_truoc» (lần đo trước) ghép ĐÚNG một kết cục cùng mục tiêu, khái niệm, kiểu — một
chỗ ghép (`cap_do_truoc`) cho MT-13 và `vai_tro_tu_dong`, để G6 không đoán cặp theo tên biến; đề tài khai biến thể
trước–sau ghép cặp mà kết cục chính không có lần đo trước ⇒ lỗi MT-13; (2) `bien_the_thiet_ke.truoc_sau_ghep_cap` là
MỘT chỗ quyết định «ghép cặp» cho SAP §4 và MT-13; (3) bộ sinh `_sinh_truoc_sau` sinh đúng tỷ lệ cặp bất tương hợp mà
bộ tính G3 (McNemar, Connor 1987, PMID 3567305) giả định; (4) bản diễn giải chép hiệu tỷ lệ / hiệu trung bình từ ĐÚNG
khoá engine ghi, chỉ khi tóm tắt là lượt trước–sau, kể cả khi thước đo nằm ở phân tích phụ (kết cục phụ liên tục).
"""

from __future__ import annotations

import json
import math
import random
import statistics
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import cau_noi_spss as SPSS  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

KB = BTK.kich_ban_kho()["thuan_tap_truoc_sau"]
TS = KB["bien_the"]["truoc_sau"]
G1BT = KB["pi"]["G1"]["bien_the_thiet_ke"]
N = BTK.TRUOC_SAU["n_tuyen"]
COT = ("muc_tieu", "khai_niem", "vai_tro", "bien", "kieu")


def _dong(ma_tran=None) -> list:
    return [dict(zip(COT, r[:5])) for r in (ma_tran or KB["bien_so"]["ma_tran"])]


def _meta(bt=None) -> dict:
    return {"gate_params": {"G1": {"bien_the_thiet_ke": G1BT if bt is None else bt}}}


def _sinh(n: int = N, hat: int = 20261205, ts: dict = TS) -> list:
    rows = [{"record_id": f"R{i + 1:04d}"} for i in range(n)]
    TV._sinh_truoc_sau(rows, ts, random.Random(hat))
    return rows


# ── (1) ma trận: lần đo trước ghép đúng kết cục (MT-13)
def test_cap_do_truoc_cua_kich_ban_ghep_dung_hai_ket_cuc():
    cap, loi = MT.cap_do_truoc(_dong())
    assert loi == []
    assert cap == {TS["ks_sau"]: TS["ks_truoc"], TS["ha_sau"]: TS["ha_truoc"]}
    assert MT._mt13(_dong(), _meta()) == []
    assert MT.vai_tro_tu_dong(_dong())["do_truoc"] == cap
    assert "do_truoc" in MT.VAI_TRO


def _sua(ten: str, **ghi_de) -> list:
    return [dict(r, **ghi_de) if r["bien"] == ten else r for r in _dong()]


@pytest.mark.parametrize("dong,mau", [
    (_sua(TS["ha_truoc"], kieu="nhi_phan"), "ghép được 0 kết cục"),            # khác kiểu
    (_sua(TS["ha_truoc"], muc_tieu="2"), "ghép được 0 kết cục"),               # khác mục tiêu
    (_sua(TS["ha_truoc"], khai_niem="Huyết áp tâm trương"), "ghép được 0 kết cục"),  # khác khái niệm
    (_sua(TS["ha_truoc"], bien=TS["ha_sau"]), "trùng biến kết cục"),
    (_sua(TS["ha_truoc"], khai_niem="Kiểm soát huyết áp tâm thu", kieu="nhi_phan"), "hơn một lần đo trước"),
    (_dong() + [dict(zip(COT, ("1", "Huyết áp tâm thu", "ket_cuc_phu", "ha_tt_t3", "lien_tuc")))],
     "ghép được 2 kết cục"),                                                    # hai kết cục cùng khái niệm ⇒ mơ hồ
])
def test_mt13_bat_lan_do_truoc_ghep_sai(dong, mau):
    cap, loi = MT.cap_do_truoc(dong)
    assert any(mau in x for x in loi), loi
    vd = MT._mt13(dong, _meta())
    assert vd and all(x["ma"] == "MT-13" and x["muc"] == "loi" for x in vd)


def test_mt13_so_khop_khai_niem_bo_dau():
    """Khái niệm so sau bỏ dấu/hoa thường (bo_dau) — gõ khác dấu vẫn ghép, không đỏ giả."""
    cap, loi = MT.cap_do_truoc(_sua(TS["ha_truoc"], khai_niem="huyet ap tam thu"))
    assert loi == [] and cap[TS["ha_sau"]] == TS["ha_truoc"]


def test_mt13_bien_the_ghep_cap_ma_ket_cuc_chinh_khong_co_lan_do_truoc():
    dong = [r for r in _dong() if r["bien"] != TS["ks_truoc"]]
    vd = MT._mt13(dong, _meta())
    assert len(vd) == 1 and "kết cục chính «kiem_soat_sau» chưa có dòng vai_tro=do_truoc" in vd[0]["noi_dung"]
    # không khai biến thể trước–sau, hoặc khai KHÔNG ghép cặp ⇒ không đòi lần đo trước
    assert MT._mt13(dong, {}) == []
    khong_ghep = dict(G1BT, co_mau=dict(G1BT["co_mau"], tham_so=dict(G1BT["co_mau"]["tham_so"], ghep_cap=False)))
    assert MT._mt13(dong, _meta(khong_ghep)) == []


def test_mt13_duoc_goi_trong_kiem(tmp_path, monkeypatch):
    """MT-13 nối vào `kiem` (một công cụ không ai gọi thì không tồn tại với dây chuyền)."""
    goi = []
    monkeypatch.setattr(MT, "_mt13", lambda dong, meta: goi.append(len(dong)) or [])
    monkeypatch.setattr(MT, "doc_ma_tran", lambda out: (_dong(), []))
    MT.kiem(tmp_path, "ZZ", meta=_meta())
    assert goi == [len(_dong())]


def test_moi_vai_ma_tran_co_vai_spss_va_thu_tu_uu_tien():
    """Vai mới của ma trận (do_truoc) phải có VARIABLE ROLE của SPSS và chỗ trong thứ tự gộp — vắng thì biến đo trước
    xuất .sav không vai trò và cột vai_tro gộp sai thứ tự. Bất biến cho MỌI vai, không riêng do_truoc."""
    assert MT.VAI_TRO <= set(SPSS._VAI_TRO_SPSS) and MT.VAI_TRO <= set(SPSS.UU_TIEN_VAI_TRO)
    assert SPSS._VAI_TRO_SPSS["do_truoc"] == "INPUT"
    assert SPSS.UU_TIEN_VAI_TRO.index("do_truoc") < SPSS.UU_TIEN_VAI_TRO.index("mo_ta")


# ── (2) một chỗ quyết định «ghép cặp»
@pytest.mark.parametrize("bt,mong", [
    (G1BT, True),
    (dict(G1BT, co_mau=dict(G1BT["co_mau"], tham_so={k: v for k, v in G1BT["co_mau"]["tham_so"].items()
                                                     if k != "ghep_cap"})), True),   # vắng ⇒ ghép cặp (như G3)
    (dict(G1BT, co_mau=dict(G1BT["co_mau"], tham_so=dict(G1BT["co_mau"]["tham_so"], ghep_cap=False))), False),
    (dict(G1BT, ma="interrupted_time_series"), False),
    ({}, False),
])
def test_truoc_sau_ghep_cap(bt, mong):
    assert BTTK.truoc_sau_ghep_cap(_meta(bt)) is mong


def test_phuong_phap_sap4_theo_kieu_ket_cuc_khi_ghep_cap():
    nhi = BTTK.phuong_phap_sap4(_meta())
    assert nhi and "McNemar" in nhi
    lt = dict(G1BT, co_mau=dict(G1BT["co_mau"], tham_so=dict(G1BT["co_mau"]["tham_so"], ket_cuc="lien_tuc")))
    assert "ghép cặp" in BTTK.phuong_phap_sap4(_meta(lt)) and BTTK.phuong_phap_sap4(_meta(lt)) != nhi
    kg = dict(G1BT, co_mau=dict(G1BT["co_mau"], tham_so=dict(G1BT["co_mau"]["tham_so"], ghep_cap=False)))
    assert BTTK.phuong_phap_sap4(_meta(kg)) is None


# ── (3) bộ sinh: đúng giả định của bộ tính G3
@pytest.fixture(scope="module")
def nhieu_mau() -> list:
    return [_sinh(hat=h) for h in range(300)]


def test_ty_le_cap_bat_tuong_hop_dung_gia_dinh_g3(nhieu_mau):
    """Tỷ lệ cặp «chỉ sau đạt» (p01) và «chỉ trước đạt» (p10) trên người đủ hai lần đo khớp tham số McNemar của G1/G3
    (0,25 · 0,10). Đột biến đảo dấu thay đổi (doi) đổi chiều hai tỷ lệ; đột biến bỏ tương quan (lần sau sinh độc lập
    với lúc vào) đẩy p10 lên ≈ 0,18."""
    ts = G1BT["co_mau"]["tham_so"]
    du = [r for c in nhieu_mau for r in c if r[TS["theo_doi"]] == 1]
    p01 = statistics.fmean(r[TS["ks_truoc"]] == 0 and r[TS["ks_sau"]] == 1 for r in du)
    p10 = statistics.fmean(r[TS["ks_truoc"]] == 1 and r[TS["ks_sau"]] == 0 for r in du)
    # 300 × 120 cặp: SE(p01) ≈ 0,0023 · SE(p10) ≈ 0,0016 ⇒ ngưỡng ≈ 5 SE
    assert abs(p01 - ts["p_chi_sau"]) < 0.012, p01
    assert abs(p10 - ts["p_chi_truoc"]) < 0.008, p10


def test_hieu_huyet_ap_va_trung_binh_luc_vao(nhieu_mau):
    du = [r for c in nhieu_mau for r in c if r[TS["theo_doi"]] == 1]
    d = statistics.fmean(r[TS["ha_sau"]] - r[TS["ha_truoc"]] for r in du)
    h0 = statistics.fmean(r[TS["ha_truoc"]] for c in nhieu_mau for r in c)
    # ép vào khoảng đo (80–220) kéo ≈ 1% lần sau lên 80 ⇒ hiệu ≈ −6,9 thay −7
    assert abs(d - TS["doi"]) < 0.4, d
    assert abs(h0 - TS["nen"]) < 0.3, h0


def test_moi_dong_tu_nhat_quan_va_dung_so_mat_dau():
    rows = _sinh()
    mat = [r for r in rows if r[TS["theo_doi"]] == 0]
    assert len(mat) == TS["so_mat_dau"] == N - BTK.TRUOC_SAU["n_phan_tich"]
    assert all(r[TS["ha_sau"]] is None and r[TS["ks_sau"]] is None for r in mat)
    lo, hi = TS["khoang"]
    for r in rows:
        assert isinstance(r[TS["ha_truoc"]], int) and lo <= r[TS["ha_truoc"]] <= hi
        assert r[TS["ks_truoc"]] == int(r[TS["ha_truoc"]] < TS["nguong"])
        if r[TS["theo_doi"]] == 1:
            assert isinstance(r[TS["ha_sau"]], int) and lo <= r[TS["ha_sau"]] <= hi
            assert r[TS["ks_sau"]] == int(r[TS["ha_sau"]] < TS["nguong"])


def test_cung_hat_cung_du_lieu():
    assert _sinh(hat=7) == _sinh(hat=7) and _sinh(hat=7) != _sinh(hat=8)


def test_ap_bien_the_goi_bo_sinh_truoc_sau(monkeypatch):
    """Bộ sinh chạy qua đường chung `_ap_bien_the` — kể cả khi không có cột phơi nhiễm (trước–sau không có nhóm)."""
    goi = []
    monkeypatch.setattr(TV, "_sinh_truoc_sau", lambda rows, ts, rng: goi.append(ts))
    TV._ap_bien_the([{"record_id": "R1"}], KB["bien_the"], TS["ks_sau"], None, {}, random.Random(1))
    assert goi == [TS]


# ── (4) thước đo «ts_*» của bản diễn giải
def _tom(tmp_path: Path, loai: str, dt: dict, gate: str = "G6") -> SimpleNamespace:
    (tmp_path / f"{gate}_analysis_summary.json").write_text(
        json.dumps({"loai_dac_thu": loai, "dac_thu": dt, "n_total": 120}), encoding="utf-8", newline="\n")
    return SimpleNamespace(out=tmp_path, kb=KB)


_NHI = {"hieu_ty_le": 0.142, "ci_95": [0.05, 0.23], "p": 0.0012, "p_mid": 0.0009}
_LT = {"hieu_tb": -8.6, "ci_95": [-12.4, -4.8], "p": 0.00002, "d_z": -0.41}


def test_ts_hieu_ty_le_doc_dung_khoa_doi_ra_diem_phan_tram(tmp_path):
    assert {"ts_hieu_ty_le", "ts_hieu_tb"} <= set(TV.TronVong.THUOC_DO)
    u = TV.TronVong._uoc_luong(_tom(tmp_path, "truoc_sau", _NHI), "ts_hieu_ty_le", "G6")
    assert u == {"uoc": pytest.approx(14.2), "ci": [pytest.approx(5.0), pytest.approx(23.0)], "p": 0.0012,
                 "nguon": "G6_ket_qua.md", "so_le": 1}


def test_ts_hieu_tb_doc_dung_khoa_giu_don_vi(tmp_path):
    u = TV.TronVong._uoc_luong(_tom(tmp_path, "truoc_sau", _LT), "ts_hieu_tb", "G6")
    assert u == {"uoc": -8.6, "ci": [-12.4, -4.8], "p": 0.00002, "nguon": "G6_analysis_summary.json", "so_le": 1}


@pytest.mark.parametrize("loai,dt,lay", [
    ("chuoi_thoi_gian", _NHI, "ts_hieu_ty_le"),           # khoá trùng tên ở phân tích khác ⇒ không đọc
    ("truoc_sau", _NHI, "ts_hieu_tb"),                     # lượt nhị phân không có hiệu trung bình
    ("truoc_sau", _LT, "ts_hieu_ty_le"),                   # lượt liên tục không có hiệu tỷ lệ
    ("truoc_sau", dict(_NHI, ci_95=[0.05, None]), "ts_hieu_ty_le"),
    ("truoc_sau", {}, "ts_hieu_ty_le"),
])
def test_ts_khong_xanh_gia(tmp_path, loai, dt, lay):
    assert not TV.TronVong._uoc_luong(_tom(tmp_path, loai, dt), lay, "G6")


def test_gia_tri_ket_qua_lay_hieu_trung_binh_tu_phan_tich_phu(tmp_path):
    """Kết cục chính nhị phân ⇒ G6 chính không có hiệu trung bình; lời văn lấy «ts_hieu_tb» từ phân tích vai «phu» cùng
    loại của hồ sơ (G6_MT1_ha_tt), không bỏ trống và không lấy nhầm của phân tích chính."""
    _tom(tmp_path, "truoc_sau", _NHI)
    _tom(tmp_path, "truoc_sau", _LT, gate="G6_MT1_ha_tt")
    tv = object.__new__(TV.TronVong)
    tv.out, tv.kb, tv.study = tmp_path, KB, "GIA-LAP"
    gt = tv._gia_tri_ket_qua()
    assert gt["ts_hieu_ty_le"] == "14,2" and gt["ts_hieu_ty_le_duoi"] == "5,0" and gt["ts_hieu_ty_le_tren"] == "23,0"
    assert gt["ts_hieu_tb"] == "-8,6" and gt["ts_hieu_tb_duoi"] == "-12,4" and gt["ts_hieu_tb_p"] == "< 0,001"
    # mọi chỗ giữ của lời văn hồ sơ có số (chỗ giữ không có ⇒ KeyError, lộ ngay)
    dg = KB["ho_so_tron_vong"]["dien_giai"]
    for i in range(1, 6):
        if dg.get(f"muc_{i}"):
            str(dg[f"muc_{i}"]).format(**gt)


# ── độ khớp của kịch bản
def test_kich_ban_khop_giua_g1_g3_bo_tinh_va_bo_sinh():
    ts = G1BT["co_mau"]["tham_so"]
    g3 = KB["pi"]["G3"]
    assert G1BT["ma"] == "before_after" and KB["thiet_ke"] == "cohort"
    assert BTTK.kiem(_meta(), "cohort") == []
    kq = CMB.co_mau_truoc_sau_nhi_phan(ts["p_chi_sau"], ts["p_chi_truoc"], ts["alpha"], ts["luc"])
    assert kq["n"] == BTK.TRUOC_SAU["n_phan_tich"] == 120
    assert g3["confirmed_n"] == N == math.ceil(120 / (1 - g3["dropout"])) == 142
    assert TS["so_mat_dau"] == N - 120
    assert "120 người" in G1BT["co_mau"]["ket_qua"] and "142 người" in G1BT["co_mau"]["ket_qua"]


def test_bo_bien_co_du_hai_cap_va_logic_nhanh():
    ten = [b[0] for b in KB["bien_so"]["bo_bien"]]
    for k in ("ha_truoc", "ha_sau", "ks_truoc", "ks_sau", "theo_doi"):
        assert TS[k] in ten, k
    mb = KB["bien_so"]["meta_bien"]
    nhanh = f"[{TS['theo_doi']}] = '1'"
    assert mb[TS["ha_sau"]]["nhanh"] == nhanh and mb[TS["ks_sau"]]["nhanh"] == nhanh


def test_dac_ta_g6_dung_khoa_engine_va_dung_cap_ma_tran():
    """Đặc tả G6 chính và phụ đủ ĐÚNG khoá engine trước–sau đòi; cặp trước/sau của đặc tả trùng cặp MT-13 ghép từ ma
    trận (G6 không tự đoán); phân tích độ nhạy lọc người vào < 160 mmHg, kế thừa đặc tả chính."""
    cap, _ = MT.cap_do_truoc(_dong())
    g6 = {a["id"]: a for a in KB["ho_so_tron_vong"]["g6"]}
    for ma, kieu in (("MT1_chinh", "nhi_phan"), ("MT1_ha_tt", "lien_tuc")):
        t = g6[ma]["tham_so"]
        assert t["loai_dac_thu"] == "truoc_sau" and t["kieu_ket_cuc"] == kieu
        assert set(t) - {"loai_dac_thu"} <= set(P.LOAI["truoc_sau"]) | {"kieu_ket_cuc"}
        assert cap[t["sau"]] == t["truoc"]
    assert g6["MT1_chinh"]["vai"] == "chinh" and g6["MT1_ha_tt"]["vai"] == "phu"
    dn = g6["DN_vao_duoi_160"]
    assert dn.get("ke_thua") and dn["tham_so"] == {"loc": f"{TS['ha_truoc']} < 160"}


def test_do_nhay_loc_that_su_loai_nguoi():
    """Phân tích độ nhạy phải LOẠI người thật: ngưỡng 180 trên nền 142 ± 12 mmHg gần như không loại ai (P ≈ 0,1%) ⇒
    «độ nhạy» trùng phân tích chính mà vẫn trông như đã kiểm hồi quy về trung bình. Ngưỡng theo đúng bộ lọc đã khai."""
    dn = next(a for a in KB["ho_so_tron_vong"]["g6"] if a["vai"] == "do_nhay" and (a.get("tham_so") or {}).get("loc"))
    cot, dau, nguong = dn["tham_so"]["loc"].split()
    assert cot == TS["ha_truoc"] and dau == "<"
    ty_le = []
    for hat in range(40):
        rows = _sinh(hat=hat)
        bo = sum(1 for r in rows if float(r[cot]) >= float(nguong))
        assert bo >= 1, hat
        ty_le.append(bo / len(rows))
    assert 0.03 <= statistics.mean(ty_le) <= 0.12, statistics.mean(ty_le)


def _bang_dien_giai(out: Path, study: str, uoc: str, duoi: str, tren: str, nguon: str) -> list:
    import re

    import dien_giai_ket_qua as DG

    bang = ("| Kết cục | Thước đo | Ước lượng điểm | KTC 95% | p | Ý nghĩa lâm sàng | Nguồn kết quả |\n"
            "|---|---|---|---|---|---|---|\n"
            f"| Kiểm soát huyết áp | Hiệu ghép cặp | {uoc} | {duoi} đến {tren} | 0,002 | Thay đổi | `{nguon}` |\n")
    DG.duong_dan(study, out).unlink(missing_ok=True)  # dựng lại khung cho mỗi lần đối chiếu
    van = DG.sinh_mau(study, out).read_text(encoding="utf-8")
    van = re.sub(r"\| Kết cục \|.*?\n(?=\n)", bang, van, count=1, flags=re.S)
    DG.duong_dan(study, out).write_text(van, encoding="utf-8", newline="\n")
    return [x for x in DG.kiem(study, out, "cohort") if "Nguồn kết quả" in x or "không có trong" in x]


@pytest.mark.parametrize("kieu,truoc,sau,lay,gate,nguon", [
    ("nhi_phan", "ks_truoc", "ks_sau", "ts_hieu_ty_le", "G6_MT1_chinh", "G6_MT1_chinh_ket_qua.md"),
    ("lien_tuc", "ha_truoc", "ha_sau", "ts_hieu_tb", "G6_MT1_ha_tt", "G6_MT1_ha_tt_analysis_summary.json"),
])
def test_so_cua_engine_truy_duoc_qua_bo_kiem_g6_5(tmp_path, kieu, truoc, sau, lay, gate, nguon):
    """Hợp đồng ba bên: engine đặc thù tính + ghi (`truoc_sau`, `md_ket_qua`, tóm tắt) → bản diễn giải chép số theo
    `_uoc_luong` → bộ kiểm G6.5 truy được từng số về tệp nguồn. Hiệu tỷ lệ in theo ĐIỂM % chỉ có ở `_ket_qua.md`
    (JSON giữ 0–1) ⇒ trỏ JSON thì G6.5 báo «không có trong»; khuôn tên tệp gốc phải nhận `_ket_qua.md`."""
    study = "ZZ"
    out = tmp_path / study
    out.mkdir()
    rows = [r for r in _sinh() if r.get(TS[sau]) not in (None, "")]
    kq = P.truoc_sau(rows, TS[truoc], TS[sau], kieu)
    (out / f"{gate}_analysis_summary.json").write_text(
        json.dumps({"loai_dac_thu": "truoc_sau", "dac_thu": kq}, ensure_ascii=False), encoding="utf-8", newline="\n")
    (out / f"{gate}_ket_qua.md").write_text(P.md_ket_qua(study, gate, "truoc_sau", kq, None), encoding="utf-8",
                                             newline="\n")
    u = TV.TronVong._uoc_luong(SimpleNamespace(out=out, kb=KB), lay, gate)
    assert u and u["nguon"] == nguon

    def vn(x: float) -> str:
        return f"{x:.{u['so_le']}f}".replace(".", ",")

    assert _bang_dien_giai(out, study, vn(u["uoc"]), vn(u["ci"][0]), vn(u["ci"][1]), u["nguon"]) == []
    if kieu == "nhi_phan":  # đối chứng: cùng số mà trỏ tóm tắt JSON (0–1) ⇒ G6.5 phải bắt
        loi = _bang_dien_giai(out, study, vn(u["uoc"]), vn(u["ci"][0]), vn(u["ci"][1]),
                              f"{gate}_analysis_summary.json")
        assert any("không có trong" in x for x in loi), loi
