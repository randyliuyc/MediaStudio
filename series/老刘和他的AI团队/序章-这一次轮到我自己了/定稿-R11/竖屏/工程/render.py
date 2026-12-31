import ctypes as ct,sys,csv,av,numpy as np,subprocess as sp,time,os
from pathlib import Path
from PIL import Image,ImageDraw
video='母版/序章·R11·1080p.mp4'
dst='序章·这一次轮到我自己了·R11·竖屏1080p.mp4'
render=ct.CDLL('工程/libv.dylib').portrait
render.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int]
render.restype=None
mode=sys.argv[1]
check=[list(map(int,r[1:4])) for r in list(csv.reader(open('母版/复审/逐镜提示与边界.csv',encoding='utf-8-sig')))[1:]]
assert len(check)==117
def photos(k):
 return any(a<=k<b for a,b in [(113,316),(376,499),(658,1075),(1372,1447),(2483,2698),(5957,6058),(8324,8470),(8587,8815),(11608,11763),(11837,11927),(12122,12374),(12662,12824),(13053,13236),(14341,14451),(14556,14805)])
class Source:
 def __init__(self,file):
  self.file=av.open(file)
  self.tr=self.file.streams.video[0]
  self.tr.thread_count=4
  self.tr.thread_type='FRAME'
  self.n=-999
 def read(self,k):
  if self.n+36<k or self.n>=k:
   self.file.seek(int(k/30/self.tr.time_base),stream=self.tr,backward=True)
   self.it=self.file.decode(self.tr);self.n=-1
  while self.n<k:
   f=next(self.it)
   self.n=round(f.pts*f.time_base*30)
  assert self.n==k,(self.n,k)
  return np.ascontiguousarray(f.reformat(format='bgra',src_colorspace='ITU709').to_ndarray())
reader=Source(dst if mode=='final' else video)
buf=np.empty((1920,1080,4),np.uint8)
def frame(k):
 if mode=='final':return reader.read(k)
 src=reader.read(k) if photos(k) else None
 render(buf.ctypes.data,src.ctypes.data if src is not None else None,k)
 return buf
def sheet(keys,name,num=8,w=170):
 h=round(w*16/9)
 im=Image.new('RGB',(w*num,(h+20)*((len(keys)+num-1)//num)),(25,48,51));d=ImageDraw.Draw(im)
 for i,k in enumerate(keys):
  a=frame(k)
  pic=Image.frombytes('RGB',(1080,1920),a,'raw','BGRX').resize((w-3,h),Image.Resampling.LANCZOS)
  x=i%num*w;y=i//num*(h+20);im.paste(pic,(x,y))
  d.text((x+3,y+h+2),'%02d:%02d  f%d'%(k//1800,k//30%60,k))
 im.save('检查/'+name+'.jpg',quality=93)
if mode=='samples':
 sheet([int(k) for k in sys.argv[2:]],mode,4,280)
elif mode in ('check','final'):
 keys=[n[1] for n in check]
 for i in range(3):sheet(keys[40*i:40*i+40],mode+str(i),8,164)
elif mode in ('clip','full'):
 a,b=(int(sys.argv[2]),int(sys.argv[3])) if mode=='clip' else (0,15045)
 args=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','1080x1920','-framerate','30','-i','-']
 if a:args+=['-ss',str(a/30),'-t',str((b-a)/30)]
 args+=['-i',video,'-map','0:v','-map','1:a','-c:a','copy' if a==0 else 'aac','-c:v','libx264','-preset','veryfast','-crf','14','-threads','6','-g','60','-bf','0','-profile:v','high','-level','4.1','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-color_range','tv','-movie_timescale','240000','-video_track_timescale','30000','-metadata','title=老刘的 AI 团队 · 序章 · 这一次，轮到我自己了','-movflags','+faststart',dst if mode=='full' else '检查/试片.mp4']
 proc=sp.Popen(args,stdin=sp.PIPE)
 start=time.time()
 for k in range(a,b):
  proc.stdin.write(frame(k).data)
  if (k-a)%450==0:print(k,round(time.time()-start,2),flush=True)
 proc.stdin.close()
 if proc.wait():raise RuntimeError('encoder')
 print(b,round(time.time()-start,2))
