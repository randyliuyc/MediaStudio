import AppKit
import CoreGraphics
import CoreText
import Darwin
import ImageIO
import UniformTypeIdentifiers

let width = 1920
let height = 1080
let fps = 30
let screen = CGRect(x: 0, y: 0, width: width, height: height)
let space = CGColorSpace(name: CGColorSpace.sRGB)!

func rgb(_ red: Int, _ green: Int, _ blue: Int, _ alpha: CGFloat = 1) -> CGColor {
    CGColor(colorSpace: space, components: [CGFloat(red) / 255, CGFloat(green) / 255,
        CGFloat(blue) / 255, alpha])!
}

let cream = rgb(248, 238, 220)
let white = rgb(252, 250, 244)
let brass = rgb(216, 189, 154)
let cinnabar = rgb(206, 86, 70)
let ink = rgb(32, 37, 41)

func limit(_ value: CGFloat) -> CGFloat { min(1, max(0, value)) }

func easing(_ t: CGFloat) -> CGFloat {
    let value = limit(t)
    return value * value * (3 - 2 * value)
}

func mix(_ a: CGFloat, _ b: CGFloat, _ amount: CGFloat) -> CGFloat {
    a + (b - a) * amount
}

func bitmap(_ w: Int, _ h: Int) -> CGContext {
    let flags = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
    return CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                     space: space, bitmapInfo: flags)!
}

func topLeft(_ context: CGContext) {
    context.translateBy(x: 0, y: CGFloat(context.height))
    context.scaleBy(x: 1, y: -1)
}

func fill(_ context: CGContext, _ bounds: CGRect, _ color: CGColor) {
    context.setFillColor(color)
    context.fill(bounds)
}

func image(_ context: CGContext, _ source: CGImage, _ bounds: CGRect) {
    context.saveGState()
    context.translateBy(x: bounds.minX, y: bounds.maxY)
    context.scaleBy(x: 1, y: -1)
    context.draw(source, in: CGRect(origin: .zero, size: bounds.size))
    context.restoreGState()
}

func readImage(_ path: URL) -> CGImage {
    guard let source = CGImageSourceCreateWithURL(path as CFURL, nil),
          let result = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        fatalError("无法读入 \(path.path)")
    }
    return result
}

