# -*- coding: utf-8 -*-
"""Máy soạn hồ sơ nghiên cứu in sai hoặc in thiếu: khoá từng chỗ đã sửa ngày 29/12/2026.

Phần 1 đọc sổ `config/doi_chieu_cau_quy_dinh.json`: câu nào đối chiếu thấy lệch chuẩn thì chữ cũ không được trở lại mẫu.
Phần 2 kiểm hành vi: quyền tác giả, mã khoá dữ liệu, tình trạng khoá của các cổng trước, số trong bản thảo, tạp chí, cỡ
mẫu, phép kiểm định, sàng bài lạc, khai trí tuệ nhân tạo, lộ trình xét duyệt. Dữ liệu tổng hợp, ngoại tuyến.
"""
from __future__ import annotations

import ast
import json
import re
import sys
import types
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import doi_chieu_cau_quy_dinh as DC  # noqa: E402
import gia_lap_van_ban_tac_tu as VB  # noqa: E402
import run_g2_auto as G2  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_g8_auto as G8  # noqa: E402
import run_g9_auto as G9  # noqa: E402
import run_g10_assemble as G10  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402

SO = DC.doc_so()
SHA = "a" * 64


# ══════════════════════════════ 1. Câu lệch chuẩn đã gỡ khỏi mẫu ══════════════════════════════
@lru_cache(maxsize=None)
def _chu_cua_mau(ten: str) -> str:
    """Mọi chữ in ra được của một mẫu, nối thành một dòng (câu cũ có câu nằm trên hai, ba dòng mã)."""
    ds = sorted(DC._chuoi((ROOT / "tools" / ten).read_text(encoding="utf-8")), key=lambda x: x[0])
    return " ".join(" ".join(chu for _, chu in ds).split())


@pytest.mark.parametrize("dong", [x for x in SO["cau"] if x["loai"] == "da_sua"],
                         ids=lambda x: f"{x['tep'][4:6]}-{x['bam']}")
def test_cau_lech_chuan_khong_con_trong_mau(dong):
    con = " ".join(dong["cau_cu"].split()) in _chu_cua_mau(dong["tep"])  # so trước: chữ cả mẫu quá dài để pytest in ra
    assert not con, f"«{dong['cau_cu']}» — {dong['lech']}"


@pytest.mark.parametrize("bang", sorted(SO["ten_bang"]))
def test_muc_bang_kiem_noi_sai_hoac_noi_tat_khong_con(bang):
    """Hai bộ sinh G7, G8 từng chép riêng hai bảng; chữ cũ không được còn ở bảng nào."""
    hien = " ".join((_chu_cua_mau("run_g7_auto.py"), _chu_cua_mau("run_g8_auto.py")))
    con = [x["ma"] for x in SO["muc"] if x["bang"] == bang and x["ket_luan"] != "khop"
           and " ".join(x["cau_cu"].split()) in hien]
    assert con == []


def test_g7_va_g8_in_cung_mot_bang_kiem():
    """G8 rà bản thảo theo đúng mục mà G7 đã in, không theo một bảng chép tay khác chữ."""
    for ma, ds in (("rct", G8.CONSORT_ITEMS), ("diagnostic", G8.STARD_ITEMS), ("sr_ma", G8.PRISMA_ITEMS),
                   ("prediction", G8.TRIPOD_ITEMS), ("qualitative", G8.SRQR_ITEMS), ("economic", G8.CHEERS_ITEMS)):
        g7 = {m: chu for m, chu, _ in G7.CHECKLIST_ITEMS[ma]}
        lech = {m: (chu, g7.get(m)) for _, m, chu in ds if g7.get(m) != chu}
        assert not lech and len(ds) == len(g7), (ma, lech)
    ni = {m: chu for m, chu, _ in G7.CONSORT_NI_EXTENSION_ITEMS}
    assert dict(G8._muc_khong_kem_hon()) == ni and len(ni) == 12


