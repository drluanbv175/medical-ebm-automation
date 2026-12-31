#!/usr/bin/env python3
"""Tự sinh BIỂU ĐỒ KẾT QUẢ G6 theo đặc tả SAP + dữ liệu ĐÃ KHOÁ (chặng 6b chương trình biểu đồ, bác sĩ 21/11/2026:
«tất cả vấn đề trong hệ thống nghiên cứu y khoa phải đạt sự toàn diện, tự động tốt nhất»).

Chạy TỰ ĐỘNG cuối `chay_sap_g6.py chay` (bỏ bằng `--khong-ve`) hoặc độc lập:
  python3 tools/hinh_g6.py --study <mã> [--ngon-ngu vi|en] [--json]

Mỗi phân tích của đặc tả `G6_DAC_TA_SAP.json` (trừ mục «chua_tu_dong») sinh hình đúng loại kết cục × phơi nhiễm, trên
CÙNG quần thể phân tích (dữ liệu khoá + biến phái sinh đã duyệt + bộ lọc `loc` — đúng hàm `_doc_df_khoa` mà phân tích
đặc thù dùng; bỏ ca thiếu theo từng hình):
  kết cục nhị phân × nhóm phân loại      → cột tỷ lệ + KTC 95%
  kết cục nhị phân × phơi nhiễm liên tục  → spline bậc ba giới hạn (logistic, hiệu chỉnh hiệp biến)
  kết cục thứ tự × phơi nhiễm liên tục    → xác suất dự báo logistic tỷ lệ chênh
  kết cục thứ tự × nhóm phân loại         → phân bố các mức theo nhóm (thanh phân kỳ)
  kết cục liên tục × nhóm phân loại       → hộp theo nhóm; × phơi nhiễm liên tục → spline tuyến tính
  kết cục liên tục (phân tích chính)      → bốn đồ thị chẩn đoán hồi quy tuyến tính
  thời gian + biến cố                     → Kaplan–Meier (+ log(−log S) cho phân tích chính có nhóm)
  tỷ lệ mô tả (ty_le)                     → cột tỷ lệ các chỉ số; các phân tích một tỷ lệ gộp lại thành biểu đồ
                                            của từng mục tiêu và biểu đồ nhóm nhỏ, đúng khung của đề cương
  chẩn đoán mô hình logistic hai mức      → hiệu chuẩn trên chính mẫu phân tích
  đặc thù: chẩn đoán → ROC + phân bố + Fagan · dự báo → hiệu chuẩn + ROC + DCA · gộp → forest (+ phễu khi ≥ 10, bỏ
  từng nghiên cứu) · kinh tế → mặt phẳng CE + CEAC (CÙNG các lần lặp bootstrap, cùng hạt giống của G6)
Thêm: forest ước lượng thô/hiệu chỉnh từ chỉ mục G6; kiểu dữ liệu thiếu của các biến phân tích chính; cuối cùng kiểm
thư mục theo danh mục thiết kế (`ve_bieu_do.kiem_thu_muc`) — hình bắt buộc còn thiếu (vd sơ đồ luồng cần số sàng
lọc thật) được LIỆT KÊ, không tự bịa.

Kết quả: `exports/<mã>/bieu-bang/g6-<id>-<loại>.png|pdf|json` + `G6_bieu_do.json`. Một hình lỗi KHÔNG làm hỏng các hình
khác và không đổi kết quả thống kê. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

THU_MUC = "bieu-bang"
TEP_KQ = "G6_bieu_do.json"
MAX_NHOM = 8
#: `cach_gop` của đặc tả → (phương pháp của `bieu_do_gop`, KTC Hartung–Knapp?, tên trong tiêu đề hình) — hình phải mang
#: đúng cách gộp của bảng G6 (23/12/2026: Q quanh RR Mantel–Haenszel; 24/12/2026: REML, Hartung–Knapp)
CACH_GOP_HINH = {
    "nghich_dao": ("DL", False, "hiệu ứng ngẫu nhiên DerSimonian–Laird"),
    "mantel_haenszel": ("DL-MH", False, "hiệu ứng ngẫu nhiên, Q quanh RR Mantel–Haenszel"),
    "reml": ("REML", False, "hiệu ứng ngẫu nhiên REML"),
    "reml_hk": ("REML", True, "hiệu ứng ngẫu nhiên REML, khoảng tin cậy Hartung–Knapp"),
    "dl_hk": ("DL", True, "hiệu ứng ngẫu nhiên DerSimonian–Laird, khoảng tin cậy Hartung–Knapp"),
}
CAN_KIEM = "Cần bác sĩ kiểm chứng."


def _ten_tep(pid: str, loai: str) -> str:
    return "g6-" + re.sub(r"[^A-Za-z0-9]+", "-", f"{pid}-{loai}").strip("-").lower()


def _nap_mac_dinh(study: str, can: Sequence[str], loc: Optional[str]):
    import phan_tich_thiet_ke_dac_thu as PT  # noqa: PLC0415

    df, _csv, _man = PT._doc_df_khoa(study, list(dict.fromkeys(c for c in can if c)), loc)
    return df


def loai_bien(s) -> str:
    """nhi_phan (chỉ 0/1) · phan_loai (≤ 8 giá trị, hoặc không phải số) · lien_tuc."""
    import pandas as pd  # noqa: PLC0415

    v = s.dropna()
    so = pd.to_numeric(v, errors="coerce")
    if so.isna().any():
        return "phan_loai"
    u = set(so.unique().tolist())
    if u <= {0, 1}:
        return "nhi_phan"
    if len(u) <= MAX_NHOM and all(float(x).is_integer() for x in u):
        return "phan_loai"
    return "lien_tuc"


def _ma_tran_kem(df, cov: Sequence[str], phan_loai: Sequence[str]):
    """Hiệp biến → ma trận số: biến phân loại (khai trong hiep_bien_phan_loai hoặc không phải số) mã hoá giả, bỏ mức
    đầu (tham chiếu); trả (ma trận hoặc None, tên cột)."""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    cot, ten = [], []
    for c in cov:
        s = df[c]
        if c in phan_loai or pd.to_numeric(s, errors="coerce").isna().any():
            muc = sorted(s.astype(str).unique().tolist())
            for m in muc[1:]:
                cot.append((s.astype(str) == m).astype(float).to_numpy())
                ten.append(f"{c}={m}")
        else:
            cot.append(pd.to_numeric(s).astype(float).to_numpy())
            ten.append(c)
    return (np.column_stack(cot) if cot else None), ten


def _dong(df) -> List[Dict[str, str]]:
    return [{k: ("" if (v is None or (isinstance(v, float) and v != v)) else (str(int(v)) if isinstance(v, float) and
                                                                              v.is_integer() else str(v)))
             for k, v in r.items()} for r in df.to_dict("records")]


TIEN_TO_ROB = ("rob", "quadas")   # cột đánh giá nguy cơ sai lệch trong bộ dữ liệu trích xuất của tổng quan


def _la_vai(x: str) -> bool:
    """«KẾT CỤC CHÍNH», «PHƠI NHIỄM»: cụm viết hoa hết, từ hai chữ, có dấu tiếng Việt, không có chữ số."""
    x = x.strip()
    return (6 <= len(x) <= 60 and x == x.upper() and " " in x and bool(re.search(r"[À-Ỹ]", x))
            and not re.search(r"\d", x))


def _bo_vai_trong_ngoac(m: "re.Match[str]") -> str:
    """Bỏ phần vai ở đầu hoặc cuối ngoặc, giữ phần còn lại: «(KẾT CỤC CHÍNH: xuất huyết tiêu hoá trên)», «(%, PHƠI
    NHIỄM)». 25/12/2026: bỏ cả ngoặc làm mất đơn vị «%» của phơi nhiễm, còn ngoặc có dấu hai chấm thì giữ nguyên vai."""
    trong = m[1]
    while True:
        dau = re.match(r"(.+?)\s*[—–:;,]\s+", trong)
        cuoi = re.search(r"\s*[—–:;,]\s+([^—–:;,]+)$", trong)
        if dau and _la_vai(dau[1]):
            trong = trong[dau.end():]
        elif cuoi and _la_vai(cuoi[1]):
            trong = trong[:cuoi.start()]
        else:
            break
    return "" if _la_vai(trong) else m[0].replace(m[1], trong)


def bo_nhan_vai(t: Any) -> str:
    """Nhãn từ điển bỏ phần ghi cho người nhập liệu: vai viết hoa trong ngoặc («(KẾT CỤC CHÍNH)», «(XÉT NGHIỆM CẦN ĐÁNH
    GIÁ)») và «máy tự tính». 24/12/2026: hai chuỗi này đi nguyên vào cột bảng, tên hình và Tóm tắt của bài."""
    s = re.sub(r"\s*\(([^()]+)\)", _bo_vai_trong_ngoac, unicodedata.normalize("NFC", str(t or "")))
    s = re.sub(r"\s*(?:[—–;,-]\s*máy tự tính(?=\))|\(máy tự tính\))", "", s).strip()
    # 27/12/2026: «KẾT CỤC CHÍNH — được xét nghiệm đủ…»: vai đứng ĐẦU nhãn, ngoài ngoặc, cũng in nguyên lên trục hình
    dau = re.match(r"([^—–:]+?)\s*[—–:]\s+(?=\S)", s)
    if dau and _la_vai(dau[1]):
        import chuan_trinh_bay as CTB  # noqa: PLC0415

        s = CTB.hoa_dau(s[dau.end():])
    return s


def _nhan_tu_dien(d: Path, study: str) -> Dict[str, Dict[str, Any]]:
    """{trường: {"nhan": nhãn, "ma": {mã: nhãn}}} từ từ điển G5 của đề tài; không có/không đọc được ⇒ {}."""
    p = Path(d) / f"G5_REDCap_dictionary_{study}.csv"
    if not p.is_file():
        return {}
    try:
        import cau_noi_spss as CN  # noqa: PLC0415

        return {ten: {"nhan": bo_nhan_vai(td.get("nhan")) or ten, "ma": CN.lua_chon(td)}
                for ten, td in CN.doc_tu_dien(p).items()}
    except Exception:  # noqa: BLE001 — từ điển hỏng: dùng giá trị thô (muc_rob nhận chữ «Thấp/Cao…» nếu có)
        return {}


def _giua(nhan: str) -> str:
    """Nhãn đặt giữa chú thích hình: hạ chữ đầu (25/12/2026: «Tỷ lệ Kiểm soát huyết áp tháng 6 theo Nhóm phân bổ»)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    return QD.ha_chu_dau(nhan)


def _nhan_de_tai(d: Path, study: str) -> Dict[str, Dict[str, Any]]:
    """Nhãn mọi biến của đề tài: từ điển G5 + biến phái sinh (`_bien-phai-sinh.csv`). 22/12/2026: hình G6 in tên máy
    (`vao_truoc_0107`) vì chỉ đọc từ điển REDCap, còn biến phân tích phần lớn là biến phái sinh. 25/12/2026: mười một
    nhánh vẽ còn đọc riêng từ điển, nên nhóm là biến phái sinh hiện mã «1» thay nhãn của mã."""
    ra = _nhan_tu_dien(d, study)
    try:
        import bien_phai_sinh as BPS  # noqa: PLC0415

        for b in BPS.doc_dac_ta(Path(d)):
            cu = ra.get(b.ten) or {}
            ra[b.ten] = {"nhan": bo_nhan_vai(b.nhan) or cu.get("nhan") or b.ten,
                         "ma": dict(b.nhan_gia_tri) or cu.get("ma") or {}}
    except Exception:  # noqa: BLE001 — đặc tả hỏng: chốt của bien_phai_sinh báo lỗi riêng, hình vẫn vẽ với tên đã có
        pass
    return ra


#: đại lượng hình tự tính, không có trong từ điển: tên cột → (tiếng Việt, tiếng Anh)
NHAN_TU_TINH = {
    "diem_xu_huong": ("Điểm xu hướng", "Propensity score"),
    "ngay_bien_co_tu_phoi_nhiem": ("Số ngày từ lúc bắt đầu phơi nhiễm đến biến cố",
                                   "Days from exposure start to event"),
    "smr_khu_vuc": ("Tỷ số chuẩn hoá O/E của khu vực", "Standardized ratio (O/E) of the area"),
}
_DON_VI_TRONG_TEN = {"thang": ("tháng", "months"), "tuan": ("tuần", "weeks"), "ngay": ("ngày", "days"),
                     "gio": ("giờ", "hours"), "phut": ("phút", "minutes"), "nam": ("năm", "years")}
_CHU_CHI_MOC = frozenset("lúc tháng tuần ngày năm giờ phút sau tại lần ở vào trước đo thứ".split())


def ten_chung_lan_do(nhan: Sequence[str]) -> str:
    """Tên chung của một đại lượng đo nhiều lần: phần đầu giống nhau của các nhãn, bỏ chữ chỉ mốc ở cuối, kèm đơn vị
    trong ngoặc khi mọi nhãn ghi cùng đơn vị. Các nhãn không cùng phần đầu ⇒ ''. Đuôi chung sau dấu phẩy được giữ:
    «Huyết áp ngày 0, trung bình 2 lần đo (mmHg)» và «… ngày 14, …» ⇒ «Huyết áp, trung bình 2 lần đo (mmHg)»."""
    tach = [re.match(r"^(.*?)(,[^,]*?)?\s*(\([^()]*\))?\s*$", str(x)) for x in nhan]
    if not tach or any(m is None for m in tach):
        return ""
    chung: List[str] = []
    for bo in zip(*(m[1].split() for m in tach)):
        if len(set(bo)) > 1:
            break
        chung.append(bo[0])
    while chung and chung[-1].strip("—–-:,").casefold() in _CHU_CHI_MOC | {""}:
        chung.pop()
    duoi, don_vi = {m[2] for m in tach}, {m[3] for m in tach}
    return (" ".join(chung).rstrip(" —–-:,") + (tach[0][2] if len(duoi) == 1 and tach[0][2] else "")
            + (f" {tach[0][3]}" if len(don_vi) == 1 and tach[0][3] else "")) if chung else ""


def don_vi_thoi_gian(nhan: str, cot: str, ngon_ngu: str = "vi") -> str:
    """Đơn vị của cột thời gian cho trục hoành và trung vị: ngoặc cuối nhãn («… (tháng)»), nhãn «Số tháng …», rồi chữ
    trong tên cột (`thang_theo_doi`). Không nơi nào ghi ⇒ '' (không đoán). 25/12/2026: ba hình sống còn in trục «Thời
    gian» và «Trung vị: 23» không đơn vị."""
    s = unicodedata.normalize("NFC", str(nhan or "")).casefold()
    chu = "|".join(v[0] for v in _DON_VI_TRONG_TEN.values())
    m = re.search(rf"\((?:[^()]*\s)?({chu})\)\s*$", s) or re.match(rf"số ({chu})\b", s)
    k = 0 if ngon_ngu == "vi" else 1
    return next((v[k] for tu, v in _DON_VI_TRONG_TEN.items()
                 if (v[0] == m[1] if m else tu in str(cot).split("_"))), "")


def nhom_theo_ma(gia_tri: Sequence[Any], cot: str, tu_dien: Dict[str, Dict[str, Any]]) -> Tuple[Any, Any]:
    """(nhãn «<biến>: <mức>» của từng người, thứ tự người) xếp theo mã nhóm tăng dần, giữ thứ tự trong nhóm.

    Hàm vẽ sống còn lấy nhóm gặp ĐẦU TIÊN làm nhóm tham chiếu của HR, còn bảng G6 lấy mã nhỏ nhất. 25/12/2026: ở hình
    phân nhóm, người đầu tệp thuộc nhóm mã 1 nên hình in HR «Không» so «Có» = 0,84, ngược chiều hình chính «Có» so
    «Không» = 1,34."""
    import numpy as np  # noqa: PLC0415
    import phan_tich_thiet_ke_dac_thu as PT  # noqa: PLC0415

    ma = [PT._ma_nhom(v.item() if hasattr(v, "item") else v) for v in gia_tri]
    td = tu_dien.get(cot) or {}
    nhan = np.array([f"{td.get('nhan') or cot}: {(td.get('ma') or {}).get(m) or m}" for m in ma], dtype=object)
    return nhan, np.array(sorted(range(len(ma)), key=lambda i: PT.khoa_ma_nhom(ma[i])), dtype=int)


def nhan_tren_hinh(study: str, d: Path, ts: Dict[str, Any], ngon_ngu: str = "vi") -> Dict[str, str]:
    """{tên cột: nhãn} cho chữ trên hình của một phân tích: từ điển và biến phái sinh, biến giả của hiệp biến phân loại,
    đại lượng hình tự tính, và hai cột của dạng dài mà đo lặp dựng ra."""
    td, k = _nhan_de_tai(Path(d), study), 0 if ngon_ngu == "vi" else 1
    ra = {c: str(v.get("nhan") or c) for c, v in td.items()}
    for c in map(str, ts.get("hiep_bien_phan_loai") or []):
        ra.update({f"{c}_{ma}": f"{ra.get(c, c)}: {muc}" for ma, muc in ((td.get(c) or {}).get("ma") or {}).items()})
    ra.update({c: v[k] for c, v in NHAN_TU_TINH.items() if c not in td})
    if ts.get("loai_dac_thu") == "do_lap" and ts.get("cot_lan_do"):
        tt = str(ts.get("thoi_diem") or "")
        dv = next((v[k] for tu, v in _DON_VI_TRONG_TEN.items() if tu in tt.split("_")), "")
        ra[tt] = ("Thời điểm đo", "Time of measurement")[k] + (f" ({dv})" if dv else "")
        ra[str(ts.get("outcome") or "")] = ten_chung_lan_do([ra.get(str(c), "") for c in ts["cot_lan_do"]]) or (
            "Kết cục đo lặp", "Repeated outcome")[k]
    return ra


def _hinh_rob(study: str, df_day, df, cot_ten: str, kq_f: Dict[str, Any], thu_muc: Path, them: Callable,
              ra: List[Dict[str, Any]], ngon_ngu: str) -> None:
    """Biểu đồ nguy cơ sai lệch (traffic light + thanh tổng hợp có trọng số = trọng số forest) khi bộ dữ liệu tổng
    quan có cột RoB (`rob*`, `quadas*`); mã → nhãn theo từ điển G5. Lỗi ⇒ một dòng LỖI riêng, không làm mất forest."""
    cot = [c for c in getattr(df_day, "columns", []) if str(c).lower().startswith(TIEN_TO_ROB)]
    if not cot:
        return
    import bieu_do_bao_cao as BB  # noqa: PLC0415

    try:
        td = _nhan_de_tai(thu_muc.parent, study)
        w = {str(x.get("nghien_cuu")): x.get("trong_so_pt") for x in kq_f.get("nghien_cuu") or []}
        dong = []
        for i in df.index:
            ten_ncuu = str(df.loc[i, cot_ten])
            r: Dict[str, str] = {"nghien_cuu": ten_ncuu}
            for c in cot:
                v = df_day.loc[i, c]
                ma = str(int(v)) if isinstance(v, float) and v == v and v.is_integer() else str(v)
                r[(td.get(c) or {}).get("nhan") or c] = ((td.get(c) or {}).get("ma") or {}).get(ma, ma)
            if w.get(ten_ncuu) is not None:
                r["trong_so"] = str(w[ten_ncuu])
            dong.append(r)
        cong_cu = "QUADAS" if any(str(c).lower().startswith("quadas") for c in cot) else (
            "RoB 2" if any(str(c).lower().startswith("rob2") for c in cot) else "")
        BB.ve_rob(dong, them("rob", "Nguy cơ sai lệch theo nghiên cứu (trọng số như forest)"), cong_cu, ngon_ngu)
    except Exception as e:  # noqa: BLE001
        ra.pop()  # bỏ bản ghi «sẽ vẽ» vừa thêm, thay bằng dòng LỖI
        ra.append({"loai": "rob", "trang_thai": "LOI", "ly_do": f"{type(e).__name__}: {str(e)[:300]}"})