func writeImage(_ source: CGImage, to path: URL, type: UTType) {
    let destination = CGImageDestinationCreateWithURL(path as CFURL, type.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(destination, source,
        [kCGImageDestinationLossyCompressionQuality: 0.92] as CFDictionary)
    precondition(CGImageDestinationFinalize(destination), "无法写入 \(path.path)")
}

func line(_ context: CGContext, _ x1: CGFloat, _ y1: CGFloat, _ x2: CGFloat, _ y2: CGFloat,
          _ color: CGColor, _ thickness: CGFloat = 1) {
    context.beginPath()
    context.move(to: CGPoint(x: x1, y: y1))
    context.addLine(to: CGPoint(x: x2, y: y2))
    context.setStrokeColor(color)
    context.setLineWidth(thickness)
    context.strokePath()
}

func shade(_ context: CGContext, _ colors: [CGColor], _ locations: [CGFloat],
           from start: CGPoint, to end: CGPoint) {
    let ramp = CGGradient(colorsSpace: space, colors: colors as CFArray, locations: locations)!
    context.drawLinearGradient(ramp, start: start, end: end,
        options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
}

func appear(_ context: CGContext, _ progress: CGFloat, travel: CGFloat = 0, draw: () -> Void) {
    let amount = limit(progress)
    guard amount > 0 else { return }
    context.saveGState()
    context.setAlpha(amount)
    context.translateBy(x: 0, y: travel * (1 - amount))
    draw()
    context.restoreGState()
}

enum Alignment { case left, middle, right }

let sans = "PingFangSC-Regular"
let medium = "PingFangSC-Medium"
let semibold = "PingFangSC-Semibold"
let serif = "STSongti-SC-Bold"
let hand = "STKaitiSC-Bold"
let mono = "Menlo-Regular"
let figures = "AvenirNextCondensed-DemiBold"

func loadBrushFace() {
    let catalog = URL(fileURLWithPath: "/System/Library/AssetsV2/com_apple_MobileAsset_Font8", isDirectory: true)
    let assets = (try? FileManager.default.contentsOfDirectory(at: catalog, includingPropertiesForKeys: nil)) ?? []
    for asset in assets {
        let file = asset.appendingPathComponent("AssetData/Kaiti.ttc")
        if FileManager.default.fileExists(atPath: file.path) {
            CTFontManagerRegisterFontsForURL(file as CFURL, .process, nil)
            return
        }
    }
}

struct Lettering {
    let glyphs: CTLine
    let width: CGFloat
    let ascent: CGFloat

    init(_ text: String, _ font: String, _ size: CGFloat, _ color: CGColor, tracking: CGFloat = 0) {
        let attributes: [NSAttributedString.Key: Any] = [
            .init(kCTFontAttributeName as String): CTFontCreateWithName(font as CFString, size, nil),
            .init(kCTForegroundColorAttributeName as String): color,
            .init(kCTKernAttributeName as String): tracking,
            .init(kCTLanguageAttributeName as String): "zh-Hans"
        ]
        glyphs = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attributes))
        var rise: CGFloat = 0
        width = CGFloat(CTLineGetTypographicBounds(glyphs, &rise, nil, nil))
        ascent = rise
    }

    func draw(_ context: CGContext, _ x: CGFloat, _ y: CGFloat, _ align: Alignment = .left) {
        let inset: CGFloat
        switch align {
        case .left: inset = 0
        case .middle: inset = width / 2
        case .right: inset = width
        }
        context.saveGState()
        context.translateBy(x: x - inset, y: y + ascent)
        context.scaleBy(x: 1, y: -1)
        context.textMatrix = .identity
        context.textPosition = .zero
        CTLineDraw(glyphs, context)
        context.restoreGState()
    }
}

struct GrainRandom {
    var state: UInt64
    mutating func next() -> CGFloat {
        state = 2862933555777941757 &* state &+ 3037000493
        return CGFloat((state >> 40) & 0xFFFF) / 65535
    }
}

enum Surface { case night, desk, note, form }

// Grain and low-frequency light are drawn once, then composited with the typography.
func surface(_ w: Int, _ h: Int, _ kind: Surface, seed: UInt64) -> CGImage {
    var random = GrainRandom(state: seed)
    let context = bitmap(w, h)
    let pixels = context.data!.assumingMemoryBound(to: UInt8.self)
    let base: (CGFloat, CGFloat, CGFloat)
    switch kind {
    case .night: base = (13, 21, 29)
    case .desk: base = (26, 31, 34)
    case .note: base = (226, 194, 146)
    case .form: base = (233, 224, 208)
    }

    func component(_ value: CGFloat) -> UInt8 { UInt8(min(255, max(0, Int(value.rounded())))) }
    for y in 0..<h {
        let vertical = CGFloat(y) / CGFloat(h)
        for x in 0..<w {
            let horizontal = CGFloat(x) / CGFloat(w)
            let dust = (random.next() - 0.5) * 4.2 + (random.next() - 0.5) * 3.0
            let fiber = 0.80 * sin(0.81 * CGFloat(x) + 0.36 * CGFloat(y))
            let centerX = horizontal - (kind == .desk ? 0.43 : 0.30)
            let centerY = vertical - (kind == .desk ? 0.26 : 0.32)
            let falloff = exp(-3.8 * centerX * centerX - 4.8 * centerY * centerY)
            let light = (kind == .desk ? 24 : (kind == .night ? 14 : 9)) * falloff
            let edge = (kind == .night || kind == .desk) ? -11 * pow(vertical, 2) : -5 * vertical
            let value = dust + fiber + edge
            let index = (y * w + x) * 4
            pixels[index] = component(base.2 + light * (kind == .desk ? 0.37 : 0.71) + value)
            pixels[index + 1] = component(base.1 + light * 0.81 + value)
            pixels[index + 2] = component(base.0 + light + value)
            pixels[index + 3] = 255
        }
    }

    topLeft(context)
    for _ in 0..<(w * h / 170) {
        let x = random.next() * CGFloat(w)
        let y = random.next() * CGFloat(h)
        let distance = random.next() * 3.5 + 0.7
        let brightness = random.next()
        line(context, x, y, x + distance, y + distance * 0.27,
             brightness > 0.68 ? rgb(255, 236, 211, 0.13) : rgb(53, 36, 24, 0.13), 0.68)
    }
    return context.makeImage()!
}

