"""Kịch bản trọn vòng CHUỖI THỜI GIAN NGẮT QUÃNG (04/12/2026): bộ sinh, SAP §4, script G6, thước đo «its_*», độ khớp.

Vì sao có tệp này: kịch bản `thuan_tap_its` (gia_lap_bien_the_kho) là kịch bản trọn vòng đầu tiên cho ITS. Ba chỗ nối
mới phải khớp nhau, nếu không mọi chốt sau G6 đo trên một phân tích khác với phân tích đã khoá:
(1) bộ sinh `_sinh_chuoi_thoi_gian` phải sinh ĐÚNG mô hình mà bộ tính G3 (`co_mau_bien_the._tinh_its`, Turner 2021,
PMID 34454418) giả định — hồi quy phân đoạn Bernal 2017 (PMID 27283160), sai số AR(1) với `sd` là độ lệch chuẩn sai
số ĐỔI MỚI, điểm đầu lấy từ phân phối dừng; (2) SAP §4 của biến thể khoá họ «its» (`bien_the_thiet_ke.phuong_phap_sap4`
→ `run_g4_auto`), và script G6 sinh cho họ đó là `nlme::gls(…corAR1…, method = "REML")` mà cổng G6 nhận là «its» —
nếu không, cổng đối chiếu họ mô hình (G6-AUTO-09) đỏ hoặc script chạy Cox của thuần tập; (3) bản diễn giải chép số
thay đổi mức/độ dốc từ ĐÚNG khoá engine ghi, chỉ khi tóm tắt là lượt ITS.
"""

from __future__ import annotations

import inspect
import json
import random
import statistics
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import dinh_nghia_thay_the as DTT  # noqa: E402
import g3_quality_gate as G3Q  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import vn_prose_style as VPS  # noqa: E402

KB = BTK.kich_ban_kho()["thuan_tap_its"]
CT = KB["bien_the"]["chuoi_thoi_gian"]
KC, PN = "ty_le_kiem_soat", "sau_can_thiep"
N = 2 * CT["so_diem_truoc"]


def _sinh(n: int = N, hat: int = 20261204, ct: dict = CT) -> list:
    rows = [{"record_id": f"R{i + 1:04d}"} for i in range(n)]
    TV._sinh_chuoi_thoi_gian(rows, ct, KC, PN, random.Random(hat))
    return rows


def _x(t: np.ndarray, n0: int) -> np.ndarray:
    x = (t > n0).astype(float)
    return np.column_stack([np.ones_like(t), t, x, (t - (n0 + 1)) * x])


def _ky_vong(t: int) -> float:
    n0 = CT["so_diem_truoc"]
    x = 1 if t > n0 else 0
    return CT["nen"] + CT["doc_truoc"] * t + CT["muc"] * x + CT["doi_doc"] * (t - (n0 + 1)) * x


@pytest.fixture(scope="module")
def nhieu_chuoi() -> list:
    return [_sinh(hat=h) for h in range(600)]


# ── bộ sinh: đúng mô hình của bộ tính G3
def test_ols_trung_binh_khoi_phuc_he_so_phan_doan(nhieu_chuoi):
    """OLS không chệch dưới sai số AR(1): trung bình 600 chuỗi khôi phục β1 (độ dốc trước), β2 (thay đổi mức), β3
    (thay đổi độ dốc). Đột biến lệch gốc thời gian của β3 (t − n0 thay t − (n0 + 1)) dồn β3 vào β2."""
    t = np.arange(1, N + 1, dtype=float)
    a = _x(t, CT["so_diem_truoc"])
    b = np.array([np.linalg.lstsq(a, np.array([r[KC] for r in c]), rcond=None)[0] for c in nhieu_chuoi]).mean(axis=0)
    # SE trung bình 600 chuỗi: β2 ≈ 0,09 · β3 ≈ 0,007 · β1 ≈ 0,005 ⇒ ngưỡng ≈ 4–5 SE
    assert abs(b[1] - CT["doc_truoc"]) < 0.025, b
    assert abs(b[2] - CT["muc"]) < 0.45, b
    assert abs(b[3] - CT["doi_doc"]) < 0.035, b


def test_khong_nhieu_bang_dung_gia_tri_ky_vong():
    """sd = 0 ⇒ chuỗi bằng ĐÚNG Y = nền + β1·t + β2·X + β3·(t − (n0 + 1))·X (làm tròn 1 chữ số) — bắt mọi lệch công
    thức, kể cả gốc thời gian của β3 (t − n0 dồn 0,2 vào β2, quá nhỏ để phép trung bình nhiều chuỗi phân biệt)."""
    rows = _sinh(ct=dict(CT, sd=0))
    assert [r[KC] for r in rows] == [round(_ky_vong(t), 1) for t in range(1, N + 1)]


def test_sai_so_ar1_dung_rho_va_do_lech_chuan_doi_moi(nhieu_chuoi):
    """Phần dư so với giá trị kỳ vọng: tự tương quan bậc 1 = ρ; phương sai dừng = sd²/(1 − ρ²) — `sd` là độ lệch chuẩn
    sai số ĐỔI MỚI u_t (đúng tham số `--sd` của bộ tính G3), không phải độ lệch chuẩn biên."""
    e = [[r[KC] - _ky_vong(i + 1) for i, r in enumerate(c)] for c in nhieu_chuoi]
    cap = [(s[i], s[i + 1]) for s in e for i in range(len(s) - 1)]
    rho = statistics.correlation([a for a, _ in cap], [b for _, b in cap])
    assert abs(rho - CT["rho"]) < 0.035, rho
    phuong_sai = statistics.pvariance([v for s in e for v in s])
    assert abs(phuong_sai - CT["sd"] ** 2 / (1 - CT["rho"] ** 2)) < 0.8, phuong_sai


def test_diem_dau_lay_tu_phan_phoi_dung():
    """e_1 ~ N(0, sd/√(1 − ρ²)) — đúng giả định của Prais–Winsten (hàng đầu nhân √(1 − ρ²)) mà engine G6 dùng. Đột biến
    khởi tạo e_1 ~ N(0, sd) làm phương sai điểm đầu hụt (16 thay 17,6)."""
    dau = [_sinh(n=1, hat=h)[0][KC] - _ky_vong(1) for h in range(6000)]
    mong = CT["sd"] ** 2 / (1 - CT["rho"] ** 2)
    assert abs(statistics.pvariance(dau) - mong) < 0.85, statistics.pvariance(dau)


def test_giai_doan_lien_mach_thoi_diem_cach_deu_va_cot_phu():
    rows = _sinh()
    n0 = CT["so_diem_truoc"]
    assert [r["thang_thu"] for r in rows] == list(range(1, N + 1))
    assert [r[PN] for r in rows] == [0] * n0 + [1] * (N - n0)
    assert [r["record_id"] for r in rows] == [f"R{i + 1:04d}" for i in range(N)]  # mã dòng giữ nguyên
    lo, hi = CT["khoang"]
    ha, sn = CT["ha_tt"], CT["so_nguoi"]
    for r in rows:
        assert lo <= r[KC] <= hi and round(r[KC], 1) == r[KC]
        assert ha["khoang"][0] <= r[ha["cot"]] <= ha["khoang"][1]
        assert isinstance(r[sn["cot"]], int) and sn["khoang"][0] <= r[sn["cot"]] <= sn["khoang"][1]


def test_dinh_nghia_thay_the_cung_chieu_voi_ket_cuc(nhieu_chuoi):
    """Huyết áp tâm thu trung bình giảm khi tỷ lệ kiểm soát tăng (he_so < 0) — định nghĩa thay thế cùng khái niệm."""
    ha = CT["ha_tt"]["cot"]
    r = statistics.fmean(statistics.correlation([x[KC] for x in c], [x[ha] for x in c]) for c in nhieu_chuoi[:50])
    assert r < -0.6, r


def test_cung_hat_cung_du_lieu():
    assert _sinh(hat=3) == _sinh(hat=3)


def test_ap_bien_the_goi_bo_sinh_chuoi_thoi_gian():
    """Đường thật của trọn vòng: `_ap_bien_the` đọc khối «chuoi_thoi_gian» của kịch bản và gọi bộ sinh — thiếu nhánh
    này thì cột giai đoạn giữ Bernoulli của bước thuần tập chung (giai đoạn không liền mạch ⇒ engine từ chối)."""
    rows = [{PN: random.Random(i).randint(0, 1), KC: 1} for i in range(N)]
    TV._ap_bien_the(rows, KB["bien_the"], KC, PN, KB["pi"]["G3"], random.Random(5))
    assert [r[PN] for r in rows] == [0] * CT["so_diem_truoc"] + [1] * (N - CT["so_diem_truoc"])
    assert [r["thang_thu"] for r in rows] == list(range(1, N + 1))


