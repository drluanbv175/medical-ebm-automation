#!/usr/bin/env python3
"""chuoi_tu_dong.py — MỘT LỆNH chạy trọn các khâu máy G0→G10 của một đề tài, dừng đúng chỗ cần người (22/12/2026).

VÌ SAO (bác sĩ 22/12/2026, nguyên văn): «G0 Câu hỏi nghiên cứu, tính khả thi và G1 Thiết kế, đề cương lõi phải đạt sự
tự động;G4 ✍ Kế hoạch phân tích (SAP) (SOP) phải được thực hiện tự động;G5 ✍ Dữ liệu thực hiện một cách tự động và cùng
tôi ; G6 Phân tích phải thực hiện tự động;G7 Bản thảo phải tự động;G8 ✍ Bình duyệt phải tự động và kết hợp API Claude;G9
✍ Liêm chính tác giả cũng phải tự động;G10 ✍ Khoá gói phát hành cũng phải tự động;Tất cả vấn đề phải xuyên suốt đồng
bộ;Vấn đề cần ký là chuẩn bị hồ sơ một cách đầy đủ (G2) và tôi sẽ đưa dữ liệu thật vào hệ thống». Đo cùng ngày:
`run_pipeline.py` chỉ gọi `run_gN_auto.py` của mười một cổng; các khâu BÊN TRONG G5–G10 (tiếp nhận, làm sạch, chạy trọn
SAP, tái chạy, diễn giải, kiểm trích dẫn, bình duyệt qua Claude API) phải nhớ và gõ tay từng lệnh theo đúng thứ tự.

LÀM GÌ. Bảng `KHAU` khai mọi khâu theo thứ tự. Mỗi lượt, lệnh đi từ khâu đầu, ĐO SỐNG trạng thái từng khâu bằng chính
hàm chấm của cổng, bỏ qua khâu đã xong, chạy khâu máy còn thiếu rồi đo lại; gặp khâu không phải của máy thì DỪNG và nói
rõ cần gì:
  CHO_DU_LIEU    dữ liệu thật / dữ kiện thật của bác sĩ (hộp dữ liệu `~/NhapLieu/<mã>/`, ngoài repo, ngoài OneDrive);
  CHO_KY         chữ ký/xác nhận của vai có thẩm quyền — kèm lệnh người ký tự chạy;
  CHO_DUYET_CHI  gọi Claude API (G8): đã chạy khô, in số tiền ước tính, chờ lời duyệt chi;
  CHO_SOAN       phần lời do agent soạn (kèm tên agent chủ và tiêu chí còn thiếu);
  KHONG_DO_DUOC  · LOI_MAY.
Chạy lại lệnh bất cứ lúc nào: đi tiếp từ chỗ dừng, không làm lại khâu đã xong. Đầu vào của một khâu đổi (băm nội dung)
⇒ khâu đó chạy lại, các khâu sau theo đó — trừ khâu thuộc cổng ĐÃ KHOÁ (giữ nguyên) và sản phẩm đã có người/agent biên
tập (không ghi đè im lặng: dừng, hỏi `--lam-lai <khâu>`).

HỘP DỮ LIỆU `~/NhapLieu/<mã>/` — bác sĩ chỉ cần đặt tệp vào, một trong các đường:
  · `da_doi_chieu.xlsx` (hoặc .sav): bản đã đối chiếu, tiếp nhận ngay;
  · `lan1.xlsx` + `lan2.xlsx` (hoặc .sav): nhập kép ⇒ máy so từng ô; trùng khớp thì tiếp nhận, còn lệch thì in số ô lệch
    và tệp chi tiết để đối chiếu phiếu gốc;
  · kho của hệ nhập liệu cục bộ (`nhap_lieu_cuc_bo.py`): người giữ dữ liệu tự xuất (cần PIN);
  · `du_lieu.csv`: tệp đã khử định danh theo đúng từ điển (REDCap/HIS).
  · `giai_quyet_truy_van.csv`: trả lời truy vấn của bộ làm sạch.

RANH GIỚI: KHÔNG ký, KHÔNG khoá dữ liệu, KHÔNG duyệt đặc tả/công thức, KHÔNG bật cờ xác nhận nào; chỉ gọi các công cụ
trong `CONG_CU_DUOC_GOI`, từ chối mọi cờ trong `CO_CAM`. Claude API chỉ được gọi khi có ĐỦ `--duyet-chi "<nguyên văn lời
bác sĩ>"` và `--tran-usd` không thấp hơn số chạy khô. Mặc định chỉ in kế hoạch; `--chay` mới chạy.

Dùng:
    python3 tools/chuoi_tu_dong.py --study <mã>                       # xem: đang ở khâu nào, kế tiếp là gì
    python3 tools/chuoi_tu_dong.py --study <mã> --chay                # chạy tới chỗ cần người
    python3 tools/chuoi_tu_dong.py --study <mã> --chay --duyet-chi "<lời bác sĩ>" --tran-usd 5
    python3 tools/chuoi_tu_dong.py --study <mã> --kiem-truoc          # có dữ liệu là chạy được ngay chưa?
Mã thoát: 0 trọn chuỗi đã khoá · 1 dừng chờ (dữ liệu, chữ ký, duyệt chi, soạn) · 2 không đo được · 3 tham số sai/từ chối
· 4 lỗi máy ở một khâu. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TOOLS = BASE / "tools"
for _p in (str(TOOLS), str(BASE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SCHEMA = "chuoi_tu_dong/v1"
TEP_SO = "CHUOI_TU_DONG.json"
CAN_KIEM = "Cần bác sĩ kiểm chứng."
_MA_DE_TAI = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

XONG, CAN_CHAY, CHO_DU_LIEU, CHO_KY = "XONG", "CAN_CHAY", "CHO_DU_LIEU", "CHO_KY"
CHO_DUYET_CHI, CHO_SOAN, KHONG_DO_DUOC, LOI_MAY = "CHO_DUYET_CHI", "CHO_SOAN", "KHONG_DO_DUOC", "LOI_MAY"
_BIEU_TUONG = {XONG: "✅", CAN_CHAY: "▶", CHO_DU_LIEU: "📥", CHO_KY: "✍", CHO_DUYET_CHI: "💳", CHO_SOAN: "🤖",
               KHONG_DO_DUOC: "⚪", LOI_MAY: "🔴"}
_NHAN = {CHO_DU_LIEU: "CẦN DỮ LIỆU / DỮ KIỆN THẬT", CHO_KY: "GÓI KÝ ĐÃ CHUẨN BỊ", CHO_DUYET_CHI: "CHỜ DUYỆT CHI",
         CHO_SOAN: "AGENT SOẠN PHẦN LỜI", KHONG_DO_DUOC: "KHÔNG ĐO ĐƯỢC", LOI_MAY: "LỖI MÁY", CAN_CHAY: "SẴN SÀNG CHẠY"}

#: Danh sách ĐÓNG các công cụ chuỗi được gọi — không có công cụ ký, khoá, duyệt.
CONG_CU_DUOC_GOI = frozenset({
    "run_pipeline.py", "dung_goi_ky.py", "run_g5_auto.py", "nhap_lieu_excel.py", "import_real_dataset.py",
    "clean_research_dataset.py", "chay_sap_g6.py", "run_g6_auto.py", "tai_chay_g6.py", "dien_giai_ket_qua.py",
    "run_g7_auto.py", "check_citations.py", "go_khung_ban_thao_g7.py", "phan_bien_doc_lap_api.py", "run_g8_auto.py",
    "run_g9_auto.py", "run_g10_assemble.py", "neo_xuyen_cong.py", "bien_phai_sinh.py", "hinh_g6.py"})
#: Cờ mang nghĩa xác nhận/ký/ghi đè thay người — không bao giờ xuất hiện trong lệnh của chuỗi.
CO_CAM = ("--i-confirm", "--i-know", "--confirm", "--reviewer", "--chap-nhan-tu-dien-moi", "--ghi-de", "--decision",
          "--vai", "--tham-chieu", "--da-soat")
#: Lệnh con bị cấm của các công cụ có nhiều lệnh con.
LENH_CON_CAM = {"bien_phai_sinh.py": ("duyet",), "chay_sap_g6.py": ("duyet",), "neo_xuyen_cong.py": ("ghi",)}
DE_CUONG = ("G0", "G1", "G2", "G3", "G4")


class TuChoi(ValueError):
    """Lệnh ngoài danh sách cho phép hoặc tham số sai — không chạy gì."""


# ───────────────────────────── tiện ích ─────────────────────────────
def _doc_json(p: Path) -> Dict[str, Any]:
    try:
        v = json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _bam_tep(p: Optional[Path]) -> str:
    if p is None:
        return "-"
    try:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    except OSError:
        return "-"


def _dau(*phan: Any) -> str:
    """Dấu vân tay đầu vào của một khâu: băm nội dung tệp (Path) và chuỗi (còn lại), theo thứ tự."""
    h = hashlib.sha256()
    for x in phan:
        h.update((_bam_tep(x) if isinstance(x, Path) else json.dumps(x, ensure_ascii=False, sort_keys=True,
                                                                    default=str)).encode("utf-8") + b"\0")
    return h.hexdigest()[:16]


def kiem_lenh(lenh: Sequence[str], cho_goi_api: bool = False) -> None:
    """Rào thi hành: chỉ công cụ trong danh sách đóng, không cờ ký/xác nhận/ghi đè, API chỉ khi đã duyệt chi."""
    ten, tham = lenh[0], [str(x) for x in lenh[1:]]
    if ten not in CONG_CU_DUOC_GOI:
        raise TuChoi(f"công cụ ngoài danh sách cho phép: {ten}")
    for x in tham:
        if any(x == c or x.startswith((c + "-", c + "=")) for c in CO_CAM):
            raise TuChoi(f"cờ mang nghĩa xác nhận/ghi đè thay người: {x}")
    if tham and tham[0] in LENH_CON_CAM.get(ten, ()):
        raise TuChoi(f"lệnh con dành cho người: {ten} {tham[0]}")
    if "--goi-api" in tham and not cho_goi_api:
        raise TuChoi("gọi Claude API khi chưa có lời duyệt chi")


def _chay_that(lenh: Sequence[str], giay: int = 5400) -> Tuple[int, str]:
    r = subprocess.run([sys.executable, "-B", str(TOOLS / lenh[0]), *map(str, lenh[1:])], cwd=str(BASE),
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=giay,
                       env=os.environ.copy())
    return r.returncode, (r.stdout + "\n" + r.stderr).strip()


@dataclass
class KetQua:
    """Trạng thái sống của một khâu. `lenh` chỉ có nghĩa khi CAN_CHAY; `can_lam` nói với người đọc."""

    trang_thai: str
    ly_do: str = ""
    lenh: List[List[str]] = field(default_factory=list)
    can_lam: List[str] = field(default_factory=list)
    chu: str = ""
    dau_vao: str = ""
    ma_dat: Tuple[int, ...] = (0,)


@dataclass
class BoiCanh:
    study: str
    out: Path
    hop: Path
    topic: Optional[str] = None
    tap_chi: Optional[str] = None
    duyet_chi: str = ""
    tran_usd: Optional[float] = None
    lam_lai: Tuple[str, ...] = ()
    chay: Callable[[Sequence[str]], Tuple[int, str]] = _chay_that
    do_cong: Optional[Callable[["BoiCanh", str], Dict[str, Any]]] = None
    so: Dict[str, Any] = field(default_factory=dict)
    nho: Dict[str, Any] = field(default_factory=dict)
    da_lam_lai: set = field(default_factory=set)

    @property
    def meta(self) -> Dict[str, Any]:
        return _doc_json(self.out / "study_meta.json")

    def tep(self, khuon: str) -> Path:
        return self.out / khuon.format(s=self.study)

    def ban_ghi(self, ma: str) -> Dict[str, Any]:
        v = (self.so.get("khau") or {}).get(ma)
        return v if isinstance(v, dict) else {}


def cong(ctx: BoiCanh, g: str) -> Dict[str, Any]:
    """Trạng thái SỐNG của một cổng: {da_khoa, muc, status, vi_tri, viec_he, muc_nguoi, vai, khong_do, ly_do}. Dùng
    đúng các hàm của `buoc_dang_mo` (chấm sống + sổ khoá + bảng trách nhiệm) — một nguồn sự thật."""
    if g in ctx.nho:
        return ctx.nho[g]
    kq = (ctx.do_cong or do_cong_that)(ctx, g)
    ctx.nho[g] = kq
    return kq


def do_cong_that(ctx: BoiCanh, g: str) -> Dict[str, Any]:
    import buoc_dang_mo as BDM  # noqa: PLC0415

    co, song, muc = BDM._do_cong(g, ctx.study, ctx.out, BDM._cham_that)
    khoa, ly = BDM._da_khoa(g, muc, ctx.study, ctx.out, BDM._khoa_g2_that)
    mo, l1 = BDM._doc_mo_khoa(BDM._mo_khoa_that, ctx.study, ctx.out)
    tc, l2 = BDM._doc_mo_khoa(BDM._tu_choi_that, ctx.study, ctx.out)
    pm, l3 = BDM._doc_mo_khoa(BDM._phai_mo_lai_that, ctx.study, ctx.out)
    khoa, ly = BDM._ap_so_khoa(g, khoa, ly, mo, l1 or l2 or l3, tc, pm)
    ra: Dict[str, Any] = {"da_khoa": khoa, "muc": muc, "status": str(song.get("status") or muc), "co_tai_lieu": co,
                          "ly_do": ly, "khong_do": muc == BDM.CS.KHONG_DO_DUOC or khoa is None, "dat_muc": False,
                          "ket_luan": None, "viec_he": [], "muc_nguoi": [], "vai": [], "cho_cong": []}
    if khoa is True or muc == BDM.CHUA_CHAY or ra["khong_do"]:
        return ra
    tom = BDM._tom_hoan_thien(BDM._goi_trach_nhiem(BDM._trach_nhiem_that, ctx.study, g, ctx.out)) or {}
    ra.update({"dat_muc": BDM._muc_cho_phep_khoa(g, muc, ra["status"])[0], "ket_luan": tom.get("ket_luan"),
               "viec_he": list(tom.get("viec_he_lam_tiep") or []), "vai": list(tom.get("vai") or []),
               "muc_nguoi": [f"{m['id']}: {m['label']}" for m in tom.get("muc_du_kien") or []]
               + list(tom.get("muc_ky_nguoi") or []), "cho_cong": list(tom.get("cho_cong") or []),
               "dat_chuan": tom.get("ket_luan") in BDM._HOAN_THIEN_MA_0})
    return ra


def da_khoa(ctx: BoiCanh, g: str) -> bool:
    return cong(ctx, g).get("da_khoa") is True


def lenh_ky(ctx: BoiCanh, g: str) -> List[str]:
    """Lệnh NGƯỜI KÝ tự chạy (chuỗi chỉ in ra, không bao giờ chạy)."""
    import dung_goi_ky as DGK  # noqa: PLC0415

    if DGK._vai_ky(g):
        return DGK._lenh_cong_cung(g, ctx.study)
    return [f"xác nhận {g} ở exports/{ctx.study}/study_meta.json → gate_params.{g} (dấu nội dung in ở "
            f"python3 tools/{g.lower()}_quality_gate.py --study {ctx.study} --no-write)"]


def ket_cong(g: str) -> Callable[[BoiCanh], KetQua]:
    """Khâu CHỐT của một cổng: máy đã làm hết phần của mình chưa, còn chữ ký hay còn phần lời?"""

    def do(ctx: BoiCanh) -> KetQua:
        c = cong(ctx, g)
        if c.get("da_khoa") is True:
            return KetQua(XONG, "đã khoá")
        if c.get("khong_do") or c.get("ket_luan") == KHONG_DO_DUOC:
            return KetQua(KHONG_DO_DUOC, f"{g}: {c.get('ly_do') or c.get('status')}")
        if c.get("viec_he"):
            return KetQua(CHO_SOAN, f"{c['status']} — {len(c['viec_he'])} tiêu chí chưa đạt",
                          can_lam=list(c["viec_he"]), chu=f"dieu-phoi-{g.lower()}")
        if c.get("dat_muc") and c.get("dat_chuan"):
            return KetQua(CHO_KY, f"{c['status']} — đạt chuẩn, chờ {' / '.join(c.get('vai') or []) or 'vai ký'}",
                          can_lam=lenh_ky(ctx, g))
        if c.get("cho_cong"):
            return KetQua(CHO_KY, f"{c['status']} — chờ khoá {', '.join(c['cho_cong'])}")
        return KetQua(CHO_DU_LIEU, f"{c['status']} — còn dữ kiện thật của {' / '.join(c.get('vai') or []) or 'người'}",
                      can_lam=list(c.get("muc_nguoi") or []))

    return do


def theo_dau(ctx: BoiCanh, ma: str, dau: str, ra: Sequence[Path], lenh: List[List[str]], *, bien_tap: bool = False,
             ma_dat: Tuple[int, ...] = (0,)) -> KetQua:
    """Khâu máy không có phép đo độ tươi riêng: tươi = sản phẩm đủ VÀ dấu đầu vào bằng dấu lượt chạy trước.

    Sản phẩm có sẵn mà sổ chưa ghi (đề tài làm từ trước) ⇒ NHẬN, vì cổng của khâu vẫn chấm sống sản phẩm đó.
    `bien_tap`: sản phẩm được người/agent biên tập tiếp — đầu vào đổi sau khi đã biên tập thì dừng, không ghi đè."""
    can = KetQua(CAN_CHAY, "", lenh, dau_vao=dau, ma_dat=ma_dat)
    if ma in ctx.lam_lai and ma not in ctx.da_lam_lai:
        can.ly_do = "bác sĩ/agent yêu cầu làm lại (--lam-lai)"
        return can
    thieu = [p.name for p in ra if not p.is_file()]
    if thieu:
        can.ly_do = f"chưa có {', '.join(thieu)}"
        return can
    ghi = ctx.ban_ghi(ma)
    if not ghi or ghi.get("dau_vao") == dau:
        return KetQua(XONG, "sản phẩm có sẵn" if not ghi else "tươi theo nội dung đầu vào")
    if bien_tap and ghi.get("dau_ra") != _dau(*ra):
        return KetQua(CHO_SOAN, "đầu vào đã đổi sau khi sản phẩm được biên tập — không tự ghi đè", chu="viet-ban-thao",
                      can_lam=[f"chạy lại với --lam-lai {ma} (bản cũ được giữ thành .bak), rồi chuyển phần lời sang"])
    can.ly_do = "đầu vào đã đổi"
    return can


# ───────────────────────────── G0–G4: đề cương ─────────────────────────────
def _tep_de_cuong(ctx: BoiCanh) -> List[Path]:
    return sorted(p for p in ctx.out.glob("G[0-4]_*.md") if p.is_file()) + [
        p for p in (ctx.tep("DE_CUONG_NOP_HOI_DONG_{s}.md"), ctx.out / "study_meta.json") if p.is_file()]


def do_sinh_de_cuong(ctx: BoiCanh) -> KetQua:
    thieu = [g for g in DE_CUONG if not (ctx.out / f"{g}_checkpoint.json").is_file()]
    if not thieu:
        return KetQua(XONG, "đủ sản phẩm G0–G4")
    m = ctx.meta
    chu_de = ctx.topic or m.get("topic") or m.get("title")
    if not chu_de:
        return KetQua(CHO_DU_LIEU, "đề tài mới chưa có tên", can_lam=['thêm --topic "<tên hoặc mô tả đề tài>"'])
    if ctx.ban_ghi("G0-1").get("dau_vao") == _dau(chu_de, m.get("gate_params")):
        return KetQua(CHO_SOAN, f"đã sinh khung, còn thiếu {', '.join(thieu)}", chu="dieu-phoi-nghien-cuu",
                      can_lam=[f"hoàn thiện nội dung cổng {thieu[0]} rồi chạy lại"])
    return KetQua(CAN_CHAY, f"chưa có {', '.join(thieu)}",
                  [["run_pipeline.py", "--study", ctx.study, "--topic", str(chu_de)]],
                  dau_vao=_dau(chu_de, m.get("gate_params")), ma_dat=(0, 1))


def do_noi_dung_de_cuong(ctx: BoiCanh) -> KetQua:
    """G0–G4 đạt chuẩn (đã khoá, hoặc chỉ còn chữ ký). Cổng chưa đạt đầu tiên là chỗ DUY NHẤT được sửa."""
    for g in DE_CUONG:
        r = ket_cong(g)(ctx)
        if r.trang_thai not in (XONG, CHO_KY):
            r.ly_do = f"{g}: {r.ly_do}"
            return r
    return KetQua(XONG, "G0–G4 đạt chuẩn")


def do_goi_ky_de_cuong(ctx: BoiCanh) -> KetQua:
    if all(da_khoa(ctx, g) for g in DE_CUONG):
        return KetQua(XONG, "G0–G4 đã khoá")
    return theo_dau(ctx, "G4-1", _dau(*_tep_de_cuong(ctx)), [ctx.out / "goi_ky" / f"GOI_KY_{ctx.study}.md"],
                    [["dung_goi_ky.py", "--study", ctx.study, "--ghi"]])


def do_ky_de_cuong(ctx: BoiCanh) -> KetQua:
    cho = [g for g in DE_CUONG if not da_khoa(ctx, g)]
    if not cho:
        return KetQua(XONG, "G0–G4 đã khoá")
    return KetQua(CHO_KY, f"chờ khoá theo thứ tự: {', '.join(cho)}",
                  can_lam=[f"gói ký: exports/{ctx.study}/goi_ky/"] + [x for g in cho for x in lenh_ky(ctx, g)])


# ───────────────────────────── G5: dữ liệu ─────────────────────────────
def _lenh_g(ctx: BoiCanh, g: str) -> List[str]:
    """Lệnh sinh của cổng với tham số đã ghim (dùng đúng bộ khôi phục tham số của nhạc trưởng)."""
    import run_pipeline as RP  # noqa: PLC0415

    cmd = RP._build_cmd(g, ctx.study, ctx.out, ctx.topic, ctx.meta) or []
    if len(cmd) < 2:
        raise TuChoi(f"không dựng được lệnh {g}")
    ra = [Path(cmd[1]).name, *cmd[2:]]
    if ctx.tap_chi and g in ("G7", "G8", "G9") and "--target-journal" not in ra:
        ra += ["--target-journal", ctx.tap_chi]
    return ra


def _nguon_tu_dien(ctx: BoiCanh) -> List[Path]:
    return [ctx.tep("G5_REDCap_dictionary_{s}.csv"), ctx.out / "_ma-thieu-theo-bien.csv", ctx.out / "_nhom-lap.csv"]


def do_bo_cong_cu_g5(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G5") or (ctx.meta.get("real_data_lock") or {}).get("status") == "LOCKED_FOR_ANALYSIS":
        return KetQua(XONG, "dữ liệu đã khoá")
    dau = _dau(ctx.out / "_bo-bien-rieng.csv", ctx.tep("G3_BO_BIEN_SO_{s}.md"), ctx.out / "_ma-thieu-theo-bien.csv",
               ctx.out / "_nhom-lap.csv", ctx.out / "_luat-dq.csv")
    return theo_dau(ctx, "G5-1", dau, [ctx.tep("G5_REDCap_dictionary_{s}.csv"), ctx.out / "G5_checkpoint.json"],
                    [_lenh_g(ctx, "G5")])


def _tep_hop(ctx: BoiCanh, ten: str) -> Optional[Path]:
    for duoi in (".xlsx", ".sav"):
        p = ctx.hop / f"{ten}{duoi}"
        if p.is_file():
            return p
    return None


def _kho_nhap(ctx: BoiCanh) -> bool:
    return ctx.hop.is_dir() and any(ctx.hop.glob("*.sqlite*"))


def nguon_du_lieu(ctx: BoiCanh) -> Tuple[str, List[Path]]:
    """Đường dữ liệu bác sĩ đang dùng trong hộp: (loại, tệp)."""
    dc = _tep_hop(ctx, "da_doi_chieu")
    if dc:
        return "da_doi_chieu", [dc]
    l1, l2 = _tep_hop(ctx, "lan1"), _tep_hop(ctx, "lan2")
    if l1 and l2:
        return "nhap_kep", [l1, l2]
    if l1 or l2:
        return "thieu_mot_lan", [x for x in (l1, l2) if x]
    csv_ = ctx.hop / "du_lieu.csv"
    if csv_.is_file():
        return "csv", [csv_]
    return ("kho", []) if _kho_nhap(ctx) else ("trong", [])


def _da_tiep_nhan(ctx: BoiCanh) -> bool:
    nhan = ctx.meta.get("real_data_intake") or {}
    return str(nhan.get("status") or "").startswith("READY") and bool(nhan.get("raw_readonly_path")) and (
        ctx.out / str(nhan["raw_readonly_path"])).is_file()


def so_dong_mau(ctx: BoiCanh) -> int:
    """Số hàng có kiểm tra nhập của mẫu: đủ cỡ mẫu đã chốt ở G3 cộng một nửa (người từ chối, phiếu hỏng), tròn trăm."""
    g3 = _doc_json(ctx.out / "G3_checkpoint.json")
    n = max([1000.0] + [float(g3[k]) * 1.5 for k in ("confirmed_n", "n_adjusted", "n_total")
                        if isinstance(g3.get(k), (int, float)) and not isinstance(g3.get(k), bool)])
    return min(20000, int(-(-n // 100) * 100))


def do_mau_nhap(ctx: BoiCanh) -> KetQua:
    if _da_tiep_nhan(ctx) or nguon_du_lieu(ctx)[0] != "trong":
        return KetQua(XONG, "đã có dữ liệu trong hộp")
    mau = ctx.hop / f"MAU_NHAP_LIEU_{_dau(*_nguon_tu_dien(ctx))[:8]}.xlsx"
    if mau.is_file():
        return KetQua(XONG, f"mẫu khớp từ điển hiện tại: {mau}")
    return KetQua(CAN_CHAY, "chưa có mẫu nhập liệu của từ điển hiện tại",
                  [["nhap_lieu_excel.py", "mau", "--study", ctx.study, "--ra", str(mau), "--so-dong",
                    str(so_dong_mau(ctx))]], dau_vao=mau.name)


def _so_kep_moi_nhat(ctx: BoiCanh) -> Dict[str, Any]:
    ds = sorted((ctx.out / "nhap_lieu").glob("NHAP_KEP_tom_tat_*.json"))
    return _doc_json(ds[-1]) if ds else {}


def nhac_nguong(ctx: BoiCanh) -> str:
    """Ngưỡng sai nhập liệu phải khai TRƯỚC lần so đầu tiên (G5-AUTO-14 chặn ngưỡng khai sau khi thấy số đo)."""
    import g5_quality_gate as G5  # noqa: PLC0415

    return G5.nhac_khai_nguong(ctx.study, ctx.out)


def do_so_kep(ctx: BoiCanh) -> KetQua:
    loai, tep = nguon_du_lieu(ctx)
    if _khoa_du_lieu(ctx) or loai != "nhap_kep":
        return KetQua(XONG, "không dùng đường nhập kép bằng Excel")
    nhac = nhac_nguong(ctx)
    if nhac:
        return KetQua(CHO_DU_LIEU, "chưa khai ngưỡng sai nhập liệu — máy chưa so để không thấy số đo trước",
                      can_lam=[nhac])
    ra, dau = ctx.hop / "so_sanh", _dau(*tep, *_nguon_tu_dien(ctx))
    if ctx.ban_ghi("G5-3").get("dau_vao") != dau:
        return KetQua(CAN_CHAY, "so từng ô hai lần nhập", [["nhap_lieu_excel.py", "so-sanh", "--study", ctx.study,
                      "--excel1", str(tep[0]), "--excel2", str(tep[1]), "--ra", str(ra)]], dau_vao=dau, ma_dat=(0, 1))
    tom = _so_kep_moi_nhat(ctx)
    if tom.get("trang_thai") == "TRUNG_KHOP":
        return KetQua(XONG, "hai lần nhập trùng khớp từng ô")
    return KetQua(CHO_DU_LIEU, f"nhập kép còn {tom.get('so_o_lech', '?')} ô lệch",
                  can_lam=[f"mở {ra / 'NHAP_KEP_chi_tiet.csv'}, đối chiếu phiếu gốc từng ô, sửa bản sai trong "
                           "lan1/lan2 rồi chạy lại lệnh này"])


def _khoa_du_lieu(ctx: BoiCanh) -> bool:
    return (ctx.meta.get("real_data_lock") or {}).get("status") == "LOCKED_FOR_ANALYSIS" or da_khoa(ctx, "G5")


def do_tiep_nhan(ctx: BoiCanh) -> KetQua:
    if _khoa_du_lieu(ctx):
        return KetQua(XONG, "dữ liệu đã khoá")
    loai, tep = nguon_du_lieu(ctx)
    dau = _dau(loai, *tep, *_nguon_tu_dien(ctx))
    ghi = ctx.ban_ghi("G5-4")
    if _da_tiep_nhan(ctx) and (loai in ("trong", "kho") or not ghi or ghi.get("dau_vao") == dau):
        return KetQua(XONG, f"đã tiếp nhận {ctx.meta['real_data_intake'].get('rows')} hàng")
    if loai in ("da_doi_chieu", "nhap_kep"):
        if ghi.get("dau_vao") == dau and ghi.get("ma_thoat") not in (0, None):
            return KetQua(CHO_DU_LIEU, "tệp nhập còn lỗi/truy vấn — sửa trong Excel theo phiếu gốc rồi chạy lại",
                          can_lam=list(ghi.get("cuoi") or [])[-8:])
        return KetQua(CAN_CHAY, f"tiếp nhận {tep[0].name}",
                      [["nhap_lieu_excel.py", "nhap", "--study", ctx.study, "--excel", str(tep[0]), "--ra",
                        str(ctx.hop / "ra"), "--tiep-nhan"]], dau_vao=dau, ma_dat=(0, 1))
    if loai == "csv":
        td = ctx.tep("G5_REDCap_dictionary_{s}.csv")
        return KetQua(CAN_CHAY, "tiếp nhận du_lieu.csv", [["import_real_dataset.py", "--study", ctx.study, "--data",
                      str(tep[0]), "--dictionary", str(td)]], dau_vao=dau)
    if loai == "kho":
        return KetQua(CHO_DU_LIEU, "dữ liệu đang ở kho nhập liệu cục bộ",
                      can_lam=["người giữ dữ liệu xuất khi hết ô lệch: ~/.ebm-venv/bin/python "
                               f"tools/nhap_lieu_cuc_bo.py xuat --study {ctx.study} --tiep-nhan"])
    if loai == "thieu_mot_lan":
        return KetQua(CHO_DU_LIEU, f"mới có {tep[0].name}",
                      can_lam=["thêm lần nhập còn lại (lan1/lan2) vào hộp dữ liệu"])
    return KetQua(CHO_DU_LIEU, "chưa có dữ liệu thật", can_lam=[
        f"đặt tệp vào {ctx.hop}/ — lan1.xlsx + lan2.xlsx (nhập kép trên MAU_NHAP_LIEU_….xlsx), hoặc da_doi_chieu.xlsx, "
        "hoặc du_lieu.csv đã khử định danh theo đúng từ điển", "rồi chạy lại lệnh này: máy tự so, tiếp nhận, làm sạch"])


def do_lam_sach(ctx: BoiCanh) -> KetQua:
    if _khoa_du_lieu(ctx):
        return KetQua(XONG, "dữ liệu đã khoá")
    nhan = ctx.meta.get("real_data_intake") or {}
    tho = ctx.out / str(nhan.get("raw_readonly_path") or "?")
    td, bc = ctx.tep("G5_REDCap_dictionary_{s}.csv"), _doc_json(ctx.out / "DATA_CLEANING_report.json")
    gq = ctx.hop / "giai_quyet_truy_van.csv"
    dau = _dau(tho, td, ctx.out / "_ma-thieu-theo-bien.csv", gq)
    if ctx.ban_ghi("G5-5").get("dau_vao") != dau and not (
            not ctx.ban_ghi("G5-5") and bc.get("source_sha256") == nhan.get("sha256") and not gq.is_file()):
        lenh = ["clean_research_dataset.py", "--study", ctx.study, "--data", str(tho), "--dictionary", str(td)]
        return KetQua(CAN_CHAY, "làm sạch dữ liệu vừa tiếp nhận",
                      [lenh + (["--query-resolutions", str(gq)] if gq.is_file() else [])], dau_vao=dau,
                      ma_dat=(0, 1, 2))
    if bc.get("status") == "CLEAN_READY_FOR_LOCK" and bc.get("ready_for_lock") is True:
        return KetQua(XONG, "sạch, 0 truy vấn mở")
    return KetQua(CHO_DU_LIEU,
                  f"{bc.get('open_query_count', '?')} truy vấn mở · {bc.get('blocker') or bc.get('status')}",
                  can_lam=[f"đọc exports/{ctx.study}/{bc.get('query_log') or '04_query_logs/'}, đối chiếu phiếu gốc",
                           f"ghi câu trả lời vào {gq} (cột issue_type, column, row, resolution, ly_do, owner_ref, "
                           "resolved_at) rồi chạy lại lệnh này"])


def lenh_khoa_du_lieu(ctx: BoiCanh) -> str:
    """Lệnh khoá đã điền sẵn đường dẫn — người giữ dữ liệu tự chạy vì các cờ --confirm-* là lời xác nhận của họ."""
    bc = _doc_json(ctx.out / "DATA_CLEANING_report.json")
    sap = ctx.tep("G4_A5_SAP_FINAL_{s}.md")
    m = re.search(r"[Pp]hiên bản[^0-9]{0,12}(\d+\.\d+)", sap.read_text(encoding="utf-8")) if sap.is_file() else None
    x = f"exports/{ctx.study}"
    return " ".join([
        "~/.ebm-venv/bin/python tools/lock_analysis_dataset.py", f"--study {ctx.study}",
        f"--clean-data {x}/{bc.get('clean_dataset_path')}", f"--dictionary {x}/G5_REDCap_dictionary_{ctx.study}.csv",
        f"--cleaning-report {x}/DATA_CLEANING_report.json",
        f"--operational-readiness {x}/G5_OPERATIONAL_READINESS.json",
        f"--lock-date {dt.date.today().isoformat()}", "--reviewer-role DATA_GOVERNANCE_QA_REVIEWER",
        "--reviewer-ref <MÃ_NGƯỜI_GIỮ_DỮ_LIỆU>", f"--sap-version {m[1] if m else '<PHIÊN_BẢN_SAP>'}",
        "--confirm-deidentified --confirm-clean-copy --confirm-no-open-query --confirm-sap-locked",
        "--confirm-dictionary-crf-aligned --confirm-access-control-reviewed --confirm-backup-restore-tested",
        "--confirm-retention-plan --confirm-protocol-deviations-reconciled --confirm-audit-trail-reviewed"])


def nhac_thoi_gian(ctx: BoiCanh) -> str:
    """Thời gian thu thập THẬT cho mục Phương pháp của bản thảo; rỗng = đã khai đúng dạng."""
    khai = ((ctx.meta.get("gate_params") or {}).get("G5") or {}).get("thoi_gian_thu_thap")
    try:
        tu, den = (dt.date.fromisoformat(str((khai or {}).get(k))) for k in ("tu", "den"))
        if tu <= den:
            return ""
    except (AttributeError, ValueError):
        pass
    return (f"khai thời gian thu thập THẬT trong exports/{ctx.study}/study_meta.json: "
            'gate_params.G5.thoi_gian_thu_thap = {"tu": "<YYYY-MM-DD>", "den": "<YYYY-MM-DD>"} (bản thảo G7 dùng)')


def do_khoa_du_lieu(ctx: BoiCanh) -> KetQua:
    if _khoa_du_lieu(ctx):
        return KetQua(XONG, "dữ liệu đã khoá")
    san = _doc_json(ctx.out / "G5_OPERATIONAL_READINESS.json").get("status") == "VERIFIED"
    can = [] if san else [f"người giữ dữ liệu điền exports/{ctx.study}/G5_OPERATIONAL_READINESS.json (thẩm định hệ "
                          "nhập liệu, quyền truy cập, thử phục hồi sao lưu, lệch đề cương) và đặt status VERIFIED"]
    can += [x for x in (nhac_thoi_gian(ctx),) if x]
    return KetQua(CHO_KY, "dữ liệu sạch — chờ người giữ dữ liệu khoá", can_lam=can + [lenh_khoa_du_lieu(ctx)])


# ───────────────────────────── G6: phân tích ─────────────────────────────
def kiem_dac_ta(ctx: BoiCanh) -> Dict[str, Any]:
    """Đặc tả SAP máy đọc + công thức phái sinh: {loi, duyet_sap, dau_sap, cho_duyet_ps}. Chỉ đọc."""
    import bien_phai_sinh as BPS  # noqa: PLC0415
    import chay_sap_g6 as CS6  # noqa: PLC0415

    ra: Dict[str, Any] = {"loi": [], "duyet_sap": None, "dau_sap": None, "cho_duyet_ps": []}
    try:
        k = CS6.kiem_dac_ta(ctx.out, CS6.doc_dac_ta(ctx.out))
        ra.update({"duyet_sap": k["duyet"], "dau_sap": k["dau"]})
        ra["loi"] += [f"đặc tả SAP: {x}" for x in k["loi"][:6]]
    except Exception as exc:  # noqa: BLE001 — thiếu/hỏng đặc tả là việc phải sửa trước khi có dữ liệu
        ra["loi"].append(f"đặc tả SAP: {str(exc)[:240]}")
    if (ctx.out / BPS.TEP_DAC_TA).is_file():
        try:
            bien = BPS.doc_dac_ta(ctx.out)
            kq = BPS.kiem_dac_ta(bien, BPS.doc_danh_muc_tu_dien(ctx.out, ctx.study))
            ra["loi"] += [f"biến phái sinh {t}: {v}" for t, v in list(kq.loi.items())[:6]]
            ra["cho_duyet_ps"] = sorted({b.goc for b in bien
                                         if kq.trang_thai[b.ten] in ("CHUA_DUYET", "HET_HIEU_LUC", "SAI_DANG")})
        except Exception as exc:  # noqa: BLE001
            ra["loi"].append(f"biến phái sinh: {str(exc)[:240]}")
    return ra


def do_duyet_dac_ta(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G6"):
        return KetQua(XONG, "G6 đã khoá")
    k = kiem_dac_ta(ctx)
    if k["loi"]:
        return KetQua(CHO_SOAN, f"{len(k['loi'])} lỗi ở đặc tả phân tích", can_lam=k["loi"], chu="phan-tich-thong-ke")
    can = []
    if k["cho_duyet_ps"]:
        can.append(f"~/.ebm-venv/bin/python tools/bien_phai_sinh.py duyet --study {ctx.study} --vai <PI|THONG_KE_VIEN> "
                   "--tham-chieu <MÃ> --ap-dung")
    if k["duyet_sap"] != "DA_DUYET":
        can.append(f"~/.ebm-venv/bin/python tools/chay_sap_g6.py duyet --study {ctx.study} --vai <PI|THONG_KE_VIEN> "
                   "--tham-chieu <MÃ> --ap-dung")
    if can:
        return KetQua(CHO_KY, "đặc tả hợp lệ, khớp SAP — chờ thống kê viên/PI duyệt", can_lam=can)
    return KetQua(XONG, f"đã duyệt (dấu {k['dau_sap']})")


def do_chay_sap(ctx: BoiCanh) -> KetQua:
    import chay_sap_g6 as CS6  # noqa: PLC0415

    if da_khoa(ctx, "G6"):
        return KetQua(XONG, "G6 đã khoá")
    cm = _doc_json(ctx.out / CS6.TEP_KQ_JSON)
    lenh = [["chay_sap_g6.py", "chay", "--study", ctx.study, "--kiem-cheo"]]
    khoa = str((ctx.meta.get("real_data_lock") or {}).get("sha256") or "")
    try:
        dau = CS6.dau_dac_ta(CS6.doc_dac_ta(ctx.out))
    except Exception as exc:  # noqa: BLE001
        return KetQua(KHONG_DO_DUOC, f"không đọc được đặc tả: {str(exc)[:160]}")
    ly = [t for t, sai in (
        ("chưa chạy", not cm), ("đặc tả đã đổi", (cm.get("dac_ta") or {}).get("dau") != dau),
        ("dữ liệu khoá đã đổi", (cm.get("du_lieu_khoa") or {}).get("sha256") != khoa),
        ("bộ máy phân tích đã đổi", cm.get("dau_ma_nguon") != CS6.dau_ma_nguon()),
        ("lượt trước chỉ chạy một phần", bool(cm) and _thieu_phan_tich(ctx, cm))) if sai]
    if ly:
        return KetQua(CAN_CHAY, ly[0], lenh, dau_vao=_dau(dau, khoa), ma_dat=(0, 1))
    loi = [f"{x.get('id')}: {str(x.get('ly_do') or 'lỗi')[:200]}" for x in cm.get("phan_tich") or []
           if x.get("trang_thai") in ("LOI", "THIEU_BANG_CHUNG") or x.get("kiem_cheo") in ("LECH", "LOI")]
    if loi:
        return KetQua(CHO_SOAN, f"{len(loi)} phân tích lỗi hoặc lệch kiểm chéo", can_lam=loi, chu="phan-tich-thong-ke")
    return KetQua(XONG, f"{(cm.get('dem') or {}).get('DA_CHAY')} phân tích đã chạy đủ theo SAP")


def _thieu_phan_tich(ctx: BoiCanh, cm: Dict[str, Any]) -> bool:
    """`chay --chi` ghi đè chỉ mục bằng vài phân tích ⇒ coi như chưa chạy trọn."""
    dt_ = _doc_json(ctx.out / "G6_DAC_TA_SAP.json")
    return {p.get("id") for p in dt_.get("phan_tich") or []} != {p.get("id") for p in cm.get("phan_tich") or []}


def so_he_da_dem(ctx: BoiCanh) -> Dict[str, Any]:
    """Số người theo từng mã kết quả mà G6 đã đếm từ dữ liệu khoá (gợi ý đối chiếu sổ sàng lọc, máy không tự điền)."""
    ra: Dict[str, Any] = {}
    for p in sorted(ctx.out.glob("G6_*_analysis_summary.json")):
        so = (_doc_json(p).get("bo_sung") or {}).get("so_theo_ma_ket_qua")
        if isinstance(so, dict):
            ra.update(so)
    return ra


def do_so_do_luong(ctx: BoiCanh) -> KetQua:
    """Sơ đồ luồng người tham gia: số lấy từ sổ sàng lọc THẬT, máy kiểm số học và đối chiếu n phân tích rồi mới vẽ."""
    import csv  # noqa: PLC0415

    import hinh_g6 as H6  # noqa: PLC0415

    if da_khoa(ctx, "G6"):
        return KetQua(XONG, "G6 đã khoá")
    p = ctx.out / H6.TEP_LUONG.format(study=ctx.study)
    if not p.is_file():
        return KetQua(XONG, "thiết kế này không dùng sơ đồ luồng")
    with p.open(encoding="utf-8-sig", newline="") as f:
        trong = [str(r.get("buoc") or "") for r in csv.DictReader(f) if not str(r.get("n") or "").strip()]
    if trong:
        dem = so_he_da_dem(ctx)
        return KetQua(CHO_DU_LIEU, f"sơ đồ luồng còn {len(trong)} hộp chưa có số từ sổ sàng lọc", can_lam=[
            f"điền cột n trong exports/{ctx.study}/{p.name}: {' · '.join(trong[:14])}"] + (
            ["hệ đếm được từ dữ liệu khoá, dùng để đối chiếu với sổ: "
             + ", ".join(f"{k} = {v:g}" if isinstance(v, (int, float)) else f"{k} = {v}" for k, v in dem.items())]
            if dem else []))
    dau = _dau(p, _bam_uoc_luong(ctx))
    if ctx.ban_ghi("G6-3").get("dau_vao") != dau:
        return KetQua(CAN_CHAY, "vẽ sơ đồ luồng, đối chiếu n phân tích", [["hinh_g6.py", "--study", ctx.study]],
                      dau_vao=dau, ma_dat=(0, 1))
    hinh = _doc_json(ctx.out / H6.TEP_KQ).get("hinh") or []
    muc = next((h for h in hinh if h.get("loai") == "so-do-luong"), {})
    if muc.get("trang_thai") == "DA_VE":
        return KetQua(XONG, "sơ đồ luồng khớp số phân tích")
    return KetQua(CHO_DU_LIEU, "sơ đồ luồng chưa vẽ được",
                  can_lam=[str(muc.get("ly_do") or "không thấy mục sơ đồ luồng trong chỉ mục hình")])


def do_ho_so_phan_tich(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G6"):
        return KetQua(XONG, "G6 đã khoá")
    return theo_dau(ctx, "G6-4", _dau(_bam_uoc_luong(ctx), ctx.tep("G4_A5_SAP_FINAL_{s}.md")),
                    [ctx.tep("G6_A7_ANALYSIS_SCRIPTS_{s}.md")], [_lenh_g(ctx, "G6")])


def _bam_uoc_luong(ctx: BoiCanh) -> str:
    """Băm phần KẾT QUẢ của chỉ mục (không gồm mốc giờ, dấu mã nguồn) — chạy lại ra cùng số thì khâu sau vẫn tươi."""
    cm = _doc_json(ctx.out / "G6_SAP_ket_qua.json")
    return _dau([{k: p.get(k) for k in ("id", "trang_thai", "uoc_luong")} for p in cm.get("phan_tich") or []],
                cm.get("da_so_sanh"), cm.get("gia_dinh"))


def do_tai_chay(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G6"):
        return KetQua(XONG, "G6 đã khoá")
    import tai_chay_g6 as TC  # noqa: PLC0415

    dat, chan, ly = TC.cham_bien_nhan(ctx.out)
    if dat is True:
        return KetQua(XONG, "tái chạy trên bản sao ra đúng từng số")
    dau = _dau(ctx.out / "G6_SAP_ket_qua.json")
    if ctx.ban_ghi("G6-5").get("dau_vao") == dau:
        return KetQua(CHO_SOAN if chan else LOI_MAY, ly, can_lam=[ly], chu="phan-tich-thong-ke")
    return KetQua(CAN_CHAY, "chưa tái chạy lượt hiện hành", [["tai_chay_g6.py", "chay", "--study", ctx.study]],
                  dau_vao=dau, ma_dat=(0, 1))


def do_dien_giai(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G7"):
        return KetQua(XONG, "G7 đã khoá")
    import dien_giai_ket_qua as DG  # noqa: PLC0415

    p = DG.duong_dan(ctx.study, ctx.out)
    if not p.is_file():
        return KetQua(CAN_CHAY, "sinh khung diễn giải từ kết quả", [["dien_giai_ket_qua.py", "mau", "--study",
                                                                    ctx.study]], dau_vao=_bam_uoc_luong(ctx))
    loi = DG.kiem(ctx.study, ctx.out)
    if loi:
        return KetQua(CHO_SOAN, f"diễn giải còn {len(loi)} điểm", can_lam=loi[:10], chu="dien-giai-ket-qua")
    return KetQua(XONG, "diễn giải khớp số của G6")


# ───────────────────────────── G7: bản thảo ─────────────────────────────
def _ban_thao(ctx: BoiCanh) -> Path:
    return ctx.tep("G7_A8_MANUSCRIPT_{s}.md")


def do_sinh_ban_thao(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G7"):
        return KetQua(XONG, "G7 đã khoá")
    dau = _dau(_bam_uoc_luong(ctx), ctx.tep("G6_DIEN_GIAI_{s}.md"), ctx.tep("G4_A5_SAP_FINAL_{s}.md"))
    return theo_dau(ctx, "G7-1", dau, [_ban_thao(ctx)], [_lenh_g(ctx, "G7")], bien_tap=True)


def pmid_phai_kiem(ctx: BoiCanh, g: str = "G7") -> List[str]:
    import run_g10_assemble as G10A  # noqa: PLC0415

    tep = [*G10A.tep_phu_a12(ctx.study, ctx.out, g), ctx.tep("DE_CUONG_THONG_NHAT_{s}.md")]
    return sorted({x for t in tep if t.is_file() for x in G10A._pmids_from_text(t.read_text(encoding="utf-8"))})


def kiem_a12(g: str, ma: str) -> Callable[[BoiCanh], KetQua]:
    """Kiểm trích dẫn: mọi PMID gói sẽ dẫn phải có biên nhận rút bài + metadata; phạm vi chỉ tăng."""

    def do(ctx: BoiCanh) -> KetQua:
        if da_khoa(ctx, g):
            return KetQua(XONG, f"{g} đã khoá")
        can = pmid_phai_kiem(ctx, g)
        co = [str(x) for x in _doc_json(ctx.out / "A12_RETRACTION_RECEIPT.json").get("pmids_checked") or []]
        meta_co = {str(x) for x in _doc_json(ctx.out / "A12_METADATA_RECEIPT.json").get("pmids_checked") or co}
        moi = sorted(set(can) - (set(co) & meta_co))
        dau = _dau(sorted(set(can) | set(co)))
        if moi and ctx.ban_ghi(ma).get("dau_vao") != dau:
            return KetQua(CAN_CHAY, f"{len(moi)} PMID chưa có biên nhận", [["check_citations.py", "--pmids",
                          ",".join(sorted(set(can) | set(co))), "--study", ctx.study]], dau_vao=dau, ma_dat=(0, 1))
        import run_g10_assemble as G10A  # noqa: PLC0415

        dat, ly = G10A.citation_verification_ok(ctx.study, ctx.out, kiem_ban_g10=False, cong=g)
        if not dat:
            return KetQua(CHO_SOAN, "trích dẫn chưa qua cổng A12", can_lam=[ly], chu="kiem-chung-trich-dan")
        return KetQua(XONG, f"{len(can)} PMID đã kiểm rút bài và metadata")

    return do


def do_don_ban_thao(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G7"):
        return KetQua(XONG, "G7 đã khoá")
    dau = _dau(_ban_thao(ctx), ctx.out / "A12_METADATA_RECEIPT.json")
    if ctx.ban_ghi("G7-3").get("dau_sau") == dau:
        return KetQua(XONG, "đã dọn khung và danh mục tài liệu")
    return KetQua(CAN_CHAY, "gỡ khung máy, dọn câu chữ, cập nhật tài liệu tham khảo",
                  [["go_khung_ban_thao_g7.py", "--study", ctx.study, "--ap-dung"]], dau_vao=dau)


# ───────────────────────────── G8: bình duyệt ─────────────────────────────
def do_phan_bien(ctx: BoiCanh) -> KetQua:
    """Bình duyệt độc lập bằng Claude API: chạy khô (miễn phí) → chờ duyệt chi → gọi → sửa → vòng sau."""
    if da_khoa(ctx, "G8"):
        return KetQua(XONG, "G8 đã khoá")
    import nguon_goc_phan_bien as NG  # noqa: PLC0415

    bc, bt = ctx.tep("G8_PEER_REVIEW_REPORT_{s}.md"), _ban_thao(ctx)
    van = bc.read_text(encoding="utf-8") if bc.is_file() else ""
    if van and not NG.la_ban_api(van):
        return KetQua(XONG, "đã có bản nhận xét của người phản biện")
    ng = _doc_json(ctx.tep("G8_PEER_REVIEW_PROVENANCE_{s}.json"))
    if van and not NG.kiem_nguon_goc(van, bt.read_text(encoding="utf-8"), ng):
        if (ng.get("tong_hop") or {}).get("san_sang_nop") is True:
            return KetQua(XONG, "bình duyệt API xong, bản thảo sẵn sàng nộp")
        return KetQua(CHO_SOAN, "bình duyệt API đòi sửa bản thảo", chu="viet-ban-thao",
                      can_lam=[f"sửa theo exports/{ctx.study}/{bc.name}, rồi chạy lại lệnh này để bình duyệt vòng sau"])
    lenh = ["phan_bien_doc_lap_api.py", "--study", ctx.study]
    ma, ra = ctx.chay([*lenh, "--json"])
    khoi = re.search(r"^\{.*^\}", ra, re.S | re.M)
    if ma != 0 or not khoi:
        return KetQua(LOI_MAY if ma == 1 else KHONG_DO_DUOC, "chạy khô bình duyệt không ra số tiền",
                      can_lam=ra.splitlines()[-3:])
    kh = json.loads(khoi[0])
    tien = float(kh.get("uoc_usd_tong") or 0)
    if ctx.duyet_chi.strip() and ctx.tran_usd is not None and tien <= ctx.tran_usd:
        return KetQua(CAN_CHAY, f"bình duyệt qua Claude API, ước {tien:.2f} USD (trần {ctx.tran_usd:.2f})",
                      [[*lenh, "--goi-api"]], dau_vao=_dau(bt, kh.get("vong")), ma_dat=(0, 1))
    return KetQua(CHO_DUYET_CHI, f"bình duyệt vòng {kh.get('vong')} ước {tien:.2f} USD "
                  f"({', '.join(sorted(set((kh.get('models') or {}).values())))})",
                  can_lam=[f'python3 tools/chuoi_tu_dong.py --study {ctx.study} --chay --duyet-chi "<lời duyệt chi của '
                           f'bác sĩ>" --tran-usd {max(1, int(tien * 1.5 + 0.999))}'])


def do_ho_so_truoc_nop(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G8"):
        return KetQua(XONG, "G8 đã khoá")
    return theo_dau(ctx, "G8-2", _dau(_ban_thao(ctx), ctx.tep("G8_PEER_REVIEW_REPORT_{s}.md")),
                    [ctx.tep("G8_A9_PRESUBMISSION_{s}.md")], [_lenh_g(ctx, "G8")], ma_dat=(0, 2))


# ───────────────────────────── G9, G10 ─────────────────────────────
def do_khai_bao(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G9"):
        return KetQua(XONG, "G9 đã khoá")
    gp = ctx.meta.get("gate_params") or {}
    return theo_dau(ctx, "G9-1", _dau(_ban_thao(ctx), ctx.tep("G8_A9_PRESUBMISSION_{s}.md"), gp.get("G9")),
                    [ctx.out / "G9_checkpoint.json"], [_lenh_g(ctx, "G9")], ma_dat=(0, 2))


def do_lap_g10(ctx: BoiCanh) -> KetQua:
    if da_khoa(ctx, "G10"):
        return KetQua(XONG, "G10 đã khoá")
    tep = [p for p in sorted(ctx.out.glob("G[0-9]_checkpoint.json")) if p.is_file()]
    return theo_dau(ctx, "G10-1", _dau(*tep, _ban_thao(ctx), ctx.out / "study_meta.json"),
                    [ctx.out / "G10_checkpoint.json"], [["run_g10_assemble.py", "--study", ctx.study]], ma_dat=(0, 2))


@dataclass(frozen=True)
class Khau:
    ma: str
    cong: str
    ten: str
    do: Callable[[BoiCanh], KetQua]


#: Thứ tự DUY NHẤT của chuỗi. Khâu «chốt» (ket_cong) của cổng đứng sau mọi khâu máy của cổng đó.
KHAU: Tuple[Khau, ...] = (
    Khau("G0-1", "G0–G4", "Sinh câu hỏi, đề cương lõi, hồ sơ đạo đức, cỡ mẫu, SAP", do_sinh_de_cuong),
    Khau("G0-2", "G0–G4", "Nội dung G0–G4 đạt chuẩn", do_noi_dung_de_cuong),
    Khau("G4-1", "G2·G4", "Dựng gói ký hồ sơ đạo đức và SAP", do_goi_ky_de_cuong),
    Khau("G4-2", "G2·G4", "Khoá hồ sơ đạo đức và SAP", do_ky_de_cuong),
    Khau("G5-1", "G5", "Từ điển dữ liệu, kế hoạch quản lý dữ liệu", do_bo_cong_cu_g5),
    Khau("G5-2", "G5", "Mẫu nhập liệu có kiểm tra ô", do_mau_nhap),
    Khau("G5-3", "G5", "So nhập kép từng ô", do_so_kep),
    Khau("G5-4", "G5", "Tiếp nhận dữ liệu thật", do_tiep_nhan),
    Khau("G5-5", "G5", "Làm sạch, sinh truy vấn", do_lam_sach),
    Khau("G5-6", "G5", "Khoá dữ liệu", do_khoa_du_lieu),
    Khau("G5-7", "G5", "Chốt cổng G5", ket_cong("G5")),
    Khau("G6-1", "G6", "Đặc tả phân tích khớp SAP và đã duyệt", do_duyet_dac_ta),
    Khau("G6-2", "G6", "Chạy trọn SAP, kiểm chéo R/SPSS, vẽ hình", do_chay_sap),
    Khau("G6-3", "G6", "Sơ đồ luồng người tham gia", do_so_do_luong),
    Khau("G6-4", "G6", "Hồ sơ mã phân tích", do_ho_so_phan_tich),
    Khau("G6-5", "G6", "Tái chạy trên bản sao, so từng số", do_tai_chay),
    Khau("G6-6", "G6", "Diễn giải kết quả", do_dien_giai),
    Khau("G6-7", "G6", "Chốt cổng G6", ket_cong("G6")),
    Khau("G7-1", "G7", "Sinh bản thảo từ kết quả G6", do_sinh_ban_thao),
    Khau("G7-2", "G7", "Kiểm trích dẫn: rút bài và metadata", kiem_a12("G7", "G7-2")),
    Khau("G7-3", "G7", "Dọn bản thảo, danh mục tài liệu", do_don_ban_thao),
    Khau("G7-4", "G7", "Chốt cổng G7", ket_cong("G7")),
    Khau("G8-1", "G8", "Bình duyệt độc lập qua Claude API", do_phan_bien),
    Khau("G8-2", "G8", "Hồ sơ trước nộp", do_ho_so_truoc_nop),
    Khau("G8-3", "G8", "Kiểm trích dẫn của bản nhận xét", kiem_a12("G8", "G8-3")),
    Khau("G8-4", "G8", "Chốt cổng G8", ket_cong("G8")),
    Khau("G9-1", "G9", "Bộ khai báo liêm chính tác giả", do_khai_bao),
    Khau("G9-2", "G9", "Kiểm trích dẫn toàn gói", kiem_a12("G9", "G9-2")),
    Khau("G9-3", "G9", "Chốt cổng G9", ket_cong("G9")),
    Khau("G10-1", "G10", "Lắp gói phát hành", do_lap_g10),
    Khau("G10-2", "G10", "Chốt cổng G10", ket_cong("G10")),
)


#: Dừng ở các khâu này nghĩa là chưa có dữ liệu thật ⇒ in kèm bản kiểm trước.
CHO_TRUOC_DU_LIEU = ("G4-2", "G5-3", "G5-4")


# ───────────────────────────── chạy chuỗi ─────────────────────────────
def _ghi_so(ctx: BoiCanh) -> None:
    ctx.so.update({"schema": SCHEMA, "study": ctx.study, "luu_y": CAN_KIEM})
    (ctx.out / TEP_SO).write_text(json.dumps(ctx.so, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                                  newline="\n")


def _san_pham(ctx: BoiCanh, ma: str) -> List[Path]:
    return {"G7-1": [_ban_thao(ctx)]}.get(ma, [])


def _chay_khau(ctx: BoiCanh, k: Khau, r: KetQua, in_ra: Callable[[str], None]) -> Optional[KetQua]:
    """Chạy các lệnh của một khâu máy; trả KetQua lỗi nếu mã thoát ngoài `ma_dat`."""
    cho_api = bool(ctx.duyet_chi.strip()) and ctx.tran_usd is not None
    for lenh in r.lenh:
        kiem_lenh(lenh, cho_goi_api=cho_api)
        in_ra(f"   ▶ {' '.join(shlex.quote(str(x)) for x in lenh)[:220]}")
        luc = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        ma, ra = ctx.chay(lenh)
        cuoi = [x for x in ra.splitlines() if x.strip()][-12:]
        ghi = {"dau_vao": r.dau_vao, "luc": luc, "lenh": [str(x) for x in lenh], "ma_thoat": ma, "cuoi": cuoi}
        if _san_pham(ctx, k.ma):
            ghi["dau_ra"] = _dau(*_san_pham(ctx, k.ma))
        if k.ma == "G7-3":
            ghi["dau_sau"] = _dau(_ban_thao(ctx), ctx.out / "A12_METADATA_RECEIPT.json")
            # Dọn khung là bước máy: bản thảo sau dọn vẫn tính là «chưa ai biên tập» nếu trước đó chưa ai sửa.
            sinh = ctx.ban_ghi("G7-1")
            if sinh and sinh.get("dau_ra") == ctx.nho.get("_dau_truoc_don"):
                sinh["dau_ra"] = _dau(_ban_thao(ctx))
        if "--goi-api" in lenh:
            ghi["duyet_chi"] = {"loi_bac_si": ctx.duyet_chi, "tran_usd": ctx.tran_usd}
        ctx.so.setdefault("khau", {})[k.ma] = ghi
        _ghi_so(ctx)
        if ma not in r.ma_dat:
            return KetQua(LOI_MAY, f"{lenh[0]} trả mã {ma}", can_lam=cuoi[-6:])
    return None


def chay_chuoi(ctx: BoiCanh, chay: bool, khau: Sequence[Khau] = KHAU,
               in_ra: Callable[[str], None] = print) -> Dict[str, Any]:
    """Đi từ khâu đầu; dừng ở khâu đầu tiên không xong và không tự chạy được."""
    ra: List[Dict[str, Any]] = []
    dung: Optional[Tuple[Khau, KetQua]] = None
    for k in khau:
        if dung is not None:
            ra.append({"ma": k.ma, "cong": k.cong, "ten": k.ten, "trang_thai": "CHUA_TOI_LUOT", "ly_do": ""})
            continue
        r = _do_an_toan(ctx, k)
        if chay and r.trang_thai == CAN_CHAY:
            in_ra(f"{k.ma} {k.ten} — {r.ly_do}")
            ctx.nho["_dau_truoc_don"] = _dau(_ban_thao(ctx))
            loi = _chay_khau(ctx, k, r, in_ra)
            ctx.da_lam_lai.add(k.ma)
            for g in [x for x in ctx.nho if not (isinstance(ctx.nho[x], dict) and ctx.nho[x].get("da_khoa") is True)]:
                ctx.nho.pop(g)  # sản phẩm vừa đổi ⇒ cổng chưa khoá phải đo lại
            r = loi or _do_an_toan(ctx, k)
            if r.trang_thai == CAN_CHAY:
                r = KetQua(LOI_MAY, f"đã chạy mà khâu chưa đạt ({r.ly_do})",
                           can_lam=list(ctx.ban_ghi(k.ma).get("cuoi") or [])[-6:])
        ra.append({"ma": k.ma, "cong": k.cong, "ten": k.ten, "trang_thai": r.trang_thai, "ly_do": r.ly_do,
                   "can_lam": r.can_lam, "chu": r.chu, "lenh": r.lenh})
        if r.trang_thai != XONG:
            dung = (k, r)
    kq = {"schema": SCHEMA, "study": ctx.study, "luc": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
          "khau": ra, "dung_o": dung[0].ma if dung else None, "trang_thai": dung[1].trang_thai if dung else XONG,
          "ma_thoat": _ma_thoat(dung[1].trang_thai if dung else XONG)}
    if chay:
        ctx.so["gan_nhat"] = {x: kq[x] for x in ("luc", "dung_o", "trang_thai", "ma_thoat")}
        _ghi_so(ctx)
    return kq


def _do_an_toan(ctx: BoiCanh, k: Khau) -> KetQua:
    try:
        return k.do(ctx)
    except TuChoi:
        raise
    except Exception as exc:  # noqa: BLE001 — không đo được ⇒ dừng, không bao giờ coi là xong
        return KetQua(KHONG_DO_DUOC, f"{type(exc).__name__}: {str(exc)[:240]}")


def _ma_thoat(tt: str) -> int:
    return {XONG: 0, KHONG_DO_DUOC: 2, LOI_MAY: 4}.get(tt, 1)


def kiem_truoc(ctx: BoiCanh) -> Dict[str, Any]:
    """TRƯỚC khi có dữ liệu: đặc tả, công thức, neo xuyên cổng, từ điển có đủ để chạy ngay không? (chỉ đọc)"""
    muc: List[Dict[str, Any]] = []

    def them(ten: str, dat: Optional[bool], ly: str) -> None:
        muc.append({"ten": ten, "dat": dat, "ly_do": ly})

    k = kiem_dac_ta(ctx)
    them("Đặc tả phân tích khớp SAP, công thức phái sinh hợp lệ", not k["loi"], "; ".join(k["loi"][:3]) or "không lỗi")
    cho = ([f"{len(k['cho_duyet_ps'])} công thức phái sinh"] if k["cho_duyet_ps"] else []) + (
        ["đặc tả SAP"] if k["duyet_sap"] != "DA_DUYET" else [])
    them("Thống kê viên/PI đã duyệt đặc tả và công thức", not cho, "còn " + ", ".join(cho) if cho else "đã duyệt")
    ma, ra = ctx.chay(["neo_xuyen_cong.py", "kiem", "--study", ctx.study])
    dong = [x.strip() for x in ra.splitlines() if x.strip() and not x.strip().startswith("Cần bác sĩ")]
    them("Đồng bộ xuyên cổng G3 ↔ G4 ↔ G6", None if ma == 2 else ma == 0,
         (dong[0] if ma == 0 else "; ".join(dong[:4]))[:400] if dong else "không có kết quả")
    if not _khoa_du_lieu(ctx):
        nhac = nhac_nguong(ctx)
        them("Ngưỡng sai nhập liệu đã khai trước khi nhập", not nhac, nhac or "đã khai")
    td = ctx.tep("G5_REDCap_dictionary_{s}.csv")
    them("Từ điển nhập liệu G5", td.is_file(), td.name if td.is_file() else "chưa sinh")
    luong = ctx.tep("SO_DO_LUONG_{s}.csv")
    them("Khung sơ đồ luồng người tham gia", luong.is_file(), luong.name if luong.is_file() else "chưa sinh")
    if any("RECORD" in str(x).upper() for x in ctx.meta.get("reporting_extensions") or []):
        thieu = [k for k in ("routine_database_access", "routine_code_validation") if not ctx.meta.get(k)]
        them("Dữ kiện RECORD: quyền truy cập dữ liệu, kiểm định mã bệnh", not thieu,
             f"khai trong exports/{ctx.study}/study_meta.json: {', '.join(thieu)}" if thieu else "đã khai")
    return {"study": ctx.study, "muc": muc,
            "ma_thoat": 2 if any(m["dat"] is None for m in muc) else 1 if any(not m["dat"] for m in muc) else 0}


def _van_kiem_truoc(kt: Dict[str, Any]) -> List[str]:
    return [f"KIỂM TRƯỚC KHI CÓ DỮ LIỆU — {kt['study']}"] + [
        f"  {'⚪' if m['dat'] is None else '✅' if m['dat'] else '✗'} {m['ten']} — {m['ly_do']}" for m in kt["muc"]]


def van_ban(kq: Dict[str, Any], chay: bool) -> str:
    dong = [f"CHUỖI TỰ ĐỘNG G0→G10 — {kq['study']}" + ("" if chay else "  (chỉ xem — thêm --chay để chạy)"), ""]
    for x in kq["khau"]:
        dau = _BIEU_TUONG.get(x["trang_thai"], "·")
        dong.append(f"  {dau} {x['ma']:<6} {x['ten']}" + (f" — {x['ly_do']}" if x["ly_do"] else ""))
    if kq["dung_o"]:
        x = next(k for k in kq["khau"] if k["ma"] == kq["dung_o"])
        dong += ["", f"DỪNG Ở {x['ma']} — {_NHAN.get(x['trang_thai'], x['trang_thai'])}: {x['ten']}"]
        dong += [f"  agent chủ: {x['chu']}"] if x.get("chu") else []
        dong += [f"  • {c}" for c in x.get("can_lam") or []]
        dong += [f"  ▶ {' '.join(map(str, lenh))[:200]}" for lenh in x.get("lenh") or []]
    else:
        dong += ["", "TRỌN CHUỖI G0→G10 ĐÃ KHOÁ."]
    if kq.get("kiem_truoc"):
        dong += ["", *_van_kiem_truoc(kq["kiem_truoc"])]
    return "\n".join([*dong, CAN_KIEM])


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--study", required=True)
    ap.add_argument("--topic", help="tên/mô tả đề tài (chỉ cần cho đề tài mới)")
    ap.add_argument("--chay", action="store_true", help="chạy các khâu máy (mặc định chỉ xem)")
    ap.add_argument("--kiem-truoc", action="store_true", help="trước khi có dữ liệu: đủ điều kiện chạy ngay chưa")
    ap.add_argument("--hop", help="hộp dữ liệu (mặc định ~/NhapLieu/<mã>)")
    ap.add_argument("--tap-chi", help="tạp chí đích cho G7–G9")
    ap.add_argument("--duyet-chi", default="", help="nguyên văn lời bác sĩ duyệt chi Claude API")
    ap.add_argument("--tran-usd", type=float, help="trần chi cho lượt gọi API này")
    ap.add_argument("--lam-lai", action="append", default=[], metavar="KHÂU", help="buộc làm lại một khâu máy")
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 3
    out = BASE / "exports" / a.study
    if not _MA_DE_TAI.match(a.study or ""):
        print(f"❌ mã đề tài không hợp lệ: {a.study!r}", file=sys.stderr)
        return 3
    if bool(a.duyet_chi.strip()) != (a.tran_usd is not None):
        print("❌ duyệt chi cần ĐỦ hai phần: --duyet-chi \"<lời bác sĩ>\" và --tran-usd <số>", file=sys.stderr)
        return 3
    sai = [x for x in a.lam_lai if x not in {k.ma for k in KHAU}]
    if sai:
        print(f"❌ không có khâu: {', '.join(sai)}", file=sys.stderr)
        return 3
    if not out.is_dir():
        if not (a.topic and a.chay):
            print(f"❌ chưa có exports/{a.study} — đề tài mới cần --topic \"<tên đề tài>\" --chay", file=sys.stderr)
            return 3
        out.mkdir(parents=True)
    hop = Path(a.hop).expanduser() if a.hop else Path.home() / "NhapLieu" / a.study
    ctx = BoiCanh(a.study, out, hop, a.topic, a.tap_chi, a.duyet_chi, a.tran_usd, tuple(a.lam_lai),
                  so=_doc_json(out / TEP_SO))
    if a.kiem_truoc:
        kt = kiem_truoc(ctx)
        if a.json:
            print(json.dumps(kt, ensure_ascii=False, indent=1))
        else:
            print("\n".join([*_van_kiem_truoc(kt), CAN_KIEM]))
        return int(kt["ma_thoat"])
    try:
        kq = chay_chuoi(ctx, a.chay, in_ra=(lambda s: print(s, file=sys.stderr)) if a.json else print)
        if kq["dung_o"] in CHO_TRUOC_DU_LIEU:  # đang đợi người ⇒ báo luôn những gì phải sẵn trước khi có dữ liệu
            kq["kiem_truoc"] = kiem_truoc(ctx)
    except TuChoi as exc:
        print(f"❌ TỪ CHỐI: {exc}", file=sys.stderr)
        return 3
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else van_ban(kq, a.chay))
    return int(kq["ma_thoat"])


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv

    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
