#!/usr/bin/env python3
"""K18 — đối chiếu BẢN THẢO bài báo với TỪNG MỤC chuẩn báo cáo (chế độ «ban_thao» của bộ K17).

VÌ SAO (bác sĩ 21–22/11/2026): mọi khâu của đề tài, tới «Viết báo cáo & công bố kết quả», phải đạt từng mục chuẩn quốc
tế và Việt Nam, cho mọi thiết kế; «những gì không đạt chuẩn sẽ phải được loại bỏ». K17 (`kiem_chuan_de_cuong_theo_muc`)
chỉ đối chiếu ĐỀ CƯƠNG: mục `bao_cao` (tiêu đề, tóm tắt, ranh giới nhóm, diễn giải…) chỉ được liệt kê, mục `ke_hoach`
chỉ đòi «có kế hoạch». `kiem_ban_thao_tap_chi.py` đo thể lệ tạp chí nhưng chưa đối chiếu chuẩn báo cáo theo mục.

CÁCH KIỂM (tất định, không gọi mạng; dùng lại bộ chấm `cham_muc` của K17):
  1. Tách bản thảo theo chương IMRAD tiếng Việt và tiếng Anh (`IMRAD`): Tóm tắt/Abstract · Đặt vấn đề/Introduction ·
     Đối tượng và phương pháp/Methods · Kết quả/Results · Bàn luận/Discussion · Kết luận · Lời cảm ơn, tài trợ, xung đột
     lợi ích, tuyên bố. Cấp chương = cấp đề mục có NHIỀU chương lõi khác nhau nhất (tên bài «KẾT QUẢ ĐIỀU TRỊ…» ở cấp 1
     không bị nhận là chương). Tài liệu tham khảo và phụ lục bảng kiểm chuẩn báo cáo bị XOÁ TRẮNG trước khi chấm (giữ
     số dòng) — tên bài trong TLTK và chữ của bảng kiểm không được làm bằng chứng.
  2. Nhãn còn trống «…: chưa có thông tin» (bộ sinh thiếu dữ kiện) luôn đổi thành ô trống «………» — dòng còn ô trống không
     làm bằng chứng (luật `o_trong_quanh` của K17). Ô «[CẦN…]», «[TO BE COMPLETED…]»: chế độ NỘP (hoặc đã có số liệu)
     ⇒ «………» (nghiêm); chế độ NHÁP ⇒ «⟨chờ điền⟩» — chữ hướng dẫn trong ngoặc không làm bằng chứng, nhưng câu thật quanh
     ô (vd «Hội đồng Đạo đức … chấp thuận theo Quyết định số [CẦN…]», nhãn «Kết quả:» của tóm tắt) vẫn được nhận.
     Điều kiện «áp dụng khi» của mục phương pháp chỉ xét chương Phương pháp và chương của mục (`_pham_vi`) — câu bàn
     luận về nghiên cứu khác không kích hoạt mục.
  3. Mỗi mục của đề cương được đổi sang bản thảo: phần đề cương → chương IMRAD (`PHAN_SANG_IMRAD`); mục `ke_hoach` và
     `bao_cao` trở thành BẮT BUỘC và tìm ở Kết quả/Bàn luận; mục có cách viết riêng ở bài báo có tiêu chí ghi đè
     (`_GHI_DE`: STROBE 1a, 1b, 13c, 16b, 16c, 17, 20…; RECORD 1.1–1.3; chuẩn Việt Nam; CROSS 5d, 11c). RCT dùng
     CONSORT 2025 (42 mục, `_CONSORT`) thay SPIRIT 2025; tổng quan hệ thống/phân tích gộp dùng PRISMA 2020 (42 dòng —
     27 mục kể cả mục con, `_PRISMA_2020`; mục 2 chấm theo 12 mục PRISMA 2020 for Abstracts) thay PRISMA-P 2015.
     RCT theo cụm / không kém hơn thêm phần mở rộng CONSORT 2010 (Campbell 2012, Piaggio 2012) — cùng điều kiện
     kích hoạt với K17 (phần thiết kế CỦA ĐỀ TÀI, không theo tên chuẩn được dẫn); mục kết quả có tiêu chí
     bài báo riêng (số cụm, mất/loại hai mức, ICC ước tính, diễn giải theo giả thuyết không kém hơn).
  4. Bản thảo CHƯA CÓ SỐ LIỆU (còn ô [CẦN…], không ở chế độ nộp): mục thuộc trọn Kết quả/Bàn luận/Kết luận và yếu tố
     `so_lieu` (số liệu kết quả, số quyết định Hội đồng, đồng thuận/miễn) báo «chua_do» — KHÔNG BAO GIỜ là đạt.
     Mục phương pháp và cấu trúc vẫn chấm đầy đủ.
  5. Mục `bao_cao` của chuẩn khác chưa có tiêu chí bản thảo ⇒ «chua_do» (⚪), không đạt suông.

GIỚI HẠN (như K17): yếu tố có mặt ≠ nội dung đúng. Bộ kiểm bắt THIẾU một cách tin cậy; ĐẠT là «có dấu hiệu đủ yếu tố»,
người phân xử (binh-duyet, tham-dinh-dau-ra) đọc bằng chứng từng dòng. Yếu tố CẤM (câu suy nhân quả từ thiết kế cắt
ngang) chỉ bắt câu khẳng định không trích dẫn, không rào đón — câu khéo léo vẫn lọt; phản biện vẫn phải đọc.

Bản quyền: nguyên văn CONSORT 2025 (CC BY 4.0 — bản PLOS Med, PMID 40228477) và PRISMA 2020 (CC BY 4.0 — bản PLOS Med,
PMID 33780438; bản BMJ ghi «No commercial re-use» nên không chép) lấy từ `chuan_bao_cao_items.py`, sinh bằng
`sinh_chuan_bao_cao_items.py` từ XML Europe PMC sau khi đọc khối giấy phép. Chuẩn không mang giấy phép CC (CROSS…) chỉ
lưu mã mục và tiêu chí do hệ viết.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Sequence, Tuple

import chuan_bao_cao_items as CBC
import doc_gioi_tinh as DGT
import kiem_chuan_de_cuong_theo_muc as K
import skill_standards as S
import tieu_chi_chuan_de_cuong as TC
from kiem_chuan_de_cuong_theo_muc import KetQua, MucKiem, Phan, _y

# ───────────────────────────── chương IMRAD ─────────────────────────────
#: (khoá, biểu thức khớp ĐẦU đề mục sau khi bỏ số thứ tự) — thứ tự quan trọng: «ĐÓNG GÓP TÁC GIẢ» là `cuoi`, không
#: phải `tac_gia`; «ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP» là `phuong_phap`.
IMRAD: Tuple[Tuple[str, str], ...] = (
    ("tom_tat", r"TÓM TẮT|ABSTRACT|SUMMARY"),
    # «TỔNG QUAN TÀI LIỆU»: chương bối cảnh của báo cáo tổng hợp/luận văn (22/11/2026) — nơi trích dẫn và khoảng trống
    ("gioi_thieu", r"ĐẶT VẤN ĐỀ|GIỚI THIỆU|MỞ ĐẦU|TỔNG QUAN TÀI LIỆU|INTRODUCTION|BACKGROUND"),
    ("phuong_phap", r"(ĐỐI TƯỢNG(,| VÀ)? )?(VẬT LIỆU VÀ |CHẤT LIỆU VÀ )?PHƯƠNG PHÁP|(MATERIALS? AND )?METHODS?\b"),
    ("ca_lam_sang", r"(CA|BỆNH ÁN) LÂM SÀNG|TRÌNH BÀY CA|BÁO CÁO CA|CASE (PRESENTATION|REPORT|DESCRIPTION)"),
    ("ket_qua", r"KẾT QUẢ|RESULTS?\b"),
    ("ban_luan", r"BÀN LUẬN|DISCUSSION"),
    ("ket_luan", r"KẾT LUẬN|KIẾN NGHỊ|KHUYẾN NGHỊ|CONCLUSIONS?"),
    ("cuoi", r"LỜI CẢM ƠN|CẢM ƠN|TÀI TRỢ|NGUỒN (KINH PHÍ|TÀI TRỢ)|KINH PHÍ|XUNG ĐỘT LỢI ÍCH|TUYÊN BỐ|KHAI BÁO|ĐÓNG GÓP|"
             r"TÍNH (CÓ )?SẴN|CHIA SẺ DỮ LIỆU|ĐẠO ĐỨC|ACKNOWLEDG|FUNDING|CONFLICTS? OF INTEREST|COMPETING INTERESTS?|"
             r"DECLARATIONS?|DATA (SHARING|AVAILABILITY)|AUTHOR CONTRIBUTIONS?|ETHICS"),
    ("tltk", r"TÀI LIỆU THAM KHẢO|REFERENCES|BIBLIOGRAPHY"),
    ("phu_luc", r"PHỤ LỤC|APPENDIX|SUPPLEMENT"),
    ("tieu_de_muc", r"TIÊU ĐỀ|TITLE\b"),
    ("tac_gia", r"TÁC GIẢ|AUTHORS?\b"),
)
_LOI = ("tom_tat", "gioi_thieu", "phuong_phap", "ket_qua", "ban_luan", "ket_luan")
TEN_CHUONG: Dict[str, str] = {
    "tom_tat": "Tóm tắt/Abstract", "gioi_thieu": "Đặt vấn đề/Introduction", "phuong_phap": "Đối tượng và phương pháp/"
    "Methods", "ket_qua": "Kết quả/Results", "ban_luan": "Bàn luận/Discussion", "ket_luan": "Kết luận/Conclusion",
    "ca_lam_sang": "Trình bày ca/Case presentation", "cuoi": "Lời cảm ơn · tài trợ · xung đột lợi ích",
    "tieu_de": "Tiêu đề", "phu_luc": "Phụ lục",
}
#: chương bắt buộc theo thiết kế (báo cáo ca: không có Phương pháp/Kết quả, có Trình bày ca)
CHUONG_BAT_BUOC: Dict[str, Tuple[str, ...]] = {"case_report": ("tom_tat", "gioi_thieu", "ca_lam_sang", "ban_luan",
                                                                "ket_luan")}
_SO_TT_RE = re.compile(r"^\s*(?:[IVXLC]+|\d+(?:\.\d+)*)[.):]?\s+")
_BANG_KIEM_RE = re.compile(r"CHECKLIST|BẢNG KIỂM|STROBE|CONSORT|RECORD|STARD|TRIPOD|PRISMA|COREQ|SRQR|CHEERS|SQUIRE|"
                           r"CARE\b|CROSS\b|SPIRIT|chuẩn báo cáo", re.IGNORECASE)
_DE_MUC_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_MUC_TIEU_RE = re.compile(r"mục tiêu|nhằm|\bobjectives?\b|\baims?\b|\bpurpose\b", re.IGNORECASE)
#: ô chờ điền của người («[CẦN…]») — chế độ nháp đổi thành `CHO_DIEN`, chế độ nộp thành ô trống «………» của K17
_O_CAN_RE = re.compile(r"\[(?:CẦN|TO BE COMPLETED|CAN DIEN)[^\]\n]*\]", re.IGNORECASE)
CHO_DIEN = "⟨chờ điền⟩"
#: ô bảng chỉ có «…» (khung bảng kết quả chờ số) — ô trống ở chế độ nộp
_O_BANG_TRONG_RE = re.compile(r"(?<=\|)[ \t]*(?:…|\.{3})[ \t]*(?=\|)")
#: nhãn còn trống của bộ sinh («Sàng lọc: N = chưa có thông tin») — luôn là ô trống (giữ số dòng)
_O_TRONG_SINH = (
    (re.compile(r"(?<=[:=|])([*_\s]*)chưa có thông tin\b", re.IGNORECASE), r"\1………"),
    (re.compile(r"(?m)^([ \t]*)chưa có thông tin\b", re.IGNORECASE), r"\1………"),
)


#: Tiền tố chương của báo cáo tổng hợp/luận văn («CHƯƠNG 3. KẾT QUẢ…», «CHAPTER 2 METHODS») — đo thật 22/11/2026: K18
#: áp lên báo cáo nghiệm thu không nhận chương nào vì tên chương bắt đầu bằng «CHƯƠNG n.» ⇒ mọi mục báo «thiếu» giả.
_CHUONG_RE = re.compile(r"^\s*(?:CHƯƠNG|CHAPTER)\s+(?:[IVXLC]+|\d+)\s*[.:)\-–—]?\s*", re.IGNORECASE)


#: Câu khoảng trống «thiếu …» — gồm «Thiếu RCT/thử nghiệm/nghiên cứu … tại Việt Nam» (đo thật 22/11/2026).
_THIEU_KT = r"thiếu (số liệu|dữ liệu|bằng chứng|nghiên cứu|thử nghiệm|RCT)"


def _ten(td: str) -> str:
    """Tên đề mục để so: bỏ nhấn mạnh Markdown, tiền tố chương («CHƯƠNG 3.») và số thứ tự đầu («2.», «II.», «4.1.»)."""
    return _SO_TT_RE.sub("", _CHUONG_RE.sub("", re.sub(r"[*_`]", "", td))).strip()


def khoa_imrad(td: str) -> Optional[str]:
    t = _ten(td)
    for k, mau in IMRAD:
        if re.match(rf"(?:{mau})", t, re.IGNORECASE):
            return k
    return None


@dataclass
class BanThao:
    md_sach: str
    chuong: Dict[str, List[Phan]] = field(default_factory=dict)
    tieu_de: List[Phan] = field(default_factory=list)
    cac_phan: List[Phan] = field(default_factory=list)
    cap_chuong: int = 0

    def khoi(self, khoa: Sequence[str]) -> List[Phan]:
        """Các khối của những chương đã nêu (không trùng, theo thứ tự dòng)."""
        ra: List[Phan] = []
        for k in khoa:
            for p in (self.tieu_de if k == "tieu_de" else self.chuong.get(k, [])):
                if all(q.dong_dau != p.dong_dau for q in ra):
                    ra.append(p)
        return sorted(ra, key=lambda p: p.dong_dau)


def lam_sach(md: str, nghiem: bool = True) -> str:
    """Chuẩn hoá NFC; ô [CẦN…] ⇒ «………» (`nghiem`, chế độ nộp) hoặc «⟨chờ điền⟩» (nháp); nhãn trống bộ sinh ⇒ «………»."""
    md = _O_CAN_RE.sub("………" if nghiem else CHO_DIEN, unicodedata.normalize("NFC", md))
    if nghiem:
        md = _O_BANG_TRONG_RE.sub(" ……… ", md)
    for mau, thay in _O_TRONG_SINH:
        md = mau.sub(thay, md)
    return md


def tach_ban_thao(md: str, nghiem: bool = True) -> BanThao:
    """Tách bản thảo thành chương IMRAD; xoá trắng TLTK và phụ lục bảng kiểm; dựng khối tiêu đề, khối «MỤC TIÊU (trích)»
    (phạm vi «@muc_tieu:» của K17 — bài báo không có đề mục Mục tiêu riêng) và khối «⟦<chương>⟧» cho phạm vi
    «@phuong_phap,…:» của `K.dieu_kien`."""
    import viet_tat_ban_nop as VT  # noqa: PLC0415

    # 26/12/2026: bản gửi đi giải nghĩa chữ viết tắt ở lần nhắc đầu; đọc lại theo câu gốc để «khoảng tin cậy (KTC) 95%»
    # không thành một con số kết quả
    dong = lam_sach(VT.thu_lai(md), nghiem).split("\n")
    de_muc = [(i, len(m.group(1)), m.group(2)) for i, d in enumerate(dong) for m in [_DE_MUC_RE.match(d)] if m]
    dem: Dict[int, set] = {}
    for _i, cap, td in de_muc:
        k = khoa_imrad(td)
        if k in _LOI:
            dem.setdefault(cap, set()).add(k)
    bt = BanThao("")
    if not dem:
        bt.md_sach = "\n".join(dong)
        bt.cac_phan = K.tach_phan(bt.md_sach)
        return bt
    cap_chuong = max(dem, key=lambda c: (len(dem[c]), -c))
    bt.cap_chuong = cap_chuong
    mo: List[Tuple[int, int, str, Optional[str]]] = []  # (dòng đầu, dòng cuối, tiêu đề, khoá)
    for k_, (i, cap, td) in enumerate(de_muc):
        if cap != cap_chuong:
            continue
        het = len(dong)
        for j, cap2, _ in de_muc[k_ + 1:]:
            if cap2 <= cap_chuong:
                het = j
                break
        mo.append((i, het, td, khoa_imrad(td)))
    xoa = set()
    for i, het, td, k in mo:
        if k == "tltk" or (k == "phu_luc" and _BANG_KIEM_RE.search(td)):
            xoa.update(range(i, het))
    dong = ["" if n in xoa else d for n, d in enumerate(dong)]
    bt.md_sach = "\n".join(dong)
    for i, het, td, k in mo:
        if i in xoa:
            continue
        bt.chuong.setdefault(k or "khac", []).append(Phan(td, i + 1, "\n".join(dong[i:het]), td))
    # tiêu đề = mọi đề mục (mọi cấp) đứng trước CHƯƠNG IMRAD đầu tiên (bài báo giao thức C1a: «# GIAO THỨC NGHIÊN
    # CỨU» rồi «## <tên bài>: giao thức nghiên cứu cắt ngang có phân tích»)
    dau_chuong = next((i for i, _h, _t, k in mo if k), len(dong))
    for i, cap, td in de_muc:
        # đề mục trên cấp chương luôn là tên bài, kể cả tên mở bằng chữ IMRAD («# KẾT QUẢ ĐIỀU TRỊ …»)
        if i < dau_chuong and (cap != cap_chuong or not khoa_imrad(td)):
            bt.tieu_de.append(Phan("(tiêu đề)", i + 1, re.sub(r"[*_`]", "", td)))
    for n, d in enumerate(dong[:dau_chuong]):
        t = d.strip()
        # tên bài có phụ đề sau dấu hai chấm («…: thử nghiệm ngẫu nhiên có đối chứng») vẫn là tên; nhãn kết thúc
        # bằng dấu hai chấm («**KẾT QUẢ:**») thì không (22/11/2026: tên báo cáo tổng hợp RCT/tổng quan gộp bị sót)
        m = re.fullmatch(r"\*\*([^*]{11,}[^*:\s])\*\*", t)
        if m and sum(c.isupper() for c in m.group(1)) >= 0.7 * sum(c.isalpha() for c in m.group(1)):
            bt.tieu_de.append(Phan("(tiêu đề tiếng Anh)", n + 1, m.group(1)))
    bt.tieu_de += bt.chuong.get("tieu_de_muc", [])
    bt.cac_phan = K.tach_phan(bt.md_sach)
    # khối phạm vi «⟦chương⟧» chỉ lấy THÂN chương (bỏ dòng đề mục): đề mục nháp «II. PHƯƠNG PHÁP *(… | Tự điền: ~75%)*»
    # của bộ sinh G7 từng làm điều kiện «tự điền» (phiếu tự điền ⇒ CROSS 2021) kích hoạt cho cả RCT và thuần tập
    for k, ds in list(bt.chuong.items()):
        bt.cac_phan += [Phan(f"⟦{k}⟧", p.dong_dau + 1, "\n".join(p.van.split("\n")[1:]), "") for p in ds]
    bt.cac_phan += [Phan("⟦tieu_de⟧", p.dong_dau, p.van, "") for p in bt.tieu_de]
    for k in ("gioi_thieu", "tom_tat"):
        for p in bt.chuong.get(k, []):
            for so, chu in K._don_vi(p):
                if _MUC_TIEU_RE.search(chu):
                    bt.cac_phan.append(Phan(f"MỤC TIÊU (trích từ {p.tieu_de})", so, chu, "MỤC TIÊU"))
    return bt


def thieu_cau_truc(bt: BanThao, thiet_ke: str, co_so_lieu: bool = True) -> List[str]:
    """Chương IMRAD bắt buộc còn thiếu (hoặc chỉ có tiêu đề, không có nội dung). Bản thảo chưa có số liệu: chương kết
    quả/bàn luận/kết luận chỉ chứa ô chờ điền là bình thường (chưa đo), chỉ báo khi THIẾU hẳn đề mục."""
    ma = S.canonical_design_code(thiet_ke) or ""
    ra = []
    for k in CHUONG_BAT_BUOC.get(ma, _LOI):
        ds = bt.chuong.get(k, [])
        if not ds:
            ra.append(f"thiếu chương {TEN_CHUONG[k]}")
            continue
        than = "\n".join("\n".join(p.van.split("\n")[1:]) for p in ds).replace(CHO_DIEN, "")
        if not re.search(r"\w", than) and (co_so_lieu or k not in CHUONG_KET_QUA):
            ra.append(f"chương {TEN_CHUONG[k]} không có nội dung")
    return ra


# ───────────────────────────── phần đề cương → chương bản thảo ─────────────────────────────
PHAN_SANG_IMRAD: Dict[str, Tuple[str, ...]] = {
    "bia": ("tieu_de", "tom_tat", "cuoi"), "dau": ("tieu_de",), "tom_tat": ("tom_tat",),
    "dat_van_de": ("gioi_thieu",), "tong_quan": ("gioi_thieu",),
    "muc_tieu": ("gioi_thieu", "tom_tat"), "muc_tieu_nc": ("gioi_thieu", "tom_tat"),
    "cau_hoi": ("gioi_thieu", "tom_tat"),
    "dao_duc": ("phuong_phap", "cuoi"), "kinh_phi": ("cuoi", "phuong_phap"), "pho_bien": ("cuoi", "phuong_phap"),
    "quan_ly_dl": ("phuong_phap", "cuoi"), "nhan_luc": ("cuoi", "phuong_phap"),
    "du_kien_kq": ("ket_qua",), "ban_luan": ("ban_luan",), "han_che": ("ban_luan",),
    "phieu": ("phu_luc", "phuong_phap"), "bang_bien": ("phuong_phap", "phu_luc"),
    "danh_muc_ma": ("phuong_phap", "phu_luc"), "phu_luc_tim": ("phu_luc", "phuong_phap"),
    "trinh_bay_ca": ("ca_lam_sang", "phuong_phap", "ket_qua"),
}
#: chương chỉ có khi đã có số liệu
CHUONG_KET_QUA = frozenset({"ket_qua", "ban_luan", "ket_luan"})
#: chuẩn của ĐỀ CƯƠNG đổi sang chuẩn của BÀI BÁO cùng thiết kế
CHUAN_BAN_THAO: Dict[str, str] = {"SPIRIT 2025": "CONSORT 2025", "PRISMA-P 2015": "PRISMA 2020",
                                  # 11/12/2026 (TQ-10): đề cương N-of-1 SPENT 2019, bài báo CENT 2015 — biến thể
                                  # n_of_1 khai cả hai nên K18 gộp trùng (`chuan_ap_dung_ban_thao`)
                                  "SPENT 2019": "CENT 2015",
                                  # 13/12/2026: kết cục do người bệnh báo cáo — đề cương SPIRIT-PRO, bài báo CONSORT-PRO
                                  "SPIRIT-PRO 2018": "CONSORT-PRO 2013",
                                  # 08/12/2026: phần mở rộng AI của thử nghiệm — đề cương SPIRIT-AI, bài báo CONSORT-AI
                                  "SPIRIT-AI 2020": "CONSORT-AI 2020"}
#: 11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): chuẩn BÀI BÁO của biến thể THAY chuẩn bài báo của mã chuỗi —
#: PRISMA-ScR 2018 là phần mở rộng của PRISMA dành riêng cho tổng quan phạm vi (Tricco 2018, PMID 30178033: 20 mục bắt
#: buộc + 2 tuỳ chọn, bỏ các mục nguy cơ sai lệch/tổng hợp hiệu ứng/mức chắc chắn của PRISMA). Chấm cả PRISMA 2020 là
#: đòi bài lập bản đồ báo cáo RoB, GRADE và gộp. Đề cương (K17) GIỮ PRISMA-P 2015 cộng PRISMA-ScR (mục kế hoạch).
THAY_BAI_BAO_BOI_BIEN_THE: Dict[str, Tuple[str, ...]] = {
    "PRISMA-ScR 2018": ("PRISMA 2020",),
    # 16/12/2026 (loại 3/23 — biến thể case_report trên mã chuỗi cắt ngang): bài báo một ca báo cáo theo CARE 2013
    # (Gagnier 2013, PMID 24228906), không theo STROBE — cùng bảng thay của K17 (`K._THAY_BOI_BIEN_THE`)
    "CARE 2013": ("STROBE 2007", "RECORD 2015", "CROSS 2021"),
    # 16/12/2026 (loại 4/23 — biến thể consensus_delphi): bài báo đồng thuận báo cáo theo ACCORD 2024 (Gattrell 2024,
    # PMID 38261576) — cùng bảng thay của K17
    "ACCORD 2024": ("STROBE 2007", "RECORD 2015", "CROSS 2021"),
    # 16/12/2026 (loại 5/23 — biến thể target_trial_emulation): TARGET 2025 là hướng dẫn độc lập (Cashin 2025, PMID
    # 40903028) — cùng bảng thay của K17
    "TARGET 2025": ("STROBE 2007", "RECORD 2015")}
NGUON_CHUAN_BAN_THAO: Dict[str, str] = {
    "CONSORT 2025": "Hopewell S et al. PLoS Med 2025;22(4):e1004587 (PMID 40228477; CC BY 4.0); cùng bản BMJ "
                    "2025;389:e081123 (PMID 40228833)",
    "PRISMA 2020": "Page MJ et al. PLoS Med 2021;18(3):e1003583 (PMID 33780438; CC BY 4.0); cùng bản BMJ 2021;372:n71 "
                   "(PMID 33782057)",
}

# ───────────────────────────── mẫu dùng cho bản thảo ─────────────────────────────
THIET_KE_QS = (r"cắt ngang|thuần tập|đoàn hệ|bệnh[\s–-]*chứng|cross[\s-]*sectional|cohort|case[\s–-]*control|"
               r"chuỗi thời gian ngắt quãng|interrupted time series|"  # ITS (04/12/2026)
               # 05/12/2026 (CI #529, cohort_truoc_sau: STROBE 1a «thiếu» dù tiêu đề ghi «nghiên cứu trước–sau không
               # nhóm chứng»): tên thiết kế trước–sau; «trước và sau can thiệp» là lời mô tả, không phải tên thiết kế
               r"(nghiên cứu|thiết kế) trước[\s–-]*sau|before[\s–-]*after (study|design)|pre[\s–-]*post (study|design)|"
               # 06/12/2026 (M7, trọn vòng `cohort_quasi`): tên thiết kế của can thiệp có nhóm chứng không ngẫu nhiên
               r"can thiệp (có nhóm chứng )?không ngẫu nhiên|bán thực nghiệm|quasi[\s-]*experiment|"
               # 08/12/2026 (trọn vòng `cohort_mot_nhanh`): tên thiết kế của thử nghiệm can thiệp một nhánh
               r"thử nghiệm (can thiệp )?một nhánh|single[\s-]*arm (trial|design|study)|"
               # 08/12/2026 (trọn vòng `cross_sectional_chuoi_ca`): tên thiết kế chuỗi ca (biến thể case_series)
               r"chuỗi ca|case[\s–-]*series|"
               # 10/12/2026 (YC-06, trọn vòng `cross_sectional_mr`): ngẫu nhiên Mendel chạy trên khuôn cắt ngang — tên
               # đúng là tên biến thể
               r"ngẫu nhiên Mendel|mendelian randomi[sz]ation|"
               # 17/12/2026 (loại 9/23, trọn vòng `case_control_ca_bat_cheo`): ca bắt chéo chạy trên khuôn bệnh–chứng
               r"ca bắt chéo|case[\s–-]*crossover|"
               # 17/12/2026 (loại 11/23, trọn vòng `cross_sectional_sinh_thai`): sinh thái chạy trên khuôn cắt ngang
               r"(nghiên cứu|thiết kế|phân tích) sinh thái|ecologic(al)? (study|design|analysis)|"
               # 17/12/2026 (loại 12/23, trọn vòng `case_control_di_truyen`): liên quan di truyền chạy trên
               # khuôn bệnh–chứng
               r"liên quan di truyền|genetic[\s–-]*association")
#: tên sai lệch tiếng Việt và tiếng Anh (bảng sai lệch của bộ sinh G7 ghi «Selection bias», «Recall bias»…)
NGUON_SAI_LECH = (r"(sai số|sai lệch) (chọn|thông tin|nhớ lại|đo lường|phân loại|do không trả lời|kỳ vọng xã hội)|"
                  r"nhiễu|(selection|information|recall|measurement|misclassification|non-?response|reporting|"
                  r"detection|berkson|neyman|social desirability|interviewer|attrition|survivor|"
                  r"prevalence-incidence) bias|confounding|misclassification")
BIEN_PHAP_SAI_LECH = (r"khống chế|hạn chế|kiểm soát|biện pháp|tập huấn|chuẩn hoá|chuẩn hóa|nhập liệu kép|trích lại|"
                      r"độc lập|làm mù|ẩn danh|ngẫu nhiên|liên tiếp|ghép|đa biến|tiền định|matching|blinded|"
                      r"tránh|so sánh|đối chiếu")
NHAN_PP = r"Phương pháp|Đối tượng|Thiết kế|Methods?|Design|Setting|Participants"
NHAN_KQ = r"Kết quả|Results?"
NHAN_KL = r"Kết luận|Conclusions?"
SO_KQ = r"\d+[,.]\d+\s*%|\d+\s*%|\bKTC\b|\bCI\b|\b(OR|PR|RR|HR)\b\s*[=:(]?\s*\d|\bp\s*[<=>]\s*0"
#: một trích dẫn trong văn xuôi: số tham khảo, hoặc PMID/DOI (bản .md giữ mã định danh, bản Word mới đổi ra số)
TRICH_DAN = r"(?:\[\d+|PMID:?\s*\d{5,8}|(?:doi:?\s*|doi\.org/)10\.\d{4,9}/)"
#: trong một câu; dấu chấm trong mã định danh và số thập phân kiểu Anh không phải hết câu
_TRONG_CAU = r"(?:[^.\n]|\.(?=\S)){0,260}"
_TU_SO_SANH = (r"tương tự|tương đồng|phù hợp|nhất quán|cùng chiều|khác biệt|khác với|trái với|cao hơn|thấp hơn|"
               r"tương đương|trùng (?:với|khớp|trung vị)")
#: tác giả nói rõ mức so được với bài vừa dẫn (23/12/2026): câu này thường đứng SAU câu nêu số của bài đó, nên tìm
#: trong cùng đoạn sau trích dẫn. «70% so với 48%» của chính bài được dẫn không phải là đối chiếu với nghiên cứu này
_MUC_SO_DUOC = r"đối chiếu (?:được )?(?:chiều|mức|độ lớn)|không so (?:sánh )?trực tiếp được|đặt cạnh"
SO_SANH_Y_VAN = (rf"(?:{_TU_SO_SANH}|so với){_TRONG_CAU}{TRICH_DAN}|{TRICH_DAN}{_TRONG_CAU}(?:{_TU_SO_SANH})|"
                 rf"{TRICH_DAN}[^\n]{{0,700}}(?:{_MUC_SO_DUOC})")
#: (22/11/2026, phiên «G7 đọc sổ sàng lọc» báo) số NGƯỜI phải kèm đơn vị và không dính chữ: «G6 không có (sàng lọc…»
#: (dòng chỉ dẫn máy) và «Bảng 1 … đã phân tích» từng làm STROBE 13a đạt giả, CONSORT 22a có bằng chứng giả
SO_NGUOI = (r"(?<![\w/.,])\d[\d.,]*\s*(người bệnh|người tham gia|người|hồ sơ|đối tượng|bệnh nhân|trường hợp|lượt|"
            r"participants?|patients?)\b")
#: đơn vị phân tích không phải là người: chuỗi thời gian đếm điểm thời gian, nghiên cứu sinh thái đếm khu vực
SO_DON_VI_KHAC = r"(?<![\w/.,])\d[\d.,]*\s*(?:điểm thời gian|khu vực)\b"
GIOI_HAN_NHAN_QUA = (r"nhân quả|trình tự thời gian|chiều (thời gian|của (mối )?(liên quan|tác động))|"
                     r"cùng (một )?thời điểm|causal|temporal")
CAU_NHAN_QUA = (r"\b(gây ra|gây nên|là nguyên nhân (của|gây)|dẫn (đến|tới)|làm (tăng|giảm)\b|"
                r"causes?|leads? to|increases? the risk)")
#: «phân nhóm theo giới» và «từ 18 tuổi» ở tiêu chuẩn chọn không phải chia nhóm biến liên tục (25/12/2026)
PHAN_NHOM_LIEN_TUC = (r"nhóm tuổi|chia (?:thành|làm|theo)\s*(?:\d+|hai|ba|bốn|năm)\s*(?:nhóm|mức|khoảng|phần)|"
                      r"theo (?:nhóm|mức) (?:tuổi|BMI|eGFR|HbA1c|thu nhập)|"
                      r"phân nhóm (?:theo )?(?:tuổi|BMI|eGFR|HbA1c|thu nhập|huyết áp)|"
                      r"(?<!khoảng )(?:tứ|tam|ngũ|thập) phân vị|quartile|tertile|quintile|"
                      r"định nghĩa:[^\n]{0,200}?[<>≤≥]\s*\d")
RANH_GIOI = (r"[<>≤≥]\s*\d|\d+\s*[–-]\s*\d+\s*(tuổi|năm|kg|mmol|mg|%|mmHg)|từ \d+[,.]?\d*\s*(đến|tới)\s*\d+|"
             r"(dưới|trên|từ)\s*\d+[,.]?\d*\s*(tuổi|năm|kg|mmol|mg|%|mmHg|lần)")
DO_LUONG_TUONG_DOI = r"\b(OR|PR|RR|HR)\b|tỷ số (chênh|nguy cơ|tỷ lệ hiện mắc)|nguy cơ tương đối"
#: CONSORT 2025 mục 26: kết cục chính hoặc phụ dạng tỷ lệ ĐƯỢC phân tích thì bài cho cả hiệu ứng tuyệt đối và tương
#: đối. 25/12/2026 (giả lập `rct_nhi_thuc_am`): «Kết cục phụ không được phân tích: Tỷ lệ người không bỏ liều nào …»
#: từng đòi hiệu ứng tương đối của một kết cục không có kết quả nào.
KET_CUC_NHI_PHAN = (r"kết cục (chính|phụ)(?:(?!không (?:được )?phân tích)[^.\n]){0,120}(tỷ lệ|nhị phân)|"
                    r"binary")
NGUY_CO_TUYET_DOI = (r"nguy cơ tuyệt đối|hiệu số (nguy cơ|tỷ lệ)|chênh lệch (tỷ lệ|nguy cơ)|\bNNT\b|\bNNH\b|"
                     r"\bARR\b|risk difference|absolute risk")
PHAN_TICH_KHAC = (r"phân tích (độ nhạy|nhạy cảm)|phân tích (nhóm nhỏ|phân nhóm)|nhóm nhỏ (tiền định|định trước)|"
                  r"tương tác|sensitivity|subgroup")
TIEU_CHUAN_CHON_BT = (r"Tiêu chuẩn (lựa )?chọn|tiêu chí (nhận|chọn|lựa chọn)|(được|đưa) (chọn|vào) (nghiên cứu|mẫu)|"
                      r"inclusion|(từ|≥)\s*\d+\s*tuổi|Người bệnh từ")
TIEU_CHUAN_LOAI_BT = r"Tiêu chuẩn loại|tiêu chí loại|Loại trừ|loại (khỏi|ra)|exclusion|exclude"
NGUON_KINH_PHI_BT = r"kinh phí|tài trợ|funding|funded|nguồn (tài trợ|kinh phí)"
VAI_TRO_TAI_TRO_BT = TC.VAI_TRO_TAI_TRO + r"|không nhận tài trợ|no (external )?funding"
KTC_BT = r"khoảng tin cậy|\bKTC\b|\bCI\b|Wilson|Clopper|DeLong|bootstrap"
SO_QD_HOI_DONG = r"(Quyết định|số|mã)\s*(số\s*)?[:\s]*[\w./-]*\d|approval (number|no)"
#: 25/12/2026 (CONSORT 2025 mục 2: tên nơi đăng ký, mã số kèm đường dẫn, ngày đăng ký): ngày ĐỦ ngày–tháng–năm, cùng
#: câu và cùng dòng với chữ đăng ký, không vắt qua việc khác có ngày riêng (chấp thuận, tuyển người). Bản cũ nhận chữ
#: «ngày» hoặc một năm bất kỳ trong 100 ký tự sau «đăng ký», nên tiêu đề «Đạo đức và đăng ký» nối sang số quyết định của
#: Hội đồng là bằng chứng ở mọi bài thử nghiệm giả lập, trong khi không bài nào nêu ngày đăng ký.
_THANG_ANH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|"
              r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
_NGAY_DU = (r"(?:\b\d{1,2}/\d{1,2}/(?:19|20)\d{2}\b|\b(?:19|20)\d{2}-\d{2}-\d{2}\b|"
            r"\b\d{1,2}\s+tháng\s+\d{1,2},?\s+(?:năm\s+)?(?:19|20)\d{2}\b|"
            r"\b\d{1,2}(?:st|nd|rd|th)?\s+" + _THANG_ANH + r"\.?,?\s+(?:19|20)\d{2}\b|"
            r"\b" + _THANG_ANH + r"\.?\s+\d{1,2},?\s+(?:19|20)\d{2}\b)")
_TRONG_CAU_DK = (r"(?:(?!trước khi|trước ngày|sau khi|sau ngày|tuyển|phê duyệt|chấp thuận|quyết định|hội đồng|"
                 r"\bbefore\b|\bafter\b|approv|recruit|enrol)(?:[^.\n]|\.(?=\S)))")
NGAY_DK = (r"(?:đăng ký|\bregist(?:ered|ration|ry)\b)" + _TRONG_CAU_DK + r"{0,160}?" + _NGAY_DU + "|"
           r"(?:\bngày\s+|\bon\s+)" + _NGAY_DU + _TRONG_CAU_DK + r"{0,60}?(?:đăng ký|\bregistered\b)")
#: trang bản ghi ở nơi đăng ký thuộc mạng WHO hoặc ClinicalTrials.gov
DUONG_DAN_DK = (r"https?://\S*(?:clinicaltrials|isrctn|anzctr|chictr|\bctri\b|thaiclinicaltrials|drks|jrct|irct|pactr|slctr|"
                r"cris\.nih|ensaiosclinicos|rpcec|trialsearch|who\.int)\S*|doi\.org/10\.1186/ISRCTN\d+")
# ───────────── bằng chứng phải nói đúng việc của mục (25/12/2026) ─────────────
# Đọc lại từng câu mà bộ chấm dùng làm bằng chứng trên 59 bản thảo giả lập: nhiều mục «đạt» nhờ một từ rời ở câu nói
# việc khác («tham số có nguồn» khớp «nghiên cứu thử nghiệm»; «người được làm mù» khớp «tuyển người tham gia»; «tuân
# thủ» khớp câu «kết cục phụ không được phân tích»). Các mẫu dưới đây buộc hai ý của mục đứng cùng câu hoặc cùng đoạn.
_CHU_CO_MAU = (r"(?:cỡ mẫu|giả định|tham số|công thức|lực (?:mẫu|thống kê)|độ chính xác|bão ho[àa]|bão hòa|"
               r"sample size|\bpower\b)")
_NGUON_SO_LIEU = (r"(?:\[\d+|tham khảo|nghiên cứu (?:trước|thí điểm|thử(?!\s+nghiệm)|của (?!chúng tôi|này|nhóm))|"
                  r"PMID\s*:?\s*\d{6,9}|doi\s*:?\s*10\.|pilot)")
THAM_SO_CO_NGUON_BT = (_CHU_CO_MAU + r"[^\n]{0,900}?" + _NGUON_SO_LIEU + "|"
                       + _NGUON_SO_LIEU + r"[^\n]{0,600}?" + _CHU_CO_MAU)
_CHU_TAC_HAI = (r"(?:tác hại|an toàn|biến cố (?:bất lợi|không mong muốn|nghiêm trọng)|bất lợi|"
                r"tác dụng (?:phụ|không mong muốn)|\bharms?\b|\bsafety\b|\badverse\b)")
MUC_TIEU_TAC_HAI = (r"(?:mục tiêu|nhằm|mục đích|\bobjectives?\b|\baims?\b|"
                    r"\bto (?:assess|evaluate|compare|determine|describe)\b)[^\n]{0,400}?" + _CHU_TAC_HAI)
LIEU_CAN_THIEP = (r"(?:(?:nhóm|nhánh|điều kiện|giai đoạn|trình tự) (?:can thiệp|dùng|nhận|[AB]\b|\d\b)|"
                  r"can thiệp[^.\n]{0,40}:|\bintervention\b|\barm\b)[^\n]{0,500}?"
                  r"(?:mỗi (?:ngày|tuần|tháng)|\d+\s*(?:lần|tin nhắn|buổi|viên|mg|phút)\s*(?:/|mỗi|một)|"
                  r"trong \d+ (?:ngày|tuần|tháng)|hằng (?:ngày|tuần|tháng)|\bliều\b)")
_AI_MU = (r"(?:người (?:tham gia|đo|đánh giá|đọc|bệnh|phỏng vấn|thu thập|phân tích)|thống kê viên|bác sĩ|điều dưỡng|"
          r"nhân viên|participants?|assessors?|analysts?|clinicians?|statisticians?)")
_VIEC_MU = r"(?:làm mù|che giấu nhánh|không biết|\bmù\b|\bblind|\bmask)"
AI_LAM_MU = (_AI_MU + r"[^.;\n]{0,160}?" + _VIEC_MU + "|" + _VIEC_MU + r"[^.;\n]{0,160}?" + _AI_MU
             + r"|nhãn mở|open[- ]label|không (?:ai )?(?:được )?làm mù")
_KC_CHINH = r"(?:kết cục chính|phân tích chính|\bprimary\b)"
_PP_SO_SANH = "(?:" + TC.PP_THONG_KE + r"|risk difference|Newcombe)"
PP_KET_CUC_CHINH = (_KC_CHINH + r"[^\n]{0,500}?" + _PP_SO_SANH + "|" + _PP_SO_SANH + r"[^\n]{0,500}?" + _KC_CHINH)
_PT_BO_SUNG = r"(?:phân tích (?:độ nhạy|phân nhóm|nhóm nhỏ)|nhóm nhỏ|phân nhóm|sensitivity|subgroup)"
_DINH_TRUOC = (r"(?:định trước|tiền định|khai trước|post[- ]hoc|hậu kiểm|sau khi xem dữ liệu|trước khi xem dữ liệu|"
               r"pre-?specified)")
BO_SUNG_DINH_TRUOC = (_PT_BO_SUNG + r"[^.\n]{0,200}?" + _DINH_TRUOC + "|" + _DINH_TRUOC + r"[^.\n]{0,200}?"
                      + _PT_BO_SUNG)
THUC_HIEN_THUC_TE = (r"nhận (?:đủ |đúng )?(?:can thiệp|điều trị|thuốc|nhánh)[^.\n]{0,80}?\d|"
                     r"(?<!lọc theo )(?<!bất kể )\btuân thủ(?! đề cương)[^.\n|]{0,120}?\d|"
                     r"\d[\d.,]*\s*%?[^.\n|]{0,80}?\b(?:tuân thủ(?! đề cương)|đúng kế hoạch)|"
                     r"đúng (?:kế hoạch|đề cương)[^.\n|]{0,80}?\d|thực tế (?:nhận|được)|nhận đủ|fidelity|adhere")
#: hai cột «N = …» trở lên: bảng một cột «Toàn bộ» của thử nghiệm không phải bảng theo nhóm (25/12/2026)
BANG_NEN_THEO_NHOM = (r"^\|[^\n]*\bN\s*=\s*\d[^\n|]*\|[^\n]*\bN\s*=\s*\d|"
                      r"số người theo (?:nhóm|nhánh|trình tự)[^\n]*\d[^\n]*;[^\n]*\d|by group|each group")
#: STROBE 14b — số thiếu theo TỪNG biến («(thiếu 17)»), hoặc nói rõ không biến nào thiếu / đủ 100%; tổng số ca đầy đủ
#: («192/202») chưa cho biết biến nào thiếu
THIEU_TUNG_BIEN = (r"\(\s*thiếu\s*(?:<\s*)?\d|thiếu\s*(?:dữ liệu |số liệu |giá trị )?(?:ở |:|=)?\s*\d+|"
                   r"\d+\s*(?:\([^)\n]*\)\s*)?(?:người|phiếu|hồ sơ|giá trị|ô)?\s*(?:\([^)\n]*\)\s*)?(?:bị )?thiếu|"
                   r"biến thiếu:[^\n]{1,160}?\(\s*\d[\d.]*\s*(?:người|phiếu|hồ sơ|khu vực|điểm thời gian)|"
                   r"không (?:có |biến nào |ai )[^.\n]{0,40}thiếu|"
                   r"không\s+(?:[^\s.\n]+\s+){1,4}nào thiếu|"
                   r"đủ dữ liệu[^\n]{0,80}?\b(\d[\d.]*)\s*/\s*\1\b|missing[^.\n]{0,40}\d|no missing")
#: STROBE 14c — thời gian theo dõi KÈM SỐ; «Gãy xương mới trong thời gian theo dõi: Có | 173» là số biến cố
THEO_DOI_CO_SO = (r"thời gian (?:theo dõi|quan sát)[^.\n|]{0,320}?(?:\d[\d.,]*\s*(?:ngày|tuần|tháng|năm|giờ|"
                  r"điểm thời gian|lần đo)|(?:ngày|tuần|tháng|năm)\s*(?:thứ\s*)?\d)|"
                  r"(?:tổng|trung vị|trung bình) thời gian (?:theo dõi|quan sát)[^.\n|]{0,80}\d|"
                  r"thời gian (?:theo dõi|quan sát)[^.\n|]{0,160}?(?:tổng|trung vị|trung bình)[^.\n|]{0,40}?\d|"
                  r"^\|\s*(?:tổng )?thời gian theo dõi[^|\n]*\|[^\n]*\d|"
                  r"người[\s–-]năm[^.\n]{0,60}\d|\d[\d.,]*\s*(?:người|ca)[\s–-]năm|"
                  r"(?:trung vị|trung bình|median|mean)[^.\n]{0,40}(?:theo dõi|follow)[^.\n]{0,60}\d|"
                  r"(?:theo dõi|follow-?up)[^.\n|]{0,60}(?:trung vị|trung bình|median|mean)[^.\n]{0,60}\d")
#: STROBE 15 (thuần tập) — số biến cố, tỷ suất hoặc tỷ lệ tích luỹ KÈM SỐ; «ca đầy đủ: 3148/4300» là số người đủ dữ liệu
#: 27/12/2026: kết cục là số đo thì bài báo số tóm tắt theo nhóm («n = 57, trung bình 132,1 (SD 10,2)»), không có biến
#: cố nào để đếm; trước đó bài thuần tập loại này bị báo thiếu mục 15
BIEN_CO_CO_SO = (r"(?:biến cố|ca (?:mắc|tử vong|bệnh mới)|\bevents?\b)[^.\n]{0,60}?\d|"
                 r"\d[\d.,]*\s*(?:biến cố|ca (?:mắc|tử vong|bệnh mới)|events?\b)|"
                 r"(?:tỷ suất|tích lu[ỹy]|tích lũy|incidence)[^.\n]{0,80}?\d|"
                 r"^(?![^\n]*(?:ca đầy đủ|complete case|đủ dữ liệu))[^\n]*?\d+\s*/\s*\d+\s*\(\d|"
                 r"\bn\s*=\s*\d[\d.]*\s*,\s*trung (?:bình|vị)\s+[−-]?\d[\d.,]*\s*[(\[]|"
                 r"chỉ số tóm tắt theo thời gian[^.\n\[]{0,40}\d")
#: hàng bảng có số ở hai cột nhóm: số người, có thể kèm phần trăm («47 (24,4%) | 62 (16,1%)», «63 | 83»), hoặc số tóm
#: tắt («72,0 [66,0–79,0] | 72,5 [67,0–79,0]»)
_O_SO_NHOM = r"\s*\d[\d.]*\s*(?:\(\d[^)|\n]*\))?\s*\|"
_O_TOM_TAT_NHOM = r"\s*[−-]?\d[\d.,]*\s*(?:±|\[|\()[^|\n]*\|"
HANG_HAI_NHOM_CO_SO = rf"^\|[^|\n]+\|(?:{_O_SO_NHOM}{_O_SO_NHOM}|{_O_TOM_TAT_NHOM}{_O_TOM_TAT_NHOM})"
#: cùng nội dung viết thành câu: «47/193 ca (24,4%) và 62/385 chứng (16,1%)», «24,4% ở nhóm ca và 16,1% ở nhóm chứng»;
#: «193 ca và 385 chứng» chỉ là cỡ của hai nhóm nên không khớp
CAU_HAI_NHOM_CO_SO = (r"\d+\s*/\s*\d[\d.]*\s*(?:người\s+)?ca\b[^\n|]{0,60}?\d+\s*/\s*\d[\d.]*\s*(?:người\s+)?chứng\b|"
                      r"\d(?:,\d+|\s*%)[^\n|;]{0,20}?ở\s+(?:nhóm\s+)?ca\b[^\n|]{0,80}?\d(?:,\d+|\s*%)[^\n|;]{0,20}?"
                      r"ở\s+(?:nhóm\s+)?chứng\b")
#: STROBE 15, nghiên cứu cắt ngang: «numbers of outcome events or summary measures». Số người theo nhóm, số người thiếu
#: dữ liệu là số của quần thể phân tích, không phải của kết cục; điểm trung bình hay tổng điểm thì là số đo tóm tắt.
#: 26/12/2026: bài PLS-SEM đạt mục này nhờ «Số người theo nhóm: 203», còn «Điểm tuân thủ trung bình | 3,04 ± 0,79» của
#: chính kết cục lại không được nhận
_SO_QUAN_THE = r"(?!\s+(?:theo nhóm|thiếu|đủ|loại|không tham gia|tham gia|được (?:tiếp cận|mời|sàng lọc|phân tích)))"
_SO_TOM_TAT = r"\d[\d.,]*\s*(?:±|\[|\((?:KTC|độ lệch chuẩn|khoảng tứ phân vị))"
KET_CUC_CAT_NGANG = (rf"(?:tỷ lệ|số ca|số người{_SO_QUAN_THE})[^.\n]{{0,80}}\d|"
                     r"liên quan SNP[\s–-]*kết cục[^.\n\[]{0,80}\d|"
                     rf"(?<!thời )(?<!đặc )(?:tổng điểm|\bđiểm\b[^|.\n]{{0,60}}trung bình)[^.\n]{{0,60}}?{_SO_TOM_TAT}")
#: STROBE 16a — «chưa hiệu chỉnh đa so sánh», «hiệu chỉnh liên tục Yates» không phải hiệu chỉnh yếu tố nhiễu
_KHONG_PHAI_NHIEU = r"(?!\s+(?:đa|nhiều|bội|liên tục|cho (?:đa|nhiều|bội|so sánh)))"
UOC_LUONG_THO = r"\bthô\b|chưa hiệu chỉnh" + _KHONG_PHAI_NHIEU + r"|đơn biến|crude|unadjusted"
UOC_LUONG_HIEU_CHINH = (r"(?<!chưa )(?<!không )hiệu chỉnh" + _KHONG_PHAI_NHIEU + r"|(?<!un)adjusted")
BIEN_HIEU_CHINH = (r"(?:hiệu chỉnh|điều chỉnh) (?:theo|cho)(?!\s+(?:đa|nhiều|bội|so sánh))\s+\S|adjust(?:ed|ing) for|"
                   r"mô hình đa biến|multivariable model")
#: STROBE 16b — ranh giới của NHÓM; «Tuổi ≥ 18» ở tiêu chuẩn chọn và «p < 0,001» không phải ranh giới nhóm
_MOC_NHOM = (r"(?:(?<!p )[<>≤≥]\s*(?!0[,.]0)\d|\d+\s*[–-]\s*\d+\s*(?:tuổi|năm|kg|mmol|mg|%|mmHg)|"
             r"từ \d+[,.]?\d*\s*(?:đến|tới)\s*\d+|(?:dưới|trên|từ)\s*\d+[,.]?\d*\s*(?:tuổi|năm|kg|mmol|mg|%|mmHg|lần))")
_CHU_NHOM = r"(?:nhóm|mức|phân (?:loại|vị|tầng)|tứ phân vị|chia|categor|group|stratum)"
RANH_GIOI_NHOM = (r"^(?![^\n]*(?:tiêu chuẩn|tiêu chí) (?:chọn|nhận|loại|lựa chọn|đủ))[^\n]*?(?:"
                  + _CHU_NHOM + r"[^\n]{0,200}?" + _MOC_NHOM + "|" + _MOC_NHOM + r"[^\n]{0,200}?" + _CHU_NHOM
                  + r")|định nghĩa:[^\n]{0,200}?[<>≤≥]\s*\d|nhóm tuổi \d+ năm")
#: PRISMA 13c — bảng hoặc biểu đồ của TỪNG nghiên cứu và ước lượng gộp; bảng tóm tắt phát hiện GRADE thuộc mục 15, 22
BIEU_DIEN_TUNG_NC = (r"biểu đồ rừng|forest[- ]?plot|harvest plot|albatross|lập bảng|tabulat|"
                     r"bảng[^.\n]{0,60}(?:từng|mỗi|các) nghiên cứu|bảng (?:kết quả|ước lượng)")
#: SRQR S14 — NGƯỜI phân tích, cùng câu với việc mã hoá hoặc phân tích («người phỏng vấn (hai người)» là mục khác)
NGUOI_PHAN_TICH_DT = (r"(?:mã ho[áa]|phân tích|cod(?:ed|ing)|analy[sz]ed)[^.\n]{0,160}(?:\d+|hai|ba|two|three) "
                      r"(?:người|nhà nghiên cứu|nghiên cứu viên|researchers?|coders?)|"
                      r"(?:\d+|hai|ba|two|three) (?:người|nhà nghiên cứu|nghiên cứu viên|researchers?|coders?)"
                      r"(?! tham gia)[^.\n]{0,160}(?:mã ho[áa]|phân tích|cod(?:ed|ing)|analy[sz])|"
                      r"mã ho[áa] độc lập|độc lập mã ho[áa]")
#: COREQ 12, SRQR S12 — số người ĐÃ tham gia; «tối thiểu 12 phỏng vấn» là quy tắc dừng, chưa phải cỡ mẫu
SO_NGUOI_DA_THAM_GIA = (r"(?<!tối thiểu )(?<!ít nhất )(?<!dự kiến )(?<!khoảng )(?<!\d)\d[\d.]*\s*(?:người (?!mã ho[áa]|"
                        r"phân tích|phỏng vấn)|bệnh nhân|participants?\b|patients?\b)|\bN\s*=\s*\d")
MA_DK = r"\bNCT\d{8}\b|\bISRCTN\d+|\bACTRN\d+|\bChiCTR|\bCTRI/|\bTCTR\d+|\bDRKS\d+|\bjRCT|số đăng ký[^.]{0,40}\d"
#: (05/12/2026) CONSORT 2025 mục 27 — thuật ngữ tác hại ĐI CÙNG số đếm/tỷ lệ trong CÙNG câu của một đoạn. Yếu tố cũ chỉ
#: là thuật ngữ ⇒ tiêu đề G7 «**§4b Tác hại theo nhóm — biến cố bất lợi (CONSORT 2025 mục 27):**» thành bằng chứng khi
#: bên dưới có chữ mà không có số tác hại nào (xanh giả). Câu khẳng định KHÔNG có biến cố ở các nhóm cũng là báo cáo.
TAC_HAI_BT = r"(biến cố (bất lợi|không mong muốn)|tác dụng (phụ|không mong muốn)|tác hại|adverse events?|harms?)"
SO_TAC_HAI_BT = (r"(\d+\s*/\s*\d+|\d+\s*\(\s*\d+(?:[,.]\d+)?\s*%?\s*\)|\d+(?:[,.]\d+)?\s*%|\bn\s*=\s*\d+|"
                 r"\d+\s*(người|ca|bệnh nhân|trường hợp|lượt|biến cố|participants?|patients?|events?)\b)")
#: cùng câu, không vượt cuối dòng tên mục in đậm («…:**») — tên mục không bao giờ là bằng chứng của số bên dưới
_CUNG_CAU = r"(?:(?![.!?](?:\s|$)|\*\*\s*\n)[\s\S]){0,200}?"
TAC_HAI_CO_SO_BT = (TAC_HAI_BT + _CUNG_CAU + SO_TAC_HAI_BT + "|" + SO_TAC_HAI_BT + _CUNG_CAU + TAC_HAI_BT + "|"
                    r"không (ghi nhận|có|xảy ra|xuất hiện)[^.\n]{0,40}" + TAC_HAI_BT + r"[^.\n]{0,60}"
                    r"(cả hai nhóm|các nhóm|mỗi nhóm|từng nhóm|nhóm nào)|"
                    r"\bno " + TAC_HAI_BT + r"[^.\n]{0,60}(either|both|any) (arms?|groups?)")


#: mục tiêu cụ thể của BÀI BÁO — câu văn xuôi cuối Giới thiệu («… nhằm ước lượng …»), không phải danh sách đánh số
#: «Mục tiêu cụ thể» của đề cương (`TC.MUC_TIEU_CU_THE` đòi dòng liệt kê mở bằng động từ). Dùng chung STROBE 3 và
#: TREND 5 (06/12/2026 — CI #534: bản thảo trước–sau có câu mục tiêu và giả thuyết nhưng TREND 5 «thiếu» vì tiêu chí đề
#: cương đòi dòng liệt kê)
MUC_TIEU_CU_THE_BT = (r"(nhằm|mục tiêu)[^.]{0,60}(mô tả|xác định|phân tích|đánh giá|so sánh|ước tính|ước lượng|"
                      r"khảo sát|kiểm định)|"
                      r"\bObjectives?\b[^.]{0,30}(to |describe|determine|estimate|assess|xác định|mô tả)")


#: TREND 2004 mục 1, 20, 22 trên bài báo (06/12/2026) — mẫu theo gạch đầu dòng của Bảng 1 bản gốc. Mức trung thành
#: và rào cản triển khai cần cụm cụ thể: chữ «triển khai» trơn («phòng khám chưa triển khai») không phải bàn việc triển
#: khai can thiệp
# 24/12/2026: nhãn «Phân bổ ngẫu nhiên:» đứng trước tên khoa phòng từng làm mục này đạt — chỉ nhận câu nêu CÁCH phân bổ
TREND_PHAN_BO = (r"không (được )?phân bổ|phân (bổ|nhóm) (không ngẫu nhiên )?(theo|xen kẽ|bằng|dựa)|không ngẫu nhiên|"
                 r"ngẫu nhiên ho[áa]|allocated|assigned|(non-?|un)?randomi[sz]ed")
TREND_CO_CHE = (r"cơ chế|con đường (nhân quả|tác động)|giải thích (khác|thay thế)|lời giải thích khác|mechanis|"
                r"causal pathway")
TREND_TRIEN_KHAI = (r"trung thành|fidelity|rào cản|(thuận lợi|khó khăn|thành công) (khi|trong|của việc) triển khai|"
                    r"triển khai (đúng|đủ|đầy đủ|như thiết kế|theo (thiết kế|kế hoạch|phác đồ))|implementation "
                    r"(barrier|success|fidelity)")
TREND_HAM_Y = r"hàm ý|chính sách|hướng (nghiên cứu )?tiếp|implication"
TREND_LY_THUYET = r"lý thuyết|khung khái niệm|logic (của )?chương trình|mô hình (khái niệm|hành vi)|theor"

# ── mục «chỉ áp khi viết bài báo» của 9 chuẩn (06/12/2026) — trước ngày này các mục này không có tiêu chí bản thảo nên
# luôn «chưa đo» và lặng lẽ qua CI. Mẫu viết theo NGUYÊN VĂN bảng gốc: `chuan_bao_cao_items` (STARD, TRIPOD+AI, CHEERS,
# SQUIRE, CARE), `chuan_bien_the_items` (PRIOR), mô tả K17 đã đối chiếu bản in lại (COREQ, SRQR, STROBE-MR) và Bảng 3
# «TRIPOD+AI for Abstracts» của bài gốc (Collins 2024, PMC11019967 — câu bản quyền ghi «No commercial re-use» trái dòng
# giấy phép CC BY 4.0 ⇒ không lưu nguyên văn, chỉ mã mục và tiêu chí do hệ viết).
DO_CHINH_XAC_CD = r"độ chính xác (của )?(chẩn đoán|xét nghiệm|test|phép đo)|giá trị chẩn đoán|diagnostic accuracy"
THUOC_DO_CHINH_XAC = (r"độ nhạy|độ đặc hiệu|giá trị (dự báo|tiên đoán) (dương|âm)|\bPPV\b|\bNPV\b|\bAUC\b|"
                      r"diện tích dưới đường cong|tỷ số khả dĩ|sensitivity|specificity|predictive values?|"
                      r"likelihood ratio")
MO_HINH_DU_BAO = (r"mô hình (dự báo|tiên lượng|dự đoán)|prediction model|predictive model|prognostic model|"
                  r"risk (score|model)")
XAY_DUNG_DANH_GIA = r"xây dựng|phát triển|đánh giá|kiểm định|thẩm định|hiệu năng|develop|validat|evaluat|performance"
KET_CUC_DU_BAO = (r"nguy cơ|kết cục|biến cố|tử vong|nhập viện|tái nhập viện|biến chứng|xác suất|risk|outcome|"
                  r"mortality|readmission")
QUAN_THE_TIEU_DE = (r"\b(ở|trên|của|cho) (các )?(người|bệnh nhân|trẻ|phụ nữ|thai phụ|sản phụ)|người (bệnh|cao tuổi|"
                    r"trưởng thành|lớn)|bệnh nhân|\b(patients|adults|children|women|among|in people)\b")
DINH_TINH_TD = (r"định tính|qualitative|phỏng vấn|nhóm (tiêu điểm|thảo luận)|focus groups?|interviews?|hiện tượng học|"
                r"lý thuyết nền|grounded theory|dân tộc học|ethnograph|phân tích chủ đề|thematic")
#: trích lời kèm mã người tham gia: mã là 1–4 chữ cái DÍNH số («P3», «PV01», «GB04» — mã bản gỡ băng, «ID-12») hoặc
#: «người tham gia 5»; số đứng sau dấu cách («năm 2024», «tuổi 54») không phải mã
TRICH_LOI_MA = (r"[«“\"][^»”\"\n]{8,}[»”\"][^.\n]{0,40}(?:\b[A-ZĐ]{1,4}[-#]?\d{1,4}\b|"
                r"\(?\s*(?:người tham gia|participant|NTG)\s*[-#]?\s*\d+)")
CHU_DE_CHINH = r"chủ đề( chính| lớn)?\s*\d|chủ đề chính|chủ đề lớn|major themes?|themes?\s*\d"
CHU_DE_PHU = (r"chủ đề (phụ|nhỏ|con)|tiểu chủ đề|trường hợp (khác biệt|ngoại lệ|trái chiều|lệch|đặc biệt)|"
              r"ý kiến (trái chiều|khác biệt|ngược)|minor themes?|sub-?themes?|deviant|negative cases?|divergent")
KINH_TE_TD = (r"chi phí[\s–-]*(hiệu quả|thoả dụng|thỏa dụng|lợi ích)|(phân tích|đánh giá) (chi phí|kinh tế)|"
              r"cost[\s-]*(effectiveness|utility|benefit)|economic evaluation")
SO_SANH_CT = r"so (sánh )?với|so sánh|\bvs\.?(?=\s)|versus|compared (with|to)"
PHAN_TICH_THAY_THE = (r"phân tích (độ nhạy|nhạy cảm|kịch bản|bất định|xác suất)|\bPSA\b|đường cong chấp nhận|\bCEAC\b|"
                      r"sensitivity analys[ie]s|scenario analys[ie]s|uncertainty")
THAM_GIA_NB = (r"(sự tham gia|tham vấn|góp ý|ý kiến|đồng thiết kế)[^.\n]{0,120}(người bệnh|bệnh nhân|cộng đồng|"
               r"bên liên quan|công chúng)|(patient|public|community|stakeholder)[^.\n]{0,40}(involvement|engagement)")
KHAC_BIET_THAM_GIA = (r"(khác biệt|thay đổi|điều chỉnh|ảnh hưởng)[^.\n]{0,100}(cách tiếp cận|thiết kế|phương pháp|"
                      r"phát hiện|kết quả|giả định|mô hình|kết cục)|"
                      r"không (có|tạo ra|làm) [^.\n]{0,40}(khác biệt|thay đổi)")
#: (CHEERS 2022 mục 2) kết quả kinh tế: ICER/QALY/NMB/ΔC/ΔE, chi phí hay lợi ích ròng GIA TĂNG, kèm số ngay sau
KET_QUA_KINH_TE_SO = (r"(\b(ICER|QALYs?|DALYs?|NMB|INMB)\b|ΔC|ΔE|chi phí (gia tăng|tăng thêm)|lợi ích ròng|"
                      r"hiệu quả gia tăng|incremental (cost|net (monetary )?benefit))[^.\n;:]{0,25}?-?\d")
CAI_TIEN_TD = (r"cải tiến (chất lượng|chăm sóc)|nâng cao chất lượng|sáng kiến|quality improvement|improv(e|ing|ement)")
#: «Từ khoá» viết được hai kiểu dấu («khoá» · «khóa»)
TU_KHOA_BT = r"Từ kh(?:oá|óa|oa)|Key ?words?|MeSH"
BAO_CAO_CA = r"báo cáo (?:một )?(?:ca|trường hợp)|ca lâm sàng|case (?:report|study)"
BOI_CANH_QI = r"bối cảnh|yếu tố (tổ chức|môi trường)|context"
#: StaRI 2017 (Pinnock 2017, PMID 28264797) — thuật ngữ «nghiên cứu triển khai» và «chiến lược triển khai»
TRIEN_KHAI_TD = r"nghiên cứu triển khai|implementation (study|research|science)"
CHIEN_LUOC_TK_BT = r"chiến lược triển khai|implementation strateg"
#: TARGET 2025 (Cashin 2025, PMID 40903028) — thuật ngữ «mô phỏng thử nghiệm đích» và nguồn dữ liệu quan sát
TTE_BT = r"(mô phỏng|giả lập)[^.\n]{0,40}thử nghiệm đích|thử nghiệm đích|target trial"
DL_QUAN_SAT_BT = (r"(dữ liệu|nghiên cứu) quan sát|không (được )?phân bổ ngẫu nhiên|hồ sơ (bệnh án )?điện tử|dữ liệu "
                  r"thường quy|sổ đăng ký|observational")
TUONG_TAC_BC = r"ảnh hưởng|tương tác|tác động|thuận lợi|cản trở|rào cản|interact"
#: ACCORD 2024 (Gattrell 2024, PMID 38261576) — tên phương pháp đồng thuận
DONG_THUAN_TD = r"Delphi|RAND|UCLA|nhóm danh nghĩa|nominal group|đồng thuận chuyên gia|consensus"
#: «KTC 95%» phải kèm số — nhãn trơn không là ước lượng có độ bất định
KTC_CO_SO_BT = r"(khoảng tin cậy|\bKTC\b|\bCI\b)(\s*95\s*%)?(?!\s*95\s*%)[^.\n\d]{0,30}\d"
#: (GRRAS 2011 mục 15) kết quả chi tiết — số đo từng cặp/từng người đo — và nơi cung cấp: tài liệu bổ sung, trực tuyến
KET_QUA_CHI_TIET = (r"(kết quả|số liệu|dữ liệu|số đo|bảng)[^.\n]{0,40}(chi tiết|đầy đủ|từng (cặp|đối tượng|người|"
                    r"lần đo|phép đo))|detailed (results|data)|individual(-level)? (data|measurements)")
#: 26/12/2026: bản gửi đi viết «Kết quả chi tiết của từng phân tích trình bày ở phần Kết quả bổ sung (Bảng S1 …)»
NOI_BO_SUNG = (r"tài liệu bổ sung|(?:phần|mục) kết quả bổ sung|phụ lục|trực tuyến|\bonline\b|supplement|appendix|"
               r"kho (dữ liệu|lưu trữ)|repository")


#: (24/12/2026) số đếm hoặc tỷ lệ trong lời khai kết quả: «56 người», «56/4412», «1,3%», hoặc nói rõ không có ai. «Trước
#: 3 năm», «hai nhóm» không phải số đếm. Dùng chung cho K18 và ô chờ của bản thảo (`run_g7_auto`, `bao_cao_can_so`).
SO_DEM_KET_QUA_BT = (r"\d\s*(?:người|lượt|lần khám|trường hợp|hồ sơ|phiếu|%)|\d\s*/\s*\d|"
                     r"\bkhông (?:có )?(?:ai|(?:người|lượt|hồ sơ|trường hợp)(?: bệnh)? nào)\b")
#: số người đứng cạnh một lý do kết thúc theo dõi trong cùng vế câu; cỡ nhóm «(1870 người):» không phải số theo lý do
_LY_DO_HET_THEO_DOI = (r"(?:mất dấu|mất theo dõi|tử vong|rút khỏi|ngừng theo dõi|chuyển nơi khám|không còn lần khám|"
                       r"đủ thời hạn|đủ \d+ (?:năm|tháng))")
_SO_THEO_LY_DO = (rf"(?:{_LY_DO_HET_THEO_DOI}[^.;:()\n]{{0,60}}?\d+\s*(?:người|/\s*\d)|"
                  rf"\d+\s*người(?!\s*\))[^.;:()\n]{{0,60}}?{_LY_DO_HET_THEO_DOI})")


#: mẫu của tiêu chí ĐỀ CƯƠNG đổi sang mẫu BẢN THẢO khi dùng lại cho mọi chuẩn (22/11/2026 — bản thảo G7 viết «Tiêu chí
#: nhận/loại», «Tài trợ: Không có tài trợ…», «95%CI»: STARD 6, 30, TRIPOD+AI 6b, 18a, SRQR S21 từng báo nhầm)
_MAU_THAY: Dict[str, str] = {}


def _thay_mau(yt):
    moi = _MAU_THAY.get(yt.mau)
    if yt.phan:  # phần riêng của yếu tố cũng đổi từ phần đề cương sang chương của bài
        yt = replace(yt, phan=tuple(dict.fromkeys(c for k in yt.phan
                                                  for c in PHAN_SANG_IMRAD.get(k, ("phuong_phap",)))))
    return replace(yt, mau=moi, de_muc=False) if moi else yt


def _g(phan: Tuple[str, ...], tieu_chi: str, yeu_to: tuple, khi: Optional[str] = None, ly_do: str = "",
       cung_doan: bool = False, chan: bool = True, ly_do_khong_chan: str = "", chi_de_cuong: bool = False) -> dict:
    return dict(phan=phan, tieu_chi=tieu_chi, yeu_to=yeu_to, khi=khi, ly_do=ly_do, cung_doan=cung_doan, chan=chan,
                ly_do_khong_chan=ly_do_khong_chan, chi_de_cuong=chi_de_cuong)


_CONSIDER = "chuẩn ghi «Consider…» — khuyến nghị, không bắt buộc: thiếu chỉ cảnh báo"

# ───────────────────────────── ghi đè tiêu chí cho bản thảo ─────────────────────────────
#: khoá (chuẩn, mã) hoặc (chuẩn, mã, thiết kế STROBE) → tiêu chí bản thảo (phần = chương IMRAD)
_GHI_DE: Dict[tuple, dict] = {
    # ───── STROBE 2007 ─────
    ("STROBE 2007", "1a"): _g(("tieu_de", "tom_tat"), "Tiêu đề hoặc tóm tắt nêu thiết kế bằng thuật ngữ thông dụng.",
                              (_y("tên thiết kế", THIET_KE_QS),)),
    ("STROBE 2007", "1b"): _g(("tom_tat",), "Tóm tắt có cấu trúc, cân đối giữa việc đã làm (phương pháp) và kết quả.",
                              (_y("phần phương pháp", NHAN_PP, nhan=True), _y("phần kết quả", NHAN_KQ, nhan=True),
                               _y("phần kết luận", NHAN_KL, nhan=True),
                               _y("số liệu kết quả chính", SO_KQ, so_lieu=True))),
    ("STROBE 2007", "2"): _g(("gioi_thieu",), "Nêu cơ sở khoa học có trích dẫn và lý do thực hiện (khoảng trống).",
                             (_y("trích dẫn nguồn", TRICH_DAN),
                              _y("lý do/khoảng trống", r"khoảng trống|chưa (có|thấy|được|tìm thấy|rõ|biết)|"
                                                       r"còn (ít|hạn chế|thiếu)|ít (nghiên cứu|dữ liệu|số liệu)|"
                                                       + _THIEU_KT + r"|cần (thiết|có)|gap"))),
    # Phạm vi gồm Phương pháp: bản thảo BTM nêu «phân tích thăm dò» ở Xử lý số liệu, không ở Đặt vấn đề (22/11/2026) —
    # STROBE 3 đòi giả thuyết NẾU CÓ («any prespecified hypotheses»); phân tích thăm dò nêu rõ là đủ.
    ("STROBE 2007", "3"): _g(("gioi_thieu", "tom_tat", "phuong_phap"),
                             "Nêu mục tiêu cụ thể; mục tiêu phân tích liên quan kèm giả thuyết định trước hoặc nêu rõ "
                             "là phân tích thăm dò.",
                             (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE_BT),
                              _y("giả thuyết định trước hoặc nêu thăm dò", r"giả thuyết|\bH[0₀1₁]\b|thăm dò|"
                                                                          r"exploratory|hypothes",
                                 khi=K.MUC_TIEU_PHAN_TICH))),
    # «Nghiên cứu Đoàn hệ (Cohort)» của bộ sinh G7 — «đoàn hệ» đồng nghĩa «thuần tập» (22/11/2026, báo nhầm STROBE 4)
    ("STROBE 2007", "4"): _g(("phuong_phap",), "Nêu các yếu tố then chốt của thiết kế: tên thiết kế và hướng "
                                                          "thời gian thu thập.",
                             (_y("tên thiết kế", THIET_KE_QS),
                              _y("hướng thời gian", r"hồi cứu|tiến cứu|(một|cùng) thời điểm|theo dõi|retrospective|"
                                                    r"prospective"))),
    # bệnh–chứng: yếu tố then chốt là cách xác định ca (ca mới mắc hay hiện mắc) — STROBE E&E mục 4
    ("STROBE 2007", "4", "benh_chung"): _g(("phuong_phap",), "Nêu tên thiết kế và yếu tố then chốt (ca mới "
                                                                        "mắc/hiện mắc hoặc hướng thời gian).",
                                           (_y("tên thiết kế", THIET_KE_QS),
                                            _y("hướng thời gian/ca mới mắc", r"hồi cứu|tiến cứu|ca (bệnh )?mới|"
                                                                             r"mới mắc|hiện mắc|incident|prevalent|"
                                                                             r"retrospective|prospective"))),
    ("STROBE 2007", "6b", "benh_chung"): _g(("phuong_phap",), "Nghiên cứu ghép cặp: nêu tiêu chí ghép và số chứng cho "
                                                               "mỗi ca.",
                                            (_y("tiêu chí ghép", r"ghép (cặp )?theo|tiêu chí ghép|bắt cặp theo|"
                                                                 r"matching theo|matched (on|for|by)"),
                                             _y("số chứng mỗi ca", r"\b\d\s*:\s*\d\b|\d+ chứng (cho )?mỗi ca|"
                                                                   r"\d+\s*chứng\s*:\s*\d+\s*ca|controls? per case")),
                                            "@phuong_phap:" + K.GHEP_CAP, "có ghép cặp"),
    ("STROBE 2007", "6b", "thuan_tap"): _g(("phuong_phap",), "Nghiên cứu ghép cặp: nêu tiêu chí ghép và số người phơi "
                                                              "nhiễm/không phơi nhiễm.",
                                           (_y("tiêu chí ghép", r"ghép (cặp )?theo|tiêu chí ghép|bắt cặp theo|"
                                                                r"matching theo|matched (on|for|by)"),
                                            _y("tỷ lệ ghép", r"\b\d\s*:\s*\d\b|tỷ lệ\s*\d")),
                                           "@phuong_phap:" + K.GHEP_CAP, "có ghép cặp"),
    ("STROBE 2007", "9"): _g(("phuong_phap",), "Nêu cụ thể nguồn sai lệch tiềm tàng và biện pháp khống chế từng nguồn.",
                             (_y("nguồn sai lệch cụ thể", NGUON_SAI_LECH),
                              _y("biện pháp khống chế", BIEN_PHAP_SAI_LECH)), cung_doan=True),
    # biến định lượng tóm tắt bằng trung bình/trung vị là đã nêu «giữ dạng liên tục» (bản thảo mô tả)
    ("STROBE 2007", "11"): _g(("phuong_phap",), "Nêu cách xử lý biến định lượng trong phân tích (giữ liên tục hay phân "
                                                 "nhóm, ngưỡng và lý do).",
                              (_y("biến định lượng", r"định lượng|liên tục|continuous"),
                               _y("cách xử lý/ngưỡng", r"phân nhóm|ngưỡng|giữ (nguyên )?dạng liên tục|spline|"
                                                       r"mỗi \d+|tuyến tính|trung bình|trung vị|độ lệch chuẩn|\bSD\b|"
                                                       r"\bIQR\b|tứ phân vị|categori[sz]"))),
    ("STROBE 2007", "6a", "cat_ngang"): _g(("phuong_phap",), "Nêu tiêu chuẩn chọn, tiêu chuẩn loại, nguồn và cách chọn "
                                                              "người tham gia.",
                                           (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON_BT),
                                            _y("tiêu chuẩn loại", TIEU_CHUAN_LOAI_BT),
                                            _y("cách chọn người tham gia", r"chọn mẫu|lấy mẫu|ngẫu nhiên|thuận tiện|"
                                                                           r"toàn bộ|liên tiếp|hệ thống"))),
    ("STROBE 2007", "6a", "thuan_tap"): _g(("phuong_phap",), "Nêu tiêu chuẩn chọn/loại, nguồn và cách chọn người tham "
                                                              "gia, và cách theo dõi.",
                                           (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON_BT),
                                            _y("tiêu chuẩn loại", TIEU_CHUAN_LOAI_BT),
                                            _y("cách chọn người tham gia", r"chọn mẫu|lấy mẫu|ngẫu nhiên|toàn bộ|"
                                                                           r"liên tiếp"),
                                            _y("cách theo dõi", r"theo dõi|tái khám|kết thúc theo dõi"))),
    ("STROBE 2007", "6a", "benh_chung"): _g(("phuong_phap",), "Nêu tiêu chuẩn chọn, cách xác định ca, cách chọn chứng "
                                                               "và lý do chọn.",
                                            (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON_BT),
                                             _y("cách xác định ca", r"nhóm bệnh|ca bệnh|định nghĩa ca|xác định ca"),
                                             _y("cách chọn chứng", r"nhóm chứng|chọn chứng"),
                                             _y("lý do chọn ca và chứng", r"lý do (chọn|lựa chọn)|nhằm|để (bảo đảm|"
                                                                          r"tránh|đại diện)|đại diện cho"))),
    ("STROBE 2007", "10"): _g(("phuong_phap",), "Giải thích cách tính cỡ mẫu: công thức/phương pháp, tham số có nguồn, "
                                                 "cỡ mẫu cuối cùng.",
                              (_y("công thức/phương pháp", TC.CONG_THUC_CO_MAU),
                               # «p=0.50» (bộ sinh G7): «0[,.]5\b» cũ không khớp vì sau «5» là «0»
                               _y("tham số có nguồn", THAM_SO_CO_NGUON_BT
                                  + r"|p\s*=\s*0[,.]50?\b.{0,100}(lớn nhất|tối đa|"
                                                                         r"thận trọng|chưa có (số liệu|dữ liệu|ước)|"
                                                                         r"không có (số liệu|dữ liệu))"),
                               _y("cỡ mẫu cuối cùng", TC.CO_MAU_CUOI))),
    ("STROBE 2007", "13a"): _g(("ket_qua",), "Báo cáo số người ở từng giai đoạn (đủ tiêu chuẩn, tham gia, phân tích).",
                               (_y("số người từng giai đoạn",
                                   SO_NGUOI + r"[^.;]{0,50}(đủ tiêu chuẩn|từ chối|bị loại|tham gia|được phân tích|"
                                              r"phân tích|sàng lọc|được mở|được mời|đủ dữ liệu)|"
                                   r"(đủ tiêu chuẩn|sàng lọc|phân tích|được mời)[^.;\n]{0,30}:\s*[Nn]\s*=\s*\d|"
                                   # 25/12/2026: câu luồng của bản gửi đi viết «Đưa vào phân tích: 202 người», «…: 24
                                   # điểm thời gian», «…: 290 khu vực»
                                   r"(?:đủ tiêu chuẩn|sàng lọc|phân tích|được mời)[^.;:\n]{0,30}:\s*(?:"
                                   + SO_NGUOI + "|" + SO_DON_VI_KHAC + ")"),)),
    ("STROBE 2007", "13b"): _g(("ket_qua",), "Báo cáo lý do không tham gia ở từng giai đoạn.",
                               # 24/12/2026: dòng luồng ghi «không có người nào» ở hộp loại là đã báo cáo đủ — không
                               # ai bị loại thì không có lý do để kể (bài dùng bộ dữ liệu công khai từng bị chặn oan);
                               # dòng còn một hộp loại có người mà không kèm lý do thì vẫn thiếu
                               (_y("lý do không tham gia/bị loại", r"(bị loại|loại trừ|từ chối|không tham gia|không đủ)"
                                                                   r"[^.]{0,120}(lý do|vì|do)|lý do (từ chối|không "
                                                                   r"tham gia|bị loại|loại)[^.]{0,40}[\w\d]|"
                                                                   r"^(?![^\n]*(?:bị loại|loại trừ|từ chối|không tham "
                                                                   r"gia|không đủ)[^.;:\n]{0,40}: \d)[^\n]*(?:bị loại|"
                                                                   r"loại trừ|từ chối|không tham gia|không đủ)"
                                                                   r"[^.;:\n]{0,40}: không có [^.;\n]{1,20} nào\b"),)),
    ("STROBE 2007", "13c"): _g(("ket_qua",), "Cân nhắc dùng sơ đồ luồng chọn người tham gia.",
                               (_y("sơ đồ luồng", r"(Hình|Sơ đồ|Biểu đồ|Figure)\s*\d*\.?[^\n]{0,80}(chọn|tuyển|luồng|"
                                                  r"flow|đối tượng|hồ sơ)|sơ đồ (chọn|tuyển|luồng)|flow diagram"),),
                               chan=False, ly_do_khong_chan=_CONSIDER),
    ("STROBE 2007", "14a"): _g(("ket_qua",), "Báo cáo đặc điểm người tham gia (nhân khẩu, lâm sàng, xã hội) và yếu tố "
                                              "nhiễu tiềm tàng.",
                               (_y("bảng đặc điểm", r"(Bảng|Table)\s*\d+[.:]?[^\n]{0,20}(Đặc điểm|baseline|"
                                                    r"characteristics)|Đặc điểm (chung|nền|của đối tượng)",
                                   de_muc=True),)),
    ("STROBE 2007", "14b"): _g(("ket_qua",), "Báo cáo số người thiếu dữ liệu theo từng biến.",
                               (_y("dữ liệu thiếu theo biến", THIEU_TUNG_BIEN),)),
    ("STROBE 2007", "14c", "thuan_tap"): _g(("ket_qua",), "Tóm tắt thời gian theo dõi (trung bình/trung vị, tổng).",
                                            (_y("thời gian theo dõi có số", THEO_DOI_CO_SO),)),
    # thuần tập: «Nhóm 0: 254/2869 (8,9%)…» là số biến cố theo nhóm trong cửa sổ theo dõi (bản thảo G7) — 22/11/2026
    # 05/12/2026 (ITS): «summary measures over time» của STROBE 15 — chuỗi tổng hợp không có biến cố đếm được; độ dốc
    # theo khoảng đo là chỉ số tóm tắt theo thời gian. Phải kèm SỐ ngay sau cụm (ô chờ điền không là bằng chứng).
    ("STROBE 2007", "15", "thuan_tap"): _g(("ket_qua",), "Báo cáo số biến cố hoặc chỉ số tóm tắt theo thời gian.",
                                           (_y("số biến cố/chỉ số theo thời gian", BIEN_CO_CO_SO),)),
    # 25/12/2026: tiêu chí đề cương chỉ đòi có chữ «phơi nhiễm», nên lời chú của Bảng 1 («phơi nhiễm ở hàng đầu») đã đủ
    # làm mục này «đã báo cáo», còn bài liên quan di truyền có bảng kiểu gen đủ số lại bị báo thiếu. Đòi hàng bảng có số
    # đếm (hoặc số tóm tắt) ở cả nhóm ca và nhóm chứng.
    ("STROBE 2007", "15", "benh_chung"): _g(("ket_qua",), "Báo cáo số người ở từng mức phơi nhiễm, hoặc chỉ số tóm tắt "
                                                          "của phơi nhiễm, ở nhóm ca và nhóm chứng.",
                                            (_y("phơi nhiễm được nêu ở phần Kết quả", r"phơi nhiễm|kiểu gen|\balen\b"),
                                             _y("số theo mức phơi nhiễm ở nhóm ca và nhóm chứng",
                                                f"{HANG_HAI_NHOM_CO_SO}|{CAU_HAI_NHOM_CO_SO}", so_lieu=True))),
    # 10/12/2026 (YC-06, ngẫu nhiên Mendel hai mẫu trên thống kê tóm tắt): «summary measures» của STROBE 15 là liên quan
    # SNP–kết cục của từng biến công cụ (STROBE-MR 11a) — không có ca/tỷ lệ người; phải kèm SỐ ngay sau cụm
    ("STROBE 2007", "15", "cat_ngang"): _g(("ket_qua",), "Báo cáo số ca, tỷ lệ hoặc số đo tóm tắt của kết cục.",
                                           (_y("số ca, tỷ lệ hoặc số đo tóm tắt của kết cục", KET_CUC_CAT_NGANG),)),
    ("STROBE 2007", "16a"): _g(("ket_qua",), "Trình bày ước lượng thô và hiệu chỉnh kèm KTC; nêu biến đã hiệu "
                                              "chỉnh.",
                               (_y("ước lượng thô", UOC_LUONG_THO),
                                _y("ước lượng hiệu chỉnh", UOC_LUONG_HIEU_CHINH),
                                _y("khoảng tin cậy", r"KTC|khoảng tin cậy|\bCI\b"),
                                # bảng «Mô hình đa biến» liệt kê từng biến của mô hình (bộ sinh G7) — biến hiệu chỉnh
                                # nêu theo hàng bảng
                                _y("biến được hiệu chỉnh", BIEN_HIEU_CHINH)),
                               K.MUC_TIEU_PHAN_TICH, "có mục tiêu phân tích liên quan"),
    ("STROBE 2007", "16b"): _g(("ket_qua", "phuong_phap"), "Báo cáo ranh giới nhóm khi phân nhóm biến liên tục.",
                               (_y("ranh giới nhóm", RANH_GIOI_NHOM),), PHAN_NHOM_LIEN_TUC,
                               "có phân nhóm biến liên tục"),
    ("STROBE 2007", "16c"): _g(("ket_qua", "ban_luan"), "Cân nhắc chuyển nguy cơ tương đối thành nguy cơ tuyệt đối.",
                               # 25/12/2026: chỉ xét số đo tương đối trong kết quả của chính bài, không xét tỷ số giả
                               # định ở phần cỡ mẫu («với RR = 1,667» của thử nghiệm một nhánh có kết cục là tỷ lệ)
                               # 26/12/2026: bản giải thích STROBE (PMID 17941715) nêu số ca thêm mỗi đơn vị thời
                               # gian dùng là số đo tuyệt đối ⇒ chênh lệch tỷ suất kèm số là đạt
                               (_y("nguy cơ tuyệt đối", NGUY_CO_TUYET_DOI + r"|(?:chênh lệch|hiệu số) tỷ suất"
                                                                            r"[^.\n]{0,90}\d"),),
                               "@ket_qua:" + DO_LUONG_TUONG_DOI,
                               "có báo cáo số đo tương đối (OR/PR/RR/HR)", chan=False, ly_do_khong_chan=_CONSIDER),
    ("STROBE 2007", "17"): _g(("ket_qua",), "Báo cáo các phân tích khác đã làm (nhóm nhỏ, tương tác, độ nhạy).",
                              (_y("kết quả phân tích khác", PHAN_TICH_KHAC),), PHAN_TICH_KHAC,
                              "có phân tích nhóm nhỏ/tương tác/độ nhạy"),
    ("STROBE 2007", "18"): _g(("ban_luan",), "Tóm tắt kết quả chính theo mục tiêu nghiên cứu.",
                              # «Tỷ lệ … là 45%» mở đầu mỗi tiểu mục bàn luận theo mục tiêu (cách viết của bản thảo
                              # BTM) cũng là tóm tắt kết quả chính
                              (_y("kết quả chính", r"mục tiêu|phát hiện chính|kết quả chính|"
                                                   r"nghiên cứu (này )?(cho thấy|ghi nhận)|chúng tôi (thấy|ghi nhận)|"
                                                   r"trong nghiên cứu (này|của chúng tôi)|key (results|findings)|"
                                                   r"(tỷ lệ|trung bình|trung vị|\bPR\b|\bOR\b|\bHR\b|\bRR\b)"
                                                   r"[^.\n]{0,100}\b(là|đạt|chiếm|bằng)\s*\d"),)),
    ("STROBE 2007", "20"): _g(("ban_luan", "ket_luan"), "Diễn giải thận trọng: xét mục tiêu, hạn chế, đa phân tích, "
                                                         "đối chiếu nghiên cứu tương tự.",
                              (_y("đối chiếu nghiên cứu tương tự (có trích dẫn)", SO_SANH_Y_VAN),)),
    ("STROBE 2007", "20", "cat_ngang"): _g(("ban_luan", "ket_luan"),
                                           "Diễn giải thận trọng: đối chiếu nghiên cứu tương tự; thiết kế cắt ngang "
                                           "không cho suy nhân quả — nêu rõ giới hạn và không khẳng định nhân quả.",
                                           (_y("đối chiếu nghiên cứu tương tự (có trích dẫn)", SO_SANH_Y_VAN),
                                            _y("nêu giới hạn suy nhân quả của thiết kế cắt ngang", GIOI_HAN_NHAN_QUA,
                                               khi=K.MUC_TIEU_PHAN_TICH),
                                            _y("không khẳng định nhân quả từ dữ liệu cắt ngang", CAU_NHAN_QUA,
                                               cam=True))),
    ("STROBE 2007", "21"): _g(("ban_luan",), "Bàn phạm vi suy rộng (giá trị ngoại) của kết quả.",
                              (_y("suy rộng/giá trị ngoại", TC.SUY_RONG + r"|chỉ (đại diện|phản ánh|áp dụng)|"
                                                            r"không (đại diện|thể suy rộng)|"
                                                            r"generali[sz]ab"),)),
    ("STROBE 2007", "22"): _g(("cuoi", "phuong_phap"), "Nêu nguồn kinh phí và vai trò của đơn vị tài trợ.",
                              (_y("nguồn kinh phí", NGUON_KINH_PHI_BT), _y("vai trò của đơn vị tài trợ",
                                                                            VAI_TRO_TAI_TRO_BT)), cung_doan=True),
    # ───── RECORD 2015 ─────
    ("RECORD 2015", "1.1"): _g(("tieu_de", "tom_tat"), "Tiêu đề/tóm tắt nêu loại dữ liệu; nêu tên cơ sở dữ liệu khi "
                                                        "có tên (RECORD: «when possible»).",
                               (_y("loại dữ liệu thường quy", r"hồ sơ (bệnh án )?(điện tử|có sẵn)|bệnh án điện tử|"
                                                              r"dữ liệu (y tế )?(thu thập )?thường quy|cơ sở dữ liệu|"
                                                              r"electronic (health|medical) records?|registry|"
                                                              r"routinely collected|\bHIS\b|claims"),
                                _y("tên cơ sở dữ liệu", r"eHospital|\bHIS\b|VNPT|FPT\.eHospital|OneHealth",
                                   khi=r"eHospital|VNPT[- ]HIS|FPT\.eHospital|OneHealth"))),
    ("RECORD 2015", "1.2"): _g(("tieu_de", "tom_tat"), "Tiêu đề/tóm tắt nêu vùng địa lý và khung thời gian.",
                               (_y("vùng địa lý/cơ sở", r"Việt Nam|Vietnam|Thành phố|tỉnh|Hà Nội|Hồ Chí Minh|"
                                                        r"Bệnh viện|Hospital|Trung tâm|Khoa"),
                                _y("khung thời gian", r"\b(19|20)\d{2}\b"))),
    ("RECORD 2015", "1.3"): _g(("tieu_de", "tom_tat"), "Tiêu đề/tóm tắt nêu việc liên kết cơ sở dữ liệu.",
                               (_y("liên kết dữ liệu", K.LIEN_KET + r"|linked"),), K.LIEN_KET,
                               "có liên kết cơ sở dữ liệu"),
    # 22/11/2026: «Chủ nhiệm truy cập eHospital …» (BTM) nói AI truy cập — đúng ý RECORD 12.1; mẫu K17 chỉ nhận «quyền/
    # được cấp phép truy cập»
    ("RECORD 2015", "12.1"): _g(("phuong_phap", "cuoi"), "Nêu mức độ nhóm nghiên cứu được truy cập cơ sở dữ liệu dùng "
                                                          "để tạo quần thể.",
                                (_y("quyền/người truy cập dữ liệu", r"(quyền|được (cấp|phép)) truy cập|truy xuất|"
                                                                    r"người trích xuất|phân quyền|(chủ nhiệm|nghiên "
                                                                    r"cứu viên|nhóm nghiên cứu|tác giả|người trích)"
                                                                    r"[^.;]{0,40}(truy cập|truy xuất)|access(ed)? "
                                                                    r"(to )?the (database|records)"),)),
    # Quyết định chia sẻ dữ liệu là của chủ nhiệm/Hội đồng — bản nháp chưa có thì «chưa đo», chế độ nộp bắt buộc.
    ("RECORD 2015", "22.1"): _g(("cuoi", "phuong_phap"), "Nêu cách tiếp cận đề cương, dữ liệu thô hoặc mã phân tích.",
                                (_y("tài liệu được chia sẻ", r"đề cương|mã (phân tích|lập trình|lệnh|R)|script|"
                                                             r"dữ liệu (gốc|thô|giả danh|đã khử định danh)|bộ dữ liệu|"
                                                             r"(không|chưa) chia sẻ", so_lieu=True),
                                 # «quyền truy cập cơ sở dữ liệu của nhóm nghiên cứu» là mục 12.1, không phải cách
                                 # người đọc lấy đề cương hay mã phân tích
                                 _y("cách tiếp cận", r"cung cấp|chia sẻ|công bố|theo yêu cầu|đặt (tại|trên|ở)|"
                                                     r"lưu (trữ )?(tại|trên|ở|cùng)|truy cập (được|tại|qua)",
                                    so_lieu=True)), cung_doan=True),
    # ───── Việt Nam ─────
    ("Việt Nam", "TT43-HĐĐ"): _g(("phuong_phap", "cuoi"), "Nêu Hội đồng Đạo đức đã chấp thuận kèm số quyết định.",
                                 (_y("chấp thuận của Hội đồng", r"(chấp thuận|thông qua|phê duyệt) của Hội đồng|"
                                                                r"Hội đồng (Đạo đức|đạo đức|Y đức|y đức).{0,120}"
                                                                r"(chấp thuận|thông qua|phê duyệt)|ethics committee|"
                                                                r"(IRB|Institutional Review Board)"),
                                  _y("số quyết định chấp thuận", SO_QD_HOI_DONG, so_lieu=True)), cung_doan=True),
    ("Việt Nam", "TT43-Đ7.1b"): _g(("phuong_phap", "cuoi"), "Miễn đồng thuận: nêu quyết định miễn và lý do (nguy cơ"
                                                             " tối thiểu, hồi cứu, không khả thi lấy đồng thuận).",
                                   (_y("quyết định miễn đồng thuận", K.MIEN_DONG_THUAN + r"|waiv", so_lieu=True),
                                    _y("lý do miễn", r"nguy cơ tối thiểu|không (khả thi|thể liên hệ|tiếp xúc)|"
                                                     r"(dữ liệu|hồ sơ) (sẵn có|có sẵn|hồi cứu)|hồi cứu|retrospective")),
                                   K.MIEN_DONG_THUAN, "được miễn đồng thuận"),
    ("Việt Nam", "TT43-ĐỒNG-THUẬN"): _g(("phuong_phap", "cuoi"), "Không miễn: nêu người tham gia được giải thích và "
                                                                  "đồng ý (ký phiếu đồng ý) trước khi tham gia.",
                                        (_y("đồng ý tham gia", r"(ký|đồng ý|đồng thuận|tự nguyện)[^.]{0,80}"
                                                               r"(tham gia|phiếu)|phiếu (đồng ý|đồng thuận|tình "
                                                               r"nguyện)|informed consent", so_lieu=True),),
                                        "!" + K.MIEN_DONG_THUAN, "không được miễn đồng thuận"),
    ("Việt Nam", "TT43-Đ16.6"): _g((), "Thẩm định rút gọn — thủ tục của hồ sơ đề cương, không là mục báo cáo bài báo.",
                                   (), chi_de_cuong=True),
    ("Việt Nam", "DLCN"): _g(("phuong_phap", "cuoi"), "Nêu biện pháp bảo vệ dữ liệu cá nhân (khử định danh/mã hoá, bảo "
                                                       "mật).",
                             (_y("khử định danh/mã hoá/bảo mật", TC.BAO_MAT + r"|giả danh|de-identif|anonymi"),)),
    # ───── COSMIN 2021 ─────
    # bộ câu hỏi «tự xây dựng, dùng lần đầu» đã nêu hiện trạng hiểu biết: chưa có bằng chứng đặc tính đo lường
    ("COSMIN 2021", "I4"): _g(("gioi_thieu", "phuong_phap"), "Tóm lược hiểu biết về đặc tính đo lường của phiên bản "
                                                              "(hoặc nêu công cụ mới, chưa có bằng chứng) và lý do.",
                              (_y("đặc tính đo lường đã biết", r"độ (tin cậy|giá trị)|Cronbach|đã (được )?kiểm định|"
                                                               r"chưa (được )?kiểm định|dùng lần đầu|tự xây dựng|"
                                                               r"phát triển mới|newly developed"),)),
    # ───── TREND 2004 ─────
    # 06/12/2026 (CI #534): TREND 5 «Specific objectives and hypotheses» — bài báo nêu mục tiêu bằng câu văn xuôi cuối
    # Giới thiệu (như STROBE 3); giả thuyết vẫn BẮT BUỘC như bảng gốc (khác STROBE 3 chỉ đòi khi có mục tiêu phân tích)
    ("TREND 2004", "5"): _g(("gioi_thieu", "tom_tat", "phuong_phap"), "Nêu mục tiêu cụ thể và giả thuyết.",
                            (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE_BT),
                             _y("giả thuyết", r"giả thuyết|\bH[0₀1₁]\b|hypothes"))),
    # 06/12/2026: ba mục «chỉ áp khi viết bài báo» (bảng đề cương không có yếu tố) từng ra «chưa đo» trên mọi bản thảo
    # TREND — tiêu chí theo đúng các gạch đầu dòng của Bảng 1 bản gốc (Des Jarlais 2004, PMC1448256). Mục 1: «how units
    # were allocated to interventions» + «target population or study sample» (tóm tắt có cấu trúc chỉ là khuyến nghị —
    # đã chấm ở STROBE 1b). Câu «không phân bổ — …» của thiết kế một nhóm vẫn là thông tin phân bổ.
    ("TREND 2004", "1"): _g(("tieu_de", "tom_tat"), "Tiêu đề hoặc tóm tắt nêu cách phân bổ đơn vị vào can thiệp và "
                                                     "quần thể đích hoặc mẫu nghiên cứu.",
                            (_y("cách phân bổ đơn vị vào can thiệp", TREND_PHAN_BO),
                             # yếu tố thường, không phải nhãn cấu trúc: nhãn «Participants:» chỉ là bằng chứng khi
                             # có nội dung theo sau (`chi_o_nhan`)
                             _y("quần thể đích hoặc mẫu nghiên cứu", r"Participants|Population|Đối tượng|Quần thể"))),
    # Mục 20: bốn gạch đầu dòng — diễn giải xét giả thuyết, nguồn sai lệch, độ chính xác, đa phân tích, hạn chế; cơ chế
    # can thiệp (con đường nhân quả) hoặc giải thích khác; thành công, rào cản và mức trung thành khi triển khai; hàm ý
    # cho nghiên cứu, chương trình hoặc chính sách
    ("TREND 2004", "20"): _g(("ban_luan", "ket_luan"),
                             "Diễn giải xét giả thuyết, nguồn sai lệch và hạn chế; bàn cơ chế can thiệp hoặc giải "
                             "thích khác; bàn thành công, rào cản và mức trung thành khi triển khai; nêu hàm ý cho "
                             "nghiên cứu, chương trình hoặc chính sách.",
                             (_y("diễn giải xét giả thuyết", r"giả thuyết|hypothes"),
                              _y("nguồn sai lệch hoặc hạn chế", r"sai lệch|hạn chế|gây nhiễu|\bbias|limitation"),
                              _y("cơ chế can thiệp hoặc giải thích khác", TREND_CO_CHE),
                              _y("thành công, rào cản, mức trung thành khi triển khai", TREND_TRIEN_KHAI),
                              _y("hàm ý nghiên cứu, chương trình hoặc chính sách", TREND_HAM_Y))),
    # Mục 22: «in the context of current evidence and current theory» — cả HAI vế
    ("TREND 2004", "22"): _g(("ban_luan", "ket_luan"),
                             "Diễn giải chung của kết quả trong bối cảnh chứng cứ hiện có và lý thuyết hiện hành.",
                             (_y("đối chiếu chứng cứ hiện có (có trích dẫn)", SO_SANH_Y_VAN),
                              _y("đặt trong lý thuyết hoặc logic chương trình", TREND_LY_THUYET))),
    # ───── mục «chỉ áp khi viết bài báo» của 9 chuẩn (06/12/2026) — nguồn ghi ở khối hằng `DO_CHINH_XAC_CD`… ─────
    # STARD 2015 mục 1: «Identification as a study of diagnostic accuracy using at least one measure of accuracy»
    ("STARD 2015", "1"): _g(("tieu_de", "tom_tat"), "Tiêu đề hoặc tóm tắt nêu đây là nghiên cứu độ chính xác chẩn "
                                                     "đoán, dùng ít nhất một thước đo độ chính xác.",
                            (_y("nêu là nghiên cứu độ chính xác chẩn đoán", DO_CHINH_XAC_CD),
                             _y("ít nhất một thước đo độ chính xác", THUOC_DO_CHINH_XAC))),
    # mục 2: «Structured summary of study design, methods, results, and conclusions»
    ("STARD 2015", "2"): _g(("tom_tat",), "Tóm tắt có cấu trúc: thiết kế, phương pháp, kết quả (kèm ước lượng độ chính "
                                          "xác), kết luận.",
                            (_y("thiết kế nghiên cứu", r"thiết kế|tiến cứu|hồi cứu|cắt ngang|thuần tập|design|"
                                                       r"prospective|retrospective|cross-sectional"),
                             _y("phần phương pháp", NHAN_PP, nhan=True), _y("phần kết quả", NHAN_KQ, nhan=True),
                             _y("ước lượng độ chính xác có số", r"(" + THUOC_DO_CHINH_XAC + r")[^.\n]{0,40}\d",
                                so_lieu=True),
                             _y("phần kết luận", NHAN_KL, nhan=True))),
    # TRIPOD+AI 2024 mục 1 (Title): xây dựng/đánh giá hiệu năng mô hình dự báo đa biến, quần thể đích, kết cục dự báo
    ("TRIPOD+AI 2024", "1"): _g(("tieu_de",), "Tiêu đề nêu xây dựng hoặc đánh giá hiệu năng mô hình dự báo đa biến, "
                                              "quần thể đích và kết cục được dự báo.",
                                (_y("xây dựng/đánh giá mô hình dự báo", TC._cung_cau(XAY_DUNG_DANH_GIA, MO_HINH_DU_BAO,
                                                                                      80)),
                                 _y("quần thể đích", QUAN_THE_TIEU_DE), _y("kết cục được dự báo", KET_CUC_DU_BAO))),
    # mục 2: «See TRIPOD+AI for Abstracts» — Bảng 3 bài gốc, mục T2–T13 (T1 là tiêu đề, đã chấm ở mục 1); T7 và T10 chỉ
    # áp cho nghiên cứu XÂY DỰNG mô hình (dấu † của bảng)
    ("TRIPOD+AI 2024", "2"): _g(("tom_tat",), "Tóm tắt theo TRIPOD+AI for Abstracts: bối cảnh và lý do, mục tiêu (xây "
                                              "dựng/đánh giá), nguồn dữ liệu, tiêu chí chọn và nơi thu thập, kết cục "
                                              "dự báo, loại mô hình và kiểm định nội (khi xây dựng), thước đo hiệu "
                                              "năng, số người và số biến cố, yếu tố dự báo của mô hình cuối (khi xây "
                                              "dựng), hiệu năng kèm KTC, diễn giải chung, nơi và số đăng ký.",
                                (_y("bối cảnh và lý do (T2)", r"bối cảnh|đặt vấn đề|lý do|background|context|"
                                                              r"rationale"),
                                 _y("mục tiêu xây dựng/đánh giá (T3)", TC._cung_cau(r"mục tiêu|nhằm|\bObjectives?\b|"
                                                                                    r"\baims?\b", XAY_DUNG_DANH_GIA,
                                                                                    160)),
                                 _y("nguồn dữ liệu (T4)", r"nguồn (dữ liệu|số liệu)|dữ liệu (từ|của|thu thập)|hồ sơ|"
                                                          r"thuần tập|sổ (đăng ký|theo dõi)|registry|cohort|data from|"
                                                          r"source of data"),
                                 _y("tiêu chí chọn (T5)", TIEU_CHUAN_CHON_BT + r"|đủ điều kiện|eligib"),
                                 _y("nơi thu thập (T5)", r"bệnh viện|phòng khám|trung tâm|cơ sở|hospital|clinic|"
                                                         r"setting"),
                                 _y("kết cục được dự báo (T6)", r"kết cục|outcome|biến cố|tử vong|nguy cơ"),
                                 _y("loại mô hình và kiểm định nội (T7†)", TC._cung_cau(
                                     r"hồi quy|học máy|rừng ngẫu nhiên|regression|machine learning|random forest|"
                                     r"XGBoost|LASSO|mạng nơ-?ron", r"kiểm định (nội|chéo)|bootstrap|cross-?validation|"
                                                                    r"internal validation", 300),
                                    khi=r"xây dựng|phát triển|develop"),
                                 _y("thước đo hiệu năng (T8)", r"phân biệt|hiệu chuẩn|\bAUC\b|chỉ số C|C-statistic|"
                                                               r"calibration|discrimination|Brier|lợi ích (lâm sàng|"
                                                               r"ròng)|decision curve"),
                                 _y("số người và số biến cố (T9)", TC._cung_cau(r"\d[\d.,]*\s*(người|bệnh nhân|"
                                                                                r"participants|patients)",
                                                                                r"\d[\d.,]*\s*(\(\d[\d,.]*\s*%\)\s*)?"
                                                                                r"(biến cố|ca|trường hợp|events?)|"
                                                                                r"\d[\d.,]*\s*%", 160), so_lieu=True),
                                 _y("yếu tố dự báo của mô hình cuối (T10†)", r"yếu tố dự báo|biến dự báo|predictors?|"
                                                                             r"mô hình cuối[^.\n]{0,80}(gồm|có)",
                                    khi=r"xây dựng|phát triển|develop"),
                                 _y("hiệu năng kèm KTC (T11)", TC._cung_cau(r"\bAUC\b|chỉ số C|C-statistic|hiệu chuẩn|"
                                                                            r"độ dốc|slope|Brier",
                                                                            KTC_CO_SO_BT, 120), so_lieu=True),
                                 _y("diễn giải chung (T12)", NHAN_KL + r"|Diễn giải|Interpretation", nhan=True),
                                 _y("nơi và số đăng ký (T13)", r"đăng ký|registration|registered|registry|repository|"
                                                               r"kho lưu trữ"))),
    # COREQ 2007 mục 30–32 (lĩnh vực 3 «Reporting»): dữ liệu nhất quán với phát hiện; chủ đề chính rõ; trường hợp khác
    # biệt/chủ đề phụ
    ("COREQ 2007", "30"): _g(("ket_qua",), "Dữ liệu trình bày nhất quán với phát hiện: mỗi chủ đề có trích lời người "
                                           "tham gia (kèm mã) minh hoạ trong cùng đoạn.",
                             (_y("chủ đề được trình bày", CHU_DE_CHINH + r"|chủ đề|theme"),
                              _y("trích lời người tham gia kèm mã", TRICH_LOI_MA)), cung_doan=True),
    ("COREQ 2007", "31"): _g(("ket_qua",), "Chủ đề chính được trình bày rõ trong phần kết quả.",
                             (_y("chủ đề chính", CHU_DE_CHINH),)),
    ("COREQ 2007", "32"): _g(("ket_qua", "ban_luan"), "Mô tả trường hợp khác biệt hoặc bàn chủ đề phụ.",
                             (_y("trường hợp khác biệt hoặc chủ đề phụ", CHU_DE_PHU),)),
    # SRQR 2014 S1: «Concise description of the nature and topic of the study. Identifying the study as qualitative or
    # indicating the approach … or data collection methods … is recommended» — phần nêu định tính chỉ là khuyến nghị
    ("SRQR 2014", "S1"): _g(("tieu_de",), "Tiêu đề nêu bản chất và chủ đề nghiên cứu; nên nêu là nghiên cứu định tính "
                                          "hoặc cách tiếp cận/phương pháp thu thập.",
                            (_y("nêu định tính hoặc cách tiếp cận/phương pháp thu thập", DINH_TINH_TD),),
                            chan=False, ly_do_khong_chan="SRQR S1 ghi «is recommended» — khuyến nghị, không bắt buộc: "
                                                         "thiếu chỉ cảnh báo"),
    # S2: «Summary of key elements … using the abstract format of the intended publication; typically includes
    # background, purpose, methods, results, and conclusions»
    ("SRQR 2014", "S2"): _g(("tom_tat",), "Tóm tắt nêu các yếu tố then chốt theo khuôn tóm tắt: mục đích, phương pháp, "
                                          "kết quả, kết luận.",
                            (_y("mục đích", r"mục (tiêu|đích)|nhằm|\bObjectives?\b|\baims?\b|\bpurpose\b"),
                             _y("phần phương pháp", NHAN_PP, nhan=True), _y("phần kết quả", NHAN_KQ, nhan=True),
                             _y("phần kết luận", NHAN_KL, nhan=True))),
    # SQUIRE 2.0 (Ogrinc 2016, nguyên văn `CBC.SQUIRE_2_0_ITEMS`)
    ("SQUIRE 2.0", "1"): _g(("tieu_de",), "Tiêu đề nêu bài báo về một sáng kiến cải tiến chăm sóc y tế.",
                            (_y("sáng kiến cải tiến chăm sóc", CAI_TIEN_TD),)),
    ("SQUIRE 2.0", "2a"): _g(("tom_tat",), "Tóm tắt đủ thông tin cho tra cứu và lập chỉ mục (thuật ngữ cải tiến, từ "
                                           "khoá).",
                             (_y("thuật ngữ cải tiến chăm sóc", CAI_TIEN_TD), _y("từ khoá", TU_KHOA_BT, nhan=True))),
    ("SQUIRE 2.0", "2b"): _g(("tom_tat",), "Tóm tắt toàn bộ thông tin then chốt (bối cảnh, vấn đề tại chỗ, phương "
                                           "pháp, can thiệp, kết quả, kết luận).",
                             (_y("phần phương pháp", NHAN_PP, nhan=True), _y("can thiệp", r"can thiệp|intervention"),
                              _y("phần kết quả", NHAN_KQ, nhan=True), _y("phần kết luận", NHAN_KL, nhan=True))),
    # 16/12/2026 (lượt trọn vòng `cohort_cai_tien_chat_luong` 1): mục 6 «Purpose of the project and of this report» —
    # tiêu chí đề cương đòi DÒNG LIỆT KÊ mục tiêu (`TC.MUC_TIEU_CU_THE`); bài báo nêu mục đích bằng câu văn xuôi cuối
    # Giới thiệu, cùng lẽ STROBE 3 và TREND 5 (`MUC_TIEU_CU_THE_BT`)
    ("SQUIRE 2.0", "6"): _g(("gioi_thieu", "tom_tat"), "Nêu mục đích của dự án và của bài báo.",
                            (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE_BT),)),
    ("SQUIRE 2.0", "13c"): _g(("ket_qua",), "Báo cáo yếu tố bối cảnh tương tác với can thiệp.",
                              (_y("yếu tố bối cảnh tương tác với can thiệp", TC._cung_cau(BOI_CANH_QI, TUONG_TAC_BC,
                                                                                         160)),)),
    ("SQUIRE 2.0", "13d"): _g(("ket_qua",), "Báo cáo liên quan quan sát được giữa kết cục, can thiệp và yếu tố bối "
                                            "cảnh.",
                              (_y("liên quan kết cục–can thiệp–bối cảnh", TC._cung_cau(
                                  r"liên quan|mối liên hệ|tương quan|association",
                                  r"kết cục|can thiệp|bối cảnh|outcome|intervention|context", 160)),)),
    ("SQUIRE 2.0", "14a"): _g(("ban_luan",), "Phát hiện chính, kèm liên hệ với lý do thực hiện và mục tiêu cụ thể.",
                              (_y("phát hiện chính", r"phát hiện chính|kết quả chính|key findings?|main findings?"),
                               _y("liên hệ lý do/mục tiêu", r"mục tiêu|lý do|cơ sở|rationale|aims?"))),
    ("SQUIRE 2.0", "14b"): _g(("ban_luan",), "Điểm mạnh của dự án.",
                              (_y("điểm mạnh", r"điểm mạnh|ưu điểm|strengths?"),)),
    ("SQUIRE 2.0", "15a"): _g(("ban_luan",), "Bản chất liên quan giữa can thiệp và kết cục.",
                              (_y("liên quan can thiệp–kết cục", TC._cung_cau(r"can thiệp|intervention",
                                                                             r"kết cục|cải thiện|thay đổi|outcome",
                                                                             160)),)),
    ("SQUIRE 2.0", "15c"): _g(("ban_luan",), "Tác động của dự án lên con người và hệ thống.",
                              (_y("tác động lên con người và hệ thống", TC._cung_cau(
                                  r"tác động|ảnh hưởng|impact", r"người bệnh|nhân viên|nhân lực|hệ thống|tổ chức|quy "
                                                                r"trình|staff|patients|system", 120)),)),
    ("SQUIRE 2.0", "15d"): _g(("ban_luan",), "Lý do khác biệt giữa kết cục quan sát và dự kiến, kể cả ảnh hưởng của "
                                             "bối cảnh.",
                              (_y("khác biệt so với dự kiến", TC._cung_cau(
                                  r"khác (biệt|với)|không (như|đạt)|thấp hơn|cao hơn|differ",
                                  r"kỳ vọng|dự kiến|mong đợi|anticipated|expected", 120)),
                               _y("ảnh hưởng của bối cảnh", BOI_CANH_QI))),
    ("SQUIRE 2.0", "17a"): _g(("ban_luan", "ket_luan"), "Tính hữu ích của công trình.",
                              (_y("tính hữu ích", r"hữu ích|giá trị (thực tiễn|của)|ý nghĩa thực tiễn|useful"),)),
    ("SQUIRE 2.0", "17c"): _g(("ban_luan", "ket_luan"), "Khả năng lan rộng sang bối cảnh khác.",
                              (_y("khả năng lan rộng", r"nhân rộng|lan rộng|mở rộng (sang|ra)|áp dụng (cho|tại|ở) "
                                                       r"[^.\n]{0,40}khác|spread|scal(e|ing) up|transferab"),)),
    ("SQUIRE 2.0", "17d"): _g(("ban_luan", "ket_luan"), "Hàm ý cho thực hành và cho nghiên cứu tiếp trong lĩnh vực.",
                              (_y("hàm ý cho thực hành", r"hàm ý|ý nghĩa (cho|đối với) (thực hành|lâm sàng)|"
                                                         r"implications?"),
                               _y("nghiên cứu tiếp", r"nghiên cứu (tiếp|thêm|sau|trong tương lai)|further (study|"
                                                     r"research)"))),
    ("SQUIRE 2.0", "17e"): _g(("ban_luan", "ket_luan"), "Bước tiếp theo được đề xuất.",
                              (_y("bước tiếp theo", r"bước (tiếp theo|kế tiếp)|giai đoạn tiếp|next steps?"),)),
    # StaRI 2017 (Pinnock 2017, PMID 28264797): mục 1, 2, 21 chỉ có ở bài báo (K17 «bao_cao»); mục 5 — tiêu chí đề
    # cương đòi DÒNG LIỆT KÊ mục tiêu, bài báo nêu bằng câu văn xuôi cuối Giới thiệu (cùng lẽ SQUIRE 6)
    ("StaRI 2017", "1"): _g(("tieu_de",), "Tiêu đề nêu đây là nghiên cứu triển khai và phương pháp đánh giá.",
                            (_y("nghiên cứu triển khai", TRIEN_KHAI_TD),
                             _y("phương pháp đánh giá", r"chuỗi thời gian|thuần tập|thử nghiệm|trước[\s–-]*sau|hỗn "
                                                        r"hợp|cắt ngang|time series|cohort|trial"))),
    ("StaRI 2017", "2"): _g(("tom_tat",), "Tóm tắt nêu nghiên cứu triển khai, chiến lược triển khai, can thiệp được "
                                          "triển khai, kết cục chính.",
                            (_y("nghiên cứu triển khai", TRIEN_KHAI_TD), _y("chiến lược triển khai", CHIEN_LUOC_TK_BT),
                             _y("phần phương pháp", NHAN_PP, nhan=True), _y("phần kết quả", NHAN_KQ, nhan=True),
                             _y("phần kết luận", NHAN_KL, nhan=True))),
    ("StaRI 2017", "5"): _g(("gioi_thieu", "tom_tat"), "Nêu mục tiêu, phân biệt mục tiêu triển khai với mục tiêu về "
                                                       "can thiệp.",
                            (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE_BT),
                             _y("mục tiêu triển khai", r"mục tiêu triển khai|implementation (objective|aim)"))),
    # 24/12/2026: mục 18 từng đạt với bất kỳ dòng nào có chữ «kết cục»; StaRI đòi tỷ lệ được tiếp cận của chiến lược
    ("StaRI 2017", "18"): _g(("ket_qua",), "Báo cáo kết cục của chiến lược triển khai (có số) và của can thiệp.",
                             (_y("kết cục triển khai có số",
                                 r"(triển khai|tiếp nhận|bao phủ|chấp nhận|áp dụng)[^\n]{0,320}?\d[\d,]*\s*%",
                                 so_lieu=True),
                              _y("kết cục của can thiệp", r"kết cục|kiểm soát"))),
    ("StaRI 2017", "21"): _g(("ket_qua",), "Báo cáo tính đại diện và kết cục của nhóm nhỏ, kể cả nhóm tuyển cho nhiệm "
                                           "vụ bổ sung (hoặc nêu không có).",
                             (_y("nhóm nhỏ/tính đại diện", r"nhóm (nhỏ|phụ)|đại diện|nhiệm vụ (nghiên cứu )?bổ sung|"
                                                            r"nghiên cứu lồng|subgroup|representativ"),)),
    # ACCORD 2024 (Gattrell 2024, PMID 38261576): T1 chấm tiêu đề bài báo; R1, R2, R5, D2 chỉ biết sau khi các vòng
    # kết thúc (K17 «bao_cao» hoặc kế hoạch tiến độ) — bài báo in lời khai tác giả theo `bao_cao_tac_gia` của sổ biến
    # thể (`run_g7_auto._khoi_delphi_g7`)
    ("ACCORD 2024", "T1"): _g(("tieu_de",), "Tiêu đề nêu đây là nghiên cứu đồng thuận và phương pháp đồng thuận.",
                              (_y("phương pháp đồng thuận", DONG_THUAN_TD),)),
    ("ACCORD 2024", "R1"): _g(("ket_qua",), "Nêu thời gian thực hiện: ngày bắt đầu và thời gian của từng vòng.",
                              (_y("thời gian từng vòng", r"vòng[^.\n]{0,80}(tuần|tháng|ngày)|(tuần|tháng|ngày)[^.\n]"
                                                         r"{0,80}vòng"),)),
    ("ACCORD 2024", "R2"): _g(("ket_qua", "phuong_phap"), "Giải thích mọi sai khác so với đề cương và lý do (hoặc nêu "
                                                          "không có).",
                              (_y("sai khác so với đề cương", r"(thay đổi|sai khác|khác) so với đề cương|đúng (theo )?"
                                                              r"đề cương|không (có )?(thay đổi|sai khác)|deviation"),)),
    ("ACCORD 2024", "R5"): _g(("ket_qua",), "Liệt kê mục được sửa, gộp hoặc bỏ trong quá trình đồng thuận, lý do và "
                                            "vòng xảy ra (hoặc nêu không có).",
                              (_y("mục sửa/bỏ", r"(sửa|gộp|bỏ|loại|thêm)[^.\n]{0,80}mục|mục[^.\n]{0,80}(sửa|gộp|bỏ|"
                                                r"thêm)|không (có )?mục nào"),)),
    ("ACCORD 2024", "D2"): _g(("ban_luan",), "Bàn sự phù hợp của khuyến nghị với y văn sẵn có và lý do nếu khác.",
                              (_y("đối chiếu y văn", r"y văn|hướng dẫn|khuyến cáo|guideline|literature"),)),
    # TARGET 2025 (Cashin 2025, PMID 40903028/40899949): mục 1a–c (tóm tắt), 10 (theo dõi thực tế), 15 (diễn giải) chỉ
    # có ở bài báo (K17 «bao_cao»)
    ("TARGET 2025", "1a"): _g(("tom_tat",), "Tóm tắt nêu đây là mô phỏng thử nghiệm đích bằng dữ liệu quan sát và "
                                            "tóm tắt thử nghiệm đích.",
                              (_y("mô phỏng thử nghiệm đích", TTE_BT), _y("dữ liệu quan sát", DL_QUAN_SAT_BT))),
    ("TARGET 2025", "1b"): _g(("tom_tat",), "Tóm tắt nêu nguồn dữ liệu dùng để mô phỏng.",
                              (_y("nguồn dữ liệu", r"hồ sơ (bệnh án )?điện tử|dữ liệu thường quy|sổ đăng ký|nguồn dữ "
                                                   r"liệu|cơ sở dữ liệu"),)),
    ("TARGET 2025", "1c"): _g(("tom_tat",), "Tóm tắt nêu giả định chính, phương pháp thống kê, kết quả và kết luận.",
                              (_y("giả định chính", r"giả định|nhiễu không đo|hoán đổi|gây nhiễu"),
                               _y("phương pháp thống kê", r"trọng số|IPTW|điểm xu hướng|hồi quy"),
                               _y("phần kết quả", NHAN_KQ, nhan=True), _y("phần kết luận", NHAN_KL, nhan=True))),
    # 24/12/2026: mục 10 từng đạt với câu «chủ yếu do mất dấu, tỷ lệ tương tự giữa hai nhóm», không con số nào
    ("TARGET 2025", "10"): _g(("ket_qua",), "Báo cáo thời gian theo dõi và số người kết thúc theo dõi theo từng lý do "
                                            "ở từng chiến lược.",
                              (_y("thời gian theo dõi có số", r"theo dõi[^\n]{0,160}\d[\d,]*\s*(tháng|năm|tuần|ngày)",
                                  so_lieu=True),
                               _y("số người kết thúc theo dõi theo lý do", rf"(?:{_SO_THEO_LY_DO}[^\n]*?){{2}}",
                                  so_lieu=True))),
    ("TARGET 2025", "11"): _g(("ket_qua",), "Báo cáo tần suất dữ liệu thiếu ở mọi biến theo từng chiến lược (kể cả khi "
                                            "không ai thiếu).",
                              (_y("tần suất dữ liệu thiếu có số",
                                  rf"thiếu[^\n]{{0,160}}?(?:{SO_DEM_KET_QUA_BT})|(?:{SO_DEM_KET_QUA_BT})[^.;\n]{{0,60}}thiếu",
                                  so_lieu=True),)),
    ("TARGET 2025", "15"): _g(("ban_luan", "ket_luan"), "Diễn giải kết quả chính theo độ chính xác, dưới các giả định "
                                                        "định danh.",
                              (_y("diễn giải dưới giả định", r"giả định|nhiễu không đo|không đo được"),)),
    # CHEERS 2022 (Husereau 2022, nguyên văn `CBC.CHEERS_2022_ITEMS`)
    ("CHEERS 2022", "1"): _g(("tieu_de",), "Tiêu đề nêu đây là đánh giá kinh tế và các can thiệp được so sánh.",
                             (_y("đánh giá kinh tế", KINH_TE_TD), _y("các can thiệp được so sánh", SO_SANH_CT))),
    ("CHEERS 2022", "2"): _g(("tom_tat",), "Tóm tắt có cấu trúc nêu bối cảnh, phương pháp chính, kết quả và phân tích "
                                           "thay thế.",
                             (_y("bối cảnh", r"bối cảnh|quan điểm (phân tích|của)|góc độ|perspective|context|setting|"
                                             r"background|đặt vấn đề"),
                              _y("phần phương pháp", NHAN_PP, nhan=True),
                              # 06/12/2026: đại lượng kinh tế KÈM số của chính nó — «chi phí … trong 6 tháng» của dòng
                              # mục tiêu không phải kết quả
                              _y("kết quả kinh tế có số", KET_QUA_KINH_TE_SO, so_lieu=True),
                              _y("phân tích thay thế (độ nhạy/bất định)", PHAN_TICH_THAY_THE))),
    ("CHEERS 2022", "25"): _g(("ket_qua",), "Báo cáo khác biệt mà sự tham gia của người bệnh, cộng đồng hoặc bên liên "
                                            "quan tạo ra cho cách tiếp cận hoặc phát hiện (kể cả khi không có).",
                              (_y("sự tham gia của người bệnh/cộng đồng", THAM_GIA_NB),
                               _y("khác biệt do sự tham gia tạo ra", KHAC_BIET_THAM_GIA))),
    # CARE 2013 (Gagnier 2013, nguyên văn `CBC.CARE_2013_ITEMS`)
    ("CARE 2013", "1"): _g(("tieu_de",), "Tiêu đề có chữ «báo cáo ca» và hiện tượng quan tâm nhất.",
                           (_y("«báo cáo ca» trong tiêu đề", BAO_CAO_CA),
                            # hiện tượng quan tâm: tiêu đề còn ≥ 3 từ ngoài cụm «báo cáo ca» (chẩn đoán hay can
                            # thiệp chính — không liệt kê được bằng từ khoá bệnh): trước cụm, sau cụm, hoặc cả tiêu đề
                            # khi không có cụm (yếu tố trên đã báo thiếu cụm)
                            _y("hiện tượng quan tâm", r"(?m)\w{2,}(?:[ \t]+\w+){2,}[^\n]{0,80}(?:" + BAO_CAO_CA
                               + r")|(?:" + BAO_CAO_CA + r")[ \t]*(?:về|của|:|–|—|-)[ \t]*\w{2,}(?:[ \t]+\w+){2,}|"
                                 r"^(?![^\n]*(?:" + BAO_CAO_CA + r"))[^\w\n]*\w{2,}(?:[ \t]+\w+){2,}"))),
    ("CARE 2013", "2"): _g(("tom_tat", "tieu_de"), "Từ khoá: 2–5 từ nêu các yếu tố then chốt của ca.",
                           (_y("2–5 từ khoá", r"(" + TU_KHOA_BT + r")\**\s*:\**\s*[^\n,;]+([,;][^\n,;]+){1,4}"
                                                                  r"(?![^\n]*[,;])"),)),
    ("CARE 2013", "3a"): _g(("tom_tat",), "Tóm tắt — giới thiệu: ca này bổ sung điều gì.",
                            (_y("điều ca này bổ sung", r"bổ sung|đóng góp|điểm (mới|độc đáo)|hiếm gặp|lần đầu|chưa "
                                                       r"(được )?(mô tả|báo cáo)|what does this case add|unique|rare|"
                                                       r"first"),)),
    ("CARE 2013", "3b"): _g(("tom_tat",), "Tóm tắt — trình bày ca: triệu chứng chính, phát hiện lâm sàng chính, chẩn "
                                          "đoán và can thiệp chính, kết cục chính.",
                            (_y("triệu chứng chính", r"triệu chứng|than phiền|biểu hiện|vào viện vì|symptoms?|"
                                                     r"presented with"),
                             _y("phát hiện lâm sàng chính", r"khám|xét nghiệm|chẩn đoán hình ảnh|phát hiện|findings?|"
                                                            r"examination"),
                             _y("chẩn đoán chính", r"chẩn đoán|diagnos"),
                             _y("can thiệp chính", r"điều trị|can thiệp|phẫu thuật|dùng thuốc|treated|intervention"),
                             _y("kết cục chính", r"kết cục|diễn tiến|hồi phục|xuất viện|tử vong|cải thiện|outcomes?|"
                                                 r"recovered"))),
    ("CARE 2013", "3c"): _g(("tom_tat",), "Tóm tắt — kết luận: bài học chính rút ra từ ca.",
                            (_y("phần kết luận", NHAN_KL, nhan=True),
                             _y("bài học chính", r"bài học|thông điệp|cần (lưu ý|nghĩ đến|cảnh giác)|take-?away|"
                                                 r"lessons?"))),
    # PRIOR 2022 mục 2 (Gates 2022, nguyên văn `chuan_bien_the_items.PRIOR_2022_ITEMS`)
    ("PRIOR 2022", "2"): _g(("tom_tat",), "Tóm tắt đầy đủ và chính xác mục đích, phương pháp và kết quả của tổng quan "
                                          "các tổng quan.",
                            (_y("mục đích", r"mục (tiêu|đích)|nhằm|\bObjectives?\b|\baims?\b|\bpurpose\b"),
                             _y("phần phương pháp", NHAN_PP, nhan=True), _y("phần kết quả", NHAN_KQ, nhan=True),
                             _y("số tổng quan được đưa vào", r"\d+\s*(tổng quan|bài tổng quan|(systematic )?reviews?)",
                                so_lieu=True))),
    # STROBE-MR 2021 mục 3 (10/12/2026, trọn vòng `cat_ngang_mr`): tiêu chí đề cương đòi mục tiêu dạng DANH SÁCH đánh
    # số (`TC.MUC_TIEU_CU_THE`) — bài báo nêu mục tiêu bằng câu văn xuôi cuối Giới thiệu (cùng lẽ TREND 2004 mục 5);
    # yếu tố «ước tính nhân quả dưới giả định» giữ nguyên tiêu chí đề cương
    ("STROBE-MR 2021", "3"): _g(("gioi_thieu", "tom_tat"), "Nêu mục tiêu cụ thể kèm giả thuyết nhân quả định trước "
                                                           "(nếu có) và nêu ngẫu nhiên Mendel chỉ ước tính hiệu ứng "
                                                           "nhân quả dưới các giả định riêng.",
                                (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE_BT), TC._STROBE_MR["3"][3][1])),
    # STROBE-MR 2021 mục 16b (đối chiếu Bảng 3 bản E&E PMC8546498): bàn cơ chế sinh học và dùng ngôn ngữ nhân quả
    # thận trọng
    ("STROBE-MR 2021", "16b"): _g(("ban_luan",), "Bàn cơ chế sinh học có thể dẫn tới quan hệ nhân quả giữa phơi nhiễm "
                                                 "và kết cục; dùng ngôn ngữ nhân quả thận trọng.",
                                  (_y("cơ chế sinh học", r"cơ chế|con đường (sinh học|bệnh sinh)|mechanis|pathway"),
                                   _y("ngôn ngữ nhân quả thận trọng", TC._cung_cau(
                                       r"nhân quả|causal", r"thận trọng|giả định|nếu (các )?giả định|với điều kiện|"
                                                           r"không (thể|nên) (kết luận|khẳng định)|caution|"
                                                           r"assumptions?", 120)))),
    # GRRAS 2011 mục 15 (07/12/2026 — gộp chuỗi M2–M5 với nền #538): mục duy nhất «chỉ áp khi viết bài báo» của GRRAS
    # (phần «Auxiliary material»), K17 ghi «Cung cấp kết quả chi tiết nếu được (vd trực tuyến)» theo bảng 15 mục bản in
    # lại CC BY của Oster 2013 (PMID 23379630, PMC3610240). Chưa có tiêu chí bản thảo ⇒ mục rỗng, luôn «chưa đo», chốt
    # `test_moi_muc_ban_thao_deu_co_yeu_to` của #538 đỏ. Chuẩn ghi «nếu được» ⇒ khuyến nghị: thiếu chỉ cảnh báo, như
    # SRQR S1 «is recommended». Không lưu nguyên văn bảng gốc (bài Kottner 2011 cần thuê bao).
    ("GRRAS 2011", "15"): _g(("ket_qua", "phu_luc", "cuoi"), "Cung cấp kết quả chi tiết (vd số đo từng cặp, từng người "
                                                             "đo) ở tài liệu bổ sung hoặc trực tuyến, nếu được.",
                             (_y("kết quả chi tiết ở tài liệu bổ sung/trực tuyến",
                                 TC._cung_cau(KET_QUA_CHI_TIET, NOI_BO_SUNG, 120)),),
                             chan=False, ly_do_khong_chan="GRRAS 15 ghi «if possible» — khuyến nghị, không bắt buộc: "
                                                          "thiếu chỉ cảnh báo"),
    # ───── CROSS 2021 ─────
    ("CROSS 2021", "5d"): _g(("phuong_phap", "phu_luc"), "Cung cấp toàn bộ bộ câu hỏi (phụ lục/tài liệu bổ sung).",
                             (_y("bộ câu hỏi ở phụ lục", r"(bộ câu hỏi|phiếu|questionnaire)[^.]{0,80}(phụ lục|tài liệu "
                                                         r"bổ sung|supplement)|(phụ lục|tài liệu bổ sung|supplement)"
                                                         r"[^.]{0,80}(bộ câu hỏi|phiếu|questionnaire)"),)),
    ("CROSS 2021", "11c"): _g(("ket_qua",), "Báo cáo tỷ lệ đáp ứng kèm định nghĩa hoặc cách tính.",
                              (_y("tỷ lệ đáp ứng", r"tỷ lệ (đáp ứng|trả lời|tham gia)|response rate"),
                               _y("định nghĩa/cách tính", r"\d+\s*/\s*\d+|=|trên tổng|chia|được tính|định nghĩa")),
                              cung_doan=True),
}

# 30/12/2026: bản làm việc dẫn nguồn bằng PMID hoặc DOI, tới bản gửi mới đánh số ⇒ cả ba cách đều là có dẫn nguồn
_MAU_THAY[TC.TRICH_DAN] = TRICH_DAN
_MAU_THAY.update({TC.TIEU_CHUAN_CHON: TIEU_CHUAN_CHON_BT, TC.TIEU_CHUAN_LOAI: TIEU_CHUAN_LOAI_BT,
                   TC.KINH_PHI: NGUON_KINH_PHI_BT, TC.VAI_TRO_TAI_TRO: VAI_TRO_TAI_TRO_BT})

# ═════════════════════════════════ COREQ 2007 (bản thảo định tính) — chương đúng bảng gốc ═════════════════════════════
_GHI_DE.update({
    # 22/11/2026: COREQ mục 4 «Gender — Was the researcher male or female?» thuộc Domain 1 (nhóm nghiên cứu và phản tư,
    # đặc điểm cá nhân) — bài báo nêu ở Phương pháp, cạnh người phỏng vấn (bản in lại bảng gốc trong PMC12567161,
    # PMC12731783). Tiêu chí đề cương xếp mục là «kế hoạch» nên bản chuyển đổi chỉ tìm ở Kết quả/Bàn luận — sai chỗ so
    # với chuẩn gốc; sửa phép đo, yếu tố giữ nguyên.
    ("COREQ 2007", "12"): _g(("phuong_phap", "ket_qua"), "Nêu số người đã tham gia.",
                             (_y("số người tham gia", SO_NGUOI_DA_THAM_GIA),)),
    ("SRQR 2014", "S12"): _g(("phuong_phap", "ket_qua"), "Nêu số và đặc điểm người tham gia (có thể ở Kết quả).",
                             (_y("số người tham gia", SO_NGUOI_DA_THAM_GIA),)),
    ("SRQR 2014", "S14"): _g(("phuong_phap",), "Mô tả quá trình phân tích, ai tham gia, gắn với cách tiếp cận.",
                             (_y("quá trình phân tích", r"mã ho[áa]|phân tích chủ đề|chủ đề"),
                              _y("người phân tích", NGUOI_PHAN_TICH_DT))),
    ("COREQ 2007", "4"): _g(("phuong_phap", "ket_qua"), "Nêu giới của người phỏng vấn.",
                            (_y("giới người phỏng vấn", r"(người phỏng vấn|điều tra viên).{0,80}(nam|nữ|giới)"),)),
})

# ═════════════════════════════════ STARD 2015 (bản thảo chẩn đoán) — ghi đè báo nhầm ═════════════════════════════════
_GHI_DE.update({
    # «Gan nhiễm mỡ trên siêu âm kèm …» (tiêu chí nhận) là căn cứ xác định từ kết quả xét nghiệm trước
    ("STARD 2015", "7"): _g(("phuong_phap",), "Nêu căn cứ xác định người có thể đủ điều kiện (triệu chứng, kết quả xét "
                                               "nghiệm trước, sổ đăng ký).",
                            (_y("căn cứ xác định", r"triệu chứng|nghi ngờ|được chỉ định|kết quả (xét nghiệm )?trước|"
                                                   r"sổ đăng ký|danh sách|đến khám|có chỉ định|(trên|qua|theo) (siêu "
                                                   r"âm|xét nghiệm|chẩn đoán)"),)),
    # 25/12/2026: lý do ngưỡng của xét nghiệm ĐÁNH GIÁ (mục 12a) từng làm mục 12b đạt ⇒ hai ý phải cùng đoạn
    ("STARD 2015", "12b"): _g(("phuong_phap",), "Định nghĩa và nêu lý do ngưỡng/phân loại của tiêu chuẩn tham chiếu.",
                              (_y("ngưỡng của chuẩn tham chiếu",
                                  r"(tiêu )?chuẩn (tham chiếu|vàng)[^\n]{0,200}(ngưỡng|≥|>|điểm cắt|giai đoạn|phân độ|"
                                  r"\bkPa\b|\bF[0-4]\b)|"
                                  r"(ngưỡng|≥|điểm cắt)[^\n]{0,120}(tiêu )?chuẩn (tham chiếu|vàng)"),
                               _y("lý do chọn ngưỡng",
                                  r"(ngưỡng|điểm cắt)[^\n]{0,160}(theo (khuyến cáo|y văn|hướng dẫn)|\[\d+|vì|do\b|"
                                  r"dựa (trên|vào)|được (khuyến cáo|dùng))|(khuyến cáo|hướng dẫn|y văn)[^\n]{0,80}"
                                  r"(ngưỡng|điểm cắt)")), cung_doan=True),
    # hàng «Chẩn đoán … ở người KHÔNG có xơ hoá tiến triển» là mục 21b
    ("STARD 2015", "21a"): _g(("ket_qua",), "Báo cáo phân bố mức độ bệnh ở người có bệnh đích.",
                              (_y("phân bố mức độ bệnh có số",
                                  r"^(?![^\n]*(?:người|nhóm) không (?:có|mắc|bị))[^\n]*"
                                  r"(?:mức độ (?:nặng|bệnh|xơ ho[áa])|"
                                  r"giai đoạn|phân độ|\bF[0-4]\b|disease severity)[^\n]*\d"),)),
    ("STARD 2015", "13a"): _g(("phuong_phap",), "Người đọc xét nghiệm đánh giá có làm mù với chuẩn tham chiếu.",
                              (_y("làm mù người đọc xét nghiệm đánh giá",
                                  r"(index test|xét nghiệm (cần |chỉ điểm|được )?đánh giá|xét nghiệm chỉ điểm|FIB-4)"
                                  r"[^.|]{0,160}(không biết|che giấu|làm mù|\bmù\b|trước khi có|blind)|"
                                  r"(không biết|che giấu|làm mù|blind)[^.|]{0,80}(index test|xét nghiệm (cần |chỉ "
                                  r"điểm|được )?đánh giá)"),)),
    ("STARD 2015", "14"): _g(("phuong_phap",), "Nêu cách ước lượng/so sánh độ chính xác chẩn đoán và độ chính xác "
                                                "của ước lượng.",
                             (_y("chỉ số chính xác", r"độ nhạy|độ đặc hiệu|\bAUC\b|giá trị (dự|tiên) (báo|đoán)|"
                                                    r"tỷ số khả dĩ|\bLR\b"),
                              _y("độ chính xác ước lượng", KTC_BT))),
    # STARD 23: «Cross tabulation of the index test results (or their distribution) by the results of the reference
    # standard» — hình phân bố theo tình trạng bệnh là đủ
    ("STARD 2015", "23"): _g(("ket_qua",), "Bảng chéo/phân bố kết quả xét nghiệm đánh giá theo chuẩn tham chiếu.",
                             (_y("bảng chéo/phân bố theo chuẩn tham chiếu",
                                 r"bảng (2\s*[x×]\s*2|chéo|tiếp liên|hai chiều)|phân bố [^\n]{0,60}theo (tình trạng "
                                 r"bệnh|chuẩn tham chiếu)|(dương|âm) tính (thật|giả)"),)),
    ("STARD 2015", "26"): _g(("ban_luan",), "Bàn hạn chế (sai lệch, bất định) và khả năng khái quát.",
                             (_y("hạn chế/sai lệch", r"hạn chế|sai lệch|sai số"),
                              _y("suy rộng", TC.SUY_RONG + r"|(phổ bệnh|quần thể)[^.;]{0,60}khác|một (cơ sở|trung "
                                                           r"tâm)|generali[sz]ab"))),
    # «định nghĩa: Có ≥1 lần nhập viện … ghi trong hồ sơ …, đối chiếu giấy ra viện» là cách xác định kết cục (22/11)
    # 24/12/2026: «Include details of any sample size calculation» — nêu tên phương pháp và N chốt thì chưa ai tính
    # lại được; phải có số tham số dự báo (kiểm định ngoài: AUC, O/E giả định) và một giả định đầu vào
    # ───── TRIPOD+AI (25/12/2026): câu bằng chứng phải nói đúng việc của mục ─────
    ("TRIPOD+AI 2024", "12b"): _g(("phuong_phap", "phu_luc"), "Mô tả cách xử lý yếu tố dự báo trong phân tích (dạng "
                                                              "hàm, biến đổi, chuẩn hoá).",
                                  (_y("dạng hàm/biến đổi", r"dạng (hàm|tuyến tính)|spline|phi tuyến|biến đổi|"
                                                           r"chuẩn ho[áa] (?!khoảng trắng|mã)|"
                                                           r"giữ (nguyên )?(dạng )?liên tục|tuyến tính"),),
                                  "@phuong_phap,phu_luc:(xây dựng|phát triển) (một |mới )?(mô hình|thang điểm|"
                                  "công cụ dự báo)", "có xây dựng mô hình"),
    ("TRIPOD+AI 2024", "18e"): _g(("cuoi", "phuong_phap"), "Nêu khả năng chia sẻ dữ liệu nghiên cứu.",
                                  (_y("chia sẻ dữ liệu",
                                      r"(dữ liệu (cá (nhân|thể)|đã khử định danh|ở mức cá nhân|gốc|thô|nghiên cứu)|"
                                      r"bộ dữ liệu|từ điển dữ liệu)[^\n]{0,160}(chia sẻ|cung cấp|theo yêu cầu|công bố|"
                                      r"available)|(không|chưa) chia sẻ (dữ liệu|bộ dữ liệu)"),)),
    ("TRIPOD+AI 2024", "23a"): _g(("ket_qua",), "Báo cáo hiệu năng kèm khoảng tin cậy, cả theo nhóm then chốt.",
                                  (_y("hiệu năng kèm khoảng tin cậy",
                                      r"(\bAUC\b|C-statistic|thống kê C|c-index|chỉ số C)[^\n]{0,80}\d[^\n]{0,40}"
                                      r"(KTC|khoảng tin cậy|\bCI\b)"),
                                   _y("theo nhóm then chốt",
                                      r"(nhóm nhỏ|phân nhóm|theo nhóm|subgroup)[^\n]{0,160}?(?<![§\d.])\d+[,.]\d"))),
    ("TRIPOD+AI 2024", "25"): _g(("ban_luan",), "Diễn giải kết quả chính theo mục tiêu và nghiên cứu trước, gồm tính "
                                                "công bằng.",
                                 (_y("diễn giải", r"diễn giải|ý nghĩa|cho thấy|ghi nhận|mục tiêu|phát hiện"),
                                  _y("tính công bằng",
                                     r"công bằng|fairness|bất bình đẳng|"
                                     r"(hiệu năng|\bAUC\b|C-statistic|phân biệt)[^\n]{0,160}"
                                     r"(giữa (hai |các )?(nhóm|giới)|ở (nam|nữ)|theo (giới|tuổi|nhóm))"))),
    ("TRIPOD+AI 2024", "10"): _g(("phuong_phap",), "Giải thích cách xác định cỡ mẫu, kèm chi tiết phép tính.",
                                 (_y("phương pháp cỡ mẫu cho mô hình",
                                     r"Riley|\bEPV\b|pmsampsize|pmvalsampsize|biến cố (trên|mỗi|cho mỗi) "
                                     r"(biến|tham số)|"
                                     r"cỡ mẫu (tối thiểu|cho)|toàn bộ"),
                                  _y("số tham số dự báo", r"\d+ (tham số|biến|yếu tố)( dự báo| tiên lượng)?|toàn bộ|"
                                                          r"(AUC|C-statistic|O/E)[^.;\n]{0,40}\d"),
                                  _y("giả định đầu vào", r"tỷ lệ (biến cố|hiện mắc|mới mắc)|co rút|R²|độ rộng|toàn bộ"),
                                  _y("cỡ mẫu cuối cùng", TC.CO_MAU_CUOI))),
    ("TRIPOD+AI 2024", "8a"): _g(("phuong_phap",), "Định nghĩa kết cục được dự báo, khoảng dự báo và cách xác định.",
                                 (_y("kết cục", r"kết cục|outcome"),
                                  _y("khoảng dự báo", r"(trong|sau) (vòng )?\d+ (ngày|tháng|năm)|khoảng (thời gian )?"
                                                      r"dự báo|horizon"),
                                  _y("cách xác định", r"xác định (bằng|qua|theo|là)|ghi nhận|đánh giá|định nghĩa|"
                                                      r"đối chiếu|ghi trong|ascertain")), cung_doan=True),
})

# ═════════════════════ Phần mở rộng CONSORT 2010 — thử nghiệm cụm và không kém hơn (bản thảo RCT) ═════════════════════
# 22/11/2026. Cùng bảng mục với K17 (`tieu_chi_chuan_de_cuong._CONSORT_CUM` / `_CONSORT_NI`, đối chiếu Campbell 2012 —
# PMID 22951546 — và Piaggio 2012 — PMID 23268518), cùng điều kiện kích hoạt (phần thiết kế CỦA ĐỀ TÀI nêu cụm/không kém
# hơn). Mục phương pháp dùng lại tiêu chí đề cương qua `sang_ban_thao`; mục dưới đây có cách viết riêng ở bài báo:
# tóm tắt (1b), sơ đồ luồng và số phân tích theo CỤM và CÁ NHÂN (13a, 13b, 16), đặc điểm nền hai mức (15), ICC ước tính
# (17a), diễn giải theo giả thuyết không kém hơn (22). Số liệu (`so_lieu`) chỉ đòi khi bản thảo đã có số liệu.
SO_CUM = r"\d+\s*(cụm|phòng khám|cơ sở)"
_CUM = r"(cụm|phòng khám|cơ sở)"
_SO_CUM_NHOM = SO_CUM + r"[^.\n]{0,160}(phân bổ|ngẫu nhiên|mỗi nhóm|nhóm (can thiệp|chứng))"
_MAT_CUM = r"(mất|loại|rút|ngừng)[^.\n]{0,160}" + _CUM + "|" + _CUM + r"[^.\n]{0,80}(mất|loại|rút|ngừng)"
_MAT_NGUOI = (r"(mất (theo dõi|dấu|liên lạc)|loại|rút (lui|khỏi)|ngừng)[^.\n]{0,160}(người|người tham gia)|"
              r"(người|người tham gia)[^.\n]{0,80}(mất theo dõi|bị loại|rút)")
_NEN_NGUOI = r"(đặc điểm|nền)[^\n]{0,160}(người tham gia|cá nhân|người bệnh)"
_NEN_CUM = (r"(đặc điểm|nền)[^\n]{0,160}(mức cụm|của (các )?" + _CUM + r"|theo " + _CUM + r")|"
            + _CUM + r"[^\n]{0,80}(quy mô|số người bệnh|đặc điểm)")
_SO_CUM_PT = SO_CUM + r"[^.\n]{0,160}(phân tích|đưa vào)|(phân tích|đưa vào)[^.\n]{0,160}" + SO_CUM
_ICC_SO = r"(ICC|tương quan nội cụm)[^.\n]{0,80}\d[,.]\d+"
_DIEN_GIAI_NI = (r"(không kém hơn|tương đương|non-?inferior)[^.\n]{0,200}(kết luận|cho thấy|đạt|không đạt|xác lập|"
                 r"chứng minh|vững)|(kết luận|cho thấy|xác lập)[^.\n]{0,200}(không kém hơn|tương đương)")
_CHUYEN_VUOT_TROI = (r"(chuyển|đổi) sang[^.\n]{0,60}vượt trội|vượt trội[^.\n]{0,120}(định trước|tiền định|khai trước|"
                     r"thứ bậc|kiểm định tuần tự)")
_GHI_DE.update({
    ("CONSORT Cluster 2012", "1b"): _g(("tom_tat",), "Tóm tắt nêu thiết kế cụm và số cụm được phân bổ ở mỗi nhóm.",
                                       (_y("thiết kế cụm", r"theo cụm|cluster"),
                                        _y("số cụm", SO_CUM, so_lieu=True))),
    ("CONSORT Cluster 2012", "13a"): _g(("ket_qua",), "Với mỗi nhóm: số cụm được phân bổ, nhận can thiệp, đưa vào "
                                                       "phân tích kết cục chính, và số người tương ứng.",
                                        (_y("số cụm theo nhóm", _SO_CUM_NHOM, so_lieu=True),
                                         _y("số người theo nhóm", SO_NGUOI, so_lieu=True))),
    ("CONSORT Cluster 2012", "13b"): _g(("ket_qua",), "Với mỗi nhóm: mất và loại ở mức cụm và mức cá nhân, kèm lý do.",
                                        (_y("mất/loại mức cụm", _MAT_CUM), _y("mất/loại mức cá nhân", _MAT_NGUOI))),
    ("CONSORT Cluster 2012", "15"): _g(("ket_qua",), "Đặc điểm nền theo nhóm ở mức cá nhân và (khi có) mức cụm.",
                                       (_y("đặc điểm nền mức cá nhân", _NEN_NGUOI),
                                        _y("đặc điểm nền mức cụm", _NEN_CUM))),
    ("CONSORT Cluster 2012", "16"): _g(("ket_qua",), "Với mỗi nhóm: số cụm đưa vào từng phân tích.",
                                       (_y("số cụm phân tích", _SO_CUM_PT, so_lieu=True),)),
    ("CONSORT Cluster 2012", "17a"): _g(("ket_qua",), "Kết quả ở mức cá nhân hoặc cụm và hệ số tương quan nội cụm "
                                                       "(ICC) ước tính cho mỗi kết cục chính.",
                                        (_y("ICC ước tính", _ICC_SO, so_lieu=True),)),
    ("CONSORT NI 2012", "1b"): _g(("tom_tat",), "Tóm tắt nêu khung không kém hơn/tương đương và biên.",
                                  (_y("khung không kém hơn", TC.KHONG_KEM), _y("biên", r"biên|Δ|margin"))),
    ("CONSORT NI 2012", "22"): _g(("ban_luan", "ket_luan"),
                                  "Diễn giải theo giả thuyết không kém hơn/tương đương; biện minh nếu chuyển sang kết "
                                  "luận vượt trội.",
                                  (_y("diễn giải theo giả thuyết", _DIEN_GIAI_NI),
                                   _y("biện minh chuyển sang vượt trội", _CHUYEN_VUOT_TROI,
                                      khi=r"kết luận[^.\n]{0,80}vượt trội|vượt trội có ý nghĩa"))),
})

# ─────────────── CONSORT crossover 2019 (bản thảo thử nghiệm ngẫu nhiên bắt chéo — biến thể crossover) ───────────────
# 05/12/2026 (chip «K18 bản thảo áp chuẩn của biến thể»): Dwan 2019 (BMJ 2019;366:l4378, PMID 31366597). Mục 1b ở đề
# cương là «bao_cao» không có tiêu chí ⇒ bản thảo bắt chéo luôn «chưa đo được»; mục kết quả 13a, 13b, 16, 17a chỉ có
# biểu thức KẾ HOẠCH của K17 ⇒ câu kế hoạch («Số người … được báo cáo riêng cho từng trình tự và từng giai đoạn») chép
# sang Kết quả đã đủ đạt dù bài báo không có con số nào. Ghi đè: 1b theo Bảng 2 của Dwan 2019 (thiết kế bắt chéo, số
# giai đoạn, mỗi người nhận lần lượt các can thiệp, phân bổ vào trình tự, làm mù, số người phân bổ theo trình tự, số
# người phân tích, ước lượng từ so sánh trong người kèm KTC); mục kết quả giữ yếu tố K17 và đòi thêm SỐ (so_lieu).
_yt_bc = lambda ma: TC._CONSORT_CROSSOVER[ma][3]  # noqa: E731 — yếu tố K17 của mục (dùng lại, không chép biểu thức)
_GD_SO_BC = r"(\d+|hai|ba|bốn)\s*(" + TC.GIAI_DOAN_BC + ")"
_LAM_MU_BC = (r"làm mù|che (giấu|mù)|không biết[^.\n]{0,60}(điều kiện|can thiệp|trình tự|giai đoạn)|mở nhãn|"
              r"open[\s-]?label|blind")
_SO_NGUOI_TRINH_TU = r"\d+\s*người (được phân bổ )?(vào|ở|thuộc) (" + TC.TRINH_TU_BC + ")"
_SO_NGUOI_PT_BC = r"\d+\s*người[^.\n]{0,40}(được phân tích|đưa vào phân tích)"
_KTC_TRONG_NGUOI = TC._cung_cau(r"khoảng tin cậy|\bKTC\b|\bCI\b", TC.TRONG_NGUOI)
#: KTC CÓ SỐ: chữ số «95» của chính nhãn «KTC 95%» không phải số liệu — câu kế hoạch «… kèm KTC 95%» không có ước
#: lượng nào từng đạt yếu tố «có số» (soạn test 05/12/2026); khoảng giữa nhãn và số không chứa chữ số
_KTC_CO_SO = KTC_CO_SO_BT
_KTC_SO_TRONG_NGUOI = TC._cung_cau(_KTC_CO_SO, TC.TRONG_NGUOI)
_MAT_SO_BC = (r"(\d+\s*người|không có người nào)[^.\n]{0,60}(không nhận|mất theo dõi|bị loại|rút|ngừng)")
_GHI_DE.update({
    ("CONSORT crossover 2019", "1b"): _g(
        ("tom_tat",), "Tóm tắt theo Bảng 2 của Dwan 2019: thiết kế bắt chéo và số giai đoạn, mỗi người tham gia nhận "
                      "lần lượt các can thiệp, cách phân bổ vào trình tự, làm mù, số người phân bổ vào từng trình tự, "
                      "số người được phân tích và hiệu can thiệp ước lượng từ so sánh trong người kèm độ chính xác.",
        (_y("thiết kế bắt chéo", TC.BAT_CHEO), _y("số giai đoạn", _GD_SO_BC),
         _y("mỗi người nhận lần lượt các can thiệp", _yt_bc("5")[0].mau),
         _y("phân bổ ngẫu nhiên vào trình tự", r"(phân bổ|gán)[^.\n]{0,80}(" + TC.TRINH_TU_BC + r")|("
                                               + TC.TRINH_TU_BC + r")[^.\n]{0,80}(phân bổ|ngẫu nhiên)"),
         _y("làm mù", _LAM_MU_BC),
         _y("số người phân bổ vào từng trình tự", _SO_NGUOI_TRINH_TU, so_lieu=True),
         _y("số người được phân tích", _SO_NGUOI_PT_BC, so_lieu=True),
         _y("ước lượng từ so sánh trong người kèm KTC", _KTC_SO_TRONG_NGUOI, so_lieu=True))),
    ("CONSORT crossover 2019", "13a"): _g(
        ("ket_qua",), "Riêng cho từng trình tự và từng giai đoạn: số người được phân bổ ngẫu nhiên, nhận can thiệp dự "
                      "định và được phân tích kết cục chính — có số.",
        # số NGƯỜI của đúng ba bước 13a — «3 người mất theo dõi … theo trình tự và giai đoạn» là số của 13b (từng đạt)
        (*_yt_bc("13a"), _y("số người theo trình tự và giai đoạn", TC._cung_cau(
            r"\d+\s*người[^.\n]{0,20}(được phân bổ|nhận can thiệp|được (đưa vào )?phân tích)",
            TC.TRINH_TU_VA_GIAI_DOAN), so_lieu=True))),
    ("CONSORT crossover 2019", "13b"): _g(
        ("ket_qua",), "Riêng cho từng trình tự và từng giai đoạn: số người không nhận can thiệp, mất theo dõi hoặc bị "
                      "loại sau phân bổ, kèm lý do — có số.",
        (*_yt_bc("13b"), _y("số người mất/loại", _MAT_SO_BC, so_lieu=True))),
    ("CONSORT crossover 2019", "16"): _g(
        ("ket_qua",), "Số người (mẫu số) trong từng phân tích và phân tích theo trình tự đã phân bổ ban đầu — có số.",
        (*_yt_bc("16"), _y("số người của phân tích", r"\d+\s*người[^.\n]{0,80}(phân tích|mẫu số)|(phân tích|mẫu số)"
                                                     r"[^.\n]{0,80}\d+\s*người", so_lieu=True))),
    ("CONSORT crossover 2019", "17a"): _g(
        ("ket_qua",), "Hiệu can thiệp ước lượng từ so sánh trong người kèm độ chính xác (KTC 95%) và kết quả của từng "
                      "can thiệp ở từng giai đoạn — có số.",
        (_y("ước lượng từ so sánh trong người kèm độ chính xác", _KTC_TRONG_NGUOI), _yt_bc("17a")[1],
         _y("ước lượng có số kèm KTC", _KTC_SO_TRONG_NGUOI, so_lieu=True))),
})

# ─────────── CONSORT Pilot 2016 (bản thảo thử nghiệm ngẫu nhiên thí điểm/khả thi — biến thể pilot_feasibility) ───────
# 15/12/2026: Eldridge 2016 (BMJ 2016;355:i5239, PMID 27777223), Bảng 2 + phần mở rộng tóm tắt thí điểm. Mục «bao_cao»
# của đề cương không có tiêu chí ⇒ bài báo thí điểm luôn «chưa đo được»; mục kết quả 13a, 16, 17a chỉ có biểu thức KẾ
# HOẠCH của K17 ⇒ câu kế hoạch chép sang Kết quả đủ đạt dù không có con số nào. Ghi đè: mục bao_cao có tiêu chí riêng,
# mục kết quả đòi thêm SỐ (so_lieu).
# 15/12/2026 (lượt giả lập rct_thi_diem, chấm tay bản thảo mẫu): 13a/16/17a từng giữ yếu tố K17 («số người được tiếp
# cận», «từng mục tiêu») — đó là câu KẾ HOẠCH; bản thảo đúng chuẩn viết số thật («Có 112 người được đánh giá tiêu
# chuẩn», «tỷ lệ giữ chân 85,0% (KTC 95% Wilson 73,9–91,9%)») vẫn bị báo thiếu. Nay mỗi yếu tố đòi câu KẾT QUẢ có số.
# Số phải GẮN với đúng bước (dạng «<bước>: N người» của sổ sàng lọc G7, hoặc «N người được <bước>» liền nhau) — số của
# bước khác cùng câu không được tính (vd «Có người được đánh giá tiêu chuẩn chọn, 60 người được ngẫu nhiên hoá»).
_TIEP_CAN_SO = (r"(tiếp cận|sàng lọc|đánh giá (đủ )?tiêu chuẩn)[^.\n\d:]{0,30}:\s*\d+\s*người|\d+\s*người (được )?"
                r"(tiếp cận|sàng lọc|đánh giá (đủ )?tiêu chuẩn)")
_NGAU_NHIEN_SO = (r"\d+\s*người (được )?(phân bổ )?(ngẫu nhiên hoá|phân bổ)|(phân bổ ngẫu nhiên|ngẫu nhiên hoá)\s*:\s*"
                  r"\d+\s*người")
_NHAN_CAN_THIEP_SO = (r"(?<!hông )nhận (đúng )?can thiệp[^.\n\d:]{0,40}:\s*\d+\s*người|\d+\s*(/\s*\d+\s*)?người"
                      r"[^.\n\d,;()]{0,60}(?<!hông )nhận (đúng )?can thiệp")
_DANH_GIA_MUC_TIEU_SO = (r"(đưa vào|được) (phân tích|đánh giá) (các |từng |mỗi )?(chỉ số|mục tiêu)[^.\n\d:]{0,80}:\s*"
                         r"\d+\s*người|\d+\s*người (được )?(đánh giá|phân tích|đưa vào phân tích)[^.\n]{0,60}"
                         r"(chỉ số|mục tiêu|khả thi)")
_TY_LE_KTC_SO = TC._cung_cau(TC.CHI_SO_KHA_THI, KTC_CO_SO_BT, 240)
_THAY_DOI_PP = (r"(thay đổi|sửa đổi|điều chỉnh)[^.\n]{0,160}(sau khi|trong khi|từ khi)[^.\n]{0,60}(bắt đầu|tuyển|tiến "
                r"hành)|không (có )?(thay đổi|sửa đổi)[^.\n]{0,120}(phương pháp|đề cương|tiêu chuẩn|chỉ số|cách đo)")
_DANG_KY_SO = r"(NCT\d{8}|ISRCTN\d+|ACTRN\d+|ChiCTR[\w-]+|đăng ký[^.\n]{0,80}(số|mã)[^.\n]{0,20}\w*\d)"
_GHI_DE.update({
    ("CONSORT Pilot 2016", "1b"): _g(
        ("tom_tat",), "Tóm tắt có cấu trúc của thí điểm: nêu thử nghiệm ngẫu nhiên thí điểm/khả thi, mục tiêu khả thi, "
                      "số người ngẫu nhiên hoá, kết quả chỉ số khả thi kèm KTC và kết luận về việc tiến tới thử nghiệm "
                      "xác định.",
        (_y("thử nghiệm thí điểm/khả thi", TC.THI_DIEM_KT), _y("mục tiêu khả thi", TC.CHI_SO_KHA_THI),
         _y("số người được ngẫu nhiên hoá", r"\d+\s*người[^.\n]{0,40}(được )?(ngẫu nhiên hoá|phân bổ)", so_lieu=True),
         _y("chỉ số khả thi kèm KTC có số", _TY_LE_KTC_SO, so_lieu=True),
         _y("kết luận về thử nghiệm xác định", TC.THU_NGHIEM_XAC_DINH))),
    ("CONSORT Pilot 2016", "3b"): _g(
        ("phuong_phap", "ket_qua"), "Thay đổi quan trọng của phương pháp sau khi thí điểm bắt đầu kèm lý do (hoặc nêu "
                                    "không có thay đổi).",
        (_y("thay đổi phương pháp (hoặc không)", _THAY_DOI_PP),)),
    ("CONSORT Pilot 2016", "6b"): _g(
        ("phuong_phap", "ket_qua"), "Thay đổi chỉ số đo của thí điểm sau khi bắt đầu kèm lý do (hoặc nêu không có).",
        (_y("thay đổi chỉ số đo (hoặc không)", TC._cung_cau(r"thay đổi|sửa đổi", r"chỉ số|cách đo|kết cục", 160)),)),
    ("CONSORT Pilot 2016", "8b"): _g(
        ("phuong_phap",), "Kiểu ngẫu nhiên hoá và ràng buộc (khối, cỡ khối).",
        (_y("kiểu ngẫu nhiên hoá và ràng buộc", r"(ngẫu nhiên|hoán vị)[^.\n]{0,80}(khối|phân tầng|đơn giản)"),)),
    ("CONSORT Pilot 2016", "13a"): _g(
        ("ket_qua",), "Theo nhóm: số người được tiếp cận/đánh giá tiêu chuẩn, ngẫu nhiên hoá, nhận can thiệp và được "
                      "đánh giá cho từng mục tiêu — có số.",
        (_y("số được tiếp cận/đánh giá tiêu chuẩn có số", _TIEP_CAN_SO, so_lieu=True),
         _y("số được ngẫu nhiên hoá có số", _NGAU_NHIEN_SO, so_lieu=True),
         _y("số nhận can thiệp có số", _NHAN_CAN_THIEP_SO, so_lieu=True),
         _y("số được đánh giá cho các mục tiêu khả thi có số", _DANH_GIA_MUC_TIEU_SO, so_lieu=True))),
    ("CONSORT Pilot 2016", "14b"): _g(
        ("ket_qua", "ban_luan"), "Lý do thí điểm kết thúc (đủ thời gian theo dõi, đủ số người) hoặc bị dừng.",
        (_y("lý do kết thúc/dừng", r"(kết thúc|dừng|ngừng)[^.\n]{0,160}(theo (kế hoạch|đề cương|dự kiến)|vì|do|khi "
                                   r"(đủ|hết))"),)),
    ("CONSORT Pilot 2016", "16"): _g(
        ("ket_qua",), "Mẫu số của từng phân tích theo mục tiêu (theo nhóm khi phù hợp) — có số.",
        (_y("mẫu số của chỉ số khả thi có số", TC._cung_cau(r"\d+\s*người|mẫu số[^.\n]{0,40}\d+|\bn\s*=\s*\d+|"
                                                            r"\d+\s*/\s*\d+", TC.CHI_SO_KHA_THI, 200), so_lieu=True),)),
    ("CONSORT Pilot 2016", "17a"): _g(
        ("ket_qua",), "Kết quả từng mục tiêu kèm độ bất định (KTC 95%), theo nhóm khi phù hợp — có số.",
        (_y("chỉ số khả thi kèm KTC có số", _TY_LE_KTC_SO, so_lieu=True),)),
    ("CONSORT Pilot 2016", "18"): _g(
        ("ket_qua", "ban_luan"), "Kết quả các phân tích khác có ích cho thử nghiệm xác định (vd độ lệch chuẩn, tỷ lệ "
                                 "biến cố ở nhóm chứng để tính cỡ mẫu).",
        (_y("phân tích phục vụ thử nghiệm xác định", TC._cung_cau(
            r"ước lượng|tỷ lệ|độ lệch chuẩn|tham số", r"cỡ mẫu|" + TC.THU_NGHIEM_XAC_DINH, 200)),)),
    ("CONSORT Pilot 2016", "19a"): _g(
        ("ket_qua", "ban_luan"), "Hệ quả ngoài ý muốn quan trọng khác (nếu có) — hoặc nêu không ghi nhận.",
        (_y("hệ quả ngoài ý muốn", r"(hệ quả|tác động|ảnh hưởng|vấn đề) (ngoài ý muốn|không mong muốn|không dự kiến)|"
                                   r"không ghi nhận (hệ quả|tác động|vấn đề)"),)),
    ("CONSORT Pilot 2016", "20"): _g(
        ("ban_luan",), "Hạn chế của thí điểm: nguồn sai lệch và bất định còn lại về khả thi.",
        (_y("hạn chế/sai lệch", r"hạn chế|sai lệch"),
         _y("bất định còn lại về khả thi", TC._cung_cau(r"bất định|chưa (chắc|rõ|biết)|không chắc|khoảng tin cậy rộng",
                                                        TC.CHI_SO_KHA_THI + "|khả thi", 200)))),
    ("CONSORT Pilot 2016", "21"): _g(
        ("ban_luan",), "Khả năng áp dụng phương pháp và kết quả thí điểm cho thử nghiệm xác định và nghiên cứu khác.",
        (_y("áp dụng cho thử nghiệm xác định", TC._cung_cau(r"áp dụng|khái quát|suy rộng|dùng (lại|cho)",
                                                            TC.THU_NGHIEM_XAC_DINH, 200)),)),
    ("CONSORT Pilot 2016", "22"): _g(
        ("ban_luan", "ket_luan"), "Diễn giải phù hợp mục tiêu thí điểm, không suy luận hiệu quả từ thí điểm.",
        (_y("diễn giải theo mục tiêu khả thi", TC._cung_cau(r"khả thi|" + TC.CHI_SO_KHA_THI,
                                                            r"cho thấy|gợi ý|đạt|chưa đạt|đủ|không đủ", 200)),
         _y("không suy luận hiệu quả", r"không (kết luận|suy luận|đủ (lực|để))[^.\n]{0,120}(hiệu quả|kết cục lâm "
                                       r"sàng)|chỉ (mang tính )?(mô tả|ước lượng)"))),
    ("CONSORT Pilot 2016", "22a"): _g(
        ("ban_luan", "ket_luan"), "Hàm ý chuyển tiếp sang thử nghiệm xác định theo tiêu chí định trước, kèm sửa đổi đề "
                                  "xuất.",
        (_y("quyết định theo tiêu chí chuyển tiếp", TC._cung_cau(r"tiêu chí|ngưỡng", r"tiến hành|tiến tới|chuyển tiếp",
                                                                 200)),
         _y("sửa đổi đề xuất", TC._cung_cau(r"sửa đổi|điều chỉnh|thay đổi", TC.THU_NGHIEM_XAC_DINH, 240)))),
    ("CONSORT Pilot 2016", "23"): _g(
        ("cuoi", "phuong_phap", "tom_tat"), "Số đăng ký của thí điểm và tên cơ sở đăng ký.",
        (_y("số đăng ký", _DANG_KY_SO), _y("tên cơ sở đăng ký", r"ClinicalTrials\.gov|ICTRP|ISRCTN|ANZCTR|đăng ký"))),
    ("CONSORT Pilot 2016", "24"): _g(
        ("cuoi", "phuong_phap"), "Nơi truy cập đề cương thí điểm.",
        (_y("nơi truy cập đề cương", r"đề cương[^.\n]{0,160}(truy cập|có sẵn|công bố|cung cấp|đăng tải|phụ lục|theo "
                                     r"yêu cầu)|(truy cập|có sẵn|cung cấp)[^.\n]{0,80}đề cương"),)),
    ("CONSORT Pilot 2016", "26"): _g(
        ("cuoi", "phuong_phap"), "Phê duyệt đạo đức (hoặc hội đồng xét duyệt nghiên cứu) kèm số tham chiếu.",
        (_y("phê duyệt đạo đức", TC.HOI_DONG + r"|phê duyệt đạo đức|\bIRB\b"),
         _y("số tham chiếu", TC._cung_cau(TC.HOI_DONG + r"|phê duyệt|chấp thuận", r"(số|mã)[^.\n]{0,30}\d|\d+/[\w-]+",
                                         200)))),
})

# ────────── CONSORT-SW 2018 (bản thảo thử nghiệm ngẫu nhiên theo cụm bậc thang — biến thể stepped_wedge) ──────────
# 05/12/2026 (chip «K18 bản thảo áp chuẩn của biến thể»): Hemming 2018 (BMJ 2018;363:k1614, PMID 30413417). Mục 1b ở đề
# cương là «bao_cao» không có tiêu chí ⇒ bản thảo bậc thang luôn «chưa đo được»; mục kết quả 13a, 14a, 16, 17a chỉ có
# biểu thức KẾ HOẠCH của K17 («số người tham gia … được báo cáo») ⇒ bản thảo ghi số thật («649 người được tuyển») vẫn
# «thiếu», còn câu kế hoạch chép sang Kết quả lại «đạt». Ghi đè: 1b theo bảng kiểm tóm tắt của Hemming 2018 (thiết kế
# bậc thang, số cụm và số trình tự, cắt ngang hay đoàn hệ, tiêu chuẩn chọn cụm, điều kiện chứng, phân bổ cụm vào trình
# tự, làm mù, số cụm mỗi trình tự, số quan sát và số cụm phân tích, ước lượng kèm KTC có hiệu chỉnh thời gian); mục kết
# quả giữ yếu tố K17 còn dùng được cho bài báo và đòi thêm SỐ (so_lieu).
_yt_sw = lambda ma: TC._CONSORT_SW[ma][3]  # noqa: E731 — yếu tố K17 của mục (dùng lại, không chép biểu thức)
_SO_CUM_TRINH_TU_SW = r"\d+\s*" + TC.NOI_CUM + r"[^.\n]{0,60}(" + TC.TRINH_TU_SW + r"|chuyển ở giai đoạn)"
#: số quan sát GẮN với số cụm («1200 quan sát ở 24 cụm», «24 phòng khám với 1200 người») — khoảng giữa không có chữ
#: số: «6 phòng khám ở mỗi trình tự; 649 người được tuyển» là hai con số khác nhau (soạn test 05/12/2026: từng đạt 16)
_SO_QS_CUM_SW = (r"\d+\s*(quan sát|người)[^.\n\d]{0,30}(ở|tại|thuộc|trong|từ)\s*\d+\s*" + TC.NOI_CUM + r"|\d+\s*"
                 + TC.NOI_CUM + r"[^.\n\d]{0,30}(với|gồm|có)\s*\d+\s*(quan sát|người)")
#: «1200 người bệnh được phân tích ở 24 phòng khám» — «phân tích» nằm GIỮA hai con số (cùng câu ngoài cặp số đã có)
_SO_QS_PT_CUM_SW = (r"\d+\s*(quan sát|người)[^.\n\d]{0,30}(phân tích|đưa vào)[^.\n\d]{0,20}(ở|tại|thuộc|trong|từ)\s*"
                    r"\d+\s*" + TC.NOI_CUM)
_HIEU_CHINH_THOI_GIAN = r"hiệu chỉnh[^.\n]{0,60}(giai đoạn|thời gian|xu hướng)"
_KTC_SO = _KTC_CO_SO
_HIEU_UNG_THOI_GIAN = r"(hiệu ứng|xu hướng) (của )?(thời gian|giai đoạn)"
#: ngày cụ thể (dd/mm/yyyy, mm/yyyy, yyyy-mm[-dd], «tháng 3/2027») — lịch thật của các bước, không phải kế hoạch
_NGAY_CU_THE = r"\b\d{1,2}/\d{1,2}/\d{4}\b|\b\d{1,2}/\d{4}\b|\b\d{4}-\d{2}(-\d{2})?\b|tháng \d{1,2}[/ ]\d{4}"
_GHI_DE.update({
    ("CONSORT-SW 2018", "1b"): _g(
        ("tom_tat",), "Tóm tắt theo bảng kiểm tóm tắt của Hemming 2018: thiết kế bậc thang với số cụm và số trình tự, "
                      "cắt ngang hay đoàn hệ, tiêu chuẩn chọn cụm, điều kiện chứng, cách phân bổ cụm vào trình tự, làm "
                      "mù, số cụm phân bổ vào mỗi trình tự, số quan sát và số cụm được phân tích, ước lượng kèm độ "
                      "chính xác có hiệu chỉnh thời gian.",
        (_y("thiết kế bậc thang", TC.BAC_THANG), _y("số cụm và số trình tự", _yt_sw("7a")[1].mau),
         _y("cắt ngang hay đoàn hệ", _yt_sw("3a")[5].mau), _y("tiêu chuẩn chọn cụm", _yt_sw("4a")[0].mau),
         _y("điều kiện chứng", _yt_sw("5")[0].mau), _y("phân bổ cụm vào trình tự", _yt_sw("8a")[0].mau),
         _y("làm mù", _LAM_MU_BC),
         _y("số cụm mỗi trình tự", _SO_CUM_TRINH_TU_SW, so_lieu=True),
         _y("số quan sát và số cụm được phân tích", TC._cung_cau(_SO_QS_CUM_SW, r"phân tích") + "|" + _SO_QS_PT_CUM_SW,
            so_lieu=True),
         _y("ước lượng kèm KTC có hiệu chỉnh thời gian", TC._cung_cau(_KTC_SO, _HIEU_CHINH_THOI_GIAN),
            so_lieu=True))),
    # «số người tham gia» của K17 là câu kế hoạch («số người … được đánh giá, phân tích») — bài báo ghi SỐ
    ("CONSORT-SW 2018", "13a"): _g(
        ("ket_qua",), "Theo điều kiện hoặc trình tự: số cụm được phân bổ và phân tích, số người được tuyển, nhận điều "
                      "kiện và được phân tích — có số.",
        (_yt_sw("13a")[0], _y("số cụm theo trình tự có số", _SO_CUM_TRINH_TU_SW, so_lieu=True),
         _y("số người theo điều kiện có số", r"\d+\s*người[^.\n]{0,60}(được tuyển|nhận điều kiện|được (đưa vào )?"
                                             r"phân tích)", so_lieu=True))),
    ("CONSORT-SW 2018", "14a"): _g(
        ("ket_qua",), "Ngày của các bước, ngày bắt đầu can thiệp và sai lệch so với lịch dự kiến — có ngày cụ thể.",
        (*_yt_sw("14a"), _y("ngày cụ thể của các bước", _NGAY_CU_THE, so_lieu=True))),
    ("CONSORT-SW 2018", "16"): _g(
        ("ket_qua",), "Số quan sát và số cụm trong từng phân tích, phân tích có theo lịch đã phân bổ không — có số.",
        (*_yt_sw("16"), _y("số quan sát và số cụm có số", _SO_QS_CUM_SW, so_lieu=True))),
    ("CONSORT-SW 2018", "17a"): _g(
        ("ket_qua",), "Hiệu ứng ước lượng kèm độ chính xác, tương quan nội cụm và hiệu ứng thời gian ước lượng trong "
                      "phân tích — có số.",
        (*_yt_sw("17a"), _y("hiệu ứng thời gian ước lượng có số kèm KTC", TC._cung_cau(_HIEU_UNG_THOI_GIAN, _KTC_SO),
                            so_lieu=True))),
})

# ═════ TQ-10 (11/12/2026): mục TÓM TẮT của CENT 2015 · SPENT 2019 · PRISMA-ScR 2018 · PRISMA-NMA 2015 ═════
#: K17 để các mục này ở mức «bao_cao» (chỉ liệt kê ở đề cương) ⇒ bài báo cần tiêu chí riêng, không thì mục rỗng luôn
#: «chưa đo». Tiêu chí do hệ viết từ CHỦ ĐỀ mục của bảng gốc (khối TQ-10 của `tieu_chi_chuan_de_cuong`, không nguyên
#: văn); phần chung của tóm tắt do chuẩn nền đo (CONSORT 2025 1b, PRISMA 2020 mục 2) — ở đây chỉ phần riêng của biến thể
_KTC_HOAC_KHA_TIN_SO = KTC_CO_SO_BT + r"|(khoảng khả tín|\bCrI\b)[^.\n\d]{0,30}\d"
_GHI_DE.update({
    ("CENT 2015", "1b"): _g(
        ("tom_tat",), "Tóm tắt nêu thiết kế N-of-1 (một thử nghiệm hay chuỗi) và số giai đoạn, có phần phương pháp, "
                      "phần kết quả và ước lượng có số kèm độ chính xác.",
        (_y("thiết kế N-of-1", TC.N_OF_1), _y("số giai đoạn/chu kỳ", TC._SO_GIAI_DOAN_N1),
         _y("phần phương pháp", NHAN_PP, nhan=True), _y("phần kết quả", NHAN_KQ, nhan=True),
         _y("ước lượng có số kèm KTC/khoảng khả tín", _KTC_HOAC_KHA_TIN_SO, so_lieu=True))),
    ("SPENT 2019", "1b"): _g(
        ("tom_tat",), "Tóm tắt (bài báo giao thức) nêu thiết kế N-of-1 và số giai đoạn, có phần phương pháp.",
        (_y("thiết kế N-of-1", TC.N_OF_1), _y("số giai đoạn/chu kỳ", TC._SO_GIAI_DOAN_N1),
         _y("phần phương pháp", NHAN_PP, nhan=True))),
    ("PRISMA-ScR 2018", "2"): _g(
        ("tom_tat",), "Tóm tắt có cấu trúc của tổng quan phạm vi: mục tiêu, tiêu chí chọn, nguồn bằng chứng, cách lập "
                      "bản đồ dữ liệu, kết quả và kết luận.",
        (_y("tổng quan phạm vi", TC.TQ_PHAM_VI), _y("mục tiêu", r"mục (tiêu|đích)|nhằm|\bObjectives?\b|\baims?\b"),
         _y("tiêu chí chọn", r"tiêu (chuẩn|chí) (lựa )?chọn|đưa vào|eligib|inclusion"),
         _y("nguồn bằng chứng", r"cơ sở dữ liệu|PubMed|Embase|CINAHL|Scopus|nguồn (bằng chứng|tài liệu)|databases?|"
                                r"sources of evidence"),
         _y("cách lập bản đồ dữ liệu", r"lập bản đồ|charting|biểu mẫu (trích xuất|lập bản đồ)"),
         _y("phần kết quả", NHAN_KQ, nhan=True), _y("phần kết luận", NHAN_KL, nhan=True))),
    ("PRISMA-NMA 2015", "2"): _g(
        ("tom_tat",), "Tóm tắt có cấu trúc nêu phương pháp tổng hợp mạng lưới, có phần kết quả với ước lượng có số kèm "
                      "khoảng tin cậy/khả tín (có thể kèm xếp hạng điều trị).",
        (_y("phân tích gộp mạng lưới", TC.GOP_MANG_LUOI), _y("phần phương pháp", NHAN_PP, nhan=True),
         _y("phần kết quả", NHAN_KQ, nhan=True),
         _y("ước lượng có số kèm KTC/khoảng khả tín", _KTC_HOAC_KHA_TIN_SO, so_lieu=True))),
})

# ═════════════════════════════════ CONSORT 2025 (bản thảo RCT) ═════════════════════════════════
#: mã → (chương, tiêu chí, yếu tố, [áp dụng khi, lý do, cùng đoạn])
_CONSORT: Dict[str, tuple] = {
    "1a": (("tieu_de",), "Tiêu đề nêu đây là thử nghiệm ngẫu nhiên.",
           (_y("thử nghiệm ngẫu nhiên trong tiêu đề", r"ngẫu nhiên|randomi[sz]ed"),)),
    "1b": (("tom_tat",), "Tóm tắt có cấu trúc về thiết kế, phương pháp, kết quả và kết luận.",
           (_y("phần phương pháp", NHAN_PP, nhan=True), _y("phần kết quả", NHAN_KQ, nhan=True),
            _y("phần kết luận", NHAN_KL, nhan=True), _y("số liệu kết quả", SO_KQ, so_lieu=True))),
    "2": (("phuong_phap", "cuoi", "tom_tat"), "Nêu cơ quan đăng ký, mã số (kèm đường dẫn) và ngày đăng ký.",
          (_y("cơ quan đăng ký", TC.DANG_KY + r"|ISRCTN|ANZCTR|ChiCTR|CTRI|Thai Clinical Trials"),
           _y("mã số đăng ký", MA_DK), _y("đường dẫn tới bản ghi đăng ký", DUONG_DAN_DK),
           _y("ngày đăng ký", NGAY_DK))),
    "3": (("phuong_phap", "cuoi"), "Nêu nơi truy cập đề cương và kế hoạch phân tích thống kê.",
          (_y("truy cập đề cương", r"(đề cương|protocol)[^.]{0,160}(truy cập|công bố|đăng tải|cung cấp|tài liệu bổ "
                                   r"sung|phụ lục|theo yêu cầu|available|lưu (trữ|tại))"),
           _y("truy cập kế hoạch phân tích", r"(kế hoạch phân tích|\bSAP\b|statistical analysis plan)[^.]{0,160}"
                                             r"(truy cập|công bố|đăng tải|cung cấp|tài liệu bổ sung|phụ lục|theo yêu "
                                             r"cầu|available|lưu (trữ|tại))"))),
    "4": (("cuoi", "phuong_phap"), "Nêu nơi và cách truy cập dữ liệu cá nhân đã khử định danh (kèm từ điển dữ liệu), "
                                   "mã thống kê và tài liệu khác.",
          # 22/11/2026: «dữ liệu cá thể» = individual participant data (đã nhận bản tiếng Anh) — tuyên bố tác giả
          # của giả lập «Dữ liệu cá thể không chia sẻ công khai…» từng bị báo thiếu yếu tố này. Không vắt qua dòng: nhãn
          # «**Tính có sẵn dữ liệu:**» + chữ đầu dòng sau từng làm dòng NHÃN thành bằng chứng
          (_y("dữ liệu cá nhân đã khử định danh", r"dữ liệu[^.\n]{0,60}(khử định danh|giả danh|cá nhân|cá thể|gốc)|"
                                                  r"bộ dữ liệu|(không|chưa) chia sẻ dữ liệu|"
                                                  r"individual (participant )?data", so_lieu=True),
           _y("mã thống kê/từ điển dữ liệu", r"mã (phân tích|lệnh|thống kê|nguồn)|script|code|từ điển dữ liệu|"
                                             r"data dictionary|(không|chưa) chia sẻ", so_lieu=True),
           _y("cách truy cập", r"theo yêu cầu|kho (lưu trữ|dữ liệu)|repository|truy cập|cung cấp|on request",
              so_lieu=True))),
    "5a": (("cuoi", "phuong_phap"), "Nêu nguồn kinh phí, hỗ trợ khác (vd thuốc) và vai trò nhà tài trợ trong thiết kế, "
                                    "thực hiện, phân tích, báo cáo.",
           (_y("nguồn kinh phí/hỗ trợ", NGUON_KINH_PHI_BT), _y("vai trò nhà tài trợ", VAI_TRO_TAI_TRO_BT)), None, "",
           True),
    "5b": (("cuoi",), "Khai xung đột lợi ích tài chính và khác của các tác giả.",
           (_y("xung đột lợi ích", TC.XUNG_DOT + r"|competing interests?|conflicts? of interest"),)),
    "6": (("gioi_thieu",), "Nêu cơ sở khoa học và lý do thực hiện thử nghiệm.",
          (_y("trích dẫn nguồn", TRICH_DAN),
           _y("lý do/khoảng trống", r"khoảng trống|chưa (có|thấy|được|tìm thấy|rõ|biết)|còn (ít|hạn chế|thiếu)|"
                                    + _THIEU_KT + r"|cần (thiết|có)|uncertain"))),
    "7": (("gioi_thieu", "tom_tat"), "Nêu mục tiêu cụ thể về cả lợi ích và tác hại.",
          (_y("mục tiêu cụ thể", r"(nhằm|mục tiêu)[^.]{0,60}(đánh giá|so sánh|xác định|ước lượng|kiểm định)|"
                                 r"\bObjectives?\b"),
           _y("mục tiêu về tác hại/an toàn", MUC_TIEU_TAC_HAI))),
    "8": (("phuong_phap", "cuoi"), "Nêu chi tiết sự tham gia của người bệnh/công chúng vào thiết kế, thực hiện, báo cáo"
                                   " (hoặc nêu không có).",
          (_y("sự tham gia của người bệnh/công chúng", TC.PPI + r"|patient and public involvement"),)),
    "9": (("phuong_phap",), "Nêu loại thử nghiệm, tỷ lệ phân bổ và khung so sánh.",
          (_y("loại thử nghiệm", r"song song|bắt chéo|giai thừa|theo cụm|nhánh|parallel|crossover|cluster"),
           _y("tỷ lệ phân bổ", r"\b\d\s*:\s*\d\b|tỷ lệ (phân bổ|phân nhóm)|allocation ratio"),
           _y("khung so sánh", r"vượt trội|không kém|tương đương|thăm dò|superiority|non-inferiority|equivalence|"
                               r"exploratory"))),
    "10": (("phuong_phap", "ket_qua"), "Nêu thay đổi quan trọng sau khi bắt đầu thử nghiệm (kết cục/phân tích ngoài "
                                       "đề cương) kèm lý do — hoặc nêu không có.",
           (_y("thay đổi so với đề cương", r"(thay đổi|sửa đổi|điều chỉnh)[^.]{0,100}(đề cương|so với đề cương|sau khi"
                                           r" (bắt đầu|tiến hành))|không có (thay đổi|sửa đổi)[^.]{0,80}(đề cương|kết"
                                           r" cục|phân tích)|(đề cương|protocol)[^.]{0,80}không (thay đổi|sửa đổi)|"
                                           r"changes? to (the )?(trial )?protocol"),)),
    "11": (("phuong_phap",), "Nêu bối cảnh và địa điểm thực hiện.", (_y("nơi thực hiện", K.NOI),)),
    "12a": (("phuong_phap",), "Nêu tiêu chuẩn chọn người tham gia (chọn và loại).",
            (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON_BT), _y("tiêu chuẩn loại", TIEU_CHUAN_LOAI_BT))),
    "12b": (("phuong_phap",), "Nêu tiêu chuẩn chọn cơ sở và người thực hiện can thiệp.",
            (_y("tiêu chuẩn cơ sở/người thực hiện", r"tiêu chuẩn.{0,80}(cơ sở|người thực hiện|điều dưỡng|phẫu thuật "
                                                   r"viên|bác sĩ thực hiện)"),),
            r"phẫu thuật viên|người thực hiện can thiệp|đa trung tâm|nhiều (cơ sở|trung tâm)",
            "can thiệp do người có kỹ năng riêng thực hiện hoặc đa cơ sở"),
    "13": (("phuong_phap",), "Mô tả can thiệp và nhóm chứng đủ để lặp lại.",
           (_y("nhóm can thiệp", r"nhóm can thiệp|nhánh can thiệp|intervention (group|arm)"),
            _y("nhóm chứng", r"nhóm (đối )?chứng|nhánh chứng|control (group|arm)|comparator"),
            _y("liều/tần suất/thời gian", LIEU_CAN_THIEP))),
    # 15/12/2026 (CONSORT-Outcomes 2022, PMID 36511921 — đã gộp vào mục 14 CONSORT 2025): thêm chỉ số phân tích và
    # cách tổng hợp; trước đây tiêu chí ghi «cách tổng hợp» mà yếu tố chỉ đo kết cục chính/phụ và thời điểm
    "14": (("phuong_phap",), "Nêu kết cục chính và phụ định trước: biến đo, chỉ số phân tích, cách tổng hợp, "
                             "thời điểm.",
           (_y("kết cục chính", r"kết cục chính|primary outcome"), _y("kết cục phụ", r"kết cục phụ|secondary outcome"),
            _y("thời điểm đánh giá", r"(tại|sau|ở) (tháng|tuần|ngày|thời điểm)|tháng thứ \d+|at \d+ (weeks|months)"),
            _y("chỉ số phân tích", r"chỉ số phân tích|analysis metric|giá trị cuối|final value|"
                                   r"thay đổi so với (giá trị )?ban đầu|change from baseline|"
                                   r"thời gian (đến|tới) (biến cố|sự kiện)|time[- ]to[- ](event|first)"),
            _y("cách tổng hợp", r"cách tổng hợp|method of aggregation|aggregated? (as|by)|"
                                r"tổng hợp (bằng|theo|dưới dạng)"))),
    "15": (("phuong_phap",), "Nêu cách định nghĩa và đánh giá tác hại.",
           (_y("tác hại/biến cố bất lợi", r"biến cố (bất lợi|không mong muốn)|tác dụng (phụ|không mong muốn)|tác hại|"
                                          r"adverse events?|harms?"),
            _y("cách đánh giá/ghi nhận", r"ghi nhận|đánh giá|theo dõi|thu thập|báo cáo|hệ thống|assess")), None, "",
           True),
    "16a": (("phuong_phap",), "Nêu cách xác định cỡ mẫu và mọi giả định.",
            (_y("công thức/phương pháp", TC.CONG_THUC_CO_MAU),
             _y("tham số có nguồn", THAM_SO_CO_NGUON_BT),
             _y("cỡ mẫu cuối cùng", TC.CO_MAU_CUOI))),
    "16b": (("phuong_phap",), "Giải thích phân tích giữa kỳ và quy tắc dừng (hoặc nêu không có).",
            (_y("giữa kỳ/quy tắc dừng", r"phân tích giữa kỳ|quy tắc dừng|dừng sớm|interim|stopping"),)),
    "17a": (("phuong_phap",), "Nêu ai tạo trình tự ngẫu nhiên và bằng phương pháp nào.",
            (_y("phương pháp tạo trình tự", TC.CACH_TAO_TRINH_TU), _y("người tạo", TC.NGUOI_TAO_TRINH_TU))),
    "17b": (("phuong_phap",), "Nêu kiểu ngẫu nhiên hoá và giới hạn (phân tầng, khối, cỡ khối).",
            (_y("kiểu ngẫu nhiên hoá", r"khối|ngẫu nhiên (đơn|giản đơn)|phân tầng|không phân tầng|tối thiểu hoá|"
                                       r"block|stratif|minimi[sz]"),)),
    "18": (("phuong_phap",), "Nêu cơ chế thực hiện trình tự phân bổ và cách giấu đến khi phân bổ.",
           (_y("giấu phân bổ", TC.GIAU_PHAN_BO + r"|concealment|sealed"),)),
    "19": (("phuong_phap",), "Nêu người tuyển và người phân bổ có tiếp cận trình tự hay không.",
           (_y("kiểm soát tiếp cận trình tự", r"(tiếp cận|biết|giữ) (trình tự|danh sách)|người tuyển.{0,120}"
                                              r"(không|chỉ)|độc lập (sinh|giữ)|access to the (allocation|random)|"
                                              r"người không tham gia (tuyển|phân bổ)[^.]{0,40}giữ"),)),
    "20a": (("phuong_phap",), "Nêu ai được làm mù sau phân bổ (hoặc nêu nhãn mở).",
            (_y("làm mù", r"làm mù|che giấu|mù (đơn|đôi)|nhãn mở|blind|open[- ]label|mask"),
             _y("đối tượng làm mù", AI_LAM_MU))),
    "20b": (("phuong_phap",), "Nếu làm mù: nêu cách làm mù và độ tương tự của can thiệp.",
            (_y("cách làm mù", r"(giống|tương tự) nhau|giả dược|cách làm mù|che (nhãn|mã)|tách (biệt|riêng) (vai trò|"
                               r"người)|placebo|identical|similar"),), TC.LAM_MU, "có làm mù"),
    # 22/11/2026 (thử nghiệm không kém hơn giả lập): SAP §4 «Hiệu tỷ lệ (risk difference) + 95%CI (Newcombe) so với
    # biên Δ» là phương pháp so sánh nhóm nhưng không khớp TC.PP_THONG_KE ⇒ THIẾU GIẢ. Chỉ thêm TÊN phương pháp: «CI»
    # trơn có ở câu cố định «mọi ước lượng kèm 95%CI» của MỌI bản thảo; «hiệu số tỷ lệ» có ở dòng thiết kế «biên hiệu
    # số tỷ lệ −10 điểm %» (mô tả biên, không phải phương pháp) — cả hai sẽ thành bằng chứng giả.
    "21a": (("phuong_phap",), "Nêu phương pháp thống kê so sánh các nhóm cho kết cục chính, phụ và tác hại.",
            (_y("phương pháp thống kê cho kết cục chính", PP_KET_CUC_CHINH),)),
    "21b": (("phuong_phap",), "Định nghĩa ai được đưa vào từng phân tích và ở nhóm nào.",
            (_y("quần thể phân tích", TC.QUAN_THE_PHAN_TICH),)),
    "21c": (("phuong_phap",), "Nêu cách xử lý dữ liệu thiếu trong phân tích.",
            (_y("dữ liệu thiếu", TC.DU_LIEU_THIEU), _y("phương pháp xử lý", TC.XU_LY_THIEU)), None, "", True),
    "21d": (("phuong_phap",), "Nêu phân tích bổ sung (nhóm nhỏ, độ nhạy), phân biệt định trước với hậu kiểm.",
            (_y("phân tích bổ sung", r"phân tích (độ nhạy|phân nhóm|nhóm nhỏ)|sensitivity|subgroup"),
             _y("định trước/hậu kiểm", BO_SUNG_DINH_TRUOC))),
    "22a": (("ket_qua",), "Theo từng nhóm: số được phân bổ ngẫu nhiên, nhận can thiệp dự định, được phân tích kết cục "
                          "chính.",
            (_y("số được phân bổ ngẫu nhiên", SO_NGUOI + r"[^.;]{0,60}(phân bổ|chia|được) ngẫu nhiên|"
                                              r"(phân bổ|chia) ngẫu nhiên[^.;]{0,40}" + SO_NGUOI + "|"
                                              r"\d+ (participants|patients)[^.;]{0,40}randomi[sz]ed"),
             _y("số nhận can thiệp", r"nhận (can thiệp|đủ|đúng|nhánh)|được (can thiệp|điều trị)|received"),
             _y("số được phân tích kết cục chính", SO_NGUOI + r"[^.;]{0,80}(được )?phân tích|"
                                                   r"phân tích[^.;\n]{0,30}:\s*[Nn]\s*=\s*\d|"
                                                   r"\d+ (participants|patients)[^.;]{0,60}analy[sz]ed"),
             _y("theo từng nhóm", r"nhóm (can thiệp|chứng|đối chứng)|mỗi nhóm|từng nhóm|hai nhóm|each group"))),
    # một yếu tố: mất/loại KÈM lý do, HOẶC câu «không có người mất theo dõi» (không có ai thì không có lý do —
    # phiên «G7 đọc sổ sàng lọc» báo thiếu giả 22/11/2026)
    "22b": (("ket_qua",), "Theo từng nhóm: số mất/loại sau phân bổ kèm lý do (hoặc nêu không có ai).",
            (_y("mất/loại sau phân bổ kèm lý do, hoặc nêu không có",
                r"(mất theo dõi|bỏ cuộc|rút khỏi|bị loại|ngừng|lost to follow|withdr)[^.]{0,120}(lý do|vì|do |"
                r"reason)|(lý do|vì|do )[^.]{0,120}(mất theo dõi|bỏ cuộc|rút khỏi|bị loại)|"
                r"không (có|ghi nhận) (người |ai |trường hợp )?(nào )?(mất theo dõi|bỏ cuộc|rút khỏi|bị loại|mất|bỏ)|"
                r"no (participants? )?(were )?(lost|withdr)"),)),
    "23a": (("ket_qua",), "Nêu các mốc ngày tuyển và theo dõi kết cục lợi ích và tác hại.",
            (_y("mốc ngày", K.NGAY), _y("tuyển/theo dõi", r"tuyển|theo dõi|recruit|follow"))),
    "23b": (("ket_qua", "ban_luan"), "Nêu lý do thử nghiệm kết thúc hoặc dừng.",
            (_y("lý do dừng/kết thúc", r"(dừng|kết thúc|ngừng)[^.]{0,80}(vì|do|lý do)|stopped (early )?because"),),
            r"dừng sớm|kết thúc sớm|ngừng (thử nghiệm|tuyển) sớm|stopped early", "thử nghiệm dừng sớm"),
    "24a": (("ket_qua",), "Mô tả can thiệp và nhóm chứng như thực tế đã thực hiện (người thực hiện, tuân thủ, đúng kế "
                          "hoạch).",
            # 05/12/2026: «tuân thủ» sau «lọc theo»/«bất kể» là câu MẪU SỐ của phân tích (mục 16: «… không lọc theo
            # tuân thủ»), không nói can thiệp đã thực hiện thế nào — từng làm 24a đạt giả ở bản thảo bắt chéo, bậc thang
            # 25/12/2026: thêm số, và bỏ câu «tuân thủ … không được phân tích»
            (_y("thực hiện thực tế/tuân thủ", THUC_HIEN_THUC_TE),)),
    # 22/11/2026 (giả lập đầu–cuối RCT): «chăm sóc thường quy» là TÊN NHÓM CHỨNG — «`0` = Chăm sóc thường quy» (mã
    # nhóm trong dữ liệu khoá), «nhóm chăm sóc thường quy: 118», «so với chăm sóc thường quy» — từng làm 24b ĐẠT GIẢ.
    # Chỉ nhận cụm này khi câu nói mỗi nhóm NHẬN nó («cả hai nhóm tiếp tục chăm sóc thường quy»).
    "24b": (("ket_qua",), "Nêu chăm sóc đồng thời mỗi nhóm nhận được.",
            (_y("chăm sóc đồng thời", r"chăm sóc (đồng thời|đi kèm)|(nhận|tiếp tục|duy trì|vẫn được|đều được|cùng "
                                      r"được)[^.;\n]{0,40}chăm sóc thường quy|điều trị (đi kèm|phối hợp|đồng thời|nền)|"
                                      r"thuốc (dùng )?(kèm|phối hợp)|concomitant"),)),
    "25": (("ket_qua",), "Có bảng đặc điểm nền nhân khẩu và lâm sàng theo từng nhóm.",
           (_y("bảng đặc điểm nền", r"(Bảng|Table)\s*\d+[.:]?[^\n]{0,20}(Đặc điểm|baseline|characteristics)|"
                                    r"Đặc điểm (nền|ban đầu|chung)", de_muc=True),
            _y("theo nhóm", BANG_NEN_THEO_NHOM))),
    "26": (("ket_qua",), "Mỗi kết cục chính và phụ theo nhóm: số phân tích, số có dữ liệu, kết quả từng nhóm, hiệu ứng "
                         "kèm độ chính xác; kết cục nhị phân trình bày cả hiệu ứng tuyệt đối và tương đối.",
           (_y("số được phân tích theo nhóm", r"\bn\s*=\s*\d|\d+\s*/\s*\d+|\d+ người"),
            _y("ước lượng hiệu ứng kèm KTC", r"KTC|khoảng tin cậy|\bCI\b"),
            _y("hiệu ứng tuyệt đối (kết cục nhị phân)", NGUY_CO_TUYET_DOI + r"|\bRD\b",
               khi=KET_CUC_NHI_PHAN),
            _y("hiệu ứng tương đối (kết cục nhị phân)", DO_LUONG_TUONG_DOI, khi=KET_CUC_NHI_PHAN))),
    "27": (("ket_qua",), "Báo cáo mọi tác hại hoặc biến cố ngoài ý muốn ở mỗi nhóm.",
           (_y("tác hại theo nhóm kèm số", TAC_HAI_CO_SO_BT),)),
    "28": (("ket_qua",), "Báo cáo các phân tích khác (nhóm nhỏ, độ nhạy), phân biệt định trước với hậu kiểm.",
           (_y("kết quả phân tích khác", PHAN_TICH_KHAC),
            _y("định trước/hậu kiểm", r"định trước|tiền định|khai trước|post[- ]hoc|hậu kiểm|pre-?specified")),
           PHAN_TICH_KHAC, "có phân tích nhóm nhỏ/độ nhạy"),
    "29": (("ban_luan",), "Diễn giải nhất quán với kết quả, cân đối lợi ích và tác hại, xét bằng chứng liên quan.",
           (_y("cân đối lợi ích và tác hại", r"(lợi ích|hiệu quả)[^.]{0,200}(tác hại|an toàn|biến cố|bất lợi)|"
                                             r"(tác hại|an toàn|biến cố|bất lợi)[^.]{0,200}(lợi ích|hiệu quả)|"
                                             r"benefits?[^.]{0,120}harms?"),
            _y("đối chiếu bằng chứng khác (có trích dẫn)", SO_SANH_Y_VAN))),
    "30": (("ban_luan",), "Bàn hạn chế: nguồn sai lệch, thiếu chính xác, suy rộng và (khi có) đa so sánh.",
           (_y("sai lệch", r"sai lệch|sai số|thiên lệch|bias"),
            _y("thiếu chính xác", r"(thiếu )?chính xác|cỡ mẫu (nhỏ|hạn chế|không đủ)|(khoảng tin cậy|KTC)[^.;\n]{0,40}"
                                  r"rộng|(không|chưa) đủ lực|lực (thống kê|mẫu)|imprecis|power"),
            _y("suy rộng", TC.SUY_RONG + r"|một (cơ sở|trung tâm|bệnh viện)|đơn trung tâm|generali[sz]ab"),
            _y("đa so sánh", r"đa (so sánh|kiểm định)|nhiều (so sánh|kiểm định|phép kiểm)|multiplicity|Bonferroni",
               khi=r"phân tích (phân nhóm|nhóm nhỏ)|nhiều kết cục phụ|subgroup"))),
}


# ─────────── CONSORT factorial 2023 (bản thảo thử nghiệm ngẫu nhiên giai thừa — biến thể factorial_rct) ───────────
# 17/12/2026 (loại 13/23, trọn vòng `rct_giai_thua`): Kahan 2023 (JAMA 2023;330(21):2106-14, PMID 38051324). Mục 1b,
# 7b, 13b, 14a ở đề cương là «bao_cao» không có tiêu chí ⇒ bản thảo giai thừa luôn «chưa đo được»; mục kết quả 13a,
# 16, 17a, 18b chỉ có biểu thức KẾ HOẠCH của K17 ⇒ câu kế hoạch chép sang Kết quả đã đủ đạt dù không có con số. Ghi
# đè: 1b theo Bảng 3 của Kahan 2023 (thiết kế giai thừa, các so sánh chính, số người phân bổ, kết quả mỗi so sánh chính
# kèm độ chính xác, tương tác); 7b chỉ áp khi bản thảo nói có phân tích giữa kỳ; mục kết quả giữ yếu tố K17 và đòi SỐ.
_yt_gt = lambda ma: TC._CONSORT_GIAI_THUA[ma][3]  # noqa: E731 — yếu tố K17 của mục (dùng lại, không chép biểu thức)
_SO_NGUOI_GT = r"\d+\s*người[^.\n]{0,60}(được phân bổ|được (ngẫu nhiên|chia)|nhận can thiệp|được (đưa vào )?phân tích)"
_KTC_SO_GT = TC._cung_cau(KTC_CO_SO_BT, TC.SO_SANH_CHINH + r"|(mỗi|từng) yếu tố|yếu tố (A|B)", 240)
_KTC_SO_TUONG_TAC = TC._cung_cau(r"tương tác", KTC_CO_SO_BT, 200)
_MAT_SO_GT = (r"(\d+\s*người|không có người nào)[^.\n]{0,60}(không nhận|mất theo dõi|bị loại|rút|ngừng|thiếu kết cục)")
_GHI_DE.update({
    ("CONSORT factorial 2023", "1b"): _g(
        ("tom_tat",), "Tóm tắt theo Bảng 3 của Kahan 2023: thiết kế giai thừa, các so sánh chính, số người được "
                      "phân bổ, kết quả của mỗi so sánh chính kèm độ chính xác và ước lượng tương tác.",
        (_y("thiết kế giai thừa", TC.GIAI_THUA_RE),
         _y("số người được phân bổ hoặc phân tích", _SO_NGUOI_GT, so_lieu=True),
         _y("kết quả so sánh chính kèm KTC có số", _KTC_SO_GT, so_lieu=True),
         _y("tương tác", r"tương tác|interaction"))),
    ("CONSORT factorial 2023", "7b"): _g(
        ("phuong_phap",), "Khi có phân tích giữa kỳ: giải thích và quy tắc dừng cho từng so sánh chính.",
        (_y("quy tắc dừng theo so sánh chính", TC._cung_cau(r"quy tắc dừng|dừng sớm|ngưỡng dừng",
                                                         TC.SO_SANH_CHINH + r"|(mỗi|từng) yếu tố", 200)),),
        # «có phân tích giữa kỳ: không» (nhãn–giá trị bản thảo G7) KHÔNG phải có phân tích giữa kỳ — cùng điều kiện
        # với mục quy tắc dừng của thử nghiệm không kém hơn (tieu_chi_chuan_de_cuong, 22/11/2026)
        khi=r"(có|tiến hành|thực hiện|dự kiến) phân tích giữa kỳ(?!\s*:\s*(không|chưa))|interim analys",
        ly_do="có phân tích giữa kỳ"),
    ("CONSORT factorial 2023", "13a"): _g(
        ("ket_qua",), "Cho từng so sánh chính (hoặc từng nhóm điều trị): số người được phân bổ ngẫu nhiên, nhận can "
                      "thiệp dự định và được phân tích kết cục chính — có số.",
        (*_yt_gt("13a"), _y("số người theo so sánh chính hoặc nhóm điều trị", _SO_NGUOI_GT, so_lieu=True))),
    ("CONSORT factorial 2023", "13b"): _g(
        ("ket_qua",), "Cho từng so sánh chính (hoặc từng nhóm điều trị): số người mất theo dõi hoặc bị loại sau ngẫu "
                      "nhiên hoá, kèm lý do — có số.",
        (_y("mất/loại theo so sánh chính hoặc nhóm điều trị", TC._cung_cau(
            r"loại|mất|rút|ngừng|thiếu kết cục", TC.SO_SANH_CHINH + "|" + TC.NHOM_DIEU_TRI_GT + r"|(mỗi|từng) nhóm",
            240)),
         _y("số người mất/loại", _MAT_SO_GT, so_lieu=True))),
    ("CONSORT factorial 2023", "14a"): _g(
        ("phuong_phap", "ket_qua"), "Thời gian tuyển và theo dõi (cho từng yếu tố khi khác nhau) — có ngày tháng.",
        (_y("thời gian tuyển và theo dõi", K.NGAY),)),
    ("CONSORT factorial 2023", "16"): _g(
        ("ket_qua",), "Cho từng so sánh chính: số người (mẫu số) trong từng phân tích và phân tích theo nhóm đã "
                      "phân bổ ban đầu — có số.",
        (*_yt_gt("16"), _y("số người của phân tích", r"\d+\s*người[^.\n]{0,80}(phân tích|mẫu số)|(phân tích|mẫu số)"
                                                     r"[^.\n]{0,80}\d+\s*người", so_lieu=True))),
    ("CONSORT factorial 2023", "17a"): _g(
        ("ket_qua",), "Cho từng so sánh chính: hiệu ứng ước tính kèm độ chính xác (KTC 95%), và ước lượng tương tác "
                      "kèm độ chính xác cho kết cục chính — có số.",
        (_y("hiệu ứng so sánh chính kèm KTC có số", _KTC_SO_GT, so_lieu=True),
         _y("tương tác kèm KTC có số", _KTC_SO_TUONG_TAC, so_lieu=True))),
    ("CONSORT factorial 2023", "18b"): _g(
        ("ket_qua",), "Luồng người tham gia và kết cục trình bày theo từng nhóm điều trị (chứng kép, chỉ A, chỉ B, "
                      "A + B), bên cạnh theo so sánh chính — có số.",
        (*_yt_gt("18b"), _y("số liệu theo nhóm điều trị", TC._cung_cau(TC.NHOM_DIEU_TRI_GT, r"\d", 120),
                            so_lieu=True))),
})

#: 05/12/2026 (chip «K18 bản thảo áp chuẩn của biến thể», trọn vòng `rct_buoc_thang`): CONSORT 2025 22a/25 đòi số và
#: bảng nền «theo từng NHÓM» — thử nghiệm bậc thang và bắt chéo không có nhóm song song. Chuẩn của biến thể thay đơn vị
#: (nguyên văn, đã đọc toàn văn PMC): CONSORT-SW 2018 (Hemming 2018, PMID 30413417) mục 13a/15 «for each treatment
#: condition or allocated sequence»; CONSORT crossover 2019 (Dwan 2019, PMID 31366597) mục 13a «separately for each
#: sequence and period», mục 15 «by sequence and period» (E&E: đặc điểm ổn định trình bày một lần; bảng mẫu của bài theo
#: trình tự). Từ khi G7 viết đúng đơn vị đó, đòi chữ «nhóm» làm 22a/25 THIẾU giả (đo: bản thảo bậc thang trọn vòng).
#: Chỉ thay ĐÚNG yếu tố đơn vị (và «nhận can thiệp» của bậc thang — hộp «Nhận điều kiện theo lịch đã phân bổ»), chỉ khi
#: biến thể được khai — mẫu chung của RCT song song giữ nguyên.
_DON_VI_SW = (r"(điều kiện|trình tự) (can thiệp|chứng)|(mỗi|từng|theo) (điều kiện|trình tự)|"
              r"each (treatment )?condition|allocated sequence")
_DON_VI_BC_NEN = r"(theo|mỗi|từng) trình tự|trình tự (can thiệp|chứng)|by sequence"
_DON_VI_N1 = (r"ghi danh|(tuyển|đưa|ghi tên) vào loạt (các )?thử nghiệm N[\s-]?of[\s-]?1|enrolled")
_DON_VI_N1_NEN = r"người tham gia (của )?(cả )?loạt (các )?thử nghiệm N[\s-]?of[\s-]?1"
_CONSORT_BIEN_THE: Dict[str, Dict[str, tuple]] = {
    "stepped_wedge": {
        "22a": ("Theo từng điều kiện hoặc trình tự được phân bổ (CONSORT-SW 2018 mục 13a): số được phân bổ, nhận điều "
                "kiện dự định, được phân tích kết cục chính.",
                {"số nhận can thiệp": _y("số nhận điều kiện dự định",
                                         r"(?<!hông )nhận (điều kiện|can thiệp)[^.;\n]{0,40}\d|received intended",
                                         so_lieu=True),
                 "theo từng nhóm": _y("theo từng điều kiện hoặc trình tự", _DON_VI_SW)}),
        "25": ("Có bảng đặc điểm nền theo điều kiện hoặc trình tự được phân bổ (CONSORT-SW 2018 mục 15).",
               {"theo nhóm": _y("theo điều kiện hoặc trình tự", _DON_VI_SW)}),
    },
    "crossover": {
        "22a": ("Số được phân bổ, nhận can thiệp dự định, được phân tích kết cục chính — riêng từng trình tự và giai "
                "đoạn (CONSORT crossover 2019 mục 13a).",
                {"theo từng nhóm": _y("theo từng trình tự và giai đoạn", TC.TRINH_TU_VA_GIAI_DOAN)}),
        "25": ("Có bảng đặc điểm nền theo trình tự (CONSORT crossover 2019 mục 15).",
               {"theo nhóm": _y("theo trình tự", _DON_VI_BC_NEN)}),
    },
    # 15/12/2026 (thí điểm/khả thi): CONSORT Pilot 2016 (Eldridge 2016, PMID 27777223) thay mục kết quả 17a bằng «kết
    # quả từng mục tiêu kèm độ bất định, theo nhóm khi phù hợp» và ghi 17b (hiệu ứng tuyệt đối + tương đối của kết cục
    # nhị phân) «Not applicable» — thí điểm không ước lượng hiệu quả so sánh (Thabane 2010, PMID 20053272). Đo trên bản
    # thảo lượt giả lập rct_thi_diem: CONSORT 2025 mục 26 đòi hai hiệu ứng đó vì kết cục là tỷ lệ ⇒ «thiếu» sai chuẩn.
    "pilot_feasibility": {
        "26": ("Mỗi chỉ số khả thi và kết cục mô tả: số phân tích, kết quả kèm KTC có số, theo nhóm phân bổ khi phù "
               "hợp (CONSORT Pilot 2016 mục 17a; 17b không áp dụng).",
               {"hiệu ứng tuyệt đối (kết cục nhị phân)": _y("chỉ số khả thi kèm KTC có số", _TY_LE_KTC_SO,
                                                            so_lieu=True),
                "hiệu ứng tương đối (kết cục nhị phân)": _y("theo nhóm phân bổ", r"(ở|theo|mỗi|từng) nhóm|nhóm (can "
                                                                                 r"thiệp|chứng|đối chứng)")}),
    },
    # 11/12/2026 (YC-06, trọn vòng loạt N-of-1): bảng kiểm CENT 2015 (CC BY 4.0, consort-spirit.org — đọc 11/12/2026)
    # thay mục 13a bằng 13a.1 (số và trình tự giai đoạn hoàn thành) và 13a.2 «For series»: số người được ghi danh,
    # được phân bổ can thiệp và được phân tích kết cục chính — KHÔNG «for each group»; mục 15 giữ nguyên (chỉ dấu †
    # về thông tin định danh) nhưng mọi người tham gia nhận MỌI can thiệp ⇒ quần thể nền là cả loạt (không có nhóm).
    "n_of_1": {
        "22a": ("Cho cả loạt (CENT 2015 mục 13a.2): số người được ghi danh, được phân bổ can thiệp và được phân tích "
                "kết cục chính.",
                {"theo từng nhóm": _y("cho cả loạt thử nghiệm N-of-1 (số người được ghi danh)", _DON_VI_N1)}),
        "25": ("Có bảng đặc điểm nền của người tham gia loạt thử nghiệm N-of-1 (CONSORT mục 15 giữ nguyên trong CENT "
               "2015; mọi người nhận mọi can thiệp).",
               {"theo nhóm": _y("của người tham gia cả loạt", _DON_VI_N1_NEN)}),
    },
}


# ─────────── STROBE-EPIC 2026 (bài báo ước lượng tỷ lệ hiện mắc/mới mắc) ───────────
# 22/12/2026: Murthy 2026 (PMID 42475690). Mục 1.1–1.3 chỉ áp ở bài báo (đề cương ghi «bao_cao», không có yếu tố ⇒ «chưa
# đo được» nếu không ghi đè); mục 15.1, 16.1, 16.2 ở đề cương là kế hoạch ⇒ ở Kết quả phải có SỐ. Mức chặn theo đợt
# chuẩn giữ nguyên từ mục gốc (`sang_ban_thao`).
_EPIC_TU_MAU = r"\d+\s*/\s*\d+|\d[\d.,]*\s*(trên|trong) (tổng số )?\d+|\b[nN]\s*=\s*\d+|" + SO_NGUOI
_EPIC_TY_LE_KTC = TC._cung_cau(r"\d+([.,]\d+)?\s*%|\d+([.,]\d+)?\s*(/|trên)\s*(1\.?000|10\.?000|100\.?000)",
                               TC._EPIC_BAT_DINH, 160)
_GHI_DE.update({
    ("STROBE-EPIC 2026", "1.1"): _g(
        ("tieu_de", "tom_tat"), "Nhan đề hoặc tóm tắt dùng đúng thuật ngữ tỷ lệ hiện mắc/mới mắc (hoặc tỷ lệ của bệnh "
                                "nêu tên) khi đó là mục tiêu chính.",
        (_y("thuật ngữ tỷ lệ hiện mắc/mới mắc", K.TY_LE_MAC_BENH),)),
    ("STROBE-EPIC 2026", "1.2"): _g(
        ("tom_tat",), "Tóm tắt nêu cách chọn người tham gia, quần thể, nơi và thời gian.",
        (_y("cách chọn", r"ngẫu nhiên|liên tiếp|thuận tiện|toàn bộ|chọn mẫu|random|consecutive|convenience|census"),
         _y("quần thể", r"người (bệnh|dân|lớn|từ|tham gia)|bệnh nhân|trẻ|phụ nữ|adults?|patients?|children|residents?"),
         _y("nơi", r"[Bb]ệnh viện|[Kk]hoa|phòng khám|tỉnh|thành phố|huyện|xã|hospital|clinic|province|city|district"),
         _y("thời gian", K.NGAY + r"|\b(19|20)\d{2}\b"))),
    ("STROBE-EPIC 2026", "1.3"): _g(
        ("tom_tat",), "Tóm tắt nêu tử số, mẫu số và tỷ lệ kèm độ bất định.",
        (_y("tử số và mẫu số", _EPIC_TU_MAU, so_lieu=True),
         _y("tỷ lệ kèm độ bất định", _EPIC_TY_LE_KTC, so_lieu=True))),
    ("STROBE-EPIC 2026", "15.1"): _g(
        ("ket_qua",), "Báo cáo số ca của toàn bộ quần thể nghiên cứu, rồi theo phân nhóm liên quan.",
        (*TC._STROBE_EPIC["15.1"][3], _y("số ca có số", _EPIC_TU_MAU, so_lieu=True))),
    ("STROBE-EPIC 2026", "16.1"): _g(
        ("ket_qua",), "Báo cáo tử số và mẫu số thô của mỗi tỷ lệ.",
        (_y("tử số và mẫu số có số", _EPIC_TU_MAU, so_lieu=True),)),
    ("STROBE-EPIC 2026", "16.2"): _g(
        ("ket_qua",), "Báo cáo tỷ lệ chưa hiệu chỉnh (và hiệu chỉnh nếu có) kèm độ bất định.",
        (_y("tỷ lệ kèm độ bất định", _EPIC_TY_LE_KTC, so_lieu=True),)),
})


# ─────────── SAGER 2016 (bài báo có phân tích hoặc so sánh theo giới tính) ───────────
# 26/12/2026: Heidari 2016 (PMID 29451543), Bảng 1 — 12 ý viết cho bài báo. Bảng 2 là câu hỏi cho người soạn đề cương
# nên không chấm lại ở bài. Mục ghi «where relevant», «where appropriate», «if only one sex», «in clinical trials», «if
# a sex and gender analysis was not conducted» là mục có điều kiện. Mức chặn theo đợt chuẩn giữ nguyên từ mục gốc.
_SG_NAM, _SG_NU = TC._NAM, TC._NU
#: số của kết quả: thập phân, phần trăm, tử số trên mẫu số; «n = 900» hay «< 140/90 mmHg» ở tên phân tích không phải
_SG_SO = r"(?:\d+[.,]\d+|\d+ ?%|\d+/\d+(?!\d| ?mm))"
#: phần trăm, tử số trên mẫu số tự nó là một kết quả; số thập phân trơn thì câu phải nêu thước đo hoặc độ bất định
_SG_TY_LE = r"(?:\d+(?:[.,]\d+)? ?%|\d+/\d+(?!\d| ?mm))"
_SG_THUOC_DO = (r"\bKTC\b|\bCI\b|khoảng tin cậy|±|(?<![\w-])a?(?:OR|RR|HR|PR|IRR|SHR|MD)(?![\w-])|"
                r"(?<![\w-])p\s*[=<>≤≥]|tỷ (?:lệ|số|suất)|hiệu số|chênh lệch|hệ số|trung bình|điểm")
#: hai giới nêu thành một cặp: số đứng cạnh cặp là số của cặp, chưa phải của giới nào
_SG_NOI_CAP = tuple(f"{noi}{o}" for noi in ("và ", "với ", "so với ", "hay ", "hoặc ")
                    for o in ("", "ở ", "cho ", "của "))
#: «ở nam và nữ lần lượt là 46,4% và 54,1%»: đủ số của cả hai; «chênh lệch giữa nam và nữ lần lượt là…» thì không
_SG_LAN_LUOT = (rf"^(?!\s*\|)(?=[^\n]*?(?:lần lượt|tương ứng|respectively))(?=[^\n]*?(?<!giữa ){DGT.CAP})"
                rf"[^\n]*?{_SG_SO}[^\n]*?{_SG_SO}")
#: «nữ đạt đích nhiều hơn nam (54,1% so với 46,4%)»: một ngoặc đủ số của cả hai giới
_SG_HON = "|".join(rf"{a}[^.;|\n]{{0,80}}? hơn (?:so với )?(?:ở )?(?:(?:người bệnh|bệnh nhân|nhóm|người) )?{b}\s*"
                   rf"\([^()\n]*?{_SG_SO}[^()\n]*?(?:so với|và|với)[^()\n]*?{_SG_SO}"
                   for a, b in ((_SG_NAM, _SG_NU), (_SG_NU, _SG_NAM)))
#: đặc điểm của mẫu, không phải kết quả
_SG_DAC_DIEM = (r"tuổi (?:trung (?:bình|vị)|của)|độ tuổi|(?<![\w-])BMI(?![\w-])|chỉ số khối|cân nặng|chiều cao|học vấn|"
                r"nghề nghiệp")
#: bảng đặc điểm nền mở bằng cột «Đặc điểm», «Biến số»: «| Nam | 60 (55,0%) |» ở đó chỉ là cơ cấu mẫu
_SG_BANG_NEN = r"⟦\s*\|\s*[*`]*(?:đặc điểm|biến|thông số|yếu tố|characteristic|variable)"


def _sg_so_lieu(gioi: str, kia: str, ten_kia: str) -> str:
    """Số liệu kết quả của một giới: số đứng cạnh giới đó trong câu văn mà không bị giới kia xen giữa («chênh lệch giữa
    nam và nữ là 1,2» chưa phải số của nam hay của nữ), hàng bảng kết quả của giới đó, hoặc bảng có cột của giới đó;
    hàng «Giới: nam, n (%)» của bảng đặc điểm chỉ là cơ cấu mẫu. Nói thẳng «không có kết quả của phân nhóm nữ» cũng đủ:
    lý do và hệ quả là việc của B1.8b, B1.8c. 26/12/2026: tên phân tích «… ở nam và ở nữ, n = 900» từng được tính là số
    liệu của cả hai giới. 27/12/2026: «nam đạt đích 46,4%» từng bị coi là thiếu vì không có chữ «ở», còn «| Nam |
    60 (55,0%) |» của Bảng 1 thì được tính."""
    c = r"(?:[^.|\n]|\.(?=\S))"  # trong một câu, qua được dấu chấm phẩy: «OR ở nam: 1,43; ở nữ: 2,13»
    gan = rf"(?:(?!{kia}){c}){{0,80}}?"
    rieng = "".join(f"(?<!{t} {noi})" for t in (ten_kia, f"{ten_kia} giới") for noi in _SG_NOI_CAP) + gioi
    cau = rf"(?:^(?!\s*\|)|(?<=[.!?]\s))(?!{c}*?(?:{_SG_DAC_DIEM}))"
    hang, o_dau = r"^\s*\|(?!\s*[*`]*(?:giới|gioi|sex|gender))", r"[^|\n]*"
    co_do = r"±|\d+/\d+(?!\d| ?mm)|\d\s*(?:–|—|-|;|đến|to)\s*[-−]?\d"  # khoảng tin cậy, tử số trên mẫu số
    return (rf"{cau}{c}*?(?:{rieng}{gan}{_SG_TY_LE}|{_SG_TY_LE}{gan}{rieng})|"
            rf"{cau}(?={c}*?(?:{_SG_THUOC_DO})){c}*?(?:{rieng}{gan}{_SG_SO}|{_SG_SO}{gan}{rieng})|"
            rf"{_SG_LAN_LUOT}|{_SG_HON}|"
            rf"{hang}{o_dau}{gioi}{o_dau}\|(?:[^\n⟦]*?(?:{co_do})|(?![^\n]*{_SG_BANG_NEN})[^\n⟦]*?{_SG_SO})|"
            rf"{hang}(?!\s*[*`]*(?:tuổi|{_SG_DAC_DIEM}))(?=[^\n⟦]*\d)[^\n⟦]*⟦[^\n⟧]*\|{o_dau}{gioi}|"
            rf"(?:không|chưa) (?:có|đủ) (?:kết quả|ước lượng|số liệu)[^.;|\n]{{0,60}}?{rieng}")


GIOI_XA_HOI = (r"bản dạng giới|vai trò giới|chuẩn mực giới|định kiến giới|bất bình đẳng giới|"
               r"giới theo nghĩa (?:văn ho[áa]|văn hóa|xã hội|vai trò)|gender (?:identit|roles?|norms?|relations)")
#: phần theo giới tính KHÔNG được làm; lời cam kết «không thêm phân tích theo giới tính nào ngoài kế hoạch» không tính
SG_KHONG_PHAN_TICH = (r"(?:không|chưa) (?:thực hiện |tiến hành |được |thể |có )?(?:phép |việc )?(?:phân tích|so sánh|"
                       r"kiểm định|ước lượng|tách|báo cáo)[^.;|\n]{0,60}?(?:theo|giữa|riêng cho) (?:từng |hai )?"
                       r"(?:giới|nam)")
#: câu bàn ý nghĩa của giới tính đối với kết quả (B1.8a); `run_g7_auto.ban_luan_theo_gioi_g7` hỏi lại cùng tiêu chí
SG_Y_NGHIA = TC.cau_co(TC.HAI_GIOI, r"suy rộng|áp dụng|hàm ý|ý nghĩa|diễn giải|ảnh hưởng|giải thích|thận trọng|"
                                    r"kết luận|có thể (?:do|vì|là do)|không cần (?:thay đổi|điều chỉnh|khác)|"
                                    r"generali[sz]|implication|interpret")
_SG_LY_DO_KHONG_PT = "có phần không phân tích theo giới tính"
_SG_DIEU_KIEN_KHONG_PT = "@phuong_phap,ket_qua:" + SG_KHONG_PHAN_TICH
_SG_GHI_DE = {
    ("SAGER 2016", "B1.1"): _g(
        ("phuong_phap", "gioi_thieu"),
        "Dùng «giới tính» và «giới» đúng nghĩa: nêu khái niệm đang dùng và khía cạnh được xét.",
        (replace(TC._SAGER["B2.2"][3][0], ten="khái niệm đang dùng kèm khía cạnh được xét"),)),
    ("SAGER 2016", "B1.2"): _g(
        ("phuong_phap",),
        "Thiết kế bộc lộ được khác biệt theo giới tính: nêu phân tích theo giới tính là định trước hay thăm dò.",
        (_y("phân tích theo giới tính định trước hay thăm dò", TC.cau_co(TC.HAI_GIOI, TC._SG_DINH_TRUOC),
            che="vai_khac"),)),
    ("SAGER 2016", "B1.3"): _g(
        ("phuong_phap", "ket_qua"), "Đề tài thu thập giới theo nghĩa xã hội thì phân tích ở cả mức đó.",
        (_y("phân tích theo giới ở nghĩa xã hội", TC.cau_co(GIOI_XA_HOI, r"phân tích|so sánh|phân tầng|báo cáo|mô hình|"
                                                                        r"ước lượng|analy")),),
        GIOI_XA_HOI, "đề tài thu thập giới theo nghĩa xã hội"),
    ("SAGER 2016", "B1.4"): _g(
        ("tieu_de", "tom_tat"), "Đối tượng chỉ gồm một giới tính: tên bài và tóm tắt đều nêu rõ giới tính đó.",
        (_y("tên bài nêu giới tính",
            rf"{_SG_NAM}|{_SG_NU}|{TC.CO_THAI}|(?<![\w-])(?:males?|females?|men|women)(?![\w-])",
            de_muc=True, phan=("tieu_de",)),
         _y("tóm tắt nêu giới tính", rf"{_SG_NAM}|{_SG_NU}|{TC.CO_THAI}|(?<![\w-])(?:males?|females?|women)(?![\w-])",
            phan=("tom_tat",))),
        "§sager_mot_gioi", TC._SG_LY_DO_MOT_GIOI),
    ("SAGER 2016", "B1.5"): _g(
        ("gioi_thieu",), "Phần mở đầu nêu có dự kiến khác biệt theo giới tính hay không.",
        (_y("có dự kiến khác biệt theo giới tính hay không",
            TC.cau_co(TC.HAI_GIOI, r"dự kiến|kỳ vọng|giả thuyết|có thể|chưa rõ|"
                                   r"chưa có (?:bằng chứng|căn cứ|nghiên cứu)|expect|hypothes|may ",
                      TC._SG_KHAC + r"|ảnh hưởng|so sánh|differ"),
            che="vai_khac"),)),
    ("SAGER 2016", "B1.6"): _g(
        ("phuong_phap",), "Nêu cách tính tới giới tính trong thiết kế, tính đại diện của nam và nữ, và lý do nếu loại "
                          "một giới tính hoặc loại phụ nữ có thai.",
        (_y("cách tính tới giới tính trong thiết kế",
            TC.cau_co(TC.HAI_GIOI, r"phân tầng|phân nhóm|nhóm nhỏ|tương tác|hiệu chỉnh|ghép|ước lượng riêng|"
                                   r"riêng (?:cho|ở|theo)|từng giới|stratif|subgroup|interaction|adjust")),
         _y("tính đại diện của nam và nữ",
            TC._SAGER["B2.9"][3][0].mau + "|"
            + TC.cau_co(TC.HAI_GIOI, r"đại diện|định mức|tỷ lệ (?:nam|nữ|giới)|representat")),
         replace(TC._SAGER["B2.9"][3][1])),),
    ("SAGER 2016", "B1.7a"): _g(
        ("ket_qua",), "Trình bày số liệu kết quả tách theo giới tính.",
        (_y("số liệu kết quả của nam", _sg_so_lieu(_SG_NAM, _SG_NU, "nữ"), so_lieu=True, che="vai_khac"),
         _y("số liệu kết quả của nữ", _sg_so_lieu(_SG_NU, _SG_NAM, "nam"), so_lieu=True, che="vai_khac"))),
    ("SAGER 2016", "B1.7b"): _g(
        ("ket_qua",), "Báo cáo phân tích theo giới tính dù có hay không thấy khác biệt.",
        (_y("kết quả so sánh nam với nữ, kể cả khi không thấy khác biệt",
            TC.cau_co(TC.HAI_GIOI, r"khác (?:biệt|nhau)|tương tác|chênh|hiệu (?:số|giữa)|tỷ số|so với|hơn|tương đương|"
                                   r"như nhau|tương tự|không (?:làm )?(?:thay đổi|ảnh hưởng)|interaction|differ", r"\d")
            + "|" + TC.cau_co(TC.HAI_GIOI, r"không (?:định trước|đặt trước|có) (?:phép |việc )?(?:so sánh|kiểm định)")
            + "|" + SG_KHONG_PHAN_TICH,  # không làm được cũng là đã báo cáo; lý do và hệ quả là việc của B1.8b, B1.8c
            so_lieu=True, che="vai_khac"),)),
    ("SAGER 2016", "B1.7c"): _g(
        ("ket_qua",), "Thử nghiệm lâm sàng: báo cáo số người rút lui, bỏ cuộc theo giới tính.",
        (_y("số người rút lui, bỏ cuộc theo giới tính", TC.cau_co(TC.HAI_GIOI, TC._SG_RUT_LUI, r"\d"), so_lieu=True,
            che="vai_khac"),)),
    ("SAGER 2016", "B1.8a"): _g(
        ("ban_luan",), "Bàn ý nghĩa của giới tính đối với kết quả và phạm vi áp dụng.",
        (_y("ý nghĩa của giới tính đối với kết quả", SG_Y_NGHIA, che="vai_khac"),)),
    ("SAGER 2016", "B1.8b"): _g(
        ("ban_luan", "phuong_phap"), "Phần nào không phân tích theo giới tính thì nêu lý do.",
        (_y("lý do không phân tích theo giới tính",
            TC.cau_co(SG_KHONG_PHAN_TICH, r"(?<![\w-])(?:vì|do|bởi|lý do)(?![\w-])")),),
        _SG_DIEU_KIEN_KHONG_PT, _SG_LY_DO_KHONG_PT),
    ("SAGER 2016", "B1.8c"): _g(
        ("ban_luan",), "Phần nào không phân tích theo giới tính thì bàn hệ quả đối với việc diễn giải kết quả.",
        (_y("hệ quả của việc không phân tích theo giới tính",
            TC.cau_co(SG_KHONG_PHAN_TICH, r"nên|không (?:thể )?(?:kết luận|biết|suy|loại trừ|cho biết)|"
                                           r"chưa (?:rõ|biết)|hạn chế|thận trọng")),),
        _SG_DIEU_KIEN_KHONG_PT, _SG_LY_DO_KHONG_PT),
    # Bảng 2 (Phụ lục 2) là câu hỏi cho người soạn đề cương; bài báo đo bằng Bảng 1
    **{("SAGER 2016", ma): _g((), "", (), chi_de_cuong=True) for ma in TC._SAGER if ma.startswith("B2.")},
}
_GHI_DE.update({k: {**gd, "yeu_to": tuple(replace(y, che=y.che or "ten_rieng") for y in gd["yeu_to"])}
                for k, gd in _SG_GHI_DE.items()})


def _muc_consort(bien_the: Optional[str] = None) -> List[MucKiem]:
    """Mục CONSORT 2025 của bản thảo; `bien_the` thay yếu tố đơn vị theo `_CONSORT_BIEN_THE` (05/12/2026)."""
    van = {ma: (phan, chu_de, nv) for ma, phan, chu_de, nv in CBC.CONSORT_2025_ITEMS}
    assert set(van) == set(_CONSORT), "mã CONSORT 2025 lệch giữa kho nguyên văn và bảng tiêu chí"
    doi_bt = _CONSORT_BIEN_THE.get(str(bien_the or ""), {})
    ra = []
    for ma, tc in _CONSORT.items():
        phan, tieu_chi, yeu_to = tc[:3]
        if ma in doi_bt:
            tieu_chi, doi = doi_bt[ma]
            assert set(doi) <= {y.ten for y in yeu_to}, f"CONSORT 2025 {ma}: yếu tố thay theo biến thể lệch mục gốc"
            yeu_to = tuple(doi.get(y.ten, y) for y in yeu_to)
        khi, ly_do = (tc[3], tc[4]) if len(tc) > 4 else (None, "")
        cung = bool(tc[5]) if len(tc) > 5 else False
        ra.append(MucKiem("CONSORT 2025", ma, van[ma][1], van[ma][2], tieu_chi, tuple(phan),
                          tuple(replace(y, khi=_pham_vi(y.khi, phan)) for y in yeu_to), "bat_buoc",
                          _pham_vi(khi, phan), ly_do, cung))
    return ra


# ═════════════════════════════════ PRISMA 2020 (bản thảo tổng quan hệ thống/phân tích gộp) ════════════════════════════
# 22/11/2026. Nguyên văn: Page MJ et al. PLoS Med 2021;18(3):e1003583 (PMID 33780438; PMC8007028; CC BY 4.0) — cùng nội
# dung BMJ 2021;372:n71 (PMID 33782057). Mục 2 («See the PRISMA 2020 for Abstracts checklist») chấm theo 12 mục của
# PRISMA 2020 for Abstracts (Table 2). Chữ «ideally»/«where appropriate» của chuẩn: sơ đồ luồng (16a) không là yếu tố
# bắt buộc; thống kê tóm tắt từng nhóm (19) chỉ đòi khi kết cục nhị phân/liên tục có số đo theo nhánh.
#: cơ sở dữ liệu thư mục — sổ đăng ký thử nghiệm (ClinicalTrials.gov, ICTRP) KHÔNG thay được (22/11/2026: «search
#: unpublished (clinicaltrials.gov)» trong bảng sai lệch của bản thảo giả lập từng làm mục 6 đạt khi không nêu CSDL nào)
CSDL_TQ = r"PubMed|MEDLINE|Embase|Cochrane|CENTRAL|Scopus|Web of Science|CINAHL|PsycINFO|LILACS|Europe PMC"
#: ngày tìm cuối gần chữ tìm/tra cứu — K.NGAY nhận cả «30/06/2027», «tháng 6 năm 2027» và ngày ISO «2027-06-30» của G1
#: `search_last_date` (khớp mẫu «năm–tháng»)
NGAY_TIM = (r"(tìm|tra cứu|search(ed)?)[^.\n|]{0,160}(" + K.NGAY + r")|(" + K.NGAY
            + r")[^.\n|]{0,60}(tìm|tra cứu|search)")
SO_NGUOI_TQ = r"\b(hai|ba|2|3)\s*(người|nghiên cứu viên|thành viên|tác giả|reviewers?|screeners?|người sàng lọc)"
DOC_LAP_TQ = r"độc lập|independent"
THUOC_DO_HIEU_UNG = (r"\b(RR|OR|HR|MD|SMD|RD|WMD)\b|tỷ số (nguy cơ|chênh|rủi ro|nguy hại)|hiệu số (trung bình|nguy cơ)|"
                     r"nguy cơ tương đối|risk ratio|odds ratio|mean difference|hazard ratio")
NGUY_CO_SL_TQ = r"RoB ?2|ROBINS|Newcastle|QUADAS|AMSTAR|\bJBI\b|nguy cơ sai lệch|risk of bias"
SAI_LECH_BAO_CAO_TQ = (r"sai lệch (công bố|xuất bản|báo cáo)|biểu đồ phễu|funnel|Egger|Begg|trim[- ]and[- ]fill|"
                       r"publication bias|reporting bias|hiệu ứng nghiên cứu nhỏ|small[- ]study")
CHAC_CHAN_TQ = (r"\bGRADE\b|mức (độ )?chắc chắn|độ (tin cậy|chắc chắn) (của )?(bằng chứng|chứng cứ)|certainty|"
                r"chất lượng (bằng chứng|chứng cứ)")
PHAN_NHOM_TQ = (r"phân nhóm|nhóm nhỏ|hồi quy gộp|meta-?regression|subgroup|khác biệt giữa (các )?(phân )?nhóm|"
                r"Q giữa nhóm")
DO_NHAY_TQ = r"phân tích (độ nhạy|nhạy cảm)|độ nhạy|sensitivity|bỏ từng nghiên cứu|leave[- ]one[- ]out"
TRICH_DAN_NC = r"\[\d+(?:[,–-]\s*\d+)*\]|\bet al\b|\bPMID\b|\(\w[^()\n]{0,30}(19|20)\d{2}\)"
_DAU_TRICH_NC = TRICH_DAN_NC + r"|\bDOI\b|10\.\d{4,9}/|\b(?:NCT|ISRCTN)\d{6,}"
#: trích dẫn của chính các nghiên cứu ĐƯỢC ĐƯA VÀO: câu nói về nghiên cứu được đưa vào có dấu trích dẫn, hoặc hàng bảng
#: có trích dẫn ở ô đầu. 25/12/2026: «PMID» của bài phương pháp hay của danh sách bị loại từng làm mục này «đã báo cáo»
#: ở hai bài tổng quan đang ghi «chưa có thông tin» đúng chỗ trích dẫn
TRICH_DAN_NC_VAO = (rf"(?:^|(?<=[.;]\s))(?![^.;\n]*(?:bị loại|loại trừ|excluded))(?=[^.\n]*(?:đưa vào|included))"
                    rf"(?:[^.\n]|\.(?!\s)|(?<=et al)\.)*?(?:{_DAU_TRICH_NC})|"
                    rf"^(?![^\n]*(?:bị loại|loại trừ|excluded))\|(?:[^|\n]*\|)?[^|\n]*(?:{_DAU_TRICH_NC})[^|\n]*\|")

#: mã → (chương, tiêu chí, yếu tố, [áp dụng khi, lý do, cùng đoạn]) — cùng khuôn `_CONSORT`
_PRISMA_2020: Dict[str, tuple] = {
    "1": (("tieu_de",), "Tiêu đề nêu đây là tổng quan hệ thống.",
          (_y("«tổng quan hệ thống» trong tiêu đề", r"tổng quan (hệ thống|có hệ thống)|systematic review"),)),
    "2": (("tom_tat",), "Tóm tắt theo PRISMA 2020 for Abstracts: mục tiêu, tiêu chí chọn, nguồn tìm kèm ngày tìm cuối, "
                        "đánh giá nguy cơ sai lệch, phương pháp tổng hợp, số nghiên cứu và người tham gia, kết quả "
                        "chính kèm KTC, hạn chế của bằng chứng, diễn giải, tài trợ, cơ quan và số đăng ký.",
          (_y("mục tiêu (A2)", r"mục tiêu|nhằm|\bObjectives?\b|\baims?\b"),
           _y("tiêu chí chọn (A3)", TIEU_CHUAN_CHON_BT + r"|tiêu chí (nhận|loại)|eligib"),
           _y("nguồn thông tin (A4)", CSDL_TQ),
           _y("ngày tìm cuối (A4)", NGAY_TIM),
           _y("đánh giá nguy cơ sai lệch (A5)", NGUY_CO_SL_TQ),
           _y("phương pháp tổng hợp (A6)", r"hiệu ứng (ngẫu nhiên|cố định)|mô hình (ngẫu nhiên|cố định)|"
                                           r"random[- ]effects?|fixed[- ]effects?|DerSimonian|\bREML\b|Mantel|"
                                           r"Hartung|tổng hợp (mô tả|tường thuật|không định lượng)|\bSWiM\b"),
           _y("số nghiên cứu và người tham gia (A7)", r"\d+\s*(nghiên cứu|thử nghiệm|studies|trials)[^.\n]{0,120}"
                                                      r"\d[\d.,]*\s*(người|bệnh nhân|participants|patients)",
              so_lieu=True),
           _y("kết quả chính kèm KTC (A8)", KTC_BT, so_lieu=True),
           _y("hạn chế của bằng chứng (A9)", r"hạn chế|limitations?"),
           _y("diễn giải (A10)", NHAN_KL, nhan=True),
           _y("tài trợ (A11)", NGUON_KINH_PHI_BT),
           _y("cơ quan và số đăng ký (A12)", r"(PROSPERO|INPLASY|\bOSF\b)[^.\n]{0,60}(CRD\d{6,}|INPLASY\d+|osf\.io)|"
                                             r"(CRD\d{6,}|INPLASY\d+)[^.\n]{0,40}(PROSPERO|INPLASY)"))),
    "3": (("gioi_thieu",), "Nêu lý do thực hiện tổng quan trong bối cảnh hiểu biết hiện có.",
          (_y("trích dẫn nguồn", TRICH_DAN),
           _y("lý do/khoảng trống", r"khoảng trống|chưa (có|thấy|được|tìm thấy|rõ|biết)|còn (ít|hạn chế|thiếu)|"
                                    + _THIEU_KT + r"|cần (thiết|có)|cập nhật|uncertain|gap"))),
    "4": (("gioi_thieu", "tom_tat"), "Nêu rõ mục tiêu hoặc câu hỏi của tổng quan (quần thể, can thiệp/phơi nhiễm, kết "
                                     "cục).",
          (_y("mục tiêu/câu hỏi", r"(nhằm|mục tiêu)[^.\n]{0,60}(ước lượng|đánh giá|so sánh|xác định|tổng hợp|tìm hiểu|"
                                  r"mô tả|kiểm định)|\bObjectives?\b|câu hỏi (nghiên cứu|của tổng quan)|"
                                  r"research question"),
           _y("quần thể", r"ở người|người (bệnh|trưởng thành|tham gia|cao tuổi)|bệnh nhân|quần thể|trẻ em|phụ nữ|"
                          r"population|participants|patients"),
           _y("can thiệp/phơi nhiễm", r"can thiệp|phơi nhiễm|điều trị|thuốc|liệu pháp|intervention|exposure|"
                                      r"treatment"),
           _y("kết cục", r"kết cục|outcome|tử vong|nhập viện|biến cố|tỷ lệ|nguy cơ|hiệu quả")),
          # 25/12/2026: quần thể, can thiệp và kết cục nhặt ở ba câu khác nhau không phải một câu mục tiêu
          None, "", True),
    "5": (("phuong_phap",), "Nêu tiêu chí chọn và loại của tổng quan (kể cả đặc điểm báo cáo: ngôn ngữ, năm, tình "
                            "trạng công bố) và cách nhóm nghiên cứu cho các tổng hợp.",
          (_y("tiêu chí chọn", TIEU_CHUAN_CHON_BT + r"|tiêu chí nhận"),
           _y("tiêu chí loại", TIEU_CHUAN_LOAI_BT),
           _y("đặc điểm báo cáo (ngôn ngữ/năm/tình trạng công bố)",
              r"ngôn ngữ|năm (xuất bản|công bố)|tình trạng (xuất bản|công bố)|chưa công bố|tiếng Anh|"
              r"không giới hạn (ngôn ngữ|năm|thời gian)|language|publication status|unpublished"),
           _y("cách nhóm nghiên cứu cho tổng hợp", r"nhóm (các )?(nghiên cứu|thử nghiệm)|nhóm nhỏ|phân nhóm|"
                                                   r"gộp (theo|riêng)|tổng hợp (theo|riêng)|grouped|"
                                                   r"nhóm theo (thuốc|can thiệp|kết cục|thiết kế|liều)"))),
    "6": (("phuong_phap",), "Nêu mọi cơ sở dữ liệu, sổ đăng ký, trang web, tổ chức, danh mục tham khảo và nguồn khác "
                            "đã tìm, kèm ngày tìm/tra cứu cuối của từng nguồn.",
          (_y("cơ sở dữ liệu/sổ đăng ký đã tìm", CSDL_TQ), _y("ngày tìm cuối", NGAY_TIM))),
    "7": (("phuong_phap", "phu_luc"), "Trình bày đầy đủ chiến lược tìm cho mọi cơ sở dữ liệu, sổ đăng ký và trang web "
                                      "(câu lệnh, hoặc dẫn phụ lục chứa câu lệnh), kể cả bộ lọc và giới hạn.",
          (_y("chiến lược tìm đầy đủ (câu lệnh hoặc dẫn phụ lục)",
              r"\bAND\b|\[MeSH|\[mh\]|\[tiab\]|\[ti\]|\[pt\]|/exp\b|:ti,ab|"
              r"(chiến lược tìm|câu lệnh tìm|search strateg)[^.\n]{0,160}(phụ lục|tài liệu bổ sung|supplement|"
              r"appendix)|(phụ lục|tài liệu bổ sung|supplement|appendix)[^.\n]{0,120}(chiến lược tìm|câu lệnh tìm|"
              r"search strateg)"),
           _y("bộ lọc/giới hạn (hoặc nêu không giới hạn)", r"bộ lọc|giới hạn|filters?|limits?"))),
    "8": (("phuong_phap",), "Nêu cách quyết định nghiên cứu đạt tiêu chí: số người sàng lọc mỗi bản ghi và báo cáo, có "
                            "làm độc lập không, các giai đoạn (và công cụ tự động nếu dùng).",
          (_y("số người sàng lọc", SO_NGUOI_TQ), _y("làm độc lập", DOC_LAP_TQ),
           _y("giai đoạn sàng lọc", r"tiêu đề|tóm tắt|toàn văn|titles?|abstracts?|full[- ]?texts?")), None, "", True),
    "9": (("phuong_phap",), "Nêu cách trích dữ liệu: số người trích mỗi báo cáo, có độc lập không, cách xin/xác nhận "
                            "dữ liệu từ tác giả nghiên cứu.",
          (_y("số người trích/độc lập", r"(hai|ba|2|3)\s*(người|nghiên cứu viên|thành viên)[^.\n|]{0,40}"
                                        r"(trích|extract)|(trích|extract)[^.\n|]{0,60}(độc lập|independent)"),
           _y("xin/xác nhận dữ liệu từ tác giả", r"liên hệ (tác giả|nhà nghiên cứu|nhà tài trợ)|xin (thêm )?dữ liệu|"
                                                 r"contact(ed)? (the )?(study )?(authors|investigators)|"
                                                 r"(không|chưa) liên hệ tác giả"))),
    "10a": (("phuong_phap",), "Liệt kê và định nghĩa mọi kết cục cần tìm dữ liệu; nêu cách chọn kết quả khi một nghiên "
                              "cứu báo cáo nhiều thời điểm/thước đo/phân tích.",
            (_y("kết cục được liệt kê", r"kết cục (chính|phụ)|primary outcome|secondary outcome"),
             _y("định nghĩa kết cục", r"định nghĩa|đo bằng|defined"),
             _y("cách chọn kết quả (thời điểm/thước đo)", r"(thời điểm|mốc)[^.\n]{0,80}(dài nhất|cuối|gần nhất|chính)|"
                                                          r"theo dõi dài nhất|chọn[^.\n]{0,60}(kết quả|thời điểm|"
                                                          r"thước đo)|ưu tiên|mọi kết quả|all results|"
                                                          r"longest follow"))),
    "10b": (("phuong_phap",), "Liệt kê và định nghĩa các biến khác cần trích (đặc điểm người tham gia, can thiệp, "
                              "nguồn tài trợ…); nêu giả định với thông tin thiếu hoặc không rõ.",
            (_y("biến khác được trích", r"(biến|dữ liệu|thông tin)[^.\n]{0,40}(trích|thu thập|extract)|"
                                        r"trích (xuất )?[^.\n]{0,80}(đặc điểm|thiết kế|cỡ mẫu|quần thể|can thiệp|"
                                        r"tài trợ|thời gian theo dõi)|data items"),
             _y("giả định khi thiếu/không rõ", r"giả định|thông tin (thiếu|không rõ)|(dữ liệu|số liệu) thiếu|"
                                               r"missing or unclear"))),
    "11": (("phuong_phap",), "Nêu phương pháp đánh giá nguy cơ sai lệch của từng nghiên cứu: công cụ, số người đánh "
                             "giá, có độc lập không.",
           (_y("công cụ đánh giá nguy cơ sai lệch", r"RoB ?2|ROBINS|Newcastle|QUADAS|AMSTAR|\bJBI\b|"
                                                    r"risk of bias tool"),
            _y("số người đánh giá", SO_NGUOI_TQ), _y("đánh giá độc lập", DOC_LAP_TQ)), None, "", True),
    "12": (("phuong_phap",), "Nêu thước đo hiệu ứng cho từng kết cục (RR, OR, MD…).",
           (_y("thước đo hiệu ứng", THUOC_DO_HIEU_UNG),)),
    "13a": (("phuong_phap",), "Nêu quy trình quyết định nghiên cứu nào đủ điều kiện cho từng tổng hợp.",
            (_y("tiêu chí đưa vào từng tổng hợp", r"(đủ điều kiện|đưa vào|chọn)[^.\n]{0,80}(từng |mỗi )?(tổng hợp|"
                                                  r"phân tích gộp)|(gộp|tổng hợp định lượng|phân tích gộp) (chỉ )?"
                                                  r"(khi|nếu)|điều kiện (để )?gộp|không gộp (khi|nếu)|"
                                                  r"eligible for (each )?synthes"),)),
    "13b": (("phuong_phap",), "Nêu cách chuẩn bị dữ liệu cho trình bày/tổng hợp (xử lý thống kê tóm tắt thiếu, chuyển "
                              "đổi dữ liệu).",
            (_y("chuẩn bị dữ liệu/xử lý thiếu", r"(dữ liệu|số liệu) thiếu|thiếu (dữ liệu|số liệu)|chuyển đổi|quy đổi|"
                                                r"ước tính (SD|độ lệch chuẩn)|missing (summary )?statistics|"
                                                r"data conversion|liên hệ tác giả"),)),
    "13c": (("phuong_phap",), "Nêu cách lập bảng hoặc biểu diễn kết quả từng nghiên cứu và các tổng hợp.",
            (_y("cách lập bảng/biểu diễn", BIEU_DIEN_TUNG_NC),)),
    "13d": (("phuong_phap",), "Nêu phương pháp tổng hợp và lý do chọn; nếu gộp: mô hình, cách xác định mức không đồng "
                              "nhất, phần mềm.",
            (_y("mô hình/phương pháp tổng hợp", r"hiệu ứng (ngẫu nhiên|cố định)|random[- ]effects?|fixed[- ]effects?|"
                                                r"DerSimonian|\bREML\b|Mantel|Hartung|nghịch đảo phương sai|"
                                                r"tổng hợp (mô tả|tường thuật)|\bSWiM\b"),
             _y("đo không đồng nhất", r"I²|\bI2\b|\bτ²?|tau|không đồng nhất|heterogeneity|Cochran"),
             _y("phần mềm", r"\bR\b\s*\d|metafor|\bmeta\b \d|RevMan|Stata|Comprehensive Meta|\bCMA\b|"
                            r"phần mềm|software"))),
    "13e": (("phuong_phap",), "Nêu phương pháp khảo sát nguyên nhân không đồng nhất (phân nhóm, hồi quy gộp) — hoặc "
                              "nêu không khảo sát.",
            (_y("khảo sát không đồng nhất", PHAN_NHOM_TQ + r"|(không|chưa) (khảo sát|phân tích) (nguyên nhân )?"
                                                          r"không đồng nhất"),)),
    "13f": (("phuong_phap",), "Nêu các phân tích độ nhạy đánh giá độ vững của kết quả tổng hợp — hoặc nêu không làm.",
            (_y("phân tích độ nhạy", DO_NHAY_TQ + r"|(không|chưa) (thực hiện|làm) phân tích độ nhạy"),)),
    "14": (("phuong_phap",), "Nêu phương pháp đánh giá nguy cơ sai lệch do thiếu kết quả trong tổng hợp (sai lệch báo "
                             "cáo/công bố).",
           (_y("đánh giá sai lệch báo cáo/công bố", SAI_LECH_BAO_CAO_TQ),)),
    "15": (("phuong_phap",), "Nêu phương pháp đánh giá mức chắc chắn của tập bằng chứng cho từng kết cục (vd GRADE).",
           (_y("đánh giá mức chắc chắn", CHAC_CHAN_TQ),)),
    "16a": (("ket_qua",), "Mô tả kết quả tìm và chọn: từ số bản ghi tìm được tới số nghiên cứu đưa vào (lý tưởng kèm "
                          "sơ đồ luồng).",
            (_y("số bản ghi tìm được", r"\d[\d.,]*\s*(bản ghi|kết quả|records?|bài)[^.\n]{0,60}(tìm|xác định|"
                                       r"identified|sàng lọc)|(tìm|xác định|identified)[^.\n]{0,40}\d[\d.,]*\s*"
                                       r"(bản ghi|records?|bài)", so_lieu=True),
             _y("số nghiên cứu đưa vào", r"\d+\s*(nghiên cứu|thử nghiệm|studies|trials|báo cáo)[^.\n]{0,40}(đưa vào|"
                                         r"được chọn|included|đủ tiêu chuẩn|đủ tiêu chí)|(đưa vào|included)"
                                         r"[^.\n]{0,20}\d+\s*(nghiên cứu|thử nghiệm)", so_lieu=True))),
    "16b": (("ket_qua",), "Trích dẫn các nghiên cứu có vẻ đạt tiêu chí nhưng bị loại, kèm lý do loại.",
            (_y("nghiên cứu bị loại kèm lý do", r"(bị loại|loại trừ|excluded)[^.\n]{0,120}(vì|do|lý do|because)|"
                                                r"lý do (loại|bị loại)[^.\n]{0,40}\w|không có nghiên cứu nào bị loại"),
             _y("trích dẫn nghiên cứu bị loại", TRICH_DAN_NC + r"|không có nghiên cứu nào bị loại")), None, "", True),
    "17": (("ket_qua",), "Trích dẫn từng nghiên cứu được đưa vào và trình bày đặc điểm.",
           # «Bảng 1. Đặc điểm nền người tham gia» (khuôn nghiên cứu gốc, số trung bình gộp mọi nghiên cứu) KHÔNG là đặc
           # điểm TỪNG nghiên cứu (22/11/2026, bản thảo tổng quan giả lập)
           (_y("đặc điểm các nghiên cứu", r"(Bảng|Table)\s*\d+[.:,]?[^\n]{0,40}(Đặc điểm (của )?(các |từng )?"
                                          r"(nghiên cứu|thử nghiệm)|characteristics of (the )?(included )?(studies|"
                                          r"trials)|study characteristics)", de_muc=True),
            _y("trích dẫn từng nghiên cứu được đưa vào", TRICH_DAN_NC_VAO))),
    "18": (("ket_qua",), "Trình bày đánh giá nguy cơ sai lệch của từng nghiên cứu được đưa vào.",
           (_y("đánh giá nguy cơ sai lệch", NGUY_CO_SL_TQ),
            _y("theo từng nghiên cứu", r"(theo |của |cho )?(từng|mỗi) (nghiên cứu|thử nghiệm)|theo nghiên cứu|"
                                       r"each (included )?study|per study")), None, "", True),
    "19": (("ket_qua",), "Với mọi kết cục, trình bày cho từng nghiên cứu: thống kê tóm tắt từng nhóm (khi phù hợp) và "
                         "ước lượng hiệu ứng kèm độ chính xác (bảng hoặc biểu đồ có cấu trúc).",
           (_y("ước lượng từng nghiên cứu kèm KTC", r"forest[- ]?plot|biểu đồ rừng|"
                                                    r"^\|[^|\n]+\|\s*\d+[.,]\d+\s*\|\s*\d+[.,]\d+\s*[–-]\s*\d+[.,]\d+",
               so_lieu=True),
            # «x/n»: mẫu số ≥ 2 chữ số, không dính ngày «21/11/2026» — «Bảng 2/3» từng được nhận là số biến cố (22/11)
            _y("thống kê tóm tắt từng nhóm (số biến cố/số người mỗi nhánh)",
               r"(?<![/\d])\d{1,6}\s*/\s*\d{2,7}(?![/\d])|(biến cố|sự kiện)[^.\n|]{0,40}(nhóm|nhánh)[^.\n|]{0,20}\d|"
               r"(nhánh|nhóm) (can thiệp|chứng|đối chứng|giả dược)[^.\n|]{0,40}\d+\s*(người|biến cố)|"
               r"\|\s*\d+\s*\|\s*\d+\s*\|\s*\d+\s*\|\s*\d+\s*\|",
               khi="@phuong_phap:" + r"\b(RR|OR|RD)\b|nhị phân|risk ratio|odds ratio|\b(MD|SMD)\b|trung bình",
               so_lieu=True))),
    "20a": (("ket_qua",), "Với từng tổng hợp, tóm tắt ngắn đặc điểm và nguy cơ sai lệch của các nghiên cứu đóng góp.",
            (_y("số nghiên cứu đóng góp", r"\bk\s*=\s*\d+|\d+\s*(nghiên cứu|thử nghiệm|studies|trials)", so_lieu=True),
             _y("đặc điểm các nghiên cứu đóng góp", r"đặc điểm|characteristics|thời gian theo dõi|cỡ mẫu|loại thuốc"),
             _y("nguy cơ sai lệch của các nghiên cứu đóng góp", NGUY_CO_SL_TQ))),
    "20b": (("ket_qua",), "Trình bày kết quả mọi tổng hợp thống kê: ước lượng gộp kèm độ chính xác (KTC) và số đo "
                          "không đồng nhất.",
            (_y("ước lượng gộp", r"(gộp|pooled|tổng hợp|summary)[^.\n]{0,60}\b(RR|OR|HR|MD|SMD|RD)\b|"
                                 r"\b(RR|OR|HR|MD|SMD|RD)\b[^.\n]{0,20}gộp", so_lieu=True),
             _y("khoảng tin cậy", KTC_BT, so_lieu=True),
             _y("số đo không đồng nhất", r"I²|\bI2\b|\bτ²?\s*[=:]|\bQ\s*=|không đồng nhất|heterogeneity",
                so_lieu=True))),
    "20c": (("ket_qua",), "Trình bày kết quả khảo sát nguyên nhân không đồng nhất (phân nhóm, hồi quy gộp).",
            # tên mục «Phân nhóm tiền định» chưa phải kết quả ⇒ cụm phải đi kèm số trong cùng dòng, hoặc nói rõ là
            # không làm phân tích này
            (_y("kết quả phân nhóm/hồi quy gộp", r"(?:" + PHAN_NHOM_TQ + r")[^\n]{0,300}\d|"
                r"không (?:chạy|làm|thực hiện|phân tích)[^.\n]{0,60}(?:phân nhóm|hồi quy gộp)"),), PHAN_NHOM_TQ,
            "có phương pháp khảo sát không đồng nhất (phân nhóm/hồi quy gộp)"),
    "20d": (("ket_qua",), "Trình bày kết quả mọi phân tích độ nhạy.",
            (_y("kết quả phân tích độ nhạy (hình/bảng hoặc số)",
                r"(Hình|Bảng|Figure|Table)\s*\d+[^\n]{0,160}(độ nhạy|nhạy cảm|sensitivity|bỏ từng|leave[- ]one[- ]out|"
                r"loại (thử nghiệm|nghiên cứu))|(độ nhạy|nhạy cảm|sensitivity|bỏ từng nghiên cứu|"
                r"loại (thử nghiệm|nghiên cứu)[^.\n]{0,40}(nguy cơ sai lệch|RoB))[^.\n]{0,160}\d+[.,]\d+",
                so_lieu=True),), DO_NHAY_TQ, "có phân tích độ nhạy"),
    "21": (("ket_qua",), "Trình bày đánh giá nguy cơ sai lệch do thiếu kết quả (sai lệch báo cáo/công bố) cho từng "
                         "tổng hợp, kèm nhận định.",
           (_y("đánh giá sai lệch báo cáo/công bố", SAI_LECH_BAO_CAO_TQ),
            _y("nhận định/kết quả kiểm định", r"Egger[^.\n]{0,80}(p\s*[=<>]|\d)|bất đối xứng|đối xứng|asymmetr|"
                                              r"(không|có|chưa) (thấy |gợi ý |có |ghi nhận )?(bằng chứng |dấu hiệu )?"
                                              r"(sai lệch công bố|sai lệch báo cáo)", so_lieu=True))),
    "22": (("ket_qua",), "Trình bày đánh giá mức chắc chắn của bằng chứng cho từng kết cục.",
           (_y("đánh giá mức chắc chắn", CHAC_CHAN_TQ),
            _y("mức chắc chắn đã xếp", r"\b(cao|trung bình|thấp|rất thấp|high|moderate|low|very low)\b", so_lieu=True)),
           None, "", True),
    "23a": (("ban_luan",), "Diễn giải chung kết quả trong bối cảnh bằng chứng khác.",
            (_y("đối chiếu bằng chứng khác (có trích dẫn)", SO_SANH_Y_VAN),)),
    "23b": (("ban_luan",), "Bàn hạn chế của bằng chứng được đưa vào (nguy cơ sai lệch, không nhất quán, thiếu chính "
                           "xác, sai lệch công bố…).",
            (_y("hạn chế", r"hạn chế|limitations?"),
             _y("hạn chế của bằng chứng", r"nguy cơ sai lệch|không đồng nhất|không nhất quán|thiếu chính xác|gián tiếp|"
                                          r"sai lệch công bố|ít (thử nghiệm|nghiên cứu)|(thử nghiệm|nghiên cứu) lớn "
                                          r"chi phối|chất lượng (của )?(bằng chứng|các nghiên cứu)|risk of bias|"
                                          r"inconsisten|imprecis|indirect")), None, "", True),
    "23c": (("ban_luan",), "Bàn hạn chế của chính quy trình tổng quan (tìm kiếm, chọn, trích, tổng hợp).",
            (_y("hạn chế", r"hạn chế|limitations?"),
             _y("hạn chế của quy trình tổng quan", r"tìm kiếm|chiến lược tìm|ngôn ngữ|sàng lọc|chọn nghiên cứu|"
                                                   r"trích (xuất )?dữ liệu|dữ liệu (tổng hợp|cấp nghiên cứu)|"
                                                   r"dữ liệu cá thể|tổng quan (này|của chúng tôi)|quy trình tổng quan|"
                                                   r"chưa (phân nhóm|đánh giá|gộp)|không (phân nhóm|đánh giá|gộp)|"
                                                   r"review process")), None, "", True),
    "23d": (("ban_luan", "ket_luan"), "Bàn hàm ý của kết quả cho thực hành, chính sách và nghiên cứu tương lai.",
            (_y("hàm ý cho thực hành/chính sách", r"thực hành|chính sách|khuyến cáo|hướng dẫn|practice|policy"),
             _y("hàm ý cho nghiên cứu tương lai", r"nghiên cứu (tiếp theo|tương lai|thêm|sâu hơn)|hướng (tiếp|nghiên "
                                                  r"cứu)|cần (thêm )?(nghiên cứu|thử nghiệm)|future research"))),
    "24a": (("phuong_phap", "cuoi", "tom_tat"), "Nêu tên cơ quan đăng ký và số đăng ký của tổng quan — hoặc nêu không "
                                                "đăng ký.",
            (_y("tên cơ quan đăng ký", r"PROSPERO|INPLASY|\bOSF\b|Research Registry|(không|chưa) (được )?đăng ký"),
             _y("số đăng ký", r"CRD\d{6,}|INPLASY\d+|osf\.io/\w+|reviewregistry\d+|(không|chưa) (được )?đăng ký")),
            None, "", True),
    "24b": (("phuong_phap", "cuoi"), "Nêu nơi truy cập đề cương tổng quan — hoặc nêu không soạn đề cương.",
            (_y("nơi truy cập đề cương", r"(đề cương|giao thức|protocol)[^.\n]{0,160}(truy cập|công bố|đăng tải|cung "
                                         r"cấp|tài liệu bổ sung|phụ lục|theo yêu cầu|available|lưu (trữ|tại)|"
                                         r"osf\.io|CRD\d)|(không|chưa) (có|soạn|xây dựng) (đề cương|giao thức)"),)),
    "24c": (("phuong_phap", "cuoi", "ket_qua"), "Mô tả và giải thích mọi sửa đổi so với thông tin đăng ký hoặc đề "
                                                "cương — hoặc nêu không có.",
            (_y("sửa đổi so với đăng ký/đề cương", r"(thay đổi|sửa đổi|điều chỉnh|khác)[^.\n]{0,100}(đề cương|đăng ký|"
                                                   r"PROSPERO|giao thức|protocol)|không có (thay đổi|sửa đổi)"
                                                   r"[^.\n]{0,80}(đề cương|đăng ký|giao thức)|(đề cương|giao thức|"
                                                   r"protocol|đăng ký)[^.\n]{0,80}không (thay đổi|sửa đổi)|"
                                                   r"amendments?|deviations? from"),)),
    "25": (("cuoi", "phuong_phap"), "Nêu nguồn hỗ trợ tài chính/phi tài chính và vai trò nhà tài trợ — hoặc nêu không "
                                    "có tài trợ.",
           (_y("nguồn hỗ trợ", NGUON_KINH_PHI_BT + r"|hỗ trợ"), _y("vai trò nhà tài trợ", VAI_TRO_TAI_TRO_BT)),
           None, "", True),
    "26": (("cuoi",), "Khai xung đột lợi ích của các tác giả tổng quan.",
           (_y("xung đột lợi ích", TC.XUNG_DOT + r"|competing interests?|conflicts? of interest"),)),
    "27": (("cuoi", "phuong_phap", "phu_luc"), "Nêu tài liệu nào được công bố và ở đâu: mẫu biểu thu thập dữ liệu, dữ "
                                               "liệu trích từ các nghiên cứu, dữ liệu dùng cho phân tích, mã phân "
                                               "tích, tài liệu khác.",
           (_y("tài liệu được nêu", r"(mẫu|biểu mẫu|phiếu) (thu thập|trích)|dữ liệu (đã |được )?trích|dữ liệu (dùng "
                                    r"cho |của )?(phân tích|nghiên cứu)|bộ dữ liệu|mã (phân tích|lệnh|nguồn)|"
                                    r"kịch bản phân tích|script|\bcode\b|(không|chưa) (công bố|chia sẻ)", so_lieu=True),
            _y("nơi/cách truy cập", r"theo yêu cầu|kho (lưu trữ|dữ liệu)|repository|\bOSF\b|GitHub|Zenodo|"
                                    r"tài liệu bổ sung|gói phát hành|công khai|truy cập|cung cấp|on request",
               so_lieu=True)), None, "", True),
}


def _muc_prisma() -> List[MucKiem]:
    van = {ma: (phan, chu_de, nv) for ma, phan, chu_de, nv in CBC.PRISMA_2020_ITEMS}
    assert set(van) == set(_PRISMA_2020), "mã PRISMA 2020 lệch giữa kho nguyên văn và bảng tiêu chí"
    ra = []
    for ma, tc in _PRISMA_2020.items():
        phan, tieu_chi, yeu_to = tc[:3]
        khi, ly_do = (tc[3], tc[4]) if len(tc) > 4 else (None, "")
        cung = bool(tc[5]) if len(tc) > 5 else False
        nv = van[ma][2]
        if ma == "2":
            # mục 2 chỉ dẫn sang Table 2 — kèm nguyên văn 12 mục PRISMA 2020 for Abstracts để người phân xử đối chiếu
            nv += " PRISMA 2020 for Abstracts: " + " · ".join(f"A{m}. {n}" for m, _p, _c, n in
                                                             CBC.PRISMA_2020_ABSTRACT_ITEMS)
        ra.append(MucKiem("PRISMA 2020", ma, van[ma][1], nv, tieu_chi, tuple(phan),
                          tuple(replace(y, khi=_pham_vi(y.khi, phan)) for y in yeu_to), "bat_buoc",
                          _pham_vi(khi, phan), ly_do, cung))
    return ra


def _pham_vi(mau: Optional[str], phan: Sequence[str]) -> Optional[str]:
    """Gắn phạm vi chương cho biểu thức điều kiện của mục đề cương khi dùng ở bản thảo: chương Phương pháp + chương của
    chính mục, bỏ Đặt vấn đề/Bàn luận/Kết luận (nhắc nghiên cứu khác). Biểu thức đã có phạm vi («@…:») giữ nguyên."""
    if not mau:
        return mau
    phu = mau.startswith("!")
    goc = mau[1:] if phu else mau
    if goc.startswith("@"):
        return mau
    khoa = ["phuong_phap"] + [c for c in phan if c not in ("phuong_phap", "gioi_thieu", "ban_luan", "ket_luan")]
    return ("!" if phu else "") + "@" + ",".join(khoa) + ":" + goc


_LEN_KE_HOACH = re.compile(r"[Ll]ên kế hoạch (\S+)")


def loi_bai_bao(tieu_chi: str) -> str:
    """Lời của mục chuẩn trên bài đã có kết quả: «Lên kế hoạch báo cáo số người…» ⇒ «Báo cáo số người…», «Lên kế hoạch
    sơ đồ luồng…» ⇒ «Có sơ đồ luồng…» (25/12/2026: 99 dòng của bảng kiểm nộp kèm bài đọc như của một đề cương)."""
    def doi(m: "re.Match[str]") -> str:
        chu = f"có {m[1]}" if m[1] in ("bảng", "sơ") else m[1]
        dau_cau = not m.start() or tieu_chi[:m.start()].rstrip()[-1:] == "."
        return chu[:1].upper() + chu[1:] if dau_cau else chu

    return _LEN_KE_HOACH.sub(doi, tieu_chi)


def sang_ban_thao(muc: MucKiem, thiet_ke: str) -> Optional[MucKiem]:
    """Đổi một mục của ĐỀ CƯƠNG sang mục của BẢN THẢO (phần = chương IMRAD, mọi mục bắt buộc, lời của bài đã có kết
    quả). None = mục chỉ có ở hồ sơ đề cương (không áp cho bài báo)."""
    muc = replace(muc, tieu_chi=loi_bai_bao(muc.tieu_chi))
    tk = K._TK_STROBE.get(S.canonical_design_code(thiet_ke) or "", "")
    gd = _GHI_DE.get((muc.chuan, muc.ma, tk)) or _GHI_DE.get((muc.chuan, muc.ma))
    if gd:
        if gd["chi_de_cuong"]:
            return None
        # điều kiện của tiêu chí ghi đè cũng chỉ xét Phương pháp + chương của mục (22/11: CONSORT 12b từng kích hoạt
        # vì «Hướng tiếp: thử nghiệm đa trung tâm» ở Bàn luận bản thảo RCT giả lập)
        return replace(muc, phan=gd["phan"], tieu_chi=gd["tieu_chi"], muc_do="bat_buoc",
                       yeu_to=tuple(replace(y, khi=_pham_vi(y.khi, gd["phan"])) for y in gd["yeu_to"]),
                       ap_dung_khi=_pham_vi(gd["khi"] if gd["khi"] is not None else muc.ap_dung_khi, gd["phan"]),
                       ly_do_dieu_kien=gd["ly_do"] or muc.ly_do_dieu_kien, cung_doan=gd["cung_doan"],
                       chan=gd["chan"] and muc.chan,
                       ly_do_khong_chan=gd["ly_do_khong_chan"] or muc.ly_do_khong_chan)
    if muc.muc_do == "bao_cao":
        # chưa có tiêu chí bản thảo: bỏ yếu tố ⇒ `cham_muc` báo «chưa đo được» (không đạt suông)
        return replace(muc, phan=("tom_tat",), yeu_to=(), muc_do="bat_buoc")
    phan: List[str] = []
    for k in muc.phan:
        for c in PHAN_SANG_IMRAD.get(k, ("phuong_phap",)):
            if c not in phan:
                phan.append(c)
    if muc.muc_do == "ke_hoach":
        phan = [c for c in phan if c in CHUONG_KET_QUA] or ["ket_qua", "ban_luan"]
    return replace(muc, phan=tuple(phan), muc_do="bat_buoc", ap_dung_khi=_pham_vi(muc.ap_dung_khi, phan),
                   yeu_to=tuple(_thay_mau(replace(y, khi=_pham_vi(y.khi, phan))) for y in muc.yeu_to))


#: PRISMA-ScR 2018 (Tricco 2018, PMID 30178033) đánh số theo PRISMA 2009, bỏ mục 13, 15, 16, 22, 23 — 22 mục. Bảng tiêu
#: chí K17 chỉ có mười một mục KHÁC PRISMA (1–4, 10, 12, 14, 17, 18, 21, 27). 11/12/2026 (YC-06): khi PRISMA-ScR
#: THAY PRISMA 2020 cho bài báo tổng quan phạm vi, các mục giữ nội dung PRISMA (đăng ký, tiêu chí chọn, nguồn, chiến
#: lược tìm, sàng lọc, biến trích, hạn chế, kết luận) không còn ai chấm — nay mượn tiêu chí bản thảo của mục PRISMA 2020
#: cùng nội dung (Page 2021, PMID 33782057), bỏ yếu tố riêng của tổng hợp định lượng. {mã ScR: (mã PRISMA 2020, yếu tố
#: bỏ)}
_SCR_MUON_PRISMA_2020: Dict[str, Tuple[str, Tuple[str, ...]]] = {
    "5a": ("24a", ()), "5b": ("24b", ()), "6": ("5", ("cách nhóm nghiên cứu cho tổng hợp",)), "7": ("6", ()),
    "8": ("7", ()), "9": ("8", ()), "11": ("10b", ()), "25": ("23c", ()), "26": ("23d", ())}
#: mục ScR không có đối ứng PRISMA 2020 dùng được: 19 (đánh giá phê bình trong từng nguồn — TUỲ CHỌN, chỉ áp khi tổng
#: quan có đánh giá; khi áp thì Kết quả phải có KẾT QUẢ đánh giá gắn với từng nguồn, không chỉ câu phương pháp), 20 (dữ
#: liệu đã lập bản đồ của từng nguồn), 24 (tóm tắt chứng cứ gắn câu hỏi và mục tiêu)
_SCR_RIENG_BAN_THAO: Dict[str, tuple] = {
    "19": (("ket_qua",), "Critical appraisal within sources of evidence",
           "Nếu có đánh giá phê bình (mục tuỳ chọn), trình bày kết quả đánh giá của từng nguồn.",
           (_y("kết quả đánh giá phê bình của từng nguồn",
               r"(đánh giá phê bình|chất lượng phương pháp|nguy cơ sai lệch)[^.]{0,200}(từng|mỗi) nguồn|(từng|mỗi) "
               r"nguồn[^.]{0,200}(đánh giá phê bình|chất lượng phương pháp|nguy cơ sai lệch)"),),
           r"(?<!không )(?<!không thực hiện )(?<!không tiến hành )đánh giá phê bình (từng|các|mỗi) nguồn (bằng|theo|"
           r"dùng)", "tổng quan không đánh giá phê bình từng nguồn (mục tuỳ chọn của PRISMA-ScR)"),
    "20": (("ket_qua",), "Results of individual sources of evidence",
           "Với từng nguồn, trình bày dữ liệu đã lập bản đồ liên quan câu hỏi và mục tiêu của tổng quan.",
           (_y("dữ liệu lập bản đồ của từng nguồn", r"(từng|mỗi) nguồn[^.]{0,200}(lập bản đồ|đặc điểm)|(lập bản đồ|đặc "
                                                   r"điểm)[^.]{0,200}(từng|mỗi) nguồn"),), None, ""),
    "24": (("ban_luan",), "Summary of evidence",
           "Tóm tắt kết quả chính (khái niệm, loại chứng cứ có sẵn), gắn với câu hỏi và mục tiêu của tổng quan.",
           (_y("kết quả chính gắn câu hỏi/mục tiêu", TC._cung_cau(r"kết quả|phát hiện|bản đồ (chứng cứ|bằng chứng)",
                                                                  r"câu hỏi|mục tiêu", 200)),), None, ""),
}


def _muc_prisma_scr_chung() -> List[MucKiem]:
    """Mục bản thảo PRISMA-ScR 2018 giữ nội dung PRISMA hoặc không có trong bảng K17 (`_SCR_MUON_PRISMA_2020`,
    `_SCR_RIENG_BAN_THAO`) — cùng mười một mục riêng của K17 thành đủ 22 mục."""
    p20 = {m.ma: m for m in _muc_prisma()}
    ra = [replace(p20[goc], chuan="PRISMA-ScR 2018", ma=ma, nguyen_van=None,
                  yeu_to=tuple(y for y in p20[goc].yeu_to if y.ten not in bo))
          for ma, (goc, bo) in _SCR_MUON_PRISMA_2020.items()]
    for ma, (phan, chu_de, tieu_chi, yeu_to, khi, ly_do) in _SCR_RIENG_BAN_THAO.items():
        ra.append(MucKiem("PRISMA-ScR 2018", ma, chu_de, None, tieu_chi, phan,
                          tuple(replace(y, khi=_pham_vi(y.khi, phan)) for y in yeu_to), "bat_buoc",
                          _pham_vi(khi, phan), ly_do))
    return ra


def danh_sach_muc_ban_thao(chuan: str, thiet_ke: str, bien_the: Optional[str] = None) -> Optional[List[MucKiem]]:
    """Mục kiểm bản thảo của một chuẩn; None khi chuẩn chưa có tiêu chí tự động. `bien_the`: đơn vị so sánh của biến
    thể cho CONSORT 2025 22a/25 (`_CONSORT_BIEN_THE`), và mục SAGER 2016 chỉ dành cho thử nghiệm."""
    if chuan == "CONSORT 2025":
        return _muc_consort(bien_the)
    if chuan == "PRISMA 2020":
        return _muc_prisma()
    goc = K.danh_sach_muc(chuan, thiet_ke, bien_the)
    if goc is None:
        return None
    ra = [m for m in (sang_ban_thao(x, thiet_ke) for x in goc) if m is not None]
    if chuan == "PRISMA-ScR 2018":
        # 25/12/2026: hai yếu tố của mục 18 dùng chung với đề cương nên chỉ khớp câu NÓI VỀ trích dẫn ⇒ bài báo phải có
        # chính trích dẫn của từng nguồn
        ra = [replace(m, yeu_to=(*m.yeu_to, _y("trích dẫn từng nguồn được đưa vào", TRICH_DAN_NC_VAO)))
              if m.ma == "18" else m for m in ra]
        ra = sorted(ra + _muc_prisma_scr_chung(), key=lambda m: (int(re.match(r"\d+", m.ma).group()), m.ma))
    return ra


def chuan_ap_dung_ban_thao(thiet_ke: str, md: str, bt: Optional[BanThao] = None,
                           bien_the: Optional[str] = None) -> List[Tuple[str, str]]:
    """Chuẩn áp cho BÀI BÁO: như K17 nhưng chuẩn đề cương (SPIRIT, PRISMA-P) đổi sang chuẩn báo cáo cùng thiết kế. Điều
    kiện chuẩn (RECORD, CROSS, COSMIN…) xét ở Phương pháp + Tóm tắt khi tách được chương (không lấy câu bàn luận về
    nghiên cứu khác).

    `bien_the` (05/12/2026): mã biến thể ở `gate_params.G1.bien_the_thiet_ke.ma` (`K.bien_the_tu_meta`) — cộng chuẩn báo
    cáo riêng của biến thể như K17 (CONSORT-SW 2018 cho stepped-wedge, CONSORT crossover 2019 cho bắt chéo…). Trước
    ngày này K18 gọi `K.chuan_ap_dung` không truyền biến thể ⇒ bản thảo bắt chéo/bậc thang chỉ đo theo CONSORT 2025."""
    ket_qua = ""
    if bt is not None:
        # điều kiện kích hoạt chuẩn KHÔNG phụ thuộc ô chờ điền cùng câu (22/11: ở chế độ nộp, «hồ sơ bệnh án điện tử
        # (eHospital) … trích từ [CẦN…]» từng làm RECORD biến mất khỏi bản thảo BTM)
        bt_dk = tach_ban_thao(md, nghiem=False)
        van = "\n".join(p.van for p in bt_dk.cac_phan if p.tieu_de in ("⟦phuong_phap⟧", "⟦tom_tat⟧"))
        if van:
            ket_qua = "\n".join(p.van for p in bt_dk.cac_phan if p.tieu_de == "⟦ket_qua⟧")
        md = van or bt_dk.md_sach
    ra = []
    # 22/11/2026: phần mở rộng CONSORT cho thử nghiệm cụm/không kém hơn (`K.CHUAN_DIEU_KIEN_RCT`) áp cho bài báo cùng
    # điều kiện với đề cương — chỉ đọc phần đề tài tự nêu thiết kế (ở đây: Phương pháp + Tóm tắt; `K.chuan_ap_dung`
    # còn bỏ Giới thiệu/Bàn luận/TLTK khi văn bản chưa tách chương). Mục kết quả có tiêu chí bài báo riêng (`_GHI_DE`).
    for ten, ly_do in K.chuan_ap_dung(thiet_ke, md, bien_the):
        moi = CHUAN_BAN_THAO.get(ten)
        if moi and moi in {c for c, _ in ra}:
            continue  # chuẩn bài báo đã có (vd n_of_1 khai CENT 2015 lẫn SPENT 2019) — không chấm hai lần
        ra.append((moi, f"{ly_do} — bài báo dùng {moi} thay {ten}") if moi else (ten, ly_do))
    # 27/12/2026: bài chỉ để lộ phép so sánh nam với nữ ở Kết quả («ở nam 46,4%, ở nữ 54,1%; p = 0,03») vẫn phải báo
    # cáo theo SAGER 2016; bỏ qua thì đúng phân tích làm thêm mà Phương pháp không nói lại thoát mọi mục
    if ket_qua and "SAGER 2016" not in {c for c, _ in ra}:
        ra += [x for x in K.chuan_ap_dung(thiet_ke, ket_qua, bien_the) if x[0] == "SAGER 2016"]
    bi_thay = {x for c, _ in ra for x in THAY_BAI_BAO_BOI_BIEN_THE.get(c, ())}
    return [(c, ly) for c, ly in ra if c not in bi_thay]


def co_so_lieu_tu_dong(md: str) -> bool:
    """Bản thảo coi là ĐÃ CÓ SỐ LIỆU khi không còn ô [CẦN…]/[TO BE COMPLETED…]."""
    return not _O_CAN_RE.search(unicodedata.normalize("NFC", md))


def sang_giao_thuc(muc: MucKiem, thiet_ke: str) -> MucKiem:
    """Mục ĐỀ CƯƠNG cho BÀI BÁO GIAO THỨC: giữ mức độ của K17 (`bao_cao` chỉ liệt kê, `ke_hoach` đòi kế hoạch) nhưng
    tìm theo chương IMRAD của bài báo; mục phương pháp dùng tiêu chí ghi đè cách viết bài báo khi có."""
    tk = K._TK_STROBE.get(S.canonical_design_code(thiet_ke) or "", "")
    gd = _GHI_DE.get((muc.chuan, muc.ma, tk)) or _GHI_DE.get((muc.chuan, muc.ma))
    if gd and muc.muc_do == "bat_buoc" and not gd["chi_de_cuong"]:
        return replace(sang_ban_thao(muc, thiet_ke) or muc, muc_do="bat_buoc")
    phan: List[str] = []
    for k in muc.phan:
        for c in PHAN_SANG_IMRAD.get(k, ("phuong_phap",)):
            if c not in phan:
                phan.append(c)
    if muc.muc_do == "ke_hoach" and "phuong_phap" not in phan:
        phan.append("phuong_phap")  # bài báo giao thức hay đặt kế hoạch (sơ đồ chọn mẫu, khung bảng) ở Phương pháp
    return replace(muc, phan=tuple(phan), ap_dung_khi=_pham_vi(muc.ap_dung_khi, phan),
                   yeu_to=tuple(_thay_mau(replace(y, khi=_pham_vi(y.khi, phan))) for y in muc.yeu_to))


def _ly_do_chua_do(chuan: str, bien_the: Optional[str], doi_tuong: str) -> str:
    """Lý do «chưa đo» của một chuẩn không có mục kiểm — cùng nguồn lý do với K17 (`K.doi_chieu`): biến thể ngoài sổ,
    chuẩn của biến thể chưa có bảng mục gốc đọc qua kênh được phép (`TC.CHUAN_CHUA_CO_NGUON`), còn lại là chuẩn chưa
    có tiêu chí tự động. Không bao giờ tính là đạt."""
    if chuan == K.CHUAN_BIEN_THE_LA:
        return (f"biến thể «{bien_the}» không có trong sổ bien_the_thiet_ke — không xác định được chuẩn báo cáo riêng, "
                "KHÔNG ĐO ĐƯỢC, không tính là đạt")
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415 — nạp trễ như `K.doi_chieu`

    return TC.CHUAN_CHUA_CO_NGUON.get(chuan) or (f"chuẩn chưa có tiêu chí kiểm tự động {doi_tuong} — KHÔNG ĐO ĐƯỢC, "
                                                 "không tính là đạt")


def doi_chieu_giao_thuc(md: str, thiet_ke: str, nghiem: bool = False,
                        bien_the: Optional[str] = None) -> Dict[str, object]:
    """BÀI BÁO GIAO THỨC (vd `Bai-bao-giao-thuc_*.md`): tiêu chí ĐỀ CƯƠNG của K17 (chuẩn đề cương SPIRIT/PRISMA-P giữ
    nguyên), phần = chương IMRAD. `nghiem` (chế độ nộp) ⇒ ô [CẦN…] là ô trống và yếu tố `so_lieu` bắt buộc."""
    bt = tach_ban_thao(md, nghiem=nghiem)
    bt_dk = tach_ban_thao(md, nghiem=False)
    van_dk = "\n".join(p.van for p in bt_dk.cac_phan if p.tieu_de in ("⟦phuong_phap⟧", "⟦tom_tat⟧")) or bt_dk.md_sach
    ap_dung = K.chuan_ap_dung(thiet_ke, van_dk, bien_the)
    ket_qua: List[KetQua] = []
    chua_do: List[Tuple[str, str]] = []
    for chuan, _ly in ap_dung:
        goc = K.danh_sach_muc(chuan, thiet_ke, bien_the)
        if goc is None:
            chua_do.append((chuan, _ly_do_chua_do(chuan, bien_the, "theo mục")))
            continue
        for m in goc:
            ket_qua.append(K.khong_ap_dung_theo_bien_the(m, bien_the) or
                           K.cham_muc(sang_giao_thuc(m, thiet_ke), bt.md_sach, bt.cac_phan, khoi_fn=bt.khoi,
                                      co_so_lieu=nghiem))
    thieu = [x for x in thieu_cau_truc(bt, "", co_so_lieu=False) if "Kết quả" not in x]
    return {"che_do": "giao_thuc", "co_so_lieu": nghiem, "chuan": ap_dung, "ket_qua": ket_qua, "chua_do": chua_do,
            "cau_truc": thieu, "cap_chuong": bt.cap_chuong}


# ───────────────────────────── nơi báo cáo từng mục (25/12/2026) ─────────────────────────────
# Bảng kiểm nộp kèm bài từng ghi «đạt trên bản thảo này» ở mọi dòng; bảng kiểm gốc của CONSORT, STROBE, PRISMA… đều có
# cột cho biết mục đó nằm ở đâu trong bài. `cham_muc` chỉ cần MỘT câu khớp nên bằng chứng của nó là câu khớp đầu tiên
# («giấu phân bổ» chỉ sang đoạn Mô tả can thiệp); ở đây chọn đoạn chứa nhiều yếu tố của mục nhất; bằng nhau thì lấy
# chương mà chuẩn xếp mục đó (chương đầu trong `phan`: STROBE 12e là mục Phương pháp dù Kết quả cũng nói tới độ nhạy),
# rồi tới đoạn có tên gần với tiêu chí nhất.
_NHAN_DAU_DONG_RE = re.compile(r"^\s*(?:[-•]\s+)?(\*{1,2})(?P<n>[^*\n]{2,140}?)\s*[:.]?\s*\1(?P<sau>.*)$")
_TEN_BANG_RE = re.compile(r"^\s*\*{1,2}\s*(Bảng(?: (?:bổ sung|S))? ?\d+[a-z]?)\b")
#: tên hình ở dòng ảnh («![Hình 10. …](…)») hoặc dòng in đậm; phần sau là lời của tên hình
_TEN_HINH_RE = re.compile(r"^\s*(?:!\[|\*{1,2})\s*((?:Hình|Sơ đồ|Biểu đồ)(?: (?:bổ sung|S))? ?\d+[a-z]?)\b[.:]?\s*"
                          r"([^*\]]*)")
_DONG_BANG_CHUNG_RE = re.compile(r"^dòng (\d+): «")
_TU_CHUNG = frozenset("và của cho các theo với trong không khi từng một mỗi nêu hay hoặc được là ở đã có số".split())
#: số đoạn nêu cho mỗi chương: đủ để tìm, không biến ô bảng thành danh sách. Bốn vì STROBE 6a có bốn ý ở bốn đoạn
#: (nhận, loại, cách chọn, cách theo dõi)
_SO_DOAN_NOI = 4
#: 27/12/2026: chủ đề của mục (tên mục trong chuẩn) ⇒ tên những đoạn mà bài báo dành riêng cho chủ đề đó, đoạn trước
#: được chọn trước. Đoạn «Phân tích thống kê» dài nên chứa đủ chữ của gần như mọi mục phương pháp; chỉ đếm yếu tố thì
#: bảng kiểm chỉ sang đó (đo 58 bài diễn tập: STROBE 9 về sai lệch chỉ sai ở mọi bài, STROBE 7 về định nghĩa biến chỉ
#: sai ở 11/25 bài). Đoạn được chọn vẫn phải chứa ít nhất một yếu tố của mục.
_DOAN_THEO_CHU_DE = tuple((re.compile(a, re.I), tuple(re.compile(x, re.I) for x in b)) for a, b in (
    (r"^bias$", (r"^(?:kiểm soát|biện pháp giảm) sai lệch",)),
    (r"^(?:trial )?setting(?: and location)?$", (r"^(?:cơ sở|thời gian thu thập|địa điểm)",)),
    (r"^(?:participants|eligibility criteria|study population|participant flow\b.*)$",
     (r"^(?:tiêu (?:chí|chuẩn) (?:nhận|chọn|loại)|cách (?:tuyển chọn|chọn|theo dõi)|tuyển chọn|nguồn nhóm chứng"
      r"|định nghĩa ca)", r"^(?:cơ sở nghiên cứu|thời gian thu thập)")),
    (r"^(?:variables|predictors|exposures?)$",
     (r"^(?:mô tả )?(?:phơi nhiễm|can thiệp)|^nhóm can thiệp|^kết cục|^yếu tố dự báo|^định nghĩa|^đánh giá phơi nhiễm",
      r"^phân tích thống kê")),
    (r"^(?:outcomes?|outcome data|numbers analysed\b.*|main results|(?:selection|measurement) of outcomes)$",
     (r"^kết cục|^bảng \d",)),
    (r"^data (?:sources/measurement|collection (?:process|methods))$", (r"^(?:cách thu thập|đánh giá phơi nhiễm)",)),
    (r"^(?:statistical|analytical) methods$|^quantitative variables$|^missing data$", (r"^phân tích thống kê",)),
    (r"^(?:study|trial) design$", (r"^(?:loại nghiên cứu|hướng thời gian|thiết kế (?:nghiên cứu|thử nghiệm)$)",)),
    (r"^randomisation: sequence", (r"^tạo trình tự",)),
    (r"^(?:limitations|generalisability)$", (r"^hạn chế",)),
    (r"^intervention(?:s|\(s\)| and comparator)?$|^comparators$",
     (r"^(?:mô tả )?can thiệp|^nhóm (?:can thiệp|chứng|điều trị)",)),
    (r"^harms$", (r"^(?:phân tích )?(?:tổn hại|tác hại)",)),
    (r"^(?:other|ancillary) analyses$", (r"^phân (?:nhóm|tích độ nhạy)",)),
    (r"^SAGER 2016: methods$", (r"^giới tính của người tham gia", r"^phân tích thống kê")),
))
#: từ có ở tên của quá nhiều đoạn nên trùng lời của mục cũng không nói được gì
_TU_TEN_DOAN_CHUNG = _TU_CHUNG | frozenset(
    "kết cục chính phụ quả dữ liệu nghiên cứu người tham gia phân tích nhóm can thiệp mô tả trình bày".split())
#: mục đòi cả hai vế thì chỉ cả hai đoạn, dù một đoạn đã đủ yếu tố: chữ trong tiêu chí ⇒ tên hai đoạn
_CAP_DOAN = ((re.compile(r"chính và phụ"), ("kết cục chính", "kết cục phụ")),
             (re.compile(r"tiêu (?:chuẩn|chí) chọn(?: người tham gia \(chọn)?(?:/| và )loại"),
              ("tiêu chí nhận", "tiêu chí loại")))


def _uu_tien_doan(mau: Sequence["re.Pattern[str]"], tu_muc: set, doan: str, cha: bool = False) -> int:
    """Độ ưu tiên của một đoạn theo TÊN nó: phần lớn từ của tên nằm trong lời của mục («Xử lý mất theo dõi» với STROBE
    12d) đứng đầu, rồi tới các đoạn dành riêng cho chủ đề theo thứ tự khai; 0 ⇒ tên không nói gì về mục. Tên đoạn lớn
    (`cha`) phải trùng nhiều hơn vì nó gồm nhiều đoạn con."""
    tu = set(re.findall(r"\w{2,}", doan.casefold())) - _TU_TEN_DOAN_CHUNG
    trung = len(tu & tu_muc)
    if (trung >= 3 and trung >= (0.8 if cha else 0.6) * len(tu)) or (not cha and 2 == trung == len(tu)):
        return len(mau) + 1
    return next((len(mau) - i for i, x in enumerate(mau) if x.search(doan)), 0)


def _ten_chuong_noi(tieu_de: str) -> str:
    """«II. PHƯƠNG PHÁP *(… | Tự điền: ~75%)*» ⇒ «Phương pháp»; khối «(tiêu đề)» ⇒ «Tiêu đề»."""
    if tieu_de.startswith("(tiêu đề"):
        return "Tiêu đề"
    ten = re.sub(r"\s*\*?\([^()]*\)\*?\s*$", "", tieu_de).strip(" *")
    ten = re.sub(r"^(?:[IVX]+|\d+)\.\s*", "", ten)
    if ten.casefold().startswith("tóm tắt"):
        return "Tóm tắt"
    return ten[:1].upper() + ten[1:].lower() if ten.isupper() else ten


def _nhan_doc_duoc(x: str, rut: bool = False) -> str:
    """Nhãn đoạn viết được vào bảng kiểm; "" với số thứ tự «(1)», mã phân tích trong máy hay nhãn quá dài. `rut` ⇒ nhãn
    dài giữ phần trước dấu gạch hoặc ngoặc giải thích («Sự tham gia của người bệnh và cộng đồng — khác biệt…»)."""
    x = re.sub(r"^§\d+[a-z]?\s+", "", x).strip()
    if rut and len(x) > 60:
        x = re.split(r"\s+[—–]\s+|\s+\(", x, maxsplit=1)[0].rstrip(" :.,;")
    return x if len(x) <= 60 and not re.search(r"[`_|\[\]]", x) and re.search(r"[^\W\d_]{3}", x) else ""


def _doan_noi(dong: Sequence[str], i: int, dau_chuong: int, cha: bool = False) -> str:
    """Tên đoạn chứa dòng i: tên bảng với hàng bảng, nhãn đậm/nghiêng đầu dòng, hoặc nhãn đoạn gần nhất phía trên.
    `cha` (27/12/2026) ⇒ tên đoạn lớn chứa nó: nhãn đậm đứng riêng hoặc đề mục («Kiểm soát sai lệch» của dòng «Nhiễu do
    chỉ định: …»)."""
    if cha:
        for j in range(i, dau_chuong, -1):
            m = _NHAN_DAU_DONG_RE.match(dong[j])
            if _DE_MUC_RE.match(dong[j]) or (m and m[1] == "**" and not m.group("sau").strip()
                                             and not _TEN_BANG_RE.match(dong[j]) and not _TEN_HINH_RE.match(dong[j])):
                return _nhan_doc_duoc(m.group("n") if m else re.sub(r"^#+\s*", "", dong[j]).strip(" *"))
        return ""
    la_bang = dong[i].lstrip().startswith("|")
    for j in range(i, dau_chuong - 1, -1):
        d = dong[j]
        if j > dau_chuong and _DE_MUC_RE.match(d):
            return _nhan_doc_duoc(re.sub(r"^#+\s*", "", d).strip(" *"))
        b = _TEN_BANG_RE.match(d)
        if b and (la_bang or j == i):
            return b.group(1)
        if h := _TEN_HINH_RE.match(d):
            # 27/12/2026: dòng ảnh và tên hình dài không được nhận nên hàm leo tiếp lên lấy tên của hình TRƯỚC; tên hình
            # chỉ nói cho chính nó và dòng liền ngay dưới, cách một dòng trống là đoạn khác
            if all(x.strip() for x in dong[j:i + 1]):
                return _nhan_doc_duoc(f"{h[1]}. {h[2].strip(' .')}", rut=True) or h[1]
            continue
        m = None if b or la_bang else _NHAN_DAU_DONG_RE.match(d)
        # dòng phía trên chỉ cho tên đoạn khi nó là nhãn đứng riêng («**Cỡ mẫu:**»)
        sau = bool(m and m.group("sau").strip())
        if m and (j == i or not sau) and (ten := _nhan_doc_duoc(m.group("n"), rut=sau)):
            return ten
    return ""


def _tach_theo_nhan(dv: Tuple[int, str]) -> List[Tuple[int, str]]:
    """Đoạn văn ⇒ các đoạn con mở bằng một nhãn đầu dòng. «*Tiêu chí nhận:* …» và «*Cơ sở nghiên cứu:* …» viết liền dòng
    nhau là một đoạn của Markdown, nên dò trên cả đoạn thì mọi yếu tố đều mang tên của dòng đầu (27/12/2026)."""
    ra: List[Tuple[int, List[str]]] = []
    for k, d in enumerate(dv[1].split("\n")):
        if not ra or _NHAN_DAU_DONG_RE.match(d):
            ra.append((dv[0] + k, []))
        ra[-1][1].append(d)
    return [(so, "\n".join(ds)) for so, ds in ra]


def noi_bao_cao(bt: BanThao, muc: MucKiem, co_so_lieu: bool = True) -> str:
    """«Phương pháp (Tiêu chí nhận, Tiêu chí loại); Kết quả (Bảng 1)» — nơi bài báo cáo một mục đã đạt; "" khi không
    định vị được.

    27/12/2026: chọn trước đoạn mà bài dành riêng cho chủ đề của mục (`_DOAN_THEO_CHU_DE`, hoặc tên đoạn trùng lời của
    mục), rồi mới tới đoạn chứa nhiều yếu tố nhất; phần Kết quả đứng trước phần Kết quả bổ sung."""
    can = [y for y in muc.yeu_to if not y.cam and not (y.so_lieu and not co_so_lieu)
           and not (y.khi and not K.dieu_kien(y.khi, bt.md_sach, bt.cac_phan))]
    dong = bt.md_sach.split("\n")
    tu_muc = set(re.findall(r"\w{2,}", f"{muc.tieu_chi} {muc.chu_de}".casefold())) - _TU_CHUNG
    bac: Dict[int, int] = {}
    for b, k in enumerate(muc.phan):
        for p in bt.khoi((k,)):
            bac.setdefault(p.dong_dau, b)
    mau_doan = next((b for a, b in _DOAN_THEO_CHU_DE
                     if a.search(muc.chu_de) or a.search(f"{muc.chuan}: {muc.chu_de}")), ())
    # (độ ưu tiên theo tên đoạn, yếu tố có mặt, −thứ bậc của chương, độ gần tên, dòng, chương, đoạn)
    ung: List[Tuple[float, set, float, int, int, str, str]] = []
    rieng = {k: {q.dong_dau for q in bt.khoi(y.phan)} for k, y in enumerate(can) if y.phan}

    def do(p: "K.Phan", dv: Tuple[int, str]) -> None:
        """Dò yếu tố trong một đoạn; có thì ghi đoạn vào danh sách ứng viên."""
        co = {k: b for k, y in enumerate(can) if k not in rieng or p.dong_dau in rieng[k]
              for b in [K._tim(y.mau, [dv], y.nhan, y.de_muc, y.che)] if b}
        if not co:
            return
        i = min(int(_DONG_BANG_CHUNG_RE.match(b).group(1)) for b in co.values()) - 1
        chuong = _ten_chuong_noi(p.tieu_de)
        doan = "" if chuong == "Tiêu đề" else _doan_noi(dong, i, p.dong_dau - 1)
        uu = _uu_tien_doan(mau_doan, tu_muc, doan)
        if not uu and not re.match(r"(?:Hình|Sơ đồ|Biểu đồ|Bảng) ", doan):
            cha = _doan_noi(dong, i, p.dong_dau - 1, cha=True)
            if uu := _uu_tien_doan(mau_doan, tu_muc, cha, cha=True):
                doan = cha
        gan = len(tu_muc & (set(re.findall(r"\w{2,}", doan.casefold())) - _TU_CHUNG))
        # tên đoạn chỉ có nghĩa ở chương mà chuẩn xếp mục đó; phần bổ sung nhường đoạn cùng chủ đề ở phần chính
        phu = "bổ sung" in chuong.casefold()
        ung.append((0 if bac[p.dong_dau] else uu / 2 if phu else uu, set(co), -bac[p.dong_dau] - phu / 2, gan, i,
                    chuong, doan))

    for p in bt.khoi(muc.phan):
        for dv in K._don_vi(p, de_muc=any(y.de_muc for y in can)):
            for doan_con in _tach_theo_nhan(dv):
                do(p, doan_con)
    con, chon = set(range(len(can))), []
    while con and ung:
        tot = max(ung, key=lambda u: (bool(u[1] & con), u[0], len(u[1] & con), u[2], u[3], -u[4]))
        if not tot[1] & con:
            break
        chon.append(tot)
        con -= tot[1]
    for nhan in (x for mau, cap in _CAP_DOAN if mau.search(muc.tieu_chi) for x in cap):
        them = [u for u in ung if u[6].casefold() == nhan]
        if them and not any(u in chon for u in them):
            chon.append(max(them, key=lambda u: (len(u[1]), u[2], -u[4])))
    noi: Dict[str, List[str]] = {}
    for *_x, chuong, doan in sorted(chon, key=lambda u: u[4]):
        ds = noi.setdefault(chuong, [])
        if doan and doan not in ds:
            ds.append(doan)
    return "; ".join(c + (f" ({', '.join(ds[:_SO_DOAN_NOI])})" if ds else "") for c, ds in noi.items())


#: đề mục mở phụ lục bảng kiểm: «CHECKLIST …» ở bản làm việc, «BẢNG KIỂM …» ở bản gửi tạp chí (25/12/2026)
MOC_PHU_LUC_BANG_KIEM = re.compile(r"\n## PHỤ LỤC — (?:CHECKLIST|BẢNG KIỂM)")


def than_bai(md: str) -> str:
    """Bản thảo tới trước phụ lục bảng kiểm: chữ của chính bảng kiểm không được tính là bài đã viết mục đó."""
    return MOC_PHU_LUC_BANG_KIEM.split("\n" + (md or ""), maxsplit=1)[0][1:]


# ─────────── mục có chữ nhưng nội dung mới đủ một phần (30/12/2026, người chấm độc lập) ───────────
#: đầu lời ghi của mục báo cáo một phần: chỉ nhắc, không giữ cổng, vì đây là phép đọc câu chữ
MOT_PHAN = "mới báo cáo một phần: "
_BIEN_NHAN_KHAU = re.compile(r"[\s*_]*(?:(?:nhóm )?tuổi|giới|nam\b|nữ\b|học vấn|trình độ|nghề|dân tộc|tôn giáo|"
                             r"hôn nhân|nơi (?:ở|cư trú)|thu nhập|bảo hiểm|(?:tên )?biến\W*$|đặc điểm\W*$|số người|"
                             r"toàn bộ|\d|[<>≤≥]|age\b|sex\b|gender\b)", re.I)
_CO_DO = re.compile(r"\bđo (?:được )?(?:huyết áp|cân nặng|chiều cao|mật độ xương|chức năng hô hấp|vòng (?:eo|bụng))|"
                    r"\bhuyết áp (?:được )?đo", re.I)
_MAY_DO = re.compile(r"\bmáy\b|huyết áp kế|thiết bị|hiệu chuẩn|\bDXA\b|hấp thụ tia X|"
                     r"\bcân (?:điện tử|bàn)|thước đo", re.I)
_TU_THE = re.compile(r"tư thế|\bngồi\b|\bnằm\b|\bnghỉ\b", re.I)


def _chu_chuong(bt: BanThao, chuong: str) -> str:
    return "\n".join(p.van for p in bt.khoi((chuong,)))


def _mot_phan_bang_nen(bt: BanThao) -> Optional[str]:
    """CONSORT 25 đòi đặc điểm nhân khẩu VÀ lâm sàng. Bảng 1 mà hàng nào cũng là tuổi, giới… thì mới có một nửa."""
    m = re.search(r"^[*_\s]*Bảng 1\b[^|]*?((?:^[ \t]*\|.*\n?)+)", _chu_chuong(bt, "ket_qua"), re.M)
    hang = [d.split("|")[1].strip() for d in (m[1] if m else "").splitlines()
            if re.match(r"\s*\|(?!\s*:?-{2,})", d)]
    if len(hang) < 2 or not all(_BIEN_NHAN_KHAU.match(h) for h in hang if h):
        return None
    return "bảng đặc điểm nền mới có biến nhân khẩu, chưa có đặc điểm lâm sàng nào"


def _mot_phan_tac_hai(bt: BanThao) -> Optional[str]:
    """CONSORT 27: Phương pháp nói sẽ phân độ, đánh giá liên quan của biến cố mà Kết quả không báo."""
    pp, kq = _chu_chuong(bt, "phuong_phap"), _chu_chuong(bt, "ket_qua")
    thieu = [ten for ten, hua, bao in (
        ("mức độ nặng của biến cố", r"phân độ[^.\n]{0,60}(?:nhẹ|nặng|độ 1|CTCAE|mức ảnh hưởng)",
         r"(?:\d[^.\n]{0,60}(?:mức độ |độ )?(?:nhẹ|vừa|nặng)\b|(?:nhẹ|vừa|nặng)\b[^.\n]{0,40}\d|độ [1-5]\b)"),
        ("mức liên quan với can thiệp", r"đánh giá (?:mức (?:độ )?)?liên quan",
         r"liên quan (?:với|đến|tới) (?:can thiệp|thuốc|tin nhắn|điều trị)|không liên quan"),
    ) if re.search(hua, pp, re.I) and not re.search(bao, "\n".join(
        d for d in kq.splitlines() if re.search(r"biến cố|tác hại|tác dụng", d, re.I)), re.I)]
    return f"phần Phương pháp có nêu nhưng Kết quả chưa báo {' và '.join(thieu)}" if thieu else None


def _mot_phan_uoc_luong_tho(bt: BanThao) -> Optional[str]:
    """STROBE 16a: ước lượng thô phải cùng thước đo với ước lượng hiệu chỉnh; hiệu số thô không thay cho RR thô."""
    con = re.sub(r"hiệu số (?:nguy cơ|tỷ lệ|trung bình) thô", "", _chu_chuong(bt, "ket_qua"), flags=re.I)
    if re.search(UOC_LUONG_THO, con, re.I):
        return None
    return "chỉ có hiệu số thô, chưa có ước lượng thô của tỷ số đã hiệu chỉnh"


def _mot_phan_do_luong(bt: BanThao) -> Optional[str]:
    """STROBE 8: đo trên người bệnh thì nêu dụng cụ đo; đo huyết áp còn cần tư thế hoặc thời gian nghỉ trước khi đo."""
    pp = _chu_chuong(bt, "phuong_phap")
    m = _CO_DO.search(pp)
    if not m:
        return None
    thieu = [ten for ten, co in (("dụng cụ đo", _MAY_DO.search(pp)),
                                 ("tư thế và thời gian nghỉ trước khi đo huyết áp",
                                  "huyết áp" not in m[0].lower() or _TU_THE.search(pp))) if not co]
    return f"chưa nêu {' và '.join(thieu)}" if thieu else None


_XET_MOT_PHAN = {("CONSORT 2025", "25"): _mot_phan_bang_nen, ("CONSORT 2025", "27"): _mot_phan_tac_hai,
                 ("STROBE 2007", "16a"): _mot_phan_uoc_luong_tho, ("STROBE 2007", "8"): _mot_phan_do_luong}


def doi_chieu_ban_thao(md: str, thiet_ke: str, co_so_lieu: Optional[bool] = None,
                       bien_the: Optional[str] = None) -> Dict[str, object]:
    """Đối chiếu bản thảo: {'che_do', 'co_so_lieu', 'chuan', 'ket_qua': [KetQua], 'chua_do': [(chuẩn, lý do)],
    'cau_truc': [chương thiếu]}. `bien_the`: xem `chuan_ap_dung_ban_thao`."""
    if co_so_lieu is None:
        co_so_lieu = co_so_lieu_tu_dong(md)
    bt = tach_ban_thao(md, nghiem=co_so_lieu)
    ap_dung = chuan_ap_dung_ban_thao(thiet_ke, md, bt, bien_the)
    ket_qua: List[KetQua] = []
    chua_do: List[Tuple[str, str]] = []
    ly_do_kq = ("bản thảo chưa có số liệu (còn ô [CẦN…], chưa chạy chế độ nộp) — phần kết quả/bàn luận CHƯA ĐO ĐƯỢC, "
                "không tính là đạt")
    for chuan, _ly in ap_dung:
        muc = danh_sach_muc_ban_thao(chuan, thiet_ke, bien_the)
        if muc is None:
            chua_do.append((chuan, _ly_do_chua_do(chuan, bien_the, "cho bản thảo")))
            continue
        for m in muc:
            chi_kq = bool(m.phan) and set(m.phan) <= CHUONG_KET_QUA
            kq = K.cham_muc(m, bt.md_sach, bt.cac_phan, khoi_fn=bt.khoi, co_so_lieu=co_so_lieu,
                            chua_do_ly_do=ly_do_kq if (chi_kq and not co_so_lieu) else None)
            if kq.trang_thai == "dat":
                kq.noi_bao_cao = noi_bao_cao(bt, m, co_so_lieu)
                xet = _XET_MOT_PHAN.get((chuan, m.ma))
                loi = xet(bt) if xet else None
                if loi:  # không đánh ô, nhưng cũng không giữ cổng
                    kq.trang_thai, kq.thieu = "canh_bao", [MOT_PHAN + loi]
            ket_qua.append(kq)
    return {"che_do": "ban_thao", "co_so_lieu": co_so_lieu, "chuan": ap_dung, "ket_qua": ket_qua,
            "chua_do": chua_do, "cau_truc": thieu_cau_truc(bt, thiet_ke, co_so_lieu), "cap_chuong": bt.cap_chuong}
