"""A12 — chuyển phán quyết khi CHỈ đánh số lại TLTK (`kiem_noi_dung_trich_dan chuyen-so`, 30/11/2026).

C1a: chèn Field & Welsh 2007 vào giữa danh mục xếp ABC ⇒ mọi số từ [25] dời +1 ⇒ mã/băm cặp (chứa đoạn kèm số) đổi ⇒
sổ trên cây chính mất 27/50 phán quyết dù câu và tài liệu không đổi một chữ. Chuyển CHỈ khi đoạn (sau khi quy mọi [n]
về dòng TLTK) và dòng TLTK của cặp giống hệt; đoạn đổi chữ, dòng TLTK đổi, bản ghi cũ đã lỗi thời ⇒ không chuyển.
Mỗi test khoá MỘT hành vi. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import kiem_noi_dung_trich_dan as KND  # noqa: E402

MA = "ZZ-CHUYEN-SO"
A = "Andersen R. Revisiting the behavioral model. J Health Soc Behav. 1995;36(1):1-10. PMID: 7738325."
C = "Chen Y. Waiting time and satisfaction. BMJ Open. 2020;10(1):e1. PMID: 32000001."
D = "Dang T. Satisfaction in Vietnam. Health Psychol Open. 2021;8(1):1-10. PMID: 34017606."
B = "Berk ML. Cluster bootstrap in practice. Stat Med. 2010;29(1):1-9. PMID: 20000001."


def _van(than: str, tltk: list) -> str:
    return ("# ĐẶT VẤN ĐỀ\n\n" + than + "\n\n# TÀI LIỆU THAM KHẢO\n\n"
            + "\n".join(f"{i}. {t}" for i, t in enumerate(tltk, 1)) + "\n")


CU = _van("Mô hình hành vi giải thích việc dùng dịch vụ [1]. Chờ lâu đi kèm hài lòng thấp [2, 3]. Câu lặp [3]. "
          "Câu lặp [3]. Câu sẽ đổi chữ [2]. Câu có bản ghi lỗi thời [1].", [A, C, D])
# chèn B (xếp ABC) ⇒ C: 2→3, D: 3→4; một câu đổi chữ; thêm một câu trích tài liệu mới
MOI = _van("Mô hình hành vi giải thích việc dùng dịch vụ [1]. Chờ lâu đi kèm hài lòng thấp [3, 4]. Câu lặp [4]. "
           "Câu lặp [4]. Câu ĐÃ đổi chữ [3]. Câu có bản ghi lỗi thời [1]. Bootstrap theo cụm [2].", [A, B, C, D])


def _ghi_so(d: Path, ban_ghi: dict) -> Path:
    p = d / KND.TEP_SO.format(study=MA)
    p.write_text(json.dumps({"schema": KND.SCHEMA_SO, "study": MA, "ban_ghi": ban_ghi, "lich_su": []},
                            ensure_ascii=False), encoding="utf-8", newline="\n")
    return p


def _de_tai(tmp_path: Path):
    d = tmp_path / "exports" / MA
    d.mkdir(parents=True)
    tep = d / f"DE_CUONG_NOP_HOI_DONG_{MA}.md"
    tep.write_text(MOI, encoding="utf-8", newline="\n")
    ban_ghi = {}
    for c in KND.cap_kiem(CU):
        kq = "khong_doc_duoc" if c["tai_lieu"] == D and "hài lòng thấp" in c["doan"] else "ung_ho"
        ban_ghi[c["ma"]] = {"bam": c["bam"], "ket_qua": kq, "vai": "kiem-chung-trich-dan", "so": c["so"],
                            "trich": f"trích của {c['ma']}", "thoi_diem": "2026-11-29T10:00:00"}
    loi_thoi = next(c for c in KND.cap_kiem(CU) if "lỗi thời" in c["doan"])
    ban_ghi[loi_thoi["ma"]]["bam"] = "0" * 16  # bản ghi đã lỗi thời ngay trên bản cũ
    return d, tep, _ghi_so(d, ban_ghi)


def _cap_moi(chua: str, tai_lieu: str) -> dict:
    return next(c for c in KND.cap_kiem(MOI) if chua in c["doan"] and c["tai_lieu"] == tai_lieu)


def test_chi_chuyen_cap_cung_doan_cung_tai_lieu(tmp_path):
    d, tep, _ = _de_tai(tmp_path)
    kq = KND.chuyen_so(d, MA, tep, CU, ghi=True)
    # câu [1] không đổi số ⇒ đã có sẵn; chuyển: cặp (C) và (D) của [3, 4], hai «Câu lặp» ⇒ 4; còn đọc: câu đổi chữ,
    # câu có bản ghi lỗi thời, câu mới trích tài liệu mới [2]
    assert len(kq["chuyen"]) == 4 and kq["da_co"] == 1 and len(kq["can_doc"]) == 3, kq
    can = set(kq["can_doc"])
    assert {_cap_moi("ĐÃ đổi chữ", C)["ma"], _cap_moi("lỗi thời", A)["ma"], _cap_moi("Bootstrap", B)["ma"]} == can
    tt = KND.trang_thai_so(d, MA, tep)
    assert tt["da_phan"] == 5 and tt["chua_doc"] == 3


def test_moi_tai_lieu_trong_mot_nhom_giu_dung_phan_quyet_cua_no(tmp_path):
    d, tep, p = _de_tai(tmp_path)
    KND.chuyen_so(d, MA, tep, CU, ghi=True)
    so = json.loads(p.read_text(encoding="utf-8"))["ban_ghi"]
    assert so[_cap_moi("hài lòng thấp", C)["ma"]]["ket_qua"] == "ung_ho"
    assert so[_cap_moi("hài lòng thấp", D)["ma"]]["ket_qua"] == "khong_doc_duoc"


def test_ban_ghi_chuyen_mang_bam_moi_va_dau_vet(tmp_path):
    d, tep, p = _de_tai(tmp_path)
    kq = KND.chuyen_so(d, MA, tep, CU, ghi=True)
    so = json.loads(p.read_text(encoding="utf-8"))
    c = _cap_moi("hài lòng thấp", C)
    bg = so["ban_ghi"][c["ma"]]
    ma_cu = dict(kq["chuyen"])[c["ma"]]
    assert bg["bam"] == c["bam"] and bg["chuyen_tu"]["ma"] == ma_cu and bg["chuyen_tu"]["ly_do"] == KND.LY_DO_CHUYEN_SO
    assert bg["trich"] == f"trích của {ma_cu}" and bg["vai"] == "kiem-chung-trich-dan"
    assert len(so["lich_su"]) == 4 and c["so"] == 3 and bg["chuyen_tu"]["so"] == 2
    lap = [ma for ma, _ in kq["chuyen"] if "Câu lặp" in next(x["doan"] for x in KND.cap_kiem(MOI) if x["ma"] == ma)]
    assert len(lap) == 2 and len({dict(kq["chuyen"])[m] for m in lap}) == 2  # hai câu lặp nhận hai bản ghi cũ khác nhau


def test_chay_kho_khong_ghi_so_va_chay_lai_khong_chuyen_them(tmp_path):
    d, tep, p = _de_tai(tmp_path)
    truoc = p.read_bytes()
    kq = KND.chuyen_so(d, MA, tep, CU)
    assert len(kq["chuyen"]) == 4 and kq["ghi"] is False and p.read_bytes() == truoc
    KND.chuyen_so(d, MA, tep, CU, ghi=True)
    lai = KND.chuyen_so(d, MA, tep, CU, ghi=True)
    assert lai["chuyen"] == [] and lai["da_co"] == 5 and lai["ghi"] is False


def test_dong_tltk_doi_thi_khong_chuyen(tmp_path):
    d, tep, _ = _de_tai(tmp_path)
    tep.write_text(MOI.replace("1995;36(1):1-10", "1995;36(1):1-11"), encoding="utf-8", newline="\n")
    kq = KND.chuyen_so(d, MA, tep, CU)
    assert len(kq["chuyen"]) == 4 and kq["da_co"] == 0 and len(kq["can_doc"]) == 4  # câu [1]: dòng A đổi ⇒ đọc lại


def test_dong_lenh_chuyen_so(tmp_path, capsys):
    d, tep, p = _de_tai(tmp_path)
    cu = tmp_path / "cu.md"
    cu.write_text(CU, encoding="utf-8", newline="\n")
    assert KND.main(["chuyen-so", "--study", MA, "--goc", str(tmp_path)]) == 3  # thiếu --ban-cu
    assert KND.main(["chuyen-so", "--study", MA, "--goc", str(tmp_path), "--ban-cu", str(cu)]) == 0
    assert "Sẽ chuyển (chạy khô) 4 phán quyết · đã có 1 · còn phải đọc 3 cặp" in capsys.readouterr().out
    assert KND.main(["chuyen-so", "--study", MA, "--goc", str(tmp_path), "--ban-cu", str(cu), "--ghi"]) == 0
    assert "Đã chuyển 4 phán quyết" in capsys.readouterr().out
