# -*- coding: utf-8 -*-
"""Định nghĩa thay thế của phơi nhiễm/kết cục — khai ở G3, chép vào SAP §9 (G4), chạy ở G6 (22/11/2026).

VÌ SAO: khuôn SAP §9 cũ in «Định nghĩa thay thế của phơi nhiễm/kết cục, khai trước khi xem dữ liệu» rồi không nói định
nghĩa nào — 19/20 đề tài giả lập để phân tích độ nhạy này «chưa tự động». Một phân tích độ nhạy chỉ có nghĩa khi định
nghĩa thay thế được chốt TRƯỚC khi xem dữ liệu và có căn cứ (ngưỡng thay thế của hướng dẫn/chuẩn, thang đo gốc của biến
nhị phân suy từ phép đo — Altman & Royston 2006, BMJ, PMID 16675816 —, dạng hàm của yếu tố dự báo liên tục — Royston,
Altman & Sauerbrei 2006, Stat Med, PMID 16217841).

NGUỒN SỰ THẬT: ma trận mục tiêu–biến của G3 (`_ma-tran-muc-tieu-bien.csv`). Mỗi định nghĩa thay thế là MỘT dòng:
  vai_tro = `dinh_nghia_thay_the` · bien = biến mang định nghĩa thay thế (trường nhập hoặc trường tính calc của bộ
  biến) · khai_niem = TRÙNG khái niệm của dòng biến được thay (kết cục chính / phơi nhiễm / yếu tố dự báo) · kieu = kiểu
  của biến thay thế · cong_cu = định nghĩa + căn cứ (PMID/hướng dẫn) · phan_tich_sap = «SAP §9 …».
Khái niệm không khớp dòng nào ⇒ DỪNG, không đoán (24/12/2026): cổng G3 báo lỗi MT-16, `tu_dong_ma_tran` ném
`KhaiNiemLac`. Trước đó máy lấy kết cục chính làm mặc định: một định nghĩa thay thế của PHƠI NHIỄM gõ lệch khái niệm bị
đem làm KẾT CỤC, SAP §9 và G6 vẫn ghi «đã chạy» trên một mô hình không ai định trước.

- G4 (`run_g4_auto`): `dong_sap(ds)` thay dòng chung của §9 bằng từng định nghĩa CỤ THỂ (biến, định nghĩa, căn cứ).
- G6: `phan_tich_g6(ds, ts_chinh, loai)` dựng mục đặc tả: cùng mô hình phân tích chính, chỉ thay biến — kết cục nhị
  phân thay thế giữ họ mô hình chính; thay bằng biến liên tục ⇒ hồi quy tuyến tính; phơi nhiễm liên tục ⇒ hiệu ứng trên
  mỗi 1 độ lệch chuẩn (`don_vi_phoi_nhiem` = "1SD", tính trên quần thể phân tích lúc chạy); chỉ số xét nghiệm thay thế
  nhị phân ⇒ độ nhạy/độ đặc hiệu tại giá trị 1; yếu tố dự báo thay thế ⇒ thay trong danh sách biến dự báo.
Không bịa ngưỡng: ngưỡng và căn cứ do người soạn bộ biến G3 khai; mô-đun chỉ chép và ánh xạ. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

VAI_TRO = "dinh_nghia_thay_the"
#: vai trò của dòng được thay, theo thứ tự ưu tiên khi khái niệm trùng nhiều dòng
_VAI_DICH = ("ket_cuc_chinh", "phoi_nhiem", "yeu_to", "hiep_bien")
_NHAN_VAI = {"ket_cuc_chinh": "kết cục chính", "phoi_nhiem": "phơi nhiễm", "yeu_to": "yếu tố dự báo",
             "hiep_bien": "hiệp biến"}
#: chữ neo chung của mọi dòng §9 mô-đun sinh — đặc tả G6 neo vào đoạn có tên biến (duy nhất trong SAP)
NEO = "Định nghĩa thay thế của"
DONG_CHUNG = "- Định nghĩa thay thế của phơi nhiễm/kết cục, khai trước khi xem dữ liệu  "
#: 05/12/2026 — §9 khi ma trận G3 CÓ MẶT mà không khai định nghĩa thay thế nào: dòng THƯỜNG (không gạch đầu dòng ⇒
#: `hop_dong_sap.muc_sap_bat_buoc` — chỉ đọc gạch đầu dòng của §9 — không đòi đặc tả G6 phủ một phân tích không có)
DONG_KHONG_CO = ("Không có phân tích độ nhạy theo định nghĩa thay thế: bộ biến G3 (ma trận mục tiêu–biến) không khai "
                 "định nghĩa thay thế nào cho phơi nhiễm hay kết cục  ")
LIEN_TUC = ("lien_tuc", "dem")
#: phân tích đặc thù có cột `outcome` mà kiểu kết cục do CHÍNH loại quy định (không có tham số `outcome_type`):
#: chuỗi thời gian ngắt quãng — giá trị tổng hợp liên tục mỗi thời điểm; dự báo — biến cố nhị phân
DAC_THU_KET_CUC_LIEN_TUC = frozenset({"chuoi_thoi_gian"})


def _chuan(s: Any) -> str:
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415 — một hàm bỏ dấu cho mọi so khớp khái niệm

    return MT.bo_dau(s)


class KhaiNiemLac(ValueError):
    """Định nghĩa thay thế mang khái niệm không trùng dòng nào được thay — máy không biết thay cho biến nào."""


def ghep(dong: Optional[Iterable[Mapping[str, Any]]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Ghép mỗi định nghĩa thay thế với dòng được thay theo khái niệm (bỏ dấu, chữ thường, trùng NGUYÊN khái niệm).

    Trả (định nghĩa đã ghép, dòng LẠC): dòng lạc = khái niệm không trùng dòng nào ở vai `_VAI_DICH`. MỘT chỗ ghép cho
    MT-16 (G3), SAP §9 (G4) và đặc tả G6. Không ghép mờ, không gán mặc định."""
    dong = [dict(r) for r in (dong or [])]
    chinh = [r for r in dong if r.get("vai_tro") in _VAI_DICH and str(r.get("bien") or "").strip()]
    ra: List[Dict[str, Any]] = []
    lac: List[Dict[str, Any]] = []
    for r in dong:
        if r.get("vai_tro") != VAI_TRO or not str(r.get("bien") or "").strip():
            continue
        kn = _chuan(r.get("khai_niem"))
        dich = None
        for vai in _VAI_DICH:
            dich = next((x for x in chinh if x.get("vai_tro") == vai and _chuan(x.get("khai_niem")) == kn), None)
            if dich:
                break
        if not dich:
            lac.append(r)
            continue
        ra.append({"bien": str(r["bien"]).strip(), "kieu": str(r.get("kieu") or "").strip(),
                   "dinh_nghia": str(r.get("cong_cu") or "").strip(), "khai_niem": str(r.get("khai_niem") or ""),
                   "thay": str(dich["bien"]).strip(), "vai_thay": dich["vai_tro"]})
    return ra, lac


