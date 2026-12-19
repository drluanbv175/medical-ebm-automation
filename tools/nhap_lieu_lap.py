#!/usr/bin/env python3
"""BIỂU MẪU LẶP (repeating instruments) cho hai đường nhập liệu — lõi DÙNG CHUNG (19/12/2026).

VÌ SAO: đề tài BTM có hai form lặp `ket_qua_creat`, `ket_qua_uacr` (mỗi hồ sơ nhiều lần xét nghiệm — QĐ-2 phương án
(a) «ghi MỌI kết quả», CAPA-20261212-01). Trước tệp này, hệ nhập liệu cục bộ (`nhap_lieu_cuc_bo.py`) và đường Excel
(`nhap_lieu_excel.py`) coi mọi trường là MỘT giá trị mỗi bản ghi ⇒ không nhập được nhiều kết quả cho một hồ sơ, và
SOP-TR-01 v1.2 của BTM ghi điều kiện «chưa hỗ trợ biểu mẫu lặp thì chưa trích hồ sơ chính thức».

MỘT NGUỒN ĐỊNH NGHĨA, KHÔNG MÃ CỨNG TÊN TRƯỜNG: nhóm lặp đọc từ `exports/<mã>/_nhom-lap.csv` bằng ĐÚNG bộ đọc của
`bien_phai_sinh.py` (`doc_danh_muc_tu_dien` — cùng luật khai báo: mọi trường của form bắt đầu «<nhóm>_», trường ngày,
trường đếm, trần số ô) rồi đối chiếu với kế hoạch cột của từ điển. Từ điển REDCap không chứa cờ «lặp» (REDCap giữ cờ đó
trong cấu hình dự án), nên tệp khai nhóm lặp của đề tài là nơi duy nhất ghi điều đó.

MỖI LẦN LẶP kiểm như REDCap kiểm một bản ghi: chuẩn hoá ô, khoảng, danh mục, câu bắt buộc, logic nhánh (được tham chiếu
trường gốc — vd `[du_tieu_chuan] = '1' and [so_lan_creat] >= 1`), calc, luật DQ có tham chiếu trường của form lặp — bằng
ĐÚNG `nhap_lieu_excel.kiem_gia_tri` trên hàng «gốc + lần lặp». Thêm luật CẤU TRÚC mà lệnh `xoay` sẽ chặn: lần lặp
thiếu ngày, số lần lặp vượt `so_o`, trường đếm khác số lần lặp (hay không phải số).

NHẬP KÉP: hai lượt nhập độc lập có thể nhập các lần lặp theo thứ tự khác nhau («thứ tự nhập không quan trọng — máy xếp
theo ngày»). Ghép lần lặp hai lượt theo NGÀY (khoá ghép), trong cùng ngày theo các giá trị còn lại; lần lặp không ghép
được (ngày lệch, thiếu một lần) đứng cạnh ô TRỐNG ⇒ mọi ô của nó báo lệch để đối chiếu phiếu gốc. Không bao giờ ghép
đoán theo vị trí.

XUẤT DẠNG DÀI kiểu REDCap: dòng gốc (`redcap_repeat_instrument` trống) + mỗi lần lặp một dòng, `redcap_repeat_instance`
đánh 1…n theo ngày. Tự kiểm bằng chính `bien_phai_sinh.xoay_dai_sang_rong` (0 vi phạm) và so từng ô bảng rộng xoay ra
với bảng rộng dựng độc lập từ dữ liệu ⇒ bản xuất chắc chắn đi được bước `xoay`.

Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import csv
import io
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import bien_phai_sinh as BPS  # noqa: E402 — bộ đọc `_nhom-lap.csv` + lệnh xoay (một nguồn)
import nhap_lieu_excel as NLE  # noqa: E402 — Cot, Bang, PhatHien, kiem_gia_tri (một bộ đánh giá)

TEP_NHOM_LAP = BPS.TEP_NHOM_LAP
COT_INSTRUMENT = "redcap_repeat_instrument"
COT_INSTANCE = "redcap_repeat_instance"
KY_LAP = "#"  # «creat_gt#3» = ô creat_gt của lần lặp 3 (tên trường REDCap không bao giờ chứa «#»)
_THAM_CHIEU_RE = re.compile(r"\[([A-Za-z0-9_]+)(?:\(([A-Za-z0-9_-]+)\))?\]")
_SO_NGUYEN_RE = re.compile(r"\d+(\.0+)?")


@dataclass(frozen=True)
class NhomLapNL:
    """Một form lặp của từ điển: khai ở `_nhom-lap.csv`, cột theo kế hoạch cột của từ điển (checkbox đã tách)."""

    nhom: str
    form: str
    truong_ngay: str
    so_o: int
    truong_dem: str
    cot: tuple  # tuple[NLE.Cot] — thứ tự từ điển

    @property
    def ten_cot(self) -> list[str]:
        return [c.ten for c in self.cot]

    def mac_dinh(self, c) -> str:
        """Ô chưa nhập của một lần lặp ĐANG CÓ: checkbox = «0» (quy ước REDCap), còn lại = trống."""
        return "0" if c.kieu == "hop" else ""


def o_lap(ten: str, k: int) -> str:
    return f"{ten}{KY_LAP}{int(k)}"


def tach_o_lap(s: str) -> tuple[str, int] | None:
    ten, co, k = (s or "").partition(KY_LAP)
    return (ten, int(k)) if co and k.isdigit() and int(k) >= 1 else None


# ───────────────────────────── đọc khai báo ─────────────────────────────


def tim_tep_nhom_lap(study: str, nhom_lap: str | Path | None = None) -> Path | None:
    """`--nhom-lap` nếu có, không thì `exports/<mã>/_nhom-lap.csv`; không có tệp ⇒ None (đề tài không có form lặp)."""
    if nhom_lap:
        p = Path(nhom_lap).expanduser()
        if not p.is_file():
            raise NLE.TuChoi(f"không thấy tệp khai nhóm lặp: {p}")
        return p
    import cau_noi_spss as SP  # noqa: PLC0415

    p = SP.thu_muc_de_tai(study) / TEP_NHOM_LAP
    return p if p.is_file() else None


def danh_muc_xoay(study: str, td_p: Path, nl_p: Path):
    """`BPS.DanhMuc` mà lệnh `xoay` sẽ dùng cho ĐÚNG từ điển + khai nhóm lặp này (thư mục tạm ngoài repo, chỉ chứa
    đặc tả — không dữ liệu). Khai sai theo luật của bien_phai_sinh ⇒ TỪ CHỐI ngay lúc dựng kế hoạch nhập."""
    with tempfile.TemporaryDirectory(prefix="nhap-lieu-lap-") as t:
        d = Path(t)
        shutil.copyfile(td_p, d / f"G5_REDCap_dictionary_{study}.csv")
        shutil.copyfile(nl_p, d / TEP_NHOM_LAP)
        try:
            return BPS.doc_danh_muc_tu_dien(d, study)
        except BPS.LoiCongThuc as e:
            raise NLE.TuChoi(f"khai nhóm lặp ({nl_p.name}) không hợp lệ theo bien_phai_sinh: {e}") from e
        except BPS.KhongDoDuoc as e:
            raise NLE.KhongDoDuoc(f"không dựng được danh mục xoay: {e}") from e


def doc_nhom_lap(study: str, td_p: Path, cot_tat_ca: list, nl_p: Path | None) -> tuple[dict[str, NhomLapNL], object]:
    """⇒ ({form: NhomLapNL}, DanhMuc của xoay | None). Đối chiếu khai báo với kế hoạch cột của từ điển."""
    if nl_p is None:
        return {}, None
    dm = danh_muc_xoay(study, td_p, nl_p)
    cid = cot_tat_ca[0]
    theo_ten = {c.ten: c for c in cot_tat_ca}
    ra: dict[str, NhomLapNL] = {}
    for nhom, x in dm.nhom_lap.items():
        if x.form == cid.form:
            raise NLE.TuChoi(f"form lặp «{x.form}» chứa trường mã bản ghi «{cid.ten}» — mã bản ghi phải ở form gốc")
        cot = tuple(c for c in cot_tat_ca[1:] if c.form == x.form)
        if not cot:
            raise NLE.TuChoi(f"form lặp «{x.form}» không có cột nhập tay nào trong từ điển")
        ngay = theo_ten.get(x.truong_ngay)
        if ngay is None or ngay.kieu != "ngay":
            raise NLE.TuChoi(f"trường ngày «{x.truong_ngay}» của nhóm «{nhom}» phải kiểu NGÀY (date_ymd/date_dmy) — "
                             "lệnh xoay xếp và đọc ngày dạng năm-tháng-ngày")  # fmt: skip
        if x.truong_dem:
            dem = theo_ten.get(x.truong_dem)
            if dem is None or dem.form in {y.form for y in dm.nhom_lap.values()} or dem.kieu != "so_nguyen":
                raise NLE.TuChoi(f"trường đếm «{x.truong_dem}» của nhóm «{nhom}» phải là số nguyên ở form GỐC")
        ra[x.form] = NhomLapNL(nhom=nhom, form=x.form, truong_ngay=x.truong_ngay, so_o=x.so_o,
                               truong_dem=x.truong_dem, cot=cot)  # fmt: skip
    return ra, dm


def dac_ta_nhom_lap(nhom: dict[str, NhomLapNL]) -> list[dict]:
    """Phần khai nhóm lặp QUYẾT ĐỊNH việc kiểm/ghép/xuất — đi vào dấu vân tay kho/mẫu."""
    return [{"nhom": x.nhom, "form": f, "truong_ngay": x.truong_ngay, "so_o": x.so_o, "truong_dem": x.truong_dem,
             "cot": x.ten_cot} for f, x in sorted(nhom.items())]  # fmt: skip


def chia_luat(luat_dq: list[dict], nhom: dict[str, NhomLapNL]) -> tuple[list[dict], dict[str, list[dict]]]:
    """Luật DQ ⇒ (luật của hàng GỐC, {form lặp: luật đánh giá trên TỪNG lần lặp}). Luật tham chiếu trường của HAI form
    lặp trở lên ⇒ giữ ở hàng gốc với cờ «khong_ho» (máy không đánh giá được — CHUA_DU, không bao giờ coi là đạt)."""
    cua_form = {c.truong: f for f, x in nhom.items() for c in x.cot}
    goc: list[dict] = []
    lap: dict[str, list[dict]] = {f: [] for f in nhom}
    for luat in luat_dq:
        forms = {cua_form[m.group(1)] for m in _THAM_CHIEU_RE.finditer(luat.get("bieu_thuc_redcap", ""))
                 if m.group(1) in cua_form}  # fmt: skip
        if not forms:
            goc.append(luat)
        elif len(forms) == 1:
            lap[forms.pop()].append(luat)
        else:
            goc.append({**luat, "khong_ho": luat.get("khong_ho") or "luật tham chiếu trường của nhiều form lặp"})
    return goc, lap


# ───────────────────────────── kiểm từng lần lặp ─────────────────────────────


def dong_lan_lap(nl: NhomLapNL, dong_goc: dict[str, str], gia_tri: dict[str, str]) -> dict[str, str]:
    """Hàng «gốc + lần lặp» để đánh giá logic nhánh/calc/luật như REDCap đánh giá một lần lặp."""
    return {**dong_goc, **{c.ten: gia_tri.get(c.ten, nl.mac_dinh(c)) for c in nl.cot}}


def kiem_mot_lan(nl: NhomLapNL, cid, rid: str, dong_goc: dict[str, str], k: int, gt: dict[str, str],
                 vt: dict[str, str] | None, luat: list[dict], ds_calc: list[tuple[str, str]] | None) -> list:
    """Kiểm MỘT lần lặp (ĐÚNG `NLE.kiem_gia_tri` trên hàng «gốc + lần lặp») + luật thiếu ngày. Phát hiện ở trường
    của form lặp mang cột «<trường>#k»; phát hiện ở trường gốc (luật tham chiếu cả hai) giữ tên trường gốc."""
    ra: list = []
    ten = set(nl.ten_cot)
    b = NLE.Bang([cid, *nl.cot], {rid: dong_lan_lap(nl, dong_goc, gt)}, {rid: dict(vt or {})}, {}, [], {}, {},
                 [cid.ten, *nl.ten_cot])  # fmt: skip
    NLE.kiem_gia_tri(b, luat, ds_calc)
    for p in b.phat_hien:
        if p.cot in ten:
            p.cot = o_lap(p.cot, k)
        p.ma_nc = p.ma_nc or rid
        ra.append(p)
    if (gt.get(nl.truong_ngay) or "") == "":
        trang, _, o = (vt or {}).get(nl.truong_ngay, "").partition("!")
        ra.append(NLE.PhatHien(NLE.LOI, "lan_lap_thieu_ngay", trang, o, o_lap(nl.truong_ngay, k), rid,
                               f"lần lặp {k} của «{nl.form}» thiếu ngày — ngày là khoá ghép nhập kép và khoá xếp "
                               "thứ tự của lệnh xoay"))  # fmt: skip
    return ra


