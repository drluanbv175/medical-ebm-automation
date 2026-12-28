"""Cách gán dữ liệu thiếu đi từ kế hoạch phân tích tới bản thảo (29/12/2026): đặc tả G6 nhận `cach_gan`, đối chiếu hai
chiều với câu của SAP §6, chuyển đúng cho bộ máy; bản thảo G7 nói đúng cách đã chạy. Phép gán ở
`test_gan_theo_loai_bien_20261229.py`. Dữ liệu và kế hoạch đều giả; không PII."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
pytest.importorskip("numpy")
pytest.importorskip("pandas")
import chay_sap_g6 as CS6  # noqa: E402
import gan_theo_loai_bien as GTL  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import test_g7_phan_tich_chinh_sai_lech_20261123 as TG7  # noqa: E402
import test_hop_dong_sap_20261123 as HDT  # noqa: E402

LOAI = GTL.THEO_LOAI_BIEN
CAU_LOAI = ("gán đa trị bằng phương trình nối tiếp, m = 20; biến liên tục gán bằng so khớp trung bình dự đoán, biến "
            "hai mức "
            "gán bằng hồi quy logistic, biến định danh nhiều mức gán bằng hồi quy đa danh")


def _sap(cau: str) -> dict:
    return {"noi_dung": {"du_lieu_thieu": {"chien_luoc": cau, "phuong_phap": "mi", "m": 20, "phan_tich_chinh": "mi"}}}


def _pt(ma: str = "MT1", **ts) -> dict:
    return {"id": ma, "vai": "chinh", "tham_so": {"outcome": "y", "group": "g", "n_imputations": 20, **ts}}


# ───────────────────────────── đặc tả nhận khai báo mới ─────────────────────────────
def test_gia_tri_hop_le_va_thanh_co_cua_bo_may():
    for v in GTL.CACH_GAN:
        assert CS6._kiem_gia_tri("cach_gan", CS6.THAM_SO["cach_gan"][1], v) == []
    assert "phải thuộc" in CS6._kiem_gia_tri("cach_gan", CS6.THAM_SO["cach_gan"][1], "logistic")[0]
    ds = CS6.doi_so_run_stats(_pt(cach_gan=LOAI))
    assert ds[ds.index("--cach-gan") + 1] == LOAI


def test_cach_gan_khong_kem_gan_da_tri_la_loi():
    assert any("cach_gan" in x for x in CS6._kiem_tham_so_di_cung({"cach_gan": LOAI}))
    assert any("cach_gan" in x for x in CS6._kiem_tham_so_di_cung({"cach_gan": LOAI, "n_imputations": 0}))
    assert CS6._kiem_tham_so_di_cung({"cach_gan": LOAI, "n_imputations": 20}) == []


def test_quy_tac_chon_mo_hinh_giu_nguyen_cach_gan():
    """Quy tắc bớt tham số của SAP đổi bộ hiệp biến chứ không đổi cách gán."""
    import test_quy_tac_sap_nhe_20261223 as Q

    ts, _ = P.quy_tac_epv(Q._df_chon(), {**Q.TS, "cach_gan": LOAI}, Q.Q)
    assert ts["cach_gan"] == LOAI


# ───────────────────────────── câu của SAP ─────────────────────────────
@pytest.mark.parametrize("cau, co", [
    (CAU_LOAI, True),
    ("MICE, m = 20, hồi quy logistic cho biến hai mức và đa danh cho biến định danh", True),
    ("mice (logreg cho biến nhị phân, polyreg cho biến định danh, pmm cho biến liên tục)", True),
    ("Biến nhị phân được gán theo mô hình logistic", True),
    ("Multiple Imputation (MI, m=20, method=pmm)", False),
    ("gán đa trị m = 20, so khớp trung bình dự đoán cho mọi biến", False),
    ("gán đa trị m = 20 bằng so khớp; không dùng hồi quy logistic cho biến hai mức", False),
    ("gán đa trị m = 20; người thiếu và người đủ dữ liệu được so bằng hồi quy logistic", False),
    ("", False),
])
def test_doc_cau_sap_ve_cach_gan(cau, co):
    assert CS6.gan_theo_loai_sap(_sap(cau)) is co


def test_lech_hai_chieu_deu_la_loi():
    assert CS6.kiem_cach_gan_sap([_pt(cach_gan=LOAI)], _sap(CAU_LOAI)) == []
    assert CS6.kiem_cach_gan_sap([_pt()], _sap("m = 20, method = pmm")) == []
    for khong_khai in ({}, {"cach_gan": GTL.PMM}):
        loi = CS6.kiem_cach_gan_sap([_pt(**khong_khai)], _sap(CAU_LOAI))
        assert len(loi) == 1 and "chưa khai cach_gan = theo_loai_bien" in loi[0]
    loi = CS6.kiem_cach_gan_sap([_pt(cach_gan=LOAI)], _sap("m = 20, method = pmm"))
    assert len(loi) == 1 and "SAP §6 không định gán theo loại biến" in loi[0]


def test_moi_phan_tich_co_gan_deu_phai_khai_ke_ca_phan_tich_bo_sung():
    """Độ nhạy và phân tích bổ sung cũng gán, nên cũng phải khai; phân tích không gán thì không bị đòi."""
    thu_tu = {"loai_bo_sung": "thu_tu", "cau_hinh": {"outcome": "y", "x": "g", "mi": 20}}
    ds = [_pt("DN1"), _pt("DN2", n_imputations=0), {"id": "TT", "vai": "phu", "tham_so": thu_tu},
          {"id": "TT0", "vai": "phu", "tham_so": {**thu_tu, "cau_hinh": {"outcome": "y", "x": "g"}}}]
    assert [x.split(":")[0] for x in CS6.kiem_cach_gan_sap(ds, _sap(CAU_LOAI))] == ["DN1", "TT"]
    ds[2]["tham_so"]["cau_hinh"]["cach_gan"] = LOAI
    assert [x.split(":")[0] for x in CS6.kiem_cach_gan_sap(ds, _sap(CAU_LOAI))] == ["DN1"]


def test_lenh_kiem_dac_ta_bat_lech_cach_gan(tmp_path):
    """Phép kiểm nằm trong lệnh `kiem` mà mọi lượt chạy phải qua, đọc câu SAP qua hợp đồng máy đọc."""
    d = HDT._thu_muc(tmp_path, HDT._sap(cl6=f"Phân tích chính là {CAU_LOAI}"))
    assert HD.ghi(HDT.MA, d)[0] == 0
    chinh = HDT._CHINH
    loi = CS6.kiem_dac_ta(d, HDT._dac_ta(d, chinh))["loi"]
    assert any("chưa khai cach_gan" in x for x in loi), loi
    du = {**chinh, "tham_so": {**chinh["tham_so"], "cach_gan": LOAI}}
    assert not any("cach_gan" in x for x in CS6.kiem_dac_ta(d, HDT._dac_ta(d, du))["loi"])


# ───────────────────────────── cấu hình hồi quy thứ tự ─────────────────────────────
def test_cau_hinh_hoi_quy_thu_tu_kiem_cach_gan():
    ch = {"outcome": "y", "x": "g", "covariates": ["k"], "cum": "c", "bien_the": "thuong", "mi": 20}
    assert P.kiem_cau_hinh("thu_tu", {**ch, "cach_gan": LOAI}) == P.kiem_cau_hinh("thu_tu", ch) == []
    assert any("cach_gan: phải thuộc" in x for x in P.kiem_cau_hinh("thu_tu", {**ch, "cach_gan": "polr"}))
    khong_mi = {k: v for k, v in ch.items() if k != "mi"} | {"cach_gan": LOAI}
    assert any("chỉ dùng kèm mi" in x for x in P.kiem_cau_hinh("thu_tu", khong_mi))


# ───────────────────────────── bản thảo nói đúng cách đã chạy ─────────────────────────────
MI_LOAI = {"cach_gan": LOAI, "cach_gan_tung_bien": {"ppi": GTL.LOGISTIC, "phan_do": GTL.DA_DANH, "tuoi": GTL.SO_KHOP},
           "gan_bang": {"r": "4.6.2", "mice": "3.19.0", "nnet": "7.3.21"}, "tang_cuong": {"ppi": 0, "phan_do": 7},
           "tong_lan_gan": 200}


def _muc_3(**them) -> str:
    tt = TG7._tom_tat_mi()
    tt["multiple_imputation"].update(them)
    k = G7.dung_ket_qua_tu_g6(TG7._g6(tt), dac_ta_chinh=TG7.DT_MI, sap=TG7.SAP_POISSON)
    assert k["da_dung"], k.get("ly_do")
    return "\n".join(k["s3"])


def test_ban_thao_neu_cach_gan_tung_bien():
    """Mã cột đứng trong ngoặc: bản nộp thay mã bằng nhãn, không có ngoặc thì ra «biến hai mức dùng corticoid toàn thân
    bằng hồi quy logistic» (chạy trọn một đề tài giả ngày 29/12/2026)."""
    s3 = _muc_3(**MI_LOAI)
    assert ("Giá trị thiếu được gán theo loại biến: biến hai mức (`ppi`) bằng hồi quy logistic; biến định danh từ ba "
            "mức (`phan_do`) bằng hồi quy logistic đa danh; biến còn lại (`tuoi`) bằng so khớp trung bình dự đoán "
            + G7.NHAN_DOI_CHIEU_G6) in s3
    dong = next(x for x in s3.splitlines() if "dữ liệu tăng cường" in x)  # 20 bộ × 10 vòng = 200 lần gán
    assert f"`phan_do` 7/200 lần gán {G7.NHAN_DOI_CHIEU_G6}" in dong and "`ppi`" not in dong  # chỉ nêu biến phải dùng


def test_cau_phan_mem_neu_goi_gan_mot_lan_o_phan_phuong_phap(tmp_path):
    """Phép gán có khi chỉ nằm ở phân tích phụ: tìm qua mọi phân tích đã chạy. Gán bằng Python như trước ⇒ câu cũ."""
    def ghi(ten, nd):
        (tmp_path / ten).write_text(json.dumps(nd), encoding="utf-8", newline="\n")

    def chi_muc(trang_thai):
        ghi(G7.TEP_SAP_KET_QUA_G6, {"phan_mem": {"python": "3.12.1", "goi": {"numpy": "2.4.6"}},
                                    "phan_tich": [{"gate": "G6", "trang_thai": "DA_CHAY"},
                                                  {"gate": "G6_MT2", "trang_thai": trang_thai}]})

    cu = "Python 3.12.1 (numpy 2.4.6)"
    chi_muc("DA_CHAY")
    ghi("G6_analysis_summary.json", {"n_total": 10})
    ghi("G6_MT2_analysis_summary.json", {"multiple_imputation": {"n_imputations": 20}})
    assert G7.phan_mem_da_chay_g7(tmp_path) == cu
    ghi("G6_MT2_analysis_summary.json", {"multiple_imputation": MI_LOAI})
    assert G7.phan_mem_da_chay_g7(tmp_path) == cu + (
        "; gán đa trị chạy bằng gói mice 3.19.0 của R 4.6.2, mỗi lần gán khớp lại mô hình trên một mẫu bootstrap mới")
    chi_muc("LOI")  # tệp của lượt trước còn nằm đó nhưng lượt này hỏng ⇒ không nói là đã chạy
    assert G7.phan_mem_da_chay_g7(tmp_path) == cu
    assert "mice" not in _muc_3(**MI_LOAI)  # phần Kết quả không lặp lại ở từng bảng


def test_ban_thao_khong_them_cau_khi_khong_khai_cach_gan():
    s3 = _muc_3()
    assert "theo loại biến" not in s3 and "tăng cường" not in s3 and "Gán đa trị (G6): m = 20" in s3
    assert "tăng cường" not in _muc_3(**{**MI_LOAI, "tang_cuong": {"ppi": 0, "phan_do": 0}})


def test_ban_thao_hoi_quy_thu_tu_neu_cach_gan():
    x = {"uoc_luong": 1.5, "ci_95": [1.1, 2.0], "p": 0.01}
    bs = {"bien_the": "thuong", "n": 100, "so_cum": 5, "x": {"g": x},
          "mi": {"so_lan_gan": 20, "n": 120, "so_dong_co_thieu": 20, "x": {"g": x}, "tang_cuong": []}}
    tt = {"dac_ta_phan_tich": {"cau_hinh": {"outcome": "y", "x": "g", "covariates": ["k"], "cum": "c"}}}
    truoc = "\n".join(G7._khoi_bs_thu_tu(bs, tt, "G6"))
    assert "Gán đa trị 20 lần" in truoc and "theo loại biến" not in truoc
    bs["mi"]["cach_gan_tung_bien"] = {"g": GTL.LOGISTIC, "k": GTL.DA_DANH}
    bs["mi"]["tang_cuong"] = {"g": 0, "k": 3}  # lượt hồi quy thứ tự không ghi tổng số lần ⇒ chỉ nêu số lần
    sau = "\n".join(G7._khoi_bs_thu_tu(bs, tt, "G6"))
    assert "biến hai mức (`g`) bằng hồi quy logistic; biến định danh từ ba mức (`k`)" in sau and "`k` 3 lần gán" in sau
