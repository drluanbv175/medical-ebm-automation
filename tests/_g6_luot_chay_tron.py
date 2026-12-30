"""Đồ gá dùng chung (05/12/2026): một lượt chạy TRỌN SAP hợp lệ cho đề tài thử — điều kiện G6-AUTO-13 + G6-AUTO-14.

Từ 05/12/2026 (phương án (b) cổng G6, bác sĩ duyệt nguyên văn: «Nâng cấp hệ thống với các đè xuất và thực hiện phướng án
được khuyến nghị…») cổng G6 chỉ tới READY/PASS khi:
- G6-AUTO-13: có chỉ mục `G6_SAP_ket_qua.json` của lượt chạy theo ĐÚNG đặc tả hiện hành đã DUYỆT, mọi phân tích DA_CHAY;
- G6-AUTO-14: mọi kết quả ghi sha256 đo lúc chạy = manifest khoá LOCKED_FOR_ANALYSIS = tệp khoá đo lại.
- G6-AUTO-15 (cùng lời duyệt; NTC-G6-6): chỉ mục mang khối `gia_dinh` = chẩn đoán giả định của MÔ HÌNH CHÍNH tính
  từ tóm tắt lượt chính `G6_analysis_summary.json` + ô «Giả định» SAP §5 (lượt chạy thật LUÔN ghi tóm tắt này khi
  phân tích chính DA_CHAY — chay_sap_g6 coi thiếu tóm tắt là LOI).
- G6-AUTO-17 (cùng lời duyệt; NTC-G6-4 — Đ5a): có biên nhận tái chạy tất định `G6_tai_chay_tat_dinh.json` gắn ĐÚNG băm
  chỉ mục + băm từng tóm tắt hiện có, mọi phân tích KHỚP. Đồ gá dựng biên nhận bằng ĐÚNG `tai_chay_g6.doi_chieu_luot`
  đối chiếu lượt với chính nó (đề tài thử không có bộ máy chạy lại trong tiến trình — đường tái chạy THẬT trên bản sao
  có test riêng tests/test_g6_auto_17_tai_chay_tat_dinh_20261205.py + CI giả lập trọn vòng); mỗi phân tích DA_CHAY
  mang khối `uoc_luong` (n_total) như lượt thật. Ghi chỉ mục/tóm tắt (`ghi`, `ghi_tom_tat`, `cap_nhat_gia_dinh`) ⇒
  biên nhận dựng lại — như phan-tich-thong-ke tái chạy sau mỗi lượt.
Đồ gá nào giả lập một đề tài «G6 đã xong phần máy» (tới READY hay PASS) phải mang trạng thái đó cho thật — không nới
assertion, không tắt luật trong test (cùng tinh thần `_so_cai_g4_thu.py`).

`ghi(d)` soạn đặc tả bằng ĐÚNG `chay_sap_g6.kiem_dac_ta` (đặc tả lỗi ⇒ AssertionError kèm lỗi để đồ gá tự sửa, không
ghi âm thầm), duyệt bằng dấu đặc tả (đề tài thử trong thư mục tạm), dùng manifest khoá sẵn có của đồ gá — chưa có thì
khoá một tệp dữ liệu thử nhỏ — rồi ghi chỉ mục đúng khuôn `chay_sap_g6 chay`. Đồ gá muốn phép tính THẬT thì gọi
`chay_sap_g6.main(["chay", …])` như tests/test_g6_auto_13_14_chay_tron_sap_nguon_goc_20261205.py; mô-đun này chỉ dựng
trạng thái cho các test kiểm phần KHÁC của cổng (script, xác nhận người, họ mô hình…). Dữ liệu giả, không PII.

`ghi()` chưa thấy tóm tắt chính thì ghi một TÓM TẮT THỬ (`tom_tat_chinh_thu`): đúng họ mô hình SAP §4 (hợp đồng),
chẩn đoán giả định ĐẠT, nguồn gốc đúng bộ khoá — số giả, nhãn `do_ga`. Test tự ghi tóm tắt khác thì dùng
`ghi_tom_tat(d, tom)` (ghi + tính lại khối `gia_dinh` như lượt chạy) — ghi tay tóm tắt sau `ghi()` mà không tính lại
khối thì cổng thấy khối lệch và CHẶN (đúng luật: tóm tắt đổi sau lượt chạy).
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

_TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _manifest(d: Path) -> tuple[Path, dict]:
    """(đường dẫn, nội dung) manifest khoá — tôn trọng study_meta.real_data_lock.manifest như cổng."""
    try:
        meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    rel = ((meta.get("real_data_lock") or {}) if isinstance(meta, dict) else {}).get("manifest")
    p = d / rel if rel else d / "DATA_LOCK_manifest.json"
    try:
        man = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        man = {}
    return p, man if isinstance(man, dict) else {}


def _khoa_du_lieu_thu(d: Path, study: str) -> dict:
    """Đồ gá chưa có manifest ⇒ khoá một tệp dữ liệu thử nhỏ (LOCKED_FOR_ANALYSIS, sha256 đo trên tệp)."""
    tep = d / "data" / f"{study}.locked.csv"
    tep.parent.mkdir(parents=True, exist_ok=True)
    tep.write_text("record_id,diem,tuoi\nS001,3,41\nS002,4,52\nS003,2,47\n", encoding="utf-8", newline="\n")
    man = {"status": "LOCKED_FOR_ANALYSIS", "analysis_allowed": True,
           "locked_dataset_path": tep.relative_to(d).as_posix(),
           "sha256": _sha(tep), "locked_at": datetime.now().isoformat(timespec="seconds"),
           "ghi_chu": "khoá THỬ của đồ gá _g6_luot_chay_tron — dữ liệu giả"}
    (d / "DATA_LOCK_manifest.json").write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8", newline="\n")
    return man


def ghi(d: Path, study: Optional[str] = None, phan_tich: Optional[list] = None, outcome: str = "diem",
        tom_tat: Optional[dict] = None, tu_ghi_tom_tat: bool = True) -> dict:
    """Ghi đặc tả đã duyệt + chỉ mục chạy TRỌN SAP cho đề tài thử ở `d`. Trả đặc tả.

    `phan_tich` mặc định: MỘT phân tích chính `outcome` neo vào dòng phân tích chính SAP §4. SAP của đồ gá khai thêm
    phân tích bắt buộc (phụ, độ nhạy §9, dữ liệu thiếu §6…) thì truyền `phan_tich` phủ đủ — kiem_dac_ta báo thiếu gì.
    `tom_tat`: tóm tắt lượt chính muốn ghi (kèm nguồn gốc bộ khoá); không truyền mà chưa có tóm tắt ⇒ tóm tắt thử
    theo họ SAP §4 (`tu_ghi_tom_tat=False` để giữ trạng thái «chưa có tóm tắt» — G6-AUTO-15 ◌)."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    d = Path(d)
    saps = sorted(d.glob("G4_A5_SAP_FINAL_*.md"))
    assert len(saps) == 1, f"đồ gá phải có đúng một SAP chuẩn trong {d} (đang có {len(saps)})"
    sap = saps[0]
    study = study or sap.name[len("G4_A5_SAP_FINAL_"):-len(".md")]
    if phan_tich is None:
        phan_tich = [{"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "phân tích chính theo SAP §4",
                      "tham_so": {"outcome": outcome}}]
    dt = {"nguon_sap": sap.name, "sha256_sap": CS6.sha256_tep(sap), "phan_tich": phan_tich}
    dt["nguoi_duyet"] = f"THONG_KE_VIEN:DO-GA:{datetime.now().date().isoformat()}:{CS6.dau_dac_ta(dt)}"
    dong_dau_neo(d, study, dt)
    k = CS6.kiem_dac_ta(d, dt)
    assert not k["loi"] and k["duyet"] == "DA_DUYET", f"đặc tả đồ gá không hợp lệ: {k['loi'][:5]} · {k['duyet']}"
    (d / CS6.TEP_DAC_TA).write_text(json.dumps(dt, ensure_ascii=False), encoding="utf-8", newline="\n")
    _man_p, man = _manifest(d)
    if man.get("status") != "LOCKED_FOR_ANALYSIS":
        man = _khoa_du_lieu_thu(d, study)
    tep = Path(str(man.get("locked_dataset_path") or ""))
    tep = tep if tep.is_absolute() else d / tep
    assert tep.is_file() and _sha(tep) == man.get("sha256"), f"manifest khoá của đồ gá không khớp tệp khoá ({tep})"
    # mục kiểm bằng chứng thủ tục định tính ⇒ DA_KIEM (đúng như chay_sap_g6); còn lại DA_CHAY
    ket = [{"id": pt["id"], "vai": pt["vai"], "sap_muc": pt.get("sap_muc"), "mo_ta": pt.get("mo_ta"),
            "gate": CS6.gate_cua(pt),
            "trang_thai": "DA_KIEM" if (pt.get("tham_so") or {}).get("bang_chung") else "DA_CHAY"} for pt in phan_tich]
    for x in ket:  # khối ước lượng như lượt thật (chay_sap_g6: _tom_tat_uoc_luong ⇒ n_total; định tính ⇒ bằng chứng)
        x["uoc_luong"] = ({"trang_thai": "DA_KIEM", "nhan": "đủ bằng chứng thủ tục (đồ gá)", "thieu": []}
                          if x["trang_thai"] == "DA_KIEM" else {"n_total": _so_dong_khoa(d)})
    # 23/12/2026: mỗi phân nhóm có hai nhóm so sánh mang ước lượng thử và số người của riêng nó (SAP §7 so giữa chúng)
    con = [i for i, pt in enumerate(phan_tich)
           if CS6.SPN._la_nhom_con(pt) and CS6.SPN.co_so_sanh_hai_nhom(pt["tham_so"])]
    for thu, i in enumerate(con):
        ket[i]["uoc_luong"] = {"n_total": _so_dong_khoa(d) // max(len(con), 1),
                               "da_bien": {"OR_adj": 1.2 + thu / 10, "CI_95": [0.8, 1.9 + thu / 10], "p": 0.4}}
    dem = {t: sum(1 for x in ket if x["trang_thai"] == t) for t in ("DA_CHAY", "DA_KIEM")}
    chi_muc = {"study": study, "chay_luc": datetime.now().isoformat(timespec="seconds"),
               "dac_ta": {"tep": CS6.TEP_DAC_TA, "dau": k["dau"], "duyet": k["duyet"], "sha256_sap": dt["sha256_sap"]},
               "du_lieu_khoa": {"tep": tep.relative_to(d).as_posix() if tep.is_relative_to(d) else tep.name,
                                "sha256": _sha(tep)},
               "kiem_cheo": False, "dau_ma_nguon": CS6.dau_ma_nguon(), "phan_tich": ket,
               "dem": {"DA_CHAY": dem["DA_CHAY"], "LOI": 0, "CHUA_TU_DONG": 0,
                       **({"DA_KIEM": dem["DA_KIEM"]} if dem["DA_KIEM"] else {})}, "canh_bao": [],
               "ghi_chu": "chỉ mục THỬ của đồ gá _g6_luot_chay_tron — dữ liệu giả"}
    tom_p = d / CS6.TEP_TOM_TAT_CHINH
    if tom_tat is not None:
        tom_p.write_text(json.dumps(co_nguon_goc(tom_tat, d), ensure_ascii=False), encoding="utf-8", newline="\n")
    elif tu_ghi_tom_tat and not tom_p.is_file() and any(x["vai"] == "chinh" and x["trang_thai"] == "DA_CHAY"
                                                        for x in ket):
        chinh = next(pt for pt in phan_tich if pt["vai"] == "chinh")
        tom_p.write_text(json.dumps(co_nguon_goc(tom_tat_chinh_thu(d, study, chinh.get("tham_so") or {}), d),
                                    ensure_ascii=False), encoding="utf-8", newline="\n")
    # khối giả định (G6-AUTO-15) bằng ĐÚNG hàm lượt chạy dùng — tóm tắt chính + ô «Giả định» SAP §5
    chi_muc["gia_dinh"] = _khoi_gia_dinh(d, k, ket)
    # khối đa so sánh (G6-AUTO-16) và so sánh giữa phân nhóm (G6-AUTO-05) cũng bằng ĐÚNG hàm lượt chạy dùng
    chi_muc["da_so_sanh"] = CS6.khoi_da_so_sanh(k.get("da_so_sanh_sap"), k["phan_tich"], ket, k.get("alpha_sap"))
    chi_muc["phan_nhom"] = CS6.SPN.khoi(k.get("cach_phan_nhom_sap"), k["phan_tich"], ket)
    (d / CS6.TEP_KQ_JSON).write_text(json.dumps(chi_muc, ensure_ascii=False, indent=1), encoding="utf-8",
                                     newline="\n")
    ghi_bien_nhan_tai_chay(d)
    return dt