def test_du_lieu_sinh_qua_duong_chung_chay_duoc_engine_g6():
    """`sinh_du_lieu` (bước thuần tập chung rồi biến thể) ⇒ engine ITS nhận chuỗi, đủ 24 + 24 điểm."""
    hang = TV.sinh_du_lieu("cohort", KB["bien_so"], KB["pi"]["G3"], N, bien_the=KB["bien_the"])
    kq = P.chuoi_thoi_gian(hang, KC, "thang_thu", PN)
    assert (kq["n"], kq["n_truoc"], kq["n_sau"]) == (N, CT["so_diem_truoc"], N - CT["so_diem_truoc"])
    assert kq["muc"]["CI_95"][0] < kq["muc"]["CI_95"][1]


# ── SAP §4 và script G6 cùng họ «its»
def _meta_its() -> dict:
    return {"gate_params": {"G1": {BTTK.KHOA_G1: KB["pi"]["G1"]["bien_the_thiet_ke"]}}}


def test_phuong_phap_sap4_khoa_ho_its():
    """SAP §4 của biến thể ITS khoá họ «its» — thiếu thì run_g4_auto viết phương pháp thuần tập (Cox/Poisson) và cổng
    G6 đối chiếu họ với lượt chuoi_thoi_gian sẽ đỏ."""
    pp = BTTK.phuong_phap_sap4(_meta_its())
    assert pp and "PMID 27283160" in pp and "PMID 34454418" in pp
    assert HD.ho_mo_hinh(pp) == {"its"}
    assert BTTK.phuong_phap_sap4({"gate_params": {"G1": {}}}) is None  # không khai biến thể ⇒ không ghi đè


def test_run_g4_auto_dung_phuong_phap_sap4_cua_bien_the():
    import inspect  # noqa: PLC0415

    import run_g4_auto as G4  # noqa: PLC0415

    nguon = inspect.getsource(G4.generate)
    dong = [d.strip() for d in nguon.splitlines() if "phuong_phap_sap4(" in d and not d.strip().startswith("#")]
    assert dong and dong[0].startswith("main_method = BT.phuong_phap_sap4("), dong


def _v_its() -> dict:
    return {"outcome": KC, "time_col": "thang_thu", "exposure": PN, "its": True}


def test_script_g6_its_dong_thi_hanh_la_gls_corar1_reml():
    """Script R của họ «its»: sau khi bật dòng thi hành, mô hình chính là `nlme::gls(… corAR1 …, method = "REML")`
    liền một biểu thức (dấu ◆ ở DÒNG ĐẦU — đặt ở dòng sau thì bộ bật chỉ bỏ chú thích `method = "REML")` và R hỏng cú
    pháp)."""
    s = G6.R_ANALYSIS_MAP_FUNC("cohort", _v_its(), 48, 0.05, 0.8, 10, "MD")
    assert s == G6._r03_its_with_vars(_v_its())
    chay = G6.bat_dong_thi_hanh(s)
    tt = [d for d in chay.splitlines() if d.strip() and not d.lstrip().startswith("#")]
    i = next(k for k, d in enumerate(tt) if "nlme::gls(" in d)
    bieu_thuc = tt[i] + tt[i + 1]
    assert "corAR1(form = ~ its_t)" in bieu_thuc and 'method = "REML")' in tt[i + 1]
    assert bieu_thuc.count("(") == bieu_thuc.count(")")
    assert any("its_tx <-" in d and "(n0 + 1)" in d for d in tt)  # gốc thời gian của β3 = điểm sau đầu tiên
    assert any("order(" in d for d in tt)  # sắp chuỗi theo thời điểm trước khi đánh số
    assert G6Q._ho_mo_hinh_script("\n".join(G6Q._dong_thi_hanh(chay)))[0] == "its"
    assert G6Q._ho_mo_hinh_script("\n".join(G6Q._dong_thi_hanh(s))) == []  # bản chưa bật: chỉ là chú thích


def test_nhanh_its_dung_truoc_nhanh_md_cua_thuan_tap():
    v = dict(_v_its(), its=False, covariates=[])
    assert "nlme::gls(" not in G6.R_ANALYSIS_MAP_FUNC("cohort", v, 48, 0.05, 0.8, 10, "MD")


def test_khung_bang_its_co_he_so_phan_doan():
    chu = json.dumps(G6.TABLE_SHELLS_ITS, ensure_ascii=False)
    for k in ("β1", "β2", "β3", "ρ"):
        assert k in chu, k


# ── thước đo «its_*» của bản diễn giải
def _tom(tmp_path: Path, loai: str, dt: dict) -> SimpleNamespace:
    (tmp_path / "G6_analysis_summary.json").write_text(
        json.dumps({"loai_dac_thu": loai, "dac_thu": dt}), encoding="utf-8", newline="\n")
    return SimpleNamespace(out=tmp_path, kb=KB)


_DT = {"muc": {"uoc": 9.7, "CI_95": [5.1, 14.3], "p": 0.0004},
       "doc": {"uoc": 0.21, "CI_95": [-0.1, 0.52], "p": 0.17},
       "doc_truoc": {"uoc": 0.14, "CI_95": [0.02, 0.26], "p": 0.03}}


@pytest.mark.parametrize("lay,khoa", [("its_muc", "muc"), ("its_doc", "doc"), ("its_doc_truoc", "doc_truoc")])
def test_its_doc_dung_khoa_engine(tmp_path, lay, khoa):
    assert lay in TV.TronVong.THUOC_DO
    u = TV.TronVong._uoc_luong(_tom(tmp_path, "chuoi_thoi_gian", _DT), lay, "G6")
    x = _DT[khoa]
    assert u == {"uoc": x["uoc"], "ci": x["CI_95"], "p": x["p"], "nguon": "G6_analysis_summary.json", "so_le": 2}


@pytest.mark.parametrize("loai,dt", [
    ("kinh_te", _DT),  # khoá «muc» trùng tên ở phân tích khác ⇒ không đọc
    ("chuoi_thoi_gian", {"muc": {"uoc": 9.7, "CI_95": [5.1, None], "p": 0.01}}),
    ("chuoi_thoi_gian", {}),
])
def test_its_khong_xanh_gia(tmp_path, loai, dt):
    assert not TV.TronVong._uoc_luong(_tom(tmp_path, loai, dt), "its_muc", "G6")


# ── độ khớp của kịch bản
def test_kich_ban_khop_giua_g1_g3_va_bo_sinh():
    g1 = KB["pi"]["G1"]["bien_the_thiet_ke"]
    g3 = KB["pi"]["G3"]
    ts = g1["co_mau"]["tham_so"]
    assert g1["ma"] == "interrupted_time_series" and KB["thiet_ke"] == "cohort"
    assert g1["so_diem_truoc"] == g1["so_diem_sau"] == CT["so_diem_truoc"] == BTK.CHUOI_THOI_GIAN["so_diem_truoc"]
    assert ts["sd"] == g3["sd"] == CT["sd"] and ts["rho"] == CT["rho"]
    assert ts["hieu_ung"] == g3["effect_size"] == CT["muc"]
    assert g3["confirmed_n"] == N  # điểm thời gian, không bù bỏ cuộc
    assert "48 điểm thời gian" in g1["co_mau"]["ket_qua"]
    # bộ tính G3 trả số điểm TỐI THIỂU đạt lực 80% (24 trước giữ nguyên, số điểm sau nhỏ nhất); kịch bản khai 24 + 24
    kq = G3.ap_co_mau_bien_the(_meta_its(), "cohort", g3["alpha"], g3["power"], 0.0, 100)["ket_qua"]
    assert kq["don_vi"] == "diem_thoi_gian" and kq["n_truoc"] == CT["so_diem_truoc"]
    assert kq["n"] <= g3["confirmed_n"]


def test_dac_ta_g6_chinh_va_do_nhay_dung_khoa_engine():
    """Đặc tả G6 của phân tích chính đủ ĐÚNG ba khoá engine ITS đòi (thiếu/thừa ⇒ chay_sap_g6 chặn); phân tích độ nhạy
    18 tháng đầu lọc bằng thời điểm, kế thừa đặc tả chính."""
    g6 = KB["ho_so_tron_vong"]["g6"]
    chinh = next(a for a in g6 if (a.get("tham_so") or {}).get("loai_dac_thu") == "chuoi_thoi_gian")
    ts = {k: v for k, v in chinh["tham_so"].items() if k != "loai_dac_thu"}
    assert set(ts) == set(P.LOAI["chuoi_thoi_gian"])
    assert (ts["outcome"], ts["thoi_diem"], ts["sau_can_thiep"]) == (KC, "thang_thu", PN)
    dn = next(a for a in g6 if a.get("id") == "DN_18_thang")
    assert dn.get("ke_thua") and dn["tham_so"] == {"loc": f"thang_thu <= {CT['so_diem_truoc'] + 18}"}


