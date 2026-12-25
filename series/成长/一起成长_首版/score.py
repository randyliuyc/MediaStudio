"""原创钢琴小曲，F 大调。轻触琴槌、非整数泛音与轻弦声部均为本片合成。"""
import numpy as np
from scipy.signal import fftconvolve,butter,sosfilt
from scipy.io.wavfile import write
S=24000
rng=np.random.default_rng(230)
music=np.zeros((S*86,2))
def pan(a,offset,p):
 k=round(offset*S)
 music[k:k+len(a)]+=a[:,None]*np.sqrt([1-p,1+p])
def piano(when,n,vol,d=3.9):
 f=440*2**((n-69)/12)
 t=np.arange(0,d,1/S)
 wave=t*0
 for j,g in enumerate([1,.56,.24,.105,.08,.041,.024,.011,.012,.009,.004],1):
  F=f*j*(1+.000095*(j*j-1))
  if F>10000:break
  if j==1 and n<54:g*=.68
  decay=(.55+.13*j)*2**((n-60)/32)
  a=2*np.pi*F*t+rng.normal(0,.3)
  wave+=g*(.56*np.sin(a)+.44*np.sin(a*1.0015))*(.55*np.exp(-t*decay*2.45)+.45*np.exp(-t*decay*.63))
 noise=sosfilt(butter(2,2000,fs=S,output='sos'),rng.standard_normal(len(t)))
 wave+=noise*np.exp(-t*30)*.075
 wave*=vol*(1-np.exp(-t*160))*np.minimum(1,(d-t)*3.8)
 pan(wave,when,np.clip((n-64)/80,-.3,.32))
def strings(when,notes,d,vol):
 t=np.arange(0,d,1/S)
 env=np.sin(np.pi*np.minimum(.5,t/2.8))*np.sin(np.pi*np.minimum(.5,(d-t)/3.3))
 for n in notes:
  for j in range(5):
   f=440*2**((n-69+rng.normal(0,.053))/12)
   theta=2*np.pi*f*t+f*.00052*np.sin(t*rng.uniform(26,33)+rng.uniform(0,6))+rng.uniform(0,6)
   wave=sum(g*np.sin(h*theta) for h,g in enumerate([1,.49,.33,.23,.115,.07,.062,.038,.023],1))
   pan(wave*env*vol*.23,when,rng.uniform(-.7,.7))
def bar(t,ch,mel,gain=1):
 for i,n in enumerate(ch):
  piano(t+[0,.53,1.12,1.66][i]+rng.uniform(-.024,.024),n,[.62,.33,.32,.27][i]*gain,4.9-i*.36)
 for dt,n,v in mel:piano(t+dt,n,v*gain)
bar(.08,[41,48,57],[(0,72,.40),(.66,69,.42),(2.14,67,.35),(3,65,.37)])
bar(4.33,[46,53,60,62],[(.03,69,.48),(1.32,72,.37),(2.11,77,.32)])
bar(8.42,[45,52,60],[(.04,72,.4),(1.98,69,.34),(2.63,67,.28)])
bar(12.4,[43,50,58],[(.08,65,.34),(1.82,62,.31),(2.71,64,.42),(3.48,67,.34)])
bar(16.62,[41,48,57,60],[(.06,72,.47),(.7,69,.39),(1.85,67,.34),(2.66,65,.31)])
bar(20.44,[46,53,62],[(.04,69,.40),(1.29,72,.29),(1.91,77,.35),(3.08,76,.28)])
bar(24.32,[48,55,58],[(.05,74,.34),(1.51,67,.25),(2.06,69,.32)])
bar(27.58,[41,53],[(.01,65,.32),(.12,72,.2)],.84)
# 停下，听孩子们唱完
bar(43.05,[38,45,53],[(.02,69,.37),(1.14,65,.26),(2.86,64,.32)],.82)
bar(47.29,[46,53,57],[(0,62,.33),(1.65,60,.24),(3,57,.24)],.8)
bar(51.5,[43,50,58],[(0,65,.32),(2,64,.28),(3.22,62,.27)],.76)
piano(55.5,48,.29,3.1);piano(55.6,55,.16,3.1)
strings(43.1,[50,57],5.6,.11); strings(47.4,[46,53,60],5.55,.116);strings(51.67,[43,53,58],5.72,.103)
bar(61.31,[46,53,62],[(.07,69,.33),(1.35,67,.34),(2.17,65,.29)],.9)
bar(65.52,[45,53,60],[(.02,72,.43),(.75,69,.36),(2.1,67,.3),(3,65,.31)])
bar(69.62,[43,50,58],[(.01,69,.32),(1.18,72,.3),(2.05,74,.35)])
bar(73.44,[48,55,60],[(0,67,.31),(.73,69,.36),(2.02,72,.39)])
bar(77.07,[41,48,57],[(0,65,.45),(.28,72,.3),(.67,77,.25)])
for t,ch,d,v in [(60.9,[46,53,62],6,.115),(65.18,[45,53,60],5.85,.145),(69.29,[43,50,58],5.6,.135),(73.03,[48,55,64],5.45,.117),(76.65,[41,53,57,60],5.5,.115)]:strings(t,ch,d,v)
for ch in range(2):
 t=np.arange(0,2.4,1/S)
 ir=sosfilt(butter(2,3800,fs=S,output='sos'),rng.standard_normal(len(t)))*np.exp(-3.6*t)
 ir[t<.035]=0
 ir*=.36/np.linalg.norm(ir)
 music[:,ch]+=fftconvolve(music[:,ch],ir)[:len(music)]
write('钢琴与弦乐.wav',S,(music/np.abs(music).max()*.84).astype('float32'))