struct Cue: Decodable {
    let start: Double
    let end: Double
    let text: String
}

struct Caption {
    let cue: Cue
    let art: Lettering
    let stroke: Lettering

    init(_ cue: Cue) {
        self.cue = cue
        art = Lettering(cue.text, semibold, 55, white, tracking: 0.8)
        stroke = Lettering(cue.text, semibold, 55, rgb(8, 12, 16, 0.96), tracking: 0.8)
    }

    func draw(_ context: CGContext) {
        for (x, y): (CGFloat, CGFloat) in [(-2.6, -2.6), (0, -3.7), (2.6, -2.6),
                                           (-3.7, 0), (3.7, 0), (-2.6, 2.6), (0, 3.7), (2.6, 2.6)] {
            stroke.draw(context, 960 + x, 920 + y, .middle)
        }
        art.draw(context, 960, 920, .middle)
    }
}

final class Cut {
    private let site: CGImage
    private let roving: CGImage
    private let night = surface(width, height, .night, seed: 541)
    private let desk = surface(width, height, .desk, seed: 981)
    private let noteGrain = surface(548, 278, .note, seed: 94135)
    private let receiptGrain = surface(700, 440, .form, seed: 1213)
    private let returnGrain = surface(700, 440, .form, seed: 838)
    private let captions: [Caption]
    private let order: [Lettering]

    private let date = Lettering("12 月 22 日", medium, 33, brass, tracking: 1.8)
    private let orderTime = Lettering("22:27", mono, 39, cream, tracking: 1.0)
    private let reportTime = Lettering("22:29", mono, 39, cream, tracking: 1.0)
    private let attribution = Lettering("老刘 → 项目审查", medium, 40, brass, tracking: 2.0)
    private let replyFirst = Lettering("不到两分钟，", medium, 47, cream, tracking: 1.2)
    private let replySecond = Lettering("回报来了。", medium, 47, cream, tracking: 1.2)
    private let scope = Lettering("核查", semibold, 58, cream, tracking: 3)
    private let scopeUnit = Lettering("个工作区", medium, 43, brass, tracking: 2)
    private let running = Lettering("运行中的 Agent", semibold, 58, cream, tracking: 1.5)
    private let eighteen = Lettering("18", figures, 176, cream)
    private let zero = Lettering("0", figures, 193, cream)
    private let concept = Lettering("AI 概念图", medium, 32, cream, tracking: 1.4)
    private let title = Lettering("老刘和他的 AI 团队", semibold, 82, cream, tracking: 1.6)
    private let identity = Lettering("从事企业信息化近 30 年", medium, 45, cream, tracking: 1.3)
    private let handwriting = ["交", "付", "质", "量"].map { Lettering($0, hand, 106, rgb(38, 39, 40)) }
    private let receiptTitle = Lettering("采购收货", semibold, 69, ink, tracking: 4)
    private let returnTitle = Lettering("采购退货", semibold, 69, ink, tracking: 4)
    private let specimen = Lettering("示意单", medium, 35, rgb(97, 73, 54), tracking: 2)
    private let fields = ["品项", "数量", "备注"].map { Lettering($0, medium, 31, rgb(82, 77, 70)) }