def dong_dau_neo(d: Path, study: str, dt: dict) -> None:
    """Tệp dấu neo xuyên cổng của đề tài thử (22/12/2026) — dựng bằng `neo_xuyen_cong.dau_hien_tai` trên SAP, đặc tả
    và bộ biến hiện có, như sau khi đã soát từng phân tích. Ghi cả khi chưa có study_meta (test hay ghi meta SAU)."""
    import hop_dong_sap as HD  # noqa: PLC0415
    import neo_xuyen_cong as NXC  # noqa: PLC0415

    hd = HD.doc_de_so(d, study)[0]
    assert hd is not None, "đồ gá không đọc được SAP để đóng dấu neo"
    nay = NXC.dau_hien_tai(d, study, dt, hd)
    (d / NXC.ten_tep(study)).write_text(json.dumps({"schema": NXC.SCHEMA, "study": study, "dan_xuat": [], **nay},
                                                   ensure_ascii=False), encoding="utf-8", newline="\n")


def ghi_bien_nhan_tai_chay(d: Path) -> dict:
    """Biên nhận tái chạy (G6-AUTO-17) của lượt hiện có — dựng bằng ĐÚNG `tai_chay_g6.doi_chieu_luot` đối chiếu lượt với
    chính nó, gắn băm chỉ mục + băm từng tóm tắt như `tai_chay_g6.chay`. Trả biên nhận."""
    import chay_sap_g6 as CS6  # noqa: PLC0415
    import tai_chay_g6 as TC  # noqa: PLC0415

    d = Path(d)
    cm_p = d / CS6.TEP_KQ_JSON
    cm = _doc(cm_p)
    assert cm is not None, "đồ gá chưa có chỉ mục — gọi ghi() trước"
    bn = {"phien_ban": TC.PHIEN_BAN, "study": cm.get("study"), "luc": datetime.now().isoformat(timespec="seconds"),
          "chi_muc": {"tep": CS6.TEP_KQ_JSON, "sha256": _sha(cm_p), "dau_dac_ta": (cm.get("dac_ta") or {}).get("dau")},
          "dau_ma_nguon": {"luot_goc": cm.get("dau_ma_nguon"), "tai_chay": cm.get("dau_ma_nguon")},
          **TC.doi_chieu_luot(d, d, cm, cm), "disclaimer": TC.CAN_KIEM,
          "ghi_chu": "biên nhận THỬ của đồ gá _g6_luot_chay_tron — đối chiếu lượt với chính nó"}
    (d / TC.TEP_BIEN_NHAN).write_text(json.dumps(bn, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return bn


def _doc(p: Path):
    try:
        x = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return x if isinstance(x, dict) else None


def _khoi_gia_dinh(d: Path, k: dict, ket: list) -> dict:
    import chay_sap_g6 as CS6  # noqa: PLC0415
    import gia_dinh_mo_hinh as GD  # noqa: PLC0415

    return GD.khoi_tu_sap(_doc(d / CS6.TEP_TOM_TAT_CHINH), k.get("gia_dinh_sap"), dinh_tinh=GD.chinh_dinh_tinh(ket))


def ghi_tom_tat(d: Path, tom: Optional[dict], nguon_goc: bool = True) -> None:
    """Lượt chính ghi tóm tắt `tom` (mặc định kèm nguồn gốc đúng bộ khoá; `tom=None` ⇒ xoá tóm tắt) rồi chỉ mục tính
    lại khối `gia_dinh` — như chay_sap_g6 ghi tóm tắt và chỉ mục trong CÙNG một lượt."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    d = Path(d)
    tom_p = d / CS6.TEP_TOM_TAT_CHINH
    if tom is None:
        tom_p.unlink(missing_ok=True)
    else:
        tom_p.write_text(json.dumps(co_nguon_goc(tom, d) if nguon_goc else tom, ensure_ascii=False),
                         encoding="utf-8", newline="\n")
    cap_nhat_gia_dinh(d)


def cap_nhat_gia_dinh(d: Path) -> None:
    """Tính lại khối `gia_dinh` của chỉ mục từ tóm tắt chính HIỆN CÓ (test đã đổi tóm tắt sau `ghi()`)."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    d = Path(d)
    cm_p, dt = d / CS6.TEP_KQ_JSON, _doc(d / CS6.TEP_DAC_TA)
    cm = _doc(cm_p)
    assert cm is not None and dt is not None, "đồ gá chưa có chỉ mục/đặc tả — gọi ghi() trước"
    cm["gia_dinh"] = _khoi_gia_dinh(d, CS6.kiem_dac_ta(d, dt), cm.get("phan_tich") or [])
    cm_p.write_text(json.dumps(cm, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    ghi_bien_nhan_tai_chay(d)


#: tóm tắt THỬ theo loại phân tích đặc thù (phan_tich_thiet_ke_dac_thu) — số giả, chẩn đoán ĐẠT
_DAC_THU_THU = {
    "gop": {"i2_pct": 0.0, "q": 0.5, "df": 2},
    "chan_doan": {"auc": 0.75},
    "du_bao": {"epv": 12.0},
    "dinh_tinh": {"so_chu_de": 3},
    "chuoi_thoi_gian": {"rho": 0.1},
}
#: khối mô hình THỬ theo họ SAP §4 (thứ tự ưu tiên khi SAP khai nhiều họ) — số giả, chẩn đoán giả định ĐẠT
_HO_THU = (
    ("cox", {"survival": {"n": 120, "n_events": 60, "crude": {"HR": 1.2, "CI_95": [0.9, 1.6], "p": 0.21,
                                                              "schoenfeld": {"p_nhom": 0.5}}}}),
    ("ordinal", {"ordinal": {"model": "ordinal_logit", "brant": {"tong": {"p": 0.5}}}}),
    ("poisson", {"poisson_pr": {"model": "poisson_robust_hc0", "phuong_sai": "HC0 (sandwich) — Zou 2004 PMID 15033648",
                                "phan_tan_pearson": 1.0}}),
    ("logistic_dk", {"multivariate": {"model": "logistic_dk", "so_bien_co": 100, "so_tham_so": 2,
                                      "convergence": True}}),
    ("logistic", {"multivariate": {"model": "logistic", "so_bien_co": 100, "so_tham_so": 2, "convergence": True}}),
    ("linear", {"multivariate": {"model": "linear", "gia_dinh": {"breusch_pagan": {"p": 0.5}}}}),
    ("its", {"loai_dac_thu": "chuoi_thoi_gian", "dac_thu": dict(_DAC_THU_THU["chuoi_thoi_gian"])}),
    ("proportion", {"ty_le": [{"bien": "primary_outcome", "ty_le": 0.5, "ci_95": [0.4, 0.6],
                               "phuong_phap": "Wilson"}]}),
    ("risk_diff", {"primary_outcome": {"risk_diff": 0.05, "risk_diff_ci_method": "newcombe"}}),
)


def _so_dong_khoa(d: Path) -> int:
    """Số bản ghi của tệp dữ liệu khoá hiện hành (N phân tích của tóm tắt thử = N thật của bộ khoá đồ gá)."""
    _p, man = _manifest(d)
    tep = Path(str(man.get("locked_dataset_path") or ""))
    tep = tep if tep.is_absolute() else d / tep
    dong = [x for x in tep.read_text(encoding="utf-8").splitlines() if x.strip()]
    return max(len(dong) - 1, 0)


def tom_tat_chinh_thu(d: Path, study: str, tham_so: dict) -> dict:
    """Tóm tắt lượt chính THỬ: loại đặc thù của đặc tả (gộp · chẩn đoán · dự báo · định tính · chuỗi thời gian) hoặc
    đúng họ mô hình hợp đồng SAP §4; SAP khai KTC hiệu số nguy cơ ⇒ kèm hiệu số theo đúng phương pháp đó. Không nhận
    ra họ ⇒ AssertionError (đồ gá tự bổ sung, không ghi tóm tắt sai họ)."""
    import hop_dong_sap as HD  # noqa: PLC0415

    tom: dict = {"study": study, "gate": "G6", "n_total": _so_dong_khoa(Path(d)),
                 "disclaimer": "Cần bác sĩ kiểm chứng.",
                 "do_ga": "tóm tắt THỬ của đồ gá _g6_luot_chay_tron — số giả, không phải kết quả"}
    loai = str(tham_so.get("loai_dac_thu") or "")
    if loai:
        assert loai in _DAC_THU_THU, f"đồ gá chưa có tóm tắt thử cho loại đặc thù {loai!r}"
        return {**tom, "loai_dac_thu": loai, "dac_thu": dict(_DAC_THU_THU[loai]),
                "dac_ta_phan_tich": {"mo_hinh": tham_so.get("mo_hinh") or "ngau_nhien"}}
    hd, _loi = HD.doc(Path(d), study)
    nd = (hd or {}).get("noi_dung") or {}
    ho = set((nd.get("phan_tich_chinh") or {}).get("ho_mo_hinh") or [])
    khoi = next((json.loads(json.dumps(k)) for h, k in _HO_THU if h in ho), None)
    assert khoi is not None, f"đồ gá chưa có tóm tắt thử cho họ SAP §4 {sorted(ho)} — bổ sung _HO_THU"
    tom.update(khoi)
    kc = (nd.get("khoang_tin_cay") or {}).get("hieu_so_nguy_co")
    if kc:
        tom["primary_outcome"] = {"risk_diff": 0.05, "risk_diff_ci_method": kc}
    return tom


def phan_tich_chuoi_that(outcome: str = "primary_outcome", group: str = "exposure_var",
                         bien_co_hiem: Optional[str] = "mo_ta_chinh_xac", so_bo_gan: int = 20,
                         bien_phu_tro: tuple = ("sex",)) -> list:
    """Đặc tả phủ ĐỦ SAP khuôn run_g4_auto của chuỗi thử G0→G5 định lượng (rct/cohort/case_control): chính §4, nhóm con
    tiền định §7 (tuổi dưới 65 và từ 65), ba phân tích độ nhạy §9 (định nghĩa thay thế · complete case vs MI với đúng
    m của §6 · theo đề cương). `bien_co_hiem` = phương pháp SAP §5 (None khi SAP không khai); `bien_phu_tro` =
    biến SAP §6 đưa vào mô hình gán mà mô hình phân tích chưa có (30/12/2026: khuôn SAP đưa biến giới vào mô hình gán
    vì §7 phân tích theo giới). SAP §6 chốt gán đa trị nên mọi phân tích kế thừa
    khai m của §6 và ca đầy đủ là phân tích độ nhạy (n_imputations = 0). kiem_dac_ta báo nếu SAP đổi khuôn."""
    b = {"outcome": outcome, "group": group, "n_imputations": so_bo_gan,
         **({"bien_co_hiem": bien_co_hiem} if bien_co_hiem else {}),
         **({"bien_phu_tro_gan": list(bien_phu_tro)} if bien_phu_tro else {})}
    return [{"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "phân tích chính theo SAP §4",
             "tham_so": dict(b)},
            {"id": "nc_tuoi", "vai": "nhom_con", "sap_muc": "§7", "mo_ta": "Nhóm nhỏ: dưới 65 tuổi",
             "sap_neo": "Nhóm nhỏ tiền định", "tham_so": dict(b, loc="age < 65")},
            # 23/12/2026: SAP §7 so ước lượng GIỮA các phân nhóm ⇒ đặc tả phải có đủ hai phân nhóm của biến tuổi
            {"id": "nc_tuoi_cao", "vai": "nhom_con", "sap_muc": "§7", "mo_ta": "Nhóm nhỏ tiền định: tuổi từ 65",
             "sap_neo": "Nhóm nhỏ tiền định", "tham_so": dict(b, loc="age >= 65")},
            {"id": "dn_thay_the", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "định nghĩa thay thế",
             "sap_neo": "Định nghĩa thay thế", "tham_so": dict(b)},
            {"id": "cc_vs_mi", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "complete case so với gán đa trị",
             "sap_neo": "Complete case vs MI",
             "tham_so": {**{k: v for k, v in b.items() if k != "bien_phu_tro_gan"}, "n_imputations": 0}},
            {"id": "theo_de_cuong", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "độ nhạy theo đề cương",
             "sap_neo": "Đã xác định trong đề cương", "tham_so": dict(b)}]


#: 24/12/2026: dải ngưỡng quyết định của đề tài dự báo thử — khớp câu `_chuoi_da_chot.dien_sap_g4` điền vào SAP §4
NGUONG_DCA_DO_GA = [0.1, 0.2, 0.3, 0.4]


def phan_tich_theo_thiet_ke(thiet_ke: str) -> list:
    """Đặc tả phủ ĐỦ SAP khuôn run_g4_auto cho chuỗi thử G0→G5 (cột record_id · age · sex · exposure_var ·
    primary_outcome; định tính thêm transcript_id) — theo khuôn hồ sơ g6 của giả lập trọn vòng (gia_lap_dinh_ky)."""
    neo_9 = [("dn_thay_the", "Định nghĩa thay thế"), ("theo_de_cuong", "Đã xác định trong đề cương")]

    def _ke_thua(chinh: dict, them: list) -> list:
        ts = chinh["tham_so"]
        return [chinh, {"id": "nc_tuoi", "vai": "nhom_con", "sap_muc": "§7", "mo_ta": "Nhóm nhỏ: dưới 65 tuổi",
                        "sap_neo": "Nhóm nhỏ tiền định", "tham_so": dict(ts, loc="age < 65")}, *them]

    if thiet_ke in ("rct", "cohort", "case_control"):
        return phan_tich_chuoi_that()
    if thiet_ke == "cross_sectional":
        return phan_tich_chuoi_that(bien_co_hiem=None)
    if thiet_ke in ("diagnostic", "prediction"):
        ts = ({"loai_dac_thu": "chan_doan", "tham_chieu": "primary_outcome", "chi_so": "exposure_var", "nguong": 1}
              if thiet_ke == "diagnostic" else {"loai_dac_thu": "du_bao", "outcome": "primary_outcome",
                                                "covariates": ["exposure_var", "age"],
                                                "nguong_quyet_dinh": NGUONG_DCA_DO_GA})
        chinh = {"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "phân tích chính theo SAP §4", "tham_so": ts}
        ds = _ke_thua(chinh, [{"id": i, "vai": "do_nhay", "sap_muc": "§9", "mo_ta": neo, "sap_neo": neo,
                               "tham_so": dict(ts)} for i, neo in [*neo_9, ("cc_vs_mi", "Complete case vs MI")]])
        if thiet_ke == "prediction":  # 25/12/2026: SAP §7 báo hiệu năng của CÙNG mô hình ở từng phân nhóm, không lọc
            ds[1].update(mo_ta="Nhóm nhỏ tiền định: hiệu năng của cùng mô hình theo nhóm tuổi",
                         tham_so={**{k: v for k, v in ts.items() if k != "nguong_quyet_dinh"},
                                  "hieu_nang_theo": ["age"]})
        return ds
    if thiet_ke == "sr_ma":
        ts = {"loai_dac_thu": "gop", "nhan_nghien_cuu": "record_id", "su_kien_can_thiep": "primary_outcome",
              "n_can_thiep": "age", "su_kien_chung": "exposure_var", "n_chung": "age"}
        chinh = {"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "gộp hiệu ứng ngẫu nhiên", "tham_so": ts}
        return _ke_thua(chinh, [
            {"id": "co_dinh", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "hiệu ứng cố định",
             "sap_neo": "Hiệu ứng cố định so với hiệu ứng ngẫu nhiên", "tham_so": dict(ts, mo_hinh="co_dinh")},
            {"id": "theo_de_cuong", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "độ nhạy theo đề cương",
             "sap_neo": "Đã xác định trong đề cương", "tham_so": dict(ts)}])
    if thiet_ke == "qualitative":
        ts = {"loai_dac_thu": "dinh_tinh", "chu_de": "transcript_id"}
        return [{"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "tần suất chủ đề đã mã hoá", "tham_so": ts},
                *[{"id": f"tt_{k}", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": f"bằng chứng {k}",
                   "sap_neo": k.capitalize(), "tham_so": {"bang_chung": k}}
                  for k in ("credibility", "transferability", "dependability")],
                {"id": "hai_nguoi_ma", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "kappa hai người mã hoá",
                 "sap_neo": "Confirmability", "tham_so": dict(ts, chu_de_nguoi_2="transcript_id")}]
    raise AssertionError(f"đồ gá chưa có đặc tả cho thiết kế {thiet_ke!r} — thêm theo hồ sơ giả lập")


def ghi_theo_g1(d: Path, study: Optional[str] = None) -> dict:
    """ghi() với đặc tả theo design_code của G1_checkpoint.json (chuỗi thử G0→G5)."""
    tk = json.loads((Path(d) / "G1_checkpoint.json").read_text(encoding="utf-8")).get("design_code")
    return ghi(d, study, phan_tich=phan_tich_theo_thiet_ke(str(tk)))


def co_nguon_goc(tom: dict, d: Path) -> dict:
    """Bản sao tóm tắt `tom` mang `data_lock` của ĐÚNG bộ khoá hiện hành (sha256 manifest + sha256 đo lúc chạy) — cho
    test tự ghi tóm tắt kết quả để kiểm phần KHÁC của cổng, không phải kiểm G6-AUTO-14."""
    _p, man = _manifest(Path(d))
    tep = Path(str(man.get("locked_dataset_path") or ""))
    tep = tep if tep.is_absolute() else Path(d) / tep
    assert tep.is_file(), "đồ gá chưa có dữ liệu khoá — gọi ghi() trước"
    return {**tom, "data_lock": {**(tom.get("data_lock") or {}), "sha256": man.get("sha256"),
                                 "sha256_do_luc_chay": _sha(tep)}}
