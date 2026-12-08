# Mảnh sổ đột biến định kỳ (từ 08/12/2026)

Sổ đột biến định kỳ gồm hai phần, đọc theo thứ tự:

1. tệp gốc `config/dot_bien_dinh_ky.json`;
2. mọi tệp `config/dot_bien/*.json` trong thư mục này, theo thứ tự tên tệp.

Công cụ đọc sổ là `tools/kiem_dot_bien_dinh_ky.py` (`cac_tep_so`, `doc_so`). Cùng dùng bộ đọc này có:

- `tools/chia_manh_dot_bien.py`;
- `tools/kiem_chung_he_thong.py`;
- workflow `.github/workflows/dot-bien-dinh-ky.yml`.

## Quy ước khi thêm đột biến mới

- **Mỗi PR thêm MỘT tệp mảnh riêng**. Ví dụ: `g0-chuan-2026-2-20261208.json`. Tên tệp gồm chữ thường, số, gạch nối; nên kèm ngày.
- **Không nối mục mới vào tệp gốc.** Lý do: ngày 08/12/2026 có 16 PR cùng nối vào cuối một mảng, nên hai PR bất kỳ đều xung đột với nhau. Gộp một PR thì mọi PR còn lại phải gộp lại nhánh gốc và chạy lại CI, mất 40–60 phút mỗi lượt.
- **Khuôn của tệp mảnh** giống tệp gốc: `{"ghi_chu": "…", "dot_bien": [{"ma", "chot", "tep", "cu", "moi", "test"}, …]}`.
- **Mỗi mã phải duy nhất trên toàn sổ**, tính cả tệp gốc lẫn mọi mảnh. Trùng mã thì sổ hỏng và CI đỏ. Bản sao xung đột của OneDrive (` 2.json`) cũng bị bắt theo cách này.
- **Mảnh rỗng**, không có mảng `dot_bien`, hoặc JSON hỏng thì sổ cũng hỏng.
- **Tệp không có đuôi `.json`** (như tệp README này) không được đọc.

Cần bác sĩ kiểm chứng.
