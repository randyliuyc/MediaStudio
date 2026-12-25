import json,subprocess,numpy as np
from scipy.io.wavfile import read,write
def time(t):
 if t<=30.18:return t/1.045
 if t<=44.18:return 30.18/1.045+t-30.18
 return 30.18/1.045+14+(t-44.18)/1.045
if __name__=='__main__':
 R,x=read('混音.wav')
 k=round(R*30.18);l=round(R*44.18)
 def tempo(x):
  if len(x)<100:return x
  cmd='ffmpeg -loglevel error -f f32le -ar 48000 -ac 2 -i - -af atempo=1.045 -f f32le -'.split()
  y=np.frombuffer(subprocess.check_output(cmd,input=np.ascontiguousarray(x).tobytes()),np.float32).reshape(-1,2).copy()
  y[:480]*=np.linspace(0,1,480)[:,None];y[-480:]*=np.linspace(1,0,480)[:,None]
  return y
 y=np.concatenate([tempo(x[:k]),x[k:l],tempo(x[l:])])
 print(len(y)/R)
 write('终混.wav',R,y)
 def stamp(t):
  ms=round(time(t)*1000)
  return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
 with open('一起成长.srt','w') as out:
  for i,(a,b,s) in enumerate(json.load(open('字幕.json'))):print(i+1,stamp(a)+' --> '+stamp(b),s+'\n',sep='\n',file=out)
