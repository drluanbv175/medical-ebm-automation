"""CAPA-20261212-01 hướng (2)(3): chất lượng nội dung bản tin «[EBM Alert]».

Sự cố 12/12/2026 (bản tin gửi đi, đo trên DB thật):
- PMID 43144860 in 4 lần: hai bản ghi chính (feed Europe PMC + PubMed) của cùng một bài, mỗi bản lại
  nằm ở cả mục guideline lẫn actionable (61/62 mục actionable là guideline đã in ở trên).
- Mục «Cảnh báo an toàn thuốc CHÍNH THỨC» 16 mục, chỉ 2 là thuốc người — còn lại thu hồi bánh, ngũ cốc,
  giường điện, máy thở, thuốc thú y. Bộ phân loại lúc nạp đã gắn nhãn thực phẩm/thiết bị nhưng bản tin
  không đọc nhãn đó.
- Nhãn chủ đề là nhãn của TRUY VẤN: HCC và ung thư đường mật ASCO in dưới «Tim mạch», hướng dẫn ACG xơ
  gan in dưới «Cơ xương khớp».

Test dựng EvidenceItem tạm (không DB) và thay `get_new_items`/`run_state` — gọi THẲNG
`build_alert_data` + hai hàm dựng bản tin + `notify._high_priority` thật.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import pytest  # noqa: E402

from app.models import EvidenceItem  # noqa: E402
from app.reports import alert_digest  # noqa: E402
from app.services import notify as notify_mod  # noqa: E402
from app.services.filtering import TIEN_TO_LY_DO_EOC, TIEN_TO_LY_DO_RUT_BAI  # noqa: E402
from app.services.nhan_chu_de import nhan_chu_de_hien_thi  # noqa: E402

NHOM = ("retracted", "regulatory", "ngoai_thuoc", "guidelines", "actionable", "drug_signals",
        "need_full_text")
_dem = iter(range(1, 10_000))


def _muc(**kw) -> EvidenceItem:
    mac_dinh = dict(id=next(_dem), source="pubmed", source_type="article", title="Bài thử",
                    study_type=None, safety_signal=None, classification="need_full_text",
                    is_actionable=False, reason_for_exclusion=None, pmid=None, doi=None,
                    clinical_area=None, is_mock=False, first_seen_run_id=1, reliability_tier="B")
    mac_dinh.update(kw)
    return EvidenceItem(**mac_dinh)


def _gl(**kw) -> EvidenceItem:
    kw.setdefault("study_type", "guideline")
    kw.setdefault("source_type", "guideline")
    return _muc(**kw)


def _canh_bao(**kw) -> EvidenceItem:
    kw.setdefault("source", "feed_fda_recalls")
    kw.setdefault("source_type", "drug_safety")
    kw.setdefault("study_type", "regulatory_alert")
    kw.setdefault("clinical_area", "An toàn thuốc")
    return _muc(**kw)


@pytest.fixture()
def dung(monkeypatch):
    """Trả hàm dựng bản tin từ danh sách mục (thứ tự = thứ tự điểm của get_new_items)."""
    monkeypatch.setattr(alert_digest.run_state, "run_modes", lambda ids: {i: "live" for i in ids})
    monkeypatch.setattr(alert_digest.run_state, "last_live_ok_run", lambda: None)
    monkeypatch.setattr(alert_digest.run_state, "last_finished_run", lambda: None)

    def _dung(items):
        monkeypatch.setattr(alert_digest, "get_new_items", lambda days=7, chi_live=False: list(items))
        return alert_digest.build_alert_data(days=7, chi_live=True)
    return _dung


def _ids(data, khoa):
    return [r.id for r in data[khoa]]


def _moi_muc_mot_nhom(data):
    tat = [r.id for k in NHOM for r in data[k]]
    assert len(tat) == len(set(tat)), f"một mục nằm ở nhiều nhóm: {tat}"


# ---------------------------------------------------------------------------
# Hướng (2a): khử trùng theo PMID/DOI
# ---------------------------------------------------------------------------

def test_cung_pmid_hai_nguon_chi_in_mot_lan(dung):
    """★ Ca 43144860: feed Europe PMC + PubMed cùng PMID ⇒ một bản, số gộp ghi rõ."""
    a = _gl(source="feed_epmc_practice_guideline", pmid="43144860", is_actionable=True,
            classification="actionable")
    b = _gl(source="pubmed", pmid="43144860", is_actionable=True, classification="actionable")
    data = dung([a, b])
    hp = notify_mod._high_priority(data)
    assert [r.pmid for r in hp] == ["43144860"], [r.id for r in hp]
    assert data["n_trung_gop"] == 1 and data["total_new"] == 1
    assert "Đã gộp **1** bản ghi trùng PMID/DOI" in alert_digest.render_alert_markdown(data)


def test_gop_bac_cau_qua_doi_chuan_hoa(dung):
    """PMID nối A–B, DOI (khác hoa thường, có tiền tố doi.org) nối B–C ⇒ cả ba là một bài."""
    a = _gl(pmid="111")
    b = _gl(pmid="111", doi="10.1000/ABC.1")
    c = _gl(doi="https://doi.org/10.1000/abc.1")
    data = dung([a, b, c])
    assert _ids(data, "guidelines") == [a.id]
    assert data["n_trung_gop"] == 2


def test_ban_bi_rut_thang_khi_gop(dung):
    """Gộp không bao giờ làm mất nhãn rút bài: bản sạch điểm cao hơn vẫn nhường bản bị rút."""
    sach = _gl(pmid="222", is_actionable=True, classification="actionable")
    rut = _gl(pmid="222", classification="excluded",
              reason_for_exclusion=TIEN_TO_LY_DO_RUT_BAI + " PubMed")
    data = dung([sach, rut])
    assert _ids(data, "retracted") == [rut.id]
    assert data["guidelines"] == [] and data["actionable"] == []


def test_ban_co_eoc_thang_ban_sach(dung):
    sach = _gl(pmid="333")
    eoc = _gl(pmid="333", reason_for_exclusion=TIEN_TO_LY_DO_EOC + " Europe PMC")
    data = dung([sach, eoc])
    assert _ids(data, "guidelines") == [eoc.id]
    assert "Có Expression of Concern" in alert_digest.render_alert_markdown(data)


def test_ban_actionable_thang_ban_thuong(dung):
    thuong = _muc(pmid="444")
    act = _muc(pmid="444", is_actionable=True, classification="actionable")
    data = dung([thuong, act])
    assert _ids(data, "actionable") == [act.id] and data["need_full_text"] == []


def test_khong_dinh_danh_thi_khong_gop(dung):
    a, b = _gl(title="A"), _gl(title="B")
    data = dung([a, b])
    assert _ids(data, "guidelines") == [a.id, b.id] and data["n_trung_gop"] == 0


def test_giu_thu_tu_diem(dung):
    """Đại diện giữ thứ tự gốc (điểm thay đổi thực hành giảm dần)."""
    a, b, c = _gl(pmid="1"), _gl(pmid="2"), _gl(pmid="1")
    assert _ids(dung([a, b, c]), "guidelines") == [a.id, b.id]


# ---------------------------------------------------------------------------
# Hướng (2b): mỗi mục MỘT nhóm — actionable tách khỏi guideline
# ---------------------------------------------------------------------------

def test_guideline_actionable_chi_o_muc_guideline_co_dau(dung):
    """★ 61/62 mục actionable là guideline đã in ⇒ guideline actionable chỉ ở mục guideline, mang ✅."""
    g = _gl(title="Guideline đổi thực hành", pmid="555", is_actionable=True,
            classification="actionable")
    data = dung([g])
    assert _ids(data, "guidelines") == [g.id] and data["actionable"] == []
    md = alert_digest.render_alert_markdown(data)
    assert "- ✅ **Guideline đổi thực hành**" in md
    assert "- ✅ Guideline đổi thực hành" in alert_digest.render_alert_short(data)


def test_guideline_khong_actionable_khong_dau(dung):
    g = _gl(title="Guideline thường", pmid="556")
    md = alert_digest.render_alert_markdown(dung([g]))
    assert "- **Guideline thường**" in md and "✅ **Guideline thường**" not in md


def test_canh_bao_chinh_thuc_actionable_khong_lap_o_actionable(dung):
    r = _canh_bao(title="Drug X: new contraindication", is_actionable=True,
                  source="feed_mhra_dsu", clinical_area="An toàn thuốc")
    data = dung([r])
    assert _ids(data, "regulatory") == [r.id] and data["actionable"] == []


def test_faers_actionable_vao_actionable_faers_thuong_vao_tin_hieu(dung):
    act = _muc(source="openfda", source_type="drug_safety", safety_signal="12 báo cáo",
               is_actionable=True, classification="actionable")
    thuong = _muc(source="openfda", source_type="drug_safety", safety_signal="3 báo cáo")
    data = dung([act, thuong])
    assert _ids(data, "actionable") == [act.id]
    assert _ids(data, "drug_signals") == [thuong.id]


def test_guideline_can_toan_van_khong_lap_o_muc_toan_van(dung):
    g = _gl(classification="need_full_text")
    data = dung([g])
    assert _ids(data, "guidelines") == [g.id] and data["need_full_text"] == []


def test_hon_hop_moi_muc_mot_nhom(dung):
    items = [
        _gl(pmid="1", is_actionable=True, classification="actionable"),
        _gl(pmid="1"),
        _canh_bao(clinical_area="Thu hồi thực phẩm", is_actionable=True),
        _canh_bao(source="feed_mhra_dsu", is_actionable=True),
        _muc(is_actionable=True, classification="actionable"),
        _muc(source="openfda", source_type="drug_safety", safety_signal="x", is_actionable=True),
        _muc(classification="need_full_text"),
        _gl(pmid="9", classification="excluded", reason_for_exclusion=TIEN_TO_LY_DO_RUT_BAI),
    ]
    data = dung(items)
    _moi_muc_mot_nhom(data)
    hp = notify_mod._high_priority(data)
    assert len(hp) == len({r.id for r in hp})


# ---------------------------------------------------------------------------
# Hướng (3a): thu hồi thực phẩm/thiết bị/thú y khỏi mục an toàn thuốc
# ---------------------------------------------------------------------------

def test_thu_hoi_thuc_pham_ra_khoi_an_toan_thuoc_va_khong_kich_gui(dung):
    """★ Thu hồi bánh/ngũ cốc: sang mục ngoài thuốc, liệt kê đủ, KHÔNG là mục ưu tiên gửi email."""
    tp = _canh_bao(title="Post Consumer Brands Recalls Select Cereal Products",
                   clinical_area="Thu hồi thực phẩm")
    data = dung([tp])
    assert data["regulatory"] == [] and _ids(data, "ngoai_thuoc") == [tp.id]
    assert notify_mod._high_priority(data) == []
    md = alert_digest.render_alert_markdown(data)
    assert "Thu hồi NGOÀI THUỐC" in md and "Post Consumer Brands Recalls Select Cereal Products" in md
    assert "+1 thu hồi ngoài thuốc" in alert_digest.render_alert_short(data)


def test_thu_hoi_thiet_bi_ra_khoi_an_toan_thuoc(dung):
    tb = _canh_bao(source="feed_fda_medwatch",
                   title="Electric Bed Recall: Medline Removes or Corrects All Medline Brand Beds",
                   clinical_area="An toàn thiết bị y tế")
    data = dung([tb])
    assert data["regulatory"] == [] and _ids(data, "ngoai_thuoc") == [tb.id]


def test_thu_y_theo_tieu_de_du_nhan_luu_la_thuoc(dung):
    """Thuốc thú y (Dechra Tzed) mang nhãn «Thu hồi thực phẩm» lúc nạp; nhãn in phải là thú y."""
    ty = _canh_bao(title="Dechra Veterinary Products, LLC Recalls Eighteen Lots of Tzed",
                   clinical_area="An toàn thuốc")
    data = dung([ty])
    assert _ids(data, "ngoai_thuoc") == [ty.id]
    assert f"_({alert_digest.NHAN_THU_Y})_" in alert_digest.render_alert_markdown(data)


def test_khong_chac_thi_giu_o_an_toan_thuoc(dung):
    """Nguyên tắc an toàn của bộ phân loại: không có dấu hiệu rõ ⇒ vẫn là thuốc."""
    mo_ho = _canh_bao(title="Raw Shrooms Recalls Rest Blend Gummies Due to Possible Health Risk")
    mhra = _canh_bao(source="feed_mhra_dsu",
                     title="Progestogen containing medicines: small increased risk of meningioma")
    data = dung([mo_ho, mhra])
    assert _ids(data, "regulatory") == [mo_ho.id, mhra.id] and data["ngoai_thuoc"] == []


# ---------------------------------------------------------------------------
# Hướng (3b): nhãn chủ đề theo nội dung tiêu đề
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("nhan_luu, tieu_de, ky_vong", [
    ("Tim mạch", "Hepatocellular Carcinoma Guidelines: Convergence, Divergence", "Tiêu hóa - Gan mật"),
    ("Tim mạch", "Treatment of Advanced Biliary Tract Cancer: ASCO Living Guideline",
     "Tiêu hóa - Gan mật"),
    ("Cơ xương khớp - Thấp khớp", "ACG Clinical Guideline: Preventive Care for Patients With Cirrhosis.",
     "Tiêu hóa - Gan mật"),
    ("Tim mạch", "Portal hypertension in compensated cirrhosis", "Tiêu hóa - Gan mật"),
])
def test_nhan_truy_van_lech_noi_dung_duoc_sua(nhan_luu, tieu_de, ky_vong):
    assert nhan_chu_de_hien_thi(nhan_luu, tieu_de) == (ky_vong, nhan_luu)


@pytest.mark.parametrize("nhan_luu, tieu_de", [
    ("Tim mạch", "Evaluation and management of heart failure patients with liver disease"),
    ("Tim mạch", "A pragmatic trial of a new outpatient pathway"),
    ("An toàn thuốc", "Hepatitis B vaccine lot recall"),
    (None, "Hepatocellular carcinoma"),
])
def test_nhan_luu_duoc_giu_khi_khong_du_can_cu(nhan_luu, tieu_de):
    assert nhan_chu_de_hien_thi(nhan_luu, tieu_de) == (nhan_luu, None)


def test_ban_tin_in_nhan_sua_kem_nhan_goc(dung):
    g = _gl(title="Hepatocellular Carcinoma Guidelines", clinical_area="Tim mạch")
    md = alert_digest.render_alert_markdown(dung([g]))
    assert "_(Tiêu hóa - Gan mật — theo tiêu đề; nhãn truy vấn gốc: Tim mạch)_" in md
