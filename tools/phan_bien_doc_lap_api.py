#!/usr/bin/env python3
"""Phản biện ĐỘC LẬP bản thảo trước nộp (cổng G8) bằng Claude API — viết bản nhận xét đúng khuôn binh-duyet.md.

VÌ SAO (13/12/2026, bác sĩ: «phản biện độc lập sẽ dùng API Claude»): cổng G8 đòi một bản nhận xét phản biện độc lập
(G8-HUMAN-01) trước khi nộp. Bác sĩ kiêm mọi vai nên không có người phản biện thứ hai; nay người phản biện là các lượt
Claude API có nguồn gốc kiểm được, còn CHỮ KÝ G8 vẫn là của người (khoá vai phản biện, reviewer_ref
«phan-bien-api:<mã lượt>»).

MỘT VÒNG:
 1. Đọc bản thảo G7 (`G7_A8_MANUSCRIPT_<mã>.md`); sàng mẫu định danh người bệnh (SĐT, CCCD) — có ⇒ DỪNG, không gửi.
 2. HAI người phản biện API độc lập (mặc định Opus 5.5 và Sonnet 5.5 — khác model để bớt thiên lệch cùng nguồn), mỗi
    người đọc TRỌN bản thảo (đánh số dòng) theo ba lăng kính của binh-duyet.md, không thấy nhận xét của người kia.
 3. MÁY kiểm từng phát hiện: «trích» phải có NGUYÊN VĂN trong bản thảo — không có thì gạt sang «không xác minh được»,
    không bao giờ trình như lỗi.
 4. MỘT lượt THẨM TRA (mặc định Opus 5.5, ngữ cảnh mới, hoài nghi) giữ/loại/hạ mức/đánh dấu trùng từng phát hiện; thẩm
    tra lỗi ⇒ giữ hết (an toàn) và ghi lỗi vào nguồn gốc (cổng sẽ đòi chạy lại).
 5. MÁY tổng hợp TẤT ĐỊNH: khuyến nghị = mức NGHIÊM NHẤT trong hai người phản biện (người nào mọi lỗi nghiêm trọng đều
    bị thẩm tra loại/hạ thì hạ về «sửa nhỏ»), và không nhẹ hơn «sửa lớn» khi còn lỗi nghiêm trọng; «sẵn sàng nộp» chỉ
    khi khuyến nghị chấp nhận/sửa nhỏ VÀ 0 lỗi nghiêm trọng.
 6. Ghi `G8_PEER_REVIEW_REPORT_<mã>.md` + `G8_PEER_REVIEW_PROVENANCE_<mã>.json` (hiện hành) và bản lưu từng vòng ở
    `exports/<mã>/phan_bien_api/VONG_<n>_<lúc>/` (kèm JSON thô của từng lượt gọi).
VÒNG SAU: lỗi nghiêm trọng + góp ý vòng trước được đưa vào lời nhắn; mỗi người phản biện báo từng mục đã xử lý chưa và
nêu lại mục chưa xử lý như phát hiện mới (phải trích nguyên văn chỗ còn lỗi).

Ranh giới: không ký G8, không sửa bản thảo, không ghi sổ cái hay gate_params. Không ghi đè bản nhận xét do NGƯỜI viết
(không có dòng dấu hiệu) — mã 3. CHẠY KHÔ mặc định (ước chi phí); `--goi-api` mới gọi (tính phí — bác sĩ duyệt chi trong
chat). Sau khi ghi: sinh lại A9 (`run_g8_auto.py`) để chữ ký G8 ràng buộc bản nhận xét (G8-AUTO-12b), rồi người ký
`approve_gate.py --gate G8 --reviewer-ref phan-bien-api:<mã lượt>`.

Mã thoát: 0 «sẵn sàng nộp» · 1 «cần sửa thêm» · 2 không gọi được API / kết quả hỏng · 3 tham số sai, PII, bản người
viết.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO, REPO / "tools"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import api_claude_nc as API  # noqa: E402
import nguon_goc_phan_bien as NG  # noqa: E402

MODEL_A_MAC_DINH = "claude-opus-5-5"
MODEL_B_MAC_DINH = "claude-sonnet-5-5"
MODEL_THAM_TRA_MAC_DINH = "claude-opus-5-5"
MAX_TOKENS_PHAN_BIEN = 16000
# 14/12/2026 — lượt API thật đầu tiên (bác sĩ duyệt chi) trên bản thảo giả lập: 57 phát hiện trong MỘT lời gọi thẩm tra,
# max_tokens=8000 ⇒ câu trả lời bị CẮT CỤT (KetQuaHong), thẩm tra LỖI, cổng G8 đòi chạy lại. Nâng trần một lời gọi không
# đủ: SDK chỉ cho gọi không-stream khi max_tokens ≤ ~21.333, và số phát hiện tối đa là 2 × (15 + 25) = 80. Nay thẩm tra
# chia LÔ cố định `KICH_LO_THAM_TRA` phát hiện, mỗi lô cùng trần với người phản biện; lô sau kèm danh sách rút gọn
# (id · người · vấn đề) của các id nhỏ hơn để vẫn ghi được `trung_voi`.
MAX_TOKENS_THAM_TRA = 16000
KICH_LO_THAM_TRA = 15
SO_PHAT_HIEN_UOC = 60  # ước chạy khô (đo thật 14/12/2026: 57 phát hiện) — số thật chỉ biết sau hai người phản biện
TRAN_TOKEN_VAO = 180_000
TOI_DA_NGHIEM_TRONG = 15
TOI_DA_NHO = 25
TOI_DA_CAU_HOI = 10
QUYET_DINH_CHU_NHIEM = "«phản biện độc lập sẽ dùng API Claude» (bác sĩ chủ nhiệm, 13/12/2026)"

MUC_KN = ("chap_nhan", "sua_nho", "sua_lon", "tu_choi")  # nhẹ → nặng
TEN_KN = {"chap_nhan": "Chấp nhận", "sua_nho": "Sửa nhỏ", "sua_lon": "Sửa lớn", "tu_choi": "Từ chối"}
LANG_KINH = ("phuong_phap", "thong_ke", "liem_chinh")
TEN_LK = {"phuong_phap": "Phương pháp", "thong_ke": "Thống kê", "liem_chinh": "Liêm chính"}
DANH_GIA_LK = ("dat", "loi_nho", "loi_nghiem_trong")

HE_THONG_PHAN_BIEN = (
    "Bạn là NGƯỜI PHẢN BIỆN ĐỘC LẬP (peer reviewer) của một bản thảo nghiên cứu y khoa trước khi nộp tạp chí có bình "
    "duyệt. Đọc TRỌN bản thảo (đánh số dòng «n| …») như một phản biện khó tính nhưng công tâm, theo ba lăng kính:\n"
    "- phuong_phap: thiết kế phù hợp câu hỏi; chọn mẫu; kiểm soát sai lệch và nhiễu; đo lường kết cục; đạo đức; tính "
    "hợp lệ trong và ngoài;\n"
    "- thong_ke: phương pháp phân tích khớp mục tiêu và loại biến; giả định; xử lý dữ liệu thiếu; ước lượng kèm khoảng "
    "tin cậy 95%; số liệu giữa Tóm tắt – Kết quả – Bảng khớp nhau; không diễn giải quá mức (giá trị p, quan hệ nhân "
    "quả);\n"
    "- liem_chinh: tuân thủ chuẩn báo cáo {chuan}; kết cục chính khớp đăng ký/kế hoạch phân tích; trích dẫn không nói "
    "quá nguồn; khai báo đạo đức, xung đột lợi ích, tài trợ, chia sẻ dữ liệu, dùng AI; nêu đủ hạn chế.\n"
    "LỖI NGHIÊM TRỌNG = phải sửa trước khi nộp (sai phương pháp/thống kê làm lệch kết luận, mâu thuẫn số liệu, kết "
    "luận vượt dữ liệu, thiếu mục bắt buộc của chuẩn báo cáo, vấn đề đạo đức/liêm chính). GÓP Ý NHỎ = nên sửa, không "
    "đổi kết luận.\n"
    "KHÔNG BỊA: mỗi phát hiện trích NGUYÊN VĂN ≤ 25 từ chép đúng từng chữ từ MỘT dòng của bản thảo (không kèm số "
    "dòng). Lỗi THIẾU (mục bắt buộc vắng mặt) thì trích dòng tiêu đề/đoạn nơi lẽ ra phải có nội dung đó. Không chắc "
    "thì không ghi. Không đòi điều chuẩn báo cáo không yêu cầu; không phán xét một lựa chọn hợp lệ của tác giả chỉ vì "
    "bạn sẽ làm khác; không cần liệt kê điểm mạnh.\n"
    "KHUYẾN NGHỊ: chap_nhan (không cần sửa) · sua_nho (chỉ còn góp ý nhỏ) · sua_lon (có lỗi nghiêm trọng sửa được) · "
    "tu_choi (lỗi nền tảng không sửa được). Nếu có mục «VÒNG TRƯỚC», kiểm từng mục đã được xử lý chưa (vong_truoc), và "
    "nêu lại mục CHƯA xử lý như một phát hiện mới kèm trích nguyên văn chỗ còn lỗi.\n"
    f"Tối đa {TOI_DA_NGHIEM_TRONG} lỗi nghiêm trọng, {TOI_DA_NHO} góp ý nhỏ, {TOI_DA_CAU_HOI} câu hỏi. Viết tiếng "
    "Việt. Trả DUY NHẤT JSON:\n"
    '{"khuyen_nghi":"chap_nhan|sua_nho|sua_lon|tu_choi","ly_do":"≤ 80 từ",'
    '"lang_kinh":{"phuong_phap":"dat|loi_nho|loi_nghiem_trong","thong_ke":"…","liem_chinh":"…"},'
    '"loi_nghiem_trong":[{"lang_kinh":"phuong_phap|thong_ke|liem_chinh","dong":1,"trich":"…","van_de":"≤ 50 từ",'
    '"de_xuat":"≤ 40 từ"}],"gop_y_nho":[{"dong":1,"trich":"…","gop_y":"≤ 40 từ"}],"cau_hoi":["≤ 40 từ"],'
    '"checklist":{"chuan":"…","dat":0,"tong":0,"muc_thieu":["…"]},'
    '"trich_dan_nghi_van":[{"dong":1,"trich":"…","ly_do":"≤ 30 từ"}],'
    '"vong_truoc":[{"id":1,"da_xu_ly":true,"ghi_chu":"≤ 30 từ"}]}'
)

HE_THONG_THAM_TRA = (
    "Bạn là người THẨM TRA, hoài nghi, cho các phát hiện mà HAI người phản biện (mô hình khác) nêu về một bản thảo "
    "nghiên cứu y khoa trước khi nộp tạp chí. Với MỖI phát hiện, chỉ dựa trên đoạn trích và ngữ cảnh đã cho (dòng dạng "
    "«n| …»), quyết định:\n"
    "- giu: vấn đề có thật, thấy được từ các đoạn đã cho;\n"
    "- loai: báo động giả — số liệu thực ra khớp; ngữ cảnh cho thấy văn bản đã giải quyết; chính «van_de» tự thừa "
    "nhận ổn; đòi điều chuẩn báo cáo không yêu cầu; phán xét một lựa chọn hợp lệ của tác giả.\n"
    "Hai phát hiện cùng MỘT vấn đề ⇒ giữ cả hai nhưng ghi trung_voi = id nhỏ hơn ở phát hiện sau. Không đủ căn cứ để "
    "BÁC BỎ ⇒ giu — tuyệt đối không loại vì «không kiểm chứng được». Có thể HẠ mức (muc_moi=\"nho\") khi vấn đề có "
    "thật nhưng không đổi kết luận; không được nâng. "
    'Trả DUY NHẤT JSON {"phan_quyet":[{"id":1,"ket_luan":"giu|loai","muc_moi":"nho|null","trung_voi":null,'
    '"ly_do":"≤ 30 từ, tiếng Việt"}]} — đủ MỌI id trong danh sách CẦN THẨM TRA. Danh sách «lô trước» (nếu có) chỉ để '
    'ghi trung_voi — KHÔNG phán quyết các id đó.'
)

# Mẫu định danh người bệnh — cùng bộ mẫu dùng chung của hệ (clinical_checkpoint), trừ EMAIL: thư liên hệ của tác giả
# là nội dung bắt buộc của bản thảo, không phải PII người bệnh.
_DOI_URL_RE = re.compile(r"(?:\bdoi:\s*)?\b10\.\d{4,9}/\S+|https?://\S+", re.IGNORECASE)
_PII_NGUOI_BENH = (
    ("SĐT", re.compile(r"(?<!\d)(?:\+?84|0)(?:\d[\s.\-]?){8,10}\d(?!\d)")),
    ("CCCD/CMND", re.compile(r"(?<!\d)\d{9}(?:\d{3})?(?!\d)")),
)


def quet_pii(van: str) -> List[str]:
    """Dòng có mẫu định danh người bệnh (bỏ DOI/URL/PMID/ISSN trước khi dò)."""
    ra: List[str] = []
    for i, d in enumerate(van.splitlines(), 1):
        s = re.sub(r"PMID:?\s*\d+|ISSN:?\s*[\d\-X]+|NCT\d{8}", " ", _DOI_URL_RE.sub(" ", d), flags=re.IGNORECASE)
        for ten, mau in _PII_NGUOI_BENH:
            if mau.search(s):
                ra.append(f"dòng {i}: mẫu {ten}")
    return ra


def danh_so_dong(van: str) -> str:
    return "\n".join(f"{i}| {d}" for i, d in enumerate(van.splitlines(), 1))


def _bo_so_dong(s: Any) -> str:
    return re.sub(r"^\s*\d+\|\s?", "", str(s or "")).strip().strip('«»"')


def _dat_dong(trich: str, so: Any, dong: List[str]) -> Any:
    """Số dòng ĐÚNG của trích: giữ số model ghi nếu dòng đó chứa nguyên văn, không thì dòng ĐẦU TIÊN chứa nó."""
    if isinstance(so, int) and 1 <= so <= len(dong) and API.co_nguyen_van(trich, dong[so - 1]):
        return so
    return next((i for i, d in enumerate(dong, 1) if API.co_nguyen_van(trich, d)), so)


def chuan_bao_cao(out_dir: Path) -> str:
    """Chuẩn báo cáo của đề tài (chuẩn chính theo thiết kế + mở rộng) — không đo được thì để người phản biện tự xác
    định theo thiết kế bản thảo."""
    try:
        import gate_contract as GC  # noqa: PLC0415
        import skill_standards as SS  # noqa: PLC0415

        code, _ = GC.resolve_design_code(out_dir, default="")
        g1 = ((GC.load_study_meta(out_dir) or {}).get("gate_params") or {}).get("G1")
        chuoi = SS.chuan_bao_cao_de_tai(code, g1).get("chuoi") if code else ""
    except Exception:  # noqa: BLE001 — không đo được thì để người phản biện tự xác định
        chuoi = ""
    return chuoi or "phù hợp thiết kế (EQUATOR)"


def kiem_mot_nguoi(dl: Any, van: str, vai: str) -> Dict[str, Any]:
    """Chuẩn hoá + kiểm NGUYÊN VĂN câu trả lời của MỘT người phản biện. Khuyến nghị lạ ⇒ KetQuaHong (không đoán)."""
    if not isinstance(dl, dict):
        raise API.KetQuaHong(f"người phản biện {vai}: câu trả lời không phải đối tượng JSON")
    kn = str(dl.get("khuyen_nghi") or "").strip()
    if kn not in MUC_KN:
        raise API.KetQuaHong(f"người phản biện {vai}: khuyến nghị lạ «{kn}»")
    dong = van.splitlines()
    nghiem: List[Dict[str, Any]] = []
    nho: List[Dict[str, Any]] = []
    khong: List[Dict[str, Any]] = []
    for loai, ds, tran in (("nghiem_trong", dl.get("loi_nghiem_trong"), TOI_DA_NGHIEM_TRONG),
                           ("nho", dl.get("gop_y_nho"), TOI_DA_NHO)):
        for p in (ds if isinstance(ds, list) else [])[:tran]:
            if not isinstance(p, dict):
                continue
            trich = _bo_so_dong(p.get("trich"))
            r = {
                "nguoi": vai,
                "muc": loai,
                "lang_kinh": str(p.get("lang_kinh") or "") if loai == "nghiem_trong" else "",
                "dong": p.get("dong"),
                "trich": trich,
                "van_de": str(p.get("van_de") or p.get("gop_y") or "")[:500],
                "de_xuat": str(p.get("de_xuat") or "")[:400],
            }
            ly = []
            if loai == "nghiem_trong" and r["lang_kinh"] not in LANG_KINH:
                ly.append(f"lăng kính lạ «{r['lang_kinh']}»")
            if not r["van_de"].strip():
                ly.append("không nêu vấn đề")
            if not API.co_nguyen_van(trich, van):
                ly.append("trích không có nguyên văn trong bản thảo")
            else:
                r["dong"] = _dat_dong(trich, p.get("dong"), dong)
            if ly:
                r["ly_do_khong_xac_minh"] = "; ".join(ly)
                khong.append(r)
            else:
                (nghiem if loai == "nghiem_trong" else nho).append(r)
    nghi_van: List[Dict[str, Any]] = []
    for p in (dl.get("trich_dan_nghi_van") if isinstance(dl.get("trich_dan_nghi_van"), list) else [])[:20]:
        if isinstance(p, dict) and API.co_nguyen_van(_bo_so_dong(p.get("trich")), van):
            t = _bo_so_dong(p.get("trich"))
            nghi_van.append({"nguoi": vai, "dong": _dat_dong(t, p.get("dong"), dong), "trich": t,
                             "ly_do": str(p.get("ly_do") or "")[:300]})
    lk = dl.get("lang_kinh") if isinstance(dl.get("lang_kinh"), dict) else {}
    ck = dl.get("checklist") if isinstance(dl.get("checklist"), dict) else {}
    return {
        "vai": vai,
        "khuyen_nghi": kn,
        "ly_do": str(dl.get("ly_do") or "")[:800],
        "lang_kinh": {k: (str(lk.get(k)) if str(lk.get(k)) in DANH_GIA_LK else "") for k in LANG_KINH},
        "nghiem_trong": nghiem,
        "nho": nho,
        "khong_xac_minh": khong,
        "cau_hoi": [str(x)[:300] for x in (dl.get("cau_hoi") if isinstance(dl.get("cau_hoi"), list) else [])
                    if str(x).strip()][:TOI_DA_CAU_HOI],
        "checklist": {"chuan": str(ck.get("chuan") or "")[:80], "dat": ck.get("dat"), "tong": ck.get("tong"),
                      "muc_thieu": [str(x)[:200] for x in (ck.get("muc_thieu") or []) if str(x).strip()][:15]},
        "trich_dan_nghi_van": nghi_van,
        "vong_truoc": [x for x in (dl.get("vong_truoc") if isinstance(dl.get("vong_truoc"), list) else [])
                       if isinstance(x, dict)][:60],
    }


def _ngu_canh(dong: List[str], so: Any, ban_kinh: int = 2) -> str:
    if not isinstance(so, int) or not 1 <= so <= len(dong):
        return ""
    return "\n".join(f"{i}| {dong[i - 1]}" for i in range(max(1, so - ban_kinh), min(len(dong), so + ban_kinh) + 1))


def _gop_ket_qua(cac_kq: Sequence[API.KetQuaGoi]) -> Optional[API.KetQuaGoi]:
    """Gộp các lời gọi thẩm tra theo lô thành MỘT kết quả cho tệp nguồn gốc: cộng token, nối mã phản hồi bằng dấu phẩy,
    nối văn bản thô (mỗi lô một khối). Không lô nào ⇒ None."""
    if not cac_kq:
        return None
    ids = [k.id_phan_hoi for k in cac_kq if k.id_phan_hoi]
    return API.KetQuaGoi(
        van_ban="\n".join(k.van_ban for k in cac_kq), model=cac_kq[0].model,
        token_vao=sum(k.token_vao for k in cac_kq), token_ra=sum(k.token_ra for k in cac_kq),
        stop_reason=cac_kq[-1].stop_reason, id_phan_hoi=",".join(ids) if ids else None)


def tham_tra(
    phat_hien: List[Dict[str, Any]], van: str, model: str, client: Any = None
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Optional[API.KetQuaGoi], Optional[str]]:
    """(giữ, loại, kết quả gọi, lỗi). Thẩm tra MỌI phát hiện đã xác minh nguyên văn của cả hai người, chia lô
    `KICH_LO_THAM_TRA` (14/12/2026); kết quả gọi là các lô gộp lại. Phán quyết thiếu/lạ hoặc cho id ngoài lô ⇒ GIỮ; một
    lô lỗi API/JSON ⇒ giữ TẤT CẢ và trả lỗi. `muc_moi` chỉ được HẠ (nghiêm trọng → nhỏ). Phát hiện ghi
    `trung_voi` một id nhỏ hơn đang được giữ ⇒ đánh dấu trùng (không tính hai lần)."""
    if not phat_hien:
        return [], [], None, None
    dong = van.splitlines()
    ds = [{"id": i, "nguoi": p["nguoi"], "muc": p["muc"], "lang_kinh": p.get("lang_kinh") or None,
           "van_de": p["van_de"], "trich": p["trich"], "ngu_canh": _ngu_canh(dong, p.get("dong"))}
          for i, p in enumerate(phat_hien, 1)]
    pq: Dict[int, Dict[str, Any]] = {}
    cac_kq: List[API.KetQuaGoi] = []
    cac_lo = [ds[i:i + KICH_LO_THAM_TRA] for i in range(0, len(ds), KICH_LO_THAM_TRA)]
    for k, lo in enumerate(cac_lo, 1):
        loi_nhan = "CÁC PHÁT HIỆN CẦN THẨM TRA (JSON):\n" + json.dumps(lo, ensure_ascii=False, indent=1)
        truoc = [{"id": x["id"], "nguoi": x["nguoi"], "van_de": x["van_de"]} for x in ds[:lo[0]["id"] - 1]]
        if truoc:
            loi_nhan += ("\n\nLÔ TRƯỚC — id nhỏ hơn, CHỈ để ghi trung_voi, KHÔNG phán quyết (JSON):\n"
                         + json.dumps(truoc, ensure_ascii=False, indent=1))
        try:
            kq = API.goi(loi_nhan, he_thong=HE_THONG_THAM_TRA, model=model, max_tokens=MAX_TOKENS_THAM_TRA,
                         effort="high", client=client, nguon="phan_bien_doc_lap_tham_tra")
            cac_kq.append(kq)
            dl = API.doc_json(kq.van_ban)
        except API.LoiApi as exc:
            # Một lô hỏng ⇒ giữ TẤT CẢ (không ghép phán quyết dở dang); vẫn trả các lô đã gọi để sổ ghi đúng chi phí.
            return ([dict(p) for p in phat_hien], [], _gop_ket_qua(cac_kq),
                    f"lô {k}/{len(cac_lo)}: {type(exc).__name__}: {str(exc)[:200]}")
        trong_lo = {x["id"] for x in lo}
        for x in (dl.get("phan_quyet") if isinstance(dl, dict) else None) or []:
            if isinstance(x, dict) and str(x.get("id", "")).strip().isdigit():
                so = int(str(x["id"]).strip())
                if so in trong_lo:  # phán quyết cho id ngoài lô (kể cả id «lô trước») bị bỏ qua
                    pq[so] = x
    kq = _gop_ket_qua(cac_kq)
    giu: List[Dict[str, Any]] = []
    loai: List[Dict[str, Any]] = []
    id_giu: set = set()
    for i, p in enumerate(phat_hien, 1):
        x, r = pq.get(i), dict(p)
        kl = str((x or {}).get("ket_luan") or "")
        ly_do = str((x or {}).get("ly_do") or "")[:300]
        if kl == "loai":
            r["ly_do_loai"] = ly_do or "(không nêu lý do)"
            loai.append(r)
            continue
        if kl == "giu":
            if str((x or {}).get("muc_moi") or "") == "nho" and p["muc"] == "nghiem_trong":
                r["muc_truoc_tham_tra"], r["muc"] = "nghiem_trong", "nho"
            tv = (x or {}).get("trung_voi")
            if isinstance(tv, int) and tv < i and tv in id_giu:
                r["trung_voi"] = tv
            r["tham_tra"] = ly_do
        else:
            r["tham_tra"] = "không có phán quyết hợp lệ — giữ"
        r["id"] = i
        id_giu.add(i)
        giu.append(r)
    return giu, loai, kq, None


def tong_hop(nguoi: List[Dict[str, Any]], giu: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Khuyến nghị + kết luận TẤT ĐỊNH từ hai người phản biện và các phát hiện còn giữ sau thẩm tra."""
    con = [p for p in giu if not p.get("trung_voi")]
    nghiem = [p for p in con if p["muc"] == "nghiem_trong"]
    nho = [p for p in con if p["muc"] == "nho"]
    hieu_luc: Dict[str, str] = {}
    ghi_chu: Dict[str, str] = {}
    for n in nguoi:
        kn = n["khuyen_nghi"]
        nghiem_cua = [p for p in giu if p["nguoi"] == n["vai"] and p.get("muc_truoc_tham_tra", p["muc"]) ==
                      "nghiem_trong"]
        da_neu = len(n["nghiem_trong"]) + len([k for k in n["khong_xac_minh"] if k["muc"] == "nghiem_trong"])
        con_cua = [p for p in nghiem_cua if p["muc"] == "nghiem_trong"]
        if kn in ("sua_lon", "tu_choi") and da_neu and not con_cua:
            hieu_luc[n["vai"]] = "sua_nho"
            ghi_chu[n["vai"]] = (f"hạ «{TEN_KN[kn]}» → «Sửa nhỏ»: mọi lỗi nghiêm trọng người này nêu ({da_neu}) đều "
                                 "bị thẩm tra loại/hạ mức hoặc không xác minh được nguyên văn")
        else:
            hieu_luc[n["vai"]] = kn
    san = "sua_lon" if nghiem else "chap_nhan"
    cuoi = max([san, *hieu_luc.values()], key=MUC_KN.index)
    san_sang = cuoi in ("chap_nhan", "sua_nho") and not nghiem
    return {"khuyen_nghi": cuoi, "hieu_luc": hieu_luc, "ghi_chu_ha": ghi_chu, "nghiem_trong": nghiem, "nho": nho,
            "san_sang": san_sang}


