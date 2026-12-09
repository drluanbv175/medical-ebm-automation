"""Căn cứ Thông tư 43/2024/TT-BYT của hồ sơ gửi Hội đồng Đạo đức sau chấp thuận theo đúng phạm vi (04/12/2026).

Sự cố: `tools/ho_so_sau_chap_thuan.py` trích «Điều 6 khoản 1 điểm a» làm căn cứ cho đơn đề nghị thay đổi đề cương và
báo cáo kết quả của MỌI đề tài. Văn bản gốc (vbpl.vn, đọc lại 04/12/2026): Điều 6 khoản 1 điểm a là nhiệm vụ Hội đồng
cấp cơ sở thẩm định hồ sơ «đối với nghiên cứu thử nghiệm lâm sàng thuốc, thử nghiệm lâm sàng thiết bị y tế và thử
nghiệm lâm sàng kỹ thuật mới, phương pháp mới … trước khi gửi Hội đồng đạo đức cấp quốc gia» — không áp cho nghiên cứu
quan sát. Căn cứ chung: Điều 7 khoản 1 điểm a (chấp thuận bản sửa đổi, bổ sung đề cương, báo cáo kết quả) · Điều 18
khoản 2–3 · Điều 19 khoản 2–3 · Điều 20 khoản 1 (giám sát qua báo cáo tiến độ) · Điều 6 khoản 1 điểm c · Phụ lục I
mục 6. Thử nghiệm lâm sàng: thêm Điều 6 khoản 1 điểm a và Điều 8 khoản 2.

Luật được canh:
  * Đề tài không phải thử nghiệm lâm sàng ⇒ không văn bản nào trích Điều 6 khoản 1 điểm a; căn cứ chung đủ.
  * Phụ lục 11 «Thử nghiệm lâm sàng» Có ⇒ cả ba văn bản trích Điều 6 khoản 1 điểm a; báo cáo tiến độ thêm Điều 8
    khoản 2.
  * Chưa khai mà thiết kế không loại trừ được thử nghiệm (rct, chẩn đoán, chưa chốt) hoặc khai mâu thuẫn ⇒ chưa xác
    định: căn cứ chung + dữ kiện cần nhập, KHÔNG tự thêm hay bỏ Điều 6 khoản 1 điểm a.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

docx = pytest.importorskip("docx")

from tests import test_ho_so_nguon_chung_20261122 as _TNC  # noqa: E402
from tests.test_ho_so_nguon_chung_20261122 import STUDY, dat_khoi  # noqa: E402
from tools import ho_so_hdd_bvqy175 as HDD  # noqa: E402
from tools import ho_so_nguon_chung as HSC  # noqa: E402
from tools import ho_so_sau_chap_thuan as SCT  # noqa: E402

de_tai = _TNC.de_tai  # fixture dùng chung: đề tài giả cắt ngang đủ nguồn
D61A = "Điều 6 khoản 1 điểm a"


def _sua(design: str | None = None, pl11: object = "bo", c4: object = "bo"):
    """Sửa study_meta của đề tài giả: thiết kế G1 (và design_code) cùng câu trả lời Phụ lục 11 / Phụ lục 10 C4
    («bo» = không khai — gỡ câu trả lời sẵn có của fixture, giữ phần còn lại của khối hồ sơ đơn vị)."""
    def sua(m: dict) -> None:
        if design is not None:
            m["gate_params"]["G1"]["design"] = design
            m["design_code"] = design
        o = m
        for k in HSC.KHOI_HDD[:-1]:
            o = o.setdefault(k, {})
        if not isinstance(o.get(HSC.KHOI_HDD[-1]), dict):
            dat_khoi(m, HSC.KHOI_HDD, {})
        hdd = o[HSC.KHOI_HDD[-1]]
        qc = hdd.setdefault("phu_luc_11", {}).setdefault("quy_che_dac_biet", {})
        pn = hdd.setdefault("phu_luc_10", {}).setdefault("phan_nam", {})
        qc.pop("thu_nghiem_lam_sang", None)
        pn.pop("C4_thu_nghiem_thuoc_can_thiep", None)
        if pl11 != "bo":
            qc["thu_nghiem_lam_sang"] = pl11
        if c4 != "bo":
            pn["C4_thu_nghiem_thuoc_can_thiep"] = {"gia_tri": c4, "giai_thich": "giả"}
    return sua


def _van(goc: Path, loai: str) -> str:
    return "\n".join(HDD._van_ban_docx(goc / STUDY / "ho_so_hdd" / "sau_chap_thuan" / SCT.ten_tep(loai, STUDY)))


def test_hang_can_cu_dung_van_ban_goc() -> None:
    """Căn cứ chung không trích Điều 6 khoản 1 điểm a; bộ thử nghiệm lâm sàng = bộ chung + Điều 6 khoản 1 điểm a."""
    for k in SCT.LOAI:
        assert D61A not in SCT.CAN_CU[k], k
        assert SCT.CAN_CU_THU_NGHIEM[k].startswith(f"Thông tư 43/2024/TT-BYT, {D61A};"), k
        for doan in SCT.CAN_CU[k].removeprefix("Thông tư 43/2024/TT-BYT, ").rstrip(".").split("; "):
            assert doan in SCT.CAN_CU_THU_NGHIEM[k], f"{k}: bộ thử nghiệm thiếu căn cứ chung «{doan}»"
    for k in ("sua_doi", "ket_qua"):
        assert "Điều 7 khoản 1 điểm a" in SCT.CAN_CU[k], f"{k}: Hội đồng chấp thuận bản sửa đổi/báo cáo kết quả"
    assert "Điều 19 khoản 2" in SCT.CAN_CU["sua_doi"] and "Điều 19 khoản 3" in SCT.CAN_CU["ket_qua"]
    assert "Điều 20 khoản 1" in SCT.CAN_CU["tien_do"] and "Điều 6 khoản 1 điểm c" in SCT.CAN_CU["tien_do"]
    assert "Điều 8 khoản 2" in SCT.CAN_CU_THU_NGHIEM["tien_do"] and "Điều 8" not in SCT.CAN_CU["tien_do"]


@pytest.mark.parametrize(("design", "pl11", "c4", "ky_vong"), [
    ("cross_sectional", "bo", "bo", False),   # thiết kế quan sát ⇒ không thể là thử nghiệm
    ("cohort", "bo", "bo", False),
    ("rct", "bo", "bo", None),                # can thiệp chưa khai ⇒ chưa xác định
    ("diagnostic", "bo", "bo", None),         # thiết bị chẩn đoán mới có thể là thử nghiệm thiết bị y tế
    ("", "bo", "bo", None),                   # chưa chốt thiết kế
    ("rct", True, "bo", True),                # chủ nhiệm khai thử nghiệm lâm sàng
    ("rct", True, True, True),
    ("rct", False, "bo", False),              # can thiệp không phải thử nghiệm lâm sàng (vd giáo dục sức khoẻ)
    ("rct", False, True, False),
    ("rct", True, False, None),               # mâu thuẫn ⇒ không đoán
    ("rct", "bo", True, None),                # có can thiệp, chưa khai thử nghiệm lâm sàng
    ("rct", "bo", False, False),              # không có thuốc/can thiệp thử nghiệm
    ("cross_sectional", True, "bo", True),    # lời khai thắng suy luận từ thiết kế
    ("rct", "Có", "bo", None),                # giá trị không phải bool ⇒ chưa khai
])
def test_pham_vi_thu_nghiem(de_tai, design, pl11, c4, ky_vong) -> None:
    goc = de_tai(meta_sua=_sua(design, pl11, c4))
    pham_vi, ly_do = SCT.pham_vi_thu_nghiem(HSC.NguonDeTai(goc, STUDY, {}))
    assert pham_vi is ky_vong, ly_do
    assert ly_do, "phải ghi lý do phạm vi"


def test_tap_khong_can_thiep_tach_roi_thiet_ke_can_thiep() -> None:
    """Tập «thiết kế không can thiệp» (chưa khai thì kết luận «không phải thử nghiệm») không bao giờ chứa mã thiết kế
    can thiệp (rct, non_randomized).

    09/12/2026: từ khi `pham_vi_thu_nghiem` hỏi thêm `bien_the_thiet_ke.la_can_thiep` (khoá hệ G9, nối tiếp), mã «rct»
    lỡ lọt vào tập này vẫn ra «chưa xác định» nhờ lớp chặn thứ hai — đột biến KC-TT43-D61A-THIET-KE thành tương đương
    về kết luận nên ca tham số ở trên không còn bắt được. Hai tập phải tách rời NGAY TẠI NGUỒN, không trông vào lớp
    sau."""
    import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415 — tools/ đã nằm trong sys.path

    chong = SCT.THIET_KE_KHONG_CAN_THIEP & NQ.THIET_KE_CAN_THIEP
    assert not chong, f"mã can thiệp nằm trong tập không can thiệp: {sorted(chong)}"


def test_khong_phai_thu_nghiem_khong_trich_dieu_6_1_a(de_tai, capsys) -> None:
    goc = de_tai()  # cắt ngang; fixture khai Phụ lục 10 C4 «Không»
    d = SCT.trich(goc, STUDY, {})
    assert d["meta"]["thu_nghiem_lam_sang"] is False and d["can_cu"] == SCT.CAN_CU
    assert HDD.main(["sau-chap-thuan", "--study", STUDY, "--exports-root", str(goc), "--loai", "ca_ba", "--ghi"]) == 0
    out = capsys.readouterr().out
    assert "Phạm vi Điều 6 khoản 1 điểm a: không áp dụng" in out
    for k in SCT.LOAI:
        van = _van(goc, k)
        assert f"Căn cứ: {SCT.CAN_CU[k]}" in van, k
        assert D61A not in van, f"{k}: nghiên cứu quan sát không được trích {D61A}"
    dm = (goc / STUDY / "ho_so_hdd" / "sau_chap_thuan" / f"DANH_MUC_SAU_CHAP_THUAN_{STUDY}.md").read_text(
        encoding="utf-8")
    assert "Điều 7 khoản 1 điểm a" in dm and "Phạm vi Điều 6 khoản 1 điểm a: không áp dụng" in dm


def test_thu_nghiem_lam_sang_trich_dieu_6_1_a(de_tai, capsys) -> None:
    goc = de_tai(meta_sua=_sua("rct", pl11=True))
    assert HDD.main(["sau-chap-thuan", "--study", STUDY, "--exports-root", str(goc), "--loai", "ca_ba", "--ghi"]) == 0
    assert "Phạm vi Điều 6 khoản 1 điểm a: áp dụng — thử nghiệm lâm sàng" in capsys.readouterr().out
    for k in SCT.LOAI:
        assert f"Căn cứ: {SCT.CAN_CU_THU_NGHIEM[k]}" in _van(goc, k), k
    assert "Điều 8 khoản 2" in _van(goc, "tien_do")


def test_chua_xac_dinh_la_du_kien_can_nhap(de_tai, capsys) -> None:
    goc = de_tai(meta_sua=_sua("rct"))
    d = SCT.trich(goc, STUDY, {})
    assert d["meta"]["thu_nghiem_lam_sang"] is None
    for k in SCT.LOAI:
        assert d["can_cu"][k].startswith(SCT.CAN_CU[k]) and HSC.TIEN_TO_CAN_NHAP in d["can_cu"][k], k
    assert HDD.main(["sau-chap-thuan", "--study", STUDY, "--exports-root", str(goc), "--loai", "ca_ba", "--ghi"]) == 0
    assert "Phạm vi Điều 6 khoản 1 điểm a: chưa xác định — dữ kiện cần nhập" in capsys.readouterr().out
    for k in SCT.LOAI:
        van = _van(goc, k)
        assert f"Căn cứ: {SCT.CAN_CU[k]}" in van and "[CẦN" not in van and not HSC.DAU_DANH_DAU.search(van), k
    dm = (goc / STUDY / "ho_so_hdd" / "sau_chap_thuan" / f"DANH_MUC_SAU_CHAP_THUAN_{STUDY}.md").read_text(
        encoding="utf-8")
    can_nhap = dm.split("## Dữ kiện cần nhập", 1)[1]
    assert "thử nghiệm lâm sàng thuốc, thiết bị y tế, kỹ thuật mới" in can_nhap, "phải liệt kê ở dữ kiện cần nhập"
    assert "[DỮ KIỆN CẦN NHẬP" not in dm.split("## Gói ký", 1)[0], "dòng căn cứ của danh mục không mang dấu nội bộ"
