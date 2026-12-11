"""Tổng quan ô (10/12/2026, YC-06 «Khoá hệ thống nghiên cứu»): độ chồng lấn nghiên cứu gốc giữa các tổng quan.

CCA = (N − r) / (r·c − r) — Pieper D và cs. J Clin Epidemiol 2014;67(4):368-75 (PMID 24581293); ngưỡng 0–5 nhẹ, 6–10
vừa, 11–15 cao, > 15 rất cao. Giá trị kỳ vọng tính TAY từ công thức (không chép từ chính hàm được kiểm). Phép thử chạy
ngoại tuyến, không cần R/SPSS (kiểm chéo R thật nằm trong bộ giả lập trọn vòng `sr_ma_tong_quan_o`).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import chay_sap_g6 as C  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import tieu_chi_ban_thao as TCB  # noqa: E402

COT = ["tq_a", "tq_b", "tq_c"]


def _ma_tran(*dong):
    return [{"s": f"T{i}", **dict(zip(COT, d))} for i, d in enumerate(dong, 1)]


def test_cca_khop_tinh_tay_va_muc_rat_cao():
    # dòng: 2 + 1 + 2 + 3 = 8 lượt; r = 4; c = 3 ⇒ CCA = 100·(8 − 4)/(12 − 4) = 50
    kq = P.chong_lan_tong_quan(_ma_tran((1, 1, 0), (1, 0, 0), (0, 1, 1), (1, 1, 1)), COT)
    assert (kq["tong_luot_dua_vao"], kq["so_nghien_cuu_goc"], kq["so_tong_quan"]) == (8, 4, 3)
    assert abs(kq["cca_pct"] - 50.0) < 1e-12
    assert kq["muc"] == "rất cao"
    assert [t["so_nghien_cuu"] for t in kq["theo_tong_quan"]] == [3, 3, 2]
    assert "24581293" in kq["nguon"]


@pytest.mark.parametrize("r, n_trung, ky_vong_cca, ky_vong_muc", [
    (3, 0, 0.0, "nhẹ"),       # không chồng lấn
    (20, 1, 5.0, "nhẹ"),      # biên trên «nhẹ»
    (10, 1, 10.0, "vừa"),     # biên trên «vừa»
    (20, 3, 15.0, "cao"),     # biên trên «cao»
    (10, 2, 20.0, "rất cao"),
])
def test_cca_bien_nguong_pieper(r, n_trung, ky_vong_cca, ky_vong_muc):
    # hai tổng quan (c = 2): mỗi nghiên cứu ở đúng một tổng quan, n_trung nghiên cứu ở cả hai ⇒ N = r + n_trung,
    # CCA = 100·n_trung / r
    hang = [{"s": f"T{i}", "tq_a": 1, "tq_b": 1 if i < n_trung else 0} for i in range(r)]
    kq = P.chong_lan_tong_quan(hang, ["tq_a", "tq_b"])
    assert abs(kq["cca_pct"] - ky_vong_cca) < 1e-12
    assert kq["muc"] == ky_vong_muc


@pytest.mark.parametrize("hang, cot, cum", [
    (_ma_tran((1, 1, 0), (1, 0, 0)), ["tq_a"], "≥ 2 cột"),
    (_ma_tran((1, 2, 0), (1, 0, 0)), COT, "phải là 0/1"),
    (_ma_tran((1, 1, 0), (0, 0, 0)), COT, "không thuộc tổng quan nào"),
    (_ma_tran((1, 1, 0)), COT, "≥ 2 nghiên cứu gốc"),
])
def test_cca_tu_choi_du_lieu_sai(hang, cot, cum):
    with pytest.raises(P.TuChoi, match=cum):
        P.chong_lan_tong_quan(hang, cot)


GOP = [{"s": "A", "a": 10, "n1": 100, "c": 20, "n0": 100, "tq_a": 1, "tq_b": 0, "tq_c": 1},
       {"s": "B", "a": 15, "n1": 200, "c": 30, "n0": 200, "tq_a": 1, "tq_b": 1, "tq_c": 1},
       {"s": "C", "a": 5, "n1": 50, "c": 8, "n0": 50, "tq_a": 0, "tq_b": 1, "tq_c": 1}]


def test_gop_co_ma_tran_trich_dan_them_chong_lan_va_so_doi_chieu_r():
    ts = {"nhan_nghien_cuu": "s", "su_kien_can_thiep": "a", "n_can_thiep": "n1", "su_kien_chung": "c",
          "n_chung": "n0", "cot_tong_quan": COT}
    kq = P.tinh("gop", GOP, ts)
    # N = 2 + 3 + 2 = 7; r = 3; c = 3 ⇒ CCA = 100·4/6
    assert abs(kq["chong_lan"]["cca_pct"] - 400 / 6) < 1e-12
    so = P.cac_so_doi_chieu("gop", kq)
    assert (so["chong_lan_n"], so["chong_lan_r"]) == (7, 3)
    # SPSS không tính CCA — khoá chỉ R so (tiền tố trong _CHI_R)
    assert any("chong_lan_cca".startswith(t) for t in P._CHI_R)
    r = P.kich_ban_r("gop", ts, Path("du_lieu.csv"), Path("ra.csv"))
    assert "chong_lan_cca" in r and "'tq_a'" in r
    # R tính lại CCA ĐỘC LẬP bằng cùng công thức Pieper 2014 trên ma trận 0/1 (không nhận số từ Python)
    assert "100 * (n0 - r0) / (r0 * c0 - r0)" in r and "sum(mt)" in r


def test_gop_khong_khai_ma_tran_thi_khong_co_chong_lan():
    ts = {"nhan_nghien_cuu": "s", "su_kien_can_thiep": "a", "n_can_thiep": "n1", "su_kien_chung": "c",
          "n_chung": "n0"}
    kq = P.tinh("gop", GOP, ts)
    assert "chong_lan" not in kq
    assert not any(k.startswith("chong_lan_") for k in P.cac_so_doi_chieu("gop", kq))


def test_dac_ta_g6_noi_cot_tong_quan_sang_co_dong_lenh():
    assert C.THAM_SO["cot_tong_quan"] == ("--cot-tong-quan", "ds")
    assert "cot_tong_quan" in P.LOAI_TUY_CHON["gop"]
    assert "cot_tong_quan" in P.THAM_SO_KHONG_PHAI_COT


def test_ma_tran_trich_dan_mo_phong_theo_nam_tim_va_tu_choi_thu_nghiem_mo_coi():
    spec = {"cot": [["tq_a", 2018], ["tq_b", 2020], ["tq_c", 2024]]}
    rows = [{"study_id": "TN01-2016"}, {"study_id": "TN02-2019"}, {"study_id": "TN03-2024"}]
    GL._ma_tran_trich_dan(rows, spec)
    assert [(r["tq_a"], r["tq_b"], r["tq_c"]) for r in rows] == [(1, 1, 1), (0, 1, 1), (0, 0, 1)]
    with pytest.raises(ValueError, match="không thuộc tổng quan nào"):
        GL._ma_tran_trich_dan([{"study_id": "TN04-2025"}], spec)


def test_k15_khong_coi_de_muc_ket_qua_chua_chu_tong_quan_la_phan_tong_quan_tai_lieu():
    # lỗi đo thật ở lượt trọn vòng 10/12: ghi chú bảng GRADE dưới đề mục kết quả «Tổng hợp các tổng quan hệ thống»
    # bị K15 báo «khẳng định mơ hồ không nguồn» như thể nằm trong chương tổng quan tài liệu
    import kiem_de_cuong_nop_hoi_dong as KDC

    cau = "Phần lớn nghiên cứu trong nước đo thời gian chờ bằng tự báo cáo."
    md_kq = ("# ĐẶT VẤN ĐỀ\n\nCó nguồn [1].\n\n# 5. DỰ KIẾN KẾT QUẢ\n\n"
             "## 5.2. Kết quả theo mục tiêu 1: Tổng hợp các tổng quan hệ thống\n\n" + cau + "\n")
    assert KDC.loi_k15(md_kq) == []
    for de_muc in ("# 3. TỔNG QUAN TÀI LIỆU", "# CHƯƠNG 1. TỔNG QUAN TÀI LIỆU", "## 1.2. Tổng quan về bệnh"):
        loi = KDC.loi_k15(f"{de_muc}\n\n{cau}\n")
        assert len(loi) == 1 and "«Phần lớn»" in loi[0], de_muc


# ── Khối biến thể tổng quan ô: sổ biến thể, đề cương nộp, bản thảo G7 ─────────────────────────────────────────────────
MUC_TQO = {"tieu_chi_tong_quan": "Chỉ tổng hợp các tổng quan hệ thống, không tìm thêm nghiên cứu gốc",
           "chong_lan": "Ma trận trích dẫn và CCA cho kết cục chính",
           "danh_gia_chat_luong": "AMSTAR 2 do hai người đánh giá độc lập",
           "mau_thuan": "Đối chiếu với bài gốc khi số liệu giữa các tổng quan không khớp",
           "do_chac_chan": "GRADE đánh giá lại trên thử nghiệm gốc duy nhất"}


def _meta_tqo(ma="umbrella_review", **them):
    return {"gate_params": {"G1": {"design": "sr_ma", BTTK.KHOA_G1: {"ma": ma, "ly_do": "Đã có nhiều tổng quan",
                                                                       **MUC_TQO}},
                            "G7": dict(them)}}


def test_so_bien_the_jbi_la_nguon_phuong_phap_prior_la_chuan_do_duoc():
    # JBI 2015 là hướng dẫn PHƯƠNG PHÁP — để ở chuan_bao_cao thì K17/K18 coi là chuẩn cơ sở «chưa đo được» mãi mãi
    bt = BTTK.BIEN_THE["umbrella_review"]
    assert [c[0] for c in bt["chuan_bao_cao"]] == ["PRIOR 2022"]
    assert any(c[0].startswith("JBI 2015") for c in bt["nguon_phuong_phap"])
    for ten, _ly in KCM.chuan_cua_bien_the("sr_ma", "umbrella_review"):
        assert TCB.danh_sach_muc_ban_thao(ten, "sr_ma", "umbrella_review") is not None, ten


def test_de_cuong_in_tieu_chi_tong_quan_o_phan_tieu_chuan_chon_khong_o_4_1():
    n = SimpleNamespace(meta=_meta_tqo(), thiet_ke="sr_ma", g1={}, g3={}, g3cp={}, td=SDC.TrichDan({}, []),
                        s=lambda *a: "", sap_text="")
    tc = SDC.dong_tieu_chuan_bien_the(n)
    assert len(tc) == 1 and tc[0].startswith("- Tiêu chí chọn tổng quan hệ thống/phân tích gộp đưa vào: Chỉ tổng hợp")
    van = "\n".join(SDC.khoi_bien_the_thiet_ke(n))
    assert "không tìm thêm nghiên cứu gốc" not in van  # không in hai lần
    assert "Đối chiếu với bài gốc" in van and "GRADE đánh giá lại" in van
    # mục biến thể tự khai «muc_phan_tich» cộng vào tập chung; biến thể khác giữ nguyên tập chung
    assert {"chong_lan", "danh_gia_chat_luong"} <= SDC._muc_phan_tich(BTTK.BIEN_THE["umbrella_review"])
    assert SDC._muc_phan_tich(BTTK.BIEN_THE["crossover"]) == SDC._MUC_PHAN_TICH_BIEN_THE
    assert SDC.dong_tieu_chuan_bien_the(SimpleNamespace(meta={}, td=SDC.TrichDan({}, []))) == []


def _g7_tqo(tmp_path, monkeypatch, meta, tom_tat=None):
    (tmp_path / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le",
                        lambda _d: {"hop_le": tom_tat is not None, "tom_tat": tom_tat or {}})
    return G7._khoi_tong_quan_bien_the_g7(tmp_path, meta, meta["gate_params"]["G7"])


def test_g7_khoi_tong_quan_o_chep_muc_g1_va_ket_qua_g6(tmp_path, monkeypatch):
    tt = {"dac_thu": {"chong_lan": {"so_tong_quan": 3, "so_nghien_cuu_goc": 4, "tong_luot_dua_vao": 8,
                                    "cca_pct": 50.0, "muc": "rất cao", "nguon": "Pieper 2014",
                                    "theo_tong_quan": [{"cot": "tq_a", "so_nghien_cuu": 3}]}},
          "bang_dac_diem_nghien_cuu": {
              "cot": [{"bien": "rob2_tong", "nhan": "RoB 2 chung"}, {"bien": "tq_a", "nhan": "Có trong TQ-A"}],
              "dong": [{"gia_tri": {"rob2_tong": "Thấp"}}, {"gia_tri": {"rob2_tong": "Cao"}},
                       {"gia_tri": {"rob2_tong": "Thấp"}}, {"gia_tri": {"rob2_tong": ""}}]}}
    ra = _g7_tqo(tmp_path, monkeypatch, _meta_tqo(review_quality_ratings="TQ-A: thấp; TQ-B: cao"), tt)
    pp, kq = "\n".join(ra["phuong_phap_3"]), "\n".join(ra["ket_qua"])
    assert "PRIOR 2022" in pp
    for khoa, gia_tri in MUC_TQO.items():
        assert G7._ha_dau(gia_tri) in pp, khoa
    assert "*Cách đánh giá độ chắc chắn chứng cứ:*" in pp  # nhãn bỏ «(vd GRADE)» — lời dặn PI
    assert "CCA = 50,0% (mức «rất cao»" in kq and "Có trong TQ-A: 3" in kq
    assert "*Bảng nguy cơ sai lệch của các nghiên cứu gốc (RoB 2):* Thấp 2; Cao 1 trên 3 nghiên cứu gốc" in kq
    assert "của từng tổng quan:* TQ-A: thấp; TQ-B: cao." in kq


def test_g7_khoi_tong_quan_o_thieu_loi_khai_thi_o_can_va_bien_the_khac_rong(tmp_path, monkeypatch):
    ra = _g7_tqo(tmp_path, monkeypatch, _meta_tqo())
    kq = "\n".join(ra["ket_qua"])
    assert "của từng tổng quan:* [CẦN —" in kq and "CCA" not in kq  # G6 chưa hợp lệ ⇒ không chép số
    assert "review_quality_ratings" in G7.KHOA_TAC_GIA_BAN_THAO  # bộ giả lập chép lời khai theo danh sách này
    # biến thể khác: mọi khu vực rỗng (khu «gioi_thieu» thêm 11/12 cho mục tiêu tổng quan phạm vi — PRISMA-ScR mục 4)
    assert _g7_tqo(tmp_path, monkeypatch, _meta_tqo("crossover")) == {"phuong_phap_3": [], "ket_qua": [],
                                                                      "gioi_thieu": []}


def test_g7_khoi_chuan_bao_cao_goi_khoi_tong_quan_o_o_nhanh_sr_ma(tmp_path, monkeypatch):
    meta = _meta_tqo(review_quality_ratings="TQ-A: thấp")
    _g7_tqo(tmp_path, monkeypatch, meta)
    ra = G7.khoi_chuan_bao_cao_g7(tmp_path, "ZZ-TQO", "sr_ma")
    assert "**§3e Phương pháp riêng của thiết kế — " in "\n".join(ra["phuong_phap_3"])
    assert "của từng tổng quan:* TQ-A: thấp." in "\n".join(ra["ket_qua"])
