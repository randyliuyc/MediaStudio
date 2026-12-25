import AVFoundation
import CoreVideo
import Foundation

let url = URL(fileURLWithPath: CommandLine.arguments[1])
let asset = AVURLAsset(url: url)
let item = AVPlayerItem(asset: asset)
let output = AVPlayerItemVideoOutput(pixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA
])
item.add(output)
let player = AVPlayer(playerItem: item)
player.automaticallyWaitsToMinimizeStalling = false

func until(_ timeout: Double, _ condition: () -> Bool) -> Bool {
    let deadline = Date().addingTimeInterval(timeout)
    while !condition() && Date() < deadline {
        RunLoop.current.run(until: Date().addingTimeInterval(0.025))
    }
    return condition()
}
guard until(8, { item.status != .unknown }), item.status == .readyToPlay else {
    fatalError("Open failed: \(String(describing: item.error))")
}
for target in CommandLine.arguments.dropFirst(2).compactMap(Double.init) {
    var done = false
    player.seek(to: CMTime(seconds: target, preferredTimescale: 600),
                toleranceBefore: .zero, toleranceAfter: .zero) { done = $0 }
    guard until(5, { done }) else { fatalError("Could not seek to \(target)") }
    player.play()
    var frame: CVPixelBuffer?
    let started = until(5) {
        let time = output.itemTime(forHostTime: CACurrentMediaTime())
        if let fresh = output.copyPixelBuffer(forItemTime: time, itemTimeForDisplay: nil) {
            frame = fresh
        }
        return player.currentTime().seconds >= target + 0.45 && frame != nil
    }
    player.pause()
    guard started, let frame,
          CVPixelBufferGetWidth(frame) == 1080, CVPixelBufferGetHeight(frame) == 1920 else {
        fatalError("Playback or frame retrieval failed at \(target)")
    }
    print(String(format: "AVPlayer %.3f → %.3f · %d×%d",
          target, player.currentTime().seconds, CVPixelBufferGetWidth(frame), CVPixelBufferGetHeight(frame)))
}