def _loi_ich_rong_hieu_chinh(d: Path, nguong: List[float], bieu_kien: List[float]) -> Optional[List[float]]:
    """Lợi ích ròng sau hiệu chỉnh lạc quan của ĐÚNG mô hình đang vẽ: tóm tắt G6 có bootstrap, cùng dải ngưỡng và cùng
    lợi ích ròng biểu kiến ở mọi ngưỡng (bootstrap thường là một độ nhạy riêng của SAP §9). Không có ⇒ None."""
    import json  # noqa: PLC0415

    for f in sorted(Path(d).glob("G6*_analysis_summary.json")):
        try:
            dt = json.loads(f.read_text(encoding="utf-8"))["dac_thu"]
            hc, dc = dt["bootstrap"]["loi_ich_rong_hieu_chinh"], dt["duong_cong_quyet_dinh"]
            if dc["nguong"] == nguong and len(hc) == len(nguong) and all(
                    abs(a - b) < 1e-9 for a, b in zip(dc["mo_hinh"], bieu_kien, strict=True)):
                return [float(v) for v in hc]
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return None


def _auc_g6(d: Path, pt: Dict[str, Any], khoa: str, y, x) -> Dict[str, Any]:
    """{"auc", "ci_95"} mà bảng kết quả của đúng phân tích này in (25/12/2026): khoá `khoa` trong tệp tóm tắt G6; chưa
    có tệp ⇒ tính bằng chính hàm của G6. Hình không tính khoảng tin cậy theo cách riêng."""
    import json  # noqa: PLC0415

    import chay_sap_g6 as CSG  # noqa: PLC0415
    import phan_tich_thiet_ke_dac_thu as PT  # noqa: PLC0415

    try:
        tep = Path(d) / f"{CSG.gate_cua(pt)}_analysis_summary.json"
        k = json.loads(tep.read_text(encoding="utf-8"))["dac_thu"][khoa]
        return {"auc": float(k["auc"]), "ci_95": [float(v) for v in k["ci_95"]]}
    except (OSError, ValueError, KeyError, TypeError):
        return PT.auc_mann_whitney([int(v) for v in y], [float(v) for v in x])


def hinh_cua_phan_tich(study: str, pt: Dict[str, Any], thu_muc: Path, nap: Callable,
                       ngon_ngu: str = "vi", thiet_ke: Optional[str] = None,
                       tu_doi_chung: Optional[Dict[str, str]] = None) -> List[Dict]:
    """Sinh mọi hình của MỘT phân tích; trả danh sách {tep, loai, mo_ta} (ném lỗi nếu không vẽ được). `thiet_ke`
    bệnh–chứng ⇒ cột là tỷ lệ PHƠI NHIỄM ở nhóm ca và nhóm chứng (24/12/2026: tỷ lệ ca theo phơi nhiễm do cách chọn mẫu
    ấn định, không phải kết quả); `tu_doi_chung` (`bien_the_thiet_ke.tu_doi_chung`) ⇒ hai cột là cửa sổ nguy cơ và cửa
    sổ đối chứng của cùng những người bệnh, không có nhóm chứng. Chữ trên hình và chú thích dùng nhãn của biến, không
    dùng tên cột (`nhan_tren_hinh`)."""
    import bieu_do_chung as BC  # noqa: PLC0415

    with BC.dung_nhan_bien(nhan_tren_hinh(study, Path(thu_muc).parent, pt.get("tham_so") or {}, ngon_ngu)):
        return [{**h, "mo_ta": BC.thay_ten_cot(h["mo_ta"])} if h.get("mo_ta") else h
                for h in _ve_phan_tich(study, pt, thu_muc, nap, ngon_ngu, thiet_ke, tu_doi_chung)]


_CHU_LIEU_DAP_UNG = re.compile(r"spline|phi tuyến|đáp ứng[ –-]+liều|liều[ –-]+đáp ứng|dose.?response", re.I)


def _sap_hua_duong_cong(d: Path) -> Optional[bool]:
    """Kế hoạch phân tích đã khoá có hứa đường cong liều–đáp ứng không; chưa có hợp đồng SAP ⇒ None (không biết)."""
    tep = sorted(Path(d).glob("G4_SAP_CONTRACT_*.json"))
    if not tep:
        return None
    try:
        return bool(_CHU_LIEU_DAP_UNG.search(json.dumps(json.loads(tep[0].read_text(encoding="utf-8")).get("noi_dung")
                                                        or {}, ensure_ascii=False)))
    except (OSError, ValueError, AttributeError):
        return None


def _dau_vao_duong_cong(ts: Dict[str, Any]) -> str:
    """Những gì quyết định đường cong liều–đáp ứng: cùng người, cùng biến, cùng thước đo, cùng cụm ⇒ cùng một hình."""
    return json.dumps([ts.get("outcome"), ts.get("group"), sorted(ts.get("covariates") or []),
                       str(ts.get("loc") or "").strip(), ts.get("outcome_type") or "auto", ts.get("cot_cum"),
                       sorted(ts.get("hiep_bien_phan_loai") or [])], ensure_ascii=False)


def _khong_ve_spline(ts: Dict[str, Any], da_ve: Any = None) -> str:
    """Lý do không vẽ đường cong liều–đáp ứng; được vẽ ⇒ "". `da_ve`: phân tích đã vẽ đúng đường cong này.

    27/12/2026 (diễn tập BTM): đường cong của một trong nhiều biến giải thích ngang hàng không trả lời câu hỏi nào của
    đề tài; độ nhạy chỉ dịch giá trị gán thì hình (vẽ trên người đủ dữ liệu) giống hệt hình của phân tích gốc. Độ nhạy
    đổi người, đổi biến hay đổi phơi nhiễm vẫn có hình riêng."""
    if da_ve:
        return f"đường cong trùng hình của phân tích «{da_ve}»: cùng người, cùng biến, cùng thước đo"
    if ts.get("quy_tac_epv"):
        return ("mô hình gồm nhiều biến giải thích ngang hàng, chọn theo quy tắc của SAP; không biến nào là phơi nhiễm "
                "chính")
    return ""


