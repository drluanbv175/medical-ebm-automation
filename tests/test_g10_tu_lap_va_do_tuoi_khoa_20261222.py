"""Chỗ đứt của khâu G10 lộ ra khi diễn tập trọn chuỗi trên bản sao đề tài (22/12/2026).

Bốn lỗi có thật, cùng làm gói phát hành kẹt sau khi mọi chữ ký đã có:
  1. Hai luật cãi nhau: cổng đã khoá không được sinh lại tại chỗ, còn độ tươi đòi sinh lại khi thượng nguồn mới hơn ⇒
     G3 đang khoá «cũ» vĩnh viễn, G10-AUTO-03 chặn, không đường gỡ. Nay: cổng khoá tính theo lần ĐO LẠI chuẩn khoá.
  2. `run_pipeline.py` dừng ở cổng đang khoá với lý do trống, và coi «giữ tài liệu người đã biên tập» là bị chặn.
  3. StudySpec/G10 hỏi lại sai lệch, hạn chế, tiến độ, khung lý thuyết, tóm tắt — đã chốt ở G1/G3.
  4. Chuỗi mời ký khi giấy tờ đã cũ so với cổng phía trước.
Mọi ca chạy trong thư mục tạm, ngoại tuyến."""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)]

import chay_xuyen_suot as CXS  # noqa: E402
import gate_contract as GC  # noqa: E402
import pipeline_freshness as PF  # noqa: E402
import qms_chung as Q  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import run_pipeline as RP  # noqa: E402
import so_khoa as K  # noqa: E402
import test_chay_xuyen_suot_20261222 as TX  # noqa: E402
import test_quyet_dinh_da_chot_20261116 as TQ  # noqa: E402
import test_run_pipeline_trung_thuc_20261114 as TP  # noqa: E402

ST = "ZZ-DO-TUOI-KHOA"
TN = {"vai": "he_thong", "ma": "so_khoa"}
GIO = 3600.0


def _ghi(p: Path, s) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s if isinstance(s, str) else json.dumps(s, ensure_ascii=False), encoding="utf-8", newline="\n")
    return p


def _chuan(ket="DAT"):
    return lambda *a, **k: {"ket": ket, "do": [] if ket == "DAT" else ["[ma_tran] ô đỏ"], "chua_do": [], "bam": "b"}


# ═══════════════════ 1. Độ tươi của cổng đang khoá ═══════════════════
def _moc(out: Path, gate: str, luc: float) -> None:
    os.utime(_ghi(out / f"{gate}_checkpoint.json", {"gate": gate}), (luc, luc))


@pytest.fixture()
def khoa(tmp_path):
    """G0, G1, G3 đã khoá lúc này; G3 sinh 3 giờ trước, G1 sinh SAU khi G3 khoá (phiên bản mới)."""
    out = tmp_path / "exports" / ST
    _ghi(out / "study_meta.json", {"gate_params": {"G0": {"pico": "P"}, "G1": {"tk": "cắt ngang"}, "G3": {"n": 9}}})
    for g in ("G0", "G1", "G3"):
        _ghi(out / f"{g}_A.md", f"nội dung {g}\n")
    nay = time.time()
    for g, lui in (("G0", 5), ("G1", 4), ("G2", 3), ("G3", 3)):
        _moc(out, g, nay - lui * GIO)
    q = Q.thu_muc_qms(ST, tmp_path)
    K.chup(q, out, ST, TN, ghi=True, trang_thai=lambda *_: {g: g in ("G0", "G1", "G3") for g in Q.CONG},
           chuan=_chuan())
    return q, out


def _cu(out):
    return [i["gate"] for i in PF.find_stale_gates(out) if i["kind"] == "stale"]


def _sau(out, gate, giay=30.0):
    """Đặt checkpoint `gate` sinh sau mọi mốc đo hiện có."""
    _moc(out, gate, time.time() + giay)