    init(project: URL) throws {
        let sources = project.appendingPathComponent("源素材", isDirectory: true)
        site = readImage(sources.appendingPathComponent("stop-site-62b.png"))
        roving = readImage(sources.appendingPathComponent("red-roving-62b.png"))
        let timing = try Data(contentsOf: project.appendingPathComponent("字幕节奏.json"))
        let cues = try JSONDecoder().decode([Cue].self, from: timing)
        captions = cues.map(Caption.init)
        order = cues.prefix(3).map { Lettering($0.text, serif, 99, cream, tracking: 1.3) }
    }

    private func headings(_ context: CGContext, time: Lettering, opening: Bool) {
        fill(context, CGRect(x: 171, y: 167, width: 9, height: 9), cinnabar)
        date.draw(context, 197, 146)
        time.draw(context, 1740, 145, .right)
        line(context, 171, 218, 1740, 218, rgb(171, 150, 123, 0.49))
        if opening {
            line(context, 171, 811, 537, 811, rgb(171, 150, 123, 0.42))
            attribution.draw(context, 172, 841)
        }
    }

    private func opening(_ context: CGContext, _ t: CGFloat) {
        image(context, night, screen)
        appear(context, easing((t - 0.28) / 0.23)) {
            headings(context, time: orderTime, opening: true)
        }
        let beginnings: [CGFloat] = [0.51, 2.84, 4.10]
        for index in order.indices {
            let progress = easing((t - beginnings[index]) / 0.22)
            appear(context, progress, travel: 9) {
                order[index].draw(context, 228, 294 + CGFloat(index) * 153)
            }
        }
        let rule = easing((t - 0.52) / 0.56)
        let endRule = easing((t - 4.10) / 0.48)
        fill(context, CGRect(x: 171, y: 315, width: 4, height: 111 * rule + 307 * endRule), cinnabar)
    }

    private func report(_ context: CGContext, _ t: CGFloat) {
        image(context, night, screen)
        headings(context, time: reportTime, opening: false)
        appear(context, easing((t - 6.12) / 0.18), travel: 6) {
            replyFirst.draw(context, 171, 261)
        }
        appear(context, easing((t - 7.83) / 0.18), travel: 6) {
            replySecond.draw(context, 171 + replyFirst.width, 261)
        }
        appear(context, easing((t - 8.97) / 0.27), travel: 12) {
            line(context, 171, 370, 1740, 370, rgb(171, 150, 123, 0.34))
            line(context, 171, 582, 1740, 582, rgb(171, 150, 123, 0.34))
            scope.draw(context, 171, 435)
            eighteen.draw(context, 1400, 368, .right)
            scopeUnit.draw(context, 1451, 465)
        }
        appear(context, easing((t - 10.62) / 0.26), travel: 12) {
            line(context, 171, 840, 1740, 840, rgb(171, 150, 123, 0.34))
            running.draw(context, 171, 683)
        }
        appear(context, easing((t - 12.30) / 0.26), travel: 12) {
            zero.draw(context, 1400, 605, .right)
            line(context, 1286, 812, 1393, 812, cinnabar, 4)
        }
    }

    private func photo(_ context: CGContext, _ source: CGImage, zoom: CGFloat,
                       focusX: CGFloat, focusY: CGFloat) {
        let fit = max(CGFloat(width) / CGFloat(source.width), CGFloat(height) / CGFloat(source.height))
        let displayW = CGFloat(source.width) * fit * zoom
        let displayH = CGFloat(source.height) * fit * zoom
        let x = min(0, max(CGFloat(width) - displayW, CGFloat(width) / 2 - displayW * focusX))
        let y = min(0, max(CGFloat(height) - displayH, CGFloat(height) / 2 - displayH * focusY))
        image(context, source, CGRect(x: x, y: y, width: displayW, height: displayH))
    }

    private func conceptLabel(_ context: CGContext) {
        let x: CGFloat = 1750 - concept.width
        fill(context, CGRect(x: x - 23, y: 75, width: concept.width + 41, height: 54), rgb(12, 20, 26, 0.86))
        fill(context, CGRect(x: x - 23, y: 75, width: 3, height: 54), brass)
        concept.draw(context, x, 79)
    }

