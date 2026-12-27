"""Cột «Nơi báo cáo trong bài» của bảng kiểm và tên bảng hồi quy (27/12/2026, đọc bảng kiểm của các bài diễn tập).

Bộ chấm biết bài ĐÃ báo cáo một mục nhưng cột nơi báo cáo chỉ sai đoạn ở gần như mọi bài: STROBE 9 (sai lệch) chỉ sang
«Phân tích thống kê» dù bài có đoạn «Kiểm soát sai lệch», CONSORT 19 chỉ sang «Giấu phân bổ», STROBE 16a chỉ sang một
hình ở phần bổ sung. Người bình duyệt dò theo cột này sẽ kết luận bài thiếu. Hai bài mẫu dưới đây tự đặt."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import ban_nop_g7 as BN  # noqa: E402
import bang_hinh_ban_nop as BH  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402

THUAN_TAP = """# Dùng thuốc A kéo dài và gãy xương ở người từ 60 tuổi: nghiên cứu thuần tập hồi cứu

## I. GIỚI THIỆU

**Mục tiêu và giả thuyết:** Ước lượng mối liên quan giữa dùng thuốc A kéo dài và gãy xương.

## II. PHƯƠNG PHÁP

**Đề cương:** Đề cương thuần tập được duyệt trước khi trích dữ liệu.

**Loại nghiên cứu:** Nghiên cứu thuần tập.

*Tiêu chí nhận:* Tuổi từ 60; có ít nhất hai lần tới phòng khám ngoại trú trong năm trước ngày bắt đầu theo dõi.
*Tiêu chí loại:* Ung thư di căn xương; đang lọc máu chu kỳ.
*Cách chọn người tham gia:* Lấy toàn bộ hồ sơ đủ tiêu chuẩn từ cơ sở dữ liệu ngoại trú.
*Cách theo dõi:* Theo dõi qua hồ sơ từ ngày bắt đầu đến biến cố, tử vong hoặc đủ 3 năm.
*Hướng thời gian:* Hồi cứu trên hồ sơ có sẵn.
*Cơ sở nghiên cứu:* Phòng khám ngoại trú của một bệnh viện.
*Thời gian thu thập:* Trích xuất hồ sơ từ tháng 1/2020 đến tháng 12/2025.
*Cách thu thập số liệu:* Nguồn dữ liệu là hồ sơ bệnh án, cùng một phiếu trích cho cả hai nhóm.
*Làm sạch dữ liệu:* Dữ liệu thiếu được kiểm theo quy tắc, dòng trùng bị loại khỏi tập.

**Kết cục chính:** Gãy xương trong 3 năm; định nghĩa theo mã chẩn đoán.

**Kết cục phụ:** Gãy cổ xương đùi trong 3 năm.

*Phơi nhiễm:* Dùng thuốc A liên tục từ 12 tháng, tính theo đơn cấp phát.

**Kiểm soát sai lệch**

*Nhiễu do chỉ định:* Người dùng thuốc A có nhiều bệnh kèm hơn; biện pháp là hiệu chỉnh tuổi, giới và corticoid.
*Sai lệch do mất theo dõi khi chuyển nơi khám:* Biện pháp là so đặc điểm nền của người mất theo dõi.

**Phân tích thống kê:**

Hồi quy Poisson với sai số chuẩn vững, hiệu chỉnh các yếu tố gây nhiễu tiềm tàng. Biến định lượng giữ dạng liên tục.
Biện pháp giảm sai lệch và nhiễu là hiệu chỉnh trong mô hình;
phơi nhiễm và kết cục được định nghĩa theo từ điển dữ liệu, nguồn dữ liệu là hồ sơ, thang đo như nhau ở hai nhóm.
Dữ liệu thiếu được gán đa trị 20 bộ. Phân tích độ nhạy: chỉ người theo dõi đủ 12 tháng;
người mất theo dõi được kiểm duyệt. Nghiên cứu thuần tập hồi cứu, thu thập tại phòng khám từ tháng 1/2020.