def _dat_luc(q, gate, doi_giay):
    """Dời mốc đo của căn cứ (qua đường ghi sổ có vết kiểm toán, như công cụ thật)."""
    so = K.doc_so(q)
    luc = datetime.fromtimestamp(time.time() + doi_giay, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    K._phien_ban_hien_hanh(so["cong"][gate])["can_cu"]["luc"] = luc
    K._luu_so(q, so, "GHI_CHU", gate, TN, "kiểm thử: dời mốc đo", {})


def test_cong_khoa_do_truoc_khi_thuong_nguon_doi_thi_van_cu(khoa):
    q, out = khoa
    assert _cu(out) == []
    _sau(out, "G1", 600)
    assert _cu(out) == ["G2", "G3"], "chuẩn khoá đo TRƯỚC khi G1 đổi không chứng minh được gì"


def test_do_lai_chuan_khoa_dat_go_canh_bao_cu_cua_dung_cong_khoa(khoa):
    q, out = khoa
    _sau(out, "G1", -60)
    _dat_luc(q, "G3", -3000)
    assert _cu(out) == ["G2", "G3"]
    kq = K.ghi_can_cu(q, out, ST, TN, cong=["G3"], ghi=True, chuan=_chuan())
    assert [(g, n) for g, n, _ in kq["viec"]] == [("G3", 1)] and "thượng nguồn sinh lại (G1)" in kq["viec"][0][2]
    assert _cu(out) == ["G2"], "cổng không khoá vẫn phải sinh lại"
    cuu: list = []
    PF.find_stale_gates(out, ghi_cuu=cuu)
    assert [(c["gate"], c["upstream"], c["nhan_chung"]) for c in cuu] == [("G3", "G1", "so_khoa")]
    assert K.ghi_can_cu(q, out, ST, TN, cong=["G3"], ghi=True, chuan=_chuan())["viec"] == [], "đã đo rồi thì thôi"


def test_do_lai_khong_dat_thi_khong_ghi_va_van_cu(khoa):
    q, out = khoa
    _sau(out, "G1", -60)
    _dat_luc(q, "G3", -3000)
    kq = K.ghi_can_cu(q, out, ST, TN, cong=["G3"], ghi=True, chuan=_chuan("CHUA_DAT"))
    assert kq["viec"] == [] and "KHÔNG ghi mốc" in kq["bo_qua"][0]
    assert "G3" in _cu(out)


@pytest.mark.parametrize("pha", ["chuan_khong_dat", "so_sua_tay", "noi_dung_doi", "khong_can_cu", "luc_hong",
                                 "can_cu_doi", "dang_mo"])
def test_so_khoa_khong_dang_tin_thi_khong_go_duoc_canh_bao(khoa, pha):
    q, out = khoa
    _sau(out, "G1", -60)
    _dat_luc(q, "G3", 0)
    assert _cu(out) == ["G2"]
    so = K.doc_so(q)
    rec = K._phien_ban_hien_hanh(so["cong"]["G3"])
    if pha == "noi_dung_doi":
        _ghi(out / "G3_A.md", "sửa thẳng\n")
    elif pha == "can_cu_doi":
        _ghi(out / f"DANH_MUC_TRICH_DAN_{ST}.json", {"trich_dan": ["PMID:1"]})
    elif pha == "so_sua_tay":
        rec["can_cu"]["bo_sung"] = True
        _ghi(K.tep_so(q), so)
    else:
        if pha == "chuan_khong_dat":
            rec["can_cu"]["chuan"]["ket"] = "CHUA_DO"
        elif pha == "khong_can_cu":
            rec.pop("can_cu")
        elif pha == "luc_hong":
            rec["can_cu"]["luc"] = "hôm nay"
        else:
            so["cong"]["G3"]["mo_boi_capa"] = "CAPA-20261222-01"
        K._luu_so(q, so, "GHI_CHU", "G3", TN, "kiểm thử", {})
    assert "G3" in _cu(out)


def test_khong_co_so_khoa_thi_nhu_cu(tmp_path):
    out = tmp_path / ST
    nay = time.time()
    _moc(out, "G0", nay)
    _moc(out, "G1", nay - GIO)
    assert _cu(out) == ["G1"]


# ═══════════════════ 2. run_pipeline: giữ cổng khoá và bản biên tập ═══════════════════
@pytest.fixture()
def khoa_g3(monkeypatch):
    monkeypatch.setattr(K, "chan_ghi_cong_khoa", lambda out, g: "G3 đang KHOÁ (v3)" if g == "G3" else None)


def _nen(tmp_path, *cong):
    out = TP._thu_muc(tmp_path)
    TP._cp(out, "G0", topic="chủ đề", base_query="q")
    for g in cong:
        TP._cp(out, g)
    return out


@pytest.mark.parametrize("start", [None, "G3"])
def test_cong_khoa_duoc_giu_va_chuoi_di_tiep_toi_g4(tmp_path, monkeypatch, khoa_g3, capsys, start):
    out = _nen(tmp_path, "G1", "G2", "G3")
    gia, bc = TP._chay(tmp_path, monkeypatch, out, {"G4": TP._ghi_cp("G4")}, stale=("G3",), start=start,
                       song={"G0": "PASS", "G1": "PASS", "G3": "PASS"})
    kq = TP._theo_cong(bc)
    assert "G3" not in gia.lenh and gia.lenh[0] == "G4", "không gọi bộ sinh của cổng khoá, và không dừng ở nó"
    assert kq["G3"]["status"] == RP.TRANG_THAI_GIU_KHOA
    assert "ghi-can-cu" in bc["giu_cong_khoa"]["G3"] and "--cong G3" in bc["giu_cong_khoa"]["G3"]
    RP.print_summary(bc)
    ra = capsys.readouterr().out
    assert "🔒 G3: GIỮ — cổng đang KHOÁ" in ra and "đo lại chuẩn khoá" in ra


def test_cong_khoa_ma_cham_song_bi_chan_thi_khong_dung_tiep(tmp_path, monkeypatch, khoa_g3):
    out = _nen(tmp_path, "G1", "G2", "G3")
    gia, bc = TP._chay(tmp_path, monkeypatch, out, {"G4": TP._ghi_cp("G4")}, stale=("G3",),
                       song={"G0": "PASS", "G1": "PASS", "G3": "BLOCKED"})
    assert gia.lenh == [] and TP._theo_cong(bc)["G4"]["status"] == "dung_nen_bi_chan"


def _giu_bien_tap(**sinh_lai):
    def hd(out):
        TP._cp(out, "G2", sinh_lai={"giu_ban_bien_tap": True, "dau_vao_doi": [], **sinh_lai})
        os.utime(out / "G2_checkpoint.json", ns=(time.time_ns(), time.time_ns() + 7))
        return GC.EXIT_BLOCKED
    return hd


def test_giu_ban_nguoi_da_bien_tap_khong_phai_bi_chan(tmp_path, monkeypatch):
    out = _nen(tmp_path, "G1", "G2")
    gia, bc = TP._chay(tmp_path, monkeypatch, out, {"G2": _giu_bien_tap(), "G3": TP._ghi_cp("G3")}, stale=("G2",),
                       song={"G0": "PASS", "G1": "PASS", "G2": "READY", "G3": "PASS"})
    assert gia.lenh[:2] == ["G2", "G3"] and TP._theo_cong(bc)["G2"]["status"] == "du_thao"


@pytest.mark.parametrize("hong", ["dau_vao_doi", "khong_ghi_lai", "khong_khai", "guardrail"])
def test_ma_2_khong_du_bang_chung_giu_ban_bien_tap_thi_dung(tmp_path, monkeypatch, hong):
    out = _nen(tmp_path, "G1", "G2")
    if hong == "khong_ghi_lai":  # checkpoint có sẵn dấu giữ bản biên tập, lượt này không làm mới
        TP._cp(out, "G2", sinh_lai={"giu_ban_bien_tap": True, "dau_vao_doi": []})
        hd = GC.EXIT_BLOCKED
    elif hong == "guardrail":
        def hd(o):
            ma = _giu_bien_tap()(o)
            TP._cp(o, "G2", sinh_lai={"giu_ban_bien_tap": True, "dau_vao_doi": []}, guardrail={"passed": False})
            return ma
    else:
        hd = _giu_bien_tap(**({"dau_vao_doi": ["n"]} if hong == "dau_vao_doi" else {"giu_ban_bien_tap": False}))
    gia, bc = TP._chay(tmp_path, monkeypatch, out, {"G2": hd, "G3": TP._ghi_cp("G3")}, stale=("G2",),
                       song={"G0": "PASS", "G1": "PASS", "G2": "READY", "G3": "PASS"})
    assert gia.lenh == ["G2"] and TP._theo_cong(bc)["G2"]["status"] == "blocked_missing_input"


def test_bi_chan_luon_kem_ly_do_ke_ca_khi_bo_sinh_chi_noi_o_stderr(tmp_path, monkeypatch):
    out = _nen(tmp_path)
    for loi, cho in (("sổ khoá từ chối ghi", "sổ khoá từ chối ghi"), ("", "không kèm lý do")):
        monkeypatch.setattr(RP, "_run_gate_once", lambda cmd, o, loi=loi: {"exit_code": GC.EXIT_BLOCKED,
                                                                          "stdout_tail": "", "stderr_tail": loi})
        kq = RP.run_gate_with_healing("G1", TP.STUDY, out, "chủ đề", {}, 1, ["python", "run_g1_auto.py"])
        assert kq["status"] == "blocked_missing_input" and cho in kq["detail"]


# ═══════════════════ 3. Lấp StudySpec từ quyết định đã chốt ═══════════════════
SAI_LECH = [{"sai_lech": "Sai lệch chọn mẫu", "bien_phap": "Lấy toàn bộ khung mẫu.", "chieu": "", "trang_thai": "đóng"},
            {"sai_lech": "Thiếu dữ liệu xét nghiệm", "bien_phap": "Phân tích độ nhạy", "chieu": "đánh giá thấp",
             "trang_thai": "Hạn chế mở"}]


@pytest.fixture()
def ma_tran(monkeypatch):
    monkeypatch.setattr(QD, "ma_tran", lambda *_a, **_k: [dict(r) for r in TQ.MA_TRAN])


def _de_tai(tmp_path, g1=None, g3="descriptive_precision", **them):
    out = TQ._de_tai(tmp_path)
    m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    m["gate_params"]["G1"].update({"bias_controls": SAI_LECH, "study_schema_timeline": "Quý 1–4/2027",
                                   "population": "Người bệnh ≥60 tuổi", "background_problem": "PPI rất phổ biến. " * 12,
                                   **(g1 or {})})
    m.update(them)
    _ghi(out / "study_meta.json", m)
    _ghi(out / "G1_checkpoint.json", {"design": {"primary": "Thuần tập hồi cứu"}})
    _ghi(out / "G3_checkpoint.json", {"hypothesis_type": g3, "n_adjusted": 4396})
    return out


def _phu(out):
    return QD.lop_phu(json.loads((out / "study_meta.json").read_text(encoding="utf-8")), out, TQ.STUDY)


def test_lap_sai_lech_han_che_tien_do_khung_ly_thuyet_tom_tat(tmp_path, ma_tran):
    moi, ng = _phu(_de_tai(tmp_path))
    assert moi["bias_risks"] == "Sai lệch chọn mẫu; Thiếu dữ liệu xét nghiệm"
    assert moi["bias_controls"] == ("Sai lệch chọn mẫu: Lấy toàn bộ khung mẫu; Thiếu dữ liệu xét nghiệm: Phân tích độ "
                                    "nhạy")
    assert moi["limitations"] == "Thiếu dữ liệu xét nghiệm (đánh giá thấp)", "chỉ dòng còn là hạn chế mở"
    assert moi["timeline"] == "Quý 1–4/2027" and "khung lý thuyết" in moi["theoretical_framework_not_applicable"]
    for ve in ("Mục tiêu: So sánh nguy cơ gãy xương", "Thiết kế: Thuần tập hồi cứu, tại Phòng khám ngoại trú",
               "Quần thể: Người bệnh ≥60 tuổi", "Cỡ mẫu: 4396", "Kết cục chính: Gãy xương mọi vị trí",
               "Phân tích chính: Hồi quy Poisson"):
        assert ve in moi["summary"], ve
    assert moi["summary"].count("PPI rất phổ biến") < 12, "bối cảnh cắt ở câu, không chép cả đoạn"
    assert {"bias_risks", "bias_controls", "limitations", "timeline", "summary"} <= set(ng)


def test_loi_chu_nhiem_da_khai_khong_bi_de(tmp_path, ma_tran):
    out = _de_tai(tmp_path, bias={"risks": "PI khai", "mitigations": "PI khai", "limitations": "PI khai"},
                  resources={"timeline": "PI khai"}, theory={"framework": "Khung của PI"}, summary="Tóm tắt của PI")
    moi, ng = _phu(out)
    assert not {"bias_risks", "bias_controls", "limitations", "timeline", "theoretical_framework_not_applicable",
                "summary"} & set(ng)
    assert moi["summary"] == "Tóm tắt của PI"


def test_thieu_mot_bien_phap_thi_khong_bao_da_kiem_soat(tmp_path, ma_tran):
    thieu = {**SAI_LECH[1], "bien_phap": "[CẦN BỔ SUNG]"}
    _moi, ng = _phu(_de_tai(tmp_path, g1={"bias_controls": [SAI_LECH[0], thieu]}))
    assert "bias_risks" in ng and "bias_controls" not in ng


@pytest.mark.parametrize("loai,cong_cu", [("superiority", "Hồ sơ"), ("descriptive_precision", "Thang đo hài lòng")])
def test_khung_ly_thuyet_khong_tu_noi_khong_ap_dung(tmp_path, monkeypatch, loai, cong_cu):
    hang = [dict(r) for r in TQ.MA_TRAN]
    hang[0]["cong_cu"] = cong_cu
    monkeypatch.setattr(QD, "ma_tran", lambda *_a, **_k: hang)
    assert "theoretical_framework_not_applicable" not in _phu(_de_tai(tmp_path, g3=loai))[1]


@pytest.mark.parametrize("thieu", ["objectives", "population", "design"])
def test_khong_tom_tat_nua_voi(tmp_path, ma_tran, thieu):
    out = _de_tai(tmp_path, g1={} if thieu == "design" else {thieu: None})
    if thieu == "design":
        _ghi(out / "G1_checkpoint.json", {})
    assert "summary" not in _phu(out)[1]


# ═══════════════════ 4. Chuỗi: tài liệu phải tươi trước khi mời ký ═══════════════════
class Ctx(TX.Ctx):
    def __init__(self, tmp):
        super().__init__(tmp)
        self.cu, self.khoa_so, self.do_dat = {}, {"G0", "G1", "G3"}, True

    def cong_cu_ky(self):
        return dict(self.cu)

    def dang_khoa_so(self, gate):
        return gate in self.khoa_so

    def canh_bao_khoa(self, gate):
        return [f"{gate}: cảnh báo sổ khoá"]


@pytest.fixture()
def ctx(tmp_path):
    c = TX._cho_ky_g2(Ctx(tmp_path))

    def chay(lenh):
        c.da_goi.append(list(lenh))
        if lenh[0] == "run_pipeline.py":
            c.cu.pop("G2", None)
        elif lenh[0] == "so_khoa.py" and c.do_dat:
            c.cu.pop(lenh[lenh.index("--cong") + 1], None)
        elif lenh[0] == "dung_goi_ky.py":
            c.ghi(f"goi_ky/GOI_KY_{TX.MA}.md", "gói")
        return (0 if c.do_dat or lenh[0] != "so_khoa.py" else 1), "chuẩn khoá CHUA_DAT"
    c.chay = chay
    return c


def _chay(c):
    return CXS.chay_chuoi(c, bao=lambda _x: None)


def test_moi_ky_chi_sau_khi_sinh_lai_giay_va_do_lai_cong_khoa(ctx):
    ctx.cu = {"G2": "G2 cũ hơn G1", "G3": "G3 cũ hơn G1"}
    b, da = _chay(ctx)
    assert [x["ma"] for x in da] == ["GIAY.sinh", "G3.do_lai_khoa", "GIAY.goi_ky"] and b.ma == "G2.ky"
    assert ctx.da_goi[1] == ["so_khoa.py", "ghi-can-cu", "--study", TX.MA, "--cong", "G3", "--ghi", "--vai", "he_thong",
                             "--ma", "so_khoa"]


def test_cong_khoa_do_lai_khong_dat_thi_giao_agent_khong_moi_ky(ctx):
    ctx.cu, ctx.do_dat = {"G3": "G3 cũ hơn G1"}, False
    b, da = _chay(ctx)
    assert [x["ma"] for x in da] == ["G3.do_lai_khoa"], "đo lại đúng một lần, không lặp"
    assert (b.ma, b.loai) == ("G3.do_tuoi", CXS.AGENT) and "CAPA" in b.viec and CXS.AGENT_CONG["G3"] in b.viec
    assert b.chi_tiet == ["G3 cũ hơn G1", "chuẩn khoá CHUA_DAT", "G3: cảnh báo sổ khoá"]


def test_g10_do_lai_cong_khoa_truoc_khi_lap_goi_va_khong_dung_lai_giay_da_ky(ctx):
    ctx.bang = TX._chuoi("G9", G10=TX._hang("G10", "CHUA_CHAY"))
    ctx.cu = {"G3": "G3 cũ hơn G1", "G4": "G4 cũ hơn G3"}
    b = CXS.buoc_g10(ctx, ctx.bang)
    assert b.ma == "G3.do_lai_khoa"
    ctx.cu.pop("G3")
    assert CXS.buoc_tuoi(ctx, ctx.bang) is None, "G4 đã ký mà cũ: không tự dựng lại, không chặn ở bước này"


@pytest.mark.parametrize("lenh", ["mo", "chup", "luu-tru", None])
def test_chuoi_khong_duoc_mo_hay_khoa_so(lenh):
    with pytest.raises(PermissionError):
        CXS.kiem_lenh_duoc_phep(["so_khoa.py", *([lenh] if lenh else []), "--study", TX.MA, "--ghi"][:4])
    CXS.kiem_lenh_duoc_phep(["so_khoa.py", "ghi-can-cu", "--study", TX.MA])


def test_ngu_canh_that_doc_do_tuoi_va_so_khoa(khoa):
    q, out = khoa
    _sau(out, "G1", 600)
    c = CXS.NguCanh(ST, exports=out.parent, so=CXS.SoBienNhan(out.parent / "so.json"))
    assert set(c.cong_cu_ky()) == {"G2", "G3"} and c.dang_khoa_so("G3") and not c.dang_khoa_so("G2")
    _ghi(out / "G3_A.md", "sửa thẳng\n")
    assert len(c.canh_bao_khoa("G3")) == 1 and "KHOÁ BỊ PHÁ" in c.canh_bao_khoa("G3")[0]
    assert c.canh_bao_khoa("G1") == []
