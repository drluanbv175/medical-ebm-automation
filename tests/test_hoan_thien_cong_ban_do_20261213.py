# -*- coding: utf-8 -*-
"""Hoàn thiện cổng theo bản đo tự động từng cổng (13/12/2026).

Bác sĩ 13/12/2026 (nguyên văn): «Đây là đo về sự hoàn thiện của các cổng;Nếu cổng nào chưa đạt 100% hãy hoàn thiện cho
đạt 100% giúp tôi». Bản đo đọc «hướng hoàn thiện» của khung cổng; đo lại trên mã sống, các khoảng hở THẬT phần máy:
  • hai ô cổng × trục chỉ được nguyên tắc xuyên cổng NTC-XN phủ — G2 khoa_hoc, G4 chat_luong ⇒ gắn tiêu chí bộ chấm
    ĐANG CÓ của cổng (config/nam_truc_khoa.json); test chặn tái diễn: MỌI ô 11 × 5 phải có phép đo RIÊNG của cổng;
  • G3: điểm chất lượng chọn mẫu (JBI) và dự báo sai lệch (ROBINS-E) chưa vào gói ký ⇒ mục G3 của gói ký mang khối
    «rủi ro trước khi khoá»; hỏng/thiếu tệp ⇒ «chưa đo được», không bao giờ im lặng như đạt.
Ngoại tuyến, không chạm exports/ thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chuan_khoa as CK  # noqa: E402
import nguyen_tac_cong as NTC  # noqa: E402

from tools import dung_goi_ky as DGK  # noqa: E402

STUDY = "de-tai-gia-hoan-thien-cong"
NAM = [t for t, _ in CK.NAM_TRUC]


# ───────────────────────────────────────────────────────────────────────────── năm trục: phép đo RIÊNG của cổng
def _o_chi_xuyen_cong(ntc, cau_hinh):
    """Ô cổng × trục mà phép đo duy nhất là nguyên tắc xuyên cổng (không nguyên tắc cổng, không tiêu chí bổ sung)."""
    ma_xn = {nt["ma"] for nt in ntc.get("nguyen_tac_xuyen_cong") or []}
    phu = CK.phu_nam_truc(ntc, cau_hinh)
    return sorted(f"{g}×{t}" for g, theo in phu.items() for t, ds in theo.items()
                  if not [x for x in ds if x.split()[-1] not in ma_xn])


def test_moi_o_cong_truc_co_phep_do_rieng_cua_cong():
    """Bản đo 13/12: «trục … không có máy kiểm» — mỗi ô 11 cổng × 5 trục phải có phép đo của CHÍNH cổng đó."""
    assert _o_chi_xuyen_cong(NTC.doc(), CK.doc_nam_truc()) == []


def test_bo_bo_sung_moi_thi_hai_o_quay_lai_chi_xuyen_cong():
    """Phép thử có răng: bỏ hai khối bổ sung 13/12 ⇒ đúng hai ô G2×khoa_hoc, G4×chat_luong lộ ra."""
    ch = json.loads(json.dumps(CK.doc_nam_truc()))
    ch["bo_sung"]["G2"].pop("khoa_hoc")
    ch["bo_sung"]["G4"].pop("chat_luong")
    assert _o_chi_xuyen_cong(NTC.doc(), ch) == ["G2×khoa_hoc", "G4×chat_luong"]


def test_bo_sung_13_12_la_tieu_chi_that_chuan_dung_cong():
    so = json.loads((ROOT / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))
    chuan = {c["ma"]: c for c in so["chuan"]}
    import hoi_dong_cong as HD  # noqa: PLC0415

    ch = CK.doc_nam_truc()["bo_sung"]
    for g, t, can in (("G2", "khoa_hoc", {"G2-AUTO-08", "G2-AUTO-06b"}), ("G4", "chat_luong", {"G4-AUTO-13",
                                                                                              "G4-AUTO-03"})):
        ds = ch[g][t]
        assert {b["tieu_chi"] for b in ds} == can
        for b in ds:
            assert b["tieu_chi"] in HD.PHAN_CONG[g] and g in chuan[b["chuan"]]["ap_dung_cong"], b
            assert "-AUTO-" in b["tieu_chi"], "ô trục còn trống phải có chốt MÁY, không phải chờ người"


# ───────────────────────────────────────────────────────────────────────────── gói ký G3: rủi ro trước khi khoá
def _meta_cat_ngang():
    return {"study_id": STUDY, "gate_params": {"G1": {
        "design": "cross_sectional", "population": "người bệnh ngoại trú", "setting": "phòng khám",
        "sampling_design": ["ngau_nhien_don"],
        "sampling_frame": ("danh sách người bệnh đăng ký khám trong ngày; ghi lý do từ chối và so sánh với người "
                           "từ chối"),
        "bias_controls": [{"sai_lech": "Sai lệch chọn mẫu", "bien_phap": "chọn ngẫu nhiên", "chieu": "về phía không"}],
    }}}


def test_rui_ro_g3_doc_dung_thu_muc_de_tai_va_co_hai_engine(tmp_path):
    od = tmp_path / "exports" / STUDY
    od.mkdir(parents=True)
    (od / "study_meta.json").write_text(json.dumps(_meta_cat_ngang(), ensure_ascii=False), encoding="utf-8",
                                        newline="\n")
    rr = DGK.rui_ro_truoc_khoa_g3(od, STUDY)
    assert "loi" not in rr["chon_mau"] and "loi" not in rr["sai_lech"], rr
    assert rr["chon_mau"]["ket_luan"] in ("CAN_SUA", "CHUA_DU_THONG_TIN", "DAT_PHAN_MAY")
    assert [m["ma"] for m in rr["chon_mau"]["muc"]] == ["JBI-1", "JBI-2", "JBI-3", "JBI-5"]
    assert rr["chon_mau"]["muc"][0]["nhan"] == "Cần người đánh giá", "JBI-1 luôn chờ người — máy không tự cho «Có»"
    assert rr["sai_lech"]["ket_luan"] in ("CAN_BO_SUNG", "DA_PHU_MIEN_CO_TIN_HIEU")
    md = "\n".join(DGK._dong_rui_ro_g3(rr))
    assert "PMID 25197676" in md and "PMID 38555664" in md and "không chặn" in md
    assert "Miền có tín hiệu mà đề cương chưa khai sai lệch: " in md and "Sai lệch chưa nêu chiều: " in md, \
        "thiết kế áp dụng ROBINS-E ⇒ người duyệt phải thấy khoảng trống, chiều, kế hoạch định lượng"
    assert "chưa có kế hoạch định lượng độ lớn: " in md


def test_rui_ro_g3_thieu_tep_la_chua_do_duoc(tmp_path):
    rr = DGK.rui_ro_truoc_khoa_g3(tmp_path / "khong-co", STUDY)
    assert rr["chon_mau"]["loi"].startswith("chưa đo được") and rr["sai_lech"]["loi"].startswith("chưa đo được")
    md = "\n".join(DGK._dong_rui_ro_g3(rr))
    assert md.count("⚪ chưa đo được") == 2


def test_rui_ro_g3_engine_hong_la_chua_do_duoc(tmp_path, monkeypatch):
    od = tmp_path / "exports" / STUDY
    od.mkdir(parents=True)
    (od / "study_meta.json").write_text(json.dumps(_meta_cat_ngang()), encoding="utf-8", newline="\n")
    import chat_luong_chon_mau as CLM  # noqa: PLC0415
    import du_bao_sai_lech as DBS  # noqa: PLC0415

    def hong(*_a, **_k):
        raise KeyError("hỏng")

    monkeypatch.setattr(CLM, "danh_gia", hong)
    monkeypatch.setattr(DBS, "du_bao", hong)
    rr = DGK.rui_ro_truoc_khoa_g3(od, STUDY)
    assert "KeyError" in rr["chon_mau"]["loi"] and "KeyError" in rr["sai_lech"]["loi"]


def test_rui_ro_g3_khong_ap_dung_khong_in_khoang_trong():
    md = "\n".join(DGK._dong_rui_ro_g3({"chon_mau": {"ket_luan": "KHONG_AP_DUNG", "ly_do": "thiết kế rct", "muc": []},
                                        "sai_lech": {"ket_luan": "KHONG_AP_DUNG", "ly_do": "RoB 2",
                                                     "khoang_trong": [], "chua_neu_chieu": [],
                                                     "chua_dinh_luong": []}}))
    assert "KHONG_AP_DUNG" in md and "Miền có tín hiệu" not in md


def _bdm():
    cong = [{"gate": f"G{i}", "da_khoa": False, "status": "READY", "muc": "READY"} for i in range(11)]
    return {"cong": cong, "danh_sach_khoa": [{"gate": "G3", "vai": ["PI"]}]}


def test_goi_ky_muc_g3_mang_khoi_rui_ro_va_md_in_ra(tmp_path, monkeypatch):
    ctx = DGK.NguCanh(STUDY, True, goc=tmp_path)
    ctx.out_dir.mkdir(parents=True, exist_ok=True)
    (ctx.out_dir / "study_meta.json").write_text(json.dumps(_meta_cat_ngang()), encoding="utf-8", newline="\n")
    monkeypatch.setattr(DGK, "_cham_cong_thuong", lambda gate, study, out_dir: {"dau": None, "muc": []})
    ctx.kq["khau_dang_mo"] = {"du_lieu": _bdm()}
    ctx.kq["kiem_de_cuong"] = {"du_lieu": {}}
    g = DGK.lap_goi_ky(ctx)
    m = {(x["gate"], x["loai"]): x for x in g["muc"]}
    g3 = m[("G3", "chot_cong")]
    assert set(g3["rui_ro_truoc_khoa"]) == {"chon_mau", "sai_lech"}
    assert all("rui_ro_truoc_khoa" not in x for k, x in m.items() if k[0] != "G3"), "khối rủi ro chỉ ở mục G3"
    md = DGK.goi_ky_md({**g, "khau": []})
    phan_g3 = md.split("G3 — Chốt cổng")[1].split("### ")[0]
    assert "Rủi ro trước khi khoá" in phan_g3 and "Chất lượng chọn mẫu" in phan_g3 and "Dự báo sai lệch" in phan_g3
    assert g3["ky_duoc_ngay"] is not None and not any("sai lệch" in x for x in g3["dieu_kien"]), \
        "đánh giá hỗ trợ không được thành điều kiện chặn ký"


# ── G4: SAP ↔ bộ máy G6 đo ngay lúc khoá (hướng hoàn thiện G4 — trước nay chỉ lộ ở G6 khi dữ liệu đã khoá) ──────────
def _ghi_sap(out_dir, pp4=None):
    from tests.test_hop_dong_sap_20261123 import _sap

    out_dir.mkdir(parents=True, exist_ok=True)
    van = _sap() if pp4 is None else _sap(pp4=pp4)
    (out_dir / f"G4_A5_SAP_FINAL_{STUDY}.md").write_text(van, encoding="utf-8", newline="\n")


def test_g6_chay_duoc_sap_trong_pham_vi(tmp_path):
    _ghi_sap(tmp_path)
    x = DGK.g6_chay_duoc_sap(tmp_path, STUDY)
    assert x["ket"] == "CHAY_DUOC" and x["ngoai_pham_vi"] == [] and x["bao"] == []
    assert x["so_phan_tich_bat_buoc"] >= 0
    md = DGK._dong_g6_chay_duoc(x)
    assert len(md) == 1 and "`CHAY_DUOC`" in md[0] and "không chặn" in md[0]


def test_g6_chay_duoc_sap_ngoai_pham_vi_cung_nguon_voi_g6(tmp_path):
    import chay_sap_g6 as CS6

    _ghi_sap(tmp_path, pp4="Hồi quy nhị thức âm zero-inflated (ZINB); IRR")
    van = (tmp_path / f"G4_A5_SAP_FINAL_{STUDY}.md").read_text(encoding="utf-8")
    x = DGK.g6_chay_duoc_sap(tmp_path, STUDY)
    assert x["ket"] == "CAN_SCRIPT_RIENG" and len(x["ngoai_pham_vi"]) == 1
    assert x["bao"] == CS6.kiem_ngoai_pham_vi_sap(van) and x["bao"], "lời báo phải cùng một nguồn với G6"
    md = DGK._dong_g6_chay_duoc(x)
    assert "`CAN_SCRIPT_RIENG`" in md[0] and x["ngoai_pham_vi"][0] in md[0]
    assert md[1:] == [f"  - {b}" for b in x["bao"]]


def test_g6_chay_duoc_sap_thieu_sap_la_chua_do_duoc(tmp_path):
    x = DGK.g6_chay_duoc_sap(tmp_path, STUDY)
    assert set(x) == {"loi"} and x["loi"].startswith("chưa đo được")
    assert "⚪" in DGK._dong_g6_chay_duoc(x)[0]


def test_g6_chay_duoc_sap_bo_doc_hong_la_chua_do_duoc(tmp_path, monkeypatch):
    import hop_dong_sap as HDS

    _ghi_sap(tmp_path)

    def _hong(_van):
        raise ValueError("bộ đọc SAP hỏng")

    monkeypatch.setattr(HDS, "rut_noi_dung", _hong)
    x = DGK.g6_chay_duoc_sap(tmp_path, STUDY)
    assert set(x) == {"loi"} and "hợp đồng SAP" in x["loi"]


def test_goi_ky_muc_g4_mang_khoi_g6_va_khong_thanh_dieu_kien(tmp_path, monkeypatch):
    ctx = DGK.NguCanh(STUDY, True, goc=tmp_path)
    _ghi_sap(ctx.out_dir, pp4="Hồi quy nhị thức âm zero-inflated (ZINB); IRR")
    (ctx.out_dir / "study_meta.json").write_text(json.dumps(_meta_cat_ngang()), encoding="utf-8", newline="\n")
    monkeypatch.setattr(DGK, "_cham_cong_thuong", lambda gate, study, out_dir: {"dau": None, "muc": []})
    bdm = _bdm()
    bdm["danh_sach_khoa"] = [{"gate": "G4", "vai": ["PI"]}]
    ctx.kq["khau_dang_mo"] = {"du_lieu": bdm}
    ctx.kq["kiem_de_cuong"] = {"du_lieu": {}}
    g = DGK.lap_goi_ky(ctx)
    m = {(x["gate"], x["loai"]): x for x in g["muc"]}
    g4 = [x for k, x in m.items() if k[0] == "G4"]
    assert g4 and all(x["g6_chay_duoc"]["ket"] == "CAN_SCRIPT_RIENG" for x in g4)
    assert all("g6_chay_duoc" not in x for k, x in m.items() if k[0] != "G4"), "khối G6 chỉ ở mục G4"
    assert all(not any("G6" in d or "ngoài phạm vi" in d for d in x.get("dieu_kien") or []) for x in g4), \
        "thông tin SAP↔G6 không được thành điều kiện chặn ký"
    md = DGK.goi_ky_md({**g, "khau": []})
    phan_g4 = md.split("### ")[[i for i, p in enumerate(md.split("### ")) if p.split(" — ")[0].endswith("G4")][0]]
    assert "Bộ máy G6 chạy được SAP" in phan_g4 and "CAN_SCRIPT_RIENG" in phan_g4


# ───────────────────────────────────────────────────────────────────────────── G8-HUMAN-02: sổ cái ký đúng vai
# Đo phần máy từng cổng 13/12: G8-HUMAN-02 là tiêu chí DUY NHẤT của 228 tiêu chí chưa test nào nhắc tới. Tiêu chí
# vẫn là HUMAN (người phản biện tự ký) — máy chỉ khoá ÁNH XẠ «sổ cái ký hợp lệ ⇒ PASS, chưa ⇒ REVIEW» và đường dây
# evaluate_study → gate_contract.ledger_approved("G8", …) trên đúng bản A9.
def _g8():
    import test_g8_quality_gate as T  # dùng lại fixture chuẩn của bộ chấm G8
    return T


def test_g8_human_02_so_cai_da_ky_thi_pass_va_ghi_ly_do_mac_dinh():
    T = _g8()
    dong = T._row(T._evaluate(ledger_signed=True, ledger_reason=""), "G8-HUMAN-02")
    assert dong["status"] == "PASS"
    assert dong["evidence"] == "ledger_approved=True"


def test_g8_human_02_chua_ky_thi_review_va_mang_nguyen_ly_do_cua_so_cai():
    T = _g8()
    ly_do = "chưa có bản ghi phê duyệt nào cho cổng G8"
    dong = T._row(T._evaluate(ledger_signed=False, ledger_reason=ly_do), "G8-HUMAN-02")
    assert dong["status"] == "REVIEW"
    assert dong["evidence"] == ly_do


def test_g8_human_02_chua_ky_khong_ly_do_van_review_khong_bao_gio_pass():
    T = _g8()
    dong = T._row(T._evaluate(ledger_signed=False, ledger_reason=""), "G8-HUMAN-02")
    assert dong["status"] == "REVIEW"
    assert dong["evidence"] == "ledger_approved=False"


def test_g8_human_02_chi_dan_nguoi_phan_bien_tu_ky_dung_vai():
    T = _g8()
    dong = T._row(T._evaluate(ledger_signed=False, ledger_reason="x"), "G8-HUMAN-02")
    vai = T.G8Q.GC.required_reviewer_role_hint("G8")
    assert vai and f"--gate G8 --reviewer-role {vai}" in dong["action"]


def test_g8_human_02_evaluate_study_hoi_so_cai_dung_cong_g8_tren_ban_a9(tmp_path, monkeypatch):
    T = _g8()
    G8Q = T.G8Q
    out_dir = tmp_path / "exports" / "G8-H02"
    out_dir.mkdir(parents=True)
    goi = []

    def _so_cai(cong, study, artifact, **kw):
        goi.append((cong, study, Path(artifact).name))
        return False

    monkeypatch.setattr(G8Q.GC, "ledger_approved", _so_cai)
    monkeypatch.setattr(G8Q.GC, "gate_block_reason", lambda *a, **k: "băm A9 lệch bản đã ký")
    dong = T._row(G8Q.evaluate_study("G8-H02", out_dir, repo_root=tmp_path, write=False), "G8-HUMAN-02")
    assert goi and goi[0] == ("G8", "G8-H02", G8Q.presubmission_artifact_name("G8-H02"))
    assert dong["status"] == "REVIEW" and dong["evidence"] == "băm A9 lệch bản đã ký"

    goi.clear()
    monkeypatch.setattr(G8Q.GC, "ledger_approved", lambda *a, **k: goi.append(a) or True)
    dong = T._row(G8Q.evaluate_study("G8-H02", out_dir, repo_root=tmp_path, write=False), "G8-HUMAN-02")
    assert dong["status"] == "PASS" and dong["evidence"] == "ledger_approved=True"
