import CoreGraphics
import CoreText
import Foundation
import ImageIO

let width = 1920
let height = 1080
let frameBounds = CGRect(x: 0, y: 0, width: width, height: height)

struct Timeline: Decodable {
    let fps: Int
    let frames: Int
    let track: String
    let cues: [Cue]
    let shots: [Shot]
}
struct Cue: Decodable {
    let start: CGFloat
    let end: CGFloat
    let text: [String]
}
struct Shot: Decodable {
    let start: CGFloat
    let end: CGFloat
    let asset: String
    let crop: Int
    let overlay: String?
}

let timelinePath = URL(fileURLWithPath: CommandLine.arguments[1])
let timeline = try JSONDecoder().decode(Timeline.self, from: Data(contentsOf: timelinePath))
let assets = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)!
let flags = CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
let ctx = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                    bytesPerRow: width * 4, space: colorSpace, bitmapInfo: flags)!
ctx.translateBy(x: 0, y: CGFloat(height))
ctx.scaleBy(x: 1, y: -1)
ctx.interpolationQuality = .medium
ctx.setLineCap(.round)
ctx.setLineJoin(.round)

func dye(_ r: Int, _ g: Int, _ b: Int, _ a: CGFloat = 1) -> CGColor {
    CGColor(srgbRed: CGFloat(r) / 255, green: CGFloat(g) / 255, blue: CGFloat(b) / 255, alpha: a)
}
let iron = dye(24, 30, 30)
let ink = dye(39, 48, 43)
let warm = dye(253, 247, 226)
let white = dye(255, 253, 245)
let brass = dye(233, 181, 120)
let red = dye(151, 53, 35)
let under = dye(205, 192, 159)
let minor = dye(90, 96, 79)
let olive = dye(76, 96, 77)
let sepia = dye(128, 97, 69)

func alpha(_ color: CGColor, _ a: CGFloat) -> CGColor { color.copy(alpha: min(max(a, 0), 1))! }
func rect(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) -> CGRect {
    CGRect(x: x, y: y, width: w, height: h)
}
func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x, y: y) }
func box(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ c: CGColor, _ radius: CGFloat = 0) {
    ctx.setFillColor(c)
    let r = rect(x, y, w, h)
    if radius == 0 { ctx.fill(r); return }
    ctx.addPath(CGPath(roundedRect: r, cornerWidth: radius, cornerHeight: radius, transform: nil))
    ctx.fillPath()
}
func dot(_ x: CGFloat, _ y: CGFloat, _ radius: CGFloat, _ c: CGColor) {
    ctx.setFillColor(c)
    ctx.fillEllipse(in: rect(x - radius, y - radius, radius * 2, radius * 2))
}
func line(_ x: CGFloat, _ y: CGFloat, _ ex: CGFloat, _ ey: CGFloat, _ c: CGColor, _ weight: CGFloat = 2) {
    ctx.setStrokeColor(c)
    ctx.setLineWidth(weight)
    ctx.move(to: point(x, y))
    ctx.addLine(to: point(ex, ey))
    ctx.strokePath()
}
func gradient(_ from: CGPoint, _ to: CGPoint, _ colors: [CGColor], _ positions: [CGFloat]) {
    guard let g = CGGradient(colorsSpace: colorSpace, colors: colors as CFArray, locations: positions) else { return }
    ctx.drawLinearGradient(g, start: from, end: to, options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
}
func ease(_ value: CGFloat) -> CGFloat {
    let p = min(1, max(0, value))
    return p * p * (3 - 2 * p)
}
func locally(_ opacity: CGFloat, _ shiftX: CGFloat = 0, _ shiftY: CGFloat = 0, _ rules: () -> Void) {
    ctx.saveGState()
    ctx.setAlpha(min(max(opacity, 0), 1))
    ctx.translateBy(x: shiftX, y: shiftY)
    rules()
    ctx.restoreGState()
}

let sans = "PingFangSC-Medium"
let strong = "PingFangSC-Semibold"
let song = "STSongti-SC-Bold"
var lettering: [String: (CTLine, CGFloat)] = [:]
func labelData(_ text: String, _ size: CGFloat, _ color: CGColor, _ face: String) -> (CTLine, CGFloat) {
    let key = "\(face):\(size):\(color):\(text)"
    if let cached = lettering[key] { return cached }
    let attrs = [
        kCTFontAttributeName: CTFontCreateWithName(face as CFString, size, nil),
        kCTForegroundColorAttributeName: color
    ] as CFDictionary
    let string = CFAttributedStringCreate(nil, text as CFString, attrs)!
    let line = CTLineCreateWithAttributedString(string)
    let data = (line, CGFloat(CTLineGetTypographicBounds(line, nil, nil, nil)))
    lettering[key] = data
    return data
}
func title(_ text: String, _ x: CGFloat, _ baseline: CGFloat, _ size: CGFloat,
           _ color: CGColor = warm, _ face: String = sans, centered: Bool = false) {
    let (type, measured) = labelData(text, size, color, face)
    ctx.saveGState()
    ctx.textMatrix = CGAffineTransform(scaleX: 1, y: -1)
    ctx.textPosition = point(centered ? x - measured / 2 : x, baseline)
    CTLineDraw(type, ctx)
    ctx.restoreGState()
}
func mark(_ text: String, light: Bool) {
    let w = labelData(text, 31, light ? ink : white, strong).1 + 44
    box(1820 - w, 62, w, 53, light ? dye(250, 241, 215, 0.95) : dye(15, 20, 19, 0.82), 7)
    title(text, 1820 - w / 2, 99, 31, light ? ink : white, strong, centered: true)
}

func picture(_ source: CGImage, _ area: CGRect) {
    ctx.saveGState()
    ctx.translateBy(x: area.minX, y: area.maxY)
    ctx.scaleBy(x: 1, y: -1)
    ctx.draw(source, in: CGRect(origin: .zero, size: area.size))
    ctx.restoreGState()
}

var images: [String: CGImage] = [:]
func raster(_ id: String, _ crop: Int) -> CGImage {
    let isSheet = id == "old-mill" || id == "old-office"
    let key = isSheet ? "\(id)-\(crop)" : id
    if let available = images[key] { return available }
    let file = assets.appendingPathComponent(id + ".png")
    guard let source = CGImageSourceCreateWithURL(file as CFURL, nil),
          let full = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        fatalError("缺少画面素材 \(id)")
    }
    if isSheet {
        let sheetW = full.width / 2
        let sheetH = full.height / 2
        let x = (crop % 2) * sheetW + 7
        let y = (crop / 2) * sheetH + 7
        let section = CGRect(x: x, y: y, width: sheetW - 14, height: sheetH - 14)
        let image = full.cropping(to: section)!
        images[key] = image
        return image
    }
    images[key] = full
    return full
}

