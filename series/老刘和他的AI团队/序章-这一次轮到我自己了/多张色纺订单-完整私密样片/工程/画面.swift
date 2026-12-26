import CoreGraphics
import CoreText
import Foundation
import ImageIO

// 构图在 1280×720 空间内完成，输出按等比缩放到 1920×1080。
struct Timeline: Decodable {
    let fps: Int
    let frames: Int
    let cues: [Cue]
    let shots: [Shot]
}
struct Cue: Decodable {
    let start: CGFloat
    let end: CGFloat
    let text: [String]
    let burn: Bool
}
struct Shot: Decodable {
    let start: Int
    let end: Int
    let kind: String
    let section: Int
    let beat: CGFloat?
    let inscription: [String]?
}

let args = CommandLine.arguments
let timeline = try JSONDecoder().decode(Timeline.self, from: Data(contentsOf: URL(fileURLWithPath: args[1])))
let assets = URL(fileURLWithPath: args[2], isDirectory: true)
let archive = URL(fileURLWithPath: args[3], isDirectory: true)
let width = 1920
let height = 1080
let space = CGColorSpace(name: CGColorSpace.sRGB)!
let flags = CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
let canvas = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                       bytesPerRow: width * 4, space: space, bitmapInfo: flags)!
canvas.translateBy(x: 0, y: CGFloat(height))
canvas.scaleBy(x: 1.5, y: -1.5)
canvas.interpolationQuality = .low
canvas.setLineCap(.round)
canvas.setLineJoin(.round)

func color(_ r: Int, _ g: Int, _ b: Int, _ a: CGFloat = 1) -> CGColor {
    CGColor(srgbRed: CGFloat(r)/255, green: CGFloat(g)/255, blue: CGFloat(b)/255, alpha: a)
}
func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x, y: y) }
func rect(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) -> CGRect {
    CGRect(x: x, y: y, width: w, height: h)
}
func fade(_ color: CGColor, _ a: CGFloat) -> CGColor { color.copy(alpha: bound(a))! }
func bound(_ value: CGFloat) -> CGFloat { min(1, max(0, value)) }
func ease(_ value: CGFloat) -> CGFloat {
    let p = bound(value)
    return p * p * (3 - 2 * p)
}
func appear(_ time: CGFloat, _ at: CGFloat = 0, _ span: CGFloat = 0.42) -> CGFloat {
    ease((time - at) / span)
}

let ink = color(17, 25, 30)
let charcoal = color(25, 36, 40)
let slate = color(44, 63, 69)
let paper = color(241, 231, 208)
let white = color(250, 247, 238)
let mist = color(185, 198, 192)
let brass = color(227, 177, 118)
let blue = color(51, 104, 152)
let burgundy = color(125, 55, 65)
let orderKeys = ["甲", "乙", "丙", "丁"]
let orderInk = [color(119, 153, 137), color(203, 149, 97), color(147, 166, 202), color(201, 145, 154)]
let titles = "STSongti-SC-Bold"
let medium = "PingFangSC-Medium"
let strong = "PingFangSC-Semibold"