def kiem_lan_lap(nl: NhomLapNL, cid, rid: str, dong_goc: dict[str, str], ds: list[tuple[int, dict, dict]],
                 luat: list[dict], ds_calc: list[tuple[str, str]] | None) -> list:
    """Kiểm MỌI lần lặp của MỘT bản ghi ở MỘT form lặp. `ds` = [(k, giá trị theo tên cột, vị trí ô {cột: "Trang!B5"})].
    Phát hiện mang cột «<trường>#k». Cấu trúc (thiếu ngày, vượt so_o, trường đếm) là mức LOI — `xoay` sẽ chặn."""
    ra: list = []
    for k, gt, vt in ds:
        ra += kiem_mot_lan(nl, cid, rid, dong_goc, k, gt, vt, luat, ds_calc)
    ra += kiem_cau_truc(nl, rid, dong_goc, len(ds))
    return ra


def kiem_cau_truc(nl: NhomLapNL, rid: str, dong_goc: dict[str, str], n: int) -> list:
    """Số lần lặp so với trần `so_o` và với trường đếm — đúng các luật mà `BPS.xoay_dai_sang_rong` chặn."""
    ra: list = []
    if n > nl.so_o:
        ra.append(NLE.PhatHien(NLE.LOI, "lan_lap_vuot_so_o", "", "", nl.form, rid,
                               f"{n} lần lặp «{nl.form}» vượt {nl.so_o} ô khai ở {TEP_NHOM_LAP} — xoay sẽ chặn "
                               "(máy không cắt bớt)"))  # fmt: skip
    if nl.truong_dem:
        v = (dong_goc.get(nl.truong_dem) or "").strip()
        if v == "":
            if n:
                ra.append(NLE.PhatHien(NLE.LOI, "dem_lap_trong", "", "", nl.truong_dem, rid,
                                       f"{nl.truong_dem} trống nhưng có {n} lần lặp «{nl.form}»"))  # fmt: skip
        elif not _SO_NGUYEN_RE.fullmatch(v):
            ra.append(NLE.PhatHien(NLE.LOI, "dem_lap_khong_phai_so", "", "", nl.truong_dem, rid,
                                   f"{nl.truong_dem} không phải số nguyên (mã thiếu?) — xoay không đối chiếu được số "
                                   f"lần lặp «{nl.form}»"))  # fmt: skip
        elif int(float(v)) != n:
            ra.append(NLE.PhatHien(NLE.LOI, "dem_lap_khac_so_lan", "", "", nl.truong_dem, rid,
                                   f"{nl.truong_dem} = {int(float(v))} nhưng có {n} lần lặp «{nl.form}» — đối chiếu "
                                   "hồ sơ gốc"))  # fmt: skip
    return ra