    private func captionShade(_ context: CGContext) {
        shade(context, [rgb(9, 13, 17, 0), rgb(9, 13, 17, 0.35), rgb(9, 13, 17, 0.66)],
              [0, 0.6, 1], from: CGPoint(x: 0, y: 809), to: CGPoint(x: 0, y: 1080))
    }

    private func construction(_ context: CGContext, _ t: CGFloat) {
        if t < 18.20 {
            let drift = easing((t - 14) / 4.2)
            photo(context, site, zoom: mix(2.23, 2.07, drift), focusX: mix(0.42, 0.46, drift),
                  focusY: mix(0.395, 0.36, drift))
        } else if t < 23.40 {
            let drift = easing((t - 18.20) / 5.2)
            photo(context, site, zoom: mix(1.0, 1.045, drift), focusX: 0.52, focusY: 0.48)
        } else {
            let drift = easing((t - 23.40) / 0.60)
            photo(context, site, zoom: mix(2.94, 3.06, drift), focusX: 0.285, focusY: 0.537)
        }
        captionShade(context)
        conceptLabel(context)
    }

    private func introduction(_ context: CGContext, _ t: CGFloat) {
        let drift = easing((t - 24) / 11)
        photo(context, roving, zoom: mix(1.105, 1.011, drift), focusX: mix(0.53, 0.50, drift),
              focusY: mix(0.47, 0.51, drift))
        captionShade(context)
        conceptLabel(context)
        let titleIn = easing((t - 24.89) / 0.46)
        let titleOut = 1 - easing((t - 30.35) / 0.60)
        appear(context, titleIn * titleOut) {
            let gradient = CGGradient(colorsSpace: space, colors:
                [rgb(9, 15, 20, 0.90), rgb(9, 15, 20, 0.70), rgb(9, 15, 20, 0)] as CFArray,
                locations: [0, 0.48, 1])!
            context.drawRadialGradient(gradient, startCenter: CGPoint(x: 375, y: 751), startRadius: 0,
                                       endCenter: CGPoint(x: 380, y: 739), endRadius: 910,
                                       options: [.drawsBeforeStartLocation])
        }
        appear(context, titleIn * titleOut, travel: 13) {
            line(context, 171, 637, 280, 637, cinnabar, 4)
            title.draw(context, 166, 664)
        }
        let hold = easing((t - 26.08) / 0.22) * (1 - easing((t - 29.07) / 0.32))
        appear(context, hold, travel: 8) {
            identity.draw(context, 172, 789)
        }
    }

    private func sheet(_ context: CGContext, at center: CGPoint, angle: CGFloat, scale: CGFloat,
                       grain: CGImage, lift: CGFloat, draw: (CGRect) -> Void) {
        let w = CGFloat(grain.width)
        let h = CGFloat(grain.height)
        let bounds = CGRect(x: 0, y: 0, width: w, height: h)
        context.saveGState()
        context.translateBy(x: center.x, y: center.y)
        context.rotate(by: angle * .pi / 180)
        context.scaleBy(x: scale, y: scale)
        context.translateBy(x: -w / 2, y: -h / 2)

        let path = CGMutablePath()
        path.move(to: CGPoint(x: 0.8, y: 1.1))
        path.addLine(to: CGPoint(x: w - 2.3, y: 0))
        path.addQuadCurve(to: CGPoint(x: w - 0.1, y: h - 2), control: CGPoint(x: w + 0.8, y: h * 0.62))
        path.addQuadCurve(to: CGPoint(x: 2, y: h), control: CGPoint(x: w * 0.52, y: h - 4))
        path.closeSubpath()

        context.saveGState()
        context.setShadow(offset: CGSize(width: 10 + lift * 0.29, height: -14 - lift * 0.50),
                          blur: 21 + lift * 0.71, color: rgb(1, 4, 9, 0.8))
        context.setFillColor(rgb(32, 25, 21))
        context.addPath(path)
        context.fillPath()
        context.restoreGState()

        context.addPath(path)
        context.clip()
        image(context, grain, bounds)
        shade(context, [rgb(255, 245, 225, 0.21), rgb(235, 203, 155, 0), rgb(58, 35, 23, 0.13)],
              [0, 0.4, 1], from: CGPoint(x: 30, y: 0), to: CGPoint(x: w, y: h))
        line(context, 2, 2, w - 2, 1, rgb(254, 244, 217, 0.65), 2)
        line(context, 1, h - 1, w, h - 3, rgb(96, 59, 32, 0.35), 2.4)
        draw(bounds)
        context.restoreGState()
    }

