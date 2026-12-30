#!/usr/bin/env python3
"""Biểu đồ BÁO CÁO — sơ đồ luồng có số thật, nguy cơ sai lệch, kinh tế y tế (chặng 5b chương trình biểu đồ, bác sĩ
21/11/2026: «phải thực hiện được tất cả biểu đồ một cách chi tiết và chính xác nhất»).

Họ biểu đồ (PNG 300 dpi + PDF vector + JSON số liệu đã vẽ):
  so-do-luong   sơ đồ chọn đối tượng CONSORT / STROBE / STARD / PRISMA có SỐ THẬT: hộp chính theo trục dọc, hộp loại
                trừ (kèm lý do) bên phải, tách nhánh (nhóm can thiệp/chứng) sau bước phân bổ. KIỂM SỐ HỌC: n bước sau
                = n bước trước − tổng loại trừ ở giữa; chi tiết lý do phải cộng đủ số loại — lệch ⇒ từ chối vẽ (lỗi
                hay gặp nhất của sơ đồ luồng khi nộp bài).
  so-do-thiet-ke  sơ đồ thiết kế theo trục thời gian (24/12/2026, RECORD-PE 4.b): mỗi cửa sổ một thanh, mốc 0 là
                đường dọc.
  rob           nguy cơ sai lệch kiểu «đèn giao thông» (từng nghiên cứu × miền) + biểu đồ TÓM TẮT % theo miền (có trọng
                số nếu khai) — nhận RoB 2, ROBINS-I/ROBINS-E, QUADAS-2/3, hay bộ miền tự đặt.
  ce-plane      mặt phẳng chi phí – hiệu quả từ các lần lặp phân tích độ nhạy xác suất (PSA): đám điểm ΔC–ΔE, điểm
                trung bình, ICER, đường ngưỡng sẵn lòng chi trả λ, % lặp mỗi góc phần tư, % có hiệu quả chi phí tại λ.
  ceac          đường cong chấp nhận hiệu quả chi phí: P(λ·ΔE − ΔC > 0) theo λ (CHEERS 2022).
  tornado       biểu đồ lốc xoáy phân tích độ nhạy một chiều: thanh từ kết quả ở giá trị thấp đến cao của từng
                tham số, xếp theo độ rộng, đường kết quả cơ sở.
  chuoi-thoi-gian  chuỗi thời gian ngắt quãng (05/12/2026): điểm quan sát, đường hồi quy phân đoạn REML-AR(1) và đường
                phản thực — β̂ từ đúng hàm phân tích G6 (Bernal 2017, PMID 27283160).

Ranh giới: vẽ đúng số khai; không mô phỏng PSA, không chấm RoB thay người đánh giá. Cần bác sĩ kiểm chứng.

Dữ liệu vào:
  so-do-luong: CSV cột buoc, n, loai (chinh | loai), [nhanh], [ly_do] — ly_do dạng
      «Không đủ tiêu chuẩn: 12; Từ chối: 5».
  so-do-thiet-ke: CSV cột nhan, tu, den (số, tính từ mốc 0).
  rob: CSV cột nghien_cuu, các cột miền …, [trong_so]; giá trị Thấp/Low/+ · Một số lo ngại/Some concerns/? ·
       Cao/High/− · Nghiêm trọng/Serious · Rất nghiêm trọng/Critical · Không thông tin/No information.
  ce-plane / ceac: CSV cột d_chi_phi, d_hieu_qua (mỗi dòng một lần lặp PSA).
  tornado: CSV cột tham_so, ket_qua_thap, ket_qua_cao [, gia_tri_thap, gia_tri_cao].
  chuoi-thoi-gian: CSV một dòng mỗi thời điểm — cột thời điểm, giai đoạn 0/1, giá trị (đặt tên bằng --cot-…).

Lệnh:
  python3 tools/bieu_do_bao_cao.py so-do-luong --du-lieu luong.csv [--chuan CONSORT] --ra …
  python3 tools/bieu_do_bao_cao.py rob --du-lieu rob.csv [--cong-cu "RoB 2"] --ra …
  python3 tools/bieu_do_bao_cao.py ce-plane --du-lieu psa.csv --nguong-chi-tra 50000000 [--don-vi-chi-phi VNĐ]
      [--don-vi-hieu-qua QALY] --ra …
  python3 tools/bieu_do_bao_cao.py ceac --du-lieu psa.csv --lambda-toi-da 150000000 --ra …
  python3 tools/bieu_do_bao_cao.py tornado --du-lieu tornado.csv --co-so 32000000 [--ten-ket-qua ICER] --ra …
Mã thoát: 0 xong · 2 dữ liệu sai/thiếu (gồm lệch số học sơ đồ luồng) · 3 tham số sai.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import bieu_do_chung as BC  # noqa: E402
from bieu_do_chung import LoiBieuDo, so  # noqa: E402
from bieu_do_mo_ta import THIEU, doc_csv, so_hoc  # noqa: E402

MAU = ("#1f4e79", "#a23b2a", "#2e7d32", "#6a3d9a", "#b8860b", "#00838f")


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 1. SƠ ĐỒ LUỒNG CÓ SỐ — kiểm số học
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def _ly_do(s: str) -> List[Dict[str, Any]]:
    ra = []
    for phan in (s or "").split(";"):
        phan = phan.strip()
        if not phan:
            continue
        m = re.match(r"^(.*?)[:=]\s*(\d+)\s*$", phan)
        if not m:
            raise LoiBieuDo(f"lý do loại trừ phải dạng «Lý do: số» (gặp «{phan}»)")
        ra.append({"ly_do": m.group(1).strip(), "n": int(m.group(2))})
    return ra


#: Loại hộp của sổ sàng lọc: hộp chính (luồng), hộp loại (ra khỏi luồng, trừ), hộp ghi nhận (có số + lý do, không
#: trừ — 06/12/2026, đo lặp: bỏ cuộc giữa chừng vẫn được phân tích).
LOAI_HOP_LUONG = ("chinh", "loai", "ghi_nhan")


def kiem_so_hoc_luong(dong: Sequence[Dict[str, str]]) -> Dict[str, Any]:
    """Dựng các nhánh và kiểm: n chính sau = n chính trước − Σ loại trừ giữa hai hộp chính (theo từng nhánh); Σ chi
    tiết lý do = n hộp loại. Trả {"nhanh": {tên: [bước…]}, "loi": [...]}. Hộp chính đầu tiên của một nhánh mới lấy
    gốc là hộp chính cuối cùng của trục chung (bước phân bổ) — tổng n các nhánh phải bằng n bước phân bổ.

    06/12/2026 (G6 phương án b — đo lặp): hộp «ghi_nhan» = có số và lý do nhưng KHÔNG ra khỏi luồng (CONSORT 2025 mục
    22b: người bỏ cuộc trước lần đo cuối vẫn được phân tích với các lần đo đã có) ⇒ không trừ; chỉ đòi n ≤ hộp chính
    đứng ngay trước (không thể bỏ cuộc nhiều hơn số đang theo dõi) và Σ lý do = n như hộp loại."""
    for c in ("buoc", "n", "loai"):
        if c not in dong[0]:
            raise LoiBieuDo(f"sơ đồ luồng thiếu cột «{c}»")
    loi: List[str] = []
    nhanh: Dict[str, List[Dict[str, Any]]] = {}
    for r in dong:
        loai = r["loai"].strip().lower()
        if loai not in LOAI_HOP_LUONG:
            raise LoiBieuDo(f"cột loai chỉ nhận chinh | loai | ghi_nhan (gặp «{r['loai']}»)")
        try:
            n = int(r["n"])
        except ValueError as exc:
            raise LoiBieuDo(f"n phải là số nguyên ở bước «{r['buoc']}»") from exc
        if n < 0:
            raise LoiBieuDo(f"n âm ở bước «{r['buoc']}»")
        b = {"buoc": r["buoc"], "n": n, "loai": loai, "ly_do": _ly_do(r.get("ly_do", ""))}
        if b["ly_do"] and sum(x["n"] for x in b["ly_do"]) != n:
            loi.append(f"«{r['buoc']}»: chi tiết lý do cộng {sum(x['n'] for x in b['ly_do'])} ≠ {n}")
        nhanh.setdefault((r.get("nhanh") or "").strip(), []).append(b)
    chung = nhanh.get("", [])
    goc_chung = next((b for b in reversed(chung) if b["loai"] == "chinh"), None)
    for ten, buoc in nhanh.items():
        truoc, loai_giua = None, 0  # hộp chính đầu nhánh được kiểm bằng TỔNG các nhánh (dưới), không trừ từ gốc
        for b in buoc:
            if b["loai"] == "ghi_nhan":
                if truoc is not None and b["n"] > truoc["n"]:
                    loi.append(f"nhánh «{ten or 'chung'}»: «{b['buoc']}» n = {b['n']} lớn hơn «{truoc['buoc']}» "
                               f"{truoc['n']} — hộp ghi nhận không vượt số đang theo dõi")
                continue
            if b["loai"] == "loai":
                loai_giua += b["n"]
                continue
            if truoc is not None and b["n"] != truoc["n"] - loai_giua:
                loi.append(f"nhánh «{ten or 'chung'}»: «{b['buoc']}» n = {b['n']} nhưng «{truoc['buoc']}» "
                           f"{truoc['n']} − loại {loai_giua} = {truoc['n'] - loai_giua}")
            truoc, loai_giua = b, 0
    ten_nhanh = [k for k in nhanh if k]
    if ten_nhanh and goc_chung is not None:
        dau = [next((b for b in nhanh[k] if b["loai"] == "chinh"), None) for k in ten_nhanh]
        if all(dau) and sum(b["n"] for b in dau) != goc_chung["n"]:
            loi.append(f"tổng n đầu các nhánh {sum(b['n'] for b in dau)} ≠ «{goc_chung['buoc']}» {goc_chung['n']}")
    return {"nhanh": nhanh, "loi": loi}


def _chu_n(d: Dict[str, Any], ngon_ngu: str = "vi") -> str:
    """« (n = 412)»; ô đã che theo quy tắc công bố (`che_o_nho.che_luong`) ⇒ « (n < 5)» hoặc « (n: không nêu)»; lý do
    chỉ kể tên ⇒ rỗng."""
    if d.get("che"):
        return f" (n < {d['nguong']})" if d["che"] == "nho" else " (n: không nêu)"
    return f" (n = {BC.so_dem(d['n'], ngon_ngu)})" if d["n"] is not None else ""


#: bề ngang (inch) của sơ đồ khi in ở phần chữ của trang A4: rộng hơn thì chữ 7,6 pt bị thu nhỏ dưới 7 pt
RONG_TOI_DA = 6.7
_INCH_KY_TU = 0.064


def _chu_hop(b: Dict[str, Any], ngon_ngu: str = "vi", rong: float = 0.0) -> str:
    """Chữ của một hộp; `rong` (inch) > 0 ⇒ ngắt dòng cho hộp không rộng quá mức đó, dòng nối của một lý do thụt vào,
    «(n = 214)» không bao giờ bị tách đôi."""
    ds = [("", f"{b['buoc']}{_chu_n(b, ngon_ngu)}"),
          *(("• ", f"{d['ly_do']}{_chu_n(d, ngon_ngu)}") for d in b["ly_do"] or [])]
    if not rong:
        return "\n".join(dau + chu for dau, chu in ds)
    ky_tu = max(12, int((rong - 0.3) / _INCH_KY_TU))
    lien = [(dau, re.sub(r"\(n[^()]*\)$", lambda m: m[0].replace(" ", "\u00a0"), chu)) for dau, chu in ds]
    return "\n".join(dau + BC.xuong_dong(chu, ky_tu - 2 * bool(dau)).replace("\n", "\n" + "   " * bool(dau))
                     for dau, chu in lien).replace("\u00a0", " ")


def _kich_thuoc(chu: str, w_min: float = 2.2) -> tuple:
    """(rộng, cao) hộp theo inch: phông 7,6 pt ≈ 0,064 inch/ký tự, 0,15 inch/dòng."""
    dong = chu.split("\n")
    return max(w_min, _INCH_KY_TU * max(len(d) for d in dong) + 0.3), 0.16 + 0.15 * len(dong)


_NHAN_CAN_THIEP = re.compile(r"^(?P<khong>không )?nhận can thiệp", re.I)


def gop_hop_phan_bo(ds: Sequence[Dict[str, Any]], ngon_ngu: str = "vi") -> List[Dict[str, Any]]:
    """30/12/2026 — hộp của MỘT nhánh khi vẽ: số nhận và không nhận can thiệp nằm TRONG hộp phân bổ như mẫu CONSORT
    (bản cũ vẽ thành hai hộp nối tiếp 109 → 3 → 106 → 109, đọc như 3 người biến mất rồi trở lại). Chỉ gộp hộp «ghi
    nhận» (không trừ khỏi số phân tích). Phân tích đủ số đã phân bổ dù có người không nhận ⇒ hộp cuối nói rõ điều đó."""
    ra = [dict(b) for b in ds]
    if not ra or ra[0]["loai"] != "chinh":
        return ra
    kem: List[Dict[str, Any]] = []
    while len(ra) > 1 and ra[1]["loai"] == "ghi_nhan" and _NHAN_CAN_THIEP.match(ra[1]["buoc"]):
        kem.append(ra.pop(1))
    if not kem:
        return ra
    kem.sort(key=lambda b: bool(_NHAN_CAN_THIEP.match(b["buoc"])["khong"]))  # type: ignore[index]
    trong_do = "trong đó" if ngon_ngu == "vi" else "of whom"
    ra[0]["ly_do"] = [x for b in kem for x in (
        {**{k: v for k, v in b.items() if k not in ("buoc", "loai", "ly_do")}, "ly_do": b["buoc"]},
        *({**d, "ly_do": f"{trong_do}: {d['ly_do'][:1].lower()}{d['ly_do'][1:]}"} for d in b["ly_do"] or []
          if d.get("n") != 0 and b.get("n") != 0))]
    ra[0]["gop"] = True
    khong = sum(b["n"] or 0 for b in kem if _NHAN_CAN_THIEP.match(b["buoc"])["khong"])  # type: ignore[index]
    if khong and len(ra) > 1 and ra[-1]["loai"] == "chinh" and ra[-1]["n"] == ra[0]["n"] is not None:
        ra[-1]["ly_do"] = [*(ra[-1].get("ly_do") or []), {"n": None, "ly_do": (
            "theo nhóm được phân bổ, kể cả người không nhận can thiệp" if ngon_ngu == "vi" else
            "by allocated group, including those who did not receive the intervention")}]
        ra[-1]["gop"] = True
    return ra


def dan_trang_luong(k: Dict[str, Any], ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Lượt 1: toạ độ (inch) mọi hộp và mũi tên. Trục chung: hộp chính dọc giữa, hộp loại trừ bên phải nằm trong
    khoảng giữa hai hộp chính; nhánh: mọi hộp xếp dọc nối tiếp (kiểu CONSORT), mũi tên nối đáy hộp trước – đỉnh hộp
    sau (không xuyên qua hộp)."""
    k = {**k, "nhanh": {t: gop_hop_phan_bo(ds, ngon_ngu) if t else ds for t, ds in k["nhanh"].items()}}
    chung = k["nhanh"].get("", [])
    nhanh = [t for t in k["nhanh"] if t]
    hop, ten_nhanh, mui, noi = [], [], [], []

    def _rong_hop(ds: Sequence[Dict[str, Any]], san: float, tran: float = 0.0) -> float:
        return max([_kich_thuoc(_chu_hop(b, ngon_ngu, tran))[0] for b in ds] + [san])

    ds_chinh, ds_loai = ([b for b in chung if (b["loai"] == "chinh") == la] for la in (True, False))
    ds_nhanh = [b for t in nhanh for b in k["nhanh"][t]]
    tran_c = tran_n = 0.0
    w_chinh, w_loai, w_nhanh = _rong_hop(ds_chinh, 2.4), _rong_hop(ds_loai, 0.0), _rong_hop(ds_nhanh, 2.2)
    rong = max(w_chinh + (0.5 + w_loai) * 2 if w_loai else w_chinh, (w_nhanh + 0.5) * max(len(nhanh), 1)) + 0.4
    xc = rong / 2
    if rong > RONG_TOI_DA:
        # 27/12/2026: sơ đồ của BTM rộng 18,6 inch, một phần ba bên trái để trống; đưa vào trang A4 thì chữ còn 2,6 pt
        tran_c = (RONG_TOI_DA - 0.9) / 2 if ds_loai else RONG_TOI_DA - 0.4
        tran_n = max(2.2, (RONG_TOI_DA - 0.4) / max(len(nhanh), 1) - 0.5)
        w_chinh, w_loai = _rong_hop(ds_chinh, 2.4, tran_c), _rong_hop(ds_loai, 0.0, tran_c)
        w_nhanh = _rong_hop(ds_nhanh, 2.2, tran_n)
        rong = max(w_chinh + (0.5 + w_loai if w_loai else 0.0), (w_nhanh + 0.5) * len(nhanh)) + 0.4
        # hộp loại trừ chỉ nằm bên phải: trục chính lệch trái vừa đủ chỗ cho nó
        xc = min(rong / 2, rong - 0.2 - (0.5 + w_loai if w_loai else 0.0) - w_chinh / 2)
    y = 0.0
    day_truoc = None
    i = 0
    while i < len(chung):
        b = chung[i]
        if b["loai"] == "chinh":
            w, h = w_chinh, _kich_thuoc(_chu_hop(b, ngon_ngu, tran_c))[1]
            if day_truoc is not None:
                mui.append(((xc, day_truoc), (xc, y)))
            hop.append({"x": xc, "y": y, "w": w, "h": h, "chu": _chu_hop(b, ngon_ngu, tran_c), "trai": False})
            day_truoc = y - h
            y = day_truoc
            loai_sau = []
            while i + 1 < len(chung) and chung[i + 1]["loai"] != "chinh":  # hộp loại + hộp ghi nhận (bên phải)
                i += 1
                loai_sau.append(chung[i])
            cao = sum(_kich_thuoc(_chu_hop(x, ngon_ngu, tran_c))[1] for x in loai_sau)
            khe = max(0.45, cao + 0.18 * (len(loai_sau) + 1))
            yy = y - (khe - cao - 0.18 * (len(loai_sau) - 1)) / 2
            for x in loai_sau:
                hx = _kich_thuoc(_chu_hop(x, ngon_ngu, tran_c))[1]
                xl = xc + w_chinh / 2 + 0.5 + w_loai / 2
                hop.append({"x": xl, "y": yy, "w": w_loai, "h": hx, "chu": _chu_hop(x, ngon_ngu, tran_c),
                            "trai": True})
                mui.append(((xc, yy - hx / 2), (xl - w_loai / 2, yy - hx / 2)))
                yy -= hx + 0.18
            y -= khe
        i += 1
    y_nhanh = y - 0.35
    for j, t in enumerate(nhanh):
        xj = rong * (j + 0.5) / len(nhanh)
        # 30/12/2026: trục rẽ nhánh vuông góc; mũi tên chéo của bản cũ gạch ngang tên nhánh. Tên đứng trên vạch rẽ, dời
        # ra ngoài khi chạm trục dọc
        nua, x_ten = 0.045 * len(t) + 0.08, xj
        if day_truoc is not None and abs(xj - xc) < nua and len(nhanh) > 1:
            x_ten = xc - nua if xj < xc or (xj == xc and j < len(nhanh) / 2) else xc + nua
        ten_nhanh.append({"x": x_ten, "y": y_nhanh + (0.3 if day_truoc is not None else 0.12), "chu": t, "mau": j})
        yy, day = y_nhanh, day_truoc
        for n_, b in enumerate(k["nhanh"][t]):
            w, h = w_nhanh, _kich_thuoc(_chu_hop(b, ngon_ngu, tran_n))[1]
            if day is not None and n_ == 0:
                vach = y_nhanh + 0.22
                noi += [((xc, day), (xc, vach)), ((xc, vach), (xj, vach))]
                mui.append(((xj, vach), (xj, yy)))
            elif day is not None:
                mui.append(((xj, day), (xj, yy)))
            hop.append({"x": xj, "y": yy, "w": w, "h": h, "chu": _chu_hop(b, ngon_ngu, tran_n),
                        "trai": b["loai"] != "chinh" or bool(b.get("gop"))})
            day = yy - h
            yy = day - 0.35
        y = min(y, yy)
    return {"hop": hop, "mui": mui, "noi": noi, "ten_nhanh": ten_nhanh, "rong": rong, "cao": -y + 0.6}