_NHAN_NGOAC_RE = re.compile(r"\[[^\]\n]{1,80}\]")
_GACH_TRONG_RE = re.compile(r"_{3,}")


def _o(s: Any) -> str:
    """Chữ tự do của model vào ô bảng/dòng báo cáo: bỏ «|»/xuống dòng; nhãn ngoặc vuông và «___» (model nhắc tới ô
    trống CỦA BẢN THẢO) đặt trong «» để cổng không đọc nhầm thành ô mẫu chưa điền của bản nhận xét."""
    t = API.o_bang(s or "")  # dùng chung: không «|», không «**» lẻ (15/12/2026)
    t = _NHAN_NGOAC_RE.sub(lambda m: "«" + m.group(0) + "»", t)
    return _GACH_TRONG_RE.sub("«___»", t)


def _trich(p: Dict[str, Any]) -> str:
    return "«" + _o(p.get("trich")).replace("«", "").replace("»", "") + "»"


def _tich(chon: str, cac: Sequence[Tuple[str, str]]) -> str:
    return " ".join(("☒ " if k == chon else "☐ ") + ten for k, ten in cac)


def _tieu_de_ban_thao(van: str, study: str) -> str:
    for d in van.splitlines():
        s = d.strip().lstrip("#").strip()
        if s and not s.startswith(("<!--", ">")):
            return _o(s)[:160]
    return study


