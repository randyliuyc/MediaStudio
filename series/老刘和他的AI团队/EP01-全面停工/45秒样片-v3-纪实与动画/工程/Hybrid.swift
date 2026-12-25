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
let dark = rgb(16,34,55), navy = rgb(17,35,61), gold = rgb(255,186,62), verm = rgb(230,63,31), paper = rgb(255,239,204), sea = rgb(24,107,94), cyan = rgb(78,223,200), steel = rgb(61,92,106), blue = rgb(35,57,67), milk = rgb(247,245,236)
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
let orange=rgb(176,69,32),golden=rgb(212,131,60),slate=rgb(40,71,85),bgB=rgb(246,244,234)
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
 box(-308,-99,348,134,rgb(51,84,97))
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
func tick(_ x:F,_ y:F,_ p:F,_ co:Col){
 let a=limit(p*3),b=limit((p-0.33)*1.5)
 if a>0{ln(x-23,y,x-23+15*a,y+16*a,co,9)}
 if b>0{ln(x-8,y+16,x-8+34*b,y+16-39*b,co,9)}
}

let warm=rgb(255,241,211),coal=rgb(19,23,22), muted=rgb(80,75,61), ochre=rgb(254,195,113), red=rgb(165,55,31), beige=rgb(244,230,199)
func ledger(_ t:F, _ n:Int){
 let sign:F = n==0 ? -1:1
 let acc=n==0 ? sea : red
 let lag=n==0 ? 0.0:0.13
 let lift=ease(t,15.07+lag,15.72+lag)*(1-ease(t,33.18+lag,33.81+lag))
 if lift<=0{return}
 let x=mix(928+sign*324,960+sign*405,lift)
 let y=mix(551,520,lift)
 let w=mix(0.79,1,lift)
 let active=out((t-(n==0 ? 15.09:17.05))/0.35)
 let reveal=ease(t,23.18+lag,23.95+lag)
 group(x,y,w,1,(n==0 ? -0.012 : 0.014)*lift){
  ctx.saveGState();ctx.setAlpha(lift)
  ctx.beginTransparencyLayer(auxiliaryInfo:nil)
  group{shadow(35,21);box(-366,-303,754,637,rgb(188,164,128),2)}
  box(-370,-311,747,640,rgb(227,208,166),2)
  group {shadow(14,4);box(-375,-318,749,635,warm,2)}
  clip(rect(-374,-318,747,635)){
   grad(-303,-300,305,405,rgb(252,244,220),rgb(230,211,173))
   for j in 0..<93 {let yy=F(j)*7-317;ln(-375,yy,375,yy,col(muted,0.035),1)}
   for i in 0...13 {let ix=F(i)*57-372;dot(ix,-316,6,col(coal,0.4))}
   let c=col(acc,0.5+0.5*active)
   box(-321,-246,7,70,c)
   label(n==0 ? "采购收货":"采购退货",-285,-253,61,coal,serif,.left,3)
   label(n==0 ? "收":"退",281,-241,39,c,serif,.middle)
   ctx.setLineWidth(3);ctx.setStrokeColor(c);ctx.stroke(rect(249,-246,64,65))
   ln(-321,-137,321,-137,col(muted,0.6),2)
   ln(-321,-130,321,-130,col(muted,0.35),1)
   clip(rect(-350,-127,700,418)){
    if reveal<1 {
     group(0,-420*reveal,1,0.45+0.55*active){
      let tt=t-(n==0 ? 15.39:17.56)
      let u=ease(tt,0,1.51)
      let frac=n==0 ? u:1-u
      van(-203,42,0.355,(n==0 ? 1:-1)*u*5)
      mill(212,38,0.38,n==0 ? ease(tt,-0.07,0.64):1-ease(tt,1.03,1.64))
      ln(-321,91,321,91,steel,2.4)
      let phase = (sign*t*28).truncatingRemainder(dividingBy:25)
      dash(-90,29,166,0,col(c,0.76),phase)
      let k:F=n==0 ? 1:-1
      for m:F in [-1,1]{
       let xx=k*91
       ln(xx,29,xx-17*k,29+13*m,c,5)
      }
      cargo(mix(-250,214,frac),mix(-14,66,frac)-sin(F.pi*frac)*111,0.397)
      label("供应商",-212,109,33,muted,medium,.middle)
      label("仓库",212,109,33,muted,medium,.middle)
      let a=out((t-(n==0 ? 19.4:20))/0.35)
      if a>0{
       group(0,219,0.84+0.16*a,a){
        dot(-93,0,25,sea);group(-93,0,0.59){tick(0,0,1,white)}
        label("能操作",22,-26,40,sea,semibold,.middle,2)
       }
      }else if n==0 && t>16.83 && t<19.4 {
       let p=ease(t,16.83,17.18)*(1-ease(t,18.86,19.29))
       group(0,217,1,p){label("发现问题",0,-28,38,red,semibold,.middle)}
      }
     }
    }
    if reveal>0 {
     group(0,420*(1-reveal),1){
      let common=out((t-25.36)/0.59)
      let change=ease(t,29.81,30.43)
      let risk=ease(t,31.44,31.88)
      let ac=n==0 ? sea:red
      let v=F(n)
      for i in 0...5{
       let yy:F = [-101,-63,-19,35,90,132][i]
       label(String(format:"%02d",i+1),-309,yy-12,24,col(ink,0.65),mono)
       let inset:F=[0,35,35,60,35,0][i]
       let scale:F=i==5 ? 1-v*0.26:1
       let len:F=[155,78,160,122,111,59][i]*scale
       box(-244+inset,yy,len,16,i==5 ? acc:steel,4)
       box(-230+inset+len,yy,77+F(i%3)*24,16,col(steel,0.54),4)
       if i != 5{box(-83+inset+len,yy,88-F(i%2)*30,16,col(steel,0.30),4)}
      }
      if common>0 {
       group(0,0,1,common){
        let alert=n==0 ? change:risk
        box(-330,-31,660*common,106,rgb(244,220,163),2)
        box(-330,-31,7,106,alert>0.1 ? ac : rgb(181,117,39))
        if t<28.91 {
         label("相同的逻辑",0,-10,47,coal,semibold,.middle,2)
        }else{
         label("批次号",-269,-5,43,coal,medium)
         label((n==0 && change>0.5) ? "必填" : "选填",190,-10,48,alert>0.1 ? ac : ink,semibold,.middle,1)
         if alert>0.1 {
          ctx.setStrokeColor(ac);ctx.setLineWidth(5)
          ctx.beginPath()
          ctx.addArc(center:P(x:188,y:22),radius:69,startAngle:0,endAngle:6.282*alert,clockwise:false)
          ctx.strokePath()
         }
        }
       }
      }
      ln(-320,173,320,173,col(muted,0.4),2)
      if t<28.9 {
       label(t<25.36 ? "实现方式" : "复制后分别修改",0,201,38,muted,medium,.middle)
      }else{
       let a=n==0 ? change:risk
       if a>0 {
        group(0,203,1,a){
         label(n==0 ? "这边改了":"这边漏改了呢？",0,0,41,ac,semibold,.middle)
        }
       }
      }
     }
    }
   }
  }
  ctx.endTransparencyLayer();ctx.restoreGState()
 }
}
func papers(_ t:F) {
 photo("night1",screen)
 let amount=ease(t,14.85,15.68)*(1-ease(t,33.21,33.77))
 box(0,0,1920,1080,col(coal,0.43*amount))
 ledger(t,0);ledger(t,1)
 if t>=15.22 && t<21.14 {
  let a=ease(t,15.22,15.75)*(1-ease(t,20.73,21.12))
  group(960,116,1,a){label("同一批货，一进一退",0,-49,54,warm,serif,.middle,4)}
 }
 if t>=21.15 && t<29{
  let a=ease(t,21.15,21.49)*(1-ease(t,23.08,23.39))
  group(960,116+12*(1-a),1,a){
   label("两边都能用，问题在哪儿？",0,-49,54,warm,serif,.middle,4)
  }
  let b=ease(t,23.44,23.89)*(1-ease(t,28.61,28.94))
  group(960,116+12*(1-b),1,b){
   label("把两份代码放在一起看",0,-49,54,warm,serif,.middle,4)
  }
 }
 if t>25.38 && t<29.3{
  let v=ease(t,25.38,25.83)*(1-ease(t,28.80,29.23))
  group(960,544,1,v){
   ln(-94,0,94,0,coal,7);dot(-94,0,9,coal);dot(94,0,9,coal)
   dot(0,0,43,coal);label("=",0,-40,56,ochre,"AvenirNext-Bold",.middle)
  }
 }
 if t>28.87 {
  let a=ease(t,28.87,29.15)*(1-ease(t,33.24,33.6))
  group(960,116+12*(1-a),1,a){
   label("假设两张单的批次号都改为必填",0,-49,54,warm,serif,.middle,3)
  }
 }
}

