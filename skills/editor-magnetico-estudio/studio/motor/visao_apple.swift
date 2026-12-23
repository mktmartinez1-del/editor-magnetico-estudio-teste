// Visão da Apple para a entrega (capa e revisão). Só no Mac.
// Uso: swift visao_apple.swift <video> rosto t1 t2 ...   → JSON por quadro: qualidade do rosto (0-1), olhos abertos (0-1), caixa do rosto
//      swift visao_apple.swift <video> texto t1 t2 ...   → JSON por quadro: textos lidos na tela com a caixa (frações, 0 = topo)
import AVFoundation
import Foundation
import Vision

let a = CommandLine.arguments
guard a.count >= 4 else { print("uso: visao_apple.swift <video> rosto|texto t1 t2 ..."); exit(1) }
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let modo = a[2]
let gen = AVAssetImageGenerator(asset: asset)
gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = CMTime(seconds: 0.04, preferredTimescale: 600)
gen.requestedTimeToleranceAfter = CMTime(seconds: 0.04, preferredTimescale: 600)

func abertura(_ r: VNFaceLandmarkRegion2D?) -> Double {
    // altura / largura do olho (aberto ~0.3, fechado ~0.1)
    guard let p = r?.normalizedPoints, p.count > 3 else { return -1 }
    let xs = p.map { Double($0.x) }, ys = p.map { Double($0.y) }
    let w = (xs.max()! - xs.min()!), h = (ys.max()! - ys.min()!)
    return w > 0 ? h / w : -1
}
func js(_ s: String) -> String {
    return "\"" + s.replacingOccurrences(of: "\\", with: "\\\\").replacingOccurrences(of: "\"", with: "\\\"").replacingOccurrences(of: "\n", with: " ") + "\""
}

var saida: [String] = []
var W = 0, H = 0
for s in a.dropFirst(3) {
    let t = Double(s) ?? 0
    guard let img = try? gen.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) else { saida.append("{\"t\":\(t),\"erro\":true}"); continue }
    W = img.width; H = img.height
    let h = VNImageRequestHandler(cgImage: img, options: [:])
    if modo == "rosto" {
        let q = VNDetectFaceCaptureQualityRequest(), l = VNDetectFaceLandmarksRequest()
        try? h.perform([q, l])
        guard let f = (q.results as? [VNFaceObservation])?.max(by: { $0.boundingBox.width < $1.boundingBox.width }) else { saida.append("{\"t\":\(t),\"rosto\":null}"); continue }
        var olhos = -1.0
        if let lm = (l.results as? [VNFaceObservation])?.max(by: { $0.boundingBox.width < $1.boundingBox.width })?.landmarks {
            let e = [abertura(lm.leftEye), abertura(lm.rightEye)].filter { $0 >= 0 }
            if !e.isEmpty { olhos = e.reduce(0, +) / Double(e.count) }
        }
        let b = f.boundingBox
        saida.append("{\"t\":\(t),\"rosto\":{\"q\":\(f.faceCaptureQuality ?? 0),\"olhos\":\(olhos),\"x\":\(b.minX),\"y\":\(1 - b.maxY),\"w\":\(b.width),\"h\":\(b.height)}}")
    } else {
        let r = VNRecognizeTextRequest()
        r.recognitionLevel = .accurate
        r.recognitionLanguages = ["pt-BR", "en-US"]
        r.usesLanguageCorrection = false
        try? h.perform([r])
        var tx: [String] = []
        for o in (r.results as? [VNRecognizedTextObservation]) ?? [] {
            guard let c = o.topCandidates(1).first else { continue }
            let b = o.boundingBox
            tx.append("{\"txt\":\(js(c.string)),\"conf\":\(c.confidence),\"x\":\(b.minX),\"y\":\(1 - b.maxY),\"w\":\(b.width),\"h\":\(b.height)}")
        }
        saida.append("{\"t\":\(t),\"textos\":[\(tx.joined(separator: ","))]}")
    }
}
print("{\"w\":\(W),\"h\":\(H),\"quadros\":[\(saida.joined(separator: ","))]}")