# ── G3: đơn vị của N là ĐIỂM THỜI GIAN — không bù bỏ cuộc, không «người», một chuỗi
# Lượt dựng nền trực tuyến 04/12/2026 lộ ra: A4 in «Tỷ lệ bỏ cuộc dự kiến | 20% | [CẦN BÁC SĨ XÁC NHẬN]», «cỡ mẫu cuối =
# 40 người», đòi «Bác sĩ xác nhận tỷ lệ dropout»; cổng REVIEW G3-AUTO-08 «thiếu nguồn: tỷ lệ bỏ cuộc dự kiến» và
# G3-AUTO-09 «n_per_group×2=80 ≠ n_total=40»; đề cương nộp hội đồng ghi «Số người phân tích được … 40 người».
@pytest.fixture(scope="module")
def bt_its() -> dict:
    g3 = KB["pi"]["G3"]
    return G3.ap_co_mau_bien_the(_meta_its(), "cohort", g3["alpha"], g3["power"], 0.2, 100)


def _a4(bt_its: dict, bien_the) -> str:
    return G3.generate_artifact(
        "ZZCANARY-ITS-KIEM", "chuỗi thời gian", "cohort", "Thuần tập — chuỗi thời gian ngắt quãng", 0.05, 0.8, 10.0,
        "MD", bt_its["n_per_group"], bt_its["n_total"], bt_its["n_adjusted"], 0.2, bt_its["formula"],
        [(0.8, [60, 40, 30])], [0.8, 1.0, 1.2], 0.3, "2026-12-04", 4.0, confirmed_n=N, bien_the=bien_the)


def test_a4_its_dem_diem_thoi_gian_khong_bu_bo_cuoc(bt_its):
    n = bt_its["n_total"]
    assert bt_its["n_adjusted"] == n and bt_its["ket_qua"]["don_vi"] == "diem_thoi_gian"
    a = _a4(bt_its, bt_its["ket_qua"])
    assert "| Tỷ lệ bỏ cuộc dự kiến | không áp dụng |" in a and "bỏ cuộc dự kiến | 20%" not in a
    assert f"**{n} điểm thời gian**" in a and f"**{N}** điểm thời gian" in a
    assert f"cần tối thiểu {n} điểm thời gian" in a and f"CHỐT = {N} điểm thời gian" in a
    assert "người mỗi nhóm" not in a and "cỡ mẫu cuối" not in a and "người tham gia" not in a
    assert "TRƯỚC khi bù 20% dropout" not in a and "tổng số điểm thời gian (không bù bỏ cuộc" in a
    assert "Bác sĩ xác nhận tỷ lệ dropout" not in a and "tự tương quan ρ" in a
    assert "Độ lệch chuẩn sai số đổi mới của chuỗi (σ)" in a
    # đối chứng: thiết kế không có biến thể điểm thời gian vẫn in bỏ cuộc như cũ
    b = _a4(bt_its, None)
    assert "bỏ cuộc dự kiến | 20%" in b and "Bác sĩ xác nhận tỷ lệ dropout" in b and "người mỗi nhóm" in b


def test_checkpoint_g3_its_khong_mang_ty_le_bo_cuoc():
    """Checkpoint là nguồn G4 §12 và đề cương đọc «dự trù x% mất theo dõi» — khớp DÒNG THI HÀNH của main."""
    dong = [d.strip() for d in inspect.getsource(G3.main).splitlines()]
    assert '"dropout": None if diem_tg else dropout, "formula_used": formula_used, "p_event": p_event,' in dong
    assert 'and bien_the_g3["ket_qua"].get("don_vi") == "diem_thoi_gian")' in dong


def _cp_its(bt_its: dict, **them) -> dict:
    cp = {"design_code": "cohort", "effect_val": 10.0, "effect_type": "MD", "sd": 4.0, "alpha": 0.05, "power": 0.8,
          "dropout": 0.2, "n_total": bt_its["n_total"], "n_per_group": bt_its["n_per_group"],
          "n_adjusted": bt_its["n_adjusted"], "bien_the_co_mau": bt_its["ket_qua"]}
    cp.update(them)
    return cp


def _cham_g3(tmp_path: Path, cp: dict, meta: dict) -> dict:
    kq = G3Q.evaluate_g3_quality(study="ZZCANARY-ITS-KIEM", checkpoint=cp, artifact_path=tmp_path / "A4.md",
                                 g0_checkpoint={}, g1_checkpoint={}, meta=meta)
    return {c["id"]: c for c in kq["automatic_criteria"]}


def test_cong_g3_its_khong_doi_nguon_bo_cuoc_va_dung_so_nhom_bo_tinh(tmp_path, bt_its):
    meta = _meta_its()
    meta["gate_params"]["G3"] = {"alpha": 0.05, "power": 0.8}
    # dropout số (PI ghim / checkpoint cũ) — cổng vẫn không đòi nguồn vì N là điểm thời gian, không bù bỏ cuộc
    tc = _cham_g3(tmp_path, _cp_its(bt_its), meta)
    assert "khớp tính lại sống" in tc["G3-AUTO-04"]["evidence"]
    assert "bỏ cuộc" not in tc["G3-AUTO-08"]["evidence"]
    assert "n_per_group×" not in tc["G3-AUTO-09"]["evidence"]
    # đối chứng: cùng số nhưng không có biến thể ⇒ cổng vẫn đòi nguồn bỏ cuộc và bắt N mỗi nhóm × 2 ≠ N tổng
    cp0 = {k: v for k, v in _cp_its(bt_its).items() if k != "bien_the_co_mau"}
    tc0 = _cham_g3(tmp_path, cp0, {"gate_params": {"G3": {"alpha": 0.05, "power": 0.8}}})
    assert "tỷ lệ bỏ cuộc dự kiến" in tc0["G3-AUTO-08"]["evidence"]
    assert f"n_per_group×2={2 * bt_its['n_per_group']}" in tc0["G3-AUTO-09"]["evidence"]


def test_doan_co_mau_de_cuong_its_dem_diem_thoi_gian(bt_its):
    n = bt_its["n_total"]
    cp = {"effect_type": "MD", "n_adjusted": n, "dropout": 0.2, "confirmed_n": N, "bien_the_co_mau": bt_its["ket_qua"]}
    ns = SimpleNamespace(meta=_meta_its(), thiet_ke="cohort", g1={}, g3={}, g3cp=cp, td=SDC.TrichDan({}, []),
                         s=lambda *a: "")
    van = " ".join(SDC.doan_co_mau(ns))
    assert f"Chuỗi cần tối thiểu {n} điểm thời gian" in van and "không bù mất theo dõi" in van
    assert f"chốt chuỗi {N} điểm thời gian" in van
    assert "Số người phân tích được" not in van and "mất theo dõi hoặc phiếu" not in van
    assert f"chốt cỡ mẫu {N} người" not in van


# ── G4-AUTO-16: SAP §18 ghi qua chuẩn hoá văn phong — nhãn có «—» vẫn phải khớp
# Lượt trọn vòng trực tuyến 04/12/2026 dừng ở G4: run_g4_auto đổi «Satterthwaite — Turner 2021» thành «Satterthwaite,
# Turner 2021» (vn_prose_style) còn kiem_sap tìm nhãn nguyên văn ⇒ «§18 thiếu dòng «Xử lý tự tương quan…»» dù dòng có
# mặt. Cùng lỗi với hai biến thể khác có nhãn chứa «—» (MR, scoping review).
@pytest.mark.parametrize("ma", ["interrupted_time_series", "mendelian_randomization", "scoping_review"])
def test_kiem_sap_nhan_dong_sau_chuan_hoa_van_phong(ma):
    bt = BTTK.BIEN_THE[ma]
    assert any("—" in nhan for _, nhan in bt["muc"])  # ca này chỉ có nghĩa khi nhãn có «—»
    khoi = {"ma": ma, "ly_do": "Lý do đã chốt", **{k: f"Nội dung {k}" for k, _ in bt["muc"]}}
    meta = {"gate_params": {"G1": {BTTK.KHOA_G1: khoi}}}
    sap = VPS.clean_generated_prose("\n".join(BTTK.muc_sap(meta)), keep_box=True)
    assert not [loi for loi in BTTK.kiem_sap(meta, sap) if "thiếu dòng «" in loi]
    # dạng nguyên văn (SAP biên tập tay) vẫn được nhận; dòng thật sự vắng vẫn bị bắt
    assert not [loi for loi in BTTK.kiem_sap(meta, "\n".join(BTTK.muc_sap(meta))) if "thiếu dòng «" in loi]
    nhan = next(n for _, n in bt["muc"] if "—" in n)
    thieu = "\n".join(d for d in sap.splitlines() if not d.startswith(f"- **{nhan.split(' (')[0]}"))
    assert any(f"thiếu dòng «{nhan}»" in loi for loi in BTTK.kiem_sap(meta, thieu))


