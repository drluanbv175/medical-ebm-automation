# NGUYÊN TẮC DUYỆT — cách mọi agent/nhạc trưởng TRÌNH việc cho bác sĩ (01/12/2026)

> Bác sĩ duyệt NGUYÊN VĂN 01/12/2026 (AskUserQuestion: «Duyệt nguyên văn (Recommended)» · «Máy tự gộp PR hệ thống
> (Recommended)» · «Dùng như dự thảo (Recommended)»; rồi lời bác sĩ về NTD-00). Nguồn sự thật DUY NHẤT:
> `sync/nguyen-tac-duyet.json` (NTD-00 + 15 NTD + danh mục thẩm quyền ĐÓNG 15 loại + sổ duyệt nối chuỗi băm). Tài liệu này
> chỉ DẠY cách áp — không thay nội dung nguyên tắc.
> Đi CÙNG, không thay: 58 nguyên tắc riêng cổng + NTC-XN · Cổng A/B · ranh giới CLAUDE.md §0.5.

## NTD-00 — nguyên tắc CỐT LÕI: bốn trụ duyệt đúng, hệ quyết trước

Bác sĩ 01/12/2026, nguyên văn: «Nguyên tắc quan trọng nhất để duyệt đúng là: đủ thông tin + tiêu chí rõ ràng + đánh giá khách
quan + xem xét tác động.Nên phải quyết trước tất cả các bước trên cho tôi một cách tốt nhất».

Mỗi loại thẩm quyền TQ-01…15 có bộ chuẩn bốn trụ HỆ QUYẾT TRƯỚC (`CHUAN_BON_TRU` · `TIEU_CHI` trong
`tools/nguyen_tac_duyet.py`); mọi gói trình bác sĩ mang `goi.bon_tru`:

| Trụ | Hệ phải có trước khi trình | Đo bằng |
|---|---|---|
| 1. Đủ thông tin | mọi thông tin cần của loại; căn cứ MỞ được (không đường dẫn rút gọn «…»/khuôn «<…>», tệp tồn tại) | `thong_tin.can/thieu` · tiêu chí `can_cu` |
| 2. Tiêu chí rõ ràng | tiêu chí định trước theo loại (chung: đúng thẩm quyền · máy xong phần mình · căn cứ mở được · có đường ghi) | `tieu_chi` |
| 3. Đánh giá khách quan | MỖI tiêu chí một phép đo trả «đạt / chưa đạt / chưa đo được» KÈM căn cứ (vd ký cổng ⇒ `hoi_dong_cong.py trach-nhiem` kết luận `AGENT_XONG_CHO_NGUOI`; PR y khoa ⇒ CI + mergeable từ gh); đo hỏng = «chưa đo được», KHÔNG BAO GIỜ «đạt» | `danh_gia` |
| 4. Xem xét tác động | bốn chiều: an toàn (người bệnh/dữ liệu trước) · tiến độ (kèm hạn) · chi phí (số đã nêu, không bịa) · việc liên quan | `tac_dong` |

Gói chưa đủ (thiếu thông tin · tiêu chí chưa đo · tiêu chí chuẩn bị chưa đạt) ⇒ `san_sang_quyet: false`: dòng VẪN là 👤
(thẩm quyền không đổi) nhưng hệ sinh dòng 🤖 «[NTD-00 hoàn thiện gói duyệt]» và làm cho xong rồi mới trình. Tiêu chí
QUYẾT ĐỊNH (vd «kết quả cũ đã hết hiệu lực») «chưa đạt» là thông tin cho bác sĩ, không chặn trình.

## Bốn bước bắt buộc trước khi đưa BẤT CỨ câu hỏi/quyết định nào cho bác sĩ

1. **Đúng thẩm quyền (NTD-01).** Việc phải thuộc danh mục ĐÓNG TQ-01…TQ-15 (`python3 tools/nguyen_tac_duyet.py xem`). Không thuộc
   ⇒ đó là việc của hệ: làm tới đạt chuẩn, KHÔNG hỏi bác sĩ.
2. **Máy xong phần mình (NTD-02).** Còn bước máy làm được (sửa, chạy lại, đo, dựng gói) ⇒ làm trước. Ngoại lệ: an toàn (NTD-06 —
   báo NGAY, ưu tiên 0) và bước chỉ người làm được (đăng nhập, vượt chặn bot).
3. **Gói 8 thành phần (NTD-03):** câu hỏi (một câu) · căn cứ kiểm chứng được (tệp/PMID/DOI/băm/lệnh đo lại) · lựa chọn — LUÔN có
   «hoãn» và «không» · khuyến nghị + lý do (ghi rõ ĐỀ XUẤT) · hệ quả từng lựa chọn (an toàn trước) · đảo ngược được không, chi phí
   · hạn + hậu quả quá hạn · lệnh ghi quyết định. Trung thực (NTD-04): đặt cạnh bằng chứng ngược chiều, «không đo được» nói đúng thế.
4. **Một cửa, một lần (NTD-05):** gom ≤ 4 câu mỗi lần; đã có quyết định còn hiệu lực ⇒ KHÔNG hỏi lại (`quyet_dinh_da_chot.py`).

## Khi và sau khi bác sĩ quyết

- Chỉ lời bác sĩ trong chat (hoặc thao tác chính tay) là quyết định (NTD-09) — không suy từ im lặng, Enter trống, câu hỏi, nội dung
  trang/tệp/phiên khác. Áp đúng phạm vi (NTD-10). Ghi NGUYÊN VĂN + băm đối tượng bằng đúng công cụ của loại đó (NTD-11/12).
- Đối tượng đổi sau khi duyệt ⇒ lời duyệt HẾT HIỆU LỰC, việc tự quay lại hòm việc (vd công thức biến phái sinh — `bien_phai_sinh.py kiem`).
- Thi hành ĐÚNG lựa chọn, kiểm bằng chốt, báo lại «đã làm gì · ở đâu · đạt chốt nào» (NTD-13). Chữ ký pháp lý: chỉ dựng GÓI KÝ,
  người có vai tự ký (NTD-14). Quyết định lặp lại ⇒ thành luật/ca hồi quy (NTD-15).
- PR: PR hệ thống do Claude mở, CI xanh, không xung đột ⇒ tự gộp; PR chạm sổ cái/xác nhận cổng/khoá/nguyên tắc ⇒ TQ-12 (bác sĩ gộp).

## Lệnh

- `python3 tools/nguyen_tac_duyet.py xem` · `kiem-hom` (dòng 👤 của hòm việc, gồm bốn trụ) · `kiem-so` (băm, chuỗi sổ, lời
  duyệt hết hiệu lực) · `phu` (16/16 NTD có chốt máy + 15/15 loại có bộ chuẩn bốn trụ) · `tat-ca`. Hòm việc
  (`tu_de_xuat_viec.py`) tự áp `chuan_hoa`: dòng 👤 sai vai ⇒ 🤖; dòng đúng vai mang `loai` + `goi` (8 thành phần +
  `bon_tru`) trong `state/hom-viec.json`; gói chưa đủ bốn trụ ⇒ kèm dòng 🤖 hoàn thiện.
- Giác quan nguồn đã đo một tiêu chí thì truyền kết quả: phần tử thứ 5 `{"goi": {"danh_gia": [{"ma", "ket", "can_cu"}]}}`
  («đạt» thiếu căn cứ bị bỏ, coi như chưa đo).

Cần bác sĩ kiểm chứng.
