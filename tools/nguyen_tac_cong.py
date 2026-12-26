#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NGUYÊN TẮC RIÊNG TỪNG CỔNG G0–G10 + nguyên tắc «xác nhận chỉ là bước thông qua» (30/11/2026).

VÌ SAO CÓ. Bác sĩ dặn 30/11/2026: «Hãy đảm bảo mỗi cổng đều phải xây dựng nguyên tắc riêng ngoài nguyên tắc chung»,
rồi DUYỆT nguyên văn 58 nguyên tắc của dự thảo kèm lời: «…một số cổng vấn đề cần tôi xác nhận hãy đảm bảo tất cả đã được
hoàn thiện tốt nhất, sự trung thực tuyệt đối và việc xác nhận chỉ là bước giúp vấn đề được thông qua». Công cụ này biến
văn bản đã duyệt thành thứ MÁY ĐO ĐƯỢC:

  • Dữ liệu: `config/nguyen_tac_cong.json` — mỗi nguyên tắc có mã `NTC-GN-k`, nội dung, căn cứ, các TIÊU CHÍ MÁY của bộ
    chấm cổng đo nó, nguyên tắc chung nó cụ thể hoá, và phân vai (bác sĩ chốt đề tài/mục tiêu/số liệu thật — hệ làm phần
    còn lại). Nội dung bị KHOÁ bằng băm `BAM_DA_DUYET`: ai sửa chữ mà chưa có bác sĩ duyệt lại ⇒ test đỏ.
  • `kiem-phu` (CI): mọi tiêu chí trong `hoi_dong_cong.PHAN_CONG` thuộc ≥ 1 nguyên tắc; không mã lạ; không trùng mã;
    mỗi cổng có nguyên tắc; mỗi nguyên tắc có căn cứ + phân vai; nguyên tắc chung hợp lệ.
  • `cham` (sống, chỉ đọc): rollup mỗi nguyên tắc 🟢 mọi tiêu chí đạt · 🔴 có tiêu chí CHẶN · 🟡 chờ người/cần xem ·
    ⚪ chưa đo được (không có tiêu chí máy, hoặc bộ chấm không phát tiêu chí đó) — ⚪ KHÔNG BAO GIỜ tính xanh.
  • `trinh-ky` (nguyên tắc NTC-XN): cổng chỉ ĐƯỢC TRÌNH người có thẩm quyền khi phần của hệ đã hoàn thiện
    (`hoi_dong_cong.trach_nhiem` = AGENT_XONG_CHO_NGUOI, không còn hội đồng treo việc), MỌI nguyên tắc riêng của cổng
    đã đo được (⚪ là việc hệ phải xây — không đẩy sang người ký), vết kiểm toán/sổ khoá không hỏng, không còn CAPA mức
    chính/nghiêm trọng mở ở cổng này hay cổng trước. Gói ký kèm mục TRUNG THỰC (sổ khoá chưa khởi tạo, chất lượng chưa
    được hội đồng đánh giá chéo — hội đồng là tư vấn nên chỉ nêu). Mã thoát 0 = được trình / đã xác nhận / bác sĩ đã
    cho qua · 3 = CHẶN (thông báo bác sĩ) · 2 = không đo được.
  • QUYỀN QUYẾT ĐỊNH (bác sĩ 30/11/2026: «Khi cổng chặn hãy thông báo, việc mở cổng, cho qua cổng là quyền quyết định
    của tôi»): khi chặn, công cụ THÔNG BÁO lý do — không tự mở, không tự cho qua. `cho-qua` chỉ GHI NGUYÊN VĂN quyết
    định bác sĩ đã nói trong chat vào vết kiểm toán (sự kiện QUYET_DINH_BAC_SI), gắn với ĐÚNG bộ lý do chặn lúc đó
    (băm); lý do chặn đổi ⇒ quyết định cũ không còn áp, phải báo lại. `thong-bao` liệt kê cổng đang chặn của mọi đề tài.

Công cụ KHÔNG ký, KHÔNG đổi bộ chấm cổng cứng/approve_gate, KHÔNG ghi gì vào exports ngoài thư mục qms/.

  • `ba-truc` (01/12/2026 — bác sĩ: «Không cho phép bất kỳ nghiên cứu nào chuyển sang bước tiếp theo cho đến khi bước
    hiện tại đáp ứng đầy đủ các tiêu chuẩn khoa học, đạo đức và chất lượng đã được định nghĩa trước, đồng thời mọi
    quyết định phải có khả năng giải thích và truy vết.»): xếp từng lý do chặn của `trinh-ky` vào ĐÚNG MỘT trục —
    khoa học (tiêu chí bộ chấm cổng / việc hệ / cổng tiền đề) · đạo đức & nguyên tắc (nguyên tắc riêng NTC-GN-k đỏ
    hoặc chưa đo được) · chất lượng (sổ khoá, CAPA, vết kiểm toán, hội đồng treo). `approve_gate._chot_ba_truc` gọi
    `kiem_ba_truc(..., ghi_vet=True)` TRƯỚC khi ký mọi cổng G0–G10: còn lý do ở bất kỳ trục nào ⇒ TỪ CHỐI ký; mỗi lần
    kiểm (cho ký hay từ chối) để lại MỘT sự kiện GHI_CHU trong vết kiểm toán băm chuỗi (truy vết); không ghi được vết
    ⇒ không ký (fail-closed). Ngoại lệ duy nhất: bác sĩ đã `cho-qua` đúng bộ lý do hiện tại (quyền của bác sĩ).

Lệnh:
  python3 tools/nguyen_tac_cong.py kiem-phu
  python3 tools/nguyen_tac_cong.py xem [--cong G4]
  python3 tools/nguyen_tac_cong.py cham --study <mã> [--cong G4] [--json]
  python3 tools/nguyen_tac_cong.py trinh-ky --study <mã> --cong G4 [--json]
  python3 tools/nguyen_tac_cong.py ba-truc --study <mã> --cong G4 [--json]   # chỉ đọc, không ghi vết
  python3 tools/nguyen_tac_cong.py thong-bao [--study <mã>]
  python3 tools/nguyen_tac_cong.py cho-qua --study <mã> --cong G4 --ma <mã-bác-sĩ> --loi "<nguyên văn lời bác sĩ>"
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qms_chung as Q  # noqa: E402
import thu_muc_test_exports as TMTE  # noqa: E402

