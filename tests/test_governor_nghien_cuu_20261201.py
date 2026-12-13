# -*- coding: utf-8 -*-
"""RESEARCH GOVERNOR (01/12/2026) — hiến chương P→R→F + lượt giám sát mọi đề tài thật.

Bác sĩ (01/12/2026): «Hãy hoàn thiện dieu-phoi-nghien-cuu như một "Research Governor Agent" làm trung tâm điều phối
toàn bộ 10 cổng…» và «…mọi quyết định phải có khả năng giải thích và truy vết.»; cùng ngày yêu cầu hoàn thiện «Cơ chế
đánh giá tác động giữa các cổng (Impact Analysis), hệ thống chấm điểm chất lượng nghiên cứu (Scoring Engine) và Data
Governance».

Test khoá:
  • hiến chương THẬT truy nguyên đủ (agent mang đủ mã + nguyên văn; mọi công cụ có thật) và bộ kiểm bắt được từng loại
    vi phạm (đột biến từng tầng);
  • rào thẩm quyền: governor CHỈ gọi lệnh đo trong LENH_DUOC_GOI — ký, ghi, chụp sổ khoá, cờ --ghi đều bị từ chối;
  • phân loại mọi phát hiện vào đúng nhóm (vỡ khoá · việc hệ · chờ người · cổng chặn · chưa đo được), gồm ba công cụ
    mới (bảng điểm · quản trị dữ liệu · tác động); ⚪ không bao giờ thành «đã khoá hết»;
  • truy vết: mỗi lệnh đo một dòng vết (lệnh · mã · SHA-256 đầu ra), mỗi kết luận có lý do.
Bộ chạy lệnh được TIÊM (dữ liệu giả, ngoại tuyến) — không chạm đề tài thật trừ hai phép đọc danh sách đề tài thật.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402

ST = "de-tai-a"
CONG = [f"G{i}" for i in range(11)]


# ───────────────────────────────────────────────────────────────────────────── bộ chạy lệnh giả
def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False)


def _bdm(dang_mo="G2", can_ht="G2", khoa=("G0", "G1"), tai_lieu=None, ngoai=(), goi_ky=(), ma=None):
    """JSON giả của buoc_dang_mo — mang `ma_thoat` như công cụ thật (0 khoá hết · 1 có khâu mở · 2 có chỗ không đo)."""
    tai_lieu = set(tai_lieu if tai_lieu is not None else khoa)
    return {"khau_dang_mo": dang_mo, "khau_can_hoan_thien": can_ht,
            "ma_thoat": ma if ma is not None else (0 if dang_mo is None else 1),
            "cong": [{"gate": g, "da_khoa": g in khoa, "co_tai_lieu": g in tai_lieu or g in khoa} for g in CONG],
            "chua_lam_tiep": [], "khoa_ngoai_thu_tu": list(ngoai),
            "danh_sach_khoa": [{"thu_tu": i + 1, "gate": g, "vai": ["PI"], "status": "READY"}
                               for i, g in enumerate(goi_ky)]}


def _diem(cong=None, ma=None):
    cong = cong if cong is not None else [{"gate": "G0", "trang_thai": "DAT", "diem": 100.0}]
    dem = {t: sum(1 for r in cong if r["trang_thai"] == t) for t in
           ("CHUA_TOI", "CHUA_DAT", "CHUA_DO_DU", "CHO_NGUOI", "DAT")}
    rc = 1 if dem["CHUA_DAT"] else 2 if dem["CHUA_DO_DU"] else 0
    return (rc if ma is None else ma, _j({"cong": cong, "dem": dem, "diem_de_tai": None, "do_phu_cong": "1/1",
                                          "ly_do_diem_de_tai": "x"}), "")


def _qtdl(muc=None, ma=None):
    muc = muc if muc is not None else {f"D{i}": "DAT" for i in range(1, 7)}
    ds = [{"ma": k, "ten": f"miền {k}", "trang_thai": v, "chi_tiet": [f"chi tiết {k}"]} for k, v in muc.items()]
    tt = [m["trang_thai"] for m in ds]
    kl = ("CHUA_DAT" if "CHUA_DAT" in tt else "CHUA_DO_DU" if "CHUA_DO" in tt
          else "CAN_XEM" if "CAN_XEM" in tt else "DAT")
    rc = {"CHUA_DAT": 1, "CHUA_DO_DU": 2}.get(kl, 0)
    return (rc if ma is None else ma, _j({"ket_luan": kl, "muc": ds}), "")


def _tacdong(muc_do="CAO", ma=None, anh=None):
    anh = anh if anh is not None else [{"gate": "G3", "da_khoa": True, "chu_ky": []},
                                       {"gate": "G4", "da_khoa": False, "chu_ky": ["STATISTICIAN", "STATISTICIAN"]}]
    rc = {"THAP": 0, "TRUNG_BINH": 1, "CAO": 1}.get(muc_do, 2)
    return (rc if ma is None else ma, _j({"muc_do": muc_do, "anh_huong": anh, "trinh_tu": ["b1", "b2"]}), "")


def _mt(o=None, ma=None):
    """JSON giả của tam_nguyen_tac_de_cuong --json: `o` = {phần: {nguyên tắc: [(mã, trạng thái), …]}}; mã thoát như
    công cụ thật (1 có đỏ · 2 có ⚪ · 0 sạch)."""
    o = o or {}
    oo = {ph: {nt: {"trang_thai": "chua_do", "phep_do": [{"ma": m, "trang_thai": t, "chi_tiet": [f"ct {m}"]}
                                                         for m, t in ds]}
               for nt, ds in hang.items()} for ph, hang in o.items()}
    tt = [t for hang in o.values() for ds in hang.values() for _m, t in ds]
    tong = {"xanh": 5, "do": tt.count("do"), "chua_do": tt.count("chua_do"), "khong_ap_dung": 0}
    rc = 1 if tong["do"] else 2 if tong["chua_do"] else 0
    return (rc if ma is None else ma, _j({"tong": tong, "o": oo}), "")


def _lop(khoa, n=2, ma_thoat=0, trang_thai="DAT"):
    """Kết quả «sạch» (hoặc theo tham số) của một lớp hệ thống — đúng khuôn JSON của công cụ thật."""
    return (ma_thoat, _j({khoa: [{"ma": f"X-{i}", "trang_thai": trang_thai, "chi_tiet": []} for i in range(n)],
                          "ma_thoat": ma_thoat}), "")


def _mac_dinh():
    return {
        ("list_studies.py", None): (0, _j([{"study": ST, "recognized": True, "system": False}]), ""),
        ("buoc_dang_mo.py", None): (1, _j(_bdm()), ""),
        ("hoi_dong_cong.py", "trach-nhiem"): (0, _j({"agent_con_viec": [], "cho_nguoi": [], "chua_phan_cong": [],
                                                     "cho_cong_truoc": []}), ""),
        ("so_khoa.py", "kiem"): (0, "🟢 sổ khoá nguyên vẹn", ""),
        ("capa.py", "ds"): (0, "", ""),
        ("nhat_quan_xuyen_cong.py", None): (0, _j({"thong_so": [], "trang_thai_g10": "PASS"}), ""),
        ("hop_dong_sap.py", "kiem"): (0, _j({"hop_le": True}), ""),
        ("nguyen_tac_cong.py", "thong-bao"): (0, "[]", ""),
        ("nguyen_tac_cong.py", "ba-truc"): (0, _j({"cho_ky": True, "trang_thai": "DUOC_TRINH", "bam_ly_do": "b" * 64,
                                                   "theo_truc": {"khoa_hoc": [], "nguyen_tac": [],
                                                                 "chat_luong": []}}), ""),
        ("cham_diem_nghien_cuu.py", None): _diem(),
        ("quan_tri_du_lieu.py", None): _qtdl(),
        ("phan_tich_tac_dong.py", None): _tacdong(),
        ("tam_nguyen_tac_de_cuong.py", None): _mt(),
        # 03/12/2026 — bước 2: ⑧ chuẩn khoá gói ký · ⑭ kiểm toán chuẩn khoá (mặc định «sạch»)
        ("chuan_khoa.py", "kiem"): (0, _j({"ket": "DAT", "do": [], "chua_do": [], "bam": "c" * 64}), ""),
        ("chuan_khoa.py", "kiem-toan"): (0, _j({"khau": [], "dem": {}, "loi": [], "ket_luan": "DAT"}), ""),
        # 03/12/2026 — bước 4: ⑮ hiệu lực biện pháp khoá (mặc định «sạch»)
        ("so_khoa.py", "hieu-luc"): (0, _j({"ket": "DAT", "moc": "2026-12-03T13:00:00Z", "do": [], "viec_he": [],
                                            "loi": [], "truoc_moc": {}, "sau_moc": {}, "lap_lai_cung_loai": {}}), ""),
        ("kiem_chung_he_thong.py", "kiem"): _lop("yeu_cau"),
        ("giam_sat_agent.py", "kiem"): _lop("phep_giam_sat"),
        ("lop_quy_chuan.py", "kiem"): _lop("phep_do"),
        ("yeu_cau_hoan_thien.py", "kiem"): _lop("yeu_cau"),
        # 13/12/2026 — ⑯ rút bài sau phát hành (chỉ gọi khi G10 đã khoá; mặc định «còn hạn»)
        ("rut_bai_sau_phat_hanh.py", None): (0, _j({"ket": "CON_HAN", "ly_do": "còn hạn", "bai_rut": [],
                                                    "chua_kiem_duoc": []}), ""),
    }


class Chay:
    """Bộ chạy giả: trả kết quả theo (công cụ, lệnh con); ghi lại mọi lệnh đã gọi."""

    def __init__(self, **thay):
        self.bang = _mac_dinh()
        for k, v in thay.items():
            ten, _, con = k.partition("__")
            self.bang[(ten.replace("_py", ".py"), con.replace("_", "-") or None)] = v
        self.goi = []

    def __call__(self, lenh, giay):
        self.goi.append(list(lenh))
        con = lenh[1] if len(lenh) > 1 and not lenh[1].startswith("-") else None
        return self.bang[(lenh[0], con)]

    def da_goi(self, ten):
        return [x for x in self.goi if x[0] == ten]


def _do(cong_chan=None, **thay):
    return G.do_mot_de_tai(ST, Chay(**thay), [] if cong_chan is None else cong_chan)


def _mo_ta(kq, nhom, nguon=None):
    return [x["mo_ta"] for x in kq[nhom] if nguon is None or x["nguon"] == nguon]


# ───────────────────────────────────────────────────────────────────────────── HIẾN CHƯƠNG THẬT
def test_hien_chuong_that_khong_loi():
    kq = G.kiem_hien_chuong_tep()
    assert kq["loi"] == [], kq["loi"]
    assert kq["dem"]["nguyen_tac"] >= 12 and kq["dem"]["yeu_cau"] >= 21 and kq["dem"]["chuc_nang"] >= 17


def test_hien_chuong_phu_ba_cong_cu_research_os():
    hc = json.loads(G.TEP_HIEN_CHUONG.read_text(encoding="utf-8"))
    cong_cu_f = {c for f in hc["chuc_nang"] for c in f["cong_cu"]}
    do_r = {c for r in hc["yeu_cau"] for c in r["do_bang"]}
    for t in ("tools/phan_tich_tac_dong.py", "tools/cham_diem_nghien_cuu.py", "tools/quan_tri_du_lieu.py",
              "tools/governor_nghien_cuu.py"):
        assert t in cong_cu_f and t in do_r, t
    p10 = next(p for p in hc["nguyen_tac"] if p["ma"] == "P-10")
    assert "xem xét tác động" in p10["nguyen_van"]
    r19 = next(r for r in hc["yeu_cau"] if r["ma"] == "R-19")
    assert "P-10" in r19["tu_nguyen_tac"]


def test_so_phan_cong_co_du_cong_cu_governor_va_chot_kiem_ton_tai():
    so = json.loads(G.TEP_PHAN_CONG.read_text(encoding="utf-8"))["cong_cu"]
    for t, chot in (("governor_nghien_cuu.py", "tests/test_governor_nghien_cuu_20261201.py"),
                    ("phan_tich_tac_dong.py", "tests/test_phan_tich_tac_dong_20261201.py"),
                    ("cham_diem_nghien_cuu.py", "tests/test_cham_diem_nghien_cuu_20261201.py"),
                    ("quan_tri_du_lieu.py", "tests/test_quan_tri_du_lieu_20261201.py")):
        assert so[t]["chu"] == G.AGENT and chot in so[t]["chot_kiem"], t
        assert (ROOT / chot).is_file(), chot


# ───────────────────────────────────────────────────────────────────────────── HIẾN CHƯƠNG — đột biến
def _repo_gia(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "tools").mkdir(parents=True)
    for t in ("a.py", "b.py", G.TEN_CONG_CU):
        (repo / "tools" / t).write_text("x", encoding="utf-8", newline="\n")
    (repo / "config").mkdir()
    (repo / "config" / "nt.json").write_text("{}", encoding="utf-8", newline="\n")
    return repo


def _hc():
    return {"schema": G.SCHEMA_HIEN_CHUONG, "vai": {"agent": G.AGENT},
            "nguyen_tac": [{"ma": "P-01", "nguon": "KNT-01.1", "nguyen_van": "Mỗi quyết định phải có bằng chứng."},
                           {"ma": "P-02", "nguon": "NTD-00", "nguyen_van": "Đủ thông tin và xem xét tác động."},
                           {"ma": "P-03", "nguon": "KNT-03", "nguyen_van": None, "tham_chieu": "config/nt.json"}],
            "yeu_cau": [{"ma": "R-01", "noi_dung": "đo", "tu_nguyen_tac": ["P-01", "P-02", "P-03"],
                         "do_bang": ["tools/a.py", "../tools/goc.py"]}],
            "chuc_nang": [{"ma": "F-01", "ten": "f", "dap_ung": ["R-01"], "cong_cu": ["tools/b.py"]}],
            "tham_quyen": {"duoc": ["đo"], "khong": ["ký"]},
            "nhip": {"luot_tuan": {"tac_vu": "t", "cron": "0 7 * * 1", "toi_da_ngay": 8}}}


def _md(hc):
    return " ".join([*(x["ma"] for k in ("nguyen_tac", "yeu_cau", "chuc_nang") for x in hc[k]),
                     *(p["nguyen_van"] for p in hc["nguyen_tac"] if p.get("nguyen_van")),
                     G.TEN_CONG_CU, "research_governor.json"])


_LICH_KHOP = {"ky_vong": {"tac_vu": [{"id": "t", "cron": "0 7 * * 1"}]},
              "skill": "Bước 2: `~/.ebm-venv/bin/python medical-ebm-automation/tools/"
                       "governor_nghien_cuu.py luot --ghi`"}


def _kiem(tmp_path, hc=None, md=None, so_khoa="mac_dinh", ntd="mac_dinh", phan_cong="mac_dinh", goc_co_tools=True,
          lich="mac_dinh"):
    repo = _repo_gia(tmp_path)
    goc = tmp_path / "goc"
    if goc_co_tools:
        (goc / "tools").mkdir(parents=True)
        (goc / "tools" / "goc.py").write_text("x", encoding="utf-8", newline="\n")
    hc = _hc() if hc is None else hc
    so_khoa = {"bo": [{"muc": [{"ma": "KNT-01.1", "nguyen_van": "Mỗi quyết định phải có bằng chứng."}]}]} \
        if so_khoa == "mac_dinh" else so_khoa
    ntd = {"nguyen_tac": [{"ma": "NTD-00", "nguyen_van_bac_si": "Đủ thông tin và xem xét tác động."}]} \
        if ntd == "mac_dinh" else ntd
    phan_cong = {"cong_cu": {G.TEN_CONG_CU: {"chu": G.AGENT}}} if phan_cong == "mac_dinh" else phan_cong
    return G.kiem_hien_chuong(hc, repo=repo, goc=goc, agent_md=_md(_hc()) if md is None else md,
                              phan_cong=phan_cong, so_khoa_nt=so_khoa, ntd=ntd,
                              lich=_LICH_KHOP if lich == "mac_dinh" else lich)


def test_hien_chuong_gia_hop_le_khong_loi(tmp_path):
    kq = _kiem(tmp_path)
    assert kq["loi"] == [] and kq["chua_do"] == []


def _co(kq, doan):
    return any(doan in x for x in kq["loi"])


def test_nguyen_tac_khong_co_yeu_cau(tmp_path):
    hc = _hc()
    hc["yeu_cau"][0]["tu_nguyen_tac"] = ["P-01", "P-02"]
    assert _co(_kiem(tmp_path, hc), "P-03: nguyên tắc không có yêu cầu nào thực thi")


def test_yeu_cau_tro_nguyen_tac_khong_co(tmp_path):
    hc = _hc()
    hc["yeu_cau"][0]["tu_nguyen_tac"].append("P-99")
    assert _co(_kiem(tmp_path, hc), "trỏ nguyên tắc không có P-99")


def test_cong_cu_khong_ton_tai_la_loi(tmp_path):
    hc = _hc()
    hc["chuc_nang"][0]["cong_cu"] = ["tools/khong_co.py"]
    assert _co(_kiem(tmp_path, hc), "công cụ không tồn tại: tools/khong_co.py")


def test_cong_cu_repo_goc_vang_la_chua_do_khong_phai_dat(tmp_path):
    kq = _kiem(tmp_path, goc_co_tools=False)
    assert kq["loi"] == [] and any("../tools/goc.py" in x for x in kq["chua_do"])


def test_cong_cu_repo_goc_co_mat_ma_thieu_tep_la_loi(tmp_path):
    hc = _hc()
    hc["yeu_cau"][0]["do_bang"] = ["../tools/khong_co.py"]
    assert _co(_kiem(tmp_path, hc), "công cụ không tồn tại: ../tools/khong_co.py")


def test_yeu_cau_khong_co_chuc_nang(tmp_path):
    hc = _hc()
    hc["chuc_nang"][0]["dap_ung"] = ["R-77"]
    kq = _kiem(tmp_path, hc)
    assert _co(kq, "R-01: yêu cầu không có chức năng nào đáp ứng") and _co(kq, "trỏ yêu cầu không có R-77")


def test_ma_sai_khuon_va_trung(tmp_path):
    hc = _hc()
    hc["chuc_nang"].append(dict(hc["chuc_nang"][0]))
    hc["chuc_nang"].append({"ma": "F1", "ten": "x", "dap_ung": ["R-01"], "cong_cu": ["tools/b.py"]})
    kq = _kiem(tmp_path, hc)
    assert _co(kq, "mã trùng F-01") and _co(kq, "mã sai khuôn «F1»")


def test_nguyen_van_lech_so_khoa(tmp_path):
    hc = _hc()
    hc["nguyen_tac"][0]["nguyen_van"] = "Mỗi quyết định có thể bỏ bằng chứng."
    kq = _kiem(tmp_path, hc, md=_md(hc))
    assert _co(kq, "P-01: nguyên văn LỆCH KNT-01.1")


def test_nguyen_van_lech_ntd(tmp_path):
    kq = _kiem(tmp_path, ntd={"nguyen_tac": [{"ma": "NTD-00", "nguyen_van_bac_si": "khác"}]})
    assert _co(kq, "P-02: nguyên văn LỆCH NTD-00")


def test_so_khoa_vang_la_chua_do(tmp_path):
    kq = _kiem(tmp_path, so_khoa=None, ntd=None)
    assert kq["loi"] == [] and any("khoa-nguyen-tac" in x for x in kq["chua_do"]) \
        and any("NTD-00" in x for x in kq["chua_do"])


def test_agent_thieu_ma_hoac_nguyen_van(tmp_path):
    md = _md(_hc()).replace("R-01", "").replace("Đủ thông tin và xem xét tác động.", "")
    kq = _kiem(tmp_path, md=md)
    assert _co(kq, "agent không nhắc R-01") and _co(kq, "agent không chứa NGUYÊN VĂN P-02")


def test_agent_vang(tmp_path):
    repo = _repo_gia(tmp_path)
    kq = G.kiem_hien_chuong(_hc(), repo=repo, goc=tmp_path, agent_md=None, phan_cong={"cong_cu": {}},
                            so_khoa_nt=None, ntd=None)
    assert _co(kq, "không đọc được agent")


def test_so_phan_cong_sai_chu(tmp_path):
    kq = _kiem(tmp_path, phan_cong={"cong_cu": {G.TEN_CONG_CU: {"chu": "agent-khac"}}})
    assert _co(kq, f"sổ phân công: {G.TEN_CONG_CU} phải có chủ {G.AGENT}")


@pytest.mark.parametrize("tdn", [0, 15, "7", True, None])
def test_nhip_toi_da_ngay_sai(tmp_path, tdn):
    hc = _hc()
    hc["nhip"]["luot_tuan"]["toi_da_ngay"] = tdn
    assert _co(_kiem(tmp_path, hc), "toi_da_ngay phải là số nguyên 1–14")


def test_lich_nen_vang_la_chua_do_khong_phai_dat(tmp_path):
    for i, lich in enumerate((None, {"ky_vong": None, "skill": None})):
        kq = _kiem(tmp_path / str(i), lich=lich)
        assert kq["loi"] == [] and any("lich-nen-ky-vong" in x and "«t»" in x for x in kq["chua_do"])


def test_nhip_tuan_khong_co_trong_so_lich_nen(tmp_path):
    kq = _kiem(tmp_path, lich={**_LICH_KHOP, "ky_vong": {"tac_vu": [{"id": "khac", "cron": "0 7 * * 1"}]}})
    assert _co(kq, "nhịp tuần khai tác vụ «t» mà sổ lịch nền không có")


def test_nhip_tuan_cron_lech_so_lich_nen(tmp_path):
    kq = _kiem(tmp_path, lich={**_LICH_KHOP, "ky_vong": {"tac_vu": [{"id": "t", "cron": "0 8 * * 1"}]}})
    assert _co(kq, "cron nhịp tuần «0 7 * * 1» lệch sổ lịch nền «0 8 * * 1»")


def test_nhip_tuan_thieu_skill(tmp_path):
    assert _co(_kiem(tmp_path, lich={**_LICH_KHOP, "skill": None}), "không có sync/scheduled-tasks/t/SKILL.md")


def test_nhip_tuan_skill_khong_chay_lenh_luot(tmp_path):
    kq = _kiem(tmp_path, lich={**_LICH_KHOP, "skill": "`python3 tools/governor_nghien_cuu.py luot`"})
    assert _co(kq, "SKILL của t không chạy «governor_nghien_cuu.py luot --ghi»")


def test_hien_chuong_tep_doc_lich_that_tu_goc(tmp_path, monkeypatch):
    goc = tmp_path / "goc"
    tv = json.loads(G.TEP_HIEN_CHUONG.read_text(encoding="utf-8"))["nhip"]["luot_tuan"]
    (goc / "sync" / "scheduled-tasks" / tv["tac_vu"]).mkdir(parents=True)
    (goc / "sync" / "lich-nen-ky-vong.json").write_text(
        json.dumps({"tac_vu": [{"id": tv["tac_vu"], "cron": "1 1 * * 1"}]}), encoding="utf-8", newline="\n")
    (goc / "sync" / "scheduled-tasks" / tv["tac_vu"] / "SKILL.md").write_text(
        "`python3 x/" + G.LENH_LUOT_TUAN + "`", encoding="utf-8", newline="\n")
    kq = G.kiem_hien_chuong_tep(goc=goc)
    assert any("lệch sổ lịch nền «1 1 * * 1»" in x for x in kq["loi"]), kq["loi"]
    assert not any("SKILL" in x for x in kq["loi"]), kq["loi"]


def test_tham_quyen_thieu_khong(tmp_path):
    hc = _hc()
    hc["tham_quyen"]["khong"] = []
    assert _co(_kiem(tmp_path, hc), "tham_quyen phải khai")


def test_nguyen_tac_tham_chieu_khong_ton_tai(tmp_path):
    hc = _hc()
    hc["nguyen_tac"][2]["tham_chieu"] = "config/khong_co.json"
    assert _co(_kiem(tmp_path, hc), "P-03: không có nguyên văn và tham chiếu không tồn tại")


def test_hien_chuong_khong_phai_doi_tuong(tmp_path):
    assert G.kiem_hien_chuong([], repo=tmp_path, goc=tmp_path, agent_md="", phan_cong={}, so_khoa_nt=None,
                              ntd=None)["loi"]


# ───────────────────────────────────────────────────────────────────────────── RÀO THẨM QUYỀN
def test_danh_sach_lenh_duoc_goi_dung_tap_da_duyet():
    assert G.LENH_DUOC_GOI == frozenset({
        ("list_studies.py", None), ("buoc_dang_mo.py", None), ("nhat_quan_xuyen_cong.py", None),
        ("hop_dong_sap.py", "kiem"), ("so_khoa.py", "kiem"), ("capa.py", "ds"), ("nguyen_tac_cong.py", "thong-bao"),
        ("hoi_dong_cong.py", "trach-nhiem"), ("nguyen_tac_cong.py", "ba-truc"), ("cham_diem_nghien_cuu.py", None),
        ("quan_tri_du_lieu.py", None), ("phan_tich_tac_dong.py", None), ("tam_nguyen_tac_de_cuong.py", None),
        ("chuan_khoa.py", "kiem"), ("chuan_khoa.py", "kiem-toan"), ("so_khoa.py", "hieu-luc"),
        ("kiem_chung_he_thong.py", "kiem"), ("giam_sat_agent.py", "kiem"), ("lop_quy_chuan.py", "kiem"),
        ("yeu_cau_hoan_thien.py", "kiem"), ("rut_bai_sau_phat_hanh.py", None)})


@pytest.mark.parametrize("lenh", [
    ["approve_gate.py", "--study", ST, "--gate", "G4"],
    ["so_khoa.py", "chup", "--study", ST],
    ["so_khoa.py", "mo", "--study", ST],
    ["so_khoa.py", "phan-loai-mo", "--study", ST, "--stt", "1"],
    ["so_khoa.py", "hieu-luc", "--study", ST, "--ghi"],
    ["capa.py", "mo", "--study", ST],
    ["nguyen_tac_cong.py", "cho-qua", "--study", ST],
    ["buoc_dang_mo.py", "--study", ST, "--ghi"],
    ["quan_tri_du_lieu.py", "--study", ST, "--ap-dung"],
    ["cham_diem_nghien_cuu.py", "--study", ST, "--write"],
])
def test_goi_lenh_ngoai_tham_quyen_bi_tu_choi(lenh):
    chay = Chay()
    with pytest.raises(PermissionError):
        G._goi(chay, lenh, 10, [])
    assert chay.goi == []


def test_vet_ghi_lenh_ma_va_bam_dau_ra():
    vet = []
    G._goi(lambda lenh, giay: (1, "đầu ra đo", ""), ["so_khoa.py", "kiem", "--study", ST], 10, vet)
    assert vet[0]["lenh"] == f"python3 tools/so_khoa.py kiem --study {ST}" and vet[0]["ma"] == 1
    assert vet[0]["sha256_ra"] == hashlib.sha256("đầu ra đo".encode("utf-8")).hexdigest()
    assert isinstance(vet[0]["giay"], float)


def test_ma_nguon_governor_khong_goi_lenh_ghi():
    nguon = (ROOT / "tools" / G.TEN_CONG_CU).read_text(encoding="utf-8")
    for cam in ('"approve_gate.py"', '"cho-qua"', '"chup"', 'capa.py", "mo"', '"phan-loai-mo"'):
        assert cam not in nguon, cam


# ───────────────────────────────────────────────────────────────────────────── PHÂN LOẠI — công cụ sẵn có
def test_trach_nhiem_phan_viec_he_va_cho_nguoi():
    tn = {"agent_con_viec": [{"id": "G2-AUTO-1", "viec": "soạn ICF", "agent_chuan_bi": "dao-duc-dang-ky"}],
          "cho_nguoi": [{"id": "G2-HUMAN-1", "label": "IRB duyệt", "vai": "IRB"}],
          "chua_phan_cong": ["G2-X"], "cho_cong_truoc": [{"id": "G2-AUTO-2", "viec": "đợi G1"}]}
    kq = _do(hoi_dong_cong_py__trach_nhiem=(1, _j(tn), ""))
    he = _mo_ta(kq, "viec_he", "hoi_dong_cong")
    assert any("G2-AUTO-1" in x for x in he) and any("G2-X" in x for x in he)
    # 03/12/2026: việc chờ cổng tiền đề là ⏳ chờ tới lượt (điều phối cổng trước chịu trách nhiệm), không phải 🤖.
    assert not any("G2-AUTO-2" in x for x in he)
    assert any("G2-AUTO-2" in x for x in _mo_ta(kq, "cho_toi_luot", "hoi_dong_cong"))
    assert kq["cho_nguoi"][0]["vai"] == "IRB"
    assert kq["ket_luan"] == "CO_VIEC_HE"


def test_trach_nhiem_khong_do_duoc():
    kq = _do(hoi_dong_cong_py__trach_nhiem=(2, "", "lỗi"))
    assert _mo_ta(kq, "khong_do", "hoi_dong_cong")


def test_so_khoa_vo_khoa_va_chua_khoi_tao():
    assert _mo_ta(_do(so_khoa_py__kiem=(1, "🔴 G1 đổi ngoài CAPA", "")), "vo_khoa", "so_khoa") == [
        "G1 đổi ngoài CAPA"]
    kq = _do(so_khoa_py__kiem=(0, "chưa có sổ khoá", ""))
    assert any("chưa khởi tạo sổ khoá" in x for x in _mo_ta(kq, "viec_he", "so_khoa"))
    assert "so_khoa.py chup" in kq["viec_he"][0]["lenh"]
    assert _mo_ta(_do(so_khoa_py__kiem=(2, "", "hỏng")), "khong_do", "so_khoa")


def test_capa_mo_la_viec_he():
    kq = _do(capa_py__ds=(0, "CAPA-0001 mở G4 lệch SAP\n", ""))
    assert any("CAPA-0001" in x for x in _mo_ta(kq, "viec_he", "capa"))


def test_nhat_quan_lech_cung_va_can_xem():
    nq = {"thong_so": [{"ma": "co_mau", "muc": "lech_cung", "ten": "cỡ mẫu"},
                       {"ma": "ket_cuc", "muc": "can_xem", "ten": "kết cục"},
                       {"ma": "tk", "muc": "lech_mem", "ten": "thiết kế"}], "trang_thai_g10": "BLOCK"}
    # Fixture theo ĐÚNG hợp đồng công cụ thật: có lệch cứng ⇒ BLOCK ⇒ mã 2 (02/12/2026: fixture cũ dùng mã 1 nên lỗi
    # «mã 2 = không đo được» của governor không bị bắt).
    kq = _do(nhat_quan_xuyen_cong_py=(2, _j(nq), ""))
    assert any("LỆCH CỨNG cỡ mẫu" in x for x in _mo_ta(kq, "vo_khoa"))
    assert any("kết cục" in x for x in _mo_ta(kq, "cho_nguoi"))
    assert any("thiết kế" in x for x in _mo_ta(kq, "viec_he", "nhat_quan_xuyen_cong"))


def test_hop_dong_sap_vo_khoa_khi_g4_da_khoa_viec_he_khi_chua():
    sai = (1, _j({"hop_le": False, "loi": ["SAP lệch hợp đồng"]}), "")
    khoa = _do(buoc_dang_mo_py=(1, _j(_bdm(khoa=("G0", "G1", "G2", "G3", "G4"), dang_mo="G5", can_ht="G5")), ""),
               hop_dong_sap_py__kiem=sai)
    assert _mo_ta(khoa, "vo_khoa", "hop_dong_sap")
    mo = _do(buoc_dang_mo_py=(1, _j(_bdm(tai_lieu=("G0", "G1", "G4"))), ""), hop_dong_sap_py__kiem=sai)
    assert _mo_ta(mo, "viec_he", "hop_dong_sap") and not _mo_ta(mo, "vo_khoa")


def test_hop_dong_sap_khong_goi_khi_chua_co_g4():
    chay = Chay()
    G.do_mot_de_tai(ST, chay, [])
    assert chay.da_goi("hop_dong_sap.py") == []


def test_cong_chan_phan_ba_nhom():
    chan = [{"study": ST, "gate": "G1", "da_khoa": True, "ly_do_chan": ["sổ khoá lệch"]},
            {"study": ST, "gate": "G2", "da_khoa": False, "ly_do_chan": ["hệ còn việc: soạn ICF"]},
            {"study": ST, "gate": "G4", "da_khoa": False, "ly_do_chan": ["tiêu chí G4-HUMAN-1 chờ thống kê"]},
            {"study": "de-tai-khac", "gate": "G5", "da_khoa": False, "ly_do_chan": ["x"]}]
    kq = _do(cong_chan=chan)
    assert any("ĐÃ KHOÁ" in x and "G1" in x for x in _mo_ta(kq, "vo_khoa", "nguyen_tac_cong"))
    assert any("G2" in x for x in _mo_ta(kq, "viec_he", "nguyen_tac_cong"))
    assert [x for x in _mo_ta(kq, "cong_chan_bao") if "G4" in x] and not [x for x in _mo_ta(kq, "cong_chan_bao")
                                                                          if "G5" in x]


def test_cong_chan_khong_do_duoc():
    kq = G.do_mot_de_tai(ST, Chay(), None)
    assert _mo_ta(kq, "khong_do", "nguyen_tac_cong")


# ───────────────────────────────────────────────────────────────────────────── BA TRỤC cho gói ký
def test_goi_ky_du_ba_truc():
    kq = _do(buoc_dang_mo_py=(1, _j(_bdm(goi_ky=("G2",))), ""))
    assert kq["goi_ky"][0]["ba_truc"]["ket"] == "DAT" and kq["ket_luan"] == "CHO_NGUOI"


def test_goi_ky_chua_du_ba_truc_thanh_viec_he():
    bt = {"cho_ky": False, "trang_thai": "CHUA_DAT", "bam_ly_do": "c" * 64,
          "theo_truc": {"khoa_hoc": [], "nguyen_tac": ["nguyên tắc NTC-G2-1 đỏ"], "chat_luong": []}}
    kq = _do(buoc_dang_mo_py=(1, _j(_bdm(goi_ky=("G2",))), ""), nguyen_tac_cong_py__ba_truc=(3, _j(bt), ""))
    assert kq["goi_ky"][0]["ba_truc"]["ket"] == "CHUA_DAT"
    assert any("CHƯA đủ ba trục" in x and "[nguyen_tac]" in x for x in _mo_ta(kq, "viec_he", "nguyen_tac_cong"))


def test_goi_ky_ba_truc_ma_thoat_mau_thuan_la_khong_do():
    bt = {"cho_ky": False, "trang_thai": "CHUA_DAT", "theo_truc": {"khoa_hoc": [], "nguyen_tac": [],
                                                                    "chat_luong": []}}
    kq = _do(buoc_dang_mo_py=(1, _j(_bdm(goi_ky=("G2",))), ""), nguyen_tac_cong_py__ba_truc=(0, _j(bt), ""))
    assert kq["goi_ky"][0]["ba_truc"]["ket"] == "KHONG_DO" and _mo_ta(kq, "khong_do", "nguyen_tac_cong")


# ───────────────────────────────────────────────────────────────────────────── ⑨ BẢNG ĐIỂM
def test_bang_diem_do_duoc_tom_tat_khong_sinh_viec():
    kq = _do(cham_diem_nghien_cuu_py=_diem([{"gate": "G0", "trang_thai": "DAT", "diem": 100.0},
                                             {"gate": "G2", "trang_thai": "CHO_NGUOI", "diem": 90.7}]))
    assert kq["diem"]["ket"] == "DO_DUOC" and kq["diem"]["cong"][1]["diem"] == 90.7
    assert not [x for n in ("vo_khoa", "viec_he", "khong_do") for x in kq[n] if x["nguon"] == "cham_diem"]


def test_bang_diem_khong_doc_duoc_la_khong_do():
    kq = _do(cham_diem_nghien_cuu_py=(1, "rác", ""))
    assert kq["diem"] == {"ket": "KHONG_DO"} and _mo_ta(kq, "khong_do", "cham_diem")


def test_bang_diem_ma_thoat_lech_noi_dung_la_khong_do():
    kq = _do(cham_diem_nghien_cuu_py=_diem([{"gate": "G0", "trang_thai": "CHUA_DAT", "diem": 40.0}], ma=0))
    assert kq["diem"]["ket"] == "KHONG_DO"


def test_bang_diem_khau_da_khoa_chua_dat_la_vo_khoa():
    kq = _do(cham_diem_nghien_cuu_py=_diem([{"gate": "G1", "trang_thai": "CHUA_DAT", "diem": 40.0}]))
    assert any("G1 ĐÃ KHOÁ" in x for x in _mo_ta(kq, "vo_khoa", "cham_diem"))
    assert kq["ket_luan"] == "VO_KHOA"


def test_bang_diem_khong_trung_voi_cong_chan_da_bao():
    chan = [{"study": ST, "gate": "G1", "da_khoa": True, "ly_do_chan": ["sổ khoá lệch"]}]
    kq = _do(cong_chan=chan, cham_diem_nghien_cuu_py=_diem([{"gate": "G1", "trang_thai": "CHUA_DAT", "diem": 4.0}]))
    assert not _mo_ta(kq, "vo_khoa", "cham_diem") and _mo_ta(kq, "vo_khoa", "nguyen_tac_cong")


def test_bang_diem_khau_chua_khoa_chua_dat_khong_la_vo_khoa():
    kq = _do(cham_diem_nghien_cuu_py=_diem([{"gate": "G5", "trang_thai": "CHUA_DAT", "diem": 56.4}]))
    assert not _mo_ta(kq, "vo_khoa", "cham_diem")


# ───────────────────────────────────────────────────────────────────────────── ⑩ QUẢN TRỊ DỮ LIỆU
def _mien(**doi):
    m = {f"D{i}": "DAT" for i in range(1, 7)}
    m.update(doi)
    return m


@pytest.mark.parametrize("ma", ["D4", "D5"])
def test_qtdl_du_lieu_da_khoa_lech_la_vo_khoa(ma):
    kq = _do(quan_tri_du_lieu_py=_qtdl(_mien(**{ma: "CHUA_DAT"})))
    assert any(x.startswith(ma) for x in _mo_ta(kq, "vo_khoa", "quan_tri_du_lieu"))


@pytest.mark.parametrize("ma,tt", [("D1", "CHUA_DAT"), ("D2", "CAN_XEM"), ("D6", "CAN_XEM"), ("D6", "CHUA_DAT")])
def test_qtdl_he_sua_tai_nguon(ma, tt):
    kq = _do(quan_tri_du_lieu_py=_qtdl(_mien(**{ma: tt})))
    assert any(x.startswith(ma) for x in _mo_ta(kq, "viec_he", "quan_tri_du_lieu"))
    assert not _mo_ta(kq, "vo_khoa", "quan_tri_du_lieu")


@pytest.mark.parametrize("tt", ["CAN_XEM", "CHUA_DAT", "CHUA_DO"])
def test_qtdl_d3_chi_tom_tat(tt):
    kq = _do(quan_tri_du_lieu_py=_qtdl(_mien(D3=tt)))
    assert not [x for n in ("vo_khoa", "viec_he", "khong_do") for x in kq[n] if x["nguon"] == "quan_tri_du_lieu"]
    assert kq["du_lieu"]["muc"]["D3"] == tt


def test_qtdl_chua_do_la_khong_do():
    kq = _do(quan_tri_du_lieu_py=_qtdl(_mien(D6="CHUA_DO")))
    assert any("chưa đo được" in x for x in _mo_ta(kq, "khong_do", "quan_tri_du_lieu"))


def test_qtdl_ma_thoat_lech_la_khong_do():
    kq = _do(quan_tri_du_lieu_py=_qtdl(_mien(D4="CHUA_DAT"), ma=0))
    assert kq["du_lieu"] == {"ket": "KHONG_DO"} and _mo_ta(kq, "khong_do", "quan_tri_du_lieu")


def test_qtdl_dat_khong_sinh_viec():
    kq = _do()
    assert kq["du_lieu"]["ket_luan"] == "DAT"
    assert not [x for n in ("vo_khoa", "viec_he", "khong_do") for x in kq[n] if x["nguon"] == "quan_tri_du_lieu"]


# ───────────────────────────────────────────────────────────────────────────── ⑪ TÁC ĐỘNG
def test_goc_tac_dong():
    assert G.goc_tac_dong({"khau_dang_mo": "G2", "khau_can_hoan_thien": "G2", "da_khoa": ["G0", "G1"]}) == []
    assert G.goc_tac_dong({"khau_dang_mo": "G2", "khau_can_hoan_thien": "G2", "da_khoa": ["G0", "G3"]}) == ["G2"]
    assert G.goc_tac_dong({"khau_dang_mo": "G2", "khau_can_hoan_thien": "G5", "da_khoa": ["G0", "G3"]}) == ["G2"]
    assert G.goc_tac_dong({"khau_dang_mo": "G2", "khau_can_hoan_thien": "G4", "da_khoa": ["G3", "G6"]}) == [
        "G2", "G4"]
    assert G.goc_tac_dong({"khau_dang_mo": None, "khau_can_hoan_thien": "GATE_A", "da_khoa": ["G3"]}) == []
    # chính khâu gốc đã khoá không tính là «khâu khoá phía sau» (chỉ khâu SAU nó mới bị lan tới)
    assert G.goc_tac_dong({"khau_dang_mo": "G4", "khau_can_hoan_thien": "G3", "da_khoa": ["G0", "G3"]}) == []


def test_tac_dong_khong_do_khi_khong_co_khau_khoa_phia_sau():
    chay = Chay()
    kq = G.do_mot_de_tai(ST, chay, [])
    assert chay.da_goi("phan_tich_tac_dong.py") == [] and kq["tac_dong"] == []


def test_tac_dong_do_khi_khoa_ngoai_thu_tu():
    chay = Chay(buoc_dang_mo_py=(1, _j(_bdm(khoa=("G0", "G1", "G3"), ngoai=("G3",))), ""))
    kq = G.do_mot_de_tai(ST, chay, [])
    assert chay.da_goi("phan_tich_tac_dong.py") == [["phan_tich_tac_dong.py", "--study", ST, "--cong", "G2",
                                                     "--json"]]
    td = kq["tac_dong"][0]
    assert td["ket"] == "DO_DUOC" and td["muc_do"] == "CAO" and td["trinh_tu"] == ["b1", "b2"]
    dong = G._tom_tat_os(kq)
    assert any("tác động khi sửa G2: mức CAO — lan tới G3 (đã khoá), G4 (chữ ký STATISTICIAN)" in x for x in dong)
    assert not [x for n in ("vo_khoa", "viec_he") for x in kq[n] if x["nguon"] == "phan_tich_tac_dong"]


@pytest.mark.parametrize("ra", [_tacdong("KHONG_DO_DUOC"), _tacdong("CAO", ma=0), (1, "rác", "")])
def test_tac_dong_khong_do(ra):
    kq = _do(buoc_dang_mo_py=(1, _j(_bdm(khoa=("G0", "G1", "G3"))), ""), phan_tich_tac_dong_py=ra)
    assert _mo_ta(kq, "khong_do", "phan_tich_tac_dong")


# ───────────────────────────────────────────────────────────────────────────── KẾT LUẬN + GIẢI THÍCH
def test_ket_luan_uu_tien():
    rong = {"vo_khoa": [], "viec_he": [], "cho_nguoi": [], "goi_ky": [], "cong_chan_bao": [], "khong_do": [],
            "khau_dang_mo": None, "da_khoa": ["G0"]}
    assert G.ket_luan(rong) == "DA_KHOA_HET"
    assert G.ket_luan({**rong, "khong_do": [1]}) == "KHONG_DO_DUOC"
    assert G.ket_luan({**rong, "khau_dang_mo": "G2"}) == "KHONG_DO_DUOC"
    assert G.ket_luan({**rong, "da_khoa": []}) == "KHONG_DO_DUOC"
    assert G.ket_luan({**rong, "khong_do": [1], "cho_nguoi": [1]}) == "CHO_NGUOI"
    assert G.ket_luan({**rong, "cho_nguoi": [1], "viec_he": [1]}) == "CO_VIEC_HE"
    assert G.ket_luan({**rong, "viec_he": [1], "vo_khoa": [1]}) == "VO_KHOA"


def test_giai_thich_co_luat_nguon_va_vet():
    kq = _do(capa_py__ds=(0, "CAPA-0001 mở\n", ""))
    ly = kq["ly_do_ket_luan"]
    assert ly[0].startswith("CO_VIEC_HE:") and any(x.startswith("viec_he: 1 mục — nguồn capa") for x in ly)
    assert ly[-1] == f"truy vết: {len(kq['vet'])} lệnh đo (lệnh · mã · sha256 đầu ra · giây)"
    assert {v["lenh"].split()[1] for v in kq["vet"]} >= {"tools/buoc_dang_mo.py", "tools/cham_diem_nghien_cuu.py",
                                                          "tools/quan_tri_du_lieu.py"}


# ───────────────────────────────────────────────────────────────────────────── LƯỢT + CHỌN ĐỀ TÀI
def _repo_luot(tmp_path, that=(ST,), gia_lap=()):
    repo = tmp_path / "r"
    (repo / "tools").mkdir(parents=True)
    (repo / "tools" / "gate_contract.py").write_text(
        f"REAL_STUDY_DENYLIST = frozenset({list(that)!r})\n", encoding="utf-8", newline="\n")
    for st in gia_lap:
        (repo / "exports" / st).mkdir(parents=True)
        (repo / "exports" / st / "study_meta.json").write_text(
            '{"study_kind": "synthetic_test"}', encoding="utf-8", newline="\n")
    return repo


def test_luot_chon_de_tai_that_va_canh_de_tai_thieu_danh_sach(tmp_path):
    ds = [{"study": ST, "recognized": True, "system": False},
          {"study": "de-tai-moi", "recognized": True, "system": False},
          {"study": "gia-lap", "recognized": True, "system": False},
          {"study": "he-thong", "recognized": True, "system": True},
          {"study": "la", "recognized": False, "system": False}]
    chay = Chay(list_studies_py=(0, _j(ds), ""))
    kq = G.luot(None, chay, repo=_repo_luot(tmp_path, gia_lap=("gia-lap",)))
    assert [d["study"] for d in kq["de_tai"]] == [ST, "de-tai-moi"]
    assert any("de-tai-moi" in x["mo_ta"] for x in kq["viec_he_chung"])
    assert kq["tong"]["viec_he"] >= 1 and kq["ma_thoat"] == 1


def test_luot_khong_doc_duoc_danh_sach_that(tmp_path):
    repo = tmp_path / "r"
    (repo / "tools").mkdir(parents=True)
    (repo / "tools" / "gate_contract.py").write_text("X = 1\n", encoding="utf-8", newline="\n")
    kq = G.luot(None, Chay(), repo=repo)
    assert kq["de_tai"] == [] and kq["ma_thoat"] == 2
    assert any("REAL_STUDY_DENYLIST" in x["mo_ta"] for x in kq["khong_do_chung"])


def test_luot_thong_bao_mau_thuan_la_khong_do():
    kq = G.luot([ST], Chay(nguyen_tac_cong_py__thong_bao=(3, "[]", "")))
    assert _mo_ta(kq["de_tai"][0], "khong_do", "nguyen_tac_cong") and kq["ma_thoat"] == 2


def test_luot_sach_ma_0():
    bdm = _bdm(dang_mo=None, can_ht=None, khoa=tuple(CONG))
    kq = G.luot([ST], Chay(buoc_dang_mo_py=(0, _j(bdm), "")))
    assert kq["de_tai"][0]["ket_luan"] == "DA_KHOA_HET" and kq["ma_thoat"] == 0
    assert kq["tong"] == {k: 0 for k in ("vo_khoa", "viec_he", "cho_toi_luot", "cho_nguoi", "goi_ky",
                                         "cong_chan_bao", "khong_do")}


def test_de_tai_that_doc_tu_gate_contract():
    that = G.de_tai_that()
    assert that is not None
    assert "hai-long-benh-nhan-c1a-bvqy175" in that and "btm-dtd2-ngoai-tru-bvqy175" in that


# ───────────────────────────────────────────────────────────────────────────── LƯU + BÁO CÁO
def test_ghi_luot_nguyen_tu(tmp_path):
    kq = G.luot([ST], Chay(), bay_gio=dt.datetime(2026, 12, 7, 0, 5, tzinfo=dt.timezone.utc))
    p = G.ghi_luot(kq, tmp_path)
    assert json.loads(p.read_text(encoding="utf-8"))["luc"] == kq["luc"]
    assert (tmp_path / "luot-20261207.json").is_file() and not list(tmp_path.glob("*.tam"))


def test_bao_cao_mot_trang_co_research_os_va_canh_bao_cu():
    kq = G.luot([ST], Chay(buoc_dang_mo_py=(1, _j(_bdm(khoa=("G0", "G1", "G3"), goi_ky=("G2",))), "")),
                bay_gio=dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc))
    md = G.bao_cao_md(kq, toi_da_ngay=8, bay_gio=dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc))
    assert "⚪ Lượt này cũ" in md
    assert "📊 bảng điểm (thang nội bộ, không phải chuẩn quốc tế)" in md
    assert "📊 quản trị dữ liệu: DAT" in md and "📊 tác động khi sửa G2: mức CAO" in md
    assert "ba trục 🟢 đạt" in md and md.rstrip().endswith("Cần bác sĩ kiểm chứng.")
    moi = G.bao_cao_md(kq, toi_da_ngay=8, bay_gio=dt.datetime(2026, 12, 2, tzinfo=dt.timezone.utc))
    assert "⚪ Lượt này cũ" not in moi


def test_tom_tat_os_khong_do_hien_xam():
    kq = {"diem": {"ket": "KHONG_DO"}, "du_lieu": {"ket": "KHONG_DO"},
          "tac_dong": [{"ket": "KHONG_DO", "cong_goc": "G2"}]}
    dong = G._tom_tat_os(kq)
    assert dong == ["bảng điểm: ⚪ chưa chấm được", "quản trị dữ liệu: ⚪ chưa kiểm được",
                    "tác động khi sửa G2: ⚪ chưa đo được"]


def test_cli_tham_so_sai_ma_3():
    assert G.main([]) == 3
    assert G.main(["khong-co"]) == 3


def test_hang_cong_dung_thu_tu():
    assert list(G.CONG) == CONG and copy.copy(G.CONG) == tuple(CONG)


def test_bao_cao_mot_trang_in_dong_vo_khoa():
    """03/12/2026 — KIỂM CHỨNG HỆ THỐNG (R-09): đột biến bỏ nhóm «vỡ khoá» khỏi báo cáo một trang từng SỐNG SÓT."""
    kq = G.luot([ST], Chay(), bay_gio=dt.datetime(2026, 12, 7, tzinfo=dt.timezone.utc))
    kq["de_tai"][0]["vo_khoa"] = [{"nguon": "so_khoa", "mo_ta": "G1 khoá bị phá ngoài CAPA", "lenh": ""}]
    md = G.bao_cao_md(kq)
    assert "- 🔴 Vỡ khoá: G1 khoá bị phá ngoài CAPA" in md