*Xử lý mất theo dõi:* Kiểm duyệt tại lần khám cuối.

## III. KẾT QUẢ

**Nguồn hồ sơ:** 350 hồ sơ được sàng lọc, 300 người được phân tích.

**Tuyển chọn người tham gia**

*Số người:* Đủ tiêu chuẩn 310/350 (88,6%); 300 người được phân tích.

*Bảng 1. Đặc điểm nền theo nhóm phơi nhiễm*

| Biến | Không dùng (N = 200) | Có dùng (N = 100) |
|---|---|---|
| Nam | 80 (40,0%) | 42 (42,0%) |

**Kết cục chính:** Nhóm không dùng: 20/200 (10,0%); nhóm có dùng: 16/100 (16,0%). RR thô = 1,60 (KTC 95% 0,87–2,95).

*Bảng 2. Phân tích chính: hồi quy logistic đa biến, OR hiệu chỉnh theo các biến trong bảng, n = 300*

| Biến | OR hiệu chỉnh | KTC 95% | p |
|---|---|---|---|
| Dùng thuốc A: Có so với Không | 1,55 | 0,84–2,86 | 0,160 |
| Tuổi (năm) | 1,04 | 1,01–1,08 | 0,020 |

**Phân nhóm và phân tích độ nhạy định trước**

Nhóm nhỏ định trước là nữ: OR = 1,60 (KTC 95% 0,80–3,20).

## IV. BÀN LUẬN

**Tóm tắt phát hiện:** Dùng thuốc A không đi kèm gãy xương nhiều hơn; kết quả áp dụng cho người khám ngoại trú.

**Hạn chế:** Nhiễu còn sót; một cơ sở nên khó suy rộng.

## KẾT QUẢ BỔ SUNG

**Phân tích khác, nhóm nhỏ, tương tác, độ nhạy đã làm**

Phân tích độ nhạy, nhóm nhỏ và tương tác ở người theo dõi đủ 12 tháng: OR = 1,50 (KTC 95% 0,79–2,85).
Ước lượng thô 1,60; ước lượng hiệu chỉnh theo tuổi, giới 1,55 (KTC 95% 0,84–2,86). Số biến cố 36.
"""

THU_NGHIEM = """# Tin nhắn nhắc thuốc và huyết áp: thử nghiệm ngẫu nhiên có đối chứng

## TÓM TẮT

**Mục tiêu:** So sánh huyết áp tâm thu tại tháng 6 giữa nhóm nhận tin nhắn và nhóm chăm sóc thường quy.

## I. GIỚI THIỆU

**Mục tiêu và giả thuyết:** So sánh huyết áp tâm thu tại tháng 6 giữa hai nhóm; giả thuyết là nhóm tin nhắn thấp hơn.

## II. PHƯƠNG PHÁP

**Loại nghiên cứu:** Thử nghiệm ngẫu nhiên hai nhánh song song, tỷ lệ phân bổ 1:1, khung vượt trội.

*Tiêu chí nhận:* Tuổi từ 18; huyết áp tâm thu từ 140 mmHg; đang khám tại phòng khám ngoại trú.
*Tiêu chí loại:* Tăng huyết áp thứ phát.
*Tiêu chuẩn chọn người tham gia ở mỗi khoa:* Tiêu chí chọn như trên; loại trừ người đang nằm viện.
*Cơ sở nghiên cứu:* Phòng khám ngoại trú của một bệnh viện.
*Cỡ mẫu:* 150 người ở nhóm can thiệp nhận tin mỗi ngày và 150 người ở nhóm chứng.
*Nhóm can thiệp:* Tin nhắn nhắc uống thuốc gửi mỗi ngày một lần trong 6 tháng.
*Nhóm chứng:* Chăm sóc thường quy, không nhận tin nhắn.