struct Cue:Decodable {let t:F; let text:String}
let cues = try JSONDecoder().decode([Cue].self,from:Data(contentsOf:URL(fileURLWithPath:"captions.json")))
func exposure(_ u:F,_ a:F,_ b:F,_ c:F,_ d:F)->F {
 return ramp(u,a,b)*(1-ease(u,c,d))
}
func scene(_ t:F) {
 ctx.saveGState();ctx.interpolationQuality = .medium
 if t<4.89{
  photo("warehouse",screen,1.012+0.058*t/4.89,0.8,0.39)
  grad(0,420,1260,420,col(coal,0.53),col(coal,0))
  let p=exposure(t,-0.32,0.55,4.45,4.84)
  group(118,354+20*(1-p),1,p){
   box(0,0,76,6,ochre)
   label("第一期     /     全面停工",0,38,37,ochre,medium,.left,3)
   label("老刘和他的 AI 团队",-5,106,93,warm,serif,.left,2)
  }
  let p1=exposure(t,0.7,1.41,4.45,4.84)
  group(118,620+20*(1-p1),1,p1){
   label("程序员   /   项目经理   /   团队管理者",0,0,41,white,medium,.left,1)
  }
 }else if t<8.16{
  photo("industry0",screen,1.12-0.09*ease(t,4.89,8.26),0.63,0.49)
 }else if t<14.48{
  photo("night0",screen,1.015+0.092*(t-8.16)/6.38,0.36,0.28)
  grad(0,240,1370,268,col(coal,0.78),col(coal,0))
  let v=exposure(t,8.8,9.6,14.05,14.47)
  group(123,421+17*(1-v),1,v){
   box(0,0,82,6,ochre)
   label("写给想用 AI 做软件的同行",-2,37,42,ochre,medium,.left,2)
   label("记下我走过的弯路",-4,114,85,warm,serif,.left,2)
  }
 }else if t<15.08{
  photo("warehouse",screen,1.54+0.08*(t-14.48),0.92,0.78)
 }else if t<33.72{
  papers(t)
 }else if t<38.67{
  photo("night3",screen,1.1-0.086*ease(t,33.65,38.8),0.37,0.53)
  grad(0,450,1266,450,col(coal,0.82),col(coal,0))
  let v=exposure(t,34.27,34.86,38.24,38.65)
  group(122,356+16*(1-v),1,v){
   box(0,0,77,6,ochre)
   label("换你验收，可以这样试",0,42,41,ochre,medium,.left,2)
   label("两张单都不填批次号，",-2,121,68,warm,serif)
   label("都会被拦住吗？",-2,227,68,warm,serif)
  }
 }else if t<41.5{
  photo("night2",screen,1.13-0.11*ease(t,38.6,41.6),0.29,0.36)
  grad(0,270,1130,300,col(coal,0.76),col(coal,0))
  let v=exposure(t,38.74,39.25,41.31,41.54)
  group(126,422+16*(1-v),1,v){
   box(0,0,78,6,ochre)
   label("我交给项目总监的任务",0,40,41,ochre,medium,.left,2)
   label("把质量管起来",-3,125,89,warm,serif,.left,2)
  }
 }else{
  photo("site",screen,1.24-0.218*ease(t,41.47,44.97),0.86,0.77)
  grad(0,0,0,565,col(coal,0.87),col(coal,0))
  let v=ramp(t,41.66,42.29)
  group(960,155+14*(1-v),1,v){
   shadow(15,2)
   label("12 月 22 日     22:27",0,0,38,ochre,medium,.middle,2)
   label("先把所有工作停下来",0,71,83,warm,serif,.middle,6)
  }
 }
 let desk = t>=15.08 && t<33.72
 grad(0,desk ? 857:700,0,1080,col(coal,0),col(coal,0.95))
 grad(0,0,0,desk ? 114:209,col(coal,0.60),col(coal,0))
 group{shadow(5,2)
 if t>=4.89 {label("老刘和他的 AI 团队",101,48,31,warm,medium,.left,1.5)}
 let corner = t<15.08 ? "AI 情境示意" : (t<23.25 ? "业务示意" : (t<28.88 ? "代码示意" : (t<33.72 ? "假设举例" : (t<38.67 ? "验收举例  /  AI 情境示意" : (t<41.5 ? "AI 情境示意" : "AI 概念图")))))
 label(corner,1817,48,30,warm,medium,.right,1.5)
 }
 if let cue=cues.last(where:{$0.t<=t}){
  group{shadow(8,3);label(cue.text,960,904,54,white,medium,.middle,1.2,1650)}
 }
 ctx.restoreGState()
}
loadPlate("night");loadPlate("industry")
for id in ["warehouse","site"] { images[id]=readImage(URL(fileURLWithPath:id+".png")) }
if CommandLine.arguments.count>1 {
 for (i,stamp) in CommandLine.arguments.dropFirst().enumerated(){
  scene(F(Double(stamp)!))
  writeImage(ctx.makeImage()!,to:URL(fileURLWithPath:String(format:"still-%02d.jpg",i)),type:.jpeg)
 }
}else{
 let raw=UnsafeRawBufferPointer(start:ctx.data!,count:1080*ctx.bytesPerRow)
 for f in 0..<1350{try autoreleasepool{scene(F(f)/30);try FileHandle.standardOutput.write(contentsOf:raw)}}
}

