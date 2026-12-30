"""Ba chỗ hở ở G1 và G3 (bác sĩ 29/12/2026: «Sửa ba chỗ hở trước»).

1. G3-HUMAN-04: loại kết cục phải hợp thước đo của cỡ mẫu. 2. G3-AUTO-05: nguồn tham số phải có thật và chưa rút.
3. G1-HUMAN-02/03: mục tiêu khớp kết cục, tiêu chí nhận không chọi tiêu chí loại, thời gian đủ theo dõi.
Lệch thì chuyển chờ người rà, không chặn cứng; hồ sơ hợp lệ không bị giữ oan."""

from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
for _p in (GOC / "tools", GOC / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import _chuoi_da_chot as CH  # noqa: E402
import _ngu_lieu_hop_ly_g1 as NL  # noqa: E402
import cong_song as CS  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import g3_quality_gate as G3Q  # noqa: E402
import gia_lap_dinh_ky as D  # noqa: E402
import gia_lap_tron_vong as T  # noqa: E402
import kiem_rut_bai_trich_dan as KRB  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402

MA = "ZZTEST-HOPLY"


def _meta(loai):
    return {"gate_params": {"G1": {"primary_outcome": {"name": "Y", "type": loai}}}}


def _g3(out):
    CS.xoa_dem()
    bc = G3Q.evaluate_study(MA, out, write=False)
    return bc, {r["id"]: r for r in bc["automatic_criteria"] + bc["human_criteria"]}


def _g1(out):
    CS.xoa_dem()
    bc = G1Q.evaluate_study(MA, out, write=False)
    return bc, {r["id"]: r for r in bc["automatic_criteria"] + bc["human_criteria"]}


def _sua(out, cong, **khoa):
    p = out / "study_meta.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    g = m["gate_params"][cong]
    for k, v in khoa.items():
        if v is None:
            g.pop(k, None)
        else:
            g[k] = v
    if cong == "G1":
        design = json.loads((out / "G1_checkpoint.json").read_text(encoding="utf-8"))["design"]
        g["dau_van_tay_chot"] = G1Q.dau_van_tay_g1(m, design)
    p.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8", newline="\n")


@pytest.fixture
def de_tai(tmp_path):
    out = tmp_path / "exports" / MA
    CH.dung_g0_g3_da_chot(out, MA)
    yield out
    CS.xoa_dem()


# ── hồ sơ hợp lệ không bị giữ oan ──────────────────────────────────────────

def _kho():
    kb = dict(T._kich_ban_kho())
    for k, v in D.KICH_BAN.items():
        kb.setdefault(k, v)
    return kb


def _khoi(o, ten):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == ten and isinstance(v, dict):
                yield v
            yield from _khoi(v, ten)


def test_kho_ho_so_mau_hop_le_khong_ho_so_nao_bi_giu():
    kho = _kho()
    assert len(kho) >= 60
    for ten, x in kho.items():
        g1, g3 = {}, {}
        [g1.update(v) for v in _khoi(x, "G1")]
        [g3.update(v) for v in _khoi(x, "G3")]
        kc = g1.get("primary_outcome") or {}
        assert g1.get("objectives") and kc, ten
        assert G1Q.muc_tieu_lech_ket_cuc(x["thiet_ke"], g1["objectives"], kc, g1.get("secondary_outcomes")) == [], ten
        assert G1Q.tieu_chi_choi_nhau(g1.get("inclusion_criteria"), g1.get("exclusion_criteria")) == [], ten
        assert G1Q.theo_doi_dai_hon_thoi_gian_thu(x["thiet_ke"], str(g1), g1.get("study_period"),
                                                  kc.get("timepoint")) is None, ten
        assert G3Q.lech_ket_cuc_thuoc_do({"gate_params": {"G1": g1}}, g3.get("effect_type") or "")[0] is None, ten


def test_ngu_lieu_phan_bien_khong_cau_nao_bi_giu():
    assert [x for x in NL.MUC_TIEU + NL.MUC_TIEU_VONG_HAI if G1Q.muc_tieu_lech_ket_cuc(x[0], [x[1]], x[2])] == []
    assert [x for x in NL.TIEU_CHI if G1Q.tieu_chi_choi_nhau(*x)] == []
    assert [x for x in NL.THOI_GIAN if G1Q.theo_doi_dai_hon_thoi_gian_thu(*x)] == []


# ── G3: loại kết cục và thước đo ───────────────────────────────────────────

@pytest.mark.parametrize("loai,thuoc_do,cap", [
    ("liên tục", "RR", "lien_tuc/RR"), ("liên tục", "OR", "lien_tuc/OR"), ("liên tục", "HR", "lien_tuc/HR"),
    ("liên tục", "ARR%", "lien_tuc/ARR%"), ("liên tục", "NI_PROPORTION", "lien_tuc/NI_PROPORTION"),
    ("liên tục", "PREVALENCE", "lien_tuc/PREVALENCE"), ("Điểm số 0–100", "RR", "lien_tuc/RR"),
    ("trung bình thang đo", "OR", "lien_tuc/OR"), ("mean score", "RR", "lien_tuc/RR"),
    ("nhị phân", "MD", "nhi_phan/MD"), ("thời gian đến sự kiện", "MD", "thoi_gian_den_su_kien/MD"),
    ("liên tục", "MD", None), ("nhị phân", "RR", None), ("nhị phân", "HR", None), ("nhị phân", "PREVALENCE", None),
    ("nhị phân (điểm từ 80 trở lên)", "RR", None), ("đếm", "RR", None), ("thứ bậc", "OR", None),
    ("thời gian đến sự kiện", "RR", None), ("liên tục", "PLS_PATH", None), ("liên tục", "AUC", None),
    ("điểm số thứ bậc", "OR", None), ("liên tục", "", None), ("định lượng", "RR", "lien_tuc/RR"),
    ("định tính (có/không)", "MD", "nhi_phan/MD"), ("Thời điểm xảy ra biến cố", "HR", None),
    ("Quan điểm (đồng ý hay không)", "PREVALENCE", None), ("điểm MMAS-8 ≥ 6 là tuân thủ", "PREVALENCE", None),
    ("tỷ lệ đạt điểm hài lòng từ 80%", "PREVALENCE", None), ("responder rate on pain scale", "RR", None),
    ("liên tục, cắt ngưỡng 10 điểm", "OR", None), ("liên tục (số ngày nằm viện)", "HR", None),
    ("liên tục; phân tích log, tỷ số trung bình nhân", "RR", None), ("thời gian đến khi lành (ngày)", "MD", None),
    ("thời gian đến sự kiện, so sánh RMST", "MD", None), ("liên tục", {"a": 1}, None), ({"a": 1}, "RR", None),
])
def test_cap_ket_cuc_va_thuoc_do(loai, thuoc_do, cap):
    assert G3Q.lech_ket_cuc_thuoc_do(_meta(loai), thuoc_do)[0] == cap


def test_loai_ket_cuc_khong_doc_duoc_thi_noi_la_chua_so():
    cap, mo_ta = G3Q.lech_ket_cuc_thuoc_do(_meta("x"), "RR")
    assert cap is None and "CHƯA SO" in mo_ta


def _doi_thuoc_do(out, thuoc_do):
    p = out / "G3_checkpoint.json"
    cp = json.loads(p.read_text(encoding="utf-8"))
    cp["effect_type"] = thuoc_do
    p.write_text(json.dumps(cp, ensure_ascii=False), encoding="utf-8", newline="\n")
    _sua(out, "G3", effect_type=thuoc_do, dau_van_tay_chot=G3Q.dau_van_tay_g3(cp))


def test_g3_giu_ket_cuc_diem_so_tinh_bang_ty_so(de_tai):
    assert _g3(de_tai)[0]["status"] == "PASS_G3_CONFIRMED"
    _doi_thuoc_do(de_tai, "RR")
    bc, r = _g3(de_tai)
    assert bc["status"] != "PASS_G3_CONFIRMED" and r["G3-HUMAN-04"]["status"] == "REVIEW"
    assert "liên tục" in r["G3-HUMAN-04"]["evidence"] and "lien_tuc/RR" in r["G3-HUMAN-04"]["action"]


def test_n_theo_bo_tinh_bien_the_thi_khong_so_thuoc_do_ma_chuoi(de_tai, monkeypatch):
    """Giả lập trọn vòng 29/12/2026: ngẫu nhiên Mendel và Delphi (mã chuỗi cắt ngang, thước đo PREVALENCE chỉ để đối
    chiếu) bị giữ oan vì kết cục là số đo."""
    _doi_thuoc_do(de_tai, "RR")
    assert _g3(de_tai)[1]["G3-HUMAN-04"]["status"] == "REVIEW"
    monkeypatch.setattr(G3Q, "kiem_bien_the_co_mau", lambda *a: (None, "N theo bộ tính biến thể", True))
    r = _g3(de_tai)[1]["G3-HUMAN-04"]
    assert r["status"] == "PASS" and "không so với thước đo" in r["evidence"]


@pytest.mark.parametrize("gt,dat", [
    ({"cho": "lien_tuc/RR", "ly_do": "Điểm Y từ 50 trở lên là đạt, ngưỡng định trước theo đề cương"}, "PASS"),
    ({"cho": "lien_tuc/OR", "ly_do": "Điểm Y từ 50 trở lên là đạt, ngưỡng định trước theo đề cương"}, "REVIEW"),
    ({"cho": "lien_tuc/RR", "ly_do": "[CẦN BỔ SUNG lý do cho cặp này]"}, "REVIEW"),
    ({"cho": "lien_tuc/RR", "ly_do": "ok"}, "REVIEW"), ("Điểm Y từ 50 trở lên là đạt theo đề cương", "REVIEW"),
])
def test_giai_trinh_phai_dung_cap_va_co_noi_dung(de_tai, gt, dat):
    _doi_thuoc_do(de_tai, "RR")
    _sua(de_tai, "G3", giai_trinh_thuoc_do=gt)
    assert _g3(de_tai)[1]["G3-HUMAN-04"]["status"] == dat


# ── G3: nguồn có thật, chưa rút ────────────────────────────────────────────

def _bien_nhan(out, **tt):
    KRB.ghi(out, MA, {k.replace("_", ":", 1): {"status": v, "source": "", "reason": "", "nguon": "luận cứ G3"}
                      for k, v in tt.items()})


@pytest.mark.parametrize("tt,dat,chu", [
    ("ok", "PASS", "nguồn loại PMID"), ("correction", "PASS", "nguồn loại PMID"), ("retracted", "REVIEW", "ĐÃ RÚT"),
    ("expression_of_concern", "REVIEW", "ĐÃ RÚT hoặc có quan ngại"), ("unresolved", "REVIEW", "không có bản ghi"),
    ("unknown_fetch_error", "PASS", "CHƯA ĐO ĐƯỢC"),
])
def test_trang_thai_nguon(de_tai, tt, dat, chu):
    _bien_nhan(de_tai, pmid_30560792=tt)
    r = _g3(de_tai)[1]["G3-AUTO-05"]
    assert r["status"] == dat and chu in r["evidence"]


def test_chua_kiem_thi_cho_va_chi_ro_lenh(de_tai):
    (de_tai / KRB.TEP.format(study=MA)).unlink()
    r = _g3(de_tai)[1]["G3-AUTO-05"]
    assert r["status"] == "REVIEW" and "chưa kiểm" in r["evidence"]
    assert "kiem_rut_bai_trich_dan.py --study " + MA in r["action"]


def test_chua_do_duoc_ma_nguoi_chua_xac_nhan_thi_viec_ve_nguoi(de_tai):
    """Máy đã hết việc (đã tra, nguồn không trả lời) ⇒ không giữ ở tiêu chí của agent; G3-HUMAN-01 đòi người đọc bài."""
    _bien_nhan(de_tai, pmid_30560792="unknown_fetch_error")
    _sua(de_tai, "G3", effect_source_confirmed=False)
    bc, r = _g3(de_tai)
    assert r["G3-AUTO-05"]["status"] == "PASS" and "CHƯA ĐO ĐƯỢC" in r["G3-AUTO-05"]["evidence"]
    assert r["G3-HUMAN-01"]["status"] == "REVIEW" and bc["status"] != "PASS_G3_CONFIRMED"


@pytest.mark.parametrize("nguon", ["PMID: 1234", "PMID=999999999", "PMC9999999", "https://pubmed.ncbi.nlm.nih.gov/999999999/",
                                   ["PMID: 999999999"], {"pmid": "999999999"}])
def test_ma_khong_doc_duoc_thi_noi_la_chua_kiem(de_tai, nguon):
    _sua(de_tai, "G3", sd_source=nguon)
    r = _g3(de_tai)[1]["G3-AUTO-05"]
    assert r["status"] == "REVIEW" and "CHƯA KIỂM" in r["evidence"] and "một dòng chữ" in r["action"]


@pytest.mark.parametrize("tt,khai,dat", [
    ("unresolved", "unresolved", "PASS"), ("expression_of_concern", "expression_of_concern", "PASS"),
    ("unresolved", "expression_of_concern", "REVIEW"), ("retracted", "retracted", "REVIEW"),
])
def test_giai_trinh_nguon_dung_ma_dung_trang_thai_va_khong_cho_bai_da_rut(de_tai, tt, khai, dat):
    ma = "doi:10.5281/zenodo.1234"
    _sua(de_tai, "G3", sd_source=f"{ma} — SD 10", giai_trinh_nguon={ma: {
        "trang_thai": khai, "ly_do": "DOI do DataCite cấp, đã mở trang gốc của kho dữ liệu và đọc ngày 20/12/2026"}})
    KRB.ghi(de_tai, MA, {k: {"status": v, "source": "", "reason": "", "nguon": "luận cứ G3"}
                         for k, v in (("pmid:30560792", "ok"), (ma, tt))})
    r = _g3(de_tai)[1]["G3-AUTO-05"]
    assert r["status"] == dat and ("giải trình đã khai" in r["evidence"]) is (dat == "PASS")


def test_khoa_giai_trinh_in_san_va_nhan_nhieu_cach_go(de_tai):
    ma = "doi:10.5281/zenodo.1234"
    _sua(de_tai, "G3", sd_source=f"{ma} — SD 10")
    KRB.ghi(de_tai, MA, {k: {"status": v, "source": "", "reason": "", "nguon": "luận cứ G3"}
                         for k, v in (("pmid:30560792", "ok"), (ma, "unresolved"))})
    assert f'"{ma}": {{"trang_thai": "unresolved"' in _g3(de_tai)[1]["G3-AUTO-05"]["action"]
    ly_do = "Không có bản ghi ở Crossref vì DOI do DataCite cấp, đã mở trang gốc và đọc"
    for khoa in (ma, "10.5281/Zenodo.1234", "DOI: 10.5281/zenodo.1234"):
        _sua(de_tai, "G3", giai_trinh_nguon={khoa: {"trang_thai": "unresolved", "ly_do": ly_do}})
        assert _g3(de_tai)[1]["G3-AUTO-05"]["status"] == "PASS", khoa
    _sua(de_tai, "G3", giai_trinh_nguon={ma: {"trang_thai": "unresolved", "ly_do": "có thật"}})
    r = _g3(de_tai)[1]["G3-AUTO-05"]
    assert r["status"] == "REVIEW" and "CHƯA NHẬN" in r["evidence"]


def test_dong_co_nhieu_ma_thi_ma_nao_cung_duoc_kiem(tmp_path, monkeypatch):
    monkeypatch.setattr(KRB, "dinh_danh_luan_cu", lambda *a: [])
    dm = [{"id": 1, "x": {"pmid:11111111", "pmid:22222222"}}, {"id": 2, "x": {"doi:10.1/a", "doi:10.1/b"}},
          {"id": 3, "x": {"pmid:33333333"}}, {"id": 4, "x": {"pmid:33333333", "doi:10.1/c"}}]
    monkeypatch.setattr(KRB.DMT, "doc", lambda *a: {"trich_dan": dm})
    monkeypatch.setattr(KRB.DMT, "khoa_cua", lambda x: x["x"])
    ra = {(m["pmid"], m["doi"]) for m in KRB.thu_thap(tmp_path, MA)}
    # cặp PMID–DOI gõ tay ở mục 4 không được làm DOI biến mất: DOI đó có thể đã rút
    assert ra == {("11111111", None), ("22222222", None), (None, "10.1/a"), (None, "10.1/b"), ("33333333", None),
                  (None, "10.1/c")}


def test_ket_qua_giu_tu_luot_truoc_thi_noi_ra(de_tai):
    KRB.ghi(de_tai, MA, {"pmid:30560792": {"status": "ok", "nguon": "G3", "kiem_luc": "2026-12-20T00:00:00+00:00",
                                           "luot_sau": "unknown_fetch_error: HTTP 429"}})
    r = _g3(de_tai)[1]["G3-AUTO-05"]
    assert r["status"] == "PASS" and "dùng kết quả lượt trước" in r["evidence"]


def test_moi_o_nguon_deu_duoc_kiem(de_tai):
    _sua(de_tai, "G3", sd_source="PMID: 11111111 — SD 10")
    _bien_nhan(de_tai, pmid_30560792="ok", pmid_11111111="retracted")
    r = _g3(de_tai)[1]["G3-AUTO-05"]
    assert r["status"] == "REVIEW" and "sd_source" in r["evidence"]


def test_doi_cung_bai_voi_pmid_lay_ket_qua_theo_pmid(de_tai, monkeypatch):
    g3 = {"effect_source": "doi:10.1000/abc"}
    monkeypatch.setattr(KRB, "thu_thap", lambda *a: [{"nguon": "TLTK số 1", "pmid": "222", "doi": "10.1000/abc"}])
    _bien_nhan(de_tai, pmid_222="ok")
    assert not any(G3Q.kiem_nguon_co_that(MA, de_tai, g3).values())
    _bien_nhan(de_tai, pmid_222="retracted")
    assert G3Q.kiem_nguon_co_that(MA, de_tai, g3)["xau"]


def test_mcid_va_pilot_khong_can_bien_nhan(de_tai):
    (de_tai / KRB.TEP.format(study=MA)).unlink()
    _sua(de_tai, "G3", effect_source="MCID do chủ nhiệm ấn định: 5 điểm", sd_source="Pilot nội bộ 2025, SD 10")
    assert _g3(de_tai)[1]["G3-AUTO-05"]["status"] == "PASS"


# ── G1: mục tiêu và kết cục ────────────────────────────────────────────────

DIEM = {"name": "Điểm chất lượng sống", "measure": "EQ-5D", "type": "liên tục"}


@pytest.mark.parametrize("mt", [
    "Đánh giá hiệu quả của thuốc X trong việc giảm tử vong ở người suy tim", "Tác dụng của X trên tử vong 1 năm",
    "Đánh giá hiệu quả của X ở người suy tim nhằm giảm tử vong", "Hiệu quả X trên bệnh nhân suy tim lên tử vong",
    "Đánh giá tác động của chương trình lên tỷ lệ tái nhập viện", "Hiệu quả của X đối với tử vong tim mạch",
    "So sánh tử vong giữa hai nhóm", "Giảm nhồi máu cơ tim", "Giảm nguy cơ gãy xương", "Dự báo đột quỵ trong 5 năm",
    "Kéo dài thời gian sống thêm", "Xác định tỷ lệ tử vong trong 30 ngày", "Xác định các yếu tố nguy cơ tử vong",
    "Đánh giá X làm giảm MACE", "To assess whether X reduces all-cause mortality", "Mục tiêu 1: Giảm tử vong",
    "Mối liên quan giữa suy yếu và tử vong", "Xác định tỷ lệ tái nhập viện 30 ngày", "Khảo sát thời gian sống thêm",
    "To evaluate whether X prevents hip fracture", "To determine the effect of X on 30-day mortality",
    unicodedata.normalize("NFD", "Giảm tử vong ở người suy tim"),
])
def test_muc_tieu_nham_bien_co_ma_ket_cuc_la_diem(mt):
    assert G1Q.muc_tieu_lech_ket_cuc("rct", [mt], DIEM)


@pytest.mark.parametrize("mt", [
    "So sánh điểm chất lượng sống ở người bệnh có nguy cơ tử vong cao", "Đánh giá điểm chất lượng sống sau đột quỵ",
    "So sánh tuân thủ giữa hai phác đồ dự phòng đột quỵ", "So sánh thời gian từ lúc khởi phát đến nhập viện", "", 5,
    True, None, "Thí điểm tính khả thi của chương trình giảm tử vong", "Đánh giá hiệu quả có tính đến tử vong",
    "Thí điểm can thiệp X giảm tử vong", "So sánh điểm chất lượng sống ở người bệnh cần phòng ngừa nhập viện",
    "Đánh giá hiệu quả hạ huyết áp của X, qua đó giảm đột quỵ", "Cải thiện sống còn của vạt da",
    "To compare hospitalization costs between groups", "Mục tiêu tổng quát: Giảm tử vong do suy tim",
    ["Mục tiêu tổng quát: Góp phần giảm tử vong", "Mục tiêu cụ thể: So sánh NT-proBNP sau 3 tháng"],
])
def test_muc_tieu_chi_nhac_bien_co(mt):
    assert not G1Q.muc_tieu_lech_ket_cuc("rct", mt if not isinstance(mt, str) else [mt], DIEM)


def test_muc_tieu_nam_duoi_tieu_de_van_duoc_doc():
    assert G1Q.muc_tieu_lech_ket_cuc("rct", ["Mục tiêu chính:", "1. Giảm tử vong"], DIEM)
    assert G1Q.muc_tieu_lech_ket_cuc("rct", ["Giảm tái nhập viện"], {**DIEM, "timepoint": "3 tháng sau nhập viện"})


def test_ket_cuc_da_khai_thi_khong_lech():
    mt = ["Đánh giá hiệu quả lên tử vong"]
    for kc in ({"name": "Tử vong mọi nguyên nhân"}, {"name": "MACE 12 tháng"}, {"name": "OS 5 năm"},
               {"name": unicodedata.normalize("NFD", "Tử vong 30 ngày")}):
        assert not G1Q.muc_tieu_lech_ket_cuc("rct", mt, kc)
    assert not G1Q.muc_tieu_lech_ket_cuc("rct", mt, DIEM, ["Tử vong trong 12 tháng"])
    assert not G1Q.muc_tieu_lech_ket_cuc("cross_sectional", mt, DIEM)
    assert not G1Q.muc_tieu_lech_ket_cuc("rct", ["So sánh điểm", "Mô tả tỷ lệ tử vong"], DIEM)
    assert G1Q.muc_tieu_lech_ket_cuc("rct", ["Giảm gãy xương"], {"name": "MACE"}) == ["gãy xương"]


def test_g1_giu_muc_tieu_tu_vong_khi_ket_cuc_la_diem(de_tai):
    assert _g1(de_tai)[0]["status"] == "PASS_G1_CONFIRMED"
    _sua(de_tai, "G1", objectives=["Đánh giá hiệu quả X làm giảm tử vong trong 12 tuần"])
    bc, r = _g1(de_tai)
    assert bc["status"] == "DRAFT_READY_NEEDS_HUMAN_REVIEW" and r["G1-HUMAN-02"]["status"] == "REVIEW"
    assert "tử vong" in r["G1-HUMAN-02"]["evidence"]
    ma = "muc_tieu:tử vong hoặc sống còn"
    assert ma in r["G1-HUMAN-02"]["action"]
    du = "Điểm Y là chỉ dấu thay thế đã được thừa nhận, xem tài liệu số 4"
    for lech, ly_do, dat in ((ma, "ok", "REVIEW"), (ma, "chưa có tài liệu nào để giải trình ở đây", "REVIEW"),
                             (ma, "a" * 40, "REVIEW"), ("muc_tieu:đột quỵ", du, "REVIEW"), (ma, du, "PASS")):
        _sua(de_tai, "G1", giai_trinh_lech={lech: ly_do})
        assert _g1(de_tai)[1]["G1-HUMAN-02"]["status"] == dat, (lech, ly_do)
    _sua(de_tai, "G1", objectives=["Giảm đột quỵ trong 12 tuần"])  # đổi mục tiêu ⇒ lý do cũ hết hiệu lực
    assert _g1(de_tai)[1]["G1-HUMAN-02"]["status"] == "REVIEW"


# ── G1: tiêu chí nhận và loại ──────────────────────────────────────────────

@pytest.mark.parametrize("nhan,loai,choi", [
    (["Tuổi ≥ 60"], ["Trên 50 tuổi"], True), (["Từ 18 tuổi"], ["Từ 18 tuổi"], True),
    (["Đồng ý tham gia nghiên cứu"], ["đồng ý tham gia  nghiên cứu."], True),
    (["Tuổi ≥ 18; ≤ 75 tuổi"], ["Tuổi ≥ 18"], True), (["18-65 tuổi"], ["dưới 70 tuổi hoặc có thai"], True),
    (["Người bệnh từ 60 tuổi trở lên"], ["Tuổi ≥ 60 "], True), (["HbA1c ≥ 7%"], ["HbA1c > 6,5%"], True),
    (["Tuổi > 60"], ["Tuổi ≥ 60"], True), (["Tuổi ≥ 60"], ["Tuổi > 60"], False),
    (["Tuổi ≥ 18"], ["Tuổi > 80"], False), (["Tuổi ≥ 18"], ["Dưới 18 tuổi"], False),
    (["Tuổi ≥ 60"], ["Trên 50 tuổi kèm suy thận nặng"], False), (["Tuổi ≥ 60"], ["HbA1c > 6,5%"], False),
    (["Tuổi ≥ 60 hoặc có bệnh nền"], ["Trên 50 tuổi"], False), (["Theo dõi ≥ 3 tháng"], ["Theo dõi ≥ 2 năm"], False),
    ([], ["Trên 50 tuổi"], False), (None, None, False), (5, {"a": 1}, False),
    (["1. Tuổi ≥ 60"], ["1. Trên 50 tuổi"], True), (["Người cao tuổi (≥ 60 tuổi)"], "Trên 50 tuổi; có thai", True),
    (["Trẻ em dưới 16 tuổi"], ["Người dưới 18 tuổi"], True), (["Aged 60 years or older"], ["Age > 50 years"], True),
    ([unicodedata.normalize("NFD", "Tuổi ≥ 60")], ["Trên 50 tuổi"], True),
    (["Tuổi ≥ 60, hoặc từ 18 tuổi có bệnh nền"], ["Trên 50 tuổi"], False),
    (["eGFR thấp hơn 60"], ["eGFR thấp hơn 15"], False), (["eGFR thấp hơn 60"], ["eGFR thấp hơn 90"], True),
    (["Tuổi nhỏ hơn 75"], ["Tuổi nhỏ hơn 18"], False), (["Điểm Glasgow ít hơn 13"], ["Điểm Glasgow ít hơn 5"], False),
    (["Tuổi hơn 60"], ["Tuổi cao hơn 50"], True), (["D-dimer ≥ 500 ng/mL"], ["D-dimer > 5.000 ng/mL"], False),
    (["Cân nặng < 2.500 g"], ["Cân nặng < 800 g"], False),
])
def test_tieu_chi_nhan_loai(nhan, loai, choi):
    assert bool(G1Q.tieu_chi_choi_nhau(nhan, loai)) is choi


def test_g1_giu_tieu_chi_choi_nhau(de_tai):
    _sua(de_tai, "G1", inclusion_criteria=["Tuổi ≥ 60"], exclusion_criteria=["Trên 50 tuổi"])
    bc, r = _g1(de_tai)
    assert bc["status"] == "DRAFT_READY_NEEDS_HUMAN_REVIEW" and r["G1-HUMAN-03"]["status"] == "REVIEW"
    assert "phủ hết" in r["G1-HUMAN-03"]["evidence"]
    ma = r["G1-HUMAN-03"]["action"].split('khoá "')[1].split('"')[0]
    assert ma.startswith("tieu_chi:")
    _sua(de_tai, "G1", giai_trinh_lech={ma: "Máy đọc nhầm: tiêu chí loại chỉ áp dụng cho nhóm chứng trẻ tuổi"})
    assert _g1(de_tai)[1]["G1-HUMAN-03"]["status"] == "PASS"


# ── G1: thời gian đủ theo dõi, chỉ với tiến cứu ────────────────────────────

@pytest.mark.parametrize("tk,mo_ta,thu,do,lech", [
    ("rct", "", "01/2027–03/2027", "12 tháng", True), ("rct", "", "01/03/2027 đến 20/03/2027", "tuần 12", True),
    ("cohort", "Thuần tập tiến cứu", "2027-01 đến 2027-02", "tháng thứ 12", True),
    ("cohort", "Thuần tập hồi cứu", "2027-01 đến 2027-02", "12 tháng", False),
    ("cohort", "Thuần tập", "2027-01 đến 2027-02", "12 tháng", False),
    ("cross_sectional", "tiến cứu", "2027-01 đến 2027-02", "12 tháng", False),
    ("rct", "", "2027-03 đến 2027-05", "12 tuần", False), ("rct", "", "2027", "12 tháng", False),
    ("rct", "", "2027-01 đến 2027-02", "12 tháng trước khi vào", False),
    ("rct", "", "2027-03 đến 2027-12", "Tại tháng 01/2027", False), ("rct", "", "", "", False),
    ("rct", "", "6 tháng", "Tuổi thai 34 tuần", False), ("rct", "", "6 tháng", "tuần 40 thai kỳ", False),
    ("cohort", "tiến cứu", "12 tháng", "Khi trẻ 24 tháng", False), ("rct", "", "6 tháng", "ASCVD 10 năm", False),
    ("rct", "", "Giai đoạn 1: 3 tháng; giai đoạn 2: 9 tháng", "12 tháng", False),
    ("rct", "", "3 tháng", "12 tháng", True), ("rct", "", "Từ tháng 1 đến tháng 3 năm 2027", "12 tháng", True),
    ("rct", "", "01-03/2027", "12 months", True), ("cohort", "Prospective cohort", "01/2027–03/2027", "1 năm", True),
])
def test_theo_doi_dai_hon_thoi_gian(tk, mo_ta, thu, do, lech):
    assert bool(G1Q.theo_doi_dai_hon_thoi_gian_thu(tk, mo_ta, thu, do)) is lech


def test_g1_giu_khi_thu_19_ngay_cho_ket_cuc_12_tuan(de_tai):
    _sua(de_tai, "G1", study_period="01/03/2027 đến 20/03/2027")
    m = json.loads((de_tai / "study_meta.json").read_text(encoding="utf-8"))
    m.pop("study_period", None)
    (de_tai / "study_meta.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8", newline="\n")
    r = _g1(de_tai)[1]["G1-HUMAN-03"]
    assert r["status"] == "REVIEW" and "19 ngày" in r["evidence"]


# ── đề tài đã ký trước mốc: không hạ cấp, nhưng nêu điều lệch ──────────────

def test_mien_tru_da_ky_van_neu_dieu_lech(de_tai, monkeypatch):
    goi = []

    def _gia(out, study, **k):
        goi.append((study, k["cong"], k["moc_luat"]))
        return True, "G4 đã ký 2026-12-01"

    monkeypatch.setattr(MT, "da_ky_truoc_moc", _gia)
    _doi_thuoc_do(de_tai, "RR")
    _bien_nhan(de_tai, pmid_30560792="retracted")
    r3 = _g3(de_tai)[1]
    assert r3["G3-HUMAN-04"]["status"] == "PASS" and "VẪN LỆCH" in r3["G3-HUMAN-04"]["evidence"]
    assert r3["G3-AUTO-05"]["status"] == "PASS" and "VẪN LỆCH" in r3["G3-AUTO-05"]["evidence"]
    _sua(de_tai, "G1", objectives=["Giảm tử vong trong 12 tuần"], inclusion_criteria=["Tuổi ≥ 60"],
         exclusion_criteria=["Trên 50 tuổi"])
    r1 = _g1(de_tai)[1]
    for ma in ("G1-HUMAN-02", "G1-HUMAN-03"):
        assert r1[ma]["status"] == "PASS" and "VẪN LỆCH" in r1[ma]["evidence"]
    assert {(MA, ("G2", "G4", "G10"), "2026-12-30")} == {x for x in goi if x[2] != MT.MOC_LUAT}


def test_chot_lai_sau_moc_thi_khong_con_mien_tru(tmp_path, monkeypatch):
    monkeypatch.setattr(MT, "da_ky_truoc_moc", lambda *a, **k: (True, "G2 đã ký"))
    for ngay, mien in (("2026-12-20T08:00:00+07:00", True), ("2027-01-05T08:00:00+07:00", False), (None, True)):
        assert G3Q._mien_tru_da_ky(MA, tmp_path, {"reviewed_at": ngay})[0] is mien
        assert G1Q._mien_tru_da_ky({"a": tmp_path / "x.md"}, {"reviewed_at": ngay})[0] is mien


def test_moc_luat_rieng_quyet_mien_tru(tmp_path, monkeypatch):
    import gate_contract as GC

    (tmp_path / "approval_ledger.json").write_text("[]", encoding="utf-8", newline="\n")
    monkeypatch.setattr(GC, "_latest_authoritative_record",
                        lambda so, g, s, r: {"decision": "APPROVED", "timestamp_utc": "2026-12-20T00:00:00Z"}
                        if g == "G2" else None)
    assert MT.da_ky_truoc_moc(tmp_path, MA)[0] is False
    assert MT.da_ky_truoc_moc(tmp_path, MA, cong=("G2",), moc_luat="2026-12-30")[0] is True
    assert MT.da_ky_truoc_moc(tmp_path, MA, cong=("G2",), moc_luat="2026-12-01")[0] is False


# ── chuỗi: máy tự kiểm nguồn trước khi giao việc G3 cho người ──────────────

def test_chuoi_kiem_nguon_truoc_khi_giao_viec_g3(de_tai, monkeypatch):
    import chay_xuyen_suot as X

    class Ctx:
        study, out, topic, da_dung_giay = MA, de_tai, "", True

        class so:
            cu = staticmethod(lambda *a, **k: None)
        dau_khai = staticmethod(lambda *a: {})
        bi_chan = staticmethod(lambda g: None)
        meta = staticmethod(lambda: json.loads((de_tai / "study_meta.json").read_text(encoding="utf-8")))
        tep = staticmethod(lambda t: de_tai / t.format(study=MA))

    monkeypatch.setattr(X, "_da_khoa", lambda c, g: g != "G3")
    monkeypatch.setattr(X, "_chua_chay", lambda c, g: False)
    monkeypatch.setattr(X, "viec_cua_cong", lambda ctx, c, g: X.Buoc(f"{g}.viec", g, X.AGENT, "việc"))
    assert X.buoc_giay(Ctx(), {}).ma == "G3.viec"
    (de_tai / KRB.TEP.format(study=MA)).unlink()
    b = X.buoc_giay(Ctx(), {})
    assert b.ma == "G3.rut_bai_theo_ma" and b.loai == X.MAY and b.lenh[0] == "kiem_rut_bai_trich_dan.py"
    monkeypatch.setattr(KRB, "thu_thap", lambda *a: [])  # bộ thu thập không đọc ra mã ⇒ không giao việc vô ích cho máy
    assert X.buoc_giay(Ctx(), {}).ma == "G3.viec"
