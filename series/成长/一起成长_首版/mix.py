import json
import numpy as np
from scipy.io.wavfile import read,write
from scipy.signal import butter,sosfilt,resample_poly,fftconvolve
from scipy.ndimage import maximum_filter1d,uniform_filter1d
S=24000
D=81.8
def l(s):return round(s*S)
def trim(x,a,b):return x[l(a):l(b)]
def fade(x,d=.009):
 x=x.copy(); k=l(d);x[:k]*=np.linspace(0,1,k);x[-k:]*=np.linspace(1,0,k)
 return x
def normalize(a,g):return a*g/np.std(a)
def place(a,t,x):
 k=l(t);a[k:k+len(x)]+=x
def gain(x,points):return np.interp(np.arange(len(x))/S,*zip(*points))
def hp(a,f):return sosfilt(butter(2,f,btype='highpass',fs=S,output='sos'),a)
def glue(a):
 peak=uniform_filter1d(maximum_filter1d(abs(a),l(.095)),l(.084))
 return a/np.maximum(1,peak/.32)**.57
def save(name,x):
 write(name+'.wav',48000,resample_poly(x,2,1,axis=0).astype('float32'))
n=np.zeros(l(D)); sub=[]
def line(t,name,parts,cuts=[],level=1):
 r,x=read("voice/"+name+'.wav'); assert r==S
 if cuts:
  x=np.concatenate([fade(trim(x,a,b)) for a,b in zip([0]+[c[1] for c in cuts],[c[0] for c in cuts]+[len(x)/r])])
 x=normalize(fade(hp(x,89)),.094*level)
 x=glue(x)
 place(n,t,x)
 print(name,t,'->',round(t+len(x)/S,2))
 for a,b,s in parts:sub.append((round(a+t,3),round(b+t,3),s))
line(.36,'s28_0',[(0,2.47,'原来，离开了我的你'),(2.66,4.2,'是这个样子的')])
line(5.94,'s64_1',[(0,1.91,'你上幼儿园的时候'),(1.97,4.26,'恰好，弟弟出生了')])
line(10.36,'s64_2',[(0,1.97,'你在幼儿园的日子'),(2.05,5.17,'我只能听家人和老师说一点儿'),(5.39,6.84,'再自己想象')])
line(17.42,'s64_3',[(0,1.48,'直到那天'),(1.64,4.26,'我终于走进了你的小世界')])
line(21.74,'s31_4',[(0,1.64,'你有了自己的朋友'),(1.74,4.36,'做起游戏来，特别认真')],[(1.85,1.94),(3.24,3.87)])
line(26.25,'s42_5',[(0,2.19,'也会安安静静地坐着'),(2.28,4.01,'听老师讲话')],[(2.2,2.8)])
line(44.21,'s64_6',[(0,1.32,'在家里'),(1.39,3.92,'那个说个不停的小话痨'),(4.02,6.92,'怎么到了这儿，这么安静？')],[(1.34,1.95),(4.52,4.85),(6.64,7.10)])
line(51.49,'s42_7',[(0,2.08,'看你只吃了两口饭'),(2.14,4.24,'我又忍不住拿起了勺子')],[(2.02,2.35)])
line(55.88,'s28_8',[(0,1.55,'回家的路上'),(1.61,3.55,'我甚至有些懊恼'),(4.17,6.17,'你怎么就不像我呢？')],[(1.55,1.88),(4.22,4.88)],.97)
line(63.64,'s64_9',[(0,1.76,'走着走着'),(1.8,3.52,'我突然觉得'),(3.64,4.8,'是我错了')],[(1.71,2.08),(3.9,4.33)],.96)
line(68.57,'s64_10',[(0,1.41,'你是你呀'),(1.68,3.28,'你有自己的性格'),(3.36,4.72,'也有自己的节奏')],[(1.82,2.16),(3.66,3.97)])
line(73.54,'s42_11',[(0,2.31,'宝贝，你慢慢长大'),(2.62,4.46,'妈妈也慢慢学着'),(4.57,6.03,'做你的妈妈')],[(5.95,6.68)])
sub.append((79.62,81.58,'我们一起成长'))
json.dump(sub,open('字幕.json','w'),ensure_ascii=False,indent=1)
def stamp(t):
 ms=round(t*1000)
 return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
with open('一起成长.srt','w') as out:
 for i,(a,b,s) in enumerate(sub):print(i+1,stamp(a)+' --> '+stamp(b),s+'\n',sep='\n',file=out)
save('妈妈旁白',n)
r,c=read('work/class.wav');c=hp(c,110)
room=np.zeros_like(n)
c1=trim(c,0,6.65)
place(room,10.4,normalize(c1,.013)*gain(c1,[(0,0),(.38,.8),(5.3,.7),(6.6,0)]))
c2=trim(c,6.92,21.18)
place(room,29.92,glue(normalize(c2,.069))*gain(c2,[(0,0),(.38,.68),(.68,.94),(1.4,1),(10.7,.97),(12,.82),(13.62,.8),(14.21,0)]))
save('课堂声',room)
_,m=read('钢琴与弦乐.wav');m=np.concatenate((m[:l(31)],np.zeros((l(.8),2)),m[l(31):l(81)]))
m=normalize(m,.026)*gain(n,[(0,1.15),(4,1.25),(5.95,.9),(16,.94),(21,1),(27,.91),(29,.47),(30.1,0),(42.8,0),(43.85,1),(52,.97),(55,.7),(57.7,.19),(59,0),(62.25,0),(63.55,1.11),(67,1.02),(76,.95),(80.45,.81),(81.77,0)])[:,None]
# 短室内反射，轻柔衔接各段干声
rng=np.random.default_rng(88)
for i in range(2):
 t=np.arange(l(.56))/S
 h=rng.normal(size=len(t))*np.exp(-12*t); h[:540]=0
 h*=.064/np.linalg.norm(h)
 m[:,i]+=fftconvolve(n,h)[:len(n)]
master=m+(room+n)[:,None]
save('混音',.88*np.tanh(master*1.48))
