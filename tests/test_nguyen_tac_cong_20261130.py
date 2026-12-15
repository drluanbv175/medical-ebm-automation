"""Nguyên tắc riêng từng cổng (bác sĩ duyệt 30/11/2026) + nguyên tắc xác nhận NTC-XN — kiểm phủ, khoá nội dung đã
duyệt, rollup màu, điều kiện được trình ký. Ngoại tuyến; không đọc/ghi exports thật."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import capa as C  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402
import nguyen_tac_cong as N  # noqa: E402
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402


@pytest.fixture(autouse=True)
def _tac_dong_dat(monkeypatch):
    """03/12/2026 (bước 3): CAPA đề tài phải kèm danh sách khâu bị ảnh hưởng do máy tính (`capa.py tac-dong`). Tệp này
    không kiểm luật đó (có tệp riêng `test_capa_tac_dong_khau_20261203.py`) ⇒ coi danh sách là đạt."""
    monkeypatch.setattr(C, "loi_tac_dong", lambda capa: [])
    monkeypatch.setattr(C, "kiem_tac_dong_moi", lambda *a, **k: [])


ST = "de-tai-thu"
TN = {"vai": "agent", "ma": "dieu-phoi-g2"}


@pytest.fixture(scope="module")
def d():
    return N.doc()


# ───────────────────────────────────────────────────────────────── dữ liệu đã duyệt
def test_phu_du_moi_tieu_chi_va_du_11_cong(d):
    assert N.kiem_phu(d) == []
    # 05/12/2026: 58 → 59 — bác sĩ duyệt phương án (b) cổng G6, phần (ii) THÊM NTC-G6-6 (bản ghi duyet_anh_xa thứ sáu).
    # 08/12/2026: 59 → 60 — bác sĩ duyệt phương án (b) cổng G0, phần (iii) THÊM NTC-G0-6 (COMET).
    # 08/12/2026: 60 → 62 — bác sĩ «duyệt A» gói NTD-00 cổng G5: THÊM NTC-G5-7 (giữ mù) + NTC-G5-8 (thẩm định hệ thống).
    assert set(d["cong"]) == set(Q.CONG) and sum(len(v) for v in d["cong"].values()) == 62
    # 30/11/2026 (lần 2): bác sĩ duyệt ánh xạ 4 chốt máy mới — không còn nguyên tắc ⚪ nào.
    assert [n["ma"] for v in d["cong"].values() for n in v if not n["tieu_chi"]] == []
    da = {n["ma"]: n["tieu_chi"] for v in d["cong"].values() for n in v}
    # 16/12/2026: NTC-G6-5 += G6-AUTO-18 (ROB-ME) theo bản ghi duyet_anh_xa thứ mười bốn (kiểm ngay dưới).
    assert (da["NTC-G2-6"], da["NTC-G5-6"], da["NTC-G6-5"], da["NTC-G7-6"]) == (
        ["G2-AUTO-12"], ["G5-AUTO-14"], ["G6-AUTO-12", "G6-AUTO-18"], ["G7-AUTO-10"])
    assert d["duyet_anh_xa"][0]["loi_bac_si"] == "Duyệt nguyên văn (Recommended)"
    # 16/12/2026: bác sĩ chọn «Duyệt nguyên văn (Recommended)» trên thẻ hỏi — gói TQ-11 ánh xạ hai chốt chuẩn vòng đời.
    ban_ghi_16 = [x for x in d["duyet_anh_xa"] if x["ngay"] == "2026-12-16"]
    assert len(ban_ghi_16) == 1 and ban_ghi_16[0]["loi_bac_si"] == "Duyệt nguyên văn (Recommended)"
    assert "G5-AUTO-17" in da["NTC-G5-5"] and "G6-AUTO-18" in da["NTC-G6-5"]
    assert "G5-AUTO-17" in ban_ghi_16[0]["pham_vi"] and "G6-AUTO-18" in ban_ghi_16[0]["pham_vi"]
    # 01/12/2026: bác sĩ duyệt ánh xạ chốt của lớp biến thể thiết kế (tiêu chí có điều kiện).
    assert "G1-AUTO-02f" in da["NTC-G1-4"] and "G4-AUTO-16" in da["NTC-G4-2"]
    assert d["duyet_anh_xa"][1]["ngay"] == "2026-12-01"
    assert d["duyet_anh_xa"][1]["loi_bac_si"] == "Duyệt nguyên văn (Recommended)"


def test_noi_dung_khop_ban_bac_si_da_duyet(d):
    """Sửa một chữ của nguyên tắc mà chưa có bác sĩ duyệt lại ⇒ đỏ."""
    assert N.bam_noi_dung(d) == N.BAM_DA_DUYET
    sua = copy.deepcopy(d)
    sua["cong"]["G4"][0]["noi_dung"] += " "
    assert N.bam_noi_dung(sua) != N.BAM_DA_DUYET
    assert "hoàn thiện tốt nhất" in d["duyet"]["loi_bac_si"] and N.tra(N.MA_XN, d)["do_bang"]


@pytest.mark.parametrize("pha,can_bat", [
    ("bo_tieu_chi", "chưa thuộc nguyên tắc nào"),
    ("tieu_chi_la", "KHÔNG có trong bộ chấm"),
    ("trung_ma", "trùng mã"),
    ("khong_chung", "nguyên tắc chung phải"),
    ("rong_khong_khai", "phải khai rõ ⚪"),
    ("cong_trong", "chưa có nguyên tắc riêng"),
    ("mat_xn", "NTC-XN"),
    ("mat_duyet", "duyet.loi_bac_si"),
    ("thieu_can_cu", "thiếu can_cu"),
])
def test_kiem_phu_bat_tung_loai_loi(d, pha, can_bat):
    x = copy.deepcopy(d)
    if pha == "bo_tieu_chi":
        x["cong"]["G3"][0]["tieu_chi"] = x["cong"]["G3"][0]["tieu_chi"][1:]
    elif pha == "tieu_chi_la":
        x["cong"]["G3"][0]["tieu_chi"].append("G3-AUTO-99")
    elif pha == "trung_ma":
        x["cong"]["G3"][1]["ma"] = x["cong"]["G3"][0]["ma"]
    elif pha == "khong_chung":
        x["cong"]["G3"][0]["chung"] = ["XX"]
    elif pha == "rong_khong_khai":
        x["cong"]["G2"][5]["tieu_chi"], x["cong"]["G2"][5]["ai_lam"] = [], "Hệ"
    elif pha == "cong_trong":
        x["cong"]["G10"] = []
    elif pha == "mat_xn":
        x["nguyen_tac_xuyen_cong"] = []
    elif pha == "mat_duyet":
        x["duyet"] = {}
    else:
        x["cong"]["G3"][0]["can_cu"] = ""
    assert any(can_bat in e for e in N.kiem_phu(x)), N.kiem_phu(x)


def test_tieu_chi_co_dieu_kien_co_that_trong_bo_cham():
    for ma in N.TIEU_CHI_CO_DIEU_KIEN:
        g = ma.split("-")[0]
        assert ma in HD.PHAN_CONG[g]
        assert f'"{ma}"' in (ROOT / "tools" / f"{g.lower()}_quality_gate.py").read_text(encoding="utf-8")


# ───────────────────────────────────────────────────────────────── rollup màu
NT_MAU = [{"ma": "NTC-G1-9", "ten": "x", "tieu_chi": ["G1-AUTO-03", "G1-AUTO-03b", "G1-AUTO-02e"]},
          {"ma": "NTC-G1-8", "ten": "y", "tieu_chi": ["G1-AUTO-01", "G1-HUMAN-01"]},
          {"ma": "NTC-G1-7", "ten": "z", "tieu_chi": []}]


def _hang(**st):
    return [{"id": k.replace("_", "-"), "status": v} for k, v in st.items()]


@pytest.mark.parametrize("hang,mau", [
    (_hang(G1_AUTO_03="PASS", G1_AUTO_03b="PASS"), ["🟢", "⚪", "⚪"]),  # 02e có điều kiện ⇒ không áp dụng
    (_hang(G1_AUTO_03="PASS", G1_AUTO_03b="BLOCK", G1_AUTO_01="PASS", G1_HUMAN_01="REVIEW"), ["🔴", "🟡", "⚪"]),
    (_hang(G1_AUTO_03="REVIEW", G1_AUTO_03b="PASS", G1_AUTO_01="REVIEW", G1_HUMAN_01="PASS"), ["🟡", "🟡", "⚪"]),
    (_hang(G1_AUTO_03="PASS", G1_AUTO_01="PASS", G1_HUMAN_01="PASS"), ["⚪", "🟢", "⚪"]),  # thiếu 03b ⇒ chưa đo
    ([], ["⚪", "⚪", "⚪"]),
])
def test_rollup_mau(hang, mau):
    kq = N.cham_nguyen_tac(NT_MAU, hang, True)
    assert [k["mau"] for k in kq] == mau
    if mau[0] == "🟢":
        assert "không áp dụng: G1-AUTO-02e" in kq[0]["ly_do"]


def test_rollup_cho_nguoi_va_khong_do_duoc():
    kq = N.cham_nguyen_tac(NT_MAU, _hang(G1_AUTO_01="PASS", G1_HUMAN_01="REVIEW"), True)
    assert kq[1]["ly_do"].startswith("chờ người xác nhận")
    assert all(k["mau"] == "⚪" for k in N.cham_nguyen_tac(NT_MAU, _hang(G1_AUTO_03="PASS"), False))


# ───────────────────────────────────────────────────────────────── trình ký (NTC-XN)
@pytest.fixture()
def out(tmp_path):
    o = tmp_path / "exports" / ST
    o.mkdir(parents=True)
    (o / "study_meta.json").write_text(json.dumps({"gate_params": {}}), encoding="utf-8", newline="\n")
    return o


XANH = [{"ma": "NTC-G2-1", "ten": "a", "mau": "🟢", "ly_do": "3/3", "tieu_chi": ["G2-AUTO-03"]}]
TRACH_XONG = {"ket_luan": "AGENT_XONG_CHO_NGUOI", "cho_nguoi": [
    {"id": "G2-HUMAN-01", "vai": "IRB", "viec": "Hội đồng ghi quyết định", "chuan_bi": "G2-T1"}],
    "agent_con_viec": [], "cho_cong_truoc": [], "hoi_dong_treo": None, "chat_luong_chua_bao_dam": []}


def _tk(out, gate="G2", **sua):
    tr = dict(TRACH_XONG, **{k: v for k, v in sua.items() if k != "nguyen_tac"})
    return N.trinh_ky(ST, gate, out, trach=tr, nguyen_tac=sua.get("nguyen_tac", XANH))


def test_trinh_ky_duoc_trinh_khi_phan_he_hoan_thien(out):
    kq = _tk(out)
    assert kq["trang_thai"] == "DUOC_TRINH" and N.ma_thoat_trinh_ky(kq) == 0
    assert kq["viec_cua_nguoi"][0]["vai"] == "IRB" and any("sổ khoá chưa khởi tạo" in x for x in kq["trung_thuc"])
    assert "ĐƯỢC TRÌNH" in N.in_trinh_ky(ST, kq)


@pytest.mark.parametrize("sua,can", [
    ({"nguyen_tac": XANH + [{"ma": "NTC-G2-6", "ten": "b", "mau": "⚪", "ly_do": "chưa có phép đo", "tieu_chi": []}]},
     "chưa đo được"),
    ({"nguyen_tac": [dict(XANH[0], mau="🔴", ly_do="CHẶN: G2-AUTO-03")]}, "ĐỎ"),
    ({"hoi_dong_treo": {"trang_thai": "HỎNG"}}, "hội đồng"),
    ({"ket_luan": "AGENT_CON_VIEC", "agent_con_viec": [{"id": "G2-AUTO-05", "viec": "sinh lại hồ sơ"}]}, "hệ còn việc"),
    ({"ket_luan": "CHO_CONG_TRUOC", "cho_cong_truoc": [{"id": "G2:tien-de-G1", "viec": "G1 chưa PASS"}]}, "tiền đề"),
    ({"ket_luan": "CHUA_PHAN_CONG"}, "chưa gán"),
])
def test_trinh_ky_chan_khi_he_con_viec(out, sua, can):
    kq = _tk(out, **sua)
    assert kq["trang_thai"] == "CHUA_DUOC_TRINH" and N.ma_thoat_trinh_ky(kq) == 3
    assert any(can in x for x in kq["ly_do_chan"]), kq["ly_do_chan"]


def test_trinh_ky_khong_do_duoc_va_da_xac_nhan(out):
    kq = _tk(out, ket_luan="KHONG_DO_DUOC")
    assert kq["trang_thai"] == "KHONG_DO_DUOC" and N.ma_thoat_trinh_ky(kq) == 2
    assert _tk(out, ket_luan="DAT_TIEU_CHI")["trang_thai"] == "DA_XAC_NHAN"


def test_trinh_ky_chat_luong_chua_danh_gia_cheo_chi_neu_khong_chan(out):
    kq = _tk(out, chat_luong_chua_bao_dam=["G2-T3"])
    assert kq["trang_thai"] == "DUOC_TRINH" and any("G2-T3" in x for x in kq["trung_thuc"])


def test_trinh_ky_chan_khi_vet_hong(out):
    q = Q.thu_muc_qms(ST, out.parent.parent)
    V.ghi_su_kien(q, "GHI_CHU", "DE_TAI", TN, "một")
    sua = V.tep_so(q).read_text(encoding="utf-8").replace("một", "hai")
    V.tep_so(q).write_text(sua, encoding="utf-8", newline="\n")
    assert any("vết kiểm toán HỎNG" in x for x in _tk(out)["ly_do_chan"])


def _capa(q, muc_do, cong):
    return C.mo(q, {"muc_do": muc_do, "loai_van_de": "VD-07",
                    "nguon_phat_hien": {"loai": "chot_may", "tham_chieu": "x"},
                    "pham_vi": {"loai": "de_tai", "study": ST, "cong": cong},
                    "van_de": {"mo_ta": "lỗi", "can_cu": [{"loai": "tieu_chi", "gia_tri": "G1-AUTO-01"}]}},
                TN, study=ST)["ma"]


def test_trinh_ky_capa_mo_o_cong_nay_hoac_truoc_thi_chan(out):
    q = Q.thu_muc_qms(ST, out.parent.parent)
    _capa(q, "nho", ["G1"])
    _capa(q, "chinh", ["G5"])
    assert _tk(out)["trang_thai"] == "DUOC_TRINH"  # CAPA nhỏ, hoặc ở cổng SAU ⇒ không chặn
    ma = _capa(q, "chinh", ["G1"])
    kq = _tk(out)
    assert kq["trang_thai"] == "CHUA_DUOC_TRINH" and any(ma in x for x in kq["ly_do_chan"])


# ───────────────────────────────────────────────────────────────── dạy agent
def test_khoi_tai_lieu_agent_du_ma_va_lenh(d):
    for g in Q.CONG:
        k = N.khoi_tai_lieu_agent(g, d)
        assert all(n["ma"] in k for n in d["cong"][g])
        assert f"trinh-ky --study <mã> --cong {g}" in k and "NTC-XN" in k


def test_cli_kiem_phu_xanh(capsys):
    assert N.main(["kiem-phu"]) == 0
    assert "62 nguyên tắc riêng" in capsys.readouterr().out


def test_cli_kiem_phu_do_khi_noi_dung_doi_sau_duyet(monkeypatch, capsys):
    monkeypatch.setattr(N, "BAM_DA_DUYET", "0" * 64)
    assert N.main(["kiem-phu"]) == 1
    assert "cần bác sĩ duyệt lại" in capsys.readouterr().out


def test_rollup_chi_co_tieu_chi_dieu_kien_ma_khong_phat_la_chua_do():
    kq = N.cham_nguyen_tac([{"ma": "NTC-G1-6", "ten": "w", "tieu_chi": ["G1-AUTO-02e"]}], [], True)
    assert kq[0]["mau"] == "⚪"


def test_trinh_ky_chan_khi_so_khoa_sua_tay(out):
    import so_khoa as K

    q = Q.thu_muc_qms(ST, out.parent.parent)
    q.mkdir(parents=True, exist_ok=True)
    K.tep_so(q).write_text(json.dumps({"schema": "so_khoa/v1", "cong": {}}), encoding="utf-8", newline="\n")
    assert any(x.startswith("sổ khoá:") for x in _tk(out)["ly_do_chan"])


# ───────────────────────────────────────────────────────────────── quyền quyết định của bác sĩ (30/11/2026)
LOI_BS = "Tôi cho qua G2 dù NTC-G2-6 chưa đo, sẽ bổ sung sau"
O_XAM = XANH + [{"ma": "NTC-G2-6", "ten": "b", "mau": "⚪", "ly_do": "chưa có phép đo", "tieu_chi": []}]


def test_cho_qua_ghi_nguyen_van_va_gan_dung_bo_ly_do(out):
    tr = dict(TRACH_XONG)
    kq = N.trinh_ky(ST, "G2", out, trach=tr, nguyen_tac=O_XAM)
    assert kq["trang_thai"] == "CHUA_DUOC_TRINH" and "QUYỀN CỦA BÁC SĨ" in N.in_trinh_ky(ST, kq)
    with pytest.raises(ValueError, match="NGUYÊN VĂN"):
        N.cho_qua(ST, "G2", out, "BS-01", "  ", kq=kq)
    kq2 = N.cho_qua(ST, "G2", out, "BS-01", LOI_BS, kq=kq)
    assert kq2["trang_thai"] == "BAC_SI_CHO_QUA" and N.ma_thoat_trinh_ky(kq2) == 0
    sk = V.doc(Q.thu_muc_qms(ST, out.parent.parent))[-1]
    assert sk["loai"] == "QUYET_DINH_BAC_SI" and sk["ly_do"] == LOI_BS and sk["tac_nhan"]["vai"] == "bac_si"
    # trình lại với cùng bộ lý do ⇒ vẫn là quyết định của bác sĩ, lý do chặn vẫn được nêu
    kq3 = N.trinh_ky(ST, "G2", out, trach=tr, nguyen_tac=O_XAM)
    assert kq3["trang_thai"] == "BAC_SI_CHO_QUA" and kq3["ly_do_chan"]
    assert kq3["quyet_dinh_bac_si"]["loi_bac_si"] == LOI_BS
    # lý do chặn ĐỔI ⇒ quyết định cũ không còn áp
    kq4 = N.trinh_ky(ST, "G2", out, trach=dict(tr, hoi_dong_treo={"trang_thai": "HỎNG"}), nguyen_tac=O_XAM)
    assert kq4["trang_thai"] == "CHUA_DUOC_TRINH" and any("quyết lại" in x for x in kq4["trung_thuc"])


def test_cho_qua_tu_choi_khi_cong_khong_chan(out):
    kq = _tk(out)
    with pytest.raises(ValueError, match="không có gì để cho qua"):
        N.cho_qua(ST, "G2", out, "BS-01", LOI_BS, kq=kq)


def test_thong_bao_chi_cong_dang_chan(out, monkeypatch):
    import buoc_dang_mo as B

    monkeypatch.setattr(B, "phan_tich", lambda st, o: {"cong": [
        {"gate": "G0", "vi_tri": "DA_KHOA"}, {"gate": "G1", "vi_tri": "DA_KHOA"}, {"gate": "G2", "vi_tri": "CHO_KY"},
        {"gate": "G3", "vi_tri": "CHO_KY"}, {"gate": "G4", "vi_tri": "CHUA_TOI_LUOT"}]})
    ket = {"G0": "DA_XAC_NHAN", "G1": "CHUA_DUOC_TRINH", "G2": "CHUA_DUOC_TRINH", "G3": "DUOC_TRINH",
           "G4": "CHUA_DUOC_TRINH"}
    monkeypatch.setattr(N, "trinh_ky",
                        lambda st, g, o: {"trang_thai": ket[g], "ly_do_chan": ["x"] if ket[g] != "DUOC_TRINH" else []})
    tb = N.thong_bao(ST, out)
    # G1 đã khoá mà nay bị chặn ⇒ báo (đánh dấu da_khoa); G4 chưa tới lượt ⇒ không báo; G0/G3 không chặn ⇒ không báo
    assert [(x["gate"], x["da_khoa"]) for x in tb] == [("G1", True), ("G2", False)]


def test_bo_sinh_tai_lieu_idempotent_tren_ban_sao(tmp_path):
    """Sinh hai lần liên tiếp trên bản sao thư mục agent ⇒ lần hai không đổi gì (mọi khối, kể cả NGUYEN-TAC/QMS)."""
    import shutil

    import sinh_tai_lieu_trach_nhiem as SG

    goc = ROOT / ".claude" / "agents"
    ban = tmp_path / "agents"
    shutil.copytree(goc, ban)
    for p, _cu, moi in SG.ke_hoach(ban):
        p.write_text(moi, encoding="utf-8", newline="\n")
    lech = [p.name for p, cu, moi in SG.ke_hoach(ban) if cu != moi]
    assert lech == []
    for ten, dau in ((SG.GIAM_KHAO, SG.DAU_GIAM_KHAO_NT), (SG.DIEU_PHOI_TONG, SG.DAU_QMS)):
        van = (ban / f"{ten}.md").read_text(encoding="utf-8")
        assert van.count(dau[0]) == 1 and van.count(dau[1]) == 1, ten
    for g in ("G0", "G6", "G10"):
        van = (ban / f"dieu-phoi-{g.lower()}.md").read_text(encoding="utf-8")
        assert van.count(SG.DAU_NGUYEN_TAC[1]) == 1, g
        assert "QUYỀN QUYẾT ĐỊNH" in van or "quyền quyết định" in van.lower(), g


def test_cli_thong_bao_json_cho_hom_viec(monkeypatch, capsys):
    """Hòm việc repo gốc đọc `thong-bao --json`: mã 3 + danh sách khi có cổng chặn, mã 0 + [] khi không."""
    monkeypatch.setattr(N, "thong_bao", lambda st, o: [{"study": st, "gate": "G2", "vi_tri": "CHO_KY",
                                                       "trang_thai": "CHUA_DUOC_TRINH", "ly_do_chan": ["x"],
                                                       "da_khoa": False}])
    assert N.main(["thong-bao", "--study", ST, "--json"]) == 3
    ra = json.loads(capsys.readouterr().out)
    assert [(x["study"], x["gate"]) for x in ra] == [(ST, "G2")]
    monkeypatch.setattr(N, "thong_bao", lambda st, o: [])
    assert N.main(["thong-bao", "--study", ST, "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []
