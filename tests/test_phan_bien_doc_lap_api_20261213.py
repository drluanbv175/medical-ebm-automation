"""Phản biện độc lập G8 bằng Claude API (13/12/2026, bác sĩ: «phản biện độc lập sẽ dùng API Claude»).

Kiểm: công cụ `tools/phan_bien_doc_lap_api.py` (chạy khô, sàng PII, không ghi đè bản người viết, kiểm nguyên văn, thẩm
tra, tổng hợp tất định, tệp nguồn gốc, vòng sau); mô-đun thuần `nguon_goc_phan_bien.py`; luật mới ở G8-HUMAN-01/04 và
G9-HUMAN-04. Không gọi mạng, không đọc khoá thật: khách API là khách giả, sổ chi phí là tệp tạm.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO / "tools", REPO / "tests"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import api_claude_nc as API  # noqa: E402
import g8_quality_gate as G8Q  # noqa: E402
import nguon_goc_phan_bien as NG  # noqa: E402
import phan_bien_doc_lap_api as PB  # noqa: E402

STUDY = "S-PB"
LUC = dt.datetime(2026, 12, 13, 21, 30, 0)

BAN_THAO = """# Hiệu quả can thiệp X trên tử vong 12 tháng

## Tóm tắt
Nghiên cứu đánh giá can thiệp X.

## Phương pháp
Kết cục chính là tử vong do mọi nguyên nhân trong 12 tháng.
Phân tích dùng hồi quy logistic, không báo khoảng tin cậy.

## Kết quả
Tổng cộng 120 người tham gia được phân tích; tỷ lệ tử vong 12 tháng là 8%.
Trong Tóm tắt ghi 118 người tham gia.

