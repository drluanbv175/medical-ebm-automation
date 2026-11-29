"""K20 nhóm H — cột Đạo đức và Tôn trọng đối tượng theo từng phần đề cương (29/11/2026).

Fixture tự dựng, ngoại tuyến, dùng lại đề cương/study_meta mẫu của bộ test K20 gốc. Mỗi phép đo mới có ca DƯƠNG và ca
ÂM; phép đo Phụ lục 11 có một ca đi ĐÚNG đường trích sống `ho_so_hdd_bvqy175.trich_du_kien` (không giả lập bản trích).
Sổ lý lịch cá nhân luôn bị thay bằng {} để test không đọc dữ liệu cá nhân thật."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import ho_so_hdd_bvqy175 as H  # noqa: E402
import ho_so_nguon_chung as HSC  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402
import test_tam_nguyen_tac_de_cuong_20261122 as G  # noqa: E402

DE_CUONG = G.DE_CUONG
MA = G.MA


@pytest.fixture(autouse=True)
def _co_lap(monkeypatch):
    monkeypatch.setattr(HSC, "doc_so", lambda *a, **k: {})
    T._DEM_KQ.clear()
    yield
    T._DEM_KQ.clear()


def _meta(muc_pl11: dict | None = None, **sua) -> dict:
    m = G._meta(**{k: v for k, v in sua.items() if not k.startswith("G3__")})
    for k, v in sua.items():
        if k.startswith("G3__"):
            m["gate_params"].setdefault("G3", {})[k.split("__", 1)[1]] = v
    if muc_pl11 is not None:
        m["ho_so_don_vi"] = {"hdd": {"phu_luc_11": {"muc": muc_pl11}}}
    return m


def _ctx(tmp_path: Path, md: str = DE_CUONG, meta: dict | None = None) -> T.NguCanh:
    return G._ctx(tmp_path, md, meta if meta is not None else _meta())


def _gia_pl11(monkeypatch, muc: dict | None, ly: str = "") -> None:
    """Thay bản trích Phụ lục 11 (dùng cho phép đo không nhằm kiểm đường trích)."""
    monkeypatch.setattr(T, "_muc_pl11", lambda ctx: (muc, ly))


def _o(ds, phan: str, nt: str):
    return [k for k in ds if k.phan == phan and k.nguyen_tac == nt]


# ───────────────────────────────────────── TN-DD-03 / TN-TON-07 — Phụ lục 11 theo phần
def test_anh_xa_pl11_hop_le():
    da_gan: list[str] = []
    for p, nt, ds, ly in T.ANH_XA_PL11:
        assert p in T.PHAN and nt in T.NT and nt in T._MA_PL11, (p, nt)
        assert ds and ly.strip()
        for k in ds:
            assert k in H.MUC_PHU_LUC_11, k
        da_gan += ds
    assert len(da_gan) == len(set(da_gan)), "một mục Phụ lục 11 chỉ gắn vào một ô"


def test_pl11_trich_song_xanh_do_va_khong_chan_k20(tmp_path):
    # Khối hồ sơ điền mọi mục; mục lấy từ nguồn chung (1c, 6f, 6f_i_*, 7c) không suy được từ fixture ⇒ [CẦN BỔ SUNG].
    meta = _meta({k: f"Nội dung mục {k}" for k in H.MUC_PHU_LUC_11})
    ds = T.tn_pl11(_ctx(tmp_path, meta=meta))
    assert len(ds) == len(T.ANH_XA_PL11)
    doi_tuong = _o(ds, "doituong", "dao_duc")[0]
    assert doi_tuong.trang_thai == T.XANH and doi_tuong.ma == "TN-DD-03"
    assert _o(ds, "doituong", "ton_trong")[0].ma == "TN-TON-07"
    muc_tieu = _o(ds, "muctieu", "dao_duc")[0]
    assert muc_tieu.trang_thai == T.DO and "1c" in muc_tieu.chi_tiet[0] and muc_tieu.nguon_k is True
    assert _o(ds, "tiendo", "dao_duc")[0].trang_thai == T.DO
    assert _o(ds, "quantri_dulieu", "dao_duc")[0].trang_thai == T.DO
    assert _o(ds, "quantri_dulieu", "ton_trong")[0].trang_thai == T.XANH
    # Mục trống đã bị `ho_so_hdd_bvqy175.py kiem` chặn ở khâu sinh hồ sơ ⇒ K20 không chặn nhân đôi.
    out = tmp_path / "exports" / MA
    assert not [x for x in T.loi_k20(out, MA, []) if "TN-DD-03" in x or "TN-TON-07" in x]


def test_pl11_muc_khoi_rieng_trong_la_do(tmp_path):
    muc = {k: f"Nội dung mục {k}" for k in H.MUC_PHU_LUC_11}
    muc["4a"] = "[CẦN BÁC SĨ ĐIỀN]"
    ds = T.tn_pl11(_ctx(tmp_path, meta=_meta(muc)))
    o = _o(ds, "doituong", "dao_duc")[0]
    assert o.trang_thai == T.DO and o.chi_tiet[0].startswith("mục Phụ lục 11 trống") and "4a" in o.chi_tiet[0]


def test_pl11_khong_ho_so_hdd_la_chua_do(tmp_path):
    ds = T.tn_pl11(_ctx(tmp_path))
    assert ds and all(k.trang_thai == T.CHUA_DO for k in ds)
    assert "ho_so_don_vi.hdd" in ds[0].chi_tiet[0]


def test_pl11_thu_muc_ho_so_hdd_du_de_ap_dung(tmp_path, monkeypatch):
    ctx = _ctx(tmp_path)
    (ctx.out_dir / "ho_so_hdd").mkdir()
    goi: list[str] = []
    monkeypatch.setattr(H, "trich_du_kien", lambda root, s: (goi.append(s), ({"phu_luc_11": {"muc": {}}}, []))[1])
    ds = T.tn_pl11(ctx)
    assert goi == [MA] and all(k.trang_thai == T.DO for k in ds)


def test_pl11_khong_nguoi_tham_gia_la_khong_ap_dung(tmp_path):
    meta = _meta({k: "x" for k in H.MUC_PHU_LUC_11}, G1__design="sr_ma")
    assert all(k.trang_thai == T.KAD for k in T.tn_pl11(_ctx(tmp_path, meta=meta)))


def test_pl11_trich_hong_khong_bao_gio_xanh(tmp_path, monkeypatch):
    def hong(root, s):
        raise RuntimeError("bản trích hỏng")
    monkeypatch.setattr(H, "trich_du_kien", hong)
    ds = T.tn_pl11(_ctx(tmp_path, meta=_meta({"1a": "x"})))
    assert all(k.trang_thai == T.CHUA_DO for k in ds) and "bản trích hỏng" in ds[0].chi_tiet[0]


# ───────────────────────────────────────── TN-DD-04 — FINER «đạo đức»
@pytest.mark.parametrize("gia_tri, mong", [
    ("ĐẠT — hồi cứu, rủi ro tối thiểu", T.XANH), ("KHÔNG ĐẠT — nguy cơ không biện minh được", T.DO),
    ("ĐẠT có điều kiện — còn việc mở", T.CHUA_DO), (None, T.CHUA_DO), ("[CẦN CHỦ NHIỆM CHỐT]", T.CHUA_DO)])
def test_tn_dd_04_finer_dao_duc(tmp_path, gia_tri, mong):
    k = T.tn_dd_04(_ctx(tmp_path, meta=_meta(G0__finer_ethical=gia_tri)))
    assert (k.phan, k.nguyen_tac, k.trang_thai) == ("cauhoi", "dao_duc", mong)


def test_truc_tong_dao_duc_khong_dem_finer_hai_lan(tmp_path):
    ctx = _ctx(tmp_path)
    nguon = [x["nguon"] for x in T._ngoai_ma_tran(ctx, "dao_duc")]
    assert "G0.finer_ethical" not in nguon  # FINER «đạo đức» đã vào ma trận (TN-DD-04, cột Đạo đức)


# ───────────────────────────────────────── TN-DD-05 — mục 4a ↔ cỡ mẫu G3
@pytest.mark.parametrize("n, muc_4a, mong", [
    (1000, "Dự kiến 1.000 người bệnh khám theo yêu cầu", T.XANH),
    (1000, "Dự kiến 10.000 lượt khám", T.DO),
    (1000, "Dự kiến 21.000 lượt khám", T.DO),  # «1.000» nằm trong «21.000» — phải chặn chữ số đứng trước
    (1000, "Dự kiến 900 người bệnh", T.DO),
    (385, "385 hồ sơ bệnh án", T.XANH),
    (385, "3850 hồ sơ", T.DO),
    (1000, "[CẦN BỔ SUNG]", T.CHUA_DO),
])
def test_tn_dd_05_muc_4a_dung_co_mau(tmp_path, monkeypatch, n, muc_4a, mong):
    _gia_pl11(monkeypatch, {"4a": muc_4a})
    k = T.tn_dd_05(_ctx(tmp_path, meta=_meta(G3__confirmed_n=n)))
    assert (k.phan, k.nguyen_tac, k.trang_thai) == ("comau", "dao_duc", mong)
    if mong == T.DO:
        assert k.nguon_k is False  # đối chiếu nguồn chung ghép cả meta.co_mau_du_kien nên không bắt được lệch này


def test_tn_dd_05_thieu_du_kien_la_chua_do(tmp_path, monkeypatch):
    _gia_pl11(monkeypatch, None, "không có hồ sơ")
    assert T.tn_dd_05(_ctx(tmp_path / "a", meta=_meta(G3__confirmed_n=1000))).trang_thai == T.CHUA_DO
    _gia_pl11(monkeypatch, {"4a": "1.000 người"})
    assert T.tn_dd_05(_ctx(tmp_path / "b")).trang_thai == T.CHUA_DO  # chưa có cỡ mẫu G3
    assert T.tn_dd_05(_ctx(tmp_path / "c", meta=_meta(G1__design="sr_ma"))).trang_thai == T.KAD


# ───────────────────────────────────────── TN-DD-06 — căn cứ đạo đức hiện hành, đúng điều
_TLTK_DUNG = ("2. World Medical Association. Declaration of Helsinki, 75th WMA General Assembly, Helsinki, "
              "October 2024. JAMA. 2025. PMID: 39425955.\n3. Bộ Y tế. Thông tư 43/2024/TT-BYT. 2024.")


def _md_tltk(them_tltk: str = "", them_dao_duc: str = "") -> str:
    md = DE_CUONG.replace("1. Tác giả A. Tiêu đề. Tạp chí. 2026. PMID: 11111111.",
                          "1. Tác giả A. Tiêu đề. Tạp chí. 2026. PMID: 11111111.\n" + them_tltk)
    return md.replace("Nguy cơ tối thiểu.", "Nguy cơ tối thiểu.\n\n" + them_dao_duc) if them_dao_duc else md


def test_tn_dd_06_xanh_khi_dan_ban_hien_hanh(tmp_path):
    k = T.tn_dd_06(_ctx(tmp_path, md=_md_tltk(_TLTK_DUNG)))
    assert (k.phan, k.nguyen_tac, k.trang_thai) == ("tltk", "dao_duc", T.XANH)


def test_tn_dd_06_do_khi_can_cu_mien_sai_dieu(tmp_path):
    sai = "Đề nghị miễn lấy phiếu đồng ý theo Tuyên bố Helsinki đoạn 29 và Thông tư 43/2024/TT-BYT."
    k = T.tn_dd_06(_ctx(tmp_path / "a", md=_md_tltk(_TLTK_DUNG, sai)))
    assert k.trang_thai == T.DO and "đoạn 29" in k.chi_tiet[0]
    sai2 = "Đề nghị miễn đồng thuận theo Thông tư 43/2024/TT-BYT, Điều 15."
    assert T.tn_dd_06(_ctx(tmp_path / "b", md=_md_tltk(_TLTK_DUNG, sai2))).trang_thai == T.DO
    # Cùng chuỗi «43/2024 … Điều 15» nhưng NGOÀI dòng nói về miễn đồng thuận ⇒ không phải căn cứ miễn sai.
    khac = "Hồ sơ trình Hội đồng theo Thông tư 43/2024/TT-BYT, Điều 15."
    assert T.tn_dd_06(_ctx(tmp_path / "c", md=_md_tltk(_TLTK_DUNG, khac))).trang_thai == T.XANH


def test_tn_dd_06_helsinki_ban_cu_la_do_thieu_la_chua_do(tmp_path):
    cu = ("2. World Medical Association. Declaration of Helsinki. JAMA. 2013. PMID: 24141714.\n"
          "3. Thông tư 43/2024/TT-BYT.")
    assert T.tn_dd_06(_ctx(tmp_path / "a", md=_md_tltk(cu))).trang_thai == T.DO
    k = T.tn_dd_06(_ctx(tmp_path / "b"))
    assert k.trang_thai == T.CHUA_DO and "Helsinki 2024" in k.chi_tiet[0] and "43/2024" in k.chi_tiet[0]
    assert T.tn_dd_06(_ctx(tmp_path / "c", meta=_meta(G1__design="sr_ma"))).trang_thai == T.KAD


# ───────────────────────────────────────── TN-TON-08 — căn cứ bảo vệ dữ liệu cá nhân
def test_tn_ton_08(tmp_path):
    dung = "4. Quốc hội. Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15. 2025."
    k = T.tn_ton_08(_ctx(tmp_path / "a", md=_md_tltk(dung)))
    assert (k.phan, k.nguyen_tac, k.trang_thai) == ("tltk", "ton_trong", T.XANH)
    sai = "Hồ sơ lưu 10 năm theo Thông tư 38/2018/TT-BYT."
    k = T.tn_ton_08(_ctx(tmp_path / "b", md=_md_tltk(dung, sai)))
    assert k.trang_thai == T.DO and "38/2018/TT-BYT" in k.chi_tiet[0]
    assert T.tn_ton_08(_ctx(tmp_path / "c")).trang_thai == T.CHUA_DO


# ───────────────────────────────────────── TN-DD-07 — công bố cả kết quả âm tính (phép đo CÓ MẶT)
@pytest.mark.parametrize("cau, mong", [
    ("Kết quả được công bố bất kể kết quả có ý nghĩa thống kê hay không.", T.XANH),
    ("Báo cáo đầy đủ mọi kết cục, cả kết quả bất lợi.", T.XANH),
    ("Ghi nhận cả kết quả xét nghiệm của người bệnh.", T.CHUA_DO),
    ("Kết quả được báo cáo tại hội nghị khoa học của bệnh viện.", T.CHUA_DO),
])
def test_tn_dd_07_xanh_hoac_trang_khong_bao_gio_do(tmp_path, cau, mong):
    k = T.tn_dd_07(_ctx(tmp_path, md=_md_tltk(them_dao_duc=cau)))
    assert (k.phan, k.nguyen_tac, k.trang_thai) == ("phobien", "dao_duc", mong)


# ───────────────────────────────────────── TN-TON-09 — quy tắc công bố nhóm nhỏ đã cam kết có trong SAP
_CAM_KET = "Kết quả chỉ công bố dưới dạng số liệu tổng hợp, không công bố nhóm có dưới 5 người."


def _md_sap(cau_sap: str, cam_ket: str = _CAM_KET) -> str:
    md = _md_tltk(them_dao_duc=cam_ket) if cam_ket else DE_CUONG
    return md.replace("Hồi quy logistic thứ tự.", "Hồi quy logistic thứ tự. " + cau_sap)


@pytest.mark.parametrize("cau_sap, mong", [
    ("Trong mọi bảng công bố, ô có dưới 5 người được gộp với mức liền kề.", T.XANH),
    ("Nhóm dưới năm người không trình bày số đếm riêng.", T.XANH),
    ("Gộp các mức có dưới 5 người vào nhóm khác trước khi lập bảng.", T.XANH),
    ("Tỷ lệ thiếu dự kiến dưới 5%; điền khuyết đa lần, gộp kết quả theo quy tắc Rubin.", T.DO),
    ("Biến có tỷ lệ thiếu dưới 5% được gộp vào phân tích trường hợp đủ.", T.DO),  # «dưới 5%» không phải nhóm < 5
    ("Mức của G1 có dưới 20 quan sát được gộp với mức liền kề.", T.DO),
    ("", T.DO),
])
def test_tn_ton_09_sap_thuc_thi_cam_ket(tmp_path, cau_sap, mong):
    k = T.tn_ton_09(_ctx(tmp_path, md=_md_sap(cau_sap)))
    assert (k.phan, k.nguyen_tac, k.trang_thai) == ("sap", "ton_trong", mong)
    if mong == T.DO:
        assert k.nguon_k is False and "dưới 5" in k.chi_tiet[0]


def test_tn_ton_09_cam_ket_lay_tu_phu_luc_11(tmp_path, monkeypatch):
    _gia_pl11(monkeypatch, {"6f_ii_kiem_soat": "Chỉ công bố số liệu tổng hợp, nhóm dưới 3 người được gộp."})
    assert T.tn_ton_09(_ctx(tmp_path / "a", md=_md_sap("", cam_ket=""))).trang_thai == T.DO
    md = _md_sap("Ô có dưới 3 người được gộp.", cam_ket="")
    assert T.tn_ton_09(_ctx(tmp_path / "b", md=md)).trang_thai == T.XANH


def test_tn_ton_09_khong_nguong_la_chua_do(tmp_path):
    assert T.tn_ton_09(_ctx(tmp_path / "a", md=_md_sap("", cam_ket=""))).trang_thai == T.CHUA_DO
    assert T.tn_ton_09(_ctx(tmp_path / "b", meta=_meta(G1__design="sr_ma"))).trang_thai == T.KAD


def test_k20_chan_tn_ton_09(tmp_path):
    G._de_tai(tmp_path, _md_sap(""), _meta())
    out = tmp_path / "exports" / MA
    loi = T.loi_k20(out, MA, [])
    assert any("TN-TON-09" in x and "Kế hoạch phân tích" in x for x in loi), loi


# ───────────────────────────────────────── bảng ánh xạ
def test_bang_anh_xa_in_tung_o_phu_luc_11():
    bang = T.bang_anh_xa()
    pl11 = [r for r in bang if r["phep_do"] in ("TN-DD-03", "TN-TON-07")]
    assert len(pl11) == len(T.ANH_XA_PL11)
    assert all(r["ten"].startswith("Phụ lục 11 mục") and r["ly_do"] != "xem docstring hàm" for r in pl11)
    ma_moi = {r["phep_do"] for r in bang}
    assert {"TN-DD-04", "TN-DD-05", "TN-DD-06", "TN-DD-07", "TN-TON-08", "TN-TON-09"} <= ma_moi


def test_moi_phep_do_moi_co_vi_tri():
    for ma, _ in T.PHEP_DO_MOI:
        assert ma in T.VI_TRI_PHEP_DO_MOI, ma
    assert json.dumps(T.VI_TRI_PHEP_DO_MOI, ensure_ascii=False)