# ══════════════════════════════ 2. G9: tác giả, mã khoá dữ liệu, tình trạng khoá ══════════════════════════════
def test_nguoi_dat_it_hon_bon_tieu_chi_thi_ghi_loi_cam_on():
    """ICMJE II.A.2–II.A.3: ai không đạt đủ cả bốn thì không đứng tên, kể cả đạt ba; bản cũ chỉ nói «1-2 tiêu chí»."""
    van = " ".join(G9.build_part1_icmje(3, "S").replace(">", " ").split())
    assert "ít hơn cả 4 tiêu chí (kể cả đạt 3)" in van and "1-2 tiêu chí" not in van
    assert "người đạt đủ cả 4 thì phải được đứng tên" in van


def test_quyen_xem_du_lieu_tach_dieu_icmje_voi_dieu_he_doi():
    van = " ".join(G9.build_part1_icmje(3, "S").replace(">", " ").split())
    assert "mục III.L.2" in van and "Hệ này đòi chặt hơn" in van


_G2_DU = {"g2_irb_number": "HDDD-07/2026", "g2_approval_date": "2026-03-02"}


def test_tuyen_bo_liem_chinh_in_ma_khoa_du_lieu_khong_in_so_dao_duc():
    van = G9.build_part5_integrity({"G2": _G2_DU, "G5": {"data_lock_date": "2026-09-14", "locked_dataset_sha256": SHA,
                                                         "raw_dataset_sha256": "b" * 64}}, "S")
    dong = next(d for d in van.splitlines() if "Bộ dữ liệu phân tích" in d or "Dữ liệu gốc: Khóa tại" in d)
    assert SHA in dong and "2026-09-14" in dong and "HDDD-07/2026" not in dong
    assert "b" * 64 in van and "Phê duyệt đạo đức: HDDD-07/2026" in van


@pytest.mark.parametrize("g5", [{}, {"data_lock_date": "[CẦN NGÀY KHOÁ]", "locked_dataset_sha256": ""}])
def test_chua_khoa_du_lieu_thi_de_o_cho_noi_ro_lam_o_dau(g5):
    van = G9.build_part5_integrity({"G2": _G2_DU, "G5": g5}, "S")
    assert van.count("[CẦN — khoá dữ liệu ở G5]") == 2 and "[CẦN NGÀY KHOÁ]" not in van


def test_phieu_g9_in_ngay_khoa_ma_cong_cu_khoa_ghi(tmp_path, monkeypatch):
    """`lock_analysis_dataset` ghi `data_lock_date`; bản cũ đọc `db_lock_date`, tên không công cụ nào ghi."""
    monkeypatch.setattr(G9, "_REPO_ROOT", tmp_path)
    van = G9.build_part8_gate_criteria({"G2": {}, "G4": {}, "G5": {"data_lock_date": "2026-09-14"}}, 2, "S")
    assert "DB Lock Date: 2026-09-14" in van


@pytest.mark.parametrize("khoa", [("G2", "G4", "G5"), ("G4",), ()])
def test_phieu_va_checkpoint_g9_noi_cung_mot_tinh_trang_khoa(tmp_path, monkeypatch, khoa):
    """Bản cũ: phiếu ghi «LOCKED (SAP đã ký thật)» còn checkpoint cùng lượt chạy xếp «G4 chưa LOCKED» lên đầu việc."""
    monkeypatch.setattr(G9, "_REPO_ROOT", tmp_path)
    monkeypatch.setattr(G9, "_cong_song_dat", lambda cong, _s: cong in khoa)
    out = tmp_path / "exports" / "S"
    out.mkdir(parents=True)
    cps = {g: {} for g in ("G2", "G4", "G5")}
    phieu = G9.build_part8_gate_criteria(cps, n_authors=2, study="S")
    tep = G9.write_g9_checkpoint(study="S", out_dir=out, n_authors=2, target_journal="J", cps=cps, docx_path=None,
                                 guardrail={"passed": True, "errors": [], "warnings": []}, md_path=out / "x.md")
    cp = json.loads(tep.read_text(encoding="utf-8"))
    viec = " | ".join(cp["pending"])
    hien_tai = [d for d in phieu.splitlines() if d.strip().startswith("Hiện tại:")]
    assert len(hien_tai) == 3
    for cong, dong in zip(("G2", "G4", "G5"), hien_tai):
        assert ("✅" in dong) is (cong in khoa), dong
        assert bool(re.search(rf"{cong} \([^)]*\) chưa LOCKED", viec)) is (cong not in khoa), (cong, viec)


