"""Chốt chống lệch lặp lại giữa đặc tả phân tích G6, kế hoạch phân tích (SAP, G4) và bộ biến (G3/G5) — 22/12/2026.

Lời bác sĩ: «đặc tả BTM lệch kế hoạch phân tích vấn đề này hay xảy ra mặc dù đã xây dựng và báo cáo tất cả vấn đề phải
đồng bộ xuyên cổng. Giải quyết đừng để các vấn đề đã sửa lại bị lặp đi lặp lại». Mỗi nhóm test giữ một nguyên nhân gốc:
R1 hợp đồng SAP của đề tài chưa ký lần nào không lập lại được · R2 hợp đồng cũ làm mọi phép so bị bỏ qua âm thầm ·
R3 không chốt nào ở lúc commit · R4 thay mã băm SAP bằng tay là hết đỏ · R5 bộ biến lên form lặp mà đặc tả giữ số ô cũ ·
R6 không phép so nào cho cụm, quy tắc ít cụm và biến của mô hình gán đa trị. Dữ liệu GIẢ, không PII.
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import chay_sap_g6 as CS6  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import neo_bam as NB  # noqa: E402
import neo_xuyen_cong as NXC  # noqa: E402

M = "de-tai-thu-neo"
COT_TD = ["Variable / Field Name", "Form Name", "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
          "Text Validation Type OR Show Slider Number", "Text Validation Min", "Text Validation Max", "Identifier?",
          "Branching Logic (Show field only if...)", "Field Annotation"]  # fmt: skip
COT_PS = ["ten_bien", "nhan", "kieu", "dinh_nghia", "bien_nguon", "quy_tac_ma_thieu", "dung_o", "nguon", "cong_thuc",
          "lap_k", "nhan_gia_tri", "nguoi_duyet"]  # fmt: skip
CAU_CUM = ("Sai số chuẩn vững theo cụm (cluster-robust), cụm là `bac_si` (người thiếu mã bác sĩ là một cụm riêng); "
           "quy tắc: dưới 20 cụm, hoặc một cụm chiếm hơn một nửa mẫu ⇒ dùng sai số chuẩn vững ở cấp người bệnh.")
CAU_GAN = "Biến đưa vào mô hình imputation: `kq`, `phoi_nhiem`, `tuoi`, `vao_truoc`."


def _sap(**doi: str) -> str:
    m = {"p4": "Hồi quy Poisson sửa đổi (modified Poisson) ước lượng PR của `kq` theo `phoi_nhiem`.",
         "p5": f"- **Hiệp biến:** `tuoi`.\n- **Cụm:** {CAU_CUM}", "p6": f"- {CAU_GAN}",
         "p9": "- **ĐN1 — mức creatinin:** thêm `tb_creat` vào mô hình.", **doi}
    return f"""# A5, SAP FINAL + SAP LOCK CERTIFICATE

## PHẦN 1, THÔNG TIN ĐỀ TÀI

| Mục | Nội dung |
|---|---|
| Thiết kế | Nghiên cứu cắt ngang |

## PHẦN 3, SAP 12 MỤC CUỐI

### §2 KẾT CỤC

- **Kết cục chính:** kết quả xấu. Biến `kq`

### §4 PHÂN TÍCH CHÍNH

- **Phương pháp:** {m['p4']}

### §5 HIỆU CHỈNH

{m['p5']}

### §6 DỮ LIỆU THIẾU

{m['p6']}

### §9 ĐỘ NHẠY

{m['p9']}

### §12 ALPHA + POWER

- **Alpha (two-sided):** 0.05

## PHẦN 5, SAP LOCK CERTIFICATE

