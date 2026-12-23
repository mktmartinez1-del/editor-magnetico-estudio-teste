// Máscara de pessoa quadro a quadro com o Vision da Apple (VNGeneratePersonSegmentationRequest, qualidade "accurate").
// Uso: swift mascara_apple.swift <video.mp4> <pasta-saida>   → grava m_00001.png, m_00002.png ... (tons de cinza, tamanho do vídeo)
import AVFoundation
import CoreImage
import Foundation
import ImageIO
import UniformTypeIdentifiers
import Vision

let args = CommandLine.arguments
guard args.count >= 3 else { print("uso: mascara_apple.swift <video> <pasta>"); exit(1) }
let url = URL(fileURLWithPath: args[1])
let outDir = URL(fileURLWithPath: args[2], isDirectory: true)
try? FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)

let asset = AVURLAsset(url: url)
let sem = DispatchSemaphore(value: 0)
var track: AVAssetTrack?
Task { track = try? await asset.loadTracks(withMediaType: .video).first; sem.signal() }
sem.wait()
guard let vt = track else { print("sem vídeo"); exit(1) }
let reader = try AVAssetReader(asset: asset)
let out = AVAssetReaderTrackOutput(track: vt, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
reader.add(out)
reader.startReading()

let ctx = CIContext()
let req = VNGeneratePersonSegmentationRequest()
req.qualityLevel = .accurate
req.outputPixelFormat = kCVPixelFormatType_OneComponent8
var n = 0
while let sb = out.copyNextSampleBuffer(), let pb = CMSampleBufferGetImageBuffer(sb) {
    n += 1
    let w = CVPixelBufferGetWidth(pb), h = CVPixelBufferGetHeight(pb)
    let handler = VNImageRequestHandler(cvPixelBuffer: pb, options: [:])
    try handler.perform([req])
    guard let mask = req.results?.first?.pixelBuffer else { continue }
    var img = CIImage(cvPixelBuffer: mask)
    img = img.transformed(by: CGAffineTransform(scaleX: CGFloat(w) / img.extent.width, y: CGFloat(h) / img.extent.height))
    guard let cg = ctx.createCGImage(img, from: CGRect(x: 0, y: 0, width: w, height: h), format: .L8, colorSpace: CGColorSpaceCreateDeviceGray()) else { continue }
    let f = outDir.appendingPathComponent(String(format: "m_%05d.png", n))
    let dest = CGImageDestinationCreateWithURL(f as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(dest, cg, nil)
    CGImageDestinationFinalize(dest)
}
print("ok: \(n) quadros")