def _ve_phan_tich(study: str, pt: Dict[str, Any], thu_muc: Path, nap: Callable, ngon_ngu: str,
                  thiet_ke: Optional[str], tu_doi_chung: Optional[Dict[str, str]]) -> List[Dict]:
    """Thân của `hinh_cua_phan_tich`: chọn và vẽ hình theo loại phân tích."""
    import numpy as np  # noqa: PLC0415
    from dien_giai_ket_qua import THIET_KE_HIEU_SO_NGUY_CO  # noqa: PLC0415

    ts = pt.get("tham_so") or {}
    pid, vai = pt["id"], pt.get("vai")
    loc = ts.get("loc")
    ra: List[Dict[str, Any]] = []

    def _them(loai: str, mo_ta: str):
        ra.append({"tep": f"{THU_MUC}/{_ten_tep(pid, loai)}.png", "loai": loai, "mo_ta": mo_ta})
        return thu_muc / _ten_tep(pid, loai)

    if ts.get("loai_bo_sung") == "chan_doan_logistic":
        import bieu_do_chan_doan as CD  # noqa: PLC0415
        import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

        ch = ts.get("cau_hinh") or {}
        df = nap(study, PSB.cot_can("chan_doan_logistic", ch), loc)
        # đúng bộ biến của mô hình đã chạy, như bảng
        ch, _nk, dung = PSB.mo_hinh_duoc_chan_doan(df, ch, PSB._df_chon_mo_hinh(study, "chan_doan_logistic", ch, loc))
        kq = {"khong_chay": dung} if dung else PSB.chan_doan_logistic(df, ch)
        if kq.get("khong_chay"):
            return [{"loai": "hieu-chuan", "trang_thai": "KHONG_CAN", "ly_do": kq["khong_chay"]["ly_do"]}]
        mh = PSB.khop_logistic_chan_doan(df, ch)  # đúng mô hình, đúng người của bảng
        CD.ve_hieu_chuan(mh["y"].to_numpy(), mh["khop"](mh["X"])[0].predict().astype(float),
                         _them("hieu-chuan", "Hiệu chuẩn trên mẫu phân tích của mô hình logistic hai mức"), "",
                         int(ch.get("so_nhom") or 10), ngon_ngu, noi_bo=True)
        return ra

    dac_thu = ts.get("loai_dac_thu")
    if dac_thu:
        import phan_tich_thiet_ke_dac_thu as PT  # noqa: PLC0415

        if dac_thu in PT.LOAI_CO_HIEP_BIEN and ts.get("covariates"):
            # 23/12/2026: cùng người, cùng biến giả với lượt G6 (`PT.mo_hiep_bien`) — hình không tự tính mã nhiều mức
            # như số đo, nhóm con không dừng vì hiệp biến hằng sau lọc
            import pandas as pd  # noqa: PLC0415

            cot_g6 = list(dict.fromkeys(PT.cot_can(dac_thu, ts)))
            # 25/12/2026: cột phân nhóm của bảng hiệu năng đi kèm, ô thiếu không loại người khỏi mô hình (như G6)
            cot_kem = [c for c in ts.get("hieu_nang_theo") or [] if c not in cot_g6]
            dong_g6, ts, _goc, _bang, _bo = PT.mo_hiep_bien(
                nap(study, cot_g6 + cot_kem, loc)[cot_g6 + cot_kem].dropna(subset=cot_g6).to_dict("records"), ts)
            bang_g6 = pd.DataFrame(dong_g6)

            def nap(_study, _cot, _loc):
                return bang_g6
        if dac_thu == "chan_doan":
            import bieu_do_chan_doan as CD  # noqa: PLC0415

            y_ten, x_ten, ng = ts["tham_chieu"], ts["chi_so"], float(ts["nguong"])
            df = nap(study, [y_ten, x_ten], loc)[[y_ten, x_ten]].dropna()
            y = np.array(PT.ma_01(df[y_ten].tolist(), y_ten, "chẩn đoán — chuẩn tham chiếu"))
            x = df[x_ten].astype(float).to_numpy()
            # 24/12/2026: tên hình và trục mang nhãn từ điển, không mang tên cột («ROC của fib4»)
            x_nhan = (_nhan_de_tai(thu_muc.parent, study).get(x_ten) or {}).get("nhan") or x_ten
            CD.ve_roc(y, {x_nhan: x}, _them("roc", f"Đường cong ROC của {_giua(x_nhan)}"), ngon_ngu=ngon_ngu,
                      diem_cat=ng, cua_bang={x_nhan: _auc_g6(thu_muc.parent, pt, "auc", y, x)})
            CD.ve_phan_bo(y, x, x_nhan, _them("phan-bo", f"Phân bố {_giua(x_nhan)} theo tình trạng bệnh"), ng, ngon_ngu)
            tp = int(((y == 1) & (x >= ng)).sum())
            fn = int(((y == 1) & (x < ng)).sum())
            fp = int(((y == 0) & (x >= ng)).sum())
            tn = int(((y == 0) & (x < ng)).sum())
            se, sp = tp / max(tp + fn, 1), tn / max(tn + fp, 1)
            if 0 < se < 1 and 0 < sp < 1:
                CD.ve_fagan(float(y.mean()), se / (1 - sp), (1 - se) / sp, _them("fagan", "Toán đồ Fagan"),
                            ngon_ngu)
        elif dac_thu == "du_bao":
            import bieu_do_chan_doan as CD  # noqa: PLC0415

            yt, cov = ts["outcome"], list(ts.get("covariates") or [])
            theo = list(ts.get("hieu_nang_theo") or [])
            cot = list(dict.fromkeys([yt, *cov, *theo]))
            df = nap(study, cot, loc)[cot].dropna(subset=[yt, *cov])
            y = np.array(PT.ma_01(df[yt].tolist(), yt, "dự báo — kết cục"))
            X = np.column_stack([np.ones(len(y)), df[cov].astype(float).to_numpy()])
            b, _ = CD._hoi_quy_logistic(X, y)
            # 25/12/2026: cùng cách xếp hạng với G6 (`diem_tuyen_tinh`), nếu không AUC của mô hình toàn biến phân loại
            # lệch khỏi bảng
            p = 1 / (1 + np.exp(-PT.diem_tuyen_tinh(X, b)))
            for c in theo:  # 25/12/2026: hiệu chuẩn của chính mô hình này ở từng phân nhóm định trước
                from khung_bieu_bang import _thuong_dau  # noqa: PLC0415

                tu_dien = _nhan_de_tai(thu_muc.parent, study).get(c) or {}
                ma = np.array([PT._ma_nhom(v) if v is not None and v == v and str(v).strip() else None
                               for v in df[c].tolist()], dtype=object)
                ten = {m: str((tu_dien.get("ma") or {}).get(m) or m) for m in sorted(
                    {m for m in ma if m is not None}, key=PT.khoa_ma_nhom)}
                dich = _them("hieu-chuan-theo-nhom" + ("" if len(theo) == 1 else f"-{c}"),
                             f"Hiệu chuẩn của cùng mô hình theo {_thuong_dau(str(tu_dien.get('nhan') or c))}")
                try:
                    CD.ve_hieu_chuan_theo_nhom(y, p, ma, dich, ten, ngon_ngu)
                except CD.LoiBieuDo as e:  # phân nhóm quá ít biến cố hoặc quá nhiều mức: bảng số vẫn có, bỏ hình
                    ra[-1] = {"loai": ra[-1]["loai"], "trang_thai": "KHONG_CAN", "ly_do": str(e)[:300]}
            if theo and vai == "nhom_con":
                return ra  # hiệu chuẩn chung, ROC và đường cong quyết định đã vẽ ở phân tích chính
            ten_mh = "Mô hình" if ngon_ngu == "vi" else "Model"
            c_g6 = _auc_g6(thu_muc.parent, pt, "c_statistic", y, p)
            CD.ve_hieu_chuan(y, p, _them("hieu-chuan", "Đường hiệu chuẩn"), "", 10, ngon_ngu, cua_bang=c_g6)
            CD.ve_roc(y, {ten_mh: p}, _them("roc", "ROC mô hình"), danh_dau_youden=False, ngon_ngu=ngon_ngu,
                      cua_bang={ten_mh: c_g6})
            # 24/12/2026: dải ngưỡng của SAP §4, không tự chọn theo phân bố nguy cơ (1% tới phân vị 95) như trước; SAP
            # không định trước đường cong quyết định ⇒ không vẽ. Có bootstrap thì thêm điểm sau hiệu chỉnh lạc quan
            ng = [float(v) for v in ts.get("nguong_quyet_dinh") or []]
            if ng:
                buoc = max(1, round((ng[-1] - ng[0]) * 100))
                day = sorted({round(ng[0] + (ng[-1] - ng[0]) * i / buoc, 6) for i in range(buoc + 1)} | set(ng))
                hc = _loi_ich_rong_hieu_chinh(thu_muc.parent, ng, CD.loi_ich_rong(y, p, ng))
                CD.ve_dca(y, {ten_mh: p}, day,
                          _them("dca", "Đường cong quyết định" + (
                              ", kèm lợi ích ròng sau hiệu chỉnh lạc quan" if hc else "")), ngon_ngu,
                          diem=(ng, hc) if hc else None)
        elif dac_thu == "gop":
            import bieu_do_gop as GP  # noqa: PLC0415

            cot = [ts[k] for k in ("nhan_nghien_cuu", "su_kien_can_thiep", "n_can_thiep", "su_kien_chung", "n_chung")]
            pn = ts.get("phan_nhom")  # 22/11/2026: phân nhóm tiền định SAP §7 — cùng quần thể (bỏ ca thiếu) như G6
            df = nap(study, cot + ([pn] if pn else []), loc)[cot + ([pn] if pn else [])].dropna()
            ma_nhan = ((_nhan_de_tai(thu_muc.parent, study).get(pn) or {}).get("ma") or {}) if pn else {}
            ds = []
            for r in df.to_dict("records"):  # ĐÚNG đầu vào từng nghiên cứu của G6 (_o_rr)
                yi, vi = PT._o_rr(float(r[cot[1]]), float(r[cot[2]]), float(r[cot[3]]), float(r[cot[4]]))
                nhom = ma_nhan.get(PT._ma_nhom(r[pn]), PT._ma_nhom(r[pn])) if pn else ""
                ds.append({"nghien_cuu": str(r[cot[0]]), "nhom": nhom, "yi": yi, "vi": vi, "sei": vi ** 0.5,
                           "su_kien_1": int(r[cot[1]]), "tong_1": int(r[cot[2]]), "su_kien_2": int(r[cot[3]]),
                           "tong_2": int(r[cot[4]])})
            # 23/12/2026: SAP định trước Mantel–Haenszel ⇒ hình dùng cùng Q, I², τ² với bảng G6
            # 24/12/2026: REML và khoảng tin cậy Hartung–Knapp cũng đi thẳng từ đặc tả vào hình
            pp_gop, hk, ten_gop = CACH_GOP_HINH[ts.get("cach_gop") or "nghich_dao"]
            hai_nhanh = ("Can thiệp", "Đối chứng") if ngon_ngu == "vi" else ("Intervention", "Control")
            if pn:  # forest theo phân nhóm (kim cương từng nhóm + Q giữa nhóm như G6); phễu, bỏ từng nghiên cứu: xem
                # phân tích chính — không vẽ lại trùng lặp. Thứ tự phân nhóm theo mã, như bảng §3b của G7
                ma_cua = {PT._ma_nhom(r[pn]): None for r in df.to_dict("records")}
                thu_tu = {ma_nhan.get(m, m): i for i, m in enumerate(sorted(ma_cua, key=PT.khoa_ma_nhom))}
                ds.sort(key=lambda e: thu_tu.get(e["nhom"], len(thu_tu)))
                pn_nhan = (_nhan_de_tai(thu_muc.parent, study).get(pn) or {}).get("nhan") or pn
                GP.ve_forest(ds, "RR",
                             _them("forest-phan-nhom", f"Biểu đồ rừng phân nhóm theo {_giua(pn_nhan)} ({ten_gop})"),
                             pp_gop, hk, ngon_ngu=ngon_ngu, ten_nhanh=hai_nhanh)
                return ra
            kq_f = GP.ve_forest(ds, "RR", _them("forest", f"Biểu đồ rừng ({ten_gop})"), pp_gop, hk, ngon_ngu=ngon_ngu,
                                ten_nhanh=hai_nhanh)
            _hinh_rob(study, nap(study, cot, loc), df, cot[0], kq_f, thu_muc, _them, ra, ngon_ngu)
            if len(ds) >= 3:
                GP.ve_bo_tung_nc(ds, "RR", _them("bo-tung-nc", "Bỏ từng nghiên cứu"), pp_gop, ngon_ngu, hk)
            if len(ds) >= PT.EGGER_K_TOI_THIEU:  # cùng ngưỡng kiểm định Egger của G6 (SAP §5)
                GP.ve_pheu(ds, "RR", _them("pheu", "Biểu đồ phễu"), pp_gop, True, True, ngon_ngu)
        elif dac_thu == "dinh_tinh" and ts.get("chu_de_nguoi_2"):
            return ra  # 24/12/2026: lượt kappa hai người mã hoá — vẽ tần suất chủ đề là lặp hình của lượt chính
        elif dac_thu == "dinh_tinh":
            import bieu_do_bao_cao as BB  # noqa: PLC0415

            cot = ts["chu_de"]
            df = nap(study, [cot], loc)
            BB.ve_chu_de(_dong(df[[cot]]), cot, _them("chu-de", "Số bản gỡ băng mang từng chủ đề (mô tả)"), ngon_ngu)
        elif dac_thu == "chuoi_thoi_gian":  # 04/12/2026: cùng quần thể + cùng β̂ của lượt G6
            import bieu_do_bao_cao as BB  # noqa: PLC0415

            tt, yt = ts["thoi_diem"], ts["outcome"]
            cot = [tt, ts["sau_can_thiep"], yt]
            df = nap(study, cot, loc)[cot].dropna()
            kq = PT.chuoi_thoi_gian(df.to_dict("records"), yt, tt, ts["sau_can_thiep"])
            df = df.astype(float).sort_values(tt)
            BB.ve_chuoi_thoi_gian(df[tt].tolist(), df[yt].tolist(), kq["n_truoc"], kq["he_so"],
                                  _them("chuoi-thoi-gian", "Chuỗi thời gian ngắt quãng: quan sát, hồi quy phân đoạn "
                                                           "và đường phản thực (như G6)"), yt, tt, ngon_ngu)
        elif dac_thu == "truoc_sau":
            # 05/12/2026 (M7 bước 3, lượt trọn vòng ts2): CÙNG quần thể của lượt G6 (người đủ hai lần đo, cùng bộ lọc
            # SAP) — mỗi người hai dòng (lúc vào / lần đo sau). KTC của TỪNG lần đo (Wilson cho tỷ lệ, t cho trung
            # bình); hiệu ghép cặp và KTC của nó KHÔNG đọc được từ hai thanh này ⇒ chú thích nói rõ, số ở bảng G6.
            import bieu_do_mo_ta as MT  # noqa: PLC0415

            tr, sa = ts["truoc"], ts["sau"]
            df = nap(study, [tr, sa], loc)[[tr, sa]].dropna()
            nhi_phan = (ts.get("kieu_ket_cuc") or "lien_tuc") == "nhi_phan"
            vi = ngon_ngu == "vi"
            moc = ("Lúc vào", "Lần đo sau") if vi else ("Baseline", "Follow-up")
            nhan_c = _nhan_de_tai(thu_muc.parent, study)
            ten_do = ten_chung_lan_do([str((nhan_c.get(c) or {}).get("nhan") or c) for c in (tr, sa)]) or sa
            dai = [{"lan_do": m, "gia_tri": (str(int(float(r[c]))) if nhi_phan else repr(float(r[c])))}
                   for r in df.to_dict("records") for m, c in zip(moc, (tr, sa))]
            ten = (f"{ten_do} ở hai lần đo trên cùng người (n = {len(df)} người đủ hai lần đo), KTC 95% của từng lần "
                   "đo; hiệu sau − trước và KTC của nó ở bảng G6") if vi else (
                f"{ten_do} at both measurements in the same people (n = {len(df)} with both), 95% CI per measurement; "
                "paired difference and its CI in the G6 table")
            if nhi_phan:
                MT.ve_cot_ktc(dai, "gia_tri", _them("cot-ktc", ten), muc="1", cot_nhom="lan_do", ktc="wilson",
                              ngon_ngu=ngon_ngu, nhan_bien="Tỷ lệ có kết cục" if vi else "Proportion with outcome")
            else:
                MT.ve_cot_ktc(dai, "gia_tri", _them("cot-ktc", ten), cot_nhom="lan_do", trung_binh=True,
                              ngon_ngu=ngon_ngu, nhan_bien=ten_do)
        elif dac_thu == "do_lap":
            # 06/12/2026 (G6 phương án b — M1 trọn vòng rct_do_lap): CÙNG quần thể của lượt G6 (người có mã + nhóm và
            # ≥ 1 lần đo, giữ mọi lần đo sẵn có — `PT.dai_tu_df_rong` dùng chung với G6). Trung bình kết cục + KTC 95%
            # (t) của TỪNG thời điểm ở mỗi nhóm — mô tả quỹ đạo; hiệu độ dốc nhóm × thời gian và KTC của nó ở bảng G6.
            import bieu_do_chung as BC  # noqa: PLC0415
            import bieu_do_mo_ta as MT  # noqa: PLC0415

            mn, nh, y, t = ts["ma_nguoi"], ts.get("nhom") or None, ts["outcome"], ts["thoi_diem"]
            if PT.dang_rong_do_lap(ts):
                rong = nap(study, [mn, *([nh] if nh else []), *ts["cot_lan_do"]], loc)
                hang, _bo, _tk = PT.dai_tu_df_rong(rong, ts)
            else:
                cot = [mn, *([nh] if nh else []), y, t]
                hang = nap(study, cot, loc)[cot].dropna().to_dict("records")
            ma_nhan = ((_nhan_de_tai(thu_muc.parent, study).get(nh) or {}).get("ma") or {}) if nh else {}
            dai = [{t: format(float(r[t]), "g"), y: repr(float(r[y])),
                    **({"nhom": ma_nhan.get(PT._ma_nhom(r[nh]), PT._ma_nhom(r[nh]))} if nh else {})} for r in hang]
            n_nguoi = len({str(r[mn]) for r in hang})
            ten = BC.thay_ten_cot(y) + ((
                f" theo thời điểm đo ở mỗi nhóm (n = {n_nguoi} người, mọi lần đo sẵn có), trung bình và KTC 95% của "
                "từng thời điểm; hiệu độ dốc nhóm × thời gian và KTC của nó ở bảng G6") if ngon_ngu == "vi" else (
                f" by measurement time in each group (n = {n_nguoi} people, all available measurements), mean and 95% "
                "CI per time point; group × time slope difference and its CI in the G6 table"))
            MT.ve_theo_thoi_gian(dai, t, y, _them("theo-thoi-gian", ten), cot_nhom="nhom" if nh else None,
                                 ngon_ngu=ngon_ngu)
        elif dac_thu == "canh_tranh":
            # 06/12/2026 (G6 phương án b — trọn vòng thuan_tap_canh_tranh): CÙNG quần thể của lượt G6 (ca đầy đủ trên
            # thời gian · mã sự kiện · nhóm · hiệp biến, kiểm hợp lệ bằng ĐÚNG `mo_hinh_canh_tranh.chuan_bi`). Đường tỷ
            # lệ mắc tích luỹ Aalen–Johansen của CẢ HAI loại biến cố theo nhóm — biến cố cạnh tranh không coi là kiểm
            # duyệt; SHR Fine–Gray và KTC của nó ở bảng G6 (không đọc từ đường).
            import bieu_do_song_con as SC  # noqa: PLC0415
            import mo_hinh_canh_tranh as MCT  # noqa: PLC0415

            tg, sk, nh = ts["thoi_gian"], ts["su_kien"], ts["nhom"]
            hb = list(ts.get("covariates") or [])
            cot = [tg, sk, nh, *hb]
            d_ = MCT.chuan_bi(nap(study, cot, loc)[cot].dropna().to_dict("records"), tg, sk, nh, hb)
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            ma_sk = (tu_dien.get(sk) or {}).get("ma") or {}
            vi = ngon_ngu == "vi"
            # nhãn nhóm kèm tên biến («Dùng PPI kéo dài: Có») — «Không/Có» đứng riêng không cho biết nhóm nào
            g_nhan, tt_ = nhom_theo_ma(d_["Z"][:, 0], nh, tu_dien)
            nhan_sk = {c: str(ma_sk.get(str(c)) or (("Biến cố quan tâm" if c == 1 else "Biến cố cạnh tranh") if vi
                                                    else ("Event of interest" if c == 1 else "Competing event")))
                       for c in (1, 2)}
            # 25/12/2026: gọi tên hai loại biến cố, không gọi nhãn của cột mã («Kết cục khi kết thúc theo dõi (BIẾN CỐ —
            # mã nguy cơ cạnh tranh)»)
            hai_sk = [_giua(nhan_sk[c]) for c in (1, 2)]
            ten = (f"Tỷ lệ mắc tích luỹ Aalen–Johansen của {hai_sk[0]} và {hai_sk[1]} theo nhóm (n = {len(d_['t'])}; "
                   "biến cố cạnh tranh không coi là kiểm duyệt); SHR Fine–Gray và KTC 95% ở bảng G6") if vi else (
                f"Aalen–Johansen cumulative incidence of {hai_sk[0]} and {hai_sk[1]} by group (n = {len(d_['t'])}; "
                "competing events not censored); Fine–Gray SHR and 95% CI in the G6 table")
            SC.ve_cif(d_["t"][tt_], d_["ev"][tt_], g_nhan[tt_], _them("cif", ten), nhan_su_kien=nhan_sk,
                      moc=[float(m) for m in ts.get("moc_cif") or []] or None, ngon_ngu=ngon_ngu,
                      don_vi=don_vi_thoi_gian((tu_dien.get(tg) or {}).get("nhan"), tg, ngon_ngu))
        elif dac_thu == "ca_thuan_tap":
            # 17/12/2026 (loại 8/23 — trọn vòng ca–thuần tập): CÙNG quần thể của lượt G6 (ca đầy đủ trên thời gian ·
            # biến cố · cờ tiểu thuần tập · nhóm · hiệp biến, kiểm bằng ĐÚNG `mo_hinh_ca_thuan_tap.chuan_bi`).
            # Kaplan–Meier theo nhóm CHỈ TRONG TIỂU THUẦN TẬP — mẫu ngẫu nhiên của thuần tập nguồn nên đường sống còn
            # không chệch; ca ngoài tiểu thuần tập bị chọn thừa, đưa vào sẽ kéo đường xuống (Sharp 2014). HR có trọng
            # số và KTC ở bảng G6 + forest HR (`_bang_tho_hieu_chinh`), không đọc từ đường.
            import bieu_do_song_con as SC  # noqa: PLC0415
            import mo_hinh_ca_thuan_tap as MCTT  # noqa: PLC0415

            tg, bc, s_, nh = ts["thoi_gian"], ts["bien_co"], ts["tieu_thuan_tap"], ts["nhom"]
            hb = list(ts.get("covariates") or [])
            cot = [tg, bc, s_, nh, *hb]
            d_ = MCTT.chuan_bi(nap(study, cot, loc)[cot].dropna().to_dict("records"), tg, bc, s_, nh,
                               ts["n_thuan_tap"], hb)
            m_ = d_["s"] == 1
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            g_nhan, tt_ = nhom_theo_ma(d_["Z"][m_, 0], nh, tu_dien)
            dv = don_vi_thoi_gian((tu_dien.get(tg) or {}).get("nhan"), tg, ngon_ngu)
            vi = ngon_ngu == "vi"
            ten = (f"Kaplan–Meier theo nhóm trong tiểu thuần tập (n = {int(m_.sum())} người chọn ngẫu nhiên; "
                   f"{d_['n_ca_ngoai']} ca ngoài tiểu thuần tập không vào đường); HR có trọng số và KTC 95% ở bảng G6"
                   ) if vi else (
                f"Kaplan–Meier by group within the subcohort (n = {int(m_.sum())} randomly sampled; "
                f"{d_['n_ca_ngoai']} cases outside the subcohort not plotted); weighted HR and 95% CI in the G6 table")
            t_, e_, g_nhan = d_["t"][m_][tt_], d_["e"][m_].astype(int)[tt_], g_nhan[tt_]
            SC.ve_km(t_, e_, g_nhan, _them("km-tieu-thuan-tap", ten), don_vi=dv, ngon_ngu=ngon_ngu)
            if vai == "chinh":
                SC.ve_loglog(t_, e_, g_nhan, _them("loglog", "log(−log S) trong tiểu thuần tập — giả định nguy cơ tỷ "
                                                             "lệ" if vi else "log(−log S) within the subcohort — "
                                                             "proportional hazards"), dv, ngon_ngu)
        elif dac_thu == "sinh_thai" and vai == "chinh":
            # 17/12/2026 (loại 11/23 — trọn vòng nghiên cứu sinh thái): CÙNG quần thể của lượt G6 (khu vực đủ số ca,
            # số ca kỳ vọng, phơi nhiễm và hiệp biến — kiểm bằng ĐÚNG `mo_hinh_sinh_thai.chuan_bi`, cùng luật từ chối).
            # Phân bố SMR (O/E) của từng khu vực: biến thiên giữa khu vực mà mô hình phải giải thích; tỷ số tỷ suất mỗi
            # Δ và KTC ở bảng G6 + forest (`_bang_tho_hieu_chinh`). Chỉ lượt chính.
            import bieu_do_mo_ta as MT  # noqa: PLC0415
            import mo_hinh_sinh_thai as MST  # noqa: PLC0415

            o_, e_, x_ = ts["outcome"], ts["ky_vong"], ts["phoi_nhiem"]
            cv_ = [str(c) for c in ts.get("covariates") or []]
            cot_ = [o_, e_, x_, *cv_]
            hang = nap(study, cot_, loc)[cot_].dropna().to_dict("records")
            MST.chuan_bi(hang, o_, e_, x_, cv_)
            ten_cot = "smr_khu_vuc"
            dong = [{ten_cot: repr(float(r[o_]) / float(r[e_]))} for r in hang]
            ten = (f"Tỷ số tử vong/mắc chuẩn hoá (SMR = O/E) của từng khu vực (n = {len(dong)} khu vực); tỷ số tỷ suất "
                   "theo phơi nhiễm và KTC 95% ở bảng G6") if ngon_ngu == "vi" else (
                f"Standardized ratio (SMR = O/E) by area (n = {len(dong)} areas); rate ratio by exposure and 95% CI "
                "in the G6 table")
            MT.ve_phan_bo(dong, ten_cot, _them("phan-bo-smr", ten), kieu="hist", ngon_ngu=ngon_ngu,
                          duong_chuan=False, nhan_dem="Số khu vực" if ngon_ngu == "vi" else "Number of areas")
        elif dac_thu == "giai_thua" and vai == "chinh":
            # 17/12/2026 (loại 13/23 — trọn vòng thử nghiệm ngẫu nhiên giai thừa 2 × 2): CÙNG quần thể của lượt G6
            # (người đủ kết cục, hai yếu tố và hiệp biến — kiểm bằng ĐÚNG `mo_hinh_giai_thua.chuan_bi`, cùng luật từ
            # chối). Phân bố kết cục theo BỐN nhóm điều trị (chứng kép · chỉ A · chỉ B · A + B): CONSORT giai thừa
            # 2023 mục 17a đòi kết quả cho từng nhóm; hiệu ứng chính và tương tác cùng KTC ở bảng G6 + forest
            # (`_bang_tho_hieu_chinh`). Chỉ lượt chính.
            import bieu_do_mo_ta as MT  # noqa: PLC0415
            import mo_hinh_giai_thua as MGT  # noqa: PLC0415

            y_, a_, b_ = ts["outcome"], ts["yeu_to_a"], ts["yeu_to_b"]
            cv_ = [str(c) for c in ts.get("covariates") or []]
            cot_ = list(dict.fromkeys([y_, a_, b_, *cv_]))
            hang = nap(study, cot_, loc)[cot_].dropna().to_dict("records")
            MGT.chuan_bi(hang, y_, a_, b_, cv_)
            la_vi = ngon_ngu == "vi"
            thu_tu = [m for m, _ in MGT.NHOM_DIEU_TRI]
            nhan_ = ({"00": "Chứng kép", "10": "Chỉ A", "01": "Chỉ B", "11": "A + B"} if la_vi else
                     {"00": "Double control", "10": "A only", "01": "B only", "11": "A + B"})

            def _ma(r: Dict[str, Any]) -> str:
                return f"{int(float(r[a_]))}{int(float(r[b_]))}"

            hang = sorted(hang, key=lambda r: thu_tu.index(_ma(r)))
            dong = [{y_: repr(float(r[y_])), "_nhom": nhan_[_ma(r)]} for r in hang]
            # 25/12/2026: hình và chú thích gọi «A», «B» mà không nói mỗi yếu tố là can thiệp nào
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            hai_yt = []
            for chu, c_ in (("A", a_), ("B", b_)):
                nh_yt = str((tu_dien.get(c_) or {}).get("nhan") or c_)
                hai_yt.append(_giua(nh_yt) if re.match(rf"yếu tố {chu}\b", nh_yt, re.IGNORECASE) else
                              f"{chu}: {_giua(nh_yt)}")
            ten = (f"Phân bố kết cục «{y_}» theo bốn nhóm điều trị của thiết kế giai thừa 2 × 2 (n = {len(dong)} "
                   f"người; {'; '.join(hai_yt)}); hiệu ứng chính của từng yếu tố, tương tác và KTC 95% ở bảng G6"
                   if la_vi else
                   f"Distribution of outcome «{y_}» by the four arms of the 2 × 2 factorial design (n = {len(dong)}; "
                   f"{'; '.join(hai_yt)}); main effect of each factor, interaction and 95% CI in the G6 table")
            MT.ve_phan_bo(dong, y_, _them("phan-bo-giai-thua", ten), cot_nhom="_nhom", kieu="hop",
                          ngon_ngu=ngon_ngu)
        elif dac_thu == "di_truyen" and vai == "chinh":
            # 17/12/2026 (loại 12/23 — trọn vòng liên quan di truyền): CÙNG quần thể của lượt G6 (người đủ
            # nhóm, kiểu gen và hiệp biến — kiểm bằng ĐÚNG `mo_hinh_lien_quan_di_truyen.chuan_bi`, cùng luật
            # từ chối). Phân bố kiểu gen theo nhóm bệnh–chứng: bảng tần số kiểu gen mà STREGA 2009 mục 13a
            # đòi, nhìn thấy được; tỷ số chênh mỗi bản sao alen thứ yếu và KTC ở bảng G6 + forest
            # (`_bang_tho_hieu_chinh`). Chỉ lượt chính.
            import bieu_do_mo_ta as MT  # noqa: PLC0415
            import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

            nh_, g_ = ts["nhom"], ts["kieu_gen"]
            cv_ = [str(c) for c in ts.get("covariates") or []]
            cot_ = [nh_, g_, *cv_]
            hang = nap(study, cot_, loc)[cot_].dropna().to_dict("records")
            MLDT.chuan_bi(hang, nh_, g_, cv_)
            la_vi = ngon_ngu == "vi"
            nhan_ = {"1": "Ca bệnh", "0": "Chứng"} if la_vi else {"1": "Cases", "0": "Controls"}
            dong = [{g_: repr(float(r[g_])), "_nhom": nhan_.get(str(int(float(r[nh_]))), str(r[nh_]))}
                    for r in hang]
            ten = (f"Phân bố kiểu gen (số bản sao alen thứ yếu) theo nhóm bệnh–chứng (n = {len(dong)} "
                   "người); tỷ số chênh mỗi bản sao alen thứ yếu và KTC 95% ở bảng G6" if la_vi else
                   f"Genotype distribution (minor allele copies) by case–control status (n = {len(dong)}); "
                   "odds ratio per minor allele copy and 95% CI in the G6 table")
            MT.ve_phan_bo(dong, g_, _them("phan-bo-kieu-gen", ten), cot_nhom="_nhom", kieu="hist",
                          ngon_ngu=ngon_ngu, nhan_muc=(_nhan_de_tai(thu_muc.parent, study).get(g_) or {}).get("ma"))
        elif dac_thu == "sccs" and vai == "chinh":
            # 17/12/2026 (loại 10/23 — trọn vòng chuỗi ca tự đối chứng): CÙNG quần thể của lượt G6 (ca đầy đủ trên ba
            # cột ngày, kiểm bằng ĐÚNG `mo_hinh_sccs.chuan_bi` — cùng luật từ chối). Phân bố ngày biến cố tính từ ngày
            # bắt đầu phơi nhiễm: thấy biến cố dồn vào cửa sổ nguy cơ hay không và có hõm ngay trước phơi nhiễm
            # (phơi nhiễm phụ thuộc biến cố) — Petersen 2016 (PMID 27618829) khuyến nghị vẽ trước khi đọc IRR. IRR và
            # KTC ở bảng G6 + forest IRR (`_bang_tho_hieu_chinh`). Chỉ lượt chính: lượt độ nhạy/nhóm nhỏ cùng loại hình.
            import bieu_do_mo_ta as MT  # noqa: PLC0415
            import mo_hinh_sccs as MSC  # noqa: PLC0415

            qs, bc, pn = ts["quan_sat"], ts["bien_co"], ts["phoi_nhiem"]
            a_, b_ = int(ts["cua_so_dau"]), int(ts["cua_so_cuoi"])
            hang = nap(study, [qs, bc, pn], loc)[[qs, bc, pn]].dropna().to_dict("records")
            MSC.chuan_bi(hang, qs, bc, pn, a_, b_, int(ts.get("cua_so_truoc") or 0))
            ten_cot = "ngay_bien_co_tu_phoi_nhiem"
            dong = [{ten_cot: repr(float(r[bc]) - float(r[pn]))} for r in hang]
            so_nc = sum(1 for r in hang if a_ <= float(r[bc]) - float(r[pn]) <= b_)
            ten = (f"Ngày biến cố tính từ ngày bắt đầu phơi nhiễm (n = {len(dong)} ca; {so_nc} biến cố trong cửa sổ "
                   f"nguy cơ ngày {a_}–{b_}) — giá trị âm là biến cố trước phơi nhiễm; IRR và KTC 95% ở bảng G6"
                   ) if ngon_ngu == "vi" else (
                f"Event day relative to exposure start (n = {len(dong)} cases; {so_nc} events in the risk window, days "
                f"{a_}–{b_}) — negative values are events before exposure; IRR and 95% CI in the G6 table")
            MT.ve_phan_bo(dong, ten_cot, _them("phan-bo-ngay-bien-co", ten), kieu="hist", ngon_ngu=ngon_ngu,
                          duong_chuan=False, nhan_dem=(f"Số ca mỗi {b_ - a_ + 1} ngày" if ngon_ngu == "vi" else
                                                       f"Number of cases per {b_ - a_ + 1} days"),
                          vung=(a_ - 0.5, b_ + 0.5, f"Cửa sổ nguy cơ (ngày {a_}–{b_})" if ngon_ngu == "vi" else
                                f"Risk window (days {a_}–{b_})"))
        elif dac_thu == "diem_xu_huong":
            # 06/12/2026 (G6 phương án b — trọn vòng thuan_tap_diem_xu_huong): CÙNG quần thể của lượt G6 (ca đầy đủ trên
            # kết cục · nhóm · hiệp biến, kiểm bằng ĐÚNG `mo_hinh_diem_xu_huong.chuan_bi`) và CÙNG hàm của G6 ⇒ cùng số.
            # Hai hình chẩn đoán trọng số (Austin & Stuart 2015, PMID 26238958): cân bằng — |SMD| từng hiệp biến trước/
            # sau trọng số so ngưỡng định trước; phân bố điểm xu hướng theo nhóm — chồng lấn/tính dương. Hiệu ứng có
            # trọng số và KTC của nó ở bảng G6 + forest RD/RR (`_bang_tho_hieu_chinh`), không đọc từ hai hình này.
            import bieu_do_hoi_quy as HQ  # noqa: PLC0415
            import bieu_do_mo_ta as MT  # noqa: PLC0415
            import mo_hinh_diem_xu_huong as MDX  # noqa: PLC0415

            y_, nh = ts["outcome"], ts["nhom"]
            hb = list(ts.get("covariates") or [])
            kieu = ts.get("kieu_ket_cuc") or "lien_tuc"
            uoc = ts.get("uoc_luong") or "ATE"
            cot = [y_, nh, *hb]
            hang = nap(study, cot, loc)[cot].dropna().to_dict("records")
            kq_dx = MDX.phan_tich(hang, y_, nh, hb, kieu, uoc)
            vi = ngon_ngu == "vi"
            ten = (f"Cân bằng hiệp biến trước và sau trọng số IPTW ({uoc}; n = {kq_dx['n']}): |SMD| của từng "
                   f"biến trong mô hình điểm xu hướng so ngưỡng định trước") if vi else (
                f"Covariate balance before and after IPTW ({uoc}; n = {kq_dx['n']}): absolute standardised difference "
                "of each propensity-model covariate against the prespecified threshold")
            HQ.ve_can_bang(kq_dx["can_bang"], _them("can-bang", ten), kq_dx["smd_nguong"], ngon_ngu)
            d_ = MDX.chuan_bi(hang, y_, nh, hb, kieu)
            ps = MDX.khop_diem_xu_huong(d_["Z"], d_["t"])["ps"]
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            ma_nhom = (tu_dien.get(nh) or {}).get("ma") or {}
            nhan_nh = str((tu_dien.get(nh) or {}).get("nhan") or nh)
            dong_ps = [{"diem_xu_huong": repr(float(p_)),
                        "nhom": f"{nhan_nh}: {ma_nhom.get(str(int(g_)), int(g_))}"} for p_, g_ in zip(ps, d_["t"])]
            ngoai = kq_dx["diem_xu_huong"]["ngoai_khoang"]
            ngoai = f"{ngoai} người" if ngoai else "không người nào"
            ten2 = (f"Phân bố điểm xu hướng theo nhóm (n = {len(dong_ps)}; {ngoai} "
                    "ngoài khoảng chung) — kiểm chồng lấn/tính dương") if vi else (
                f"Propensity score distribution by group (n = {len(dong_ps)}; "
                f"{kq_dx['diem_xu_huong']['ngoai_khoang']} outside the common range) — overlap/positivity check")
            MT.ve_phan_bo(dong_ps, "diem_xu_huong", _them("phan-bo", ten2), cot_nhom="nhom", kieu="hist",
                          ngon_ngu=ngon_ngu, duong_chuan=False, nhan_dem="Số người" if vi else "Number of people")
        elif dac_thu == "nhi_thuc_am" and vai == "chinh":
            # 06/12/2026 (G6 phương án b — trọn vòng rct_nhi_thuc_am): CÙNG quần thể của lượt G6 (ca đầy đủ trên kết
            # cục · nhóm · thời gian phơi nhiễm · hiệp biến, kiểm bằng ĐÚNG `mo_hinh_nhi_thuc_am.chuan_bi`). Phân bố số
            # biến cố mỗi người theo nhóm — thấy số người không có biến cố và đuôi phải của dữ liệu quá phân tán (lý do
            # chọn nhị thức âm thay Poisson); tỷ số tỷ suất và KTC của nó ở bảng G6 + forest IRR
            # (`_bang_tho_hieu_chinh`). Chỉ lượt chính: lượt độ nhạy thô cùng quần thể, lượt nhóm nhỏ là thăm dò.
            import bieu_do_mo_ta as MT  # noqa: PLC0415
            import mo_hinh_nhi_thuc_am as MNA  # noqa: PLC0415

            y_, nh, tg = ts["outcome"], ts["nhom"], ts.get("thoi_gian_phoi_nhiem") or None
            hb = list(ts.get("covariates") or [])
            cot = list(dict.fromkeys([y_, nh, *([tg] if tg else []), *hb]))
            d_ = MNA.chuan_bi(nap(study, cot, loc)[cot].dropna().to_dict("records"), y_, nh, hb, tg)
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            ma_nhom = (tu_dien.get(nh) or {}).get("ma") or {}
            nhan_nh = str((tu_dien.get(nh) or {}).get("nhan") or nh)
            dong = [{y_: repr(float(v)), "nhom": f"{nhan_nh}: {ma_nhom.get(str(int(g_)), int(g_))}"}
                    for v, g_ in zip(d_["y"], d_["t"])]
            so_0 = int((d_["y"] == 0).sum())
            y_giua = _giua(str((tu_dien.get(y_) or {}).get("nhan") or y_))
            ten = (f"Phân bố {y_giua} của mỗi người theo nhóm (n = {len(dong)}; {so_0} người không có biến cố nào) — "
                   "dữ liệu đếm quá phân tán là lý do chọn nhị thức âm; tỷ số tỷ suất và KTC 95% ở bảng G6"
                   ) if ngon_ngu == "vi" else (
                f"Distribution of {y_giua} per person by group (n = {len(dong)}; {so_0} with no event) — overdispersed "
                "counts motivate the negative binomial model; rate ratio and 95% CI in the G6 table")
            MT.ve_phan_bo(dong, y_, _them("phan-bo", ten), cot_nhom="nhom", kieu="hist", ngon_ngu=ngon_ngu,
                          duong_chuan=False, nhan_dem="Số người" if ngon_ngu == "vi" else "Number of people")
        elif dac_thu == "mot_nhanh" and vai == "chinh" and ts.get("giai_doan"):
            # 08/12/2026 (việc 3 — trọn vòng single_arm): CÙNG quần thể của lượt G6 (mọi người đã tuyển, mất dấu đã
            # mã không đáp ứng). Tỷ lệ đáp ứng của TỪNG giai đoạn tuyển và cả hai giai đoạn, KTC 95% chính xác
            # Clopper–Pearson (mô tả — TREND 2004 mục 17). Ước lượng chính theo thiết kế (ước lượng không chệch trung
            # vị, KTC 90% theo thứ tự giai đoạn — Koyama & Chen 2008) KHÔNG đọc được từ các cột ⇒ chú thích nói rõ.
            import bieu_do_mo_ta as MT  # noqa: PLC0415

            y_, gd = ts["outcome"], ts["giai_doan"]
            df = nap(study, [y_, gd], loc)[[y_, gd]].dropna()
            vi = ngon_ngu == "vi"
            ten_gd = {1: "Giai đoạn 1" if vi else "Stage 1", 2: "Giai đoạn 2" if vi else "Stage 2"}
            dong = [{"giai_doan": ten_gd[int(float(r[gd]))], "gia_tri": str(int(float(r[y_])))}
                    for r in df.to_dict("records")]
            dong += [{"giai_doan": "Cả hai giai đoạn" if vi else "Both stages", "gia_tri": r["gia_tri"]}
                     for r in list(dong)]
            p0 = float(ts["p0"])
            y_giua = _giua(str((_nhan_de_tai(thu_muc.parent, study).get(y_) or {}).get("nhan") or y_))
            dap_ung = y_giua if y_giua.startswith("đáp ứng") else f"đáp ứng ({y_giua})"
            ten = (f"Tỷ lệ {dap_ung} theo giai đoạn tuyển (n = {len(df)}), KTC 95% chính xác Clopper–Pearson của "
                   f"từng cột; ngưỡng không chấp nhận p0 = {100 * p0:g}%. Ước lượng theo thiết kế hai giai đoạn (không "
                   "chệch trung vị, KTC 90% theo thứ tự giai đoạn) ở bảng G6") if vi else (
                f"Response rate ({y_giua}) by enrolment stage (n = {len(df)}), exact Clopper–Pearson 95% CI per bar; "
                f"unacceptable rate p0 = {100 * p0:g}%. Design-based estimate (median-unbiased, stage-wise 90% CI) in "
                "the G6 table")
            MT.ve_cot_ktc(dong, "gia_tri", _them("cot-ktc", ten), muc="1", cot_nhom="giai_doan",
                          ktc="clopper-pearson", ngon_ngu=ngon_ngu,
                          nhan_bien="Tỷ lệ đáp ứng" if vi else "Response rate")
        elif dac_thu == "ban_do" and vai in ("chinh", "nhom_con"):
            # 11/12/2026 (YC-06 — trọn vòng scoping_review): CÙNG tập nguồn của lượt G6 (mọi nguồn; thiếu mã tự loại
            # khỏi mẫu số) và CÙNG `mo_hinh_ban_do.phan_tich` ⇒ số nguồn, tỷ lệ, KTC Wilson và ô trống trên hình trùng
            # bảng G6. Lượt độ nhạy (bỏ tài liệu xám…) cùng phép đếm — không vẽ lại.
            import bieu_do_ban_do as BBD  # noqa: PLC0415
            import mo_hinh_ban_do as MBD  # noqa: PLC0415

            c1, c2 = ts["cot"], ts.get("cot_cheo") or None
            cot = [c1, *([c2] if c2 else [])]
            hang = nap(study, cot, loc)[cot].to_dict("records")
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            kq = MBD.phan_tich(hang, c1, c2, (tu_dien.get(c1) or {}).get("ma") or None,
                               ((tu_dien.get(c2) or {}).get("ma") or None) if c2 else None)
            vi = ngon_ngu == "vi"
            n1 = str((tu_dien.get(c1) or {}).get("nhan") or c1)
            BBD.ve_nhom(kq, _them("ban-do-nhom", (
                f"Phân bố {kq['n_nguon']} nguồn theo {_giua(n1)} ({kq['n_thieu']} nguồn thiếu mã), tỷ lệ và KTC 95% "
                "Wilson — mô tả, không gộp hiệu ứng") if vi else (
                f"Distribution of {kq['n_nguon']} sources by {n1} ({kq['n_thieu']} missing), share and Wilson 95% CI — "
                "descriptive, no pooling")), ngon_ngu)
            if c2:
                n2 = str((tu_dien.get(c2) or {}).get("nhan") or c2)
                bc = kq["bang_cheo"]
                BBD.ve_cheo(kq, _them("ban-do-cheo", (
                    f"Bản đồ chứng cứ {_giua(n1)} × {_giua(n2)} ({bc['n']} nguồn đủ hai mã); "
                    f"{bc['so_o_trong']}/{bc['so_o']} ô không có nguồn (khoảng trống chứng cứ trong mẫu đã "
                    "tìm)") if vi else (
                    f"Evidence map {n1} × {n2} ({bc['n']} sources with both codes); {bc['so_o_trong']}/{bc['so_o']} "
                    "empty cells (evidence gaps in the retrieved sample)")), ngon_ngu)
        elif dac_thu == "n_cua_1" and vai == "chinh":
            # 11/12/2026 (YC-06 — trọn vòng n_of_1): CÙNG tập người của lượt G6 (đủ hiệu B − A ở MỌI chu kỳ — phân tích
            # chính complete case, như `phan_tich_thiet_ke_dac_thu.chay` bỏ dòng thiếu cột chu kỳ) và CÙNG
            # `mo_hinh_n_cua_1.phan_tich` ⇒ hiệu từng người, KTC t và hiệu gộp trên hình trùng bảng G6 (CENT 2015 mục
            # 17a). Lượt độ nhạy (theo đề cương) cùng phép tính trên tập con — không vẽ lại.
            import bieu_do_n_cua_1 as BN1  # noqa: PLC0415
            import mo_hinh_n_cua_1 as MN1  # noqa: PLC0415

            cot = [str(c) for c in ts.get("cot_chu_ky") or []]
            nhan_ng = ts.get("nhan_nguoi") or None
            df = nap(study, cot + ([nhan_ng] if nhan_ng else []), loc).dropna(subset=cot)
            kq = MN1.phan_tich(df.to_dict("records"), cot, nhan_ng)
            vi = ngon_ngu == "vi"
            g = kq["gop"]
            BN1.ve_rung(kq, _them("n-cua-1-forest", (
                f"Hiệu B − A trung bình qua {len(cot)} chu kỳ của từng người ({kq['n_nguoi']} người, KTC 95% theo t "
                f"của chính người đó) và hiệu gộp (t một mẫu trên trung bình từng người, df = {g['df']}) — CENT "
                "2015 mục 17a") if vi else (
                f"Mean B − A difference over {len(cot)} cycles per patient ({kq['n_nguoi']} patients, t-based 95% CI "
                f"from that patient's cycles) and pooled difference (one-sample t on patient means, df = {g['df']}) — "
                "CENT 2015 item 17a")), ngon_ngu)
        elif dac_thu == "mo_ta_ca" and vai == "chinh":
            # 16/12/2026 (báo cáo ca): CÙNG một dòng dữ liệu và CÙNG `mo_hinh_mo_ta_ca.phan_tich` (cùng cột mốc, ngày
            # mốc, chỉ số phụ) ⇒ giá trị từng mốc, đầu–cuối và thay đổi trên hình trùng bảng dòng thời gian G6 (CARE
            # 2013 mục 7, 10a). Không lọc dòng thiếu: bộ máy TỪ CHỐI ô trống ở một mốc đã khai.
            import bieu_do_mo_ta_ca as BMC  # noqa: PLC0415
            import mo_hinh_mo_ta_ca as MTC  # noqa: PLC0415

            cot = [str(c) for c in ts.get("cot_moc") or []]
            phu = [str(c) for c in ts.get("cot_phu") or []]
            df = nap(study, cot + phu, loc)
            kq = MTC.phan_tich(df[cot + phu].to_dict("records"), cot, ts.get("ngay_moc") or [], phu or None)
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            vi = ngon_ngu == "vi"
            nh_ = {c: str((tu_dien.get(c) or {}).get("nhan") or c) for c in cot + phu}
            BMC.ve_dong_thoi_gian(kq, _them("dong-thoi-gian-ca", (
                f"Diễn tiến {kq['so_chi_so']} chỉ số lâm sàng qua {kq['so_moc']} mốc theo dõi trong "
                f"{kq['thoi_gian_theo_doi']:g} ngày của người bệnh — chỉ mô tả, không tính khoảng tin cậy (CARE 2013 "
                "mục 7, 10a)") if vi else (
                f"Course of {kq['so_chi_so']} clinical measures over {kq['so_moc']} follow-up time points across "
                f"{kq['thoi_gian_theo_doi']:g} days — case report, descriptive only, no CI (CARE 2013 items 7, 10a)")),
                ngon_ngu, {c["ten"]: ten_chung_lan_do([nh_[x] for x in c["cot"]]) or nh_[c["ten"]]
                           for c in kq["chi_so"]})
        elif dac_thu == "delphi" and vai == "chinh":
            # 16/12/2026 (đồng thuận Delphi): CÙNG dữ liệu hội đồng và CÙNG `mo_hinh_delphi.phan_tich` (cùng cột mục ×
            # vòng, ngưỡng, số được mời) ⇒ phần trăm chấm 7–9 trên hình trùng bảng kết quả từng mục của G6 (ACCORD 2024
            # mục R4). Không lọc dòng thiếu: ô trống = không phản hồi vòng đó (bộ máy chỉ bỏ người chưa chấm vòng nào).
            import bieu_do_delphi as BDP  # noqa: PLC0415
            import mo_hinh_delphi as MDP  # noqa: PLC0415

            cot = [str(c) for c in ts.get("cot_muc") or []]
            df = nap(study, cot, loc)
            hang = [{k: (None if v != v else v) for k, v in r.items()} for r in df[cot].to_dict("records")]
            kq = MDP.phan_tich(hang, cot, int(ts.get("so_vong") or 0), float(ts.get("nguong_dong_thuan") or 0.75),
                               n_moi=ts.get("n_moi"))
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            vi = ngon_ngu == "vi"
            BDP.ve_phan_tram(kq, _them("delphi-phan-tram", (
                f"Phần trăm thành viên hội đồng chấm 7–9 của {kq['so_muc']} mục qua {kq['so_vong']} vòng Delphi "
                f"(đường đứt: ngưỡng đồng thuận {kq['nguong'] * 100:g}%; số ở cuối đường: thứ tự của mục) — chỉ mô tả, "
                "không tính khoảng tin cậy (ACCORD 2024 mục R4)")
                if vi else (
                f"Percentage of panellists rating 7–9 for {kq['so_muc']} items over {kq['so_vong']} Delphi rounds "
                f"(dashed: {kq['nguong'] * 100:g}% consensus threshold; numbers at line ends: item order) — "
                "descriptive only, no CI (ACCORD 2024 item R4)")), ngon_ngu,
                {str(m["ten"]): str((tu_dien.get(m["cot"][-1]) or {}).get("nhan") or m["ten"]) for m in kq["muc"]})
        elif dac_thu == "gop_mang_luoi" and vai == "chinh":
            # 11/12/2026 (YC-06 — trọn vòng network_meta_analysis): CÙNG tập nghiên cứu của lượt G6 (đủ năm cột) và
            # CÙNG `mo_hinh_gop_mang_luoi.phan_tich` (cùng tham chiếu, hướng, thang) ⇒ hình học mạng lưới, hiệu ứng ngẫu
            # nhiên so với tham chiếu và P-score trên hình trùng bảng G6 (PRISMA-NMA S3, mục 21). Nguy cơ sai lệch từng
            # nghiên cứu (mục 19) từ cột RoB của bộ trích xuất, như tổng quan gộp cặp đôi (không có trọng số chung).
            import bieu_do_gop_mang_luoi as BNM  # noqa: PLC0415
            import mo_hinh_gop_mang_luoi as MNM  # noqa: PLC0415

            cot = [ts[k] for k in MNM.COT]
            # 11/12/2026 (lượt trọn vòng 7): đặc tả khai bốn cột từng nhánh mà hình chỉ nạp năm cột bắt buộc ⇒ bộ
            # máy thấy «None» ở cột từng nhánh và TỪ CHỐI, hình G6 lỗi. Nạp đủ cột đã khai như lượt G6.
            them = [ts[k] for k in MNM.COT_NHANH if ts.get(k)]
            df = nap(study, cot + them, loc)[cot + them].dropna(subset=cot)
            kq = MNM.phan_tich(df.to_dict("records"), ts)
            vi = ngon_ngu == "vi"
            BNM.ve_mang_luoi(kq, _them("nma-mang-luoi", (
                f"Hình học mạng lưới: {kq['n_can_thiep']} can thiệp, {kq['n_thiet_ke']} so sánh trực tiếp, "
                f"{kq['n_nghien_cuu']} nghiên cứu hai nhánh; độ dày cạnh theo số nghiên cứu — PRISMA-NMA S3")
                if vi else (
                f"Network geometry: {kq['n_can_thiep']} interventions, {kq['n_thiet_ke']} direct comparisons, "
                f"{kq['n_nghien_cuu']} two-arm studies; edge width by number of studies — PRISMA-NMA S3")), ngon_ngu)
            BNM.ve_rung(kq, _them("nma-forest", (
                f"So với {_giua(kq['tham_chieu'])} (hiệu ứng ngẫu nhiên, τ² mô men của mạng lưới, KTC 95%), sắp theo "
                "P-score — PRISMA-NMA mục 21") if vi else (
                f"Versus {kq['tham_chieu']} (random effects, network moment τ², 95% CI), ordered by P-score — "
                "PRISMA-NMA item 21")), ngon_ngu)
            _hinh_rob(study, nap(study, cot, loc), df, cot[0], {}, thu_muc, _them, ra, ngon_ngu)
        elif dac_thu == "mr" and vai == "chinh":
            # 10/12/2026 (YC-06 — trọn vòng mendelian_randomization): CÙNG tập SNP của lượt G6 (đủ năm cột) và CÙNG
            # `mo_hinh_mr.phan_tich` (bootstrap cùng số lần, cùng hạt giống) ⇒ mọi số trên hình trùng bảng G6. Bốn hình
            # mặc định của MR-Base (Hemani 2018, PMID 29846171); phễu theo Bowden 2015 (PMID 26050253).
            import bieu_do_mr as BM  # noqa: PLC0415
            import mo_hinh_mr as MMR  # noqa: PLC0415

            cot = [ts[k] for k in PT.LOAI["mr"]]
            hang = nap(study, cot, loc)[cot].dropna().to_dict("records")
            kq = MMR.phan_tich(hang, *cot, so_lan_bootstrap=ts.get("so_lan_bootstrap"), hat_giong=ts.get("hat_giong"))
            vi = ngon_ngu == "vi"
            j = kq["n_snp"]
            BM.ve_phan_tan(kq, _them("mr-phan-tan", (
                f"Liên quan SNP–kết cục theo SNP–phơi nhiễm ({j} SNP, KTC 95% hai chiều); đường IVW, MR-Egger và trung "
                "vị có trọng số — hệ số ở bảng G6") if vi else (
                f"SNP–outcome against SNP–exposure associations ({j} SNPs, 95% CIs); IVW, MR-Egger and weighted "
                "median lines — estimates in the G6 table")), ngon_ngu)
            BM.ve_forest(kq, _them("mr-forest", (
                f"Tỷ số Wald từng SNP ({j} SNP) và ba ước lượng gộp, KTC 95%") if vi else (
                f"Per-SNP Wald ratios ({j} SNPs) and three pooled estimates, 95% CI")), ngon_ngu)
            BM.ve_pheu(kq, _them("mr-pheu", (
                "Phễu tỷ số Wald theo độ chính xác — bất đối xứng gợi ý đa hiệu có hướng") if vi else (
                "Funnel plot of Wald ratios by precision — asymmetry suggests directional pleiotropy")), ngon_ngu)
            BM.ve_bo_tung(kq, _them("mr-bo-tung", (
                f"IVW khi bỏ lần lượt từng SNP ({j} lượt)") if vi else (
                f"Leave-one-SNP-out IVW ({j} runs)")), ngon_ngu)
        elif dac_thu == "dong_thuan" and vai == "chinh":
            # 06/12/2026 (G6 phương án b — trọn vòng cat_ngang_dong_thuan): CÙNG quần thể của lượt G6 (cặp đo đủ cả hai
            # phương pháp) và CÙNG hàm `mo_hinh_dong_thuan.bland_altman` của G6 ⇒ độ chệch, giới hạn đồng thuận và KTC
            # trên hình trùng số ở bảng G6. Đường ±Δ là ngưỡng chấp nhận định trước (SAP §4) — Bland & Altman 1999,
            # PMID 10501650. Chỉ lượt chính: lượt nhóm nhỏ là thăm dò, lượt độ nhạy cùng phép đo.
            import bieu_do_do_luong as BL  # noqa: PLC0415

            a_, b_ = ts["phuong_phap_a"], ts["phuong_phap_b"]
            df = nap(study, [a_, b_], loc)[[a_, b_]].dropna()
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            ten_a = str((tu_dien.get(a_) or {}).get("nhan") or a_)
            ten_b = str((tu_dien.get(b_) or {}).get("nhan") or b_)
            ng = ts.get("nguong_lam_sang")
            hai_do = f"{_giua(ten_a)} − {_giua(ten_b)}"
            ten = (f"Bland–Altman: {hai_do} theo trung bình hai phép đo (n = {len(df)} người đủ cả hai phép đo); độ "
                   "chệch, giới hạn đồng thuận 95% và KTC 95% của chúng" + (", đường ±Δ định trước" if ng else "")
                   ) if ngon_ngu == "vi" else (
                f"Bland–Altman: {hai_do} against the mean of both measurements (n = {len(df)} with both); bias, "
                "95% limits of agreement and their 95% CIs" + (", prespecified ±Δ lines" if ng else ""))
            BL.ve_bland_altman(df[a_].astype(float).to_numpy(), df[b_].astype(float).to_numpy(),
                               _them("bland-altman", ten), ten_1=ten_a, ten_2=ten_b, ngon_ngu=ngon_ngu,
                               nguong=float(ng) if ng not in (None, "") else None)
        elif dac_thu == "kinh_te":
            import bieu_do_bao_cao as BB  # noqa: PLC0415

            cot = [ts["nhom"], ts["chi_phi"], ts["hieu_qua"]]
            df = nap(study, cot, loc)[cot].dropna()
            # 30/11/2026: CÙNG hạt giống với lượt G6 (hạt giống SAP §10 do chay_sap_g6 điền) ⇒ cùng các lần lặp
            kt = PT.kinh_te(df.to_dict("records"), *cot, float(ts["nguong_wtp"]), tra_lap=True,
                            hat_giong=PT.hat_giong_cua(ts, PT.HAT_GIONG_KT))
            dc, de = [x[0] for x in kt["lap"]], [x[1] for x in kt["lap"]]
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            dv = re.search(r"\b(VND|đồng|USD|EUR)\b", str((tu_dien.get(ts["chi_phi"]) or {}).get("nhan") or ""))
            dv_tien = dv[1] if dv else ""
            BB.ve_ce_plane(dc, de, _them("ce-plane", "Mặt phẳng chi phí – hiệu quả (bootstrap như G6)"),
                           float(ts["nguong_wtp"]), don_vi_c=dv_tien, ngon_ngu=ngon_ngu,
                           ten_e=_giua(str((tu_dien.get(ts["hieu_qua"]) or {}).get("nhan") or "")),
                           diem=(kt["delta_c"], kt["delta_e"], kt["icer"]))
            BB.ve_ceac(dc, de, _them("ceac", "Đường cong chấp nhận chi phí – hiệu quả"),
                       3 * max(float(ts["nguong_wtp"]), 1.0), dv_tien, ngon_ngu=ngon_ngu)
        return ra

    if ts.get("time") and ts.get("event"):
        import bieu_do_song_con as SC  # noqa: PLC0415

        g = ts.get("group")
        # 24/12/2026: SAP phân tích theo cụm ⇒ dải tin cậy và KTC của HR trên hình theo cụm, đúng cột cụm hiệu lực mà
        # quy tắc ít cụm của SAP chọn cho bảng G6
        cum = ts.get("cot_cum")
        cot = [ts["time"], ts["event"], *([g] if g else []), *([cum] if cum else [])]
        df = nap(study, cot, loc)[cot]
        if cum and ts.get("quy_tac_cum"):
            import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

            df, cum, _nk = PSB.ap_quy_tac_cum(df, cum, ts["quy_tac_cum"])
        # ít cụm ⇒ phương sai cấp người bệnh: người thiếu mã cụm vẫn ở trong phân tích, như bảng G6
        df = (df if cum or not ts.get("cot_cum") else df.drop(columns=[ts["cot_cum"]])).dropna()
        ma_cum = np.arange(len(df)) if ts.get("cot_cum") else None
        if cum:
            from run_stats_analysis import nhan_cum  # noqa: PLC0415

            ma_cum = df[cum].map(nhan_cum).to_numpy(dtype=str)
        tu_dien = _nhan_de_tai(thu_muc.parent, study)
        dv = don_vi_thoi_gian((tu_dien.get(ts["time"]) or {}).get("nhan"), ts["time"], ngon_ngu)
        nhom, tt_ = np.array([""] * len(df), dtype=object), np.arange(len(df))
        if g and loai_bien(df[g]) != "lien_tuc":
            nhom, tt_ = nhom_theo_ma(df[g].tolist(), g, tu_dien)
        t, e = df[ts["time"]].astype(float).to_numpy()[tt_], df[ts["event"]].astype(int).to_numpy()[tt_]
        nhom, ma_cum = nhom[tt_], None if ma_cum is None else ma_cum[tt_]
        SC.ve_km(t, e, nhom, _them("km", "Kaplan–Meier"), don_vi=dv, ngon_ngu=ngon_ngu,
                 trung_thoi_diem=ts.get("trung_thoi_diem") or "efron", cum=ma_cum)
        if vai == "chinh" and len(set(nhom.tolist())) > 1:
            SC.ve_loglog(t, e, nhom, _them("loglog", "log(−log S) — giả định nguy cơ tỷ lệ"), dv, ngon_ngu)
        return ra

    if ts.get("pls_sem"):
        # 23/11/2026 (PLS-SEM — cắt ngang STROBE: hình cột trung bình + KTC 95% bắt buộc): điểm trung bình từng cấu trúc
        # đo lường KẾT QUẢ (Mode A — trung bình các chỉ báo trên thang gốc) kèm KTC 95%; mô hình đọc từ SAP đã khoá.
        # Mode B là chỉ số gộp có trọng số nên không lấy trung bình cộng chỉ báo.
        import bieu_do_mo_ta as MT  # noqa: PLC0415
        import cau_noi_spss as CN  # noqa: PLC0415
        import hop_dong_sap as HD  # noqa: PLC0415
        import pandas as pd  # noqa: PLC0415
        import pls_sem as PLS  # noqa: PLC0415

        hd, loi_hd = HD.doc(CN.thu_muc_de_tai(study), study)  # bộ đọc SAP duy nhất — hợp đồng hỏng ⇒ không vẽ
        mh = PLS.mo_hinh_hop_dong(hd) if hd is not None and not loi_hd else None
        if mh is None:
            raise RuntimeError("hợp đồng SAP không mang mô hình PLS-SEM hợp lệ — " + " | ".join(loi_hd[:2]))
        ct = [c for c in mh["cau_truc"] if c["mode"] == "A"]
        df = nap(study, [m for c in ct for m in c["muc"]], loc)
        dai = [{"cau_truc": c["ma"], "diem": repr(float(v))} for c in ct
               for v in df[c["muc"]].apply(pd.to_numeric, errors="coerce").dropna().mean(axis=1).tolist()]
        if dai:
            MT.ve_cot_ktc(dai, "diem", _them("cot-ktc", "Điểm trung bình các cấu trúc đo lường kết quả"),
                          cot_nhom="cau_truc", trung_binh=True, ngon_ngu=ngon_ngu,
                          nhan_nhom={c["ma"]: c.get("ten") or c["ma"] for c in ct},
                          nhan_bien="Điểm trung bình chỉ báo" if ngon_ngu == "vi" else "Mean indicator score")
        return ra

    if ts.get("ty_le") and not ts.get("outcome"):
        import bieu_do_mo_ta as MT  # noqa: PLC0415

        cot = list(ts["ty_le"])
        # 25/12/2026 (đọc bài thí điểm): sáu hình, mỗi hình MỘT cột cho một con số đã có đủ trong câu văn
        if len(cot) == 1 and pt.get("trong_bieu_do_gop"):  # 28/12/2026: không lặp lại một cột đã có ở biểu đồ gộp
            return [{"loai": "cot-ktc", "trang_thai": "KHONG_CAN",
                     "ly_do": f"đã có trong biểu đồ «{pt['trong_bieu_do_gop']}»"}]
        if len(cot) == 1 and vai != "chinh":
            return [{"loai": "cot-ktc", "trang_thai": "KHONG_CAN",
                     "ly_do": "chỉ một tỷ lệ, câu văn đã nêu đủ tử số, mẫu số và khoảng tin cậy"}]
        df = nap(study, cot, loc)
        # 22/12/2026: SAP tính tỷ lệ «đạt từ ngưỡng trở lên» cho thang điểm (`nguong_ty_le`) ⇒ hình dùng ĐÚNG ngưỡng đó;
        # trước đây chỉ vẽ biến 0/1 nên đề tài thang điểm luôn thiếu hình tỷ lệ bắt buộc
        ng = ts.get("nguong_ty_le")
        dai = [{"chi_so": c, "gia_tri": str(int(v if ng is None else v >= float(ng)))} for c in cot
               if ng is not None or loai_bien(df[c]) == "nhi_phan" for v in df[c].dropna().tolist()]
        if dai:
            tu_dien = _nhan_de_tai(thu_muc.parent, study)
            duoi = "" if ng is None else f" ({'giá trị' if ngon_ngu == 'vi' else 'value'} ≥ {float(ng):g})"
            MT.ve_cot_ktc(dai, "gia_tri", _them("cot-ktc", "Tỷ lệ các chỉ số" + duoi), muc="1", cot_nhom="chi_so",
                          ktc="wilson", ngon_ngu=ngon_ngu,
                          nhan_bien=("Tỷ lệ" if ngon_ngu == "vi" else "Proportion") + duoi,
                          nhan_nhom={c: (tu_dien.get(c) or {}).get("nhan") or c for c in cot})
        return ra

    yt, g = ts.get("outcome"), ts.get("group")
    if not (yt and g):
        return ra
    cov = list(ts.get("covariates") or [])
    cum = ts.get("cot_cum")
    df_goc = nap(study, [yt, g, *cov, *([cum] if cum and cum not in (yt, g, *cov) else [])], loc)
    df = df_goc[[yt, g, *cov]].dropna()
    kieu = ts.get("outcome_type") or "auto"
    ly = {"binary": "nhi_phan", "poisson_pr": "nhi_phan", "ordinal": "thu_tu", "continuous": "lien_tuc"}.get(kieu) \
        or ("nhi_phan" if loai_bien(df[yt]) == "nhi_phan" else "lien_tuc")
    lg = loai_bien(df[g])
    kem, ten_kem = _ma_tran_kem(df, cov, ts.get("hiep_bien_phan_loai") or [])
    # 22/12/2026 (L16): hình và chú thích dùng NHÃN biến; danh sách hiệp biến dài chỉ ghi số lượng trong hình, tên đầy
    # đủ nằm ở chú thích
    tu_dien = _nhan_de_tai(thu_muc.parent, study)

    def _ten(c: str) -> str:
        return (tu_dien.get(c) or {}).get("nhan") or c

    def _ma(c: str) -> Dict[str, str]:
        ma = (tu_dien.get(c) or {}).get("ma") or {}  # cột có ô thiếu đọc ra số thực ⇒ mã «1» thành «1.0»
        return {**{f"{k}.0": v for k, v in ma.items()}, **ma}

    y_giua, g_giua = _giua(_ten(yt)), _giua(_ten(g))  # tên kết cục và tên nhóm đặt giữa chú thích
    nhan_kem = [f"{_ten(c)}: {_ma(c).get(m, m)}" if dau else _ten(c)
                for c, dau, m in (t.partition("=") for t in ten_kem)]
    chu_kem, chu_thich = "", ""
    if cov:
        chu_thich = "; hiệu chỉnh cho " + "; ".join(_giua(_ten(c)) for c in cov)
        if len(cov) > 3:
            chu_kem = f"{len(cov)} hiệp biến (tên ở chú thích)" if ngon_ngu == "vi" else \
                f"{len(cov)} covariates (listed in the caption)"
    if ly == "nhi_phan" and lg != "lien_tuc":
        import bieu_do_mo_ta as MT  # noqa: PLC0415

        if thiet_ke == "case_control" and lg == "nhi_phan":
            muc_pn = max(r[g] for r in _dong(df))
            nhan_cc = {"0": "Nhóm chứng", "1": "Nhóm ca bệnh"} if ngon_ngu == "vi" else {"0": "Controls", "1": "Cases"}
            nhan_cc, noi = {**nhan_cc, **_ma(yt)}, "nhóm ca bệnh và nhóm chứng"
            if tu_doi_chung:  # tên của thiết kế thắng nhãn từ điển: mã 0 là cửa sổ đối chứng, không phải người chứng
                ca, chung = tu_doi_chung["ca"], tu_doi_chung["chung"]
                nhan_cc = {"0": chung[:1].upper() + chung[1:], "1": ca[:1].upper() + ca[1:]} if ngon_ngu == "vi" else \
                    {"0": "Control periods", "1": "Hazard period"}
                noi = f"{ca} và {chung}"
            MT.ve_cot_ktc(_dong(df), g, _them("cot-ktc", f"Tỷ lệ {g_giua} ở {noi}"),
                          muc=muc_pn, cot_nhom=yt, ktc="wilson", ngon_ngu=ngon_ngu, nhan_bien=_ten(g),
                          nhan_nhom=nhan_cc, nhan_muc=_ma(g).get(muc_pn, ""))
            return ra
        MT.ve_cot_ktc(_dong(df), yt, _them("cot-ktc", f"Tỷ lệ {y_giua} theo {g_giua}"), muc="1", cot_nhom=g,
                      ktc="wilson", ngon_ngu=ngon_ngu, nhan_bien=_ten(yt), nhan_nhom=_ma(g),
                      nhan_muc=_ma(yt).get("1", ""), truc_x=_ten(g))
    elif ly in ("nhi_phan", "lien_tuc") and lg == "lien_tuc":
        import bieu_do_hoi_quy as HQ  # noqa: PLC0415

        if ly_do := _khong_ve_spline(ts, pt.get("duong_cong_da_ve")):
            return [{"loai": "spline", "trang_thai": "KHONG_CAN", "ly_do": ly_do}]
        y = df[yt].astype(float).to_numpy()
        do = "MD" if ly == "lien_tuc" else "OR" if kieu != "poisson_pr" else \
            "RR" if thiet_ke in THIET_KE_HIEU_SO_NGUY_CO else "PR"
        ma_cum = None
        if cum:     # người không có mã cụm là một cụm riêng, như lượt G6
            goc = df_goc.loc[df.index, cum]
            ma_cum = [f"_{i}" if v != v or v is None else v for i, v in enumerate(goc.tolist())]
        thieu = len(df_goc) - len(df)
        chu_n = f" ({len(df)} người đủ dữ liệu trên {len(df_goc)} người)" if thieu else ""
        # 30/12/2026: SAP không hứa đường cong ⇒ hình và chú thích nói rõ đây là phân tích thăm dò
        ngoai = _sap_hua_duong_cong(thu_muc.parent) is False
        dich = _them("spline", f"Đáp ứng liều {g_giua} → {y_giua}{chu_n}{chu_thich}"
                     + ("; hình thăm dò, ngoài kế hoạch phân tích" if ngoai else ""))
        if ngoai:
            ra[-1]["tham_do"] = True
        HQ.ve_spline(df[g].astype(float).to_numpy(), y if ly == "lien_tuc" else y.astype(int), dich, _ten(g), kem,
                     4 if len(df) >= 100 else 3, None, ly == "lien_tuc", ngon_ngu, ten_kem=nhan_kem, chu_kem=chu_kem,
                     thuoc_do=do, cum=ma_cum, dong_dau="" if not ngoai else "Hình thăm dò, ngoài kế hoạch phân tích"
                     if ngon_ngu == "vi" else "Exploratory, not prespecified in the analysis plan")
    elif ly == "thu_tu" and lg == "lien_tuc":
        import bieu_do_hoi_quy as HQ  # noqa: PLC0415

        HQ.ve_xac_suat_thu_tu([str(v) for v in df[yt].tolist()], df[g].astype(float).to_numpy(),
                              _them("xac-suat-thu-tu", f"Xác suất các mức {y_giua} theo {g_giua}{chu_thich}"
                                    + (" (cố định ở giá trị trung bình)" if cov else "")), _ten(g), kem, None, nhan_kem,
                              ngon_ngu, nhan_muc=_ma(yt), chu_kem=chu_kem)
    elif ly == "thu_tu":
        import bieu_do_mo_ta as MT  # noqa: PLC0415

        hang = _dong(df)  # một cách viết mã duy nhất («1», không «1.0») cho mức, nhóm và ô dữ liệu
        muc = sorted({r[yt] for r in hang}, key=lambda v: float(v) if v.replace(".", "", 1).isdigit() else v)
        dong = [{f"{g} = {k}": (r[yt] if r[g] == k else "") for k in sorted({r[g] for r in hang})} for r in hang]
        MT.ve_likert(dong, list(dong[0]), [(m, _ma(yt).get(m, m)) for m in muc],
                     _them("likert", f"Phân bố {y_giua} theo {g_giua}"),
                     nhan_cot={c: _ma(g).get(c.split(" = ", 1)[1], c) for c in dong[0]},
                     giu_thu_tu=True, ngon_ngu=ngon_ngu)
    elif ly == "lien_tuc":
        import bieu_do_mo_ta as MT  # noqa: PLC0415

        MT.ve_phan_bo(_dong(df), yt, _them("phan-bo", f"Phân bố {y_giua} theo {g_giua}"), g, "hop", ngon_ngu,
                      nhan_bien=_ten(yt), nhan_nhom=_ma(g))
    if ly == "lien_tuc" and vai == "chinh":
        import bieu_do_hoi_quy as HQ  # noqa: PLC0415

        Xg, _ = _ma_tran_kem(df, [g], [g] if lg != "lien_tuc" else [])
        X = Xg if kem is None else np.column_stack([Xg, kem])
        HQ.ve_chan_doan_lm(X, df[yt].astype(float).to_numpy(), _them("chan-doan-lm", "Chẩn đoán hồi quy tuyến tính"),
                           ngon_ngu)
    return ra


