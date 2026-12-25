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



typealias F = CGFloat
typealias P = CGPoint
typealias R = CGRect
typealias Col = CGColor
let ctx = bitmap(1920,1080)
topLeft(ctx)
let dark = rgb(16,34,55), navy = rgb(17,35,61), gold = rgb(255,186,62), verm = rgb(230,63,31), paper = rgb(255,239,204), sea = rgb(0,118,105), cyan = rgb(78,223,200), steel = rgb(61,92,106), blue = rgb(37,71,158), milk = rgb(247,245,236)
func col(_ c:Col,_ a:F)->Col { c.copy(alpha:limit(a))! }
func ease(_ t:F,_ a:F,_ b:F)->F {easing((t-a)/(b-a))}
func out(_ x:F)->F { 1 - pow(1-limit(x),3) }
func ramp(_ t:F,_ a:F,_ b:F)->F {out((t-a)/(b-a))}
func rect(_ x:F,_ y:F,_ w:F,_ h:F)->R {R(x:x,y:y,width:w,height:h)}
func box(_ x:F,_ y:F,_ w:F,_ h:F,_ c:Col,_ rad:F=0) {
 let b=rect(x,y,w,h)
 if rad==0 { fill(ctx,b,c) } else {ctx.setFillColor(c);ctx.addPath(CGPath(roundedRect:b,cornerWidth:rad,cornerHeight:rad,transform:nil));ctx.fillPath()}
}
func ln(_ x:F,_ y:F,_ ex:F,_ ey:F,_ c:Col,_ w:F=3){line(ctx,x,y,ex,ey,c,w)}
func oval(_ x:F,_ y:F,_ rx:F,_ ry:F,_ c:Col) {ctx.setFillColor(c);ctx.fillEllipse(in:rect(x-rx,y-ry,rx*2,ry*2))}
func dot(_ x:F,_ y:F,_ r:F,_ c:Col){oval(x,y,r,r,c)}
func path(_ ps:[F])->CGMutablePath {let p=CGMutablePath();p.move(to:P(x:ps[0],y:ps[1])); for i in stride(from:2,to:ps.count,by:2){p.addLine(to:P(x:ps[i],y:ps[i+1]))};return p}
func poly(_ ps:[F],_ c:Col){let p=path(ps);p.closeSubpath();ctx.setFillColor(c);ctx.addPath(p);ctx.fillPath()}
func stroke(_ ps:[F],_ c:Col,_ w:F=4){ctx.setLineJoin(.round);ctx.setStrokeColor(c);ctx.setLineWidth(w);ctx.addPath(path(ps));ctx.strokePath()}
func group(_ x:F=0,_ y:F=0,_ s:F=1,_ a:F=1,_ rot:F=0,_ draw:()->Void){ if a<=0||s<=0 {return};ctx.saveGState();ctx.translateBy(x:x,y:y);ctx.rotate(by:rot);ctx.scaleBy(x:s,y:s);ctx.setAlpha(limit(a));draw();ctx.restoreGState() }
func shadow(_ r:F=18,_ y:F=8){ctx.setShadow(offset:CGSize(width:2,height:-y),blur:r,color:col(dark,0.25))}
func clip(_ r:R,_ draw:()->Void) {ctx.saveGState();ctx.clip(to:r);draw();ctx.restoreGState()}
var letters=[String:Lettering]()
func label(_ s:String,_ x:F,_ y:F,_ size:F,_ c:Col=white,_ font:String=semibold,_ align:Alignment = .left,_ kern:F=0,_ maxw:F=1800){
 let key=s+font+String(describing:size)+String(describing:kern)+String(describing:c.components!)
 if letters[key]==nil {letters[key]=Lettering(s,font,size,c,tracking:kern)}
 let l=letters[key]!
 let z=min(1,maxw/max(1,l.width))
 ctx.saveGState();ctx.translateBy(x:x,y:y);ctx.scaleBy(x:z,y:z);l.draw(ctx,0,0,align);ctx.restoreGState()
}
func grad(_ x:F,_ y:F,_ x2:F,_ y2:F,_ c:Col,_ d:Col){shade(ctx,[c,d],[0,1],from:P(x:x,y:y),to:P(x:x2,y:y2))}
func dash(_ x:F,_ y:F,_ w:F,_ h:F,_ c:Col,_ phase:F){ctx.saveGState();ctx.setLineDash(phase:phase,lengths:[13,12]);ln(x,y,x+w,y+h,c,4);ctx.restoreGState()}
var images=[String:CGImage]()
func loadPlate(_ s:String){let im=readImage(URL(fileURLWithPath:s+".png"));let w=im.width/2,h=im.height/2;for n in 0...3{let rr=CGRect(x:n%2*w+5,y:n/2*h+5,width:w-10,height:h-10);images[s+String(n)]=im.cropping(to:rr)!}}
func photo(_ id:String,_ r:R,_ z:F=1,_ fx:F=0.5,_ fy:F=0.5) {
 let p=images[id]!;let w=F(p.width),h=F(p.height),sc=max(r.width/w,r.height/h)*z
 clip(r){image(ctx,p,rect(r.minX-(w*sc-r.width)*fx,r.minY-(h*sc-r.height)*fy,w*sc,h*sc))}
}
func sweep(_ t:F,_ x:F,_ r:F,_ c:Col){if t<0 || t>1 {return};let xx=mix(-r-350,2300,t);group(xx+x,-40,1,1,-0.16){box(0,0,r,1430,c)}}
struct Cue:Decodable {let t:F;let text:String}
let version=CommandLine.arguments[1]
let cues=try JSONDecoder().decode([Cue].self,from:Data(contentsOf:URL(fileURLWithPath:version+".json")))
func caption(_ t:F){
 guard let line=cues.last(where:{$0.t<=t}), (!line.text.isEmpty || version=="C") else{return}
 let s=line.text.isEmpty ? "我只留下「项目审查」，跟我一起盘点" : line.text
 if version=="A" {
 group {shadow(6,2);label(s,960,905,54,white,medium,.middle,1.6,1670)}
 }else if version=="B" {
 label(s,960,928,54,dark,semibold,.middle,1,1630)
 }else{
 label(s,960,928,55,paper,semibold,.middle,1.3,1680)
 }
}


