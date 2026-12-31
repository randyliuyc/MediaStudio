from pathlib import Path
import av,hashlib,csv,subprocess as sp,re,json,sys
from PIL import Image,ImageDraw
import numpy as np
root=Path('检查')
src=Path('母版/序章·R11·1080p.mp4')
out=Path('序章·这一次轮到我自己了·R11·竖屏1080p.mp4')
def digest(f):
 with f.open('rb') as h:
  return hashlib.sha256(h.read()).hexdigest()
def audio(f):
 return sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(f),'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-']).decode().strip()
def text(f):
 r=[]
 for b in f.read_text(encoding='utf-8-sig').strip().split('\n\n'):
  i,t,*lines=b.splitlines()
  r.append((int(i),t,re.sub(r'\s','',''.join(lines))))
 return r
assert digest(src)=='22277a3de2a8f00e8f51c1c034e88a3b58c0a42eb05734ec20a9d030091b461c'
sound=audio(out)
assert sound==audio(src)
captions=text(out.with_suffix('.srt'))
assert len(captions)==116 and captions==text(Path('母版/序章·R11.srt'))
print('AAC stream identical',sound,'116 timed captions identical (whitespace removed)',flush=True)
meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,duration,r_frame_rate,channels,sample_rate,pix_fmt,color_space,level,start_time,codec_type','-of','json',str(out)]))
v,a=meta['streams']
assert (v['width'],v['height'],v['nb_frames'],v['r_frame_rate'],v['codec_name'],v['pix_fmt'])==(1080,1920,'15045','30/1','h264','yuv420p')
assert (a['codec_name'],a['sample_rate'],a['channels'])==('aac','48000',2)
for s in (v,a):assert float(s['duration'])==501.5 and float(s['start_time'])==0
checks=[list(map(int,r[1:4])) for r in list(csv.reader(open('母版/复审/逐镜提示与边界.csv',encoding='utf-8-sig')))[1:]]
assert checks[0][0]==0 and checks[-1][2]==15044 and len(checks)==117
assert all(x[-1]+1==y[0] for x,y in zip(checks,checks[1:]))
points={k for r in checks for k in r}
hero=[56,1548,2144,3573,4927,6670,7526,8920,10621,11917,12036,13700,14012,14965]
points.update(hero)
montage={}
for k in (448,1198,4773,4811,4880,5657,6761,8977,9585,12009,12197,12270,13643):
 points.update(range(k-8,k+9))
with av.open(str(out)) as film:
 tr=film.streams.video[0];tr.thread_count=4;tr.thread_type='FRAME'
 for k,f in enumerate(film.decode(tr)):
  assert f.pts*f.time_base*30==k
  if k in points:
   frame=f.reformat(width=390,height=694,format='rgb24',src_colorspace='ITU709',interpolation='LANCZOS').to_image()
   montage[k]=frame
   assert np.asarray(frame).std()>5, k
assert k==15044 and len(montage)==len(points)
def sheet(keys,name,cols,w,h,mt=31):
 rows=(len(keys)+cols-1)//cols
 im=Image.new('RGB',((w+12)*cols+12,(h+mt)*rows+12),(19,39,43))
 pen=ImageDraw.Draw(im)
 for i,k in enumerate(keys):
  x=12+i%cols*(w+12);y=12+i//cols*(h+mt)
  im.paste(montage[k].resize((w,h),Image.Resampling.LANCZOS),(x,y))
  pen.text((x,y+h+3),'%02d:%02d  /  %05d'%(k//1800,k//30%60,k),fill=(221,232,222),font_size=mt*0.57)
 im.save(name,quality=93,subsampling=0)
for i in range(0,len(checks),12):
 sheet([k for j in checks[i:i+12] for k in j],root/('逐镜%02d.jpg'%(1+i//12)),9,148,263,21)
sheet([56,1548,3573,4927,6670,8920,10621,12036,13700,14965],'序章·竖屏画面选览.jpg',5,316,562)
with (root/'对时表.csv').open('w',encoding='utf-8-sig') as file:
 writer=csv.writer(file);writer.writerow(['检查段','R11首帧=竖屏首帧','中帧','末帧','首时刻秒','尾止秒（不含）','缩览'])
 for i,(start,mid,end) in enumerate(checks):writer.writerow([i+1,start,mid,end,round(start/30,4),round((end+1)/30,4),'逐镜%02d.jpg'%(1+i//12)])
meta.update({'sha256':digest(out),'srt_sha256':digest(out.with_suffix('.srt')),'source_sha256':digest(src),'AAC_payload':sound,'frames_pts_checked':k+1,'ranges':len(checks),'probed_images':len(montage),'captions':len(captions)})
(root/'核验.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
print(json.dumps(meta,ensure_ascii=False))
