// Read the text of a scanned PDF with the Mac's built-in text recognition (Apple Vision).
//
//   swiftc -O scripts/ocr_pdf.swift -o bin/ocr_pdf      (once)
//   bin/ocr_pdf file.pdf > file.txt
//
// Prints each page as "=== Page N ===" followed by its lines, top to bottom.
// Lines on the same row (e.g. "Ayes:" and the names after it) are joined with spaces.
import Foundation
import PDFKit
import Vision

guard CommandLine.arguments.count == 2, let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])) else {
    FileHandle.standardError.write("usage: ocr_pdf file.pdf\n".data(using: .utf8)!)
    exit(2)
}

let scale: CGFloat = 3.0   // render at ~216 dpi: sharp enough for small print

for i in 0..<doc.pageCount {
    guard let page = doc.page(at: i) else { continue }
    let box = page.bounds(for: .mediaBox)
    let w = Int(box.width * scale), h = Int(box.height * scale)
    guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceRGB(),
                              bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { continue }
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
    ctx.scaleBy(x: scale, y: scale)
    page.draw(with: .mediaBox, to: ctx)
    guard let image = ctx.makeImage() else { continue }

    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    request.recognitionLanguages = ["en-US"]
    try? VNImageRequestHandler(cgImage: image, options: [:]).perform([request])
    let obs = (request.results ?? []).compactMap { o -> (CGRect, String)? in
        guard let t = o.topCandidates(1).first?.string else { return nil }
        return (o.boundingBox, t)
    }
    // Group into rows: boxes whose vertical centres are within half a line height.
    let sorted = obs.sorted { $0.0.midY > $1.0.midY }
    var rows: [[(CGRect, String)]] = []
    for o in sorted {
        if let last = rows.last?.first, abs(last.0.midY - o.0.midY) < min(last.0.height, o.0.height) * 0.5 {
            rows[rows.count - 1].append(o)
        } else {
            rows.append([o])
        }
    }
    print("=== Page \(i + 1) ===")
    for r in rows {
        print(r.sorted { $0.0.minX < $1.0.minX }.map { $0.1 }.joined(separator: "  "))
    }
    print("")
}
