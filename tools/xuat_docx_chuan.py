#!/usr/bin/env python3
"""Xuất .docx CHUẨN TRÌNH BÀY từ artifact .md HIỆN CÓ — không sinh lại nội dung.

★ VÌ SAO TỒN TẠI (02/09/2026): sau khi có rào chống đè (G2/G4 từ chối tái
sinh khi hồ sơ đã biên tập đầy đủ hơn template) thì đường DUY NHẤT tới bản
.docx là chạy lại cổng — mà chạy lại thì bị rào chặn (đúng), nên .docx của
hồ sơ đạo đức và SAP đã biên tập KẸT ở bản cũ (đo trên C1a: G2 còn 130, G4
còn 342 ký tự trang trí, 12pt). G0 cũng kẹt vì tái sinh cần mạng PubMed.

Công cụ này tách hai việc vốn bị dính vào nhau: NỘI DUNG (.md — do cổng/bác
sĩ biên tập, có rào) và TRÌNH BÀY (.docx — luôn render lại được). Nó chỉ
đọc .md và render qua md2docx_vn (Times New Roman 13pt, bảng Word thật,
chuẩn luận văn VN) + làm sạch ký tự trang trí (chuan_trinh_bay). KHÔNG chạm
.md, KHÔNG chạm checkpoint/ledger, KHÔNG qua mạng.

Cách dùng:
    python3 tools/xuat_docx_chuan.py --study <mã>          # mọi G*_A*_<mã>.md
    python3 tools/xuat_docx_chuan.py --file <đường/dẫn.md>  # một file
Mã thoát: 0 = xong · 1 = không có file nào để render · 2 = lỗi render.
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

# BAN_SAO_LUU_RE: luật «bản sao lưu cạnh tệp gốc» lấy từ MỘT nguồn — bộ đo trình bày (đột biến TB-BAK-LUU-TRU);
# bộ đo chỉ import thư viện chuẩn ở cấp mô-đun nên nạp rẻ và không vòng import.
import chuan_trinh_bay as _CTB  # noqa: E402
import md2docx_vn as M2D  # noqa: E402
from kiem_trinh_bay_nghien_cuu import _BAN_SAO_LUU_RE as BAN_SAO_LUU_RE  # noqa: E402

# Artifact của cổng: G<n>_A<m>_<mã>.md — KHÔNG lấy checkpoint/quality report
# (json/md máy đọc) và không lấy tài liệu do agent viết tay (De-cuong_*).
MAU_ARTIFACT = re.compile(r"^G\d{1,2}_A\d{1,2}[a-z]?_.+\.md$")


# Phần cuối hồ sơ đạo đức A3 (cách mở cổng, việc phải làm khi qua cổng, phụ lục kiểm toán) viết cho nhóm nghiên cứu.
_PHAN_NOI_BO_RE = re.compile(r"^## CƠ CHẾ MỞ KH(?:ÓA|OÁ) G2[ \t]*$", re.M)


def phan_trinh_nop(md_text: str) -> str:
    """Bỏ phần chỉ dẫn nội bộ ở cuối hồ sơ A3: Word là bản đem trình Hội đồng, tệp .md vẫn giữ đủ cho bộ chấm
    (31/12/2026: người chấm ba bộ hồ sơ giả lập thấy Hội đồng nhận cả lệnh, khoá trạng thái và nhật ký sửa của hệ)."""
    m = _PHAN_NOI_BO_RE.search(md_text)
    return md_text if m is None else re.sub(r"\n-{3,}$", "", md_text[:m.start()].rstrip()).rstrip() + "\n"


def xuat_word(md_text: str, docx_path) -> Path:
    """CỬA RA WORD DUY NHẤT của artifact cổng: Markdown → Word chuẩn trình bày (md2docx_vn + chuan_trinh_bay).

    06/12/2026 — mọi bộ sinh cổng (G0–G9) gọi hàm này thay cho bộ dựng riêng của từng cổng (in nguyên «>», «**», «`»,
    «[x]», bảng Markdown thành chữ, đề mục không mang cấp ⇒ Word artifact chưa đạt chuẩn trình bày, và mỗi lần chạy lại
    cổng lại sinh ra bản chưa chuẩn). Đề cương theo khuôn hướng dẫn chung BVQY175 (có «# CHƯƠNG 1.») giữ trình bày của
    khuôn (21/11/2026: 14pt, giãn 1,5, ba phần đánh số trang)."""
    docx_path, md_text = Path(docx_path), phan_trinh_nop(md_text)
    khuon = re.search(r"^# CHƯƠNG 1\.", md_text, re.M) is not None
    M2D.markdown_to_docx(md_text, docx_path, khuon_bvqy175=khuon)
    return docx_path


def chon_artifact(out_dir: Path) -> list:
    """Chọn artifact cổng `G<n>_A<m>_<mã>.md` trong một thư mục đề tài để render — BỎ bản sao lưu cạnh tệp gốc.

    07/12/2026: `MAU_ARTIFACT` khớp cả «G0_A1_….bak-20261120-202126.md» (đuôi vẫn là .md) ⇒ `--study` sinh thêm Word
    «….bak-….docx» từ bản LƯU TRỮ (đo thật: C1a 1 tệp, BTM 3 tệp) — bản lưu không ai nộp, lại bị bộ đo xếp lớp lưu trữ.
    Bản sao lưu nhận diện bằng đúng luật của bộ đo trình bày (`BAN_SAO_LUU_RE`), không chép regex riêng."""
    return sorted(p for p in Path(out_dir).glob("*.md")
                  if MAU_ARTIFACT.match(p.name) and not BAN_SAO_LUU_RE.search(p.name))


def render_mot_file(md_path: Path) -> Path:
    """Render một .md → .docx cùng tên qua cửa ra chung `xuat_word`. Trả đường dẫn .docx."""
    return xuat_word(md_path.read_text(encoding="utf-8"), md_path.with_suffix(".docx"))


def do_ky_tu_la(docx_path: Path) -> int:
    """Đếm ký tự trang trí còn lại trong .docx (để in kết quả đo, không quyết định)."""
    from docx import Document
    doc = Document(docx_path)
    n = 0
    for p in doc.paragraphs:
        n += _CTB.dem_ky_tu_trang_tri(p.text)
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description="Xuất .docx chuẩn trình bày từ artifact .md hiện có")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--study", help="Mã đề tài — render mọi G*_A*_<mã>.md trong exports/<mã>/")
    g.add_argument("--file", help="Một file .md cụ thể")
    a = ap.parse_args()

    if a.file:
        files = [Path(a.file)]
    else:
        study = re.sub(r"[^\w\-]", "_", a.study.strip().replace(" ", "-"))
        out_dir = BASE / "exports" / study
        files = chon_artifact(out_dir)
    files = [f for f in files if f.exists()]
    if not files:
        print("⚠️  Không có artifact .md nào để render.")
        return 1

    loi = 0
    for f in files:
        try:
            out = render_mot_file(f)
            print(f"  ✓ {out.name}  (ký tự trang trí còn lại: {do_ky_tu_la(out)})")
        except Exception as e:  # noqa: BLE001 — báo từng file, không giết cả lượt
            loi += 1
            print(f"  ✗ {f.name}: {e}")
    print("Cần bác sĩ kiểm chứng.")
    return 2 if loi else 0


if __name__ == "__main__":
    raise SystemExit(main())
