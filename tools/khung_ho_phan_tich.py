#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Khung biểu bảng dự kiến theo HỌ PHÂN TÍCH của kế hoạch phân tích — phần mở rộng của `khung_bieu_bang`.

VÌ SAO (27/12/2026, rà trước khi khoá hệ thống): chương «Dự kiến kết quả» chỉ có hai khuôn cho mọi phân tích so sánh,
là bảng đơn biến/đa biến của nghiên cứu quan sát và bảng «n/N (%)» theo nhóm phân bổ của thử nghiệm. Đề tài dùng họ
phân tích khác nhận khung sai: nguy cơ cạnh tranh ghi OR thay SHR, kết cục đếm ghi «n/N (%)», đo lặp không có cột thời
điểm, giai thừa 2 × 2 trình bày yếu tố B bằng cột của yếu tố A, ngẫu nhiên Mendel in tuổi và giới của người tham gia
không có thật, Delphi in khoảng tin cậy. Khâu phân tích (G6) và bản thảo (G7) vẫn in đúng ⇒ đề cương hứa một loại bảng
còn bài báo trình bày loại khác.

NGUYÊN TẮC: mỗi khung ở đây có đúng các hàng, các cột mà G6 in cho họ phân tích đó. Tham số đọc từ đặc tả phân tích
`G6_DAC_TA_SAP.json`; đề cương dựng trước khi có đặc tả thì suy từ biến thể thiết kế và vai trò biến của ma trận mục
tiêu – biến. Ngưỡng, mốc, cửa sổ chỉ in khi đã khai; không đoán số. Các ô số liệu luôn trống.

