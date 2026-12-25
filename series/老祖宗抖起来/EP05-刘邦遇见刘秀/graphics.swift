import AppKit
import Foundation

let size = NSSize(width: 1080, height: 1920)
let ink = color(0x101f25)
let gold = color(0xd4a870)
let ivory = color(0xf8e8cd)
let muted = color(0xa4b6b5)
let warm = color(0xf0ab86)
let cool = color(0x9ad7cd)
let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let art = rect(72, 358, 936, 1018)

struct Frame: Decodable {
    let file: String
    let shot: String
    let chapter: String
    let actor: String?
    let lines: [String]
    let fact: String?
    let light: Double?
}

func color(_ number: UInt32, _ alpha: CGFloat = 1) -> NSColor {
    NSColor(srgbRed: CGFloat((number >> 16) & 255) / 255,
            green: CGFloat((number >> 8) & 255) / 255,
            blue: CGFloat(number & 255) / 255, alpha: alpha)
}

func rect(_ x: CGFloat, _ top: CGFloat, _ w: CGFloat, _ h: CGFloat) -> NSRect {
    NSRect(x: x, y: size.height - top - h, width: w, height: h)
}

func fill(_ box: NSRect, _ shade: NSColor, _ radius: CGFloat = 0) {
    shade.setFill()
    NSBezierPath(roundedRect: box, xRadius: radius, yRadius: radius).fill()
}

func outline(_ box: NSRect, _ shade: NSColor, _ width: CGFloat, _ radius: CGFloat = 0) {
    shade.setStroke()
    let path = NSBezierPath(roundedRect: box, xRadius: radius, yRadius: radius)
    path.lineWidth = width
    path.stroke()
}

func label(_ value: String, _ x: CGFloat, _ top: CGFloat, _ width: CGFloat, _ point: CGFloat,
           _ shade: NSColor, font: String = "PingFangSC-Medium", align: NSTextAlignment = .left,
           tracking: CGFloat = 0) {
    let face = NSFont(name: font, size: point) ?? .systemFont(ofSize: point, weight: .medium)
    let attributes: [NSAttributedString.Key: Any] = [.font: face, .foregroundColor: shade, .kern: tracking]
    let text = NSAttributedString(string: value, attributes: attributes)
    let measured = text.size()
    precondition(measured.width <= width + 1, "Text overflows: \(value) \(measured.width) > \(width)")
    let origin = x + (align == .center ? (width - measured.width) / 2 : align == .right ? width - measured.width : 0)
    text.draw(at: NSPoint(x: origin, y: size.height - top - measured.height))
}

func gradient(_ from: NSColor, _ to: NSColor, _ area: NSRect, _ angle: CGFloat) {
    NSGradient(starting: from, ending: to)!.draw(in: area, angle: angle)
}

func load(_ name: String) -> CGImage {
    let path = root.appendingPathComponent("assets/\(name).png")
    return NSImage(contentsOf: path)!.cgImage(forProposedRect: nil, context: nil, hints: nil)!
}

let cast = load("cast")
let stage = load("stage")

func tile(_ sheet: CGImage, _ x: Int, _ y: Int) -> NSImage {
    let w = sheet.width / 2
    let h = sheet.height / 2
    let crop = sheet.cropping(to: CGRect(x: x * w, y: y * h, width: w, height: h))!
    return NSImage(cgImage: crop, size: NSSize(width: w, height: h))
}

let artwork = ["wide": tile(cast, 0, 0), "bang": tile(cast, 1, 0), "xiu": tile(cast, 0, 1),
               "look": tile(cast, 1, 1), "fork": tile(stage, 0, 0), "seal": tile(stage, 1, 0),
               "letters": tile(stage, 0, 1), "city": tile(stage, 1, 1)]

func picture(_ key: String, in box: NSRect) {
    let image = artwork[key]!
    let width = image.size.width
    let height = width * box.height / box.width
    let cropAnchor: [String: CGFloat] = ["seal": 0.50, "letters": 0.42, "xiu": 0.06, "look": 0.08]
    let anchor = cropAnchor[key, default: 0.23]
    let crop = NSRect(x: 0, y: (image.size.height - height) * (1 - anchor), width: width, height: height)
    NSGraphicsContext.saveGraphicsState()
    NSBezierPath(roundedRect: box, xRadius: 20, yRadius: 20).addClip()
    image.draw(in: box, from: crop, operation: .sourceOver, fraction: 1,
               respectFlipped: false, hints: [.interpolation: NSImageInterpolation.high])
    NSGraphicsContext.restoreGraphicsState()
}

func glow(_ shade: NSColor, _ x: CGFloat, _ y: CGFloat) {
    NSGraphicsContext.saveGraphicsState()
    NSBezierPath(roundedRect: art, xRadius: 20, yRadius: 20).addClip()
    NSGradient(starting: shade, ending: shade.withAlphaComponent(0))!
        .draw(in: NSBezierPath(ovalIn: rect(x - 240, y - 240, 480, 480)), relativeCenterPosition: .zero)
    NSGraphicsContext.restoreGraphicsState()
}

func arrow(_ centerX: CGFloat, _ top: CGFloat, left: Bool, shade: NSColor) {
    let direction: CGFloat = left ? -1 : 1
    let y = size.height - top
    let tip = centerX + direction * 20
    let from = centerX - direction * 20
    let notch = tip - direction * 17
    let path = NSBezierPath()
    path.move(to: NSPoint(x: from, y: y))
    path.line(to: NSPoint(x: tip, y: y))
    path.move(to: NSPoint(x: notch, y: y + 14))
    path.line(to: NSPoint(x: tip, y: y))
    path.line(to: NSPoint(x: notch, y: y - 14))
    shade.setStroke()
    path.lineWidth = 4
    path.lineCapStyle = .round
    path.lineJoinStyle = .round
    path.stroke()
}

