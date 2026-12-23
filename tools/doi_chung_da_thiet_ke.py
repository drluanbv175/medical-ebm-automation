#!/usr/bin/env python3
"""ĐỐI CHỨNG CÔNG KHAI THEO THIẾT KẾ — chạy bộ máy G6 trên dữ liệu THẬT đã công bố, so với số bài báo in (23/12/2026).

VÌ SAO
------
`doi_chung_cong_khai.py` mới có MỘT bộ (cắt ngang). Mọi thiết kế khác chỉ được đo bằng dữ liệu tự sinh: bộ máy tìm lại
tham số do chính hệ đặt ra, chưa chứng tỏ tái lập được kết quả người khác đã công bố. Mô-đun này thêm thuần tập sống
còn, bệnh chứng, độ chính xác chẩn đoán, mô hình dự báo và phân tích gộp.

LUẬT SO
-------
* Ước lượng phải trùng, dung sai và nguyên nhân lệch đã biết nằm ở `config/doi_chung_cong_khai_dang_ky.json`, ghi TRƯỚC
  khi mở dữ liệu; mô-đun chỉ ĐỌC tệp đó. Trùng = số của hệ nằm trong ± nửa đơn vị cuối của số bài in; KTC so từng cận.
* Nguyên nhân thấy SAU khi chạy chỉ được nhận khi có phép chứng minh chạy trên chính dữ liệu (hàm `nguyen_nhan_sau_*`);
  phép chứng minh không còn đúng thì ô quay về LECH_CHUA_RO.
* Năm trạng thái: TRUNG · LECH_KHAI_TRUOC · LECH_CHUNG_MINH_SAU · LECH_CHUA_RO · KHONG_CO_SO (tệp công khai không đủ
  biến để tính). Bộ ĐẠT khi không ước lượng bắt buộc nào ở hai trạng thái cuối.
* Số của hệ lấy thẳng từ hàm G6 đang chạy cho đề tài thật (`run_stats_analysis`, `phan_tich_thiet_ke_dac_thu`), không có
  công thức riêng cho đối chứng.

DỮ LIỆU
-------
Tệp gốc KHÔNG vào git: nguồn, số byte, SHA-256 và cách tải ở `config/doi_chung_cong_khai_tep.json`. Trong git chỉ có CSV
dẫn xuất tối thiểu (cột cần cho mô hình, không mã người) ở `tests/fixtures/doi_chung_cong_khai/<bộ>.csv`, kiểm SHA-256
trước mỗi lần đọc; `--dan-xuat THƯ_MỤC` dựng lại từ tệp gốc và so băm.

Dùng:  python tools/doi_chung_da_thiet_ke.py [--bo MÃ] [--chi-tiet] [--json]
       python tools/doi_chung_da_thiet_ke.py --dan-xuat THƯ_MỤC [--bo MÃ] [--ghi]
Mã thoát: 0 mọi bộ ĐẠT · 1 có bộ KHÔNG ĐẠT · 2 lỗi dữ liệu.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

GOC = Path(__file__).resolve().parents[1]
if str(GOC / "tools") not in sys.path:
    sys.path.insert(0, str(GOC / "tools"))
TEP_DANG_KY = GOC / "config" / "doi_chung_cong_khai_dang_ky.json"
TEP_KHAI = GOC / "config" / "doi_chung_cong_khai_tep.json"
THU_MUC_CSV = GOC / "tests" / "fixtures" / "doi_chung_cong_khai"

TRANG_THAI = ("TRUNG", "LECH_KHAI_TRUOC", "LECH_CHUNG_MINH_SAU", "LECH_CHUA_RO", "KHONG_CO_SO")
#: bộ ⇒ hàm dựng bảng phân tích từ tệp gốc / hàm chạy bộ máy / hàm chứng minh nguyên nhân sau
DUNG: Dict[str, Callable[[Path], Any]] = {}
CHAY: Dict[str, Callable[[Any], Dict[str, Dict[str, Any]]]] = {}
CHUNG_MINH: Dict[str, Callable[[Any, Dict[str, Any]], Dict[str, Dict[str, Any]]]] = {}


class LoiDuLieu(ValueError):
    """Tệp sai SHA-256, thiếu cột hoặc chưa khai — không đọc bừa."""


def _json(p: Path) -> Dict[str, Any]:
    return json.loads(p.read_text(encoding="utf-8"))


def dang_ky() -> Dict[str, Any]:
    return _json(TEP_DANG_KY)["bo"]


def khai_tep() -> Dict[str, Any]:
    return _json(TEP_KHAI)["bo"]


def bam_van_ban(p: Path) -> str:
    """SHA-256 của tệp chữ sau khi quy mọi xuống dòng về LF (git trên Windows có thể đổi thành CRLF)."""
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def doc(bo: str, p: Optional[Path] = None):
    """DataFrame dẫn xuất của một bộ; sai băm hoặc sai cột ⇒ LoiDuLieu."""
    import pandas as pd  # noqa: PLC0415

    k = khai_tep()[bo]["dan_xuat"]
    p = Path(p or THU_MUC_CSV / k["tep"])
    if bam_van_ban(p) != k["sha256"]:
        raise LoiDuLieu(f"{p.name}: SHA-256 không khớp sổ khai — không dùng tệp đã bị sửa")
    df = pd.read_csv(p)
    if list(df.columns) != list(k["cot"]) or len(df) != k["so_dong"]:
        raise LoiDuLieu(f"{p.name}: cột hoặc số dòng khác sổ khai")
    return df


def dan_xuat(bo: str, thu_muc: Path, ghi: bool = False) -> Dict[str, Any]:
    """Dựng lại CSV từ tệp gốc đã tải (kiểm số byte + SHA-256 từng tệp) rồi so băm với bản trong git."""
    k = khai_tep()[bo]
    goc = Path(thu_muc) / bo
    for t in k["tep_goc"]:
        p = goc / t["ten"]
        if not p.is_file():
            raise LoiDuLieu(f"{bo}: thiếu tệp gốc {t['ten']} — tải từ {t['url']}")
        nd = p.read_bytes()
        if len(nd) != t["byte"] or hashlib.sha256(nd).hexdigest() != t["sha256"]:
            raise LoiDuLieu(f"{bo}: {t['ten']} khác bản đã khai (số byte hoặc SHA-256)")
    df = DUNG[bo](goc)
    noi_dung = df.to_csv(index=False, lineterminator="\n")
    bam = hashlib.sha256(noi_dung.encode("utf-8")).hexdigest()
    if ghi:
        (THU_MUC_CSV / k["dan_xuat"]["tep"]).write_text(noi_dung, encoding="utf-8", newline="\n")
    return {"bo": bo, "sha256": bam, "so_dong": len(df), "cot": list(df.columns),
            "khop": bam == k["dan_xuat"].get("sha256")}


# ───────────────────────────── phép so ─────────────────────────────
def khop(he: Optional[float], bai: float, so_le: int) -> bool:
    """Số của hệ nằm trong ± nửa đơn vị cuối của số bài in (sai số làm tròn, không rộng hơn)."""
    return he is not None and math.isfinite(he) and abs(he - bai) <= 0.5 * 10 ** -so_le + 1e-9


def cat_duoi(x: float, so_le: int) -> float:
    """Bỏ chữ số thừa, KHÔNG làm tròn (một số bài in kiểu này)."""
    return math.floor(x * 10 ** so_le + 1e-9) / 10 ** so_le


def _phan_lech(u: Dict[str, Any], x: Dict[str, Any]) -> List[str]:
    lech = []
    if not khop(x["gia_tri"], u["gia_tri"], u["so_le"]):
        lech.append("gia_tri")
    if u["ktc"] is not None:
        ktc = x.get("ktc") or [None, None]
        if not all(khop(a, b, u["so_le"]) for a, b in zip(ktc, u["ktc"])):
            lech.append("ktc")
    return lech


def doi_chieu(bo: str, he: Dict[str, Dict[str, Any]], sau: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """So từng ước lượng đã đăng ký với số của hệ. `sau[ma]` = {ly_do, bang_chung, phan} từ phép chứng minh.

    Nguyên nhân khai trước có `phan` = so_le_cuoi chỉ được nhận khi phép chứng minh trên dữ liệu cũng nhận ô đó (điều
    kiện đã ghi trong tệp đăng ký); hai loại `gia_tri`/`ktc` được nhận đúng phần đã khai."""
    d = dang_ky()[bo]
    truoc: Dict[str, List[Dict[str, Any]]] = {}
    for n in d["nguyen_nhan_khai_truoc"]:
        for ma in n["ma"]:
            truoc.setdefault(ma, []).append(n)
    dong = []
    for u in d["uoc_luong"]:
        x, ma = he.get(u["ma"]), u["ma"]
        ra = {**u, "he": x, "nguyen_nhan": None, "bang_chung": None}
        if not x or x.get("gia_tri") is None:
            ra.update(trang_thai="KHONG_CO_SO", nguyen_nhan=(x or {}).get("ly_do"))
            dong.append(ra)
            continue
        lech = set(_phan_lech(u, x))
        cm = sau.get(ma)
        nhan_truoc = [n for n in truoc.get(ma, []) if (n["phan"] in lech) or (n["phan"] == "so_le_cuoi" and cm)]
        phu_truoc = {p for n in nhan_truoc for p in (lech if n["phan"] == "so_le_cuoi" else {n["phan"]})}
        if not lech:
            ra["trang_thai"] = "TRUNG"
        elif lech <= phu_truoc:
            ra.update(trang_thai="LECH_KHAI_TRUOC", nguyen_nhan=nhan_truoc[0]["ly_do"],
                      bang_chung=(cm or {}).get("bang_chung"))
        elif cm and lech <= phu_truoc | set(cm["phan"]):
            ra.update(trang_thai="LECH_CHUNG_MINH_SAU", nguyen_nhan=cm["ly_do"], bang_chung=cm["bang_chung"])
        else:
            ra["trang_thai"] = "LECH_CHUA_RO"
        ra["phan_lech"] = sorted(lech)
        dong.append(ra)
    dem = {t: sum(x["trang_thai"] == t for x in dong) for t in TRANG_THAI}
    hong = [x["ma"] for x in dong if x["vai_tro"] == "bat_buoc" and x["trang_thai"] in TRANG_THAI[3:]]
    return {"bo": bo, "thiet_ke": d["thiet_ke"], "pmid": d["nguon"]["pmid"], "tong": len(dong), "dem": dem,
            "bat_buoc_hong": hong, "ket": "KHONG_DAT" if hong else "DAT", "dong": dong}


def chay(bo: str, df: Any = None) -> Dict[str, Any]:
    df = doc(bo) if df is None else df
    he = CHAY[bo](df)
    sau = CHUNG_MINH[bo](df, he) if bo in CHUNG_MINH else {}
    return doi_chieu(bo, he, sau)


def bang_tong_hop(kq: List[Dict[str, Any]]) -> str:
    ra = ["| Bộ | Thiết kế | PMID | Ước lượng | Trùng | Lệch, khai trước | Lệch, chứng minh sau | Lệch chưa rõ | "
          "Không có số | Kết |", "|---|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for k in kq:
        ra.append("| " + " | ".join([k["bo"], k["thiet_ke"], k["pmid"], str(k["tong"]),
                                      *(str(k["dem"][t]) for t in TRANG_THAI), k["ket"]]) + " |")
    ra.extend(f"| {bo} | {dang_ky()[bo]['thiet_ke']} | {dang_ky()[bo]['nguon']['pmid']} | "
              f"{len(dang_ky()[bo]['uoc_luong'])} | — | — | — | — | — | KHÔNG CHẠY ĐƯỢC: {k['khong_chay_duoc']} |"
              for bo, k in khai_tep().items() if k.get("khong_chay_duoc"))
    return "\n".join(ra)


# ───────────────────────────── thuần tập sống còn ─────────────────────────────
COX_BIEN = ("tuoi", "gioi", "ef_30_45", "ef_tren_45", "hut_thuoc", "dai_thao_duong", "tang_huyet_ap", "creatinin",
            "natri", "log_cpk", "thieu_mau", "tieu_cau_q1", "tieu_cau_q3")


def _dung_suy_tim(goc: Path):
    """Mã hoá đúng mục Phương pháp của bài: EF ≤ 30 tham chiếu, tiểu cầu so với khoảng giữa hai tứ phân vị."""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    g = pd.read_csv(goc / "S1 Data.csv")
    ef, tc = g["Ejection.Fraction"], g["Pletelets"]
    q1, q3 = tc.quantile([0.25, 0.75])
    return pd.DataFrame({
        "theo_doi_ngay": g["TIME"], "tu_vong": g["Event"], "tuoi": g["Age"], "gioi": g["Gender"],
        "ef_30_45": ((ef > 30) & (ef <= 45)).astype(int), "ef_tren_45": (ef > 45).astype(int),
        "hut_thuoc": g["Smoking"], "dai_thao_duong": g["Diabetes"], "tang_huyet_ap": g["BP"],
        "creatinin": (g["Creatinine"] > 1.5).astype(int), "natri": g["Sodium"],
        "log_cpk": np.log(g["CPK"]).round(10), "thieu_mau": g["Anaemia"],
        "tieu_cau_q1": (tc <= q1).astype(int), "tieu_cau_q3": (tc >= q3).astype(int)})


def _chay_suy_tim(df) -> Dict[str, Dict[str, Any]]:
    """Bộ máy chỉ in HR của biến nhóm ⇒ khớp lại CÙNG mô hình 13 biến, lần lượt đặt từng biến làm biến nhóm."""
    import run_stats_analysis as G  # noqa: PLC0415

    ra = {}
    for b in COX_BIEN:
        k = G.survival_model(df, "theo_doi_ngay", "tu_vong", b, [c for c in COX_BIEN if c != b])
        a = k.get("adjusted") or {}
        ra[f"hr_{b}"] = {"gia_tri": a.get("HR"), "ktc": a.get("CI_95"), "n": k["n"], "bien_co": k["n_events"]}
    return ra


DUNG["thuan_tap_suy_tim"], CHAY["thuan_tap_suy_tim"] = _dung_suy_tim, _chay_suy_tim


CKD_NEN = {"tuoi": "age", "gioi": "gender", "tang_huyet_ap": "hypertension", "dai_thao_duong": "diabetes",
           "tim_mach_nen": "prevalence of CVD"}
CKD_THEM = {"hemoglobin": "Hb", "albumin": "Alb", "uc_he_renin": "use of RAASi"}
CKD_KET_CUC = {"tien_trien_than": "CKD progression", "tim_mach": "development of CVD", "tu_vong": "death"}
CKD_MO_HINH = {"tho": [], "mh1": [*CKD_NEN], "mh2": [*CKD_NEN, *CKD_THEM]}


def _dung_ckd_route(goc: Path):
    """Người theo dõi trên 6 tháng và có phân nhóm protein niệu (926; bài ghi 927)."""
    import pandas as pd  # noqa: PLC0415

    g = pd.read_excel(goc / "ROUTE_proteinuria_dataset.xlsx")
    g = g[(g["≥6M followed"] == 1) & g["proteinuria"].notna()].reset_index(drop=True)
    ra = {"protein_nieu_binh_thuong": 1 - g["proteinuria"].astype(int),
          **{k: g[c] for k, c in {**CKD_NEN, **CKD_THEM}.items()}}
    for k, c in CKD_KET_CUC.items():
        ra |= {k: g[c].astype(int), f"ngay_{k}": g[f"{c}_duration"]}
    return pd.DataFrame(ra)


def _chay_ckd_route(df) -> Dict[str, Dict[str, Any]]:
    import run_stats_analysis as G  # noqa: PLC0415

    ra = {}
    for k in CKD_KET_CUC:
        for ten, bien in CKD_MO_HINH.items():
            m = G.survival_model(df, f"ngay_{k}", k, "protein_nieu_binh_thuong", bien)
            x = (m.get("adjusted") if bien else m["crude"]) or {}
            ra[f"hr_{k}_{ten}"] = {"gia_tri": x.get("HR"), "ktc": x.get("CI_95"), "n": m["n"], "bien_co": m["n_events"]}
    return ra


DUNG["thuan_tap_ckd_route"], CHAY["thuan_tap_ckd_route"] = _dung_ckd_route, _chay_ckd_route


# ───────────────────────────── bệnh chứng ─────────────────────────────
LOGIT_BIEN = ("tuoi", "bmi", "nong_dan", "tieu_hoc", "da_sinh", "kham_thai_tu_4", "tien_su_sinh_non", "ra_mau",
              "tien_san_giat", "thuoc_la_thu_dong")
#: Bảng 2 in «9.55 (2.80–32.4)»: cận trên của tiền sản giật chỉ có MỘT số lẻ, khác hai số còn lại của dòng
SO_LE_IN_RIENG = {("or_tien_san_giat", 2): 1}


def _dung_sinh_non(goc: Path):
    """Đọc .sav bằng R (gói foreign): Python của dự án không có bộ đọc SPSS. Tham chiếu theo Bảng 2 của bài."""
    import io  # noqa: PLC0415
    import subprocess  # noqa: PLC0415

    import pandas as pd  # noqa: PLC0415
    from cau_noi_spss import tim_rscript  # noqa: PLC0415

    rs = tim_rscript()
    if not rs:
        raise LoiDuLieu("cần Rscript để đọc tệp .sav gốc")
    ma = ('a <- commandArgs(TRUE); suppressWarnings(d <- foreign::read.spss(a[1], to.data.frame = TRUE, '
          'use.value.labels = FALSE)); write.csv(d, stdout(), row.names = FALSE, na = "")')
    kq = subprocess.run([rs, "--vanilla", "-e", ma, str(goc / "pone.0240289.s002.sav")], capture_output=True,
                        text=True, encoding="utf-8", timeout=120)
    if kq.returncode:
        raise LoiDuLieu(f"R không đọc được tệp .sav: {kq.stderr[-300:]}")
    g = pd.read_csv(io.StringIO(kq.stdout))
    df = pd.DataFrame({
        "sinh_non": g["preterm_cat"], "tuoi": g["maternal_age"], "bmi": g["BMI"].round(10), "nong_dan": g["occu_cat"],
        "tieu_hoc": 1 - g["edu_cat"], "da_sinh": g["parity_cat"], "kham_thai_tu_4": g["ANC_cat"],
        "tien_su_sinh_non": g["preterm_history"], "ra_mau": g["bleeding"], "tien_san_giat": g["eclampsia"],
        "thuoc_la_thu_dong": g["SHS_cat"]})
    nguyen = [c for c in df.columns if c != "bmi"]
    return df.astype({c: int for c in nguyen})


def _chay_sinh_non(df) -> Dict[str, Dict[str, Any]]:
    import run_stats_analysis as G  # noqa: PLC0415

    nhom = "thuoc_la_thu_dong"
    k = G.multivariate_model(df, "sinh_non", nhom, [b for b in LOGIT_BIEN if b != nhom], "binary")
    return {f"or_{r['variable']}": {"gia_tri": r["OR_adj"], "ktc": r["CI_95"], "n": len(df)}
            for r in k.get("results", [])}


def nguyen_nhan_sau_sinh_non(df, he) -> Dict[str, Dict[str, Any]]:
    """Bài CẮT ĐUÔI thay vì làm tròn. Chứng minh: mọi con số của Bảng 2 (10 OR, 20 cận KTC) đều bằng số của hệ bỏ chữ
    số thừa; chỉ một số không khớp là phép chứng minh đổ và mọi ô lệch quay về CHƯA RÕ. Phát hiện SAU khi thấy kết quả.

    Dùng `du_bao` (cùng hồi quy logistic, không làm tròn) vì cắt đuôi phải xét trên số đủ chữ số."""
    import phan_tich_thiet_ke_dac_thu as T  # noqa: PLC0415

    du = {h["bien"]: [h["or"], *h["ci_95"]]
          for h in T.du_bao(df.to_dict("records"), "sinh_non", list(LOGIT_BIEN))["he_so"]}
    cat = tron = tong = 0
    for u in dang_ky()["benh_chung_sinh_non_vn"]["uoc_luong"]:
        for i, (x, bai) in enumerate(zip(du[u["ma"][3:]], [u["gia_tri"], *u["ktc"]])):
            le = SO_LE_IN_RIENG.get((u["ma"], i), u["so_le"])
            tong += 1
            cat += abs(cat_duoi(x, le) - bai) < 1e-9
            tron += khop(x, bai, le)
    if cat != tong:
        return {}
    bc = f"cắt đuôi khớp {cat}/{tong} con số của Bảng 2, làm tròn chỉ khớp {tron}/{tong}"
    return {ma: {"ly_do": "bài in số cắt đuôi, không làm tròn", "bang_chung": bc, "phan": ["gia_tri", "ktc"]}
            for ma in he}


DUNG["benh_chung_sinh_non_vn"], CHAY["benh_chung_sinh_non_vn"] = _dung_sinh_non, _chay_sinh_non
CHUNG_MINH["benh_chung_sinh_non_vn"] = nguyen_nhan_sau_sinh_non


# ───────────────────────────── độ chính xác chẩn đoán ─────────────────────────────
#: dấu hiệu (mã đăng ký) ⇒ tên cột của tác giả; cả tám đều đã mã 0/1
DENGUE_COT = {"hct": "Hct_Rise", "co_truong_tran_dich": "Ascite_Efusion", "tut_hatt_tu_the": "Postural SBPFall >10.33%",
              "gan_to": "Hepatomegaly", "li_bi": "Lethargy", "non_keo_dai": "Severe Vomiting",
              "dau_bung": "Severe Abdominal pain", "xuat_huyet_niem_mac": "Mucosal Bleeding"}
CHI_SO_CHAN_DOAN = {"se": "do_nhay", "sp": "do_dac_hieu", "npv": "npv", "ppv": "ppv"}


def _dung_dengue(goc: Path):
    import pandas as pd  # noqa: PLC0415

    g = pd.read_excel(goc / "Dengue_F1000.xlsx")
    return pd.DataFrame({"nang": g["Severe_Dengue"], **{k: g[c] for k, c in DENGUE_COT.items()}}).astype(int)


def _chay_dengue(df) -> Dict[str, Dict[str, Any]]:
    import phan_tich_thiet_ke_dac_thu as T  # noqa: PLC0415

    hang, ra = df.to_dict("records"), {}
    for dau in DENGUE_COT:
        k = T.chan_doan(hang, "nang", dau, 1)
        for ma, ten in CHI_SO_CHAN_DOAN.items():
            v = k[ten]
            ra[f"{ma}_{dau}"] = {"gia_tri": 100 * v["uoc_luong"], "k": v["k"], "n": v["n"]}
    return ra


DUNG["chan_doan_dengue"], CHAY["chan_doan_dengue"] = _dung_dengue, _chay_dengue


# ───────────────────────────── mô hình dự báo ─────────────────────────────
#: AUC in ở mục Kết quả của bài (3 số lẻ); Tóm tắt in 2 số lẻ và có chỗ khác mục Kết quả
PACD_AUC_KET_QUA = {"auc_noi_khoa_pacd": 0.760, "auc_noi_khoa_pacd_spi": 0.833, "auc_than_kinh_pacd": 0.683,
                    "auc_than_kinh_pacd_spi": 0.778}
PACD_NHOM = {"noi_khoa": 0, "than_kinh": 1}


def _dung_pacd(goc: Path):
    """Quần thể xác định bằng CỠ MẪU của bài (nội khoa 1.342/150, thần kinh 402/94), không bằng OR hay AUC: người đủ
    PACD ngày 1, SPI, nơi xuất viện, và trước nhập viện không ở viện dưỡng lão hay cơ sở khác."""
    import pandas as pd  # noqa: PLC0415

    g = pd.read_stata(goc / "Koch_PACD_SPI_v7.dta")
    truoc = ["homewards", "homewards (External nursing care)", "others"]
    g = g[g[["PACD_day1", "spi_score", "discharge_location_endpoint"]].notna().all(axis=1)
          & g["Preentrylocation"].isin(truoc)]
    return pd.DataFrame({
        "than_kinh": (g["discipline"].astype(str) == "neurological").astype(int),
        "toi_co_so_cham_soc": (g["discharge_location_endpoint"].astype(str) != "homewards").astype(int),
        "pacd": g["PACD_day1"].astype(float), "spi": g["spi_score"].astype(float)}).reset_index(drop=True)


def _chay_pacd(df) -> Dict[str, Dict[str, Any]]:
    import phan_tich_thiet_ke_dac_thu as T  # noqa: PLC0415

    ra: Dict[str, Dict[str, Any]] = {}
    for ten, ma in PACD_NHOM.items():
        hang = df[df["than_kinh"] == ma].to_dict("records")
        for duoi, bien in (("pacd", ["pacd"]), ("pacd_spi", ["pacd", "spi"])):
            k = T.du_bao(hang, "toi_co_so_cham_soc", bien)
            ra[f"auc_{ten}_{duoi}"] = {"gia_tri": k["c_statistic"]["auc"], "n": k["n"], "bien_co": k["n_bien_co"]}
            if ten == "noi_khoa" and len(bien) == 2:
                for h in k["he_so"][1:]:
                    x = {"gia_tri": h["or"], "ktc": h["ci_95"], "n": k["n"], "bien_co": k["n_bien_co"]}
                    ra[f"or_{h['bien']}"] = ra[f"ktc_or_{h['bien']}"] = x
    return ra


def nguyen_nhan_sau_pacd(df, he) -> Dict[str, Dict[str, Any]]:
    """Tóm tắt của bài khác chính mục Kết quả. Chỉ nhận ô mà AUC của hệ trùng số 3 số lẻ ở mục Kết quả."""
    return {ma: {"ly_do": "Tóm tắt của bài in khác mục Kết quả",
                 "bang_chung": f"hệ {he[ma]['gia_tri']:.4f}, mục Kết quả in {v:.3f}", "phan": ["gia_tri"]}
            for ma, v in PACD_AUC_KET_QUA.items() if khop(he[ma]["gia_tri"], v, 3)}


DUNG["du_bao_pacd"], CHAY["du_bao_pacd"], CHUNG_MINH["du_bao_pacd"] = _dung_pacd, _chay_pacd, nguyen_nhan_sau_pacd


# ───────────────────────────── phân tích gộp ─────────────────────────────
#: phân nhóm theo so sánh của Hình 4; nghiên cứu không có tên ở đây thuộc nhóm thêm vào phác đồ ba thuốc
POLYPHENOL_NHOM = {"Zhang L": "so_gia_duoc", "Li ZX": "so_gia_duoc", "Puram S": "so_gia_duoc",
                   "Rahnama M": "so_bismuth", "Momeni A": "so_bismuth", "Hekmatdoost A": "them_phac_do_4"}
GOP_COT = ("nghien_cuu", "bien_co_can_thiep", "n_can_thiep", "bien_co_chung", "n_chung")


def _dung_polyphenol(goc: Path):
    import pandas as pd  # noqa: PLC0415

    g = pd.read_csv(goc / "stata.csv")
    ten = g["Author"].str.strip()
    return pd.DataFrame({"nghien_cuu": ten, "nhom": [POLYPHENOL_NHOM.get(t, "them_phac_do_3") for t in ten],
                         "bien_co_can_thiep": g["EN(TG)"], "n_can_thiep": g["TN(TG)"], "bien_co_chung": g["EN(CG)"],
                         "n_chung": g["TN(CG)"]})


def _chay_polyphenol(df) -> Dict[str, Dict[str, Any]]:
    import phan_tich_thiet_ke_dac_thu as T  # noqa: PLC0415

    k = T.gop(df.to_dict("records"), *GOP_COT, phan_nhom="nhom")
    ra = {"rr_gop": {"gia_tri": k["rr_gop_ngau_nhien"], "ktc": k["ci_95"], "k": k["k"]},
          "i2_gop": {"gia_tri": k["i2_pct"]},
          "rr_tac_dung_phu": {"gia_tri": None, "ly_do": "tệp công khai không có số đếm tác dụng phụ"}}
    ra.update({f"rr_{n['ma']}": {"gia_tri": n["rr"], "ktc": n["ci_95"], "k": n["k"]} for n in k["phan_nhom"]["nhom"]})
    return ra


def gop_revman(df) -> Dict[str, Any]:
    """Hiệu ứng ngẫu nhiên theo RevMan 5 khi chọn Mantel–Haenszel: Q tính quanh RR gộp Mantel–Haenszel (bộ máy tính
    quanh ước lượng nghịch đảo phương sai), τ² DerSimonian–Laird từ Q đó, rồi gộp nghịch đảo phương sai như thường."""
    ln = []
    tu = mau = 0.0
    for r in df.to_dict("records"):
        a, n1, c, n0 = (float(r[x]) for x in GOP_COT[1:])
        ln.append((math.log((a / n1) / (c / n0)), 1 / (1 / a - 1 / n1 + 1 / c - 1 / n0)))
        tu, mau = tu + a * n0 / (n1 + n0), mau + c * n1 / (n1 + n0)
    mh, sw, bac = math.log(tu / mau), sum(w for _, w in ln), len(ln) - 1
    q = sum(w * (y - mh) ** 2 for y, w in ln)
    c = sw - sum(w * w for _, w in ln) / sw
    tau2 = max(0.0, (q - bac) / c) if bac else 0.0
    ws = [(y, 1 / (1 / w + tau2)) for y, w in ln]
    s = sum(w for _, w in ws)
    tb, se = sum(y * w for y, w in ws) / s, math.sqrt(1 / s)
    return {"rr": math.exp(tb), "ktc": [math.exp(tb - 1.959964 * se), math.exp(tb + 1.959964 * se)],
            "i2": max(0.0, 100 * (q - bac) / q) if q > 0 else 0.0}


def nguyen_nhan_sau_polyphenol(df, he) -> Dict[str, Dict[str, Any]]:
    """Điều kiện đã khai trước: chỉ nhận chênh do phần mềm khi công thức RevMan, chạy trên CÙNG dữ liệu, ra đúng số bài
    (ước lượng và cả hai cận). `i2_gop` không nằm trong danh sách khai trước nên tính là chứng minh sau."""
    tong = gop_revman(df)
    con = {f"rr_{m}": gop_revman(g) for m, g in df.groupby("nhom")}
    ra = {}
    for u in dang_ky()["gop_polyphenol"]["uoc_luong"]:
        ma = u["ma"]
        k = tong if ma in ("rr_gop", "i2_gop") else con.get(ma)
        if k is None:
            continue
        so = {"gia_tri": k["i2"], "ktc": None} if ma == "i2_gop" else {"gia_tri": k["rr"], "ktc": k["ktc"]}
        if not _phan_lech(u, so):
            cac = [so["gia_tri"], *(so["ktc"] or [])]
            ra[ma] = {"ly_do": "RevMan tính Q quanh RR Mantel–Haenszel, bộ máy tính quanh ước lượng nghịch đảo phương "
                               "sai", "phan": ["gia_tri", "ktc"],
                      "bang_chung": "công thức RevMan trên cùng dữ liệu: " + " · ".join(f"{x:.3f}" for x in cac)}
    return ra


DUNG["gop_polyphenol"], CHAY["gop_polyphenol"] = _dung_polyphenol, _chay_polyphenol
CHUNG_MINH["gop_polyphenol"] = nguyen_nhan_sau_polyphenol


# ───────────────────────────── thử nghiệm ngẫu nhiên ─────────────────────────────
PROSPECT_NHANH = {"SOC": 0, "HIV": 1, "HIV-TB": 2}
#: cặp so sánh ⇒ (nhánh can thiệp, nhánh tham chiếu)
PROSPECT_CAP = {"hiv_so_chuan": (1, 0), "hivlao_so_hiv": (2, 1), "hivlao_so_chuan": (2, 0)}
PROSPECT_KET_CUC = {"lao_chua_phat_hien": "secondary_outcome_undiagnsed_tb",
                    "hiv_chua_phat_hien": "secondary_outcome_undiagnosed_hiv", "tu_vong": "secondary_outcome_mortality"}


def _dung_prospect(goc: Path):
    import pandas as pd  # noqa: PLC0415

    g = pd.read_csv(goc / "2021-01-08_prospect.csv")
    nhi = {"yes": 1, "no": 0}
    return pd.DataFrame({
        "nhanh": g["group"].map(PROSPECT_NHANH), "theo_doi_ngay": g["primary_outcome_days_to_tb_initiation"],
        "khoi_tri_lao": g["primary_outcome_tb_treatment_initiation"],
        **{k: g[c].map(nhi) for k, c in PROSPECT_KET_CUC.items()}}).astype("Int64")


def _chay_prospect(df) -> Dict[str, Dict[str, Any]]:
    """Mỗi cặp nhánh: Cox không hiệu chỉnh trên hai nhánh đó và RR thô của từng kết cục nhị phân."""
    import run_stats_analysis as G  # noqa: PLC0415

    ra = {}
    for cap, (can, chuan) in PROSPECT_CAP.items():
        d = df[df["nhanh"].isin([can, chuan])].assign(can_thiep=lambda x, c=can: (x["nhanh"] == c).astype(int))
        k = G.survival_model(d, "theo_doi_ngay", "khoi_tri_lao", "can_thiep", [])
        ra[f"hr_{cap}"] = {"gia_tri": k["crude"]["HR"], "ktc": k["crude"]["CI_95"], "n": k["n"],
                           "bien_co": k["n_events"]}
        for kc in PROSPECT_KET_CUC:
            z = d[[kc, "can_thiep"]].dropna().astype(int)
            r = G.poisson_pr_model(z, kc, "can_thiep", [])["results"][0]
            ra[f"rr_{kc}_{cap}"] = {"gia_tri": r["PR_adj"], "ktc": r["CI_95"], "n": len(z)}
    return ra


def nguyen_nhan_sau_prospect(df, he) -> Dict[str, Dict[str, Any]]:
    """Bài khớp MỘT mô hình Cox cho cả ba nhánh và xử lý trùng thời điểm kiểu Breslow; bộ máy khớp từng cặp nhánh, kiểu
    Efron. Chứng minh: mô hình đó, chạy trên cùng dữ liệu, ra đúng cả chín số HR của Bảng 2. Phát hiện SAU."""
    import numpy as np  # noqa: PLC0415
    from statsmodels.duration.hazard_regression import PHReg  # noqa: PLC0415

    nh = df["nhanh"].to_numpy(int)
    ngay, bc = df["theo_doi_ngay"].to_numpy(float), df["khoi_tri_lao"].to_numpy(int)
    uoc = {u["ma"]: u for u in dang_ky()["rct_prospect"]["uoc_luong"]}
    ra = {}
    for cap, (can, chuan) in PROSPECT_CAP.items():
        khac = ({0, 1, 2} - {can, chuan}).pop()
        X = np.column_stack([(nh == can).astype(float), (nh == khac).astype(float)])
        m = PHReg(ngay, X, status=bc, ties="breslow").fit()
        b, se = float(m.params[0]), float(m.bse[0])
        so = {"gia_tri": math.exp(b), "ktc": [math.exp(b - 1.959964 * se), math.exp(b + 1.959964 * se)]}
        if _phan_lech(uoc[f"hr_{cap}"], so):
            return {}
        cac = " · ".join(f"{x:.3f}" for x in [so["gia_tri"], *so["ktc"]])
        ra[f"hr_{cap}"] = {"ly_do": "bài dùng một mô hình Cox chung ba nhánh, trùng thời điểm kiểu Breslow; bộ máy "
                                    "khớp từng cặp nhánh, kiểu Efron", "phan": ["gia_tri", "ktc"],
                           "bang_chung": f"mô hình chung Breslow trên cùng dữ liệu: {cac}"}
    return ra


DUNG["rct_prospect"], CHAY["rct_prospect"] = _dung_prospect, _chay_prospect
CHUNG_MINH["rct_prospect"] = nguyen_nhan_sau_prospect


ME_SANG_BIEN = {"hon_me": "Cognitive impairment", "tang_huyet_ap": "History of hypertension",
                "dai_thao_duong": "History of diabetes", "toan_kiem": "Acid-base imbalance", "possum": "POSSUM score"}


def _dung_me_sang(goc: Path):
    """Tiền sử hôn mê của bài là cột `Cognitive impairment`: xác định bằng số đếm ở Bảng 2 (13 và 1), không bằng OR."""
    import pandas as pd  # noqa: PLC0415

    g = pd.read_excel(goc / "delirium_data_300.xlsx", sheet_name="all data")
    return pd.DataFrame({"me_sang": g["Delirium"], **{k: g[c] for k, c in ME_SANG_BIEN.items()}}).astype(int)


def _chay_me_sang(df) -> Dict[str, Dict[str, Any]]:
    import phan_tich_thiet_ke_dac_thu as T  # noqa: PLC0415

    k = T.du_bao(df.to_dict("records"), "me_sang", list(ME_SANG_BIEN))
    n = {"n": k["n"], "bien_co": k["n_bien_co"]}
    c = k["c_statistic"]
    ra = {f"or_{h['bien']}": {"gia_tri": h["or"], "ktc": h["ci_95"], **n} for h in k["he_so"][1:]}
    return {**ra, "auc": {"gia_tri": c["auc"], **n}, "ktc_auc": {"gia_tri": c["auc"], "ktc": c["ci_95"], **n}}


def nguyen_nhan_sau_me_sang(df, he) -> Dict[str, Dict[str, Any]]:
    """Tệp công khai có 82 ca mê sảng, bài ghi 81. Chứng minh: bỏ lần lượt từng ca mê sảng rồi chạy CÙNG bộ máy; chỉ
    nhận khi có ca mà bỏ đi thì mọi OR và cận của Bảng 3 đều trùng, và còn đúng 81 ca. Phát hiện SAU khi chạy."""
    d = dang_ky()["du_bao_me_sang"]
    uoc = [u for u in d["uoc_luong"] if u["ma"].startswith("or_")]
    hop, hang = 0, None
    ca = df[df["me_sang"] == 1]
    for _, nhom in ca.groupby(list(df.columns)):
        x = _chay_me_sang(df.drop(index=nhom.index[0]))
        if not any(_phan_lech(u, x[u["ma"]]) for u in uoc):
            hop, hang, ket = hop + 1, len(nhom), x
    if hop != 1 or ket["auc"]["bien_co"] != d["so_dem_bai"]["me_sang"]:
        return {}
    return {u["ma"]: {
        "ly_do": "Bảng 3 của bài khớp trên 299 người (81 ca mê sảng như bài ghi); tệp công khai có 82 ca",
        "phan": ["gia_tri", "ktc"],
        "bang_chung": f"bỏ một ca (duy nhất một kiểu hồ sơ, {hang} người giống hệt) thì cả 15 số trùng; ô này ra "
                      + " · ".join(f"{v:.3f}" for v in [ket[u["ma"]]["gia_tri"], *ket[u["ma"]]["ktc"]])} for u in uoc}


DUNG["du_bao_me_sang"], CHAY["du_bao_me_sang"] = _dung_me_sang, _chay_me_sang
CHUNG_MINH["du_bao_me_sang"] = nguyen_nhan_sau_me_sang


# ───────────────────────────── dòng lệnh ─────────────────────────────
def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Đối chứng công khai theo thiết kế: bộ máy G6 so với số đã công bố")
    ap.add_argument("--bo", action="append", choices=sorted(CHAY), help="chỉ chạy bộ này (lặp được)")
    ap.add_argument("--chi-tiet", action="store_true", help="in từng ước lượng không trùng")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--dan-xuat", metavar="THƯ_MỤC", help="dựng lại CSV từ THƯ_MỤC/<bộ>/<tệp gốc> và so băm")
    ap.add_argument("--ghi", action="store_true", help="kèm --dan-xuat: ghi CSV vào fixture")
    a = ap.parse_args(argv)
    cac_bo = a.bo or list(CHAY)
    try:
        if a.dan_xuat:
            kq = [dan_xuat(b, Path(a.dan_xuat), a.ghi) for b in cac_bo]
            print(json.dumps(kq, ensure_ascii=False, indent=1))
            return 0 if all(k["khop"] for k in kq) else 1
        kq = [chay(b) for b in cac_bo]
    except LoiDuLieu as e:
        print(f"LỖI DỮ LIỆU: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        print(bang_tong_hop(kq))
        for k in kq if a.chi_tiet else []:
            for d in k["dong"]:
                if d["trang_thai"] != "TRUNG":
                    x = d["he"] or {}
                    print(f"- {k['bo']} · {d['ma']} · {d['trang_thai']}: bài {d['gia_tri']} {d['ktc'] or ''}, hệ "
                          f"{x.get('gia_tri')} {x.get('ktc') if d['ktc'] else ''} — {d['nguyen_nhan'] or 'chưa rõ'}")
        print("\nCần bác sĩ kiểm chứng.")
    return 0 if all(k["ket"] == "DAT" for k in kq) else 1


if __name__ == "__main__":
    raise SystemExit(main())
