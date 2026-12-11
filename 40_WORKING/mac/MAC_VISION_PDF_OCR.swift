// PDF·이미지 글자 인식(macOS Vision) — 사용: pdfocr <파일>  → 페이지마다 "=== p N" 다음 줄에 글자
import Foundation
import Vision
import PDFKit
import AppKit

func read(_ cg: CGImage) -> String {
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.recognitionLanguages = ["ko-KR", "en-US"]
    req.usesLanguageCorrection = true
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
    return (req.results ?? []).compactMap { o in
        guard let t = o.topCandidates(1).first, t.confidence > 0.3 else { return nil }
        return t.string }.joined(separator: "\n")
}
guard CommandLine.arguments.count > 1 else { exit(1) }
let path = CommandLine.arguments[1]
if path.lowercased().hasSuffix(".pdf") {
    guard let doc = PDFDocument(url: URL(fileURLWithPath: path)) else { exit(2) }
    for i in 0..<min(doc.pageCount, 30) {
        guard let pg = doc.page(at: i) else { continue }
        let b = pg.bounds(for: .mediaBox); let s: CGFloat = 2.5
        let w = Int(b.width * s), h = Int(b.height * s)
        guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
              space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { continue }
        ctx.setFillColor(.white); ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
        ctx.scaleBy(x: s, y: s); pg.draw(with: .mediaBox, to: ctx)
        if let cg = ctx.makeImage() { print("=== p \(i+1)"); print(read(cg)) }
    }
} else if let img = NSImage(contentsOfFile: path), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) {
    print("=== p 1"); print(read(cg))
}