def ve_so_do_luong(dong, dich: Path, chuan: str = "", ngon_ngu: str = "vi", bo_kiem_so: bool = False,
                   nhanh_cong_bo: Optional[Dict[str, Any]] = None) -> Dict:
    """`nhanh_cong_bo`: cấu trúc đã che ô nhỏ (`che_o_nho.che_luong`) — số học vẫn kiểm trên `dong` đủ số, còn hình và
    tệp số liệu cạnh hình chỉ mang bản đã che."""
    import matplotlib.patches as mp  # noqa: PLC0415

    BC.kiem_ngon_ngu(ngon_ngu)
    k = kiem_so_hoc_luong(dong)
    if k["loi"] and not bo_kiem_so:
        raise LoiBieuDo("số học sơ đồ luồng không khớp — " + " | ".join(k["loi"]))
    if nhanh_cong_bo is not None:
        k = {**k, "nhanh": nhanh_cong_bo}
    plt = BC.plt_chuan()
    dt = dan_trang_luong(k, ngon_ngu)
    fig = plt.figure(figsize=(dt["rong"], dt["cao"]))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, dt["rong"])
    ax.set_ylim(-dt["cao"] + 0.3, 0.3)
    ax.axis("off")
    for h in dt["hop"]:
        ax.add_patch(mp.Rectangle((h["x"] - h["w"] / 2, h["y"] - h["h"]), h["w"], h["h"], fc="white", ec="#222222",
                                  lw=0.8))
        ax.text(h["x"] - h["w"] / 2 + 0.12 if h["trai"] else h["x"], h["y"] - h["h"] / 2, h["chu"],
                ha="left" if h["trai"] else "center", va="center", fontsize=7.6)
    for (x0, y0), (x1, y1) in dt["noi"]:
        ax.plot([x0, x1], [y0, y1], color="#222222", lw=0.8, solid_capstyle="butt")
    for (x0, y0), (x1, y1) in dt["mui"]:
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops={"arrowstyle": "-|>", "lw": 0.8, "color": "#222222",
                                                                  "shrinkA": 0, "shrinkB": 0})
    for t in dt["ten_nhanh"]:
        ax.text(t["x"], t["y"], t["chu"], ha="center", fontsize=8.5, weight="bold", color=MAU[t["mau"] % len(MAU)])
    # 24/12/2026: tên chuẩn chỉ ghi ở tệp số liệu cạnh hình. Trước đó hình công bố mang cả câu ghi chú nội bộ
    # («hệ đặt sơ đồ bắt buộc vì…», «không bắt buộc hình»).
    kq = {"loai": "so_do_luong", "chuan": chuan, "nhanh": k["nhanh"], "loi_so_hoc": k["loi"],
          "ghi_chu": "Số học từng bước đã kiểm (n sau = n trước − loại trừ). Cần bác sĩ kiểm chứng."}
    BC.luu(fig, dich, so_lieu=kq)
    return kq


