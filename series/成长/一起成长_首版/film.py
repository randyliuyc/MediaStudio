from pathlib import Path
from functools import lru_cache
import glob,sys,json,subprocess
import cv2 as cv
import numpy as np
from PIL import Image,ImageFont,ImageDraw,ImageFilter
from master import time
cv.setNumThreads(5)
W,H,F=1080,1920,29
N=round(78.89*F)
sources=Path('../20261222')
subs=[(time(a),time(b),s) for a,b,s in json.load(open('字幕.json'))]
sans=glob.glob('/System/Library/AssetsV2/*Font*/*/AssetData/PingFang.ttc')[0]
song='/System/Library/Fonts/Supplemental/Songti.ttc'
def ease(x):
 x=min(1,max(0,x));return x*x*(3-2*x)
def ramp(x):return min(1,max(0,x))
def c(a,b,t):return a+(b-a)*t
def warm(im):
 x=np.arange(256)
 lut=np.array([np.interp(x,[0,52,136,225,255],y) for y in ([9,55,134,218,249],[7,56,139,224,252],[7,58,145,231,255])],np.uint8).T.copy().reshape(1,256,3)
 return cv.LUT(im,lut)
@lru_cache(None)
def photo(key):return warm(cv.imread(str(next(sources.glob(key+'*.jpg')))))
cap=cv.VideoCapture(str(next(sources.glob('*.mp4'))))
def video(t):
 i=max(0,min(608,round(t*F)))
 if int(cap.get(cv.CAP_PROP_POS_FRAMES))!=i:cap.set(cv.CAP_PROP_POS_FRAMES,i)
 ok,img=cap.read()
 if not ok:raise RuntimeError(i)
 return warm(img)