Không có lệnh riêng: `khung_bieu_bang.dung_khung` gọi các hàm ở đây.
"""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import khung_bieu_bang as KB

X = KB.X
UOC = f"{X} ({X} – {X})"  # ước lượng kèm khoảng tin cậy
N_PT = f"{X} ({X})"  # n (%)
TB = f"{X} ± {X}"

#: biến thể thiết kế ⇒ họ phân tích chính — dùng khi đề cương dựng trước lúc có đặc tả phân tích
HO_CUA_BIEN_THE = {
    "interrupted_time_series": "chuoi_thoi_gian", "repeated_measures": "do_lap", "competing_risks": "canh_tranh",
    "propensity_weighting": "diem_xu_huong", "count_outcome": "nhi_thuc_am", "mendelian_randomization": "mr",
    "self_controlled_case_series": "sccs", "ecological": "sinh_thai", "genetic_association": "di_truyen",
    "factorial_rct": "giai_thua", "case_cohort": "ca_thuan_tap", "consensus_delphi": "delphi",
    "case_report": "mo_ta_ca",
}
#: họ ⇒ (tên thước đo, viết tắt, giá trị không hiệu ứng) của ước lượng chính
THUOC_DO_HO = {
    "cox": ("tỷ số nguy cơ tức thời", "HR", 1.0), "ca_thuan_tap": ("tỷ số nguy cơ tức thời", "HR", 1.0),
    "canh_tranh": ("tỷ số nguy cơ tức thời dưới phân phối", "SHR", 1.0),
    "sccs": ("tỷ số tỷ suất", "IRR", 1.0), "nhi_thuc_am": ("tỷ số tỷ suất", "IRR", 1.0),
    "sinh_thai": ("tỷ số tỷ suất", "IRR", 1.0), "di_truyen": ("tỷ số chênh", "OR", 1.0),
    "giai_thua": ("hiệu số trung bình", "MD", 0.0), "do_lap": ("khác biệt độ dốc", "khác biệt độ dốc", 0.0),
    "chuoi_thoi_gian": ("thay đổi mức", "thay đổi mức", 0.0), "mr": ("hiệu ứng nhân quả", "β", 0.0),
}
#: họ ⇒ tên đơn vị phân tích ở cột đếm của bảng độ nhạy (vắng ⇒ «n»)
DON_VI_DEM = {"chuoi_thoi_gian": "Số điểm thời gian", "mr": "Số biến thể", "sinh_thai": "Số khu vực",
              "sccs": "Số ca", "delphi": "Số thành viên", "mo_ta_ca": "Số mốc theo dõi"}
_TEN_THOI_DIEM = {"thang": "Tháng", "tuan": "Tuần", "ngay": "Ngày", "nam": "Năm", "gio": "Giờ", "phut": "Phút",
                  "lan": "Lần", "quy": "Quý", "dot": "Đợt", "lan_kham": "Lần khám"}


# ─────────────────────────────── nhận họ và tham số ───────────────────────────────
def ho(p: Mapping[str, Any]) -> str:
    """Họ phân tích của một mục đặc tả: `loai_dac_thu`; «cox» khi có cặp thời gian – biến cố; rỗng khi là mô hình
    thường."""
    ts = p.get("tham_so") or {}
    if ts.get("loai_dac_thu"):
        return str(ts["loai_dac_thu"])
    return "cox" if ts.get("time") and ts.get("event") else ""


def _vai(nc: KB.NguCanh, *vai: str) -> List[str]:
    return [(r.get("bien") or "").strip() for r in KB._dong_ma_tran(nc, vai=vai)]


def _tham_so_theo_vai(nc: KB.NguCanh, loai: str) -> Dict[str, Any]:
    """Tham số của họ phân tích suy từ VAI TRÒ biến ở ma trận (chưa có đặc tả) — chỉ tên cột, không số."""
    def dau(*vai: str) -> str:
        return next(iter(_vai(nc, *vai)), "")

    if loai == "mo_ta_ca":  # các lần đo sớm hơn mang vai «lan_do» và cùng khái niệm với mốc cuối của chỉ số
        def cot(r: Mapping[str, Any]) -> List[str]:
            cung = [x for x in KB._dong_ma_tran(nc, vai=("lan_do",)) if x.get("khai_niem") == r.get("khai_niem")]
            return [(x.get("bien") or "").strip() for x in [*cung, r]]

        phu = [c for r in KB._dong_ma_tran(nc, vai=("ket_cuc_phu",)) for c in cot(r)]
        return {"cot_moc": [c for r in KB._dong_ma_tran(nc, vai=("ket_cuc_chinh",))[:1] for c in cot(r)],
                "ngay_moc": nc.moc_ca, "cot_phu": phu}
    kc, pn, sk, tg = dau("ket_cuc_chinh"), dau("phoi_nhiem"), dau("su_kien"), dau("thoi_gian")
    hb, hai_pn = _vai(nc, "hiep_bien"), _vai(nc, "phoi_nhiem")
    kieu = nc.bien[kc].kieu if kc in nc.bien else ""
    ts: Dict[str, Any] = {
        "cox": {"time": kc, "event": sk, "group": pn, "covariates": hb},
        "canh_tranh": {"thoi_gian": kc, "su_kien": sk, "nhom": pn, "covariates": hb},
        "ca_thuan_tap": {"thoi_gian": kc, "bien_co": sk, "nhom": pn, "covariates": hb},
        "sccs": {"quan_sat": tg, "bien_co": kc, "phoi_nhiem": pn},
        "chuoi_thoi_gian": {"outcome": kc, "thoi_diem": tg, "sau_can_thiep": pn},
        "diem_xu_huong": {"outcome": kc, "nhom": pn, "covariates": hb,
                          "kieu_ket_cuc": "nhi_phan" if kieu == "nhi_phan" else "lien_tuc"},
        "nhi_thuc_am": {"outcome": kc, "nhom": pn, "covariates": hb, "thoi_gian_phoi_nhiem": tg},
        "do_lap": {"outcome": kc, "nhom": pn, "cot_lan_do": _vai(nc, "lan_do") + ([kc] if kc else []),
                   "kieu_ket_cuc": "nhi_phan" if kieu == "nhi_phan" else "lien_tuc"},
        "giai_thua": {"outcome": kc, "yeu_to_a": pn, "yeu_to_b": (hai_pn + [""])[1] if len(hai_pn) > 1 else "",
                      "covariates": hb},
        "di_truyen": {"nhom": kc, "kieu_gen": pn, "covariates": hb},
        "sinh_thai": {"outcome": kc, "ky_vong": dau("ky_vong"), "phoi_nhiem": pn, "covariates": hb},
        "mr": {}, "delphi": {},
    }.get(loai, {})
    return {k: v for k, v in ts.items() if v}


def _bien_cua(p: Mapping[str, Any]) -> set:
    ra: set = set()
    for v in (p.get("tham_so") or {}).values():
        ra |= {v} if isinstance(v, str) else {x for x in v if isinstance(x, str)} if isinstance(v, list) else set()
    return ra


def _suy_tu_thiet_ke(nc: KB.NguCanh) -> Optional[Dict[str, Any]]:
    """Phân tích chính suy từ biến thể thiết kế khi CHƯA có đặc tả (đề cương trình Hội đồng Đạo đức trước khi khoá kế
    hoạch phân tích); đã có đặc tả thì đặc tả là nguồn duy nhất ⇒ None."""
    if nc.phan_tich:
        return None
    loai = HO_CUA_BIEN_THE.get(nc.bien_the, "")
    if not loai and _vai(nc, "su_kien") and any(
            nc.bien[b].kieu == "thoi_gian_den_su_kien" for b in _vai(nc, "ket_cuc_chinh") if b in nc.bien):
        loai = "cox"
    if not loai:
        return None
    ts = _tham_so_theo_vai(nc, loai)
    return {"id": "MT1_chinh", "vai": "chinh", "tham_so": ts if loai == "cox" else {"loai_dac_thu": loai, **ts}}


def phan_tich_chinh(nc: KB.NguCanh) -> Dict[str, Any]:
    """Phân tích chính của đặc tả, hoặc suy từ thiết kế khi chưa có đặc tả."""
    return KB._phan_tich_chinh(nc) or _suy_tu_thiet_ke(nc) or {}


def cua_muc_tieu(nc: KB.NguCanh, k: int) -> Tuple[List[Dict[str, Any]], bool]:
    """(các phân tích thuộc họ có khung riêng trả lời mục tiêu k, mục tiêu có còn phân tích thường không). Nhận theo mã
    «MT<k>_…»; mục tiêu không có mã nào thì nhận phân tích chứa đủ phơi nhiễm và kết cục của mục tiêu (mục tiêu kinh tế
    y tế, yếu tố thứ hai của giai thừa)."""
    ds = [p for p in nc.phan_tich if p.get("vai") in ("chinh", "phu") and not p.get("chua_tu_dong")]
    dung = [p for p in ds if re.match(rf"^MT{k}(?:_|$)", str(p.get("id") or ""))]
    bien_mt = {(r.get("bien") or "").strip()
               for r in KB._dong_ma_tran(nc, k, ("phoi_nhiem", "ket_cuc_chinh", "ket_cuc_phu"))}
    if not dung and bien_mt:
        dung = [p for p in ds if ho(p) in KHUNG and bien_mt <= _bien_cua(p)]
    suy = _suy_tu_thiet_ke(nc)
    if suy and bien_mt and ho(suy) in KHUNG:
        dung = [suy]
    rieng, da = [], set()
    for p in dung:
        if ho(p) in KHUNG and ho(p) not in da:
            da.add(ho(p))
            rieng.append(p)
    return rieng, bool(dung) and ho(dung[0]) not in KHUNG


# ─────────────────────────────── tiện ích chữ ───────────────────────────────
def _bo_ngoac(s: str) -> str:
    """Bỏ phần giải thích trong ngoặc của nhãn mức («Kiểm duyệt (hết 36 tháng hoặc mất dấu)» ⇒ «Kiểm duyệt»)."""
    return re.sub(r"\s+", " ", re.sub(r"\s*\([^()]*\)", "", str(s or ""))).strip()


def _khai_niem(nc: KB.NguCanh, ten: str) -> str:
    """Khái niệm của ma trận; rỗng với định nghĩa thay thế: hàng đó mang khái niệm của biến chính nên hai biến khác
    nhau từng in cùng một tên."""
    vai = next((r.get("vai_tro") for r in nc.ma_tran if (r.get("bien") or "").strip() == ten), "")
    return "" if vai == "dinh_nghia_thay_the" and ten in nc.bien else KB._khai_niem(nc, ten)


def nhan(nc: KB.NguCanh, ten: str) -> str:
    """Nhãn biến không đơn vị, theo khái niệm của ma trận."""
    return KB._nhan_bien(nc, ten, _khai_niem(nc, ten), don_vi=False) if ten else ""


def _don_vi(nc: KB.NguCanh, ten: str) -> str:
    return KB._don_vi_bien(nc.bien.get(ten))[0] if ten else ""


def ten_bien_co(nc: KB.NguCanh, ten: str) -> str:
    """Tên biến cố của cột chỉ báo: bỏ ngoặc tả mã («(chỉ báo biến cố: 1 = gãy, 0 = kiểm duyệt)»)."""
    s = re.sub(r"\s*\([^()]*(?:\d\s*=|chỉ báo|biến cố)[^()]*\)", "", nhan(nc, ten), flags=re.I).strip()
    return KB._thuong_dau(s) if s else "biến cố"


def ten_nhom(nc: KB.NguCanh, ten: str) -> List[str]:
    """Tên các nhóm của biến nhóm, nhóm tham chiếu (mã 0) trước — cùng thứ tự G6 in. Mức «Có/Không» đứng một mình không
    nói lên điều gì ⇒ kèm tên phơi nhiễm."""
    b = nc.bien.get(ten)
    if not b or len(b.muc) < 2:
        return ["Nhóm tham chiếu", "Nhóm so sánh"]
    ra = []
    for _ma, m in KB._muc_theo_tham_chieu(b):
        t = _bo_ngoac(m)
        if t.lower() in ("có", "không"):
            t = f"Nhóm {t.lower()} {KB._thuong_dau(_bo_ngoac(nhan(nc, ten)))}"
        elif not t.lower().startswith("nhóm"):
            t = f"Nhóm {KB._thuong_dau(t)}"
        ra.append(t)
    return ra


def _so_sanh(nc: KB.NguCanh, ten: str, ts: Mapping[str, Any]) -> str:
    """Ô «So sánh / đơn vị»: biến hai mức «có so với không»; biến số «mỗi … tăng thêm»."""
    b = nc.bien.get(ten)
    if b and len(b.muc) == 2:
        tc, kia = KB._muc_theo_tham_chieu(b)
        return f"{KB._thuong_dau(_bo_ngoac(kia[1]))} so với {KB._thuong_dau(_bo_ngoac(tc[1]))}"
    return KB._buoc_tang(b, {"group": ts.get("nhom"), **ts}, ten)


def _hang_mo_hinh(nc: KB.NguCanh, ts: Mapping[str, Any], nhom: str, so_o: Sequence[str]) -> List[List[str]]:
    """Hàng của bảng mô hình: biến nhóm rồi từng hiệp biến; `so_o` là các ô số sau hai cột đầu. Ô của hiệp biến giữ
    nguyên mẫu."""
    hang = []
    for i, ten in enumerate([nhom, *(ts.get("covariates") or [])]):
        if ten:
            hang.append([nhan(nc, ten) + ("" if i == 0 else " (hiệp biến)"), _so_sanh(nc, ten, ts), *so_o])
    return hang or [["Biến nhóm", "nhóm so sánh so với nhóm tham chiếu", *so_o]]


def _bang(ten: str, k: int, cot: List[str], dong: List[List[str]], ghi: Sequence[str] = ()) -> KB.Khung:
    return KB.Khung("bang", f"{ten} (Mục tiêu {k})" if k else ten, cot, dong, KB._ghi_chu(cot, dong, ghi))


def _truc(ten: str, k: int, ghi: Sequence[str], mo_ta: str, **dac_ta: Any) -> KB.Khung:
    """Biểu đồ mà khung chỉ có trục, chú giải và đường tham chiếu đã biết trước (chưa có số liệu)."""
    return KB.Khung("bieu_do", f"{ten} (Mục tiêu {k})" if k else ten,
                    dac_ta={"kieu": "khung_truc", "mo_ta": mo_ta, **dac_ta}, ghi_chu=list(ghi))


def _rung(ten: str, k: int, nhan_hang: Sequence[str], vt: str, ref: float, ghi: Sequence[str] = ()) -> KB.Khung:
    """Biểu đồ rừng (forest plot) của các ước lượng cùng thước đo."""
    ten_td = KB.CHU_VIET_TAT.get(vt)
    return KB.Khung("bieu_do", f"{ten} (Mục tiêu {k})" if k else ten,
                    dac_ta={"kieu": "forest", "nhan": list(nhan_hang), "ref": ref, "truc_x": f"{vt} (KTC 95%)",
                            "log": ref == 1.0},
                    ghi_chu=[f"Điểm là ước lượng, đoạn ngang là KTC 95%; đường dọc tại {KB._so_gon(ref)} là không có "
                             "liên quan" + ("; trục hoành theo thang log." if ref == 1.0 else "."), *ghi,
                             "Chữ viết tắt — " + (f"{vt}: {ten_td}; " if ten_td else "") + "KTC: khoảng tin cậy."])


# ─────────────────────────────── từng họ phân tích ───────────────────────────────
def _loai_ket_thuc(nc: KB.NguCanh, ts: Mapping[str, Any]) -> Tuple[List[str], str, str]:
    """(nhãn các loại kết thúc theo dõi, tên biến cố quan tâm — mã 1, tên biến cố cạnh tranh — mã 2)."""
    b = nc.bien.get(str(ts.get("su_kien") or ""))
    muc = sorted(b.muc, key=lambda m: m[0]) if b and b.muc else [("0", "Kiểm duyệt"), ("1", "Biến cố quan tâm"),
                                                                 ("2", "Biến cố cạnh tranh")]
    theo_ma = {m[0].strip(): KB._thuong_dau(_bo_ngoac(m[1])) for m in muc}
    return [m[1] for m in muc], theo_ma.get("1", "biến cố quan tâm"), theo_ma.get("2", "biến cố cạnh tranh")


def _canh_tranh(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Nguy cơ cạnh tranh (G7 `_khoi_canh_tranh_g6`): Fine–Gray cho biến cố quan tâm, Cox theo nguyên nhân cho từng loại
    biến cố, tỷ lệ mắc tích luỹ Aalen–Johansen theo mốc."""
    _loai, qt, ct = _loai_ket_thuc(nc, ts)
    nhom = str(ts.get("nhom") or "")
    dv = _don_vi(nc, str(ts.get("thoi_gian") or ""))
    moc = [KB._so_gon(m) for m in ts.get("moc_cif") or []] or [X]
    cot = ["Yếu tố", "So sánh / đơn vị", "SHR thô (KTC 95%)", "SHR hiệu chỉnh (KTC 95%)", "p"]
    cot_nn = ["Yếu tố", "So sánh / đơn vị", f"{KB._hoa_dau(qt)}: HR (KTC 95%)", "p",
              f"{KB._hoa_dau(ct)}: HR (KTC 95%)", "p"]
    cot_cif = ["Nhóm", "Mốc" + (f" ({dv})" if dv else ""), "Số người còn nguy cơ", f"{KB._hoa_dau(qt)}, % (KTC 95%)",
               f"{KB._hoa_dau(ct)}, % (KTC 95%)"]
    nh = ten_nhom(nc, nhom)
    return [
        _bang(f"Mô hình Fine–Gray cho {qt}", k, cot, _hang_mo_hinh(nc, ts, nhom, [UOC, UOC, X]),
              ["SHR hiệu chỉnh đồng thời cho mọi biến trong bảng; người có biến cố cạnh tranh vẫn ở lại tập nguy cơ. "
               "Giả định SHR không đổi theo thời gian được kiểm bằng số hạng nhóm × log(thời gian)."]),
        _bang("Tỷ số nguy cơ tức thời theo nguyên nhân cho từng loại biến cố", k, cot_nn,
              _hang_mo_hinh(nc, ts, nhom, [UOC, X, UOC, X]),
              ["Mô hình Cox theo nguyên nhân: loại biến cố kia coi là kiểm duyệt; HR hiệu chỉnh đồng thời cho mọi biến "
               "trong bảng. Đọc cùng SHR để biết nhóm so sánh khác nhau ở biến cố nào."]),
        _bang("Tỷ lệ mắc tích luỹ theo nhóm tại các mốc thời gian định trước", k, cot_cif,
              [[g, m, X, UOC, UOC] for g in nh for m in moc],
              ["Tỷ lệ mắc tích luỹ ước lượng theo Aalen–Johansen: biến cố cạnh tranh không coi là kiểm duyệt."]),
        _truc(f"Đường tỷ lệ mắc tích luỹ của {qt} theo nhóm", k,
              ["Đường ước lượng theo Aalen–Johansen kèm KTC 95%; dưới trục hoành ghi số người còn nguy cơ."],
              "đường tỷ lệ mắc tích luỹ theo nhóm, kèm số người còn nguy cơ.", chu_giai=nh,
              truc_x="Thời gian theo dõi" + (f" ({dv})" if dv else ""), truc_y="Tỷ lệ mắc tích luỹ (%)"),
        _rung(f"SHR hiệu chỉnh của các yếu tố đối với {qt}", k,
              [h[0].replace(" (hiệp biến)", "") for h in _hang_mo_hinh(nc, ts, nhom, [])], "SHR", 1.0)]