func plate(_ id: String, _ style: Int, _ progress: CGFloat) {
    let source = raster(id, style)
    let variant = (id == "old-office" || id == "old-mill") ? (style % 2) : style
    let p = ease(progress)
    let extra = id == "desk" && style >= 2 ? 0.02 : 0
    let amount = [0.012, 0.22, 0.124, 0.184, 0.075, 0.27, 0.13][variant]
    let move = [0.035, -0.028, 0.033, -0.031, 0.027, 0.024, 0.022][variant]
    let zoom = CGFloat(1 + amount + extra + move * Double(p))
    let centerX = [0.5, 0.82, 0.2, 0.69, 0.63, 0.88, 0.54][variant]
    let centerY = [0.52, 0.45, 0.62, 0.35, 0.62, 0.56, 0.48][variant]
    let fit = max(CGFloat(width) / CGFloat(source.width), CGFloat(height) / CGFloat(source.height))
    let w = CGFloat(source.width) * fit * zoom
    let h = CGFloat(source.height) * fit * zoom
    picture(source, rect((CGFloat(width) - w) * CGFloat(centerX),
                         (CGFloat(height) - h) * CGFloat(centerY), w, h))
    gradient(point(0, 605), point(0, 1080), [alpha(iron, 0), alpha(iron, 0.32)], [0, 1])
}

func paperBackground(_ t: CGFloat) {
    gradient(point(35, 0), point(1785, 1080), [dye(247, 236, 202), dye(233, 218, 180),
             dye(246, 231, 197)], [0, 0.61, 1])
    for y in stride(from: 208, to: 904, by: 44) {
        line(103, CGFloat(y), 1817, CGFloat(y), alpha(under, 0.37), 1)
    }
    for x in stride(from: 109, to: 1818, by: 44) {
        line(CGFloat(x), 209, CGFloat(x), 901, alpha(under, 0.32), 1)
    }
    box(0, 905, 1920, 175, dye(48, 46, 36))
    _ = t
}

