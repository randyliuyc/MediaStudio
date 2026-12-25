import AppKit
import ImageIO

struct Cue: Decodable {
    let id: Int
    let chapter: String
    let mode: String
    let shot: String
    let actor: String
    let text: [String]
    let start: Double
    let end: Double
}

let directory = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let assets = directory.deletingLastPathComponent().appendingPathComponent("assets")
let work = directory.appendingPathComponent("work")
let width = 1080, height = 1920
let field = CGRect(x: 64, y: 342, width: 952, height: 915)

func rgb(_ hex: UInt32, _ alpha: CGFloat = 1) -> NSColor {
    NSColor(srgbRed: CGFloat((hex >> 16) & 255)/255, green: CGFloat((hex >> 8) & 255)/255,
            blue: CGFloat(hex & 255)/255, alpha: alpha)
}

let ink = rgb(0x171b1c)
let deep = rgb(0x101617)
let cream = rgb(0xf8e8ca)
let sand = rgb(0xd2ae7d)
let faded = rgb(0xc5b6a1)
let rule = rgb(0x695542)
let gold = rgb(0xefc579)
let red = rgb(0xac5239)
let peach = rgb(0xf2ad8c)
let mint = rgb(0xb2c7b0)
let navy = rgb(0x363f43)

let chapters: [String: (String, String)] = [
    "hook": ("秦始皇的死因 · 短版", "陛下已崩，谁在答话？"),
    "clue": ("沙丘车队里的怪味", "车队的怪味"),
    "turn": ("沙丘车队里的怪味", "把线索摆回去"),
    "test": ("沙丘车队里的怪味", "丹药疑云"),
    "close": ("秦始皇的死因 · 短版", "最后一声")
]
let roles: [String: (String, String, NSColor)] = [
    "sima": ("司马光", "北宋 · 主持", mint),
    "qin": ("秦始皇", "秦 · 皇帝", peach),
    "li": ("李斯", "秦 · 丞相", rgb(0xb6c7df)),
    "zhao": ("赵高", "秦 · 中车府令", rgb(0xe2bed3)),
]
let modes: [String: (String, NSColor)] = [
    "主持": ("案卷推理", mint),
    "演绎": ("跨时空问答 · 剧情演绎", peach),
    "史载": ("史料记载", gold),
    "字义": ("史料释义", gold),
    "推断": ("根据史载推断", mint),
    "推测": ("后世推测 · 证据不足", peach),
]
let notes: [Int: String] = [
    1: "奏事场景示意 · 对白虚构",
    2: "应允用语为演绎",
    7: "《史记》卷六、卷八十七 · 宦官应允",
    10: "《秦始皇本纪》卷六 · 鲍鱼掩味",
    11: "辞书释义 · 鲍鱼旧义为腌鱼",
    13: "《史记》卷六、卷八十七 · 合谋伪诏",
    16: "《秦始皇本纪》卷六 · 平原津、沙丘平台",
    17: "《李斯列传》卷八十七 · 病甚，赐书未发",
    18: "《史记》卷六、卷八十七 · 死后事",
    22: "《秦始皇本纪》卷六 · 求药、陵墓",
    23: "病程见载 · 病因未详",
]

func box(_ color: NSColor, _ rect: CGRect, radius: CGFloat = 0, stroke: NSColor? = nil) {
    let shape = NSBezierPath(roundedRect: rect, xRadius: radius, yRadius: radius)
    color.setFill()
    shape.fill()
    if let stroke {
        stroke.setStroke()
        shape.lineWidth = 2
        shape.stroke()
    }
}

func gradient(_ first: NSColor, _ second: NSColor, _ rect: CGRect, angle: CGFloat = 90) {
    NSGradient(starting: first, ending: second)!.draw(in: rect, angle: angle)
}

func type(_ value: String, _ x: CGFloat, _ y: CGFloat, _ size: CGFloat, _ color: NSColor,
          face: String = "PingFangSC-Medium", align: CGFloat = 0, kern: CGFloat = 0) {
    let font = NSFont(name: face, size: size) ?? NSFont.systemFont(ofSize: size, weight: .medium)
    let attributed = NSAttributedString(string: value,
        attributes: [.font: font, .foregroundColor: color, .kern: kern])
    attributed.draw(at: CGPoint(x: x - attributed.size().width*align, y: y))
}

func segment(_ from: CGPoint, _ to: CGPoint, _ color: NSColor, _ width: CGFloat = 2,
             dash: [CGFloat] = []) {
    let path = NSBezierPath()
    path.move(to: from)
    path.line(to: to)
    path.lineWidth = width
    if !dash.isEmpty { path.setLineDash(dash, count: dash.count, phase: 0) }
    color.setStroke()
    path.stroke()
}

