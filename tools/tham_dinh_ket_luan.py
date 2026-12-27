#!/usr/bin/env python3
"""tham_dinh_ket_luan.py — phiếu thẩm định bảy bước cho MỌI kết luận và khuyến nghị của điều phối tổng.

Bác sĩ 27/12/2026 (nguyên văn): «Điều phối tổng khi đưa ra bất kỳ kết luận hoặc khuyến nghị nào, phải thực hiện quy
trình thẩm định độc lập gồm: xác định vấn đề, kiểm chứng dữ liệu, đánh giá chất lượng bằng chứng, phản biện giả thuyết,
phân tích các phương án thay thế, nhận diện rủi ro và kiểm tra tính nhất quán của lập luận. Chỉ đề xuất giải pháp sau
khi đã so sánh các phương án theo tiêu chí khách quan, phù hợp với mục tiêu và điều kiện thực tế.»

Luật này có từ 24/12/2026 (`_TU-CHINH-SUA-PROTOCOL.md` §0.1) nhưng chỉ là chữ: không chỗ nào biết một kết luận đã được
thẩm định hay chưa. Nay điều phối tổng soạn phiếu, công cụ kiểm rồi mới cất vào `exports/<mã>/tham_dinh/`; nơi gặp chủ
nhiệm đòi phiếu còn hiệu lực: gói xác thực một lần (`ky_mot_lan.py`) và việc giao từ bản đồ 3D, cả hai ở repo gốc.

MÁY ĐO ĐƯỢC: đủ bảy bước; căn cứ có thật (tệp:dòng, lệnh kèm kết quả, mã tiêu chí, PMID/DOI đúng dạng); có phương án
«hoãn» hoặc «không làm»; mọi phương án chấm đủ sáu tiêu chí; phương án khuyến nghị không hỏng an toàn và không thua hẳn
phương án khác; người kiểm không phải người soạn; bước chưa làm được thì không được ghi mức chắc chắn cao; đối tượng đổi
sau khi thẩm định thì phiếu hết hiệu lực.
MÁY KHÔNG ĐO ĐƯỢC nội dung từng ô có đúng không. Vì vậy phiếu đầy đủ phải có một agent ngữ cảnh mới kiểm lại, và phiếu
được đưa nguyên cho chủ nhiệm đọc.

Mức `gon` chỉ cho câu trả lời nhỏ, đảo ngược được: vẫn đi đủ bảy bước nhưng không cần người kiểm độc lập, và không có
khuyến nghị thì không phải so phương án.

    python3 tools/tham_dinh_ket_luan.py mau                               # khuôn trống
    python3 tools/tham_dinh_ket_luan.py kiem --tep nhap.json [--study <mã>]
    python3 tools/tham_dinh_ket_luan.py ghi  --tep nhap.json [--study <mã>]
    python3 tools/tham_dinh_ket_luan.py xem  [--study <mã>] --loai viec_giao --ma <mã việc> [--dau <dấu>] [--json]
Mã thoát: 0 đạt · 1 phiếu chưa đạt hoặc chưa có · 2 không đọc được · 3 tham số sai. Cần bác sĩ kiểm chứng."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):  # Windows cp1252 làm hỏng print() tiếng Việt — ép UTF-8
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import hoi_dong_cong as HD  # noqa: E402  (một định nghĩa căn cứ và mẫu PII cho mọi biên bản)

SCHEMA = "ebm.tham_dinh_ket_luan/1"
CAN_KIEM = "Cần bác sĩ kiểm chứng."
LOAI = ("goi_xac_thuc", "viec_giao", "quyet_dinh")
BUOC = {1: "Xác định vấn đề", 2: "Kiểm chứng dữ liệu", 3: "Đánh giá chất lượng bằng chứng", 4: "Phản biện giả thuyết",
        5: "Phân tích phương án thay thế", 6: "Nhận diện rủi ro", 7: "Kiểm tra tính nhất quán"}
O_CUA_BUOC = {1: "van_de", 2: "du_lieu", 3: "bang_chung", 4: "phan_bien", 5: "phuong_an", 6: "rui_ro", 7: "nhat_quan"}
KHONG_DUOC_BO = (1, 2, 7)  # thiếu câu hỏi, số đo hay phép soát nhất quán thì không còn gì để gọi là kết luận
TIEU_CHI = {"an_toan": "an toàn cho người bệnh, người tham gia và dữ liệu", "muc_tieu": "đúng mục tiêu đã nêu",
            "bang_chung": "mức chắc chắn của bằng chứng", "chi_phi": "công sức và chi phí",
            "dao_nguoc": "đảo ngược được", "kha_thi": "làm được trong điều kiện thật"}
DIEM = {"khong_dat": 0, "khong_ro": 1, "mot_phan": 2, "dat": 3}
NHAN_DIEM = {"khong_dat": "không đạt", "khong_ro": "chưa rõ", "mot_phan": "một phần", "dat": "đạt"}
MUC_BANG_CHUNG = {"cao": "cao", "vua": "vừa", "thap": "thấp", "rat_thap": "rất thấp", "phep_do": "phép đo lặp lại được"}
CHAC_CHAN = {"cao": "cao", "vua": "vừa", "thap": "thấp"}
KIEU_PHUONG_AN = ("lam", "hoan", "khong_lam")
NGUOI_KIEM = ("tham-dinh-dau-ra", "phan-bien-doc-lap", "giam-khao-cong", "phan-bien-tranh-bien", "trong-tai-tranh-bien",
              "thong-ke-vien-phan-bien")
_O_MAU = re.compile(r"^<.*>$|^[.…\s]*$", re.S)


def _co(v: Any, it_nhat: int = 8) -> bool:
    """Ô chữ có nội dung thật: không trống, không còn là chữ của khuôn, không phải một từ cho có."""
    return isinstance(v, str) and len(v.strip()) >= it_nhat and not _O_MAU.match(v.strip())


def _ds(v: Any) -> List[Any]:
    return v if isinstance(v, list) else []


def _dt(v: Any) -> Dict[str, Any]:
    return v if isinstance(v, dict) else {}


def _can_cu(nhan: str, ds: Any, ho_so: Path, loi: List[str]) -> List[Dict[str, Any]]:
    """Căn cứ kiểm bằng đúng luật của biên bản hội đồng; tệp nhận ở hồ sơ đề tài, repo y khoa hoặc repo gốc."""
    if not _ds(ds):
        HD._kiem_can_cu(nhan, ds, ho_so, REPO, loi)
        return []
    for cc in ds:
        lan: List[List[str]] = []
        for goc in (REPO, REPO.parent):
            thu: List[str] = []
            HD._kiem_can_cu(nhan, [cc], ho_so, goc, thu)
            lan.append(thu)
        if all(lan):
            loi += lan[0]
    return [cc for cc in ds if isinstance(cc, dict)]


def _bat_buoc(nhan: str, o: Dict[str, Any], khoa: Sequence[str], loi: List[str]) -> None:
    thieu = [k for k in khoa if not _co(o.get(k))]
    if thieu:
        loi.append(f"{nhan}: chưa có nội dung ở {', '.join(thieu)}")


def _buoc_1_4(p: Dict[str, Any], ho_so: Path, bo: set, loi: List[str]) -> List[Dict[str, Any]]:
    cc: List[Dict[str, Any]] = []
    vd = _dt(p.get("van_de"))
    if not (_co(vd.get("cau_hoi")) and "?" in str(vd.get("cau_hoi"))):
        loi.append("bước 1: phải nêu điều đang quyết thành một câu hỏi")
    if not _co(vd.get("cho_ai"), 3) or not [x for x in _ds(vd.get("dat_khi")) if _co(x)]:
        loi.append("bước 1: thiếu quyết cho ai, hoặc kết quả nào thì gọi là đạt")
    if not _ds(p.get("du_lieu")):
        loi.append("bước 2: chưa có số đo hay dữ kiện nào được kiểm")
    for i, d in enumerate(_ds(p.get("du_lieu")), 1):
        n = f"bước 2, dữ kiện {i}"
        d = _dt(d)
        _bat_buoc(n, d, ("noi_dung", "pham_vi"), loi)
        try:
            luc = datetime.fromisoformat(str(d.get("luc")))
            if luc.replace(tzinfo=luc.tzinfo or datetime.now().astimezone().tzinfo) > datetime.now().astimezone():
                loi.append(f"{n}: lúc đo nằm ở tương lai")
            elif not (luc.hour or luc.minute or luc.second):  # agent thật 27/12/2026 ghi 00:00 cho phép đo lúc 19:38
                loi.append(f"{n}: lúc đo mới có ngày; ghi giờ đo thật theo đồng hồ máy")
        except ValueError:
            loi.append(f"{n}: thiếu lúc đo (ISO-8601)")
        cc += _can_cu(n, d.get("can_cu"), ho_so, loi)
    if 3 not in bo:
        if not _ds(p.get("bang_chung")):
            loi.append("bước 3: chưa đánh giá chất lượng của căn cứ")
        for i, b in enumerate(_ds(p.get("bang_chung")), 1):
            _bat_buoc(f"bước 3, căn cứ {i}", _dt(b), ("noi_dung", "vi_sao"), loi)
            if _dt(b).get("muc") not in MUC_BANG_CHUNG:
                loi.append(f"bước 3, căn cứ {i}: mức phải là một trong {', '.join(MUC_BANG_CHUNG)}")
    if 4 not in bo:
        if not _ds(p.get("phan_bien")):
            loi.append("bước 4: chưa nêu điều gì làm kết luận này sai")
        for i, b in enumerate(_ds(p.get("phan_bien")), 1):
            _bat_buoc(f"bước 4, phản biện {i}", _dt(b), ("sai_neu", "da_tim", "ket_qua"), loi)
    return cc


def _phuong_an(p: Dict[str, Any], gon: bool, bo: set, loi: List[str]) -> None:
    """Bước 5 và luật «chỉ đề xuất sau khi đã so sánh»."""
    ds = [_dt(x) for x in _ds(p.get("phuong_an"))]
    kn = p.get("khuyen_nghi")
    if 5 in bo or (gon and not ds and not kn):
        if kn:
            loi.append("chưa so phương án thì không được khuyến nghị")
        return
    ten = [str(x.get("ten") or "").strip() for x in ds]
    if len(ds) < 2 or len(set(ten)) != len(ten) or not all(_co(t, 3) for t in ten):
        loi.append("bước 5: cần ít nhất hai phương án khác tên")
        return
    if not any(x.get("kieu") in ("hoan", "khong_lam") for x in ds):
        loi.append("bước 5: phải xét cả phương án «hoãn» hoặc «không làm»")
    diem: Dict[str, Dict[str, int]] = {}
    for t, x in zip(ten, ds):
        if x.get("kieu") not in KIEU_PHUONG_AN:
            loi.append(f"bước 5, «{t}»: kiểu phải là một trong {', '.join(KIEU_PHUONG_AN)}")
        cham = {k: _dt(_dt(x.get("cham")).get(k)) for k in TIEU_CHI}
        thieu = [k for k, v in cham.items() if v.get("muc") not in DIEM or not _co(v.get("vi_sao"))]
        if thieu:
            loi.append(f"bước 5, «{t}»: chưa chấm kèm lý do ở {', '.join(thieu)}")
        else:
            diem[t] = {k: DIEM[v["muc"]] for k, v in cham.items()}
    if not kn:
        return
    chon = str(_dt(kn).get("phuong_an") or "").strip()
    if chon not in ten or not _co(_dt(kn).get("ly_do")):
        loi.append("khuyến nghị phải gọi đúng tên một phương án đã so và nêu lý do")
    elif chon in diem:
        if diem[chon]["an_toan"] == DIEM["khong_dat"]:
            loi.append(f"khuyến nghị «{chon}» không đạt an toàn")
        hon = [t for t, d in diem.items() if d != diem[chon] and all(d[k] >= diem[chon][k] for k in TIEU_CHI)]
        if hon:
            loi.append(f"khuyến nghị «{chon}» thua hẳn «{hon[0]}» theo chính bảng chấm")


def _buoc_6_7(p: Dict[str, Any], gon: bool, bo: set, loi: List[str]) -> None:
    if 6 not in bo:
        if not _ds(p.get("rui_ro")):
            loi.append("bước 6: chưa nêu rủi ro nào")
        for i, r in enumerate(_ds(p.get("rui_ro")), 1):
            _bat_buoc(f"bước 6, rủi ro {i}", _dt(r), ("rui_ro", "giam_thieu"), loi)
            if not _co(_dt(r).get("ai_chiu"), 3) or not isinstance(_dt(r).get("dao_nguoc"), bool):
                loi.append(f"bước 6, rủi ro {i}: thiếu ai chịu, hoặc có đảo ngược được không (true/false)")
            elif gon and p.get("khuyen_nghi") and _dt(r)["dao_nguoc"] is False:
                loi.append("mức gọn không dùng cho khuyến nghị có rủi ro không đảo ngược được")
    nq = _dt(p.get("nhat_quan"))
    if not [x for x in _ds(nq.get("da_doi_chieu")) if _co(x)] or not _co(nq.get("khong_manh_hon_can_cu")):
        loi.append("bước 7: thiếu đã đối chiếu với đâu, hoặc vì sao kết luận không mạnh hơn căn cứ")
    for i, m in enumerate(_ds(nq.get("mau_thuan")), 1):
        _bat_buoc(f"bước 7, chỗ mâu thuẫn {i}", _dt(m), ("noi_dung", "xu_ly"), loi)


def _nguoi_kiem(p: Dict[str, Any], loi: List[str]) -> None:
    k = _dt(p.get("kiem_doc_lap"))
    if k.get("agent") not in NGUOI_KIEM or k.get("agent") == p.get("nguoi_soan"):
        loi.append(f"thiếu người kiểm độc lập: một trong {', '.join(NGUOI_KIEM)}, và không phải người soạn")
        return
    if not [x for x in _ds(k.get("da_kiem")) if _co(x)] or k.get("ket") not in ("dong_y", "co_y_kien"):
        loi.append("người kiểm độc lập: thiếu đã kiểm những gì, hoặc kết quả (dong_y/co_y_kien)")
    if k.get("ket") == "co_y_kien":
        if not _ds(k.get("y_kien")):
            loi.append("người kiểm độc lập có ý kiến nhưng phiếu không ghi ý kiến nào")
        for i, y in enumerate(_ds(k.get("y_kien")), 1):
            _bat_buoc(f"ý kiến độc lập {i}", _dt(y), ("noi_dung", "xu_ly"), loi)


def _moi_chuoi(v: Any) -> List[str]:
    if isinstance(v, str):
        return [v]
    return [x for y in (v.values() if isinstance(v, dict) else v if isinstance(v, list) else []) for x in _moi_chuoi(y)]


def kiem(p: Any, ho_so: Path) -> List[str]:
    """Mọi lỗi của phiếu (rỗng = đạt). Bước khai «chưa làm được» kèm lý do thì không tính thiếu, mà hạ mức chắc chắn."""
    if not isinstance(p, dict) or p.get("schema") != SCHEMA:
        return [f"phiếu phải theo khuôn {SCHEMA}"]
    loi: List[str] = []
    dt = _dt(p.get("doi_tuong"))
    gon, goi = p.get("muc") == "gon", dt.get("loai") == "goi_xac_thuc"
    if dt.get("loai") not in LOAI or not _co(dt.get("ma"), 3):
        loi.append(f"đối tượng thẩm định: loại phải là một trong {', '.join(LOAI)} và phải có mã")
    if p.get("muc") not in ("day_du", "gon") or (gon and goi):
        loi.append("mức phải là «day_du», hoặc «gon» cho việc nhỏ (gói xác thực luôn đầy đủ)")
    if goi and not re.fullmatch(r"[0-9a-f]{16,64}", str(dt.get("dau") or "")):
        loi.append("gói xác thực phải kèm dấu của đúng gói đang thẩm định")
    bo: set = set()
    for x in _ds(p.get("chua_lam_duoc")):
        so = _dt(x).get("buoc")
        if so not in BUOC or not _co(_dt(x).get("vi_sao")):
            loi.append("bước chưa làm được phải ghi số bước 1–7 và lý do")
        elif so in KHONG_DUOC_BO:
            loi.append(f"không bỏ được bước {so}, {BUOC[so].lower()}")
        else:
            bo.add(so)
    cc = _buoc_1_4(p, ho_so, bo, loi)
    _phuong_an(p, gon, bo, loi)
    _buoc_6_7(p, gon, bo, loi)
    if not _co(p.get("ket_luan")):
        loi.append("chưa có câu kết luận")
    if not gon:
        _nguoi_kiem(p, loi)
    y_van = any(x.get("loai") in ("pmid", "doi") for x in cc)
    if y_van and not _co(p.get("rut_bai")):
        loi.append("có dẫn y văn mà chưa ghi đã kiểm rút bài thế nào")
    if p.get("chac_chan") not in CHAC_CHAN:
        loi.append("thiếu mức chắc chắn của kết luận (cao/vua/thap)")
    elif p["chac_chan"] == "cao":
        muc = [_dt(b).get("muc") for b in _ds(p.get("bang_chung"))]
        if bo or (y_van and "chưa kiểm" in str(p.get("rut_bai")).lower()) or set(muc) <= {"thap", "rat_thap"}:
            loi.append("không được ghi chắc chắn cao khi còn bước chưa làm được, nguồn chưa kiểm rút bài, "
                       "hoặc chỉ có bằng chứng thấp")
    for chu in _moi_chuoi(p):
        HD._quet_pii("phiếu thẩm định", chu, loi)
    return list(dict.fromkeys(loi))


# ─────────────────────────────────────────────────────────────────────────────── cất, đọc lại
def noi_cat(study: str) -> Path:
    return (REPO / "exports" / study if study else REPO / "state") / "tham_dinh"


def bam(p: Dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(p, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def ghi(p: Dict[str, Any], study: str) -> Tuple[Optional[Path], List[str]]:
    """Kiểm rồi cất. Không ghi đè phiếu cũ: mỗi lần thẩm định là một tệp."""
    cat = noi_cat(study)
    loi = kiem(p, cat.parent)
    if loi:
        return None, loi
    cat.mkdir(parents=True, exist_ok=True)
    luc = datetime.now().astimezone()
    dt = p["doi_tuong"]
    ten = f"{luc:%Y%m%d-%H%M%S}_{dt['loai']}_{re.sub(r'[^A-Za-z0-9-]+', '-', dt['ma'])[:60]}_{bam(p)[:8]}.json"
    tep = cat / ten
    ban_ghi = {"luc": luc.isoformat(timespec="seconds"), "bam": bam(p), "phieu": p}
    tep.write_text(json.dumps(ban_ghi, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return tep, []


def hieu_luc(study: str, loai: str, ma: str = "", dau: str = "") -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Phiếu mới nhất của đúng đối tượng: (phiếu, []) khi còn hiệu lực; (None, lý do) khi chưa có, đã hỏng hay đã cũ."""
    ly = ["chưa có phiếu thẩm định bảy bước"]
    for tep in sorted(noi_cat(study).glob(f"*_{loai}_*.json"), reverse=True):
        try:
            b = json.loads(tep.read_text(encoding="utf-8"))
            p, dt = b["phieu"], b["phieu"]["doi_tuong"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if (ma and dt.get("ma") != ma) or dt.get("loai") != loai:
            continue
        if dau and dt.get("dau") != dau:
            ly = ["nội dung đã đổi sau lần thẩm định gần nhất, phải thẩm định lại"]
            continue
        if b.get("bam") != bam(p):
            return None, ["phiếu bị sửa sau khi cất"]
        loi = kiem(p, noi_cat(study).parent)
        return (None, loi) if loi else ({**p, "luc_cat": b.get("luc")}, [])
    return None, ly


# ─────────────────────────────────────────────────────────────────────────────── cho người đọc
def cho_nguoi(p: Dict[str, Any]) -> List[str]:
    """Phiếu thành chữ cho chủ nhiệm: kết luận trước, rồi căn cứ, phương án, rủi ro, điều còn chưa chắc."""
    vd, nq, kn, kdl = p["van_de"], p["nhat_quan"], _dt(p.get("khuyen_nghi")), _dt(p.get("kiem_doc_lap"))
    ra = [f"Kết luận: {p['ket_luan']} (mức chắc chắn {CHAC_CHAN[p['chac_chan']]})"]
    if kn:
        ra.append(f"Khuyến nghị: {kn['phuong_an']}. Lý do: {kn['ly_do']}")
    ra.append(f"Vấn đề: {vd['cau_hoi']} Đạt khi: {'; '.join(vd['dat_khi'])}")
    for d in p["du_lieu"]:
        luc = datetime.fromisoformat(str(d["luc"]))
        ra.append(f"Đã kiểm: {d['noi_dung']} (phạm vi: {d['pham_vi']}; đo lúc {luc:%H:%M %d/%m/%Y})")
    for b in _ds(p.get("bang_chung")):
        ra.append(f"Chất lượng căn cứ: {b['noi_dung']}, mức {MUC_BANG_CHUNG[b['muc']]}, vì {b['vi_sao']}")
    for b in _ds(p.get("phan_bien")):
        ra.append(f"Kết luận sẽ sai nếu {b['sai_neu']}. Đã tìm: {b['da_tim']}. Kết quả: {b['ket_qua']}")
    for x in _ds(p.get("phuong_an")):
        cham = "; ".join(f"{TIEU_CHI[k]}: {NHAN_DIEM[x['cham'][k]['muc']]}" for k in TIEU_CHI)
        ra.append(f"Phương án «{x['ten']}»: {cham}")
    for r in _ds(p.get("rui_ro")):
        lui = "đảo ngược được" if r["dao_nguoc"] else "KHÔNG đảo ngược được"
        ra.append(f"Rủi ro: {r['rui_ro']}. Người chịu: {r['ai_chiu']}; {lui}. Giảm thiểu: {r['giam_thieu']}")
    ra.append(f"Nhất quán: đã đối chiếu {'; '.join(nq['da_doi_chieu'])}. {nq['khong_manh_hon_can_cu']}")
    ra += [f"Chỗ mâu thuẫn: {m['noi_dung']}. Xử lý: {m['xu_ly']}" for m in _ds(nq.get("mau_thuan"))]
    if kdl:
        ket = "đồng ý" if kdl["ket"] == "dong_y" else "có ý kiến"
        ra.append(f"Kiểm độc lập bởi {kdl['agent']}: {ket}. Đã kiểm {'; '.join(kdl['da_kiem'])}")
        ra += [f"Ý kiến độc lập: {y['noi_dung']}. Xử lý: {y['xu_ly']}" for y in _ds(kdl.get("y_kien"))]
    for x in _ds(p.get("chua_lam_duoc")):
        ra.append(f"CHƯA LÀM ĐƯỢC bước {x['buoc']}, {BUOC[x['buoc']].lower()}: {x['vi_sao']}")
    return ra


def khuon() -> Dict[str, Any]:
    cham = {k: {"muc": f"<{'|'.join(DIEM)}>", "vi_sao": f"<vì sao, theo tiêu chí {v}>"} for k, v in TIEU_CHI.items()}
    return {
        "schema": SCHEMA, "muc": "day_du", "nguoi_soan": "dieu-phoi-nghien-cuu",
        "doi_tuong": {"loai": f"<{'|'.join(LOAI)}>", "ma": "<mã việc, mã gói hoặc mã quyết định>",
                      "dau": "<dấu gói, chỉ gói xác thực>"},
        "van_de": {"cau_hoi": "<đang quyết điều gì?>", "cho_ai": "<ai dùng kết luận này>",
                   "dat_khi": ["<kết quả nào thì gọi là đạt>"]},
        "du_lieu": [{"noi_dung": "<số đo hoặc dữ kiện>", "pham_vi": "<một phần tử hay cả tập, bản nào>",
                     "luc": "<giờ đo thật theo đồng hồ máy: năm-tháng-ngàyTgiờ:phút+07:00>",
                     "can_cu": [{"loai": "lenh", "gia_tri": "<lệnh>", "ket_qua": "<đoạn kết quả>"}]}],
        "bang_chung": [{"noi_dung": "<căn cứ nào>", "muc": f"<{'|'.join(MUC_BANG_CHUNG)}>",
                        "vi_sao": "<vì sao mạnh hay yếu>"}],
        "rut_bai": "<chỉ khi dẫn y văn: đã kiểm rút bài bằng gì, ngày nào>",
        "phan_bien": [{"sai_neu": "<điều gì xảy ra thì kết luận này sai>", "da_tim": "<đã đi tìm bằng cách nào>",
                       "ket_qua": "<thấy gì>"}],
        "phuong_an": [{"ten": "<tên>", "kieu": f"<{'|'.join(KIEU_PHUONG_AN)}>", "cham": cham}],
        "rui_ro": [{"rui_ro": "<làm sai thì sao>", "ai_chiu": "<ai chịu>", "dao_nguoc": True,
                    "giam_thieu": "<làm gì để bớt>"}],
        "nhat_quan": {"da_doi_chieu": ["<đã đối chiếu với đâu>"], "mau_thuan": [], "khong_manh_hon_can_cu": "<vì sao>"},
        "ket_luan": "<một câu>",
        "khuyen_nghi": {"phuong_an": "<tên một phương án ở trên>", "ly_do": "<vì sao, theo tiêu chí>"},
        "chac_chan": f"<{'|'.join(CHAC_CHAN)}>", "chua_lam_duoc": [],
        "kiem_doc_lap": {"agent": f"<{'|'.join(NGUOI_KIEM)}>", "da_kiem": ["<đã thử bác bỏ điều gì>"],
                         "ket": "<dong_y|co_y_kien>", "y_kien": []},
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Phiếu thẩm định bảy bước của điều phối tổng. " + CAN_KIEM)
    con = ap.add_subparsers(dest="lenh", required=True)
    con.add_parser("mau", help="in khuôn trống")
    for ten, mo_ta in (("kiem", "kiểm nháp, không ghi"), ("ghi", "kiểm rồi cất"),
                       ("xem", "phiếu còn hiệu lực của một đối tượng")):
        c = con.add_parser(ten, help=mo_ta)
        c.add_argument("--study", default="", help="mã đề tài; bỏ trống khi việc không thuộc đề tài nào")
        if ten == "xem":
            c.add_argument("--loai", required=True, choices=LOAI)
            c.add_argument("--ma", default="")
            c.add_argument("--dau", default="")
            c.add_argument("--json", action="store_true")
        else:
            c.add_argument("--tep", type=Path, required=True)
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 3 if e.code else 0
    if a.lenh == "mau":
        print(json.dumps(khuon(), ensure_ascii=False, indent=1))
        return 0
    if a.study and (not re.fullmatch(r"[\w\-]+", a.study) or not (REPO / "exports" / a.study).is_dir()):
        print(f"Không có đề tài «{a.study}».", file=sys.stderr)
        return 3
    if a.lenh == "xem":
        p, ly = hieu_luc(a.study, a.loai, a.ma, a.dau)
        if a.json:
            q = p or {}
            print(json.dumps({"dat": bool(p), "thieu": ly, "doc": cho_nguoi(p) if p else [], "muc": q.get("muc"),
                              "luc_cat": q.get("luc_cat"),
                              "nguoi_kiem": _dt(q.get("kiem_doc_lap")).get("agent")}, ensure_ascii=False))
        else:
            print("\n".join(cho_nguoi(p) if p else [f"- {x}" for x in ly]))
        return 0 if p else 1
    try:
        p = json.loads(a.tep.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"Không đọc được {a.tep}: {type(e).__name__}", file=sys.stderr)
        return 2
    tep, loi = ghi(p, a.study) if a.lenh == "ghi" else (None, kiem(p, noi_cat(a.study).parent))
    thieu = [f"Phiếu CHƯA đạt, còn {len(loi)} chỗ:", *(f"- {x}" for x in loi)]
    print("\n".join(thieu if loi else [*cho_nguoi(p), CAN_KIEM]))
    if tep:
        print(f"Đã cất: {tep.relative_to(REPO)}")
    return 1 if loi else 0


if __name__ == "__main__":
    import moi_truong_venv as _MV  # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv

    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
