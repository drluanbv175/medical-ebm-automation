"""Bảng G3 máy soạn KẾ THỪA phần người soạn của bảng đã duyệt (12/12/2026, CAPA-20261212-01 đề tài BTM).

Lần thay bảng người soạn v1 đầu tiên (`bang_bien_g3 soan --thay-ban-da-luu`) bỏ mất bốn cột «Nhóm · Vai trò · Mã chuẩn
· Lý do», quy tắc trích chung, bảng ánh xạ tên xét nghiệm, danh mục mã trích và lịch sử quyết định của chủ nhiệm; PI
duyệt bảng đó mà gói trình không nói, và `sinh_bo_bien_xlsx` hết nguồn cho sheet Danh_muc_ma / Anh_xa_xet_nghiem (CI đỏ
ở chốt xlsx dữ liệu thật, PR #628). Bộ test giữ: (1) kế thừa đủ bốn cột theo tên trường, trường form lặp lấy dòng ô 1;
(2) chép nguyên văn mọi mục người soạn, KHÔNG chép mục máy sinh lại; (3) xlsx dựng được từ bảng kế thừa; (4) không có
bản lưu ⇒ bảng như cũ; bản lưu lệch SHA ⇒ không kế thừa và PI thấy; (5) kế thừa lại từ bản máy soạn đã khoá ổn định.
Dữ liệu giả, không PII.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bang_bien_g3 as BB  # noqa: E402
from test_dong_bo_xuyen_cong_20261115 import COT_TD  # noqa: E402

STUDY = "ZZTEST-KE-THUA-20261212"
CAPA = "CAPA-20261212-99"

# (tên, form, loại, nhãn, kiểu kiểm)
BIEN = [
    ("record_id", "goc", "text", "Mã nghiên cứu", ""),
    ("tuoi", "goc", "text", "Tuổi (năm)", "integer"),
    ("so_lan_creat", "goc", "text", "Số kết quả creatinin", "integer"),
    ("ma_bs", "goc", "text", "Mã giả danh bác sĩ", ""),
    ("creat_ngay", "ket_qua_creat", "text", "Creatinin: ngày", "date_ymd"),
    ("creat_gt", "ket_qua_creat", "text", "Creatinin: giá trị", "number"),
]

BANG_V1 = """# Bộ biến số và codebook · {study}

> **CHỦ NHIỆM ĐÃ DUYỆT B1 (28/10/2026, nguyên văn «Áp dụng B1»).**

## 1. Cách dùng
- DÒNG-CŨ-CÁCH-DÙNG: 5 trường.

## 2. Quy tắc trích chung
1. Chỉ chép dữ kiện có trong hồ sơ.

## 3. Bảng bộ biến (5 trường)

**Biểu mẫu `goc`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Nhóm | Vai trò | Mã chuẩn | Bắt buộc | Hiện khi | Lý do |
|---|---|---|---|---|---|---|---|---|---|
| `record_id` | Mã | văn bản | — | 0. Quản lý | Mã nghiên cứu | — | có | — | Nối hồ sơ |
| `tuoi` | Tuổi | số nguyên | 18 – 100 | 2. Nhân khẩu | Biến giải thích | — | có | — | Tính eGFR |
| `so_lan_creat` | Số kết quả | số nguyên | 0 – 100 | 4. Cận lâm sàng | Kết cục chính | — | có | — | Đếm kết quả |
| `creat_1_ngay` | Creatinin 1: ngày | ngày | 2026 | 4. Cận lâm sàng | Định nghĩa BTM | — | có | — | Quy tắc 90 ngày |
| `creat_1_gt` | Creatinin 1 | số | 0.1 – 2000 | 4. Cận lâm sàng | Định nghĩa BTM | MÃ-GIẢ-1 | có | — | Tính eGFR |
| `creat_2_gt` | Creatinin 2: giá trị | số | 0.1 – 2000 | 4. Cận lâm sàng | Định nghĩa BTM | — | có | — | Tính eGFR |

## 4. Biến phái sinh (1 biến)
- DÒNG-CŨ-PHÁI-SINH

