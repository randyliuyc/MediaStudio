import AppKit
import ImageIO

struct Cue: Decodable {
    let id: Int
    let actor: String
    let shot: String
    let chapter: String
    let text: [String]
    let start: Double
    let end: Double
}
struct Actor {
    let detail: String
    let accent: NSColor
}
struct Art {
    let image: CGImage
    let prop: Bool
}
let cwd = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let assets = cwd.appendingPathComponent("assets")
let work = cwd.appendingPathComponent("work")
let width = 1080
let height = 1920
let artX = 64
let artY = 324
let artSize = 952

func rgb(_ hex: UInt32, opacity: CGFloat = 1) -> NSColor {
    NSColor(srgbRed: CGFloat((hex >> 16) & 255) / 255,
            green: CGFloat((hex >> 8) & 255) / 255,
            blue: CGFloat(hex & 255) / 255, alpha: opacity)
}
let cream = rgb(0xffeaca)
let pale = rgb(0xe1bf94)
let brass = rgb(0xb39470)
let line = rgb(0x614236)
let base = rgb(0x1a1413)
let deep = rgb(0x140f10)
let cinnabar = rgb(0xa53f2a)
let actors = [
    "司马光": Actor(detail: "北宋 · 主持", accent: rgb(0xa6cab7)),
    "秦始皇": Actor(detail: "秦 · 统一六国", accent: rgb(0xf0a89a)),
    "刘邦": Actor(detail: "西汉 · 汉高祖", accent: rgb(0xf2c577)),
    "杨坚": Actor(detail: "隋 · 隋文帝", accent: rgb(0xa9badb)),
]
let props = ["scale": "统一度量衡", "grain": "粮袋", "ledger": "征役簿", "land": "山川与民居"]

