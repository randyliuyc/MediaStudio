from soundtools import *
from scipy.ndimage import uniform_filter1d
from pathlib import Path
def db(v):return 20*np.log10(max(1.e-9,float(v)))
def rms(x):return np.sqrt(np.mean(x**2))
def ratio(d):return 10**(d/20.)
def eq(x,f,gain,q):
 w=2*np.pi*f/S
 a=10**(gain/40);p=np.sin(w)/(2*q);b=-2*np.cos(w)
 return sig.lfilter([1+p*a,b,1-p*a],[1+p/a,b,1-p/a],x)
def shape(x):
 y=sig.sosfilt(sig.butter(2,63,'highpass',fs=S,output='sos'),x)
 y=eq(y,140,1.15,.94)
 y=eq(y,325,-.9,1.08)
 y=eq(y,2800,1.12,.94)
 y=eq(y,6900,-.55,1.21)
 y=y*ratio(-18.4)/rms(y)
 # Gentle compression with a moving energy envelope, keep phrase dynamics.
 level=np.sqrt(np.maximum(1e-8,uniform_filter1d(y*y,size=int(.074*S))))
 gain=np.minimum(1,(ratio(-15.5)/level)**.47)
 y*=uniform_filter1d(gain,size=int(.035*S))
 return y*ratio(-18.6)/rms(y)
def produce(plan,prefix):
 stems=Path('分句')
 stems.mkdir()
 out=np.zeros(S*45);last=0
 raw=[]
 for i,(file,left,right,ideal,aim,gain) in enumerate(plan):
  start,end,txt=cue[i]
  a=trim(seg(load(file),left,right))
  if i==9:a=np.concatenate([seg(a,0,.91),seg(a,1.13)])
  source=len(a)/S
  rate=source/aim if aim else 1
  a=tempo(a,rate)
  a=shape(a)*ratio(gain)
  a[:360]*=np.linspace(0,1,360);a[-510:]*=np.linspace(1,0,510)
  # 以浮点保存动态处理后的旁白，保留限幅前峰值。
  write(stems/f'{i+1:02}.wav',S,a.astype('float32'))
  pos=round(ideal*S);fin=(pos+len(a))/S
  assert pos>=last
  print(i,file,txt,'src',round(source,2),'atempo',round(rate,3),'in',ideal,'out',round(fin,3),'sub',round(start-.06,2),round(end+.23,2),'pause',round((pos-last)/S,2),'prelimiter_dB',round(db(max(abs(a))),1))
  out[pos:pos+len(a)]=a;last=pos+len(a)
  raw.append([ideal,fin,txt])
 json.dump(raw,open(prefix+'-times.json','w'),ensure_ascii=False,indent=2)
 voice=sig.resample_poly(out,2,1)
 bed=np.load('music.npy')
 write('music.wav',48000,bed.astype('float32'))
 env=uniform_filter1d(np.abs(voice),size=16000)
 bed*=1.16-.27*np.clip(env*24,0,1)
 print('vo dB',db(rms(voice)),'music dB',db(rms(bed)))
 master=(voice+bed)*1.13
 # smooth peak control before AAC conversion
 m=np.abs(master)
 master=np.sign(master)*np.where(m<.47,m,.47+.20*np.tanh((m-.47)/.20))
 write(prefix+'.wav',48000,(master*32766).astype(np.int16))
if __name__=='__main__':
 from plan import plan
 produce(plan,'master')
