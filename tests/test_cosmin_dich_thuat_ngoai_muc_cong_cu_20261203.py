"""Dòng «Dịch thuật & thích nghi văn hóa» của bảng COSMIN không bị câu TỔNG QUAN đánh lừa (03/12/2026).

Lỗi có thật: thay TLTK C1a 03/12/2026, câu mới ở mục 1.2.2 «Các thang đo quốc tế» kể PSQ-18 «được dịch xuôi – dịch
ngược sang tiếng Ả Rập» (công cụ của NGƯỜI KHÁC). `_bang_cosmin` bắt cụm đó và ghi «Dịch thuật …: đã có — đề cương nộp
mục 1.2.2», trong khi công cụ của đề tài do nhóm tự xây dựng (mục 2.6.1.1) — A2 đã khoá ghi đúng «không áp dụng» ⇒ trục
`cong_cu_do_luong` lên 🟡 giả. Sửa ở bộ dò, không lách câu chữ đề cương.

Fixture tự soạn, ngoại tuyến, không dữ liệu thật."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nhat_quan_xuyen_cong as NQ  # noqa: E402
import run_g1_auto as G1  # noqa: E402

STUDY = "ZZTEST-COSMIN-DICH-20261203"
DONG = "Dịch thuật & thích nghi văn hóa (nếu công cụ gốc nước ngoài)"
TONG_QUAN_DICH = "PSQ-18 được dịch xuôi – dịch ngược sang tiếng Ả Rập và thử trên 30 người bệnh."
DC = """# ĐỀ CƯƠNG
## 3.2. Công cụ đo lường sự hài lòng của người bệnh
### 3.2.1. Các thang đo quốc tế
Nhiều nghiên cứu dùng phân tích nhân tố khám phá cho SERVQUAL. {tong_quan}
# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP
## 4.5. Công cụ thu thập số liệu
### 4.5.1. Bộ câu hỏi
{bo_cau_hoi} Hội đồng chuyên gia chấm CVI; phỏng vấn nhận thức 10 người bệnh.
### 4.5.3. Đánh giá đặc tính đo lường của bộ câu hỏi trong mẫu nghiên cứu
Cronbach's alpha cho từng lĩnh vực; tương quan hội tụ với G1; hiệu ứng sàn – trần; phân tích nhân tố khám phá và nhân tố
khẳng định. Ba việc không thuộc phạm vi đề tài: độ tin cậy lặp lại; sai số đo lường; mức thay đổi tối thiểu có ý nghĩa.
"""
TU_XD = "Phiếu do nhóm tự xây dựng gồm sáu lĩnh vực."


def _de_tai(tmp_path: Path, dc: str) -> Path:
    d = tmp_path / "exports" / STUDY
    d.mkdir(parents=True, exist_ok=True)
    (d / "study_meta.json").write_text(json.dumps({"topic": "Sự hài lòng của người bệnh"}, ensure_ascii=False),
                                       encoding="utf-8", newline="\n")
    (d / "pha_cong_cu").mkdir(exist_ok=True)
    (d / f"DE_CUONG_NOP_HOI_DONG_{STUDY}.md").write_text(dc, encoding="utf-8", newline="\n")
    return d


def _dong_dich(d: Path) -> str:
    dong = [x for x in G1._bang_cosmin(d, STUDY) if x.startswith(f"- {DONG}")]
    assert len(dong) == 1, dong
    return dong[0]


def test_tong_quan_ke_dich_cong_cu_nguoi_khac_khong_lam_doi_cong_cu_tu_xay_dung(tmp_path):
    d = _de_tai(tmp_path, DC.format(tong_quan=TONG_QUAN_DICH, bo_cau_hoi=TU_XD))
    assert _dong_dich(d) == f"- {DONG}: không áp dụng — công cụ do nhóm tự xây dựng (đề cương nộp mục 4.5.1)"


def test_dich_xuoi_nguoc_trong_muc_cong_cu_van_la_da_co(tmp_path):
    # đối chứng: chính công cụ của đề tài được dịch (câu nằm trong mục công cụ) ⇒ vẫn «đã có»,
    # kể cả khi có chữ «tự xây dựng»
    bo = TU_XD + " Thang phụ PSQ-18 được dịch xuôi – dịch ngược sang tiếng Việt."
    d = _de_tai(tmp_path, DC.format(tong_quan=TONG_QUAN_DICH, bo_cau_hoi=bo))
    assert _dong_dich(d) == f"- {DONG}: đã có — đề cương nộp mục 4.5.1"


def test_chu_tu_xay_dung_ngoai_muc_cong_cu_khong_mo_ngoai_le(tmp_path):
    # «tự xây dựng» chỉ ở tổng quan (nói về tác giả khác), mục công cụ không nói ⇒ giữ hành vi cũ: «đã có — mục 3.2.1»
    tq = TONG_QUAN_DICH + " Nhiều tác giả tự xây dựng phiếu riêng."
    d = _de_tai(tmp_path, DC.format(tong_quan=tq, bo_cau_hoi="Phiếu gồm sáu lĩnh vực."))
    assert _dong_dich(d) == f"- {DONG}: đã có — đề cương nộp mục 3.2.1"


def test_truc_cong_cu_do_luong_khong_lech_khi_tong_quan_them_cau_dich(tmp_path):
    """A2 sinh khi tổng quan chưa có câu kể việc dịch PSQ-18; thêm câu đó (đúng diễn biến C1a 03/12) ⇒ trục vẫn KHỚP."""
    d = _de_tai(tmp_path, DC.format(tong_quan="", bo_cau_hoi=TU_XD))
    (d / f"G1_A2_PROTOCOL_DESIGN_{STUDY}.md").write_text(G1._specialist_module_section("prom_tool", d, STUDY),
                                                          encoding="utf-8", newline="\n")
    _de_tai(tmp_path, DC.format(tong_quan=TONG_QUAN_DICH, bo_cau_hoi=TU_XD))
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    k = NQ._truc_cong_cu_do_luong(d, STUDY, meta)
    assert k["muc"] == NQ.MUC_KHOP, k["ghi_chu"]


def test_ngoai_le_chi_cho_dong_dich_thuat(tmp_path):
    """Dòng khác không bị ngoại lệ chạm: «test–retest ngoài phạm vi» ghi ở mục Hạn chế (ngoài mục công cụ) vẫn là
    «ngoài phạm vi — mục 5.2», không rơi về ô [CẦN] dù mục công cụ ghi «tự xây dựng»."""
    dc = ("# ĐỀ CƯƠNG\n# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP\n## 4.5. Công cụ thu thập số liệu\n### 4.5.1. Bộ câu hỏi\n"
          f"{TU_XD} Cronbach's alpha cho từng lĩnh vực.\n# 5. DỰ KIẾN BÀN LUẬN\n## 5.2. Hạn chế\n"
          "Độ tin cậy lặp lại không thuộc phạm vi đề tài.\n")
    d = _de_tai(tmp_path, dc)
    bang = G1._bang_cosmin(d, STUDY)
    assert "- Độ tin cậy lặp lại (test–retest ICC): ngoài phạm vi đề tài (đề cương nộp mục 5.2 ghi rõ)" in bang, bang
    assert f"- {DONG}: không áp dụng — công cụ do nhóm tự xây dựng (đề cương nộp mục 4.5.1)" in bang, bang