TEP = Q.BASE / "config" / "nguyen_tac_cong.json"
SCHEMA = "nguyen_tac_cong/v1"
# Băm nội dung ĐÃ ĐƯỢC BÁC SĨ DUYỆT (30/11/2026). Chỉ đổi khi bác sĩ duyệt lại văn bản mới — ghi lời duyệt vào
# `duyet` của tệp dữ liệu trong cùng commit.
# 30/11/2026 (lần 2): bác sĩ duyệt ánh xạ 4 chốt máy mới (NTC-G2-6/G5-6/G6-5/G7-6) — nguyên văn ở khối «duyet_anh_xa».
# 01/12/2026: bác sĩ duyệt ánh xạ chốt của lớp biến thể thiết kế (NTC-G1-4 += G1-AUTO-02f · NTC-G4-2 += G4-AUTO-16) —
# bản ghi thứ hai của «duyet_anh_xa».
# 04/12/2026: bác sĩ duyệt ánh xạ NTC-G1-2 += G1-AUTO-08 (sổ rủi ro phủ khâu phân tích + khâu sai lệch) — bản ghi thứ
# ba của «duyet_anh_xa».
# 05/12/2026: bác sĩ duyệt phương án (b) của gói quyết định cổng G6 — phần NTC-G6-1 += G6-AUTO-13 (chạy trọn SAP) ·
# G6-AUTO-14 (nguồn gốc dữ liệu khoá) — bản ghi thứ tư của «duyet_anh_xa».
# 05/12/2026 (cùng lời duyệt phương án (b)): NTC-G6-3 += G6-AUTO-16 (đa so sánh khớp SAP §8) — bản ghi thứ năm.
# 05/12/2026 (cùng lời duyệt phương án (b), phần (ii)): THÊM NTC-G6-6 «Giả định của phương pháp được kiểm và xử lý theo
# SAP» kèm G6-AUTO-15 (58 → 59 nguyên tắc riêng) — bản ghi thứ sáu.
# 05/12/2026 (cùng lời duyệt phương án (b)): NTC-G6-4 += G6-AUTO-17 (Đ5a — tái chạy tất định trên bản sao tạm) — bản ghi
# thứ bảy; kiểm chéo SPSS/R (Đ5b) giữ vai tư vấn.
# 08/12/2026: bác sĩ duyệt phương án (b) của gói quyết định cổng G0 («(b) Duyệt (i)+(ii)+(iii) (Recommended)») — (i)
# NTC-G0-2 += G0-AUTO-09 · (ii) sửa chữ NTC-G0-1 thành khung câu hỏi theo loại đề tài · (iii) THÊM NTC-G0-6 (COMET) kèm
# G0-HUMAN-09 (59 → 60 nguyên tắc riêng) — bản ghi thứ tám đến mười; (iv) GRIPP2 không duyệt.
# 08/12/2026: bác sĩ duyệt «duyệt A» gói NTD-00 (báo cáo khoá cổng G5) — THÊM NTC-G5-7 (giữ mù: rà soát + khoá trước
# gỡ mù, G5-AUTO-15) và NTC-G5-8 (thẩm định hệ thống thu thập trước khi dùng, G5-AUTO-16); 60 → 62 nguyên tắc riêng —
# bản ghi thứ mười một và mười hai (gộp sau G0, băm tính lại trên nội dung hợp nhất).
# 12/12/2026: bác sĩ duyệt «Duyệt cả ba» (gói GOI-QUYET-DINH-KHUNG-NGUYEN-TAC-TOI-CAO_20261212) — THÊM khung_cong G0–G10
# (YC-15: 1 nguyên tắc tối cao + 3–7 vận hành chọn nguyên chữ + hướng hoàn thiện), anh_xa_khung_bac_si G1–G10 và
# nguyen_tac_xuyen_suot 5 nguyên tắc (YC-16); không đổi chữ nguyên tắc riêng nào. Vết duyệt ở khoá «duyet_khung».
# 13/12/2026: bác sĩ duyệt «TQ-11 duyệt (a)» (gói GOI-QUYET-DINH-HOAN-THIEN-CONG-DOC-LAP_20261213) — thay
# khung_cong.Gx.huong_hoan_thien G0–G10 bằng chữ đề xuất của gói (việc đã xong theo đo 13/12 rút khỏi danh sách); bản
# ghi thứ hai của «duyet_khung». Không đổi nguyên tắc tối cao, vận hành, riêng hay ánh xạ.
# 14/12/2026: bác sĩ duyệt «TQ-11 G8 duyệt A» (gói GOI-QUYET-DINH-NTC-G8-1-PHAN-BIEN-API_20261213) — sửa chữ NTC-G8-1
# (ten + noi_dung: bản nhận xét của người phản biện thật HOẶC của lượt phản biện Claude API có tệp nguồn gốc kiểm được;
# máy KHÔNG ký thay), khung_cong.G8.toi_cao và khung_cong.G8.huong_hoan_thien[0] theo nguyên văn bảng §3 của gói; bản
# ghi thứ mười ba của «duyet_anh_xa» và thứ ba của «duyet_khung». Không đổi mã, căn cứ, tiêu chí hay ánh xạ.
# 16/12/2026: bác sĩ duyệt «Duyệt nguyên văn (Recommended)» (gói GOI-QUYET-DINH-ANH-XA-G5-AUTO-17-G6-AUTO-18_20261216,
# TQ-11) — NTC-G5-5 += G5-AUTO-17 (DAMOCLES: sổ khuyến nghị DMC trước khoá dữ liệu) · NTC-G6-5 += G6-AUTO-18 (ROB-ME:
# nguy cơ sai lệch do thiếu bằng chứng của phép gộp); bản ghi thứ mười bốn của «duyet_anh_xa». Không đổi chữ nguyên tắc.
BAM_DA_DUYET = "cc1fabd5c583b189c36ff629b08a1f07bc8773f4b737e336730f28075aae914b"
MA_XN = "NTC-XN"
TRANG_THAI_KHOA_CAPA = ("nghiem_trong", "chinh")

XANH, DO, VANG, XAM = "🟢", "🔴", "🟡", "⚪"
# Tiêu chí bộ chấm CHỈ PHÁT khi điều kiện của đề tài thoả — vắng mặt = KHÔNG ÁP DỤNG, không phải «chưa đo». Mỗi mục phải
# có căn cứ trong mã bộ chấm (test kiểm tiêu chí có thật). Nguyên tắc mà KHÔNG tiêu chí nào được phát vẫn là ⚪.
TIEU_CHI_CO_DIEU_KIEN = {
    "G1-AUTO-02e": "chỉ phát khi đề tài khai thiết kế hỗn hợp (gate_params.G1.mixed_methods) — g1_quality_gate.py",
    "G1-AUTO-02f": "chỉ phát khi đề tài khai biến thể thiết kế ngoài 8 mã (gate_params.G1.bien_the_thiet_ke) — "
                   "g1_quality_gate.py",
    "G4-AUTO-16": "chỉ phát khi đề tài khai biến thể thiết kế ngoài 8 mã (gate_params.G1.bien_the_thiet_ke) — "
                  "g4_quality_gate.py",
}


