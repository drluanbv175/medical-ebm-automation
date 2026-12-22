"""Bản thảo G7 đọc được như một bài báo (đọc trọn bản thảo diễn tập C1a và BTM, 22/12/2026): câu chữ, danh mục tài liệu
tham khảo, khối tuyển chọn, thời gian thu thập, bộ câu hỏi. Dữ liệu GIẢ, không PII."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import g7_quality_gate as G7Q  # noqa: E402
import g8_quality_gate as G8Q  # noqa: E402
import go_khung_ban_thao_g7 as GK  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import run_g7_auto as G7  # noqa: E402

MA = "de-tai-thu"


def _ghi(p: Path, noi_dung) -> Path:
    p.write_text(noi_dung if isinstance(noi_dung, str) else json.dumps(noi_dung, ensure_ascii=False), encoding="utf-8",
                 newline="\n")
    return p


# ───────────── tên biến ─────────────

NHAN = {
    "nhom": {"nhan": "Nhóm đối tượng", "ma": {"1": "Dịch vụ", "2": "BHYT", "3": "Quân"}},
    "nhom_2": {"nhan": "Nhóm gộp hai mức", "ma": {"0": "Không", "1": "Có"}},
    "gioi": {"nhan": "Giới", "ma": {"1": "Nam", "2": "Nữ"}},
    "gioi_2": {"nhan": "Giới dạng hai mức", "ma": {"0": "Không", "1": "Có"}},
    "tuoi": {"nhan": "Tuổi", "ma": {}},
    "tuoi_kham": {"nhan": "Tuổi lúc khám", "ma": {}},
}


def test_ten_vua_la_bien_vua_la_muc_thi_theo_ngu_canh_cua_bang():
    """BTM: bảng VIF in nhãn của biến hai mức cho mức «BHYT» của biến ba mức."""
    bang = ["| `nhom_2` | 1.2 |", "| `nhom_3` | 1.3 |"]
    ra = "\n".join(G7.gan_ten_bien(bang, NHAN))
    assert "BHYT" in ra and "Nhóm gộp hai mức" not in ra
    assert "Nhóm gộp hai mức" in "\n".join(G7.gan_ten_bien(["| `nhom_2` | 1.2 |"], NHAN))
    # biến gốc chỉ hai mức ⇒ không phân biệt được: giữ tên máy, không đoán
    mo_ho = "\n".join(G7.gan_ten_bien(["| `gioi_2` | 1.1 |"], NHAN))
    assert "gioi_2" in mo_ho and "Nữ" not in mo_ho and "Giới dạng hai mức" not in mo_ho


def test_chu_thich_hinh_doi_ten_may_va_giu_duong_dan():
    dai = "Tỷ lệ tuoi_kham theo nhóm " + "x" * 200 + "; phần sau rất dài — nguồn G6"
    ra = G7.gon_chu_thich_hinh_g7(
        [f"![{dai}](G6_tuoi_kham.png)", "**Hình 1. Phân bố tuoi_kham (tuoi_kham; quyết định D3)**", "tuoi_kham"], NHAN)
    assert ra[0].startswith("![Tỷ lệ «Tuổi lúc khám» theo nhóm") and ra[0].endswith("— nguồn G6](G6_tuoi_kham.png)")
    assert "phần sau" not in ra[0]
    assert ra[1] == "**Hình 1. Phân bố «Tuổi lúc khám»**" and ra[2] == "tuoi_kham"


# ───────────── câu chữ ─────────────


@pytest.mark.parametrize("truoc,sau", [
    ("theo quy định của luận văn.. Tiếp theo", "theo quy định của luận văn. Tiếp theo"),
    ("chẩn đoán.; MT2 đo tiếp", "chẩn đoán; MT2 đo tiếp"),
    ("(người bệnh chưa làm UACR.). Sau đó", "(người bệnh chưa làm UACR). Sau đó"),
    ("tuổi, giới, v.v.. Sau đó", "tuổi, giới, v.v. Sau đó"),
    ("theo Nguyễn et al., 2020", "theo Nguyễn et al., 2020"),
    ("xem `a..b` và https://x.vn/a..b", "xem `a..b` và https://x.vn/a..b"),
    ("Đang chờ… rồi", "Đang chờ… rồi"),
])  # fmt: skip
def test_dau_cau_trung_do_noi_loi_khai(truoc, sau):
    assert G7.don_dau_cau_g7(truoc) == sau


def test_cau_lap_trong_mot_doan_bo_ngoai_doan_giu():
    cau = "Mỗi người bệnh chỉ được tính một lần trong toàn bộ phân tích."
    assert G7.don_dau_cau_g7(f"{cau} Câu khác đứng giữa. {cau}") == f"{cau} Câu khác đứng giữa."
    assert G7.don_dau_cau_g7(f"{cau}\n{cau}") == f"{cau}\n{cau}"
    bang = f"| {cau} {cau} |"
    assert G7.don_dau_cau_g7(bang) == bang
    tltk = "## TÀI LIỆU THAM KHẢO\n[1] A.. B"
    assert G7.don_dau_cau_g7(tltk) == tltk


def test_canh_bao_giong_het_chi_hoi_mot_lan():
    o = "[CẦN THỐNG KÊ VIÊN — số cụm dưới 20]  "
    ra = G7.gop_canh_bao_lap_g7("\n".join([o, "| a |", o, "| b |", o, "[CẦN THỐNG KÊ VIÊN — việc khác]"]))
    assert ra.count("số cụm dưới 20") == 1 and "áp dụng cho mọi ước lượng phía sau" in ra
    assert "| b |" in ra and "[CẦN THỐNG KÊ VIÊN — việc khác]" in ra


def test_chu_hoa_nhan_manh_thanh_chu_thuong_nhung_giu_chu_viet_tat_va_o_cho():
    ra = G7.ha_chu_nhan_manh_g7("Bệnh nhân KHÔNG có BHYT. KHÔNG tính ĐTĐ.\n| KHÔNG |\n[CẦN — KHÔNG đoán]\n`KHÔNG`")
    assert ra == "Bệnh nhân không có BHYT. Không tính ĐTĐ.\n| KHÔNG |\n[CẦN — KHÔNG đoán]\n`KHÔNG`"


@pytest.mark.parametrize("truoc,sau", [
    ("kế hoạch đã khoá ở cổng G4 trước", "kế hoạch đã khoá trước"),
    ("phân độ CKD G3a và G4 theo KDIGO", "phân độ CKD G3a và G4 theo KDIGO"),
    ("cỡ mẫu tính ở G3 là 385", "cỡ mẫu đã tính là 385"),
    ("ghép theo mã, đo bằng trường ma_ban_kham", "ghép theo mã"),
    ("mô hình chính §5a, sau đó", "mô hình chính, sau đó"),
    ("loại trừ — quyết định của PI 12/11/2026, DP-G1-03", "loại trừ"),
    ("bệnh thận mạn đã chốt ở G3–G5 theo KDIGO", "bệnh thận mạn đã chốt ở G3–G5 theo KDIGO"),
])  # fmt: skip
def test_dau_vet_cong_va_so_quyet_dinh_khong_vao_ban_thao(truoc, sau):
    assert G7.bo_dau_vet_noi_bo_g7(truoc) == sau


# ───────────── tài liệu tham khảo ─────────────

DE_CUONG = """# Đề cương
Nội dung [1].