# ── G6: định nghĩa thay thế của kết cục trên phân tích ĐẶC THÙ
# Lượt trọn vòng trực tuyến 3 (04/12/2026) dừng ở G6: mục DN_dinh_nghia_ha_tt_trung_binh mang `outcome_type` (tham số
# của run_stats_analysis) ⇒ chay_sap_g6 «tham số không áp dụng cho phân tích chuoi_thoi_gian: outcome_type», từ chối
# cả bộ đặc tả ⇒ G6 DRAFT, G6.5 sập KeyError 'its_muc'.
def _dong_ma_tran(kb_dong: tuple) -> dict:
    return {"vai_tro": kb_dong[2], "bien": kb_dong[3], "khai_niem": kb_dong[1], "kieu": kb_dong[4],
            "cong_cu": kb_dong[6]}


def test_dinh_nghia_thay_the_its_chi_mang_tham_so_cua_chuoi_thoi_gian():
    ds = DTT.tu_dong_ma_tran([_dong_ma_tran(r) for r in KB["bien_so"]["ma_tran"]])
    assert [(d["bien"], d["thay"], d["vai_thay"]) for d in ds] == [("ha_tt_trung_binh", KC, "ket_cuc_chinh")]
    chinh = next(a for a in KB["ho_so_tron_vong"]["g6"]
                 if (a.get("tham_so") or {}).get("loai_dac_thu") == "chuoi_thoi_gian")
    (pt,) = DTT.phan_tich_g6(ds, chinh["tham_so"])
    assert pt["tham_so"] == {**chinh["tham_so"], "outcome": "ha_tt_trung_binh"}
    # đúng tập khoá chay_sap_g6 nhận cho loại này (thừa một khoá ⇒ từ chối cả bộ đặc tả)
    assert set(pt["tham_so"]) <= {*P.LOAI["chuoi_thoi_gian"], *P.LOAI_TUY_CHON.get("chuoi_thoi_gian", ()),
                                  "loai_dac_thu", "loc"}


@pytest.mark.parametrize("ts, kieu, mong", [
    ({"loai_dac_thu": "chuoi_thoi_gian", "outcome": "y", "thoi_diem": "t", "sau_can_thiep": "s"}, "dem",
     {"loai_dac_thu": "chuoi_thoi_gian", "outcome": "y2", "thoi_diem": "t", "sau_can_thiep": "s"}),
    ({"loai_dac_thu": "chuoi_thoi_gian", "outcome": "y", "thoi_diem": "t", "sau_can_thiep": "s"}, "nhi_phan", None),
    ({"loai_dac_thu": "du_bao", "outcome": "y", "covariates": ["a"]}, "nhi_phan",
     {"loai_dac_thu": "du_bao", "outcome": "y2", "covariates": ["a"]}),
    ({"loai_dac_thu": "du_bao", "outcome": "y", "covariates": ["a"]}, "lien_tuc", None),
])
def test_dinh_nghia_thay_the_dac_thu_chi_thay_cung_kieu(ts, kieu, mong):
    """Phân tích đặc thù không có `outcome_type`: kết cục thay thế CÙNG kiểu ⇒ chỉ đổi cột; khác kiểu (chuỗi thời gian
    nhận giá trị liên tục, dự báo nhận biến cố nhị phân) ⇒ không dựng mục tự động (SAP §9 rơi vào «chờ làm tay»)."""
    d = {"bien": "y2", "kieu": kieu, "thay": "y", "vai_thay": "ket_cuc_chinh", "dinh_nghia": "căn cứ",
         "khai_niem": "k"}
    ra = DTT.phan_tich_g6([d], ts)
    assert [pt["tham_so"] for pt in ra] == ([mong] if mong else [])


# ── G6-AUTO-07: ITS không có hiệp biến cấp cá nhân
# Lượt trọn vòng 3 (chạy tiếp từ G6, 04/12/2026): bốn phân tích chạy và kiểm chéo R/SPSS khớp, nhưng A7 + 01/02 R vẫn in
# ô «Covariates | [xem SAP §5]» ⇒ G6-AUTO-07 giữ G6 ở DRAFT_NEEDS_HUMAN_PARAMETERS ⇒ G7–G10 BLOCKED.
def _v_its_day_du() -> dict:
    return dict(_v_its(), covariates=[], detection_log=[], subgroups=[])


def test_a7_va_script_its_khong_con_tham_so_cho_dien(tmp_path):
    v = _v_its_day_du()
    a7 = G6.generate_artifact("ZZ-ITS", "chuỗi thời gian", "cohort", "STROBE", N, 0.05, 0.8, 10, "MD", "PASS",
                              "2026-12-04", tmp_path, v, tham_so_sap={"seed": 20261115})
    for ten, van in (("A7", a7), ("01_cleaning.R", G6.make_r01_cleaning(v, "cohort")),
                     ("02_tables.R", G6.make_r02_tables(v, "cohort"))):
        assert not [m for m in G6Q._THAM_SO_KHUON_G6 if m.casefold() in van.casefold()], ten
    dong_cov = next(d for d in a7.splitlines() if d.startswith("| Covariates |"))
    assert "Không áp dụng" in dong_cov and "chuỗi tổng hợp" in dong_cov and "Nhân khẩu" not in dong_cov
    dong_kc = next(d for d in a7.splitlines() if d.startswith("| Kết cục chính (outcome) |"))
    assert "censored" not in dong_kc and "tổng hợp" in dong_kc


def test_nhan_hiep_bien_its_chi_khi_khong_khai_hiep_bien():
    assert G6._nhan_hiep_bien([], "cohort", its=True).startswith("Không áp dụng")
    assert G6._nhan_hiep_bien([], "cohort") == "[xem SAP §5]"  # thuần tập thường vẫn đòi điền
    assert G6._nhan_hiep_bien(["tuoi"], "cohort", its=True) == "tuoi"


# ── 04/12/2026 (lượt trọn vòng 3 — đề cương nộp còn lỗi K13/K15/K17/K20) ─────────────────────────────────────────────
import csv  # noqa: E402
import re  # noqa: E402

import doi_chieu_sai_lech_sap as DS  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: E402
import run_g10_assemble as G10A  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import tieu_chi_chuan_de_cuong as TCC  # noqa: E402


def _yt(ma: str, ten: str):
    """Yếu tố `ten` của mục STROBE `ma` (đề cương)."""
    return next(y for y in KCM._STROBE_TIEU_CHI[(ma, "chung")][3] if y.ten == ten)


def test_sap7_its_khong_cam_ket_kiem_dinh_tuong_tac():
    """Một chuỗi tổng hợp không có số hạng tương tác để kiểm — SAP §7 khuôn («Mô hình với interaction term») là cam kết
    không thực hiện được và bật điều kiện STROBE 7 «biến điều chỉnh tác động» ở đề cương nộp."""
    dong = BTTK.tuong_tac_sap7(_meta_its())
    assert dong and dong.startswith("Không áp dụng")
    assert BTTK.tuong_tac_sap7({"gate_params": {"G1": {}}}) is None  # không khai biến thể ⇒ giữ dòng khuôn
    import run_g4_auto as G4  # noqa: PLC0415

    nguon = [d.strip() for d in inspect.getsource(G4.generate).splitlines()
             if "Kiểm định tương tác" in d and not d.strip().startswith("#")]
    # dòng khuôn chung (không phải nhánh gộp/PLS-SEM) phải hỏi biến thể trước khi in «interaction term»
    assert any("BT.tuong_tac_sap7(hon_hop)" in d and "interaction term" in d for d in nguon), nguon


def test_dieu_kien_strobe7_khong_bat_tu_cau_phu_dinh_cua_its():
    """Điều kiện «biến điều chỉnh tác động» của STROBE 7 chỉ bật khi đề cương THẬT có kiểm định tương tác/nhóm nhỏ tiền
    định. Hai dòng SAP §7 của ITS (nhóm nhỏ + tương tác) đều là phủ định ⇒ không bật; dòng khuôn cũ thì bật."""
    khi = _yt("7", "biến điều chỉnh tác động").khi
    nho = dict(KB["ho_so_tron_vong"]["tra_loi_G4"])[r"nhom nho tien dinh"]
    moi = f"- **Nhóm nhỏ tiền định:** {nho}\n- **Kiểm định tương tác:** {BTTK.tuong_tac_sap7(_meta_its())}\n"
    assert not KCM.co_dieu_kien(khi, moi), moi
    assert KCM.co_dieu_kien(khi, "- **Kiểm định tương tác:** Mô hình với số hạng tương tác.\n")
    assert KCM.co_dieu_kien(khi, "- Nhóm nhỏ tiền định: Không có — chuỗi tổng hợp theo tháng.\n")


