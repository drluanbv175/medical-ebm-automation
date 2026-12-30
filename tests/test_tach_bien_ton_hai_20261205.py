"""Tách biến TỔN HẠI khỏi Bảng 1 đặc điểm nền (05/12/2026 — chip bác sĩ giao «Tách biến tác hại khỏi Bảng 1 của SAP»).

Lỗi tái hiện trên mã cũ: `VAI_TRO` của ma trận mục tiêu–biến không có vai cho biến tổn hại nên các kịch bản giả lập khai
biến cố bất lợi bằng vai «mo_ta» ⇒ `run_g4_auto` ghi chúng vào «Biến mô tả đặc điểm mẫu» (§3) và bộ giả lập điền ô
«thêm biến» của Bảng 1 bằng các vai hiep_bien/mo_ta/yeu_to ⇒ biến cố xảy ra SAU phân bổ lọt vào «Bảng 1, Đặc điểm nền
theo nhóm ngẫu nhiên hoá» — sai CONSORT 2025 mục 25. G6 lại dựng phân tích tổn hại theo danh sách TÊN cứng
(`_TON_HAI_RCT`) chứ không theo ma trận.

Chỉ dữ liệu tổng hợp, không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))

import cau_noi_spss as SPSS  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_chan_thuc as GCT  # noqa: E402
import gia_lap_dinh_ky as GDK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import run_g4_auto as RG4  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402

STUDY = "ZZTEST-TON-HAI-20261205"
COT_TD = ["Variable / Field Name", "Form Name", "Section Header", "Field Type", "Field Label",
          "Choices, Calculations, OR Slider Labels", "Field Note", "Text Validation Type OR Show Slider Number",
          "Text Validation Min", "Text Validation Max", "Identifier?", "Branching Logic (Show field only if...)",
          "Required Field?", "Custom Alignment", "Question Number (surveys only)", "Matrix Group Name",
          "Matrix Ranking?", "Field Annotation"]
MUC_TIEU = ["Mục tiêu 1: So sánh tỷ lệ kiểm soát huyết áp giữa nhóm nhận tin nhắn và nhóm chứng"]
BIEN = [("record_id", "text", "Mã nghiên cứu", "", ""), ("nhom", "radio", "Nhóm", "0, Chứng | 1, Can thiệp", ""),
        ("kiem_soat", "radio", "Kiểm soát huyết áp tháng 6", "0, Không | 1, Có", ""),
        ("tuoi", "text", "Tuổi (năm)", "", "integer"),
        ("bien_co", "yesno", "Có biến cố bất lợi trong 6 tháng", "", "")]


def _de_tai(tmp_path: Path, vai_ton_hai: str, sap: str = "SAP §15 tổn hại") -> Path:
    d = tmp_path / "exports" / STUDY
    d.mkdir(parents=True)
    meta = {"topic": "tin nhắn nhắc thuốc (tổng hợp)", "design_code": "rct",
            "gate_params": {"G1": {"objectives": MUC_TIEU,
                                   "primary_outcome": {"name": "Kiểm soát huyết áp", "type": "Nhị phân"}}}}
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    with (d / MT.TEP_BO_BIEN).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COT_TD)
        w.writeheader()
        for ten, kieu, nhan, lua, val in BIEN:
            w.writerow({"Variable / Field Name": ten, "Form Name": "phieu", "Field Type": kieu, "Field Label": nhan,
                        "Choices, Calculations, OR Slider Labels": lua,
                        "Text Validation Type OR Show Slider Number": val, "Required Field?": "y"})
    with (d / MT.TEP_MA_TRAN).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(list(MT.COT))
        for r in (("1", "Kiểm soát huyết áp", "ket_cuc_chinh", "kiem_soat", "nhi_phan", "", "máy đo", "§4"),
                  ("1", "nhóm phân bổ", "phoi_nhiem", "nhom", "nhi_phan", "", "ngẫu nhiên", "§4"),
                  ("1", "tuổi", "hiep_bien", "tuoi", "lien_tuc", "", "phiếu", "§3"),
                  ("1", "biến cố bất lợi (tổn hại)", vai_ton_hai, "bien_co", "nhi_phan", "", "phiếu biến cố", sap)):
            w.writerow(list(r) + [""])
    return d


# ───────────────────────────── ma trận mục tiêu–biến: vai «ton_hai» + MT-13 ─────────────────────────────
def test_vai_ton_hai_hop_le_va_tra_ve_rieng(tmp_path):
    assert "ton_hai" in MT.VAI_TRO
    kq = MT.kiem(_de_tai(tmp_path, "ton_hai"), STUDY)
    assert kq["trang_thai"] == MT.TRANG_THAI_DAT, kq["loi"]
    assert kq["vai_tro"]["ton_hai"] == ["bien_co"]
    assert "bien_co" not in (kq["vai_tro"].get("mo_ta") or [])


def test_mt13_bat_bien_ton_hai_khai_vai_mo_ta(tmp_path):
    loi = MT.kiem(_de_tai(tmp_path, "mo_ta"), STUDY)["loi"]
    mt13 = [x for x in loi if x["ma"] == "MT-13"]
    assert mt13 and "bien_co" in mt13[0]["noi_dung"] and "ton_hai" in mt13[0]["noi_dung"]


@pytest.mark.parametrize("sap", ["SAP §150", "SAP §1.5", "§3 mô tả"])
def test_mt13_khong_bat_nham_muc_sap_khac(tmp_path, sap):
    loi = MT.kiem(_de_tai(tmp_path, "mo_ta", sap), STUDY)["loi"]
    assert not [x for x in loi if x["ma"] == "MT-13"]


def test_kich_ban_gia_lap_khai_bien_ton_hai_dung_vai():
    """Mọi dòng tổn hại (khái niệm «tổn hại»/«bất lợi» hoặc trỏ SAP §15) của MỌI kịch bản giả lập mang vai «ton_hai» —
    trước đây toàn bộ 17 dòng của các kịch bản RCT mượn vai «mo_ta»."""
    nguon = {**GDK.KICH_BAN, **BTK.kich_ban_kho(), **GCT.kich_ban_chan_thuc()}
    dong = [(ma, d) for ma, kb in nguon.items() for d in (kb.get("bien_so") or {}).get("ma_tran") or ()
            if re.search(r"tổn hại|bất lợi|tác hại", str(d[1]), re.I)
            or re.search(r"§\s*15(?![0-9.])", str(d[7]) if len(d) > 7 else "")]
    assert len(dong) >= 17
    sai = [(ma, d[3], d[2]) for ma, d in dong if d[2] != "ton_hai"]
    assert not sai, sai


# ───────────────────────────── SAP (G4): §15 liệt kê, §3 không gộp ─────────────────────────────
_SAP = ("### §3 THỐNG KÊ MÔ TẢ\n\n- Biến liên tục: trung bình (độ lệch chuẩn)\n\n"
        "### §4 PHÂN TÍCH CHÍNH\n\n- Poisson\n\n"
        "### §15 TỔN HẠI\n\n- **Định nghĩa tổn hại:** biến cố bất lợi\n- **Cách phân tích tổn hại:** số và tỷ lệ\n")
_KHUNG = {"bien_ton_hai": ["bien_co"], "khai_niem": {"bien_co": "biến cố bất lợi"}}


def test_g4_liet_ke_bien_ton_hai_ngay_duoi_tieu_de_15():
    ra = RG4._them_bien_ton_hai(_SAP, _KHUNG, lambda b: True)
    m15 = ra.index("### §15")
    dong = ra[m15:].splitlines()
    assert dong[2].startswith("- **Biến tổn hại theo dõi:** `bien_co` (biến cố bất lợi)")
    assert "không đưa vào Bảng 1" in dong[2]
    assert "bien_co" not in ra[:m15]                                       # §3 đặc điểm mẫu không có biến tổn hại


def test_g4_khong_co_15_ghi_rieng_cuoi_3_va_khong_lap_lai():
    sap = _SAP.split("### §15")[0]
    ra = RG4._them_bien_ton_hai(sap, _KHUNG, lambda b: True)
    tr3 = ra[:ra.index("### §4")]
    assert "- **Biến tổn hại (báo riêng, không thuộc đặc điểm mẫu):** `bien_co`" in tr3
    assert RG4._them_bien_ton_hai(_SAP, _KHUNG, lambda b: False) == _SAP     # đã nhắc ⇒ không chèn lại


def test_g4_khung_sap_tach_ton_hai_khoi_bien_mo_ta(tmp_path):
    """Đường thật của G4: ma trận ĐẠT ⇒ khung SAP mang biến tổn hại riêng; §3 không có, §15 liệt kê đúng tên."""
    d = _de_tai(tmp_path, "ton_hai")
    k = RG4._khung_sap(d, json.loads((d / "study_meta.json").read_text(encoding="utf-8")))
    assert k["bien_ton_hai"] == ["bien_co"] and "bien_co" not in k["bien_mo_ta"]
    ra = RG4._them_bien_vai_tro(_SAP, k)
    m15 = ra.index("### §15")
    assert "bien_co" not in ra[:m15]
    assert "- **Biến tổn hại theo dõi:** `bien_co` (biến cố bất lợi) *(từ ma trận" in ra[m15:]



def test_g4_khung_sap_mang_bien_phoi_nhiem_tu_ma_tran(tmp_path):
    """15/12/2026 (MT-09, giả lập thí điểm): khung SAP mang biến nhóm phân bổ của ma trận ĐẠT để §4 gọi đúng tên khi
    SAP chưa nhắc tên lẫn khái niệm của nó."""
    d = _de_tai(tmp_path, "ton_hai")
    k = RG4._khung_sap(d, json.loads((d / "study_meta.json").read_text(encoding="utf-8")))
    assert k["bien_phoi_nhiem"] == ["nhom"]

# ───────────────────────────── G6 giả lập: phân tích tổn hại theo vai, không theo tên ─────────────────────────────
class _O:
    thiet_ke = "rct"
    _DUOI_TON_HAI = TV.TronVong._DUOI_TON_HAI
    _ten_ton_hai = TV.TronVong._ten_ton_hai
    _bien_ton_hai = TV.TronVong._bien_ton_hai
    _dac_ta_rct = TV.TronVong._dac_ta_rct


def test_dac_ta_rct_dung_phan_tich_ton_hai_tu_vai_cua_ma_tran():
    """Kịch bản đặt TÊN biến tổn hại khác danh sách cũ — mã cũ (theo tên) bỏ sót; mã mới đọc vai «ton_hai»."""
    o = _O()
    o.kb = {"bien_so": {"bo_bien": [("nhom",), ("tuoi",), ("chong_mat",), ("ho_khan",)],
                        "ma_tran": [("1", "tuổi", "hiep_bien", "tuoi", "lien_tuc"),
                                    ("1", "chóng mặt (tổn hại)", "ton_hai", "chong_mat", "nhi_phan"),
                                    ("1", "ho khan", "mo_ta", "ho_khan", "nhi_phan")]}}
    ts = {"outcome": "kq", "group": "nhom", "loc": "du == 1"}
    ds = [{"id": "MT1_chinh", "vai": "chinh", "tham_so": ts}]
    o._dac_ta_rct(ts, ds)
    assert ts["vars"] == ["tuoi"]                                           # Bảng 1 chỉ biến nền
    th = [pt for pt in ds if pt.get("sap_muc") == "§15"]
    assert [pt["id"] for pt in th] == ["TH_chong_mat"]                      # vai «mo_ta» không thành tổn hại
    assert th[0]["mo_ta"] == "Tác hại: người có chóng mặt, theo nhóm"
    assert th[0]["tham_so"] == {"outcome": "chong_mat", "group": "nhom", "outcome_type": "binary", "loc": "du == 1"}
    o._dac_ta_rct(ts, ds)
    assert len([pt for pt in ds if pt.get("sap_muc") == "§15"]) == 1        # không thêm trùng


def test_dac_ta_rct_bat_cheo_khong_dung_them_phan_tich_theo_trinh_tu():
    """RCT bắt chéo: biến tổn hại theo ĐIỀU KIỆN đã có phân tích §15 dạng tỷ lệ từ hồ sơ — không được dựng thêm so
    sánh «theo nhóm» (nhóm là trình tự, sai đơn vị phân tích; CONSORT bắt chéo 2019)."""
    kb = BTK.kich_ban_kho()["rct_bat_cheo"]
    o = _O()
    o.kb = kb
    ts = {"outcome": "nua_hieu_gd", "group": "trinh_tu"}
    ds = [{"id": "MT1_chinh", "vai": "chinh", "tham_so": ts},
          *[dict(pt) for pt in kb["ho_so_tron_vong"]["g6"] if pt.get("sap_muc") == "§15"]]
    assert ds[1]["tham_so"]["ty_le"]                                        # hồ sơ có phân tích tỷ lệ theo điều kiện
    o._dac_ta_rct(ts, ds)
    assert not [pt for pt in ds if str(pt.get("id")).startswith("TH_bien_co")]


def test_ton_hai_g6_doc_danh_sach_tu_dac_ta(tmp_path):
    import chay_sap_g6 as CS6

    class _D:
        _ton_hai_g6 = TV.TronVong._ton_hai_g6

    o = _D()
    o.out = tmp_path
    nhom = {"n": 100, "events": 5, "pct": 5.0}
    (tmp_path / CS6.TEP_DAC_TA).write_text(json.dumps({"phan_tich": [
        {"id": "TH_chong_mat", "vai": "phu", "sap_muc": "§15", "mo_ta": "Tác hại: người có chóng mặt, theo nhóm",
         "tham_so": {"outcome": "chong_mat", "group": "nhom"}},
        {"id": "TH_dk", "vai": "phu", "sap_muc": "§15", "mo_ta": "x", "tham_so": {"ty_le": ["a", "b"]}},
        {"id": "MT1", "vai": "chinh", "sap_muc": "§4", "mo_ta": "y", "tham_so": {"outcome": "kq"}}]}),
        encoding="utf-8", newline="\n")
    for pid in ("TH_chong_mat", "TH_dk", "MT1"):
        (tmp_path / f"G6_{pid}_analysis_summary.json").write_text(json.dumps({"primary_outcome": {
            "outcome_type": "binary", "group_0": nhom, "group_1": nhom}}), encoding="utf-8", newline="\n")
    th = o._ton_hai_g6()
    assert [(pid, mo) for pid, mo, _g0, _g1 in th] == [("TH_chong_mat", "người có chóng mặt")]


# ───────────────────────────── khung đề cương, đề cương nộp, SPSS ─────────────────────────────
def test_khung_an_toan_nhan_bien_ton_hai_theo_vai():
    """Khái niệm không chứa từ khoá «biến cố/an toàn/tác dụng» (vd «chóng mặt») vẫn vào bảng tác hại nhờ vai."""
    bien = {"nhom": KBB.Bien("nhom", "Nhóm", "nhi_phan", [("1", "Can thiệp"), ("0", "Chứng")]),
            "chong_mat": KBB.Bien("chong_mat", "Chóng mặt", "nhi_phan", [("1", "Có"), ("0", "Không")]),
            "bc_nt": KBB.Bien("bc_nt", "Biến cố bất lợi nghiêm trọng", "nhi_phan", [("1", "Có"), ("0", "Không")])}
    ma_tran = [{"muc_tieu": "1", "khai_niem": "nhóm", "vai_tro": "phoi_nhiem", "bien": "nhom", "kieu": "nhi_phan"},
               {"muc_tieu": "1", "khai_niem": "chóng mặt", "vai_tro": "ton_hai", "bien": "chong_mat",
                "kieu": "nhi_phan"},
               {"muc_tieu": "1", "khai_niem": "biến cố bất lợi nghiêm trọng", "vai_tro": "ton_hai", "bien": "bc_nt",
                "kieu": "nhi_phan"}]
    nc = KBB.NguCanh("rct", MUC_TIEU, bien, ma_tran, [], 200)
    kh = KBB._khung_an_toan(nc)
    hang = [d[0] for d in kh[0].dong]
    assert hang[:2] == ["Chóng mặt", "Biến cố bất lợi nghiêm trọng"]
    assert hang.count("Biến cố bất lợi nghiêm trọng") == 1                  # hàng mặc định trùng tên không lặp lại
    # 30/12/2026: phiếu không có trường ghi lý do ngừng can thiệp thì bảng không hứa hàng đó
    assert "Ngừng can thiệp do biến cố bất lợi" not in hang
    bien["ngung"] = KBB.Bien("ngung", "Ngừng thuốc vì biến cố", "nhi_phan", [("1", "Có"), ("0", "Không")])
    assert "Ngừng can thiệp do biến cố bất lợi" in [d[0] for d in KBB._khung_an_toan(nc)[0].dong]


def test_de_cuong_nop_xep_bien_ton_hai_vao_phan_ket_cuc():
    phan = dict(SDC._NHOM_VAI)
    assert "ton_hai" in phan["PHẦN 4. KẾT CỤC"]
    assert "ton_hai" not in phan["PHẦN 2. ĐẶC ĐIỂM CHUNG CỦA ĐỐI TƯỢNG"]


def test_de_cuong_nop_neu_rieng_bien_ton_hai(tmp_path):
    from tests.test_sinh_de_cuong_nop_hoi_dong_20261116 import MA
    from tests.test_sinh_de_cuong_nop_hoi_dong_20261116 import _de_tai as _de_tai_dc

    d = _de_tai_dc(tmp_path, "rct")
    assert SDC.sinh(d, MA, ghi=True)["ma"] == 0
    van = (d / f"DE_CUONG_NOP_HOI_DONG_{MA}.md").read_text(encoding="utf-8")
    assert "- Tổn hại (biến cố bất lợi được theo dõi): biến cố bất lợi." in van
    assert "| Tổn hại (biến cố bất lợi) | Số và tỷ lệ người có biến cố theo từng nhóm (mô tả) |" in van  # Phụ lục A
    khac = next(x for x in van.splitlines() if x.startswith("- Các biến khác (đặc điểm chung"))
    assert "biến cố bất lợi" not in khac


def test_spss_gan_vai_ton_hai_la_dich():
    assert SPSS._VAI_TRO_SPSS["ton_hai"] == "TARGET"
    assert "ton_hai" in SPSS.UU_TIEN_VAI_TRO