# ───────────────────────────── nhập kép: ghép lần lặp theo ngày ─────────────────────────────


def _khoa_phu(nl: NhomLapNL, gt: dict[str, str]) -> tuple:
    return tuple(gt.get(c.ten, nl.mac_dinh(c)) for c in nl.cot if c.ten != nl.truong_ngay)


def xep_lan_lap(nl: NhomLapNL, ds: list[dict]) -> list[int]:
    """Chỉ số các lần lặp theo thứ tự CHUẨN: ngày tăng dần, cùng ngày theo các giá trị còn lại."""
    return sorted(range(len(ds)), key=lambda i: (ds[i].get(nl.truong_ngay, ""), _khoa_phu(nl, ds[i])))


def ghep_hai_luot(nl: NhomLapNL, ds1: list[dict], ds2: list[dict]) -> list[tuple[int | None, int | None]]:
    """Ghép lần lặp lượt 1 ↔ lượt 2 theo NGÀY; cùng ngày ghép lần thứ i với lần thứ i (đã xếp theo giá trị). Lần lặp
    không có bạn ghép đứng cạnh None. Thứ tự trả về là thứ tự chuẩn của bản chốt (ngày tăng dần)."""

    def theo_ngay(ds: list[dict]) -> dict[str, list[int]]:
        g: dict[str, list[int]] = {}
        for i in xep_lan_lap(nl, ds):
            g.setdefault(ds[i].get(nl.truong_ngay, ""), []).append(i)
        return g

    g1, g2 = theo_ngay(ds1), theo_ngay(ds2)
    ra: list[tuple[int | None, int | None]] = []
    for d in sorted(set(g1) | set(g2)):
        a, b = g1.get(d, []), g2.get(d, [])
        for i in range(max(len(a), len(b))):
            ra.append((a[i] if i < len(a) else None, b[i] if i < len(b) else None))
    return ra