TEN_VAI = {"chinh": "Phân tích chính", "phu": "Phân tích phụ", "nhom_con": "Nhóm nhỏ", "do_nhay": "Độ nhạy",
           "mo_ta": "Mô tả"}


#: tên thước đo trong chú thích hình tổng hợp ước lượng
TEN_THUOC_DO = {"OR": "Tỷ số chênh (OR)", "PR": "Tỷ số tỷ lệ hiện mắc (PR)", "RR": "Nguy cơ tương đối (RR)",
                "HR": "Tỷ số nguy cơ tức thời (HR)", "SHR": "Tỷ số nguy cơ tức thời dưới phân phối (SHR)",
                "β": "Hệ số hồi quy (β)", "RD": "Hiệu số nguy cơ (RD)", "MD": "Hiệu số trung bình (MD)",
                "IRR": "Tỷ số tỷ suất (IRR)"}


def _ten_phan_tich(mo_ta: str, nhan: Dict[str, Dict[str, Any]]) -> str:
    """Tên phân tích in trên hình: tên cột đổi sang nhãn như bản thảo, lý do dài sau «Định nghĩa thay thế: A thay B» bỏ
    (24/12/2026: hình in «kiem_soat_t6_130 thay kiem_soat_t6 — Đích huyết áp…» và bị cắt giữa chữ)."""
    from run_g7_auto import gon_ten_may_g7  # noqa: PLC0415 — một bộ đổi tên cho bản thảo và cho hình

    s = gon_ten_may_g7(str(mo_ta or ""), nhan)
    s = re.sub(r"^(Định nghĩa thay thế: «[^»]*» thay «[^»]*») — .*$", r"\1", s, flags=re.S)
    # 27/12/2026: đặc tả tả một phân tích bằng cả điều khoản SAP (900 ký tự) ⇒ hình in 20 dòng chữ, đè lên hàng dưới
    import ban_nop_g7 as BN  # noqa: PLC0415

    return BN.ten_phan_tich_gon(s)


