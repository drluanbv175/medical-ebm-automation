"""Bàn luận phải có nội dung thật: đối chiếu y văn có trích dẫn, nguồn sai lệch, độ chính xác (23/12/2026).

Trước đây 31/60 kịch bản giả lập đạt CONSORT 2025 mục 29–30, STROBE mục 19–20 nhờ câu đệm bộ sinh G7 tự chèn; bỏ câu đệm
thì lời của tác giả thiếu. Phép quét cuối tệp chấm Bàn luận của MỌI kịch bản trong vài giây, không chờ giả lập."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for thu_muc in (ROOT, ROOT / "tools"):
    if str(thu_muc) not in sys.path:
        sys.path.insert(0, str(thu_muc))

import dien_giai_ket_qua as DG  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402


@pytest.mark.parametrize("cau", [
    "Chiều hiệu quả phù hợp với phân tích gộp 16 thử nghiệm: OR 2.11, KTC 95% 1.52–2.93 (PMID 26831740).",
    "Kết quả tương tự một thuần tập trước đó [12].",
    "Thử nghiệm trước (doi: 10.1000/abc.1) có tỷ lệ cao hơn.",
    "Ngưỡng 75% trùng trung vị ngưỡng của các nghiên cứu Delphi (PMID 24581294).",
    "Bài đó báo RR 1,33 (PMID 26462494). Hai con số không so trực tiếp được vì mẫu số khác nhau.",
    "Thử nghiệm đó báo 70% so với 48% (PMID 35342691). Can thiệp khác nhau nên chỉ đối chiếu mức tỷ lệ nền.",
])
def test_nhan_cau_doi_chieu_y_van(cau):
    assert re.search(TB.SO_SANH_Y_VAN, cau, re.IGNORECASE)


@pytest.mark.parametrize("cau", [
    # chỉ kể số của bài được dẫn, không nói gì về nghiên cứu này
    "Thử nghiệm đó (PMID 35342691) báo tỷ lệ đạt đích 70% ở nhóm nhắn tin so với 48% ở nhóm chứng.",
    "Kết quả tương tự các nghiên cứu trước.",
    "Phù hợp với y văn. Cỡ mẫu tính theo tài liệu [5].",
    "Bài đó báo RR 1,33 (PMID 26462494).\nHai con số không so trực tiếp được.",
])
def test_khong_nhan_cau_chi_ke_so(cau):
    assert not re.search(TB.SO_SANH_Y_VAN, cau, re.IGNORECASE)


@pytest.mark.parametrize("cau, dat", [
    ("KTC 95% của từng người rộng", True), ("thử nghiệm không đủ lực phát hiện tương tác", True),
    ("ước lượng thiếu chính xác", True), ("KTC 95% từ 1,1 đến 1,3", False), ("một cơ sở, theo dõi 6 tháng", False)])
def test_nhan_cau_thieu_chinh_xac(cau, dat):
    mau = next(y.mau for y in TB._CONSORT["30"][2] if y.ten == "thiếu chính xác")
    assert bool(re.search(mau, cau, re.IGNORECASE)) is dat


def _dien_giai(tmp_path: Path, muc_4: str) -> dict:
    van = "\n\n".join(f"{DG.MUC[k]}\n\n{muc_4 if k == 3 else 'Nội dung mục này.'}" for k in range(5))
    (tmp_path / DG.TEN_TEP.format(study="ZZ-BL")).write_text(van, encoding="utf-8", newline="\n")
    return G7.ban_luan_tu_dien_giai_g7(tmp_path, "ZZ-BL")


def test_tach_han_che_cua_tong_quan_giu_nhan(tmp_path):
    ra = _dien_giai(tmp_path, "Điểm mạnh: hai người trích độc lập. Hạn chế của bằng chứng được đưa vào: ít nghiên cứu. "
                              "Hạn chế của quy trình tổng quan này: chỉ tìm hai ngôn ngữ.")
    assert ra["diem_manh"] == "Hai người trích độc lập."
    assert ra["han_che"].startswith("Hạn chế của bằng chứng được đưa vào: ít nghiên cứu. Hạn chế của quy trình")


def test_tach_han_che_thuong_bo_nhan(tmp_path):
    ra = _dien_giai(tmp_path, "Điểm mạnh: ngẫu nhiên hoá. Hạn chế: một cơ sở. Hạn chế của phần kinh tế: khung 6 tháng.")
    assert ra["han_che"] == "Một cơ sở. Hạn chế của phần kinh tế: khung 6 tháng."


def _thieu_o_ban_luan(kb: dict) -> list:
    """Mục chuẩn báo cáo chỉ đặt ở Bàn luận/Kết luận mà lời của tác giả giả lập chưa đáp ứng."""
    hs = kb.get("ho_so_tron_vong") or {}
    dg, g7 = hs.get("dien_giai") or {}, hs.get("tra_loi_g7") or {}
    van = {k: re.sub(r"\{[^{}]*\}", "1,23", str(dg.get(k) or "")) for k in ("muc_2", "muc_3", "muc_4", "muc_5")}
    m = G7._HAN_CHE_RE.search(van["muc_4"])
    manh, han = ((van["muc_4"][:m.start()], (f"Hạn chế{m['cua']}: " if m["cua"] else "") + van["muc_4"][m.end():])
                 if m else (van["muc_4"], ""))
    # câu tác hại của thử nghiệm do bộ sinh G7 viết từ G6, không phải lời tác giả giả lập
    tac_hai = " Lợi ích về hiệu quả cần cân nhắc cùng các biến cố bất lợi." if kb["thiet_ke"].startswith("rct") else ""
    ket_luan = re.sub(r"\{[^{}]*\}", "1,23", str(g7.get("ket_luan") or ""))
    doan = [("§1 Tóm tắt phát hiện chính", van["muc_2"] + tac_hai), ("§2 Đối chiếu với y văn", van["muc_3"]),
            ("§4 Điểm mạnh", manh), ("§5 Hạn chế", han), ("§6 Ý nghĩa lâm sàng và chính sách", van["muc_5"])]
    md = ("# T\n\n## II. PHƯƠNG PHÁP\n\nx\n\n## IV. BÀN LUẬN\n\n" + "\n\n".join(f"**{a}:**  \n{b}" for a, b in doan)
          + f"\n\n## V. KẾT LUẬN\n\n{ket_luan}\n")
    tk, bien_the = kb.get("ma_thiet_ke") or kb["thiet_ke"], (kb.get("bien_the") or {}).get("ma")
    kq = TB.doi_chieu_ban_thao(md, tk, True, bien_the)
    phan = {(c, x.ma): set(x.phan) for c, _ in kq["chuan"] for x in TB.danh_sach_muc_ban_thao(c, tk, bien_the) or []}
    return [f"{r.chuan} {r.ma}: {'; '.join(r.thieu)}" for r in kq["ket_qua"]
            if r.trang_thai == "thieu" and (x := phan.get((r.chuan, r.ma))) and x <= {"ban_luan", "ket_luan"}]


def test_moi_kich_ban_gia_lap_co_ban_luan_du_noi_dung():
    import gia_lap_bien_the_kho as KH  # noqa: PLC0415
    import gia_lap_chan_thuc as CT  # noqa: PLC0415
    import gia_lap_dinh_ky as GL  # noqa: PLC0415

    bo = {**GL.KICH_BAN, **KH.kich_ban_kho(), **CT.kich_ban_chan_thuc()}
    thieu = {ma: t for ma, kb in bo.items() if (t := _thieu_o_ban_luan(kb))}
    assert len(bo) >= 60 and thieu == {}