## TÀI LIỆU THAM KHẢO

1. Nguyen A, Tran B. Bài một. Tap chi X. 2020;1(1):1-9. PMID: 11111111.
2. Le C. Bài hai. Tap chi Y. 2021;2(2):10-9. PMID: 22222222.
3. Bộ Y tế. Quyết định không có mã. 2019.
"""


def test_danh_muc_lay_dong_da_xac_minh_va_them_bai_trich_trong_than(tmp_path):
    _ghi(tmp_path / f"DE_CUONG_NOP_HOI_DONG_{MA}.md", DE_CUONG)
    van = ("Thân bài trích PMID: 22222222 và PMID: 33333333.\n\n## TÀI LIỆU THAM KHẢO\n\n"
           "[1] [Tác giả] et al. Bài một. 2020. PMID:11111111\n\n## PHỤ LỤC\n")
    ra, thieu = G7.bo_sung_tltk_g7(van, tmp_path, MA)
    assert "[1] Nguyen A, Tran B. Bài một." in ra and "[Tác giả]" not in ra
    assert "[2] Le C. Bài hai." in ra and ra.index("[2] Le C") < ra.index("## PHỤ LỤC")
    assert thieu == ["33333333"]  # không có nguồn xác minh ⇒ báo, không tự dựng dòng


def test_so_trich_cua_de_cuong_doi_sang_so_cua_ban_thao(tmp_path):
    _ghi(tmp_path / f"DE_CUONG_NOP_HOI_DONG_{MA}.md", DE_CUONG)
    van = ("Câu A [ĐC:1,3]. Câu B [ĐC:2]. Câu C [ĐC:9].\n\n## TÀI LIỆU THAM KHẢO\n\n"
           "[1] Le C. Bài hai. PMID: 22222222\n[2] Khác. PMID: 44444444\n")
    ra, _ = G7.bo_sung_tltk_g7(van, tmp_path, MA)
    assert "Câu A [3, 4]. Câu B [1]. Câu C." in ra
    assert "[3] Nguyen A" in ra and "[4] Bộ Y tế" in ra and "ĐC:" not in ra
    # không đọc được đề cương ⇒ bỏ dấu, không đặt trích dẫn trỏ vào chỗ trống
    ra2, _ = G7.bo_sung_tltk_g7(van, tmp_path / "vang", MA)
    assert "Câu A. Câu B. Câu C." in ra2


def test_ten_tac_gia_g0_vao_metadata():
    raw = {"sr": [{"pmid": "1", "title": "T", "authors": "Le C, Vu D."}, {"pmid": "2", "authors": ["Le C"]}]}
    meta = G7.build_pmid_meta(raw)
    assert meta["1"]["authors"] == "Le C, Vu D" and meta["2"]["authors"] == ""


def test_danh_muc_thieu_ten_tac_gia_la_chua_soan():
    assert any("[Tác giả]" in x for x in G8Q.manuscript_residues("[1] [Tác giả] et al. Bài một. 2020. PMID:1\n"))


def test_go_khung_don_cau_chu_va_bao_pmid_chua_co_dong(tmp_path):
    _ghi(tmp_path / f"DE_CUONG_NOP_HOI_DONG_{MA}.md", DE_CUONG)
    van = "Cỡ mẫu tính ở G3.. PMID: 33333333.\n\n## TÀI LIỆU THAM KHẢO\n\n[1] x PMID:11111111\n"
    moi, thieu = GK.don_cau_chu(van, tmp_path, MA)
    assert moi.startswith("Cỡ mẫu đã tính. ") and "Nguyen A" in moi and thieu == ["33333333"]


def test_lenh_go_khung_co_goi_buoc_don(tmp_path, monkeypatch, capsys):
    """Bước dọn phải nằm trong LỆNH người dùng chạy, không chỉ là một hàm có sẵn."""
    monkeypatch.setattr(GK, "BASE", tmp_path)
    d = tmp_path / "exports" / MA
    d.mkdir(parents=True)
    _ghi(d / f"DE_CUONG_NOP_HOI_DONG_{MA}.md", DE_CUONG)
    p = _ghi(d / f"G7_A8_MANUSCRIPT_{MA}.md",
             "Cỡ mẫu tính ở G3.. PMID: 33333333.\n\n## TÀI LIỆU THAM KHẢO\n\n[1] x PMID:11111111\n")
    assert GK.main(["--study", MA, "--ap-dung"]) in (0, 1, 2)
    van = p.read_text(encoding="utf-8")
    assert "Cỡ mẫu đã tính." in van and "Nguyen A" in van and "33333333" in capsys.readouterr().out


# ───────────── tuyển chọn và tỷ lệ đáp ứng ─────────────


def _dap_ung(d: Path, n: int = 700, **doi) -> Path:
    so = {"duoc_chon": 1000, "khong_vao_buong_kham": 20, "khong_du_tieu_chuan": 50, "khong_gap_duoc": 30,
          "duoc_moi": 900, "dong_y": 750, "tu_choi": 150, "phieu_nhan_lai": 720, "phieu_hop_le": 700, **doi}
    _ghi(d / "G6_analysis_summary.json", {"n_total": n})
    _ghi(d / "G6_dap_ung_analysis_summary.json", {"bo_sung": {
        "so_theo_ma_ket_qua": so,
        "ty_le": {"dap_ung_chung": {"tu": 700, "mau": 930, "ty_le": 700 / 930, "ci_95": [0.724, 0.779]}},
        "cong_thuc": {"dap_ung_chung": "phiếu hợp lệ ÷ (được mời + không gặp được)"}}})
    return d


def test_khoi_tuyen_chon_tu_so_dap_ung(tmp_path):
    ra = "".join(G7.khoi_tuyen_chon_tu_dap_ung_g7(_dap_ung(tmp_path)))
    for x in ("1000 người được chọn", "100 người", "900 người được mời, 750 người đồng ý",
              "30 phiếu không thu lại được", "20 phiếu bị loại", "700 người được đưa vào phân tích",
              "75,3% (700/930; khoảng tin cậy 95% 72,4–77,9%)",
              "được mời hoặc không gặp được"):
        assert x in ra, x


def test_phieu_rut_theo_yeu_cau_neu_rieng_khong_tinh_la_bi_loai(tmp_path):
    ra = "".join(G7.khoi_tuyen_chon_tu_dap_ung_g7(_dap_ung(tmp_path, phieu_rut=3)))
    for x in ("30 phiếu không thu lại được", "3 phiếu được rút theo yêu cầu của người tham gia",
              "17 phiếu bị loại vì không đạt tiêu chuẩn phiếu hợp lệ"):
        assert x in ra, x


@pytest.mark.parametrize("n,doi", [(701, {}), (700, {"tu_choi": 151}), (700, {"duoc_chon": 1001}),
                                   (700, {"phieu_nhan_lai": 751}), (700, {"phieu_rut": 21})])
def test_so_dap_ung_lech_thi_khong_viet(tmp_path, n, doi):
    assert G7.khoi_tuyen_chon_tu_dap_ung_g7(_dap_ung(tmp_path, n, **doi)) == []


def test_co_so_sang_loc_van_co_cau_ty_le_dap_ung(tmp_path):
    """Diễn tập C1a 22/12/2026: có sổ sơ đồ luồng thì §1 mất câu tỷ lệ đáp ứng ⇒ G7-AUTO-04 đỏ (CROSS 11c)."""
    so = ["Được mời tham gia: 900 người.  "]
    ra = G7.tuyen_chon_kem_dap_ung_g7(so, _dap_ung(tmp_path))
    assert ra[0] == so[0] and "75,3% (700/930" in "".join(ra[1:])
    assert "người được chọn theo quy trình" not in "".join(ra), "không kể lại luồng lần hai"
    assert G7.tuyen_chon_kem_dap_ung_g7([], tmp_path) == G7.khoi_tuyen_chon_tu_dap_ung_g7(tmp_path) != []
    (tmp_path / "G6_dap_ung_analysis_summary.json").unlink()
    assert G7.tuyen_chon_kem_dap_ung_g7(so, tmp_path) == so


def test_ty_le_dap_ung_khong_khop_so_nguoi_thi_bo_cau_ty_le(tmp_path):
    p = _dap_ung(tmp_path) / "G6_dap_ung_analysis_summary.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["bo_sung"]["ty_le"]["dap_ung_chung"]["ty_le"] = 0.8
    _ghi(p, d)
    ra = "".join(G7.khoi_tuyen_chon_tu_dap_ung_g7(tmp_path))
    assert "700 người được đưa vào phân tích" in ra and "Tỷ lệ đáp ứng" not in ra


# ───────────── thời gian thu thập ─────────────

KE_HOACH = "Dự kiến từ tháng 02/2027 đến tháng 04/2027. Khảo sát chỉ bắt đầu sau khi có phê duyệt."


def _thoi_gian(d: Path, khai=None, ke_hoach: str = KE_HOACH) -> str:
    _ghi(d / "G6_analysis_summary.json", {"n_total": 1})
    _ghi(d / "study_meta.json", {"gate_params": {"G1": {"study_period": ke_hoach},
                                                 "G5": {"thoi_gian_thu_thap": khai} if khai else {}}})
    return G7.thoi_gian_thu_thap_g7(f"*Thời gian:* {ke_hoach}", d)


def test_thoi_gian_du_kien_thay_bang_ngay_that(tmp_path):
    ra = _thoi_gian(tmp_path, {"tu": "2027-02-15", "den": "2027-03-20"})
    assert ra == "*Thời gian:* Từ ngày 15/02/2027 đến ngày 20/03/2027."


@pytest.mark.parametrize("khai", [None, {"tu": "2027-03-20", "den": "2027-02-15"}, {"tu": "2027-02-15"}])
def test_thoi_gian_chua_khai_dung_thi_thanh_o_cho(tmp_path, khai):
    ra = _thoi_gian(tmp_path, khai)
    assert "gate_params.G5.thoi_gian_thu_thap" in ra and "Dự kiến" not in ra


def test_thoi_gian_hoi_cuu_khong_du_kien_giu_nguyen(tmp_path):
    ke = "Hồ sơ khám từ 01/01/2025 đến 31/12/2025."
    assert ke in _thoi_gian(tmp_path, None, ke)
    (tmp_path / "G6_analysis_summary.json").unlink()  # chưa có kết quả thì bản khung vẫn in kế hoạch
    assert KE_HOACH in G7.thoi_gian_thu_thap_g7(KE_HOACH, tmp_path)


# ───────────── giả thuyết, hợp đồng SAP, cổng ─────────────


def _gia_thuyet(d: Path, muc_tieu: str, h0: str = "") -> str | None:
    _ghi(d / "study_meta.json", {"gate_params": {"G0": {"hypothesis_h0": h0}, "G1": {"objectives": [muc_tieu]}}})
    return G7._cau_gia_thuyet_g7(d)


def test_de_tai_uoc_luong_noi_thang_khong_kiem_dinh(tmp_path):
    ra = _gia_thuyet(tmp_path, "Ước lượng tỷ lệ; không kiểm định giả thuyết")
    assert ra and "không kiểm định giả thuyết" in ra
    assert _gia_thuyet(tmp_path, "Ước lượng tỷ lệ") is None
    assert _gia_thuyet(tmp_path, "Phần mô tả không kiểm định giả thuyết", "Không có liên quan") is None


def test_nhan_sap_co_chu_nguon_trong_ngoac_van_doc_duoc():
    hd = {"noi_dung": {"muc": {"6": {"nhan": {"Chiến lược (đề cương 2.6.6, «Dữ liệu thiếu»)": "Gán đa trị, 40 bộ"}}}}}
    assert HD.nhan(hd, "6", "Chiến lược") == "Gán đa trị, 40 bộ"
    hd["noi_dung"]["muc"]["6"]["nhan"]["Chiến lược (bản khác)"] = "Ca đầy đủ"
    assert HD.nhan(hd, "6", "Chiến lược") == ""  # hai nhãn cùng khớp ⇒ không đoán


def test_ten_ket_cuc_go_khung_do():
    assert G7Q._tu_cot_loi_ket_cuc("Tỷ lệ làm UACR trong cửa sổ 12 tháng") == G7Q._tu_cot_loi_ket_cuc("Tỷ lệ làm UACR")
    assert G7Q._tu_cot_loi_ket_cuc("Hài lòng chung hỏi trực tiếp") == G7Q._tu_cot_loi_ket_cuc("Hài lòng chung")


# ───────────── bộ câu hỏi (CROSS 2021, COSMIN 2021) ─────────────

DC_PHIEU = """## Bộ câu hỏi