## Bàn luận
Can thiệp X chắc chắn làm giảm tử vong.
"""

LOI_NGHIEM = {"lang_kinh": "thong_ke", "dong": 8, "trich": "Phân tích dùng hồi quy logistic, không báo khoảng tin cậy.",
              "van_de": "Không báo khoảng tin cậy 95% cho ước lượng chính.", "de_xuat": "Báo OR kèm KTC 95%."}
GOP_Y = {"dong": 15, "trich": "Can thiệp X chắc chắn làm giảm tử vong.", "gop_y": "Diễn đạt quá mức với thiết kế."}
BIA = {"lang_kinh": "phuong_phap", "dong": 3, "trich": "câu không hề có trong bản thảo",
       "van_de": "Phát hiện bịa trích dẫn.", "de_xuat": "—"}


def _tra_loi(kn="sua_lon", nghiem=(LOI_NGHIEM,), nho=(GOP_Y,), **them):
    d = {"khuyen_nghi": kn, "ly_do": "Còn vấn đề thống kê cần sửa trước khi nộp.",
         "lang_kinh": {"phuong_phap": "dat", "thong_ke": "loi_nghiem_trong" if nghiem else "dat",
                       "liem_chinh": "loi_nho"},
         "loi_nghiem_trong": list(nghiem), "gop_y_nho": list(nho), "cau_hoi": ["Vì sao chọn hồi quy logistic?"],
         "checklist": {"chuan": "CONSORT 2025", "dat": 20, "tong": 25, "muc_thieu": ["sơ đồ luồng"]},
         "trich_dan_nghi_van": [], "vong_truoc": []}
    d.update(them)
    return json.dumps(d, ensure_ascii=False)


def _resp(text, model, id_="msg_test"):
    return SimpleNamespace(content=[SimpleNamespace(text=text)], stop_reason="end_turn", model=model, id=id_,
                           usage=SimpleNamespace(input_tokens=1000, output_tokens=200), stop_details=None)


class Khach:
    """Khách API giả: trả theo model (A/B) và theo lời dặn (thẩm tra)."""

    def __init__(self, a=None, b=None, tham_tra=None):
        self.goi = []
        self.a = a if a is not None else _tra_loi()
        self.b = b if b is not None else _tra_loi()
        self.tt = tham_tra
        self.messages = SimpleNamespace(create=self._tao_thuong, stream=self._luong)
        self.beta = SimpleNamespace(messages=self.messages)

    def _tao_thuong(self, **kw):
        # Như SDK thật (17/12/2026): gọi KHÔNG stream với max_tokens > 21.333 bị từ chối.
        if kw.get("max_tokens", 0) > 21_333:
            raise ValueError("Streaming is required for operations that may take longer than 10 minutes.")
        return self._tao(**kw)

    def _luong(self, **kw):
        kq = self._tao(**kw)
        self.goi[-1]["_stream"] = True
        return contextlib.nullcontext(SimpleNamespace(get_final_message=lambda: kq))

    def _tao(self, **kw):
        self.goi.append(kw)
        if "THẨM TRA" in str(kw.get("system")):
            if self.tt is None:
                n = str(kw["messages"][0]["content"]).count('"id":')
                return _resp(json.dumps({"phan_quyet": [{"id": i, "ket_luan": "giu", "muc_moi": None,
                                                         "trung_voi": None, "ly_do": "có thật"}
                                                        for i in range(1, n + 1)]}), kw["model"], "msg_tt")
            return _resp(self.tt(kw) if callable(self.tt) else self.tt, kw["model"], "msg_tt")
        tra = self.a if kw["model"] == PB.MODEL_A_MAC_DINH else self.b
        return _resp(tra, kw["model"], f"msg_{kw['model']}")


@pytest.fixture
def so(tmp_path, monkeypatch):
    monkeypatch.setattr(API, "SO_CHI_PHI", str(tmp_path / "so-chi-phi.json"))
    monkeypatch.setattr(API, "NHAT_KY_API", str(tmp_path / "nhat-ky.json"))
    monkeypatch.delenv("EBM_API_CLAUDE_TRAN_USD_THANG", raising=False)
    return tmp_path


def _goc(tmp_path, van=BAN_THAO):
    goc = tmp_path / "goc"
    out = goc / "exports" / STUDY
    out.mkdir(parents=True)
    (out / f"G7_A8_MANUSCRIPT_{STUDY}.md").write_text(van, encoding="utf-8", newline="\n")
    return goc, out


def _chay(goc, khach, *them, luc=LUC):
    return PB.main(["--study", STUDY, "--goi-api", *them], client=khach, goc=goc, luc=luc)


def _doc(out):
    bc = (out / f"G8_PEER_REVIEW_REPORT_{STUDY}.md").read_text(encoding="utf-8")
    ng = json.loads((out / NG.ten_nguon_goc(STUDY)).read_text(encoding="utf-8"))
    return bc, ng


# ── Công cụ: ranh giới ──────────────────────────────────────────────────────────────────────────────────────────────
def test_chay_kho_khong_goi_khong_ghi(tmp_path, so, capsys):
    goc, out = _goc(tmp_path)
    kh = Khach()
    assert PB.main(["--study", STUDY], client=kh, goc=goc) == 0
    assert kh.goi == [] and not (out / f"G8_PEER_REVIEW_REPORT_{STUDY}.md").exists()
    assert "CHẠY KHÔ" in capsys.readouterr().out


def test_pii_nguoi_benh_thi_khong_gui(tmp_path, so):
    goc, out = _goc(tmp_path, BAN_THAO + "\nLiên hệ người bệnh: 0912345678\n")
    kh = Khach()
    assert _chay(goc, kh) == 3
    assert kh.goi == []


def test_doi_cccd_va_doi_doi_khong_phai_pii():
    assert PB.quet_pii("doi:10.1001/jama.2026.123456789 PMID: 123456789 NCT01234567") == []
    assert PB.quet_pii("CCCD 012345678901") != []


def test_khong_ghi_de_ban_nguoi_viet(tmp_path, so):
    goc, out = _goc(tmp_path)
    nguoi = out / f"G8_PEER_REVIEW_REPORT_{STUDY}.md"
    nguoi.write_text("# Nhận xét của người phản biện thật\n", encoding="utf-8", newline="\n")
    kh = Khach()
    assert _chay(goc, kh) == 3
    assert kh.goi == [] and nguoi.read_text(encoding="utf-8").startswith("# Nhận xét của người")


def test_khuyen_nghi_la_thi_ma_2_khong_ghi(tmp_path, so):
    goc, out = _goc(tmp_path)
    assert _chay(goc, Khach(a=_tra_loi(kn="dong_y"))) == 2
    assert not (out / NG.ten_nguon_goc(STUDY)).exists()


# ── Công cụ: một vòng đầy đủ ───────────────────────────────────────────────────────────────────────────────────────
def test_mot_vong_ra_ban_dung_khuon_va_nguon_goc_khop(tmp_path, so):
    goc, out = _goc(tmp_path)
    kh = Khach(a=_tra_loi(nghiem=(LOI_NGHIEM, BIA)))
    assert _chay(goc, kh) == 1  # còn lỗi nghiêm trọng ⇒ «cần sửa thêm»
    bc, ng = _doc(out)
    assert G8Q.review_report_issues(bc) == []
    assert G8Q.khai_bao_nguoi_phan_bien(bc) == ([], [])
    assert G8Q.muc_khuyen_nghi(bc) == "sửa lớn" and G8Q.ket_luan_tong_the(bc) == "can_sua"
    so_loi, thieu = G8Q.loi_nghiem_trong(bc)
    assert so_loi == 2 and thieu == []  # A và B nêu cùng lỗi; thẩm tra không đánh dấu trùng ⇒ tính cả hai
    assert NG.kiem_nguon_goc(bc, BAN_THAO, ng) == []
    assert ng["reviewer_ref"] == NG.TIEN_TO_REF + ng["ma_luot"] and ng["ma_luot"] in bc
    assert [x["model"] for x in ng["phan_bien"]] == [PB.MODEL_A_MAC_DINH, PB.MODEL_B_MAC_DINH]
    assert all(x["id_phan_hoi"].startswith("msg_") for x in ng["phan_bien"])
    assert "câu không hề có" not in bc.split("## Phụ lục C")[0]  # phát hiện bịa không vào bảng lỗi
    assert "Phụ lục C" in bc
    vong = list((out / NG.THU_MUC_VONG).glob("VONG_1_*"))
    assert len(vong) == 1 and (vong[0] / "tra_loi_tho_A.txt").is_file()


def test_trung_lap_giua_hai_nguoi_duoc_gop(tmp_path, so):
    goc, out = _goc(tmp_path)

    def tt(kw):
        return json.dumps({"phan_quyet": [
            {"id": 1, "ket_luan": "giu"}, {"id": 2, "ket_luan": "giu"},
            {"id": 3, "ket_luan": "giu", "trung_voi": 1}, {"id": 4, "ket_luan": "giu", "trung_voi": 2}]})
    assert _chay(goc, Khach(tham_tra=tt)) == 1
    bc, ng = _doc(out)
    assert G8Q.loi_nghiem_trong(bc)[0] == 1 and ng["tong_hop"]["so_nho"] == 1
    assert "Phụ lục D" in bc


def test_tham_tra_loai_het_loi_nghiem_trong_thi_ha_ve_sua_nho(tmp_path, so):
    goc, out = _goc(tmp_path)

    def tt(kw):
        return json.dumps({"phan_quyet": [
            {"id": 1, "ket_luan": "loai", "ly_do": "đoạn khác đã báo KTC"}, {"id": 2, "ket_luan": "giu"},
            {"id": 3, "ket_luan": "loai", "ly_do": "trùng, đã báo"}, {"id": 4, "ket_luan": "giu", "trung_voi": 2}]})
    assert _chay(goc, Khach(tham_tra=tt)) == 0
    bc, ng = _doc(out)
    assert G8Q.muc_khuyen_nghi(bc) == "sửa nhỏ" and G8Q.ket_luan_tong_the(bc) == "san_sang"
    assert G8Q.loi_nghiem_trong(bc)[0] == 0
    assert ng["phan_bien"][0]["khuyen_nghi_hieu_luc"] == "sua_nho" and "Phụ lục B" in bc


def test_tham_tra_chi_ha_muc_khong_nang(tmp_path, so):
    goc, out = _goc(tmp_path)
    kh = Khach(a=_tra_loi(kn="sua_nho", nghiem=()), b=_tra_loi(kn="sua_nho", nghiem=()),
               tham_tra=json.dumps({"phan_quyet": [{"id": 1, "ket_luan": "giu", "muc_moi": "nghiem_trong"},
                                                   {"id": 2, "ket_luan": "giu"}]}))
    assert _chay(goc, kh) == 0
    bc, _ng = _doc(out)
    assert G8Q.loi_nghiem_trong(bc)[0] == 0


def test_ha_muc_nghiem_trong_xuong_nho(tmp_path, so):
    goc, out = _goc(tmp_path)
    kh = Khach(b=_tra_loi(kn="sua_nho", nghiem=(), nho=()),
               tham_tra=json.dumps({"phan_quyet": [{"id": 1, "ket_luan": "giu", "muc_moi": "nho"},
                                                   {"id": 2, "ket_luan": "giu"}]}))
    assert _chay(goc, kh) == 0
    bc, ng = _doc(out)
    assert ng["tong_hop"] == {"khuyen_nghi": "sua_nho", "san_sang_nop": True, "so_nghiem_trong": 0, "so_nho": 2}
    assert "hạ từ lỗi nghiêm trọng" in bc


def test_tham_tra_hong_thi_giu_het_va_nguon_goc_doi_chay_lai(tmp_path, so):
    goc, out = _goc(tmp_path)
    assert _chay(goc, Khach(tham_tra="không phải JSON")) == 1
    bc, ng = _doc(out)
    assert ng["tham_tra"]["loi"] and G8Q.loi_nghiem_trong(bc)[0] == 2
    assert any("thẩm tra" in v for v in NG.kiem_nguon_goc(bc, BAN_THAO, ng))


def test_vong_sau_dua_muc_vong_truoc_vao_loi_nhan(tmp_path, so):
    goc, out = _goc(tmp_path)
    _chay(goc, Khach())
    kh2 = Khach(a=_tra_loi(vong_truoc=[{"id": 1, "da_xu_ly": True, "ghi_chu": "đã thêm KTC"}]))
    _chay(goc, kh2, luc=LUC + dt.timedelta(hours=1))
    bc, ng = _doc(out)
    assert ng["vong"] == 2 and "VÒNG TRƯỚC" in kh2.goi[0]["messages"][0]["content"]
    assert "Phụ lục A" in bc and "đã xử lý" in bc
    assert len(list((out / NG.THU_MUC_VONG).glob("VONG_*"))) == 2


def test_tong_hop_lay_muc_nghiem_nhat_va_san_sua_lon():
    a = {"vai": "A", "khuyen_nghi": "chap_nhan", "nghiem_trong": [], "khong_xac_minh": []}
    b = {"vai": "B", "khuyen_nghi": "tu_choi", "nghiem_trong": [], "khong_xac_minh": []}
    assert PB.tong_hop([a, b], [])["khuyen_nghi"] == "tu_choi"
    giu = [{"nguoi": "A", "muc": "nghiem_trong"}]
    th = PB.tong_hop([a, dict(b, khuyen_nghi="chap_nhan")], giu)
    assert th["khuyen_nghi"] == "sua_lon" and th["san_sang"] is False


def test_api_ghi_ma_phan_hoi_chi_khi_la_chuoi(so):
    kh = Khach(a='{"x": 1}')
    assert API.goi("x", model=PB.MODEL_A_MAC_DINH, client=kh).id_phan_hoi == f"msg_{PB.MODEL_A_MAC_DINH}"
    kh.messages.create = lambda **kw: SimpleNamespace(content=[SimpleNamespace(text="{}")], stop_reason="end_turn",
                                                      model=kw["model"], stop_details=None, id=123,
                                                      usage=SimpleNamespace(input_tokens=1, output_tokens=1))
    assert API.goi("x", model=PB.MODEL_A_MAC_DINH, client=kh).id_phan_hoi is None


# ── Nguồn gốc: chống sửa tay ────────────────────────────────────────────────────────────────────────────────────────
@pytest.fixture
def ban_api(tmp_path, so):
    goc, out = _goc(tmp_path)
    _chay(goc, Khach(a=_tra_loi(kn="sua_nho", nghiem=()), b=_tra_loi(kn="chap_nhan", nghiem=(), nho=())))
    return _doc(out)


def test_ban_nguoi_viet_khong_ap_nguon_goc():
    assert NG.kiem_nguon_goc("# Nhận xét người viết", "x", None) == []


def test_sua_tay_ban_api_bi_bat(ban_api):
    bc, ng = ban_api
    sua = bc.replace("☒ Sửa nhỏ", "☐ Sửa nhỏ").replace("☐ Chấp nhận", "☒ Chấp nhận")
    assert any("SỬA" in v for v in NG.kiem_nguon_goc(sua, BAN_THAO, ng))


def test_ban_thao_doi_sau_phan_bien_bi_bat(ban_api):
    bc, ng = ban_api
    assert any("ĐỔI" in v for v in NG.kiem_nguon_goc(bc, BAN_THAO + "\nThêm một dòng.\n", ng))


def test_thieu_tep_nguon_goc_bi_bat(ban_api):
    bc, _ng = ban_api
    assert NG.kiem_nguon_goc(bc, BAN_THAO, None)


def test_mot_nguoi_phan_bien_khong_du(ban_api):
    bc, ng = ban_api
    ng = dict(ng, phan_bien=ng["phan_bien"][:1])
    assert any("≥ 2" in v for v in NG.kiem_nguon_goc(bc, BAN_THAO, ng))


def test_ref_g8_phai_khop_luot_api(ban_api):
    bc, ng = ban_api
    assert NG.kiem_ref_g8(ng["reviewer_ref"], bc, ng) is None
    assert NG.kiem_ref_g8("phan-bien-api:20990101T000000-deadbeef", bc, ng)
    assert NG.kiem_ref_g8("REV-77", bc, ng)  # bản API mà ref không mang tiền tố
    assert NG.kiem_ref_g8("phan-bien-api:x", "# bản người viết", None)
    assert NG.kiem_ref_g8("REV-77", "# bản người viết", None) is None


# ── Cổng G8: HUMAN-01 / HUMAN-04 ──────────────────────────────────────────────────────────────────────────────────
def _g8(bc, ng, ref=None, ban_thao=BAN_THAO):
    import test_g8_quality_gate as T

    refs = {"G2": "IRB-01", "G4": "STAT-01", "G8": ref if ref is not None else ng["reviewer_ref"], "G9": "PI-01"}
    r = T._evaluate(manuscript_text=ban_thao, review_report_text=bc, review_provenance=ng, cross_gate_refs=refs)
    return T._row(r, "G8-HUMAN-01"), T._row(r, "G8-HUMAN-04")


def test_g8_ban_api_nguon_goc_khop_thi_human_01_04_dat(ban_api):
    bc, ng = ban_api
    h1, h4 = _g8(bc, ng)
    assert h1["status"] == "PASS" and "Claude API" in h1["evidence"]
    assert h4["status"] == "PASS"


def test_g8_ban_api_thieu_nguon_goc_thi_human_01_review(ban_api):
    bc, _ng = ban_api
    import test_g8_quality_gate as T

    r = T._evaluate(manuscript_text=BAN_THAO, review_report_text=bc, review_provenance=None)
    assert T._row(r, "G8-HUMAN-01")["status"] == "REVIEW"
    assert "nguồn gốc API" in T._row(r, "G8-HUMAN-01")["evidence"]


def test_g8_ban_thao_doi_thi_human_01_review(ban_api):
    bc, ng = ban_api
    h1, _h4 = _g8(bc, ng, ban_thao=BAN_THAO + "\nSửa sau phản biện.\n")
    assert h1["status"] == "REVIEW" and "ĐỔI" in h1["evidence"]


def test_g8_ref_sai_luot_thi_human_04_review(ban_api):
    bc, ng = ban_api
    assert _g8(bc, ng, ref="phan-bien-api:khac")[1]["status"] == "REVIEW"
    assert _g8(bc, ng, ref="REV-77")[1]["status"] == "REVIEW"


def test_g8_ban_nguoi_viet_khong_doi_hanh_vi():
    import test_g8_quality_gate as T

    r = T._evaluate()
    assert T._row(r, "G8-HUMAN-01")["status"] == "PASS" and T._row(r, "G8-HUMAN-04")["status"] == "PASS"


def test_g8_evaluate_study_doc_tep_nguon_goc(tmp_path, monkeypatch):
    goi = {}

    def gia(**kw):
        goi.update(kw)
        return {"status": "X", "automatic_criteria": [], "approval_criteria": []}
    monkeypatch.setattr(G8Q, "evaluate_g8_quality", gia)
    out = tmp_path / "exports" / STUDY
    out.mkdir(parents=True)
    (out / NG.ten_nguon_goc(STUDY)).write_text('{"schema": "x"}', encoding="utf-8", newline="\n")
    G8Q.evaluate_study(STUDY, out, repo_root=tmp_path, write=False)
    assert goi["review_provenance"] == {"schema": "x"}


# ── Cổng G9: khai báo AI phải ghi lượt phản biện Claude API ───────────────────────────────────────────────────────
def test_kiem_khai_ai_phan_bien():
    assert NG.kiem_khai_ai_phan_bien({"ai_used": False})
    assert NG.kiem_khai_ai_phan_bien({"ai_used": True, "tools": ["Claude"], "purposes": ["hiệu đính"]})
    assert NG.kiem_khai_ai_phan_bien({"ai_used": True, "tools": ["GPT"], "purposes": ["phản biện trước nộp"]})
    assert NG.kiem_khai_ai_phan_bien({"ai_used": True, "tools": ["Claude API (Anthropic)"],
                                      "purposes": ["Phản biện trước nộp (G8)"]}) is None


def test_da_dung_phan_bien_api_nhin_ca_vong_cu(tmp_path):
    assert NG.da_dung_phan_bien_api(tmp_path, STUDY) is False
    v = tmp_path / NG.THU_MUC_VONG / "VONG_1_20261213T000000"
    v.mkdir(parents=True)
    (v / NG.ten_nguon_goc(STUDY)).write_text("{}", encoding="utf-8", newline="\n")
    assert NG.da_dung_phan_bien_api(tmp_path, STUDY) is True


def test_g9_human_04_doi_khai_bao_phan_bien_api(tmp_path, monkeypatch):
    import g9_quality_gate as G9Q
    import test_g9_quality_gate as T9

    study = "PYTEST-G9-PBAPI"
    out = tmp_path / "exports" / study
    T9._prepare_study(out, study)
    T9._patch_upstream(monkeypatch)
    (out / NG.ten_nguon_goc(study)).write_text("{}", encoding="utf-8", newline="\n")

    def h4():
        r = G9Q.evaluate_study(study, out, repo_root=tmp_path)
        return next(x for x in r["automatic_criteria"] if x["id"] == "G9-HUMAN-04")
    dong = h4()
    assert dong["status"] == "REVIEW" and "phản biện Claude API" in dong["evidence"]
    rd = json.loads((out / G9Q.READINESS_JSON).read_text(encoding="utf-8"))
    rd["ai_disclosure"].update({"ai_used": True, "tools": ["Claude API (Anthropic), claude-opus-5-5"],
                                "purposes": ["Phản biện độc lập trước nộp (G8)"]})
    T9._write_json(out / G9Q.READINESS_JSON, rd)
    assert h4()["status"] == "PASS"


# ─── 14/12/2026: thẩm tra chia lô (lượt API thật đầu tiên bị cắt cụt ở max_tokens=8000 với 57 phát hiện) ───────────
def _phat_hien(n):
    return [{"nguoi": "A" if i % 2 else "B", "muc": "nho", "van_de": f"vấn đề số {i}", "trich": f"đoạn {i}",
             "dong": None} for i in range(1, n + 1)]


def _id_can_tham_tra(kw):
    """id trong phần CẦN THẨM TRA của lời nhắn (bỏ phần «lô trước»)."""
    phan = str(kw["messages"][0]["content"]).split("LÔ TRƯỚC")[0]
    return [int(x) for x in re.findall(r'"id": (\d+)', phan)]


def test_tham_tra_chia_lo_moi_lo_dung_tran_va_gop_token(so):
    kh = Khach()
    giu, loai, kq, loi = PB.tham_tra(_phat_hien(40), BAN_THAO, PB.MODEL_THAM_TRA_MAC_DINH, kh)
    assert loi is None and len(giu) == 40 and not loai
    assert len(kh.goi) == 3 and all(g["max_tokens"] == PB.MAX_TOKENS_THAM_TRA for g in kh.goi)
    assert [_id_can_tham_tra(g) for g in kh.goi] == [list(range(1, 16)), list(range(16, 31)), list(range(31, 41))]
    assert "LÔ TRƯỚC" not in kh.goi[0]["messages"][0]["content"]
    assert all("LÔ TRƯỚC" in g["messages"][0]["content"] for g in kh.goi[1:])
    assert kq.token_vao == 3000 and kq.token_ra == 600 and kq.id_phan_hoi == "msg_tt,msg_tt,msg_tt"


def test_tham_tra_bo_phan_quyet_cho_id_ngoai_lo(so):
    def tt(kw):  # lô nào cũng «loại» MỌI id 1..40, kể cả id của lô khác
        lo = _id_can_tham_tra(kw)
        ket = "giu" if lo[0] == 1 else "loai"
        return json.dumps({"phan_quyet": [{"id": i, "ket_luan": ket, "ly_do": "x"} for i in range(1, 41)]})
    giu, loai, _kq, loi = PB.tham_tra(_phat_hien(40), BAN_THAO, PB.MODEL_THAM_TRA_MAC_DINH, Khach(tham_tra=tt))
    assert loi is None
    assert [p["id"] for p in giu] == list(range(1, 16)) and len(loai) == 25


def test_tham_tra_danh_dau_trung_xuyen_lo(so):
    def tt(kw):
        return json.dumps({"phan_quyet": [{"id": i, "ket_luan": "giu", "trung_voi": 3 if i == 20 else None,
                                           "ly_do": "x"} for i in _id_can_tham_tra(kw)]})
    giu, _l, _k, _e = PB.tham_tra(_phat_hien(20), BAN_THAO, PB.MODEL_THAM_TRA_MAC_DINH, Khach(tham_tra=tt))
    assert next(p for p in giu if p["id"] == 20)["trung_voi"] == 3


def test_tham_tra_lo_sau_hong_thi_giu_het_va_ghi_chi_phi_lo_da_goi(so):
    def tt(kw):
        lo = _id_can_tham_tra(kw)
        if lo[0] == 16:
            return "không phải JSON"
        return json.dumps({"phan_quyet": [{"id": i, "ket_luan": "loai", "ly_do": "x"} for i in lo]})
    giu, loai, kq, loi = PB.tham_tra(_phat_hien(40), BAN_THAO, PB.MODEL_THAM_TRA_MAC_DINH, Khach(tham_tra=tt))
    assert len(giu) == 40 and not loai and loi.startswith("lô 2/3:")
    assert kq is not None and kq.token_vao == 2000


# ── Thẩm tra lại (14/12/2026): lớp thẩm tra hỏng ⇒ chạy lại CHỈ thẩm tra, không gọi lại A/B ──────────────────────────
def _luot_tham_tra_hong(tmp_path):
    goc, out = _goc(tmp_path)
    assert _chay(goc, Khach(tham_tra="không phải JSON")) == 1
    return goc, out, _doc(out)[1]


def _goi_vai(kh):
    return ["TT" if "THẨM TRA" in str(k.get("system")) else k["model"] for k in kh.goi]


def test_tham_tra_lai_chi_goi_tham_tra_va_ghi_luot_moi_cung_vong(tmp_path, so):
    goc, out, ng_cu = _luot_tham_tra_hong(tmp_path)
    kh = Khach()
    assert _chay(goc, kh, "--tham-tra-lai", luc=LUC + dt.timedelta(minutes=30)) == 1
    assert _goi_vai(kh) == ["TT"]  # không gọi lại A/B
    bc, ng = _doc(out)
    assert ng["tham_tra_lai_tu"] == ng_cu["ma_luot"] and ng["ma_luot"] != ng_cu["ma_luot"]
    assert ng["vong"] == 1 and not ng["tham_tra"]["loi"] and ng["tham_tra"]["so_dua_vao"] == 4
    assert NG.kiem_nguon_goc(bc, BAN_THAO, ng) == []
    assert [x["id_phan_hoi"] for x in ng["phan_bien"]] == [x["id_phan_hoi"] for x in ng_cu["phan_bien"]]
    assert [x["usd"] for x in ng["phan_bien"]] == [x["usd"] for x in ng_cu["phan_bien"]]
    vong = sorted((out / NG.THU_MUC_VONG).glob("VONG_1_*"))
    assert len(vong) == 2 and (vong[-1] / "tra_loi_tho_A.txt").is_file()
    assert (vong[-1] / "tra_loi_tho_tham_tra.txt").is_file()


def test_tham_tra_lai_chay_kho_khong_goi_khong_ghi(tmp_path, so, capsys):
    goc, out, _ng = _luot_tham_tra_hong(tmp_path)
    truoc = (out / f"G8_PEER_REVIEW_REPORT_{STUDY}.md").read_bytes()
    kh = Khach()
    assert PB.main(["--study", STUDY, "--tham-tra-lai"], client=kh, goc=goc, luc=LUC) == 0
    assert kh.goi == [] and "CHẠY KHÔ" in capsys.readouterr().out
    assert (out / f"G8_PEER_REVIEW_REPORT_{STUDY}.md").read_bytes() == truoc


def test_tham_tra_lai_tu_choi_khi_tham_tra_da_dat(tmp_path, so):
    goc, out = _goc(tmp_path)
    _chay(goc, Khach())
    kh = Khach()
    assert _chay(goc, kh, "--tham-tra-lai", luc=LUC + dt.timedelta(minutes=5)) == 3 and kh.goi == []


def test_tham_tra_lai_tu_choi_khi_ban_thao_doi(tmp_path, so):
    goc, out, _ng = _luot_tham_tra_hong(tmp_path)
    (out / f"G7_A8_MANUSCRIPT_{STUDY}.md").write_text(BAN_THAO + "\nThêm một câu.\n", encoding="utf-8", newline="\n")
    kh = Khach()
    assert _chay(goc, kh, "--tham-tra-lai", luc=LUC + dt.timedelta(minutes=5)) == 3 and kh.goi == []


def test_tham_tra_lai_tu_choi_khi_so_phat_hien_lech(tmp_path, so):
    goc, out, _ng = _luot_tham_tra_hong(tmp_path)
    p = next((out / NG.THU_MUC_VONG).glob("VONG_1_*")) / "tra_loi_tho_A.txt"
    p.write_text(_tra_loi(nho=()), encoding="utf-8", newline="\n")  # bớt một phát hiện ⇒ tập khác lượt cũ
    kh = Khach()
    assert _chay(goc, kh, "--tham-tra-lai", luc=LUC + dt.timedelta(minutes=5)) == 3 and kh.goi == []


def test_tham_tra_lai_khong_goi_duoc_lo_nao_thi_giu_nguyen(tmp_path, so, monkeypatch):
    goc, out, _ng = _luot_tham_tra_hong(tmp_path)
    truoc = (out / f"G8_PEER_REVIEW_REPORT_{STUDY}.md").read_bytes()

    def _thieu(*_a, **_k):
        raise API.ThieuKhoa("không có khoá")

    monkeypatch.setattr(API, "goi", _thieu)
    assert _chay(goc, Khach(), "--tham-tra-lai", luc=LUC + dt.timedelta(minutes=5)) == 2
    assert (out / f"G8_PEER_REVIEW_REPORT_{STUDY}.md").read_bytes() == truoc


def test_tham_tra_lai_vong_2_giu_doi_chieu_vong_truoc(tmp_path, so):
    goc, out = _goc(tmp_path)
    _chay(goc, Khach())
    a2 = _tra_loi(vong_truoc=[{"id": 1, "da_xu_ly": True, "ghi_chu": "đã thêm KTC"}])
    _chay(goc, Khach(a=a2, tham_tra="không phải JSON"), luc=LUC + dt.timedelta(hours=1))
    assert _chay(goc, Khach(a=a2), "--tham-tra-lai", luc=LUC + dt.timedelta(hours=2)) == 1
    bc, ng = _doc(out)
    assert ng["vong"] == 2 and "Phụ lục A" in bc and "đã xử lý" in bc
    assert NG.kiem_nguon_goc(bc, BAN_THAO, ng) == []