def _ca_thuan_tap(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Ca–thuần tập (G7 `_khoi_ca_thuan_tap_g6`): tỷ suất ước tính cho thuần tập nguồn, Cox có trọng số Prentice và
    Barlow."""
    nhom = str(ts.get("nhom") or "")
    bc = ten_bien_co(nc, str(ts.get("bien_co") or ""))
    dv = _don_vi(nc, str(ts.get("thoi_gian") or ""))
    nguoi_tg = f"người–{dv}" if dv else "người–thời gian"
    chinh, phu = ("Barlow", "Prentice") if ts.get("phuong_phap_chinh") == "barlow" else ("Prentice", "Barlow")
    cot = ["Nhóm", "Số ca", f"Tổng thời gian theo dõi ước tính ({nguoi_tg})", f"Tỷ suất /1.000 {nguoi_tg}"]
    cot_hr = ["Yếu tố", "So sánh / đơn vị", "HR thô (KTC 95%)", f"HR hiệu chỉnh, trọng số {chinh} (KTC 95%)", "p",
              f"HR hiệu chỉnh, trọng số {phu} (KTC 95%)"]
    hang = _hang_mo_hinh(nc, ts, nhom, [UOC, UOC, X, UOC])
    return [
        _bang(f"Số ca và tỷ suất {bc} ước tính cho thuần tập nguồn theo nhóm", k, cot,
              [[g, X, X, X] for g in [*ten_nhom(nc, nhom), "Toàn bộ"]],
              ["Tổng thời gian theo dõi của thuần tập nguồn ước tính bằng thời gian theo dõi của tiểu thuần tập nhân "
               "nghịch đảo tỷ lệ chọn."]),
        _bang(f"Mô hình Cox có trọng số các yếu tố liên quan đến {bc}", k, cot_hr, hang,
              [f"HR hiệu chỉnh đồng thời cho mọi biến trong bảng, sai số chuẩn vững; trọng số {chinh} là phân tích "
               f"chính, trọng số {phu} là phân tích độ nhạy. Giả định nguy cơ tỷ lệ được kiểm bằng số hạng nhóm × "
               "log(thời gian)."]),
        _rung(f"HR hiệu chỉnh của các yếu tố đối với {bc}", k, [h[0].replace(" (hiệp biến)", "") for h in hang], "HR",
              1.0)]


def _cua_so(ts: Mapping[str, Any]) -> str:
    a, b = ts.get("cua_so_dau"), ts.get("cua_so_cuoi")
    return f"ngày {a}–{b} sau ngày bắt đầu phơi nhiễm" if isinstance(a, int) and isinstance(b, int) else ""


def _sccs(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Chuỗi ca tự đối chứng (G7 `_khoi_sccs_g6`): số biến cố và người–ngày từng khoảng, IRR của cửa sổ nguy cơ, phép
    kiểm phơi nhiễm phụ thuộc biến cố."""
    bc = KB._thuong_dau(_bo_ngoac(nhan(nc, str(ts.get("bien_co") or "")))) or "biến cố"
    cs = _cua_so(ts)
    cot = ["Khoảng thời gian", "Số biến cố", "Người–ngày", "IRR (KTC 95%)", "p"]
    dong = [["Cửa sổ nguy cơ" + (f": {cs}" if cs else ""), X, X, UOC, X],
            ["Thời gian đối chứng của chính các ca", X, X, "1 (khoảng tham chiếu)", ""],
            ["Toàn bộ giai đoạn quan sát", X, X, "", ""]]
    ra = [_bang(f"Số biến cố và IRR của {bc} trong cửa sổ nguy cơ", k, cot, dong,
                ["Hồi quy Poisson có điều kiện theo người; mỗi ca là đối chứng của chính mình nên các đặc điểm không "
                 "đổi theo thời gian đã được kiểm soát."])]
    truoc = next((p.get("tham_so") or {} for p in nc.phan_tich if (p.get("tham_so") or {}).get("cua_so_truoc")), None)
    hang = ["Cửa sổ nguy cơ, phân tích chính"]
    if truoc:
        so = truoc["cua_so_truoc"]
        cot_t = ["Khoảng thời gian", "Số biến cố", "Người–ngày", "IRR (KTC 95%)", "p"]
        ra.append(_bang("Kiểm phơi nhiễm phụ thuộc biến cố bằng cửa sổ trước phơi nhiễm", k, cot_t,
                        [[f"{so} ngày trước ngày bắt đầu phơi nhiễm", X, X, UOC, X],
                         ["Cửa sổ nguy cơ khi tách riêng khoảng trên", X, X, UOC, X]],
                        ["IRR của khoảng trước phơi nhiễm khác 1 gợi ý biến cố làm thay đổi khả năng được phơi nhiễm; "
                         "khi đó ước lượng ở hàng thứ hai được dùng để diễn giải."]))
        hang += [f"{so} ngày trước phơi nhiễm", "Cửa sổ nguy cơ khi tách riêng khoảng trước phơi nhiễm"]
    ra.append(_rung(f"IRR của {bc} theo khoảng thời gian", k, hang, "IRR", 1.0))
    return ra


def _chuoi_thoi_gian(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Chuỗi thời gian ngắt quãng (G7 `_khoi_dac_thu_g6`): bốn hệ số của hồi quy phân đoạn và hình chuỗi quan sát."""
    kc = str(ts.get("outcome") or "")
    ten, dv = nhan(nc, kc) or "Kết cục", _don_vi(nc, kc)
    cot = ["Hệ số", "Ước lượng (KTC 95%)", "p"]
    dong = [["Độ dốc trước can thiệp (mỗi khoảng đo)", UOC, X],
            ["Thay đổi mức ngay sau can thiệp", UOC, X],
            ["Thay đổi độ dốc sau can thiệp (mỗi khoảng đo)", UOC, X],
            ["Độ dốc sau can thiệp (mỗi khoảng đo)", UOC, X]]
    tg = nhan(nc, str(ts.get("thoi_diem") or "")) or "Thời điểm"
    return [
        _bang(f"Hồi quy phân đoạn của {KB._thuong_dau(ten)} trước và sau can thiệp", k, cot, dong,
              ["Hồi quy phân đoạn có tính tự tương quan bậc 1 của sai số" + (f"; đơn vị của kết cục là {dv}" if dv else
                                                                             "") + "; thay đổi mức và thay đổi độ dốc "
               "là hai ước lượng trả lời mục tiêu."]),
        _truc(f"{ten} theo thời gian trước và sau can thiệp", k,
              ["Điểm là giá trị quan sát ở từng thời điểm; đường liền là hồi quy phân đoạn; đường gạch là xu hướng "
               "trước can thiệp kéo dài (không có can thiệp); vạch dọc là mốc can thiệp."],
              "chuỗi giá trị theo thời gian, vạch dọc tại mốc can thiệp.",
              chu_giai=[["Giá trị quan sát", "diem"], ["Hồi quy phân đoạn", "-"],
                        ["Xu hướng nếu không can thiệp", "--"]],
              truc_x=tg, truc_y=ten + (f" ({dv})" if dv else ""), vach_doc=[[0.5, "Can thiệp"]])]


def _diem_xu_huong(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Trọng số theo điểm xu hướng (G7 `_khoi_diem_xu_huong_g6`): cân bằng hiệp biến, chồng lấn và trọng số, hiệu ứng có
    trọng số."""
    kc, nhom = str(ts.get("outcome") or ""), str(ts.get("nhom") or "")
    ten_kc = KB._thuong_dau(nhan(nc, kc)) or "kết cục"
    nh = ten_nhom(nc, nhom)[:2]
    nhi = (ts.get("kieu_ket_cuc") or "lien_tuc") == "nhi_phan"
    dich = "người thuộc nhóm phơi nhiễm (ATT)" if ts.get("uoc_luong") == "ATT" else "toàn quần thể nghiên cứu (ATE)"
    hb = [nhan(nc, c) for c in ts.get("covariates") or []] or ["Hiệp biến của mô hình điểm xu hướng"]
    cot_cb = ["Hiệp biến", "SMD trước trọng số", "SMD sau trọng số"]
    cot_ts = ["Chỉ số", *nh]
    dong_ts = [["Khoảng điểm xu hướng quan sát được", f"{X} – {X}", f"{X} – {X}"],
               ["Số người ngoài khoảng chung của hai nhóm", X, X],
               ["Trọng số lớn nhất", X, X], ["Cỡ mẫu hiệu dụng", X, X]]
    cot = ["Đại lượng", *nh, "Hiệu ứng (KTC 95%)", "p"]
    if nhi:
        dong = [["Kết cục thô, chưa trọng số: n/N (%)", f"{X}/{X} ({X})", f"{X}/{X} ({X})", "—", "—"],
                ["Nguy cơ có trọng số, %", X, X, "—", "—"],
                ["RD có trọng số, ước lượng chính", "", "", UOC, X], ["RR có trọng số", "", "", UOC, X],
                ["OR có trọng số", "", "", UOC, X]]
    else:
        dong = [["Kết cục thô, chưa trọng số: TB ± ĐLC", TB, TB, "—", "—"],
                ["TB có trọng số", X, X, "—", "—"], ["MD có trọng số, ước lượng chính", "", "", UOC, X]]
    return [
        _bang("Cân bằng hiệp biến giữa hai nhóm trước và sau trọng số", k, cot_cb, [[h, X, X] for h in hb],
              ["Cân bằng đạt khi SMD tuyệt đối sau trọng số không quá 0,1."]),
        _bang("Chồng lấn điểm xu hướng và trọng số ở từng nhóm", k, cot_ts, dong_ts,
              ["Người ngoài khoảng chung và trọng số rất lớn cho biết so sánh dựa trên ít người tương đồng."]),
        _bang(f"Hiệu ứng có trọng số đối với {ten_kc}", k, cot, dong,
              ["Hàng đầu là kết cục thô của từng nhóm, chưa trọng số và chưa hiệu chỉnh; các hàng sau là ước lượng có "
               f"trọng số nghịch đảo xác suất phơi nhiễm, ước lượng đích là hiệu ứng trung bình trên {dich}, KTC 95% "
               "theo sai số chuẩn vững. Hiệp biến được hiệu chỉnh qua mô hình điểm xu hướng."]),
        _truc("Hiệu số trung bình chuẩn hoá của từng hiệp biến trước và sau trọng số", k,
              ["Mỗi hàng là một hiệp biến; hai vạch dọc tại −0,1 và 0,1 là giới hạn cân bằng.",
               "Chữ viết tắt — SMD: " + KB.CHU_VIET_TAT["SMD"] + "."],
              "mỗi hàng một hiệp biến, hai điểm là hiệu số trung bình chuẩn hoá trước và sau trọng số.",
              hang=hb, chu_giai=["Trước trọng số", "Sau trọng số"], net="diem", truc_x="SMD", gioi_han_x=[-0.5, 0.5],
              vach_doc=[[-0.1, ""], [0.0, ""], [0.1, ""]])]


def _nhi_thuc_am(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Kết cục đếm (G7 `_khoi_nhi_thuc_am_g6`): số biến cố, thời gian, tỷ suất thô theo nhóm và IRR của nhị thức âm."""
    kc, nhom = str(ts.get("outcome") or ""), str(ts.get("nhom") or "")
    ten_kc = KB._thuong_dau(_bo_ngoac(nhan(nc, kc))) or "biến cố"
    dv = _don_vi(nc, str(ts.get("thoi_gian_phoi_nhiem") or ""))
    nh = ten_nhom(nc, nhom)
    cot = ["Nhóm", "Số người", "Tổng số biến cố", "Tổng thời gian theo dõi" + (f" ({dv})" if dv else ""),
           "Tỷ suất thô", "Số người không có biến cố, n (%)"]
    cot_m = ["Yếu tố", "So sánh / đơn vị", "IRR thô (KTC 95%)", "IRR hiệu chỉnh (KTC 95%)", "p"]
    return [
        _bang(f"{KB._hoa_dau(ten_kc)} theo nhóm", k, cot, [[g, X, X, X, X, N_PT] for g in nh],
              ["Mỗi người đóng góp số biến cố và thời gian theo dõi của mình; tỷ suất thô = tổng số biến cố / tổng "
               "thời gian theo dõi."]),
        _bang(f"IRR của {ten_kc} theo hồi quy nhị thức âm", k, cot_m, _hang_mo_hinh(nc, ts, nhom, [UOC, UOC, X]),
              ["Hồi quy nhị thức âm với thời gian theo dõi là số hạng bù (offset); mức quá phân tán so với Poisson "
               "được kiểm và báo kèm."]),
        _truc(f"Phân bố {ten_kc} mỗi người theo nhóm", k,
              ["Mỗi cột là tỷ lệ người có số biến cố tương ứng; cột tại 0 là người không có biến cố."],
              "phân bố số biến cố mỗi người theo nhóm.", chu_giai=nh, net="cot", truc_x="Số biến cố mỗi người",
              truc_y="Tỷ lệ người (%)")]


def _moc_do(nc: KB.NguCanh, ts: Mapping[str, Any]) -> List[str]:
    """Tên từng thời điểm đo: mốc của đặc tả kèm tên đơn vị thời gian; chưa khai mốc thì «Lần đo 1…»."""
    moc = ts.get("moc_lan_do") or []
    dv = _TEN_THOI_DIEM.get(str(ts.get("thoi_diem") or "").lower(), "Thời điểm")
    if moc:
        return [f"{dv} {KB._so_gon(m)}" for m in moc]
    return [f"Lần đo {i}" for i in range(1, max(2, len(ts.get("cot_lan_do") or [])) + 1)]


def _do_lap(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Đo lặp (G7 `_khoi_do_lap_g6`): kết cục từng thời điểm theo nhóm và hệ số của mô hình; khác biệt độ dốc giữa hai
    nhóm là ước lượng chính."""
    kc, nhom = str(ts.get("outcome") or ""), str(ts.get("nhom") or "")
    lan = [str(c) for c in ts.get("cot_lan_do") or []]
    ten_b = kc if kc in nc.bien else next((c for c in reversed(lan) if c in nc.bien), kc)  # dạng rộng: cột lần đo cuối
    ten_kc, dv = _bo_ngoac(nhan(nc, ten_b)) or "Kết cục", _don_vi(nc, ten_b)
    nhi = ts.get("kieu_ket_cuc") == "nhi_phan"
    nh = ten_nhom(nc, nhom)[:2] if nhom else ["Toàn bộ người tham gia"]
    o = f"{X}% ({X} – {X})" if nhi else f"{TB} ({X} – {X})"
    dau = "tỷ lệ (KTC 95%)" if nhi else "TB ± ĐLC (KTC 95% của TB)"
    cot = ["Thời điểm đo"] + [y for g in nh for y in (f"{g}: n", f"{g}: {dau}")]
    dong = [[m] + [X, o] * len(nh) for m in _moc_do(nc, ts)]
    cot_m = ["Hệ số", "Ước lượng (KTC 95%)", "p"]
    gee = ts.get("mo_hinh_do_lap") == "gee"
    dong_m = [["Độ dốc theo thời gian" + (f" ở {KB._thuong_dau(nh[0])}" if nhom else ""), UOC, X]]
    if nhom:
        dong_m += [["Khác biệt giữa hai nhóm lúc vào", UOC, X],
                   ["Khác biệt độ dốc giữa hai nhóm, ước lượng chính", UOC, X]]
    ten_mh = ("Phương trình ước lượng tổng quát (GEE) với sai số chuẩn vững" if gee else
              "Mô hình hỗn hợp tuyến tính có hệ số chặn ngẫu nhiên theo người")
    return [
        _bang(f"{ten_kc}" + (f" ({dv})" if dv else "") + " ở từng thời điểm đo", k, cot, dong,
              ["Bảng mô tả trên các lần đo có số liệu; so sánh giữa hai nhóm lấy từ mô hình ở bảng sau."
               if nhom else "Bảng mô tả trên các lần đo có số liệu; xu hướng lấy từ mô hình ở bảng sau.",
               # STROBE 14c (27/12/2026): đo lặp không có người–năm; n ở từng lần đo cho biết ai còn được theo dõi
               "Thời gian theo dõi của mỗi người tính từ lần đo đầu tới lần đo cuối có số liệu; n ở từng thời điểm là "
               "số người còn được đo."]),
        _bang(f"Thay đổi {KB._thuong_dau(ten_kc)} theo thời gian: hệ số của mô hình đo lặp", k, cot_m, dong_m,
              [f"{ten_mh}; mọi lần đo sẵn có đều vào mô hình, không điền giá trị thiếu. Độ dốc là thay đổi trung bình "
               "mỗi đơn vị thời gian."]),
        _truc(f"{ten_kc} theo thời điểm đo", k,
              ["Điểm là " + ("tỷ lệ" if nhi else "trung bình") + " của từng nhóm ở mỗi thời điểm; thanh sai số là "
               "KTC 95%."], "đường nối giá trị trung bình từng thời điểm đo theo nhóm, thanh sai số là KTC 95%.",
              chu_giai=nh, truc_x="Thời điểm đo", vach_x=_moc_do(nc, ts),
              truc_y="Tỷ lệ (%)" if nhi else ten_kc + (f" ({dv})" if dv else ""))]


NHOM_GIAI_THUA = ("Chứng kép", "Chỉ A", "Chỉ B", "A + B")


def _ten_yeu_to(nc: KB.NguCanh, ten: str) -> str:
    """Tên yếu tố can thiệp không kèm «(yếu tố A)» của ma trận (nhãn A, B do khung ghi)."""
    return KB._thuong_dau(re.sub(r"\s*\((?:yếu tố\s+[AB])\)", "", nhan(nc, ten), flags=re.I).strip()) or "can thiệp"


def _giai_thua(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Giai thừa 2 × 2 (G7 `_khoi_giai_thua_g6`): kết cục theo bốn nhóm điều trị, hiệu ứng chính từng yếu tố, hiệu ứng
    trong tầng và tương tác. Mục tiêu chỉ nêu một yếu tố thì in hiệu ứng của đúng yếu tố đó."""
    kc = str(ts.get("outcome") or "")
    ten_kc, dv = _bo_ngoac(nhan(nc, kc)) or "Kết cục", _don_vi(nc, kc)
    a, b = str(ts.get("yeu_to_a") or ""), str(ts.get("yeu_to_b") or "")
    ten = {"A": _ten_yeu_to(nc, a), "B": _ten_yeu_to(nc, b)}
    trong_mt = {(r.get("bien") or "").strip() for r in KB._dong_ma_tran(nc, k, ("phoi_nhiem",))}
    chon = [x for x, bien in (("A", a), ("B", b)) if bien in trong_mt] or ["A", "B"]
    co_kc = any((r.get("vai_tro") or "") == "ket_cuc_chinh" for r in KB._dong_ma_tran(nc, k))
    giai = f"A: {ten['A']}; B: {ten['B']}."
    ra = []
    if co_kc or len(chon) == 2:
        cot = ["Nhóm điều trị", "n", "TB ± ĐLC" + (f" ({dv})" if dv else "")]
        ra.append(_bang(f"{ten_kc} theo bốn nhóm điều trị", k, cot, [[g, X, TB] for g in NHOM_GIAI_THUA], [giai]))
    cot_h = ["So sánh", "MD thô (KTC 95%)", "MD hiệu chỉnh (KTC 95%)", "p"]
    dong_h: List[List[str]] = []
    for x in chon:
        kia = "B" if x == "A" else "A"
        dong_h += [[f"Hiệu ứng chính của {x}: mọi người được phân {x} so với không được phân {x}", UOC, UOC, X],
                   [f"Hiệu ứng của {x} khi không có {kia}", "—", UOC, "—"],
                   [f"Hiệu ứng của {x} khi có {kia}", "—", UOC, "—"]]
    dong_h.append(["Tương tác A × B", "—", UOC, X])
    ten_h = f"yếu tố {chon[0]} ({ten[chon[0]]})" if len(chon) == 1 else "từng yếu tố"
    ra.append(_bang(f"Hiệu ứng của {ten_h} đối với {KB._thuong_dau(ten_kc)}", k, cot_h, dong_h,
                    [giai, "Hiệu ứng chính giả định hai yếu tố không tương tác; hiệu ứng trong tầng và tương tác được "
                     "trình bày để đánh giá giả định đó, KTC rộng của tương tác không phải bằng chứng là không có "
                     "tương tác. MD hiệu chỉnh cho yếu tố kia và các hiệp biến định trước."]))
    hang = [h for x in chon for h in (f"Hiệu ứng chính của {x}", f"{x} khi không có {'B' if x == 'A' else 'A'}",
                                      f"{x} khi có {'B' if x == 'A' else 'A'}")]
    ra.append(_rung(f"Hiệu ứng của {ten_h}", k, hang, "MD", 0.0))
    return ra


def _mr(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Ngẫu nhiên Mendel hai mẫu (G7 `_khoi_mr_g6`): ba phương pháp ước lượng, các chỉ số kiểm giả định, hình phân tán
    và biểu đồ rừng."""
    pp = ["IVW, phân tích chính", "MR-Egger (độ dốc)", "Trung vị có trọng số"]
    cot = ["Phương pháp", "Ước lượng nhân quả β (KTC 95%)", "p"]
    cot_g = ["Giả định được kiểm", "Chỉ số", "Giá trị", "p"]
    dong_g = [["Biến thể liên quan mạnh với phơi nhiễm", "Thống kê F trung bình", X, "—"],
              ["", "Thống kê F thấp nhất", X, "—"],
              ["Các biến thể cho ước lượng đồng nhất", "Q Cochran của IVW", X, X],
              ["Không có đa hiệu có hướng", "Hệ số chặn MR-Egger (KTC 95%)", UOC, X],
              ["Sai số đo của liên quan biến thể – phơi nhiễm không đáng kể", "I² của liên quan biến thể – phơi nhiễm",
               X, "—"]]
    return [
        _bang("Ước lượng nhân quả theo từng phương pháp ngẫu nhiên Mendel", k, cot, [[p, UOC, X] for p in pp],
              ["β là thay đổi của kết cục trên mỗi đơn vị tăng của phơi nhiễm do di truyền; đơn vị theo hai nguồn "
               "thống kê tóm tắt."]),
        _bang("Kiểm các giả định của biến công cụ di truyền", k, cot_g, dong_g,
              ["Ngưỡng đánh giá theo kế hoạch phân tích thống kê; giả định không liên quan với yếu tố gây nhiễu không "
               "kiểm trực tiếp được từ thống kê tóm tắt."]),
        _truc("Liên quan của từng biến thể với phơi nhiễm và với kết cục", k,
              ["Mỗi điểm là một biến thể di truyền kèm sai số chuẩn ở hai trục; độ dốc của mỗi đường là ước lượng nhân "
               "quả của một phương pháp."], "mỗi điểm một biến thể di truyền, ba đường là ba phương pháp ước lượng.",
              chu_giai=pp, truc_x="Liên quan biến thể – phơi nhiễm (β)", truc_y="Liên quan biến thể – kết cục (β)"),
        _rung("Ước lượng nhân quả theo từng phương pháp kèm KTC 95%", k, pp, "β", 0.0)]


def _muc_delphi(nc: KB.NguCanh, ts: Mapping[str, Any]) -> Tuple[List[str], int]:
    """(nội dung từng mục, số vòng). Cột theo thứ tự mục rồi vòng — cùng quy ước `mo_hinh_delphi`; nội dung lấy từ nhãn
    cột vòng cuối, bỏ đuôi «— điểm vòng 3, thang 1–9»."""
    cot = [str(c) for c in ts.get("cot_muc") or []]
    vong = ts.get("so_vong") if isinstance(ts.get("so_vong"), int) else 0
    if not cot:
        cuoi, lan = _vai(nc, "ket_cuc_chinh", "ket_cuc_phu"), _vai(nc, "lan_do")
        vong = vong or (len(lan) // len(cuoi) + 1 if cuoi else 0)
    else:
        vong = vong or 1
        cuoi = cot[vong - 1::vong]
    ra = []
    for c in cuoi:
        b = nc.bien.get(c)
        s = re.sub(r"\s*[—–,;:-]?\s*(?:điểm(?: chấm)?\s*)?(?:ở\s+)?vòng\s*\d+(?:\s*,.*)?$", "",
                   (b.nhan if b else "") or c, flags=re.I)
        ra.append(KB._cat_ranh_gioi_ve(s))
    return ra or ["Mục 1", "Mục 2", "Mục 3"], vong or 2


def _delphi(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Đồng thuận Delphi (G7 `_khoi_delphi_g6`): phản hồi từng vòng, kết quả từng mục ở vòng cuối. Hội đồng chọn có chủ
    đích nên không có khoảng tin cậy hay giá trị p."""
    muc, vong = _muc_delphi(nc, ts)
    ng = ts.get("nguong_dong_thuan")
    pt = f"{KB._so_gon(round(ng * 100, 1))}%" if isinstance(ng, (int, float)) and 0 < ng <= 1 else "ngưỡng định trước"
    moi = ts.get("n_moi")
    cot_v = ["Vòng", "Số thành viên phản hồi", "Tỷ lệ phản hồi so với số mời (%)", "Số giữ lại từ vòng trước"]
    cot = ["Mục", "Trung vị [KTPV]", "Chấm 7–9 (%)", "Chấm 1–3 (%)", "Phân loại", "Ổn định từ vòng"]
    return [
        _bang("Phản hồi của hội đồng theo từng vòng", k, cot_v,
              [[f"Vòng {i}", X, X, "—" if i == 1 else X] for i in range(1, vong + 1)],
              [f"Mẫu số của tỷ lệ phản hồi là {moi} chuyên gia được mời." if isinstance(moi, int) else
               "Mẫu số của tỷ lệ phản hồi là số chuyên gia được mời."]),
        _bang("Mức đồng thuận của từng mục ở vòng cuối", k, cot, [[m, f"{X} [{X}]", X, X, X, X] for m in muc],
              [f"Đồng thuận đưa vào khi ít nhất {pt} thành viên chấm 7–9; đồng thuận loại khi ít nhất {pt} chấm 1–3; "
               "còn lại là chưa đồng thuận. Hội đồng được chọn có chủ đích nên kết quả chỉ mô tả ý kiến của chính hội "
               "đồng, không kèm khoảng tin cậy hay giá trị p." if pt.endswith("%") else
               "Phân loại theo ngưỡng đồng thuận định trước. Hội đồng được chọn có chủ đích nên không kèm khoảng tin "
               "cậy hay giá trị p."]),
        _truc("Tỷ lệ thành viên chấm 7–9 của từng mục qua các vòng", k,
              ["Mỗi hàng là một mục, mỗi điểm là một vòng" + (f"; vạch dọc là ngưỡng đồng thuận {pt}."
                                                              if pt.endswith("%") else ".")],
              "mỗi hàng một mục, mỗi điểm là tỷ lệ chấm 7–9 của một vòng.",
              hang=[m.split(" (")[0] if len(m) > 40 else m for m in muc], net="diem",
              chu_giai=[f"Vòng {i}" for i in range(1, vong + 1)], truc_x="Tỷ lệ chấm 7–9 (%)", gioi_han_x=[0, 100],
              vach_doc=[[ng * 100, "Ngưỡng"]] if pt.endswith("%") else [])]


def _mo_ta_ca(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Báo cáo ca (G7 `_khoi_mo_ta_ca_g6`, CARE 2013 mục 7 và 10a): giá trị từng chỉ số ở từng mốc và thay đổi từ mốc
    đầu tới mốc cuối. Một người bệnh nên không có trung bình, tỷ lệ, khoảng tin cậy hay kiểm định."""
    chinh = [str(c) for c in ts.get("cot_moc") or []]
    phu, m = [str(c) for c in ts.get("cot_phu") or []], max(1, len(chinh))
    chi_so = [c for c in [chinh, *(phu[i:i + m] for i in range(0, len(phu), m))] if c]
    ten = [(_bo_ngoac(nhan(nc, c[-1])) or "Chỉ số chính", _don_vi(nc, c[-1])) for c in chi_so] or [("Chỉ số chính", "")]
    hang = [t + (f" ({dv})" if dv else "") for t, dv in ten]
    ngay = list(ts.get("ngay_moc") or [])
    moc = [f"Ngày {KB._so_gon(float(d))}" for d in ngay] if len(ngay) == m else [f"Mốc {i}" for i in range(1, m + 1)]
    mot = "Số liệu chỉ mô tả một người bệnh nên không kèm khoảng tin cậy hay giá trị p."
    cot_t = ["Chỉ số", "Giá trị ở mốc đầu (ngày)", "Giá trị ở mốc cuối (ngày)", "Thay đổi tuyệt đối",
             "Thay đổi tương đối (%)", "Thấp nhất (ngày)", "Cao nhất (ngày)"]
    dau, cuoi = (f"{X} ({moc[i].lower()})" for i in (0, -1))
    return [
        _bang("Dòng thời gian: giá trị các chỉ số lâm sàng ở từng mốc theo dõi", k, ["Chỉ số", *moc],
              [[t] + [X] * len(moc) for t in hang],
              [("Ngày tính từ lần khám đầu (ngày 0); lần đo lệch lịch ghi đúng ngày thật. " if ngay else "") + mot]),
        _bang("Thay đổi của từng chỉ số từ mốc đầu tới mốc cuối", k, cot_t,
              [[t, dau, cuoi, X, X, N_PT, N_PT] for t in hang],
              ["Thay đổi = giá trị ở mốc cuối − giá trị ở mốc đầu; thay đổi tương đối tính trên giá trị ở mốc đầu."]),
        _truc(f"Diễn tiến {KB._thuong_dau(ten[0][0])} qua các mốc theo dõi", k,
              ["Mỗi điểm là giá trị đo của người bệnh ở một mốc"
               + ("; mỗi chỉ số phụ vẽ ở một ô riêng, chung trục thời gian." if len(ten) > 1 else ".")],
              "đường nối giá trị đo của một người bệnh qua các mốc theo dõi.", chu_giai=[ten[0][0]],
              truc_x="Số ngày từ lần khám đầu" if ngay else "Mốc theo dõi", vach_x=moc, truc_y=hang[0])]


def _di_truyen(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Liên quan di truyền (G7 `_khoi_di_truyen_g6`): tần số kiểu gen và alen thứ yếu, cân bằng Hardy–Weinberg, OR theo
    các mô hình di truyền."""
    kg = nc.bien.get(str(ts.get("kieu_gen") or ""))
    muc = [m[1] for m in sorted(kg.muc, key=lambda m: m[0])] if kg and kg.muc else [
        "Đồng hợp alen chính", "Dị hợp", "Đồng hợp alen thứ yếu"]
    ten_kc = KB._thuong_dau(_bo_ngoac(nhan(nc, str(ts.get("nhom") or "")))) or "bệnh"
    cot = ["Kiểu gen / alen", "Nhóm bệnh", "Nhóm chứng"]
    dong = [[f"{m}, n (%)", N_PT, N_PT] for m in muc] + [
        ["Tần số alen thứ yếu (KTC 95%)", UOC, UOC],
        ["Cân bằng Hardy–Weinberg: p của kiểm định chính xác", "—", X]]
    cot_o = ["Mô hình di truyền", "OR thô (KTC 95%)", "OR hiệu chỉnh (KTC 95%)", "p"]
    mh = ["Cộng tính: mỗi bản sao alen thứ yếu, phân tích chính", "Trội: mang ít nhất một bản sao alen thứ yếu",
          "Lặn: đồng hợp alen thứ yếu", "Kiểu gen: dị hợp so với đồng hợp alen chính",
          "Kiểu gen: đồng hợp alen thứ yếu so với đồng hợp alen chính"]
    hb = [KB._thuong_dau(nhan(nc, c)) for c in ts.get("covariates") or []]
    return [
        _bang("Tần số kiểu gen và alen ở nhóm bệnh và nhóm chứng", k, cot, dong,
              ["Cân bằng Hardy–Weinberg kiểm ở nhóm chứng; lệch khỏi cân bằng gợi ý lỗi định kiểu gen hoặc phân tầng "
               "quần thể."]),
        _bang(f"Liên quan của kiểu gen với {ten_kc} theo các mô hình di truyền", k, cot_o,
              [[m, UOC, UOC, X] if i == 0 else [m, "—", UOC, X] for i, m in enumerate(mh)],
              ["Hồi quy logistic" + (f", hiệu chỉnh theo {', '.join(hb)}" if hb else "") + "; mô hình cộng tính là "
               "phân tích định trước, các mô hình khác là phân tích bổ sung."]),
        _rung("OR hiệu chỉnh theo các mô hình di truyền", k, [m.split(",")[0] for m in mh], "OR", 1.0)]


def _so_tien(v: Any) -> str:
    return f"{int(v):,}".replace(",", ".") if isinstance(v, (int, float)) and not isinstance(v, bool) and \
        float(v).is_integer() else str(v).replace(".", ",")


def _kinh_te(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Chi phí – hiệu quả (G7 `_khoi_kinh_te_g6`): chi phí và hiệu quả theo nhóm, ICER, lợi ích ròng, xác suất chấp
    nhận; không kiểm định giá trị p."""
    cp, hq = str(ts.get("chi_phi") or ""), str(ts.get("hieu_qua") or "")
    nh = ten_nhom(nc, str(ts.get("nhom") or ""))[:2]
    dv = _don_vi(nc, cp)
    nhi = bool(nc.bien.get(hq) and nc.bien[hq].kieu == "nhi_phan")
    ng = ts.get("nguong_wtp")
    nguong = f"{_so_tien(ng)}{(' ' + dv) if dv else ''}" if ng not in (None, "") else "ngưỡng định trước"
    cot = ["Đại lượng", *nh, "Hiệu số (KTC 95% bootstrap)"]
    dong = [[f"{_bo_ngoac(nhan(nc, cp)) or 'Chi phí'}" + (f" ({dv})" if dv else "") + ", TB ± ĐLC", TB, TB, UOC],
            [f"{_bo_ngoac(nhan(nc, hq)) or 'Hiệu quả'}, " + ("n/N (%)" if nhi else "TB ± ĐLC"),
             *([f"{X}/{X} ({X})"] * 2 if nhi else [TB, TB]), UOC]]
    cot_k = ["Chỉ số", "Ước lượng", "KTC 95% bootstrap"]
    dong_k = [["ICER: chi phí tăng thêm cho mỗi đơn vị hiệu quả tăng thêm", X, f"{X} – {X}"],
              [f"NMB tại ngưỡng sẵn sàng chi trả {nguong}", X, f"{X} – {X}"],
              [f"Xác suất chi phí – hiệu quả tại ngưỡng {nguong}, %", X, "—"]]
    return [
        _bang("Chi phí và hiệu quả theo nhóm", k, cot, dong,
              ["Chi phí trình bày bằng trung bình vì quyết định phân bổ nguồn lực dựa trên tổng chi phí; KTC 95% theo "
               "lấy mẫu lặp (bootstrap)."]),
        _bang("Kết quả phân tích chi phí – hiệu quả", k, cot_k, dong_k,
              ["ICER âm hoặc mẫu số gần 0 không diễn giải được bằng một con số, khi đó đọc theo góc phần tư của mặt "
               "phẳng chi phí – hiệu quả."]),
        _truc("Mặt phẳng chi phí – hiệu quả", k,
              ["Mỗi điểm là một mẫu lặp; đường chéo là ngưỡng sẵn sàng chi trả."],
              "mỗi điểm một mẫu lặp, bốn góc phần tư, đường chéo là ngưỡng sẵn sàng chi trả.",
              chu_giai=[["Mẫu lặp", "diem"], [f"Ngưỡng {nguong}", "-."]], truc_x="Hiệu quả tăng thêm",
              truc_y="Chi phí tăng thêm" + (f" ({dv})" if dv else ""), vach_doc=[[0.5, ""]], vach_ngang=[[0.5, ""]],
              duong_cheo=True),
        _truc("Đường xác suất chấp nhận chi phí – hiệu quả", k,
              [f"Trục tung là tỷ lệ mẫu lặp có lợi ích ròng dương ở từng ngưỡng; ngưỡng dùng để kết luận là {nguong}."],
              "xác suất chi phí – hiệu quả theo ngưỡng sẵn sàng chi trả.", chu_giai=[nh[-1]],
              truc_x="Ngưỡng sẵn sàng chi trả" + (f" ({dv})" if dv else ""),
              truc_y="Xác suất chi phí – hiệu quả (%)")]


def _sinh_thai(nc: KB.NguCanh, k: int, ts: Mapping[str, Any], ten_mt: str) -> List[KB.Khung]:
    """Nghiên cứu sinh thái (G7 `_khoi_sinh_thai_g6`): tỷ suất chuẩn hoá theo tam phân vị phơi nhiễm và tỷ số tỷ suất
    cho mỗi bậc tăng phơi nhiễm; đơn vị phân tích là khu vực."""
    pn = str(ts.get("phoi_nhiem") or "")
    ten_kc = KB._thuong_dau(_bo_ngoac(nhan(nc, str(ts.get("outcome") or "")))) or "kết cục"
    d, dv = ts.get("delta"), _don_vi(nc, pn)
    buoc = f"mỗi {KB._so_gon(d)}{(' ' + dv) if dv else ' đơn vị'} tăng thêm" if isinstance(d, (int, float)) else \
        KB._buoc_tang(nc.bien.get(pn), {}, pn)
    cot = ["Mức phơi nhiễm của khu vực", "Số khu vực", "Số ca quan sát", "Số ca kỳ vọng", "SMR (KTC 95%)"]
    muc = ["Tam phân vị thấp", "Tam phân vị giữa", "Tam phân vị cao", "Toàn bộ khu vực"]
    cot_m = ["Yếu tố", "Đơn vị", "IRR thô (KTC 95%)", "IRR hiệu chỉnh (KTC 95%)", "p",
             "IRR hiệu chỉnh theo quasi-Poisson (KTC 95%)"]
    dong_m = [[nhan(nc, pn) or "Phơi nhiễm của khu vực", buoc, UOC, UOC, X, UOC]]
    dong_m += [[f"{nhan(nc, c)} (hiệp biến)", KB._buoc_tang(nc.bien.get(c), {}, c), UOC, UOC, X, UOC]
               for c in ts.get("covariates") or []]
    return [
        _bang(f"Số ca và tỷ số chuẩn hoá của {ten_kc} theo mức phơi nhiễm của khu vực", k, cot,
              [[m, X, X, X, UOC] for m in muc],
              ["Số ca kỳ vọng tính theo chuẩn hoá gián tiếp tuổi – giới; SMR = số ca quan sát / số ca kỳ vọng."]),
        _bang(f"IRR của {ten_kc} theo phơi nhiễm của khu vực", k, cot_m, dong_m,
              ["Hồi quy nhị thức âm với số ca kỳ vọng là số hạng bù (offset); quasi-Poisson là phân tích bổ sung. Đơn "
               "vị phân tích là khu vực: liên quan ở mức khu vực không suy ra liên quan ở từng người."]),
        _truc("Tỷ số chuẩn hoá của từng khu vực theo mức phơi nhiễm", k,
              ["Mỗi điểm là một khu vực, cỡ điểm theo số ca kỳ vọng; đường là ước lượng của mô hình.",
               "Chữ viết tắt — SMR: " + KB.CHU_VIET_TAT["SMR"] + "."],
              "mỗi điểm một khu vực, đường là ước lượng của mô hình.", chu_giai=[["Khu vực", "diem"], ["Mô hình", "-"]],
              truc_x=(nhan(nc, pn) or "Phơi nhiễm") + (f" ({dv})" if dv else ""), truc_y="SMR")]


#: họ phân tích ⇒ hàm dựng khung kết quả theo mục tiêu (họ «cox» dùng bảng đơn biến/đa biến của `khung_bieu_bang`)
KHUNG: Dict[str, Callable[[KB.NguCanh, int, Mapping[str, Any], str], List[KB.Khung]]] = {
    "canh_tranh": _canh_tranh, "ca_thuan_tap": _ca_thuan_tap, "sccs": _sccs, "chuoi_thoi_gian": _chuoi_thoi_gian,
    "diem_xu_huong": _diem_xu_huong, "nhi_thuc_am": _nhi_thuc_am, "do_lap": _do_lap, "giai_thua": _giai_thua,
    "mr": _mr, "delphi": _delphi, "di_truyen": _di_truyen, "kinh_te": _kinh_te, "sinh_thai": _sinh_thai,
    "mo_ta_ca": _mo_ta_ca,
}
#: họ phân tích đã có khung riêng ở `khung_bieu_bang` (theo thiết kế hoặc biến thể) ⇒ hàm đang dựng
KHUNG_SAN_CO = {
    "cox": "_khung_lien_quan", "chan_doan": "_khung_chan_doan", "du_bao": "_khung_du_bao", "gop": "_khung_gop",
    "dinh_tinh": "_khung_dinh_tinh", "truoc_sau": "_khung_truoc_sau", "dong_thuan": "_khung_dong_thuan",
    "mot_nhanh": "_khung_mot_nhanh", "ban_do": "_khung_ban_do", "n_cua_1": "_khung_n_cua_1",
    "gop_mang_luoi": "_khung_gop_mang_luoi",
}


def khung_muc_tieu(nc: KB.NguCanh, k: int, ten_mt: str) -> Tuple[List[KB.Khung], bool]:
    """(khung của các phân tích họ riêng trả lời mục tiêu k, mục tiêu còn phân tích thường — nơi gọi dựng thêm khung
    chung)."""
    rieng, con_thuong = cua_muc_tieu(nc, k)
    return [x for p in rieng for x in KHUNG[ho(p)](nc, k, p.get("tham_so") or {}, ten_mt)], con_thuong


def khung_bo_sung(nc: KB.NguCanh) -> List[KB.Khung]:
    """Khung của phân tích PHỤ thuộc họ riêng mà không mục tiêu nào trình bày (vd mô hình đo lặp bổ sung cho kết cục
    chính): kế hoạch phân tích có thì chương dự kiến phải có chỗ điền."""
    da = {ho(p) for k in range(1, max(1, len(nc.muc_tieu)) + 1) for p in cua_muc_tieu(nc, k)[0]}
    con: Dict[str, Mapping[str, Any]] = {}
    for p in nc.phan_tich:
        if p.get("vai") == "phu" and not p.get("chua_tu_dong") and ho(p) in KHUNG and ho(p) not in da:
            con.setdefault(ho(p), p)
    return [x for loai, p in con.items() for x in KHUNG[loai](nc, 0, p.get("tham_so") or {}, "")]


# ─────────────────────────────── bảng đặc điểm và bảng biến cố ───────────────────────────────
def _hang_dac_diem(nc: KB.NguCanh, ten_bien: Sequence[str], so_cot: int, co_thieu: bool = True) -> List[List[str]]:
    dong: List[List[str]] = []
    for ten in ten_bien:
        for j, d in enumerate(KB._dong_mo_ta(nc, ten, _khai_niem(nc, ten), so_cot)):
            if co_thieu:
                d[-1] = N_PT if j == 0 else ""
            dong.append(d)
    return dong


_CHUNG_BANG_1 = "Biến định lượng trình bày TB ± ĐLC khi phân phối gần chuẩn, ngược lại trung vị [KTPV]."


def bang_dac_diem(nc: KB.NguCanh) -> Optional[KB.Khung]:
    """Bảng đặc điểm riêng của họ có đơn vị phân tích hoặc cách chia cột khác người tham gia theo nhóm; None ⇒ dùng
    bảng của thiết kế."""
    loai = ho(phan_tich_chinh(nc))
    ts = phan_tich_chinh(nc).get("tham_so") or {}
    thieu = "Số thiếu, n (%)"
    if loai == "mr":
        cot = ["Đặc điểm", "Mẫu ước lượng liên quan với phơi nhiễm", "Mẫu ước lượng liên quan với kết cục"]
        dong = [[t, X, X] for t in ("Nguồn thống kê tóm tắt (nghiên cứu, năm)", "Quần thể (tổ tiên di truyền)",
                                    "Cỡ mẫu", "Đơn vị của β", "Hiệp biến đã hiệu chỉnh trong nguồn")]
        dong += [["Số biến thể di truyền làm công cụ", X, X],
                 ["Số biến thể thiếu số liệu, theo từng biến đo (β, sai số chuẩn)", X, X],
                 ["Mức trùng người giữa hai mẫu", X, X]]
        return KB.Khung("bang", "Đặc điểm của hai mẫu thống kê tóm tắt dùng làm số liệu nghiên cứu", cot, dong,
                        ["Đơn vị phân tích là biến thể di truyền; đề tài không tuyển người tham gia. Số biến thể thiếu "
                         "số liệu đếm theo từng biến đo, trước khi loại."])
    if loai == "delphi":
        bien = [str(x) for x in ts.get("vars") or []] or _vai(nc, "mo_ta")
        cot = ["Đặc điểm", f"Thành viên hội đồng (n = {X})", thieu]
        dong = _hang_dac_diem(nc, bien, 2) or [["Chuyên ngành, n (%)", N_PT, N_PT]]
        return KB.Khung("bang", "Đặc điểm của các thành viên hội đồng chuyên gia", cot, dong,
                        KB._ghi_chu(cot, dong, [_CHUNG_BANG_1, "Mẫu số là số thành viên chấm ít nhất một vòng; cột "
                                                "cuối là số thành viên thiếu dữ liệu của từng đặc điểm."]))
    if loai == "mo_ta_ca":
        # việc đồng ý cho công bố (CARE mục 13) báo ở phần đạo đức, không phải đặc điểm của người bệnh
        hang = [[KB._nhan_bien(nc, b, _khai_niem(nc, b)), X] for b in _vai(nc, "mo_ta")
                if not re.search(r"đồng ý\b.*công bố", nhan(nc, b), re.I)]
        return KB.Khung("bang", "Thông tin của người bệnh", ["Thông tin", "Người bệnh"],
                        hang or [["Tuổi (năm)", X], ["Giới", X]],
                        ["Thông tin đã khử định danh. Bệnh sử, tiền sử, khám lâm sàng, đánh giá chẩn đoán và điều trị "
                         "trình bày bằng lời ở phần trình bày ca (CARE 2013 mục 5, 6, 8 và 9)."])
    if loai == "sccs":
        cot = ["Đặc điểm", f"Ca đưa vào phân tích (n = {X})", thieu]
        dong = _hang_dac_diem(nc, _vai(nc, "mo_ta", "hiep_bien", "phan_tang"), 2)
        dong.append(["Thời gian theo dõi của mỗi ca (ngày), trung vị [KTPV]", f"{X} [{X}]", N_PT])
        return KB.Khung("bang", "Đặc điểm của các ca đưa vào phân tích", cot, dong,
                        KB._ghi_chu(cot, dong, [_CHUNG_BANG_1, "Mỗi ca là đối chứng của chính mình nên không có nhóm "
                                                "so sánh; thời gian theo dõi của mỗi ca là giai đoạn quan sát định "
                                                "trước. Cột cuối là số ca thiếu dữ liệu của từng biến."]))
    if loai == "chuoi_thoi_gian":
        kc = str(ts.get("outcome") or "")
        bien = [b for b in [kc, *_vai(nc, "dinh_nghia_thay_the", "mo_ta")] if b in nc.bien
                and nc.bien[b].kieu in ("lien_tuc", "dem")]
        cot = ["Đặc điểm", f"Giai đoạn trước can thiệp ({X} thời điểm)", f"Giai đoạn sau can thiệp ({X} thời điểm)",
               "Số thời điểm thiếu, n (%)"]
        dong = _hang_dac_diem(nc, list(dict.fromkeys(bien)), 3)
        return KB.Khung("bang", "Đặc điểm của chuỗi số liệu ở giai đoạn trước và sau can thiệp", cot, dong,
                        # STROBE 14c (27/12/2026): kịch bản cải tiến chất lượng lộ ra khung không nói chuỗi dài bao lâu
                        KB._ghi_chu(cot, dong, [_CHUNG_BANG_1, "Đơn vị phân tích là thời điểm của chuỗi tổng hợp, "
                                                "không phải người. Thời gian theo dõi của chuỗi ở mỗi giai đoạn là số "
                                                "thời điểm ghi ở đầu cột; cột cuối là số thời điểm thiếu số liệu của "
                                                "từng biến."])) if dong else None
    if loai == "sinh_thai":
        bien = [str(ts.get(x) or "") for x in ("outcome", "ky_vong", "phoi_nhiem")] + _vai(nc, "hiep_bien", "mo_ta")
        cot = ["Đặc điểm", f"Khu vực đưa vào phân tích (n = {X})", "Số khu vực thiếu, n (%)"]
        dong = _hang_dac_diem(nc, [b for b in dict.fromkeys(bien) if b in nc.bien], 2)
        return KB.Khung("bang", "Đặc điểm của các khu vực đưa vào phân tích", cot, dong,
                        KB._ghi_chu(cot, dong, [_CHUNG_BANG_1, "Đơn vị phân tích là khu vực, không phải người; cột "
                                                "cuối là số khu vực thiếu số liệu của từng biến."])
                        ) if dong else None
    if loai == "ca_thuan_tap":
        nhom = [f"{g} (n = {X})" for g in ten_nhom(nc, str(ts.get("nhom") or ""))]
        cot = ["Đặc điểm", *nhom, thieu]
        dong = _hang_dac_diem(nc, _vai(nc, "hiep_bien", "phan_tang", "mo_ta"), len(nhom) + 1)
        return KB.Khung("bang", "Đặc điểm của tiểu thuần tập theo tình trạng phơi nhiễm", cot, dong,
                        KB._ghi_chu(cot, dong, [_CHUNG_BANG_1, "Tiểu thuần tập là mẫu ngẫu nhiên của thuần tập nguồn "
                                                "nên đại diện cho quần thể nguồn; các ca ngoài tiểu thuần tập không "
                                                "tính vào bảng này. Bảng mô tả không kèm giá trị p.",
                                                "Cột cuối là số người thiếu dữ liệu của từng biến."])) if dong else None
    if loai == "giai_thua":
        cot = ["Đặc điểm"] + [f"{g} (n = {X})" for g in NHOM_GIAI_THUA] + [f"Chung (n = {X})", thieu]
        dong = _hang_dac_diem(nc, _vai(nc, "hiep_bien", "phan_tang"), 6)
        a, b = (_ten_yeu_to(nc, str(ts.get(x) or "")) for x in ("yeu_to_a", "yeu_to_b"))
        return KB.Khung("bang", "Đặc điểm nền của người tham gia theo bốn nhóm điều trị được phân bổ", cot, dong,
                        KB._ghi_chu(cot, dong, [_CHUNG_BANG_1, f"A: {a}; B: {b}.", "Không kiểm định ý nghĩa khác biệt "
                                                "đặc điểm nền giữa các nhóm đã ngẫu nhiên hoá.",
                                                "Cột cuối là số người thiếu dữ liệu của từng biến trên toàn mẫu."])
                        ) if dong else None
    return None


def bang_bien_co(nc: KB.NguCanh) -> Tuple[Optional[KB.Khung], bool]:
    """(bảng số biến cố của mục đặc điểm, họ này có tự quyết không). `True` kèm None: họ không có nguy cơ tích luỹ theo
    nhóm phơi nhiễm (chuỗi thời gian, chuỗi ca tự đối chứng…)."""
    p = phan_tich_chinh(nc)
    loai, ts = ho(p), p.get("tham_so") or {}
    if loai in ("chuoi_thoi_gian", "sccs", "mr", "delphi", "sinh_thai", "nhi_thuc_am", "do_lap"):
        return None, True
    if loai == "canh_tranh":
        nh = ten_nhom(nc, str(ts.get("nhom") or ""))
        dv = _don_vi(nc, str(ts.get("thoi_gian") or ""))
        cot = ["Loại kết thúc theo dõi", *nh, "Toàn mẫu"]
        dong = [[f"{m}, n (%)"] + [N_PT] * (len(nh) + 1) for m in _loai_ket_thuc(nc, ts)[0]]
        dong += [["Tổng thời gian theo dõi" + (f" (người–{dv})" if dv else "")] + [X] * (len(nh) + 1),
                 ["Thời gian theo dõi tới biến cố hoặc kiểm duyệt" + (f" ({dv})" if dv else "") + ", trung vị"]
                 + [X] * (len(nh) + 1)]
        return KB.Khung("bang", "Loại kết thúc theo dõi và thời gian theo dõi ở từng nhóm", cot, dong,
                        KB._ghi_chu(cot, dong, ["Mỗi người có đúng một loại kết thúc theo dõi, là loại xảy ra trước "
                                                "tiên."])), True
    if loai == "ca_thuan_tap":
        nh = ten_nhom(nc, str(ts.get("nhom") or ""))
        cot = ["Phần mẫu", *[f"{g}, n" for g in nh], "Toàn mẫu, n"]
        dong = [[t] + [X] * (len(nh) + 1) for t in (
            "Mẫu phân tích: tiểu thuần tập cùng mọi ca", "Tiểu thuần tập", "Tiểu thuần tập không thành ca", "Ca",
            "Ca trong tiểu thuần tập", "Ca ngoài tiểu thuần tập")]
        n = ts.get("n_thuan_tap")
        return KB.Khung("bang", "Số người và số ca theo phần mẫu ở từng nhóm phơi nhiễm", cot, dong,
                        ["Một người của tiểu thuần tập về sau thành ca được tính ở cả hai phần mẫu"
                         + (f"; thuần tập nguồn có {_so_tien(n)} người." if n else ".")]), True
    if loai == "cox" and nc.thiet_ke == "cohort":
        nh = ten_nhom(nc, str(ts.get("group") or "")) if ts.get("group") in nc.bien else ["Toàn mẫu"]
        dv = _don_vi(nc, str(ts.get("time") or ""))
        cot = ["Nhóm", "Số người", "Số biến cố", "Tổng thời gian theo dõi" + (f" (người–{dv})" if dv else ""),
               "Nguy cơ tích luỹ tại mốc báo cáo, % (KTC 95%)", "Số người còn theo dõi tại mốc"]
        dong = [[g, X, X, X, UOC, X] for g in nh]
        return KB.Khung(
            "bang", f"Số biến cố và nguy cơ tích luỹ của {ten_bien_co(nc, str(ts.get('event') or ''))} theo tình "
            "trạng phơi nhiễm", cot, dong,
            KB._ghi_chu(cot, dong, ["Nguy cơ tích luỹ tính bằng 1 trừ ước lượng Kaplan–Meier, chưa hiệu chỉnh; mốc báo "
                                    "cáo là mốc muộn nhất mà mỗi nhóm còn ít nhất 10% số người (không dưới 10 người) "
                                    "đang được theo dõi."])), True
    return None, False


#: đề tài có sơ đồ luồng khác khuôn của mã chuỗi ⇒ (mã thiết kế, khoá mẫu biến thể của `ve_bieu_do`, tên hình). Các hộp
#: lấy đúng khuôn G6 sẽ điền số, nên hình của đề cương và hình của bài có cùng các bước. Tên giữ cụm «chọn đối tượng»,
#: «STROBE» (quan sát) hoặc «CONSORT» (thử nghiệm) vì luật K9 đòi hình này.
SO_DO_RIENG = {
    "mr": ("cross_sectional", "mr", "Sơ đồ chọn biến thể di truyền làm biến công cụ (theo STROBE-MR)"),
    "delphi": ("delphi", "", "Sơ đồ chọn đối tượng nghiên cứu Delphi: chuyên gia được mời, chuyên gia phản hồi từng "
                             "vòng và chuyên gia đưa vào phân tích"),
    "chuoi_thoi_gian": ("its", "", "Sơ đồ chọn điểm thời gian của chuỗi trước và sau can thiệp (theo STROBE/RECORD)"),
    "quasi_experimental": ("cohort", "khong_ngau_nhien", "Sơ đồ chọn đối tượng nghiên cứu, nhận can thiệp và theo dõi "
                           "ở nhóm can thiệp và nhóm chứng (theo TREND)"),
    "crossover": ("rct", "crossover", "Sơ đồ tuyển chọn, phân bổ trình tự, theo dõi qua hai giai đoạn và phân tích "
                  "người tham gia (theo CONSORT mở rộng cho thử nghiệm bắt chéo)"),
    "stepped_wedge": ("rct", "stepped_wedge", "Sơ đồ tuyển chọn, nhận điều kiện theo lịch đã phân bổ, theo dõi và phân "
                      "tích người tham gia (theo CONSORT mở rộng cho thử nghiệm cụm bậc thang)"),
    "n_of_1": ("rct", "n_of_1", "Sơ đồ tuyển chọn, phân bổ thứ tự can thiệp, theo dõi qua các chu kỳ và phân tích "
               "người tham gia (theo CONSORT mở rộng cho loạt thử nghiệm N-of-1)"),
    "pilot_feasibility": ("rct", "thi_diem", "Sơ đồ tuyển chọn, phân bổ, theo dõi và phân tích người tham gia (theo "
                          "CONSORT mở rộng cho thử nghiệm thí điểm)"),
}
#: đo lặp: người bỏ cuộc giữa chừng vẫn vào phân tích với các lần đo đã có, nên khuôn theo mã chuỗi riêng
SO_DO_DO_LAP = {
    "rct": ("do_lap", "", "Sơ đồ tuyển chọn, phân bổ, theo dõi qua các lần đo và phân tích người tham gia (theo "
                          "CONSORT)"),
    "cohort": ("do_lap_thuan_tap", "", "Sơ đồ chọn đối tượng nghiên cứu và theo dõi qua các lần đo (theo STROBE)"),
}


def so_do_rieng(nc: KB.NguCanh) -> Optional[Tuple[str, str, str]]:
    """Mẫu sơ đồ luồng riêng theo họ phân tích chính hoặc theo biến thể thiết kế; None ⇒ sơ đồ của mã chuỗi."""
    loai = ho(phan_tich_chinh(nc))
    if loai == "do_lap" or nc.bien_the == "repeated_measures":
        return SO_DO_DO_LAP.get(nc.thiet_ke)
    return SO_DO_RIENG.get(loai) or SO_DO_RIENG.get(nc.bien_the)


# ─────────────────────────────── bảng nhóm nhỏ và độ nhạy ───────────────────────────────
def cot_uoc_luong(nc: KB.NguCanh, pts: Sequence[Mapping[str, Any]]) -> Optional[Tuple[str, List[str], str]]:
    """(tên cột đếm, các cột ước lượng, cách so với phân tích chính) của bảng nhóm nhỏ và độ nhạy khi MỌI phân tích
    trong bảng cùng họ với phân tích chính; None ⇒ cột chung «Ước lượng»."""
    p = phan_tich_chinh(nc)
    loai, ts = ho(p), p.get("tham_so") or {}
    if not loai or any(ho(q) != loai for q in pts):
        return None
    if loai == "delphi":
        return DON_VI_DEM[loai], ["Số mục đưa vào", "Số mục loại", "Số mục chưa đồng thuận"], f"{X} mục đổi phân loại"
    if loai == "mo_ta_ca":
        return DON_VI_DEM[loai], ["Thay đổi từ mốc đầu tới mốc cuối"], "cùng chiều / khác chiều"
    cot = {"chuoi_thoi_gian": ["Thay đổi mức (KTC 95%)", "Thay đổi độ dốc (KTC 95%)"],
           "giai_thua": ["MD của yếu tố A (KTC 95%)", "MD của yếu tố B (KTC 95%)"],
           "do_lap": ["Khác biệt độ dốc (KTC 95%)"], "mr": ["β theo IVW (KTC 95%)"],
           "di_truyen": ["OR mỗi bản sao alen (KTC 95%)"],
           "diem_xu_huong": ["RD có trọng số (KTC 95%)" if ts.get("kieu_ket_cuc") == "nhi_phan" else
                             "MD có trọng số (KTC 95%)"]}.get(loai)
    if not cot and loai in THUOC_DO_HO:
        cot = [f"{THUOC_DO_HO[loai][1]} (KTC 95%)"]
    return (DON_VI_DEM.get(loai, "n"), cot, "cùng chiều / khác chiều") if cot else None


def thuoc_do(p: Mapping[str, Any]) -> Optional[Tuple[str, str, float]]:
    """(tên, viết tắt, giá trị không hiệu ứng) của ước lượng chính theo họ; None ⇒ thước đo của mô hình thường."""
    loai, ts = ho(p), p.get("tham_so") or {}
    if loai == "diem_xu_huong":
        return ("hiệu số nguy cơ", "RD", 0.0) if ts.get("kieu_ket_cuc") == "nhi_phan" else \
            ("hiệu số trung bình", "MD", 0.0)
    return THUOC_DO_HO.get(loai)