func box(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat,
         _ color: CGColor, _ radius: CGFloat = 0) {
    canvas.setFillColor(color)
    let section = rect(x, y, w, h)
    if radius == 0 {
        canvas.fill(section)
    } else {
        canvas.addPath(CGPath(roundedRect: section, cornerWidth: radius, cornerHeight: radius, transform: nil))
        canvas.fillPath()
    }
}
func ellipse(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ color: CGColor) {
    canvas.setFillColor(color)
    canvas.fillEllipse(in: rect(x, y, w, h))
}
func stroke(_ nodes: [CGPoint], _ color: CGColor, _ weight: CGFloat = 2) {
    canvas.setStrokeColor(color)
    canvas.setLineWidth(weight)
    canvas.beginPath()
    canvas.addLines(between: nodes)
    canvas.strokePath()
}
func rule(_ x1: CGFloat, _ y1: CGFloat, _ x2: CGFloat, _ y2: CGFloat, _ color: CGColor,
          _ weight: CGFloat = 2) {
    stroke([point(x1, y1), point(x2, y2)], color, weight)
}
func arrow(_ x1: CGFloat, _ y1: CGFloat, _ x2: CGFloat, _ y2: CGFloat,
           _ color: CGColor, _ weight: CGFloat = 2.4) {
    rule(x1, y1, x2, y2, color, weight)
    let angle = atan2(y2 - y1, x2 - x1)
    let length: CGFloat = 10
    stroke([point(x2 - length*cos(angle-0.49), y2 - length*sin(angle-0.49)), point(x2,y2),
            point(x2 - length*cos(angle+0.49), y2 - length*sin(angle+0.49))], color, weight)
}
func grad(_ first: CGPoint, _ last: CGPoint, _ colors: [CGColor], _ stops: [CGFloat]) {
    let gradient = CGGradient(colorsSpace: space, colors: colors as CFArray, locations: stops)!
    canvas.drawLinearGradient(gradient, start: first, end: last,
                              options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
}
func layer(_ opacity: CGFloat, dx: CGFloat = 0, dy: CGFloat = 0, _ draw: () -> Void) {
    guard opacity > 0 else { return }
    canvas.saveGState()
    canvas.setAlpha(bound(opacity))
    canvas.translateBy(x: dx, y: dy)
    draw()
    canvas.restoreGState()
}

var typeCache: [String: (CTLine, CGFloat)] = [:]
func lettering(_ words: String, _ size: CGFloat, _ shade: CGColor, _ font: String) -> (CTLine, CGFloat) {
    let key = "\(font):\(size):\(shade):\(words)"
    if let cached = typeCache[key] { return cached }
    let attributes = [kCTFontAttributeName: CTFontCreateWithName(font as CFString, size, nil),
                      kCTForegroundColorAttributeName: shade] as CFDictionary
    let type = CTLineCreateWithAttributedString(CFAttributedStringCreate(nil, words as CFString, attributes))
    let result = (type, CGFloat(CTLineGetTypographicBounds(type, nil, nil, nil)))
    typeCache[key] = result
    return result
}
func text(_ words: String, _ x: CGFloat, _ y: CGFloat, _ size: CGFloat,
          _ shade: CGColor = white, _ font: String = medium, center: Bool = false) {
    let (glyphs, measured) = lettering(words, size, shade, font)
    canvas.saveGState()
    canvas.textMatrix = CGAffineTransform(scaleX: 1, y: -1)
    canvas.textPosition = point(center ? x - measured/2 : x, y)
    CTLineDraw(glyphs, canvas)
    canvas.restoreGState()
}
func badge(_ words: String, left: Bool = false) {
    let w = lettering(words, 23, white, strong).1 + 34
    let x: CGFloat = left ? 58 : 1222 - w
    box(x, 42, w, 38, fade(ink, 0.87), 3)
    box(x, 42, 3, 38, brass)
    text(words, x + 17, 68, 23, white, strong)
}
func title(_ words: String, _ subtitle: String? = nil) {
    text(words, 77, 154, 51, white, titles)
    if let subtitle { text(subtitle, 80, 200, 27, mist) }
}
func note(_ words: String) {
    rule(80, 557, 1200, 557, fade(mist, 0.26), 1)
    text(words, 81, 596, 25, mist)
}

var images: [String: CGImage] = [:]
func image(_ id: String) -> CGImage {
    let name = id == "mill-lit" ? "yarn-hands:3" : id
    if let cached = images[name] { return cached }
    let components = name.split(separator: ":")
    let base = String(components[0])
    let fresh = base == "blue-tote" || base == "yarn-hands"
    let path = (fresh ? assets : archive).appendingPathComponent(base + ".png")
    guard let source = CGImageSourceCreateWithURL(path as CFURL, nil),
          let full = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        fatalError("缺少素材 \(path.path)")
    }
    let result: CGImage
    if components.count > 1, let tile = Int(components[1]) {
        let halfW = full.width / 2
        let halfH = full.height / 2
        let rim = fresh ? 4 : 11
        let clip = CGRect(x: tile % 2 * halfW + rim, y: tile / 2 * halfH + rim,
                          width: halfW - 2 * rim, height: halfH - 2 * rim)
        result = full.cropping(to: clip)!
    } else {
        result = full
    }
    images[name] = result
    return result
}
func photo(_ id: String, _ progress: CGFloat, _ crop: CGFloat = 0, _ travel: CGFloat = 1) {
    let still = image(id)
    let aspect = CGFloat(still.width) / CGFloat(still.height)
    let zoom = 1.028 + 0.073 * ease(progress) + crop
    let w = max(1280, 720 * aspect) * zoom
    let h = w / aspect
    let left = (1280 - w) * (0.50 + travel * (0.14 - 0.23 * ease(progress)))
    let top = (720 - h) * (0.51 + 0.13 * ease(progress))
    canvas.saveGState()
    canvas.translateBy(x: left, y: top + h)
    canvas.scaleBy(x: 1, y: -1)
    canvas.draw(still, in: rect(0, 0, w, h))
    canvas.restoreGState()
}
func scene(_ id: String, _ progress: CGFloat, crop: CGFloat = 0, travel: CGFloat = 1) {
    photo(id, progress, crop, travel)
    grad(point(0, 542), point(0, 720), [fade(ink, 0), fade(ink, 0.48)], [0, 1])
}
func field(_ image: String, _ p: CGFloat, _ mark: String) {
    photo(image, p, 0.12)
    box(0, 0, 1280, 720, fade(ink, 0.88))
    grad(point(0, 0), point(1280, 720), [fade(ink,0.65), fade(slate,0.11)], [0, 1])
    badge(mark)
}
func enter(_ time: CGFloat, _ at: CGFloat, _ element: () -> Void) {
    let shown = appear(time, at)
    layer(shown, dy: 10 * (1-shown), element)
}
func smallKey(_ i: Int, _ x: CGFloat, _ y: CGFloat, _ size: CGFloat = 39) {
    box(x, y, size, size, orderInk[i], 4)
    text(orderKeys[i], x+size/2, y+size*0.74, size*0.66, ink, strong, center: true)
}
func orderCard(_ i: Int, _ x: CGFloat, _ y: CGFloat, enlarged: Bool = false) {
    let group = ["第 1 档", "第 2 档", "第 3 档", "第 3 档"][i]
    let width: CGFloat = enlarged ? 220 : 250
    box(x+3, y+8, width, 200, fade(ink,0.72), 5)
    box(x, y, width, 200, paper, 5)
    smallKey(i, x+18, y+18, 42)
    text("示意订单", x+72, y+47, 21, charcoal)
    rule(x+18, y+77, x+width-18, y+77, fade(charcoal, 0.38), 1)
    text(group + "纱支", x+18, y+116, 29, ink, strong)
    let thickness: CGFloat = [8, 6, 4, 4][i]
    for turn in 0..<4 {
        rule(x+23, y+139+CGFloat(turn)*5, x+width-21, y+139+CGFloat(turn)*5,
             fade(burgundy, 0.74), thickness)
    }
    if i >= 2 { text("外箱标签  "+orderKeys[i], x+18, y+186, 23, charcoal, strong) }
}
func spool(_ x: CGFloat, _ y: CGFloat, _ light: CGFloat = 1) {
    box(x-9, y-13, 18, 29, fade(burgundy, light), 5)
    ellipse(x-11, y-16, 22, 9, fade(paper, light))
    ellipse(x-4, y-14, 8, 4, fade(ink, light))
    for r in [CGFloat(-1), 4, 9] { rule(x-7, y+r, x+7, y+r, fade(brass, 0.50*light), 1) }
}
func cartBox(_ x: CGFloat, _ y: CGFloat, _ width: CGFloat = 102) {
    let scale = width / 102
    canvas.saveGState()
    canvas.translateBy(x: x, y: y)
    canvas.scaleBy(x: scale, y: scale)
    ellipse(-59, 29, 118, 15, fade(ink,0.54))
    box(-49, -31, 98, 59, blue, 8)
    box(-49, -28, 98, 16, color(89, 144, 184), 6)
    box(-42, -24, 84, 8, color(33, 65, 102), 4)
    for x in [-34, -17, 0, 17, 34] {
        box(CGFloat(x)-2, -10, 4, 29, color(88, 129, 168), 2)
    }
    box(-45, 20, 90, 8, color(34, 70, 111), 4)
    canvas.restoreGState()
}
func toolBlock(_ headline: String, _ caption: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat,
               accent: CGColor = brass) {
    box(x, y, w, 103, color(43, 58, 61), 7)
    box(x, y+18, 4, 66, accent, 2)
    text(headline, x+22, y+43, 29, white, strong)
    text(caption, x+22, y+80, 23, mist)
}
func routePaper(_ p: CGFloat, _ t: CGFloat, checks: Bool, reflection: Bool) {
    scene("notebook", p, crop: 0.07, travel: -1)
    grad(point(642,0), point(1180,0), [fade(ink,0), fade(ink,0.82)], [0,1])
    badge("AI 画面与纸面示意")
    box(575, 190, 606, 344, fade(ink,0.86), 10)
    if checks {
        layer(appear(t,0.22)) {
            text("谁来做", 669, 312, 49, mist, titles)
            rule(673, 333, 1090, 333, fade(mist,0.28))
        }
        layer(appear(t, t > 6 ? 0 : 0.95)) {
            text("谁来验", 669, 439, 57, brass, titles)
            rule(673, 461, 1090, 461, brass, 2.8)
        }
    } else {
        text("供应商", 670, 320, 27)
        text("仓库", 1041, 320, 27)
        let lineEnd = 707 + 360 * appear(t,0.25,1.1)
        arrow(705, 382, lineEnd, 382, brass, 3)
        ellipse(lineEnd-5, 377, 10, 10, brass)
        if reflection {
            text("谁来验", 767, 478, 37, brass, titles)
        }
    }
}
func stages(_ time: CGFloat, _ p: CGFloat, distributing: Bool) {
    field("yarn-hands:3", p, "色纺流程示意")
    if !distributing {
        title("哪些工序可以共用？", "同色订单先核对前纺条件")
        for i in 0..<4 { smallKey(i, 83+CGFloat(i)*51, 232) }
        text("配方、原料及批次约束、工艺、粗纱规格、交期与机台", 306, 262, 27)
        let steps = ["拌棉", "梳棉", "并条", "等工序", "粗纱"]
        for (i, step) in steps.enumerated() {
            let x = 80 + CGFloat(i) * 230
            enter(time, 0.40+CGFloat(i)*0.61) {
                box(x, 350, 198, 114, i == 4 ? burgundy : slate, 6)
                text(step, x+99, 422, 39, white, strong, center: true)
                if i > 0 { arrow(x-29, 408, x-6, 408, brass) }
            }
        }
        note("条件相容时合排　　小快轻准 · 小步快跑")
        return
    }
    title("按细纱任务分配粗纱卷装")
    toolBlock("共用至粗纱", "保留各单来源标记", 80, 255, 300, accent: orderInk[0])
    for i in 0..<4 { smallKey(i, 97+CGFloat(i)*57, 391) }
    for j in 0..<3 {
        let y = 255 + CGFloat(j)*102
        let visible = appear(time, 0.36+CGFloat(j)*0.42)
        let travel = appear(time, 0.55+CGFloat(j)*0.52, 0.86)
        layer(visible) {
            box(704, y-28, 278, 61, slate, 5)
            text("第 \(j+1) 档细纱任务", 725, y+12, 27, white, strong)
            let startY = 255 + CGFloat(j)*102
            arrow(476, startY, 691, y, fade(mist,0.67))
            spool(475+travel*165, startY)
            let list = j == 2 ? [2,3] : [j]
            for (k,i) in list.enumerated() { smallKey(i, 1002+CGFloat(k)*46, y-18, 37) }
        }
    }
    note("丙、丁的成纱和筒装规格一致，到外箱标签处再分")
}
func workPlan(_ variant: String, _ p: CGFloat, _ t: CGFloat) {
    field("desk", p, variant == "trace" ? "产品设计示意 · 待验证" : "排产关系示意")
    if variant == "plan" {
        title("一叠单据，一份前纺计划")
        for i in 0..<4 {
            enter(t, CGFloat(i)*0.25) {
                smallKey(i, 98, 246+CGFloat(i)*66)
                rule(165, 266+CGFloat(i)*66, 497, 266+CGFloat(i)*66, fade(mist,0.51), 2)
                let yy = 266+CGFloat(i)*66
                box(505, yy-11, CGFloat(105+i*25), 22, orderInk[i], 3)
            }
        }
        enter(t,0.88) {
            stroke([point(715,248), point(753,248), point(753,475), point(715,475)], brass)
            arrow(753,362,821,362,brass,3)
            toolBlock("汇总前纺需求", "逐单保留来源", 835, 311, 346)
        }
        return
    }
    title("完工数量怎么逐单核对？")
    let items = [("生产来源", "记录各单需求"), ("生产任务", "标明工序共用和分流"), ("生产排程", "安排机台与时段")]
    for (i, item) in items.enumerated() {
        let x = 80+CGFloat(i)*378
        enter(t, CGFloat(i)*0.52) {
            toolBlock(item.0,item.1,x,261,327)
            for id in 0..<4 { smallKey(id,x+21+CGFloat(id)*62,391) }
            if i > 0 { arrow(x-43, 313, x-7, 313, brass) }
        }
    }
    note("待核对　各单投入、完工量与回写")
}
func domains(_ p: CGFloat, _ t: CGFloat, _ length: CGFloat) {
    field("desk-night", p, "产品设计示意 · 待验证")
    title("可拆卸的扩展域")
    let move = ease((p - 0.23) / 0.20)
    let pullOut = ease((p - 0.69) / 0.16)
    toolBlock("已有 ERP", "保留现有系统", 82, 281, 255, accent: orderInk[2])
    box(490, 430, 690, 80, slate, 8)
    text("共用基础框架", 833, 481, 38, white, strong, center: true)
    let planningX = 511 - 72 * move
    let planningY = 290 - 76 * move
    toolBlock("排产", "可先选用", planningX, planningY, 278)
    rule(planningX+138,planningY+111,planningX+138,423,fade(brass, 1-move*0.72), 2.5)
    toolBlock("质量管理", "有需要再选用", 858+24*pullOut, 290-27*pullOut, 267,
              accent: orderInk[0])
    if p > 0.42 {
        layer(appear(t, length*0.42)) {
            text("先选一块", 454, 364, 28, brass)
        }
    }
    note("独立部署及与已有 ERP 对接待验证")
}
func warehouseLane(_ p: CGFloat, _ t: CGFloat, _ length: CGFloat, _ beat: CGFloat) {
    if t < 0.37 {
        let travel = ease(t/0.37)
        scene("blue-tote:3", 1, crop: 0.015)
        box(0, 0, 1280, 720, fade(ink, 0.71*travel))
        layer(travel) {
            canvas.saveGState()
            canvas.translateBy(x: 626, y: 354)
            canvas.rotate(by: -0.42)
            let w = 590 - 116 * travel
            let h = 392 - 92 * travel
            box(-w/2,-h/2,w,h,color(66,120,171),26)
            box(-w/2+18,-h/2+18,w-36,h-36,color(32,65,103),17)
            box(-w/2+62,-h/2+54,w-124,h-108,color(42,79,116),15)
            canvas.restoreGState()
        }
        badge("AI 画面 · 流程示意")
        return
    }
    field("warehouse", p, "采购流程示意")
    let returning = t >= beat
    let left: CGFloat = 240
    let right: CGFloat = 1040
    let ship = ease((t - 0.60) / max(0.50, beat - 1.05))
    let back = ease((t - beat - 0.60) / max(0.50, length - beat - 0.95))
    let pos = left + (right-left)*(returning ? 1-back : ship)
    title(returning ? "采购退货" : "采购收货")
    toolBlock("供应商", "左侧", 83, 214, 277, accent: orderInk[0])
    toolBlock("仓库", "右侧", 923, 214, 277, accent: orderInk[2])
    let y: CGFloat = 462
    arrow(returning ? right : left, y, returning ? left : right, y, brass, 3)
    ellipse(left-5, y-5, 10, 10, brass)
    ellipse(right-5, y-5, 10, 10, brass)
    cartBox(pos, y - 46, 123)
}
func sourceCode(_ mode: String,_ p: CGFloat, _ t: CGFloat) {
    field("old-office:2", p, mode == "documents" ? "采购单据示意" : "代码实现示意")
    title(mode == "documents" ? "两张单据，方向相反" : mode == "copies" ? "复制一份，再改一改" : "同一条规则，要改几处？")
    let copied = mode == "documents" ? 1 : appear(t,0.65,1.35)
    for i in 0..<2 {
        let x: CGFloat = i == 0 ? 82 : 671
        let span: CGFloat = 527
        layer(i == 0 ? 1 : copied, dx: i == 0 ? 0 : -152*(1-copied)) {
            box(x, 224, span, 301, fade(slate,0.88), 8)
            text(i == 0 ? "采购收货" : "采购退货", x+23, 273, 33, white, strong)
            text("供应商", x+23, 330, 24, mist)
            text("仓库", x+452, 330, 24, mist)
            arrow(x+(i == 0 ? 128 : 423),322,x+(i == 0 ? 423 : 128),322,brass)
            if mode == "documents" {
                rule(x+22,354,x+span-22,354,fade(mist,0.58))
                text("单据类型", x+23, 400, 26)
                text(i == 0 ? "采购收货单" : "采购退货单", x+222, 400, 26, brass)
                rule(x+22,423,x+span-22,423,fade(mist,0.23))
                return
            }
            for row in 0..<3 {
                let y = 352+CGFloat(row)*51
                let highlight = mode == "rules" && row == 1
                let paint = highlight ? (t > 0.8 ? brass : mist) :
                                       i == 1 && row == 2 ? orderInk[2] : mist
                box(x+23, y, 481, 39, fade(paint,highlight ? 0.27 : 0.10), 3)
                text(["通用校验", "同一业务规则", "单据方向规则"][row], x+36, y+28, 23, paint)
            }
        }
    }
    if mode == "rules" { note("假设修改同一条规则，收货和退货都要检查") }
}
func building(_ kind: String, _ p: CGFloat, _ t: CGFloat) {
    field("old-office:1", p, kind == "tools" ? "工具用途示意" : "工地比喻 · 情境示意")
    title(kind == "tools" ? "工具逐项加上来" : "同时在做，怎么接得起来？")
    let labels = [("生成代码","功能实现"), ("盘查","项目总监"), ("收尾检查","交付前核对")]
    let cols = [orderInk[2], orderInk[0], orderInk[1]]
    for i in 0..<3 {
        let done = appear(t,kind == "tools" ? CGFloat(i)*0.92 : CGFloat(i)*0.23)
        let x = 82 + CGFloat(i)*377
        layer(done) {
            toolBlock(labels[i].0, labels[i].1, x, 230+CGFloat(i)*9, 340, accent: cols[i])
            if kind == "worksite" {
                let yy = 352+CGFloat(i)*9
                let path = [point(x+86,yy), point(x+86,439-CGFloat(i)*16),
                            point(1127-CGFloat(i)*331,439-CGFloat(i)*16),
                            point(1127-CGFloat(i)*331,527)]
                stroke(path, fade(cols[i], 0.71), 3)
                let run = ease(p)
                ellipse(x+81, yy+run*62-4, 10, 10, cols[i])
            }
        }
    }
}
func followThrough(_ kind: String,_ p: CGFloat,_ t: CGFloat) {
    let marks = ["review":"根据审查记录整理", "decisions":"复盘记录示意", "orca":"团队分工示意"]
    field(kind == "decisions" ? "notebook" : "desk-night", p, marks[kind]!)
    let captions: [(String, String)]
    switch kind {
    case "review":
        title("停工后，逐项清点")
        captions = [("分支","逐项排查"), ("代码合并请求","逐项排查"), ("工作区","逐项排查")]
    case "decisions":
        title("边做，边把决定记下来")
        captions = [("选择","当初怎么选？"), ("修改","哪里走了弯路？"), ("复验","改过后效果怎样？")]
    default:
        title("用 Orca 派活、验收")
        captions = [("派活","任务与交付要求"), ("返还","产物与依据"), ("验收","核对任务结果")]
    }
    for (i, item) in captions.enumerated() {
        enter(t, CGFloat(i)*0.52) {
            let x = 81+CGFloat(i)*378
            toolBlock(item.0, item.1, x, 295, 336, accent: orderInk[i])
            rule(x+19, 438, x+312, 438, fade(mist,0.28))
            rule(x+19, 460, x+243, 460, fade(mist,0.22))
        }
    }
}
func paperOrders(_ p: CGFloat, _ t: CGFloat) {
    field("desk", p, "AI 画面 · 订单示意")
    title("四张色纺订单", "同色标样，三档纱支")
    for i in 0..<4 {
        enter(t,CGFloat(i)*0.31) { orderCard(i,81+CGFloat(i)*288,270) }
    }
    layer(appear(t,1.42)) {
        stroke([point(659,493),point(659,518),point(1194,518),point(1194,493)],brass)
        text("丙、丁只有外箱标签不同", 929, 554, 26, brass, center: true)
    }
}
func closing(_ question: Bool, _ p: CGFloat, _ t: CGFloat, _ inscription: [String]) {
    let headline = inscription[0].components(separatedBy: "　")
    scene(question ? "yarn-hands:0" : "yarn-hands:2", p, crop:0.10)
    grad(point(0,0),point(1280,0),[fade(ink,0.97),fade(ink,0.79),fade(ink,0.29)],[0,0.59,1])
    badge(question ? "AI 画面 · 订单示意" : "AI 画面示意")
    layer(appear(t, 0.16)) {
        text(headline[0], 80, 184, 31, brass, strong)
        if !question {
            let parts = headline[1].components(separatedBy: "，")
            text(parts[0] + "，", 78, 325, 62, white, titles)
            text(parts[1], 78, 405, 62, white, titles)
        } else {
            let parts = inscription[1].components(separatedBy: "，")
            text(String(parts[0].prefix(7)), 79, 302, 49, white, titles)
            text(String(parts[0].dropFirst(7)) + "，", 79, 368, 49, white, titles)
            text(parts[1], 79, 446, 47, white, titles)
            for i in 0..<2 {
                let x = 879+CGFloat(i)*181
                let y = 321+CGFloat(1-i)*32
                enter(t,0.46+CGFloat(i)*0.22) {
                    box(x+4,y+7,158,131,fade(ink,0.63),5)
                    box(x,y,158,131,paper,5)
                    smallKey(i+2,x+15,y+14, 38)
                    text("外箱标签", x+15,y+83,28,ink,strong)
                    text(orderKeys[i+2],x+15,y+114,23,ink)
                }
            }
        }
    }
}
func present(_ shot: Shot, _ frame: Int) {
    let fps = CGFloat(timeline.fps)
    let elapsed = CGFloat(frame - shot.start) / fps
    let length = CGFloat(shot.end - shot.start) / fps
    let p = bound(elapsed / length)
    let mode = shot.kind
    switch mode {
    case "title":
        let words = shot.inscription!
        photo("dusk", p)
        grad(point(0,0),point(1280,0),[fade(ink,0.98),fade(ink,0.41)],[0,1])
        badge("AI 画面示意")
        layer(appear(elapsed,0.16,0.60)) {
            text(words[0], 79, 290, 38, brass, strong)
            rule(82,327,172,327,brass,3)
            text(words[1], 77, 432, 66, white, titles)
        }
    case "record":
        let words = shot.inscription!
        let line = words[2].split(separator: "，", maxSplits: 1)
        box(0,0,1280,720,ink)
        layer(appear(elapsed,0.09,0.23)) {
            text(words[0], 128, 241, 34, brass)
            text(words[1], 128, 298, 30, mist)
            text(String(line[0]) + "，", 124, 400, 54, white, titles)
            text(String(line[1]), 124, 476, 54, white, titles)
        }
    case "route", "check":
        routePaper(p, elapsed, checks: mode == "check", reflection: shot.section == 19)
    case "team":
        field("desk-night", p, "团队分工示意")
        title("老刘的 AI 团队")
        for (i, words) in ["项目总监","前端","后端","运维"].enumerated() {
            enter(elapsed,0.17+CGFloat(i)*0.60) {
                let x = 83+CGFloat(i)*286
                box(x,291,247,123,slate,5)
                box(x,291,247,3,orderInk[i])
                text(words,x+123,367,39,white,strong,center:true)
            }
        }
    case "orders":
        paperOrders(p,elapsed)
    case "preflight", "dispatch-roving":
        stages(elapsed,p,distributing: mode == "dispatch-roving")
    case "trace", "plan":
        workPlan(mode,p,elapsed)
    case "product":
        scene("desk", p, crop: 0.09, travel:-1)
        grad(point(0,0),point(1260,0),[fade(ink,0.95),fade(ink,0.29)],[0,1])
        badge("AI 画面 · 产品定位")
        layer(appear(elapsed,0.20,0.60)) {
            text("TotalLINK Suite", 78, 364, 72, white, strong)
            text("面向中小制造企业", 82, 434, 38, brass)
            text("AI 原生管理套件", 82, 487, 28, mist)
        }
    case "domains":
        domains(p,elapsed,length)
    case "receipt":
        warehouseLane(p,elapsed,length,shot.beat!)
    case "documents", "copies", "rules":
        sourceCode(mode,p,elapsed)
    case "tools", "worksite":
        building(mode,p,elapsed)
    case "review", "decisions", "orca":
        followThrough(mode,p,elapsed)
    case "end-title", "end-question":
        closing(mode == "end-question",p,elapsed,shot.inscription!)
    default:
        let crop: CGFloat = (shot.section == 3 || shot.section == 19 || shot.section == 23) ? 0.085 : 0.015
        scene(mode,p,crop:crop,travel:shot.section.isMultiple(of:2) ? -1 : 1)
        if mode == "mill-lit" {
            grad(point(0,0),point(0,380),[fade(ink,0.26*(1-p)),fade(ink,0)],[0,1])
        }
        badge(shot.section == 22 ? "AI 画面 · 情境示意" : "AI 画面示意")
    }
    if [3,19,23].contains(shot.section) {
        badge("老刘讲述原文 · 临时代读", left:true)
    } else if shot.section == 1 && mode == "keyboard" {
        badge("纪录片旁白 · 本机 AI 合成", left:true)
    }
}
func subtitle(_ cue: Cue) {
    let size: CGFloat = 36
    let measured = cue.text.map { lettering($0,size,white,strong).1 }.max()!
    let margin: CGFloat = 31
    let panelWidth = min(1210,measured+2*margin)
    let top = 673 - CGFloat(cue.text.count)*47
    box((1280-panelWidth)/2,top,panelWidth,CGFloat(cue.text.count)*47+6,fade(ink,0.91),6)
    for (i, words) in cue.text.enumerated() {
        text(words,640,top+36+CGFloat(i)*47,min(size,size*(1180/max(1180,measured))),white,strong,center:true)
    }
}