let orange=rgb(238,90,36),golden=rgb(255,177,55),slate=rgb(40,71,85),bgB=rgb(246,244,234)
func cargo(_ x:F,_ y:F,_ s:F=1){
 group(x,y,s) {
 poly([-78,-54,-27,-84,80,-84,29,-54],rgb(255,213,133))
 poly([29,-54,80,-84,80,15,29,48],rgb(172,98,49))
 box(-78,-54,107,102,rgb(233,153,78))
 poly([-35,-54,15,-84,40,-84,-12,-54],rgb(255,241,197))
 box(-35,-54,23,29,rgb(255,228,173))
 box(-66,1,48,31,milk)
 for i in 0..<8 {let k=F(i);box(-61+k*5,5,CGFloat(i%3+1),21,navy)}
 ln(53,-36,53,9,dark,3);poly([45,-30,53,-47,60,-39],dark)
 }
}
func van(_ x:F,_ y:F,_ sc:F,_ t:F){
 group(x,y,sc){
 oval(-65,130,302,22,col(navy,0.10))
 box(-310,-104,362,162,blue,4)
 box(-308,-99,348,134,rgb(58,96,188))
 for i in 0..<14 {box(-296+F(i)*24,-90,4,118,col(white,0.22))}
 box(-319,40,548,46,dark,6)
 poly([69,-130,186,-130,242,-33,242,53,69,53],golden)
 poly([84,-114,173,-114,217,-45,84,-45],dark)
 poly([89,-109,124,-109,159,-50,89,-50],steel)
 box(70,3,173,47,orange);box(97,-31,26,7,navy);box(222,8,22,22,white)
 box(-323,43,15,24,verm);box(224,47,38,27,navy,5)
 for dx:F in [-227,-125,156]{
 dot(dx,82,52,dark);dot(dx,82,28,white);dot(dx,82,14,slate);dot(dx+cos(t)*19,82+sin(t)*19,5,navy)}
 }
}
func mill(_ x:F,_ y:F,_ s:F,_ door:F){
 group(x,y,s){
 box(-172,-395,55,152,dark);box(-175,-399,61,16,sea);box(-178,-361,68,11,steel)
 poly([-295,-210,-120,-317,-120,-216,82,-317,82,-210,289,-317,289,129,-295,129],rgb(73,107,130))
 for j in 0..<3 {let u=F(j)*199;poly([-289+u,-207,-133+u,-301,-133+u,-207],dark);poly([-265+u,-214,-144+u,-283,-144+u,-214],rgb(156,211,208))}
 box(-295,-197,584,327,navy)
 box(-288,-191,571,318,sea)
 for j in 0..<24 {box(-276+F(j)*23,-182,3,298,col(milk,0.17))}
 box(-155,-137,309,268,rgb(188,207,197))
 box(-138,-122,274,253,dark)
 clip(rect(-138,-122,274,253)){
 for j in 0..<13{box(-138,-122+F(j)*20-235*door,274,18,rgb(145,175,175))}
 }
 for j:F in [-232,225]{box(j-33,-89,66,96,navy);box(j-26,-82,52,42,milk);box(j-26,-34,52,32,cyan)}
 box(-308,122,613,20,dark)
 }
}
func tagB(_ word:String,_ x:F,_ y:F,_ co:Col=dark){
 label(word,x,y,36,co,semibold,.middle,1)
}
func titleB(_ word:String,_ t:F,_ start:F){
 let u=ramp(t,start,start+0.48)
 group(111,153+20*(1-u),1,u) {label(word,0,0,75,dark,semibold,.left,1,1650)}
}
func tick(_ x:F,_ y:F,_ p:F,_ co:Col){
 let a=limit(p*3),b=limit((p-0.33)*1.5)
 if a>0{ln(x-23,y,x-23+15*a,y+16*a,co,9)}
 if b>0{ln(x-8,y+16,x-8+34*b,y+16-39*b,co,9)}
}
func listing(_ x:F,_ y:F,_ w:F,_ title:String,_ side:Int,_ t:F,_ use:F=1){
 let acc=side==0 ? sea : orange
 group(x,y,w/484,use){
 group{shadow();box(-242,-204,484,408,white,9)}
 box(-242,-204,484,12,acc)
 label(title,-200,-165,50,dark)
 label(side==0 ? "IN" : "OUT",202,-158,35,acc,mono,.right)
 ln(-202,-90,202,-90,col(navy,0.18))
 for i in 0..<5{
 let j=F(i),left = [30.0, 64, 64, 30, 30][i] as F
 let yy=j*46-46
 if t>19.8 && i==2{
 let color=side==0 ? sea:verm
 let pp=ramp(t,side==0 ? 20:22.2,side==0 ? 20.4:22.55)
 box(-205,yy-12,405*pp,42,col(color,0.16))
 }
 let co = i==2 && t>20 && (side==0 || t>22.3) ? (side==0 ? sea:verm):blue
 label("0"+String(i+1),-198,yy-10,20,steel,mono)
 box(-169+left,yy,66,14,co,4);box(-94+left,yy,F([112,75,126,78,51][i]),14,slate,4)
 if i != 1 {box(82,yy,side==1 && i==4 ? 53:90,14,(i==4 && side==1) ? orange : col(co,0.45),4)}
 }
 }
}
func cog(_ x:F,_ y:F,_ sc:F,_ rot:F,_ co:Col){
 group(x,y,sc,1,rot){
 for j in 0..<12{group(0,0,1,1,F(j)*F.pi/6){box(-15,-108,30,35,co,4)}}
 dot(0,0,88,co);dot(0,0,61,bgB);dot(0,0,31,co);dot(0,0,15,bgB)
 for j in 0..<6{group(0,0,1,1,F(j)*F.pi/3){box(-6,-68,12,48,co)}}
 }
}
func river(_ x:F,_ y:F,_ n:F,_ t:F){
 let hue=[sea,blue,orange,steel,sea][Int(n)]
 let p=limit((t-33.58-n*0.24)/1.48)
 let p2=limit((t-40-n*0.14)/1.23)
 let y1=y+73*n
 let y2=y+73*(4-n)
 let a=sin(n*6.18+0.4)*400
 let b=sin(n*2.87+1.6)*180
 let right=mix(y2,y1,p2)
 let bez=CGMutablePath()
 bez.move(to:P(x:x,y:y1));bez.addCurve(to:P(x:x+1070,y:right),control1:P(x:x+398,y:y1+(b+110)*(1-p2)),control2:P(x:x+545,y:right+(a-120)*(1-p2)))
 clip(rect(x-35,y-162,1142*p,743)){ctx.addPath(bez);ctx.setStrokeColor(hue);ctx.setLineWidth(8);ctx.strokePath()}
 dot(x,y1,17,hue);dot(x,y1,7,white)
 if p>0.96{dot(x+1070,right,17,hue);dot(x+1070,right,7,white)}
 if p2>0.99{let z=limit((t-41.23-n*0.14)*3);dot(x+1145,right,18*z,sea);dot(x+1145,right,13*z,milk)}
}