def ve_so_do_thiet_ke(moc: Dict[str, Any], dich: Path, ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Sơ đồ thiết kế theo trục thời gian (RECORD-PE 2018 mục 4.b): mỗi cửa sổ một thanh, đường dọc ở mốc 0.

    `moc` đã qua `bien_the_thiet_ke.moc_so_do`. Trục ghi đúng các mốc đã khai, không thêm mốc nào."""
    BC.kiem_ngon_ngu(ngon_ngu)
    cua = [dict(c) for c in (moc or {}).get("cua_so") or []]
    if len(cua) < 2:
        raise LoiBieuDo("sơ đồ thiết kế cần ít nhất hai cửa sổ thời gian")
    don_vi = str(moc["don_vi"]).strip()
    trai, phai = min(c["tu"] for c in cua), max(c["den"] for c in cua)
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(6.6, 0.9 + 0.42 * len(cua)))
    ten_moc, ten_truc = "Mốc 0", "Thời gian tính từ mốc 0"
    if ngon_ngu == "en":
        ten_moc, ten_truc = "Time zero", "Time from time zero"

    def _moc(v: float) -> str:
        return so(v, 0 if float(v).is_integer() else 1, ngon_ngu)

    ax.set_xlim(trai - 0.03 * (phai - trai), phai + 0.03 * (phai - trai))
    inch = ax.get_position().width * fig.get_figwidth() / (1.06 * (phai - trai))   # số inch của một đơn vị thời gian
    den_chu = "to" if ngon_ngu == "en" else "đến"
    for i, c in enumerate(cua):
        y = len(cua) - 1 - i
        dai = c["den"] - c["tu"]
        ax.barh(y, dai, left=c["tu"], height=0.5, color=MAU[0] if c["tu"] >= 0 else "#8a97a5")
        # 25/12/2026: ghi hai mốc của cửa sổ, không ghi độ dài — cửa sổ −365 đến −1 có 365 ngày mà hình in «364 ngày»
        chu = f"{_moc(c['tu'])} {den_chu} {_moc(c['den'])} {don_vi}"
        rong = BC.rong_chu_inch(chu, co=8) + 0.08
        if rong <= dai * inch:
            ax.text(c["tu"] + dai / 2, y, chu, ha="center", va="center", color="white", fontsize=8)
        else:   # thanh ngắn: ghi cạnh thanh, về phía còn chỗ và không vượt qua đường mốc 0
            trai_du = c["den"] <= 0 and rong <= (c["tu"] - ax.get_xlim()[0]) * inch
            ax.annotate(chu, (c["tu"] if trai_du else max(c["den"], 0), y), xytext=(-3 if trai_du else 3, 0),
                        textcoords="offset points", ha="right" if trai_du else "left", va="center", fontsize=8,
                        color="#333333")
    ax.axvline(0, color=MAU[1], lw=1.2)
    ax.annotate(f"{ten_moc}: {str(moc['moc_0']).strip()}", xy=(0, 1), xytext=(0, 4), textcoords="offset points",
                xycoords=("data", "axes fraction"), ha="center", va="bottom", color=MAU[1], fontsize=8.5)
    ax.set_yticks(range(len(cua)), [str(c["nhan"]).strip() for c in reversed(cua)])
    vach: List[float] = []   # mốc 0 và hai đầu trước; mốc sát mốc đã có thì đọc ở chữ của thanh
    for v in (0, trai, phai, *sorted({m for c in cua for m in (c["tu"], c["den"])}, key=abs)):
        if all(abs(v - k) * inch >= 0.06 + max(BC.rong_chu_inch(_moc(m)) for m in (v, k)) for k in vach):
            vach.append(v)
    vach.sort()
    ax.set_xticks(vach, [_moc(v) for v in vach])
    ax.set_ylim(-0.6, len(cua) - 0.4)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(f"{ten_truc} ({don_vi})")
    kq = {"loai": "so_do_thiet_ke", "don_vi": don_vi, "moc_0": str(moc["moc_0"]).strip(), "cua_so": cua,
          "ngon_ngu": ngon_ngu, "ghi_chu": "Mốc thời gian lấy từ thiết kế đã khai ở G1. Cần bác sĩ kiểm chứng."}
    BC.luu(fig, dich, so_lieu=kq)
    return kq


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 2. NGUY CƠ SAI LỆCH
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
MUC_ROB = [  # (mã, nhãn vi, nhãn en, màu, ký hiệu, các cách viết được nhận)
    ("thap", "Thấp", "Low", "#2e7d32", "+", {"thấp", "thap", "low", "+", "l"}),
    ("lo_ngai", "Một số lo ngại", "Some concerns", "#e6b800", "?",
     {"một số lo ngại", "mot so lo ngai", "some concerns", "?", "unclear", "không rõ", "moderate", "trung bình",
      "có lo ngại", "co lo ngai", "lo ngại", "lo ngai"}),  # «Có lo ngại»: nhãn từ điển G5 kịch bản tổng quan
    ("cao", "Cao", "High", "#c62828", "−", {"cao", "high", "-", "−", "h"}),
    ("nghiem_trong", "Nghiêm trọng", "Serious", "#8e0000", "!", {"nghiêm trọng", "serious"}),
    ("rat_nghiem_trong", "Rất nghiêm trọng", "Critical", "#4a0000", "×", {"rất nghiêm trọng", "critical"}),
    ("khong_tt", "Không thông tin", "No information", "#9e9e9e", "·", {"không thông tin", "no information", "ni"}),
]


def muc_rob(v: str) -> str:
    s = (v or "").strip().lower()
    for ma, *_, nhan in MUC_ROB:
        if s in nhan:
            return ma
    raise LoiBieuDo(f"mức nguy cơ sai lệch không nhận ra: «{v}»")


def ve_rob(dong, dich: Path, cong_cu: str = "", ngon_ngu: str = "vi") -> Dict[str, Any]:
    import matplotlib.patches as mp  # noqa: PLC0415

    BC.kiem_ngon_ngu(ngon_ngu)
    if "nghien_cuu" not in dong[0]:
        raise LoiBieuDo("bảng RoB cần cột nghien_cuu")
    mien = [c for c in dong[0] if c not in ("nghien_cuu", "trong_so")]
    if not mien:
        raise LoiBieuDo("bảng RoB không có cột miền")
    M = [[muc_rob(r[c]) for c in mien] for r in dong]
    w = [so_hoc(r["trong_so"], "trong_so") if "trong_so" in r and r["trong_so"] not in THIEU else 1.0 for r in dong]
    info = {ma: (vi_, en, mau, kh) for ma, vi_, en, mau, kh, _ in MUC_ROB}
    vi = ngon_ngu == "vi"
    plt = BC.plt_chuan()
    n = len(dong)
    fig = plt.figure(figsize=(max(6.0, 0.62 * len(mien) + 3.4), 0.34 * n + 0.42 * len(mien) + 2.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[0.34 * n + 0.8, 0.42 * len(mien) + 0.8], hspace=0.35)
    ax, axt = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    for i, r in enumerate(dong):
        for j, ma in enumerate(M[i]):
            ax.add_patch(mp.Circle((j, n - 1 - i), 0.33, color=info[ma][2]))
            ax.text(j, n - 1 - i, info[ma][3], ha="center", va="center", color="white", fontsize=9, weight="bold")
    ax.set_xlim(-0.6, len(mien) - 0.4)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_aspect("equal")
    ax.set_xticks(range(len(mien)))
    ax.set_xticklabels(mien, fontsize=8)
    ax.xaxis.tick_top()
    ax.set_yticks(range(n))
    ax.set_yticklabels([r["nghien_cuu"] for r in dong][::-1], fontsize=8)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    if cong_cu and not any(cong_cu in m for m in mien):  # tên miền đã mang tên công cụ thì không lặp ở tiêu đề
        ax.set_title(cong_cu, fontsize=9, loc="left", pad=22)
    tom = {}
    co_mat = [ma for ma, *_ in MUC_ROB if any(ma in hang for hang in M)]
    for j, c in enumerate(mien):
        tong = sum(w)
        tom[c] = {ma: 100 * sum(wi for wi, hang in zip(w, M) if hang[j] == ma) / tong for ma in co_mat}
        trai = 0.0
        for ma in co_mat:
            axt.barh(len(mien) - 1 - j, tom[c][ma], left=trai, color=info[ma][2], height=0.7, edgecolor="white", lw=0.4)
            trai += tom[c][ma]
    axt.set_yticks(range(len(mien)))
    axt.set_yticklabels(mien[::-1], fontsize=8)
    axt.set_xlim(0, 100)
    axt.set_xlabel(("% nghiên cứu" if vi else "% of studies") + (" (có trọng số)" if "trong_so" in dong[0] and vi
                                                                  else " (weighted)" if "trong_so" in dong[0] else ""))
    axt.tick_params(axis="y", length=0)
    from matplotlib.transforms import ScaledTranslation  # noqa: PLC0415

    # khoảng cách tính bằng inch: tính theo tỷ lệ chiều cao trục thì bảng một miền có chú giải đè lên tên trục
    axt.legend(handles=[mp.Patch(color=info[ma][2], label=info[ma][0 if vi else 1]) for ma in co_mat],
               loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=min(len(co_mat), 4), frameon=False, fontsize=7.6,
               bbox_transform=axt.transAxes + ScaledTranslation(0, -0.48, fig.dpi_scale_trans))
    kq = {"loai": "rob", "cong_cu": cong_cu, "mien": mien, "danh_gia": {r["nghien_cuu"]: dict(zip(mien, hang))
                                                                         for r, hang in zip(dong, M)},
          "tom_tat_pt": tom, "ghi_chu": "Vẽ đúng đánh giá đã chấm (không tự chấm). Cần bác sĩ kiểm chứng."}
    BC.luu(fig, dich, so_lieu=kq)
    return kq


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 3. KINH TẾ Y TẾ — CE plane · CEAC · tornado
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def doc_psa(dong) -> Dict[str, List[float]]:
    for c in ("d_chi_phi", "d_hieu_qua"):
        if c not in dong[0]:
            raise LoiBieuDo(f"tệp PSA thiếu cột «{c}»")
    dc = [so_hoc(r["d_chi_phi"], "d_chi_phi") for r in dong if r["d_chi_phi"] not in THIEU]
    de = [so_hoc(r["d_hieu_qua"], "d_hieu_qua") for r in dong if r["d_hieu_qua"] not in THIEU]
    if len(dc) != len(de) or len(dc) < 10:
        raise LoiBieuDo("PSA cần ≥ 10 lần lặp đủ cả ΔC và ΔE")
    return {"dc": dc, "de": de}


def ceac(dc: Sequence[float], de: Sequence[float], lam: Sequence[float]) -> List[float]:
    """P(λ·ΔE − ΔC > 0) với từng λ — tỷ lệ lần lặp có lợi ích ròng tiền tệ dương."""
    n = len(dc)
    return [sum(1 for c, e in zip(dc, de) if l_ * e - c > 0) / n for l_ in lam]


def goc_phan_tu(dc: Sequence[float], de: Sequence[float]) -> Dict[str, float]:
    n = len(dc)
    return {"DB_dat_hon_hieu_qua_hon": 100 * sum(1 for c, e in zip(dc, de) if e > 0 and c > 0) / n,
            "TN_re_hon_hieu_qua_hon_troi": 100 * sum(1 for c, e in zip(dc, de) if e > 0 and c <= 0) / n,
            "TB_dat_hon_kem_hon_bi_troi": 100 * sum(1 for c, e in zip(dc, de) if e <= 0 and c > 0) / n,
            "TN_re_hon_kem_hon": 100 * sum(1 for c, e in zip(dc, de) if e <= 0 and c <= 0) / n}


def ve_ce_plane(dc, de, dich: Path, lam: float, don_vi_c: str = "", don_vi_e: str = "",
                ngon_ngu: str = "vi", ten_e: str = "", diem: Optional[Sequence[Optional[float]]] = None
                ) -> Dict[str, Any]:
    """Mặt phẳng chi phí–hiệu quả. `ten_e`: tên của hiệu quả (25/12/2026: trục hoành chỉ in «ΔE», không nói là hiệu quả
    nào). `diem`: (ΔC, ΔE, ICER) của bảng kết quả G6; có thì hình in đúng số đó. 25/12/2026: trung bình các lần lặp cho
    ICER 3.247.421 trong khi bài in 3.249.763. PSA nhập từ tệp không có ước lượng điểm thì dùng trung bình."""
    BC.kiem_ngon_ngu(ngon_ngu)
    plt = BC.plt_chuan()
    vi = ngon_ngu == "vi"
    mc, me = sum(dc) / len(dc), sum(de) / len(de)
    icer = mc / me if me != 0 else None
    ten_diem = "Trung bình" if vi else "Mean"
    if diem is not None:
        mc, me, icer = diem
        ten_diem = "Ước lượng điểm" if vi else "Point estimate"
    fig, ax = plt.subplots(figsize=(5.8, 4.8))
    ax.scatter(de, dc, s=5, color="#1f4e79", alpha=0.25, lw=0)
    ax.scatter([me], [mc], s=50, color="#a23b2a", edgecolor="black", zorder=4,
               label=f"{ten_diem}: ICER = {'—' if icer is None else BC.so_nghin(icer, ngon_ngu)}"
                     + (f" {don_vi_c}" if don_vi_c and icer is not None else ""))
    xl = max(abs(min(de)), abs(max(de))) * 1.1
    yl = max(abs(min(dc)), abs(max(dc)), abs(lam * xl)) * 1.05
    ax.plot([-xl, xl], [-lam * xl, lam * xl], color="#2e7d32", lw=1.0, ls="--",
            label=f"λ = {BC.so_nghin(lam, ngon_ngu)}" + (f" {don_vi_c}" if don_vi_c else "")
                  + (f"/{don_vi_e}" if don_vi_c and don_vi_e else ""))
    ax.axhline(0, color="#555555", lw=0.7)
    ax.axvline(0, color="#555555", lw=0.7)
    ax.set_xlim(-xl, xl)
    ax.set_ylim(-yl, yl)
    gp = goc_phan_tu(dc, de)

    def _pt(p: float) -> str:  # nửa lên trên trị thập phân, như bài: 0,8525 là 85,3%, không phải 85,2%
        return so(BC._nua_len(round(p, 6), 1), 1, ngon_ngu) + "%"

    for (x, y, k) in ((0.97, 0.97, "DB_dat_hon_hieu_qua_hon"), (0.97, 0.03, "TN_re_hon_hieu_qua_hon_troi"),
                      (0.03, 0.97, "TB_dat_hon_kem_hon_bi_troi"), (0.03, 0.03, "TN_re_hon_kem_hon")):
        ax.text(x, y, _pt(gp[k]), transform=ax.transAxes, ha="right" if x > 0.5 else "left",
                va="top" if y > 0.5 else "bottom", fontsize=8, color="#555555",
                bbox={"fc": "white", "ec": "none", "pad": 0.8})  # đường λ đi qua hai góc
    p_ce = ceac(dc, de, [lam])[0]
    ax.set_xlabel(("Hiệu quả tăng thêm ΔE" if vi else "Incremental effect ΔE") + (f": {ten_e}" if ten_e else "")
                  + (f" ({don_vi_e})" if don_vi_e else ""))
    ax.set_ylabel(("Chi phí tăng thêm ΔC" if vi else "Incremental cost ΔC") + (f" ({don_vi_c})" if don_vi_c else ""))
    BC.dinh_dang_truc(ax, ngon_ngu, "xy")
    ax.legend(frameon=False, fontsize=7.8, loc="upper left", bbox_to_anchor=(0.0, 0.9))
    ax.set_title((f"Có hiệu quả chi phí tại λ: {_pt(100 * p_ce)} lần lặp" if vi else
                  f"Cost-effective at λ: {_pt(100 * p_ce)} of iterations"), fontsize=8.5)
    kq = {"loai": "ce_plane", "lap": len(dc), "diem_d_chi_phi": mc, "diem_d_hieu_qua": me, "icer": icer, "lambda": lam,
          "goc_phan_tu_pt": gp, "p_hieu_qua_chi_phi": p_ce,
          "ghi_chu": ("ICER = TB(ΔC)/TB(ΔE) của các lần lặp." if diem is None else
                      "ΔC, ΔE, ICER là ước lượng điểm của bảng kết quả G6; đám mây là các lần lặp bootstrap.")
          + " Ngưỡng λ do bác sĩ/nhà quản lý chọn theo bối cảnh. Cần bác sĩ kiểm chứng."}
    BC.luu(fig, dich, so_lieu=kq)
    return kq


def ve_chuoi_thoi_gian(thoi_diem, y, n_truoc: int, he_so, dich: Path, ten_y: str = "", ten_t: str = "",
                       ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Hình chuỗi thời gian ngắt quãng (04/12/2026; Bernal 2017, PMID 27283160, khuyến nghị LUÔN vẽ): điểm quan sát,
    đường hồi quy phân đoạn khớp từ β̂ GLS của G6 (`hoi_quy_phan_doan` — chỉ số t = 1..n, β = [β0, β1, β2, β3]), đường
    PHẢN THỰC (xu hướng trước kéo dài, nét đứt) và vạch can thiệp. Trục hoành là giá trị thật của cột thời điểm."""
    BC.kiem_ngon_ngu(ngon_ngu)
    thoi_diem, y = [float(v) for v in thoi_diem], [float(v) for v in y]
    n = len(y)
    if n != len(thoi_diem) or len(he_so) != 4 or not 0 < n_truoc < n:
        raise LoiBieuDo("chuỗi thời gian: số điểm/hệ số không khớp")
    b0, b1, b2, b3 = (float(v) for v in he_so)
    t1 = n_truoc + 1
    khop = [b0 + b1 * i + (b2 + b3 * (i - t1) if i >= t1 else 0.0) for i in range(1, n + 1)]
    phan_thuc = [b0 + b1 * i for i in range(1, n + 1)]
    plt = BC.plt_chuan()
    vi = ngon_ngu == "vi"
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    ax.scatter(thoi_diem, y, s=16, color="#1f4e79", zorder=3, label="Quan sát" if vi else "Observed")
    ax.plot(thoi_diem[:n_truoc], khop[:n_truoc], color="#1f4e79", lw=1.6,
            label="Hồi quy phân đoạn" if vi else "Segmented regression")
    ax.plot(thoi_diem[n_truoc:], khop[n_truoc:], color="#1f4e79", lw=1.6)
    ax.plot(thoi_diem[n_truoc - 1:], phan_thuc[n_truoc - 1:], color="#a23b2a", lw=1.2, ls="--",
            label="Phản thực (xu hướng trước kéo dài)" if vi else "Counterfactual (pre-trend extended)")
    moc = (thoi_diem[n_truoc - 1] + thoi_diem[n_truoc]) / 2
    ax.axvline(moc, color="#555555", lw=0.8, ls=":")
    ax.set_xlabel(ten_t or ("Thời điểm" if vi else "Time"))
    ax.set_ylabel(ten_y or ("Kết cục" if vi else "Outcome"))
    BC.dinh_dang_truc(ax, ngon_ngu, "xy")
    ax.legend(frameon=False, fontsize=7.8)
    kq = {"loai": "chuoi_thoi_gian", "n": n, "n_truoc": n_truoc, "he_so": [b0, b1, b2, b3], "moc_can_thiep": moc,
          "khop": khop, "phan_thuc": phan_thuc,
          "ghi_chu": "Đường khớp và phản thực từ β̂ REML-AR(1) của G6 (cùng hàm hoi_quy_phan_doan). Cần bác sĩ kiểm "
                     "chứng."}
    BC.luu(fig, dich, so_lieu=kq)
    return kq


def ve_chuoi_thoi_gian_tu_bang(dong, cot_t: str, cot_sau: str, cot_y: str, dich: Path,
                               ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Hình chuỗi thời gian từ bảng một-dòng-mỗi-thời-điểm (lệnh `chuoi-thoi-gian`, 05/12/2026): β̂ từ ĐÚNG hàm phân
    tích G6 (`phan_tich_thiet_ke_dac_thu.chuoi_thoi_gian`, cùng các luật từ chối) rồi vẽ như hinh_g6. Dòng thiếu một
    trong ba cột bị bỏ như hinh_g6 (dropna); chuỗi còn lại phải cách đều, nếu không bộ phân tích từ chối."""
    import phan_tich_thiet_ke_dac_thu as PT  # noqa: PLC0415

    hang = [r for r in dong if all(str(r.get(c, "")).strip() not in THIEU for c in (cot_t, cot_sau, cot_y))]
    try:
        kq = PT.chuoi_thoi_gian(hang, cot_y, cot_t, cot_sau)
    except PT.TuChoi as exc:
        raise LoiBieuDo(str(exc)) from exc
    xep = sorted(hang, key=lambda r: float(r[cot_t]))
    return ve_chuoi_thoi_gian([r[cot_t] for r in xep], [r[cot_y] for r in xep], kq["n_truoc"], kq["he_so"], dich,
                              cot_y, cot_t, ngon_ngu)


def ve_ceac(dc, de, dich: Path, lam_max: float, don_vi: str = "", ngon_ngu: str = "vi", diem: int = 101) -> Dict:
    BC.kiem_ngon_ngu(ngon_ngu)
    if lam_max <= 0:
        raise LoiBieuDo("λ tối đa phải > 0")
    plt = BC.plt_chuan()
    lam = [lam_max * i / (diem - 1) for i in range(diem)]
    p = ceac(dc, de, lam)
    fig, ax = plt.subplots(figsize=(5.8, 3.9))
    ax.plot(lam, p, color="#1f4e79", lw=1.6, label="Can thiệp" if ngon_ngu == "vi" else "Intervention")
    ax.plot(lam, [1 - v for v in p], color="#a23b2a", lw=1.2, ls="--",
            label="So sánh" if ngon_ngu == "vi" else "Comparator")
    ax.set_ylim(0, 1.02)
    ax.set_xlim(0, lam_max)
    BC.dinh_dang_truc(ax, ngon_ngu, "x")
    BC.dinh_dang_truc(ax, ngon_ngu, "y", nd=1)
    ax.set_xlabel(("Ngưỡng sẵn lòng chi trả λ" if ngon_ngu == "vi" else "Willingness to pay λ") +
                  (f" ({don_vi})" if don_vi else ""))
    ax.set_ylabel("Xác suất có hiệu quả chi phí" if ngon_ngu == "vi" else "Probability cost-effective")
    ax.legend(frameon=False, fontsize=8)
    kq = {"loai": "ceac", "lambda": lam, "xac_suat": p, "ghi_chu": "P(λ·ΔE − ΔC > 0). Cần bác sĩ kiểm chứng."}
    BC.luu(fig, dich, so_lieu=kq)
    return kq


def ve_tornado(dong, dich: Path, co_so: float, ten_kq: str = "", ngon_ngu: str = "vi") -> Dict[str, Any]:
    BC.kiem_ngon_ngu(ngon_ngu)
    for c in ("tham_so", "ket_qua_thap", "ket_qua_cao"):
        if c not in dong[0]:
            raise LoiBieuDo(f"bảng tornado thiếu cột «{c}»")
    hang = [{"tham_so": r["tham_so"], "thap": so_hoc(r["ket_qua_thap"], "ket_qua_thap"),
             "cao": so_hoc(r["ket_qua_cao"], "ket_qua_cao"), "gt_thap": r.get("gia_tri_thap", ""),
             "gt_cao": r.get("gia_tri_cao", "")} for r in dong]
    hang.sort(key=lambda h: abs(h["cao"] - h["thap"]))
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(6.4, 0.42 * len(hang) + 1.4))
    for i, h in enumerate(hang):
        ax.barh(i, h["thap"] - co_so, left=co_so, color="#1f4e79", height=0.6)
        ax.barh(i, h["cao"] - co_so, left=co_so, color="#a23b2a", height=0.6)
        for gt, x in ((h["gt_thap"], h["thap"]), (h["gt_cao"], h["cao"])):
            if gt:
                ax.text(x, i, f" {gt} ", va="center", ha="left" if x >= co_so else "right", fontsize=7.2)
    dau = [h[c] for h in hang for c in ("thap", "cao")]
    cho = max([BC.rong_chu_inch(f" {h[c]} ", co=7.2) for h in hang for c in ("gt_thap", "gt_cao") if h[c]], default=0.0)
    khung = ax.get_position().width * fig.get_figwidth()
    lan = (max(dau) - min(dau)) * (cho + 0.05) / max(khung - 2 * cho - 0.1, 0.5)   # bề ngang của chữ, theo đơn vị trục
    ax.set_xlim(min(dau) - lan, max(dau) + lan)
    ax.axvline(co_so, color="#222222", lw=0.9)
    ax.set_yticks(range(len(hang)))
    ax.set_yticklabels([h["tham_so"] for h in hang])
    BC.dinh_dang_truc(ax, ngon_ngu, "x")
    vi = ngon_ngu == "vi"
    ax.set_xlabel((ten_kq or ("Kết quả" if vi else "Outcome"))
                  + f"; {'giá trị cơ sở' if vi else 'base case'} {BC.so_truc(co_so, ngon_ngu)}")
    import matplotlib.patches as mp  # noqa: PLC0415

    ax.legend(handles=[mp.Patch(color="#1f4e79", label="Giá trị thấp của tham số" if vi else "Low parameter value"),
                       mp.Patch(color="#a23b2a", label="Giá trị cao của tham số" if vi else "High parameter value")],
              frameon=False, fontsize=7.6, loc="lower right")
    kq = {"loai": "tornado", "co_so": co_so, "tham_so": hang[::-1],
          "ghi_chu": "Xếp theo độ rộng (tham số ảnh hưởng nhất ở trên). Cần bác sĩ kiểm chứng."}
    BC.luu(fig, dich, so_lieu=kq)
    return kq


def ve_chu_de(dong, cot: str, dich: Path, ngon_ngu: str = "vi", nhan: str = "") -> Dict[str, Any]:
    """Tần suất các CHỦ ĐỀ/MÃ đã gán trong nghiên cứu định tính (21/11/2026): mỗi dòng là một đơn vị phân tích (bản gỡ
    băng, đoạn trích), ô có thể ghi nhiều chủ đề; thanh ngang = số đơn vị mang chủ đề — cùng phép đếm
    `phan_tich_thiet_ke_dac_thu.dinh_tinh` của G6 (ô rỗng bị bỏ). Chỉ là MÔ TẢ tần suất: không thay phân tích chủ đề của
    nhóm nghiên cứu. 24/12/2026: bỏ khoảng tin cậy — mẫu chọn có chủ đích không suy rộng thống kê."""
    import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

    BC.kiem_ngon_ngu(ngon_ngu)
    if not dong or cot not in dong[0]:
        raise LoiBieuDo(f"bảng chủ đề thiếu cột «{cot}»")
    dem: Dict[str, int] = {}
    ban = [cd for r in dong if (cd := PTD.tach_chu_de(r.get(cot)))]  # số trên hình phải trùng số G6 đã ghi
    for v in (x for cd in ban for x in cd):
        dem[v] = dem.get(v, 0) + 1
    n = len(ban)
    if not n:
        raise LoiBieuDo(f"cột «{cot}» không có chủ đề nào được gán")
    hang = [{"chu_de": k, "n": v, "ty_le": v / n} for k, v in sorted(dem.items(), key=lambda x: (-x[1], x[0]))]
    vi = ngon_ngu == "vi"
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(6.6, 0.42 * len(hang) + 1.5))
    y = list(range(len(hang)))[::-1]
    ax.barh(y, [h["n"] for h in hang], height=0.6, color="#1f4e79", alpha=0.85)
    for yy, h in zip(y, hang):
        ax.text(h["n"] + 0.01 * n, yy, f"{BC.so_dem(h['n'], ngon_ngu)}/{BC.so_dem(n, ngon_ngu)}", va="center",
                fontsize=7.4)
    ax.set_yticks(y)
    ax.set_yticklabels([h["chu_de"] for h in hang], fontsize=8)
    ax.set_xlim(0, n * 1.08)
    ax.xaxis.get_major_locator().set_params(integer=True)
    ax.set_xlabel(f"Số bản gỡ băng có chủ đề (trong {BC.so_dem(n)} bản)" if vi else
                  f"Transcripts with the theme (of {BC.so_dem(n, ngon_ngu)})")
    if nhan:
        ax.set_title(nhan, fontsize=9)
    BC.dinh_dang_truc(ax, ngon_ngu, "x")
    ax.xaxis.grid(True, color="#e5e5e5", lw=0.6)
    ax.set_axisbelow(True)
    kq = {"loai": "chu_de", "cot": cot, "n": n, "so_chu_de": len(hang), "chu_de": hang,
          "ghi_chu": "Tần suất mô tả các mã đã gán — không thay phân tích chủ đề (COREQ/SRQR). Cần bác sĩ kiểm chứng."}
    BC.luu(fig, dich, so_lieu=kq)
    return kq


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 4. DÒNG LỆNH
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lenh", choices=("so-do-luong", "so-do-thiet-ke", "rob", "ce-plane", "ceac", "tornado", "chu-de",
                                     "chuoi-thoi-gian"))
    ap.add_argument("--du-lieu", required=True, type=Path)
    ap.add_argument("--ra", required=True, type=Path)
    ap.add_argument("--chuan", default="")
    ap.add_argument("--bo-kiem-so", action="store_true", help="vẽ dù số học lệch (KHÔNG dùng cho bản nộp)")
    ap.add_argument("--cong-cu", default="")
    ap.add_argument("--nguong-chi-tra", type=float)
    ap.add_argument("--lambda-toi-da", type=float)
    ap.add_argument("--don-vi-chi-phi", default="")
    ap.add_argument("--don-vi-hieu-qua", default="")
    ap.add_argument("--co-so", type=float)
    ap.add_argument("--ten-ket-qua", default="")
    ap.add_argument("--cot", default="", help="chu-de: cột chứa chủ đề/mã đã gán")
    ap.add_argument("--cot-thoi-diem", default="", help="chuoi-thoi-gian: cột thời điểm (cách đều)")
    ap.add_argument("--cot-sau", default="", help="chuoi-thoi-gian: cột giai đoạn (0 trước, 1 sau can thiệp)")
    ap.add_argument("--cot-ket-cuc", default="", help="chuoi-thoi-gian: cột giá trị tổng hợp của chuỗi")
    ap.add_argument("--don-vi-thoi-gian", default="tháng", help="so-do-thiet-ke: đơn vị của cột tu, den")
    ap.add_argument("--moc-0", default="", help="so-do-thiet-ke: mốc 0 là ngày gì")
    ap.add_argument("--ngon-ngu", default="vi", choices=BC.NGON_NGU)
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 3 if exc.code else 0
    try:
        dong = doc_csv(a.du_lieu)
        if a.lenh == "so-do-luong":
            kq = ve_so_do_luong(dong, a.ra, a.chuan, a.ngon_ngu, a.bo_kiem_so)
            print(f"✅ sơ đồ luồng: {sum(len(v) for v in kq['nhanh'].values())} hộp" +
                  (f" · ⚠ lệch số học: {kq['loi_so_hoc']}" if kq["loi_so_hoc"] else " · số học khớp"))
        elif a.lenh == "so-do-thiet-ke":
            if not a.moc_0:
                print("❌ so-do-thiet-ke cần --moc-0")
                return 3
            cua = [{"nhan": r["nhan"], "tu": so_hoc(r["tu"], "tu"), "den": so_hoc(r["den"], "den")} for r in dong]
            ve_so_do_thiet_ke({"don_vi": a.don_vi_thoi_gian, "moc_0": a.moc_0, "cua_so": cua}, a.ra, a.ngon_ngu)
            print(f"✅ sơ đồ thiết kế: {len(cua)} cửa sổ thời gian")
        elif a.lenh == "chuoi-thoi-gian":
            cot = (a.cot_thoi_diem, a.cot_sau, a.cot_ket_cuc)
            if not all(cot):
                print("❌ chuoi-thoi-gian cần --cot-thoi-diem, --cot-sau và --cot-ket-cuc")
                return 3
            kq = ve_chuoi_thoi_gian_tu_bang(dong, *cot, a.ra, a.ngon_ngu)
            print(f"✅ chuỗi thời gian: {kq['n_truoc']} điểm trước + {kq['n'] - kq['n_truoc']} điểm sau can thiệp")
        elif a.lenh == "chu-de":
            if not a.cot:
                print("❌ chu-de cần --cot")
                return 3
            kq = ve_chu_de(dong, a.cot, a.ra, a.ngon_ngu)
            print(f"✅ chủ đề: {kq['so_chu_de']} chủ đề trên {kq['n']} đơn vị phân tích")
        elif a.lenh == "rob":
            kq = ve_rob(dong, a.ra, a.cong_cu, a.ngon_ngu)
            print(f"✅ RoB: {len(kq['danh_gia'])} nghiên cứu × {len(kq['mien'])} miền")
        elif a.lenh in ("ce-plane", "ceac"):
            psa = doc_psa(dong)
            if a.lenh == "ce-plane":
                if a.nguong_chi_tra is None:
                    print("❌ ce-plane cần --nguong-chi-tra")
                    return 3
                kq = ve_ce_plane(psa["dc"], psa["de"], a.ra, a.nguong_chi_tra, a.don_vi_chi_phi, a.don_vi_hieu_qua,
                                 a.ngon_ngu)
                print(f"✅ CE plane: ICER = {so(kq['icer'], 0)} · có hiệu quả chi phí "
                      f"{so(100 * kq['p_hieu_qua_chi_phi'], 1)}%")
            else:
                if a.lambda_toi_da is None:
                    print("❌ ceac cần --lambda-toi-da")
                    return 3
                ve_ceac(psa["dc"], psa["de"], a.ra, a.lambda_toi_da, a.don_vi_chi_phi, a.ngon_ngu)
                print("✅ CEAC")
        else:
            if a.co_so is None:
                print("❌ tornado cần --co-so")
                return 3
            ve_tornado(dong, a.ra, a.co_so, a.ten_ket_qua, a.ngon_ngu)
            print("✅ tornado")
        print(f"   → {a.ra.with_suffix('.png')}")
    except LoiBieuDo as exc:
        print(f"❌ {exc}")
        return 2
    print("Cần bác sĩ kiểm chứng.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