@pytest.mark.parametrize("mau, cau", [
    (_yt("3", "mục tiêu cụ thể").mau, "1. Ước lượng thay đổi mức của tỷ lệ kiểm soát huyết áp sau chương trình."),
    (TCC.MUC_TIEU_CU_THE, "- Ước lượng thay đổi độ dốc của tỷ lệ kiểm soát huyết áp."),
    (_yt("4", "tên thiết kế").mau, "Thiết kế chuỗi thời gian ngắt quãng hồi cứu trên hồ sơ điện tử."),
    (TBT.THIET_KE_QS, "We conducted an interrupted time series analysis."),
    (TBT.THIET_KE_QS, "Nghiên cứu chuỗi thời gian ngắt quãng."),
    (_yt("10", "cỡ mẫu cuối cùng").mau, "Chuỗi cần tối thiểu 48 điểm thời gian (24 trước + 24 sau)."),
    (TCC.CO_MAU_CUOI, "Tổng số 48 điểm thời gian."),
])
def test_k17_nhan_tu_ngu_cua_chuoi_thoi_gian_ngat_quang(mau, cau):
    """Mục tiêu «Ước lượng …», tên thiết kế «chuỗi thời gian ngắt quãng», cỡ mẫu đếm «điểm thời gian» là cách viết
    đúng của ITS (Turner 2021, PMID 34454418) — bộ kiểm cũ chỉ nhận người/hồ sơ và tên ba thiết kế quan sát cổ điển."""
    assert re.search(mau, cau, re.IGNORECASE | re.MULTILINE), (mau, cau)


def test_vancouver_bai_truoc_so_ghi_ma_bai():
    """Bài đăng trước số: PubMed có mã bài (e-locator) mà chưa có tập ⇒ NLM «năm:mã bài» (K13 so trang/mã bài với
    PubMed). Có tập thì giữ «năm;tập(số):trang»; không có mã bài thì chỉ năm."""
    md = {"status": "resolved", "title": "Một thử nghiệm.", "authors": ["Nguyen A"], "journal": "JAMA", "year": "2026",
          "pages": "e2624169"}
    assert " JAMA. 2026:e2624169. " in G10A._vancouver("43000001", md) + " "
    co_tap = G10A._vancouver("1", dict(md, volume="335", issue="4", pages="301-9"))
    assert " JAMA. 2026;335(4):301-9." in co_tap
    assert " JAMA. 2026. " in G10A._vancouver("1", dict(md, pages="")) + " "


def _ma_tran(bien: str) -> tuple:
    return next(d for d in KB["bien_so"]["ma_tran"] if d[3] == bien)


def test_record71_ket_cuc_va_mau_so_mang_danh_muc_ma():
    """RECORD 7.1: đề cương chọn quần thể bằng mã ICD-10 I10 thì bảng biến phải ghi danh mục mã cho kết cục/mẫu số lấy
    từ dữ liệu thường quy — cùng mã với tiêu chuẩn chọn."""
    yt = next(y for y in KCM._RECORD_TIEU_CHI["7.1"][3] if y.ten == "danh mục mã")
    assert any("ICD-10 I10" in t for t in KB["pi"]["G1"]["inclusion_criteria"])
    for bien in ("ty_le_kiem_soat", "so_benh_nhan"):
        assert re.search(yt.mau, _ma_tran(bien)[6], re.IGNORECASE) and "ICD-10 I10" in _ma_tran(bien)[6], bien


def test_sai_lech_its_neu_loai_va_bien_phap_cung_dong():
    """STROBE 9 (cùng dòng bảng): mỗi nguồn sai lệch nêu LOẠI (nhiễu · sai lệch đo lường · sai lệch chọn); ít nhất một
    dòng có cả biện pháp khống chế. K15: tổng hợp y văn không dùng «phần lớn» mà không nguồn."""
    nguon, bien_phap = _yt("9", "nguồn sai lệch cụ thể").mau, _yt("9", "biện pháp khống chế").mau
    bc = KB["pi"]["G1"]["bias_controls"]
    assert all(re.search(nguon, b["sai_lech"], re.IGNORECASE) for b in bc), [b["sai_lech"] for b in bc]
    assert any(re.search(bien_phap, b["sai_lech"] + " " + b["bien_phap"], re.IGNORECASE) for b in bc)
    dong = KB["ho_so_tron_vong"]["dac_ta_G10"]["literature_consensus"]
    assert "phần lớn" not in dong and "PMID 23989679" in dong


_SAP_ITS = """# SAP

### §8 ĐA SO SÁNH

- **Điều chỉnh:** Không điều chỉnh — một kết cục chính; định nghĩa thay thế và độ nhạy chỉ diễn giải thăm dò

### §9 PHÂN TÍCH ĐỘ NHẠY

- Định nghĩa thay thế của kết cục chính `ty_le_kiem_soat`: `ha_tt_trung_binh`. Huyết áp tâm thu trung bình hằng tháng.
- Giới hạn chuỗi sau can thiệp ở 18 tháng đầu (bỏ 6 tháng cuối)

### §18 YẾU TỐ RIÊNG CỦA BIẾN THỂ THIẾT KẾ

- **Sự kiện đồng thời:** ghi nhận theo tháng, độ nhạy giới hạn chuỗi sau ở 18 tháng đầu
"""


