"""G7 chặn bản thảo thiếu mục chuẩn báo cáo — K18 chế độ NỘP trong G7-AUTO-04 (08/12/2026).

Bối cảnh: khi khoá hệ G8 (08/12/2026) đo được bản thảo «khung xương» của các ca đầu–cuối chỉ có đủ đề mục IMRAD, thiếu
12–23 mục CONSORT/STROBE… mà vẫn qua G7 (G7-AUTO-04 chỉ xét đề mục) rồi qua cả tầng máy của G8. Nay G7-AUTO-04 chấm thêm
từng mục chuẩn báo cáo của thiết kế (+ chuẩn riêng của biến thể) bằng `kiem_ban_thao_tap_chi.k18(nop=True)` trên THÂN
bài. Không thêm mã tiêu chí: phép đo nằm trong G7-AUTO-04 vốn thuộc NTC-G7-2 «Báo cáo đúng chuẩn của thiết kế».

Luật (một chiều an toàn):
- bản đã hết ô chờ (tự nhận là bản nộp) mà còn mục thiếu ⇒ BLOCK, bằng chứng liệt kê mục thiếu;
- còn ô chờ ⇒ REVIEW kèm danh sách mục thiếu (CHẶN khi hết ô mà vẫn thiếu);
- K18 chưa đo được (không rõ thiết kế, lỗi, mục «chưa đo») ⇒ REVIEW — không bao giờ PASS;
- G8 không cần đọc lại K18: G8-AUTO-13 chấm SỐNG trạng thái G7 trên cùng tệp bản thảo.

Ngoại tuyến; mọi tệp ở tmp_path; fixture sai thì sửa fixture, không nới assertion.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
for _p in (str(REPO_ROOT), str(TOOLS_DIR), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import kiem_ban_thao_tap_chi as KB  # noqa: E402
from test_g7_khoa_he_dot_bien_20261208 import _ban_thao, _cham, _ck  # noqa: E402

_PHU_LUC = "\n## PHỤ LỤC — CHECKLIST CONSORT 2025\n| Mục | Nội dung |\n|---|---|\n| 3a | randomisation allocation |\n"


def _k18(vi_pham=(), tom_tat=None, **kw) -> dict:
    tt = {"STROBE 2007": {"dat": 20, "khong_ap_dung": 2}} if tom_tat is None else tom_tat
    return {"vi_pham": list(vi_pham), "ghi_chu": [], "tom_tat": tt, "co_so_lieu": True, **kw}


def _vp(n: int) -> list:
    return [f"K18 STROBE 2007 mục {i} (Chủ đề {i}) thiếu: yếu tố {i} — tiêu chí {i}" for i in range(1, n + 1)]


# ════════════════════════════════════════════════════════════════════════════
# trang_thai_k18_nop — quy kết quả K18 ra trạng thái
# ════════════════════════════════════════════════════════════════════════════

def test_ban_nop_con_muc_thieu_la_chan_va_liet_ke_muc():
    st, ev = G7Q.trang_thai_k18_nop(_k18(_vp(2)), ban_nop=True)
    assert st == "BLOCK", ev
    assert "2 mục chuẩn báo cáo còn THIẾU" in ev and "mục 1 (Chủ đề 1)" in ev and "mục 2 (Chủ đề 2)" in ev, ev


def test_con_o_cho_thi_review_va_bao_se_chan():
    st, ev = G7Q.trang_thai_k18_nop(_k18(_vp(2)), ban_nop=False)
    assert st == "REVIEW", ev
    assert "còn ô chờ" in ev and "CHẶN khi hết ô chờ mà vẫn thiếu" in ev and "mục 2 (Chủ đề 2)" in ev, ev


def test_nhieu_muc_thieu_hien_sau_muc_dau_va_dem_phan_con_lai():
    st, ev = G7Q.trang_thai_k18_nop(_k18(_vp(9)), ban_nop=True)
    assert st == "BLOCK" and "9 mục" in ev, ev
    assert "mục 6 (Chủ đề 6)" in ev and "mục 7 (Chủ đề 7)" not in ev and "(+3 mục)" in ev, ev


def test_muc_thieu_qua_dai_bi_cat_gon():
    st, ev = G7Q.trang_thai_k18_nop(_k18(["x" * 400]), ban_nop=True)
    assert st == "BLOCK" and "x" * 159 + "…" in ev and "x" * 161 not in ev, ev


def test_k18_loi_la_review_chua_do_duoc():
    st, ev = G7Q.trang_thai_k18_nop({"loi": "không chạy được K18: ValueError"}, ban_nop=True)
    assert st == "REVIEW" and "chưa đo được" in ev and "ValueError" in ev, ev


def test_k18_khong_ra_dong_nao_la_review():
    st, ev = G7Q.trang_thai_k18_nop(_k18(tom_tat={}), ban_nop=True)
    assert st == "REVIEW" and "không ra kết quả theo mục nào" in ev, ev


def test_muc_chua_do_la_review_khong_bao_gio_pass():
    st, ev = G7Q.trang_thai_k18_nop(_k18(tom_tat={"STROBE 2007": {"dat": 20, "chua_do": 2}}), ban_nop=True)
    assert st == "REVIEW" and "2 mục CHƯA ĐO ĐƯỢC" in ev, ev


def test_chuan_co_so_chua_do_la_review_khong_bao_gio_pass():
    st, ev = G7Q.trang_thai_k18_nop(_k18(chuan_co_so_chua_do=["CENT 2015"]), ban_nop=True)
    assert st == "REVIEW" and "CHƯA ĐO ĐƯỢC" in ev and "CENT 2015" in ev, ev


def test_chuan_co_dieu_kien_chua_do_ghi_xam_khong_chan():
    st, ev = G7Q.trang_thai_k18_nop(_k18(chuan_dieu_kien_chua_do=["CONSORT-ROUTINE 2021"]), ban_nop=True)
    assert st == "PASS" and "⚪ chuẩn có điều kiện chưa đo" in ev and "CONSORT-ROUTINE 2021" in ev, ev


def test_moi_muc_dat_thi_pass_kem_tom_tat_theo_chuan():
    st, ev = G7Q.trang_thai_k18_nop(_k18(tom_tat={"STROBE 2007": {"dat": 20, "canh_bao": 1}}), ban_nop=True,
                                    tien_to="A8 đủ 7 mục IMRAD")
    assert st == "PASS", ev
    assert ev.startswith("A8 đủ 7 mục IMRAD; ") and "STROBE 2007: canh_bao=1, dat=20" in ev, ev


# ════════════════════════════════════════════════════════════════════════════
# cham_k18_nop — gọi K18 đúng nguồn, đúng chế độ, trên thân bài
# ════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def k18_gia(monkeypatch):
    goi: list = []

    def _gia(md, thiet_ke, nop=False, giao_thuc=False, bien_the=None):
        goi.append({"md": md, "thiet_ke": thiet_ke, "nop": nop, "giao_thuc": giao_thuc, "bien_the": bien_the})
        return _k18()

    monkeypatch.setattr(KB, "k18", _gia)
    return goi


def test_cham_k18_goi_che_do_nop_tren_than_bai_cat_phu_luc(k18_gia):
    G7Q.cham_k18_nop("# Bản thảo\nThân bài." + _PHU_LUC, "rct", {})
    assert len(k18_gia) == 1
    g = k18_gia[0]
    assert g["nop"] is True and g["giao_thuc"] is False and g["thiet_ke"] == "rct", g
    assert g["md"] == "# Bản thảo\nThân bài." and "PHỤ LỤC" not in g["md"] and "randomisation" not in g["md"], g


def test_cham_k18_khong_phu_luc_thi_giu_nguyen_than_bai(k18_gia):
    G7Q.cham_k18_nop("# Bản thảo\nThân bài đầy đủ.\n", "cohort", {})
    assert k18_gia[0]["md"] == "# Bản thảo\nThân bài đầy đủ.\n", k18_gia


def test_cham_k18_chuan_hoa_ma_thiet_ke(k18_gia, monkeypatch):
    import kiem_chuan_de_cuong_theo_muc as KCM

    monkeypatch.setattr(KCM.S, "canonical_design_code", lambda ma: "cross_sectional" if ma == "cat_ngang" else "")
    G7Q.cham_k18_nop("# B\n", "cat_ngang", {})
    assert k18_gia[0]["thiet_ke"] == "cross_sectional", k18_gia


def test_cham_k18_truyen_bien_the_cua_de_tai(k18_gia):
    meta = {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": {"ma": "single_arm"}}}}
    G7Q.cham_k18_nop("# B\n", "cohort", meta)
    assert k18_gia[0]["bien_the"] == "single_arm", k18_gia


def test_cham_k18_khong_bien_the_thi_none(k18_gia):
    G7Q.cham_k18_nop("# B\n", "cohort", {"gate_params": {"G1": {"design": "cohort"}}})
    assert k18_gia[0]["bien_the"] is None, k18_gia


@pytest.mark.parametrize("ma", [None, "", "thiet_ke_la"])
def test_cham_k18_khong_ro_thiet_ke_la_chua_do_khong_goi_k18(k18_gia, ma):
    kq = G7Q.cham_k18_nop("# B\n", ma, {})
    assert "không xác định được thiết kế" in kq.get("loi", "") and not k18_gia, kq


def test_cham_k18_loi_khi_chay_la_chua_do(monkeypatch):
    def _no(*a, **k):
        raise RuntimeError("hỏng")

    monkeypatch.setattr(KB, "k18", _no)
    kq = G7Q.cham_k18_nop("# B\n", "rct", {})
    assert kq == {"loi": "không chạy được K18: RuntimeError"}, kq


def test_k18_that_tren_ban_thao_khung_xuong_rct_bao_thieu_muc():
    """Không giả K18: bản thảo chỉ có đề mục IMRAD (fixture khoá hệ G7) thiếu nhiều mục CONSORT ở chế độ nộp."""
    kq = G7Q.cham_k18_nop(_ban_thao(), "rct", {})
    assert not kq.get("loi") and len(kq["vi_pham"]) >= 5, kq
    assert any("CONSORT" in x for x in kq["vi_pham"]), kq["vi_pham"][:3]


def test_k18_that_tra_chuan_co_so_chua_do_cua_bien_the(monkeypatch):
    """`k18` trả chuẩn riêng của biến thể chưa có tiêu chí dạng có cấu trúc. 11/12/2026 (TQ-10 «A»): CENT 2015 có tiêu
    chí ⇒ không còn «chưa đo»; cơ chế kiểm bằng một chuẩn giả gắn tạm vào biến thể n_of_1."""
    import bien_the_thiet_ke as BT
    import tieu_chi_chuan_de_cuong as TC

    kq = KB.k18(_ban_thao(), "rct", nop=True, bien_the="n_of_1")
    assert kq["chuan_co_so_chua_do"] == [], kq["chuan_co_so_chua_do"]
    gia = "CHUẨN THỬ CHƯA ĐO 2099"
    monkeypatch.setitem(BT.BIEN_THE["n_of_1"], "chuan_bao_cao",
                        tuple(BT.BIEN_THE["n_of_1"]["chuan_bao_cao"]) + ((gia, "nguồn giả", "0"),))
    monkeypatch.setitem(TC.CHUAN_CHUA_CO_NGUON, gia, "chuẩn giả kiểm cơ chế — KHÔNG ĐO ĐƯỢC, không tính là đạt")
    kq = KB.k18(_ban_thao(), "rct", nop=True, bien_the="n_of_1")
    assert kq["chuan_co_so_chua_do"] == [gia], kq["chuan_co_so_chua_do"]
    assert gia not in kq["chuan_dieu_kien_chua_do"], kq["chuan_dieu_kien_chua_do"]


def test_k18_that_khong_bien_the_khong_co_chuan_co_so_chua_do():
    kq = KB.k18(_ban_thao(), "rct", nop=True)
    assert kq["chuan_co_so_chua_do"] == [], kq["chuan_co_so_chua_do"]


def test_k18_khong_ro_thiet_ke_van_co_hai_khoa_chua_do():
    kq = KB.k18(_ban_thao(), "", nop=True)
    assert kq["chuan_co_so_chua_do"] == [] and kq["chuan_dieu_kien_chua_do"] == [] and kq["vi_pham"], kq


# ════════════════════════════════════════════════════════════════════════════
# evaluate_g7_quality — G7-AUTO-04 gộp K18
# ════════════════════════════════════════════════════════════════════════════

def test_ban_nop_thieu_muc_k18_chan_g7_auto_04_va_ca_cong():
    bao = _cham(k18_nop=_k18(_vp(3)))
    c = _ck(bao, "G7-AUTO-04")
    assert c["status"] == "BLOCK" and "3 mục chuẩn báo cáo còn THIẾU" in c["evidence"], c
    assert c["evidence"].startswith("A8 đủ"), c
    assert bao["status"] == G7Q.STATUS_BLOCKED, bao["status"]


def test_con_o_cho_thi_g7_auto_04_review_khong_chan_cong():
    text = _ban_thao(ket_qua="Tỷ lệ tái nhập viện 30 ngày [CẦN KẾT QUẢ THẬT: tỷ lệ hai nhóm].")
    bao = _cham(text, k18_nop=_k18(_vp(3)))
    c = _ck(bao, "G7-AUTO-04")
    assert c["status"] == "REVIEW" and "CHẶN khi hết ô chờ" in c["evidence"], c
    assert bao["status"] == G7Q.STATUS_DRAFT_READY, bao["status"]


def test_o_trong_ngoai_ket_qua_cung_la_chua_phai_ban_nop():
    """Ô chờ ngoài phần kết quả (vd «[CẦN TRÍCH DẪN]») cũng làm bản chưa phải bản nộp ⇒ REVIEW, không CHẶN."""
    text = _ban_thao(them_pp=" Tiêu chuẩn chọn: [CẦN TIÊU CHUẨN CHỌN].")
    c = _ck(_cham(text, k18_nop=_k18(_vp(1))), "G7-AUTO-04")
    assert c["status"] == "REVIEW", c


def test_k18_dat_thi_g7_auto_04_pass_va_cong_confirmed():
    bao = _cham(k18_nop=_k18())
    c = _ck(bao, "G7-AUTO-04")
    assert c["status"] == "PASS" and "K18 chế độ nộp: đủ mục" in c["evidence"], c
    assert bao["status"] == G7Q.STATUS_CONFIRMED, bao["status"]


def test_k18_chua_do_thi_khong_confirmed():
    bao = _cham(k18_nop={"loi": "không xác định được thiết kế G1"})
    assert _ck(bao, "G7-AUTO-04")["status"] == "REVIEW" and bao["status"] != G7Q.STATUS_CONFIRMED, bao["status"]


def test_thieu_de_muc_imrad_van_chan_bang_chung_imrad():
    """Thiếu đề mục IMRAD thì CHẶN bằng chứng IMRAD, K18 không ghi đè (kể cả khi K18 «đạt»)."""
    c = _ck(_cham(_ban_thao(bo="## III. KẾT QUẢ"), k18_nop=_k18()), "G7-AUTO-04")
    assert c["status"] == "BLOCK" and "A8 thiếu mục" in c["evidence"] and "K18" not in c["evidence"], c


def test_khong_truyen_k18_thi_chi_xet_imrad():
    c = _ck(_cham(), "G7-AUTO-04")
    assert c["status"] == "PASS" and "K18" not in c["evidence"], c


def test_nhan_g7_auto_04_noi_ro_k18_va_hanh_dong_chi_lenh_do():
    c = _ck(_cham(k18_nop=_k18(_vp(1))), "G7-AUTO-04")
    assert "K18 chế độ nộp" in c["label"], c
    assert "kiem_ban_thao_tap_chi.py" in c["action"] and "--nop" in c["action"], c


# ════════════════════════════════════════════════════════════════════════════
# evaluate_study — nối dây từ đĩa
# ════════════════════════════════════════════════════════════════════════════

def test_evaluate_study_cham_k18_tren_ban_thao_tren_dia(tmp_path, monkeypatch):
    goi: list = []

    def _gia(text, design_code, meta=None):
        goi.append((text, design_code, meta))
        return _k18(_vp(2))

    monkeypatch.setattr(G7Q, "cham_k18_nop", _gia)
    out = tmp_path / "exports" / "THU"
    out.mkdir(parents=True)
    meta = {"gate_params": {"G1": {"design": "rct", "bien_the_thiet_ke": {"ma": "crossover"}}}}
    (out / "study_meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    # Thiết kế SỐNG lấy từ checkpoint G1 (khác mặc định «cohort» của resolve_design_code).
    (out / "G1_checkpoint.json").write_text(json.dumps({"design": {"internal_code": "rct"}}), encoding="utf-8",
                                            newline="\n")
    (out / "G7_A8_MANUSCRIPT_THU.md").write_text(_ban_thao(), encoding="utf-8", newline="\n")
    bao = G7Q.evaluate_study("THU", out, write=False, repo_root=tmp_path)
    # 25/12/2026: chấm bản làm việc rồi chấm bản gửi đi — mục rơi khi dọn bản thành bài nộp cũng phải bị bắt
    assert [g[0] for g in goi] == [_ban_thao(), BN.ban_sach(_ban_thao(), out, "THU")[0]], goi
    assert goi[0][1] == "rct" == G7Q.GC.resolve_design_code(out)[0], goi
    assert (goi[0][2] or {}).get("gate_params", {}).get("G1", {}).get("bien_the_thiet_ke") == {"ma": "crossover"}
    c = _ck(bao, "G7-AUTO-04")
    assert c["status"] == "BLOCK" and "2 mục chuẩn báo cáo còn THIẾU" in c["evidence"], c


def test_evaluate_study_khong_ban_thao_thi_khong_cham_k18(tmp_path, monkeypatch):
    monkeypatch.setattr(G7Q, "cham_k18_nop", lambda *a, **k: pytest.fail("không được chấm K18 khi vắng bản thảo"))
    out = tmp_path / "exports" / "THU"
    out.mkdir(parents=True)
    c = _ck(G7Q.evaluate_study("THU", out, write=False, repo_root=tmp_path), "G7-AUTO-04")
    assert c["status"] == "BLOCK" and "Không đọc được artifact A8" in c["evidence"], c
