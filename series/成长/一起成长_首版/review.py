from pathlib import Path
import subprocess,cv2 as cv,json,numpy as np
from master import time
movie=Path('《一起成长》首版.mp4')
def ff(*args):return subprocess.check_output(args,text=True)
metadata=ff('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(movie))
Path('work/probe.json').write_text(metadata)
video,audio=json.loads(metadata)['streams']
for stream in (video,audio):
 print([stream.get(k) for k in 'codec_name width height pix_fmt r_frame_rate duration channels sample_rate nb_frames'.split()])
assert (video['codec_name'],video['width'],video['height'],video['pix_fmt'],audio['codec_name'])==('h264',1080,1920,'yuv420p','aac')
assert abs(float(video['duration'])-float(audio['duration']))<.04
data=movie.read_bytes()
assert 0<data.index(b'moov')<data.index(b'mdat')
print(len(data),'bytes. Faststart OK')
subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(movie),'-map','0:v','-map','0:a','-f','null','-'],check=True)
print('Full decode OK')
subs=json.load(open("字幕.json"))
assert all(a<b and (not i or a>=subs[i-1][1]) for i,(a,b,_) in enumerate(subs))
pts=[time((a+b)/2) for a,b,s in subs]+[30,32,34.8,39,42.32]+[6.18,9.92,16.6,21.4,24.94,28.62,42.83,49.75,54,66.13,69.26,71.03]+[0,2.5,29.01,38,42.77,52.3,60.6,73,74,76.44,78.35,78.8]
cap=cv.VideoCapture(str(movie));frames={}
targets={round(t*29) for t in pts}
for j in range(int(video['nb_frames'])):
 assert cap.grab()
 if j in targets:
  ok,im=cap.retrieve();assert ok
  frames[j]=cv.resize(im,(198,352),interpolation=cv.INTER_AREA)
for k in range(5):
 pics=[frames[round(29*t)] for t in pts[k*12:k*12+12]]
 cv.imwrite('work/q%d.jpg'%k,np.vstack([np.hstack(pics[:6]),np.hstack(pics[6:])]))
