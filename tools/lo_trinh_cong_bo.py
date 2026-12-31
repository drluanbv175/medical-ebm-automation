#!/usr/bin/env python3
"""Kiểm một đề tài theo lộ trình công bố quốc tế (đích Q1 hoặc Q2): việc phải chốt từ G0–G4 đã chốt chưa, hạng tạp chí
còn mới không, tạp chí đích ở khâu bài báo có khớp với tạp chí đã chọn không.

VÌ SAO (29/12/2026): bác sĩ muốn lộ trình đăng tạp chí Q1, rồi Q2, dùng lại cho mọi đề tài sau này. Tạp chí đích tới G7
mới được hỏi, khi thiết kế, cỡ mẫu và đăng ký đã xong; những quyết định khó sửa về sau (điểm mới, nơi đăng, yếu tố gây
nhiễu, câu cho chia sẻ dữ liệu, văn bản của đơn vị) chưa có chỗ ghi chung. Công cụ này hỏi chúng đúng cổng.

Cách làm: CHỈ TƯ VẤN, CHỈ ĐỌC. Không đổi, không thay, không nới cổng G0–G10 nào; không ký, không khoá, không ghi tệp.
Chỉ chạy khi đề tài khai `study_meta.json → gate_params.CONG_BO.muc_tieu` = "Q1" hoặc "Q2"; không khai, hoặc khai
"KHONG" (không nhắm tạp chí quốc tế), thì không áp dụng; khai hỏng thì CHƯA ĐO. `chay_xuyen_suot.py` tự in phần nhắc
của công cụ này (`loi_nhac`) mỗi khi dừng chờ người hoặc agent, từ 30/12/2026. Mục chưa khai là CHƯA ĐẠT; thứ máy không
đo được là CHƯA ĐO, không bao giờ tính là đạt.
ĐẠT chỉ nghĩa là đã khai đủ, không nghĩa là lời khai đúng và không hứa bài được nhận. Phản biện 29/12/2026 (bản đầu):
ô ghi «chưa có», giá trị sai kiểu, tên thiết kế viết khác, danh mục không đọc được và nghiên cứu phải đăng ký mà chỉ
ghi lý do đều từng được tính là đạt. Tài liệu: docs/LO-TRINH-CONG-BO-QUOC-TE.md.

Dùng:
  python3 tools/lo_trinh_cong_bo.py --study <mã> [--gate G1] [--json]       # kiểm tới hết cổng đó (mặc định G4)
  python3 tools/lo_trinh_cong_bo.py --mau                                   # khuôn khối CONG_BO để điền
  python3 tools/lo_trinh_cong_bo.py --tap-chi [--hang Q2] [--linh-vuc "Thận"]  # danh mục tạp chí đã tra
Mã thoát: 0 đủ (hoặc không áp dụng) · 1 còn việc · 2 còn mục không đo được · 3 tham số sai. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import placeholder_contract as PC  # noqa: E402
import skill_standards as SS  # noqa: E402

DANH_MUC = BASE / "config" / "danh_muc_tap_chi_quoc_te.json"
THE_LE = BASE / "config" / "the_le_tap_chi_quoc_te.json"
CONG = tuple(f"G{i}" for i in range(11))
DAT, CHUA_DAT, CHUA_DO, KHONG_AP_DUNG = "DAT", "CHUA_DAT", "CHUA_DO", "KHONG_AP_DUNG"
#: đích đề tài khai ⇒ các hạng tạp chí được nhận
HANG_NHAN: Dict[str, Sequence[str]] = {"Q1": ("Q1",), "Q2": ("Q1", "Q2")}
#: đề tài khai rõ là không nhắm tạp chí quốc tế ⇒ không áp dụng, không nhắc nữa
KHONG_NHAM = ("KHONG", "KHÔNG")
TRAN_NHAC = 8  # số việc nêu tên trong một lần nhắc; phần còn lại xem bằng lệnh
HAN_NGAY, HAN_NOP_NGAY = 90, 30  # tra lại hạng: 90 ngày ở G1–G8, 30 ngày trước khi nộp (G9, G10)
MUC_MOI_THAP = ("cap_nhat", "trung_lap")
MUC_MOI = ("moi_hoan_toan", "mo_rong_boi_canh", "nhan_rong_co_kiem_chung") + MUC_MOI_THAP
VAN_BAN = {"trich_du_lieu": "trích dữ liệu", "cong_bo": "công bố", "cong_cu_ai": "dùng công cụ AI"}
#: thiết kế quan sát, đọc thành mối liên quan ⇒ phải kê yếu tố gây nhiễu
QUAN_SAT = ("cohort", "case_control", "cross_sectional")
#: trả lời cho có của ô đòi nội dung; `PC.chi_khai_thieu` lo các câu dài hơn
TRA_LOI_TRONG = ("không", "không có", "chưa", "chưa có", "có", "no", "none", "yes", "true", "false", "ok", "nan")
#: câu ngắn mở đầu bằng «chưa», «đang», «chờ», «sẽ» là việc còn dở («đang xin», «chờ duyệt»)
_CON_DO = re.compile(r"^(?:chưa|đang|chờ|đợi|sẽ)(?:\s+\S+){0,3}$")
KHONG_KIEM = ("Không kiểm ở đây: thiết kế, kết cục chính, quyết định đạo đức, cỡ mẫu, kế hoạch phân tích "
              "(đã có cổng riêng).")
DISCLAIMER = "Chỉ tư vấn, không thay cổng nào. Cần bác sĩ kiểm chứng."
MAU: Dict[str, Any] = {"CONG_BO": {
    "muc_tieu": "[CẦN — Q1, Q2 hoặc KHONG, theo lời bác sĩ]",
    "dong_gop_moi": "[CẦN — một câu: bài này thêm gì so với 3 bài gần nhất]",
    "nhat_ky_ai": "[CẦN — nơi lưu nhật ký dùng AI từ ngày đầu]",
    "tap_chi": [{"vai": v, "ten": "[CẦN]", "he_xep_hang": "SCImago", "nam": "2025", "hang": "[CẦN]", "nganh": "[CẦN]",
                 "ngay_tra": "[CẦN — YYYY-MM-DD]", "nguon": "[CẦN]"} for v in ("chinh", "du_phong", "du_phong")],
    "nhieu_chinh": [{"ten": "[CẦN]", "ti_le_ghi_pct": None}],
    # muốn máy in câu hỏi riêng vào phiếu thì khai gate_params.G2.chia_se_du_lieu (docs/LO-TRINH-CONG-BO-QUOC-TE.md)
    "cau_chia_se_du_lieu": "[CẦN — câu trong phiếu đồng ý hoặc quyết định miễn đồng ý]",
    "van_ban_don_vi": {k: "[CẦN — số, ngày văn bản]" for k in VAN_BAN},
    "ly_do_khong_dang_ky": "", "nguoi_thong_ke_doc_lap": None}}


def co(x: Any) -> bool:
    """Ô chữ có nội dung thật: phải là chuỗi, không còn ô trống, không phải câu «chưa có»."""
    if not isinstance(x, str) or not PC.co_noi_dung_that(x) or PC.chi_khai_thieu(x):
        return False
    gon = ten_gon(x)
    return gon not in TRA_LOI_TRONG and not _CON_DO.match(gon) and bool(re.search(r"[^\W\d_]", gon))


def co_ma(x: Any) -> bool:
    """Ô số văn bản, mã đăng ký: có nội dung thật và có chữ số hoặc đường dẫn (mã OSF có thể không có chữ số)."""
    return co(x) and bool(re.search(r"\d|/", x))


def ten_gon(x: Any) -> str:
    """Tên để so: NFC, bỏ ký tự ẩn, chữ thường, «&» là «and», gọn dấu câu và khoảng trắng."""
    s = unicodedata.normalize("NFC", PC.chu_sach(x if isinstance(x, str) else "")).casefold().replace("&", " and ")
    return " ".join(re.sub(r"[.,:;]", " ", s).split())


def doc_json(p: Path) -> Dict[str, Any]:
    try:
        d = json.loads(Path(p).read_text(encoding="utf-8-sig"))  # Notepad hay thêm BOM: không phải tệp hỏng
    except (OSError, ValueError, RecursionError):
        return {}
    return d if isinstance(d, dict) else {}


def ds_dict(x: Any) -> List[Dict[str, Any]]:
    return [y for y in x if isinstance(y, dict)] if isinstance(x, list) else []


def tim_tap_chi(ds: Any, ten: Any) -> Optional[Dict[str, Any]]:
    """Tạp chí trong danh sách có tên hoặc tên viết tắt trùng `ten`."""
    def gon(t: Any) -> str:
        return ten_gon(t).removeprefix("the ")

    can = gon(ten)
    for x in ds_dict(ds):
        khac = x.get("ten_khac") if isinstance(x.get("ten_khac"), list) else []
        if can and can in {gon(t) for t in (x.get("ten"), *khac)}:
            return x
    return None


def _khoi(meta: Mapping[str, Any], khoa: str) -> Dict[str, Any]:
    gp = meta.get("gate_params")
    x = gp.get(khoa) if isinstance(gp, dict) else None
    return x if isinstance(x, dict) else {}


def ngay(x: Any) -> Optional[dt.date]:
    try:
        return dt.date.fromisoformat(x.strip()) if isinstance(x, str) else None
    except ValueError:
        return None


def _muc(ma: str, cong: str, viec: str, tt: str, ly_do: str) -> Dict[str, str]:
    return {"ma": ma, "cong": cong, "viec": viec, "trang_thai": tt, "ly_do": ly_do}


def _khai(ma: str, cong: str, viec: str, gia_tri: Any) -> Dict[str, str]:
    return _muc(ma, cong, viec, *((DAT, "đã khai") if co(gia_tri) else (CHUA_DAT, "chưa khai")))


def _chia_se(cb: Mapping[str, Any], g2: Mapping[str, Any], goi_g2: Path) -> Dict[str, str]:
    viec = "Câu cho chia sẻ dữ liệu đã khử nhận dạng"
    cs = g2.get("chia_se_du_lieu") if isinstance(g2.get("chia_se_du_lieu"), dict) else {}
    # xin miễn phiếu đồng ý thì không có phiếu để in câu hỏi: căn cứ là quyết định miễn
    if cs.get("hoi_trong_phieu") is not True or g2.get("icf_waiver_requested") is True:
        return _khai("CB-08", "G2", viec, cb.get("cau_chia_se_du_lieu"))
    # đã chọn in mà phiếu chưa có câu đó thì chưa phải là đã hỏi người tham gia
    chu = goi_g2.read_text(encoding="utf-8", errors="replace") if goi_g2.is_file() else ""
    cau = re.search(r"DÙNG LẠI DỮ LIỆU ĐÃ BỎ THÔNG TIN NHẬN DẠNG(.*?)☐ Tôi đồng ý", chu, re.DOTALL)
    if not cau:
        return _muc("CB-08", "G2", viec, CHUA_DAT, "đã chọn in câu hỏi vào phiếu, hồ sơ G2 hiện chưa có: chạy lại "
                    "run_g2_auto; phiếu đã duyệt thì phải xin Hội đồng duyệt sửa đổi")
    return _muc("CB-08", "G2", viec, *((CHUA_DAT, "câu hỏi trong phiếu còn ô chờ điền hoặc cần sửa") if "[CẦN" in cau[1]
                                       else (DAT, "phiếu đồng ý đã có câu hỏi riêng")))


def _muc_moi(out_dir: Path, study: str) -> Dict[str, str]:
    x = doc_json(Path(out_dir) / f"G0_KHOANG_TRONG_{study}.json").get("muc_novelty")
    muc = str((x if isinstance(x, dict) else {}).get("muc") or "")
    if muc not in MUC_MOI:
        tt = (CHUA_DO, "chưa có mức điểm mới đọc được ở G0")
    elif muc in MUC_MOI_THAP:
        tt = (CHUA_DAT, f"mức «{muc}» thấp so với đích quốc tế: đổi câu hỏi, đổi đích, hoặc bác sĩ quyết đi tiếp")
    else:
        tt = (DAT, f"mức «{muc}»")
    return _muc("CB-02", "G0", "Điểm mới đủ cho đích đã khai", *tt)


def _cung_nganh(khai: Any, danh_muc: Any) -> bool:
    """Ngành đề tài khai có nằm trong các ngành danh mục đã tra không."""
    k, d = ten_gon(khai), ten_gon(danh_muc)
    phan = [ten_gon(y) for y in str(danh_muc or "").split(";")]
    return d.startswith("mọi ngành") or any(p and (p in k or k in p) for p in phan)


def _loi_hang(x: Mapping[str, Any], dich: str, danh_muc: Mapping[str, Any], nay: dt.date) -> Tuple[str, str]:
    """(trạng thái, lý do) của một tạp chí; (ĐẠT, "") khi lời khai đủ và danh mục không nói ngược. Khai theo hệ khác
    hoặc ngành khác với danh mục thì danh mục không xác nhận được: CHƯA ĐO."""
    hang = str(x.get("hang") or "").strip().upper()
    if hang not in HANG_NHAN[dich]:
        return CHUA_DAT, f"hạng khai «{hang or 'trống'}», đích {dich}"
    thieu = [k for k in ("he_xep_hang", "nganh", "nguon") if not co(x.get(k))]
    if thieu:
        return CHUA_DAT, "thiếu " + ", ".join(thieu)
    nam = x.get("nam")
    so = int(nam) if (isinstance(nam, int) and not isinstance(nam, bool)) or \
        (isinstance(nam, str) and re.fullmatch(r"\d{4}", nam.strip())) else 0
    if not nay.year - 2 <= so <= nay.year:
        return CHUA_DAT, f"năm xếp hạng «{nam}» không còn dùng được"
    loai = tim_tap_chi(danh_muc.get("da_loai"), x.get("ten"))
    if loai:
        return CHUA_DAT, f"đã loại khi lập danh mục: {loai.get('ghi_chu')}"
    biet = tim_tap_chi(danh_muc.get("tap_chi"), x.get("ten"))
    if not biet:
        return DAT, ""
    if not re.search(r"scimago|sjr", ten_gon(x.get("he_xep_hang"))):
        return CHUA_DO, f"khai theo «{x['he_xep_hang']}», danh mục chỉ có SCImago"
    if not _cung_nganh(x["nganh"], biet.get("nganh")):
        ghi = f"; {biet['ghi_chu']}" if co(biet.get("ghi_chu")) else ""
        return CHUA_DO, f"khai ngành «{x['nganh']}», danh mục tra ở «{biet.get('nganh')}»{ghi}"
    if biet.get("hang") not in HANG_NHAN[dich]:
        return CHUA_DAT, f"danh mục ghi {biet.get('hang')}, không phải {dich}"
    return DAT, ""


def _kiem_tap_chi(cb: Mapping[str, Any], dich: str, danh_muc: Mapping[str, Any], cong: str,
                  nay: dt.date) -> List[Dict[str, str]]:
    ds = [x for x in ds_dict(cb.get("tap_chi")) if co(x.get("ten"))]
    goc = [ten_gon((tim_tap_chi(danh_muc.get("tap_chi"), x["ten"]) or x).get("ten")) for x in ds]
    vai = [str(x.get("vai") or "") for x in ds]
    hong = len(cb["tap_chi"]) - len(ds) if isinstance(cb.get("tap_chi"), list) else 0
    du = vai.count("chinh") == 1 and vai.count("du_phong") >= 2 and len(set(goc)) == len(goc) and not hong
    ra = [_muc("CB-04", "G1", "Một tạp chí đích chính, hai dự phòng", DAT if du else CHUA_DAT,
               f"chính {vai.count('chinh')}, dự phòng {vai.count('du_phong')}"
               + ("" if len(set(goc)) == len(goc) else ", có tên trùng")
               + (f", {hong} dòng chưa điền hoặc sai khuôn" if hong else ""))]
    viec5, viec6 = f"Hạng {dich} có hệ, năm, ngành, nguồn", "Hạng tra còn mới"
    if not ds:
        return ra + [_muc("CB-05", "G1", viec5, CHUA_DAT, "chưa khai tạp chí"),
                     _muc("CB-06", "G1", viec6, CHUA_DAT, "chưa khai tạp chí")]
    xet = [(x["ten"], *_loi_hang(x, dich, danh_muc, nay)) for x in ds]
    xau, chua = ([f"{t}: {ly}" for t, tt, ly in xet if tt == can] for can in (CHUA_DAT, CHUA_DO))
    nhac: List[str] = []
    for x in ds:
        ben = tim_tap_chi(danh_muc.get("chua_ben"), x["ten"])
        if ben:
            nhac.append(f"{x['ten']}: hạng chưa bền, {ben.get('ghi_chu')}")
        elif not tim_tap_chi(danh_muc.get("tap_chi"), x["ten"]):
            nhac.append(f"{x['ten']}: ngoài danh mục đã tra")
    if xau:
        tt = (CHUA_DAT, "; ".join(xau))
    elif not ds_dict(danh_muc.get("tap_chi")):
        tt = (CHUA_DO, "không đọc được danh mục tạp chí để đối chiếu")
    elif chua:
        tt = (CHUA_DO, "; ".join(chua))
    else:
        tt = (DAT, "; ".join([f"{len(ds)} tạp chí khai đủ", *nhac]))
    ra.append(_muc("CB-05", "G1", viec5, *tt))
    han = HAN_NOP_NGAY if CONG.index(cong) >= 9 else HAN_NGAY
    cu: List[str] = []
    for x in ds:
        n = ngay(x.get("ngay_tra"))
        tuoi = (nay - n).days if n else None
        if tuoi is None or tuoi < 0:
            cu.append(f"{x['ten']}: ngày tra không hợp lệ")
        elif tuoi > han:
            cu.append(f"{x['ten']}: tra {tuoi} ngày trước, quá hạn {han} ngày")
    ra.append(_muc("CB-06", "G1", viec6, CHUA_DAT if cu else DAT, "; ".join(cu) or f"trong {han} ngày"))
    return ra


def _nhieu(cb: Mapping[str, Any], ghi: str) -> Dict[str, str]:
    viec = "Yếu tố gây nhiễu chính và tỷ lệ hồ sơ có ghi"
    ma = SS.ma_thiet_ke_chuoi(ghi) if ghi else None
    if ma is None:
        return _muc("CB-07", "G1", viec, CHUA_DO, f"không nhận ra thiết kế «{ghi}»" if ghi else "chưa có thiết kế ở G1")
    if ma not in QUAN_SAT:
        return _muc("CB-07", "G1", viec, KHONG_AP_DUNG, f"thiết kế «{ma}» có cách kiểm sai lệch riêng ở G1 và G4")
    ds = ds_dict(cb.get("nhieu_chinh"))
    if not [x for x in ds if co(x.get("ten"))]:
        return _muc("CB-07", "G1", viec, CHUA_DAT, "chưa kê yếu tố nào")
    if [x for x in ds if not co(x.get("ten"))] or len(ds) != len(cb["nhieu_chinh"]):
        return _muc("CB-07", "G1", viec, CHUA_DAT, "có dòng chưa ghi tên yếu tố hoặc sai khuôn")
    chua = [x["ten"] for x in ds if isinstance(x.get("ti_le_ghi_pct"), bool)
            or not isinstance(x.get("ti_le_ghi_pct"), (int, float)) or not 0 <= x["ti_le_ghi_pct"] <= 100]
    if chua:
        return _muc("CB-07", "G1", viec, CHUA_DO, "chưa đo tỷ lệ ghi: " + ", ".join(chua))
    khong = [x["ten"] for x in ds if x["ti_le_ghi_pct"] == 0]
    if khong:
        return _muc("CB-07", "G1", viec, CHUA_DAT, "không hồ sơ nào ghi: " + ", ".join(khong))
    # Không đặt ngưỡng: thiếu bao nhiêu thì dừng là quyết định của bác sĩ và người làm thống kê
    return _muc("CB-07", "G1", viec, DAT, "; ".join(f"{x['ten']} {x['ti_le_ghi_pct']:g}%" for x in ds))


def _dang_ky(cb: Mapping[str, Any], g2: Mapping[str, Any], ma: Optional[str]) -> Dict[str, str]:
    """Cùng luật với G2-AUTO-11: tuyển người mới hoặc tổng quan hệ thống thì phải có mã; chỉ nghiên cứu hồi cứu mới được
    đăng ký tự nguyện hoặc ghi lý do không đăng ký."""
    tn = g2.get("dang_ky_tu_nguyen") if isinstance(g2.get("dang_ky_tu_nguyen"), dict) else {}
    hoi_cuu = str(g2.get("recruitment_mode") or "").strip().upper() == "RETROSPECTIVE_SECONDARY_DATA"
    tu_do = hoi_cuu and g2.get("registration_required") is False and ma not in ("rct", "sr_ma")
    if co_ma(g2.get("registration_id")):
        tt = (DAT, "có mã đăng ký")
    elif not tu_do:
        tt = (CHUA_DAT, "chưa có mã đăng ký; chỉ nghiên cứu hồi cứu đã khai không bắt buộc mới được ghi lý do")
    elif co(tn.get("noi_dang_ky")) and co(tn.get("thoi_diem")):
        tt = (DAT, "đã chốt đăng ký tự nguyện")
    elif co(cb.get("ly_do_khong_dang_ky")):
        tt = (DAT, "không đăng ký, có ghi lý do")
    else:
        tt = (CHUA_DAT, "chưa có mã, chưa chốt đăng ký tự nguyện, chưa ghi lý do không đăng ký")
    return _muc("CB-10", "G2", "Quyết định đăng ký nghiên cứu", *tt)


def _dich_bai(cb: Mapping[str, Any], meta: Mapping[str, Any], cong: str, danh_muc: Mapping[str, Any],
              the_le: Mapping[str, Any], nay: dt.date) -> List[Dict[str, str]]:
    """Từ G7: tạp chí ghi ở khâu bài báo phải là một trong các tạp chí đã chọn, và thể lệ của nó đã đọc tại nguồn."""
    if CONG.index(cong) < 7:
        return []
    dich = next((x for g in ("G9", "G7", "G8") if CONG.index(g) <= CONG.index(cong)
                 for x in [_khoi(meta, g).get("target_journal")] if co(x)), "")
    if not dich:
        ly = (CHUA_DAT, "chưa khai target_journal ở G7")
        return [_muc("CB-12", "G7", "Tạp chí đích của bài khớp lựa chọn ở G1", *ly),
                _muc("CB-13", "G7", "Thể lệ của tạp chí đích đã đọc tại nguồn", *ly)]

    def goc(t: Any) -> str:
        return ten_gon((tim_tap_chi(danh_muc.get("tap_chi"), t) or {"ten": t}).get("ten"))

    vai = next((str(x.get("vai") or "") for x in ds_dict(cb.get("tap_chi")) if goc(x.get("ten")) == goc(dich)), "")
    khop = (DAT, f"{dich}: {'đích chính' if vai == 'chinh' else 'dự phòng'}") if vai in ("chinh", "du_phong") else \
        (CHUA_DAT, f"«{dich}» không có trong danh sách chọn ở G1")
    ten_dm = (tim_tap_chi(danh_muc.get("tap_chi"), dich) or {"ten": dich}).get("ten")
    ho_so = tim_tap_chi(the_le.get("tap_chi"), ten_dm)
    n = ngay((ho_so or {}).get("ngay_doc"))
    if not ho_so or ho_so.get("trang_thai") != "DA_DOC":
        doc = (CHUA_DO, f"{dich}: {(ho_so or {}).get('ly_do') or 'chưa có hồ sơ thể lệ đọc đủ'}")
    elif n is None or not 0 <= (nay - n).days <= HAN_NGAY:
        doc = (CHUA_DAT, f"{dich}: thể lệ đọc quá {HAN_NGAY} ngày, đọc lại")
    else:
        doc = (DAT, f"{dich}: đọc {ho_so['ngay_doc']}")
    return [_muc("CB-12", "G7", "Tạp chí đích của bài khớp lựa chọn ở G1", *khop),
            _muc("CB-13", "G7", "Thể lệ của tạp chí đích đã đọc tại nguồn", *doc)]


def kiem(study: str, out_dir: Path, cong: str = "G4", hom_nay: Optional[dt.date] = None,
         danh_muc: Optional[Mapping[str, Any]] = None, the_le: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    if cong not in CONG:
        raise ValueError(f"cổng không hợp lệ: {cong}")
    nay = hom_nay or dt.date.today()
    danh_muc = doc_json(DANH_MUC) if danh_muc is None else danh_muc
    the_le = doc_json(THE_LE) if the_le is None else the_le
    meta = doc_json(Path(out_dir) / "study_meta.json")
    ket: Dict[str, Any] = {"study": study, "toi_cong": cong, "khong_kiem": KHONG_KIEM, "luu_y": DISCLAIMER}
    if not meta or not isinstance(meta.get("gate_params", {}), dict):
        return {**ket, "ket_luan": CHUA_DO, "muc": [], "ly_do": "không đọc được study_meta.json hoặc gate_params"}
    if "CONG_BO" not in (meta.get("gate_params") or {}):
        return {**ket, "ket_luan": KHONG_AP_DUNG, "muc": [], "ly_do": "đề tài không khai gate_params.CONG_BO"}
    cb = _khoi(meta, "CONG_BO")
    dich = unicodedata.normalize("NFC", cb["muc_tieu"]).strip().upper() if isinstance(cb.get("muc_tieu"), str) else ""
    if dich in KHONG_NHAM:
        return {**ket, "ket_luan": KHONG_AP_DUNG, "muc": [], "ly_do": "đề tài khai không nhắm tạp chí quốc tế"}
    if dich not in HANG_NHAN:
        return {**ket, "ket_luan": CHUA_DO, "muc": [],
                "ly_do": "muc_tieu của khối CONG_BO phải ghi đúng một trong ba giá trị «Q1», «Q2», «KHONG»"}
    ghi = SS.ghim_thiet_ke(meta)[0]
    vb = cb.get("van_ban_don_vi") if isinstance(cb.get("van_ban_don_vi"), dict) else {}
    thieu_vb = [ten for k, ten in VAN_BAN.items() if not co_ma(vb.get(k))]
    muc = [_khai("CB-01", "G0", "Một câu nêu bài này thêm gì", cb.get("dong_gop_moi")), _muc_moi(out_dir, study),
           _khai("CB-03", "G0", "Nhật ký dùng AI từ ngày đầu", cb.get("nhat_ky_ai")),
           *_kiem_tap_chi(cb, dich, danh_muc, cong, nay), _nhieu(cb, ghi),
           _chia_se(cb, _khoi(meta, "G2"), Path(out_dir) / f"G2_A3_ETHICS_PACKAGE_{study}.md"),
           _muc("CB-09", "G2", "Văn bản của đơn vị", CHUA_DAT if thieu_vb else DAT,
                "thiếu văn bản cho: " + ", ".join(thieu_vb) if thieu_vb else "đã khai đủ ba việc"),
           _dang_ky(cb, _khoi(meta, "G2"), SS.ma_thiet_ke_chuoi(ghi) if ghi else None),
           _muc("CB-11", "G4", "Người làm thống kê độc lập với chủ nhiệm",
                *((DAT, "đã khai") if cb.get("nguoi_thong_ke_doc_lap") is True else
                  (CHUA_DAT, "chưa xác nhận người làm thống kê không phải là chủ nhiệm"))),
           *_dich_bai(cb, meta, cong, danh_muc, the_le, nay)]
    muc = [m for m in muc if CONG.index(m["cong"]) <= CONG.index(cong)]
    tt = {m["trang_thai"] for m in muc}
    return {**ket, "muc_tieu": dich, "muc": muc,
            "ket_luan": CHUA_DAT if CHUA_DAT in tt else CHUA_DO if CHUA_DO in tt else DAT}


def _tap_chi_cua_bai(meta: Mapping[str, Any]) -> str:
    return next((str(x) for g in reversed(CONG) for x in [_khoi(meta, g).get("target_journal")] if co(x)), "")


def do_ban_en(study: str, out_dir: Path, meta: Mapping[str, Any], nay: dt.date) -> Optional[Dict[str, Any]]:
    """Đo bản tiếng Anh theo thể lệ của tạp chí đích: {dich, dat, loi, ly_do}; chưa có đích hoặc bài thì None."""
    import the_le_tap_chi as TL  # noqa: PLC0415
    import the_le_tap_chi_quoc_te as TQ  # noqa: PLC0415

    dich, bai = _tap_chi_cua_bai(meta), Path(out_dir) / f"G7_A8_MANUSCRIPT_EN_{study}.md"
    if not dich or not bai.is_file():
        return None
    loai = str(TL.ban_nop(Path(out_dir)).get("loai_bai") or "") or TL.loai_bai(*TL._thiet_ke(Path(out_dir)))
    if loai not in TQ.LOAI:
        ly = f"chưa có số đo cho loại bài {TL.TEN_LOAI.get(loai, loai)}"
        return {"dich": dich, "dat": False, "loi": [], "ly_do": ly}
    biet = tim_tap_chi(doc_json(DANH_MUC).get("tap_chi"), dich) or {"ten": dich}
    kq = TQ.do_theo(tim_tap_chi(doc_json(THE_LE).get("tap_chi"), biet.get("ten")), bai.read_text(encoding="utf-8-sig"),
                    loai, nay)
    return {"dich": dich, "dat": kq["ket_luan"] == TQ.DAT_PHAN_DO, "loi": list(kq["loi"]),
            "ly_do": str(kq.get("ly_do") or "")}


def _nhac_ban_en(study: str, out_dir: Path, meta: Mapping[str, Any], nay: dt.date) -> List[str]:
    """Từ G7: đo bản tiếng Anh theo thể lệ của tạp chí đích, khi đã có cả hai."""
    kq = do_ban_en(study, out_dir, meta, nay)
    if kq is None:
        return []
    dau = f"Bản tiếng Anh so với thể lệ «{kq['dich']}»"
    if kq["dat"]:
        return [f"{dau}: phần máy đo được đều đúng; bảng kiểm và bản khai vẫn do người kiểm"]
    ly = "; ".join(kq["loi"][:4]) + (f"; và {len(kq['loi']) - 4} chỗ nữa" if len(kq["loi"]) > 4 else "")
    return [f"{dau}: {ly or 'chưa đo được, ' + kq['ly_do']}"]


def _hoi_dich(cong: str, lenh: Callable[[Sequence[str]], str]) -> List[str]:
    vi = {"G0": "nên chọn từ bây giờ, vì thiết kế, đăng ký và phiếu đồng ý khó sửa về sau",
          "G1": "nên chọn từ bây giờ, vì thiết kế, đăng ký và phiếu đồng ý khó sửa về sau",
          "G2": "nên chọn trước khi trình Hội đồng, vì đăng ký và phiếu đồng ý khó sửa về sau"}.get(
        cong, "còn kịp trước khi khoá kế hoạch phân tích; thiết kế và phiếu đồng ý đã chốt thì chọn tạp chí hợp với nó")
    return [f"Đích công bố chưa chọn — {vi}. Hỏi bác sĩ: nhắm Q1, Q2, hay không nhắm tạp chí quốc tế?",
            "agent nop-bai-phan-hoi ghi hộ, không tự chọn thay bác sĩ: study_meta.json → gate_params.CONG_BO.muc_tieu, "
            'đúng một trong ba giá trị "Q1", "Q2", "KHONG" (KHONG = không nhắm, thôi nhắc)',
            "khuôn đủ các ô: " + lenh(["lo_trinh_cong_bo.py", "--mau"]),
            "danh mục tạp chí: " + lenh(["lo_trinh_cong_bo.py", "--tap-chi"])]


def loi_nhac(study: str, out_dir: Path, cong: str, hom_nay: Optional[dt.date] = None,
             lenh: Callable[[Sequence[str]], str] = lambda x: "python3 tools/" + " ".join(x)) -> List[str]:
    """Phần nhắc cho chuỗi G0–G10, in dưới việc kế tiếp (30/12/2026, bác sĩ: «Nối vào các cổng»). [] là không có gì để
    nhắc. Chỉ là chữ: không đổi việc kế tiếp, không giữ cổng nào. Chưa chọn đích thì chỉ hỏi tới G4 (sau đó thiết kế,
    đạo đức, kế hoạch phân tích đã chốt) và không hỏi đề tài đã chọn tạp chí cho bài."""
    tep = Path(out_dir) / "study_meta.json"
    if not tep.is_file():
        return []
    kq, meta = kiem(study, out_dir, cong, hom_nay), doc_json(tep)
    if kq["ket_luan"] == KHONG_AP_DUNG and _khoi(meta, "CONG_BO"):  # đã khai "KHONG"
        return []
    if meta and isinstance(meta.get("gate_params", {}), dict) and not co(_khoi(meta, "CONG_BO").get("muc_tieu")):
        som = CONG.index(cong) <= CONG.index("G4") and not _tap_chi_cua_bai(meta)
        return _hoi_dich(cong, lenh) if som else []
    if not kq["muc"]:
        return [f"Lộ trình công bố chưa đo được: {kq.get('ly_do')}"]
    chua_chon = "chưa khai tạp chí"  # CB-04 đã nêu; hạng của tạp chí chưa chọn thì không nhắc thêm
    con = [m for m in kq["muc"] if m["trang_thai"] in (CHUA_DAT, CHUA_DO) and m["ly_do"] != chua_chon]
    con.sort(key=lambda m: -CONG.index(m["cong"]))  # việc gần cổng đang mở nhất đứng đầu: cắt bớt thì nó vẫn còn
    dau = f"Lộ trình công bố {kq['muc_tieu']}, tính tới {cong}"
    if con:
        ra = [f"{dau}: còn {len(con)} việc",
              *[f"{m['ma']} ({m['cong']}) {m['viec']}: {'chưa đo được, ' if m['trang_thai'] == CHUA_DO else ''}"
                f"{m['ly_do']}" for m in con[:TRAN_NHAC]],
              (f"và {len(con) - TRAN_NHAC} việc nữa; " if len(con) > TRAN_NHAC else "")
              + "xem đủ: " + lenh(["lo_trinh_cong_bo.py", "--study", study, "--gate", cong])]
    else:
        ra = [f"{dau}: đã khai đủ; máy không xét lời khai đúng hay sai"]
    if CONG.index(cong) < 7:
        return ra
    try:
        return ra + _nhac_ban_en(study, out_dir, meta, hom_nay or dt.date.today())
    except (OSError, ValueError) as exc:
        return [*ra, f"Bản tiếng Anh: chưa đo được, không đọc được tệp ({type(exc).__name__})"]


def in_bao_cao(kq: Mapping[str, Any]) -> str:
    dau = {DAT: "🟢", CHUA_DAT: "🔴", CHUA_DO: "⚪", KHONG_AP_DUNG: "—"}
    dong = [f"{dau[kq['ket_luan']]} Lộ trình công bố {kq.get('muc_tieu', '')} — {kq['study']}, tới {kq['toi_cong']}: "
            f"{kq['ket_luan']}" + (f" ({kq['ly_do']})" if kq.get("ly_do") else "")]
    dong += [f"  {dau[m['trang_thai']]} {m['ma']} {m['cong']} {m['viec']}: {m['ly_do']}" for m in kq["muc"]]
    return "\n".join([*dong, kq["khong_kiem"], kq["luu_y"]])


def in_tap_chi(danh_muc: Mapping[str, Any], linh_vuc: str = "", hom_nay: Optional[dt.date] = None,
               hang: str = "") -> str:
    n = ngay(danh_muc.get("ngay_tra"))
    tuoi = ((hom_nay or dt.date.today()) - n).days if n else None
    dong = [f"{danh_muc.get('he_xep_hang')}, tra {danh_muc.get('ngay_tra')}, {danh_muc.get('trang_thai')}"]
    if tuoi is None or not 0 <= tuoi <= HAN_NGAY:
        dong.append(f"⚠ Danh mục quá {HAN_NGAY} ngày hoặc không rõ ngày: tra lại hạng trước khi dùng.")
    dong += [f"  {x.get('hang')} | {x.get('linh_vuc')} | {x.get('ten')} | SJR {x.get('sjr_2025')} | {x.get('nganh')} | "
             f"{x.get('phi_niem_yet')}" + (f" | {x['ghi_chu']}" if x.get("ghi_chu") else "")
             for x in ds_dict(danh_muc.get("tap_chi"))
             if ten_gon(linh_vuc) in ten_gon(x.get("linh_vuc")) and hang in ("", x.get("hang"))]
    return "\n".join([*dong, DISCLAIMER])


def main(argv: Optional[Sequence[str]] = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description="Kiểm đề tài theo lộ trình công bố quốc tế (tư vấn, chỉ đọc).")
    ap.add_argument("--study", default="")
    ap.add_argument("--gate", default="G4", choices=CONG)
    ap.add_argument("--exports", type=Path, default=BASE / "exports")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--mau", action="store_true")
    ap.add_argument("--tap-chi", action="store_true")
    ap.add_argument("--linh-vuc", default="")
    ap.add_argument("--hang", default="", choices=("", *HANG_NHAN))
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 3 if exc.code else 0
    if a.mau:
        print(json.dumps(MAU, ensure_ascii=False, indent=2))
        return 0
    if a.tap_chi:
        dm = doc_json(DANH_MUC)
        print(in_tap_chi(dm, a.linh_vuc, hang=a.hang) if dm else "không đọc được danh mục tạp chí")
        return 0 if dm else 2
    if not re.fullmatch(r"[^/\\]+", a.study) or a.study in (".", "..") or not (a.exports / a.study).is_dir():
        print("cần --study là mã một thư mục đề tài có thật", file=sys.stderr)
        return 3
    kq = kiem(a.study, a.exports / a.study, a.gate)
    print(json.dumps(kq, ensure_ascii=False, indent=2) if a.json else in_bao_cao(kq))
    return {DAT: 0, KHONG_AP_DUNG: 0, CHUA_DAT: 1, CHUA_DO: 2}[kq["ket_luan"]]


if __name__ == "__main__":
    sys.exit(main())
