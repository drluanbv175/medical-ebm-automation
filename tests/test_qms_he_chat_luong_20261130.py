"""Hệ quản lý chất lượng nghiên cứu (30/11/2026): vết kiểm toán · CAPA · sổ khoá · rủi ro · kho tri thức.

Fixture tự dựng trong thư mục tạm, ngoại tuyến; không đọc/ghi exports thật (trừ một ca đọc sổ rủi ro hệ thống có
trong repo). Mỗi luật có ca DƯƠNG và ca ÂM."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import he_chat_luong as HCL  # noqa: E402
import kho_tri_thuc as KT  # noqa: E402
import qms_chung as Q  # noqa: E402
import so_khoa as K  # noqa: E402
import so_rui_ro as R  # noqa: E402
import vet_kiem_toan as V  # noqa: E402


@pytest.fixture(autouse=True)
def _nguyen_nhan_mo(monkeypatch):
    """Bước 4 (03/12/2026): `so_khoa.mo` bắt buộc nguyên nhân — test cũ (không đo nguyên nhân) được tiêm mặc định
    «quyết định mới của bác sĩ»; test nào truyền `nguyen_nhan` thì giữ nguyên của nó."""
    goc = K.mo
    monkeypatch.setattr(K, "mo", lambda *a, **k: goc(*a, **{
        "nguyen_nhan": {"loai": "quyet_dinh_bac_si", "loi_bac_si": "duyệt sửa"}, **k}))


@pytest.fixture(autouse=True)
def _tac_dong_dat(monkeypatch):
    """03/12/2026 (bước 3): CAPA đề tài phải kèm danh sách khâu bị ảnh hưởng do máy tính (`capa.py tac-dong`). Tệp này
    không kiểm luật đó (có tệp riêng `test_capa_tac_dong_khau_20261203.py`) ⇒ coi danh sách là đạt."""
    monkeypatch.setattr(C, "loi_tac_dong", lambda capa: [])
    monkeypatch.setattr(C, "kiem_tac_dong_moi", lambda *a, **k: [])


ST = "de-tai-thu"
TN = {"vai": "agent", "ma": "dieu-phoi-g4"}



@pytest.fixture(autouse=True)
def _chuan_khoa_dat(monkeypatch):
    """03/12/2026 (bước 2): `chup` chỉ khoá khi chuẩn khoá DAT. Tệp này kiểm sổ khoá/phiên bản, không kiểm chuẩn khoá
    (có tệp riêng `test_so_khoa_chuan_khoa_20261203.py`) ⇒ tiêm chuẩn DAT thay bộ chấm thật."""
    monkeypatch.setattr(K, "chuan_khoa_that", lambda *a, **k: {"ket": "DAT", "do": [], "chua_do": [], "bam": "dat"})


@pytest.fixture()
def repo(tmp_path):
    out = tmp_path / "exports" / ST
    out.mkdir(parents=True)
    meta = {"gate_params": {"G0": {"pico": "P"}, "G1": {
        "risk_register": [
            {"id": "R1", "rui_ro": "tỷ lệ từ chối cao", "xac_suat": "Trung bình", "tac_dong": "Cao",
             "giam_thieu": "kịch bản mời thống nhất", "capa": "kéo dài thời gian thu", "chu_nhan": "PI",
             "trang_thai": "Mở"},
            {"id": "R2", "rui_ro": "dữ liệu thiếu", "xac_suat": "Thấp", "tac_dong": "Trung bình",
             "giam_thieu": "kiểm phạm vi khi nhập", "capa": "", "chu_nhan": "DATA_MANAGER", "trang_thai": "Mở"}],
        "critical_to_quality": "tỷ lệ đồng ý ≥ 60%", "monitoring_plan": "rà sổ sau mỗi mốc cổng"}}}
    (out / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    (out / "G0_A1_PICO.md").write_text("PICO đã chốt\n", encoding="utf-8", newline="\n")
    (out / "G0_checkpoint.json").write_text('{"luc": 1}', encoding="utf-8", newline="\n")
    (out / "G0_QUALITY_REPORT.json").write_text('{"luc": 1}', encoding="utf-8", newline="\n")
    (out / "G1_A2.md").write_text("thiết kế\n", encoding="utf-8", newline="\n")
    (out / "G10_RELEASE.json").write_text("{}", encoding="utf-8", newline="\n")
    return tmp_path


def qd(repo):
    return Q.thu_muc_qms(ST, repo)


def _nhap_capa(**sua):
    nhap = {"muc_do": "chinh", "loai_van_de": "VD-07",  # sai lệch đề cương/thay đổi sau khoá (danh mục 01/12)
            "nguon_phat_hien": {"loai": "chot_may", "tham_chieu": "G4-AUTO-13"},
            "pham_vi": {"loai": "de_tai", "study": ST, "cong": ["G0"], "nguyen_tac": ["NTC-G4-1"], "rui_ro": []},
            "van_de": {"mo_ta": "SAP đổi sau khi soạn đặc tả G6",
                       "can_cu": [{"loai": "tieu_chi", "gia_tri": "G4-AUTO-13"}]}}
    nhap.update(sua)
    return nhap


PHAN_TICH = {
    "nguyen_nhan_goc": {"phuong_phap": "5_tai_sao", "chuoi": ["đặc tả cũ", "SAP sửa sau", "không có chốt SHA"],
                        "ket_luan": "thiếu chốt đối chiếu SHA SAP ↔ đặc tả"},
    "anh_huong": {"nguoi_tham_gia": False, "du_lieu": False, "ket_qua": True, "khau_phai_mo_lai": ["G0"]},
    "hieu_chinh_tuc_thi": "dừng sinh đặc tả cho tới khi sửa",
}
KHAC_PHUC = {
    "khac_phuc": [{"mo_ta": "sinh lại đặc tả từ SAP hiện hành", "khau": "G0", "xong": False}],
    "phong_ngua": [{"mo_ta": "chốt SHA", "loai": "chot_may", "chot": "tests/test_x.py", "xong": False}],
    "bai_hoc": {"tom_tat": "đặc tả G6 phải sinh lại khi SAP đổi", "tu_khoa": ["SAP", "đặc tả"], "ap_dung_cho": ["G6"]},
}
XONG = {
    "khac_phuc": [{"mo_ta": "sinh lại đặc tả từ SAP hiện hành", "khau": "G0", "xong": True,
                   "bang_chung": [{"loai": "commit", "gia_tri": "abc1234"}]}],
    "phong_ngua": [{"mo_ta": "chốt SHA", "loai": "chot_may", "chot": "tests/test_x.py", "xong": True}],
}


def _toi_cho_danh_gia(q, **sua_nhap):
    c = C.mo(q, _nhap_capa(**sua_nhap), TN, study=ST)
    ma = c["ma"]
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    C.cap_nhat(q, ma, XONG, TN)
    C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)
    return ma


# ───────────────────────────────────────────────────────────────── vết kiểm toán
def test_vet_ghi_va_kiem_chuoi_nguyen_ven(repo):
    q = qd(repo)
    for i in range(3):
        V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, f"ghi chú {i}")
    ok, loi, n = V.kiem_chuoi(q)
    assert ok and n == 3 and not loi
    ds = V.doc(q)
    assert ds[0]["prev"] == V.GENESIS and ds[1]["prev"] == ds[0]["bam"] and ds[2]["stt"] == 3


@pytest.mark.parametrize("pha", ["sua", "xoa", "doi_thu_tu"])
def test_vet_phat_hien_sua_xoa_doi_thu_tu(repo, pha):
    q = qd(repo)
    for i in range(3):
        V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, f"ghi chú {i}")
    p = V.tep_so(q)
    dong = p.read_text(encoding="utf-8").splitlines()
    if pha == "sua":
        sk = json.loads(dong[1])
        sk["ly_do"] = "đã sửa lén"
        dong[1] = json.dumps(sk, ensure_ascii=False)
    elif pha == "xoa":
        del dong[1]
    else:
        dong[1], dong[2] = dong[2], dong[1]
    p.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    ok, loi, _ = V.kiem_chuoi(q)
    assert not ok and loi
    with pytest.raises(ValueError, match="HỎNG"):
        V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, "nối tiếp lên chuỗi gãy")


def test_vet_bat_mat_xich_gay_khi_xoa_roi_danh_so_lai(repo):
    """Xoá sự kiện giữa, đánh lại stt và băm lại sự kiện sau (nhưng quên prev) ⇒ chỉ phép kiểm mắt xích bắt được."""
    q = qd(repo)
    for i in range(3):
        V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, f"ghi chú {i}")
    p = V.tep_so(q)
    ds = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
    sau = dict(ds[2], stt=2)
    sau["bam"] = V._bam_su_kien(sau)
    p.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in (ds[0], sau)) + "\n", encoding="utf-8",
                 newline="\n")
    ok, loi, _ = V.kiem_chuoi(q)
    assert not ok and any("mắt xích" in x for x in loi)


BAM_12_SO = "4a" + "201234567893" + "c" * 50  # băm hex 64 ký tự có ĐÚNG 12 chữ số kẹp giữa chữ hex (mẫu căn cước)


def test_vet_bam_hex_khong_bi_nhan_nham_la_so_can_cuoc(repo):
    """Lỗi thật 30/11/2026: bam_ban_ghi ngẫu nhiên chứa 12 chữ số liền ⇒ bị chặn như số căn cước."""
    q = qd(repo)
    assert len(BAM_12_SO) == 64
    import pii_van_ban as PII  # fixture phải tái hiện lỗi: mẫu thô khớp ngay giữa mã băm, chỉ bước che mới cứu được
    assert dict(PII._MAU_HINH[PII.HO_SO])["số căn cước"].search(BAM_12_SO)
    V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, f"đối chiếu băm {BAM_12_SO}", {"bam_ban_ghi": BAM_12_SO})
    assert V.kiem_chuoi(q)[0]
    # nhưng số căn cước thật vẫn bị bắt, kể cả khi nằm cạnh một băm và trong trường mang tên «bam»
    with pytest.raises(ValueError, match="định danh"):
        V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, f"băm {BAM_12_SO}; CCCD 079123456789 của người bệnh")
    with pytest.raises(ValueError, match="định danh"):
        V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, "ghi chú", {"bam_x": "CCCD 079123456789 của người bệnh"})


def test_vet_tu_choi_pii_va_tac_nhan_email(repo):
    q = qd(repo)
    with pytest.raises(ValueError, match="định danh"):
        V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, "CCCD 079123456789 của người bệnh")
    with pytest.raises(ValueError, match="mã tham chiếu"):
        V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", {"vai": "bac_si", "ma": "ai@vi.du"}, "ghi chú")
    with pytest.raises(ValueError, match="loại"):
        V.ghi_su_kien(q, "KY_CONG", "G4", TN, "loại lạ")
    assert V.kiem_chuoi(q) == (True, [], 0)


# ───────────────────────────────────────────────────────────────── CAPA
def test_capa_vong_doi_day_du_toi_dong(repo):
    q = qd(repo)
    ma = _toi_cho_danh_gia(q)
    C.danh_gia(q, ma, "python3 tools/g4_quality_gate.py --study x --no-write", TN, chay=lambda _l: (0, "ok"))
    c = C.dong(q, ma, TN)
    assert c["trang_thai"] == "DONG" and c["dong"]["tac_nhan"] == TN
    kq = C.kiem_so(q, "2026-12-01")
    assert kq["do"] == [] and kq["dem"]["DONG"] == 1
    loai = [s["loai"] for s in V.doc(q)]
    assert loai[0] == "CAPA_MO" and loai[-1] == "CAPA_DONG" and "CAPA_DANH_GIA_HIEU_LUC" in loai


def test_capa_mo_can_can_cu_va_dung_pham_vi(repo):
    q = qd(repo)
    with pytest.raises(ValueError, match="căn cứ"):
        C.mo(q, _nhap_capa(van_de={"mo_ta": "lỗi", "can_cu": []}), TN, study=ST)
    with pytest.raises(ValueError, match="sổ hệ thống|sổ của đề tài"):
        C.mo(Q.thu_muc_qms(None, repo), _nhap_capa(), TN, study=None)
    with pytest.raises(ValueError, match="định danh"):
        C.mo(q, _nhap_capa(van_de={"mo_ta": "Họ tên bệnh nhân: Nguyễn Văn An bị nhập sai",
                                   "can_cu": [{"loai": "tep", "gia_tri": "x.csv"}]}), TN, study=ST)


def test_capa_ma_nguyen_tac_phai_co_that(repo):
    q = qd(repo)
    pv = {"loai": "de_tai", "study": ST, "cong": ["G4"], "nguyen_tac": ["NTC-G4-9"]}
    with pytest.raises(ValueError, match="mã lạ"):
        C.mo(q, _nhap_capa(pham_vi=pv), TN, study=ST)
    pv["nguyen_tac"] = ["NTC-G4-3", "NTC-XN", "KQ"]
    assert C.mo(q, _nhap_capa(pham_vi=pv), TN, study=ST)["pham_vi"]["nguyen_tac"] == ["NTC-G4-3", "NTC-XN", "KQ"]


def test_capa_nguyen_nhan_goc_toi_thieu_ba_tang_va_khong_nhay_coc(repo):
    q = qd(repo)
    ma = C.mo(q, _nhap_capa(), TN, study=ST)["ma"]
    with pytest.raises(ValueError, match="nhảy cóc"):
        C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    nong = json.loads(json.dumps(PHAN_TICH))
    nong["nguyen_nhan_goc"]["chuoi"] = ["một", "hai"]
    C.cap_nhat(q, ma, nong, TN)
    with pytest.raises(ValueError, match="≥ 3 tầng"):
        C.chuyen(q, ma, "DA_PHAN_TICH", TN)


def test_capa_phong_tai_dien_phai_co_chot_may(repo):
    q = qd(repo)
    ma = C.mo(q, _nhap_capa(), TN, study=ST)["ma"]
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    kp = json.loads(json.dumps(KHAC_PHUC))
    kp["phong_ngua"] = [{"mo_ta": "nhắc agent", "loai": "day_agent", "xong": False}]
    C.cap_nhat(q, ma, kp, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    xong = {"khac_phuc": XONG["khac_phuc"], "phong_ngua": [{"mo_ta": "nhắc agent", "loai": "day_agent", "xong": True}]}
    C.cap_nhat(q, ma, xong, TN)
    with pytest.raises(ValueError, match="CHỐT MÁY"):
        C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)
    # có lý do vì sao không đo bằng máy được thì cho qua
    c = C.doc_capa(q, ma)
    c2 = dict(c, ly_do_khong_chot_may="sai sót thao tác tay của người nhập, không có đầu ra máy đọc")
    assert not C.thieu_de_dat(c2, "CHO_DANH_GIA_HIEU_LUC")


def test_capa_dong_can_danh_gia_hieu_luc_dat_va_sau_moc(repo):
    q = qd(repo)
    ma = _toi_cho_danh_gia(q)
    with pytest.raises(ValueError, match="đánh giá hiệu lực"):
        C.dong(q, ma, TN)
    C.danh_gia(q, ma, "python3 x.py", TN, chay=lambda _l: (1, "fail"))
    with pytest.raises(ValueError, match="KHÔNG đạt"):
        C.dong(q, ma, TN)
    C.danh_gia(q, ma, "python3 x.py", TN, chay=lambda _l: (0, "ok"))
    # lùi về khắc phục rồi quay lại ⇒ lượt đánh giá cũ không còn tính
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN, ly_do="phát hiện thêm chỗ sửa")
    C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)
    with pytest.raises(ValueError, match="SAU khi vào"):
        C.dong(q, ma, TN)
    C.danh_gia(q, ma, "python3 x.py", TN, chay=lambda _l: (0, "ok"))
    assert C.dong(q, ma, TN)["trang_thai"] == "DONG"


def test_capa_nghiem_trong_cua_de_tai_can_pi_xac_nhan(repo):
    q = qd(repo)
    ma = _toi_cho_danh_gia(q, muc_do="nghiem_trong")
    C.danh_gia(q, ma, "python3 x.py", TN, chay=lambda _l: (0, "ok"))
    with pytest.raises(ValueError, match="PI xác nhận"):
        C.dong(q, ma, TN)
    with pytest.raises(ValueError, match="không khớp"):
        C.xac_nhan_pi(q, ma, "PI-01", "")
    C.xac_nhan_pi(q, ma, "PI-01", C.CAU_XAC_NHAN_PI.format(ma=ma))
    assert C.dong(q, ma, TN)["trang_thai"] == "DONG"


def test_capa_sua_tay_tep_bi_phat_hien(repo):
    q = qd(repo)
    ma = C.mo(q, _nhap_capa(), TN, study=ST)["ma"]
    p = C.tep_capa(q, ma)
    d = json.loads(p.read_text(encoding="utf-8"))
    d["muc_do"] = "nho"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert any("SỬA TAY" in x for x in C.kiem_so(q, "2026-12-01")["do"])


def test_capa_qua_han(repo):
    q = qd(repo)
    C.mo(q, _nhap_capa(han_xu_ly="2026-01-01"), TN, study=ST)
    kq = C.kiem_so(q, "2026-12-01")
    assert any("QUÁ HẠN" in x for x in kq["vang"]) and not kq["do"]
    C.mo(q, _nhap_capa(muc_do="nghiem_trong", han_xu_ly="2026-01-01"), TN, study=ST)
    assert any("QUÁ HẠN" in x for x in C.kiem_so(q, "2026-12-01")["do"])


# ───────────────────────────────────────────────────────────────── sổ khoá
def _khoa(*cong):
    return lambda study, out: {g: g in cong for g in Q.CONG}


def test_khoa_chup_kiem_va_tep_tu_ghi_khong_tinh(repo):
    q, out = qd(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0", "G1"))
    so = K.doc_so(q)
    assert set(so["cong"]) == {"G0", "G1"} and "G10_RELEASE.json" not in so["cong"]["G1"]["tep"]
    (out / "G0_checkpoint.json").write_text('{"luc": 2}', encoding="utf-8", newline="\n")
    (out / "G0_QUALITY_REPORT.json").write_text('{"luc": 2}', encoding="utf-8", newline="\n")
    (out / "G10_RELEASE.json").write_text('{"doi": 1}', encoding="utf-8", newline="\n")
    kq = K.kiem(q, out)
    assert kq["do"] == [] and kq["xanh"] == ["G0", "G1"]


@pytest.mark.parametrize("cach", ["tep", "gate_params"])
def test_khoa_bi_pha_khi_doi_noi_dung_khong_capa(repo, cach):
    q, out = qd(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    if cach == "tep":
        (out / "G0_A1_PICO.md").write_text("PICO đã SỬA\n", encoding="utf-8", newline="\n")
    else:
        m = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
        m["gate_params"]["G0"]["pico"] = "P2"
        (out / "study_meta.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert any("KHOÁ BỊ PHÁ" in x for x in K.kiem(q, out)["do"])
    bam_cu = K.doc_so(q)["cong"]["G0"]["bam"]
    kq = K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    assert [v[0] for v in kq["viec"]] == ["KHOA_BI_PHA"] and K.doc_so(q)["cong"]["G0"]["bam"] == bam_cu


def test_khoa_mo_qua_capa_roi_khoa_lai_va_khau_sau_phai_cham_lai(repo):
    q, out = qd(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0", "G1"))
    with pytest.raises(ValueError):
        K.mo(q, "G0", "CAPA-20261130-01", TN, "sửa PICO")
    ma = C.mo(q, _nhap_capa(pham_vi={"loai": "de_tai", "study": ST, "cong": ["G1"]}), TN, study=ST)["ma"]
    with pytest.raises(ValueError, match="khau_phai_mo_lai"):
        K.mo(q, "G0", ma, TN, "sửa PICO")
    C.cap_nhat(q, ma, {"pham_vi": {"cong": ["G0", "G1"]}}, TN)
    kq = K.mo(q, "G0", ma, TN, "sửa PICO")
    assert kq["khau_sau_da_khoa"] == ["G1"]
    (out / "G0_A1_PICO.md").write_text("PICO đã SỬA có kiểm soát\n", encoding="utf-8", newline="\n")
    assert any("MỞ CÓ KIỂM SOÁT" in x for x in K.kiem(q, out)["vang"])
    assert C._khau_con_mo(q, ma) == ["G0"]
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))  # G0 khoá lại, G1 chưa chấm lại
    so = K.doc_so(q)
    assert so["cong"]["G0"]["mo_boi_capa"] is None and so["cong"]["G1"]["can_cham_lai_vi"] == "G0"
    assert any("cần chấm sống lại G1" in x for x in K.kiem(q, out)["vang"])
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0", "G1"))
    kq = K.kiem(q, out)
    assert kq["do"] == [] and kq["vang"] == [] and C._khau_con_mo(q, ma) == []


def test_khoa_so_bi_sua_tay(repo):
    q, out = qd(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    so = K.doc_so(q)
    so["cong"]["G0"]["bam"] = "0" * 16
    K.tep_so(q).write_text(json.dumps(so), encoding="utf-8", newline="\n")
    assert any("SỬA TAY" in x for x in K.kiem(q, out)["do"])


def test_capa_khong_dong_khi_khau_mo_chua_khoa_lai(repo):
    q, out = qd(repo), repo / "exports" / ST
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    ma = C.mo(q, _nhap_capa(), TN, study=ST)["ma"]
    K.mo(q, "G0", ma, TN, "sửa")
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    C.cap_nhat(q, ma, XONG, TN)
    C.chuyen(q, ma, "CHO_DANH_GIA_HIEU_LUC", TN)
    C.danh_gia(q, ma, "python3 x.py", TN, chay=lambda _l: (0, "ok"))
    with pytest.raises(ValueError, match="CHƯA khoá lại"):
        C.dong(q, ma, TN)
    # huỷ cũng không được khi CAPA đang giữ khâu mở khoá; huỷ phải có lý do
    with pytest.raises(ValueError, match="lý do"):
        C.huy(q, ma, " ", TN)
    with pytest.raises(ValueError, match="giữ khâu mở khoá"):
        C.huy(q, ma, "trùng CAPA khác", TN)
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    assert C.huy(q, ma, "trùng CAPA khác", TN)["trang_thai"] == "HUY"


# ───────────────────────────────────────────────────────────────── rủi ro
@pytest.mark.parametrize("vb,muc", [("Trung bình – cao", 3), ("Thấp – trung bình", 2), ("Cao (máy ước)", 3),
                                    ("Thấp — có chữ cao phía sau", 1), ("Chưa ước lượng được", None),
                                    ("Xếp mức sau (cao nếu chậm)", None), (2, 2), ("", None)])
def test_rui_ro_doc_muc(vb, muc):
    assert R.doc_muc(vb) == muc


def test_rui_ro_de_tai_cham_va_lien_ket_capa(repo):
    q = qd(repo)
    meta = json.loads((repo / "exports" / ST / "study_meta.json").read_text(encoding="utf-8"))
    kq = R.cham_de_tai(meta, q)
    assert kq["do"] == [] and kq["dem"]["cao"] == 1 and kq["dem"]["thap"] == 1
    rr = meta["gate_params"]["G1"]["risk_register"]
    rr[0]["capa"] = ""
    rr[1]["chu_nhan"] = ""
    rr[1]["trang_thai"] = "Đã xảy ra"
    meta["gate_params"]["G1"]["critical_to_quality"] = "chọn mẫu đúng"
    kq = R.cham_de_tai(meta, q)
    assert any("R1: rủi ro CAO" in x for x in kq["do"]) and any("R2: thiếu chủ nhân" in x for x in kq["do"])
    assert any("đã xảy ra" in x for x in kq["do"]) and any("CTQ" in x for x in kq["xam"])
    C.mo(q, _nhap_capa(pham_vi={"loai": "de_tai", "study": ST, "cong": ["G1"], "rui_ro": ["R2"]}), TN, study=ST)
    assert not any("đã xảy ra" in x for x in R.cham_de_tai(meta, q)["do"])


def test_rui_ro_ra_lai_sau_moc_khoa(repo):
    q, out = qd(repo), repo / "exports" / ST
    meta = json.loads((out / "study_meta.json").read_text(encoding="utf-8"))
    kq = R.cham_de_tai(meta, q)
    V.ghi_su_kien(q, "RUI_RO_DANH_GIA", "SO_RUI_RO", TN, "đánh giá", {"bam_so": kq["bam_so"]})
    assert R.cham_de_tai(meta, q)["vang"] == []
    K.chup(q, out, ST, TN, ghi=True, trang_thai=_khoa("G0"))
    assert any("rà lại sổ" in x for x in R.cham_de_tai(meta, q)["vang"])


def test_rui_ro_he_thong_that_khong_co_bien_phap_chet():
    kq = R.cham_he_thong()
    assert kq["do"] == [], kq["do"]
    assert len(kq["hang"]) >= 10


def test_rui_ro_he_thong_bat_bien_phap_chet(tmp_path):
    (tmp_path / "qms").mkdir()
    (tmp_path / "qms" / R.TEP_HE_THONG).write_text(json.dumps({"rui_ro": [
        {"id": "RX", "rui_ro": "x", "xac_suat": "cao", "tac_dong": "cao", "chu_nhan": "he_thong",
         "bien_phap": [{"mo_ta": "y", "cong_cu": "tools/khong_ton_tai.py"}]}]}), encoding="utf-8", newline="\n")
    kq = R.cham_he_thong(tmp_path)
    assert any("KHÔNG tồn tại" in x for x in kq["do"]) and any("≥ 2" in x for x in kq["do"])


# ───────────────────────────────────────────────────────────────── kho tri thức
def test_kho_tri_thuc_gom_ba_nguon_va_tra(repo, monkeypatch):
    q = qd(repo)
    ma = _toi_cho_danh_gia(q)
    C.danh_gia(q, ma, "python3 x.py", TN, chay=lambda _l: (0, "ok"))
    C.dong(q, ma, TN)
    hd = repo / "exports" / ST / "hoi_dong" / "G4"
    hd.mkdir(parents=True)
    (hd / "G4-DG-1.json").write_text(json.dumps({"danh_gia": [{"bai_hoc_he_thong": [
        {"pham_vi": "cong_cu", "doi_tuong": "g4_quality_gate", "van_de": "chứng chỉ khoá SAP thiếu băm",
         "de_xuat": "thêm băm hợp đồng"}]}]}, ensure_ascii=False), encoding="utf-8", newline="\n")
    goc = repo / "goc"
    (goc / "audit" / "nhat-ky").mkdir(parents=True)
    (goc / "audit" / "nhat-ky" / "2026-11-20-sap-lech.md").write_text(
        "# 20/11/2026 — SAP lệch đặc tả G6 sau khi sửa\nThân bài mô tả.\n", encoding="utf-8", newline="\n")
    monkeypatch.setenv("EBM_WORKSPACE_ROOT", str(goc))
    kho = KT.tat_ca(repo)
    nguon = sorted({m["nguon"] for m in kho["muc"]})
    assert nguon == ["CAPA", "HOI_DONG", "NHAT_KY"]
    kq = KT.tim("đặc tả SAP", kho["muc"], cong="G6")
    assert {m["nguon"] for m in kq} == {"CAPA", "NHAT_KY"}
    assert KT.tim("không liên quan gì xyz", kho["muc"]) == []
    assert [m["ngay"] for m in kho["muc"] if m["nguon"] == "NHAT_KY"] == ["2026-11-20"]


# ───────────────────────────────────────────────────────────────── tổng quan
def test_tong_quan_bao_do_khi_vet_hong(repo):
    q = qd(repo)
    V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, "một")
    dong = HCL.tong_hop(ST, repo, "2026-12-01")
    assert dong[0][0] == "🟢" and {d[1] for d in dong} >= {"Vết kiểm toán", "CAPA", "Sổ khoá", "Rủi ro đề tài",
                                                           "Kho tri thức"}
    sua = V.tep_so(q).read_text(encoding="utf-8").replace("một", "hai")
    V.tep_so(q).write_text(sua, encoding="utf-8", newline="\n")
    assert HCL.tong_hop(ST, repo, "2026-12-01")[0][0] == "🔴"


def test_capa_phong_ngua_chua_xong_khong_duoc_cho_danh_gia_hieu_luc(repo):
    """03/12/2026 — KIỂM CHỨNG HỆ THỐNG (R-04): đột biến bỏ điều kiện «phòng ngừa phải xong» trước khi chuyển sang đánh
    giá hiệu lực từng SỐNG SÓT — chưa test nào giữ luật đó."""
    q = qd(repo)
    ma = C.mo(q, _nhap_capa(), TN, study=ST)["ma"]
    C.cap_nhat(q, ma, PHAN_TICH, TN)
    C.chuyen(q, ma, "DA_PHAN_TICH", TN)
    C.cap_nhat(q, ma, KHAC_PHUC, TN)
    C.chuyen(q, ma, "DANG_KHAC_PHUC", TN)
    c = C.doc_capa(q, ma)
    dang_do = dict(c, khac_phuc=XONG["khac_phuc"],
                   phong_ngua=[{"mo_ta": "chốt máy", "loai": "chot_may", "chot": "tests/x.py", "xong": False}])
    assert "phong_ngua #1: chưa xong" in C.thieu_de_dat(dang_do, "CHO_DANH_GIA_HIEU_LUC")
    xong = dict(dang_do, phong_ngua=[dict(dang_do["phong_ngua"][0], xong=True)])
    assert "phong_ngua #1: chưa xong" not in C.thieu_de_dat(xong, "CHO_DANH_GIA_HIEU_LUC")