def so_sanh_lap(nl: NhomLapNL, ds1: list[dict], ds2: list[dict]):
    """⇒ (số ô so, [(j, cột, giá trị lượt 1, giá trị lượt 2, chỉ số lượt 1, chỉ số lượt 2)], [ô khớp của lần chốt j],
    cặp ghép). j = vị trí lần lặp trong bản chốt (1…). Lần lặp vắng ở một lượt ⇒ mọi ô của lượt đó là «» (khác cả «0»
    của checkbox) ⇒ báo lệch."""
    ghep = ghep_hai_luot(nl, ds1, ds2)
    so_o = 0
    lech: list[tuple] = []
    chot: list[dict[str, str]] = []
    for j, (i1, i2) in enumerate(ghep, start=1):
        inst: dict[str, str] = {}
        for c in nl.cot:
            v1 = ds1[i1].get(c.ten, nl.mac_dinh(c)) if i1 is not None else ""
            v2 = ds2[i2].get(c.ten, nl.mac_dinh(c)) if i2 is not None else ""
            so_o += 1
            if v1 != v2:
                lech.append((j, c.ten, v1, v2, i1, i2))
            elif v1 != "":
                inst[c.ten] = v1
        chot.append(inst)
    return so_o, lech, chot, ghep


# ───────────────────────────── xuất dạng dài + tự kiểm bằng xoay ─────────────────────────────


