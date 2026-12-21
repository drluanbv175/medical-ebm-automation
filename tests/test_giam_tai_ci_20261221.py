"""Giảm tải CI — phương án A (21/12/2026, bác sĩ duyệt nguyên văn «Duyệt A»; gói
audit/GOI-QUYET-DINH-GIAM-TAI-CI_20261221.md ở repo gốc). Đo 18–21/12: 28.657 phút-runner, giả lập 54,8 %, chạm
trần 20 job đồng thời 47 % thời gian hoạt động.

Chốt:
  • A1 — `gia-lap-16.yml` KHÔNG còn kích hoạt `push`; vẫn có `pull_request`, lượt đêm và chạy tay;
  • A2 — tệp HỒ SƠ (mục kiểm soát thay đổi, sổ/bảng giờ đột biến, manifest agent) không kích hoạt giả lập; mẫu `!…`
    của `paths` xét theo thứ tự như GitHub (mẫu khớp sau cùng quyết định) — `tools/ci_doi_nen.py` dùng cùng luật khi
    phát lại CI sau đổi base;
  • A4 — PR NHÁP không chạy giả lập lẫn sổ đột biến; chạy khi PR chuyển «sẵn sàng» (`ready_for_review`); job tổng
    (`gia-lap-ok`, `dot-bien`) bỏ qua CÙNG điều kiện, còn lại vẫn `always()` (huỷ/bỏ qua là ĐỎ); `offline-ci.yml`
    (check `ci-ok`, căn cứ khoá hệ thống) vẫn chạy cho mọi PR, kể cả nháp;
  • `tools/do_tai_ci.py` đo lại đúng cách đo của gói (chỉ job đã nhận runner) để đánh giá sau 7 ngày.
Văn bản workflow kiểm bằng chuỗi (không cần PyYAML).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "tools"))
import ci_doi_nen as C  # noqa: E402
import do_tai_ci as D  # noqa: E402

WF = GOC / ".github" / "workflows"
NEN = "feat/r1-1-2-design-gap-remediation"
HO_SO = ["config/khoa_he_thong/thay_doi/TD-20261221-v1-999.json", "config/dot_bien/x-20261221.json",
         "config/dot_bien_dinh_ky.json", "config/dot_bien_thoi_gian.json",
         "runtime/manifests/agent_source_manifest.csv"]
DIEU_KIEN_NHAP = "github.event_name != 'pull_request' || !github.event.pull_request.draft"


def _doc(tep: str) -> str:
    return (WF / tep).read_text(encoding="utf-8")


def _khoi_on(van_ban: str) -> list:
    dong = van_ban.splitlines()
    i = dong.index("on:")
    return [d[2:].rstrip(":") for d in C._khoi_con(dong, i, 0) if re.match(r"^  [a-z_]+:\s*$", d)]


def _khoi_job(van_ban: str, job: str) -> str:
    dong = van_ban.splitlines()
    i_jobs = dong.index("jobs:")
    i = dong.index(f"  {job}:", i_jobs)
    return "\n".join(C._khoi_con(dong, i, 2))


# ══════════════════════════════ A1 ══════════════════════════════
def test_a1_gia_lap_khong_con_push_van_giu_pr_dem_va_chay_tay():
    su_kien = _khoi_on(_doc("gia-lap-16.yml"))
    assert "push" not in su_kien, "A1: lượt push lên nền chạy lại đúng mã PR đã thử — bỏ (20,3 % tổng phút)"
    assert {"pull_request", "workflow_dispatch", "schedule"} <= set(su_kien), su_kien
    assert 'cron: "0 19 * * *"' in _doc("gia-lap-16.yml"), "lượt đêm giữ nền — không được mất cùng push"


def test_a1_ghi_nguyen_van_quyet_dinh_bac_si():
    for tep in ("gia-lap-16.yml", "dot-bien-dinh-ky.yml"):
        assert "«Duyệt A»" in _doc(tep) and "GOI-QUYET-DINH-GIAM-TAI-CI_20261221" in _doc(tep), tep


# ══════════════════════════════ A2 ══════════════════════════════
def test_a2_mau_loai_tru_ho_so_dat_sau_mau_duong():
    mau = C.doc_paths(_doc("gia-lap-16.yml"))
    phu_dinh = [m for m in mau if m.startswith("!")]
    assert phu_dinh == ["!config/khoa_he_thong/thay_doi/**", "!config/dot_bien/**", "!config/dot_bien_dinh_ky.json",
                        "!config/dot_bien_thoi_gian.json", "!runtime/manifests/**"]
    i_cuoi_duong = max(i for i, m in enumerate(mau) if not m.startswith("!"))
    assert min(mau.index(m) for m in phu_dinh) > i_cuoi_duong, "mẫu `!` đứng trước mẫu dương thì bị mẫu dương nhận lại"


@pytest.mark.parametrize("tep", HO_SO)
def test_a2_tep_ho_so_khong_kich_hoat_gia_lap(tep):
    chon = dict((w, co) for w, co, _ in C.chon_workflow(GOC, [tep]))
    assert chon["gia-lap-16.yml"] is False, tep
    assert chon["offline-ci.yml"] is True


@pytest.mark.parametrize("tep_doi", [
    ["config/research_governor.json"], ["runtime/approval_ledger.py"], ["tools/x.py"],
    HO_SO + ["tools/kiem_gia_lap_16.py"],          # hồ sơ KÈM mã ⇒ vẫn chạy
])
def test_a2_tep_ma_van_kich_hoat_gia_lap(tep_doi):
    chon = dict((w, co) for w, co, _ in C.chon_workflow(GOC, tep_doi))
    assert chon["gia-lap-16.yml"] is True, tep_doi


@pytest.mark.parametrize("mau,tep,duoc", [
    (["a/**", "!a/b/**"], "a/b/c.py", False),
    (["a/**", "!a/b/**"], "a/x.py", True),
    (["a/**", "!a/b/**", "a/b/c.py"], "a/b/c.py", True),     # mẫu dương SAU nhận lại
    (["!a/b/**", "a/**"], "a/b/c.py", True),                 # mẫu `!` đứng trước không loại được
    (["a/**"], "b/x.py", False),
])
def test_a2_luat_thu_tu_mau_nhu_github(mau, tep, duoc):
    assert C.tep_duoc_tinh(mau, tep) is duoc


# ══════════════════════════════ A4 ══════════════════════════════
@pytest.mark.parametrize("tep,job,tong", [("gia-lap-16.yml", "kich-ban", "gia-lap-ok"),
                                          ("dot-bien-dinh-ky.yml", "manh", "dot-bien")])
def test_a4_pr_nhap_bo_qua_ca_job_chinh_va_job_tong(tep, job, tong):
    d = _doc(tep)
    loai = C.doc_loai_pr(d)
    assert loai == ["opened", "synchronize", "reopened", "ready_for_review"], loai
    assert f"    if: ${{{{ {DIEU_KIEN_NHAP} }}}}" in _khoi_job(d, job), f"{tep}:{job} phải bỏ qua PR nháp"
    assert f"    if: ${{{{ always() && ({DIEU_KIEN_NHAP}) }}}}" in _khoi_job(d, tong), (
        f"{tep}:{tong}: phải bỏ qua cùng điều kiện (không thì ĐỎ vì «bỏ qua là ĐỎ») và vẫn `always()` khi khác")


def test_a4_offline_ci_van_chay_cho_pr_nhap():
    d = _doc("offline-ci.yml")
    assert "draft" not in d, "ci-ok là căn cứ khoá hệ thống — không được bỏ qua PR nháp"


def test_a4_phat_lai_sau_doi_base_bo_ci_nang_cho_pr_nhap():
    chon = {w: (co, ly) for w, co, ly in C.chon_workflow(GOC, ["config/dot_bien/x.json", "tools/x.py"], nhap=True)}
    assert chon["offline-ci.yml"][0] is True
    for wf in C.WORKFLOW_NANG:
        assert chon[wf][0] is False and "nháp" in chon[wf][1], wf
    assert set(C.WORKFLOW_NANG) == {"gia-lap-16.yml", "dot-bien-dinh-ky.yml"}


def test_a4_ham_chay_doc_co_draft_cua_pr():
    pr = {"state": "open", "draft": True, "base": {"ref": NEN, "sha": "b" * 40}, "mergeable": True,
          "merge_commit_sha": "9" * 40, "head": {"sha": "d" * 40, "ref": "claude/x", "repo": {"full_name": "chu/kho"}}}
    da_phat = []
    ma = C.chay(1, "chu/kho", doc=lambda r, s: (pr, ["b" * 40, "d" * 40], True),
                lay_tep=lambda r, s: ["tools/a.py", "config/dot_bien/x.json"], phat=da_phat.append, ngu=lambda s: None)
    assert ma == 0 and [x[2] for x in da_phat] == ["offline-ci.yml"]
    pr["draft"] = False
    da_phat.clear()
    C.chay(1, "chu/kho", doc=lambda r, s: (pr, ["b" * 40, "d" * 40], True),
           lay_tep=lambda r, s: ["tools/a.py", "config/dot_bien/x.json"], phat=da_phat.append, ngu=lambda s: None)
    assert [x[2] for x in da_phat] == ["offline-ci.yml", "gia-lap-16.yml", "dot-bien-dinh-ky.yml"]


# ══════════════════════════════ đo lại sau 7 ngày ══════════════════════════════
def _job(bd, xong, runner="r", wf="gia-lap-16-kich-ban", ev="pull_request", tao=None, run=1):
    return {"repo": "x", "wf": wf, "ev": ev, "run": run, "runner": runner, "tao": tao or bd, "bd": bd, "xong": xong}


def test_do_tai_chi_tinh_job_da_nhan_runner():
    jobs = [_job("2026-12-22T00:00:00Z", "2026-12-22T00:10:00Z"),
            _job("2026-12-22T00:00:00Z", "2026-12-22T05:00:00Z", runner=None)]   # huỷ khi xếp hàng
    kq = D.tong_hop(jobs)
    assert kq["so_job_that"] == 1 and kq["tong_phut"] == 10


def test_do_tai_cham_tran_va_dinh():
    jobs = [_job("2026-12-22T00:00:00Z", "2026-12-22T01:00:00Z", run=i) for i in range(20)]
    jobs.append(_job("2026-12-22T01:00:00Z", "2026-12-22T02:00:00Z", run=99))
    dt = D.dong_thoi(D.job_that(jobs))
    assert dt["dinh"] == 20 and round(dt["cham_tran"]) == 50 and round(dt["gio_hoat_dong"]) == 2


@pytest.mark.parametrize("so_ngay,cham,ma", [(8, 10.0, 0), (8, 30.0, 1), (3, 10.0, 2)])
def test_do_tai_ket_luan(so_ngay, cham, ma):
    kq = {"so_job_that": 5, "so_ngay": so_ngay, "cham_tran": cham}
    assert D.ket_luan(kq)[0] == ma


def test_do_tai_khong_co_job_la_chua_do_duoc_khong_bao_gio_xanh():
    assert D.ket_luan(D.tong_hop([]))[:2] == (2, "⚪")
    # khung đủ 8 ngày nhưng mọi job đều huỷ khi còn xếp hàng (không job nào nhận runner) ⇒ 0 % chạm trần là
    # «không đo được», KHÔNG phải 🟢
    toan_huy = [_job("2026-12-22T00:00:00Z", "2026-12-22T00:10:00Z", runner=None),
                _job("2026-12-30T00:00:00Z", "2026-12-30T00:10:00Z", runner=None)]
    kq = D.tong_hop(toan_huy)
    assert kq["so_ngay"] >= 7 and kq["so_job_that"] == 0
    assert D.ket_luan(kq)[:2] == (2, "⚪")