```
╔══════════════════════════════════════╗
║  SAP LOCK CERTIFICATE                ║
╚══════════════════════════════════════╝
```
"""


QUY_TAC = {"toi_thieu": 20, "ty_le_lon_nhat": 0.5, "thieu_ma": "cum_rieng"}


def _phan_tich() -> list[dict]:
    chung = {"outcome": "kq", "group": "phoi_nhiem", "outcome_type": "poisson_pr", "cot_cum": "bac_si",
             "don_vi_phoi_nhiem": 1, "quy_tac_cum": dict(QUY_TAC), "n_imputations": 5,
             "bien_phu_tro_gan": ["vao_truoc"]}
    return [
        {"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "mô hình chính", "sap_neo": "Hồi quy Poisson sửa đổi",
         "tham_so": {**chung, "covariates": ["tuoi"]}},
        {"id": "dn1", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "thêm creatinin", "sap_neo": "ĐN1 — mức creatinin",
         "tham_so": {**chung, "covariates": ["tuoi", "tb_creat"]}},
    ]


def _csv(p: Path, cot: list[str], hang: list[dict]) -> None:
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cot, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(hang)


def _truong(ten: str, form: str = "goc", kieu: str = "number", nhanh: str = "", td: str = "10", mx: str = "") -> dict:
    return dict(zip(COT_TD, [ten, form, "text", ten, "", kieu, td if kieu != "date_ymd" else "", mx, "", nhanh, ""]))


def _git(goc: Path, *a: str) -> str:
    mt = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}  # chạy trong hook: không theo index của hook
    return subprocess.run(["git", "-C", str(goc), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, env=mt,
                          capture_output=True, text=True, encoding="utf-8").stdout


def _ghi_json(p: Path, v) -> None:
    p.write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _doc(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


@pytest.fixture
def goc(tmp_path, monkeypatch) -> Path:
    """Repo git tạm có một đề tài THẬT-giả (không khai synthetic_test), chưa ký cổng nào; đặc tả khớp SAP và bộ biến."""
    g = tmp_path / "repo"
    d = g / "exports" / M
    d.mkdir(parents=True)
    for k in [k for k in os.environ if k.startswith("GIT_")]:
        monkeypatch.delenv(k)
    monkeypatch.setattr(HD, "BASE", g)
    monkeypatch.setattr(NXC, "BASE", g)
    _ghi_json(d / "study_meta.json", {"design_code": "cross_sectional"})
    _csv(d / f"G5_REDCap_dictionary_{M}.csv", COT_TD, [
        _truong("record_id"), _truong("kq"), _truong("phoi_nhiem"), _truong("tuoi"), _truong("vao_truoc"),
        _truong("bac_si", kieu=""), {**_truong("so_lan_creat", td="0", mx="8"), COT_TD[5]: "integer"},
        _truong("creat_ngay", "ket_qua_creat", "date_ymd"), _truong("creat_gt", "ket_qua_creat")])
    _csv(d / "_nhom-lap.csv", ["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"], [
        {"nhom": "creat", "form": "ket_qua_creat", "truong_ngay": "creat_ngay", "so_o": "8",
         "truong_dem": "so_lan_creat"}])
    _csv(d / "_bien-phai-sinh.csv", COT_PS, [
        {"ten_bien": "co_creat", "kieu": "yesno",
         "cong_thuc": 'neu(dem_co_gt(ho("creat_{k}_gt", 1, "creat")) >= 1, 1, 0)'},
        {"ten_bien": "tb_creat", "kieu": "yesno", "cong_thuc": "neu(co_creat == 1, 1, 0)"}])
    (d / HD.ten_sap(M)).write_text(_sap(), encoding="utf-8", newline="\n")
    (g / NB.THU_MUC_NEO).mkdir(parents=True)
    _ghi_json(g / NB.THU_MUC_NEO / f"{M}.json", {"so_cai": {"n": 0, "bam": NB.bam_so_cai([], 0)}})
    _git(g.parent, "init", "-q", str(g))
    _git(g, "config", "ebm.cayChinh", str(g))
    _git(g, "add", "-A", "-f")
    _git(g, "commit", "-q", "-m", "goc")
    assert HD.ghi(M)[0] == 0
    _ghi_dac_ta(d, _phan_tich())
    return g


def _ghi_dac_ta(d: Path, phan_tich: list[dict], sha: str | None = None) -> dict:
    sap = d / HD.ten_sap(M)
    dt = {"nguon_sap": sap.name, "sha256_sap": sha or HD.bam_sap(sap.read_text(encoding="utf-8")),
          "phan_tich": phan_tich, "nguoi_duyet": ""}
    _ghi_json(d / NXC.TEP_DAC_TA, dt)
    return dt


def _d(g: Path) -> Path:
    return g / "exports" / M


def _doi_sap(d: Path, cu: str, moi: str) -> None:
    p = d / HD.ten_sap(M)
    s = p.read_text(encoding="utf-8")
    assert s.count(cu) == 1, (cu, s.count(cu))
    p.write_text(s.replace(cu, moi), encoding="utf-8", newline="\n")


def _khoi_tao(g: Path) -> Path:
    NXC.ghi(_d(g), M, khoi_tao=True, ly_do="soát từng phân tích với SAP lần đầu")
    return _d(g)


def _loi(d: Path) -> list[str]:
    return NXC.cham_de_tai(d, M)


# ─────────────────────────── đề tài khớp thì xanh, thiếu dấu neo thì đỏ ───────────────────────────
def test_de_tai_khop_chi_thieu_dau_neo_roi_xanh(goc):
    loi = _loi(_d(goc))
    assert len(loi) == 1 and "thiếu G6_NEO_XUYEN_CONG_" in loi[0], loi
    assert _loi(_khoi_tao(goc)) == []


def test_de_tai_tong_hop_khong_doi_dau_neo_nhung_co_tep_thi_van_cham(goc):
    d = _d(goc)
    _ghi_json(d / "study_meta.json", {"design_code": "cross_sectional", "study_kind": "synthetic_test"})
    assert NXC.ap_dung_cho(d) is False and _loi(d) == []
    NXC.ghi(d, M, khoi_tao=True, ly_do="soát từng phân tích với SAP lần đầu")
    ps = _phan_tich()
    ps[1]["tham_so"]["n_imputations"] = 6
    _ghi_dac_ta(d, ps)
    assert any("dn1: mục đặc tả đã sửa" in x for x in _loi(d))


@pytest.mark.parametrize("noi_dung", ["{hỏng", '{"schema": "khac/v1"}', json.dumps(
    {"schema": NXC.SCHEMA, "study": "de-tai-khac", "phan_tich": {}})])
def test_tep_dau_neo_hong_hay_cua_de_tai_khac_la_loi(goc, noi_dung):
    d = _khoi_tao(goc)
    (d / NXC.ten_tep(M)).write_text(noi_dung, encoding="utf-8", newline="\n")
    assert any("hỏng hoặc sai schema/đề tài" in x for x in _loi(d))


# ─────────────────────────── R1: đề tài chưa ký lần nào lập lại được hợp đồng SAP ───────────────────────────
def test_chua_ky_co_chung_minh_thi_lap_lai_hop_dong(goc):
    d = _d(goc)
    _doi_sap(d, "`tuoi`.\n- **Cụm", "`tuoi` tính theo năm.\n- **Cụm")
    assert HD.doc(d, M)[1]
    assert HD.chung_minh_chua_ky(M, d)[0] is True
    assert HD.ghi(M)[0] == 0 and HD.doc(d, M)[1] == []


def _neo_mot_ban_ghi(g):
    _ghi_json(g / NB.THU_MUC_NEO / f"{M}.json", {"so_cai": {"n": 1, "bam": "0" * 64}})
    _git(g, "add", "-A", "-f")
    _git(g, "commit", "-q", "-m", "neo có bản ghi")


def _neo_bam_sai(g):
    _ghi_json(g / NB.THU_MUC_NEO / f"{M}.json", {"so_cai": {"n": 0, "bam": "0" * 64}})
    _git(g, "add", "-A", "-f")
    _git(g, "commit", "-q", "-m", "neo băm sai")


def _khong_neo(g):
    _git(g, "rm", "-q", f"{NB.THU_MUC_NEO}/{M}.json")
    _git(g, "commit", "-q", "-m", "bỏ neo")


def _chi_co_con_dau(g):
    _ghi_json(_d(g) / "approval_ledger.seal.json", {"seal": "x"})


def _khong_cay_chinh(g):
    _git(g, "config", "--unset", "ebm.cayChinh")


def _cay_chinh_khac(g):
    khac = g.parent / "khac"
    khac.mkdir()
    _git(g, "config", "ebm.cayChinh", str(khac))


@pytest.mark.parametrize("pha", [_neo_mot_ban_ghi, _neo_bam_sai, _khong_neo, _chi_co_con_dau, _khong_cay_chinh,
                                 _cay_chinh_khac])
def test_khong_chung_minh_duoc_chua_ky_thi_khong_dung_vao_sap(goc, pha):
    d = _d(goc)
    _doi_sap(d, "`tuoi`.\n- **Cụm", "`tuoi` tính theo năm.\n- **Cụm")
    pha(goc)
    truoc = (d / HD.ten_sap(M)).read_bytes()
    ok, vi_sao = HD.chung_minh_chua_ky(M, d)
    assert ok is False and vi_sao
    assert HD.ghi(M)[0] == 1 and (d / HD.ten_sap(M)).read_bytes() == truoc


def test_so_cai_o_cay_chinh_chan_ca_khi_dang_o_worktree(goc, tmp_path):
    _ghi_json(_d(goc) / "approval_ledger.json", [{"gate_id": "G2", "decision": "APPROVED"}])
    wt = tmp_path / "wt" / "exports" / M
    wt.mkdir(parents=True)
    assert HD.chung_minh_chua_ky(M, wt, goc)[0] is False


# ─────────────────────────── R2: hợp đồng cũ không còn che các phép so ───────────────────────────
def test_hop_dong_cu_khong_che_phep_so_voi_sap(goc):
    d = _khoi_tao(goc)
    _doi_sap(d, "- **ĐN1 — mức creatinin:** thêm `tb_creat` vào mô hình.",
             "- **ĐN1 — mức creatinin:** thêm `tb_creat` vào mô hình.\n"
             "- **ĐN2 — bỏ nhóm nhỏ:** loại nhóm dưới 10 người.")
    loi = _loi(d)
    assert any(x.startswith("hợp đồng SAP:") for x in loi)
    assert any("có phân tích chưa vào đặc tả" in x and "ĐN2" in x for x in loi), loi
    hd, loi_hd = HD.doc_de_so(d, M)
    assert hd["tam"] is True and loi_hd  # bản tạm luôn đi kèm lỗi hợp đồng
    assert CS6.kiem_dac_ta(d, _doc(d / NXC.TEP_DAC_TA))["hop_dong_sap"] is None  # không bao giờ là hợp đồng để chạy


def test_hop_dong_hop_le_thi_khong_phai_ban_tam(goc):
    hd, loi = HD.doc_de_so(_d(goc), M)
    assert loi == [] and "tam" not in hd


# ─────────────────────────── R4: đổi SAP thì đỏ ĐÚNG mục, không sửa mã băm cho qua được ───────────────────────────
def test_cau_sap_doi_chi_do_phan_tich_neo_vao_no_va_dong_dau_dung_muc(goc):
    d = _khoi_tao(goc)
    sha_cu = _doc(d / NXC.TEP_DAC_TA)["sha256_sap"]
    _doi_sap(d, "thêm `tb_creat` vào mô hình.", "thêm `tb_creat` vào mô hình, bỏ người lọc máu.")
    assert HD.ghi(M)[0] == 0
    # thay sha256_sap bằng tay (cách làm cũ) KHÔNG làm hết đỏ
    _ghi_dac_ta(d, _phan_tich())
    lech = NXC.kiem(d, M)["lech"]
    assert list(lech) == ["dn1"] and "bỏ người lọc máu" in lech["dn1"][0] and "cũ §9" in lech["dn1"][0]
    _ghi_dac_ta(d, _phan_tich(), sha=sha_cu)
    kq = NXC.ghi(d, M, da_soat=["dn1"], ly_do="đọc lại ĐN1: thêm điều kiện lọc máu, đã sửa")
    assert kq["con_lech"] == {} and kq["cap_nhat_sha"] is True and _loi(d) == []
    moc = _doc(d / NXC.ten_tep(M))["phan_tich"]
    assert "lọc máu" in moc["dn1"]["ly_do"] and "lần đầu" in moc["chinh"]["ly_do"]


def test_sha_sap_chi_cap_nhat_khi_khong_con_muc_lech(goc):
    d = _khoi_tao(goc)
    sha_cu = _doc(d / NXC.TEP_DAC_TA)["sha256_sap"]
    _doi_sap(d, "thêm `tb_creat` vào mô hình.", "thêm `tb_creat` vào mô hình, bỏ người lọc máu.")
    _doi_sap(d, "ước lượng PR của `kq`", "ước lượng tỷ số hiện mắc (PR) của `kq`")
    assert HD.ghi(M)[0] == 0
    kq = NXC.ghi(d, M, da_soat=["dn1"], ly_do="đọc lại ĐN1: thêm điều kiện lọc máu, đã sửa")
    assert list(kq["con_lech"]) == ["chinh"] and kq["cap_nhat_sha"] is False
    assert _doc(d / NXC.TEP_DAC_TA)["sha256_sap"] == sha_cu


def test_cau_sap_moi_khong_phan_tich_nao_neo_thi_do_theo_muc(goc):
    d = _khoi_tao(goc)
    _doi_sap(d, "- **Hiệp biến:** `tuoi`.", "- **Hiệp biến:** `tuoi`.\n- Báo hệ số phóng đại phương sai cho mọi biến.")
    assert HD.ghi(M)[0] == 0
    _ghi_dac_ta(d, _phan_tich())
    lech = NXC.kiem(d, M)["lech"]
    assert list(lech) == ["§5"] and "hệ số phóng đại" in lech["§5"][0]
    NXC.ghi(d, M, da_soat=["§5"], ly_do="câu báo cáo VIF không đổi phân tích nào")
    assert _loi(d) == []


def test_bo_cau_sap_khong_neo_cung_phai_soat(goc):
    d = _khoi_tao(goc)
    _doi_sap(d, "- **Hiệp biến:** `tuoi`.\n", "")
    assert HD.ghi(M)[0] == 0
    _ghi_dac_ta(d, _phan_tich())
    assert "câu SAP đã bỏ" in NXC.kiem(d, M)["lech"]["§5"][0]


def test_cat_cau_khong_cat_so_thap_phan_va_ma_muc():
    assert NXC.cac_cau("Dùng ngưỡng 0.05 theo mục 2.6.1.  Báo cáo KTC 95%.") == [
        "Dùng ngưỡng 0.05 theo mục 2.6.1.", "Báo cáo KTC 95%."]


def test_neo_vat_qua_hai_cau_lay_ca_hai():
    sap = {"4": ["Mô hình chính.", "Poisson sửa đổi."]}
    assert NXC.cau_cua_neo(sap, "chính. Poisson") == [("4", "Mô hình chính."), ("4", "Poisson sửa đổi.")]


# ─────────────────────────── R5: bộ biến đổi thì đỏ đúng phân tích dùng nó (kể cả qua dây công thức) ─────────────────
def _sua_csv(p: Path, cot: str, khoa: str, doi: dict) -> None:
    with p.open(encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        hang, ten = list(r), list(r.fieldnames)
    dong = [h for h in hang if h[cot] == khoa]
    assert len(dong) == 1
    dong[0].update(doi)
    _csv(p, ten, hang)


@pytest.mark.parametrize("tep, cot, khoa, doi", [
    ("_nhom-lap.csv", "nhom", "creat", {"so_o": "9"}),  # số ô form lặp
    (f"G5_REDCap_dictionary_{M}.csv", COT_TD[0], "creat_gt", {COT_TD[6]: "20"}),  # cận của biến nguồn
    ("_bien-phai-sinh.csv", "ten_bien", "co_creat",  # công thức biến trung gian
     {"cong_thuc": 'neu(dem_co_gt(ho("creat_{k}_gt", 1, "creat")) >= 2, 1, 0)'}),
])
def test_bien_nguon_doi_thi_do_dung_phan_tich_dung_no(goc, tep, cot, khoa, doi):
    d = _khoi_tao(goc)
    _sua_csv(d / tep, cot, khoa, doi)
    lech = NXC.kiem(d, M)["lech"]
    assert list(lech) == ["dn1"] and lech["dn1"] == ["định nghĩa biến đã đổi: tb_creat"], lech


@pytest.mark.parametrize("tep, cot, khoa, doi", [
    ("_nhom-lap.csv", "nhom", "creat", {"ghi_chu": "ghi chú mới"}),
    ("_bien-phai-sinh.csv", "ten_bien", "co_creat", {"nhan": "nhãn mới", "nguoi_duyet": "PI:X:2026-12-22:abc"}),
    (f"G5_REDCap_dictionary_{M}.csv", COT_TD[0], "tuoi", {"Field Label": "Tuổi (năm)"}),
])
def test_doi_nhan_va_loi_duyet_khong_lam_do_gia(goc, tep, cot, khoa, doi):
    d = _khoi_tao(goc)
    _sua_csv(d / tep, cot, khoa, doi)
    assert _loi(d) == []


def test_them_bo_sua_muc_dac_ta_deu_phai_soat(goc):
    d = _khoi_tao(goc)
    ps = _phan_tich()
    ps[0]["tham_so"]["n_imputations"] = 6
    ps[1] = {**ps[1], "id": "dn1_moi"}
    _ghi_dac_ta(d, ps)
    lech = NXC.kiem(d, M)["lech"]
    assert lech == {"chinh": ["mục đặc tả đã sửa sau lần soát"], "dn1_moi": ["phân tích MỚI trong đặc tả, chưa soát"],
                    "dn1": ["phân tích đã BỎ khỏi đặc tả, chưa soát"]}
    NXC.ghi(d, M, da_soat=["chinh", "dn1", "dn1_moi"], ly_do="đổi số bộ gán và tên mục, đã đọc lại")
    assert _loi(d) == []


@pytest.mark.parametrize("bieu_thuc, do", [
    ('so_lan_creat > dem_co_gt(ho("creat_{k}_gt", 1, 4))', True),  # đúng dạng lỗi BTM: 4 trong 8 ô
    ('so_lan_creat > dem_co_gt(ho("creat_{k}_gt", 1, 8))', False),
])
def test_dac_ta_doc_it_o_hon_form_lap_la_loi(goc, bieu_thuc, do):
    ds = [{"id": "mo", "tham_so": {"loai_bo_sung": "x", "cau_hinh": {"su_kien": [bieu_thuc]}}}]
    loi = CS6.kiem_o_form_lap(_d(goc), ds)
    assert bool(loi) is do, loi
    if do:
        assert "mo: " in loi[0] and "creat: 8 ô" in loi[0]


def test_so_o_form_lap_duoc_cham_trong_kiem_dac_ta(goc):
    """Nối dây: lỗi phải tới `kiem_dac_ta`, không chỉ ở hàm riêng."""
    d = _khoi_tao(goc)
    ps = _phan_tich()
    ps[1]["tham_so"]["loc"] = 'dem_co_gt(ho("creat_{k}_gt", 1, 4)) > 0'
    _ghi_dac_ta(d, ps)
    assert any("creat: 8 ô" in x for x in _loi(d)), _loi(d)


def test_khong_doc_duoc_tu_dien_thi_bao_khong_do_duoc_so_o(goc):
    (_d(goc) / f"G5_REDCap_dictionary_{M}.csv").unlink()
    ds = [{"id": "mo", "tham_so": {"loc": 'dem_co_gt(ho("creat_{k}_gt", 1, 8)) > 0'}}]
    loi = CS6.kiem_o_form_lap(_d(goc), ds)
    assert len(loi) == 1 and "không đo được số ô" in loi[0]


# ─────────────────────────── bản kế hoạch phân tích dẫn xuất để nộp ───────────────────────────
def test_ban_dan_xuat_phai_khai_va_do_khi_sap_hay_ban_do_doi(goc):
    d = _d(goc)
    ten = f"KE_HOACH_PHAN_TICH_THONG_KE_{M}.md"
    (d / ten).write_text("bản nộp\n", encoding="utf-8", newline="\n")
    _khoi_tao(goc)
    assert NXC.kiem(d, M)["lech"] == {ten: ["bản dẫn xuất từ SAP chưa khai dấu neo"]}
    NXC.ghi(d, M, dan_xuat=[ten], ly_do="đã đọc bản nộp cạnh SAP")
    assert _loi(d) == []
    (d / ten).write_text("bản nộp sửa\n", encoding="utf-8", newline="\n")
    assert NXC.kiem(d, M)["lech"] == {ten: ["bản nộp đã sửa sau lần soát với SAP"]}
    NXC.ghi(d, M, dan_xuat=[ten], ly_do="đã đọc lại bản nộp cạnh SAP")
    _doi_sap(d, "- **Hiệp biến:** `tuoi`.", "- **Hiệp biến:** `tuoi`. Báo thêm VIF.")
    assert HD.ghi(M)[0] == 0
    assert NXC.kiem(d, M)["lech"][ten] == ["SAP đã đổi sau khi dựng bản này — sửa bản nộp theo SAP hiện tại"]
    (d / ten).unlink()
    assert NXC.kiem(d, M)["lech"][ten] == ["bản dẫn xuất đã khai nhưng không còn tệp"]


# ─────────────────────────── đóng dấu mù bị từ chối, không ghi gì ───────────────────────────
@pytest.mark.parametrize("goi, chu", [
    ({"da_soat": ["chinh"], "ly_do": "ngắn"}, "--ly-do"),
    ({"da_soat": ["chinh"], "ly_do": "mục này có lệch gì đâu"}, "mục không lệch"),
    ({"da_soat": ["khong_co"], "ly_do": "mục này không có trong đặc tả"}, "không tồn tại"),
    ({"ly_do": "không nêu mục nào để đóng dấu"}, "không nêu mục nào"),
    ({"khoi_tao": True, "ly_do": "lập lại cả tệp cho nhanh"}, "đã có"),
    ({"dan_xuat": ["../study_meta.json"], "ly_do": "tệp ngoài thư mục đề tài"}, "không có trong thư mục"),
])
def test_tu_choi_dong_dau_mu(goc, goi, chu):
    d = _khoi_tao(goc)
    truoc = (d / NXC.ten_tep(M)).read_bytes()
    with pytest.raises(NXC.TuChoi, match=chu):
        NXC.ghi(d, M, **goi)
    assert (d / NXC.ten_tep(M)).read_bytes() == truoc


def test_khong_dong_dau_khi_dac_ta_con_loi_khac_hay_hop_dong_cu(goc):
    d = _d(goc)
    ps = _phan_tich()
    del ps[1]["tham_so"]["quy_tac_cum"]
    _ghi_dac_ta(d, ps)
    with pytest.raises(NXC.TuChoi, match="đặc tả còn lỗi"):
        NXC.ghi(d, M, khoi_tao=True, ly_do="soát từng phân tích với SAP lần đầu")
    _ghi_dac_ta(d, _phan_tich())
    _doi_sap(d, "- **Hiệp biến:** `tuoi`.", "- **Hiệp biến:** `tuoi`. Báo thêm VIF.")
    with pytest.raises(NXC.TuChoi, match="hợp đồng SAP chưa hợp lệ"):
        NXC.ghi(d, M, khoi_tao=True, ly_do="soát từng phân tích với SAP lần đầu")
    assert not (d / NXC.ten_tep(M)).exists()


# ─────────────────────────── R3: chốt lúc commit và ở CI ───────────────────────────
def test_staged_cham_de_tai_co_tep_dang_stage(goc, capsys):
    d = _khoi_tao(goc)
    _git(goc, "add", "-A", "-f")
    _git(goc, "commit", "-q", "-m", "khớp")
    assert NXC.main(["kiem", "--staged"]) == 0 and capsys.readouterr().out == ""  # không tệp nào stage ⇒ im lặng
    _sua_csv(d / "_nhom-lap.csv", "nhom", "creat", {"so_o": "9"})
    assert NXC.main(["kiem", "--staged"]) == 0  # chưa stage gì ⇒ commit này không chạm đề tài
    _git(goc, "add", "-A", "-f")
    assert NXC.main(["kiem", "--staged"]) == 1
    assert "dn1: định nghĩa biến đã đổi" in capsys.readouterr().out
    # sửa đặc tả/dấu ở cây làm việc mà CHƯA git add ⇒ commit vẫn mang bản lệch ⇒ vẫn đỏ
    NXC.ghi(d, M, da_soat=["dn1"], ly_do="số ô form lặp tăng, công thức đọc trọn nhóm")
    assert NXC.main(["kiem", "--staged"]) == 1
    assert "chưa git add" in capsys.readouterr().out
    _git(goc, "add", "-A", "-f")
    assert NXC.main(["kiem", "--staged"]) == 0


def test_staged_khong_hieu_git_la_khong_do_duoc(tmp_path, monkeypatch):
    monkeypatch.setattr(NXC, "BASE", tmp_path)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    assert NXC.main(["kiem", "--staged"]) == 2


def test_pre_commit_goi_chot_neo_tren_dong_thi_hanh():
    dong = [x.strip() for x in (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8").splitlines()]
    thi_hanh = [x for x in dong if x and not x.startswith("#")]
    i = thi_hanh.index("python3 tools/neo_xuyen_cong.py kiem --staged")
    assert thi_hanh[i - 1] == "if [ -f tools/neo_xuyen_cong.py ]; then"
    assert thi_hanh[i + 1: i + 3] == ["MA_NEO=$?", 'if [ "$MA_NEO" -eq 1 ]; then']
    assert "exit 1" in thi_hanh[i + 3: i + 8]
    assert thi_hanh[i + 3: i + 8].index("exit 1") < thi_hanh[i + 3: i + 9].index('elif [ "$MA_NEO" -ne 0 ]; then')


# ─────────────────────────── R6: cụm, quy tắc ít cụm, biến của mô hình gán đa trị ───────────────────────────
def _hd(**doi) -> dict:
    return {"noi_dung": HD.rut_noi_dung(_sap(**doi))}


def test_doc_cum_va_quy_tac_cua_sap():
    assert CS6.cum_sap(_hd()) == {"cot": "bac_si", "quy_tac": QUY_TAC}
    assert CS6.cum_sap(_hd(p5="- Không dùng sai số chuẩn vững theo cụm `bac_si`.")) == {}
    assert CS6.cum_sap(_hd(p5="- Hiệp biến `tuoi`.")) == {}
    assert CS6.cum_sap(_hd(p5="- Sai số chuẩn vững theo cụm `phong`.")) == {"cot": "phong", "quy_tac": {}}


def _mot(**ts) -> list[dict]:
    goc_ts = _phan_tich()[0]["tham_so"]
    return [{"id": "a", "vai": "chinh", "tham_so": {k: v for k, v in {**goc_ts, **ts}.items() if v is not None}}]


@pytest.mark.parametrize("ts, chu", [
    ({}, None),
    ({"cot_cum": None, "quy_tac_cum": None}, "cot_cum = trống"),
    ({"cot_cum": "phong"}, "cot_cum = phong"),
    ({"quy_tac_cum": None}, "quy tắc cụm của SAP là"),
    ({"quy_tac_cum": {**QUY_TAC, "toi_thieu": 10}}, "quy tắc cụm của SAP là"),
])
def test_mo_hinh_phai_mang_dung_cum_va_quy_tac_cua_sap(ts, chu):
    loi = CS6.kiem_cum_sap(_mot(**ts), _hd())
    assert (loi == []) if chu is None else (len(loi) == 1 and chu in loi[0]), loi


def test_cum_cua_phan_tich_bo_sung_va_ngoai_le_co_neo():
    ch = {"outcome": "kq", "group": "phoi_nhiem", "covariates": ["tuoi"], "chia_nhom": ["tuoi"]}
    pt = {"id": "b", "vai": "do_nhay", "tham_so": {"loai_bo_sung": "poisson_chia_nhom", "cau_hinh": ch}}
    assert "cau_hinh.cum = trống" in CS6.kiem_cum_sap([pt], _hd())[0]
    ch.update(cum="bac_si", quy_tac_cum=dict(QUY_TAC))
    assert CS6.kiem_cum_sap([pt], _hd()) == []
    khac = {"id": "c", "tham_so": {"loai_bo_sung": "firth", "cau_hinh": {"cum": "bac_si"}}}
    assert "chưa thực hiện được quy tắc này" in CS6.kiem_cum_sap([khac], _hd())[0]
    bo = _mot(cot_cum=None, quy_tac_cum=None)
    bo[0]["sap_neo"] = "không hiệu chỉnh theo cụm bác sĩ"
    assert CS6.kiem_cum_sap(bo, _hd()) == []
    assert "SAP §4–§5 không nêu cụm" in CS6.kiem_cum_sap(_mot(), _hd(p5="- Hiệp biến `tuoi`."))[0]


@pytest.mark.parametrize("ts, chu", [
    ({}, None),
    ({"bien_phu_tro_gan": None}, "đưa `vao_truoc` vào mô hình gán đa trị"),
    ({"bien_phu_tro_gan": ["vao_truoc", "bac_si"]}, "khai bac_si mà SAP §6 không nêu"),
    ({"n_imputations": 0}, "không khai số bộ gán"),
    ({"bien_phu_tro_gan": None, "covariates": ["tuoi", "vao_truoc"]}, None),  # đã nằm trong mô hình phân tích
    ({"bien_phu_tro_gan": None, "n_imputations": 0}, None),
])
def test_mo_hinh_gan_phai_mang_du_bien_sap_neu(ts, chu):
    bien = {"kq", "phoi_nhiem", "tuoi", "vao_truoc", "bac_si"}
    loi = CS6.kiem_bien_gan_sap(_mot(**ts), _hd(), bien)
    assert (loi == []) if chu is None else (len(loi) == 1 and chu in loi[0]), loi


def test_do_nhay_doi_dinh_nghia_khong_doi_khai_bien_bi_thay():
    """Độ nhạy đổi định nghĩa phơi nhiễm: biến cũ đã bị thay ⇒ không đòi khai; kết cục phụ vẫn đòi."""
    bien = {"kq", "phoi_nhiem", "so_thang", "kq2", "tuoi", "vao_truoc"}
    hd = _hd(p6="- **Biến đưa vào mô hình imputation:** `kq`, `phoi_nhiem`, `tuoi`, `vao_truoc`.")
    chinh = {**_mot()[0], "id": "chinh", "vai": "chinh"}
    dn = {**_mot(group="so_thang")[0], "id": "dn", "vai": "do_nhay"}
    assert CS6.kiem_bien_gan_sap([chinh, dn], hd, bien) == []
    phu = {**dn, "id": "phu", "vai": "phu"}
    loi = CS6.kiem_bien_gan_sap([chinh, phu], hd, bien)
    assert len(loi) == 1 and loi[0].startswith("phu: SAP §6 đưa `phoi_nhiem`"), loi


def test_bien_bi_loc_thanh_hang_khong_doi_khai():
    """Độ nhạy «chỉ người không dùng chống đông»: biến đã lọc về một giá trị là hằng ⇒ không đòi khai vào mô hình gán;
    lọc theo khoảng hay có «or» thì biến vẫn thay đổi ⇒ vẫn đòi."""
    bien = {"kq", "phoi_nhiem", "chong_dong", "tuoi"}
    hd = _hd(p6="- **Biến đưa vào mô hình imputation:** `kq`, `phoi_nhiem`, `tuoi`, `chong_dong`.")
    dn = {**_mot(loc="tuoi >= 60 and chong_dong == 0", bien_phu_tro_gan=[])[0], "id": "dn", "vai": "do_nhay"}
    assert CS6.kiem_bien_gan_sap([dn], hd, bien) == []
    for loc in ("chong_dong >= 0", "chong_dong == 0 or tuoi >= 60", "tuoi == 60", None):
        loi = CS6.kiem_bien_gan_sap([{**dn, "tham_so": {**dn["tham_so"], "loc": loc}}], hd, bien)
        assert len(loi) == 1 and "`chong_dong`" in loi[0], (loc, loi)


def test_chot_cum_va_bien_gan_duoc_goi_trong_kiem_dac_ta(goc):
    d = _d(goc)
    ps = _phan_tich()
    del ps[0]["tham_so"]["quy_tac_cum"], ps[1]["tham_so"]["bien_phu_tro_gan"]
    loi = CS6.kiem_dac_ta(d, _ghi_dac_ta(d, ps), xet_neo=False)["loi"]
    assert len(loi) == 2 and loi[0].startswith("chinh: quy tắc cụm") and loi[1].startswith("dn1: SAP §6 đưa"), loi


@pytest.mark.parametrize("ts, chu", [
    ({"cot_cum": None}, "quy_tac_cum chỉ dùng kèm cot_cum"),
    ({"quy_tac_cum": {"toi_thieu": 1}}, "2–1000"),
    ({"quy_tac_cum": {"thieu_ma": "bo"}}, "cum_rieng"),
    ({"quy_tac_cum": {"la": 1}}, "không khoá khác"),
    ({"n_imputations": 0}, "bien_phu_tro_gan không có nghĩa"),
])
def test_tham_so_cum_va_bien_gan_sai_dang_bi_bat(goc, ts, chu):
    d = _d(goc)
    ps = _phan_tich()
    ps[0]["tham_so"] = _mot(**ts)[0]["tham_so"]
    assert any(chu in x for x in CS6.kiem_dac_ta(d, _ghi_dac_ta(d, ps))["loi"])