def bang_dai(cid: str, cot_thu_tu: list[str], nhom: dict[str, NhomLapNL], hang: dict[str, dict[str, str]],
             lap: dict[str, dict[str, list[dict]]]) -> tuple[list[str], list[list[str]]]:
    """Bảng xuất REDCap DẠNG DÀI: dòng gốc + mỗi lần lặp một dòng; `redcap_repeat_instance` 1…n theo thứ tự chuẩn
    (ngày). `cot_thu_tu` = mọi cột (trừ mã bản ghi) theo thứ tự từ điển. Dòng gốc để TRỐNG mọi trường lặp (kể cả
    checkbox) và dòng lặp để trống mọi trường gốc — đúng hợp đồng xoay."""
    tieu_de = [cid, COT_INSTRUMENT, COT_INSTANCE, *cot_thu_tu]
    cua_lap = {c.ten for x in nhom.values() for c in x.cot}
    hang_ra: list[list[str]] = []
    for rid, dong in hang.items():
        hang_ra.append([rid, "", "", *["" if t in cua_lap else dong.get(t, "") for t in cot_thu_tu]])
        for form, x in nhom.items():
            ds = lap.get(form, {}).get(rid, [])
            cot_x = {c.ten: c for c in x.cot}
            for k, i in enumerate(xep_lan_lap(x, ds), start=1):
                hang_ra.append([rid, form, str(k), *[ds[i].get(t, x.mac_dinh(cot_x[t])) if t in cot_x else ""
                                                     for t in cot_thu_tu]])  # fmt: skip
    return tieu_de, hang_ra


def rong_mong(cid: str, cot_goc: list[str], nhom: dict[str, NhomLapNL], hang: dict[str, dict[str, str]],
              lap: dict[str, dict[str, list[dict]]]) -> dict[str, dict[str, str]]:
    """Bảng RỘNG dựng ĐỘC LẬP với xoay (cột ảo «<nhóm>_<k>_<phần còn lại>», k = 1…so_o) — để so từng ô với xoay."""
    ra: dict[str, dict[str, str]] = {}
    for rid, dong in hang.items():
        r = {cid: rid, **{c: dong.get(c, "") for c in cot_goc}}
        for form, x in nhom.items():
            ds = lap.get(form, {}).get(rid, [])
            thu_tu = xep_lan_lap(x, ds)
            for k in range(1, x.so_o + 1):
                for c in x.cot:
                    r[BPS.ten_rong(x.nhom, k, c.ten)] = (ds[thu_tu[k - 1]].get(c.ten, x.mac_dinh(c))
                                                       if k <= len(thu_tu) else "")  # fmt: skip
        ra[rid] = r
    return ra