def test_doi_chieu_sai_lech_its_neo_dinh_nghia_thay_the_vao_sap9(tmp_path):
    """Biện pháp «Định nghĩa thay thế …» neo vào DÒNG SAP §9 khai định nghĩa thay thế của kết cục chính — không phải §8
    (đứng trước, chỉ nhắc cụm) và không để «[CẦN §]» (K20 DC-SAI-LECH SL-05 của lượt trọn vòng 3)."""
    s = "ZZTEST-ITS-SL"
    out = tmp_path / s
    out.mkdir()
    (out / f"G4_A5_SAP_FINAL_{s}.md").write_text(_SAP_ITS, encoding="utf-8", newline="\n")
    meta = {"gate_params": {"G1": {"bias_controls": KB["pi"]["G1"]["bias_controls"]}}}
    (out / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    ns = SimpleNamespace(out=out, study=s, _meta=lambda: meta, _NEO_PHAN_TICH=TV.TronVong._NEO_PHAN_TICH,
                         _tim_nguyen_van=TV.TronVong._tim_nguyen_van)
    TV.TronVong._ghi_doi_chieu_sai_lech_sap(ns)
    with (out / "_doi-chieu-sai-lech-sap.csv").open(encoding="utf-8") as fh:
        d = {r["sai_lech"]: r for r in csv.DictReader(fh)}
    do_luong = next(r for k, r in d.items() if k.startswith("Sai lệch đo lường"))
    assert do_luong["sap_muc"] == "§9" and do_luong["sap_neo"] == "Định nghĩa thay thế của kết cục chính", do_luong
    assert DS.kiem(out, s)["trang_thai"] == "DAT", DS.kiem(out, s)


# ── 05/12/2026 (lượt trọn vòng 4 — G10 DRAFT: «Yếu tố nhiễu: [CẦN BỔ SUNG]», thứ tự Vancouver) ────────────────────────
import co_mau_bien_the as CMBT  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402


def test_trich_dan_nhieu_pmid_mot_ngoac_khong_mat_pmid_sau():
    """«(Bernal 2017, PMID a; Turner 2021, PMID b)» — PMID sau dấu «;» từng bị bỏ cùng phần đuôi (câu phương pháp ITS
    của đề cương nộp mất Turner 2021). Nay đánh số đủ, gộp một ngoặc vuông."""
    td = SDC.TrichDan({"27283160": {}, "34454418": {}}, ["27283160", "34454418"])
    assert td.thay("Phương pháp (Bernal 2017, PMID 27283160; Turner 2021, PMID 34454418).") == "Phương pháp [1, 2]."
    assert td.thu_tu == ["27283160", "34454418"]
    # PMID chưa kiểm chứng trong cùng ngoặc: bỏ, giữ PMID đã kiểm
    td = SDC.TrichDan({"34454418": {}}, ["34454418"])
    assert td.thay("Câu (X 2020, PMID 9999999; Turner 2021, PMID 34454418).") == "Câu [1]."


def test_trich_dan_ngoac_long_danh_so_theo_thu_tu_doc():
    """Ngoặc lồng: phép thay xử lý ngoặc TRONG CÙNG trước — Bernal (đứng sau) từng nhận số nhỏ hơn Turner ⇒ đề cương
    nộp lệch thứ tự Vancouver (trục trich_dan_tong_quan LỆCH MỀM, G10-AUTO-11 REVIEW)."""
    td = SDC.TrichDan({"27283160": {}, "34454418": {}}, ["27283160", "34454418"])
    ra = td.thay("Cỡ mẫu (Turner 2021, PMID 34454418 (REML; mô hình Bernal 2017, PMID 27283160)).")
    assert td.thu_tu == ["34454418", "27283160"], ra
    so = [int(x) for x in re.findall(r"\d+", "".join(re.findall(r"\[[\d, ]+\]", ra)))]
    assert so == sorted(so), ra


def test_nguon_bo_tinh_its_khong_long_ngoac():
    """Nguồn bộ tính được bọc thêm một cặp ngoặc ở đề cương nộp — nguồn tự có ngoặc thì thành ngoặc lồng."""
    nguon = CMBT.NGUON_BO_TINH["interrupted_time_series"]
    assert "(" not in nguon and "PMID 34454418" in nguon and "PMID 27283160" in nguon
    td = SDC.TrichDan({"27283160": {}, "34454418": {}}, ["27283160", "34454418"])
    assert td.thay(f"Cỡ mẫu ({nguon}): mô tả.") == "Cỡ mẫu [1, 2]: mô tả."


def test_yeu_to_nhieu_g10_cua_its_tu_bien_the(tmp_path):
    """Mã chuỗi «cohort» không có hiệp biến ở ma trận G3 ⇒ đề cương thống nhất G10 từng in «Yếu tố nhiễu: [CẦN BỔ SUNG]»
    (G10-AUTO-09 placeholder). ITS kiểm soát nhiễu bằng thiết kế — rút từ sổ biến thể, đi trước mã chuỗi."""
    meta = {"design_code": "cohort", "gate_params": {"G1": {"design": "cohort",
                                                           BTTK.KHOA_G1: KB["pi"]["G1"]["bien_the_thiet_ke"]}}}
    ra = {}

    def dat(khoa, v, nguon):
        if v and khoa not in ra:
            ra[khoa] = (v, nguon)

    QD._theo_thiet_ke(tmp_path, "ZZTEST-ITS", meta, None, dat)
    assert ra["confounders"][0] == [BTTK.nhieu_g10(meta)] and ra["confounders"][0][0].startswith("Không hiệu chỉnh")
    assert BTTK.nhieu_g10({"gate_params": {"G1": {}}}) is None


# ── 05/12/2026 (lượt trọn vòng 4 — G6 «thiếu bắt buộc: forest_uoc_luong», Hình 2 G10 «Kaplan-Meier/forest plot HR») ──
import bieu_do_bao_cao as BBC  # noqa: E402
import hinh_g6 as HG6  # noqa: E402
import ve_bieu_do as VBD  # noqa: E402


def _chuoi_csv(p: Path, n_truoc: int = 12, n_sau: int = 12, bo: tuple = ()) -> Path:
    """Chuỗi tổng hợp một dòng mỗi tháng (mức nền 50, độ dốc 0,2; sau can thiệp +6 mức, +0,4 độ dốc)."""
    rng = random.Random(3)
    dong = ["thang,sau,ty_le"]
    for i in range(1, n_truoc + n_sau + 1):
        if i in bo:
            continue
        sau = int(i > n_truoc)
        y = 50 + 0.2 * i + sau * (6 + 0.4 * (i - n_truoc - 1)) + rng.gauss(0, 1)
        dong.append(f"{i},{sau},{y:.3f}")
    p.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    return p


def _ve_chuoi(csv_p: Path, ra: Path) -> int:
    return BBC.main(["chuoi-thoi-gian", "--du-lieu", str(csv_p), "--cot-thoi-diem", "thang", "--cot-sau", "sau",
                     "--cot-ket-cuc", "ty_le", "--ra", str(ra)])


def test_danh_muc_hinh_its_tu_bien_the():
    """ITS không có ước lượng thô/hiệu chỉnh ⇒ danh mục riêng: sơ đồ luồng + chuỗi thời gian (Bernal 2017, PMID
    27283160), không đòi forest_uoc_luong của thuần tập. Mẫu sơ đồ luồng: 05/12/2026 ITS có khuôn RIÊNG đếm điểm thời
    gian, tách trước/sau mốc can thiệp (khung đề cương đọc biến thể) — khoá chi tiết ở
    `tests/test_its_so_do_luong_20261205.py`."""
    assert BTTK.thiet_ke_hinh(_meta_its()) == "its"
    assert BTTK.thiet_ke_hinh({"gate_params": {"G1": {}}}) is None
    dm = VBD.DANH_MUC["its"]
    assert dm["bat_buoc"] == ["so_do_luong", "chuoi_thoi_gian"] and "forest_uoc_luong" not in dm["bat_buoc"]
    assert VBD.HINH["chuoi_thoi_gian"][:2] == ("bieu_do_bao_cao.py", "chuoi-thoi-gian")
    for hc in (False, True):
        assert VBD.mau_so_do_luong("its", hc) != VBD.mau_so_do_luong("cohort", hc)
        assert all(r["buoc"].startswith("Điểm thời gian") for r in VBD.mau_so_do_luong("its", hc))


def test_lenh_chuoi_thoi_gian_ve_dung_he_so_g6(tmp_path):
    """Lệnh dòng lệnh của hình ITS lấy β̂ từ ĐÚNG hàm phân tích G6 (cùng luật từ chối)."""
    import csv  # noqa: PLC0415

    csv_p = _chuoi_csv(tmp_path / "chuoi.csv")
    ra = tmp_path / "hinh" / "g6-chuoi"
    assert _ve_chuoi(csv_p, ra) == 0
    so = json.loads(ra.with_suffix(".json").read_text(encoding="utf-8"))
    with csv_p.open(encoding="utf-8", newline="") as fh:
        kq = P.chuoi_thoi_gian(list(csv.DictReader(fh)), "ty_le", "thang", "sau")
    assert so["loai"] == "chuoi_thoi_gian" and so["n_truoc"] == 12 and so["n"] == 24
    assert so["he_so"] == pytest.approx(kq["he_so"])
    assert BBC.main(["chuoi-thoi-gian", "--du-lieu", str(csv_p), "--ra", str(ra)]) == 3  # thiếu tên cột
    # thiếu một tháng giữa chuỗi ⇒ thời điểm không cách đều ⇒ bộ phân tích từ chối, không vẽ
    assert _ve_chuoi(_chuoi_csv(tmp_path / "hong.csv", bo=(5,)), tmp_path / "hinh" / "hong") == 2


def test_kiem_thu_muc_its_nhan_hinh_chuoi_khong_doi_forest(tmp_path):
    thu_muc = tmp_path / "bieu-bang"
    assert _ve_chuoi(_chuoi_csv(tmp_path / "chuoi.csv"), thu_muc / "g6-chuoi") == 0
    k = VBD.kiem_thu_muc(thu_muc, "its")
    assert "chuoi_thoi_gian" in k["da_co"] and k["thieu_bat_buoc"] == ["so_do_luong"] and not k["loi_tep"], k
    assert "forest_uoc_luong" in VBD.kiem_thu_muc(thu_muc, "cohort")["thieu_bat_buoc"]  # lý do cần danh mục riêng


def test_hinh_g6_chon_danh_muc_theo_bien_the(tmp_path):
    """Lượt 4: G6 của ITS kiểm hình theo mã chuỗi cohort ⇒ luôn «thiếu bắt buộc: forest_uoc_luong»."""
    d = tmp_path / "ZZTEST-ITS"
    d.mkdir()
    (d / "study_meta.json").write_text(json.dumps(_meta_its(), ensure_ascii=False), encoding="utf-8", newline="\n")
    k = HG6.sinh("ZZTEST-ITS", d, [], {}, "cohort")["kiem_danh_muc"]
    assert k["thiet_ke"] == "its" and "forest_uoc_luong" not in k["thieu_bat_buoc"], k
    d2 = tmp_path / "ZZTEST-COHORT"
    d2.mkdir()
    (d2 / "study_meta.json").write_text("{}", encoding="utf-8", newline="\n")
    assert HG6.sinh("ZZTEST-COHORT", d2, [], {}, "cohort")["kiem_danh_muc"]["thiet_ke"] == "cohort"


def test_hinh_2_g10_cua_its_la_chuoi_thoi_gian():
    """Đề cương thống nhất G10 của ITS từng ghi Hình 2 «Kaplan-Meier/forest plot HR» của mã chuỗi cohort."""
    cps = {"G1": {"design": {"internal_code": "cohort"}}}
    van = G10A.build_display_items(cps, _meta_its())
    assert "chuỗi thời gian ngắt quãng" in van and "Kaplan-Meier" not in van, van
    assert "Kaplan-Meier" in G10A.build_display_items(cps, {"gate_params": {"G1": {}}})
    assert BTTK.hinh_2_g10({"gate_params": {"G1": {}}}) is None


# ───────────── 05/12/2026 (lượt trọn vòng 5) — bản thảo G7 của ITS theo khuôn thuần tập người ─────────────
# `kiem_gia_lap_16 --kich-ban cohort_its` đỏ: bản thảo thiếu STROBE 6a «cách theo dõi», 12d «xử lý mất theo dõi», 14c
# «thời gian theo dõi», 15 «chỉ số tóm tắt theo thời gian»; bản thảo/G8/G9/G10 gọi thiết kế là «đoàn hệ (Cohort)»; §5
# in «N = 40 (bao gồm bù thất lạc chưa có thông tin) … Cần 40 người tham gia»; §1 Tuyển chọn «48 người» cho 48 tháng.
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import run_g1_auto as G1A  # noqa: E402
import run_g7_auto as G7  # noqa: E402

_NHAN_COHORT = "Nghiên cứu Đoàn hệ (Cohort)"


def _thu_muc_its(tmp_path, g1_them=None) -> Path:
    d = tmp_path / "ZZTEST-ITS-G7"
    d.mkdir()
    meta = _meta_its()
    meta["gate_params"]["G1"].update(g1_them or {})
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    return d


def test_nhan_thiet_ke_g1_theo_bien_the():
    d = {"primary": _NHAN_COHORT}
    G1A._ap_chuan_bao_cao_de_tai(d, "cohort", _meta_its())
    assert d["primary"] == BTTK.nhan_thiet_ke(_meta_its()) and "chuỗi thời gian ngắt quãng" in d["primary"], d
    d2 = {"primary": _NHAN_COHORT}
    G1A._ap_chuan_bao_cao_de_tai(d2, "cohort", {"gate_params": {"G1": {}}})
    assert d2["primary"] == _NHAN_COHORT  # không khai biến thể ⇒ nhãn mã chuỗi như cũ
    assert BTTK.nhan_thiet_ke({"gate_params": {"G1": {}}}) is None


def test_truc_tk01_khong_doi_co_phan_tich_khi_nhan_cua_bien_the(tmp_path):
    """ITS trên mã chuỗi cắt ngang có mục tiêu phân tích: nhãn G1 là của biến thể ⇒ TK-01 không đòi «có phân tích»."""
    d = _thu_muc_its(tmp_path, {"design": "cross_sectional",
                                "objectives": ["MT1 (phân tích): Đánh giá thay đổi tỷ lệ kiểm soát sau chương trình"]})
    (d / "G1_checkpoint.json").write_text(json.dumps(
        {"design": {"internal_code": "cross_sectional", "primary": BTTK.nhan_thiet_ke(_meta_its())}},
        ensure_ascii=False), encoding="utf-8", newline="\n")
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    kq = NQ._truc_mo_ta_thiet_ke(d, d.name, meta, "") or {}
    assert "có phân tích" not in kq.get("ghi_chu", "") and kq.get("muc") != NQ.MUC_CAN_XEM, kq


def test_doi_tuong_g7_co_cach_theo_doi_cua_chuoi(tmp_path):
    dong = G7._khoi_doi_tuong_g7(_thu_muc_its(tmp_path))
    td = [x for x in dong if x.startswith("*Cách theo dõi:*")]
    assert td and "khoảng đo" in td[0] and "không theo dõi từng người" in td[0], dong
    d2 = tmp_path / "khong-bien-the"
    d2.mkdir()
    (d2 / "study_meta.json").write_text("{}", encoding="utf-8", newline="\n")
    assert not any(x.startswith("*Cách theo dõi:*") for x in G7._khoi_doi_tuong_g7(d2))


def test_phuong_phap_g7_co_xu_ly_mat_theo_doi_cua_chuoi(tmp_path):
    ra = G7.khoi_chuan_bao_cao_g7(_thu_muc_its(tmp_path), "ZZTEST-ITS-G7", "cohort")
    mat = [x for x in ra["phuong_phap"] if x.startswith("*Xử lý mất theo dõi:*")]
    assert mat and "điểm thời gian" in mat[0] and "SAP" in mat[0], ra["phuong_phap"]


def _kq_chuoi() -> dict:
    he = lambda u: {"uoc": u, "se": 0.1, "df": 13.0, "CI_95": [u - 0.2, u + 0.2], "p": 0.5}  # noqa: E731
    return {"n_truoc": 24, "n_sau": 24, "rho": 0.08, "phuong_phap": "hồi quy phân đoạn",
            "doc_truoc": he(0.0691), "muc": he(16.1819), "doc": he(0.0853), "doc_sau": he(0.1544)}


def test_ket_qua_g6_its_co_thoi_gian_theo_doi_va_chi_so_tom_tat():
    ra = G7._khoi_dac_thu_g6("chuoi_thoi_gian", _kq_chuoi(), "G6_analysis_summary.json")
    van = "\n".join(ra)
    assert "Thời gian theo dõi của chuỗi: 24 điểm thời gian trước và 24 điểm thời gian sau" in van, van
    tt = [x for x in ra if x.startswith("Chỉ số tóm tắt theo thời gian:")]
    # số chép NGUYÊN VĂN tóm tắt G6 (dấu thập phân đổi ở bước văn phong sau)
    assert tt and all(re.search(x, tt[0]) for x in (r"0[.,]0691", r"0[.,]1544", r"16[.,]1819")), ra
    # dòng văn sau bảng phải cách bảng một dòng trống (không bị nhập vào bảng markdown)
    i = next(i for i, x in enumerate(ra) if x.startswith("Thời gian theo dõi"))
    assert ra[i - 1] == "" and ra[i - 2].startswith("| Độ dốc sau can thiệp"), ra


def test_k18_strobe15_thuan_tap_nhan_chi_so_tom_tat_theo_thoi_gian_co_so():
    mau = TBT._GHI_DE[("STROBE 2007", "15", "thuan_tap")]["yeu_to"][0].mau
    assert re.search(mau, "Chỉ số tóm tắt theo thời gian: độ dốc 0,0691 mỗi khoảng đo", re.I)
    assert not re.search(mau, "Chỉ số tóm tắt theo thời gian: [CẦN — độ dốc 1 và 2 từ G6]", re.I)
    assert not re.search(mau, "Chỉ số tóm tắt theo thời gian được trình bày ở bảng.", re.I)


def test_co_mau_g7_its_dem_diem_thoi_gian_khong_bu_bo_cuoc():
    g3 = {"bien_the_co_mau": {"ma": "interrupted_time_series", "don_vi": "diem_thoi_gian", "n": 40}}
    assert G7.don_vi_diem_g3(g3) and not G7.don_vi_diem_g3({"bien_the_co_mau": {"ma": "stepped_wedge"}})
    cau = G7.chi_tiet_co_mau_g7(40, "[CẦN — tỷ lệ bù thất lạc từ G3]", "α = 0,05 (hai phía)", 0.8, True)
    assert cau.startswith("N = 40 điểm thời gian (không bù bỏ cuộc") and "bù thất lạc" not in cau, cau
    assert G7.chi_tiet_co_mau_g7(40, "20%", "α = 0,05 (hai phía)", 0.8) == \
        "N = 40 (bao gồm bù thất lạc 20%), α = 0,05 (hai phía), power = 80%"  # thiết kế khác giữ nguyên câu cũ
    assert G7.don_vi_n_g7(True) == "điểm thời gian" and G7.don_vi_n_g7(False) == "người tham gia"


def test_tuyen_chon_g7_its_dem_diem_thoi_gian():
    k = {"nhanh": {"": [{"buoc": "Hồ sơ trong khung chọn mẫu", "n": 72, "loai": "chinh", "ly_do": []},
                        {"buoc": "Đưa vào phân tích", "n": 48, "loai": "chinh", "ly_do": []}]}}
    van = " ".join(G7.khoi_tuyen_chon_g7(k, "cohort", "điểm thời gian"))
    assert "48 điểm thời gian được đưa vào phân tích" in van and " người" not in van, van
    assert "48 người được đưa vào phân tích" in " ".join(G7.khoi_tuyen_chon_g7(k, "cohort"))


# ───────────── 05/12/2026 (khoảng hở 13) — Bảng 1 của chuỗi thời gian ngắt quãng theo GIAI ĐOẠN ─────────────
# Bản thảo lượt trọn vòng: «Bảng 1. Đặc điểm nền người tham gia (N = 48 — G6)» toàn ô «chưa có thông tin» — tóm tắt G6
# của ITS không có `table1` vì `bang1_dac_thu` không nhận loại «chuoi_thoi_gian».
_TS_CHUOI = {"outcome": "ty_le_kiem_soat", "thoi_diem": "thang_thu", "sau_can_thiep": "sau_can_thiep"}
_LUA_GIAI_DOAN = "0, Trước chương trình | 1, Sau khi bắt đầu chương trình"


def _df_chuoi():
    import pandas as pd  # noqa: PLC0415

    return pd.DataFrame({"record_id": [f"R{i:04d}" for i in range(1, 9)], "thang_thu": list(range(1, 9)),
                         "sau_can_thiep": [0] * 4 + [1] * 4, "so_benh_nhan": [270, 271, 220, 294, 280, 265, 300, 290],
                         "ty_le_kiem_soat": [47.5, 43.3, 41.9, 46.3, 55.0, 57.1, 58.2, 60.4],
                         "ha_tt_trung_binh": [145.4, 144.8, 145.9, 146.3, 140.2, 139.8, 138.5, 137.9]})


def test_bang1_g6_its_theo_giai_doan_khong_kiem_dinh(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "_doc_df_khoa", lambda study, can, loc=None: (_df_chuoi(), tmp_path / "x.csv", {}))
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda study: tmp_path / "dt")
    t1 = P.bang1_dac_thu("ZZTEST-ITS", "chuoi_thoi_gian", dict(_TS_CHUOI))
    assert t1 is not None and not t1.get("error"), t1
    assert [int(g) for g in t1["groups"]] == [0, 1]
    assert {int(k): v for k, v in t1["n_per_group"].items()} == {0: 4, 1: 4}
    # bỏ định danh, cột thời điểm (chỉ số thứ tự), biến chia giai đoạn và kết cục chính (so ở bảng kết quả)
    assert [r["variable"] for r in t1["rows"]] == ["so_benh_nhan", "ha_tt_trung_binh"], t1["rows"]
    assert all(r.get("test") == P.KHONG_KIEM_DINH_CHUOI and r.get("p") is None for r in t1["rows"]), t1["rows"]
    assert "RCT" not in P.KHONG_KIEM_DINH_CHUOI and "hồi quy phân đoạn" in P.KHONG_KIEM_DINH_CHUOI
    assert len(P.KHONG_KIEM_DINH_CHUOI) <= 80
    # loại không có bảng đặc điểm mẫu riêng giữ nguyên (kinh tế)
    assert P.bang1_dac_thu("ZZTEST-ITS", "kinh_te", {}) is None


