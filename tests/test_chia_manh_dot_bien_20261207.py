"""Chia sổ đột biến định kỳ thành N mảnh chạy song song trên CI (07/12/2026).

Lượt `dot-bien` của PR #542 (head 38f4eff7) bị HUỶ ở phút thứ 60: một máy chạy cả sổ 729 mã mất 35–61 phút. Chốt ở đây:
hợp các mảnh = cả sổ, các mảnh rời nhau, cùng tệp test ⇒ cùng mảnh (lượt nền chạy một lần), cân tải LPT, mảnh rỗng /
chỉ số sai / mã trùng ⇒ mã 2 (không bao giờ để `--chi ""` rơi về chạy cả sổ), và workflow lấy số mảnh từ chính ma trận.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "tools"))

import chia_manh_dot_bien as CM  # noqa: E402
import kiem_dot_bien_dinh_ky as KDB  # noqa: E402


def _ds(nhom: dict) -> list:
    """Sổ giả: {tệp test: số đột biến} → danh sách mục theo thứ tự khai."""
    ra = []
    for test, n in nhom.items():
        ra += [{"ma": f"{test}-{i}", "test": test} for i in range(n)]
    return ra


def _kiem_bat_bien(ds: list, manh: list) -> None:
    tat_ca = [m["ma"] for m in ds]
    gop = [ma for mm in manh for ma in mm]
    assert sorted(gop) == sorted(tat_ca) and len(gop) == len(set(gop))  # hợp = cả sổ, rời nhau
    test_cua = {m["ma"]: m["test"] for m in ds}
    for i, mm in enumerate(manh):
        thu_tu = [ma for ma in tat_ca if ma in set(mm)]
        assert mm == thu_tu  # giữ thứ tự sổ trong mảnh
        for j, khac in enumerate(manh):
            if i != j:
                assert not {test_cua[a] for a in mm} & {test_cua[b] for b in khac}  # một tệp test chỉ ở một mảnh


def test_chia_giu_nhom_theo_tep_test_va_can_tai_lpt():
    ds = _ds({"a": 10, "b": 7, "c": 6, "d": 3, "e": 3, "f": 1})
    manh = CM.chia(ds, 3)
    _kiem_bat_bien(ds, manh)
    # LPT với chi phí = số đột biến + 1 lượt nền: a(11) → 0, b(8) → 1, c(7) → 2, d(4) → 2 (nhẹ nhất 7), e(4) → 1
    # (nhẹ nhất 8), f(2) → 0 (hoà 11–11 với mảnh 2 ⇒ chỉ số nhỏ hơn)
    assert [sorted({m.split("-")[0] for m in mm}) for mm in manh] == [["a", "f"], ["b", "e"], ["c", "d"]]
    tai = [len(mm) + len({m.split("-")[0] for m in mm}) for mm in manh]
    assert tai == [13, 12, 11]
    assert CM.chia(ds, 3) == manh  # tất định


def test_chia_mot_manh_la_ca_so_va_nhieu_manh_hon_nhom_thi_co_manh_rong():
    ds = _ds({"a": 2, "b": 1})
    assert CM.chia(ds, 1) == [[m["ma"] for m in ds]]
    manh = CM.chia(ds, 3)
    _kiem_bat_bien(ds, manh)
    assert manh[2] == []


def test_chia_tu_choi_ma_trung_va_so_manh_sai():
    ds = _ds({"a": 2}) + [{"ma": "a-0", "test": "khac"}]
    with pytest.raises(CM.ChiaLoi, match="mã trùng: a-0"):
        CM.chia(ds, 2)
    with pytest.raises(CM.ChiaLoi, match="≥ 1"):
        CM.chia(_ds({"a": 1}), 0)


def _so_manh_workflow() -> int:
    """Số mảnh của ma trận workflow dot-bien (11/12/2026: bác sĩ duyệt «A — 6 mảnh») — test chia sổ thật đọc từ đây
    để không lệch với CI."""
    yaml = pytest.importorskip("yaml")
    wf = yaml.safe_load((GOC / ".github/workflows/dot-bien-dinh-ky.yml").read_text(encoding="utf-8"))
    return len(wf["jobs"]["manh"]["strategy"]["matrix"]["manh"])


def test_chia_so_that_theo_so_manh_workflow_phu_kin_va_can_doi():
    ds = KDB.doc_so(GOC)
    manh = CM.chia(ds, _so_manh_workflow())
    _kiem_bat_bien(ds, manh)
    chi_phi = {}
    for m in ds:
        chi_phi[m["test"]] = chi_phi.get(m["test"], 1) + 1
    test_cua = {m["ma"]: m["test"] for m in ds}
    tai = [len(mm) + len({test_cua[a] for a in mm}) for mm in manh]
    assert all(tai)
    # cận LPT: chênh giữa mảnh nặng nhất và nhẹ nhất không vượt nhóm nặng nhất
    assert max(tai) - min(tai) <= max(chi_phi.values())


def _so_tam(tmp_path: Path, ds: list) -> Path:
    (tmp_path / "config").mkdir(parents=True)
    so = [{"ma": m["ma"], "tep": "x.py", "cu": "a", "moi": "b", "test": m["test"]} for m in ds]
    (tmp_path / "config" / "dot_bien_dinh_ky.json").write_text(json.dumps({"dot_bien": so}), encoding="utf-8",
                                                               newline="\n")
    return tmp_path


def test_cli_in_ma_cua_manh_va_fail_closed(tmp_path, capsys):
    goc = _so_tam(tmp_path, _ds({"a": 3, "b": 1}))
    assert CM.main(["--so-manh", "2", "--manh", "0", "--goc", str(goc)]) == 0
    assert capsys.readouterr().out.strip() == "a-0,a-1,a-2"
    assert CM.main(["--so-manh", "2", "--manh", "1", "--goc", str(goc)]) == 0
    assert capsys.readouterr().out.strip() == "b-0"
    # mảnh rỗng ⇒ mã 2, KHÔNG in gì (để trống thì --chi rơi về chạy cả sổ)
    assert CM.main(["--so-manh", "3", "--manh", "2", "--goc", str(goc)]) == 2
    ra = capsys.readouterr()
    assert ra.out == "" and "rỗng" in ra.err
    for sai in (["--so-manh", "2", "--manh", "2"], ["--so-manh", "2", "--manh", "-1"]):
        assert CM.main([*sai, "--goc", str(goc)]) == 2
        assert capsys.readouterr().out == ""
    trung = _so_tam(tmp_path / "t", _ds({"a": 1}) + [{"ma": "a-0", "test": "b"}])
    assert CM.main(["--so-manh", "2", "--manh", "0", "--goc", str(trung)]) == 2
    assert "mã trùng" in capsys.readouterr().err
    assert CM.main(["--so-manh", "2", "--manh", "0", "--goc", str(tmp_path / "khong-co")]) == 2


def test_workflow_lay_so_manh_tu_ma_tran_va_gom_ket_qua():
    yaml = pytest.importorskip("yaml")
    wf = yaml.safe_load((GOC / ".github/workflows/dot-bien-dinh-ky.yml").read_text(encoding="utf-8"))
    tr = wf.get("on", wf.get(True))
    assert "tools/chia_manh_dot_bien.py" in tr["pull_request"]["paths"]
    manh = wf["jobs"]["manh"]
    assert manh["strategy"]["fail-fast"] is False and len(manh["strategy"]["matrix"]["manh"]) >= 2
    # 11/12/2026 (bác sĩ «A — 6 mảnh»): ma trận là 1…N liên tiếp (tên job «mảnh k» khớp chỉ số), trần 60 phút.
    # 21/12/2026 (bác sĩ «Duyệt thêm mảnh 7»): N = 7 — sổ 5298 mã chạm 85 % trần với 6 mảnh.
    # 29/12/2026: N = 8 — sổ 9582 mã, mảnh nặng nhất dự báo 36,1 phút > 60 % trần với 7 mảnh.
    assert manh["strategy"]["matrix"]["manh"] == list(range(1, 9)) and manh["timeout-minutes"] == 60
    lenh = [s["run"] for s in manh["steps"] if "kiem_dot_bien_dinh_ky.py" in str(s.get("run", ""))]
    assert len(lenh) == 1
    dong = [d.strip() for d in lenh[0].splitlines() if d.strip() and not d.strip().startswith("#")]
    # số mảnh và chỉ số mảnh lấy từ chính ma trận — không có hằng nào có thể lệch với số phần tử ma trận
    assert dong[0] == ("MA=$(python tools/chia_manh_dot_bien.py --so-manh ${{ strategy.job-total }} "
                       "--manh ${{ strategy.job-index }})")
    assert dong[1].startswith('python tools/kiem_dot_bien_dinh_ky.py --tai-cho --chi "$MA"')
    gom = wf["jobs"]["dot-bien"]
    # 21/12/2026 («Duyệt A», A4): PR nháp bỏ qua cùng điều kiện với `manh`; mọi trường hợp khác vẫn `always()`.
    assert gom["if"] == ("${{ always() && (github.event_name != 'pull_request' || "
                         "!github.event.pull_request.draft) }}")
    assert gom["needs"] == ["manh"] and gom["name"] == "dot-bien"
    kiem = gom["steps"][0]
    assert kiem["env"]["KET_QUA"] == "${{ needs.manh.result }}"
    assert kiem["run"].splitlines()[0].strip() == ('[ "$KET_QUA" = "success" ] || '
                                                   '{ echo "mảnh đột biến: $KET_QUA" >&2; exit 1; }')