def bao_cao_md(study: str, van: str, chuan: str, nguoi: List[Dict[str, Any]], th: Dict[str, Any],
               loai: List[Dict[str, Any]], tt: Dict[str, Any], ma_luot: str, vong: int, luc: str,
               models: Dict[str, str], vong_truoc: List[Dict[str, Any]], so_pii: int) -> str:
    """Bản nhận xét theo khuôn «TỔNG HỢP — NHẬN XÉT PHẢN BIỆN CUỐI» của binh-duyet.md (G8-HUMAN-01/05/06 đọc được)."""
    kn = th["khuyen_nghi"]
    dong_bc: List[str] = [
        f"# G8 — NHẬN XÉT PHẢN BIỆN — {study}",
        "",
        f"> {NG.DAU_HIEU} — mã lượt {ma_luot} · vòng {vong} · {luc}",
        f"> Người phản biện A: {models['A']} · Người phản biện B: {models['B']} · Thẩm tra: {models['tham_tra']}"
        + (" (thẩm tra LỖI — giữ mọi phát hiện)" if tt.get("loi") else ""),
        f"> Nguồn gốc: {NG.ten_nguon_goc(study)} (băm bản thảo, băm lời dặn, băm mã công cụ, mã phản hồi API).",
        f"> Quyết định dùng Claude API để phản biện: {QUYET_DINH_CHU_NHIEM}. Chữ ký G8 vẫn là của người — reviewer_ref "
        f"«{NG.TIEN_TO_REF}{ma_luot}».",
        "",
        "════════════════════════════════════════════════════════════════",
        f"TÓM TẮT NHẬN XÉT — {_tieu_de_ban_thao(van, study)} — {_o(chuan)} — G8 / {luc[:10]}",
        "════════════════════════════════════════════════════════════════",
        "",
        "KHUYẾN NGHỊ: " + _tich(kn, [(k, TEN_KN[k]) for k in MUC_KN]),
        "Lý do: " + " ".join(
            f"Người phản biện {n['vai']} ({models[n['vai']]}) đề nghị {TEN_KN[n['khuyen_nghi']].lower()}"
            + (f" ({th['ghi_chu_ha'][n['vai']]})" if n["vai"] in th["ghi_chu_ha"] else "")
            + f" — {_o(n['ly_do'])}." for n in nguoi)
        + f" Sau thẩm tra còn {len(th['nghiem_trong'])} lỗi nghiêm trọng và {len(th['nho'])} góp ý nhỏ; khuyến nghị "
          "tổng hợp lấy mức nghiêm nhất.",
        "",
        "════════ LỖI NGHIÊM TRỌNG (phải sửa trước khi nộp) ════════",
    ]
    if th["nghiem_trong"]:
        dong_bc += ["| # | Lăng kính | Vị trí (trang/mục/dòng) | Vấn đề | Đề xuất khắc phục |",
              "|---|-----------|------------------------|--------|------------------|"]
        for i, p in enumerate(th["nghiem_trong"], 1):
            dong_bc.append(f"| {i} | {TEN_LK.get(p.get('lang_kinh'), '—')} | dòng {p.get('dong')} — {_trich(p)} | "
                     f"{_o(p['van_de'])} (người phản biện {p['nguoi']}) | {_o(p.get('de_xuat')) or '—'} |")
    else:
        dong_bc.append("Không có lỗi nghiêm trọng sau thẩm tra.")
    dong_bc += ["", "════════ GÓP Ý NHỎ (nên sửa) ════════"]
    if th["nho"]:
        dong_bc += ["| # | Vị trí | Góp ý |", "|---|--------|-------|"]
        for i, p in enumerate(th["nho"], 1):
            ha = " (hạ từ lỗi nghiêm trọng khi thẩm tra)" if p.get("muc_truoc_tham_tra") else ""
            de = f" Đề xuất: {_o(p.get('de_xuat'))}" if p.get("de_xuat") else ""
            dong_bc.append(f"| {i} | dòng {p.get('dong')} — {_trich(p)} | {_o(p['van_de'])}{de}{ha} (người phản biện "
                     f"{p['nguoi']}) |")
    else:
        dong_bc.append("Không có góp ý nhỏ.")
    cau_hoi: List[str] = []
    for n in nguoi:
        for c in n["cau_hoi"]:
            if c not in cau_hoi:
                cau_hoi.append(c)
    dong_bc += ["", "════════ CÂU HỎI CHO TÁC GIẢ ════════"]
    dong_bc += [f"{i}. {_o(c)}" for i, c in enumerate(cau_hoi[:TOI_DA_CAU_HOI], 1)] or ["Không có câu hỏi."]
    dong_bc += ["", f"════════ ĐỐI CHIẾU CHECKLIST {_o(chuan)} (ước của người phản biện API) ════════"]
    for n in nguoi:
        ck = n["checklist"]
        dat, tong = ck.get("dat"), ck.get("tong")
        ty = (f"{dat}/{tong} mục ({round(100 * dat / tong)}%)" if isinstance(dat, int) and isinstance(tong, int)
              and tong > 0 and 0 <= dat <= tong else "không ước được")
        thieu = "; ".join(_o(x) for x in ck["muc_thieu"]) or "không nêu"
        dong_bc.append(f"Người phản biện {n['vai']} ({_o(ck['chuan']) or 'không nêu chuẩn'}): tỷ lệ đạt {ty}. "
                       f"Mục thiếu: {thieu}.")
    dong_bc.append("Tỷ lệ chính thức do chốt máy G8-AUTO-10 chấm trên checklist đã điền — số trên chỉ để tham khảo.")
    nghi_van = [x for n in nguoi for x in n["trich_dan_nghi_van"]]
    dong_bc += ["", "════════ CỔNG TRÍCH DẪN ════════"]
    if nghi_van:
        dong_bc.append("Trích dẫn nghi vấn cần `kiem-chung-trich-dan` xác minh: " + "; ".join(
            f"dòng {x['dong']} {_trich(x)} — {_o(x['ly_do'])} (người phản biện {x['nguoi']})" for x in nghi_van))
        dong_bc.append("Trạng thái tổng thể: ☐ PASS (đã qua kiem-chung-trich-dan) ☒ CẦN XÁC MINH")
    else:
        dong_bc.append("Không có trích dẫn nghi vấn do người phản biện API nêu; kiểm trích dẫn tất định A12 do "
                       "G8-AUTO-03 chấm.")
    dong_bc += ["", "════════ ĐA LĂNG KÍNH TÓM TẮT ════════"]
    for k_i, k in enumerate(LANG_KINH, 1):
        if any(p.get("lang_kinh") == k for p in th["nghiem_trong"]):
            chon = "loi_nghiem_trong"
        elif any(n["lang_kinh"].get(k) in ("loi_nho", "loi_nghiem_trong") for n in nguoi):
            chon = "loi_nho"
        else:
            chon = "dat"
        dong_bc.append(f"Lăng kính {k_i} ({TEN_LK[k]}): "
                 + _tich(chon, [("dat", "PASS"), ("loi_nho", "Lỗi nhỏ"), ("loi_nghiem_trong", "Lỗi nghiêm trọng")]))
    mo_ta_ai = (f"Claude API ({models['A']}, {models['B']}; thẩm tra {models['tham_tra']}) viết nhận xét phản biện và "
                "thẩm tra phát hiện")
    dong_bc += [
        "",
        "════════ KHAI BÁO CỦA NGƯỜI PHẢN BIỆN (bắt buộc — ICMJE Mục V.B + §II.B.1.b) ════════",
        "Người phản biện là hai mô hình Claude gọi qua Anthropic API, không phải người; khối này do công cụ điền từ "
        "tệp nguồn gốc.",
        "Xung đột lợi ích với nhóm nghiên cứu: ☒ Không có ☐ Có",
        "Có phải đồng tác giả/cấp trên/cấp dưới trực tiếp của tác giả không: ☒ Không ☐ Có",
        f"Có dùng AI khi phản biện không: ☐ Không ☒ Có (tên công cụ + mục đích) — {mo_ta_ai}",
        "Cam kết KHÔNG tải bản thảo lên công cụ AI thiếu bảo đảm bảo mật khi chưa được",
        "tạp chí/chủ nhiệm cho phép: ☒ Xác nhận",
        f"Bản thảo gửi Anthropic API theo quyết định của chủ nhiệm {QUYET_DINH_CHU_NHIEM}; máy đã sàng mẫu định danh "
        f"người bệnh trước khi gửi ({so_pii} mẫu).",
        "",
        "Kết luận tổng thể: " + ("sẵn sàng nộp" if th["san_sang"] else "cần sửa thêm trước khi nộp"),
        "════════════════════════════════════════════════════════════════",
    ]
    if vong_truoc:
        dong_bc += ["", "## Phụ lục A — Đối chiếu vòng trước (người phản biện API tự báo)", "",
              "| # | Mục vòng trước | Người phản biện A | Người phản biện B |", "|---|---|---|---|"]
        bao = {n["vai"]: {x.get("id"): x for x in n["vong_truoc"]} for n in nguoi}

        def _bao(vai: str, i: int) -> str:
            x = bao.get(vai, {}).get(i)
            if not x:
                return "không báo"
            return ("đã xử lý" if x.get("da_xu_ly") is True else "CHƯA xử lý") + (
                f" — {_o(x.get('ghi_chu'))}" if x.get("ghi_chu") else "")
        for m in vong_truoc:
            dong_bc.append(f"| {m['id']} | {_o(m['van_de'])[:160]} | {_bao('A', m['id'])} | {_bao('B', m['id'])} |")
    if loai:
        dong_bc += ["", "## Phụ lục B — Phát hiện bị thẩm tra loại (không tính, liệt kê để minh bạch)", ""]
        dong_bc += [f"- [{p['muc']}] người phản biện {p['nguoi']}, dòng {p.get('dong')} {_trich(p)}: "
                    f"{_o(p['van_de'])} — lý do loại: {_o(p.get('ly_do_loai'))}" for p in loai]
    khong = [k for n in nguoi for k in n["khong_xac_minh"]]
    if khong:
        dong_bc += ["", "## Phụ lục C — Phát hiện máy KHÔNG xác minh được nguyên văn (không tính)", ""]
        dong_bc += [f"- [{k['muc']}] người phản biện {k['nguoi']}: {_o(k['van_de'])} — {_o(k['ly_do_khong_xac_minh'])}"
              for k in khong]
    trung = [p for p in th.get("_tat_ca_giu", []) if p.get("trung_voi")]
    if trung:
        dong_bc += ["", "## Phụ lục D — Phát hiện trùng (gộp vào mục đã nêu)", ""]
        dong_bc += [f"- người phản biện {p['nguoi']}, dòng {p.get('dong')}: trùng phát hiện #{p['trung_voi']}"
                    for p in trung]
    dong_bc += ["", f"_{API.DISCLAIMER}_", ""]
    return "\n".join(dong_bc)


