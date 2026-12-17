"""Hồi quy GỌN CI (02/10/2026): `offline-ci.yml` chạy trùng lượt, sao chép hai job, không có trần thời gian.

Đo 120 lượt gần nhất: 43/71 commit bị chạy HAI lần (cả `push` lẫn `pull_request`); một nhánh có 81 lượt × ~33 phút job;
hai job ubuntu/windows là bản sao nhau; Windows là lane duy nhất đỏ riêng một mình ở 4/70 lượt nên giữ đủ bộ test.
Kiểm bằng văn bản — CI không cần PyYAML.
"""
from __future__ import annotations

import re
from pathlib import Path

TEP = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "offline-ci.yml"


def _doc() -> str:
    return TEP.read_text(encoding="utf-8")


def _khoi_on() -> str:
    d = _doc()
    return d[d.index("\non:"):d.index("\npermissions:")]


def test_push_chi_o_nhanh_mac_dinh_de_khong_chay_trung_voi_pull_request():
    on = _khoi_on()
    assert 'branches: [ "feat/r1-1-2-design-gap-remediation" ]' in on
    assert '"**"' not in on, "push trên MỌI nhánh + pull_request ⇒ mỗi commit PR chạy hai lần (đo: 43/71 commit)"
    assert "pull_request:" in on and "workflow_dispatch:" in on


def test_huy_luot_cu_cua_pr_va_push_nen_cu_nhung_khong_huy_luot_chay_tay():
    """17/12/2026: PR (và lượt phát lại sau đổi base, theo SỐ PR) huỷ lượt cũ; push nền mới huỷ push nền cũ (đo
    16–17/12: lượt push 17:46Z còn xếp hàng khi đã có commit 20:27Z; khoá hệ thống chỉ đọc `ci-ok` của HEAD); lượt
    chạy tay nằm nhóm riêng theo loại sự kiện và không bị huỷ. Chi tiết: tests/test_ci_chuoi_xep_chong_20261217.py."""
    d = _doc()
    nhom = (r"(?m)^concurrency:\n(  #.*\n)*  group: offline-ci-\$\{\{ github\.event\.pull_request\.number \|\| "
            r"inputs\.pr \|\| format\('\{0\}-\{1\}', github\.ref, github\.event_name\) \}\}")
    assert re.search(nhom, d)
    assert ("cancel-in-progress: ${{ github.event_name == 'pull_request' || github.event_name == 'push' || "
            "(github.event_name == 'workflow_dispatch' && inputs.pr != '') }}") in d


def test_ten_job_ngan_va_on_dinh():
    ten = "name: offline-hermetic-tests (${{ matrix.os }}${{ matrix.manh && format(' {0}', matrix.manh) || '' }})"
    assert ten in _doc(), "tên job lộ khoá phụ của ma trận (python_cmd, artifact) hoặc mảnh trùng tên nhau"


def _cac_muc_ma_tran() -> list:
    """Mỗi mục `include` của ma trận: dict khoá → giá trị (chuỗi thô, bỏ nháy kép)."""
    d = _doc()
    job = d[d.index("\n  offline-hermetic-tests:\n"):d.index("\n  ci-ok:\n")]
    khoi = job[job.index("        include:\n"):job.index("\n    runs-on:")]
    ra = []
    for k in re.split(r"(?m)^          - ", khoi)[1:]:
        muc = {}
        for m in re.finditer(r"(?m)^(?:          |            )?(\w+): (.*)$", k):
            muc[m.group(1)] = m.group(2).strip().strip('"')
        ra.append(muc)
    return ra


def test_mot_ma_tran_hai_nen_khong_con_hai_job_sao_chep():
    d = _doc()
    assert "offline-hermetic-tests-windows:" not in d, "quay lại job windows sao chép"
    assert re.findall(r"(?m)^  (offline-hermetic-tests|ci-ok):$", d) == ["offline-hermetic-tests", "ci-ok"]
    cac_os = re.findall(r"(?m)^          - os: ([\w.-]+)$", d)
    assert cac_os[0] == "ubuntu-latest", cac_os
    assert set(cac_os) == {"ubuntu-latest", "windows-latest"}, "ma trận chỉ gồm các mảnh ubuntu + các mảnh windows"