func sign(_ x: CGFloat, _ title: String, _ shade: NSColor, left: Bool) {
    let y: CGFloat = 948
    fill(rect(x + 17, y + 13, 340, 158), color(0x070d10, 0.74), 15)
    fill(rect(x, y, 340, 158), left ? color(0x392d21) : color(0x1b3636), 15)
    outline(rect(x, y, 340, 158), shade, 2.5, 15)
    fill(rect(x + 23, y + 20, 7, 7), shade, 3.5)
    fill(rect(x + 310, y + 20, 7, 7), shade, 3.5)
    label("回大汉", x, y + 17, 340, 28, shade, align: .center, tracking: 3)
    label(title, x, y + 46, 340, 67, ivory, font: "SongtiSC-Bold", align: .center, tracking: 6)
    arrow(x + (left ? 52 : 287), y + 105, left: left, shade: shade)
}

func header(_ chapter: String) {
    label("老祖宗抖起来", 74, 81, 630, 40, ivory, font: "SongtiSC-Bold", tracking: 4)
    label("第五集", 790, 88, 216, 31, gold, align: .right, tracking: 4)
    fill(rect(74, 150, 932, 1), color(0xa88254, 0.65))
    fill(rect(74, 150, 56, 3), gold)
    label(chapter == "时光隧道" ? "面面相觑" : "时光隧道  /  面面相觑", 74, 185, 932, 30, gold, tracking: 4)
    label(chapter, 70, 230, 945, 86, ivory, font: "SongtiSC-Bold", tracking: 3)
}

func footer() {
    fill(rect(74, 1747, 932, 1), color(0x8ba3a1, 0.42))
    label("跨时空剧情演绎  ·  AI 制作", 74, 1771, 932, 31, muted, align: .center, tracking: 3)
}

func source(_ fact: String) {
    let details: [String: (String, String)] = [
        "feng": ("汉六年 · 前201年｜封雍齿为什方侯", "《史记·留侯世家》"),
        "fire": ("更始二年 · 24年｜邯郸焚毁往来文书", "《后汉书·光武帝纪》"),
        "quote": ("原文｜令反侧子自安", "《后汉书·光武帝纪》"),
    ]
    let (title, citation) = details[fact]!
    let box = rect(88, 1234, 904, 125)
    fill(box, color(0x0c1d21, 0.97), 12)
    outline(box, color(0xd4a870, 0.7), 1.5, 12)
    label(title, 115, 1246, 848, 35, ivory)
    label(citation, 115, 1300, 848, 28, gold)
}

func captions(_ frame: Frame) {
    guard let actor = frame.actor, !frame.lines.isEmpty else { return }
    let bang = actor == "bang"
    let name = bang ? "刘邦" : "刘秀"
    let tint = bang ? warm : cool
    fill(rect(73, 1415, 6, 47), tint, 3)
    label(name, 92, 1401, 840, 42, tint, font: "PingFangSC-Semibold", tracking: 4)
    for (index, words) in frame.lines.enumerated() {
        let point: CGFloat = min(61, floor(922 / CGFloat(words.count)))
        label(words, 74, 1478 + CGFloat(index) * 88, 932, point, ivory, font: "PingFangSC-Semibold")
    }
}

func credits() {
    header("刘邦遇见刘秀")
    picture("city", in: rect(72, 355, 936, 795))
    outline(rect(72, 355, 936, 795), color(0xc19664, 0.7), 2, 20)
    label("你也开了个汉朝？", 72, 1184, 936, 60, ivory, font: "SongtiSC-Bold", align: .center)
    label("本集史料", 74, 1335, 932, 34, gold, align: .center, tracking: 3)
    label("《史记·留侯世家》《史记·高祖本纪》", 74, 1400, 932, 36, ivory, align: .center)
    label("《后汉书·光武帝纪第一上》", 74, 1464, 932, 36, ivory, align: .center)
    label("人物插画与双人配音由 AI 制作", 74, 1585, 932, 31, muted, align: .center)
    footer()
}

func draw(_ frame: Frame) {
    gradient(ink, color(0x162e33), rect(0, 0, 1080, 1920), 70)
    if frame.shot == "credits" {
        credits()
        return
    }
    header(frame.chapter)
    picture(frame.shot, in: art)
    if frame.shot == "fork" {
        if let light = frame.light {
            glow(warm.withAlphaComponent(light), 319, 790)
            glow(cool.withAlphaComponent(light), 771, 790)
        }
        sign(135, "长安", gold, left: true)
        sign(606, "洛阳", cool, left: false)
    }
    outline(art, color(0xc19664, 0.7), 2, 20)
    if let fact = frame.fact { source(fact) }
    captions(frame)
    footer()
}

let command = CommandLine.arguments
let graphics = try JSONDecoder().decode([Frame].self, from: Data(contentsOf: URL(fileURLWithPath: command[1])))
for frame in graphics {
    let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(size.width), pixelsHigh: Int(size.height),
                                  bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                  colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
    draw(frame)
    NSGraphicsContext.restoreGraphicsState()
    let data = bitmap.representation(using: .jpeg, properties: [.compressionFactor: 0.95])!
    try data.write(to: URL(fileURLWithPath: frame.file))
}
