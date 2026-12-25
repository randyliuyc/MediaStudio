from PIL import Image, ImageDraw, ImageFont,ImageFilter,ImageCms
import numpy as np, cv2, math, io,resvg_py,glob,json,sys,subprocess
from functools import lru_cache
from math import sin,cos,pi
cv2.setNumThreads(3)
W,H=1080,1920
gold='#eccb87';ivory='#fff5db';blue='#102743';jade='#a5ded2'
def grad(id,colors,v=False):
 return '<linearGradient id="'+id+'" '+('x2="0" y2="1"' if v else '')+'>'+''.join(f'<stop offset="{i/(len(colors)-1)}" stop-color="#{c}"/>' for i,c in enumerate(colors))+'</linearGradient>'
defs=grad('navy',['09162b','1b3961','285081','183762','0e2646','081a30','193a63'])+grad('g',['976233','f6dca2','fee7a9','c28b43','ffdf9c','ae7536'])+grad('sea',['376970','a6d4bd','f1ebbd','bfdcc1','7bb4ac','275560'])+grad('red',['922116','e6471d','ff8738','ffd789','fee1ad'],1)+grad('fin',['fdce91','fa672e','b12914'])+grad('deep',['061326','1d3964','294870','122747','07172e'],1)
def svg(w,h,s,scale=1):
 doc=f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(w*scale)}" height="{int(h*scale)}" viewBox="0 0 {w} {h}"><defs>{defs}</defs>{s}</svg>'
 return Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=doc,skip_system_fonts=True))).convert('RGBA')
def path(d,f='none',s='none',w=1):
 return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
def group(a,tf,op=1):return f'<g transform="{tf}" opacity="{op}">{a}</g>'
def circle(x,y,r,c):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
def blossom(n=8,s=gold):
 p=path('M0 -7 Q-17 -21 0 -38 Q17 -21 0 -7Z','none',s,1.8)+path('M0 -9Q-5 -14 0 -25 Q5 -14 0 -9',s)
 return ''.join(group(p,f'rotate({360*i/n})') for i in range(n))+circle(0,0,6,s)
vine=path('M0 0 C120 24 139 -120 58 -104 C2 -92 56 -31 73 -70 M100 -77Q148 -132 186 -85 M93 -28 Q150 -55 166 -4','none',gold,2.6)+path('M21 0 Q-1 -26 -40 -20 Q-19 5 21 0 M90 -23Q120 -11 103 20 Q83 6 90 -23 M128 -102 Q146 -146 173 -132 Q151 -102 128 -102 M52 -99 Q39 -134 12 -131 Q20 -105 52 -99',gold)+group(blossom(),'translate(185 -84) scale(.72)')
fish=path('M-48 5 C-120 8 -99 -94 -219 -91 C-166 -70 -199 -51 -155 -33 Q-195 -51 -226 -34 Q-182 -29 -169 4 C-148 45 -95 32 -48 5Z','url(#fin)','#902711',2)+path('M-49 4Q-116 3 -154 75Q-189 139 -253 107 Q-212 98 -197 67 Q-219 78 -238 67 Q-204 60 -187 35 Q-161 -10 -49 4Z','url(#fin)','#ab3721',2)
for i in range(1,8):
 fish+=path(f'M-60 5 C-131 {22-i*5} -124 {-75+i*11} {-200+i*5} {-85+i*10} M-60 5Q-153 {i*4-11} -180 {33+6*i} Q-198 {63+6*i} -225 {66+6*i}','none','#ffc685',1.4)
fish+=path('M-53 -14 Q-55 -45 -93 -57 C-65 -54 -41 -108 10 -102 Q50 -98 69 -51Z','url(#fin)','#b94919',2)
for j in range(8):fish+=path(f'M{j*12-66} -40q10 -27 {j*2-15} {-18-4*j}', 'none','#ffc586',1.6)
fish+=path('M-77 4 C-37 -14 -34 -64 42 -73 C97 -81 154 -42 157 -5 Q173 -1 155 6 Q162 11 148 15 C113 69 34 82 -21 39 Q-42 19 -77 13Z','url(#red)','#ad3b13',2.8)
for j in range(-4,5):
 for k in range(6):
  x=65-19*k+abs(j%2)*9;y=j*14
  if x<-42+abs(y)*1.25:continue
  fish+=path(f'M{x} {y-10} q-20 10 0 20','none','#bc451f',1.45)+path(f'M{x+1} {y-8}q-14 8 0 16','none','#ffd694',1.3)
