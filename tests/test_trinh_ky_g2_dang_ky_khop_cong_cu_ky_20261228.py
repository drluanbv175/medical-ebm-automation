"""28/12/2026 — trợ lý trình ký G2 hỏi đủ phần đăng ký mà approve_gate đòi, ở mọi thiết kế và mọi kiểu tuyển mẫu.

Lộ ra khi cho bác sĩ điền quyết định của Hội đồng bằng một phiếu trên bản đồ 3D: tổng quan hệ thống không tuyển
người mới thì trợ lý ghi NOT_REQUIRED, còn approve_gate đòi REGISTERED. Bác sĩ trả lời hết mười mấy câu, gõ KY THAT
rồi mới bị từ chối.
Dữ liệu tự đặt; không ký, không ghi sổ cái."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools"))
import approve_gate as AG  # noqa: E402
import trinh_ky_cong as TK  # noqa: E402

TRA_LOI = {"Người ký": "HDDD-01", "Tên/mã Hội đồng": "HDDD", "SỐ quyết định": "12/QĐ", "NGÀY phê duyệt": "2026-12-01",
           "Phiên bản đề cương": "v1.0", "Registry đã đăng ký": "PROSPERO", "Mã đăng ký": "CRD42026000001",
           "Ngày đăng ký": "2026-11-20", "SR/MA": "2026-11-21", "Phạm vi": ""}
KIEU = {"PROSPECTIVE_NEW_PARTICIPANTS": "1", "RETROSPECTIVE_SECONDARY_DATA": "2", "NOT_APPLICABLE": "3"}


def _phong_van(monkeypatch, thu_muc: Path, kieu: str) -> dict:
    """Trả lời theo chữ của câu hỏi, không theo thứ tự: thêm bớt câu thì chỉ hỏng khi có câu lạ."""
    muc: list[str] = []
    monkeypatch.setattr("builtins.print", lambda *a, **_k: muc.append(" ".join(map(str, a))))

    def go(cau: str) -> str:
        if "Chọn số" in cau:
            hoi = next(x for x in reversed(muc) if ") " not in x)
            return KIEU[kieu] if "Kiểu tuyển mẫu" in hoi else "2" if "Hiệu lực" in hoi or "ICF" in hoi else "1"
        return next(v for k, v in TRA_LOI.items() if cau.strip().startswith(k))
    monkeypatch.setattr("builtins.input", go)
    return TK.phong_van_g2(thu_muc)


@pytest.mark.parametrize("kieu", list(KIEU))
@pytest.mark.parametrize("thiet_ke", ["rct", "cohort", "case_control", "cross_sectional", "diagnostic", "sr_ma", ""])
def test_tro_ly_hoi_du_phan_dang_ky_ma_cong_cu_ky_doi(tmp_path, monkeypatch, thiet_ke, kieu):
    if thiet_ke == "rct" and kieu != "PROSPECTIVE_NEW_PARTICIPANTS":
        pytest.skip("thử nghiệm ngẫu nhiên chỉ có tuyển người mới, công cụ ký từ chối kiểu khác")
    thu_muc = tmp_path / "exports" / "de-tai"
    thu_muc.mkdir(parents=True)
    ghim = {"design_code": thiet_ke} if thiet_ke else {}
    for ten, nd in (("study_meta.json", ghim), ("G2_checkpoint.json", {"design_code": thiet_ke})):
        (thu_muc / ten).write_text(json.dumps(nd), encoding="utf-8", newline="\n")
    ho_so = thu_muc / "G2_A3_ETHICS_PACKAGE_de-tai.md"
    ho_so.write_text("# Hồ sơ\n", encoding="utf-8", newline="\n")
    with monkeypatch.context() as m:
        tl = _phong_van(m, thu_muc, kieu)
    phai = kieu == "PROSPECTIVE_NEW_PARTICIPANTS" or thiet_ke == "sr_ma"
    assert tl["g2_registration_status"] == ("REGISTERED" if phai else "NOT_REQUIRED")
    assert ("g2_registration_id" in tl) is phai and ("g2_first_search_date" in tl) is (thiet_ke == "sr_ma")
    nhan: list = []
    monkeypatch.setattr(AG, "_ky_co_hoan_nguyen", lambda a: nhan.append(a) or 0)
    monkeypatch.setattr(sys, "argv", TK.soan_lenh("G2", "de-tai", ho_so, tl)[1:])
    assert AG.main() == 0
    _moi, loi = AG._prepare_g2_attestation(nhan[0], ho_so, ho_so.read_text(encoding="utf-8"), thu_muc)
    assert loi == [], "trả lời hết câu của trợ lý thì công cụ ký không còn đòi gì thêm"
