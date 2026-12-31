import AppKit
import AVFoundation
import AVKit
import CoreVideo

@MainActor
func exercise(_ paths: [String]) async throws {
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 390, height: 693),
        styleMask: [.titled, .closable], backing: .buffered, defer: false)
    let viewer = AVPlayerView(frame: NSRect(x: 0, y: 0, width: 390, height: 693))
    viewer.controlsStyle = .floating
    window.contentView = viewer
    window.center()
    defer { window.orderOut(nil) }

    for file in paths {
        let asset = AVURLAsset(url: URL(fileURLWithPath: file))
        let duration = try await asset.load(.duration)
        let item = AVPlayerItem(asset: asset)
        let surface = AVPlayerItemVideoOutput(pixelBufferAttributes: [
            kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange
        ])
        item.add(surface)
        let player = AVPlayer(playerItem: item)
        player.isMuted = true
        guard abs(duration.seconds - 501.5) < 0.001 else { fatalError("Duration mismatch") }
        window.title = URL(fileURLWithPath: file).lastPathComponent
        viewer.player = player
        for _ in 0..<180 where item.status == .unknown {
            try await Task.sleep(for: .milliseconds(50))
        }
        guard item.status == .readyToPlay else { fatalError(item.error?.localizedDescription ?? "asset loading failed") }

        for (entry,length) in [(0.0,1.0),(37.6,1.3),(46.6,2.3),(55.3,1.8),(74.9,1.2),(120.8,1.4),(159.0,2.0),(187.20,1.6),(193.8,1.2),(255.8,1.3),(296.6,2.8),(391.3,3.3),(399.24,2.15),(455.1,1.5),(469.10,2.35),(499.0,2.35)] {
            let start = CMTime(seconds: entry, preferredTimescale: 30_000)
            let ready = await withCheckedContinuation { resume in
                player.seek(to: start, toleranceBefore: .zero, toleranceAfter: .zero) {
                    resume.resume(returning: $0)
                }
            }
            guard ready else { fatalError("seek failed") }
            let clock = ContinuousClock()
            let begin = clock.now
            var buffers = 0
            player.playImmediately(atRate: 1)
            while clock.now - begin < .seconds(length + 4) {
                try await Task.sleep(for: .milliseconds(35))
                let time = player.currentTime()
                if surface.hasNewPixelBuffer(forItemTime: time),
                   let b = surface.copyPixelBuffer(forItemTime: time, itemTimeForDisplay: nil) {
                    guard CVPixelBufferGetWidth(b)==1080 && CVPixelBufferGetHeight(b)==1920 else {
                        fatalError("native playback dimensions")
                    }
                    buffers += 1
                }
                if time.seconds >= entry+length { break }
            }
            let end = player.currentTime().seconds
            player.pause()
            guard end >= entry+length-0.08 && end < entry+length+0.55 && buffers >= Int(length*7)
                    && viewer.player === player else {
                print("AVKit probe failed at \(entry) requested \(length) actual \(end) buffers \(buffers) visible \(window.isVisible) error \(String(describing:item.error))")
                fflush(stdout)
                throw CocoaError(.fileReadCorruptFile)
            }
            print(String(format:"AVKit/AVPlayerView 1.0× %.3f–%.3f s · %d buffers · muted=%@ · %@",
                         entry,end,buffers,player.isMuted ? "true":"false",file))
            fflush(stdout)
        }
        viewer.player = nil
    }
}
let app = NSApplication.shared
Task { @MainActor in
    do {
        try await exercise(Array(CommandLine.arguments.dropFirst()))
        exit(EXIT_SUCCESS)
    } catch {
        print("AVKit error: \(error)")
        exit(EXIT_FAILURE)
    }
}
app.run()