func caseB(_ t:F) {
 fill(ctx,screen,bgB)
 for i in stride(from:50,through:1900,by:34){for j in stride(from:135,through:867,by:34){dot(F(i),F(j),1.65,col(slate,0.12))}}
 let ch = t<9 ? 0 : (t<14 ? 1 : (t<24.65 ? 2 : (t<33.65 ? 3:4)))
 box(108,62,32,32,sea,2);box(120,53,32,32,orange,2)
 label("老刘和他的 AI 团队",178,51,32,dark,semibold)
 label(["仓库现场","团队任务","程序示意","开发工具","停工盘点"][ch],1806,52,32,steel,medium,.right,3)
 ln(110,119,1810,119,col(slate,0.26),2);box(110,116,t/45*1700,6,sea)
 if t<9 {
 titleB(t<3.55 ? "货收进来。" : (t<5.0 ? "再把货退回去。" : "两边都能用，隐患在哪儿？"),t,t<3.55 ? -2:(t<5 ? 3.55:5.0))
 let road:F=733, dock:F=598
 ln(108,road,1810,road,dark,6)
 for j in 0...16 {let x=F(j)*103+118;ln(x,road+25,x+45,road+25,col(steel,0.15),4)}
 let off=ease(t,0,0.95),u=ease(t,1.08,2.4)-ease(t,3.57,4.9)
 let x=476-112*(1-off)
 mill(1450,dock,0.95,ease(t,0.6,1.7)-ease(t,4.66,5.43))
 van(x,dock+14,0.9,off*10)
 let xx=mix(x-96,1442,u),yy=mix(471,653,u)-sin(F.pi*u)*196
 dash(737,562,415,0,sea,-t*62)
 for k in 0..<3 {let X:F=815+F(k)*115;let dir:F=t<3.5 ? 1:-1;stroke([X,539,X+dir*21,562,X,585],dir>0 ? sea:orange,9)}
 cargo(xx,yy,1.04)
 if t>2.37 && t<3.69{let v=ramp(t,2.37,2.6);dot(1546,519,v*40,orange);group(1546,516,v){label("!",0,-31,56,white,"AvenirNext-Bold",.middle)}}
 if t>4.99 {let w=ease(t,5,5.38);group(0,18*(1-w),1,w){tagB("采购退货",425,782);tagB("采购收货",1445,782);tick(561,807,ease(t,5.8,6.31),sea);tick(1578,807,ease(t,5.32,5.83),sea)}}
 }else if t<14{
 titleB("我带着 AI，给中小工厂做软件",t,8.86)
 mill(1445,628,1,ease(t,11.6,12.5))
 for i in 0..<3{let u=F(i),xx=242+u*264
 let v=ramp(t,9.24+u*0.24,9.84+u*0.24);group(xx,539+150*(1-v),v){
 let co=[blue,sea,orange][i];box(-109,-94,218,186,co,43);box(-89,-63,178,107,dark,30)
 let blink=abs(sin(2.3*t+u))
 for z:F in [-1,1]{oval(z*35,-11,11,4+15*min(1,blink*5),milk)}
 ln(0,-94,0,-135,dark,8);dot(0,-140,14,co)
 for a in 0..<3{dot(F(a)*16-16,69,4.5,white)}
 tagB(["项目总监","前端","后端"][i],0,129)
 }}
 dash(898,534,230,0,sea,-t*57);cargo(916+ease(t,10.9,13.8)*219,532,0.62)
 }else if t<24.65{
 titleB(t<19.8 ? "复制一份，再改一改" : "假如两边都要改同一条规则……",t,t<19.8 ? 13.89:19.8)
 let split=ease(t,15.06,16.21)
 let v=ramp(t,13.9,14.6)
 listing(960-465*split,534+44*(1-v),552,"采购收货",0,t,v)
 if split>0 {listing(960+465*split,534,552,"采购退货",1,t,limit(4*split))}
 if t>16.16 && t<19.82 {
 let u=ramp(t,16.16,16.56)
 group(960,535,1,u){
 box(-72,-87,110,136,blue,7);box(-38,-57,110,136,bgB,7);box(-32,-51,98,124,sea,5)
 for o in 0..<3{ln(-12,F(o)*23-19,47,F(o)*23-19,milk,6)}
 tagB("复制",0,110)}
 }
 if t>=19.82 {
 let v=ease(t,20.1,20.65)
 group(495,789,1,v){tick(-90,21,v,sea);tagB("已修改",20,0,sea)}
 group(1425,789,1,ramp(t,22.3,22.68)){tagB("这一边呢？",0,0,verm)}
 group(960,536,1,v){label("≠",0,-80,110,orange,"Arial-BoldMT",.middle)}
 }
 }else if t<33.65 {
 titleB(t<28.84 ? "我让项目总监把质量管起来" : "工具也成了开发任务",t,t<28.84 ? 24.5:28.84)
 let v=ease(t,28.4,29.5),j=mix(960,985,v)
 group(j,534,1-0.19*v){
 cog(0,0,1.5,t*0.53,sea)
 cog(-192,-76,0.63,-t*1.257,blue)
 cog(180,112,0.71,-t*1.12,orange)}
 for i in 0..<2{let x:F=i==0 ? 437:1490;let u=F(i)
 let a=ramp(t,28.95+1.28*u,29.7+1.28*u);group(x,545+86*(1-a),a){
 cog(0,0,1.26,t*0.8,[blue,orange][i])
 cog(123,-82,0.36,-t*2.8,steel);tagB(["生成代码","代码盘查"][i],0,185)
 }}
 tagB(t<28.85 ? "开发质量" : "收尾检查",965,730)
 for i in 0..<9 {let q=F(i);let a=ramp(t,31.43+q*0.16,32.05+q*0.16);let x:F=219+q*181;let y:F=i%2==0 ? 342:610
 cog(x,y,0.45*a,t*(i%2==0 ? 0.83 : -1.03),[blue,orange,sea][i%3])}
 }else{
 titleB(t<39.07 ? "分支越开越多，关系越绕越乱" : "暂停开发，逐项核对",t,t<39.07 ? 33.56:39.07)
 let p=min(t,38.46)
 for k in 0...4{river(416,388,F(k),t)}
 tagB("分支",414,291);tagB("改动",1480,291)
 if t<39.07 {dash(198,772,1510,0,col(steel,0.5),-p*45);group(945,769,1,ramp(t,35,35.5)){box(-269,-33,538,68,bgB);tagB("关联示意",0,-22,steel)}}
 else {
 let v=ramp(t,39.07,39.55);group(960,786,v){box(-425,-44,850,88,dark,5)
 box(-362,-16,9,33,orange);box(-341,-16,9,33,orange)
 label("12 月 22 日  22:27    我叫停了开发",-295,-25,37,milk,medium)}
 }
 }
 ln(110,883,1810,883,col(slate,0.26),2)
 clip(rect(0,125,1920,753)){for tt:F in [9,14,24.65,33.65]{sweep((t-tt+0.21)/0.42,0,503,sea)}}
}