def loi_lac(dong: Optional[Iterable[Mapping[str, Any]]]) -> List[str]:
    """Câu lỗi cho từng định nghĩa thay thế lạc khái niệm: biến nào, đang ghi gì, chép khái niệm nào vào (gợi ý dòng gần
    nghĩa trước). Chỉ GỢI Ý — không tự ghép."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    dong = [dict(r) for r in (dong or [])]
    lac = ghep(dong)[1]
    ra = []
    for r in lac:
        kn = str(r.get("khai_niem") or "").strip()
        dau = f"định nghĩa thay thế «{str(r['bien']).strip()}» ghi khái niệm «{kn}»"
        thieu_bien = next((x for x in dong if x.get("vai_tro") in _VAI_DICH and kn
                           and _chuan(x.get("khai_niem")) == _chuan(kn)), None)
        if thieu_bien:
            ra.append(f"{dau} — dòng được thay ({_NHAN_VAI[thieu_bien['vai_tro']]}) chưa ghi tên biến")
            continue
        khac = next((x for x in dong if x.get("vai_tro") not in (*_VAI_DICH, VAI_TRO)
                     and kn and _chuan(x.get("khai_niem")) == _chuan(kn)), None)
        if khac:
            ra.append(f"{dau} — trùng biến «{khac.get('bien')}» ở vai «{khac.get('vai_tro')}», vai này chưa có phân "
                      "tích thay thế tự động (chỉ có: " + ", ".join(_NHAN_VAI.values()) + ")")
            continue
        co: Dict[str, str] = {}
        for x in dong:
            if x.get("vai_tro") in _VAI_DICH and str(x.get("khai_niem") or "").strip():
                co.setdefault(str(x["khai_niem"]).strip(), f"«{str(x['khai_niem']).strip()}» "
                                                          f"({_NHAN_VAI[x['vai_tro']]} «{x.get('bien')}»)")
        gan = [v for k, v in co.items() if MT.khop_khai_niem(kn, k) or MT.khop_khai_niem(k, kn)]
        goi_y = ("gần nhất: " + "; ".join(gan)) if gan else ("đang có: " + "; ".join(co.values())) if co else \
            "ma trận chưa có dòng nào để thay"
        ra.append(f"{dau} — không trùng dòng nào nên không biết thay cho biến nào; chép NGUYÊN VĂN khai_niem của dòng "
                  f"được thay ({goi_y})")
    return ra


def tu_dong_ma_tran(dong: Optional[Iterable[Mapping[str, Any]]]) -> List[Dict[str, Any]]:
    """Danh sách định nghĩa thay thế từ các dòng ma trận: {bien, kieu, dinh_nghia, khai_niem, thay, vai_thay}.
    Có dòng lạc khái niệm ⇒ ném `KhaiNiemLac` (không gán cho kết cục chính, cũng không lẳng lặng bỏ dòng)."""
    dong = [dict(r) for r in (dong or [])]
    ra, lac = ghep(dong)
    if lac:
        raise KhaiNiemLac("MT-16: " + " · ".join(loi_lac(dong)) + ". Sửa ma trận G3 (_ma-tran-muc-tieu-bien.csv) rồi "
                          "chạy lại.")
    return ra


def doc(out_dir) -> List[Dict[str, Any]]:
    """Định nghĩa thay thế của đề tài (ma trận G3); ma trận vắng/lỗi cấu trúc ⇒ []; lạc khái niệm ⇒ `KhaiNiemLac`."""
    from pathlib import Path  # noqa: PLC0415

    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    dong, loi = MT.doc_ma_tran(Path(out_dir))
    return [] if loi else tu_dong_ma_tran(dong)


def dong_sap(ds: List[Dict[str, Any]]) -> List[str]:
    """Các dòng §9 thay dòng chung — mỗi định nghĩa một dòng, nêu biến thay, biến được thay, định nghĩa và căn cứ."""
    ra = []
    for d in ds:
        nhan = _NHAN_VAI.get(d["vai_thay"], d["vai_thay"])
        ra.append(f"- {NEO} {nhan} `{d['thay']}`: `{d['bien']}` — {d['dinh_nghia'] or d['khai_niem']}; cùng mô hình "
                  "phân tích chính, chỉ thay biến (khai ở bộ biến G3, trước khi xem dữ liệu)  ")
    return ra


def thay_dong_chung(sap: str, ds: List[Dict[str, Any]], co_ma_tran: bool = False) -> str:
    """Thay dòng chung của §9 bằng các định nghĩa cụ thể. Không có định nghĩa nào: ma trận G3 VẮNG/chưa đạt ⇒ giữ
    nguyên SAP (dòng chung nhắc người soạn khai ở G3); ma trận CÓ MẶT mà không khai dòng nào (`co_ma_tran`) ⇒ thay bằng
    dòng thường `DONG_KHONG_CO`.

    VÌ SAO (05/12/2026 — G6-AUTO-13 «chạy trọn SAP», bác sĩ duyệt phương án (b), bắt ở giả lập đối chứng công khai):
    dòng chung là lời hứa một phân tích độ nhạy KHÔNG có nội dung — đặc tả G6 chỉ ghi được «chờ làm tay» nên cổng G6
    không bao giờ xong, còn nếu thống kê viên tự chọn một định nghĩa sau khi xem dữ liệu thì đó là phân tích hậu nghiệm.
    Nguồn sự thật là ma trận G3: không khai ⇒ SAP nói rõ không có."""
    if DONG_CHUNG.strip() not in sap or not (ds or co_ma_tran):
        return sap
    moi = "\n".join(dong_sap(ds)) if ds else DONG_KHONG_CO
    return re.sub(r"^" + re.escape(DONG_CHUNG.strip()) + r"[ \t]*$", lambda _m: moi, sap, count=1, flags=re.M)


def neo_cua(d: Mapping[str, Any]) -> str:
    """Neo đặc tả của một định nghĩa — đoạn chứa tên hai biến (duy nhất trong SAP)."""
    return f"`{d['thay']}`: `{d['bien']}`"


def phan_tich_g6(ds: List[Dict[str, Any]], ts_chinh: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Mục đặc tả G6 (vai do_nhay, sap_muc §9) của từng định nghĩa thay thế: tham số = tham số phân tích chính, thay
    đúng một biến. Trả [] khi không ánh xạ được (vai được thay không có trong phân tích chính)."""
    ra = []
    for d in ds:
        ts = {k: (list(v) if isinstance(v, list) else v) for k, v in ts_chinh.items()}
        lt = d["kieu"] in LIEN_TUC
        dac_thu = ts.get("loai_dac_thu")
        if dac_thu == "chan_doan" and ts.get("chi_so") == d["thay"]:
            ts["chi_so"] = d["bien"]
            if not lt:
                ts["nguong"] = 1  # chỉ số thay thế nhị phân: dương tính = 1
        elif dac_thu == "du_bao" and d["thay"] in (ts.get("covariates") or []):
            ts["covariates"] = [d["bien"] if c == d["thay"] else c for c in ts["covariates"]]
            if d["thay"] in (ts.get("kiem_phi_tuyen") or []):  # 24/12/2026: biến nhị phân không có gì để uốn
                ts["kiem_phi_tuyen"] = [d["bien"] if c == d["thay"] else c for c in ts["kiem_phi_tuyen"]
                                        if lt or c != d["thay"]]
            ts.pop("hieu_nang_theo", None)  # 25/12/2026: hiệu năng theo phân nhóm là của mô hình CHÍNH (SAP §7)
        elif d["vai_thay"] == "ket_cuc_chinh" and ts.get("outcome") == d["thay"] and dac_thu:
            # 04/12/2026 (kịch bản trọn vòng ITS): trước bản vá mọi kết cục liên tục được gắn `outcome_type` — tham số
            # của run_stats_analysis mà phân tích đặc thù không nhận ⇒ chay_sap_g6 TỪ CHỐI cả bộ đặc tả, G6 không có
            # số. Phân tích đặc thù chỉ thay được kết cục CÙNG KIỂU loại đó quy định; khác kiểu ⇒ không tự động.
            if lt != (dac_thu in DAC_THU_KET_CUC_LIEN_TUC):
                continue
            ts["outcome"] = d["bien"]
        elif d["vai_thay"] == "ket_cuc_chinh" and ts.get("outcome") == d["thay"]:
            ts["outcome"] = d["bien"]
            if lt:
                ts["outcome_type"] = "continuous"
        elif d["vai_thay"] == "ket_cuc_chinh" and d["thay"] in (ts.get("ty_le") or []):
            ts["ty_le"] = [d["bien"] if c == d["thay"] else c for c in ts["ty_le"]]
        elif d["vai_thay"] == "phoi_nhiem" and ts.get("group") == d["thay"]:
            ts["group"] = d["bien"]
            if lt:
                ts["don_vi_phoi_nhiem"] = "1SD"
        else:
            continue
        ra.append({"id": f"DN_dinh_nghia_{d['bien']}"[:60], "vai": "do_nhay", "sap_muc": "§9", "sap_neo": neo_cua(d),
                   "mo_ta": f"Định nghĩa thay thế: {d['bien']} thay {d['thay']} — {d['dinh_nghia'] or d['khai_niem']}",
                   "tham_so": ts})
    return ra