def crop(img,x,y,width,w=W,h=H):
 # coordinates in the source, normalized to 760px long side
 u=max(img.shape[:2])/760
 s=w/(width*u)
 a=np.array([[s,0,w/2-x*u*s],[0,s,h/2-y*u*s]])
 return cv.warpAffine(img,a,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
@lru_cache(None)
def paper(key):
 im=photo(key)
 if key=='894':im=im[500:1050]
 a=cv.GaussianBlur(cv.resize(im,(72,128)),(0,0),12)
 a=cv.resize(a,(W,H))
 a=cv.addWeighted(a,.36,np.full_like(a,(21,28,36)),.64,0)
 return a
def album(key,x,y,sw,ww,hh,ypos=890):
 fr=paper(key).copy()
 a=(W-ww)//2;b=ypos-hh//2
 cv.rectangle(fr,(a-10,b-10),(a+ww+9,b+hh+9),(218,235,247),-1)
 fr[b:b+hh,a:a+ww]=crop(photo(key),x,y,sw,ww,hh)
 return fr
@lru_cache(None)
def label(s,z,face,spacing=0):
 f=ImageFont.truetype(sans if face==7 else song,z,index=face)
 assert f.getname()[0] in ('Songti SC','PingFang SC')
 w=int(f.getlength(s)+spacing*(len(s)-1))+84
 im=Image.new('L',(w,2*z+64))
 d=ImageDraw.Draw(im)
 if not spacing:d.text((w/2,im.height/2),s,255,font=f,anchor='mm',stroke_width=1)
 else:
  x=42
  for char in s:
   d.text((x,im.height/2),char,255,font=f,anchor='lm',stroke_width=1)
   x+=f.getlength(char)+spacing
 shade=im.filter(ImageFilter.GaussianBlur(8))
 bg=im.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
 return np.asarray(im),cv.addWeighted(np.asarray(shade),1.35,np.asarray(bg),.45,0)
def draw(frame,s,y,z,face,alpha=1,spacing=0,color=(229,245,255)):
 if alpha<=.001:return
 a,b=label(s,z,face,spacing)
 h,w=a.shape
 x=(W-w)//2;y=int(y-h/2)
 assert x>=0 and y>=0 and y+h<=H,s
 roi=frame[y:y+h,x:x+w]
 def blend(a,col,shift=0):
  mask=np.roll(a,shift,axis=0)[:,:,None].astype('float32')*(alpha/255)
  roi[:]=roi*(1-mask)+np.array(col,dtype='float32')*mask
 blend(b*.69,(7,13,21),4);blend(a,color)
@lru_cache(None)
def shadow(top,sub):
 y=np.arange(H)
 m=1-np.clip((y-1220)/370,0,1)*.48*sub-np.clip((870-y)/600,0,1)*.56*top
 return np.repeat(np.float32(m[:,None]),W,axis=1)
def darken(fr,top=0,sub=1):
 return cv.multiply(fr,cv.merge([shadow(top,sub)]*3),dtype=cv.CV_8U)
# cutting points and dissolve lengths in final seconds
scenes=[
 (0,0,'look'),(6.18,.50,'room'),(9.92,.35,'intro'),(16.6,.37,'parachute'),(21.4,.38,'ball'),(24.94,.37,'rings'),
 (28.62,.17,'class'),(42.83,.38,'lunch'),(49.75,.4,'spoon'),(54,.44,'medal'),(66.13,.6,'close'),(69.26,.42,'group'),(71.03,.54,'together')]
def scene(i,t):
 start,_,s=scenes[i]
 end=scenes[i+1][0] if i+1<len(scenes) else N/F
 p=ramp((t-start)/(end-start));p=.55*p+.45*ease(p)
 if s=='look':return crop(photo('872'),209,382+10*p,399-53*p)
 if s=='room':return crop(photo('872'),83+22*p,132,146)
 if s=='intro':return crop(video(t-9.92),221+13*p,397,374)
 if s=='parachute':return crop(photo('b16'),166-32*p,366,316-62*p)
 if s=='ball':return album('0bd',379,285,759-24*p,1004,752)
 if s=='rings':return album('78d',450,285,495-24*p,1004,1130)
 if s=='class':return crop(video(t-28.62+6.92),np.interp(p,[0,.18,.41,.61,.79,1],[237,239,280,279,250,234]),410,291)
 if s=='lunch':return crop(photo('a9f'),212-42*p,379-24*p,415-77*p)
 if s=='spoon':return crop(photo('a9f'),314+18*p,467+10*p,220-36*p)
 if s=='medal':
  k=ease((t-54)/6.1)
  return crop(photo('da4'),246-12*k,339+7*k,368-86*k+10*ease((t-62)/4))
 if s=='close':return album('78d',429+6*p,225,381-28*p,1004,988)
 if s=='group':return album('894',235,350,263-31*p,1004,756)
 if s=='together':return album('78d',443,282,457-15*p,1004,1240,843)
def frame(t):
 i=max(i for i,(a,d,s) in enumerate(scenes) if t>=a-d/2)
 a,d,s=scenes[i]
 fr=scene(i,t)
 if d and t<a+d/2:
  k=ease((t-a)/d+.5)
  fr=cv.addWeighted(scene(i-1,t),1-k,fr,k,0)
 if t<6.43:
  fr=cv.addWeighted(fr,1-ease((6.43-t)/.5),darken(fr,1,0),ease((6.43-t)/.5),0)
  fr=darken(fr)
  k=ease((t-1.15)/.96)*ease((6.08-t)/.64)
  draw(fr,'一起成长',298+round(15*(1-k)),126,1,k,18)
  draw(fr,'那天，我走进了你的幼儿园',455,48,6,ease((t-2.24)/.8)*ease((6.08-t)/.64),3)
 elif t<29.01 or 42.44<t<71.3:
  k=ease((29.01-t)/.4) if t<29 else ease((t-42.44)/.45)*ease((71.3-t)/.55)
  fr=cv.addWeighted(fr,1-k,darken(fr),k,0)
 if t<70.93:
  for a,b,txt in subs:
   if a<=t<b:
    draw(fr,txt,1675 if 54<t<66.13 else 1585,60,7,min(1,(t-a)*13,(b-t)*13))
    break
 else:
  k=ease((t-72.6)/4.6)
  fr=cv.addWeighted(fr,1-.72*k,np.full_like(fr,(12,16,20)),.72*k,0)
  draw(fr,'你在学习长大。',1556,63,1,ease((t-71.12)/.56),3)
  draw(fr,'我在学习做妈妈。',1664,63,1,ease((t-73.58)/.72),3)
  draw(fr,'《一起成长》',1055,83,1,ease((t-76.33)/.68),5)
  if t>78.43:fr=cv.convertScaleAbs(fr,alpha=ease((78.9-t)/.47))
 return fr
if __name__=='__main__':
 if 'proof' in sys.argv:
  times=[.7,3.35,5.6,8,11,13,16.96,20.6,22,24.5,26,28.1,31,35,38,42.3,43.3,48,50.6,53.5,54.5,59,63,66.8,69.8,71.5,72.8,74.7,76.25,77.8]
  for j in range(3):
   pics=[cv.resize(frame(t),(252,448),interpolation=cv.INTER_AREA) for t in times[j*10:j*10+10]]
   cv.imwrite('work/proof%d.jpg'%j,np.vstack([np.hstack(pics[:5]),np.hstack(pics[5:])]))
 else:
  cmd='ffmpeg -hide_banner -loglevel error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 29 -i - -i 终混.wav -vf scale=out_color_matrix=bt709:out_range=tv -pix_fmt yuv420p -c:v libx264 -crf 17 -preset fast -profile:v high -level 4.1 -g 58 -color_primaries bt709 -colorspace bt709 -color_trc bt709 -c:a aac -b:a 192k -movflags +faststart'.split()
  proc=subprocess.Popen(cmd+['《一起成长》首版.mp4'],stdin=subprocess.PIPE)
  for j in range(N):
   proc.stdin.write(frame(j/F).tobytes())
   if j%145==0:print(j/F,flush=True)
  proc.stdin.close()
  assert proc.wait()==0