struct Cord {
    let a: CGPoint
    let b: CGPoint
    let c: CGPoint
    let d: CGPoint
    func at(_ t: CGFloat) -> CGPoint {
        let m = 1 - t
        let ab = m * m * m
        let bb = 3 * m * m * t
        let cb = 3 * m * t * t
        let db = t * t * t
        return point(ab*a.x + bb*b.x + cb*c.x + db*d.x,
                     ab*a.y + bb*b.y + cb*c.y + db*d.y)
    }
    func draw(_ p: CGFloat, _ color: CGColor, _ weight: CGFloat) {
        let fraction = min(1, max(0, p))
        let segments = max(2, Int(fraction * 45))
        ctx.setStrokeColor(color)
        ctx.setLineWidth(weight)
        ctx.move(to: a)
        for step in 1...segments { ctx.addLine(to: at(fraction * CGFloat(step) / CGFloat(segments))) }
        ctx.strokePath()
    }
}
func route(_ x: CGFloat, _ y: CGFloat, _ endX: CGFloat, _ endY: CGFloat) -> Cord {
    let change = (endX - x) * 0.56
    return Cord(a: point(x, y), b: point(x + change, y),
                c: point(endX - change, endY), d: point(endX, endY))
}
func strand(_ cord: Cord, _ progress: CGFloat, _ time: CGFloat, _ weight: CGFloat) {
    guard progress > 0.006 else { return }
    cord.draw(progress, alpha(sepia, 0.18), weight + 11)
    cord.draw(progress, red, weight)
    let p = cord.at(progress)
    dot(p.x, p.y, weight * 0.62, red)
    if progress > 0.98 {
        let m = cord.at((time * 0.19).truncatingRemainder(dividingBy: 1))
        dot(m.x, m.y, 5, brass)
    }
}

func paperOrder(_ x: CGFloat, _ y: CGFloat, _ tag: String, _ detail: String,
                _ primary: CGColor, _ scale: CGFloat = 1) {
    locally(1, x, y) {
        ctx.scaleBy(x: scale, y: scale)
        box(5, 9, 285, 138, alpha(sepia, 0.21), 5)
        box(0, 0, 285, 138, dye(255, 249, 229), 5)
        box(0, 0, 7, 138, primary, 3)
        line(26, 80, 255, 80, under)
        title(tag, 29, 60, 45, ink, strong)
        title(detail, 29, 117, 28, minor)
    }
}
func badge(_ letter: String, _ x: CGFloat, _ y: CGFloat, _ color: CGColor) {
    dot(x, y, 24, color)
    title(letter, x, y + 10, 29, white, strong, centered: true)
}

func flow(_ id: String, _ t: CGFloat) {
    paperBackground(t)
    mark("色纺流程示意", light: true)
    let context = id == "@flow-context"
    let merge = id == "@flow-merge"
    let repeatCondition = id == "@flow-repeat"
    title(context ? "同色的两张订单" : "两张单，同一段前纺", 104, 168, 58, ink, song)
    let alphaResult: CGFloat = context ? 0.16 : 1
    let arrive = context ? 0.33 * ease(t / 1.2) : (merge ? 0.33 + 0.67 * ease(t / 2.6) : 1)
    let leave: CGFloat = (context || merge) ? 0 : ease(t / 2.8)
    let mix = context ? 0 : (merge ? ease((t - 2.7) / 2.3) : 1)
    title(context ? "还得看用料与前纺工艺" : "同色，且用料与前纺工艺相容", 110, 255, 37, minor)
    paperOrder(108, 356, "甲单", "同色 · 较粗纱", olive)
    paperOrder(108, 647, "乙单", "同色 · 较细纱", sepia)

    let a = route(395, 426, 737, 553)
    let b = route(395, 716, 737, 588)
    let middle = route(827, 571, 1175, 571)
    let splitA = route(1205, 571, 1483, 423)
    let splitB = route(1205, 571, 1483, 715)
    a.draw(1, under, 7)
    b.draw(1, under, 5)
    middle.draw(1, under, 12)
    splitA.draw(1, under, 7)
    splitB.draw(1, under, 5)
    locally(repeatCondition ? 1 - 0.73 * ease(t / 0.9) : 1) {
        strand(a, arrive, t, 10)
        strand(b, arrive, t + 1, 6)
        strand(middle, mix, t, 13)
        strand(splitA, leave, t, 10)
        strand(splitB, leave, t + 1, 6)
    }
    locally(alphaResult) {
        box(736, 529, 183, 84, warm, 9)
        title("前纺合做", 828, 583, 36, ink, strong, centered: true)
        title("粗纱", 1159, 509, 45, ink, strong, centered: true)
        dot(1185, 571, 27, red)
        dot(1185, 571, 10, brass)
        if !merge || t > 4.7 {
            badge("甲", 1038, 672, olive)
            badge("乙", 1100, 672, sepia)
            title("来源各自保留", 1069, 745, 30, minor, centered: true)
        }
    }
    locally(context || merge ? 0.28 : ease((t + 0.8) / 2)) {
        paperOrder(1486, 352, "甲 · 后纺", "按甲单纱支", olive)
        paperOrder(1486, 645, "乙 · 后纺", "按乙单纱支", sepia)
    }
    if repeatCondition {
        box(553, 768, 779, 77, dye(250, 235, 198), 9)
        title("工艺条件变了，先重新判断是否相容", 943, 817, 35, red, strong, centered: true)
    }
}

