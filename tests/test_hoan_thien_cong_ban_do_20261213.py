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
