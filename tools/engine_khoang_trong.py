# -*- coding: utf-8 -*-
"""Engine «hướng hoàn thiện» khoảng trống & tính mới (YC-17): AI tìm Research Gap · AI đánh giá mức độ mới.

VÌ SAO (10/12/2026, bác sĩ: «Hoàn thiện hệ thống nghiên cứu với các vấn đề còn lại sau khi khóa các cổng…»). Sổ
`config/yeu_cau_hoan_thien.json` ghi hai engine này MỘT PHẦN: khoảng trống sinh theo LUẬT từ số bài tìm được, Claude
API chỉ chấm chéo phát biểu của agent (`kiem_tong_quan_g0_api.py` phần C); mức tính mới do agent khai, máy chỉ kiểm cấu
trúc — chưa có ĐIỂM tính mới và chưa có AI tự đọc y văn để đề xuất khoảng trống / đánh giá tính mới độc lập.

Hai tầng:
1. `diem_tinh_moi` — TẤT ĐỊNH, không mạng: mức tính mới agent khai ở G0-T4 → điểm thứ bậc 0–100 (thang nội bộ, năm bậc
   cách đều theo `g0_tong_hop.MUC_NOVELTY`) + năm phép kiểm nhất quán với căn cứ (KT1–KT5 ở hàm). Điểm KHÔNG thay lời
   PI: nó cho thấy lời khai có đứng được trên chính tập tìm G0 không.
2. `ai_khoang_trong` — Claude API (CHẠY KHÔ mặc định; `--goi-api` mới gọi, tính phí, qua trần chi phí tháng của
   `api_claude_nc`; agent chỉ chạy khi bác sĩ duyệt chi trong chat): model đọc abstract của tập tìm G0 + PICO đã chốt,
   TỰ ĐỀ XUẤT khoảng trống (đặc trưng PICOS + lý do theo Robinson 2011 + định danh căn cứ) và mức tính mới độc lập.
   MÁY KIỂM LẠI: định danh phải thuộc tập đã giao, nhãn phải hợp lệ; so với khai của agent — lệch ≥ 2 bậc ⇒ cần PI
   xem; đặc trưng model nêu (có căn cứ) mà agent không khai ⇒ «AI đề xuất thêm». Không bao giờ coi lời model là đúng
   khi chưa kiểm được; không sửa tệp G0, không ghi gate_params, không mở/chặn cổng.

Căn cứ: khung đặc trưng/lý do khoảng trống — Robinson KA et al. J Clin Epidemiol 2011;64(12):1325–30 (PMID 21937195,
doi:10.1016/j.jclinepi.2011.06.009), dùng nguyên bộ nhãn `g0_tong_hop.DAC_TRUNG_PICOS` / `LY_DO_KHOANG_TRONG`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set

try:  # stdout UTF-8 trên Windows
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except (AttributeError, ValueError):
    pass

BASE = Path(__file__).resolve().parent.parent
for _p in (str(BASE / "tools"), str(BASE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import api_claude_nc as API  # noqa: E402
import g0_tong_hop as GTH  # noqa: E402
import kiem_noi_dung_trich_dan as KND  # noqa: E402
import kiem_tong_quan_g0_api as KTQ  # noqa: E402

NGUON = "engine_khoang_trong"
TEN_BAO_CAO = "G0_AI_KHOANG_TRONG_{s}"
DAT, CHUA_DAT, CHUA_DO = "DAT", "CHUA_DAT", "CHUA_DO"
O_DAT, O_CHUA_DAT, O_CHUA_DO = "dat", "chua_dat", "chua_do"
MA_THOAT = {DAT: 0, CHUA_DAT: 1, CHUA_DO: 2}
#: Năm bậc cách đều (thang nội bộ) — thứ tự lấy đúng `GTH.MUC_NOVELTY` (cao → thấp).
DIEM_MUC = {m: 100 - 25 * i for i, m in enumerate(GTH.MUC_NOVELTY)}
TRANG_THAI_DU = frozenset({"day_du", "khong_ap_dung"})
PMID_RE = re.compile(r"PMID[:\s]*(\d{6,9})", re.IGNORECASE)
SO_BAI_TOI_DA = 80
MAX_TOKENS_AI = API.MAX_TOKENS_KIEM  # suy nghĩ tính chung vào trần
TOKEN_RA_CHU_UOC = 1500  # phần chữ trả lời; suy nghĩ cộng thêm ở `API.uoc_token_ra`

HE_THONG_AI = (
    "Bạn là nhà phương pháp học tổng quan y văn, đọc ĐỘC LẬP tập bài mà nhóm nghiên cứu đã tìm ở bước xác định câu "
    "hỏi (G0). Nhiệm vụ: (1) đề xuất các KHOẢNG TRỐNG nghiên cứu mà chính tập bài này cho thấy, so với PICO đã chốt; "
    "(2) đánh giá MỨC TÍNH MỚI của câu hỏi. Quy tắc: chỉ dựa vào abstract được giao; mỗi khoảng trống phải có ít nhất "
    "một định danh căn cứ lấy ĐÚNG NGUYÊN VĂN từ danh sách được giao («PMID 123…» hoặc «doi:10…»); không có căn cứ "
    "thì không nêu — KHÔNG bịa khoảng trống cho có. «dac_trung» chọn một trong: " + ", ".join(GTH.DAC_TRUNG_PICOS)
    + ". «ly_do» chọn một trong: " + ", ".join(GTH.LY_DO_KHOANG_TRONG) + " (khung Robinson 2011). «muc» tính mới "
    "chọn một trong (cao → thấp): " + ", ".join(GTH.MUC_NOVELTY) + ". phat_bieu và ly_do ≤ 60 từ tiếng Việt. Trả "
    'DUY NHẤT JSON: {"khoang_trong":[{"dac_trung":"…","ly_do":"…","phat_bieu":"…","dinh_danh":["PMID 1"]}],'
    '"tinh_moi":{"muc":"…","ly_do":"…","dinh_danh":["PMID 1"]}}'
)


def _o(ket: str, can_cu: str) -> Dict[str, str]:
    return {"ket": ket, "can_cu": can_cu}


def _ket_tong(cac_ket: Sequence[str]) -> str:
    if not cac_ket:
        return CHUA_DO
    if O_CHUA_DAT in cac_ket:
        return CHUA_DAT
    if O_CHUA_DO in cac_ket:
        return CHUA_DO
    return DAT


def _pmid_trong(*van: Any) -> Set[str]:
    ra: Set[str] = set()
    for v in van:
        ra |= set(PMID_RE.findall(json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v))
    return ra


def tap_pmid_g0(th: Mapping[str, Any], kt: Optional[Mapping[str, Any]] = None) -> Set[str]:
    """PMID thuộc tập tìm G0: bảng sàng lọc T3 + đoạn tổng hợp T3 + guideline T4 tự khai làm nền."""
    tap = {b["pmid"] for b in KTQ.bai_cua_g0(dict(th)) if b.get("pmid")}
    tap |= _pmid_trong(str(th.get("tong_hop") or ""), str(th.get("muc_bang_chung_sau_sang_loc") or ""))
    if kt:
        tap |= _pmid_trong(kt.get("guideline_lien_quan") or [])
    return tap


# ═══════════════════════════════════════════ 1. Điểm tính mới (tất định) ═══════════════════════════════════════════
def diem_tinh_moi(th: Optional[Mapping[str, Any]], kt: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Điểm tính mới 0–100 từ mức agent khai + năm phép kiểm nhất quán:
    KT1 mức khai thuộc MUC_NOVELTY · KT2 «moi_hoan_toan» không đi cùng tổng quan làm nền hay bài liên quan trực tiếp ·
    KT3 mọi PMID nêu trong phát biểu/lý do/ý nghĩa/tổng quan làm nền thuộc tập tìm G0 · KT4 khoảng trống có đặc trưng
    (loai_khoang_trong) và lý do (ly_do_khoang_trong) · KT5 PubMed, ClinicalTrials.gov, WHO ICTRP đã tra đủ (tra một
    phần chỉ đạt khi có giải thích minh bạch ở ghi_chu_trang_thai_nguon)."""
    if not kt:
        return {"ket": CHUA_DO, "diem": None, "muc": None, "kiem": {}, "tom_tat": "chưa có G0-T4 (khoảng trống)"}
    nv = kt.get("muc_novelty") if isinstance(kt.get("muc_novelty"), Mapping) else {}
    muc = str(nv.get("muc") or "")
    k: Dict[str, Dict[str, str]] = {}
    k["KT1_muc_hop_le"] = (_o(O_DAT, f"mức «{muc}»") if muc in DIEM_MUC
                           else _o(O_CHUA_DAT, f"mức «{muc or 'trống'}» không thuộc {', '.join(GTH.MUC_NOVELTY)}"))
    bai = KTQ.bai_cua_g0(dict(th)) if th else []
    nen = [str(x) for x in ((kt.get("tong_quan_lam_nen") or {}).get("pmid") or []) if str(x).strip()] \
        if isinstance(kt.get("tong_quan_lam_nen"), Mapping) else []
    truc_tiep = [b for b in bai if b.get("lien_quan") == "truc_tiep"]
    if muc == "moi_hoan_toan" and (nen or truc_tiep):
        k["KT2_moi_hoan_toan"] = _o(O_CHUA_DAT, f"khai «mới hoàn toàn» nhưng có {len(nen)} tổng quan làm nền và "
                                                 f"{len(truc_tiep)} bài liên quan trực tiếp trong tập G0")
    else:
        k["KT2_moi_hoan_toan"] = _o(O_DAT, "mức khai không mâu thuẫn với tổng quan làm nền / bài trực tiếp")
    if th is None:
        k["KT3_pmid_trong_tap"] = _o(O_CHUA_DO, "chưa có G0-T3 để đối chiếu PMID")
    else:
        tap = tap_pmid_g0(th, kt)
        nhac = _pmid_trong(str(kt.get("phat_bieu_khoang_trong") or ""), kt.get("ly_do_khoang_trong") or [],
                           str(nv.get("y_nghia") or "")) | set(nen)
        ngoai = sorted(nhac - tap)
        k["KT3_pmid_trong_tap"] = (_o(O_CHUA_DAT, "PMID ngoài tập tìm G0: " + ", ".join(ngoai[:6])) if ngoai
                                   else _o(O_DAT, f"{len(nhac)} PMID nêu đều thuộc tập tìm G0"))
    loai = [x for x in (kt.get("loai_khoang_trong") or []) if x in GTH.LOAI_KHOANG_TRONG]
    ly_do = [x for x in (kt.get("ly_do_khoang_trong") or []) if isinstance(x, Mapping)
             and x.get("ly_do") in GTH.LY_DO_KHOANG_TRONG]
    k["KT4_dac_trung_ly_do"] = (_o(O_DAT, f"{len(loai)} đặc trưng · {len(ly_do)} lý do") if loai and ly_do
                                else _o(O_CHUA_DAT, "khoảng trống thiếu đặc trưng (loai_khoang_trong) hoặc lý do "
                                                    "theo Robinson 2011 (ly_do_khoang_trong)"))
    tt = kt.get("trang_thai_nguon") if isinstance(kt.get("trang_thai_nguon"), Mapping) else {}
    thieu = [f"{n}={tt.get(n) or 'trống'}" for n in GTH.NGUON_BAT_BUOC if tt.get(n) not in TRANG_THAI_DU]
    chi_partial = all(tt.get(n) in TRANG_THAI_DU or tt.get(n) == "partial" for n in GTH.NGUON_BAT_BUOC)
    if not thieu:
        k["KT5_nguon_du"] = _o(O_DAT, "PubMed, ClinicalTrials.gov, WHO ICTRP đã tra đủ")
    elif chi_partial and str(kt.get("ghi_chu_trang_thai_nguon") or "").strip():
        # tra một phần NHƯNG đã khai minh bạch phần thiếu ⇒ không đỏ; nêu rõ để PI cân nhắc khi chốt mức tính mới
        k["KT5_nguon_du"] = _o(O_DAT, "tra một phần có giải thích (" + ", ".join(thieu) + ") — PI cân nhắc khi chốt")
    else:
        k["KT5_nguon_du"] = _o(O_CHUA_DAT, "nguồn chưa tra đủ: " + ", ".join(thieu)
                               + " (không có giải thích) — mức tính mới chưa chắc")
    diem = DIEM_MUC.get(muc)
    ket = _ket_tong([v["ket"] for v in k.values()])
    tom = (f"điểm tính mới {diem if diem is not None else '—'}/100 (mức «{muc or 'trống'}», thang nội bộ 5 bậc); "
           f"{sum(1 for v in k.values() if v['ket'] == O_DAT)}/{len(k)} phép kiểm nhất quán đạt")
    return {"ket": ket, "diem": diem, "muc": muc or None, "kiem": k, "tom_tat": tom}