Phiếu gồm ba phần:

- **Phần A.** (5 câu) Thông tin chung.
- **Phần B.** (31 câu) Hài lòng.

1. **Chuyên gia:** Năm chuyên gia chấm độ phù hợp [1]. Bộ câu hỏi bao quát đủ năm lĩnh vực.
2. **Thử nghiệm:** Ba mươi người trả lời thử. Sửa ba câu.

## Cách tính điểm

- **Điểm lĩnh vực:** Trung bình các câu trong lĩnh vực. Thiếu quá nửa thì không tính.

## Đánh giá đặc tính đo lường

- **Cấu trúc:** Phân tích nhân tố. Chia đôi mẫu. Ngưỡng CFI từ 0,90 trở lên.

## PHỤ LỤC A1. PHIẾU KHẢO SÁT
"""


def test_khoi_bo_cau_hoi_chep_de_cuong_va_so_nguoi_that(tmp_path):
    _ghi(tmp_path / f"DE_CUONG_NOP_HOI_DONG_{MA}.md", DC_PHIEU)
    _ghi(tmp_path / "G6_nt_analysis_summary.json",
         {"nhan_to": {"efa": {"n": 450}, "cfa": {"n": 447}, "cau": ["a"] * 30}})
    _ghi(tmp_path / "G6_tc_analysis_summary.json", {"bo_sung": {"thang": {"A": {"alpha": 0.9, "n_dung": 880},
                                                                         "B": {"alpha": 0.8, "n_dung": 891}}}})
    ra = "\n".join(G7._khoi_bo_cau_hoi_g7(tmp_path, MA)["phuong_phap_3"])
    for x in ("Phiếu gồm ba phần: Phần A (5 câu); Phần B (31 câu).", "tài liệu bổ sung",
              "năm chuyên gia chấm độ phù hợp",
              "[ĐC:1]", "bao quát đủ năm lĩnh vực", "Trung bình các câu trong lĩnh vực", "Ngưỡng CFI từ 0,90",
              "trên 450 người", "trên 447 người", "14,9 người cho mỗi câu", "từ 880 đến 891 người"):
        assert x.casefold() in ra.casefold(), x
    assert "Thiếu quá nửa" not in ra


def test_khong_co_de_cuong_lan_so_do_luong_thi_khong_viet_khoi(tmp_path):
    assert G7._khoi_bo_cau_hoi_g7(tmp_path, MA) == {"phuong_phap_3": []}


def test_cau_xay_dung_mo_hinh_can_ca_dac_ta_lan_hop_dong(tmp_path, monkeypatch):
    _ghi(tmp_path / "G6_analysis_summary.json", {"dac_ta_phan_tich": {"covariates": ["tuoi", "gioi"]},
                                                 "ordinal": {"brant": {"tong": {"p": 0.4}}}})
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda *_: NHAN)
    monkeypatch.setattr(G7, "_hop_dong_sap", lambda *_: {"noi_dung": {"muc": {"5": {"dong": [
        "Chọn theo DAG; không chọn biến theo p đơn biến"]}}}})
    ra = G7._cau_xay_dung_mo_hinh_g7(tmp_path, MA)
    assert "sơ đồ nhân quả (DAG)" in ra and "không chọn theo giá trị p" in ra and "tuổi; giới" in ra and "Brant" in ra
    monkeypatch.setattr(G7, "_hop_dong_sap", lambda *_: None)
    assert G7._cau_xay_dung_mo_hinh_g7(tmp_path, MA) == ""


def test_nguon_du_lieu_tom_tat_gon():
    dai = "Hồ sơ khám ngoại trú của bệnh viện — trích theo quy trình " + "x" * 400 + ". Câu sau."
    assert G7._nguon_gon_g7(dai) == "Hồ sơ khám ngoại trú của bệnh viện"
    assert G7._nguon_gon_g7("Ngắn. Hai.") == "Ngắn. Hai."