func oneOrder(_ time: CGFloat) {
    paperBackground(time)
    mark("验收条件示意", light: true)
    title("首轮只跑一张单", 111, 179, 61, ink, song)
    paperOrder(170, 396, "甲单", "来源保留", olive, 1.13)
    let to = route(502, 471, 1270, 471)
    strand(to, ease(time / 1.4), time, 8)
    paperOrder(1274, 396, "后纺", "按甲单纱支", olive, 1.12)
    ctx.saveGState()
    ctx.setStrokeColor(sepia)
    ctx.setLineWidth(3)
    ctx.setLineDash(phase: 0, lengths: [12, 10])
    ctx.stroke(rect(171, 647, 324, 140))
    ctx.restoreGState()
    title("乙单", 214, 716, 42, minor, strong)
    title("这一轮没有第二个来源", 562, 719, 38, minor)
}
func checklist(_ t: CGFloat) {
    paperBackground(t)
    mark("验收范围示意", light: true)
    title("做完以后，查哪几笔", 110, 178, 61, ink, song)
    paperOrder(124, 340, "甲单", "来源", olive)
    paperOrder(124, 530, "乙单", "来源", sepia)
    line(478, 362, 478, 773, sepia, 2)
    let items = ["各来源的数量", "完工怎样分回原单", "材料与成本如何分摊"]
    for (i, item) in items.enumerated() {
        let row = CGFloat(i)
        let y = 319 + row * 166
        locally(ease((t - row * 0.43 + 0.4) / 0.75), 0, (1 - ease((t - row * 0.43) / 0.75)) * 12) {
            line(556, y + 113, 1720, y + 113, under)
            title(item, 585, y + 67, 46, ink, strong)
            box(1490, y + 19, 156, 66, dye(232, 209, 169), 6)
            title("待验", 1568, y + 63, 35, red, strong, centered: true)
        }
    }
}
func recap(_ t: CGFloat) {
    paperBackground(t)
    mark("排产关系示意", light: true)
    title("从自己的两张单开始", 110, 174, 59, ink, song)
    title("先判断用料与工艺是否相容", 110, 249, 36, minor)
    paperOrder(107, 348, "甲单", "需求", olive)
    paperOrder(107, 581, "乙单", "需求", sepia)
    let middle = CGFloat(523)
    strand(route(395, 417, 743, middle - 11), ease(t / 1.9), t, 10)
    strand(route(395, 653, 743, middle + 11), ease(t / 1.9), t, 6)
    box(742, 457, 304, 130, warm, 9)
    title("共同加工", 894, 536, 42, ink, strong, centered: true)
    strand(route(1048, middle, 1388, middle), ease((t - 1) / 1.55), t, 8)
    box(1386, 457, 380, 130, warm, 9)
    title("排到机台和时段", 1576, 536, 42, ink, strong, centered: true)
}

