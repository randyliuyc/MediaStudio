import re,json,sys
from pathlib import Path
from scipy.io.wavfile import read
import numpy as np
work=Path(sys.argv[1])
cue=json.loads((work/'cue.json').read_text())
times=json.loads((work/'male/master-times.json').read_text())
clips=sorted((work/'male/分句').glob('*.wav'))
srt=(work/'字幕.srt').read_text().strip().split('\n\n')
assert len(cue)==len(times)==len(clips)==len(srt)==18
for i,(clip,(a,b,text)) in enumerate(zip(clips,times)):
 rate,x=read(clip)
 assert rate==24000 and x.ndim==1 and x.dtype==np.float32 and np.all(np.isfinite(x)) and abs(x).max()>0
 assert round((b-a)*rate)==len(x) and text==cue[i][2]
print('18 个 24 kHz 单声道浮点 WAV，长度逐样本对齐 master-times.json，均非静音。')
rate,bed=read(work/'male/music.wav')
assert rate==48000 and len(bed)==45*rate and np.array_equal(bed,np.load(work/'male/music.npy').astype('float32'))
print('48 kHz 纯配乐 WAV 与 music.npy 转 float32 后完全相同。')
def ms(t):
 h,m,s,k=map(int,re.split('[:,]',t))
 return ((h*60+m)*60+s)*1000+k
subs=[]
for block in srt:
 _,period,txt=block.splitlines()
 start,end=map(ms,period.split(' --> '))
 subs.append((start,end,txt))
for k in range(1125):
 actual=[txt for a,b,txt in subs if a<=k*40<b]
 ref=[txt.rstrip('。，') for j,(a,b,txt) in enumerate(cue) if a-.06<=k/25<min(b+.23,cue[j+1][0]-.06 if j<17 else 45)]
 assert actual==ref,(k,actual,ref)
print('SRT 逐帧比对 film.sub 的字幕规则，1125 帧一致。')