func caseA(_ t:F) {
 let inkA=rgb(12,19,21), light=rgb(252,245,225),amber=rgb(255,196,108)
 let still=rect(0,0,1920,1080)
 func shot(_ name:String,_ z:F,_ h:F=0.5,_ v:F=0.5){photo(name,still,z,h,v)}
 func block(_ x:F,_ y:F,_ l1:String,_ l2:String,_ at:F,_ sz:F=83) {
 let a=ramp(t,at,at+0.63)
 if a<=0{return}
 group(x,y+(1-a)*27,1,a){
 shadow(14,2);box(0,0,72*a,6,amber)
 label(l1,0,36,36,amber,medium,.left,3)
 label(l2,-4,96,sz,light,serif,.left,2)
 }}
 func board(_ x:F,_ y:F,_ s:String,_ tt:F,_ w:F=284){
 let a=ramp(t,tt,tt+0.48)
 if a<=0{return}
 group(x,y+14*(1-a),1,a){
 box(-w/2,-45,w,90,col(inkA,0.86),3)
 box(-w/2,-45,6,90,amber)
 label(s,0,-28,41,light,medium,.middle,1.2)
 }}
 if t<2.98 {
 shot("industry1",1.025+t*0.037,0.4,0.35)
 grad(0,320,1020,300,col(inkA,0.62),col(inkA,0))
 block(135,403,"纱厂里的排产难题","两张订单",-0.65,108)
 } else if t<6.06{
 shot("industry0",1.12-0.1*ease(t,3,6),0.67,0.46)
 grad(0,320,1300,320,col(inkA,0.62),col(inkA,0))
 block(137,426,"同色，不同纱支","要分开做吗？",2.97,93)
 }else if t<12.97 {
 if t<9.91 {shot("industry2",1.04+0.10*ease(t,6,10),0.55,0.18)}
 else{shot("industry3",1.07-0.065*ease(t,9.87,12.93),0.26,0.62)}
 grad(0,220,0,750,col(inkA,0),col(inkA,0.81))
 let reveal=ease(t,6.04,6.63)
 group(0,0,1,reveal){
 let yy:F=653
 let off=limit((t-6.65)/2.35)
 let off2=limit((t-9.95)/1.8)
 for m:F in [-1,1]{
 for i in 0..<Int(off*140){
 let v=F(i)/140,u=F(i+1)/140
 ln(354+451*v,yy+m*101*(1-easing(v)),354+451*u,yy+m*101*(1-easing(u)),light,4)
 }
 if t>9.72 {
 for i in 0..<Int(off2*140){
 let v=F(i)/140,u=F(i+1)/140
 ln(1110+406*v,yy+m*101*easing(v),1110+406*u,yy+m*101*easing(u),light,4)
 }}
 }
 board(252,yy-101,"订单甲",6.11,205);board(252,yy+101,"订单乙",6.24,205)
 board(960,yy,"前纺合排",7.79,326)
 board(1624,yy-101,"较粗的纱",10.46,235);board(1624,yy+101,"较细的纱",10.66,235)
 }
 }else if t<18.94{
 shot("night0",1.17-0.14*ease(t,12.9,18.9),0.65,0.5)
 grad(0,315,1250,350,col(inkA,0.69),col(inkA,0.03))
 block(130,451,"老刘   /   从事企业信息化近 30 年","给中小工厂做管理软件",13.01,83)
 }else if t<27.2{
 shot("night1",1)
 group(0,0,1,ramp(t,18.97,19.43)){
 for i in 0...1 {let x=F(i)*645+606
 label(["采购收货","采购退货"][i],x,202,61,rgb(69,29,19),serif,.middle,3)
 let a=ramp(t,21.18+F(i)*0.9,21.63+F(i)*0.9)
 for j in 0..<4{let y=361+F(j)*77
 box(x-196,y,F([242,295,195,256][j])*a,14,col(inkA,0.56),4)
 box(x-196,y+29,156*a,10,col(inkA,0.32),4)}
 if t>24.5{let p=ease(t,24.5+F(i)*1.3,25.13+F(i)*1.3);box(x-221,491,405*p,82,col(i==0 ? sea:verm,0.27));label(i==0 ? "已改" : "漏改？",x+133,510,39,col(inkA,p),semibold,.middle)}
 }}
 grad(0,110,0,195,col(inkA,0.6),col(inkA,0))
 board(934,780,t<24.5 ? "采购模块 · 代码盘点" : "假设同一条规则要改",19.19,t<24.5 ? 509:551)
 }else if t<31 {
 shot("night2",1.31-0.26*ease(t,27.2,31.32),0.29,0.45)
 grad(0,200,1350,382,col(inkA,0.62),col(inkA,0))
 block(139,340,"我给项目总监的要求","加强质量检查",27.24)
 }else if t<34.86{
 shot("night2",1.08+0.054*ease(t,30.97,34.9),0.76,0.32)
 box(0,0,1920,1080,col(inkA,0.24))
 board(419,511,"生成代码",30.82);board(972,326,"盘查问题",31.18);board(1435,638,"收尾检查",31.65)
 }else if t<39.4{
 shot("night3",1.04+0.07*ease(t,34.7,39.54),0.7,0.68)
 grad(0,200,1510,425,col(inkA,0.75),col(inkA,0))
 block(129,335,"12 月 22 日    22:27","暂停开发，逐项盘点",34.86,77)
 }else{
 shot("industry0",1.17-0.162*ease(t,39.36,45),0.66,0.37)
 grad(0,150,1501,430,col(inkA,0.63),col(inkA,0))
 block(131,373,"回到最初的目标","工厂需要什么？",40.16,89)
 }
 grad(0,702,0,1080,col(inkA,0),col(inkA,0.93))
 grad(0,0,0,213,col(inkA,0.64),col(inkA,0))
 label("老刘和他的 AI 团队",107,64,32,light,medium,.left,2)
 label("AI 情境示意",1804,64,29,light,medium,.right,2)
 box(109,113,57,3,amber)
}


