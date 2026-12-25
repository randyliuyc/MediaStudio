import AppKit
import ImageIO

struct Cue: Decodable {
    let id: Int
    let shot: String
    let actor: String
    let text: [String]
    let start: Double
    let end: Double
}

let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let assets = root.appendingPathComponent("assets")
let work = root.appendingPathComponent("work")
let width = 1080, height = 1920
let field = CGRect(x: 64, y: 339, width: 952, height: 935)

func rgb(_ hex: UInt32, _ alpha: CGFloat = 1) -> NSColor {
    NSColor(srgbRed: CGFloat((hex >> 16) & 255)/255, green: CGFloat((hex >> 8) & 255)/255,
            blue: CGFloat(hex & 255)/255, alpha: alpha)
}
let ink = rgb(0x151c1c), deep = rgb(0x0e1515), cream = rgb(0xf9e9cb)
let sand = rgb(0xcab092), gold = rgb(0xe9b971), red = rgb(0xa3342c)
let rule = rgb(0x725542), charcoal = rgb(0x30231e), faded = rgb(0xa79d87)
let mint = rgb(0xb5cab7), peach = rgb(0xf1b093)
let serif = "SongtiSC-Bold"

let roles: [String: (String, String, NSColor)] = [
    "sima": ("司马光", "北宋 · 主持", mint),
    "qian": ("乾隆", "清 · 主咖", peach),
    "wang": ("王羲之", "东晋 · 来宾", rgb(0xd0cfaa)),
    "su": ("苏轼", "北宋 · 来宾", rgb(0xe3bbd0)),
]

func rect(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) -> CGRect {
    CGRect(x: x, y: y, width: w, height: h)
}

func box(_ color: NSColor, _ frame: CGRect, stroke: NSColor? = nil, edge: CGFloat = 1.5) {
    let shape = NSBezierPath(rect: frame)
    color.setFill()
    shape.fill()
    if let stroke {
        shape.lineWidth = edge
        stroke.setStroke()
        shape.stroke()
    }
}

func gradient(_ first: NSColor, _ second: NSColor, _ frame: CGRect, _ angle: CGFloat = 90) {
    NSGradient(starting: first, ending: second)!.draw(in: frame, angle: angle)
}

func line(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ color: NSColor) {
    box(color, rect(x, y, w, 2))
}

func type(_ value: String, _ x: CGFloat, _ y: CGFloat, _ size: CGFloat, _ color: NSColor,
          face: String = "PingFangSC-Medium", align: CGFloat = 0, kern: CGFloat = 0) {
    let font = NSFont(name: face, size: size) ?? NSFont.systemFont(ofSize: size, weight: .medium)
    let text = NSAttributedString(string: value,
            attributes: [.font: font, .foregroundColor: color, .kern: kern])
    text.draw(at: CGPoint(x: x - text.size().width*align, y: y))
}

func save(_ name: String, draw: () -> Void) throws {
    let ctx = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                        bytesPerRow: width*4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.translateBy(x: 0, y: CGFloat(height))
    ctx.scaleBy(x: 1, y: -1)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: true)
    draw()
    NSGraphicsContext.restoreGraphicsState()
    let path = work.appendingPathComponent(name + ".png")
    let image = CGImageDestinationCreateWithURL(path as CFURL, "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(image, ctx.makeImage()!, nil)
    guard CGImageDestinationFinalize(image) else { throw CocoaError(.fileWriteUnknown) }
}

func sheet(_ file: String, _ keys: [String]) throws -> [String: CGImage] {
    let url = assets.appendingPathComponent(file)
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let atlas = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        throw CocoaError(.fileReadCorruptFile)
    }
    let w = atlas.width/2, h = atlas.height/2
    let inset = 12
    return Dictionary(uniqueKeysWithValues: keys.enumerated().map { i, key in
        let area = CGRect(x: i%2*w+inset, y: i/2*h+inset, width: w-inset*2, height: h-inset*2)
        return (key, atlas.cropping(to: area)!)
    })
}