# ══════════════════════════════ 3. G8: số kết quả trong bản thảo, tạp chí ══════════════════════════════
def _ban_thao(tom_tat: str = "", ket_qua: str = "") -> str:
    return (f"## TÓM TẮT\n\n{tom_tat}\n\n## I. GIỚI THIỆU\n\nTheo y văn, RR = 1,8 (KTC 95%: 1,2 đến 2,6).\n\n"
            f"## III. KẾT QUẢ\n\n{ket_qua}\n\n## IV. BÀN LUẬN\n\nHết.\n")


def _kiem_so(tmp_path: Path, ban: str, tom_tat_g6: dict | None = None) -> tuple[str, list]:
    out = tmp_path / "exports" / "S"
    out.mkdir(parents=True, exist_ok=True)
    (out / "G7_A8_MANUSCRIPT_S.md").write_text(ban, encoding="utf-8", newline="\n")
    if tom_tat_g6:
        khoa = {"status": "LOCKED_FOR_ANALYSIS", "locked_at": "2026-10-01T09:00:00", "sha256": SHA}
        for ten, noi_dung in (("DATA_LOCK_manifest.json", khoa), ("G6_analysis_summary.json", tom_tat_g6)):
            (out / ten).write_text(json.dumps(noi_dung), encoding="utf-8", newline="\n")
    kq = G8.check_statistical_integrity({"G7": {"_file_exists": True, "study": "S",
                                                "_file_path": str(out / "G7_checkpoint.json")}})
    return kq["checks"][3], kq["warnings"]


SO_TIENG_VIET = "Có 120 người. Tỷ số chênh OR = 1,85 (KTC 95%: 1,12 đến 3,04), p = 0,016."


@pytest.mark.parametrize("ket_qua", [
    SO_TIENG_VIET,
    "Có 120 người. AUC: 0.81 (95% CI 0.74, 0.88).",
    "Hiệu số trung bình 4,2, khoảng tin cậy 95% từ 1,1 đến 7,3.",
    SO_TIENG_VIET + "\n\nPhân tích phụ: [CẦN KẾT QUẢ THẬT].",
])
def test_ban_thao_co_so_ma_khong_co_dau_ra_g6_thi_khong_duoc_ghi_chi_co_cho_trong(tmp_path, ket_qua):
    """Bản cũ chỉ dò «HR = 0.64 (95%CI», số viết kiểu Việt hoặc nằm cạnh ô chờ thì ghi «chỉ có chỗ trống»."""
    cau, canh_bao = _kiem_so(tmp_path, _ban_thao(ket_qua=ket_qua))
    assert cau.startswith("☐") and "chưa đối chiếu được với đầu ra G6" in cau
    assert any("chưa đối chiếu được" in c for c in canh_bao)


def test_ban_thao_co_ket_qua_khop_g6_thi_noi_dung_la_da_co(tmp_path):
    cau, canh_bao = _kiem_so(tmp_path, _ban_thao("N = 120.", SO_TIENG_VIET),
                             {"n_total": 120, "data_lock": {"sha256": SHA}})
    assert cau.startswith("☑") and "đã có kết quả phân tích" in cau and "placeholder" not in cau
    assert not [c for c in canh_bao if "kết quả" in c.lower() or "ket qua" in c.lower()]


def test_ban_thao_chi_co_o_cho_thi_noi_con_may_o(tmp_path):
    """Con số ở phần Giới thiệu là của y văn, không tính là kết quả của bài."""
    cau, _ = _kiem_so(tmp_path, _ban_thao("[CẦN KẾT QUẢ THẬT]", "OR = [CẦN KẾT QUẢ THẬT] theo SAP."))
    assert cau.startswith("☑") and "chưa có số kết quả nào, còn 2 ô chờ" in cau


def test_ban_thao_khong_so_khong_o_cho_thi_khong_dat(tmp_path):
    cau, _ = _kiem_so(tmp_path, _ban_thao("Đang viết.", "Đang viết."))
    assert cau.startswith("☐") and "không có số kết quả" in cau