def _bam_tep(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def vong_truoc_tu(nguon_goc: Optional[Dict[str, Any]]) -> Tuple[int, List[Dict[str, Any]]]:
    """(số vòng trước, danh sách mục vòng trước có id) từ tệp nguồn gốc hiện hành."""
    if not nguon_goc or nguon_goc.get("_loi") or nguon_goc.get("schema") != NG.SCHEMA:
        return 0, []
    ds = []
    for p in (nguon_goc.get("phat_hien") or {}).get("nghiem_trong", []) + \
            (nguon_goc.get("phat_hien") or {}).get("nho", []):
        if isinstance(p, dict) and p.get("van_de"):
            ds.append({"id": len(ds) + 1, "muc": p.get("muc"), "dong": p.get("dong"), "trich": p.get("trich"),
                       "van_de": p.get("van_de")})
    return int(nguon_goc.get("vong") or 0), ds


def _loi_nhan(van: str, vong_truoc: List[Dict[str, Any]]) -> str:
    s = "BẢN THẢO (đánh số dòng):\n\n" + danh_so_dong(van)
    if vong_truoc:
        s += "\n\nVÒNG TRƯỚC — các mục người phản biện đã nêu (JSON; dòng là của bản thảo CŨ):\n" + json.dumps(
            vong_truoc, ensure_ascii=False, indent=1)
    return s


def _ket_luot(study: str, out_dir: Path, tep: Path, van: str, chuan: str, nguoi: List[Dict[str, Any]],
              pb_meta: List[Dict[str, Any]], tho: Dict[str, str], model_tt: str, client: Any, luc: dt.datetime,
              vong: int, vong_truoc: List[Dict[str, Any]], tham_tra_lai_tu: Optional[str] = None) -> int:
    """Thẩm tra + tổng hợp + ghi bản nhận xét/nguồn gốc/thư mục vòng — dùng chung cho lượt phản biện mới và lượt
    THẨM TRA LẠI (14/12/2026: lớp thẩm tra hỏng thì không phải trả tiền gọi lại A/B, và thẩm tra lại đúng các phát
    hiện bản nhận xét đang trình). `pb_meta` là bản ghi hai người phản biện (model, mã phản hồi, token, chi phí)."""
    bc_path = out_dir / f"G8_PEER_REVIEW_REPORT_{study}.md"
    luc_s = luc.isoformat(timespec="seconds")
    ma_luot = f"{luc:%Y%m%dT%H%M%S}-{NG.bam(van)[:8]}"
    phat_hien = [p for n in nguoi for p in n["nghiem_trong"] + n["nho"]]
    giu, loai, kq_tt, loi_tt = tham_tra(phat_hien, van, model_tt, client)
    if tham_tra_lai_tu and loi_tt and kq_tt is None:
        # Lượt thẩm tra lại không gọi được lô nào (thiếu khoá, hết ngân sách, lô đầu hỏng) ⇒ không ghi đè lượt cũ.
        print(f"⚪ Thẩm tra lại không gọi được: {loi_tt} — giữ nguyên bản nhận xét hiện hành.")
        return 2
    tt: Dict[str, Any] = {"model": model_tt, "loi": loi_tt, "so_dua_vao": len(phat_hien),
                          "so_loai": len(loai), "loi_dan_sha256": NG.bam(HE_THONG_THAM_TRA)}
    if kq_tt is not None:
        tt.update({"model": kq_tt.model, "id_phan_hoi": kq_tt.id_phan_hoi,
                   "token": {"vao": kq_tt.token_vao, "ra": kq_tt.token_ra},
                   "usd": API.uoc_chi_phi(kq_tt.token_vao, kq_tt.token_ra, kq_tt.model)})
        tho = dict(tho, tham_tra=kq_tt.van_ban)
    elif not phat_hien:
        tt["ghi_chu"] = "không có phát hiện đã xác minh nào để thẩm tra"
    th = tong_hop(nguoi, giu)
    th["_tat_ca_giu"] = giu
    pb = {x["vai"]: x for x in pb_meta}
    md = bao_cao_md(study, van, chuan, nguoi, th, loai, tt, ma_luot, vong, luc_s,
                    {"A": pb["A"]["model"], "B": pb["B"]["model"], "tham_tra": tt["model"]}, vong_truoc, 0)
    ng: Dict[str, Any] = {
        "schema": NG.SCHEMA,
        "study": study,
        "ma_luot": ma_luot,
        "reviewer_ref": NG.TIEN_TO_REF + ma_luot,
        "vong": vong,
        "luc": luc_s,
        "quyet_dinh_chu_nhiem": QUYET_DINH_CHU_NHIEM,
        "chuan_bao_cao": chuan,
        "ban_thao": {"tep": tep.name, "sha256": NG.bam(van), "so_dong": len(van.splitlines())},
        "ban_nhan_xet": {"tep": bc_path.name, "sha256": NG.bam(md)},
        "phan_bien": [
            dict(pb[vai], khuyen_nghi=n["khuyen_nghi"], khuyen_nghi_hieu_luc=th["hieu_luc"][vai],
                 so_khong_xac_minh=len(n["khong_xac_minh"]))
            for vai, n in zip(("A", "B"), nguoi)
        ],
        "tham_tra": tt,
        "tong_hop": {"khuyen_nghi": th["khuyen_nghi"], "san_sang_nop": th["san_sang"],
                     "so_nghiem_trong": len(th["nghiem_trong"]), "so_nho": len(th["nho"])},
        "phat_hien": {"nghiem_trong": th["nghiem_trong"], "nho": th["nho"]},
        "ma_cong_cu_sha256": _bam_tep(Path(__file__)),
        "ma_nguon_goc_sha256": _bam_tep(Path(NG.__file__)),
        "gioi_han": [
            "Người phản biện là mô hình ngôn ngữ, không phải chuyên gia người; G8 là bình duyệt TRƯỚC nộp — bình duyệt "
            "của tạp chí vẫn diễn ra sau khi nộp.",
            "Phát hiện chỉ được trình khi trích nguyên văn được bản thảo; lỗi THIẾU nội dung khó trích nên có thể bị "
            "gạt sang «không xác minh được» (Phụ lục C).",
            "Cùng họ mô hình với công cụ hỗ trợ viết của hệ — tính độc lập có giới hạn; giảm bằng hai model khác nhau "
            "và một lượt thẩm tra hoài nghi.",
        ],
        "luu_y": API.DISCLAIMER,
    }
    if tham_tra_lai_tu:
        ng["tham_tra_lai_tu"] = tham_tra_lai_tu
    ng_txt = json.dumps(ng, ensure_ascii=False, indent=1) + "\n"
    vong_dir = out_dir / NG.THU_MUC_VONG / f"VONG_{vong}_{luc:%Y%m%dT%H%M%S}"
    vong_dir.mkdir(parents=True, exist_ok=True)
    for ten, nd in ((bc_path.name, md), (NG.ten_nguon_goc(study), ng_txt)):
        (vong_dir / ten).write_text(nd, encoding="utf-8", newline="\n")
    for k, v in tho.items():
        (vong_dir / f"tra_loi_tho_{k}.txt").write_text(v, encoding="utf-8", newline="\n")
    bc_path.write_text(md, encoding="utf-8", newline="\n")
    (out_dir / NG.ten_nguon_goc(study)).write_text(ng_txt, encoding="utf-8", newline="\n")
    API.ghi_nhat_ky_api("ok", "", len(th["nghiem_trong"]) + len(th["nho"]), "phan_bien_doc_lap")
    usd_tt = tt.get("usd") or 0
    usd = usd_tt if tham_tra_lai_tu else sum(x.get("usd") or 0 for x in ng["phan_bien"]) + usd_tt
    print(f"{'🟢' if th['san_sang'] else '🟠'} Vòng {ng['vong']} · khuyến nghị «{TEN_KN[th['khuyen_nghi']]}» · "
          f"{len(th['nghiem_trong'])} lỗi nghiêm trọng · {len(th['nho'])} góp ý nhỏ · thẩm tra loại {len(loai)}"
          + (" (thẩm tra LỖI — giữ hết)" if loi_tt else "")
          + (f" · thẩm tra lại lượt {tham_tra_lai_tu} (không gọi lại A/B)" if tham_tra_lai_tu else "")
          + f" · chi lượt này ≈ {usd:.2f} USD")
    print(f"   Bản nhận xét: {bc_path.as_posix()}")
    print(f"   Bước kế: sinh lại A9 (run_g8_auto.py --study {study}) rồi người ký dùng reviewer_ref "
          f"{ng['reviewer_ref']}.")
    return 0 if th["san_sang"] else 1


def _vong_dir_cua(out_dir: Path, ng: Dict[str, Any]) -> Optional[Path]:
    """Thư mục vòng (VONG_<vòng>_<giờ>) chứa tệp nguồn gốc có ĐÚNG mã lượt của `ng`."""
    for d in sorted((out_dir / NG.THU_MUC_VONG).glob(f"VONG_{int(ng.get('vong') or 0)}_*")):
        try:
            if json.loads((d / NG.ten_nguon_goc(str(ng.get("study")))).read_text(encoding="utf-8")).get(
                    "ma_luot") == ng.get("ma_luot"):
                return d
        except (OSError, ValueError):
            continue
    return None


def _vong_truoc_cua_vong(out_dir: Path, study: str, vong: int) -> List[Dict[str, Any]]:
    """Mục vòng trước mà lượt của vòng `vong` đã đối chiếu = nguồn gốc MỚI NHẤT của vòng `vong - 1`."""
    if vong <= 1:
        return []
    cu = sorted((out_dir / NG.THU_MUC_VONG).glob(f"VONG_{vong - 1}_*"))
    if not cu:
        return []
    try:
        return vong_truoc_tu(json.loads((cu[-1] / NG.ten_nguon_goc(study)).read_text(encoding="utf-8")))[1]
    except (OSError, ValueError):
        return []


def tham_tra_lai(study: str, out_dir: Path, tep: Path, van: str, chuan: str, ng_cu: Optional[Dict[str, Any]],
                 model_tt: str, goi_api: bool, client: Any, luc: Optional[dt.datetime]) -> int:
    """Chạy lại CHỈ lớp thẩm tra cho lượt hiện hành có thẩm tra LỖI: dựng lại phát hiện A/B từ trả lời thô đã lưu
    (không gọi lại, không trả tiền lại hai người phản biện), kiểm khớp số phát hiện với lượt cũ, rồi ghi lượt mới
    cùng vòng kèm `tham_tra_lai_tu`. Bản thảo đã đổi ⇒ từ chối (phải phản biện lại cả lượt)."""
    if not ng_cu or ng_cu.get("_loi") or ng_cu.get("schema") != NG.SCHEMA:
        print("❌ Chưa có lượt phản biện API hợp lệ để thẩm tra lại.")
        return 3
    tt_cu = ng_cu.get("tham_tra") if isinstance(ng_cu.get("tham_tra"), dict) else {}
    if not tt_cu.get("loi"):
        print("❌ Lượt hiện hành không có thẩm tra LỖI — không có gì để thẩm tra lại "
              "(phản biện lại: bỏ --tham-tra-lai).")
        return 3
    if (ng_cu.get("ban_thao") or {}).get("sha256") != NG.bam(van):
        print("❌ Bản thảo đã ĐỔI sau lượt phản biện — phải phản biện lại cả lượt (bỏ --tham-tra-lai).")
        return 3
    vd = _vong_dir_cua(out_dir, ng_cu)
    tho: Dict[str, str] = {}
    for vai in ("A", "B"):
        p = vd / f"tra_loi_tho_{vai}.txt" if vd else None
        if p is None or not p.is_file():
            print(f"❌ Thiếu trả lời thô của người phản biện {vai} trong thư mục vòng — không dựng lại được phát hiện.")
            return 3
        tho[vai] = p.read_text(encoding="utf-8")
    try:
        nguoi = [kiem_mot_nguoi(API.doc_json(tho[vai]), van, vai) for vai in ("A", "B")]
    except API.LoiApi as exc:
        print(f"❌ Trả lời thô không đọc được: {exc}")
        return 3
    so = sum(len(n["nghiem_trong"]) + len(n["nho"]) for n in nguoi)
    if so != int(tt_cu.get("so_dua_vao") or -1):
        print(f"❌ Dựng lại được {so} phát hiện ≠ {tt_cu.get('so_dua_vao')} phát hiện lượt cũ đưa vào thẩm tra — "
              "không thẩm tra lại trên tập khác.")
        return 3
    pb_meta = [dict(x) for x in ng_cu.get("phan_bien") or [] if isinstance(x, dict) and x.get("vai") in ("A", "B")]
    if sorted(x["vai"] for x in pb_meta) != ["A", "B"]:
        print("❌ Nguồn gốc lượt cũ thiếu bản ghi người phản biện A/B.")
        return 3
    for x in pb_meta:
        for k in ("khuyen_nghi", "khuyen_nghi_hieu_luc", "so_khong_xac_minh"):
            x.pop(k, None)
    vong = int(ng_cu.get("vong") or 1)
    if not goi_api:
        so_lo = -(-so // KICH_LO_THAM_TRA) if so else 0
        uoc = API.uoc_chi_phi(so_lo * (API.uoc_token(HE_THONG_THAM_TRA) + KICH_LO_THAM_TRA * 300)
                              + so * 60 * so_lo // 2, so_lo * 5000, model_tt) if so_lo else 0
        print(f"CHẠY KHÔ — thẩm tra lại lượt {ng_cu.get('ma_luot')} (vòng {vong}): {so} phát hiện · {so_lo} lô · "
              f"model {model_tt} · không gọi lại A/B. Ước ≈ {(uoc or 0):.2f} USD. Gọi thật: thêm --goi-api.")
        return 0
    return _ket_luot(study, out_dir, tep, van, chuan, nguoi, pb_meta, tho, model_tt, client,
                     luc or dt.datetime.now(), vong, _vong_truoc_cua_vong(out_dir, study, vong),
                     tham_tra_lai_tu=str(ng_cu.get("ma_luot")))


def main(argv: Optional[Sequence[str]] = None, client: Any = None, goc: Path = REPO,
         luc: Optional[dt.datetime] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--study", required=True)
    ap.add_argument("--tep", help="bản thảo Markdown (mặc định exports/<mã>/G7_A8_MANUSCRIPT_<mã>.md)")
    ap.add_argument("--goi-api", action="store_true", help="GỌI Claude API (tính phí) + ghi bản nhận xét")
    ap.add_argument("--model-a", default=MODEL_A_MAC_DINH)
    ap.add_argument("--model-b", default=MODEL_B_MAC_DINH)
    ap.add_argument("--model-tham-tra", default=MODEL_THAM_TRA_MAC_DINH)
    ap.add_argument("--effort", default="high", choices=("medium", "high", "xhigh"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--tham-tra-lai", action="store_true",
                    help="chỉ chạy lại lớp thẩm tra cho lượt hiện hành có thẩm tra LỖI (không gọi lại A/B)")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.study):
        print("❌ --study chỉ nhận chữ/số/._-")
        return 3
    out_dir = goc / "exports" / a.study
    tep = Path(a.tep) if a.tep else out_dir / f"G7_A8_MANUSCRIPT_{a.study}.md"
    if not tep.is_file():
        print(f"❌ Không thấy bản thảo {tep.as_posix()}")
        return 3
    try:
        models = {"A": API.chon_model(a.model_a), "B": API.chon_model(a.model_b),
                  "tham_tra": API.chon_model(a.model_tham_tra)}
    except API.LoiApi as exc:
        print(f"❌ {exc}")
        return 3
    van = tep.read_text(encoding="utf-8")
    pii = quet_pii(van)
    if pii:
        print("❌ Bản thảo có mẫu giống định danh người bệnh — KHÔNG gửi API: " + "; ".join(pii[:8]))
        return 3
    bc_path = out_dir / f"G8_PEER_REVIEW_REPORT_{a.study}.md"
    if bc_path.is_file() and not NG.la_ban_api(bc_path.read_text(encoding="utf-8")):
        print(f"❌ {bc_path.name} là bản nhận xét do NGƯỜI viết — công cụ không ghi đè (dời bản đó đi nếu thật sự "
              "muốn thay bằng phản biện API).")
        return 3
    ng_cu = NG.doc_nguon_goc(out_dir, a.study)
    chuan = chuan_bao_cao(out_dir)
    if a.tham_tra_lai:
        return tham_tra_lai(a.study, out_dir, tep, van, chuan, ng_cu, models["tham_tra"], a.goi_api, client, luc)
    so_vong_cu, vong_truoc = vong_truoc_tu(ng_cu)
    he_thong = HE_THONG_PHAN_BIEN.replace("{chuan}", chuan)
    loi_nhan = _loi_nhan(van, vong_truoc)
    vao = API.uoc_token(he_thong) + API.uoc_token(loi_nhan)
    if vao > TRAN_TOKEN_VAO:
        print(f"❌ Bản thảo quá dài (~{vao:,} token > {TRAN_TOKEN_VAO:,}).")
        return 3
    if not a.goi_api:
        uoc = {k: API.uoc_chi_phi(vao, 8000, models[k]) for k in ("A", "B")}
        so_lo = -(-SO_PHAT_HIEN_UOC // KICH_LO_THAM_TRA)
        uoc["tham_tra"] = API.uoc_chi_phi(
            so_lo * (API.uoc_token(HE_THONG_THAM_TRA) + KICH_LO_THAM_TRA * 300) + SO_PHAT_HIEN_UOC * 60 * so_lo // 2,
            so_lo * 5000, models["tham_tra"])
        tong = sum(x for x in uoc.values() if x is not None)
        kh = {"study": a.study, "tep": tep.as_posix(), "so_dong": len(van.splitlines()), "chuan": chuan,
              "vong": so_vong_cu + 1, "models": models, "token_vao_uoc": vao, "uoc_usd": uoc,
              "uoc_usd_tong": round(tong, 3)}
        if a.json:
            print(json.dumps(kh, ensure_ascii=False, indent=1))
        else:
            print(f"CHẠY KHÔ — {a.study}: bản thảo {kh['so_dong']} dòng · chuẩn {chuan} · vòng {kh['vong']}"
                  + (f" (đối chiếu {len(vong_truoc)} mục vòng trước)" if vong_truoc else "") + ".")
            print(f"Sẽ gọi 3 lượt: phản biện A ({models['A']}) + B ({models['B']}) mỗi lượt ~{vao:,} token vào; "
                  f"thẩm tra ({models['tham_tra']}). Ước ≈ {tong:.2f} USD. Gọi thật: thêm --goi-api (tính phí).")
        return 0

    luc = luc or dt.datetime.now()
    nguoi: List[Dict[str, Any]] = []
    kq_goi: Dict[str, API.KetQuaGoi] = {}
    tho: Dict[str, str] = {}
    try:
        for vai in ("A", "B"):
            kq = API.goi(loi_nhan, he_thong=he_thong, model=models[vai], max_tokens=MAX_TOKENS_PHAN_BIEN,
                         effort=a.effort, client=client, nguon=f"phan_bien_doc_lap_{vai.lower()}")
            tho[vai] = kq.van_ban
            nguoi.append(kiem_mot_nguoi(API.doc_json(kq.van_ban), van, vai))
            kq_goi[vai] = kq
    except API.ThieuKhoa as exc:
        print(f"⚪ {exc}")
        API.ghi_nhat_ky_api("skipped", str(exc), 0, "phan_bien_doc_lap")
        return 2
    except API.HetNganSach as exc:
        print(f"⛔ {exc}")
        return 2
    except API.KetQuaHong as exc:
        print(f"⚪ Không phản biện được: {exc}")
        API.ghi_nhat_ky_api("ok", f"kết quả hỏng: {exc}", 0, "phan_bien_doc_lap")
        return 2
    except API.LoiApi as exc:
        print(f"⚪ Không phản biện được: {exc}")
        API.ghi_nhat_ky_api("error", str(exc), 0, "phan_bien_doc_lap")
        return 2

    pb_meta = [{"vai": vai, "model": kq_goi[vai].model, "id_phan_hoi": kq_goi[vai].id_phan_hoi, "effort": a.effort,
                "loi_dan_sha256": NG.bam(he_thong),
                "token": {"vao": kq_goi[vai].token_vao, "ra": kq_goi[vai].token_ra},
                "usd": API.uoc_chi_phi(kq_goi[vai].token_vao, kq_goi[vai].token_ra, kq_goi[vai].model)}
               for vai in ("A", "B")]
    return _ket_luot(a.study, out_dir, tep, van, chuan, nguoi, pb_meta, tho, models["tham_tra"], client, luc,
                     so_vong_cu + 1, vong_truoc)


if __name__ == "__main__":
    sys.exit(main())