func paperTitle(_ text:String,_ x:F,_ y:F,_ w:F,_ angle:F,_ time:F,_ s:F=55,_ colour:Col=paper) {
 let q=ramp(time,0,0.24)
 if q<=0{return}
 let h=s*1.64+17
 group(x-47*(1-q),y,1.0+0.13*(1-q),q,angle){
 box(8,11,w,h,navy)
 box(0,0,w,h,navy)
 box(5,5,w-10,h-10,colour)
 label(text,w/2,(h-s*1.32)/2,s,navy,semibold,.middle,2,w-41)
 }
}
func panel(_ id:String,_ r:R,_ z:F,_ fx:F=0.5,_ fy:F=0.5){
 box(r.minX-7,r.minY-7,r.width+14,r.height+14,navy)
 photo(id,r,z,fx,fy)
}
func burst(_ x:F,_ y:F,_ s:F,_ text:String,_ fontSize:F){
 group(x,y,s,1,-0.08){
 for j in (0...1) {
 var coords:[F]=[]
 for n in 0..<30{let w=F(n)*F.pi/15;let dist:F=(n%2==0 ? 1:0.71)*(j==0 ? 1.09:1)
 coords += [cos(w)*208*dist,sin(w)*135*dist]}
 poly(coords,j==0 ? navy:gold)}
 label(text,-2,-fontSize*0.69,fontSize,navy,semibold,.middle)
 }
}
func caseC(_ t:F){
 fill(ctx,screen,paper)
 for j in stride(from:-240,through:1960,by:16){ln(F(j),0,F(j)+240,960,col(navy,0.08),1.8)}
 let wide=rect(44,38,1832,837)
 if t<5 {
 panel("story10",wide,1.01+t*0.025,0.76,0.30)
 paperTitle("老刘和他的 AI 团队",109,475,818,-0.035,t+0.36,74)
 paperTitle("带队这件事，我得重新学",147,660,754,-0.035,t-1.08,51,gold)
 }else if t<10.63{
 let q=ease(t,5,10.5)
 panel("story11",wide,1.18-q*0.16,0.76-q*0.58,0.49)
 paperTitle("给中小工厂做管理软件",120,188,713,-0.04,t-5.3,54)
 if t>8.58 {burst(522,602,1.1*ramp(t,8.58,8.87),"AI 团队",54)}
 }else if t<15.64{
 let v=ease(t,10.7,15.64)
 panel("story12",wide,1.04+0.10*v,0.48,0.24+v*0.7)
 paperTitle("采购收货",224,686,396,-0.059,t-11.69,65)
 paperTitle("采购退货",1278,658,408,0.053,t-12.56,65)
 if t>14.22{burst(958,491,1.04*ramp(t,14.22,14.47),"真快！",62)}
 }else if t<21.38{
 let q=ease(t,15.62,16.14)
 panel("story13",wide,1.04+0.12*ease(t,16.0,20.5),0.68,0.36)
 if t>16.76 {
 let a=ramp(t,16.8,17.41)
 group(0,0,1,a){box(542,350,311*a,57,col(verm,0.36));box(1148,335,280*a,57,col(verm,0.36))}
 }
 paperTitle("同一段代码",143,192,521,-0.046,t-16.1,68)
 paperTitle("复制一份，再改一改",1013,665,708,0.025,t-18.15,59,gold)
 if q<1{box(0,0,1920,900,col(paper,(1-q)*0.8))}
 }else if t<26.51{
 panel("story11",rect(44,38,903,837),1.25,0.98,0.25)
 let r=rect(987,38,889,837)
 box(980,31,903,851,navy);box(987,38,889,837,gold)
 group(1021,106){
 label("我也有责任",46,4,94,navy,serif,.left,2)
 box(49,153,742,7,navy)
 group(47,232,1,ramp(t,22.67,22.96)){
 label("说清了",0,0,39,navy,medium);label("要做出什么",0,54,70,navy)}
 group(47,453,1,ramp(t,24.5,24.83)){
 label("没说清",0,0,39,navy,medium);label("该怎么做",0,55,70,navy)
 ln(0,157,290*ramp(t,25.08,25.75),148,verm,11)}
 }
 _=r
 }else if t<35.63{
 let a=ease(t,30.31,30.8)
 let w=1832-1118*a
 panel("story20",rect(44,38,w,837),1.04+0.1*ease(t,26.5,34.7),0.23,0.32)
 if a>0{panel("story21",rect(1909-1118*a,38,1085,837),1+0.15*ease(t,31,35.7),0.56,0.6)}
 paperTitle("定规矩，抓质量",113,657,579,-0.036,t-26.55,59)
 paperTitle("怎么越忙越乱？",1138,157,623,0.041,t-32.12,64,gold)
 }else if t<40.02{
 let q=ramp(t,35.59,35.97)
 panel("story22",wide,1.24-0.21*q,0.48,0.76)
 if t>36.76 {
 let v=ramp(t,36.76,37.11)
 group(0,0,1,v){
 box(992,90,809,618,navy)
 box(1005,103,783,592,paper)
 label("12 月 22 日    22:27",1056,165,47,navy)
 ln(1055,248,1734,248,navy,4)
 label("先把所有工作停下来，",1054,284,61,navy,serif)
 label("你自己处理，",1054,373,61,navy,serif)
 label("停完告诉我。",1054,457,61,verm,serif)
 label("老刘发给「项目审查」的原话",1057,594,35,navy,medium)
 }}
 }else{
 panel("story23",wide,1.16-0.14*ease(t,40,44.9),0.2,0.39)
 paperTitle("每完成一个阶段",1164,133,607,0.028,t-40.32,63)
 paperTitle("我都亲手试一遍",1096,289,685,0.028,t-42.36,71,gold)
 }
 box(0,900,1920,180,navy)
 box(0,900,1920*t/45,8,gold)
 group(80,72){box(0,0,213,55,navy);label("AI 插画演绎",106,7,29,paper,medium,.middle,1)}
 if t>35.615 && t<35.79 {box(0,0,1920,901,col(gold,(1-ease(t,35.63,35.79))*0.68))}
}


func drawFrame(_ t:F){
 ctx.saveGState()
 ctx.interpolationQuality = .medium
 switch version {
 case "A":caseA(t)
 case "B":caseB(t)
 default:caseC(t)
 }
 caption(t)
 ctx.restoreGState()
}
loadBrushFace()
if version=="A" {loadPlate("night");loadPlate("industry")}
if version=="C" {loadPlate("story1");loadPlate("story2")}
if CommandLine.arguments.count > 2 {
 for (i,j) in CommandLine.arguments.dropFirst(2).enumerated(){
 let t=Double(j)!
 drawFrame(CGFloat(t))
 writeImage(ctx.makeImage()!, to:URL(fileURLWithPath:version+String(format:"_%02d.jpg",i)), type:.jpeg)
 }
} else {
 let raw=UnsafeRawBufferPointer(start:ctx.data!,count:1080*ctx.bytesPerRow)
 for f in 0..<1350{try autoreleasepool{drawFrame(F(f)/30);try FileHandle.standardOutput.write(contentsOf:raw)}}
}