def test_windows_van_chay_du_bo_test_voi_python_va_utf8():
    d = _doc()
    assert "python_cmd: python\n" in d and "python_cmd: python3\n" in d
    assert 'PYTHONUTF8: "1"' in d and "PYTHON: ${{ matrix.python_cmd }}" in d
    assert d.count("bash scripts/run_offline_ci.sh") == 1, \
        "windows phải chạy CÙNG run_offline_ci.sh (bộ con chỉ qua chia mảnh có kiểm hợp, không qua lệnh riêng)"


def test_artifact_moi_nen_van_co_ten_rieng():
    """16/12/2026: mọi mục ma trận là một mảnh ⇒ artifact mảnh k của nền X tên đúng `offline-ci-results-X-k` — khớp mẫu
    ci-ok tải về TỪNG nền (`offline-ci-results-ubuntu-*`, `offline-ci-results-windows-*`), không trùng nhau."""
    d = _doc()
    muc = _cac_muc_ma_tran()
    ten = [m.get("artifact") for m in muc]
    assert len(set(ten)) == len(ten), f"artifact trùng tên ⇒ mảnh ghi đè nhau: {ten}"
    for m in muc:
        nen = m["os"].split("-")[0]
        k = (m.get("manh") or "").split("/")[0]
        assert m.get("artifact") == f"offline-ci-results-{nen}-{k}", \
            f"artifact {m.get('artifact')} của {m['os']} {m.get('manh')} không khớp mẫu ci-ok tải về"
    assert "name: ${{ matrix.artifact }}" in d


def test_co_tran_thoi_gian_va_cache_pip():
    d = _doc()
    job = d[d.index("\n  offline-hermetic-tests:\n"):d.index("\n  ci-ok:\n")]
    assert re.search(r"(?m)^    timeout-minutes: (\d+|\$\{\{ matrix\.timeout_minutes \}\})$", job), \
        "job chính không có trần thời gian"
    assert "cache: pip" in job and "cache-dependency-path: requirements.lock.txt" in job


def test_tran_rieng_tung_nen_moi_nen_deu_co_va_co_gioi_han():
    """09/12/2026: trần riêng từng nền qua ma trận. Một nền THIẾU `timeout_minutes` ⇒ biểu thức rỗng ⇒ GitHub dùng
    mặc định 360 phút (job treo đốt 6 giờ) — nên mọi nền trong `include` phải có số nguyên, trong (0, 180]."""
    d = _doc()
    job = d[d.index("\n  offline-hermetic-tests:\n"):d.index("\n  ci-ok:\n")]
    if not re.search(r"(?m)^    timeout-minutes: \$\{\{ matrix\.timeout_minutes \}\}$", job):
        return  # trần chung bằng số — test trên đã đòi
    khoi = job[job.index("        include:\n"):job.index("\n    runs-on:")]
    nen = re.split(r"(?m)^          - os: ", khoi)[1:]
    assert len(nen) >= 2, "ma trận phải có cả ubuntu lẫn windows"
    tran = []  # (nền, mảnh, trần) — MỌI mục ma trận (13/12: windows chia mảnh ⇒ nhiều mục cùng nền)
    for k in nen:
        ten = k.split("\n", 1)[0].strip()
        manh = re.search(r'(?m)^            manh: "?([^"\n]*)"?$', k)
        m = re.search(r"(?m)^            timeout_minutes: (\d+)$", k)
        assert m, f"nền {ten} {manh.group(1) if manh else ''} thiếu timeout_minutes ⇒ GitHub ngầm dùng 360 phút"
        tran.append((ten, manh.group(1) if manh else "", int(m.group(1))))
        assert 0 < tran[-1][2] <= 180, f"trần {ten} {tran[-1][1]} = {tran[-1][2]} phút ngoài (0, 180]"
    ubuntu = [t for n, _m, t in tran if n == "ubuntu-latest"]
    for n, mm, t in tran:
        if n == "windows-latest":
            assert t > max(ubuntu), f"windows {mm} trần {t} ≤ ubuntu — máy windows chậm hơn (đo 08–09/12)"


