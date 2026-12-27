"""Ma trận 8 nguyên tắc — nhóm I, đợt phủ ô trống (01/12/2026).

Đo sống 01/12/2026: C1a và BTM mỗi đề tài còn 64/144 ô không có phép đo nào. Mỗi phép đo mới có ca DƯƠNG và ca ÂM trên
fixture tự dựng, ngoại tuyến (dùng lại đề cương/study_meta mẫu của bộ test ma trận gốc). Chốt thêm: phép đo không có đối
tượng thì KHÔNG tạo kết quả (không xanh giả); tiêu chí cổng PASS «nhờ MIỄN TRỪ» là ⚪; phép đo riêng tư không in giá trị
định danh bắt được."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import so_doc_de_cuong as SD  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402
import test_tam_nguyen_tac_de_cuong_20261122 as G  # noqa: E402

DE_CUONG = G.DE_CUONG
MA = G.MA


@pytest.fixture(autouse=True)
def _sach():
    T._DEM_KQ.clear()
    yield
    T._DEM_KQ.clear()


def _ctx(tmp_path: Path, md: str = DE_CUONG, meta: dict | None = None) -> T.NguCanh:
    return G._ctx(tmp_path, md, meta if meta is not None else G._meta())


def _o(ds, phan: str, nt: str, ma: str):
    return [k for k in ds if k.phan == phan and k.nguyen_tac == nt and k.ma == ma]


def test_dang_ky_va_vi_tri_dong_bo():
    ma = {m for m, _ in T.PHEP_DO_MOI}
    for moi in ("TN-TON-10", "TN-TON-11", "TN-KQ-06", "TN-KQ-07", "TN-TL-02", "TN-QC-09", "TN-QC-10"):
        assert moi in ma and moi in T.VI_TRI_PHEP_DO_MOI
    for k in ("G1-AUTO-02c", "G1-AUTO-04", "G3-AUTO-18", "G3-AUTO-19", "G2-AUTO-06b"):
        p, nt, ly = T.ANH_XA_CONG[k]
        assert p in T.PHAN and nt in T.NT and ly


# ───────────────────────────────────────── TN-TON-10 — riêng tư theo phần
def test_ton_10_sach_la_xanh(tmp_path):
    ds = T.tn_ton_10(_ctx(tmp_path))
    o = _o(ds, "datvande", "ton_trong", "TN-TON-10")
    assert o and o[0].trang_thai == T.XANH


def test_ton_10_bat_sdt_khong_in_gia_tri(tmp_path):
    md = DE_CUONG.replace("Thời gian chờ liên quan với hài lòng [1].",
                          "Thời gian chờ liên quan với hài lòng [1]. Liên hệ người bệnh 0912 345 678.")
    o = _o(T.tn_ton_10(_ctx(tmp_path, md)), "datvande", "ton_trong", "TN-TON-10")
    assert o and o[0].trang_thai == T.DO
    assert "SĐT_VN" in o[0].chi_tiet[0] and "345" not in " ".join(o[0].chi_tiet)


@pytest.mark.parametrize("dinh_vi", ["doi:10.1108/EJM-02-2019-0189", "https://doi.org/10.1108/EJM-02-2019-0189",
                                     "PMID: 0912345678", "ISBN 0-912-345-678",
                                     "sha256 a0912345678b" + "c1" * 26])
def test_ton_10_dinh_vi_thu_muc_khong_phai_so_dien_thoai(tmp_path, dinh_vi):
    # 01/12/2026: DOI ở ngưỡng PLS-SEM của kế hoạch phân tích bị nhận là SĐT (lane gia-lap cross_sectional_pls_sem)
    md = DE_CUONG.replace("Hồi quy logistic thứ tự.",
                          f"Hồi quy logistic thứ tự. Shmueli G. Eur J Mark. 2019. {dinh_vi}.")
    o = _o(T.tn_ton_10(_ctx(tmp_path, md)), "sap", "ton_trong", "TN-TON-10")
    assert o and o[0].trang_thai == T.XANH, o and o[0].chi_tiet


def test_ton_10_so_dien_thoai_canh_dinh_vi_van_bi_bat(tmp_path):
    md = DE_CUONG.replace("Hồi quy logistic thứ tự.",
                          "Hồi quy logistic thứ tự. doi:10.1108/EJM-02-2019-0189. Gọi 0912 345 678 để hỏi.")
    o = _o(T.tn_ton_10(_ctx(tmp_path, md)), "sap", "ton_trong", "TN-TON-10")
    assert o and o[0].trang_thai == T.DO and "SĐT_VN" in o[0].chi_tiet[0]


def test_ton_10_khong_quet_phan_co_dinh_danh_hop_le(tmp_path):
    md = DE_CUONG.replace("1. Tác giả A. Tiêu đề. Tạp chí. 2026. PMID: 11111111.",
                          "1. Tác giả A. Tiêu đề. Tạp chí. 2026. doi:10.1037/0033-2909.88.3")
    ds = T.tn_ton_10(_ctx(tmp_path, md))
    assert not [k for k in ds if k.phan in ("tltk", "daoduc", "phobien", "tiendo")]


# ───────────────────────────────────────── TN-TON-11 — bộ biến tối thiểu hoá
def _bo_bien(tmp_path: Path, ten: list[str], dinh_danh: str = "") -> None:
    import ma_tran_muc_tieu_bien as MT

    d = tmp_path / "exports" / MA
    dong = ["Variable / Field Name,Form Name,Field Type,Field Label,Identifier?"]
    dong += [f"{t},f,text,{t},{dinh_danh if i == 0 else ''}" for i, t in enumerate(ten)]
    (d / MT.TEP_BO_BIEN).write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")


_MD_BIEN = DE_CUONG.replace("## 2.5. Cỡ mẫu và phương pháp chọn mẫu",
                            "## 2.4. Biến số nghiên cứu\n\nBảng biến ở phụ lục.\n\n"
                            "## 2.5. Cỡ mẫu và phương pháp chọn mẫu")


def test_ton_11_khong_bien_dinh_danh_la_xanh(tmp_path):
    ctx = _ctx(tmp_path, _MD_BIEN)
    _bo_bien(tmp_path, ["record_id", "tuoi", "gioitinh"])
    k = T.tn_ton_11(ctx)
    assert k is not None and k.trang_thai == T.XANH


@pytest.mark.parametrize("ten, dd", [(["record_id", "ho_ten", "tuoi"], ""), (["record_id", "ma_xyz"], "y")])
def test_ton_11_bien_dinh_danh_khong_tach_la_do(tmp_path, ten, dd):
    ctx = _ctx(tmp_path, _MD_BIEN.replace("Lưu trên máy chủ", "Lưu trên máy chủ"))
    _bo_bien(tmp_path, ten, dd)
    k = T.tn_ton_11(ctx)
    # fixture gốc không nêu «tách riêng/giả danh» ở quản trị dữ liệu/đạo đức
    assert k is not None and k.trang_thai == T.DO


def test_ton_11_bien_dinh_danh_co_tach_rieng_la_xanh(tmp_path):
    md = _MD_BIEN.replace("Nguy cơ tối thiểu.", "Nguy cơ tối thiểu. Họ tên lưu riêng, bảng nối mã do thư ký giữ.")
    ctx = _ctx(tmp_path, md)
    _bo_bien(tmp_path, ["record_id", "ho_ten"])
    assert T.tn_ton_11(ctx).trang_thai == T.XANH


def test_ton_11_chua_dung_bo_bien_la_chua_do_va_vang_phan_la_none(tmp_path):
    assert T.tn_ton_11(_ctx(tmp_path, _MD_BIEN)).trang_thai == T.CHUA_DO
    T._DEM_KQ.clear()
    assert T.tn_ton_11(_ctx(tmp_path / "b")) is None  # đề cương không có phần biến số


# ───────────────────────────────────────── TN-KQ-06/07 — khách quan của tóm tắt và mục tiêu
_MD_TOM = DE_CUONG.replace("# ĐẶT VẤN ĐỀ", "# TÓM TẮT\n\nNghiên cứu cắt ngang trên 1.000 người bệnh.\n\n# ĐẶT VẤN ĐỀ")


def test_kq_06_tom_tat_trung_tinh_xanh_khai_quat_do(tmp_path):
    assert T.tn_kq_06(_ctx(tmp_path, _MD_TOM)).trang_thai == T.XANH
    T._DEM_KQ.clear()
    md = _MD_TOM.replace("trên 1.000 người bệnh.", "trên 1.000 người bệnh; đa số người bệnh hài lòng.")
    k = T.tn_kq_06(_ctx(tmp_path / "b", md))
    assert k.trang_thai == T.DO and "đa số" in k.chi_tiet[0]


def test_kq_06_khai_quat_co_nguon_khong_loi_va_khong_tom_tat_la_none(tmp_path):
    md = _MD_TOM.replace("trên 1.000 người bệnh.", "trên 1.000 người bệnh; đa số người bệnh hài lòng [1].")
    assert T.tn_kq_06(_ctx(tmp_path, md)).trang_thai == T.XANH
    T._DEM_KQ.clear()
    # khối bìa «# ĐỀ CƯƠNG NGHIÊN CỨU» thuộc phần tóm tắt ⇒ bỏ cả khối mới là đề cương không có phần tóm tắt
    khong_tom = DE_CUONG.replace("# ĐỀ CƯƠNG NGHIÊN CỨU\n\nPhiên bản đề cương: 1.0, ngày 22/11/2026\n\n", "")
    assert T.tn_kq_06(_ctx(tmp_path / "b", khong_tom)) is None


@pytest.mark.parametrize("muc_tieu, mong", [("1. Mô tả tỷ lệ hài lòng.", T.XANH),
                                             ("1. Chứng minh thời gian chờ làm giảm hài lòng.", T.DO),
                                             ("1. Khẳng định hiệu quả của quy trình mới.", T.DO)])
def test_kq_07_muc_tieu_trung_tinh(tmp_path, muc_tieu, mong):
    md = DE_CUONG.replace("1. Mô tả tỷ lệ hài lòng.", muc_tieu)
    assert T.tn_kq_07(_ctx(tmp_path, md)).trang_thai == mong


# ───────────────────────────────────────── TN-TL-02 — trích dẫn tra lại được
def test_tl_02_trich_co_dinh_vi_xanh(tmp_path):
    o = _o(T.tn_tl_02(_ctx(tmp_path)), "datvande", "tai_lap", "TN-TL-02")
    assert o and o[0].trang_thai == T.XANH


def test_tl_02_trich_vang_muc_hoac_khong_dinh_vi_la_do(tmp_path):
    md = DE_CUONG.replace("hài lòng [1].", "hài lòng [1, 2].")
    o = _o(T.tn_tl_02(_ctx(tmp_path, md)), "datvande", "tai_lap", "TN-TL-02")
    assert o[0].trang_thai == T.DO and "mục 2" in o[0].chi_tiet[0]
    T._DEM_KQ.clear()
    md2 = DE_CUONG.replace("1. Tác giả A. Tiêu đề. Tạp chí. 2026. PMID: 11111111.", "1. Tác giả A. Tiêu đề.")
    o2 = _o(T.tn_tl_02(_ctx(tmp_path / "b", md2)), "datvande", "tai_lap", "TN-TL-02")
    assert o2[0].trang_thai == T.DO and "không có định vị" in o2[0].chi_tiet[0]


@pytest.mark.parametrize("muc", ["1. Bộ Y tế. Quyết định số 56/QĐ-BYT ngày 08/01/2024 ban hành hướng dẫn.",
                                 "1. Lwanga SK. Sample size. Geneva: World Health Organization; 1991.",
                                 "1. Tác giả A. Tiêu đề. https://example.org/a"])
def test_tl_02_nguon_khong_pmid_van_co_dinh_vi(tmp_path, muc):
    md = DE_CUONG.replace("1. Tác giả A. Tiêu đề. Tạp chí. 2026. PMID: 11111111.", muc)
    o = _o(T.tn_tl_02(_ctx(tmp_path, md)), "datvande", "tai_lap", "TN-TL-02")
    assert o[0].trang_thai == T.XANH


def test_tl_02_chi_phan_khang_dinh_va_phan_khong_trich_khong_tao_ket_qua(tmp_path):
    md = DE_CUONG.replace("- Người bệnh từ đủ 18 tuổi.", "- Người bệnh từ đủ 18 tuổi [1].")
    ds = T.tn_tl_02(_ctx(tmp_path, md))
    assert {k.phan for k in ds} <= set(T._PHAN_KHANG_DINH)
    assert not [k for k in ds if k.phan in ("doituong", "muctieu")]  # đối tượng không thuộc nhóm; mục tiêu không trích


# ───────────────────────────────────────── TN-QC-09 — sổ đọc cho phần thuần văn bản
def _ghi_so(ctx: T.NguCanh, ket_qua: str, chi_phan: str | None = None) -> None:
    dv = SD.tach_don_vi(ctx.md, ctx.out_dir)
    bg = {x.ma: {"ma": x.ma, "bam": x.bam, "ket_qua": ket_qua, "can_cu": "đọc thử", "vai": "agent"} for x in dv
          if chi_phan is None or ctx.phan_cua_dong(x.dong) == chi_phan}
    SD.tep_so(ctx.out_dir, ctx.study).write_text(json.dumps({"schema": SD.SCHEMA, "study": ctx.study, "ban_ghi": bg,
                                                            "lich_su": []}, ensure_ascii=False), encoding="utf-8",
                                                  newline="\n")


def test_qc_09_chua_doc_chua_do_doc_du_xanh_can_sua_do(tmp_path):
    ctx = _ctx(tmp_path)
    o = _o(T.tn_qc_09(ctx), "datvande", "kiem_soat_cl", "TN-QC-09")
    assert o and o[0].trang_thai == T.CHUA_DO
    _ghi_so(ctx, "dat", "datvande")
    o = _o(T.tn_qc_09(ctx), "datvande", "kiem_soat_cl", "TN-QC-09")
    assert o[0].trang_thai == T.XANH
    _ghi_so(ctx, "sua", "datvande")
    assert _o(T.tn_qc_09(ctx), "datvande", "kiem_soat_cl", "TN-QC-09")[0].trang_thai == T.DO


def test_qc_09_sua_sau_khi_doc_la_chua_do(tmp_path):
    ctx = _ctx(tmp_path)
    _ghi_so(ctx, "dat", "datvande")
    T._DEM_KQ.clear()
    md = DE_CUONG.replace("Thời gian chờ liên quan với hài lòng [1].", "Thời gian chờ có liên quan với hài lòng [1].")
    (ctx.out_dir / f"DE_CUONG_NOP_HOI_DONG_{MA}.md").write_text(md, encoding="utf-8", newline="\n")
    ctx2 = T.NguCanh(ctx.out_dir, MA)
    assert _o(T.tn_qc_09(ctx2), "datvande", "kiem_soat_cl", "TN-QC-09")[0].trang_thai == T.CHUA_DO


def test_qc_09_khong_ap_cho_phan_quy_trinh(tmp_path):
    assert not [k for k in T.tn_qc_09(_ctx(tmp_path)) if k.phan not in T._PHAN_THUAN_VAN_BAN]


# ───────────────────────────────────────── TN-QC-10 — sổ rủi ro theo khâu
def _meta_rr(rr: list) -> dict:
    m = G._meta()
    m["gate_params"]["G1"]["risk_register"] = rr
    return m


_RR_DU = {"xac_suat": "Trung bình", "tac_dong": "Cao", "giam_thieu": "Tập huấn", "capa": "Bổ sung người",
          "chu_nhan": "Thư ký"}


def test_qc_10_rui_ro_dung_khau_du_truong_la_xanh(tmp_path):
    ctx = _ctx(tmp_path, meta=_meta_rr([{"id": "R1", "loai": "Tuyển mẫu", "rui_ro": "Tỷ lệ từ chối cao", **_RR_DU}]))
    o = _o(T.tn_qc_10(ctx), "doituong", "kiem_soat_cl", "TN-QC-10")
    assert o and o[0].trang_thai == T.XANH
    assert _o(T.tn_qc_10(ctx), "comau", "kiem_soat_cl", "TN-QC-10")[0].trang_thai == T.XANH


def test_qc_10_thieu_capa_la_do_khong_co_rui_ro_khau_la_chua_do(tmp_path):
    thieu = {**_RR_DU, "capa": ""}
    ctx = _ctx(tmp_path, meta=_meta_rr([{"id": "R1", "loai": "Tuyển mẫu", "rui_ro": "Từ chối", **thieu}]))
    ds = T.tn_qc_10(ctx)
    assert _o(ds, "doituong", "kiem_soat_cl", "TN-QC-10")[0].trang_thai == T.DO
    assert _o(ds, "daoduc", "kiem_soat_cl", "TN-QC-10")[0].trang_thai == T.CHUA_DO


def test_qc_10_chua_khai_so_rui_ro_la_chua_do(tmp_path):
    ctx = _ctx(tmp_path, meta=_meta_rr([]))
    assert all(k.trang_thai == T.CHUA_DO for k in T.tn_qc_10(ctx))


# ───────────────────────────────────────── tiêu chí cổng PASS «nhờ MIỄN TRỪ» ⇒ ⚪
def test_tieu_chi_cong_pass_nho_mien_tru_khong_xanh(tmp_path, monkeypatch):
    ctx = _ctx(tmp_path)
    for g in ("G0", "G1", "G2", "G3", "G4", "G5"):
        (ctx.out_dir / f"{g}_checkpoint.json").write_text("{}", encoding="utf-8", newline="\n")

    def gia(g):
        tc = [{"id": k, "status": "PASS", "label": k, "evidence": "đạt"} for k in T.ANH_XA_CONG if k.startswith(g)]
        for c in tc:
            if c["id"] == "G3-AUTO-19":
                c["evidence"] = "MIỄN TRỪ (đã ký trước mốc) — VẪN THIẾU: mục tiêu 2"
        return {"bao_cao": {"automatic_criteria": tc}}

    monkeypatch.setattr(ctx, "cong", gia)
    ds = T.do_cong(ctx)
    k19 = [k for k in ds if k.ma == "G3-AUTO-19"][0]
    assert k19.trang_thai == T.CHUA_DO and "MIỄN TRỪ" in k19.chi_tiet[0]
    assert [k for k in ds if k.ma == "G3-AUTO-18"][0].trang_thai == T.XANH
