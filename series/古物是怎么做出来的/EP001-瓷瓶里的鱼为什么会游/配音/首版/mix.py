import numpy as np, json,subprocess as sp
from scipy.io.wavfile import write
S=48000
vo=np.zeros(S*45)
lines=json.load(open("lines.json"));cue=[]
for i,(t,line) in enumerate(lines):
 x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',f'v{i}.aiff','-ar',str(S),'-f','f32le','-']),dtype='f')
 j=np.nonzero(abs(x)>.003)[0];x=x[max(0,j[0]-1200):j[-1]+3600]
 k=int(t*S);dur=len(x)/S;end=t+dur
 print(i,round(t,2),round(end,2),round(lines[i+1][0]-end if i+1<len(lines) else 45-end,2),line)
 x=x*.113/np.mean(x**2)**.5
 vo[k:k+len(x)]+=x
 cue.append([t,end,line])
json.dump(cue,open("cue.json","w"),ensure_ascii=False,indent=1)
write("vo.wav",S,vo.astype('f'))