def test_job_tong_ket_ci_ok_dong_vai_required_check_on_dinh():
    d = _doc()
    khung = r"(?m)^  ci-ok:\n    name: ci-ok\n    if: always\(\)\n    needs: \[offline-hermetic-tests\]"
    assert re.search(khung, d)
    assert "needs.offline-hermetic-tests.result" in d and '"success"' in d, "ci-ok phải đòi == success"


def test_cac_chot_cu_van_con_du_va_cam_api_key():
    d = _doc()
    for chuoi in ("OFFLINE CI HERMETIC VIOLATION", "ruff check .", "tools/kiem_newline_vung_ky.py",
                  "bash scripts/run_offline_ci.sh", 'MRAQ_OFFLINE_CI: "1"', 'USE_MOCK_SOURCES: "true"'):
        assert chuoi in d, f"mất chốt: {chuoi}"
    assert not re.search(r"(?m)^\s+(ANTHROPIC|OPENAI)_API_KEY:", d), "CI hermetic không được khai API key trong env"


def test_hanh_dong_van_ghim_sha():
    for u in re.findall(r"(?m)^\s+(?:- )?uses:\s*(\S+)", _doc()):
        assert re.search(r"@[0-9a-f]{40}$", u), f"hành động không ghim SHA: {u}"


# ── Chia làn windows thành mảnh — 13/12/2026 (bác sĩ: «Đồng ý chia làn Windows CI thành 3 mảnh chạy song song») ──
# 16/12/2026: ubuntu cũng chia mảnh (làn chạy đủ bộ một máy 48,5 phút trung vị thành làn chậm nhất mà ci-ok chờ). Mỗi
# nền phải chia ĐỦ 1/N…N/N — bỏ sót một mục ma trận ⇒ một phần bộ test không chạy trên nền đó.
def test_moi_nen_chia_du_manh_1_toi_n():
    muc = _cac_muc_ma_tran()
    for nen in ("ubuntu-latest", "windows-latest"):
        manh = sorted(m.get("manh") or "" for m in muc if m.get("os") == nen)
        n = len(manh)
        assert n >= 2, f"làn {nen} phải chia ít nhất 2 mảnh (mục không chia lẫn với mục chia ⇒ chạy trùng/thiếu)"
        assert manh == sorted(f"{k}/{n}" for k in range(1, n + 1)), f"mảnh {nen} không đủ 1/{n}…{n}/{n}: {manh}"


def test_ci_ok_kiem_phan_hoach_rieng_tung_nen():
    """ci-ok tải kết quả mảnh của TỪNG nền vào thư mục riêng và chạy `chia_manh_ci.py kiem` cho mỗi thư mục — thiếu một
    nền là mất chốt «mỗi tệp test đúng một mảnh» của nền đó (kiem đòi mọi kết quả trong thư mục cùng N)."""
    d = _doc()
    ci_ok = d[d.index("\n  ci-ok:\n"):]
    for nen, thu_muc in (("windows", "ket-qua-manh"), ("ubuntu", "ket-qua-manh-ubuntu")):
        assert f"          pattern: offline-ci-results-{nen}-*\n          path: {thu_muc}\n" in ci_ok, nen
        assert f"        run: python3 tools/chia_manh_ci.py kiem {thu_muc}\n" in ci_ok, nen


def test_bien_chia_manh_noi_tu_ma_tran_vao_moi_truong():
    assert "      EBM_CI_SHARD: ${{ matrix.manh }}\n" in _doc(), "ma trận khai mảnh nhưng pytest không nhận được"


def test_ci_ok_tai_ket_qua_moi_manh_va_kiem_hop():
    d = _doc()
    ci = d[d.index("\n  ci-ok:\n"):]
    assert "pattern: offline-ci-results-windows-*" in ci and "path: ket-qua-manh" in ci
    assert "run: python3 tools/chia_manh_ci.py kiem ket-qua-manh" in ci, "ci-ok không kiểm «mỗi tệp đúng một mảnh»"
    assert ci.index("needs.offline-hermetic-tests.result") < ci.index("tools/chia_manh_ci.py kiem"), \
        "kiểm kết quả lane trước, rồi mới kiểm hợp các mảnh"