    private func underlining(_ context: CGContext) {
        let mark = CGMutablePath()
        mark.move(to: CGPoint(x: 77, y: 207))
        mark.addQuadCurve(to: CGPoint(x: 482, y: 195), control: CGPoint(x: 269, y: 183))
        mark.addQuadCurve(to: CGPoint(x: 82, y: 212), control: CGPoint(x: 251, y: 191))
        mark.closeSubpath()
        context.addPath(mark)
        context.setFillColor(rgb(147, 62, 47, 0.93))
        context.fillPath()
        line(context, 102, 216, 267, 204, rgb(147, 62, 47, 0.36), 1)
    }

    private func note(_ context: CGContext, _ t: CGFloat) {
        let land = easing((t - 35.03) / 0.86)
        let recede = easing((t - 41.73) / 0.48)
        let seat = CGPoint(x: mix(mix(1310, 930, land), 451, recede),
                           y: mix(mix(-172, 448, land), 254, recede))
        sheet(context, at: seat, angle: mix(mix(-18, -7, land), -11, recede),
              scale: mix(mix(1.09, 1.0, land), 0.76, recede), grain: noteGrain,
              lift: 39 * (1 - land)) { _ in
            let heights: [CGFloat] = [53, 59, 56, 50]
            let tilts: [CGFloat] = [-0.04, 0.018, -0.024, -0.02]
            for index in handwriting.indices {
                context.saveGState()
                context.translateBy(x: 64 + CGFloat(index) * 103, y: heights[index])
                context.rotate(by: tilts[index])
                handwriting[index].draw(context, 0, 0)
                context.restoreGState()
            }
            underlining(context)
        }
    }

    private func form(_ context: CGContext, _ t: CGFloat, isReceipt: Bool) {
        let start: CGFloat = isReceipt ? 42.00 : 42.32
        let land = easing((t - start) / (isReceipt ? 0.53 : 0.51))
        guard t >= start else { return }
        let seat = CGPoint(x: isReceipt ? mix(-385, 682, land) : mix(2320, 1281, land),
                           y: isReceipt ? mix(380, 550, land) : mix(434, 617, land))
        let grain = isReceipt ? receiptGrain : returnGrain
        let title = isReceipt ? receiptTitle : returnTitle
        sheet(context, at: seat, angle: isReceipt ? mix(-12, -5.2, land) : mix(15, 4.1, land),
              scale: mix(1.04, 1, land), grain: grain, lift: (1 - land) * 38) { bounds in
            let right = bounds.width - 62
            title.draw(context, 60, 66)
            specimen.draw(context, isReceipt ? 550 : right, 79, .right)
            line(context, 61, 169, right, 169, rgb(153, 72, 56, 0.80), 2.4)
            let divisions: [CGFloat] = [61, 305, 447, right]
            let grid = rgb(104, 90, 73, 0.42)
            for index in fields.indices {
                fields[index].draw(context, divisions[index] + 17, 198)
            }
            for x in divisions { line(context, x, 187, x, 367, grid) }
            for y: CGFloat in [187, 246, 307, 367] { line(context, 61, y, right, y, grid) }
        }
    }

