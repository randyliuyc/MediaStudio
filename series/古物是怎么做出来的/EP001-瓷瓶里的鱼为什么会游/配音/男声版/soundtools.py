import numpy as np,json,sys,subprocess,re
from scipy.io.wavfile import read,write
from scipy import signal as sig
S=24000
cue=json.load(open('../cue.json'))
def load(f):
 s,x=read(f+'.wav')
 assert s==S
 if x.dtype=='int16':x=x.astype(float)/32768
 return x.astype('f')
def save(f,x):write(f+'.wav',S,(np.clip(x,-1,1)*32766).astype('int16'))
def seg(x,a=0,b=None):
 return x[round(a*S):round(b*S) if b is not None else None].copy()
def analyse(x,thresh=.025,mindur=.085):
 env=np.mean(x[:len(x)//240*240].reshape(-1,240)**2,axis=1)**.5
 mask=env<np.quantile(env,.95)*thresh
 a,b=np.nonzero(np.diff(np.r_[0,mask,0]))[0].reshape(-1,2).T/100
 return [(round(float(u),2),round(float(v),2)) for u,v in zip(a,b) if v-u>mindur]
def trim(x):
 env=np.mean(x[:len(x)//240*240].reshape(-1,240)**2,axis=1)**.5
 z=np.nonzero(env>np.quantile(env,.95)*.014)[0]
 return seg(x,max(0,z[0]/100-.035),z[-1]/100+.082)
def tempo(x,k):
 if abs(k-1)<.01:return x
 data=subprocess.check_output(['ffmpeg','-v','error','-f','f32le','-ar',str(S),'-ac','1','-i','-','-af',f'atempo={k}','-f','f32le','-'],input=np.pad(x,(0,3500)).astype('f').tobytes())
 return trim(np.frombuffer(data,dtype='f').copy())
def pitch(x):
 f=[]
 for i in range(0,len(x)-1440,480):
  w=x[i:i+1440]
  r=sig.correlate(w,w,method='fft')[1439:]
  if r[0]<.8:continue
  j=np.argmax(r[115:342])+115
  if r[j]>.5*r[0] and j not in (115,341):f.append(S/j)
 return np.round(np.quantile(f,[.1,.5,.9])) if f else []
if __name__=='__main__':
 for f in sys.argv[1:]:
  x=load(f[:-4])
  print(f,round(len(x)/S,2),'voiced',round(len(trim(x))/S,2),'pitch',pitch(x),'pauses',analyse(x))