# ═══════════════════════════════════ 2. AI đề xuất khoảng trống + tính mới ═════════════════════════════════════════
def loi_nhan_ai(bai: Sequence[Mapping[str, Any]], tai_lieu: Mapping[str, Mapping], pico: str) -> str:
    khoi = []
    for b in bai:
        dd = KTQ.dinh_danh(dict(b))
        r = tai_lieu.get(dd)
        if r:
            loai = ", ".join(r.get("publication_types") or []) or "không ghi"
            khoi.append(f"[{dd}] {r.get('title', '')}\nLoại xuất bản: {loai}\nAbstract:\n{r.get('abstract', '')}")
    return "PICO ĐÃ CHỐT:\n" + (pico or "(không có)") + "\n\nTẬP BÀI G0:\n\n" + "\n\n---\n\n".join(khoi)


def kiem_ai(dl: Any, tai_lieu: Mapping[str, Mapping], kt: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Máy kiểm lại câu trả lời của model. Khoảng trống: nhãn hợp lệ + mọi định danh thuộc tập đã giao ⇒ «co_can_cu»,
    ngược lại «khong_xac_minh» (giữ lại để PI thấy, không tính). Tính mới: so bậc với mức agent khai."""
    dl = dl if isinstance(dl, dict) else {}
    hop_le = set(tai_lieu)
    kt_ai: List[Dict[str, Any]] = []
    for g in dl.get("khoang_trong") or []:
        if not isinstance(g, dict):
            continue
        dd = [str(x).strip() for x in (g.get("dinh_danh") or []) if str(x).strip()]
        loi: List[str] = []
        if g.get("dac_trung") not in GTH.DAC_TRUNG_PICOS:
            loi.append(f"đặc trưng lạ «{g.get('dac_trung')}»")
        if g.get("ly_do") not in GTH.LY_DO_KHOANG_TRONG:
            loi.append(f"lý do lạ «{g.get('ly_do')}»")
        if not dd:
            loi.append("không có định danh căn cứ")
        ngoai = [x for x in dd if x not in hop_le]
        if ngoai:
            loi.append("định danh ngoài tập được giao: " + ", ".join(ngoai[:4]))
        kt_ai.append({"dac_trung": g.get("dac_trung"), "ly_do": g.get("ly_do"),
                      "phat_bieu": str(g.get("phat_bieu") or "")[:600], "dinh_danh": dd,
                      "trang_thai": "khong_xac_minh" if loi else "co_can_cu", "loi": loi})
    tm = dl.get("tinh_moi") if isinstance(dl.get("tinh_moi"), dict) else {}
    muc_ai = tm.get("muc")
    muc_agent = str(((kt or {}).get("muc_novelty") or {}).get("muc") or "")
    so_sanh = "khong_so_duoc"
    if muc_ai in GTH.MUC_NOVELTY and muc_agent in GTH.MUC_NOVELTY:
        lech = abs(GTH.MUC_NOVELTY.index(muc_ai) - GTH.MUC_NOVELTY.index(muc_agent))
        so_sanh = "khop" if lech == 0 else ("gan" if lech == 1 else "lech")
    dd_tm = [str(x).strip() for x in (tm.get("dinh_danh") or []) if str(x).strip()]
    tinh_moi = {"muc": muc_ai if muc_ai in GTH.MUC_NOVELTY else None, "muc_agent": muc_agent or None,
                "so_voi_agent": so_sanh, "ly_do": str(tm.get("ly_do") or "")[:600], "dinh_danh": dd_tm,
                "dinh_danh_ngoai_tap": [x for x in dd_tm if x not in hop_le]}
    da_khai = set(((kt or {}).get("dac_trung_picos") or {}).keys()) if isinstance((kt or {}).get("dac_trung_picos"),
                                                                                  Mapping) else set()
    them = sorted({g["dac_trung"] for g in kt_ai if g["trang_thai"] == "co_can_cu" and g["dac_trung"] not in da_khai})
    can_xem = sum(1 for g in kt_ai if g["trang_thai"] == "khong_xac_minh") + (1 if so_sanh == "lech" else 0) \
        + (1 if tinh_moi["dinh_danh_ngoai_tap"] else 0) + len(them)
    return {"khoang_trong_ai": kt_ai, "tinh_moi_ai": tinh_moi, "de_xuat_them": them, "can_pi_xem": can_xem}


def ai_khoang_trong(th: Mapping[str, Any], kt: Optional[Mapping[str, Any]], tai_lieu: Mapping[str, Mapping],
                    pico: str, *, model: str, client: Any = None) -> Dict[str, Any]:
    """MỘT lượt gọi API (JSON hỏng ⇒ gửi lại tối đa `KND.SO_LAN_THU_JSON_HONG` lần) + máy kiểm lại."""
    bai = [b for b in KTQ.bai_cua_g0(dict(th)) if KTQ.dinh_danh(b) in tai_lieu][:SO_BAI_TOI_DA]
    noi_dung = loi_nhan_ai(bai, tai_lieu, pico)
    tk: Dict[str, int] = {"token_vao": 0, "token_ra": 0}
    dl: Any = None
    for lan in range(KND.SO_LAN_THU_JSON_HONG):
        kq = API.goi(noi_dung, he_thong=HE_THONG_AI, model=model, max_tokens=MAX_TOKENS_AI, effort=API.EFFORT_KIEM,
                     client=client, nguon=NGUON)
        tk["token_vao"] += kq.token_vao
        tk["token_ra"] += kq.token_ra
        try:
            dl = API.doc_json(kq.van_ban)
            break
        except API.KetQuaHong:
            if lan + 1 >= KND.SO_LAN_THU_JSON_HONG:
                raise
    ra = kiem_ai(dl, {KTQ.dinh_danh(b): tai_lieu[KTQ.dinh_danh(b)] for b in bai}, kt)
    ra["thong_ke"] = {**tk, "so_bai_giao": len(bai)}
    return ra


def _uoc(th: Mapping[str, Any], pico: str, model: str) -> Dict[str, Any]:
    bai = KTQ.bai_cua_g0(dict(th))[:SO_BAI_TOI_DA]
    vao = API.uoc_token(HE_THONG_AI) + API.uoc_token(pico) + len(bai) * KND.TOKEN_MOI_ABSTRACT
    return {"so_bai": len(bai), "so_luot_goi": 1,
            "uoc_tinh": API.in_chi_phi(vao, API.uoc_token_ra(TOKEN_RA_CHU_UOC, 1), model)}


def bao_cao_md(study: str, kq: Mapping[str, Any], model: str, luc: str) -> str:
    d = [f"# AI đề xuất khoảng trống + tính mới (G0) — {study}", "",
         f"Lượt: {luc} · model `{model}` · tư vấn, KHÔNG sửa G0 · Cần bác sĩ kiểm chứng.", "",
         "| # | Đặc trưng | Lý do | Phát biểu | Định danh | Trạng thái |", "|---|---|---|---|---|---|"]
    for i, g in enumerate(kq.get("khoang_trong_ai") or [], 1):
        d.append(f"| {i} | {g['dac_trung']} | {g['ly_do']} | {g['phat_bieu']} | {', '.join(g['dinh_danh'])} | "
                 f"{g['trang_thai']}" + (f" ({'; '.join(g['loi'])})" if g["loi"] else "") + " |")
    tm = kq.get("tinh_moi_ai") or {}
    d += ["", f"**Tính mới:** AI «{tm.get('muc')}» · agent «{tm.get('muc_agent')}» ⇒ {tm.get('so_voi_agent')}. "
              f"{tm.get('ly_do', '')}",
          "", "**AI đề xuất thêm đặc trưng (có căn cứ, agent chưa khai):** "
              + (", ".join(kq.get("de_xuat_them") or []) or "không"),
          "", f"**Cần PI xem:** {kq.get('can_pi_xem', 0)} mục."]
    return "\n".join(d) + "\n"


# ═══════════════════════════════════════════════════ CLI ═══════════════════════════════════════════════════════════
def main(argv: Optional[Sequence[str]] = None, client: Any = None, lay=None, lay_doi=None, goc: Path = BASE) -> int:
    ap = argparse.ArgumentParser(description="Engine khoảng trống & tính mới: điểm tất định + AI đề xuất (chạy khô)")
    ap.add_argument("engine", choices=("diem", "ai"))
    ap.add_argument("--study", required=True)
    ap.add_argument("--goi-api", action="store_true", help="(ai) lấy abstract + GỌI Claude API (tính phí)")
    ap.add_argument("--model", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.study):
        print("❌ --study chỉ nhận chữ/số/._-")
        return 3
    out = Path(goc) / "exports" / a.study
    th, loi_th = GTH.doc(out, GTH.TEP_TONG_HOP, a.study)
    kt, loi_kt = GTH.doc(out, GTH.TEP_KHOANG_TRONG, a.study)
    if a.engine == "diem":
        kq = diem_tinh_moi(th, kt)
        if loi_kt or loi_th:
            kq["loi_doc"] = [x for x in (loi_th, loi_kt) if x]
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            dau = {DAT: "🟢", CHUA_DAT: "🔴", CHUA_DO: "⚪"}[kq["ket"]]
            print(f"{dau} Tính mới: {kq['ket']} — {kq['tom_tat']}")
            for ma, v in kq["kiem"].items():
                if v["ket"] != O_DAT:
                    print(f"   {ma}: {v['ket']} — {v['can_cu']}")
            print("Cần bác sĩ kiểm chứng.")
        return MA_THOAT[kq["ket"]]
    if loi_th or not th:
        print(f"⚪ Không chạy được: {loi_th or GTH.TEP_TONG_HOP.format(study=a.study) + ' chưa có'} (G0-T3).")
        return 2
    try:
        model = API.chon_model(a.model)
    except API.LoiApi as exc:
        print(f"❌ {exc}")
        return 3
    pico = KTQ.pico_da_chot(out)
    if not a.goi_api:
        kh = {"study": a.study, **_uoc(th, pico, model), "pico": bool(pico), "co_khoang_trong_agent": bool(kt)}
        print(json.dumps(kh, ensure_ascii=False, indent=1) if a.json else
              f"CHẠY KHÔ — {a.study}: giao {kh['so_bai']} bài G0 + PICO ({'có' if pico else 'KHÔNG'}); "
              f"{kh['so_luot_goi']} lượt gọi · ước {kh['uoc_tinh']}. Gọi thật: thêm --goi-api (tính phí, cần bác sĩ "
              "duyệt chi).")
        return 0
    bai = KTQ.bai_cua_g0(th)[:SO_BAI_TOI_DA]
    try:
        tai_lieu, ly_do_tl = KTQ.lay_abstract_bai(bai, lay, lay_doi)
    except Exception as exc:  # noqa: BLE001 — mạng/NCBI: không kết luận gì
        print(f"⚪ Không lấy được abstract: {type(exc).__name__}: {exc}")
        return 2
    if not tai_lieu:
        print("⚪ Không bài nào có abstract dùng được — KHÔNG chạy được (không phải «không có khoảng trống»).")
        return 2
    try:
        kq = ai_khoang_trong(th, kt, tai_lieu, pico, model=model, client=client)
    except API.ThieuKhoa as exc:
        print(f"⚪ {exc}")
        return 2
    except API.HetNganSach as exc:
        print(f"⛔ {exc}")
        return 2
    except API.LoiApi as exc:
        print(f"⚪ Lượt gọi API lỗi: {exc}")
        return 2
    luc = dt.datetime.now().isoformat(timespec="seconds")
    ra_dir = out / "kiem_may_api"
    ra_dir.mkdir(parents=True, exist_ok=True)
    ten = TEN_BAO_CAO.format(s=a.study)
    (ra_dir / f"{ten}.md").write_text(bao_cao_md(a.study, kq, model, luc), encoding="utf-8", newline="\n")
    (ra_dir / f"{ten}.json").write_text(json.dumps(
        {"schema": "engine_khoang_trong/v1", "study": a.study, "luc": luc, "model": model, "pico": pico, **kq,
         "bai_khong_dung": ly_do_tl, "luu_y": API.DISCLAIMER}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    API.ghi_nhat_ky_api("ok", "", len(kq["khoang_trong_ai"]), NGUON)
    print(f"{'🟠' if kq['can_pi_xem'] else '🟢'} {kq['can_pi_xem']} mục cần PI xem · báo cáo "
          f"{(ra_dir / (ten + '.md')).as_posix()}")
    return 1 if kq["can_pi_xem"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