**Kết cục chính:** Huyết áp tâm thu tại tháng 6; chỉ số phân tích là giá trị tại tháng 6; tổng hợp bằng trung bình.

**Kết cục phụ:** Tỷ lệ người đạt huyết áp dưới 140 mmHg tại tháng 6.

*Ngẫu nhiên hoá vào hai nhóm điều trị:* Theo khối cỡ 4 và 6.
*Tạo trình tự ngẫu nhiên:* Danh sách ngẫu nhiên theo khối sinh bằng phần mềm.
*Giấu phân bổ:* Phong bì đánh số kín do người không tham gia tuyển giữ.
*Kiểm soát tiếp cận trình tự:* Thống kê viên độc lập sinh và giữ trình tự; người tuyển chỉ mở phong bì kế tiếp.
*Lịch đánh giá:* Biến cố bất lợi được ghi nhận tại mỗi lần tái khám.
*Tổn hại:* Biến cố bất lợi gồm chóng mặt, ngã, nhập viện; đánh giá bằng phiếu.

*Thiết kế thu tuyển theo giới và tuổi:* Phân tầng theo giới tính khi ngẫu nhiên hoá.

**Phân tích thống kê:**

Hai nhóm được so bằng hồi quy tuyến tính hiệu chỉnh giới tính.

*Giới tính của người tham gia:* Cả nam và nữ đều được mời, không giới hạn theo giới.

## III. KẾT QUẢ

**Đặc điểm nền**

Hai nhóm có tuổi và giới tương tự nhau.

*Bảng 1. Đặc điểm nền theo nhóm phân bổ*

| Biến | Tin nhắn (N = 150) | Chứng (N = 150) |
|---|---|---|
| Tuổi (năm) | 62 (9) | 61 (10) |

**Phân nhóm và phân tích độ nhạy định trước**

Đạt huyết áp ở nữ: 50/75 và 40/74; RR = 1,23 (KTC 95% 1,03–1,48); hiệu số nguy cơ 12,6 điểm phần trăm.

**Kết cục chính:** Nhóm tin nhắn: n = 150, trung bình 134,2; nhóm chứng: n = 148, trung bình 139,0;
hiệu số trung bình −4,8 (KTC 95% −7,6 đến −2,0).

**Kết cục phụ**

Đạt huyết áp dưới 140 mmHg: 100/150 (66,7%) và 80/148 (54,1%); RR = 1,23 (KTC 95% 1,03–1,48);
hiệu số nguy cơ 12,6 điểm phần trăm.

**Tác hại**

