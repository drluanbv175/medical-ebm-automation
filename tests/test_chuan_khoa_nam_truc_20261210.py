# -*- coding: utf-8 -*-
"""Kiểm cuối NĂM TRỤC khi khoá CỔNG — trục `nam_truc` của `tools/chuan_khoa.py` (10/12/2026).

Bác sĩ 10/12/2026 (nguyên văn): «Một cổng ,một hệ thống nghiên cứu y khoa và một nghiên cứu y khoa được khoá sau khi
vượt qua kiểm tra cuối cùng về tính khoa học, đạo đức, chất lượng, truy vết và khả năng tái lập.» Đo trước khi vá: chuẩn
khoá cổng có bốn trục (ba trục cổng · ma trận · nhất quán · trích dẫn) nhưng KHÔNG có kiểm năm trục; 10 ô cổng × trục
không có nguyên tắc cổng nào gắn nhãn (G1/G4/G6/G7/G8 đạo đức, G2/G8/G9 tái lập, G2 khoa học, G4 chất lượng). Test khoá:
  • MỌI cổng × MỌI trục có ít nhất một phép đo RIÊNG khai báo (nguyên tắc gắn nhãn hoặc tiêu chí bổ sung có chuẩn);
  • tiêu chí bổ sung là tiêu chí THẬT của bộ chấm cổng, chuẩn nêu kèm có trong sổ quy chuẩn và áp dụng cho cổng đó;
  • trục không có phép đo riêng ⇒ ⚪ (không khoá được), kể cả khi bác sĩ đã cho qua bộ lý do;
  • phản chiếu (lý do trục khác đã nêu) không lặp vào lý do — nhưng kết luận năm trục vẫn fail-closed ở `danh_gia`;
  • khoá ĐỀ TÀI đòi trục cùng tên của mọi cổng đạt.
Nguồn đo đều TIÊM — ngoại tuyến, không chạm exports/ thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chuan_khoa as CK  # noqa: E402
import ho_tro_nam_truc_20261210 as NT5  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402
import khoa_de_tai as KD  # noqa: E402
import nguyen_tac_cong as NTC  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402

ST = "de-tai-gia-nam-truc"
NAM = [t for t, _ in CK.NAM_TRUC]
NTC_THAT = NTC.doc()
CH_THAT = CK.doc_nam_truc()
SO_QC = json.loads((ROOT / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))


def _khac(ket=CK.DAT, ba_do=(), ba_chua_do=()):
    return {"ba_truc": CK._truc(ba_do, ba_chua_do) if (ba_do or ba_chua_do) else {**CK._truc(), "ket": ket},
            "nhat_quan": CK._truc(), "trich_dan": CK._truc()}


def _nam(gate, tk, mt=None, khac=None, cau_hinh=None, **kw):
    return CK.truc_nam_truc(gate, tk, {"o": {}} if mt is None else mt, khac or _khac(), ntc=NTC_THAT,
                            cau_hinh=CH_THAT if cau_hinh is None else cau_hinh, **kw)


# ───────────────────────────────────────────────────────────────────────────── khai báo tĩnh
def test_moi_cong_moi_truc_co_phep_do_rieng_khai_bao():
    """Ma trận 11 cổng × 5 trục: mỗi ô có nguyên tắc gắn nhãn (cổng hoặc xuyên cổng) hoặc tiêu chí bổ sung."""
    thieu = []
    for g in CK.Q.CONG:
        for t in NAM:
            nt = [n for n in (NTC_THAT["cong"].get(g) or []) + list(NTC_THAT.get("nguyen_tac_xuyen_cong") or [])
                  if t in {CK.truc_cua_nhan(x) for x in n.get("chung") or []}]
            bs = ((CH_THAT["bo_sung"].get(g) or {}).get(t)) or []
            if not nt and not bs:
                thieu.append(f"{g}×{t}")
    assert thieu == []


def test_bo_sung_la_tieu_chi_that_va_chuan_ap_dung_cho_cong():
    chuan = {c["ma"]: c for c in SO_QC["chuan"]}
    for g, theo in CH_THAT["bo_sung"].items():
        assert g in CK.Q.CONG
        for t, ds in theo.items():
            assert t in NAM, t
            assert ds, f"{g}×{t} khai trục mà không có tiêu chí"
            for b in ds:
                assert b["tieu_chi"].startswith(g + "-") and b["tieu_chi"] in HD.PHAN_CONG[g], b
                assert b["chuan"] in chuan and g in chuan[b["chuan"]]["ap_dung_cong"], b
                assert len(b["ly_do"]) > 20, b


def test_bang_truc_khop_khoa_de_tai_va_nhan_nguyen_tac():
    assert CK.COT_CUA_TRUC == KD.COT_MA_TRAN
    assert set(CK.COT_CUA_NHAN) == set(NTC_THAT["nguyen_tac_chung"])
    assert set(CK.COT_CUA_NHAN.values()) == set(T.NT) == {c for ds in CK.COT_CUA_TRUC.values() for c in ds}
    assert [t for t, _ in CK.NAM_TRUC] == [t for t, _ in KD.TRUC]
    assert CK.truc_cua_nhan("DD") == "dao_duc" and CK.truc_cua_nhan("TL") == "tai_lap"
    assert "nam_truc" in CK.TRUC


# ───────────────────────────────────────────────────────────────────────────── hàm thuần
def test_du_du_kien_moi_truc_dat():
    for g in CK.Q.CONG:
        kq = _nam(g, NT5.tk_dat(g))
        assert kq["ket"] == CK.DAT and kq["do"] == [] and kq["chua_do"] == [], (g, kq["chua_do"])
        assert {t: v["ket"] for t, v in kq["nam"].items()} == {t: CK.DAT for t in NAM}


def test_truc_khong_co_phep_do_rieng_la_chua_do():
    kq = _nam("G8", NT5.tk_dat("G8"), cau_hinh={"bo_sung": {}})
    assert kq["ket"] == CK.CHUA_DO
    assert kq["nam"]["dao_duc"]["ket"] == CK.CHUA_DO and kq["nam"]["tai_lap"]["ket"] == CK.CHUA_DO
    assert any(x.startswith("dao_duc:") and "không có phép đo nào áp dụng" in x for x in kq["chua_do"])
    # QMS/trích dẫn/nhất quán đi kèm KHÔNG tính là phép đo riêng của trục
    assert kq["nam"]["chat_luong"]["ket"] == CK.DAT
    # ma trận «không đo được» là phép đo ĐI KÈM — không lấp chỗ trống: trục vẫn phải nêu «không có phép đo nào»
    kq3 = _nam("G8", NT5.tk_dat("G8"), mt={"o": None}, cau_hinh={"bo_sung": {}})
    assert any(x.startswith("dao_duc:") and "không có phép đo nào áp dụng" in x for x in kq3["chua_do"])


def test_nguyen_tac_do_la_chua_dat_phan_chieu_khong_lap_ly_do():
    tk = NT5.tk_dat("G9")
    n = next(x for x in tk["nguyen_tac"] if x["ma"] == "NTC-G9-3")  # [TR, TT] ⇒ đạo đức + truy vết
    n.update(mau=NTC.DO, ly_do="CHẶN: G9-AUTO-06")
    kq = _nam("G9", tk)
    assert kq["nam"]["dao_duc"]["ket"] == CK.CHUA_DAT and kq["nam"]["truy_vet"]["ket"] == CK.CHUA_DAT
    assert kq["ket"] == CK.CHUA_DAT and kq["do"] == []
    assert any(loai == "do" and "NTC-G9-3" in d for loai, d in kq["phan_chieu"])


def test_thieu_ket_qua_nguyen_tac_la_phat_hien_moi():
    tk = NT5.tk_dat("G1")
    tk.pop("nguyen_tac")
    kq = _nam("G1", tk)
    assert any("chưa có kết quả chấm nguyên tắc" in x for x in kq["chua_do"])


def test_tieu_chi_bo_sung_chua_phat_la_chua_do_moi():
    tk = NT5.tk_dat("G8")
    del tk["_tieu_chi"]["G8-AUTO-08"]
    kq = _nam("G8", tk)
    assert kq["nam"]["tai_lap"]["ket"] == CK.CHUA_DO
    assert any(x.startswith("tai_lap:") and "G8-AUTO-08" in x for x in kq["chua_do"])
    tk2 = NT5.tk_dat("G8")
    tk2["_tieu_chi"]["G8-AUTO-08"] = "BLOCK"
    k2 = _nam("G8", tk2)
    assert k2["nam"]["tai_lap"]["ket"] == CK.CHUA_DAT and k2["do"] == []  # đã phát + chặn: trục ba_truc đã nêu


def test_tieu_chi_co_dieu_kien_vang_mat_la_khong_ap_dung():
    tk = NT5.tk_dat("G8")
    del tk["_tieu_chi"]["G8-AUTO-08"]
    kq = _nam("G8", tk, co_dieu_kien=("G8-AUTO-08",))
    assert kq["nam"]["tai_lap"]["ket"] == CK.DAT  # G8-AUTO-05 vẫn đo trục tái lập


def test_cho_nguoi_truoc_ky_la_ghi_chu_sau_khi_ky_la_do():
    tk = NT5.tk_dat("G7", cho_nguoi=("G7-HUMAN-02",), trang_thai="DUOC_TRINH", _ket_trach="AGENT_XONG_CHO_NGUOI")
    assert _nam("G7", tk)["nam"]["dao_duc"]["ket"] == CK.CHUA_DAT
    truoc = _nam("G7", tk, truoc_ky=True)
    assert truoc["nam"]["dao_duc"]["ket"] == CK.DAT and any("dao_duc:" in x for x in truoc["ghi_chu"])


def test_bac_si_cho_qua_khong_che_truc_khong_co_phep_do():
    tk = NT5.tk_dat("G8", trang_thai="BAC_SI_CHO_QUA")
    next(x for x in tk["nguyen_tac"] if x["ma"] == "NTC-G8-1").update(mau=NTC.DO, ly_do="CHẶN: G8-HUMAN-01")
    kq = _nam("G8", tk)
    assert kq["nam"]["khoa_hoc"]["ket"] == CK.DAT  # đúng bộ lý do bác sĩ đã cho qua ⇒ ghi chú
    kq2 = _nam("G8", tk, cau_hinh={"bo_sung": {}})
    assert kq2["nam"]["dao_duc"]["ket"] == CK.CHUA_DO  # khoảng trống của hệ: bác sĩ chưa xét ⇒ vẫn ⚪


def test_o_ma_tran_cua_khau_theo_cot():
    mt = {"o": {"daoduc": {"dao_duc": {"trang_thai": "do", "phep_do": [
        {"ma": "G2-XYZ", "trang_thai": "do", "chi_tiet": ["thiếu"]},
        {"ma": "G5-ABC", "trang_thai": "do", "chi_tiet": ["khâu khác"]}]}}}}
    kq = _nam("G2", NT5.tk_dat("G2"), mt=mt)
    assert kq["nam"]["dao_duc"]["ket"] == CK.CHUA_DAT
    assert any(x["nguon"] == "ma trận — cột dao_duc" for x in kq["nam"]["dao_duc"]["phep_do"])
    assert _nam("G3", NT5.tk_dat("G3"), mt=mt)["nam"]["dao_duc"]["ket"] == CK.DAT  # ô của khâu khác không tính


def test_qms_cua_ba_truc_vao_truc_chat_luong():
    kq = _nam("G4", NT5.tk_dat("G4"), khac=_khac(ba_do=["sổ khoá: G4 bị sửa sau khoá"]))
    assert kq["nam"]["chat_luong"]["ket"] == CK.CHUA_DAT
    # dòng QMS đứng tên trong phép đo của trục chất lượng (khoá đề tài in tên nguồn đỏ) — không chỉ nhờ NTC-XN
    qms = [x for x in kq["nam"]["chat_luong"]["phep_do"] if x["nguon"].startswith("QMS")]
    assert [x["tt"] for x in qms] == ["do"] and "sổ khoá" in qms[0]["ghi"]
    ntc_khong_xn = {**NTC_THAT, "nguyen_tac_xuyen_cong": []}
    kq2 = CK.truc_nam_truc("G4", NT5.tk_dat("G4"), {"o": {}}, _khac(ba_do=["sổ khoá: G4 bị sửa sau khoá"]),
                           ntc=ntc_khong_xn, cau_hinh=CH_THAT)
    assert kq2["nam"]["chat_luong"]["ket"] == CK.CHUA_DAT


# ───────────────────────────────────────────────────────────────────────────── danh_gia
def _nguon(tk):
    return {"ba_truc": lambda s, g, o: tk, "ma_tran": lambda s, o: {"o": {}}, "thong_so": lambda s, o: [],
            "trich_dan": lambda o, s, g, m: CK._truc()}


def test_danh_gia_truc_khong_phep_do_chan_khoa(monkeypatch, tmp_path):
    monkeypatch.setattr(CK, "doc_nam_truc", lambda *a, **k: {"schema": CK.SCHEMA_NAM_TRUC, "bo_sung": {}})
    kq = CK.danh_gia(ST, "G8", tmp_path, bo_dem=CK.BoDem(_nguon(NT5.tk_dat("G8"))))
    assert kq["ket"] == CK.CHUA_DO
    assert any(x.startswith("[nam_truc] dao_duc:") for x in kq["chua_do"])


def test_danh_gia_phan_chieu_fail_closed(tmp_path):
    """Nguyên tắc 🔴 mà trục ba_truc không nêu (dữ kiện lệch) ⇒ năm trục vẫn chặn, có lý do ghi rõ."""
    tk = NT5.tk_dat("G9")
    next(x for x in tk["nguyen_tac"] if x["ma"] == "NTC-G9-3").update(mau=NTC.DO, ly_do="CHẶN: G9-AUTO-06")
    kq = CK.danh_gia(ST, "G9", tmp_path, bo_dem=CK.BoDem(_nguon(tk)))
    assert kq["ket"] == CK.CHUA_DAT and any(x.startswith("[nam_truc] ") for x in kq["do"])


def test_danh_gia_kiem_nam_truc_hong_la_chua_do(monkeypatch, tmp_path):
    def hong(*a, **k):
        raise OSError("không đọc được")

    tk = NT5.tk_dat("G1")  # dựng đồ gá TRƯỚC khi làm hỏng nguồn cấu hình
    monkeypatch.setattr(CK, "doc_nam_truc", hong)
    kq = CK.danh_gia(ST, "G1", tmp_path, bo_dem=CK.BoDem(_nguon(tk)))
    assert kq["ket"] == CK.CHUA_DO and any("kiểm cuối năm trục" in x for x in kq["chua_do"])


def test_ba_truc_that_gan_trang_thai_tieu_chi(monkeypatch, tmp_path):
    monkeypatch.setattr(HD, "trach_nhiem", lambda s, g, o: {"ket_luan": "DAT_TIEU_CHI", "tieu_chi": [
        {"id": "G8-AUTO-08", "status": "PASS"}, {"id": "G8-HUMAN-05", "status": "REVIEW"}]})
    monkeypatch.setattr(NTC, "trinh_ky", lambda s, g, o, trach=None: {"trang_thai": "DA_XAC_NHAN", "nguyen_tac": []})
    tk = CK._ba_truc_that(ST, "G8", tmp_path)
    assert tk["_tieu_chi"] == {"G8-AUTO-08": "PASS", "G8-HUMAN-05": "REVIEW"}


def test_trach_nhiem_tra_trang_thai_moi_tieu_chi(monkeypatch, tmp_path):
    """`hoi_dong_cong.trach_nhiem` trả `tieu_chi` (id + status của MỌI tiêu chí) — nguồn của `_tieu_chi`. Đo HÀNH VI
    trên bộ chấm tiêm (cùng khung `test_trach_nhiem_cong_20261009`), không khớp chuỗi mã."""
    import test_trach_nhiem_cong_20261009 as TN  # noqa: PLC0415

    out = TN._de_tai(tmp_path)
    TN._song(monkeypatch, {"G3": ("DRAFT_READY", TN._g3(**{"G3-HUMAN-01": "REVIEW"}))})
    tc = {r["id"]: r["status"] for r in HD.trach_nhiem(TN.STUDY, "G3", out)["tieu_chi"]}
    assert len(tc) == len(HD.PHAN_CONG["G3"]) and tc["G3-HUMAN-01"] == "REVIEW"
    assert all(v == "PASS" for k, v in tc.items() if k != "G3-HUMAN-01")


# ───────────────────────────────────────────────────────────────────────────── khoá đề tài
def _kt(sua=None):
    khau = []
    for g in CK.Q.CONG:
        nam = {t: {"ket": CK.DAT, "phep_do": []} for t in NAM}
        nam.update((sua or {}).get(g, {}))
        khau.append({"gate": g, "truc": {"nam_truc": {"nam": nam}}})
    return {"khau": khau}


def test_khoa_de_tai_doi_truc_cung_ten_cua_moi_cong():
    assert KD.do_nam_truc_khau(_kt(), "dao_duc")["tt"] == KD.XANH
    do = _kt({"G7": {"dao_duc": {"ket": CK.CHUA_DAT, "phep_do": [{"nguon": "tiêu chí G7-HUMAN-02", "tt": "do"}]}}})
    r = KD.do_nam_truc_khau(do, "dao_duc")
    assert r["tt"] == KD.DO and any("G7" in c and "G7-HUMAN-02" in c for c in r["chi_tiet"])
    assert KD.do_nam_truc_khau(do, "tai_lap")["tt"] == KD.XANH
    thieu = copy.deepcopy(_kt())
    thieu["khau"] = [x for x in thieu["khau"] if x["gate"] != "G5"]
    assert KD.do_nam_truc_khau(thieu, "chat_luong")["tt"] == KD.CHUA_DO_TT


def test_khoa_de_tai_gom_nam_truc_cong_vao_truc_de_tai(tmp_path):
    import test_khoa_de_tai_20261210 as TKD  # noqa: PLC0415

    (tmp_path / "exports" / TKD.STUDY).mkdir(parents=True)
    g = TKD.Gia()
    g.kt["khau"][7]["truc"]["nam_truc"]["nam"]["dao_duc"] = {"ket": CK.CHUA_DAT, "phep_do": []}
    kq = KD.danh_gia(TKD.STUDY, tmp_path, nguon=g.nguon())
    assert kq["truc"]["dao_duc"]["tt"] == KD.DO and kq["ket"] == KD.CHUA_DAT
    assert kq["truc"]["tai_lap"]["tt"] == KD.XANH
