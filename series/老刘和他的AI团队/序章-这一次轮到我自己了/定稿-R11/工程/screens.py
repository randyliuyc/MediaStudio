"""原片三处画面合成。仅使用归档的场记、原有头像、字库和锁定字幕。"""
import hashlib,json
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageOps
from sources import ASSETS as MEDIA,P,np
from check_subtitles import read_srt

HERE=MEDIA
WHITE="#f9f9f4"
INK="#0f2e3e"
SIZE=W,H=1920,1080
TEAM="韩信 萧何 张择端 宋慈 李冰 张良 桑弘羊 苏轼 司马光".split()
SCREEN_SIZE=(630,820)
RETURN_FIRST=11987
CORNERS={'night1':((1508,235),(1879,116),(1827,842),(1465,741))}
CUES=read_srt(P/'序章·R11.srt',501500)

@lru_cache(maxsize=2)
def fit(name):
    if name=='B3':
        im=Image.open(MEDIA/'场记B.png').convert('RGB')
        w,h=im.width/2,im.height/2
        im=im.crop((3,round(h+3),round(w-3),round(2*h-3)))
    else:
        im=Image.open(MEDIA/(name+'.png')).convert('RGB')
    return ImageOps.fit(im,SIZE,Image.Resampling.LANCZOS)

def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()

@lru_cache(maxsize=45)
def font(size, kind="Medium"):
    filename = "SourceHanSerifCN-Heavy.otf" if kind=="Song" else f"SourceHanSansCN-{kind}.otf"
    return ImageFont.truetype(HERE/"字体"/filename,size)

def text(d, pos, word, size=54, fill=WHITE, kind="Medium", anchor="mm"):
    d.text(pos,word,font=font(size,kind),fill=fill,anchor=anchor)

def ease(value):
    u=min(1.,max(0.,value))
    return u*u*(3-2*u)

def push(im, zoom=1., anchor=(.5,.5)):
    if zoom==1:
        return im.copy()
    delta=(W-W/zoom,H-H/zoom)
    x,y=delta[0]*anchor[0],delta[1]*anchor[1]
    return im.transform(SIZE,Image.Transform.EXTENT,(x,y,W-delta[0]+x,H-delta[1]+y),
                        Image.Resampling.BICUBIC)

@lru_cache(maxsize=1)
def ramp():
    alpha=np.zeros((145,W,4),np.uint8)
    alpha[:,:,:3]=(9,40,54)
    alpha[:,:,3]=(229*np.linspace(0,1,145)**1.16).astype(np.uint8)[:,None]
    return Image.fromarray(alpha)

def captions(im,lines,photo,gradient=True):
    if photo and gradient:
        layer=ramp()
        im.paste(layer,(0,935),layer)
    d=ImageDraw.Draw(im)
    if lines:
        breaks=(991,) if len(lines)==1 else (958,1023)
        for y,line in zip(breaks,lines,strict=True):
            assert d.textlength(line,font=font(54))<=1770,line
            text(d,(960,y),line,54,WHITE if photo else INK)
    return im

@lru_cache(maxsize=1)
def portraits():
    metadata=json.loads((MEDIA/"头像来源.json").read_text())
    art=[]
    for name in TEAM:
        path=MEDIA/"头像"/(name+".png")
        assert sha(path)==metadata[name]["SHA256"]
        im=ImageOps.fit(Image.open(path).convert("RGB"),(119,119),Image.Resampling.LANCZOS)
        art.append((im,ImageOps.grayscale(im).convert("RGB")))
    return art

def interface(frame,mode):
    screen=Image.new("RGB",SCREEN_SIZE,"#203245")
    d=ImageDraw.Draw(screen)
    d.rectangle((0,0,630,85),fill="#314b60")
    text(d,(36,44),"AI 团队",43,"#e6f4ee","Bold","lm")
    if mode=="return":
        elapsed=frame-RETURN_FIRST
    else:
        elapsed=-1000
    for i,(name,(color,gray)) in enumerate(zip(TEAM,portraits(),strict=True)):
        x,y=51+(i%3)*184,108+(i//3)*166
        faded=ease((elapsed - (14+i*7))/17)
        d.rounded_rectangle((x-15,y-7,x+135,y+150),15,fill="#243a4a",outline="#466375",width=3)
        face=Image.blend(color,Image.blend(gray,Image.new("RGB",gray.size,"#17212c"),.75),faded)
        screen.paste(face,(x,y))
        text(d,(x+60,y+135),name,24,"#d5e1e3" if faded<.7 else "#78858c")
    d.rounded_rectangle((35,627,592,787),19,fill="#192b38",outline="#536f7b",width=3)
    if mode=="return":
        d.rounded_rectangle((79,672,162,739),17,fill="#4f9b82",outline="#83d1b5",width=4)
        d.ellipse((101,699,112,709),fill="#e1ffe7")
        d.ellipse((128,699,139,709),fill="#e1ffe7")
        label = "项目审查" if frame>=12109 else "一个助手"
    elif mode=="ready":
        label="准备输入"
    else:
        label="多个窗口"
    text(d,(199 if mode=="return" else 62,707),label,50,"#f2f2e1","Bold","lm")
    if mode=="ready":
        d.rectangle((276,680,281,729),fill="#9fcab8")
    return screen.convert("RGBA")

@lru_cache(maxsize=2)
def perspective(name):
    basis=[]; target=[]
    for (x,y),(u,v) in zip(CORNERS[name],((0,0),(629,0),(629,819),(0,819)),strict=True):
        basis.extend(((x,y,1,0,0,0,-x*u,-y*u),(0,0,0,x,y,1,-x*v,-y*v)))
        target.extend((u,v))
    return tuple(np.linalg.solve(basis,target))

@lru_cache(maxsize=5)
def with_screen(name,mode,frame):
    im=fit(name).copy()
    src=interface(frame,mode)
    # Keep the panel's native photographic level; reduce panel saturation gently.
    level=Image.new("RGB",src.size,"#202932")
    src=Image.blend(src.convert("RGB"),level,.11).convert("RGBA")
    panel=src.transform((W,H),Image.Transform.PERSPECTIVE,perspective(name),Image.Resampling.BICUBIC)
    im.paste(panel,(0,0),panel)
    return im

def screen_frame(k):
    if k<8815:
        im=fit("B3").copy()
    elif k<11763:
        im=push(with_screen("night1","work",0),1+.013*ease((k-11688)/75),(.58,.52))
    else:
        i=k-12122
        im=push(with_screen("night1","return",11987+min(i,130)),
                1.022+.105*ease(i/251),(.91,.48))
    lines=next((text for a,b,text in CUES if a*30<=k*1000<b*30),())
    return captions(im,lines,True).tobytes("raw","BGRX")