#: đơn vị đo ghi trong ngoặc của nhãn: «(năm)», «(mmHg)», «(kg/m²)»; ngoặc giải nghĩa khác không phải đơn vị
_DON_VI_TRONG_NHAN = re.compile(r" \((năm|tháng|tuần|ngày|giờ|phút|giây|điểm|lần|lượt|viên|điếu|%|[µm]?g|kg|[cmk]?m|"
                                r"[mµd]?L|mmHg|kPa|IU|U|kcal|[^\s()\d]+/[^\s()\d]+)\)")


def _don_vi_cua_nhan(nhan: str) -> Tuple[str, str]:
    """(tên, đơn vị) của một phơi nhiễm: «Tuổi (năm) tại lượt khám đầu» ⇒ («Tuổi tại lượt khám đầu», «năm»)."""
    m = _DON_VI_TRONG_NHAN.search(nhan)
    return (nhan[:m.start()] + nhan[m.end():], m[1]) if m else (nhan, "đơn vị")


def _moi_don_vi(x: Dict[str, Any], nhan: str = "") -> str:
    """« (mỗi 1 độ lệch chuẩn, 6,92 đơn vị)» sau tên phân tích có phơi nhiễm đo bằng số (25/12/2026: hình rừng đặt OR
    mỗi độ lệch chuẩn cạnh OR của phơi nhiễm có/không mà không nói, người đọc so hai số khác thang). `nhan`: nhãn của
    phơi nhiễm ⇒ « (tuổi tại lượt khám đầu, mỗi 10 năm)» (27/12/2026: hình in PR 1,12 mà không nói PR của biến nào)."""
    from quet_dien_sai_kieu import viet_so  # noqa: PLC0415

    sd = (x.get("don_vi_1sd") or {}).get("sd")
    k = (x.get("uoc_luong") or {}).get("don_vi_phoi_nhiem")
    if sd:
        return f" (mỗi 1 độ lệch chuẩn, {viet_so(sd, 2)} đơn vị)"
    if not k:
        return ""
    ten, dv = _don_vi_cua_nhan(nhan) if nhan else ("", "đơn vị")
    return f" ({_giua(ten) + ', ' if ten else ''}mỗi {viet_so(k)} {dv})"


