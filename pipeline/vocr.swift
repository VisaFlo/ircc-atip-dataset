import Foundation
import PDFKit
import Vision
// usage: vocr <pdf> <outdir> <from> <to> <scale> [fast]
let a = CommandLine.arguments
let doc = PDFDocument(url: URL(fileURLWithPath: a[1]))!
let out = a[2]; let from = Int(a[3])!; let to = min(Int(a[4])!, doc.pageCount)
let scale = CGFloat(Double(a[5])!); let fast = a.count > 6 && a[6] == "fast"
try? FileManager.default.createDirectory(atPath: out, withIntermediateDirectories: true)
for p in from...max(from, to) {
  autoreleasepool {
    let f = out + "/\(p).txt"
    if FileManager.default.fileExists(atPath: f) { return }
    guard let page = doc.page(at: p - 1) else { return }
    let b = page.bounds(for: .mediaBox)
    let img = page.thumbnail(of: NSSize(width: b.width * scale, height: b.height * scale), for: .mediaBox)
    var r = NSRect(origin: .zero, size: img.size)
    guard let cg = img.cgImage(forProposedRect: &r, context: nil, hints: nil) else { return }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = fast ? .fast : .accurate
    req.recognitionLanguages = ["en-US"]
    req.usesLanguageCorrection = false
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
    let obs = (req.results ?? []).sorted { x, y in
      let dy = x.boundingBox.midY - y.boundingBox.midY
      return abs(dy) > 0.006 ? dy > 0 : x.boundingBox.minX < y.boundingBox.minX
    }
    let t = obs.compactMap { $0.topCandidates(1).first?.string }.joined(separator: "\n")
    try? (t + "\n").write(toFile: f, atomically: true, encoding: .utf8)
  }
}
print("done", a[1], from, to)
