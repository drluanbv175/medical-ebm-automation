# -*- coding: utf-8 -*-
"""Lỗi thấy khi đọc bài định tính, bài tổng quan gộp và bài chẩn đoán giả lập như một phản biện (24/12/2026), mọi cổng
vẫn cho qua.

Định tính: máy tự lấy câu trả lời đầu tiên của người tham gia làm trích lời minh hoạ; một bản gỡ băng chỉ được mang một
chủ đề; khoảng tin cậy Wilson cho mẫu chọn có chủ đích; «mã mở → mã trục» in cho mọi cách tiếp cận. Gộp: Phương pháp hứa
khoảng dự báo và phép kiểm Q mà Kết quả không có; Bàn luận nói «chưa phân nhóm» khi bảng phân nhóm nằm ngay phía trên;
hình của độ nhạy trùng phân tích chính vẽ lại. Chẩn đoán: khoảng tin cậy của AUC chứa 0,5 mà không câu nào nói; LR không
có khoảng tin cậy; gỡ khung bản nháp làm mất câu «Cần bác sĩ kiểm chứng» nên tự kiểm G7 chặn chính bản vừa dọn. Dữ liệu
tổng hợp, không mạng."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import ban_nop_g7 as BN  # noqa: E402
import bang_chung_dinh_tinh as BCD  # noqa: E402
import bieu_do_gop as GP  # noqa: E402
import g8_quality_gate as G8Q  # noqa: E402
import go_khung_ban_thao_g7 as GK  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import hon_hop as HH  # noqa: E402
import phan_tich_thiet_ke_dac_thu as PTD  # noqa: E402
import quet_dien_sai_kieu as QDSK  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402

MA = "zz-dinh-tinh-thu"


# ── định tính: nhiều chủ đề mỗi bản, độ thống nhất mã hoá ────────────────────────────────────────────────────────────
def test_mot_ban_go_bang_mang_nhieu_chu_de():
    hang = [{"cd": "Rào cản chi phí | Hỗ trợ gia đình"}, {"cd": "Rào cản chi phí | Rào cản chi phí"}, {"cd": ""},
            {"cd": "Hỗ trợ gia đình"}]
    kq = PTD.dinh_tinh(hang, "cd")
    assert kq["n_ban_go_bang"] == 3 and kq["so_chu_de"] == 2
    assert {c["chu_de"]: c["n"] for c in kq["chu_de"]} == {"Rào cản chi phí": 2, "Hỗ trợ gia đình": 2}


def test_kappa_tinh_tren_tung_quyet_dinh_gan_chu_de():
    hang = [{"a": "X | Y", "b": "X"}, {"a": "X", "b": "X"}, {"a": "Y", "b": "Y"}, {"a": "Y", "b": "X | Y"}]
    kq = PTD.dong_thuan_hai_nguoi(hang, "a", "b")
    # 4 bản × 2 chủ đề = 8 quyết định, 6 trùng; po = 0,75, pe = (5/8)² + (3/8)²
    assert (kq["don_vi"], kq["n_ban"], kq["n_cap"], kq["n_trung"]) == ("ban_x_chu_de", 4, 8, 6)
    pe = (5 / 8) ** 2 + (3 / 8) ** 2
    assert kq["kappa"] == pytest.approx((0.75 - pe) / (1 - pe), abs=1e-9)
    don = PTD.dong_thuan_hai_nguoi([{"a": "X", "b": "X"}, {"a": "Y", "b": "X"}, {"a": "Y", "b": "Y"}], "a", "b")
    assert "don_vi" not in don and don["n_cap"] == 3


def test_bang_chu_de_khong_co_khoang_tin_cay():
    kq = PTD.dinh_tinh([{"cd": "X | Y"}, {"cd": "X"}], "cd")
    khoi = "\n".join(G7._khoi_dac_thu_g6("dinh_tinh", kq, "G6_analysis_summary.json"))
    assert "| X | 2/2 |" in khoi and "| Y | 1/2 |" in khoi
    assert "CI" not in khoi and "Wilson" not in khoi and "không suy rộng thống kê" in khoi


def test_ma_nguoi_thu_hai_khong_vao_bang_dac_diem_nguoi_tham_gia():
    import pandas as pd

    df = pd.DataFrame({"cd1": ["X | Y", "X", "Y"], "cd2": ["X", "X", "Y"], "gioi": ["Nam", "Nữ", "Nam"]})
    bien = PTD._bien_bang1(df, "dinh_tinh", {"chu_de": "cd1"}, None)
    assert "gioi" in str(bien) and "cd2" not in str(bien)


# ── định tính: trích lời do nhóm mã hoá chọn ─────────────────────────────────────────────────────────────────────────
def _trich_loi(tmp_path: Path, dong: list, them: list = ()) -> tuple:
    ban = tmp_path / "transcripts"
    ban.mkdir(exist_ok=True)
    (ban / "P01.txt").write_text("Người phỏng vấn: Thưa bác, điều gì khó nhất khi uống thuốc?\n"
                                 "Người tham gia: Chào cháu, bác khoẻ.\nKhó nhất là tiền thuốc mỗi tháng.\n"
                                 + "".join(f"{x}.\n" for x in them),
                                 encoding="utf-8", newline="\n")
    tep = tmp_path / f"G6_TRICH_LOI_{MA}.csv"
    tep.write_text("transcript_id,chu_de,trich_loi\n" + "".join(f'{a},{b},"{c}"\n' for a, b, c in dong),
                   encoding="utf-8", newline="\n")
    return tep, ban


def test_trich_loi_phai_co_nguyen_van_o_loi_nguoi_tham_gia(tmp_path):
    tep, ban = _trich_loi(tmp_path, [("P01", "Chi phí", "Khó nhất là tiền thuốc mỗi tháng")])
    kq = BCD.doc_trich_loi(tep, ban)
    assert kq["loi"] == [] and kq["dong"] == [("Khó nhất là tiền thuốc mỗi tháng", "P01", "Chi phí")]
    for sai in ("Tôi thấy thuốc quá đắt với lương hưu",             # câu không có trong bản gỡ băng
                "Thưa bác, điều gì khó nhất khi uống thuốc?"):      # lời của người phỏng vấn
        tep, ban = _trich_loi(tmp_path, [("P01", "Chi phí", sai)])
        kq = BCD.doc_trich_loi(tep, ban)
        assert kq["dong"] == [] and "dòng 2" in kq["loi"][0] and "nguyên văn" in kq["loi"][0]


def test_ban_thao_khong_tu_chon_trich_loi(tmp_path):
    ban = _trich_loi(tmp_path, [("P01", "Chi phí", "Khó nhất là tiền thuốc mỗi tháng")])
    assert G7._trich_loi_g7(*ban, [("Chi phí", 3)])["trich"][0][1] == "P01"
    thieu = G7._trich_loi_g7(*ban, [("Chi phí", 3), ("Hay quên", 2)])  # chủ đề chưa có lời minh hoạ phải nói ra
    assert thieu["thieu_trich"] == ["Hay quên"] and len(thieu["trich"]) == 1
    la = G7._trich_loi_g7(*ban, [("Chủ đề khác", 3)])
    assert "trich" not in la and "không có trong kết quả phân tích" in la["loi_trich"]
    assert "chưa có tệp" in G7._trich_loi_g7(tmp_path / "khong_co.csv", ban[1], [("Chi phí", 3)])["loi_trich"]


def test_moi_chu_de_deu_co_trich_loi_trong_bai(tmp_path):
    loi = ["Khó nhất là tiền thuốc mỗi tháng", "Có hôm tôi đi xa nên quên mang thuốc", "Con gái tôi nhắc uống mỗi tối"]
    ten = ["Chi phí", "Hay quên", "Gia đình nhắc"]
    ban = _trich_loi(tmp_path, [("P01", t, x) for t, x in zip(ten, loi)], loi)
    kq = G7._trich_loi_g7(*ban, [(t, 3) for t in ten])
    assert [x[2] for x in kq["trich"]] == ten and kq["thieu_trich"] == []


@pytest.mark.parametrize("cau, ra", [
    ("câu hỏi gợi mở (Phụ lục C), đã thử trước", "câu hỏi gợi mở (Phụ lục C của đề cương), đã thử trước"),
    ("cây mã trình bày ở phụ lục; chủ đề", "cây mã trình bày ở phụ lục của đề cương; chủ đề"),
    ("Phụ lục 2 của đề cương", "Phụ lục 2 của đề cương"), ("theo phụ lục hợp đồng", "theo phụ lục hợp đồng")])
def test_phu_luc_cua_de_cuong_noi_ro_khi_chep_sang_bai(cau, ra):
    assert G7._phu_luc_de_cuong_g7(cau) == ra


def test_moi_phu_luc_nhac_o_phuong_phap_la_cua_de_cuong():
    """Tổng quan phạm vi: biểu mẫu trích dữ liệu khai ở G1 dẫn «ở Phụ lục D»; bài không có phụ lục đó (24/12/2026)."""
    khuon = ("## I. GIỚI THIỆU\n\nX.\n\n## II. PHƯƠNG PHÁP\n\nmã từng biến ở {pp}; theo Phụ lục II Nghị định 13.\n\n"
             "## III. KẾT QUẢ\n\nXem Phụ lục A.\n\n## IV. BÀN LUẬN\n\nX.\n")
    van = G7._phu_luc_phuong_phap_g7(khuon.format(pp="Phụ lục D"))
    assert van == khuon.format(pp="Phụ lục D của đề cương")   # phần khác và phụ lục văn bản luật giữ nguyên
    assert not [x for x in QDSK.quet(van) if "Phụ lục D" in x] and [x for x in QDSK.quet(van) if "Phụ lục A" in x]


def test_ban_thao_sinh_ra_di_qua_buoc_ghi_ro_phu_luc():
    import inspect
    assert inspect.getsource(G7.generate_manuscript).rstrip().endswith(
        'return _phu_luc_phuong_phap_g7("\\n".join(lines))')


_BL = "Độ thống nhất mã hoá giữa hai người (G6): kappa Cohen = {k}; 60/80 quyết định trùng nhau\n\n## IV. BÀN LUẬN\n\n"


@pytest.mark.parametrize("k, tieu_de, han_che, bao", [
    ("0,451", "**Hạn chế:**", "Một cơ sở, không suy rộng thống kê.", True),
    ("0,451", "**§5 Hạn chế (Limitations):**", "Một cơ sở, không suy rộng thống kê.", True),
    ("0,451", "**Hạn chế:**", "Hai người mã hoá chưa thống nhất ở một phần quyết định.", False),
    ("0,612", "**Hạn chế:**", "Một cơ sở, không suy rộng thống kê.", False),
    ("0,451", "**Hạn chế:**", "[CẦN — nêu hạn chế]", False)])
def test_kappa_thap_phai_duoc_ban_o_han_che(k, tieu_de, han_che, bao):
    van = _BL.format(k=k) + f"{tieu_de}\n{han_che}\n\n**Ý nghĩa lâm sàng:**\nĐồng thuận với người bệnh.\n"
    assert bool([x for x in QDSK.quet(van) if "McHugh" in x]) is bao


@pytest.mark.parametrize("cau, bao", [
    ("Bộ câu hỏi ở Phụ lục C.", True), ("Bộ câu hỏi ở Phụ lục C của đề cương.", False),
    ("Bảng kiểm ở phụ lục.", False), ("Bảng kiểm ở Phụ lục A.", False), ("Theo Phụ lục I Thông tư 43.", False)])
def test_bai_khong_dan_phu_luc_khong_co(cau, bao):
    van = f"{cau}\n\n## IV. BÀN LUẬN\n\nĐoạn văn.\n\n## PHỤ LỤC A. BẢNG KIỂM\n\nĐoạn văn.\n"
    assert bool([x for x in QDSK.quet(van) if "không có phụ lục đó" in x]) is bao
    assert not [x for x in QDSK.quet(cau) if "phụ lục" in x]                 # văn bản không phải bản thảo


def test_bang_dac_diem_mot_nhom_bo_cot_p_trong():
    dau = ["**Đặc điểm nền:**", "Số người theo nhóm: Toàn bộ: 20", "",
           "| Biến | Nhóm `Toàn bộ` (N=20) | p / kiểm định |", "|---|---|---|",
           "| `tuoi` | 60,8 ± 13,9 | — |", "", "Câu sau."]
    ra = BN._bang_mot_nhom(dau)
    assert ra == ["**Đặc điểm nền:**", "", "| Biến | Toàn bộ (N = 20) |", "|---|---|", "| `tuoi` | 60,8 ± 13,9 |", "",
                  "Câu sau."]
    co_p = [d.replace("| — |", "| 0,03 |") for d in dau]
    assert BN._bang_mot_nhom(co_p) == co_p


def test_bai_dinh_tinh_khong_co_bang_uoc_luong():
    dong = ["**Kết cục chính:**", "a", "**Phân nhóm tiền định (đa dạng mẫu):**", "| Chủ đề | n |", "|---|---|",
            "| X | 3/6 |"]
    bang = ["| Kết cục | Ước lượng điểm | KTC 95% |", "|---|---|---|", "| X | 0,40 | — |"]
    chinh, phu = BN._rut_ket_qua(dong, bang, True)
    van = "\n".join(chinh)
    assert "Ước lượng" not in van and "thăm dò" not in van and "So sánh mô tả giữa các nhóm" in van
    assert "| X | 3/6 |" in phu
    assert "Ước lượng" in "\n".join(BN._rut_ket_qua(dong, bang)[0])


def test_kappa_khong_ve_lai_hinh_chu_de(tmp_path):
    pt = {"id": "dn1", "vai": "do_nhay", "tham_so": {"loai_dac_thu": "dinh_tinh", "chu_de": "a", "chu_de_nguoi_2": "b"}}
    assert HG.hinh_cua_phan_tich("S", pt, tmp_path, None) == [] and not list(tmp_path.iterdir())


@pytest.mark.parametrize("tho, ra", [
    ("Credibility: kiểm lại; Transferability: mô tả dày", "tính đáng tin (credibility): kiểm lại; tính chuyển giao "
                                                         "(transferability): mô tả dày"),
    ("Dependability: nhật ký; Confirmability: hai người", "tính nhất quán (dependability): nhật ký; tính xác nhận "
                                                         "(confirmability): hai người"),
    ("Nhật ký mã hoá: đã thực hiện, 4/4 mục ghi đủ nội dung", "Nhật ký mã hoá: đã thực hiện, nhật ký có 4 mục"),
    ("Nhật ký mã hoá: đã thực hiện, 3/4 mục ghi đủ nội dung", "Nhật ký mã hoá: đã thực hiện, 3/4 mục ghi đủ nội dung")])
def test_chu_cua_may_thanh_chu_cua_bai(tho, ra):
    assert BN._chuan_thuat_ngu(tho, "qualitative") == ra


# ── định tính: quy trình phân tích theo đúng cách tiếp cận ───────────────────────────────────────────────────────────
@pytest.mark.parametrize("cach, co, khong", [
    ("Lý thuyết nền (grounded theory)", "mã trục", "chủ đề phản tư"),
    ("Phân tích chủ đề phản tư", "rà soát → đặt tên chủ đề", "mã trục"),
    ("Hiện tượng học mô tả", "đơn vị ý nghĩa", "mã trục"),
    ("Phân tích khung", "lập ma trận", "mã trục"),
    ("Phân tích chủ đề", "Phân tích chủ đề (thematic analysis)", "mã trục"),
])
def test_quy_trinh_phan_tich_theo_cach_tiep_can(cach, co, khong):
    cau = HH.phuong_phap_dinh_tinh(cach)
    assert co in cau and khong not in cau


def test_sap_phan_tu_khong_doi_do_thong_nhat_nguoi_ma():
    assert HH.la_phan_tu("Phân tích chủ đề phản tư (Braun và Clarke)") and not HH.la_phan_tu("Phân tích chủ đề")
    def sap(cach: str) -> str:
        return G4.generate("S", "Chủ đề", "qualitative", "Nghiên cứu định tính", "SRQR", 20, None, None, None, None,
                           "2026-12-24", khung={"tiep_can": cach})

    phan_tu, thuong = sap("Phân tích chủ đề phản tư"), sap("Phân tích chủ đề")
    assert "KHÔNG ÁP DỤNG — phân tích chủ đề phản tư" in phan_tu and "Cohen's kappa hoặc" not in phan_tu
    assert "Cohen's kappa hoặc thảo luận đồng thuận" in thuong and "mã trục" not in thuong


@pytest.mark.parametrize("cach, kem", [("Phỏng vấn sâu bán cấu trúc", " và COREQ 2007"),
                                       ("Thảo luận nhóm tiêu điểm", " và COREQ 2007"), ("Quan sát tham dự", ""),
                                       ("", "")])
def test_coreq_chi_di_kem_khi_co_phong_van(cach, kem):
    assert G7.chuan_kem_dinh_tinh_g7({"gate_params": {"G1": {"data_collection_method": cach}}}) == kem


# ── gộp: khoảng dự báo, phép kiểm Q ──────────────────────────────────────────────────────────────────────────────────
_NC = [("A", 0.70, 0.12), ("B", 0.85, 0.15), ("C", 0.55, 0.20), ("D", 0.95, 0.10), ("E", 0.62, 0.18)]


def _tung(ds=_NC) -> list:
    return [{"nghien_cuu": t, "log_rr": math.log(rr), "var": se * se, "rr": rr} for t, rr, se in ds]


def test_khoang_du_bao_va_p_cua_q_khop_cong_cu_ve_hinh():
    kq = PTD._gop_dl(_tung())
    doc_lap = GP.gop([math.log(rr) for _t, rr, _s in _NC], [s * s for _t, _r, s in _NC], "DL")
    duoi, tren = kq["khoang_du_bao_95"]
    assert duoi < kq["ci_95"][0] < kq["ci_95"][1] < tren
    assert (duoi, tren) == pytest.approx(tuple(math.exp(x) for x in doc_lap["khoang_du_bao"]), rel=1e-9)
    assert kq["p_q"] == pytest.approx(doc_lap["p_Q"], rel=1e-9) and 0 < kq["p_q"] < 1


def test_hai_nghien_cuu_thi_khong_co_khoang_du_bao():
    kq = PTD._gop_dl(_tung(_NC[:2]))
    assert kq["khoang_du_bao_95"] is None and kq["p_q"] is not None


def _khoi_gop() -> tuple:
    kq = PTD._gop_dl(_tung()) | {"tung_nghien_cuu": [], "cach_gop": None}
    return "\n".join(G7._khoi_dac_thu_g6("gop", kq, "G6_analysis_summary.json")), json.dumps(kq, ensure_ascii=False)


def test_ban_thao_in_khoang_du_bao_ma_khong_bi_tu_kiem_bo_ca_khoi():
    khoi, nguon = _khoi_gop()
    assert "Khoảng dự báo 95% cho RR của một nghiên cứu mới" in khoi and ", p = " in khoi
    assert G7.kiem_so_trich_g6(khoi, nguon) == []
    assert G7.kiem_so_trich_g6(khoi + "\nKhoảng dự báo 90%", nguon) == ["90"]  # số lạ vẫn lộ


def test_cau_phuong_phap_phan_nhom_cua_bai_gop():
    hd = {"noi_dung": {"muc": {"7": {"dong": ["- **Phân nhóm định trước:** Loại thuốc — ghi trước khi xem dữ liệu"]}}}}
    cau = SPN.cau_phuong_phap(hd, False, True)
    assert "theo loại thuốc" in cau and "Q giữa nhóm" in cau and "không kiểm định tương tác" not in cau
    assert "Q giữa nhóm" not in SPN.cau_phuong_phap(hd, False)


# ── gộp: bài tự mâu thuẫn (Q6) ───────────────────────────────────────────────────────────────────────────────────────
_PN = ("Gộp riêng trong từng phân nhóm theo `loai_thuoc`\n\n"
       "Khác biệt giữa các phân nhóm: Q = 3,10, df = 1, p = 0,078\n\n")


@pytest.mark.parametrize("van, dinh", [
    (_PN + "Hạn chế: nghiên cứu chưa phân nhóm theo loại thuốc.", "phân nhóm"),
    (_PN + "Hạn chế: chúng tôi không kiểm định tương tác.", "phân nhóm"),
    ("Kiểm định Egger: hệ số bất đối xứng = 0,41, p = 0,60.\n\nBài này chưa đánh giá sai lệch công bố.",
     "sai lệch công bố"),
    ("| Kết cục | Mức chắc chắn (GRADE) |\n|---|---|\n| Tử vong | Trung bình |\n\nHướng tiếp: đánh giá mức chắc chắn "
     "theo GRADE.", "GRADE"),
])
def test_noi_chua_lam_viec_bai_da_bao_cao(van, dinh):
    loi = [x for x in QDSK.quet(van) if x.startswith("Q6")]
    assert len(loi) == 1 and dinh in loi[0]


@pytest.mark.parametrize("van", [
    _PN + "Hạn chế: nghiên cứu chưa phân nhóm theo liều dùng.",                       # biến khác: hạn chế thật
    "Hạn chế: nghiên cứu chưa phân nhóm theo loại thuốc.",                             # bài không có phân nhóm
    "Bài này chưa đánh giá sai lệch công bố.",
    "Hướng tiếp: đánh giá mức chắc chắn theo GRADE.",
    # bài tổng quan ô: đánh giá LẠI khi có tổng quan mới là kế hoạch cập nhật, không phải việc chưa làm
    ("| Kết cục | Mức chắc chắn (GRADE) |\n|---|---|\n| Tử vong | Trung bình |\n\nHướng tiếp: cập nhật khi có "
     "tổng quan mới và đánh giá lại mức chắc chắn GRADE cho từng kết cục."),
])
def test_han_che_that_khong_bi_bao_nham(van):
    assert not [x for x in QDSK.quet(van) if x.startswith("Q6")]


def test_he_so_mo_hinh_in_du_chu_so_co_nghia():
    assert not QDSK.quet("*Hệ số hồi quy đầy đủ của mô hình:* NT-proBNP 0,0003305; tuổi 0,0412.")
    assert QDSK.quet("*Hệ số hồi quy đầy đủ của mô hình:* NT-proBNP 0,000330512.")   # quá bốn chữ số có nghĩa
    assert QDSK.quet("Tuổi trung bình 62,412345 năm.")


# ── gộp: hình của độ nhạy trùng phân tích chính ──────────────────────────────────────────────────────────────────────
def test_do_nhay_trung_phan_tich_chinh_khong_ve_lai_hinh(tmp_path):
    kq = {"loai_dac_thu": "gop", "n_total": 5, "dac_thu": {"rr_gop_ngau_nhien": 0.75, "ci_95": [0.6, 0.9], "k": 5}}
    khac = json.loads(json.dumps(kq))
    khac["dac_thu"] |= {"rr_gop_ngau_nhien": 0.71, "k": 4}
    for ten, nd in (("G6", kq), ("G6_dn1", kq), ("G6_dn2", khac)):
        (tmp_path / f"{ten}_analysis_summary.json").write_text(json.dumps(nd), encoding="utf-8", newline="\n")
    cm = {"phan_tich": [{"id": f"dn{i}", "vai": "do_nhay", "trang_thai": "DA_CHAY", "gate": f"G6_dn{i}"}
                        for i in (1, 2)]}
    assert G7._do_nhay_trung_chinh_g7(tmp_path, cm) == {"dn1"}


# ── chẩn đoán ────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_ktc_ty_so_kha_di_theo_simel_va_o_bang_khong():
    duoi, tren = PTD._ktc_ty_so_kha_di(40, 50, 10, 100)
    se = math.sqrt(1 / 40 - 1 / 50 + 1 / 10 - 1 / 100)
    assert (duoi, tren) == pytest.approx((8 * math.exp(-1.959963984540054 * se), 8 * math.exp(1.959963984540054 * se)))
    assert PTD._ktc_ty_so_kha_di(40, 50, 0, 100) is None


@pytest.mark.parametrize("ci, co", [([0.43, 0.77], True), ([0.5, 0.8], True), ([0.61, 0.85], False), (None, False)])
def test_auc_chua_muc_ngau_nhien_phai_noi_ro(ci, co):
    khoi = "\n".join(G7._khoi_dac_thu_g6("chan_doan", {"auc": {"auc": 0.65, "ci_95": ci}}, "G6_analysis_summary.json"))
    assert (G7.CAU_AUC_NGAU_NHIEN in khoi) is co


@pytest.mark.parametrize("nhan, ra", [
    ("Chỉ số FIB-4 (XÉT NGHIỆM CẦN ĐÁNH GIÁ)", "Chỉ số FIB-4"), ("Tuổi (năm; máy tự tính)", "Tuổi (năm)"),
    ("Huyết áp tâm thu (mmHg)", "Huyết áp tâm thu (mmHg)"), ("LDL-C (máy tự tính)", "LDL-C"), (None, "")])
def test_nhan_bien_bo_ghi_chu_cho_nguoi_nhap_lieu(nhan, ra):
    assert HG.bo_nhan_vai(nhan) == ra


@pytest.mark.parametrize("benh_dich, o", [("Xơ hoá gan tiến triển", "*Bệnh đích:* Xơ hoá gan tiến triển.  "),
                                          ("", "*Bệnh đích:* [CẦN")])
def test_benh_dich_neu_mot_lan_o_muc_xet_nghiem(tmp_path, benh_dich, o):
    """Ô «Định nghĩa bệnh đích» ở §4 hỏi lại điều G1 đã chốt và được điền bằng định nghĩa của kết cục chính (AUC)."""
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {
        "intervention_or_exposure": "Chỉ số FIB-4", "reference_standard": "Đo đàn hồi gan ≥ 10 kPa",
        "target_condition": benh_dich}}}, ensure_ascii=False), encoding="utf-8", newline="\n")
    muc_3c = G7._khoi_chan_doan_du_bao_g7(tmp_path, "diagnostic")
    muc_4 = G7.khung_theo_thiet_ke_g7("diagnostic", [], {})["muc_ket_cuc"]("(SAP §2)", "- AUC của FIB-4", "")
    assert [d for d in muc_3c + muc_4 if "ệnh đích" in d] == [d for d in muc_3c if d.startswith(o)] != []
    assert not any("Định nghĩa biến cố" in d for d in muc_4)


# ── bản nộp: gỡ khung, khai báo AI ───────────────────────────────────────────────────────────────────────────────────
_NHAP = ("# A8 — BẢN THẢO IMRAD SKELETON (DRAFT — CHỜ KẾT QUẢ THẬT)\n\n> ⚠️ **DRAFT**  \n> • Cần bác sĩ kiểm "
         "chứng toàn bộ nội dung.  \n\n## III. KẾT QUẢ\n\nAUC 0,65.\n\n"
         "*[BẢN NHÁP TỰ ĐỘNG — DRAFT G7] Cần bác sĩ kiểm chứng.*\n")


def test_go_khung_giu_mot_cau_can_bac_si_kiem_chung():
    moi, bo = GK.go_khung(_NHAP, "Độ chính xác của một xét nghiệm")
    assert bo >= 3 and moi.count("Cần bác sĩ kiểm chứng") == 1 and moi.endswith("\nCần bác sĩ kiểm chứng.\n")
    assert GK.go_khung(moi) == (moi, 0)  # chạy lại không thêm gì
    assert not [x for x in G8Q.manuscript_residues(moi) if "kiểm chứng" in x]


def test_dong_kiem_chung_khong_vao_tep_word_gui_tap_chi():
    assert BN._DONG_MAY.match("Cần bác sĩ kiểm chứng.")


def test_khai_bao_ai_trong_ban_thao_duoc_g8_nhan():
    nguon = Path(G7.__file__).read_text(encoding="utf-8")
    dong = [d for d in nguon.splitlines() if "EBM Copilot (nền Claude, Anthropic)" in d]
    assert len(dong) == 1 and any(t in dong[0] for t in G8Q._AI_DISCLOSURE_TOKENS)
    khai = {"ai_use_declared": True, "ai_tools": "EBM Copilot", "ai_purpose": "dựng khung bản thảo",
            "ai_declared_in_cover_letter": True}
    assert G8Q.ai_disclosure_issues("x" * 3100 + "\n" + dong[0], khai) == []
