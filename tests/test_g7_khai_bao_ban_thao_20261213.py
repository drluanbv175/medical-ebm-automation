"""G7-HUMAN-02 mở rộng (13/12/2026): năm khai báo ICMJE phải có NGAY TRONG văn bản bản thảo.

Rà soát độc lập (phiên đám mây 13/12, bác sĩ «Gửi sang Mac») ghi hở «G7 trục đạo đức: khai AI/COI ngay trong bản thảo»:
trước đây G7-HUMAN-02 chỉ đọc năm cờ ở gate_params.G7 — bản thảo mất cả mục khai báo vẫn PASS. Bản thảo tổng hợp
ngay trong test, không đọc exports thật.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
sys.path.insert(0, str(BASE / "tests"))

import g7_quality_gate as G7Q  # noqa: E402
from test_g7_khoa_he_dot_bien_20261208 import _KHAI_BAO, _ban_thao, _cham, _ck, _meta  # noqa: E402


def _bt(khoi: str, sau: str = "## TÀI LIỆU THAM KHẢO\n1. Nguyen A. PMID: 30000001\n") -> str:
    return "## V. KẾT LUẬN\nKết luận.\n\n" + khoi + "\n" + sau


def test_du_nam_khai_bao_thi_khong_thieu():
    assert G7Q.khai_bao_trong_ban_thao(_bt("## KHAI BÁO\n" + _KHAI_BAO)) == []


def test_khong_co_muc_khai_bao():
    assert G7Q.khai_bao_trong_ban_thao(_bt("")) == ["bản thảo không có mục «KHAI BÁO»"]


def test_thieu_mot_nhan():
    khoi = "## KHAI BÁO\n" + "".join(d for d in _KHAI_BAO.splitlines(keepends=True) if not d.startswith("**Tài trợ"))
    assert G7Q.khai_bao_trong_ban_thao(_bt(khoi)) == ["bản thảo thiếu khai báo «Tài trợ»"]


def test_o_cho_cua_bo_sinh_bi_bat():
    khoi = "## KHAI BÁO\n" + _KHAI_BAO.replace("**Tài trợ:** Không nhận tài trợ.",
                                              "**Tài trợ:**  \n[CẦN — tên tổ chức, mã số, vai trò nhà tài trợ]  ")
    assert G7Q.khai_bao_trong_ban_thao(_bt(khoi)) == ["khai báo «Tài trợ» trong bản thảo còn ô chờ"]


def test_noi_dung_o_dong_sau_nhan_van_nhan():
    khoi = "## KHAI BÁO\n" + _KHAI_BAO.replace("**Tài trợ:** Không nhận tài trợ.",
                                              "**Tài trợ:**  \nKhông nhận tài trợ.  ")
    assert G7Q.khai_bao_trong_ban_thao(_bt(khoi)) == []


def test_noi_dung_khong_lan_sang_nhan_sau():
    khoi = "## KHAI BÁO\n" + _KHAI_BAO.replace("**Tài trợ:** Không nhận tài trợ.", "**Tài trợ:**")
    assert G7Q.khai_bao_trong_ban_thao(_bt(khoi)) == ["khai báo «Tài trợ» trong bản thảo còn ô chờ"]


def test_nhan_sau_tieu_de_ke_tiep_khong_tinh():
    dong = _KHAI_BAO.splitlines(keepends=True)
    khoi = "## KHAI BÁO\n" + "".join(dong[:-1])
    sau = "## TÀI LIỆU THAM KHẢO\n" + dong[-1] + "1. Nguyen A. PMID: 30000001\n"
    assert G7Q.khai_bao_trong_ban_thao(_bt(khoi, sau)) == ["bản thảo thiếu khai báo «Tính có sẵn dữ liệu»"]


def test_ban_tieng_anh():
    khoi = ("## DECLARATIONS\n**Conflicts of interest:** None declared.\n**Funding:** None.\n"
            "**Use of AI tools:** An AI tool assisted drafting; authors verified all content.\n"
            "**Author contributions:** A: conception, analysis, writing.\n"
            "**Data availability:** De-identified data available on reasonable request.\n")
    assert G7Q.khai_bao_trong_ban_thao(_bt(khoi)) == []


def test_nhan_cua_bo_sinh_run_g7_auto_deu_duoc_nhan():
    """Bộ sinh và cổng phải nói cùng một ngôn ngữ: mọi nhãn in đậm của khối «## KHAI BÁO» trong run_g7_auto.py, điền
    nội dung thật, cho đủ 5/5 — đổi nhãn ở bộ sinh mà quên cổng thì test đỏ."""
    nguon = (BASE / "tools" / "run_g7_auto.py").read_text(encoding="utf-8")
    dau = nguon.index('"## KHAI BÁO",')
    khoi = nguon[dau:nguon.index('"## TÀI LIỆU THAM KHẢO', dau)]     # mốc cuối phải ở SAU khối khai báo
    nhan = re.findall(r'"(\*\*[^*"]+\*\*)\s*"', khoi)
    assert len(nhan) >= 5, nhan
    van = "## KHAI BÁO\n" + "".join(f"{n}  \nNội dung khai báo thật của tác giả.  \n" for n in nhan)
    assert G7Q.khai_bao_trong_ban_thao(_bt(van)) == []


def test_human_02_review_khi_ban_thao_mat_muc_khai_bao():
    van = _ban_thao(bo="## KHAI BÁO")
    bao = _cham(van, meta=_meta(van))
    h02 = _ck(bao, "G7-HUMAN-02")
    assert h02["status"] == "REVIEW" and "bản thảo không có mục «KHAI BÁO»" in h02["evidence"]
    assert bao["status"] == G7Q.STATUS_DRAFT_READY


def test_human_02_pass_khi_co_ca_co_va_van_ban():
    van = _ban_thao()
    assert _ck(_cham(van, meta=_meta(van)), "G7-HUMAN-02")["status"] == "PASS"