func typeOverlay(_ shot: Shot, _ t: CGFloat) {
    switch shot.overlay {
    case "opening":
        locally(ease(t / 0.75)) {
            box(105, 70, 413, 50, dye(15, 20, 19, 0.83), 7)
            title(timeline.track, 125, 106, 30, white, strong)
        }
    case "old-product", "new-product":
        let old = shot.overlay == "old-product"
        gradient(point(0, 0), point(1440, 0), [alpha(iron, 0.79), alpha(iron, 0)], [0, 1])
        locally(ease(t / 0.68), 0, (1 - ease(t / 0.68)) * 12) {
            title(old ? "过去做的应用" : "这次想做透的套件", 112, 655, 36, brass)
            title(old ? "TotalLINK" : "TotalLINKSuite", 106, 739, 71, white, strong)
        }
    case "title":
        gradient(point(0, 0), point(1580, 0), [alpha(iron, 0.91), alpha(iron, 0.18)], [0, 1])
        locally(ease(t / 0.78)) {
            line(120, 353, 218, 353, brass, 4)
            title("老刘和他的 AI 团队　／　序章", 118, 323, 40, brass, strong)
            title("这一次，", 110, 507, 104, warm, song)
            title("轮到我自己了", 111, 654, 113, warm, song)
        }
    case "orders", "handoff":
        let closing = shot.overlay == "handoff"
        let enter = ease(t / 0.48)
        let second = ease((t - 0.24) / 0.5)
        locally(enter, (1 - enter) * 70, (1 - enter) * -44) {
            paperOrder(1025, 400, "甲单", "较粗纱", olive, 1.12)
        }
        locally(second, (1 - second) * 120, (1 - second) * -20) {
            paperOrder(1130, 572, "乙单", "较细纱", sepia, 1.12)
        }
        if closing {
            locally(ease((t - 0.65) / 0.5)) {
                box(108, 111, 431, 63, dye(16, 21, 21, 0.78), 6)
                title("接第 01 集　两张色纺订单", 132, 155, 33, warm, strong)
            }
        }
    default:
        break
    }
}

func pictureShot(_ shot: Shot, _ time: CGFloat) {
    let t = max(0, time - shot.start)
    let progress = t / max(0.001, shot.end - shot.start)
    if shot.asset.hasPrefix("@flow") {
        flow(shot.asset, t)
    } else if shot.asset == "@checklist" {
        checklist(t)
    } else if shot.asset == "@one-order" {
        oneOrder(t)
    } else if shot.asset == "@recap" {
        recap(t)
    } else {
        plate(shot.asset, shot.crop, progress)
        typeOverlay(shot, t)
        mark(shot.overlay == "handoff" || shot.overlay == "orders"
             ? "AI 画面与订单示意" : "AI 画面示意", light: false)
    }
}

func subtitles(_ cue: Cue) {
    let fontSize: CGFloat = 50
    let width = cue.text.map { labelData($0, fontSize, white, strong).1 }.max()! + 68
    let rows = CGFloat(cue.text.count)
    let y = 1004 - rows * 61
    box(960 - width / 2, y, width, 61 * rows + 10, dye(17, 20, 19, 0.87), 10)
    for (row, words) in cue.text.enumerated() {
        title(words, 960, y + 51 + 61 * CGFloat(row), fontSize, white, strong, centered: true)
    }
}

var shotIndex = 0
var cueIndex = 0
let end = CGFloat(timeline.frames) / CGFloat(timeline.fps)
let crossfade: Set<String> = ["@flow-context", "@recap", "@checklist"]
let stdoutHandle = FileHandle.standardOutput
let samples = CommandLine.arguments.dropFirst(3).compactMap(Int.init).sorted()
let frames = samples.isEmpty ? Array(0..<timeline.frames) : samples
for frame in frames {
    autoreleasepool {
        let time = CGFloat(frame) / CGFloat(timeline.fps)
        while shotIndex + 1 < timeline.shots.count && timeline.shots[shotIndex + 1].start <= time {
            shotIndex += 1
        }
        let shot = timeline.shots[shotIndex]
        let local = time - shot.start
        if shotIndex > 0 && crossfade.contains(shot.asset) && local < 0.32 {
            pictureShot(timeline.shots[shotIndex - 1], shot.start)
            locally(ease(local / 0.32)) { pictureShot(shot, time) }
        } else {
            pictureShot(shot, time)
        }
        while cueIndex + 1 < timeline.cues.count && timeline.cues[cueIndex + 1].start <= time {
            cueIndex += 1
        }
        let cue = timeline.cues[cueIndex]
        if cue.start <= time && time < cue.end { subtitles(cue) }
        if frame < 8 { box(0, 0, 1920, 1080, alpha(iron, 1 - ease(CGFloat(frame) / 8))) }
        if time > end - 0.8 { box(0, 0, 1920, 1080, alpha(iron, ease((time - end + 0.8) / 0.8))) }
        let bytes = Data(bytesNoCopy: ctx.data!, count: width * height * 4, deallocator: .none)
        stdoutHandle.write(bytes)
    }
}