def test_nhan_nhom_bang1_its_theo_giai_doan():
    tom = {"loai_dac_thu": "chuoi_thoi_gian", "dac_ta_phan_tich": dict(_TS_CHUOI),
           "table1": {"n_per_group": {"0": 24, "1": 24}}}
    tu_dien = [{"variable": "sau_can_thiep", "choices": _LUA_GIAI_DOAN}]
    assert G7.nhan_nhom_bang1(tom, tu_dien) == {"0": "Trước chương trình", "1": "Sau khi bắt đầu chương trình"}
    # loại khác không có `group` ⇒ không tự lấy cột «sau can thiệp»
    assert G7.nhan_nhom_bang1({**tom, "loai_dac_thu": "du_bao"}, tu_dien) == {}


def _g6_chuoi_co_bang1() -> dict:
    t1 = {"n_per_group": {"0": 24, "1": 24}, "groups": ["0", "1"],
          "rows": [{"variable": "so_benh_nhan", "type": "continuous",
                    "gia_tri": {"0": "262.40 ± 21.30", "1": "271.80 ± 19.70"}, "p": None,
                    "test": P.KHONG_KIEM_DINH_CHUOI}]}
    tt = {"gate": "G6", "study": "ZZTEST-ITS", "loai_dac_thu": "chuoi_thoi_gian", "n_total": 48,
          "dac_ta_phan_tich": {"loai_dac_thu": "chuoi_thoi_gian", **_TS_CHUOI}, "dac_thu": _kq_chuoi(), "table1": t1}
    return {"hop_le": True, "tom_tat": tt, "nguon": "G6_analysis_summary.json",
            "van_ban": json.dumps(tt, ensure_ascii=False)}


