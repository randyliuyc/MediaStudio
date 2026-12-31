import AVFoundation
import CoreMedia
import CoreVideo
import Foundation

enum CheckError: Error {
    case trackMissing, readerStart, missingImage(Int), invalidImage(Int), invalidTime(Int), count(Int)
    case audioFormat, audioTime(Int), audioCount(Int)
}

func requireCompleted(_ reader: AVAssetReader) throws {
    if let error = reader.error { throw error }
    guard reader.status == .completed else { throw CheckError.readerStart }
}

func checkVideo(_ asset: AVURLAsset, _ frames: Int) throws -> Int {
    guard let track = asset.tracks(withMediaType: .video).first else { throw CheckError.trackMissing }
    let reader = try AVAssetReader(asset: asset)
    let config = [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange]
    let output = AVAssetReaderTrackOutput(track: track, outputSettings: config)
    output.alwaysCopiesSampleData = false
    reader.add(output)
    guard reader.startReading() else { throw reader.error ?? CheckError.readerStart }
    var frame = 0
    while let buffer = output.copyNextSampleBuffer() {
        guard let pixel = CMSampleBufferGetImageBuffer(buffer) else { throw CheckError.missingImage(frame) }
        guard CVPixelBufferGetWidth(pixel) == 1080 && CVPixelBufferGetHeight(pixel) == 1920
        else { throw CheckError.invalidImage(frame) }
        let expected = CMTime(value: Int64(frame), timescale: 30)
        let pts = CMSampleBufferGetPresentationTimeStamp(buffer)
        guard abs(CMTimeGetSeconds(pts) - CMTimeGetSeconds(expected)) < 0.00001 else {
            print("Video timestamp mismatch at \(frame), PTS \(pts), expected \(expected)")
            throw CheckError.invalidTime(frame)
        }
        frame += 1
    }
    try requireCompleted(reader)
    guard frame == frames else { throw CheckError.count(frame) }
    return frame
}

func checkAudio(_ asset: AVURLAsset, _ expected: Int) throws -> Int {
    guard let track = asset.tracks(withMediaType: .audio).first else { throw CheckError.trackMissing }
    let reader = try AVAssetReader(asset: asset)
    let output = AVAssetReaderTrackOutput(track: track, outputSettings: [
        AVFormatIDKey: kAudioFormatLinearPCM,
        AVSampleRateKey: 48000,
        AVNumberOfChannelsKey: 2,
        AVLinearPCMBitDepthKey: 16,
        AVLinearPCMIsFloatKey: false
    ])
    output.alwaysCopiesSampleData = false
    reader.add(output)
    guard reader.startReading() else { throw reader.error ?? CheckError.readerStart }
    var samples = 0
    while let buffer = output.copyNextSampleBuffer() {
        guard let desc = CMSampleBufferGetFormatDescription(buffer),
              let format = CMAudioFormatDescriptionGetStreamBasicDescription(desc),
              format.pointee.mSampleRate == 48000 && format.pointee.mChannelsPerFrame == 2
        else { throw CheckError.audioFormat }
        let cursor = CMTime(value: Int64(samples), timescale: 48000)
        let pts = CMSampleBufferGetPresentationTimeStamp(buffer)
        guard CMTimeCompare(pts, cursor) == 0 else { throw CheckError.audioTime(samples) }
        samples += CMSampleBufferGetNumSamples(buffer)
    }
    try requireCompleted(reader)
    guard samples == expected else { throw CheckError.audioCount(samples) }
    return samples
}

let filenames = Array(CommandLine.arguments.dropFirst())
guard !filenames.isEmpty else { exit(2) }
var failed = false
for filename in filenames {
    let asset = AVURLAsset(url: URL(fileURLWithPath: filename))
    do {
        let a = try checkAudio(asset, 24_072_000)
        let v = try checkVideo(asset, 15_045)
        print("AVFoundation PASS \(v) video frames 1080x1920@30 and \(a) stereo PCM samples @48000 Hz. \(filename)")
    } catch {
        let system = error as NSError
        fputs("AVFoundation FAIL \(filename) \(system)\n", stderr)
        failed = true
    }
}
exit(failed ? 1 : 0)
