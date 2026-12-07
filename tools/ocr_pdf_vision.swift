// Nhận dạng chữ (OCR) từng trang của MỘT PDF bằng Vision của macOS — in JSON {"so_trang": n, "trang": [{trang, van}]}
// ra stdout. Gọi từ `tools/chep_toan_van_tltk.py --ocr` (07/12/2026) cho bản quét KHÔNG có lớp chữ trong thư mục toàn
// văn của đề tài. Không ghi tệp, không mạng; chỉ chạy trên macOS (Vision/PDFKit). Mã thoát: 0 xong · 2 không mở được PDF.
import AppKit
import Foundation
import PDFKit
import Vision

let doiSo = CommandLine.arguments
guard doiSo.count >= 2, let taiLieu = PDFDocument(url: URL(fileURLWithPath: doiSo[1])) else {
    FileHandle.standardError.write("không mở được PDF\n".data(using: .utf8)!)
    exit(2)
}
var ketQua: [[String: Any]] = []
for i in 0..<taiLieu.pageCount {
    guard let trang = taiLieu.page(at: i) else { continue }
    let khung = trang.bounds(for: .mediaBox)
    let tiLe: CGFloat = 3.0  // ~216 dpi: đủ nét cho dấu tiếng Việt của bản quét văn bản hành chính
    let rong = Int(khung.width * tiLe), cao = Int(khung.height * tiLe)
    guard let nen = CGContext(data: nil, width: rong, height: cao, bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceRGB(),
                              bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { continue }
    nen.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    nen.fill(CGRect(x: 0, y: 0, width: rong, height: cao))
    nen.scaleBy(x: tiLe, y: tiLe)
    trang.draw(with: .mediaBox, to: nen)
    guard let anh = nen.makeImage() else { continue }
    let yeuCau = VNRecognizeTextRequest()
    yeuCau.recognitionLevel = .accurate
    yeuCau.recognitionLanguages = ["vi-VT"]
    yeuCau.usesLanguageCorrection = false  // không "sửa" chữ theo từ điển: giữ đúng cái máy nhìn thấy
    try? VNImageRequestHandler(cgImage: anh, options: [:]).perform([yeuCau])
    let dong = (yeuCau.results ?? []).compactMap { $0.topCandidates(1).first?.string }
    ketQua.append(["trang": i + 1, "van": dong.joined(separator: "\n")])
}
let duLieu = try! JSONSerialization.data(withJSONObject: ["so_trang": taiLieu.pageCount, "trang": ketQua], options: [])
FileHandle.standardOutput.write(duLieu)
