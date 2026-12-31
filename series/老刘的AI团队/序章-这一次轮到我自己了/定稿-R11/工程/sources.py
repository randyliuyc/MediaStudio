from pathlib import Path
import numpy as np
import soundfile as sf
R=48000
D=Path(__file__).resolve().parent
P=D.parent
ASSETS=P/'素材'
F=P/'序章R10'
N=R*5015//10
stem=ASSETS/'音轨'
def read(path,a=0,b=N):
 y,s=sf.read(path,start=a,stop=b,always_2d=True,dtype="float32");assert s==R
 return y
def db(y):return round(float(10*np.log10(np.mean(y*y)+1e-15)),2)