def ghi_csv_dai(p: Path, tieu_de: list[str], hang: list[list[str]]) -> None:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(tieu_de)
    w.writerows(hang)
    tam = p.with_name(p.name + ".tmp")
    tam.write_text(buf.getvalue(), encoding="utf-8", newline="")
    tam.replace(p)


def tu_kiem_dai(p: Path, tieu_de: list[str], hang: list[list[str]], dm, mong: dict[str, dict[str, str]]):
    """Đọc lại CSV dạng dài bằng csv + pandas, rồi CHẠY `bien_phai_sinh.xoay_dai_sang_rong` (0 vi phạm) và so từng ô
    bảng rộng xoay ra với bảng rộng dựng độc lập. ⇒ (lỗi, đường đã kiểm, bảng rộng | None). Không kiểm được ≠ đạt."""
    loi: list[str] = []
    da_kiem = ["csv"]
    mong_csv = [list(tieu_de)] + [list(r) for r in hang]
    with open(p, encoding="utf-8", newline="") as f:
        if list(csv.reader(f)) != mong_csv:
            loi.append("đọc lại CSV dạng dài bằng csv của Python không trùng từng ô")
    try:
        import pandas as pd  # noqa: PLC0415
    except ImportError:
        loi.append("máy không có pandas — không tự kiểm được bước xoay; KHÔNG coi là đạt")
        return loi, da_kiem, None
    try:
        import clean_research_dataset as CRD  # noqa: PLC0415

        cot_crd, hang_crd, _ = CRD._read_csv(p)
        da_kiem.append("bộ làm sạch")
        if [list(cot_crd)] + [[r.get(c, "") for c in cot_crd] for r in hang_crd] != mong_csv:
            loi.append("bộ làm sạch (clean_research_dataset) đọc CSV dạng dài KHÁC dữ liệu xuất")
    except ImportError as e:
        loi.append(f"không tự kiểm được đường đọc của bộ làm sạch ({e}) — KHÔNG coi là đạt")
    df = pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    da_kiem.append("pandas")
    if list(df.columns) != mong_csv[0] or df.values.tolist() != mong_csv[1:]:
        loi.append("pandas đọc CSV dạng dài (dtype=str) không trùng từng ô")
    rong, vp, _ = BPS.xoay_dai_sang_rong(BPS._doc_csv_chu(p), dm)
    if vp:
        loi.append(f"bien_phai_sinh xoay báo {len(vp)} vi phạm: " + "; ".join(vp[:5]))
        return loi, da_kiem, None
    da_kiem.append("bien_phai_sinh xoay")
    thuc = {str(r[dm.khoa]): {c: str(v) for c, v in r.items()} for r in rong.fillna("").to_dict("records")}
    if set(thuc) != set(mong):
        loi.append("xoay ra tập bản ghi khác dữ liệu xuất")
    else:
        for rid, r in mong.items():
            khac = sorted(c for c in set(r) | set(thuc[rid]) if r.get(c, "") != thuc[rid].get(c, ""))
            if khac:
                loi.append(f"{rid}: bảng rộng của xoay khác dữ liệu ở cột {', '.join(khac[:5])}")
                break
    return loi, da_kiem, rong


def tiep_nhan_rong(study: str, rong_p: Path, td_p: Path, dm, *, exports_root: Path | None = None) -> dict:
    """Cổng tiếp nhận chuẩn cho bảng RỘNG sau xoay: miễn mẫu «date» cho cột khai kiểu ngày của từ điển VÀ cột ngày ảo
    của nhóm lặp (`dm.ngay` — cùng danh mục xoay dùng); mọi mẫu định danh khác vẫn quét đủ."""
    import cau_noi_spss as SP  # noqa: PLC0415
    import import_real_dataset as RDI  # noqa: PLC0415

    ngay = frozenset(RDI.cot_ngay_tu_dien(td_p)) | frozenset(RDI._normalize_header(c) for c in dm.ngay)
    return RDI.import_dataset(study, rong_p, exports_root=exports_root if exports_root is not None else SP.EXPORTS,
                              exempt_date_columns=ngay, exempt_header_columns=RDI.cot_phan_loai_tu_dien(td_p))