@pytest.mark.parametrize("g4, g5, mong", [
    ({"g4_lock_date": "2026-05-06"}, {"data_lock_date": "2026-09-14"}, ("2026-05-06", "2026-09-14")),
    ({"sap_signed_date": "2026-05-07"}, {"db_lock_date": "2026-09-15"}, ("2026-05-07", "2026-09-15")),
])
def test_to_a9_doc_dung_ten_truong_ma_cong_cu_khoa_ghi(g4, g5, mong):
    kq = G8.analyze_pipeline({g: {"_file_exists": True, **{"G4": g4, "G5": g5}.get(g, {})}
                              for g in ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7")}, "S")
    van = json.dumps(kq, ensure_ascii=False)
    assert all(ngay in van for ngay in mong), van[:600]


def test_goi_y_tap_chi_khong_in_he_so_anh_huong_khong_nguon():
    for ma, nhom in G8.JOURNAL_SUGGESTIONS.items():
        for ds in nhom.values():
            assert all(len(o) == 2 and not re.search(r"\d+[.,]\d|\bIF\b", " ".join(map(str, o))) for o in ds), ma
    ds = G8.suggest_journals("rct", "tim mach", "Tạp chí X", 4.6, {})
    assert "4,6" in ds[0]["note"] and "bác sĩ khai" in ds[0]["note"], "số bác sĩ tự khai thì vẫn in"
    assert ds[1:] and all(not re.search(r"\d+[.,]\d", json.dumps(x, ensure_ascii=False)) for x in ds[1:])


def test_goi_g10_khong_in_lai_he_so_cua_checkpoint_g8_cu():
    van = G10.sec_phobien({"G8": {"journal_suggestions": [{"journal": "BMJ Open", "if": "2.9", "note": "mở"}]}}, {})
    assert "BMJ Open" in van and "2.9" not in van and "Journal Citation Reports" in van


# ══════════════════════════════ 4. G3: ô nào của bảng độ nhạy đã hiệu chỉnh liên tục ══════════════════════════════
def _do_nhay(p0: float, arr: float):
    o: list = []
    bang, _ = G3.sensitivity_table("rct", 0, arr, "ARR%", 0.05, p0=p0, o_hieu_chinh=o)
    return bang, o


def test_bang_do_nhay_noi_ro_o_nao_da_hieu_chinh_lien_tuc():
    """Tỷ lệ 50% so với 30%: ô dưới 100 người mỗi nhóm có hiệu chỉnh, ô trên 100 thì không; bản cũ không nói."""
    bang, o = _do_nhay(0.50, 20)
    co = {(p, m) for p, m, _, c in o if c}
    assert 0 < len(co) < len(o) == 9
    for p, m, n, c in o:
        p2 = 0.5 - 0.2 * m
        tho = G3.n_two_proportion(0.5, p2, 0.05, p)
        assert c is (tho < 100)
        assert n == 2 * (G3.n_two_proportion(0.5, p2, 0.05, p, continuity_correction=True) if c else tho)
    cau = G3.cau_o_hieu_chinh(o)
    assert "Fleiss" in cau and "Các ô còn lại theo công thức xấp xỉ chuẩn" in cau
    for p, m, n, c in o:
        assert (f"lực {round(p * 100)}% ở cột × {m}: {n}" in cau) is c


def test_bang_do_nhay_cho_so_cung_mot_cach_tinh():
    """Hồ sơ thi 30/12/2026: lực 80% đã hiệu chỉnh, lực 90% thì chưa, nên đọc thẳng bảng sẽ thấy lực 90% rẻ hơn thật."""
    o, cung = [], []
    G3.sensitivity_table("rct", 0, 20, "ARR%", 0.05, p0=0.5, o_hieu_chinh=o, o_cung_cach=cung)
    assert [(p, m) for p, m, _ in cung] == [(p, m) for p, m, _, c in o if not c]
    for p, m, n in cung:
        assert n == 2 * G3.n_two_proportion(0.5, 0.5 - 0.2 * m, 0.05, p, continuity_correction=True)
    cau = G3.cau_o_hieu_chinh(o, cung)
    assert all(f"lực {round(p * 100)}% ở cột × {m}: {n}" in cau for p, m, n in cung) and "dùng những số này" in cau
    lech = []
    G3.sensitivity_table("mean_diff", 0, 5, "MD", 0.05, sd=10, o_hieu_chinh=[], o_cung_cach=lech)
    assert lech == []  # không phải nhánh hai tỷ lệ thì không có gì để hiệu chỉnh


def test_bang_do_nhay_ca_bang_hoac_khong_o_nao():
    _, het = _do_nhay(0.08, 5)  # tỷ lệ dưới 10% ⇒ mọi ô đều hiệu chỉnh
    assert all(c for *_, c in het) and G3.cau_o_hieu_chinh(het).startswith("Mọi ô của bảng đã áp hiệu chỉnh")
    _, khong = _do_nhay(0.50, 8)
    assert not any(c for *_, c in khong) and G3.cau_o_hieu_chinh(khong) is None


def test_phieu_co_mau_in_chu_thich_va_bo_cham_van_doc_dung_bang(tmp_path, monkeypatch, capsys):
    import cong_song as CS
    import g3_quality_gate as G3Q

    from tests._chuoi_da_chot import dung_g0_g1_da_chot

    monkeypatch.setattr(G3, "BASE", tmp_path)
    out = tmp_path / "exports" / "S-HC"
    dung_g0_g1_da_chot(out, "S-HC", thiet_ke="rct", mau_hieu_qua=[], chot_g1=True)
    CS.xoa_dem()
    monkeypatch.setattr(sys, "argv", ["run_g3_auto.py", "--study", "S-HC", "--effect-type", "ARR%", "--effect-size",
                                      "20", "--p0", "0.5", "--dropout", "0.1"])
    G3.main()
    a4 = (out / "G3_A4_SAMPLE_SIZE_S-HC.md").read_text(encoding="utf-8")
    cp = json.loads((out / "G3_checkpoint.json").read_text(encoding="utf-8"))
    assert "> *Ô đã áp hiệu chỉnh liên tục Fleiss" in a4 and f"lực 80% ở cột × 1.0: {cp['n_total']}" in a4
    assert "Nếu cũng hiệu chỉnh các ô còn lại thì N là: " in a4
    assert G3Q.sensitivity_base_cell(G3Q.parse_sensitivity_table(a4), cp["power"]) == cp["n_total"]
    a9 = next(c for c in cp["quality_gate"]["automatic_criteria"] if c["id"] == "G3-AUTO-09")
    assert a9["status"] == "PASS", a9


def test_n_loi_cho_biet_da_hieu_chinh_hay_chua():
    kq = [G3.tinh_n_loi("rct", "ARR%", x, 0.05, 0.80, p0=0.5)["hieu_chinh_lien_tuc"] for x in (30, 10)]
    assert kq == [True, False]


# ══════════════════════════════ 5. G6: phép kiểm định ở Bảng 1 ══════════════════════════════
def _bang(o):
    """Dữ liệu tổng hợp hai cột 0/1 từ bảng 2×2 [[a, b], [c, d]] (hàng là biến, cột là nhóm)."""
    pd = pytest.importorskip("pandas")
    dong = [(i, j) for i in (0, 1) for j in (0, 1) for _ in range(o[i][j])]
    return pd.DataFrame(dong, columns=["bien", "nhom"])


@pytest.mark.parametrize("o, ten", [
    ([[3, 40], [200, 1000]], "Chi-square"),   # có ô 3 người, nhưng tần số kỳ vọng nhỏ nhất là 7
    ([[5, 5], [10, 200]], "Fisher exact"),    # ô nhỏ nhất 5 người, nhưng tần số kỳ vọng là 0,7
    ([[30, 40], [50, 20]], "Chi-square"),
])
def test_chon_phep_kiem_theo_tan_so_ky_vong(o, ten):
    pytest.importorskip("scipy")
    df = _bang(o)
    assert RSA._compare_categorical(df["bien"], df["nhom"])["test"] == ten


KHUON = {"thuan_tap": ("_RUN_CLI_TEMPLATE", "nhom"), "benh_chung": ("_CASE_CONTROL_CLI_TEMPLATE", "nhom")}


def _bang1(khuon: str, df, monkeypatch, dinh_kiem: bool):
    """Chạy `make_table1` của khuôn mã phân tích G6 với kế hoạch có hoặc không định kiểm đặc điểm nền."""
    np, pd = pytest.importorskip("numpy"), pytest.importorskip("pandas")
    stats = pytest.importorskip("scipy.stats")
    monkeypatch.setattr(RSA, "sap_dinh_kiem_nen", lambda _s: dinh_kiem)
    ten, nhom = KHUON[khuon]
    can = {"make_table1", "fmt_pval", "_safe_cell", "p_bang_phan_loai", "sap_dinh_kiem_nen", "KHONG_KIEM"}
    khoi = [n for n in ast.parse(getattr(G6, ten)).body
            if getattr(n, "name", "") in can or (isinstance(n, ast.Assign) and n.targets[0].id in can)]
    kg = {"np": np, "pd": pd, "stats": stats, "Path": Path, "__file__": str(ROOT / "exports" / "S" / "goi" / "x.py")}
    exec(compile(ast.Module(khoi, []), "khuon_g6", "exec"), kg)  # noqa: S102 — khuôn mã của chính kho
    bang = kg["make_table1"](df, nhom, [c for c in df.columns if c != nhom])
    bang = bang if isinstance(bang, pd.DataFrame) else pd.DataFrame(bang)
    cot_p = next(c for c in bang.columns if c.lower().startswith("p"))
    return {str(r.iloc[0]): str(r[cot_p]) for _, r in bang.iterrows()}


@pytest.mark.parametrize("khuon", sorted(KHUON))
def test_khuon_g6_goi_ten_phep_kiem_va_dung_fisher_khi_ky_vong_duoi_5(khuon, monkeypatch, capsys):
    df = _bang([[5, 5], [10, 200]])
    df["tuoi"] = [40 + (i * 7) % 31 + 0.5 for i in range(len(df))]
    p = _bang1(khuon, df, monkeypatch, True)
    assert "Fisher" in p["bien"] and "t Welch" in p["tuoi"]
    assert "χ² Yates" in _bang1(khuon, _bang([[30, 40], [50, 20]]), monkeypatch, True)["bien"]


@pytest.mark.parametrize("khuon", sorted(KHUON))
def test_khuon_g6_khong_kiem_dac_diem_nen_khi_sap_khong_dinh(khuon, monkeypatch, capsys):
    df = _bang([[30, 40], [50, 20]])
    df["tuoi"] = [40 + (i * 7) % 31 + 0.5 for i in range(len(df))]
    p = _bang1(khuon, df, monkeypatch, False)
    assert p["bien"] == p["tuoi"] == "không kiểm định (SAP không định)"


# ══════════════════════════════ 6. Bài lạc: mã thuốc trùng chữ, nghiên cứu trên động vật ══════════════════════════════
KHOI_SMS = [["sms", "text messag"], ["adherence"], ["hypertension"]]


@pytest.mark.parametrize("tieu_de", [
    "Effect of SMS 201-995 on blood pressure in hypertension and adherence of platelets",
    "SMS-201-995 and adherence in arterial hypertension",
])
def test_ma_thuoc_trung_chu_viet_tat_khong_phai_khai_niem(tieu_de):
    """Octreotide có tên mã «SMS 201-995»; câu hỏi về tin nhắn SMS nhắc uống thuốc không được nhận bài này."""
    assert VB.xep_lien_quan(tieu_de, KHOI_SMS)[0] != "truc_tiep"


@pytest.mark.parametrize("tieu_de, muc", [
    ("SMS reminders and medication adherence in adults with hypertension", "truc_tiep"),
    ("Two-way SMS and adherence in hypertension: a trial", "truc_tiep"),
    ("SMS and adherence in spontaneously hypertensive rats", "khong"),
    ("Adherence to diet by text messaging in a mouse model of hypertension", "khong"),
    ("SMS and adherence in patients with hypertension who own dogs", "truc_tiep"),
])
def test_nghien_cuu_tren_dong_vat_la_khong_lien_quan(tieu_de, muc):
    assert VB.xep_lien_quan(tieu_de, KHOI_SMS)[0] == muc


def test_bai_dong_vat_bi_loai_kem_ly_do():
    tieu_de = "SMS and adherence in spontaneously hypertensive rats"
    assert "động vật" in VB._ly_do_khong(KHOI_SMS, [], tieu_de)
    assert "động vật" in VB._tom_tat({"title": tieu_de}, "khong", KHOI_SMS, [])


# ══════════════════════════════ 7. G7, G8: khai trí tuệ nhân tạo ══════════════════════════════
def _ban_g7(**kw) -> str:
    tham_so = dict(study="S", topic="Chủ đề", n_sr=1, n_rct=1, n_guideline=1, research_gaps=["g"], pmids=["12345678"],
                   pmid_meta={}, design_code="cohort", design_primary="Cohort", reporting_std="STROBE 2007",
                   irb_number="[CẦN SỐ IRB THẬT]", icf_version="[CẦN]", registration="[CẦN]", n_total=100,
                   n_adjusted=110, alpha=0.05, power=0.8, effect_val=0.8, effect_type="RR", formula_used="f",
                   g4_status="PENDING", g4_lock_date=None, target_journal="J", word_limit=3000, run_date="2026-10-04")
    return G7.generate_manuscript(**{**tham_so, **kw})


def test_ban_thao_khai_ai_ca_o_phan_phuong_phap():
    """ICMJE II.A.4: AI dùng để phân tích số liệu thì tả ở phần Phương pháp, không chỉ ở phần khai báo cuối bài."""
    ban = _ban_g7()
    phuong_phap = ban[ban.index("II. "):ban.index("III. KẾT QUẢ")]
    assert re.search(r"[Mm]ã phân tích do công cụ trí tuệ nhân tạo EBM Copilot", phuong_phap)
    khai = ban[ban.index("**Công cụ AI:**"):]
    assert "soạn kế hoạch phân tích, viết và chạy mã phân tích số liệu" in khai.split("\n\n")[0]


def test_to_khai_ai_cua_g8_ke_du_viec_va_noi_khai_o_dau():
    nguon = _chu_cua_mau("run_g8_auto.py")
    thieu = [c for c in ("viết và chạy mã phân tích số liệu (G4, G6)", "tả ở phần Phương pháp", "nêu ở Lời cảm ơn")
             if c not in nguon]
    assert thieu == []


# ══════════════════════════════ 8. G2 và đề cương nộp: lộ trình xét duyệt, GRADE ══════════════════════════════
def test_khong_thiet_ke_nao_de_nghi_hang_mien_xet_duyet():
    """Thông tư 43/2024/TT-BYT chỉ có quy trình đầy đủ và quy trình rút gọn (Điều 16 khoản 6)."""
    for ma, x in G2.RISK_PROFILES.items():
        assert "EXEMPT" not in x["irb_route"] and "WAIVER" not in x["irb_route"], ma
        assert "xem xét miễn xét duyệt" not in SDC._lo_trinh(x["irb_route"]), ma


@pytest.mark.parametrize("vao, mong", [
    ("EXPEDITED REVIEW (Rút gọn — chỉ khi nguy cơ tối thiểu)", "Đề nghị xét duyệt theo quy trình rút gọn."),
    ("EXPEDITED hoặc FULL (tùy xét nghiệm tham chiếu có xâm lấn không)", "nếu Hội đồng không chấp nhận"),
    ("FULL BOARD REVIEW (Toàn Hội đồng)", "Xét duyệt tại phiên họp toàn Hội đồng."),
])
def test_lo_trinh_in_du_cac_nga(vao, mong):
    assert mong in SDC._lo_trinh(vao)


@pytest.mark.parametrize("ma", ["", "network_meta_analysis"])
def test_muc_chac_chan_cua_bang_chung_la_mot_can_cu_khong_phai_quyet_dinh(ma):
    """GRADE tách mức chắc chắn của bằng chứng với độ mạnh khuyến cáo; mức chắc chắn không tự quyết định áp dụng."""
    import bien_the_thiet_ke as BTTK

    meta = {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": ma}}}} if ma else {}
    n = types.SimpleNamespace(meta=meta, g1={}, thiet_ke="sr_ma", s=lambda *a: None,
                              td=types.SimpleNamespace(thay=lambda x: x))
    cau = next(d for d in SDC.han_che_suy_rong(n) if d.startswith("- Phạm vi suy rộng"))
    assert "là một căn cứ" in cau and "cân bằng lợi ích và tác hại" in cau and "quyết định mức độ áp dụng" not in cau