# ─────────────────────────── phân tích theo đề cương (per-protocol) của RCT ───────────────────────────
#: Neo của dòng §9 — trùng cụm chữ thống kê viên quen ghi, nên mục đặc tả cũ «Phân tích theo đề cương (per-protocol)»
#: vẫn neo được.
NEO_THEO_DE_CUONG = "Phân tích theo đề cương (per-protocol)"


def tuan_thu_tu_dong_ma_tran(dong: Optional[Iterable[Mapping[str, Any]]]) -> Optional[Dict[str, str]]:
    """Biến tuân thủ đề cương (vai_tro `tuan_thu_de_cuong`, mã 1 = tuân thủ) + định nghĩa ở cột cong_cu; vắng ⇒ None."""
    for r in dong or []:
        if r.get("vai_tro") == "tuan_thu_de_cuong" and str(r.get("bien") or "").strip():
            return {"bien": str(r["bien"]).strip(), "dinh_nghia": str(r.get("cong_cu") or "").strip()}
    return None


def chen_theo_de_cuong(sap: str, tt: Optional[Mapping[str, str]], gia_thuyet: str = "superiority",
                       chinh: str = "phân tích ITT") -> str:
    """Chèn dòng phân tích theo đề cương vào ĐẦU §9 (RCT có biến tuân thủ). Đã có neo ⇒ giữ nguyên.

    22/11/2026: câu kết luận theo KHUNG GIẢ THUYẾT đã chốt (G3 `hypothesis_type`) — thử nghiệm không kém hơn/tương
    đương: kết luận phải vững ở cả ITT lẫn theo đề cương (CONSORT mở rộng NI, Piaggio 2012); thử nghiệm vượt trội: phân
    tích theo đề cương là phân tích độ nhạy, kết luận chính theo ITT. Trước đó mọi RCT đều nhận câu của thử nghiệm
    không kém hơn ⇒ đề cương thử nghiệm vượt trội tự nhận là thử nghiệm không kém hơn (sai khung, K17 áp nhầm phần mở
    rộng NI).

    11/12/2026 (YC-06): `chinh` là tên phân tích chính trong câu kết luận — biến thể không có nhóm phân bổ (loạt
    N-of-1) khai quần thể phân tích chính riêng ở §4 nên không gọi là «ITT»."""
    if not tt or NEO_THEO_DE_CUONG.casefold() in sap.casefold():
        return sap
    m = re.search(r"^### §9[^\n]*\n\n?", sap, flags=re.M)
    if not m:
        return sap
    khung = str(gia_thuyet or "").strip().lower()
    if khung in ("non_inferiority", "equivalence"):
        ket = ("kết luận " + ("không kém hơn" if khung == "non_inferiority" else "tương đương")
               + " phải vững ở cả ITT lẫn theo đề cương")
    else:
        ket = f"là phân tích độ nhạy — kết luận chính theo {chinh}"
    dong = (f"- {NEO_THEO_DE_CUONG}: chỉ người có `{tt['bien']}` = 1 — {tt['dinh_nghia']}; cùng mô hình phân tích "
            f"chính; {ket}  \n")
    return sap[:m.end()] + dong + sap[m.end():]


def phan_tich_theo_de_cuong(tt: Mapping[str, str], ts_chinh: Mapping[str, Any]) -> Dict[str, Any]:
    """Mục đặc tả G6: tham số phân tích chính, quần thể thêm điều kiện `<biến tuân thủ> == 1`."""
    ts = {k: (list(v) if isinstance(v, list) else v) for k, v in ts_chinh.items()}
    dk = f"{tt['bien']} == 1"
    ts["loc"] = f"{ts['loc']} and {dk}" if ts.get("loc") else dk
    return {"id": "DN_theo_de_cuong", "vai": "do_nhay", "sap_muc": "§9", "sap_neo": NEO_THEO_DE_CUONG,
            "mo_ta": f"Phân tích theo đề cương: chỉ người có {tt['bien']} = 1", "tham_so": ts}