    private func documents(_ context: CGContext, _ t: CGFloat) {
        image(context, desk, screen)
        shade(context, [rgb(9, 15, 19, 0.38), rgb(9, 15, 19, 0), rgb(9, 15, 19, 0.45)],
              [0, 0.35, 1], from: CGPoint(x: 40, y: 0), to: CGPoint(x: 1560, y: 1060))
        note(context, t)
        form(context, t, isReceipt: true)
        form(context, t, isReceipt: false)
        captionShade(context)
    }

    func draw(frame: Int, into context: CGContext) {
        let t = CGFloat(frame) / CGFloat(fps)
        context.interpolationQuality = .high
        switch t {
        case ..<6: opening(context, t)
        case ..<14: report(context, t)
        case ..<24: construction(context, t)
        case ..<35: introduction(context, t)
        default: documents(context, t)
        }

        // The first scenes are themselves the captions. During the identity beat,
        // the byline supplies the words and leaves the lower caption area clear.
        if t >= 14 && !(t >= 26.08 && t < 28.89),
           let caption = captions.first(where: { t >= $0.cue.start && t < $0.cue.end }) {
            caption.draw(context)
        }
    }
}

func contactSheet(scratch: URL, destination: URL, frames: [Int]) {
    let panelWidth = 640
    let panelHeight = 360
    let columnCount = 4
    let margin = 36
    let gap = 18
    let stepY = 408
    let headerHeight = 123
    let rows = (frames.count + columnCount - 1) / columnCount
    let w = 2 * margin + columnCount * panelWidth + (columnCount - 1) * gap
    let h = headerHeight + rows * stepY + 20
    let canvas = bitmap(w, h)
    topLeft(canvas)
    fill(canvas, CGRect(x: 0, y: 0, width: w, height: h), rgb(16, 23, 30))
    Lettering("老刘和他的 AI 团队", semibold, 46, cream, tracking: 1.2).draw(canvas, 36, 19)
    Lettering("第一期    全面停工    /    45 秒样片逐镜核查", medium, 27, brass, tracking: 2)
        .draw(canvas, 37, 77)
    for (index, frame) in frames.enumerated() {
        let filename = String(format: "check-%02d.png", index)
        let still = readImage(scratch.appendingPathComponent(filename))
        let x = margin + (index % columnCount) * (panelWidth + gap)
        let y = headerHeight + (index / columnCount) * stepY
        image(canvas, still, CGRect(x: x, y: y, width: panelWidth, height: panelHeight))
        let seconds = frame / fps
        let stamp = String(format: "00:%02d.%03d", seconds, Int((Double(frame % fps) * 1000 / Double(fps)).rounded()))
        Lettering(stamp, mono, 24, brass, tracking: 1.0).draw(canvas, CGFloat(x), CGFloat(y + 369))
    }
    writeImage(canvas.makeImage()!, to: destination, type: .jpeg)
}

let arguments = CommandLine.arguments
if arguments[1] == "--contact-sheet" {
    contactSheet(scratch: URL(fileURLWithPath: arguments[2], isDirectory: true),
                 destination: URL(fileURLWithPath: arguments[3]), frames: arguments.dropFirst(4).map { Int($0)! })
} else {
    let project = URL(fileURLWithPath: arguments[1], isDirectory: true)
    loadBrushFace()
    let cut = try Cut(project: project)
    let canvas = bitmap(width, height)
    topLeft(canvas)
    if arguments.count == 4 && arguments[2] == "--preview" {
        let preview = URL(fileURLWithPath: arguments[3], isDirectory: true)
        for frame in [0, 156, 201, 396, 483, 600, 714, 825, 925, 1132, 1275, 1349] {
            cut.draw(frame: frame, into: canvas)
            let path = preview.appendingPathComponent(String(format: "frame-%04d.jpg", frame))
            writeImage(canvas.makeImage()!, to: path, type: .jpeg)
        }
    } else {
        let rawFrame = UnsafeRawBufferPointer(start: canvas.data!, count: height * canvas.bytesPerRow)
        for frame in 0..<1350 {
            cut.draw(frame: frame, into: canvas)
            try FileHandle.standardOutput.write(contentsOf: rawFrame)
        }
    }
}