def _bo_or_tho_thua(bang: Dict[str, List[Dict[str, str]]]) -> Dict[str, List[Dict[str, str]]]:
    """Thử nghiệm và thuần tập báo RR (Poisson vững): dòng «OR thô» của phân tích đã có RR bị bỏ khỏi hình. Hai thước đo
    của cùng một so sánh đứng ở hai hình dễ bị đọc nhầm OR thành RR."""
    co_rr = {(d["bien"], d["muc"]) for d in bang["PR"]}
    return {**bang, "OR": [d for d in bang["OR"] if d["mo_hinh"] != "Thô" or (d["bien"], d["muc"]) not in co_rr]}


def _phoi_nhiem_chung(ds: List[Dict[str, Any]]) -> str:
    """Phần « (tuổi, mỗi 10 năm)» giống nhau ở MỌI phân tích có ước lượng trên hình ⇒ nêu một lần ở tên hình."""
    co = {str(x.get("don_vi_chu") or "") for x in ds if x.get("uoc_luong")}
    return co.pop() if len(co) == 1 else ""


def _chu_thich_uoc_luong(do: str, bang: List[Dict[str, str]], phoi_nhiem: str = "") -> str:
    vai = [v for v in ("Phân tích chính", "Phân tích phụ", "Nhóm nhỏ", "Độ nhạy") if any(d["muc"] == v for d in bang)]
    kieu = [k for k, co in (("thô", any(d["mo_hinh"].startswith("Thô") for d in bang)),
                            ("hiệu chỉnh", any(d["mo_hinh"].startswith("Hiệu chỉnh") for d in bang))) if co]
    ten = {"Phân tích chính": "phân tích chính", "Phân tích phụ": "phân tích phụ", "Nhóm nhỏ": "phân tích nhóm nhỏ",
           "Độ nhạy": "phân tích độ nhạy"}
    ds = [ten[v] for v in vai]
    chu = ", ".join(ds[:-1]) + (" và " if len(ds) > 1 else "") + ds[-1] if ds else "các phân tích"
    cua = f" của {phoi_nhiem.strip(' ()')}" if phoi_nhiem else ""
    return f"{TEN_THUOC_DO.get(do, do)}{' ' + ' và '.join(kieu) if kieu else ''}{cua}, khoảng tin cậy 95%: {chu}"


_DAU_VAI = {"Nhóm nhỏ": re.compile(r"^(?:nhóm nhỏ|phân nhóm)(?: (?:định trước|tiền định))?\s*[:—–-]\s*", re.I),
            "Độ nhạy": re.compile(r"^(?:phân tích )?độ nhạy\s*[:—–-]\s*", re.I)}