## 7. Bảng ánh xạ tên xét nghiệm trên eHospital (chủ nhiệm điền)

| Xét nghiệm của đề tài | Tính là | KHÔNG tính là | Tên xét nghiệm trên eHospital | Đơn vị trên eHospital |
|---|---|---|---|---|
| Creatinin huyết thanh | Creatinin máu | Creatinin niệu | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] |

## 8. Danh mục mã dùng để trích (Phụ lục E của đề cương)

| Dùng cho | Nội dung | Mã | Hệ mã |
|---|---|---|---|
| Chọn vào | Bệnh giả | X00 | Hệ mã giả |

## 9. Mã thiếu
- DÒNG-CŨ-MÃ-THIẾU

## 10. Điểm cần chủ nhiệm quyết

| Mã | Câu hỏi | Máy đề xuất (đã duyệt) |
|---|---|---|
| B1 | Số ô kết quả | 6 ô |

*Cần bác sĩ kiểm chứng.*
"""


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _so_khoa(d: Path, ban_luu: Path, so: int = 1) -> None:
    ten = BB.ten_tep(STUDY)
    e = {"bam": "x", "tep": [ten], "khoa_luc": "2026-12-01T00:00:00Z", "phien_ban_hien_hanh": so,
         "phien_ban": [{"so": so, "trang_thai": "HIEN_HANH", "luu_tru": f"luu_tru/G3/v{so}",
                        "tep_sha256": {ten: _sha(ban_luu)}}],
         "mo_boi_capa": CAPA, "mo_luc": "2026-12-12T00:00:00Z"}
    (d / "qms" / "SO_KHOA.json").write_text(json.dumps({"schema": "so_khoa/v2", "cong": {"G3": e}}),
                                             encoding="utf-8", newline="\n")


def _de_tai(tmp_path: Path, *, ban_luu: bool = True) -> Path:
    d = tmp_path / "exports" / STUDY
    d.mkdir(parents=True)
    with open(d / "_bo-bien-rieng.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COT_TD)
        w.writeheader()
        for ten, form, loai, nhan, kt in BIEN:
            w.writerow({"Variable / Field Name": ten, "Form Name": form, "Field Type": loai, "Field Label": nhan,
                        "Text Validation Type OR Show Slider Number": kt, "Required Field?": "y"})
    (d / BB.TEP_NHOM_LAP).write_text("nhom,form,truong_ngay,so_o,truong_dem,ghi_chu\n"
                                     "creat,ket_qua_creat,creat_ngay,100,so_lan_creat,\n", encoding="utf-8",
                                     newline="\n")
    (d / "_bien-phai-sinh.csv").write_text(
        "ten_bien,nhan,kieu,dinh_nghia,bien_nguon,quy_tac_ma_thieu,dung_o,nguon,cong_thuc,lap_k,nguoi_duyet\n"
        "tuoi_65,Tuổi từ 65,nhi_phan,tuổi ≥ 65,tuoi,thiếu ⇒ thiếu,MT2,giả,tuoi >= 65,,\n", encoding="utf-8",
        newline="\n")
    (d / BB.TEP_MA_THIEU).write_text("bien,ma,nhan,pham_vi,nguon\n*,KGHS,Hồ sơ không ghi,mọi trường,giả\n",
                                     encoding="utf-8", newline="\n")
    if ban_luu:
        luu = d / "qms" / "luu_tru" / "G3" / "v1"
        luu.mkdir(parents=True)
        p = luu / BB.ten_tep(STUDY)
        p.write_text(BANG_V1.format(study=STUDY), encoding="utf-8", newline="\n")
        _so_khoa(d, p)
    return d


def _dong_bien(chu: str, ten: str) -> list[str]:
    dong = next(x for x in chu.splitlines() if x.startswith(f"| `{ten}` |"))
    return BB._tach_o_md(dong)


def test_ke_thua_bon_cot_va_muc_nguoi_soan(tmp_path):
    d = _de_tai(tmp_path)
    chu, xem = BB.soan(d, STUDY, ngay="2026-12-12")
    tieu = next(x for x in chu.splitlines() if x.startswith("| Tên biến |"))
    assert tieu.endswith("| Nhóm | Vai trò | Mã chuẩn | Lý do |"), tieu
    assert _dong_bien(chu, "tuoi")[-4:] == ["2. Nhân khẩu", "Biến giải thích", "—", "Tính eGFR"]
    assert _dong_bien(chu, "creat_gt")[-4:] == ["4. Cận lâm sàng", "Định nghĩa BTM", "MÃ-GIẢ-1", "Tính eGFR"], \
        "trường form lặp lấy dòng ô 1 (creat_1_gt) của bảng cũ"
    assert _dong_bien(chu, "creat_ngay")[-4:] == ["4. Cận lâm sàng", "Định nghĩa BTM", "—", "Quy tắc 90 ngày"]
    assert _dong_bien(chu, "ma_bs")[-4:] == ["—", "—", "—", "—"], "trường mới: không bịa, để «—»"
    for muc in ("Ghi chú duyệt của bảng trước", "Quy tắc trích chung", "Bảng ánh xạ tên xét nghiệm",
                "Danh mục mã dùng để trích", "Điểm cần chủ nhiệm quyết"):
        assert any(x.startswith("## ") and muc in x for x in chu.splitlines()), muc
    assert "CHỦ NHIỆM ĐÃ DUYỆT B1 (28/10/2026, nguyên văn «Áp dụng B1»)" in chu
    assert "| Chọn vào | Bệnh giả | X00 | Hệ mã giả |" in chu, "bảng chép nguyên văn"
    for cu in ("DÒNG-CŨ-CÁCH-DÙNG", "DÒNG-CŨ-PHÁI-SINH", "DÒNG-CŨ-MÃ-THIẾU", "Biến phái sinh (1 biến)"):
        assert cu not in chu, f"mục máy sinh lại không được chép từ bảng cũ: {cu}"
    assert CAPA in chu and "qms/luu_tru/G3/v1/" in chu, "lời dẫn nêu nguồn bản lưu và CAPA đang mở"
    assert sum(1 for x in chu.splitlines() if x.startswith("## ") and "Nội dung kế thừa" in x) == 1
    gop = " ".join(xem)
    assert "`ma_bs`" in gop and "PI điền" in gop
    assert "`creat_gt`←`creat_1_gt`" in gop
    assert "`creat_2_gt`" in gop and "không còn trong bộ biến" in gop
    assert "chép NGUYÊN VĂN" in gop


def test_xlsx_dung_duoc_tu_bang_ke_thua(tmp_path):
    import sinh_bo_bien_xlsx as SX  # noqa: PLC0415

    d = _de_tai(tmp_path)
    chu, _ = BB.soan(d, STUDY, ngay="2026-12-12")
    (d / BB.ten_tep(STUDY)).write_text(chu, encoding="utf-8", newline="\n")
    bang, loi = SX.du_lieu(d, STUDY, kiem_duyet=False)
    assert loi == [], loi
    assert len(bang[SX.SHEET_BO_BIEN][1]) == len(BIEN)
    assert bang[SX.SHEET_DANH_MUC][1] == [["Chọn vào", "Bệnh giả", "X00", "Hệ mã giả"]]
    assert len(bang[SX.SHEET_ANH_XA][1]) == 1
    hang = {r[0]: r for r in bang[SX.SHEET_BO_BIEN][1]}
    assert hang["creat_gt"][-4:] == ["4. Cận lâm sàng", "Định nghĩa BTM", "MÃ-GIẢ-1", "Tính eGFR"]


def test_khong_co_ban_luu_thi_bang_nhu_cu(tmp_path):
    d = _de_tai(tmp_path, ban_luu=False)
    chu, xem = BB.soan(d, STUDY, ngay="2026-12-12")
    tieu = next(x for x in chu.splitlines() if x.startswith("| Tên biến |"))
    assert tieu.endswith("| Hiện khi | Ghi chú |") and "Nhóm" not in tieu
    assert "Nội dung kế thừa" not in chu and not any("bản lưu" in x for x in xem)


def test_ban_luu_lech_sha_khong_ke_thua_va_bao_pi(tmp_path):
    d = _de_tai(tmp_path)
    p = d / "qms" / "luu_tru" / "G3" / "v1" / BB.ten_tep(STUDY)
    p.write_text(p.read_text(encoding="utf-8") + "\nsửa sau khi khoá\n", encoding="utf-8", newline="\n")
    chu, xem = BB.soan(d, STUDY, ngay="2026-12-12")
    assert "Nội dung kế thừa" not in chu and "| Nhóm |" not in chu
    assert any("lệch SHA-256" in x and "KHÔNG kế thừa" in x for x in xem), xem


def test_ke_thua_lai_tu_ban_may_da_khoa_on_dinh(tmp_path):
    d = _de_tai(tmp_path)
    chu1, _ = BB.soan(d, STUDY, ngay="2026-12-12")
    luu2 = d / "qms" / "luu_tru" / "G3" / "v2"
    luu2.mkdir(parents=True)
    p2 = luu2 / BB.ten_tep(STUDY)
    p2.write_text(chu1, encoding="utf-8", newline="\n")
    _so_khoa(d, p2, so=2)
    chu2, _ = BB.soan(d, STUDY, ngay="2026-12-12")

    def _sau_muc_ke_thua(c: str) -> list[str]:
        dong = c.splitlines()
        i = next(k for k, x in enumerate(dong) if x.startswith("## ") and "Nội dung kế thừa" in x)
        return [x for x in dong[i + 3:] if not x.startswith("Các mục ")]

    assert _sau_muc_ke_thua(chu2) == _sau_muc_ke_thua(chu1), "kế thừa lần hai giữ nguyên các mục người soạn"
    assert _dong_bien(chu2, "creat_gt") == _dong_bien(chu1, "creat_gt")
    assert sum(1 for x in chu2.splitlines() if x.startswith("## ") and "Nội dung kế thừa" in x) == 1


def test_thay_bang_nguoi_soan_mang_theo_noi_dung(tmp_path):
    d = _de_tai(tmp_path)
    p = d / BB.ten_tep(STUDY)
    p.write_bytes((d / "qms" / "luu_tru" / "G3" / "v1" / p.name).read_bytes())
    (d / "qms" / "CAPA").mkdir()
    (d / "qms" / "CAPA" / f"{CAPA}.json").write_text(json.dumps({"ma": CAPA, "trang_thai": "DA_PHAN_TICH"}),
                                                      encoding="utf-8", newline="\n")
    assert BB.trang_thai(d, STUDY)["trang_thai"] == BB.NGUOI_SOAN
    tep, tb, ma = BB.ghi(d, STUDY, thay_ban_da_luu=True)
    assert tep == p and ma == 0, tb
    chu = p.read_text(encoding="utf-8")
    assert "Danh mục mã dùng để trích" in chu and "| Nhóm | Vai trò | Mã chuẩn | Lý do |" in chu
    assert BB.trang_thai(d, STUDY)["trang_thai"] == BB.CHUA_DUYET


@pytest.mark.parametrize("ten", ["Cách dùng", "Tóm tắt", "Bảng bộ biến (77 trường)", "Biến phái sinh",
                                 "Ma trận mục tiêu → biến", "Mã thiếu theo biến", "Điểm PI cần xem tay",
                                 "Nội dung kế thừa từ bảng đã duyệt v1"])
def test_muc_may_sinh_lai_khong_ke_thua(ten):
    assert BB._may_sinh_lai(ten)


@pytest.mark.parametrize("ten", ["Quy tắc trích chung", "Danh mục mã dùng để trích", "Điểm cần chủ nhiệm quyết",
                                 "Bảng ánh xạ tên xét nghiệm trên eHospital", "Ghi chú duyệt của bảng trước"])
def test_muc_nguoi_soan_duoc_ke_thua(ten):
    assert not BB._may_sinh_lai(ten)
