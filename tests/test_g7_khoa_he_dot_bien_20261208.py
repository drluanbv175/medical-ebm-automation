"""Khoá hệ G7 (08/12/2026) — mỗi DÒNG QUYẾT ĐỊNH của `tools/g7_quality_gate.py` có một test bắt đột biến làm yếu nó.

Bối cảnh (bác sĩ, nguyên văn 08/12/2026): «Hãy hoàn thiện cổng G7 sau đó khóa lại cho tôi, hãy thực hiện một cách trung
thực và chuẩn quốc tế…». Trước đợt này sổ `config/dot_bien_dinh_ky.json` chỉ có 9 mục đánh vào bộ chấm G7 (1 597 dòng,
17 tiêu chí) — phần lớn dòng quyết định có thể bị làm yếu mà không chốt nào đỏ. Cùng cách «khoá hệ G0 (M1)» (#560): soạn
đột biến cho từng dòng, chạy, mục nào sống sót thì viết test nhắm đúng dòng đó (KHÔNG nới chốt), rồi nạp sổ G7M-*.

Nguyên tắc: kiểm HÀNH VI qua hàm công khai của bộ chấm; ngoại tuyến; không đọc/ghi exports thật (mọi tệp ở tmp_path);
phụ thuộc nặng (sổ cái, cổng sống, hợp đồng SAP, bộ sinh) thay bằng monkeypatch có chủ đích để mỗi test chỉ đụng MỘT
dòng.
Fixture phải hợp lệ — sai thì sửa fixture, không nới assertion.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
for _p in (str(REPO_ROOT), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cong_song as CS  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gate_contract as GC  # noqa: E402

_CONG = ("G0", "G1", "G2", "G3", "G4", "G5", "G6")
_KQ = "tái nhập viện 30 ngày"

_G7_DA_CHOT = {
    "title": "Tiêu đề thật của bản thảo", "authors": "Tác giả A (Bệnh viện X; ORCID 0000-0000-0000-0001)",
    "author_contributions": "A: ý tưởng, phân tích, viết bản thảo; đáp ứng 4 tiêu chí ICMJE",
    "coi_declared": "Các tác giả không có xung đột lợi ích", "funding_declared": "Không nhận tài trợ",
    "data_sharing_statement": "Dữ liệu đã khử định danh chia sẻ theo yêu cầu hợp lý",
    "ai_use_declared": "Có dùng công cụ AI hỗ trợ soạn khung; tác giả chịu trách nhiệm toàn bộ nội dung",
    "target_journal": "Tạp chí Y học Việt Nam", "manuscript_reviewed_confirmed": True, "reviewed_by_role": "PI",
    "reviewed_at": "2026-12-08T10:00:00",
}


def _td(**muc) -> dict:
    return {g: {"status": muc.get(g, "PASS"), "evidence": f"{g}={muc.get(g, 'PASS')}"} for g in _CONG}


_KHAI_BAO = (
    '**Xung đột lợi ích:** Các tác giả không có xung đột lợi ích.\n'
    '**Tài trợ:** Không nhận tài trợ.\n'
    '**Công cụ AI:** Có dùng công cụ AI hỗ trợ soạn khung; tác giả chịu trách nhiệm toàn bộ nội dung.\n'
    '**Đóng góp tác giả:** Tác giả A: ý tưởng, phân tích, viết bản thảo.\n'
    '**Tính có sẵn dữ liệu:** Dữ liệu đã khử định danh chia sẻ theo yêu cầu hợp lý.\n'
)


def _ban_thao(*, ket_qua: str = "Trong 320 người tham gia, tỷ lệ tái nhập viện 30 ngày là 12,4% so với 18,9%.",
              them_pp: str = "", them_kl: str = "", bo: str = "") -> str:
    """Bản thảo tối thiểu đủ IMRAD, không ô trống, không khẳng định trần; `bo` = tiêu đề mục cần bỏ."""
    muc = [
        ("## TÓM TẮT", f"Thiết kế thử nghiệm; kết cục chính {_KQ}; N = 320."),
        ("## I. GIỚI THIỆU", "Bối cảnh nghiên cứu."),
        ("## II. PHƯƠNG PHÁP", "Cỡ mẫu tính theo công thức so sánh hai tỷ lệ, N = 320." + them_pp),
        ("## III. KẾT QUẢ", ket_qua),
        ("## IV. BÀN LUẬN", "Bàn luận."),
        ("## V. KẾT LUẬN", f"Tỷ lệ {_KQ} thấp hơn ở nhóm can thiệp." + them_kl),
        # 13/12/2026: G7-HUMAN-02 đòi năm khai báo ICMJE NGAY TRONG bản thảo.
        ("## KHAI BÁO", _KHAI_BAO.rstrip("\n")),
        ("## TÀI LIỆU THAM KHẢO", "1. Nguyen A. PMID: 30000001"),
    ]
    return "# BẢN THẢO\n\n" + "\n\n".join(f"{t}\n{n}" for t, n in muc if t != bo) + "\n"


def _meta(text: str, **de) -> dict:
    g7 = dict(_G7_DA_CHOT, dau_van_tay_chot=CS.dau_van_tay(text.replace("\r\n", "\n")))
    for k, v in de.items():
        if v is None:
            g7.pop(k, None)
        else:
            g7[k] = v
    return {"results_final": True, "gate_params": {"G7": g7}}


def _cham(text: str | None = None, *, meta: dict | None = None, **kw) -> dict:
    text = _ban_thao() if text is None else text
    ts = {"manuscript_text": text, "checkpoints": {}, "meta": meta if meta is not None else _meta(text),
          "citation_verification_ok": True, "guardrail_passed": True, "design_drift_warning": None,
          "tien_de": _td(), "ket_qua_g6": {"status": "PASS", "evidence": "giả lập"},
          "do_nhay_g6": {"status": "PASS", "evidence": "giả lập"}, "o_cho_du_kien": [], "lech_alpha": [],
          "dien_sai_kieu": [], "chong_spin": {"status": "PASS", "evidence": "giả lập"}}
    ts.update(kw)
    return G7Q.evaluate_g7_quality(**ts)


def _ghi_json(p: Path, obj: dict) -> None:
    p.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8", newline="\n")


def _ck(bao: dict, ma: str) -> dict:
    return next(r for r in bao["automatic_criteria"] + bao["human_criteria"] if r["id"] == ma)


def test_doi_chung_moi_thu_dat_thi_confirmed():
    """Đối chứng: fixture đủ điều kiện thì PASS_G7_CONFIRMED — mọi test dưới chỉ đổi MỘT yếu tố."""
    bao = _cham()
    assert bao["status"] == G7Q.STATUS_CONFIRMED, [r for r in bao["automatic_criteria"] + bao["human_criteria"]
                                                   if r["status"] != "PASS"]


# ════════════════════════════════════════════════════════════════════════════
# Tiện ích nền
# ════════════════════════════════════════════════════════════════════════════

def test_present_nhan_nhap_va_chuoi_rong_khong_phai_noi_dung():
    assert G7Q._present("[CẦN điền tiêu đề]") is False
    assert G7Q._present("___") is False
    assert G7Q._present("   ") is False
    assert G7Q._present("Nội dung thật") is True


def test_iso_time_phai_doc_duoc():
    assert G7Q._valid_iso_time("hôm qua") is False
    assert G7Q._valid_iso_time("2026-12-08T10:00:00Z") is True


def test_dem_o_ket_qua_that():
    assert G7Q.count_placeholders("[CẦN KẾT QUẢ THẬT — Bảng 2]")["results"] == 1


def test_boc_chi_dan_trong_o_da_dong_va_giu_o_khong_dong():
    chi_dan = "A [CẦN — KHÔNG viết «được Hội đồng Đạo đức phê duyệt» trước khi có thật] B"
    assert "Hội đồng" not in G7Q.strip_placeholder_blocks(chi_dan)
    assert G7Q.find_unsupported_claims(chi_dan, {}) == []
    assert len(G7Q.o_can_chua_dong("Đoạn [CẦN chưa đóng\n\nđoạn sau có ngoặc]")) == 1


def test_khang_dinh_tran_theo_tin_hieu_va_chinh_ta():
    cau = "Nghiên cứu được Hội đồng Đạo đức Bệnh viện X phê duyệt."
    assert G7Q.find_unsupported_claims(cau, {"irb_approved": False})
    assert G7Q.find_unsupported_claims(cau, {"irb_approved": True}) == []
    # «khoá» (dấu kiểu cũ) cũng bị soi như «khóa»
    assert G7Q.find_unsupported_claims("SAP đã được khoá trước khi xem dữ liệu.", {}) == ["khẳng định đã khóa SAP"]


# ════════════════════════════════════════════════════════════════════════════
# Tiền đề sống
# ════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("so_cai,hop_dong", [(False, True), (True, False)])
def test_g2_da_duyet_can_ca_so_cai_lan_hop_dong(tmp_path, monkeypatch, so_cai, hop_dong):
    monkeypatch.setattr(GC, "ledger_approved", lambda *a, **k: so_cai)
    monkeypatch.setattr(GC, "g2_quality_contract_satisfied", lambda *a, **k: hop_dong)
    ok, _ly_do = G7Q.g2_da_duyet("ZZ", tmp_path, repo_root=tmp_path)
    assert ok is False


@pytest.mark.parametrize("muc,ky_vong", [("BLOCKED", "BLOCK"), ("REVIEW", "REVIEW"), ("PASS", "PASS")])
def test_tien_de_song_anh_xa_dung_muc(tmp_path, monkeypatch, muc, ky_vong):
    monkeypatch.setattr(CS, "trang_thai_song", lambda g, *a, **k: {"muc": muc, "status": f"{g}-{muc}"})
    monkeypatch.setattr(G7Q, "g2_da_duyet", lambda *a, **k: (muc == "PASS", "giả lập"))
    td = G7Q.tien_de_song("ZZ", tmp_path, repo_root=tmp_path)
    assert td["G1"]["status"] == ky_vong
    assert td["G2"]["status"] == ky_vong


# ════════════════════════════════════════════════════════════════════════════
# Đối chiếu kết quả G6 (G7-AUTO-03)
# ════════════════════════════════════════════════════════════════════════════

def _khoa(out: Path, status: str = "LOCKED_FOR_ANALYSIS") -> None:
    (out / "DATA_LOCK_manifest.json").write_text(json.dumps(
        {"status": status, "locked_at": "2026-10-01T09:00:00", "sha256": "aaa"}), encoding="utf-8", newline="\n")


def _tt(out: Path, rel: str = "G6_analysis_summary.json", **nd) -> None:
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(nd.pop("_tho", None) or json.dumps(nd), encoding="utf-8", newline="\n")


def _g6(out: Path) -> dict:
    return G7Q.doi_chieu_ket_qua_g6("ZZ", out, _ban_thao())


def test_g6_dat_khi_dung_ban_khoa_va_n_khop(tmp_path):
    _khoa(tmp_path)
    _tt(tmp_path, data_lock={"sha256": "aaa"}, n_total=320)
    assert _g6(tmp_path)["status"] == "PASS"


def test_g6_sha_lech_la_chan(tmp_path):
    _khoa(tmp_path)
    _tt(tmp_path, data_lock={"sha256": "bbb"}, n_total=320)
    assert _g6(tmp_path)["status"] == "BLOCK"


def test_g6_sinh_truoc_khoa_la_chan(tmp_path):
    _khoa(tmp_path)
    _tt(tmp_path, generated="2026-09-01T00:00:00", n_total=320)
    assert _g6(tmp_path)["status"] == "BLOCK"


def test_g6_khong_dau_khong_thoi_diem_va_mtime_khong_tin_la_review(tmp_path, monkeypatch):
    import pipeline_freshness as PF  # noqa: PLC0415

    monkeypatch.setattr(PF, "mtime_khong_tin_duoc", lambda *_a, **_k: "cây vừa dàn phẳng")
    _khoa(tmp_path)
    _tt(tmp_path, n_total=320)
    kq = _g6(tmp_path)
    assert kq["status"] == "REVIEW" and "mtime" in kq["evidence"]


def test_g6_thieu_n_total_la_review_dung_ly_do(tmp_path):
    _khoa(tmp_path)
    _tt(tmp_path, data_lock={"sha256": "aaa"})
    kq = _g6(tmp_path)
    assert kq["status"] == "REVIEW" and "n_total" in kq["evidence"]


def test_g6_n_khong_co_trong_ban_thao_la_review(tmp_path):
    _khoa(tmp_path)
    _tt(tmp_path, data_lock={"sha256": "aaa"}, n_total=999)
    assert _g6(tmp_path)["status"] == "REVIEW"


def test_g6_tom_tat_hong_la_review_khong_doc_duoc(tmp_path):
    _khoa(tmp_path)
    _tt(tmp_path, _tho="không phải json")
    kq = _g6(tmp_path)
    assert kq["status"] == "REVIEW" and "không đọc được" in kq["evidence"]


def test_g6_vang_tom_tat_la_review(tmp_path):
    _khoa(tmp_path)
    assert _g6(tmp_path)["status"] == "REVIEW"


def test_g6_du_lieu_chua_locked_for_analysis_la_chan(tmp_path):
    _khoa(tmp_path, status="DRAFT")
    _tt(tmp_path, data_lock={"sha256": "aaa"}, n_total=320)
    assert _g6(tmp_path)["status"] == "BLOCK"


def test_g6_nhieu_tom_tat_mot_chan_thang_moi_review(tmp_path):
    _khoa(tmp_path)
    _tt(tmp_path, data_lock={"sha256": "aaa"}, n_total=999)                       # REVIEW
    _tt(tmp_path, "06_ket_qua/G6_analysis_summary.json", data_lock={"sha256": "bbb"}, n_total=320)  # BLOCK
    assert _g6(tmp_path)["status"] == "BLOCK"


# ════════════════════════════════════════════════════════════════════════════
# §5 phân tích độ nhạy (G7-AUTO-08)
# ════════════════════════════════════════════════════════════════════════════

def _dac_ta(out: Path, **dt) -> None:
    (out / G7Q.TEP_DAC_TA_G6).write_text(json.dumps(dt, ensure_ascii=False), encoding="utf-8", newline="\n")


def _ban_thao_s5(*tieu_de: str) -> str:
    than = "**§5 Phân tích nhạy cảm**\n" + "".join(f"{t}\nNội dung.\n" for t in tieu_de)
    return _ban_thao(ket_qua="Trong 320 người tham gia.\n\n" + than)


_DN1 = [{"id": "dn1", "vai": "do_nhay"}]


def test_do_nhay_dac_ta_hong_la_review(tmp_path):
    _dac_ta(tmp_path, phan_tich="không phải danh sách")
    assert G7Q.doi_chieu_do_nhay_g6(tmp_path, _ban_thao())["status"] == "REVIEW"


def test_do_nhay_sap_doi_sau_dac_ta_la_review(tmp_path):
    (tmp_path / "SAP.md").write_text("SAP đã sửa", encoding="utf-8", newline="\n")
    _dac_ta(tmp_path, phan_tich=[], nguon_sap="SAP.md", sha256_sap="0" * 64)
    assert G7Q.doi_chieu_do_nhay_g6(tmp_path, _ban_thao())["status"] == "REVIEW"


def test_do_nhay_hop_dong_sap_loi_la_chan(tmp_path, monkeypatch):
    import hop_dong_sap as HD  # noqa: PLC0415

    monkeypatch.setattr(HD, "doc", lambda *_a, **_k: ({}, ["hợp đồng lệch văn bản SAP"]))
    monkeypatch.setattr(HD, "truong", lambda *_a, **_k: [])
    _dac_ta(tmp_path, phan_tich=[], nguon_sap="G4_A5_SAP_FINAL_ZZ.md")
    assert G7Q.doi_chieu_do_nhay_g6(tmp_path, _ban_thao())["status"] == "BLOCK"


def test_do_nhay_cam_ket_sap_khong_co_muc_dac_ta_neo_vao_la_chan(tmp_path, monkeypatch):
    import hop_dong_sap as HD  # noqa: PLC0415

    monkeypatch.setattr(HD, "doc", lambda *_a, **_k: ({"x": 1}, []))
    monkeypatch.setattr(HD, "truong", lambda *_a, **_k: [{"mo_ta": "Phân tích theo quy trình (per-protocol)"}])
    monkeypatch.setattr(G7Q, "_neo_dac_ta", lambda _pt: ["gán đa trị"])
    _dac_ta(tmp_path, phan_tich=_DN1, nguon_sap="G4_A5_SAP_FINAL_ZZ.md")
    assert G7Q.doi_chieu_do_nhay_g6(tmp_path, _ban_thao_s5("**`dn1`**"))["status"] == "BLOCK"


@pytest.mark.parametrize("tieu_de,ky_vong", [
    ((), "BLOCK"),                                   # không có §5 mà SAP cam kết
    (("**`dn1`**",), "PASS"),                       # đối chứng
    (("**`dn1`**", "**`dn2`**"), "BLOCK"),          # ngoài đặc tả
    (("**`dn1`**", "**`dn1`**"), "BLOCK"),          # lặp
    (("**`dn1`** [CẦN KẾT QUẢ]",), "REVIEW"),       # còn chờ kết quả
])
def test_do_nhay_doi_chieu_s5(tmp_path, tieu_de, ky_vong):
    _dac_ta(tmp_path, phan_tich=_DN1)
    van = _ban_thao_s5(*tieu_de) if tieu_de else _ban_thao()
    assert G7Q.doi_chieu_do_nhay_g6(tmp_path, van)["status"] == ky_vong


# ════════════════════════════════════════════════════════════════════════════
# Ô chờ ở chỗ đã có dữ kiện (G7-AUTO-05)
# ════════════════════════════════════════════════════════════════════════════

@pytest.fixture()
def bo_sinh_gia(monkeypatch):
    import run_g7_auto as G7  # noqa: PLC0415

    monkeypatch.setattr(G7, "bang_sai_lech_chot_g7", lambda *_a, **_k: [])
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda *_a, **_k: {})
    monkeypatch.setattr(G7, "_g1_g2_g7", lambda *_a, **_k: ({"secondary_outcomes": ["chất lượng sống"]}, {}, {}))
    monkeypatch.setattr(G7Q, "loi_hop_dong_sap", lambda *_a, **_k: [])
    return G7


def test_o_cho_hop_dong_sap_loi_duoc_bao(tmp_path, bo_sinh_gia, monkeypatch):
    monkeypatch.setattr(G7Q, "loi_hop_dong_sap", lambda *_a, **_k: ["hợp đồng cũ"])
    assert any("hợp đồng cũ" in x for x in G7Q.o_cho_co_du_kien(tmp_path, "ZZ", _ban_thao(), design_code="rct"))


def test_o_cho_co_mau_khi_g3_da_chot(tmp_path, bo_sinh_gia):
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps({"confirmed_n": 320}), encoding="utf-8", newline="\n")
    van = _ban_thao(them_pp=" [CẦN CỠ MẪU TỪ G3]")
    assert any("cỡ mẫu đã chốt ở G3" in x for x in G7Q.o_cho_co_du_kien(tmp_path, "ZZ", van, design_code="rct"))


def test_o_cho_can_thiep_o_thiet_ke_khong_can_thiep(tmp_path, bo_sinh_gia):
    van = _ban_thao(them_pp=" [CẦN bổ sung: ai thực hiện can thiệp]")
    assert any("không có can thiệp" in x
               for x in G7Q.o_cho_co_du_kien(tmp_path, "ZZ", van, design_code="cross_sectional"))


def test_o_cho_ket_cuc_phu_khi_g1_chot_khong_co(tmp_path, bo_sinh_gia, monkeypatch):
    monkeypatch.setattr(bo_sinh_gia, "_g1_g2_g7", lambda *_a, **_k: ({"secondary_outcomes": []}, {}, {}))
    van = _ban_thao(them_pp=" Kết cục phụ: [CẦN]")
    loi = G7Q.o_cho_co_du_kien(tmp_path, "ZZ", van, design_code="rct")
    assert any("G1 chốt không có kết cục phụ" in x for x in loi)


# ════════════════════════════════════════════════════════════════════════════
# α và số phía (G7-AUTO-06)
# ════════════════════════════════════════════════════════════════════════════

@pytest.fixture()
def alpha_gia(monkeypatch):
    import run_g7_auto as G7  # noqa: PLC0415

    monkeypatch.setattr(G7, "_sap_tom_tat", lambda *_a, **_k: {})
    monkeypatch.setattr(G7, "alpha_theo_sap_g7", lambda *_a, **_k: (0.05, "hai phía", "SAP §12"))
    monkeypatch.setattr(G7Q, "loi_hop_dong_sap", lambda *_a, **_k: [])


def test_alpha_hop_dong_loi_la_loi(tmp_path, alpha_gia, monkeypatch):
    monkeypatch.setattr(G7Q, "loi_hop_dong_sap", lambda *_a, **_k: ["thiếu §12"])
    assert G7Q.lech_alpha_g7(tmp_path, "ZZ", _ban_thao())


@pytest.mark.parametrize("cau", ["α = 0.05 (two-sided)", "α = 0,05 (one-sided)"])
def test_alpha_dau_cham_hoac_sai_so_phia_la_loi(tmp_path, alpha_gia, cau):
    assert G7Q.lech_alpha_g7(tmp_path, "ZZ", _ban_thao(them_pp=f" Ngưỡng {cau}."))


def test_alpha_trong_tai_lieu_tham_khao_khong_doi_chieu(tmp_path, alpha_gia):
    van = _ban_thao(them_pp=" Ngưỡng α = 0,05 (hai phía).") + "\n## TÀI LIỆU THAM KHẢO\nBài cũ dùng α = 0,025.\n"
    assert G7Q.lech_alpha_g7(tmp_path, "ZZ", van) == []


# ════════════════════════════════════════════════════════════════════════════
# Chống spin (G7-AUTO-10)
# ════════════════════════════════════════════════════════════════════════════

@pytest.fixture()
def spin_gia(monkeypatch):
    monkeypatch.setattr(G7Q, "ket_cuc_chinh_da_chot", lambda _m: _KQ)
    monkeypatch.setattr(G7Q, "y_nghia_ket_cuc_chinh", lambda *_a, **_k: True)


def _spin(tmp_path, van: str, thiet_ke: str = "rct") -> dict:
    return G7Q.cham_chong_spin(van, tmp_path, "ZZ", {}, thiet_ke)


def test_spin_doi_chung_dat(tmp_path, spin_gia):
    assert _spin(tmp_path, _ban_thao())["status"] == "PASS"


def test_spin_thieu_ket_luan_la_chua_do_duoc(tmp_path, spin_gia):
    kq = _spin(tmp_path, _ban_thao(bo="## V. KẾT LUẬN"))
    assert kq["status"] == "REVIEW" and "chưa có Tóm tắt hoặc Kết luận" in kq["evidence"]


def test_spin_noi_qua_la_chan(tmp_path, spin_gia):
    assert _spin(tmp_path, _ban_thao(them_kl=" Kết quả đã chứng minh hiệu quả."))["status"] == "BLOCK"


def test_spin_nhan_qua_o_thiet_ke_khong_can_thiep_la_chan(tmp_path, spin_gia):
    assert _spin(tmp_path, _ban_thao(them_kl=" Phơi nhiễm gây ra biến cố."), "cohort")["status"] == "BLOCK"


def test_spin_dinh_tinh_noi_qua_la_chan(tmp_path, spin_gia):
    assert _spin(tmp_path, _ban_thao(them_kl=" Kết quả đã chứng minh."), "qualitative")["status"] == "BLOCK"


def test_spin_chua_doc_duoc_ket_cuc_chinh(tmp_path, spin_gia, monkeypatch):
    monkeypatch.setattr(G7Q, "ket_cuc_chinh_da_chot", lambda _m: "")
    kq = _spin(tmp_path, _ban_thao())
    assert kq["status"] == "REVIEW" and "chưa đọc được kết cục chính" in kq["evidence"]


def test_spin_tom_tat_khong_nhac_ket_cuc_chinh(tmp_path, spin_gia):
    van = _ban_thao().replace(f"kết cục chính {_KQ}", "kết cục chính đã chốt")
    assert _spin(tmp_path, van)["status"] == "REVIEW"


def test_spin_khong_kem_hon_phai_neu_phan_quyet_bien(tmp_path, spin_gia):
    _ghi_json(tmp_path / "G3_checkpoint.json", {"hypothesis_type": "non_inferiority"})
    assert _spin(tmp_path, _ban_thao())["status"] == "REVIEW"


def test_spin_khong_doc_duoc_y_nghia_la_review(tmp_path, spin_gia, monkeypatch):
    monkeypatch.setattr(G7Q, "y_nghia_ket_cuc_chinh", lambda *_a, **_k: None)
    assert _spin(tmp_path, _ban_thao())["status"] == "REVIEW"


def test_spin_khong_y_nghia_ma_ket_luan_khong_noi_la_chan(tmp_path, spin_gia, monkeypatch):
    monkeypatch.setattr(G7Q, "y_nghia_ket_cuc_chinh", lambda *_a, **_k: False)
    assert _spin(tmp_path, _ban_thao())["status"] == "BLOCK"


def test_nhac_ket_cuc_can_60_phan_tram_tu_cot_loi():
    assert G7Q._co_nhac("nhập viện", _KQ) is False
    assert G7Q._co_nhac("tỷ lệ tái nhập viện trong 30 ngày", _KQ) is True


def _dien_giai(tmp_path: Path, ktc: str) -> None:
    import dien_giai_ket_qua as DG  # noqa: PLC0415

    bang = ("| " + " | ".join(DG.COT_BANG_CHINH) + " |\n|" + "---|" * len(DG.COT_BANG_CHINH) + "\n"
            f"| {_KQ} | OR | 1,05 | {ktc} | 0,40 | Đối chiếu MCID | `kq.txt` |\n")
    p = DG.duong_dan("ZZ", tmp_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"# Diễn giải\n\n{DG.MUC[0]}\n\n**Bảng 1.** Kết cục chính\n\n{bang}\n{DG.MUC[1]}\n\nÝ nghĩa.\n",
                 encoding="utf-8", newline="\n")


@pytest.mark.parametrize("ktc,ky_vong", [("0,80–1,30", False), ("1,10–2,05", True)])
def test_y_nghia_ket_cuc_chinh_theo_ktc(tmp_path, ktc, ky_vong):
    _dien_giai(tmp_path, ktc)
    assert G7Q.y_nghia_ket_cuc_chinh(tmp_path, "ZZ", _KQ) is ky_vong


# ════════════════════════════════════════════════════════════════════════════
# evaluate_g7_quality — từng tiêu chí và kết luận
# ════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("kw,ma,ky_vong", [
    ({"guardrail_passed": False}, "G7-AUTO-00", "BLOCK"),
    ({"guardrail_passed": None, "checkpoints": {"G7": {"guardrail": {"status": "FAIL", "errors": ["R1"]}}}},
     "G7-AUTO-00", "BLOCK"),
    ({"tien_de": _td(G1="REVIEW")}, "G7-AUTO-01", "REVIEW"),
    ({"design_drift_warning": "G1 rct ≠ G2 cohort"}, "G7-AUTO-01b", "BLOCK"),
    ({"tien_de": _td(G2="BLOCK")}, "G7-AUTO-02", "BLOCK"),
    ({"tien_de": _td(G3="REVIEW")}, "G7-AUTO-02", "REVIEW"),
    ({"tien_de": _td(G5="BLOCK")}, "G7-AUTO-03", "BLOCK"),
    ({"ket_qua_g6": {"status": "BLOCK", "evidence": "sha lệch"}}, "G7-AUTO-03", "BLOCK"),
    ({"tien_de": _td(G6="REVIEW")}, "G7-AUTO-03", "REVIEW"),
    ({"o_cho_du_kien": ["Phương pháp §5 — cỡ mẫu"]}, "G7-AUTO-05", "BLOCK"),
    ({"lech_alpha": ["α = 0.05"]}, "G7-AUTO-06", "BLOCK"),
    ({"citation_verification_ok": None}, "G7-AUTO-07", "REVIEW"),
    ({"citation_verification_ok": False}, "G7-AUTO-07", "REVIEW"),
    ({"do_nhay_g6": {"status": "BLOCK", "evidence": "thiếu dn1"}}, "G7-AUTO-08", "BLOCK"),
    ({"chong_spin": {"status": "BLOCK", "evidence": "nói quá"}}, "G7-AUTO-10", "BLOCK"),
])
def test_tieu_chi_tu_dong_theo_dau_vao(kw, ma, ky_vong):
    assert _ck(_cham(**kw), ma)["status"] == ky_vong


@pytest.mark.parametrize("rf", [None, "true"])
def test_auto03_chi_nhan_results_final_true_that(rf):
    van = _ban_thao()
    meta = _meta(van)
    if rf is None:
        meta.pop("results_final")
    else:
        meta["results_final"] = rf
    assert _ck(_cham(van, meta=meta), "G7-AUTO-03")["status"] == "REVIEW"


def test_auto04_khong_co_ban_thao_va_thieu_muc():
    rong = _ck(_cham("", meta=_meta("")), "G7-AUTO-04")
    assert rong["status"] == "BLOCK" and "Không đọc được" in rong["evidence"]
    van = _ban_thao(bo="## IV. BÀN LUẬN")
    assert _ck(_cham(van, meta=_meta(van)), "G7-AUTO-04")["status"] == "BLOCK"


@pytest.mark.parametrize("them,trich", [
    (" Nguồn tài trợ: ___.", None),                        # ô trống (bộ quét G8-AUTO-04)
    (" Đã rà bằng checklist nội bộ.", None),               # vệt công cụ nội bộ
    (" Ghi chú [CẦN bổ sung nguồn", "KHÔNG đóng ngoặc"),   # ô [CẦN không đóng
])
def test_auto05_con_o_trong_hoac_vet_noi_bo_la_review(them, trich):
    van = _ban_thao(them_pp=them)
    tc = _ck(_cham(van, meta=_meta(van)), "G7-AUTO-05")
    assert tc["status"] == "REVIEW", tc
    if trich:
        assert trich in tc["evidence"]


@pytest.mark.parametrize("cau,td,g2cp", [
    ("Nghiên cứu được Hội đồng Đạo đức Bệnh viện X phê duyệt.", _td(G2="REVIEW"), {}),
    ("Nghiên cứu đã được đăng ký tại ClinicalTrials.gov.", _td(), {}),
    ("SAP đã được khóa trước khi xem dữ liệu.", _td(G4="REVIEW"), {}),
    ("Cơ sở dữ liệu đã được khóa.", _td(G5="REVIEW"), {}),
    ("Informed consent was obtained from all participants.", _td(), {"g2_icf_waiver_approved": True}),
])
def test_auto06_tin_hieu_chi_tu_nguon_tham_quyen(cau, td, g2cp):
    van = _ban_thao(them_pp=" " + cau)
    bao = _cham(van, meta=_meta(van), tien_de=td, checkpoints={"G2": g2cp})
    assert _ck(bao, "G7-AUTO-06")["status"] == "BLOCK"


@pytest.mark.parametrize("de,ma", [
    ({"title": "[CẦN tiêu đề]"}, "G7-HUMAN-01"),
    ({"authors": None}, "G7-HUMAN-01"),
    ({"title": True}, "G7-HUMAN-01"),
    ({"coi_declared": None}, "G7-HUMAN-02"),
    ({"target_journal": None}, "G7-HUMAN-03"),
    ({"manuscript_reviewed_confirmed": False}, "G7-HUMAN-04"),
    ({"manuscript_reviewed_confirmed": "true"}, "G7-HUMAN-04"),
    ({"dau_van_tay_chot": "0000000000000000"}, "G7-HUMAN-04"),
    ({"reviewed_by_role": "thư ký"}, "G7-HUMAN-05"),
    ({"reviewed_at": "hôm qua"}, "G7-HUMAN-05"),
])
def test_tieu_chi_nguoi_chi_nhan_noi_dung_that(de, ma):
    van = _ban_thao()
    bao = _cham(van, meta=_meta(van, **de))
    assert _ck(bao, ma)["status"] == "REVIEW"
    assert bao["status"] == G7Q.STATUS_DRAFT_READY


def test_ket_luan_ba_muc():
    assert _cham(guardrail_passed=False)["status"] == G7Q.STATUS_BLOCKED
    assert _cham(citation_verification_ok=None)["status"] == G7Q.STATUS_DRAFT_READY


# ════════════════════════════════════════════════════════════════════════════
# evaluate_study — đọc ĐÚNG tệp, chấm SỐNG, không tin cache
# ════════════════════════════════════════════════════════════════════════════

@pytest.fixture()
def de_tai(tmp_path, monkeypatch):
    """Đề tài giả trong tmp: bản thảo + study_meta; mọi bộ chấm phụ trợ thay bằng kết quả đạt có chủ đích."""
    import run_g7_auto as G7  # noqa: PLC0415

    out = tmp_path / "exports" / "ZZ"
    out.mkdir(parents=True)
    van = _ban_thao()
    (out / "G7_A8_MANUSCRIPT_ZZ.md").write_text(van, encoding="utf-8", newline="\n")
    (out / "study_meta.json").write_text(json.dumps(_meta(van), ensure_ascii=False), encoding="utf-8", newline="\n")
    goi: dict = {}

    def _guard(text, dang_ky_g2=None, ket_qua_that=False):
        goi.update(dang_ky_g2=dang_ky_g2, ket_qua_that=ket_qua_that)
        return goi.get("loi", []), []

    monkeypatch.setattr(G7, "guardrail_g7", _guard)
    monkeypatch.setattr(G7Q, "tien_de_song", lambda *_a, **_k: goi.get("td", _td()))
    monkeypatch.setattr(G7Q, "doi_chieu_ket_qua_g6", lambda *_a, **_k: {"status": "PASS", "evidence": "giả lập"})
    monkeypatch.setattr(G7Q, "doi_chieu_do_nhay_g6", lambda *_a, **_k: None)
    monkeypatch.setattr(G7Q, "lech_alpha_g7", lambda *_a, **_k: [])
    monkeypatch.setattr(G7Q, "_quet_dien_sai_kieu", lambda _t: [])
    monkeypatch.setattr(G7Q, "cham_chong_spin", lambda *_a, **_k: {"status": "PASS", "evidence": "giả lập"})
    monkeypatch.setattr(G7Q, "o_cho_co_du_kien", lambda *_a, **_k: [])
    # 08/12/2026: K18 chế độ nộp (phần chuẩn báo cáo của G7-AUTO-04) là bộ chấm phụ trợ như các bộ trên — giả lập
    # kết quả đạt có chủ đích (mọi mục CONSORT đạt). Phép chấm K18 thật khoá ở test_g7_k18_nop_20261208 và ca
    # đầu–cuối 8 thiết kế của test_g7_hoan_thien (bản thảo tác giả viết đủ mục, tests/_ban_thao_tac_gia_k18.py).
    monkeypatch.setattr(G7Q, "cham_k18_nop", lambda *_a, **_k: {"tom_tat": {"CONSORT 2025": {"dat": 42}},
                                                                   "vi_pham": []})
    monkeypatch.setattr(GC, "resolve_design_code", lambda *_a, **_k: ("rct", goi.get("lech")))
    return out, tmp_path, goi


def _es(de_tai) -> dict:
    out, goc, _goi = de_tai
    return G7Q.evaluate_study("ZZ", out, write=False, repo_root=goc)


def test_es_guardrail_chay_song_tren_ban_tren_dia(de_tai):
    de_tai[2]["loi"] = ["R1: khẳng định trần"]
    assert _ck(_es(de_tai), "G7-AUTO-00")["status"] == "BLOCK"


def test_es_ket_qua_that_can_results_final(de_tai):
    out = de_tai[0]
    meta = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    meta.pop("results_final")
    (out / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    _es(de_tai)
    assert de_tai[2]["ket_qua_that"] is False


def test_es_so_dang_ky_chi_tin_khi_g2_da_duyet(de_tai):
    out, _goc, goi = de_tai
    _ghi_json(out / "G2_checkpoint.json", {"g2_registration": "NCT01234567"})
    goi["td"] = _td(G2="REVIEW")
    _es(de_tai)
    assert goi["dang_ky_g2"] is None


def test_es_lech_thiet_ke_tinh_song(de_tai):
    de_tai[2]["lech"] = "G1 rct ≠ G2 cohort"
    assert _ck(_es(de_tai), "G7-AUTO-01b")["status"] == "BLOCK"


def test_es_chi_cham_dung_tep_cua_de_tai(de_tai):
    out = de_tai[0]
    (out / "G7_A8_MANUSCRIPT_ZZ.md").rename(out / "G7_A8_MANUSCRIPT_AAA.md")
    tc = _ck(_es(de_tai), "G7-AUTO-04")
    assert tc["status"] == "BLOCK" and "Không đọc được" in tc["evidence"]


def test_es_loi_cham_a12_khong_phai_sach(de_tai, monkeypatch):
    import run_g10_assemble as G10  # noqa: PLC0415

    out = de_tai[0]
    (out / "A12_CITATION_VERIFICATION_ZZ.md").write_text("# A12\n", encoding="utf-8", newline="\n")

    def _hong(*_a, **_k):
        raise RuntimeError("giả lập")

    monkeypatch.setattr(G10, "citation_verification_ok", _hong)
    tc = _ck(_es(de_tai), "G7-AUTO-07")
    assert tc["status"] == "REVIEW" and "không chấm được A12" in tc["evidence"]


def test_es_o_cho_ghi_luc_sinh_van_chan(de_tai):
    out = de_tai[0]
    _ghi_json(out / "G7_checkpoint.json", {"o_cho_co_du_kien_khi_sinh": ["Phương pháp §5 — cỡ mẫu đã chốt ở G3"]})
    assert _ck(_es(de_tai), "G7-AUTO-05")["status"] == "BLOCK"


def test_es_doi_chung_dat(de_tai):
    bao = _es(de_tai)
    xau = [r for r in bao["automatic_criteria"] if r["status"] != "PASS" and r["id"] != "G7-AUTO-07"]
    assert xau == [], xau


# ════════════════════════════════════════════════════════════════════════════
# guardrail_g7 (run_g7_auto) — dòng sinh LỖI quyết định G7-AUTO-00 (R6 chỉ đếm/cảnh báo, không phải dòng quyết định)
# ════════════════════════════════════════════════════════════════════════════

def _gr(them: str = "", *, nhan: str = "DRAFT — DRAFT", disclaimer: bool = True, **kw) -> list[str]:
    import run_g7_auto as G7  # noqa: PLC0415

    van = f"# BẢN THẢO {nhan}\n\n## III. KẾT QUẢ\nMô tả.{them}\n\n## IV. BÀN LUẬN\nBàn luận.\n" + (
        "\nCần bác sĩ kiểm chứng.\n" if disclaimer else "\n")
    loi, _canh_bao = G7.guardrail_g7(van, **kw)
    return [x[:2] for x in loi]


def test_guardrail_doi_chung_sach():
    assert _gr() == []


@pytest.mark.parametrize("them,co_loi", [
    (" Mã người bệnh 123456789012 đã ghi.", True),         # bimat-mien: dãy số giả thử R1 (9–12 chữ số)
    (" Số quyết định IRB 1234567890.", False),           # có ngữ cảnh hành chính
    (" Người bệnh 01/02/1960 sinh tại X.", True),         # ngày sinh cụ thể
])
def test_guardrail_r1_pii(them, co_loi):
    assert ("R1" in _gr(them)) is co_loi


@pytest.mark.parametrize("them,dang_ky,co_loi", [
    (" Đăng ký: NCT01234567.", None, True),                   # tự gán
    (" Đăng ký: NCT01234567.", "NCT07654321", True),          # khác số G2 đã duyệt
    (" Đăng ký: NCT01234567.", "NCT01234567", False),         # trùng số G2 đã duyệt
    (" Đăng ký: NCT01234567 [CẦN xác nhận số].", None, False),  # chỗ chờ, không phải bịa
])
def test_guardrail_r2_nct(them, dang_ky, co_loi):
    assert ("R2" in _gr(them, dang_ky_g2=dang_ky)) is co_loi


def test_guardrail_r3_tu_nhan_locked():
    assert "R3" in _gr("\nTrạng thái hiện tại: LOCKED")


@pytest.mark.parametrize("nhan,that,co_loi", [("DRAFT", False, True), ("", True, False), ("DRAFT DRAFT", False, False)])
def test_guardrail_r4_nhan_draft(nhan, that, co_loi):
    assert ("R4" in _gr(nhan=nhan, ket_qua_that=that)) is co_loi


@pytest.mark.parametrize("them,that,co_loi", [
    (" HR 0,64; 95%CI 0,45-0,91.", False, True),                         # gõ cứng, dấu phẩy thập phân
    (" [CẦN KẾT QUẢ THẬT — HR 0,64; 95%CI 0,45-0,91]", False, False),     # nằm trong ô chờ
    (" HR 0,64; 95%CI 0,45-0,91.", True, False),                          # kết quả đã THẬT ⇒ cảnh báo
])
def test_guardrail_r5_ket_qua_go_cung(them, that, co_loi):
    assert ("R5" in _gr(them, ket_qua_that=that)) is co_loi


def test_guardrail_r7_thieu_disclaimer():
    assert "R7" in _gr(disclaimer=False)
