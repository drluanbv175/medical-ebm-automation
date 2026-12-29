#!/usr/bin/env python3
"""Canh câu quy định trong mẫu G0–G9: câu đã đối chiếu với chuẩn gốc mà đổi chữ thì báo đỏ.

VÌ SAO CÓ (29/12/2026)
----------------------
Rà tay một lượt các mẫu thì thấy nhiều câu nói khác điều chuẩn đòi: ngưỡng 90 MME mỗi ngày của bản CDC cũ, số mục
CONSORT giai thừa và CHEERS ghi nhầm, PRISMA 2020 gán cho đề cương, «ít nhất 1 cơ sở dữ liệu» ở mục 7 PRISMA… Không câu
nào làm bài kiểm đỏ, vì chưa phép kiểm nào biết câu ấy đã được mở chuẩn ra đọc hay chưa.

SỔ `config/doi_chieu_cau_quy_dinh.json`
---------------------------------------
Mỗi câu (và mỗi mục của `bang_kiem_bao_cao`) một dòng: chuẩn, vị trí trong chuẩn, kết luận, và câu cũ kèm chỗ lệch nếu
đã sửa. `bam` gắn câu với kết luận: thay chữ hàng loạt ở cả mã lẫn sổ thì băm lệch, vẫn đỏ.

Kết luận của một câu (`loai`):
  khop            đã mở chuẩn, câu nói đúng
  da_sua          câu cũ lệch chuẩn, nay đã sửa (kèm `cau_cu`, `lech`)
  quy_uoc         quy ước hoặc ngưỡng của hệ, không phải điều chuẩn đòi
  ten_chuan       chỉ nêu tên chuẩn làm nhãn hoặc tham chiếu, không nói chuẩn đòi gì
  khong_quy_dinh  ô chờ điền, thông báo của máy: có chữ khớp mẫu tìm nhưng không phải câu quy định

DÙNG
----
  python3 tools/doi_chieu_cau_quy_dinh.py              # kiểm; mã 1 khi có câu đổi chữ, câu mới hoặc sổ sai
  python3 tools/doi_chieu_cau_quy_dinh.py khung TỆP    # ghi khung các câu chưa đối chiếu để điền
  python3 tools/doi_chieu_cau_quy_dinh.py ghi TỆP      # nhập khung đã điền, bỏ dòng của câu không còn trong mã
  python3 tools/doi_chieu_cau_quy_dinh.py bang [TỆP]   # bảng câu · chuẩn · kết luận (Markdown)

Điền khung chỉ sau khi MỞ chuẩn gốc; máy không tự kết luận «khớp». Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

GOC = Path(__file__).resolve().parent.parent
SO = GOC / "config" / "doi_chieu_cau_quy_dinh.json"
TEP_MAU = tuple(f"run_g{i}_auto.py" for i in range(10)) + ("sinh_de_cuong_nop_hoi_dong.py",)
LOAI = ("khop", "da_sua", "quy_uoc", "ten_chuan", "khong_quy_dinh")
KET_LUAN_MUC = ("khop", "da_sua", "viet_du")
#: loại phải kèm chuẩn và vị trí đã mở; loại phải kèm lý do
CAN_NGUON, CAN_LY_DO = ("khop", "da_sua"), ("quy_uoc",)

_TEN_CHUAN = re.compile(
    r"ICMJE|CONSORT|STROBE|\bCOPE\b|CRediT|SPIRIT|Helsinki|HELSINKI|\bICH\b|GCP|PRISMA|STARD|TRIPOD|SAMPL\b|SAGER|CIOMS|"
    r"TRDS|\bGRADE\b|\bRoB\b|ALCOA|TIDieR|WAME|(?<!_)RECORD\b|Belmont|COSMIN|CHEERS|SRQR|COREQ|PROBAST|QUADAS|KDIGO|CDC|"
    r"Nghị định|Thông tư|Luật ")
_BAT_BUOC = re.compile(r"bắt buộc|không được phép|tối thiểu|ít nhất|chỉ khi|tiêu chí|trong vòng|chậm nhất|trước khi nộp"
                       r"|≥|≤", re.IGNORECASE)
_SO_MUC = re.compile(r"(?:mục|§|domain|Điều|Hướng dẫn)\s*[A-Z]{0,4}\d", re.IGNORECASE)
_BIEU_THUC = re.compile(r"\(\?[:=!<]|\\[bsdw]|\[\^")  # biểu thức chính quy, không phải câu in ra


@lru_cache(maxsize=64)
def _chuoi(ma_nguon: str) -> Tuple[Tuple[int, str], ...]:
    """Mọi chuỗi in ra được của một tệp Python (bỏ docstring); chỗ chèn giá trị thay bằng {…}."""
    cay, ra = ast.parse(ma_nguon), []
    bo = {id(n.body[0].value) for n in ast.walk(cay)
          if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
          and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    for n in ast.walk(cay):
        if isinstance(n, ast.JoinedStr):
            bo.update(id(c) for c in ast.walk(n) if c is not n)
            ra.append((n.lineno, "".join(c.value if isinstance(c, ast.Constant) else "{…}" for c in n.values)))
    for n in ast.walk(cay):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in bo:
            ra.append((n.lineno, n.value))
    return tuple(ra)


def trich_cau(goc: Path = GOC) -> List[Dict[str, Any]]:
    """Câu có tên một chuẩn (từ 40 ký tự, hoặc mọi độ dài khi dẫn số mục) và câu bắt buộc từ 45 ký tự trong các mẫu."""
    ra, da = [], set()
    for ten in TEP_MAU:
        ds = []
        for so_dong, chuoi in _chuoi((goc / "tools" / ten).read_text(encoding="utf-8")):
            for cau in (d.strip() for d in chuoi.splitlines()):
                co_ten = bool(_TEN_CHUAN.search(cau))
                it_nhat = (0 if _SO_MUC.search(cau) else 40) if co_ten else 45
                if _BIEU_THUC.search(cau) or len(cau) < it_nhat or (ten, cau) in da:
                    continue
                if co_ten or (_BAT_BUOC.search(cau) and not cau.startswith("#")):
                    da.add((ten, cau))
                    ds.append({"tep": ten, "dong": so_dong, "cau": cau})
        ra += sorted(ds, key=lambda x: (x["dong"], x["cau"]))
    return ra


def trich_muc(goc: Path = GOC) -> List[Dict[str, Any]]:
    """Mọi mục của các bảng kiểm báo cáo ở `bang_kiem_bao_cao.py` (chín bảng, bảng gộp STROBE, phần không kém hơn)."""
    khong_gian: Dict[str, Any] = {"__name__": "bang_kiem"}
    tep = goc / "tools" / "bang_kiem_bao_cao.py"
    exec(compile(tep.read_text(encoding="utf-8"), str(tep), "exec"), khong_gian)  # noqa: S102 — mã của chính kho
    bang = {k: [(ma, chu) for ma, chu, _ in v] for k, v in khong_gian["CHECKLIST_ITEMS"].items()}
    bang["strobe_gop"] = list(khong_gian["STROBE_GOP"].items())
    bang["consort_khong_kem_hon"] = [(ma, chu) for ma, chu, _ in khong_gian["CONSORT_NI_EXTENSION_ITEMS"]]
    return [{"bang": b, "ma": ma, "cau": chu} for b, ds in bang.items() for ma, chu in ds]


def bam(dong: Dict[str, Any]) -> str:
    """Băm gắn câu với kết luận và chỗ đã mở trong chuẩn. Chữ «b» đứng đầu để bộ quét không đọc nhầm mười hai chữ số."""
    phan = [str(dong.get(k) or "") for k in ("tep", "bang", "ma", "cau", "loai", "ket_luan", "chuan", "vi_tri")]
    return "b" + hashlib.sha256("\x1f".join(phan).encode("utf-8")).hexdigest()[:12]


def doc_so(tep: Path = SO) -> Dict[str, Any]:
    return json.loads(tep.read_text(encoding="utf-8"))


def _loi_dong(x: Dict[str, Any], la_muc: bool) -> List[str]:
    """Dòng sổ thiếu kết luận, thiếu nguồn hoặc băm không khớp."""
    loi, kl = [], x.get("ket_luan" if la_muc else "loai")
    if kl not in (KET_LUAN_MUC if la_muc else LOAI):
        return [f"kết luận «{kl}» không hợp lệ"]
    if not la_muc and kl in CAN_NGUON and not all(str(x.get(k) or "").strip() for k in ("chuan", "vi_tri")):
        loi.append("thiếu chuẩn hoặc vị trí đã mở")
    if not la_muc and kl in CAN_LY_DO and not str(x.get("ghi_chu") or "").strip():
        loi.append("quy ước của hệ mà không ghi lý do")
    if kl != "khop" and (la_muc or kl == "da_sua") and not (x.get("cau_cu") and x.get("lech")):
        loi.append("đã sửa mà thiếu câu cũ hoặc chỗ lệch")
    if x.get("bam") != bam(x):
        loi.append("băm lệch: câu, kết luận hoặc nguồn bị đổi sau khi đối chiếu")
    return loi


def kiem(goc: Path = GOC, so: Dict[str, Any] | None = None) -> Dict[str, List[str]]:
    """So mã với sổ. Trả các danh sách `doi_chu`, `cau_moi`, `cau_mat`, `loi_so`; rỗng hết là sạch."""
    so = doc_so(goc / "config" / SO.name) if so is None else so
    kq: Dict[str, List[str]] = {"doi_chu": [], "cau_moi": [], "cau_mat": [], "loi_so": []}
    for ten, la_muc, song in (("cau", False, trich_cau(goc)), ("muc", True, trich_muc(goc))):
        khoa = (lambda x: (x["bang"], x["ma"], x["cau"])) if la_muc else (lambda x: (x["tep"], x["cau"]))
        trong_so = {khoa(x): x for x in so.get(ten) or []}
        if len(trong_so) != len(so.get(ten) or []):
            kq["loi_so"].append(f"mảng «{ten}» có dòng trùng")
        moi = [x for x in song if khoa(x) not in trong_so]
        mat = [x for x in trong_so.values() if khoa(x) not in {khoa(y) for y in song}]
        for x in moi:
            cho = [y for y in mat if (y["bang"], y["ma"]) == (x["bang"], x["ma"])] if la_muc else \
                  [y for y in mat if y["tep"] == x["tep"]]
            gan = difflib.get_close_matches(x["cau"], [y["cau"] for y in cho], n=1, cutoff=0.0 if la_muc else 0.6)
            noi = f"{x['bang']} mục {x['ma']}" if la_muc else f"{x['tep']}:{x['dong']}"
            if gan:
                mat = [y for y in mat if not (y in cho and y["cau"] == gan[0])]
                kq["doi_chu"].append(f"{noi}\n      đã đối chiếu: {gan[0]}\n      nay là:       {x['cau']}")
            else:
                kq["cau_moi"].append(f"{noi}: {x['cau']}")
        kq["cau_mat"] += [f"{y.get('tep') or y['bang'] + ' mục ' + y['ma']}: {y['cau']}" for y in mat]
        for x in trong_so.values():
            kq["loi_so"] += [f"{x.get('tep') or x['bang'] + ' mục ' + x['ma']}: {x['cau'][:80]} — {loi}"
                             for loi in _loi_dong(x, la_muc)]
    return kq


def khung(goc: Path = GOC) -> Dict[str, List[Dict[str, Any]]]:
    """Khung để điền cho mọi câu, mục chưa có trong sổ."""
    so = doc_so(goc / "config" / SO.name)
    co_cau = {(x["tep"], x["cau"]) for x in so["cau"]}
    co_muc = {(x["bang"], x["ma"], x["cau"]) for x in so["muc"]}
    cho = "[CẦN ĐIỀN SAU KHI MỞ CHUẨN GỐC]"
    return {"cau": [{"tep": x["tep"], "cau": x["cau"], "loai": cho, "chuan": "", "vi_tri": "", "ghi_chu": ""}
                    for x in trich_cau(goc) if (x["tep"], x["cau"]) not in co_cau],
            "muc": [{**x, "ket_luan": cho, "cau_cu": "", "lech": ""}
                    for x in trich_muc(goc) if (x["bang"], x["ma"], x["cau"]) not in co_muc]}


def ghi(da_dien: Dict[str, Any], goc: Path = GOC) -> int:
    """Nhập khung đã điền vào sổ, bỏ dòng của câu không còn trong mã. Dòng điền thiếu ⇒ không ghi gì, trả 1."""
    tep = goc / "config" / SO.name
    so = doc_so(tep)
    thu_tu = {"cau": [(x["tep"], x["cau"]) for x in trich_cau(goc)],
              "muc": [(x["bang"], x["ma"], x["cau"]) for x in trich_muc(goc)]}
    loi = []
    for ten, khoa in (("cau", lambda x: (x["tep"], x["cau"])), ("muc", lambda x: (x["bang"], x["ma"], x["cau"]))):
        gop = {khoa(x): x for x in so.get(ten) or []}
        for x in da_dien.get(ten) or []:
            x = {k: v for k, v in x.items() if v not in ("", None) and k != "dong"}
            x["bam"] = bam(x)
            loi += [f"{x['cau'][:90]} — {y}" for y in _loi_dong(x, ten == "muc")]
            gop[khoa(x)] = x
        so[ten] = [gop[k] for k in thu_tu[ten] if k in gop]
    if loi:
        print("Không ghi vì khung điền thiếu:\n  " + "\n  ".join(loi))
        return 1
    tep.write_text(json.dumps(so, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"Đã ghi {tep.name}: {len(so['cau'])} câu, {len(so['muc'])} mục.")
    return 0


def bang(so: Dict[str, Any]) -> str:
    """Bảng câu · chuẩn · kết luận và mục · chuẩn đòi gì · khớp hay không, dạng Markdown."""
    def o(v: Any) -> str:
        return str(v or "").replace("|", "\\|").replace("\n", " ")

    nhan = {"khop": "khớp", "da_sua": "đã lệch, đã sửa", "quy_uoc": "quy ước của hệ", "ten_chuan": "chỉ nêu tên chuẩn",
            "khong_quy_dinh": "không phải câu quy định", "viet_du": "thiếu ý, đã viết đủ"}
    ra = ["# Đối chiếu câu quy định trong mẫu với chuẩn gốc", "", f"Ngày đối chiếu: {so.get('ngay', '')}. "
          "Cần bác sĩ kiểm chứng.", "", "## Câu trong mẫu", "", "| Tệp | Câu trong mẫu | Chuẩn, vị trí | Kết luận |",
          "|---|---|---|---|"]
    for x in so["cau"]:
        them = f" — câu cũ: «{o(x['cau_cu'])}»; {o(x['lech'])}" if x["loai"] == "da_sua" else ""
        them += f" ({o(x['ghi_chu'])})" if x.get("ghi_chu") else ""
        ra.append(f"| {o(x['tep'])} | {o(x['cau'])} | {o(x.get('chuan'))}{', ' if x.get('vi_tri') else ''}"
                  f"{o(x.get('vi_tri'))} | {nhan[x['loai']]}{them} |")
    ra += ["", "## Mục của các bảng kiểm báo cáo", "", "| Bảng | Mục | Chuẩn đòi gì | Kết luận | Câu cũ và chỗ lệch |",
           "|---|---|---|---|---|"]
    for x in so["muc"]:
        cu = f"«{o(x['cau_cu'])}» — {o(x['lech'])}" if x["ket_luan"] != "khop" else ""
        ra.append(f"| {o(so['ten_bang'].get(x['bang'], x['bang']))} | {o(x['ma'])} | {o(x['cau'])} | "
                  f"{nhan[x['ket_luan']]} | {cu} |")
    return "\n".join(ra) + "\n"


def _bo_doc() -> argparse.ArgumentParser:
    bo = argparse.ArgumentParser(description="Canh câu quy định trong mẫu G0–G9 đã đối chiếu với chuẩn gốc.")
    con = bo.add_subparsers(dest="lenh")
    con.add_parser("kiem", help="so mã với sổ (việc mặc định)")
    con.add_parser("khung", help="ghi khung các câu chưa đối chiếu để điền").add_argument("tep", metavar="TỆP")
    con.add_parser("ghi", help="nhập khung đã điền vào sổ").add_argument("tep", metavar="TỆP")
    con.add_parser("bang", help="bảng câu, chuẩn, kết luận").add_argument("tep", metavar="TỆP", nargs="?")
    return bo


def main(tham_so: List[str]) -> int:
    for luong in (sys.stdout, sys.stderr):
        if hasattr(luong, "reconfigure"):
            luong.reconfigure(encoding="utf-8")
    a = _bo_doc().parse_args(tham_so)
    if a.lenh == "khung":
        k = khung()
        Path(a.tep).write_text(json.dumps(k, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"Đã ghi khung {len(k['cau'])} câu, {len(k['muc'])} mục vào {a.tep}.")
        return 0
    if a.lenh == "ghi":
        return ghi(json.loads(Path(a.tep).read_text(encoding="utf-8")))
    if a.lenh == "bang":
        chu = bang(doc_so())
        if a.tep:
            Path(a.tep).write_text(chu, encoding="utf-8", newline="\n")
        else:
            print(chu)
        return 0
    kq = kiem()
    for khoa, nhan in (("doi_chu", "Câu đã đối chiếu mà đổi chữ"), ("cau_moi", "Câu chưa đối chiếu"),
                       ("cau_mat", "Câu trong sổ không còn trong mã"), ("loi_so", "Sổ sai")):
        if kq[khoa]:
            print(f"🔴 {nhan} ({len(kq[khoa])}):")
            print("\n".join(f"  • {x}" for x in kq[khoa]))
    if any(kq.values()):
        print("Mở chuẩn gốc rồi: tools/doi_chieu_cau_quy_dinh.py khung TỆP → điền → ghi TỆP.")
        return 1
    so = doc_so()
    print(f"🟢 {len(so['cau'])} câu và {len(so['muc'])} mục bảng kiểm khớp sổ đối chiếu.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