func paint(_ image: CGImage, in frame: CGRect, zoom: CGFloat = 1, bias: CGFloat = 0.42) {
    NSGraphicsContext.saveGraphicsState()
    NSBezierPath(rect: frame).addClip()
    let w = CGFloat(image.width), h = CGFloat(image.height)
    let factor = max(frame.width/w, frame.height/h) * zoom
    let target = rect(frame.midX - w*factor/2, frame.minY - (h*factor-frame.height)*bias,
                      w*factor, h*factor)
    NSImage(cgImage: image, size: NSSize(width: w, height: h))
        .draw(in: target, from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
    NSGraphicsContext.restoreGraphicsState()
}

let art = try sheet("cast.png", ["sima", "qian", "wang", "su"])
    .merging(sheet("stage.png", ["stage", "prop", "blank", "duo"])) { first, _ in first }

func stamp(_ top: String, _ bottom: String, at center: CGPoint, size: CGFloat, degrees: CGFloat,
           paper: Bool = false) {
    NSGraphicsContext.saveGraphicsState()
    let transform = NSAffineTransform()
    transform.translateX(by: center.x, yBy: center.y)
    transform.rotate(byDegrees: degrees)
    transform.concat()
    let area = rect(-size/2, -size/2, size, size)
    let pigment = paper ? rgb(0x962d23) : rgb(0xa63028, 0.98)
    box(pigment, area, stroke: cream, edge: size*0.027)
    let margin = size*0.067
    box(.clear, area.insetBy(dx: margin, dy: margin), stroke: rgb(0xf2cca1, 0.9), edge: size*0.013)
    type(top, 0, -size*0.40, size*0.30, cream, face: serif, align: 0.5, kern: 0.05*size)
    type(bottom, 0, -size*0.055, size*0.30, cream, face: serif, align: 0.5, kern: 0.05*size)
    let context = NSGraphicsContext.current!.cgContext
    context.clip(to: area.insetBy(dx: 3, dy: 3))
    var state: UInt64 = 59487
    for index in 0..<250 {
        state = 2862933555777941757 &* state &+ 3037000493
        let x = size*(CGFloat(state & 1023)/1023 - 0.5)
        let y = size*(CGFloat((state >> 20) & 1023)/1023 - 0.5)
        let w = size * (index % 4 == 0 ? 0.009 : 0.004)
        box(rgb(0xf8d7a3, 0.16), rect(x, y, w*1.9, w))
    }
    NSGraphicsContext.restoreGraphicsState()
}

func base(_ id: Int) {
    gradient(ink, deep, rect(0, 0, 1080, 1920))
    box(.clear, rect(42, 94, 996, 1692), stroke: rgb(0x52473b))
    box(red, rect(68, 117, 49, 49))
    type("抖", 92, 119, 32, cream, face: serif, align: 0.5)
    type("老祖宗抖起来", 132, 122, 33, cream, face: "PingFangSC-Semibold", kern: 1.5)
    type("EP 04", 1012, 126, 28, gold, align: 1, kern: 4)
    line(68, 183, 944, rule)
    type("乾隆，给画留点空白吧！", 68, 206, 57, cream, face: serif)
    let topic = id <= 3 ? "槽点人物 · 吐槽大会" : id <= 11 ? "一封信，几层印" :
                id <= 19 ? "东坡也有一笔" : id <= 24 ? "隔着几百年的雪" : "片尾留白"
    type(topic, 70, 285, 29, gold)
    line(67, 1707, 946, rule)
    type("跨时空剧情演绎", 70, 1724, 27, sand)
    type("AI 制作", 1010, 1724, 27, sand, align: 1)
}

func paper() {
    box(rgb(0x30251f), field)
    box(rgb(0x49372b), field.insetBy(dx: 26, dy: 26), stroke: rule)
    let page = field.insetBy(dx: 63, dy: 63)
    gradient(rgb(0xf1deb6), rgb(0xd8b78a), page, 35)
    box(.clear, page.insetBy(dx: 13, dy: 13), stroke: rgb(0x76553b, 0.54))
    let ctx = NSGraphicsContext.current!.cgContext
    ctx.saveGState()
    ctx.clip(to: page)
    var state: UInt64 = 26
    for _ in 0..<1800 {
        state = 2862933555777941757 &* state &+ 3037000493
        let px = page.minX + page.width*CGFloat(state & 2047)/2047
        let py = page.minY + page.height*CGFloat((state >> 18) & 2047)/2047
        box(rgb(0x57372a, 0.05), rect(px, py, 3.5, 1.0))
    }
    ctx.restoreGState()
}

func label(_ main: String, _ source: String) {
    box(rgb(0x211a16, 0.94), rect(108, 1130, 864, 96))
    type(main, 130, 1140, 31, cream, face: "PingFangSC-Semibold")
    type(source, 130, 1182, 25, sand)
}

func cover(stamped: Bool) {
    paper()
    type("槽点人物", 540, 517, 46, charcoal, face: serif, align: 0.5, kern: 8)
    line(329, 606, 422, rgb(0x965442))
    type("吐槽大会", 540, 663, 143, charcoal, face: serif, align: 0.5)
    type("乾隆专场", 540, 936, 45, charcoal, face: serif, align: 0.5, kern: 12)
    if stamped { stamp("御览", "之宝", at: CGPoint(x: 594, y: 808), size: 460, degrees: -10, paper: true) }
}

func snow() {
    paper()
    type("快雪时晴帖", 540, 460, 76, charcoal, face: serif, align: 0.5)
    line(198, 575, 684, rgb(0xac7e59))
    let columns = ["羲之顿首快雪时", "晴佳想安善未果", "为结力不次王羲", "之顿首山阴张侯"]
    for (column, phrase) in columns.enumerated() {
        for (row, glyph) in phrase.enumerated() {
            type(String(glyph), 745-CGFloat(column)*137, 615+CGFloat(row)*67, 47, charcoal,
                 face: serif, align: 0.5)
        }
    }
    label("二十八字 · 雪后问候", "台北故宫藏唐摹本 · 字数排版示意")
}

func divine() {
    paper()
    type("乾隆题字 · 前副叶一", 540, 495, 46, charcoal, align: 0.5)
    type("神乎技矣", 540, 652, 132, charcoal, face: serif, align: 0.5)
    label("乾隆题在前副叶，书札另在本幅", "台北故宫《快雪时晴帖》 · 题字排版示意")
}

func seals(isFact: Bool) {
    paper()
    type(isFact ? "同一册，两家藏印" : "正门口", 540, 477, 67, charcoal, face: serif, align: 0.5)
    if isFact {
        stamp("御览", "之宝", at: CGPoint(x: 335, y: 772), size: 223, degrees: -6, paper: true)
        stamp("秋壑", "珍玩", at: CGPoint(x: 737, y: 772), size: 223, degrees: 4, paper: true)
        type("乾隆", 335, 929, 42, charcoal, align: 0.5)
        type("贾似道", 737, 929, 42, charcoal, align: 0.5)
    } else {
        stamp("御览", "之宝", at: CGPoint(x: 540, y: 789), size: 335, degrees: -9, paper: true)
    }
    label(isFact ? "“乾隆御览之宝” / “秋壑珍玩”" : "本幅钤“乾隆御览之宝”",
          "台北故宫《快雪时晴帖》 · 印面示意")
}

func lin() {
    paper()
    type("林逋《自书诗》", 540, 460, 69, charcoal, face: serif, align: 0.5)
    for (i, pair) in [("林逋", "自书诗"), ("苏轼", "卷后题诗"), ("乾隆", "用苏轼原韵")].enumerated() {
        let y = 611+CGFloat(i)*149
        line(184, y, 712, rgb(0x916848))
        type(pair.0, 200, y+30, 43, charcoal, face: serif)
        type(pair.1, 874, y+35, 42, rgb(0x803929), align: 1)
    }
    label("林逋原卷与后世题跋", "故宫博物院藏 · 卷后题诗关系示意")
}

func years() {
    paper()
    type("雪后转晴", 540, 511, 96, charcoal, face: serif, align: 0.5)
    line(197, 670, 686, rgb(0xac7e59))
    type("原札 · 雪晴问候友人", 540, 744, 47, charcoal, align: 0.5)
    type("1752 年 · 乾隆记雪后放晴", 540, 858, 42, rgb(0x803929), align: 0.5)
    label("隔了几百年，翻到同样的天气", "台北故宫《快雪时晴帖》 · 后副叶八")
}

func mountain(withSeal: Bool) {
    paper()
    let origin = [CGPoint(x: 134, y: 826), CGPoint(x: 323, y: 618), CGPoint(x: 492, y: 747),
                  CGPoint(x: 636, y: 593), CGPoint(x: 798, y: 695), CGPoint(x: 946, y: 819)]
    let ridge = NSBezierPath()
    ridge.move(to: origin[0])
    for point in origin.dropFirst() { ridge.line(to: point) }
    ridge.close()
    rgb(0x7f8064, 0.35).setFill()
    ridge.fill()
    line(207, 916, 208, rgb(0x77795f, 0.38))
    line(535, 916, 271, rgb(0x77795f, 0.30))
    line(283, 995, 409, rgb(0x77795f, 0.32))
    if withSeal {
        stamp("御览", "之宝", at: CGPoint(x: 618, y: 936), size: 143, degrees: -9, paper: true)
    }
    label("江面留白", "自绘山水示意 · 跨时空剧情演绎")
}

func blank(_ mark: Bool) {
    paint(art["blank"]!, in: field)
    box(rgb(0x311e18, 0.28), field)
    if mark { stamp("给画", "留白", at: CGPoint(x: 558, y: 790), size: 485, degrees: -9, paper: true) }
}

func subtitles(_ cue: Cue) {
    let person = roles[cue.actor]!
    type(person.0, 70, 1319, 43, person.2, face: "PingFangSC-Semibold")
    type(person.1, 72, 1377, 27, faded)
    box(rgb(0x272521), rect(68, 1433, 944, 201), stroke: rgb(0x574538))
    box(person.2, rect(68, 1433, 5, 201))
    // Keep up to 21 CJK characters and two lines within the same mobile-safe box.
    let long = cue.text.map(\.count).max()!
    let size = min(52, 866/CGFloat(long))
    for (index, content) in cue.text.enumerated() {
        let y: CGFloat = cue.text.count == 1 ? 1500 : 1468 + CGFloat(index)*63
        type(content, 540, y, size, cream, face: "PingFangSC-Semibold", align: 0.5)
    }
}

func scene(_ cue: Cue, marked: Bool = false) {
    base(cue.id)
    switch cue.shot {
    case "hook": cover(stamped: true)
    case "snow": snow()
    case "divine": divine()
    case "sealguide": seals(isFact: false)
    case "sealfact": seals(isFact: true)
    case "lin": lin()
    case "years": years()
    case "blank" where cue.id == 13: mountain(withSeal: marked)
    case "blank": blank(false)
    case "last": blank(true)
    default:
        let zoom: CGFloat = [8, 18, 24, 27].contains(cue.id) ? 1.13 : 1
        paint(art[cue.shot]!, in: field, zoom: zoom)
        gradient(.clear, rgb(0x141817, 0.46), rect(64, 1128, 952, 146), 90)
    }
    box(.clear, field, stroke: rule)
    subtitles(cue)
}

func credits(_ index: Int) {
    base(28)
    paper()
    if index == 1 {
        type("馆藏出处", 540, 462, 77, charcoal, face: serif, align: 0.5)
        line(188, 593, 704, rgb(0x9c6947))
        type("《快雪时晴帖》", 540, 686, 61, charcoal, face: serif, align: 0.5)
        type("台北故宫博物院 · 唐摹本", 540, 784, 42, charcoal, align: 0.5)
        type("林逋《自书诗》卷", 540, 914, 61, charcoal, face: serif, align: 0.5)
        type("故宫博物院 · 卷后有苏轼题诗", 540, 1014, 40, charcoal, align: 0.5)
    } else {
        type("封印存档", 540, 463, 61, charcoal, face: serif, align: 0.5)
        stamp("给画", "留白", at: CGPoint(x: 540, y: 781), size: 348, degrees: -9, paper: true)
        type("AI 插画与配音 · 跨时空剧情演绎", 540, 1059, 37, charcoal, align: 0.5)
        type("书画及印面为示意", 540, 1123, 38, charcoal, align: 0.5)
    }
    box(.clear, field, stroke: rule)
}

let timeline = try JSONDecoder().decode([Cue].self, from: Data(contentsOf: work.appendingPathComponent("timeline.json")))
try save("opening") { base(1); cover(stamped: false) }
for cue in timeline {
    try save(String(format: "shot-%02d", cue.id)) { scene(cue) }
    if cue.id == 13 { try save("shot-13-marked") { scene(cue, marked: true) } }
}
for i in 1...2 { try save("credits-\(i)") { credits(i) } }

func impactCaption() {
    box(rgb(0x272521), rect(68, 1433, 944, 201), stroke: rgb(0x574538))
    type("［盖章声］", 540, 1500, 47, cream, align: 0.5)
}

let firstWang = timeline.first { $0.id == 5 }!
try save("wang-first") {
    base(firstWang.id)
    paint(art["wang"]!, in: field)
    box(.clear, field, stroke: rule)
    subtitles(firstWang)
}

try save("opening-hit") { base(1); cover(stamped: true); impactCaption() }
try save("last-hit") { base(28); blank(true); impactCaption() }
