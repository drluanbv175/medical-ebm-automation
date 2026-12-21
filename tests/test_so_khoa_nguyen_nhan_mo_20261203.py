"""Bước 4 bác sĩ duyệt 03/12/2026 — đo hiệu lực biện pháp khoá qua NGUYÊN NHÂN mỗi lần mở khoá.

Nguyên văn: «Đo xem biện pháp có tác dụng không: mỗi lần mở khoá phải ghi rõ nguyên nhân là quyết định mới của bác sĩ
hay lỗi hệ thống. Nếu một lỗi hệ thống cùng loại tái diễn thì Research Governor báo đỏ. Chỉ tiêu: không còn lần mở khoá
nào do lỗi hệ thống.»

Luật kiểm: `so_khoa.mo` bắt buộc nguyên nhân (quyết định bác sĩ ⇒ nguyên văn; lỗi hệ thống ⇒ cơ chế LH-xx + mô tả) ·
«cùng loại» = cùng CƠ CHẾ HỎNG, đếm theo CAPA trên MỌI đề tài thật · sau mốc: lỗi hệ thống hoặc thiếu nguyên nhân ⇒ 🔴 ·
trước mốc chưa phân loại ⇒ việc hệ (phân loại hồi cứu MỘT lần, chỉ cho lần trước mốc) · vết hỏng / giờ không đọc được
⇒ KHÔNG ĐO ĐƯỢC (không bao giờ là đạt). Fixture tự dựng trong thư mục tạm, ngoại tuyến; đồng hồ do test điều khiển.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import phan_tich_tac_dong as PTD  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

ST1 = "de-tai-mot"
ST2 = "de-tai-hai"
TN = {"vai": "agent", "ma": "dieu-phoi-g0"}
TRUOC = "2026-12-02T08:00:00Z"   # trước mốc biện pháp
SAU = "2026-12-04T08:00:00Z"     # sau mốc biện pháp
BS = {"loai": "quyet_dinh_bac_si", "loi_bac_si": "Duyệt cả hai (Recommended)"}


def _lh(ma: str = "LH-01", mo_ta: str = "khoá khi ô ⚪ chưa đo") -> dict:
    return {"loai": "loi_he_thong", "ma_loi": ma, "mo_ta": mo_ta}


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


@pytest.fixture(autouse=True)
def _ngoai_tuyen(monkeypatch):
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": [], "bam": "dat"})
    monkeypatch.setattr(PTD, "_thong_so_that", lambda s, o: [])
    monkeypatch.setattr(PTD, "_so_cai_that", lambda o: {})
    # Ghim bộ mốc biện pháp của KỊCH BẢN test (mốc chung 03/12 + LH-05): mốc thật được THÊM khi tăng cường một cơ chế
    # (vd LH-01 ngày 14/12 — CAPA-20261214-02); kịch bản ở đây dựng lỗi ở giờ cố định nên không được đổi theo sổ thật.
    # Mốc thật có chốt riêng: tests/test_so_khoa_tang_cuong_lh01_20261214.py.
    monkeypatch.setattr(K, "BIEN_PHAP_TU", {"LH-01": [K.MOC_BIEN_PHAP], "LH-02": [K.MOC_BIEN_PHAP],
                                            "LH-03": [K.MOC_BIEN_PHAP], "LH-05": ["2026-12-14T11:32:59Z"]})


@pytest.fixture()
def bien_phap_co_truoc_khoa(monkeypatch):
    """20/12/2026 — LH-01 là lỗi LỌT KHOÁ: giờ lỗi = lần khoá cuối của khâu (so_khoa.gio_loi), không phải giờ mở. Đề tài
    của kịch bản khoá lúc TRUOC (02/12), trước mốc chung 03/12 ⇒ «biện pháp đã hiệu lực lúc lỗi xảy ra» cần một mốc
    LH-01 có TRƯỚC lần khoá. Ghim mốc đó cho các test đếm tái diễn/biện pháp hỏng (khẳng định giữ nguyên)."""
    monkeypatch.setitem(K.BIEN_PHAP_TU, "LH-01", ["2026-12-01T00:00:00Z"])


@pytest.fixture()
def dong_ho(monkeypatch):
    """Đồng hồ điều khiển được: vết kiểm toán lấy giờ từ Q.bay_gio lúc ghi."""
    gio = [TRUOC]
    monkeypatch.setattr(Q, "bay_gio", lambda: gio[0])
    return gio


def _dung_de_tai(goc: Path, st: str, **meta) -> Path:
    out = goc / "exports" / st
    _ghi(out / "study_meta.json", json.dumps(dict({"gate_params": {"G0": {"pico": "P"}}}, **meta), ensure_ascii=False))
    _ghi(out / "G0_A1_PICO.md", "PICO đã chốt\n")
    _ghi(out / "G1_A2.md", "thiết kế\n")
    _ghi(out / "G3_A6.md", "cỡ mẫu\n")
    q = Q.thu_muc_qms(st, goc)
    K.chup(q, out, st, TN, ghi=True, trang_thai=lambda s, o: {g: g in ("G0", "G1", "G3") for g in Q.CONG})
    return q


@pytest.fixture()
def goc(tmp_path, dong_ho):
    _dung_de_tai(tmp_path, ST1)
    _dung_de_tai(tmp_path, ST2)
    return tmp_path


def _capa(q: Path, st: str, vd: str = "VD-07") -> str:
    """CAPA đề tài kèm tác động do máy tính (bước 3) ⇒ mở khoá được."""
    ma = C.mo(q, {"muc_do": "chinh", "loai_van_de": vd,
                  "nguon_phat_hien": {"loai": "nguoi", "tham_chieu": "kiểm thử bước 4"},
                  "pham_vi": {"loai": "de_tai", "study": st, "cong": ["G0"], "nguyen_tac": [], "rui_ro": []},
                  "van_de": {"mo_ta": "cần sửa G0 đã khoá", "can_cu": [{"loai": "tieu_chi", "gia_tri": "X"}]}},
             TN, study=st)["ma"]
    C.tac_dong(q, ma, TN)
    return ma


def _mo_luat_cu(q: Path, gate: str, ma: str, nguyen_nhan=None) -> int:
    """Một lần MỞ KHOÁ theo luật cũ (không ghi nguyên nhân) — hoặc sửa tay sai dạng — ghi qua công cụ sổ để vết kiểm
    toán vẫn liền chuỗi. Trả số thứ tự sự kiện."""
    so = K.doc_so(q)
    so["cong"][gate]["mo_boi_capa"] = ma
    ct = {"capa": ma}
    if nguyen_nhan is not None:
        ct["nguyen_nhan"] = nguyen_nhan
    K._luu_so(q, so, "MO_KHOA", gate, TN, f"mở {gate} (luật cũ)", ct)
    return V.doc(q)[-1]["stt"]


def _exports(goc: Path) -> Path:
    return goc / "exports"


# ───────────────────────────────────────────────────────────────────────────── so_khoa mo: bắt buộc nguyên nhân
def test_mo_khoa_bat_buoc_nguyen_nhan(goc):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    n = len(V.doc(q))
    with pytest.raises(ValueError, match="phải ghi NGUYÊN NHÂN mở khoá"):
        K.mo(q, "G0", ma, TN, "sửa PICO")
    with pytest.raises(ValueError, match="phải ghi NGUYÊN NHÂN mở khoá"):
        K.mo(q, "G0", ma, TN, "sửa PICO", nguyen_nhan={"loai": "khac", "mo_ta": "x"})
    assert K.doc_so(q)["cong"]["G0"]["mo_boi_capa"] is None and len(V.doc(q)) == n  # chặn ⇒ không ghi gì


@pytest.mark.parametrize("nn, khop", [
    ({"loai": "quyet_dinh_bac_si", "loi_bac_si": "  "}, "NGUYÊN VĂN lời bác sĩ"),
    ({"loai": "quyet_dinh_bac_si"}, "NGUYÊN VĂN lời bác sĩ"),
    ({"loai": "loi_he_thong", "mo_ta": "khoá sớm"}, "CƠ CHẾ HỎNG"),
    ({"loai": "loi_he_thong", "ma_loi": "LH-99", "mo_ta": "khoá sớm"}, "CƠ CHẾ HỎNG"),
    ({"loai": "loi_he_thong", "ma_loi": "LH-01", "mo_ta": ""}, "hệ đã hỏng ở đâu"),
    ({"loai": "quyet_dinh_bac_si", "loi_bac_si": "Họ tên bệnh nhân: Nguyễn Văn An"}, "định danh người bệnh"),
])
def test_nguyen_nhan_thieu_hoac_sai_bi_chan(goc, nn, khop):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    with pytest.raises(ValueError, match=khop):
        K.mo(q, "G0", ma, TN, "sửa PICO", nguyen_nhan=nn)
    assert K.doc_so(q)["cong"]["G0"]["mo_boi_capa"] is None


def test_nguyen_nhan_ghi_vao_ban_nhap_va_vet_loai_van_de_lay_tu_capa(goc, dong_ho):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1, vd="VD-09")
    dong_ho[0] = SAU
    kq = K.mo(q, "G0", ma, TN, "sửa trích dẫn", nguyen_nhan=dict(_lh(), loai_van_de="VD-01"))
    mong = {"loai": "loi_he_thong", "mo_ta": "khoá khi ô ⚪ chưa đo", "ma_loi": "LH-01", "loai_van_de": "VD-09",
            "capa": ma}
    assert kq["nguyen_nhan"] == mong  # VD tự khai bị bỏ — lấy từ CAPA
    assert K.doc_so(q)["cong"]["G0"]["ban_nhap"]["nguyen_nhan"] == mong
    sk = V.doc(q)[-1]
    assert sk["loai"] == "MO_KHOA" and sk["chi_tiet"]["nguyen_nhan"] == mong
    assert "lỗi hệ thống LH-01 (CAPA VD-09)" in sk["ly_do"]
    assert K.lan_mo_khoa(q)[-1]["nguon_phan_loai"] == "luc_mo"


# ───────────────────────────────────────────────────────────────────────────── phân loại hồi cứu
def test_phan_loai_hoi_cuu_chay_thu_roi_ghi_mot_lan(goc):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    stt = _mo_luat_cu(q, "G0", ma)  # đồng hồ đang TRƯỚC mốc
    kq = K.phan_loai_mo(q, stt, _lh("LH-02", "ghi đè nội dung đã khoá"), TN)
    assert kq["da_ghi"] is False and kq["nguyen_nhan"]["ma_loi"] == "LH-02"
    assert K.lan_mo_khoa(q)[-1]["nguyen_nhan"] is None  # chạy thử ⇒ không ghi
    K.phan_loai_mo(q, stt, _lh("LH-02", "ghi đè nội dung đã khoá"), TN, ghi=True)
    lan = K.lan_mo_khoa(q)[-1]
    assert lan["nguon_phan_loai"] == "hoi_cuu" and lan["nguyen_nhan"]["ma_loi"] == "LH-02"
    assert V.kiem_chuoi(q)[0]
    with pytest.raises(ValueError, match="đã có nguyên nhân"):
        K.phan_loai_mo(q, stt, BS, TN, ghi=True)


def test_phan_loai_hoi_cuu_tu_choi_lan_sau_moc_lan_da_co_va_lan_khong_ton_tai(goc, dong_ho):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    stt_bs = K.mo(q, "G0", ma, TN, "sửa", nguyen_nhan=BS) and V.doc(q)[-1]["stt"]
    with pytest.raises(ValueError, match=r"đã có nguyên nhân \(luc_mo\)"):
        K.phan_loai_mo(q, stt_bs, _lh(), TN)
    dong_ho[0] = SAU
    stt_sau = _mo_luat_cu(q, "G1", ma)
    with pytest.raises(ValueError, match="không trước mốc biện pháp"):
        K.phan_loai_mo(q, stt_sau, BS, TN, ghi=True)
    with pytest.raises(ValueError, match="không có sự kiện MO_KHOA số 999"):
        K.phan_loai_mo(q, 999, BS, TN)


# ───────────────────────────────────────────────────────────────────────────── hiệu lực biện pháp
def test_dat_khi_sau_moc_chi_co_quyet_dinh_bac_si(goc, dong_ho):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    dong_ho[0] = SAU
    K.mo(q, "G0", ma, TN, "bác sĩ đổi PICO", nguyen_nhan=BS)
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "DAT" and kq["do"] == [] and kq["loi"] == []
    assert kq["sau_moc"] == {"quyet_dinh_bac_si": 1, "loi_he_thong": 0, "chua_phan_loai": 0}


def test_loi_he_thong_sau_moc_la_khong_dat(goc, dong_ho):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    dong_ho[0] = SAU
    K.mo(q, "G0", ma, TN, "sửa", nguyen_nhan=_lh("LH-04", "cơ chế mới"))
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DAT" and len(kq["do"]) == 1
    assert "LỖI HỆ THỐNG LH-04" in kq["do"][0] and "TÁI DIỄN" not in kq["do"][0]
    assert kq["lap_lai_cung_loai"] == {}


def test_tai_dien_cung_co_che_tren_de_tai_khac_bao_do(goc, dong_ho, bien_phap_co_truoc_khoa):
    q1, q2 = Q.thu_muc_qms(ST1, goc), Q.thu_muc_qms(ST2, goc)
    ma1 = _capa(q1, ST1, vd="VD-09")
    K.mo(q1, "G0", ma1, TN, "sửa trích dẫn", nguyen_nhan=_lh())  # đường nền (trước mốc)
    ma2 = _capa(q2, ST2, vd="VD-03")  # loại vấn đề KHÁC nhưng cùng cơ chế hỏng
    dong_ho[0] = SAU
    K.mo(q2, "G0", ma2, TN, "sửa sổ rủi ro", nguyen_nhan=_lh())
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DAT"
    assert kq["lap_lai_cung_loai"] == {"LH-01": sorted([f"{ST1} {ma1}", f"{ST2} {ma2}"])}
    (do,) = kq["do"]
    assert "TÁI DIỄN cùng loại" in do and f"{ST1} {ma1}" in do and "CHƯA hiệu lực" in do
    # lọc theo đề tài: kết luận của đề tài 1 (chỉ có đường nền) vẫn đạt, nhưng tái diễn vẫn đếm trên mọi đề tài
    kq1 = K.hieu_luc(_exports(goc), ST1)
    assert kq1["ket"] == "DAT" and kq1["truoc_moc"]["loi_he_thong"] == 1
    assert len(kq1["theo_co_che"]["LH-01"]) == 2


def test_khac_co_che_khong_tinh_tai_dien(goc, dong_ho, bien_phap_co_truoc_khoa):
    q1, q2 = Q.thu_muc_qms(ST1, goc), Q.thu_muc_qms(ST2, goc)
    K.mo(q1, "G0", _capa(q1, ST1), TN, "sửa", nguyen_nhan=_lh("LH-02", "ghi đè"))
    dong_ho[0] = SAU
    K.mo(q2, "G0", _capa(q2, ST2), TN, "sửa", nguyen_nhan=_lh("LH-01"))
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DAT" and "TÁI DIỄN" not in kq["do"][0] and kq["lap_lai_cung_loai"] == {}


def test_mot_capa_mo_nhieu_khau_la_mot_lan_loi(goc, dong_ho, bien_phap_co_truoc_khoa):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    dong_ho[0] = SAU
    K.mo(q, "G0", ma, TN, "sửa", nguyen_nhan=_lh())
    K.mo(q, "G1", ma, TN, "sửa", nguyen_nhan=_lh())
    kq = K.hieu_luc(_exports(goc))
    assert kq["theo_co_che"] == {"LH-01": [f"{ST1} {ma}"]} and kq["lap_lai_cung_loai"] == {}
    assert len(kq["do"]) == 2 and not any("TÁI DIỄN" in x for x in kq["do"])


def test_sau_moc_khong_ghi_nguyen_nhan_la_do(goc, dong_ho):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    dong_ho[0] = SAU
    _mo_luat_cu(q, "G0", ma)
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DAT" and "KHÔNG ghi nguyên nhân sau mốc" in kq["do"][0]
    assert kq["sau_moc"]["chua_phan_loai"] == 1


@pytest.mark.parametrize("sai", [{"loai": "khac"}, {"loai": "khac", "loi_bac_si": "Duyệt", "mo_ta": "x"},
                                 {"loai": "loi_he_thong", "ma_loi": "LH-99", "mo_ta": "x"},
                                 {"loai": "quyet_dinh_bac_si", "loi_bac_si": ""}, "chuỗi"])
def test_nguyen_nhan_sua_tay_sai_dang_sau_moc_la_do(goc, dong_ho, sai):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    dong_ho[0] = SAU
    _mo_luat_cu(q, "G0", ma, nguyen_nhan=sai)
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DAT" and "KHÔNG ghi nguyên nhân hợp lệ" in kq["do"][0]


def test_truoc_moc_chua_phan_loai_la_viec_he_khong_phai_do(goc):
    q = Q.thu_muc_qms(ST1, goc)
    stt = _mo_luat_cu(q, "G0", _capa(q, ST1))
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "DAT" and kq["do"] == []
    assert len(kq["viec_he"]) == 1 and f"phan-loai-mo --study {ST1} --stt {stt}" in kq["viec_he"][0]
    assert kq["truoc_moc"]["chua_phan_loai"] == 1


def test_hoi_cuu_gia_khong_che_duoc_lan_mo_sau_moc(goc, dong_ho):
    """Ghi thẳng PHAN_LOAI_MO_KHOA (vết vẫn liền chuỗi) cho lần mở SAU mốc ⇒ vẫn đỏ: hồi cứu chỉ hiệu lực trước mốc."""
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    dong_ho[0] = SAU
    stt = _mo_luat_cu(q, "G0", ma)
    V.ghi_su_kien(q, "PHAN_LOAI_MO_KHOA", "G0", TN, "vá tay",
                  {"stt_mo": stt, "nguyen_nhan": dict(BS, loai_van_de="VD-07", capa=ma)})
    assert V.kiem_chuoi(q)[0]
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DAT" and "KHÔNG ghi nguyên nhân" in kq["do"][0]


def test_vet_hong_la_khong_do_duoc(goc):
    q = Q.thu_muc_qms(ST1, goc)
    _mo_luat_cu(q, "G0", _capa(q, ST1))
    p = q / V.TEN_TEP
    dong = p.read_text(encoding="utf-8").splitlines()
    sk = json.loads(dong[-1])
    sk["ly_do"] = "sửa tay"
    dong[-1] = json.dumps(sk, ensure_ascii=False)
    p.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DO" and any(x.startswith(f"{ST1}: vết kiểm toán hỏng") for x in kq["loi"])


def test_gio_khong_doc_duoc_la_khong_do_duoc(goc, dong_ho):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    dong_ho[0] = "2026-12-04T08:00:00"  # thiếu múi giờ — không đoán
    K.mo(q, "G0", ma, TN, "sửa", nguyen_nhan=BS)
    kq = K.hieu_luc(_exports(goc))
    assert kq["ket"] == "KHONG_DO" and "thời điểm mở khoá không đọc được" in kq["loi"][0]


def test_de_tai_synthetic_khong_tinh(tmp_path, dong_ho):
    q = _dung_de_tai(tmp_path, ST1, study_kind="synthetic_test")
    ma = _capa(q, ST1)
    dong_ho[0] = SAU
    K.mo(q, "G0", ma, TN, "sửa", nguyen_nhan=_lh())
    kq = K.hieu_luc(_exports(tmp_path))
    assert kq["ket"] == "DAT" and kq["lan"] == []


def test_de_tai_khong_co_vet_la_khong_do_duoc(goc):
    kq = K.hieu_luc(_exports(goc), "khong-ton-tai")
    assert kq["ket"] == "KHONG_DO" and "không có vết kiểm toán QMS" in kq["loi"][0]


# ───────────────────────────────────────────────────────────────────────────── CLI
def test_cli_mo_bat_buoc_nguyen_nhan_va_co_che(goc, monkeypatch, capsys):
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    monkeypatch.setattr(Q, "thu_muc_de_tai", lambda study: goc / "exports" / study)
    monkeypatch.setattr(Q, "thu_muc_qms", lambda study, *a: goc / "exports" / study / Q.THU_MUC_QMS)
    goc_lenh = ["mo", "--study", ST1, "--cong", "G0", "--capa", ma, "--ly-do", "sửa", "--vai", "agent", "--ma", "x",
                "--nhom-mo", "loi_noi_dung"]
    with pytest.raises(SystemExit) as e:
        K.main(goc_lenh)  # thiếu --nguyen-nhan ⇒ argparse từ chối
    assert e.value.code == 2
    with pytest.raises(SystemExit) as e:  # 16/12/2026: thiếu --nhom-mo ⇒ argparse từ chối (chốt chuẩn đổi bị vòng qua)
        K.main(goc_lenh[:-2] + ["--nguyen-nhan", "loi_he_thong", "--ma-loi", "LH-01", "--mo-ta-loi", "khoá sớm"])
    assert e.value.code == 2
    assert K.main(goc_lenh + ["--nguyen-nhan", "loi_he_thong", "--mo-ta-loi", "khoá sớm"]) == 2
    assert "CƠ CHẾ HỎNG" in capsys.readouterr().err
    assert K.main(goc_lenh + ["--nguyen-nhan", "loi_he_thong", "--ma-loi", "LH-01", "--mo-ta-loi", "khoá sớm"]) == 0
    assert K.doc_so(q)["cong"]["G0"]["ban_nhap"]["nguyen_nhan"]["ma_loi"] == "LH-01"


def test_cli_phan_loai_mo_chay_thu_roi_ghi(goc, monkeypatch, capsys):
    q = Q.thu_muc_qms(ST1, goc)
    stt = _mo_luat_cu(q, "G0", _capa(q, ST1))
    monkeypatch.setattr(Q, "thu_muc_de_tai", lambda study: goc / "exports" / study)
    monkeypatch.setattr(Q, "thu_muc_qms", lambda study, *a: goc / "exports" / study / Q.THU_MUC_QMS)
    lenh = ["phan-loai-mo", "--study", ST1, "--stt", str(stt), "--vai", "agent", "--ma", "x",
            "--nguyen-nhan", "quyet_dinh_bac_si", "--loi-bac-si", "Duyệt cả hai (Recommended)"]
    assert K.main(lenh) == 0 and "(chạy thử)" in capsys.readouterr().out
    assert K.lan_mo_khoa(q)[-1]["nguyen_nhan"] is None
    assert K.main(lenh + ["--ghi"]) == 0 and "đã ghi" in capsys.readouterr().out
    assert K.lan_mo_khoa(q)[-1]["nguon_phan_loai"] == "hoi_cuu"
    assert K.main(lenh + ["--ghi"]) == 2  # lần hai bị từ chối


def test_cli_hieu_luc_ma_thoat_theo_ket_luan(goc, dong_ho, monkeypatch, capsys, bien_phap_co_truoc_khoa):
    monkeypatch.setattr(Q, "BASE", goc)
    q = Q.thu_muc_qms(ST1, goc)
    ma = _capa(q, ST1)
    assert K.main(["hieu-luc"]) == 0 and "🟢 ĐẠT" in capsys.readouterr().out
    dong_ho[0] = SAU
    K.mo(q, "G0", ma, TN, "sửa", nguyen_nhan=_lh())
    assert K.main(["hieu-luc", "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["ket"] == "KHONG_DAT"
    assert K.main(["hieu-luc", "--study", "khong-ton-tai"]) == 2
    assert "⚪ KHÔNG ĐO ĐƯỢC" in capsys.readouterr().out