def doc(tep: Path = TEP) -> Dict[str, Any]:
    d = Q.doc_json(tep)
    if d.get("schema") != SCHEMA:
        raise ValueError(f"{tep}: schema phải là {SCHEMA}")
    return d


def bam_noi_dung(d: Dict[str, Any]) -> str:
    """Băm phần NỘI DUNG (mọi khoá trừ lời mô tả tệp) — đổi một chữ của nguyên tắc ⇒ băm đổi."""
    return Q.bam({k: v for k, v in d.items() if k != "mo_ta"})


def cua_cong(gate: str, d: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    return list(((d or doc()).get("cong") or {}).get(gate) or [])


def tra(ma: str, d: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    d = d or doc()
    for nt in d.get("nguyen_tac_xuyen_cong") or []:
        if nt["ma"] == ma:
            return nt
    for ds in (d.get("cong") or {}).values():
        for nt in ds:
            if nt["ma"] == ma:
                return nt
    return None


def tat_ca_ma(d: Optional[Dict[str, Any]] = None) -> List[str]:
    d = d or doc()
    return [nt["ma"] for ds in d["cong"].values() for nt in ds] + [nt["ma"] for nt in d.get("nguyen_tac_xuyen_cong")
                                                                   or []]


def kiem_phu(d: Optional[Dict[str, Any]] = None, phan_cong: Optional[Dict[str, Any]] = None) -> List[str]:
    """Lỗi phủ/hợp lệ (rỗng = đạt). `phan_cong` mặc định = `hoi_dong_cong.PHAN_CONG` (nguồn mã tiêu chí của bộ chấm)."""
    d = d or doc()
    if phan_cong is None:
        import hoi_dong_cong as HD  # noqa: PLC0415

        phan_cong = HD.PHAN_CONG
    loi: List[str] = []
    chung = set(d.get("nguyen_tac_chung") or {})
    if len(chung) != 8:
        loi.append(f"nguyên tắc chung phải đủ 8 (đang {len(chung)})")
    ma_da_thay: set = set()
    for g in Q.CONG:
        ds = (d.get("cong") or {}).get(g) or []
        if not ds:
            loi.append(f"{g}: chưa có nguyên tắc riêng nào")
        tc_cong = set(phan_cong.get(g) or {})
        dung: set = set()
        for nt in ds:
            ma = nt.get("ma")
            if not isinstance(ma, str) or not ma.startswith(f"NTC-{g}-"):
                loi.append(f"{g}: mã nguyên tắc sai khuôn {ma!r} (NTC-{g}-k)")
            if ma in ma_da_thay:
                loi.append(f"{g}: trùng mã nguyên tắc {ma}")
            ma_da_thay.add(ma)
            for k in ("ten", "noi_dung", "can_cu", "ai_lam"):
                if not Q.co_noi_dung(nt.get(k)):
                    loi.append(f"{ma}: thiếu {k}")
            la_chung = sorted(set(nt.get("chung") or []) - chung)
            if not nt.get("chung") or la_chung:
                loi.append(f"{ma}: nguyên tắc chung phải ≥ 1 và thuộc {sorted(chung)} (lạ: {la_chung})")
            tc = list(nt.get("tieu_chi") or [])
            if not tc and not str(nt.get("ai_lam") or "").startswith(XAM):
                loi.append(f"{ma}: không có tiêu chí máy thì phải khai rõ ⚪ (chưa đo được) ở ai_lam")
            dung |= set(tc)
        la = sorted(dung - tc_cong)
        thieu = sorted(tc_cong - dung)
        if la:
            loi.append(f"{g}: nguyên tắc trỏ tới tiêu chí KHÔNG có trong bộ chấm {la}")
        if thieu:
            loi.append(f"{g}: tiêu chí của bộ chấm chưa thuộc nguyên tắc nào {thieu}")
    xn = [nt for nt in d.get("nguyen_tac_xuyen_cong") or [] if nt.get("ma") == MA_XN]
    if not xn or not Q.co_noi_dung(xn[0].get("noi_dung")) or not Q.co_noi_dung(xn[0].get("do_bang")):
        loi.append(f"thiếu nguyên tắc xuyên cổng {MA_XN} (xác nhận chỉ là bước thông qua) hoặc thiếu phép đo")
    if not Q.co_noi_dung((d.get("duyet") or {}).get("loi_bac_si")):
        loi.append("thiếu bản ghi duyệt của bác sĩ (duyet.loi_bac_si)")
    return loi


def cham_nguyen_tac(ds: List[Dict[str, Any]], hang: List[Dict[str, Any]], do_duoc: bool) -> List[Dict[str, Any]]:
    """Rollup HÀM THUẦN: từ dòng tiêu chí của bộ chấm (`hoi_dong_cong.hang_tieu_chi`) ra màu từng nguyên tắc."""
    st = {r["id"]: r["status"] for r in hang}
    ra = []
    for nt in ds:
        tc = list(nt.get("tieu_chi") or [])
        if not tc:
            mau, ly = XAM, "chưa có phép đo bằng máy — hệ phải xây chốt (không tính xanh)"
        elif not do_duoc:
            mau, ly = XAM, "bộ chấm cổng không đo được lúc này"
        else:
            chan = [m for m in tc if st.get(m) == "BLOCK"]
            xem = [m for m in tc if st.get(m) == "REVIEW"]
            vang_mat = [m for m in tc if m not in st and m not in TIEU_CHI_CO_DIEU_KIEN]
            khong_ap_dung = [m for m in tc if m not in st and m in TIEU_CHI_CO_DIEU_KIEN]
            co_phat = [m for m in tc if m in st]
            if not co_phat:
                mau, ly = XAM, "bộ chấm chưa phát tiêu chí nào của nguyên tắc (" + ", ".join(tc) + ") — chưa đo được"
            elif chan:
                mau, ly = DO, "CHẶN: " + ", ".join(chan)
            elif xem:
                nguoi = [m for m in xem if "-HUMAN-" in m]
                mau, ly = VANG, ("chờ người xác nhận: " + ", ".join(nguoi) if nguoi and len(nguoi) == len(xem)
                                 else "cần xem: " + ", ".join(xem))
            elif vang_mat:
                mau, ly = XAM, "bộ chấm chưa phát tiêu chí " + ", ".join(vang_mat) + " (chưa đo được)"
            else:
                mau, ly = XANH, f"{len(co_phat)}/{len(co_phat)} tiêu chí đạt" + (
                    " · không áp dụng: " + ", ".join(khong_ap_dung) if khong_ap_dung else "")
        ra.append({"ma": nt["ma"], "ten": nt["ten"], "mau": mau, "ly_do": ly, "tieu_chi": tc})
    return ra


def cham_song(study: str, out_dir: Path, cong: Optional[List[str]] = None) -> Dict[str, List[Dict[str, Any]]]:
    import hoi_dong_cong as HD  # noqa: PLC0415

    d = doc()
    ra = {}
    for g in cong or list(Q.CONG):
        song = HD.cham_song(study, g, out_dir)
        hang = HD.hang_tieu_chi(song.get("_bao_cao"))
        ra[g] = cham_nguyen_tac(cua_cong(g, d), hang, song.get("status") is not None and bool(hang))
    return ra


def _phan_dinh_capa(qd: Path, gate: str) -> Tuple[List[str], List[str]]:
    """(lý do CHẶN, ghi chú trung thực). CAPA mở mức chặn có phạm vi chạm khâu ≤ `gate` chỉ CHẶN khi còn khắc phục dở ở
    khâu ≤ `gate` hoặc không phân định được (`capa.khau_khac_phuc_con_do` — fail-closed). Khắc phục ở khâu ≤ `gate` đã
    xong có căn cứ ⇒ không chặn `gate`, nhưng GHI vào trung thực (minh bạch: CAPA vẫn mở ở khâu sau). Chuỗi lý do chặn
    giữ NGUYÊN khuôn cũ (governor/chuan_khoa khớp tiền tố «CAPA »)."""
    import capa as C  # noqa: PLC0415

    den = set(Q.CONG[: Q.CONG.index(gate) + 1])
    chan: List[str] = []
    ghi_chu: List[str] = []
    for c in C.ds_capa(qd):
        if c.get("trang_thai") in ("DONG", "HUY") or c.get("muc_do") not in TRANG_THAI_KHOA_CAPA:
            continue
        cham = sorted(set((c.get("pham_vi") or {}).get("cong") or []) & den, key=Q.CONG.index)
        if not cham:
            continue
        if C.khau_khac_phuc_con_do(c, gate) == []:
            sau = C.khau_khac_phuc_sau(c, gate)
            ghi_chu.append(f"CAPA {c.get('ma')} ({c.get('muc_do')}, {c.get('trang_thai')}) còn mở nhưng mọi khắc "
                           f"phục ở khâu ≤ {gate} đã xong có căn cứ — không chặn {gate}; còn khắc phục ở "
                           f"{', '.join(sau) or 'không khâu nào (chờ đánh giá hiệu lực/đóng)'}")
            continue
        chan.append(f"CAPA {c.get('ma')} ({c.get('muc_do')}, {c.get('trang_thai')}) còn mở ở {', '.join(cham)}")
    return chan, ghi_chu


def _capa_chan(qd: Path, gate: str) -> List[str]:
    return _phan_dinh_capa(qd, gate)[0]


def trinh_ky(study: str, gate: str, out_dir: Path, *, trach: Optional[Dict[str, Any]] = None,
             nguyen_tac: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Nguyên tắc NTC-XN: được TRÌNH người có thẩm quyền chưa. Fail-closed — thiếu dữ kiện thì KHÔNG trình."""
    import so_khoa as K  # noqa: PLC0415
    import vet_kiem_toan as V  # noqa: PLC0415

    out_dir = Path(out_dir)
    if trach is None:
        import hoi_dong_cong as HD  # noqa: PLC0415

        trach = HD.trach_nhiem(study, gate, out_dir)
    if nguyen_tac is None:
        nguyen_tac = cham_song(study, out_dir, [gate])[gate]
    chan: List[str] = []
    trung_thuc: List[str] = []
    ket = trach.get("ket_luan")
    if ket == "KHONG_DO_DUOC":
        return {"gate": gate, "trang_thai": "KHONG_DO_DUOC", "duoc_trinh": False,
                "ly_do_chan": [f"bộ chấm {gate} không đo được — {trach.get('ly_do_khong_do') or 'không rõ'}"],
                "viec_cua_nguoi": [], "trung_thuc": [], "nguyen_tac": nguyen_tac}
    if ket == "AGENT_CON_VIEC":
        chan += [f"hệ còn việc: {r['id']} — {str(r.get('viec') or '')[:140]}"
                 for r in trach.get("agent_con_viec") or []]
    elif ket == "CHO_CONG_TRUOC":
        chan += [f"{TIEN_TO_CONG_TIEN_DE} {r['id']} — {str(r.get('viec') or '')[:140]}"
                 for r in trach.get("cho_cong_truoc") or []]
    elif ket == "CHUA_PHAN_CONG":
        chan.append("bộ chấm phát tiêu chí chưa gán trách nhiệm — lỗi hệ, sửa bảng phân công trước")
    elif ket not in ("AGENT_XONG_CHO_NGUOI", "DAT_TIEU_CHI"):
        chan.append(f"kết luận trách nhiệm lạ {ket!r}")
    if trach.get("hoi_dong_treo"):
        chan.append(f"hội đồng cổng còn việc treo ({trach['hoi_dong_treo'].get('trang_thai')}) — xử lý trước khi trình")
    chan += [f"nguyên tắc {n['ma']} đang ĐỎ: {n['ly_do']}" for n in nguyen_tac if n["mau"] == DO]
    qd = Q.thu_muc_qms(study, out_dir.parent.parent)
    ok, loi, _ = V.kiem_chuoi(qd)
    if not ok:
        chan.append(f"vết kiểm toán HỎNG: {loi[0]}")
    kk = K.kiem(qd, out_dir)
    chan += [f"sổ khoá: {x}" for x in kk["do"]]
    if kk.get("chua_chup") and not kk["do"]:
        trung_thuc.append("sổ khoá chưa khởi tạo — chưa có bằng chứng máy rằng khâu đã khoá không bị sửa sau khoá")
    capa_chan, capa_ghi_chu = _phan_dinh_capa(qd, gate)
    chan += capa_chan
    trung_thuc += capa_ghi_chu
    # ⚪ CHẶN trình (không chỉ ghi chú): phần chưa đo được là việc hệ phải xây/chạy — không đẩy sang người ký.
    chan += [f"nguyên tắc {n['ma']} «{n['ten']}» chưa đo được ({n['ly_do']}) — hệ xây/chạy phép đo trước khi trình"
             for n in nguyen_tac if n["mau"] == XAM]
    trung_thuc += [f"chất lượng nhiệm vụ {m} chưa được hội đồng đánh giá chéo (tư vấn — không chặn)"
                   for m in trach.get("chat_luong_chua_bao_dam") or []]
    viec = [{"id": r["id"], "vai": r.get("vai"), "viec": str(r.get("viec") or r.get("label") or "")[:200],
             "chuan_bi": r.get("chuan_bi")} for r in trach.get("cho_nguoi") or []]
    quyet = None
    if chan:
        tt = "CHUA_DUOC_TRINH"
        qd_bs = quyet_dinh_cho_qua(qd, gate) if ok else None
        if qd_bs and (qd_bs.get("chi_tiet") or {}).get("bam_ly_do_chan") == bam_ly_do(chan):
            tt, quyet = "BAC_SI_CHO_QUA", {"luc": qd_bs.get("luc"), "loi_bac_si": qd_bs.get("ly_do")}
        elif qd_bs:
            trung_thuc.append(f"bác sĩ từng cho qua lúc {qd_bs.get('luc')} với BỘ LÝ DO KHÁC — lý do chặn đã đổi, "
                              "cần bác sĩ quyết lại")
    elif ket == "DAT_TIEU_CHI":
        tt = "DA_XAC_NHAN"
    else:
        tt = "DUOC_TRINH"
    return {"gate": gate, "trang_thai": tt, "duoc_trinh": tt in ("DUOC_TRINH", "BAC_SI_CHO_QUA"), "ly_do_chan": chan,
            "quyet_dinh_bac_si": quyet, "viec_cua_nguoi": viec, "trung_thuc": trung_thuc, "nguyen_tac": nguyen_tac}


def bam_ly_do(chan: List[str]) -> str:
    return Q.bam(sorted(chan))


# ── CHỐT BA TRỤC trước khi chuyển bước (bác sĩ 01/12/2026) ──────────────────────────────────────────────────────────
TRUC = ("khoa_hoc", "nguyen_tac", "chat_luong")
TEN_TRUC = {"khoa_hoc": "khoa học (tiêu chí cổng)", "nguyen_tac": "đạo đức & nguyên tắc",
            "chat_luong": "chất lượng (QMS)"}
# Trạng thái `trinh_ky` cho phép KHOÁ bước hiện tại: hệ đã xong và đủ ba trục (DUOC_TRINH), tiêu chí đã được người xác
# nhận (DA_XAC_NHAN), hoặc bác sĩ đã cho qua ĐÚNG bộ lý do chặn hiện tại (BAC_SI_CHO_QUA — quyền của bác sĩ).
TRANG_THAI_CHO_KY = ("DUOC_TRINH", "DA_XAC_NHAN", "BAC_SI_CHO_QUA")
TAC_NHAN_CHOT = {"vai": "he_thong", "ma": "approve_gate.chot_ba_truc"}
_TIEN_TO_NGUYEN_TAC = ("nguyên tắc ",)
_TIEN_TO_CHAT_LUONG = ("sổ khoá", "capa ", "vết kiểm toán", "hội đồng cổng")


def truc_cua_ly_do(ly_do: str) -> str:
    """Xếp MỘT lý do chặn của `trinh_ky` vào đúng một trục (theo tiền tố do chính `trinh_ky` sinh).

    Lý do không khớp tiền tố nào rơi về trục KHOA HỌC (tiêu chí bộ chấm cổng) — không bao giờ bị bỏ rơi."""
    s = (ly_do or "").strip().casefold()
    if s.startswith(_TIEN_TO_NGUYEN_TAC):
        return "nguyen_tac"
    if s.startswith(_TIEN_TO_CHAT_LUONG):
        return "chat_luong"
    return "khoa_hoc"


def kiem_ba_truc(study: str, gate: str, out_dir: Path, *, ghi_vet: bool = False,
                 tk: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Bước hiện tại `gate` đã đủ ba trục (khoa học · đạo đức & nguyên tắc · chất lượng) để KHOÁ chưa.

    Trả {gate, trang_thai, cho_ky, theo_truc{truc: [lý do]}, bam_ly_do, trung_thuc, quyet_dinh_bac_si, vet}. `ghi_vet`
    ⇒ nối MỘT sự kiện GHI_CHU vào vết kiểm toán của đề tài (đối tượng = cổng, chi tiết gồm trạng thái, băm bộ lý do và
    từng lý do theo trục) — lỗi ghi vết NỔI LÊN cho người gọi (approve_gate coi là không được ký)."""
    tk = tk if tk is not None else trinh_ky(study, gate, out_dir)
    chan = list(tk.get("ly_do_chan") or [])
    theo_truc: Dict[str, List[str]] = {t: [] for t in TRUC}
    for x in chan:
        theo_truc[truc_cua_ly_do(x)].append(x)
    tt = tk.get("trang_thai")
    kq: Dict[str, Any] = {
        "gate": gate, "trang_thai": tt, "cho_ky": tt in TRANG_THAI_CHO_KY, "theo_truc": theo_truc,
        "bam_ly_do": bam_ly_do(chan), "trung_thuc": list(tk.get("trung_thuc") or []),
        "quyet_dinh_bac_si": tk.get("quyet_dinh_bac_si"), "vet": None,
    }
    if ghi_vet:
        import vet_kiem_toan as V  # noqa: PLC0415

        qd = Q.thu_muc_qms(study, Path(out_dir).parent.parent)
        dem = ", ".join(f"{t} {len(v)}" for t, v in theo_truc.items())
        ly = (f"chốt ba trục trước khi khoá {gate}: {'CHO KÝ' if kq['cho_ky'] else 'TỪ CHỐI'} ({tt}; lý do chặn: "
              f"{dem})")
        ct = {"kiem": "ba_truc", "quyet_dinh": "cho_ky" if kq["cho_ky"] else "tu_choi", "trang_thai": tt,
              "bam_ly_do": kq["bam_ly_do"], "theo_truc": {t: [x[:300] for x in v] for t, v in theo_truc.items()}}
        sk = V.ghi_su_kien(qd, "GHI_CHU", gate, dict(TAC_NHAN_CHOT), ly, ct)
        kq["vet"] = {"stt": sk["stt"], "bam": sk["bam"], "tep": str(V.tep_so(qd))}
    return kq


def in_ba_truc(study: str, kq: Dict[str, Any]) -> str:
    dau = "✅ ĐỦ ba trục" if kq["cho_ky"] else "⛔ CHƯA đủ ba trục"
    dong = [f"{dau} để khoá {kq['gate']} · {study} — {kq['trang_thai']} (dấu lý do {kq['bam_ly_do'][:12]})"]
    for t in TRUC:
        ds = kq["theo_truc"][t]
        dong.append(f"  {'🟢' if not ds else '🔴'} {TEN_TRUC[t]}: " + ("đạt" if not ds else f"{len(ds)} lý do"))
        dong += [f"     - {x}" for x in ds]
    if kq.get("quyet_dinh_bac_si"):
        q = kq["quyet_dinh_bac_si"]
        dong.append(f"  ⚖ bác sĩ cho qua lúc {q.get('luc')}: «{q.get('loi_bac_si')}» — các lý do trên vẫn được ghi.")
    dong += [f"  ⓘ {x}" for x in kq.get("trung_thuc") or []]
    if kq.get("vet"):
        dong.append(f"  vết kiểm toán: sự kiện #{kq['vet']['stt']} băm {kq['vet']['bam'][:12]}")
    dong.append("Cần bác sĩ kiểm chứng.")
    return "\n".join(dong)


def quyet_dinh_cho_qua(qd: Path, gate: str) -> Optional[Dict[str, Any]]:
    """Quyết định «cho qua» MỚI NHẤT của bác sĩ cho cổng (từ vết kiểm toán), hoặc None."""
    import vet_kiem_toan as V  # noqa: PLC0415

    ds = [s for s in V.su_kien_cua(qd, gate) if s.get("loai") == "QUYET_DINH_BAC_SI"
          and (s.get("chi_tiet") or {}).get("quyet_dinh") == "cho_qua"]
    return ds[-1] if ds else None


def cho_qua(study: str, gate: str, out_dir: Path, ma_bac_si: str, loi_bac_si: str, *,
            kq: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """GHI NGUYÊN VĂN quyết định cho qua của bác sĩ (quyền của bác sĩ — agent chỉ ghi khi bác sĩ nói trong chat).

    Chỉ ghi khi cổng ĐANG CHẶN; quyết định gắn với băm bộ lý do chặn hiện tại. Không ký cổng, không đổi bộ chấm."""
    import vet_kiem_toan as V  # noqa: PLC0415

    if not Q.co_noi_dung(loi_bac_si):
        raise ValueError("cần NGUYÊN VĂN lời quyết định của bác sĩ (--loi)")
    out_dir = Path(out_dir)
    kq = kq or trinh_ky(study, gate, out_dir)
    if kq["trang_thai"] != "CHUA_DUOC_TRINH":
        raise ValueError(f"{gate} đang {kq['trang_thai']} — không có gì để cho qua")
    qd = Q.thu_muc_qms(study, out_dir.parent.parent)
    V.ghi_su_kien(qd, "QUYET_DINH_BAC_SI", gate, {"vai": "bac_si", "ma": ma_bac_si}, loi_bac_si.strip(),
                  {"quyet_dinh": "cho_qua", "bam_ly_do_chan": bam_ly_do(kq["ly_do_chan"]),
                   "ly_do_chan": kq["ly_do_chan"][:40]})
    return {**kq, "trang_thai": "BAC_SI_CHO_QUA", "duoc_trinh": True,
            "quyet_dinh_bac_si": {"luc": V.doc(qd)[-1]["luc"], "loi_bac_si": loi_bac_si.strip()}}


CONG_CAN_THONG_BAO = ("CHO_KY", "KHAU_CAN_HOAN_THIEN")
# Cổng ĐÃ khoá mà nay trình ký lại bị chặn (hội đồng còn «HỎNG», khoá bị phá, CAPA mở…) cũng phải báo — bác sĩ
# 30/11/2026: «Khi cổng chặn hãy thông báo». Cổng chưa tới lượt (chặn vì cổng trước) KHÔNG báo, tránh nhiễu.
CONG_DA_KHOA = ("DA_KHOA", "KHOA_NGOAI_THU_TU")


TIEN_TO_CONG_TIEN_DE = "cổng tiền đề chưa đạt:"


def chi_chan_vi_cong_truoc(kq: Dict[str, Any]) -> bool:
    """Gói trình bị chặn CHỈ vì cổng tiền đề chưa đạt (không còn lý do nào khác: hệ còn việc, nguyên tắc đỏ, sổ khoá,
    CAPA, vết kiểm toán, ⚪…) ⇒ True. Không có lý do ⇒ False."""
    ly = [str(v).strip() for v in kq.get("ly_do_chan") or []]
    return (kq.get("trang_thai") == "CHUA_DUOC_TRINH" and bool(ly)
            and all(v.startswith(TIEN_TO_CONG_TIEN_DE) for v in ly))


TIEN_TO_CAPA = "CAPA "  # khớp lý do do _capa_chan sinh: «CAPA <mã> (<mức>, <trạng thái>) còn mở ở …»


def chi_chan_vi_capa_mo_khoa(kq: Dict[str, Any], capa_mo_khoa: Iterable[str]) -> bool:
    """Gói trình bị chặn CHỈ vì CAPA đang giữ một khâu MỞ CÓ KIỂM SOÁT trong sổ khoá (`so_khoa.py mo`) ⇒ True.

    03/12/2026 (CAPA-20261203-01 của BTM): bác sĩ đã quyết mở lại G1 qua CAPA; G1 và G3 (đã khoá, phụ thuộc G1) bị báo
    «ĐÃ KHOÁ nhưng nay bị chặn» ⇒ governor xếp vỡ khoá, hòm việc xin bác sĩ «cho qua» — cho chính việc sửa bác sĩ vừa
    ra lệnh. CAPA đó đã được báo đúng chỗ (governor ④ việc hệ, sổ khoá 🟡); khâu sau sẽ được chấm lại khi khâu mở khoá
    lại (`so_khoa.chup` đặt `can_cham_lai_vi`). Có bất kỳ lý do khác (CAPA không giữ khâu nào mở, hội đồng hỏng, khoá
    bị phá…) ⇒ False — vẫn báo. Từ 05/12/2026 «giữ khâu» gồm cả khâu CAPA khai PHẢI MỞ LẠI mà chưa mở (nơi gọi gom
    mã)."""
    ma = {str(m) for m in capa_mo_khoa}
    ly = [str(v).strip() for v in kq.get("ly_do_chan") or []]
    if kq.get("trang_thai") != "CHUA_DUOC_TRINH" or not ly or not ma:
        return False
    return all(v.startswith(TIEN_TO_CAPA) and v[len(TIEN_TO_CAPA):].split(" ", 1)[0] in ma for v in ly)


def la_de_tai_gia_lap(out_dir: Path) -> bool:
    """study_meta.json tự tay đánh dấu `study_kind == "synthetic_test"` (đề tài diễn tập/giả lập — cổng không thật,
    `ledger_approved` chỉ mở cho loại này). Không đọc được ⇒ False (fail-closed: vẫn báo)."""
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(meta, dict) and str(meta.get("study_kind", "")).strip().casefold() == "synthetic_test"


def thong_bao(study: str, out_dir: Path) -> List[Dict[str, Any]]:
    """Cổng ĐANG CHẶN của một đề tài (chờ ký / khâu cần hoàn thiện / ĐÃ khoá mà nay bị chặn) — để báo bác sĩ."""
    import buoc_dang_mo as B  # noqa: PLC0415

    ra = []
    hang = B.phan_tich(study, Path(out_dir))["cong"]
    capa_mo_khoa = {c["mo_boi_capa"] for c in hang if c.get("mo_boi_capa")}
    # 05/12/2026 (kiểm toán, N2): CAPA khai khâu PHẢI MỞ LẠI mà chưa mở phiên bản mới (`phai_mo_lai_capa` của
    # buoc_dang_mo) cũng đang giữ khâu — việc HỆ (so_khoa mo → sửa tại nguồn → khoá vN+1), không phải «cho qua» của
    # bác sĩ.
    capa_mo_khoa |= {m.strip() for c in hang if c.get("phai_mo_lai_capa")
                     for m in str(c["phai_mo_lai_capa"]).split(",") if m.strip()}
    for c in hang:
        if c.get("vi_tri") not in CONG_CAN_THONG_BAO + CONG_DA_KHOA:
            continue
        kq = trinh_ky(study, c["gate"], Path(out_dir))
        if chi_chan_vi_capa_mo_khoa(kq, capa_mo_khoa):
            continue  # đang sửa có kiểm soát theo quyết định đã có — CAPA được báo ở governor ④ / sổ khoá
        if chi_chan_vi_cong_truoc(kq) and c.get("vi_tri") not in CONG_DA_KHOA:
            # 03/12/2026: khâu cần hoàn thiện mà MỌI lý do chặn là «cổng tiền đề chưa đạt» = chặn vì cổng trước ⇒
            # chưa tới lượt, đúng luật đã ghi ở CONG_DA_KHOA (C1a G5 chờ G2+G4 từng hiện «🤖 phần của hệ chưa xong»
            # trên hòm việc dù hệ không có việc gì). Cổng ĐÃ khoá vẫn luôn báo.
            continue
        if kq["trang_thai"] in ("CHUA_DUOC_TRINH", "KHONG_DO_DUOC"):
            ra.append({"study": study, "gate": c["gate"], "vi_tri": c["vi_tri"], "trang_thai": kq["trang_thai"],
                       "ly_do_chan": kq["ly_do_chan"], "da_khoa": c["vi_tri"] in CONG_DA_KHOA})
    return ra


def ma_thoat_trinh_ky(kq: Dict[str, Any]) -> int:
    return {"DUOC_TRINH": 0, "DA_XAC_NHAN": 0, "BAC_SI_CHO_QUA": 0, "CHUA_DUOC_TRINH": 3}.get(kq["trang_thai"], 2)


def in_trinh_ky(study: str, kq: Dict[str, Any]) -> str:
    g = kq["gate"]
    tieu_de = {"DUOC_TRINH": "✅ ĐƯỢC TRÌNH — phần của hệ đã hoàn thiện, việc của người chỉ là thông qua",
               "DA_XAC_NHAN": "✅ ĐÃ XÁC NHẬN — mọi tiêu chí (kể cả phần người) đạt khi chấm sống",
               "BAC_SI_CHO_QUA": "✅ BÁC SĨ ĐÃ CHO QUA — quyết định của bác sĩ trên đúng bộ lý do chặn dưới đây",
               "CHUA_DUOC_TRINH": "🔔 THÔNG BÁO: CỔNG ĐANG CHẶN — hệ còn việc; mở/cho qua cổng là QUYỀN CỦA BÁC SĨ",
               "KHONG_DO_DUOC": "🔔 THÔNG BÁO: KHÔNG ĐO ĐƯỢC — không trình; quyết định là của bác sĩ"}[kq["trang_thai"]]
    # 27/12/2026: chỉ còn chờ cổng trước thì cổng này không còn việc của hệ — cùng luật «chưa tới lượt» của `thong_bao`.
    cho_truoc = chi_chan_vi_cong_truoc(kq)
    if cho_truoc:
        tieu_de = "⏳ CHƯA TỚI LƯỢT — cổng này chỉ còn chờ cổng trước; cho qua cổng là QUYỀN CỦA BÁC SĨ"
    dong = [f"GÓI KÝ {g} — {study} · nguyên tắc {MA_XN} «xác nhận chỉ là bước thông qua»", tieu_de]
    if kq["ly_do_chan"]:
        dong.append("Đang chờ:" if cho_truoc else "Lý do chặn:")
        dong += [f"  • {x}" for x in kq["ly_do_chan"]]
    if kq["trang_thai"] == "CHUA_DUOC_TRINH":
        lam_tiep = "chờ cổng trước xong rồi chạy lại lệnh này" if cho_truoc else "để hệ làm tiếp cho tới khi hết chặn"
        dong.append(f"Bác sĩ quyết: (a) {lam_tiep}, hoặc (b) cho qua — agent chỉ GHI NGUYÊN "
                    f"VĂN lời bác sĩ: `python3 tools/nguyen_tac_cong.py cho-qua --study {study} --cong {g} --ma <mã> "
                    "--loi \"<nguyên văn>\"`. Agent KHÔNG tự mở, KHÔNG tự cho qua.")
    if kq.get("quyet_dinh_bac_si"):
        q = kq["quyet_dinh_bac_si"]
        dong.append(f"Quyết định bác sĩ ({q.get('luc')}): «{q.get('loi_bac_si')}»")
    if kq["viec_cua_nguoi"]:
        dong.append("Việc của người có thẩm quyền (chỉ thông qua — hồ sơ đã chuẩn bị):")
        dong += [f"  • {v['id']} [{v.get('vai') or '?'}] {v['viec']}" for v in kq["viec_cua_nguoi"]]
    if kq["trung_thuc"]:
        dong.append("TRUNG THỰC — phần chưa đo được / chưa được bảo đảm:")
        dong += [f"  ⚪ {x}" for x in kq["trung_thuc"]]
    dong.append("Nguyên tắc riêng của cổng:")
    dong += [f"  {n['mau']} {n['ma']} {n['ten']} — {n['ly_do']}" for n in kq["nguyen_tac"]]
    dong.append("Công cụ không ký, không mở/chặn cổng. Cần bác sĩ kiểm chứng.")
    return "\n".join(dong)


def khoi_tai_lieu_agent(gate: str, d: Optional[Dict[str, Any]] = None) -> str:
    """Khối Markdown «Nguyên tắc riêng của cổng» cho tài liệu agent điều phối cổng (sinh tự động, không sửa tay)."""
    d = d or doc()
    chung = d["nguyen_tac_chung"]
    dong = [f"## Nguyên tắc riêng của cổng {gate} — {d['ten_cong'][gate]} (bác sĩ duyệt 30/11/2026)", "",
            "Ngoài 8 nguyên tắc chung. Mỗi nguyên tắc đo bằng tiêu chí máy của bộ chấm cổng; tiêu chí rỗng = ⚪ "
            "CHƯA ĐO ĐƯỢC (không bao giờ tính xanh). Chấm sống: "
            f"`python3 tools/nguyen_tac_cong.py cham --study <mã> --cong {gate}`.", "",
            "| Mã | Nguyên tắc | Nội dung | Căn cứ | Tiêu chí máy | Chung | Ai làm |", "|---|---|---|---|---|---|---|"]
    for nt in cua_cong(gate, d):
        tc = ", ".join(nt["tieu_chi"]) or "⚪ chưa có"
        ch = ", ".join(chung[c] for c in nt["chung"])
        dong.append(f"| {nt['ma']} | {nt['ten']} | {nt['noi_dung']} | {nt['can_cu']} | {tc} | {ch} | {nt['ai_lam']} |")
    xn = tra(MA_XN, d) or {}
    dong += ["", f"**{MA_XN} — {xn.get('ten', '')}:** {xn.get('noi_dung', '')} Trước khi đưa bất cứ gì cho người ký: "
             f"`python3 tools/nguyen_tac_cong.py trinh-ky --study <mã> --cong {gate}` — mã 3 (CHẶN) ⇒ THÔNG BÁO ngay "
             "cho bác sĩ lý do chặn, làm tiếp phần của hệ, không trình như thể đã xong (bác sĩ có quyền cho qua); "
             "mã 0 ⇒ trình đúng gói in ra, kể cả mục TRUNG THỰC."]
    return "\n".join(dong)


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Nguyên tắc riêng từng cổng G0–G10 + nguyên tắc xác nhận NTC-XN.")
    sub = ap.add_subparsers(dest="viec", required=True)
    sub.add_parser("kiem-phu")
    p = sub.add_parser("xem")
    p.add_argument("--cong", choices=Q.CONG)
    for ten in ("cham", "trinh-ky", "ba-truc", "cho-qua"):
        p = sub.add_parser(ten)
        p.add_argument("--study", required=True)
        p.add_argument("--cong", choices=Q.CONG, required=ten != "cham")
        p.add_argument("--json", action="store_true")
        if ten == "cho-qua":
            p.add_argument("--ma", required=True, help="mã tham chiếu của bác sĩ (không email/họ tên)")
            p.add_argument("--loi", required=True, help="NGUYÊN VĂN lời quyết định bác sĩ nói trong chat")
    p = sub.add_parser("thong-bao")
    p.add_argument("--study")
    p.add_argument("--json", action="store_true", help="in danh sách cổng chặn dạng JSON (hòm việc đọc)")
    a = ap.parse_args(argv)
    d = doc()
    if a.viec == "kiem-phu":
        loi = kiem_phu(d)
        bam = bam_noi_dung(d)
        if bam != BAM_DA_DUYET:
            loi.append(f"nội dung nguyên tắc ĐÃ ĐỔI sau lần bác sĩ duyệt (băm {bam[:16]} ≠ {BAM_DA_DUYET[:16]}) — "
                       "cần bác sĩ duyệt lại")
        so = sum(len(v) for v in d["cong"].values())
        print(("✅" if not loi else "❌") + f" {so} nguyên tắc riêng / {len(Q.CONG)} cổng + {MA_XN}; "
              f"⚪ chưa đo được: {sum(1 for v in d['cong'].values() for n in v if not n['tieu_chi'])}")
        for x in loi:
            print("  •", x)
        return 1 if loi else 0
    if a.viec == "xem":
        for g in [a.cong] if a.cong else list(Q.CONG):
            print(khoi_tai_lieu_agent(g, d) + "\n")
        return 0
    if a.viec == "thong-bao":
        # Quét mặc định bỏ đề tài giả lập (synthetic_test) — cùng phạm vi Research Governor giám sát; `--study` vẫn
        # báo được cho một đề tài giả lập khi gọi đích danh (03/12/2026: «🤖 G0 · gia-lap-C1a ĐANG CHẶN — hệ làm tiếp»
        # lên hòm việc của bác sĩ, mời hệ chạy lại G0 trên một bài diễn tập nhập liệu).
        # 21/12/2026 (F7): bỏ cả thư mục TEST sót (PYTEST-*/TEST-*, không phải đề tài thật) — OneDrive tải lại 56
        # thư mục test về cây chính, mỗi cái thành «việc cổng» giả trên hòm việc. Chúng được báo GỘP một dòng bởi
        # `thu_muc_test_exports.py`, không biến mất.
        ds_st = [a.study] if a.study else sorted(
            p.parent.name for p in (Q.BASE / "exports").glob("*/study_meta.json")
            if Q.ma_de_tai_hop_le(p.parent.name) and not la_de_tai_gia_lap(p.parent)
            and not TMTE.la_ma_test(p.parent.name, Q.BASE))
        tb = [x for st in ds_st for x in thong_bao(st, Q.thu_muc_de_tai(st))]
        if a.json:
            print(json.dumps(tb, ensure_ascii=False))
            return 3 if tb else 0
        if not tb:
            print("Không cổng nào đang chặn ở bước chờ ký/cần hoàn thiện/đã khoá.")
        for x in tb:
            nhan = " · ĐÃ KHOÁ nhưng nay bị chặn" if x.get("da_khoa") else ""
            print(f"🔔 {x['study']} · {x['gate']} ({x['vi_tri']}{nhan}) — {x['trang_thai']}: "
                  + "; ".join(x["ly_do_chan"][:3]) + (f" (+{len(x['ly_do_chan']) - 3})" if len(x["ly_do_chan"]) > 3
                                                       else ""))
        if tb:
            print("Mở/cho qua cổng là QUYỀN CỦA BÁC SĨ — chi tiết: trinh-ky --study <mã> --cong GN.")
        return 3 if tb else 0
    if not Q.ma_de_tai_hop_le(a.study) or not Q.thu_muc_de_tai(a.study).is_dir():
        print(f"❌ không có exports/{a.study}", file=sys.stderr)
        return 2
    out = Q.thu_muc_de_tai(a.study)
    if a.viec == "cham":
        kq = cham_song(a.study, out, [a.cong] if a.cong else None)
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
            return 0
        for g, ds in kq.items():
            print(f"══ {g} {d['ten_cong'][g]}")
            for n in ds:
                print(f"  {n['mau']} {n['ma']} {n['ten']} — {n['ly_do']}")
        print("⚪ = chưa đo được (không tính xanh). Cần bác sĩ kiểm chứng.")
        return 1 if any(n["mau"] == DO for ds in kq.values() for n in ds) else 0
    if a.viec == "ba-truc":
        bt = kiem_ba_truc(a.study, a.cong, out)
        print(json.dumps(bt, ensure_ascii=False, indent=1) if a.json else in_ba_truc(a.study, bt))
        return 0 if bt["cho_ky"] else (2 if bt["trang_thai"] == "KHONG_DO_DUOC" else 3)
    if a.viec == "cho-qua":
        kq = cho_qua(a.study, a.cong, out, a.ma, a.loi)
    else:
        kq = trinh_ky(a.study, a.cong, out)
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else in_trinh_ky(a.study, kq))
    return ma_thoat_trinh_ky(kq)


if __name__ == "__main__":
    # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv (08/12/2026: python3 hệ thống chấm sống sai ⇒ «chưa đạt» giả)
    import moi_truong_venv as _MV
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
