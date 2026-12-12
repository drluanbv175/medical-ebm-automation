"""QC-HDKH-4.2 (bác sĩ 12/12/2026: «HĐKH: coi luật G2 (c) là căn cứ hợp lệ và làm QC-4.2») — sửa nguyên nhân gốc của
lượt hiệu chuẩn 4.1 không đạt đo báo nhầm (0,75, n=4): mục sai duy nhất là ghế đạo đức áp luật hệ «RANH GIỚI DỮ LIỆU —
ĐƠN VỊ CÓ ĐẶC THÙ TỔ CHỨC» yêu cầu (c) nhưng chỉ ghi «Nguyên tắc: Tính đạo đức»; trọng tài không có doctrine nên phán
«chuẩn không đòi».

- Thành viên áp luật hệ phải dẫn đích danh: «luat_ghe» = NGUYÊN VĂN một đoạn của luật; máy đối chiếu với doctrine của
  CHÍNH ghế (bản chụp khoá), không khớp ⇒ bỏ nhãn.
- Khớp ⇒ «luat_he» (đề mục + nguyên văn mục luật) đi kèm nhận xét tới chủ tịch, agent thẩm định và trọng tài; luật hệ
  đã duyệt là căn cứ hợp lệ ngang chuẩn.

Không gọi mạng, không tính phí."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import api_claude_nc as API  # noqa: E402
import hoi_dong_khoa_hoc as H  # noqa: E402

STUDY = "ZZHDKH42"
DE_CUONG = """# ĐẶT VẤN ĐỀ
Tăng huyết áp là bệnh mạn tính phổ biến [1].
## MỤC TIÊU NGHIÊN CỨU
1. Xác định tỷ lệ kiểm soát huyết áp ở người bệnh ngoại trú.
### 2.1.2. Tiêu chuẩn loại trừ
- Người bệnh không đồng ý tham gia.
### 2.6.5. Xử lý và phân tích số liệu
Tỷ lệ được ước lượng kèm khoảng tin cậy 95% theo Wilson.
# CHƯƠNG 3. DỰ KIẾN KẾT QUẢ VÀ BÀN LUẬN
Dự kiến tỷ lệ kiểm soát khoảng 50%.
**Tự nguyện và đồng ý tham gia.** Người bệnh được giải thích đầy đủ trước khi ký.
"""


def _tv(diem=4, phat_hien=None, ket_luan="thong_qua_co_sua"):
    return {"diem": {k: diem for k in H.MUC_PHIEU}, "ly_do_diem": {k: "…" for k in H.MUC_PHIEU},
            "phat_hien": phat_hien or [], "diem_manh": ["mục tiêu rõ"], "ket_luan": ket_luan}


class KhachBatch:
    """Khách Batch giả (cùng khuôn test_hoi_dong_khoa_hoc_20261122): không gọi mạng, không tính phí."""

    def __init__(self, tra):
        self.tra, self.lo, self.yc = tra, {}, {}
        self.messages = SimpleNamespace(batches=self)

    def create(self, requests):
        bid = f"msgbatch_{len(self.lo)}"
        self.lo[bid] = [r["custom_id"] for r in requests]
        for r in requests:
            assert API._CUSTOM_ID.match(r["custom_id"])
            self.yc[r["custom_id"]] = r["params"]
        return SimpleNamespace(id=bid)

    def retrieve(self, bid):
        return SimpleNamespace(processing_status="ended", request_counts=SimpleNamespace(
            processing=0, succeeded=len(self.lo[bid]), errored=0, expired=0, canceled=0))

    def results(self, bid):
        for cid in self.lo[bid]:
            text = json.dumps(self.tra[cid.rsplit("_", 1)[0]], ensure_ascii=False)
            msg = SimpleNamespace(stop_reason="end_turn", stop_details=None, model="claude-opus-5-5",
                                  content=[SimpleNamespace(text=text)],
                                  usage=SimpleNamespace(input_tokens=1000, output_tokens=200))
            yield SimpleNamespace(custom_id=cid, result=SimpleNamespace(type="succeeded", message=msg))


def _goc(tmp_path):
    out = tmp_path / "exports" / STUDY
    out.mkdir(parents=True)
    (out / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md").write_text(DE_CUONG, encoding="utf-8", newline="\n")
    (out / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": "cross_sectional"}}}),
                                         encoding="utf-8", newline="\n")
    return tmp_path


TRA = {"pb1": _tv(), "pb2": _tv(), "uv_tk": _tv(), "uv_dd": _tv(), "uv_tl": _tv(), "uv_ctk": _tv(),
       "ct": {"phan_quyet": [], "gop": [], "nhan_xet_chung": "…", "yeu_cau_chinh_sua": []}}

# Nguyên văn yêu cầu (c) trong doctrine `dao-duc-dang-ky` của bản chụp khoá docs/hoi-dong/DOCTRINE_GHE.json.
LUAT_C = "XÁC NHẬN của đơn vị phụ trách bảo mật/an ninh/chính trị của tổ chức về phạm vi"

DOCTRINE_GIA = "\n".join([
    "## Luật nền",
    "Không bịa số liệu.",
    "### RANH GIỚI THỬ — ĐƠN VỊ ĐẶC THÙ",
    "Kích hoạt khi nghiên cứu ở đơn vị đặc thù tổ chức.",
    "```",
    "# không phải đề mục — chú thích trong khối mã",
    "(c) xác nhận của đơn vị phụ trách bảo mật về phạm vi dữ liệu được phép thu thập",
    "```",
    "## TIÊU CHÍ QUA CỔNG",
    "Đủ tám tài liệu.",
])

PH_LUAT = {"muc_phieu": "4", "muc_do": "goi_y", "dong": 11, "trich": "Người bệnh được giải thích đầy đủ",
           "van_de": "đơn vị có đặc thù tổ chức: hồ sơ phải kèm xác nhận của đơn vị phụ trách bảo mật",
           "chuan": "", "nguyen_tac": "dao_duc", "luat_ghe": LUAT_C, "de_xuat": "thêm mục xác nhận vào checklist"}


# ── tách mục và đối chiếu nguyên văn ────────────────────────────────────────────────────────────────────────────────
def test_muc_doctrine_bo_qua_dong_thang_trong_khoi_ma():
    muc = H.muc_doctrine(DOCTRINE_GIA)
    assert [m[0] for m in muc] == ["Luật nền", "RANH GIỚI THỬ — ĐƠN VỊ ĐẶC THÙ", "TIÊU CHÍ QUA CỔNG"]
    assert "# không phải đề mục" in muc[1][1] and muc[1][1].startswith("### RANH GIỚI THỬ")


def test_tim_luat_ghe_tra_de_muc_va_nguyen_van_muc_chua_doan():
    lh = H.tim_luat_ghe("xác nhận của đơn vị phụ trách bảo mật về phạm vi", {"dao-duc-dang-ky": DOCTRINE_GIA})
    assert lh["agent"] == "dao-duc-dang-ky" and lh["de_muc"] == "RANH GIỚI THỬ — ĐƠN VỊ ĐẶC THÙ"
    assert "Kích hoạt khi nghiên cứu ở đơn vị đặc thù" in lh["nguyen_van"] and "Đủ tám tài liệu" not in lh["nguyen_van"]


def test_tim_luat_ghe_tren_ban_chup_that_ghe_dao_duc():
    lh = H.tim_luat_ghe(LUAT_C, H.doctrine_cua_ghe(H.tac_nhan_cua_ghe("uv_dd")))
    assert lh["de_muc"].startswith("RANH GIỚI DỮ LIỆU — ĐƠN VỊ CÓ ĐẶC THÙ TỔ CHỨC")
    assert "(c) XÁC NHẬN của đơn vị phụ trách bảo mật" in lh["nguyen_van"]
    assert "(a) CHỈ thu thập biến phân loại THÔ" in lh["nguyen_van"]          # cả mục luật, không chỉ đoạn được dẫn


def test_tim_luat_ghe_tu_choi_doan_ngan_dai_dien_dat_va_doctrine_ghe_khac():
    dg = {"dao-duc-dang-ky": DOCTRINE_GIA}
    assert H.tim_luat_ghe("Luật nền", dg) is None                                       # < 20 ký tự
    assert H.tim_luat_ghe("x" * (H.TRICH_LUAT_DAI_NHAT + 1), dg) is None
    assert H.tim_luat_ghe("cần có giấy xác nhận bảo mật của bệnh viện", dg) is None    # diễn đạt lại, không nguyên văn
    # đoạn có thật trong doctrine của GHẾ KHÁC (thống kê) không được gán cho ghế đạo đức
    tk = H.doctrine_cua_ghe(H.tac_nhan_cua_ghe("uv_tk"))
    doan = next(iter(tk.values()))[200:260].strip()
    assert H.tim_luat_ghe(doan, tk) is not None
    assert H.tim_luat_ghe(doan, H.doctrine_cua_ghe(H.tac_nhan_cua_ghe("uv_dd"))) is None


def test_muc_luat_dai_giu_doan_duoc_dan_va_de_muc():
    dai = "## Mục rất dài\n" + "a " * 1500 + "ĐOẠN ĐƯỢC DẪN NẰM CUỐI MỤC LUẬT\n" + "b " * 100
    lh = H.tim_luat_ghe("ĐOẠN ĐƯỢC DẪN NẰM CUỐI MỤC LUẬT", {"x": dai})
    assert "ĐOẠN ĐƯỢC DẪN NẰM CUỐI MỤC LUẬT" in lh["nguyen_van"] and lh["nguyen_van"].startswith("## Mục rất dài")
    assert len(lh["nguyen_van"]) <= H.TRAN_NGUYEN_VAN_LUAT + 40


# ── xác minh thành viên ─────────────────────────────────────────────────────────────────────────────────────────────
def test_luat_ghe_khop_gan_luat_he_va_lam_can_cu_cho_goi_y():
    kq = H.xac_minh_thanh_vien("uv_dd", _tv(phat_hien=[PH_LUAT]), DE_CUONG, ["STROBE"],
                               H.doctrine_cua_ghe(H.tac_nhan_cua_ghe("uv_dd")))
    f = kq["dat"][0]
    assert f["chuan"].startswith("Luật hệ: RANH GIỚI DỮ LIỆU")                     # thắng «Nguyên tắc: Tính đạo đức»
    assert f["luat_he"]["trich"] == LUAT_C and f["luat_he_agent"] == "dao-duc-dang-ky"
    assert "(c) XÁC NHẬN" in f["luat_he"]["nguyen_van"]


def test_luat_ghe_khong_khop_bo_nhan_goi_y_khong_can_cu_khac_bi_loai():
    ph = dict(PH_LUAT, nguyen_tac="")
    kq = H.xac_minh_thanh_vien("pb1", _tv(phat_hien=[ph]), DE_CUONG, ["STROBE"],
                               H.doctrine_cua_ghe(H.tac_nhan_cua_ghe("pb1")))      # ghế thiết kế không có luật này
    assert kq["dat"] == [] and "gợi ý không nêu căn cứ" in kq["khong_xac_minh"][0]["ly_do_loai"]
    assert kq["khong_xac_minh"][0]["luat_ghe_goc"] == LUAT_C
    assert any("«luat_ghe» không khớp" in x for x in kq["canh_bao"])
    # không truyền doctrine (lối gọi cũ) ⇒ không bao giờ gán luật hộ
    kq = H.xac_minh_thanh_vien("uv_dd", _tv(phat_hien=[PH_LUAT]), DE_CUONG, ["STROBE"])
    assert "luat_he" not in kq["dat"][0] and kq["dat"][0]["chuan"] == "Nguyên tắc: Tính đạo đức"


def test_chuan_thanh_vien_ghi_san_duoc_giu_luat_he_van_di_kem():
    ph = dict(PH_LUAT, chuan="Helsinki 24")
    f = H.xac_minh_thanh_vien("uv_dd", _tv(phat_hien=[ph]), DE_CUONG, ["STROBE"],
                              H.doctrine_cua_ghe(H.tac_nhan_cua_ghe("uv_dd")))["dat"][0]
    assert f["chuan"] == "Helsinki 24" and f["luat_he"]["de_muc"].startswith("RANH GIỚI DỮ LIỆU")


# ── luật hệ tới chủ tịch, trọng tài, agent thẩm định ────────────────────────────────────────────────────────────────
def _muc(**kw):
    m = {"id": "M01", "muc_phieu": "4", "muc_do": "goi_y", "dong": 11, "trich": "t", "van_de": "v", "de_xuat": "d",
         "chuan": "Luật hệ: R", "luat_he": {"de_muc": "R", "nguyen_van": "### R\n(c) XÁC NHẬN bảo mật", "trich": "x"},
         "luat_he_agent": "dao-duc-dang-ky"}
    m.update(kw)
    return m


def test_khoi_luat_he_moi_luat_mot_lan_va_gan_ma():
    muc = [_muc(), _muc(id="M02"), _muc(id="M03", luat_he=None)]
    gon = [{"id": m["id"]} for m in muc]
    k = H.khoi_luat_he(muc, gon)
    assert k.count("(c) XÁC NHẬN bảo mật") == 1 and '"L1"' in k
    assert [g.get("luat_he") for g in gon] == ["L1", "L1", None]
    assert H.khoi_luat_he([_muc(luat_he=None)], [{}]) == ""


def test_trong_tai_nhan_nguyen_van_luat_va_dinh_nghia_khong_lo_ghe():
    p = H.loi_nhan_trong_tai([_muc()])
    assert "LUẬT HỆ ĐƯỢC DẪN" in p and "(c) XÁC NHẬN bảo mật" in p and '"luat_he": "L1"' in p
    assert "căn cứ hợp lệ ngang chuẩn áp dụng" in p and "dao-duc-dang-ky" not in p      # mù: không lộ ghế/agent
    assert "căn cứ hợp lệ ngang chuẩn áp dụng" in H.loi_nhan_trong_tai([])               # định nghĩa nằm trong quy chế


def test_chu_tich_va_agent_tham_dinh_nhan_luat_he():
    f = {**_muc(id="F01"), "thanh_vien": "uv_dd"}
    p = H.loi_nhan_chu_tich([f], {}, 6)
    assert "LUẬT HỆ ĐƯỢC DẪN" in p and "(c) XÁC NHẬN bảo mật" in p
    mu = H._mu([{**_muc(), "nhom": "nhan_xet", "goc": "F01"}])
    assert mu[0]["luat_he"]["nguyen_van"].endswith("XÁC NHẬN bảo mật") and "luat_he_agent" not in mu[0]
    p = H.loi_nhan_agent_tham_dinh("dao-duc-dang-ky", mu, "<TEP>", "de_cuong", "<MA>", "<TL>")
    assert "(c) XÁC NHẬN bảo mật" in p and "Mục có «luat_he»" in p


def test_lap_muc_bao_nham_mang_luat_he():
    f = {**_muc(id="F01"), "thanh_vien": "uv_dd"}
    st = {"sha": "a" * 64, "thanh_vien": {"uv_dd": {"diem": {k: 4 for k in H.MUC_PHIEU}}},
          "chu_tich": {"giu": [f], "gop": []}}
    muc = H.lap_muc_bao_nham(st, {"chi_tiet": []}, DE_CUONG, "de_cuong")
    nv = [m for m in muc if m.get("goc") == "F01"]
    assert nv and nv[0]["luat_he"]["de_muc"] == "R" and "luat_he_agent" not in nv[0]


def test_thanh_vien_duoc_day_luat_8_va_khuon_co_luat_ghe():
    p = H.loi_nhan_thanh_vien(H.THANH_VIEN[3])
    assert "8. Nhận xét áp một luật trong CHUYÊN MÔN CỦA HỆ" in p and '"luat_ghe"' in p


# ── trọn luồng họp (Batch giả): máy đối chiếu theo doctrine của ĐÚNG ghế ─────────────────────────────────────────────
def test_hop_doi_chieu_luat_ghe_theo_doctrine_cua_ghe(tmp_path):
    tra = dict(TRA, uv_dd=_tv(phat_hien=[PH_LUAT]), pb2=_tv(phat_hien=[dict(PH_LUAT, nguyen_tac="")]))
    goc, kh = _goc(tmp_path), KhachBatch(tra)
    assert H.main(["hop", "--study", STUDY, "--goi-api"], client=kh, goc=goc) == 4
    assert H.main(["hop", "--study", STUDY, "--goi-api"], client=kh, goc=goc) == 0
    st = H._doc_st(next((goc / "exports" / STUDY / H.THU_MUC).glob("trang_thai_*.json")))
    dd = st["thanh_vien"]["uv_dd"]["dat"][0]
    assert dd["luat_he"]["de_muc"].startswith("RANH GIỚI DỮ LIỆU") and dd["chuan"].startswith("Luật hệ:")
    # ghế pb2 (hướng dẫn lâm sàng) chép cùng đoạn nhưng doctrine của ghế không có ⇒ bỏ nhãn, gợi ý không căn cứ bị loại
    assert st["thanh_vien"]["pb2"]["dat"] == []
    assert H.main(["hop", "--study", STUDY, "--goi-api"], client=kh, goc=goc) == 4       # nộp chủ tịch
    p_ct = kh.yc[kh.lo["msgbatch_1"][0]]["messages"][0]["content"]
    assert "LUẬT HỆ ĐƯỢC DẪN" in p_ct and "(c) XÁC NHẬN của đơn vị phụ trách bảo mật" in p_ct
    assert json.loads(json.dumps(st["quy_che"]))["phien_ban"] == "QC-HDKH-4.2"


def test_phieu_tham_dinh_agent_mang_luat_he():
    # bản sao từng ghế — không gắn «tac_nhan» vào THANH_VIEN của module (đổi lời dặn ⇒ đổi SHA quy chế ở test khác)
    st = {"sha": "b" * 64, "loai": "de_cuong",
          "thanh_phan": [dict(t, tac_nhan=list(H.tac_nhan_cua_ghe(t["ma"]))) for t in H.THANH_VIEN]}
    nhom = H.lap_viec_tham_dinh(st, DE_CUONG, [{**_muc(id="F01"), "thanh_vien": "uv_dd"}])
    nx = [m for ds in nhom.values() for m in ds if m.get("goc") == "F01"]
    assert nx and nx[0]["luat_he"]["de_muc"] == "R" and "luat_he_agent" not in nx[0]
