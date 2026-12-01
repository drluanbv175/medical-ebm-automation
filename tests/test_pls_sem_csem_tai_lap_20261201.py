"""PLS-SEM — plspredict của cSEM phải TÁI LẬP theo hạt giống (01/12/2026).

Lỗi thật: `cSEM::resampleData(.seed = NULL)` gọi `set.seed(seed = NULL)` — gieo lại theo đồng hồ/PID — nên lời
`set.seed(SEED + j - 1L)` đặt TRƯỚC `cSEM::predict(.r = lap)` không có tác dụng: nếp gấp chéo đổi mỗi lượt. Đo trên máy:
hai lượt cùng script, cùng dữ liệu nhóm nữ 59 ca khác 315 trường, CHỈ ở `csem/plspredict`. Trên CI, kịch bản giả lập
PLS-SEM đỏ/xanh xen kẽ trên CÙNG commit (lượt 1 chỉ NC_nu lỗi, lượt 2 MT1 + NC_nu) — kiểm chéo seminr ↔ cSEM thành
một phép rút thăm mỗi lượt. Sửa tại nguồn: `lap` lần `.r = 1` với `.seed` tường minh rồi lấy trung bình chỉ số —
đúng phép gộp của `predict(.r = lap)` (chỉ số từng lần lặp, `Reduce("+", …)/.r`, cSEM 0.7.1). Không nới chốt kiểm chéo.

Phép thử R tự bỏ qua khi máy không có R/seminr/cSEM (CI chỉ cài R ở job giả lập PLS-SEM). Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import csv
import json
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import pls_sem as PLS  # noqa: E402

from tests.test_pls_sem_20261123 import _sap  # noqa: E402


def _cac_loi_goi(ma_r: str, ham: str) -> list[str]:
    """Đối số của từng lời gọi `ham(` trên DÒNG THI HÀNH (bỏ dòng chú thích R) — khớp cân ngoặc."""
    than = "\n".join(x for x in ma_r.splitlines() if not x.lstrip().startswith("#"))
    ra = []
    for m in re.finditer(re.escape(ham) + r"\(", than):
        sau, sau_mo = m.end(), 1
        i = sau
        while i < len(than) and sau_mo:
            sau_mo += {"(": 1, ")": -1}.get(than[i], 0)
            i += 1
        ra.append(than[sau:i - 1])
    return ra


def test_moi_loi_goi_csem_predict_mang_hat_giong_tuong_minh():
    goi = _cac_loi_goi(PLS.R.kich_ban_pls_sem(), "cSEM::predict")
    assert goi, "script PLS-SEM không còn gọi cSEM::predict — cập nhật phép thử"
    for g in goi:
        assert re.search(r"\.seed\s*=", g), f"cSEM::predict thiếu .seed (set.seed bên ngoài vô hiệu): {g}"
        assert re.search(r"\.r\s*=\s*1L?\b", g), f"cSEM chỉ nhận .seed khi .r = 1: {g}"


def test_moi_lan_lay_mau_lai_csem_mang_hat_giong():
    """Mọi lời gọi cSEM có lấy mẫu lại (.resample_method) cũng phải truyền .seed — cùng cơ chế set.seed(NULL)."""
    than = "\n".join(x for x in PLS.R.kich_ban_pls_sem().splitlines() if not x.lstrip().startswith("#"))
    for m in re.finditer(r"\.resample_method\s*=", than):
        doan = than[m.start():m.start() + 200]
        assert re.search(r"\.seed\s*=", doan), doan


def _r_san_sang() -> bool:
    try:
        rs, ma, _ = PLS._r_san_sang()
    except Exception:  # noqa: BLE001
        return False
    return rs is not None and ma == 0


def _du_lieu(p: Path, muc: list[str], n: int = 120) -> None:
    rng = random.Random(1201)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(muc)
        for _ in range(n):
            gt, hbx = rng.gauss(0, 1), [rng.gauss(0, 1) for _ in range(3)]
            hb = (0.5 * hbx[0] + 0.4 * hbx[1] + 0.3 * hbx[2]) / 0.707
            nt = 0.4 * gt + 0.3 * hb + rng.gauss(0, 0.8)
            tt = 0.3 * gt + 0.4 * nt + 0.2 * hb + rng.gauss(0, 0.75)
            r = [0.8 * gt + rng.gauss(0, 0.6) for _ in range(3)] + hbx + \
                [0.8 * nt + rng.gauss(0, 0.6) for _ in range(3)] + [0.8 * tt + rng.gauss(0, 0.6) for _ in range(3)]
            w.writerow([repr(x) for x in r])


@pytest.mark.skipif(not _r_san_sang(), reason="máy không có R hoặc thiếu seminr/cSEM")
def test_r_plspredict_csem_hai_luot_giong_het(tmp_path):
    mh = PLS.doc_sap(_sap())
    mh["bootstrap"] = 100
    muc = [m for c in mh["cau_truc"] for m in c["muc"]]
    p = tmp_path / "d.csv"
    _du_lieu(p, muc)
    ch = PLS.cau_hinh_r(mh, PLS.S.sha256_tep(p), luot_mc=2)
    (tmp_path / "ch.json").write_text(json.dumps(ch), encoding="utf-8", newline="\n")
    (tmp_path / "pls.R").write_text(PLS.R.kich_ban_pls_sem(), encoding="utf-8", newline="\n")
    rs = PLS.R.tim_r()
    kq = []
    for i in (1, 2):
        ra = tmp_path / f"kq{i}.json"
        ma, _o, err = PLS.R.chay_r(rs, [str(tmp_path / "pls.R"), str(p), str(ra), str(tmp_path / "ch.json")],
                                   thu_muc=tmp_path, thoi_han=900)
        k = json.loads(ra.read_text(encoding="utf-8"))
        assert ma == 0 and not k["loi"], err[-500:]
        kq.append(k)
    pp1, pp2 = kq[0]["csem"]["plspredict"], kq[1]["csem"]["plspredict"]
    assert pp1["luot_doi_chieu"] and pp1["luot"]
    assert pp1 == pp2                                  # cùng hạt giống ⇒ cùng nếp gấp ⇒ cùng chỉ số, tới chữ số cuối
    assert kq[0]["csem"]["bootstrap"] == kq[1]["csem"]["bootstrap"]
