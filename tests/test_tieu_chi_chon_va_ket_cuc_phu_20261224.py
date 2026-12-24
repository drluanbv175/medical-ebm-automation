"""Tiêu chí chọn người khớp dữ liệu, và mục Kết cục phụ có số — 24/12/2026.

Đọc 60 bài giả lập như phản biện thấy năm lỗi mà không cổng nào hỏi: mười lăm bài có người dưới 60 tuổi trong khi tiêu
chí nhận «Tuổi ≥ 60»; tám bài thuần tập loại người «theo dõi < 6 tháng» (thông tin chỉ có sau mốc bắt đầu); sáu bài viết
mục Kết cục phụ chỉ có cách báo cáo, không có số; bảng đo lặp in mã nhóm 0/1 và thời điểm «0.0»; bài cạnh tranh gọi cùng
một hiệu ứng là SHR rồi HR. Dữ liệu giả, không PII.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import doi_chieu_bien_de_cuong as D  # noqa: E402
import g1_quality_gate as G1  # noqa: E402
import g7_quality_gate as Q7  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import run_g7_auto as G7  # noqa: E402


# ── 1. Khoảng tuổi của từ điển ↔ tiêu chí ở G1 (V9) ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("nhan,loai,mong", [
    (["Tuổi ≥ 60"], [], (60, None)),
    (["Từ 18 tuổi trở lên, được chẩn đoán đái tháo đường típ 2"], [], (18, None)),
    (["Người bệnh 40–85 tuổi"], [], (40, 85)),
    (["Tuổi từ 18 đến 75"], [], (18, 75)),
    (["Đái tháo đường típ 2"], ["Dưới 18 tuổi", "Tuổi > 80"], (18, 80)),
    (["Nhóm A: tuổi ≥ 40", "Nhóm B: tuổi ≥ 60"], [], (40, None)),
    (["Tuổi lúc chẩn đoán ≥ 30"], [], (None, None)),
    (["Trẻ từ 6 tháng tuổi"], [], (None, None)),
    ([], [], (None, None)),
])
def test_doc_khoang_tuoi_tu_tieu_chi(nhan, loai, mong):
    assert D.khoang_tuoi_nhan({"inclusion_criteria": nhan, "exclusion_criteria": loai}) == mong


def _tuoi(lo="40", hi="85", **them):
    return {"tuoi": {"Variable / Field Name": "tuoi", "Form Name": "nen", "Field Type": "text", "Field Label": "Tuổi",
                     "Text Validation Min": lo, "Text Validation Max": hi, **them}}


def test_khoang_tuoi_rong_hon_tieu_chi_la_lech():
    g1 = {"inclusion_criteria": ["Tuổi ≥ 60"]}
    loi = D.lech_khoang_tuoi(_tuoi(), g1)
    assert [t for t, _ in loi] == ["tuoi"] and "cận dưới 40" in loi[0][1] and "60" in loi[0][1]
    assert D.lech_khoang_tuoi(_tuoi("60", "110"), g1) == []
    assert D.lech_khoang_tuoi(_tuoi("61", "110"), {"inclusion_criteria": ["Tuổi > 60"]}) == []
    hai = D.lech_khoang_tuoi(_tuoi("18", "110"), {"inclusion_criteria": ["Người bệnh 18–75 tuổi"]})
    assert len(hai) == 1 and "cận trên 110" in hai[0][1] and "cận dưới" not in hai[0][1]


def test_khoang_tuoi_khong_bao_nham():
    g1 = {"inclusion_criteria": ["Tuổi ≥ 60"]}
    assert D.lech_khoang_tuoi(_tuoi(**{"Form Name": "phieu_sang_loc"}), g1) == []  # sàng lọc nhận cả người không đủ
    assert D.lech_khoang_tuoi(_tuoi(**{"Field Label": "Tuổi lúc chẩn đoán đái tháo đường"}), g1) == []
    assert D.lech_khoang_tuoi(_tuoi("", ""), g1) == []  # chưa khai khoảng: việc của luật khác
    assert D.lech_khoang_tuoi(_tuoi(), {}) == []  # G1 chưa nói tuổi
    truoc = {**_tuoi(), "du_tieu_chuan": {"Field Type": "yesno", "Field Label": "Đủ tiêu chuẩn"}}
    assert D.lech_khoang_tuoi(truoc, g1) == []  # hỏi trước khi biết đủ tiêu chuẩn
    sau = {**_tuoi(**{"Branching Logic (Show field only if...)": "[du_tieu_chuan] = '1'"}),
           "du_tieu_chuan": {"Field Type": "yesno", "Field Label": "Đủ tiêu chuẩn"}}
    assert len(D.lech_khoang_tuoi(sau, g1)) == 1


def test_v9_chay_trong_doi_chieu(tmp_path):
    """Hàm có mà `doi_chieu` không gọi thì coi như không có."""
    import test_doi_chieu_bien_de_cuong_20261115 as T

    truong = [t if t[0] != "tuoi" else ("tuoi", "text", "", "integer", "40", "85") for t in T.TRUONG]
    (tmp_path / f"DE_CUONG_NOP_HOI_DONG_{T.S}.md").write_text(T.DE_CUONG, encoding="utf-8", newline="\n")
    for ten in ("_bo-bien-rieng.csv", f"G5_REDCap_dictionary_{T.S}.csv"):
        T.ghi_tu_dien(tmp_path / ten, truong)
    T.ghi_ps(tmp_path, T.PS)
    (tmp_path / "study_meta.json").write_text(json.dumps(
        {"gate_params": {"G1": {"inclusion_criteria": ["Tuổi ≥ 60"]}}}), encoding="utf-8", newline="\n")
    v9 = [p for p in D.doi_chieu(tmp_path, T.S).phat_hien if p.luat == "V9"]
    assert len(v9) == 1 and v9[0].muc == D.LECH and "V9" in D.PHAM_VI


# ── 2. Tiêu chí chọn dựa vào thông tin SAU mốc bắt đầu theo dõi ──────────────────────────────────────────────────────
@pytest.mark.parametrize("cau", ["Theo dõi < 6 tháng", "Thời gian theo dõi dưới 6 tháng", "Mất dấu", "Mất theo dõi",
                                 "Không hoàn thành liệu trình can thiệp", "Bỏ nghiên cứu", "Rút khỏi nghiên cứu"])
def test_loai_theo_thong_tin_sau_moc(cau):
    assert G1.tieu_chi_sau_moc("cohort", ["Tuổi ≥ 60"], [cau]) == [cau]
    assert G1.tieu_chi_sau_moc("case_control", ["Tuổi ≥ 60"], [cau]) == []


@pytest.mark.parametrize("cau", ["Theo dõi ít nhất 12 tháng", "Hoàn thành can thiệp"])
def test_nhan_theo_thong_tin_sau_moc(cau):
    assert G1.tieu_chi_sau_moc("rct", [cau], []) == [cau]


@pytest.mark.parametrize("cau", [
    "Dự kiến không theo dõi được đủ 6 tháng", "Tiên lượng sống dưới 6 tháng", "Không có khả năng tái khám",
    "Bỏ theo dõi trong giai đoạn chạy thử trước phân nhóm", "Đang lọc máu chu kỳ tại ngày bắt đầu theo dõi",
    "Tiền sử bỏ nghiên cứu khác", "Đang tham gia nghiên cứu khác", "Bỏ điều trị trước khi vào nghiên cứu"])
def test_biet_tai_moc_thi_khong_bao(cau):
    assert G1.tieu_chi_sau_moc("cohort", [], [cau]) == []


def test_cong_g1_hoi_tieu_chi_sau_moc(tmp_path):
    """Thử nghiệm đã chốt đủ mọi trường: thêm một tiêu chí loại «mất dấu» thì khung chọn mẫu quay về REVIEW."""
    from test_g1_khoa_he_dot_bien_20261208 import _h

    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    nen = _h(tmp_path / "a", "G1-HUMAN-03", lambda g: None)
    assert nen["status"] == "PASS"
    r = _h(tmp_path / "b", "G1-HUMAN-03",
           lambda g: g.update(exclusion_criteria=[*(g.get("exclusion_criteria") or []), "Mất dấu"]))
    assert r["status"] == "REVIEW" and "«Mất dấu»" in r["evidence"] and "kiểm duyệt" in r["action"]


def _moi_kich_ban() -> dict:
    import gia_lap_chan_thuc as CT

    return {**GL.GL.KICH_BAN, **GL._kich_ban_kho(), **CT.kich_ban_chan_thuc()}


def _moi_g1(o):
    """Mọi khối có tiêu chí nhận/loại trong một kịch bản, ở bất kỳ tầng nào."""
    if isinstance(o, dict):
        if "inclusion_criteria" in o or "exclusion_criteria" in o:
            yield o
        for v in o.values():
            yield from _moi_g1(v)


def test_kich_ban_giai_lap_khong_con_loai_sau_moc():
    """Kịch bản mẫu là thứ hệ dạy lại cho mọi đề tài."""
    ds = _moi_kich_ban()
    co = {ma: list(_moi_g1(kb)) for ma, kb in ds.items()}
    assert sum(bool(v) for v in co.values()) >= 40  # không đo rỗng
    sai = {}
    for ma, gs in co.items():
        tk = ds[ma].get("thiet_ke") or ""
        for g in gs:
            loi = G1.tieu_chi_sau_moc(tk, g.get("inclusion_criteria"), g.get("exclusion_criteria"))
            if loi:
                sai[ma] = loi
    assert sai == {}


# ── 3. Rút số trong phần giao của khoảng lâm sàng và khoảng khai ─────────────────────────────────────────────────────
def test_mo_phong_khong_don_cuc_o_can():
    """Khoảng khai 60–110 hẹp hơn khoảng lâm sàng 40–85 ⇒ rút trong 60–85; ép sau khi rút thì 44% người đúng 60 tuổi."""
    bo = {"bo_bien": [("tuoi", "text", "Tuổi", "", "integer", "60", "110")], "ma_tran": []}
    x = [r["tuoi"] for r in GL.sinh_du_lieu("cross_sectional", bo, {}, 400)]
    assert min(x) >= 60 and max(x) <= 85 and x.count(60) < 40


# ── 4. Mục Kết cục phụ phải có số hoặc chỉ chỗ chứa số ───────────────────────────────────────────────────────────────
def _bai(than: str) -> str:
    return ("# X\n\n## III. KẾT QUẢ\n\n**§3 Kết cục chính**\n\nHR 0,72 (KTC 95% 0,60–0,86).\n\n"
            f"**§4 Kết cục phụ**\n\n{than}\n\n**§5 Phân nhóm**\n\nKhông có.\n\n## IV. BÀN LUẬN\n\nLời bàn.\n")


@pytest.mark.parametrize("than", [
    "Tỷ lệ mắc tích luỹ được mô tả theo nhóm.",
    "Chất lượng sống được báo cáo bằng hiệu trung bình và KTC 95%.",
    "Điểm đau sẽ phân tích bằng mô hình hỗn hợp; số lần tái khám: hiệu 0,4 (KTC 95% 0,1–0,7).",
])
def test_ket_cuc_phu_chi_noi_cach_bao(than):
    r = Q7.doi_chieu_ket_cuc_phu_co_so(_bai(than))
    assert r["status"] == "REVIEW" and "cách báo cáo" in r["evidence"]


@pytest.mark.parametrize("than", [
    "Tỷ lệ mắc tích luỹ tại 12 tháng là 4,1% và 5,6%.",
    "Tỷ lệ mắc tích luỹ được mô tả theo nhóm ở Bảng 3.",
    "Mọi kết cục phụ định trước đều đã được phân tích; số liệu nằm trong các bảng của mục này.",
    "Điểm đau không được phân tích vì thiếu số đo.",
])
def test_ket_cuc_phu_co_so_hoac_chi_cho(than):
    assert Q7.doi_chieu_ket_cuc_phu_co_so(_bai(than))["status"] == "PASS"


def test_ket_cuc_phu_khong_co_muc_thi_khong_ket_luan():
    assert Q7.doi_chieu_ket_cuc_phu_co_so("## III. KẾT QUẢ\n\nHR 0,7.\n\n## IV. BÀN LUẬN\n") is None


def test_luat_ket_cuc_phu_noi_vao_cong_g7(tmp_path):
    r = Q7.doi_chieu_phan_tich_sap_g6(tmp_path, _bai("Tỷ lệ mắc tích luỹ được mô tả theo nhóm."))
    assert r is not None and r["status"] == "REVIEW" and "cách báo cáo" in r["evidence"]


# ── 5. Bảng đo lặp, nhãn SHR ─────────────────────────────────────────────────────────────────────────────────────────
def test_bang_do_lap_ghi_ten_nhom_va_moc_nguyen():
    kq = {"loai": "do_lap", "n_nguoi": 40, "n_quan_sat": 120, "n_nguoi_nhom": {"0": 20, "1": 20},
          "thoi_diem_khoang": [0.0, 6.0], "so_lan_do": {"it_nhat": 2, "nhieu_nhat": 3, "trung_vi": 3},
          "mo_ta_theo_moc": [{"thoi_diem": 0.0, "nhom": "0", "n": 20, "tb": 5.1234, "sd": 1.2, "ci_95": [4.6, 5.7]},
                             {"thoi_diem": 1.5, "nhom": "1", "n": 20, "tb": 4.1234, "sd": 1.1, "ci_95": [3.6, 4.7]}]}
    nhap = "\n".join(G7._khoi_do_lap_g6(kq, "G6_x.json", "chính"))
    van = G7.hien_so_g6(nhap)
    assert "| 0 | Nhóm `0` |" in van and "| 1,5 | Nhóm `1` |" in van and "| 0.0 |" not in van
    assert "từ 0 đến 6 " in van


def test_moc_g6_giu_so_nguyen_van_trong_ban_nhap():
    assert G7._moc_g6(6.0) == "6.0⟦0⟧" and G7._moc_g6(1.5) == "1.5⟦1⟧" and G7._moc_g6(None) == G7._so_g6(None)


def test_nhan_shr_theo_cong_thuc():
    """Công thức cỡ mẫu nói SHR (Latouche) thì câu tham số cũng nói SHR; Cox thường vẫn là HR."""
    from test_g7_hoan_thien_20261004 import _sinh

    ct = _sinh(effect_type="HR", effect_val=1.33, formula_used="Latouche: phát hiện SHR 1,33 (Fine–Gray)")
    assert "SHR = 1,33" in ct and "với HR = 1,33" not in ct
    assert "HR = 1,33" in _sinh(effect_type="HR", effect_val=1.33, formula_used="Schoenfeld: phát hiện HR 1,33")


# ── 6. Bộ sinh dữ liệu giả và kế hoạch mất theo dõi ─────────────────────────────────────────────────────────────────
def _moi_kich_ban():
    import gia_lap_chan_thuc as CT

    return {**GL.GL.KICH_BAN, **GL._kich_ban_kho(), **CT.kich_ban_chan_thuc()}


def test_du_lieu_gia_cua_moi_kich_ban_nam_trong_khoang_khai():
    """Chứng ghép với ca 60 tuổi từng ra 58 tuổi trong khi từ điển chỉ nhận từ 60 ⇒ tiếp nhận dữ liệu từ chối cả tệp.
    Cột đếm tháng, cụm phụ thuộc số dòng của từng thiết kế nên không xét ở cỡ chung này."""
    xau = []
    for ma, kb in _moi_kich_ban().items():
        bo = kb["bien_so"]["bo_bien"]
        khoang = {b[0]: (b[5], b[6]) for b in bo if b[4] in ("integer", "number")
                  and b[0] not in ("thang_thu", "ma_phong_kham")}
        for r in GL.sinh_du_lieu(kb["thiet_ke"], kb["bien_so"], kb["pi"].get("G3") or {}, 450, 7, kb.get("bien_the")):
            xau += [(ma, c, r[c]) for c, (a, b) in khoang.items() if isinstance(r.get(c), (int, float))
                    and ((str(a).strip() and r[c] < float(a)) or (str(b).strip() and r[c] > float(b)))]
    assert not xau, xau[:5]


def test_chung_ghep_van_trong_khoang_ghep():
    kb = GL._kich_ban_kho()["benh_chung_ghep_cap"]
    gc = kb["bien_the"]["ghep_cap"]
    hang = GL.sinh_du_lieu(kb["thiet_ke"], kb["bien_so"], kb["pi"]["G3"], 600, 7, kb["bien_the"])
    k = gc["so_chung"] + 1
    lech = [r["tuoi"] - hang[i - i % k]["tuoi"] for i, r in enumerate(hang)]
    assert max(map(abs, lech)) == gc["lech"]["tuoi"] and any(x < 0 for x in lech) and any(x > 0 for x in lech)


@pytest.mark.parametrize("ma", ["propensity_weighting", "target_trial_emulation", "pharmacoepi_rwd"])
def test_bai_trong_so_noi_cach_xu_ly_mat_theo_doi(ma):
    """STROBE 12d: bỏ tiêu chí loại «theo dõi dưới 6 tháng» thì kế hoạch dữ liệu thiếu phải nói người mất theo dõi."""
    import bien_the_thiet_ke as BT

    kh = " ".join(BT.BIEN_THE[ma]["sap_g4"]["du_lieu_thieu"])
    # biến thể dược dịch tễ nói bằng định nghĩa mất dấu riêng của dữ liệu thường quy
    cau = "người mất dấu" if ma == "pharmacoepi_rwd" else "mất theo dõi trước khi xác định được kết cục"
    assert cau in kh and "thiếu kết cục" in kh and "nhóm" in kh


@pytest.mark.parametrize("dong, dat", [
    ("Không đủ tiêu chuẩn lựa chọn: không có người nào. Hồ sơ đủ tiêu chuẩn: 202 người. Thuộc tiêu chuẩn loại trừ: "
     "không có người nào. Đưa vào phân tích: 202 người.", True),
    ("Không đủ tiêu chuẩn lựa chọn: 12 người, vì chưa đủ 18 tuổi (12). Đưa vào phân tích: 190 người.", True),
    ("Không đủ tiêu chuẩn lựa chọn: 12 người. Thuộc tiêu chuẩn loại trừ: không có người nào.", False),
    ("Thuộc tiêu chuẩn loại trừ: không có người nào. Từ chối tham gia: 9 người.", False),
    ("Đưa vào phân tích: 202 người.", False)], ids=["khong-ai", "co-ly-do", "thieu-truoc", "thieu-sau", "khong-noi"])
def test_khong_ai_bi_loai_thi_khong_doi_ly_do(dong, dat):
    """STROBE 13b: không loại ai là đã báo cáo đủ; loại 12 người mà không nói vì sao thì vẫn thiếu."""
    import kiem_chuan_de_cuong_theo_muc as KC
    import tieu_chi_ban_thao as TB

    yt = TB._GHI_DE[("STROBE 2007", "13b")]["yeu_to"][0]
    assert bool(KC._tim(yt.mau, [(1, dong)], yt.nhan)) is dat