fish+=path('M110 -60C57 -58 50 32 103 49 Q149 31 155 4 Q149 -40 110 -60','url(#red)','#b3311c',2)+path('M84 15 C53 64 19 82 -17 86 Q21 62 20 39 Q40 9 84 15','url(#fin)','#a3481c',2)
for j in range(5):fish+=path(f'M75 18 Q{30+j*5} 34 {5+8*j} {75-j*4}','none','#ffca84',1.9)
fish+=circle(119,-16,22,'#ac2c13')+circle(119,-16,18,'#fadc90')+circle(121,-16,13,'#241f23')+circle(126,-22,4,'white')+path('M137 6 Q153 3 157 6 M85 -40 Q70 -9 89 6','none','#8e2810',2.3)
def sprig(x,y,a,z,c):
 s=path('M0 0 Q-60 -102 4 -270','none',c,3)
 for i in range(1,10):
  u=i/10;X=-120*u*(1-u)+4*u*u;Y=-204*u-66*u*u
  s+=group(path('M0 0Q-41 -43 -20 -76 Q-16 -34 0 0 M0 0 Q0 -50 55 -65Q25 -17 0 0',c),f'translate({X} {Y}) rotate({i*4-26})')
 return group(s,f'translate({x} {y}) rotate({a}) scale({z})',.77)
def texture():
 s=''
 for i in range(4):
  x=790+i*1580
  s+=sprig(x-450,860,18,1.65,'#367961')+sprig(x-370,860,-26,1.25,'#316764')+sprig(x+250,890,-24,1.30,'#468c72')+sprig(x+335,870,9,1.1,'#4d7960')+sprig(x-709,-40,167,1.60,'#487e6b')
  for u,v in [(-180,160),(190,630),(647,427),(-648,535),(350,165)]:
   s+=group(blossom(5,'#d0856c'),f'translate({x+u} {v}) scale(.57)')
  s+=group(fish,f'translate({x+40} 401) rotate(-9) scale(1.29)')
 return np.asarray(svg(6320,820,s))
tex=texture()
def mapping(w,h,r):
 xx=np.arange(w,dtype='f')[None,:]-w/2
 return np.broadcast_to(790+np.arcsin(np.clip(xx/r,-1,1))*6320/(2*pi),(h,w)).copy(),np.broadcast_to(np.arange(h,dtype='f')[:,None]*(820/h),(h,w)).copy()
def spin(tex,m,phase):
 return Image.fromarray(cv2.remap(tex,m[0]-np.float32(phase*6320/(2*pi)),m[1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP))
def bg(c1,c2):
 y,x=np.mgrid[0:H,0:W];r=np.clip((((x-500)/780)**2+((y-840)/1150)**2)**.5,0,1)[:,:,None]
 return Image.fromarray(np.uint8(np.array(c1)*(1-r)+np.array(c2)*r+np.random.default_rng(4).normal(0,1,(H,W,1))))
back=bg([36,69,84],[6,18,33])
def macro_setup():
 win='M540 456 C598 456 653 484 673 547 C773 537 853 601 850 708 C979 766 981 1010 851 1090 C861 1200 769 1255 675 1251 C626 1371 454 1371 405 1251 C311 1255 219 1200 229 1090 C99 1010 101 766 230 708 C227 601 307 537 407 547 C427 484 482 456 540 456Z'
 outer='<rect width="1080" height="1920" fill="url(#deep)"/>'
 for x,a in [(0,1),(1080,-1)]:
  for y,b in [(315,1),(1480,-1)]:
   outer+=group(group(vine,'translate(0 260) scale(2.45)')+group(vine,'translate(170 1070) rotate(-90) scale(2.8)')+group(blossom(),'translate(90 98) scale(2.2)'),f'translate({x} {y}) scale({a} {b})',.68)
 outer+=path(win,'none','#030e1c',52)+path(win,'none','url(#g)',42)+path(win,'none','#8e5d2f',28)+path(win,'none','url(#g)',24)+path(win,'none','#173248',16)
 cover=svg(W,H,outer)
 m=svg(W,H,path(win,'white')).getchannel('A')
 shadow=m.filter(ImageFilter.GaussianBlur(26)).point(lambda x:max(0,245-x))
 inn=svg(W,H,'<rect x="50" y="390" width="980" height="1020" fill="url(#sea)"/>')
 return cover,m,shadow,inn,mapping(970,1000,856)
mo,mm,ms,mi,mmap=macro_setup()
def macro(angle):
 a=mi.copy()
 a.alpha_composite(spin(tex,mmap,angle),(55,400))
 a.paste((5,26,32,255),mask=ms)
 return Image.composite(a,mo,mm).convert('RGB')
