"""So sánh NGÀY trong logic REDCap của luật DQ + tham số {{T0}} (02/12/2026).

Vì sao: `nhap_lieu_excel.danh_gia_logic` từng trả SAI cho mọi phép so lớn/nhỏ giữa hai chuỗi không phải số ⇒ luật
«[ngay_trich] < '2026-12-14'» không bao giờ bắn — xanh giả. Nay hai vế là ngày ISO hợp lệ ⇒ so theo thời gian; vế
ngày trống/sai ⇒ «không đánh giá được» (LogicKhongHo ⇒ nơi tiêu thụ báo CHƯA ĐỦ KIỂM), không bao giờ coi là đạt. Luật
CHẶN «ngày trích ≥ T0» của btm-dtd2-ngoai-tru-BVQY175 dùng tham số `'{{T0}}'` — giá trị do PI nhập ở study_meta.json
(irb_approval_date + irb_approved = true); chưa có ⇒ luật chưa chạy được ở mọi hàng (⚪), máy không tự điền.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import hoi_dong_cong as H  # noqa: E402
import nhap_lieu_excel as N  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

BTM = "btm-dtd2-ngoai-tru-BVQY175"
COT_BO_BIEN = ["Variable / Field Name", "Form Name", "Section Header", "Field Type", "Field Label",
               "Choices, Calculations, OR Slider Labels", "Field Note", "Text Validation Type OR Show Slider Number"]
LUAT_T0 = "[ngay_trich] <> '' and [ngay_trich] < '{{T0}}'"


def _dg(bt: str, **dong: str):
    return N.danh_gia_logic(bt, dict(dong))


# ───────────────────────── (a) ngày trước T0 ⇒ bắn ─────────────────────────
@pytest.mark.parametrize("ngay", ["2026-12-13", "2026-01-01", "2025-12-31"])
def test_ngay_truoc_moc_thi_luat_ban(ngay):
    assert _dg("[ngay_trich] < '2026-12-14'", ngay_trich=ngay) is True
    assert _dg("[ngay_trich] <> '' and [ngay_trich] < '2026-12-14'", ngay_trich=ngay) is True
    assert _dg("'2026-12-14' > [ngay_trich]", ngay_trich=ngay) is True


def test_so_sanh_theo_thoi_gian_khong_theo_chu():
    """Hai ngày có thật so theo lịch; hai biến ngày so với nhau; ngày giờ so với ngày giờ."""
    assert _dg("[a] < [b]", a="2026-02-28", b="2026-03-01") is True
    assert _dg("[a] >= [b]", a="2027-01-01", b="2026-12-31") is True
    assert _dg("[a] < '2026-12-14 08:30'", a="2026-12-14 08:29") is True
    assert _dg("[a] <= '2026-12-14 08:30'", a="2026-12-14 08:30:00") is True


# ───────────────────────── (b) bằng/sau T0 ⇒ không bắn ─────────────────────────
@pytest.mark.parametrize("ngay", ["2026-12-14", "2026-12-15", "2027-04-02"])
def test_ngay_bang_hoac_sau_moc_thi_khong_ban(ngay):
    assert _dg("[ngay_trich] < '2026-12-14'", ngay_trich=ngay) is False
    assert _dg("[ngay_trich] <> '' and [ngay_trich] < '2026-12-14'", ngay_trich=ngay) is False
    assert _dg("[ngay_trich] >= '2026-12-14'", ngay_trich=ngay) is True


# ───────────────────────── (c) sai định dạng ⇒ không bao giờ xanh ─────────────────────────
@pytest.mark.parametrize("gia", ["12/12/2026", "2026-02-30", "2026-13-01", "14.12.2026", "46000", "abc", " "])
def test_ve_ngay_sai_dinh_dang_khong_danh_gia_duoc(gia):
    with pytest.raises(N.LogicKhongHo, match="không đánh giá được"):
        _dg("[ngay_trich] < '2026-12-14'", ngay_trich=gia)


def test_ve_trong_khong_co_rao_thi_khong_danh_gia_duoc_co_rao_thi_khong_ban():
    """Thiếu ngày mà luật không rào ô trống ⇒ không đánh giá được; luật rào «<> ''» thì ô trống là KHÔNG bắn (ô trống
    do kiểm câu bắt buộc lo, không phải luật này)."""
    with pytest.raises(N.LogicKhongHo):
        _dg("[ngay_trich] < '2026-12-14'", ngay_trich="")
    assert _dg("[ngay_trich] <> '' and [ngay_trich] < '2026-12-14'", ngay_trich="") is False


def test_moc_sai_hoac_khac_loai_khong_danh_gia_duoc():
    with pytest.raises(N.LogicKhongHo):
        _dg("[a] < '2026-13-01'", a="2026-12-01")       # mốc không có thật
    with pytest.raises(N.LogicKhongHo):
        _dg("[a] < '2026-12-14 08:00'", a="2026-12-14")  # ngày so với ngày giờ: không đoán
    with pytest.raises(N.LogicKhongHo):
        _dg("[a] > [b]", a="2026-12-14", b="")
    with pytest.raises(N.LogicKhongHo):
        _dg("[a] < '15/12/2026'", a="14/12/2026")       # cả hai vế trông như ngày nhưng không ISO: không so chữ


def test_logic_ba_tri_khong_nuot_cung_khong_che_vo():
    """Vế không đánh giá được lan theo Kleene: sai «and» = sai; đúng «or» = đúng; còn lại ⇒ không đánh giá được."""
    assert _dg("[x] = '2' and [d] < '2026-12-14'", x="1", d="sai") is False
    assert _dg("[x] = '1' or [d] < '2026-12-14'", x="1", d="sai") is True
    assert _dg("([x] = '1' or [d] < '2026-12-14') and [y] = '0'", x="2", d="2026-12-01", y="0") is True
    with pytest.raises(N.LogicKhongHo):
        _dg("[x] = '1' and [d] < '2026-12-14'", x="1", d="sai")
    with pytest.raises(N.LogicKhongHo):
        _dg("[x] = '2' or [d] < '2026-12-14'", x="1", d="sai")


def test_doc_ngay():
    assert N.doc_ngay("2026-12-14") == ("ngay", N.date(2026, 12, 14))
    assert N.doc_ngay("2026-12-14 08:30")[0] == "ngay_gio"
    assert N.doc_ngay("2026-02-29") is None and N.doc_ngay("14/12/2026") is None and N.doc_ngay(None) is None


# ───────────────────────── (d) hành vi số/chuỗi cũ không đổi ─────────────────────────
@pytest.mark.parametrize("bt,dong,kq", [
    ("[a] > 5", {"a": "7"}, True),
    ("[a] <= 5", {"a": "5"}, True),
    ("[a] + [b] > 2", {"a": "1", "b": "2"}, True),
    ("[a] + [b] <> 5", {"a": "", "b": "1"}, True),     # NaN <> 5
    ("[a] + [b] = 5", {"a": "", "b": "1"}, False),
    ("[a] > 2", {"a": ""}, False),                     # ô trống so lớn/nhỏ: REDCap cho sai (không phải ngày)
    ("[a] > 2", {"a": "abc"}, False),
    ("[a] < 'abd'", {"a": "abc"}, False),              # hai chuỗi chữ: sai như cũ
    ("[a] = '2026-12-14'", {"a": "2026-12-14"}, True),  # so bằng ngày vẫn là so chuỗi
    ("[a] <> ''", {"a": "2026-12-14"}, True),
    ("[a] = ''", {"a": ""}, True),
    ("[z] = 10", {"z": "1_0"}, False),
])
def test_hanh_vi_so_va_chuoi_cu_khong_doi(bt, dong, kq):
    assert N.danh_gia_logic(bt, dong) is kq


def test_tinh_calc_dieu_kien_ngay_sai_khong_doan():
    assert N.tinh_calc("if([d] < '2026-12-14', 1, 0)", {"d": "2026-12-01"}) == "1"
    with pytest.raises(N.LogicKhongHo):
        N.tinh_calc("if([d] < '2026-12-14', 1, 0)", {"d": "01/12/2026"})


# ───────────────────────── tham số {{T0}} ─────────────────────────
def _meta(d: Path, **kv) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    p = d / "study_meta.json"
    p.write_text(json.dumps(kv, ensure_ascii=False), encoding="utf-8", newline="\n")
    return p


def _luat(d: Path, bt: str = LUAT_T0) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    p = d / "_luat-dq.csv"
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["ma_luat", "muc_do", "mo_ta", "bieu_thuc_redcap", "nguon"])
        w.writerow(["DQ01", "chan", "ngày trích trước T0", bt, "thử"])
    return p


@pytest.mark.parametrize("meta", [
    {},
    {"irb_approved": False, "irb_approval_date": "2026-12-14"},  # ngày dự kiến trước khi duyệt: KHÔNG dùng
    {"irb_approved": True},
    {"irb_approved": True, "irb_approval_date": "14/12/2026"},
    {"irb_approved": True, "irb_approval_date": "2026-02-30"},
    {"irb_approved": "true", "irb_approval_date": "2026-12-14"},  # chuỗi không phải true thật
])
def test_t0_chua_co_gia_tri_that(tmp_path, meta):
    v, ly_do = N.tham_so_dq(_meta(tmp_path, **meta))["T0"]
    assert v is None and "chưa có giá trị thật" in ly_do and "irb_approval_date" in ly_do


def test_t0_co_gia_tri_thi_thay_vao_bieu_thuc(tmp_path):
    _meta(tmp_path, irb_approved=True, irb_approval_date="2026-12-14")
    luat = N.doc_luat_dq(_luat(tmp_path))
    assert luat[0]["bieu_thuc_redcap"] == "[ngay_trich] <> '' and [ngay_trich] < '2026-12-14'"
    assert "khong_ho" not in luat[0]
    assert N.danh_gia_logic(luat[0]["bieu_thuc_redcap"], {"ngay_trich": "2026-12-13"}) is True
    assert N.danh_gia_logic(luat[0]["bieu_thuc_redcap"], {"ngay_trich": "2026-12-14"}) is False


def _g2(d: Path, **kv) -> None:
    (d / "G2_checkpoint.json").write_text(json.dumps(kv), encoding="utf-8", newline="\n")


@pytest.mark.parametrize("meta,g2,mong", [
    ({}, {"g2_status": "LOCKED", "g2_approval_date": "2027-01-04"}, "2027-01-04"),  # đã nhập khi ký G2: không gõ lại
    ({}, {"g2_status": "PENDING", "g2_approval_date": "2027-01-04"}, None),  # G2 chưa khoá: ngày chưa có hiệu lực
    ({}, {"g2_status": "LOCKED", "g2_approval_date": "04/01/2027"}, None),
    ({"irb_approved": True, "irb_approval_date": "2027-01-04"}, {"g2_status": "LOCKED",
                                                                 "g2_approval_date": "2027-01-04"}, "2027-01-04"),
    ({"irb_approved": False, "irb_approval_date": "2026-12-14"}, {"g2_status": "LOCKED",
                                                                  "g2_approval_date": "2027-01-04"}, "2027-01-04")])
def test_t0_lay_tu_g2_da_khoa(tmp_path, meta, g2, mong):
    _g2(tmp_path, **g2)
    assert N.tham_so_dq(_meta(tmp_path, **meta))["T0"][0] == mong


def test_t0_hai_noi_ghi_khac_nhau_thi_khong_chon_ho(tmp_path):
    _g2(tmp_path, g2_status="LOCKED", g2_approval_date="2027-01-04")
    v, ly = N.tham_so_dq(_meta(tmp_path, irb_approved=True, irb_approval_date="2027-01-05"))["T0"]
    assert v is None and "2027-01-04" in ly and "2027-01-05" in ly


def test_t0_vang_thi_luat_mang_khong_ho_va_giu_bieu_thuc(tmp_path):
    luat = N.doc_luat_dq(_luat(tmp_path))
    assert luat[0]["bieu_thuc_redcap"] == LUAT_T0 and "chưa có giá trị thật" in luat[0]["khong_ho"]


def test_tham_so_la_thi_khong_ho(tmp_path):
    _meta(tmp_path, irb_approved=True, irb_approval_date="2026-12-14")
    luat = N.doc_luat_dq(_luat(tmp_path, "[ngay_trich] < '{{T9}}'"))
    assert "không có trong danh mục" in luat[0]["khong_ho"]


def _bang_mot_cot(gia: dict[str, str]) -> N.Bang:
    cot = [N.Cot(ten="id", truong="id", form="f", kieu="id"),
           N.Cot(ten="ngay_trich", truong="ngay_trich", form="f", kieu="ngay", kiem_tra="date_dmy")]
    hang = {k: {"id": k, "ngay_trich": v} for k, v in gia.items()}
    return N.Bang(cot, hang, {k: {} for k in gia}, {k: {"f"} for k in gia}, [], {}, {}, [c.ten for c in cot])


def test_kiem_gia_tri_t0_vang_thi_chua_du_kiem_moi_hang(tmp_path):
    bang = _bang_mot_cot({"P1": "2026-12-01", "P2": "2027-01-05"})
    N.kiem_gia_tri(bang, N.doc_luat_dq(_luat(tmp_path)))
    cb = [x for x in bang.phat_hien if x.ma == "luat_dq_khong_danh_gia_duoc"]
    assert len(cb) == 1 and cb[0].muc == N.CANH_BAO and cb[0].chi_tiet.startswith("2/2 hàng")
    assert "{{T0}} chưa có giá trị thật" in cb[0].chi_tiet  # đúng lý do — không phải lỗi so ngày lẫn vào
    assert "luat_dq_khong_danh_gia_duoc" in N.CHUA_DU_KIEM  # ⇒ trạng thái CHUA_DU, không bao giờ SACH
    assert not [x for x in bang.phat_hien if x.ma == "luat_DQ01"]


def test_kiem_gia_tri_t0_co_thi_bat_ngay_truoc_t0(tmp_path):
    _meta(tmp_path, irb_approved=True, irb_approval_date="2026-12-14")
    bang = _bang_mot_cot({"P1": "2026-12-01", "P2": "2026-12-14", "P3": "2027-01-05"})
    N.kiem_gia_tri(bang, N.doc_luat_dq(_luat(tmp_path)))
    assert [(x.ma, x.ma_nc, x.muc) for x in bang.phat_hien if x.ma == "luat_DQ01"] == [("luat_DQ01", "P1", N.TRUY_VAN)]
    assert not [x for x in bang.phat_hien if x.ma == "luat_dq_khong_danh_gia_duoc"]


# ───────────────────────── chốt tĩnh: hội đồng G3 + TN-QC-05 ─────────────────────────
def _rows() -> list:
    return [["ngay_trich", "f", "", "text", "Ngày trích", "", "", "date_dmy"]]


@pytest.mark.parametrize("bt,mau", [
    ("[ngay_trich] < '{{T9}}'", "không có trong danh mục"),
    ("[ngay_trich] < {{T0}}", "phải nằm trong nháy đơn"),
    ("[ngay_trich] < '{T0}'", "ngoặc nhọn lẻ"),
])
def test_hoi_dong_bat_tham_so_sai(tmp_path, bt, mau):
    _luat(tmp_path, bt)
    loi = H._kiem_luat_dq(tmp_path, _rows())
    assert any(mau in x for x in loi), loi


def test_hoi_dong_nhan_tham_so_dung(tmp_path):
    _luat(tmp_path)
    assert H._kiem_luat_dq(tmp_path, _rows()) == []


def test_tn_qc_05_t0_vang_thi_chua_do_co_thi_xanh(tmp_path):
    d = tmp_path / "de_tai"
    _luat(d)
    with (d / "_bo-bien-rieng.csv").open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([COT_BO_BIEN, *_rows()])
    kq = T.tn_qc_05(T.NguCanh(study="thu", out_dir=d))
    assert kq.trang_thai == T.CHUA_DO and "chưa có giá trị thật" in " ".join(kq.chi_tiet)
    _meta(d, irb_approved=True, irb_approval_date="2026-12-14")
    assert T.tn_qc_05(T.NguCanh(study="thu", out_dir=d)).trang_thai == T.XANH


# ───────────────────────── luật THẬT của BTM ─────────────────────────
def test_luat_that_btm_chan_ngay_trich_truoc_t0():
    d = DTM.ho_so_that(BTM, "_luat-dq.csv", "_bo-bien-rieng.csv")
    ds = list(csv.DictReader((d / "_luat-dq.csv").open(encoding="utf-8-sig", newline="")))
    t0 = [r for r in ds if "{{T0}}" in r["bieu_thuc_redcap"]]
    assert len(t0) == 1 and t0[0]["muc_do"] == "chan" and "[ngay_trich]" in t0[0]["bieu_thuc_redcap"]
    rows = list(csv.reader((d / "_bo-bien-rieng.csv").open(encoding="utf-8", newline="")))[1:]
    assert H._kiem_luat_dq(d, rows) == []
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    luat = {r["ma_luat"]: r for r in N.doc_luat_dq(d / "_luat-dq.csv")}
    if not (meta.get("irb_approved") is True and meta.get("irb_approval_date")):
        # T0 chưa có (đo 02/12/2026: Hội đồng chưa duyệt) ⇒ luật chưa chạy được — ⚪, KHÔNG xanh
        assert "chưa có giá trị thật" in luat[t0[0]["ma_luat"]]["khong_ho"]
        assert T.tn_qc_05(T.NguCanh(study=BTM, out_dir=d)).trang_thai == T.CHUA_DO
    else:  # PI đã nhập T0 ⇒ luật chạy thật, bắt ngày trích sớm hơn T0
        bt = luat[t0[0]["ma_luat"]]["bieu_thuc_redcap"]
        assert "{{" not in bt and N.danh_gia_logic(bt, {"ngay_trich": "2000-01-01"}) is True