Biến cố bất lợi: 10/150 (6,7%) ở nhóm tin nhắn và 9/148 (6,1%) ở nhóm chứng.
"""

NOI = {
    ("STROBE 2007", "4"): "Phương pháp (Loại nghiên cứu, Hướng thời gian)",
    ("STROBE 2007", "5"): "Phương pháp (Cơ sở nghiên cứu, Thời gian thu thập)",
    ("STROBE 2007", "6a"): "Phương pháp (Tiêu chí nhận, Tiêu chí loại, Cách chọn người tham gia, Cách theo dõi)",
    ("STROBE 2007", "7"): "Phương pháp (Kết cục chính, Phơi nhiễm, Phân tích thống kê)",
    ("STROBE 2007", "8"): "Phương pháp (Cách thu thập số liệu, Phân tích thống kê)",
    ("STROBE 2007", "9"): "Phương pháp (Kiểm soát sai lệch)",
    ("STROBE 2007", "12c"): "Phương pháp (Phân tích thống kê)",
    ("STROBE 2007", "12d"): "Phương pháp (Xử lý mất theo dõi)",
    ("STROBE 2007", "13a"): "Kết quả (Tuyển chọn người tham gia)",
    ("STROBE 2007", "15"): "Kết quả (Kết cục chính)",
    ("STROBE 2007", "16a"): "Kết quả (Kết cục chính, Bảng 2)",
    ("STROBE 2007", "17"): "Kết quả (Phân nhóm và phân tích độ nhạy định trước)",
    ("STROBE 2007", "21"): "Bàn luận (Hạn chế)",
    ("CONSORT 2025", "7"): "Giới thiệu (Mục tiêu và giả thuyết)",
    ("CONSORT 2025", "11"): "Phương pháp (Cơ sở nghiên cứu)",
    ("CONSORT 2025", "12a"): "Phương pháp (Tiêu chí nhận, Tiêu chí loại, Tiêu chuẩn chọn người tham gia ở mỗi khoa)",
    ("CONSORT 2025", "13"): "Phương pháp (Nhóm can thiệp, Nhóm chứng)",
    ("CONSORT 2025", "14"): "Phương pháp (Kết cục chính, Kết cục phụ)",
    ("CONSORT 2025", "15"): "Phương pháp (Tổn hại)",
    ("CONSORT 2025", "17b"): "Phương pháp (Tạo trình tự ngẫu nhiên)",
    ("CONSORT 2025", "19"): "Phương pháp (Kiểm soát tiếp cận trình tự)",
    ("CONSORT 2025", "25"): "Kết quả (Đặc điểm nền, Bảng 1)",
    ("CONSORT 2025", "26"): "Kết quả (Kết cục chính, Kết cục phụ)",
    ("SAGER 2016", "B1.6"): "Phương pháp (Phân tích thống kê, Giới tính của người tham gia)",
}


def _noi(chuan: str, ma: str) -> str:
    bai, tk = (THUAN_TAP, "cohort") if chuan.startswith("STROBE") else (THU_NGHIEM, "rct")
    muc = next(m for m in TB.danh_sach_muc_ban_thao(chuan, tk, None) if m.ma == ma)
    return TB.noi_bao_cao(TB.tach_ban_thao(bai), muc)


@pytest.mark.parametrize("muc", list(NOI), ids=lambda m: "-".join(m).replace(" ", "_"))
def test_chi_dung_doan_danh_rieng_cho_muc(muc):
    assert _noi(*muc) == NOI[muc]


def test_ten_doan_trung_loi_cua_muc_moi_duoc_uu_tien():
    """Từ có ở tên quá nhiều đoạn không tính; tên đoạn lớn gồm nhiều đoạn con nên phải trùng nhiều hơn."""
    tu = set("nêu cách xử lý mất theo dõi kết cục chính nhóm".split())
    assert TB._uu_tien_doan((), tu, "Xử lý mất theo dõi") == 1
    assert TB._uu_tien_doan((), tu, "Kết cục chính theo nhóm") == 0
    assert [TB._uu_tien_doan((), tu, "Xử lý mất dấu xa", cha=x) for x in (False, True)] == [1, 0]


# ═════════════════════════════ tên bảng hồi quy ═════════════════════════════
def _mh(mo_hinh: str, khoa: str, bien=("nhom", "tuoi"), **them) -> dict:
    return {"model": mo_hinh, "n": 218, "results": [{"variable": b, khoa: 1.5, "CI_95": [1.1, 2.1], "p": 0.01}
                                                    for b in bien], **them}


CUM = " hiệu chỉnh theo các biến trong bảng, n = 218"


@pytest.mark.parametrize("mo_hinh, khoa, duoi", [
    ("logistic", "OR_adj", "hồi quy logistic đa biến, OR" + CUM),
    ("logistic_dk", "OR_adj", "hồi quy logistic có điều kiện đa biến, OR" + CUM),
    ("linear", "beta", "hồi quy tuyến tính đa biến, hệ số" + CUM)])
def test_ten_bang_noi_uoc_luong_da_hieu_chinh_theo_gi(mo_hinh, khoa, duoi):
    """Bảng logistic, tuyến tính từng chỉ ghi «hồi quy … đa biến»; bảng Poisson thì đã nói."""
    d = G7._bang_da_bien_g6({"multivariate": _mh(mo_hinh, khoa)}, "G6", "Phân tích chính theo SAP — ")[0]
    sach = BN._lam_sach_dong(d.replace(G7.NHAN_DOI_CHIEU_G6, "").rstrip(), {}, {}).strip("* ")
    assert BH.ten_bang(sach) == "Phân tích chính: " + duoi
    assert BH.doan_dau(duoi) == duoi.split(",")[0]


def test_ten_bang_sau_gan_da_tri_cung_noi():
    mi = {"n_imputations": 20, "n_missing_rows": 28, **_mh("poisson_hc0_mi", "PR_adj")}
    du, tho = ("\n".join(G7._khoi_mi_g6({"dac_ta_phan_tich": {"covariates": hb}, "multiple_imputation": mi}))
               for hb in (["tuoi"], []))
    assert "`poisson_hc0_mi`, PR hiệu chỉnh theo các biến trong bảng, n = 218" in du
    assert "hiệu chỉnh theo" not in tho


@pytest.mark.parametrize("tieu_de, cot, mh", [
    ("Mô hình đa biến Poisson — PR hiệu chỉnh theo các biến trong bảng", "PR hiệu chỉnh", _mh("poisson", "PR_adj")),
    ("Mô hình chỉ có biến nhóm, chưa hiệu chỉnh hiệp biến", "β", _mh("linear", "beta")),
    ("Mô hình", "OR", _mh("logistic", "OR_adj")),  # cột chưa hiệu chỉnh
    ("Mô hình", "OR hiệu chỉnh", _mh("logistic", "OR_adj", ("nhom",))),
    ("Mô hình", "OR hiệu chỉnh", _mh("logistic", "OR_adj", ("nhom_1", "nhom_2"), nhom_phan_loai={"bien": "nhom"}))])
def test_khong_noi_hieu_chinh_khi_da_noi_hoac_chi_co_mot_bien(tieu_de, cot, mh):
    assert G7._cum_hieu_chinh_g7(tieu_de, cot, mh) == ""


def test_so_nguoi_o_tieu_de_phan_tich_ca_day_du():
    """«Phân tích ca đầy đủ… (n = 630)» từng đứng trên bảng của mô hình có 577 người."""
    def n(**mi):
        return G7._n_co_don_vi_g6({"n_total": 630, "multiple_imputation": mi})
    assert n(skipped=True, ca_day_du=True, n_complete_case=577) == "577"
    assert n(n_imputations=20, n_complete_case=577) == "630" == n(skipped=True, ca_day_du=True)


# ═════════════════════════════ đề tài diễn tập được miễn phiếu đồng thuận ═════════════════════════════
@pytest.mark.parametrize("mien", [True, False])
def test_de_tai_hoi_cuu_khong_cam_on_nguoi_tham_gia(mien, monkeypatch):
    """Đề tài hồi cứu được miễn phiếu đồng thuận không có ai «tham gia» để cảm ơn hay để viện dẫn cam kết bảo mật."""
    may = object.__new__(GL.TronVong)
    may.kb = {"ho_so_tron_vong": {"tac_gia_G7": {
        "data_sharing_statement": "Dữ liệu cá thể không chia sẻ công khai theo cam kết bảo mật với người tham gia"}}}
    may.thiet_ke = "cohort"
    monkeypatch.setattr(GL.TronVong, "_meta", lambda self: {"gate_params": {"G2": {"icf_waiver_requested": mien}}})
    cam_on, chia_se = may._loi_cam_on_theo_thiet_ke(), may._tac_gia_g7()["data_sharing_statement"]
    assert ("người tham gia" in chia_se) is not mien and ("Hội đồng Đạo đức" in chia_se) is mien
    assert [x[1].startswith(GL.LOI_CAM_ON_HOI_CUU) for x in cam_on] == ([True] if mien else [])
    assert "người tham gia" in may.kb["ho_so_tron_vong"]["tac_gia_G7"]["data_sharing_statement"]
