"""Chốt chia mảnh làn Windows của offline-ci — 13/12/2026.

Bác sĩ duyệt nguyên văn: «Đồng ý chia làn Windows CI thành 3 mảnh chạy song song». Chia mảnh chỉ được phép nếu
mỗi tệp test chạy ở ĐÚNG MỘT mảnh: sót một tệp là bớt test lặng lẽ, trùng là phí máy và che lỗi phụ thuộc thứ tự.
Các test dưới đây canh ba lớp: `chia()` là phân hoạch, `loc_items()` lọc đúng mảnh, `kiem()` (job `ci-ok`) bắt
được mọi kiểu lệch (thiếu mảnh, trùng, sót tệp, tệp lạ, danh sách khác nhau, mảnh rỗng).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import chia_manh_ci as CMC

GOC = Path(__file__).resolve().parent.parent


def _tep_test_that() -> list:
    return sorted(p.relative_to(GOC).as_posix() for p in (GOC / "tests").rglob("test_*.py"))


# ── doc_manh ──
@pytest.mark.parametrize("chuoi, mong", [("", None), ("  ", None), (None, None), ("1/3", (1, 3)), ("3/3", (3, 3)),
                                         (" 2/5 ", (2, 5))])
def test_doc_manh_hop_le(chuoi, mong):
    assert CMC.doc_manh(chuoi) == mong


@pytest.mark.parametrize("chuoi", ["0/3", "4/3", "1/1", "1/0", "a/3", "1-3", "1/3/3", "-1/3", "1/"])
def test_doc_manh_sai_thi_dung_ngay(chuoi):
    with pytest.raises(ValueError):
        CMC.doc_manh(chuoi)


# ── chia ──
@pytest.mark.parametrize("n", [2, 3, 4, 5])
def test_chia_la_phan_hoach_tren_tep_test_that(n):
    tep = _tep_test_that()
    assert len(tep) > 100, "không thu được tệp test thật — phép thử vô nghĩa"
    phan = CMC.chia(tep, n, CMC.nap_thoi_luong())
    assert set(phan) == set(tep), "có tệp test không được gán mảnh"
    assert set(phan.values()) == set(range(1, n + 1)), "có mảnh rỗng"


def test_chia_tat_dinh_khong_phu_thuoc_thu_tu_vao():
    tep = _tep_test_that()
    tl = CMC.nap_thoi_luong()
    assert CMC.chia(tep, 3, tl) == CMC.chia(list(reversed(tep)), 3, tl) == CMC.chia(tep + tep[:7], 3, tl)


def test_chia_can_bang_theo_thoi_luong():
    tl = CMC.nap_thoi_luong()
    assert len(tl) > 500, "bảng thời lượng Windows thiếu — mảnh sẽ lệch"
    phan = CMC.chia(tl, 3, tl)
    tai = [sum(tl[t] for t, m in phan.items() if m == k) for k in (1, 2, 3)]
    assert max(tai) - min(tai) <= max(tl.values()), f"mảnh lệch quá một tệp dài nhất: {tai}"


def test_tep_chua_co_so_do_van_duoc_chia():
    phan = CMC.chia(["tests/test_moi_a.py", "tests/test_moi_b.py", "tests/test_cu.py"], 2, {"tests/test_cu.py": 9.0})
    assert set(phan) == {"tests/test_moi_a.py", "tests/test_moi_b.py", "tests/test_cu.py"}
    assert set(phan.values()) == {1, 2}


def test_bang_thoi_luong_hong_thi_rong(tmp_path):
    (tmp_path / "a.json").write_text("{khong phai json", encoding="utf-8", newline="\n")
    (tmp_path / "b.json").write_text('{"thoi_luong": [1, 2]}', encoding="utf-8", newline="\n")
    assert CMC.nap_thoi_luong(tmp_path / "a.json") == {}
    assert CMC.nap_thoi_luong(tmp_path / "b.json") == {}
    assert CMC.nap_thoi_luong(tmp_path / "khong-co.json") == {}


# ── kiem ──
def _ket_qua(n: int = 3, tep=None) -> list:
    tep = sorted(tep or [f"tests/test_{i:02d}.py" for i in range(12)])
    phan = CMC.chia(tep, n, {})
    return [{"manh": k, "so_manh": n, "tat_ca": list(tep), "chon": sorted(t for t, m in phan.items() if m == k),
             "so_test_chon": 5, "so_test_tat_ca": 60} for k in range(1, n + 1)]


def test_kiem_dat_khi_du_manh_roi_nhau():
    assert CMC.kiem(_ket_qua()) == []


def test_kiem_bat_khong_co_ket_qua():
    assert CMC.kiem([]) and "không có kết quả" in CMC.kiem([])[0]


def test_kiem_bat_thieu_mot_manh():
    loi = CMC.kiem(_ket_qua()[:2])
    assert any("thiếu mảnh [3]" in d for d in loi), loi
    assert any("không mảnh nào chạy" in d for d in loi), loi


def test_kiem_bat_manh_chay_trung():
    kq = _ket_qua()
    loi = CMC.kiem(kq + [dict(kq[0])])
    assert any("mảnh chạy trùng" in d for d in loi), loi
    assert any("chạy ở nhiều mảnh" in d for d in loi), loi


def test_kiem_bat_tep_sot():
    kq = _ket_qua()
    kq[1]["chon"] = kq[1]["chon"][1:]
    assert any("không mảnh nào chạy" in d for d in CMC.kiem(kq))


def test_kiem_bat_tep_ngoai_danh_sach():
    kq = _ket_qua()
    kq[2]["chon"] = kq[2]["chon"] + ["tests/test_la.py"]
    assert any("ngoài danh sách thu thập" in d for d in CMC.kiem(kq))


def test_kiem_bat_danh_sach_thu_thap_khac_nhau():
    kq = _ket_qua()
    kq[0]["tat_ca"] = kq[0]["tat_ca"][:-1]
    assert any("danh sách tệp test khác nhau" in d for d in CMC.kiem(kq))


def test_kiem_bat_manh_rong():
    kq = _ket_qua()
    kq[1]["so_test_chon"] = 0
    assert any("không chạy tệp/test nào" in d for d in CMC.kiem(kq))


def test_kiem_bat_so_manh_khac_nhau_va_khong_hop_le():
    kq = _ket_qua()
    kq[0]["so_manh"] = 4
    assert "khác nhau" in CMC.kiem(kq)[0]
    assert "không hợp lệ" in CMC.kiem([dict(_ket_qua()[0], so_manh=1)])[0]


def test_kiem_bat_manh_ngoai_khoang():
    kq = _ket_qua()
    kq[2]["manh"] = 7
    assert any("mảnh ngoài 1…3" in d for d in CMC.kiem(kq))


def test_lenh_kiem_ma_thoat(tmp_path):
    for r in _ket_qua():
        d = tmp_path / f"offline-ci-results-windows-{r['manh']}"
        d.mkdir()
        (d / CMC.TEN_KET_QUA).write_text(json.dumps(r), encoding="utf-8", newline="\n")
    assert CMC.main(["kiem", str(tmp_path)]) == 0
    (tmp_path / "offline-ci-results-windows-3" / CMC.TEN_KET_QUA).unlink()
    assert CMC.main(["kiem", str(tmp_path)]) == 1
    assert CMC.main(["kiem", str(tmp_path / "rong")]) == 1


# ── loc_items ──
class _Item(SimpleNamespace):
    pass


def _config(goc: Path, bo: list):
    return SimpleNamespace(rootpath=goc, hook=SimpleNamespace(pytest_deselected=lambda items: bo.extend(items)))


def test_loc_items_giu_dung_manh_va_ghi_ket_qua(tmp_path):
    items = [_Item(path=tmp_path / "tests" / f"test_{i}.py", ten=f"{i}-{j}") for i in range(6) for j in range(3)]
    ket_qua = []
    for k in (1, 2, 3):
        bo: list = []
        con = list(items)
        CMC.loc_items(_config(tmp_path, bo), con, f"{k}/3", tmp_path / f"kq{k}")
        assert len(con) + len(bo) == len(items) and not set(map(id, con)) & set(map(id, bo))
        ket_qua.append(json.loads((tmp_path / f"kq{k}" / CMC.TEN_KET_QUA).read_text(encoding="utf-8")))
    assert CMC.kiem(ket_qua) == []
    assert sum(r["so_test_chon"] for r in ket_qua) == len(items)


def test_loc_items_khong_bien_thi_khong_dung(tmp_path):
    items = [_Item(path=tmp_path / "tests" / "test_a.py")]
    CMC.loc_items(_config(tmp_path, []), items, "", tmp_path / "kq")
    assert len(items) == 1 and not (tmp_path / "kq").exists()


def test_loc_items_manh_rong_thi_bao_loi(tmp_path):
    items = [_Item(path=tmp_path / "tests" / "test_a.py")]
    with pytest.raises(ValueError, match="rỗng"):
        CMC.loc_items(_config(tmp_path, []), items, "2/2", tmp_path / "kq")


# ── đầu-cuối: pytest thật qua conftest ──
def test_dau_cuoi_ba_manh_phu_du_bo(tmp_path):
    """Chạy pytest thật (collect-only) trên vài tệp test với EBM_CI_SHARD=k/3: hợp các mảnh = toàn bộ, rời nhau."""
    tep = _tep_test_that()[:9]
    ket_qua = []
    for k in (1, 2, 3):
        moi_truong = dict(os.environ, EBM_CI_SHARD=f"{k}/3", RESULTS_DIR=str(tmp_path / f"m{k}"),
                          PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--collect-only", "-p", "no:cacheprovider", *tep],
                           cwd=GOC, env=moi_truong, capture_output=True, text=True, encoding="utf-8", timeout=300)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        ket_qua.append(json.loads((tmp_path / f"m{k}" / CMC.TEN_KET_QUA).read_text(encoding="utf-8")))
    assert CMC.kiem(ket_qua) == []
    assert sorted(ket_qua[0]["tat_ca"]) == sorted(tep)


def test_dau_cuoi_bien_sai_thi_pytest_dung(tmp_path):
    moi_truong = dict(os.environ, EBM_CI_SHARD="4/3", RESULTS_DIR=str(tmp_path), PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--collect-only", "-p", "no:cacheprovider",
                        _tep_test_that()[0]], cwd=GOC, env=moi_truong, capture_output=True, text=True,
                       encoding="utf-8", timeout=300)
    assert r.returncode != 0 and "chia mảnh CI" in (r.stdout + r.stderr)


def test_bien_chia_manh_khong_lot_xuong_tien_trinh_con():
    """Chạy dưới một mảnh CI thì conftest đã lấy biến ra — test con gọi `python -m pytest` không thừa hưởng nó."""
    assert "EBM_CI_SHARD" not in os.environ


def test_dau_cuoi_tien_trinh_con_khong_thay_bien_chia_manh(tmp_path):
    """Chạy THẬT (không collect-only) test ở trên dưới đúng mảnh chứa nó: biến lọt xuống ⇒ test con đỏ ⇒ test này đỏ."""
    ban_than = "tests/test_chia_manh_ci_20261213.py"
    khac = "tests/test_offline_ci_workflow_20261002.py"
    k = CMC.chia([ban_than, khac], 2, CMC.nap_thoi_luong())[ban_than]
    moi_truong = dict(os.environ, EBM_CI_SHARD=f"{k}/2", RESULTS_DIR=str(tmp_path), PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        f"{ban_than}::test_bien_chia_manh_khong_lot_xuong_tien_trinh_con", khac],
                       cwd=GOC, env=moi_truong, capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    kq = json.loads((tmp_path / CMC.TEN_KET_QUA).read_text(encoding="utf-8"))
    assert kq["chon"] == [ban_than] and kq["so_test_chon"] == 1, kq