func canvas(_ w: Int, _ h: Int, _ filename: String, _ draw: (CGContext) -> Void) throws {
    let ctx = CGContext(data: nil, width: w, height: h,
        bitsPerComponent: 8, bytesPerRow: w * 4,
        space: CGColorSpace(name: CGColorSpace.sRGB)!,
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.translateBy(x: 0, y: CGFloat(h))
    ctx.scaleBy(x: 1, y: -1)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: true)
    draw(ctx)
    NSGraphicsContext.restoreGraphicsState()
    let image = ctx.makeImage()!
    let dest = CGImageDestinationCreateWithURL(work.appendingPathComponent(filename) as CFURL,
        "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(dest, image, nil)
    guard CGImageDestinationFinalize(dest) else { throw CocoaError(.fileWriteUnknown) }
}
func solid(_ c: NSColor, _ x: Int, _ y: Int, _ w: Int, _ h: Int) {
    c.setFill()
    NSRect(x: x, y: y, width: w, height: h).fill()
}
func gradient(_ first: NSColor, _ second: NSColor, _ x: Int, _ y: Int, _ w: Int, _ h: Int) {
    NSGradient(starting: first, ending: second)!.draw(in: NSRect(x: x, y: y, width: w, height: h), angle: 90)
}
func label(_ value: String, x: CGFloat, y: CGFloat, size: CGFloat, color: NSColor,
           face: String = "PingFangSC-Medium", align: CGFloat = 0, tracking: CGFloat = 0) {
    let font = NSFont(name: face, size: size) ?? NSFont.systemFont(ofSize: size, weight: .medium)
    let style = [NSAttributedString.Key.font: font, .foregroundColor: color, .kern: tracking] as [NSAttributedString.Key: Any]
    let attributed = NSAttributedString(string: value, attributes: style)
    attributed.draw(at: CGPoint(x: x - align * attributed.size().width, y: y))
}
func drawImage(_ source: CGImage, rect: NSRect) {
    NSGraphicsContext.current?.imageInterpolation = .high
    NSImage(cgImage: source, size: NSSize(width: source.width, height: source.height))
        .draw(in: rect, from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
}
func artwork(_ filename: String, columns: Int, keys: [String], prop: Bool) -> [String: Art] {
    let src = CGImageSourceCreateWithURL(assets.appendingPathComponent(filename) as CFURL, nil)!
    let atlas = CGImageSourceCreateImageAtIndex(src, 0, nil)!
    let w = atlas.width / columns
    let h = atlas.height / 2
    return Dictionary(uniqueKeysWithValues: keys.enumerated().map { index, key in
        let rect = CGRect(x: index % columns * w + 1, y: index / columns * h + 1,
                          width: w - 2, height: h - 2)
        return (key, Art(image: atlas.cropping(to: rect)!, prop: prop))
    })
}
func masthead() {
    cinnabar.setFill()
    NSBezierPath(roundedRect: NSRect(x: 64, y: 86, width: 84, height: 84), xRadius: 15, yRadius: 15).fill()
    label("祖", x: 106, y: 93, size: 43, color: cream, face: "SongtiSC-Bold", align: 0.5)
    label("老祖宗抖起来", x: 176, y: 79, size: 40, color: cream, face: "PingFangSC-Semibold", tracking: 2)
    label("热点话题 · 圆桌讨论", x: 178, y: 134, size: 28, color: pale, tracking: 2)
    label("EP 02", x: 1016, y: 105, size: 30, color: pale, face: "Menlo-Regular", align: 1, tracking: 2)
    solid(line, 64, 186, 952, 2)
    label("天下分合，真有定数吗？", x: 64, y: 215, size: 69, color: cream, face: "SongtiSC-Bold", tracking: 1)
}
func footer(_ progress: Double, _ chapter: String) {
    solid(line, 64, 1726, 952, 2)
    solid(rgb(0xde9872), 64, 1726, Int(952 * progress), 3)
    label(chapter, x: 64, y: 1760, size: 27, color: pale, tracking: 3)
    label("跨朝圆桌", x: 1016, y: 1760, size: 25, color: brass, align: 1, tracking: 3)
}
let cast = artwork("cast.png", columns: 3, keys: ["wide", "sima", "qin", "liu", "yang", "reaction"], prop: false)
let objects = artwork("objects.png", columns: 2, keys: ["scale", "grain", "ledger", "land"], prop: true)
let art = cast.merging(objects) { original, _ in original }

for (key, value) in art {
    try canvas(artSize, artSize, "art-\(key).png") { _ in
        if value.prop {
            let h = Int(round(CGFloat(artSize) * CGFloat(value.image.height) / CGFloat(value.image.width)))
            let y = (artSize - h) / 2
            gradient(rgb(0x36261f), rgb(0x211815), 0, 0, artSize, artSize)
            drawImage(value.image, rect: NSRect(x: 0, y: y, width: artSize, height: h))
            solid(rgb(0xa16c49), 0, y, artSize, 2)
            solid(rgb(0x9a684b), 0, y + h, artSize, 2)
            label(props[key]!, x: 55, y: 53, size: 35, color: pale, face: "SongtiSC-Bold", tracking: 5)
        } else {
            drawImage(value.image, rect: NSRect(x: 0, y: 0, width: artSize, height: artSize))
        }
    }
}

let cues = try JSONDecoder().decode([Cue].self, from: Data(contentsOf: work.appendingPathComponent("timeline.json")))
for cue in cues {
    try canvas(width, height, String(format: "overlay-%02d.png", cue.id)) { ctx in
        gradient(base, deep, 0, 0, width, height)
        ctx.clear(CGRect(x: artX, y: artY, width: artSize, height: artSize))
        masthead()
        solid(line, artX - 2, artY - 2, artSize + 4, 2)
        solid(line, artX - 2, artY + artSize, artSize + 4, 2)
        solid(line, artX - 2, artY, 2, artSize)
        solid(line, artX + artSize, artY, 2, artSize)
        let actor = actors[cue.actor]!
        solid(actor.accent, 64, 1322, 4, 46)
        label(cue.actor, x: 89, y: 1305, size: 48, color: actor.accent, face: "PingFangSC-Semibold")
        label(actor.detail, x: 1016, y: 1320, size: 28, color: actor.accent, align: 1, tracking: 2)
        if cue.text.count == 1 {
            label(cue.text[0], x: 540, y: 1464, size: 58, color: cream, face: "PingFangSC-Semibold", align: 0.5)
        } else {
            for (row, text) in cue.text.enumerated() {
                label(text, x: 540, y: CGFloat(1425 + 84 * row), size: text.count > 16 ? 53 : 58, color: cream,
                      face: "PingFangSC-Semibold", align: 0.5)
            }
        }
        footer(cue.end / cues.last!.end, cue.chapter)
    }
}
try canvas(width, height, "credits.png") { _ in
    gradient(base, deep, 0, 0, width, height)
    masthead()
    let source = cast["wide"]!.image
    let strip = source.cropping(to: CGRect(x: 0, y: 52, width: source.width, height: 330))!
    drawImage(strip, rect: NSRect(x: 64, y: 324, width: 952, height: 616))
    solid(line, 64, 940, 952, 3)
    label("题引与史料", x: 64, y: 990, size: 58, color: cream, face: "SongtiSC-Bold", tracking: 2)
    label("题引", x: 64, y: 1093, size: 33, color: pale, face: "PingFangSC-Semibold")
    label("《三国演义》第一回", x: 190, y: 1088, size: 40, color: cream)
    label("史实", x: 64, y: 1197, size: 33, color: pale, face: "PingFangSC-Semibold")
    label("《史记》秦始皇本纪、陈涉世家", x: 190, y: 1194, size: 39, color: cream)
    label("高祖本纪、汉兴以来诸侯王年表", x: 213, y: 1253, size: 39, color: cream)
    label("《隋书》高祖纪、炀帝纪", x: 190, y: 1318, size: 39, color: cream)
    label("《资治通鉴》隋纪", x: 190, y: 1378, size: 39, color: cream)
    solid(line, 64, 1495, 952, 2)
    label("跨时空对白及桌上道具属演绎", x: 64, y: 1532, size: 35, color: pale)
    label("画面与配音由 AI 生成", x: 64, y: 1590, size: 35, color: pale)
    footer(1, "本集完")
}
