// Acha a altura do rosto em alguns instantes do vídeo (Vision da Apple).
// Uso: swift rosto_apple.swift <video> t1 t2 ...   → imprime JSON: {"w":..,"h":..,"rostos":[[t, cy, altura, cx] ou [t, null, null]]}
// cy e altura são frações da altura do quadro (0 = topo); cx é fração da largura.
import AVFoundation
import Foundation
import Vision

let a = CommandLine.arguments
guard a.count >= 3 else { print("uso: rosto_apple.swift <video> t1 t2 ..."); exit(1) }
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let gen = AVAssetImageGenerator(asset: asset)
gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = CMTime(seconds: 0.1, preferredTimescale: 600)
gen.requestedTimeToleranceAfter = CMTime(seconds: 0.1, preferredTimescale: 600)
var W = 0, H = 0
var res: [String] = []
for s in a.dropFirst(2) {
    let t = Double(s) ?? 0
    guard let img = try? gen.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) else { res.append("[\(t),null,null]"); continue }
    W = img.width; H = img.height
    let req = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: img, options: [:]).perform([req])
    // o maior rosto do quadro
    if let f = (req.results ?? []).max(by: { $0.boundingBox.width * $0.boundingBox.height < $1.boundingBox.width * $1.boundingBox.height }) {
        let b = f.boundingBox  // origem embaixo à esquerda, normalizado
        res.append("[\(t),\(1 - b.midY),\(b.height),\(b.midX)]")
    } else { res.append("[\(t),null,null]") }
}
print("{\"w\":\(W),\"h\":\(H),\"rostos\":[\(res.joined(separator: ","))]}")
