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
let originalAssets = cwd.deletingLastPathComponent().appendingPathComponent("assets")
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
    "曹操": Actor(detail: "东汉末 · 丞相", accent: rgb(0xdab09f)),
    "孙权": Actor(detail: "东汉末／三国 · 吴主", accent: rgb(0x8fc6a6)),
    "李世民": Actor(detail: "唐 · 唐太宗", accent: rgb(0xefd6a0)),
    "杜甫": Actor(detail: "唐 · 诗人", accent: rgb(0xc4c9cf)),
    "赵匡胤": Actor(detail: "北宋 · 宋太祖", accent: rgb(0xe9a589)),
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
func artwork(_ filename: String, from directory: URL, columns: Int, keys: [String], prop: Bool) -> [String: Art] {
    let src = CGImageSourceCreateWithURL(directory.appendingPathComponent(filename) as CFURL, nil)!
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
    label("跨朝圆桌 · 长版", x: 178, y: 134, size: 28, color: pale, tracking: 2)
    label("EP 02", x: 1016, y: 105, size: 30, color: pale, face: "Menlo-Regular", align: 1, tracking: 2)
    solid(line, 64, 186, 952, 2)
    label("天下分合，真有定数吗？", x: 64, y: 215, size: 69, color: cream, face: "SongtiSC-Bold", tracking: 1)
}
func footer(_ progress: Double, _ chapter: String) {
    solid(line, 64, 1726, 952, 2)
    solid(rgb(0xde9872), 64, 1726, Int(952 * progress), 3)
    label(chapter, x: 64, y: 1760, size: 27, color: pale, tracking: 3)
    label("AI 画面与配音 · 虚构对白", x: 1016, y: 1760, size: 24, color: brass, align: 1, tracking: 1)
}
let cast = artwork("cast.png", from: originalAssets, columns: 3, keys: ["wide", "sima", "qin", "liu", "yang", "reaction"], prop: false)
let objects = artwork("objects.png", from: originalAssets, columns: 2, keys: ["scale", "grain", "ledger", "land"], prop: true)
let guests = artwork("guests.png", from: assets, columns: 3,
    keys: ["cao", "sun", "caosun", "li", "du", "zhao"], prop: false)
let scenes = artwork("scenes.png", from: assets, columns: 3,
    keys: ["river", "suitang", "door", "seal", "forts", "dusong"], prop: false)
let art = [objects, guests, scenes].reduce(cast) { all, group in
    all.merging(group) { original, _ in original }
}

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

let footnotes: [Int: String] = [
    1: "道具示意 · 秦汉度量衡", 2: "道具示意 · 征发与服役",
    13: "小说题引 ·《三国演义》第一回",
    18: "史事示意 · 赤壁，建安十三年（208）",
    23: "史实 · 西晋灭吴（280）",
    25: "史实 · 西晋灭亡（316）",
    26: "史实 · 隋平陈，开皇九年（589）",
    32: "史料 ·《贞观政要》卷一",
    36: "诗歌演绎 · 杜甫《石壕吏》",
    38: "诗歌演绎 · 三子戍邺，两子战死",
    39: "诗歌演绎 · 老妇自请应河阳役",
    44: "史实 · 陈桥兵变（960）",
    46: "史事示意 · 禁军将领改任",
    47: "轶事 · 酒席细节见不同记载",
    51: "史实 · 宋太宗灭北汉（979）",
    57: "道具示意 · 秤砣", 59: "道具示意 · 征役簿",
]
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
        if let annotation = footnotes[cue.id] {
            solid(rgb(0x181210, opacity: 0.88), 85, 1193, 477, 58)
            solid(rgb(0xdb9a69), 85, 1193, 3, 58)
            label(annotation, x: 103, y: 1202, size: 28, color: cream)
        }
        let actor = actors[cue.actor]!
        solid(actor.accent, 64, 1322, 4, 46)
        label(cue.actor, x: 89, y: 1305, size: 48, color: actor.accent, face: "PingFangSC-Semibold")
        label(actor.detail, x: 1016, y: 1320, size: 28, color: actor.accent, align: 1, tracking: 2)
        if cue.text.count == 1 {
            label(cue.text[0], x: 540, y: 1464, size: 58, color: cream, face: "PingFangSC-Semibold", align: 0.5)
        } else {
            for (row, text) in cue.text.enumerated() {
                label(text, x: 540, y: CGFloat(1425 + 84 * row), size: min(57, 900 / CGFloat(text.count)), color: cream,
                      face: "PingFangSC-Semibold", align: 0.5)
            }
        }
        footer(cue.end / cues.last!.end, cue.chapter)
    }
}
func credits(_ part: Int, _ title: String, _ lines: [String], _ summary: [String], _ shot: String) throws {
    try canvas(width, height, "credits-\(part).png") { _ in
        gradient(base, deep, 0, 0, width, height)
        masthead()
        let source = art[shot]!.image
        let stripHeight = Int(Double(source.width) * 0.47)
        let strip = source.cropping(to: CGRect(x: 0, y: 90, width: source.width, height: stripHeight))!
        drawImage(strip, rect: NSRect(x: 64, y: 324, width: 952, height: 448))
        solid(line, 64, 772, 952, 3)
        label(title, x: 64, y: 825, size: 61, color: cream, face: "SongtiSC-Bold", tracking: 3)
        for (index, item) in lines.enumerated() {
            label(item, x: 64, y: CGFloat(950 + 73 * index), size: 37, color: cream)
        }
        solid(line, 64, 1450, 952, 2)
        for (index, item) in summary.enumerated() {
            label(item, x: 64, y: CGFloat(1493 + 61 * index), size: 33, color: pale)
        }
        footer(1, "史料索引 · \(part)／2")
    }
}
try credits(1, "题引与史料", [
    "小说题引  《三国演义》第一回",
    "秦汉  《史记》秦始皇本纪、高祖本纪",
    "　　　　 陈涉世家、汉兴以来诸侯王年表",
    "赤壁  《三国志》武帝纪、吴主传、周瑜传",
    "西晋  《晋书》武帝纪、惠帝纪、愍帝纪",
    "隋唐  《隋书》高祖纪、炀帝纪",
], ["跨时空同桌、逐句对白及道具属演绎", "插画与人声由 AI 生成"], "caosun")
try credits(2, "史料与诗歌", [
    "守成  《贞观政要》卷一",
    "诗歌  杜甫《石壕吏》",
    "北宋  《宋史》太祖本纪、太宗本纪、赵普传",
    "　　  《续资治通鉴长编》卷二",
    "宋辽  《宋史》太宗本纪、《辽史》耶律沙传",
], ["诗歌情节按原作转述，宴席细节存异", "完整出处和制作记录见长版随片说明"], "dusong")