func dot(_ at: CGPoint, _ r: CGFloat, _ color: NSColor) {
    color.setFill()
    NSBezierPath(ovalIn: CGRect(x: at.x-r, y: at.y-r, width: 2*r, height: 2*r)).fill()
}

func save(_ name: String, _ draw: () -> Void) throws {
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

func contactSheet(_ file: String, _ keys: [String]) -> [String: CGImage] {
    let source = CGImageSourceCreateWithURL(assets.appendingPathComponent(file) as CFURL, nil)!
    let atlas = CGImageSourceCreateImageAtIndex(source, 0, nil)!
    let w = atlas.width / 3
    let h = atlas.height / 2
    return Dictionary(uniqueKeysWithValues: keys.enumerated().map { i, key in
        let inset = 12
        let rect = CGRect(x: i%3*w+inset, y: i/3*h+inset, width: w-inset*2, height: h-inset*2)
        return (key, atlas.cropping(to: rect)!)
    })
}

func paint(_ image: CGImage, in rect: CGRect, zoom: CGFloat = 1, bias: CGFloat = 0.43) {
    NSGraphicsContext.saveGraphicsState()
    NSBezierPath(rect: rect).addClip()
    let iw = CGFloat(image.width), ih = CGFloat(image.height)
    let scale = max(rect.width/iw, rect.height/ih) * zoom
    let target = CGRect(x: rect.midX - iw*scale/2, y: rect.minY - (ih*scale-rect.height)*bias,
                        width: iw*scale, height: ih*scale)
    NSGraphicsContext.current?.imageInterpolation = .high
    NSImage(cgImage: image, size: NSSize(width: image.width, height: image.height))
        .draw(in: target, from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
    NSGraphicsContext.restoreGraphicsState()
}

let art = contactSheet("cast.png", ["wide", "sima", "qin", "li", "zhao", "reaction"])
    .merging(contactSheet("props.png", ["fish", "ford", "palace", "slips", "carriage", "medicine"])) { a, _ in a }
let cues = try JSONDecoder().decode([Cue].self, from: Data(contentsOf: work.appendingPathComponent("timeline.json")))

func background() {
    gradient(ink, deep, CGRect(x: 0, y: 0, width: width, height: height))
    box(rule, CGRect(x: 42, y: 59, width: 2, height: 1740))
    box(rule, CGRect(x: 1036, y: 59, width: 2, height: 1740))
}

func masthead(_ chapter: String, _ mode: (String, NSColor)) {
    box(red, CGRect(x: 64, y: 79, width: 62, height: 62), radius: 7)
    type("祖", 95, 84, 34, cream, face: "SongtiSC-Bold", align: 0.5)
    type("老祖宗抖起来", 148, 87, 39, cream, face: "PingFangSC-Semibold", kern: 2)
    type("EP 03", 1016, 95, 29, sand, face: "Menlo-Regular", align: 1, kern: 2)
    box(rule, CGRect(x: 64, y: 162, width: 952, height: 2))
    type(chapter, 64, 187, chapter.count > 9 ? 66 : 72, cream, face: "SongtiSC-Bold")
    type(mode.0, 82, 279, 31, mode.1, face: "PingFangSC-Semibold", kern: 2)
    box(mode.1, CGRect(x: 64, y: 289, width: 5, height: 27))
}

func footer(_ chapter: String, progress: Double) {
    box(rule, CGRect(x: 64, y: 1712, width: 952, height: 2))
    box(sand, CGRect(x: 64, y: 1712, width: 952*progress, height: 4))
    type(chapter, 64, 1752, 29, sand, kern: 2)
    type("AI 插画与配音", 1016, 1754, 27, faded, align: 1, kern: 2)
}

func board(_ rect: CGRect = field) {
    gradient(rgb(0x372d25), rgb(0x282a27), rect)
    for index in 0..<12 {
        let y = rect.minY + 34 + CGFloat(index) * 74
        if y < rect.maxY {
            segment(CGPoint(x: rect.minX, y: y), CGPoint(x: rect.maxX, y: y), rgb(0x917451, 0.13), 1)
        }
    }
}

func plaque(_ title: String, _ summary: String, _ y: CGFloat, _ accent: NSColor) {
    box(rgb(0x1e2424, 0.90), CGRect(x: 124, y: y, width: 832, height: 138), radius: 9,
        stroke: rgb(0xb28c5f, 0.42))
    box(accent, CGRect(x: 145, y: y+21, width: 5, height: 95))
    type(title, 173, y+20, 44, accent, face: "SongtiSC-Bold")
    type(summary, 174, y+78, 32, cream)
}

func route(_ active: Int) {
    paint(art["ford"]!, in: field)
    box(rgb(0x191f1c, 0.84), field)
    type("末次巡游 · 路线示意", 110, 395, 49, cream, face: "SongtiSC-Bold", kern: 1)
    type("按记载顺序标出关键地点", 112, 465, 30, sand, kern: 1)
    let locations: [(String, String, CGPoint, CGFloat)] = [
        ("平原津", "途中患病", CGPoint(x: 804, y: 765), 18),
        ("沙丘平台", "病重、去世", CGPoint(x: 681, y: 891), 18),
        ("井陉", "经此西行", CGPoint(x: 579, y: 696), -124),
        ("九原", "车队北抵", CGPoint(x: 370, y: 592), -60),
        ("咸阳", "发丧、即位", CGPoint(x: 245, y: 1027), 22)
    ]
    for i in 1..<locations.count {
        segment(locations[i-1].2, locations[i].2, i <= active ? gold : rule, 5, dash: [12, 8])
    }
    for (i, (name, clue, point, dy)) in locations.enumerated() {
        let accent = i == active ? gold : i < active ? faded : rgb(0x9c9a8b)
        if i == active { dot(point, 23, rgb(0xefc579, 0.27)) }
        dot(point, i == active ? 10 : 7, accent)
        let x = i == 4 ? point.x+22 : point.x
        type(name, x, point.y+dy, i == active ? 42 : 33, accent, face: "PingFangSC-Semibold", align: 0.5)
        type(clue, x, point.y+dy+56, 24, accent, align: 0.5)
    }
    type("节点与连线为示意  ·  非精确古地理复原", 112, 1182, 25, faded)
}

func evidence(_ split: Bool) {
    board()
    type(split ? "两道题，分开问" : "把证据放回时间线上", 112, 399, 52, cream, face: "SongtiSC-Bold")
    let xs = [109, 574]
    for (index, title) in ["死亡之前", "死亡之后"].enumerated() {
        let x = CGFloat(xs[index])
        let accent = index == 0 ? mint : peach
        box(rgb(0x182223), CGRect(x: x, y: 531, width: 396, height: 437), radius: 8,
            stroke: rgb(0x8b7558))
        type(title, x+29, 552, 40, accent, face: "PingFangSC-Semibold")
        box(rule, CGRect(x: x+30, y: 625, width: 330, height: 2))
        let lines = index == 0 ? ["平原津患病", "沙丘病重", "扶苏书未发"] : ["秘不发丧", "伪造诏书", "鲍鱼掩味"]
        for (j, line) in lines.enumerated() {
            dot(CGPoint(x: x+39, y: CGFloat(687 + j*85)), 4, accent)
            type(line, x+62, CGFloat(662 + j*85), 37, cream)
        }
    }
    segment(CGPoint(x: 539, y: 505), CGPoint(x: 539, y: 991), peach, 4, dash: [8, 7])
    type("沙丘去世", 539, 1007, 34, peach, align: 0.5, kern: 3)
    type(split ? "死后瞒报的证据，能证明死前下手吗？" : "先分清事件发生在界线哪边", 540, 1110, 39, gold,
         face: "SongtiSC-Bold", align: 0.5)
}

func drawArt(_ cue: Cue) {
    let close = [6, 9, 11, 14, 20, 22, 24].contains(cue.id)
    let lookup = ["seal":"slips", "docket":"slips", "illness":"ford", "motive":"carriage"]
    if cue.shot.hasPrefix("route") {
        let active = [1:0, 2:1, 3:1, 4:3, 5:4][Int(cue.shot.suffix(1))!]!
        route(active)
    } else if cue.shot == "timeline" || cue.shot == "split" {
        evidence(cue.shot == "split")
    } else if cue.shot == "petition" || cue.shot == "curtain" || cue.shot == "suspect" {
        let petition = cue.shot == "petition"
        paint(art["carriage"]!, in: field, zoom: petition ? 1.18 : 1.55, bias: 0.38)
        let shadow = rgb(0x111719, cue.shot == "suspect" ? 0.76 : 0.30)
        box(shadow, field)
        if cue.shot == "suspect" {
            type("“准。”", 540, 551, 132, cream, face: "SongtiSC-Bold", align: 0.5)
            type("谁在替皇帝答话？", 540, 829, 55, gold, align: 0.5)
        } else {
            type(petition ? "车帘外" : "车帘内", 116, 1092, 63, cream, face: "SongtiSC-Bold", kern: 4)
        }
    } else if cue.shot == "verdict" {
        paint(art["slips"]!, in: field)
        box(rgb(0x182021, 0.86), field)
        type("沙丘案卷", 540, 436, 53, sand, face: "SongtiSC-Bold", align: 0.5, kern: 9)
        type("确切死因", 540, 610, 108, cream, face: "SongtiSC-Bold", align: 0.5)
        type("仍然不明", 540, 784, 111, peach, face: "SongtiSC-Bold", align: 0.5, kern: 7)
        type("可确认：出巡病重，死于沙丘", 540, 1060, 37, sand, align: 0.5)
    } else {
        let imageKey = lookup[cue.shot] ?? cue.shot
        paint(art[imageKey]!, in: field, zoom: close ? 1.14 : 1.00)
        let cards: [Int: (String, String, NSColor)] = [
            7: ("奏事照常", "宦官从车内应允", gold),
            10: ("鲍鱼掩味", "车里发臭后才装上咸鱼", gold),
            11: ("鲍鱼的古义", "腌鱼，气味腥臭", gold),
            13: ("新诏立胡亥", "《史记》记载三人合谋伪诏", peach),
            15: ("一篓咸鱼，一道新诏", "先看证据出现在哪个时候", peach),
            17: ("给扶苏的信", "生前封好，尚未送出", gold),
            22: ("丹药猜想", "求药与陵墓水银均无法证明服药", gold),
            23: ("病重经过见于史书", "具体病名和病因未详", mint),
        ]
        if let (title, summary, accent) = cards[cue.id] { plaque(title, summary, 1057, accent) }
    }
    box(sand, CGRect(x: 64, y: 341, width: 952, height: 2))
    box(sand, CGRect(x: 64, y: 1257, width: 952, height: 2))
}

for cue in cues {
    try save(String(format: "shot-%02d", cue.id)) {
        background()
        let chapter = chapters[cue.chapter]!
        masthead(chapter.1, modes[cue.mode]!)
        drawArt(cue)
        let (speaker, identity, accent) = roles[cue.actor]!
        let name = cue.id == 1 ? "车外奏事" : cue.id == 2 ? "帘内答话" : speaker
        let role = cue.id <= 2 ? "剧情演绎" : identity
        type(name, 64, 1302, 42, accent, face: "SongtiSC-Bold", kern: 3)
        type(role, 64, 1363, 24, faded, kern: 1)
        if let note = notes[cue.id] {
            type(note, 1016, 1362, 27, sand, align: 1)
        }
        box(rgb(0x252622), CGRect(x: 64, y: 1418, width: 952, height: 223), radius: 10)
        box(accent, CGRect(x: 64, y: 1439, width: 4, height: 179))
        let subtitleSize: CGFloat = (cue.text.map(\.count).max() ?? 0) > 17 ? 47 : 52
        for (index, line) in cue.text.enumerated() {
            type(line, 540, cue.text.count == 1 ? 1491 : CGFloat(1455 + 76*index), subtitleSize, cream,
                 face: "PingFangSC-Semibold", align: 0.5)
        }
        footer(chapter.0, progress: cue.end / cues.last!.end)
    }
}

func credit(_ index: Int, _ title: String, _ sections: [(String, [String])], _ illustration: String) throws {
    try save("credits-\(index)") {
        background()
        masthead(title, ("史料核查与制作", gold))
        let banner = CGRect(x: 64, y: 342, width: 952, height: 282)
        paint(art[illustration]!, in: banner)
        gradient(rgb(0x171b1c), rgb(0x171b1c, 0.1), banner)
        for (i, section) in sections.enumerated() {
            let y = 667 + CGFloat(i)*314
            box(rule, CGRect(x: 64, y: y-18, width: 952, height: 2))
            type(section.0, 67, y+12, 45, gold, face: "SongtiSC-Bold")
            for (j, line) in section.1.enumerated() {
                type(line, 69, y+81+CGFloat(j)*56, 34, cream)
            }
        }
        footer("秦始皇怎么死的？", progress: 1)
    }
}

try credit(1, "沙丘案 · 史料", [
    ("《史记·秦始皇本纪》卷六",
     ["平原津患病、沙丘去世、载鲍鱼掩臭。"]),
    ("《史记·李斯列传》卷八十七",
     ["沙丘病甚、秘丧、车中应允、合谋伪诏。"]),
    ("鲍鱼 · 古义",
     ["腌鱼。释义与原文链接见随片说明。"]),
], "slips")

try credit(2, "沙丘案 · 制作", [
    ("剧情演绎",
     ["“臣有本奏”“准”与跨时空对白均为虚构。"]),
    ("AI 制作",
     ["静态插画 · 百炼 Token Plan 角色配音。"]),
    ("确切死因未知",
     ["制作、史料与验证记录见随片说明。"]),
], "carriage")