def test_ket_qua_g7_its_bang1_dem_diem_thoi_gian_theo_giai_doan():
    kq = G7.dung_ket_qua_tu_g6(_g6_chuoi_co_bang1(), [{"variable": "sau_can_thiep", "choices": _LUA_GIAI_DOAN}])
    assert kq["da_dung"] and kq["bien_bang1"] == ["so_benh_nhan"], kq.get("ly_do")
    s2 = "\n".join(kq["s2"])
    assert "Số điểm thời gian theo nhóm (G6)" in s2 and "Số người" not in s2, s2
    # số chép NGUYÊN VĂN tóm tắt G6 (hiển thị dấu thập phân phẩy); nhãn không kiểm định trọn vẹn — ô G7 cắt ở 80 ký tự
    assert re.search(r"262[.,]40 ± 21[.,]30", s2) and P.KHONG_KIEM_DINH_CHUOI in s2, s2
    assert kq.get("nhan_nhom") == {"0": "Trước chương trình", "1": "Sau khi bắt đầu chương trình"}, kq.get("nhan_nhom")


def _kw_ban_thao(**them) -> dict:
    kw = dict(study="ZZTEST-ITS", topic="T", n_sr=1, n_rct=1, n_guideline=1, research_gaps=["k"], pmids=["11111111"],
              pmid_meta={}, design_code="cohort", design_primary="Nghiên cứu chuỗi thời gian ngắt quãng",
              reporting_std="STROBE", irb_number="[CẦN]", icf_version="[CẦN]", registration="[CẦN]", n_total=48,
              n_adjusted=40, alpha=0.05, power=0.8, effect_val=None, effect_type=None, formula_used="",
              g4_status="PENDING", g4_lock_date=None, target_journal="[CẦN]", word_limit=3500, run_date="2026-12-05")
    kw.update(them)
    return kw


def test_tieu_de_bang1_g7_its_la_dac_diem_cua_chuoi():
    m = G7.generate_manuscript(**_kw_ban_thao(don_vi_diem=True))
    assert "*Bảng 1. Đặc điểm của chuỗi theo giai đoạn (N = [CẦN KẾT QUẢ THẬT] điểm thời gian)*" in m
    assert "Đặc điểm nền người tham gia" not in m
    assert "*Bảng 1. Đặc điểm nền người tham gia (N = [CẦN KẾT QUẢ THẬT])*" in G7.generate_manuscript(**_kw_ban_thao())
    kq = G7.dung_ket_qua_tu_g6(_g6_chuoi_co_bang1(), [{"variable": "sau_can_thiep", "choices": _LUA_GIAI_DOAN}])
    m2 = G7.generate_manuscript(**_kw_ban_thao(don_vi_diem=True, ket_qua_g6=kq))
    assert "*Bảng 1. Đặc điểm của chuỗi theo giai đoạn (N = 48 điểm thời gian — G6)*" in m2, m2[:3000]
    assert "Đặc điểm nền người tham gia" not in m2


# ───────────── 05/12/2026 (lượt trọn vòng 6) — «…thiết kế này., N = 40…» ở §5 và Bàn luận ─────────────
# Mô tả bộ tính của biến thể (formula_used) kết thúc bằng câu đầy đủ, rồi bị nối «, N = …» / «: N = …».
_CONG_THUC_CAU = "bộ tính của biến thể chuỗi thời gian ngắt quãng — chỉ để đối chiếu, KHÔNG dùng cho thiết kế này."


def test_bo_cham_cuoi_g7_mot_dau_cham():
    assert G7.bo_cham_cuoi_g7("thiết kế này. ") == "thiết kế này"
    assert G7.bo_cham_cuoi_g7("còn tiếp...") == "còn tiếp..." and G7.bo_cham_cuoi_g7("") == ""
    assert G7.bo_cham_cuoi_g7("công thức Fleiss") == "công thức Fleiss"


def test_co_mau_g7_khong_noi_dau_cham_voi_dau_phay():
    m = G7.generate_manuscript(**_kw_ban_thao(don_vi_diem=True, formula_used=_CONG_THUC_CAU))
    assert "thiết kế này, N = 40 điểm thời gian" in m and "này., " not in m, m[m.find("§5"):m.find("§5") + 600]
    hai = G7.diem_manh_tu_du_kien_g7(n_adjusted=40, formula_used=_CONG_THUC_CAU, sample_size_detail="N = 40",
                                     effect_text="MD = 10", g3_n_chot=None, design_code="cohort", bias_controls=None,
                                     tom_tat_g6=None, sap_tom_tat=None)
    van = " ".join(hai)
    assert "thiết kế này: N = 40" in van and "này.:" not in van, van