let output = FileHandle.standardOutput
let requested = args.dropFirst(4).compactMap(Int.init).sorted()
let frames = requested.isEmpty ? Array(0..<timeline.frames) : requested
var shotIndex = 0
var cueIndex = 0
for frame in frames {
    autoreleasepool {
        while shotIndex+1 < timeline.shots.count && timeline.shots[shotIndex+1].start <= frame {
            shotIndex += 1
        }
        let shot = timeline.shots[shotIndex]
        let cutFrames = frame - shot.start
        // 在开场与收货图解的蓝箱之间作短叠化，停工采用直接切断。
        if shot.kind == "receipt" && cutFrames < 11 {
            present(timeline.shots[shotIndex-1], shot.start-1)
            layer(ease(CGFloat(cutFrames)/11)) { present(shot,frame) }
        } else {
            present(shot,frame)
        }
        let now = CGFloat(frame) / CGFloat(timeline.fps)
        while cueIndex+1 < timeline.cues.count && timeline.cues[cueIndex+1].start <= now {
            cueIndex += 1
        }
        let cue = timeline.cues[cueIndex]
        if cue.burn && cue.start <= now && now < cue.end { subtitle(cue) }
        if frame < 14 { box(0,0,1280,720,fade(ink,1-ease(CGFloat(frame)/14))) }
        if timeline.frames-frame <= 31 {
            box(0,0,1280,720,fade(ink,1-ease(CGFloat(timeline.frames-frame-1)/31)))
        }
        let data = Data(bytesNoCopy: canvas.data!, count: width*height*4, deallocator:.none)
        output.write(data)
    }
}