def _xep_theo_vai(bang: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """30/12/2026 — hình rừng: vai (chính, nhóm nhỏ, độ nhạy) làm tiêu đề một lần, mỗi phân tích một hàng. Bản cũ in tên
    phân tích in đậm rồi lặp vai ở hàng dưới («Nhóm nhỏ tiền định: nam» / «Nhóm nhỏ»), nửa số hàng không có số."""
    ra = []
    for vai in dict.fromkeys(d["muc"] for d in bang):
        for d in (x for x in bang if x["muc"] == vai):
            ten = _DAU_VAI[vai].sub("", d["bien"]) if vai in _DAU_VAI else d["bien"]
            ra.append({**d, "bien": vai or "Phân tích", "muc": ten[:1].upper() + ten[1:] or d["bien"]})
    khoa = [(d["bien"], d["muc"], d["mo_hinh"]) for d in ra]
    return ra if len(set(khoa)) == len(khoa) else list(bang)  # tên trùng sau khi bỏ tiền tố ⇒ giữ cách xếp cũ


def _hieu_so_tac_hai(d: Path, x: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Hiệu số nguy cơ kèm KTC 95% của một phân tích tác hại (SAP §15) không có hiệp biến, lấy ở bảng kết quả G6; phân
    tích khác, có hiệp biến, hoặc chưa có số ⇒ None.

    25/12/2026: SAP ghi tác hại báo bằng hiệu số nguy cơ, mang tính mô tả, và bài bỏ OR lẫn p ở khối tác hại; hình rừng
    lại vẽ OR thô kèm một giá trị p không có trong bài. Phân tích theo cụm chỉ lấy khoảng tin cậy đã tính cụm."""
    from run_g7_auto import _la_ton_hai  # noqa: PLC0415 — một luật «tác hại» cho bài và cho hình

    u = x.get("uoc_luong") or {}
    mh = [u[k] for k in ("da_bien", "thu_tu", "poisson_pr") if isinstance(u.get(k), dict) and not u[k].get("loi")]
    if not _la_ton_hai(x) or any(not m.get("chi_bien_nhom") for m in mh):
        return None
    try:
        pc = json.loads((Path(d) / f"{x.get('gate') or 'G6'}_analysis_summary.json").read_text(encoding="utf-8"))[
            "primary_outcome"]
        cu = pc.get("cum")
        ul, ci = (cu.get("risk_diff_cum"), cu.get("risk_diff_ci_95_cum")) if isinstance(cu, dict) else (
            pc.get("risk_diff"), pc.get("risk_diff_ci_95"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return {"uoc_luong": ul, "ci_95": ci} if ul is not None and ci else None


def _bang_tho_hieu_chinh(chi_muc: Dict[str, Any]) -> Dict[str, List[Dict[str, str]]]:
    """Bảng ước lượng từ chỉ mục G6 (đúng số G6 đã ghi), TÁCH theo thước đo — OR (thô + hiệu chỉnh logistic/thứ tự),
    PR (Poisson), HR (Cox) và β (hồi quy tuyến tính, trục cộng) không bao giờ chung một trục."""
    dong: Dict[str, List[Dict[str, str]]] = {"OR": [], "PR": [], "HR": [], "SHR": [], "β": [], "RD": [], "RR": [],
                                             "MD": [], "IRR": []}

    def _them(do: str, ten: str, vai: str, v: Any, ci: Any, p: Any, mo_hinh: str) -> None:
        if v is not None and isinstance(ci, (list, tuple)) and len(ci) == 2 and None not in ci:
            dong[do].append({"bien": ten, "muc": vai, "uoc_luong": str(v), "duoi": str(ci[0]), "tren": str(ci[1]),
                             "p": "" if p is None else str(p), "mo_hinh": mo_hinh})

    # 22/12/2026 (L14): tên cắt 48 ký tự làm hai phân tích trùng tên, dòng sau ĐÈ MẤT dòng trước trong forest ⇒ tên đầy
    # đủ, trùng thì kèm mã phân tích
    ds = [x for x in (chi_muc or {}).get("phan_tich") or [] if isinstance(x, dict)]
    ten_goc = [re.sub(r"\s+", " ", str(x.get("mo_ta") or x.get("id") or "")).strip() for x in ds]
    for x, ten_x in zip(ds, ten_goc):
        u = x.get("uoc_luong") or {}
        x = {**x, "vai": TEN_VAI.get(x.get("vai"), x.get("vai") or "")}
        tho = u.get("or_tho") or {}
        hc = next((u[k] for k in ("da_bien", "thu_tu", "poisson_pr") if isinstance(u.get(k), dict)
                   and not u[k].get("loi")), {})
        ten = f"{ten_x} [{x.get('id')}]" if ten_goc.count(ten_x) > 1 else ten_x
        if rd := x.get("hieu_so_tac_hai"):  # tác hại: hiệu số nguy cơ như bài, không p, không OR
            _them("RD", ten, x["vai"], rd["uoc_luong"], rd["ci_95"], None, "Thô")
            continue
        ci_t = tho.get("ci_95") or []
        # 24/12/2026: mô hình chỉ có biến nhóm thì số của mô hình ĐÃ là số thô (kèm sai số chuẩn theo cụm nếu có); trước
        # đó hình vẽ nó dưới nhãn «Hiệu chỉnh» cạnh số thô của bảng 2 × 2, như thể hiệu chỉnh không làm đổi kết quả
        nc = u.get("nhom_cap") or {}
        kieu_mh = "Thô" if hc.get("chi_bien_nhom") or nc.get("chi_bien_nhom") else "Hiệu chỉnh"
        if tho.get("uoc_luong") is not None and len(ci_t) == 2 and kieu_mh != "Thô":
            dong["OR"].append({"bien": ten, "muc": x.get("vai") or "", "uoc_luong": str(tho["uoc_luong"]),
                               "duoi": str(ci_t[0]),
                         "tren": str(ci_t[1]), "p": "" if tho.get("p") is None else str(tho["p"]), "mo_hinh": "Thô"})
        tt = u.get("ty_so_tho") or {}  # 30/12/2026: RR/PR thô cùng trục với số hiệu chỉnh
        _them("PR", ten, x.get("vai") or "", tt.get("uoc_luong"), tt.get("CI_95"), tt.get("p"), "Thô")
        # 22/12/2026 (L15): SAP lấy số gán đa trị làm chính ⇒ hai cột riêng, không trộn với số ca đầy đủ
        cdd = hc.get("ca_day_du") or {}
        for h, mh in ((hc, f"{kieu_mh} (gán đa trị)" if hc.get("gan_da_tri") else kieu_mh),
                      (cdd, f"{kieu_mh} (ca đầy đủ)")):
            if h.get("PR_adj") is not None:
                _them("PR", ten, x.get("vai") or "", h["PR_adj"], h.get("CI_95"), h.get("p"), mh)
            elif (h.get("OR_adj") or h.get("OR")) is not None:
                _them("OR", ten, x.get("vai") or "", h.get("OR_adj") or h.get("OR"), h.get("CI_95"), h.get("p"), mh)
            elif h.get("beta") is not None:
                _them("β", ten, x.get("vai") or "", h["beta"], h.get("CI_95"), h.get("p"), mh)
        hr = u.get("hr_hieu_chinh") or {}
        if isinstance(hr, dict) and not hr.get("loi"):
            gdt = ", gán đa trị" if hr.get("gan_da_tri") else ""
            _them("HR", ten, x.get("vai") or "", hr.get("HR"), hr.get("CI_95"), hr.get("p"), f"Hiệu chỉnh (Cox{gdt})")
            cdd = hr.get("ca_day_du") or {}  # 24/12/2026: SAP lấy số gán đa trị làm chính ⇒ ca đầy đủ một dòng riêng
            _them("HR", ten, x.get("vai") or "", cdd.get("HR"), cdd.get("CI_95"), cdd.get("p"),
                  "Hiệu chỉnh (Cox, ca đầy đủ)")
        hc_cap = u.get("hr_cap") or {}  # 23/12/2026: Cox chung nhiều nhóm — mỗi cặp một dòng
        kieu_cap = "Hiệu chỉnh" if hc_cap.get("mo_hinh") == "hiệu chỉnh" else "Thô"
        for khoi, duoi in ((hc_cap, ", gán đa trị" if hc_cap.get("gan_da_tri") else ""),
                           (hc_cap.get("ca_day_du") or {}, ", ca đầy đủ")):
            for c in khoi.get("cap") or []:
                _them("HR", f"{ten}: {c['nhom']} so với {c['chuan']}", x.get("vai") or "", c.get("HR"), c.get("CI_95"),
                      c.get("p"), f"{kieu_cap} (Cox{duoi})")
        # 23/12/2026: biến nhóm phân loại — mỗi nhóm so với nhóm tham chiếu một dòng
        for khoi, mh in ((nc, f"{kieu_mh} (gán đa trị)" if nc.get("gan_da_tri") else kieu_mh),
                         (nc.get("ca_day_du") or {}, f"{kieu_mh} (ca đầy đủ)")):
            for c in khoi.get("cap") or []:
                _them((nc.get("thuoc_do") or "OR").split()[0], f"{ten}: {c['nhom']} so với {c['chuan']}",
                      x.get("vai") or "", c.get("uoc_luong"), c.get("CI_95"), c.get("p"), mh)
        # 06/12/2026 (trọn vòng thuan_tap_canh_tranh): SHR Fine–Gray của từng lượt SAP (chính · nhóm nhỏ · độ nhạy thô)
        # — trục riêng (SHR không chung trục với HR Cox: khác đại lượng ước lượng); thô = lượt không hiệp biến
        ct = u.get("canh_tranh") or {}
        if isinstance(ct, dict) and ct.get("shr") is not None:
            _them("SHR", ten, x.get("vai") or "", ct["shr"], ct.get("shr_ci_95"), ct.get("p"),
                  "Hiệu chỉnh (Fine–Gray)" if ct.get("hiep_bien") else "Thô (Fine–Gray)")
        # 17/12/2026 (loại 8/23 — trọn vòng ca–thuần tập): HR Cox có trọng số của từng lượt SAP — cùng trục HR với Cox
        # (cùng đại lượng ước lượng); ước lượng chính (Prentice) và độ nhạy (Barlow) hai dòng; thô = lượt không hiệp
        # biến
        cc = u.get("ca_thuan_tap") or {}
        if isinstance(cc, dict) and cc.get("hr") is not None:
            import mo_hinh_ca_thuan_tap as MCTT  # noqa: PLC0415

            def pp_(ma: str) -> str:
                return MCTT.NHAN_PHUONG_PHAP.get(ma, ma)

            kieu = "Hiệu chỉnh" if cc.get("hiep_bien") else "Thô"
            _them("HR", ten, x.get("vai") or "", cc["hr"], cc.get("hr_ci_95"), cc.get("p"),
                  f"{kieu} (ca–thuần tập, {pp_(cc.get('phuong_phap_chinh') or 'prentice')})")
            if cc.get("hr_phu") is not None:
                _them("HR", ten, x.get("vai") or "", cc["hr_phu"], cc.get("hr_phu_ci_95"), None,
                      f"{kieu} (ca–thuần tập, {pp_(cc.get('phuong_phap_phu') or 'barlow')})")
        # 06/12/2026 (trọn vòng thuan_tap_diem_xu_huong): hiệu ứng có trọng số IPTW của từng lượt SAP (chính · nhóm nhỏ
        # · độ nhạy ATT) — RD (nhị phân) hoặc MD (liên tục) trên trục cộng, RR có trọng số trên trục log; cột theo ước
        # lượng đích (ATE và ATT là hai đại lượng khác nhau, không gộp một cột)
        dx = u.get("diem_xu_huong") or {}
        if isinstance(dx, dict) and dx.get("hieu") is not None:
            mh = f"IPTW ({dx.get('uoc_luong') or 'ATE'})"
            _them("RD" if dx.get("kieu_ket_cuc") == "nhi_phan" else "MD", ten, x.get("vai") or "", dx["hieu"],
                  dx.get("ci_95"), dx.get("p"), mh)
            if dx.get("rr") is not None:
                _them("RR", ten, x.get("vai") or "", dx["rr"], dx.get("rr_ci_95"), None, mh)
        # 06/12/2026 (trọn vòng rct_nhi_thuc_am): tỷ số tỷ suất nhị thức âm của từng lượt SAP (chính · nhóm nhỏ ·
        # độ nhạy thô) — trục log riêng (IRR là tỷ số TỶ SUẤT, không chung trục với RR/OR của kết cục nhị phân);
        # thô = lượt không hiệp biến
        # 17/12/2026 (loại 10/23 — trọn vòng chuỗi ca tự đối chứng): IRR cửa sổ nguy cơ của từng lượt SAP (chính ·
        # nhóm nhỏ · độ nhạy) — cùng trục IRR (tỷ số TỶ SUẤT); so sánh trong người, không hiệp biến
        # 17/12/2026 (loại 11/23 — trọn vòng nghiên cứu sinh thái): tỷ số tỷ suất mỗi Δ đơn vị phơi nhiễm (nhị thức âm
        # chính) và quasi-Poisson (phân tích bổ sung) — cùng trục IRR (tỷ số TỶ SUẤT giữa khu vực)
        # 17/12/2026 (loại 12/23 — trọn vòng liên quan di truyền): tỷ số chênh mỗi bản sao alen thứ yếu (cộng
        # tính, ước lượng chính) và mô hình trội/lặn (phân tích bổ sung) — cùng trục OR
        # 17/12/2026 (loại 13/23 — trọn vòng thử nghiệm giai thừa 2 × 2): hiệu ứng chính của yếu tố A, của yếu tố B
        # (mô hình hiệu ứng chính có hiệu chỉnh — ước lượng chính, «at the margins») và tương tác A × B (mô hình có
        # số hạng tương tác) — cùng trục MD (hiệu trung bình)
        gtt = u.get("giai_thua") or {}
        if isinstance(gtt, dict) and gtt.get("hieu_a") is not None:
            _them("MD", f"{ten} — yếu tố A", x.get("vai") or "", gtt["hieu_a"], gtt.get("ci_a"), gtt.get("p_a"),
                  "Giai thừa 2 × 2 — hiệu ứng chính yếu tố A (hồi quy tuyến tính, hiệu chỉnh nền)")
            _them("MD", f"{ten} — yếu tố B", x.get("vai") or "", gtt.get("hieu_b"), gtt.get("ci_b"), gtt.get("p_b"),
                  "Giai thừa 2 × 2 — hiệu ứng chính yếu tố B (hồi quy tuyến tính, hiệu chỉnh nền)")
            _them("MD", f"{ten} — tương tác A × B", x.get("vai") or "", gtt.get("tuong_tac"),
                  gtt.get("ci_tuong_tac"), gtt.get("p_tuong_tac"),
                  "Giai thừa 2 × 2 — tương tác A × B (mô hình có số hạng tương tác)")
        gt = u.get("di_truyen") or {}
        if isinstance(gt, dict) and gt.get("or_moi_alen") is not None:
            _them("OR", ten, x.get("vai") or "", gt["or_moi_alen"], gt.get("or_ci_95"), gt.get("p"),
                  "Di truyền — logistic cộng tính (mỗi bản sao alen thứ yếu)")
        st = u.get("sinh_thai") or {}
        if isinstance(st, dict) and st.get("rr") is not None:
            d_ = f"mỗi {float(st['delta']):g} đơn vị phơi nhiễm" if st.get("delta") is not None else "mỗi Δ"
            _them("IRR", ten, x.get("vai") or "", st["rr"], st.get("rr_ci_95"), st.get("p"),
                  f"Sinh thái — nhị thức âm ({d_})")
            if st.get("rr_qp") is not None:
                _them("IRR", ten, x.get("vai") or "", st["rr_qp"], st.get("rr_qp_ci_95"), None,
                      f"Sinh thái — quasi-Poisson, phân tích bổ sung ({d_})")
        sc = u.get("sccs") or {}
        if isinstance(sc, dict) and sc.get("irr") is not None:
            cs = sc.get("cua_so") or {}
            _them("IRR", ten, x.get("vai") or "", sc["irr"], sc.get("irr_ci_95"), sc.get("p"),
                  f"Chuỗi ca tự đối chứng (cửa sổ ngày {cs.get('dau')}–{cs.get('cuoi')})")
        nb = u.get("nhi_thuc_am") or {}
        if isinstance(nb, dict) and nb.get("irr") is not None:
            _them("IRR", ten, x.get("vai") or "", nb["irr"], nb.get("ci_95"), nb.get("p"),
                  "Hiệu chỉnh (nhị thức âm)" if nb.get("hiep_bien") else "Thô (nhị thức âm)")
    return dong


#: số THẬT từ sổ sàng lọc: người điền, hoặc `so_do_luong_tu_dong.py` lấy từ tệp/dữ liệu đã khoá mà đề tài khai nguồn
TEP_LUONG = "SO_DO_LUONG_{study}.csv"


def _n_phan_tich_chinh(chi_muc: Optional[Dict[str, Any]]) -> Optional[int]:
    """Số NGƯỜI của phân tích chính: `n_nguoi` khi mỗi người có nhiều dòng (tự đối chứng), không thì `n_total`."""
    for x in (chi_muc or {}).get("phan_tich") or []:
        u = x.get("uoc_luong") or {}
        if x.get("vai") == "chinh" and isinstance(u.get("n_total"), int):
            return int(u.get("n_nguoi") or u["n_total"])
    return None


def _n_du_du_lieu_chinh(d: Path, chi_muc: Optional[Dict[str, Any]]) -> Optional[int]:
    """Số người có đủ các biến của phân tích chính, khi lượt đó chạy trên ca đủ dữ liệu; None khi đã gán đa trị (mọi
    người đều được phân tích) hoặc tóm tắt không ghi. 24/12/2026: `n_total` là số người của quần thể, nên sơ đồ ghi
    đúng «thiếu kết cục chính: 5» và số thật sự được phân tích (CONSORT 2025 mục 22) lại bị báo lệch, còn sơ đồ ghi 0
    người thiếu thì qua."""
    x = next((x for x in (chi_muc or {}).get("phan_tich") or [] if x.get("vai") == "chinh"), None)
    if not x:
        return None
    try:
        tt = json.loads((Path(d) / f"{x.get('gate') or 'G6'}_analysis_summary.json").read_text(encoding="utf-8"))
        # tự đối chứng: đếm người còn cửa sổ đủ dữ liệu trong mô hình có điều kiện, không đếm cửa sổ
        n = tt["multivariate"]["so_bo_ghep"] if tt.get("tu_doi_chung") else \
            tt["missing_data"]["bien_phan_tich"]["n_complete_cases"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return n if type(n) is int and not (tt.get("multiple_imputation") or {}).get("results") else None


def _n_cuoi_luong(nhanh: Dict[str, List[Dict[str, Any]]]) -> int:
    """n đưa vào phân tích = hộp chính CUỐI của từng nhánh có tên (CONSORT/case–control); không nhánh ⇒ trục chung."""
    co_ten = {k: v for k, v in nhanh.items() if k}
    ds = co_ten or nhanh
    return sum(next((b["n"] for b in reversed(v) if b["loai"] == "chinh"), 0) for v in ds.values())


def _so_do_luong(study: str, d: Path, thu_muc: Path, chi_muc: Optional[Dict[str, Any]], tk: str,
                 ket: List[Dict[str, Any]], ngon_ngu: str, nap: Optional[Callable] = None) -> None:
    """Sơ đồ luồng từ `SO_DO_LUONG_<mã>.csv` (21/11/2026). Chưa có ⇒ tạo MẪU đúng chuẩn của thiết kế (cột n trống) và
    ghi CHUA_DU_SO; còn ô trống ⇒ CHUA_DU_SO; đủ số ⇒ kiểm số học + đối chiếu n hộp cuối với n phân tích chính của
    G6 TRƯỚC khi vẽ — lệch ⇒ LỖI (không vẽ hình nói khác số đã phân tích).

    22/12/2026: đề tài khai nguồn từng hộp (`_nguon-so-do-luong.json`) ⇒ máy điền từ tệp đi kèm và dữ liệu đã khoá
    trước khi kiểm; hộp không có nguồn vẫn chờ người."""
    import bieu_do_bao_cao as BB  # noqa: PLC0415
    import bieu_do_mo_ta as MT  # noqa: PLC0415
    import so_do_luong_tu_dong as SDL  # noqa: PLC0415
    import ve_bieu_do as VB  # noqa: PLC0415

    p = Path(d) / TEP_LUONG.format(study=study)
    goc = {"id": "G5", "loai": "so-do-luong"}
    if not p.is_file():
        if tk in VB.MAU_SO_DO_LUONG:
            # 22/11/2026: mẫu theo đúng cách thu thập đã chốt — hồ sơ có sẵn (miễn đồng thuận) không có bước mời/từ chối
            try:
                meta = json.loads((Path(d) / "study_meta.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                meta = {}
            meta = meta if isinstance(meta, dict) else {}
            hoi_cuu = VB.la_hoi_cuu(meta)
            import bien_the_thiet_ke as BTTK  # noqa: PLC0415

            # 05/12/2026: trước–sau hai mẫu độc lập ⇒ mỗi thời kỳ một nhánh (không có «lần đo sau» của cùng người);
            # biến thể có mẫu riêng (bắt chéo — hộp theo trình tự và giai đoạn, CONSORT crossover 2019 13a)
            VB.ghi_mau_so_do_luong(tk, p, hoi_cuu, ghep_cap=VB.ghep_cap_luong(tk, meta),
                                   bien_the=BTTK.mau_so_do_luong(meta))
            if not (Path(d) / SDL.TEP_KHAI).is_file():
                ket.append({**goc, "trang_thai": "CHUA_DU_SO", "ly_do": f"đã tạo mẫu {p.name} theo chuẩn"
                            + (" (hồ sơ có sẵn: khung mẫu → tiêu chuẩn lựa chọn → loại trừ → phân tích)"
                               if hoi_cuu else "")
                            + " — điền cột n bằng số THẬT từ sổ sàng lọc rồi chạy lại G6"})
        if not p.is_file() or not (Path(d) / SDL.TEP_KHAI).is_file():
            return
    try:
        may = SDL.dien(study, Path(d), lambda cot: (nap or _nap_mac_dinh)(study, cot, None))
        dong = MT.doc_csv(p)
        trong = [r["buoc"] for r in dong if not str(r.get("n", "")).strip()]
        if trong:
            ket.append({**goc, "trang_thai": "CHUA_DU_SO", "ly_do": f"{p.name}: {len(trong)} hộp chưa có số ("
                                                                    f"{', '.join(trong[:3])}…)"
                        + "".join(f"; {b}: {ly}" for b, ly in list((may or {}).get("chua_co", {}).items())[:3])})
            return
        k = BB.kiem_so_hoc_luong(dong)
        if k["loi"]:
            raise BB.LoiBieuDo("số học không khớp — " + " | ".join(k["loi"]))
        n_g6, n_luong = _n_phan_tich_chinh(chi_muc), _n_cuoi_luong(k["nhanh"])
        n_du = _n_du_du_lieu_chinh(d, chi_muc)
        if n_g6 is not None and n_luong not in (n_g6, n_du):
            raise BB.LoiBieuDo(f"hộp «đưa vào phân tích» = {n_luong} nhưng phân tích chính G6 dùng N = {n_g6}"
                               + (f" ({n_du} người đủ dữ liệu)" if n_du not in (None, n_g6) else ""))
        if tk == "diagnostic" and ngon_ngu == "vi":  # tệp số liệu giữ nhãn cũ vì nhãn là khoá ghép số
            import chuan_trinh_bay as CTB  # noqa: PLC0415

            dong = [{k: CTB.ten_chan_doan(v) if isinstance(v, str) else v for k, v in r.items()} for r in dong]
        BB.ve_so_do_luong(dong, thu_muc / "g6-so-do-luong", (VB.DANH_MUC.get(tk) or {}).get("chuan", ""), ngon_ngu)
        ket.append({**goc, "tep": f"{THU_MUC}/g6-so-do-luong.png", "trang_thai": "DA_VE",
                    "mo_ta": "Sơ đồ luồng người tham gia/nghiên cứu (số từ "
                             + ("tệp đi kèm và dữ liệu đã khoá" if may else "sổ sàng lọc") + ", đã kiểm số học)"})
    except Exception as e:  # noqa: BLE001
        ket.append({**goc, "trang_thai": "LOI", "ly_do": f"{p.name}: {type(e).__name__}: {str(e)[:300]}"})


def _so_do_thiet_ke(d: Path, thu_muc: Path, ket: List[Dict[str, Any]], ngon_ngu: str) -> None:
    """Sơ đồ thiết kế theo trục thời gian khi biến thể đòi (RECORD-PE 2018 mục 4.b) hoặc đề tài đã khai mốc ở G1."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415
    import bieu_do_bao_cao as BB  # noqa: PLC0415

    try:
        meta = json.loads((Path(d) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    meta = meta if isinstance(meta, dict) else {}
    goc = {"id": "G1", "loai": "so-do-thiet-ke"}
    loi, moc = BT.loi_moc_so_do(meta), BT.moc_so_do(meta)
    if loi:
        ket.append({**goc, "trang_thai": "CHUA_DU_SO", "ly_do": "; ".join(loi)[:300]})
        return
    if not moc:
        return
    try:
        BB.ve_so_do_thiet_ke(moc, thu_muc / "g6-so-do-thiet-ke", ngon_ngu)
        ten = [str(c["nhan"]).strip() for c in moc["cua_so"]]
        import quyet_dinh_da_chot as QD  # noqa: PLC0415

        ket.append({**goc, "tep": f"{THU_MUC}/g6-so-do-thiet-ke.png", "trang_thai": "DA_VE",
                    "mo_ta": "Sơ đồ thiết kế: " + "; ".join(QD.ha_chu_dau(x) for x in ten)})
    except Exception as e:  # noqa: BLE001 — một hình lỗi không làm hỏng các hình khác
        ket.append({**goc, "trang_thai": "LOI", "ly_do": f"{type(e).__name__}: {str(e)[:300]}"})


def _so_ty_le(d: Path, x: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Số của một phân tích chỉ có MỘT tỷ lệ, chép từ tệp tóm tắt của lượt chạy: {"cot", "k", "n", "ty_le", "duoi",
    "tren"} (tỷ lệ 0–1), hoặc `chi_dem` khi mẫu số dưới mức SAP định trước. Chưa có số ⇒ None."""
    try:
        tom = json.loads((Path(d) / f"{x.get('gate') or 'G6'}_analysis_summary.json").read_text(encoding="utf-8"))
        r = tom["ty_le"][0] if len(tom["ty_le"]) == 1 else None
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None
    if not isinstance(r, dict) or not r.get("n") or r.get("so_su_kien") is None:
        return None
    ra = {"cot": str(r.get("cot")), "k": int(r["so_su_kien"]), "n": int(r["n"])}
    ci = r.get("CI_95") or r.get("CI_95_wilson_doc_lap")  # cùng thứ tự ưu tiên với bảng kết quả
    if r.get("chi_dem"):
        return {**ra, "chi_dem": True}
    if r.get("ty_le") is None or not isinstance(ci, (list, tuple)) or len(ci) != 2 or None in ci:
        return None
    return {**ra, "ty_le": float(r["ty_le"]), "duoi": float(ci[0]), "tren": float(ci[1])}


def _bieu_do_ty_le_gop(study: str, d: Path, thu_muc: Path, chi_muc: Optional[Dict[str, Any]],
                       ngon_ngu: str) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """Biểu đồ GỘP các phân tích một tỷ lệ, đúng những biểu đồ mà chương dự kiến kết quả của đề cương đã hứa:
    tỷ lệ các chỉ số chính của từng mục tiêu, và tỷ lệ kết cục chính theo nhóm nhỏ. Trả (danh sách hình, {mã phân tích:
    tên biểu đồ đã mang nó}).

    28/12/2026: mỗi nhóm nhỏ, mỗi chỉ số là một phân tích riêng chỉ có một tỷ lệ nên bước vẽ bỏ qua từng cái; đề cương
    một đề tài cắt ngang hứa bốn biểu đồ mà lượt chạy chỉ ra một. Tên biểu đồ, nhãn và thứ tự lấy từ CÙNG khung của đề
    cương (`khung_bieu_bang`), số chép từ bảng kết quả, không ước lượng lại."""
    import bieu_do_mo_ta as MT  # noqa: PLC0415
    import khung_bieu_bang as KBB  # noqa: PLC0415

    theo_ma = {str(x.get("id")): x for x in (chi_muc or {}).get("phan_tich") or [] if isinstance(x, dict)}
    so = {ma: r for ma, x in theo_ma.items() if x.get("trang_thai") == "DA_CHAY" and (r := _so_ty_le(d, x))}
    if not so:
        return [], {}
    khung = [kh for m in KBB.dung_khung(KBB.nap_ngu_canh(Path(d), study)) for kh in m.khung if kh.loai == "bieu_do"]
    ra: List[Dict[str, Any]] = []
    trong: Dict[str, str] = {}

    def _bo(loai: str, kh: Any, ly_do: str) -> None:
        ra.append({"id": "G6", "loai": loai, "trang_thai": "KHONG_CAN", "ly_do": f"«{kh.ten}»: {ly_do}"})

    def _ve(loai: str, kh: Any, ten: str, ve: Callable[[Path], Any], ma: Sequence[str], them: str = "") -> None:
        try:
            ve(thu_muc / ten)
        except Exception as e:  # noqa: BLE001 — một hình lỗi không làm hỏng các hình khác
            ra.append({"id": "G6", "loai": loai, "trang_thai": "LOI", "ly_do": f"{type(e).__name__}: {str(e)[:300]}"})
            return
        ra.append({"id": "G6", "loai": loai, "tep": f"{THU_MUC}/{ten}.png", "trang_thai": "DA_VE",
                   "mo_ta": kh.ten + them, "phan_tich": list(ma)})
        trong.update(dict.fromkeys(ma, kh.ten))

    for i, kh in enumerate((k for k in khung if k.dac_ta.get("kieu") == "cot_ktc" and k.dac_ta.get("bien")), 1):
        # một biến có thể nằm ở phân tích chính, phụ và nhiều phân tích độ nhạy: biểu đồ chỉ lấy hai vai đầu
        cap = [(nhan, next((ma for ma, r in so.items() if r["cot"] == b and theo_ma[ma].get("vai") in ("chinh", "phu")),
                           None)) for b, nhan in zip(kh.dac_ta["bien"], kh.dac_ta["nhan"])]
        cap = [(nhan, ma) for nhan, ma in cap if ma]
        co = [(nhan, ma) for nhan, ma in cap if not so[ma].get("chi_dem")]
        dem = "; ".join(f"{nhan}: {so[ma]['k']}/{so[ma]['n']} người, chưa tính tỷ lệ vì mẫu số nhỏ"
                        for nhan, ma in cap if so[ma].get("chi_dem"))
        if len(co) < 2:
            if len(cap) >= 2:
                _bo("cot-ktc", kh, f"còn dưới hai tỷ lệ ({dem})")
            continue
        nhom = {nhan: {k: so[ma][k] for k in ("k", "n", "ty_le", "duoi", "tren")} for nhan, ma in co}
        _ve("cot-ktc", kh, f"g6-ty-le-muc-tieu-{i}",
            lambda dich, nhom=nhom: MT.ve_cot_ktc([], "chi_so", dich, ngon_ngu=ngon_ngu, nhom_san=nhom, ktc="wilson",
                                                  muc="1", nhan_bien="Tỷ lệ" if ngon_ngu == "vi" else "Proportion"),
            [ma for _nhan, ma in co], f". {dem}" if dem else "")
    for kh in khung:
        if not (kh.dac_ta.get("ma") and kh.dac_ta.get("phan_tram")):
            continue
        cap = [(nhan, ma) for nhan, ma in zip(kh.dac_ta["nhan_du"], kh.dac_ta["ma"]) if ma in so]
        if len(cap) < 2:
            continue
        cot = {so[ma]["cot"] for _nhan, ma in cap}
        chinh = next((ma for ma, r in so.items() if theo_ma[ma].get("vai") == "chinh" and {r["cot"]} == cot), None)
        if all(so[ma].get("chi_dem") for _nhan, ma in cap):
            _bo("nhom-nho", kh, "mọi nhóm đều dưới mức mẫu số định trước")
            continue
        _ve("nhom-nho", kh, "g6-ty-le-nhom-nho",
            lambda dich, cap=cap, chinh=chinh: MT.ve_ty_le_nhom(
                [{"nhan": nhan, **so[ma]} for nhan, ma in cap], dich,
                chung={"nhan": "Chung" if ngon_ngu == "vi" else "Overall", **so[chinh]} if chinh else None,
                ngon_ngu=ngon_ngu),
            [ma for _nhan, ma in cap])
    return ra, trong


def _meta_de_tai(d: Path) -> Dict[str, Any]:
    try:
        meta = json.loads((Path(d) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return meta if isinstance(meta, dict) else {}


def _thiet_ke_hinh_bien_the(d: Path) -> Optional[str]:
    """Danh mục hình riêng của biến thể thiết kế đề tài khai (`bien_the_thiet_ke.thiet_ke_hinh`); None ⇒ mã chuỗi."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    return BT.thiet_ke_hinh(_meta_de_tai(d))


def _hinh_hoc_con_loi(tep: Path) -> List[str]:
    """Chỗ chữ còn đè nhau hoặc đè lên dữ liệu mà cửa lưu hình chung ghi ở tệp số liệu cạnh ảnh."""
    try:
        return list(json.loads(tep.with_suffix(".json").read_text(encoding="utf-8")).get("hinh_hoc") or [])
    except (OSError, ValueError, AttributeError):
        return []


def _bo_hinh_trung(d: Path, ket: List[Dict[str, Any]]) -> None:
    """30/12/2026 — hai phân tích cùng người, cùng biến cho hai tệp ảnh giống nhau từng byte (ca đầy đủ và phân tích
    chính khi không ai thiếu số liệu, so sánh thô và so sánh hiệu chỉnh): giữ hình của phân tích chính, không có thì
    hình đầu tiên; hình kia xoá và ghi lý do. Nhóm nhỏ luôn giữ hình. Bảng số của từng phân tích không đổi."""
    theo: Dict[str, List[Dict[str, Any]]] = {}
    for h in ket:
        p = Path(d) / str(h.get("tep") or "")
        if h.get("trang_thai") == "DA_VE" and h.get("tep") and h.get("vai") != "nhom_con" and p.is_file():
            theo.setdefault(hashlib.sha256(p.read_bytes()).hexdigest(), []).append(h)
    for nhom in theo.values():
        giu = next((h for h in nhom if h.get("vai") == "chinh"), nhom[0])
        for h in nhom:
            if h is giu or h["tep"] == giu["tep"]:
                continue
            goc = (Path(d) / h.pop("tep")).with_suffix("")
            for duoi in (".png", ".pdf", ".svg", ".json"):
                goc.with_name(goc.name + duoi).unlink(missing_ok=True)
            h.pop("mo_ta", None)
            h |= {"trang_thai": "KHONG_CAN", "trung_voi": giu["id"],
                  "ly_do": f"hình giống hệt hình của phân tích «{giu['id']}»: cùng người, cùng kết cục, cùng cách chia "
                           "nhóm"}


def sinh(study: str, d: Path, phan_tich: Sequence[Dict[str, Any]], chi_muc: Optional[Dict[str, Any]] = None,
         thiet_ke: Optional[str] = None, nap: Optional[Callable] = None, ngon_ngu: str = "vi") -> Dict[str, Any]:
    import bien_the_thiet_ke as BT  # noqa: PLC0415
    import bieu_do_mo_ta as MT  # noqa: PLC0415
    import ve_bieu_do as VB  # noqa: PLC0415
    from dien_giai_ket_qua import THIET_KE_HIEU_SO_NGUY_CO  # noqa: PLC0415

    nap = nap or _nap_mac_dinh
    tu_doi_chung = BT.tu_doi_chung(_meta_de_tai(d))
    thu_muc = Path(d) / THU_MUC
    thu_muc.mkdir(parents=True, exist_ok=True)
    ket: List[Dict[str, Any]] = []
    trong_gop: Dict[str, str] = {}
    try:
        ket, trong_gop = _bieu_do_ty_le_gop(study, Path(d), thu_muc, chi_muc, ngon_ngu)
    except Exception as e:  # noqa: BLE001 — khung đề cương hỏng thì từng phân tích vẫn có hình của nó
        ket.append({"id": "G6", "loai": "cot-ktc", "trang_thai": "LOI",
                    "ly_do": f"biểu đồ gộp các tỷ lệ — {type(e).__name__}: {str(e)[:300]}"})
    cong: Dict[str, str] = {}       # đầu vào của đường cong đã vẽ → phân tích đã vẽ nó
    for pt in phan_tich:
        if pt.get("chua_tu_dong"):
            continue
        dau_vao = _dau_vao_duong_cong(pt.get("tham_so") or {})
        da_ve = cong.get(dau_vao) if pt.get("vai") != "chinh" else None     # phân tích chính luôn có hình của nó
        try:
            for h in hinh_cua_phan_tich(study, {**pt, "duong_cong_da_ve": da_ve,
                                                "trong_bieu_do_gop": trong_gop.get(str(pt["id"]))}, thu_muc, nap,
                                        ngon_ngu, thiet_ke, tu_doi_chung):
                if pt.get("mo_ta") and h.get("mo_ta"):  # chú thích nói rõ hình thuộc phân tích SAP nào
                    h = {**h, "mo_ta": f"{pt['mo_ta']} — {h['mo_ta']}"}
                ket.append({"id": pt["id"], "vai": pt.get("vai"), "trang_thai": "DA_VE", **h})
                if h.get("loai") == "spline" and ket[-1]["trang_thai"] == "DA_VE":
                    cong[dau_vao] = pt["id"]
        except Exception as e:  # noqa: BLE001 — một hình lỗi không làm hỏng các hình khác
            ket.append({"id": pt["id"], "vai": pt.get("vai"), "trang_thai": "LOI",
                        "ly_do": f"{type(e).__name__}: {str(e)[:300]}"})
    _bo_hinh_trung(Path(d), ket)
    nhan_bien = _nhan_de_tai(Path(d), study)
    nhom_cua = {str(p.get("id")): str((p.get("tham_so") or {}).get("group") or "") for p in phan_tich}
    ds_ul = [{**x, "ten_gon": _ten_phan_tich(x.get("mo_ta") or x.get("id") or "", nhan_bien),
              "don_vi_chu": _moi_don_vi(x, str((nhan_bien.get(nhom_cua.get(str(x.get("id")), "")) or {}).get("nhan")
                                               or "")),
              "hieu_so_tac_hai": _hieu_so_tac_hai(d, x)}
             for x in (chi_muc or {}).get("phan_tich") or [] if isinstance(x, dict)]
    # chỉ tính phân tích có ước lượng đưa vào hình rừng: phân tích tỷ lệ, mô tả không có phơi nhiễm
    trong_hinh = {d_["bien"] for bang in _bang_tho_hieu_chinh(
        {"phan_tich": [{**x, "mo_ta": str(x.get("id"))} for x in ds_ul]}).values() for d_ in bang}
    chung = _phoi_nhiem_chung([x for x in ds_ul if str(x.get("id")) in trong_hinh])
    bang_do = _bang_tho_hieu_chinh({"phan_tich": [
        {**x, "mo_ta": x["ten_gon"] + ("" if chung else x["don_vi_chu"])} for x in ds_ul]})
    if thiet_ke in THIET_KE_HIEU_SO_NGUY_CO:
        bang_do = _bo_or_tho_thua(bang_do)
    for do, bang in bang_do.items():
        if not bang:
            continue
        ten = "g6-tho-hieu-chinh" + {"OR": "", "PR": "-pr", "HR": "-hr", "SHR": "-shr", "β": "-beta", "RD": "-rd",
                                     "RR": "-rr", "MD": "-md", "IRR": "-irr"}[do]
        try:
            import bieu_do_hoi_quy as HQ  # noqa: PLC0415

            # 23/12/2026: thử nghiệm và thuần tập đo nguy cơ tích luỹ ⇒ Poisson vững cho RR, không phải PR
            do = "RR" if do == "PR" and thiet_ke in THIET_KE_HIEU_SO_NGUY_CO else do
            HQ.ve_forest_uoc_luong(_xep_theo_vai(bang), do, thu_muc / ten, ngon_ngu,
                                   ten_cot="Phân tích" if ngon_ngu == "vi" else "Analysis")
            ket.append({"id": "G6", "loai": "forest-uoc-luong", "tep": f"{THU_MUC}/{ten}.png", "trang_thai": "DA_VE",
                        "mo_ta": _chu_thich_uoc_luong(do, bang, chung)})
        except Exception as e:  # noqa: BLE001
            ket.append({"id": "G6", "loai": "forest-uoc-luong", "trang_thai": "LOI", "ly_do": str(e)[:300]})
    chinh = next((p for p in phan_tich if p.get("vai") == "chinh" and not p.get("chua_tu_dong")), None)
    if chinh:
        ts = chinh.get("tham_so") or {}
        can = [ts.get(k) for k in ("outcome", "group", "time", "event", "truoc", "sau")] + \
            list(ts.get("covariates") or []) + \
            list(ts.get("ty_le") or []) + list(ts.get("vars") or [])
        if ts.get("loai_dac_thu") == "canh_tranh":
            # 06/12/2026: nguy cơ cạnh tranh — biến phân tích chính là thời gian, mã sự kiện, nhóm và hiệp biến
            can = [ts.get("thoi_gian"), ts.get("su_kien"), ts.get("nhom"), *(ts.get("covariates") or [])]
        if ts.get("loai_dac_thu") == "sinh_thai":
            # 17/12/2026 (loại 11/23): nghiên cứu sinh thái — số ca, số ca kỳ vọng, phơi nhiễm và hiệp biến khu vực
            can = [ts.get("outcome"), ts.get("ky_vong"), ts.get("phoi_nhiem"), *(ts.get("covariates") or [])]
        if ts.get("loai_dac_thu") == "giai_thua":
            # 17/12/2026 (loại 13/23): thử nghiệm giai thừa 2 × 2 — kết cục, hai yếu tố và hiệp biến
            can = [ts.get("outcome"), ts.get("yeu_to_a"), ts.get("yeu_to_b"), *(ts.get("covariates") or [])]
        if ts.get("loai_dac_thu") == "di_truyen":
            # 17/12/2026 (loại 12/23): liên quan di truyền — nhóm bệnh–chứng, kiểu gen và hiệp biến
            can = [ts.get("nhom"), ts.get("kieu_gen"), *(ts.get("covariates") or [])]
        if ts.get("loai_dac_thu") == "sccs":
            # 17/12/2026 (loại 10/23): chuỗi ca tự đối chứng — giai đoạn quan sát, ngày biến cố, ngày phơi nhiễm
            can = [ts.get("quan_sat"), ts.get("bien_co"), ts.get("phoi_nhiem")]
        if ts.get("loai_dac_thu") == "ca_thuan_tap":
            # 17/12/2026 (loại 8/23): ca–thuần tập — thời gian, biến cố, cờ tiểu thuần tập, nhóm và hiệp biến
            can = [ts.get("thoi_gian"), ts.get("bien_co"), ts.get("tieu_thuan_tap"), ts.get("nhom"),
                   *(ts.get("covariates") or [])]
        if ts.get("loai_dac_thu") == "do_lap" and ts.get("cot_lan_do"):
            # 06/12/2026: đo lặp dạng rộng — «outcome» là tên cột của dạng DÀI dựng ra, không có trong dữ liệu khoá;
            # kiểu thiếu là của cột nhóm + từng lần đo (thấy rõ bỏ cuộc đơn điệu theo lịch) + biến nền
            can = [ts.get("nhom"), *ts["cot_lan_do"], *(ts.get("vars") or [])]
        can = list(dict.fromkeys(c for c in can if c))
        if len(can) >= 2:
            try:
                # 27/12/2026: `loc` của phân tích chính, không phải mọi bản ghi — hồ sơ BTM có 84 người bị loại, hình in
                # «thiếu 17,9%» ở mọi biến, kể cả kết cục chính mà mẫu 385 người không ai thiếu
                df = nap(study, can, ts.get("loc"))
                if not df[can].isna().to_numpy().any():
                    # 24/12/2026: không ô nào thiếu mà vẫn vẽ ⇒ hình trống trục từ −0,05 tới 0,05
                    ket.append({"id": chinh["id"], "loai": "thieu", "trang_thai": "KHONG_CAN",
                                "ly_do": f"{len(can)} biến phân tích chính không có giá trị thiếu"})
                    can = []
                else:
                    MT.ve_thieu(_dong(df[can]), thu_muc / "g6-du-lieu-thieu", can, ngon_ngu,
                                nhan={c: (nhan_bien.get(c) or {}).get("nhan") or c for c in can})
            except Exception as e:  # noqa: BLE001
                ket.append({"id": chinh["id"], "loai": "thieu", "trang_thai": "LOI", "ly_do": str(e)[:300]})
                can = []
        if len(can) >= 2:
            try:
                ket.append({"id": chinh["id"], "loai": "thieu", "tep": f"{THU_MUC}/g6-du-lieu-thieu.png",
                            "mo_ta": "Kiểu dữ liệu thiếu của các biến phân tích chính", "trang_thai": "DA_VE"})
            except Exception as e:  # noqa: BLE001
                ket.append({"id": chinh["id"], "loai": "thieu", "trang_thai": "LOI", "ly_do": str(e)[:300]})
    # 05/12/2026 (lượt trọn vòng ITS 4): biến thể có danh mục hình riêng đi trước mã chuỗi — trước đó G6 của ITS luôn
    # báo «thiếu bắt buộc: forest_uoc_luong» và bỏ qua hình chuỗi thời gian đã vẽ
    tk = _thiet_ke_hinh_bien_the(Path(d)) or VB.BI_DANH.get(thiet_ke or "", thiet_ke or "")
    _so_do_luong(study, Path(d), thu_muc, chi_muc, tk, ket, ngon_ngu, nap)
    _so_do_thiet_ke(Path(d), thu_muc, ket, ngon_ngu)
    kiem = VB.kiem_thu_muc(thu_muc, tk, ngon_ngu) if tk in VB.DANH_MUC else {
        "thiet_ke": thiet_ke, "ghi_chu": "thiết kế chưa có trong danh mục hình — bỏ qua kiểm"}
    for h in ket:
        if h.get("tep") and (con_loi := _hinh_hoc_con_loi(Path(d) / h["tep"])):
            h["hinh_hoc"] = con_loi
    kq = {"study": study, "ngon_ngu": ngon_ngu, "hinh": ket,
          "dem": {"DA_VE": sum(1 for x in ket if x["trang_thai"] == "DA_VE"),
                  "LOI": sum(1 for x in ket if x["trang_thai"] == "LOI"),
                  "CHU_DE_NHAU": sum(1 for x in ket if x.get("hinh_hoc"))},
          "kiem_danh_muc": kiem, "disclaimer": CAN_KIEM}
    tam = Path(d) / (TEP_KQ + ".tam")
    tam.write_text(json.dumps(kq, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    tam.replace(Path(d) / TEP_KQ)
    return kq


def md_bieu_do(kq: Dict[str, Any]) -> str:
    """Mục «Biểu đồ kết quả» cho chỉ mục G6 (markdown)."""
    import ve_bieu_do as VB  # noqa: PLC0415

    dong = ["", "## Biểu đồ kết quả (tự sinh)", "",
            f"{kq['dem']['DA_VE']} hình đã vẽ · {kq['dem']['LOI']} lỗi. Mỗi hình kèm PDF vector và JSON số liệu.", "",
            "| phân tích | loại | tệp | ghi chú |", "|---|---|---|---|"]
    # 27/12/2026: hình cố ý không vẽ từng bị ghi «LỖI», bác sĩ đọc tưởng bước vẽ hỏng
    dau = {"KHONG_CAN": "không vẽ", "CHUA_DU_SO": "chờ số"}
    for h in kq["hinh"]:
        dong.append(f"| {h['id']} | {h.get('loai', '')} | {h.get('tep', '')} | "
                    f"{h.get('mo_ta', '') if h['trang_thai'] == 'DA_VE' else dau.get(h['trang_thai'], 'LỖI')}"
                    f"{'' if h['trang_thai'] == 'DA_VE' else ': ' + h.get('ly_do', '')[:120]} |")
    xau = [h for h in kq["hinh"] if h.get("hinh_hoc")]
    if xau:
        dong += ["", f"{len(xau)} hình còn chữ đè nhau hoặc đè lên dữ liệu, sửa trước khi đưa vào bài:"]
        dong += [f"- `{h['tep']}`: {'; '.join(h['hinh_hoc'][:3])}" for h in xau]
    k = kq.get("kiem_danh_muc") or {}
    if k.get("thieu_bat_buoc"):
        dong += ["", "Hình BẮT BUỘC theo chuẩn báo cáo còn thiếu (cần số liệu ngoài dữ liệu phân tích, "
                     "vd số sàng lọc):"]
        for x in k["thieu_bat_buoc"]:
            cc, lenh, mo_ta = VB.HINH[x]
            dong.append(f"- {mo_ta}: `python3 tools/{cc} {lenh} --du-lieu … --ra exports/<mã>/{THU_MUC}/…`")
    return "\n".join(dong) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--study", required=True)
    ap.add_argument("--ngon-ngu", default="vi", choices=("vi", "en"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    import chay_sap_g6 as CS  # noqa: PLC0415

    d = CS.thu_muc(a.study)
    dt = CS.doc_dac_ta(d)
    chi_muc = CS._doc_json(d / CS.TEP_KQ_JSON)
    meta = CS._doc_json(d / "study_meta.json")
    g1 = (meta.get("gate_params") or {}).get("G1") or {}
    kq = sinh(a.study, d, dt.get("phan_tich") or [], chi_muc, str(g1.get("design") or meta.get("design_code") or ""),
              ngon_ngu=a.ngon_ngu)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1, default=str))
    else:
        print(md_bieu_do(kq))
        print(CAN_KIEM)
    return 0 if kq["dem"]["LOI"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
