"""Cân mảnh sổ đột biến theo THỜI GIAN chạy của từng tệp test (10/12/2026).

Lượt `dot-bien` của PR #578 (head 83ca205e): bốn mảnh bằng nhau về SỐ mã (848) nhưng mảnh 3 bị HUỶ ở phút 60 trong
khi mảnh 4 xong ở phút 27 — tệp test chậm (14 giây một lượt × 78 đột biến) dồn về một mảnh. Chốt ở đây: chi phí nhóm
= (số đột biến + 1) × giây một lượt; tệp chưa đo dùng trung vị; bảng vắng/hỏng ⇒ cảnh báo + cân theo số (vẫn đủ sổ);
ô không phải số dương bị bỏ; CLI đọc bảng thật của repo; bảng thật chia đúng số mảnh của workflow, cân trong giới
hạn LPT, và mảnh nặng nhất dự báo còn dưới trần job có đệm (11/12/2026: mảnh 3 của #605 bị huỷ ở phút 60).
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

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


def _nhom_cua(manh: list) -> list:
    return [sorted({m.split("-")[0] for m in mm}) for mm in manh]


def test_tep_cham_dung_rieng_mot_manh():
    ds = _ds({"a": 2, "b": 2, "c": 2})
    # theo số: a(3)→0, b(3)→1, c(3)→0 (hoà, chỉ số nhỏ hơn)
    assert _nhom_cua(CM.chia(ds, 2)) == [["a", "c"], ["b"]]
    # theo giờ: a(3×10=30)→0, b(3)→1, c(3)→1 — tệp chậm đứng riêng
    tg = {"a": 10.0, "b": 1.0, "c": 1.0}
    assert _nhom_cua(CM.chia(ds, 2, tg)) == [["a"], ["b", "c"]]
    assert CM.tai_du_bao(ds, 2, tg) == [30.0, 6.0]


def test_tep_chua_do_dung_trung_vi_cua_bang():
    ds = _ds({"a": 1, "b": 1, "c": 1})
    tg = {"a": 10.0, "b": 2.0}  # trung vị 6 ⇒ c = 2 × 6 = 12
    assert sorted(CM.tai_du_bao(ds, 3, tg)) == [4.0, 12.0, 20.0]


def test_bang_rong_la_can_theo_so_nhu_cu():
    ds = _ds({"a": 10, "b": 7, "c": 6, "d": 3, "e": 3, "f": 1})
    assert CM.chia(ds, 3, {}) == CM.chia(ds, 3)
    assert CM.tai_du_bao(ds, 3, {}) == [13.0, 12.0, 11.0]


def _goc_tam(tmp_path: Path, ds: list, bang) -> Path:
    (tmp_path / "config").mkdir(parents=True)
    so = [{"ma": m["ma"], "tep": "x.py", "cu": "a", "moi": "b", "test": m["test"]} for m in ds]
    (tmp_path / "config" / "dot_bien_dinh_ky.json").write_text(json.dumps({"dot_bien": so}), encoding="utf-8",
                                                               newline="\n")
    if bang is not None:
        (tmp_path / CM.BANG_THOI_GIAN).write_text(bang if isinstance(bang, str) else json.dumps(bang),
                                                  encoding="utf-8", newline="\n")
    return tmp_path


def test_doc_bang_bo_o_khong_phai_so_duong(tmp_path):
    goc = _goc_tam(tmp_path, _ds({"a": 1}), {"giay": {"a": 4, "b": 0, "c": -2, "d": "5", "e": True, "f": 1.5}})
    assert CM.doc_thoi_gian(goc) == {"a": 4.0, "f": 1.5}


def test_bang_vang_hoac_hong_thi_canh_bao_va_can_theo_so(tmp_path, capsys):
    for i, bang in enumerate((None, "{hỏng", {"giay": [1, 2]}, {"khac": {}})):
        goc = _goc_tam(tmp_path / str(i), _ds({"a": 1}), bang)
        assert CM.doc_thoi_gian(goc) == {}
        assert "cân mảnh theo SỐ đột biến" in capsys.readouterr().err


def test_chi_thieu_chi_do_dich_chua_co_gio_va_giu_so_cu(tmp_path, monkeypatch):
    goc = _goc_tam(tmp_path, _ds({"a": 2, "b": 1, "c": 1}), {"_ghi_chu": "x", "giay": {"a": 10, "z": 7}})
    assert CM.con_thieu_gio(goc) == ["b", "c"]
    da_do = []
    monkeypatch.setattr(CM, "do_thoi_gian",
                        lambda g, cac_test=None: da_do.extend(cac_test) or {t: 8.0 for t in cac_test})
    assert CM.main(["--do-thoi-gian", "--chi-thieu", "--goc", str(goc)]) == 0
    assert da_do == ["b", "c"] and CM.con_thieu_gio(goc) == []
    bang = json.loads((goc / CM.BANG_THOI_GIAN).read_text(encoding="utf-8"))
    assert bang == {"_ghi_chu": "x", "giay": {"a": 10, "b": 6.0, "c": 6.0, "z": 7}}


def test_do_thoi_gian_chi_chay_dich_duoc_yeu_cau(tmp_path, monkeypatch):
    goc, chay = _goc_tam(tmp_path, _ds({"a": 1, "b": 1}), {"giay": {"a": 1}}), []
    monkeypatch.setattr(CM.subprocess, "run",
                        lambda lenh, **k: chay.append(lenh[-1]) or type("R", (), {"returncode": 0})())
    assert set(CM.do_thoi_gian(goc, cac_test=["b"])) == {"b"} and chay == ["b"]


def test_cli_doc_bang_cua_repo(tmp_path, capsys):
    ds = _ds({"a": 2, "b": 2, "c": 2})
    goc = _goc_tam(tmp_path, ds, {"giay": {"a": 10, "b": 1, "c": 1}})
    assert CM.main(["--so-manh", "2", "--manh", "0", "--goc", str(goc)]) == 0
    assert capsys.readouterr().out.strip() == "a-0,a-1"
    assert CM.main(["--so-manh", "2", "--manh", "1", "--goc", str(goc)]) == 0
    assert capsys.readouterr().out.strip() == "b-0,b-1,c-0,c-1"
    # thiếu --so-manh/--manh (không phải chế độ đo) ⇒ mã 2, không in mã nào
    assert CM.main(["--goc", str(goc)]) == 2
    assert capsys.readouterr().out == ""


def test_bang_that_phu_so_va_bon_manh_can_theo_gio():
    ds = KDB.doc_so(GOC)
    tg = CM.doc_thoi_gian(GOC)
    assert tg, f"{CM.BANG_THOI_GIAN} vắng/hỏng — đo lại: python tools/chia_manh_dot_bien.py --do-thoi-gian"
    cac_test = {m["test"] for m in ds}
    # 22/12/2026: đích test chưa có giờ bị coi như trung vị (~3 giây); tệp ~190 giây/đột biến lọt qua ngưỡng phủ 80 % cũ
    # ⇒ mảnh 4 của #754 bị huỷ ở phút 60. Bảng phải phủ ĐỦ.
    assert CM.con_thieu_gio(GOC) == [], (
        "đích test chưa có giờ — chạy: python tools/chia_manh_dot_bien.py --do-thoi-gian --chi-thieu")
    tai = CM.tai_du_bao(ds, _ma_tran_workflow()[0], tg)
    don_gia = CM._don_gia(sorted(cac_test), tg)
    nhom_nang_nhat = max((sum(1 for m in ds if m["test"] == t) + 1) * don_gia[t] for t in cac_test)
    # cận LPT theo GIỜ: chênh giữa mảnh nặng nhất và nhẹ nhất không vượt nhóm nặng nhất
    assert max(tai) - min(tai) <= nhom_nang_nhat


#: Phút dựng máy CI (checkout + cài thư viện + lượt nền) cộng vào dự báo; đệm 15 % cho dao động tốc độ máy CI.
PHUT_DUNG_MAY = 5
DEM = 0.85
CHAM_BON_LUONG = 1.65
#: Trần cho dự báo của CẢ mảnh. 23/12/2026: 28 mảnh của bốn lượt CI thật (51312424247, 51313123870, 51324076068,
#: 51335653391) chạy 14–35 phút trong khi công thức cũ (cộng dồn như một luồng) báo 51 phút; công thức bốn luồng báo 24
#: phút, mảnh chậm nhất thật (34,5 phút) lâu gấp 1,43 lần dự báo. Vì vậy dự báo chỉ được tới 85 % / 1,43 ≈ 60 % trần:
#: mảnh chậm nhất khi đó vẫn xong dưới 85 % trần.
DEM_MANH = 0.6


def _so_luong_workflow() -> int:
    """Số luồng thật của mỗi mảnh — đọc từ dòng lệnh `--song-song N` của workflow, không chép tay."""
    lenh = (GOC / ".github" / "workflows" / "dot-bien-dinh-ky.yml").read_text(encoding="utf-8")
    so = {int(x) for x in re.findall(r"^\s+python tools/kiem_dot_bien_dinh_ky\.py .*--song-song (\d+)", lenh, re.M)}
    assert len(so) == 1, f"workflow phải khai đúng một số luồng, đang có {sorted(so)}"
    return so.pop()


def _ma_tran_workflow() -> tuple:
    """(số mảnh, timeout-minutes) của job «manh» trong workflow dot-bien-dinh-ky — đọc từ YAML thật."""
    import yaml

    wf = yaml.safe_load((GOC / ".github" / "workflows" / "dot-bien-dinh-ky.yml").read_text(encoding="utf-8"))
    job = wf["jobs"]["manh"]
    return len(job["strategy"]["matrix"]["manh"]), int(job["timeout-minutes"])


def test_manh_nang_nhat_du_bao_duoi_tran_job():
    """11/12/2026: sổ ~3660 mã ⇒ bốn mảnh vượt trần 60 phút (mảnh 3 của #605 huỷ ở 708/918). Chốt SỚM ở lane test
    nhanh: mảnh nặng nhất (bảng giờ đo trên CI, chia số luồng) + phút dựng máy phải ≤ 60 % trần — đỏ là phải
    thêm mảnh vào ma trận workflow (hoặc làm nhanh tệp test chậm), KHÔNG nâng trần cho qua."""
    so_manh, tran = _ma_tran_workflow()
    tai = CM.tai_du_bao(KDB.doc_so(GOC), so_manh, CM.doc_thoi_gian(GOC))
    # 22/12/2026 (#754): mỗi nhóm (một đích test) chạy trọn trên MỘT luồng, bốn luồng cùng chạy thì mỗi lượt lâu gấp
    # ~1,65 (đo trên lượt CI 51021258319) — một nhóm quá nặng đủ làm mảnh bị huỷ dù tổng tải vẫn dưới trần.
    so_mt = Counter(m["test"] for m in KDB.doc_so(GOC))
    tg = CM.doc_thoi_gian(GOC)
    nang, tep = max(((n + 1) * tg.get(t, 0) * CHAM_BON_LUONG / 60, t) for t, n in so_mt.items())
    assert nang + PHUT_DUNG_MAY <= DEM * tran, f"{tep}: một mình {nang:.1f} phút trên một luồng — làm nhanh tệp này"
    nang_nhat = max(tai) / 60 * CHAM_BON_LUONG / _so_luong_workflow() + PHUT_DUNG_MAY
    assert nang_nhat <= DEM_MANH * tran, (
        f"mảnh nặng nhất dự báo {nang_nhat:.1f} phút > {DEM_MANH:.0%} trần {tran} phút với {so_manh} mảnh — thêm "
        f"mảnh vào matrix.manh của .github/workflows/dot-bien-dinh-ky.yml")
