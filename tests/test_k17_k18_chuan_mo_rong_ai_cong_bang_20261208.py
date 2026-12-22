"""K17/K18 — phần mở rộng chuẩn báo cáo theo CẤU PHẦN của đề tài (08/12/2026).

Bác sĩ giao «Chuẩn mở rộng AI/công bằng cho K17/K18 (fail-closed)» sau khi đối chiếu EQUATOR cho G7: chuẩn lõi hiện
hành, nhưng K17/K18 chưa biết bốn phần mở rộng — STARD-AI 2025 (xét nghiệm đánh giá dùng AI), SPIRIT-AI/CONSORT-AI
2020 (can thiệp chứa AI), TRIPOD-LLM 2025 (mô hình ngôn ngữ lớn), STROBE-Equity 2025 (công bằng sức khoẻ là trọng tâm
của nghiên cứu quan sát). Mỗi test khoá một hành vi:

  · kích hoạt đúng: thuật ngữ kỹ thuật (trí tuệ nhân tạo, học sâu, deep learning, mô hình ngôn ngữ lớn) đủ để nhận;
    chữ viết tắt (AI, LLM, ChatGPT) chỉ nhận khi CÙNG CÂU có ngữ cảnh đối tượng nghiên cứu (mô hình, thuật toán, can
    thiệp, xét nghiệm, độ chính xác, câu trả lời…); công bằng chỉ nhận khi là MỤC TIÊU;
  · đúng thiết kế: STARD-AI chỉ cho diagnostic, SPIRIT-AI chỉ cho rct, STROBE-Equity chỉ cho họ quan sát, TRIPOD-LLM mọi
    thiết kế;
  · KHÔNG bắt nhầm: phủ định/giả định, khai báo công cụ hỗ trợ soạn thảo (ICMJE), quản trị đầu ra AI của hệ («AI đề
    xuất», «công cụ AI», «đầu ra AI»), «TRIPOD+AI», «Hội đồng Khoa học máy», hàng bảng trích dẫn (PMID/DOI), chữ «ai»
    tiếng Việt, câu ở Đặt vấn đề/Bàn luận — đúng các câu từng gặp trong văn bản thật của C1a và BTM;
  · FAIL-CLOSED: chuẩn mở rộng tính như chuẩn CƠ SỞ (lý do bắt đầu «thiết kế …») ⇒ chưa có tiêu chí theo mục thì
    `loi_k17` báo «CHƯA ĐO ĐƯỢC» (chặn), không rơi xuống cảnh báo; K18 đổi SPIRIT-AI → CONSORT-AI cho bài báo, bài báo
    giao thức giữ SPIRIT-AI;
  · nguồn: mỗi chuẩn có PMID/DOI đã tra PubMed (08/12/2026);
  · văn bản THẬT của hai đề tài (tệp được theo dõi trong git) không kích hoạt phần mở rộng nào dưới MỌI mã thiết kế,
    trừ STROBE-EPIC 2026 (nối 22/12/2026) với đề cương BTM ở thiết kế cắt ngang: mục tiêu là tỷ lệ bệnh thận mạn.

Văn bản mẫu là câu do hệ viết (không phải dữ liệu thật, không có thông tin người bệnh).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

MO_RONG = ("STARD-AI 2025", "SPIRIT-AI 2020", "TRIPOD-LLM 2025", "STROBE-Equity 2025")


def _dc(van: str, *, dat_van_de: str = "Bối cảnh chung của vấn đề.", muc_tieu: str = "",
        ban_luan: str = "") -> str:
    """Đề cương tối thiểu: câu cần xét nằm ở Phương pháp (hoặc Mục tiêu/Đặt vấn đề/Bàn luận khi truyền)."""
    phan = ["# ĐỀ CƯƠNG", "## ĐẶT VẤN ĐỀ", dat_van_de]
    if muc_tieu:
        phan += ["## MỤC TIÊU NGHIÊN CỨU", muc_tieu]
    phan += ["## ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU", van]
    if ban_luan:
        phan += ["## BÀN LUẬN", ban_luan]
    return "\n\n".join(phan) + "\n"


def _chuan(thiet_ke: str, md: str) -> set:
    return {c for c, _ in K.chuan_ap_dung(thiet_ke, md)}


# ───────────────────────────── kích hoạt đúng ─────────────────────────────
@pytest.mark.parametrize("thiet_ke,van,chuan", [
    ("diagnostic", "Xét nghiệm đánh giá là thuật toán học sâu đọc ảnh đáy mắt.", "STARD-AI 2025"),
    ("diagnostic", "Mô hình AI phát hiện bệnh võng mạc đái tháo đường trên ảnh chụp.", "STARD-AI 2025"),
    ("diagnostic", "Index test: a deep learning algorithm reading chest radiographs.", "STARD-AI 2025"),
    ("diagnostic", "Mạng nơ-ron tích chập phân loại tổn thương da.", "STARD-AI 2025"),
    ("rct", "Can thiệp: hệ thống hỗ trợ quyết định dựa trên trí tuệ nhân tạo.", "SPIRIT-AI 2020"),
    ("rct", "Nhóm can thiệp dùng phần mềm AI nhắc chỉnh liều insulin.", "SPIRIT-AI 2020"),
    ("cross_sectional", "Đánh giá độ chính xác câu trả lời của ChatGPT-4 với câu hỏi của bệnh nhân.",
     "TRIPOD-LLM 2025"),
    ("rct", "Can thiệp là trợ lý tư vấn dựa trên mô hình ngôn ngữ lớn.", "TRIPOD-LLM 2025"),
    ("cohort", "Lời nhắc chuẩn hoá cho LLM trích xuất chẩn đoán từ bệnh án.", "TRIPOD-LLM 2025"),
    ("diagnostic", "A large language model answers triage questions.", "TRIPOD-LLM 2025"),
])
def test_kich_hoat_cau_phan_ai_llm(thiet_ke: str, van: str, chuan: str) -> None:
    assert chuan in _chuan(thiet_ke, _dc(van))


@pytest.mark.parametrize("thiet_ke,md", [
    ("cross_sectional", _dc("Cắt ngang.", muc_tieu="Mô tả chênh lệch về tiếp cận chăm sóc theo thu nhập.")),
    ("cohort", _dc("Cohort.", muc_tieu="Objective: to quantify health inequities in diabetes outcomes.")),
    ("cohort", _dc("Cohort.", muc_tieu="Objective: outcomes across PROGRESS-Plus factors.")),
    ("case_control", _dc("Nghiên cứu nhằm đánh giá bất bình đẳng trong chăm sóc giữa nông thôn và thành thị.")),
])
def test_kich_hoat_cong_bang_khi_la_muc_tieu(thiet_ke: str, md: str) -> None:
    assert "STROBE-Equity 2025" in _chuan(thiet_ke, md)


# ───────────────────────────── đúng thiết kế ─────────────────────────────
def test_chuan_mo_rong_chi_ap_cho_dung_thiet_ke() -> None:
    ai = _dc("Mô hình AI phát hiện bệnh võng mạc trên ảnh chụp.")
    assert "STARD-AI 2025" not in _chuan("cross_sectional", ai)
    assert "SPIRIT-AI 2020" not in _chuan("diagnostic", ai)
    cb = _dc("Cắt ngang.", muc_tieu="Mô tả chênh lệch về tiếp cận chăm sóc theo thu nhập.")
    assert "STROBE-Equity 2025" not in _chuan("rct", cb)
    assert "STROBE-Equity 2025" not in _chuan("diagnostic", cb)


def test_khong_trung_ten_chuan() -> None:
    md = _dc("Can thiệp là phần mềm trí tuệ nhân tạo dựa trên mô hình ngôn ngữ lớn.",
             muc_tieu="Mô tả chênh lệch về tiếp cận chăm sóc.")
    for tk in K.CHUAN_CO_SO:
        ten = [c for c, _ in K.chuan_ap_dung(tk, md)]
        assert len(ten) == len(set(ten)), tk


# ───────────────────────────── không bắt nhầm ─────────────────────────────
@pytest.mark.parametrize("thiet_ke,van", [
    ("diagnostic", "Nghiên cứu không sử dụng trí tuệ nhân tạo."),
    ("diagnostic", "Có thể dùng thuật toán học máy nếu cần."),
    ("rct", "Bản thảo được biên tập ngôn ngữ bằng ChatGPT; khai báo theo ICMJE."),
    ("diagnostic", "Báo cáo theo STARD 2015; mô hình tiên lượng theo TRIPOD+AI."),
    ("diagnostic", "Căn cứ: Biên bản Hội đồng Khoa học máy vòng 4."),
    ("diagnostic", "| 41950426 | Large-scale AI analysis reveals missed testing | Cohort | xét nghiệm |"),
    ("diagnostic", "Xem doi:10.1000/abc123 về mô hình AI phát hiện rung nhĩ."),
    ("diagnostic", "Nguồn 10.1000/abc123: mô hình AI phát hiện rung nhĩ."),
    ("diagnostic", "PMID 12345678: mô hình AI phát hiện rung nhĩ."),
    ("cohort", "Nhóm nghiên cứu tham dự hội thảo về ChatGPT tại bệnh viện."),
    ("diagnostic", "Thuật toán trí tuệ nhân tạo dùng làm xét nghiệm đánh giá: ………"),
    ("diagnostic", "Hỏi ai là người đọc kết quả xét nghiệm."),
    ("diagnostic", "Phân quyền: AI truy cập eHospital được ghi nhật ký."),
    ("diagnostic", "Câu khai dùng trí tuệ nhân tạo bỏ chữ «bản nháp»."),
    ("rct", "E. SỬ DỤNG CÔNG CỤ AI TRONG NGHIÊN CỨU: hệ thống được giám sát."),
    ("rct", "Người kiểm tra đầu ra AI xác nhận trước khi trình hệ thống ký."),
    ("diagnostic", "| AI đề xuất | Gắn nhãn dự thảo, phân loại cần xác nhận |"),
    ("rct", "Nhóm can thiệp nhận tư vấn trực tiếp; AI không tham gia."),
])
def test_khong_bat_nham(thiet_ke: str, van: str) -> None:
    assert not (_chuan(thiet_ke, _dc(van)) & set(MO_RONG)), van


@pytest.mark.parametrize("md", [
    _dc("Cắt ngang.", dat_van_de="Bất bình đẳng về sức khỏe là vấn đề lớn của y tế cơ sở."),
    _dc("Cắt ngang.", ban_luan="Kết quả sẽ được bàn luận theo hướng công bằng sức khoẻ."),
    _dc("Cắt ngang mô tả sự hài lòng; ghi nhận chênh lệch về chăm sóc nếu cần."),
])
def test_cong_bang_ngoai_muc_tieu_khong_kich_hoat(md: str) -> None:
    assert "STROBE-Equity 2025" not in _chuan("cross_sectional", md)


def test_ai_chi_o_dat_van_de_hoac_ban_luan_khong_kich_hoat() -> None:
    md = _dc("Thiết kế chẩn đoán so với tiêu chuẩn tham chiếu.",
             dat_van_de="Trí tuệ nhân tạo đang thay đổi chẩn đoán hình ảnh.",
             ban_luan="Nghiên cứu sau có thể đánh giá mô hình học sâu.")
    assert "STARD-AI 2025" not in _chuan("diagnostic", md)


# ───────────────────────────── fail-closed ─────────────────────────────
@pytest.mark.parametrize("thiet_ke,md,chuan", [
    ("diagnostic", _dc("Xét nghiệm đánh giá là thuật toán học sâu đọc ảnh đáy mắt."), "STARD-AI 2025"),
    ("rct", _dc("Can thiệp: hệ thống hỗ trợ quyết định dựa trên trí tuệ nhân tạo."), "SPIRIT-AI 2020"),
    ("cross_sectional", _dc("Đánh giá độ chính xác câu trả lời của ChatGPT-4 với câu hỏi bệnh nhân."),
     "TRIPOD-LLM 2025"),
    ("cohort", _dc("Cohort.", muc_tieu="Mô tả chênh lệch về tiếp cận chăm sóc theo thu nhập."), "STROBE-Equity 2025"),
])
def test_chua_co_tieu_chi_thi_k17_chan(thiet_ke: str, md: str, chuan: str) -> None:
    kq = K.doi_chieu(md, thiet_ke)
    ly = dict(kq["chuan"])[chuan]
    assert ly.startswith(f"thiết kế {thiet_ke}"), ly
    assert chuan in K.chuan_co_so_chua_do(kq)
    loi = [x for x in K.loi_k17(md, thiet_ke) if x.startswith(f"K17 {chuan} CHƯA ĐO ĐƯỢC")]
    assert loi and "KHÔNG ĐO ĐƯỢC" in loi[0] and "PMID" in loi[0]
    assert not [x for x in K.canh_bao_k17(md, thiet_ke) if chuan in x]


def _bai_bao(phuong_phap: str, gioi_thieu: str = "Bối cảnh.") -> str:
    return (f"# Bài\n\n## I. GIỚI THIỆU\n\n{gioi_thieu}\n\n## II. PHƯƠNG PHÁP\n\n{phuong_phap}\n\n"
            "## III. KẾT QUẢ\n\nKết quả.\n")


def test_k18_bai_bao_dung_consort_ai_va_chua_do() -> None:
    md = _bai_bao("Can thiệp: hệ thống hỗ trợ quyết định dựa trên trí tuệ nhân tạo.")
    kq = TB.doi_chieu_ban_thao(md, "rct", co_so_lieu=True)
    ten = {c for c, _ in kq["chuan"]}
    assert "CONSORT-AI 2020" in ten and "SPIRIT-AI 2020" not in ten
    chua = dict(kq["chua_do"])
    assert "CONSORT-AI 2020" in chua and "KHÔNG ĐO ĐƯỢC" in chua["CONSORT-AI 2020"]


def test_k18_ai_chi_o_gioi_thieu_khong_kich_hoat() -> None:
    md = _bai_bao("Thử nghiệm ngẫu nhiên song song.", gioi_thieu="Trí tuệ nhân tạo đang được dùng rộng rãi.")
    ten = {c for c, _ in TB.doi_chieu_ban_thao(md, "rct", co_so_lieu=True)["chuan"]}
    assert not ten & {"CONSORT-AI 2020", "SPIRIT-AI 2020"}


def test_k18_bai_bao_giao_thuc_giu_spirit_ai() -> None:
    md = _bai_bao("Can thiệp: hệ thống hỗ trợ quyết định dựa trên trí tuệ nhân tạo.")
    ten = {c for c, _ in TB.doi_chieu_giao_thuc(md, "rct")["chuan"]}
    assert "SPIRIT-AI 2020" in ten and "CONSORT-AI 2020" not in ten


# ───────────────────────────── nguồn ─────────────────────────────
@pytest.mark.parametrize("chuan,pmid", [
    ("STARD-AI 2025", "40954311"), ("SPIRIT-AI 2020", "32908284"), ("CONSORT-AI 2020", "32908283"),
    ("TRIPOD-LLM 2025", "39779929"), ("STROBE-Equity 2025", "40903054"),
])
def test_moi_chuan_co_nguon_da_tra(chuan: str, pmid: str) -> None:
    assert f"PMID {pmid}" in TC.CHUAN_CHUA_CO_NGUON[chuan]
    assert "KHÔNG ĐO ĐƯỢC" in TC.CHUAN_CHUA_CO_NGUON[chuan]
    assert f"PMID {pmid}" in TC.NGUON_CHUAN_THEM[chuan] and "doi:10." in TC.NGUON_CHUAN_THEM[chuan]
    if chuan != "CONSORT-AI 2020":
        assert f"PMID {pmid}" in K.NGUON_CHUAN[chuan]
    assert TB.CHUAN_BAN_THAO["SPIRIT-AI 2020"] == "CONSORT-AI 2020"


# ───────────────────────────── văn bản thật ─────────────────────────────
_THAT = (
    "exports/hai-long-benh-nhan-C1a-BVQY175/DE_CUONG_NOP_HOI_DONG_hai-long-benh-nhan-C1a-BVQY175.md",
    "exports/hai-long-benh-nhan-C1a-BVQY175/Bai-bao-giao-thuc_Hai-long-C1a_BVQY175.md",
    "exports/btm-dtd2-ngoai-tru-BVQY175/DE_CUONG_NOP_HOI_DONG_btm-dtd2-ngoai-tru-BVQY175.md",
)


@pytest.mark.parametrize("tep", _THAT)
def test_van_ban_that_khong_kich_hoat_duoi_moi_thiet_ke(tep: str) -> None:
    p = BASE / tep
    assert p.is_file(), f"{tep} được theo dõi trong git — mất tệp là đổi hợp đồng, phải sửa danh sách có chủ ý"
    md = p.read_text(encoding="utf-8")
    for tk in K.CHUAN_CO_SO:
        cho_phep = {"STROBE-EPIC 2026"} if ("btm-dtd2" in tep and tk == "cross_sectional") else set()
        assert {c for c, _ in K.chuan_theo_cau_phan(tk, md)} == cho_phep, (tep, tk)
