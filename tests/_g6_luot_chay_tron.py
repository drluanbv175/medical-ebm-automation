"""Đồ gá dùng chung (05/12/2026): một lượt chạy TRỌN SAP hợp lệ cho đề tài thử — điều kiện G6-AUTO-13 + G6-AUTO-14.

Từ 05/12/2026 (phương án (b) cổng G6, bác sĩ duyệt nguyên văn: «Nâng cấp hệ thống với các đè xuất và thực hiện phướng án
được khuyến nghị…») cổng G6 chỉ tới READY/PASS khi:
- G6-AUTO-13: có chỉ mục `G6_SAP_ket_qua.json` của lượt chạy theo ĐÚNG đặc tả hiện hành đã DUYỆT, mọi phân tích DA_CHAY;
- G6-AUTO-14: mọi kết quả ghi sha256 đo lúc chạy = manifest khoá LOCKED_FOR_ANALYSIS = tệp khoá đo lại.
Đồ gá nào giả lập một đề tài «G6 đã xong phần máy» (tới READY hay PASS) phải mang trạng thái đó cho thật — không nới
assertion, không tắt luật trong test (cùng tinh thần `_so_cai_g4_thu.py`).

`ghi(d)` soạn đặc tả bằng ĐÚNG `chay_sap_g6.kiem_dac_ta` (đặc tả lỗi ⇒ AssertionError kèm lỗi để đồ gá tự sửa, không
ghi âm thầm), duyệt bằng dấu đặc tả (đề tài thử trong thư mục tạm), dùng manifest khoá sẵn có của đồ gá — chưa có thì
khoá một tệp dữ liệu thử nhỏ — rồi ghi chỉ mục đúng khuôn `chay_sap_g6 chay`. Đồ gá muốn phép tính THẬT thì gọi
`chay_sap_g6.main(["chay", …])` như tests/test_g6_auto_13_14_chay_tron_sap_nguon_goc_20261205.py; mô-đun này chỉ dựng
trạng thái cho các test kiểm phần KHÁC của cổng (script, xác nhận người, họ mô hình…). Dữ liệu giả, không PII.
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


def ghi(d: Path, study: Optional[str] = None, phan_tich: Optional[list] = None, outcome: str = "diem") -> dict:
    """Ghi đặc tả đã duyệt + chỉ mục chạy TRỌN SAP cho đề tài thử ở `d`. Trả đặc tả.

    `phan_tich` mặc định: MỘT phân tích chính `outcome` neo vào dòng phân tích chính SAP §4. SAP của đồ gá khai thêm
    phân tích bắt buộc (phụ, độ nhạy §9, dữ liệu thiếu §6…) thì truyền `phan_tich` phủ đủ — kiem_dac_ta báo thiếu gì."""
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
    dem = {t: sum(1 for x in ket if x["trang_thai"] == t) for t in ("DA_CHAY", "DA_KIEM")}
    chi_muc = {"study": study, "chay_luc": datetime.now().isoformat(timespec="seconds"),
               "dac_ta": {"tep": CS6.TEP_DAC_TA, "dau": k["dau"], "duyet": k["duyet"], "sha256_sap": dt["sha256_sap"]},
               "du_lieu_khoa": {"tep": tep.relative_to(d).as_posix() if tep.is_relative_to(d) else tep.name,
                                "sha256": _sha(tep)},
               "kiem_cheo": False, "phan_tich": ket,
               "dem": {"DA_CHAY": dem["DA_CHAY"], "LOI": 0, "CHUA_TU_DONG": 0,
                       **({"DA_KIEM": dem["DA_KIEM"]} if dem["DA_KIEM"] else {})}, "canh_bao": [],
               "ghi_chu": "chỉ mục THỬ của đồ gá _g6_luot_chay_tron — dữ liệu giả"}
    (d / CS6.TEP_KQ_JSON).write_text(json.dumps(chi_muc, ensure_ascii=False, indent=1), encoding="utf-8",
                                     newline="\n")
    return dt


def phan_tich_chuoi_that(outcome: str = "primary_outcome", group: str = "exposure_var",
                         bien_co_hiem: Optional[str] = "mo_ta_chinh_xac", so_bo_gan: int = 20) -> list:
    """Đặc tả phủ ĐỦ SAP khuôn run_g4_auto của chuỗi thử G0→G5 định lượng (rct/cohort/case_control): chính §4, nhóm con
    tiền định §7 (tuổi <65), ba phân tích độ nhạy §9 (định nghĩa thay thế · complete case vs MI với đúng m của §6 ·
    theo đề cương). `bien_co_hiem` = phương pháp SAP §5 (None khi SAP không khai). kiem_dac_ta báo nếu SAP đổi khuôn."""
    b = {"outcome": outcome, "group": group, **({"bien_co_hiem": bien_co_hiem} if bien_co_hiem else {})}
    return [{"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "phân tích chính theo SAP §4",
             "tham_so": dict(b)},
            {"id": "nc_tuoi", "vai": "nhom_con", "sap_muc": "§7", "mo_ta": "nhóm con tiền định theo tuổi",
             "sap_neo": "Nhóm nhỏ tiền định", "tham_so": dict(b, loc="age < 65")},
            {"id": "dn_thay_the", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "định nghĩa thay thế",
             "sap_neo": "Định nghĩa thay thế", "tham_so": dict(b)},
            {"id": "cc_vs_mi", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "complete case so với gán đa trị",
             "sap_neo": "Complete case vs MI", "tham_so": dict(b, n_imputations=so_bo_gan)},
            {"id": "theo_de_cuong", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "độ nhạy theo đề cương",
             "sap_neo": "Đã xác định trong đề cương", "tham_so": dict(b)}]


def phan_tich_theo_thiet_ke(thiet_ke: str) -> list:
    """Đặc tả phủ ĐỦ SAP khuôn run_g4_auto cho chuỗi thử G0→G5 (cột record_id · age · sex · exposure_var ·
    primary_outcome; định tính thêm transcript_id) — theo khuôn hồ sơ g6 của giả lập trọn vòng (gia_lap_dinh_ky)."""
    neo_9 = [("dn_thay_the", "Định nghĩa thay thế"), ("theo_de_cuong", "Đã xác định trong đề cương")]

    def _ke_thua(chinh: dict, them: list) -> list:
        ts = chinh["tham_so"]
        return [chinh, {"id": "nc_tuoi", "vai": "nhom_con", "sap_muc": "§7", "mo_ta": "nhóm con tiền định theo tuổi",
                        "sap_neo": "Nhóm nhỏ tiền định", "tham_so": dict(ts, loc="age < 65")}, *them]

    if thiet_ke in ("rct", "cohort", "case_control"):
        return phan_tich_chuoi_that()
    if thiet_ke == "cross_sectional":
        return phan_tich_chuoi_that(bien_co_hiem=None)
    if thiet_ke in ("diagnostic", "prediction"):
        ts = ({"loai_dac_thu": "chan_doan", "tham_chieu": "primary_outcome", "chi_so": "age", "nguong": 45}
              if thiet_ke == "diagnostic" else {"loai_dac_thu": "du_bao", "outcome": "primary_outcome",
                                                "covariates": ["age"]})
        chinh = {"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "phân tích chính theo SAP §4", "tham_so": ts}
        return _ke_thua(chinh, [{"id": i, "vai": "do_nhay", "sap_muc": "§9", "mo_ta": neo, "sap_neo": neo,
                                 "tham_so": dict(ts)} for i, neo in [*neo_9, ("cc_vs_mi", "Complete case vs MI")]])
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
